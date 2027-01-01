"""The Super A'Can card's measurements, shared by supracan_print.py (which draws its printing), supracan.py (the console) and supracan_pad.py
(its controller).

Funtech's Super A'Can (1995). Millimetres: x from the console's middle, y back from the corners of the block its controllers plug into, z up
from the table. The cameras of Evan-Amos's four corner photographs on Wikimedia Commons were solved together with the console's points (medians
of 0.6 to 1.1 pixels of 1,920), their plan held to the 1200 dpi scans of its top and its underside on the Internet Archive (a scan shrinks what
stands off its glass, so widths above the foot are the photographs').

The console: the body (its front bowed BOW, its top level to CREASE and then falling to the front), a raised PANEL of controls, and behind it the
slot's housing, an arch ARCH high in the middle and flush with the body at its sides, cut across by a flat valley with the flap in it. A block
in front of the body holds the two ports in a hollow with a sloping floor; another stands out of each side, the right one's holding the
expansion's contacts behind a cover, as it was sold.

The controller has its own frame: x across, y towards its cable, z up from the table; its plan is the photograph from straight above. Two things
give its size: its cable, as thick beside it as beside the console in the photograph of the two, makes it 163 mm across, and a photograph of both
in their box about 168.

One texture (ATLAS square, REGIONS), each region in the millimetres of VIEWS, and swatches. A region is (x, y, width, height) in pixels.
"""

import math

# ---- The body --------------------------------------------------------------------------------------------------------------------
CREASE, LEVEL, FALL = 45.0, 56.3, 0.12                     # where the top starts to fall, its height there, and the slope to the front
BACK = 229.9
SIDE = ((51.0, 96.8), (26.5, 98.4), (8.0, 97.2))            # (height, half the body's width)
NOSE = ((51.0, 1.9), (26.5, 0.8), (8.0, 1.4))               # (height, the front's y at the middle)
SEAM = 26.5                                                 # where the two halves of the case meet
SOFT, CORNER = 2.6, 8.0                                     # how far the top's edges and the corners in plan are rounded
FOOT = (6.4, 1.0)                                           # the underside's height beside the block and behind the side blocks
GROOVE = 70.3                                               # the two lines down the top and the back

# ---- The top ---------------------------------------------------------------------------------------------------------------------
PANEL = dict(x=70.3, y=(60.2, 111.8), high=58.0)
EJECT = dict(rect=(-23.9, 23.9, 67.6, 96.2), high=59.5, swell=0.9, dimple=7.0)
RESET = dict(rect=(33.3, 60.4, 67.1, 95.3), high=56.4, swell=0.0, dimple=6.6)
POWER = dict(well=(-60.6, -33.2, 67.5, 98.9), travel=5.0, back=93.5,
             ridge=((67.9, 57.0), (68.5, 57.9), (72.5, 57.9), (75.6, 58.6), (77.4, 60.4), (78.3, 62.7), (79.1, 63.5), (80.5, 63.5), (81.3, 62.7), (82.2, 60.4),
                    (84.0, 58.6), (87.1, 57.9), (92.9, 57.9), (93.5, 57.2)))     # OFF, as it rests: y and z across it
WELL = 50.0                                                 # the floor of the controls' wells
LIGHT = dict(at=(-78.0, 81.0), size=(4.8, 10.2))

HOUSING = dict(x=84.7, y=(111.8, 213.6), lean=2.6)
ARCH = 11.6
VALLEY = dict(y=(144.8, 168.9), over=2.8)                   # its floor, over the body's top
SLOT = dict(rect=(-61.9, 61.9, 145.0, 169.4), r=5.0, floor=20.0)
FLAP = dict(rect=(-60.7, 60.7, 146.3, 168.3), r=4.4, down=2.7, thick=1.0)

# ---- The front and the sides -----------------------------------------------------------------------------------------------------
BLOCK = dict(x=70.0, high=47.0, soft=2.4)
HOLLOW = dict(x=58.4, z=(11.2, 35.6), back=5.4, inner=(45.0, 17.2, 30.8))   # its mouth, and its back wall: its y, half its width, its foot and head
PORTS = dict(x=28.5, z=24.0, size=(19.2, 16.6, 11.4))
NUMBERS = dict(x=11.3, z=23.4, r=3.9)
SIDES = dict(y=(112.0, 212.5), high=48.5, out=((45.5, 106.9), (26.5, 108.6), (1.5, 107.4)), foot=65.0)

