"""The Odyssey² set's measurements, shared by odyssey2_print.py (which draws its printing) and odyssey2.py (which builds it). Plain Python:
Blender's Python imports it too.

The Magnavox Odyssey² (1978) and its two joysticks, the model whose joysticks plug in at the back. Millimetres. The console is measured in
its keyboard's frame: x from its middle (left to right), y back from its silver top's front edge, z off the keyboard's panel; it stands on
the table tipped TILT degrees about PIVOT. Solved from photographs on Wikimedia Commons: the keyboard's 48 keys, a flat grid, gave the
cameras of Evan-Amos's four corners and of the set with its joysticks (0.6 pixels, median, of 1,920), and of the Philips Videopac G7000, the
same mouldings, from its right (0.8); the case's own corners then place each other from two or more of them, to between 1 and 4 pixels
(a millimetre at most). Scaled to 341 mm across, the mean of six museums' and collectors' figures (337 to 350); its height then comes out at
114 mm (theirs are 108 to 115).

The case: a silver-painted top, its front the keyboard's slope and its back a second plane, RISE degrees steeper, both with a panel sunk into
them; under it the black upper shell, flaring out to the seam, its back leaning out in a curve; and the lower shell, drawn in under it.
Loops are lines round the case, all of one count of points, so walls join them.

The joystick is measured in its own frame: x across, y towards its cord, z up from the table; from four of them beside the solved consoles
(2 pixels in the set's own photograph). It comes out 89 x 114 mm over its skirts, 74 high; the Computer History Museum's is 92 x 117 x 89.

One texture (ATLAS square, REGIONS, each a window of the model in VIEWS, and SWATCHES).
"""

import math
import os
import re

TILT, PIVOT = 7.82, (37.0, -50.6)                           # its tip on the table, about its underside's front line
CREASE, FLAT = 206.7, 8.5                                   # where the slope begins, back from the front edge; the silver over the keyboard's panel
RISE = 25.1
UP = (math.cos(math.radians(RISE)), math.sin(math.radians(RISE)))

# The loops round the case: y in front, half its width there, at the crease and at the back, y at the back, its corners' radii in front and behind.
CREST = dict(front=0.0, half=(161.0, 160.9, 154.5), back=260.7, r=(7.0, 6.0))
SEAM = dict(front=-2.9, half=(163.2, 163.2, 156.6), back=264.5, r=(8.0, 7.0))
SHELL = dict(front=-7.0, half=(167.4, 170.5, 161.5), back=317.0, r=(9.0, 13.0))
FOOT = dict(front=4.0, half=(153.0, 155.0, 150.0), back=288.0, r=(12.0, 14.0))
# Their heights: (y, z) along the case.
SEAM_Z = ((-2.9, -1.5), (CREASE, -4.4), (264.5, 23.6))
SHELL_Z = ((-7.0, -16.5), (211.0, -30.0), (317.0, -21.0))
FOOT_Z = ((4.0, -26.0), (37.0, -50.6), (198.0, -72.7), (288.0, -63.0))
BULGE = 23.0                                                # how far the back's curve stands over a straight line from the seam to the shell's edge, x4

# The keyboard's panel and its well: x, y, corners' radius; how much smaller its floor is, all round.
KEYBOARD = dict(x=(-93.0, 142.2), y=(17.6, 180.6), r=7.0, inset=1.8)
U = 21.91                                                   # the keys' pitch
KEY = (16.4, 8.4, 1.9)                                      # a key's white patch, and its corners' radius
LINE, GAP = 0.62, 0.62                                      # the ring round a key, and the black between
ROWS = ((-73.6, 160.8, "0123456789"), (-74.0, 136.0, ("plus", "minus", "times", "divide", "equals", "yes", "no", "clear", "enter", "reset")),
        (-74.8, 101.8, "QWERTYUIOP"), (-64.2, 81.4, "ASDFGHJKL"), (-53.0, 60.8, tuple("ZXCVBNM") + ("dot", "query")))
