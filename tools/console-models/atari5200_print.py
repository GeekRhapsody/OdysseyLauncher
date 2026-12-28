"""The Atari 5200 set's printing, for the console theme's Atari 5200 model (tools/console-models/atari5200.py).

Draws its atlas, its regions as atari5200_layout.py places them, each in millimetres as the model maps it: the console's vents (the front
panel's with the ramps at their front ends, the blocks beside the slot, the strip under the ports), drawn so that the smaller mipmaps even
them out; the brushed aluminium band, and the piece of it with the lettering pressed in and its coloured line; POWER ON/OFF; a port; the
power light's glow; the controller's aluminium strip and its keys; the cartridge's label (a made-up game, Odyssey, in the style of the
5200's own); and the swatches plain parts take their colour from.

POWER ON/OFF and the controller's keys are atari5200_lettering.svg, traced from public domain photographs; Atari's mark and name are
atari_logo.svg (Wikimedia Commons, public domain as a text logo); 5200 is drawn stroke by stroke over the flattened photographs. Run it with
the system Python (Pillow, NumPy, SciPy, ImageMagick):

    python tools/console-models/atari5200_print.py <out folder>

`fuji` draws Atari's mark plainly for the cards that print it small (atari800_print.py, xegs_print.py).
"""

import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atari5200_layout as L  # noqa: E402
from atari7800_print import graded, line, logo, margin, pressed  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
INKS = dict(start="green", pause="yellow", reset="red")
RAINBOW = ((0.0, (216, 128, 74)), (0.3, (200, 84, 62)), (0.48, (110, 78, 130)), (0.62, (66, 92, 156)), (0.8, (78, 146, 88)), (1.0, (164, 180, 84)))

# The lettering pressed into the band, where it stands: Atari's mark and name (left, right, foot, top), 5200's strokes and the coloured line.
MARK, NAME = (-168.1, -153.0, 116.0, 127.8), (-150.6, -129.9, 120.4, 127.7)
FIGURES = dict(foot=120.4, high=7.2, pen=1.15, places=((-123.8, 4.6), (-118.4, 4.2), (-113.6, 7.2), (-106.2, 7.2)))
BAR = (-149.4, -100.2, 116.0, 118.4)
SMALL = 0.56                                               # the controller's strip has it smaller


def fuji(reg, cx, cy, h, ink):
    """Atari's logo, h tall, its middle at (cx, cy): the middle bar, and the two outer bars flaring out at their feet."""
    t = h * 0.15
    reg.rect_(cx - t / 2, cy - h / 2, cx + t / 2, cy + h / 2, ink)
    for side in (-1, 1):
        x0 = cx + side * (t / 2 + h * 0.06)
        x1 = x0 + side * t
        foot0, foot1 = cx + side * h * 0.34, cx + side * h * 0.56
        reg.poly([(x0, cy - h / 2), (x1, cy - h / 2), (x1, cy - h * 0.05), (x1 + side * h * 0.06, cy + h * 0.2),
                  (foot1, cy + h / 2), (foot0, cy + h / 2), (x0 + side * h * 0.03, cy + h * 0.22),
                  (x0, cy - h * 0.02)], ink)



