"""The Atomiswave's card, Sammy's Atomiswave SD cabinet running the board: the measurements and the clip's timing, shared by atomiswave_print.py (the
printing and the still screen), atomiswave_screens.py and atomiswave_video.py (the screen's video) and atomiswave.py (the model). Plain Python: Blender's
Python imports it too.

The Atomiswave is Sammy's arcade board of 2003, and the SD is the cabinet Sammy sold it in, the shell of Taito's Egret 3 in white with its own art, its
name on the sign and down the sides. Width, depth and height (750 x 903 x 1450 mm, to the bracket on top) are the Hard*Candy wiki's; its eight photographs
solved together gave the rest (both sides, the front, the panel, the top, the back, a row of three outside and a seller's; they agree to 1 to 3 pixels).
The one-player panel with Sammy's card reader is the one on seven of the eight.

Millimetres: x from the cabinet's middle (to the right), y back from the control panel's front, z up from the floor. The body is a stack of plans,
half_plan(z) at each height; the front from the panel to the sign is drawn in the monitor's slope's own frame (x across, s up it from the glass's foot),
and the control panel in its own (x across, v back along it, out of it): its top leans a little.

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed
from model3_layout import along, up

ATLAS = 2048

# ---- The body: its plan at each height -----------------------------------------------------------------------------------------

SIDE = 372.0                                   # half its width
LOW, HIGH = 49.0, 1418.0                       # its foot, over the castors, and its top, under the bracket
MONITOR = ((312.0, 670.0), (621.0, 1201.0))    # the black glass's foot and its top, (y, z), at its sides
LONG = math.dist(*MONITOR)
BOW = 18.0                                     # how far its sides bow out of that line
MARQUEE = ((640.0, 1334.0), (640.0, 1394.0))   # the lit sign's foot and top, at its ends
FACE = [(316.0, LOW), (316.0, 600.0), (314.0, 640.0)] + [up(MONITOR, LONG * k / 8, 4 * BOW * (k / 8) * (1 - k / 8)) for k in range(9)] + [
    (676.0, 1275.0), (686.0, 1288.0), (673.0, 1302.0), (653.0, 1315.0), (642.0, 1326.0), MARQUEE[0], MARQUEE[1], (645.0, 1405.0), (656.0, 1413.0), (676.0, HIGH)]
BULGE = [(0.0, 640.0), (16.0, 760.0), (18.0, 1000.0), (20.0, 1201.0), (30.0, 1275.0), (36.0, 1320.0), (36.0, HIGH)]      # how much further out its middle is
SEAM = [(402.0, LOW), (402.0, 588.0), (841.0, 1343.0), (841.0, HIGH)]      # where the moulded front ends and the flat side starts
CREASE = [(822.0, LOW), (822.0, 874.0), (829.0, 987.0), (893.0, 1294.0), (895.0, 1312.0), (713.0, 1407.0), (700.0, HIGH)]      # where the side turns in to the back
REAR = [(900.0, LOW), (904.0, 874.0), (829.5, 987.0), (893.5, 1294.0), (895.5, 1312.0), (713.5, 1407.0), (700.5, HIGH)]          # the back
BEHIND = [(325.0, LOW), (325.0, 874.0), (371.0, 987.0), (371.0, 1294.0), (366.0, 1312.0), (306.0, 1407.0), (296.0, HIGH)]        # and half its width
WIDE = [(SIDE, LOW), (SIDE, 1312.0), (312.0, 1407.0), (300.0, HIGH)]       # half the width: over the back's top the sides lean in
CORNER = [((335.0, 352.0, 364.0), LOW), ((335.0, 352.0, 364.0), 590.0), ((321.0, 342.0, 360.0), 660.0), ((321.0, 342.0, 360.0), 1160.0), ((312.0, 331.0, 343.0), 1288.0),
          ((312.0, 329.0, 338.0), 1400.0), ((300.0, 316.0, 322.0), HIGH)]      # the moulded front's corner: where its face ends, and two places round it
STATIONS = [LOW, 160.0, 280.0, 400.0, 500.0, 560.0, 588.0, 610.0, 640.0, 670.0, 736.0, 803.0, 874.0, 935.0, 987.0, 1040.0, 1095.0, 1150.0, 1201.0, 1238.0, 1275.0, 1288.0, 1302.0, 1315.0,
            1326.0, 1334.0, 1346.0, 1370.0, 1394.0, 1405.0, 1413.0, HIGH]


def corner(z):
    for (a, z0), (b, z1) in zip(CORNER, CORNER[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return [p + (q - p) * t for p, q in zip(a, b)]
    return list(CORNER[-1][0])


def bulge(x, z):
    """How much further out the front is at x than at its sides."""
    return along(BULGE, z) * max(0.0, 1 - (x / 312.0) ** 2)


def half_plan(z):
    """The body's right half at the height z, from the face's middle round to the back."""
    face, wide, crease, rear = along(FACE, z), along(WIDE, z), along(CREASE, z), along(REAR, z)
    flat, round_, deep = corner(z)
    seam = min(along(SEAM, z), crease - 2.0)
    flat, round_, deep = min(flat, wide - 3.0), min(round_, wide - 2.0), min(deep, wide - 1.0)
    run = seam - face
    return [(0.0, face - bulge(0.0, z)), (130.0, face - bulge(130.0, z)), (232.0, face - bulge(232.0, z)), (flat, face), (round_, face + min(12.0, run * 0.14)), (deep, face + min(56.0, run * 0.42)),
            (wide, seam), (wide, crease), (along(BEHIND, z), rear)]


OPENING = dict(x=283.0, s=(95.0, 519.0), deep=22.0)                  # the hole in the glass, its sides running in to the tube
SCREEN = dict(tube=(560.0, 418.0), bulge=28.0, s=307.0, depth=3.0)
BRACKET = (-187.0, 187.0, 686.0, 690.0, HIGH - 4.0, 1437.0)          # on top, for a card that isn't there: x, y, z
FEET = [(329.0, 346.0), (276.0, 872.0)]         # the castors

# ---- The control panel, in its own frame: (x, v) ---------------------------------------------------------------------------------

SLOPE = math.atan(0.03)                        # its lean
PANEL_Z = 614.0                                # its top's height at its front edge
TOP = 0.0                                      # its top, in its own frame (the kit's name)
PANEL_RINGS = [(-34.0, 9.0), (-30.0, 3.0), (-22.0, 0.0), (-14.0, 0.0), (-5.0, 4.0), (0.0, 13.0)]      # how far under its top, and how far inside its outline
EDGE = [(0.0, 0.0), (100.0, 1.0), (190.0, 5.0), (262.0, 13.0), (306.0, 26.0), (338.0, 48.0), (358.0, 82.0), (369.0, 130.0), (374.0, 200.0), (374.0, 316.0)]
APRON = [(142.0, 592.0), (330.0, 592.0), (330.0, 511.0), (147.0, 580.0)]      # the box under it, from the side: (y, z)
APRON_HALF = 308.0


def eased(points, closed=True, times=2):
    """An outline with its corners cut round."""
    for _ in range(times):
        pairs = list(zip(points, points[1:] + points[:1] if closed else points[1:]))
        cut = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in pairs for t in (0.25, 0.75)]
        points = cut if closed else [points[0]] + cut[1:-1] + [points[-1]]
    return points


def panel_outline(inset):
    """The control panel's outline, inset all round but at its back: anticlockwise from above, from its back left."""
    right, edge = [], eased(EDGE, False, 1)
    for k, (x, v) in enumerate(edge):
        (xa, va), (xb, vb) = edge[max(0, k - 1)], edge[min(len(edge) - 1, k + 1)]
        if k == 0:
            xa, va = -edge[1][0], edge[1][1]
        n = math.hypot(xb - xa, vb - va)
        right.append((x - inset * (vb - va) / n, v + inset * (xb - xa) / n if k < len(edge) - 1 else v))
    return [(-x, v) for x, v in reversed(right[1:])] + right


