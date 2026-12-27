"""The PlayStation 5's measurements, shared by ps5_print.py (which draws its printing), ps5.py (which builds the console) and
ps5_pad.py (which builds its DualSense). Plain Python: Blender's Python imports it too.

The first PlayStation 5 with its disc drive (CFI-1000, 2020), standing on its stand. Millimetres: x from the middle of its black
front (to the right), y back from the panels' front edges, z up from the panels' feet. One adjustment solved the cameras of nine
photographs together with the panels' corners: six of iFixit's, from both front corners, from behind, from its right and lying
down (guides 138280, 141723 and 141735), and three on Wikimedia Commons; the panels' front edges and the gloss's were then
fitted to their outlines in three of them, to about half a pixel in a thousand. It is scaled by Sony's 390 mm height; its widest, from
the drive's corner to the left panel's back foot, comes out at the 104 mm Sony gives.

The panels are twisted. In front they stand 93 mm apart at the top and 37 at the foot; behind, 41 at the top and 86 at the foot.
The right one swells over the drive: near its foot it turns out from its front edge in a flat face at 41 degrees, which the disc
slot is sunk in, to a corner 32 mm back; the corner softens upwards and is gone by three quarters of the way. RIGHT and LEFT give
each panel's outer face in plan at a few heights; panel() is the curve between.

The black core between them is glossy in front and over its top, narrowest at its foot, with louvres in the gaps either side; its
back is ribbed. The DualSense's outline and controls were traced from two photographs from above, scaled by Sony's 160 mm; its
thickness is from one of its far edge.

Two textures: ps5_print.png (REGIONS) and ps5_parts.png (PARTS). A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024
HEIGHT, BACK_EDGE = 390.0, 259.0
THICK = 2.8                                     # the panels, and how round their corners are
ROUND = dict(front=6.5, back=7.0)

# ---- The panels, in plan ------------------------------------------------------------------------------------------------------
# By height: the front edge's outer and inner corner, where the drive's face turns (x, y) and how softly, and x at y 100, 180, 259.
RIGHT = [
    (0.0, 17.6, 14.8, 56.0, 31.5, 4.0, 49.8, 43.6, 38.0), (94.0, 20.9, 18.4, 56.4, 33.0, 7.0, 50.0, 41.8, 33.0),
    (134.0, 23.3, 20.8, 54.0, 30.5, 10.0, 48.4, 40.2, 30.5), (175.0, 26.1, 23.7, 48.8, 26.5, 13.0, 45.8, 38.2, 28.5),
    (216.0, 29.5, 27.0, 44.0, 21.5, 14.0, 43.6, 36.0, 26.4), (256.0, 33.2, 30.7, 41.6, 18.0, 12.0, 42.2, 34.6, 24.2),
    (320.0, 40.3, 37.7, 45.0, 20.0, 10.0, 42.8, 33.8, 20.6), (390.0, 48.7, 46.6, 49.4, 25.0, 12.0, 44.8, 33.6, 15.5)]
# By height: the front edge's outer and inner corner, and x at y 30, 60, 100, 180, 259, all to the left.
LEFT = [
    (0.0, 19.0, 14.5, 27.6, 33.8, 38.5, 44.2, 48.0), (80.0, 20.0, 17.2, 30.6, 37.2, 41.0, 42.8, 41.0),
    (195.0, 26.5, 24.0, 35.2, 39.5, 40.6, 38.2, 33.8), (257.0, 31.4, 28.8, 37.6, 40.5, 40.2, 35.6, 30.2),
    (325.0, 37.8, 35.0, 41.6, 42.5, 40.4, 33.6, 27.8), (390.0, 43.9, 41.0, 43.3, 41.5, 38.4, 31.0, 25.5)]
# The disc slot, a trough in the drive's face: z, its lips' x on the face, and the slit on its floor (x, y), left and right, the
# left bellied out in the middle.
SLOT = dict(z=(26.7, 150.3), lips=(27.6, 37.3), slope=(28.4, 8.6), slit=((30.6, 15.2), (34.6, 18.4)), belly=1.0, disc=32.4)


def smooth_table(points, x):
    """A curve through (x, value) points that never overshoots them (a monotone cubic)."""
    xs, vs = [p[0] for p in points], [p[1] for p in points]
    x = min(max(x, xs[0]), xs[-1])
    d = [(b - a) / (q - p) for p, q, a, b in zip(xs, xs[1:], vs, vs[1:])]
    m = [d[0]] + [0.0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]
    i = next(k for k in range(len(d)) if x <= xs[k + 1])
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * vs[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (3 * t ** 2 - 2 * t ** 3) * vs[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1])


def at_height(table, z):
    return [smooth_table([(row[0], row[k]) for row in table], z) for k in range(1, len(table[0]))]


def panel(way, z):
    """A panel's outer face at height z, from its front edge to its back one: a dense line of (x, y), x to its own side (way 1 the
    right, -1 the left), and where on the line the drive's corner begins, its middle and its end (none on the left)."""
    if way < 0:
        front, _, *rest = at_height(LEFT, z)
        table = list(zip((-0.8, 30.0, 60.0, 100.0, 180.0, BACK_EDGE), [front] + rest))
        return [(smooth_table(table, y), y) for y in [-0.8 + (BACK_EDGE + 0.8) * (k / 60) ** 1.35 for k in range(61)]], None
    front, _, kx, ky, soft, *rest = at_height(RIGHT, z)
    start, long = (front, -1.6), math.hypot(kx - front, ky + 1.6)
    soft = min(soft, long * 0.5)
    table = list(zip((ky, 100.0, 180.0, BACK_EDGE), [kx] + rest))
    a = tuple(p + (q - p) * (1 - soft / long) for p, q in zip(start, (kx, ky)))
    b = (smooth_table(table, ky + soft), ky + soft)
    turn = [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * k + t * t * q for p, k, q in zip(a, (kx, ky), b)) for t in [k / 6 for k in range(7)]]
    return [start] + turn + [(smooth_table(table, y), y) for y in [ky + soft + (BACK_EDGE - ky - soft) * k / 40 for k in range(1, 41)]], (long - soft, soft)


