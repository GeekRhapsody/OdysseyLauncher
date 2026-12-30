"""The TRS-80 card's measurements, shared by trs80_print.py (which draws its printing), trs80_screens.py (the display's screens),
trs80_video.py (which draws the card's video), trs80_devices.py (the display and the recorder) and trs80.py (which builds it).
Plain Python: Blender's Python imports it too.

The set, as in Radio Shack's own catalogue: a TRS-80 Model I with the numeric keypad (its 16K Level II model), its Video Display (the
first one, made by RCA) and a Realistic CTR-80 cassette recorder. The computer is measured from six photographs whose cameras were
solved together (Rama's three, two of a machine on a blue cloth and one from above, all on Commons; medians 0.7 to 2.3 pixels, about
0.4 mm), scaled by the keys' pitch, 19.05 mm: 419 mm wide, 206 deep, 82 high with its feet; the catalogue's 16 1/2 x 8 x 3 1/2 inches
is 419 x 203 x 89. The display is measured from five photographs solved together (medians 1.2 to 2.8 pixels), scaled by the
catalogue's 16 1/2 inches across; the recorder from photographs of all its sides, scaled by Radiomuseum's 140 x 248 x 64.

Millimetres. The computer stands on the table: x from its middle (left to right), y back from its front, z up. Its deck has a frame
of its own: s up the slope, h off it; place() stands that on the table. The display and the recorder have their own frames
(DISPLAY, RECORDER) and stand in the set at AT, at their real sizes: the display on monitor_stand.py's plain stand, which lifts its
whole front over the computer, the recorder beside the computer.

The keys' legends and the badges are trs80_lettering.svg (`outlines`). Everything printed is one texture (ATLAS square, REGIONS);
`screen` is the glass with the start-up screen, the video's first frame.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
import os
import re
from collections import namedtuple

import monitor_stand

# ---- The computer's case ---------------------------------------------------------------------------------------------
DEPTH = 206.0
FOOT = 7.0                                       # its feet, under a level base
TILT = 8.4                                       # the deck's slope
HALF, CHEEK = 204.6, 209.5                       # half its body's width, and half the width over the panels at its ends
SEAM = 30.0                                      # where its top half meets its bottom half
RIDGE, SHELF = (159.7, 78.9), (176.1, 54.2)      # the top of its slope, and the foot of the step behind it (y, z)
FRONT_R, BACK_R, BASE_R = 11.0, 12.0, 8.0        # its long edges' radii
CHEEK_Z, CHEEK_R = 53.2, 12.0                    # the end panels' top edge, and their corners
FEET = [(-137.0, 192.0, 34.0), (137.0, 192.0, 34.0), (-137.0, 20.0, 20.0), (137.0, 20.0, 20.0)]     # x, y, half its width

DECK_H = -1.3                                    # the silver slope, off the deck's own plane (the raised panel's top)
RIM = (-193.6, 193.6, 27.5, 161.0)               # the black rim let into it (x0, x1, s0, s1), its corners' radius, its height
RIM_R, RIM_H = 13.0, -1.7
PANEL = (-182.0, 180.0, 38.3, 147.0)             # the raised panel the keys stand in
PANEL_R = 9.0
BADGE = (-55.6, 54.2, 146.6, 159.4)              # the metal badge across its top edge
BADGE_BOXES = ((1.4, 34.6), (66.6, 41.4))        # its two black fields: from its left edge, their width
LED = (96.5, 65.0, 3.2)                          # the power light in its collar: x, s, the collar's radius

# ---- The keys --------------------------------------------------------------------------------------------------------
U = 19.05
ROWS = (122.2, 103.1, 84.0, 64.9, 45.8)          # each row's cell's front edge (s), the back row first
TOPS = ((126.4, 139.0), (107.0, 119.2), (88.0, 99.5), (69.4, 80.4), (50.4, 60.6))       # each row's tops, front to back
KEY_H, KEY_FOOT = 7.0, -8.0                      # the tops' height, and how deep their skirts go
TOP_IN = 3.2                                     # a top's sides, in from its cell's
WELL_DEEP = 12.5
PRESS = 3.6
Key = namedtuple("Key", "name row x units pad")
_LINES = [(-164.2, [(k, 1) for k in "d1 d2 d3 d4 d5 d6 d7 d8 d9 d0 colon minus break".split()]),
          (-174.6, [(k, 1) for k in "up q w e r t y u i o p at left right".split()]),
          (-170.7, [(k, 1) for k in "down a s d f g h j k l semi".split()] + [("enter", 2), ("clear", 1)]),
          (-170.7, [("shift", 1.5)] + [(k, 1) for k in "z x c v b n m comma stop slash".split()] + [("shift2", 1.5)]),
          (-122.4, [("space", 8)])]
KEYS = []
for _r, (_x, _keys) in enumerate(_LINES):
    for _name, _units in _keys:
        KEYS.append(Key(_name, _r, _x, _units, False))
        _x += _units * U
PAD_X, PAD_ROWS = 117.0, (112.9, 93.85, 74.8, 55.75)
KEYS += [Key("n" + name, r, PAD_X + c * U, 1, True) for r, line in enumerate(("789", "456", "123", ("0", "stop", "enter")))
         for c, name in enumerate(line)]
CREAM = {"enter", "nenter"}
WELLS = [[(-174.7, 122.2), (-174.7, 103.1), (-170.9, 103.1), (-170.9, 64.9), (-122.6, 64.9), (-122.6, 45.7), (30.2, 45.7), (30.2, 64.9),
          (77.8, 64.9), (77.8, 84.0), (96.4, 84.0), (96.4, 103.1), (92.3, 103.1), (92.3, 122.2), (83.6, 122.2), (83.6, 141.5), (-164.4, 141.5),
          (-164.4, 122.2)],
         [(116.8, 55.5), (174.3, 55.5), (174.3, 132.2), (116.8, 132.2)]]


def cell(key):
    """A key's cell in the deck's frame (x0, x1, s0, s1), and its top's front and back (s)."""
    s = PAD_ROWS[key.row] if key.pad else ROWS[key.row]
    a, b = (s + 4.4, s + 16.2) if key.pad else TOPS[key.row]
    return key.x, key.x + key.units * U, s, s + U, a, b


