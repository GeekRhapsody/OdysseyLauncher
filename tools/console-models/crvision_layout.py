"""The CreatiVision card's measurements, shared by crvision_print.py (which draws its printing) and crvision.py (which builds it). Plain
Python: Blender's Python imports it too.

VTech's first CreatiVision (1981), its two controllers in its top. Millimetres: x and y from the console's middle and front (left to right,
front to back), z up from its ends' lower front corners. Solved from Evan-Amos's photographs on Wikimedia Commons (public domain):
VTech-CreatiVision-Console-01 to -06 and -Side-01 gave their cameras and the console together (medians 1.8 to 3.4 pixels of 1,920), and
-Controller-1 and -Controllers a controller. They show a Dick Smith Wizzard: the same machine with a sticker and another badge.
CreatiVision-Console-Set (only measured) shows VTech's own, whose badge this is. No size is published: the scale is from the 40-pin chip on
its board and the controllers' connectors (2.5 mm a pin), which make it 350 mm across, give or take 2 in a hundred.

The console: a body with a raised front lip, the bay for the controllers behind it, then a deck that falls to the back; a post at each end of
it and an end piece with wood grain on it, all with the same bent outline (TOP, FOOT). The deck has the vents along its back and a sunk
strip with the slide, RESET, the name and the badge. The cartridge goes flat into the right end.

One texture (ATLAS square, REGIONS, each a window of the model in VIEWS, and SWATCHES).
"""

import os
import re

from colecovision_layout import plastic  # noqa: F401  (the light baked into dark plastic)

WIDTH, DEPTH = 350.0, 228.0
RIDGE = 93.5                                          # where the outline bends, y
TOP = ((0.0, 44.0), (RIDGE, 53.6), (DEPTH, 46.1))     # the posts' and the ends' top: (y, z)
FOOT = ((0.0, 0.0), (96.0, 9.0), (225.6, 2.4))        # and their foot
ENDS, POST = 165.9, 155.3                             # half the console less an end piece; less a post too
LOWER = 0.5                                           # how far the body's top is under the posts'
LIP, BAY = 7.7, (85.4, 80.5)                          # the front lip's depth; the bay's back: its edge on the deck, then the ledge's
LEDGE, FLOOR, DIVIDER = 36.9, 1.6, (14.0, 28.5, 33.7)   # the ledge's height, how far the bay's floor is over the foot, the divider's half width and its height at its two ends
BAY_FLOOR = (14.0, 83.0)                              # the bay's floor, y
STRIP = dict(x=144.0, y=(104.1, 130.6), deep=1.0)     # the deck's sunk strip
VENTS = dict(first=-134.2, pitch=9.915, count=28, width=5.0, y=(213.0, 226.2), deep=6.0)
SWITCH = dict(well=(-134.3, -101.8, 110.0, 125.4), slide=(-133.0, -108.0), tab=(-125.6, -119.6), travel=5.6)
RESET = dict(well=(-92.6, -65.8, 110.4, 126.0), key=(-91.2, -67.6, 111.4, 125.0), height=2.4)
BADGE = dict(recess=(107.3, 132.0, 108.0, 126.6), x=(109.8, 129.1), y=(110.2, 125.2), gaps=((115.4, 115.9), (122.0, 122.6)), r=3.2, height=1.1)
UNDER = dict(x=(152.6, 149.6), y=(97.0, 222.0), z=((97.0, 0.9), (222.0, -6.4)))   # the tray under the deck: half its width at its top and foot, its ends, its foot's (y, z)
FEET = dict(at=((-121.0, 20.0), (121.0, 20.0), (-118.0, 196.0), (118.0, 196.0)), r=6.5, tall=3.6)
SLOT = dict(frame=(109.6, 182.2, 28.6), flange=(104.7, 185.0), hole=(113.0, 179.7), up=(5.4, 26.6), fall=0.0565, out=1.2, deep=60.0)   # y, and z at the frame's front end; it falls to the back as the deck does
WOOD = dict(inset=2.4, r=3.4)

# The back, seen from behind (x to the left): the vents' panel, the plate with the socket.
GRILLE = dict(x=(-58.6, 140.6), z=(8.6, 34.2), first=137.7, pitch=9.92, count=20, width=5.7)
PLATE = dict(x=(-142.6, -72.6), z=(8.0, 36.4), din=(-117.3, 26.0, 7.6), screws=(-106.6, -128.2), lead=(-87.4, 10.6))
SEAM = 37.1                                           # the back's joint, z

