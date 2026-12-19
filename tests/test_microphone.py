import asyncio
from types import SimpleNamespace

import pytest

from skypulse.audio import CaptureBuffer, Speech
from skypulse.core import Engine
from skypulse.device import Replay
from skypulse.guide import Guide
from skypulse.providers import Mock


def packet(buf, overflow=False):
    buf.callback(
        bytes(1600),
        800,
        SimpleNamespace(currentTime=0, inputBufferAdcTime=0),
        SimpleNamespace(input_overflow=overflow),
    )


@pytest.fixture
def voice():
    return Speech(Engine(Replay(), Mock()))


async def test_idle_portaudio_gap(voice):
    buf = CaptureBuffer(voice, asyncio.get_running_loop())
    packet(buf)
    packet(buf, True)
    buf.check()
    assert buf.gaps == 1 and buf.q.qsize() == 1
    assert voice.last_gap == "PortAudio input overflow"


async def test_idle_queue_recovers(voice):
    buf = CaptureBuffer(voice, asyncio.get_running_loop())
    for _ in range(34):
        packet(buf)
    buf.check()
    assert buf.q.qsize() == 2 and voice.last_gap == "microphone queue full"


async def test_active_gap_discards_command(voice):
    buf = CaptureBuffer(voice, asyncio.get_running_loop())
    voice.busy = True
    packet(buf, True)
    with pytest.raises(BufferError, match="PortAudio input overflow during speech"):
        buf.check()
    assert not voice.e.dispatched


async def test_callback_exception_keeps_detail(voice):
    buf = CaptureBuffer(voice, asyncio.get_running_loop())
    buf.callback(b"", 0, None, None)
    with pytest.raises(ValueError, match="Invalid PCM16"):
        buf.check()


async def test_traceback_and_retry_gate(voice, monkeypatch, capsys):
    guide = Guide(voice.e, voice, False, calibrate=True)
    voice.practice_ok = True

    async def fail():
        raise RuntimeError("device failed")

    monkeypatch.setattr(voice, "stream", fail)
    await voice.safe()
    err = capsys.readouterr().err
    assert "Traceback" in err and "RuntimeError: device failed" in err
    guide.start_trials()
    assert voice.practice and not voice.practice_ok
    voice.reset_input()
    assert voice.state == "loading" and not voice.practice_ok and not voice.busy
    voice.press()
    assert not voice.held
    voice.state = "hold to talk"
    voice.press()
    assert voice.held and voice.busy


async def test_retry_preserves_measured_rows(voice, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    guide = Guide(voice.e, voice, False, calibrate=True)
    for i in range(2):
        voice.reset_input()
        voice.practice = True
        voice.state = "hold to talk"
        voice.begin(1)
        voice.transcript("click the green button", True)
        guide.start_trials()
        assert not voice.practice and len(guide.rows) == i
        voice.begin(2)
        voice.transcript("", True)
        guide.tick()
    assert len(guide.rows) == 2
