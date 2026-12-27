"""Armoury Crate external operating-mode integration (Windows only).

Only the named vendor window, fixed mode message and read-only mode state
are used. No registry writes, service changes, elevation, or generic IPC.
Protocol reference: https://github.com/notuxius/armoury-crate-mode-switcher
Compatibility of this undocumented interface must be checked at runtime.
"""
from __future__ import annotations
import ctypes, os, time
from ctypes import wintypes
import psutil

MODE_MASKS = {'Silent': 2, 'Performance': 4, 'Turbo': 8}
EXTERNAL_KEY = r'SOFTWARE\ASUS\ARMOURY CRATE Service\ThrottlePlugin\External'

def read_mode_state():
    """Read only the three DWORD values published by Armoury Crate."""
    if os.name != 'nt':
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, EXTERNAL_KEY, 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            values = {}
            for name in ('SelectedMode', 'IsLocked', 'EnabledModes'):
                value, kind = winreg.QueryValueEx(key, name)
                if kind != winreg.REG_DWORD or type(value) is not int:
                    return None
                values[name] = value
            return values
    except OSError:
        return None

def endpoint():
    """Accept only the installed ASUS helper in the current Windows session."""
    if os.name != 'nt':
        return None
    try:
        import win32gui, win32process
        if psutil.win_service_get('ArmouryCrateService').status() != 'running':
            return None
        window = win32gui.FindWindow('UserSessionManagerEventClass', 'User Session Helper Window')
        if not window:
            return None
        _, pid = win32process.GetWindowThreadProcessId(window)
        expected = os.path.join(os.environ.get('ProgramW6432') or os.environ['ProgramFiles'],
                                'ASUS', 'Armoury Crate Service', 'ArmouryCrate.UserSessionHelper.exe')
        if os.path.normcase(os.path.abspath(psutil.Process(pid).exe())) != os.path.normcase(os.path.abspath(expected)):
            return None
        session = ctypes.windll.kernel32.ProcessIdToSessionId
        session.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        session.restype = wintypes.BOOL
        owner, current = wintypes.DWORD(), wintypes.DWORD()
        if not session(pid, ctypes.byref(owner)) or not session(os.getpid(), ctypes.byref(current)) or owner.value != current.value:
            return None
        return window
    except Exception:
        return None

def send_mode(window, mode):
    """Dispatch one message with a fixed allowlisted operating-mode mask."""
    if mode not in MODE_MASKS or not window or endpoint() != window:
        raise ValueError('Armoury Crate session changed; open it on the laptop and retry.')
    user32 = ctypes.windll.user32
    register = user32.RegisterWindowMessageW
    register.argtypes = [wintypes.LPCWSTR]
    register.restype = wintypes.UINT
    message = register('Operating Mode Notification from External Program')
    send = user32.SendMessageTimeoutW
    send.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                     wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
    send.restype = wintypes.LPARAM
    result = ctypes.c_size_t()
    if not message or not send(window, message, 2, MODE_MASKS[mode], 2, 2500, ctypes.byref(result)):
        raise ValueError('Armoury Crate did not receive the mode request.')

def service_state():
    raw = read_mode_state()
    if raw is None:
        return {'armoury_service_available': False, 'armoury_service_status': 'Mode state not exposed'}
    if not endpoint():
        return {'armoury_service_available': False, 'armoury_service_status': 'Session helper unavailable',
                'armoury_mode_mask': raw['SelectedMode'], 'armoury_enabled_modes': raw['EnabledModes'], 'armoury_locked': raw['IsLocked'] != 0}
    supported = [name for name, mask in MODE_MASKS.items() if raw['EnabledModes'] & mask]
    locked = raw['IsLocked'] != 0
    selected = next((name for name, mask in MODE_MASKS.items() if mask == raw['SelectedMode']), None)
    return {'armoury_service_available': bool(supported), 'armoury_service_status': 'Busy' if locked else 'Connected',
            'operating_mode': selected if not locked else None, 'operating_modes': [] if locked else supported,
            'operating_mode_source': 'Armoury Crate', 'operating_mode_readback': 'busy' if locked else 'confirmed' if selected else 'unreported',
            'armoury_mode_mask': raw['SelectedMode'], 'armoury_enabled_modes': raw['EnabledModes'],
            'armoury_locked': locked}

def select_mode(mode, timeout=7.0):
    if mode not in MODE_MASKS:
        raise ValueError('Unsupported operating mode')
    window = endpoint()
    state = service_state()
    if not window or not state.get('armoury_service_available'):
        raise ValueError('Open Armoury Crate once on the laptop and retry.')
    if state.get('armoury_locked'):
        raise ValueError('Armoury Crate is changing profiles. Try again in a moment.')
    if mode not in state['operating_modes']:
        raise ValueError('This mode is not currently enabled in Armoury Crate.')
    if state.get('operating_mode') == mode:
        return state
    send_mode(window, mode)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        # Registry is inexpensive; verify the running endpoint again before
        # accepting a match rather than trusting a stale registry value.
        raw = read_mode_state()
        if raw and raw['SelectedMode'] == MODE_MASKS[mode] and not raw['IsLocked']:
            state = service_state()
            if state.get('armoury_service_available') and state.get('operating_mode') == mode:
                return state
        time.sleep(.15)
    raise ValueError('Armoury Crate received the request but did not confirm the mode. Check its operating mode on the laptop.')
