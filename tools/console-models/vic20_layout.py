"""The VIC-20 card's measurements, shared by vic20_print.py (which draws its printing), vic20_screens.py (the television's
screens), vic20_video.py (which draws the card's video), vic20_tv.py (which builds the television) and vic20.py (which
builds the rest). Plain Python: Blender's Python imports it too.

The set: a Commodore VIC-20 in front, a portable television behind it on monitor_stand.py's plain stand. The VIC-20 is the
later model, with the rainbow on its badge and a round power socket. It is measured from six of the BnF's photographs of its
own (serial WG C 208488; Collection Charles Cros, public domain on Wikimedia Commons), their cameras solved together (medians
0.2 to 0.5 mm) and scaled by the keys' 19.05 mm pitch: 405 by 205 mm, where two museums record 403 by 204. The keyboard is the
Commodore 64's part, so its rows come from commodore_64_layout.py; the case is like the 64's but shallower and lower than that
file's, so its outline, its deck and the keys' places down it are its own. The television is the one behind a VIC-20 in a
photograph of a school science project of the mid-1980s (CC BY, only measured), sized by that computer and its tube (TV), and
the cartridge is from a photograph of a VIC-1212, scaled by its 22 contacts' 3.96 mm pitch.

Millimetres: x from the computer's middle (left to right), y back from its front, z up from the bottom of its case. Its
deck slopes: a place on it is (x, s, h), s up the slope from y = 0 and h off it (`deck_point`). The television has its own
frame, x from its front's middle, y back from its face, z up from its foot, drawn 418 wide; TV["scale"] brings it to its
real size.

The words and the keys' legends are vic20_lettering.svg (`outlines`), traced from the same photographs. Everything printed
is one texture (ATLAS square, REGIONS); `screen` is the glass with the start-up screen, the video's first frame (SCREEN_PX,
the video's size). REGIONS["fronts"] and the keys' two swatches are where the Commodore 64's atlas has them, as its
key_solid() and front_cells() put them there.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
import os
import re

import commodore_64_layout as C64
import monitor_stand

# ---- The computer ----------------------------------------------------------------------------------------------------
WIDTH, DEPTH, HEIGHT = 405.4, 205.2, 66.7
SEAM = 24.2                                     # the seam round it, between the base and the top
DECK, SLOPE = 45.1, math.atan(0.15)             # the deck's height at y = 0, and its slope
CREASE = 144.0                                  # where the deck meets the level top (y)
LEAN = [(0.0, 200.2), (SEAM, 202.7), (HEIGHT, 198.4)]      # half its width at each height: its ends lean in from the seam

LOWER = [(197.8, 0.5), (201.2, 1.7), (203.8, 4.0), (204.7, 6.9), (DEPTH, SEAM)]        # up its back, to the seam
BACK = [(203.4, 38.0), (201.0, 49.5), (198.7, 59.0), (195.7, 62.7), (191.5, 65.2), (186.5, 66.4), (180.5, HEIGHT),
        (CREASE, DECK + 0.15 * CREASE)]                                                  # and on over its top
FRONT = [(17.0, 47.6), (11.8, 45.7), (8.0, 43.6), (4.9, 41.0), (2.2, 37.4), (0.5, 32.6), (0.0, 28.4), (0.1, SEAM)]
CHIN = [(0.4, 20.0), (1.4, 15.0), (3.7, 10.4), (7.3, 6.1), (11.3, 3.1), (16.2, 1.2), (22.5, 0.5)]


def profile():
    """The side outline, (y, z): up the back, over the top, down the deck and the front's rounding to the base."""
    return LOWER + BACK + FRONT + CHIN


def deck_point(s, h):
    """(y, z) of the point s up the deck and h off it."""
    c, k = math.cos(SLOPE), math.sin(SLOPE)
    return s * c - h * k, DECK + s * k + h * c


