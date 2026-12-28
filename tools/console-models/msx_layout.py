"""The MSX card's measurements, shared by msx_print.py (its printing), msx_screens.py and msx_video.py (its screen) and
msx.py with msx_computer.py and msx_monitor.py (its model). Plain Python: Blender's Python imports it too.

**The computer** is a Philips VG-8020/00 of 1984, measured from photographs whose cameras were solved together with its case
and its keys' 19.05 mm pitch, all only measured: one from above and one of its back on msx.org's wiki; the Home Computer
Museum's from in front; valoroso.it's from above, of its two ends, its joystick ports and its back. It comes out 396 mm wide
and 219 deep; the Museo degli Strumenti per il Calcolo's record says 405 x 220 x 65, the power switch included. The lid and
the cartridge under it are from a photograph on Wikimedia Commons ("Festival du jeu video 20080926 040.jpg", CC BY-SA 3.0,
only measured) of a French VG-8020, the same moulding in black, its camera solved from the same points.

**The monitor** is Philips's VS 0080, the 14 inch colour monitor sold with its MSX computers, from three photographs on
msx.org's wiki, scaled to the 350 mm width the wiki gives (320 high, 387 deep).

Millimetres. The computer: x from its middle, y back from its foot's front, z up from its underside (its rubber feet, about
3 mm, are left out). The monitor: x from its middle, y back from its front, z up from the table.
"""

import math
import os
import re
from collections import namedtuple

# ---- The computer's case ---------------------------------------------------------------------------------------------

WIDTH, DEPTH = 395.4, 219.0
HALF = WIDTH / 2
DECK, FALL = 41.6, 0.1035                       # the deck's top: its height at the front (y 0), and its rise for each mm back
SLOPE = math.atan(FALL)
SEAM = 29.9                                     # where the deck and the back stand on the base
SHELL = [(0.0, SEAM), (142.3, SEAM), (142.3, 56.3), (2.2, 41.8)]     # the deck's side outline, (y, z)
RIB = dict(half=HALF - 0.9, y=(141.0, 147.0), z=(SEAM, 55.2))                     # the dark strip between the deck and the back
BACK = [(147.1, SEAM), (DEPTH, SEAM), (DEPTH, 62.3), (147.1, 62.3)]
TOP = 62.3
CORNER = 5.0                                    # the case's corners, seen from above
BASE = [(0.0, 16.3, 7.2, 10.2), (17.0, 9.6, 3.6, 4.6), (18.4, 1.0, 1.0, 0.6), (28.6, 0.6, 0.6, 0.4), (SEAM, 1.0, 1.0, 0.8)]
#                                                 the base's rings, up from its foot: (z, in at the front, at the back, at the ends)
RECESS = dict(x=(-168.0, -90.0), top=23.4, face=16.0)      # the joystick ports' place in its front
PORTS = ((-154.7, -136.2), (-120.3, -101.3), (12.6, 21.6))                         # the two ports across, and their height
SWITCH = dict(y=(123.1, 144.4), z=(20.9, 35.0), out=2.6, rocker=(126.5, 141.3, 23.2, 32.9))

# The lid over the two cartridge slots: a cover the raised back's whole depth, bent down at its front and its back. It turns
# about a pin near its back; with a cartridge in, it lies against the cartridge's back.
LID = dict(x=(-145.0, -17.0), y=(147.1, DEPTH), front=54.7, back=47.3, t=2.4, pin=(200.0, 57.0))
OPEN, LEANING = -78.0, -60.0                    # how far it's lifted, and where it lies with a cartridge in, in degrees
BAY = dict(x=(-145.0, -17.0), y=(149.4, DEPTH + 1.0), floor=46.0, wall=54.4, behind=(191.6, 218.6, 34.0))   # behind: where
#                                                 the lid's back edge goes down as it lifts
SLOTS = dict(x=(-136.2, -25.4), y=((153.4, 171.4), (172.7, 190.6)), bottom=30.5)
CART = dict(size=(109.0, 17.0, 70.0), label=(13.5, 104.0, 3.0, 66.5))              # its label: across from its left, up from its foot
SEAT = (sum(SLOTS["x"]) / 2, sum(SLOTS["y"][0]) / 2, 31.4)

