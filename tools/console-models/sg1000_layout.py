"""The SG-1000 card's measurements, shared by sg1000_print.py (which draws its printing) and sg1000.py (which builds it).

Sega's SG-1000 (1983) and its hard-wired SJ-200 joystick. Millimetres: x from the console's middle, y back from its base's front, z up
from the table. The cameras of six photographs on Wikimedia Commons (Evan-Amos's four corners and two from above) were solved together with
the console's shape; three more, left out of the solve (his set, and two of one on show), fit it to a few pixels. The scale is a cartridge's: 82 mm across, from a photograph of one beside coins, and 84 across where two photographs show one standing in the slot, so
a millimetre here is right to about 3 in 100. The joystick is sized beside the console in one of them.

The console: a grey base under a white shell, whose skirt flares out over it and rises towards the front (LIP), and stops short of the back
(NOTCH), leaving the walls with the second player's port and the joystick's cord. The top is level in front (HOLD and the power window),
climbs 18 degrees under the label, and falls slightly to the back past the grilles and the grey plate round the slot, which stands on
its own block (HOUSE) above the step at the back.

One texture (ATLAS square, REGIONS): the label in its own frame (x across, s up it from its front edge), the cartridge's label and its top,
the joystick's label, the port, and swatches. A region is (x, y, width, height) in pixels.
"""

import math
import os
import re

# ---- The console -----------------------------------------------------------------------------------------------------------------
TOP = ((-11.0, 36.7), (14.5, 36.0), (61.8, 51.2), (102.6, 48.7), (121.4, 47.6))          # the top's line, front to back: y, z
SOFT = 1.6                                                  # how far its edges are rounded
CREASE = ((-11.0, 130.5), (14.5, 130.5), (61.8, 110.8), (102.6, 110.0), (110.3, 120.3), (133.8, 119.5))   # half its width, by y
FRONT, CORNER = -11.0, 4.5                                  # its front edge, and the round of its front corners
LIP = dict(half=142.0, front=-23.0, r=22.0, z=(23.9, -0.0722), deep=2.8)     # the skirt's edge: its height at y 0 and its fall by y
NOTCH, WALL = 95.0, 130.5                                   # where the skirt stops, and half the width of the walls behind it
STEP = ((102.6, 48.7), (110.3, 37.8), (133.8, 35.1), (133.1, 13.1))          # the back: down the step, along the ledge, down the wall
EAVES = 28.5                                                # the top of the side walls
HOUSE = dict(top=(56.8, 54.4, 121.4, 47.6), foot=(58.6, 56.0, 129.0))  # the block under the grey plate, its top's and its foot's edge: half its
                                                            # width at the step and at its back, its back's y (and z)
BASE = dict(front=(2.0, 125.0), back=(132.6, 130.2), r=3.0, top=13.1)        # y and half the width at each end

LABEL = dict(front=(16.6, 36.63, 125.0), back=(59.8, 50.59, 108.5))          # y, z, half its width
AROUND = dict(front=4.4, back=1.3)                          # the white printed round it
PLATE = dict(x=52.9, y=(65.9, 119.0), r=2.0)
SLOT = dict(x=42.0, y=(81.0, 104.5), floor=(40.4, 82.2, 103.3), deep=5.6, shaft=38.0)     # its rim, where its two flaps lie, how deep
GRILLE = dict(x=(59.4, 106.6), y=(64.5, 101.1), half=21.3, first=66.5, pitch=6.7, slot=5.5, count=5, line=(22.8, 65.3, 100.3))   # its print; its slots
HOLD = dict(x=(67.6, 89.2), y=(-2.6, 9.2), out=2.6)
LIGHT = dict(x=0.3, y=7.0, size=(4.9, 1.6))                 # the power window, under "power on"

PORT = dict(y=(98.5, 119.0), z=(9.6, 21.2))                 # the second player's, in the right wall
CORD = dict(y=110.0, z=15.5)                                # where the joystick's cord leaves the left wall
DC = dict(x=(94.2, 103.2), z=(8.0, 18.7))                   # the back, left to right as the console faces: the power socket,
SWITCH = dict(x=(62.0, 85.6), z=(9.8, 16.6))                # the power switch,
EXPANSION = dict(x=(-37.0, 39.2), z=(1.4, 12.4), deep=14.0, board=(-32.0, 31.0, 9.8, 11.4))         # the expansion port and the board in it,
RF = dict(x=-80.6, z=15.8, r=5.6, jack=4.0)                 # the aerial socket
CHANNEL = dict(x=(-106.0, -97.0), z=(8.0, 12.6))            # and the channel switch

# The cartridge: width, thickness, height; its label (width, height, down from its top); the ribs on its sides; how deep it goes in.
CART = dict(size=(82.0, 17.0, 108.0), label=(70.0, 62.0, 1.2), top=(70.0, 13.0), ribs=(10, 5.0, 4.4), sunk=37.0, y=92.75)

