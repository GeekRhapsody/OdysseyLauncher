"""The CPS-2 card, Capcom USA's Q-Sound "Big Blue" running the board: the measurements and the clip's timing, shared by cps2_print.py (the printing and
the still screen), cps2_video.py (the screen's video) and cps2.py (the model). Plain Python: Blender's Python imports it too.

The CP System II is Capcom's arcade board of 1993, and its first game was Super Street Fighter II: The New Challengers. The card is the cabinet on that
game's American flyer: dark blue in a black T-moulding, square to the floor, two Q-Sound speakers over the screen, the control panel wider than the
body, and its tall sign in a box of its own, held over the top on a post. Capcom made the same body with other signs and panels; five photographs of it
were solved together with the flyer's (medians 2.0 to 3.3 pixels), the panel's own shape from the flyer and the two with the same panel. Its scale is
the sign's, 27 inches wide.

Millimetres, in big_blue_shape.py's frame. The sign, the speakers and the screen's surround are in their slopes' own frames: x across, s up the slope
from its foot; the control panel in its own: v back from its front edge, along its top.

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed
from big_blue_shape import INNER

ATLAS = 2048

# ---- The cabinet -------------------------------------------------------------------------------------------------------

# A side's outline (y, z, radius), from the top of its front edge down to the floor: the corners up to MOULDED carry the T-moulding
SIDE = [(631.0, 1736.0, 14.0), (635.0, 1479.0, 60.0), (364.0, 1002.0, 10.0), (350.0, 984.0, 0.0), (162.0, 956.0, 4.0), (162.0, 38.0, 6.0), (1021.0, 38.0, 20.0), (1021.0, 1752.0, 14.0)]
MOULDED = 6
SPEAKERS = ((641.0, 1476.0), (638.0, 1732.0))
SURROUND = ((396.0, 1010.0), (643.0, 1470.0))  # the screen's surround, in its slope, from the control panel up
OPENING = dict(x=246.0, s=(38.0, 438.0), deep=40.0)
SCREEN = dict(tube=(496.0, 394.0), bulge=13.0, s=238.0, depth=38.0)
BACK = 1006.0
PLINTH = dict(x=340.0, y=(196.0, 1000.0), z=42.0)

# The sign's box, held over the top on a post
LIGHTBOX = [(673.0, 2192.0, 14.0), (673.0, 1766.0, 14.0), (955.0, 1766.0, 10.0), (955.0, 2192.0, 10.0)]
SIGN = ((685.0, 1800.0), (680.0, 2163.0))      # the sign: its foot and its top (y, z)
POST = dict(y=800.0, z=(1728.0, 1770.0), r=72.0, flange=100.0)

# ---- The control panel -----------------------------------------------------------------------------------------------------

SLOPE = math.atan(0.14)                        # 8 degrees
PANEL_Z = 955.0                                # its top's height at y = 0
PLAN = [(318.0, 0.0), (415.0, 97.0), (415.0, 328.0), (INNER, 328.0), (INNER, 396.0)]         # its outline's right half: (x, y)
APRON = dict(plan=[(301.0, 15.0), (388.0, 99.0), (388.0, 322.0)], foot=801.0, posts=301.0)
TOP = 0.0                                      # the controls are made on a level top, then leant with the panel
STICKS = dict(p1=(-298.0, 170.0), p2=(100.0, 170.0), ring=43.0, washer=23.0, shaft=5.5, bat=16.0, high=72.0, pivot=30.0)
BUTTONS = dict(p1=[(-198.0, 193.0), (-155.5, 193.0), (-113.0, 193.0), (-198.0, 155.0), (-155.5, 155.0), (-113.0, 155.0)],
               p2=[(205.0, 193.0), (247.5, 193.0), (290.0, 193.0), (205.0, 155.0), (247.5, 155.0), (290.0, 155.0)],
               start=[(-227.0, 259.0), (172.0, 259.0)], rim=16.5, cap=12.0, high=8.0)
COLOURED = dict(p1=("red", "blue", "green") * 2, p2=("red", "blue", "green") * 2)

# ---- The front and its coin door ------------------------------------------------------------------------------------------

BOX = dict(front=167.0, high=803.0, foot=40.0)
DOOR = dict(x=(-100.0, 100.0), z=(150.0, 677.0), r=26.0, out=7.0)
SLOTS = [(-48.0, 604.0), (-4.0, 604.0)]        # the coin slots' middles: (x, z)
LOCKS = [(56.0, 535.0), (56.0, 273.0)]
COIN = dict(money=38.0)                        # a quarter is 24.3 mm across, and is drawn half as large again, to be seen
DECAL = [(443.0, 1130.0), (1016.0, 1130.0), (1016.0, 1360.0), (574.0, 1360.0)]                # the red band across each side: (y, z)

# ---- The print -----------------------------------------------------------------------------------------------------------

COLOURS = dict(body=(34, 76, 168), mould=(24, 24, 28), dark=(17, 17, 20), apron=(25, 26, 31), inside=(13, 13, 15), steel=(150, 152, 156),
               red=(206, 30, 34), redrim=(168, 22, 26), blue=(36, 88, 206), bluerim=(26, 66, 166), green=(24, 158, 74), greenrim=(16, 122, 56), ivory=(232, 230, 220), ivoryrim=(206, 204, 194),
               black=(20, 20, 22), money=(182, 182, 178))
REGIONS = dict(sign=(4, 4, 1100, 580), panel=(4, 592, 1100, 532), speakers=(4, 1132, 1100, 408), decal=(4, 1548, 1000, 400), front=(1112, 4, 640, 744), surround=(1112, 756, 480, 364), side=(1760, 4, 280, 560))
VIEWS = dict(sign=(-344.0, 344.0, 0.0, 363.0), panel=(-418.0, 418.0, 0.0, 404.0), speakers=(-344.0, 344.0, 0.0, 256.0), decal=(438.0, 1021.0, 1128.0, 1362.0), front=(-344.0, 344.0, 20.0, 820.0),
             surround=(-346.0, 346.0, 0.0, 524.0), side=(155.0, 1026.0, 30.0, 1760.0))
SWATCH_AT = (1112, 1140)                       # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows -----------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (384, 224)                             # what the board drew, on a 4:3 tube
SCREEN_PX = (640, 480)
COIN_SHOWN, COIN_IN = (16, 26), (34, 46)       # the coin comes up in front of its slot, then goes in
CREDIT = 47
START = 72                                     # START goes down
PLAY = (78, 334)                               # the stage, from the flash after START
TITLE = (334, 352)                             # back to the title
# The brawl, on the 1P stick and its top three buttons, attack, jump and special: the player's brawler answers each
ATTACKS = [120, 128, 136, 152, 180, 244, 251, 258]
JUMPS = [172]
SPECIALS = [266]
LEANS = [(84, 0.0), (87, 1.0), (114, 1.0), (118, 0.0), (140, 0.0), (143, 1.0), (148, 1.0), (151, 0.0), (160, 0.0), (163, 1.0), (188, 1.0), (192, 0.0), (216, 0.0), (219, -1.0), (229, -1.0), (232, 0.0),
         (234, 0.0), (236, 1.0), (241, 1.0), (244, 0.0), (302, 0.0), (305, 1.0), (330, 1.0), (334, 0.0)]


def stick(f):
    """Where the 1P stick is at frame f: (across, towards the player), each -1 to 1. The game's brawler follows it."""
    return keyed(LEANS, f), 0.0


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