def inner_edge(way, z):
    return at_height(RIGHT if way > 0 else LEFT, z)[1]


def panel_x(way, y, z):
    """How far out a panel's outer face is, y back and z up."""
    line = panel(way, z)[0]
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        if y <= y1:
            return x0 + (x1 - x0) * max(0.0, (y - y0) / (y1 - y0))
    return line[-1][0]


# ---- The core -----------------------------------------------------------------------------------------------------------------
CORE = dict(front=4.6, back=249.0, foot=4.0, top=378.0, top_r=(50.0, 78.0), foot_r=12.0, back_r=22.0, deep=6.0)
GLOSS = [(4.0, 9.6), (30.0, 10.2), (90.0, 13.4), (150.0, 16.4), (180.0, 18.0), (225.0, 20.6), (270.0, 23.4), (330.0, 27.2), (378.0, 29.6)]    # its half width in front; top_r: how far back and down it curves over the top
OVER = ((-29.6, 29.6), (-22.0, 13.4))           # the glossy top's sides, in front and at the back
SPINE = ((-22.0, 13.4), (-43.0, 32.0))          # the back's sides, at the top and the foot
USB = dict(a=(183.4, 5.8, 14.2), c=(163.4, 3.5, 9.4))                    # height, width and length, standing
MARKS = dict(bolt=194.2, speed=152.6, eject=75.8, eject_bar=(61.4, 72.2), power_bar=(37.8, 52.5), power=32.9)
LIGHT = dict(low=196.0, width=0.9, line=0.05, side=0.36)     # the strips along the gloss's edges: from here up, over the top; where the glow's print
                                                # leaves the strip for the louvres, and those for the panel
RIBS = dict(pitch=8.3, low=108.0)               # the louvres beside the gloss, to where the gap is too narrow to see them
# The back, as seen from behind: x from the console's middle, z.
PORTS = dict(ac=(2.0, 25.5), hdmi=(2.8, 68.0), lan=(3.0, 106.0), usb=((3.0, 131.0), (3.0, 156.5)), lock=(-2.0, 345.0))

STAND = dict(at=(0.0, 132.0), profile=((74.5, -21.0), (77.2, -19.8), (78.0, -17.6), (76.8, -15.6), (70.4, -5.4), (66.4, -1.6), (60.0, -0.5), (0.0, -0.5)))
LOGO = dict(y=232.0, z=357.0, size=17.0)        # the PlayStation mark, cut through the left panel by its top back corner
SONY = dict(y=14.0, z=(338.0, 366.0))           # inside the right panel, by its top front corner

DISC = dict(diameter=120.0, hole=15.0, thickness=1.2, seat=92.0, out=170.0)

