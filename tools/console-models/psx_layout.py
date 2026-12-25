"""The PlayStation's measurements, shared by psx_print.py (which draws its printing) and psx.py and psx_pad.py (which build
it). Plain Python: Blender's Python imports it too.

The first model (the PAL SCPH-1002) and the controller it came with (SCPH-1080). The console's frame, millimetres: x from its
middle (left to right), y back from its top's front edge, z up from its base's underside.

One adjustment solved the cameras of five photographs together with 24 of the console's own points and its long edges: iFixit's
teardown (guide 128089) from in front and from behind, the-liberator.net's SCPH-1002 from above, in front and behind, and
Evan-Amos's three-quarter view on Wikimedia Commons, to 1 to 4 pixels, about a quarter of a millimetre. POWER, OPEN and
RESET come out round to 1% in the three seen from above, and the lid to 2%. Its published 270 x 188 mm are over the fins and the bottom shell, as iFixit's
photograph of its underside shows: its top is 259 x 185. Its port's pins are then as far apart as the PlayStation 2's.

Its top is a pod at each end (POWER, RESET and the power light on the left, OPEN on the right) and the middle between them:
in front, a strip 2 mm below the pods over the two openings, each a memory card's shutter over a controller port; behind it the
lid, a broad disc with a round rim, in a well cut into the pods and the strip. The plate behind the disc is one piece with it:
they open together, about a hinge near the plate's back edge (HINGE). Under the lid are the well's floor, the drive's mechanism,
its spindle and the laser's lens on its sled. The ends splay towards the bottom, each with a row of fins (FINS) on a shelf. The
bottom shell (BASE) meets the top at a seam a quarter of the way up, follows its front in and out, and tucks in under itself to
the base. In the back, under the plate, the ports' panel in its recess, with PARALLEL I/O in the right pod's back and AC IN in
the left's.

The controller (PAD). Its plan is from three photographs whose cameras were solved from the crosses moulded round its d-pad and
its buttons (Evan-Amos's, and iFixit's of an SCPH-1080, guide 183580); its size from two in which it lies on the console's own
table, which agree to 1%: its discs are 80.8 mm apart. Its grips' sections are fitted to its outline in three. (The Japanese
SCPH-1010 has the same face on shorter grips.) Its frame: x from its middle, y towards its cable from the middle of its d-pad, z
up from the face of its two discs.

Two textures (ATLAS square). REGIONS: `top` (the top seen from above, planar-mapped onto every face facing up: the lid's SONY and
PlayStation marks, its grip dots, the buttons' legends, the groove to OPEN, the compact disc mark), `panel`, `parallel` and
`power_in` (the back's ports and their names, seen from behind), `shutter`, `one` and `two` (what is printed on the front), `label` (the disc's label side, a made-up game, Odyssey) and `data` (its other
side, black, as the PlayStation's discs are), and swatches. PARTS, the controller's: `face` (its face from above), `up`,
`circle` and so on (its buttons' tops), `plug` (the plug's top), and swatches. A region is (x, y, width, height) in pixels.
"""

import math
import os
import re

ATLAS = 1024

# ---- The pods, the strip and the lid -----------------------------------------------------------------------------------
WIDTH, DEPTH, TOP = 270.0, 190.0, 50.0        # what the top's printing spans (over the fins; y from -3), and the pods' height
FRONT_Y = -3.0
SEAM = 12.3                                   # where the pods stand on the bottom shell
# A pod's plan, for the right one: its inner side in front and behind, its outer side, its front and its back, at the top and at
# the seam (its walls splay between them); its corners' radii: the two outer ones, its inner front and its inner back.
POD = dict(top=(61.4, 62.5, 129.4, 0.0, 185.0), seam=(60.3, 62.5, 131.2, -1.9, 186.8), corners=(5.0, 2.4, 4.0))
ROUND = dict(edge=1.8, side=3.6)              # the rounding of its top's edges: its front and back, and its outer side
STRIP = dict(z=47.6, y=1.7, x=61.5, round=1.3)    # the middle's top and front face
LID = dict(y=91.2, r=81.5, low=46.9, hollow=52.4, wall=1.8,      # its middle; its rim's foot; the ceiling in it, its wall
           rim=((81.5, 46.9), (81.5, 50.2), (81.0, 51.8), (79.7, 53.0), (77.6, 53.8), (70.0, 54.4), (54.0, 55.0), (30.0, 55.3), (0.0, 55.4)))
