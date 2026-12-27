"""The Wii U card's measurements, shared by wiiu_print.py (which draws its printing), wiiu_video.py (its screen) and wiiu.py and
wiiu_pad.py (which build it). Plain Python: Blender's Python imports it too.

The black Wii U (WUP-101, the 32 GB one) standing on its right side in the two feet that came with it, as a photograph of the set on
Wikimedia Commons (Nintendo Wii U Premium Pack) shows it, and its GamePad (WUP-010) in its play stand. The console's own frame,
millimetres, is as it lies down: x from its middle (left to right), y back from its front, z up from its underside; standing() turns
it up on its side.

The console's front and back are read off two of iFixit's teardown photographs (guide 11796), square on, scaled by Nintendo's 172 mm
width. The cameras of two of Evan-Amos's corner photographs (Wikimedia Commons, Nintendo-Wii-U-Console-FL and BR) were then solved
from those points, to 1 pixel of 3700 (median), and gave the rest: the seams, the vents, the badge, and the section (SECTION), read
off both ends in both photographs, whose ends agree to about a millimetre. Nintendo's figures: 172 x 268.5 x 46.

The GamePad's frame: x from the middle of its screen (left to right as it is held), y up its face, z out of its face. Its face is off
a square photograph (Commons, Wii U Gamepad schwarz), checked in two others by solving the cameras of all three, to 1 to 2 pixels,
scaled by its 6.2-inch screen; its rim (RIM) by Nintendo's 255.4 x 133.4 mm. Two photographs of its back, solved the same way, gave
the depths: the back plate 23 mm behind the face (Nintendo's thickness), the grips 31, the ledge along the top up to 39 in the
photographs, drawn in to 36 so that with the sticks it comes to Nintendo's 41. The stand, in the same two, leans it back 20 degrees.
The console's feet are off a photograph of the set's accessories (Commons), scaled by the play stand beside them and by the 46 mm they
hold.

Two textures (ATLAS square): `print` (REGIONS: the console's faces) and `parts` (PARTS: the GamePad's face and its keys, the disc);
the screen's is its video's first frame. A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024
YAW, PITCH = -36.0, 15.0                         # degrees: its front to the viewer's left, its top tipped up

# ---- The console -------------------------------------------------------------------------------------------------------------
HALF, DEPTH, HEIGHT = 86.0, 268.5, 46.0
# Each side of the section, from the top down: how far in from the widest, and how high.
SECTION = [(11.0, 46.0), (8.6, 45.7), (6.4, 45.0), (4.5, 43.9), (3.0, 42.3), (1.9, 40.2), (1.1, 37.4), (0.5, 33.8), (0.1, 29.0), (0.0, 24.0), (0.1, 19.0), (0.4, 14.4), (1.1, 10.4),
           (2.1, 7.2), (3.4, 4.7), (5.0, 2.8), (6.9, 1.4), (9.2, 0.4), (12.0, 0.0)]
EDGE = 1.3                                       # the rounding of its front's and back's edges
SEAM = dict(front=15.4, left=-68.4, wide=0.42)   # the seam round it behind its front, and the one along its top
SLOT = dict(x=(-58.8, 69.6), z=32.5, ends=2.1, middle=3.15, deep=60.0)      # its half heights
EJECT = dict(at=(-72.6, 32.4), size=(10.4, 5.4))
POWER = dict(at=(-72.6, 11.5), r=5.2)
LIGHTS = dict(disc=(-72.4, 40.3), power=(-72.7, 18.4), r=0.75)
SYNC = dict(at=(-38.2, 11.7), r=2.9, button=1.6)
FLAP = dict(x=(-29.1, 53.4), z=(4.1, 18.7), slant=1.6)
LOGO = (60.2, 78.4, 8.9, 14.2)                   # x, x, z, z
TEXT = dict(disc=37.6, eject=27.4, power=4.0, sync=4.1)     # their heights: z
BADGE = dict(at=(-44.0, 256.3), size=(28.6, 4.9))
TOP_VENTS = dict(x=((64.6, 67.6), (68.8, 71.8)), y=(155.4, 208.6), count=4, gap=1.3, deep=5.0)
SIDE_VENTS = [dict(y=(70.3, 123.0), z=(7.3, 18.0), rows=3, columns=4), dict(y=(157.3, 210.2), z=(7.0, 33.4), rows=6, columns=4)]
SIDE_PANEL = dict(y=(64.0, 218.4), z=(4.9, 37.9))
SIDE_LINES = (19.2, 12.7)                        # the seams between the front and the side panel: z
SIDE_FEET = dict(y=(24.0, 254.0), z=19.4, size=(16.0, 8.4), out=1.8)
PADS = dict(at=[(-62.0, 34.0), (62.0, 34.0), (-62.0, 236.0), (62.0, 236.0)], size=(14.0, 4.0), high=0.8)       # under it as it lies
FEET = dict(y=(24.0, 254.0), deep=14.0, wide=37.0, edge=3.2, base=5.0, prong=24.5)     # its stand's: where along it, how far they reach

# The back, seen from behind: x across from its left as seen, z.
VENT = dict(x=(89.9, 128.2), z=(3.3, 42.3), rows=7, columns=3)
PORTS = dict(ac=(15.6, 30.0, 8.0, 18.4), av=(36.5, 60.2, 8.0, 20.3), sensor=(44.7, 52.9, 25.2, 31.2), hdmi=(67.2, 83.0, 8.7, 15.3), usb=(138.9, 151.9, 9.5, 24.9))

DISC = dict(diameter=120.0, thickness=1.2, out=132.0)

# ---- The GamePad -------------------------------------------------------------------------------------------------------------
# Its rim's right half, from the middle of its top round to the middle of its foot.
RIM = [(0.0, 66.1), (30.0, 66.1), (58.0, 66.1), (76.0, 65.9), (91.0, 65.0), (102.5, 62.8), (111.5, 58.6), (118.9, 52.4), (123.6, 44.5), (126.1, 36.3), (127.2, 25.0), (127.7, 12.0), (127.7, -4.0),
       (127.5, -18.0), (126.7, -30.0), (125.2, -38.0), (122.6, -46.2), (118.2, -53.8), (111.8, -60.0), (103.0, -64.4), (92.0, -66.6), (76.0, -67.3), (52.0, -67.4), (26.0, -67.4), (0.0, -67.4)]
RIM_Z, SHELL_Z, ROUND = -6.4, -9.6, 6.6          # where it is widest, where the glossy shell ends, its edge's rounding
PLATE, LEDGE, GRIP = -23.0, -36.0, -31.0         # the back's depths
SCREEN = dict(half=(68.65, 38.6), bezel=(71.6, 42.4), deep=0.9)
STICK = dict(at=(103.4, 36.9), bowl=12.7, hole=10.0, bowl_z=-2.8, cap=8.75, cap_z=6.0, pivot=-5.0, tilt=13.0)
DPAD = dict(at=(-94.0, 7.3), long=22.6, wide=7.3, up=2.3, well=0.7)
KEYS = dict(x=(94.6, 17.4), a=(105.2, 7.3), b=(94.6, -2.8), y=(84.0, 7.3))
KEY = dict(r=4.7, up=2.7, press=1.5)
SMALL = dict(plus=(83.9, -18.6), minus=(84.0, -31.5), home=(0.0, -53.6), tv=(53.7, -53.7), power=(66.6, -53.7))
SMALL_R = dict(plus=3.25, minus=3.25, home=4.5, tv=3.0, power=3.1)
SENSOR = dict(half=36.0, y=(51.7, 60.4), lens=3.3)
FACE_LOGO = (-69.7, -49.6, -57.4, -50.7)         # x, x, y, y
STAND = dict(half=47.0, thick=2.3, path=[(-59.8, 2.2), (-69.4, 2.2), (-69.4, -25.8), (-44.0, -25.8), (-45.6, -66.0)], notch=(9.0, 3.6), corner=(6.0, 11.0))
TRIGGER = dict(at=(102.0, 36.6), size=(21.0, 18.0))         # ZR, on the ledge's back
PAD_LIES = dict(at=(152.0, 58.0), turn=36.0, lean=20.0)
COVER = dict(half=55.0, y=(-50.0, 15.0))         # the battery's, on its back

# ---- The light in it -----------------------------------------------------------------------------------------------------------
# It is glossy black on a dark grid: it stays black, and shows its shape by what a studio's lamps leave on each face, as in the
# photographs: a soft light on its flat top, a black band where it turns down, then a bright line. The launcher draws no reflections,
# so the flat faces' light is in the printing, and the curved ones' in their vertex colours, which darken GLOSS.
GLOSS = (150, 153, 163)
# How much of GLOSS shows on the console, by the way its face turns round its section as it stands: degrees from straight up, to the
# right as seen from its front.
BANDS = [(-180.0, 0.05), (-95.0, 0.12), (-45.0, 0.08), (-14.0, 0.40), (0.0, 0.50), (12.0, 0.46), (28.0, 0.14), (42.0, 0.08), (51.0, 0.66), (61.0, 0.60), (73.0, 0.12), (90.0, 0.27), (102.0, 0.18),
         (130.0, 0.07), (180.0, 0.05)]
LAMPS = (((-0.42, 0.78, 0.46), 0.80, 26.0), ((0.88, 0.34, 0.33), 0.55, 22.0), ((0.10, 0.94, 0.32), 0.30, 12.0), ((0.0, 0.5, 0.86), 0.08, 3.0))
AMBIENT = 0.09


def along(table, x):
    """A table's value at x, its keys rising or falling."""
    if (table[0][0] - table[-1][0]) > 0:
        table = table[::-1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * max(0.0, (x - x0) / (x1 - x0))
    return table[-1][1]


def standing(x, y, z):
    """A point of the console where it stands: its right side down, its top to the right as seen from its front."""
    return z - HEIGHT / 2, y, HALF + FEET["base"] - x


def seen(n):
    """A direction on the card as the viewer sees it: to the right, up, towards the viewer."""
    a, b = math.radians(YAW), math.radians(PITCH)
    x, y = n[0] * math.cos(a) - n[1] * math.sin(a), n[0] * math.sin(a) + n[1] * math.cos(a)
    return x, y * math.sin(b) + n[2] * math.cos(b), n[2] * math.sin(b) - y * math.cos(b)


def glow(n):
    """How much of its colour a round part of the GamePad shows where it faces n, one of the card's own directions."""
    v, total = seen(n), AMBIENT
    for lamp, power, sharp in LAMPS:
        size = math.sqrt(sum(c * c for c in lamp))
        total += power * max(0.0, sum(p * q for p, q in zip(v, lamp)) / size) ** sharp
    return min(1.0, total)


def swell(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def back_z(x, y):
    """The GamePad's back before its rounding to the rim: its plate, the ledge along its top, its two grips."""
    ledge = LEDGE + (y - 27.0) * 0.36 if y > 27.0 else LEDGE
    up = swell((y - 21.0) / 5.0)
    grip = swell((abs(x) - 74.0) / 16.0) * swell((13.0 - y) / 18.0) * swell((y + 66.0) / 20.0)
    return PLATE + (ledge - PLATE) * up + (GRIP - PLATE) * grip * (1 - up)


# ---- The textures ----------------------------------------------------------------------------------------------------------------
TOP = (-75.0, 75.0)                              # the flat of its top: x
REGIONS = dict(front=(2, 2, 1020, 273), back=(2, 279, 680, 182), badge=(688, 279, 330, 60), top=(2, 465, 626, 350), right=(2, 819, 626, 107), cover=(634, 465, 386, 228))
SWATCHES = {name: (708 + 40 * (k % 8), 366 + 40 * (k // 8)) for k, name in enumerate((
    "gloss", "seam", "dark", "under", "slot", "sync", "bowl", "blue", "white", "rubber", "eject", "feet"))}
PARTS = dict(face=(2, 2, 1020, 536), disc=(2, 542, 300, 300), x=(306, 542, 96, 96), a=(406, 542, 96, 96), b=(506, 542, 96, 96), y=(606, 542, 96, 96), plus=(706, 542, 76, 76), minus=(786, 542, 76, 76),
             tv=(866, 542, 76, 76), power=(946, 542, 76, 76), dpad=(306, 642, 180, 180), home=(490, 642, 120, 120), shoulder=(614, 642, 200, 90))
PART_SWATCHES = {name: (640 + 40 * (k % 9), 760 + 40 * (k // 9)) for k, name in enumerate((
    "gloss", "back", "key", "cap", "cap_top", "dark", "stand", "seam", "metal", "side"))}
FACE_VIEW = (-127.5, 127.5, -67.0, 67.0)

# ---- The clip, which the video follows ----------------------------------------------------------------------------------------------
FPS, LENGTH = 30, 300                            # 10 s
VIDEO_PX = (854, 480)                            # the GamePad's own
DISC_IN, DISC_OUT = (6, 40), (262, 292)
READ, GONE = 44, 266                             # the disc's light and its tile on the menu, and off
LEFT_KEYS, RIGHT_KEYS = (54, 63), (276, 285)     # the d-pad's presses, along the menu to the disc's tile and back
START, SPLASH, TITLE, BEGIN = 76, (80, 98), (98, 128), 122
RACE = (128, 236)
HOME, CLOSE, MENU, EJECT_AT = 232, 248, 252, 258
GAS = ((133, 176), (184, 231))                   # A held down, the kart driving
HOPS = (150, 196)                                # B
STEER = [(128, 0.0), (140, 0.0), (150, -0.9), (166, -1.0), (176, 0.1), (184, 0.2), (196, 0.95), (214, 0.8), (224, -0.1), (232, 0.0), (300, 0.0)]       # the left stick across


def steer(f):
    """The left stick, -1 left to 1 right, at a frame."""
    for (f0, v0), (f1, v1) in zip(STEER, STEER[1:]):
        if f0 <= f < f1:
            return v0 + (v1 - v0) * swell((f - f0) / (f1 - f0))
    return 0.0
