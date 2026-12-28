"""The N-Gage card's measurements, shared by ngage_print.py (its printing and screens), ngage_video.py (its video) and
ngage.py (which builds it). Plain Python: Blender's Python imports it too.

Nokia's N-Gage of 2003, the first one: 133.7 x 69.7 x 20.2 mm (Nokia's figures). Everything here is measured from
Evan-Amos's eleven photographs of one on Wikimedia Commons (public domain; Nokia-NGage-Front-Flat, -L, -R, -LL, -LR,
-LBL, -LBR, -BL, -BR, -BTL and -BTR.jpg), their cameras solved together from some 240 points matched between them on the
face and 34 on the back and the sides (medians 0.2 to 0.5 pixels of 1,920 on the face, 1.0 to 1.4 on the back). Its
scale is the width; the height then comes out at 70.5 mm and the shell at 19.1 thick, the keys standing out of it.

Millimetres in handheld.py's frame: x from the middle (left to right, seen from the front), z up from the lowest point,
y back from the face's plane.

- OUTLINE: the shell's, from the eleven silhouettes, which agree to about 0.5 mm; it is the same on both sides.
- face_y(): the face is flat in the middle and falls away to the sides, 2 mm by its ends.
- The edge rolls into the sides (roll()): a small round along the top, a larger one at the ends, and along the bottom a
  deep leaning one down to the seam. The back's edge is much the same.
- ngage_lettering.svg: each key's outline, what is printed on it, the lens's words and the panel's line, traced from the
  square photograph flattened onto the face; ngage_panel.png: the silver panel's own pattern of pyramids, from it too.
"""

import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
LETTERING = os.path.join(HERE, "ngage_lettering.svg")

# ---- The shell -------------------------------------------------------------------------------------------------------

# The outline's right half, from the top's middle down to the bottom's; the left is its mirror image.
HALF = [(0.0, 70.45), (12.0, 70.35), (24.0, 69.95), (36.0, 69.35), (46.0, 68.7), (52.9, 68.05), (56.4, 67.45), (59.1, 66.35),
        (60.6, 65.0), (61.8, 62.9), (63.0, 59.1), (64.2, 53.2), (65.2, 47.3), (66.1, 41.4), (66.7, 35.4), (66.6, 31.4),
        (65.8, 27.5), (64.5, 24.7), (62.0, 21.7), (58.2, 18.5), (52.4, 14.5), (45.5, 10.6), (37.2, 7.0), (27.7, 3.85),
        (18.0, 1.6), (9.0, 0.4), (0.0, 0.0)]
BACK = 18.85                 # the back's plane
FOOT = 9.5                   # where the front half meets the back one, along the bottom
SPLIT = 104.0                # the side's print is in two strips, which meet this far round from the top's middle, each way


def catmull_rom(points, per, closed=True):
    """A smooth line through points, per points to a span."""
    n, out = len(points), []
    for i in range(n if closed else n - 1):
        a, b, c, d = ((points[(i + k) % n] if closed else points[min(n - 1, max(0, i + k))]) for k in (-1, 0, 1, 2))
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                    + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return out if closed else out + [points[-1]]


def outline(per=3):
    """The outline, anticlockwise seen from the front, from the top's middle."""
    return catmull_rom([(-x, z) for x, z in HALF[:-1]] + [(x, z) for x, z in reversed(HALF[1:])], per)


def around(points):
    """How far round each point of the outline is from the top's middle, clockwise seen from the front (so positive at
    the right), and the whole way round."""
    along, total = [0.0], 0.0
    for a, b in zip(points, points[1:] + points[:1]):
        total += math.dist(a, b)
        along.append(total)
    return [-s if s <= total / 2 else total - s for s in along[:-1]], total


def face_y(x):
    """How far back the face is at x: the panel in the middle flat, the ends falling away."""
    return -0.25 + 0.062 * max(0.0, abs(x) - 26.0)


ROLL = 8                     # rows in each edge's roll


def rounded(r, rows):
    return [(r * (1 - math.cos(math.pi / 2 * k / (rows - 1))), r * (1 - math.sin(math.pi / 2 * k / (rows - 1))))
            for k in range(rows)]


# The front's edge in rows from the outside in, each (how far in from the outline, how far back from the face): along the
# top, round the ends, along the bottom. Then the back's, from its flat out, (how far in, how far forward of the back).
FRONT_ROLLS = (rounded(2.7, ROLL), rounded(4.0, ROLL), [(0.0, 9.6), (0.25, 8.3), (0.7, 6.8), (1.3, 4.7), (1.8, 2.5), (2.4, 1.1), (3.1, 0.35), (3.9, 0.0)])
BACK_ROLLS = (rounded(2.4, 6)[::-1], rounded(3.0, 6)[::-1], [(3.7, 0.0), (2.5, 0.5), (1.5, 1.8), (0.75, 4.1), (0.25, 6.5), (0.0, 9.0)])


