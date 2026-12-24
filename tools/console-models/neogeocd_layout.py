"""The Neo Geo CD card's measurements, shared by neogeocd_print.py (which draws its printing) and neogeocd.py and neogeocd_pad.py (which
build it). Plain Python: Blender's Python imports it too.

The top-loading Neo Geo CD (SNK, 1994) and its controller. The console's frame, millimetres: x from its middle (left to right), y back
from its front face, z up from the table. The controller's (PAD) is its own, the same way round.

One adjustment solved the cameras of five of Evan-Amos's photographs on Wikimedia Commons, one of each corner and one of the back, with
19 points mirrored in its two halves, to a median of 0.7 to 1.8 pixels of 1920, scaled by its ports, which are the Neo Geo's: it comes out 280
across, 272 deep and 89 high, where the figure published is 285 across and deep. Its curves were then read off where two photographs' views of a line cross, slice by slice across it.

The console: a box whose sides are ribbed at the back (RIBS) and whose top falls to the front (body()); a mound along it, an arch in
section (ARCH), with the lid let into it; the front edge dips in a curve between the ports (DIP), and the mound flows down to it in one
slope (FOOT to BROW), from the recess under the lid's lip (LIP). Behind the lid the mound ends in a steep slope, and a vent of five
slats is let into the top (VENT).

The controller is off four of his photographs, solved the same way with 13 points. Its size, 146 mm across, is by the photograph of
the set, where it is up against the console's corner: give or take 5%.

Two textures, ATLAS square: `print` (REGIONS: the lid, its lettering larger, the front and the back) and `pad` (PAD_REGIONS: the
controller's face). A region is (x, y, width, height) in pixels, a swatch a block's middle.
"""

import math

import mega_drive_layout as light
from jaguar_layout import through
from neogeo_layout import normal  # noqa: F401
from xbox_layout import linear, srgb

ATLAS = 1024

# ---- The body ----------------------------------------------------------------------------------------------------------------
HALF, BACK = 140.2, 272.4                                    # its plan at the seam, half across and deep
FRONT = [(95.0, 0.5), (101.0, 1.3), (106.0, 2.7), (111.0, 4.4), (116.5, 6.6), (122.0, 8.9), (127.5, 11.5), (132.5, 14.6), (136.6, 18.8), (139.1, 25.0)]      # its front corner, from the flat
CORNER = 11.0                                                # the back ones
LEAN = 0.055                                                 # how far its sides lean in, for each millimetre up
EDGE = (3.4, 2.6)                                            # the round along the top's front, and its other sides
SEAM, LIP_FOOT = (12.0, 15.2), (7.2, 10.6)                   # the seam between its two halves, and the lower one's foot: front, back
TABLE = -1.0                                                 # what it stands on: its foot is that much lower than first measured
BASE = dict(half=123.8, front=[(95.0, 0.5), (104.0, 0.7), (110.0, 1.5), (115.0, 3.0), (119.4, 5.8), (122.4, 10.0), (123.7, 16.0)], corner=9.0, back=270.4)
CHIN = (57.0, 68.0)                                          # the front's middle, which runs straight down to the table: half across, to where it has gone
RIBS = dict(first=142.6, pitch=19.25, count=6, deep=3.2, inset=1.4)      # inset: how much further in than the flat part of the side they are

# ---- The top -------------------------------------------------------------------------------------------------------------------
ARCH = ((-17.5, 0.0, 17.5, 35.0, 52.5, 70.0, 76.0, 85.0, 94.0, 103.0, 109.0, 115.0, 125.0), (88.2, 88.7, 88.2, 86.7, 84.0, 80.5, 79.1, 76.6, 73.7, 70.5, 68.4, 66.9, 64.0))      # the mound's section at its back
FALL = 0.0235                                                # how it falls to the front, for each millimetre
DIP = ((0.0, 28.0, 34.0, 40.0, 45.0, 50.0, 55.0, 60.0, 68.0, 78.0), (1.0, 1.0, 0.97, 0.87, 0.69, 0.48, 0.30, 0.16, 0.05, 0.0))      # how much of the front's dip there is across it
FOOT = ((-20.0, 0.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0, 113.0), (24.0, 22.6, 24.0, 27.0, 32.0, 36.4, 39.6, 42.4, 45.0, 49.0, 54.5, 60.4))      # where the mound's front slope starts, along y
BROW = ((0.0, 30.0, 40.0, 50.0, 62.0, 73.0, 80.0, 90.0, 100.0, 113.0), (55.5, 55.6, 55.6, 56.4, 58.6, 60.8, 60.6, 60.5, 60.4, 60.4),
        (64.0, 65.2, 67.4, 70.0, 73.4, 76.4, 75.0, 71.4, 68.0, 64.7))         # and where it ends: y and height
