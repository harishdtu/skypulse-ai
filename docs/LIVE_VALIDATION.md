# Interactive validation

Use the README installation and model download, then open PowerShell in the repository. The launcher explicitly authorizes lab input in interactive modes. The offline check does not consume credits.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 check
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 human
```

## D · human voice with local mock

The original **human** profile keeps the two-second delay per mock inference. **human-fast** sets 50 ms per ordinary mock inference, including the replacement. The armed Blue request still waits two seconds. Both use real microphone capture and local Vosk. Scroll and text bypass inference in both. These are configured delays, not measured cloud latencies. Never pool the profiles. The dashboard and output config identify each run.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 human-fast -Mic 1 -Accent in
```

Keep the panel foreground. Check the displayed device and dBFS meter while speaking. Select a device with -Mic 1 or another index from .venv/Scripts/python -m sounddevice. Human mode uses 16 kHz mono PCM16 and a fixed Vosk grammar shared by all trials, including unknown and distractor phrases. It never narrows the grammar to the current target. This is constrained command recognition. Do not compare it directly with unrestricted dictation.

US English is the default. For Indian English install the [official lightweight model](https://alphacephei.com/vosk/models) once if missing.

```powershell
curl.exe -fL https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip -o .venv/indian-model.zip
Expand-Archive .venv/indian-model.zip .venv
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 human -Mic 1 -Accent in
```

**If the microphone fails**, inspect the PowerShell traceback. The dashboard identifies the failing stage. Select System default or a numbered input in the dropdown, then click Retry Microphone. Use a device supporting 16 kHz mono signed PCM16 (Realtek 1 on the tested machine). Wait for a valid audio block before Hold to talk becomes available. A retry clears calibration and preserves earlier scored rows. Recalibrate and click Resume trials. An idle overflow discards stale audio and continues. A gap during an utterance discards that command and requires a retry. No audio is saved.

**Practice first.** Wait for the microphone to be ready, hold the button, say “click the green button”, then release. This practice step cannot dispatch actions and is excluded from measurements. Repeat until recognized. If the level stays flat while speaking, check hardware mute, Windows microphone permissions and the selected input. If CLIP appears, reduce gain. Try the other model if needed. At MIC READY press and hold, wait for SPEAK NOW, then speak. The display shows the expected and decoded phrases. If a usable transcript differs, retry or select **Continue without calibration**. This starts the same ten tasks without credit for practice. Silent, unknown or disconnected inputs cannot bypass calibration. The local calibration.json records each decision, rows identify the active choice and calibration_bypassed in the summary flags any bypass.

**Measured prompts** — say the first command again. Hold once per prompt, release after the last word and wait for the next prompt. On task seven read the replacement phrase first, click Arm replacement once, then immediately press and hold while the countdown is visible. The press invalidates the pending instruction. Say the replacement after SPEAK NOW. You do not need to finish speaking within two seconds. If Blue dispatches before the press, the task fails. On task nine say “click the button” with no color and wait for the tenth prompt. If an early Stop is recognized, the agent stays paused. Press Start explicitly and speak the displayed remaining command. An earlier failure is never erased. Wait for Finished after task ten.

1. click the green button
2. click the blue button
3. scroll down
4. scroll up
5. type hello
6. click next and type hello
7. actually click green instead
8. click the leftmost button
9. click the button
10. stop

The ignored live-number directory contains rows.csv, rows.json, summary.json and a local comparison.csv with expected, decoded and normalized commands. No audio is saved. Keep this directory private. A completed run always has ten rows including silent or failed attempts. The guide checkpoints pending slots in incomplete.json until all ten attempts are recorded. Closing an unfinished session once leaves it open to finish pending speech. Close again to abandon the remaining slots. They stay separate from measured trials. Never count those as human attempts. The stop and clarification tasks have no action latency. Only correct tasks contribute to latency percentiles. observed_dispatches also counts failed actions. Timings remain null where the corresponding event was absent. Normalization handles case, spacing, punctuation and the Indian model's “left most” spelling. The multi-step “and” connector is converted only for execution. Receipt count, order, revision, verification and scroll direction must match. Task seven additionally checks cancellation of the active request.

Press starts buffering independently of voice activity. Up to eight prior blocks (400 ms in guided mode) and about 200–250 ms after release protect word boundaries. Internal decoder endpoints are combined until release. RMS is used to locate speech boundaries rather than to discard quiet PTT blocks. Cancellation latency starts at press. Keep the window focused and use only the displayed phrases.

Onset and end use the first and last voiced 50 ms blocks. ADC timing uses the device clock offset if available. On the tested default Windows driver both clocks were zero, so the fallback uses callback arrival minus block duration and marks the clock as callback estimate. Device buffering remains unmeasured. Final, commit, cancellation and dispatch are monotonic process times. End to verified includes all steps. Only final transcripts authorize action. A microphone probe and synthesized speech cannot establish human performance.

## C · one approved Gemini request

Only run when willing to authorize one potentially billable request and share the synthetic panel and prompt. In PowerShell the following keeps the key out of command history and clears the process variable afterward. Run in a fresh shell.

```powershell
$secret = Read-Host "Gemini API key" -AsSecureString
try {
  $env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new("", $secret).Password
  powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 visual -Budget 1
} finally {
  Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue
  $secret.Dispose()
}
```

Keep SkyPulse foreground with the entire workspace visible. **Ready** requires matching screen pixels across at least 250 ms with stable native client bounds, DPI, position and window identity. If blocked, uncover the panel and click the title bar. Initialization has no trial deadline. Click **Begin visual test** once. Leave the window untouched until Finished. Check the leftmost control against Last.

The guide randomizes the layout and asks for the leftmost button without giving its color. It captures a new image after commitment even when the pixels are identical. The visual route skips local planning and answer reuse. Only budget 1 is accepted. No retries or mock fallback. Dispatch requires a parsed Gemini click matching both the original leftmost target and current hit test. Success also requires a Windows receipt and a matching post-action capture.

Inspect summary.json under visual or the single rows.json entry. requests counts attempted HTTP posts, http_responses counts returned headers and parsed_responses counts valid actions. A post alone cannot prove provider receipt or billing. http_status may be null. first_output_ms and inference_ms start at inference including JPEG encoding. intent_ms and verified_ms start at instruction commitment. Missing events stay null. Check expected_target, proposed_target, actual_target, action_source, passed and failure. Only provider-reported usage can establish token totals. Keep raw traces private.

The original failed run stopped at the pre-inference pixel comparison about 51 ms after commitment. No screenshot was retained. A separate 120 DPI probe reproduced three mismatched startup frames before the fourth matched with unchanged window geometry. The readiness gate preserves exact pixel checks.

The adapter targets the [stable multimodal model](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite), [v1beta streaming endpoint](https://ai.google.dev/api/generate-content) and [structured output](https://ai.google.dev/gemini-api/docs/structured-output). It sends x-goog-api-key, inline JPEG and text, requests SSE and validates completed JSON. Transport fixtures cannot confirm project access or actual provider acceptance.

## F · external smoke

Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 external` to approve a fresh temporary Windows Notepad document. Leave it foreground and untouched. Hold Escape to abort. Check that hello appears and discard the tab without saving. A small empty file may remain in the system temporary directory. No existing document should be selected. Unexpected focus, unsupported editors and changed geometry fail closed.


### Reading the timing evidence

The summary retains end_ms for all successful timed actions. ordinary_end_ms and ordinary_under_1s separately summarize successful ordinary action tasks 1–6 and 8. Clarification and Stop have no dispatch latency. The trial rows include actual lab receipt events, a failure reason, profile and configured delays. Historical rows lacked these details.

For task 7 cancellation_ms measures PTT press to intent invalidation on a successful interruption. cancellation_ack_ms measures press to the armed mock coroutine observing cancellation, correlated by request ID. observed_cancel_ack_ms reports acknowledgments even if the replacement later fails. Missing cancellation events remain null. A click already posted cannot be undone. These metrics say nothing about a cloud request's billing or termination.
