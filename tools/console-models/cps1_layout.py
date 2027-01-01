"""The CPS-1 card, Capcom USA's first "Big Blue" running the board: the measurements and the clip's timing, shared by cps1_print.py (the printing and
the still screen), cps1_video.py (the screen's video) and cps1.py (the model). Plain Python: Blender's Python imports it too.

The CP System is Capcom's arcade board of 1988. The card is the cabinet Capcom's American arm sold Street Fighter II: Champion Edition in, in 1992:
light blue sides in an off-white T-moulding, one body with its sign leaning out over the screen, and a box for the coin door standing out in front. Four
photographs solved together gave its shape (an owner's of Champion Edition's own, two of a repainted one and one of another's foot; medians 0.2 to 3.5
pixels). Its scale is the sign's, 27 inches wide; the buttons then stand 40.6 mm apart, as they should.

Millimetres, in big_blue_shape.py's frame. The sign, the speakers and the screen's surround are in their slopes' own frames: x across, s up the slope
from its foot; the control panel in its own: v back from its front edge, along its top.

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed
from big_blue_shape import INNER, OUTER

ATLAS = 2048

# ---- The cabinet -------------------------------------------------------------------------------------------------------

# A side's outline (y, z, radius), from the top of its front edge down to the floor: the corners up to MOULDED carry the T-moulding
SIDE = [(541.0, 1970.0, 24.0), (651.0, 1580.0, 90.0), (651.0, 1446.0, 90.0), (357.0, 942.0, 50.0), (111.0, 883.0, 8.0), (136.0, 722.0, 26.0),
        (334.0, 609.0, 44.0), (334.0, 0.0, 6.0), (1054.0, 0.0, 44.0), (1054.0, 1699.0, 14.0)]
MOULDED = 8
SIGN = ((663.0, 1600.0), (553.0, 1936.0))      # the sign: its foot and its top (y, z)
CAP = 1958.0                                   # the black strip over it, up to here
SPEAKERS = ((657.0, 1436.0), (663.0, 1600.0))
SURROUND = ((401.0, 972.0), (646.0, 1436.0))   # the screen's surround, in its slope, from the control panel up
OPENING = dict(x=248.0, s=(58.0, 452.0), deep=40.0)
SCREEN = dict(tube=(500.0, 388.0), bulge=13.0, s=255.0, depth=38.0)
BACK = 1040.0

# ---- The control panel: a board on the sides' slope ------------------------------------------------------------------------

SLOPE = math.atan(0.24)                        # 13.5 degrees
PANEL_Z = 875.9                                # its top's height at y = 0
PLAN = [(217.0, 0.0), (OUTER, 111.0), (OUTER, 352.0), (INNER, 352.0), (INNER, 401.0)]        # its outline's right half: (x, y)
APRON = dict(plan=[(208.0, 22.0), (INNER, 112.0), (INNER, 330.0)], foot=750.0)
TOP = 0.0                                      # the controls are made on a level top, then leant with the panel
STICKS = dict(p1=(-252.0, 172.0), p2=(148.0, 172.0), ring=45.0, washer=23.0, shaft=5.5, bat=16.0, high=72.0, pivot=30.0)
BUTTONS = dict(p1=[(-187.0, 193.0), (-147.5, 193.0), (-108.0, 193.0), (-187.0, 156.0), (-147.5, 156.0), (-108.0, 156.0)],
               p2=[(213.0, 193.0), (252.5, 193.0), (292.0, 193.0), (213.0, 156.0), (252.5, 156.0), (292.0, 156.0)],
               start=[(-44.0, 277.0), (76.0, 277.0)], rim=16.5, cap=12.0, high=8.0)
COLOURED = dict(p1=("red", "blue", "ivory") * 2, p2=("ivory", "blue", "red") * 2)           # mirrored, as on Champion Edition's own panel
LABELS = [(-208.0, -87.0, 134.0, 215.0), (192.0, 313.0, 134.0, 215.0)]                       # the black plates round the buttons: x0, x1, v0, v1
CARD = (-67.0, 86.0, 47.0, 233.0)              # the yellow card: x0, x1, v0, v1

# ---- The box for the coin door, standing out of the front ------------------------------------------------------------------

BOX = dict(half=217.0, edge=208.0, front=214.0, back=354.0, high=748.0)         # its sides' front edges, its front, and the wall it stands out of
DOOR = dict(x=(-100.0, 100.0), z=(197.0, 655.0), r=26.0, out=7.0)
SLOTS = [(-48.0, 604.0), (-8.0, 604.0)]        # the coin slots' middles: (x, z)
LOCKS = [(56.0, 541.0), (56.0, 306.0)]
COIN = dict(money=38.0)                        # a quarter is 24.3 mm across, and is drawn half as large again, to be seen

# ---- The print -----------------------------------------------------------------------------------------------------------

COLOURS = dict(body=(38, 106, 178), mould=(192, 191, 183), dark=(17, 17, 20), apron=(22, 24, 34), inside=(13, 13, 15), steel=(150, 152, 156),
               red=(206, 30, 34), redrim=(168, 22, 26), blue=(36, 88, 206), bluerim=(26, 66, 166), ivory=(232, 230, 220), ivoryrim=(206, 204, 194), black=(20, 20, 22),
               money=(182, 182, 178))
REGIONS = dict(sign=(4, 4, 1100, 568), panel=(4, 580, 1100, 620), surround=(4, 1208, 1100, 832), speakers=(1112, 4, 920, 228), front=(1112, 240, 560, 1000), side=(1700, 240, 330, 680))
VIEWS = dict(sign=(-344.0, 344.0, 0.0, 355.0), panel=(-366.0, 366.0, 0.0, 412.0), surround=(-346.0, 346.0, 0.0, 525.0), speakers=(-344.0, 344.0, 0.0, 170.0),
             front=(-217.0, 217.0, 0.0, 775.0), side=(100.0, 1060.0, -5.0, 1975.0))
SWATCH_AT = (1112, 1260)                       # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows -----------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (384, 224)                             # what the board drew, on a 4:3 tube
SCREEN_PX = (640, 480)
COIN_SHOWN, COIN_IN = (16, 26), (34, 46)       # the coin comes up in front of its slot, then goes in
CREDIT = 47
START = 72                                     # START goes down
PLAY = (78, 334)                               # the round, from the flash after START
TITLE = (334, 352)                             # back to the title
READY, GO = (84, 106), (106, 120)              # the round's words
# The fight, on the 1P stick and three buttons: the player's fighter answers each
JABS = [134, 143]
KICKS = [156, 232]
BLASTS = [196, 250]                            # a sweep of the stick, then the fierce punch: a ball of lightning, and the leaping uppercut
LEANS = [(112, 0.0), (116, 1.0), (127, 1.0), (131, 0.0), (164, 0.0), (167, -1.0), (182, -1.0), (186, 0.0), (191, 0.0), (195, 1.0), (199, 1.0), (203, 0.0), (214, 0.0),
         (217, 1.0), (228, 1.0), (232, 0.0), (240, 0.0), (243, 1.0), (245, 0.3), (248, 1.0), (252, 1.0), (256, 0.0)]
PULLS = [(187, 0.0), (190, 1.0), (193, 1.0), (197, 0.0), (243, 0.0), (246, 1.0), (248, 1.0), (252, 0.0)]
OVER = 252                                     # the blow that ends it


def stick(f):
    """Where the 1P stick is at frame f: (across, towards the player), each -1 to 1. The game's fighter follows it."""
    return keyed(LEANS, f), keyed(PULLS, f)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