CLAMP = dict(r=9.6, height=3.4)               # the ring under its middle
PLATE = dict(x=60.4, back=181.6, z=48.2, foot=(182.7, 35.8), round=1.0)    # behind it, one piece with it
HINGE = (172.0, 40.0)                         # the axis both open about: y, z
WELL = dict(r=81.9, lip=1.1, drop=2.0, floor=34.0)               # its wall; how much wider it is at the pods' top, and how deep that slopes
CAVITY = dict(y=(166.0, 181.7), z=25.4, sill=33.2)               # behind the drive, where the plate swings down; the panel's top
MECHANISM = dict(depth=1.5, outline=[(-55.5, 16.9), (-55.5, 43.4), (-47.3, 59.8), (-31.8, 67.5), (-16.4, 64.6),
                                     (-9.4, 55.5), (1.9, 65.1), (20.6, 62.7), (31.8, 41.0), (31.8, 16.9),
                                     (20.6, -7.2), (-9.4, -24.1), (-35.7, -12.1)])   # about the spindle, sunk
SPINDLE = dict(r=11.1, top=TOP - 9.5, cap=3.6, cap_height=1.4)   # the turntable at the lid's middle; its centring cap
LENS = dict(at=(-16.0, 18.1), r=2.4, sled=(13.5, 29.0), reach=31.8)   # about the spindle; its sled's size, and its
#                                  middle's distance out from the spindle, on the line through the lens

# x, y, the cap's radius, how much wider its well is at the top, and how deep that slopes.
BUTTONS = dict(power=(-95.2, 28.8, 17.7, 2.5, 1.6), reset=(-103.6, 68.4, 8.3, 1.7, 1.2), open=(95.2, 28.8, 17.7, 2.5, 1.6))
BUTTON = dict(gap=0.45, depth=6.0, edge=0.4, crown=0.3)    # round each cap; its edge below the top, its middle above
LED = dict(x=-95.2, width=2.4, back=6.4, down=47.4, frame=2.6)      # the power light's window over the front edge: from `back`
#                                  on the top to `down` on the front; the sloping frame round its foot
GROOVE = 0.7                                              # from the lid's well to OPEN's, on the line between them
DOTS = dict(r=(71.8, 77.1), angles=(-25.6, -29.3, -33.1, -36.9), size=1.1)   # the lid's grip, about its middle
MARKS = dict(sony=(0.0, 138.6, 31.6, 5.4), mark=(-0.2, 58.5, 19.0, 14.6), word=(-0.2, 47.0, 27.2, 5.6), disc=(50.4, 171.6, 9.0, 4.4))   # middle and size
#            each legend's middle and width on its cap
LEGENDS = dict(power=(-95.5, 29.7, 17.2), reset=(-103.6, 69.2, 9.7), open=(94.9, 29.6, 12.6))

# ---- The front, the sides and the back ---------------------------------------------------------------------------------
# A front opening, centred at x and -x: its frame (half its width, z, corners), the memory card's shutter (half its width, z, how far
# in), the port's hollow (half its width, z, corners at its foot, how deep), its three blocks of three pins (their ends from the middle, z,
# how far in), the pins' pitch.
PORT = dict(x=32.1, half=23.7, z=(9.0, 33.9), r=3.4, rim=1.7, floor=1.3, shutter=(20.8, 25.9, 31.9, 1.5), hollow=(19.9, 14.3, 21.9, 3.6, 8.0),
            blocks=((-18.0, -6.4), (-5.7, 5.7), (6.4, 18.0)), block=(16.1, 20.1, 3.0), pins=4.0, pin=0.66)
