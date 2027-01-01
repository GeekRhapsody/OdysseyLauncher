"""The Casio PV-1000 card's measurements, shared by pv1000_print.py (which draws its printing) and pv1000.py (which builds it). Plain Python:
Blender's Python imports it too.

Casio's PV-1000 (1983) and its TJ-1 joystick, both navy blue, measured on Evan-Amos's photographs of them on Wikimedia Commons (public domain): the
console's four corner views solved together, its plan held symmetrical and the printed words matched between the views, and four views of the
joystick solved the same way. No maker's figure was found. Two known pin pitches in the photographs of the opened console give the scale and agree
to 0.2%: the cartridge connector's 18 contacts and the processor's legs, both 2.54 mm apart. That makes the console 278 x 188 x 50 mm. The
joystick's size comes from two owners' photographs of both on one table.

Millimetres: x from the console's middle (left to right), y back from its front edge, z up from the table.

The console: a slab (LEVEL high, its two halves meeting at SEAM, its sides leaning out to there) and on it a flat deck, a half disc carried straight
back to the back edge (DECK), from whose edge the plastic falls in one long hollow curve all the way round (COVE, read off the back's own
outline). Six grooves run over the back's top and down its ends, the deck's share of them cut through as vents; one more line runs across in front of
them, with the lamp's window in it. The slot is a recess in the deck: a ledge with the words, and a flap sunk behind it. The joystick's own frame has its origin
on the table under its stick, y towards the end its cable leaves by.
"""

import math

HALF, DEEP = 139.2, 187.8
LEVEL, TOP, SEAM = 31.8, 50.2, 15.6
SIDE = [(0.0, 134.6), (1.2, 136.6), (3.5, 137.9), (SEAM, 139.2), (27.0, 138.4)]                # half the width at each height
FRONT = [(0.0, 3.4), (1.2, 1.7), (3.5, 0.9), (SEAM, 0.0), (27.0, 0.8)]                       # the front's y at each height, and the back's
BACK = [(0.0, 184.4), (1.2, 186.1), (3.5, 186.9), (SEAM, 187.8), (27.0, 187.0)]
ROUND = dict(front=1.1, side=3.2, back=1.6)                  # the top edges' radii
CORNER = 3.4                                                 # the upright corners' radius

DECK = dict(r=80.7, y=122.7)
COVE = [(0.0, 50.2), (0.5, 48.6), (1.3, 46.3), (2.6, 43.8), (4.4, 41.4), (6.6, 39.3), (9.3, 37.2), (12.3, 35.3), (15.6, 33.8), (19.3, 32.7), (23.5, 32.05),
        (28.0, LEVEL)]                                       # how far out from the deck's edge, and how high

GROOVES = [157.8 + 4.55 * k for k in range(6)]               # their front edges
GROOVE = 1.5
LINE = (123.6, 1.3)                                          # the line across: its front edge, its width
VENTS = dict(x=54.4, bars=(-27.7, 0.0, 27.7), bar=1.8)

SLOT = dict(x=55.4, y=(102.0, 136.0), r=2.4, ledge=112.2, step=0.6, flap=4.4, floor=6.6, thick=0.8, hinge=134.4)
LAMP = dict(x=(109.3, 114.9), y=(122.7, 124.9))
POWER = (107.0, 119.2, 119.6, 2.0)                           # the moulded word: from, to, its foot, its height

SOCKETS = dict(x=(-24.5, 24.5), z=(5.0, 20.2), r=2.6, deep=3.0, at=(-14.5, 14.5), high=12.7, size=6.2)
SWITCH = dict(y=(83.3, 134.5), z=(6.8, 25.0), r=9.0, deep=4.0, block=(100.2, 120.4, 9.4, 24.6), rocker=(103.2, 117.4, 12.4, 22.4), turn=8.0)
CHANNEL = dict(y=(121.0, 128.6), z=(4.8, 13.6), deep=3.0)    # the television channel's switch, in the left end
AERIAL = dict(x=(-120.4, -83.0), high=23.5, deep=7.0, at=(-104.6, 16.2), r=7.0)             # the back's notch with the aerial lead's socket in it
MAINS = dict(at=(110.4, 14.6), r=4.8)

DOTS = dict(x=(82.9, 99.4), y=(13.0, 11.35, 9.7), count=13, r=0.48)

# The game pack: its face from scans (106.3 x 67.6 mm), its thickness as before. In the slot it stands OUT over the deck, its blue panel alone
# showing: solved from the picture on the console's own box.
CART = dict(size=(106.3, 67.6, 16.2), out=24.5, y=126.1, label=(4.0, 102.3), panel=30.6, band=(33.2, 38.8), end=64.2)

