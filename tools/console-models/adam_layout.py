"""The Coleco ADAM card's measurements, shared by adam_print.py (which draws its printing), adam_screens.py (the television's screens),
adam_video.py (which draws the card's video), adam_devices.py (the controller in its holder, the television and the data pack) and adam.py
(which builds it). Plain Python: Blender's Python imports it too.

The set: Coleco's ADAM of 1983, the stand-alone one: the memory console with one digital data drive and the empty bay for a second, the
keyboard with a hand controller in the holder at its right end, and a television on the console. The console and the keyboard are measured
from six photographs whose cameras were solved together (four of the DigiBarn's of a machine that hasn't yellowed, two on Wikimedia
Commons; medians 1.8 to 2.2 pixels of 1,464 to 3,840), scaled by the keys' 19.05 mm: 460 x 270 x 104 mm and 381 x 166 x 57. A search's
summary of the Computer History Museum's records has 15 x 11 x 4 1/4 in for a console, whose width is that of the ColecoVision's module
(about 374 mm in the Commons photograph of one), and 15 1/4 x 6 1/2 x 2 1/4 for the keyboard. The controller is the ColecoVision's
(colecovision_layout.py), 4% larger: it measures that beside this keyboard's keys. The television is the one behind the ADAM in Coleco's
advertisement, without a name, its size taken as a 19-inch tube's.

Millimetres: x from the console's middle (left to right), y back from its front, z up from the table. On the keyboard: x from its middle,
u up its slope and h off it (place()).

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
import os
import re
from collections import namedtuple

# ---- The memory console ----------------------------------------------------------------------------------------------
HALF, DEPTH = 230.0, 270.0
LOW, SEAM = 18.0, 44.0                          # the case's foot, and where its two halves meet
TOP = (100.0, 103.8)                            # its top's height at the front and at the back
BAND = 23.5                                     # how far back the taupe front reaches
SKIRT = dict(foot=212.0, head=220.0, y=(6.0, 262.0), vents=(52.0, 205.0, 5.2, 4.2, 15.0), jack=(151.5, 166.5, 3.4, 15.4))
DOORS = (-206.3, -80.9, 45.4)                   # the drive's door, then the empty bay's
DOOR_Z = (23.6, 94.3)
WINDOWS = ((-188.7, -100.0), (-62.3, 27.0))
WINDOW_Z = (31.6, 85.3)
FRAME = (2.0, 2.2)                              # the windows' sloping edge: how wide, how deep
BAY = 26.0                                      # how deep the drive's bay is
HINGE = (0.6, 24.8)                             # the door's, y and z
OPEN = 27.0                                     # how far it falls open, in degrees
CAGE = dict(x=(-196.0, -92.0), deep=17.0, high=84.0)        # what holds the data pack behind it
EJECT = (-158.4, -129.0, 6.2, 13.0)
LID = dict(x=(-206.0, 45.4), back=220.0, r=4.0, notch=(46.0, 52.0, 111.0, 131.0))
VENTS = dict(pitch=6.28, wide=2.95, rows=((-196.4, 38, 228.0, 262.0), (-196.4, 38, 182.0, 215.0), (55.6, 25, 181.0, 262.0)))   # the first one's x, how many, y
STRIP = (-189.5, 29.5, 32.2, 57.4)              # the badge
STRIP_BAND = (42.0, 48.8)                       # its band of colours
SLOT = dict(x=(97.0, 179.4), y=(30.8, 52.0), frame=(95.0, 184.0, 28.4, 56.8), deep=5.0)
RESETS = (dict(x=(71.6, 89.4), y=(29.6, 56.8)), dict(x=(187.8, 207.2), y=(29.6, 56.8)))                                          # COMPUTER, CARTRIDGE
SLIDER = dict(y=(38.0, 50.0), deep=4.6, travel=6.0)
PORT = dict(y=(103.0, 156.0), z=(36.0, 62.0))   # in its right side, where a controller plugs in
LEFT_PORT = dict(y=(186.0, 232.0), z=(21.0, 37.0))
PANEL = dict(x=(-92.0, 84.0), z=(45.0, 86.0))   # the back's: x as seen from the front

# ---- The keyboard ----------------------------------------------------------------------------------------------------
U = 19.05
TILT = 13.2                                     # its slope
KB_HALF, KB_U = 190.4, (-32.5, 134.5)           # its top's edges, over its rounding
KB_AT = (-48.0, -161.0, 22.9)                   # where its origin stands
THICK = dict(top=8.0, front=5.6, back=20.0)     # its upper half; its lower half, at its front and at its back
TRAY = dict(x=177.0, u=(-14.2, 112.0), slope=3.0, deep=1.8)
KB_STRIP = (-169.5, 55.7, 119.4, 131.9)
KB_BAND = (122.3, 129.0)
LAMP = (141.0, -24.0, 1.9)                      # x, u, its radius
KEYS_X, FIRST = -168.2, 97.6                    # the keys' left edge; the back row's middle up the slope
RIGHT_X = 112.4                                 # the right-hand block's left edge
HEIGHTS = (10.8, 10.5, 8.8, 7.8, 8.6, 8.5)      # each row's tops off the slope
LEANS = (7.0, 5.0, 2.0, 0.0, -3.0, -3.0)        # and how much steeper than it they stand
KEY = dict(gap=0.45, foot=-2.4, side=2.6, front=3.4, back=1.9)
Key = namedtuple("Key", "name row x0 x1 colour")
# The dark gaps round the keys: x0, x1, u0, u1.
WELLS = [(-169.7, -130.6, 87.0, 107.4), (-118.2, 55.6, 87.0, 107.4), (68.2, 108.2, 87.0, 107.4), (-169.7, 99.4, 68.8, 88.4), (-169.7, 108.2, 11.6, 69.6),
         (-164.9, -144.8, -8.0, 12.2), (-109.0, 45.6, -8.0, 12.2), (112.0, 169.9, 68.4, 107.4), (111.4, 169.9, 11.6, 31.4), (130.6, 151.0, -8.0, 50.6)]


def keyboard():
    """Every key, the rows from the back to the front. RETURN, which spans two, is with the third."""
    left = [(0, 0.0, [("ESCAPE/WP", 1.0), ("WILD CARD", 1.0), (None, 0.7)] + [(n, 1.5) for n in ("I", "II", "III", "IV", "V", "VI")]
             + [(None, 0.715), ("UNDO", 1.0), ("BACK- SPACE", 1.0)]),
            (1, 0.0, [(c, 1.0) for c in "\\1234567890-+^"]),
            (2, 0.0, [("TAB", 1.5)] + [(c, 1.0) for c in "QWERTYUIOP[]"]),
            (3, 0.0, [("CONTROL", 1.75)] + [(c, 1.0) for c in "ASDFGHJKL;'"] + [("RETURN", 1.75)]),
            (4, 0.0, [("SHIFT", 2.25)] + [(c, 1.0) for c in "ZXCVBNM,./"] + [("SHIFT", 2.25)]),
            (5, 0.2, [("LOCK", 1.0), (None, 1.97), ("space", 8.0)])]
    right = [(0, 0, "MOVE/COPY"), (0, 1, "STORE/GET"), (0, 2, "CLEAR"), (1, 0, "INSERT"), (1, 1, "PRINT"), (1, 2, "DELETE"),
             (3, 1, "up"), (4, 0, "left"), (4, 1, "HOME"), (4, 2, "right"), (5, 1, "down")]
    out = []
    for row, start, names in left:
        x = KEYS_X + start * U
        for name, units in names:
            if name:
                slate = name[0] in "IV" and units == 1.5
                out.append(Key(name, row, x, x + units * U, "slate" if slate else "grey" if len(name) > 1 and name != "space" else "key"))
            x += units * U
    return out + [Key(name, row, RIGHT_X + k * U, RIGHT_X + (k + 1) * U, "grey") for row, k, name in right]


def place(x, u, h=0.0):
    """A point of the keyboard: x across it, u up its slope, h off it."""
    a = math.radians(TILT)
    return KB_AT[0] + x, KB_AT[1] + u * math.cos(a) - h * math.sin(a), KB_AT[2] + u * math.sin(a) + h * math.cos(a)


def on_deck(x, y, z):
    """Where a point stands on the keyboard: x across it, u up its slope."""
    a = math.radians(TILT)
    return x - KB_AT[0], (y - KB_AT[1]) * math.cos(a) + (z - KB_AT[2]) * math.sin(a)


def key_top(key):
    """A key's top: its edges x0, x1, u0, u1, and a height for each u."""
    u, k = FIRST - U * key.row, KEY
    x0, x1 = key.x0 + k["gap"] + k["side"], key.x1 - k["gap"] - k["side"]
    u0, u1 = u - U / 2 + k["gap"] + k["front"], u + U / 2 - k["gap"] - k["back"]
    slope = math.tan(math.radians(LEANS[key.row]))
    return x0, x1, u0, u1, lambda v: HEIGHTS[key.row] + (v - u) * slope


