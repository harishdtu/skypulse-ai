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

## Live protocol

Run the Windows smoke separately. Then enable microphone and --trace as in README. Only enable live Gemini with an approved per-process budget. Use clean sessions for each mode. Record hardware, microphone, provider, failures and budget. Use the first partial, final, commit, frame, inference, first output, proposal, validated, dispatch and verified timestamps. Repeated step names in times reflect the last step except first_dispatch. Events retain the last 40 transitions in the exported snapshot. The speech fields use block arrival and last active block or PTT release estimate. Latency_ms separates speech onset, speech end and commit relative to first dispatch. Missing fields are unavailable. Redacted trace collection is manual and can miss back-to-back completions. Live repeated-trial automation and a paid paired study remain outstanding.
