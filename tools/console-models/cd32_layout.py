"""The Amiga CD32 card's measurements, shared by cd32_print.py (which draws its printing) and cd32.py (which builds it).

Commodore's Amiga CD32 (1993) and its gamepad. Millimetres: x from the console's middle, y back from its back edge (so the front is at
y -208), z up from the table. The cameras of seven of Evan-Amos's photographs on Wikimedia Commons (four corners, one from above, the back,
one with the lid up) were solved together with the console's shape, and scaled to the Computer History Museum's 305 mm across; the windows of
its two lights then come out at 15.3 by 2 mm, and Commodore's own parts list has their LEDs at 15 by 2.

The console: a shell (its sides leaning out a little, down to SHELL) round a narrower base. Its top is level (TOP) to the crease, then slopes
to the front. The left half of that, slope and all, is the lid, hinged along its back; under it is the same shape again, DECK lower. The right
half has the vents' ten grooves, the nameplate, and the dish across the slope with RESET, the two lights, the volume and the headphones.

The pad has its own frame: x across, y towards the end its cord leaves by, z up from the table. Two things give its size: tipped as it is in
the two photographs beside the console, resting on the table, it is 185 to 188 mm across; and its cord, 4.3 mm thick where one of them shows it
beside the console, makes it 189.

One texture (ATLAS square, REGIONS), each region in the millimetres of VIEWS, and swatches. A region is (x, y, width, height) in pixels.
"""

import math
import os
import re

# ---- The console -----------------------------------------------------------------------------------------------------------------
TOP, CREASE, FRONT = 62.1, -172.9, (-208.1, 50.1)           # the top's height; where its slope starts, y; the slope's foot, y and z
HALF, LOW = 152.8, 155.4                                    # half its width at the top, and at the foot of the shell
SHELL, SHELL_FRONT = 19.5, -209.2                           # the foot of the shell: its height, and its front's y there
BASE = dict(half=143.5, front=-198.0, r=4.0)
GAP = (9.7, 10.8)                                           # between the lid and the right half
SOFT = 1.3                                                  # how far the top's edges are rounded

VENTS = dict(first=-68.0, pitch=6.0, wide=3.1, count=10, deep=1.7, ends=(13.2, 151.0))      # the back edge of the first groove; how deep their ends are (between, they're 5.6)
PLATE = (29.7, 136.3, -156.0, -130.7)                       # the nameplate
DISH = dict(y=(-197.0, -177.9), deep=3.7, x=33.0)           # the hollow across the slope, from RESET's middle to the right side
RESET = dict(x=(19.4, 47.5), y=(-196.9, -177.9), hole=(17.7, 49.2), out=0.4)
LENS = dict(x=(63.7, 79.0), power=-181.1, cd=-190.4, wide=2.1)
VOLUME = dict(plate=(86.6, 111.2, -191.2, -183.0), slot=(88.0, 109.6, -189.0, -185.4), knob=(97.5, 101.0, -195.6, -180.0), out=6.2)
PHONES = dict(at=(136.1, -186.3), hole=4.4, ring=3.0, bore=1.7)

# ---- The lid ---------------------------------------------------------------------------------------------------------------------
LID = dict(thick=6.9, skin=1.7, lip=2.2, hinge=(-2.4, 56.5), open=61.0)      # its edge's height, its skin, its edge's thickness; the hinge, y and z
HUMP = dict(x=(-130.0, -12.0), y=-6.0, out=1.3)             # the raised strip along the hinge
DOME = dict(at=(-72.1, -96.5), foot=76.3, edge=74.0, high=69.0, rise=10.8)   # round: its foot, its rim and the rim's height, and the cap's rise over it
SEAM = (-73.6, -72.4)                                       # the step across the dome
WINDOW = dict(back=-118.7, r=69.4, corner=3.2)              # the smoked window: its straight back edge, and the round of its front

# ---- Under it --------------------------------------------------------------------------------------------------------------------
DECK = 6.85                                                 # how far under the lid's top
RING = dict(foot=66.0, crest=63.6, inner=62.2, high=62.0, chord=-48.0)       # the raised rim the disc sits in, cut straight at the back
SLED = dict(x=(-82.0, -51.0), y=(-170.0, -104.0), out=1.4, slot=(-79.4, -70.0, -155.0, -109.0), lens=-117.0)      # the metal plate and the laser's slot
HUB = dict(table=14.6, high=61.2, ball=7.2)
DISC = dict(r=60.0, hole=7.5, thick=1.2)
CLAMP = dict(r=15.5, low=63.0, ring=23.0)
SCOOP = dict(x=(-123.0, -20.5), low=32.6, r=6.0, deep=5.2)  # the finger's hollow under the lid's front edge

