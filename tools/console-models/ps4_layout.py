"""The PlayStation 4 card's measurements, shared by ps4_print.py (which draws its printing) and ps4.py and ps4_pad.py (which
build it). Plain Python: Blender's Python imports it too.

The first PlayStation 4 (CUH-1001A) and its DualShock 4. The console's frame, millimetres: x from its middle (left to right), y
back from the foot of its front, z up from its underside.

One adjustment solved the cameras of four of Evan-Amos's photographs on Wikimedia Commons together (its four corners,
Sony-PlayStation-4-PS4-Console-FL, FR, BL and BR) with the case's section: 57 corners, half of them to within 2 pixels of 3840, a
quarter of a millimetre. Scaled by Sony's 275 mm width, it comes out 305.4 deep and 52.4 high (Sony's: 305 and 53, which must
count its feet). The photographs were then flattened onto each face and read off in millimetres; iFixit's teardown (guide 19493)
agrees with them.

The case: two decks whose fronts and backs lie in two parallel planes leaning back 29.8 degrees (SLANT), so from the side it is a
parallelogram, its top overhanging its back; the slit between them (SLIT), whose inner walls (CORE) are 8 mm in at the front and
2 mm at the sides; the groove (GROOVE) that parts the glossy piece on the left from the matte one, over the top and down both
decks' fronts and backs, the light bar on its floor. In the slit: the disc slot, two USB ports, a dark recess, and vents along
the sides. Along a front or back, `b` is the distance up the slope from its foot (RISE high in all).

The DualShock 4 is off four more photographs (three of Evan-Amos's, two of them with the console, and the top view on Commons),
their cameras solved with 16 landmarks on its face to about 0.2 mm, scaled by Sony's 162 mm width. Its rim (RIM), where its two
halves are widest, was fitted in space to its silhouettes in three of them, to 0.4 mm in the best, then drawn in by up to 3 mm where the
moulded face bulged past it. Its frame: x from its middle,
y back from the middle of its two discs, z up from their plane.

Two textures (ATLAS square): `print` (REGIONS: the console's faces; swatches) and `parts` (PARTS: the controller's face, its
buttons, the disc; swatches). A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024

# ---- The case ------------------------------------------------------------------------------------------------------------
HALF, HEIGHT = 137.5, 52.4
SLANT = 0.5726                                   # how far the front and back go back for each millimetre up
FOOT_DEPTH = 275.4                               # from the front's plane to the back's, level
RISE = HEIGHT * math.hypot(1.0, SLANT)           # the front's height along its slope
SLIT = (21.65, 30.55)                            # its floor (the lower deck's top) and its ceiling
GROOVE = dict(x=(-31.7, -28.3), deep=2.3)
EDGE = 0.9                                       # the decks' edges' rounding
FEET = dict(r=7.0, high=0.7, at=[(-112.0, 40.0), (112.0, 40.0), (-112.0, 240.0), (112.0, 240.0)])

# The slit's inner walls from above, its right half from the middle of the front to the middle of the back.
CORE_FRONT = 20.3
CORE = [(127.0, CORE_FRONT), (127.0, 38.0), (135.6, 43.0), (135.6, 256.0), (127.0, 262.0), (127.0, 280.0)]
DISC_SLOT = dict(x=(-114.6, 10.2), z=(25.2, 28.9), deep=126.0)
USB = dict(x=((17.6, 30.9), (40.7, 54.1)), z=(22.5, 28.1), deep=7.0)
RECESS = (57.0, 126.0)                           # the dark stretch right of the ports: x
PANEL = (-124.0, -114.6)                         # the lighter stretch left of the slot: x
VENTS = dict(pitch=5.65, wide=3.3, y=(44.0, 254.0), z=(26.4, 30.2))      # the holes along the side walls

# ---- What is printed on it, or let into it: x or how far from its middle, and b ----------------------------------------------
SONY = (-125.2, -102.6, 45.8, 49.7)              # x, x, b, b
LOGO = (91.4, 122.0, 44.6, 50.7)
MARK = dict(at=(-50.6, 285.0), size=(14.0, 18.0))       # the PlayStation mark on the glossy top, its top to the left
POWER, EJECT, SENSOR = 40.7, 6.9, 23.6           # on the groove's floor: the touch buttons' marks and the remote's window: b
BAR = (42.6, 59.6)                               # the light bar's part down the front: b

# The back: each opening's (x from the left as seen from behind, width, what is in it), on the upper deck and the lower one.
CELL = dict(high=19.0, upper=38.5, lower=3.6, r=1.5, wide=10.0, deep=5.0)
UPPER = [(-133.5, 10.0, "vent"), (-121.5, 10.0, "vent"), (-109.5, 22.0, "plate"), (-85.5, 22.0, "optical"), (-61.5, 22.0, "hdmi"), (-37.5, 22.0, "lan"),
         (-13.0, 23.3, "aux"), (12.3, 10.0, "seal")] + [(37.6 + 12.0 * k, 10.0, "vent") for k in range(8)]
LOWER = [(-133.5, 10.0, "seal"), (-121.5, 10.0, "vent"), (-109.5, 22.2, "mains")] + [(-85.5 + 12.0 * k, 10.0, "vent") for k in range(8)] \
    + [(12.3, 10.0, "seal")] + [(37.6 + 12.0 * k, 10.0, "vent") for k in range(7)] + [(121.6, 10.0, "seal")]

DISC = dict(diameter=120.0, thickness=1.2, out=128.0)       # out: how far in front of its seat it waits


def front_y(z):
    return z * SLANT


def back_y(z):
    return FOOT_DEPTH + z * SLANT


def on_slope(b):
    """A distance up the front's slope as a height."""
    return b * HEIGHT / RISE


