"""Model 3's card, Sega's Blast City cabinet running the board: the measurements and the clip's timing, shared by model3_print.py (the printing and
the still screen), model3_game.py and model3_video.py (the screen's video) and model3.py (the model). Plain Python: Blender's Python imports it too.

Model 3 is Sega's arcade board of 1996. Sega brought the Blast City out with its first game, Virtua Fighter 3, and the cabinet's own side art says
what it's for: "MODEL 3 with: 29inch 3-mode scan display and 3-way speaker system." Width, depth and height (760 x 939 x 1643 mm) are the Hard*Candy
wiki's; seven photographs solved together gave the rest (both sides, three owners' fronts and two corner views; they agree to 1 to 3 pixels), and a
seller's photograph the back.

Millimetres: x from the cabinet's middle (to the right), y back from the control panel's front, z up from the floor. The body is a stack of plans,
half_plan(z) at each height; the monitor's front and the billboard are in their slopes' own frames: x across, s up the slope from its foot.

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed, smooth

ATLAS = 2048


def along(path, z):
    """The y of a side outline [(y, z), ...], rising, at the height z."""
    for (y0, z0), (y1, z1) in zip(path, path[1:]):
        if z <= z1:
            return y0 + (y1 - y0) * max(0.0, z - z0) / (z1 - z0)
    return path[-1][0]


# ---- The body: its plan at each height -----------------------------------------------------------------------------------

SIDE = 379.0                                   # half its width
TOP_HALF = 276.0                               # and half its top's: the sides lean in from LEAN up
LEAN = (1262.0, 1318.0)                        # the bend, which is rounded
HIGH = 1643.0
FRONT = [(232.0, 20.0), (239.0, 655.0), (246.0, 685.0), (579.0, 1288.0), (592.0, 1318.0), (589.0, 1352.0), (531.0, HIGH)]     # the sides' front edge
MONITOR = ((282.0, 684.0), (587.0, 1244.0))    # the monitor's black front: its foot and its top, (y, z)
BOARD = ((617.0, 1298.0), (553.0, 1641.0))     # the billboard: its foot and its top
DOOR = 271.0                                   # the doors' front
FACE = [(DOOR, 20.0), (DOOR, 640.0), MONITOR[0], MONITOR[1], BOARD[0], BOARD[1]]           # what lies between the sides' front edges
BACK = [(527.0, 20.0), (527.0, 575.0), (864.0, 1248.0), (633.0, HIGH)]                     # the sides' back edge
CREASE = [(125.0, 20.0), (125.0, 672.0), (105.0, 1319.0), (70.0, 1450.0), (35.0, HIGH)]    # how far behind the front edge the sides start to turn in
TURN = 5.0                                     # and by how much
STATIONS = [20.0, 200.0, 400.0, 580.0, 655.0, 670.0, 684.0, 760.0, 840.0, 920.0, 1000.0, 1080.0, 1160.0, 1244.0, 1262.0, 1276.0, 1288.0, 1298.0,
            1308.0, 1318.0, 1335.0, 1352.0, 1400.0, 1460.0, 1520.0, 1580.0, HIGH]


def half_width(z):
    a, b = LEAN
    middle = (a + b) / 2
    run = (z - a) ** 2 / (2 * (b - a)) if a < z < b else max(0.0, z - middle)
    return SIDE - (SIDE - TOP_HALF) * run / (HIGH - middle)


def board_half(s):
    """Half the billboard's width, s up from its foot: its sides bow out a little."""
    t = s / 348.0
    return 317.0 + (247.0 - 317.0) * t + 5.0 * 4 * t * (1 - t)


def face_half(z):
    """Half the width of what lies between the sides: the doors, the monitor's front, the billboard."""
    if z <= 640.0:
        return 325.0
    if z <= BOARD[0][1]:
        return 320.0 if z < MONITOR[1][1] else 318.5
    return board_half((z - BOARD[0][1]) / (BOARD[1][1] - BOARD[0][1]) * 348.0)


def half_plan(z):
    """The body's right half at the height z, from the face's edge round to the back."""
    wide, front = half_width(z), along(FRONT, z)
    nose = wide - TURN
    return [(face_half(z), along(FACE, z)), (nose - 11.0, front + 1.5), (nose - 3.0, front), (nose, front + 9.0), (wide, front + along(CREASE, z)), (wide, along(BACK, z))]


def up(slope, s, out=0.0):
    """The point (y, z) s up a slope and out of it, towards the player."""
    (y0, z0), (y1, z1) = slope
    n = math.hypot(y1 - y0, z1 - z0)
    dy, dz = (y1 - y0) / n, (z1 - z0) / n
    return y0 + dy * s - dz * out, z0 + dz * s + dy * out


def lean(slope):
    """A slope's lean, in degrees back from upright."""
    (y0, z0), (y1, z1) = slope
    return math.degrees(math.atan2(y1 - y0, z1 - z0))


