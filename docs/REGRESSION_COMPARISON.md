# Regression against 86e7d11

|Text replay metric|Original serial|Original optimized|Audit serial|Audit optimized|
|---|---:|---:|---:|---:|
|Correct scenario outcomes|450|450|450|450|
|Successful current action tasks|330|330|330|330|
|Dispatch P50 ms|44.526|45.700|43.945|43.467|
|Dispatch P95 ms|105.818|104.711|107.268|105.250|
|Dispatch P99 ms|108.175|106.337|108.758|106.883|
|Verified P50 ms|48.156|48.986|49.676|49.490|
|Local P50 ms|—|1.532|—|0.365|
|Calls|690|630|690|630|
|Stale challenges handled|90|90|90|90|

The updated optimized P50 improved 2.233 ms across runs. Its P95 worsened 0.539 ms and verification P50 worsened 0.504 ms. In the paired audit, optimized P95 was 1.88% below sequential. Both arms received common renderer and instrumentation changes. Cross-run deltas include host variability.

[Original measurements](../benchmarks/summary.json) · [Audit measurements](../benchmarks/audit/summary.json) · [Current distributions](../benchmarks/audit/analysis.md)
