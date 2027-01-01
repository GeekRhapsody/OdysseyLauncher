"""Draws the printing of the Type X card, and its screen at rest, for typex.py. typex_layout.py has the sizes, the regions and the colours.

typex_print.png: the columns' stripes with the cabinet's name, the front with its speakers and labels, the title panel, the control panel's red overlay and
the coin's sticker, the lit instructions, the doors, the back, and the swatches plain parts take their colour from. typex_still.png: the game's title, the
video's first frame.

The cabinet's name is drawn from outlines measured on Taito's flyer, and Taito's mark from strokes measured in a photograph of one on a wall: I found no public
domain file of either. The instructions were a game's own, so they are the made-up Voltcrown's. Run it with the system Python (Pillow, NumPy, SciPy), after
tools/made-up-games has made its library and paintings.py the typex_volt_* paintings:

    python tools/console-models/typex_print.py artifacts/made-up-games artifacts/console-paintings artifacts/typex
"""

import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import typex_layout as L  # noqa: E402
from arcade_kit_print import Face, swatches  # noqa: E402
from candy_print import blend, box_points, ink, wash  # noqa: E402
from hd_screens import edged  # noqa: E402
from typex_screens import Screens  # noqa: E402

C = L.COLOURS
INK, WHITE, SILVER, RED = (20, 20, 23), (250, 250, 248), (214, 208, 206), (196, 18, 44)

# The cabinet's name, each letter an outline: (along, up) in the flyer's pixels, its letters' feet at 0; 766 long with the line under it
NAME = [[(0, 101), (31, 101), (71, 29), (107, 101), (139, 101), (71, -29)], [(158, 101), (237, 101), (237, 78), (184, 78), (184, 63), (229, 63), (229, 40), (184, 40), (184, 22), (245, 22), (245, 0), (158, 0)],
        [(260, 101), (290, 101), (309, 29), (350, 142), (387, 29), (408, 101), (436, 101), (389, -43), (348, 69), (308, -43)], [(459, 101), (489, 101), (489, 22), (541, 22), (541, 0), (459, 0)], [(558, 101), (588, 101), (588, 0), (558, 0)],
        [(616, 101), (655, 101), (674, 73), (693, 101), (733, 101), (694, 51), (738, 0), (725, -29), (674, 37), (623, -29), (610, 0), (655, 51)]]
NAME_LONG = 738.0
# Taito's mark in strokes, its letters' feet at 0 and its T 16 high: outlines, then the dot on its i and the ring of its o
MARK = [[(0, 16), (19, 16), (19, 12.4), (0, 12.4)], [(7.4, 13), (11.4, 13), (11.4, 0), (7.4, 0)], [(14.5, 0), (20.5, 0), (31.5, 14.4), (27.6, 17.4)], [(26, 0), (38.4, 0), (32.2, 11.6)], [(41, 0), (45, 0), (45, 14.6), (41, 14.6)],
        [(47.4, 16), (67, 16), (67, 12.4), (47.4, 12.4)], [(55.2, 13), (59.2, 13), (59.2, 0), (55.2, 0)]]
MARK_LONG = 91.0


def name(reg, place, fill, line=True):
    """The cabinet's name: place(along, up) puts a point of it, in the flyer's pixels from its middle, on the face."""
    ink(reg, [(letter,) for letter in NAME], lambda a, b: place(a - NAME_LONG / 2, b), fill)
    if line:
        ink(reg, [([(-16, 3), (754, 3), (754, -2), (-16, -2)],)], lambda a, b: place(a - NAME_LONG / 2, b), fill)


def taito(reg, place, fill):
    """Taito's mark: place(along, up) puts a point of it, in its own units from its middle and its feet, on the face."""
    ring = [[(78.5 + rx * math.cos(a), 8.0 + ry * math.sin(a)) for a in (math.radians(15 * k) for k in range(24))] for rx, ry in ((12.5, 9.8), (8.0, 5.6))]
    dot = [(43.0 + 3.7 * math.cos(a), 20.6 + 3.7 * math.sin(a)) for a in (math.radians(30 * k) for k in range(12))]
    ink(reg, [(shape,) for shape in MARK] + [(dot,), tuple(ring)], lambda a, b: place(a - MARK_LONG / 2, b), fill)


