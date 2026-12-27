# DeskLink 0.7.0 validation

## Completed
- 69 Python tests passed (previous 64 plus 5 focused profile/ASUS-hardware host regressions). Tests simulate the supplied FX507VV DSTS operating-mode reading of 0x00010003, verify supported read/write separation, require the actual write acknowledgement/readback, exercise Standard transitions and cached-state invalidation, and verify Eco-mode hidden GPU handling.
- Pure Java ShortcutProfiles regression harness compiled and passed using OpenJDK's compiler module. All four profiles, legacy pins, saved empty state, deduplication, hidden IDs during reorder, and multiword case-insensitive search were exercised.
- All 8 Android Java source files parsed by javac's syntax parser; 61 XML manifest/resource files parsed and drawable references resolved.
- Previous host authentication, TLS pairing, file transfer, clipboard, notification, permissions, tray configuration, action confirmation, macro and host metric tests retained.
- Figma editable reference: https://www.figma.com/design/TrLx9GVeyckpcyLuDR479J. Reviewed Home, System and Shortcuts screenshots, corrected disabled-GPU graph and header. Canva UI inspiration: https://www.canva.com/M/MAHeZEJfNcM. These are design references, not screenshots of running Android.

## Device-specific verification still required
- Build a signed Android APK with Android Studio; this executor lacks the Android SDK/Gradle and an attached handset, so no Android build, screenshot or live touch interaction was performed. Java syntax parsing is not Android compilation.
- Stop old host, start 0.7.0 and confirm host version in Android Settings. Keep existing local config and original signing key.
- On Shortcuts, change General -> Coding -> Gaming -> Study. The shared catalog should remain visible; pin/star and reorder independently, create a shortcut, and confirm it is available in every profile.
- On System, check current firmware label. Code 3 is intentionally "Other mode (3)" until a verified known state is observed. Try Silent/Performance and confirm in Armoury Crate. Turbo must be enabled on AC power only. Armoury Crate may still override firmware changes; if the firmware rejects or fails to confirm a write, the Android UI reports the result without claiming success.
- Check Standard/Eco. Eco requires a safe transition; if dGPU usage or external display safety cannot be verified, complete the selection in Armoury Crate. Ultimate/Optimized remain explicit handoffs. Hardware enumeration may take several seconds after switching. Compare iGPU and discrete readings to Task Manager/Armoury Crate; missing/sleeping/disabled values should not appear as zero.
- Review fonts, 48dp touch targets, small screen, landscape, AMOLED, and scroll behaviour on an actual Android device.
- No new runtime dependencies.

Superdesign CLI preflight was blocked by the execution environment's safety review due to its analytics connection. No retry or bypass was attempted. Product Design audit used the supplied screenshots, native source and previously approved design vision; running app screenshot QA remains blocked without Android SDK/device.
