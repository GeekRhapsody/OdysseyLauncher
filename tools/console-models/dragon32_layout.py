"""The Dragon 32 and Tano Dragon cards' measurements, shared by dragon32_print.py (which draws their printing), dragon32_screens.py
(the television's screens), dragon32_video.py (which draws the cards' videos), dragon32_tv.py (the television) and dragon32.py
(which builds them). Plain Python: Blender's Python imports it too.

The set: the computer with a portable television behind it. The two computers share a case (KINDS has what differs). It is
measured from six photographs whose cameras were solved together (Wikimedia Commons' Dragon 32 top view, Dragon 32
Tietokonemuseo, Dragon 32 and Dragon by Tano 64K computer, the Home Computer Museum's two; medians 0.4 to 0.8 mm), scaled by the
keys' 19.05 mm pitch, and Commons' photographs of its sides and back, straight on: 329 mm wide, 378 deep, 95 high (the museums'
322 to 325 x 375 to 380 x 90 to 98). The Tano's sides are from oldcomputers.net's two photographs, their cameras solved from the
same points. The cartridge is Dragon Data's Meteoroids (Commons), scaled by the chip on its board. The television is the one in
Dragon Data's photograph on the Dragon 32's box and in Tano's on its leaflet, without its name, at its real size, measured in
three of those photographs beside the computers, on monitor_stand.py's plain stand, which lifts its whole screen over the
computer.

Millimetres: x from the computer's middle (left to right), y back from its front, z up from the table.

The badges' words and the keys' legends are dragon32_lettering.svg (`outlines`). Everything printed is one texture a card (ATLAS
square, REGIONS); `screen` is the glass with the start-up screen, the video's first frame.

The focused clip's timing (frames at FPS) is shared with the videos, which follow it frame for frame.
"""

import os
import re
from collections import namedtuple

import monitor_stand

# ---- The case --------------------------------------------------------------------------------------------------------
WIDTH, DEPTH, HEIGHT = 329.0, 377.8, 94.5
LEAN = 3.6                                      # how far its sides lean in from the seam up to its top
FRONT, STEP, RIDGE = (1.9, 47.3), (163.7, 83.4), (172.3, HEIGHT)       # the slope's front edge (y, z), the step's foot and its top
CHAMFER, REAR = (330.2, HEIGHT), (376.8, 66.0)  # the top's back edge, and the foot of the slope behind it
SHELL = [(3.2, 14.2), (24.7, 14.0), (160.0, 34.8), (373.0, 35.9), (DEPTH, 57.5), REAR, CHAMFER, RIDGE, STEP, FRONT,
         (-0.8, 28.0)]
SEAM = [(-0.8, 27.2), (160.0, 56.2), (DEPTH, 57.6)]             # the groove between its two halves (y, z)
ROUND = 1.8                                     # its edges' rounding
BASE = dict(x=(143.5, 139.5), y=(24.0, 367.0), z=(6.0, 37.0), nose=(32.0, 363.5))    # the narrower part under it: its top, its foot
FEET = [(62.0, 118.0), (330.0, 118.0)]          # (y, x either side)

GROOVES = dict(first=213.4, pitch=6.06, wide=3.1, count=9, deep=1.3)                 # across the top, front to back
BADGE = (-144.5, 29.0, 182.3, 203.3)            # the badge, let into the top (x0, x1, y0, y1)
LETTERS_BACK = 205.0                            # where the badge's traced words count down from (y)
PANEL = (145.0, 19.0, 131.3)                    # the fine line round the keys (x either side, y0, y1)
VENTS = dict(x=(30.0, 118.0), y=(337.5, 366.5), count=9, wide=3.0, panel=(145.5, 315.7, 368.0))     # behind the top

