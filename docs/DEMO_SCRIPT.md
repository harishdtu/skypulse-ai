# Two-minute recording guide

Use a quiet room, close private windows, turn notifications off, check microphone permissions and complete the Vosk setup in README. Rehearse once with the panel unobscured. Run the activation command below from the project directory.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo.ps1 -Voice
```

Wait for “hold to talk”. Open docs/BENCHMARK_REPORT.md in a second clean window. On Windows 11 open Snipping Tool, select Record and New, outline only the prepared demo area, enable the microphone with consent and start. Keep the report behind the app until the actions finish. Record in one take.

|Seconds|Show and say|
|---|---|
|0–10|Explain that a sequential model may return after the user has already changed their mind. Identify the mock provider and real Windows panel.|
|10–30|Hold the voice button, say “click the green button”, release. Show partial and final text and Last. Say “scroll down” and show Target visible.|
|30–50|Run “click next then type hello”. Point to the changing frame ID while the request is active. Compare the request counter before and after typing.|
|50–70|Prepare “click green” on the clipboard. Run “click blue”, immediately focus the command box, Ctrl+A, Ctrl+V, Enter during the one-second mock delay. Show the cancellation counter and the single green dispatch. Rehearse with a longer --delay 2 if needed.|
|70–90|Submit “click blue” again. Immediately press Swap layout. Show the stale counter rise before the click lands on the moved Blue. Press Esc and show stopped.|
|90–110|Bring forward the report. Explain that the comparison uses text replay, 690 versus 630 calls, a slightly slower optimized median and only about one millisecond better P95.|
|110–120|State the panel-only boundary and unmeasured live model delay. Stop recording.|

Review both picture and sound. Check the absence of unrelated screen content, credentials or unintended audio. Save the approved MP4 outside Git, upload it to the candidate's chosen sharing service and check access in a signed-out browser. The repository's smoke.webp is silent, short, text-driven evidence. It does not stand in for this recording.

For a repeatable smoke run use demo.ps1 -Smoke. To produce a new silent panel clip, use a fresh working copy without an existing smoke.webp and run `python -m skypulse --execute --smoke --record-smoke --delay 1`. That flag consents to saving only matching panel captures. Avoid interaction during the smoke test.
