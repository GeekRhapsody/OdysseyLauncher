"""The Fairchild Channel F card's printing (channelf_print.png), for the console theme's model (channelf.py).

One image, laid out as channelf_layout.REGIONS says, each region in the millimetres the model maps it in: the front deck from above (the key panel's words
and lines, INSERT CARTRIDGE, the Press to Eject bar), the strip on the lid, the walnut's grain, the lid's slow sheen, the cartridge door's ribs, the
underside, the Videocart's label (a made-up game from tools/made-up-games) and its end, the keys' numbers, a controller's ribs, the L and the R in the
knobs, and the swatches plain parts take their colour from.

The console's words are in Microgramma, which isn't free, and the photographs of them found are under a licence that asks for the same of what is made from
them, so they are drawn here from strokes (GLYPHS), each at its measured size and place, and nothing is traced. Make the made-up games' library first
(tools/made-up-games/README.md), then run it with the system Python (Pillow, NumPy, SciPy):

    python tools/console-models/channelf_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import channelf_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from atari7800_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
GAME = ("lundrill", "arcade")               # Lunar Driller, a made-up game of the late 1970s' kind


def tone(name, k):
    return tuple(max(0, min(255, round(v * k))) for v in C[name])


# ---- The lettering ---------------------------------------------------------------------------------------------------------------

# Wide square letters, as strokes: each letter's width, then its lines through (x, y) or, where they turn a round corner, (x, y, radius); y up from the foot.
T, B, M = 0.90, 0.10, 0.50
GLYPHS = {
    "A": (1.36, [[(0.09, 0.0), (0.53, T), (0.83, T), (1.27, 0.0)], [(0.24, 0.28), (1.12, 0.28)]]),
    "C": (1.30, [[(1.19, 0.66), (1.19, T, 0.24), (0.11, T, 0.24), (0.11, B, 0.24), (1.19, B, 0.24), (1.19, 0.34)]]),
    "D": (1.32, [[(0.11, M), (0.11, T), (1.21, T, 0.26), (1.21, B, 0.26), (0.11, B), (0.11, M)]]),
    "E": (1.18, [[(1.14, T), (0.11, T), (0.11, B), (1.14, B)], [(0.11, M), (1.08, M)]]),
    "F": (1.14, [[(1.12, T), (0.11, T), (0.11, 0.0)], [(0.11, 0.46), (1.02, 0.46)]]),
    "G": (1.32, [[(1.21, 0.68), (1.21, T, 0.24), (0.11, T, 0.24), (0.11, B, 0.24), (1.21, B, 0.24), (1.21, 0.46), (0.72, 0.46)]]),
    "H": (1.32, [[(0.11, 0.0), (0.11, 1.0)], [(1.21, 0.0), (1.21, 1.0)], [(0.11, M), (1.21, M)]]),
    "I": (0.22, [[(0.11, 0.0), (0.11, 1.0)]]),
    "K": (1.28, [[(0.11, 0.0), (0.11, 1.0)], [(0.11, M), (0.44, M), (1.14, 0.97)], [(0.44, M), (1.18, 0.03)]]),
    "L": (1.10, [[(0.11, 1.0), (0.11, B), (1.08, B)]]),
    "M": (1.60, [[(0.11, 0.0), (0.11, 0.95), (0.80, 0.16), (1.49, 0.95), (1.49, 0.0)]]),
    "N": (1.34, [[(0.11, 0.0), (0.11, 0.95), (1.23, 0.05), (1.23, 1.0)]]),
    "O": (1.34, [[(0.67, T), (0.11, T, 0.26), (0.11, B, 0.26), (1.23, B, 0.26), (1.23, T, 0.26), (0.67, T)]]),
    "P": (1.26, [[(0.11, 0.0), (0.11, T), (1.15, T, 0.22), (1.15, 0.38, 0.22), (0.11, 0.38)]]),
    "R": (1.30, [[(0.11, 0.0), (0.11, T), (1.18, T, 0.22), (1.18, 0.40, 0.22), (0.11, 0.40)], [(0.78, 0.40), (1.18, 0.40, 0.18), (1.18, 0.0)]]),
    "S": (1.28, [[(1.17, 0.70), (1.17, T, 0.20), (0.11, T, 0.20), (0.11, M, 0.20), (1.17, M, 0.20), (1.17, B, 0.20), (0.11, B, 0.20), (0.11, 0.30)]]),
    "T": (1.22, [[(0.0, T), (1.22, T)], [(0.61, T), (0.61, 0.0)]]),
    "U": (1.32, [[(0.11, 1.0), (0.11, B, 0.24), (1.21, B, 0.24), (1.21, 1.0)]]),
    "V": (1.32, [[(0.09, 1.0), (0.59, B), (0.73, B), (1.23, 1.0)]]),
    "Y": (1.30, [[(0.08, 0.98), (0.65, 0.42), (1.22, 0.98)], [(0.65, 0.42), (0.65, 0.0)]]),
    "0": (1.18, [[(0.59, T), (0.11, T, 0.26), (0.11, B, 0.26), (1.07, B, 0.26), (1.07, T, 0.26), (0.59, T)]]),
    "1": (0.62, [[(0.06, 0.68), (0.46, 0.93), (0.46, 0.0)]]),
    "2": (1.18, [[(0.11, 0.68), (0.11, T, 0.20), (1.07, T, 0.20), (1.07, 0.52, 0.20), (0.11, 0.42, 0.22), (0.11, B), (1.14, B)]]),
    "3": (1.18, [[(0.10, 0.72), (0.10, T, 0.20), (1.07, T, 0.20), (1.07, M, 0.16), (0.42, M)], [(0.42, M), (1.07, M, 0.16), (1.07, B, 0.20), (0.10, B, 0.20), (0.10, 0.28)]]),
    "4": (1.24, [[(0.92, 0.0), (0.92, 0.94), (0.10, 0.26), (1.22, 0.26)]]),
    "5": (1.18, [[(1.08, T), (0.13, T), (0.13, 0.56), (1.07, 0.56, 0.20), (1.07, B, 0.20), (0.10, B, 0.20), (0.10, 0.28)]]),
    "c": (0.98, [[(0.89, 0.46), (0.89, 0.64, 0.18), (0.10, 0.64, 0.18), (0.10, B, 0.18), (0.89, B, 0.18), (0.89, 0.26)]]),
    "e": (1.00, [[(0.10, 0.37), (0.90, 0.37), (0.90, 0.64, 0.18), (0.10, 0.64, 0.18), (0.10, B, 0.18), (0.90, B, 0.18), (0.90, 0.20)]]),
    "j": (0.36, [[(0.24, 0.73), (0.24, -0.16, 0.14), (0.0, -0.16)], [(0.24, 0.88), (0.24, 1.0)]]),
    "o": (1.00, [[(0.50, 0.64), (0.10, 0.64, 0.20), (0.10, B, 0.20), (0.90, B, 0.20), (0.90, 0.64, 0.20), (0.50, 0.64)]]),
    "r": (0.74, [[(0.11, 0.0), (0.11, 0.73)], [(0.11, 0.36), (0.11, 0.64, 0.18), (0.68, 0.64), (0.68, 0.50)]]),
    "s": (0.98, [[(0.88, 0.52), (0.88, 0.64, 0.14), (0.10, 0.64, 0.14), (0.10, 0.37, 0.14), (0.88, 0.37, 0.14), (0.88, B, 0.14), (0.10, B, 0.14), (0.10, 0.22)]]),
    "t": (0.70, [[(0.27, 0.96), (0.27, B, 0.18), (0.68, B)], [(0.0, 0.64), (0.68, 0.64)]]),
}
SPACE, GAP = 0.78, 0.16                                      # between words, and between letters


def rounded(points):
    """A line through points, a short arc in place of each corner that has a radius."""
    out = []
    for k, p in enumerate(points):
        if len(p) == 2:
            out.append(p)
            continue
        here, r = np.array(p[:2]), p[2]
        a, b = (np.array(q[:2]) - here for q in (points[k - 1], points[k + 1]))
        a, b = here + a / np.hypot(*a) * r, here + b / np.hypot(*b) * r
        out += [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * (here * 0.94 + (a + b) * 0.03) + t * t * b) for t in np.linspace(0.0, 1.0, 7)]
    return out


def wide(text):
    """How long some words are for their height."""
    return sum(GLYPHS[c][0] + GAP if c in GLYPHS else SPACE for c in text) - GAP


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def poly(self, points, colour):
        self.reg.draw.polygon([self.p(*q) for q in points], fill=colour)

    def box(self, x0, x1, y0, y1, colour, r=0.0):
        self.reg.rect_(x0 - self.x0, self.y1 - y1, x1 - self.x0, self.y1 - y0, colour, r)

    def disc(self, x, y, r, colour):
        self.poly([(x + r * math.cos(a), y + r * math.sin(a)) for a in (2 * math.pi * k / 48 for k in range(48))], colour)

    def line(self, points, thick, colour):
        """A stroke with square ends, its corners filled."""
        for k, (a, b) in enumerate(zip(points, points[1:])):
            d = math.dist(a, b)
            if d < 1e-6:
                continue
            u, v = (b[0] - a[0]) / d * thick / 2, (b[1] - a[1]) / d * thick / 2
            self.poly([(a[0] - v, a[1] + u), (b[0] - v, b[1] + u), (b[0] + v, b[1] - u), (a[0] + v, a[1] - u)], colour)
            if k:
                self.disc(*a, thick / 2, colour)

    def word(self, text, x, y, high, colour, length=None, weight=0.23):
        """Words high tall with their middle at (x, y), their letters as wide as makes them length long."""
        k = length / high / wide(text) if length else 1.0
        at_x = x - wide(text) * k * high / 2
        for c in text:
            across, strokes = GLYPHS.get(c, (SPACE - GAP, []))
            for stroke in strokes:
                self.line([(at_x + u * k * high, y + (v - 0.5) * high) for u, v in rounded(stroke)], weight * high, colour)
            at_x += (across + GAP) * k * high

    def noise(self, along, across, seed):
        """Even noise as big as the region, smoothed by millimetres each way, its spread 1."""
        h, w = self.reg.img.height, self.reg.img.width
        field = gaussian_filter(np.random.default_rng(seed).normal(0.0, 1.0, (h, w)), (across * self.reg.sy, along * self.reg.sx), mode="wrap")
        return field / field.std()

    def paint(self, colour):
        self.reg.img = Image.fromarray(np.clip(colour, 0, 255).astype(np.uint8)).convert("RGBA")
        self.reg.draw = ImageDraw.Draw(self.reg.img)


# ---- The console -----------------------------------------------------------------------------------------------------------------

def deck():
    """The front deck from above: the leathery plastic, the key panel, the bay's plate and its bar."""
    view = View("deck", C["case"])
    grain = np.array(C["case"], float) * (1.0 + 0.045 * np.clip(view.noise(0.55, 0.55, 3), -2.0, 2.0))[..., None]
    view.paint(grain)
    ink, line = C["ink"], C["cream"]
    corners, r = L.PANEL, 3.0
    view.poly(corner_cut(corners, r), C["panel"])
    for y, x in L.LINES:
        view.box(x, L.LINE_END, y - 0.42, y + 0.42, line)
    xs = L.KEYS["x"]
    for text, x, long in zip(("TIME", "MODE", "HOLD", "START"), (-78.6, -59.4, -40.4, -20.8), (13.6, 17.0, 15.4, 18.4)):
        view.word(text, x, 55.4, 2.9, ink, long)
    for text, x, long in zip(("2 MIN", "5 MIN", "10 MIN", "20 MIN"), (-78.4, -59.4, -40.2, -20.6), (13.2, 13.2, 15.2, 16.0)):
        view.word(text, x, 48.7, 2.3, ink, long)
    view.word("RESET", -97.6, 48.6, 2.7, C["yellow"], 17.4)
    for text, x, long in zip(("HOCKEY", "TENNIS", "GAME 3", "GAME 4"), (-77.8, -58.8, -39.4, -20.6), (18.2, 16.6, 16.4, 16.6)):
        view.word(text, x, 17.6, 2.5, ink, long)
    f, d = L.FRAME, L.DOOR["foot"][0]
    x0, x1, y0, r = *f["x"], f["y"], f["r"]
    view.box(x0 - 7.0, x1 + 7.0, y0 - 6.5, 90.0, C["panel"], 3.0)
    side = [(x0, d + 6.0), (x0, y0 + r)] + [(x0 + r - r * math.cos(a), y0 + r - r * math.sin(a)) for a in np.linspace(0.1, math.pi / 2, 7)]
    view.line(side + [(x0 + x1 - x, y) for x, y in reversed(side)], 0.9, line)
    middle = (x0 + x1) / 2
    view.word("INSERT", middle - 16.6, 64.0, 3.2, ink, 20.6)
    view.word("CARTRIDGE", middle + 14.6, 64.0, 3.2, ink, 32.4)
    view.line([(middle - 5.6, 67.4), (middle - 0.4, 70.6), (middle + 4.8, 67.4)], 1.1, ink)
    (x0, x1), (y0, y1), (w0, w1) = L.EJECT["x"], L.EJECT["y"], L.EJECT["words"]
    view.box(x0 - 0.7, x1 + 0.7, y0 + 0.4, y1 + 0.7, tone("bar", 0.42))
    view.box(x0 + 0.3, x1 - 0.3, y0 + 1.4, y1 - 0.4, C["bar"])
    for a, b in ((x0 + 0.8, w0 - 0.8), (w1 + 0.8, x1 - 0.8)):
        for k in range(4):
            y = y1 - 1.9 - 2.15 * k
            view.box(a, b, y - 0.42, y + 0.42, tone("bar", 0.52))
            view.box(a, b, y - 0.86, y - 0.42, tone("bar", 1.22))
    view.box(w0, w1, y1 - 9.2, y1 - 0.7, tone("panel", 0.86), 1.2)
    view.word("Press to Eject", (w0 + w1) / 2, y1 - 5.2, 4.1, ink, 41.5)
    for x in xs:                                            # what shows between the keys
        view.box(x - 9.2, x + 9.2, 22.0, 43.6, C["well"])
    return view.reg


