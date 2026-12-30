"""The TI-99/4A card's measurements, shared by ti99_print.py (which draws its printing), ti99_screens.py (the monitor's
screens), ti99_video.py (which draws the card's video), ti99_monitor.py (which builds the monitor) and ti99.py (which builds
the rest). Plain Python: Blender's Python imports it too.

The set: a Texas Instruments TI-99/4A, the silver and black one, TI's own 10-inch colour monitor behind it and one of its
joysticks (the Wired Remote Controllers) at its right. The computer is measured from seven photographs of one machine on
Wikimedia Commons (one from above, one from in front, five on a turntable), their cameras solved together (medians 0.2 to
0.6 mm) and scaled by the keys' 19.05 mm pitch: 378 by 260 mm, where TI has 381 by 259. Heights come from sweeping planes
through pairs of the photographs. The joystick is from two other photographs of it beside a computer, their cameras solved
on that computer's keys; the monitor's shape from one photograph, and its size from the Computer History Museum's record and
TI's own advertisement (MONITOR). All of these are only measured.

Millimetres: x from the computer's middle (left to right), y back from its front, z up from its case's foot, which FOOT
lifts off the table. The aluminium is level behind CREASE and slopes down to the front before it: deck(y) is its height. The
monitor and the joystick have their own frames. The monitor stands at its real size on monitor_stand.py's plain stand, which
lifts its whole screen over the computer.

TI's words are ti99_lettering.svg (`outlines`), from Commons' public domain drawings. Everything printed is one texture
(ATLAS square, REGIONS); `screen` is the glass with the title screen, the video's first frame (SCREEN_PX, the video's size).
"""

import os
import re

import monitor_stand

U = 19.05                                       # the keys' pitch

# ---- The computer ----------------------------------------------------------------------------------------------------
WIDTH, DEPTH, HEIGHT = 378.0, 260.0, 57.7
FOOT = 5.0
CREASE, SLOPE = 144.0, 0.26                     # where the deck starts down, and how fast it falls to the front
LIP = 4.2                                       # the aluminium's edge: how far down over the black case it comes
CORNER = 5.0
JOINT = (187.2, 189.7)                          # the gap between its two sheets (y)
VENTS = dict(x=(65.6, 177.6), y=[202.0 + 8.06 * k for k in range(7)], width=3.7)


def deck(y):
    """The aluminium's height at y."""
    return HEIGHT - SLOPE * max(0.0, CREASE - y)


SURROUND = dict(x=(-176.0, 55.8), y=(5.6, 126.2), r=6.0, depth=0.3)         # the black panel round the keys
WELL_DEEP = 9.0                                 # the stepped well in it that the keys stand in
WELL = [(-166.6, 14.6), (40.6, 14.6), (40.6, 33.0), (50.6, 33.0), (50.6, 71.0), (46.6, 71.0), (46.6, 89.2), (36.6, 89.2),
        (36.6, 108.0), (-171.6, 108.0), (-171.6, 89.6), (-162.0, 89.6), (-162.0, 71.6), (-157.2, 71.6), (-157.2, 52.6),
        (-166.6, 52.6)]
STRIP = dict(x=(-172.8, 50.5), y=(111.6, 121.4), dots=(39.2, (119.0, 114.6)))    # the card over the keys, and its two dots
OVERLAY = ["DEL", "INS", "ERASE", "CLEAR", "BEGIN", "PROC'D", "AID", "REDO", "BACK", "", "QUIT"]

