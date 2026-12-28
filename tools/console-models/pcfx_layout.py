"""The PC-FX's measurements, shared by pcfx_print.py (which draws its printing) and pcfx.py (which builds it). Plain Python: Blender's Python
imports it too.

NEC's PC-FX (1994), a tower. Millimetres: x from its middle (to the right as it faces us), y back from the middle of its front, z up from the
table. The cameras of eight of Evan-Amos's photographs on Wikimedia Commons (four corners, the front, the back and both sides) were solved
together with the console's shape, and scaled to the Computer History Museum's 267 mm (10.5 inches) from front to back; it then comes out 133 mm
wide and 242 high, the museum's 5.25 and 9.5 inches being 133 and 241. The camera of a ninth, with the lid up, gave the lid's hinge and how far it
opens, and the drive's deck.

The console: the front and the back are a little bowed (front, back). Two pillars run up the front and join in the cap's front piece; between them
is a strip of three modules, bowed further, its sides stepped back. The cap along the top is in three pieces, a shallow channel along its middle:
the front piece, with a dish across its back (scoop) that shows the lid's front face, and the tongue that opens it; the lid; the back piece with
its vents. Each side is a frame (side): level round its edges, curving in to a panel of vents set in a groove, and further in under the panel.

The pad has its own frame: x across, y towards its cord, z up from the table. Its size, 163 mm across: from the two photographs of it plugged in,
whose cameras were solved, 162; from its cord's thickness there and on the pad, 162 to 170.

One texture (ATLAS square, REGIONS), each region in the millimetres of VIEWS, and swatches. A region is (x, y, width, height) in pixels.
"""

import math
import os
import re

# ---- The console -----------------------------------------------------------------------------------------------------------------
HALF, DEPTH, TOP = 66.4, 267.0, 242.2                       # half its width, its depth, its height
CAP = 222.2                                                 # the foot of the cap
SOFT = 2.4                                                  # how far the cap's edges and the upright corners are rounded
CHANNEL = dict(half=4.0, z=239.4)                           # along the cap's middle
PILLAR = dict(edge=33.5, inner=27.2, back=5.2)              # where a pillar's front turns in, its inner edge, and that edge's y
SEAMS = (14.2, 257.0)                                       # the side's upright seams, y

HEAD = 35.4                                                 # the front piece's back end
LID = dict(y=(36.7, 174.3), hinge=(196.9, 236.4), open=59.5, wall=2.2, roof=238.2)      # its ends; the hinge, y and z; its inside
REAR = 176.2                                                # the back piece's front end
SCOOP = dict(reach=57.5, back=23.2, deep=6.6, power=2.0)  # the dish behind the front piece's top: its half width, how far forward and how deep
TONGUE = dict(x=(-3.0, 3.0), y=(13.6, 31.2), z=(239.7, 242.2))
SLOT = (31.2, 76.0)                                         # the dark slot in the channel behind it, y
VENTS = dict(first=13.8, pitch=8.13, wide=2.0, count=6, y=(188.0, 258.0))       # the back piece's, on each side

STRIP = dict(half=21.2, edge=25.7, y=0.5, bow=0.0068, foot=8.4, side=3.4)      # the front's strip: its even part, its stepped edge, how far that goes back
MODULES = (91.6, 156.6)                                     # the joints between its three modules
BUTTON = dict(x=9.5, z=(181.6, 200.2), y=1.5, press=1.8)    # the tile with the badge: it's the power button
SHADE = 170.6                                               # the foot of the hollow under it
LIGHTS = dict(power=168.5, busy=160.3, size=1.6)
DOTS = 8.13                                                 # the dots' pitch, everywhere on it
PORTS = dict(x=10.0, z=(19.7, 87.9), plate=(9.6, 22.7, 76.4), y=14.6, at=(66.2, 38.0))      # the window's outline; the metal plate, half its width, foot and top; its y; the sockets
MARKS = (68.6, 41.6)                                        # the small sign beside each socket, z
BASE = dict(half=27.0, y=5.6, bow=0.0052, high=9.0)
MARK = (44.0, 58.6, 10.0, 18.4)                             # Compact Disc's mark on the right pillar

