"""The PC-FX card's printing (pcfx_print.png), for the console theme's PC-FX model (pcfx.py).

One image, laid out as pcfx_layout.REGIONS says, each region in the millimetres the model maps it in: a side (the ribbed band, the panel's vents
and dots, the grooves behind it; both sides are the same), the front strip's three modules (NEC and PC-FX, the badge, POWER and BUSY; the
expansion door; the controller ports), Compact Disc's mark on the pillar, the cap's vents, the back, the gamepad's face, the drive's deck, a CD
(Odyssey, a made-up game) and the swatches plain parts take their colour from.

What is a pixel wide or less in the grid (the joints, the vents, the ribs) is drawn here, so that the mipmaps even it out. The words and the badge
are pcfx_lettering.svg, traced from Evan-Amos's public domain photographs. Run it with the system Python (Pillow):

    python tools/console-models/pcfx_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcfx_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from cd32_print import curved  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
CASE, DARK = C["case"], C["dark"]


def tone(k, colour=CASE):
    return tuple(min(255, round(v * k)) for v in colour)


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground=CASE):
        self.name = name
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def poly(self, points, colour):
        self.reg.draw.polygon([self.p(*q) for q in points], fill=colour)

    def box(self, x0, x1, y0, y1, colour):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], colour)

    def disc(self, x, y, r, colour):
        self.reg.circle(x - self.x0, self.y1 - y, r, colour)

    def ring(self, x, y, r, colour, width):
        self.reg.circle(x - self.x0, self.y1 - y, r, None, outline=colour, width=width)

    def line(self, points, colour, width):
        self.reg.line([(x - self.x0, self.y1 - y) for x, y in points], colour, width)

    def pill(self, x, y, w, h, colour):
        r = h / 2
        self.box(x - w / 2 + r, x + w / 2 - r, y - r, y + r, colour)
        for way in (-1, 1):
            self.disc(x + way * (w / 2 - r), y, r, colour)

    def word(self, name, colour, place=lambda x, y: (x, y)):
        """One of the traced words, or a part of the badge: a letter's counter takes away from it."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*place(u, -v)) for u, v in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(colour, (0, 0), mask)

    def moulded(self, name, place=lambda x, y: (x, y), lift=0.16):
        """A word that stands out of the plastic: lit along its top, shaded along its foot."""
        self.word(name, tone(0.64), lambda x, y: tuple(a + b for a, b in zip(place(x, y), (lift, -lift))))
        self.word(name, tone(1.06), place)


# ---- The console -----------------------------------------------------------------------------------------------------------------

def dot(v, x, y, size=1.9):
    """One of the small square dots: a shallow hole, its top edge in shade."""
    h = size / 2
    v.box(x - h, x + h, y - h, y + h, tone(0.56))
    v.box(x - h, x + h, y + h * 0.3, y + h, tone(0.40))


def cut(v, x0, x1, y0, y1, ends="none"):
    """A vent: dark, its foot or its outer end sloping up into the case (ends: which: left, right, up or down)."""
    steps = 6
    along = {"left": (x0, 1, 0), "right": (x1, -1, 0), "up": (y1, -1, 1), "down": (y0, 1, 1)}.get(ends)
    v.box(x0, x1, y0, y1, C["slot"])
    if not along:
        return
    start, way, upright = along
    for k in range(steps):
        a, b = sorted((start + way * 5.0 * k / steps, start + way * 5.0 * (k + 1) / steps))
        shade = tone(0.92 - 0.66 * k / steps)
        v.box(*((x0, x1, a, b) if upright else (a, b, y0, y1)), shade)


