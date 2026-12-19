"""Synthetic transport fixtures. Never contact an API."""

import json

import pytest

from skypulse.lab import Lab
from skypulse.providers import Action, Busy, Gemini


class Stream:
    def __init__(self, status):
        self.status = status
        self.content = self.chunks()

    async def chunks(self):
        yield b": keepalive\n"
        for fragment in ['{"kind":"click",', '"arg":"blue","x":0.17,"y":0.4}']:
            chunk = {
                "candidates": [{"content": {"parts": [{"text": fragment}]}}],
                "usageMetadata": {"totalTokenCount": 12},
            }
            yield b"data: " + json.dumps(chunk).encode() + b"\n"

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        pass

    def post(self, url, json, headers, allow_redirects):
        assert not allow_redirects and "offline" not in url
        assert (
            "/v1beta/models/gemini-3.1-flash-lite:streamGenerateContent?alt=sse" in url
        )
        cfg = json["generationConfig"]
        assert cfg["responseMimeType"] == "application/json"
        assert cfg["responseJsonSchema"]["additionalProperties"] is False
        assert json["contents"][0]["parts"][1]["inlineData"]["mimeType"] == "image/jpeg"
        assert "streamGenerateContent" in url
        assert headers["x-goog-api-key"] == "offline"
        assert json["contents"][0]["parts"][1]["inlineData"]["data"].startswith("/9j")
        return self

    def raise_for_status(self):
        assert self.status == 200


@pytest.mark.parametrize("status", [200, 429, 503])
async def test_synthetic_sse(monkeypatch, status):
    monkeypatch.setenv("GEMINI_API_KEY", "offline")
    monkeypatch.setattr(
        "skypulse.providers.aiohttp.ClientSession", lambda: Stream(status)
    )
    p = Gemini(1, 80)
    events = []
    usage = {}
    call = p.infer(Lab().render(), "click blue", lambda: events.append(1), usage.update)
    if status == 200:
        assert await call == Action("click", "blue", 0.17, 0.4)
        assert events == [1] and usage["totalTokenCount"] == 12
    else:
        with pytest.raises(Busy):
            await call
    assert p.left == 0
