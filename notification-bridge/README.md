# Optional Windows Notification Bridge

DeskLink cannot read other Windows apps' notifications through ordinary Python or its existing host permissions. This optional, small packaged UWP application uses Microsoft's supported `UserNotificationListener` capability. No notification database scraping, accessibility service, cloud service, administrator host, or external dependency at runtime. Current Windows toast text, application name, timestamp, and active notification IDs are mirrored; action buttons, images, direct replies, and remote dismissal are not implemented.

## One-time build and deployment

This source release does not contain a compiled or signed MSIX. Use **Visual Studio 2026** with **WinUI application development** and the optional **Universal Windows Platform tools**, plus Windows SDK **10.0.26100.0** (or an installed compatible SDK; change `TargetPlatformVersion` in the project if necessary). Visual Studio 2022 with the equivalent UWP tools can also be used. The project uses the UWP project GUID and includes the legacy PhoneIdentity manifest metadata required by packaging tools. This is separate from the main Python host setup and is required only to compile the notification bridge, not to use other DeskLink features. The standard UWP framework package is restored during compilation.

1. Open `DeskLink.NotificationBridge.csproj` in Visual Studio. Restore packages and choose `Debug`, `x64`.
2. For a local development deployment, enable Windows Developer Mode through Windows Settings only if you are comfortable with local development deployment. Use **Build > Deploy Solution**, or F5 to build/deploy/run the UWP app. If your environment requires a package signing certificate, create your own local development certificate in the project packaging settings and deploy through the usual Visual Studio tooling. Do not disable Windows security protections or trust unknown certificates. An unsigned package cannot simply be installed as a normal signed MSIX.
3. Open **DeskLink Notification Bridge** from the Start menu. Choose **Enable notification access** and explicitly grant Windows permission. Allow background execution if offered. If background registration is denied, keep the bridge open for foreground refreshes.
4. Close the bridge settings window. Right-click DeskLink's host tray icon → enable **Windows notification mirroring**. On the phone, open Inbox → Windows. To receive new Windows notifications as Android notifications, also enable background alerts and the separate Windows notification copy preference.

## Automatic startup and background operation

After deploying v0.5.0.0 or later, run DeskLink normally (console or tray). If Windows notification mirroring is enabled, the host activates the registered `DeskLinkNotificationBridge.exe` execution alias with the fixed `--refresh` command. The bridge refreshes its local snapshot and checks its existing background task registrations without opening its settings UI or requesting consent. Windows then handles toast changes and a 15-minute heartbeat; no separate continuously running polling service is required. DeskLink retries missing, stale or unreadable snapshots at most once every five minutes. If sharing is denied or disabled, it does not retry automatically until mirroring is re-enabled or DeskLink is restarted.

For a previous installation, close the old bridge and stop DeskLink, pull the updated source, redeploy the bridge using Visual Studio (same package identity), and restart the host. No Android rebuild or pairing reset is necessary. You can also enable **Start with Windows** in the DeskLink tray menu to launch the host at sign-in.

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

The updated bridge has not been compiled or executed with the Windows UWP SDK in this development environment. See [device acceptance checklist](../docs/VALIDATION.md).
