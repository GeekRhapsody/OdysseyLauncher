"""The Atari 7800 set's printing, for the console theme's Atari 7800 model (tools/console-models/atari7800.py).

Draws its atlas, its regions as atari7800_layout.py places them, each in millimetres as the model maps it: the brushed aluminium band
with its rainbow line, and the piece of it with the lettering pressed in (Atari's mark and name over 7800 PROSYSTEM); the four keys'
names; the joystick's plate (Atari's mark and name, and a rainbow line in its frame); the cartridge's label (a made-up game, Odyssey, in the
style of the 7800's own); and the swatches plain parts take their colour from.

The keys' names are atari7800_lettering.svg, traced from a public domain photograph of the console; Atari's mark and name are atari_logo.svg
(Wikimedia Commons, public domain as a text logo); 7800 PROSYSTEM is drawn stroke by stroke over the flattened photograph. Run it with the
system Python (Pillow, NumPy, SciPy, ImageMagick):

    python tools/console-models/atari7800_print.py <out folder>
"""

import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atari7800_layout as L  # noqa: E402
from gba_print import GLYPHS  # noqa: E402
from jaguar_print import part  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
LINE = ((-139.5, (232, 200, 84)), (-118.0, (228, 150, 52)), (-94.0, (226, 104, 44)), (-40.0, (222, 74, 44)), (-24.0, (206, 70, 62)), (-4.0, (150, 72, 124)),
        (24.0, (92, 76, 158)), (60.0, (72, 98, 176)), (92.0, (62, 134, 184)), (112.0, (74, 160, 142)), (139.5, (112, 184, 124)))   # the line's colours, along x
RAINBOW = ((0.0, (222, 178, 60)), (0.28, (206, 84, 52)), (0.5, (110, 70, 130)), (0.66, (56, 96, 170)), (0.84, (50, 150, 110)), (1.0, (150, 190, 80)))

# 7800 PROSYSTEM as it stands on the band: each letter's left and right edges, measured on the flattened photograph, tall or a small capital.
ROW = dict(foot=94.3, tall=5.75, small=4.15, line=0.86)
WORD = (("7", -103.4, -99.6, 1), ("8", -98.8, -94.7, 1), ("0", -93.9, -89.5, 1), ("0", -88.8, -84.3, 1), ("P", -82.4, -78.8, 1), ("R", -78.0, -74.3, 0),
        ("O", -73.8, -69.7, 0), ("S", -68.9, -65.3, 1), ("Y", -64.3, -60.3, 0), ("S", -60.1, -57.0, 0), ("T", -56.7, -53.5, 0), ("E", -52.7, -49.5, 0),
        ("M", -48.6, -44.2, 0))
OVAL = GLYPHS["O"][1][0]
DRAWN = {**{name: glyph[1] for name, glyph in GLYPHS.items()}, "0": [OVAL], "7": [[(0.0, 1.0), (1.0, 1.0), (0.3, 0.0)]],
         "8": [[(0.5 + 0.42 * (x - 0.5) * 2, 0.77 + 0.23 * (y - 0.5) * 2) for x, y in OVAL], [(x, 0.27 + 0.27 * (y - 0.5) * 2) for x, y in OVAL]],
         "Y": [[(0.0, 1.0), (0.5, 0.45), (1.0, 1.0)], [(0.5, 0.45), (0.5, 0.0)]], "M": [[(0.0, 0.0), (0.0, 1.0), (0.5, 0.1), (1.0, 1.0), (1.0, 0.0)]]}


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def mask(self):
        return Image.new("L", self.reg.img.size, 0)

    def ink(self, mask, colour):
        self.reg.img.paste(colour, (0, 0), mask)


def graded(stops, t):
    for (a, one), (b, two) in zip(stops, stops[1:]):
        if t <= b:
            k = max(0.0, (t - a) / (b - a))
            return tuple(round(p + (q - p) * k) for p, q in zip(one, two))
    return stops[-1][1]


def brushed(view):
    """The aluminium's fine grain, the same at each height whatever region it's drawn in."""
    w, h = view.reg.img.size
    grain = np.random.default_rng(78).normal(0.0, 1.0, 1200)
    up = np.linspace(view.y1, view.y0, h) * 8.0 % 1199
    rows = grain[up.astype(int)] * (1 - up % 1) + grain[up.astype(int) + 1] * (up % 1)
    tone = 1.0 + 0.022 * rows[:, None, None]
    view.reg.img = Image.fromarray(np.clip(np.ones((h, w, 3)) * C["silver"] * tone, 0, 255).astype(np.uint8)).convert("RGBA")
    view.reg.draw = ImageDraw.Draw(view.reg.img)