LID = dict(half=73.0, gap=0.9, front=60.2, back=196.2, corner=3.0)
LIP = ((-15.0, 0.0, 15.0, 30.0, 45.0, 60.0, 68.0, 73.0), (49.0, 48.6, 49.0, 50.4, 52.8, 56.2, 58.6, 60.9), (70.8, 70.4, 70.8, 71.9, 73.2, 74.8, 75.8, 77.0))      # the lid's lower front edge: y and height
SEAT = (199.8, 77.7)                                         # its lower back edge: y and height
TAIL = 205.2                                                 # the foot of the mound's back slope
WING = 113.0                                                 # how far out the mound reaches
VENT = dict(half=72.9, y=(219.2, 257.8), slats=5, deep=6.0)
POWER = dict(at=(-101.9, 28.6), r=11.9)
LED = dict(at=(0.0, 18.8), r=1.7)
PORT = dict(x=68.0, z=35.4, top=13.5, foot=11.8, half=5.0)
PLATE = (52.6, 90.6, 28.2, 42.0)                             # the ports' sunk plates: x from, to; z from, to
PANEL = (96.4, 53.6)                                         # the back's sunk panel: half across, its top


def body(x, y):
    """The box's top, without the dip in its front edge."""
    nose = 3.0 * ((28.0 - y) / 20.0) ** 2 if y < 28.0 else 0.0
    return 71.4 - 0.000195 * x * x - 0.0226 * (267.0 - y) - nose


def floor(x, y):
    """The box's top with the dip."""
    t = min(1.0, max(0.0, (y - 5.0) / 19.0))
    return body(x, y) - through(*DIP, min(78.0, abs(x))) * (14.2 + 2.4 * math.sin(math.pi * t) + 0.2 * t)


def arch(x, y):
    """The mound's top."""
    return max(through(*ARCH, min(125.0, abs(x))) - FALL * (197.0 - y), body(x, y))


def surface(x, y):
    """The whole top but the lid: the box, the mound's front slope, its sides and its back."""
    a = min(WING, abs(x))
    if abs(x) >= WING or y >= TAIL:
        return body(x, y)
    foot, brow = through(*FOOT, a), through(BROW[0], BROW[1], a)
    if y <= foot:
        return floor(x, y)
    crest = arch(x, y)
    if y < brow or (a < LID["half"] + LID["gap"] + 0.05 and y < brow + 6.0):      # under the lid's lip it would run on
        t, high = (y - foot) / (brow - foot), through(BROW[0], BROW[2], a)
        rise = (2.0 * t * t if t < 0.25 else t - 0.125) / 0.875
        start = floor(x, foot)
        return start + (floor(x, y) - start) * (1 - t) + (high - start) * rise if t < 1.0 else high + (high - start) * (t - 1.0) / 0.875
    if y > LID["back"]:
        t = (y - LID["back"]) / (TAIL - LID["back"])
        return crest + (body(x, TAIL) - crest) * t
    return crest


def lip(x):
    """The lid's lower front edge: y and height."""
    a = min(73.0, abs(x))
    return through(LIP[0], LIP[1], a), through(LIP[0], LIP[2], a)


def along(pair, y):
    """A height that runs evenly from the front to the back."""
    return pair[0] + (pair[1] - pair[0]) * y / BACK


def rib(y):
    """How far the side is in at y: its lobes are round and the hollows between them narrow."""
    t = (y - RIBS["first"]) / RIBS["pitch"]
    if 0.0 <= t <= RIBS["count"]:
        return RIBS["inset"] + RIBS["deep"] * (1 - abs(math.sin(math.pi * t)) ** 0.75)
    if t < 0.0:
        return (RIBS["inset"] + RIBS["deep"]) * max(0.0, 1 + t * RIBS["pitch"] / 4.5)
    return RIBS["inset"] + RIBS["deep"] * max(0.0, 1 - (t - RIBS["count"]) * RIBS["pitch"] / 4.5)


# ---- The controller --------------------------------------------------------------------------------------------------------------
# As read off, in units of 0.8 mm about the ring's middle; PAD_K and PAD_O bring it to millimetres about its own.
PAD_K, PAD_O = 0.8, (4.0, -4.0)
PAD_LINE = [(-45.8, 47.8), (-32.0, 46.6), (-18.0, 43.0), (-5.0, 40.6), (10.0, 39.2), (25.0, 39.8), (38.0, 42.2), (52.0, 44.2), (62.0, 42.8), (71.6, 38.0), (79.7, 29.6), (87.0, 16.2), (92.6, 2.0),
            (95.6, -11.9), (95.8, -23.8), (90.4, -33.1), (82.0, -41.6), (72.1, -47.6), (62.0, -50.6), (50.0, -51.0), (38.0, -49.4), (20.0, -46.6), (0.0, -45.2), (-20.0, -45.6), (-38.0, -48.0), (-51.3, -50.2),
            (-60.0, -49.6), (-70.8, -44.0), (-80.0, -35.0), (-85.4, -25.4), (-87.2, -14.7), (-86.6, -1.0), (-82.6, 13.0), (-76.6, 26.2), (-69.0, 36.2), (-58.3, 44.2)]