# ---- The controller in its holder ------------------------------------------------------------------------------------
HOLDER = dict(x=(193.0, 288.0), trough=(204.6, 277.4), deep=13.0, pocket=(203.0, 279.0))     # on the keyboard's slope, beside it
POCKET = ((-31.6, -7.0), (-26.0, 12.4), (-24.4, 14.6), (-19.6, 15.2), (-18.4, 14.4), (-18.4, 2.0))   # what holds the controller's foot: u, h
PAD_SCALE = 1.04
PAD_AT = (241.0, 19.1, 13.9, 1.2)               # its keys' middle: x, u, h; how much steeper than the keyboard it lies
PLUG = dict(x=(228.0, 241.5), y=(112.0, 178.0), z=(43.0, 58.0))
CORD = dict(wire=1.8, coil=3.7, pitch=5.6, sides=5, steps=8, lead=30)
# The cord's way from the controller to its plug, after the first two points, which are the controller's own.
CORD_PATH = ((204.0, -14.0, 40.0), (214.0, -9.0, 14.0), (231.0, -4.0, 6.5), (240.0, 22.0, 6.0), (241.0, 70.0, 6.0), (242.0, 130.0, 6.0),
             (243.0, 176.0, 9.0), (240.0, 204.0, 30.0), (236.0, 198.0, 48.0), (235.0, 176.0, 50.5))

