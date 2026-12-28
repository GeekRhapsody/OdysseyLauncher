"""The Amiga card's printing, for the console theme's Amiga model (tools/console-models/amiga.py), and the Amiga's
pictures, which its video (amiga_video.py) draws with title(), decrunch() and the game's pieces. amiga_layout.py has the
measurements and where each part is in the atlas.

Writes two images into a folder:
- amiga_print.png: the computer seen from above (the vents and their slits, AMIGA in relief, the Commodore badge, the
  lights, the wells, each key's top with its legend), its two ends, its back with its ports, the legends on the fronts of
  the number pad's keys; the 1084S's chin, sides and back; the floppy's two sides (its label, Odyssey's, and its hub);
  swatches. AMIGA, the Amiga keys' sign and Commodore's name and mark are the real ones (amiga_lettering.svg); the keys'
  legends are Arial, set out as on the real keys.
- amiga_screen.png: the glass at VIDEO_PX, a dark border round the lit raster, Kickstart 1.3's hand holding a disk drawn
  at the Amiga's 320 x 256 pixels: the still of the model's `video` material, and the first and last frame of its video.

Run it with the system Python (Pillow, numpy):

    python tools/console-models/amiga_print.py <out folder>
"""

import math
import os
import random
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import amiga_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from psp_print import ship  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region, gradient, mix  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
INK = C["ink"]


def tone(k, colour):
    return tuple(min(255, round(v * k)) for v in colour)


class View(Region):
    """A region of the model's faces, drawn in millimetres: (x, y) from x0 and up from y0, its foot."""

    def __init__(self, name, x0, x1, y0, y1, ground):
        super().__init__(L.REGIONS[name], x1 - x0, y1 - y0, ground)
        self.at = lambda x, y: (x - x0, y1 - y)

    def shape(self, points, fill):
        self.poly([self.at(*p) for p in points], fill)

    def fill(self, x0, x1, y0, y1, colour, r=0.0):
        (ax, ay), (bx, by) = self.at(x0, y1), self.at(x1, y0)
        self.rect_(ax, ay, bx, by, colour, r=r)

    def stroke(self, points, width, colour):
        self.line([self.at(*p) for p in points], colour, width)

    def words(self, text, size, x, y, colour, font="arial.ttf", anchor="mm", bold=0.0):
        """bold: how much thicker than the font its strokes are, each side, so that a key's legend holds in the grid."""
        face = ImageFont.truetype(FONTS + font, max(1, round(size * self.sx)))
        self.draw.text(self.p(*self.at(x, y)), text, font=face, fill=colour, anchor=anchor, stroke_width=round(bold * self.sx),
                       stroke_fill=colour)

    def mask(self, name, place):
        """One of the traced words as a mask over the region, a counter taking away from its letter: place(x, down) stands
        its points here."""
        mask = Image.new("L", self.img.size, 0)
        for loop in L.outlines(name):
            one = Image.new("L", self.img.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*self.at(*place(*q))) for q in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        return mask

    def ink(self, name, colour, place):
        self.img.paste(colour + (255,), (0, 0), self.mask(name, place))

    def place(self, atlas):
        self.paste(atlas)
        margin(atlas, self.rect)


# ---- The keys --------------------------------------------------------------------------------------------------------

ARROWS = dict(left=(-1, 0), right=(1, 0), up=(0, 1), down=(0, -1))


def arrow(view, name, x, y, size, colour):
    """An arrow, size long, its middle at (x, y)."""
    dx, dy = ARROWS[name]
    h, head, wide = size / 2, size * 0.36, size * 0.2
    tip = (x + dx * h, y + dy * h)
    view.stroke([(x - dx * h, y - dy * h), (x + dx * (h - head / 2), y + dy * (h - head / 2))], 0.34, colour)
    view.shape([tip, (tip[0] - dx * head - dy * wide, tip[1] - dy * head - dx * wide),
                (tip[0] - dx * head + dy * wide, tip[1] - dy * head + dx * wide)], colour)


def shift_sign(view, x, y):
    """The hollow arrow on both Shift keys, its top left at (x, y)."""
    outline = [(2.1, 0.0), (4.2, -2.2), (3.0, -2.2), (3.0, -4.0), (1.2, -4.0), (1.2, -2.2), (0.0, -2.2), (2.1, 0.0)]
    view.stroke([(x + a, y + b) for a, b in outline], 0.42, INK)


def tab_sign(view, x, y):
    """Tab's two arrows, each against a bar."""
    for way, down, bar in (("left", 0.0, 0.0), ("right", 3.4, 5.0)):
        arrow(view, way, x + 2.5, y - 1.0 - down, 4.4, INK)
        view.stroke([(x + bar, y - down), (x + bar, y - 2.0 - down)], 0.36, INK)