def corner_cut(corners, r):
    """A polygon with its corners rounded a little."""
    out, n = [], len(corners)
    for k in range(n):
        here = np.array(corners[k])
        a, b = (np.array(corners[(k + d) % n]) - here for d in (-1, 1))
        a, b = here + a / np.hypot(*a) * r, here + b / np.hypot(*b) * r
        out += [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * here + t * t * b) for t in np.linspace(0.0, 1.0, 6)]
    return out


def strip():
    """The strip across the lid: its two lines, FAIRCHILD between its bars, VIDEO ENTERTAINMENT SYSTEM."""
    view, s = View("strip", tone("lid", 0.72)), L.STRIP
    view.box(*s["x"], s["y"][0] + 0.9, s["y"][1] - 0.5, tone("panel", 0.94), 2.0)
    ink, line = C["ink"], C["cream"]
    for y in s["lines"]:
        view.box(*s["ends"], y - 0.42, y + 0.42, line)
    middle, (x0, x1) = sum(s["lines"]) / 2, s["box"]
    for way in (-1, 1):
        view.box(x0, x1, middle + way * 3.6 - 1.05, middle + way * 3.6 + 1.05, ink)
    view.word("FAIRCHILD", (x0 + x1) / 2, middle, 3.1, ink, x1 - x0 - 0.8)
    for text, x, long in s["words"]:
        view.word(text, x, middle, 3.0, ink, long)
    return view.reg