# ---- The television --------------------------------------------------------------------------------------------------
# In its own millimetres: x from its middle, y back from its front, z up from its foot.
TV = dict(half=320.0, high=407.0, wood=(14.0, 12.0), mould=12.0, inner=(-292.0, 163.0, 26.0, 381.0), glass=(-246.0, 122.0, 62.0, 345.0), corner=26.0, swell=7.0,
          recess=26.0, bulge=16.0, panel=(166.0, 294.0, 26.0, 381.0), split=256.0, buttons=(186.0, 229.0, 354.0, 14.0, 12), grille=(168.0, 250.0, 34.0, 176.0),
          knobs=((275.0, 356.0, "badge"), (275.0, 328.0, "knob"), (275.0, 299.0, "dash"), (275.0, 238.0, "knob"), (275.0, 216.0, "knob")),
          tail=(210.0, 40.0, 330.0), deep=(230.0, 320.0))
TV_SCALE, TV_AT = 0.44, (-10.0, 112.0, 102.6)

# ---- The data pack ---------------------------------------------------------------------------------------------------
PACK = dict(size=(100.4, 12.0, 63.8), seat=(-143.6, 10.8, 26.6))         # its width, thickness and height; the middle of its foot, in the shut drive

COLOURS = dict(case="#CDCCBE", side="#CBC9BE", low="#C1BFB4", band="#A09C8C", front="#929A84", line="#6D6A5F", crease="#A9A89C", vent="#94948B", window="#1B1A1C",
               inside="#141315", cage="#A7A392", key="#D6D5C7", keyside="#ABAA9B", grey="#979286", greyside="#777264", slate="#33343F", slateside="#24252D",
               ink="#2A2B36", white="#E6E6E2", well="#26252A", red="#D8262C", strip="#17161B", skirt="#858A77", jack="#2A292B", slot="#8B867E", plug="#857E72",
               cord="#918B80", core="#857F74", pad="#CCCBBD", padwell="#B8B6A9", padkey="#B2AFA5", fire="#7C7163", knob="#A9A79A", disc="#A6A9A2", black="#101013",
               wood="#4B332B", mould="#929A8E", mouldline="#63675F", surround="#1F1B1E", panel="#9DA79A", grille="#838B80",
               pack="#77797C", packdark="#34353A", label="#E2E2DC")

