# Submission audit

Candidate Harish Vasamsetti, Delhi Technological University. The workspace contained no official assignment PDF or separate instructions. The supplied engineering challenge is the traceability baseline. Section numbers follow that brief.

|Sections and requirement|Implementation|Test or demonstration evidence|
|---|---|---|
|1–3 working concurrent agent, Windows setup|pyproject.toml, demo.ps1, skypulse/core.py|Smoke, test_shutdown, README|
|4 capture, latest frame, age, changes and coordinates|device.py, core.py, lab.py|test_buffer, test_change, test_coords, smoke.webp|
|5 speech, partial and final, fallback|audio.py, __main__.py|test_speech, test_late_final, [human command comparison](../benchmarks/human-fast/comparison.csv)|
|6 versioned state and dispatch validation|core.py Frame, Proposal, Engine|test_rejection, test_screen_guard, test_same_visual_newer_id|
|7 bounded requests, streaming and recovery|providers.py, core.py model|test_provider.py synthetic SSE, test_busy, test_timeout, test_budget|
|8 local commands and grounding|providers.py local, Mock and Gemini|test_no_coordinate_fast_path, benchmark fast50|
|9 actions, verification, dry run|device.py, lab.py, core.py|test_shortcuts, test_dry, test_wait, smoke.webp|
|10 replacement during capture, speech, planning, queue and verification|core.py invalidate and run, audio.py|test_during_capture, test_barge_in, test_ignores_cancel, test_queue_cancel, test_irrevocable, [task 7 acknowledgment](../benchmarks/human-fast/rows.csv)|
|11 request reduction and usage|core.py count, providers.py|test_dedupe, raw.csv calls and cancelled|
|12 safety and shutdown|core.py validate, device.py targeted dispatch|test_secret, test_pause, test_retention, SAFETY.md|
|13–15 fair comparison, 15 cases, performance|bench.py, benchmarks/|test_scenarios, test_nearest_rank, test_tail_threshold, BENCHMARK_REPORT.md|
|16 dashboard|__main__.py|demo.ps1, DEMO_SCRIPT.md|
|17 automation|tests/, .github/workflows/offline.yml|pytest, Ruff and mypy commands in README|
|18–19 documentation and recording|README, docs/, demo.ps1|smoke.webp and DEMO_SCRIPT.md|
|20–23 publication, efficiency, gates, scoring|LICENSE, .gitignore, workflow, git history|local audit below, GitHub Actions run and final delivery report|

## Quality gates

|Gate|Verdict|Evidence|
|---|---|---|
|Application starts and demo launcher works|PASS|PowerShell demo.ps1 -Smoke completed in an interactive Windows session|
|Screen capture|PASS|480 × 220 exact match. One run observed 16.77 FPS with 20 requested, another 17.96 while recording|
|Microphone input|PASS|Realtek index 1 produced 800 signed 16-bit samples at 16 kHz accepted by local Vosk|
|Streaming STT|PASS|In-memory Windows synthesized speech yielded “click”, “click the”, “click the green”, then “click the green button” and its final result|
|Human speech through verified action with mock inference|PASS|[Human-fast session](BENCHMARK_REPORT.md#human-speech-with-mock-inference) · 10/10 correct, eight action trials, seven ordinary speech-end latencies under one second. Calibration matched.|
|Windows action smoke|PASS|Blue, hello, scroll and Green twice received in order via targeted Windows messages|
|Live multimodal API|PASS|providers.py, core.py, guide.py, test_visual.py and [one verified live Windows trial](../benchmarks/gemini-visual/summary.json) with HTTP 200|
|Sequential and optimized baseline|PASS|450 correct replay scenarios per arm|
|Interruption and stale rejection|PASS|Queue cancellation and ignored-cancellation tests, 90/90 stale challenges per arm|
|Benchmarks generated|PASS|Raw CSV and JSON, summary, SVG and report from measured runs|
|Meaningful aggregate P95 improvement|FAIL|1.88% paired gain misses the 20% goal. Cross-run P95 regressed|
|Offline tests|PASS|138 passed locally on Python 3.13.3|
|Lint and format|PASS|ruff check and ruff format --check|
|Type checking|PASS|mypy skypulse, eleven source files|
|Secret hygiene|PASS|Reviewed staged file list, credential patterns and ignored environment. No known credentials|
|Setup|PASS|Isolated Python 3.13 installation, editable package, pip check and smoke|
|Narrated 90–120 second demo|BLOCKED|Only silent panel evidence captured. Candidate narration and sharing remain|

## Additional audit evidence

No independently accessible official assignment post was located. The supplied descriptions remain the reference. See [live validation](LIVE_VALIDATION.md), tests/test_audit.py, skypulse/guide.py, external.py, experiments.py and [audit evidence](BENCHMARK_REPORT.md). The redesigned launcher and lab smoke passed with 17.12 FPS observed, and the silent recording pass measured 17.60 FPS. The default audio driver required callback timestamps. External input passed one Notepad smoke. The guided voice session used mock inference. The single live screenshot and text trial took 2,827.611 ms to dispatch. Integrated live voice-to-Gemini remains unmeasured. Demo preparation is complete, narration remains outstanding.

## Submission

Verify the latest Windows workflow on GitHub. Use the public repository URL, the reviewed recording link and the benchmark report in the official challenge form. Include the candidate's name and institution. Separate browser mock, offline replay, human speech with mock inference and the live visual trial. No submission portal or deadline was supplied. No application was submitted on the candidate's behalf.