class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def box(self, x0, x1, y0, y1, colour):
        self.reg.draw.rectangle([*self.p(x0, y1), *self.p(x1, y0)], fill=colour)

    def mask(self):
        return Image.new("L", self.reg.img.size, 0)

    def ink(self, mask, colour):
        self.reg.img.paste(colour, (0, 0), mask)

    def word(self, name, colour, x=0.0, y=0.0):
        """One of the traced words, moved by (x, y): a letter's counter takes away from it."""
        mask = self.mask()
        for loop in L.outlines(name):
            one = self.mask()
            ImageDraw.Draw(one).polygon([self.p(x + u, y - v) for u, v in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.ink(mask, colour)


def row(view, first, pitch, width, count, y0, y1, colour):
    for k in range(count):
        view.box(first + k * pitch, first + k * pitch + width, y0, y1, colour)


def deck():
    """The slot's panel: a block of vents on each side of it, and the joint before the lid."""
    view, s = View("deck", C["case"]), L.SLOTS
    for first in s["first"]:
        row(view, first, s["pitch"], s["width"], s["count"], *L.PANEL, C["dark"])
    view.box(view.x0, view.x1, L.PANEL[1], L.LID, C["joint"])
    view.box(view.x0, view.x1, L.PANEL[0], L.PANEL[0] + 0.5, C["joint"])
    return view.reg


def vents():
    """The end of the front panel: its slots, ramping up to it at their front ends, and the joint before the POWER plate."""
    view, v = View("vents", C["case"]), L.VENTS
    row(view, v["first"], v["pitch"], v["width"], v["count"], v["y"][0], v["y"][1], C["dark"])
    for k in range(v["count"]):
        a = v["first"] + k * v["pitch"]
        view.reg.draw.polygon([view.p(a, v["y"][0]), view.p(a + v["width"], v["y"][0]), view.p(a + v["width"] / 2, v["ramp"])], fill=shade(C["case"], 0.16))
    view.box(view.x0, view.x1, v["y"][1], view.y1, C["joint"])
    return view.reg


def base():
    view, (first, pitch, width, count) = View("base", C["front"]), L.STRIP["vents"]
    (y0, z0, _), (y1, z1, _) = L.STRIP["top"], L.STRIP["foot"]
    low, high = (view.y1 * (z - z1) / (z0 - z1) for z in L.STRIP["z"])
    row(view, first, pitch, width, count, low, high, C["dark"])
    return view.reg


def brushed(view, half, y0, y1):
    """The aluminium, a sheet half to each side and from y0 to y1: its slow gradient, as photographed (dimmest at the left, brightest past the
    middle, a little lighter at the back), under its fine grain. Both are the same at each place whatever region it's drawn in."""
    w, h = view.reg.img.size
    grain = np.random.default_rng(52).normal(0.0, 1.0, 1600)
    up = np.linspace(view.y1, view.y0, h) * 6.0 % 1599
    rows = grain[up.astype(int)] * (1 - up % 1) + grain[up.astype(int) + 1] * (up % 1)
    along = np.linspace(view.x0, view.x1, w) / half
    across = np.linspace(view.y1, view.y0, h) - (y0 + y1) / 2
    sheen = 0.945 + 0.088 * np.cos(np.pi * (along[None, :] - 0.55) / 1.55) + 0.05 * across[:, None] / (y1 - y0)
    tone = (sheen * (1.0 + 0.02 * rows[:, None]))[..., None]
    view.reg.img = Image.fromarray(np.clip(np.ones((h, w, 3)) * C["silver"] * tone, 0, 255).astype(np.uint8)).convert("RGBA")
    view.reg.draw = ImageDraw.Draw(view.reg.img)


def figures(view, mask, at):
    """5200: a 5 and a 2 of straight strokes and arcs, and two rings."""
    arc = lambda cx, cy, rx, ry, a, b: [(cx + rx * np.cos(np.radians(t)), cy + ry * np.sin(np.radians(t))) for t in np.linspace(a, b, 24)]  # noqa: E731
    five = [(0.92, 1.0), (0.22, 1.0), (0.1, 0.56), *arc(0.46, 0.33, 0.54, 0.33, 125, -150)]
    two = [*arc(0.5, 0.7, 0.48, 0.3, 165, -30), (0.0, 0.0), (1.0, 0.0)]
    d, e, high = ImageDraw.Draw(mask), FIGURES["pen"] / 2, FIGURES["high"]
    pen = FIGURES["pen"] * abs(at(1.0, 0.0)[0] - at(0.0, 0.0)[0])
    for strokes, (x, w) in zip((five, two, arc(0.5, 0.5, 0.5, 0.5, 0, 360), arc(0.5, 0.5, 0.5, 0.5, 0, 360)), FIGURES["places"]):
        points = [at(x + e + u * (w - 2 * e), FIGURES["foot"] + e + v * (high - 2 * e)) for u, v in strokes]
        d.line(points, fill=255, width=round(pen), joint="curve")
        for u, v in points:
            d.ellipse([u - pen / 2, v - pen / 2, u + pen / 2, v + pen / 2], fill=255)


def lettering(view, k=1.0, x=0.0, y=0.0):
    """The mark, ATARI 5200 and the coloured line in its sunk frame, k their size on the band, moved to (x, y)."""
    at = lambda u, v: (x + u * k, y + v * k)  # noqa: E731
    mask = view.mask()
    for name, (x0, x1, y0, y1) in (("mark", MARK), ("name", NAME)):
        (a, b), (c, d) = at(x0, y0), at(x1, y1)
        logo(view, mask, name, a, c, b, d)
    figures(view, mask, lambda u, v: view.p(*at(u, v)))
    pressed(view, mask, 0.42)
    (a, b), (c, d) = at(BAR[0] - 0.9, BAR[2] - 0.9), at(BAR[1] + 0.9, BAR[3] + 0.7)
    view.box(a, c, b, d, shade(C["silver"], -0.4))
    view.box(a + 0.3 * k, c, b, b + 0.5 * k, shade(C["silver"], 0.5))
    (a, b), (c, d) = at(BAR[0], BAR[2]), at(BAR[1], BAR[3])
    line(view, a, c, (b + d) / 2, d - b, lambda u: graded(RAINBOW, (u - a) / (c - a)))


def band(name):
    view = View(name, C["silver"])
    brushed(view, L.END, *L.BAND)
    if name == "letters":
        lettering(view)
    return view.reg


def strip():
    """The controller's aluminium strip."""
    view = View("strip", C["silver"])
    brushed(view, view.x1, view.y0, view.y1)
    lettering(view, SMALL, 74.5, 2.6)
    return view.reg


def power():
    view = View("power", C["case"])
    (x0, x1, y0, y1) = L.POWER["key"]
    view.word("power", C["orange"], -(x0 + x1) / 2, -(y0 + y1) / 2)
    return view.reg


def port():
    """A port seen from in front: the plug's shell (modelled over it) round its fifteen pins."""
    view, s = View("port", C["dark"]), L.SHELL
    z = sum(L.PORTS["z"]) / 2
    view.reg.draw.polygon([view.p(u, z + v) for u, v in ((-s["bottom"] / 2, -s["h"] / 2), (s["bottom"] / 2, -s["h"] / 2), (s["top"] / 2, s["h"] / 2), (-s["top"] / 2, s["h"] / 2))], fill=(18, 18, 20))
    for count, up in ((8, 1.5), (7, -1.4)):
        for k in range(count):
            u = (k - (count - 1) / 2) * 2.8
            view.box(u - 0.4, u + 0.4, z + up - 0.4, z + up + 0.4, C["pin"])
    return view.reg


def glow():
    """The round window in the front panel with the red LED lit under it."""
    x0, y0, w, h = L.REGIONS["glow"]
    view = View("glow", C["window"])
    v, u = np.mgrid[0:h, 0:w]
    r = np.hypot((u + 0.5) / w - 0.5, (v + 0.5) / h - 0.5) * (view.x1 - view.x0) / L.LIGHT["r"]
    t = np.clip(1.35 * (1.0 - r), 0.0, 1.0)[..., None] ** 0.8
    tone = np.array((74, 22, 20)) * (1 - t) + np.array((255, 62, 44)) * t
    view.reg.img = Image.fromarray(tone.astype(np.uint8)).convert("RGBA")
    return view.reg


def key(n):
    view = View(f"key_{n}", C["key"])
    view.word("key_" + {"*": "star", "#": "hash"}.get(L.KEYS[n], L.KEYS[n]), C["yellow"])
    return view.reg


def button(name):
    view = View(name, C["gloss"])
    view.word(name, C[INKS[name]])
    return view.reg


def label():
    """The cartridge's label: the game's name over the coloured line and the blue band, its picture between silver sides."""
    view = View("label", (208, 213, 222))
    reg, blue, (w, h) = view.reg, (58, 106, 180), (view.x1 - view.x0, view.y1)
    reg.text("ODYSSEY", "arialbd.ttf", 13.0, w / 2, 11.0, blue)
    line(view, view.x0, view.x1, h - 19.8, 1.6, lambda u: graded(RAINBOW, (u - view.x0) / w))
    reg.rect_(0.0, 20.6, w, 29.4, blue)
    reg.text("SPACE ADVENTURE", "arialbd.ttf", 4.6, w / 2, 25.0, (255, 255, 255))
    for k in range(60):                                      # the sides fall away into shade towards the foot
        reg.rect_(0.0, 29.4 + (h - 29.4) * k / 60, w, 29.4 + (h - 29.4) * (k + 1) / 60, shade((206, 207, 210), -0.62 * max(0.0, 1.0 - abs(k - 34) / 22)))
    art = space((640, 480)).convert("RGB")
    ship(ImageDraw.Draw(art), 300, 190, 4.0, "#FFFFFF", "#FFB23C")
    x0, y0, x1, y1 = reg.box(w * 0.2, 29.4, w * 0.8, h)
    reg.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    regions = [deck(), vents(), base(), band("band"), band("letters"), power(), port(), strip(), glow(), label()]
    for reg in regions + [key(n) for n in range(len(L.KEYS))] + [button(name) for name in INKS]:
        reg.paste(image)
        margin(image, reg.rect, L.MARGIN)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "atari5200_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
