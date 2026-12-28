"""The Amstrad GX4000 card's measurements, shared by gx4000_print.py (which draws its printing) and gx4000.py (which builds it).

Amstrad's GX4000 (1990) and one of its two controllers. Millimetres: x from the console's middle, y back from its front face, z up from the table.
The cameras of five of Evan-Amos's photographs on Wikimedia Commons (from the front left, the front right and the back left, and straight from the
front and the back) were solved together with 80 points of the console, to half a pixel or so; the scale is the Video Games Museum's 250 mm of width,
and the depth and height then come out within 3 mm of the museum's too. The controller's shape is from three more, and its size (PAD_SIZE) from two photographs
of one on the table beside the console, solved from the console; the cartridge's from those and another with one in the slot.

The console: a shell arched from end to end (ARCH, the same from front to back), whose front edge swings out over the straight front face (FRONT) and
whose back edge overhangs the back face; two rails along it with round ends (RAIL), louvres down the left side of each, the front end of the right one
PAUSE, a half dome of its own; at each end a hollow with a round bar along the edge (HOLLOW, BAR); a deck round the slot a little higher than the rest
(DECK); four fine lines across everything (LINES); 17 slanting channels along the back (RIBS); a lens-shaped face front and back with the ports.

One texture (ATLAS square, REGIONS): the top from above, the front and back faces, the front's ports, the badge, PAUSE, the controller's face and its D-pad, the cartridge's
label, and swatches. A region is (x, y, width, height) in pixels, its VIEWS the millimetres it shows.
"""

import math
import os
import re

# ---- The console -----------------------------------------------------------------------------------------------------------------
HALF, BACK, SEAM = 125.0, 161.0, 15.2                       # half its width, the shell's back edge, where its two halves meet
CORNER = 4.0
ARCH = ((0.0, 38.8), (45.0, 38.7), (60.0, 38.0), (72.0, 36.8), (80.8, 35.5), (87.9, 34.1), (95.1, 32.3), (102.3, 30.2), (109.5, 27.6), (116.7, 24.0),
        (121.0, 20.4), (124.0, 16.8), (125.0, 15.2))        # the shell's height by the distance from the middle
LIP = ((0.0, 35.3), (45.0, 35.2), (60.0, 34.5), (80.8, 31.9), (95.1, 28.8), (102.3, 26.8), (109.5, 24.0), (116.7, 20.2), (121.5, 15.6), (125.0, 15.2))   # its edge's foot
FRONT = ((0.0, -26.0), (10.0, -25.8), (20.0, -25.0), (30.0, -23.3), (40.0, -20.7), (50.0, -17.6), (60.0, -14.2), (70.0, -10.8), (80.0, -7.5), (90.0, -4.8),
         (100.0, -2.9), (110.0, -1.5), (118.0, -0.6), (125.0, 0.0))             # its front edge
BELLY = ((0.0, 1.3), (80.0, 1.3), (88.0, 1.7), (95.0, 2.6), (102.0, 3.6), (109.5, 5.2), (115.0, 6.8), (120.0, 9.0), (123.0, 11.2), (125.0, 13.4))     # the underside
FACE = 157.2                                                # the back face, inside the shell's edge
FEET = dict(x=71.0, y=(25.0, 131.0), r=5.2)

RAIL = dict(x=65.0, half=20.0, rise=7.0, y=(34.0, 125.0))   # each rail's middle, half its width, its height over the arch, and its ends' centres
LINES = (37.9, 69.6, 101.7, 120.0)                          # the lines across it all, front to back
KINK = ((92.0, 0.0), (97.4, 5.6))                           # the last two turn back before the hollows, the first forwards
VENTS = dict(left=(-17.5, 0.7), right=(-15.5, 3.0), wide=3.6, y=(45.0, 53.9, 62.4, 77.7, 86.4, 95.2, 107.5, 116.4), deep=2.2)     # along x from the rail's middle
FLAT = dict(z=42.2, y=(37.9, 69.6))                         # the right rail's top is cut level round the switch
SWITCH = dict(x=(59.5, 70.5), y=(40.0, 67.0), deep=3.0, ridge=(66.2, 70.2), top=44.2, travel=-5.8)
PAUSE = dict(y=34.0, r=21.0, gap=0.45, bars=(-1.7, 2.1), size=(1.8, 6.0), at=-8.4)
LED = dict(x=(-64.0, -58.4), y=(36.7, 38.8), sign=(-61.2, 31.6))
DECK = dict(rise=1.4, y=(38.0, 39.5, 68.2, 69.7), fade=(37.0, 45.0))            # the higher part between the rails
SLOT = dict(x=33.4, y=(46.4, 59.9), notch=(30.6, 61.1), split=54.2, deep=1.3, shaft=26.0)
HOLLOW = dict(y=(31.6, 125.6), line=((97.4, 31.6), (100.0, 30.7), (102.6, 29.2), (105.0, 26.9), (107.0, 24.0), (108.6, 20.6)))   # its side by the rails: x, z
BAR = dict(x=116.5, z=15.8, r=8.4)
RIBS = dict(count=17, first=-66.6, pitch=7.97, wide=4.1, y=(147.8, 161.4), slant=5.7)
BADGE = dict(x=(-15.8, 15.8), y=(-1.1, 15.0))