OPENING = dict(x=292.0, s=(102.0, 541.0), deep=36.0)                 # the hole in the monitor's front, its sides running in to the tube
SCREEN = dict(tube=(562.0, 421.0), bulge=13.0, s=321.5, depth=34.0)
SPEAKER = [(360.0, 1061.0), (319.0, 1001.0), (319.0, 746.0), (362.0, 731.0)]     # the black grilles on the slanting sides of the front: (x, z). They stop 6 mm
# short of the monitor on the real one, a white line that would break up in the grid

LABEL = (215.0, 665.0)                         # the red label's corner under the monitor: (x, z)

# ---- The cover over the monitor's back and the box behind the doors ------------------------------------------------------

REAR = [(806.0, 45.0), (806.0, 500.0), (934.0, 772.0), (940.0, 1116.0), (870.0, 1248.0)]                                  # its back, (y, z)
REAR_STATIONS = [45.0, 250.0, 440.0, 500.0, 560.0, 640.0, 740.0, 772.0, 810.0, 920.0, 1030.0, 1100.0, 1130.0, 1160.0, 1200.0, 1248.0]


def rear_half(z):
    """The cover's right half at the height z: its slanting edge beside the sides, its flank, its rounded corner and its back."""
    at, back = along(BACK, z) - 4.0, along(REAR, z)
    k = min(1.0, (back - at) / 125.0)
    wide = 373.0 - 48.0 * k
    return [(373.0, at), (wide, at + 58.0 * k), (wide, back - 30.0 * k), (wide - 9.0 * k, back - 9.0 * k), (wide - 30.0 * k, back)]


# ---- The control panel: its top is level, TOP up; (x, y) -----------------------------------------------------------------

TOP = 662.0
PANEL_RINGS = [(580.0, 15.0), (602.0, 13.0), (614.0, 4.0), (620.0, 1.0), (630.0, 0.0), (649.0, 0.0), (658.0, 4.0), (TOP, 13.0)]                # z, inset


def panel_outline(inset):
    """The control panel's outline, inset all round but at its back: anticlockwise from above, from its back left."""
    w, r = 353.0 - inset, 44.0 - inset * 0.5
    corner = [(w - r + r * math.sin(a), 20.0 + inset + r - r * math.cos(a)) for a in (math.radians(18 * k) for k in range(1, 6))]
    right = [(0.0, inset), (150.0, 1.0 + inset), (292.0, 15.0 + inset)] + corner + [(371.0 - inset, 200.0), (371.0 - inset, 300.0)]
    return [(-x, y) for x, y in reversed(right[1:])] + right


OVERLAY = [(-318.0, 168.0), (-320.0, 80.0), (-314.0, 62.0), (-298.0, 53.0), (-150.0, 41.0), (150.0, 41.0), (298.0, 53.0), (314.0, 62.0), (320.0, 80.0), (318.0, 168.0)]
SCREWS = [(-313.0, 163.0), (-3.0, 163.0), (313.0, 163.0), (-314.0, 76.0), (314.0, 76.0), (-3.0, 46.0)]
STICKS = dict(p1=(-223.0, 102.0), p2=(123.0, 102.0), washer=18.0, shaft=5.0, ball=17.5, high=52.0, pivot=30.0)
BUTTONS = dict(p1=[(-157.0, 128.0), (-123.0, 142.0), (-88.0, 135.0), (-163.0, 90.0), (-130.0, 103.0), (-95.0, 96.0)],
               p2=[(184.0, 120.0), (218.0, 142.0), (253.0, 142.0), (185.0, 84.0), (219.0, 103.0), (254.0, 103.0)],
               start=[(-19.5, 110.0), (14.5, 110.0)], rim=16.5, cap=12.0, start_rim=14.0, start_cap=10.0, high=8.0)
CARD = dict(x=(-318.0, 203.0), y=(171.0, 250.0), clip=(16.0, 20.0))   # the instruction card under its glass, and the frame at its ends
COIN = dict(plate=(212.0, 233.0, 216.0, 268.0), high=3.0, at=(222.5, 242.0), slot=(4.4, 30.0), money=34.0)     # a 100 yen coin is 22.6 mm across, and is
# drawn half as large again, to be seen
STICKER = (210.0, 241.0, 178.0, 211.0)                                # INSERT COIN, 100 yen

# ---- The doors, the kick plate and what it stands on ---------------------------------------------------------------------

DOORS = [(-302.0, 9.0, 62.0, 534.0, 9.0), (99.0, 300.0, 338.0, 534.0, 9.0), (102.0, 300.0, 66.0, 324.0, 11.0)]      # x0, x1, z0, z1, corner radius
COIN_BOX = (92.0, 315.0, 50.0, 332.0)         # the frame round the lower one
LOCKS = [(128.0, 434.0), (150.0, 192.0)]
RETURN = (200.0, 237.0, 349.0, 381.0)         # the coin return: x0, x1, z0, z1
KICK = dict(x=321.0, outline=[(DOOR + 2.0, 50.0), (264.0, 50.0), (258.0, 15.0), (222.0, 3.0), (222.0, 0.0), (DOOR + 2.0, 0.0)])
FEET = [(352.0, 255.0), (352.0, 500.0), (290.0, 760.0)]

