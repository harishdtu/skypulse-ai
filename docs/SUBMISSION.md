# Submission checklist

Harish Vasamsetti · Delhi Technological University

**Verified human speech with mock inference** — The [guided session](BENCHMARK_REPORT.md#human-speech-with-mock-inference) passed all ten outcomes with calibration enabled. Nine normalized transcripts matched exactly. Seven ordinary action trials had a speech-end-to-dispatch median of 203.411 ms and P95 of 307.727 ms. Across all eight action trials P95 was 1,007.269 ms. The mock acknowledged one cancellation in 4.095 ms. [Sanitized results](../benchmarks/human-fast/summary.json) are published. Live Gemini performance remains unverified.

**Windows visual validation** — The offline guide reached the HTTP transport boundary with network submission blocked. The separate mock smoke test verified Windows input. [One-request instructions](LIVE_VALIDATION.md) cover the remaining live provider check. The browser sandbox uses mock inference.

1. Check the [latest Windows run](https://github.com/harishdtu/skypulse-ai/actions). Hosted checks are offline.
2. Follow [interactive validation](LIVE_VALIDATION.md). Retain only reviewed redacted summaries. Leave blocked results marked as such.
3. Record the [two-minute walkthrough](DEMO_SCRIPT.md), review the audio and screen, then verify the sharing link signed out.
4. Submit [the repository](https://github.com/harishdtu/skypulse-ai), recording link and [report](BENCHMARK_REPORT.md) through the channel specified by the recruiter. No official form, deadline or scoring rubric was independently verified.

Suggested message

Hi Scogo AI team, I’m Harish Vasamsetti from Delhi Technological University. I built SkyPulse AI to test how a computer-use agent can safely change course while inference is pending. The repository includes the Windows demo, 137 automated tests and reproducible comparisons. The optimized agent handled all 90 stale-target challenges in the offline replay. In a separate human voice session with mock inference, all ten guided tasks had the correct outcome. All seven ordinary actions dispatched within one second of estimated speech end. I’d welcome your feedback.

https://github.com/harishdtu/skypulse-ai
