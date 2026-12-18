import asyncio
import tracemalloc

import pytest

from skypulse.audio import Speech
from skypulse.bench import CASES, trial, until
from skypulse.core import Engine
from skypulse.device import Replay
from skypulse.providers import Action, Mock


@pytest.mark.parametrize("scenario", CASES)
async def test_scenarios(scenario):
    for serial in (True, False):
        r = await trial(scenario, serial)
        assert r["passed"], r


@pytest.fixture
async def agent():
    e = Engine(Replay(), Mock(0.01), interval=0.001)
    e.start()
    yield e
    await e.close()


async def finish(e, command):
    e.submit(command)
    await asyncio.wait_for(e.done.wait(), 1)


async def test_backpressure(agent):
    for i in range(5000):
        agent.submit("type " + str(i))
    assert agent.pending.qsize() == 1
    await agent.done.wait()
    assert agent.d.lab.value == "4999" and len(agent.events) <= 512


async def test_dedupe(agent):
    agent.submit("click green")
    agent.submit(" Click  GREEN ")
    await agent.done.wait()
    assert agent.intent == 1 and agent.count["duplicates"] == 1


async def test_speech(agent):
    v = Speech(agent)
    v.begin(1)
    v.transcript("click blue", False)
    assert not agent.d.lab.history and agent.partial
    v.transcript("click green", True)
    await agent.done.wait()
    assert agent.d.lab.history == ["green"] and "partial" in agent.times


async def test_late_final(agent):
    v = Speech(agent)
    v.begin(1)
    agent.submit("type yes")
    v.transcript("click blue", True)
    await agent.done.wait()
    assert agent.d.lab.value == "yes" and agent.seq == 1


async def test_barge_in(agent):
    agent.submit("click blue")
    await until(lambda: agent.request)
    Speech(agent).begin(1)
    await asyncio.sleep(0.02)
    assert not agent.dispatched and agent.count["cancelled"] == 1


async def test_during_capture(agent):
    release = asyncio.Event()

    async def block():
        await release.wait()
        return agent.d.lab.render(), (0, 0)

    agent.d.grab = block
    agent.submit("click blue")
    await until(lambda: agent.active)
    agent.submit("type done")
    release.set()
    await agent.done.wait()
    assert agent.seq == 1 and agent.d.lab.value == "done"


async def test_queue_cancel(agent):
    agent.submit("click blue")
    await until(lambda: agent.status == "queued action")
    await finish(agent, "click green")
    assert agent.d.lab.history == ["green"] and agent.count["obsolete_queue"] == 1


async def test_irrevocable(agent):
    original = agent.d.dispatch

    def delayed(a):
        original(a)
        return lambda: False

    agent.d.dispatch = delayed
    agent.submit("click blue then click next")
    await until(lambda: agent.status == "verifying")
    agent.d.dispatch = original
    await finish(agent, "click green")
    assert agent.d.lab.history == ["blue", "green"]


async def test_ignores_cancel(agent):
    class Late:
        async def infer(self, *args):
            try:
                await asyncio.sleep(5)
            except asyncio.CancelledError:
                return Action("click", "blue", 0.18, 0.38)

    agent.provider = Late()
    agent.submit("click blue")
    await until(lambda: agent.request)
    await finish(agent, "type ok")
    assert agent.count["stale"] == 1 and agent.d.lab.history == list("ok")


async def test_busy(agent):
    agent.provider = Mock(0, "busy")
    await finish(agent, "click blue")
    assert agent.count["calls"] == 2 and agent.status == "Busy"


async def test_timeout(agent):
    agent.timeout = 0.001
    agent.provider = Mock(1)
    await finish(agent, "click green")
    assert agent.count["retries"] == 1 and not agent.dispatched


async def test_dry(agent):
    agent.dry = True
    await finish(agent, "type ok")
    assert agent.status == "dry run" and not agent.d.lab.value


async def test_secret(agent):
    await finish(agent, "type my password")
    assert agent.status == "restricted" and not agent.count["calls"]


async def test_stop(agent):
    agent.submit("click blue")
    agent.submit("stop")
    agent.submit("click green")
    await asyncio.sleep(0.03)
    assert not agent.dispatched and not agent.enabled


async def test_shortcuts(agent):
    await finish(agent, "type abc then select all then type z")
    assert agent.d.lab.value == "z"
    await finish(agent, "clear field")
    assert agent.d.lab.value == ""


async def test_wait(agent):
    agent.submit("wait then click blue")
    await until(lambda: agent.status == "queued action")
    await asyncio.sleep(0.02)
    await finish(agent, "noop")
    assert agent.seq == 0


async def test_shutdown(agent):
    agent.submit("click blue")
    await until(lambda: agent.request)
    await asyncio.wait_for(agent.close(), 1)
    assert all(w.done() for w in agent.workers)


def test_retention():
    e = Engine(Replay(), Mock())
    im = e.d.lab.render()
    tracemalloc.start()
    try:
        for i in range(2500):
            e.submit(f"type {i}")
        baseline = tracemalloc.get_traced_memory()[0]
        for i in range(2500):
            e.submit(f"type {i}")
            if i % 10 == 0:
                e.publish(im.copy(), (0, 0), i)
        assert tracemalloc.get_traced_memory()[0] - baseline < 300000
    finally:
        tracemalloc.stop()
