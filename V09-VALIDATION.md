# DeskLink v0.9.0 — operating-mode repair and manual refresh

## Diagnostic findings
The FX507VV report showed the ASUS ATKACPI connection working and DSTS `0x00010003` for the operating-mode endpoint, but WMI access denied. ASUS reports several operating profiles through Armoury Crate; the low-level value 3 cannot reliably identify one. Existing GPU, thermal and fan data were available. The user reported firmware writes acknowledged but not confirmed, and Armoury Crate's visible mode did not change.

## Implementation
Use Armoury Crate's external-program operating-mode interface first when it advertises compatible modes. The protocol reference is the MIT-licensed [Armoury Crate Mode Switcher](https://github.com/notuxius/armoury-crate-mode-switcher); its maintainers tested a different ASUS laptop, so FX507VV compatibility is unverified. DeskLink implements only the narrow request and state-read protocol in Python using existing Windows APIs/pywin32/psutil. It checks the installed vendor helper path, Windows session, service health, published enabled mask and lock, and the requested mode. It never writes its registry, installs drivers, stops ASUS services, elevates itself or allows arbitrary window messages. The mode label describes the service-reported selected profile; this is not independent physical firmware verification. Firmware fallback retains strict readback, and GPU controls are unchanged.

Manual refresh wakes the existing collector, coalesces requests within three seconds, and waits at most 3.2 seconds for a new hardware snapshot to be published. The response identifies whether the host could provide a fresh sample, so cached values are never labeled independently resampled. It respects existing throttles for optional expensive vendor counters, avoids waking a sleeping dGPU, and never spawns competing collectors.

## Validation completed
- 79 Python regression tests passed, including authenticated manual refresh, coalescing/timeout, service-confirmed mode selection, unknown code 3, locked/unsupported modes, unconfirmed mode timeout and unchanged GPU behavior.
- 9 Android Java sources parsed with JDK 17 syntax settings; 61 resource XML files parsed. This is syntax checking, not an Android SDK build.
- No changes to Android application ID, existing signing configuration, SDK versions, app permissions or Python/Gradle runtime dependencies.

## Required real-device test
1. Stop old host; extract release and launch updated host normally. Keep local DeskLink config intact. Open Armoury Crate once so its service and user-session helper initialize; do not disable vendor services.
2. Install rebuilt APK over the old app with original signing key. Check top refresh icon on Home/System and verify values update. If hardware sampling takes longer than the bounded request, the warning is intentional and automatic polling continues.
3. On System → ASUS controls, verify that operating-mode source shows Armoury Crate service. Test Silent and Performance and compare to the laptop's Armoury Crate UI. Connect AC before Turbo. Make a change in Armoury Crate and check DeskLink reads it.
4. If the service isn't detected or the mode fails, run `Diagnose-ASUS.cmd` again and share the new report. It includes service status/capabilities, but no pairing key, user paths or serial number. Do not elevate DeskLink. Continue to use Armoury Crate locally as a fallback.
5. Confirm both GPU switching and temperature/fan stats are unchanged.

No ASUS Windows laptop or Android SDK/device was connected to the execution environment. This is a tested source release, not a compiled APK or proof of hardware compatibility.

## Landscape review
The separate preview illustrates a dedicated navigation rail and two pane dashboard for a 844 × 390dp landscape phone. Metrics are sample values only. Figma, Canva and Superdesign attempts timed out during connection approval; the local SVG/PNG preview reuses the existing approved navy palette and existing project icons. The complete dedicated landscape redesign is not yet implemented, as the user asked to review the design first.
