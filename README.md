<div align="center">

# DeskLink

**Turn a spare Android phone into a dedicated control panel for your Windows PC.**

[![Android release](https://img.shields.io/badge/Android-v0.13.3-7edfc3)](https://github.com/ShivaanshKanchan2006/desklink/releases)
[![Windows release](https://img.shields.io/badge/Windows-v0.13.0-0078D4)](https://github.com/ShivaanshKanchan2006/desklink/releases)
[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4)](#quick-start)
[![Android](https://img.shields.io/badge/Android-8.0%2B-3DDC84)](#quick-start)
[![Local first](https://img.shields.io/badge/network-local%20first-475569)](#privacy--security)

A native, shortcut-first companion for monitoring your computer, launching actions, managing media and keeping important notifications in view — without a cloud account.

</div>

**[Download DeskLink](https://github.com/ShivaanshKanchan2006/desklink/releases)** · [Setup guide](#quick-start) · [Integrations](#optional-integrations) · [Device checklist](docs/VALIDATION.md)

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
| **Automation integration** | Optional Hermes hooks, experimental ChatGPT web completion detection for Firefox-family browsers and a local script-based alert sender. |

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

### 1. Windows companion

**Download [DeskLink.exe from GitHub Releases](https://github.com/ShivaanshKanchan2006/desklink/releases).** Close any previous DeskLink host, then double-click the executable on x64 Windows 10/11. It installs a per-user copy under `%LOCALAPPDATA%\DeskLink\bin` and starts in the system tray. Python, Git, Visual Studio and a separate setup script are not required. A repeat download updates that copy when the old host has been closed; existing pairing, shortcuts and settings are retained.

Right-click the tray icon for pairing information, reset pairing, laptop permissions, transfer folder, startup and **Setup & integrations** (notification bridge, Hermes, Firefox/Zen alerts and a test notification). The optional bridge is bundled and setup is attempted automatically once per bundled version. Windows Developer Mode must already be enabled to register the unsigned bridge; retry from the tray if needed. Windows notification access still requires user consent. The core host works even if the bridge is unavailable.

The executable is not Authenticode-signed. Verify the GitHub release checksum and trust the source before running it. Keep the installed executable path stable for startup and integrations.

For developers, create a Python 3.11+ virtual environment, install `host/requirements.txt`, and run `python host/launcher.py --tray`. From a terminal, the packaged app supports `DeskLink.exe --configure` as a fallback if the tray is unavailable.

### 2. Android app

**Download the ready-to-install APK from [GitHub Releases](https://github.com/ShivaanshKanchan2006/desklink/releases).** Choose the newest Android release (including pre-releases if using a preview). CI compiles and signs APKs, verifies their signature and performs an emulator launch test before publishing.

Install the APK on Android 8.0 or newer, allowing installation from your chosen download app if Android asks. No Android Studio, JDK or Gradle is needed on the phone or laptop. Release previews use a temporary signing key if no permanent signing key has been configured. Android requires matching signing certificates for in-place upgrades; if your existing app uses a different key, export your layout and profiles first, then uninstall/reinstall and pair again. Future previews may also require reinstalling. Do not uninstall if you need to preserve app-only data.

**For maintainers:** the optional GitHub Actions secrets `ANDROID_SIGNING_KEYSTORE_BASE64`, `ANDROID_SIGNING_STORE_PASSWORD`, `ANDROID_SIGNING_KEY_ALIAS` and `ANDROID_SIGNING_KEY_PASSWORD` enable stable release signing. Store the keystore securely and never commit it. Configure the same key for future upgrades. Developers can build locally with JDK 17, Android SDK 35, Gradle 8.9 and Android Gradle Plugin 8.7.3 using `gradle :app:assembleRelease` in `android/` or Android Studio.

### 3. Pair your devices

1. Connect the PC and phone to a mutually reachable private Wi-Fi network, phone hotspot or USB-tethered network.
2. Open DeskLink on Android. Use **Find laptop** or enter the laptop's reachable address and port (default `8765`).
3. Copy the pairing key and verify the TLS certificate fingerprint from the Windows tray/console.
4. Enable only the additional permissions you want using the Windows tray.

TCP 8765 serves the authenticated connection; UDP 8766 supports LAN discovery. Allow inbound traffic only on the intended private network. Discovery is optional; manual addressing also works. Do not port-forward or expose the host directly to the internet.

## Optional integrations

| Integration | Setup |
| --- | --- |
| Windows notification mirroring | [Automatic notification bridge setup](notification-bridge/README.md). Once deployed and authorized, the bridge starts automatically with DeskLink when mirroring is enabled. Windows handles background notification changes. |
| Hermes alerts | Select **Setup & integrations → Install Hermes alerts** in the tray, then `hermes plugins enable desklink-alerts` and restart Hermes. |
| ChatGPT web alerts | Select **Setup & integrations → Install Firefox / Zen ChatGPT alerts** in the tray and load the temporary extension in Firefox/Zen as documented. Detection is experimental and does not cover ordinary desktop-app replies. |
| Custom automation | Select **Send test AI notification** in the tray to verify the AI inbox or use the local alert sender. |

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

Run Python regressions from the repository root after installing the host dependencies:

```sh
python -m unittest discover -s tests
node --test tests/chatgpt-observer.test.js
```

See the [device acceptance checklist](docs/VALIDATION.md) for Windows, Android and integration smoke tests. Older release notes remain available in Git history.

## Project status

Current source: Android **v0.13.3**, Windows host **v0.13.0**, notification bridge **v0.6.0.0**. The project is maintained as a personal-use companion; downloads are available on the Releases page. The Windows executable embeds the bridge and standalone host. Build checks are automated, but laptop-specific hardware support and Windows background registration require verification on the target device. Android preview updates may require reinstalling because of signing.

The repository is publicly viewable; no open-source license has been selected for DeskLink. Third-party product names and logos identify their respective applications and do not imply affiliation. Third-party notices are retained, including the [Lucide icon license](android/third-party/LUCIDE-LICENSE.txt).
