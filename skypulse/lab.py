import re

from PIL import Image, ImageDraw, ImageFont

W, H = 480, 220
LABEL_FONT = ImageFont.load_default(size=17)
COLORS = {"blue": "#2463eb", "green": "#058659", "next": "#8651ce"}


def point(x: float, y: float):
    if not (0 <= x < 1 and 0 <= y < 1):
        raise ValueError("bounds")
    return int(x * W), int(y * H)


class Lab:
    rendered: Image.Image

    def __init__(self):
        self.flip = False
        self.history: list[str] = []
        self.value = ""
        self.page = 0
        self.offset = 0
        self.selected = False

    def boxes(self):
        names = ["blue", "green", "next"]
        if self.flip:
            names.reverse()
        return {n: (20 + 154 * i, 55, 150 + 154 * i, 115) for i, n in enumerate(names)}

    def target(self, x, y):
        for name, (a, b, c, d) in self.boxes().items():
            if a + 3 <= x <= c - 3 and b + 3 <= y <= d - 3:
                return name
        return None

    def record(self, event):
        self.history = (self.history + [event])[-64:]

    def click(self, x, y):
        n = self.target(x, y)
        if n:
            if n == "next":
                self.page += 1
            self.record(n)

    def key(self, k):
        if k == "select":
            self.selected = True
        elif k == "clear":
            self.value = ""
            self.selected = False
        elif re.fullmatch("[a-z0-9 ]", k):
            self.value = (("" if self.selected else self.value) + k)[-36:]
            self.selected = False
        else:
            return
        self.record(k)

    def wheel(self, n):
        self.offset += n
        self.record("scroll")

    def render(self):
        key = (
            self.page,
            self.flip,
            self.value,
            self.selected,
            self.offset,
            tuple(self.history[-1:]),
        )
        if getattr(self, "render_key", None) == key:
            return self.rendered
        im = Image.new("RGB", (W, H), "#13243a")
        d = ImageDraw.Draw(im)
        font = LABEL_FONT

        def label(x, y, s):
            d.text((x, y), s, font=font, fill="white")

        label(
            20,
            15,
            f"Workspace   /   Page {self.page}    •    Last: {self.history[-1:]}",
        )
        for name, box in self.boxes().items():
            d.rectangle(box, fill=COLORS[name])
            label(box[0] + 35, 75, name.title())
        d.rectangle((20, 130, 458, 164), fill="#245285" if self.selected else "#081425")
        label(28, 137, self.value or "Demo text field")
        label(
            20,
            180,
            f"Scroll position   {self.offset}     "
            + ("Target visible" if self.offset >= 1 else "Scroll down for target"),
        )
        self.render_key, self.rendered = key, im
        return im
