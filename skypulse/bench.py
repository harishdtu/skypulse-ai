"""Controlled, offline text replay. No API key, user input or persistent media."""

import argparse
import asyncio
import csv
import json
import math
import platform
import time
from pathlib import Path
from statistics import mean

from .core import Engine, now
from .device import Replay
from .providers import Mock

CASES = {
    "click": ("click blue", ["blue"]),
    "text": ("type test", list("test")),
    "scroll": ("scroll down", ["scroll"]),
    "navigation": ("click next then click green", ["next", "green"]),
    "layout": ("click blue", ["blue"]),
    "replace": ("click blue", ["green"]),
    "delayed": ("click green", ["green"]),
    "identical": ("click blue", ["blue"]),
    "rapid": ("click next", ["next"]),
    "invalid": ("click green", []),
    "timeout": ("click green", []),
    "stop": ("click blue", []),
    "stale": ("click next", ["next"]),
    "ambiguous": ("click button", []),
    "interrupt_steps": ("click next then click blue", ["next", "green"]),
}
EXPECTED = {
    "invalid": "ValueError",
    "timeout": "TimeoutError",
    "stop": "stopped",
    "ambiguous": "clarify",
}


async def until(predicate):
    async with asyncio.timeout(2):
        while not predicate():
            await asyncio.sleep(0)


async def trial(case, serial):
    d = Replay()
    s, want = CASES[case]
    model = Mock(0.09 if case in ("delayed", "timeout") else 0.025, case)
    e = Engine(
        d,
        model,
        serial,
        fps=30,
        timeout=0.012 if case == "timeout" else 0.4,
        interval=0.005,
    )
    e.start()
    try:
        if not serial:
            await until(lambda: e.frame)
        start = now()
        e.submit(s)
        interrupt = None
        if case in (
            "layout",
            "replace",
            "stop",
            "rapid",
            "identical",
            "interrupt_steps",
            "stale",
        ):
            await until(lambda: e.request and (case != "interrupt_steps" or e.seq == 1))
            if case == "identical":
                for _ in range(10):
                    if not e.done.is_set():
                        e.submit(s)
                    if not serial:
                        assert e.frame is not None
                        e.publish(e.frame.image, (0, 0), now())
                    await asyncio.sleep(0)
            elif case in ("layout", "rapid", "stale"):
                if case == "stale":
                    await until(lambda: e.status == "queued action")
                for _ in range(5 if case == "rapid" else 1):
                    d.lab.flip = not d.lab.flip
                    if case == "rapid" and not serial:
                        e.publish(d.lab.render(), (0, 0), now())
                    await asyncio.sleep(0)
            else:
                interrupt = now()
                if case == "stop":
                    e.pause()
                else:
                    e.submit("click green")
        await asyncio.wait_for(e.done.wait(), 2)
        finish = now()
        events = list(e.events)
        dispatch = next(
            (
                r["t"]
                for r in events
                if r["event"] == "dispatch" and r["v"] == e.version
            ),
            None,
        )
        passed = e.status == EXPECTED.get(case, "complete") and d.lab.history == want
        if case == "scroll":
            passed &= d.lab.offset >= 1
        if case == "text":
            passed &= d.lab.value == "test"
        if case in ("layout", "stale", "rapid"):
            passed &= e.count["stale"] >= 1

        def ms(end, begin):
            return round(1000 * (end - begin), 4) if end and begin else None

        return dict(
            mode="sequential" if serial else "optimized",
            scenario=case,
            provider="mock",
            passed=passed,
            status=e.status,
            dispatch=ms(dispatch, e.times.get("commit")),
            verified=ms(e.times.get("verified"), e.times.get("commit")),
            elapsed=ms(finish, start),
            interrupt=ms(e.times.get("invalidated", e.times.get("commit")), interrupt),
            replacement=ms(dispatch, interrupt),
            calls=e.count["calls"],
            fast=e.count["fast"],
            cancelled=e.count["cancelled"],
            stale=e.count["stale"],
            frames=e.count["frames"],
            history=" ".join(d.lab.history),
            stages=e.metrics(),
            suppressed=e.count["suppressed"],
            responses=e.count["responses"],
            retries=e.count["retries"],
            events=events,
        )
    finally:
        await e.close()


