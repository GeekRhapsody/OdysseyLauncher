"""The ST-V's card, Sega's Astro City cabinet running the board: the measurements and the clip's timing, shared by stv_print.py (the printing and the still
screen), stv_screens.py and stv_video.py (the screen's video) and stv.py (the model). Plain Python: Blender's Python imports it too.

The ST-V, the Titan Video Game System, is Sega's arcade board of 1994 to 1998, a Saturn with its games on cartridges. It plugs into any cabinet wired to the
JAMMA standard, and Sega's own of those years were the Astro City of 1993, the New Astro City of 1995 in the same body, and the two-sided Versus City. This is
the first of them, the best known: Famitsu counts about 50,000 in Japan's arcades. Width, depth and height (750 x 905 x 1445 mm) and the side and the plan are
from the drawing on Sega's flyer; the two photographs on its flyers and two owners' (Wikimedia Commons), solved together, gave the rest (they agree to 2 to 4
pixels).

Millimetres: x from the cabinet's middle (to the right), y back from the control panel's front, z up from the floor. The body and the head on it are stacks
of plans, half_plan(z) and head_plan(z) at each height; the monitor's front and the sign are drawn in their slopes' own frames (x across, s up the slope from
its foot), and the control panel in its own (x across, v back along it, out of it).

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed
from atomiswave_layout import eased
from model3_layout import along, up

ATLAS = 2048

# ---- The body: its plan at each height -----------------------------------------------------------------------------------------

SIDE = 373.0                                   # half its width
LOW, NECK, HIGH = 32.0, 1242.0, 1448.0         # its foot, where the head sits on it, and the head's top
MONITOR = ((298.0, 679.0), (611.0, 1221.0))    # the black front's foot and its top, (y, z), at its sides
LONG = math.dist(*MONITOR)
BOW = 18.0                                     # how far its sides bow out of that line
FACE = [(245.0, LOW), (245.0, 560.0), (250.0, 640.0), (262.0, 662.0)] + [up(MONITOR, LONG * k / 8, 4 * BOW * (k / 8) * (1 - k / 8)) for k in range(9)] + [(622.0, NECK)]
BULGE = [(0.0, 600.0), (12.0, 679.0), (26.0, 860.0), (26.0, 1050.0), (22.0, NECK)]          # how much further out its middle is
SEAM = [(367.0, LOW), (367.0, 608.0), (388.0, 620.0), (690.0, NECK)]                        # where the moulded front ends and the side's strip starts
SWEEP = [(0.0, LOW), (0.0, 600.0), (60.0, 645.0), (34.0, 690.0), (8.0, 760.0), (0.0, 820.0), (0.0, NECK)]      # and how much further forward it runs by the panel
STRIP = [(476.0, LOW), (476.0, 608.0), (735.0, 1120.0), (780.0, 1200.0), (782.0, NECK)]     # and where the strip ends
STEP = [(6.0, LOW), (6.0, 596.0), (26.0, 650.0), (26.0, 1070.0), (3.0, 1126.0), (3.0, NECK)]      # how far in the body behind it is
REAR = [(815.0, LOW), (815.0, 500.0), (835.0, 590.0), (884.0, 660.0), (903.0, 730.0), (903.0, 950.0), (851.0, 1130.0), (822.0, NECK)]
CORNER = [((320.0, 346.0, 365.0), LOW), ((320.0, 346.0, 365.0), 600.0), ((322.0, 343.0, 358.0), 680.0), ((322.0, 343.0, 358.0), NECK)]      # the front's corner
STATIONS = [LOW, 150.0, 270.0, 390.0, 500.0, 545.0, 590.0, 608.0, 625.0, 640.0, 662.0, 679.0, 730.0, 790.0, 850.0, 905.0, 950.0, 1010.0, 1070.0, 1126.0, 1170.0, 1221.0, NECK]


def corner(z):
    for (a, z0), (b, z1) in zip(CORNER, CORNER[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return [p + (q - p) * t for p, q in zip(a, b)]
    return list(CORNER[-1][0])


def bulge(x, z):
    """How much further out the monitor's front is at x than at its sides."""
    return along(BULGE, z) * max(0.0, 1 - (x / 322.0) ** 2)


