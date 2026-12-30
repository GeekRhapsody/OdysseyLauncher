"""The Arcadia 2001 card's measurements, shared by arcadia_print.py (which draws its printing) and arcadia.py (which builds it). Plain
Python: Blender's Python imports it too.

Emerson's Arcadia 2001 (1982), its two controllers lying in its top. Millimetres: x and y from the console's middle and front (left to right,
front to back), z up from the foot of its wooden band. Solved from Evan-Amos's photographs on Wikimedia Commons: Emerson-Arcadia-2001-Console-02,
-03 and -04 (public domain) and Emerson-Arcadia-2001 (only measured) together gave their cameras and the console, to 1.1 to 2.0 pixels (median) of
1,920. Scaled to its 11.5 inches across (Video Games, December 1982: 11 1/2 by 7 by 3 inches; it comes out 177 mm deep, 7 inches). A controller was measured from Controller-01 and -02 (public domain), its size from where one lies in the console in two of the
other photographs. The cartridge is the short one, its proportions from Mitch Mastroni's photographs on Commons (only measured), its width from the slot.

The console: a brown case in a wood grain band. Its middle block rises from the front at ten degrees, then runs level: in the slope are sunk the
grille and the silver panel, on the level stands the cartridge slot's frame, two flaps closing it. A cheek at each end has the same outline;
between them and the block lie the two bays, level and open at the back, a controller in each. The cords come out of the band's back.

One texture (ATLAS square, REGIONS, each a window of the model in VIEWS, and SWATCHES).
"""

import math
import os
import re

from colecovision_layout import plastic  # noqa: F401  (the light baked into dark plastic)

WIDTH, DEPTH, CORNER, BAND = 292.0, 177.0, 8.5, 17.1
# The case over the band, inset from it: (z, how far in). A ledge, then the walls lean in.
WALL = ((BAND, 0.0), (18.0, 2.8), (52.0, 8.4))
EDGE, EDGE_TOP = (2.6, 17.6), 6.0                     # the front edge's slope: its foot (y, z), and where it meets the top
SLOPE = ((0.0, 19.4), (116.9, 39.85))                 # the top's outline: up from the front, then level
LEVEL = 40.6
BLOCK, CHEEK = 61.2, 131.5                            # half the middle block's width; the cheeks' inner faces
FLOOR, RIM = 19.9, 12.4                               # the bays' floor, and their front edge

# The silver panel: half its bed's width, the bed's two ends along y, then the panel's half width, its two ends (y, z), its corners.
PANEL = dict(bed=(54.3, 55.0, 116.4), half=51.4, front=(58.4, 26.63), back=(112.88, 37.57), r=1.4)
GRILLE = dict(bed=(53.7, 12.8, 47.8), half=49.6, y=(17.5, 43.7), deep=1.6, count=33, pitch=2.985, slot=(1.25, 1.5))   # a slot's width, how far it ends from the floor's edge
BUTTONS = dict(frame=(-44.8, 43.8, 5.35, 20.85), cuts=(-30.0, -14.3, 1.3, 17.1), x=(-36.9, -21.7, -6.4, 8.85), v=13.7, r=5.6, top=1.9)   # on the panel: x, and v up it from its front edge
POWER = dict(box=(19.6, 42.4, 8.3, 19.25), top=2.9, hole=0.6, travel=1.6)
LIGHT = dict(x=38.4, v=50.5, r=2.3, top=1.7)
FRAME = dict(foot=(52.9, 125.2, 157.25), crest=(51.0, 128.6, 155.3), top=43.6)      # the slot's: half its width and its two ends
SLOT = dict(x=49.7, y=(129.9, 154.0), flap=39.2, floor=1.0)

BASE = -18.0                                          # the underside: a tray whose walls slope in to UNDER (half its width, its two ends) this far down
UNDER = (130.0, 25.6, 169.0)
FEET = dict(at=((-119.4, 43.0), (119.4, 43.0), (-119.4, 153.0), (119.4, 153.0)), r=8.3)
GROUND = -22.0
BACK = dict(cords=(-44.1, 45.1), z=5.3, r=4.6, jacks=(-130.8, 130.8), power=(-105.4, -90.3, 0.5, 14.9), switch=0.2)

