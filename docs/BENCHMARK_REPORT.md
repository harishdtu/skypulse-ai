# Offline replay • Mock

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