# The keys: each row's middle (y), its keys' tops' height there, and its keys: (name, middle in units from KEY_1, its top's
# width).
KEY_1 = -162.9
KEY_TOP = (12.3, 12.0)                          # a key's top, across and back
KEY_FOOT = (8.9, 9.6, 7.7)                      # its foot: half its width, how far forwards and back of its middle
KEY_TILT = 0.21                                 # how fast a top falls to the front
ROWS = [
    (99.4, 48.3, [(c, k, None) for k, c in enumerate("1234567890=")]),
    (80.9, 43.9, [(c, k + 0.5, None) for k, c in enumerate("QWERTYUIOP/")]),
    (62.3, 39.7, [(c, k + 0.75, None) for k, c in enumerate("ASDFGHJKL;")] + [("ENTER", 10.75, None)]),
    (43.7, 35.8, [("SHIFT", 0.2, 14.8)] + [(c, k + 1.25, None) for k, c in enumerate("ZXCVBNM,.")] + [("SHIFT2", 10.5, 22.0)]),
    (25.0, 32.6, [("ALPHA", 0.23, None), ("CTRL", 1.25, None), (" ", 5.77, 144.0), ("FCTN", 10.24, None)]),
]
SHIFTED = dict(zip("1234567890=/;,.", "!@#$%^&*()+-:<>"))
# What each key's front has, for FCTN: a character, an arrow, or a dot (matching the strip's, or ENTER's).
FRONTS = {"W": "~", "E": "up", "R": "[", "T": "]", "U": "_", "I": "?", "O": "'", "P": '"', "A": "|", "S": "left", "D": "right",
          "F": "{", "G": "}", "Z": "\\", "X": "down", "C": "`", "ENTER": "olive", "CTRL": "red", "FCTN": "blue"}
FRONT_CELL = (17.8, 12.0)                       # a front as it's drawn: across, and down from its top

# The bay at the right: its opening, its floor (its height at y = 0 and its rise) up to a step, and the moulded sill at its
# back, which the module goes in under.
BAY = dict(x=(64.3, 178.3), y=(6.0, 179.5), r=6.0, floor=(18.5, 0.142), step=122.0)
SILL = dict(y=166.6, z=(52.4, 54.9))
PLATE = dict(x=(74.0, 161.0), y=(14.2, 23.2))   # the plate with Solid State Software
SLOT = dict(x=(66.0, 175.0), back=204.0, z=(36.0, 55.8))

# The command module where it sits: its front's top edge (y, z), its rise to the back, its front half's width, length and
# thickness, the lower half behind that goes into the slot; and how far out it slides, and lifts.
MODULE = dict(front=(129.2, 54.6), rise=0.065, x=120.4, width=104.4, length=35.6, thick=18.0, crown=(15.0, 1.2),
              tail=(99.0, 32.5, 7.0), out=50.0, lift=62.0)

LIGHT = dict(x=140.6, z=7.8, r=2.2, hole=3.2)   # the power light, sunk in its hole in the front
SLIDER = dict(x=(148.5, 168.0), z=(0.2, 12.2), out=1.0, on=3.0, ribs=8)      # the switch where it's off, and its travel
PANEL = (132.0, 171.0)                          # the panel they're in
SEAM = 7.0                                      # the case's joint in front (z), rising to the back
PORT = dict(y=134.4, z=18.0)                    # the joystick port, in its left side
GRILLE = dict(z=(33.5, 52.0), pitch=4.75)       # the slots across its back

# ---- The joystick ----------------------------------------------------------------------------------------------------
# x along it from its middle (the shaft's end negative), y across, z up from the table.
JOYSTICK = dict(foot=(114.0, 51.0), top=(110.0, 48.5), height=20.0, r=5.0, shaft=-23.0, collar=7.2, radius=(5.2, 3.9), tall=63.0,
                bar=(39.0, 12.5, 36.5, 2.6), at=(227.0, 60.0, 82.0), tilt=15.0)

