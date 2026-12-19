# Audit evidence

|Suite|Evidence|Outcome|
|---|---|---|
|A offline|[900 trials](../benchmarks/audit/report.md)|330 verified current action tasks and 120 correct non-action outcomes per arm|
|B synthetic|[150 tasks](../benchmarks/audit/analysis.md)|75 vs 50 calls. All 75 tasks per arm passed|
|C Gemini|[Protocol](LIVE_VALIDATION.md)|Blocked by credential and spend authorization|
|D human speech, mock inference|[Sanitized session](../benchmarks/human-fast/summary.json) · [Protocol](LIVE_VALIDATION.md)|10/10 correct outcomes, 9/10 exact normalized transcripts, no calibration bypass|
|E stress|[300 cases](../benchmarks/audit/stress.csv)|300 correct, including 60 stops. No obsolete actions observed|
|F Notepad|[Safety boundary](SAFETY.md)|One fresh tab, 120 DPI. Click and hello posted. Visible change rectangle (20,20) to (71,42) in the edit crop|

[Comparison](REGRESSION_COMPARISON.md) · [Stages, intervals and plots](../benchmarks/audit/analysis.md) · [Interpretation](PERFORMANCE_ANALYSIS.md)

A counted 690 vs 630 started attempts, 510 vs 450 returned decisions, 90 vs 90 cancellations, 30 vs 30 retries and 300 vs 360 suppressions including duplicate submissions. Calls divided by 330 verified action tasks including overhead were 2.091 and 1.909. Request counts exclude any billing inference. No live token usage or cost evidence exists.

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

[Summary](../benchmarks/human-fast/summary.json) · [Per-task CSV](../benchmarks/human-fast/rows.csv) · [Per-task JSON](../benchmarks/human-fast/rows.json) · [Prompt comparison](../benchmarks/human-fast/comparison.csv)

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

![Intent to dispatch](../benchmarks/latency.svg)

See [method and exclusions](BENCHMARK_METHODOLOGY.md).