# ---- The keys --------------------------------------------------------------------------------------------------------
# On the deck's plane: x across, s up the slope from y 0, h off it. A key is `name, x (its left edge, in units of U from MAIN),
# row, width in units, tone, legend`; row 0 is the function keys', row 5 the space bar's.

U = 19.05
MAIN = -178.8
RISE = 1 / math.cos(SLOPE)
FEET = {0: 116.7 * RISE, **{row: 19.9 * RISE + (5 - row) * U for row in range(1, 6)}}                # each row's front
DEEP = {0: 18.2}                                # the function keys' depth; the others are U
WELL, HIGH, PRESS = 3.0, 6.8, 2.6               # the wells' depth; the keys' tops over the deck; how far one goes down
INSET = dict(foot=0.45, side=2.5, front=4.0, back=3.4)      # a key's top, in from its place

Key = namedtuple("Key", "name x row w tone legend")


def _row(row, x, tone, entries):
    keys = []
    for name, w, legend in entries:
        keys.append(Key(name, x, row, w, tone, legend))
        x += w
    return keys


def _ones(names, legends):
    return [(name, 1, legend) for name, legend in zip(names, legends)]


KEYS = (
    _row(0, 0.0, "dark", [("f1", 1.5, "F1-6"), ("f2", 1.5, "F2-7"), ("f3", 1.5, "F3-8"), ("f4", 1.5, "F4-9"), ("f5", 1.5, "F5-10"),
                          ("select", 1.5, "SELECT"), ("stop", 1.5, "STOP")])
    + _row(0, 15.64, "dark", [("home", 1, "CLR\nHOME"), ("ins", 1, "INS"), ("del", 1, "DEL")])
    + _row(1, 0.0, "dark", [("esc", 1, "ESC")])
    + _row(1, 1.0, "light", _ones([f"d{k}" for k in "1234567890"] + ["minus", "equals", "backslash"],
                                  ["!\n1", "@\n2", "#\n3", "$\n4", "%\n5", "^\n6", "&\n7", "*\n8", "(\n9", ")\n0", "_\n-", "+\n=", "|\n\\"]))
    + _row(1, 14.0, "dark", [("bs", 1, "BS\nback")])
    + _row(2, 0.0, "dark", [("tab", 1.5, "TAB")])
    + _row(2, 1.5, "light", _ones("qwertyuiop", "QWERTYUIOP") + _ones(["lbracket", "rbracket"], ["{\n[", "}\n]"]))
    + _row(3, 0.0, "dark", [("ctrl", 1.75, "CTRL")])
    + _row(3, 1.75, "light", _ones("asdfghjkl", "ASDFGHJKL") + _ones(["semicolon", "quote", "grave"], [":\n;", "\"\n'", "~\n`"]))
    + _row(4, 0.0, "dark", [("lshift", 2.25, "shift")])
    + _row(4, 2.25, "light", _ones("zxcvbnm", "ZXCVBNM") + _ones(["comma", "period", "slash"], ["<\n,", ">\n.", "?\n/"]))
    + _row(4, 12.25, "dark", [("rshift", 1.75, "shift"), ("dead", 1, "accents")])
    + _row(5, 2.25, "dark", [("caps", 1, "caps"), ("grph", 1, "GRPH")])
    + _row(5, 4.25, "light", [("space", 8, "")])
    + _row(5, 12.25, "dark", [("code", 1, "CODE")])
)
RETURN = (13.5, 13.75, 13.92, 15.0)             # over rows 2 and 3: its step's left edge, its foot's, its top's part's and its right, in units


def place(key):
    """A key's place on the deck: x0, x1, s0, s1."""
    x, s = MAIN + key.x * U, FEET[key.row]
    return x, x + key.w * U, s, s + DEEP.get(key.row, U)