def place(x, s, h):
    """A point of the deck's frame on the table: (x, y, z)."""
    c, k = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
    return x, s * c - h * k - 11.0, s * k + h * c + 48.0 + FOOT


# Its back: 33 ventilation slots over the shelf's round edge, a quarter of an inch apart; the sockets and the power button at the
# user's right; the expansion port's door at the left.
SLOTS = dict(x0=-101.6, pitch=6.35, count=33, w=3.3, y0=187.4, z0=37.8)
SOCKETS = dict(x=(106.0, 201.0), z=(22.3, 44.6), din=(185.0, 158.0, 130.0), din_z=34.4, r=7.3, button=113.5)
DOOR = (-195.5, -105.5)

# ---- The display -----------------------------------------------------------------------------------------------------
# x from its middle, y back from its front, z up from its silver case's foot, which stands on a plinth.
DISPLAY = dict(
    half=209.5, depth=298.0, back_half=186.6, front_h=284.0, back_h=302.0, top_y=209.0, plinth=(150.0, 12.0), corner=11.0,
    lid=(-187.5, 187.5, 14.0, 92.0), opening=(-198.6, 197.0, 39.5, 296.0), opening_r=14.0, sunk=5.0,
    mask=(-182.0, 93.0, 56.4, 269.5), mask_r=5.0, tube=(-172.5, 85.8, 60.0, 267.0), tube_r=32.0, swell=9.0, recess=20.0, bulge=13.0,
    panel=(102.6, 179.0, 54.4, 229.8), panel_r=4.0, badge=(111.4, 170.2, 142.0, 220.9), power=(140.6, 246.4, 7.8, 4.4),
    word=(140.4, 265.0), knobs=((113.0, "C"), (140.0, "B")), socket=(166.2, "V"), knob_z=21.0, knob_r=6.4, letter_z=31.6,
    grille=(-144.6, 6.35, 33, 3.4, 1.5, 33.3))   # its first slot's middle, their pitch, number and width, their foot and head
STAND_HIGH = 44.0                                # the stand it's on

# ---- The recorder ----------------------------------------------------------------------------------------------------
# x from its middle, y back from its front, z up from the table.
RECORDER = dict(
    half=70.0, depth=248.0, foot_half=61.0, band=(13.0, 38.0), low=46.0, high=62.0,
    keys=dict(x0=-59.7, pitch=19.9, w=19.8, y=(2.0, 25.0), z=(30.0, 47.0), names=("RECORD", "REWIND", "PLAY", "FAST-F", "STOP", "EJECT")),
    strip=(-59.0, 59.0, 29.0, 34.0), panel=(-59.0, 59.0, 29.0, 58.4), mic=(-57.6, -40.0, 38.6, 55.0), light=(45.0, 50.0),
    lid=(-62.0, 62.0, 62.0, 138.0), thick=2.2, open=58.0, window=(-59.0, 59.0, 66.4, 134.2), well=(-54.0, 54.0, 66.0, 134.4), floor=43.0,
    hubs=((-21.25, 95.0), (21.25, 95.0)), speaker=(-58.0, 56.0, 143.0, 240.0), holes=(15, 13, 1.75), counter=(-2.0, 24.0, 143.0, 153.0),
    handle=(62.0, 14.0, 26.0))
