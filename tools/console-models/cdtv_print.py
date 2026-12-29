"""The Commodore CDTV's printing, for the console theme's CDTV model (tools/console-models/cdtv.py).

Draws one texture, cdtv_print.png, its regions as cdtv_layout.py places them, each in millimetres as the model maps it: the front in two halves
(its names and marks, the caddy's panel, the display's window with the clock, the green light and the lamp beside CD), what comes and goes in it (the
clock's colon, a step more of the volume, the yellow light), the remote's face, the caddy from above (a made-up game's CD under its clear lid),
the back, the vents of the top and the sides, and the swatches plain parts take their colour from.

Commodore's mark is amiga_lettering.svg's and its name cd32_lettering.svg's, both traced from public domain artwork and photographs; the Compact
Disc's mark is compact_disc_logo.svg; CDTV is drawn by its measured strokes. Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/cdtv_print.py <out folder>
"""

import io
import math
import os
import re
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdtv_layout as L  # noqa: E402
from cd32_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
INK = {name: rgb(colour) for name, colour in L.INKS.items()}
SANS, BOLD = "arial.ttf", "arialbd.ttf"


def outlines(file, name):
    """A marking's closed lines from a lettering file, moved and scaled to run 0 to 1 across, from its foot up."""
    with open(os.path.join(HERE, file), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    loops = [loop for loop in loops if len(loop) > 2]
    xs, ys = ([p[k] for loop in loops for p in loop] for k in (0, 1))
    wide = max(xs) - min(xs)
    return [[((x - min(xs)) / wide, (max(ys) - y) / wide) for x, y in loop] for loop in loops]


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.name, (self.x0, self.x1, self.y0, self.y1) = name, L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def at(self, x, y):
        return x - self.x0, self.y1 - y

    def p(self, x, y):
        return self.reg.p(*self.at(x, y))

    def poly(self, points, fill):
        self.reg.poly([self.at(*p) for p in points], fill)

    def line(self, points, fill, width):
        self.reg.line([self.at(*p) for p in points], fill, width)
        for p in points[1:-1]:
            self.reg.circle(*self.at(*p), width / 2, fill)

    def block(self, x0, x1, y0, y1, fill, r=0.0):
        self.reg.rect_(*self.at(x0, y1), *self.at(x1, y0), fill, r=r)

    def frame(self, x0, x1, y0, y1, ink, width, r=0.0):
        self.reg.rect_(*self.at(x0, y1), *self.at(x1, y0), None, r=r, outline=ink, width=width)

    def disc(self, at, r, fill, outline=None, width=0.0):
        self.reg.circle(*self.at(*at), r, fill, outline=outline, width=width)

    def word(self, words, x0, x1, middle, ink, font=SANS):
        """Words from x0 to x1, their capitals' middle at a height."""
        f = ImageFont.truetype(FONTS + font, 200)
        left, _, right, _ = f.getbbox(words)
        size = 200 * (x1 - x0) / (right - left)
        self.reg.text(words, font, size, *self.at(x0 - left * size / 200, middle - 0.358 * size), ink, anchor="ls")

    def marking(self, file, name, x0, x1, foot, ink):
        """One of the traced markings from x0 to x1, standing on a height: a letter's counter takes away from it."""
        mask = Image.new("1", self.reg.img.size)
        for loop in outlines(file, name):
            one = Image.new("1", mask.size)
            ImageDraw.Draw(one).polygon([self.p(x0 + x * (x1 - x0), foot + y * (x1 - x0)) for x, y in loop], fill=1)
            mask = ImageChops.logical_xor(mask, one)
        self.reg.img.paste(Image.new("RGBA", mask.size, ink + (255,)), (0, 0), mask)

    def compact_disc(self, x0, x1, middle, ink):
        """The Compact Disc's mark, its letters in outline."""
        width = round((x1 - x0) * self.reg.sx)
        png = subprocess.run(["magick", "-background", "none", "-density", "900", os.path.join(HERE, "compact_disc_logo.svg"), "-resize", f"{width}x", "png:-"], check=True,
                             capture_output=True).stdout
        mask = Image.open(io.BytesIO(png)).convert("RGBA").getchannel("A")
        pad = Image.new("L", (mask.width + 16, mask.height + 16))
        pad.paste(mask, (8, 8))
        mask = ImageChops.subtract(pad.filter(ImageFilter.MaxFilter(3)), pad.filter(ImageFilter.MinFilter(max(3, round(0.42 * self.reg.sx) | 1))))
        x, y = self.p((x0 + x1) / 2, middle)
        self.reg.img.paste(Image.new("RGBA", mask.size, ink + (255,)), (round(x - mask.width / 2), round(y - mask.height / 2)), mask)

    def triangle(self, x, y, w, h, ink, way):
        """An arrow w along its way and h across, its middle at a place."""
        a, b = w / 2, h / 2
        corners = dict(right=((-a, b), (-a, -b), (a, 0)), left=((a, b), (a, -b), (-a, 0)), up=((-b, -a), (b, -a), (0, a)), down=((-b, a), (b, a), (0, -a)))[way]
        self.poly([(x + dx, y + dy) for dx, dy in corners], ink)

    def headphones(self, x, y, h, ink):
        r = h * 0.40
        arc = [(x + r * math.cos(math.radians(t)), y + 0.1 * h + r * math.sin(math.radians(t))) for t in range(-20, 201, 10)]
        self.line(arc, ink, h * 0.13)
        for side in (-1, 1):
            self.block(x + side * 0.31 * h - 0.09 * h, x + side * 0.31 * h + 0.09 * h, y - 0.5 * h, y - 0.12 * h, ink)

    def fade(self, stops):
        """The ground, lighter or darker by height: stops are (height, how much)."""
        for row in range(self.reg.img.height):
            y = self.y1 - row / self.reg.sy
            (y1, k1), (y0, k0) = next(((a, b) for a, b in zip(stops, stops[1:]) if y >= b[0]), (stops[-2], stops[-1]))
            k = k0 + (k1 - k0) * (y - y0) / (y1 - y0)
            ground = self.reg.img.getpixel((0, row))[:3]
            self.reg.draw.line([(0, row), (self.reg.img.width, row)], fill=tuple(min(255, round(v * k)) for v in ground))


# ---- The front -------------------------------------------------------------------------------------------------------------------

def letters(v, x0, foot, k, ink, stroke):
    """CDTV by its strokes, 19.5 wide by 3.8 high at k = 1."""
    top, r = 3.8, 1.0
    turn = lambda x, y, a0, a1: [(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in range(a0, a1 + (1 if a1 > a0 else -1), 15 if a1 > a0 else -15)]  # noqa: E731
    strokes = [[(4.2, top - 0.9)] + turn(3.3, top - r, 30, 90) + turn(r, top - r, 90, 180) + turn(r, r, 180, 270) + turn(3.3, r, -90, -30) + [(4.2, 0.9)],
               [(5.3, 0.0), (5.3, top)] + turn(8.7, top - r, 90, 0) + turn(8.7, r, 0, -90) + [(5.3, 0.0)],
               [(10.4, top), (14.3, top)], [(12.35, top), (12.35, 0.0)], [(14.8, top), (17.1, 0.0), (19.4, top)]]
    for points in strokes:
        v.line([(x0 + x * k, foot + y * k) for x, y in points], ink, stroke)


def glowing(v, drawing, blur=0.8):
    """Something lit: drawing(view) in white-blue over its own glow."""
    lit = View(v.name, (0, 0, 0, 0))
    drawing(lit)
    mask = lit.reg.img.getchannel("A")
    soft = mask.filter(ImageFilter.GaussianBlur(blur * v.reg.sx)).point(lambda a: min(255, round(a * 1.9)))
    v.reg.img.paste(Image.new("RGBA", mask.size, INK["glow"] + (255,)), (0, 0), soft)
    v.reg.img.paste(Image.new("RGBA", mask.size, INK["lit"] + (255,)), (0, 0), mask)


DIGITS = {"0": "abcdef", "1": "bc", "2": "abged"}
SEGMENTS = dict(a=((0, 1), (1, 1)), b=((1, 1), (1, 0.5)), c=((1, 0.5), (1, 0)), d=((0, 0), (1, 0)), e=((0, 0.5), (0, 0)), f=((0, 1), (0, 0.5)), g=((0, 0.5), (1, 0.5)))


def clock(v):
    """PM 12 00 and, under it, VOL and three steps of the headphones' volume."""
    d, (w, h) = L.DIGITS, L.DIGITS["size"]
    lean = lambda x, y: (x + y * d["lean"], d["foot"] + y)  # noqa: E731
    for x, digit in zip(d["x"], "1200"):
        for name in DIGITS[digit]:
            (ax, ay), (bx, by) = SEGMENTS[name]
            ax, bx, ay, by = (0.14 + 0.72 * ax if ay == by else ax), (0.14 + 0.72 * bx if ay == by else bx), ay - (0.06 if ay != by else 0), by + (0.06 if ay != by else 0)
            v.line([lean(x + ax * w, ay * h), lean(x + bx * w, by * h)], (255, 255, 255), d["stroke"])
    v.word("PM", 27.2, 31.0, 54.6, (255, 255, 255), BOLD)
    v.word("VOL", 27.0, 31.2, 50.4, (255, 255, 255), BOLD)
    for k in range(3):
        step(v, k)


def step(v, k):
    """A step of the volume: five dots by two."""
    g = L.GROUPS
    for z in g["z"]:
        for n in range(5):
            x = g["x"][k] + n * g["pitch"]
            v.block(x - 0.33, x + 0.33, z - 0.3, z + 0.3, (255, 255, 255))


def colon(v):
    for at in L.COLON:
        v.disc(at, 0.45, (255, 255, 255))


def window(v):
    """The display's window: the remote's own eye behind its frame, the clock, the lamp beside CD."""
    x0, x1, z0, z1 = L.WINDOW
    v.block(x0, x1, z0, z1, INK["glass"])
    v.frame(-13.8, 11.6, 51.6, 63.2, INK["faint"], 0.4, r=0.6)
    v.word("REMOTE", -5.9, 4.4, 48.2, INK["faint"])
    v.block(92.6, 113.0, 53.4, 58.4, (24, 24, 28))
    v.word("CD", 95.2, 98.8, 55.7, INK["grey"])
    v.line([(100.4, 55.7), (103.4, 55.7)], INK["grey"], 0.35)
    glowing(v, clock)


def keys(v):
    """The keys at the right: PLAY and STOP a lighter plastic, the volume's one plate, their marks."""
    for box in (L.PLAY, L.STOP):
        x0, x1, z0, z1 = box
        v.block(x0, x1, z0, z1, C["key"])
        v.block(x0, x1, z1 - 1.0, z1, shade(C["key"], 0.25))
        v.block(x0, x1, z0, z0 + 0.9, shade(C["key"], -0.3))
    v.triangle(136.4, 63.2, 4.9, 2.3, INK["white"], "right")
    for x in (143.0, 144.4):
        v.block(x, x + 0.95, 62.0, 64.4, INK["white"])
    v.block(138.2, 141.3, 47.3, 49.5, INK["orange"])
    x0, x1, z0, z1 = L.VOLUME
    v.block(x0, x1, z0, z1, C["dark_key"])
    v.line(L.SPLIT, C["gap"], 0.8)
    v.triangle(171.0, 64.7, 2.2, 2.3, INK["white"], "down")
    v.word("DOWN", 173.2, 181.4, 64.7, INK["white"])
    v.word("UP", 194.5, 198.2, 64.7, INK["white"])
    v.triangle(200.1, 64.7, 2.2, 2.3, INK["white"], "up")
    v.headphones(179.0, 72.0, 3.1, INK["grey"])
    v.word("VOLUME", 181.9, 192.8, 72.0, INK["grey"])
    v.word("CD/TV", 170.3, 178.3, 39.6, INK["grey"])
    v.word("RESET", 190.4, 198.6, 39.6, INK["grey"])
    for x, way in ((127.8, "left"), (130.9, "left"), (147.4, "right"), (150.6, "right")):
        v.triangle(x, 39.6, 3.1, 1.5, INK["white"], way)


def badge(v):
    """Commodore's mark and name, metal standing off the face, over its shadow; CDTV printed under it."""
    for dx, dz, ink in ((0.35, -0.55, C["gap"]), (-0.2, -0.5, C["gap"]), (0.0, 0.0, rgb("#D9DADC"))):
        v.marking("amiga_lettering.svg", "mark", 156.0 + dx, 163.7 + dx, 82.0 + dz, ink)
        v.marking("cd32_lettering.svg", "commodore", 165.1 + dx, 206.5 + dx, 83.9 + dz, ink)
    letters(v, 185.5, 77.2, 1.0, INK["grey"], 0.5)


def panel(v):
    """The caddy's panel: the groove round it, the light in its left edge, the dark one in its right, the disc's mark, the funnel's edge."""
    x0, x1, z0, z1 = L.PANEL
    low, high = shade(C["front"], -0.62), shade(C["front"], 0.24)
    v.block(x0, x1, z1 - 0.9, z1, low)
    v.block(x0 + 0.9, x1 - 0.9, z1 - 1.5, z1 - 0.9, high)
    v.block(x1 - 0.9, x1, z0, z1, low)
    v.block(x0 - 0.1, x0 + 0.8, z0, z1, low)
    v.compact_disc(-108.4, -94.0, 75.4, INK["grey"])
    a0, a1, b0, b1 = L.READ_BAR
    v.block(a0, a1, b0, b1, (56, 54, 40))
    a0, a1, b0, b1 = L.ON_BAR
    glow = View(v.name, (0, 0, 0, 0))
    glow.block(a0 - 0.3, a1 + 0.3, b0, b1, (60, 235, 60, 200))
    v.reg.over(glow.reg.img.filter(ImageFilter.GaussianBlur(0.8 * v.reg.sx)))
    v.block(a0, a1, b0, b1, INK["green"])


def front(name):
    """A half of the front, its foot's part and the turn under it."""
    v = View(name, C["front"])
    v.fade(((L.TOP, 0.86), (93.4, 0.90), (93.2, 1.14), (84.0, 1.05), (L.FACE, 0.92), (32.7, 1.34), (30.0, 1.18), (L.FOOT["z"], 1.02), (L.LOW, 2.5)))
    if name == "left":
        v.word("POWER", -198.9, -188.1, 86.8, INK["grey"])
        v.headphones(-193.3, 56.2, 3.3, INK["grey"])
        panel(v)
    else:
        badge(v)
        keys(v)
    for x in L.CARD:
        v.block(x - 0.5, x + 0.5, L.LOW, L.GROOVE["z"][0], shade(C["front"], -0.55))
    window(v)
    if name == "right":
        a0, a1, b0, b1 = L.LAMP
        halo = View(name, (0, 0, 0, 0))
        halo.block(a0 - 0.2, a1 + 0.2, b0 - 0.2, b1 + 0.2, (255, 140, 30, 170))
        v.reg.over(halo.reg.img.filter(ImageFilter.GaussianBlur(0.7 * v.reg.sx)))
        v.block(a0, a1, b0, b1, INK["lamp"])
    return v


def patch(name, drawing):
    """What comes and goes in the window, on the glass it stands on."""
    v = View(name, INK["glass"])
    glowing(v, drawing)
    return v


def read():
    """The yellow light in the panel's right edge, lit."""
    v = View("read", C["front"])
    v.block(v.x0, v.x1, v.y0, v.y1, shade(C["front"], -0.25))
    v.block(*L.READ_BAR, INK["read"])
    return v


# ---- The case --------------------------------------------------------------------------------------------------------------------

def vents():
    """The top's slots, in 23 columns of eight."""
    v, d = View("vents", C["cover"]), L.VENTS
    w, h = d["slot"]
    for c in range(d["columns"]):
        x = d["x"][0] + (d["x"][1] - w - d["x"][0]) * c / (d["columns"] - 1)
        for r in range(d["rows"]):
            y = d["y"][0] + (d["y"][1] - h - d["y"][0]) * r / (d["rows"] - 1)
            v.block(x, x + w, y - 0.25, y + h, shade(C["cover"], 0.22), r=h / 2)
            v.block(x, x + w, y, y + h, C["gap"], r=h / 2)
    return v


def sides():
    """A side's two rows of slots."""
    v, d = View("sides", C["side"]), L.SIDE_VENTS
    for z0, z1 in d["z"]:
        for k in range(d["count"]):
            y = d["y"][0] + (d["y"][1] - d["y"][0]) * k / (d["count"] - 1)
            v.block(y - d["width"] / 2, y + d["width"] / 2, z0, z1, C["gap"], r=0.5)
    return v


def back():
    """The back as it's looked at: its fan's grille, the sockets and their names, the two covers."""
    v = View("back", C["back"])
    steel, dark, ink = (150, 148, 142), (12, 12, 13), INK["grey"]
    for c in range(11):
        for r in range(5):
            x, z = -200.5 + 5.2 * c, 27.5 + 11.6 * r
            v.block(x - 1.3, x + 1.3, z - 4.2, z + 4.2, dark, r=1.2)
    for x, z in ((-198.0, 84.0), (-148.0, 84.0), (-140.0, 90.0), (-201.0, 21.0), (-149.0, 27.0), (-115.0, 26.0), (0.0, 20.0), (134.0, 90.0), (200.0, 63.0), (202.0, 24.0), (16.0, 29.0), (78.0, 29.0)):
        v.disc((x, z), 1.9, (84, 82, 78))
        v.line([(x - 1.1, z), (x + 1.1, z)], dark, 0.5)
        v.line([(x, z - 1.1), (x, z + 1.1)], dark, 0.5)

    def din(x, z, r, pins):
        v.disc((x, z), r, steel)
        v.disc((x, z), r - 1.3, dark)
        for k in range(pins):
            a = math.pi * (0.1 + 0.8 * k / (pins - 1)) + math.pi
            v.disc((x + (r - 3.4) * math.cos(a), z + (r - 3.4) * math.sin(a)), 0.7, steel)
    for x in (-97.5, -81.0):
        din(x, 83.0, 6.8, 6)
    for x in (-38.5, -18.5):
        din(x, 45.0, 7.8, 5)
    for x, colour in ((-64.0, C["red"]), (-49.5, C["white"])):
        for r, fill in ((4.7, steel), (3.8, colour), (1.6, dark)):
            v.disc((x, 82.5), r, fill)
    for x, gold in ((-13.0, False), (43.0, True), (103.0, False), (162.0, True)):       # the four 25 and 23 pin sockets
        v.block(x - 25.5, x + 25.5, 76.6, 87.4, steel, r=4.0)
        v.block(x - 18.5, x + 18.5, 77.6, 86.6, shade(steel, 0.25), r=3.0)
        v.block(x - 17.4, x + 17.4, 78.6, 85.6, dark, r=2.4)
        for r, (n, z) in enumerate(((13, 83.4), (12, 80.8))):
            for k in range(n):
                v.disc((x + 2.55 * (k - (n - 1) / 2), z), 0.75, (190, 150, 70) if gold else (64, 64, 66))
        for side in (-22.4, 22.4):
            v.disc((x + side, 82.1), 2.0, (90, 88, 84))
    v.poly([(-115.0, 44.0), (-105.0, 57.5), (-71.0, 57.5), (-61.0, 44.0), (-71.0, 30.5), (-105.0, 30.5)], (70, 69, 66))
    v.block(-101.5, -74.5, 34.0, 54.0, dark, r=2.0)
    for x, z in ((-94.5, 42.0), (-88.0, 46.0), (-81.5, 42.0)):
        v.block(x - 1.0, x + 1.0, z - 2.6, z + 2.6, steel)
    for x0, x1 in ((7.0, 91.6), (94.0, 194.0)):
        v.block(x0, x1, 26.0, 67.6, (24, 25, 27), r=1.0)
    for x, colour, r in ((115.0, (206, 96, 52), 4.6), (157.0, C["yellow"], 4.6)):
        for q, fill in ((r, steel), (r - 0.9, colour), (r - 2.7, dark)):
            v.disc((x, 48.0), q, fill)
    din(173.5, 49.0, 5.2, 4)
    for words, x0, x1, z in (("REMOTE", -107.0, -88.5, 63.8), ("K/B", -85.5, -77.0, 63.8), ("AUDIO OUT", -68.0, -45.0, 62.0), ("DISK DRIVE", -22.0, 10.0, 70.8), ("SERIAL", 40.0, 63.0, 70.8),
                             ("PARALLEL", 97.0, 119.0, 70.8), ("RGB VIDEO", 154.0, 178.0, 70.8), ("AC", -91.5, -85.0, 26.4), ("OUT", -43.0, -34.0, 32.0), ("IN", -21.0, -16.4, 32.0),
                             ("MIDI", -29.0, -18.0, 23.6), ("EXPANSION", 36.5, 62.0, 22.0), ("VIDEO SLOT", 130.0, 155.0, 22.0), ("RF OUT", 109.0, 121.0, 39.5), ("COMP VIDEO", 147.0, 167.0, 39.5),
                             ("S-VIDEO", 168.0, 180.0, 39.5)):
        v.word(words, x0, x1, z, ink)
    return v


# ---- The caddy and the remote ----------------------------------------------------------------------------------------------------

def caddy():
    """The caddy from above, its end nearest the player at the foot: a clear lid over the CD, and the metal shutter's strip at the end that goes in."""
    v, (w, long, _) = View("caddy", C["caddy"]), L.CADDY["size"]
    v.block(-w / 2 + 2.5, w / 2 - 2.5, 3.0, long - 19.0, (74, 74, 80), r=4.0)
    cx, cy, r = 0.0, 63.0, 60.0
    v.disc((cx, cy), r + 1.0, (40, 40, 44))
    img = v.reg.img
    x0, y0, x1, y1 = (round(q) for q in (*v.p(cx - r, cy + r), *v.p(cx + r, cy - r)))
    art = space((560, 560)).convert("RGB")
    ship(ImageDraw.Draw(art), 170, 345, 3.4, "#FFFFFF", "#FFB23C")
    round_ = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(round_).ellipse([0, 0, x1 - x0 - 1, y1 - y0 - 1], fill=255)
    img.paste(art.resize(round_.size, Image.LANCZOS), (x0, y0), round_)
    v.disc((cx, cy), r - 0.4, None, outline=(196, 198, 204), width=0.9)
    v.word("ODYSSEY", -36.0, 36.0, 99.0, (255, 214, 70), "ariblk.ttf")
    letters(v, -14.6, 17.0, 1.5, (255, 255, 255), 0.9)
    v.disc((cx, cy), 22.6, (150, 148, 142))                 # the steel plate the drive's hub holds the CD by
    v.disc((cx, cy), 21.8, (186, 184, 178))
    v.block(-w / 2 + 2.5, w / 2 - 2.5, long - 17.5, long - 2.5, (44, 44, 48))
    v.block(-26.0, 26.0, long - 7.5, long - 0.8, (166, 168, 172))
    v.triangle(0.0, long - 12.5, 4.0, 7.0, (104, 104, 110), "up")
    v.frame(-w / 2 + 2.0, w / 2 - 2.0, 2.4, long - 18.4, (112, 112, 118), 0.7, r=4.0)
    return v


def remote():
    """The remote's face: the keys' panel with its names and lines, A and B, the ends' ribs."""
    v, ink = View("remote", C["remote"]), INK["white"]
    x0, x1, y0, y1 = L.KEYPAD
    arch = [(x0 + (x1 - x0) * k / 24, y0 + 1.6 * (2 * k / 24 - 1) ** 2) for k in range(25)]
    v.poly([(x0, y1), *arch, (x1, y1)], shade(C["panel"], -0.35))
    v.poly([(x0 + 0.5, y1 - 0.5), *((min(max(x, x0 + 0.5), x1 - 0.5), y + 0.5) for x, y in arch), (x1 - 0.5, y1 - 0.5)], C["panel"])
    v.marking("amiga_lettering.svg", "mark", -56.0, -50.0, 17.8, ink)
    v.marking("cd32_lettering.svg", "commodore", -48.7, -15.4, 18.8, ink)
    v.word("CDTV REMOTE CONTROLLER", -12.6, 28.6, 19.7, ink)
    v.compact_disc(46.4, 56.8, 21.2, ink)
    for points in (((-56.0, 16.1), (56.6, 16.1)), ((-2.0, 12.6), (-2.0, -22.0)), ((44.4, 12.6), (44.4, -22.0)), ((0.4, 0.8), (41.6, 0.8)), ((46.8, 0.4), (55.8, 0.4)),
                   ((9.0, -6.9), (33.0, -6.9)), ((5.2, -8.0), (5.2, -19.5), (14.6, -19.5)), ((27.0, -19.5), (37.0, -19.5), (37.0, -8.0))):
        v.line(points, ink, 0.42)
    for name, (x, y, w) in L.KEYS.items():
        v.block(x - w / 2 - 0.5, x + w / 2 + 0.5, y - L.KEY["deep"] / 2 - 0.6, y + L.KEY["deep"] / 2 + 0.5, C["gap"], r=0.3)
        if name in ("up", "down"):
            continue
        half = 0.72 * len(name) if len(name) > 1 else 0.6
        half = {"ESCAPE": 4.9, "GENLOCK": 6.0, "CD/TV": 3.9, "JOY/MOUSE": 7.3, "ENTER": 4.1, "PLAY/PAUSE": 7.3, "STOP": 3.2, "REW": 2.9, "FF": 1.6, "POWER": 4.7}.get(name, half)
        v.word(name, x - half, x + half, y + 4.3, ink)
    v.headphones(48.8, -1.4, 2.6, ink)
    v.word("VOL", 50.8, 55.4, -1.4, ink)
    for name, x in (("A", 73.1), ("B", 92.6)):
        v.word(name, x - 1.1, x + 1.1, 0.0, ink)
    for side in (-1, 1):
        for y in L.RIBS:
            v.block(*sorted((side * 65.0, side * 107.5)), y - 0.7, y + 0.7, C["gap"])
            v.block(*sorted((side * 65.0, side * 107.5)), y - 1.2, y - 0.7, shade(C["remote"], 0.3))
    x, y = L.PAD["at"]
    e, r = L.PAD["width"] / 2 + 0.7, L.PAD["reach"] + 0.7
    v.block(x - r, x + r, y - e, y + e, C["gap"], r=0.8)
    v.block(x - e, x + e, y - r, y + r, C["gap"], r=0.8)
    for way in (-1, 1):                                     # the ridge that parts the four keys
        v.line([(x - 5.4, y - 5.4 * way), (x + 5.4, y + 5.4 * way)], shade(C["remote"], 0.3), 1.0)
    return v


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["cover"])
    for view in (front("left"), front("right"), remote(), back(), vents(), sides(), caddy(), patch("colon", colon), patch("louder", lambda v: step(v, 3)), read()):
        view.reg.paste(image)
        margin(image, L.REGIONS[view.name], L.MARGIN)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "cdtv_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
