"""The BBC Micro card's measurements and timing, for bbcmicro.py (which builds it), bbcmicro_print.py (its printing) and
bbcmicro_video.py (its screen). Plain Python: Blender's Python imports it too.

A BBC Microcomputer Model B with a Microvitec Cub standing on its lid and a Viglen twin disc drive beside it, starting a
made-up game, Odyssey, from a floppy. Millimetres: x from the computer's middle (left to right), y back from its front
edge, z up from its case's underside.

The computer comes from five photographs whose cameras were solved together with it (medians 1.3 to 2.8 pixels), the
keys' 19.05 mm pitch giving the scale: Wikimedia Commons' "Acorn BBC Microcomputer.jpg", "BBC Micro left.jpeg" and "BBC
Micro rear.jpeg" (all public domain) and the Science Museum Group's two of its Model B. They make it 408 x 345 x 64; the
National Museum of Computing's own record says 410 x 345 x 66. The Cub is solved from the Science Museum Group's
photograph of the BBC's own and from "Acorn BBC Model B, with peripherals" on Commons, where one runs behind a Model B;
its scale from its width in the museum's record (352) and its tube's diagonal in Microvitec's service manual (335.4),
which agree within 3%. The Viglen is solved from the same museum's photograph of the BBC's accessories, its two
half-height 5.25-inch fronts (148 x 42 each) giving the scale.
"""

import math
import os
import re
from collections import namedtuple

# ---- The computer ----------------------------------------------------------------------------------------------------

HALF, DEPTH, TOP = 204.0, 345.0, 64.0           # half its width, at the seam; its lid's height
CREASE, SLOPE = 180.0, 0.15                     # in front of the crease the lid slopes down to the front
CORNER = 7.0                                    # its corners' radius, seen from above
EDGE = ((0.0, 6.0), (0.5, 3.0), (1.9, 1.0), (4.2, 0.0))           # the lid's round edge: how far in, and how far under its top
DRAFT = 2.0                                     # how far the lower half leans in under the seam, at the back; less where it's lower
SEAM = (12.0, 2.0, 51.0)                        # the seam: level to this y, then rising from this z to this one at the back
FEET = 3.0

OPENING = dict(x=183.0, y=(15.3, 167.4))        # the keyboard's opening in the lid
PLATE = 2.5                                     # how far under the lid the black plate lies
STRIP = dict(y=(138.8, 167.2), proud=1.2)       # the clear strip along the opening's back
GRILLE = dict(first=-174.2, pitch=6.45, count=7, width=2.9, y=(148.4, 164.4))
COVER = (-173.0, -150.5, 65.0, 118.0)           # the blank plate over the cartridge socket: x and y
LIGHTS = dict(first=-130.3, pitch=19.9, y=23.4, r=2.0)            # cassette motor, caps lock, shift lock
WORDS = ("british", "system")
OWL = dict(x=161.1, y=163.4, pitch=0.885)       # its first dot, and half the step from dot to dot

ANGLE = math.atan(SLOPE)


def lid(y):
    """The lid's height at y: flat behind the crease, which is a little round, and sloping in front of it."""
    low, high = CREASE - 7.0, CREASE + 7.0
    if y >= high:
        return TOP
    if y <= low:
        return TOP - SLOPE * (CREASE - y)
    return TOP - SLOPE * (high - y) ** 2 / 28.0


def seam(y):
    back, low, high = SEAM
    return max(low, low + (high - low) * (y - back) / (DEPTH - back))


# ---- The keyboard ----------------------------------------------------------------------------------------------------

U = 19.05                                       # a key's pitch
ESCAPE = -129.2                                 # Escape's middle, x
ROW = 110.4 / math.cos(ANGLE)                   # its row's middle, up the slope from the front edge
# A key's top: how far over the lid, and in from its foot, whose middle is `lead` in front of the top's.
KEY = dict(rise=5.5, gap=0.45, lead=1.9, side=3.2, front=4.4, back=0.8, r=1.6, hollow=0.7)
TRAVEL = 3.0

Key = namedtuple("Key", "name u row w tone")    # u: its middle, in keys from Escape's


def _keys(row, first, names, tone="black"):
    return [Key(name, first + k, row, 1.0, tone) for k, name in enumerate(names.split())]


def keyboard():
    return (_keys(-1, 2.25, "f0 f1 f2 f3 f4 f5 f6 f7 f8 f9", "red") + [Key("break", 12.25, -1, 1.0, "black")]
            + _keys(0, 0.0, "escape 1 2 3 4 5 6 7 8 9 0 minus caret backslash") + _keys(0, 14.0, "left right", "brown")
            + [Key("tab", 0.25, 1, 1.5, "black")] + _keys(1, 1.5, "q w e r t y u i o p at bracket pound") + _keys(1, 14.5, "up down", "brown")
            + _keys(2, -0.25, "caps ctrl a s d f g h j k l semicolon colon close") + [Key("return", 14.25, 2, 2.0, "black")]
            + [Key("shiftlock", -0.25, 3, 1.0, "black"), Key("shift", 1.0, 3, 1.5, "black")] + _keys(3, 2.25, "z x c v b n m comma stop slash")
            + [Key("rshift", 12.5, 3, 1.5, "black"), Key("delete", 13.75, 3, 1.0, "black"), Key("copy", 14.75, 3, 1.0, "brown")]
            + [Key("space", 6.75, 4, 8.0, "black")])


