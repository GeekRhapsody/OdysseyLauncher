"""The Atari 5200 set's measurements, shared by atari5200_print.py (which draws its printing) and atari5200.py (which builds it). Plain
Python: Blender's Python imports it too.

The Atari 5200 SuperSystem (1982), the four-port model, and its controller, the CX52. Millimetres. The console is measured in its own
frame: x from its middle (left to right), y back from its top's front edge, z up from its flat top; it stands on the table tipped TILT
degrees about PIVOT, its back the higher. Solved from Evan-Amos's photographs on Wikimedia Commons (public domain): its four corners
together gave their cameras and the console, to between 1.1 and 1.5 pixels (median) of 1,920. Scaled to the 387 mm of the Computer History
Museum's 15 1/4 inches; its height then comes out at 109 mm, the museum's 4 1/4 inches being 108.

The controller is measured in its own frame: x from its middle, y back from the front of its lowest keys, z off its keypad's face; it
stands on its flat underside, LEAN degrees off the keypad. From three of its photographs solved together (3 to 4.5 pixels of 1,920). Its size
is from two others: beside the console, in a photograph whose camera the console gave, its body is 61 mm across, and the museum's 2 5/8
inches (66.7 mm) is that and the fire buttons on both sides.

The console: a slab, its front panel bent down a little from a row of vents; the POWER plate; the brushed aluminium band, folded over the
ends; the cartridge slot between two blocks of vents; the storage lid, whose back falls to a seam. Under it the four ports in the front,
a vented strip set back below them, the sides' deeper skirts, and a narrower block behind.

One texture (ATLAS square, REGIONS, each a window of the model in VIEWS, and SWATCHES).
"""

import math
import os
import re

import atari7800_layout

WIDTH = 387.0
FLAT, END = 190.5, WIDTH / 2                                # half the flat top's width; its ends, past their chamfer
DROP = 2.8                                                  # how far down that chamfer goes
PIVOT = (14.0, -54.7)                                       # what touches the table in front, the vented strip's foot
BLOCK_FOOT = (319.9, -108.3)                                # and behind, the block's
TILT = math.degrees(math.atan2(PIVOT[1] - BLOCK_FOOT[1], BLOCK_FOOT[0] - PIVOT[0]))

FALL = 5.45                                                 # how far the front panel falls to the front edge
HINGE = 73.35                                               # where it starts to
VENTS = dict(y=(61.0, 73.35), first=-181.3, pitch=5.70, width=2.75, count=64, ramp=65.5)   # the front panel's; where their ramps start
PLATE = (74.6, 105.4)                                       # the POWER plate, behind a dark joint
BAND = (105.4, 185.2)
PANEL = (185.2, 237.4)                                      # the slot's, and the joint before the lid
LID = 238.8
SLOTS = dict(first=(-181.9, 75.9), pitch=5.72, width=2.7, count=19)
SLOT = dict(x=64.0, y=(194.4, 228.2), r=1.8, lip=3.2, well=(60.2, 197.0, 224.5), deep=14.0)
POWER = dict(x=(146.5, 178.0), y=(77.0, 102.3), key=(149.1, 175.4, 80.0, 100.4), deep=3.0)
LIGHT = dict(x=162.0, y=41.0, r=6.2)                        # the round window in the front panel, the LED under it

FACE = ((-1.0, -6.7), (-5.35, -30.7))                       # the front face, (y, z), top and bottom
LIP = (3.0, -34.5)                                          # its foot, turned under
PORTS = dict(x=(-78.25, -26.75, 24.9, 76.75), half=17.75, z=(-21.5, -10.5), deep=4.5, panel=(-109.0, 108.5, -25.0, -8.0), sunk=1.6)
SHELL = dict(top=28.6, bottom=25.2, h=9.0, out=4.0)         # the plug's metal shell in each port
STRIP = dict(top=(6.0, -36.0, 184.0), foot=(*PIVOT, 174.5), vents=(-172.6, 5.70, 2.6, 61), z=(-51.0, -41.0))

