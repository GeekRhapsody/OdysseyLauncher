"""The Atari 7800 set's measurements, shared by atari7800_print.py (which draws its printing) and atari7800.py (which builds it).
Plain Python: Blender's Python imports it too.

The North American Atari 7800 ProSystem (1986) and its ProLine joystick, the CX24. Millimetres. The console's slab is measured in its
own frame: x from its middle (left to right), y back, z up from its flat top; it stands on the table tipped TILT degrees about PIVOT, its
back the higher. Solved from Evan-Amos's photographs on Wikimedia Commons (public domain): the front left and back left ones together
gave their cameras and the slab, to 1.0 and 2.5 pixels (median) of 1,920; the front right one and the one with the joystick then met it
to 2.1 and 1.7. Scaled to the 279 mm of the Computer History Museum's 11 inches. The joystick is measured where it lies on the table
beside the console in the last of them.

The console: a slab rounded at its front and its back, its ends chamfered, on a narrower base whose skirt has the joystick ports and the
difficulty switches in it, under the slab's overhang; across the top the brushed aluminium band, folded over the ends, with its fine
rainbow line and its lettering pressed into it; the keys in a sunk strip along the front; 35 vents over the rounded back.

One texture (ATLAS square, REGIONS, each a window of the model in VIEWS, and SWATCHES).
"""

import math
import os
import re

WIDTH = 279.0
FLAT, END = 136.9, WIDTH / 2                                # half the flat top's width; its ends, past their chamfer
TILT = 9.5                                                  # how far the slab is tipped, degrees
PIVOT = (165.0, -70.7)                                      # the point of the slab's frame that touches the table: the legs' feet
STRIP = dict(y=(31.5, 37.7), deep=1.3, keys=0.45)           # the sunk strip; how far down its floor and its keys' tops are
KEYS = dict(power=(-104.9, -85.7), pause=(-73.0, -53.4), select=(53.3, 72.3), reset=(84.9, 104.3))
LIGHT = dict(x=-79.3, r=1.35)
BAND = (87.7, 135.1)
LETTERS = (-105.5, -42.5)                                   # the piece of the band with the lettering; its region runs on past it, for the mipmaps
LINE = dict(y=101.6, width=1.4)                             # the rainbow line, level along the band
SLOT = dict(x=42.4, y=(141.2, 169.4), r=3.4, deep=29.6)
VENTS = dict(first=-104.6, pitch=6.09, width=2.9, count=35, deep=3.2)
FRONT = ((31.5, -0.6), (27.0, -0.95), (22.0, -2.0), (17.0, -4.0), (13.0, -6.6), (9.6, -10.2), (7.6, -14.4), (7.4, -17.0), (8.4, -20.4), (11.0, -23.6),
         (15.0, -26.2), (20.0, -28.2), (26.0, -29.6))       # the slab's outline, (y, z): its front from the strip round to its underside
BACK = ((190.0, -31.0), (197.0, -29.4), (202.0, -26.4), (205.6, -22.5), (207.6, -18.4), (208.2, -14.2), (207.4, -9.6), (205.0, -5.6), (201.5, -2.6),
        (197.0, -0.7), (192.0, 0.0))                        # and its back, from the underside up to the top
SEAM = -15.7                                                # where its halves meet

# The base, on the table: y from the slab's frame, z up.
BASE = dict(top=(116.0, 127.0), foot=(107.0, 107.4), front=(27.0, 28.4), back=(188.0, 166.0))   # half its width in front and behind, its y
PORTS = dict(x=42.0, z=9.6, top=20.0, bottom=16.6, h=11.0)
SWITCHES = dict(x=(-15.5, 15.5), z=9.6, size=(9.0, 6.0))
PANEL = dict(x=(105.0, 91.0), z=17.0, y=164.0)              # the sunk panel between the legs: half its width above and below, its foot
LEG = 87.5                                                  # the legs' inner sides at the table
BAR = dict(x=78.0, y=(150.0, 166.0), z=(2.0, 13.0))

# The cartridge: w x thickness x h, standing in the slot, its label on its front near its top.
CART = dict(size=(80.0, 21.0, 104.0), label=(66.0, 22.0), sunk=29.2)

