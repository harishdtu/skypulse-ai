from dataclasses import replace

import pytest

from skypulse.bench import percentile, summary
from skypulse.core import Engine, Proposal, Rejected, fingerprint, validate
from skypulse.device import Replay
from skypulse.lab import Lab, point
from skypulse.providers import Action, Gemini, Mock, local, parse


@pytest.fixture
def sample():
    d = Replay()
    f = Engine(d, Mock()).publish(d.lab.render(), (3, 4), 10)
    return Proposal(2, f, 10, Action("click", "blue", 0.18, 0.38), "click blue")


def test_same_visual_newer_id(sample):
    validate(sample, replace(sample.frame, id=200, at=10.1), 2, Lab(), True, 10.2)


@pytest.mark.parametrize(
    "field,value,why",
    [
        ("version", 3, "obsolete"),
        ("at", 9, "expired"),
        ("at", 11, "expired"),
        ("action", Action("click", "green", 0.18, 0.38), "target"),
        ("action", Action("double", "blue", 0.18, 0.38), "double"),
        ("action", Action("type", "pay"), "permission"),
        ("action", Action("scroll", "down"), "permission"),
    ],
)
def test_rejection(sample, field, value, why):
    with pytest.raises(Rejected, match=why):
        validate(replace(sample, **{field: value}), sample.frame, 2, Lab(), True, 10.1)


@pytest.mark.parametrize(
    "field,value", [("digest", b"x"), ("origin", (5, 4)), ("at", 9.5)]
)
def test_screen_guard(sample, field, value):
    with pytest.raises(Rejected):
        validate(sample, replace(sample.frame, **{field: value}), 2, Lab(), True, 10.1)


def test_pause(sample):
    with pytest.raises(Rejected):
        validate(sample, sample.frame, 2, Lab(), False, 10.1)


def test_context_ttl(sample):
    with pytest.raises(Rejected):
        validate(
            replace(sample, at=17), replace(sample.frame, at=17), 2, Lab(), True, 17
        )


def test_dimensions(sample):
    with pytest.raises(Rejected):
        fingerprint(sample.frame.image.resize((30, 20)))


def test_change():
    d = Lab()
    f = fingerprint(d.render())
    d.flip = True
    assert fingerprint(d.render()) != f


def test_buffer():
    e = Engine(Replay(), Mock())
    im = e.d.lab.render()
    for i in range(100):
        e.publish(im, (0, 0), i)
    assert e.publish(im, (0, 0), 20).id == 100 and e.count["identical"] == 99


def test_coords():
    assert point(0.5, 0.5) == (240, 110) and point(0.9999, 0.9999) == (479, 219)


@pytest.mark.parametrize(
    "s",
    [
        "[]",
        "null",
        '{"kind":"shell"}',
        '{"kind":"click","arg":"green","x":1}',
        '{"kind":"click","arg":"blue","x":-0.1}',
        '{"kind":"click","arg":"blue","x":NaN}',
        '{"kind":"click","arg":"blue","y":true}',
        '{"kind":"scroll","arg":"left"}',
        '{"kind":"shortcut","arg":"alt f4"}',
        '{"kind":"type","arg":"hi!"}',
        '{"kind":"type","arg":2}',
        '{"kind":"noop","script":1}',
    ],
)
def test_invalid(s):
    with pytest.raises(ValueError):
        parse(s)


def test_valid():
    assert parse('{"kind":"scroll","arg":"up"}') == local("scroll up")


def test_no_coordinate_fast_path():
    assert local("click blue") is None


def test_nearest_rank():
    assert percentile([None, 4, 2, 1, 3], 0.5) == 2 and percentile([], 1) is None


def test_tail_threshold():
    row = dict(
        passed=True,
        dispatch=1,
        scenario="click",
        verified=2,
        fast=0,
        interrupt=None,
        replacement=None,
        calls=1,
        stale=0,
        frames=3,
    )
    assert summary([row] * 99)["p99"] is None and summary([row] * 100)["p99"] == 1


async def test_budget(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "unused")
    with pytest.raises(PermissionError):
        await Gemini(0, 80).infer(None, "", None, None)
