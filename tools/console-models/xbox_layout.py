"""The Xbox card's measurements, shared by xbox_print.py (which draws its printing) and xbox.py and xbox_pad.py (which build
it). Plain Python: Blender's Python imports it too.

The original Xbox (2001) and its Controller S. The console's frame, millimetres: x from its middle (left to right), y back from
the middle of its jewel, z up from the table. Scaled by its 320 mm width; its depth then comes out at 258 mm (published figures:
259 to 265).

One adjustment solved the cameras of nine of Evan-Amos's photographs on Wikimedia Commons together (from above, the front, the
back, both sides and the four corners) with 17 of the case's corners: half of them come out within 2 pixels of 1920, about a third
of a millimetre. The photographs were then flattened onto each face and read off in millimetres. The console's design patents (US D452,282 and D452,534) give the
same plan and elevations.

The case: a lid with a shallow crown (CROWN), cut in from all four sides so that what is left is an X (ARM): square notches in
front and behind, each over a block set back in it (BLOCK, REAR), and at the sides wedges of ribs that run on down the sides
(RIBS). In front, two grooves run across all of it (GROOVES); the disc tray's door is between them, from TRAY's left end, over the
XBOX badge, to the middle of the block. Under the block's tray are eject, in its ring of light, and power. The body stands on a
smaller base (BASE). The back has five louvres right across a recess, a fan's louvres under them, and the sockets.

The Controller S is off four more of Evan-Amos's photographs, solved the same way, and its outline off one from straight above
(all Wikimedia Commons). Its size is by its plug, in that photograph too, whose block just fits the console's port: 160 mm across,
give or take 5%. Its own frame:
x from its middle, y back from the middle of its jewel, z up from its underside.

Two textures (ATLAS square): `print` (REGIONS: the front, the back, a side's vents, the jewel, dark and lit; swatches) and `pad`
(PAD_REGIONS: the controller from above; swatches). A region is (x, y, width, height) in pixels.
"""

import math

import mega_drive_layout as light

ATLAS = 1024

WIDTH = 320.0
HALF = WIDTH / 2


# ---- The lid ---------------------------------------------------------------------------------------------------------

CROWN = (94.5, 0.000226, 0.000307)              # its height at the middle, how fast it falls across and back
FACE = (129.5, 0.000405)                        # the front's (and the back's) bow: how far out it is at the middle, how fast it falls back
ARM = dict(mouth=37.0, notch=91.5, corner=157.6, tip=100.0, apex=62.5, round=4.5)   # the X: half a notch's mouth, its point's y;
                                                # an arm's front corner's x, its tip's y (at HALF); a side wedge's point's x
EDGE = 1.3                                      # the lid's edge's rounding
DISH = [(42.0, None), (41.2, 93.6), (39.6, 92.7), (37.4, 91.6), (34.4, 90.8)]       # round the jewel (radius, height)
JEWEL = dict(r=33.5, side=[(33.5, 88.5), (33.5, 91.1), (33.2, 91.8), (32.3, 92.35)], top=[(28.0, 92.75), (17.0, 93.1), (0.0, 93.25)],
             word=(50.4, 8.4), rings=(5.0, 9.0, 13.0, 17.0, 21.0, 25.0, 29.0, 32.3))     # rings: how far out each step of its light reaches


def crown(x, y):
    """The lid's height."""
    return CROWN[0] - CROWN[1] * x * x - CROWN[2] * y * y


def face(x):
    """How far out from the middle the front and the back are at x."""
    return FACE[0] - FACE[1] * x * x


def between(a, b, count):
    """count points from a up to, not including, b."""
    return [tuple(p + (q - p) * k / count for p, q in zip(a, b)) for k in range(count)]


def quarter():
    """The lid's outline from its front notch's point round to its right wedge's, not including that."""
    mouth, tip, r = ARM["mouth"], (HALF, -ARM["tip"]), ARM["round"]
    corner = (ARM["corner"], -face(ARM["corner"]))
    notch, front = (0.0, -ARM["notch"]), (mouth, -face(mouth))
    points = between(notch, (29.0, -120.7), 3) + [(29.0, -120.7)]                   # the line runs on past the block's side
    points += [(x, -face(x)) for x in [mouth, 48.0, 62.0, 77.0, 92.0, 106.0, 119.0, 131.0, 143.0]]
    length = math.dist(corner, tip)
    a = (corner[0] - r, -face(corner[0] - r))
    b = tuple(c + (t - c) * r / length for c, t in zip(corner, tip))
    for k in range(5):                                      # the arm's front corner, rounded
        t = k / 4
        points.append(tuple(p * (1 - t) ** 2 + c * 2 * t * (1 - t) + q * t * t for p, c, q in zip(a, corner, b)))
    points += [tip, (155.4, -ARM["tip"] + 4.6 * 1.026)]
    return points + between(points[-1], (ARM["apex"], 0.0), 7)[1:]


