"""The X1 card's measurements (x1.py builds it, x1_devices.py what goes with the computer, x1_print.py draws its printing, x1_screens.py its
screen).

Sharp's first X1, the CZ-800C of 1982, in Rose Red, with its keyboard and its CZ-800D display television, in millimetres. The computer and the
display are measured from the middle of their fronts (x right, y back, z up from the table or from the display's feet), the keyboard from the
middle of its front edge.

Measured from photographs whose cameras were solved together, each part on its own: the computer from six (AKIBA PC Hotline's and a blog's of a
silver one, setsuhiwa.com's of a red one, the Centre for Computing History's, Wikimedia Commons' "Sharp X1 computer set.jpg" and Sharp's
advertisement of 1983), median 0.5 to 1.9 pixels; the keyboard from five and the display from four. Scaled by the 390 mm Sharp publish for
the computer, whose depth and height, 331.5 and 108, are theirs too; the keyboard comes out 391 x 188.5 mm, as published, and the tube's picture
as a 14-inch one's. The display's back is in no photograph found.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
import os
import re
from collections import namedtuple

# Sharp's Rose Red after its photographs and advertisements (hue 356 to 359), the plastic as new: the keypad's digits, yellow by now on every
# machine photographed, are a pale grey in the advertisements.
COLOURS = dict(case="#AA2A2D", side="#A0292C", back="#932628", seam="#7A1F23", crease="#C04449", groove="#7A1F23", white="#F1ECE6", black="#1B1D20", pane="#17191C",
               bezel="#2A2B2E", bevel="#1D1E20", inner="#121315", word="#C9CBCB", faint="#4A4D51", chrome="#D4D7DA", silver="#C6C9CC", lit="#FF2A36", lens="#4A4D4A",
               green="#2F6A34", red="#CF2230", under="#3A1517", foot="#33191A", well="#2B2C31", strip="#1C1D21", dark="#46484F", darkside="#35373C", darkfront="#2E3034",
               named="#949491", namedside="#6F6F6C", namedfront="#7C7C79", digit="#CFCCC5", digitside="#A09E98", digitfront="#B1AEA8", ink="#3A3B3E", key="#4B4D54",
               keyside="#3A3C41", cord="#232427", shell="#26272B", paper="#EFEDE6", blue="#1C49B4", hole="#0C0C0E", metal="#9A9C9E", vent="#5E1A1D")

HERE = os.path.dirname(os.path.abspath(__file__))


def outlines(name):
    """A name's loops, [(x, down)] over its height, from x1_lettering.svg."""
    with open(os.path.join(HERE, "x1_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'<path id="{name}" d="([^"]*)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()] for loop in d.split("z") if loop.strip()]


# ---- The computer ----------------------------------------------------------------------------------------------------

HALF, DEPTH, HIGH = 195.0, 331.5, 108.0
FRONT = dict(foot=13.1, lean=3.0, lid=101.3, top=105.0, crease=52.4)          # it narrows a little to its foot; the lid's front edge; the crease across its top
DOOR = dict(x=(-64.2, 104.4), z=(18.0, 97.8), ledge=(61.0, 63.4), brow=76.0, sunk=2.6, thick=5.0, open=38.0)
DECK = dict(x=(-64.4, 104.6), z=(17.8, 98.0), deep=44.0)                     # the hole the door shuts, and how far back it goes
WINDOW = (-59.0, 61.0, 63.6, 75.8)
COUNTER = (62.6, 98.6, 63.6, 75.8)
PANEL = (106.2, 152.4, 17.4, 98.2)                                           # the black one with EJECT and the deck's signs
EJECT = (115.4, 128.2, 86.0, 91.6)
SIGNS = dict(rows=(68.0, 53.4, 38.4), lines=(83.8, 63.4, 48.6, 34.0), x=((112.0, 125.0), (132.6, 146.2)), high=4.6)
POWER = dict(frame=(153.6, 174.4, 81.4, 98.2), hole=(158.4, 169.6, 85.2, 94.6), button=(160.6, 167.6, 88.0, 91.4))
JACK = dict(plate=(-177.6, -157.0, 18.6, 33.8), at=(-166.9, 22.9))
VENTS = dict(first=-178.7, pitch=17.02, count=22, wide=12.2, y=(229.5, 307.0), slots=20)

# ---- The cassette ----------------------------------------------------------------------------------------------------

CASSETTE = dict(size=(100.4, 63.8, 12.0), seat=(1.0, 14.6, 63.2), rise=92.0)    # its middle in the shut deck, and how far it's drawn out

# ---- The keyboard ----------------------------------------------------------------------------------------------------
# Its keys' tops lie in one plane, KEYS up at its front and leaning by LEAN: (x, b) are a place on it, b up its slope.

BOARD = dict(half=195.5, y=(2.0, 190.5), r=5.0, groove=((2.0, 12.6), (190.5, 24.0)), foot=((2.0, 5.0), (190.5, 1.0)))
PROFILE = ((2.0, 17.3), (7.5, 18.7), (25.0, 23.0), (44.8, 27.2), (110.0, 38.4), (145.5, 44.2), (169.0, 47.2), (190.5, 48.8))
WELL = ((-192.4, 44.8), (192.4, 44.8), (192.4, 183.8), (109.6, 183.8), (109.6, 145.0), (-17.0, 145.0), (-17.0, 169.2), (-192.4, 169.2))
WELL_DEEP = 1.6
LEAN = math.radians(8.07)
KEYS_Z = 29.66
U = 19.05
ROW_B = {k: 96.6 + U * (k - 2) for k in range(6)}                            # the space bar's row is 0, the keypad's top one 5
CAP = dict(wide=12.4, deep=12.6, gap=0.5, foot=-11.0, back=0.7)              # a cap's top, 0.7 mm nearer its key's back
Key = namedtuple("Key", "name x0 x1 row kind")


def row(x, r, names):
    """Keys side by side from x: each a name with its width in U and its kind (dark ones unless said)."""
    out = []
    for spec in names:
        name, wide, kind = (spec, 1.0, "dark") if isinstance(spec, str) else spec
        out.append(Key(name, x, x + wide * U, r, kind))
        x += wide * U
    return out


LEFT = -190.1
NUMBERS, QWERTY, ASDF, ZXCV = list("1234567890-^") + ["YEN"], list("QWERTYUIOP@["), list("ASDFGHJKL;:]"), list("ZXCVBNM,./_")
KEYBOARD = (
    row(LEFT, 4, [("ESC", 1.0, "named")] + NUMBERS + [("BREAK", 1.5, "named")])
    + row(LEFT, 3, [("H TAB", 1.5, "named")] + QWERTY + ["INS"])
    + row(LEFT, 2, [("CTRL", 1.75, "named")] + ASDF)
    + row(LEFT, 1, [("SHIFT", 2.25, "named")] + ZXCV + [("SHIFT ", 2.25, "named")])
    + row(LEFT + 2.25 * U, 0, [("GRAPH", 1.0, "named"), ("CAPS", 1.0, "named"), ("space", 8.0, "dark"), ("KANA", 1.0, "named")]))
PAD_LEFT = 113.7
PAD = [key for r, names in ((5, ("CLR", "/", "*", "-")), (4, ("7", "8", "9", "+")), (3, ("4", "5", "6", "=")), (2, ("1", "2", "3", ".")), (1, ("0", ",", "up")), (0, ("left", "right", "down")))
       for key in row(PAD_LEFT, r, [("pad " + n, 1.0, "digit" if n.isdigit() else "named") for n in names])]
RETURN = dict(x=(71.5, 90.6, 105.1), rows=(2, 3))                            # its foot's left, the upper part's left, its right
PAD_RETURN = dict(x=(PAD_LEFT + 3 * U, PAD_LEFT + 4 * U), rows=(0, 1))
# The flat keys behind: F1 to F5, the silver ones for the television, the tape's. Each (x0, x1, y0, y1).
FLAT = dict(key=[(-178.6 + 29.9 * k, -148.7 + 29.9 * k, 156.6, 166.4) for k in range(5)] + [(111.8, 130.8, 172.6, 180.4), (130.8, 169.4, 172.6, 180.4), (169.4, 189.0, 172.6, 180.4)],
            silver=[(-3.4, 15.4, 156.4, 164.6), (15.4, 34.4, 156.4, 164.6), (36.4, 55.2, 156.4, 164.6), (55.2, 74.0, 156.4, 164.6), (76.0, 95.0, 156.4, 164.6)])
STRIP = (-189.0, -19.6, 140.8, 151.6)                                        # the card holder for F1 to F5's names


def deck(y):
    """The keyboard's top, off the table."""
    for (a, p), (b, q) in zip(PROFILE, PROFILE[1:]):
        if y <= b:
            return p + (q - p) * (y - a) / (b - a)
    return PROFILE[-1][1]


def level(line, y):
    """A straight edge's height at y: ((y, z), (y, z))."""
    (a, p), (b, q) = line
    return p + (q - p) * (y - a) / (b - a)


def on(x, b, h=0.0):
    """A place on the plane of the keys' tops, h off it, in the keyboard's frame."""
    return x, b * math.cos(LEAN) - h * math.sin(LEAN), KEYS_Z + b * math.sin(LEAN) + h * math.cos(LEAN)


# ---- The display ------------------------------------------------------------------------------------------------------

SHOWN = 0.82                                     # the display's size on the card, so that the computer is the star
DISPLAY = dict(half=195.0, foot=9.4, high=330.2, strip=33.2, hood=200.0, tail=(330.0, 136.0, 40.0, 260.0), side=(26.0, 294.0),
               pane=(-181.0, 181.0, 59.6, 315.6), sunk=5.0, mouth=(-152.0, 152.0, 77.4, 301.4), glass=(-141.6, 141.6, 83.6, 291.0), recess=30.0, bulge=9.0, corner=16.0, swell=4.0,
               knobs=((-165.9, 311.6), (165.9, 311.6)), split=32.3, small=(45.0, 60.0), buttons=(71.7, 92.4, 113.2, 134.0, 154.6), power=(155.0, 175.2), button_z=(25.6, 33.6),
               logo=(-183.0, 17.0, 9.4), maker=(0.0, 68.8, 40.0), signs=((89.0, "COMPUTER"), (110.4, "POWER")), feet=((-146.0, 30.0), (146.0, 30.0), (-146.0, 160.0), (146.0, 160.0)))

# ---- Where they stand, in the set's frame: the computer's front is y = 0 ---------------------------------------------

GAP = 27.0                                       # behind the keyboard: the open door swings over it
AT = dict(board=(0.0, -BOARD["y"][1] - GAP, 0.0), display=(0.0, 12.0, HIGH - 0.4))
CORD = dict(coil=(-140.0, -76.0), r=3.6, wire=1.3, turns=22)

# ---- The atlas and the screen ------------------------------------------------------------------------------------------

ATLAS = 2048
REGIONS = dict(board=(0, 0, 1640, 791), front=(0, 800, 1640, 400), display=(0, 1210, 940, 779), top=(950, 1210, 440, 374), back=(950, 1594, 690, 170),
               cassette=(950, 1776, 440, 264), inner=(1400, 1776, 400, 190), dside=(1400, 1210, 224, 374), seen=(1650, 1210, 380, 40))      # x, y, w, h
SWATCHES = {name: (1690 + 44 * (k % 8), 30 + 44 * (k // 8)) for k, name in enumerate(COLOURS)}
SCREEN_PX = (720, 536)                                                       # the video's frames and the glass's still
PICTURE_BOX = (28, 22, 692, 514)                                             # where the picture is on the glass

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------

FPS = 30
LENGTH = 348                                     # 11.6 s
EJECTED = 66                                     # EJECT goes down, and the door opens
OPEN, SHUT = (68, 80), (150, 162)
TAPE_OUT, TAPE_IN = (80, 96, 106, 112), (118, 124, 132, 150)    # up out of the door, held, gone; there again, held, back in
OFF, ON = 172, 186                               # the power switch
IPL, ASKED = 192, 210                            # the start-up program's question; C, for the cassette, answers it
LOADED, START, GAME = 236, 262, 266              # the game's title, the space bar, and the game
RIGHT = ((8, 30), (276, 292))
LEFT_ = ((44, 56), (322, 336))
UP = ((22, 40), (284, 300), (336, 343))
DOWN = ((4, 9), (46, 58), (306, 322))
FIRE = (14, 26, 36, 50, 60, 280, 292, 304, 318, 332, 342)
