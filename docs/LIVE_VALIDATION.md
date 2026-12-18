# Interactive validation

Use the README installation and model download, then open PowerShell in the repository. The launcher explicitly authorizes lab input in interactive modes. The offline check does not consume credits.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 check
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 human
```

## D · human voice with local mock

Wait for Hold to talk. Hold while speaking each displayed phrase and release after finishing. Wait for the prompt to advance. On task seven click Arm replacement, wait for the request number, then immediately speak the replacement during the two-second mock delay. Stop comes last. If an earlier misrecognition stops the app, press Start. Select another input with -Mic followed by its numeric device ID. Keep the window foreground. Close it when the summary appears.

Each session writes ignored live-<number>/rows.csv, rows.json and summary.json. Review failures, exact normalized phrase match rate and successful timing sample counts. Task success compares actual receipts, status and scroll direction. For the interruption, a model call must have been active and cancelled. Recognition is exact utterance match, not word error rate. A missed activation with no loud block requires another attempt. Report this limitation with results.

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