# ---- The back (x as the console faces) --------------------------------------------------------------------------------------------
VENTS = dict(count=23, pitch=5.81, wide=2.9, x=66.8, y=225.0, foot=39.0)
NOTCH = dict(x=(-87.5, 10.5), y=223.8, high=30.0)           # where the sockets are, in the lower half
SOCKETS = dict(red=-4.7, white=-18.4, yellow=-32.2, rf=-64.4, power=-80.3)
SOCKET_Z = 23.0

# ---- The cartridge ---------------------------------------------------------------------------------------------------------------
CART = dict(wide=118.6, thick=20.0, high=89.7, foot=(51.8, 6.4), shoulder=84.6, arch=47.0, seat=24.0)     # seat: where its foot rests

# ---- The controller --------------------------------------------------------------------------------------------------------------
PAD_RIGHT = ((0.0, -22.8), (6.3, -23.0), (12.1, -23.4), (17.8, -24.1), (22.8, -24.9), (29.7, -26.3), (36.0, -27.9), (41.4, -29.6), (48.7, -31.2), (54.8, -31.3),
             (60.0, -30.2), (64.7, -28.4), (68.8, -26.0), (72.4, -23.1), (75.6, -19.8), (78.2, -16.2), (80.2, -12.3), (81.6, -8.1), (82.4, -3.9), (82.6, 0.5),
             (82.2, 4.8), (81.2, 9.0), (79.6, 13.1), (77.5, 16.9), (74.9, 20.5), (71.9, 23.8), (68.7, 26.8), (65.2, 29.5), (61.7, 31.9), (58.2, 34.0),
             (54.4, 35.8), (50.5, 37.2), (46.7, 38.3), (42.7, 39.0), (38.9, 39.4), (36.0, 39.3))
PAD_DECK = ((33.9, 37.6), (31.6, 35.2), (28.6, 34.5), (24.0, 36.6), (18.0, 38.8), (12.0, 40.2), (6.0, 40.9), (0.0, 41.1))     # the upper deck's edge
PAD_LIP = ((34.2, 38.0), (31.0, 38.8), (26.4, 41.1), (21.9, 43.4), (17.2, 45.3), (12.4, 46.7), (7.5, 47.7), (0.0, 48.2))      # the lower one's


def mirrored(right):
    """A closed outline from its right half, whose ends are on the middle."""
    return [*right, *((-x, y) for x, y in reversed(right[1:-1]))]


PAD_OUTLINE = mirrored(PAD_RIGHT + PAD_DECK)
PAD = dict(high=21.3, rake=0.07, mound=5.4, round=4.6, seam=(6.0, 0.09), lip=22.5)     # seam: the two halves' line, its height at y = 0 and its rise
DPAD = dict(at=(-51.9, -0.6), arm=12.5, half=3.9, disc=8.9, well=13.9)
KEYS = dict(y=(51.8, 11.2), x=(38.0, 0.3), b=(65.9, 0.4), a=(52.0, -10.6))
KEY = dict(r=5.75, high=2.2)
PILLS = dict(select=(-7.6, -9.4), start=(8.5, -9.3), size=(10.4, 4.3), high=1.3)
SHOULDER = dict(at=(53.4, 36.2), facing=68.0, size=(14.6, 6.6), z=13.0, out=1.5)
# The glossy plate under the logo, and the logo itself, traced from the photograph from above (public domain): units of TRACE mm from TRACE_AT.
TRACE, TRACE_AT = 165.0 / 1827 / 4, (902.0, -1520.0)
PLATE = ((20, 310), (50, 240), (100, 195), (350, 100), (600, 45), (900, 12), (1200, 30), (1450, 90), (1700, 180), (1770, 240), (1797, 300), (1785, 400), (1700, 760),
         (1640, 825), (1570, 845), (1450, 820), (1200, 765), (950, 747), (700, 765), (450, 815), (300, 850), (230, 848), (160, 800), (110, 700), (60, 470))
