import asyncio
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from skypulse.audio import Speech, adc_time
from skypulse.bench import until
from skypulse.core import Engine
from skypulse.device import Replay
from skypulse.experiments import block, ci
from skypulse.external import Window, guard, inside
from skypulse.guide import NOVEL, Guide, latency
from skypulse.providers import Gemini, Mock, local, parse


@pytest.mark.parametrize(
    "bad",
    [
        '{"kind":"click","arg":"blue"}',
        '{"kind":"noop","x":0.2}',
        '{"kind":"type","arg":"a","arg":"b"}',
        '{"kind":[]}',
        '{"kind":"click","arg":"blue","x":0,"y":1.0}',
    ],
)
def test_action_shape(bad):
    with pytest.raises(ValueError):
        parse(bad)


@pytest.fixture
def window():
    return Window(11, 21, 31, (100, 200, 900, 600), 120, "fresh")


@pytest.mark.parametrize(
    "delta",
    [
        dict(root=2),
        dict(edit=3),
        dict(pid=4),
        dict(box=(90, 200, 890, 600)),
        dict(box=(100, 200, 900, 620)),
        dict(dpi=144),
        dict(title="private"),
    ],
)
def test_target_change(window, delta):
    with pytest.raises(PermissionError):
        guard(window, replace(window, **delta), 11, False, 0.1)


@pytest.mark.parametrize(
    "focus,escape,age", [(13, False, 0.1), (11, True, 0.1), (11, False, 0.36)]
)
def test_abort(window, focus, escape, age):
    with pytest.raises(PermissionError):
        guard(window, window, focus, escape, age)


def test_dpi(window):
    assert inside(window) == (45, 22) and inside(replace(window, dpi=96)) == (36, 18)


def test_audio_stamp():
    assert adc_time(
        SimpleNamespace(currentTime=2, inputBufferAdcTime=1.9), 10
    ) == pytest.approx(9.9)
    assert adc_time(
        SimpleNamespace(currentTime=0, inputBufferAdcTime=0), 10
    ) == pytest.approx(9.95)


def test_missing_timing():
    assert latency({"speech_start": 1}, "speech_start", "first_dispatch") is None
    assert latency({"start": 1, "end": 1.1}, "start", "end") == 100
    assert ci([2] * 30) == "2.0 to 2.0" and ci([2]) == "n/a"


@pytest.fixture
async def agent():
    e = Engine(Replay(), Mock(0.01), interval=0)
    e.start()
    yield e
    await e.close()


async def send(e, s):
    e.submit(s)
    await asyncio.wait_for(e.done.wait(), 2)


async def test_disconnect(agent, monkeypatch):
    voice = Speech(agent)
    voice.begin(1)

    async def fail():
        raise OSError

    monkeypatch.setattr(voice, "stream", fail)
    await voice.safe()
    assert not agent.enabled and "use text" in voice.state


async def test_reuse(agent):
    for _ in range(3):
        await send(agent, "click blue")
    assert agent.count["calls"] == 2 and agent.count["reuse"] == 1 and agent.seq == 3
    agent.d.lab.flip = True
    await send(agent, "click blue")
    assert (
        agent.count["calls"] >= 3
        and agent.seq == 4
        and agent.d.lab.history[-1] == "blue"
    )


async def test_origin_fence(agent):
    agent.d.identity = lambda: (11, 96)
    agent.submit("click blue")
    await until(lambda: agent.status == "queued action")
    agent.d.identity = lambda: (11, 120)
    await agent.done.wait()
    assert agent.status == "window" and not agent.dispatched


async def test_closed_fence(agent):
    agent.submit("click blue")
    await until(lambda: agent.request)
    await agent.close()
    agent.submit("type bad")
    assert not agent.seq and agent.pending.empty()


async def test_novel_visual(agent):
    assert local(NOVEL) is None
    await send(agent, NOVEL)
    agent.d.lab.flip = True
    await send(agent, NOVEL)
    assert agent.d.lab.history == ["blue", "next"]


async def test_human_guide_synthetic_inputs(agent, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    v = Speech(agent)
    guide = Guide(agent, v, False)
    for i, (s, _) in enumerate(guide.tasks):
        if i == 6:
            guide.arm()
            await until(lambda: agent.request)
        v.begin(1)
        v.transcript(s, True)
        await asyncio.wait_for(agent.done.wait(), 2)
        guide.tick()
    summary = json.loads((guide.out / "summary.json").read_text())
    assert summary["correct"] == 10 and summary["exact_rate"] == 1
    assert summary["end_ms"]["n"] == 8 and summary["cancellation_ms"]["n"] == 1
    assert "hello" not in (guide.out / "rows.json").read_text()


async def test_delay_parity():
    rows = [await block(5, s) for s in (True, False)]
    assert all(r["passed"] and r["delay"] == 5 for group in rows for r in group)
    assert [sum(r["calls"] for r in group) for group in rows] == [3, 2]


async def test_stream_lifecycle(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "offline")
    calls = []
    entered = asyncio.Event()

    class Transport:
        closed = False

        def post(self, *args, **kw):
            calls.append(self)
            self.content = self.chunks()
            return self

        status = 200

        def raise_for_status(self):
            pass

        async def chunks(self):
            entered.set()
            if len(calls) == 1:
                await asyncio.sleep(20)
            yield b'data: {"candidates":[{"content":{"parts":[{"text":"{\\"kind\\":\\"noop\\"}"}]}}]}'

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            pass

        async def close(self):
            self.closed = True

    monkeypatch.setattr("skypulse.providers.aiohttp.ClientSession", Transport)
    p = Gemini(2, 70)
    im = Replay().lab.render()

    def call():
        return p.infer(im, "test", lambda: None, lambda _: None)

    task = asyncio.create_task(call())
    await asyncio.wait_for(entered.wait(), 1)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert (await call()).kind == "noop" and calls[0] is calls[1]
    with pytest.raises(PermissionError):
        await call()
    await p.close()
    assert calls[0].closed and p.cached is None
