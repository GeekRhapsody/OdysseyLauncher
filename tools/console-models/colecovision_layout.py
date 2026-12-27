"""The ColecoVision set's measurements, shared by colecovision_print.py (which draws its printing) and colecovision.py (which builds it).
Plain Python: Blender's Python imports it too.

The ColecoVision (1982) and its two hand controllers. Millimetres: x from the console's middle (left to right), y back from the front
band, z up from the table. Solved from Evan-Amos's photographs on Wikimedia Commons (public domain): the front left, front right and back
right ones together gave their cameras and the case, to 1.7 to 2.0 pixels (median) of 1,920, then met by the ones of its front (1.5) and
its back (2.5). Scaled to its 14 inches across. The controller's thickness and buttons come from its own photographs, solved by its keys.

The console: two halves meeting at a seam, a flange round its front with the brushed band sunk in it, and the expansion interface's door
standing out below. Its top is level: a rim, and in it, each in a channel, the strip along the front (ribs, the power switch, the
plate, RESET), the cartridge panel (ribs along its back, the slot's sprung door in its front) and the bay the controllers lie in, their
knobs to the left, one of them out in front of the console on its coiled cord.

One texture (ATLAS square, REGIONS, each a window of the model in VIEWS, and SWATCHES).
"""

import math
import os
import re

TOP, SEAM = 66.5, 42.5
# The case above and below the seam: z, half its width, how far back it goes.
SHELL = ((19.5, 173.2, 219.0), (21.5, 175.6, 221.4), (SEAM, 178.0, 224.6), (63.2, 177.2, 224.2), (65.7, 176.4, 223.4), (TOP, 174.8, 221.8))
BASE = ((3.0, 156.5, 24.0, 210.0), (19.6, 168.0, 13.0, 220.5))              # the step below: z, half its width, its front, its back
FEET = dict(x=131.0, y=(33.0, 201.0), r=7.7)

# The flange: its outline's half width and heights, its front and back; the opening in it, at its lip and at the band.
FLANGE = dict(y=(-4.5, 8.3), side=((20.2, 177.2), (SEAM, 178.9), (66.9, 178.0)), r=4.0, drop=1.9)
OPENING = dict(lip=(175.0, 22.0, 63.2), deep=(171.4, 25.2, 58.6))
BAND = dict(half=168.9, z=(27.1, 57.5))
DOOR = dict(x=(31.2, 137.4), y=(-5.2, 24.0), z=(3.2, 43.0), r=2.4, frame=(39.8, 128.4, 11.6, 35.8), deep=4.6, latch=(70.5, 95.5, 11.6, 17.6))

# The top. A channel: where it leaves the rim and its floor, each x0, x1, y0, y1; what stands in it is as high as the rim.
CHANNEL = 4.4
STRIP = dict(top=(-164.8, 163.5, 14.6, 61.2), floor=(-162.6, 162.0, 19.0, 57.0))
PANEL = dict(top=(5.2, 163.8, 66.6, 213.0), floor=(6.8, 162.4, 70.0, 209.4))
HOOD = dict(top=(34.6, 134.4, 85.4), floor=(32.8, 136.0, 88.6))             # the slot's surround, reaching back into the panel: x0, x1, its back
LEATHER = dict(strip=(-42.0, 161.0, 20.4, 55.0), panel=(8.4, 161.4, 71.4, 184.6), notch=(32.0, 136.6, 90.6))
RIBS = dict(front=dict(first=-158.7, pitch=5.95, count=20, width=3.1, y=(20.4, 55.0)),
            back=dict(first=9.6, pitch=6.03, count=26, width=3.1, y=(186.4, 207.8)))
PLATE = (21.7, 131.9, 20.8, 54.6)
SWITCH = dict(x=(-1.5, 14.6), y=(25.6, 50.3), travel=11.0, at=33.0)
RESET = dict(x=(138.6, 154.6), y=(24.9, 49.6), dimple=(146.6, 38.0, 5.4))
SLOT = dict(top=(42.2, 124.4, 55.0, 80.4), floor=(45.4, 121.8, 56.6, 77.0), door=1.3, cut=2.6, deep=46.0)   # its door: how far down, its front corners' cut
BAY = dict(top=(-165.6, -5.8, 66.6, 213.0), floor=(-163.4, -7.4, 69.2, 210.4), lip=3.0, ledge=28.4, well=(-150.0, -14.0, 147.0, 203.0), deep=52.0)

# A controller in its own frame: a across (to the 3's side), b up to the knob from the middle of the keys, c up from its face.
PAD = dict(b=(-39.5, 110.6), half=34.0, thick=27.0,
           rows=((-27.0, 5.0), (-24.5, 2.0), (-13.4, 0.0), (-3.0, 0.7), (-0.8, 1.7), (0.0, 2.7)))      # c, how far in its side is