WORD_CARD = (28.3, 24.7)                      # MEMORY CARD on the shutter: its height, its width
NUMBERS = 39.3                                # the 1's and the 2's
FINS = dict(y=5.4, pitch=5.0, count=35, thick=(2.7, 1.9), outer=(133.7, 135.0), top=(41.8, 45.4), shelf=(17.0, 13.9))   # along each end: the
#                                  first; how thick at the wall and at the edge; how far out at the top and at the foot; its top at its edge and at
#                                  the wall; the shelf they stand on, its top and its lip's foot
BASE = dict(lip=5.9, middle=(13.2, 6.0), round=3.0, inset=(14.0, 11.0, 2.8), feet=(97.5, 32.6, 165.0, 13.2, 3.4))   # the bottom shell's foot; the middle's
#                                  seam and foot; how far in its underside is in front, at the sides and behind; the feet: x, y, y, half, height
PARALLEL = dict(x=(66.0, 130.0), z=(8.7, 31.0), r=2.4, deep=3.0, metal=(71.6, 124.0, 10.3, 21.8), name=(82.0, 114.0))      # in the right pod's back
AC_IN = dict(x=(-104.4, -83.6), z=(11.9, 25.1), r=1.6, deep=2.0, pins=(-90.4, -98.9), name=(-106.0, -84.0))   # in the left's
PANEL = dict(x=55.0, y=183.2, z=(8.8, 24.7), r=1.6, deep=5.0)                       # the ports' recess, under the plate
JACKS = dict(z=16.8, r=4.2, length=9.0, at=dict(red=26.7, white=11.7, yellow=-9.1))   # AUDIO OUT R, L, VIDEO OUT

DISC = dict(r=60.0, hole=7.5, thickness=1.2)
SEAT = (0.0, LID["y"], SPINDLE["top"] + DISC["thickness"] / 2)      # on the turntable

COLOURS = dict(case="#808184", dark="#1C1D20")

# ---- The controller ----------------------------------------------------------------------------------------------------
PAD = dict(
    disc=40.4, disc_r=24.2, rim=1.7, cross=(6.7, 18.1, 1.4),     # its discs; the crosses moulded in them: half an arm, their reach, their corners
    button=12.0, button_r=5.1, hole=5.75, button_z=2.5,
    arm=(3.85, 12.5, 6.3, 3.0), arm_gap=0.55, arm_z=2.5,         # one of the d-pad's: half its width, its end, where it narrows, its point
    plate=(18.4, -16.7, -4.2),                                   # what joins them: its far and near edges, its height
    select=(-9.2, -8.4, 7.0, 4.6), start=(8.4, -8.5, 7.6, 5.2), small_z=1.7,
    sony=(0.0, 12.0, 25.2, 4.5), mark=(-0.1, 2.2, 7.2, 5.7), word=(0.0, -3.0, 14.4, 3.0), legends=dict(select=(-8.9, -13.7, 11.5), start=(8.9, -13.7, 9.4)),
    # A grip from under its disc to its tip: x, y, half its width, its top, its bottom.
    grip=[(40.4, 9.0, 22.8, -5.0, -26.0), (41.0, 2.0, 23.2, -4.4, -29.0), (43.4, -8.0, 22.6, -4.0, -33.0), (47.2, -20.0, 20.8, -5.4, -37.2), (51.2, -31.0, 19.4, -14.0, -41.0),
          (53.7, -39.0, 18.2, -21.2, -42.0), (55.0, -45.0, 16.4, -25.8, -41.8), (55.7, -49.5, 13.6, -29.0, -41.0), (56.0, -52.8, 9.6, -31.8, -39.4), (56.2, -54.8, 4.6, -34.2, -37.6)],
    square=0.72,
    shoulder=dict(x=(27.6, 53.2), y=35.4, z=(-5.2, -34.0), button=(30.6, 50.2, 36.4), upper=(-8.6, -17.0), lower=(-20.6, -31.0)),
    wire=2.6, cable=(1.0, -13.0), tip=-5.4)
PAD_VIEW = (-66.0, 66.0, -26.0, 26.0)          # what `face` covers: left, right, near and far
PAD_AT = dict(at=(62.0, -58.0), turn=-4.0)      # where it lies: its frame's middle, how far it is turned
FERRITE = dict(r=9.0, length=42.0, at=(-43.0, -66.0), way=(0.24, 0.97))
LEAD = ((42.0, -14.0), (0.0, -11.0), (-40.0, -11.0), (-74.0, -19.0), (-90.0, -46.0), (-86.0, -78.0), (-68.0, -96.0))           # its cable's way over the table
PLUG = dict(x=-32.1, z=17.6)