def pair(view, legend, x, y):
    """A key's two characters, one over the other."""
    upper, lower = legend.split("\n")
    view.words(upper, 3.7, x, y, INK, anchor="lt" if upper not in "_~" else "lm", bold=0.12)
    view.words(lower, 3.7, x, y - 7.6, INK, anchor="ls" if lower not in "-=" else "lm", bold=0.12)


def legend(view, key, x, y):
    """A key's legend, set from its top's top left corner."""
    text = key.top
    if text in ARROWS:
        arrow(view, text, x + 3.6, y - 2.4, 5.4, INK)
    elif text == "shift":
        shift_sign(view, x + 0.6, y - 0.2)
    elif text == "tab":
        tab_sign(view, x + 0.6, y - 0.4)
    elif text == "caps":
        view.words("Caps", 3.0, x + 1.6, y - 4.6, INK, anchor="ls", bold=0.12)
        view.words("Lock", 3.0, x + 1.6, y - 8.0, INK, anchor="ls", bold=0.12)
        dot = view.at(x + 8.6, y - 1.2)
        view.circle(*dot, 1.05, C["unlit"])
    elif text.startswith("amiga"):
        amiga_sign(view, x + 3.0, y - 2.6, text == "amiga")
    elif text == "enter":
        for k, letter in enumerate("Enter"):
            view.words(letter, 3.0, x + 2.2, y - 2.0 - 3.1 * k, INK)
    elif "\n" in text:
        pair(view, text, x + 0.4, y)
    elif len(text) > 1:
        view.words(text, 3.3, x + 0.2, y, INK, anchor="lt", bold=0.14)
    elif text:
        view.words(text, 5.6, x + 0.3, y + 0.2, INK, anchor="lt", bold=0.18)


def amiga_sign(view, x, y, solid):
    """The Amiga keys' A: solid on the left one, in outline on the right."""
    k = 0.48
    place = lambda a, down: (x + a * k, y - down * k)  # noqa: E731
    if solid:
        view.ink("a", INK, place)
        return
    whole = view.mask("a", place)
    inner = whole.filter(ImageFilter.MinFilter(2 * round(0.2 * view.sx) + 1))
    view.img.paste(INK + (255,), (0, 0), ImageChops.subtract(whole, inner))


def key_top(view, key):
    """A key's top seen from above: its colour a little past its edges, a lighter rim round its dish, and its legend."""
    foot, back = L.FEET[key.row], L.FEET[key.row - key.rows + 1]
    (sf, hf), (sb, hb) = L.TOPS[key.row][0], L.TOPS[key.row - key.rows + 1][1]
    y0, y1 = L.deck_point(foot + sf, hf)[0], L.deck_point(back + sb, hb)[0]
    x0, x1 = key.x + 3.3, key.x + key.w * L.U - 3.3
    colour = C["dark" if key.dark else "light"]
    view.fill(x0 - 1.6, x1 + 1.6, y0 - 1.6, y1 + 1.6, tone(1.07, colour), r=1.6)
    view.fill(x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, colour, r=1.6)
    legend(view, key, x0 + 1.0, y1 - 1.5)


def return_top(view):
    """Return's top, an L, and its long arrow."""
    a, b, c = (L.MAIN + u * L.U for u in L.RETURN)
    y = lambda row, k: L.deck_point(L.FEET[row] + L.TOPS[row][k][0], L.TOPS[row][k][1])[0]  # noqa: E731
    front, step, back = y(3, 0), L.deck_point(L.FEET[2] - 3.6, 7.0)[0], y(2, 1)
    for grow, colour in ((1.6, tone(1.07, C["dark"])), (-0.5, C["dark"])):
        view.fill(a + 3.3 - grow, c - 3.3 + grow, front - grow, step + grow, colour, r=1.4)
        view.fill(b + 3.3 - grow, c - 3.3 + grow, front - grow, back + grow, colour, r=1.4)
    x, foot = c - 9.5, front + 6.0
    view.stroke([(x, back - 5.0), (x, foot)], 0.7, INK)
    view.stroke([(x + 0.35, foot), (x - 9.0, foot)], 0.4, INK)
    view.shape([(x - 11.5, foot), (x - 8.6, foot + 1.1), (x - 8.6, foot - 1.1)], INK)


