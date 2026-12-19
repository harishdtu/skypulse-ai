import asyncio
import hashlib
import json
import re
from collections import Counter, deque
from dataclasses import dataclass
from time import monotonic as now

from PIL.Image import Image

from .lab import H, W, point
from .providers import Action, Busy, Gemini, Provider, check, local


@dataclass(frozen=True)
class Frame:
    id: int
    at: float
    image: Image
    digest: bytes
    origin: tuple[int, int]
    identity: tuple = ()


@dataclass(frozen=True)
class Proposal:
    version: int
    frame: Frame
    at: float
    action: Action
    instruction: str


class Rejected(Exception):
    pass


def fingerprint(image):
    if image.size != (W, H):
        raise Rejected("dimensions")
    return hashlib.sha256(image.tobytes()).digest()


def validate(p, f, version, lab, enabled, t):
    if not enabled:
        raise Rejected("paused")
    if p.version != version:
        raise Rejected("obsolete")
    if (
        not 0 <= t - p.at < 0.75
        or not 0 <= t - f.at < 0.35
        or not 0 <= t - p.frame.at < 6
    ):
        raise Rejected("expired")
    if p.frame.identity != f.identity:
        raise Rejected("window")
    if p.frame.digest != f.digest or p.frame.origin != f.origin:
        raise Rejected("changed")
    a = check(p.action)
    if a.kind in ("click", "double"):
        if lab.target(*point(a.x, a.y)) != a.arg:
            raise Rejected("target")
        if a.kind == "double" and "double" not in p.instruction.split():
            raise Rejected("double")
    elif (
        a.kind not in ("clarify", "noop", "stop", "wait") and local(p.instruction) != a
    ):
        raise Rejected("permission")


