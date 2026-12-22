# SkyPulse AI benchmarks

The Windows replay measures scheduling and request efficiency. The human session measures speech with mock inference. The live Gemini trial measures visual grounding from text and a screenshot. **No integrated live voice-to-Gemini latency was measured.** Browser session timings are separate.

## Sequential versus optimized replay

Windows, Python 3.13.3. Each arm ran 15 scenarios × 30 measured rounds after warm-up. Order alternated. Both used the same final text, 480 × 220 simulated lab, mock provider, safety checks and receipt assertions. Neither used speech, OS input or the network. The sequential arm observes on demand and calls the model for every step. The optimized arm starts with a populated latest-frame slot, requests 30 Hz capture and resolves exact commands locally. Initial background warm-up is excluded from intent latency.

|Metric|Sequential|Optimized|
|---|---:|---:|
|Correct scenarios|450/450|450/450|
|Current dispatch samples|330|330|
|Intent to dispatch P50 (ms)|43.945|43.467|
|P95 (ms)|107.268|105.250|
|P99 (ms)|108.758|106.883|
|Verified P50 (ms)|49.676|49.490|
|Verified P95 (ms)|109.216|107.106|
|Model path P50 (ms)|43.945|47.585|
|Local path P50 (ms)|No local route|0.365|
|Attempts|690|630|
|Attempts per correct scenario|1.533|1.400|
|Stale cases handled|90/90|90/90|

The optimized arm used **60 fewer calls (8.70%)**. P95 improved by 2.018 ms (1.88%), below the 20% target. The model-path median increased and the arms route different task mixes. The small aggregate timing difference gives limited evidence of a general speedup. The 120 correct non-action scenarios per arm contribute to success and request counts only. The separate repeated-click workload saved 25 of 75 calls (33.3%).

Run `python -m skypulse.bench --trials 30` after [installation](README.md). See [methodology](docs/BENCHMARK_METHODOLOGY.md), [raw CSV](benchmarks/audit/raw.csv) and [published replay](benchmarks/audit/report.md).

## Audit evidence

|Suite|Evidence|Outcome|
|---|---|---|
|A offline|[900 trials](benchmarks/audit/report.md)|330 verified current action tasks and 120 correct non-action outcomes per arm|
|B synthetic|[150 tasks](benchmarks/audit/analysis.md)|75 vs 50 calls. All 75 tasks per arm passed|
|C Gemini|[Protocol](docs/LIVE_VALIDATION.md)|[1/1 verified Windows click](benchmarks/gemini-visual/summary.json), guided text and screenshot|
|D human speech, mock inference|[Sanitized session](benchmarks/human-fast/summary.json) · [Protocol](docs/LIVE_VALIDATION.md)|10/10 correct outcomes, 9/10 exact normalized transcripts, no calibration bypass|
|E stress|[300 cases](benchmarks/audit/stress.csv)|300 correct, including 60 stops. No obsolete actions observed|
|F Notepad|[Safety boundary](docs/SAFETY.md)|One fresh tab, 120 DPI. Click and hello posted. Visible change rectangle (20,20) to (71,42) in the edit crop|

[Comparison](docs/REGRESSION_COMPARISON.md) · [Stages, intervals and plots](benchmarks/audit/analysis.md) · [Interpretation](docs/PERFORMANCE_ANALYSIS.md)

A counted 690 vs 630 started attempts, 510 vs 450 returned decisions, 90 vs 90 cancellations, 30 vs 30 retries and 300 vs 360 suppressions including duplicate submissions. Calls divided by 330 verified action tasks including overhead were 2.091 and 1.909. Request counts exclude any billing inference. Replay has no cloud token cost. The separate visual trial recorded token usage only.

## Live Gemini visual grounding

The [sanitized result](benchmarks/gemini-visual/summary.json) comes from the latest successful guided Windows visual session. Its single row matched the CSV, JSON, summary and local event trace. The earlier pre-request startup failure remains separate. The guide randomized the layout and supplied a screenshot plus “click the leftmost button”. The expected, proposed and received target was **Next**. One request to `gemini-3.1-flash-lite` returned HTTP 200, one parsed response and one verified Windows receipt. Usage was 1,191 input and 32 output tokens, 1,223 total.

|Interval|Observed ms|
|---|---:|
|Inference start to first output|2,772.352|
|Inference start to parsed response|2,772.483|
|Intent to dispatch|2,827.611|
|Intent to verified completion|2,889.678|

