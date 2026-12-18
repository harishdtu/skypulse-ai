"""Redacted guided trials. Never persist audio, model responses or free-form text."""

import csv
import json
from pathlib import Path
from time import time_ns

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
    def __init__(self, e, voice, live):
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

        self.out.mkdir()

    def arm(self):
        if len(self.rows) == 6 and self.e.done.is_set():
            self.e.cache = None
            self.e.submit("click blue")

    def tick(self):
        e = self.e
        i = len(self.rows)
        if i >= len(self.tasks):
            return f"Finished {sum(r['passed'] for r in self.rows)}/{i} correct. Results in {self.out}"
        s, expected = self.tasks[i]
        if self.live and not self.sent and e.frame:
            self.sent = True
            e.submit(s)
        finished = self.sent if self.live else self.voice.final_id > self.last
        if finished and e.done.is_set():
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
            if s.startswith("scroll"):
                passed &= e.d.lab.offset - self.offset == (
                    1 if s.endswith("down") else -1
                )
            if i == 6:
                passed &= self.voice.active_call and e.count["cancelled"] > 0
            t = e.times if self.live or self.voice.final_text else self.voice.t
            row = dict(
                clock=self.voice.clock_source,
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
                cancellation_ms=latency(t, "speech_start", "invalidated")
                if self.voice.active_call
                else None,
                intent_ms=latency(t, "commit", "first_dispatch"),
                times=t.copy(),
                usage=dict(e.count),
                stages=e.metrics(),
            )
            self.rows.append(row)
            summary = {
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
        prefix = (
            "Arm replacement then speak"
            if i == 6
            else ("Live visual check" if self.live else "Hold and say")
        )
        return f"{i + 1}/{len(self.tasks)}   {prefix}   {s}"