def wood(name):
    """The walnut: fine short pores along the grain, broad bands that wander, darker veins; the sides' (flank) paler than the front's, as they show."""
    view = View(name, C[name])
    h, w = view.reg.img.height, view.reg.img.width
    wander = 2.4 * view.reg.sy * view.noise(46.0, 11.0, 21)
    rows, columns = np.mgrid[0:h, 0:w]
    bands, veins = (map_coordinates(view.noise(*size), [rows + wander, columns], order=1, mode="wrap") for size in ((60.0, 1.7, 22), (38.0, 0.45, 23)))
    pores = view.noise(4.2, 0.16, 24)
    k = np.clip(0.52 + 0.13 * bands + 0.09 * view.noise(9.0, 0.3, 25), 0.0, 1.0)[..., None]
    dark, mid, light = (np.array(C[name + part], float) for part in ("Dark", "", "Light"))
    colour = np.where(k < 0.5, dark + (mid - dark) * k * 2, mid + (light - mid) * (k - 0.5) * 2)
    for field, start, wide_, most in ((veins, 0.9, 1.1, 0.45), (pores, 0.9, 1.2, 0.55)):
        share = np.clip((field - start) / wide_, 0.0, 1.0)[..., None] * most
        colour = colour * (1 - share) + dark * share
    view.paint(colour)
    return view.reg