def side():
    """A side, y across and z up: both sides take it."""
    v = View("side")
    low, high = L.RIBS
    v.box(v.x0, v.x1, high, v.y1, tone(0.58))                             # the gap under the cap
    ribs = range(int((L.SEAMS[1] - L.SEAMS[0]) / 1.62))
    v.box(*L.SEAMS, low, high, tone(0.93))
    for k in ribs:
        y = L.SEAMS[0] + 0.8 + 1.62 * k
        v.box(y, y + 0.62, low + 0.5, high, tone(0.82))
    v.box(*L.SEAMS, low - 0.5, low, tone(0.86))
    for y in L.SEAMS:
        v.box(y - 0.4, y + 0.4, 0.0, high, tone(0.66))
    p = L.PANEL
    for d in (0.2, 1.2, 2.2):                                             # the steps round the panel
        a, b, c, e = L.MIDDLE - p["half"] + d, L.MIDDLE + p["half"] - d, p["z"][0] + d, p["z"][1] - d
        v.line([(a, c), (b, c), (b, e), (a, e), (a, c)], tone(0.74), 0.5)
    w, g = L.CUTS["wide"] / 2, L.GRID
    column = lambda k: g["y"] + L.DOTS * k  # noqa: E731
    row = lambda k: g["z"] - L.DOTS * k  # noqa: E731
    n = g["count"]
    for i in range(n):
        for j in range(n):
            if (2 <= i < n - 2 and j in (0, n - 1)) or (2 <= j < n - 2 and i in (0, n - 1)):
                continue                                                  # the longer vents are there
            dot(v, column(i), row(j))
    (upper, lower), (left, right) = L.CUTS["up"], L.CUTS["across"]
    for i in range(2, n - 2):
        cut(v, column(i) - w, column(i) + w, *upper, "up")
        cut(v, column(i) - w, column(i) + w, *lower, "down")
        cut(v, *left, row(i) - w, row(i) + w, "left")
        cut(v, *right, row(i) - w, row(i) + w, "right")
    for i in range(n):                                                    # the row under the panel
        v.box(column(i) - w, column(i) + w, *L.LOW_VENTS, tone(0.76))
    cuts = L.REAR_CUTS
    for y in cuts["y"]:
        v.box(y - w, y + w, *cuts["z"], tone(0.58))
        v.box(y - w, y - w + 0.8, *cuts["z"], C["slot"])
    return v


def badge(v, place=lambda x, y: (x, y)):
    """The PC-FX's badge: a yellow wall, a purple and a red step, and the coil over them."""
    at = lambda points: [place(x, y) for x, y in points]  # noqa: E731
    edge = [(-6.4, 194.4), (-1.6, 197.4), (-1.2, 199.0), (0.2, 199.5), (3.0, 199.0), (5.2, 197.4), (6.4, 195.0), (6.6, 192.0), (6.6, 184.6), (0.3, 180.9 + 2.2), (-6.4, 186.6)]
    v.poly(at([(x * 1.05, 191.0 + (y - 191.0) * 1.05) for x, y in edge]), tone(0.66))
    v.poly(at(edge), C["lilac"])
    v.poly(at([(-5.3, 193.7), (0.3, 197.05), (0.3, 190.3), (-2.0, 189.0), (-5.25, 190.4)]), C["yellow"])
    v.word("badge_purple", C["purple"], place)
    v.word("badge_red", C["red"], place)


def joint(v, z, foot):
    """The joint between two modules at a view's top or foot."""
    v.box(v.x0, v.x1, *((z, z + 0.45) if foot else (z - 0.45, z)), tone(0.42))


def stepped(v):
    """The strip's stepped edges: three ridges each."""
    first, last = L.STRIP["half"], L.STRIP["edge"]
    for way in (-1, 1):
        for k in range(3):
            a = first + (last - first) * k / 3
            v.box(*sorted((way * a, way * (a + 0.55))), v.y0, v.y1, tone(0.62))
            v.box(*sorted((way * (a + 0.55), way * (a + 0.95))), v.y0, v.y1, tone(0.84))