# The joystick.
JOY = dict(high=25.3, end=93.3, panel=26.8, seam=12.3, ring=26.4, groove=(15.2, 7.04, 10, 1.2))
JOY_SIDE = [(28.0, 25.3), (30.6, 24.9), (33.2, 23.5), (35.8, 20.9), (37.7, 17.2), (38.7, 12.3), (38.3, 8.3), (36.6, 4.6), (33.4, 1.5), (29.4, 0.0)]
BUTTONS = dict(x=13.4, y=38.6, r=7.0, sunk=0.35)
PLATE = dict(x=27.0, y=(58.2, 71.4), high=2.7, soft=0.9)     # ATTACK-B, the white bar
DOME = [(-2.0, 22.4, 0.0), (-0.6, 23.0, 0.0), (0.7, 22.8, 0.0), (2.4, 21.8, 0.0), (4.0, 20.2, 0.18), (5.5, 18.4, 0.5), (6.8, 17.0, 0.82), (8.0, 16.4, 1.0)]   # height over the top, radius, how far it has turned into the grip
GRIP = dict(x=11.7, y=15.5, power=2.3, lean=0.05, top=99.8, slant=10.0, ribs=(8.5, 80.5, 15), rib=1.0)
FIRE = dict(r=7.4, high=6.3)
SCREWS = (18.0, 65.4)
SLIDE = dict(x=(1.6, 21.6), z=(8.2, 16.4), slot=(-26.6, 26.6), out=1.4)
RELIEF = (-16.9, 13.4)                                       # where the cable leaves the end: x, height

YAW, PITCH = -24.0, 37.0


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


JOY_AT = (-101.0, -99.0)                                     # as seen() takes it
JOY_TURN = -YAW + 3.0
CORD = [(-88.0, 12.0, 4.0), (-66.0, 12.0, 2.2), (-54.5, -10.0, 2.1), (-53.0, -42.0, 2.1), (-49.0, -66.0, 2.1), (-40.0, -74.0, 2.3), (-34.0, -62.0, 4.2)]
CORD_R = 2.0


def between(points, t):
    """A line through (t, value) points, at t, its ends carried on level."""
    if t <= points[0][0]:
        return points[0][1]
    for (a, one), (b, two) in zip(points, points[1:]):
        if t <= b:
            return one + (two - one) * (t - a) / (b - a)
    return points[-1][1]


def out(x, y):
    """How far a point is outside the deck's edge (negative on it)."""
    return (abs(x) if y > DECK["y"] else math.hypot(x, y - DECK["y"])) - DECK["r"]


def height(x, y):
    """The console's top at a point, before its edges are rounded."""
    return between(COVE, out(x, y))


# The light baked into the plastic: ambient, then lamps (towards it, power, sharpness). In the photographs the cove's far side catches a broad highlight.
AMBIENT = 0.40
LAMPS = (((0.0, 0.0, 1.0), 0.32, 1.0), ((0.22, -0.60, 0.77), 0.34, 14.0), ((0.0, -1.0, 0.0), 0.20, 2.0), ((1.0, 0.0, 0.0), 0.14, 2.0), ((-1.0, 0.0, 0.0), 0.06, 2.0))


def lit(n):
    """How much of its colour plastic shows where it faces n, one of the set's own directions."""
    return min(1.0, AMBIENT + sum(power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp for lamp, power, sharp in LAMPS))


def cast(n):
    """The tint that takes the launcher's lights' own colours back out of the plastic: warm on what faces forwards or right, blue from above."""
    ahead, up, down, left, right = max(0.0, -n[1]), max(0.0, n[2]), max(0.0, -n[2]), max(0.0, -n[0]), max(0.0, n[0])
    return 1.0 - 0.36 * ahead * (1.0 - up) - 0.45 * down - 0.08 * right, 1.0, 1.0 - 0.08 * up - 0.13 * ahead - 0.08 * left


# The blue is matched to the photographs converted from their Adobe RGB (56, 89, 126 on the top there), and to owners' own, a little less green.
COLOURS = dict(case="#3E5F88", inside="#39577E", rib="#253A5A", slot="#10131C", under="#263B5C", dark="#17191F", black="#26272B", housing="#3A3B40", rocker="#45464B", white="#F1F1EC", red="#E8203A",
               lit="#FF3B30", plate="#F4F3EA", button="#3E5F88", slide="#2C6596", cart="#1E2B48", cord="#2B2C30", plug="#2A2B2F", metal="#B9BBBE", ring="#1D2029")
AQUA, WHITE = "#38DFCF", "#F4F5F7"

ATLAS = 2048
MARGIN = 10                                                  # the pixels each region's edges are carried out round it
# Each region's millimetres, x0, x1, y0, y1; the back's and the joystick's end are as they're looked at.
VIEWS = dict(top=(-140.0, 140.0, -2.0, 190.0), side=(-2.0, 190.0, 0.0, 52.0), wall=(0.0, 4.0, 0.0, 54.0), front=(-26.0, 26.0, 4.0, 21.0), joy=(-40.0, 40.0, -40.0, 96.0),
             joy_side=(-40.0, 96.0, 0.0, 27.0), end=(-40.0, 40.0, 0.0, 27.0), face=(-53.15, 53.15, 0.0, 67.6), cap=(-53.15, 53.15, -8.1, 8.1))
REGIONS = dict(top=(16, 16, 1400, 960), joy=(1440, 16, 480, 816), wall=(1960, 16, 32, 432), face=(16, 1000, 850, 541), cap=(16, 1565, 850, 130), side=(16, 1720, 864, 234),
               joy_side=(890, 1000, 680, 135), end=(890, 1160, 640, 216), front=(890, 1400, 520, 170))
SWATCHES = {name: (900 + 44 * (k % 10), 1620 + 44 * (k // 10)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
