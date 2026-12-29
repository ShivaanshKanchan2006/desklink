"""Single executable entry point. Native messaging and alert commands are one-shot."""
from __future__ import annotations
import json
import hashlib
import os
import sys
from pathlib import Path
import desktop_tools as tools


def self_test():
    import psutil, cryptography, win32gui, pythoncom, win32com.client
    root = tools.ROOT
    if tools.FROZEN:
        folder = root / "notification-bridge" / "distribution"
        meta = json.loads((folder / "bridge.json").read_text(encoding="utf-8-sig"))
        with (folder / "bridge.zip").open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != meta["sha256"]:
                raise RuntimeError("Bundled bridge checksum mismatch")
        for name in ("media_session.ps1", "notification-bridge/install-bridge.ps1",
                     "integrations/hermes/desklink-alerts/__init__.py",
                     "integrations/chatgpt-firefox/manifest.json", "assets/desklink.ico"):
            if not (root / name).is_file():
                raise RuntimeError("Bundled file missing: " + name)
    from desklink import VERSION
    # Exercise the packaged Windows icon path, without launching the shortcut.
    if os.name == "nt":
        import tempfile
        import win32con, win32api
        from settings_window import SettingsWindow, BM_GETCHECK, BST_CHECKED, BST_UNCHECKED
        from tray import FEATURE_LABELS
        from types import SimpleNamespace
        icon = win32gui.LoadImage(0, str(root / "assets/desklink.ico"), win32con.IMAGE_ICON, 32, 32, win32con.LR_LOADFROMFILE)
        enabled = set()
        commands = []
        def choose(_window, command):
            commands.append(command)
            if command == 100:
                key = next(iter(FEATURE_LABELS))
                if key in enabled: enabled.remove(key)
                else: enabled.add(key)
        settings = SettingsWindow(win32gui, win32con, win32api, SimpleNamespace(feature=lambda key: key in enabled),
                                  FEATURE_LABELS, lambda: False, choose, icon, lambda: "Relay test status")
        try:
            settings.open(activate=False)
            first = settings.hwnd
            settings.open(activate=False)
            assert settings.hwnd == first and win32gui.IsWindow(first)
            # Real Win32 messages, not direct calls to the render method.
            win32gui.SendMessage(first, win32con.WM_COMMAND, 302, 0)
            assert settings.page == 1 and len(settings.checks) == len(FEATURE_LABELS)
            for expected in (BST_CHECKED, BST_UNCHECKED):
                win32gui.SendMessage(first, win32con.WM_COMMAND, 100, settings.checks[100])
                assert win32gui.SendMessage(settings.checks[100], BM_GETCHECK, 0, 0) == expected
            win32gui.SendMessage(first, win32con.WM_COMMAND, 303, 0)
            assert settings.page == 2 and win32gui.GetWindowText(settings.status_control) == "Relay test status"
            win32gui.SendMessage(first, win32con.WM_COMMAND, 26, 0)
            assert commands == [100, 100, 26]
            win32gui.SendMessage(first, win32con.WM_CLOSE, 0, 0)
            assert settings.hwnd is None and not win32gui.IsWindow(first)
            settings.open(activate=False)
            assert win32gui.IsWindow(settings.hwnd) and settings.controls
        finally:
            settings.close()
            win32gui.DestroyIcon(icon)
        from shortcut_icons import icon_for_action
        with tempfile.TemporaryDirectory() as td:
            link = Path(td) / "DeskLink icon check.lnk"
            shortcut = win32com.client.Dispatch("WScript.Shell").CreateShortcut(str(link))
            shortcut.TargetPath = str(Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe")
            shortcut.Save()
            if not icon_for_action({"kind":"open","editor":{"type":"app"},"target":str(link)}):
                raise RuntimeError("Windows shortcut icon extraction self-test failed")
    print(json.dumps({"version": VERSION, "frozen": tools.FROZEN, "ok": True}))


def main(args=None):
    args = list(sys.argv[1:] if args is None else args)
    if tools.is_native_invocation(args):
        # No host startup, visible console output, or permission changes here.
        if not tools.FROZEN:
            sys.path.insert(0, str(tools.ROOT / "integrations" / "chatgpt-firefox"))
        import native_host
        native_host.main()
        return
    if args and args[0] == "--send-alert":
        from send_alert import main as send
        send(args[1:])
        return
    if args == ["--self-test"]:
        self_test()
        return
    commands = {"--install-bridge": tools.install_bridge, "--install-hermes": tools.install_hermes,
                "--install-chatgpt": tools.install_chatgpt, "--remove-chatgpt": lambda: tools.install_chatgpt(True),
                "--test-alert": tools.test_alert}
    if len(args) == 1 and args[0] in commands:
        print(commands[args[0]]())
        return
    try:
        if not args and tools.FROZEN and tools.install_executable():
            return
        from desklink import main as start
        start(args or ["--tray"])
    except Exception as exc:
        if os.name == "nt" and (not args or "--tray" in args):
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, str(exc) + "\nClose any old DeskLink host before updating.", "DeskLink", 0x10)
        else:
            raise


if __name__ == "__main__":
    main()
