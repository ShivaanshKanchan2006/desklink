# DeskLink device acceptance checklist

Automated regressions run from the repository root with `python -m unittest discover -s tests` and `node --test tests/chatgpt-observer.test.js`. The Windows host tests include TLS, permission gates, transfer restrictions, notification parsing, bridge activation scheduling, and local alert integrations. They do not replace real Windows/Android or UWP testing. Android CI runs the plain Java theme/profile regressions, then verifies clean install, cold launch, portrait/landscape rotation, display-cutout layout and relaunch on an Android 15 emulator before publishing. Windows CI builds the host and bundled bridge and runs the packaged executable self-test.

## Upgrade and smoke tests

- Retain `%LOCALAPPDATA%\DeskLink` and the Android signing key. Stop the old host, update the source, start the tray host, and confirm pairing, shortcuts and profiles persist.
- Run the Windows executable to install the updated [notification bridge](../notification-bridge/README.md). Grant consent once if required and enable Windows mirroring in the host tray. Test a clean x64 Windows machine without Visual Studio, including Developer Mode disabled/enabled, and rerunning setup without a redundant download. Verify bridge setup failure leaves the host usable.
- Close the bridge window, stop and restart DeskLink, then generate a Windows toast. Confirm it appears in Android Inbox → Windows without manually starting the bridge. Confirm no persistent bridge window or console appears; check Task Manager and Windows background restrictions if needed. Dismiss the toast on Windows and confirm the mirror removes it.
- Disable host mirroring and confirm the phone receives no Windows notification content; re-enable it and check automatic refresh. Disable sharing in the bridge itself and confirm its snapshot has no notification text. Check the missing-package and denied-permission paths.
- Try tray startup at sign-in, manual IP changes and hotspot reconnection. If the tray fails, stop the host and run `DeskLink.exe --configure` in a terminal.
- Rotate the phone between portrait and landscape; check navigation, profile switching, pinned shortcuts, installed-app shortcut Save (with and without Pin), approval cancellation, remote input, clipboard foreground sync and file transfers.
- Compare CPU/GPU, VRAM, ASUS mode and sensor values with Windows/Armoury Crate. Test operating mode and GPU changes only when supported; Turbo requires AC power. Check ASUS System Control Interface and Armoury Crate for mismatches.
- Enable Android background alerts, use the tray test notification command, and verify Inbox → AI, filters, grouping, read state and deep links. Test the optional Hermes and browser hooks separately.
- Compare idle CPU/RAM and GPU wake behavior on the actual laptop. Emulator tests do not establish actual phone or laptop performance; validate on representative devices.

Android APK and Windows MSIX/UWP build/deploy and runtime behavior require the corresponding SDKs and hardware. Older validation notes are retained in Git history rather than maintained as separate current files.
