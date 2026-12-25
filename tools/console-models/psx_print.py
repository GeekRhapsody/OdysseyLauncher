"""The PlayStation's and its controller's printing, for the console theme's PlayStation model (psx.py, psx_pad.py).

Two images, laid out as psx_layout.REGIONS and PARTS say, each region in millimetres as the model's planar UVs map it.
psx_print.png, the console's: the top seen from above (the lid's SONY, PlayStation mark and name and its grip dots, the buttons'
caps and legends, the groove from the lid to OPEN, the compact disc mark on the plate); the memory card's shutter, the 1 and the
2; the back's ports and their names, seen from behind; the disc's label side (a made-up game, Odyssey) and its black data side;
and swatches. psx_pad.png, the controller's: its face, its four buttons' tops, its plug's top, and swatches.

The lettering is the real one: SONY and the coloured mark are ps2_lettering.svg's and PlayStation ps2_logo.svg's (Wikimedia
Commons' logos, public domain as text logos), the compact disc mark compact_disc_logo.svg's; the legends, the numbers and the
controller's own mark are psx_lettering.svg's, traced from public domain photographs. The small words on the back, which no
public domain photograph shows, are set in the same letters (written). Run it with the system Python (Pillow) and ImageMagick:

    python tools/console-models/psx_print.py <out folder>
"""

import functools
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps2_layout  # noqa: E402
import psx_layout as L  # noqa: E402
from n64_print import coverage  # noqa: E402
from ps2_print import drawn, logo  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from snes_print import bar, bounds, fitted, ink  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402
from xbox_print import stamped, swatches  # noqa: E402

CASE = rgb(L.COLOURS["case"])
CAP = tuple(round(c * k) for c, k in zip(CASE, (0.955, 0.965, 1.0)))      # the buttons: a little darker than the case, and bluer
INK = (44, 46, 56)
PAD_CASE, PAD_INK = tuple(round(c * 0.93) for c in CASE), (56, 57, 64)
RED, YELLOW, BLUE, TEAL = (222, 48, 44), (238, 176, 32), (38, 128, 208), (44, 182, 172)
TONES = dict(case=CASE, led=(70, 255, 90), dark=rgb(L.COLOURS["dark"]), lens=(70, 120, 255), metal=(176, 178, 184), red=(196, 52, 48), white=(226, 224, 218),
             yellow=(238, 196, 40), black=(12, 12, 14), sled=(58, 60, 64), frame=shade(CASE, 0.05), gap=(40, 41, 45), shutter=shade(CASE, -0.05), shelf=shade(CASE, 0.06))
PAD_TONES = dict(body=PAD_CASE, black=(38, 39, 43), dark=(12, 12, 14), cable=(58, 58, 60), seam=shade(PAD_CASE, -0.35), arm=(50, 51, 56), small=(66, 67, 71))
SIGNS = dict(triangle=(64, 212, 190), circle=(240, 84, 76), cross=(138, 172, 244), square=(232, 140, 214))


# ---- Lettering -------------------------------------------------------------------------------------------------------

@functools.cache
def letters():
    """The letters of the traced legends, each its loops: a word's loops that overlap across are one letter."""
    found = {}
    for name, word in (("card", "MEMORYCARD"), ("start", "START"), ("select", "SELECT"), ("two", "2"), ("one", "1"), ("open", "OPEN"), ("power", "POWER")):
        groups = []
        for loop in sorted(L.lettering(name), key=lambda one: min(x for x, _ in one)):
            x0, x1 = min(x for x, _ in loop), max(x for x, _ in loop)
            if groups and x0 < groups[-1][0] - 0.05:
                groups[-1] = (max(groups[-1][0], x1), groups[-1][1] + [loop])
            else:
                groups.append((x1, [loop]))
        if len(groups) == len(word):                            # letters that touch are another word's to give
            found.update({c: loops for c, (_, loops) in zip(word, groups) if c not in found})
    return found


