# DeskLink 0.6.0 validation

## Source and host validation

- 64 Python host tests pass, including the previous TLS, authentication, shortcut, transfer, permissions, discovery, tray, and telemetry suites.
- Seven added tests cover allowlisted binary ASUS packets, provider preference/fallback, non-retried writes, WMI DEVS result, unknown firmware mode, missing second GPU inventory, and previously observed GPU identity without stale live data.
- Native Android Java sources parsed with the JDK compiler parser; Android/bridge XML parsed; native icon resources checked. No APK compilation or UI runtime claims.
- No new Python or Android runtime dependencies. Lucide vectors are bundled as lightweight native XML with license notice.
- Windows ASUS firmware accesses and Android UI/device behavior require verification on the actual laptop and phone.

## Upgrade acceptance (Windows + Android)

1. Stop old host, preserve %LOCALAPPDATA%\DeskLink. Extract update and run setup-host.cmd then Start-DeskLink.cmd (or tray variant, not both).
2. Open android in the same Android Studio project environment; build APK using existing signing key, install over old app. Ensure Settings reports host and app 0.6.0.
3. Check Home device identity and real CPU/RAM, dGPU/iGPU, battery/network and current Gaming pins. Check AMOLED choice and existing Vtop shortcut remain unchanged. System metrics must not invent values when unavailable.
4. In System expand ASUS laptop. Compare CPU temperature, fan and operating mode against Armoury Crate. Change Silent/Performance then check actual Armoury Crate/firmware state. Turbo must be disabled on battery. GPU changes must require confirmation and hand off unsafe or unknown states to Armoury Crate. No restart is initiated by DeskLink.
5. In System expand Sensor diagnostics. If driver/WMI unavailable, run Diagnose-ASUS.cmd and share ASUS-diagnostic.json. No elevation of the network host. Verify dGPU when plugged in and Armoury Crate GPU mode is Standard; Eco may disable GPU counters. Inventory alone does not establish live telemetry.
6. Check Live/5 min/30 min ranges, process expansion, custom shortcut edit icon picker, Home pin/reorder, quiet shortcut execution, Inbox filters, touchpad, media, explicit clipboard sync and file transfer. Check landscape and Android display scaling.
7. Compare new screenshot of each screen with approved mockups. Record actual issues instead of assuming visual parity.

## Limits

- ASUS System Control Interface is not a public Armoury Crate API. Firmware support and ACLs vary by device/driver, and Optimized is a software policy rather than a reliably identifiable firmware value. Ultimate and Optimized use Armoury Crate handoff; unknown/unsafe Standard/Eco transitions use handoff too.
- If both providers refuse or omit CPU sensors, no temperature is shown. LibreHardwareMonitor is optional, not required where ASUS sensors work.
- NVIDIA can disappear in Eco or low-power states; Windows inventory can retain identity but cannot supply temperature, load or memory usage without live reporting. An installed driver is not proof of an active adapter.
- This source is not a signed APK. Windows, Android and visual acceptance remain pending.