SKIRT = ((62.0, -53.7), (232.0, -82.5), (258.0, -53.5), (332.0, -53.2))   # the sides' lower edge, from the lip back
SEAM = ((3.0, -24.9), (333.0, -36.8))                       # where the case's halves meet, along the sides
BACK = ((334.5, -0.58), (337.2, -3.9), (339.3, -36.4), (339.3, -37.2), (334.3, -51.5))
GRIPS = dict(x=(131.0, 168.0), z=(-42.6, -37.4))            # the lid's finger holds
NOTCH = ((299.0, -7.0), (305.0, -21.0), (312.0, -21.0), (318.0, -7.0))    # one in each side, under the lid's edge
BLOCK = dict(top=(101.0, 335.7, -51.3), foot=(98.0, *BLOCK_FOOT), front=207.0)

# The cartridge: its width with its ribs, thickness, height, standing in the slot; its label on its front.
CART = dict(size=(119.0, 20.0, 104.0), teeth=(3.4, 13), label=(88.0, 67.0, 7.5), sunk=51.0, y=211.0)

# ---- The controller, in its own frame ----------------------------------------------------------------------------------------------
# Its sections, front to back: y, half its width, where its side's top is, half its flat top's width and that top's height.
PAD = ((-16.9, 26.9, -2.4, 25.4, -2.0), (-9.9, 27.3, -2.2, 25.9, 0.0), (65.5, 30.1, -1.5, 26.6, 1.6), (75.6, 30.35, -2.8, 26.6, 0.1),
       (128.0, 30.35, -13.3, 26.6, -7.2), (145.4, 30.35, -16.6, 26.6, -9.6), (150.4, 30.35, -17.4, 30.0, -17.1))
UNDER = ((-16.9, -11.1), (145.4, -40.4))                    # its underside, front and back, (y, z)
LEAN = math.degrees(math.atan2(UNDER[0][1] - UNDER[1][1], UNDER[1][0] - UNDER[0][0]))
KEYPAD = dict(half=23.4, slope=1.8, y=(-9.9, 62.2), cols=(-14.1, 0.0, 14.1), rows=(48.9, 34.3, 19.7, 5.1), well=(6.15, 5.2),
              deep=2.6, key=(4.75, 3.95), top=0.5)
KEYS = "123456789*0#"
THUMB = dict(half=8.6, y=(-15.9, -9.9, -6.8))               # the hollow in its front edge that lets an overlay be lifted
TABS = dict(x=(-9.5, 9.5), half=3.4, y=(60.9, 62.2))        # the two slots an overlay's tabs go in
PLATE_PAD = dict(y=(65.5, 75.6), half=26.6, out=0.35)       # the aluminium strip, folded down over the sides
WELL = dict(y=104.0, outer=22.7, inner=18.5, rise=2.8, deep=2.0)          # the collar round the stick
STICK = dict(boot=((17.4, -1.6), (17.0, 1.2), (15.6, 2.4), (14.6, 1.7), (13.9, 2.6), (13.2, 4.6), (12.2, 5.3), (11.0, 4.9)),
             shaft=((11.2, 4.4), (11.6, 6.0), (10.2, 40.4)), cap=((10.2, 40.4), (7.4, 44.4)), end=((7.4, 44.4), (6.3, 44.5), (5.8, 43.6), (0.0, 43.2)),
             grooves=12)
BUTTONS = dict(y=(128.3, 132.4, 145.0), half=(26.6, 24.6), rise=1.3, x=(-16.8, 0.0, 16.8), well=(7.2, 5.3), deep=2.2, key=(5.9, 4.4),
               top=0.7, names=("start", "pause", "reset"), at=138.9)
FIRE = dict(y=(123.4, 141.2), out=3.2, z=((-24.4, -16.2), (-33.4, -25.2)), fall=-0.139)      # each one's foot and top at its front
LEAD = dict(x=13.6, z=-30.0)                                # where its lead leaves its back

