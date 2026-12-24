"""The PlayStation 2 card's measurements, shared by ps2_print.py (which draws its printing) and ps2.py and ps2_pad.py (which
build it). Plain Python: Blender's Python imports it too.

The black launch model (SCPH-30001) and its DualShock 2. The console's frame, millimetres: x from its middle (left to right),
y back from the front of its fins, z up from its base's underside.

One adjustment solved the cameras of four of Evan-Amos's photographs on Wikimedia Commons together (the four corners of an
SCPH-30001) with 14 of the case's corners, half of them to within 2 pixels of 1920, about a quarter of a millimetre. Scaled by
its 301 mm width, the case comes out 177.6 deep and 76.1 high; the published 182 x 78 are over its buttons and its feet. The
photographs were then flattened onto each face and read off in millimetres. Two square-on photographs of the front in
iFixit's teardown (guide 1253) agree with them.

The case: an upper body of six fins (FINS), the top one its lid, standing out of its walls (ROOT) along the front and the right
side; the left side, which it stands on when it's upright, is flat but for the first NOTCH of it, and has four rubber feet.
Across the front, the second to the fifth fins are cut for the memory cards' shutters, the controllers' ports, the disc tray's
door and the two buttons (CUTS), and SONY stands down the right end. The base (BASE) is set back in front and on the right: the
blue panel of ports, and the fan's grille.

The DualShock 2 is off three more of his photographs, solved the same way, one of them the console's set, in which a memory
card is in the first slot over the controller's plug: how far both stand out is measured there. The controller is scaled by its
published width, 157 mm. Its frame: x from its middle, y back from the middle of its d-pad, z up from the face of its two discs.

Two textures (ATLAS square): `print` (REGIONS: the top, the back, the base's front; swatches) and `media` (MEDIA: the
controller's face and buttons, the console's small printed parts, the memory card; swatches). A region is (x, y, width,
height) in pixels.
"""

import math
import os
import re

import mega_drive_layout as light
from xbox_layout import linear, srgb

ATLAS = 1024

HALF, DEPTH, TOP = 150.5, 177.6, 76.1
SPLIT = 35.4                                                     # where the upper body stands on the base

# ---- The fins ----------------------------------------------------------------------------------------------------------
FINS = [round(TOP - 7.46 * k, 2) for k in range(6)]              # their tops
FIN = 3.45                                                       # how thick each is
ROOT, NOTCH, EDGE, CORNER = 4.0, 17.6, 0.45, 1.4                 # how far they stand out; the left side's part of them; their edges,
                                                                 # their corners
CUTS = [[(-HALF, HALF)], [(-HALF, 127.9), (140.3, HALF)], [(-HALF, -128.9), (-85.6, -76.6), (-33.3, -5.6), (124.0, HALF)],
        [(-HALF, -5.6), (124.0, HALF)], [(-HALF, -127.8), (-86.8, -75.4), (-34.2, 127.6), (140.3, HALF)], [(-HALF, HALF)]]
TRAY = (-4.5, 122.4)                                             # the disc tray's door: the third and fourth fins between these

SLOTS = (-107.2, -54.8)                                          # the middle of each memory card's slot, and of the port under it
SHUTTER = dict(half=20.6, z=(58.0, 62.3), front=0.5, thick=0.7)
SLOT = dict(half=21.8, z=(54.9, 64.6), deep=30.0, blind=5.0)     # the opening behind it; the second one's shut
PORT = dict(lobes=((-18.0, -6.8), (-5.7, 5.0), (6.4, 17.6)), z=(43.3, 48.0), front=0.7)
ARROW = (4.3, 53.4, 51.8)                                        # over each port: half its width, its top, its point
WORDS = dict(view=(-112.0, -51.0, 65.45, 68.45), magic=(-81.0, 18.4, 1.9), number=2.5)       # 1, MagicGate and 2, on the second fin
BUTTONS = dict(power=(134.5, 67.2), eject=(133.9, 44.5), size=(9.8, 10.4), front=-0.7)
MARK = dict(at=(62.7, 54.7), height=8.3, front=-0.7, back=1.2)   # the PlayStation mark on the tray's door
SONY = dict(at=(143.7, 55.3), length=22.9, front=-0.6, back=0.6)