def swell(x, z):
    """And how much further out the sign is."""
    return along(SWELL, z) * max(0.0, 1 - (x / along(INNER, z)) ** 2)


def half_plan(z):
    """The body's right half at the height z, from the face's middle round to the back."""
    face, seam, rear, step = (along(path, z) for path in (FACE, SEAM, REAR, STEP))
    flat, round_, deep = corner(z)
    strip = min(along(STRIP, z), rear - 44.0)
    behind = min(strip + 54.0, rear - 40.0)
    run = seam - 24.0 - face
    sweep = along(SWEEP, z)
    return [(0.0, face - bulge(0.0, z)), (130.0, face - bulge(130.0, z)), (236.0, face - bulge(236.0, z)), (flat, face), (round_, face + min(11.0, run * 0.12)), (deep, face + min(46.0, run * 0.46)), (SIDE - 4.0, max(seam - 24.0 - sweep, face + min(46.0, run * 0.46) + 4.0)),
            (SIDE, seam), (SIDE, strip), (SIDE - step, behind), (344.0, max(rear - 72.0, behind + 4.0)), (306.0, max(rear - 5.0, behind + 20.0))]


# ---- The head: the black sign that bows out of it, the green strip deep under its hood -----------------------------------------------

SIGN = ((639.0, 1252.0), (703.0, 1357.0))      # the sign's foot and its top, (y, z), at its sides
LAMP = ((714.0, 1373.0), (717.0, 1410.0))      # and the green strip's
WITHIN = [(622.0, NECK), (637.0, 1251.0), SIGN[0], SIGN[1], (705.0, 1369.0), (714.0, 1370.0), LAMP[0], LAMP[1], (673.0, 1412.0), (674.0, 1428.0), (682.0, 1441.0), (698.0, HIGH)]      # what's within the cheeks
SWELL = [(40.0, NECK), (40.0, 1252.0), (30.0, 1357.0), (26.0, 1369.0), (0.0, 1370.0), (0.0, HIGH)]      # and how far its middle bows out
CHEEK = [(634.0, NECK), (640.0, 1256.0), (656.0, 1292.0), (666.0, 1330.0), (670.0, 1410.0), (673.0, 1428.0), (681.0, 1441.0), (697.0, HIGH)]      # the front of its cheeks and of the hood
INNER = [(310.0, NECK), (308.0, 1252.0), (281.0, 1357.0), (279.0, 1369.0), (274.0, 1370.0), (274.0, 1412.0), (244.0, HIGH)]      # where the cheeks start
OUTER = [(377.0, NECK), (376.0, 1252.0), (338.0, 1340.0), (310.0, 1408.0), (295.0, 1434.0), (270.0, HIGH)]      # half the head's width
BEHIND = [(824.0, NECK), (822.0, 1252.0), (775.0, HIGH)]                                                     # its back
HEAD_STATIONS = [NECK + 0.5, 1252.0, 1274.0, 1292.0, 1311.0, 1330.0, 1357.0, 1369.0, 1370.0, 1373.0, 1391.0, 1410.0, 1412.0, 1428.0, 1434.0, 1441.0, HIGH]


def head_plan(z):
    """The head's right half at the height z, from the sign's middle round to the back."""
    within, cheek, inner, outer, rear = (along(path, z) for path in (WITHIN, CHEEK, INNER, OUTER, BEHIND))
    lip = min(inner + 12.0, outer - 12.0)
    wide = outer - lip
    return [(x, within - swell(x, z)) for x in (0.0, inner * 0.42, inner * 0.75)] + [(inner, within), (lip, min(cheek, within)), (lip + wide * 0.56, cheek + 8.0),
            (lip + wide * 0.86, cheek + 32.0), (outer, min(cheek + 80.0, rear - 48.0)), (outer, rear - 40.0), (outer - 22.0, rear)]


