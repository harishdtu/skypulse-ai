# Control and data flow

One asyncio thread owns the UI, revision counter, active task and queue. Tk is pumped about every 9 ms when idle. Blocking Pillow capture and Vosk decoding run through worker threads. A single ongoing capture worker plus on-demand validation grabs can overlap. Monotonic acquisition start determines ordering. A late frame cannot replace a newer one.

The native 480 × 220 panel is the entire region of interest. Frame stores its physical origin, image dimensions via Pillow, exact RGB SHA-256, timestamp and ID. Identical images advance recency without triggering work. A fresh but different origin or digest invalidates grounding. The small scope makes exact comparison practical. Coordinates are fractions in [0,1) converted with floor and checked against an inset hit box. JPEG transport preserves aspect ratio.

## State transitions

1. A microphone callback signals an asyncio event and queues 50 ms PCM blocks, capped at 32. An adaptive RMS threshold, optionally gated by push-to-talk, starts a numbered utterance and fences existing work. Vosk partials are display-only. Final output commits if its generation still owns the turn. Speech end uses the last active block. Noise, endpointing and callback buffering affect timing.
2. Accepted text increments the intent ID and revision. Equivalent pending text coalesces. Pause, voice onset and replacement increment the revision and cancel the active coroutine. The queue holds one newest instruction. Only one scheduler consumes it.
3. Each of at most five “then” steps resolves locally or through one model request at a time. Attempts are normally spaced at least 100 ms apart. A timeout, busy response or connection failure allows one retry. Malformed JSON fails closed. A complete proposal binds step, revision, frame and creation time. Only one pending proposal can exist.
4. After a scheduling checkpoint, obtain new pixels. Require current revision, enabled state, proposal age under 750 ms, validation image under 350 ms and original context under 6 s. A changed panel permits one fresh plan. Validation and message enqueue share the same uninterrupted event-loop turn.
5. Native messages are targeted at the canvas handle. A receipt counter and actual handler events verify expected effects within 750 ms, followed by capture. Verification is an application acknowledgment with screen refresh. There is no general visual semantic verifier. Replacement during verification suppresses remaining steps. Input already posted may still arrive.
6. The dashboard reads bounded event, action and capture timing histories. Shutdown fences the intent, cancels workers, awaits them and restores the original Windows procedure. In-flight thread calls can finish after coroutine cancellation.

Continuous capture can eliminate the initial observation wait. Exact commands remove a network round trip. A provider that suppresses cancellation can delay subsequent work until it returns. Version validation still prevents its obsolete dispatch. The optimized scheduler does not preempt the OS or control cloud billing.

## Audit changes

A single acquisition lock coordinates background and verification grabs. A frame binds root and child handles, DPI, dimensions and physical origin. Foreground loss fails closed. At the last synchronous fence, the worker checks closure, version, freshness, geometry and permission before enqueue. A native focus transition after validation is still possible. Messages address the specific lab handle. Incoming instructions can invalidate work at the next event loop checkpoint.

The model adapter keeps one HTTP session until shutdown. Bounded single-click reuse and profiling are described in [performance analysis](PERFORMANCE_ANALYSIS.md). External Notepad mode runs independently of inference. Guide records human or live tasks separately. Tests of its state machine use synthetic transcripts only.
