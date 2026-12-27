# DeskLink 0.10.1 — Local Windows + native Android companion

Native Android dashboard, remote control, secure LAN file/clipboard sharing, notification inbox, hybrid GPU monitoring and Windows tray controls. All core functionality remains local-first: no cloud account, paid API, webview, Electron, or new Python runtime dependencies. The optional Windows notification bridge uses the native Windows notification API.

## Windows tray hotfix (0.5.1)

If the tray popup is unavailable, stop the host and run `Configure-DeskLink.cmd`. Choose a numbered setting, confirm enabling, then press S to start the host. The Android 0.5.0 build remains compatible. See WINDOWS-FIX.md.

## Android 0.10.1 shortcut save hotfix

Fixes the shortcut editor error "The key must be an application-specific resource id". The Pin checkbox is now captured as a normal boolean at Save and passed through the approval callback. A synchronous save error restores the Save button, and polling errors no longer leave an old approval request attached to the dialog. This is an Android-only change; the v0.10.0 Windows host included in this archive remains unchanged. Build and install the Android APK over the existing app with the original signing key. Preserve your app data and pairing.

## Upgrade from v0.9.0

This release updates both the Windows host and the Android application. Stop the old host, extract the new code, and start the new host. Preserve `%LOCALAPPDATA%\DeskLink`, and install the newly built APK over the existing app with the original signing key. Pairing, preferences and shortcuts should remain intact. No new dependencies or permissions are required.

## New in v0.10.0 — desktop command board and AI inbox

- Native automatic landscape navigation rail; shortcut-first Home with large pinned tiles, fast profile switch, compact CPU/RAM/both GPU live rows, battery/network and recent alert. Rotation adapts every main page; landscape System, Shortcuts, Control, Inbox and Settings use dedicated split layouts. Screen orientation can be locked in Settings.
- Inbox now includes an AI filter, completion/unread/severity filters, search, local read status, unread count, mark-all-read and alert detail. Android system alerts group AI separately and open the matching inbox. The original Windows notifications mirror remains opt-in.
- Optional Hermes lifecycle plugin for finished responses, supported task-completed and input-request hooks; optional experimental Firefox/Zen add-on for detected ChatGPT web response endings. No additional host/mobile dependencies, analytics, public port or conversation content sharing. See [AI notification setup](../integrations/README.md).
- Test with `Test-DeskLink-Alert.cmd`. Both optional integrations must be installed and tested locally; ordinary ChatGPT desktop responses are not guaranteed to emit a Windows notification. See V10-VALIDATION.md.

## New in v0.9.0 — operating modes and manual refresh

- Prefer Armoury Crate's installed external operating-mode service interface when the currently running helper, executable path, session, service state, registry capability mask and lock status match. Silent/Performance/Turbo requests are allowlisted, Turbo still requires AC, and success requires the service's published selected mode to match. This is an undocumented version-dependent interface, not firmware measurement or an official public API. No extra utility, new driver, service shutdown, registry write or elevated host.
- Firmware reading 3 is shown as **Not reported**, not a fourth named mode. If the service is unavailable, the existing allowlisted firmware path continues to require real readback. GPU switching remains unchanged, including Eco safety checks and Armoury Crate handoff for Ultimate/Optimized.
- The top refresh icon coalesces manual requests, wakes the host's hardware sampler and waits briefly for a published updated sample. A mint check means the host reported a fresh sample; an amber warning means only the latest available data could be fetched. Media/files refresh their visible data without clearing entry fields. Idle GPU polling safeguards remain in place.
- The dedicated landscape layout is implemented in v0.10.0.

## Update from earlier versions

1. Stop the old Windows host before starting this version. Extract the new source folder (or update the old source directory). **Keep `%LOCALAPPDATA%\DeskLink` intact**: pairing key, TLS identity, existing shortcuts and previous alert history remain valid.
2. Run `setup-host.cmd` to verify Python dependencies, then `Start-DeskLink.cmd`. The new `Start-DeskLink-Tray.cmd` starts a windowless host instead. Start only one host. A small tray icon should appear (it may be inside the hidden-icons menu).
3. Open `android/` in the same Android Studio environment and build/install the updated APK **over** the existing app using the same signing key. App ID is unchanged and Android version code is 11. You do not need to uninstall or pair again. A signing-key mismatch prevents a normal Android update; rebuilding with the original key keeps data intact.
4. On the laptop, right-click DeskLink's tray icon. Review the optional privileges you actually want: **Remote input**, **Clipboard sharing**, **File transfers**, **Windows notification mirroring**, **Context-aware shortcuts**, **ASUS operating mode and Armoury Crate**, **Media volume controls**, **Process statistics**. They are disabled by default for new installations (existing settings are preserved) to avoid silently expanding the permissions of your existing pairing. Network discovery is enabled by default.
5. If you want full active Windows notification text mirroring, install the optional bridge from `notification-bridge/README.md`. It is not needed for the other features or Hermes alerts.

