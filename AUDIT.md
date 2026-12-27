# DeskLink 0.4.0 audit

This is an incremental correctness, security, responsiveness and resource-use review of the complete 0.3 source release. It preserves the host configuration directory, credentials, application ID, permissions, custom shortcuts, and native architecture. No additional runtime library is required; LibreHardwareMonitor and the UWP mirror remain optional.

## Findings and changes

| Area | Finding | v0.4 remediation |
|---|---|---|
| HTTPS host | Unbounded request workers; slow handshakes; duplicate bind on Windows | Bounded 16 workers, 5-second handshake timeout, exclusive Windows bind, timeouts, request length checks and disconnect handling |
| Config/reset | Fixed temporary filename and reset before port ownership | Unique atomic temporary files, strict feature migration, reset only after successful bind; rotate tray logs |
| Polling | Several full API requests per activity refresh; repeated Keystore decryption | Bundled selective overview and cursor-based alert endpoint, cached connection/TLS setup, old-host fallback, offline backoff |
| Telemetry | Expensive enumeration/vendor probes while idle; repeated failed sensor probes | Active/idle schedule, cache/backoff for NVIDIA and missing LHM, refresh adapter inventory, explicit cached vendor source |
| Metrics UI | Rebuilt metric cards, graphs and progress bars each sample | Stable views, update changed text/progress, invalidate existing graphs, rebuild only if adapter layout or page changes |
| GPU data | Separate shared/dedicated pools needed; empty values ambiguous | Preserve distinct per-adapter data, use Windows counters first when vendor data is cached; show missing values clearly |
| Shortcuts | Successful actions must remain silent; actions competed with polling; cancelled approval could still install | Bounded action dispatch, no success event/toast; cancellation endpoint and commit-time checks, catalog scan no longer locks metric state |
| Alert history | Threshold oscillation and start-up events created noise | Five-minute per-threshold cooldown, no startup event, existing shortcut failure aggregation |
| Android notification shade | Copies persisted after forget or mirror disable; no summary | Tagged grouped notifications, summaries, selective cancellation, guarded late responses |
| Windows bridge | Stale snapshots could expose old notification text | Validate/bound snapshot structure, deduplicate IDs, freshness cutoff, background heartbeat, no stale/offline Windows inbox text |
| Remote input | Small deltas lost due to integer truncation, queued actions could run after leaving | Fractional motion remainder, generation guard, separate bounded control queue, quiet successful input |
| Clipboard | Successful sync assumed before host acknowledged write; stale callbacks | Update baselines after acknowledgement; focus/page/pairing checks |
| File transfer | Unsorted truncation, concurrent download unbounded, duplicate picker opens, successful status erased by auto-refresh | Latest 300 files, two download slots, guarded picker/list requests, keep transfer result, interruptible copy |
| Navigation and layout | Duplicate/low-value labels, Unicode settings glyph, oversized full alert history | Consistent line icon, smaller headings, compact metric cards, 35-item inbox pages, less text; retain accessible shortcut status |
| Tray | Hardcoded old address, startup path could ignore custom home/bind | Current address information on demand, preserve configured launch path and settings, log rotation and visible failure message |

## Intentional choices

- Remote input, clipboard, transfer, Windows mirror and contextual shortcuts are retained as optional permissions: they fulfill the companion's purpose without burdening users who do not enable them.
- Thermal readings are not fabricated. CPU package temperature is hardware/driver-dependent and can require an optional local sensor provider. NVIDIA CLI may wake a sleeping discrete GPU; set `nvidia_poll:false` if that matters more than vendor temperature/VRAM data.
- No new cloud relay, Android framework, Electron host, database, telemetry service or always-on background clipboard monitoring.
- Windows toasts are opt-in snapshots rather than interactive remote notification objects. Bridge heartbeat is best-effort; if age exceeds 45 minutes the content is hidden until a fresh snapshot arrives.
- Cancel approval prevents future installation once received by the host; it does not undo an approval already committed, and the local modal may need to be closed manually.
- Polling and sampling intervals are a deliberate freshness/resource tradeoff, not measured device-level performance claims.

## Remaining validation

The automated tests exercise actual TLS/UDP, permissions, transfers, alert cursor, cancelled approvals and resource bounds on Linux plus telemetry fixtures. Java syntax and XML parsing are checked. The native Android package, Windows tray/Win32 controls, Windows sensor sources and optional UWP bridge need build and smoke tests on Windows and Android. See VALIDATION.md. No APK/MSIX is included.