# ---- The keys --------------------------------------------------------------------------------------------------------
U = 19.05
# Each row: its first key's middle (x), its middle (y), its tops' height and how deep they are, and its keys and how many units wide.
Row = namedtuple("Row", "x y z deep keys")
ROWS = [
    Row(-116.7, 107.2, 78.4, 10.6, [("d" + c, 1) for c in "1234567890"] + [("colon", 1), ("minus", 1), ("break", 1)]),
    Row(-126.3, 89.2, 74.0, 10.2, [("up", 1)] + [(c, 1) for c in "qwertyuiop"] + [("at", 1), ("left", 1), ("right", 1)]),
    Row(-121.4, 70.0, 70.4, 10.2, [("down", 1)] + [(c, 1) for c in "asdfghjkl"] + [("semi", 1), ("enter", 2), ("clear", 1)]),
    Row(-116.6, 51.8, 66.4, 10.2, [("shift", 1.5)] + [(c, 1) for c in "zxcvbnm"] + [("comma", 1), ("stop", 1), ("slash", 1),
                                                                                 ("shift2", 1.5)]),
    Row(-7.2, 32.4, 60.0, 11.0, [("space", 8)]),
]
LEGEND_Y = [106.6, 87.9, 68.8, 50.3]            # where each row's traced legends have their middle: 7 mm down
Key = namedtuple("Key", "name row x y z w deep")             # x and y its top's middle, w its width in units


def keyboard():
    """Every key, the rows from the back to the front."""
    out = []
    for r, row in enumerate(ROWS):
        x = row.x - row.keys[0][1] * U / 2
        for name, w in row.keys:
            out.append(Key(name, r, x + w * U / 2, row.y, row.z, w, row.deep))
            x += w * U
    return out


# The opening the keys stand in: its outline (x, y), and its depth under the slope.
WELL = [(-84.5, 21.6), (70.3, 21.6), (70.3, 40.2), (118.8, 40.2), (118.8, 58.1), (137.2, 58.1), (137.2, 78.4), (132.2, 78.4),
        (132.2, 97.0), (123.0, 97.0), (123.0, 116.5), (-128.4, 116.5), (-128.4, 97.0), (-137.5, 97.0), (-137.5, 77.6), (-132.8, 77.6),
        (-132.8, 40.6), (-84.5, 40.6)]
WELL_DEEP = 10.0


def slope_z(y):
    """The keyboard's slope's height at y."""
    (y0, z0), (y1, z1) = FRONT, STEP
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


# ---- The cartridge's slot, in the right side, and the cartridge ------------------------------------------------------
# The slot's housing stands out of the base: its outline at its top and its foot (y), how far out, its opening and the socket in it.
SLOT = dict(top=(149.4, 276.5), foot=(153.8, 269.8), x=160.5, z=(7.3, 36.0), y=(157.8, 268.7), open=(11.0, 35.0), deep=70.0,
            socket=(189.7, 239.0, 17.0, 27.5))
# The cartridge lies with its label up: its length going in (x), its width (y) and thickness; how far it stands out when home.
CART = dict(size=(78.0, 106.0, 19.0), proud=21.5, mouth=(66.0, 14.0), out=66.0)

# ---- The television --------------------------------------------------------------------------------------------------
# Its shape, x from its middle, y back from its front, z up from the table, drawn 380 wide. The real one is 348 mm wide, give or
# take 10, in the makers' photographs, their cameras solved from the computers; its 14-inch tube agrees. So it stands at TV_SCALE.
TV_SCALE = 0.92
TV = dict(width=380.0, height=368.0, foot=8.0, r=17.0, bezel=(-172.0, 172.0, 66.0, 356.0), sunk=5.0,
          glass=(-141.0, 141.0, 106.0, 324.0), corner=12.0, swell=5.0, recess=17.0, bulge=7.0, cabinet=95.0,
          tail=(155.0, 30.0, 335.0, 108.0), strip=(-150.0, 140.0, 16.0, 52.0), grille=(-110.0, 30.0, 24.0, 46.0))
TV_AT, STAND_HIGH = (0.0, 397.0), 73.0          # the middle of its front in the set, and the height of the stand it's on