# A controller in its own frame: a across from the console's middle, b up it from its front edge, c out of its keys' plane.
PAD = dict(at=(9.4, 46.9), lean=5.7, a=(1.0, 153.9), b=(-0.2, 75.0), top=0.6, foot=-16.8, r=2.2)
WINDOW = dict(a=(6.6, 99.4), b=(6.7, 68.6), floor=(94.6, 10.6, 64.6), rise=2.2, r=5.5)   # the keypad's raised frame, open at its inner end: outside; its keys' plate: a, b0, b1
KEYS = dict(a=84.4, b=56.3, across=13.9, along=12.9, size=(13.1, 10.2, 1.7), block=(8.9, 7.9, 0.6))
STICK = dict(at=(121.4, 36.0), mound=((20.0, 0.5), (18.2, 2.2), (17.2, 2.3)), hole=16.9, plate=(15.6, 1.0), shaft=(2.4, 15.0), tip=11.0,
             knob=((0.0, 14.2), (8.6, 14.2), (11.2, 15.2), (12.8, 17.4), (13.2, 19.4), (13.8, 20.2), (13.8, 26.3), (12.3, 28.8), (11.6, 28.8), (11.5, 28.2), (0.0, 28.2)), dot=(4.8, 28.9))
NOTCH = dict(a=(97.0, 123.0), top=-5.6, deep=1.8, button=(103.2, 117.6, -11.6, -4.6), out=0.5)   # in each long side: the fire button in it
CORD = dict(plug=(48.0, 73.0, 15.8), exit=(146.0, 58.0, -15.0), wire=1.9, coil=3.7, core=2.7, pitch=4.4, steps=9, sides=5)

CART = dict(size=(84.0, 64.0, 18.0), out=42.0, label=(56.0, 53.0), edge=5.0, ribs=5)     # along x, across, thick; how far it stands out seated; its label (along, across), how far from its outer end
CART_UP = 8.2                                         # a cartridge's foot in the slot, z at the slot's front end

YAW, PITCH = -21.0, 42.0                              # the card's turn (its right end to the viewer) and tip


def bent(line, y):
    """The height of an outline's line at y."""
    for (y0, z0), (y1, z1) in zip(line, line[1:]):
        if y <= y1:
            break
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def key_middles(side):
    """A keypad's keys: each one's name, kind and middle (a from the console's middle, b); side: -1 the left, 1 the right."""
    out = []
    for j, row in enumerate(LEGENDS[side]):
        for i, name in enumerate(row):
            letter = len(name) == 1 and name.isalpha()
            a = KEYS["a"] - KEYS["across"] * (i if side < 0 else 5 - i)
            out.append((name, "letter" if letter else "cream", side * a, KEYS["b"] - KEYS["along"] * j))
    return out


def outlines(name):
    """A legend's outlines from crvision_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "crvision_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z") if loop]


LEGENDS = {-1: (("1", "2", "3", "4", "5", "6"), ("cntl", "q", "w", "e", "r", "t"), ("left", "a", "s", "d", "f", "g"), ("shift", "z", "x", "c", "v", "b")),
           1: (("7", "8", "9", "0", "colon", "minus"), ("y", "u", "i", "o", "p", "retn"), ("h", "j", "k", "l", "semicolon", "right"), ("n", "m", "comma", "stop", "slash", "space"))}

COLOURS = dict(case="#474748", gloss="#424244", strip="#464647", bay="#3E3E3F", deep="#1B1B1C", ring="#262628", seam="#38383A", dark="#0E0E0F", pad="#434345", plate="#2B2B2D", rim="#3C3C3E", knob="#2D2D2F", mesh="#85857F", steel="#A9A7A2",
               cream="#EFD88A", tan="#AC895A", brown="#A0603C", digit="#9C5C34", ink="#2B2727", red="#DD553F", green="#A8E068", blue="#61ACE5", wood="#836135", woodDark="#4A331A", woodLight="#99733F",
               cord="#2F2F31", core="#1F1F20", cart="#343436", white="#E6E3DC", rubber="#333335", lit="#5E5E60")

ATLAS = 2048
VIEWS = dict(strip=(-STRIP["x"], STRIP["x"], *STRIP["y"]), wood=(-1.0, 229.0, -1.0, 55.0), back=(-155.4, 155.4, 3.0, 38.0), left=(-95.6, -5.6, 10.0, 65.2), right=(5.6, 95.6, 10.0, 65.2), mesh=(-12.0, 12.0, -12.0, 12.0),
             label=(-26.5, 26.5, 0.0, 56.0), grain=(0.0, 90.0, 0.0, 90.0))
REGIONS = dict(strip=(12, 12, 2024, 186), wood=(12, 222, 1380, 336), back=(12, 582, 1380, 155), left=(12, 761, 864, 530), right=(900, 761, 864, 530), mesh=(1416, 222, 240, 240), label=(1416, 486, 252, 266), grain=(12, 1315, 540, 540))
SWATCHES = {name: (600 + 48 * (k % 12), 1340 + 48 * (k // 12)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