STROKES = {"I": [[(0.1, 0.0), (0.1, 1.0)]], "/": [[(0.05, 0.0), (0.6, 1.0)]], "V": [[(0.05, 1.0), (0.45, 0.06), (0.85, 1.0)]],
           "U": [[(0.1, 1.0), (0.1, 0.32), (0.2, 0.12), (0.42, 0.06), (0.64, 0.12), (0.74, 0.32), (0.74, 1.0)]],
           "F": [[(0.1, 0.0), (0.1, 0.93), (0.68, 0.93)], [(0.1, 0.5), (0.6, 0.5)]],
           "(": [[(0.34, -0.12), (0.12, 0.2), (0.12, 0.75), (0.34, 1.08)]], ")": [[(0.06, -0.12), (0.28, 0.2), (0.28, 0.75), (0.06, 1.08)]],
           "~": [[(0.0, 0.35), (0.25, 0.75), (0.5, 0.75), (0.95, 0.2), (1.2, 0.2), (1.45, 0.6)]]}


def write(reg, text, high, middle, colour, wide=None):
    """A word in the console's letters about its middle (across, down), high tall; wide stretches it to a width."""
    out, x = [], 0.0
    for c in text:
        if c == " ":
            x += 0.4 * high
            continue
        if c in STROKES:
            loops = [part for path in STROKES[c] for part in bar([(a * high, b * high) for a, b in path], 0.15 * high)]
        else:
            a, _, low, top = bounds(letters()[c])
            loops = [[((px - a) * high / (top - low), (py - low) * high / (top - low)) for px, py in loop] for loop in letters()[c]]
        loops = [[(px + x, py) for px, py in loop] for loop in loops]
        out.append((loops, c in STROKES))
        x = bounds(loops)[1] + 0.17 * high
    length = x - 0.17 * high
    k = wide / length if wide else 1.0
    for loops, whole in out:
        ink(reg, loops, lambda px, py: (middle[0] + (px - length / 2) * k, middle[1] + high / 2 - py), colour, whole=whole)


def coloured_mark(reg, at, middle, w, h):
    """The PlayStation mark in its colours, w x h about a middle."""
    parts = {name: ps2_layout.lettering(name) for name in ("red", "yellow", "blue", "green")}
    x0, x1, y0, y1 = bounds([loop for loops in parts.values() for loop in loops])
    place = lambda x, y: at(middle[0] + ((x - x0) / (x1 - x0) - 0.5) * w, middle[1] + (0.5 - (y - y0) / (y1 - y0)) * h)  # noqa: E731
    for name, colour in (("yellow", YELLOW), ("blue", BLUE), ("green", TEAL), ("red", RED)):
        ink(reg, parts[name], place, colour)


def wordmark():
    """PlayStation, without the 2 and its registered mark."""
    word = logo("word")
    word = word.crop((0, 0, round(word.width * 0.825), word.height))
    return word.crop(word.getbbox())


# ---- The console's top -------------------------------------------------------------------------------------------------

def at(x, y):
    """A point of the top (x from the middle, y back from the front) in the top region's millimetres."""
    return x + L.WIDTH / 2, L.FRONT_Y + L.DEPTH - y


