"""The Acorn Electron card's measurements, shared by electron_print.py (which draws its printing), electron_screens.py (the
television's screens), electron_video.py (which draws the card's video) and electron.py (which builds it). Plain Python:
Blender's Python imports it too.

The set: an Acorn Electron with a Plus 1 on its back, a portable television behind them. Both are measured from six
photographs whose cameras were solved (Wikimedia Commons' Acorn Electron (1), Acorn Electron 4x3, Acorn Electron and Plus 1
and Acorn Electron (2225182042) and Acorn User's of August 1983 together, then Commons' Acorn Electron Tietokonemuseo from
their points; medians 0.15 to 0.6 mm), scaled by the keys' 19.05 mm pitch, their width by the 343 mm two museums record. The
side outline and the sockets are from the Centre for Computing History's photographs of its ends. The cartridge is
Acornsoft's, from the same museum's scan of one, scaled by the 22 contacts of another maker's board. The television is the
ZX Spectrum's card's (zx_spectrum_tv.py's, with its regions and swatches kept where zx_spectrum_layout.py has them), at
its real size on monitor_stand.py's plain stand, which lifts its whole screen over the computer.

Millimetres: x from the computer's middle (left to right), y back from its front, z up from the bottom of its case. The top
slopes up to CREASE and is level behind it (deck_z).

The words and the keys' legends are electron_lettering.svg (`outlines`), traced from the Tietokonemuseo photograph. Everything
printed is one texture (ATLAS square, REGIONS); `screen` is the glass with the start-up screen, the video's first frame.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import os
import re
from collections import namedtuple

import monitor_stand
import zx_spectrum_layout as ZX

# ---- The computer ----------------------------------------------------------------------------------------------------
WIDTH, DEPTH, HEIGHT = 343.0, 159.6, 50.7
CREASE, SLOPE = 114.5, 0.15                     # where the slope meets the level top (y), and how steep it is
SEAM = (15.7, 17.4)                             # the groove round it, between the base and the top
TAPER = 2.4                                     # how far its base leans in, down to the table, on every side
ROUND = 3.2                                     # its edges' rounding
JOINT = 150.9                                   # the joints between its middle and its smooth ends (x, either side)
FOOT = 3.0                                      # its feet: how far they lift it


def deck_z(y):
    """The top's height at y."""
    return HEIGHT + SLOPE * min(0.0, y - CREASE)


def profile(y0=0.0, y1=DEPTH, top=None):
    """The side outline, (y, z), its corners sharp: from y0 to y1, its top the computer's, or level."""
    t, (low, high) = TAPER, SEAM
    over = [(CREASE, HEIGHT), (y0, deck_z(y0))] if top is None else [(y0, top)]
    return [(y0 + t, 0.0), (y1 - t, 0.0), (y1, low), (y1, high), (y1, HEIGHT if top is None else top)] + over + \
        [(y0, high), (y0, low)]


# The keys, a pitch (U) apart. Each row's keys' tops: their front edge and their back, (y, z), and their skirts' front (y).
U = 19.05
KEYS_X0 = -143.7                                # the back row's left edge
TOPS = [((96.8, 56.1), (107.5, 56.5)), ((78.2, 53.7), (88.9, 53.9)), ((59.3, 51.2), (69.6, 51.7)), ((40.7, 49.2), (51.6, 48.2)),
        ((20.4, 45.6), (33.8, 46.4))]
SKIRTS = [92.8, 74.0, 55.2, 36.4, 17.6]
SKIRT_DEEP = 18.0
ROWS = [
    (0.0, [("escape", 1)] + [("d" + c, 1) for c in "1234567890"] + [("equals", 1), ("left", 1), ("right", 1), ("break", 1)]),
    (0.5, [("caps", 1)] + [(c, 1) for c in "qwertyuiop"] + [("up", 1), ("down", 1), ("copy", 1)]),
    (0.75, [("ctrl", 1)] + [(c, 1) for c in "asdfghjkl"] + [("semi", 1), ("colon", 1), ("return", 1.5)]),
    (0.75, [("shift", 1.5)] + [(c, 1) for c in "zxcvbnm"] + [("comma", 1), ("stop", 1), ("slash", 1), ("shift2", 1.5),
                                                             ("delete", 1)]),
    (3.75, [("space", 8)]),
]
Key = namedtuple("Key", "name row x w top skirt")            # x its middle, w its width in units


def keyboard():
    """Every key, the rows from the back to the front."""
    out = []
    for r, (offset, row) in enumerate(ROWS):
        x = KEYS_X0 + offset * U
        for name, w in row:
            out.append(Key(name, r, x + w * U / 2, w, TOPS[r], SKIRTS[r]))
            x += w * U
    return out


