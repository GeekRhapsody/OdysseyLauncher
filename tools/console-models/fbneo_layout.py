"""The FinalBurn Neo card, SNK's red Neo Geo MVS upright, the "Big Red": the measurements and the clip's timing, shared by fbneo_print.py (the printing and the
still screen), fbneo_screens.py and fbneo_video.py (the screen) and fbneo.py (the model). Plain Python: Blender's Python imports it too.

FinalBurn Neo plays many boards' games, and the Neo Geo's are the ones most people have it for, so its card is the cabinet they know them by. SNK's American arm sold
the four-game MVS-4-25 in three versions: this is the first, the one its own range picture calls "MVS-4 Upright", red all over, its four title cards in a red
sign. (The later ones are larger and black below the control panel. Which is which rests on owners' posts.) Four photographs were solved together (an owner's of a four-game
machine from Wikimedia Commons, one of the same body with one game in a Berlin street, and two from a restorer's thread; medians 2.0 to 2.7 pixels); two owners' tapes
gave 25 1/2 inches across, 36 deep and 70 to 71 1/2 high, and the photographs then make it 922 mm deep and 1791 high. The control panel's print was laid flat from a photograph
straight down on it, its 23 5/8 by 10 1/2 inches an owner's measurement too. FinalBurn Neo's own logo isn't on it: I found no freely
licensed file of it, and no real cabinet wore it.

Millimetres, in arcade_midway_layout.py's frame: x from the middle (to the player's right), y back from the control panel's foremost edge, z up from the floor; the screen's
glass and what's under the sign in their slopes' own frames; the control panel in its own: v back from y = 0, along its top.
"""

import math

from arcade_kit import keyed

ATLAS = 2048

# ---- The cabinet -------------------------------------------------------------------------------------------------------

INNER, OUTER = 300.0, 324.0
# A side's outline (y, z, radius), from the top of its front edge down to its foot: the corners up to MOULDED carry the T-moulding
SIDE = [(210.0, 1791.0, 24.0), (208.0, 1517.0, 15.0), (251.0, 1513.0, 12.0), (371.0, 1434.0, 32.0), (256.0, 964.0, 46.0), (0.0, 919.0, 24.0), (24.0, 760.0, 22.0), (93.0, 750.0, 22.0), (91.0, 0.0, 0.0),
        (839.0, 0.0, 0.0), (840.0, 757.0, 8.0), (921.0, 892.0, 8.0), (918.0, 1438.0, 8.0), (337.0, 1791.0, 8.0)]
MOULDED = 9
SIGN = ((219.0, 1548.0), (219.0, 1762.0))      # the sign: its foot and its top (y, z)
UNDER = ((388.0, 1443.0), (214.0, 1540.0))     # the black board from the screen up to the sign's foot, facing down, with the speakers' slots
SURROUND = ((280.0, 957.0), (393.0, 1436.0))   # the glass in front of the screen
OPENING = dict(x=250.0, s=(88.0, 462.0), r=26.0)                           # the opening in its black border: half its width, its foot and top, its corners
SCREEN = dict(tube=(508.0, 381.0), bulge=14.0, s=275.0, depth=30.0)        # a 25-inch tube's picture
# The black shell between the sides: over the top, down the back's slope, the back, and in again over the lower part
SHELL = [(214.0, 1764.0), (214.0, 1787.0), (335.0, 1787.0), (913.0, 1435.0), (916.0, 893.0), (835.0, 758.0), (834.0, 6.0), (822.0, 6.0), (823.0, 762.0), (902.0, 897.0), (899.0, 1427.0), (331.0, 1774.0), (231.0, 1774.0), (231.0, 1764.0)]
FOOT = [(213.0, 1518.0), (213.0, 1546.0), (240.0, 1546.0), (246.0, 1518.0)]                          # the strip under the sign
BOX = dict(front=97.0, high=778.0)
GUARD = dict(y=(87.0, 116.0), z=52.0)          # the steel corners at the foot of the sides' front edges

# ---- The control panel -----------------------------------------------------------------------------------------------------

SLOPE = math.radians(10.0)
PANEL_Z = 911.0                                # its top's height at y = 0
RISE = math.tan(SLOPE)
LIP = [(31.0, 778.0), (12.0, 868.0), (9.5, 888.0), (12.0, 902.0), (20.0, 911.0)]                     # the panel's rounded front, from its foot up
PANEL = LIP + [(y, PANEL_Z + RISE * y) for y in (32.0, 300.0)] + [(300.0, 778.0)]
PLATE = ((29.0, 781.0), (18.4, 832.0))         # the plate for the headphones and the memory card, on that front
PLATE_HALF = 94.0


def on(v):
    """A place on the panel's print as it was laid flat, v mm up from its foot, as a place on the panel: the flat picture came out 8 per cent too long."""
    return 21.7 + 0.92 * v