You can always use manual config as a fallback if the tray fails: stop DeskLink, edit `%LOCALAPPDATA%\DeskLink\config.json`, set the relevant `features` values (`input`, `clipboard`, `files`, `notifications`, `context`, `asus`, `media`, `processes`) to `true`, and restart as your normal user. Do not enable privileges you don't intend to use.

## New in v0.8.0 — approved Superdesign dashboard

- Native Java implementation of the approved Home design, version 4: deep navy, layered bordered cards, slim connection-aware header, scrollable device card, separate Customize and Settings controls, and the original five-tab navigation.
- CPU, RAM, dGPU and iGPU use consistent readable percentages, temperature and dedicated/shared memory labels, and compact real-history sparklines. Firmware mode appears alongside battery and network when supported. No fabricated telemetry or placeholder device information.
- Automatic shortcut density now defaults to two compact horizontal columns on a phone, and scales with width. Saved density, rearranged widgets, per-profile pins, custom shortcuts and landscape desk mode are retained.
- Consistent navy/AMOLED surfaces and mint states across System/ASUS, Shortcuts, Inbox, Settings, Touchpad, Media, Clipboard and Files. Existing controls, confirmation and permissions remain intact.
- Shared palette, recycled chart paths and native controls; no new runtime dependencies, browser engine, analytics service or external design assets. See V08-VALIDATION.md.

## Previous v0.7.0 — profile fix, ASUS responsiveness, and visual polish

- General, Coding, Gaming and Study now control pins only. All actions, including custom shortcuts, remain available in the shared searchable catalog. Explicit profile chips, pin stars and preserved saved order replace the previous collapsed browser and spinner selection race.
- The FX507VV diagnostic returned operating-mode reading 3 (DSTS 0x00010003). DeskLink now treats that as readable but unrecognized, enables the three supported mode requests, and verifies every write. Code 3 is never written or assigned a guessed mode name.
- Verified modes update the dashboard immediately; hardware sampling wakes after a confirmed action, and stale samples cannot overwrite the newly confirmed setting. GPU inventory retries briefly when Standard re-enables the adapter. Eco displays a disabled dGPU placeholder if Windows omits it entirely. No fake readings.
- Streamlined ASUS controls: selected chips, visible in-progress/error messages, one Eco confirmation when needed, no result dialog, and explicit Armoury Crate handoffs for modes which require its intervention.
- Graphite surfaces, mint selection, shorter headers, semantic icon tiles, a consistent native control palette and better profile/shortcut hierarchy. AMOLED preferences, pairing, host actions, existing pins, home ordering and alerts are retained.
- No added runtime dependencies; this is a source release. See V07-VALIDATION.md for tested and untested cases.

## Previous v0.6.0 — ASUS recovery and design refinement

- Read ASUS firmware through the already-installed System Control Interface (`\\.\ATKACPI`) or the WMI provider; recognize the WMI DEVS result field, use read-before-write and verify the actual state afterward. No new driver or dependency is installed.
- If only one graphics adapter is enumerated, supplement DXGI with Windows display-device/driver inventory and previously detected discrete GPU identity. Disabled or sleeping GPUs remain unknown rather than displaying synthetic load or temperature.
- Compact grouped dashboard, actual hardware identity, native outline vector icons, compact profiles/shortcut editor, collapsible ASUS, process and sensor sections, Live/5 min/30 min graph ranges, control panel and inbox polish. Preserve existing pins, theme and layout.
- Run `Diagnose-ASUS.cmd` on Windows if firmware values are still unavailable. Share the generated `ASUS-diagnostic.json` for follow-up. It contains model, installed driver version, provider outcomes, raw read-only endpoint states and graphics inventory (no pairing key, private paths, hostname or full PnP IDs). It makes no firmware changes. Run from the normal user account.
- Validation: 64 host tests pass; Java source syntax and resource XML checked. This environment has no Android SDK or ASUS laptop, so **APK compilation, device rendering and firmware access require local verification**. See V06-VALIDATION.md and design-qa.md.