# ---- The sides, y and z ----------------------------------------------------------------------------------------------------------
MIDDLE = 135.0                                              # they are the same before and behind it
FIELD = ((74.0, 56.0), (78.0, 57.7), (82.0, 59.7), (86.3, 61.3), (91.0, 62.6), (95.5, 63.6), (103.6, 65.1), (111.8, 66.1), (118.0, HALF))     # how far from it, and x there
SLOPE = (180.3, 192.0)                                      # over the panel: its foot, at FIELD's 61.3, and its top
HOLE = dict(half=86.3, z=(7.5, 180.3), x=55.0)              # the groove round the panel
PANEL = dict(half=84.2, z=(10.6, 178.6), edge=3.0, x=(57.6, 60.8))          # and its stepped edge: how wide, and x at its foot and its top
GRID = dict(y=78.0, z=150.9, count=15)                      # the first dot, and how many across and down
CUTS = dict(up=((150.0, 175.0), (13.5, 37.6)), across=((55.0, 79.4), (190.4, 214.8)), wide=2.0)      # the longer vents round the dots: z of the upright ones, y of the others
RIBS = (216.0, 221.0)                                       # the ribbed band under the cap
LOW_VENTS = (5.6, 9.6)                                      # the row under the panel
REAR_CUTS = dict(y=(230.5, 238.6, 246.8), z=(7.0, 180.7), wide=2.0)

# ---- Under the lid ---------------------------------------------------------------------------------------------------------------
DECK = dict(half=63.0, y=(36.7, 176.2), z=224.5)
TABLE = dict(y=101.5, r=17.0, high=226.0)                   # the turntable
HUB = dict(r=7.3, high=228.4, ball=230.4)
SLED = dict(half=6.5, y=(118.0, 174.0), lens=126.2)
DISC = dict(r=60.0, hole=7.5, thick=1.2)
ARMS = dict(x=(58.6, 62.6), r=(31.0, 50.0), turn=(3.0, 74.0))          # the lid's arms: rings about the hinge, their ends in degrees down from level
RIBBING = dict(rings=(18.5, 33.0, 47.0), foot=231.4, spokes=12, clamp=229.6)

# ---- The back, x as the console faces --------------------------------------------------------------------------------------------
LABEL = (-31.0, 32.0, 184.2, 220.6)
DOOR = (-31.0, 31.6, 69.0, 178.6)
SOCKETS = dict(window=(-32.0, 31.6, 19.4, 64.4), y=249.0, red=(11.5, 53.6), white=(-2.7, 53.6), yellow=(-2.2, 30.6), svideo=(11.8, 30.4), out=6.6)
BACK_CUTS = dict(x=(38.6, 46.8, 55.0), z=(7.0, 178.8), wide=2.0)
BACK_FOOT = 11.5                                            # under it, the base is set back
CORD_HOLE = (-26.2, 5.4)

# ---- The gamepad -----------------------------------------------------------------------------------------------------------------
PAD_RIGHT = ((0.0, -27.6), (4.9, -27.7), (9.1, -27.9), (13.8, -28.2), (17.0, -28.7), (19.7, -29.4), (22.5, -31.0), (25.2, -33.0), (28.2, -35.6), (30.4, -36.5), (33.2, -36.5), (42.6, -35.8),
             (55.7, -34.8), (63.9, -33.9), (70.7, -31.3), (75.6, -27.4), (79.2, -22.6), (81.1, -17.2), (81.5, -11.5), (81.1, -5.7), (80.2, 0.0), (79.0, 5.5), (77.5, 10.9), (75.6, 16.1),
             (73.3, 21.0), (70.6, 25.7), (68.6, 27.8), (65.6, 29.4), (58.5, 31.1), (51.4, 32.3), (45.6, 33.2), (36.2, 34.9), (28.0, 35.8), (21.0, 36.3), (14.0, 36.5), (7.0, 36.6), (0.0, 36.6))
