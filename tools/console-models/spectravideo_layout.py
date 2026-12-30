"""The Spectravideo card's measurements, shared by spectravideo_print.py (which draws its printing), spectravideo_screens.py (the television's
screens), spectravideo_video.py (which draws the card's video), spectravideo_devices.py (the television, the cartridge and the joystick) and
spectravideo.py (which builds it). Plain Python: Blender's Python imports it too.

The set: Spectravideo's SV-318 of 1983, the first one, with its white panel and red joystick (the later SVI-318 MKII has a grey panel and a
black stick), and behind it the small white portable television of "The SV-318 System", the picture on the computer's own box. The computer
is measured from ten photographs whose cameras were solved together (Wikimedia Commons' and samdal.com's; medians 0.4 to 2.5 pixels). At
the service manual's 405 mm wide its keys come out 19.06 mm apart and its case 216 mm deep, where the manual has 218. The back and the
right side's photographs are partly the MKII's, whose case is the same.

The television's shape is that picture's, which is small; its size is a 12-inch tube's, and it has no name there or here. It's drawn at that size, on
monitor_stand.py's plain stand, which lifts its whole screen over the computer. The cartridge is measured in the slot, its length from a
photograph of its front. The badge is a public domain drawing of the real one (spectravideo_lettering.svg).

Millimetres: x from the computer's middle (left to right), y back from its front, z up from the table.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
import os
import re
from collections import namedtuple

import monitor_stand

# ---- The case --------------------------------------------------------------------------------------------------------
HALF, DEPTH = 202.5, 215.6
KINK = 142.0                                    # where the deck and the line between the case's halves stop rising
SEAM = (33.3, 45.9)                             # that line's height at the front, and from the kink back
LIP = 3.8                                       # the lower half's rim under it
DECK = dict(y=10.4, z=44.8, tilt=7.53)          # a point of the deck, and its slope
STEP = dict(foot=141.8, front=149.3, back=212.6, high=(74.9, 75.9), half_foot=196.2, half=194.0)     # the raised part behind
POCKET = dict(x=(50.0, 142.7), drop=2.5, lean=3.6)          # the cartridge slot's lower strip of it
FUNNEL = dict(x=(56.2, 136.5), y=(154.8, 180.3), door=(62.8, 129.7, 155.4, 176.4), deep=3.0, well=27.0)
VENTS = dict(x=(56.0, 136.2), y=184.0, step=4.98, count=6, wide=2.3)
TUB = dict(foot=6.0, half=(191.0, 196.0), front=(19.7, 5.5), back=(209.9, 213.0))                    # at its foot, and at its top
FEET = dict(x=142.0, y=(74.0, 196.0), r=10.0)
PANEL = dict(half=184.0, b=(5.2, 123.6), line=103.4)        # the keys' panel; b runs up the deck from DECK's point
BADGE = (-174.8, -84.9, 157.2, 173.6)

# The right side's sunk panel, and what's in it: y0, y1, z0, z1.
SOCKETS = dict(panel=(68.0, 197.0, 10.0), ports=((74.0, 94.0), (108.2, 128.2)), port_z=(15.0, 27.0), switch=(136.2, 158.4, 17.0, 24.5),
               power=(167.2, 192.4, 14.5, 30.2))
# The back's openings, x as seen from the front.
BACK = dict(vents=(72.4, 5.05, 18, 8.0, 29.0), openings=((-59.0, 38.0), (-136.0, -86.0)), z=(8.0, 26.0), din=(-155.0, 8.6, 8.0, 27.0))

# ---- The keys --------------------------------------------------------------------------------------------------------
PITCH = 19.06
ROWS_B = ((108.1, 116.5), (88.0, 98.3), (69.0, 79.4), (50.0, 60.4), (31.0, 41.4), (12.0, 22.5))      # each row's feet up the deck, the back one first
KEY = dict(high=3.0, inset=0.75, r=0.9)
Key = namedtuple("Key", "name row x0 x1")


def keyboard():
    """Every key, the rows from the back to the front."""
    out = [Key(f"F{k + 1}", 0, -170.0 + 33.1 * k, -148.3 + 33.1 * k) for k in range(5)]
    out += [Key(name, 0, x0, x1) for name, x0, x1 in (("STOP", 12.8, 34.4), ("CLS", 48.3, 63.3), ("INS", 67.4, 82.4), ("DEL", 86.6, 101.6))]
    wide = {1: (("ESC", -170.0, -155.3), ("back", 77.2, 101.9), ("SELECT", 113.0, 128.2)), 2: (("tab", -170.6, -146.0),),
            3: (("CAPS", -175.4, -160.2), ("CTRL", -156.3, -141.3), ("ENTER", 72.8, 102.5)), 4: (("SHIFT", -156.5, -132.2), ("SHIFT", 63.4, 88.3)),
            5: (("LEFT", -128.0, -113.1), ("RIGHT", -109.0, -94.0), ("space", -90.0, 20.6))}
    for row, x, names in ((1, -151.0, "1234567890-="), (2, -141.8, "QWERTYUIOP[]\\"), (3, -137.3, "ASDFGHJKL;'"), (4, -128.0, "ZXCVBNM,./")):
        out += [Key(name, row, x + PITCH * k, x + PITCH * k + 14.9) for k, name in enumerate(names)]
    return out + [Key(name, row, x0, x1) for row, keys in wide.items() for name, x0, x1 in keys]


def deck(y):
    """The deck's height, flat from the kink back."""
    return DECK["z"] + (min(y, KINK) - DECK["y"]) * math.tan(math.radians(DECK["tilt"]))