def key_fronts(atlas):
    """The number pad's second legends, on the fronts of its keys."""
    for key in L.keyboard():
        if not key.front:
            continue
        cell = Region(L.front_cells()[key.name], L.U, L.FRONT_TALL, C["dark_side" if key.dark else "light_side"])
        if key.front in ARROWS:
            points = View.__new__(View)
            points.__dict__.update(cell.__dict__, at=lambda x, y: (x, L.FRONT_TALL - y))
            arrow(points, key.front, L.U / 2, L.FRONT_TALL - 4.6, 4.6, INK)
        else:
            cell.text(key.front, "arialbd.ttf", 3.0, L.U / 2, 4.6, INK)
        cell.paste(atlas)


# ---- The computer ----------------------------------------------------------------------------------------------------

def vents(view):
    """The nine grooves across the raised back, eight of them cut through under their left half."""
    case, g, start = C["case"], L.GROOVES, -L.BACK["half"]
    for k, y in enumerate(g["y"]):
        view.fill(start, g["end"], y - g["width"] / 2, y + g["width"] / 2, tone(0.62, case))
        view.fill(start, g["end"], y - g["width"] / 2, y - g["width"] / 2 + 0.7, tone(0.8, case))
        view.fill(start, g["end"], y - g["width"] / 2 - 0.5, y - g["width"] / 2, tone(1.08, case))
        if k == 8:
            continue
        for x0, x1 in g["slits"]:
            view.fill(x0, x1, y - g["width"] / 2 + 0.7, y - 0.1, tone(0.34, case))


def comb(view, middle, y0, y1):
    """The gaps between the comb's teeth, about middle and from y0 to y1 of a view, each darker on the side away from the
    light."""
    f, case = L.FINS, C["case"]
    for k in range(f["count"]):
        x = middle + (k - (f["count"] - 1) / 2) * f["pitch"]
        view.fill(x - f["gap"] / 2, x + f["gap"] / 2, y0, y1, tone(0.78, case))
        view.fill(x - f["gap"] / 2, x - f["gap"] / 2 + 0.9, y0, y1, tone(0.58, case))


def relief(view, name, place, high, low):
    """A traced word standing out of the case: lit along its upper left, shadowed along its lower right."""
    case, step = C["case"], 0.55
    for (dx, dy), k in (((-step, step), high), ((step, -step), low), ((0.0, 0.0), 1.03)):
        view.ink(name, tone(k, case), lambda x, down, dx=dx, dy=dy: (place(x, down)[0] + dx, place(x, down)[1] + dy))


def embossed(view, text, size, x, y, anchor="rm"):
    """A small word in relief."""
    case = C["case"]
    for d, colour in ((-0.16, tone(1.12, case)), (0.16, tone(0.62, case)), (0.0, tone(0.9, case))):
        view.words(text, size, x + d, y - d, colour, anchor=anchor)


def lights(view):
    """The two lights' windows, POWER lit and DRIVE dark, and their words."""
    x0, x1 = L.LIGHTS["x"]
    w = L.LIGHTS["tall"] / 2
    for name in ("power", "drive"):
        y = L.LIGHTS[name]
        view.fill(x0 - 0.4, x1 + 0.4, y - w - 0.4, y + w + 0.4, tone(0.55, C["case"]))
        view.fill(x0, x1, y - w, y + w, C["red" if name == "power" else "unlit"])
        embossed(view, name.upper(), 3.0, L.LIGHTS["words"], y)


def badge(view):
    """The square badge: Commodore's mark on grey."""
    (x0, x1), (y0, y1) = L.BADGE["x"], L.BADGE["y"]
    view.fill(x0 - 0.6, x1 + 0.6, y0 - 0.6, y1 + 0.6, tone(0.6, C["case"]), r=0.8)
    view.fill(x0, x1, y0, y1, C["badge"], r=0.5)
    view.ink("mark", C["mark"], lambda x, down: ((x0 + x1) / 2 + x * 0.93, (y0 + y1) / 2 - down * 0.93))


def top():
    """The computer from above."""
    case, w = C["case"], L.WIDTH / 2
    view = View("top", -w, w, 0.0, L.DEPTH, case)
    view.fill(-w, w, L.CREASE[0] - 0.5, L.CREASE[0] + 0.5, tone(0.78, case))
    view.fill(-w, w, L.CREST[0] + 0.6, L.CREST[0] + 1.6, tone(0.9, case))
    vents(view)
    comb(view, 0.0, L.FINS["start"], L.DEPTH)
    relief(view, "amiga", lambda x, down: (L.LETTERS["x"] + x, L.LETTERS["y"] - down), 1.2, 0.6)
    badge(view)
    lights(view)
    for outline in L.wells():
        view.shape([(x, L.deck_point(s, 0.0)[0]) for x, s in outline], C["well"])
    for key in L.keyboard():
        key_top(view, key)
    return_top(view)
    return view


