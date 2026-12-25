"""The Xbox 360 card's measurements, shared by xbox360_print.py (which draws its printing) and xbox360.py and xbox360_pad.py
(which build it). Plain Python: Blender's Python imports it too.

The first Xbox 360 (2005) in white with its 20 GB hard drive, and its wireless controller. The console is measured lying flat,
as the photographs show it, and the card stands it up (stood()). Millimetres: x from its middle (the drive's end is the left),
y back from the front corners of its ends, z up from the table.

One adjustment solved the cameras of three of Evan-Amos's photographs on Wikimedia Commons (from the front left, from behind,
standing with its controller) with the corners of the vents and what is on the front, to 1 to 3 pixels of 4140, about a fifth of a
millimetre, scaled by Microsoft's 309 mm. The ends then come out at 261 x 83 mm (published: 258 x 83). The photographs were
flattened onto each face and read off, beside the design patent (US D543,955), whose square-on views show the waist.

The case is a sleeve, narrowest at its middle: its front and back are drawn in by 9 mm (FRONT_BOW, REAR_BOW) and its top and
underside by 2.6 (SIDE_BOW), and its section (EDGE) has a front that bulges and broad round corners. The back's corners get
tighter towards the middle (REAR_TIGHT), so its outline is nearly straight where the patent's is bowed: the bows were fitted to
the three photographs' outlines, to about half a millimetre. Its ends are thin rims with a
grey grille set in them. The front: the disc tray and eject, one chrome bar in one slot; the infrared window; the two memory
units' doors; the sync button; power in the Ring of Light, in a wide dish; the USB door. The drive stands on the left end, behind a
hollow nose.

The controller is off four of his photographs, solved the same way to under a pixel of 1000, and the outlines of its own design
patent (US D521,015): plan, side, front and rear. Its size, 153 mm across, isn't published, and is good to about 5%. Its frame: x
from its middle, y away from the Guide button towards the triggers, z up from the face round the Guide button.

Two textures (ATLAS square): `print` (REGIONS: the top, the front; swatches) and `parts` (PARTS: the back, a grille, the
controller's face, its buttons, the disc; swatches). A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH, HEIGHT = 309.0, 261.0, 83.0
HALF, MIDDLE = WIDTH / 2, HEIGHT / 2

STANDING = True                                 # the card's pose: the console on its right end, or flat
YAW, PITCH = -54.0, 7.0                         # the turn to the three-quarter view, then the tip


# ---- The case ----------------------------------------------------------------------------------------------------------

FRONT_BOW, REAR_BOW, SIDE_BOW = 9.0, 8.5, 2.6   # how far each face is drawn in at the middle
BOW = 1.85                                      # the curve's power
REAR_TIGHT = 0.55                               # how much tighter the back's corners get towards the middle, so its outline stays nearly straight
# The section's corners: how far from the middle of its height (1 the top), how far in from the front.
EDGE = [(0.0, 0.0), (0.25, 0.25), (0.5, 1.3), (0.65, 2.6), (0.76, 4.6), (0.85, 7.3), (0.91, 10.4), (0.955, 14.8), (0.985, 21.0), (1.0, 31.0)]
SPLIT = 0.76                                    # the front's and the back's own sheets reach this far up and down
RIM = dict(wall=1.7, deep=1.5, round=0.6)       # the ends' white rims round their grilles
SEAM = 17.0                                     # the faceplate's joint, across the top
VENTS = dict(x=(146.1, 142.0, 137.95, 133.9, 129.8), y=(46.0, 215.5), count=38, r=1.45)     # five staggered rows at each end
WORD = dict(y=(94.0, 169.0), h=14.2)            # XBOX 360, moulded up the middle of the top


def waist(x):
    """How much of the bow is left at x: 1 at the middle, 0 at the ends."""
    return 1.0 - min(1.0, abs(x) / HALF) ** BOW


def half_height(x):
    return MIDDLE - SIDE_BOW * waist(x)


def edge_in(v):
    """How far in from the front (or the back) the section is at v of its half height."""
    v = min(1.0, abs(v))
    for (v0, e0), (v1, e1) in zip(EDGE, EDGE[1:]):
        if v <= v1:
            i = EDGE.index((v0, e0))
            before = EDGE[i - 1] if i else (-EDGE[1][0], EDGE[1][1])
            after = EDGE[i + 2] if i + 2 < len(EDGE) else (2 * v1 - v0, 2 * e1 - e0)
            t, span = (v - v0) / (v1 - v0), v1 - v0
            s0, s1 = (e1 - before[1]) / (v1 - before[0]), (after[1] - e0) / (after[0] - v0)
            return ((1 + 2 * t) * (1 - t) ** 2 * e0 + t * (1 - t) ** 2 * span * s0
                    + t * t * (3 - 2 * t) * e1 + t * t * (t - 1) * span * s1)
    return EDGE[-1][1]


def front_y(x, z):
    """The front's surface, its dishes left out."""
    return FRONT_BOW * waist(x) + edge_in((z - MIDDLE) / half_height(x))