def lid():
    """The lid's top: black, a slow sheen across it as in the photographs."""
    view = View("lid", C["lid"])
    h, w = view.reg.img.height, view.reg.img.width
    v, u = np.mgrid[0:h, 0:w]
    u, v = u / w, 1 - v / h                                 # across, and back
    sheen = 0.90 + 0.17 * np.exp(-((u - 0.30 - 0.35 * v) / 0.30) ** 2) + 0.08 * v ** 2
    view.paint(np.array(C["lid"], float) * sheen[..., None])
    return view.reg


def door():
    """The cartridge door's face: ribbed, a smooth wing with an arrow at each side."""
    view, (x0, x1) = View("door", C["door"]), L.DOOR["ribs"]
    for a, b in ((view.x0, x0), (x1, view.x1)):
        view.box(a, b, 0.0, 28.0, C["wing"])
        m, way = (a + b) / 2, 1 if a < 40 else -1
        view.line([(m + way * 2.4, 19.5), (m - way * 2.6, 12.5), (m + way * 2.4, 5.5), (m + way * 2.4, 19.5)], 0.45, tone("wing", 0.68))
        view.box(x0 - 0.7 if a < 40 else x1, x0 if a < 40 else x1 + 0.7, 0.0, 28.0, tone("wing", 0.6))
    for k in range(13):
        y = 1.2 + 2.1 * k
        view.box(x0, x1, y, y + 0.95, tone("door", 1.32))
        view.box(x0, x1, y + 0.95, y + 1.5, tone("door", 0.62))
    return view.reg