# The front's ports, left to right: the stereo jack, joystick 1, the analogue joystick, joystick 2 and the light gun; x and z of their middles, sizes.
JACK = dict(x=-78.8, z=13.9, r=3.2)
STICKS = dict(x=(-43.2, 43.4), z=15.7, size=(20.2, 10.6))
ANALOGUE = dict(x=0.0, z=15.8, size=(30.0, 12.4))
GUN = dict(x=(70.2, 84.2), z=(9.9, 22.3))
# The back's, left to right as it's looked at: the two power sockets (5 V and 11 V), the monitor's, SCART, the channel switch and the aerial's: x and z.
DC = dict(x=((84.2, 94.0), (64.3, 74.1)), z=(9.6, 21.8))
DIN = dict(x=43.0, z=20.0, r=8.8)
SCART = dict(x=(-25.2, 22.8), z=(12.3, 29.4))
CHANNEL = dict(x=(-47.8, -39.9), z=(10.3, 15.3))
AERIAL = dict(x=-88.6, z=18.9, r=4.3)

# The cartridge: width, thickness, height; its label's width and foot; how far it stands out of the deck.
CART = dict(size=(66.0, 12.8, 70.0), label=(46.0, 32.0), out=44.0, y=53.2)

# ---- The controller, in its own frame: x across from its middle, y away from the player, z up ------------------------------------
PAD_SIZE = 0.97                                             # these are for a badge 21 mm wide; beside the console it comes out this much of that
PAD = dict(half=(64.0, 28.5), r=(18.0, 5.0), top=16.0)      # its front corners' radius and its back ones'
PAD_LOWER = ((1.2, 0.0), (0.0, 1.2), (0.0, 6.6), (0.8, 7.8), (2.3, 8.2))        # each half's sides: in from the edge, height
PAD_UPPER = ((2.3, 8.9), (2.2, 13.4), (3.1, 15.3), (5.2, 16.0))
HOOD = dict(foot=((26.0, 26.4), (-25.6, 26.4), (-25.6, 7.4), (0.2, 0.8), (26.0, 7.4)), rows=((0.0, 15.4), (0.9, 19.2), (1.7, 20.7), (3.0, 21.4)),
            rim=((27.9, 23.2), (27.9, 5.6), (0.2, -1.4), (-27.4, 5.6), (-27.4, 23.2)))
DPAD = dict(at=(-39.7, -4.2), ring=14.2, dish=13.4, r=12.5, arm=3.75, top=1.4)
BUTTONS = dict(at=((23.2, -11.2), (40.1, -11.2)), ring=6.9, r=5.9, top=3.0)
PAD_BADGE = dict(x=(-10.4, 10.6), y=(-16.8, -7.0))
DIGITS = -20.3
PAD_CORD = (-1.0, 28.0, 8.2)

# ---- The card ----------------------------------------------------------------------------------------------------------------------
YAW, PITCH = -12.0, 42.0                                   # its turn (its right end to the viewer) and tip
PAD_AT, PAD_TURN = (52.0, -102.0), 4.0                      # the controller's middle as the card shows it, x and y after YAW, and its turn there
CABLE = ((-58.0, -62.0, 4.0), (-55.0, -82.0, 2.4), (-38.0, -92.0, 2.4), (-20.0, -78.0, 2.4), (-2.0, -57.0, 2.4), (24.0, -43.0, 2.6), (41.0, -40.0, 4.4))
CABLE_R = 2.3


def between(points, t):
    """A smooth line through (t, value) points, at t, that never overshoots them (Fritsch and Carlson's)."""
    slopes = [(q[1] - p[1]) / (q[0] - p[0]) for p, q in zip(points, points[1:])]
    bends = [slopes[0]] + [0.0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(slopes, slopes[1:])] + [slopes[-1]]
    t = min(max(t, points[0][0]), points[-1][0])
    k = next(i for i, q in enumerate(points[1:]) if t <= q[0])
    (a, one), (b, two), wide = points[k], points[k + 1], points[k + 1][0] - points[k][0]
    u = (t - a) / wide
    return ((1 + 2 * u) * (1 - u) ** 2 * one + u * (1 - u) ** 2 * wide * bends[k] + u * u * (3 - 2 * u) * two + u * u * (u - 1) * wide * bends[k + 1])


