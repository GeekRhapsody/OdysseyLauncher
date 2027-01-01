"""The Arcade card, Midway's Pac-Man upright of 1980 with a made-up game in it: the measurements and the clip's timing, shared by arcade_midway_print.py
(the printing and the still screen), arcade_midway_screens.py and _video.py (the screen) and arcade_midway.py (the model). Plain Python: Blender's Python
imports it too.

The card stands for every arcade game, so it's the cabinet people picture first: bright yellow, curved sides in a red-orange T-moulding with full-colour art
all over them, a white lit sign, one red-topped stick and the screen lying back under its glass. Four photographs of four machines were solved together (the
medians of their errors 1 to 2 pixels), and the side's outline read off two of them, which agree to 10 mm. Its size is the Smithsonian's, whose machine Bally
gave it: 635 x 851 x 1715 mm.

Millimetres: x from the cabinet's middle (to the player's right), y back from the sides' foremost point, z up from the floor. The sign and the screen's glass
are in their slopes' own frames: x across, s up the slope from its foot; the control panel in its own: v back from y = 0, along its top.

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed

ATLAS = 2048

# ---- The cabinet -------------------------------------------------------------------------------------------------------

INNER, OUTER = 298.5, 317.5                    # the sides are 3/4 inch board
# A side's outline (y, z, radius), from the top of its front edge down to the floor: the corners up to MOULDED carry the T-moulding
SIDE = [(222.0, 1703.0, 17.0), (211.0, 1651.0, 0.0), (207.0, 1601.0, 0.0), (202.0, 1535.0, 0.0), (193.0, 1467.0, 0.0), (180.0, 1400.0, 0.0), (164.0, 1343.0, 0.0), (146.0, 1278.0, 0.0),
        (118.0, 1192.0, 0.0), (82.0, 1106.0, 0.0), (43.0, 1020.0, 0.0), (15.0, 965.0, 0.0), (4.0, 940.0, 0.0), (0.0, 917.0, 0.0), (2.0, 893.0, 0.0), (9.0, 866.0, 0.0), (17.0, 838.0, 0.0),
        (28.0, 785.0, 0.0), (38.0, 707.0, 0.0), (43.0, 634.0, 0.0), (45.0, 480.0, 0.0), (47.0, 0.0, 6.0), (850.0, 0.0, 12.0), (850.0, 1658.0, 8.0), (800.0, 1674.0, 0.0), (716.0, 1692.0, 0.0),
        (611.0, 1708.0, 0.0), (512.0, 1715.0, 0.0), (419.0, 1715.0, 0.0), (331.0, 1711.0, 0.0), (270.0, 1707.0, 0.0)]
MOULDED = 22
SIGN = ((236.0, 1470.0), (245.0, 1682.0))      # the sign: its foot and its top (y, z)
SURROUND = ((166.0, 935.0), (634.0, 1136.0))   # the glass over the screen, lying back from behind the control panel
SCREEN = dict(tube=(292.0, 389.0), bulge=10.0, s=249.0, depth=-1.5)        # a 19-inch tube on its side; it stands just proud of its printed surround
BACK = 842.0
LID = 24.0                                     # how far the black lid lies below the sides' curved tops
BOX = dict(front=56.0, high=820.0, foot=0.0)

# ---- The control panel -----------------------------------------------------------------------------------------------------

SLOPE = math.radians(18.66)
PANEL_Z = 909.6                                # its top's height at y = 0
PANEL = dict(front=20.0, back=160.0, foot=818.0)
TOP = 0.0                                      # the controls are made on a level top, then leant with the panel
STICKS = dict(p1=(0.0, 93.0), shaft=5.0, ball=18.0, high=40.0, pivot=24.0, washer=19.0)
BUTTONS = dict(start=[(221.0, 52.0), (221.0, 127.0)], rim=16.5, cap=11.5, high=7.0)       # 1P START is the nearer one

# ---- The front and its coin door ------------------------------------------------------------------------------------------

DOOR = dict(x=(-183.0, 183.0), z=(461.0, 755.0), r=17.0, out=6.0)
SLOTS = [(-40.0, 699.0), (71.0, 699.0)]        # the coin slots' middles: (x, z)
LOCKS = [(-41.0, 588.0), (73.0, 588.0), (123.0, 603.0)]
COIN = dict(money=40.0)                        # a quarter is 24.3 mm across, and is drawn larger, to be seen
ART_MIDDLE = 468.0                             # the middle of the side's art: each side has it the same way round, as its words must read

# ---- The print -----------------------------------------------------------------------------------------------------------

COLOURS = dict(body=(252, 224, 14), mould=(234, 66, 24), dark=(20, 20, 22), inside=(13, 13, 15), steel=(160, 162, 166), red=(214, 30, 30), rubber=(30, 30, 33), white=(226, 226, 220),
               whiterim=(200, 200, 194), money=(186, 186, 182))
REGIONS = dict(side=(4, 4, 704, 1420), sign=(716, 4, 1100, 392), front=(716, 404, 700, 956), surround=(1424, 404, 604, 516), panel=(716, 1368, 1100, 296))
VIEWS = dict(side=(0.0, 851.0, 0.0, 1716.0), sign=(-298.5, 298.5, 0.0, 212.2), front=(-298.5, 298.5, 0.0, 820.0), surround=(-298.5, 298.5, 0.0, 509.4), panel=(-298.5, 298.5, 14.0, 170.0))
SWATCH_AT = (1424, 940)                        # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows -----------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (224, 288)                             # what boards like this one drew, on a 4:3 tube stood on its side
SCREEN_PX = (448, 576)
COIN_SHOWN, COIN_IN = (16, 26), (34, 46)       # the coin comes up in front of its slot, then goes in
CREDIT = 47
START = 72                                     # START goes down
PLAY = (78, 334)                               # the maze, from the flash after START
TITLE = (334, 352)                             # back to the title
# The bee's way through the honeycomb, a move a letter: it takes STEP frames from cell to cell, from GO on
GO, STEP = 96, 10
# The moves, a cell's width and a row at a time: A is down and left, B down and right, C up and left, D up and right
COMPASS = dict(E=(1.0, 0.0), W=(-1.0, 0.0), A=(-0.5, 1.0), B=(0.5, 1.0), C=(-0.5, -1.0), D=(0.5, -1.0))
ROUTE = "EEEDCDWWWDWWCAWCEDWDCDEB"


def heading(k):
    """The stick's place for the bee's move k: (across, towards the player); upright when there's none."""
    if not 0 <= k < len(ROUTE):
        return 0.0, 0.0
    x, y = COMPASS[ROUTE[k]]
    size = math.hypot(x, y)
    return x / size, y / size


def stick(f):
    """Where the stick is at frame f: (across, towards the player), each -1 to 1. It leads the bee by three frames, as a player's hand does."""
    at = [(GO + k * STEP - 6, GO + k * STEP - 2) for k in range(len(ROUTE) + 1)]
    points = [[(0, 0.0)], [(0, 0.0)]]
    for k, (a, b) in enumerate(at):
        for axis, (before, after) in enumerate(zip(heading(k - 1), heading(k))):
            points[axis] += [(a, before), (b, after)]
    return keyed(points[0], f), keyed(points[1], f)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
