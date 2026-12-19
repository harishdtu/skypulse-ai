# Interactive validation

Use the README installation and model download, then open PowerShell in the repository. The launcher explicitly authorizes lab input in interactive modes. The offline check does not consume credits.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 check
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 human
```

## D · human voice with local mock

Keep the panel foreground. Check the displayed device and dBFS meter while speaking. Select a device with -Mic 1 or another index from .venv/Scripts/python -m sounddevice. Human mode uses 16 kHz mono PCM16 and a fixed Vosk grammar shared by all trials, including unknown and distractor phrases. It never narrows the grammar to the current target. This is constrained command recognition. Do not compare it directly with unrestricted dictation.

US English is the default. For Indian English install the [official lightweight model](https://alphacephei.com/vosk/models) once if missing.

```powershell
curl.exe -fL https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip -o .venv/indian-model.zip
Expand-Archive .venv/indian-model.zip .venv
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 human -Mic 1 -Accent in
```

**If the microphone fails**, inspect the PowerShell traceback. The dashboard identifies the failing stage. Select System default or a numbered input in the dropdown, then click Retry Microphone. Use a device supporting 16 kHz mono signed PCM16 (Realtek 1 on the tested machine). Wait for a valid audio block before Hold to talk becomes available. A retry clears calibration and preserves earlier scored rows. Recalibrate and click Resume trials. An idle overflow discards stale audio and continues. A gap during an utterance discards that command and requires a retry. No audio is saved.

**Practice first.** Wait for the microphone to be ready, hold the button, say “click the green button”, then release. This practice step cannot dispatch actions and is excluded from measurements. Repeat until recognized. If the level stays flat while speaking, check hardware mute, Windows microphone permissions and the selected input. If CLIP appears, reduce gain. Try the other model if needed. At MIC READY press and hold, wait for SPEAK NOW, then speak. The display shows the expected and decoded phrases. If a usable transcript differs, retry or select **Continue without calibration**. This starts the same ten tasks without credit for practice. Silent, unknown or disconnected inputs cannot bypass calibration. The local calibration.json records each decision, rows identify the active choice and calibration_bypassed in the summary flags any bypass.

**Measured prompts** — say the first command again. Hold once per prompt, release after the last word and wait for the next prompt. On task seven click Arm replacement once and press Hold as soon as the request is active. If the two-second window expires the replacement will count as a failure. If the agent stops early, click Start to continue. Wait for Finished after task ten.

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

The ignored live-number directory contains rows.csv, rows.json, summary.json and a local comparison.csv with expected, decoded and normalized commands. No audio is saved. Keep this directory private. A completed run always has ten rows including silent or failed attempts. Closing early records remaining slots separately in incomplete.json. Never count those as human attempts. The stop and clarification tasks have no action latency. Only correct tasks contribute to latency percentiles. observed_dispatches also counts failed actions. Timings remain null where the corresponding event was absent. Normalization handles case, spacing, punctuation and the Indian model's “left most” spelling. The multi-step “and” connector is converted only for execution. Receipt count, order, revision, verification and scroll direction must match. Task seven additionally checks cancellation of the active request.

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

The guide randomly chooses a layout and asks for the leftmost control without naming a color. A fresh process has an empty cache and no deterministic route for this instruction. Wait for Finished, inspect the actual leftmost button and Last, then close. Verify source gemini-text, correct outcome, calls and response counts, first output, dispatch, verified time and usage where provided. A missing key, quota error, rejection, timeout or absent dispatch is not a pass. No mock fallback. A retry also requires budget. The separate live mode accepts typed commands with an explicit budget.

The adapter targets the [stable multimodal model](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite), [v1beta streaming endpoint](https://ai.google.dev/api/generate-content) and [structured output](https://ai.google.dev/gemini-api/docs/structured-output). It sends x-goog-api-key, inline JPEG and text, requests SSE and validates completed JSON. Transport fixtures cannot confirm project access or actual provider acceptance.

## F · external smoke

Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 external` to approve a fresh temporary Windows Notepad document. Leave it foreground and untouched. Hold Escape to abort. Check that hello appears and discard the tab without saving. A small empty file may remain in the system temporary directory. No existing document should be selected. Unexpected focus, unsupported editors and changed geometry fail closed.