def power():
    """The top module: NEC, PC-FX, the power button's hole with the badge's tile, the lights and their dots."""
    v = View("power")
    stepped(v)
    v.moulded("nec", lambda x, y: (0.15 + (x + 0.2) * 1.62, 215.0 + (y - 16.6) * 1.52), 0.22)
    v.word("pcfx", C["ink"], lambda x, y: (x, y - 0.1))
    (z0, z1), half = L.BUTTON["z"], L.BUTTON["x"]
    for k in range(24):                                                   # the hollow under the tile, darkest at its top
        a, b = (L.SHADE + (z0 - L.SHADE) * t / 24 for t in (k, k + 1))
        v.box(-half, half, a, b + 0.02, tone(1.0 - 0.26 * ((k + 0.5) / 24) ** 1.6))
    v.box(-half - 0.45, half + 0.45, z0 - 0.45, z1 + 0.45, tone(0.36))
    v.box(-half, half, z0, z1, tone(1.03))
    badge(v)
    for name in ("power", "busy"):
        z, h = L.LIGHTS[name], L.LIGHTS["size"] / 2
        v.moulded(name, lambda x, y: (x - 0.35, y + 0.2), 0.14)
        for way in (-1, 1):
            dot(v, way * L.DOTS, z, 1.5)
        v.box(-h, h, z - h, z + h, DARK)
    joint(v, v.y0, True)
    return v


def door():
    v = View("door")
    stepped(v)
    for k in range(8):
        for x in (-L.DOTS, 0.0, L.DOTS):
            dot(v, x, L.LIGHTS["busy"] - L.DOTS * (k + 1), 1.5)
    for k, word in enumerate(("PUSH", "OPEN")):                           # moulded small, beside the catch
        v.reg.text(word, "arial.ttf", 1.9, 15.2 - v.x0, v.y1 - (122.2 - 2.4 * k), tone(0.80))
    v.box(14.5, 15.9, 115.6, 117.0, tone(0.62))
    joint(v, v.y0, True)
    joint(v, v.y1, False)
    return v


def socket(v, z, x=-0.2):
    """A controller port, looked at from in front: a dark D standing up, its seven holes."""
    shape = lambda d: [(x + 6.6 - d, z + 10.2 - d), (x + 1.0, z + 10.2 - d), (x - 6.4 + d, z + 5.6 - d * 0.6), (x - 6.4 + d, z - 5.6 + d * 0.6), (x + 1.0, z - 10.2 + d), (x + 6.6 - d, z - 10.2 + d)]  # noqa: E731
    v.poly(shape(-0.6), tone(1.2, C["metal"]))
    v.poly(shape(0.0), DARK)
    v.poly(shape(1.9), (104, 104, 108))
    for dx, count in ((2.6, 4), (-2.0, 3)):
        for k in range(count):
            v.disc(x + dx, z + (k - (count - 1) / 2) * 4.0, 1.45, DARK)


def port_mark(v, z, number):
    """The sign moulded beside a port: a pad, an arrow to the port, its number."""
    light, dark = tone(1.05), tone(0.70)
    for d, ink in ((0.16, dark), (0.0, light)):
        at = lambda x, y, d=d: (x + d, z + y - d)  # noqa: E731
        v.poly([at(13.1, 0.0), at(14.2, 1.2), at(14.2, -1.2)], ink)
        v.poly([at(14.6, 0.35), at(15.3, 0.35), at(15.3, -0.35), at(14.6, -0.35)], ink)
        v.poly([at(15.4, 2.6), at(17.2, 2.6), at(18.0, 1.8), at(18.0, -1.8), at(17.2, -2.6), at(15.4, -2.6)], ink)
    for y in (1.7, 0.8, -0.1):
        v.disc(16.9, z + y, 0.26, dark)
    v.ring(16.8, z - 1.45, 0.75, dark, 0.2)
    v.reg.text(str(number), "arial.ttf", 2.4, 19.6 - v.x0, v.y1 - (z - 1.7), dark)