# ---- The monitor -----------------------------------------------------------------------------------------------------
# Its shape, x from its middle, y back from its face, z up from its case's foot, drawn 282 wide; at: the middle of its face in the
# set. The real one is 295 mm wide by the Computer History Museum's record of a PHA 4100A (11 5/8 inches), and 294 in TI's
# advertisement, measured from the computer in front of it. So it stands at `scale`.
MONITOR = dict(at=(0.0, 312.0), scale=1.04, half=141.0, height=246.0, r=5.0, face=28.0, opening=(133.0, 45.0, 235.0),
               glass=(103.0, 57.0, 211.0), recess=20.0, bulge=7.0, foot=4.0,
               case=(138.0, 8.0, 243.0, 110.0), tail=(120.0, 20.0, 222.0, 190.0), knob=(117.5, 20.0, 6.0), toggle=(86.0, 17.0),
               lamp=(100.0, 17.0))
STAND_HIGH = 58.0                               # the stand it's on

COLOURS = dict(alu="#9D998B", edge="#C0BFAC", black="#232326", surround="#29292C", wall_in="#3D3D41", key="#2C2C2F", well="#0C0C0D", dark="#0A0A0A",
               side="#34342D", front="#18211F", ink="#EDEDE8", grey="#8B8E96", mark="#2B2B2D", card="#D9D6CB", red="#C8402F", blue="#8E9BB4",
               olive="#A9A542", module="#2E2E31", module_front="#222C2B", label="#101817", orange="#D4552B", lit="#FF3020", unlit="#4A1512",
               stick="#202024", stick_side="#1A2522", bar="#E0562A", cable="#18181A",
               frame="#AEAE93", frame_side="#A8A294", wall="#6E7073", mon_case="#3B3733", knob="#A29D92", shelf=monitor_stand.COLOUR)

ATLAS = 2048
REGIONS = dict(top=(4, 4, 1512, 1040), right=(1524, 4, 518, 120), left=(1524, 132, 518, 120), back=(4, 1052, 1134, 180),
               front=(4, 1240, 1134, 72), monitor=(4, 1320, 830, 724), label=(846, 1320, 628, 110), stick=(846, 1440, 550, 245),
               slider=(1484, 1320, 160, 100))
FRONTS_AT = (1148, 1052, 84, 57)                # the first key's front, ten to a row
SWATCHES = {name: (1546 + 40 * (k % 12), 282 + 40 * (k // 12)) for k, name in enumerate(COLOURS)}

HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A word's loops, [(x, y)] at their places on the deck, from ti99_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "ti99_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[(float(x), -float(y)) for x, y in (p.split(",") for p in loop.strip("M ").split())]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS[name]


def keys():
    """Every key: (name, middle x, middle y, its top's height there, its top's width)."""
    return [(name, KEY_1 + at * U, y, z, wide or KEY_TOP[0]) for y, z, row in ROWS for name, at, wide in row]


def front_cells():
    """Where each key's front is in the atlas."""
    x, y, w, h = FRONTS_AT
    return {name: (x + k % 10 * (w + 5), y + k // 10 * (h + 5), w, h) for k, name in enumerate(FRONTS)}


# ---- The screens -----------------------------------------------------------------------------------------------------
PICTURE_PX = (256, 192)        # the TMS9918A's picture: 32 x 24 characters
FRAME_PX = (284, 216)          # with what the glass shows of its border
DOT = 3
SCREEN_PX = (FRAME_PX[0] * DOT, FRAME_PX[1] * DOT)             # the video's frames and the glass's still

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 336                   # 11.2 s
POWER_OFF = 12                 # the switch, before the module goes in
MODULE_IN = (18, 27, 34, 44, 56)   # appears over the bay; waits; comes down on to its floor; slides into the slot
POWER_ON = 62
TITLE = 67                     # the title screen
ANY_KEY = 90                   # any key: the space bar
MENU = 94
TWO = 116                      # 2: the module's game
GAME = 121
STICK = ((128, 18, 1), (152, 26, -1), (184, 22, 1), (212, 16, -1))     # the joystick held: from, how long, up or down
FIRE = (134, 150, 166, 186, 204, 222)
POWER_OFF_2 = 246
MODULE_OUT = (252, 264, 274, 280, 290)       # slides out; lifts; waits; goes
POWER_ON_2 = 298
BANNER = 303                   # the title screen is back
