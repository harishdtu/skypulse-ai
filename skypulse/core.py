import asyncio
import hashlib
import json
import re
from collections import Counter, deque
from dataclasses import dataclass
from time import monotonic as now

from PIL.Image import Image

from .lab import H, W, point
from .providers import Action, Busy, Provider, check, local


@dataclass(frozen=True)
class Frame:
    id: int
    at: float
    image: Image
    digest: bytes
    origin: tuple[int, int]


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

    def publish(self, image, origin, at):
        if self.frame and at < self.frame.at:
            return self.frame
        digest = fingerprint(image)
        if self.frame and self.frame.digest == digest:
            self.count["identical"] += 1
        self.count["frames"] += 1
        self.frame = Frame(self.count["frames"], at, image, digest, origin)
        return self.frame

    async def observe(self):
        at = now()
        im, origin = await self.d.grab()
        return self.publish(im, origin, at)

    async def capture(self):
        while True:
            start = now()
            try:
                await self.observe()
                self.capture_ticks.append(now())
            except Exception:
                self.frame = None
                self.count["capture_errors"] += 1
            await asyncio.sleep(max(0, 1 / self.fps - (now() - start)))

    def start(self):
        self.workers = [asyncio.create_task(self.scheduler())]
        if not self.serial:
            self.workers.append(asyncio.create_task(self.capture()))

    async def close(self):
        self.pause()
        for w in self.workers:
            w.cancel()
        await asyncio.gather(*self.workers, return_exceptions=True)

    def invalidate(self):
        self.version += 1
        if self.active and not self.active.done():
            if self.request is not None:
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
        if not self.enabled or not s:
            return
        if s in ("stop", "emergency stop", "pause"):
            self.pause()
            return
        if s == self.text and not self.done.is_set() and not self.partial:
            self.count["duplicates"] += 1
            return
        self.invalidate()
        self.times = dict(voice or {})
        self.intent += 1
        self.text = s
        self.done.clear()
        self.status = "queued"
        self.mark("commit")
        self.pending.put_nowait((self.version, s))

    async def scheduler(self):
        while True:
            v, s = await self.pending.get()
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
        for attempt in range(2):
            delay = self.interval - now() + self.last
            if delay > 0:
                await asyncio.sleep(delay)
            self.last = now()
            if getattr(self.provider, "left", 1) <= 0:
                raise Rejected("budget")
            if (
                hasattr(self.d, "canvas")
                and fingerprint(self.d.lab.render()) != f.digest
            ):
                raise Rejected("obscured")
            self.count["calls"] += 1
            self.request = self.count["calls"]
            self.mark("inference")
            usage: dict[str, int] = {}
            try:
                async with asyncio.timeout(self.timeout):
                    return await self.provider.infer(
                        f.image, s, lambda: self.mark("first"), usage.update
                    )
            except json.JSONDecodeError as exc:
                raise ValueError from exc
            except (Busy, TimeoutError, ConnectionError):
                if attempt:
                    raise
                self.count["retries"] += 1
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
                if self.serial or not f or now() - f.at > 0.25:
                    f = await self.observe()
                elif hasattr(self.d, "canvas") and f.digest != fingerprint(
                    self.d.lab.render()
                ):
                    f = await self.observe()
                self.times["frame"] = f.at
                self.status = "planning"
                a = None if self.serial else local(step)
                if a is None:
                    self.status = "inferring"
                    a = await self.model(f, step)
                else:
                    self.count["fast"] += 1
                p = Proposal(v, f, now(), a, step)
                if v != self.version:
                    self.count["stale"] += 1
                    return
                self.mark("proposal")
                self.status = "queued action"
                await asyncio.sleep(0)
                fresh = await self.observe()
                try:
                    validate(p, fresh, self.version, self.d.lab, self.enabled, now())
                except Rejected as e:
                    if str(e) in ("changed", "expired", "obsolete"):
                        self.count["stale"] += 1
                    if (
                        str(e) == "changed"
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
                self.seq += 1
                self.mark("dispatch")
                self.times.setdefault("first_dispatch", self.times["dispatch"])
                self.dispatched.append((v, a.kind, now()))
                verify = self.d.dispatch(a)
                self.status = "verifying"
                async with asyncio.timeout(0.75):
                    while not verify():
                        await asyncio.sleep(0.005)
                    await self.observe()
                self.mark("verified")
                break
        self.status = "complete"
        self.count["completed"] += 1
