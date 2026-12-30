<div align="center">

<img src="assets/desklink-logo.svg" width="92" alt="DeskLink logo">

# DeskLink

**Turn a spare Android phone into a dedicated control panel for your Windows PC.**

[![Android release](https://img.shields.io/badge/Android-v0.13.4-7edfc3)](https://github.com/ShivaanshKanchan2006/desklink/releases)
[![Windows release](https://img.shields.io/badge/Windows-v0.13.1-0078D4)](https://github.com/ShivaanshKanchan2006/desklink/releases)
[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4)](#quick-start)
[![Android](https://img.shields.io/badge/Android-8.0%2B-3DDC84)](#quick-start)
[![Local first](https://img.shields.io/badge/network-local%20first-475569)](#privacy--security)

DeskLink is a native Android companion app for Windows. It lets you monitor system performance, launch shortcuts, control media and receive notifications over your local network without a cloud account.

</div>

**[Download DeskLink](https://github.com/ShivaanshKanchan2006/desklink/releases)** · [Setup guide](#quick-start) · [Screenshots](#screenshots) · [Integrations](#optional-integrations)

<div align="center">
  <img src="docs/screenshots/home-landscape.webp" alt="DeskLink landscape dashboard with app shortcuts, ASUS operating modes, GPU mode and live system metrics" width="960">
  <p><sub>Connected dashboard · Glass theme · Landscape</sub></p>
</div>

## Features

| Feature | Capabilities |
| --- | --- |
| **Dashboard** | Pinned shortcuts, quick controls, manual refresh, portrait and landscape layouts, Glass and AMOLED themes. |
| **Custom shortcuts** | Launch apps, websites, files and folders; send hotkeys, run approved commands and create macros. Organize shortcuts into Gaming, Coding, Study and General profiles. |
| **System monitoring** | CPU, RAM, storage, battery, network, temperatures and processes, with separate metrics for integrated and discrete GPUs and historical graphs. |
| **ASUS laptop controls** | Monitor fan speeds, temperatures and firmware modes. Switch supported operating and GPU modes directly or through Armoury Crate. |
| **Remote control** | Touchpad, scrolling, keyboard input, media playback, volume and mute. |
| **Clipboard and files** | Share clipboard text manually or sync while the clipboard page is open. Transfer files in both directions through a dedicated folder. |
| **Notifications** | System alerts, Windows notifications via an optional bridge, task alerts, search, filters and read status. |
| **Automation** | Experimental Hermes and ChatGPT web integrations, plus a local command-line alert sender. |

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

## Quick start

Download the Windows host and Android app from [GitHub Releases](https://github.com/ShivaanshKanchan2006/desklink/releases). Neither requires development tools or manual compilation.

| Device | Download | Requirements |
| --- | --- | --- |
| PC | [**DeskLink.exe**](https://github.com/ShivaanshKanchan2006/desklink/releases/tag/windows-v0.13.1-build.1.1) | Windows 10 or 11 (x64) |
| Phone | [**DeskLink-v0.13.4.apk**](https://github.com/ShivaanshKanchan2006/desklink/releases/tag/android-v0.13.4-build.1.1) | Android 8.0 or later |

### 1. Install on Windows

1. Download `DeskLink.exe` from the latest **Windows** release.
2. Close any existing DeskLink instance, then run the executable.
3. Find the DeskLink icon in the Windows system tray. Check the hidden icons menu if necessary.
4. Left-click to open the control panel and use **Permissions** or **Connection** to configure access and startup. Right-click for pairing, transfers or quitting.

DeskLink installs under `%LOCALAPPDATA%\DeskLink\bin`. To update, close DeskLink and run the newer executable. Existing pairing information, shortcuts and settings are retained.

> [!NOTE]
> The Windows executable is currently unsigned. Before running it, verify its SHA-256 checksum against the checksum published with the release.

To enable Windows notification mirroring, follow the [notification bridge setup](notification-bridge/README.md). The bridge is optional.

### 2. Install on Android

1. Download the APK from the latest **Android** release.
2. Open the APK on your phone and allow installation from your download app if prompted.
3. Launch DeskLink.

> [!IMPORTANT]
> Android preview builds use temporary signing keys. If Android rejects an update due to a signing certificate mismatch, export your layout and profiles, uninstall the old version, install the new APK and pair again. Uninstalling removes local app data.

### 3. Pair your devices

1. Connect both devices to the same Wi-Fi network, phone hotspot or USB-tethered network.
2. On the laptop, right-click the DeskLink tray icon to view the pairing information.
3. On the phone, tap **Find laptop** or enter the laptop's IP address and port (`8765` by default).
4. Enter the pairing key and verify the TLS certificate fingerprint, then connect.
5. Enable the features you want to use under **DeskLink → Permissions** on Windows. The **Integrations** tab manages the notification bridge and experimental AI alerts.

### Connection troubleshooting

- Make sure DeskLink is running on Windows and both devices can reach each other.
- Allow TCP port `8765` for the connection and UDP port `8766` for optional LAN discovery, only on your intended private network.
- If discovery fails, enter the laptop's address manually. Do not expose DeskLink directly to the internet.
- If the tray is unavailable, stop the host and run `DeskLink.exe --configure` from a terminal.

## Optional integrations

| Integration | Setup |
| --- | --- |
| Windows notification mirroring | [Automatic notification bridge setup](notification-bridge/README.md). Once installed and authorized, the bridge runs automatically in the background when mirroring is enabled. |
| Hermes alerts (experimental) | Select **Open DeskLink → Integrations → Install Hermes alerts** on Windows, then `hermes plugins enable desklink-alerts` and restart Hermes. |
| ChatGPT web alerts (experimental) | Select **Open DeskLink → Integrations → Install Firefox / Zen ChatGPT alerts** on Windows and load the temporary extension in Firefox/Zen as documented. Desktop-app replies are not supported by this integration. |
| Custom automation | Select **Send test notification** in DeskLink → Integrations to verify the AI inbox or use the local alert sender. |

> [!NOTE]
> Parts of the Hermes and ChatGPT alert pipeline are covered by automated tests. End-to-end testing on paired Windows and Android devices is still pending, and compatibility across Hermes and browser versions is not guaranteed.

See the [integration guide](integrations/README.md) for setup, limitations and removal instructions.

To send an alert from a local script or task:

```powershell
DeskLink.exe --send-alert "Build finished" "Check the result on the laptop." --source Automation --level success
```

## Hardware and ASUS support

DeskLink uses Windows graphics counters and DXGI, with optional NVIDIA and LibreHardwareMonitor readings. Sensor availability depends on hardware, drivers, power state and firmware. Unsupported or inaccessible readings are displayed as unavailable.

App shortcuts can use icons retrieved from the Windows host. Website shortcuts can retrieve icons over HTTPS without sharing pairing credentials. When an icon is unavailable, DeskLink uses the selected fallback icon.

ASUS controls must be enabled on the Windows host. Mode changes are verified against firmware readings where supported, and compatibility depends on the installed Armoury Crate version. Turbo requires AC power. Some GPU modes require completing the change in Armoury Crate itself. DeskLink does not perform automatic reboots, process killing, overclocking or unsupported fan-curve writes.

If sensors or controls are missing on a supported ASUS laptop, check Armoury Crate and ASUS System Control Interface.

## Privacy & security

- No mandatory cloud service, account, analytics or subscription.
- TLS certificate pinning and high-entropy pairing authentication; the pairing secret is not broadcast by LAN discovery.
- Sensitive remote actions require permissions configured on the Windows host. Higher-risk shortcuts require local approval.
- Windows notification sharing requires permission in both Windows and DeskLink. The bridge reads supported toast text, not private Windows databases.
- File transfers are limited to the dedicated transfer directory; no arbitrary filesystem browsing or automatic execution.
- Clipboard synchronization is optional and foreground-only.
- The optional AI integrations publish generic event metadata, not conversation contents.

Pairing data, keys, logs and transferred files are excluded from version control. Keep `%LOCALAPPDATA%\DeskLink` intact during upgrades and do not share its contents. Run the host without administrator privileges.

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
- **Optional bridge** — C# UWP helper for Windows notification access.
- **Optional integrations** — Hermes lifecycle plugin and a Firefox-family extension with a native messaging host.

## Project layout

```text
android/                 Native Android companion
host/                    Windows server, tray and hardware/control modules
notification-bridge/     Optional UWP notification helper
integrations/            Optional Hermes and browser integrations
tests/                   Regression and browser-observer tests
docs/                    Documentation, screenshots and device acceptance checklist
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

See the [device acceptance checklist](docs/VALIDATION.md) for Windows, Android and integration smoke tests.

## Project status

I built DeskLink as a personal companion for my laptop and shared it here for anyone who finds it useful.

The project is still in development. The Windows executable bundles the host and optional notification bridge (v0.6.1.0). Builds and regression tests are automated, but hardware-specific controls and Windows background registration still need testing on the target device. Android preview updates may require reinstallation due to signing.

## Credits

Third-party names and logos belong to their respective owners. DeskLink is an independent project and is not affiliated with those products or their developers. The app includes icons from [Lucide](https://lucide.dev/) under its [license](android/third-party/LUCIDE-LICENSE.txt).