# ---- The side art: along the letters' foot from the B's point, and up the letters, which is towards the front --------------

ART = dict(right=((421.0, 585.0), (754.0, 1272.0)), left=((749.0, 1257.0), (415.0, 580.0)))      # (y, z): the B's point, and the Y's
ART_LONG = 762.0                              # between the two
# The stickers' outlines, a little outside the art; the flame's wide end is at the foot, so the left side's is the right's turned end for end
FLAME = [(3.9, 48.4), (28.7, 51.6), (73.8, 55.6), (141.5, 57.2), (231.6, 54.6), (321.8, 49.6), (411.9, 43.1), (479.4, 36.7), (547.0, 28.2), (614.5, 17.3), (682.0, 7.6)]
LETTERS_FOOT = [(768.0, 2.0), (718.0, -40.0), (716.0, -56.0), (734.0, -84.0), (220.0, -80.0), (174.0, -79.0), (122.0, -79.0), (118.0, -63.0), (18.0, -64.0), (14.0, -34.0), (-16.0, -2.0), (-15.0, 12.0)]
SWOOSH = [(-108.0, 100.5), (-48.0, 105.0), (20.0, 107.0), (87.0, 106.6), (155.0, 101.8), (222.0, 95.5), (254.0, 92.2), (177.0, 93.0), (110.0, 91.0), (42.0, 89.9), (-14.0, 87.3),
          (-41.0, 83.1)]


def turned(points, side):
    """A piece of the flame on a side: on the left it runs the other way along the letters."""
    return points if side == "right" else [(ART_LONG - 8.0 - u, v) for u, v in reversed(points)]


def art_frame(side):
    """The side art's frame on a side: its origin (y, z), the letters' direction and the way up them."""
    (y0, z0), (y1, z1) = ART[side]
    n = math.hypot(y1 - y0, z1 - z0)
    dy, dz = (y1 - y0) / n, (z1 - z0) / n
    return (y0, z0), (dy, dz), (-abs(dz), abs(dy))

# ---- The print -----------------------------------------------------------------------------------------------------------

COLOURS = dict(white=(221, 222, 217), side=(197, 198, 194), well=(14, 14, 17), grille=(15, 15, 17), rubber=(28, 28, 30), steel=(140, 142, 146),
               kick=(128, 130, 134), box=(188, 189, 186), green=(24, 190, 96), greenrim=(14, 146, 70), pink=(250, 104, 152), pinkrim=(214, 66, 116),
               yellow=(246, 204, 30), yellowrim=(208, 162, 14), money=(176, 176, 172))
# A region's view: its left, right, foot and top edges, in its face's own millimetres
REGIONS = dict(art_right=(4, 4, 2040, 400), art_left=(4, 410, 2040, 400), billboard=(4, 816, 1200, 616), panel=(4, 1438, 1240, 476), doors=(1212, 816, 640, 604),
               monitor=(1252, 1434, 480, 480), label=(700, 1926, 246, 44), back=(1740, 1434, 300, 480))
VIEWS = dict(art_right=(-114.0, 772.0, -87.0, 110.0), art_left=(-12.0, 874.0, -87.0, 110.0), billboard=(-340.0, 340.0, -2.0, 348.0), panel=(-380.0, 380.0, -8.0, 284.0),
             doors=(-330.0, 330.0, 15.0, 637.0), monitor=(-322.0, 322.0, -4.0, 642.0), label=(0.0, 82.0, 0.0, 14.5), back=(-385.0, 385.0, 20.0, 1645.0))
SWATCH_AT = (8, 1924)                                                 # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows -----------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
SCREEN_PX = (496, 384)                         # what Model 3 drew
COIN_SHOWN, COIN_IN = (20, 28), (34, 48)       # the coin comes up over its slot, then drops in
CREDIT = 49
START = 72                                     # START goes down
PLAY = (78, 332)                               # the game, from the flash after START
TITLE = (332, 352)                             # back to the title
READY, GO = (84, 106), (106, 122)              # the round's words
# The fight, on the 1P stick and three buttons: the player's fighter answers each
PUNCHES = [130, 138, 218, 226]
KICKS = [148, 196, 236, 262]
GUARD = (168, 182)
LEANS = [(112, 0.0), (117, 1.0), (126, 1.0), (130, 0.0), (154, 0.0), (158, -1.0), (164, -1.0), (168, 0.0), (202, 0.0), (206, 1.0), (214, 1.0), (218, 0.0), (250, 0.0),
         (254, 0.8), (262, 0.8), (268, 0.0)]
PULLS = [(184, 0.0), (188, 1.0), (198, 1.0), (202, 0.0), (249, 0.0), (253, -1.0), (260, -1.0), (265, 0.0)]
OVER = 276                                     # the other fighter is down


def stick(f):
    """Where the 1P stick is at frame f: (across, towards the player), each -1 to 1. The game's fighter follows it."""
    return keyed(LEANS, f), keyed(PULLS, f)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
