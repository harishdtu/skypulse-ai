# SkyPulse AI architecture

The native agent observes a Windows lab panel while listening for commands. The central invariant is that only the current instruction may authorize input against the workspace it observed.

## Native data flow

```mermaid
flowchart LR
    Mic[Microphone] --> PCM[Bounded PCM queue] --> Vosk
    Vosk -->|partial| UI[Dashboard]
    Vosk -->|final| Intent[Versioned intent]
    Text[Typed command] --> Intent
    Grab[Windows screen crop] --> Frame[Latest frame]
    Frame --> Scheduler
    Intent --> Scheduler
    Scheduler --> Local[Exact local command]
    Scheduler --> Vision[Pixel mock or Gemini]
    Local --> Gate[Validate revision and fresh pixels]
    Vision --> Gate
    Grab --> Gate
    Gate -->|accepted| Lab[Windows canvas]
    Lab --> Receipt[Receipt and recapture]
    Receipt --> UI
```

## Concurrency model

One asyncio thread owns the UI, revision counter, active task and queue. Tk is pumped about every 9 ms when idle. Blocking Pillow capture and Vosk decoding run through worker threads. A single acquisition lock serializes background and on-demand grabs. Capture can overlap inference. Monotonic acquisition start determines ordering. A late frame cannot replace a newer one.

The native 480 × 220 panel is the entire region of interest. Frame stores its physical origin, image dimensions via Pillow, exact RGB SHA-256, timestamp and ID. Identical images advance recency without triggering work. A fresh but different origin or digest invalidates grounding. The small scope makes exact comparison practical. Coordinates are fractions in [0,1) converted with floor and checked against an inset hit box. JPEG transport preserves aspect ratio.

## State transitions

1. A microphone callback signals an asyncio event and queues 50 ms PCM blocks, capped at 32. An adaptive RMS threshold, optionally gated by push-to-talk, starts a numbered utterance and fences existing work. Vosk partials are display-only. Final output commits if its generation still owns the turn. Speech end uses the last active block. Noise, endpointing and callback buffering affect timing.
2. Accepted text increments the intent ID and revision. Equivalent pending text coalesces. Pause, voice onset and replacement increment the revision and cancel the active coroutine. The queue holds one newest instruction. Only one scheduler consumes it.
3. Each of at most five “then” steps resolves locally or through one model request at a time. Attempts are normally spaced at least 100 ms apart. A timeout, busy response or connection failure allows one retry. Malformed JSON fails closed. A complete proposal binds step, revision, frame and creation time. Only one pending proposal can exist.
4. After a scheduling checkpoint, obtain new pixels. Require current revision, enabled state, proposal age under 750 ms, validation image under 350 ms and original context under 6 s. A changed panel permits one fresh plan. Validation and message enqueue share the same uninterrupted event-loop turn.
5. Native messages are targeted at the canvas handle. A receipt counter and actual handler events verify expected effects within 750 ms, followed by capture. Verification is an application acknowledgment with screen refresh. There is no general visual semantic verifier. Replacement during verification suppresses remaining steps. Input already posted may still arrive.
6. The dashboard reads bounded event, action and capture timing histories. Shutdown fences the intent, cancels workers, awaits them and restores the original Windows procedure. In-flight thread calls can finish after coroutine cancellation.

Continuous capture can eliminate the initial observation wait. Exact commands remove a network round trip. A provider that suppresses cancellation can delay subsequent work until it returns. Version validation still prevents its obsolete dispatch. The optimized scheduler does not preempt the OS or control cloud billing.

## Interruption and stale responses

```mermaid
sequenceDiagram
    participant U as Operator
    participant E as Engine
    participant P as Provider
    participant W as Windows lab
    U->>E: Click Blue
    E->>P: Revision 1 and image
    U->>E: Replace with Green
    E->>E: Advance revision and cancel old task
    opt Old provider still returns
        P-->>E: Blue proposal
        E->>E: Discard obsolete revision
    end
    E->>P: Current revision and fresh context
    P-->>E: Green proposal
    E->>E: Check revision, focus, pixels and hit box
    E->>W: Post validated click
    W-->>E: Receipt and visible state
```

## Routing and safety trade-offs

- **Speech.** Guided push-to-talk retains up to 400 ms of audio before press and a short release tail. An idle overflow clears buffered audio. A gap during an utterance invalidates it. The Indian English Vosk grammar limits vocabulary. Calibration is separate from scoring.
- **Routing.** Exact commands such as scroll and type avoid inference. A verified click may be reused for five seconds only with matching step, digest, origin and window identity. The one-request Gemini visual guide disables reuse, local shortcuts, retries and replanning. It requires stable capture for 250 ms, explicit Begin and a new screenshot after commitment.
- **Windows.** Native client bounds, screen origin, foreground root and child handles, DPI and pixels must agree. Exact matching catches small changes but can block during repaint. The visual guide also checks the intended leftmost target and verifies the resulting pixels after receipt.
- **Authority.** Dry run is the default for the Python module. The launcher explicitly enables controlled input. Screen text is untrusted. Restricted commands are blocked and click targets are allowlisted. Escape fences remaining work. Focus may change after the final check. The separate Notepad smoke uses a fresh document.
- **Deployment.** The [public sandbox](https://harishdtu.github.io/skypulse-ai/) uses Web Speech, a TypeScript parser, timers and AbortController. It operates on virtual controls only. The Windows implementation uses Vosk, actual screen pixels and targeted Windows messages.

## Code and evidence

[Capture and input](skypulse/device.py) · [Speech](skypulse/audio.py) · [Scheduler and validation](skypulse/core.py) · [Providers](skypulse/providers.py) · [Guide](skypulse/guide.py) · [Safety](docs/SAFETY.md) · [Measurements](BENCHMARKS.md)
