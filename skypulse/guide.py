"""Guided trials with local command grammar comparisons. Never persist audio."""

import csv
import json
from pathlib import Path
from time import time_ns

from .audio import normalize
from .bench import percentile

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


class Guide:
    def __init__(self, e, voice, live, calibrate=False):
        self.e = e
        self.voice = voice
        self.live = live
        self.tasks = [(NOVEL, [])] if live else TASKS
        self.rows: list[dict] = []
        self.out = Path("live-" + str(time_ns()))
        self.sent = False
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

    def finish(self):
        if self.guided and not self.voice.practice:
            self.tick()
        if self.guided and not self.voice.practice and len(self.rows) < len(self.tasks):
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
            (self.out / "incomplete.json").write_text(json.dumps(pending, indent=2))

    def arm(self):
        if (
            len(self.rows) == 6
            and self.e.done.is_set()
            and not self.voice.busy
            and self.voice.final_id == self.last
            and self.e.enabled
            and not self.armed
        ):
            self.armed = True
            self.e.cache = None
            self.e.submit("click blue")

    def tick(self):
        e = self.e
        i = len(self.rows)
        if i >= len(self.tasks):
            return f"Finished {sum(r['passed'] for r in self.rows)}/{i} correct. Results in {self.out}"
        if self.voice.practice:
            return self.practice_message()
        s, expected = self.tasks[i]
        if self.live and not self.sent and e.frame:
            self.sent = True
            e.submit(s)
        finished = self.sent if self.live else self.voice.final_id > self.last
        if (
            finished
            and e.done.is_set()
            and (self.live or self.voice.final_id == self.voice.uid)
        ):
            self.last = self.voice.final_id
            if s == NOVEL:
                expected = [min(e.d.lab.boxes(), key=lambda n: e.d.lab.boxes()[n][0])]
            status = (
                "complete" if expected else ("stopped" if s == "stop" else "clarify")
            )
            passed = (
                e.status == status
                and e.d.received - self.base == len(expected)
                and (not expected or e.d.lab.history[-len(expected) :] == expected)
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
                cancellation_ms=latency(
                    t, "press" if "press" in t else "speech_start", "invalidated"
                )
                if self.voice.active_call
                else None,
                intent_ms=latency(t, "commit", "first_dispatch"),
                times=t.copy(),
                usage=dict(e.count),
                stages=e.metrics(),
            )
            self.rows.append(row)
            summary = {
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
            (self.out / "summary.json").write_text(json.dumps(summary, indent=2))
            (self.out / "rows.json").write_text(json.dumps(self.rows, indent=2))
            with (self.out / "rows.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, list(row))
                writer.writeheader()
                writer.writerows(self.rows)
            self.base = e.d.received
            self.offset = e.d.lab.offset
            return "Recorded"
        if self.voice.busy:
            return (
                "Listening - release after speaking"
                if self.voice.held
                else "Finishing recognition - wait"
            )
        if i == 6 and self.armed and e.done.is_set():
            return (
                "Missed cancellation. Hold and say replacement to record this failure."
            )
        if i == 6 and self.armed and e.request is not None:
            return "7/10   Hold NOW: " + s
        if not e.done.is_set():
            return "Waiting for action verification - please wait"
        if not e.enabled:
            return "Paused. Click Start to continue."
        prefix = (
            "Arm replacement then speak"
            if i == 6
            else ("Live visual check" if self.live else "Hold and say")
        )
        return f"{i + 1}/{len(self.tasks)}   {prefix}   {s}"
