"""The Nintendo Switch's measurements, shared by switch.py (which builds it), switch_print.py (which draws its printing) and
switch_screens.py (what its screen shows): the first one (HAC-001) with the neon blue and the neon red Joy-Con.

Millimetres, the console lying on its back: x from its middle (seen from the front), y up from its foot, z out of its back towards the
viewer. Everything on the front is off one public domain photograph of Evan-Amos's flattened by its display, whose real size (6.2 inches,
16:9) gives the scale; the heights and the Joy-Con's inner side are off his photograph of a Joy-Con's rail, the top, the foot and the back
off his flat ones, and what they hide off iFixit's teardown (measured only). The case is 100 mm tall: the 102 mm Nintendo gives takes in
L and R, which stand proud of it.

One texture, switch_print.png (REGIONS and SWATCHES), and the display's (VIDEO_PX), which plays the card's video. A region is
(x, y, width, height) in pixels.
"""

import math

HALF, HEIGHT, DEPTH = 119.4, 99.8, 13.9
TABLET = 86.0                                   # half the tablet's width; a Joy-Con starts at INNER
INNER = 86.15
EDGES = dict(front=1.3, back=1.6)               # how far the tablet's long edges are rounded over
GLASS = dict(half=81.0, y=(3.1, 96.2), r=3.2)   # the front's glass, let into the tablet's face
LCD = dict(half=68.63, y=(11.4, 88.6), r=0.2)   # the display: 137.3 x 77.2
SPEAKERS = dict(x=((-69.2, -61.4), (60.6, 68.4)), y=(3.0, 4.5))         # the two notches at the glass's foot
SENSOR = (-28.0, 5.6)                           # the brightness sensor, behind the glass
CHANNEL = dict(floor=83.5, z=(2.7, 11.2), foot=3.0, mouth=(2.0, 3.4))     # what the Joy-Con's rail slides into, open at the top, its lips cut away there
SCREWS = (12.0, 30.0, 52.0, 73.0, 88.0)         # the screws in it

# ---- The Joy-Con ----------------------------------------------------------------------------------------------------------------
CORNER = 22.0                                   # its outer corners' radius, top and bottom
ROUND = dict(front=(3.2, 3.2), back=(4.5, 4.8))         # its edges' rounding: how far in, how deep
MIDDLE = 101.5                                  # its controls' middle; the upper four or stick, and the lower
UPPER, LOWER = 74.7, 46.8
FOUR = (7.8, 7.45)                              # how far the four buttons are from their middle, across and up
KEY = dict(r=3.55, well=3.85, up=1.5, dome=0.35, press=0.9)
STICK = dict(hole=8.1, cap=7.65, up=8.0, under=4.7, floor=-3.4)
MINUS, PLUS = (91.4, 89.7), (91.5, 89.9)        # both as distances from the console's middle
BAR = dict(half=2.75, thick=0.85, up=0.8)       # minus; plus is two bars of PLUS_ARM
PLUS_ARM = 2.6
CAPTURE, HOME = dict(at=(96.0, 28.0), half=3.05), dict(at=(95.9, 28.0), r=3.0, ring=4.15)
RAIL = dict(y=(10.0, 94.2), z=(2.9, 11.0), out=2.4)     # the rail on its inner side
SIDE_KEYS, SYNC, LEDS = (32.8, 73.5), 44.0, (49.8, 54.0, 58.2, 62.4)       # SR and SL (SL and SR on the right one), the sync button, the player lights
SIDE_KEY = dict(half=(4.1, 1.75), up=0.22)
SHOULDER = dict(start=91.6, end=27.0, out=1.5, z=(7.2, 12.0))           # L and R: from this x on the top round to this angle
TRIGGER = dict(angles=(104.0, 10.0), deep=8.5, z=6.7, back=-5.6)        # ZL and ZR behind them
RELEASE = (91.4, 88.6, 2.2)                     # the button that frees it from the rail, on its back
CAMERA = dict(x=(88.6, 105.5), z=(3.2, 11.0))   # the right one's infrared window, in its foot

