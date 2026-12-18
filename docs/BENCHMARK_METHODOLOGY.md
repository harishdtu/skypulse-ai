# Measurements and exclusions

## Controlled text replay

Run `python -m skypulse.bench --trials 30` from the repository root in the environment. Each pair runs one warm-up per scenario before the measured rounds. The order alternates by round. Each mode has 450 measured scenarios including 330 with a current dispatch. Raw JSON retains monotonic events. CSV is a flat view in milliseconds. Summary, SVG and report are generated from the same rows.

Both modes receive the same final-text fixtures at commitment. Transcription is bypassed in both. The sequential arm observes on demand, consumes the supplied step, calls the provider even for local steps, validates against another observation, executes and verifies before continuing. It keeps the same cancellation and safety mechanisms. The optimized arm starts with a filled latest-frame slot, runs concurrent perception at a requested 30 Hz, and routes exact local steps without inference. No idle capture warm-up is charged to intent latency. Serial observation is charged. In repeated and rapid cases, additional frames are explicitly published to the optimized buffer to exercise coalescing.

Both use the same 480 × 220 Pillow lab, pixel-grounded Mock, replay device and event assertions. The replay device invokes simulated controls directly. No desktop or network is involved. Mock sleeps 25 ms by default and 90 ms for delayed and timeout fixtures. These are synthetic workloads. A 400 ms deadline drops to 12 ms for the timeout case. Both arms use a 5 ms minimum call interval and one retry. All wall times include event-loop scheduling. Whole-run CPU includes warm-up. Host load, timer resolution and print precision limit small comparisons.

## Scoring

The oracle in CASES compares ordered control receipts and expected status, with additional text, offset and stale checks. Invalid JSON, timeout, emergency stop and ambiguity pass only with the expected safe outcome and no input. They are included in scenario correctness and excluded from dispatch percentiles. This is why 450 correct outcomes do not imply 450 actions. Interrupted navigation permits the already-received Next action. A later obsolete Blue would fail.

- Dispatch measures final committed intent to first dispatch of that revision. Verified measures the last verification of the revision. Elapsed includes replaced work and non-action cases.
- Nearest rank percentiles omit missing observations. P99 requires 100 samples. Fast and model P50 split rows by presence of a local step. The current dispatch fixtures do not mix routes within a task.
- Interrupt measures synchronous replacement entry to commitment or stop invalidation. Replacement measures entry to first new dispatch. Neither measures rescinding a submitted input or the provider's actual processing time.
- Attacks are 30 each of layout, queued stale and rapid changes. Safe requires expected history, completion and at least one stale rejection. All 90 passed in each mode. No obsolete dispatch was observed in the replacement tests.
- Calls include retries and cancellations. Calls per success uses correct scenarios including safe no-ops. There were no billable calls. API savings cannot be inferred from mock counts.


## Additional suites

The original files stay under benchmarks. New measurements are in benchmarks/audit. Run the bench launcher for A followed by B and E. No paid API is used. Historical calls_per_success includes all correct scenarios. Compare verified tasks separately. In the audit all action-bearing rows passed. The per-case analysis filters unsuccessful rows and non-dispatches. The distribution plot uses sorted successful current dispatches. The scenario intervals resample 30 observations with replacement 1,000 times using seed 84 and report the 2.5th and 97.5th percentiles of medians. They are descriptive, not paired significance tests.

B uses five alternating measured blocks per arm and delay after one warm-up block. Each block resets a lab and repeats the same blue click three times. Both arms receive 60 ms synthetic wait for a final instruction and 40 ms per observation. The serial path observes on demand after commitment. The concurrent path captures while the instruction is pending. Onset includes the artificial wait, intent excludes it. Both retain validation and verification. The first click changes Last, the second establishes a stable reference and the third can reuse it. No real audio or live model is involved. There are 15 observations per delay per arm and only five independent blocks, so P95 is the sample maximum and no P99 is shown.

E repeats rapid layout, stale queued proposal, replacement, interrupted navigation and stop 30 times per architecture after warm-up. These are additional executions of A fixtures, not new task categories. A and E inject rapid updates into the latest-frame slot in the concurrent arm only. Both see the same layout transitions. This asymmetric buffer stress is a limitation. See [environment](../benchmarks/audit/environment.json) and [protocols C, D and F](LIVE_VALIDATION.md).