def top():
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, CASE)
    lx, ly = 0.0, L.LID["y"]
    reg.circle(*at(lx, ly), L.LID["r"] - 1.0, shade(CASE, 0.015))
    x, y, w, h = L.MARKS["sony"]
    stamped(reg, drawn(["sony"]), at(x, y), (w, h), INK)
    x, y, w, h = L.MARKS["mark"]
    coloured_mark(reg, at, (x, y), w, h)
    x, y, w, h = L.MARKS["word"]
    stamped(reg, wordmark(), at(x, y), (w, h), INK)
    for r in L.DOTS["r"]:
        for a in L.DOTS["angles"]:
            dx, dy = at(lx + r * math.cos(math.radians(a)), ly + r * math.sin(math.radians(a)))
            reg.circle(dx + 0.15, dy + 0.2, L.DOTS["size"] / 2, shade(CASE, -0.22))
            reg.circle(dx, dy, L.DOTS["size"] / 2, shade(CASE, 0.35))
    # The groove from the lid's well to OPEN's, on the line between their middles.
    ox, oy = L.BUTTONS["open"][:2]
    d = math.hypot(ox - lx, oy - ly)
    ux, uy = (ox - lx) / d, (oy - ly) / d
    lip = L.BUTTONS["open"][2] + L.BUTTONS["open"][3]
    ends = [at(lx + ux * t, ly + uy * t) for t in (L.WELL["r"] + L.WELL["lip"], d - lip)]
    reg.line(ends, shade(CASE, -0.34), L.GROOVE)
    reg.line([(x + 0.4, y + 0.4) for x, y in ends], shade(CASE, 0.28), 0.3)
    for name, colour in (("power", (86, 210, 178)), ("reset", INK), ("open", (134, 184, 240))):
        x, y, r = L.BUTTONS[name][:3]
        reg.circle(*at(x, y), r + 0.4, CAP)
        loops = L.lettering(name)
        x, y, w = L.LEGENDS[name]
        x0, x1, y0, y1 = bounds(loops)
        h = w * (y1 - y0) / (x1 - x0)
        ink(reg, fitted(loops, x - w / 2, x + w / 2, y - h / 2, y + h / 2), at, colour)
    x, y, w, h = L.MARKS["disc"]
    disc = coverage("compact_disc_logo.svg", None, 300)
    for move, tone in ((0.25, -0.18), (-0.15, 0.26)):
        stamped(reg, disc, at(x + move * 0.5, y - move), (w, h), shade(CASE, tone))
    stamped(reg, disc, at(x, y), (w, h), shade(CASE, 0.08))
    return reg


# ---- The front and the back ------------------------------------------------------------------------------------------

def shutter():
    half, z0, z1, _ = L.PORT["shutter"]
    base = TONES["shutter"]
    reg = Region(L.REGIONS["shutter"], 2 * half, z1 - z0, base)
    z, wide = L.WORD_CARD
    loops = L.lettering("card")
    x0, x1, y0, y1 = bounds(loops)
    h = wide * (y1 - y0) / (x1 - x0)
    ink(reg, fitted(loops, -wide / 2, wide / 2, z - h / 2, z + h / 2), lambda x, y: (x + half, z1 - y), INK)
    reg.rect_(0.0, 0.0, 2 * half, 0.5, shade(base, -0.3))
    for x in (3.4, 2 * half - 3.4):
        reg.rect_(x - 0.5, 0.0, x + 0.5, 4.6, shade(base, 0.12))
        reg.rect_(x + 0.5, 0.0, x + 0.75, 4.7, shade(base, -0.25))
    return reg


def number(name):
    w, h = L.NUMBER
    reg = Region(L.REGIONS[name], w, h, CASE)
    loops = L.lettering(name)
    x0, x1, y0, y1 = bounds(loops)
    ink(reg, loops, lambda x, y: (x - (x0 + x1) / 2 + w / 2, (y0 + y1) / 2 - y + h / 2), INK)
    return reg


def behind(region, view, colour=CASE):
    """A part of the back, and where a point of it is, seen from behind: the console's right end at the left."""
    x0, x1, z0, z1 = view
    return Region(L.REGIONS[region], x1 - x0, z1 - z0, colour), lambda x, z: (x1 - x, z1 - z)