def lid():
    """The lid's outline, anticlockwise from above, from its front notch's point."""
    q = quarter()
    right = q + [(ARM["apex"], 0.0)] + [(x, -y) for x, y in reversed(q)]
    return right + [(-x, y) for x, y in reversed(right[1:-1])]


# ---- The front -------------------------------------------------------------------------------------------------------

BLOCK = dict(half=31.7, y=126.3, bow=0.0012, foot=15.4, top=87.1, back=88.4)   # the middle's: its top's height in front and at the
                                                                                # notch's point
GROOVES = dict(wing=((62.3, 63.5), (77.2, 78.3)), block=((62.8, 64.2), (78.0, 79.2)), deep=1.3)      # heights, from and to
TRAY = (-127.2, -0.3)                                                           # the tray's door's ends
BADGE = (-99.7, 70.7, 45.4, 7.7)                                                # XBOX: its middle (x, z), its width and height
PORTS = dict(x=(-93.7, -57.8, 57.8, 93.7), z=29.7, size=(23.6, 16.0), deep=4.2, slope=0.9, hole=(17.8, 10.0), key=(20.6, 4.6),
             number=46.0)
EJECT = dict(at=(-0.1, 46.0), r=6.9, out=0.9, ring=9.0)
POWER = dict(at=(-0.1, 26.4), r=4.1, out=0.9, dish=5.4)
MARKS = dict(microsoft=(137.0, 22.2, 27.2, 4.6), disc=(99.6, 70.2, 12.9, 6.2), dolby=(127.0, 70.2, 18.2, 6.2))


def foot(x):
    """The bottom of the front's and the back's walls: lower towards the middle."""
    return 12.9 + 0.0000745 * x * x


def block(x):
    """How far out the block's front is at x."""
    return BLOCK["y"] - BLOCK["bow"] * x * x


# ---- The sides, the base and the back ---------------------------------------------------------------------------------

SIDE = dict(x=154.0, floor=2.8, flare=[(156.2, 96.6), (158.2, 92.5), (154.0, 82.0)], foot=11.6, rise=2.6)       # the wedges' floor
                                                                                             # is this far under the crown
RIBS = dict(count=21, pitch=8.0, out=157.2, inner=65.4, wide=(4.2, 1.6), over=(0.9, 3.1), foot=11.9)     # each from its inner end
                                                                                              # to its outer: its width, how high
VENTS = dict(z=((21.0, 44.6), (51.8, 75.6)), y=(1.0, 4.9))                     # the slots: heights; y from the rib in front
BASE = dict(half=(148.5, 150.0), front=(105.5, 0.00039), back=(127.3, 0.00053), z=(1.3, 14.6))
FEET = dict(at=(122.0, 84.0), size=(38.0, 14.0), turn=45.0)
REAR = dict(half=31.8, y=126.0, bow=0.0012, foot=72.4, top=85.5, back=86.8)    # the block behind
RECESS = dict(half=119.0, top=72.4, deep=6.5, panel=37.0)                      # the louvres': behind the back's face; the sockets'
                                                                                # panel's top
LOUVRES = dict(top=(70.4, 62.8, 55.0, 47.1, 39.2), thick=2.0, half=117.0)
FAN = dict(top=(30.9, 23.1, 15.2, 7.4), thick=1.8, x=(10.5, 76.5), root=(5.0, 82.5))
INLET = dict(at=(100.0, 18.9), size=(25.6, 17.8), rim=2.0)
AV, LAN = (-44.0, -11.9, 13.4, 25.2), (-110.4, -92.7, 11.5, 26.6)              # x, x, z, z
LABEL = (120.0, 146.0, 5.0, 12.0)


def base_front(x):
    return BASE["front"][0] - BASE["front"][1] * x * x


def base_back(x):
    return BASE["back"][0] - BASE["back"][1] * x * x


# ---- The Controller S ------------------------------------------------------------------------------------------------

# Its right half's outline, from the middle of its far edge round to the middle of its near one.
PAD_RIGHT = [(0.0, 27.0), (13.5, 28.1), (25.0, 31.2), (28.1, 32.9), (37.4, 30.2), (53.6, 22.9), (60.3, 16.3), (66.9, 2.9), (72.3, -10.4),
             (75.6, -21.2), (78.2, -33.3), (80.1, -47.8), (79.6, -61.4), (77.6, -73.5), (73.6, -82.9), (66.9, -87.8), (60.3, -86.5),
             (53.5, -80.9), (46.8, -70.7), (42.2, -60.8), (39.9, -57.2), (27.0, -54.7), (13.5, -53.4), (0.0, -53.0)]
