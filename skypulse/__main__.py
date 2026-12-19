import argparse
import asyncio
import ctypes
import json
import math
import secrets
import tkinter as tk
from pathlib import Path
from time import monotonic
from tkinter import ttk

from PIL import Image, ImageTk

from .audio import Speech, input_devices
from .bench import percentile
from .core import Engine
from .device import Desktop
from .guide import Guide, VoiceMock
from .lab import H, W
from .providers import Gemini, Mock


async def app(a):
    user = ctypes.windll.user32
    if not hasattr(
        user, "SetProcessDpiAwarenessContext"
    ) or not user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
        user.SetProcessDPIAware()
    root = tk.Tk()
    root.title("SkyPulse   /   Windows agent lab")
    root.configure(bg="#091322", padx=16, pady=12)
    root.resizable(False, False)

    def label(parent, text, size=10, color="#dbe9ff"):
        item = tk.Label(
            parent,
            text=text,
            bg="#091322",
            fg=color,
            font=("Segoe UI", size),
            justify="left",
            anchor="w",
        )
        item.pack(fill="x", pady=2)
        return item

    def row():
        r = tk.Frame(root, bg="#091322")
        r.pack(fill="x", pady=4)
        return r

    def btn(r, name, fn, color="#24405f"):
        item = tk.Button(
            r,
            text=name,
            command=fn,
            bg=color,
            fg="white",
            relief="flat",
            padx=12,
            pady=5,
        )
        item.pack(side="left", padx=3)
        return item

    mode = "LIVE Gemini" if a.live else "MOCK • pixel grounding"
    if a.guide and not a.live:
        mode = f"Voice mock {1000 * a.delay:g} ms | arm 2000 ms"
    label(
        root,
        "SkyPulse   /   " + mode + ("   DRY RUN" if not a.execute else "   OS INPUT"),
        16,
        "#63ead2",
    )
    r = row()
    canvas = tk.Canvas(r, width=W, height=H, highlightthickness=0)
    canvas.pack(side="left")
    preview = tk.Label(r, bg="#091322")
    preview.pack(side="left", padx=10)

    photos = {}

    def draw():
        photo = ImageTk.PhotoImage(d.lab.render())
        canvas.delete("all")
        canvas.create_image(0, 0, image=photo, anchor="nw")
        photos["panel"] = photo

    root.update()
    d = Desktop(canvas, draw)
    draw()
    e = Engine(
        d,
        Gemini(a.budget, a.quality)
        if a.live
        else (VoiceMock(a.delay) if a.guide else Mock(a.delay)),
        fps=a.fps,
        dry=not a.execute,
    )
    voice = Speech(e)

    def flip():
        d.lab.flip = not d.lab.flip
        draw()

    def resume():
        if not e.enabled:
            if guide and not guide.live:
                guide.tick()
            e.enabled = True
            e.status = "ready"

    r = row()
    btn(r, "Start", resume)
    btn(r, "Pause", e.pause)
    btn(r, "Swap layout", flip)
    hold = btn(r, "Hold to talk", lambda: None)

    def press(ev):
        if not guide or guide.can_press():
            voice.press()

    hold.bind("<ButtonPress-1>", press)
    hold.bind("<ButtonRelease-1>", lambda ev: voice.release())
    btn(r, "STOP   Esc", e.pause, "#b83251")
    root.bind("<Escape>", lambda ev: e.pause())
    r = row()
    entry = tk.Entry(r, width=54, font=("Segoe UI", 12))
    entry.pack(side="left", ipady=4)
    entry.insert(0, "click blue then type hello")

    def send(*_):
        if not a.guide:
            e.submit(entry.get())

    entry.bind("<Return>", send)
    btn(r, "Run", send, "#126854")
    status = label(root, "", 11, "#63ead2")
    info = label(root, "")
    metrics = label(root, "", 9, "#99baff")
    guide = Guide(e, voice, a.live, calibrate=True) if a.guide else None
    prompt = label(root, "", 11, "#63ead2") if guide else None
    if guide and a.live:
        visual_button = btn(row(), "Begin visual test", guide.begin_visual)
        visual_button.configure(state="disabled")
    if guide and a.live and secrets.randbits(1):
        flip()
    if guide and not a.live:
        controls = row()
        begin_button = btn(controls, "Begin 10 trials", guide.start_trials)
        bypass_button = btn(
            controls,
            "Continue without calibration",
            lambda: guide.start_trials(bypass=True),
            "#91510f",
        )
        btn(controls, "Arm replacement", guide.arm)
        cue = label(root, "MIC NOT READY", 12, "#63ead2")
    meter = label(root, "", 9, "#63ead2") if a.voice else None
    restart = False
    selected = a.mic
    if a.voice:
        devices = input_devices()
        if selected not in devices.values():
            devices[f"{selected} (unavailable)"] = selected
        inputs = row()
        picker = ttk.Combobox(inputs, values=list(devices), state="readonly", width=48)
        picker.set(next(k for k, value in devices.items() if value == selected))
        picker.pack(side="left")

        def retry():
            nonlocal restart, selected
            if voice.busy or not e.done.is_set():
                return
            selected = devices[picker.get()]
            restart = True

        retry_button = btn(inputs, "Retry Microphone", retry)
    result = Path("benchmarks/audit/summary.json")
    if result.exists():
        data = json.loads(result.read_text())
        label(
            root,
            "Replay • intent → first dispatch p50   "
            + "    ".join(f"{k} {v['p50']} ms" for k, v in data.items()),
            10,
            "#99baff",
        )
    closing = False

    def close():
        nonlocal closing
        if guide and not guide.request_close():
            voice.release()
            return
        closing = True
        e.pause()

    root.protocol("WM_DELETE_WINDOW", close)
    root.update()
    e.start()
    audio = asyncio.create_task(voice.safe(a.voice, a.mic, a.ptt)) if a.voice else None
    start = last = monotonic()
    fps = 0.0
    saved_version = 0
    saved = -1
    phase = 0
    recording: list[tuple[float, Image.Image]] = []
    try:
        while not closing:
            root.update()
            if closing:
                break
            if restart and not closing:
                restart = False
                if audio:
                    audio.cancel()
                    await asyncio.gather(audio, return_exceptions=True)
                voice.reset_input()
                if guide:
                    voice.practice = True
                    guide.last = voice.final_id
                audio = asyncio.create_task(voice.safe(a.voice, selected, a.ptt))
            if d.dirty:
                d.dirty = False
                draw()
                root.update_idletasks()
            t = monotonic()
            f = e.frame
            if t - last >= 1:
                fps = (
                    (len(e.capture_ticks) - 1)
                    / (e.capture_ticks[-1] - e.capture_ticks[0])
                    if len(e.capture_ticks) > 1 and t - e.capture_ticks[-1] < 1.5
                    else 0
                )
                last = t
            if f and f.id != saved:
                saved = f.id
                if (
                    a.record_smoke
                    and f.image.tobytes() == d.lab.render().tobytes()
                    and len(recording) < 350
                ):
                    recording.append((t, f.image))
                thumb = ImageTk.PhotoImage(f.image.resize((240, 110)))
                preview.configure(image=thumb)
                photos["preview"] = thumb
            age = round((t - f.at) * 1000) if f else -1
            if meter:
                retry_button.configure(
                    state="disabled" if voice.busy or not e.done.is_set() else "normal"
                )
                if guide:
                    cue.configure(
                        text=voice.mic_cue(guide.can_press()),
                        fg="#63ead2"
                        if voice.recording or guide.can_press()
                        else "#fac16c",
                    )
                    bypass_button.configure(
                        state="normal" if guide.can_start(bypass=True) else "disabled"
                    )
                    begin_button.configure(
                        state="normal" if guide.can_start() else "disabled",
                        text="Resume trials" if guide.rows else "Begin 10 trials",
                    )
                elif a.ptt:
                    hold.configure(
                        state="normal" if voice.state == "hold to talk" else "disabled"
                    )
                db = 20 * math.log10(max(1, voice.rms) / 32768)
                meter.configure(
                    text=f"{voice.device[:34]} | 16 kHz mono PCM16 | {db:.0f} dBFS {'#' * max(0, int((db + 80) / 5))} | peak {int(voice.peak)} {'CLIP' if voice.t.get('clipped') else ''}"
                    + "\n"
                    + f"Final: {voice.raw_final[:52]}   {voice.problem}"
                )
            if guide and prompt:
                if not a.live:
                    hold.configure(
                        state="normal"
                        if voice.held
                        or (voice.state == "hold to talk" and guide.can_press())
                        else "disabled"
                    )
                prompt.configure(text=guide.tick())
                if a.live:
                    visual_button.configure(
                        state="normal" if guide.ready else "disabled"
                    )
            stages = e.metrics()
            metrics.configure(
                text=f"Lab  |  {'ENABLED' if e.enabled else 'STOPPED'}  |  suppressed {e.count['suppressed']}  |  P50/P95 {percentile(e.samples, 0.5)} / {percentile(e.samples, 0.95)} ms"
                + "\n"
                + "   ".join(
                    f"{k} {stages[k]:.1f}"
                    for k in (
                        "grab",
                        "scheduler",
                        "model",
                        "validation",
                        "enqueue",
                        "verification",
                    )
                    if k in stages
                )
            )
            status.configure(
                text=f"{e.status}   /   intent {e.intent}   rev {e.version}   request {e.request or '–'}   frame {saved}   {age} ms   {fps:.1f} fps"
            )
            delta = (
                round(1000 * (e.times["dispatch"] - e.times["commit"]))
                if "dispatch" in e.times
                else "–"
            )
            info.configure(
                text=f"Mic {voice.state}  #{voice.uid}   {e.partial[:46]}\nInstruction   {e.text[:64]}\nCalls {e.count['calls']}    cancelled {e.count['cancelled']}    stale {e.count['stale']}    identical {e.count['identical']}    intent → latest dispatch {delta} ms\nDispatched   "
                + ", ".join(x[1] for x in list(e.dispatched)[-6:])
            )
            if (
                a.trace
                and e.done.is_set()
                and e.version != saved_version
                and e.status != "listening"
                and not voice.practice
                and "end" in e.times
            ):
                saved_version = e.version
                with open("live.jsonl", "a", encoding="utf8") as out:
                    print(
                        json.dumps(
                            dict(
                                mode=mode,
                                status=e.status,
                                times=e.times,
                                counts=e.count,
                                fps=fps,
                                stages=e.metrics(),
                                latency_ms={
                                    k: round(
                                        1000 * (e.times["first_dispatch"] - e.times[k]),
                                        3,
                                    )
                                    for k in ("speech_start", "speech_end", "commit")
                                    if k in e.times and "first_dispatch" in e.times
                                },
                                events=list(e.events)[-40:],
                            )
                        ),
                        file=out,
                    )
            if a.smoke:
                if t - start > 12:
                    raise TimeoutError(e.status)
                if phase == 0 and f and t - start > 0.6:
                    print(
                        "capture",
                        f.image.size,
                        "matching",
                        f.image.tobytes() == d.lab.render().tobytes(),
                    )
                    e.submit(
                        "click blue then type hello then scroll down then double click green"
                    )
                    phase = 1
                elif phase and e.done.is_set():
                    print(e.status, d.lab.history, dict(e.count), "capture FPS", fps)
                    assert f and f.image.size == (W, H)
                    assert e.status == "complete" and d.lab.history == [
                        "blue",
                        *"hello",
                        "scroll",
                        "green",
                        "green",
                    ]
                    if a.record_smoke:
                        if (
                            not recording
                            or recording[-1][1].tobytes() != d.lab.render().tobytes()
                        ):
                            await asyncio.sleep(0.02)
                            continue
                        durations = [
                            round((b[0] - a0[0]) * 1000)
                            for a0, b in zip(recording, recording[1:], strict=False)
                        ] + [50]
                        recording[0][1].save(
                            "smoke-audit.webp",
                            save_all=True,
                            append_images=[im for _, im in recording[1:]],
                            duration=durations,
                            lossless=True,
                            loop=0,
                        )
                    close()
            await asyncio.sleep(0.009)
    finally:
        if guide:
            guide.finish()
        if audio:
            audio.cancel()
            await asyncio.gather(audio, return_exceptions=True)
        await e.close()
        d.close()
        root.destroy()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for flag in ("live", "execute", "ptt", "smoke", "trace", "guide"):
        p.add_argument("--" + flag, action="store_true")
    p.add_argument("--voice")
    p.add_argument("--mic", type=int)
    p.add_argument("--budget", type=int, default=0)
    p.add_argument("--quality", type=int, default=80, choices=range(30, 96))
    p.add_argument("--fps", type=int, default=20, choices=range(1, 31))
    p.add_argument("--delay", type=float, default=0.45)
    p.add_argument("--record-smoke", action="store_true")
    args = p.parse_args()
    if args.guide and (not args.execute or args.smoke or args.live == bool(args.voice)):
        p.error("guide requires execute with either live or voice")
    if args.record_smoke and (
        not args.smoke or args.voice or Path("smoke-audit.webp").exists()
    ):
        p.error(
            "record only a fresh mock smoke run without audio, output smoke-audit.webp"
        )
    if args.live and args.guide and args.budget != 1:
        p.error("visual requires exactly --budget 1")
    if args.live and args.budget <= 0:
        p.error("live requires positive --budget")
    if args.smoke and (args.live or not args.execute):
        p.error("smoke requires --execute and mock")
    asyncio.run(app(args))
