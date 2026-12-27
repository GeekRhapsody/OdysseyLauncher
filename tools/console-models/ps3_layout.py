"""The PlayStation 3 card's measurements, shared by ps3_print.py (which draws its printing) and ps3.py and ps3_pad.py (which
build it). Plain Python: Blender's Python imports it too.

The first PlayStation 3 (CECHA01, 60 GB) and the SIXAXIS it came with. The console is measured lying flat, and stood on its left
end afterwards (ps3.stood). Its frame, millimetres: x from its middle (left to right), y back from its front edge, z up from its
base's foot.

One adjustment solved the cameras of Evan-Amos's four corner photographs on Wikimedia Commons (Sony-PlayStation-3-CECHA01-
Console-FL, FR, BL and BR) together with the case's section: 70 corners, typically to within 2 pixels of 3840, a quarter of a
millimetre. Scaled by Sony's 325 mm width, it comes out 277 deep and, with its feet, 98 high (Sony's: 274 and 98). Each
photograph was then flattened onto the faces it shows and read off in millimetres.

The case is a lens from the side: one arc over its top (TOP) and one under it (LOW), cut off square at the front and the back,
its two ends flat. The lid runs back from the chrome strip; the flap carries the same arc on to the front edge over the left
half; over the right half the drive's chrome face stands up from a black shelf 34 mm deep. The seam between the lid and the body
runs down the ends and round the back. The lens lies on a box, the base, flush with its left end (which the console stands
on) and 41 mm in from its right one.

The SIXAXIS is off three photographs on Commons (PlayStation3-Sixaxis, Sixaxis, and PS3-DualShock3, which has the same shell),
their cameras solved with 12 landmarks on its face and its grips' outlines together: the outlines fit to 0.3 mm. Its frame: x from
its middle, y back from the middle of its two discs, z up from their faces, at the scale of ps2_layout.PAD, whose discs, buttons and
sticks it shares to within a millimetre; PAD_LIES' scale brings it to the 157 mm width usually given.

Two textures (ATLAS square): `print` (REGIONS: the console's large faces; swatches) and `parts` (PARTS: the drive's face, the
shelf, the controller's face and buttons, the disc; swatches). A region is (x, y, width, height) in pixels.
"""

import math

from mega_drive_layout import seen, unit

ATLAS = 1024

# ---- The case ------------------------------------------------------------------------------------------------------------
HALF = 162.5
TOP, LOW = (148.8, -234.0, 329.4), (130.0, 350.6, 339.0)        # the two arcs: their middles (y, z) and radii
LID = (47.7, 276.3)                              # the lid's front edge and its back
CREASE, FOOT = (41.6, 77.7), (34.4, 53.5)        # the chrome strip's front edge, and the drive's face's foot, on the shelf
NOSE = [(0.0, 51.9), (0.0, 45.4), (1.8, 36.6)]   # the front edge from the shelf down to the lower arc
REAR = [(276.3, 44.6), (277.0, 53.4), (277.0, 60.1)]            # and the back from it up to the seam
SEAM = ((47.7, 54.0), (277.0, 60.4))             # the ends' seam, front and back
FLAP = dict(right=-0.3, strip=3.0, front=1.2, foot=53.0, dots=(-85.6, -81.9, -78.2), dot_z=56.6)
EDGE = 1.2                                       # its edges' rounding
BASE = dict(left=-162.3, right=121.9, front=45.0, back=268.0, lean=(36.6, 7.2), step=(80.0, 70.0, 6.6))
GRILLE = dict(pitch=5.34, wide=3.3, rows=(1.7, 6.0), high=3.0)      # its square holes, on the base's leaning front edge
FEET = [(262.0, 4.0, 14.0, 4.0), (57.0, 4.0, 14.0, 4.0), (267.0, 55.5, 6.0, 2.6), (14.0, 48.5, 6.0, 2.4), (138.0, 88.0, 13.0, 3.6)]     # on its left end: y, z, sizes
FOOT_HIGH = 0.9

# The drive's face, by x and the distance up its slope from the shelf (b).
SLOPE = math.hypot(CREASE[0] - FOOT[0], CREASE[1] - FOOT[1])
RECESS = dict(x=(7.5, 152.5), b=(15.7, 21.2), deep=1.6)
SLOT = dict(x=(18.5, 141.0), b=(17.0, 20.5), deep=128.0)
MARK = dict(at=(80.0, 7.7), size=(8.2, 10.6))    # the PlayStation mark, which turns: upright as the console stands
# On the shelf and the front edge.
EJECT, POWER = (80.0, 16.8), (140.8, 17.4)
SONY = dict(at=(156.5, 17.2), size=(19.5, 3.4))
LIGHTS = dict(disc=138.5, power=142.7, z=(45.6, 49.9), wide=1.0)
WORD = dict(at=(8.8, 145.0), size=(168.0, 6.1))  # PLAYSTATION 3 on the lid, read from the back to the front: x, y
WORD_VIEW = (2.0, 15.6, 58.0, 232.0)             # the patch it is printed on: x, x, y, y

DISC = dict(diameter=120.0, thickness=1.2, out=132.0)


def arc_z(arc, y):
    (cy, cz, r) = arc
    return cz + math.copysign(math.sqrt(r * r - (y - cy) ** 2), -cz)


def arc_points(arc, y0, y1, count):
    return [(y0 + (y1 - y0) * k / count, arc_z(arc, y0 + (y1 - y0) * k / count)) for k in range(count + 1)]