# The keyboard is the Commodore 64's, its rows a pitch apart up this deck: TOPS, each row's keys' tops, from their front
# edge to their back, (s, h); SKIRTS, the front of their skirts.
U = C64.U
TOPS = {1: ((108.6, 12.6), (121.0, 12.1)), 2: ((89.0, 11.4), (101.4, 9.7)), 3: ((70.2, 11.5), (82.6, 8.4)),
        4: ((51.5, 12.2), (63.7, 9.0)), 5: ((33.3, 9.2), (42.9, 9.2))}
SKIRTS = {1: 103.4, 2: 84.3, 3: 65.3, 4: 46.2, 5: 27.5}


def keyboard():
    """Every key (commodore_64_layout.Key), at its place up this deck."""
    return [key._replace(top=TOPS[key.row], foot=(SKIRTS[key.row], C64.FEET)) for key in C64.keyboard()]


# The wells the keys stand in, (x, s) outlines: the main block's and the function keys'.
WELLS = [[(-137.8, 26.5), (35.0, 26.5), (35.0, 45.3), (116.0, 45.3), (116.0, 84.0), (120.8, 84.0), (120.8, 123.3),
          (-185.8, 123.3), (-185.8, 84.0), (-190.6, 84.0), (-190.6, 45.3), (-137.8, 45.3)],
         [(140.9, 45.3), (171.8, 45.3), (171.8, 123.3), (140.9, 123.3)]]
WELL = 9.0                                      # their depth

PLATE = dict(x=196.8, s=(18.4, 132.1), r=4.0)   # the line round the keyboard: half its width, its front and its back
RIBS = [162.3 + 4.03 * k for k in range(6)]     # the grooves across its top (y)
RIB = 1.9                                       # a groove's width
RIB_END = 60.4                                  # how far down its ends they go (z)
BADGE = dict(x=(-178.2, -67.6), y=174.5, h=11.1, rainbow=(-117.4, -103.3), stripes=(-4.2, 4.2))
POWER = dict(x=(136.7, 162.6), y=174.5, h=11.1, light=157.3, r=2.5, ring=4.2)

# The recess in its right end, (y, z), what's in it, and the openings in its back, (x0, x1, z0, z1).
RECESS = dict(y=(86.1, 190.8), z=(6.7, 30.4), depth=4.6, r=4.0, rim=2.0)
CONTROL = dict(y=(99.9, 120.3), z=(8.7, 20.4))
SWITCH = dict(y=(136.6, 149.6), z=(7.8, 21.9), out=1.6, rock=9.0)
SOCKET = dict(y=176.0, z=19.4, r=8.7)
SLOT = (18.9, 161.2, 9.1, 27.4)                 # the expansion port's
SLOT_DEEP = 48.0
CONNECTOR = dict(x=(33.1, 138.9), z=(15.3, 24.5), y=(160.0, 178.0))           # in it: its face the further back
SOCKETS = [(-0.6, 9.4, 10.4, 27.1), (-30.6, 9.3, 11.2, 27.1)]         # the round ones: middle, half width, foot, top
EDGES = [(-101.1, -51.3, 2.4, 14.0), (-187.2, -111.6, 2.4, 14.0)]     # the cassette's and the user port's
FOOT = 2.0                                      # its rubber feet: how far they lift it

# ---- The cartridge ---------------------------------------------------------------------------------------------------
# Its body, x from its middle, y back from its front, z up from its foot; its notch between two feet, and the board's edge
# standing out of it.
CART = dict(width=134.7, depth=73.3, height=15.0, slope=3.4, shoulder=10.0, label=(62.4, 9.4, 69.4),
            notch=(56.0, 6.0, 10.6), finger=dict(half=43.7, out=10.6, z=(8.2, 9.8), contacts=22, pitch=3.96))
CART_AT = (88.0, 180.0, 10.9)                   # where it sits in the port: its front's middle, at its foot

