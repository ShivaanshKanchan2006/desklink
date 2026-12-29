"""Local desktop setup and opt-in integrations; no remote invocation."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

HOME = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DeskLink"
FROZEN = bool(getattr(sys, "frozen", False))
ROOT = Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parents[1]
EXTENSION_ID = "chatgpt-alerts@desklink.local"
NATIVE_KEY = r"Software\Mozilla\NativeMessagingHosts\com.desklink.chatgpt"
_bridge_lock = threading.Lock()


def executable_command():
    return [str(Path(sys.executable).resolve())] if FROZEN else [sys.executable, str(Path(__file__).with_name("launcher.py").resolve())]


def install_executable(home=HOME):
    """Copy a downloaded executable to a durable per-user path, atomically."""
    source = Path(sys.executable).resolve()
    target = Path(home) / "bin" / "DeskLink.exe"
    if source == target.resolve():
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    def digest(path):
        with path.open("rb") as f:
            hash = hashlib.sha256()
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                hash.update(chunk)
            return hash.digest()
    if not target.exists() or digest(source) != digest(target):
        fd, temp = tempfile.mkstemp(prefix="DeskLink-", suffix=".exe", dir=target.parent)
        os.close(fd)
        try:
            shutil.copyfile(source, temp)
            os.replace(temp, target)
        finally:
            Path(temp).unlink(missing_ok=True)
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    subprocess.Popen([str(target), "--tray"], env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return True


def install_hermes():
    hermes = Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes")))
    dest = hermes / "plugins" / "desklink-alerts"
    dest.mkdir(parents=True, exist_ok=True)
    src = ROOT / "integrations" / "hermes" / "desklink-alerts"
    for name in ("__init__.py", "plugin.yaml"):
        shutil.copy2(src / name, dest / name)
    (dest / "desklink.json").write_text(json.dumps({"command": executable_command() + ["--send-alert"]}), encoding="utf-8")
    return "Hermes plugin installed. Run: hermes plugins enable desklink-alerts\nRestart Hermes after enabling it."


def native_manifest(home=HOME):
    return Path(home) / "Integrations" / "chatgpt-firefox" / "native-manifest.json"


def is_native_invocation(args):
    if args == ["--native-host"]:
        return True
    return len(args) == 2 and args[1] == EXTENSION_ID and Path(args[0]).resolve() == native_manifest().resolve()


def install_chatgpt(remove=False):
    import winreg
    if remove:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, NATIVE_KEY)
        except FileNotFoundError:
            pass
        return "DeskLink native messaging registration removed."
    if not FROZEN:
        raise RuntimeError("Use the packaged DeskLink.exe to register Firefox native messaging.")
    manifest = native_manifest()
    dest = manifest.parent
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("manifest.json", "background.js", "content.js"):
        shutil.copy2(ROOT / "integrations" / "chatgpt-firefox" / name, dest / name)
    manifest.write_text(json.dumps({
        "name": "com.desklink.chatgpt", "description": "DeskLink local ChatGPT alert bridge",
        "path": executable_command()[0], "type": "stdio", "allowed_extensions": [EXTENSION_ID],
    }), encoding="utf-8")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, NATIVE_KEY) as key:
        winreg.SetValue(key, "", winreg.REG_SZ, str(manifest))
    return f"Registered Firefox/Zen messaging host. Load the temporary add-on using about:debugging and select:\n{dest / 'manifest.json'}"


def install_bridge():
    """Use the bundled distribution, never download or invoke developer tools."""
    if not _bridge_lock.acquire(False):
        return "Notification bridge installation is already running."
    try:
        root = ROOT / "notification-bridge"
        script = root / "install-bridge.ps1"
        args = [str(Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"),
                "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script)]
        if FROZEN:
            args += ["-Distribution", str(root / "distribution"), "-NoBuild"]
        result = subprocess.run(args, capture_output=True, text=True, errors="replace",
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=180)
        message = (result.stdout + "\n" + result.stderr).strip()
        if result.returncode:
            raise RuntimeError(message[-2000:] or "Notification bridge setup failed. Check Windows Developer Mode.")
        return message[-2000:] or "Notification bridge ready."
    finally:
        _bridge_lock.release()


def open_bridge_consent():
    """Open only the registered package's one-time Windows access UI."""
    ps = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    command = ("$p = Get-AppxPackage -Name 'DeskLink.NotificationBridge' | "
               "Where-Object Publisher -eq 'CN=DeskLink' | Select-Object -First 1; "
               "if (-not $p) { exit 1 }; "
               "Start-Process explorer.exe ('shell:AppsFolder\\' + $p.PackageFamilyName + '!App')")
    result = subprocess.run([str(ps), "-NoProfile", "-NonInteractive", "-Command", command],
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=20)
    if result.returncode:
        raise RuntimeError("Notification relay not installed. Install / repair it first.")
    return "Grant notification access in the Windows consent window, then close it."


def stop_bridge_sharing():
    alias = HOME.parent / "Microsoft" / "WindowsApps" / "DeskLinkNotificationBridge.exe"
    if not os.path.lexists(alias):
        raise RuntimeError("Notification relay execution alias unavailable.")
    result = subprocess.run([str(alias), "--disable"], stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=30)
    if result.returncode:
        raise RuntimeError("Windows could not stop the relay. Revoke its notification access in Windows Settings.")
    return "Windows sharing stopped and local notification snapshot cleared."


def auto_bridge():
    """One install attempt per bundled bridge source; retry explicitly from tray."""
    if not FROZEN:
        return
    meta = json.loads((ROOT / "notification-bridge/distribution/bridge.json").read_text(encoding="utf-8-sig"))
    marker = HOME / ("bridge-attempt-" + meta["source"][:16])
    if marker.exists():
        return
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.touch()
    try:
        install_bridge()
    except Exception as exc:
        import logging
        logging.getLogger("desklink.setup").warning("Automatic bridge setup failed: %s", exc)
        # No recurring popup; the tray exposes an explicit retry and error detail.


def test_alert():
    from send_alert import publish
    publish("DeskLink integration test", "The local AI notification route works. This is a test.", "Hermes", "info")
    return "Test notification sent to the AI inbox."
