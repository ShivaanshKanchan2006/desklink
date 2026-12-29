# Optional AI notifications

DeskLink can receive local automation events in Inbox → AI. The main app and host need no additional dependencies. The host must be running and the phone must be paired on the local network. Turn on Android Settings → Background alerts and permit notifications if you also want system-shade alerts. New AI alerts have their own Android notification channel; the first background poll establishes a baseline rather than replaying old history. Inbox history remains available on the host, bounded to 200 entries.

> [!IMPORTANT]
> Hermes and ChatGPT web completion alerts are experimental. Automated tests exercise the host-side event handling and browser observer logic, but the complete path from a real Hermes task or ChatGPT reply through the Windows host to a physical Android device is not yet fully verified. The tray test notification checks the local event path only, not the real integration. See the [device validation checklist](../docs/VALIDATION.md#ai-integration-acceptance-tests) before relying on these alerts.

## Test first

Choose **Open DeskLink → Integrations → Send test notification** on the laptop. It should appear in Inbox → AI within the next refresh. Tap the top refresh button if desired. The test uses the same existing pinned TLS connection and host-only event endpoint as the integrations. For Android shade alerts, enable background alerts before running the test and wait for the service to establish its initial baseline.

## Hermes (experimental)

1. Keep DeskLink in its permanent installation directory. Choose **Open DeskLink → Integrations → Install Hermes alerts** on Windows. It copies the small plugin into the current Hermes home (defaults to `~/.hermes/plugins/desklink-alerts`, honors `HERMES_HOME`).
2. Run `hermes plugins enable desklink-alerts` in the same environment where you normally run Hermes.
3. Restart Hermes CLI, Desktop or gateway as appropriate. Send a test request.

The plugin uses the documented `post_llm_call` observer for finished turns, plus `kanban_task_completed` and `on_human_input_request` when supported by your Hermes version. It posts fixed generic metadata messages (no conversation or project summary, prompt, command, approval answer, credential or tool output). A short-lived sender process is started only for a relevant event and does not block the agent. The plugin caps concurrent publishers and deduplicates available turn/run/request IDs. If DeskLink is offline or too many events arrive, delivery is best-effort; there is no infinite retry queue. Older Hermes versions may support only post-turn alerts; an ended turn is not independent proof that the agent successfully completed its requested task. Disable with `hermes plugins disable desklink-alerts` and restart Hermes. Re-run the installer after moving DeskLink.

Reference: https://hermes-agent.nousresearch.com/docs/user-guide/features/hooks

## ChatGPT desktop and scheduled task notifications

Use the existing optional Windows Notification Bridge ([setup guide](../notification-bridge/README.md)) to mirror notifications actually emitted by ChatGPT or its browser. Enable Windows notification mirroring in the Windows tray and optionally Android alerts for Windows notifications. Open Inbox → Windows. ChatGPT scheduled-task notifications require appropriate ChatGPT notification settings and desktop permission. Normal desktop-app replies may not emit a Windows toast, so DeskLink cannot promise automatic notification for every desktop response. It does not inspect the desktop client, read its private databases, or access your account.

Reference: https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt

## ChatGPT web responses — optional experimental Firefox/Zen add-on

This is a separate, unsigned source add-on for Firefox-family browsers. It is not required for other DeskLink features.

1. Choose **Open DeskLink → Integrations → Install Firefox / Zen ChatGPT alerts** on Windows. This registers one fixed native messaging host under current-user Mozilla NativeMessagingHosts, without elevation. The host only accepts a fixed response-ended event and an opaque UUID. No credentials enter the browser extension.
2. In Firefox or Zen, open `about:debugging#/runtime/this-firefox`, click **Load Temporary Add-on**, and select `manifest.json` under `%LOCALAPPDATA%\DeskLink\Integrations\chatgpt-firefox`.
3. Open/reload chatgpt.com, send a new message and wait until the reply ends. The event should appear in Inbox → AI. Temporary add-ons must be reloaded after browser restart; Zen's compatibility and registry lookup need verification on the actual installation.
4. Remove the temporary add-on to disable detection. Choose **Remove ChatGPT native host** from DeskLink → Integrations to remove the current-user native host registration.

Only the presence/absence of generation controls and a new assistant-message element are observed, after a short settling delay. No chat text, prompt, response, conversation URL, message ID, account information, browser history or page data are transmitted. The completion event states a response **appears** to have finished: the web UI is undocumented and can change, interrupted requests or unsupported rendering states may be missed, and this does not cover the ChatGPT Windows app. Manual stop and observed navigation are suppressed. No browser automation, browser debugging port, account API token, server port or signing-security change is required.

Native messaging documentation: https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/Native_messaging

## Other tools and scripts

Use the installed executable from a terminal:

```powershell
DeskLink.exe --send-alert "Build finished" "Check the result on the laptop." --source Automation --level success
```

Values can be `info`, `warning`, `error`, or `success`. Supply `--event-key` with a stable opaque ID to suppress retries while the same source/key is in the bounded history. Only host-local authenticated requests may publish, over the original pinned TLS endpoint.