# ---- The controller --------------------------------------------------------------------------------------------------------
# Its right half's rim from the middle of its far edge round to the hollow between the grips: x, y, z, how wide its rounding is.
RIM = [(0.0, 23.4, -14.0, 3.4), (14.0, 23.4, -14.0, 3.4), (27.0, 23.6, -14.0, 3.6), (33.0, 24.8, -13.6, 4.0), (40.0, 26.2, -13.0, 4.6), (47.0, 26.6, -12.4, 5.0),
       (54.0, 25.4, -11.6, 5.0), (61.2, 21.8, -10.6, 5.0), (66.6, 14.6, -10.2, 5.0), (69.8, 8.0, -10.6, 5.0), (71.2, 1.0, -12.4, 4.6), (71.9, -5.6, -15.2, 5.4),
       (72.8, -12.0, -18.6, 7.4), (74.2, -18.6, -22.0, 9.8), (75.8, -26.0, -25.8, 12.4), (77.5, -34.0, -29.6, 14.8), (79.4, -42.0, -32.6, 16.2), (80.0, -50.0, -36.8, 17.0),
       (79.3, -57.0, -40.2, 17.0), (77.2, -63.0, -42.4, 17.0), (72.6, -67.4, -44.0, 16.6), (66.6, -69.2, -44.6, 16.6), (60.6, -68.6, -44.4, 16.6), (55.4, -66.0, -43.8, 16.4),
       (51.0, -61.4, -42.2, 16.2), (47.4, -55.0, -39.4, 15.6), (44.4, -47.4, -35.4, 14.0), (41.6, -40.4, -30.0, 10.4), (37.0, -34.6, -23.0, 7.4), (28.0, -33.6, -18.0, 6.0),
       (14.0, -34.2, -17.0, 5.6), (0.0, -34.2, -17.0, 5.6)]
PAD = dict(
    disc=48.6, disc_r=18.5, button=11.42, button_r=5.05, button_up=1.9, press=1.3,
    stick=(25.06, -21.3), pod=((15.2, -17.0), (15.2, -4.6), (14.3, -1.6), (10.5, 1.2)), hole=10.1, cap=9.3, cap_z=7.6, tilt=10.5,
    ps=(0.0, -21.9), ps_r=4.55, share=(31.8, 15.4), small=(5.0, 7.8),
    touch=(25.7, -4.9, 23.6), touch_r=2.6, speaker=(-11.1, 2.87, 2.05, 0.72), ext=(-33.0, -31.0),
    key=dict(half=4.0, near=2.2, waist=6.6, far=12.2, up=2.2),
    seam=((40.0, -46.0), (81.5, -44.0)), light=(26.0, -10.6, -18.0))
# Its face across the middle, and over the discs and down the grips: y, z.
MIDDLE = [(-36.0, -10.4), (-30.0, -7.0), (-22.0, -4.5), (-12.0, -2.7), (-5.0, -1.7), (10.0, -2.2), (24.0, -3.0)]
GRIP = [(-70.0, -34.0), (-60.0, -26.0), (-46.0, -16.4), (-34.0, -8.6), (-26.0, -3.9), (-22.0, -1.7), (-18.5, 0.0), (30.0, 0.0)]
# Its underside, the same two.
UNDER_MIDDLE = [(-36.0, -23.0), (-26.0, -27.0), (-8.0, -28.0), (24.0, -25.0)]
UNDER_GRIP = [(-70.0, -50.0), (-60.0, -53.4), (-50.0, -54.0), (-38.0, -51.0), (-22.0, -43.0), (-6.0, -34.0), (10.0, -29.0), (24.0, -27.0)]
PAD_LIES = dict(at=(99.0, -60.0), turn=9.0, lean=9.0)       # its middle, how it is turned, how far its far edge is up
PAD_VIEW = (-82.0, 82.0, -71.0, 28.0)