# ---- The DualSense, from above --------------------------------------------------------------------------------------------------
# x from its middle, y towards its far edge from the d-pad's middle, z from the top of its button discs. Half its rim, from the far
# edge round: (x, y, z, how wide its rounding is).
RIM = [(0.0, 24.0, -12.0, 8.0), (20.0, 23.7, -12.0, 8.0), (34.0, 23.0, -12.4, 7.0), (45.0, 23.0, -13.0, 7.0), (54.5, 21.2, -13.8, 7.0), (61.1, 16.5, -14.4, 7.0), (66.1, 8.5, -15.2, 8.0),
       (69.6, 0.4, -16.4, 9.0), (72.4, -7.6, -18.0, 10.0), (74.6, -15.6, -20.2, 11.5), (76.4, -23.6, -22.6, 13.0), (77.9, -31.6, -25.4, 14.5), (79.0, -40.5, -28.6, 16.0),
       (79.9, -51.0, -32.4, 17.0), (80.0, -60.0, -35.8, 17.0), (79.2, -69.0, -39.2, 16.0), (76.4, -77.6, -42.4, 14.0), (70.4, -83.6, -44.8, 12.0), (62.6, -86.8, -46.0, 10.5),
       (57.4, -86.0, -45.6, 9.5), (54.4, -81.6, -44.2, 9.0), (51.2, -75.0, -41.8, 9.0), (48.3, -67.4, -38.8, 9.0), (45.5, -59.6, -35.4, 9.0), (42.6, -52.4, -31.6, 8.5),
       (38.4, -47.2, -27.4, 8.0), (31.6, -44.8, -24.0, 7.0), (18.0, -44.7, -21.4, 6.5), (0.0, -44.9, -20.8, 6.5)]
MIDDLE = [(-45.0, -13.0), (-38.0, -8.0), (-30.0, -5.0), (-20.0, -3.0), (-8.0, -1.4), (5.0, -0.8), (15.0, -1.8), (24.0, -4.4)]
GRIP = [(-88.0, -36.0), (-78.0, -29.0), (-66.0, -21.4), (-52.0, -13.4), (-40.0, -7.4), (-30.0, -3.4), (-22.0, -1.0), (-14.0, 0.0), (12.0, 0.0), (24.0, -2.4)]
UNDER_MIDDLE = [(-45.0, -27.0), (-30.0, -30.5), (-8.0, -31.0), (24.0, -29.0)]
UNDER_GRIP = [(-88.0, -53.0), (-75.0, -57.0), (-60.0, -57.0), (-45.0, -53.0), (-25.0, -45.0), (-5.0, -37.0), (12.0, -31.5), (24.0, -28.5)]
PAD = dict(
    disc=49.1, button=11.5, button_r=5.3, button_up=1.7, press=1.2, key=dict(half=4.9, near=2.6, waist=7.6, far=12.7, up=1.5),
    stick=(25.0, -20.9), pod=((16.2, -9.5), (15.0, -4.6), (13.6, -1.0), (11.6, 0.9)), hole=11.0, cap=9.7, cap_z=8.0, tilt=11.0,
    ps=(0.0, -21.3), ps_size=9.6, pill=(36.9, 15.7), small=(3.5, 6.6), lean=9.0, mute=(0.0, -30.7), mute_size=(7.6, 2.0), mic=(0.0, -39.0),
    speaker=(-11.0, 3.1, 2.5, 0.72), touch=((31.4, 25.0), (26.4, -0.6), -5.8), touch_r=4.6, gap=1.5)
# Where the black middle meets the white sides, from the touchpad's foot down each grip.
SEAM = [(29.6, -2.6), (31.4, -7.4), (37.8, -16.5), (44.9, -28.8), (51.3, -44.5), (56.6, -62.0), (60.2, -76.0), (61.6, -90.0)]
PAD_LIES = dict(at=(126.5, 152.0), face=62.0, back=20.0, roll=0.0, lit=300.0)       # its middle; which way it faces, round from the front; how far it leans back; the height
                                                # whose light it has: nearer the lamps, it is as light as the panel's upper half
PAD_VIEW = (-82.0, 82.0, -90.0, 26.0)