# ---- The atlas -------------------------------------------------------------------------------------------------------
# The controller's face and the swatches its parts take are where colecovision_layout.py has them, so colecovision.py builds it unchanged.
ATLAS = 2048
REGIONS = dict(top=(0, 0, 1426, 837), deck=(0, 846, 1184, 527), front=(1192, 846, 850, 264), vents=(1192, 1118, 518, 50), tv=(1434, 0, 610, 388), back=(1434, 396, 600, 112),
               right=(1434, 516, 513, 163), left=(1434, 683, 513, 155), pack=(1192, 1176, 330, 210), pad=(12, 1402, 1071, 504))
SWATCHES = {name: (1116 + 48 * (k % 8), 1640 + 48 * (k // 8)) for k, name in enumerate(COLOURS)}
PAD_SWATCHES = dict(case="pad", dull="padwell", grey="fire", gloss="knob", silver="disc", dark="black")     # the ColecoVision's names, in this card's colours

# ---- The screens -----------------------------------------------------------------------------------------------------
PICTURE_PX, FRAME_PX, PICTURE_AT = (256, 192), (272, 210), (8, 9)          # the machine's picture, and what the glass shows of its border
DOT = 2
SCREEN_PX = (FRAME_PX[0] * DOT, FRAME_PX[1] * DOT)                          # the video's frames and the glass's still

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 300                                    # 10 s
EJECTS = (4, 246)                               # EJECT, which lets the door fall open
DOOR = ((7, 18, 48, 58), (249, 260, 274, 284))  # it opens; it's open; it's pushed; it's shut
PACK_IN = (10, 20, 30, 46)                      # appears over the open door; shows its label; goes in; home
PACK_OUT = (258, 268, 274, 280)                 # lifted out; held; going; gone
RESET = (64, 286)                               # COMPUTER RESET, which starts what's in the drive, or the word processor
LOADED = 92                                     # the title
START = 114                                     # the fire button
GAME = 118
OVER = 244
RESTART = 290                                   # the word processor again
# How the ship is flown: the gates, each (the frame it's reached, how far to the side it stands), and the shots.
GATES = ((GAME, 0.0), (138, -30.0), (158, 44.0), (178, -52.0), (198, 12.0), (218, 62.0), (238, -24.0), (258, 10.0))
SHOTS = (126, 146, 166, 188, 206, 228)


def steer(f):
    """How far to the side the ship flies at a frame."""
    for (f0, x0), (f1, x1) in zip(GATES, GATES[1:]):
        if f0 <= f < f1:
            t = min(1.0, (f - f0) / (f1 - f0 - 4))
            return x0 + (x1 - x0) * t * t * (3 - 2 * t)
    return 0.0


def outlines(name):
    """A word's outlines from adam_lettering.svg: closed lines of (x, y down) points."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "adam_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z") if loop.strip()]