def along(table, y):
    for (y0, z0), (y1, z1) in zip(table, table[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * max(0.0, (y - y0) / (y1 - y0))
    return table[-1][1]


def blend(middle, grip, x, y):
    t = min(1.0, max(0.0, (abs(x) - 26.5) / 6.0))
    t = t * t * (3 - 2 * t)
    return along(middle, y) * (1 - t) + along(grip, y) * t


def key_shape(grow=0.0):
    """One of the d-pad's keys, pointing at its middle: (out, across) points, grown on all sides."""
    K = PAD["key"]
    half, near, waist, far = K["half"] + grow, K["near"] - grow, K["waist"] - grow * 0.4, K["far"] + grow
    return [(near, -1.0), (waist, -half), (far - 1.0, -half), (far, -half + 1.0), (far, half - 1.0), (far - 1.0, half), (waist, half), (near, 1.0)]


# ---- The light in it ---------------------------------------------------------------------------------------------------------
# It is black on a dark grid: it stays black, and shows its shape by the light a studio's lamps leave on each face, as in the
# photographs (the matte top lightest, its front and sides a step down, the glossy piece nearly black with a soft reflection
# across its top). The launcher draws no reflections, so the flat faces' light is in the printing and the controller's, which is
# round, in its vertex colours (glow()).
YAW, PITCH = -28.0, 38.0                         # degrees: its right end to the viewer, its top tipped up
TONES = dict(top=(47, 48, 51), front=(40, 41, 44), low=(37, 38, 41), side=(33, 34, 37), back=(38, 39, 42), gloss=(8, 8, 10), sheen=(31, 33, 39), gloss_front=(7, 7, 9))
LAMPS = (((-0.35, 0.80, 0.48), 0.26, 2.0), ((-0.10, 0.62, 0.78), 0.34, 14.0), ((0.94, 0.10, 0.32), 0.16, 6.0), ((-0.94, 0.05, 0.32), 0.14, 6.0))
AMBIENT = 0.17


def seen(n):
    """A direction on the card as the viewer sees it: to the right, up, towards the viewer."""
    a, b = math.radians(YAW), math.radians(PITCH)
    x, y = n[0] * math.cos(a) - n[1] * math.sin(a), n[0] * math.sin(a) + n[1] * math.cos(a)
    return x, y * math.sin(b) + n[2] * math.cos(b), n[2] * math.sin(b) - y * math.cos(b)


def glow(n):
    """How much of its colour a round black part shows where it faces n, one of the card's own directions."""
    v = seen(n)
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        size = math.sqrt(sum(c * c for c in lamp))
        total += power * max(0.0, sum(p * q for p, q in zip(v, lamp)) / size) ** sharp
    return min(1.0, total)


# ---- The textures ------------------------------------------------------------------------------------------------------------
MARK_VIEW = (24.0, 28.0)                         # the patch round the mark, drawn finer than the top it lies on
REGIONS = dict(back=(2, 2, 1020, 224), front_matte=(2, 230, 995, 151), front_gloss=(2, 385, 635, 151), mark=(641, 385, 240, 280), groove=(890, 385, 24, 420),
               top_matte=(2, 540, 250, 416), top_gloss=(256, 540, 160, 416), side=(420, 670, 460, 80), slit_front=(2, 960, 1020, 30), slit_side=(2, 992, 1020, 30))
SWATCHES = {name: (940 + 40 * (k % 2), 402 + 40 * (k // 2)) for k, name in enumerate((
    "gloss", "gloss_edge", "matte", "matte_edge", "low", "ledge", "wall", "dark", "under", "rubber", "metal", "tongue", "bar", "blue_low", "blue", "blue_high", "white", "vent", "white_low"))}
PARTS = dict(face=(2, 2, 1002, 605), disc=(2, 612, 300, 300), triangle=(308, 612, 100, 100), circle=(412, 612, 100, 100), cross=(516, 612, 100, 100),
             square=(620, 612, 100, 100), ps=(724, 612, 100, 100))
PART_SWATCHES = {name: (326 + 40 * k, 740) for k, name in enumerate((
    "body", "disc", "key", "cap", "cap_top", "dark", "shoulder", "unlit", "lit", "ring", "white", "metal"))}
COLOURS = dict.fromkeys(("matte", "gloss", "pad", "shine", "disc"), "#FFFFFF")

FPS = 30
LENGTH = 270                                     # 9 s
