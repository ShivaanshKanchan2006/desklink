# Optional Windows Notification Bridge

DeskLink cannot read other Windows apps' notifications through ordinary Python or its existing host permissions. This optional, small packaged UWP application uses Microsoft's supported `UserNotificationListener` capability. No notification database scraping, accessibility service, cloud service, administrator host, or external dependency at runtime. Current Windows toast text, application name, timestamp, and active notification IDs are mirrored; action buttons, images, direct replies, and remote dismissal are not implemented.

## Automatic installation (no Visual Studio required)

Run `setup-host.cmd` from the DeskLink project folder on x64 Windows 10/11. It installs the Python host dependencies and then installs the matching prebuilt bridge for your Windows account. GitHub Actions builds the UWP package on a Windows runner and publishes the private distribution to the [bridge-dist branch](https://github.com/ShivaanshKanchan2006/desklink/tree/bridge-dist). No IDE, local SDK, certificate import, or new Python dependency is needed.

- Git must be installed for automatic download from the private repository; Git may ask you to sign in with an authorized GitHub account. If you downloaded a source ZIP or Git cannot authenticate, download `bridge.zip` and `bridge.json` from the authenticated distribution branch into `notification-bridge/distribution/` and rerun setup.
- The installer validates the source fingerprint, ZIP checksum, architecture and package identity, installs missing Microsoft-signed frameworks, and registers the unpacked app in a persistent per-user folder.
- Because this is a private, unsigned development package, **Windows Developer Mode must already be enabled** for the supported loose-app registration method. Enable it yourself only if you trust this source (Windows Settings → search for "Developer Mode"). Setup does not change system security policy, install a signing certificate, or elevate itself.
- Open **DeskLink Notification Bridge** from Start if its settings do not open. Choose **Enable notification access**, grant Windows permission, and allow background execution if offered. Then enable Windows notification mirroring in the DeskLink tray. Existing notification consent may be retained on upgrades with the same package identity.
- If the bridge build or registration fails, the main host still works; setup reports the reason instead of claiming the bridge is installed. Rerun setup to retry.

For a bridge-only repair/update from the repository root:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\notification-bridge\install-bridge.ps1
```

The execution policy flag applies to that PowerShell process only; it does not change system policy. If a matching distribution is not yet published and the existing UWP MSBuild tooling and Windows SDK 10.0.26100.0 are already installed, setup tries the included command-line builder; no tools are automatically downloaded. For maintainers, run `notification-bridge/build-bridge.ps1 -Output <folder>` or dispatch the **Build notification bridge** GitHub Actions workflow. A failed or pending workflow cannot supply an updated distribution.

## Automatic startup and background operation

After installing v0.6.0.0 or later, run DeskLink normally (console or tray). If Windows notification mirroring is enabled, the host activates the registered `DeskLinkNotificationBridge.exe` execution alias with the fixed `--refresh` command. The bridge refreshes its local snapshot and checks its existing background task registrations without opening its settings UI or requesting consent. Windows then handles toast changes and a 15-minute heartbeat; no separate continuously running polling service is required. DeskLink retries missing, stale or unreadable snapshots at most once every five minutes. If sharing is denied or disabled, it does not retry automatically until mirroring is re-enabled or DeskLink is restarted.

For a previous installation, close the old bridge and stop DeskLink, pull the updated source, rerun `setup-host.cmd` to install the updated bridge (same package identity), and restart the host. No Android rebuild or pairing reset is necessary. You can also enable **Start with Windows** in the DeskLink tray menu to launch the host at sign-in.

If the bridge is not detected, check Windows Settings → Apps → Advanced app settings → App execution aliases for the DeskLink notification bridge alias. Open the bridge from Start once to check consent and use **Refresh now** if necessary. You can test the background command directly from PowerShell:

```powershell
& "$env:LOCALAPPDATA\Microsoft\WindowsApps\DeskLinkNotificationBridge.exe" --refresh
```

The bridge writes an atomic UTF-8 snapshot in its own `%LOCALAPPDATA%\Packages\DeskLink.NotificationBridge_<publisher-id>\LocalState\notifications.json`. The host reads it locally, with no extra port or historical copy. It hides snapshots older than 45 minutes. Windows controls scheduling and may delay background tasks; the user-facing settings window is not activated by the refresh command, but Windows-specific activation behavior (including whether a system splash appears) must be tested on the target device.

Disable mirroring in the host tray to immediately stop phone access and automatic host activation. To also stop Windows background registration and clear the snapshot, open the bridge from Start and choose **Disable sharing and erase local snapshot**, or revoke Windows notification access. Windows-managed background tasks may otherwise continue independently of the host.

## References

- [Notification listener](https://learn.microsoft.com/en-us/windows/uwp/design/shell/tiles-and-notifications/notification-listener)
- [In-process background tasks](https://learn.microsoft.com/en-us/windows/uwp/launch-resume/create-and-register-an-inproc-background-task)
- [Command-line activation](https://learn.microsoft.com/en-us/uwp/api/windows.applicationmodel.activation.commandlineactivatedeventargs)

See the [device acceptance checklist](../docs/VALIDATION.md). The CI build verifies packaging when successful; real notification access, Windows registration and silent background activation must still be tested on the target laptop.
