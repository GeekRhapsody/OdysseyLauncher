"""Console Arcade Systems' card, Nintendo's PlayChoice-10 upright: the measurements and the clip's timing, shared by consolearcade_print.py (the printing and
the still screens), consolearcade_screens.py and consolearcade_video.py (the screens' video) and consolearcade.py (the model). Plain Python: Blender's Python
imports it too.

The system is every arcade board made from a home console, the first of them Nintendo's own, made from the NES. Of those, the PlayChoice-10 of 1986 is the cabinet
that shows what it is: ten of the console's games in one machine, a menu on the upper monitor and the game on the lower. This is its narrow upright as Nintendo's
flyer of 1987 has it: black, its edges white, its panel red. The flyer and three owners' photographs were solved together (the medians of their errors 2.2 to 3.1
pixels). No source gives its size: it's scaled by its tubes, taken for the 20-inch ones of Nintendo's cabinets, 387 mm across, which makes it 618 x 880 x 1848 mm.

Millimetres, in arcade_midway_layout.py's frame: x from the middle (to the player's right), y back from the sides' foremost point, z up from the floor; the
control panel in its own: v back from y = 0, along its top.
"""

import math

from arcade_kit import keyed

ATLAS = 2048

# ---- The cabinet -------------------------------------------------------------------------------------------------------

INNER, OUTER = 290.0, 309.0
# A side's outline (y, z, radius), from the top of its front edge down to its foot: the corners up to MOULDED carry the T-moulding
SIDE = [(240.0, 1848.0, 14.0), (222.0, 1733.0, 0.0), (212.0, 1633.0, 0.0), (203.0, 1483.0, 0.0), (196.0, 1333.0, 0.0), (187.0, 1213.0, 0.0), (180.0, 1113.0, 0.0), (172.0, 1073.0, 0.0),
        (155.0, 1039.0, 0.0), (125.0, 1013.0, 0.0), (90.0, 999.0, 0.0), (40.0, 978.0, 0.0), (12.0, 963.0, 0.0), (0.0, 938.0, 0.0), (0.0, 778.0, 12.0), (18.0, 755.0, 0.0), (55.0, 723.0, 0.0),
        (66.0, 693.0, 0.0), (68.0, 473.0, 0.0), (68.0, 95.0, 14.0), (860.0, 95.0, 0.0), (880.0, 125.0, 8.0), (880.0, 1848.0, 6.0)]
MOULDED = 20
SIGN = ((256.0, 1736.0), (262.0, 1832.0))      # the sign: its foot and its top (y, z)
SHELF = dict(y=(214.0, 470.0), z=(1396.0, 1414.0))         # the shelf between the two screens
# The two tubes: each one's middle (y, z) and how far it leans back; and the black boards they're set in, foot and top
SCREEN = dict(tube=(378.0, 284.0), bulge=10.0)
TUBES = dict(upper=(424.0, 1550.0, 6.8), lower=(377.0, 1186.0, 25.8))
BOARDS = dict(upper=((412.0, 1412.0), (452.0, 1738.0)), lower=((312.0, 1046.0), (482.0, 1398.0)))
BACK = 872.0
BOX = dict(front=72.0, high=770.0, foot=95.0)
APRON = dict(front=4.0, z=(762.0, 934.0))
PLINTH = dict(x=296.0, y=(84.0, 740.0), z=99.0)
GRILLES, GRILLE_R = [(-192.0, 845.0), (192.0, 845.0)], 54.0

# ---- The control panel -----------------------------------------------------------------------------------------------------

SLOPE = math.radians(18.8)
PANEL_Z = 934.0                                # its top's height at y = 0
PANEL = dict(front=6.0, back=166.0, foot=918.0)
TOP = 0.0                                      # the controls are made on a level top, then leant with the panel
STICKS = dict(p1=(-220.0, 95.0), p2=(82.0, 95.0), shaft=5.0, ball=16.5, high=40.0, pivot=24.0, washer=17.0)
BUTTONS = dict(b=[(-110.0, 114.0), (189.0, 114.0)], a=[(-60.0, 114.0), (239.0, 114.0)], rim=16.5, cap=12.0, high=8.0)
# The ridge behind the panel: its outline (y, z), the face with the instructions (foot, top), and the slope with the five small buttons (front, back)
RIDGE = [(150.0, 970.0), (164.0, 990.0), (177.0, 1039.0), (208.0, 1063.0), (330.0, 1048.0), (330.0, 970.0)]
NOTES, KEYS = ((164.0, 990.0), (177.0, 1039.0)), ((177.0, 1039.0), (208.0, 1063.0))
KEY_AT = dict(channel=-245.0, enter=-195.0, game=-25.0, start=28.0, reset=242.0)
KEY_R = 9.0

# ---- The front and its doors ----------------------------------------------------------------------------------------------

