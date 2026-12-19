# Two-minute recording guide

Use a quiet room, close private windows, turn notifications off, check microphone permissions and complete the Vosk setup in README. Rehearse once with the panel unobscured. Run the activation command below from the project directory.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 voice
```

Wait for “hold to talk”. Open docs/BENCHMARK_REPORT.md in a second clean window. On Windows 11 open Snipping Tool, select Record and New, outline only the prepared demo area, enable the microphone with consent and start. Keep the report behind the app until the actions finish. Use separate clearly labeled clips when switching providers. Keep all key prompts and terminal history off camera.


Use the published Gemini result for the evidence segment. Keep the recording offline and label the report as a previous run.

|Seconds|Exact narration|Operation and evidence|
|---|---|---|
|0–10|“I’m Harish Vasamsetti. A screen can change while a model thinks. SkyPulse checks whether a planned action is still wanted and still valid.”|Show target, status, revision and moving frame count.|
|10–30|“This is my microphone, local streaming recognition and the mock visual provider.”|Hold and say “Click the green button”. Release, wait for Green, then hold and say “Scroll down”. Show Target visible.|
|30–45|“The frame counter keeps moving while inference runs. Simple commands like scrolling skip the model. A visual click needs a target from the screen.”|Show frame count, calls and dispatch history in mock mode.|
|45–65|“The first request is pending. Watch the revision change when I replace it. A late answer cannot authorize the old click.”|Prepare “actually click green instead” on clipboard. Submit “click blue”, immediately Ctrl+A, Ctrl+V and Enter in the entry. Show cancelled and the new dispatch. For rehearsal use the module with --execute --delay 2.|
|65–80|“Now I am moving the target during inference. The old pixels no longer match, so the agent rejects the proposal and plans again.”|Run “click blue” and immediately press Swap layout. Show stale count and moved Blue. Press Escape.|
|80–105|“Both offline architectures took about 44 milliseconds to dispatch. The optimized version saved 60 of 690 calls. Separately, all ten human voice tasks passed with mock inference. Seven ordinary commands had a median of 203 milliseconds from speech end to dispatch.”|Show the paired replay table and human results, then open the published visual evidence.|
|105–120|“In one prior live Gemini trial, a screenshot and text prompt led to a verified Next click in 2.89 seconds. Inference took 2.77 seconds. Integrated voice-to-Gemini remains unmeasured.”|Show the prior result, single-trial label and repository URL.|

Review audio, the actual action results and any failed attempts. Never substitute rehearsed claims for the observed outcome. Save the MP4 outside Git and verify the shared link signed out. For microphone problems check Windows permissions and -Mic. For PermissionError refocus the lab. For an obscured frame move other windows away.

The [silent audit clip](../smoke-audit.webp) was captured with `python -m skypulse --execute --smoke --record-smoke --delay 1`. This command requires the output path to be unused. Use a clean temporary working directory with the editable package installed.