# The joystick in its own frame: x from its front end to its back, y across (its left when its front is the player's), z up.
PAD = dict(half=21.0, flat=17.2, top=((0.0, 12.6), (2.4, 14.8), (81.0, 26.6), (115.0, 30.0), (148.0, 31.0), (152.5, 27.0)))
PLATE = dict(x=(0.9, 80.5), half=15.5)
WELL = dict(x=(83.0, 113.0), half=15.4, rim=1.2, floor=(91.0, 105.5, 6.6), deep=7.0)
RIBS = dict(x=(116.0, 147.0), half=16.0, count=12)
STICK = dict(x=95.0, lean=-8.4, metal=(3.5, 8.0), shaft=((3.7, 8.0), (5.1, 33.0)),
             knob=((5.1, 32.0), (14.2, 32.4), (15.8, 34.6), (15.6, 37.0), (13.6, 50.0), (12.6, 54.0), (10.9, 56.6), (10.5, 57.2), (10.2, 57.0), (0.0, 57.4)))
FIRE = dict(outline=((119.0, 10.5), (140.0, 10.5), (147.0, 15.0), (147.0, 24.0), (142.0, 28.0), (119.0, 26.0)), y=(20.0, 25.0, 27.4), inset=2.4)
LEAD = dict(y=5.0, z=14.0)                                  # where its lead leaves its back

YAW, PITCH = -16.0, 36.0                                    # the card's turn (its right end to the viewer) and tip
PAD_AT, PAD_TURN = (-147.0, -62.0), 21.0                    # the joystick's front end as the card shows it, x and y after YAW; its turn, from the console's
CABLE = ((-22.0, -9.0, 5.0), (8.0, -13.0, 2.4), (34.0, -17.0, 2.4), (47.0, -27.0, 2.8), (45.0, -38.0, 5.5), (34.0, -41.5, 10.5))   # the same frame
CABLE_R = 2.1


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def pad_top(x):
    """The joystick's height at x."""
    points = PAD["top"]
    for (x0, z0), (x1, z1) in zip(points, points[1:]):
        if x <= x1:
            return z0 + (z1 - z0) * max(0.0, x - x0) / (x1 - x0)
    return points[-1][1]


def outlines(name):
    """A word's outlines from atari7800_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "atari7800_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [loop for loop in loops if len(loop) > 2]


# ---- The light in it ------------------------------------------------------------------------------------------------------------
# Black plastic loses its shape on a dark grid, so the way each face turns to the light is baked in, by the photographs' own tones: the
# rounded front and back catch a soft streak, the ends and the overhang fall away.
LAMPS = (((0.0, 0.10, 1.0), 0.34, 2.0), ((0.0, -0.62, 0.78), 0.46, 9.0), ((0.88, -0.45, 0.10), 0.34, 3.0), ((-0.80, -0.55, 0.20), 0.34, 5.0),
         ((0.0, 0.85, 0.52), 0.40, 9.0))
AMBIENT, LEVEL = 0.27, 1.0


def plastic(n):
    """How much of its colour the case's plastic shows where it faces n."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        size = math.sqrt(sum(p * p for p in lamp))
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / size) ** sharp
    return min(1.0, LEVEL * total)


COLOURS = dict(case="#404146", gloss="#26272B", knob="#3C3D42", dark="#0E0E10", silver="#C9CACE", metal="#9FA1A6", ink="#E4E4E6",
               orange="#E8541E", red="#FF2A22", cable="#35363A", cart="#35363A", brass="#A89A6A")

ATLAS = 1024
VIEWS = dict(letters=(-108.0, -40.0, *BAND), band=(-END - 3.5, END + 3.5, *BAND), plate=(*PLATE["x"], -PLATE["half"], PLATE["half"]),
             label=(-33.0, 33.0, 0.0, 22.0), **{name: (a, b, *STRIP["y"]) for name, (a, b) in KEYS.items()})
REGIONS = dict(letters=(6, 6, 668, 466), plate=(6, 484, 625, 240), label=(690, 6, 326, 108), band=(6, 818, 1012, 172),
               **{name: (6 + k * 244, 736, 232, 72) for k, name in enumerate(KEYS)})
SWATCHES = {name: (712 + 44 * (k % 7), 150 + 44 * (k // 7)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
