# DeskLink 0.8.0 — Android design update

## What changed
- Applied approved Superdesign Home draft v4 (https://p.superdesign.dev/draft/4d6f4323-edb7-4982-8117-c4aad12648ac) in native Android Java, not a WebView.
- Matched the ink navy palette, outlined layered cards, device card, Customize button, five-tab navigation, semantic accent colors, native metric graphs and compact pinned actions. For other screens, adapted the same visual system to the existing functionality; there were no individually approved new mockups for those screens.
- Kept the optional black AMOLED mode, layout customization, saved grid density, profiles and all existing controls. Device identity, temperature, CPU/RAM/GPU utilization, memory and firmware state come from the real host. Unavailable values are not invented; charts show only collected samples.
- No new runtime dependencies or permission changes. Windows host source and protocol remain 0.7.0.

## Completed checks
- All 69 existing Python tests passed (host, tray, permissions, authentication/TLS, shortcuts, transfers, sensors, ASUS mode behavior and GPU inventory).
- Pure Java DeskTheme checks passed: approved hex colors, AMOLED surface distinctions, text contrast >= 4.5:1 for the tested palette pairs, two-column automatic phone layout, wider display adaptation and explicit grid preferences.
- Pure Java ShortcutProfiles regression checks passed: all profiles, pins, search, ordering and legacy data.
- All 9 Android Java source files parsed with the JDK source-17 syntax parser; all 61 Android XML files parsed. This does **not** stand in for building against Android's SDK.
- Archive checked against its predecessor: no Windows-side source changes, no Gradle dependency additions, no application ID, min/target SDK or manifest permission changes.

## Install the Android update
1. If your host is 0.7.0, leave it running. If older, follow README's existing host update procedure.
2. Extract the release and open the `android/` directory with Android Studio. Build with the same SDK/Gradle configuration and same signing key used for the current installed app. Android `versionCode` is 8, `versionName` is 0.8.0, and `applicationId` is unchanged.
3. Install over the old APK, not by uninstalling. Existing pairing and preferences should remain intact.
4. Disable **AMOLED black** in Settings if you want the approved navy theme rather than the retained true-black option.

## Must verify on a physical Android device
- Android build/install and actual native rendering are unverified here because the execution environment lacks Android SDK, Gradle and a connected Android device.
- Compare Home to the approved design on 320–430dp portrait; ensure both graphics cards are present when detected or accurately marked disabled by the host, two-column automatic shortcuts fit, long labels do not clip, and scrolling reaches alerts. Check landscape desk mode, explicit grid density and large-font display.
- Open System/ASUS. Verify existing operating-mode and GPU-mode controls, pending and error labels, Turbo AC-only gate, Eco confirmation and Armoury Crate handoffs. No new firmware integration was attempted in this Android-only design release.
- Switch between all shortcut profiles and test create, pin, reorder, search, run, edit and delete. Success taps remain quiet.
- Verify touchpad, media, clipboard, files and notification inbox with the existing Windows permissions. Verify connection and settings, layout exports/restores, background alerts and OLED mode. 
