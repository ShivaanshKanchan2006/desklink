# Optional Windows Notification Bridge

DeskLink cannot read other Windows apps' notifications through ordinary Python or its existing host permissions. This optional, small packaged UWP application uses Microsoft's supported `UserNotificationListener` capability. No notification database scraping, accessibility service, cloud service, administrator host, or external dependency at runtime. Current Windows toast text, application name, timestamp, and active notification IDs are mirrored; action buttons, images, direct replies, and remote dismissal are not implemented.

## Build on Windows

This source release does not contain a compiled or signed MSIX. Use **Visual Studio 2026** with **WinUI application development** and the optional **Universal Windows Platform tools**, plus Windows SDK **10.0.26100.0** (or an installed compatible SDK; change `TargetPlatformVersion` in the project if necessary). Visual Studio 2022 with the equivalent UWP tools can also be used. The project uses the UWP project GUID and includes the legacy PhoneIdentity manifest metadata required by packaging tools. This is separate from the main Python host setup and is required only to compile the notification bridge, not to use other DeskLink features. The standard UWP framework package is restored during compilation.

1. Open `DeskLink.NotificationBridge.csproj` in Visual Studio. Restore packages and choose `Debug`, `x64`.
2. For a local development deployment, enable Windows Developer Mode through Windows Settings only if you are comfortable with local development deployment. Use **Build > Deploy Solution**, or F5 to build/deploy/run the UWP app. If your environment requires a package signing certificate, create your own local development certificate in the project packaging settings and deploy through the usual Visual Studio tooling. Do not disable Windows security protections or trust unknown certificates. An unsigned package cannot simply be installed as a normal signed MSIX.
3. Open **DeskLink Notification Bridge** from the Start menu. Choose **Enable notification access** and explicitly grant Windows permission. Allow background execution if offered. If background registration is denied, keep the bridge open for foreground refreshes.
4. Right-click DeskLink's host tray icon → enable **Windows notification mirroring**. On the phone, open Inbox → Windows. To receive new Windows notifications as Android notifications, also enable background alerts and the separate Windows notification copy preference.

The bridge writes an atomic UTF-8 snapshot in its own `%LOCALAPPDATA%\Packages\DeskLink.NotificationBridge_<publisher-id>\LocalState\notifications.json`. The host reads this snapshot locally, over no extra network port. It does not store a second historical copy. Windows notification removal is reflected on subsequent snapshots and copied Android notifications are cancelled when the mirror observes removal. Windows controls background scheduling; the latest snapshot can be delayed or stale if the OS suspends the bridge. Reopen the bridge and use Refresh now if needed. The helper shows its access status and has a Disable button that erases notification text from the snapshot. Disable the host's Windows mirroring permission as well to immediately stop the phone from accessing the snapshot, particularly if you revoke permission in Windows Settings or no longer use the bridge.

## References

- https://learn.microsoft.com/en-us/windows/uwp/design/shell/tiles-and-notifications/notification-listener
- https://learn.microsoft.com/en-us/windows/uwp/launch-resume/create-and-register-an-inproc-background-task
- https://learn.microsoft.com/en-us/uwp/schemas/appxpackage/uapmanifestschema/element-uap3-capability-manual

The C# source, project and manifest are included and XML-syntax-checked. No Windows UWP SDK/compiler/device was available here, so the build/deploy and runtime registration need acceptance testing on your actual Windows installation.


### v0.4 update

The bridge requests a 15-minute background heartbeat in addition to notification-change triggers and refreshes every 15 seconds while open. Windows decides when background tasks actually run. The DeskLink host hides snapshots older than 45 minutes, so update the bridge if using the mirror; reopen it or use Refresh now if a snapshot has expired. The main host and all other functions work without this optional helper.