def panel():
    """The ports in their recess under the plate, and their names over it."""
    reg, b = behind("panel", L.PANEL_VIEW)
    half, (z0, z1), floor = L.PANEL["x"], L.PANEL["z"], (154, 154, 150)
    reg.rect_(*b(half, z1), *b(-half, z0), floor, L.PANEL["r"])
    for x0, x1, low, high, pins in ((34.0, 52.0, 13.6, 21.6, 8), (-53.0, -31.8, 13.6, 21.8, 12)):      # SERIAL I/O and AV MULTI OUT
        reg.rect_(*b(x1, high), *b(x0, low), (146, 147, 152), 0.0, (84, 85, 90), 0.35)
        reg.rect_(*b(x1 - 1.5, high - 1.5), *b(x0 + 1.5, low + 1.4), (22, 22, 25))
        for k in range(pins):
            x = x1 - 3.4 - (x1 - x0 - 6.8) * k / (pins - 1)
            reg.rect_(*b(x + 0.3, high - 3.0), *b(x - 0.3, low + 2.6), (206, 164, 96))
    jz = L.JACKS["z"]
    for x in L.JACKS["at"].values():
        reg.circle(*b(x, jz + 0.6), L.JACKS["r"] + 0.7, (70, 70, 72))
    reg.rect_(*b(4.4, 23.2), *b(-1.8, 17.2), (150, 151, 158), 0.0, (84, 85, 90), 0.3)
    reg.circle(*b(1.3, 19.6), 1.2, (16, 16, 18))
    for text, high, x, z, wide in (("SERIAL I/O", 2.2, 43.4, 27.1, 19.0), ("AUDIO OUT", 2.3, 18.4, 30.7, 19.6), ("R", 2.2, 26.7, 27.1, None), ("L", 2.2, 15.2, 27.1, None),
                                   ("(MONO)", 1.5, 9.5, 27.0, 8.6), ("RFU DC OUT", 1.8, -3.0, 31.0, 16.0), ("VIDEO OUT", 2.2, -11.4, 27.4, 19.0), ("AV MULTI OUT", 2.2, -42.7, 27.4, 24.6)):
        write(reg, text, high, b(x, z), INK, wide)
    reg.line([b(1.0, 29.6), b(1.0, 26.2)], INK, 0.35)
    return reg


def parallel():
    """PARALLEL I/O in the right pod's back: the long connector in its metal frame."""
    reg, b = behind("parallel", L.PARALLEL_VIEW)
    (x0, x1), (z0, z1) = L.PARALLEL["x"], L.PARALLEL["z"]
    reg.rect_(*b(x1, z1), *b(x0, z0), shade(CASE, 0.02), L.PARALLEL["r"])
    reg.rect_(*b(x1 - 0.4, 22.6), *b(x0 + 0.4, z0 + 1.0), (28, 28, 31), 1.0)
    reg.rect_(*b(118.0, 29.2), *b(76.0, 23.6), (196, 204, 212), 0.4)                       # the shield over it
    for x in (124.4, 71.0):
        reg.rect_(*b(x + 1.5, 28.6), *b(x - 1.5, 23.0), (176, 180, 184), 1.2)
        reg.circle(*b(x, 27.6), 1.0, (18, 18, 20))
    a, c, low, high = L.PARALLEL["metal"]
    reg.rect_(*b(c, high), *b(a, low), (178, 176, 166), 0.6, (96, 94, 86), 0.3)
    reg.rect_(*b(c - 2.1, high - 1.8), *b(a + 2.1, low + 1.6), (20, 20, 23))
    reg.rect_(*b(c - 8.6, low + 3.4), *b(a + 8.6, low + 1.0), (190, 188, 178))
    for k in range(34):
        x = c - 4.2 - (c - a - 8.4) * k / 33
        reg.rect_(*b(x + 0.3, high - 3.2), *b(x - 0.3, high - 5.2), (112, 108, 98))
    write(reg, "PARALLEL I/O", 2.4, b(98.0, 36.0), INK, 28.0)
    return reg


def power_in():
    """AC IN in the left pod's back: the inlet, its two pins, and the ribs beside it."""
    reg, b = behind("power_in", L.POWER_VIEW)
    (x0, x1), (z0, z1) = L.AC_IN["x"], L.AC_IN["z"]
    reg.rect_(*b(x1 + 0.3, z1 + 0.3), *b(x0 - 0.3, z0 - 0.4), (16, 16, 18), L.AC_IN["r"])
    reg.rect_(*b(x1, z1), *b(x0 + 0.6, z0 + 0.5), (160, 160, 160), L.AC_IN["r"])
    z = (z0 + z1) / 2
    near, far = L.AC_IN["pins"]
    reg.circle(*b(near, z), 4.1, (38, 38, 42))
    reg.rect_(*b(far + 3.4, z + 4.1), *b(far - 4.1, z - 4.1), (38, 38, 42))
    reg.rect_(*b(near + 0.5, z + 2.2), *b(far, z - 2.2), (38, 38, 42))
    for x in (near, far):
        reg.circle(*b(x, z), 1.1, (212, 210, 202))
    for x in (-82.2, -107.3):
        reg.rect_(*b(x + 0.8, 22.6), *b(x - 0.8, 9.4), shade(CASE, 0.14), 0.4)
        reg.rect_(*b(x - 0.8, 22.4), *b(x - 1.2, 9.4), shade(CASE, -0.2))
    write(reg, "~ AC IN", 2.4, b(-94.6, 29.2), INK, 17.0)
    return reg