def seam(view, across):
    """The line round the case, and the shade under its shell; across(y) gives where a place back from its front is."""
    case = C["case"]
    under = [(10.3, 3.5), (142.5, 31.4), (151.7, 15.6), (L.DEPTH, 16.4), (L.DEPTH, 0.0), (0.0, 0.0)]
    view.shape([(across(y), z) for y, z in under], tone(0.86, case))
    view.stroke([(across(y), z) for y, z in under[:4]], 0.8, tone(0.62, case))
    view.stroke([(across(y), z) for y, z in L.SEAM], 0.75, tone(0.42, case))


def right():
    """Its right end: the seam, the eject button's gap, the lip under the drive's slot."""
    case = C["case"]
    view = View("right", 0.0, L.DEPTH, 0.0, L.HEIGHT, case)
    seam(view, lambda y: y)
    y0, y1, z0, z1, _ = L.EJECT_BUTTON
    view.fill(y0 - 1.1, y1 + 1.1, z0 - 1.1, z1 + 1.1, tone(0.3, case), r=1.6)
    return view


def left():
    """Its left end: the seam, the vents' open ends and the expansion port."""
    case = C["case"]
    view = View("left", 0.0, L.DEPTH, 0.0, L.HEIGHT, case)
    seam(view, lambda y: L.DEPTH - y)
    for y in L.GROOVES["y"]:
        middle, w = L.DEPTH - y, L.GROOVES["width"] / 2
        view.fill(middle - w, middle + w, 53.8, L.HEIGHT, tone(0.55, case))
    y0, y1, z0, z1 = L.PORT
    view.fill(L.DEPTH - y1, L.DEPTH - y0, z0, z1, C["well"])
    view.fill(L.DEPTH - y1 + 3.0, L.DEPTH - y0 - 3.0, 4.0, 5.4, tone(0.5, C["steel"]))
    return view


def socket(view, x, z, pins):
    """One of the back's D sockets: its plate, its shell and its rows of pins."""
    wide = 19.0 + (pins - 9) * 1.38
    view.fill(x - wide / 2 - 8.0, x + wide / 2 + 8.0, z - 8.0, z + 8.0, C["steel"])
    for side in (-1, 1):
        view.circle(*view.at(x + side * (wide / 2 + 4.0), z), 2.4, tone(0.7, C["steel"]))
    view.fill(x - wide / 2, x + wide / 2, z - 5.6, z + 5.6, tone(1.12, C["steel"]), r=3.4)
    view.fill(x - wide / 2 + 1.0, x + wide / 2 - 1.0, z - 4.6, z + 4.6, C["black"], r=2.8)
    count = (pins + 1) // 2
    for row, n in ((1.5, count), (-1.5, pins - count)):
        for k in range(n):
            view.circle(*view.at(x + (k - (n - 1) / 2) * 2.76, z + row), 0.55, C["gold"])


def back():
    """Its back: the band and its seam, and the ports and their words, seen from behind."""
    case, w = C["case"], L.WIDTH
    view = View("back", 0.0, w, 0.0, L.HEIGHT, case)
    comb(view, w / 2, 38.0, L.HEIGHT)
    view.fill(0.0, w, 26.6, 27.4, tone(0.45, case))
    view.fill(14.0, w - 14.0, 0.0, 25.4, tone(0.94, case))
    view.fill(14.0, w - 14.0, 24.0, 25.6, tone(0.6, case))
    for x, z, kind, word in L.BACK_PORTS:
        if kind == "red":
            for r, colour in ((5.4, tone(0.95, C["steel"])), (4.0, C["black"]), (2.9, (168, 44, 48)), (1.5, C["black"])):
                view.circle(*view.at(x, z), r, colour)
        elif kind == "power":
            view.fill(x - 7.4, x + 7.4, z - 7.4, z + 7.4, tone(0.8, case), r=1.4)
            view.fill(x - 6.0, x + 6.0, z - 6.0, z + 6.0, C["black"], r=0.8)
        else:
            socket(view, x, z, int(kind[1:]))
        embossed(view, word, 2.6, x, 4.6, anchor="mm")
    return view


# ---- The monitor -----------------------------------------------------------------------------------------------------

