"""Offline fixtures only. No network, live evidence or private credentials."""

import asyncio
import ctypes
import json
from time import monotonic
from types import SimpleNamespace

import pytest
from PIL import Image

from skypulse.audio import Speech
from skypulse.core import Engine
from skypulse.device import Desktop, Replay
from skypulse.guide import NOVEL, Guide
from skypulse.providers import Action, Gemini


class Transport:
    status = 200
    delay = 0
    change = None
    reply = '{"kind":"click","arg":"blue","x":0.17,"y":0.4}'

    def post(self, url, **kwargs):
        assert kwargs["json"]["contents"][0]["parts"][0]["text"].endswith(NOVEL)
        self.content = self.stream()
        return self

    async def stream(self):
        await asyncio.sleep(self.delay)
        if self.change:
            self.change()
        yield (
            b"data: "
            + json.dumps(
                {"candidates": [{"content": {"parts": [{"text": self.reply}]}}]}
            ).encode()
        )

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def close(self):
        pass


@pytest.fixture
async def visual(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "offline")
    transport = Transport()
    monkeypatch.setattr("skypulse.providers.aiohttp.ClientSession", lambda: transport)
    e = Engine(Replay(), Gemini(1, 80))
    e.d.canvas = True
    g = Guide(e, Speech(e), True)
    yield g, transport
    await e.close()


def ready(g, monkeypatch):
    e = g.e
    start = monotonic() - 0.3
    monkeypatch.setattr("skypulse.guide.monotonic", lambda: start)
    e.publish(e.d.lab.render(), (0, 0), start)
    g.tick()
    assert not g.ready
    monkeypatch.setattr("skypulse.guide.monotonic", monotonic)
    e.publish(e.d.lab.render(), (0, 0), monotonic())
    assert "Ready" in g.tick() and not g.sent


async def test_repaint_and_focus(visual, monkeypatch):
    g, _ = visual
    e = g.e
    e.publish(Image.new("RGB", (480, 220)), (0, 0), monotonic() - 0.5)
    g.begin_visual()
    assert not g.sent and not g.rows
    ready(g, monkeypatch)
    monkeypatch.setattr(e, "identity", lambda: (9,))
    g.begin_visual()
    assert not g.sent and not g.ready and not e.provider.requests


async def finish(g):
    e = g.e
    e.start()
    g.begin_visual()
    g.begin_visual()
    await asyncio.wait_for(e.done.wait(), 2)
    assert "Finished" in g.tick()
    row = json.loads((g.out / "summary.json").read_text())["visual"]
    assert row == json.loads((g.out / "rows.json").read_text())[0]
    assert row["requests"] == 1 and e.provider.left == 0
    return row


async def test_identical_requires_new_frame_and_post(visual, monkeypatch):
    g, _ = visual
    ready(g, monkeypatch)
    e = g.e
    e.cache = ((NOVEL, e.frame.digest, (0, 0), ()), Action("noop"), monotonic())
    r = await finish(g)
    assert r["passed"] and r["actual_target"] == r["expected_target"] == "blue"
    assert r["times"]["frame"] >= r["times"]["commit"]
    assert (
        r["verified_ms"] >= r["intent_ms"] >= r["inference_ms"] >= r["first_output_ms"]
    )
    assert r["http_status"] == 200 and not e.count["reuse"]


@pytest.mark.parametrize("status", [400, 401, 403, 404, 429, 503])
async def test_http_failure(visual, monkeypatch, status):
    g, t = visual
    t.status = status
    ready(g, monkeypatch)
    r = await finish(g)
    assert str(status) in r["failure"] and r["http_responses"] == 1
    assert not r["passed"] and r["intent_ms"] is None and r["parsed_responses"] == 0


@pytest.mark.parametrize("fault", ["layout", "wrong", "bounds", "timeout", "malformed"])
async def test_no_dispatch(visual, monkeypatch, fault):
    g, t = visual
    if fault == "layout":
        t.change = lambda: setattr(g.e.d.lab, "flip", True)
    elif fault == "wrong":
        t.reply = '{"kind":"click","arg":"green","x":0.5,"y":0.4}'
    elif fault == "bounds":
        t.reply = t.reply.replace("0.17", "1.1")
    elif fault == "timeout":
        t.delay = 2
        g.e.timeout = 0.1
    else:
        t.reply = "{"
    ready(g, monkeypatch)
    r = await finish(g)
    assert not r["passed"] and r["failure"] and not g.e.d.received
    if fault == "timeout":
        assert "timed out" in r["failure"]


def test_native_client_mapping():
    d = object.__new__(Desktop)
    d.h = ctypes.c_void_p(123)
    d.canvas = SimpleNamespace(
        winfo_viewable=lambda: True,
        winfo_id=lambda: 123,
        winfo_width=lambda: 480,
        winfo_height=lambda: 220,
    )

    def origin(h, p):
        p._obj.x, p._obj.y = -820, 150
        return True

    def bounds(h, p):
        p._obj.right, p._obj.bottom = 480, 220
        return True

    d.user = SimpleNamespace(
        GetAncestor=lambda *_: 456,
        GetForegroundWindow=lambda: 456,
        IsWindow=lambda _: True,
        GetDpiForWindow=lambda _: 144,
        ClientToScreen=origin,
        GetClientRect=bounds,
    )
    assert d.identity() == (456, 123, 144, 480, 220, (-820, 150))
    d.canvas.winfo_width = lambda: 720
    with pytest.raises(PermissionError):
        d.identity()


async def test_capture_errors_split_at_commit_and_completion(visual, monkeypatch):
    g, _ = visual
    e = g.e

    async def failed_capture():
        raise PermissionError

    async def one_cycle(_):
        raise asyncio.CancelledError

    monkeypatch.setattr(e, "observe", failed_capture)
    monkeypatch.setattr(asyncio, "sleep", one_cycle)
    with pytest.raises(asyncio.CancelledError):
        await e.capture()
    ready(g, monkeypatch)
    g.begin_visual()
    with pytest.raises(asyncio.CancelledError):
        await e.capture()
    e.pause()
    with pytest.raises(asyncio.CancelledError):
        await e.capture()
    g.tick()
    row = g.rows[0]
    assert row["capture_errors_before_commit"] == 1
    assert row["capture_errors_during_trial"] == 1
    assert row["usage"]["capture_errors"] == 3
