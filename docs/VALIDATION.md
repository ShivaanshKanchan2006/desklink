# DeskLink device acceptance checklist

Automated regressions run from the repository root with `python -m unittest discover -s tests` and `node --test tests/chatgpt-observer.test.js`. The Windows host tests include TLS, permission gates, transfer restrictions, notification parsing, bridge activation scheduling, and local alert integrations. They do not replace real Windows/Android or UWP testing. Android CI runs the plain Java theme/profile regressions, then verifies clean install, cold launch, portrait/landscape rotation, display-cutout layout and relaunch on an Android 15 emulator before publishing. Windows CI builds the host and bundled bridge and runs the packaged executable self-test.

## Upgrade and smoke tests

- Retain `%LOCALAPPDATA%\DeskLink` and the Android signing key. Stop the old host, update the source, start the tray host, and confirm pairing, shortcuts and profiles persist.
- Run the Windows executable to install the updated [notification bridge](../notification-bridge/README.md). Grant consent once if required and enable Windows mirroring in DeskLink → Permissions. Test a clean x64 Windows machine without Visual Studio, including Developer Mode disabled/enabled, and rerunning setup without a redundant download. Verify bridge setup failure leaves the host usable.
- Close the bridge window, stop and restart DeskLink, then generate a Windows toast. Confirm it appears in Android Inbox → Windows without manually starting the bridge. Confirm no persistent bridge window or console appears; check Task Manager and Windows background restrictions if needed. Dismiss the toast on Windows and confirm the mirror removes it.
- Disable host mirroring and confirm the phone receives no Windows notification content; re-enable it and check automatic refresh. Disable sharing in the bridge itself and confirm its snapshot has no notification text. Check the missing-package and denied-permission paths.
- Try tray startup at sign-in, manual IP changes and hotspot reconnection. If the tray fails, stop the host and run `DeskLink.exe --configure` in a terminal.
- Rotate the phone between portrait and landscape; check navigation, profile switching, pinned shortcuts, installed-app shortcut Save (with and without Pin), approval cancellation, remote input, clipboard foreground sync and file transfers.
- Compare CPU/GPU, VRAM, ASUS mode and sensor values with Windows/Armoury Crate. Test operating mode and GPU changes only when supported; Turbo requires AC power. Check ASUS System Control Interface and Armoury Crate for mismatches.
- Enable Android background alerts, use the Integrations test notification command, and verify Inbox → AI, filters, grouping, read state and deep links. See the AI integration acceptance tests below.
- Compare idle CPU/RAM and GPU wake behavior on the actual laptop. Emulator tests do not establish actual phone or laptop performance; validate on representative devices.

## AI integration acceptance tests

**Status: pending full real-device validation.** The automated regression suite tests local alert processing and simulated browser response states. A passing tray test does not prove that either live integration works.

- [ ] With the host running and a physical phone paired, enable background AI alerts, wait for the baseline poll, then send an Integrations test notification. Confirm one Inbox → AI entry and one Android notification.
- [ ] Install and enable the Hermes plugin in the actual Hermes runtime. Restart it; complete a real turn and confirm the corresponding AI alert on the phone.
- [ ] Where supported, complete a Hermes Kanban task and trigger a human-input request. Verify each event is correctly labeled, arrives once, and does not include conversation text or tool output.
- [ ] Install the ChatGPT native host and temporary browser extension. Generate a real reply on chatgpt.com in Firefox and Zen separately. Confirm one completion alert for each successful response.
- [ ] Stop a ChatGPT reply manually and navigate away during generation. Verify no false completion alert is emitted. Try successive replies and confirm duplicates are suppressed.
- [ ] Repeat with DeskLink initially offline and after reconnection; check that failures do not interrupt either AI app. Verify disabling/uninstalling each integration stops new events.
- [ ] Record the Windows, Android, Hermes and browser versions and any missed or duplicated events. Mark the integration verified only after the complete path succeeds on that setup.

Android APK and Windows MSIX/UWP build/deploy and runtime behavior require the corresponding SDKs and hardware. Older validation notes are retained in Git history rather than maintained as separate current files.

### Native Windows settings

- Left-click the tray icon to open DeskLink; reopen without creating duplicates. Closing settings must leave the host running.
- Check Connection, Permissions and Integrations; enable and cancel permission prompts and verify the persisted settings. Right-click should show only the quick menu.
- Verify the Glass icon in the taskbar/tray, Android launcher and notification bridge. Check Windows display scaling and Android launcher masking on a real device.
- Verify installation does not open a separate relay window. Explicitly grant consent, close the consent window, and confirm mirroring in the background; stop sharing from Integrations and confirm the snapshot is cleared.