# ---- The television --------------------------------------------------------------------------------------------------
# How far behind the computer it stood isn't known, which leaves its width between 420 and 485 mm. At 435 its picture is 335 corner to
# corner, as a 13 or 14-inch tube's is, and the photograph still fits: hence the scale.
TV = dict(
    scale=1.04,
    width=418.0, z=(8.0, 286.0), r=13.0, face=26.0,             # its white front, and how deep it goes back
    bezel=(-186.0, 107.0, 31.0, 259.0), band=8.0,               # the dark frame let into it, (x0, x1, z0, z1), and its width
    glass=(-174.0, 90.0, 39.0, 246.0), recess=17.0, bulge=9.0, corner=16.0,
    dials=((163.0, 229.0), (163.0, 167.0)), plate=(66.0, 47.0), dial=(21.0, 5.0), knob=(12.5, 13.0),
    volume=(180.0, 123.0, 5.0, 7.0), speaker=(167.0, 64.0, 41.0),
    case=(202.0, 16.0, 279.0, 118.0), tail=(150.0, 34.0, 250.0, 158.0))      # the dark case behind it, then its tail:
#                                                             half its width, from z to z, how far back it goes
STAND_HIGH = 44.0                               # the stand it's on
TV_AT = (0.0, 310.0, STAND_HIGH)                # its face's middle, in the computer's (x, y, z): clear of the cartridge as it goes in

COLOURS = dict(case="#C4BE9F", front="#BCC1A0", key="#30281C", fkey="#B99A64", badge="#26231F", ink="#E9E6DC", dark="#131312",
               well="#15110D", port="#25272A", lit="#FF2A2A", unlit="#6A1414", connector="#1F5563", board="#26362B",
               gold="#C79A45", cart="#B3B09B", label="#C0BCA4", tan="#C08A3E", brown="#2A1D16", face="#BDBCAE",
               tv_front="#BCC6A6",               bezel="#181C1A", wall="#5B5D5A", tv_case="#2F2B27", chrome="#8C8F8E", knob="#141414",
               shelf=monitor_stand.COLOUR)
RAINBOW = ("#CF3A33", "#DD7A2C", "#E6D04A", "#4E9E63", "#4A7FD0")

ATLAS = 2048
REGIONS = dict(top=(4, 4, 1540, 778), fronts=C64.REGIONS["fronts"], right=(1464, 790, 578, 196),
               left=(1464, 992, 432, 146), back=(4, 1114, 1400, 236), seams=(1960, 992, 48, 200),
               tv=(4, 1358, 830, 552), cart=(912, 1358, 540, 294), finger=(1464, 1146, 440, 54))
SWATCHES = {name: (1572 + 40 * (k % 11), 24 + 40 * (k // 11)) for k, name in enumerate(COLOURS)}
SWATCHES.update({name: C64.SWATCHES[name] for name in ("key", "fkey")})

HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A traced word's or legend's loops, [(x, down)], from vic20_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "vic20_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS.get(name, [])


# ---- The screens -----------------------------------------------------------------------------------------------------
VIC_PX = (176, 184)            # the VIC's picture: 22 x 23 characters
FRAME_PX = (200, 208)          # with what the glass shows of its border, the picture at PICTURE_AT
PICTURE_AT = (12, 12)
DOT = (4, 3)                   # a dot on the glass: the VIC's are wider than they're tall
SCREEN_PX = (FRAME_PX[0] * DOT[0], FRAME_PX[1] * DOT[1])       # the video's frames and the glass's still

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 270                   # 9 s
POWER_OFF = 12                 # the switch, before the cartridge goes in
CART_IN = (18, 27, 38, 47, 58)  # appears; shows its label; levels and comes down behind the port; slides in until
POWER_ON = 64
TITLE = 70                     # the cartridge starts at once
F1 = 100                       # f1 starts the game
GAME = 104
LEFT = (114, 150, 182)         # Z and X steer the ship, held HELD frames
RIGHT = (130, 166)
HELD = 9
FIRE = (110, 124, 140, 156, 172, 188)       # the space bar
POWER_OFF_2 = 202
CART_OUT = (208, 219, 228, 238, 248)         # slides out; lifted; turned to show its label; goes
POWER_ON_2 = 254
BANNER = 260                   # the start-up screen is back