def seam(y):
    return SEAM[0] + (SEAM[1] - SEAM[0]) * min(1.0, max(0.0, y / KINK))


def place(x, b, h=0.0):
    """A point over the deck: b up its slope, h off it."""
    a = math.radians(DECK["tilt"])
    return x, DECK["y"] + b * math.cos(a) - h * math.sin(a), DECK["z"] + b * math.sin(a) + h * math.cos(a)


# ---- The joystick ----------------------------------------------------------------------------------------------------
# On the deck at (x, b): its round pad with an arrow at each side, a shallow ring round it, and the red stick, whose ball is 24 mm across.
STICK = dict(at=(145.6, 55.3), dish=(28.8, 24.2), pad=23.2, high=4.4, arrows=15.0, arrow_r=6.4, hole=6.4, ball=12.0, middle=34.6)

# ---- The cartridge ---------------------------------------------------------------------------------------------------
CART = dict(size=(65.0, 20.4, 79.0), seat=(96.3, 165.9, 18.0), r=5.0)          # its width, thickness and height; its foot's middle when it's in

# ---- The television --------------------------------------------------------------------------------------------------
# In its own millimetres: x from its middle, y back from its front, z up from the table.
TV = dict(half=188.0, high=288.0, r=(34.0, 12.0), face=(-168.0, 172.0, 24.0, 258.0), controls=(104.0, 172.0), glass=(-152.0, 92.0, 48.0, 231.0),
          corner=20.0, swell=6.0, bulge=9.0, recess=15.0, body=92.0, tail=(150.0, 128.0, 40.0, 236.0))
TV_DEEP = TV["body"] + 34.0                     # as far as it's drawn: it's cut short behind
TV_AT, STAND_HIGH = (0.0, 235.0), 79.0          # the middle of its front in the set, and the height of the stand it's on

COLOURS = dict(case="#CFCEB9", front="#DAF0C8", side="#C6C8B4", low="#BFC0AE", step="#CCD3B0", dim="#FFFBE2", under="#93A2A4", crease="#A5A59A", groove="#8E8D82", key="#33373C",
               keyside="#1F2226", ink="#ECECE6", mark="#3A3D42", pad="#37383B", padside="#222325", padlight="#56575B", hole="#0C0C0D", ball="#B8141C",
               vent="#A79F8C", door="#C5C6B4", well="#121314", red="#FF2A1E", lens="#5E1513", black="#0C0D10", silver="#8D9094",
               stripe_red="#E03A2A", stripe_orange="#F08A2C", stripe_yellow="#F2D84A", white="#ECECE6", socket="#1A1B1D", rubber="#2B2B2D",
               cart="#34343A", cartdark="#1C1C20", tv="#DFF2C2", tvside="#C1C2B0", surround="#4B4440", controls="#2E2622", tvblack="#141113", back="#8B8C86",
               shelf=monitor_stand.COLOUR)

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(top=(0, 0, 1932, 1030), right=(0, 1040, 950, 352), tv=(960, 1040, 630, 486), cart=(1600, 1040, 330, 401), carttop=(1600, 1451, 330, 104),
               back=(0, 1402, 940, 190), front=(0, 1602, 1932, 104))
SWATCHES = {name: (40 + 56 * (k % 32), 1750 + 56 * (k // 32)) for k, name in enumerate(COLOURS)}

# ---- The badge -------------------------------------------------------------------------------------------------------
PLATE_PX = (8.0, 994.0, 8.0, 200.0)             # the badge's edges in its drawing
PLATE_SILVER = (566.8, 977.7, 25.7, 181.7)
STRIPES = (("stripe_red", 119.4, 127.4, 65.9, 499.7), ("stripe_orange", 130.3, 138.4, 75.1, 490.5), ("stripe_yellow", 141.3, 148.3, 84.4, 481.3))
DOT_318 = (763.0, 82.8, 10.6)


def outlines(name):
    """Some of the badge's words from spectravideo_lettering.svg: closed lines of (x, y down) points."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "spectravideo_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z") if loop.strip()]


# ---- The screens -----------------------------------------------------------------------------------------------------
PICTURE_PX, FRAME_PX, PICTURE_AT = (256, 192), (296, 224), (20, 16)         # the machine's picture, and what the glass shows of its border
DOT = 2
SCREEN_PX = (FRAME_PX[0] * DOT, FRAME_PX[1] * DOT)                          # the video's frames and the glass's still

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 300                    # 10 s
BASIC = 12                      # the start-up screen gives way to BASIC
OFF = 32                        # the manual: switch off before a cartridge goes in
CART_IN = (34, 44, 54, 70)      # appears; shows its label; goes down; home
ON = 78                         # on again: the cartridge starts by itself
PRESENTS, TITLE = 82, 100
START = 120                     # the space bar
GAME = 124
OFF_AGAIN = 248
CART_OUT = (252, 264, 268, 277)              # drawn out; clear; held; gone
ON_AGAIN = 280
LOGO = ((283, "green"), (289, "yellow"), (295, "white"))                    # the start-up screen's three colours
# How the ship is flown: the stick held from a frame to a frame. And the space bar, which fires.
PLAYED = ((128, 140, "up"), (144, 158, "right"), (160, 178, "down"), (182, 194, "left"), (196, 210, "up"), (212, 226, "right"), (228, 240, "down"))
SHOTS = (142, 178, 210)
