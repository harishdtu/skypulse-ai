"""Guided trials with local command grammar comparisons. Never persist audio."""

import asyncio
import csv
import json
from pathlib import Path
from time import monotonic, time_ns

from .audio import normalize
from .bench import percentile
from .core import fingerprint
from .providers import Gemini, Mock

NOVEL = "click the leftmost button"
TASKS = [
    ("click the green button", ["green"]),
    ("click the blue button", ["blue"]),
    ("scroll down", ["scroll"]),
    ("scroll up", ["scroll"]),
    ("type hello", list("hello")),
    ("click next and type hello", ["next", *"hello"]),
    ("actually click green instead", ["green"]),
    (NOVEL, []),
    ("click the button", []),
    ("stop", []),
]


def latency(t, start, end):
    if start in t and end in t:
        return round(1000 * (t[end] - t[start]), 3)
    return None


class VoiceMock(Mock):
    """Only the armed request uses the interruption delay."""

    def __init__(self, delay):
        super().__init__(delay)
        self.arm_version: int | None = None
        self.engine = None
        self.started: float | None = None
        self.cancelled_at: float | None = None
        self.arm_request: int | None = None

    def arm(self, engine):
        self.engine = engine
        self.arm_version = engine.version

    async def infer(self, image, text, first, usage):
        if self.engine is None or self.engine.version != self.arm_version:
            return await super().infer(image, text, first, usage)
        self.arm_request = self.engine.request
        self.started = monotonic()
        try:
            return await Mock(2.0).infer(image, text, first, usage)
        except asyncio.CancelledError:
            self.cancelled_at = monotonic()
            raise
        finally:
            self.engine = None


def stats(values):
    return dict(
        n=len(values), p50=percentile(values, 0.5), p95=percentile(values, 0.95)
    )


