# DeskLink 0.5.1 Windows tray hotfix

This is an overlay for the DeskLink 0.5.0 Windows host. The Android 0.5.0 APK is compatible and does not need rebuilding.

1. Stop the running DeskLink host. If started in a console, press Ctrl+C. If it is windowless and the tray does not respond, use Task Manager to identify the specific DeskLink Python process (enable the Command line column in Details) and end only that process. Do not end unrelated Python processes.
2. Extract this archive into the existing DeskLink project directory, so Configure-DeskLink.cmd is beside Start-DeskLink.cmd and the host directory contains the updated files. Replace the two existing Python files in host/.
3. Run Configure-DeskLink.cmd. Choose option 6 (ASUS operating mode and Armoury Crate), confirm with y, then choose S to start. Enable additional numbered permissions only if desired.
4. Leave the resulting console open. The phone reconnects using the existing pairing; check the ASUS laptop card.
5. If the tray works after the fix, you can also use it to manage settings. To use the console fallback again, stop the host first, then rerun Configure-DeskLink.cmd.

No dependencies, pairing reset, APK reinstall, or config-file replacement required. Your existing %LOCALAPPDATA%\DeskLink folder must remain intact. The launcher applies permission changes via the same local, atomic configuration writer; it does not grant permissions remotely or automatically.

If the launcher says the port is already occupied, another host is still running. Stop that host first. The fallback reserves the port before editing permissions and does not start background workers until you select S.

If using the original 0.5.0 instead, you can stop the host, press Win+R, enter
notepad "%LOCALAPPDATA%\DeskLink\config.json"
and change the existing "asus": false to "asus": true inside the "features" object. Save, close Notepad, start DeskLink again. Do not replace the entire JSON file or share it publicly; it contains the pairing key.

## Validation
57 host tests passed, including console enable/deny/disable persistence, EOF handling and a mocked Windows notification icon menu/WM_COMMAND sequence. Python source compiled. The actual Windows Explorer tray is not accessible here: the native popup change is not yet verified on a real Windows desktop, and the precise cause of the user's original issue is not confirmed. The console configuration path is independent of the tray.
