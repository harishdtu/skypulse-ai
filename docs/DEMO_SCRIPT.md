# Two-minute recording guide

Use a quiet room, close private windows, turn notifications off, check microphone permissions and complete the Vosk setup in README. Rehearse once with the panel unobscured. Run the activation command below from the project directory.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 voice
```

## Recording plan · 02:00

Wait for Hold to talk. Pre-open BENCHMARKS.md and the public sandbox in clean windows. Prepare “actually click green instead” on the clipboard. In Windows Snipping Tool select Record, frame the demo area and enable narration. Keep secrets and private traces off screen. Use the existing published evidence for Gemini. No new request is needed.

Record twelve ten-second segments. Start each line at its cue, pause for the visible result and hold the frame until the next cut. Only hold the talk button for the quoted commands in the second segment. Trim the exported video to exactly 02:00 and check the duration before sharing.

|Time|Screen action|Spoken narration|
|---|---|---|
|00:00–00:10|Show the native Windows lab with the mock badge and moving frame counter.|I’m Harish Vasamsetti from Delhi Technological University. What happens when you change your mind while a computer agent is still thinking?|
|00:10–00:20|Hold, speak, release and wait for Green. Repeat for scrolling.|This is local Vosk with mock inference. “Click the green button.” “Scroll down.”|
|00:20–00:30|Point to Last, the scroll result, calls and frame count.|The screen keeps updating while I speak. Scrolling takes the local route. A visual click needs a target from the screen.|
|00:30–00:40|Type click blue. Press Enter, then immediately Ctrl+A, Ctrl+V and Enter before the one-second delay ends.|Watch the revision number. I’m replacing Blue with Green while the first request is pending.|
|00:40–00:50|Show the cancellation counter and latest receipt. Prepare click blue again.|Green received the click. Replacing an instruction cancels pending work. A late answer also has to pass a revision check.|
|00:50–01:00|Submit click blue and immediately press Swap layout. Show the stale counter and new Blue location.|Now I’ll move the target. The pixels changed, so SkyPulse discards the old proposal and checks the new layout.|
|01:00–01:10|Show the resulting click, then press Escape. Show stopped status.|Before dispatch, the agent checks focus, geometry and the target. Escape stops pending work. Windows may still deliver input already posted.|
|01:10–01:20|Show the replay table in BENCHMARKS.md. Highlight attempts and P95.|Across 450 offline scenarios per arm, the optimized version saved 60 model calls. The improvement in tail latency was modest.|
|01:20–01:30|Show Human speech with mock inference. Point to the seven ordinary tasks.|All ten guided human tasks passed with mock inference. Seven ordinary actions had a median speech-end latency of 203 milliseconds.|
|01:30–01:40|Show Live Gemini visual grounding. Highlight the previous result and Next receipt.|Here’s a separate recorded result. Gemini received a screenshot and text asking for the leftmost button. Windows confirmed the Next click.|
|01:40–01:50|Point to inference and verified completion. Keep the sample size visible.|Verification took 2.89 seconds, including 2.77 seconds of inference. That’s one visual trial. Integrated voice-to-Gemini latency remains unmeasured.|
|01:50–02:00|Show the public sandbox and repository link. Hold the final frame to 02:00.|Try Interrupt in the browser sandbox. It uses simulated inference. The repository includes the Windows implementation, tests and measured results. Thank you.|

Review the actual outcomes before using each line. Retake a missed interruption locally. Save the MP4 outside Git, review audio and privacy, and check the sharing link signed out.