def side(which):
    """A side: each column's stripe, red at its back edge and fading through magenta into the white, behind it two fine lines, and the name."""
    reg = Face(L, f"side_{which}", C["side"])
    way = 1 if which == "right" else -1
    for (front_, back_), (foot, top) in zip(L.STRIPES, ((L.LOW_JOINT, L.HIGH_JOINT), (L.FOOT, L.WAIST))):
        (y0, z0), (y1, z1) = back_
        run = (y1 - y0) / (z1 - z0)

        def colour(x, v, y0=y0, z0=z0, run=run):
            deep = y0 + (v - z0) * run - way * x                                   # how far in front of the white's back edge
            return blend([(0, C["side"]), (5.2, C["side"]), (5.6, (196, 120, 130)), (7.0, (196, 120, 130)), (7.4, C["side"]), (13.0, C["side"]), (13.8, (190, 20, 40)), (30.0, (200, 18, 46)), (38.0, (208, 48, 88)),
                          (48.0, (214, 110, 150)), (59.0, (212, 176, 194)), (66.0, C["side"])], deep)
        high = top - 14.0 if top == L.HIGH_JOINT else top
        edge = [(way * (y0 + (z - z0) * run - a), z) for a, z in ((-6.0, foot - 8.0), (80.0, foot - 8.0), (80.0, high), (-6.0, high))]
        wash(reg, edge, colour)
    (y0, z0), (y1, z1) = L.STRIPES[0][1]
    long = math.hypot(y1 - y0, z1 - z0)
    dy, dz = (y1 - y0) / long, (z1 - z0) / long
    low, high = L.WORD["z"]
    size = (high - low) / dz / NAME_LONG
    middle = (low + high) / 2

    def place(a, b):
        up_, out = (a if which == "right" else -a) * size, 9.0 + (b + 29.0) * size * 1.35     # its letters stand up from the white towards the front
        y, z = y0 + (middle - z0) * dy / dz + up_ * dy - out * dz, middle + up_ * dz + out * dy
        return way * y, z
    name(reg, place, (236, 235, 231), line=False)
    return reg


def speaker(reg, x, s, r, cone):
    """A speaker behind its punched grille, in its ring."""
    reg.dot(x, s, r + 9, (22, 22, 25))
    reg.dot(x, s, r + 7, (50, 51, 55))
    reg.dot(x, s, r, (18, 18, 20))
    if cone:
        for share, tone in ((0.86, (34, 34, 35)), (0.62, (54, 52, 48)), (0.36, (84, 80, 72)), (0.16, (60, 58, 54))):
            reg.dot(x, s, r * share, tone)
    else:
        reg.dot(x, s, r * 0.94, (38, 39, 42))
        reg.dot(x, s, r * 0.55, (28, 28, 31))


def front():
    """The black front round the screen: the plates and their joints, the four speakers and the two labels."""
    reg = Face(L, "front", C["body"])
    reg.soft([(-362, 420), (362, 420), (362, 772), (-362, 772)], (46, 47, 51), 90.0)
    half, (s0, s1) = L.OPENING["x"], L.OPENING["s"]
    (low, high), across = L.SEAMS["high"], L.SEAMS["x"]
    reg.box_(-362, 362, low, high, (43, 44, 48))
    reg.box_(-362, 362, high, 790, (62, 63, 68))
    for line in ([(-362, low), (362, low)], [(-362, high), (362, high)], [(-across, low), (-across, high)], [(across, low), (across, high)], [(-362, L.SEAMS["low"]), (362, L.SEAMS["low"])]):
        reg.seam(line, (24, 24, 27), 2.6)
    reg.box_(-half - 4, half + 4, s0 - 4, s1 + 4, (20, 20, 23))
    for (x, s, r), cone in ((L.SPEAKERS["top"], False), (L.SPEAKERS["low"], True)):
        speaker(reg, -x, s, r, cone)
        speaker(reg, x, s, r, cone)
    x0, x1, v0, v1 = L.LABELS["left"]
    reg.box_(x0, x1, v0, v1, (226, 224, 214))
    reg.box_(x0, x0 + 26, v0, v1, (232, 206, 40))
    for k in range(3):
        reg.seam([(x0 + 32, v1 - 5 - 5 * k), (x1 - 6 - 9 * k, v1 - 5 - 5 * k)], (150, 148, 142), 1.8)
    x0, x1, v0, v1 = L.LABELS["right"]
    reg.box_(x0, x1, v0, v1, (228, 226, 222), r=6.5)
    for k in range(4):
        reg.box_(x0 + 9 + 13 * k, x0 + 17 + 13 * k, v0 + 4, v1 - 4, (196, 120, 126))
    return reg