def pressed(view, mask, depth=0.34):
    """What is pressed into the metal: its own face a little darker, one edge catching the light and the other in shade."""
    on = np.asarray(mask, np.float32) / 255.0
    soft = gaussian_filter(on, 0.10 * view.reg.sx)
    down, right = np.gradient(soft)
    light = 1.0 - depth * on - np.clip(0.055 * view.reg.sx * (0.6 * right + 0.8 * down), -0.35, 0.35)
    lit = np.asarray(view.reg.img.convert("RGB"), np.float32) * light[..., None]
    view.reg.img.paste(Image.fromarray(np.clip(lit, 0, 255).astype(np.uint8)), (0, 0))


def logo(view, mask, name, x0, x1, y0, y1):
    """Atari's mark or its name, into a mask, filling a box."""
    (a, b), (c, d) = view.p(x0, y1), view.p(x1, y0)
    drawn = part("atari_logo.svg", name, 600)
    drawn = drawn if drawn.mode == "L" else drawn.getchannel("A")
    drawn = drawn.crop(drawn.getbbox())
    mask.paste(drawn.resize((round(c - a), round(d - b)), Image.LANCZOS), (round(a), round(b)))


def line(view, from_x, to_x, y, width, colour_at):
    """A level line of changing colour."""
    (a, b), (c, d) = view.p(from_x, y + width / 2), view.p(to_x, y - width / 2)
    for px in range(max(0, round(a)), min(view.reg.img.width, round(c))):
        x = from_x + (to_x - from_x) * (px - a) / (c - a)
        view.reg.draw.line([(px, b), (px, d)], fill=colour_at(x))


def band(name):
    view = View(name, C["silver"])
    brushed(view)
    line(view, view.x0, view.x1, L.LINE["y"], L.LINE["width"], lambda x: graded(LINE, x))
    if name == "letters":
        mask = view.mask()
        logo(view, mask, "mark", -103.5, -94.2, 103.7, 110.3)
        logo(view, mask, "name", -93.4, -74.5, 103.7, 110.3)
        d, pen = ImageDraw.Draw(mask), ROW["line"] * view.reg.sx
        for ch, x0, x1, tall in WORD:
            high = ROW["tall" if tall else "small"]
            e = ROW["line"] / 2
            for path in DRAWN[ch]:
                points = [view.p(x0 + e + u * (x1 - x0 - 2 * e), ROW["foot"] + e + v * (high - 2 * e)) for u, v in path]
                d.line(points, fill=255, width=round(pen), joint="curve")
                for x, y in points:
                    d.ellipse([x - pen / 2, y - pen / 2, x + pen / 2, y + pen / 2], fill=255)
        pressed(view, mask)
    return view.reg


def key(name):
    view = View(name, C["gloss"])
    middle, mask = ((view.x0 + view.x1) / 2, (view.y0 + view.y1) / 2), view.mask()
    for loop in L.outlines(name):                             # a letter's counter takes away from it
        one = view.mask()
        ImageDraw.Draw(one).polygon([view.p(middle[0] + x, middle[1] - y) for x, y in loop], fill=255)
        mask = ImageChops.difference(mask, one)
    view.ink(mask, C["ink"])
    return view.reg


def plate():
    """The joystick's plate, its front end at the left."""
    view = View("plate", C["silver"])
    brushed(view)
    mask = view.mask()
    logo(view, mask, "mark", 20.5, 31.0, 0.6, 8.6)
    logo(view, mask, "name", 34.0, 58.5, 0.6, 8.6)
    pressed(view, mask)
    frame = [view.p(20.0, -4.6), view.p(66.0, -7.6)]
    view.reg.draw.rectangle([*frame[0], *frame[1]], outline=shade(C["silver"], 0.2), width=round(0.35 * view.reg.sx))
    line(view, 20.6, 65.4, -6.1, 2.2, lambda x: graded(RAINBOW, (x - 20.6) / 44.8))
    return view.reg


def label():
    view = View("label", (234, 234, 232))
    reg = view.reg
    reg.rect_(0.0, 0.0, 66.0, 1.6, (206, 44, 40))
    reg.text("ODYSSEY", "arialbd.ttf", 7.4, 4.0, 8.4, (24, 24, 28), anchor="lm")
    reg.text("ATARI 7800 ProSystem", "arial.ttf", 4.0, 4.0, 15.6, (40, 40, 46), anchor="lm")
    return reg


def margin(image, rect, wide=5):
    """Carries a region's edges out round it, so nothing beside it shows in the smaller mipmaps."""
    x, y, w, h = rect
    for k in range(wide):
        x, y, w, h = x - 1, y - 1, w + 2, h + 2
        for source, place in (((x + 1, y + 1, x + 2, y + h - 1), (x, y + 1)), ((x + w - 2, y + 1, x + w - 1, y + h - 1), (x + w - 1, y + 1)),
                              ((x, y + 1, x + w, y + 2), (x, y)), ((x, y + h - 2, x + w, y + h - 1), (x, y + h - 1))):
            image.paste(image.crop(source), place)


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for reg in [band("band"), band("letters"), plate(), label()] + [key(name) for name in L.KEYS]:
        reg.paste(image)
        margin(image, reg.rect)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "atari7800_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