# ---- The base, the sides and the back ----------------------------------------------------------------------------------
BASE = dict(right=121.7, front=18.2)
PANEL = (-144.6, -108.6, 4.4, 33.4)                              # the blue panel: x, x, z, z
USB = dict(x=(-141.4, -127.6), z=((10.0, 15.2), (18.4, 23.6)))
ILINK = (-121.2, -114.0, 17.4, 22.6)
GRILLE = dict(x=-94.1, wide=11.0, pitch=13.62, columns=14, z=6.1, high=2.05, up=2.98, rows=5)
FEET = dict(y=(32.5, 165.5), z=(68.6, 7.4), size=(16.0, 6.0), out=2.9, under=1.9)       # the left side's; the base's height
LABEL = (4.0, 129.4, 41.7, 69.7)                                 # the back's: x, x, z, z
BAY = (-10.8, 117.2, 1.2, 39.2)
FAN = dict(x=(-80.0, -18.0), z=(9.6, 71.7), tops=(66.8, 57.8, 48.8, 39.8, 30.9, 21.9, 13.4), thick=3.7, deep=6.0)
SWITCH, INLET = (-125.0, -97.0, 53.5, 71.6), (-125.0, -97.0, 38.0, 53.0)
OPTICAL, MULTI = (-100.4, -90.0, 9.2, 20.2), (-136.4, -112.6, 9.2, 17.8)

# ---- The top's printing --------------------------------------------------------------------------------------------------
LOGO = dict(x=(9.0, 30.6), y=(28.5, 150.9))                      # PS2, read from the back: its feet at x[0], its P at y[1]
WORDMARK = dict(x=(-9.0, 2.9), y=(59.9, 118.8))                  # PlayStation 2, sunk in the plastic
PS2_INK = ((142, 205, 240), (112, 128, 206), (124, 122, 208))    # its colours from its feet up, off the photographs
FORMATS = dict(y=(9.4, 16.6), disc=(58.0, 72.6), dolby=(75.4, 93.4), dts=(96.0, 108.2), dvd=(111.0, 123.6), video=(126.4, 139.4))

# ---- The memory card and its place ---------------------------------------------------------------------------------------
CARD = dict(half=20.8, length=55.0, out=28.0, z=(55.6, 62.0), round=3.4)      # out: how much of it stands out of the slot
PLUG = dict(z=45.6)

# ---- The controller ----------------------------------------------------------------------------------------------------
PAD = dict(
    disc=47.5, disc_r=25.7, stick=(23.1, -25.2), pod_r=17.0, bowl_r=12.9, cap_r=11.4, cap_z=10.6, plate=(21.0, -27.0, -0.8),
    button_r=5.4, button=13.0, button_z=3.4, arm=8.9, arm_z=3.3,
    select=(-13.9, 0.4, 7.6, 4.6), start=(13.9, 0.2, 7.4, 5.4), analog=(0.0, -15.0, 6.6, 4.8), led=(0.0, -22.2, 4.8, 1.9),
    sony=(0.3, 14.2, 25.4), mark=(0.0, 5.6, 6.4), word=(0.1, -0.6, 15.4),
    # A grip from under its disc to its tip: x, y, half its width, its top, its bottom.
    grip=[(47.5, 16.0, 20.5, -5.0, -26.0), (50.6, 4.0, 23.6, -3.4, -32.0), (53.6, -9.0, 23.2, -3.4, -36.5), (56.6, -22.0, 21.4, -6.0, -40.0),
          (59.4, -34.0, 19.6, -11.5, -43.0), (61.8, -45.0, 18.2, -18.0, -44.4), (63.2, -52.0, 16.4, -22.6, -44.0), (64.1, -57.4, 13.4, -26.6, -42.8),
          (64.7, -61.0, 9.4, -30.0, -41.0), (65.0, -63.0, 4.6, -33.2, -38.2)],
    shoulder=dict(x=(31.6, 60.8), y=39.0, z=(-4.0, -14.6), low=(-16.6, -29.0)), tip=10.0)
PAD_AT = (-4.0, -108.0, 9.0)                                    # where it lies: its frame's x and y, how it is turned
PAD_LEAD = [(-26.0, -50.0), (-52.0, -44.0)]      # its cable's way over the table, to its ferrite
FERRITE = dict(r=8.0, length=26.0, at=(-88.0, -46.0), way=(-0.86, 0.10))
PAD_VIEW = (-75.0, 75.0, -44.0, 28.0)