DOORS = [((-102.0, 84.0), (474.0, 723.0)), ((-96.0, 88.0), (162.0, 415.0))]               # the coin door, and the cash door under it: x, z
DOOR = dict(r=14.0, out=5.0)
PLATES = [(-39.0, 663.0), (13.0, 663.0), (-39.0, 510.0), (13.0, 510.0)]                    # the coin plates over their returns: each 48 x 46
LOCKS = [(57.0, 590.0), (60.0, 285.0)]
COIN = dict(money=40.0, slot=(-50.0, 663.0))   # a quarter is 24.3 mm across, and is drawn larger, to be seen
ART_MIDDLE = 556.0                             # the middle of the side's sticker: each side has it the same way round, as its words must read
STICKER = (295.0, 818.0, 1056.0, 1783.0)       # the sticker: y from and to, z from and to

# ---- The print -----------------------------------------------------------------------------------------------------------

COLOURS = dict(body=(30, 30, 34), mould=(224, 224, 216), dark=(24, 24, 28), inside=(13, 13, 16), steel=(166, 168, 172), black=(26, 26, 30), blackrim=(18, 18, 21), rubber=(30, 30, 33), red=(206, 34, 40),
               redrim=(160, 24, 30), money=(186, 186, 182))
REGIONS = dict(side=(4, 4, 680, 1354), sign=(692, 4, 1340, 222), panel=(692, 234, 1340, 390), notes=(692, 632, 1340, 118), keys=(692, 758, 1340, 92), front=(692, 858, 600, 698), apron=(1300, 858, 740, 222))
VIEWS = dict(side=(0.0, 881.0, 95.0, 1849.0), sign=(-290.0, 290.0, 0.0, 96.2), panel=(-290.0, 290.0, 3.0, 172.0), notes=(-290.0, 290.0, 0.0, 50.7), keys=(-290.0, 290.0, 0.0, 39.2), front=(-290.0, 290.0, 95.0, 770.0),
             apron=(-290.0, 290.0, 760.0, 934.0))
SWATCH_AT = (1302, 1092)                       # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows -----------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (256, 240)                             # what the console draws
SCREEN_PX = (384, 288)                         # and how large each screen is in the video, which has the two side by side, the upper one first
COIN_SHOWN, COIN_IN = (12, 22), (26, 40)       # the coin comes up in front of its slot, then goes in
CREDIT = 41                                    # the time it buys comes up
CHANNELS = (54, 66, 78)                        # CHANNEL SELECT moves the menu down a game
ENTER = 92                                     # ENTER chooses it
START = 108                                    # START begins it
PLAY = (114, 326)
RESET = 328                                    # and RESET goes back to the menu
MENU = (330, 346)                              # the game's picture dips to black, and its title is back
TIME = 300                                     # seconds the coin buys
GROUND = 208                                   # the toy floor's height on the screen, in the console's pixels down
# Sam's bounces: the frame each starts and ends, how high it goes over its start, how high over the floor it ends; and the ones the A button makes higher
BOUNCES = [(114, 126, 14, 0), (126, 140, 22, 0), (140, 166, 84, 56), (166, 182, 20, 56), (182, 204, 34, 50), (204, 228, 50, 80), (228, 243, 16, 80), (243, 263, 24, 50), (263, 292, 84, 0), (292, 309, 26, 0),
           (309, 327, 26, 0)]
HIGH = (140, 204, 263)                         # A, as the bounce starts
STOMPS = (204, 263)                            # where a bounce ends on a soldier's head; B goes down just before
SPEED = [(114, 0.0), (122, 2.7), (222, 2.7), (229, 0.9), (240, 2.8), (290, 2.8), (296, -1.5), (304, -1.5), (311, 2.4), (360, 2.4)]           # pixels a frame, to the right


def _walked():
    at = [56.0]
    for f in range(PLAY[0], LENGTH):
        at.append(at[-1] + keyed(SPEED, f))
    return at


_AT = _walked()


def along(f):
    """Where Sam is in the level at frame f, in pixels from its start."""
    return _AT[min(max(0, int(f) - PLAY[0]), len(_AT) - 1)]


def height(f):
    """How high Sam's spring is over the floor at frame f, and how far through its bounce it is (0 to 1)."""
    start = 0.0
    for f0, f1, high, end in BOUNCES:
        if f < f1 or f1 == BOUNCES[-1][1]:
            t = min(1.0, max(0.0, (f - f0) / (f1 - f0)))
            peak = 4 * high * t * (1 - t)
            return start + (end - start) * t + peak, t
        start = end
    return 0.0, 0.0


def stick(f):
    """How far the stick is pushed to the right at frame f (-1 to 1)."""
    points = [(0, 0.0), (PLAY[0], 0.0), (PLAY[0] + 4, 1.0), (222, 1.0), (226, 0.0), (236, 0.0), (239, 1.0), (289, 1.0), (294, -1.0), (303, -1.0), (308, 1.0), (PLAY[1] - 4, 1.0), (PLAY[1], 0.0)]
    return keyed(points, f)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - MENU[1] + (LENGTH if f < MENU[1] else 0)


def chosen(f):
    """Which game the menu has lit at frame f, from the first."""
    return sum(f >= at for at in CHANNELS) if f < RESET else 0


def seconds(f):
    """The time left at frame f."""
    return 0 if f < CREDIT else max(0, TIME - max(0, f - ENTER) // 3)