BALL = dict(at=(250.0, 483.0), r=117.0, tail=((358, 500), (350, 545), (354, 585), (322, 578), (290, 588)), shine=(306, 411, 15, 21),
            drops=(((310, 296), (328, 308), (329, 330), (318, 350), (302, 356), (290, 342), (290, 318), (298, 300)),
                   ((365, 306), (390, 312), (399, 338), (386, 361), (357, 379), (341, 391), (330, 372), (331, 336), (345, 315)),
                   ((382, 378), (399, 386), (405, 402), (399, 418), (382, 426), (367, 418), (360, 402), (367, 386))))
WORD = (((410, 585), (440, 540), (480, 480), (530, 415), (590, 355), (640, 325), (690, 309), (730, 312), (770, 335), (795, 365), (806, 400), (806, 480), (800, 575),
         (738, 577), (728, 565), (735, 500), (738, 440), (735, 410), (722, 408), (690, 430), (650, 475), (620, 520), (600, 560), (585, 584)),
        ((632, 536), (650, 510), (672, 503), (715, 505), (723, 515), (715, 534)),
        ((790, 325), (840, 325), (875, 340), (880, 350), (850, 378), (820, 392), (815, 380), (808, 355)),
        ((1090, 380), (1060, 362), (1015, 346), (960, 342), (910, 350), (870, 370), (838, 405), (825, 450), (830, 495), (855, 530), (895, 555), (945, 566), (1000, 564),
         (1050, 550), (1083, 525), (1085, 505), (1068, 490), (1040, 497), (1000, 500), (970, 490), (957, 465), (965, 435), (990, 415), (1030, 408), (1065, 412), (1087, 404)),
        ((1402, 335), (1340, 338), (1290, 345), (1240, 337), (1190, 340), (1145, 360), (1105, 400), (1088, 450), (1090, 495), (1110, 530), (1145, 553), (1190, 560),
         (1235, 550), (1270, 540), (1300, 548), (1340, 553), (1368, 530), (1372, 500), (1385, 430)),
        ((1440, 333), (1520, 332), (1535, 340), (1560, 330), (1600, 328), (1645, 340), (1675, 370), (1685, 410), (1675, 470), (1650, 546), (1565, 551), (1585, 480),
         (1592, 420), (1585, 395), (1560, 388), (1530, 390), (1505, 405), (1490, 450), (1475, 510), (1462, 549), (1378, 551), (1395, 490), (1420, 420)))
WORD_HOLE = ((1285, 390), (1250, 390), (1222, 415), (1206, 450), (1205, 480), (1225, 498), (1255, 497), (1272, 480), (1283, 440), (1292, 405))      # the second a's
# The console's own logo, moulded into the slope: the ball in a ring, the word under it.
LOGO = dict(ring=(49.9, 25.7, 16.2), ball=(49.7, 26.3, 7.7), word=(40.2, 60.3, 12.6))     # the word: its ends and its foot

# ---- The card --------------------------------------------------------------------------------------------------------------------
YAW, PITCH = -19.0, 42.0                                    # its turn (its right side to the viewer) and tip
PAD_AT, PAD_TURN = (8.0, -89.0), -5.0                       # the controller's middle as the card shows it, x and y after YAW, and its turn there
CORD_R = 2.15
CORD = ((-48.5, -43.0, 8.0), (-45.5, -50.0, 3.4), (-35.0, -52.0, 2.4), (-24.0, -42.0, 2.4), (-14.0, -26.0, 2.8), (-1.0, -17.5, 6.0))    # as the card shows it


def between(points, t):
    """A line through (t, value) points, at t, its ends carried on level; the points' t may run down."""
    points = sorted(points)
    if t <= points[0][0]:
        return points[0][1]
    for (a, one), (b, two) in zip(points, points[1:]):
        if t <= b:
            return one + (two - one) * (t - a) / (b - a)
    return points[-1][1]


def bow(x):
    """How far back the front is at x, from its middle."""
    return 2.8 * (x / 70.0) ** 2


def top(y):
    """The height of the body's top at y."""
    if y >= CREASE + 4.0:
        return LEVEL - 2.4 * ((y - CREASE - 4.0) / 180.0) ** 2
    if y <= CREASE - 4.0:
        return LEVEL - FALL * (CREASE - y)
    return LEVEL - FALL * (CREASE + 4.0 - y) ** 2 / 16.0


def arch(x):
    """The housing's height over the body at x."""
    half = HOUSING["x"]
    r = (half * half + ARCH * ARCH) / (2 * ARCH)
    return math.sqrt(r * r - x * x) - (r - ARCH)


