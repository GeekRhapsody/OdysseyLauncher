"""The Oric card's measurements, shared by oric_print.py (which draws its printing), oric_screens.py (the television's screens),
oric_video.py (which draws the card's video), oric_devices.py (the recorder and the television) and oric.py (which builds it).
Plain Python: Blender's Python imports it too.

The set: an Oric Atmos (1984) in front of a portable colour television, as in Electronics & Music Maker's photograph of May 1984, and a
cassette recorder made for home computers. The Atmos is measured from five photographs whose cameras were solved together (four of
the Science Museum Group's, one of HomeComputerMuseum's; medians 1.0 to 1.9 pixels, about 0.3 mm), scaled by the keys' pitch,
19.05 mm (its maker's leaflet: "typewriter style and pitch"): 278 mm wide, 172 deep, 54 high; a collector's list has 280 x 175 x 55.
The television is measured from the magazine's photograph by the Atmos in front of it; the recorder, Philips's D 6600/30P, from a
photograph straight down on it, scaled by the 42.5 mm between a cassette's hubs, and Radiomuseum's side view and its 115 x 188 x 30.

Millimetres. The Atmos is measured in its deck's own frame: x from its middle (left to right), s up the deck from its front edge, h
off it; place() stands that on the table (y back from its front, z up), its deck sloping up TILT degrees to the back. The recorder
and the television have their own frames (RECORDER, TV) and stand in the set at AT, at their real sizes: the television on
monitor_stand.py's plain stand, which lifts its whole front over the Atmos, the recorder beside the Atmos.

The keys' legends and the badge are oric_lettering.svg (`outlines`). Everything printed is one texture (ATLAS square, REGIONS);
`screen` is the glass with the start-up screen, the video's first frame.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
import os
import re
from collections import namedtuple

import monitor_stand

# ---- The Atmos -------------------------------------------------------------------------------------------------------
TILT = 10.7
# Its layers, each a ring round it: h, half its width, its front and back (s), its corners' radius.
SHELL = [(-13.0, 138.9, -17.8, 157.0, 5.0), (-10.4, 139.2, -18.0, 157.2, 5.0), (-8.4, 138.7, -17.0, 156.6, 5.0), (-6.7, 137.6, -14.6, 155.2, 4.6),
         (-5.7, 136.6, -11.4, 153.2, 4.2), (-5.4, 135.8, -7.8, 151.6, 3.8)]
RAISED = [(-7.0, 135.4, -3.4, 151.2, 2.6), (-0.9, 134.7, -0.5, 149.9, 2.4), (-0.2, 134.4, 0.1, 149.4, 2.2), (0.0, 133.8, 0.7, 148.8, 1.8)]
TRAY = [(-20.0, 135.0, -14.4, 153.4, 5.0), (-19.0, 137.2, -16.6, 155.6, 5.4), (-17.0, 138.0, -17.6, 156.8, 5.4), (-13.0, 138.2, -17.8, 157.0, 5.2)]
BOX = [(-14.0, -19.0), (145.0, -19.0), (144.6, -24.0), (140.4, -51.2), (-14.0, -22.3)]       # the deep part under it: (s, h)
BOX_X = 103.6
FEET = [(18.0, 88.0), (128.0, 88.0)]             # (s, x either side)
FOOT = 2.4

BAND = [(-134.6, 103.4), (134.6, 103.4), (134.6, 127.1), (-16.4, 127.1), (-36.2, 117.4), (-134.6, 117.4)]        # the shiny inlay
HOLES = dict(x=(-121.9, -38.0), s=(107.7, 146.2), columns=14, rows=7, r=0.95)
BADGE = (87.6, 131.2, 34.6, 16.6)                # its left and foot (x, s), its size
WORDS = [("POWER", -92.2), ("EXPANSION", -61.3), ("PRINTER", -17.5), ("TAPE", 18.6), ("RGB", 39.9), ("UHF", 86.2)]       # moulded along its back

# The opening the keys stand in (x, s), and its depth under the deck.
WELL = [(-118.2, 2.3), (128.1, 2.3), (128.1, 20.8), (117.8, 20.8), (117.8, 39.8), (127.6, 39.8), (127.6, 58.9), (132.6, 58.9), (132.6, 78.0),
        (123.4, 78.0), (123.4, 97.2), (-123.8, 97.2), (-123.8, 78.0), (-133.3, 78.0), (-133.3, 58.9), (-127.9, 58.9), (-127.9, 20.8), (-118.2, 20.8)]
WELL_DEEP = 10.4

U = 19.05
KEY_TOP = 13.6                                   # a key's top, across
ROW_S = (82.5, 63.4, 44.3, 25.5, 6.8)            # each row's tops' front edge; the back row first
TOP_DEEP, TOP_H = 13.2, (4.3, 3.2)               # a top, front to back, and its front and back edges' height
SPREAD = dict(x=1.9, front=4.2, back=0.4)        # how much wider the skirt is at its foot, KEY_FOOT under the deck
KEY_FOOT = 6.4
PRESS = 3.4
# name, row, its top's left edge, its top's width, its lower step's left and right edges (None: no step)
Key = namedtuple("Key", "name row x w step")
_ROWS = [(-121.2, "d1 d2 d3 d4 d5 d6 d7 d8 d9 d0 minus equals backslash"), (-111.5, "q w e r t y u i o p open close"),
         (-106.7, "a s d f g h j k l semi quote"), (-97.1, "z x c v b n m comma stop slash")]
KEYS = [Key(name, r, x + U * k, KEY_TOP, None) for r, (x, names) in enumerate(_ROWS) for k, name in enumerate(names.split())] + [
    Key("esc", 1, -131.0, KEY_TOP, None), Key("del", 1, 116.7, KEY_TOP, None), Key("ctrl", 2, -126.0, KEY_TOP, None),
    Key("return", 2, 104.6, 18.2, (99.7, 127.0)), Key("shift", 3, -123.1, 18.0, (-127.3, -100.7)), Key("shift2", 3, 95.9, 17.8, (90.2, 117.2)),
    Key("left", 4, -115.8, KEY_TOP, None), Key("down", 4, -96.7, KEY_TOP, None), Key("space", 4, -77.4, 145.4, None),
    Key("up", 4, 74.1, KEY_TOP, None), Key("right", 4, 93.1, KEY_TOP, None), Key("funct", 4, 112.2, KEY_TOP, None)]
RED = {"esc", "del", "ctrl", "return", "shift", "shift2", "left", "down", "up", "right", "funct"}
STEP_H = -0.9                                    # the lower step's height

# Its sockets, on the box's back: x, and how far down from the box's top edge (17 mm from the deck's plane).
BACK_TALL = 34.0
SOCKETS = dict(uhf=(87.5, 16.0), rgb=(39.6, 13.6), tape=(19.6, 13.6), dins=(12.2, 48.9, 7.0, 24.2), edge=(-93.8, -1.0, 7.0, 17.2), power=(-89.4, 10.4))


def place(x, s, h):
    """A point of the deck's frame on the table: (x, y, z)."""
    c, k = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
    return x, s * c - h * k - _ORIGIN[0], s * k + h * c - _ORIGIN[1]