def chin():
    """The strip under the bezel: 1084S on its plate, the door with Commodore's name, the power button and its light."""
    case, m = C["monitor"], L.MONITOR
    view = View("chin", -m["half"], m["half"], 0.0, 55.0, case)
    low, high = m["chin"]
    for x in (*m["door"], m["button"][1]):
        view.fill(x - 0.5, x + 0.5, low - 3.0, high + 1.0, tone(0.36, case))
    x0, x1, z0, z1 = m["plate"]
    view.fill(x0, x1, z0, z1, tone(0.66, case), r=0.4)
    view.fill(x0 + 0.5, x1 - 0.5, z0 + 0.5, z1 - 0.5, tone(0.97, case), r=0.3)
    view.words("1084S", 9.0, (x0 + x1) / 2 + 0.5, (z0 + z1) / 2, tone(1.6, C["blue"]), font="arialbi.ttf")
    x0, x1, z = m["logo"]
    k = (x1 - x0) / 124.5                                      # the mark's and the name's width together, at 10 high
    view.ink("mark", C["blue"], lambda x, down: (x0 + (x + 5.3) * k * 1.25, z - down * k * 1.25))
    view.ink("commodore", C["blue"], lambda x, down: (x0 + (x + 16.4) * k * 0.96, z + 3.4 * k - down * k * 0.96))
    x0, x1, z0, z1 = m["light"]
    view.fill(x0 - 0.5, x1 + 0.5, z0 - 0.5, z1 + 0.5, tone(0.4, case))
    view.fill(x0, x1, z0, z1, C["red"])
    middle = sum(m["button"]) / 2
    view.words("POWER", 3.0, middle, 36.3, INK, font="arialbd.ttf")
    view.circle(*view.at(middle, 31.2), 1.9, None, outline=INK, width=0.4)
    view.stroke([(middle, 32.2), (middle, 30.2)], 0.45, INK)
    return view


def bezel():
    """The bezel's face, the gap round it dark."""
    b = L.MONITOR["bezel"]
    view = View("bezel", -b["half"], b["half"], *b["v"], C["gap"])
    view.fill(b["gap"] - b["half"], b["half"] - b["gap"], b["v"][0] + 1.6, b["v"][1] - b["gap"], C["bezel"], r=2.0)
    return view


def side():
    """The monitor's side: the seam behind its front, and the grille at its back."""
    case, m = C["monitor"], L.MONITOR
    wide, tall = m["case"][-1][0], m["top"][1] + 2.0
    view = View("side", 0.0, wide, 0.0, tall, case)
    view.fill(m["joint"] - 0.5, m["joint"] + 2.0, 0.0, tall, tone(0.74, case))
    y0, y1 = m["grille"]["y"]
    for z in m["grille"]["z"]:
        view.fill(y0, y1, z - 1.3, z + 1.3, tone(0.72, case))
        view.fill(y0 + 6.0, y1 - 8.0, z - 0.9, z + 0.5, tone(0.42, case))
    return view


def ribs(view, x0, x1, z0, z1, pitch):
    """A row of upright slots."""
    case = C["monitor"]
    for k in range(round((x1 - x0) / pitch) + 1):
        x = x0 + k * pitch
        view.fill(x - pitch * 0.24, x + pitch * 0.24, z0, z1, tone(0.45, case))


def rear():
    """The monitor's back: the slots at the top of its case and of the tube's cover, the plate, the sockets along its foot."""
    case, m = C["monitor"], L.MONITOR
    half, tall = m["half"], m["top"][1] + 2.0
    view = View("rear", 0.0, 2 * half, 0.0, tall, case)
    ribs(view, 45.0, 305.0, 300.0, 308.0, 6.5)
    ribs(view, 30.0, 320.0, 206.0, 232.0, 6.6)
    ribs(view, 98.0, 252.0, 160.0, 185.0, 6.6)
    view.fill(98.0, 252.0, 68.0, 154.0, tone(0.82, case), r=3.0)
    view.fill(98.7, 251.3, 68.7, 153.3, case, r=2.4)
    view.fill(26.0, 324.0, 39.0, 56.0, tone(0.8, case), r=3.0)
    for x, colour in ((62.0, (190, 160, 60)), (76.0, (168, 44, 48)), (90.0, (222, 220, 212))):
        view.circle(*view.at(x, 47.5), 4.6, C["steel"])
        view.circle(*view.at(x, 47.5), 3.0, colour)
        view.circle(*view.at(x, 47.5), 1.3, C["black"])
    for x in (118.0, 138.0):
        view.circle(*view.at(x, 47.5), 7.4, C["steel"])
        view.circle(*view.at(x, 47.5), 6.2, C["black"])
    view.fill(166.0, 212.0, 41.5, 53.5, C["black"], r=2.0)
    for x in (244.0, 260.0, 276.0, 292.0):
        view.circle(*view.at(x, 47.5), 3.2, C["black"])
    return view