PAD_OUTLINE = PAD_RIGHT + tuple((-x, y) for x, y in reversed(PAD_RIGHT[1:-1]))
PAD = dict(high=20.0, round=6.0, grip=0.6, bar=7.0, joint=27.0)       # its top; the round of its edges; the grips' and the bar's undersides
STICK = dict(at=(-50.8, -2.4), r=16.1, well=16.7, arm=(4.6, 6.1), reach=14.8)   # the round pad: its middle, its radius, the cross on it, its arms wider at their ends
KEYS = dict(I=(66.3, -1.9), II=(52.1, -6.2), III=(38.8, -12.6), IV=(33.1, 1.9), V=(46.5, 8.1), VI=(60.6, 12.7))
KEY = dict(r=5.75, high=2.4, press=1.6)
SWITCHES = dict(at=((-1.0, 7.9), (-1.0, -3.6)), size=(8.1, 3.6))
PILLS = dict(at=((-7.2, -16.9), (6.1, -16.9)), size=(10.2, 3.5))
PANELS = (((78.3, -6.0), (75.4, 8.0), (71.6, 18.6), (69.0, 22.4), (65.6, 23.4), (60.0, 23.2), (48.0, 20.6), (38.0, 17.0), (31.0, 13.0), (27.2, 8.0), (25.4, 2.0), (25.7, -4.0), (28.4, -13.0), (33.4, -21.0),
           (40.0, -27.6), (43.0, -29.4), (56.0, -28.0), (64.0, -27.0), (71.0, -23.6), (76.0, -17.0)), 3.2)       # the hollow round the keys (the round pad's is its mirror), and its slope's width on the inside
EMBLEM = (-0.2, 28.6, 0.78)                                 # the badge again, moulded: its middle, its size

# ---- The card ----------------------------------------------------------------------------------------------------------------------
YAW, PITCH = -39.0, 22.0                                    # its turn (its right side to the viewer) and tip
PAD_AT, PAD_TURN = (-40.0, -78.0), 6.0                      # the pad's middle as the card shows it, x and y after YAW, and its turn there
PLUG = dict(size=(16.4, 24.6), long=43.0, nose=(12.0, 18.6))
CORD_R = 2.35
CORD = ((-46.0, -54.0, 44.0), (-56.0, -58.0, 17.0), (-75.0, -46.0, 3.4), (-94.0, -28.0, 2.6), (-92.0, -6.0, 2.6), (-70.0, 4.0, 2.6), (-46.0, -8.0, 3.0), (-36.0, -30.0, 6.0))      # as the card shows it: down from the plug, round and into the pad


def between(points, t):
    """A line through (t, value) points, at t."""
    for (a, one), (b, two) in zip(points, points[1:]):
        if t <= b:
            return one + (two - one) * max(0.0, t - a) / (b - a)
    return points[-1][1]


def front(x):
    """The front's y: it is bowed."""
    return 0.00116 * x * x


def back(x):
    return DEPTH - 0.00054 * x * x


def strip(x):
    """The y of the strip up the front's middle."""
    return STRIP["y"] + STRIP["bow"] * x * x


def field(t):
    """The side's x at t from its middle, under the slope."""
    return between(FIELD, t)


def side(y, z):
    """The side's x at a point of it: the frame round the panel."""
    low, _ = SLOPE
    rise = (HALF - field(HOLE["half"])) / (SLOPE[1] - low)
    x = field(abs(y - MIDDLE))
    return min(HALF, max(x, field(HOLE["half"]) + (z - low) * rise)) if z > low else x


def rim(x):
    """The dish's front edge, y."""
    s = SCOOP
    return HEAD - s["back"] * (1.0 - min(1.0, abs(x) / s["reach"]) ** s["power"])