## Features retained from v0.5.0

- Native compact Home CPU/RAM/iGPU/dGPU cards, quick access, battery/network strip, current-device status. System retains detailed GPU/VRAM/shared-memory readings, temperature, diagnostic sources, 5/30-minute host history (RAM-only, up to 360 samples), on-demand top processes and ASUS controls.
- Ordered favorites in General, Coding, Gaming and Study profiles, pinned shortcuts plus compact custom rows, macro sequences of 1–8 existing approved non-confirmation shortcuts. New macros require local approval and confirmation at run time. Changed/deleted steps invalidate the macro; no nesting, no arbitrary remote shell, no success notification.
- Control contains Touchpad, Media, Clipboard and Files. Media keys, Windows default-output master volume/mute, best-effort active-session metadata on entering Media or tapping Refresh. Explicit text entry/push/pull and existing foreground clipboard sync; transfer progress and cancellation.
- Customize dashboard ordering, density, adaptive shortcut-first landscape display, AMOLED theme, adjustable phone polling (Eco 6 s / Balanced 2.5 s / Live 1.5 s while dashboard is open), grouped inbox dates and local layout backup/restore. Backup excludes tokens, TLS pin, permission grants and executable definitions; host shortcuts remain in existing local config. Arrow controls are used instead of drag handles so reordering is accessible without a new library.
- QR pairing is optional. On laptop: install the small optional package with `.venv\Scripts\python.exe -m pip install qrcode`, right-click tray → Show pairing QR. Scan using your phone's existing QR reader, copy its text and tap Paste scanned pairing QR; this pre-fills address/fingerprint only. Verify the fingerprint on the laptop and type the key manually. No camera permission, secret in QR or mandatory QR dependency. Existing discovery/manual methods remain available.
- Windows-specific data access and mode setting require device testing. No Android SDK or attached Windows ASUS laptop was available for this build; the archive contains source rather than an APK. See V05-VALIDATION.md.

### ASUS TUF / Armoury Crate

DeskLink does not scrape Armoury Crate or ship G-Helper, a hardware driver, or a replacement ASUS service. Via the installed ASUS System Control Interface (ATKACPI first, `root\wmi:AsusAtkWmi_WMNB` fallback), DeskLink reads known DSTS firmware values for CPU temperature, discrete GPU temperature, fan speeds, power/operating mode and GPU configuration. For operating modes, DeskLink additionally uses the installed Armoury Crate external-program interface where available; the service must confirm its selected profile. Both mechanisms are best-effort, not official Armoury Crate public APIs. Unsupported, implausible or missing values remain unavailable; keep the ASUS driver and Armoury Crate installed. LibreHardwareMonitor is optional fallback when needed.

1. Keep Armoury Crate and ASUS System Control Interface installed; start the host as your normal Windows user.
2. Open System → ASUS controls in DeskLink. Reading sensors needs no control permission. Check CPU/package temperature, dGPU temperature, fan RPM, operating and GPU firmware mode against Armoury Crate.
3. Use Configure-DeskLink.cmd or right-click DeskLink tray → enable ASUS operating mode and Armoury Crate. Silent, Performance, Turbo prefer the verified Armoury Crate service when its external mode capability is exposed, otherwise use the existing allowlisted firmware path and require readback; Turbo requires AC power. If firmware access is denied, use Armoury Crate normally, **do not elevate DeskLink**.
4. Standard/Eco use direct firmware requests only where supported; Eco requires verified absence of a connected dGPU display and live dGPU contexts/allocated dedicated memory, otherwise opens Armoury Crate. Ultimate and Optimized open Armoury Crate on the laptop for the final selection and any restart or AC/battery policy. No automatic reboot, process killing, power limits, overclocking or custom fan curves. Armoury Crate profiles may subsequently override firmware state. The displayed GPU firmware configuration does not distinguish Armoury Crate's software-managed Optimized policy from its current underlying Standard/Eco state.
5. Intel iGPU and NVIDIA dGPU use Windows DXGI/WDDM counters; NVIDIA SMI is a supplementary source. On ASUS machines, no NVIDIA CLI queries during verified Eco; default idle polling is skipped except on AC when the ASUS firmware is unavailable and NVIDIA is used as a fallback. Set `"nvidia_idle_poll": true` explicitly if you need fallback readings while idle, accepting possible GPU wake. Set `"asus_sensors": false` to disable this sensor source, `"nvidia_poll": false` to fully disable NVIDIA CLI. No extra background app is required.