# ---- The back, x as the console faces, and the left side, y ------------------------------------------------------------------------
COVER = dict(x=(-9.0, 154.0), z=44.6, screw=(75.0, 49.5))   # the expansion cover's seam (behind the right half)
SWITCH = dict(x=(-11.5, 2.5), z=(6.0, 19.2))                # the power switch
SOCKETS = dict(power=(-25.5, 14.8, 9.0), video=(-89.5, 13.6, 6.4))
AERIAL = dict(x=(-76.0, -50.5), z=(8.6, 19.4), jack=-69.0)
PHONO = dict(x=(-139.5, -101.0), z=(8.8, 20.6), at=dict(yellow=-105.6, red=-118.6, white=-131.6), high=14.8)
PORTS = dict(y=(-44.0, -77.4), z=12.4, aux=(-104.5, 13.4))  # the two pads' ports and AUX, in the left side
NOTCH = (-125.0, -121.0)
TEETH = ((-153.0, -130.0), (-110.0, -90.0), (-51.0, -31.0), (-12.0, 9.0))    # where the lid's edge comes right down between the hinge's knuckles

# ---- The gamepad -----------------------------------------------------------------------------------------------------------------
PAD_RIGHT = ((0.0, -40.7), (16.8, -40.1), (30.3, -39.0), (42.4, -37.5), (48.7, -36.4), (57.0, -34.9), (66.8, -32.9), (75.0, -30.9), (82.1, -29.0),
             (85.4, -27.7), (88.5, -25.5), (91.1, -22.1), (92.7, -18.0), (93.1, -14.1), (92.5, -8.1), (90.8, 1.9), (88.1, 13.3), (84.1, 25.7), (82.6, 29.5),
             (81.1, 32.1), (79.8, 33.7), (77.8, 35.4), (75.3, 36.8), (72.5, 37.7), (68.6, 38.0), (54.0, 38.0), (40.3, 37.8), (38.0, 36.9), (36.1, 35.3),
             (34.7, 32.7), (34.4, 30.4), (34.8, 27.9), (38.0, 19.5), (39.9, 13.2), (39.4, 11.8), (35.8, 11.1), (19.7, 9.3), (9.0, 8.6), (0.0, 8.4))
PAD_OUTLINE = PAD_RIGHT + tuple((-x, y) for x, y in reversed(PAD_RIGHT[1:-1]))
PAD = dict(high=26.0, round=8.0, side=11.0, grip=1.2, bar=9.0, joint=48.5)   # its top; the round of its edges; its sides' foot; the grips' and the bar's undersides
STICK = dict(at=(-65.8, 8.0), well=13.8, r=12.7, bumps=((2.4, 9.2), (9.3, -3.1), (-3.0, -9.8), (-9.8, 2.4)), bump=1.9)
KEYS = dict(green=(54.2, 12.9, 6.0), yellow=(71.6, 17.8, 6.0), red=(59.1, -4.3, 7.4), blue=(76.5, 0.5, 6.0))
KEY_HIGH = 3.4
PAUSE = dict(at=(23.2, -17.5), size=(25.0, 5.2), turn=6.0)
SHOULDERS = dict(x=(41.4, 71.4), y=(36.5, 40.1), z=(11.0, 19.0))
CHANNEL = ((-48.7, -12.0, -16.7), (-26.0, -15.5, -20.3), (0.0, -16.4, -21.3), (24.0, -15.0, -19.7), (48.0, -12.0, -16.4))   # the groove across: x, its edges
JOINT = ((41.0, 11.0), (44.2, 9.0), (46.3, 3.0), (47.9, -11.7), (48.6, -20.7), (48.7, -36.3))    # the seams beside the bar

# ---- The card ----------------------------------------------------------------------------------------------------------------------
YAW, PITCH = -17.0, 40.0                                    # its turn (its right end to the viewer) and tip
PAD_AT, PAD_TURN = (-98.0, -256.0), 4.0                     # the pad's middle as the card shows it, x and y after YAW, and its turn there
CORD_R = 2.15
CORD = ((-211.5, 2.0, 11.0), (-212.0, -30.0, 5.0), (-211.0, -80.0, 2.6), (-209.0, -130.0, 2.4), (-203.0, -166.0, 2.4), (-186.0, -186.0, 2.4), (-156.0, -197.0, 2.4),
        (-122.0, -206.0, 2.4), (-105.0, -219.0, 3.6))       # as the card shows it: round the left end, along the foot of the front, to the pad