def title():
    """The clear red title panel, a little paler towards its top, where the room shows through it, with the cabinet's name and the fine lines at its
    foot. It stands in the arch's shade, so it's drawn brighter than it's to look."""
    reg = Face(L, "title", (242, 20, 50))
    z0, z1 = L.TITLE["z"]
    wash(reg, box_points(-362, 362, z0 - 8, z1 + 30), lambda x, v: blend([(0.0, (206, 10, 36)), (0.5, (242, 20, 50)), (1.0, (255, 38, 70))], (v - z0) / (z1 - z0) + 0.12 * np.sin(x / 190.0 + 1.0)))
    for v, tone in ((z0 + 24, (222, 110, 122)), (z0 + 17, (118, 6, 24)), (z0 + 6, (106, 4, 20))):
        reg.seam([(-362, v), (362, v)], tone, 2.0)
    size = 146.0 / NAME_LONG
    name(reg, lambda a, b: (a * size + 1.6, z0 + 27.5 + b * size), (120, 10, 30), line=False)
    name(reg, lambda a, b: (a * size, z0 + 29.0 + b * size), (250, 236, 236), line=False)
    return reg


def panel():
    """The control panel: the red overlay with the two names, its joint, and the sticker beside the coin's slot."""
    reg = Face(L, "panel", C["panel"])
    x0, x1, v0, v1 = L.OVERLAY
    reg.box_(x0 - 1.5, x1 + 1.5, v0 - 1.5, v1 + 1.5, (86, 30, 32))

    def red(x, v):
        t = (v - v0) / (v1 - v0)
        return blend([(0, (150, 12, 20)), (0.55, (176, 16, 24)), (0.9, (196, 24, 32)), (1, (204, 34, 42))], t) * (1 - 0.06 * np.abs(x / 350.0)[..., None])
    wash(reg, box_points(x0, x1, v0, v1), red)
    reg.seam([(x0, v1 - 21), (x1, v1 - 21)], (216, 70, 76), 1.4)
    size = 68.0 / NAME_LONG
    name(reg, lambda a, b: (-252.0 + a * size, 149.0 + b * size), (226, 190, 190), line=False)
    taito(reg, lambda a, b: (307.0 + a * 0.30, 156.0 + b * 0.30), (238, 214, 214))
    for x in (x0 + 9, -116.0, 112.0, x1 - 9):
        reg.dot(x, v0 + 9, 4.6, (120, 10, 16))
    reg.seam([(-374, 183), (374, 183)], (18, 18, 20), 3.0)
    a0, a1, b0, b1 = L.STRIP
    reg.box_(a0 - 6, a1 + 6, b0 - 5, b1 + 5, (20, 20, 23), r=2)
    (x, v) = L.STICKS["p1"]
    reg.dot(x, v, 30.6, (226, 224, 218))
    reg.dot(x, v, 27.2, (52, 52, 56))
    x, v = L.BUTTONS["start"][0]
    reg.text("START", "arialbd.ttf", 6.4, *reg.at(x, v - 21), (236, 206, 206))
    x0, x1, v0, v1 = L.STICKER
    reg.box_(x0, x1, v0, v1, (242, 232, 226), r=4)
    reg.box_(x0 + 13, x1 - 12, v1 - 34, v1, (226, 60, 84))
    reg.box_(x0 + 26, x1 - 26, v1 - 34, v1, (236, 110, 122))
    reg.dot(x0 + 22, v1 - 29, 13.4, (246, 234, 226))
    reg.text("100", "ariblk.ttf", 19.0, *reg.at((x0 + x1) / 2 + 7, v0 + 26), RED)
    reg.text("¥", "arialbd.ttf", 15.0, *reg.at(x0 + 12, v0 + 25), RED)
    reg.text("INSERT COIN", "arialbd.ttf", 8.6, *reg.at((x0 + x1) / 2, v0 + 8), RED)
    return reg


