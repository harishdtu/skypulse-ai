# Submission checklist

Harish Vasamsetti · Delhi Technological University

**Verified human speech with mock inference** — The [guided session](BENCHMARK_REPORT.md#human-speech-with-mock-inference) passed all ten outcomes with calibration enabled. Nine normalized transcripts matched exactly. Seven ordinary action trials had a speech-end-to-dispatch median of 203.411 ms and P95 of 307.727 ms. Across all eight action trials P95 was 1,007.269 ms. The mock acknowledged one cancellation in 4.095 ms. [Sanitized results](../benchmarks/human-fast/summary.json) are published.

**Windows visual validation** — [One live Gemini trial](../benchmarks/gemini-visual/summary.json) confirmed Next as the leftmost target with one Windows receipt. Intent to dispatch exceeded one second at 2,827.611 ms. Verified completion took 2,889.678 ms. The browser uses mock inference.

1. Check the [latest Windows run](https://github.com/harishdtu/skypulse-ai/actions). Hosted checks are offline.
2. Follow [interactive validation](LIVE_VALIDATION.md). Retain only reviewed redacted summaries. Leave blocked results marked as such.
3. Record the [two-minute walkthrough](DEMO_SCRIPT.md), review the audio and screen, then verify the sharing link signed out.
4. Submit [the repository](https://github.com/harishdtu/skypulse-ai), recording link and [report](BENCHMARK_REPORT.md) through the channel specified by the recruiter. No official form, deadline or scoring rubric was independently verified.

## Recruiter message

Hi Scogo AI team,

I’m Harish Vasamsetti from Delhi Technological University. I built SkyPulse AI so a user can replace an instruction while the agent is still deciding where to click. Try Interrupt in the [browser sandbox](https://harishdtu.github.io/skypulse-ai/) to see how the agent cancels a pending action. The sandbox uses mock inference.

On Windows, all ten guided human speech tasks passed with local Vosk and mock inference. The seven ordinary actions had a median speech-end-to-dispatch time of 203.411 ms. In one separate live Gemini test, the agent used a screenshot and text instruction to identify and click the leftmost button. Windows verified the action in 2.890 seconds. This single trial cannot establish general accuracy. Integrated voice-to-Gemini latency remains unmeasured.

[Source and setup](https://github.com/harishdtu/skypulse-ai) · [Benchmark report](https://github.com/harishdtu/skypulse-ai/blob/main/docs/BENCHMARK_REPORT.md)

Thank you for reviewing my work.

Harish Vasamsetti
