# DeskLink 0.5.0 — validation and design handoff

## What is verified in this environment

- 54 existing and new Python unit/real local TLS integration tests passed (including authentication, opt-in, bounded history, ASUS status decoding, Eco GPU-wake avoidance, macro validation and mutation). Re-run from the project root: `python -m unittest discover -s tests -v`.
- All Python host modules compile; seven Java files parsed successfully using JDK's compiler parser; Android resource/manifest XML validated.
- No Android Gradle SDK/platform or actual Windows/ASUS hardware was available. Java syntax parsing is not Android API/type checking, APK assembly, runtime/visual validation or performance benchmarking. ASUS WMI, Windows Core Audio COM, PowerShell media metadata and device mode transitions have not been exercised on an actual Windows machine. Do not treat this release as physical-device verified.
- No required dependencies beyond existing Python psutil, cryptography and Windows pywin32. Optional qrcode solely for QR creation; use a phone QR reader then copy text. Windows media session scan is one-shot, bounded and optional at runtime (metadata may be unavailable). No background PowerShell task.
- Source only; no signed APK included. Existing app package/signing identity preserved.

## Product design QA / device acceptance

| Screen or feature | Acceptance check |
|---|---|
| Home | 2×2 compact cards on a typical hybrid-GPU configuration; labels fit 360 dp and font scaling; unavailable metrics show a dash; 4-column default shortcuts, no toast or successful shortcut event. |
| System | Compare Intel and RTX 4060 usage, shared/dedicated memory, temperature to Task Manager and Armoury Crate. Compare fan speeds and mode state; check absent metrics. History ranges use host samples only, not fabricated graphs. Process stats require tray opt-in. |
| ASUS controls | First run with controls disabled (reads still work). Check Silent/Performance while idle; Turbo must refuse on battery; test plugged in only. Confirm settings on Armoury Crate. Verify Standard/Eco readback. If busy/external display/unknown state, Eco hands off to Armoury Crate. Ultimate/Optimized hand off; no restart from phone. Keep the device unlocked and save work before testing GPU transitions. |
| Profiles & macros | General/Coding/Gaming/Study have independent ordered pins, reorder arrows work, new shortcut pin toggle. Approve macro locally and confirm on phone. Modify/delete a step; macro refuses instead of running changed code. |
| Control | Drag/tap/two-finger scroll, keyboard, separate Media, volume/mute refresh, now-playing metadata only where Windows exposes it, plain text field and foreground clipboard sync. Files show progress/cancel, retest duplicate names and truncated uploads. Cancel can race with a completed upload; document picker can leave an empty destination after cancellation. |
| Inbox | Group dates, grouped repeated failures, no ordinary shortcut success, optional Windows notification bridge and background alerts. |
| Settings | Read-only host permissions, theme, monitor polling, landscape desk layout, layout export/import and forget pairing. Confirm backup contains no key, TLS identity or permission grants. |
| QR | Manual discovery remains available, optional QR contains only local address and public certificate fingerprint. Copy scanner text, verify pin on laptop, enter key. |
| Accessibility/layout | Test portrait/landscape, 360/400/600 dp, increased Android font sizes, TalkBack labels, keyboard visibility, system insets, scrolling to bottom, and desktop display standby. |

Design implementation uses native views rather than a WebView; the mockups were visual references, not literal screenshots. Accessible arrow controls replace drag-reordering; actual rendered visual comparison and touch testing are pending because the Android runtime was not available.

## Limits
- Armoury Crate has no verified public control API. Direct firmware controls are capability-gated best effort, and concurrent Armoury Crate policy may override them. Ultimate/Optimized selection stays in Armoury Crate. No unsupported MUX write or automatic restart. If ASUS WMI unavailable, leave values unknown rather than substituting inaccurate numbers.
- Hardware sensor readings vary across BIOS/driver configurations. CPU and dGPU temperature fallback is optional LHM; Intel iGPU temperature is not assumed equal to CPU package temperature.
- QR uses existing reader + paste rather than in-app camera. Macro execution uses pre-approved shortcuts only, with short fixed delay; no arbitrary action scripting.
- Backup is layout/profiles only. Host config must be backed up separately and kept private, since it contains pairing credentials and approved shortcuts.
- Media title/artist depend on Windows session availability, execution policy and app support; metadata helper is not a continuously running service.