def between(points, t):
    """A line through (t, value) points, at t."""
    for (a, one), (b, two) in zip(points, points[1:]):
        if t <= b:
            return one + (two - one) * max(0.0, t - a) / (b - a)
    return points[-1][1]


def top(y):
    """The top's height at y."""
    return TOP if y >= CREASE else TOP + (FRONT[1] - TOP) * (y - CREASE) / (FRONT[0] - CREASE)


def dish(y):
    """The height of the dish's floor at y: an arc under the slope."""
    y0, y1 = DISH["y"]
    chord = math.hypot(y1 - y0, top(y1) - top(y0))
    r = (chord * chord / 4 + DISH["deep"] ** 2) / (2 * DISH["deep"])
    t = (2 * (y - y0) / (y1 - y0) - 1) * chord / 2
    return top(y) - (math.sqrt(max(0.0, r * r - t * t)) - (r - DISH["deep"]))


def cap(x, y):
    """The dome's height at a point of it."""
    (cx, cy), r = DOME["at"], DOME["edge"]
    return DOME["high"] + DOME["rise"] * (1 - ((x - cx) ** 2 + (y - cy) ** 2) / r ** 2)


def side(z):
    """Half the shell's width at a height."""
    return HALF + (LOW - HALF) * min(1.0, max(0.0, (TOP - z) / (TOP - SHELL)))


def face(z):
    """The front's y at a height."""
    return FRONT[0] + (SHELL_FRONT - FRONT[0]) * min(1.0, max(0.0, (FRONT[1] - z) / (FRONT[1] - SHELL)))


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def outlines(name):
    """A word's outlines from cd32_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cd32_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [loop for loop in loops if len(loop) > 2]


# The light baked into the plastic: ambient, then lamps (towards it, power, sharpness), from the photographs' own shade.
AMBIENT = 0.30
LAMPS = (((0.0, 0.0, 1.0), 0.22, 1.0), ((0.0, -0.36, 0.93), 0.40, 22.0), ((-0.55, -0.35, 0.75), 0.14, 3.0), ((0.0, -1.0, 0.0), 0.17, 2.0))


def lit(n):
    """How much of its colour plastic shows where it faces n, one of the set's own directions."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
    return min(1.0, total)


def cast(n):
    """The tint that takes the launcher's lights' own colours back out of dark plastic: warm from below on what faces forwards, blue from above."""
    ahead, up, down = max(0.0, -n[1]), max(0.0, n[2]), max(0.0, -n[2])
    return 1.0 - 0.30 * ahead * (1.0 - up) - 0.45 * down, 1.0, 1.0 - 0.10 * up - 0.25 * ahead * up


COLOURS = dict(case="#626364", rib="#5C5D5E", gap="#303032", under="#3A3A3C", inside="#4A4A4C", seam="#3E3F40", dark="#101011", smoke="#1C1C1F", lens="#7C7D7E", metal="#A2A4A6", steel="#6C6E70",
               pad="#6A6B6D", pad_dark="#2B2B2D", bump="#1C1C1E", green="#93CBB2", yellow="#EDDB60", red="#D0603C", blue="#7684D1", cord="#232325", plug="#303032",
               light_green="#58F07A", light_yellow="#FFD84A", phono_yellow="#D8D060", phono_red="#B04A3C", phono_white="#DEDEDA")
INKS = dict(red="#E66941", white="#F2F3F4")
GROOVE = (0.36, 0.62)                                       # how dark a vent's groove is against the case, at its back and in front

ATLAS = 2048
MARGIN = 16                                                 # the pixels each region's edges are carried out round it
VIEWS = dict(lid=(-154.0, 10.0, -208.6, 1.0), right=(10.0, 154.0, -208.6, 1.0), pad=(-94.0, 94.0, -42.0, 42.0), well=(-142.0, -2.0, -171.0, -14.0), disc=(-60.0, 60.0, -60.0, 60.0),
             back=(-156.0, 156.0, 0.0, 62.0), ports=(-132.0, 0.0, 0.0, 19.5))        # each region's millimetres: x0, x1, y0, y1; the back's x is as it's looked at
REGIONS = dict(lid=(16, 16, 902, 1153), right=(954, 16, 792, 1153), pad=(16, 1205, 996, 445), well=(1048, 1205, 392, 440), disc=(1476, 1205, 440, 440), back=(16, 1686, 1200, 238),
               ports=(1252, 1686, 660, 98))
SWATCHES = {name: (1806 + 44 * (k % 5), 60 + 44 * (k // 5)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