def key_top(x0, x1, s0, s1):
    """A key's top, from its place."""
    return x0 + INSET["side"], x1 - INSET["side"], s0 + INSET["front"], s1 - INSET["back"]


# The cursor block: its well, and in it four keys round a square, each sloping up from the well's edge to its top and down again
# to the square. (x0, x1, s0, s1) each.
CURSOR = dict(well=(119.4, 176.4, 39.7, 98.0), foot=0.8, top=6.2, square=(139.4, 156.2, 57.9, 76.0), gap=1.3, high=7.4, plug=1.4)
ARROW = 7.2


def _inset_box(box, d):
    x0, x1, s0, s1 = box
    return x0 + d, x1 - d, s0 + d, s1 - d


def cursor_outline(name, outer, inner):
    """A cursor key's outline, anticlockwise: the wedge between the block's outline, in by outer, and the square's, out by inner."""
    x0, x1, s0, s1 = _inset_box(CURSOR["well"], outer)
    a0, a1, b0, b1 = _inset_box(CURSOR["square"], -inner)
    big, small = [(x0, s0), (x1, s0), (x1, s1), (x0, s1)], [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    k = {"down": 0, "right": 1, "up": 2, "left": 3}[name]
    return big[k], big[(k + 1) % 4], small[(k + 1) % 4], small[k]


def wells():
    """The wells the keys stand in, each an (x, s) outline."""
    m = 0.4
    x = lambda u: MAIN + u * U  # noqa: E731
    s5, s4, s0, end = FEET[5] - m, FEET[4] - m, FEET[0] - m, FEET[0] + DEEP[0] + m

    def block(x0, x1, a, b):
        return [(x0, a), (x1, a), (x1, b), (x0, b)]
    return [[(x(2.25) - m, s5), (x(13.25) + m, s5), (x(13.25) + m, s4), (x(15) + m, s4), (x(15) + m, s0), (x(10.5) + m, s0),
             (x(10.5) + m, end), (x(0) - m, end), (x(0) - m, s4), (x(2.25) - m, s4)],
            block(x(15.64) - m, x(18.64) + m, s0, end), block(*CURSOR["well"])]


def inset(outline, d):
    """A closed outline moved in by d, whichever way round it runs: each edge moved in along its normal, the corners
    where they meet."""
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(outline, list(outline[1:]) + [outline[0]])) < 0:
        d = -d                                           # clockwise: its left, where the normals point, is outside
    n = len(outline)
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = outline[i], outline[(i + 1) % n]
        length = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / length, (x1 - x0) / length
        lines.append(((x0 + nx * d, y0 + ny * d), (x1 - x0, y1 - y0)))
    points = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / (r[0] * s[1] - r[1] * s[0])
        points.append((p[0] + r[0] * t, p[1] + r[1] * t))
    return points


# ---- The printing on the case ----------------------------------------------------------------------------------------

PHILIPS = dict(ends=(-14.0, 20.8), y=(208.6, 215.6))
SHIELD = dict(x=(-157.0, -147.6), y=(202.6, 214.4))
MEMORY = dict(x=-13.8, lines=((167.9, "80K", "RAM"), (163.8, "32K", "ROM"), (159.9, "EXPANDABLE  SYSTEM", "")), height=3.0)
RULE = dict(x=(-13.8, 142.0), y=158.9)
BADGE = dict(x=(-13.9, -1.8), y=(152.5, 157.6))
LIGHTS = dict(power=(157.1, 159.4), caps=(173.8, 159.2), size=(5.0, 2.0), names=(155.3, 1.9))
MODEL = dict(ends=(-59.7, -22.3), y=(160.4, 166.6), rule=(-144.4, -18.4, 159.2), words=((154.7, "HOME", 11.6), (151.2, "COMPUTER", 21.8)))
VENTS = dict(x=(72.5, 159.4), z=(39.3, 59.3), count=13)

# ---- The monitor -----------------------------------------------------------------------------------------------------

