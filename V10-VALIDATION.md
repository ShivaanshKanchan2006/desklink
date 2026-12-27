# DeskLink 0.10.0 — validation and acceptance

## Completed
- Shortcut-first Home adapted to landscape by default, with saved profile pins, customizable widget visibility, adjustable grid density, separate compact live metrics and touch-friendly left rail. Other pages have two-pane content on landscape; portrait remains supported.
- Native orientation preference (Automatic/Portrait/Landscape) with no added permission. Runtime metrics update bound views rather than rebuilding the full screen.
- Inbox AI source, text search, unread/completion/severity filters, persistent per-phone read state, badge, details, separate grouped Android AI channel, and direct inbox opening from alert taps. Windows mirror remains separate. Mark-all-read is local; Clear still confirms deleting the host's saved alerts.
- Existing host-only event endpoint validates incoming levels and fields; optional source+event-key deduplication survives host restarts, bounded by existing 200-event history. IDs used for deduplication are not returned to the phone.
- Hermes plugin and Firefox-family add-on: no prompt or response text; fixed local messages, existing certificate pin and pairing authentication, no new required Python or Android dependencies.

## Checks executed
- 83 Python regression tests, including real local pinned HTTPS publishing, wrong-certificate rejection, persisted event deduplication, closed native-bridge input schema and Hermes hook dispatch privacy.
- Five simulated JavaScript browser detector tests: completion, unchanged prior response, manual stop, conversation navigation, resumed generation.
- All nine Java source files syntax parsed using the Java compiler API. All 61 Android XML files parsed. This is not a full Android SDK compile.
- No Windows/device, Android SDK, Hermes installation or logged-in Zen browser available in this environment. The new native screen layouts, Windows native messaging registration, installed Hermes hooks, ASUS mode confirmation, background delivery and actual device sizing require real-device verification. ChatGPT web detection is expressly experimental; native desktop responses are limited to Windows notifications actually emitted.
- No signing-key, application ID, Android permission, Gradle dependency, host dependency or user configuration changes beyond the version and opt-in settings.

## Acceptance steps
1. Stop old host and extract source update. Retain %LOCALAPPDATA%\DeskLink. Build Android via existing Android Studio project and signing key. Run the updated host normally.
2. Rotate phone while connected (or select Landscape in Settings). Check Home shortcut grid and both GPU rows; test all navigation, touchpad, keyboard, media, clipboard, files, inbox, profile switching and rotation during an active file transfer. Change shortcut density as desired; on a compact phone some content can scroll. Test portrait again.
3. Enable Android Background alerts, wait for status "Connected · receiving alerts", then run Test-DeskLink-Alert.cmd. Open Inbox → AI, search, open detail, mark read and confirm badge. Check Android grouped notification and direct navigation.
4. Install optional Hermes plugin and/or experimental ChatGPT web add-on using integrations/README.md. Test actual Hermes turn, supported task completion/approval and browser reply. Verify a manual stop emits no ChatGPT alert.
5. If Armoury Crate still cannot confirm operating mode, run Diagnose-ASUS.cmd on laptop and compare local Armoury Crate mode; no new undocumented hardware change was made in this release.

## Notes
- The app is a source release; no signed or unsigned compiled APK is supplied. The preferred design is adapted natively from the approved shortcut-first concept, not a pixel-perfect live-device comparison. Layout dimensions vary by phone and system bars.
- State is retained locally. Rotation rebuilds the Control view, which can clear unsent text entry or stop foreground clipboard sync; active file-transfer worker is retained.
