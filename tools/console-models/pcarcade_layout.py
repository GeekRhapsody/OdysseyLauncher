"""PC Arcade Systems' card, Sega's Lindbergh Universal cabinet: the measurements and the clip's timing, shared by pcarcade_print.py (the printing and the still
screen), pcarcade_screens.py and pcarcade_video.py (the screen's video) and pcarcade.py (the model). Plain Python: Blender's Python imports it too.

The system is every arcade board made from a PC. Sega's Lindbergh of 2006 is among the best known, and this is the cabinet Sega sold it in: a widescreen
monitor in an aluminium frame, held up behind a low black box, under a big lit board, unlike any cabinet on the other cards. It's the Japanese one a player sits
at, for one player, as an owner has it. Width, depth and height (820 x 827 x 1769 mm) are those on Sega's flyer; its picture and four of that owner's
photographs, solved together, gave the rest (medians of 1.7 to 2.2 pixels), and the panel, the coin unit and the board are his photographs laid flat.

Millimetres: x from the cabinet's middle (to the right), y back from the control panel's front, z up from the floor. The monitor, the coin unit's front and the
board on top are drawn in their slopes' own frames (x across, s up the slope from its foot), and the control panel in its own (x across, v back along it, out
of it).

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed

ATLAS = 2048
SIDE = 410.0                                   # half the cabinet's width

# ---- The monitor in its frame: (x, s) -----------------------------------------------------------------------------------------

MONITOR = ((475.8, 747.8), (546.9, 1391.1))    # its front's foot and its top, (y, z)
FRAME = dict(s=(74.0, 644.0), inside=367.0, deep=52.0)                         # the aluminium uprights, from the speakers up
HOOD = dict(s=(640.0, 651.0), out=3.0)         # the black strip that caps them
GLASS = dict(s=(74.0, 641.0), out=-6.0)        # the black front between them
SCREEN = dict(tube=(697.7, 392.3), bulge=0.0, s=323.0, depth=9.0)              # a 32-inch panel's picture, flat
OPENING = dict(x=350.5, s=(125.5, 520.5), deep=2.0)
LAMP = dict(x=350.0, s=(575.0, 633.0), out=-4.5)                               # the amber lamp behind its ribbed window
BAR = dict(s=(-12.0, 76.0), out=5.0, deep=40.0)                                # the speakers' plate, across the foot
SPEAKERS = dict(x=(253.0, 324.0), s=35.0, r=28.0, vent=(382.0, 15.0))
BACKING = dict(s=(-10.0, 640.0), out=-50.0, deep=22.0)                         # the black backing of its frame
COVER = [(540.0, 752.0), (716.0, 738.0), (720.0, 1366.0), (600.0, 1380.0)]     # and the narrower cover behind that, (y, z), and half its width
COVER_HALF = 250.0
BADGES = dict(player=(-353.0, -303.0, 82.0, 119.0), notice=(243.0, 348.0, 80.0, 119.0), maker=(0.0, 102.0))

# ---- The board on top, leaning towards the player ------------------------------------------------------------------------------

BOARD = ((690.0, 1400.0), (595.5, 1769.0))     # its foot and its top, (y, z)
BOARD_HALF, BOARD_HIGH = 400.0, math.dist((690.0, 1400.0), (595.5, 1769.0))
ART = (-383.0, 383.0, 16.0, BOARD_HIGH - 20.0)
CORNER = 14.0
BOLTS = [(-388.0, 12.0), (0.0, 12.0), (388.0, 12.0), (-388.0, BOARD_HIGH - 12.0), (0.0, BOARD_HIGH - 12.0), (388.0, BOARD_HIGH - 12.0)]
STAYS = [(672.0, 1340.0), (712.0, 1340.0), (712.0, 1400.0), (640.0, 1700.0), (624.0, 1700.0), (697.0, 1412.0)]      # what holds it from behind: (y, z)

# ---- The coin and card unit, and the post behind it ----------------------------------------------------------------------------

UNIT = ((367.7, 667.0), (456.7, 822.6))        # its ribbed front's foot and its top
UNIT_HALF, UNIT_HIGH = 183.0, math.dist((367.7, 667.0), (456.7, 822.6))
UNIT_SIDE = [(372.0, 655.0), UNIT[0], UNIT[1], (470.0, 826.0), (640.0, 790.0), (652.0, 600.0), (372.0, 600.0)]
APRON = (-181.0, 181.0, 283.0, 372.0)          # the plate at its foot, on the panel, with the list of moves
CARD = (-72.0, 70.0, 19.0, 158.0)              # the game's own card: x0, x1, s0, s1
PRICE = (-150.0, -80.0, 104.0, 158.0)          # the little window on its left
READER = (79.0, 149.0, 104.0, 158.0)           # the card reader's window on its right, and the plate under it
MONEY = (76.0, 152.0, 17.0, 101.0)
PRICED = (84.0, 120.0, 22.0, 43.0)             # the yellow label
BUTTON = (137.0, 45.0)
COIN = dict(slot=(3.6, 30.0), money=34.0, at=(119.0, 72.0), plate=(108.0, 130.0, 48.0, 96.0), high=5.0)        # a 100 yen coin is 22.6 mm across, and is drawn
# half as large again, to be seen
POST = dict(x=168.0, y=(560.0, 700.0), z=(560.0, 900.0))
RAIL = (160.0, 178.0, 560.0, 600.0)            # the bright strip down each side of it: x0, x1, y0, y1

# ---- The control panel, in its own frame: (x, v) -------------------------------------------------------------------------------

SLOPE = math.atan(0.04)
PANEL_Z = 650.5                                # its top's height at its front edge
TOP = 0.0                                      # its top, in its own frame (the kit's name)
SLAB = [(13.0, -36.0), (13.0, 0.0), (462.0, 0.0), (462.0, -42.0), (430.0, -72.0), (30.0, -58.0)]               # its side, (v, out)
NOSE = [(0.0, -34.0), (-1.0, -18.0), (0.0, -6.0), (5.0, 0.0), (14.0, 1.0), (14.0, -37.0), (5.0, -37.0)]        # the aluminium rail along its front edge
NOSE_HALF = 385.0
WALL = (383.0, 470.0, 24.0)                    # the raised edge at its back: half the room between its sides, how far back it goes and how high
STRIP = (-336.0, 336.0, 174.0, 248.0)          # the lit instructions
STICKS = dict(p1=(-46.0, 99.0), washer=15.0, shaft=5.0, ball=17.5, high=50.0, pivot=30.0)
BUTTONS = dict(p1=[(14.5, 71.0), (21.0, 107.0), (55.0, 125.0)], start=[(-160.0, 110.0)], rim=17.0, cap=12.4, start_rim=15.0, start_cap=11.0, high=8.0)
SCREWS = [(x, v) for v in (28.5, 155.0) for x in (-354.0, 0.0, 354.0)]

# ---- The box under it: its side at its flanks and at its face --------------------------------------------------------------------

FLANK = [(256.0, 72.0), (346.0, 500.0), (396.0, 592.0), (700.0, 530.0), (735.0, 512.0), (748.0, 470.0), (806.0, 66.0)]
FULL = [(212.0, 78.0), (328.0, 510.0), (356.0, 604.0), (716.0, 556.0), (772.0, 534.0), (792.0, 470.0), (827.0, 66.0)]
FULL_HALF = 376.0
TRIM = [(440.0, 72.0), (474.0, 72.0), (506.0, 540.0), (474.0, 546.0)]          # the bright strip down each flank
FRONT = (FULL[0], FULL[1])                     # the doors' slope
DOORS = [(-352.0, 110.0, 14.0, 424.0), (118.0, 352.0, 14.0, 396.0)]            # x0, x1, s0, s1
LOCKS = [(-101.0, 396.0), (199.0, 176.0)]
LEGS = [(357.0, 231.0)]
CASTORS = [(352.0, 330.0), (352.0, 740.0)]

# ---- The print ---------------------------------------------------------------------------------------------------------------------

COLOURS = dict(body=(34, 35, 38), flank=(50, 51, 55), panel=(33, 34, 37), well=(10, 10, 12), rubber=(20, 20, 22), silver=(186, 186, 188), rail=(196, 195, 194), edge=(150, 150, 153), steel=(150, 150, 152), chrome=(190, 192, 196),
               money=(176, 176, 172), black=(28, 28, 31), blackrim=(58, 58, 62), yellow=(246, 198, 30), yellowrim=(52, 52, 55), slot=(214, 210, 198), trim=(140, 141, 146), rim=(66, 68, 74))
REGIONS = dict(board=(4, 4, 1200, 572), glass=(1210, 4, 834, 648), panel=(4, 582, 1200, 700), unit=(4, 1288, 800, 392), strip=(810, 1288, 1040, 126), lamp=(810, 1420, 1040, 96), bar=(810, 1522, 1100, 126),
               doors=(1210, 658, 640, 400), back=(1210, 1064, 340, 218))
# Wider than the faces they're for, so that what's beside them in the print doesn't show along an edge when the launcher shrinks it
VIEWS = dict(board=(-406.0, 406.0, -4.0, 383.0), glass=(-374.0, 374.0, 68.0, 649.0), panel=(-416.0, 416.0, -6.0, 479.0), unit=(-187.0, 187.0, -3.0, 180.0), strip=(-342.0, 342.0, 170.0, 252.0), lamp=(-355.0, 355.0, 571.0, 637.0),
             bar=(-414.0, 414.0, -16.0, 79.0), doors=(-380.0, 380.0, -6.0, 470.0), back=(-256.0, 256.0, 735.0, 1370.0))
SWATCH_AT = (8, 1760)                                                 # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows --------------------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (1280, 720)                            # what the game draws
SCREEN_PX = (768, 432)                         # the video's frame
COIN_SHOWN, COIN_IN = (20, 28), (34, 48)       # the coin comes up over its slot, then drops in
CREDIT = 49
START = 72                                     # START goes down
PLAY = (78, 334)                               # the game, from the flash after START
TITLE_AT = (334, 354)                          # back to the title
READY, GO = (82, 100), (100, 116)              # the song's count-in
# The song: a beat is 16 frames, and its notes fall on the beats and between them. Each is the button, or the way of the stick, that answers it
BEAT = 16
NOTES = [(116, "pink"), (132, "blue"), (140, "blue"), (148, "gold"), (164, "left"), (180, "pink"), (188, "pink"), (196, "blue"), (204, "gold"), (212, "right"), (228, "pink"), (236, "blue"), (244, "gold"), (252, "blue"), (260, "left"),
         (268, "right"), (276, "pink"), (284, "gold"), (292, "all")]
OVER = 300                                     # the last parcel is out


def taps(which):
    """When a button goes down."""
    return [f for f, note in NOTES if note in (which, "all")]


def leans():
    """The stick's way across, as points for keyed(): over in time for each of its notes, and back before the next."""
    points, turns = [(150, 0.0)], [(f, note) for f, note in NOTES if note in ("left", "right")]
    for (f, note), (after, _) in zip(turns, turns[1:] + [(LENGTH, "")]):
        way = -1.0 if note == "left" else 1.0
        points += [(max(f - 4, points[-1][0]), 0.0), (f, way), (f + 2, way), (min(f + 7, after - 4), 0.0)]
    return points


LEANS = leans()
PULLS = [(288, 0.0), (292, -0.9), (300, -0.9), (304, 0.0)]


def stick(f):
    """Where the stick is at frame f: (across, towards the player), each -1 to 1. The game's skater follows it."""
    return keyed(LEANS, f), keyed(PULLS, f)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE_AT[0] + (LENGTH if f < TITLE_AT[0] else 0)
