"""B synthetic overlap, E adversarial replay and summaries of A."""

import asyncio
import csv
import json
import platform
import random
import statistics
import sys
from pathlib import Path

from .bench import percentile, trial
from .core import Engine, now
from .device import Replay
from .providers import Mock

OUT = Path("benchmarks/audit")
DELAYS = (50, 150, 300, 600, 1000)


class Sensor(Replay):
    async def grab(self):
        await asyncio.sleep(0.04)
        return await super().grab()


async def block(delay, serial):
    d = Sensor()
    e = Engine(d, Mock(delay / 1000), serial, fps=15, interval=0.005)
    e.start()
    rows: list[dict] = []
    try:
        for i in range(3):
            start = now()
            before = e.count.copy()
            await asyncio.sleep(0.06)
            e.submit("click blue")
            await asyncio.wait_for(e.done.wait(), 4)
            dispatch = e.times.get("first_dispatch")
            rows.append(
                dict(
                    mode="sequential" if serial else "optimized",
                    delay=delay,
                    step=i + 1,
                    passed=e.status == "complete"
                    and d.lab.history == ["blue"] * (i + 1),
                    onset_ms=round((dispatch - start) * 1000, 3) if dispatch else None,
                    intent_ms=round((dispatch - e.times["commit"]) * 1000, 3)
                    if dispatch
                    else None,
                    verified_ms=round((now() - start) * 1000, 3),
                    calls=e.count["calls"] - before["calls"],
                    reuse=e.count["reuse"] - before["reuse"],
                    stages=e.metrics(),
                )
            )
    finally:
        await e.close()
    return rows


def save(name, rows):
    (OUT / f"{name}.json").write_text(json.dumps(rows))
    with (OUT / f"{name}.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def ci(values):
    rng = random.Random(84)
    if len(values) < 30:
        return "n/a"
    boots = [statistics.median(rng.choices(values, k=len(values))) for _ in range(1000)]
    return f"{percentile(boots, 0.025)} to {percentile(boots, 0.975)}"


def analyze():
    a = json.loads((OUT / "raw.json").read_text())
    b = json.loads((OUT / "synthetic.json").read_text())
    stress = json.loads((OUT / "stress.json").read_text())
    report = [
        "# Audit results",
        "",
        "## A and E by case",
        "",
        "|Suite|Mode|Scenario|Correct / total|Verified actions (tasks)|Dispatch P50 ms|Calls|",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="300"><rect width="720" height="300" fill="#102138"/><g fill="white" font-family="sans-serif"><text x="20" y="25">A • sorted intent to dispatch, 0–150 ms</text>'
    ]
    for suite, data in [("A", a), ("E", stress)]:
        for mode in ("sequential", "optimized"):
            subset = [r for r in data if r["mode"] == mode]
            for name in sorted({r["scenario"] for r in subset}):
                group = [r for r in subset if r["scenario"] == name]
                values = [
                    r["dispatch"]
                    for r in group
                    if r["passed"]
                    and r["verified"] is not None
                    and r["dispatch"] is not None
                ]
                report.append(
                    f"|{suite}|{mode}|{name}|{sum(r['passed'] for r in group)}/{len(group)}|{len(values)}|{percentile(values, 0.5)}|{sum(r['calls'] for r in group)}|"
                )
            if suite == "A":
                values = sorted(
                    r["dispatch"]
                    for r in subset
                    if r["passed"] and r["dispatch"] is not None
                )
                color = "#72aeff" if mode == "sequential" else "#4ee4ac"
                pts = " ".join(
                    f"{25 + 650 * i / len(values):.1f},{260 - 1.45 * v:.1f}"
                    for i, v in enumerate(values)
                )
                svg.append(
                    f'<polyline points="{pts}" stroke="{color}" fill="none" stroke-width="2"/><text x="{25 if mode == "sequential" else 240}" y="285" fill="{color}">{mode} • {len(values)} samples</text>'
                )
    (OUT / "distribution.svg").write_text("".join(svg) + "</g></svg>", encoding="utf8")
    report += [
        "",
        "![Sorted samples](distribution.svg)",
        "",
        "## A median stages in milliseconds",
        "",
    ]
    for mode in ("sequential", "optimized"):
        group = [
            r
            for r in a
            if r["mode"] == mode and r["passed"] and r["dispatch"] is not None
        ]
        report.append(f"### {mode}" + "\n")
        for k in sorted({k for r in group for k in r["stages"]}):
            vals = [r["stages"][k] for r in group if k in r["stages"]]
            report.append(f"- {k} {percentile(vals, 0.5)} ({len(vals)} samples)")
        report.append("")
        for case in ("click", "text", "scroll", "navigation"):
            report.append(
                f"- {case} median 95% bootstrap interval {ci([r['dispatch'] for r in group if r['scenario'] == case])} ms"
            )
    report += [
        "",
        "## B synthetic overlap and repeated clicks",
        "",
        "|Delay ms|Mode|Correct / total|Calls|Onset P50 / P95 ms|Intent P50 / P95 ms|",
        "|---|---|---:|---:|---|---|",
    ]
    for delay in DELAYS:
        for mode in ("sequential", "optimized"):
            group = [r for r in b if r["mode"] == mode and r["delay"] == delay]

            def pair(key, group=group):
                vals = [r[key] for r in group if r["passed"]]
                return f"{percentile(vals, 0.5)} / {percentile(vals, 0.95)}"

            report.append(
                f"|{delay}|{mode}|{sum(r['passed'] for r in group)}/{len(group)}|{sum(r['calls'] for r in group)}|{pair('onset_ms')}|{pair('intent_ms')}|"
            )
    (OUT / "analysis.md").write_text("\n".join(report) + "\n", encoding="utf8")
    print("\n".join(report[-10:]))
    print("Stress", sum(r["passed"] for r in stress), len(stress))


async def main(n):
    OUT.mkdir(exist_ok=True, parents=True)
    rows: list[dict] = []
    stress = []
    for i in range(-1, n):
        for serial in (bool(i % 2), not bool(i % 2)):
            for delay in DELAYS:
                values = await block(delay, serial)
                if i >= 0:
                    rows.extend(dict(block=i, **v) for v in values)
    save("synthetic", rows)
    for i in range(-1, 30):
        for name in ("rapid", "stale", "replace", "interrupt_steps", "stop"):
            for serial in (bool(i % 2), not bool(i % 2)):
                r = await trial(name, serial)
                if i >= 0:
                    stress.append(dict(block=i, **r))
    save("stress", stress)
    (OUT / "environment.json").write_text(
        json.dumps(
            dict(
                system=platform.system(),
                release=platform.release(),
                python=platform.python_version(),
                arch=platform.machine(),
                blocks=n,
                delays=DELAYS,
                warmup=1,
                provider="mock",
                sensor_ms=40,
                transcription_ms=60,
            ),
            indent=2,
        )
    )
    analyze()


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 5))