def percentile(values, q):
    ordered = sorted(x for x in values if x is not None)
    return round(ordered[math.ceil(len(ordered) * q) - 1], 3) if ordered else None


def summary(rows):
    def values(k):
        return [r[k] for r in rows if r[k] is not None]

    latency = values("dispatch")
    attacks = [r for r in rows if r["scenario"] in ("layout", "rapid", "stale")]
    return dict(
        n=len(rows),
        passed=sum(values("passed")),
        samples=len(latency),
        p50=percentile(latency, 0.5),
        p95=percentile(latency, 0.95),
        p99=percentile(latency, 0.99) if len(latency) >= 100 else None,
        verified50=percentile(values("verified"), 0.5),
        verified95=percentile(values("verified"), 0.95),
        fast50=percentile([r["dispatch"] for r in rows if r["fast"]], 0.5),
        model50=percentile([r["dispatch"] for r in rows if not r["fast"]], 0.5),
        interrupt50=percentile(values("interrupt"), 0.5),
        replacement50=percentile(values("replacement"), 0.5),
        calls=sum(values("calls")),
        calls_per_success=round(
            sum(values("calls")) / max(1, sum(values("passed"))), 3
        ),
        stale=sum(values("stale")),
        attacks=len(attacks),
        safe=sum(r["passed"] for r in attacks),
        mean_frames=round(mean(values("frames")), 2),
    )


async def main(n):
    out = Path("benchmarks/audit")
    out.mkdir(exist_ok=True, parents=True)
    rows = []
    cpu = time.process_time()
    start = now()
    for i in range(-1, n):
        for name in CASES:
            for serial in (bool(i % 2), not bool(i % 2)):
                row = await trial(name, serial)
                if i >= 0:
                    rows.append(dict(trial=i, **row))
    data = {
        m: summary([r for r in rows if r["mode"] == m])
        for m in ["sequential", "optimized"]
    }
    print(data)
    (out / "summary.json").write_text(json.dumps(data, indent=2))
    (out / "raw.json").write_text(json.dumps(rows, separators=(",", ":")))
    with (out / "raw.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f, [k for k in rows[0] if k != "events"], extrasaction="ignore"
        )
        w.writeheader()
        w.writerows(rows)
    report = [
        "# Offline replay • Mock",
        "",
        f"{platform.system()} / Python {platform.python_version()} • {n} repetitions per scenario • {now() - start:.2f} s wall / {time.process_time() - cpu:.2f} s CPU including warm-up",
        "",
        "|Metric (times in ms)|Sequential|Optimized|",
        "|---|---:|---:|",
    ]
    for k in data["optimized"]:
        report.append(f"|{k}|" + "|".join(str(d[k]) for d in data.values()) + "|")
    report += [
        "",
        "![Intent to dispatch](latency.svg)",
        "",
        "See [method and exclusions](../../docs/BENCHMARK_METHODOLOGY.md).",
    ]
    Path("docs").mkdir(exist_ok=True)
    (out / "report.md").write_text("\n".join(report), encoding="utf8")
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="170"><rect width="600" height="170" fill="#102138"/><g fill="white" font-family="sans-serif"><text x="12" y="21">Mock replay • intent to dispatch (ms)</text>'
    ]
    for i, (mode, d) in enumerate(data.items()):
        for j, k in enumerate(["p50", "p95"]):
            y = 48 + i * 62 + j * 26
            svg.append(
                f'<text x="12" y="{y}">{mode} {k}</text><rect x="160" y="{y - 14}" width="{d[k] * 3}" height="16" fill="{["#729cf7", "#47dec6"][i]}"/><text x="{170 + d[k] * 3}" y="{y}">{d[k]}</text>'
            )
    (out / "latency.svg").write_text("".join(svg) + "</g></svg>", encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--trials", type=int, default=30)
    asyncio.run(main(p.parse_args().trials))