def valley_half():
    """Half the valley's width: where the arch comes down to its floor."""
    half, over = HOUSING["x"], VALLEY["over"]
    r = (half * half + ARCH * ARCH) / (2 * ARCH)
    return math.sqrt(r * r - (over + r - ARCH) ** 2)


MOUND = 7.0                                                 # how far its face takes to rise


def mound_foot(x):
    return -4.8 - 6.0 * min(1.2, abs(x) / 30.0) ** 2


def deck(x, y):
    """The height of the controller's top, before its edges are rounded."""
    foot = mound_foot(x)                                    # the mound under the plate starts on an arc over SELECT and START
    rise, side = (min(1.0, max(0.0, t)) for t in ((y - foot) / MOUND, (44.0 - abs(x)) / 27.0))
    smooth = [t * t * (3 - 2 * t) for t in (rise, side)]
    return PAD["high"] + PAD["rake"] * y + PAD["mound"] * smooth[0] * smooth[1]


def traced(points):
    """Traced points in the controller's frame."""
    return [((u - TRACE_AT[0]) * TRACE, (-v - TRACE_AT[1]) * TRACE) for u, v in points]


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


# The light baked into the plastic: ambient, then lamps (towards it, power, sharpness). In the photographs the front is two thirds as bright as the
# top, the sides three quarters, and the edges that face the lamp over the camera are the brightest.
AMBIENT = 0.40
LAMPS = (((0.0, 0.0, 1.0), 0.13, 1.0), ((0.0, -0.36, 0.93), 0.32, 18.0), ((-0.55, -0.35, 0.75), 0.12, 3.0), ((0.0, -1.0, 0.0), 0.28, 2.0), ((1.0, 0.0, 0.0), 0.24, 2.0))


def lit(n):
    """How much of its colour plastic shows where it faces n, one of the set's own directions."""
    return min(1.0, AMBIENT + sum(power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp for lamp, power, sharp in LAMPS))


def cast(n):
    """The tint that takes the launcher's lights' own colours back out of grey plastic: warm on what faces forwards or right, blue from above
    and from the left."""
    ahead, up, down, left, right = max(0.0, -n[1]), max(0.0, n[2]), max(0.0, -n[2]), max(0.0, -n[0]), max(0.0, n[0])
    return 1.0 - 0.27 * ahead * (1.0 - up) - 0.45 * down - 0.08 * right, 1.0, 1.0 - 0.08 * up - 0.13 * ahead - 0.08 * left


COLOURS = dict(case="#68696C", inside="#3C3D3F", dark="#121213", gap="#2A2B2C", under="#4A4B4D", flap="#606265", ramp="#6E6F72", black="#1B1B1D", pin="#B9B6A8",
               window="#7E7F81", pad="#606163", plate="#58595C", well="#3A3B3D", lavender="#8F87C9", lavender_dark="#857DBE", pad_seam="#414244", red="#B3252D", yellow="#F2BE1B", green="#3DA768", blue="#2B4FA3",
               rubber="#252527", cart="#4D5257", cart_face="#40535A", well_wall="#5C5D60", slot="#17191B", metal="#B5B6B8", jack_red="#B02A3A", jack_white="#DDDDD8", jack_yellow="#D9B52C", cord="#232325", plug="#2C2C2E")
WHITE = "#EDEEEF"

ATLAS = 2048
MARGIN = 12                                                 # the pixels each region's edges are carried out round it
VIEWS = dict(top=(-98.0, 98.0, -4.0, 230.0), front=(-72.0, 72.0, 0.0, 48.0), back=(-12.0, 90.0, 0.0, 31.0), side=(110.0, 214.0, 0.0, 49.0), pad=(-84.0, 84.0, -33.0, 50.0),
             face=(-59.3, 59.3, 0.0, 89.7), wall=(0.0, 4.0, -1.0, 61.0))     # each region's millimetres: x0, x1, y0, y1; the back's x is as it's looked at
REGIONS = dict(top=(16, 16, 1152, 1404), pad=(16, 1452, 1008, 498), front=(1200, 16, 792, 264), back=(1200, 312, 714, 217), side=(1200, 560, 520, 245),
               face=(1200, 836, 498, 377), wall=(1752, 560, 32, 496))
SWATCHES = {name: (1844 + 44 * (k % 5), 580 + 44 * (k // 5)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