def roll(rolls, s):
    """An edge's rows at s round from the top's middle, blended between the top's, the ends' and the bottom's."""
    s = abs(s)
    a = min(1.0, max(0.0, (s - 55.0) / 9.0))
    b = min(1.0, max(0.0, (s - 96.0) / 18.0))
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    return [tuple((p * (1 - a) + q * a) * (1 - b) + r * b for p, q, r in zip(*row)) for row in zip(*rolls)]


# ---- The face --------------------------------------------------------------------------------------------------------

LENS_Y = 0.15                # the lens lies a little under the panel, which slopes down to it
LENS_HALF = [(18.9, 66.5), (20.0, 64.0), (21.1, 61.0), (21.95, 58.0), (22.65, 55.0), (23.2, 52.0), (23.55, 49.0), (23.85, 46.0),
             (24.0, 43.0), (24.02, 40.0), (23.95, 37.0), (23.62, 34.0), (23.2, 31.0), (22.5, 28.0), (21.6, 25.0), (20.45, 22.0),
             (19.5, 20.3), (18.0, 18.9), (15.0, 17.56), (12.0, 16.75), (8.0, 16.02), (4.0, 15.65), (0.0, 15.52)]
SCREEN = (-17.15, 18.15, 21.0, 62.0)          # the LCD: x0, x1, z0, z1; 176 x 208 pixels
SCREEN_PX = (176, 208)
SURROUND = (-18.05, 19.05, 20.2, 63.25)       # its darker surround in the black
DPAD = dict(at=(-43.9, 48.35), r=8.65, moat=9.35, tilt=-3.55)
# The disc in section, (radius, how far it stands out of the face): it dips to its middle.
DPAD_PROFILE = [(8.65, -0.6), (8.65, 1.15), (8.5, 1.6), (8.05, 1.92), (7.2, 1.98), (5.0, 1.72), (2.5, 1.36), (0.0, 1.22)]
# Its spun metal's sheen, read off the photograph every 20 degrees round it from its right, anticlockwise.
DPAD_SHEEN = (0.96, 0.96, 0.98, 1.01, 1.0, 1.04, 1.07, 0.98, 0.94, 0.96, 1.02, 0.99, 0.92, 0.87, 0.87, 0.93, 1.0, 1.06)
KEYS = ("k1", "k2", "k3", "k4", "k5", "k6", "k7", "k8", "k9", "star", "k0", "hash", "edit", "soft_right", "soft_left", "c", "music",
        "radio", "menu", "call", "end")
KEY_OUT = 0.55               # how far the keys stand out of the face
MOAT = 0.5                   # the dark gap round each key
# 5 and 7, the games' buttons, are domed: the dome's middle, radius and how far it stands out of the key.
DOMES = dict(k5=((45.25, 45.1), 4.15, 0.6), k7=((35.3, 35.45), 2.95, 0.55))
DOME_RINGS = dict(k5=((45.25, 45.1), 4.75), k7=((34.55, 35.45), 4.75))
DOTS = [(43.75, 40.3), (48.05, 40.3)]         # the two pips under 5


def lens_outline(per=2):
    """The lens, anticlockwise from its foot's middle."""
    side = catmull_rom(LENS_HALF[::-1], per, closed=False)
    return side + [(-x, z) for x, z in side[:0:-1]]


def shapes(name):
    """One of the lettering's shapes: its loops (or its one line), each a list of (x, z)."""
    with open(LETTERING, encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), -float(z)) for x, z in (p.split(",") for p in loop.split())]
            for loop in path.replace("M", "").split("z") if loop.strip()]


# ---- The sides, (s round from the top's middle, y back) ----------------------------------------------------------------

BAND = dict(front=[(0.0, 3.4), (30.0, 3.7), (59.0, 4.7), (68.0, 4.8)], back=15.9)       # the black band along the top
END = dict(s=(60.0, 94.5), y=(4.8, 15.9), r=4.5)        # the black panel at each end
POWER = dict(s=64.4, y=10.0, r=(2.3, 2.6))              # the power key, on the right end's panel
EYES = dict(s=(34.0, 52.0), y=(7.6, 12.8), half=1.55, hole=2.6)     # the two hollows the earpiece and the microphone are in
PLATE = dict(s=(-155.4, -134.3), y=(5.5, 14.0), white=-150.3, jack=-139.9, r=2.6)   # along the bottom's left
SLOT = dict(s=(-120.8, -107.6), y=(10.8, 15.8))         # the long hollow by the bottom's left corner
PORT = dict(s=(-78.6, -71.6), y=(9.0, 12.1), charger=(-67.4, 10.4, 1.95), hole=(-62.0, 11.3, 0.6))     # on the left end's panel