def print_atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), right(), left(), back(), chin(), bezel(), side(), rear()):
        view.place(image)
    key_fronts(image)
    for name, label in (("disk_top", True), ("disk_bottom", False)):
        disk_side(L.REGIONS[name], label).paste(image)
        margin(image, L.REGIONS[name])
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 18, y - 18, x + 17, y + 17], fill=C[name])
    return image


# ---- The screens -----------------------------------------------------------------------------------------------------
# The Amiga's 320 x 256 pictures: Kickstart's hand, the decrunch, Odyssey's title screen, and the pieces its game
# (amiga_video.py) shares with the title: the copper's sky, the stars, the planet, the tiled floor.

WHITE, BLACK = (255, 255, 255), (0, 0, 0)
DISK_BLUE, METAL = (0, 85, 170), (170, 170, 170)
W, H, HORIZON = 320, 256, 176                 # the picture, and the title's horizon
SKY = [(0, (0, 0, 48)), (0.45, (64, 16, 112)), (0.8, (208, 64, 96)), (1.0, (255, 176, 64))]
FLOOR = [(40, 16, 96), (112, 48, 160)]
BARS = [(255, 96, 160), (96, 224, 255)]       # the copper bars rolling through the title's sky
GLINT = 60                                    # frames between two glints crossing the title


def pixel_font(name, size):
    return ImageFont.truetype(FONTS + name, size)


def kickstart():
    """Kickstart 1.3's screen, 320 x 256: on white, a hand holding a disk out to be put in the drive, and V1.3."""
    img = Image.new("RGB", (320, 256), WHITE)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    ox, oy = 92, 60                                   # the drawing's top left

    def p(points):
        return [(ox + x, oy + y) for x, y in points]

    # The disk, tipped a little: its shell, the shutter with its window, the label with Workbench's name.
    a = math.radians(-14)
    c, s = math.cos(a), math.sin(a)

    def disk(points):
        return p([(66 + x * c - y * s, 50 + x * s + y * c) for x, y in points])
    d.polygon(disk([(-38, -40), (38, -40), (38, 40), (-34, 40), (-38, 36)]), fill=DISK_BLUE, outline=BLACK)
    d.polygon(disk([(-18, -40), (18, -40), (18, -12), (-18, -12)]), fill=METAL, outline=BLACK)
    d.polygon(disk([(2, -36), (10, -36), (10, -16), (2, -16)]), fill=DISK_BLUE, outline=BLACK)
    d.polygon(disk([(-30, 2), (30, 2), (30, 40), (-30, 40)]), fill=WHITE, outline=BLACK)
    label = Image.new("L", (60, 24), 0)
    dl = ImageDraw.Draw(label)
    dl.fontmode = "1"
    dl.text((30, 7), "AMIGA", font=pixel_font("timesbd.ttf", 11), fill=255, anchor="mm")
    dl.text((30, 18), "Workbench", font=pixel_font("arial.ttf", 9), fill=255, anchor="mm")
    label = label.rotate(14, resample=Image.NEAREST, expand=True)
    lx, ly = disk([(6, 22)])[0]
    img.paste(BLACK, (round(lx - label.width / 2), round(ly - label.height / 2)), label)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"

    # The hand, from the lower left: the wrist and its cuff, the palm, the fingertips curled round the disk's left
    # edge, the thumb across its front.
    outline = dict(fill=WHITE, outline=BLACK, width=2)
    d.polygon(p([(4, 156), (22, 108), (46, 116), (30, 162)]), **outline)
    d.line(p([(16, 124), (40, 132)]), fill=BLACK, width=2)
    d.polygon(p([(22, 110), (16, 88), (18, 62), (30, 50), (44, 56), (52, 92), (48, 118)]), **outline)
    for x, y in ((26, 52), (24, 64), (24, 76), (26, 88)):
        d.ellipse([ox + x, oy + y - 6, ox + x + 22, oy + y + 6], **outline)
    d.polygon(p([(40, 114), (44, 100), (52, 88), (62, 78), (70, 76), (72, 84), (64, 96), (56, 118)]), **outline)
    d.line(p([(64, 80), (68, 86)]), fill=BLACK, width=2)
    d.text((ox + 110, oy + 122), "V1.3", font=pixel_font("arialbi.ttf", 15), fill=BLACK, anchor="mm")
    return img


