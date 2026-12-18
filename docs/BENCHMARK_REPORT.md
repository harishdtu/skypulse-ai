# Audit evidence

|Suite|Evidence|Outcome|
|---|---|---|
|A offline|[900 trials](../benchmarks/audit/report.md)|330 verified current action tasks and 120 correct non-action outcomes per arm|
|B synthetic|[150 tasks](../benchmarks/audit/analysis.md)|75 vs 50 calls. All 75 tasks per arm passed|
|C Gemini|[Protocol](LIVE_VALIDATION.md)|Blocked by credential and spend authorization|
|D human|[Protocol](LIVE_VALIDATION.md)|Awaiting human participation|
|E stress|[300 cases](../benchmarks/audit/stress.csv)|300 correct, including 60 stops. No obsolete actions observed|
|F Notepad|[Safety boundary](SAFETY.md)|One fresh tab, 120 DPI. Click and hello posted. Visible change rectangle (20,20) to (71,42) in the edit crop|

[Comparison](REGRESSION_COMPARISON.md) · [Stages, intervals and plots](../benchmarks/audit/analysis.md) · [Interpretation](PERFORMANCE_ANALYSIS.md)

A counted 690 vs 630 started attempts, 510 vs 450 returned decisions, 90 vs 90 cancellations, 30 vs 30 retries and 300 vs 360 suppressions including duplicate submissions. Calls divided by 330 verified action tasks including overhead were 2.091 and 1.909. Request counts exclude any billing inference. No live token usage or cost evidence exists.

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