def foot(key):
    """A key's foot: its ends across, and its front and its back up the slope."""
    x, s = ESCAPE + key.u * U, ROW - key.row * U - KEY["lead"]
    return x - key.w * U / 2 + KEY["gap"], x + key.w * U / 2 - KEY["gap"], s - U / 2 + KEY["gap"], s + U / 2 - KEY["gap"]


# ---- The Cub ---------------------------------------------------------------------------------------------------------

MONITOR = dict(
    at=(0.0, 198.0), feet=8.0,                                    # its front's middle, on the computer's lid
    half=169.3, tall=271.4, r=6.0, lip=14.0,                      # its bezel's front frame
    groove=(4.0, 20.0), flange=dict(half=172.6, z=(-3.0, 274.0), y=39.0),         # the groove round it, and the frame behind
    case=dict(half=176.0, z=(-6.0, 276.4), y=365.7),
    recess=dict(half=162.4, z=(7.6, 264.4), deep=3.6, r=9.0),     # the bezel's face lies in behind its rim
    opening=dict(size=(306.0, 237.0), z=135.7, r=27.0, swell=5.0),
    glass=dict(size=(316.0, 246.0), y=14.5, bulge=11.0),
    badge=dict(x=(-132.0, -90.0), z=(-2.0, 12.2), out=3.0), light=dict(x=122.6, z=2.0, half=4.5, out=2.6),
    seam=72.7, slots=(((61, 115), (140, 193), (219, 272), (296, 348)), (254.5, 262.7)),           # its sides' slots, y and z
    low=(((228, 284), (293, 348)), (20.0, 28.2, 36.4, 44.5)))

# ---- The Viglen ------------------------------------------------------------------------------------------------------

DRIVE = dict(
    at=(-296.0, 160.0), size=(152.6, 244.6, 92.7), feet=2.0, r=3.0,               # its front's middle
    front=dict(half=74.0, z=(3.4, 87.4), deep=1.4), tall=42.0,    # the two fronts, let into the case, drive 0 the lower
    slot=dict(half=68.0, z=(24.4, 27.8), deep=150.0),             # from a front's foot
    hub=(36.0, 35.2, 6.4), handle=28.0, lamp=(-58.0, -49.0, 30.5, 36.0))

# ---- The floppy ------------------------------------------------------------------------------------------------------

DISK = dict(size=133.35, thick=1.6)
SEAT = (DRIVE["at"][0], DRIVE["at"][1] + 6.0 + DISK["size"] / 2, DRIVE["front"]["z"][0] + 26.1)    # its middle, when it's in

# ---- The printing ----------------------------------------------------------------------------------------------------

# `front` and the other "_front" tones are for the faces towards the viewer: the launcher's lights redden those, so they lean to
# green.
COLOURS = dict(case="#D0C5A0", front="#CFCE9E", under="#A59E86", plate="#2C2A28", black="#141414", key="#403C39", key_side="#1F1D1C",
               red="#D93A24", red_side="#A32718", brown="#5E5342", brown_side="#3A3226", cream="#EFE9D6", clear="#8C8877", strip="#393734", strip_front="#2F3631",
               bezel="#4C4739", bezel_front="#484A3A", groove="#1C1A19", cub="#BBB08B", cub_side="#BDB08A", viglen="#D3BC84",
               viglen_front="#5F5A42", lamp="#FF3A2A", unlit="#5A1718", lever="#2E2E33", mark="#C9C9C4", jacket="#1E1E21", foot="#1B1B1D")
ATLAS = 2048
REGIONS = dict(panel=(4, 4, 1830, 760), vig=(4, 774, 763, 464), bezel=(777, 774, 745, 597), cub_side=(1532, 774, 512, 440),
               disk_top=(1532, 1224, 300, 300), disk_bottom=(1532, 1534, 300, 300), side=(4, 1248, 690, 128), back=(4, 1386, 816, 128),
               badge=(830, 1386, 420, 142))
SWATCHES = {name: (1866 + 44 * (k % 4), 26 + 44 * (k // 4)) for k, name in enumerate(COLOURS)}

HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A legend's loops, [(x, y)] in millimetres, y up, from bbcmicro_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "bbcmicro_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS[name]


# The video's frames and the glass's still: the tube's lit face in the dark edge round it, and the computer's picture on that (40 of
# a line's 52 microseconds, and 250 of its 288 lines).
VIDEO_PX = (696, 542)
FACE = (35, 48, 661, 508)
PICTURE = (108, 78, 480, 400)

# -- The focused clip, in frames at FPS --------------------------------------------------------------------------------

FPS = 30
LENGTH = 480                     # 16 s
DISK_IN = (10, 20, 30, 40, 56)   # the floppy appears in front of drive 0; shows its label; levels at the slot; slides in
SHUT = (58, 68)                  # the lever turns down over the slot
BOOT = 80                        # Break, Shift held
READS = ((88, 150), (366, 378))  # drive 0's light on
BANNER = 86
TYPED = (98, 114)                # the disc's !BOOT file types CHAIN"ODYSSEY"
TITLE = (124, 148)               # the title's rows arrive
START = 196                      # the space bar starts the game
PLAY = 202
RESET = 358                      # Break, Control held
AGAIN = 364
OPEN = (384, 394)
DISK_OUT = (396, 418, 430, 440)  # it slides out; lifts, showing its label; is gone
FIRE = (214, 236, 258, 280, 302, 322, 340)
STEER = dict(x=((206, 222), (262, 290), (328, 344)), z=((232, 254), (298, 322)))