class Engine:
    def __init__(
        self,
        device,
        provider: Provider,
        serial=False,
        fps=20,
        timeout=4,
        interval=0.1,
        dry=False,
    ):
        self.d = device
        self.provider = provider
        self.serial = serial
        self.fps = fps
        self.timeout = timeout
        self.interval = interval
        self.dry = dry
        self.last = -100.0
        self.enabled = True
        self.version = self.intent = self.seq = 0
        self.frame: Frame | None = None
        self.status = "ready"
        self.text = self.partial = ""
        self.events: deque[dict] = deque(maxlen=512)
        self.count: Counter[str] = Counter()
        self.pending: asyncio.Queue = asyncio.Queue(1)
        self.active: asyncio.Task | None = None
        self.done = asyncio.Event()
        self.done.set()
        self.times: dict[str, float] = {}
        self.dispatched: deque = deque(maxlen=32)
        self.capture_ticks: deque[float] = deque(maxlen=120)
        self.workers: list[asyncio.Task] = []
        self.request: int | None = None
        self.stages: dict[str, float] = {}
        self.samples: deque[float] = deque(maxlen=100)
        self.cache: tuple | None = None
        self.closed = False
        self.visual_frame: Frame | None = None
        self.visual_target = ""
        self.proposed_target = ""
        self.capture_lock = asyncio.Lock()

    def metrics(self):
        t = self.times
        pairs = {
            "scheduler": ("commit", "scheduled"),
            "model": ("inference", "response"),
            "first_token": ("inference", "first"),
            "proposal": ("commit", "proposal"),
            "validation": ("validation_start", "validated"),
            "enqueue": ("dispatch", "posted"),
            "verification": ("posted", "verified"),
            "partial": ("speech_start", "partial"),
            "final": ("speech_end", "final"),
            "commit_delay": ("final", "commit"),
        }
        return {
            **self.stages,
            **{
                k: round((t[b] - t[a]) * 1000, 4)
                for k, (a, b) in pairs.items()
                if a in t and b in t
            },
        }

    def mark(self, event):
        t = now()
        self.times[event] = t
        self.events.append(
            dict(
                event=event,
                t=t,
                v=self.version,
                frame=self.frame.id if self.frame else 0,
                seq=self.seq,
            )
        )

    def publish(self, image, origin, at, identity=()):
        if self.frame and at < self.frame.at:
            return self.frame
        begin = now()
        raw = image.tobytes()
        copied = now()
        if image.size != (W, H):
            raise Rejected("dimensions")
        digest = hashlib.sha256(raw).digest()
        self.stages.update(copy=(copied - begin) * 1000, hash=(now() - copied) * 1000)
        if self.frame and self.frame.digest == digest:
            self.count["identical"] += 1
        self.count["frames"] += 1
        self.frame = Frame(self.count["frames"], at, image, digest, origin, identity)
        return self.frame

    async def observe(self):
        async with self.capture_lock:
            at = now()
            identity = self.identity()
            im, origin = await self.d.grab()
            self.stages["grab"] = (now() - at) * 1000
            if self.identity() != identity:
                raise Rejected("window")
            return self.publish(im, origin, at, identity)

    def identity(self):
        return self.d.identity() if hasattr(self.d, "identity") else ()

    async def capture(self):
        while True:
            start = now()
            try:
                await self.observe()
                self.capture_ticks.append(now())
            except Exception:
                self.frame = None
                self.count["capture_errors"] += 1
                if self.visual_frame is not None and not self.done.is_set():
                    self.count["visual_capture_errors"] += 1
            await asyncio.sleep(max(0, 1 / self.fps - (now() - start)))

    def start(self):
        self.workers = [asyncio.create_task(self.scheduler())]
        if not self.serial:
            self.workers.append(asyncio.create_task(self.capture()))

    async def close(self):
        self.closed = True
        self.pause()
        for w in self.workers:
            w.cancel()
        await asyncio.gather(*self.workers, return_exceptions=True)
        if hasattr(self.provider, "close"):
            await self.provider.close()

    def invalidate(self):
        self.version += 1
        if self.active and not self.active.done():
            if self.request is not None and not self.active.cancelling():
                self.count["cancelled"] += 1
            self.active.cancel()
            if self.status == "queued action":
                self.count["obsolete_queue"] += 1
        if not self.pending.empty():
            self.pending.get_nowait()
        self.partial = ""
        self.mark("invalidated")

    def pause(self):
        self.enabled = False
        self.invalidate()
        self.status = "stopped"
        self.done.set()

    def submit(self, s, voice=None):
        s = " ".join(s.lower().split())
        if self.closed or not self.enabled or not s:
            return
        if s in ("stop", "emergency stop", "pause"):
            self.pause()
            if voice:
                self.times = dict(voice)
                self.text = s
                self.mark("stop")
                self.mark("end")
            return
        if s == self.text and not self.done.is_set() and not self.partial:
            self.count["duplicates"] += 1
            self.count["suppressed"] += 1
            return
        self.invalidate()
        self.times = dict(voice or {})
        self.stages.clear()
        self.intent += 1
        self.text = s
        self.done.clear()
        self.status = "queued"
        self.mark("commit")
        self.pending.put_nowait((self.version, s))

    async def scheduler(self):
        while not self.closed:
            v, s = await self.pending.get()
            self.mark("scheduled")
            task = self.active = asyncio.create_task(self.run(v, s))
            try:
                await task
            except asyncio.CancelledError:
                current = asyncio.current_task()
                if current and current.cancelling():
                    raise
            except Exception as e:
                if v == self.version:
                    self.status = (
                        str(e) if isinstance(e, Rejected) else type(e).__name__
                    )
            finally:
                if v == self.version:
                    self.mark("end")
                    self.done.set()

    async def model(self, f, s):
        revision = self.version
        for attempt in range(2):
            delay = self.interval - now() + self.last
            if delay > 0:
                await asyncio.sleep(delay)
            if self.closed or revision != self.version:
                raise Rejected("obsolete")
            self.last = now()
            if getattr(self.provider, "left", 1) <= 0:
                raise Rejected("budget")
            if (
                hasattr(self.d, "canvas")
                and fingerprint(self.d.lab.render()) != f.digest
            ):
                raise Rejected("obscured")
            if attempt:
                self.count["retries"] += 1
            self.count["calls"] += 1
            self.request = self.count["calls"]
            self.mark("inference")
            usage: dict[str, int] = {}
            try:
                async with asyncio.timeout(self.timeout):
                    result = await self.provider.infer(
                        f.image,
                        s,
                        lambda: (
                            self.mark("first") if self.version == revision else None
                        ),
                        usage.update,
                    )
                    self.count["responses"] += 1
                    if revision == self.version:
                        self.mark("response")
                        self.stages["jpeg"] = getattr(self.provider, "encode_ms", 0.0)
                    return result
            except json.JSONDecodeError as exc:
                raise ValueError from exc
            except (Busy, TimeoutError, ConnectionError):
                if (
                    attempt
                    or self.visual_frame is not None
                    or getattr(self.provider, "left", 1) <= 0
                ):
                    raise
                self.request = None
                await asyncio.sleep(max(0.01, self.interval * 2))
            finally:
                self.request = None
                for k in (
                    "promptTokenCount",
                    "candidatesTokenCount",
                    "totalTokenCount",
                ):
                    self.count[k] += usage.get(k, 0)
        raise RuntimeError

    async def run(self, v, s):
        parts = s.split(" then ")
        if (
            len(parts) > 5
            or len(s) > 180
            or re.search(
                r"\b(password|pin|pay|buy|delete|send|transfer|secret|credentials?|card|token)\b",
                s,
            )
        ):
            raise Rejected("restricted")
        for step in parts:
            for attempt in range(2):
                f = self.frame
                visual = self.visual_frame
                if (
                    visual
                    or isinstance(self.provider, Gemini)
                    or self.serial
                    or not f
                    or now() - f.at > 0.25
                ):
                    f = await self.observe()
                elif hasattr(self.d, "canvas") and f.digest != fingerprint(
                    self.d.lab.render()
                ):
                    f = await self.observe()
                if visual and (
                    f.at < self.times["commit"]
                    or now() - f.at > 0.25
                    or f.id <= visual.id
                    or (f.digest, f.origin, f.identity)
                    != (visual.digest, visual.origin, visual.identity)
                ):
                    raise Rejected("workspace changed before inference")
                self.times["frame"] = f.at
                self.status = "planning"
                a = None if visual or self.serial else local(step)
                key = (step, f.digest, f.origin, f.identity)
                if (
                    not visual
                    and not self.serial
                    and a is None
                    and self.cache
                    and self.cache[0] == key
                    and now() - self.cache[2] < 5
                ):
                    a = self.cache[1]
                    self.count["reuse"] += 1
                if a is None:
                    self.status = "inferring"
                    a = await self.model(f, step)
                else:
                    self.count["fast"] += 1
                    self.count["suppressed"] += 1
                p = Proposal(v, f, now(), a, step)
                if v != self.version:
                    self.count["stale"] += 1
                    return
                if visual:
                    self.proposed_target = a.arg if a.kind == "click" else ""
                    if a.kind != "click" or a.arg != self.visual_target:
                        raise Rejected("unexpected visual action")
                self.mark("proposal")
                self.status = "queued action"
                await asyncio.sleep(0)
                self.mark("validation_start")
                fresh = await self.observe()
                try:
                    validate(p, fresh, self.version, self.d.lab, self.enabled, now())
                except Rejected as e:
                    if str(e) in ("changed", "expired", "obsolete"):
                        self.count["stale"] += 1
                    if (
                        str(e) == "changed"
                        and not visual
                        and not attempt
                        and self.enabled
                        and v == self.version
                    ):
                        continue
                    raise
                if (
                    hasattr(self.d, "canvas")
                    and fingerprint(self.d.lab.render()) != fresh.digest
                ):
                    raise Rejected("obscured")
                self.mark("validated")
                if a.kind == "clarify":
                    raise Rejected("clarify")
                if a.kind == "stop":
                    self.pause()
                    return
                if a.kind in ("wait", "noop"):
                    if a.kind == "wait":
                        await asyncio.sleep(0.2)
                    break
                if self.dry:
                    self.status = "dry run"
                    return
                # No await between validation and ordered OS enqueue.
                if self.closed or self.identity() != fresh.identity:
                    raise Rejected("window")
                validate(p, fresh, self.version, self.d.lab, self.enabled, now())
                self.seq += 1
                self.mark("dispatch")
                self.times.setdefault("first_dispatch", self.times["dispatch"])
                self.dispatched.append((v, a.kind, now()))
                verify = self.d.dispatch(a)
                self.mark("posted")
                self.status = "verifying"
                async with asyncio.timeout(0.75):
                    while not verify():
                        await asyncio.sleep(0.005)
                    after = await self.observe()
                    while visual:
                        if (
                            after.identity != f.identity
                            or after.origin != f.origin
                            or not verify()
                            or v != self.version
                            or not self.enabled
                        ):
                            raise Rejected("verification changed")
                        if after.digest == fingerprint(self.d.lab.render()):
                            break
                        await asyncio.sleep(0.01)
                        after = await self.observe()
                self.mark("verified")
                if a.kind == "click" and not self.serial and not visual:
                    self.cache = (key, a, now())
                if self.times["dispatch"] == self.times["first_dispatch"]:
                    self.samples.append(
                        1000 * (self.times["dispatch"] - self.times["commit"])
                    )
                break
        self.status = "complete"
        self.count["completed"] += 1