OPENING = dict(x=284.0, s=(106.0, 538.0), deep=24.0)                 # the hole in the monitor's front, its sides running in to the tube
SCREEN = dict(tube=(560.0, 422.0), bulge=30.0, s=322.0, depth=3.0)
KICK = [(246.0, 34.0), (246.0, 9.0), (200.0, 4.0), (200.0, 0.0), (322.0, 0.0), (322.0, 34.0)]      # the bent steel plate under the front: (y, z)
KICK_HALF = 312.0
WHEELS = [(268.0, 796.0)]                      # the castors, behind

# ---- The control panel, in its own frame: (x, v) ---------------------------------------------------------------------------------

SLOPE = math.atan(0.09)                        # its lean
PANEL_Z = 633.0                                # its top's height at its front edge
TOP = 0.0                                      # its top, in its own frame (the kit's name)
PANEL_RINGS = [(-68.0, 12.0), (-62.0, 4.0), (-52.0, 0.5), (-34.0, 0.0), (-14.0, 0.5), (-5.0, 5.0), (0.0, 14.0)]      # how far under its top, and how far inside its outline
EDGE = [(0.0, 0.0), (120.0, 2.0), (230.0, 8.0), (300.0, 15.0), (336.0, 27.0), (354.0, 52.0), (361.0, 100.0), (369.0, 200.0), (374.0, 300.0)]
APRON = [(60.0, 568.0), (262.0, 575.0), (262.0, 528.0), (246.0, 530.0), (232.0, 543.0), (200.0, 553.0), (120.0, 561.0)]      # the moulding that runs out under it: (y, z)
APRON_HALF = 318.0
GUSSET = [(60.0, 568.0), (350.0, 575.0), (350.0, 400.0), (341.0, 420.0), (333.0, 458.0), (319.0, 492.0), (296.0, 518.0), (262.0, 536.0), (200.0, 550.0), (120.0, 560.0)]      # which comes down in a curve at its
# ends, into the body's corners
GUSSETS = (318.0, 348.0)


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


OVERLAY = eased([(-318, 166), (318, 166), (319, 120), (318, 78), (308, 58), (288, 48), (188, 37), (0, 33), (-188, 37), (-288, 48), (-308, 58), (-318, 78), (-319, 120)], True, 1)
CENTRE = [(-36, 129), (36, 129), (70, 36), (0, 34), (-70, 36)]      # the plate with the START buttons
STICKS = dict(p1=(-222.0, 97.0), p2=(122.0, 97.0), washer=19.0, shaft=5.0, ball=17.5, high=50.0, pivot=30.0)
BUTTONS = dict(p1=[(-155.0, 112.0), (-121.0, 126.0), (-86.0, 120.0)], p2=[(188.0, 112.0), (221.0, 128.0), (257.0, 126.0)], start=[(-17.0, 99.0), (17.0, 99.0)], rim=17.0, cap=12.4, start_rim=14.5,
               start_cap=10.4, high=8.0)
SCREWS = [(0.0, 158.0), (0.0, 42.0), (-310.0, 160.0), (310.0, 160.0), (-308.0, 72.0), (308.0, 72.0)]
CARD = (-318.0, 190.0, 172.0, 248.0)           # the instruction space behind, between its two clips
COIN = dict(plate=(224.0, 246.0, 176.0, 226.0), high=6.0, at=(235.0, 201.0), slot=(3.4, 30.0), money=34.0)     # a 100 yen coin is 22.6 mm across, and is
# drawn half as large again, to be seen
STICKER = (250.0, 326.0, 177.0, 225.0)

# ---- The doors ---------------------------------------------------------------------------------------------------------------------

DOORS = [(-301.0, 17.0, 62.0, 503.0, 12.0), (98.0, 292.0, 318.0, 503.0, 10.0), (46.0, 284.0, 66.0, 300.0, 5.0)]      # x0, x1, z0, z1, corner radius
COIN_BOX = (36.0, 294.0, 56.0, 310.0)          # the frame round the last one
LOCKS = [(-141.0, 468.0), (125.0, 408.0), (80.0, 180.0)]
RETURN = (195.0, 231.0, 321.0, 358.0)          # the coin return: x0, x1, z0, z1

# ---- The side art: places are (behind the strip's front edge, z), the same on both sides -----------------------------------------------

