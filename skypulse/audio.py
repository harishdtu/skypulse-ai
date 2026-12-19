import asyncio
import json
import math
import queue
import sys
import traceback
from array import array
from collections import deque
from pathlib import Path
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
    def __init__(self, path, grammar=None):
        import vosk

        vosk.SetLogLevel(-1)
        model = vosk.Model(path)
        self.r = (
            vosk.KaldiRecognizer(model, 16000, json.dumps(grammar))
            if grammar
            else vosk.KaldiRecognizer(model, 16000)
        )
        self.parts: list[str] = []

    def push(self, data, finish):
        # A decoder endpoint inside a press is a segment, not a committed intent.
        segment, ended = self.feed(data, False)
        if ended and segment:
            self.parts.append(segment)
        if finish:
            tail, _ = self.feed(b"", True)
            result = " ".join([*self.parts, tail]).strip()
            self.parts.clear()
            return result, True
        return " ".join([*self.parts, "" if ended else segment]).strip(), False

    def feed(self, data, finish):
        if finish:
            return json.loads(self.r.FinalResult())["text"], True
        if self.r.AcceptWaveform(data):
            return json.loads(self.r.Result())["text"], True
        return json.loads(self.r.PartialResult()).get("partial", ""), False


def normalize(text):
    return " ".join(text.lower().strip(" .!?").replace(",", " ").split()).replace(
        "left most button", "leftmost button"
    )


def levels(data):
    samples = array("h", data)
    rms = math.sqrt(sum(x * x for x in samples) / len(samples))
    return rms, max(map(abs, samples)), sum(abs(x) >= 32767 for x in samples)


def input_devices():
    import sounddevice as sd

    options: dict[str, int | None] = {"System default": None}
    try:
        for index, d in enumerate(sd.query_devices()):
            if d["max_input_channels"]:
                options[f"{index}  {d['name']}"] = index
    except Exception:
        traceback.print_exc()
    return options


class CaptureBuffer:
    """Drop idle backlog. Never decode across a gap inside a command."""

    def __init__(self, voice, loop):
        self.voice = voice
        self.loop = loop
        self.ready = asyncio.Event()
        self.q: queue.Queue = queue.Queue(32)
        self.error: Exception | None = None
        self.gaps = 0

    def callback(self, data, frames, clock, status):
        try:
            if self.error:
                return
            if frames != 800 or len(data) != 1600:
                raise ValueError(f"Invalid PCM16 block of {len(data)} bytes")
            if status.input_overflow or self.q.full():
                reason = (
                    "PortAudio input overflow"
                    if status.input_overflow
                    else "microphone queue full"
                )
                self.voice.last_gap = reason
                self.gaps += 1
                if self.voice.busy or self.voice.v != -1:
                    raise BufferError(reason + " during speech, command discarded")
                while True:
                    try:
                        self.q.get_nowait()
                    except queue.Empty:
                        break
            self.voice.clock_source = (
                "ADC"
                if 0 < clock.currentTime - clock.inputBufferAdcTime < 2
                else "callback estimate"
            )
            self.q.put_nowait(
                (
                    adc_time(clock, monotonic()),
                    bytes(data),
                    self.voice.e.version,
                    self.voice.e.enabled,
                )
            )
        except Exception as exc:
            self.error = exc
        finally:
            self.loop.call_soon_threadsafe(self.ready.set)

    def check(self):
        if self.error:
            raise self.error


GUIDED_PREROLL_BLOCKS = 8  # 400 ms at 800 samples per 16 kHz block