PAD = dict(jewel=(13.2, 17.4), word=(18.6, 3.1), x=(19.0, 15.0), left=(-45.0, -2.0), right=(22.0, -28.0), stick=(14.6, 10.6, 11.6), dpad=(-23.0, -28.0),
           pad_r=(16.0, 12.4), buttons=dict(y=(44.8, 10.2), x=(32.6, -1.9), b=(56.8, -2.3), a=(44.7, -14.0)), button_r=5.1,
           plate=17.2, small=dict(black=(59.1, -24.8), white=(46.8, -34.4)), small_r=4.3, menu=dict(back=(-60.8, -20.2), start=(-51.8, -29.4)),
           menu_r=3.5, height=37.7, seam=17.0, tip=9.0)
PAD_AT = (38.0, -192.0, -12.0)                                                    # where it lies: its jewel's x and y, how it is turned
PAD_LEAD = [(34.0, -150.0), (-2.0, -150.0), (-38.0, -160.0), (-70.0, -181.0), (-92.0, -184.0)]     # its cable's way over the table
PAD_VIEW = (-82.0, 82.0, -91.0, 36.0)


def pad_top(x, y):
    """The controller's face before its edge is rounded."""
    z = PAD["height"] - 0.0012 * x * x
    if y > 0:
        z -= 0.0042 * y * y
    return z - 0.0095 * max(0.0, -y - 34.0) ** 2


def pad_edge(y):
    """How much of its edge is rounded: the grips are round all over."""
    t = min(1.0, max(0.0, (-y - 34.0) / 26.0))
    return 6.0 + 11.0 * t * t * (3 - 2 * t)


# ---- The light in it -------------------------------------------------------------------------------------------------
# It is black on a dark grid and stays black: what a studio's lamps would leave on it, seen as the card is turned, is in its vertex
# colours and in its printing, as the Mega Drive's is (mega_drive_layout.sheen, mega_drive.lit).
YAW, PITCH = 13.0, 45.0                          # degrees: its left end to the viewer, its top tipped up
# Where each lamp is (the viewer's directions), how bright and how sharp: a broad one over it, one that lies across the top, one that
# catches the edges in front, one the edges behind, and one at each side.
LAMPS = (((-0.25, 0.90, 0.38), 0.014, 3.0), ((-0.22, 0.80, 0.56), 0.050, 34.0), ((-0.05, 0.06, 0.99), 0.30, 40.0), ((0.05, 0.99, 0.10), 0.26, 40.0),
         ((-0.90, 0.20, 0.38), 0.060, 7.0), ((0.72, 0.52, 0.46), 0.16, 18.0))
BOXES = (((-0.42, 0.90, 0.10), 0.90, 0.30), ((0.50, 0.80, -0.30), 0.95, 0.26))
SATIN = (174, 180, 192)                          # a black part's swatch, which the light is a share of: cool, as the launcher's low
                                                 # light is warm


def lit(n, share=1.0):
    """The colour of a black satin face looking along n, as the printing has it."""
    v = light.sheen("body", light.seen(n, YAW, PITCH), BOXES, LAMPS) * share
    return tuple(srgb(linear(c / 255.0) * v) for c in SATIN)


def linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def srgb(v):
    v = min(1.0, max(0.0, v))
    return round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))


# ---- The textures ----------------------------------------------------------------------------------------------------

FRONT_VIEW, SIDE_VIEW = (-160.0, 160.0, 0.0, 92.0), (-82.0, 82.0, 10.0, 84.0)   # x or y, from and to; z, from and to
REGIONS = dict(front=(0, 0, 1024, 294), back=(0, 302, 1024, 294), jewel=(0, 604, 412, 412), jewel_lit=(420, 604, 412, 412),
               side=(840, 604, 184, 83))
SWATCHES = {name: (856 + 32 * (k % 5), 710 + 32 * (k // 5)) for k, name in enumerate((
    "body", "gloss", "dark", "wedge", "gap", "silver", "ring", "ring_lit", "green", "green_lit", "halo", "metal", "rubber", "label",
    "plug", "base", "jewel_edge"))}
PAD_REGIONS = dict(face=(0, 0, 1024, 794), jewel=(0, 802, 220, 220), a=(228, 802, 96, 96), b=(332, 802, 96, 96), x=(436, 802, 96, 96),
                   y=(540, 802, 96, 96))
PAD_SWATCHES = {name: (660 + 32 * (k % 10), 818 + 32 * (k // 10)) for k, name in enumerate((
    "body", "gloss", "dark", "a", "b", "x", "y", "white", "cable", "plug", "metal"))}
COLOURS = dict.fromkeys(("satin", "gloss", "pad", "pad_gloss"), "#FFFFFF")

FPS = 30
LENGTH = 300                 # 10 s
