import asyncio
import ctypes as c
from ctypes import wintypes

from PIL import ImageGrab

from .lab import H, Lab, W, point


def expected(lab, a):
    # Verify against events received at the target, independent of enqueue success.
    if a.kind in ("click", "double"):
        return [a.arg] * (2 if a.kind == "double" else 1)
    if a.kind == "scroll":
        return ["scroll"]
    if a.kind == "type":
        return list(a.arg)
    return [a.arg]


class Replay:
    def __init__(self):
        self.lab = Lab()
        self.received = 0

    async def grab(self):
        return self.lab.render(), (0, 0)

    def dispatch(self, a):
        events = expected(self.lab, a)
        before = self.received
        if a.kind in ("click", "double"):
            for _ in events:
                self.lab.click(*point(a.x, a.y))
        elif a.kind == "scroll":
            self.lab.wheel(1 if a.arg == "down" else -1)
        else:
            for k in events:
                self.lab.key(k)
        self.received += len(events)
        return lambda: (
            self.received == before + len(events)
            and self.lab.history[-len(events) :] == events
        )


class Desktop(Replay):
    def __init__(self, canvas, draw):
        super().__init__()
        self.canvas = canvas
        self.draw = draw
        self.dirty = False
        self.h = c.c_void_p(canvas.winfo_id())
        self.user = c.windll.user32
        ptr = c.c_void_p
        self.user.GetAncestor.restype = ptr
        self.user.GetForegroundWindow.restype = ptr
        word = c.c_ssize_t
        proc = c.WINFUNCTYPE(word, ptr, c.c_uint, c.c_size_t, word)
        self.user.CallWindowProcW.argtypes = [ptr, ptr, c.c_uint, c.c_size_t, word]
        self.user.CallWindowProcW.restype = word
        self.user.SetWindowLongPtrW.restype = ptr
        self.callback = proc(self.handle)
        self.old = self.user.SetWindowLongPtrW(self.h, -4, self.callback)
        if not self.old:
            raise OSError

    def handle(self, h, m, w, lparam):
        if m == 513:
            self.lab.click(lparam & 65535, (lparam >> 16) & 65535)
        elif m == 522:
            self.lab.wheel(1 if c.c_short(w >> 16).value < 0 else -1)
        elif m == 258 and w in (1, 8):
            self.lab.key("select" if w == 1 else "clear")
        elif m == 258 and w < 128:
            self.lab.key(chr(w))
        else:
            return self.user.CallWindowProcW(self.old, h, m, w, lparam)
        self.received += 1
        self.dirty = True
        return 0

    def close(self):
        self.user.SetWindowLongPtrW(self.h, -4, c.c_void_p(self.old))

    def identity(self):
        root = self.user.GetAncestor(self.h, 2)
        if (
            not self.canvas.winfo_viewable()
            or not root
            or not self.user.IsWindow(self.h)
            or self.user.GetForegroundWindow() != root
            or self.canvas.winfo_id() != self.h.value
        ):
            raise PermissionError
        rect = wintypes.RECT()
        dpi = self.user.GetDpiForWindow(self.h)
        if (
            not dpi
            or not self.user.GetClientRect(self.h, c.byref(rect))
            or (rect.right, rect.bottom) != (W, H)
            or (self.canvas.winfo_width(), self.canvas.winfo_height()) != (W, H)
        ):
            raise PermissionError
        return (
            root,
            self.h.value,
            dpi,
            self.canvas.winfo_width(),
            self.canvas.winfo_height(),
            self.origin(),
        )

    def origin(self):
        origin = wintypes.POINT()
        if not self.user.ClientToScreen(self.h, c.byref(origin)):
            raise PermissionError
        return origin.x, origin.y

    async def grab(self):
        x, y = self.origin()
        image = await asyncio.to_thread(
            ImageGrab.grab, bbox=(x, y, x + W, y + H), all_screens=True
        )
        self.last_origin = (x, y)
        return image, (x, y)

    def dispatch(self, a):
        if self.origin() != self.last_origin or not self.canvas.winfo_viewable():
            raise PermissionError
        events = expected(self.lab, a)
        before = self.received

        def post(m, w, lparam=0):
            if not self.user.PostMessageW(self.h, m, w, lparam):
                raise OSError

        if a.kind in ("click", "double"):
            x, y = point(a.x, a.y)
            for _ in events:
                post(513, 1, x + (y << 16))
                post(514, 0, x + (y << 16))
        elif a.kind == "scroll":
            post(522, (-120 if a.arg == "down" else 120) << 16)
        elif a.kind == "shortcut":
            post(258, 1 if a.arg == "select" else 8)
        else:
            for char in a.arg:
                post(258, ord(char))
        return lambda: (
            self.received == before + len(events)
            and self.lab.history[-len(events) :] == events
        )