def ports():
    """The bottom module: the metal plate with its two ports, the signs beside them; the steps round its foot."""
    v = View("ports")
    stepped(v)
    half, z0, z1 = L.PORTS["plate"]
    v.box(-half - 0.3, half + 0.3, z0 - 0.6, z1 + 0.4, DARK)
    v.box(-half + 0.8, half - 0.6, z0 + 0.4, z1, C["metal"])
    for number, z in enumerate(L.PORTS["at"], 1):
        socket(v, z)
        port_mark(v, L.MARKS[number - 1], number)
    for k in range(3):
        z = L.STRIP["foot"] + 1.05 * (2 - k)
        v.box(v.x0, v.x1, z, z + 0.4, tone(0.72))
    joint(v, v.y1, False)
    return v


def mark():
    v = View("mark")
    v.moulded("disc", lift=0.18)
    return v


def rear():
    """The cap's back piece from above, y up: its vents, shallow at their front ends."""
    v = View("rear")
    vents, w = L.VENTS, L.VENTS["wide"] / 2
    y0, y1 = vents["y"]
    for way in (-1, 1):
        for k in range(vents["count"]):
            x = way * (vents["first"] + vents["pitch"] * k)
            cut(v, x - w, x + w, y0, y1, "down")
            v.box(*sorted((x - way * w * 0.1, x + way * w)), y0 + 5.0, y1, tone(0.60))
    return v


def back():
    """The back as it's looked at (x turned round): the vents, the rating plate, the expansion door, the sockets' surround."""
    v = View("back")
    v.box(v.x0, v.x1, L.CAP - 0.7, v.y1, tone(0.45))
    cuts, w = L.BACK_CUTS, L.BACK_CUTS["wide"] / 2
    for way in (-1, 1):
        for x in cuts["x"]:
            v.box(way * x - w, way * x + w, *cuts["z"], C["slot"])
        v.box(way * 62.6 - 0.4, way * 62.6 + 0.4, 0.0, L.CAP, tone(0.62))
        v.box(way * 33.4 - 0.35, way * 33.4 + 0.35, 0.0, L.CAP, tone(0.80))
    x0, x1, z0, z1 = L.LABEL
    v.box(-x1, -x0, z0, z1, DARK)
    v.box(-x1 + 1.0, -x0 - 1.0, z0 + 1.0, z1 - 0.8, C["label"])
    rows = (((-27.5, "電気用品取締法に基づく表示"),), ((-27.0, "〒"), (-21.0, "95-5169"), (8.0, "YAMAZAKI")), ((-27.5, "定格電圧"), (4.5, "100V")),
            ((-27.5, "定格消費電力"), (8.5, "16W")), ((-27.5, "定格周波数"), (-1.5, "50/60Hz")))
    for k, row in enumerate(rows):
        for x, words in row:
            v.reg.text(words, "YuGothB.ttc", 4.25 if ord(words[0]) > 255 else 4.4 if words[0] == "Y" else 5.2, x - v.x0, v.y1 - (z1 - 5.0 - 6.3 * k), (40, 40, 42), "lm")
    x0, x1, z0, z1 = L.DOOR
    v.box(-x1 - 0.5, -x0 + 0.5, z0 - 0.5, z1 + 0.5, tone(0.55))
    v.box(-x1, -x0, z0, z1, tone(1.0))
    v.box(-x0 - 1.8, -x0 + 3.0, 119.0, 133.5, tone(0.3))                 # its catch
    x0, x1, z0, z1 = L.SOCKETS["window"]
    v.box(-x1, -x0, z0, z1, tone(0.86))
    v.box(-x0 - 18.0, -x0, z0, z1, tone(0.94))
    for name in ("red", "white", "yellow", "svideo"):
        x, z = L.SOCKETS[name]
        v.disc(-x, z, 6.4 if name == "svideo" else 5.2, DARK)
    x, z = L.SOCKETS["svideo"]
    v.disc(-x, z, 4.6, (196, 196, 200))
    for a in (45, 135, 225, 315):
        v.box(-x + 2.6 * math.cos(math.radians(a)) - 0.6, -x + 2.6 * math.cos(math.radians(a)) + 0.6, z + 2.4 * math.sin(math.radians(a)) - 0.8, z + 2.4 * math.sin(math.radians(a)) + 0.8, DARK)
    for text, x, z in (("S-VIDEO OUT", 11.8, 21.6), ("VIDEO OUT", -3.0, 21.6)):
        v.reg.text(text, "arial.ttf", 2.2, -x - v.x0, v.y1 - z, tone(0.62))
    v.disc(0.0, 5.0, 3.4, DARK)
    v.disc(0.0, 5.0, 2.6, C["steel"])
    x, z = L.CORD_HOLE
    v.disc(-x, z, 5.4, DARK)
    v.disc(-x, z, 4.6, C["cord"])
    return v


