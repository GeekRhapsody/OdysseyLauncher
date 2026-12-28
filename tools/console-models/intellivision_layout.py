"""The Intellivision set's measurements, shared by intellivision_print.py (which draws its printing) and intellivision.py (which builds it).
Plain Python: Blender's Python imports it too.

Mattel's Intellivision (1979), the Master Component, and its two hand controllers. Millimetres: x and y from the console's middle (left to
right, front to back), z up from the table. Solved from Evan-Amos's photographs on Wikimedia Commons (public domain): the front left, front
right and back right ones together gave their cameras and the console, to 1.4 to 1.5 pixels (median) of 1,920. Scaled to its 15.5 inches
across, which a Georgia Tech archive records (its 9 inches deep comes out 2% more). A controller was measured in its dock in the same
photographs, by its keys, then met by two of it lying free; the cartridge's size is the Science Museum Group's.

The console: a brown case, its front and back bowed a little and each with a wood grain panel, on a narrower dark base with the cartridge
slot in its right side. In its level top are sunk two gold plates, the vents, and the two docks the controllers lie in, flush, their discs
at the ends; the left one's is out in front of the console on its coiled cord.

One texture (ATLAS square, REGIONS, each a window of the model in VIEWS, and SWATCHES).
"""

import math
import os
import re

from colecovision_layout import plastic  # noqa: F401  (the light baked into dark plastic)

GOLD, TOP, SEAM = 57.5, 61.5, 28.0
# The case from its seam up: z, half its width, half its depth at the corners. Its front and back bow out by BOW at the middle.
SHELL = ((SEAM, 198.0, 113.0), (37.5, 196.4, 113.0), (45.5, 193.8, 112.8), (54.0, 190.6, 112.0), (58.0, 189.0, 110.6), (60.3, 187.0, 108.0), (TOP, 183.6, 104.0))
BOW, CORNER = 5.5, 6.0
BASE = ((0.0, 189.6, 87.5), (1.2, 190.6, 88.6), (7.0, 192.4, 90.0), (14.5, 194.0, 92.6), (19.6, 195.4, 98.0), (21.8, 196.2, 105.0), (23.6, 196.9, 110.6), (25.0, 197.3, 112.4), (SEAM - 0.4, 197.6, 112.6))
WOOD = dict(top=(184.6, 54.2), foot=(192.0, 28.4))                          # half its width and its height, along each edge

# The gold plates (x0, x1, y0, y1): the way the case slopes down to them (how far out, z).
PLATES = dict(front=(-178.5, 178.5, -91.4, -46.4), back=(-178.5, 178.5, 46.4, 91.4))
RIM = ((0.2, GOLD - 1.0), (0.5, 58.6), (1.6, 60.2), (3.0, 61.1), (4.8, TOP))
WELL = (84.6, 174.6, -85.0, -65.3)                                          # the switches', in the front plate
WELL_FLOOR = GOLD - 3.7
RESET = dict(box=(86.2, 110.8, -81.4, -67.9), top=GOLD + 2.5)
POWER = dict(box=(145.0, 169.4, -82.6, -69.0), ridge=(155.2, 159.3), top=GOLD - 0.4, high=GOLD + 2.0, travel=3.6)
VENTS = dict(pitch=5.63, count=11, width=3.9, y=(9.4, 36.1), bar=24.6)

DOCK = dict(x=37.8, y=36.0, ledge=47.6, side=49.6, well=(41.0, 142.0, 23.5), floor=33.5)   # from its inner end out; the well: x0, x1, half its width
SLOT = dict(y=37.6, z=(8.0, 31.0), deep=78.0)

