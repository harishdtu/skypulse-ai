import asyncio
import json
import queue
from array import array
from time import monotonic
from typing import Protocol


class STT(Protocol):
    def feed(self, data: bytes, finish: bool) -> tuple[str, bool]: ...


class Vosk:
    def __init__(self, path):
        import vosk

        vosk.SetLogLevel(-1)
        self.r = vosk.KaldiRecognizer(vosk.Model(path), 16000)

    def feed(self, data, finish):
        if finish:
            return json.loads(self.r.FinalResult())["text"], True
        if self.r.AcceptWaveform(data):
            return json.loads(self.r.Result())["text"], True
        return json.loads(self.r.PartialResult())["partial"], False


class Speech:
    def __init__(self, e):
        self.e = e
        self.held = False
        self.uid = 0
        self.state = "off"
        self.v = -1
        self.t: dict[str, float] = {}

    def begin(self, at):
        self.uid += 1
        self.e.invalidate()
        self.e.done.set()
        self.e.status = "listening"
        self.v = self.e.version
        self.t = {"speech_start": at, "speech_end": at}

    def transcript(self, text, final):
        if self.v != self.e.version or not self.e.enabled:
            return
        if final:
            self.e.partial = ""
            self.t["final"] = monotonic()
            self.e.status = "ready"
            self.e.submit(text, self.t)
            self.v = -1
        elif text:
            self.t.setdefault("partial", monotonic())
            self.e.partial = text

    async def stream(self, path, mic, ptt, probe=False):
        import sounddevice as sd

        q: queue.Queue = queue.Queue(32)

        def callback(data, frames, clock, status):
            try:
                q.put_nowait(
                    (
                        monotonic(),
                        bytes(data),
                        self.held,
                        self.e.version,
                        self.e.enabled,
                    )
                )
            except queue.Full:
                self.state = "audio overrun"

        self.state = "loading"
        stt: STT = await asyncio.to_thread(Vosk, path)
        with sd.RawInputStream(
            samplerate=16000,
            channels=1,
            dtype="int16",
            device=mic,
            blocksize=800,
            callback=callback,
        ):
            self.state = "hold to talk" if ptt else "listening"
            active = False
            while True:
                if self.state == "audio overrun":
                    raise RuntimeError("overrun")
                if q.empty():
                    await asyncio.sleep(0.01)
                    continue
                at, data, held, v, enabled = q.get_nowait()
                if probe:
                    assert len(data) == 1600
                    await asyncio.to_thread(stt.feed, data, False)
                    return
                loud = max(map(abs, array("h", data))) > 1100
                speaking = held if ptt else loud
                if (
                    not active
                    and enabled
                    and self.e.enabled
                    and v == self.e.version
                    and speaking
                ):
                    self.begin(at)
                    active = True
                if active:
                    if speaking:
                        self.t["speech_end"] = at
                    finish = (
                        (ptt and not held)
                        or at - self.t["speech_end"] > 0.65
                        or at - self.t["speech_start"] > 12
                        or self.v != self.e.version
                    )
                    text, final = await asyncio.to_thread(stt.feed, data, finish)
                    self.transcript(text, final)
                    active = not final

    async def safe(self, *args):
        try:
            await self.stream(*args)
        except Exception as exc:
            self.state = f"{type(exc).__name__} • use text"