def rear_y(x, z):
    return DEPTH - REAR_BOW * waist(x) - edge_in((z - MIDDLE) / half_height(x)) * (1 - REAR_TIGHT * waist(x))


# ---- The front ---------------------------------------------------------------------------------------------------------

SLOT = dict(x=(-142.6, 14.8), z=55.9, h=15.8, gap=0.7, deep=160.0)       # the tray's and eject's, one bar in one slot
EJECT = dict(middle=-135.7, r=10.4, dish=(12.4, 1.3))                    # the joint's arc; the dish round it (radius, depth)
TRAY = dict(travel=132.0, deep=136.0, thick=4.0, well=(66.0, 60.8, 1.4))   # the platform behind its front; the disc's well: how far back, radius, depth
TRAY_WORD = dict(x=(-32.6, 9.2), h=8.6)
IR = dict(at=(-112.6, 25.9), size=(22.0, 9.4), deep=0.8)
MEMORY = dict(a=(-73.2, 25.4), b=(-23.8, 25.2), size=(42.6, 9.4))
SYNC = dict(at=(9.0, 25.4), r=5.0)
POWER = dict(at=(71.5, 41.7), button=13.0, ring=(13.35, 14.75), dish=(24.0, 2.5), sink=0.5)
MARK = dict(r=(2.2, 3.15), bar=(0.5, 4.1, 0.45))                          # the power mark: its arc; its bar's start, end and half width
USB = dict(at=(130.4, 43.3), size=(16.4, 60.0))
DOTS = [(116.7, 53.5), (116.7, 29.5)]


def dish(x, z):
    """How deep the front's two dishes are at a place."""
    deep = 0.0
    for (cx, cz), (r, d) in ((POWER["at"], POWER["dish"]), ((EJECT["middle"], SLOT["z"]), EJECT["dish"])):
        away = (x - cx) ** 2 + (z - cz) ** 2
        if away < r * r:
            deep = d * (1 - away / (r * r))
    return deep


def face_y(x, z):
    return front_y(x, z) + dish(x, z)


# ---- The back ----------------------------------------------------------------------------------------------------------

PANELS = [(113.0, 149.0, 8.4, 72.0), (-147.0, -49.0, 8.4, 72.0)]          # (x0, x1, z0, z1): round the mains inlet; the label's
JOINT = 40.8                                    # where the case's halves meet
HOLES = dict(x=(105.5, -43.5), count=24, rows=((69.5, 63.8, 58.1, 52.3, 46.6), (34.9, 29.3, 23.6, 17.9, 12.2)), r=2.2)
SOCKETS = dict(power=(114.5, 135.0, 21.4, 38.0), av=(-100.0, -63.0, 20.0, 28.8), lan=(-128.0, -114.5, 20.2, 38.8))
LOCKS = [(-54.6, 51.8, 63.0), (-142.5, 53.4, 60.8)]


# ---- The ends and the drive ----------------------------------------------------------------------------------------------

GRILLE = dict(pitch=(5.0, 4.33), r=1.75)
FEET = dict(at=[(35.6, 74.2), (35.6, 7.4), (227.4, 74.2), (227.4, 7.4)], size=(14.0, 6.6), out=1.6)
# On the left end, out from it: the flange behind the joint at `joint`, the nose rising from `foot` to `brow` (their y at the
# middle of the height, and how much further back they are at its top and bottom), the drive's face.
DRIVE = dict(out=14.2, joint=59.0, foot=(67.0, 14.0), brow=(92.0, 9.0), inset=0.7, chrome=(1.4, 10.6), round=1.0,
             mirror=[(118.0, "chrome"), (222.0, "mirror"), (240.0, "glint"), (999.0, "chrome")])       # what the band reflects, by y
LATCH = dict(at=(178.0, 40.4), size=(94.0, 20.8), recess=(108.0, 31.6), deep=3.4, up=0.6)
RELEASE = dict(at=(59.0, 41.0), size=(10.4, 15.6))


def drive_out(y, z):
    """How far out of the left end the drive stands."""
    t = min(1.0, abs(z - MIDDLE) / 40.0) ** 2
    foot, brow = (a + b * t for a, b in (DRIVE["foot"], DRIVE["brow"]))
    k = min(1.0, max(0.0, (y - foot) / (brow - foot)))
    return 0.4 + (DRIVE["out"] - 0.4) * k * k * (3 - 2 * k)


DISC = dict(diameter=120.0, hole=15.0, thickness=1.2)


# ---- The controller ------------------------------------------------------------------------------------------------------

def _pad(px, py):
    """The patent's plan, in its pixels, to millimetres."""
    return (px - 1316.0) * 153.0 / 2037.0, (2487.0 - py) * 153.0 / 2037.0