# ---- Under the lid, and the CD ----------------------------------------------------------------------------------------------------

def deck():
    """The drive's deck from above, y up: the panels round the turntable, the laser's slot and its lens."""
    v = View("deck", C["case"])
    line, (cy, r) = tone(0.66), (L.TABLE["y"], L.TABLE["r"])
    v.ring(0.0, cy, 36.8, tone(0.78), 0.9)
    v.ring(0.0, cy, 35.9, tone(1.06), 0.8)
    v.box(-31.0, 51.5, cy + 4.6, v.y1, tone(1.03))
    v.line([(-31.0, v.y1), (-31.0, cy + 4.6), (51.5, cy + 4.6), (51.5, cy + 30.0), (47.6, cy + 36.0), (47.6, v.y1)], line, 0.7)
    v.line([(18.6, cy + 4.6), (18.6, v.y1)], line, 0.6)
    v.disc(0.0, cy, r + 4.4, tone(1.03))
    v.ring(0.0, cy, r + 2.4, tone(0.72), 1.0)
    half, (y0, y1) = L.SLED["half"], L.SLED["y"]
    v.box(-half, half, y0 - 2.0, y1, DARK)
    v.disc(0.0, cy, r + 0.9, DARK)
    y = L.SLED["lens"]
    v.box(-half, half, y - 5.5, y + 11.0, (30, 30, 32))
    v.disc(0.0, y, 3.4, (70, 74, 84))
    v.disc(0.0, y, 2.3, C["lens"])
    x0, x1 = L.ARMS["x"]
    for way in (-1, 1):                                                   # the slots its lid's arms go down
        v.box(*sorted((way * (x0 - 0.7), way * (x1 + 0.7))), 146.0, 168.5, DARK)
    return v


def disc():
    """The CD's label: Odyssey, a made-up game, with the machine's own mark."""
    v = View("disc", rgb("#D2D4DA"))
    img = v.reg.img
    art = space((560, 560)).convert("RGB")
    ship(ImageDraw.Draw(art), 175, 300, 3.8, "#FFFFFF", "#FFB23C")
    mask = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(mask)
    for r, fill in ((58.0, 255), (20.0, 0)):
        draw.ellipse([*v.p(-r, r), *v.p(r, -r)], fill=fill)
    img.paste(art.resize(img.size, Image.LANCZOS), (0, 0), mask)
    v.disc(0.0, 0.0, 20.0, (176, 180, 186))
    v.reg.text("ODYSSEY", "ariblk.ttf", 11.0, 60.0, 24.0, (255, 214, 70))
    v.word("pcfx", (240, 241, 244), lambda x, y: (x * 1.5, (y - 207.2) * 1.5 - 38.0))
    return v


# ---- The gamepad's face ------------------------------------------------------------------------------------------------------------

def rounded(points, n=6):
    """A closed line through points, smooth."""
    ring = [points[-2], points[-1], *points, points[0], points[1]]
    x, y = ([p[k] for p in ring] for k in (0, 1))
    lines = [curved([(t, v, 0.0) for t, v in enumerate(axis)], n) for axis in (x, y)]
    return [(a[1], b[1]) for a, b in zip(*lines)][2 * n:-2 * n]