class Guide:
    def __init__(self, e, voice, live, calibrate=False):
        self.e = e
        self.voice = voice
        self.live = live
        self.tasks = [(NOVEL, [])] if live else TASKS
        self.rows: list[dict] = []
        self.out = Path("live-" + str(time_ns()))
        self.sent = False
        self.stable = None
        self.ready = False
        self.visual_version = 0
        self.preflight_errors = 0
        self.last = 0
        self.base = e.d.received
        self.offset = e.d.lab.offset

        self.guided = calibrate and not live
        if not self.guided:
            self.out.mkdir()
        self.comparison: list[dict] = []
        if self.guided:
            voice.practice = True
            voice.grammar = [s.replace("leftmost", "left most") for s, _ in TASKS] + [
                "[unk]",
                "click next then type hello",
                "click blue",
                "click green",
                "click next",
                "pause",
                "click the red button",
            ]
        self.armed = False
        self.close_warning = False
        self.config: dict[str, object] = {"provider": "Gemini" if live else "mock"}
        if live:
            if not isinstance(e.provider, Gemini) or e.provider.left != 1 or e.dry:
                raise ValueError(
                    "Visual guide requires one Gemini request and OS input"
                )
            self.config.update(model=e.provider.model, budget=1)
        if not live:
            delay = e.provider.delay
            self.config.update(
                profile={0.05: "human-fast", 2.0: "human"}.get(delay, "custom"),
                ordinary_model_ms=delay * 1000,
                armed_model_ms=2000
                if isinstance(e.provider, VoiceMock)
                else delay * 1000,
            )

        self.calibrations: list[dict] = []

    def can_start(self, *, bypass=False):
        v = self.voice
        if not (
            self.guided
            and v.practice
            and self.e.enabled
            and not v.busy
            and v.state == "hold to talk"
            and not v.problem
        ):
            return False
        if not bypass:
            return v.practice_ok
        return bool(
            not v.practice_ok
            and v.final_id
            and v.final_id == v.uid
            and v.final_version == self.e.version
            and v.final_text
            and "[unk]" not in v.final_text
            and v.t.get("peak", 0) >= 20
        )

    def practice_message(self):
        v = self.voice
        expected = TASKS[0][0]
        if v.busy:
            reason = "Release after speaking" if v.held else "Processing..."
        elif v.state != "hold to talk":
            reason = "Waiting for microphone"
        elif v.practice_ok:
            reason = "Matched. Begin or resume trials."
        elif v.problem:
            reason = v.problem + " - check input and retry"
        elif "final" not in v.t:
            reason = "Hold and wait for SPEAK NOW"
        elif not v.final_text or "[unk]" in v.final_text:
            reason = "No clear transcription. Try again."
        elif v.final_text == "the green button":
            reason = "Missing first word: click. Wait for SPEAK NOW."
        else:
            reason = (
                "Phrase differs. Retry or continue without calibration if available."
            )
        return (
            f"Practice only   Expected: {expected}   Heard: {v.raw_final[:38] or '(none)'}"
            + chr(10)
            + reason
        )

    def start_trials(self, *, bypass=False):
        if not self.can_start(bypass=bypass):
            return
        self.out.mkdir(exist_ok=True)
        self.calibrations.append(
            dict(
                before_task=len(self.rows) + 1,
                bypassed=bypass,
                matched=self.voice.practice_ok,
            )
        )
        (self.out / "calibration.json").write_text(
            json.dumps(self.calibrations, indent=2)
        )
        self.voice.raw_final = ""
        self.last = self.voice.final_id
        self.voice.practice = False
        self.checkpoint()
        self.voice.final_text = ""
        self.base = self.e.d.received
        self.offset = self.e.d.lab.offset

    def can_press(self):
        if self.voice.busy or not self.e.enabled or len(self.rows) >= len(self.tasks):
            return False
        if self.voice.practice:
            return True
        if self.voice.final_id != self.last:
            return False
        if len(self.rows) == 6:
            return self.armed and (self.e.request is not None or self.e.done.is_set())
        return self.e.done.is_set()

    def request_close(self):
        if self.live and self.sent and self.e.done.is_set():
            self.tick()
        if self.guided and self.calibrations:
            if not self.voice.practice:
                self.tick()
            if len(self.rows) < len(self.tasks) and not self.close_warning:
                self.close_warning = True
                return False
        return True

    def finish(self):
        if self.live and self.sent and not self.rows:
            if not self.e.done.is_set():
                self.e.pause()
            self.tick()
        if self.guided and not self.voice.practice:
            self.tick()
        self.checkpoint()

    def checkpoint(self):
        if not self.guided or not self.calibrations:
            return
        path = self.out / "incomplete.json"
        if len(self.rows) == len(self.tasks):
            path.unlink(missing_ok=True)
        else:
            pending = [
                {
                    "task": j + 1,
                    "status": "interrupted"
                    if j == len(self.rows)
                    and (self.voice.busy or self.voice.final_id > self.last)
                    else "not_attempted",
                }
                for j in range(len(self.rows), len(self.tasks))
            ]
            path.write_text(json.dumps(pending, indent=2))

    def arm(self):
        if (
            len(self.rows) == 6
            and self.e.done.is_set()
            and not self.voice.busy
            and self.voice.final_id == self.last
            and self.e.enabled
            and not self.armed
        ):
            self.close_warning = False
            self.armed = True
            self.e.cache = None
            self.e.submit("click blue")
            if isinstance(self.e.provider, VoiceMock):
                self.e.provider.arm(self.e)

    def visual_readiness(self):
        e = self.e
        f = e.frame
        self.ready = False
        if self.sent or not e.enabled or not f or not 0 <= monotonic() - f.at <= 0.25:
            self.stable = None
            return (
                "Click Start if paused. Keep SkyPulse foreground and fully on screen."
            )
        try:
            same = e.identity() == f.identity
        except (PermissionError, OSError):
            same = False
        if not same or f.digest != fingerprint(e.d.lab.render()):
            self.stable = None
            return (
                "Waiting for repaint. Uncover the entire workspace and keep it still."
            )
        key = (
            f.digest,
            f.origin,
            f.identity,
            e.count["capture_errors"],
            e.count["frames"] - e.count["identical"],
        )
        if self.stable is None or self.stable[0] != key:
            self.stable = (key, f.at)
        if f.at - self.stable[1] < 0.25:
            return "Checking stable foreground capture..."
        self.ready = True
        return "Ready - Begin visual test sends one workspace image to Gemini."

    def begin_visual(self):
        if not self.live or self.sent:
            return
        self.visual_readiness()
        if not self.ready:
            return
        e = self.e
        self.base = e.d.received
        self.preflight_errors = e.count["capture_errors"]
        e.visual_frame = e.frame
        boxes = e.d.lab.boxes()
        e.visual_target = min(boxes, key=lambda n: boxes[n][0])
        self.sent = True
        self.ready = False
        e.submit(NOVEL)
        self.visual_version = e.version

    def tick(self):
        e = self.e
        i = len(self.rows)
        if i >= len(self.tasks):
            if self.live and self.rows[0]["failure"]:
                return f"Finished 0/1. {self.rows[0]['failure']}  {self.out}"
            return f"Finished {sum(r['passed'] for r in self.rows)}/{i} correct. Results in {self.out}"
        if self.voice.practice:
            return self.practice_message()
        s, expected = self.tasks[i]
        if self.live and not self.sent:
            return self.visual_readiness()
        finished = self.sent if self.live else self.voice.final_id > self.last
        if (
            finished
            and e.done.is_set()
            and (self.live or self.voice.final_id == self.voice.uid)
        ):
            if self.live:
                expected = [e.visual_target]
            elif s == NOVEL:
                expected = [min(e.d.lab.boxes(), key=lambda n: e.d.lab.boxes()[n][0])]
            status = (
                "complete" if expected else ("stopped" if s == "stop" else "clarify")
            )
            passed = (
                e.status == status
                and e.d.received - self.base == len(expected)
                and (not expected or e.d.lab.history[-len(expected) :] == expected)
            )
            if self.live:
                api = e.provider
                passed &= (
                    api.requests == api.responses == e.count["responses"] == 1
                    and api.http_status == 200
                    and self.visual_version == e.version
                    and "verified" in e.times
                    and "dispatch" in e.times
                    and e.proposed_target == expected[0]
                )
            if not self.live:
                passed &= (
                    self.voice.final_version == e.version
                    and self.voice.receipts == self.base
                )
                if not expected:
                    passed &= self.voice.final_text == normalize(s)
            if expected:
                passed &= "verified" in e.times and "first_dispatch" in e.times
            if s.startswith("scroll"):
                passed &= e.d.lab.offset - self.offset == (
                    1 if s.endswith("down") else -1
                )
            if i == 6:
                passed &= (
                    self.armed
                    and self.voice.active_call
                    and e.count["cancelled"] > self.voice.active_cancelled
                )
            t = (
                e.times
                if self.live or self.voice.final_version == e.version
                else self.voice.t
            )
            cancel_ms = None
            ack_ms = None
            if (
                i == 6
                and self.voice.active_call
                and e.count["cancelled"] > self.voice.active_cancelled
            ):
                trigger = "press" if "press" in t else "speech_start"
                cancel_ms = latency(t, trigger, "invalidated")
                provider = e.provider
                if isinstance(provider, VoiceMock):
                    if (
                        provider.cancelled_at is not None
                        and provider.arm_request == self.voice.interrupted_request
                    ):
                        ack_ms = round(1000 * (provider.cancelled_at - t[trigger]), 3)
                    else:
                        passed = False
                        cancel_ms = None
            receipts = e.d.received - self.base
            failure = ""
            if not passed:
                if i == 6 and cancel_ms is None:
                    failure = "armed request was not cancelled"
                elif not self.live and self.voice.final_text != s:
                    failure = "transcript mismatch"
                elif e.status != status:
                    failure = f"expected {status}, got {e.status}"
                else:
                    failure = "receipt, revision or verification mismatch"
            if self.live and not passed:
                code = api.http_status
                if code and code != 200:
                    reason = {
                        400: "check request schema",
                        401: "check authentication",
                        403: "check project access",
                        404: "check model availability",
                        429: "check quota",
                    }.get(code, "provider error")
                    failure = f"HTTP {code} - {reason}"
                elif e.status in ("PermissionError", "window", "changed", "obscured"):
                    failure = "Keep the workspace visible, foreground and unchanged."
                elif e.status == "TimeoutError":
                    failure = (
                        "Verification timed out"
                        if "posted" in t
                        else "Gemini timed out"
                    )
            if self.guided:
                self.comparison.append(
                    dict(
                        task=i + 1,
                        expected=s,
                        recognized=self.voice.raw_final,
                        normalized=self.voice.final_text,
                        problem=self.voice.problem,
                    )
                )
                with (self.out / "comparison.csv").open(
                    "w", newline="", encoding="utf8"
                ) as file:
                    comparison = csv.DictWriter(file, list(self.comparison[0]))
                    comparison.writeheader()
                    comparison.writerows(self.comparison)
            row = dict(
                config=self.config,
                failure=failure,
                actions=e.d.lab.history[-receipts:] if self.guided and receipts else [],
                cancellation_ack_ms=ack_ms,
                calibration_bypassed=self.calibrations[-1]["bypassed"]
                if self.calibrations
                else None,
                clock=self.voice.clock_source,
                utterance=self.voice.final_id,
                revision=e.version,
                receipts=e.d.received - self.base,
                sequence=e.seq,
                model=getattr(self.voice, "model_name", ""),
                device=self.voice.device,
                task=i + 1,
                source="gemini-text" if self.live else "human-mock",
                status=e.status,
                passed=passed,
                exact=None if self.live else self.voice.final_text == s,
                onset_ms=latency(t, "speech_start", "first_dispatch"),
                end_ms=latency(t, "speech_end", "first_dispatch"),
                final_ms=latency(t, "final", "first_dispatch"),
                verified_ms=latency(
                    t, "speech_end" if not self.live else "commit", "verified"
                ),
                cancellation_ms=cancel_ms,
                intent_ms=latency(t, "commit", "first_dispatch"),
                times=t.copy(),
                usage=dict(e.count),
                stages=e.metrics(),
            )
            if self.live:
                row.update(
                    capture_errors_before_commit=self.preflight_errors,
                    capture_errors_during_trial=e.count["visual_capture_errors"],
                    model=api.model,
                    requests=api.requests,
                    http_responses=api.responses,
                    http_status=api.http_status,
                    parsed_responses=e.count["responses"],
                    expected_target=expected[0],
                    proposed_target=e.proposed_target or None,
                    actual_target=e.d.lab.history[-1]
                    if receipts and e.d.lab.history
                    else None,
                    action_source="Gemini" if "dispatch" in t else None,
                    first_output_ms=latency(t, "inference", "first"),
                    inference_ms=latency(t, "inference", "response"),
                    actions=e.d.lab.history[-receipts:] if receipts else [],
                )
            self.rows.append(row)
            ordinary = [
                r["end_ms"]
                for r in self.rows
                if r["task"] != 7 and r["passed"] and r["end_ms"] is not None
            ]
            summary = {
                "config": self.config,
                "ordinary_end_ms": stats(ordinary),
                "ordinary_under_1s": sum(v < 1000 for v in ordinary),
                "observed_cancel_ack_ms": stats(
                    [
                        r["cancellation_ack_ms"]
                        for r in self.rows
                        if r["cancellation_ack_ms"] is not None
                    ]
                ),
                "calibration_bypassed": any(c["bypassed"] for c in self.calibrations)
                if self.calibrations
                else None,
                "observed_dispatches": sum(
                    r["intent_ms"] is not None for r in self.rows
                ),
                "complete": len(self.rows) == len(self.tasks),
                "correct": sum(r["passed"] for r in self.rows),
                "trials": len(self.rows),
                "exact_rate": None
                if self.live
                else sum(r["exact"] for r in self.rows) / len(self.rows),
            }
            if self.live:
                summary["visual"] = row
            for field in (
                "onset_ms",
                "end_ms",
                "intent_ms",
                "verified_ms",
                "final_ms",
                "cancellation_ms",
            ):
                values = [
                    r[field] for r in self.rows if r["passed"] and r[field] is not None
                ]
                summary[field] = {
                    "n": len(values),
                    "p50": percentile(values, 0.5),
                    "p95": percentile(values, 0.95),
                }
            (self.out / "rows.json").write_text(json.dumps(self.rows, indent=2))
            with (self.out / "rows.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, list(row))
                writer.writeheader()
                writer.writerows(self.rows)
            temporary = self.out / "summary.tmp"
            temporary.write_text(json.dumps(summary, indent=2))
            temporary.replace(self.out / "summary.json")
            self.last = self.voice.final_id
            self.checkpoint()
            self.close_warning = False
            self.base = e.d.received
            self.offset = e.d.lab.offset
            return self.tick()
        if self.close_warning and not self.voice.busy and e.done.is_set() and e.enabled:
            return f"{i + 1}/10  Remaining: {s}. Continue or close again to save an incomplete run."
        if self.voice.busy:
            return f"{i + 1}/{len(self.tasks)}   {s}   " + (
                "Listening - release after speaking"
                if self.voice.held
                else "Finishing recognition - wait"
            )
        if i == 6 and self.armed and e.done.is_set():
            return (
                "Missed cancellation. Hold and say replacement to record this failure."
            )
        if i == 6 and self.armed and e.request is not None:
            if isinstance(e.provider, VoiceMock) and e.provider.started is not None:
                remaining = max(0.0, 2.0 + e.provider.started - monotonic())
                return f"7/10  Press Hold NOW ({remaining:.1f}s left) then say: {s}"
            return "7/10   Hold NOW: " + s
        if not e.done.is_set():
            return "Waiting for action verification - please wait"
        if not e.enabled:
            return f"Paused. Click Start to resume trial {i + 1}/{len(self.tasks)}: {s}. Close twice to exit early."
        prefix = (
            "Arm replacement then speak"
            if i == 6
            else ("Live visual check" if self.live else "Hold and say")
        )
        return f"{i + 1}/{len(self.tasks)}   {prefix}   {s}"
