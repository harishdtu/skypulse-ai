# Two-minute recording guide

Use a quiet room, close private windows, turn notifications off, check microphone permissions and complete the Vosk setup in README. Rehearse once with the panel unobscured. Run the activation command below from the project directory.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 voice
```

Wait for “hold to talk”. Open docs/BENCHMARK_REPORT.md in a second clean window. On Windows 11 open Snipping Tool, select Record and New, outline only the prepared demo area, enable the microphone with consent and start. Keep the report behind the app until the actions finish. Use separate clearly labeled clips when switching providers. Keep all key prompts and terminal history off camera.


Before recording, rehearse the voice command and open the audit report. For the live clip use the secure one-request command in [live validation](LIVE_VALIDATION.md) only with authorization. Start capture before the lab appears. Each retake can consume another request. Keep the active lab in focus. Use the voice launcher again for the interruption and layout clips.

|Seconds|Exact narration|Operation and evidence|
|---|---|---|
|0–10|“I’m Harish Vasamsetti. A screen can change while a model thinks. SkyPulse checks whether a planned action is still wanted and still valid.”|Show target, status, revision and moving frame count.|
|10–30|“This is my microphone, local streaming recognition and the mock visual provider.”|Hold and say “Click the green button”. Release, wait for Green, then hold and say “Scroll down”. Show Target visible.|
|30–45|“I’m asking Gemini to click the leftmost button. The layout is chosen at launch and the prompt gives no color or coordinates.”|Show LIVE, current instruction, position, request and actual result. If blocked, say “I have not validated Gemini. This is the local pixel-grounding test.” Run “click the leftmost button” in mock.|
|45–65|“The first request is pending. Watch the revision change when I replace it. A late answer cannot authorize the old click.”|Prepare “actually click green instead” on clipboard. Submit “click blue”, immediately Ctrl+A, Ctrl+V and Enter in the entry. Show cancelled and the new dispatch. For rehearsal use the module with --execute --delay 2.|
|65–80|“Now I am moving the target during inference. The old pixels no longer match, so the agent rejects the proposal and plans again.”|Run “click blue” and immediately press Swap layout. Show stale count and moved Blue. Press Escape.|
|80–105|“These are offline trials. Each arm verified 330 action tasks and handled 120 non-action cases. Median dispatch was about 44 milliseconds in both. The optimized arm saved 60 of 690 calls. A separate synthetic repeat test saved one third.”|Show audit report and comparison. Keep human and model latency labels separate.|
|105–120|“The agent checks focus, geometry and pixels before sending input. Already posted input cannot be recalled. The Notepad demo is restricted to a fresh document. Live latency needs separate evidence.”|Show stopped state and repository URL.|

Review audio, the actual action results and any failed attempts. Never substitute rehearsed claims for the observed outcome. Save the MP4 outside Git and verify the shared link signed out. For microphone problems check Windows permissions and -Mic. For PermissionError refocus the lab. For an obscured frame move other windows away. For quota or credential errors keep the live step explicitly blocked.

The [silent audit clip](../smoke-audit.webp) was captured with `python -m skypulse --execute --smoke --record-smoke --delay 1`. This command requires the output path to be unused. Use a clean temporary working directory with the editable package installed.
