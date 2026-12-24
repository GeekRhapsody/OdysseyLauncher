"""The Neo Geo AES card's measurements, shared by neogeo_print.py (which draws its printing) and neogeo.py and neogeo_stick.py (which
build it). Plain Python: Blender's Python imports it too.

The Neo Geo AES (SNK, 1990) and its arcade stick. The console's frame, millimetres: x from its middle (left to right), y back from its
front, z up from near its underside (TABLE). The stick's (STICK) is its own, the same way round.

One adjustment solved the cameras of Evan-Amos's four photographs of the console on Wikimedia Commons, one of each corner, with 29
points mirrored in its two halves, to a median of 1.2 to 1.4 pixels of 1920 (a quarter of a millimetre). Scaled by SNK's 325 mm across,
it comes out 236 deep and 59 high; SNK's figures are 237 and 60, the Computer History Museum's 238 and 60. The panels' seams run
straight up it, so following them gave the top's profile, and the photographs were then flattened onto each face and read off. His four
of the stick were solved the same way, scaled by its 280 mm: it comes out 190 deep, SNK's own figure.

The console: a wedge whose top bends a little less steep towards the back (TOP) and is flat behind HUMP; HUMP, a rounded swell about a
stadium, RISE over the wedge; the cartridge slot along its crown, a finger's scoop at each end (SLOT); a ledge sunk in the back edge
with the vents in it, notched slopes at its two ends (LEDGE, VENTS, NOTCHES); RESET in its bowl.

The stick: its top is straight along the front and rises to a ridge highest in the middle of the back (stick_top()), behind which it
falls away; the lever in a wide bowl, the four buttons down a curved trough (TROUGH), SELECT and START.

Two textures, ATLAS square: `print` (REGIONS: the console from above, the lettering larger, its front and back) and `stick`
(STICK_REGIONS: the stick from above, its lettering larger). A region is (x, y, width, height) in pixels, a swatch a block's middle.
"""

import math

import mega_drive_layout as light
from jaguar_layout import through
from xbox_layout import linear, srgb

ATLAS = 1024

# ---- The console -------------------------------------------------------------------------------------------------------------
HALF, BACK = 162.8, 235.6                                    # its plan at SEAM, half across and deep
CORNER = (6.0, 6.5)                                          # the plan's corners, front and back
SEAM = 9.5                                                   # where the upper case stands on the lower one, INSET smaller
INSET, FOOT = 2.0, 3.0
TABLE = -1.7                                                 # what it stands on: its underside is that much lower than first measured
LEAN = 0.045                                                 # how far its sides lean in, for each millimetre up
EDGE = 3.3                                                   # the round along the top's front and sides; the ledge's is LEDGE_EDGE
LEDGE_EDGE = 1.2
TOP = ((-5.0, 5.5, 23.0, 42.0, 61.0, 80.0, 100.0, 123.0, 146.0, 165.0, 180.0, 190.0, 200.0, 240.0),
       (23.6, 25.8, 29.9, 33.7, 37.1, 40.3, 43.4, 46.4, 49.1, 51.2, 52.8, 53.8, 54.0, 54.0))
HUMP = dict(half=92.0, at=145.3, r=45.0)
RISE = ((0.0, 10.0, 16.0, 20.0, 29.0, 37.0, 41.0, 45.0), (6.4, 6.25, 6.0, 5.7, 4.4, 2.2, 1.0, 0.0))
SLOT = dict(half=95.0, front=129.0, back=161.6, r=16.3, scoop=4.6, deep=8.6, doors=147.0, ribs=(-69.0, 0.0, 69.0))
INSERT = (87.0, 195.6)                                       # the panel behind the slot: half across, its back edge
LEDGE = dict(z=50.7, upper=((103.0, 222.0), (99.0, 222.0), (84.5, 206.2), (82.0, 204.2), (79.0, 203.0)),
             lower=((103.0, 226.6), (87.0, 226.6), (75.0, 215.2), (73.0, 213.6), (70.0, 212.7)))        # its slope's two edges, the right half
STEP = (222.0, 226.6)                                        # where the case's own edge comes down to the ledge
VENTS = dict(rows=((227.8, 71.5), (222.7, 67.6), (217.9, 63.7)), middle=24.5, inner=28.8, half=1.05, deep=3.0)
NOTCHES = dict(first=104.4, pitch=5.93, count=9, wide=3.7, deep=2.6)
RESET = dict(at=(-108.0, 73.2), r=22.0, floor=33.0, foot=12.4, button=10.9, top=38.4)
SLIDER = dict(x=-126.5, half=11.5, z=(8.6, 16.6), travel=7.0, well=(-144.6, -113.0, 8.2, 17.2))
PORT = dict(x=60.3, z=12.2, top=13.6, foot=11.9, half=5.0)
PANEL = (77.0, 3.0)                                          # the front's middle, level with the upper case: half across, its foot
REAR = dict(panel=(-151.0, -90.6, 4.4, 33.0), av=(-110.4, 18.6, 7.4), dc=(-140.6, 14.6, 4.6))