CASSETTE = dict(size=(100.4, 63.8, 10.2), above=78.0)

AT = dict(recorder=(296.0, 4.0, 0.0), display=(0.0, 237.0, STAND_HIGH))

COLOURS = dict(case="#999A91", front="#96A5A2", side="#8B8D8B", groove="#8F918F", seam="#6C7977", cheek="#939593", slot="#2F3131", rim="#363433",
               rimwall="#8C8E8C", panel="#393736", panelside="#403E3D", well="#0D0D0D", key="#3A3836", keyside="#1B1B1A", keyfront="#1C2626", cream="#E9DBBD", creamside="#B4B08C",
               ink="#F4F1E4", creamink="#3A3632", badge="#D6D7D0", plate="#CCDFDD", badgeblack="#2D2C2B", dark="#101010", led="#6E1F1D", lit="#FF3A2C", metal="#B9BABA",
               display="#999A91", dispfront="#8A9997", dispside="#8B8D8B", ledge="#6E7771", lid="#7E7265", black="#29292A", blackfront="#212C2E",
               mask="#171E1F", masklow="#343736", button="#B9482C",
               recorder="#2B2C2E", recside="#1F2424", rectop="#303133", grille="#131415", window="#26282B", steel="#C4C5C3", steelfront="#A2B4A6", red="#D23A2C",
               reckey="#222727", floor="#17181A", orange="#C46A34", cassette="#1D1D20", lead="#4A4B4C", shelf=monitor_stand.COLOUR)

# Fronts are printed greener than tops (front, keyfront, dispfront, blackfront, recside, steelfront), as the launcher's light reddens them. The sides
# too narrow to draw in the grid have a tone near what's beside them (groove, rimwall, panelside, ledge), or they'd break up into dots.

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(deck=(0, 0, 1640, 697), back=(0, 705, 1640, 184), shelf=(0, 897, 1640, 118), display=(0, 1023, 1000, 744),
               recorder=(1648, 0, 392, 694), cassette=(1648, 702, 392, 250), end=(0, 1775, 880, 197), front=(1008, 1240, 1032, 116))
SWATCHES = {name: (1040 + 52 * (k % 19), 1060 + 50 * (k // 19)) for k, name in enumerate(COLOURS)}

HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A legend's or a badge word's loops, [(x, down)], from trs80_lettering.svg, in millimetres: a key's from the middle of its top's
    back edge, a badge's from its top left corner."""
    if not _PATHS:
        with open(os.path.join(HERE, "trs80_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS.get(name, [])


# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 360                   # 12 s
EJECT = (4, 306)               # EJECT pressed, and the lid opens
LID_OPEN = ((8, 18), (310, 320))
LID_SHUT = ((48, 56), (342, 352))
TAPE_IN = (14, 23, 30, 44)     # appears, level; slides in under the lid and drops onto the hubs; home
PLAY = (61, 65)                # PLAY goes down, and stays down
COMMAND = [("c", 72), ("l", 76), ("o", 80), ("a", 84), ("d", 88)]
ENTER = 94
LOADING = 98                   # the asterisks, top right
LOADED = 142                   # READY
RUN = [("r", 146), ("u", 150), ("n", 154)]
ENTER2 = 160
TITLE = 163
START = 186                    # the space bar
GAME = 190
UP = ((196, 210), (244, 256))  # the arrow keys held, from and to
DOWN = ((218, 236), (266, 280))
RIGHT = ((204, 222),)
LEFT = ((248, 264),)
STOP = 296                     # STOP lets PLAY up
OFF = 300                      # its power is switched off and on again, at its back: the screen's dark, then it asks afresh
ON = 312
SIZE = 316                     # MEMORY SIZE?
ENTER3 = 330
TAPE_OUT = (322, 334, 342)     # lifts and slides out; gone

# ---- The screens -----------------------------------------------------------------------------------------------------
PICTURE_PX = (384, 192)        # 64 x 16 characters of 6 x 12 dots; its graphics are 128 x 48 blocks of 3 x 4
SCREEN_PX = (800, 640)         # the video's frames and the glass's still
PICTURE_BOX = (76, 70, 724, 570)               # where the picture is on the glass