def dished(x, y):
    """The height of the front piece's top, dish and all."""
    first, last = rim(x), HEAD
    if y <= first or last - first < 0.2:
        return TOP
    deep = SCOOP["deep"] * (1.0 - min(1.0, abs(x) / SCOOP["reach"]) ** SCOOP["power"])
    return TOP - deep * (1.0 - (1.0 - min(1.0, (y - first) / (last - first))) ** 1.6)


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def outlines(name):
    """A word's outlines from pcfx_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pcfx_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [loop for loop in loops if len(loop) > 2]


# The light baked into the plastic, so that in the app its faces stand in the photographs' order (the top, the front, the side, the slope over the
# panel): ambient, then lamps (towards it, power, sharpness).
AMBIENT = 0.40
LAMPS = (((0.0, 0.0, 1.0), 0.44, 1.0), ((0.0, -1.0, 0.0), 0.57, 1.5), ((1.0, 0.0, 0.0), 0.34, 1.0), ((-1.0, 0.0, 0.0), 0.16, 1.0), ((0.0, 1.0, 0.0), 0.14, 1.0), ((0.0, 0.0, -1.0), 0.30, 1.0))


def lit(n):
    """How much of its colour plastic shows where it faces n, one of the set's own directions."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
    return min(1.0, total)


def cast(n):
    """The tint that takes the launcher's lights' own colours back out of white plastic: violet on the front, cream on the right side, blue on the top,
    red on what looks down."""
    ahead, right, up, down = max(0.0, -n[1]), max(0.0, n[0]), max(0.0, n[2]), max(0.0, -n[2])
    turned = min(0.2, max(0.0, -n[0])) * ahead              # what is turned further into the violet: the left pillar's bow, the right one's bevel
    return 1.0 - 0.08 * ahead - 0.06 * right - 0.25 * down, 1.0 - 0.01 * right, 1.0 - 0.33 * ahead - 0.13 * up - 1.2 * turned


COLOURS = dict(case="#F8F8F7", shaded="#DCDCDB", gap="#6E6E6F", joint="#E2E2E2", groove="#A6A6A7", under="#8C8C8C", inside="#E4E4E4", dark="#101011", slot="#3A3A3B", ink="#6F6F72", metal="#8B8A84", steel="#B4B5B6", key="#9C9BA3",
               pad="#EDEDEF", pad_ink="#8C8C95", cord="#86858E", plug="#F4F4F4", purple="#3B1C5A", yellow="#E3C32C", red="#8E2238", lilac="#D9D6E2", label="#E6E5DF", power_lit="#5CF07C",
               busy_lit="#FF4A34", phono_red="#7A2A22", phono_white="#E4E4E0", phono_yellow="#D8C02C", lens="#8FA3C8")

ATLAS = 2048
MARGIN = 16                                                 # the pixels each region's edges are carried out round it
VIEWS = dict(side=(0.0, 268.0, 0.0, 223.0), power=(-26.0, 26.0, 156.6, 222.6), door=(-26.0, 26.0, 91.6, 156.6), ports=(-26.0, 26.0, 8.0, 91.6), rear=(-67.0, 67.0, 175.0, 268.0),
             back=(-67.0, 67.0, 0.0, 223.0), pad=(-84.0, 84.0, -39.0, 39.0), deck=(-64.0, 64.0, 36.0, 177.0), disc=(-60.0, 60.0, -60.0, 60.0), mark=MARK)      # each region's millimetres: x0, x1, y0, y1; the back's x is as it's looked at
REGIONS = dict(side=(16, 16, 1233, 1026), power=(1285, 16, 598, 759), back=(1566, 811, 466, 776), pad=(16, 1078, 941, 437), ports=(1075, 1078, 343, 551), rear=(16, 1551, 607, 421),
               disc=(659, 1551, 380, 380), deck=(1075, 1665, 334, 367), door=(1445, 1623, 290, 363), mark=(1285, 811, 158, 91))
SWATCHES = {name: (1925 + 44 * (k % 3), 60 + 44 * (k // 3)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