# ---- The disc ----------------------------------------------------------------------------------------------------------

def label():
    """The disc's label side, seen looking at it: Odyssey's art, its title, the hole and its clear ring."""
    size = 2 * L.DISC["r"]
    art = space((960, 960))
    d = ImageDraw.Draw(art)
    ship(d, 250, 600, 3.6, "#FFFFFF", "#FFB23C")
    d.text((480, 230), "ODYSSEY", font=ImageFont.truetype(FONTS + "ariblk.ttf", 120), fill="#FFE45C", anchor="mm",
           stroke_width=6, stroke_fill="#5A1A08")
    d.text((480, 760), "SCES-01986", font=ImageFont.truetype(FONTS + "arialbd.ttf", 34), fill="#D8D0F0", anchor="mm")
    reg = Region(L.REGIONS["label"], size, size, (0, 0, 0))
    mask = Image.new("L", art.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 959, 959], fill=255)
    art.putalpha(mask)
    reg.img.paste(art.resize(reg.img.size, Image.LANCZOS), (0, 0), art.resize(reg.img.size, Image.LANCZOS))
    c = size / 2
    reg.circle(c, c, 22.0, (225, 228, 232))
    reg.circle(c, c, 18.0, (190, 194, 200))
    reg.circle(c, c, L.DISC["hole"], (30, 30, 32))
    return reg


def data_side():
    """The disc's other side: black, a faint rainbow where the light catches it, the clear ring round the hole."""
    size = 2 * L.DISC["r"]
    reg = Region(L.REGIONS["data"], size, size, (0, 0, 0))
    c = size / 2
    reg.circle(c, c, c, (22, 22, 26))
    sheen = reg.layer()
    d = ImageDraw.Draw(sheen)
    for k, colour in enumerate(((255, 90, 90), (255, 210, 90), (90, 255, 140), (90, 160, 255), (200, 110, 255))):
        d.arc(reg.box(c - 50 + k * 4, c - 50 + k * 4, c + 50 - k * 4, c + 50 - k * 4), 200, 250, fill=colour + (90,),
              width=round(3 * reg.sx))
    reg.over(sheen.filter(ImageFilter.GaussianBlur(2 * reg.sx)))
    reg.circle(c, c, 22.0, (150, 156, 164))
    reg.circle(c, c, 17.0, (120, 124, 130))
    reg.circle(c, c, L.DISC["hole"], (30, 30, 32))
    return reg


# ---- The controller ----------------------------------------------------------------------------------------------------

def pad_at(x, y):
    return x - L.PAD_VIEW[0], L.PAD_VIEW[3] - y


def moulded_line(reg, points, tone=-0.3):
    """A line sunk in the controller's face, closed: its far edge catches the light."""
    points = points + points[:1]
    reg.line([(x + 0.18, y + 0.22) for x, y in points], shade(PAD_CASE, 0.26), 0.3)
    reg.line(points, shade(PAD_CASE, tone), 0.3)


def cross_outline(x):
    """The cross moulded round the d-pad or the buttons, its corners rounded."""
    a, b, r = L.PAD["cross"]
    corners = [(-a, b), (a, b), (a, a), (b, a), (b, -a), (a, -a), (a, -b), (-a, -b), (-a, -a), (-b, -a), (-b, a), (-a, a)]
    out = []
    for i, (u, v) in enumerate(corners):
        for (p, q) in (corners[i - 1], corners[(i + 1) % 12]):
            d = math.hypot(p - u, q - v)
            out.append((x + u + (p - u) * r / d * 0.8, v + (q - v) * r / d * 0.8))
    return out