WAIST = dict(b=(55.4, 72.4), half=26.4)                          # where the fire buttons lie, half its width there
KEYS = dict(across=18.4, along=18.05, half=8.15, r=2.0, deep=1.6)
FACE = dict(half=29.2, b=(-37.6, 70.4))                                     # the grained plate the keys show through
NAME = (-14.6, 14.6, 59.6, 64.4)                                            # COLECO, moulded in it
KNOB = dict(b=90.6, disc=13.4, top=18.0,
            cap=((6.2, -3.0), (6.2, 6.8), (12.2, 7.4), (12.8, 9.8), (15.6, 10.4), (16.4, 11.8), (16.4, 15.6), (15.5, 17.4), (14.2, 18.0), (13.4, 18.0)),
            collar=((18.8, -0.5), (18.8, 1.7), (17.9, 2.1), (16.8, 1.5), (9.0, 0.5), (7.4, 0.2), (0.0, 0.2)))
DOCKED = (-48.0, 105.5, TOP + 0.3)                                          # the docked one's keys' middle; its knob is to the left

CART = dict(size=(73.0, 17.0, 97.0), wing=(81.5, 11.0, 72.0), label=(62.0, 62.0), sunk=44.0)

YAW, PITCH = -16.0, 39.0                                                    # the card's turn (its right end to the viewer) and tip
PAD_AT, PAD_TURN = (-66.0, -66.0), 48.0                                     # the free controller's keys' middle as the card shows it, x and y after YAW; its turn
# The free controller's cord: its wire's and its coil's radius, a turn's length; the way it runs, in the console's frame, past the controller's
# end; how many of its last steps are the straight piece going down into the bay.
CORD = dict(wire=1.85, coil=3.8, pitch=5.6, sides=5, steps=9)
CORD_PATH = ((-184.0, -4.0, 7.0), (-186.0, 40.0, 6.5), (-186.0, 84.0, 8.0), (-186.0, 112.0, 26.0), (-185.0, 131.0, 56.0), (-175.0, 143.0, 74.5),
             (-160.0, 149.5, 71.0), (-146.0, 152.5, 59.0), (-128.0, 154.5, 53.0), (-104.0, 152.0, 63.0), (-76.0, 149.0, 62.0), (-48.0, 154.0, 40.0))
CORD_TAIL = 150


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def rib_middles(name):
    r = RIBS[name]
    return [r["first"] + r["pitch"] * k for k in range(r["count"])]


def key_middles():
    """The twelve keys' names and middles."""
    return [(name, (k % 3 - 1) * KEYS["across"], (1.5 - k // 3) * KEYS["along"]) for k, name in enumerate("123456789*0#")]


def outlines(name):
    """A word's outlines from colecovision_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "colecovision_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z") if loop]


# ---- The light in it ------------------------------------------------------------------------------------------------------------
# Black plastic loses its shape on a dark grid, so the way each face turns to the light is baked in, by the photographs' own tones: the
# tops are mid grey, the front's hollow and the channels' slopes that face the viewer nearly black.
LAMPS = (((0.0, 0.10, 1.0), 0.40, 2.0), ((0.0, -0.62, 0.78), 0.34, 8.0), ((0.88, -0.45, 0.10), 0.36, 3.0), ((-0.80, -0.55, 0.20), 0.30, 5.0),
         ((0.0, 0.85, 0.52), 0.30, 9.0), ((0.0, -1.0, 0.1), 0.17, 2.0))
AMBIENT = 0.27


def plastic(n):
    """How much of its colour the case's plastic shows where it faces n."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        size = math.sqrt(sum(p * p for p in lamp))
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / size) ** sharp
    return min(1.0, total)


COLOURS = dict(case="#46474C", grain="#404146", deep="#1C1D20", dark="#0D0D0F", silver="#C6C7CB", door="#BFC0C4", key="#CDCED0", dull="#2A2B2F", ink="#26262A",
               white="#E2E2E4", orange="#C9683F", grey="#8E9095", gloss="#303136", cord="#3A3B40", cart="#38393E", brass="#A89A6A", line="#393A3F", lip="#66676E")

ATLAS = 2048
VIEWS = dict(top=(-181.0, 181.0, -6.0, 226.0), band=(-170.0, 170.0, 26.0, 58.6), pad=(-41.0, 112.0, -36.0, 36.0), door=(31.0, 137.0, 3.0, 44.0), label=(-31.0, 31.0, 0.0, 62.0))
REGIONS = dict(top=(8, 8, 1810, 1160), band=(12, 1188, 2024, 194), pad=(12, 1402, 1071, 504), door=(1500, 1402, 530, 205), label=(1095, 1402, 390, 390))
SWATCHES = {name: (1530 + 48 * (k % 10), 1650 + 48 * (k // 10)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