def copper(d, top, bottom, stops):
    """The copper's sky: a colour every two lines from top to bottom, graded through stops (t, colour), in the
    Amiga's 16 levels a channel."""
    for y in range(top, bottom, 2):
        t = (y - top) / (bottom - top)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t0 <= t <= t1:
                colour = mix(c0, c1, (t - t0) / (t1 - t0))
        d.rectangle([0, y, W, y + 1], fill=tuple(v // 16 * 16 for v in colour))


def planet(d, cx, cy, r=50):
    """The ringed planet, its middle at (cx, cy), r its radius."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(240, 112, 48))
    d.ellipse([cx - 0.88 * r, cy - 0.92 * r, cx + 0.72 * r, cy + 0.52 * r], fill=(255, 160, 80))
    d.arc([cx - 1.64 * r, cy - 0.28 * r, cx + 1.64 * r, cy + 0.28 * r], 160, 380, fill=(255, 240, 208),
          width=max(1, round(3 * r / 50)))


def floor(img, horizon, along=0.0, into=0.0):
    """The tiled floor from the horizon down, its rows narrowing with distance (the demo scene's favourite), moved
    `along` to the left and `into` towards the viewer, in its own units."""
    z = 400.0 / (np.arange(H - horizon) + 4.0)                   # each row's distance into the screen
    u = (np.arange(W) - W / 2)[None, :] * z[:, None] / 64.0 + along
    tile = (np.floor(u / 8.0) + np.floor((z[:, None] + into) / 6.0)).astype(int) % 2
    pixels = np.array(img)
    pixels[horizon:] = np.array(FLOOR, np.uint8)[tile]
    return Image.fromarray(pixels)


@lru_cache(maxsize=None)
def title_layers():
    """The title's letters (a mask), their dark outline, and the chrome they're filled with."""
    mask = Image.new("L", (W, 80), 0)
    dm = ImageDraw.Draw(mask)
    dm.fontmode = "1"
    dm.text((W / 2, 40), "ODYSSEY", font=pixel_font("ariblk.ttf", 46), fill=255, anchor="mm")
    chrome = gradient((W, 80), [(0.0, (180, 240, 255)), (0.45, (255, 255, 255)), (0.5, (40, 48, 128)),
                                (0.75, (120, 96, 200)), (1.0, (255, 208, 120))]).convert("RGB")
    return mask, mask.filter(ImageFilter.MaxFilter(5)), chrome


def title(t=0):
    """Odyssey's title screen, 320 x 256, t frames after it came up: copper bars graded to the horizon with two bright
    bars rolling through them, a ringed planet, the ship over the tiled floor running towards the viewer, the title in
    chrome with a glint crossing it every GLINT frames, PRESS SPACE TO START blinking."""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    copper(d, 0, HORIZON, SKY)
    for k, colour in enumerate(BARS):
        y = round(HORIZON / 2 - 6 + 56 * math.sin(2 * math.pi * t / 90 + k * math.pi))
        for j in range(12):
            d.line([(0, y + j), (W, y + j)], fill=tuple(round(c * (1 - abs(j - 5.5) / 6)) // 16 * 16 for c in colour))
    rng = random.Random(500)
    for k in range(90):
        x, y, blue = rng.randrange(W), rng.randrange(HORIZON - 40), rng.random() < 0.5
        if (t // 6 + k) % 9:                                   # now and then a star blinks off
            d.point((x, y), fill=(160, 176, 255) if blue else WHITE)
    planet(d, 250, 142)
    img = floor(img, HORIZON, into=0.8 * t)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    d.line([(0, HORIZON), (W, HORIZON)], fill=(255, 208, 128))
    y = 150 + round(2 * math.sin(2 * math.pi * t / 45))
    ship(d, 116, y, 2.2, WHITE, (255, 176, 48))
    for k in range(4):
        d.line([(40 - k * 10, y - 4 + k * 3), (84 - k * 6, y - 4 + k * 3)], fill=(255, 208, 128), width=2)
    mask, edge, chrome = title_layers()
    img.paste((16, 0, 48), (0, 8), edge)
    img.paste(chrome, (0, 8), mask)
    x = (t % GLINT) * 8 - 60
    band = Image.new("L", (W, 80), 0)
    ImageDraw.Draw(band).polygon([(x, 0), (x + 14, 0), (x - 10, 80), (x - 24, 80)], fill=255)
    img.paste(WHITE, (0, 8), ImageChops.multiply(band, mask))
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    if (t // 15) % 2 == 0:
        d.text((W / 2, 230), "PRESS SPACE TO START", font=pixel_font("arialbd.ttf", 12), fill=(255, 240, 64),
               anchor="mm")
    d.text((W / 2, 246), "© ODYSSEY LAUNCHER", font=pixel_font("arial.ttf", 9), fill=(208, 192, 255), anchor="mm")
    return img


def decrunch(f):
    """The loader decrunching the game: the background's colour changed every few lines as it works, afresh each
    frame (f seeds it)."""
    rng = random.Random(f)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    y = 0
    while y < H:
        h = rng.choice((1, 1, 2, 2, 3, 4, 6, 8))
        d.rectangle([0, y, W, y + h - 1], fill=tuple(rng.randrange(16) * 17 for _ in range(3)))
        y += h
    return img


def faded(raster, level):
    """A picture faded to level (0 to 1) in the Amiga's 16 steps, as a palette fade does."""
    k = round(15 * min(1.0, max(0.0, level))) / 15
    return raster if k == 1 else raster.point(lambda v: round(v * k))


def glass_image(raster):
    """The glass at VIDEO_PX: the tube's dark border, the 320 x 256 picture in its middle (doubled, then fitted)."""
    image = Image.new("RGB", L.VIDEO_PX, (22, 24, 23))
    picture = raster.resize((640, 512), Image.NEAREST).resize(L.RASTER, Image.LANCZOS)
    image.paste(picture, ((L.VIDEO_PX[0] - L.RASTER[0]) // 2, (L.VIDEO_PX[1] - L.RASTER[1]) // 2))
    return image


# ---- The floppy ------------------------------------------------------------------------------------------------------

def disk_side(rect, label):
    """One side of the floppy, seen looking at it, its shutter's edge to the left: the shell, the shutter (its window
    showing the disk), and either the label (the label side) or the hub (the other)."""
    blue = rgb(L.COLOURS["disk"])
    reg = Region(rect, L.DISK["length"], L.DISK["width"], blue)
    reg.rect_(0.0, 0.0, 94.0, 90.0, shade(blue, 0.06), r=2.0)
    reg.rect_(0.0, 15.0, 36.0, 75.0, shade(blue, -0.18))           # the shutter's track
    reg.rect_(0.0, 19.0, 32.0, 71.0, (200, 204, 210))               # the shutter
    reg.rect_(0.5, 19.5, 31.5, 22.0, (225, 228, 232))
    reg.rect_(8.0, 37.0, 27.0, 53.0, (40, 38, 44), r=1.5)           # its window, the disk's brown showing
    reg.rect_(9.5, 38.5, 25.5, 51.5, (92, 64, 44), r=1.0)
    reg.circle(91.0 - 3.0, 4.0 + 3.0, 2.2, (16, 16, 20))           # the write-protect hole
    if label:
        art = Image.new("RGB", (780, 515), (246, 244, 236))
        da = ImageDraw.Draw(art)
        band = gradient((780, 250), [(0.0, (24, 12, 72)), (1.0, (120, 40, 140))]).convert("RGB")
        art.paste(band, (0, 0))
        dband = ImageDraw.Draw(art)
        dband.ellipse([610, 150, 730, 270], fill=(240, 112, 48))
        ship(dband, 190, 170, 3.2, (255, 255, 255), (255, 176, 48))
        da.text((390, 82), "ODYSSEY", font=pixel_font("ariblk.ttf", 120), fill=(255, 228, 92), anchor="mm",
                stroke_width=5, stroke_fill=(70, 20, 10))
        da.text((390, 318), "AMIGA  ·  DISK 1 OF 1", font=pixel_font("arialbd.ttf", 46), fill=(40, 40, 60),
                anchor="mm")
        da.line([(60, 372), (720, 372)], fill=(180, 176, 168), width=4)
        da.line([(60, 432), (720, 432)], fill=(180, 176, 168), width=4)
        da.text((390, 476), "© ODYSSEY LAUNCHER", font=pixel_font("arial.ttf", 34), fill=(110, 108, 120), anchor="mm")
        art = art.rotate(90, expand=True)              # it reads with the shutter at the top
        reg.rect_(39.0, 5.5, 92.0, 84.5, (230, 228, 220), r=1.2)
        x0, y0, x1, y1 = reg.box(40.0, 6.5, 91.0, 83.5)
        reg.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
        reg.poly([(3.0, 6.0), (8.0, 3.5), (8.0, 8.5)], shade(blue, 0.3))  # the arrow: this edge goes in first
    else:
        cx, cy = 52.0, 45.0
        reg.circle(cx, cy, 14.5, shade(blue, -0.25))
        reg.circle(cx, cy, 12.5, (176, 180, 186))
        reg.circle(cx, cy, 11.0, (196, 200, 206))
        reg.rect_(cx - 2.2, cy - 2.2, cx + 2.2, cy + 2.2, (30, 30, 34))
        reg.rect_(cx + 4.0, cy + 2.0, cx + 8.0, cy + 6.5, (30, 30, 34))
        reg.rect_(86.0, 79.0, 91.0, 86.0, (230, 230, 232), r=0.6)  # the write-protect tab
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, image in (("amiga_print.png", print_atlas()), ("amiga_screen.png", glass_image(kickstart()))):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