def strip(screens):
    """The instructions under their clear cover, lit: the game's name, then a card for each of its moves."""
    reg = Face(L, "strip", (250, 249, 244))
    x0, x1, v0, v1 = L.STRIP
    reg.box_(x0, x0 + 150, v0 - 4, v1 + 4, (34, 26, 66))
    mark = edged(screens.logo, (255, 255, 255), 2)
    reg.stamp(mark, x0 + 76, (v0 + v1) / 2, 134)
    wide = (x1 - x0 - 156) / 7
    tones = ((40, 150, 200), (196, 40, 50), (226, 130, 30), (120, 60, 170), (30, 140, 120), (196, 40, 50), (40, 150, 200))
    for k, ((fighter, pose), tone) in enumerate(zip((("juno", 3), ("juno", 4), ("juno", 10), ("juno", 13), ("sable", 4), ("juno", 16), ("juno", 17)), tones)):
        x = x0 + 154 + wide * k
        reg.box_(x, x + wide - 4, v0 + 3, v1 - 3, (255, 255, 255))
        reg.box_(x, x + wide - 4, v1 - 13, v1 - 3, tone)
        cel = getattr(screens, fighter)[pose][0]
        high = 46.0 * cel.height / 400.0
        across = high * cel.width / cel.height
        reg.stamp(cel, x + 6 + across / 2, v0 + 10 + high / 2, across)
        for n in range(4):
            reg.seam([(x + wide - 26, v0 + 46 - 9 * n), (x + wide - 9 - 4 * (n % 2), v0 + 46 - 9 * n)], (120, 120, 126), 2.2)
    return reg


def doors_():
    """The box under the panel: the big door and the two small ones, and the coin return."""
    reg = Face(L, "doors", C["body"])
    for x0, x1, z0, z1 in L.DOORS:
        reg.box_(x0 - 2.4, x1 + 2.4, z0 - 2.4, z1 + 2.4, (18, 18, 20))
        reg.box_(x0, x1, z0, z1, (41, 42, 46))
    x0, x1, z0, z1 = L.RETURN
    reg.box_(x0 - 2, x1 + 2, z0 - 2, z1 + 2, (54, 55, 59))
    reg.box_(x0, x1, z0, z1, (10, 10, 12))
    reg.box_(232, 252, 446, 452, (196, 196, 198))
    return reg


def back():
    """The back, as the one on a later Vewlix is laid out, seen from behind: two hand-holds, a fan over the waist and one under it, the service door and its slots."""
    reg = Face(L, "back", C["body"])
    for line in ([(-400, L.ARCH), (400, L.ARCH)], [(-330, 880), (330, 880)], [(-60, 640), (-60, 880)], [(-110, 90), (-110, 560)], [(-110, 560), (330, 560)]):
        reg.seam(line, (18, 18, 20), 4.0)
    for x in (-180, 180):
        reg.box_(x - 62, x + 62, 1010, 1066, (56, 57, 61), r=4)
        reg.box_(x - 52, x + 52, 1018, 1058, (14, 14, 16), r=3)
    for z in (770, 400):
        reg.dot(-215, z, 62, (16, 16, 18))
        for r in (54, 40, 26):
            reg.dot(-215, z, r, (74, 75, 79))
            reg.dot(-215, z, r - 6, (20, 20, 22))
        reg.dot(-215, z, 10, (74, 75, 79))
    for k in range(5):
        for x in (70, 200):
            reg.box_(x - 46, x + 46, 380 + 20 * k, 387 + 20 * k, (16, 16, 18), r=2)
    reg.dot(20, 510, 9, (150, 152, 156))
    return reg


def pill():
    """Taito's mark on its red plate, on the white end pieces."""
    reg = Face(L, "pill", C["side"])
    reg.box_(0.5, 59.5, 0.5, 14.5, RED, r=6.5)
    taito(reg, lambda a, b: (30.0 + a * 0.44, 3.4 + b * 0.44), WHITE)
    return reg


def main(made_up, paintings, out):
    os.makedirs(out, exist_ok=True)
    screens = Screens(made_up, paintings)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["body"])
    for reg in (front(), panel(), title(), strip(screens), doors_(), side("right"), side("left"), back(), pill()):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "typex_print.png"), optimize=True)
    screens.frame(0).save(os.path.join(out, "typex_still.png"), optimize=True)
    print(f"Type X: typex_print.png, typex_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