# ---- The tablet's top, foot and back --------------------------------------------------------------------------------------------
POWER = dict(x=-70.0, z=5.7, r=2.55, up=0.5, press=0.45)
VOLUME = dict(x=(-64.4, -49.2), z=(3.4, 8.0), up=0.5)
VENTS = dict(x=(-3.2, 35.6), z=(5.4, 10.2), count=5)
JACK, CARD = (44.6, 7.0, 1.8), dict(x=(51.4, 75.6), z=(4.9, 13.0), up=0.55)
KICKSTAND = dict(x=(54.0, 73.9), y=(0.6, 59.0), r=2.6)
BACK_VENTS = dict(x=((10.0, 49.4), (-50.4, -7.6)), y=(9.0, 12.2))
DOCK = (-3.1, 4.5, 11.0)                        # the notch at the foot of the back: x0, x1, its height
LOGO = dict(y=54.5, tall=38.0)

# ---- How it stands, and the light in it -----------------------------------------------------------------------------------------
YAW, PITCH = -28.0, 5.0
LAMPS = (((-0.45, -0.88, 0.15), 0.52, 1.2), ((0.0, -0.20, 0.98), 0.36, 1.5), ((0.90, -0.42, 0.10), 0.13, 1.0))
AMBIENT, LEVEL = 0.42, 1.05
FALL = 0.13                                     # how much darker the case is baked at its foot than at its head, as a light from above leaves it
BLUE, RED = (14, 198, 236), (255, 74, 58)
BODY, BLACK = (52, 53, 57), (20, 21, 24)


def plastic(n):
    """How much of its colour the case shows where it faces n, one of the card's own directions."""
    return min(1.0, LEVEL * (AMBIENT + sum(power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp for lamp, power, sharp in LAMPS)))


# ---- The texture ----------------------------------------------------------------------------------------------------------------
ATLAS = 2048
FACE_VIEW = (-86.0, 86.0, 0.0, 99.8)            # x0, x1, y0, y1; the back's the same, seen from behind
JOYCON_VIEW = (INNER, 119.45, 0.0, 99.8)        # by distance from the console's middle
EDGE_VIEW = (-86.0, 86.0, 0.0, 13.9)            # x0, x1, z0, z1
SIDE_VIEW = (0.0, 99.8, 0.0, 13.9)              # y0, y1, z0, z1
# The regions stand well apart: seen edge on, a face's printing takes in a little of what is drawn beside it.
REGIONS = dict(back=(2, 2, 1204, 699), back_l=(1234, 2, 174, 520), back_r=(1436, 2, 174, 520), top=(2, 730, 1720, 139), foot=(2, 898, 1720, 139),
               rail_l=(2, 1062, 699, 97), rail_r=(730, 1062, 699, 97), face=(2, 1184, 1204, 699), channel=(2, 1908, 699, 97))
KEYS = ("a", "b", "x", "y", "up", "down", "left", "right", "home", "capture")
REGIONS.update({"key_" + name: (1686 + 120 * (k % 3), 2 + 120 * (k // 3), 116, 116) for k, name in enumerate(KEYS)})
REGIONS["cap"] = (1686, 484, 220, 220)
TONES = ("body", "blue", "red", "key", "blue_well", "red_well", "pit", "rubber", "neck", "ring", "gloss", "rail", "glass")
SWATCHES = {name: (1260 + 32 * (k % 12), 1220 + 32 * (k // 12)) for k, name in enumerate(TONES)}
VIDEO_PX = (960, 540)

# ---- The clip -------------------------------------------------------------------------------------------------------------------
FPS, LENGTH = 30, 300                           # 10 s
ON, OFF = 10, 288                               # POWER, on and off
START, PLAY = 40, 48                            # A starts the game
RISE = 58.0                                     # how far up its rail the right Joy-Con slides
UP, DOWN = (170, 196), (212, 232)               # and when: up, and back down until it clicks
PAUSE, RESUME = 176, 242                        # the game waits for it
HOPS = ((22, 46), (64, 82), (138, 152))         # jumps, in the game's own frames: A at the first of each
BOUNCE, SWING = (82, 114), (152, 182)           # off the big leaf; along on a vine


def game(f):
    """The game's own frame at a frame of the clip: it stands still while the Joy-Con is off."""
    return max(0, min(f, PAUSE) - PLAY) + max(0, f - RESUME)


def playing(f):
    return PLAY <= f < PAUSE or RESUME <= f < OFF


def pressed():
    """The frames of the clip at which A goes down."""
    return [START] + [PLAY + a if PLAY + a < PAUSE else RESUME + a - (PAUSE - PLAY) for a, _ in HOPS]


def four(y):
    """The four buttons round a middle y up, by distance from the console's middle: up, left, right, down."""
    (dx, dy), x = FOUR, MIDDLE
    return dict(up=(x, y + dy), left=(x - dx, y), right=(x + dx, y), down=(x, y - dy))


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