REGIONS = dict(top=(0, 0, 1024, 720), label=(752, 726, 270, 270), panel=(0, 726, 560, 117), power_in=(566, 726, 118, 105), parallel=(0, 850, 250, 118),
               shutter=(256, 850, 300, 44), one=(562, 850, 45, 62), two=(612, 850, 45, 62), data=(650, 914, 100, 100))
PANEL_VIEW, PARALLEL_VIEW, POWER_VIEW = (-61.0, 61.0, 8.0, 33.5), (64.0, 132.0, 8.0, 40.0), (-109.0, -81.0, 8.0, 33.0)   # x, x, z, z
NUMBER = (4.2, 5.8)                           # what `one` and `two` cover
SWATCHES = {name: (16 + 32 * k, 1000) for k, name in enumerate((
    "case", "led", "dark", "lens", "metal", "red", "white", "yellow", "black", "sled", "frame", "gap", "shutter", "shelf"))}
PARTS = dict(face=(0, 0, 1022, 403), triangle=(0, 410, 150, 150), circle=(156, 410, 150, 150), cross=(312, 410, 150, 150), square=(468, 410, 150, 150),
             plug=(624, 410, 380, 270))
PART_SWATCHES = {name: (16 + 32 * k, 1000) for k, name in enumerate(("body", "black", "dark", "cable", "seam", "arm", "small"))}

FPS = 30
LENGTH = 300                 # 10 s


def lettering(name):
    """A part of psx_lettering.svg: its loops, in millimetres (y up, or away from the viewer)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "psx_lettering.svg"), encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in loop.split())]
            for loop in path.replace("M", "").split("z") if loop.strip()]


def pod_plan(level, by=(0.0, 0.0), well=WELL["r"], steps=5, along=(6, 15, 6, 15)):
    """The right pod seen from above, anticlockwise from its inner front corner, at a level (POD's `top` and `seam`, or a mix of
    them), its front and back brought in by by[0] and its outer side by by[1], cut by the lid's well."""
    front, back, side, near, far = level
    big, small, inner = POD["corners"]
    near, far, side = near + by[0], far - by[0], side - by[1]
    front, back = front + by[0], back + by[0]
    arc = lambda cx, cy, r, a0: [(cx + r * math.cos(math.radians(a0 + 90 * k / steps)), cy + r * math.sin(math.radians(a0 + 90 * k / steps)))  # noqa: E731
                                 for k in range(steps + 1)]
    line = lambda p, q, n: [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(1, n)]  # noqa: E731
    small, inner, big = (max(0.3, r - by[0] * 0.7) for r in (small, inner, big))
    a, b = arc(front + small, near + small, small, 180), arc(side - big, near + big, big, 270)
    c, d = arc(side - big, far - big, big, 0), arc(back + inner, far - inner, inner, 90)
    y = LID["y"]
    high, low = y + math.sqrt(well ** 2 - back ** 2), y - math.sqrt(well ** 2 - front ** 2)
    first, last = math.atan2(high - y, back), math.atan2(low - y, front)
    count = 26
    curve = [(well * math.cos(first + (last - first) * k / count), y + well * math.sin(first + (last - first) * k / count)) for k in range(count + 1)]
    return a + line(a[-1], b[0], along[0]) + b + line(b[-1], c[0], along[1]) + c + line(c[-1], d[0], along[2]) + d + \
        line(d[-1], curve[0], 4) + curve + line(curve[-1], a[0], 4)


def arm(grow=0.0):
    """One of the d-pad's arms, a pentagon pointing at its middle, grown on all sides: (across, out) points."""
    half, end, narrow, point = PAD["arm"]
    return [(-half - grow, end + grow), (half + grow, end + grow), (half + grow, narrow - grow * 0.4), (0.0, point - grow * 1.3), (-half - grow, narrow - grow * 0.4)]
