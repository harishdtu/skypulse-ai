# Audit update

The following historical observations apply to 86e7d11. The audit added a bounded exact-context click cache and a separate Notepad smoke. [Current results](REGRESSION_COMPARISON.md) show better optimized P50 but worse P95 across runs. [Profiling](PERFORMANCE_ANALYSIS.md) explains the remaining bottlenecks.

## What the measurements changed

The [initial summary](../benchmarks/initial.json) showed optimized dispatch P50 of 45.626 ms against 44.787 ms sequential. The initial fast path took 2.356 ms P50. One focused pass reused the demo font, switched the small-region digest to SHA-256 and skipped a scheduler yield when no throttling was due. Both arms use the same renderer and hashing code.

Fast P50 fell to 1.532 ms. Aggregate optimized P50 remained slower by 1.174 ms. Optimized P95 was 1.107 ms lower, about 1%. A common synthetic model delay dominates, concurrent rendering costs CPU and the safety capture remains necessary. These runs do not isolate each change or establish statistical significance. In particular, there is no demonstrated substantial P95 gain.

The 60 saved calls correspond to text and scroll across 30 rounds. Both arms already deduplicate pending text. The test gives no evidence for savings from a persistent model cache. Exact hashing works well for a fixed synthetic panel but would reject harmless animation on a general desktop.

Next experiments should measure live speech endpoint delay separately from provider first-token latency, vary background load, add a human-labeled command corpus and test a second explicitly authorized window with accessibility verification. General-purpose desktop access, a semantic multi-step planner, automatic target reuse and cloud cost estimates remain outside the verified scope.