SPACE = dict(x=(-7.0, 54.2), y=(34.8, 43.4))
BOXES = (dict(x=(-87.0, 139.4), y=(153.4, 173.4), gaps=((14.0, 36.4),)), dict(x=(-87.0, 139.4), y=(127.6, 147.2), gaps=((-42.0, -17.6), (60.8, 75.2), (114.6, 130.4))),
         dict(x=(-88.6, 141.0), y=(26.6, 113.7), gaps=((16.0, 34.4),)))
STRIPES = dict(y=(35.4, 43.0), left=(-87.6, -9.2), right=(56.4, 140.0), pitch=1.2)

# The slope's frame: x, up it from the crease, off it. The slot's panel, sunk into it: its well's corners (left and right, at its foot and its
# top), its floor's; and on the floor, the white frame, the slot (its shaft upright, as the case stands), POWER and the stripes.
PANEL = dict(well=((-92.5, 142.6), (-92.5, 137.4), 9.2, 52.2, 7.0), floor=((-90.7, 138.0), (-90.7, 133.4), 11.2, 48.7, 5.0), deep=4.9,
             frame=((-89.2, 136.4), (-89.2, 132.0), 12.8, 47.0, 4.4))
SLOT = dict(x=(-39.0, 40.2), t=(16.9, 43.1), r=4.5, deep=44.0)
BARS = (dict(x=(-87.4, -41.2), t=(17.7, 42.8), grow=1), dict(x=(42.2, 61.4), t=(17.4, 42.8), grow=-1),
        dict(x=(61.9, 78.0), t=(23.5, 36.7), grow=1), dict(x=(93.4, 110.8), t=(23.5, 36.7), grow=-1))
POWER = dict(at=(85.7, 31.0), foot=(14.6, 14.6), top=(11.6, 11.6), high=5.6)
WORDS = 2.3                                                 # how far the panel's own words stand down the slope from where the silver's would

# The back: the vents in its upper half (the first, their pitch, a slot's width, how many; between which two rows of the curve), the bay below.
VENTS = dict(first=-120.7, pitch=5.411, width=1.8, count=46, rows=(0.47, 0.83), z=(-10.6, 10.0))
BAY = dict(x=(-17.0, 69.0), jack=2.0, ports=(25.0, 54.6))

# A joystick: its lid (its top's edge, its skirt), its case, the plate on it, the square round the star; the star's points; the stick.
STICK = dict(top=(41.0, 55.5, 37.0), skirt=(44.6, 57.0, 19.0), lip=33.0, case=(42.4, 55.4), foot=(39.6, 51.0), r=5.0, plate=(31.5, 45.0, 3.0), square=(-28.6, 28.6, -22.0, 21.0),
             star=(14.6, 11.2, 8), deep=9.0, action=(-31.5, -9.4, 23.0, 45.0), shaft=2.6, knob=((4.7, 15.0), (4.9, 16.5), (6.9, 36.5), (6.9, 38.4), (6.0, 39.6)))
YAW, PITCH = -16.0, 40.0                                    # the card's turn (its right end to the viewer) and tip
PADS = (dict(at=(-100.0, -92.0), turn=6.0), dict(at=(52.0, -140.0), turn=-7.0))      # where each stands, as the card shows it; its turn there
# Their leads, along the table in the console's frame, from its front to its back, both by its left.
LEADS = (((-150.0, -60.0), (-167.0, -36.0), (-165.0, 40.0), (-166.0, 150.0), (-163.0, 225.0), (-140.0, 262.0), (-100.0, 280.0)),
         ((36.0, -56.0), (-20.0, -42.0), (-90.0, -40.0), (-140.0, -46.0), (-161.0, -34.0), (-160.0, 40.0), (-161.0, 150.0), (-158.0, 222.0), (-134.0, 256.0), (-60.0, 284.0)))

# The cartridge: its size, the handle's opening, how far it stands out of the slot, its label.
CART = dict(size=(75.0, 19.0, 118.0), hole=(53.0, 72.0, 106.0), out=80.0, label=(66.0, 34.0, 34.0))


