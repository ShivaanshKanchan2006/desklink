# DeskLink 0.4.0 validation

## Automated: 43 passing Python tests

- All 33 previous host, companion, network, telemetry and shortcut tests remain passing.
- Ten new regression tests verify bundled overview/alert endpoints, permission checks, cursor filtering, cancelling a pending approval, stalled TLS handshake isolation, request-worker exhaustion/recovery, atomic config rollback and migration, repeat-alert limits, stale/malformed notification snapshots, newest-first bounded transfer listing and sensor probe backoff.
- UDP protocol nonce, minimal response with no credentials, real UDP loopback service.
- Validated bounded remote input payloads and process context names.
- File streaming over actual pinned-certificate HTTPS (300,000-byte binary round trip), authentication, feature gates, local feature persistence, reserved/path-traversal filename rejection, no overwrite, partial upload cleanup, symlink exclusion and file size limits.
- Windows notification endpoint is inaccessible without auth, returns no content while local mirror permission is disabled; no remote permissions toggle endpoint.

An unauthorized large upload was correctly terminated by the server before reading untrusted bytes, which can cause a broken pipe on the sender. The test was adjusted to check HTTP authorization using a small body and the authorized streaming roundtrip separately.

## Syntax and packaging checks

Seven Java source files parsed using the JDK compiler syntax parser. Android Manifest, resources, Windows UWP project, manifest and XAML parsed as XML. The optional notification bridge's C# code was manually reviewed; no Windows SDK/C# UWP compiler was available. A successful syntax parse is not a complete Android or UWP build. No release APK or MSIX is bundled.

## Test on actual devices

1. Upgrade using the same host config and Android signing key; confirm old pairing works and existing shortcuts/favorites appear.
2. Native tray: enable remote input and clipboard independently, enable startup then disable it, test tray Quit and windowless launch. Test with host non-admin. Confirm new privileges default off before enabling.
3. Discovery: stop/restart hotspot or switch Wi-Fi, then wait for automatic reconnection. If blocked, manual address edit should work. Discovery must not auto-trust a first-time certificate.
4. Remote input: drag/tap/scroll, left/right/double click, text, Backspace/Enter/arrow keys; check disabled input refuses requests. Do not attempt to control the secure desktop.
5. Clipboard push/pull, foreground sync, conflict handling, leave page and confirm sync stops. Disable host permission and verify access is refused.
6. Files: upload/download a small file and larger binary, verify exact contents, duplicate names, cancel picker, failure handling, folder scope, and UI responsiveness while transferring.
7. Dashboard reorder/hide, grid density, app icon, pin custom shortcut, set active app context and verify matching tiles appear on Home when Windows switches applications.
8. Optional bridge: build/deploy UWP, grant Windows access, enable tray mirroring, trigger a normal Windows toast and inspect native app's Windows inbox; dismiss on Windows and confirm the item disappears after sync. Check copied Android notifications, then disable permission and verify text is not shared. Test background registration and foreground-only fallback (Windows policy dependent).
9. Compare GPU and CPU sensor readings against Task Manager / LibreHardwareMonitor; check the v0.4 sensor sampling cadence, source labels, GPU split, and missing values.

10. On Home/System, watch several samples without scrolling or tapping; verify the cards keep their positions and only values/graphs update. Switch tabs and check updates resume. Observe disconnected backoff and reconnect from the hotspot.
11. Start a risky custom shortcut, dismiss its Android editor before approving, then choose Yes on Windows after cancellation reaches the host. Verify it was not installed. Test the normal approved path too.
12. With background alerts enabled, generate alerts, check notification grouping and private lock-screen content. Turn mirroring off, disconnect, clear alerts, forget the laptop, and check copied notifications disappear. Confirm the bridge updates after idle time and shows stale state on expiration.
13. Compare idle and active CPU usage, memory, GPU wake state and network traffic against the previous build on the target laptop. Sampling frequencies are intentionally reduced; actual resource savings were not measured on Windows/Android here.

## Known constraints

No Windows, Android, SDK or physical device in this environment, so actual Win32 input/clipboard, tray, Android rendering, notification bridge build/deploy and background runtime behavior are not verified. Android clipboard sync is foreground-only. File transfer is limited to a dedicated folder and 256 MiB per file. Windows notification mirroring covers active toast text and state, not native reply/actions/images/remote dismiss, and background scheduling can be delayed. UDP discovery depends on private network reachability and firewall. No account/cloud relay. The old host behaves correctly via manual address pairing when discovery is unavailable.