# ---- The light in it -----------------------------------------------------------------------------------------------------
# It is black on a dark grid and stays black: what a studio's lamps would leave on it, seen as the card is turned, is in its vertex
# colours and in its printing, as the Mega Drive's is (mega_drive_layout.sheen, mega_drive.lit).
YAW, PITCH = -18.0, 35.0                         # degrees: its right end to the viewer, its top tipped up
# Where each lamp is (the viewer's directions), how bright and how sharp: a broad one over it, one that lies across the top, one on
# the fins' fronts, one that catches their edges, and one at each side. The edges' is broad and low: at the size a card is drawn
# in the grid an edge is thinner than a pixel, and a bright one shimmers.
LAMPS = (((-0.20, 0.92, 0.34), 0.016, 3.0), ((0.0, 0.85, 0.53), 0.060, 20.0), ((-0.24, -0.50, 0.83), 0.030, 12.0),
         ((-0.17, 0.20, 0.96), 0.080, 16.0), ((0.97, -0.13, 0.21), 0.044, 9.0), ((-0.90, 0.20, 0.38), 0.05, 7.0))
PAD_LAMPS = LAMPS[:3] + ((LAMPS[3][0], 0.035, 12.0),) + LAMPS[4:]      # the round grips would catch the edges' lamp all along them
BOXES = (((-0.42, 0.90, 0.10), 0.90, 0.30), ((0.50, 0.80, -0.30), 0.95, 0.26))
SATIN = (164, 178, 200)                          # a black part's swatch, which the light is a share of: cool, as the launcher's low
                                                 # light is warm
LID = (176, 180, 188)                            # and its top's, which that light doesn't reach


def lit(n, share=1.0, colour=SATIN):
    """The colour of a black satin face looking along n, as the printing has it."""
    v = light.sheen("body", light.seen(n, YAW, PITCH), BOXES, LAMPS) * share
    return tuple(srgb(linear(c / 255.0) * v) for c in colour)


# ---- The textures ----------------------------------------------------------------------------------------------------
BACK_VIEW = (-HALF, HALF, 0.0, TOP)
FRONT_VIEW = (-HALF, BASE["right"], 0.0, SPLIT)
REGIONS = dict(top=(0, 0, 1000, 590), back=(0, 594, 1000, 253), base=(0, 851, 1000, 130))
SWATCHES = {name: (1013, 16 + 30 * k) for k, name in enumerate((
    "body", "gloss", "dark", "root", "gap", "under", "rubber", "white", "red", "yellow", "blue", "green", "metal"))}
MEDIA = dict(face=(0, 0, 1024, 492), words=(0, 500, 640, 32), shutter=(0, 540, 430, 45), power=(440, 540, 122, 130), power_lit=(570, 540, 122, 130),
             eject=(700, 540, 122, 130), triangle=(0, 592, 104, 104), circle=(108, 592, 104, 104), cross=(216, 592, 104, 104),
             square=(324, 592, 104, 104), card=(440, 680, 260, 340))
MEDIA_SWATCHES = {name: (20 + 34 * (k % 10), 720 + 34 * (k // 10)) for k, name in enumerate((
    "body", "gloss", "dark", "grey", "cable", "led", "led_lit", "gap", "arm"))}
COLOURS = dict.fromkeys(("satin", "media", "gloss"), "#FFFFFF")

FPS = 30
LENGTH = 300                 # 10 s


def around(d, start=NOTCH, end=DEPTH):
    """The fins' way round the front, d in from their edge: from start, down the left side, round its corner, along the front (only
    its ends) and up the right side to end."""
    r = max(0.05, CORNER - d)
    left, right = -HALF + d, HALF - d
    turn = [math.radians(a) for a in (0.0, 30.0, 60.0, 90.0)]
    first = [(left, start)] + [(left + r - r * math.cos(a), d + r - r * math.sin(a)) for a in turn]
    last = [(right - r + r * math.sin(a), d + r - r * math.cos(a)) for a in turn] + [(right, end)]
    return first, last


def arm(grow=0.0):
    """One arm of the controller's d-pad, a pentagon pointing at its middle, grown on all sides: (across, out) points."""
    r = PAD["arm"]
    return [(-3.9 - grow, r + 3.9 + grow), (3.9 + grow, r + 3.9 + grow), (3.9 + grow, r - 1.0 - grow * 0.4), (0.0, r - 5.0 - grow * 1.3), (-3.9 - grow, r - 1.0 - grow * 0.4)]


def lettering(name):
    """A part of ps2_lettering.svg: its outlines (x, y down), 100 to its whole mark's height."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ps2_lettering.svg"), encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in path.split("z") if loop.strip()]