BARS = [(606.0, 612.0, 9.0), (619.0, 625.0, 12.0), (632.0, 638.0, 14.0)]      # the three at its foot: z at the front, z there again, how far behind the edge they start
STRIPE = [(13.0, 642.0), (39.0, 642.0), (38.0, 1078.0), (62.0, 1078.0), (66.0, 1110.0), (62.0, 1192.0), (22.0, 1192.0), (16.0, 1120.0), (12.0, 1060.0), (9.0, 900.0)]
WORD = (650.0, 940.0)                          # the cabinet's name beside it: from this height to this
LETTERS = (48.0, 78.0)                         # and how far behind the edge its letters' heads and feet are


def edge(z):
    """The y of the strip's front edge at the height z."""
    return along(SEAM, z)


# ---- The print ---------------------------------------------------------------------------------------------------------------------

COLOURS = dict(white=(221, 222, 219), side=(198, 199, 197), flank=(208, 209, 206), well=(13, 13, 15), rubber=(28, 28, 30), steel=(132, 134, 138), money=(176, 176, 172), slot=(30, 30, 33), black=(20, 20, 23),
               green=(52, 168, 74), greenrim=(34, 130, 54), pink=(240, 84, 140), pinkrim=(204, 58, 110), yellow=(246, 190, 36), yellowrim=(206, 148, 16))
REGIONS = dict(side_right=(4, 4, 484, 1236), side_left=(494, 4, 484, 1236), panel=(984, 4, 1060, 366), sign=(984, 376, 1000, 212), strip=(984, 594, 900, 62), front=(984, 662, 720, 686),
               doors=(4, 1246, 720, 560), back=(984, 1354, 390, 690))
# Wider than the faces they're for, so that what's beside them in the print doesn't show along an edge when the launcher shrinks it
VIEWS = dict(side_right=(356.0, 836.0, 24.0, 1250.0), side_left=(-836.0, -356.0, 24.0, 1250.0), panel=(-382.0, 382.0, -2.0, 262.0), sign=(-320.0, 320.0, -6.0, 129.7), strip=(-286.0, 286.0, -1.0, 38.4),
             front=(-345.0, 345.0, -14.0, 643.0), doors=(-360.0, 360.0, 26.0, 586.0), back=(-392.0, 392.0, 28.0, 1452.0))
SWATCH_AT = (8, 1830)                                                 # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows --------------------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (320, 224)                             # what the board drew
SCREEN_PX = (640, 480)                         # the video's frame, the tube's 4:3
COIN_SHOWN, COIN_IN = (20, 28), (34, 48)       # the coin comes up over its slot, then drops in
CREDIT = 49
START = 72                                     # START goes down
PLAY = (78, 334)                               # the game, from the flash after START
TITLE = (334, 354)                             # back to the title
READY = (82, 106)                              # the round's words
# The player's pairs of jewels: when each comes in and lands, each step across (when, which way) and each turn, by the first button or, back, by the second
PAIRS = [dict(at=106, lands=128, steps=[(111, 1), (116, 1)], turns=[121], back=False), dict(at=132, lands=154, steps=[(137, -1), (142, -1)], turns=[147], back=False),
         dict(at=158, lands=180, steps=[(163, 1)], turns=[168, 173], back=True), dict(at=184, lands=206, steps=[(189, -1), (194, -1)], turns=[], back=False)]
DROPS = 6                                      # how long before a pair lands the stick is pulled to hurry it down


def taps(k):
    """The frames the k-th button goes down: the first turns a pair one way, the second the other."""
    return [f for pair in PAIRS if pair["back"] == bool(k) for f in pair["turns"]]


def stick(f):
    """Where the 1P stick is at frame f: (across, towards the player), each -1 to 1. The falling pair follows it."""
    across = [(PLAY[0], 0.0)]
    pull = [(PLAY[0], 0.0)]
    for pair in PAIRS:
        for at, way in pair["steps"]:
            across += [(at - 2, 0.0), (at, float(way)), (at + 1, float(way)), (at + 3, 0.0)]
        pull += [(pair["lands"] - DROPS - 2, 0.0), (pair["lands"] - DROPS, 1.0), (pair["lands"] - 1, 1.0), (pair["lands"] + 1, 0.0)]
    return keyed(across, f), keyed(pull, f)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
