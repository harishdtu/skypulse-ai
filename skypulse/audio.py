import asyncio
import json
import queue
from array import array
from time import monotonic
from typing import Protocol


def adc_time(clock, arrival):
    lag = clock.currentTime - clock.inputBufferAdcTime
    if not 0 < lag < 2:
        return arrival - 0.05
    return arrival - lag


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
        self.final_id = 0
        self.final_text = ""
        self.noise = 80.0
        self.active_call = False
        self.clock_source = "unknown"
        self.state = "off"
        self.v = -1
        self.t: dict[str, float] = {}

    def begin(self, at):
        self.uid += 1
        self.active_call = self.e.request is not None
        self.e.invalidate()
        self.e.done.set()
        self.e.status = "listening"
        self.v = self.e.version
        self.t = {"speech_start": at, "speech_end": at, "invalidated": monotonic()}

    def transcript(self, text, final):
        if self.v != self.e.version or not self.e.enabled:
            return
        if final:
            self.e.partial = ""
            self.t["final"] = monotonic()
            self.e.status = "ready"
            self.final_id = self.uid
            self.final_text = text
            self.e.submit(text.replace("next and type ", "next then type "), self.t)
            self.v = -1
        elif text:
            self.t.setdefault("partial", monotonic())
            self.e.partial = text

    async def stream(self, path, mic, ptt, probe=False):
        import sounddevice as sd

        q: queue.Queue = queue.Queue(32)

        loop = asyncio.get_running_loop()
        ready = asyncio.Event()

        def callback(data, frames, clock, status):
            try:
                self.clock_source = (
                    "ADC"
                    if 0 < clock.currentTime - clock.inputBufferAdcTime < 2
                    else "callback estimate"
                )
                if status.input_overflow:
                    raise queue.Full
                q.put_nowait(
                    (
                        adc_time(clock, monotonic()),
                        bytes(data),
                        self.held,
                        self.e.version,
                        self.e.enabled,
                    )
                )
            except (queue.Full, RuntimeError):
                self.state = "audio overrun"
            finally:
                loop.call_soon_threadsafe(ready.set)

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
                    ready.clear()
                    await asyncio.wait_for(ready.wait(), 2)
                    continue
                at, data, held, v, enabled = q.get_nowait()
                if probe:
                    assert len(data) == 1600
                    await asyncio.to_thread(stt.feed, data, False)
                    return
                rms = (sum(x * x for x in array("h", data)) / 800) ** 0.5
                loud = rms > max(160, self.noise * 3)
                if not active and not loud:
                    self.noise = 0.95 * self.noise + 0.05 * rms
                speaking = (held and (active or loud)) if ptt else loud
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
                    if loud and speaking:
                        self.t["speech_end"] = at + 0.05
                    finish = (
                        (ptt and not held)
                        or (not ptt and at - self.t["speech_end"] > 0.65)
                        or at - self.t["speech_start"] > 12
                        or self.v != self.e.version
                    )
                    started = monotonic()
                    text, final = await asyncio.to_thread(stt.feed, data, finish)
                    self.t["audio_seconds"] = (
                        self.t.get("audio_seconds", 0.0) + monotonic() - started
                    )
                    self.transcript(text, final)
                    active = not final

    async def safe(self, *args):
        try:
            await self.stream(*args)
        except Exception as exc:
            if self.v == self.e.version:
                self.e.pause()
            self.state = f"{type(exc).__name__} • use text"