# The well the keys stand in: its outline (x, y), the edges between two rows at their skirts, and its depth under the top.
WELL = [(-72.6, 17.1), (81.1, 17.1), (81.1, 35.9), (138.2, 35.9), (138.2, 54.7), (128.5, 54.7), (128.5, 73.5), (133.0, 73.5),
        (133.0, 92.3), (142.8, 92.3), (142.8, 111.4), (-144.2, 111.4), (-144.2, 92.3), (-134.7, 92.3), (-134.7, 73.5),
        (-129.8, 73.5), (-129.8, 35.9), (-72.6, 35.9)]
WELL_DEEP = 7.0

BAND = dict(x=150.7, y=(115.0, 154.6))          # the dark band behind the keys
LINES = dict(x=-147.0, y=151.8, step=5.0, wide=0.55)            # the lines on it: one of each, and how far apart they are
LAMP = dict(x=-140.3, y=82.9, r=1.7)            # the caps lock's light

# ---- The Plus 1 ------------------------------------------------------------------------------------------------------
# A case of its own on the computer's back. Its two slots, side by side front to back, run in from its right end's joint, each
# under a sprung flap with a textured strip behind it.
PLUS1 = dict(y=(160.8, 251.0), top=50.2, x=(1.4, 149.4), flaps=((195.6, 213.0), (220.4, 238.0)), deep=30.0)
SOCKETS = [(-34.0, 41.0, 12.0), (-111.0, 55.0, 9.0)]             # in its back, on the seam: their middle (x), width, height

# ---- The cartridge ---------------------------------------------------------------------------------------------------
# Its front, x from its middle and z up from its foot; the label let into it, (x0, x1, z0, z1). It sits at the slot's outer end.
CART = dict(width=92.4, thick=15.0, height=70.5, label=(-43.7, 42.9, 19.4, 66.9), seat=23.0, x=101.6)

# ---- The television --------------------------------------------------------------------------------------------------
TV_AT, STAND_HIGH = (0.0, 282.0), 62.0          # the middle of its front in the set, and the height of the stand it's on
TV_SHORT = 0.6                                  # what is left of its case's depth behind its front

COLOURS = dict(case="#CAC2A6", front="#C2C4A6", key="#D8CFAF", keyfront="#CFCEA9", keyside="#AFA78B", ink="#26221E",
               brown="#7E5A30", band="#322D26", line="#655F53", words="#E8E6DF", acorn="#5C9A36", well="#6E6351", dark="#121110",
               lit="#FFCB2E", foot="#161616", label="#26282C", grid="#4C86A8", yellow="#E2CF3E", pin="#B9B4A6", flap="#BDB59A",
               shelf=monitor_stand.COLOUR)
SETS = ("frame", "mask", "tail", "knob")         # the television's swatches, where its own atlas has them

ATLAS = 2048
REGIONS = dict(top=(0, 0, 1590, 1168), tv=ZX.REGIONS["tv"], wood=ZX.REGIONS["wood"], fronts=(1000, 1178, 1040, 152),
               label=(1610, 1340, 430, 328), back=(1000, 1770, 1040, 158), right=(1000, 1936, 508, 105),
               left=(1516, 1936, 508, 105), front=(1700, 420, 112, 736))
SWATCHES = {name: (1700 + 60 * (k % 4), 40 + 60 * (k // 4)) for k, name in enumerate(COLOURS)}
SWATCHES.update({name: ZX.SWATCHES[name] for name in SETS})
FRONT_TALL = 10.4                               # how much of a key's front its cell in `fronts` shows
TALL = 52.0                                     # the height the ends' and the back's regions are drawn to

HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def front_cell(key):
    """A key's front in `fronts`: a row of cells for each row of keys."""
    x, y, w, h = REGIONS["fronts"]
    at = [round((key.x + side * key.w * U / 2 - KEYS_X0) / (15 * U) * w) for side in (-1, 1)]
    return (x + at[0], y + key.row * (h // 4), at[1] - at[0], h // 4)


def outlines(name):
    """A traced word's or legend's loops, [(x, down)], from electron_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "electron_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS.get(name, [])


# ---- The screens -----------------------------------------------------------------------------------------------------
PICTURE_PX = (320, 256)        # the Electron's picture
FRAME_PX = (384, 288)          # with what the glass shows of its border, the picture at PICTURE_AT
PICTURE_AT = (32, 16)
DOT = 2                        # a dot on the glass
SCREEN_PX = (FRAME_PX[0] * DOT, FRAME_PX[1] * DOT)              # the video's frames and the glass's still

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 330                   # 11 s
CART_IN = (8, 18, 34, 48, 54)  # appears; shows its label; comes down; its right end goes in first; home
RESET = 64                     # Control and Break, so the cartridge starts by itself
BANNER = 72                    # the machine's name alone, while its game loads
TITLE = 92
START = 118                    # the space bar
GAME = 122
LEFT = (136, 176, 218)         # Z and X steer the ship, held HELD frames
RIGHT = (154, 196)
HELD = 11
FIRE = (130, 148, 166, 186, 206, 226, 240)      # RETURN
CART_OUT = (254, 268, 280, 290)                 # out of the slot; held; goes
RESET_2 = 298                  # Break again, for BASIC
PROMPT = 306