YAW, PITCH = -16.0, 38.0                                    # the card's turn (its right end to the viewer) and tip
PAD_AT, PAD_TURN = (-128.0, -158.0), 9.0                    # the controller's front end as the card shows it, x and y after YAW; its turn there
CABLE = ((-138.0, 45.0, 6.5), (-116.0, 37.0, 3.4), (-74.0, 14.0, 3.2), (-30.0, -14.0, 3.2), (-8.0, -52.0, 3.2), (-16.0, -92.0, 3.2),
         (-46.0, -114.0, 3.2), (-80.0, -108.0, 5.0), (-97.0, -84.0, 12.0))          # the lead, in the same frame
CABLE_R = 3.0


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def between(points, t):
    """A line through (t, value) points, at t."""
    for (a, one), (b, two) in zip(points, points[1:]):
        if t <= b:
            return one + (two - one) * max(0.0, t - a) / (b - a)
    return points[-1][1]


def panel(y):
    """The front panel's height at y."""
    return -FALL * max(0.0, 1.0 - y / HINGE)


def pad_top(y):
    """The controller's height at y: its rim beside the keypad, then the deck round the stick."""
    return between([(s[0], s[4]) for s in PAD], y)


def pad_under(y):
    return between(UNDER, y)


def outlines(name):
    """A word's outlines from atari5200_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "atari5200_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [loop for loop in loops if len(loop) > 2]


def lit(n):
    """How much of its colour black plastic shows where it faces n: as the 7800's, its front face and its ends a little more."""
    return min(1.0, atari7800_layout.plastic(n) + 0.17 * max(0.0, -n[1]) ** 2 + 0.12 * n[0] ** 2)


# Matched to the photographs in the launcher, whose lights are cool: the aluminium and the plastic are warmer here than they show.
COLOURS = dict(case="#42423F", front="#2D3A3B", side="#41413F", gloss="#2B2B2A", joint="#1E1E1E", seam="#343433", dark="#111112", window="#3A3A38", key="#3C3C3A",
               knob="#484846", boot="#2F2F2F", cable="#3A3A39", cart="#383837", silver="#B8B7A8", pin="#C9C6BE", orange="#E08A5A", fire="#E2452C",
               yellow="#F0D93C", green="#4FA57C", red="#D8434B")

ATLAS = 2048
LETTERS = (-172.0, -95.0, 112.0, 131.0)                     # the piece of the band with the lettering; its region runs on past it, for the mipmaps
VIEWS = dict(deck=(-FLAT, FLAT, PANEL[0], LID), vents=(-FLAT, FLAT, 59.0, PLATE[0]), base=(-184.0, 184.0, 0.0, 20.3), letters=(-175.0, -92.0, 109.0, 134.0),
             band=(-END - 1.5, END + 1.5, *BAND), power=(-13.2, 13.2, -10.3, 10.3), port=(-PORTS["half"], PORTS["half"], *PORTS["z"]),
             strip=(-30.4, 30.4, *PLATE_PAD["y"]), glow=(-6.5, 6.5, -6.5, 6.5), label=(-44.0, 44.0, 0.0, 67.0),
             **{f"key_{n}": (-4.8, 4.8, -4.0, 4.0) for n in range(12)}, **{n: (-6.0, 6.0, -4.5, 4.5) for n in BUTTONS["names"]})
MARGIN = 16                                                 # the pixels each region's edges are carried out round it
REGIONS = dict(deck=(16, 16, 2016, 286), vents=(16, 340, 2016, 83), base=(16, 460, 1960, 108), letters=(16, 606, 830, 250), band=(884, 606, 980, 200),
               label=(16, 894, 528, 402), power=(1130, 846, 216, 168), port=(1384, 846, 284, 88), glow=(1706, 846, 104, 104), strip=(1384, 990, 608, 101),
               **{f"key_{n}": (584 + 136 * (n % 4), 894 + 120 * (n // 4), 96, 80) for n in range(12)},
               **{n: (1130 + 148 * k, 1130, 108, 81) for k, n in enumerate(BUTTONS["names"])})
SWATCHES = {name: (1620 + 44 * (k % 9), 1156 + 44 * (k // 9)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