# ---- The SJ-200, in its own frame: x across, y towards the end its cord leaves by (y 0), z up ------------------------------------
PAD = dict(half=23.75, length=126.0, high=18.5, seam=9.0, r=4.0, round=3.0)
PAD_LABEL = dict(x=(-19.6, 20.0), y=(-13.4, -1.5), black=-10.05)
DISH = dict(y=-51.0, rings=((17.6, 0.0), (16.2, -1.3), (10.4, -1.3), (8.4, -3.6)), ticks=(11.6, 14.6, 0.5))
FIRE = dict(y=(-34.7, 0.9), z=(3.6, 14.5), out=1.8, wrap=8.0)
STICK = ((8.2, -3.4), (7.4, -1.2), (5.0, 2.6), (3.9, 8.0), (3.7, 15.4), (5.5, 17.0), (5.75, 19.0), (5.75, 25.6), (5.4, 26.1), (5.75, 26.6),
         (5.75, 34.6), (5.2, 38.0), (3.6, 40.8), (1.8, 42.0), (0.0, 42.3))

# ---- The card ----------------------------------------------------------------------------------------------------------------------
YAW, PITCH = -8.0, 46.0                                    # its turn (its right end to the viewer) and tip
PAD_AT, PAD_TURN = (-66.0, -50.0), 54.0                     # the joystick's cord end as the card shows it, x and y after YAW, and its turn there
CABLE = ((-145.0, 108.0, 9.0), (-146.0, 76.0, 3.2), (-147.0, 36.0, 2.6), (-149.0, -4.0, 2.6), (-136.0, -31.0, 2.6), (-108.0, -35.0, 4.0))
CABLE_R = 2.4


def between(points, t):
    """A line through (t, value) points, at t."""
    for (a, one), (b, two) in zip(points, points[1:]):
        if t <= b:
            return one + (two - one) * max(0.0, t - a) / (b - a)
    return points[-1][1]


def top(y):
    """The top's height at y."""
    return between(TOP, y)


def lip(y):
    """The height of the skirt's edge at y."""
    return LIP["z"][0] + LIP["z"][1] * y


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def outlines(name):
    """A word's outlines from sg1000_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sg1000_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [loop for loop in loops if len(loop) > 2]


# The light baked into the plastic: ambient, then lamps (towards it, power, sharpness), from the photographs' own shade.
AMBIENT = 0.31
LAMPS = (((0.0, 0.0, 1.0), 0.18, 1.0), ((-0.25, -0.75, 0.61), 0.20, 1.6), ((-0.8, -0.2, 0.5), 0.07, 1.0),
         ((0.0, -1.0, 0.0), 0.34, 8.0))                     # what faces straight forwards gets little but the launcher's warm light from below


def lit(n):
    """How much of its colour plastic shows where it faces n, one of the set's own directions."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
    return min(1.0, total)


def cast(n, dark):
    """The tint that takes the launcher's lights' own colour back out: violet from the left, cream from the right, warm from below on what's dark
    and faces forwards."""
    ahead, left, right = max(0.0, -n[1]), max(0.0, -n[0]), max(0.0, n[0])
    return (1.0 - 0.32 * ahead, 1.0, 1.0) if dark else (1.0 - 0.025 * ahead - 0.24 * ahead ** 8 - 0.06 * left - 0.08 * right, 1.0 - 0.05 * right, 1.0 - 0.05 * ahead - 0.03 * max(0.0, n[2]) - 0.16 * left)


COLOURS = dict(case="#E8E3D4", line="#D8D3C5", under="#9AA3A4", base="#A9AAA6", seam="#858680", plate="#A2A098", plate_edge="#B9B7AE", flap="#A3A29D", slot="#93A2A4", dark="#141415", red="#EF4A22",
               window="#43282C", lit="#FF5A3C", pad="#A8A79D", pad_top="#7E7D74", pad_seam="#8C8B82", tick="#8D8C82", stick="#242A2C", cord="#2A2A2B", cart="#1C3035",
               metal="#8C8B85", board="#8A5A34")
DARK = {"cart", "stick", "cord", "dark"}
INKS = dict(blue="#0A3FA6", red="#E8441C", silver="#ABA99F", white="#F2F2EE", sky="#1497D2", black="#1C1C1E", night="#0A282D")

ATLAS = 2048
MARGIN = 16                                                 # the pixels each region's edges are carried out round it
LABEL_LONG = math.hypot(LABEL["back"][0] - LABEL["front"][0], LABEL["back"][1] - LABEL["front"][1])
VIEWS = dict(label=(-127.8, 127.8, -5.0, LABEL_LONG + 1.5), cart=(-35.0, 35.0, 0.0, 62.0), cart_top=(-35.0, 35.0, 0.0, 13.0), grille=(-23.6, 23.6, *GRILLE["y"]), pad=(*PAD_LABEL["x"], *PAD_LABEL["y"]),
             port=(*PORT["y"], *PORT["z"]))                 # each region's millimetres: x0, x1, y0, y1
REGIONS = dict(label=(16, 16, 2016, 396), cart=(16, 460, 560, 496), cart_top=(16, 1004, 560, 104), pad=(624, 460, 640, 192), port=(1312, 460, 246, 139), grille=(1312, 640, 378, 293))
SWATCHES = {name: (640 + 44 * (k % 12), 730 + 44 * (k // 12)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