def along(table, y):
    for (y0, z0), (y1, z1) in zip(table, table[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * max(0.0, (y - y0) / (y1 - y0))
    return table[-1][1]


def blend(middle, grip, x, y):
    t = min(1.0, max(0.0, (abs(x) - 29.0) / 9.0))
    t = t * t * (3 - 2 * t)
    return along(middle, y) * (1 - t) + along(grip, y) * t


def key_shape(grow=0.0):
    """One of the d-pad's keys, pointing at its middle: (out, across) points, grown on all sides."""
    K = PAD["key"]
    half, near, waist, far = K["half"] + grow, K["near"] - grow, K["waist"] - grow * 0.4, K["far"] + grow
    return [(near, -0.9), (waist, -half), (far - 1.4, -half), (far, -half + 1.4), (far, half - 1.4), (far - 1.4, half), (waist, half), (near, 0.9)]


def touch_rows(grow=0.0):
    """The touchpad's half width at a few places from its near edge to its far one, grown at its sides and its near edge:
    [(y, half width)]."""
    (x0, y0), (x1, y1), low = PAD["touch"]
    r = PAD["touch_r"]
    turn = [(low + r - r * math.sin(a) - grow * math.sin(a), x1 - r * 1.05 + r * math.cos(a) + grow * math.cos(a)) for a in [math.radians(v) for v in (90, 66, 42, 18)]]
    return turn + [(y1 + (y0 - y1) * t, x1 + (x0 - x1) * t + grow) for t in (0.04, 0.22, 0.45, 0.7, 1.0)]


# ---- The light in it ------------------------------------------------------------------------------------------------------------
# White plastic burns out under the launcher's lights, and then the panels' shape is lost: it is a light grey, shaded as iFixit's
# photograph from the front right measures (plastic()): the right panel's side the lightest, and lighter towards its top and its
# back; the drive's face a clear step darker; darkest just ahead of the corner between them, and in the hollow above the drive.
# The launcher draws no reflections, so the gloss's are in its printing.
YAW, PITCH = -37.0, 3.0                         # degrees: its right side to the viewer, its top tipped up
LAMPS = (((0.80, 0.60, 0.0), 0.72, 2.5), ((0.0, -1.0, 0.0), 0.70, 4.0), ((-0.95, -0.05, 0.30), 0.42, 1.5), ((0.0, 0.0, 1.0), 0.50, 1.0))
AMBIENT, LEVEL = 0.30, 1.06
FALL = (0.66, 370.0)                            # how much of the light is left at its foot; the height it is all there from


def plastic(n, z):
    """How much of its colour white plastic shows where it faces n, one of the card's own directions, at height z."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
    low, full = FALL
    t = min(1.0, max(0.0, z / full))
    return min(1.0, LEVEL * total * (low + (1.0 - low) * t * t * (3 - 2 * t)))


def fading(t):
    """How bright the strips are, from the top's curve (0) down to where they end (1)."""
    return max(0.0, 1.0 - max(0.0, t - 0.30) / 0.66) ** 1.3


def spreading(t):
    """How bright their glow is across a panel's inner face, from the core (0) out to its edge (1)."""
    return max(0.0, 1.0 - t) ** 1.7


# ---- The textures ---------------------------------------------------------------------------------------------------------------
BAND = (64.0, 380.0)                            # the gloss's front as printed: across, and up it from its foot
REGIONS = dict(band=(2, 2, 172, 1020), back=(178, 2, 232, 1020), louvre=(414, 2, 56, 1020), mark=(476, 2, 200, 200), sony=(476, 208, 200, 60),
               **{name: (476 + 70 * k, 460, 64, 256) for k, name in enumerate(("blue_low", "blue", "white_low", "white"))})
SWATCHES = {name: (640 + 40 * (k % 9), 300 + 40 * (k // 9)) for k, name in enumerate((
    "panel", "rim", "inside", "gloss", "gloss_top", "wall", "dark", "stand", "groove", "trough"))}
PARTS = dict(face=(2, 2, 1020, 722), disc=(2, 730, 288, 288), triangle=(296, 730, 100, 100), circle=(400, 730, 100, 100), cross=(504, 730, 100, 100), square=(608, 730, 100, 100))
PART_SWATCHES = {name: (312 + 40 * (k % 12), 860 + 40 * (k // 12)) for k, name in enumerate((
    "body", "black", "key", "cap", "cap_top", "dark", "shoulder", "unlit", "blue", "white", "metal", "bowl"))}
COLOURS = dict.fromkeys(("shell", "gloss", "matte", "pad", "shine", "disc"), "#FFFFFF")

FPS = 30
LENGTH = 270                                    # 9 s