def on_drive(b):
    """Where b up the drive's face is: y, z."""
    return FOOT[0] + (CREASE[0] - FOOT[0]) * b / SLOPE, FOOT[1] + (CREASE[1] - FOOT[1]) * b / SLOPE


# ---- The right end's holes: rows of (y, y, z), each rising with the seam from its z at y = 55 ----------------------------------
HOLES = dict(pitch=4.47, size=2.5, rise=0.0275, rows=[
    (55.0, 222.0, 57.6), (55.0, 222.0, 62.0), (55.0, 222.0, 66.4), (55.0, 222.0, 70.8), (64.0, 212.0, 75.2), (77.5, 199.0, 79.6), (108.0, 169.0, 83.9),
    (56.0, 222.0, 43.4), (56.0, 222.0, 38.8), (56.0, 222.0, 34.2), (56.0, 222.0, 29.7), (56.0, 222.0, 25.2), (78.5, 201.0, 20.8), (109.5, 169.0, 16.5)])

# ---- The controller --------------------------------------------------------------------------------------------------------
PAD = dict(
    disc=47.5, disc_r=25.7, stick=(23.6, -24.4), pod_r=16.6, bowl_r=12.6, cap_r=11.2, cap_z=9.6, plate=(20.6, -27.0, -1.2),
    button=13.0, button_r=5.7, button_z=3.0, arm_z=3.0, press=1.5, tilt=11.0,
    select=(-14.4, 0.6, 7.6, 4.6), start=(14.4, 0.6, 8.0, 5.8), ps=(0.4, -9.7), ps_r=5.2,
    sony=(0.1, 14.6, 28.0), words=6.1, ports=(8.6, 5.0, -9.0),
    # A grip from under its disc to its tip: x, y, half its width, its top, its bottom.
    grip=[(47.5, 16.0, 20.5, -5.0, -26.0), (51.4, 5.9, 23.8, -4.9, -34.0), (55.1, -5.6, 23.6, -6.1, -40.3), (58.7, -17.2, 22.0, -9.7, -45.5),
          (62.0, -28.2, 20.3, -16.2, -50.0), (64.8, -38.4, 19.0, -23.7, -52.5), (66.6, -44.9, 17.3, -29.2, -52.9), (67.7, -50.1, 14.3, -34.1, -52.3),
          (68.5, -53.7, 10.1, -38.3, -50.8), (68.9, -56.0, 5.0, -42.2, -48.0)],
    shoulder=dict(x=(31.6, 60.8), y=39.0, z=(-4.0, -14.6), low=(-16.4, -31.0)))
PAD_VIEW = (-75.0, 75.0, -44.0, 28.0)

# ---- How it stands, and the light in it --------------------------------------------------------------------------------------
# It is black on a dark grid: it stays black, and shows its shape by the light a studio's lamps leave on it, as in the photographs.
# The launcher draws no reflections, so the console's is in its printing and the controller's, which is round, in its vertex colours.
YAW, PITCH = 54.0, 20.0                          # degrees: its lid turned to the viewer, its front to the right; its top tipped up
PAD_LIES = dict(at=(-14.0, -63.0), turn=-48.0, lean=8.0, scale=0.936)        # on the table beside the standing console, in its frame
LAMPS = (((-0.35, 0.80, 0.48), 0.22, 2.0), ((-0.10, 0.62, 0.78), 0.20, 12.0), ((0.94, 0.10, 0.32), 0.18, 6.0), ((-0.94, 0.05, 0.32), 0.18, 6.0))
AMBIENT = 0.16


def glow(n):
    """How much of its colour a round black part shows where it faces n, one of the card's own directions."""
    v = seen(n, YAW, PITCH)
    return min(1.0, AMBIENT + sum(power * max(0.0, sum(p * q for p, q in zip(v, unit(lamp)))) ** sharp for lamp, power, sharp in LAMPS))


# ---- The textures ------------------------------------------------------------------------------------------------------------
END_VIEW = (-0.5, 277.5, -0.5, 96.5)             # an end's print: y, y, z, z
BACK_VIEW = (-HALF, HALF, 0.0, 70.2)
REGIONS = dict(right=(2, 2, 1000, 349), back=(2, 355, 1000, 216), left=(2, 575, 640, 223), top=(648, 575, 370, 223), word=(2, 802, 1020, 80), grille=(2, 886, 1020, 39))
SWATCHES = {name: (20 + 34 * k, 950) for k, name in enumerate((
    "lid", "lid_edge", "flap", "body", "body_edge", "under", "base", "gap", "rubber", "dark", "groove"))}
PARTS = dict(face=(2, 2, 900, 432), shelf=(2, 438, 816, 172), drive=(2, 614, 816, 127), disc=(2, 745, 277, 277), triangle=(283, 745, 90, 90), circle=(377, 745, 90, 90),
             cross=(471, 745, 90, 90), square=(565, 745, 90, 90), ps=(659, 745, 90, 90))
PART_SWATCHES = {name: (300 + 34 * (k % 14), 860 + 36 * (k // 14)) for k, name in enumerate((
    "chrome", "chrome_edge", "recess", "slot", "slot_edge", "shelf", "unlit", "red", "green", "blue", "body", "shine", "key", "cap", "boot", "dark", "white", "metal", "port"))}
COLOURS = dict.fromkeys(("gloss", "satin", "chrome", "shine", "pad", "disc"), "#FFFFFF")

FPS = 30
LENGTH = 270                                     # 9 s