# A controller in its own frame: a across (to the 3's side), b up to its cord from the middle of its keys, c up from its face.
PAD = dict(half=34.3, b=(-91.4, 56.6), thick=12.6, at=96.4)                 # at: the docked one's keys' middle, from the console's
PAD_ROWS = ((-12.6, 2.6, -2.6), (-10.0, 2.0, -3.4), (-9.6, 0.0, -5.6), (-4.4, 0.0, -4.6), (-1.5, 0.4, -2.0), (-0.4, 1.2, -0.4), (0.0, 2.6, 1.6))   # c, how far in its sides and its disc's end are
KEYS = dict(across=15.45, along=15.42, block=6.6, cap=5.4)                  # half a key's black square and its cap
KEY_PLATE = dict(half=(24.0, 32.4), r=3.0, c=0.9)
BEZEL = ((29.8, 37.0, 8.0, -0.4), (29.8, 37.0, 8.0, 1.2), (29.0, 36.2, 7.4, 3.2), (27.8, 35.0, 6.6, 4.2), (26.6, 34.2, 5.6, 4.0), (24.0, 32.4, 3.0, 0.9))   # half its width and length, corner, c
DISC = dict(b=-65.4, r=17.6, top=3.9,
            collar=((25.6, -0.1), (24.0, 0.4), (22.6, 1.5), (21.2, 2.3), (20.0, 2.5), (19.2, 2.0), (18.9, 0.1)))
BUTTONS = dict(b=((3.0, 14.0), (-15.0, -4.0)), out=1.3, c=(-8.2, -3.4))     # the two on each side

CART = dict(size=(90.0, 66.0, 16.0), slope=(12.0, 5.0), out=38.0, label=(58.0, 14.0), grips=(20.0, 4, 4.6))   # the end's slope: how long, how high its foot; how far it stands out seated

YAW, PITCH = -16.0, 40.0                                                    # the card's turn (its right end to the viewer) and tip
PAD_AT, PAD_TURN = (-150.0, -160.0), 20.0                                   # the free controller's keys' middle as the card shows it, x and y after YAW; its turn
# The free controller's cord: its wire's, its coil's and its core's radius, a turn's length; the way it runs, in the console's frame, from the controller's end.
CORD = dict(wire=2.05, coil=9.2, core=7.6, pitch=7.6, sides=6, steps=12)
CORD_PATH = ((-203.0, -114.0, 13.0), (-208.5, -84.0, 17.0), (-210.0, -56.0, 23.0), (-210.0, -30.0, 40.0), (-204.0, -13.0, 64.0), (-188.0, -7.0, 76.0),
             (-166.0, -7.0, 70.0), (-148.0, -10.0, 56.0), (-134.0, -12.0, 44.0))


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def key_middles():
    """The twelve keys' names and middles."""
    names = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "clear", "0", "enter")
    return [(name, (k % 3 - 1) * KEYS["across"], (1.5 - k // 3) * KEYS["along"]) for k, name in enumerate(names)]


def outlines(name):
    """A word's outlines from intellivision_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "intellivision_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z") if loop]


COLOURS = dict(case="#5B4A39", gold="#E5C895", line="#4A3B28", ink="#33291F", grey="#8F7C62", dark="#0E0B09", deep="#241E1A", gap="#625240", floor="#4D3F31", base="#3D3E3C", gloss="#35302D",
               disc="#D4C4A1", key="#C5B692", block="#2B2723", cord="#303032", core="#1E1E20", cart="#38332F", wood="#6D4429", woodDark="#311D12", woodLight="#94633E", white="#EDE6DA", red="#B5342A",
               button="#23211F", switch="#4B423A")

ATLAS = 2048
VIEWS = dict(top=(-192.0, 192.0, -116.0, 116.0), wood=(-193.0, 193.0, SEAM, 54.6), pad=(-99.0, 58.6, -35.0, 35.0), disc=(-18.0, 18.0, -18.0, 18.0), label=(-29.0, 29.0, 0.0, 14.0))
REGIONS = dict(top=(10, 10, 1920, 1160), wood=(10, 1194, 2028, 140), pad=(10, 1358, 1008, 448), disc=(1042, 1358, 252, 252), label=(1318, 1358, 580, 140))
SWATCHES = {name: (1330 + 48 * (k % 12), 1530 + 48 * (k // 12)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
