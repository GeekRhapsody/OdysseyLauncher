"""The Odyssey² set's printing, for the console theme's Odyssey² model (tools/console-models/odyssey2.py).

Draws its atlas, its regions as odyssey2_layout.py places them, each in millimetres as the model maps it: the keyboard's panel from above (its
three boxes, the 48 keys and their legends, SPACE and its stripes); the slot's panel up the slope (its frame, its stripes, MAGNAVOX, POWER);
ODYSSEY² MICROPROCESSOR on the silver; the back's vents and the bay under them; a joystick's plate; the cartridge's label (a made-up game,
Odyssey, in the style of the Odyssey²'s own); and the swatches plain parts take their colour from.

The words and the keys' legends are odyssey2_lettering.svg, traced from public domain photographs. Run it with the system Python (Pillow,
NumPy, SciPy, ImageMagick):

    python tools/console-models/odyssey2_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import odyssey2_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
FINE, BETWEEN = (206, 206, 202), (40, 40, 42)                # the fine stripes, and the black between them: softer than they are, or they crawl when small
WORDS = dict(numeric="print", alpha="print", function="red", input="red", reset="red")


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def box(self, x0, x1, y0, y1, colour, r=0.0):
        self.reg.draw.rounded_rectangle([*self.p(x0, y1), *self.p(x1, y0)], radius=r * self.reg.sx, fill=colour)

    def word(self, name, colour, x=0.0, y=0.0):
        """One of the traced words, moved by (x, y): a letter's counter takes away from it."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):
            one = Image.new("L", self.reg.img.size, 0)
            ImageDraw.Draw(one).polygon([self.p(x + u, y - v) for u, v in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(colour, (0, 0), mask)


def ringed(view, x0, x1, y0, y1, r, face, ring):
    """A key: its patch, the black gap round it and its ring."""
    a, b = L.GAP + L.LINE, L.GAP
    view.box(x0 - a, x1 + a, y0 - a, y1 + a, ring, r + a)
    view.box(x0 - b, x1 + b, y0 - b, y1 + b, C["panel"], r + b)
    view.box(x0, x1, y0, y1, face, r)


def frame(view, x0, x1, y0, y1, r, wide):
    view.box(x0 - wide / 2, x1 + wide / 2, y0 - wide / 2, y1 + wide / 2, C["print"], r + wide / 2)
    view.box(x0 + wide / 2, x1 - wide / 2, y0 + wide / 2, y1 - wide / 2, C["panel"], r - wide / 2)


def keys():
    """The keyboard's panel."""
    view = View("keys", C["panel"])
    for b in L.BOXES:
        frame(view, *b["x"], *b["y"], 4.0, 1.15)
        for x0, x1 in b["gaps"]:
            view.box(x0, x1, b["y"][1] - 1.0, b["y"][1] + 1.0, C["panel"])
    for name, colour in WORDS.items():
        view.word(name, C[colour])
    w, h, r = L.KEY
    for row, (x, y, legends) in enumerate(L.ROWS):
        for k, legend in enumerate(legends):
            u, red = x + k * L.U, legend == "reset"
            ringed(view, u - w / 2, u + w / 2, y - h / 2, y + h / 2, r, C["power"] if red else C["key"], C["red"] if row == 1 and not red else C["print"])
            view.word("key_" + legend, C["ink"], u, y)
    ringed(view, *L.SPACE["x"], *L.SPACE["y"], 1.6, C["key"], C["red"])
    view.word("space", C["ink"])
    s = L.STRIPES
    for (a, b), way in ((s["left"], 1), (s["right"], -1)):
        near, far, thick = (b, a, 1.9) if way > 0 else (a, b, 1.9)       # widest beside SPACE, five wide ones, then fine
        x = near
        view.box(a, b, *s["y"], BETWEEN)
        while (x - far) * way > 0.4:
            view.box(*sorted((x, x - way * thick)), *s["y"], FINE)
            x -= way * (thick + 0.55 if thick > 0.6 else s["pitch"])
            thick = max(0.52, thick - 0.26)
    return view.reg


def bars(view, x, t, grow):
    """Upright stripes, thin at one end and thickening to the other (grow 1: to the right)."""
    a, b = x
    far, near = (a, b) if grow > 0 else (b, a)
    at, thick = near, 1.75
    view.box(a, b, *t, BETWEEN)
    while (at - far) * grow > 0.3:
        view.box(*sorted((at, at - grow * thick)), *t, FINE)
        at -= grow * max(1.16, thick + 0.42)
        thick = max(0.42, thick - 0.17)


def slot():
    """The slot's panel, up the slope."""
    view = View("slot", C["panel"])
    for e, colour in ((0.62, C["print"]), (-0.62, C["panel"])):          # its frame, whose right side leans in
        (a0, a1), (b0, b1), low, high, r = L.PANEL["frame"]
        mask = Image.new("L", view.reg.img.size, 0)
        d, rr = ImageDraw.Draw(mask), r + e
        corners = [(a0 - e, low - e), (a1 + e, low - e), (b1 + e, high + e), (b0 - e, high + e)]
        middles = [(x + (rr if x < 0 else -rr), y + (rr if y < 30 else -rr)) for x, y in corners]
        for (x, y) in middles:
            d.ellipse([*view.p(x - rr, y + rr), *view.p(x + rr, y - rr)], fill=255)
        ring = []
        for (p, q) in zip(middles, middles[1:] + middles[:1]):
            n = (q[1] - p[1], p[0] - q[0])
            size = math.hypot(*n)
            ring += [(p[0] + n[0] / size * rr, p[1] + n[1] / size * rr), (q[0] + n[0] / size * rr, q[1] + n[1] / size * rr)]
        d.polygon([view.p(*p) for p in ring], fill=255)
        view.reg.img.paste(colour, (0, 0), mask)
    for b in L.BARS:
        bars(view, b["x"], b["t"], b["grow"])
    view.word("magnavox", C["print"], 0.0, -L.WORDS)
    view.word("power", C["red"], 0.0, -L.WORDS)
    (x, t), (w, h) = L.POWER["at"], L.POWER["foot"]
    view.box(x - w / 2 - 0.8, x + w / 2 + 0.8, t - h / 2 - 0.8, t + h / 2 + 0.8, C["dark"], 1.0)
    return view.reg


def name():
    """ODYSSEY² MICROPROCESSOR on the silver."""
    view = View("name", C["silver"])
    view.word("odyssey", C["ink"])
    view.word("microprocessor", C["ink"])
    view.word("two", C["red"])
    return view.reg


def vents():
    view, v = View("vents", C["black"]), L.VENTS
    for k in range(v["count"]):
        x = v["first"] + k * v["pitch"]
        view.box(x - v["width"] / 2, x + v["width"] / 2, *v["z"], C["dark"], 0.8)
    return view.reg


def bay():
    """The bay at the back: the two joystick ports and the power supply's jack, as they are looked at from behind (x still the console's)."""
    view, b = View("bay", C["under"]), L.BAY
    (x0, x1), top = b["x"], L.VIEWS["bay"][3] - 1.0
    view.box(x0, x1, -4.0, top, shade(C["under"], -0.35), 2.0)
    view.box(x0, x1, top - 3.0, top, C["dark"], 1.0)
    for x in b["ports"]:
        view.box(x - 10.5, x + 10.5, top - 15.0, top - 0.5, C["dark"], 0.6)
        view.box(x - 8.8, x + 8.8, top - 10.5, top - 1.5, shade(C["under"], -0.2), 2.4)
        for row, (count, up) in enumerate(((5, 4.2), (4, 7.4))):
            for k in range(count):
                u = x + (k - (count - 1) / 2) * 2.77
                view.box(u - 0.4, u + 0.4, top - up - 0.4, top - up + 0.4, C["pin"])
    view.box(b["jack"] - 5.0, b["jack"] + 5.0, top - 14.0, top - 0.5, C["dark"], 4.8)
    view.box(b["jack"] - 2.6, b["jack"] + 2.6, top - 7.4, top - 2.2, C["pin"], 2.6)
    view.box(b["jack"] - 1.7, b["jack"] + 1.7, top - 6.5, top - 3.1, C["dark"], 1.7)
    return view.reg


def plate():
    """A joystick's plate from above: the ribs in front and behind, the square's joint, ACTION and its button."""
    view = View("plate", C["plate"])
    x0, x1, y0, y1 = L.STICK["square"]
    groove, light = shade(C["plate"], -0.42), shade(C["plate"], 0.14)
    half, deep, _ = L.STICK["plate"]
    a0, a1, b0, b1 = L.STICK["action"]
    view.box(a0, a1, b0, view.y1, C["action"])
    for (low, high), right in (((-deep + 2.4, y0 - 1.5), half - 2.4), ((y1 + 3.6, deep - 2.0), half - 2.4)):
        for k in range(8):
            y = low + (high - low) * k / 7
            left = -half + 2.4 if y < 0 else a1 + 1.4
            view.box(left, right, y - 0.32, y + 0.32, groove)
            view.box(left, right, y - 0.72, y - 0.32, light)
            if y > 0:
                view.box(a0 + 2.4, a1 - 1.0, y - 0.3, y + 0.3, shade(C["action"], -0.3))
    for a, b, c, d in ((x0, x1, y0 - 0.4, y0 + 0.4), (x0, x1, y1 - 0.4, y1 + 0.4), (x0 - 0.4, x0 + 0.4, y0, y1), (x1 - 0.4, x1 + 0.4, y0, y1), (a1 - 0.35, a1 + 0.35, b0, b1), (a0, a1, b0 - 0.4, b0 + 0.4)):
        view.box(a, b, c, d, groove)
    view.reg.text("ACTION", "arial.ttf", 4.0, (a0 + a1) / 2 + 0.6 - view.x0, view.y1 - (b0 + b1) / 2 + 1.0, shade(C["action"], -0.62))
    return view.reg


def label():
    """The cartridge's front: the game's name and what to press for it, over the black."""
    view = View("label", C["cart"])
    reg, w = view.reg, view.x1 - view.x0
    reg.text("ODYSSEY", "bahnschrift.ttf", 10.0, w / 2 - 5.0, 9.0, C["print"])
    reg.text("25", "bahnschrift.ttf", 11.5, w - 9.0, 8.8, C["power"])
    reg.rect_(5.0, 16.4, 13.0, 19.8, C["power"], r=0.9)
    reg.text("+", "arialbd.ttf", 3.6, 15.6, 18.0, C["print"])
    reg.rect_(18.2, 16.4, 26.2, 19.8, C["key"], r=0.9)
    reg.text("1", "arial.ttf", 3.0, 22.2, 18.1, C["ink"])
    reg.rect_(w / 2 - 0.5, 15.8, w / 2 + 0.5, 32.0, C["print"])
    for k, line in enumerate(("Space", "adventure")):
        reg.text(line, "arial.ttf", 3.8, 5.0, 23.8 + 4.4 * k, C["print"], anchor="lm")
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["black"])
    for reg in (keys(), slot(), name(), vents(), bay(), plate(), label()):
        reg.paste(image)
        margin(image, reg.rect, L.MARGIN)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "odyssey2_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