def pad_face():
    """The controller's face from above: its two discs with the crosses moulded in them, what is printed on the plate between."""
    left, right, near, far = L.PAD_VIEW
    P = L.PAD
    reg = Region(L.PARTS["face"], right - left, far - near, PAD_CASE)
    for side in (-1, 1):
        x = side * P["disc"]
        moulded_line(reg, [pad_at(*p) for p in cross_outline(x)])
        for c, s in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            if side > 0:
                reg.circle(*pad_at(x + P["button"] * c, P["button"] * s), P["hole"], (24, 24, 27))
                continue
            turned = lambda points, c=c, s=s, x=x: [pad_at(x + u * s + v * c, -u * c + v * s) for u, v in points]  # noqa: E731
            reg.poly(turned(L.arm(P["arm_gap"])), (24, 24, 27))
            moulded_line(reg, turned([(-2.1, 14.4), (2.1, 14.4), (0.0, 16.4)]))
    x, y, w, h = P["sony"]
    stamped(reg, drawn(["sony"]), pad_at(x, y), (w, h), PAD_INK)
    x, y, w, h = P["mark"]
    ink(reg, fitted(L.lettering("mark"), x - w / 2, x + w / 2, y - h / 2, y + h / 2), pad_at, PAD_INK)
    x, y, w, h = P["word"]
    stamped(reg, wordmark(), pad_at(x, y), (w, h), PAD_INK)
    for name, (x, y, w) in P["legends"].items():
        loops = L.lettering(name)
        x0, x1, y0, y1 = bounds(loops)
        h = w * (y1 - y0) / (x1 - x0)
        ink(reg, fitted(loops, x - w / 2, x + w / 2, y - h / 2, y + h / 2), pad_at, PAD_INK)
    x, y, w, h = P["select"]
    reg.rect_(*pad_at(x - w / 2 - 0.5, y + h / 2 + 0.5), *pad_at(x + w / 2 + 0.5, y - h / 2 - 0.5), (24, 24, 27), 0.8)
    x, y, w, h = P["start"]
    reg.poly([pad_at(x - w / 2 - 0.5, y + h / 2 + 0.7), pad_at(x + w / 2 + 0.9, y), pad_at(x - w / 2 - 0.5, y - h / 2 - 0.7)], (24, 24, 27))
    return reg


def symbol(name):
    """A button's top, its sign in its colour."""
    r = L.PAD["button_r"]
    reg = Region(L.PARTS[name], 2 * r, 2 * r, PAD_TONES["black"])
    colour, wide = SIGNS[name], 0.62
    if name == "circle":
        reg.circle(r, r, 3.5, None, colour, wide)
    elif name == "square":
        reg.rect_(r - 2.95, r - 2.95, r + 2.95, r + 2.95, None, 0.0, colour, wide)
    elif name == "cross":
        for side in (-1, 1):
            reg.line([(r - 3.0 * side, r - 3.0), (r + 3.0 * side, r + 3.0)], colour, wide)
    else:
        points = [(r, r - 3.9), (r + 3.3, r + 2.1), (r - 3.3, r + 2.1)]
        reg.line(points + points[:2], colour, wide)
        for x, y in points:
            reg.circle(x, y, wide / 2, colour)
    return reg


def plug():
    """The plug's top, its front towards the viewer: SONY and the arrow moulded in it."""
    w, h = 42.0, 29.0
    reg = Region(L.PARTS["plug"], w, h, PAD_CASE)
    for move, tone in ((0.16, -0.2), (-0.12, 0.3), (0.0, 0.04)):
        stamped(reg, drawn(["sony"]), (w / 2 + move * 0.5, 21.4 + move), (16.0, 2.8), shade(PAD_CASE, tone))
    moulded_line(reg, [(w / 2 - 6.4, 6.6), (w / 2, 3.4), (w / 2 + 6.4, 6.6)], -0.22)
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, regions, places, tones in (("print", (top(), shutter(), number("one"), number("two"), panel(), parallel(), power_in(), label(), data_side()), L.SWATCHES, TONES),
                                         ("pad", (pad_face(), *(symbol(sign) for sign in SIGNS), plug()), L.PART_SWATCHES, PAD_TONES)):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE if name == "print" else PAD_CASE)
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        path = os.path.join(out, f"psx_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
