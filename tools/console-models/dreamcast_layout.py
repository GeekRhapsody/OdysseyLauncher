"""The Dreamcast card's measurements, shared by dreamcast_print.py (which draws its printing) and dreamcast.py (which
builds it). Plain Python: Blender's Python imports it too.

The Sega Dreamcast (1998), the European one (its swirl blue), 190 mm wide, 196 deep and 76 high, its controller (147
wide, 152 long) in front of it with a VMU in its slot, a GD-ROM with a made-up game, Odyssey, going under its lid.
Millimetres: x from its middle (left to right), y back from its front, z up from the table.

Measured from the Science Museum Group's photographs of a European one (object 2024-692: from straight above, from in
front, open, and with its controller) and Evan-Amos's on Wikimedia Commons. The plan is read off the one from above; the
heights come from solving the cameras of two others from the plan's points (within about 1 mm), so CENTRE and EDGE, the
top's height along the console's middle and its sides, are the real curves: 59 at the front's corners, 67 at the front's
middle, 76 at the back.

The console: the top is one curved surface (top_z), the lid part of it: the round lid and the wedge behind it, between
the two grooves to the back corners, are one piece, hinged at the back (LID). The lid's middle and the wedge are nearly
flat; round them the lid slopes down to its rim, the two meeting at a crease that dies away inwards (CREASE). At its
front the grey lens (LENS) and, on the body, the clear tip that points at the front (TIP), which the power light
lights. POWER and OPEN lie level in dishes cut into the slope (BUTTONS, DISH), five studs stand each side (STUDS). The
front bows out (front_y); the ports' grey panel stands on it with its four dished ports (PANEL, PORTS). The body's lower
edge, under the seam (SEAM), stands on its narrower foot (FOOT); the modem's block is at the back of the right side
(MODEM), the vents in front of it (VENTS).

The controller (PAD): a disc 112 mm across with two wings that run down into the grips; its frame's origin is the disc's
middle, y away from the player.

Two textures: `print` (REGIONS: the console from above, its front, the well under the lid, swatches) and `media`
(MEDIA: the controller from above, the VMU's screens, the GD-ROM's label). A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH = 190.0, 195.8
BOW = 4.0                         # how far the front's middle stands in front of its corners
CORNER = 5.5                      # the plan's corners' radius
ROUND = 3.0                       # the top edge's rounding, and how far the sides lean in up to it
LEAN = 0.6
SEAM = 29.5                       # the seam between the upper and the lower shell
LOWER = 20.0                      # the lower shell's bottom
FOOT = dict(top=(86.0, 7.0, 190.0), bottom=(78.0, 23.0, 186.0))     # half its width, its front and its back, at each
MODEM = dict(y=(86.0, 193.0), z=(LOWER, 46.0), under=10.0)  # its lower half slopes in under the side

# The top's height along the middle (x = 0) and along the sides (x = 95), by y.
CENTRE = [(0.0, 66.8), (4.0, 67.9), (17.0, 70.9), (37.0, 74.4), (62.0, 75.8), (100.0, 76.2), (196.0, 76.0)]
EDGE = [(0.0, 58.4), (10.0, 59.4), (20.0, 60.9), (30.0, 62.3), (42.0, 64.0), (55.0, 65.6), (66.0, 66.8), (80.0, 67.8),
        (95.0, 68.4), (110.0, 68.8), (130.0, 69.3), (145.0, 70.1), (158.0, 71.5), (170.0, 73.0), (181.0, 74.6),
        (196.0, 76.0)]

LID = dict(at=(0.0, 97.4), r=80.0, inner=61.5, gap=1.5, skirt=6.0, hinge=(190.0, 70.0), open=-62.0)
WEDGE = [(87.6, DEPTH), (65.3, 144.8)]                       # the wedge's right edge: at the back, and at the lid's rim
CREASE = (54.3, 122.7)                                       # where the crease has died away
LENS = dict(top=(15.4, 37.4), bottom=(8.2, 19.6), sag=2.2)   # its corners, right; its top edge's sag
TIP = dict(half=6.4, point=4.1)
BADGE = dict(at=(0.0, 124.7), size=(33.4, 23.4))
BUTTONS = dict(power=(-71.4, 21.4), open=(71.4, 21.4), r=9.9, top=66.4)
DISH = dict(out=3.2, back=3.3, r=14.0)                       # its middle from its button's
STUDS = [(80.5, 133.0), (86.2, 115.5), (88.3, 97.2), (86.2, 78.9), (80.7, 61.6)]
WELL = dict(floor=50.0, deck=62.0, deck_y=150.0)

PANEL = dict(half=63.0, z=(15.5, 48.4), proud=1.0)
PORTS = dict(x=[-45.6, -15.2, 15.2, 45.6], z=(27.4, 38.9), half=7.2, dish=(19.6, 40.2), dish_half=9.3, dish_depth=3.0,
             depth=8.0)
VENTS = dict(y=[28.6 + 5.4 * k for k in range(6)], z=(31.6, 53.4), half=1.6)

# The back, under the wedge: its top, and what is in it, each (middle x, middle z, width, height): the mains inlet, A/V
# out, the serial port and the modem's socket; and its vents (first and last x, z, how many).
BACK = dict(top=65.0, ports=[(-63.0, 39.0, 17.0, 8.0), (-27.0, 24.5, 19.0, 7.0), (-56.0, 24.5, 15.0, 7.0),
                             (81.0, 36.0, 10.0, 10.0)], vents=(-2.0, 48.0, 24.5, 15))

DISC = dict(r=60.0, hole=7.5, thickness=1.6, above=60.0)

# The controller: its outline's right half from the top's middle round to the crotch's, but for the head's arc (the
# disc's own); its disc, its height at the disc's middle and how far its face tips towards the player; the grey plate
# holding the VMU (half its width, its bottom), its window (left, right, bottom, top) and the VMU's screen in it; the
# stick (middle, crater's and cap's radii), the D-pad (middle, reach, arm's width), A B X Y, START (its top, half its
# base, its bottom); where it lies and its turn, and where its cable goes on the way to port A.
PAD = dict(r=55.6, wing=[(48.0, 31.0), (58.0, 29.2), (65.5, 26.6), (69.0, 19.0), (72.0, 9.0), (73.6, -4.0),
                         (73.2, -24.0), (70.5, -46.0), (66.0, -66.0), (60.5, -84.0), (55.8, -94.6), (52.0, -97.4),
                         (48.4, -94.0), (45.2, -86.0), (42.2, -77.0), (38.0, -73.4), (28.0, -71.4), (14.0, -70.3)],
           crotch=(0.0, -70.0), height=33.0, tip=5.0,
           plate=(25.0, -21.0), window=(-17.6, 17.6, -4.4, 32.0), screen=(-15.6, 15.6, -2.2, 26.0),
           stick=((-56.5, 9.6), 16.2, 10.2), dpad=((-49.0, -24.4), 12.9, 9.6),
           buttons=dict(y=(51.0, 8.2), x=(37.4, -4.2), b=(63.2, -5.0), a=(51.4, -17.5)), button_r=6.0,
           start=(-46.6, 8.0, -60.6), badge=((0.0, 44.4), (24.0, 16.8)), at=(24.0, -74.0, 16.0),
           lead=[(10.0, -170.0, 3.0), (-28.0, -160.0, 3.0), (-62.0, -124.0, 3.0), (-62.0, -82.0, 8.0)])

COLOURS = dict(case="#CACAC7", print="#FFFFFF")

REGIONS = dict(top=(0, 0, 720, 742), front=(0, 750, 720, 226), well=(728, 0, 288, 288))
SWATCHES = {name: (744 + 32 * (k % 8), 320 + 32 * (k // 8)) for k, name in enumerate((
    "case", "lower", "gap", "wall", "skirt", "inside", "black", "rubber", "gold", "button", "lit", "cable", "vent", "line"))}
MEDIA = dict(pad=(0, 0, 640, 660), vmu_off=(648, 0, 320, 280), vmu_on=(648, 288, 320, 280), disc=(648, 576, 370, 370))
PAD_VIEW = (-80.0, 80.0, -102.0, 63.0)                       # what `pad` shows: left, right, bottom, top

FPS = 30
LENGTH = 240                 # 8 s


def curve_at(points, t):
    """A smooth curve through (t, value) points (cubic Hermite, its slopes from its neighbours')."""
    t = min(max(t, points[0][0]), points[-1][0])
    i = next((k for k in range(1, len(points) - 1) if t <= points[k][0]), len(points) - 1)

    def slope(k):
        a, b = points[max(k - 1, 0)], points[min(k + 1, len(points) - 1)]
        return (b[1] - a[1]) / (b[0] - a[0])
    (t0, v0), (t1, v1) = points[i - 1], points[i]
    h = t1 - t0
    s = (t - t0) / h
    return ((2 * s ** 3 - 3 * s ** 2 + 1) * v0 + (s ** 3 - 2 * s ** 2 + s) * h * slope(i - 1)
            + (3 * s ** 2 - 2 * s ** 3) * v1 + (s ** 3 - s ** 2) * h * slope(i))


def top_z(x, y):
    """The top's height at a point of the plan, the lid's rim included."""
    centre = curve_at(CENTRE, y)
    return centre - (centre - curve_at(EDGE, y)) * min(1.0, abs(x) / 95.0) ** 2.2


def flat_z(x, y):
    """The height of the lid's nearly flat middle and the wedge."""
    centre = curve_at(CENTRE, y)
    return centre - 0.55 * (centre - top_z(x, y))


def front_y(x):
    """The front's plan: bowed, its middle at y = 0."""
    return BOW * (x / 95.0) ** 2


def wedge_x(y):
    """The wedge's right edge at y (its line carried on inwards)."""
    (x0, y0), (x1, y1) = WEDGE
    return x1 + (x0 - x1) * (y - y1) / (y0 - y1)


def in_wedge(x, y):
    """Whether a point of the lid is behind the creases: on the flat of the wedge, not the slope to the rim."""
    (x1, y1), (x2, y2) = WEDGE[1], CREASE
    return y > y2 and abs(x) < (wedge_x(y) if y > y1 else x2 + (x1 - x2) * (y - y2) / (y1 - y2))


def lid_z(x, y, flat=None):
    """The lid's height at a point: its flat middle and wedge, or (flat False) its slope to the rim."""
    if flat is None:
        flat = in_wedge(x, y)
    if flat:
        return flat_z(x, y)
    (cx, cy), r0, r1 = LID["at"], LID["inner"], LID["r"]
    t = min(1.0, max(0.0, (math.hypot(x - cx, y - cy) - r0) / (r1 - r0)))
    t = t * t * (1.6 - 0.6 * t)
    return flat_z(x, y) * (1 - t) + (top_z(x, y) + 0.3) * t
