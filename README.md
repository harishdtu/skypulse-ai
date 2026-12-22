# SkyPulse AI
**Real-time interruptible computer-use agent** · Harish Vasamsetti · Delhi Technological University

[Architecture](ARCHITECTURE.md) · [Benchmarks](BENCHMARKS.md) · [Challenges and solutions (Word)](Harish_Vasamsetti_SkyPulse_Challenges_and_Solutions.docx) · [Two-minute script](docs/DEMO_SCRIPT.md)

**[Open the interactive demo](https://harishdtu.github.io/skypulse-ai/)** · [Browser implementation and tests](web-demo/README.md) · No installation or API key required.

In Chrome, hold **Hold to talk**, allow microphone access and say “Click the green button.” Release to finish. If the permission prompt interrupts the first attempt, press again. You can also type commands or choose **All 10 commands**.

1. Run “Click next and type hello” to see a two-step action.
2. Select **Interrupt → Start Blue → Replace with Green** within five seconds. Check the cancellation count.
3. Select **Stale layout → Plan click → Swap now** and wait for the rejection.
4. Select **Clarify → Ask agent** and choose a target. Try **Stop → Start action**, then **Emergency stop** or Escape. Resume when ready.

The Next.js demo uses browser Web Speech recognition, which may send audio to the browser’s speech service. Its TypeScript agent controls only the virtual desktop using simulated inference. It ports intent revisions, cancellation and dispatch checks. It does not capture or drive your computer. Browser timings start at intent submission. Published Windows results are historical and labeled separately. The native Python application below uses Vosk, screen capture and Windows input.

A person changes their mind while a model is still deciding where to click. Which command wins? SkyPulse keeps observing a Windows workspace during inference, invalidates superseded plans and checks the pixels again at dispatch. Every lab action passes a final revision, focus, identity, geometry and pixel check. A separate opt-in Windows smoke test targets a fresh Notepad document.

**138 offline tests · 90/90 stale challenges handled per architecture · 330 verified action tasks per arm.** The new Windows replay measured 43.945 vs 43.467 ms median dispatch. Repeated synthetic clicks used 33.3% fewer requests.

**Live Gemini visual grounding · one Windows trial** — Given a screenshot and “click the leftmost button”, Gemini selected Next. Windows confirmed the click. Inference took **2,772.483 ms**, intent to dispatch **2,827.611 ms** and verified completion **2,889.678 ms**. This exceeded one second. One observation cannot estimate accuracy or typical latency. Integrated voice-to-Gemini latency remains unmeasured. [Sanitized result](benchmarks/gemini-visual/summary.json) · [Timing and capture analysis](docs/BENCHMARK_REPORT.md#live-gemini-visual-grounding)

**Human speech with mock inference** — All 10 guided outcomes passed without bypassing calibration. Vosk matched 9 of 10 prompts exactly after normalization. All seven ordinary actions dispatched within one second of estimated speech end (P50 **203.411 ms**, P95 **307.727 ms**). Including the interruption, P95 was **1,007.269 ms** across eight action trials. The mock used a 50 ms delay for ordinary inference and a 2,000 ms delay for the armed request. [Results and limits](docs/BENCHMARK_REPORT.md#human-speech-with-mock-inference) · [Sanitized evidence](benchmarks/human-fast)

[Audit comparison](docs/REGRESSION_COMPARISON.md) · [Guided validation](docs/LIVE_VALIDATION.md) · [Submission](docs/SUBMISSION.md)

[Requirements and gates](docs/ASSIGNMENT_REQUIREMENTS.md) · [Demo script](docs/DEMO_SCRIPT.md) · [Measured results](docs/BENCHMARK_REPORT.md) · [Safety](docs/SAFETY.md)

![Silent Windows smoke run of the controlled panel with mock inference](smoke-audit.webp)

The recording shows the actual captured panel during a text-driven mock run. Only matching panel frames were retained. The narrated microphone demo remains to be recorded.

## Windows quick start

Use x64 CPython 3.13 with Tk and an unlocked interactive desktop. Run in PowerShell at the repository root. Replace the launcher with your Python 3.13 executable if necessary.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-win.txt
.\.venv\Scripts\python -m pip install -e . --no-deps
.\.venv\Scripts\python -m skypulse
```

For the final launcher run `powershell -NoProfile -ExecutionPolicy Bypass -File .\demo-final.ps1 check` and change the last word to select a mode. The default launcher mode enables scoped lab input with mock inference. Close each session before starting another.

|Mode|Purpose|
|---|---|
|offline / smoke|Interactive lab or automated Windows sequence|
|voice / human / human-fast|Local PTT or ten guided trials. Mock inference waits 2 s in human and 50 ms in human-fast. The armed request always waits 2 s unless interrupted.|
|live / visual|Gemini interface or randomized leftmost button trial. Requires a key and -Budget. See [secure setup](docs/LIVE_VALIDATION.md)|
|external|Approve one new Notepad document, click and type hello. Hold Escape to abort|
|bench|Run A, B and E and regenerate benchmarks/audit|

For the direct Python command above the default is local mock, dry run, microphone off. Close that window before launching another. The following commands explicitly enable Windows input to the lab.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo.ps1 -Smoke
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo.ps1
```

Keep the panel unobscured. Run `click blue then type hello then scroll down`. While a click is pending, submit `actually click green instead`. Use **Swap layout** during another blue click. The stale counter should rise before re-grounding. **Esc** stops work while the window has focus. **Start** resumes without replaying the old instruction.

Other commands include `double click next`, `select all`, `clear field`, `scroll up`, `wait`, `noop` and `stop`. Type commands support up to 32 lowercase ASCII letters, digits and spaces after normalization. The mock recognizes explicit English button names and grounds targets from color pixels. It asks for clarification via status when unsure.

### Local speech

```powershell
curl.exe -fL https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip -o .venv/model.zip
Expand-Archive .venv/model.zip .venv
powershell -NoProfile -ExecutionPolicy Bypass -File .\demo.ps1 -Voice
```

Hold **Hold to talk**, say “click the green button” and release. For hands-free mode run `.\.venv\Scripts\python -m skypulse --execute --voice .venv/vosk-model-small-en-us-0.15 --trace`. Add `--mic 1` to select device 1 or enumerate with `python -m sounddevice` in the environment. A failed microphone leaves the text box available. Vosk streams partial words locally. Only a final transcript can authorize work.

### Optional Gemini

For the [one-request visual check](docs/LIVE_VALIDATION.md), keep the Windows lab focused and unobstructed. Wait for **Ready**, then click **Begin visual test** once. The guide checks a fresh screenshot after commitment and rejects a changed layout or wrong target before input. The public browser demo uses mock inference.

Set `GEMINI_API_KEY` in the process environment through your secret manager. No .env file is loaded. With explicit authorization to incur provider charges and transmit the synthetic panel and instruction, use `.\.venv\Scripts\python -m skypulse --live --budget N --quality 80 --trace` replacing N with a positive integer. Default budget is zero. Add `--execute` only for controlled input. Each attempt, including a retry, consumes one slot. Dry run can still spend API credits.

The [Gemini 3.1 Flash-Lite model](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite) accepts images and text. The adapter consumes [streamGenerateContent](https://ai.google.dev/api/generate-content) SSE and validates complete JSON. Only user-initiated steps, changes invalidating an active step and bounded retries trigger calls. Confirmed local commands bypass inference. Usage counters are meaningful only when returned by the provider. No pricing assumption is used.

## Design

```mermaid
flowchart LR
  Screen -->|ROI capture| Frame[Latest frame and SHA-256]
  Mic --> VAD --> Vosk --> Intent[Versioned intent]
  Text --> Intent
  Intent --> Scheduler
  Frame --> Scheduler
  Scheduler --> Local[Exact commands]
  Scheduler --> Model[Mock or Gemini]
  Local --> Guard
  Model --> Guard
  Frame -->|fresh capture| Guard
  Intent -->|revision fence| Guard
  Guard -->|Win32 messages| Lab
  Lab --> Verify --> Scheduler
  Verify --> Dashboard
  Intent --> Dashboard
```

[Architecture](docs/ARCHITECTURE.md) describes cancellation and bounded queues. [Trade-offs](docs/TRADEOFFS.md) lists limitations and next experiments.

## Repeat the measurements

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check .
.\.venv\Scripts\ruff format --check .
.\.venv\Scripts\mypy skypulse
.\.venv\Scripts\python -m skypulse.bench --trials 30
```

The command replaces only the A outputs in benchmarks/audit. Run python -m skypulse.experiments 5 afterward for B, E and the combined analysis. [Methodology](docs/BENCHMARK_METHODOLOGY.md) defines endpoints and exclusions.

|Windows mock replay|Sequential|Optimized|
|---|---:|---:|
|Correct scenario outcomes|450/450|450/450|
|Intent to first dispatch P50 / P95, ms|43.945 / 107.268|43.467 / 105.250|
|Verified completion P50, ms|49.676|49.490|
|Mock calls|690|630|
|Stale challenges handled|90/90|90/90|

Calls fell 8.70%. P50 improved 0.478 ms and P95 improved 2.018 ms within this run. The local path measured 0.365 ms P50. Cross-run optimized P95 worsened by 0.539 ms. The combined results provide little evidence for a broad latency win. Sub-second speech-end latency with live Gemini remains a target. See the [raw CSV](benchmarks/audit/raw.csv) and [event traces](benchmarks/audit/raw.json). MIT covers the project code. Dependencies and the separately downloaded speech model retain their own licenses.