def top(y):
    """The wedge's height."""
    return through(*TOP, y)


def away(x, y):
    """How far a point is from the hump's middle line."""
    return math.hypot(max(0.0, abs(x) - HUMP["half"]), y - HUMP["at"])


def surface(x, y):
    """The console's top."""
    d = away(x, y)
    return top(y) + (through(*RISE, d) if d < HUMP["r"] else 0.0)


def scoop(x, y):
    """The top in the finger's scoop at each end of the slot."""
    r = math.hypot(abs(x) - SLOT["half"], y - HUMP["at"]) / SLOT["r"]
    return surface(x, y) - SLOT["scoop"] * max(0.0, 1 - r * r) ** 0.8


def edge_height(y):
    """The height of the case's top edge along its sides: the wedge, then down the notched slope to the ledge."""
    a, b = STEP
    if y <= a:
        return top(y)
    return LEDGE["z"] + (top(a) - LEDGE["z"]) * max(0.0, (b - y) / (b - a))


def stadium(r, steps=20, half=None, at=None):
    """The hump's outline r from its middle line, anticlockwise from its front left."""
    half, at = HUMP["half"] if half is None else half, HUMP["at"] if at is None else at
    right = [(half + r * math.cos(a), at + r * math.sin(a)) for a in (-math.pi / 2 + math.pi * k / steps for k in range(steps + 1))]
    return right + [(-x, 2 * at - y) for x, y in right]


# ---- The stick -----------------------------------------------------------------------------------------------------------------
STICK = dict(half=140.6, depth=190.4, corner=4.8, edge=(4.5, 2.0), band=(3.0, 26.5), foot=(138.2, 0.8, 177.6))        # the round along its top, front and back; its upper half's lower edge, front and back; its foot
RIDGE = ((0.0, 30.0, 48.0, 65.0, 99.0, 129.0, 140.0), (172.0, 174.2, 176.4, 178.5, 182.8, 186.4, 187.6))        # the ridge's y along x
CREST, FALL, REAR_EDGE = 57.8, 0.15, 36.4                    # its height, how it falls to each side, and the back edge's height
BOWL = dict(at=(-61.0, 118.0), r=35.0, deep=5.6, hole=6.4)
LEVER = dict(ball=15.0, shaft=3.9, reach=37.4, way=(0.0, -0.158, 0.987))      # reach: from the hole to the middle of the ball
TROUGH = [(0.6, 92.0), (4.0, 103.0), (10.0, 115.0), (19.0, 128.0), (30.0, 139.6), (45.0, 151.6), (59.0, 161.0), (69.0, 165.8), (77.5, 167.0),
          (86.0, 163.4), (91.4, 155.0), (91.6, 145.4), (87.0, 137.2), (79.0, 131.4), (69.0, 125.4), (59.0, 117.8), (50.0, 109.4), (42.6, 99.4), (37.0, 89.6),
          (33.0, 81.4), (26.6, 75.2), (18.0, 73.0), (8.6, 76.2), (2.4, 83.4)]
TROUGH_DEEP, TROUGH_WALL = 6.0, 3.6                          # its floor below the top, and how far in its wall reaches there
BUTTONS = dict(a=(18.0, 89.5), b=(32.4, 114.7), c=(52.5, 134.8), d=(76.6, 150.1))
BUTTON = dict(r=10.7, over=0.7)
PILLS = dict(select=(-18.0, 159.9, 8.0), start=(18.0, 159.9, -8.0))      # x, y and turn
PILL = dict(size=(18.0, 8.4), over=2.6)
OUTLET = (84.0, 21.0)                                        # where the cable leaves its back: x and z


def fold(x):
    """|x|, rounded where the top's two halves meet."""
    return math.sqrt(x * x + 18.0 ** 2) - 9.9


def ridge(x):
    """The ridge at x: how far back, and how high."""
    return through(*RIDGE, abs(x)), CREST - FALL * fold(x)


def stick_top(x, y):
    """The stick's top: straight lines from its front edge up to the ridge, a little full between them, and down behind it."""
    back, high = ridge(x)
    if y > back:
        return high + (REAR_EDGE - high) * min(1.0, (y - back) / (STICK["depth"] - STICK["edge"][1] - back))
    t = min(1.0, max(0.0, (y - 6.0) / 170.0))
    return 19.4 + (y - 6.0) * (high - 19.4) / (back - 6.0) + 1.4 * math.sin(math.pi * t) * min(1.0, max(0.0, 1.2 - abs(x) / 115.0))


def bowl(x, y):
    """The top in the lever's bowl."""
    r = math.hypot(x - BOWL["at"][0], y - BOWL["at"][1]) / BOWL["r"]
    return stick_top(x, y) - BOWL["deep"] * max(0.0, 1 - r * r)