References: [ASUS Armoury Crate introduction](https://www.asus.com/support/faq/1043747/), [G-Helper ASUS firmware interface](https://github.com/seerge/g-helper/blob/main/app/AsusACPI.cs), [Microsoft Windows media API](https://learn.microsoft.com/en-us/uwp/api/windows.media.control.globalsystemmediatransportcontrolssessionmanager.requestasync).

## v0.4.0 audit and optimization (retained)

- One bundled dashboard request per refresh, with only the requested metrics/inbox content; one cursor-based background-alert request. Older host endpoints remain supported.
- Stable native dashboard cards and graphs update values in place, with no full card redraw on each sensor tick. Home, shortcuts, Settings and inbox have less redundant text, consistent navigation, compact GPU/memory panels, and paginated notification history.
- Active dashboard refresh approximately every 2.5 seconds; other pages approximately every 5 seconds. Offline polling backs off. Basic system sampling approximately every 1 second active / 3 seconds idle. Hardware collection approximately every 4 seconds while the dashboard is active and every 15 seconds while idle, with NVIDIA CLI queries at most every 8/30 seconds respectively and missing sensor providers retried less often. Windows GPU counters remain separate for Intel and NVIDIA. Cached NVIDIA readings are identified, and unavailable numbers stay unavailable.
- Shortcut launches have separate bounded dispatch from polling, no successful-action notification or toast, and cancelled pending approvals no longer install a shortcut. The laptop approval dialog may remain until dismissed; until then another risky request is not accepted.
- Improved touchpad delta handling, input queue lifecycle, clipboard sync failure recovery, transfer listing and file picker protections.
- Secure host bounds: at most 16 concurrent request workers, short TLS handshake timeout, bounded concurrent transfers, atomic configuration writes and rotating tray logs. Repeated threshold alerts are limited to one per five minutes per threshold. Setup and pairing permissions are preserved.
- Windows notification text is hidden on disconnect, local disable, or an expired bridge snapshot. The optional updated bridge registers a 15-minute heartbeat as well as notification-change triggers. Background execution is OS-dependent, so reopen the bridge if necessary. The host expires snapshots after 45 minutes; older helper versions should be upgraded if you use this feature.
- Native Android notification groups and an icon designed for the notification shade. Forgetting a laptop clears its copied notifications. Routine host startup no longer adds an inbox entry.

See AUDIT.md for a component-by-component review and VALIDATION.md for test results and device acceptance checks.

## Existing companion features

- **Device discovery and reconnect:** discover nearby hosts on the same LAN using a small UDP broadcast; reconnect to a previously pinned host when its local address changes. No pairing secret is transmitted over discovery. First pairing still requires the certificate fingerprint and token copied from the laptop itself; discovery fills only the address. If broadcast is blocked, manual address entry is always available.
- **Remote touchpad and keyboard:** relative pointer movement, single/double/right click, two-finger scrolling, Unicode text, common keyboard keys and hotkeys. Movement messages are coalesced; remote input must be explicitly enabled locally. Normal Windows controls apply, and elevation/lock screen are not bypassed.
- **Clipboard:** explicit push/pull of plain text, plus optional two-way foreground sync on the Clipboard page. Initial sync establishes a baseline, and concurrent changes require the user to pick a direction. Android background clipboard reading is intentionally absent. Clipboard content is not saved by DeskLink. Maximum 8192 characters.
- **File exchange:** Android system file picker/save dialog, authenticated streaming over TLS, dedicated laptop transfer directory, duplicate-name handling without overwrite, limited file size and no arbitrary filesystem browsing. Files are never auto-executed. Use the tray menu to open the laptop transfer folder and place files you intend to share there.
- **Windows notification mirror:** optional native UWP permissioned bridge, separate Windows inbox, optional copied Android notifications, active-state updates and removal sync. Active Windows toast text only; not interactive Windows actions, rich images, replies or remote dismissal.
- **Customizable Home:** choose visible widgets, reorder them, change shortcut grid density, pin shortcuts. Context widget shows matching shortcuts for the currently focused Windows executable (when enabled); edit a custom shortcut to set the executable context, e.g. `Code.exe`. No window-title collection.
- **Windows tray and launch at sign-in:** native notification-area menu for pairing details, transfer and config folders, new permissions, autostart, and quit. Starts under the current Windows user using HKCU Run, not a system service. Enable "Start with Windows" from the tray only after moving DeskLink to its intended permanent location. If upgrading to a new folder and startup was previously enabled, toggle it off and back on from the new host to update the registered path.
- **UI:** new native Control page with Remote/Clipboard/Files, separate Windows and DeskLink inbox sources, customizable home, distinct app icon, cleaner navigation with accessible settings in the top corner. Keeps v0.2.0 quiet shortcut feedback, multi-GPU system monitor, editable shortcuts and approval safety.

## Standard installation

Install Python 3.10+ for Windows (`py -3` or `python`), then run `setup-host.cmd` (creates `.venv` and installs `psutil`, `cryptography`, and Windows-only `pywin32`). No new required runtime dependencies in v0.5.0. Start the host as your normal user. Do not elevate the main host. The console displays the address, pairing secret and TLS certificate fingerprint; the tray's Show pairing information menu offers the same details. In windowless mode logs go to `%LOCALAPPDATA%\DeskLink\host.log`.

For Android use the native Java source in `android/`: Android SDK Platform 35, Android Gradle Plugin 8.7.3, Gradle 8.9, JDK 17-compatible tooling. Open the folder in Android Studio. If Studio needs a wrapper, use `gradle wrapper --gradle-version 8.9` from the `android/` directory. Build with Android Studio's Generate APKs menu or `gradlew.bat assembleDebug`. Install the APK at `android/app/build/outputs/apk/debug/app-debug.apk`; Android 8.0+ intended. The source archive intentionally has no built APK, Gradle distribution or heavy UI frameworks.

## Pairing, Wi-Fi, hotspot and firewall

Connect the laptop/phone to the same private Wi-Fi or phone hotspot, or a mutually reachable USB-tethered local network. Peer isolation can prevent connectivity. Open the app's Settings or Connect laptop, use Find laptop or enter the active laptop network adapter's address manually. Copy the pairing key and verify/enter the certificate fingerprint from the laptop; discovery broadcasts are not authenticated and must not establish trust. The TLS certificate is verified before the pairing key is sent. If the laptop IP changes, the app verifies new candidates with the existing pinned certificate and preserves the secret; manual Change address is the fallback. The background Android alert service also attempts discovery after connectivity failures. Never expose DeskLink to the internet.

Host listens on TCP 8765 and UDP 8766 by default. If Windows Firewall prompts, allow private networks only. If necessary, open Administrator PowerShell for these **local-subnet/private-profile** rules, then run DeskLink as a normal user:

```powershell
New-NetFirewallRule -DisplayName 'DeskLink Private LAN' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8765 -Profile Private -RemoteAddress LocalSubnet
New-NetFirewallRule -DisplayName 'DeskLink Discovery Private LAN' -Direction Inbound -Action Allow -Protocol UDP -LocalPort 8766 -Profile Private -RemoteAddress LocalSubnet
```

If hotspot is classified public, keep the firewall private rather than opening it broadly; use a trusted network configuration. To disable LAN discovery, set `"discovery": false` in the host config and restart. TCP manual pairing continues to work.

## File transfers, remote control and privacy

Enable the corresponding permission in the Windows tray first. The file transfer folder is `%LOCALAPPDATA%\DeskLink\Transfers`; the phone can only list/download normal files from that folder and upload into it. Put only files intended for your paired device into it. No directory browsing or deleting from the phone. Names containing traversal, alternate data stream syntax, device names or hidden partial filenames are rejected. Existing files are not overwritten. Max each 256 MiB, two simultaneous uploads and two simultaneous downloads. The list shows the latest 300 files. Android downloads stage into its private cache before saving through the system document picker; partial cached files are deleted on completion/error. No background clipboard reading or automatic file opening. Input applies to the active normal-user Windows desktop and may not work on locked or elevated windows. Do not attempt to bypass Windows security boundaries.

Use the four-tab Control page. Touchpad: drag to move, tap to click, two fingers to scroll; dedicated mouse buttons and a text field/common keys are below. Clipboard: manually send/copy, or opt in to live syncing while you stay on that page. Files: Send file or Save a listed item using Android's document picker. For file/clipboard/control access, the phone cannot remotely turn on permissions; you must enable them on the laptop. Disable anytime from tray. The context option only collects the active executable name.

## Windows notifications

The optional Windows bridge is needed for native Windows toast mirroring. See **`notification-bridge/README.md`** for local build, Windows permission, foreground/background registration and testing. It uses Windows `UserNotificationListener` with the `userNotificationListener` application manifest capability. Core DeskLink does not require Visual Studio or this bridge at runtime. It reads the helper's local active notification snapshot; no cloud, no Windows notification database scraping. Tray permission + helper Windows permission are both required. OS background scheduling may delay snapshots, so reopen/refresh the bridge if the mirror becomes stale. Turning off the local tray permission immediately stops sharing; helper Disable also erases the local snapshot.

Android Settings: enable Background alerts if desired, then separately enable "Android alerts for Windows notifications". The Windows inbox mirrors available active toast text; the Android shade receives new copies after an initial baseline, and removes copies when the snapshot no longer contains them. Copies are marked private on the lock screen. The existing DeskLink inbox remains for monitoring and Hermes alerts. The mirror does not cover Windows notification interaction, direct reply, images or remote dismissal. Existing Windows notifications are not all pushed at once.

## Hardware monitoring

DXGI enumerates graphics adapters and memory capabilities; Windows GPU engine/adapter-memory counters read per-adapter data, NVIDIA SMI supplements compatible GPUs, and optional LibreHardwareMonitor provides CPU package temperature and other sensors. Separate Intel iGPU shared memory and NVIDIA dGPU VRAM readings. Missing values appear as `—` instead of fake measurements. GPU power mode, WDDM counters, sensor drivers and firmware may affect availability.

If ASUS firmware and other CPU sensors cannot provide CPU temperature, optionally download LibreHardwareMonitor only from https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases . Enable its local web server bound to **127.0.0.1** port 8085 (or compatible WMI sensor provider). Do not expose it on the LAN or disable security protections to run a blocked sensor driver. If the utility needs elevation, elevate only the sensor utility, not DeskLink. If the web server version can't bind to localhost, use a compatible release or leave it off. DeskLink reads `http://127.0.0.1:8085/data.json` and tries older WMI bridges. Sensor diagnostics page displays the provider. Set `lhm_port` if changed. Set `nvidia_poll:false` in host configuration to keep NVIDIA CLI polling off if it wakes the discrete GPU; Windows adapter counters still operate. `gpu_monitor:false` disables GPU readings.

## Shortcuts and automation

In Shortcuts → + New, choose an installed Start menu app, website, absolute local file/folder, keyboard hotkey, full `.exe` path with JSON string-array arguments or macro sequence. Riskier new paths, commands and hotkeys require the laptop's approval dialog. App-only remote requests cannot execute arbitrary supplied shell commands. Long-press a shortcut to pin to Home/edit/delete custom items. Optional context is an executable name, not a window title. Configure context permissions in tray, then set `Code.exe`, `zen.exe`, etc., or choose currently active app in editor. Context shortcuts are surfaced on Home when the named application is focused; all shortcuts remain in the Shortcuts page.

Quiet shortcut feedback from 0.2.0 remains: no successful-action toast or notification, actual failures appear and identical failures are grouped. Set CPU/GPU thresholds in `alerts.cpu_temp_c`/`alerts.gpu_temp_c` if desired. Send script/automation notifications from the laptop with the existing helper:

```powershell
.\.venv\Scripts\python.exe .\host\send_alert.py "Task finished" "Project analysis complete" --source Hermes --level success
```

The endpoint is host loopback-only and uses the local certificate pin.

## Local configuration and security

`%LOCALAPPDATA%\DeskLink\config.json` and PEM files preserve existing pairing/shortcuts. Edit config only while the host is stopped. `features` permissions are managed in the tray and persisted. Keep your pairing secret private. TLS certificate pinning and a high-entropy bearer key protect the connection. Extra privileges default disabled; the paired phone cannot enable them. Local UDP only provides discovery metadata, not an authentication mechanism. Never forward ports. Stop the host and run `Reset-Pairing.cmd` to rotate the key if compromised; pair again. Startup is optional and can be removed from tray or Windows Startup Apps.

## Test status

64 host tests pass here, including real TLS request authentication/streaming round trips, real UDP discovery, receive-path restrictions, local permission gates, existing telemetry fixtures, shortcuts and inbox. Seven Java sources and Android/Windows project XML parsed. This development environment lacks a physical Windows/Android device, Android SDK and Windows UWP build tooling; no full APK/MSIX build or real-device verification has been completed. See `VALIDATION.md` for acceptance tests and limitations.
