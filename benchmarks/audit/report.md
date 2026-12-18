# Offline replay • Mock

Windows / Python 3.13.3 • 30 repetitions per scenario • 45.52 s wall / 9.39 s CPU including warm-up

|Metric (times in ms)|Sequential|Optimized|
|---|---:|---:|
|n|450|450|
|passed|450|450|
|samples|330|330|
|p50|43.945|43.467|
|p95|107.268|105.25|
|p99|108.758|106.883|
|verified50|49.676|49.49|
|verified95|109.216|107.106|
|fast50|None|0.365|
|model50|43.945|47.585|
|interrupt50|0.009|0.005|
|replacement50|45.255|44.952|
|calls|690|630|
|calls_per_success|1.533|1.4|
|stale|90|90|
|attacks|90|90|
|safe|90|90|
|mean_frames|3.47|4.68|

![Intent to dispatch](latency.svg)

See [method and exclusions](../../docs/BENCHMARK_METHODOLOGY.md).