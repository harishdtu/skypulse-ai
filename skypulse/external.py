"""Opt-in foreground Notepad smoke. Only a fresh throwaway document is accepted."""

import ctypes as c
import os
import subprocess
import tempfile
import time
from ctypes import wintypes as w
from dataclasses import dataclass
from pathlib import Path

from PIL import ImageChops, ImageGrab


@dataclass(frozen=True)
class Window:
    root: int
    edit: int
    pid: int
    box: tuple[int, int, int, int]
    dpi: int
    title: str


def guard(original, current, foreground, escape, age):
    if (
        escape
        or foreground != original.root
        or original != current
        or not 0 <= age < 0.35
    ):
        raise PermissionError("Escape, stale frame or changed target")


def inside(state):
    x, y, r, b = state.box
    if state.dpi <= 0 or r - x < 300 or b - y < 90:
        raise PermissionError("small edit area")
    return round(36 * state.dpi / 96), round(18 * state.dpi / 96)


def run():
    u = c.windll.user32
    k = c.windll.kernel32
    u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
    k.OpenProcess.restype = w.HANDLE
    u.GetForegroundWindow.restype = w.HWND
    u.GetWindow.restype = w.HWND
    u.GetAncestor.restype = w.HWND

    class GUI(c.Structure):
        _fields_ = [
            ("size", w.DWORD),
            ("flags", w.DWORD),
            ("active", w.HWND),
            ("focus", w.HWND),
            ("capture", w.HWND),
            ("menu", w.HWND),
            ("move", w.HWND),
            ("caret", w.HWND),
            ("rect", w.RECT),
        ]

    with tempfile.NamedTemporaryFile(
        prefix="SkyPulse-", suffix=".txt", delete=False
    ) as file:
        path = Path(file.name)
    subprocess.Popen(
        [str(Path(os.environ["SystemRoot"]) / "System32/notepad.exe"), str(path)]
    )

    def snapshot():
        h = u.GetForegroundWindow()
        title = c.create_unicode_buffer(512)
        u.GetWindowTextW(h, title, 512)
        if path.stem not in title.value:
            raise PermissionError("fresh Notepad document is not foreground")
        pid = w.DWORD()
        thread = u.GetWindowThreadProcessId(h, c.byref(pid))
        info = GUI()
        info.size = c.sizeof(info)
        if not u.GetGUIThreadInfo(thread, c.byref(info)) or not info.focus:
            raise PermissionError("no focus")
        edit = info.focus
        cls = c.create_unicode_buffer(128)
        u.GetClassNameW(edit, cls, 128)
        if u.GetAncestor(edit, 2) != h or cls.value.lower() not in {
            "edit",
            "richeditd2dpt",
            "richedit50w",
            "richeditd2d",
        }:
            raise PermissionError("unsupported focused editor " + cls.value)
        proc = k.OpenProcess(0x1000, False, pid)
        if not proc:
            raise PermissionError("process")
        buf = c.create_unicode_buffer(2048)
        try:
            if not k.QueryFullProcessImageNameW(
                c.c_void_p(proc), 0, buf, c.byref(w.DWORD(2048))
            ):
                raise PermissionError("path")
        finally:
            k.CloseHandle(c.c_void_p(proc))
        exe = Path(buf.value)
        if exe.name.lower() != "notepad.exe" or not any(
            exe.is_relative_to(p)
            for p in [
                Path(os.environ["SystemRoot"]),
                Path(os.environ["ProgramFiles"]) / "WindowsApps",
            ]
        ):
            raise PermissionError("unsupported executable")
        rect = w.RECT()
        if not u.GetClientRect(edit, c.byref(rect)):
            raise PermissionError
        u.MapWindowPoints(edit, 0, c.byref(rect), 2)
        return Window(
            h,
            edit,
            pid.value,
            (rect.left, rect.top, rect.right, rect.bottom),
            u.GetDpiForWindow(h),
            title.value.lstrip("* "),
        )

    print("Keep the new Notepad window foreground. Hold Esc to abort.")
    for _ in range(80):
        if u.GetAsyncKeyState(27) & 0x8000:
            raise InterruptedError
        try:
            state = snapshot()
            break
        except PermissionError:
            time.sleep(0.1)
    else:
        raise PermissionError("New Notepad tab unavailable or unsupported editor")
    time.sleep(0.5)
    state = snapshot()
    x, y = inside(state)

    def capture():
        left, top, r, b = state.box
        return ImageGrab.grab(
            bbox=(left, top, min(r, left + 360), min(b, top + 90)), all_screens=True
        )

    before = capture()
    t = time.monotonic()
    second = capture()
    if ImageChops.difference(before, second).getbbox():
        raise PermissionError("edit area changed")

    def post(msg, key, pt=0):
        guard(
            state,
            snapshot(),
            u.GetForegroundWindow(),
            u.GetAsyncKeyState(27) & 0x8000,
            time.monotonic() - t,
        )
        if not u.PostMessageW(state.edit, msg, key, pt):
            raise OSError

    post(513, 1, x + (y << 16))
    post(514, 0, x + (y << 16))
    for ch in "hello":
        post(258, ord(ch))
    time.sleep(0.4)
    end = snapshot()
    if (state.edit, state.box, state.pid, state.dpi) != (
        end.edit,
        end.box,
        end.pid,
        end.dpi,
    ):
        raise PermissionError("changed during verification")
    changed = ImageChops.difference(before, capture()).getbbox()
    if not changed or changed[2] - changed[0] < 12:
        raise RuntimeError("no verified visible text change")
    print(
        "PASS Notepad mouse and character messages, visible pixel change",
        changed,
        "DPI",
        state.dpi,
    )
    print("Close the temporary tab without saving.")


if __name__ == "__main__":
    run()