**The trial exceeded one second.** The inference interval occupied 98.0% of time to dispatch. It includes JPEG preparation, transport and provider work. These timings cannot isolate server compute. Only 0.131 ms separated first output from parsing the complete response. Acting on partial JSON would have saved little and bypassed validation. Local scrolling and explicit text entry avoid that round trip. For visual decisions, concurrent capture keeps checking the workspace while waiting and allows interruption. These two sessions use different inputs and timing origins, so they cannot establish a comparative speedup.

**Capture diagnostics.** The background worker counted 204 failed observations across the entire session, including readiness checks. It clears the frame on exceptions such as foreground loss or geometry changes. The counter stores neither causes nor timestamps. At the configured 20 Hz, 204 failures alone would take about ten seconds, longer than the 2.890-second trial. Most therefore preceded commitment. The exact split and cause are unknown. Of 132 published frames, 127 repeated previous pixels. Commitment used frame 79, inference began on 80, response arrived on 128, dispatch used 130 and verification finished on 132. All required captures succeeded. Transient background errors during the trial cannot be ruled out. Future visual rows record pre-commit and active background failures separately.

This is one successful observation, insufficient to estimate general accuracy or latency percentiles. No integrated live voice-to-Gemini measurement exists. The public sandbox runs mock inference.

## Human speech with mock inference

This is the latest completed **human-fast** session at the time of publication, selected by directory order. It is one person's ten prompted trials, not an average over sessions. Previous runs remain private and separate. A human spoke into the microphone using push-to-talk. Local Vosk small Indian English 0.4 used the same constrained grammar for all prompts. The lab used a deterministic visual mock with 50 ms per ordinary inference and a 2,000 ms delay on the armed Blue request. Local text and scroll commands bypass inference. **No Gemini request was made in this session.**

|Measured interval|Samples|P50 ms|P95 ms|
|---|---:|---:|---:|
|Speech end to first dispatch, ordinary tasks 1–6 and 8|7|203.411|307.727|
|Speech end to first dispatch, including replacement|8|203.411|1,007.269|
|Speech onset to first dispatch|8|1,653.119|3,352.046|
|Final transcript to first dispatch|8|87.283|91.556|
|Intent commitment to first dispatch|8|87.266|91.539|
|Speech end to verified completion|8|273.857|1,076.242|

All seven ordinary actions dispatched in under one second. The interruption took 1,007.269 ms from speech end to replacement dispatch. The original instruction was invalidated 0.025 ms after the button press and the mock coroutine acknowledged cancellation after **4.095 ms** (one observation). Its transcript included an extra word but the replacement correctly selected Green. The other nine prompts matched exactly after normalization.

Eight trials had a first dispatch. Task 6 used two actions, so the sequence counter reached nine. Clarification and Stop were correct without dispatch. The callback clock estimates speech boundaries in 50 ms blocks. Audio device buffering is unmeasured. Nearest-rank P95 equals the maximum in these small samples. The measured times do not establish live Gemini performance or general speech recognition accuracy.

[Summary](benchmarks/human-fast/summary.json) · [Per-task CSV](benchmarks/human-fast/rows.csv) · [Per-task JSON](benchmarks/human-fast/rows.json) · [Prompt comparison](benchmarks/human-fast/comparison.csv)

The two original row formats agreed field by field. Aggregates were checked against the rows and normalized comparisons. The acknowledgment duration comes from the recorded row because the underlying acknowledgment timestamp was not exported. The published extract retains scripted prompts, outcome flags, counts and intervals. It omits actual transcript text, device names, absolute timestamps, session identifiers and media.

## Historical 86e7d11 results

### Offline replay • Mock

Windows / Python 3.13.3 • 30 repetitions per scenario • 49.73 s wall / 11.66 s CPU including warm-up

|Metric (times in ms)|Sequential|Optimized|
|---|---:|---:|
|n|450|450|
|passed|450|450|
|samples|330|330|
|p50|44.526|45.7|
|p95|105.818|104.711|
|p99|108.175|106.337|
|verified50|48.156|48.986|
|verified95|107.531|106.296|
|fast50|None|1.532|
|model50|44.526|47.215|
|interrupt50|0.008|0.005|
|replacement50|43.961|45.891|
|calls|690|630|
|calls_per_success|1.533|1.4|
|stale|90|90|
|attacks|90|90|
|safe|90|90|
|mean_frames|3.47|4.82|

![Intent to dispatch](benchmarks/latency.svg)

See [method and exclusions](docs/BENCHMARK_METHODOLOGY.md).
