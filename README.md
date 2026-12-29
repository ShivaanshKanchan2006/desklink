<div align="center">

<img src="assets/desklink-logo.svg" width="92" alt="DeskLink logo">


# DeskLink

**Turn a spare Android phone into a dedicated control panel for your Windows PC.**

[![Android release](https://img.shields.io/badge/Android-v0.13.4-7edfc3)](https://github.com/ShivaanshKanchan2006/desklink/releases)
[![Windows release](https://img.shields.io/badge/Windows-v0.13.1-0078D4)](https://github.com/ShivaanshKanchan2006/desklink/releases)
[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4)](#quick-start)
[![Android](https://img.shields.io/badge/Android-8.0%2B-3DDC84)](#quick-start)
[![Local first](https://img.shields.io/badge/network-local%20first-475569)](#privacy--security)

A native, shortcut-first companion for monitoring your computer, launching actions, managing media and keeping important notifications in view — without a cloud account.

</div>

**[Download DeskLink](https://github.com/ShivaanshKanchan2006/desklink/releases)** · [Setup guide](#quick-start) · [Screenshots](#screenshots) · [Integrations](#optional-integrations)

<div align="center">
  <img src="docs/screenshots/home-landscape.webp" alt="DeskLink landscape dashboard with app shortcuts, ASUS operating modes, GPU mode and live system metrics" width="960">
  <p><sub>Connected dashboard · Glass theme · Landscape</sub></p>
</div>

## What it does

| Feature | Capabilities |
| --- | --- |
| **Command board** | Glass-inspired dashboard, pinned shortcuts, Gaming/Coding/Study/General profiles, portrait and landscape layouts, quick refresh. |
| **Custom shortcuts** | Launch installed programs, websites, files and folders; send hotkeys, run approved executable commands, or chain actions into macros. |
| **System monitoring** | CPU, RAM, storage, battery, network, temperature and process statistics, separate integrated and discrete GPU utilization and memory, historical graphs. |
| **ASUS laptop controls** | Read supported temperatures, fan speeds and firmware modes; request Silent, Performance and Turbo or supported GPU mode changes. Some modes hand off to Armoury Crate. |
| **Remote control** | Touchpad, scrolling, keyboard input, media playback, volume and mute. |
| **Clipboard and files** | Explicit text clipboard sharing, optional foreground sync, and bidirectional file transfers through a dedicated folder. |
| **Notification center** | System alerts, Windows toast mirroring through an optional bridge, AI/task events, filters, search and read status. |
| **Automation integration** | Experimental Hermes hooks, experimental ChatGPT web completion detection for Firefox-family browsers and a local script-based alert sender. |

## Screenshots

<table>
  <tr>
    <th>Home</th><th>System</th><th>Shortcuts</th><th>Remote control</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/home-portrait.webp" width="195" alt="Portrait home dashboard and quick controls"></td>
    <td><img src="docs/screenshots/system-portrait.webp" width="195" alt="CPU, RAM and separate integrated and discrete GPU metrics"></td>
    <td><img src="docs/screenshots/shortcuts-portrait.webp" width="195" alt="Shortcut profiles and custom app shortcuts"></td>
    <td><img src="docs/screenshots/control-portrait.webp" width="195" alt="Remote touchpad and keyboard controls"></td>
  </tr>
</table>

<details>
<summary>More landscape views and AMOLED theme</summary>

<table>
  <tr><th>System and ASUS control</th><th>AMOLED home</th></tr>
  <tr>
    <td><img src="docs/screenshots/system-landscape.webp" width="480" alt="Landscape system monitoring and ASUS laptop controls"></td>
    <td><img src="docs/screenshots/amoled-landscape.webp" width="480" alt="AMOLED black dashboard with app shortcuts and quick controls"></td>
  </tr>
</table>

</details>

## Architecture

```mermaid
flowchart LR
  Phone["Android companion<br/>Native Java"] <-->|"Pinned HTTPS · local network"| Host["Windows host<br/>Python + native tray"]
  Host --> Stats["Windows metrics / ASUS / GPU"]
  Host --> Controls["Shortcuts · input · media · files"]
  Host -->|Silent refresh request| Bridge["Optional UWP notification bridge"]
  Bridge -->|Local snapshot| Host
  AI["Hermes / browser / automation"] -->|Local authenticated alerts| Host
```

- **Windows host** — Python, psutil, cryptography, pywin32 and native Windows interfaces.
- **Android companion** — Java, Android SDK 35, native views, no WebView or heavyweight UI framework.
- **Optional bridge** — C# UWP app for permissioned Windows notification access.
- **Optional integrations** — lightweight Hermes lifecycle plugin and Firefox-family extension/native messaging host.

## Quick start

No development tools or manual compilation are required. Download both apps from [GitHub Releases](https://github.com/ShivaanshKanchan2006/desklink/releases).

| Device | Download | Requirements |
| --- | --- | --- |
| PC | [**DeskLink.exe**](https://github.com/ShivaanshKanchan2006/desklink/releases/tag/windows-v0.13.1-build.1.1) | Windows 10 or 11 (x64) |
| Phone | [**DeskLink-v0.13.4.apk**](https://github.com/ShivaanshKanchan2006/desklink/releases/tag/android-v0.13.4-build.1.1) | Android 8.0 or later |

### 1. Install on Windows

1. Download `DeskLink.exe` from the latest **Windows** release.
2. Close any older running instance of DeskLink, then double-click the executable.
3. Find the DeskLink icon in the Windows system tray (check the hidden icons menu if necessary). Left-click to open its settings. Right-click for pairing, transfers, or quitting.
4. Left-click the icon and open **Permissions** or **Connection** to configure access and startup with Windows.

DeskLink installs itself under `%LOCALAPPDATA%\DeskLink\bin`. Repeating these steps updates the existing installation and retains pairing, shortcuts and settings.

> [!NOTE]
> The Windows executable is currently unsigned. Verify its SHA-256 checksum against the release's checksum file before running it.
> For notification mirroring, see the [optional notification bridge setup](notification-bridge/README.md). The core app does not require the bridge.

### 2. Install on Android

1. Download the APK from the latest **Android** release.
2. Open the APK on your phone and allow installation from your download app if prompted.
3. Launch DeskLink.

> [!IMPORTANT]
> Android previews use temporary signing keys. If an update is rejected because the signing certificate differs, export your layout and profiles before uninstalling the old app, installing the new APK and pairing again. Uninstalling removes app-only data.

### 3. Pair your devices

1. Connect both devices to the same reachable Wi-Fi network, phone hotspot or USB-tethered network.
2. On the laptop, right-click the DeskLink tray icon to view the pairing information.
3. On the phone, tap **Find laptop** or enter the laptop's reachable IP address and port (`8765` by default).
4. Enter the pairing key and verify the TLS certificate fingerprint, then connect.
5. Enable additional permissions in **DeskLink → Permissions** as needed. The **Integrations** tab manages notification access, relay installation, and experimental AI alerts. Grant Windows notification access once if needed; the relay runs silently afterward.

You're ready to use the dashboard, shortcuts, system monitoring and remote controls.

### Connection troubleshooting

- Make sure DeskLink is running on Windows and both devices can reach each other.
- Allow TCP port `8765` for the connection and UDP port `8766` for optional LAN discovery, only on your intended private network.
- If discovery fails, enter the laptop's address manually. Do not expose DeskLink directly to the internet.
- If the tray is unavailable, stop the host and run `DeskLink.exe --configure` from a terminal.

## Optional integrations

| Integration | Setup |
| --- | --- |
| Windows notification mirroring | [Automatic notification bridge setup](notification-bridge/README.md). Once deployed and authorized, the bridge starts automatically with DeskLink when mirroring is enabled. Windows handles background notification changes. |
| Hermes alerts (experimental) | Select **Open DeskLink → Integrations → Install Hermes alerts** on Windows, then `hermes plugins enable desklink-alerts` and restart Hermes. |
| ChatGPT web alerts (experimental) | Select **Open DeskLink → Integrations → Install Firefox / Zen ChatGPT alerts** on Windows and load the temporary extension in Firefox/Zen as documented. Detection is experimental and does not cover ordinary desktop-app replies. |
| Custom automation | Select **Send test notification** in DeskLink → Integrations to verify the AI inbox or use the local alert sender. |

> [!NOTE]
> The Hermes and ChatGPT web integrations have automated regression coverage for parts of the alert pipeline, but have not been fully validated end to end on a real paired Windows/Android setup. They are optional and may not work with every Hermes or browser version.

Full setup, limitations and uninstall instructions are in [integrations/README.md](integrations/README.md).

```powershell
DeskLink.exe --send-alert "Build finished" "Check the result on the laptop." --source Automation --level success
```

## Hardware and ASUS support

DeskLink uses Windows graphics counters and DXGI, with optional NVIDIA and LibreHardwareMonitor readings. Missing or inaccessible measurements remain unavailable rather than being fabricated. Support depends on hardware, drivers, power state and firmware.

Custom app and website shortcuts can use automatic artwork. The Android app requests a saved app’s icon from the paired Windows host; HTTPS website icons are retrieved directly from the website without sending pairing credentials. Missing, unsupported, or inaccessible artwork falls back to the selected icon.

On compatible ASUS laptops, mode controls are opt-in and require verification. The Armoury Crate operating-mode interface is version dependent; firmware readback is used where supported. Turbo requires AC power. Some GPU modes require completing the change in Armoury Crate itself. DeskLink does not perform automatic reboots, process killing, overclocking or unsupported fan-curve writes.

If supported sensors or modes are unavailable, check Armoury Crate and ASUS System Control Interface; DeskLink displays unavailable data without guessing.

## Privacy & security

- No mandatory cloud service, account, analytics or subscription.
- TLS certificate pinning and high-entropy pairing authentication; the pairing secret is not broadcast by LAN discovery.
- Sensitive remote actions are gated by locally managed permissions; riskier shortcuts require local approval.
- Windows notification sharing requires explicit Windows and DeskLink consent. The bridge reads supported toast text, not private Windows databases.
- File transfers are limited to the dedicated transfer directory; no arbitrary filesystem browsing or automatic execution.
- Clipboard synchronization is optional and foreground-only.
- The optional AI integrations publish generic event metadata, not conversation contents.

Runtime pairing data, keys, logs and transfer files are kept out of version control. Keep `%LOCALAPPDATA%\DeskLink` intact during upgrades; do not commit or share its contents. Start the host without elevation.

## Project layout

```text
android/                 Native Android companion
host/                    Windows server, tray and hardware/control modules
notification-bridge/     Optional UWP notification helper
integrations/            Optional Hermes and browser integrations
tests/                   Regression and browser-observer tests
docs/                    Device acceptance checklist
.github/workflows/       Automated Windows EXE, notification bridge and Android APK builds
```

## Development and testing

### Build from source

**Windows:** Create a Python 3.11+ virtual environment, install `host/requirements.txt` and run the tray host:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r host/requirements.txt
.\.venv\Scripts\python.exe host/launcher.py --tray
```

**Android:** Use JDK 17, Android SDK 35, Gradle 8.9 and Android Gradle Plugin 8.7.3. From `android/`, run:

```sh
gradle :app:assembleRelease
```

You can also open `android/` in Android Studio.

### Run tests

From the repository root, after installing the host dependencies:

```sh
python -m unittest discover -s tests
node --test tests/chatgpt-observer.test.js
```

See the [device acceptance checklist](docs/VALIDATION.md) for Windows, Android and integration smoke tests. Older release notes remain available in Git history.

## Project status

Current source: Android **v0.13.4**, Windows host **v0.13.1**, notification bridge **v0.6.1.0**. I built DeskLink as a personal companion for my laptop and shared it here for anyone who finds it useful. The Windows executable embeds the bridge and standalone host. Build checks are automated, but laptop-specific hardware support and Windows background registration require verification on the target device. Android preview updates may require reinstalling because of signing.

## Credits

Third-party product names and logos belong to their respective owners. DeskLink is not affiliated with those products. The app includes icons from [Lucide](https://lucide.dev/) under its [license](android/third-party/LUCIDE-LICENSE.txt).