OVERLAY = eased([(-335, 140), (-331, 160), (-319, 172), (-302, 177), (302, 178), (320, 173), (332, 161), (337, 140), (335, 110), (325, 80), (308, 61), (286, 53), (136, 42), (0, 38), (-136, 42), (-286, 53),
           (-308, 62), (-325, 81), (-334, 110)])
STICKS = dict(p1=(-100.0, 107.0), washer=17.5, shaft=5.0, ball=17.5, high=50.0, pivot=30.0)
BUTTONS = dict(p1=[(-16.0, 126.0), (20.5, 135.5), (58.5, 131.0), (-16.0, 82.0), (20.5, 91.5)], start=[(-215.0, 139.0)], rim=17.0, cap=12.4, start_rim=14.0, start_cap=10.0, high=8.0)
PLUG = (58.5, 88.5)                            # the sixth button's hole, covered
SCREWS = [(-316.5, 156.0), (316.5, 156.0), (-287.0, 63.5), (287.0, 63.5), (0.0, 168.0), (0.0, 45.0)]
STRIP = (-323.0, 224.0, 186.0, 271.0)          # the clear cover behind, for a game's instructions
COIN = dict(plate=(231.0, 251.0, 202.0, 259.0), high=4.0, at=(241.0, 231.0), slot=(3.4, 32.0), money=34.0)     # a 100 yen coin is 22.6 mm across, and is
# drawn half as large again, to be seen
STICKER = (255.0, 322.0, 189.0, 272.0)
READER = dict(x=(161.0, 267.0), v=(72.0, 160.0), high=(30.0, 11.0))      # Sammy's card reader: a wedge, its card's slot on its high side

