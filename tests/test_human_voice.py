"""Deterministic decoder and receipt fixtures, never human evidence."""

import asyncio
import csv
import json
from array import array
from collections import deque

import pytest

from skypulse.audio import Speech, Vosk, levels, normalize
from skypulse.bench import until
from skypulse.core import Engine
from skypulse.device import Replay
from skypulse.guide import TASKS, Guide, VoiceMock
from skypulse.providers import Mock


@pytest.fixture
async def practice(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    e = Engine(Replay(), Mock(0.02), interval=0)
    e.start()
    v = Speech(e)
    v.state = "hold to talk"
    g = Guide(e, v, False, calibrate=True)
    yield g
    await e.close()


def utter(g, text):
    assert g.can_press()
    g.voice.begin(1)
    g.voice.transcript(text, True)


def start(g):
    utter(g, "Click the green button.")
    g.tick()
    g.start_trials()
    assert not g.voice.practice


def test_calibration(practice):
    g = practice
    utter(g, "stop")
    g.start_trials()
    assert g.voice.practice and g.e.enabled and not g.out.exists()
    start(g)
    assert not g.rows and g.e.seq == 0
    assert all(s.replace("leftmost", "left most") in g.voice.grammar for s, _ in TASKS)
    assert "[unk]" in g.voice.grammar


def test_pcm():
    rms, peak, clip = levels(array("h", [-32768, 32767, 0, 0]).tobytes())
    assert peak == 32768 and clip == 2 and 23000 < rms < 24000
    assert levels(bytes(1600)) == (0, 0, 0)


def test_normalize():
    assert (
        normalize(" Actually,   click GREEN instead! ")
        == "actually click green instead"
    )
    assert normalize("click the left most button") == TASKS[7][0]
    assert normalize("click the blue button") != TASKS[0][0]


def test_segment_flush():
    decoder = Vosk.__new__(Vosk)
    decoder.parts = []
    seen = []
    segments = iter(
        [("click", True), ("the", False), ("the green", True), ("button", True)]
    )

    def feed(data, finish):
        seen.append((data, finish))
        return next(segments)

    decoder.feed = feed
    assert decoder.push(b"1", False) == ("click", False)
    assert decoder.push(b"2", False) == ("click the", False)
    assert decoder.push(b"3", True) == ("click the green button", True)
    assert seen[-2:] == [(b"3", False), (b"", True)] and not decoder.parts


async def test_quiet_release_and_tail(practice, monkeypatch):
    g = practice
    v = g.voice
    stamp = 10.0
    monkeypatch.setattr("skypulse.audio.monotonic", lambda: stamp)
    h = deque([b"pre"], maxlen=3)
    frames = []

    class Decoder:
        def push(self, data, finish):
            frames.append((data, finish))
            return ("", finish)

    v.press()
    await v.push_block(Decoder(), 10.0, b"start", h)
    stamp = 10.1
    v.release()
    await v.push_block(Decoder(), 10.1, b"release", h)
    assert v.busy and not v.final_id
    await v.push_block(Decoder(), 10.35, b"tail", h)
    assert frames == [(b"prestart", False), (b"release", False), (b"tail", True)]
    assert not v.busy and v.problem == "no signal" and v.final_id == 1
    assert "speech_start" not in v.t


async def test_paused_before_first_block(practice):
    v = practice.voice
    v.press()
    practice.e.pause()
    await v.push_block(None, v.pressed_at, bytes(1600), deque())
    assert not v.busy and not v.recording and v.uid == 0


async def test_order_and_failures(practice):
    g = practice
    start(g)
    for i, (s, _) in enumerate(TASKS):
        if i == 6:
            assert not g.can_press()
            g.arm()
            await until(lambda: g.e.request)
        utter(g, {0: "", 1: "click green", 8: "unknown"}.get(i, s))
        assert not g.can_press()
        await asyncio.wait_for(g.e.done.wait(), 2)
        g.tick()
        g.tick()
    g.finish()
    rows = json.loads((g.out / "rows.json").read_text())
    summary = json.loads((g.out / "summary.json").read_text())
    assert summary["complete"] and summary["trials"] == 10 and summary["correct"] == 7
    assert rows[0]["status"] == "no speech" and rows[0]["intent_ms"] is None
    assert rows[1]["intent_ms"] is not None and not rows[1]["passed"]
    assert (
        not rows[8]["passed"] and rows[9]["passed"] and rows[9]["status"] == "stopped"
    )
    assert summary["observed_dispatches"] == 7 and summary["end_ms"]["n"] == 6
    assert summary["cancellation_ms"]["n"] == 1
    with (g.out / "comparison.csv").open() as f:
        comparison = list(csv.DictReader(f))
    assert len(comparison) == 10 and comparison[1]["recognized"] == "click green"


async def test_late_receipt(practice):
    g = practice
    start(g)
    g.e.d.received += 1
    utter(g, TASKS[0][0])
    await g.e.done.wait()
    g.tick()
    assert not g.rows[0]["passed"]


def test_incomplete(practice):
    g = practice
    start(g)
    utter(g, "[unk]")
    g.finish()
    assert len(g.rows) == 1 and not g.rows[0]["passed"]
    assert len(json.loads((g.out / "incomplete.json").read_text())) == 9


async def test_mic_failure_mid_trial(practice, monkeypatch):
    g = practice
    start(g)
    v = g.voice
    v.begin(1)
    v.recording = v.busy = True

    async def fail():
        raise OSError

    monkeypatch.setattr(v, "stream", fail)
    await v.safe()
    g.tick()
    assert g.rows[0]["status"] == "audio failure" and not g.rows[0]["passed"]


def test_missing_first_word_explicit_bypass(practice):
    g = practice
    utter(g, "the green button")
    g.voice.t["peak"] = 400
    message = g.tick()
    assert (
        "Expected: click the green button" in message
        and "Heard: the green button" in message
    )
    assert "Missing first word" in message
    g.start_trials()
    assert g.voice.practice and not g.out.exists()
    assert g.can_start(bypass=True)
    g.start_trials(bypass=True)
    assert not g.voice.practice and not g.rows and g.e.seq == 0
    assert json.loads((g.out / "calibration.json").read_text()) == [
        dict(before_task=1, bypassed=True, matched=False)
    ]


async def test_bypass_keeps_all_scores_strict(practice):
    g = practice
    utter(g, "the green button")
    g.voice.t["peak"] = 200
    g.start_trials(bypass=True)
    for i, (text, _) in enumerate(TASKS):
        if i == 6:
            g.arm()
            await until(lambda: g.e.request)
        utter(g, text if i else "the green button")
        await asyncio.wait_for(g.e.done.wait(), 2)
        g.tick()
    summary = json.loads((g.out / "summary.json").read_text())
    assert summary["calibration_bypassed"] and summary["trials"] == 10
    assert not g.rows[0]["passed"] and not g.rows[0]["exact"]
    assert summary["exact_rate"] == 0.9 and all(
        r["calibration_bypassed"] for r in g.rows
    )


@pytest.mark.parametrize(
    "text,peak,state",
    [
        ("", 500, "hold to talk"),
        ("[unk]", 500, "hold to talk"),
        ("green", 0, "hold to talk"),
        ("green", 500, "disconnected"),
    ],
)
def test_bypass_requires_signal_and_transcript(practice, text, peak, state):
    utter(practice, text)
    practice.voice.t["peak"] = peak
    practice.voice.state = state
    practice.start_trials(bypass=True)
    assert practice.voice.practice and not practice.out.exists()


def test_matched_calibration_metadata(practice):
    start(practice)
    assert not json.loads((practice.out / "calibration.json").read_text())[0][
        "bypassed"
    ]


async def test_guided_preroll_and_cue(practice, monkeypatch):
    from skypulse.audio import GUIDED_PREROLL_BLOCKS

    v = practice.voice
    h = deque(maxlen=GUIDED_PREROLL_BLOCKS)
    chunks = []

    class Decoder:
        def push(self, data, finish):
            chunks.append(data)
            return "", False

    decoder = Decoder()
    for i in range(10):
        await v.push_block(decoder, i * 0.05, bytes([i]), h)
    monkeypatch.setattr("skypulse.audio.monotonic", lambda: 0.5)
    assert "MIC READY" in v.mic_cue(True)
    v.press()
    assert "wait" in v.mic_cue(False)
    await v.push_block(decoder, 0.5, b"x", h)
    assert v.mic_cue(False) == "SPEAK NOW"
    assert chunks == [bytes(range(2, 10)) + b"x"] and v.t["preroll_ms"] == 400 and not h


async def complete_first_six(g):
    start(g)
    for phrase, _ in TASKS[:6]:
        utter(g, phrase)
        await asyncio.wait_for(g.e.done.wait(), 2)
        g.tick()
    assert len(g.rows) == 6


async def test_interruption_press_ack_and_fast_profile(practice):
    g = practice
    g.e.provider = VoiceMock(0.05)
    g = Guide(g.e, g.voice, False, calibrate=True)
    await complete_first_six(g)
    g.arm()
    await until(lambda: g.e.provider.started is not None)
    assert "Hold NOW" in g.tick()
    v = g.voice
    v.press()
    uid = v.uid
    assert g.e.count["cancelled"] == 1 and v.active_call
    await until(lambda: g.e.provider.cancelled_at is not None)

    class Decoder:
        def push(self, data, finish):
            return TASKS[6][0], finish

    v.release()
    v.rms = v.peak = 900
    await v.push_block(Decoder(), v.release_at + 0.3, b"fixture", deque())
    await asyncio.wait_for(g.e.done.wait(), 2)
    g.tick()
    assert v.uid == uid and g.rows[6]["passed"]
    assert g.rows[6]["actions"] == ["green"]
    assert g.rows[6]["cancellation_ack_ms"] >= g.rows[6]["cancellation_ms"] >= 0
    assert g.e.provider.delay == 0.05
    report = json.loads((g.out / "summary.json").read_text())
    assert report["config"] == dict(
        profile="human-fast", provider="mock", ordinary_model_ms=50, armed_model_ms=2000
    )
    assert report["ordinary_end_ms"]["n"] == 6 and report["end_ms"]["n"] == 7


async def test_missed_window_early_stop_and_close(practice):
    g = practice
    await complete_first_six(g)
    g.arm()
    await g.e.done.wait()
    for phrase in (TASKS[6][0], TASKS[7][0], "stop"):
        utter(g, phrase)
        await g.e.done.wait()
        prompt = g.tick()
    assert g.rows[6]["actions"] == ["blue", "green"]
    assert g.rows[6]["cancellation_ms"] is None and not g.rows[6]["passed"]
    assert not g.rows[8]["passed"] and not g.rows[8]["exact"]
    assert "10/10: stop" in prompt and not g.e.enabled
    assert not g.request_close()
    assert json.loads((g.out / "incomplete.json").read_text()) == [
        dict(task=10, status="not_attempted")
    ]
    g.e.enabled = True
    utter(g, "stop")
    assert g.request_close()
    g.finish()
    summary = json.loads((g.out / "summary.json").read_text())
    assert summary["complete"] and summary["trials"] == 10 and summary["correct"] == 8
    assert summary["cancellation_ms"]["n"] == 0 and g.rows[-1]["passed"]
    assert not (g.out / "incomplete.json").exists()


async def test_close_while_final_transcript_pending(practice):
    g = practice
    await complete_first_six(g)
    g.arm()
    await until(lambda: g.e.request)
    for phrase, _ in TASKS[6:9]:
        utter(g, phrase)
        await g.e.done.wait()
        g.tick()
    g.voice.begin(1)
    g.voice.busy = True
    assert not g.request_close() and len(g.rows) == 9
    g.voice.transcript("stop", True)
    assert "Finished 10/10" in g.tick()
    assert g.request_close()
    g.finish()
    assert len(json.loads((g.out / "rows.json").read_text())) == 10