TOP = 0.0                                      # the controls are made on a level top, then leant with the panel
STICKS = dict(p1=(-222.0, on(106)), p2=(76.0, on(106)), washer=23.0, shaft=5.5, bat=16.5, high=80.0, pivot=30.0)
SPOTS = [(-145.0, 82.0), (-108.0, 107.0), (-67.0, 122.0), (-24.0, 123.0)]                            # the 1P buttons A to D as laid flat; 2P's are 297 mm to their right
BUTTONS = dict(p1=[(x, on(v)) for x, v in SPOTS], p2=[(x + 297.0 - 3.0 * (k > 1), on(v)) for k, (x, v) in enumerate(SPOTS)],
               start=[(-264.0, on(224)), (36.0, on(224)), (-33.0, on(225))], rim=16.5, cap=12.0, high=8.0)          # 1P's START, 2P's, and SELECT GAME
COLOURED = dict(p1=("red", "yellow", "green", "blue"), p2=("red", "yellow", "green", "blue"))

# ---- The front and its coin door ------------------------------------------------------------------------------------------

DOOR = dict(x=(-99.0, 102.0), z=(128.0, 648.0), r=38.0, out=6.0)
SLOTS = [(-38.0, 592.0), (34.0, 592.0)]        # the coin slots' middles: (x, z)
LOCKS = [(66.0, 506.0), (66.0, 268.0)]
COIN = dict(money=40.0)                        # a quarter is 24.3 mm across, and is drawn larger, to be seen
ART_MIDDLE = 639.0                             # each side wears its words the same way round, as far from its back

# ---- The print -----------------------------------------------------------------------------------------------------------

COLOURS = dict(body=(216, 31, 31), mould=(24, 24, 27), dark=(20, 20, 23), inside=(13, 13, 15), steel=(170, 172, 176), black=(24, 24, 27), blackrim=(18, 18, 20), rubber=(30, 30, 33), red=(214, 26, 30),
               redrim=(176, 18, 24), yellow=(244, 212, 24), yellowrim=(214, 178, 12), green=(16, 148, 84), greenrim=(12, 118, 66), blue=(26, 88, 208), bluerim=(20, 66, 166), ivory=(232, 232, 226), ivoryrim=(210, 210, 204),
               money=(186, 186, 182))
REGIONS = dict(side=(4, 4, 700, 1360), sign=(712, 4, 1332, 478), panel=(712, 490, 1332, 598), front=(712, 1096, 640, 804), plate=(1360, 1096, 470, 130), under=(1360, 1234, 600, 200), back=(1360, 1442, 360, 400))
VIEWS = dict(side=(0.0, 922.0, 0.0, 1791.0), sign=(-300.0, 300.0, 0.0, 214.0), panel=(-300.0, 300.0, 12.0, 282.0), front=(-300.0, 300.0, 0.0, 778.0), plate=(-94.0, 94.0, 0.0, 52.0),
             under=(-300.0, 300.0, 0.0, 199.2), back=(-300.0, 300.0, 893.0, 1435.0))
SWATCH_AT = (8, 1910)                          # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows -----------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (320, 224)                             # what the board drew, on a 4:3 tube
SCREEN_PX = (640, 480)
COIN_SHOWN, COIN_IN = (16, 26), (34, 46)       # the coin comes up in front of its slot, then goes in
CREDIT = 47
START = 72                                     # START goes down
PLAY = (78, 316)                               # the last seconds of the match, from the flash after START
BOOT = (320, 344)                              # the board's own picture, which it shows between games
TITLE = (344, 352)                             # back to the title
# The match, on the 1P stick and three buttons: the player's man answers each
SPIN = 130                                     # C: he spins round his marker
DUNK = 160                                     # A: he takes off for the basket
STEAL = 250                                    # B: he takes the ball back
SHOT = 268                                     # A: the last throw, from far out
LEANS = [(102, 0.0), (105, 1.0), (128, 1.0), (131, 0.2), (137, 1.0), (160, 1.0), (166, 0.0), (238, 0.0), (241, 1.0), (250, 1.0), (254, 0.0), (256, -1.0), (265, -1.0), (268, 0.0)]
PULLS = [(127, 0.0), (130, 1.0), (135, 1.0), (139, 0.0)]


def stick(f):
    """Where the 1P stick is at frame f: (across, towards the player), each -1 to 1. The game's player follows it."""
    return keyed(LEANS, f), keyed(PULLS, f)


def opening(steps=5):
    """The opening in the glass's black border, anticlockwise from its lower left: (x, s)."""
    x, (s0, s1), r = OPENING["x"], OPENING["s"], OPENING["r"]
    out = []
    for cx, cs, a0 in ((-x + r, s0 + r, 180), (x - r, s0 + r, 270), (x - r, s1 - r, 0), (-x + r, s1 - r, 90)):
        out += [(cx + r * math.cos(math.radians(a0 + 90 * k / steps)), cs + r * math.sin(math.radians(a0 + 90 * k / steps))) for k in range(steps + 1)]
    return out


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