def _origin():
    """The front of the case, and the table under its feet, in the turned deck's frame."""
    c, k = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
    return min(s * c - h * k for h, _, s, _, _ in SHELL + TRAY), 140.4 * k - 51.2 * c - FOOT


_ORIGIN = _origin()

# ---- The recorder ----------------------------------------------------------------------------------------------------
# x from its left, y back from its front, z up from the table.
RECORDER = dict(
    size=(115.0, 188.0, 30.0), plate=(0.5, 114.5, 18.0, 183.4), plate_z=26.4, r=2.4,
    speaker=(3.2, 111.8, 116.0, 181.4), mesh=2.4, counter=(2.4, 33.4, 110.0, 125.4), digits=(9.6, 20.6, 116.8, 120.2),
    lid=(2.4, 112.6, 31.7, 115.6), lid_plate=(4.4, 111.0, 37.2, 109.6), thick=2.4, open=50.0, window=(16.2, 99.4, 63.1, 92.4), well=15.0,
    hubs=((36.6, 77.2), (78.9, 77.2)), mic=[(8.6 + 5.6 * k, 28.6) for k in range(5)], light=(102.8, 28.8),
    keys=dict(at=[(6.5, 22.4), (23.5, 39.4), (40.7, 56.7), (58.0, 73.7), (75.0, 91.0), (92.2, 107.8)], y=(1.2, 14.4), z=(13.0, 25.6), nose=19.0,
              names=("STOP/EJECT", "REC", "PLAY", "REW", "FF", "PAUSE")),
    jacks=(137.0, 126.5))                        # EAR and MIC, on its left side
CASSETTE = dict(size=(100.4, 63.8, 10.2), above=98.0)           # w, d, thickness; how far out in front of the lid it waits

