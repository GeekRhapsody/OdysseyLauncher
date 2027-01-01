"""The CPS card, Capcom's Mini Cute cabinet running the board: the measurements and the clip's timing, shared by cps_print.py (the printing and the
still screen), cps_screens.py and cps_video.py (the screen's video) and cps.py (the model). Plain Python: Blender's Python imports it too.

The system is the whole family, the CP System and the two after it, and these are Japanese boards, so the card is the Japanese cabinet Capcom sold for
them in 1991, the year of Street Fighter II, which its flyer shows it running: 500 mm wide, 690 deep and 1300 high, with an 18-inch screen. It came in
pink, yellow and green; this is the pink one. Its flyer gave the size; six owners' photographs solved together gave the rest (two of its front, two
corner views and two of its back; they agree to 2 to 4 pixels), and with them the panel, the sign and the sides were laid flat and read off in mm.

Millimetres: x from the cabinet's middle (to the right), y back from the control panel's front, z up from the floor.

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed

ATLAS = 2048

# ---- The door: the whole white front, hinged on the cabinet's left, round at its corners, with the window across it ----------

SIDE = 250.0                                   # half the cabinet's width
DOOR = 156.0                                   # the door's front
SEAM = 254.0                                   # and where it shuts against the box
ROUND = 60.0                                   # its corners' radius
FOOT, WINDOW, HEAD, HIGH = 72.0, 702.0, 1140.0, 1300.0      # the bottom of the door, of its smoked window and of its head, and the top
PILLAR = 224.0                                 # the window ends here, round on the door's sides
LOCKS = [(236.0, 1255.0), (236.0, 128.0)]      # (y, z), on its right side

# ---- The box behind, in colour: its sides, its two chamfers and its narrow back ----------------------------------------------

CREASE = 550.0                                 # where the sides turn in
BACK, NARROW = 688.0, 110.0                    # its back, and half its width
ROOF = [(SEAM, HIGH), (CREASE, 1256.0), (BACK, 1161.0)]      # its top, falling away in two slopes
CASTOR = 13.0                                  # how far its bottom is off the floor

# ---- The screen: a tube leaning back behind the window -----------------------------------------------------------------------

BEZEL = ((236.0, 702.0), (309.0, 1140.0))      # the black plate round the tube: its foot and its top, (y, z)
SCREEN = dict(tube=(346.0, 262.0), bulge=9.0, s=216.0, depth=-1.5)    # s: its middle, up the plate, which it stands a hair out of

# ---- The control panel: a steel box whose top is all but level, TOP up; (x, y) -------------------------------------------------

PANEL = dict(half=248.5, y=(0.0, DOOR + 1.0), z=(625.0, 707.4), r=13.0)
PLATE = (-240.0, 240.0, 5.0, 127.0)            # the steel plate on it, with every control
TOP = 708.0                                    # the top of that plate
LEVER = dict(shaft=5.0, ball=17.5, high=46.0, pivot=26.0, washer=17.5)
BUTTONS = dict(p1=[(-127.0, 82.0), (-93.0, 95.0), (-58.0, 83.0), (-127.0, 46.0), (-92.0, 59.0), (-56.0, 47.0)],
               p2=[(107.0, 81.0), (141.0, 95.0), (178.0, 93.0), (111.0, 45.0), (146.0, 59.0), (182.0, 58.0)],
               start=[(-11.0, 58.0), (-6.0, 27.0)], rim=16.5, cap=12.2, start_rim=14.0, start_cap=10.0, high=7.0)
STICKS = dict(p1=(-191.0, 62.0), p2=(45.0, 64.0), **LEVER)
COIN = dict(plate=(-27.0, -3.0, 81.0, 113.0), at=(-15.0, 97.0), slot=(3.0, 20.0), money=32.0)     # a 100 yen coin is 22.6 mm across, and is drawn
# half as large again, to be seen

# ---- On the front: the sign with its two speakers, and the lock and coin return in their own plate under the panel -------------

SPEAKERS = dict(x=111.0, z=1226.0, r=51.0, high=7.0, plate=((-192.0, 192.0), (1159.0, 1293.0)))
RETURN = dict(x=39.0, z=(329.0, 541.0), at=370.0, lock=503.0)
TREAD = dict(x=249.0, y=(61.0, 172.0), z=(34.0, 50.0), low=8.0)       # the foot plate, its top rising to the door, which stands on its back

# ---- The sides' letters, down the side with their tops to its right; (along the side from its left, up) --------------------------

LETTERS = dict(y=(311.0, 499.0), z=(300.0, 1230.0))
BADGE = (412.0, 70.0, 34.0, 17.0)              # the maker's oval low on the right side: its middle (y, z) and its half width and height

# ---- The print ---------------------------------------------------------------------------------------------------------------

COLOURS = dict(white=(232, 232, 226), flank=(200, 200, 195), shade=(128, 128, 126), box=(222, 144, 170), dark=(20, 20, 23), well=(7, 7, 9), grille=(24, 24, 27), steel=(150, 152, 156),
               rubber=(26, 26, 29), tread=(118, 121, 126), blue=(34, 132, 222), bluerim=(18, 18, 21), red=(222, 34, 32), redrim=(18, 18, 21), money=(176, 176, 172))
REGIONS = dict(side=(4, 4, 360, 1560), panel=(370, 4, 1440, 366), sign=(370, 376, 1200, 372), plate=(1580, 376, 164, 420), tread=(370, 756, 1100, 264),
               cham=(370, 1028, 200, 1000), rear=(576, 1028, 224, 1000), bezel=(806, 1028, 520, 460), badge=(1580, 804, 220, 110))
# Wider than the faces they're for, so that what's beside them in the print doesn't show along an edge when the launcher shrinks it
VIEWS = dict(side=(SEAM - 14.0, CREASE + 14.0, CASTOR - 14.0, HIGH + 14.0), panel=PLATE, sign=(-200.0, 200.0, 1151.0, 1301.0), plate=(-47.0, 47.0, 323.0, 547.0),
             tread=(-243.0, 243.0, 0.0, 108.0), cham=(-14.0, 211.0, CASTOR - 14.0, 1270.0), rear=(-NARROW - 14.0, NARROW + 14.0, CASTOR - 14.0, 1175.0), bezel=(-250.0, 250.0, -24.0, 469.0),
             badge=(-40.0, 40.0, -21.0, 21.0))
SWATCH_AT = (1334, 1028)                                              # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows ---------------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (384, 224)                             # what the board drew
SCREEN_PX = (640, 480)                         # the video's frame, the tube's 4:3
COIN_SHOWN, COIN_IN = (20, 28), (34, 48)       # the coin comes up over its slot, then drops in
CREDIT = 49
START = 72                                     # START goes down
PLAY = (78, 334)                               # the game, from the flash after START
TITLE = (334, 354)                             # back to the title
# The run, on the 1P stick and three buttons: the ninja answers each
THROWS = [108, 120, 216]
JUMPS = [140, 236]
CUTS = [162, 190, 256, 268]
LEANS = [(84, 0.0), (88, 1.0), (104, 1.0), (107, 0.0), (124, 0.0), (128, 1.0), (158, 1.0), (161, 0.0), (168, 0.0), (172, 1.0), (186, 1.0), (189, 0.0), (194, 0.0), (197, 1.0),
         (210, 1.0), (213, 0.0), (221, 0.0), (225, -1.0), (232, -1.0), (236, 1.0), (252, 1.0), (256, 0.0), (296, 0.0), (300, 1.0), (326, 1.0), (332, 0.0)]


def stick(f):
    """Where the 1P stick is at frame f: (across, towards the player), each -1 to 1. The ninja follows it."""
    return keyed(LEANS, f), 0.0


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)


def door_half(inset=0.0, back=SEAM):
    """The door's right half in plan, from its front's middle round its corner to back: inset, how far inside its surface."""
    wide, front, r = SIDE - inset, DOOR + inset, ROUND - inset
    corner = [(wide - r + r * math.sin(a), front + r - r * math.cos(a)) for a in (math.radians(15 * k) for k in range(7))]
    return [(0.0, front), (95.0, front)] + corner + [(wide, back)]
