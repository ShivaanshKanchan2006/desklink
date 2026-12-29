# Optional Windows Notification Bridge

DeskLink cannot read other Windows apps' notifications through ordinary Python or its existing host permissions. This optional, small packaged UWP application uses Microsoft's supported `UserNotificationListener` capability. No notification database scraping, accessibility service, cloud service, administrator host, or external dependency at runtime. Current Windows toast text, application name, timestamp, and active notification IDs are mirrored; action buttons, images, direct replies, and remote dismissal are not implemented.

## Automatic installation (no Visual Studio required)

Download and run **DeskLink.exe** from [GitHub Releases](https://github.com/ShivaanshKanchan2006/desklink/releases). It contains the prebuilt x64 notification bridge, including its Microsoft runtime dependencies. On first launch it attempts the optional bridge installation in the background; retry from **Open DeskLink → Integrations → Install / repair relay** on Windows, or run `DeskLink.exe --install-bridge` from a terminal. No separate Python, Git, IDE or SDK is needed.

Because the bridge is an unsigned development package, Windows Developer Mode must already be enabled for loose-app registration. Enable it yourself in Windows Settings only if you trust this source. Setup does not change security policy, install a signing certificate or elevate itself. If registration fails, the main DeskLink features still work.

From DeskLink, select **Integrations → Grant Windows access**. Windows opens the packaged consent UI only when explicitly requested. Grant access once, then close it. Enable Windows notification mirroring under **Permissions**. Existing notification permission may be retained when upgrading with the same package identity.

For developers, the source-only `build-bridge.ps1 -Output <folder>` and `install-bridge.ps1 -Distribution <folder>` remain available; the `bridge-dist` distribution branch also contains the CI-built package. The Windows build workflow compiles and embeds the matching bridge rather than downloading it at runtime.

## Automatic startup and background operation

After installing v0.6.0.0 or later, run DeskLink normally (console or tray). If Windows notification mirroring is enabled, the host activates the registered `DeskLinkNotificationBridge.exe` execution alias with the fixed `--refresh` command. The bridge refreshes its local snapshot and checks its existing background task registrations without opening its settings UI or requesting consent. Windows then handles toast changes and a 15-minute heartbeat; no separate continuously running polling service is required. DeskLink retries missing, stale or unreadable snapshots at most once every five minutes. If sharing is denied or disabled, it does not retry automatically until mirroring is re-enabled or DeskLink is restarted.

For a previous installation, close the old bridge and stop DeskLink, pull the updated source, run the updated DeskLink.exe and choose Integrations → Install / repair relay (same package identity), and restart the host. No Android rebuild or pairing reset is necessary. You can also enable **Start with Windows** in DeskLink → Connection to launch the host at sign-in.

If the bridge is not detected, check Windows Settings → Apps → Advanced app settings → App execution aliases for the DeskLink notification bridge alias. Check consent and refresh the relay from **DeskLink → Integrations**. You can test the background command directly from PowerShell:

```powershell
& "$env:LOCALAPPDATA\Microsoft\WindowsApps\DeskLinkNotificationBridge.exe" --refresh
```

The bridge writes an atomic UTF-8 snapshot in its own `%LOCALAPPDATA%\Packages\DeskLink.NotificationBridge_<publisher-id>\LocalState\notifications.json`. The host reads it locally, with no extra port or historical copy. It hides snapshots older than 45 minutes. Windows controls scheduling and may delay background tasks; the user-facing settings window is not activated by the refresh command, but Windows-specific activation behavior (including whether a system splash appears) must be tested on the target device.

Disable mirroring in DeskLink → Permissions to immediately stop phone access and automatic host activation. To also stop Windows background registration and clear the snapshot, choose **Stop Windows sharing** under DeskLink → Integrations, or revoke Windows notification access. Windows may briefly activate the packaged relay or a background task process; the notification listener cannot be merged into an unpackaged Python executable. No separate persistent relay window is required.

## References

- [Notification listener](https://learn.microsoft.com/en-us/windows/uwp/design/shell/tiles-and-notifications/notification-listener)
- [In-process background tasks](https://learn.microsoft.com/en-us/windows/uwp/launch-resume/create-and-register-an-inproc-background-task)
- [Command-line activation](https://learn.microsoft.com/en-us/uwp/api/windows.applicationmodel.activation.commandlineactivatedeventargs)

See the [device acceptance checklist](../docs/VALIDATION.md). The CI build verifies packaging when successful; real notification access, Windows registration and silent background activation must still be tested on the target laptop.