def hollow(v, way):
    """The shallow hollow round the round pad (way -1) or the keys (1): a thin line round it, and on its inner side its slope, widest at its middle."""
    outline, wide = L.PANELS
    line = rounded(outline)
    v.line([(way * x, y) for x, y in [*line, line[0]]], tone(0.86, C["pad"]), 0.45)
    inner = [(x, y) for x, y in line if x < 48.0]
    low, high = min(y for _, y in inner), max(y for _, y in inner)
    slope = [(x + wide * math.sin(math.pi * (y - low) / (high - low)) ** 0.8, y) for x, y in inner]
    for a, b, c, d in zip(inner, inner[1:], slope[1:], slope):
        v.poly([(way * x, y) for x, y in (a, b, c, d)], tone(0.82, C["pad"]))


ROMAN = dict(I=((0.0, "|"),), II=((-1.1, "|"), (1.1, "|")), III=((-1.9, "|"), (0.0, "|"), (1.9, "|")), IV=((-1.9, "|"), (1.0, "V")), V=((0.0, "V"),), VI=((-1.0, "V"), (1.9, "|")))


def numeral(v, name, x, y):
    """A key's number, moulded: serifed strokes."""
    ink, h = tone(0.74, C["key"]), 2.7
    for dx, kind in ROMAN[name]:
        if kind == "|":
            v.box(x + dx - 0.42, x + dx + 0.42, y - h, y + h, ink)
            for end in (-h, h):
                v.box(x + dx - 0.95, x + dx + 0.95, y + end - 0.22, y + end + 0.22, ink)
            continue
        v.line([(x + dx - 1.5, y + h), (x + dx, y - h), (x + dx + 1.5, y + h)], ink, 0.6)
        for end in (-1.5, 1.5):
            v.box(x + dx + end - 0.7, x + dx + end + 0.7, y + h - 0.2, y + h + 0.2, ink)


def pad():
    ground = C["pad"]
    v = View("pad", ground)
    for way in (-1, 1):
        hollow(v, way)
    ox, oy, k = L.EMBLEM
    small = lambda x, y: (ox + x * k, oy + (y - 191.0) * k)  # noqa: E731
    for name in ("badge_purple", "badge_red"):
        v.word(name, tone(0.86, ground), lambda x, y: tuple(a + b for a, b in zip(small(x, y), (0.12, -0.12))))
        v.word(name, tone(0.98, ground), small)
    v.line([small(-0.2, 197.1), small(-5.3, 193.8), small(-5.2, 190.3)], tone(0.86, ground), 0.35)
    v.word("nec", C["pad_ink"])
    v.word("pad_words", C["pad_ink"])
    w, h = L.SWITCHES["size"]
    for x, y in L.SWITCHES["at"]:
        v.pill(x, y, w, h, DARK)
        v.disc(x - 0.2, y, h / 2 - 0.05, (150, 150, 156))
        v.disc(x - w / 2 + h / 2 + 0.7, y, h / 2 - 0.15, tone(1.0, ground))
    w, h = L.PILLS["size"]
    for x, y in L.PILLS["at"]:
        v.pill(x, y, w + 0.9, h + 0.9, (40, 40, 42))
        v.pill(x, y, w, h, tone(0.96, ground))
    x, y = L.STICK["at"]
    v.disc(x, y, L.STICK["well"] + 0.3, C["gap"])
    for name, (x, y) in L.KEYS.items():
        v.disc(x, y, L.KEY["r"] + 0.4, (60, 60, 64))
        v.disc(x, y, L.KEY["r"], C["key"])
        numeral(v, name, x, y)
    return v


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
    for view in (side(), power(), door(), ports(), mark(), rear(), back(), deck(), disc(), pad()):
        view.reg.paste(image)
        margin(image, L.REGIONS[view.name], L.MARGIN)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "pcfx_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