def under():
    """The underside: two rubber strips, the louvres, the label."""
    view = View("under", C["under"])
    for x in (-96.0, 96.0):
        view.box(x - 11.0, x + 11.0, 20.0, 296.0, tone("under", 1.45))
    for x in (-58.0, -30.0, 32.0, 60.0):
        for k in range(9):
            view.box(x - 12.0, x + 12.0, 34.0 + 5.2 * k, 36.6 + 5.2 * k, C["dark"])
    view.box(18.0, 62.0, 100.0, 112.0, tone("under", 0.7))
    view.box(19.0, 61.0, 101.0, 106.0, C["ink"])
    return view.reg


# ---- The controllers and the Videocart -------------------------------------------------------------------------------------------

def keys():
    """The five keys' tops in a row: yellow, then 1 to 4."""
    view, half, pitch = View("keys", C["key"]), L.KEYS["cap"], 13.4
    for k in range(5):
        x = (k - 2) * pitch
        view.box(x - half, x + half, -half, half, C["keycap"] if k else C["yellow"])
        if k:
            view.word(str(k), x + (0.6 if k == 1 else 0.0), 0.2, 5.0, (34, 33, 30))
    return view.reg


def grip():
    """A controller's ribbed face, along it from its cord's end: each rib lit on one side, dark on the other."""
    view, (a, b, count) = View("grip", C["pad"]), L.GRIP["ribs"]
    view.paint(np.array(C["pad"], float) * (1.0 + 0.04 * np.clip(view.noise(0.4, 0.4, 31), -2.0, 2.0))[..., None])
    pitch = (b - a) / count
    for k in range(count):
        y, reach = a + pitch * k, 17.6
        view.box(y, y + pitch * 0.34, -reach, reach, tone("pad", 0.58))
        view.box(y + pitch * 0.34, y + pitch * 0.62, -reach, reach, tone("pad", 1.34))
    return view.reg


def disc(letter):
    """The disc sunk in a knob's top: L or R."""
    view = View("disc_" + letter.lower(), tone("knob", 0.8))
    view.word(letter, 0.0, 0.0, 6.0, C["ink"])
    return view.reg


def cart(made_up):
    """The Videocart's top: the grip's ribs, the black label with the made-up game's art and its name."""
    game, view = S.made_up(*GAME, made_up), View("cart", C["cart"])
    img, n = view.reg.img, L.CART["ridges"]
    for k in range(n):
        y = 2.0 + (L.CART["grip"] - 3.0) * k / n
        view.box(-51.0, 51.0, y, y + 0.9, tone("cart", 0.72))
        view.box(-51.0, 51.0, y + 0.9, y + 1.6, tone("cart", 1.08))
    x0, x1, y0, y1 = -40.0, 40.0, L.CART["grip"] + 3.5, 132.0
    view.box(x0, x1, y0, y1, (22, 22, 24), 3.0)
    view.word("LUNAR DRILLER", 0.0, y0 + 6.6, 5.6, C["ink"], 71.0)
    (a, b), (c, d) = view.p(x0 + 4.0, y1 - 4.0), view.p(x1 - 4.0, y0 + 13.0)
    art = ImageOps.fit(game.keyart.convert("RGB"), (round(c - a), round(d - b)), Image.LANCZOS, centering=(0.5, 0.4))
    img.paste(art, (round(a), round(b)))
    return view.reg


def end():
    """The Videocart's front end: its black label, sunk in the yellow."""
    view = View("end", C["cart"])
    view.box(-44.5, 44.5, 4.6, 17.6, tone("cart", 0.66), 2.4)
    view.box(-43.6, 43.6, 5.4, 16.8, (22, 22, 24), 2.0)
    view.word("LUNAR DRILLER", 0.0, 11.1, 5.2, C["ink"], 72.0)
    return view.reg


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    regions = dict(deck=deck(), strip=strip(), wood=wood("wood"), flank=wood("flank"), lid=lid(), door=door(), under=under(), keys=keys(), grip=grip(),
                   disc_l=disc("L"), disc_r=disc("R"), cart=cart(made_up), end=end())
    for name, reg in regions.items():
        reg.paste(image)
        margin(image, L.REGIONS[name], L.MARGIN)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "channelf_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