PAD = dict(high=17.4, edge=4.6, seam=8.6, foot=4.8, ring=25.4, pit=17.2, deep=5.0, well=8.4, cap=(10.2, 8.0), collar=(12.6, 1.2), r=7.2, over=2.3, pill=(13.4, 5.6, 33.0))


def on_pad(u, v):
    """A point as it was read off, in the controller's own millimetres."""
    return (u - PAD_O[0]) * PAD_K, (v - PAD_O[1]) * PAD_K


RING = on_pad(-42.0, 1.0)
KEYS = dict(a=on_pad(49.3, -14.7), b=on_pad(70.4, -3.2), c=on_pad(38.5, 6.3), d=on_pad(59.4, 17.9))
PILLS = dict(select=on_pad(10.7, -1.1), start=on_pad(9.7, -22.8))
LETTERS = dict(a=on_pad(42.0, -28.4), b=on_pad(81.2, -11.4), c=on_pad(34.6, -7.4), d=on_pad(71.8, 12.6))
PAD_AT = (36.0, -64.0, 9.0)                                  # where it lies in the console's frame: its middle, how it is turned
PAD_LEAD = [(20.0, -10.5, 1.0), (-6.0, -8.6, 0.0), (-28.0, -13.0, 0.0), (-42.0, -26.0, 0.0), (-47.0, -44.0, 0.0), (-55.0, -56.0, 0.0)]      # its cable's way over the table

# ---- The light in them ------------------------------------------------------------------------------------------------------------
# Black on a dark grid, as the Neo Geo's card is: the light a studio's lamps would leave on it is baked in.
VIEW = (-20.0, 41.0)                                         # degrees: the right side to the viewer, the top tipped up
LAMPS = (((-0.05, 0.97, 0.24), 0.42, 8.0), ((-0.60, 0.72, 0.35), 0.20, 14.0), ((0.72, 0.52, 0.46), 0.10, 16.0), ((0.05, -0.30, 0.95), 0.03, 14.0),
         ((0.92, -0.10, 0.36), 0.12, 8.0), ((-0.80, 0.30, 0.50), 0.06, 10.0))
EDGE_LAMPS = LAMPS + (((0.0, 0.34, 0.94), 0.46, 14.0),)      # the round along its front catches the light
PAD_LAMPS = tuple((way, power * 0.7, sharp) for way, power, sharp in LAMPS)
BOXES = (((-0.42, 0.90, 0.10), 0.90, 0.30), ((0.50, 0.80, -0.30), 0.95, 0.26))
SATIN = (120, 127, 142)
FACE = (106, 124, 152)                                       # its front's, cooler, as the launcher's low light is warm


def lit(n, share=1.0, colour=SATIN, lamps=LAMPS):
    """The colour of a black satin face looking along n, as the printing has it."""
    v = light.sheen("body", light.seen(n, *VIEW), BOXES, lamps) * share
    return tuple(srgb(linear(c / 255.0) * v) for c in colour)


# ---- The lettering and the textures -------------------------------------------------------------------------------------------------
INK = (226, 228, 232)
SNK, NAME = (-1.4, 132.0, 25.4, 6.6), (-1.6, 114.4, 75.0, 11.6)      # middle, width and height
SPEC, SYSTEM, DISC = (-1.4, 106.6, 24.6, 2.5), (-1.6, 103.2, 55.0, 2.6), (52.0, 106.4, 12.2, 5.6)
DOTS = [(-7.2 + 4.8 * k, y) for k in range(4) for y in (70.6, 65.6)]
RED, YELLOW, GREEN, BLUE = (214, 44, 54), (232, 190, 28), (66, 176, 96), (30, 116, 200)

LID_VIEW, NAME_VIEW = (-74.0, 74.0, 58.0, 198.0), (-41.0, 59.0, 100.0, 138.0)
FRONT_VIEW, BACK_VIEW = (-142.0, 142.0, 0.0, 62.0), (-142.0, 142.0, 0.0, 70.0)
REGIONS = dict(lid=(0, 0, 500, 473), front=(0, 478, 1024, 224), back=(0, 706, 1024, 252), name=(504, 0, 520, 198), power=(504, 296, 160, 160))
SWATCHES = {name: (520 + 34 * (k % 14), 220 + 34 * (k // 14)) for k, name in enumerate((
    "body", "gloss", "dark", "gap", "under", "deep", "metal", "slat", "power", "led", "led_lit", "cavity"))}
PAD_VIEW = (-76.0, 76.0, -42.0, 42.0)
PAD_REGIONS = dict(face=(0, 0, 1024, 566))
PAD_SWATCHES = {name: (16 + 34 * k, 590) for k, name in enumerate(("body", "gloss", "dark", "gap", "cable", "red", "yellow", "green", "blue", "pill", "stick"))}
HOLLOWS = ("dark", "gap", "under", "deep", "slat", "cavity")  # what is in the shade, in a matte material
COLOURS = dict.fromkeys(("satin", "matte", "pad", "keys", "light"), "#FFFFFF")

FPS = 30
LENGTH = 300                 # 10 s
