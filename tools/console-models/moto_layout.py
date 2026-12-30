"""The Thomson MO5 card's measurements, shared by moto_print.py (which draws its printing), moto_screens.py (the television's screens),
moto_video.py (which draws the card's video), moto_devices.py (the television, the light pen and the cartridge) and moto.py (which builds it).
Plain Python: Blender's Python imports it too.

The set: Thomson's MO5 of 1984, the first one with its small flat keys, its light pen beside it on its curly lead, and one of Thomson's
portable colour televisions of that year, the C25 TF30, behind it at its real size on monitor_stand.py's plain stand, which lifts its whole
screen over it. The computer is measured from the Bibliotheque nationale de France's photographs of one (public domain, on Wikimedia
Commons): from above, from its right end and at an angle, their cameras solved together (medians 2.1, 0.8 and 4.9 pixels, at about 16 to the
millimetre), scaled by its published width, 291 mm. That makes it 189 mm deep, where 190 is published, and 49 high, where 51 is. The
cartridge's outline is the memory extension's in the same photographs. The pen is measured from two owners' photographs on Commons, the
television from its picture in the magazine Micro 7 of November 1984, which has Thomson's advertisement for the MO5 too. No source gives its
size, so its tube does, 25 cm from corner to corner: its small keys look the same as those of Thomson's 25 cm TF2501, another portable, and
take as much of its front.

Millimetres. The computer: x from its middle (left to right), y back from its front, z up from the table; its deck is a plane at TILT, where a
place is (x, b, h), b up the slope from the crease in front and h off it (place). The television: x from its middle, y back from its front, z up
from its foot, in units of TV_MM millimetres. The middle of its front's foot stands in the set at TV_AT, on the stand.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
import os
import re
from collections import namedtuple

import monitor_stand

HERE = os.path.dirname(os.path.abspath(__file__))


def outlines(name):
    """A name's loops from moto_lettering.svg, [(x, down)], where they stand on the machine."""
    with open(os.path.join(HERE, "moto_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'<path id="{name}" d="([^"]*)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()] for loop in d.split("z") if loop.strip()]


# ---- The case --------------------------------------------------------------------------------------------------------
HALF, DEPTH = 145.5, 189.2
EDGE = 141.0                                    # half the width of its top, inside the bevel along each side
TOP = [(0.0, 24.6), (15.7, 30.4), (119.4, 48.5), (181.2, 48.7)]              # the top's front edge, its two creases and its back edge, (y, z)
BEVEL = [(1.7, 20.2), (16.6, 25.6), (118.6, 43.8), (182.2, 43.1)]            # the bevel's foot, on its sides
SEAM = [(3.7, 13.8), (19.0, 19.2), (121.0, 36.9), (183.3, 36.9)]             # the line between the shells
LOWER = [(5.6, 9.0), (14.0, 2.6), (189.2, 2.6)]                              # the lower shell's nose and foot
UNDER, CHAMFER = 142.0, 6.6                     # half the width of its underside, and how high the bevel round it goes
FEET = ((-118.0, 22.0), (118.0, 22.0), (-118.0, 168.0), (118.0, 168.0))      # x and y; their radius
FOOT = 6.0

VENTS = dict(first=142.0, wide=4.0, pitch=8.0, count=5, floor=40.6, left=-128.2, right=-39.0)       # the slots from each side, back from the first
DOOR = dict(x=(-105.4, -50.9), y=(140.5, 167.5), edge=0.9, gap=1.3, hinge=42.0, middle=44.6)        # the cartridges', its two flaps meeting in a low ridge;
                                                # gap: how far their hinges are inside it
BUTTON = dict(x=(-122.7, -113.5), y=(141.0, 144.8), top=50.5)                # INITIAL PROG.
SOCKETS = ((141.9, 22.9), (162.7, 22.9))        # the light pen's and the recorder's, (y, z) on the right side
RELIEF = (114.0, 179.4, 12.6, 33.2)             # the raised line round them

# ---- The keys --------------------------------------------------------------------------------------------------------
TILT = 9.88                                     # the deck's slope
U = 15.98
KEY = dict(first=-115.78, back=82.75, rows=15.95, size=11.86, high=2.6, foot=-0.6, r=1.3)           # the first key's middle; the back row's b

Key = namedtuple("Key", "name x0 x1 b colour")


def keyboard():
    """Every key, by its French name."""
    out, half = [], KEY["size"] / 2
    middle = lambda n: KEY["first"] + U * n  # noqa: E731

    def row(n, first, names):
        for k, name in enumerate(names):
            x = middle(first + k)
            out.append(Key(name, x - half, x + half, KEY["back"] - KEY["rows"] * n, "key"))

    def wide(name, n, x0, x1, colour):
        out.append(Key(name, x0, x1, KEY["back"] - KEY["rows"] * n, colour))
    row(0, 0, ["STOP"] + list("1234567890-+") + ["ACC", "up"])
    row(1, 0, ["CNT"])
    row(1, 1.5, list("AZERTYUIOP/*") + ["left", "right"])
    row(2, 0, ["RAZ", "back"] + list("QSDFGHJKLM"))
    wide("ENTREE", 2, middle(12) - half, middle(12) - half + 19.9, "key")
    row(2, 14, ["down"])
    wide("shift", 3, middle(0) - half, middle(0) - half + 27.7, "yellow")
    row(3, 2.5, list("WXCVBN,.@"))
    wide("BASIC", 3, middle(11.5) - half, middle(11.5) - half + 27.7, "basic")
    row(3, 13.5, ["INS", "EFF"])
    wide("space", 4, -42.0, 18.2, "key")
    return out


def place(x, b, h=0.0):
    """A point over the deck: b up its slope from the crease in front, h off it."""
    a = math.radians(TILT)
    return x, TOP[1][0] + b * math.cos(a) - h * math.sin(a), TOP[1][1] + b * math.sin(a) + h * math.cos(a)


# ---- What goes with it -----------------------------------------------------------------------------------------------
CART = dict(wide=49.0, long=110.0, thick=20.0, seat=(-78.1, 154.6, 134.3), seam=7.8)                # its top's middle, in its slot; the seam: from its back
LABEL = dict(x=(-23.0, 23.0), z=(-59.0, -17.0))                              # on its front, from its middle and down from its top
PEN = dict(long=126.0, wide=12.6, high=10.4, tip=27.0, at=(161.0, 4.0), turn=2.0)                   # its cable's end, on the table; its turn from straight back
PLUG = dict(r=(7.4, 6.2, 3.4), long=(13.0, 21.0))                            # the DIN plug in the first socket: its body and its lead's sleeve
LEAD = [(148.0, 141.9, 22.9), (166.0, 141.9, 21.5), (171.4, 137.0, 15.0), (173.0, 124.0, 5.0)]     # the lead from its plug down to the table,
CURLS = [(173.0, 124.0, 4.4), (174.0, 90.0, 4.4), (174.0, 40.0, 4.4), (173.0, 6.0, 4.4), (167.5, -4.5, 4.4), (162.0, -3.5, 4.6), (161.0, 2.0, 5.2)]     # curling round to the pen
LEAD_R, CURL_R, CURL_PITCH = 1.6, 3.6, 3.4

TV = dict(half=357.0, frame=(150.0, 645.0), r=24.0, deep=34.0, glass=(-247.0, 247.0, 188.0, 568.0), corner=34.0, bow=3.0, recess=20.0, bulge=15.0,
          name=(-61.0, 61.0, 583.0, 599.0), trim=7.5, base=(338.0, 0.0, 150.0, 12.0), body=(348.0, 28.0, 652.0), tail=(210.0, 120.0, 500.0), steps=(34.0, 236.0, 420.0),
          panel=(16.0, 131.0), left=(-340.0, -248.0), smoked=(-248.0, -34.0), keys=(-34.0, 340.0), knob=(-286.0, 98.0, 15.0, 24.0))
TV_MM = 0.42
TV_AT, STAND_HIGH = (0.0, 208.0), 48.0          # its front's middle in the set, and the height of the stand it's on

COLOURS = dict(case="#3C3A35", front="#393732", side="#43423D", lower="#3A3934", under="#2C2B2B", seam="#232323", slot="#1C1C1C", floor="#292928", flap="#17181A", rim="#2B2B2A",
               key="#8E8574", keyside="#7C7465", keyfront="#756D5E", basic="#3A3634", basicside="#665F54", basicfront="#5A5349", yellow="#E9E46A", yellowside="#7C7465",
               yellowfront="#756D5E", white="#F1F1EC", ink="#3B3734", sign="#EDE76E", badge="#D3D977", accent="#A6A9A9", button="#E9E4CF", buttonside="#CFC9B2",
               black="#1A1A1B", metal="#B9BABB", relief="#383736", cart="#303031", cartside="#29292A", groove="#202021", labelblack="#141416", paper="#BFDCE6", rule="#4C86C6", arrow="#E8D533",
               pen="#C9CACB", pendark="#9FA0A2", tip="#202123", cord="#1B1B1D", tv="#37373A", tvtop="#414144", bezel="#1E1E20", trim="#85837E", panel="#A3A29D",
               smoked="#232326", tvkey="#1F1F21", funnel="#111113", shelf=monitor_stand.COLOUR)

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(top=(0, 0, 2040, 1324), tv=(0, 1332, 752, 680), right=(760, 1332, 832, 216), back=(760, 1556, 832, 148), front=(760, 1712, 832, 80), under=(1600, 1332, 440, 286),
               label=(1600, 1626, 368, 336), ribs=(760, 1800, 300, 180))
SWATCHES = {name: (1084 + 36 * (k % 14), 1816 + 36 * (k // 14)) for k, name in enumerate(COLOURS)}

# ---- The screens -----------------------------------------------------------------------------------------------------
SCREEN_PX = (704, 544)                                                       # the video's frames and the glass's still
PICTURE_BOX = (32, 32, 672, 512)                                             # where the 320 x 200 picture is on the glass, inside its border

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 366                                    # 12.2 s
CART_IN = (8, 18, 26, 46)                       # the cartridge appears over its slot, showing its label; turns; goes in
BOOT, TITLE = 48, 56                            # it takes over from BASIC; its title
START, GAME = 98, 102                           # the space bar
RUN = ((104, 160), (168, 234), (240, 306))      # the right arrow, held from and to
JUMPS = (120, 146, 184, 214, 252, 284)          # the space bar
CART_OUT = (312, 326, 334, 342)                 # drawn out; held; gone
RESET, BASIC = 348, 352                         # INITIAL PROG.; the start screen again