class Speech:
    def __init__(self, e):
        self.e = e
        self.stage = "startup"
        self.last_gap = ""
        self.buffer: CaptureBuffer | None = None
        self.held = False
        self.grammar: list[str] | None = None
        self.practice = False
        self.practice_ok = False
        self.busy = False
        self.device = "loading"
        self.pressed_at: float | None = None
        self.release_at: float | None = None
        self.rms = self.peak = self.clips = 0.0
        self.last_peak = 0
        self.spoken = False
        self.final_version = -1
        self.active_cancelled = 0
        self.receipts = 0
        self.recording = False
        self.problem = ""
        self.uid = 0
        self.final_id = 0
        self.raw_final = ""
        self.final_text = ""
        self.noise = 80.0
        self.active_call = False
        self.interrupted_request: int | None = None
        self.clock_source = "unknown"
        self.state = "off"
        self.v = -1
        self.t: dict[str, float] = {}

    def reset_input(self):
        self.practice_ok = False
        self.state = "loading"
        self.held = self.busy = self.recording = False
        self.pressed_at = self.release_at = None
        self.problem = self.raw_final = self.final_text = self.last_gap = ""
        self.rms = self.peak = self.clips = 0.0
        self.last_peak = 0
        self.noise = 80.0
        self.device = "loading"
        self.v = -1
        self.buffer = None
        self.t = {}
        self.e.partial = ""

    def mic_cue(self, allowed):
        if self.state != "hold to talk":
            return "MIC NOT READY"
        if self.held:
            return "SPEAK NOW" if self.recording else "STARTING - wait"
        if self.busy:
            return "Processing speech..."
        return "MIC READY - hold to talk" if allowed else "Wait for the next prompt"

    def press(self):
        if self.busy or not self.e.enabled or self.state != "hold to talk":
            return
        self.press_version = self.e.version
        self.held = self.busy = True
        self.pressed_at = monotonic()
        if self.grammar and self.e.request is not None:
            # A PTT press is itself an interrupt. Do not race the next PCM callback.
            self.begin(self.pressed_at)
            self.press_version = self.e.version
        self.release_at = None
        self.last_peak = 0
        self.problem = ""

    def release(self):
        if self.held:
            self.release_at = monotonic()
        self.held = False

    def begin(self, at):
        self.receipts = getattr(self.e.d, "received", 0)
        self.active_cancelled = self.e.count["cancelled"]
        self.uid += 1
        self.interrupted_request = self.e.request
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
            self.raw_final = text
            self.final_text = normalize(text)
            if self.practice:
                self.practice_ok = (
                    self.final_text == "click the green button" and not self.problem
                )
            elif (
                self.final_text and "[unk]" not in self.final_text and not self.problem
            ):
                self.e.submit(
                    self.final_text.replace("next and type ", "next then type "), self.t
                )
            else:
                self.e.status = self.problem or (
                    "unrecognized" if self.final_text else "no speech"
                )
                self.e.times = dict(self.t)
                self.e.stages.clear()
            self.final_version = self.e.version
            self.busy = False
            self.v = -1
        elif text:
            self.t.setdefault("partial", monotonic())
            self.e.partial = text

    async def push_block(self, stt, at, data, history):
        if not self.recording:
            if self.pressed_at is None or at + 0.05 < self.pressed_at:
                history.append(data)
                return
            if not self.e.enabled or self.press_version != self.e.version:
                self.held = self.busy = False
                self.pressed_at = None
                history.clear()
                return
            if self.v != self.press_version:
                self.begin(self.pressed_at)
            self.t["press"] = self.pressed_at
            self.spoken = False
            self.recording = True
            self.pressed_at = None
            self.t["preroll_ms"] = 50 * len(history)
            data = b"".join(history) + data
            history.clear()
        if self.rms > max(20, min(500, self.noise * 2.5)):
            if not self.spoken:
                self.t["speech_start"] = at
            self.spoken = True
            self.t["speech_end"] = at + 0.05
        self.last_peak = max(self.last_peak, int(self.peak))
        self.t["peak"] = self.last_peak
        self.t["clipped"] = self.t.get("clipped", 0) + self.clips
        expired = at - self.t["speech_start"] > 12
        finish = (
            expired
            or self.v != self.e.version
            or (self.release_at is not None and at >= self.release_at + 0.2)
        )
        started = monotonic()
        text, final = await asyncio.to_thread(stt.push, data, finish)
        self.t["audio_seconds"] = self.t.get("audio_seconds", 0) + (
            monotonic() - started
        )
        if self.buffer:
            self.buffer.check()
        if final:
            self.recording = self.busy = self.held = False
            if expired:
                self.problem = "hold timeout"
            if not self.spoken:
                self.t.pop("speech_start", None)
                self.t.pop("speech_end", None)
                if self.last_peak < 20:
                    self.problem = "no signal"
        self.transcript(text, final)

    async def stream(self, path, mic, ptt, probe=False):
        import sounddevice as sd

        self.stage = "Vosk model/grammar"
        self.state = "loading"
        self.buffer = buf = CaptureBuffer(self, asyncio.get_running_loop())
        q, ready = buf.q, buf.ready
        path = str(Path(path).resolve())
        if not Path(path).is_dir():
            raise FileNotFoundError(path)
        self.model_name = Path(path).name
        stt = await asyncio.to_thread(Vosk, path, self.grammar)
        history: deque[bytes] = deque(
            maxlen=GUIDED_PREROLL_BLOCKS if self.grammar else 3
        )
        self.stage = "device format"
        device = sd.default.device[0] if mic is None else mic
        sd.check_input_settings(
            device=device, channels=1, dtype="int16", samplerate=16000
        )
        self.device = f"{device} {sd.query_devices(device)['name']}"
        self.stage = "PortAudio open"
        with sd.RawInputStream(
            samplerate=16000,
            channels=1,
            dtype="int16",
            device=device,
            blocksize=800,
            callback=buf.callback,
        ):
            self.stage = "audio input"
            gaps = 0
            active = False
            while True:
                buf.check()
                if q.empty():
                    ready.clear()
                    if q.empty():
                        try:
                            await asyncio.wait_for(ready.wait(), 3)
                        except TimeoutError as exc:
                            raise TimeoutError(
                                "no microphone blocks for 3 seconds"
                            ) from exc
                    continue
                at, data, v, enabled = q.get_nowait()
                if buf.gaps != gaps:
                    history.clear()
                    gaps = buf.gaps
                    if gaps == 1:
                        print(
                            "Recovered idle audio gap:", self.last_gap, file=sys.stderr
                        )
                self.state = "hold to talk" if ptt else "listening"
                if probe:
                    assert len(data) == 1600
                    await asyncio.to_thread(stt.feed, data, False)
                    return
                self.rms, self.peak, self.clips = levels(data)
                rms = self.rms
                if ptt:
                    if not self.busy:
                        self.noise = 0.95 * self.noise + 0.05 * min(rms, 250)
                    await self.push_block(stt, at, data, history)
                    continue
                loud = rms > max(160, self.noise * 3)
                if not active and not loud:
                    self.noise = 0.95 * self.noise + 0.05 * rms
                speaking = loud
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
                        at - self.t["speech_end"] > 0.65
                        or at - self.t["speech_start"] > 12
                        or self.v != self.e.version
                    )
                    started = monotonic()
                    text, final = await asyncio.to_thread(stt.feed, data, finish)
                    self.t["audio_seconds"] = (
                        self.t.get("audio_seconds", 0.0) + monotonic() - started
                    )
                    buf.check()
                    self.transcript(text, final)
                    active = not final

    async def safe(self, *args):
        try:
            await self.stream(*args)
        except Exception as exc:
            traceback.print_exc()
            self.practice_ok = False
            if self.busy and self.recording and self.v == self.e.version:
                self.problem = "audio failure"
                self.transcript("", True)
            self.held = self.busy = False
            if self.v == self.e.version:
                self.e.pause()
            self.state = f"{self.stage}: {type(exc).__name__} {str(exc)[:46]} - Retry or use text"