AT = (0.0, 234.0)                               # its front's middle, in the computer's (x, y)
MONITOR = dict(
    half=175.0, z=(20.4, 317.0),                # its frame's front
    case=((60.0, 174.7, 316.7), (140.0, 168.0, 315.0), (250.0, 157.0, 254.0)),            # behind it: (y, half width, top); really 387 deep
    seam=dict(half=167.2, z=(46.6, 303.6), width=3.4, deep=0.06),            # the groove round the screen's surround: a dark line,
    #                                                         as the walls of a deeper one break into dots in the grid
    opening=dict(half=143.8, z=(65.0, 284.0), r=5.0),                        # the surround's opening, sloping in to the tube's
    tube=dict(size=(272.0, 209.0), z=173.0, r=8.0, swell=5.5, deep=24.0),
    glass=dict(size=(286.0, 223.0), z=173.0, bulge=12.0),
    chin=dict(z=(20.4, 44.5), out=3.0), door=(-57.0, 115.0), power=(115.0, 141.0),
    plate=dict(x=(-167.4, -124.4), z=(27.0, 37.6)), light=(131.4, 40.0),
    foot=dict(half=138.0, y=(16.0, 230.0)))

# ---- The printing ----------------------------------------------------------------------------------------------------

COLOURS = dict(deck="#3F4043", silver="#BCBFB5", base="#8C9184", light="#A8A495", light_side="#8E8B7D", dark="#3A3C3E", dark_side="#303233",
               well="#17181A", black="#121315", lid="#101114", white="#E4E4DE", ink="#25262A", red="#E23A34", arrow="#D9473A", frame="#525653",
               surround="#434943", groove="#343836", chin="#3A3E3C", dull="#747674", lit_red="#FF3A24", lit_green="#42F06A", off_red="#6A2226", off_green="#1F5238",
               metal="#B9BBBC", blue="#2A55A8", cart="#2B2C30", rocker="#202124")
ATLAS = 2048
REGIONS = dict(top=(4, 4, 1992, 1104), nose=(4, 1116, 1992, 212), right=(4, 1336, 860, 246), left=(872, 1336, 860, 246),
               back=(4, 1590, 1200, 190), chin=(1212, 1590, 832, 106), rear=(4, 1788, 280, 256), cart=(1212, 1704, 520, 334),
               rocker=(1740, 1704, 122, 80))
SWATCHES = {name: (1762 + 44 * (k % 6), 1358 + 44 * (k // 6)) for k, name in enumerate(COLOURS)}

HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A word's loops, [(x, down)], 10 high, from msx_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "msx_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS[name]


# The video's frames and the glass's still: the MSX's 256 x 192 pixel for pixel, in the border a Philips monitor shows round it: a
# PAL MSX's picture is about 73% as high as the tube (a photograph of MSX BASIC on a BM 7552, on msx.org's wiki).
VIDEO_PX = (276, 264)
PICTURE_AT = (10, 36)

# -- The focused clip, in frames at FPS --------------------------------------------------------------------------------

FPS = 30
LENGTH = 510                     # 17 s
OFF = 14                         # the switch: off, for the cartridge to go in
LID_UP = (26, 42)
CART_IN = (34, 44, 50, 66)       # it appears over the slot; hangs there; goes down; is in
LID_ON = (70, 82)                # the lid comes down against its back
ON = 92
TITLE = 146                      # the game's title, after the MSX's own screen
START = 196                      # the space bar starts it
PLAY = 204
GAME_OFF = 376
LID_BACK = (386, 396)            # the lid lifted off the cartridge
CART_OUT = (392, 406, 414)       # it comes up; is out; is gone
LID_DOWN = (414, 432)
AGAIN = 436                      # on again, with nothing in: the MSX's own screen, then BASIC
READY = 462
FIRE = (222, 246, 268, 290, 312, 334, 356)          # the space bar, in the game
STEER = dict(up=((210, 226), (276, 296)), down=((236, 264), (318, 340)), right=((228, 240), (300, 316)), left=((344, 362),))
CAPS = (474, 492)                # CAPS on, and off again: its light