# ---- The doors ---------------------------------------------------------------------------------------------------------------------

DOORS = [(-290.0, 37.0, 82.0, 540.0, 2.0), (127.0, 286.0, 276.0, 540.0, 2.0), (135.0, 278.0, 77.0, 258.0, 2.0)]      # x0, x1, z0, z1, corner radius
COIN_BOX = (127.0, 287.0, 68.0, 267.0)         # the frame round the last one
LOCKS = [(206.0, 197.0), (153.0, 356.0)]
RETURN = (216.0, 247.0, 285.0, 319.0)          # the coin return: x0, x1, z0, z1

# ---- The side art: (y, z), the same on both sides; the lettering's frame runs up the stripe on the right and down it on the left ------

STRIPE = [(413.0, 577.0), (413.0, 591.0), (830.0, 1299.0), (844.5, 1299.0), (844.5, 1189.0), (533.0, 649.0), (533.0, 577.0)]      # the part with the name
FLAMES = [(413.0, 575.0), (533.0, 575.0), (535.0, 52.0), (420.0, 52.0)]                                                         # and the part under it
ART = ((413.0, 591.0), (833.0, 1299.0))        # the stripe's front edge
WORD = dict(right=63.0, left=241.0)            # where the name starts along it

# ---- The print ---------------------------------------------------------------------------------------------------------------------

COLOURS = dict(white=(221, 222, 217), side=(198, 199, 195), flank=(208, 209, 205), well=(13, 13, 15), rubber=(28, 28, 30), steel=(140, 142, 146), money=(176, 176, 172), slot=(74, 76, 80),
               green=(30, 200, 70), greenrim=(18, 150, 48), orange=(238, 96, 40), orangerim=(206, 72, 26), plug=(46, 47, 50), black=(24, 24, 27), zinc=(150, 151, 152), zincside=(118, 119, 121))
REGIONS = dict(side_right=(4, 4, 530, 1306), side_left=(540, 4, 530, 1306), panel=(1080, 4, 964, 372), sign=(1080, 382, 964, 110), front=(1080, 498, 820, 960), doors=(4, 1316, 720, 590),
               back=(730, 1316, 344, 620), reader=(1080, 1464, 320, 266))
# Wider than the faces they're for, so that what's beside them in the print doesn't show along an edge when the launcher shrinks it
VIEWS = dict(side_right=(384.0, 914.0, 40.0, 1346.0), side_left=(-914.0, -384.0, 40.0, 1346.0), panel=(-382.0, 382.0, 0.0, 295.0), sign=(-312.0, 312.0, -5.6, 65.6), front=(-345.0, 345.0, -66.0, 742.0),
             doors=(-362.0, 362.0, 40.0, 633.0), back=(-380.0, 380.0, 44.0, 1414.0), reader=(155.0, 273.0, 66.0, 164.0))
SWATCH_AT = (8, 1944)                                                 # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows --------------------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (640, 480)                             # what the board drew
SCREEN_PX = (640, 480)                         # the video's frame
COIN_SHOWN, COIN_IN = (20, 28), (34, 48)       # the coin comes up over its slot, then drops in
CREDIT = 49
START = 72                                     # START goes down
PLAY = (78, 334)                               # the game, from the flash after START
TITLE = (334, 354)                             # back to the title
READY = (82, 112)                              # the mission's words
# The run through the yard, on the stick and three buttons: the commando answers each
SHOTS = [118, 124, 130, 158, 164, 170, 196, 201, 206, 211, 236, 242, 248, 254, 266, 272]
LEAPS = [144, 222, 258]
BOMBS = [184, 280]
LEANS = [(108, 0.0), (111, 1.0), (152, 1.0), (156, 0.0), (172, 0.0), (175, 1.0), (190, 1.0), (194, 0.0), (214, 0.0), (217, -1.0), (230, -1.0), (234, 0.0), (256, 0.0), (259, 1.0), (268, 1.0),
         (272, 0.0)]
PULLS = [(193, 0.0), (196, -0.8), (211, -0.8), (215, 0.0), (233, 0.0), (236, 1.0), (254, 1.0), (257, 0.0)]


def stick(f):
    """Where the stick is at frame f: (across, towards the player), each -1 to 1. The commando follows it."""
    return keyed(LEANS, f), keyed(PULLS, f)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