# A controller in its own frame: a across (to the 3's side), b up to its cord, c up from its keys, the middle of its keys the origin.
PAD = dict(half=33.5, rail=32.4, b=(-96.0, 58.0), foot=-12.5, front=-10.3, x=96.3, y=109.4, z=34.5, lean=2.5)
BLOCK_TOP, LIP_TOP = 2.9, 1.1                         # the joystick's block, and its edge over the keypad
SHOULDER = (-36.8, 41.0)                              # where the blocks stand out past the keypad's sides
WINDOW = (-31.5, 34.7, 23.8, 28.7)                    # the keypad's: its two ends, half the plate's width, the rails' inner sides
HEAD = ((37.6, 2.9), (56.9, -0.9))                    # the head's top, sloping down to its end: (b, c)
LABEL = dict(half=28.6, b=(40.4, 52.1), r=1.4)
KEYS = dict(across=14.96, along=15.15, ring=5.95, line=1.0)
DISC = dict(b=-66.5, r=17.15, top=6.35, mound=((23.0, BLOCK_TOP - 0.1), (22.2, 4.2), (21.2, 5.2), (20.2, 5.4), (19.9, 4.6)), rubber=((19.9, 4.6), (18.6, 5.9), (17.5, 5.9), (17.2, 2.6)))
STICK = dict(collar=((5.9, 0.0), (5.9, 0.7), (4.3, 2.8)), shaft=((3.55, 2.6), (4.2, 17.5)), grip=((4.3, 17.5), (4.85, 29.8), (4.5, 31.5), (3.4, 32.6), (0.0, 33.0)), tip=7.0)
FIRE = dict(b=(-10.2, 10.6), c=(-9.3, -1.8), out=((-10.2, 1.5), (-8.7, 2.2), (-5.3, 2.4), (-2.4, 1.6), (1.4, 1.1), (4.6, 1.5), (7.3, 1.9), (9.1, 1.7), (10.6, 0.6)))   # how far each point along it stands out of the side
TAPE = dict(half=21.4, up=(-9.8, -4.2))               # the strip across its front end, up from its key plane

CORD = dict(wire=2.05, coil=4.5, core=3.1, pitch=4.5, steps=10, sides=6, exit=24.2)
# The way each cord runs, from the controller's end to the console's back.
CORD_PATHS = (((-72.0, 185.0, 34.0), (-73.0, 201.0, 37.0), (-79.0, 217.0, 25.0), (-74.0, 230.0, 5.0), (-60.0, 231.0, -11.0), (-48.0, 218.0, -15.2), (-44.1, 198.0, -9.0)),
              ((121.0, 185.0, 34.0), (121.5, 202.0, 36.0), (113.0, 219.0, 23.0), (96.0, 228.0, 3.0), (74.0, 227.0, -11.0), (53.0, 214.0, -15.2), (45.1, 197.0, -9.0)))

CART = dict(size=(95.0, 20.4, 100.0), out=57.6, label=(85.0, 91.0), end=(85.0, 14.8))   # width, thickness, height; how far it stands out of the slot's frame seated

YAW, PITCH = -16.0, 40.0                              # the card's turn (its right end to the viewer) and tip


def top_at(y):
    """The case's top over a point y back from its front."""
    (y0, z0), (y1, z1) = SLOPE
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0) if y < y1 else z1 + (LEVEL - z1) * min(1.0, (y - y1) / 12.0)


def key_middles():
    """The twelve keys' names and middles."""
    names = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "clear", "0", "enter")
    return [(name, (k % 3 - 1) * KEYS["across"], (1.5 - k // 3) * KEYS["along"]) for k, name in enumerate(names)]


def outlines(name):
    """A word's outlines from arcadia_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "arcadia_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z") if loop]


COLOURS = dict(case="#524B40", floor="#544D42", pad="#524B40", gap="#332E28", dark="#1A1715", rubber="#3A3532", collar="#6B6864", silver="#B8B8A5", frame="#48423A", gold="#C1B791", power="#BAAA78",
               champagne="#BBB38E", ring="#25221F", ink="#1D1B1B", flap="#4B4F55", seam="#2F3338", deep="#17181B", steel="#A8AC9A", disc="#B9B493", grip="#38332F", red="#8A1326", ledOff="#5E1620", ledOn="#FF2B3E",
               cord="#2C2D30", core="#1D1E20", wood="#98815E", woodDark="#69553A", woodLight="#B59C73", tape="#383424", white="#E4E4DE", brass="#B9B49C", cart="#272A2A", black="#111517",
               yellow="#F2E03C", sky="#A9CBE8", barRed="#D8372F", barGreen="#6CC24A", barBlue="#2F6FC8", under="#3A3431")

ATLAS = 2048
VIEWS = dict(panel=(-51.4, 51.4, 0.0, 55.56), grille=(-51.0, 51.0, 16.0, 46.0), wood=(0.0, 300.0, 0.0, BAND), back=(-146.0, 146.0, 0.0, BAND), pad=(-29.0, 29.0, -32.4, 35.4), label=(-29.4, 29.4, 0.0, 12.0),
             disc=(-18.0, 18.0, -18.0, 18.0), left=(-22.0, 22.0, 0.0, 6.4), right=(-22.0, 22.0, 0.0, 6.4), cart=(-42.5, 42.5, 0.0, 91.0), end=(-42.5, 42.5, 0.0, 14.8))
REGIONS = dict(panel=(12, 12, 1144, 616), grille=(12, 652, 1100, 360), wood=(12, 1036, 2024, 118), back=(12, 1178, 2024, 122), pad=(12, 1324, 464, 542), label=(12, 1890, 588, 120), disc=(500, 1324, 288, 288),
               left=(500, 1636, 484, 70), right=(500, 1730, 484, 70), cart=(1180, 12, 688, 736), end=(1180, 772, 688, 120))
SWATCHES = {name: (860 + 48 * (k % 20), 1350 + 48 * (k // 20)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