# ---- The television --------------------------------------------------------------------------------------------------
# x from its middle, y back from its front, z up from the table.
TV = dict(half=212.7, foot=12.0, height=293.5, cap=279.0, depth=95.0, tail=(150.0, 40.0, 270.0, 165.0),
          bezel=(-194.0, 132.0, 26.0, 271.0), bezel_r=24.0, tube=(-178.0, 106.0, 38.0, 251.0), corner=14.0, swell=5.0, recess=17.0, bulge=11.0,
          speaker=(142.0, 211.0, 172.5, 278.0), rules=(162.0, 131.8, 32.6), words=(("Volume", 166.6), ("Brightness", 157.4), ("Contrast", 148.2),
                                                                                     ("Colour", 139.0)),
          numbers=(124.0, 57.4), switch=(169.4, 204.4, 38.0, 43.8), light=(208.6, 41.2))
STAND_HIGH = 51.0                                # the stand it's on

AT = dict(recorder=(151.5, -18.0, 0.0), tv=(0.0, 192.0, STAND_HIGH))

COLOURS = dict(shell="#3E3E42", front="#3A4543", raised="#404044", wall="#525257", band="#1D1D21", hole="#141417", word="#2C2C30", key="#3B3B40",
               keyside="#2D2D32", keyfront="#2F3837", well="#0E1312", redkey="#E2502F", redside="#CB4126", tray="#FF6346", trayside="#B03822",
               ink="#F0EEE4", logo="#F4F4F0", slash="#E2452E", badge="#1D1D20", dark="#101012", metal="#A9A9A8", silver="#B9BBBE", lid="#C3C6C8",
               grille="#8E9093", black="#2B2B2E", gap="#45474B", chrome="#C6C8CB", chromefront="#9A9CA0", paint="#2A2A2D", cassette="#1F1F23",
               tvcase="#C9CAC4", tvfront="#B9C6BC", tvside="#313A3B", panel="#28302F", bezel="#19201F", switch="#C8432F", pale="#D9D9D4",
               shelf=monitor_stand.COLOUR)

# The narrow sides of the raised deck (wall) and of the red tray (trayside), and the gap round the recorder's lid, have a tone near what's
# beside them: a pixel wide in the grid, they'd break up into dots. Fronts are printed greener than
# tops (front, keyfront, tvfront, panel, bezel), as the launcher's light reddens them.

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(top=(0, 0, 1646, 1052), recorder=(1654, 0, 394, 644), cassette=(1654, 652, 394, 250), tv=(0, 1060, 800, 552), back=(808, 1060, 836, 137))
SWATCHES = {name: (832 + 52 * (k % 15), 1240 + 50 * (k // 15)) for k, name in enumerate(COLOURS)}

HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A legend's or a part of the badge's loops, [(x, down)], from oric_lettering.svg, in millimetres: a key's from the middle of its
    top's back edge, the badge's from its top left corner."""
    if not _PATHS:
        with open(os.path.join(HERE, "oric_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS.get(name, [])


# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 360                   # 12 s
EJECT = (4, 308)               # STOP/EJECT pressed, and the lid opens
LID_OPEN = ((8, 18), (312, 322))
LID_SHUT = ((48, 56), (342, 352))
TAPE_IN = (14, 23, 30, 44)     # appears, level; tips up as it slides into the lid; home
COMMAND = list(zip(("c", "l", "o", "a", "d", "quote", "quote"), (62, 66, 70, 74, 78, 85, 90)))       # CLOAD""
SHIFT = (81, 94)               # held for the two quotes
RETURN = 98
SEARCH = 101                   # Searching ..
PLAY = (106, 110)              # PLAY goes down, and stays down
LOADING = 124                  # Loading .. ODYSSEY B
TITLE = 150                    # it starts by itself
START = 178                    # the space bar
GAME = 182
UP = ((188, 202), (238, 250))  # the arrow keys held, from and to
DOWN = ((210, 228), (260, 276))
RIGHT = ((196, 214),)
LEFT = ((242, 258),)
STOP = 296                     # STOP/EJECT lets PLAY up
OFF = 300                      # its power is pulled out and put back: the screen's black, then it starts afresh
ON = 312
TAPE_OUT = (322, 334, 342)     # slides out; gone

# ---- The screens -----------------------------------------------------------------------------------------------------
PICTURE_PX = (240, 224)        # the Oric's picture; its dots are 1.2 times as wide as they're tall
FRAME_PX, PICTURE_AT = (300, 264), (30, 20)
SCREEN_PX = (800, 600)         # the video's frames and the glass's still