def arch(x):
    return between(ARCH, abs(x))


def deck(x, y):
    """The shell's height, the higher part round the slot included."""
    y0, y1, y2, y3 = DECK["y"]
    a, b = DECK["fade"]
    lift = min(1.0, max(0.0, (y - y0) / (y1 - y0))) * min(1.0, max(0.0, (y3 - y) / (y3 - y2))) * min(1.0, max(0.0, (b - abs(x)) / (b - a)))
    return arch(x) + DECK["rise"] * lift


def rail(x, y, half=RAIL["half"], lift=0.0):
    """A rail's height: an arc of a circle over the arch, its ends round."""
    y0, y1 = RAIL["y"]
    d = min(1.0, math.hypot(abs(x) - RAIL["x"], y - min(max(y, y0), y1)) / half) * RAIL["half"]
    r = (RAIL["half"] ** 2 + RAIL["rise"] ** 2) / (2 * RAIL["rise"])
    return arch(x) + math.sqrt(r * r - d * d) - (r - RAIL["rise"]) + lift


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def outlines(name):
    """A word's outlines from gx4000_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gx4000_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [loop for loop in loops if len(loop) > 2]


# The light baked into the plastic: ambient, then lamps (towards it, power, sharpness), from the photographs' own shade.
AMBIENT = 0.34
LAMPS = (((0.0, 0.0, 1.0), 0.18, 1.0), ((-0.25, -0.75, 0.61), 0.20, 1.6), ((-0.8, -0.2, 0.5), 0.07, 1.0), ((0.0, -1.0, 0.0), 0.30, 8.0),
         ((0.0, 0.9, 0.44), 0.14, 1.0))                     # the last for its back, when it's turned round


def lit(n):
    """How much of its colour plastic shows where it faces n, one of the set's own directions."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
    return min(1.0, total)


def cast(n, dark=False):
    """The tint that takes the launcher's lights' own colour back out: blue from above, violet from the left, cream from the right, and warm from below
    on what's dark and faces forwards."""
    ahead, left, right = max(0.0, -n[1]), max(0.0, -n[0]), max(0.0, n[0])
    if dark:
        return 1.0 - 0.36 * ahead, 1.0 - 0.06 * ahead, 1.0
    return (1.0 - 0.025 * ahead - 0.20 * ahead ** 8 - 0.06 * left - 0.08 * right, 1.0 - 0.05 * right, 1.0 - 0.05 * ahead - 0.11 * max(0.0, n[2]) - 0.16 * left)


COLOURS = dict(case="#E6E6E2", vent="#C9CAC6", seam="#A9AAA6", pause="#BEC0BC", flap="#D3D4D0", dark="#1C1D1E", glass="#3A3C3C", pink="#CF1F5E", plate="#A81548", red="#C41C50",
               pad="#E0E1DA", pad_face="#DADBD4", pad_seam="#C2C3BC", dpad="#C3C6BD", dish="#B6B9B0", cord="#D9D9D3", cart="#DEDED8", metal="#A8A79E")
INKS = dict(grey="#A9B3B8", stripe="#C32A62", white="#F4F4F6", print="#3E4040", orange="#EC4A1E")

ATLAS = 2048
MARGIN = 10                                                 # the pixels each region's edges are carried out round it
VIEWS = dict(top=(-130.0, 130.0, -28.0, 163.0), front=(-125.0, 125.0, 0.0, 36.0), ports=(-125.0, 125.0, 8.0, 24.0), back=(-125.0, 125.0, 0.0, 36.0), badge=(0.0, 31.6, 0.0, 16.1), pad=(-60.0, 60.0, -24.6, 24.6),
             dpad=(-12.6, 12.6, -12.6, 12.6), cart=(-23.0, 23.0, 0.0, 49.0), pause=(-21.0, 21.0, -21.0, 0.0))       # each region's millimetres: x0, x1, y0, y1
REGIONS = dict(top=(12, 12, 1690, 1242), front=(12, 1278, 1500, 72), ports=(12, 1372, 1500, 128), back=(12, 1518, 1000, 144), badge=(1036, 1518, 632, 322), pad=(12, 1686, 840, 344), dpad=(880, 1868, 168, 168),
               cart=(1726, 12, 308, 328), pause=(1726, 560, 294, 147))
SWATCHES = {name: (1744 + 44 * (k % 7), 380 + 44 * (k // 7)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