# ---- The two machines ------------------------------------------------------------------------------------------------
# front: the case's colour on its front, greener, as the launcher's light reddens it there. letters: the prefix of its traced
# legends. rainbow: the colours across DRAGON, left to right (from, colour).
KINDS = {
    "dragon32": dict(
        label="Dragon 32", case="#C5BD9F", front="#BCC49F", letters="d", mark="#E2402C",
        rainbow=[(0.0, "#E23A22"), (0.2, "#E4452A"), (0.29, "#EA6A2A"), (0.4, "#F0B030"), (0.5, "#EDDC3A"), (0.58, "#D9DC44"),
                 (0.66, "#5FA865"), (0.75, "#2FA872"), (0.84, "#2B9E9C"), (0.93, "#2A9ADC"), (1.0, "#2A9ADC")]),
    "tanodragon": dict(
        label="Tano Dragon", case="#D0C9B3", front="#C9D2B4", letters="t", mark="#C8281E",
        rainbow=[(0.0, "#D0281C"), (0.21, "#D4301C"), (0.28, "#DA5A1C"), (0.35, "#E88A24"), (0.47, "#EBA02A"), (0.53, "#E8C030"),
                 (0.6, "#7CAE3A"), (0.67, "#2A9444"), (0.8, "#26924A"), (0.86, "#2C64B8"), (1.0, "#2C5CB0")]),
}
COLOURS = dict(key="#2B2B2E", keyside="#1D1D1F", ink="#EDEDE8", badge="#141416", well="#1A1916", dark="#0E0E0F", white="#ECEAE2",
               metal="#8E8E8C", gold="#B49A5C", cart="#232326", carttop="#2A2A2D", foot="#1B1B1C", set="#CCC7B8", bezel="#1B1C1E",
               strip="#17181A", shelf=monitor_stand.COLOUR)

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(top=(0, 0, 1400, 1612), right=(0, 1622, 970, 252), left=(980, 1622, 970, 252), front=(0, 1884, 850, 130),
               back=(860, 1884, 850, 156), tv=(1410, 0, 628, 610), tvtop=(1410, 620, 628, 110), cart=(1410, 740, 628, 462))
SWATCHES = {name: (1440 + 62 * (k % 9), 1236 + 62 * (k // 9)) for k, name in enumerate(["case"] + list(COLOURS))}
TALL = 97.0                                     # the height the ends' regions are drawn to
FRONT_TALL, BACK_TALL = 50.0, 62.0              # the front's and the back's (the base included)

HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A traced word's or legend's loops, [(x, down)], from dragon32_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "dragon32_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS.get(name, [])


# ---- The screens -----------------------------------------------------------------------------------------------------
PICTURE_PX = (256, 192)        # the video chip's picture
FRAME_PX = (304, 232)          # with what the glass shows of its border, the picture at PICTURE_AT
PICTURE_AT = (24, 20)
DOT = 2                        # a dot on the glass
SCREEN_PX = (FRAME_PX[0] * DOT, FRAME_PX[1] * DOT)              # the videos' frames and the glass's stills

# ---- The clip: frames at FPS (the videos follow them) ----------------------------------------------------------------
FPS = 30
LENGTH = 300                   # 10 s
OFF = 16                       # switched off, as the manual says to before a cartridge goes in or comes out
CART_IN = (22, 32, 42, 60)     # appears; shows its label; goes in; home
ON = 72                        # switched on, and the cartridge's game starts by itself
START = 104                    # the space bar
GAME = 108
UP = (118, 160, 204)           # the arrow keys steer, held HELD frames
DOWN = (138, 182, 222)
HELD = 13
FIRE = (128, 150, 172, 194, 214, 232)           # the space bar again
OFF_2 = 244
CART_OUT = (252, 268, 276, 284)                 # comes out; held; goes
ON_2 = 288                     # and on again, for BASIC
