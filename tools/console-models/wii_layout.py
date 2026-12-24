"""The Wii card's measurements, shared by wii_print.py (which draws its printing) and wii.py and wii_remote.py (which build
it). Plain Python: Blender's Python imports it too.

The Wii (2006), the white RVL-001, 44 x 157 x 215.4 mm (Nintendo's figures), standing in its grey stand, its remote (36.2 x
148 x 30.8) leaning on its right side. The console's own frame, millimetres: x from its middle (left to right), y back from
its front, z up from its foot. The stand tips that frame back by LEAN; TABLE is how far its origin is above the table.

One adjustment solved the cameras of three photographs, the case's corners and the stand's together: Evan-Amos's from the
front right and from behind on Wikimedia Commons (to 4 pixels of 2500, about half a millimetre) and the Science Museum
Group's of the console alone (object 2009-4; to 1.3 of 1536). The photographs were then flattened onto each face and read off
in millimetres. The console's design patent (US D531,228: front, back and sides square on) gives the same corner cuts, slot
and buttons, and iFixit's photographs the rubber feet and vents of its left side. The remote is off a side view and one from
above (both Wikimedia Commons), its back off iFixit's.

The case: a box with sharp corners (EDGE), its front left edge cut off (CUT) and its foot's back corner too (HEEL). The front
is a block of its own (SEAM), the back a strip (STRIP); between them the glossy right panel, and over it the two doors of the
GameCube's sockets (DOORS). Its front: the disc slot (SLOT), wider in the middle, in a bevelled recess; POWER, RESET, EJECT
and the SD card's door, which bend round the cut. The stand: a trough whose rim and foot are level with the table and whose
ends lean with the console (STAND), open at the back.

Two textures (ATLAS square): `print` (SIDES: the two sides, the top) and `media` (REGIONS: the front with its cut, unrolled;
the back; the remote's face; swatches). A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH, HEIGHT = 44.0, 215.4, 157.0
HALF = WIDTH / 2
LEAN = 10.2                      # degrees
TABLE = 43.3
EDGE = 1.0                       # the edges' rounding
CUT = 8.5                        # the front left edge's, across and back
HEEL = (18.8, 19.0)              # the foot's back corner's: forwards, up
BEND = CUT - HALF                # the x where the front meets the cut
SEAM, STRIP = 15.2, 204.6        # y
DOORS = dict(line=153.7, split=138.9, notches=((71.5, 85.0), (164.0, 178.0)))       # their edge (z), the gap between (y)
FOOT_LINE = [(15.2, 3.6), (184.0, 4.3), (203.4, 23.6), (203.4, 153.7)]              # the right panel's edge (y, z)

# The disc slot: its middle (x), its ends (z), half its width at its ends and in its middle, its recess's edge round it, how
# deep the recess, the lip that glows, and the dark behind it go.
SLOT = dict(x=12.6, z=(13.7, 143.7), half=(2.9, 3.75), bevel=2.6, deep=1.5, lip=3.4, dark=9.0, lip_in=0.8)
# What bends round the cut: from u (along the front, then the cut) to its right end, its bottom and top, how far out.
BUTTONS = dict(power=(-19.4, -2.8, 136.9, 142.6, 0.8), reset=(-19.4, -2.8, 123.4, 127.9, 0.8), eject=(-19.4, -2.8, 13.7, 19.4, 0.8),
               door=(-19.4, -2.1, 47.5, 109.3, 0.3))
LIGHT = (-11.7, 139.6, 0.75)     # in POWER

# The back (u to the right as it is looked at: the console's left): the USB sockets, the vents (left, top, pitch across and
# down, hole), the sensor bar's socket, the picture's and the mains', their top left corners cut off.
BACK = dict(usb=(-4.4, 12.2, 121.1, 136.3), vents=(-19.5, 99.9, 7.0, 6.95, 5.9, 5.6),
            sensor=(-10.7, -4.0, 42.5, 51.4, 2.4), av=(0.3, 11.8, 35.0, 58.5, 3.0), mains=(-3.2, 11.8, 19.2, 29.5, 2.8))
# The left side: the rubber feet it lies on (y and z, from and to), its vents (y; z), how far the feet stand out.
FEET = dict(at=[(205.6, 213.0, 140.3, 152.0), (13.6, 21.8, 133.4, 145.2), (13.6, 21.8, 11.0, 22.6)], out=1.6)
VENTS = dict(y=(15.6, 18.0), z=[(98.8, 127.8), (63.8, 92.8), (28.8, 57.8)])

# The stand: half its width, its ends (y), its rim and its foot (z at its front), its corner's cut, its walls' inner faces
# (x; y at the front), the height its back is cut down to, its black feet (how high, how deep).
STAND = dict(half=27.5, y=(1.8, 218.5), rim=-1.2, foot=-41.4, cut=7.0, edge=0.9, inner=22.9, front=5.5, notch=16.4,
             feet=(2.2, 12.0))

# The remote: x from its middle, L up from its foot, D back from its face. Its corners, its edges, its seam; its depth up its
# length; its back's rounding; its buttons (x, L, radius, height); the cross; the lights; the speaker's holes; B, as a (L, D)
# outline; the battery door's edge; where it is held.
REMOTE = dict(size=(36.2, 148.0), corner=5.0, edge=1.6, seam=6.9, round=10.5,
              depth=[(0.0, 19.0), (6.5, 29.8), (88.0, 29.7), (94.0, 29.2), (100.2, 27.8), (104.9, 25.9), (111.8, 22.4),
                     (115.6, 20.7), (119.5, 19.6), (124.0, 19.2), (134.9, 19.5), (145.0, 19.6), (148.0, 17.6)],
              power=(-9.3, 141.0, 2.7, 0.5), a=(0.0, 102.0, 5.7, 2.2), minus=(-10.05, 77.5, 2.85, 1.2), home=(0.0, 77.5, 2.75, 0.6),
              plus=(10.05, 77.5, 2.85, 1.2), one=(0.0, 39.3, 3.95, 1.9), two=(0.0, 26.3, 3.95, 1.9),
              cross=(0.0, 123.8, 9.1, 2.95, 2.8), lights=([-9.8, -3.27, 3.27, 9.8], 15.5, 1.8),
              speaker=(2.55, 2.75, 52.1), trigger=[(105.3, 25.0), (107.9, 28.2), (109.7, 29.1), (110.9, 28.2), (112.6, 24.8),
                                                   (115.6, 21.7), (119.5, 19.9), (123.4, 19.0)], trigger_half=6.9,
              battery=(19.0, 93.6, 6.8), held=(52.0, 13.0))
# How it leans at rest: turned towards the front, leaning on the side, its top towards the front (degrees); where its foot is.
REST = dict(turn=24.0, lean=13.0, roll=12.0, y=127.0)

COLOURS = dict(case="#FFFFFF")
SIDES = dict(right=(0, 0, 1024, 746), left=(0, 754, 448, 262), top=(456, 754, 560, 114))
REGIONS = dict(front=(0, 0, 306, 1012), remote=(314, 0, 238, 973), back=(560, 0, 256, 912))
SWATCHES = {name: (840 + 32 * (k % 6), 16 + 32 * (k // 6)) for k, name in enumerate((
    "case", "gap", "wall", "dark", "black", "line", "stand", "stand_in", "foot", "rubber", "metal", "red", "remote", "seam",
    "button", "clear", "glow", "glow_in", "halo", "led", "green", "standby", "lens", "vent"))}

FPS = 30
LENGTH = 300                 # 10 s


def along(points, t):
    """The value at t on straight lines through (t, value) points."""
    t = min(max(t, points[0][0]), points[-1][0])
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return points[-1][1]


def slot_outline(grow=0.0, rows=12, steps=8):
    """The disc slot in the front (x, z), anticlockwise, grow wider all round: round ends, its sides bowed out."""
    (z0, z1), (end, middle), x = SLOT["z"], SLOT["half"], SLOT["x"]
    low, high = z0 + end, z1 - end

    def half(z):
        return end + (middle - end) * math.sin(math.pi * (z - low) / (high - low)) + grow
    heights = [low + (high - low) * k / rows for k in range(rows + 1)]
    r = end + grow
    top = [(x + r * math.cos(math.pi * k / steps), high + r * math.sin(math.pi * k / steps)) for k in range(1, steps)]
    foot = [(x - r * math.cos(math.pi * k / steps), low - r * math.sin(math.pi * k / steps)) for k in range(1, steps)]
    return [(x + half(z), z) for z in heights] + top + [(x - half(z), z) for z in reversed(heights)] + foot


def clipped(u0, u1, z0, z1, cut):
    """A socket's outline in the back, anticlockwise, its top left corner cut off."""
    return [(u0, z0), (u1, z0), (u1, z1), (u0 + cut, z1), (u0, z1 - cut)]