def along(points, y):
    """A height read off (y, z) points, straight between them and on past the ends."""
    points = list(points)
    (y0, z0), (y1, z1) = next(((a, b) for a, b in zip(points, points[1:]) if y <= b[0]), points[-2:])
    return z0 + (z1 - z0) * (min(max(y, points[0][0]), points[-1][0]) - y0) / (y1 - y0)


def slope(x, t, h=0.0):
    """A point of the slope: x, up it, off it."""
    return x, CREASE + t * UP[0] - h * UP[1], FLAT + t * UP[1] + h * UP[0]


def crest_z(y):
    return FLAT + max(0.0, y - CREASE) * UP[1] / UP[0]


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def outlines(name):
    """A word's outlines from odyssey2_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "odyssey2_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [loop for loop in loops if len(loop) > 2]


# How each stuff shows the light where it faces n (one of the set's own directions), over the launcher's own lights, which draw no shadows.
LAMPS = (((-0.3, -0.25, 0.92), 0.62, 1.4), ((0.75, -0.55, 0.36), 0.34, 2.0), ((0.0, 0.75, 0.66), 0.3, 2.0), ((-0.9, 0.0, 0.44), 0.3, 2.0))
AMBIENT = 0.21


def plastic(n):
    """Black plastic: how much of its colour it shows."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / math.sqrt(sum(p * p for p in lamp))) ** sharp
    return min(1.0, total)


def cast(n):
    """The tint that takes the launcher's lights' own colours back out of dark plastic: warm from below on what faces forwards, blue from above."""
    ahead, up, down = max(0.0, -n[1]), max(0.0, n[2]), max(0.0, -n[2])
    return 1.0 - 0.70 * ahead * (1.0 - 0.6 * up) - 0.45 * down * (1.0 - ahead), 1.0, 1.0 - 0.20 * up - 0.25 * ahead * up


def sheen(n, x):
    """The silver paint, as photographed: brightest on the slope behind the keyboard, which leans to the viewer, a fifth duller on the keyboard's
    and dullest down its front and its ends, falling a little from left to right; and the launcher's lights' colours taken back out."""
    ahead, up = max(0.0, -n[1]), max(0.0, n[2])
    lean, face = 2.0 * ahead * up * (1.0 - 1.6 * max(0.0, ahead - 0.56)), ahead * (1.0 - up)
    tone = min(1.0, 0.56 + 0.44 * lean + 0.24 * face - 0.33 * max(0.0, n[0]) - 0.03 * x / 170.0)
    return tone * (1.0 - 0.30 * face), tone * 0.965, tone * (0.86 - 0.11 * face - 0.04 * lean + 0.12 * max(0.0, n[0]))


COLOURS = dict(silver="#B5B4AD", black="#3A3B3C", under="#303132", gap="#262728", well="#141415", dark="#0C0C0D", panel="#151517", print="#E4E4E0", red="#D8321E", ink="#1E1E20", key="#D9D9D5",
               power="#E02A1C", pad="#383838", low="#525252", plate="#333333", action="#CF2A22", knob="#232324", steel="#77756F", cord="#3E3E3F", cart="#2E2F31", pin="#B9B6AC")

ATLAS = 2048
MARGIN = 16                                                 # the pixels each region's edges are carried out round it
VIEWS = dict(keys=(-93.0, 142.2, 17.6, 180.6), slot=(-92.6, 139.0, 10.0, 50.0), name=(-151.0, -96.0, 20.0, 43.0), vents=(-130.0, 130.0, -12.6, 12.0), bay=(-18.0, 70.0, 0.0, 34.0),
             plate=(-33.0, 33.0, -47.0, 47.0), label=(-33.0, 33.0, 0.0, 34.0))    # each region's millimetres: x0, x1, y0, y1
REGIONS = dict(keys=(16, 16, 1760, 1220), slot=(16, 1272, 1760, 304), name=(16, 1612, 440, 184), vents=(492, 1612, 1284, 122), bay=(492, 1770, 528, 204),
               plate=(1056, 1770, 188, 262), label=(1280, 1770, 496, 256))
SWATCHES = {name: (1840 + 44 * (k % 4), 60 + 44 * (k // 4)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