# Its right half's outline from its far edge's middle round to the hollow between the grips: the plan's place, the height the
# face comes down to there, how wide the rounding is.
PAD_EDGE = [((1316, 2233), -13.0, 7.0), ((1450, 2233), -13.0, 7.0), ((1550, 2221), -12.5, 7.0), ((1640, 2188), -12.0, 7.0),
            ((1720, 2146), -11.5, 7.0), ((1790, 2119), -11.0, 7.5), ((1880, 2126), -11.0, 8.0), ((1980, 2154), -11.0, 8.5),
            ((2052, 2192), -10.8, 9.0), ((2092, 2262), -10.6, 10.0), ((2140, 2380), -11.0, 12.0), ((2196, 2545), -12.4, 15.0),
            ((2246, 2710), -16.8, 17.0), ((2288, 2875), -22.5, 19.0), ((2318, 3030), -27.0, 20.0), ((2332, 3170), -30.8, 20.0),
            ((2334, 3290), -33.6, 20.0), ((2318, 3390), -35.0, 20.0), ((2284, 3458), -35.4, 20.0), ((2238, 3500), -35.6, 20.0),
            ((2182, 3511), -35.6, 19.0), ((2116, 3490), -33.0, 18.0), ((2030, 3432), -25.0, 16.0), ((1940, 3350), -18.0, 13.0),
            ((1850, 3262), -14.6, 11.0), ((1760, 3185), -12.4, 10.0), ((1660, 3130), -11.0, 9.0), ((1540, 3104), -10.0, 9.0),
            ((1420, 3097), -9.7, 9.0), ((1316, 3096), -9.6, 9.0)]
PAD_RIGHT = [(*_pad(*at), low, wide) for at, low, wide in PAD_EDGE]
RIDGE = [(-80.0, -16.0), (-70.0, -12.6), (-57.0, -8.2), (-42.0, -4.2), (-27.0, -1.5), (-14.0, -0.3), (0.0, 0.0), (14.0, 0.0), (22.0, -1.0), (30.0, -2.6)]

PAD = dict(left=(-41.6, 0.9), right=(20.3, -24.8), dpad=(-21.6, -24.5),
           stick=dict(hill=(16.4, 11.6), hole=9.9, up=3.8, cap=9.7, top=12.4, tilt=14.0), cross=dict(hill=(18.0, 15.0), hole=12.9, up=3.6, r=11.8),
           buttons=dict(a=(42.8, -11.3), b=(54.1, 0.0), x=(31.6, 0.0), y=(42.8, 11.4)), button=5.35, press=1.6,
           guide=(0.45, -0.7), ball=7.55, ring=(7.7, 8.95), back=(-14.8, -0.6), start=(15.8, -0.7), small=(3.9, 3.35))
PAD_VIEW = (-79.0, 79.0, -79.0, 31.0)
PAD_LIES = dict(at=(160.0, 78.0), turn=36.0, lean=62.0)       # beside the standing console: its Guide button, its turn, how far it is stood up
PAD_FLAT = dict(at=(96.0, -78.0), turn=-8.0, lean=5.0)        # in front of the one lying flat


def ridge(y):
    """The controller's face along its depth, its edges' rounding left out."""
    if y <= RIDGE[0][0]:
        return RIDGE[0][1]
    for (y0, z0), (y1, z1) in zip(RIDGE, RIDGE[1:]):
        if y <= y1:
            t = (y - y0) / (y1 - y0)
            return z0 + (z1 - z0) * t * t * (3 - 2 * t) if z0 == z1 else z0 + (z1 - z0) * t
    return RIDGE[-1][1]


# ---- The textures ----------------------------------------------------------------------------------------------------------

REGIONS = dict(front=(2, 2, 1020, 274), top=(2, 280, 792, 664))
SWATCHES = dict(case=(824, 304), rim=(864, 304), dark=(904, 304), under=(944, 304), gap=(984, 304), socket=(824, 344), metal=(864, 344),
                window=(904, 344))
PARTS = dict(back=(2, 2, 1020, 274), grille=(2, 280, 716, 230), face=(2, 514, 632, 440), disc=(722, 280, 300, 300), latch=(638, 584, 380, 84),
             guide=(638, 672, 160, 160), a=(802, 672, 80, 80), b=(886, 672, 80, 80), x=(802, 756, 80, 80), y=(886, 756, 80, 80),
             bar=(638, 840, 380, 40), eject=(638, 884, 60, 60))
PART_SWATCHES = dict(white=(720, 904), grey=(760, 904), chrome=(800, 904), nose=(840, 904), cap=(880, 904), dark=(920, 904), band=(960, 904),
                     lit=(1000, 904), grille=(720, 944), rubber=(760, 944), disc=(800, 944), tray=(840, 944), shiny=(880, 944), ringed=(920, 944),
                     bumper=(960, 944), edge=(1000, 944), glint=(720, 984), mirror=(760, 984))
COLOURS = dict(case="#FFFFFF", gloss="#FFFFFF", parts="#FFFFFF")

FPS = 30
LENGTH = 310                                    # just over 10 s