def normal(height, x, y, step=0.6):
    """Which way a surface, its height height(x, y), faces."""
    a, b = height(x + step, y) - height(x - step, y), height(x, y + step) - height(x, y - step)
    size = math.sqrt(a * a + b * b + 4 * step * step)
    return -a / size, -b / size, 2 * step / size


STICK_AT = (30.0, -245.0, 0.0)                               # where it lies in the console's frame: its front edge's middle, how it is turned
LEAD = [(98.0, -46.0, 3.0), (78.0, -38.0, 0.0), (48.0, -27.0, 0.0), (12.0, -24.0, 0.0), (-16.0, -31.0, 0.0), (-38.0, -46.0, 0.0)]      # its cable's way over the table

# ---- The light in them ------------------------------------------------------------------------------------------------------------
# They are black on a dark grid and stay black: what a studio's lamps would leave on them, seen as the card is turned, is in their
# vertex colours and their printing, as the Jaguar's is.
VIEW = (-10.0, 43.0)                                         # degrees: the right side to the viewer, the top tipped up
LAMPS = (((-0.05, 0.97, 0.24), 0.50, 10.0), ((-0.42, 0.88, 0.22), 0.14, 30.0), ((0.72, 0.52, 0.46), 0.14, 16.0), ((0.05, -0.30, 0.95), 0.05, 14.0),
         ((0.92, -0.10, 0.36), 0.09, 8.0), ((-0.80, 0.30, 0.50), 0.07, 10.0))
EDGE_LAMPS = LAMPS + (((0.0, 0.30, 0.95), 0.34, 16.0),)     # the round along its front catches the light, as the hump's front, which faces the same way, doesn't
STICK_LAMPS = tuple((way, power * 0.6, sharp) for way, power, sharp in LAMPS)      # the console's is the brighter
BOXES = (((-0.42, 0.90, 0.10), 0.90, 0.30), ((0.50, 0.80, -0.30), 0.95, 0.26))
SATIN = (128, 135, 150)
FRONT = (92, 118, 156)                                       # its front's, cooler, as the launcher's low light is warm


def lit(n, share=1.0, colour=SATIN, lamps=LAMPS):
    """The colour of a black satin face looking along n, as the printing has it."""
    v = light.sheen("body", light.seen(n, *VIEW), BOXES, lamps) * share
    return tuple(srgb(linear(c / 255.0) * v) for c in colour)


# ---- The lettering and the textures -------------------------------------------------------------------------------------------------
GOLD, INK = (186, 170, 108), (226, 228, 232)
LETTERING = dict(name=(-1.6, 53.0, 54.0, 9.9), max=(0.0, 44.0, 24.6, 3.4), spec=(0.0, 39.6, 30.6, 3.1), system=(0.0, 35.3, 67.6, 3.2))      # middle, width and height
SNK = (-144.0, 213.4, 24.4, 6.5)
STICK_LETTERING = dict(name=(0.3, 35.0, 45.0, 8.2), max=(0.3, 28.6, 19.0, 2.7), spec=(0.2, 25.4, 23.6, 2.5), system=(0.2, 22.2, 51.6, 2.6))
STICK_SNK = (-123.7, 177.6, 24.6, 6.3)
PADS = dict(a=(-7.6, 95.4), b=(5.6, 120.6), c=(24.8, 142.6), d=(50.6, 161.4))

TOP_VIEW, NAME_VIEW = (-160.0, 160.0, 0.0, 223.0), (-36.0, 36.0, 32.0, 60.0)
FRONT_VIEW, BACK_VIEW = (-162.4, 162.4, 0.0, 26.0), (-162.4, 162.4, 0.0, 52.0)
REGIONS = dict(top=(0, 0, 1024, 714), front=(0, 716, 1024, 82), back=(0, 800, 640, 102), name=(644, 800, 380, 148))
SWATCHES = {name: (16 + 34 * k, 930) for k, name in enumerate((
    "body", "gloss", "dark", "gap", "under", "rubber", "metal", "deep", "button"))}
STICK_VIEW, STICK_NAME_VIEW = (-140.0, 140.0, 0.0, 190.0), (-28.0, 28.0, 19.0, 41.0)
STICK_REGIONS = dict(top=(0, 0, 1024, 695), name=(0, 700, 512, 201))
STICK_SWATCHES = {name: (532 + 34 * k, 720) for k, name in enumerate(("body", "gloss", "dark", "gap", "cable", "button", "ball", "shaft"))}
HOLLOWS = ("dark", "gap", "under", "deep")                   # what is in the shade, in a matte material: the launcher's lights shine on satin
COLOURS = dict.fromkeys(("satin", "matte", "stick", "gloss"), "#FFFFFF")

FPS = 30
LENGTH = 300                 # 10 s