# ---- The back, seen from the front (x to the right) ---------------------------------------------------------------------

PAD = [(20.0, 62.0), (30.0, 61.7), (38.0, 60.9), (42.6, 59.0), (44.5, 55.0), (44.0, 48.0), (42.0, 40.0), (39.0, 32.0), (35.5, 25.4),
       (31.0, 21.6), (26.0, 19.7), (20.5, 18.2)]       # the right half of the raised line on it
PIPS = [((37.7, 55.8), 0.75), ((38.6, 49.8), 0.85), ((37.6, 43.7), 0.95), ((36.0, 37.8), 0.9), ((34.0, 32.4), 0.8), ((31.8, 27.2), 0.75),
        ((28.0, 23.1), 0.65), ((32.4, 54.7), 0.45), ((33.6, 49.3), 0.5), ((32.6, 43.6), 0.5), ((31.2, 38.4), 0.5), ((29.4, 33.3), 0.45),
        ((27.3, 28.7), 0.45)]
BACK_NOKIA = dict(x=(-13.8, 13.8), z=(57.0, 61.9))
LATCH = dict(half=8.6, z=(2.7, 6.2), sag=0.5, hollow=(11.0, 1.0, 8.6))

# ---- The card -------------------------------------------------------------------------------------------------------

YAW = -30.0          # degrees about the vertical: its right end comes towards the viewer
PITCH = 13.0         # degrees about the horizontal: seen a little from above

# The light baked into the plastic, by the way a surface faces on the card: lamps (direction, strength, sharpness) over
# an ambient light.
LAMPS = (((-0.42, -0.74, 0.52), 0.50, 1.6), ((0.10, -0.10, 0.99), 0.40, 1.4), ((0.90, -0.42, 0.10), 0.10, 1.0),
         ((0.0, 0.95, 0.31), 0.30, 1.0))
AMBIENT, LEVEL = 0.38, 1.18


def plastic(n):
    """How much of its colour the case shows where it faces n, one of the card's own directions."""
    return min(1.0, LEVEL * (AMBIENT + sum(power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
                                           for lamp, power, sharp in LAMPS)))


COLOURS = dict(frame="#626463", panel_dark="#1E2229", panel_light="#EBEDEA", key="#E8E8D8", disc="#E0E0D2", moat="#17181A", ink="#25251F", call="#1F6B3C",
               end="#A03A24", bronze="#8A5A1E", lens="#0B0B0D", surround="#1D1D20", lcd="#5B5B57", white="#D9DAD8", red="#B4412B",
               band="#222322", hole="#08080A", metal="#A9A79E", back="#636665")

# ---- The atlas -----------------------------------------------------------------------------------------------------

ATLAS = 2048
FACE_BOX = (-68.0, 68.0, -1.0, 71.5)                       # x0, x1, z0, z1 of the face and back regions
SIDE_Y = (-1.0, 19.5)                                      # y0, y1 of the sides' strips
REGIONS = dict(face=(0, 0, 1632, 870), back=(0, 878, 1088, 580), side_top=(0, 1466, 1976, 195), side_foot=(0, 1669, 1360, 195),
               dpad=(1640, 0, 232, 232))
SWATCHES = {name: (1660 + 32 * k, 260) for k, name in enumerate(("frame", "key", "moat", "white", "hole", "band"))}

# ---- The made-up game ----------------------------------------------------------------------------------------------------

MADE_UP = ("vermsqdn", "arcade")      # Vermilion Squadron, from tools/made-up-games: a vertical shooter, for the portrait screen

# ---- The focused clip's timing (frames at FPS), which the video follows frame for frame ---------------------------------

FPS = 30
LENGTH = 300                       # 10 s
VIDEO_SCALE = 2                    # video pixels a screen pixel
POWER_ON = (12, 22)                # the power key held
BOOT = 20                          # the screen lights: NOKIA
MENU = 62                          # the menu
MOVES = [(74, "right"), (82, "right"), (90, "down"), (98, "down")]     # the D-pad, to the game's icon
OPEN = 108                         # the D-pad's middle pressed: the game starts
TITLE = 114
START = 140                        # 5
GAME = 148
FIRE = [160, 171, 182, 193, 215, 226, 237]                 # 5
BOMB = [204, 248]                                          # 7
STEER = [(148, 0.0), (158, -34.0), (172, -34.0), (186, 30.0), (198, 30.0), (212, -10.0), (222, -22.0), (236, 14.0), (252, 0.0), (266, 0.0)]
POWER_OFF = (262, 272)
OFF = 268                          # the picture starts to go


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def steer(f):
    """How far to the right of the middle the player's plane is, in screen pixels, at frame f."""
    for (f0, a), (f1, b) in zip(STEER, STEER[1:]):
        if f <= f1:
            return a + (b - a) * smooth((f - f0) / (f1 - f0))
    return STEER[-1][1]
