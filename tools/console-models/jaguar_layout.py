"""The Atari Jaguar cards' measurements, shared by jaguar_print.py (which draws their printing) and jaguar.py, jaguar_pad.py and
jaguar_cd.py (which build them). Plain Python: Blender's Python imports it too.

Two cards, one per system: `atarijaguar` (the Jaguar, 1993, and its controller) and `atarijaguarcd` (the same with the Jaguar CD
on it, 1995). The Jaguar's frame, millimetres: x from its middle (left to right), y back from near its nose, z up from its base's
underside.

One adjustment solved the cameras of six of Evan-Amos's photographs on Wikimedia Commons together (three from its front corners,
two from its back ones, one of its back) with 33 points, each mirrored in the other half, to a median of 1.0 to 1.4 pixels of 1920 (a
fifth of a millimetre). Scaled by the Computer History Museum's 9 1/2 inches (241 mm) across, it comes out 250 mm deep and 60
high over its base; the museum's 10 inches and an Atari FAQ's 2 1/2 agree. The edges were then read off in millimetres where two
photographs meet, and SHELL and NOSE are smooth surfaces through those points.

The Jaguar: one swept shell (OUTLINE, SHELL), round at its front and falling to its sides; the panel let into its nose (ARC, NOSE)
over the two ports; the channel (RIM), a U through the shell with the dish and the cartridge slot in its floor; at the back of each
side twelve slats (SLATS) where the shell stops (CUT), the outer two running on down the sides; and the deck behind (REAR), sloping
to the back and both ways.

The Jaguar CD's three photographs were solved against the Jaguar under it: a round body on a drum that stands in the channel, its
lid domed across, and a box behind with its own slot, standing out over the Jaguar's back. The controller is off a square-on
photograph and two others, solved the same way; its size is by the one where it lies beside the Jaguar.

The textures are ATLAS square: `print` (REGIONS: the shell from above, the script and the nose larger, the back), `media` (MEDIA:
the controller's face) and, on the Jaguar CD's card, `cd` (CD_REGIONS). A region is (x, y, width, height) in pixels.
"""

import bisect
import math

import mega_drive_layout as light
from xbox_layout import linear, srgb

ATLAS = 1024


def through(xs, values, x):
    """A smooth curve through (xs, values) at x, straight on past its ends."""
    k = min(max(bisect.bisect_right(xs, x) - 1, 0), len(xs) - 2)
    slope = [(b - a) / (q - p) for p, q, a, b in zip(xs, xs[1:], values, values[1:])]
    way = [slope[0]] + [(a + b) / 2 for a, b in zip(slope, slope[1:])] + [slope[-1]]
    if x <= xs[0]:
        return values[0] + way[0] * (x - xs[0])
    if x >= xs[-1]:
        return values[-1] + way[-1] * (x - xs[-1])
    h = xs[k + 1] - xs[k]
    t = (x - xs[k]) / h
    return ((1 + 2 * t) * values[k] + t * h * way[k]) * (1 - t) ** 2 + ((3 - 2 * t) * values[k + 1] + (t - 1) * h * way[k + 1]) * t * t


class Surface:
    """Heights over a grid, mirrored about x = 0, smooth between its points."""

    def __init__(self, xs, rows):
        self.xs, self.ys, self.rows = [-xs[1]] + list(xs), [y for y, _ in rows], [[row[1]] + list(row) for _, row in rows]

    def __call__(self, x, y):
        return through(self.ys, [through(self.xs, row, abs(x)) for row in self.rows], y)

    def normal(self, x, y):
        a, b = (self(x + 0.5, y) - self(x - 0.5, y)), (self(x, y + 0.5) - self(x, y - 0.5))
        size = math.sqrt(a * a + b * b + 1)
        return -a / size, -b / size, 1 / size


def mirrored(points):
    """Points down the right side and their mirror image, from the last on the left to the last on the right."""
    return [(-x, y) for x, y in reversed(points) if x > 0] + list(points)


# ---- The shell -------------------------------------------------------------------------------------------------------------
BACK = 243.8
SHELL = Surface((0, 15, 30, 45, 56, 66, 76, 86, 96, 106, 113), (
    (4, (32.9, 32.4, 31.0, 29.3, 28.2, 27.4, 26.9, 25.7, 24.0, 22.2, 20.8)), (14, (37.1, 36.4, 34.8, 32.9, 31.8, 31.1, 30.5, 29.2, 27.2, 25.2, 23.7)),
    (24, (41.3, 40.6, 38.7, 36.8, 36.0, 35.6, 34.8, 33.2, 31.0, 28.6, 26.8)), (36, (45.9, 45.3, 43.3, 41.7, 41.4, 41.1, 39.9, 37.8, 35.2, 32.3, 29.8)),
    (50, (50.1, 49.8, 48.2, 46.4, 46.1, 45.6, 44.0, 41.4, 37.8, 33.6, 30.4)), (66, (54.1, 53.7, 52.2, 49.9, 48.4, 47.4, 45.7, 43.1, 39.4, 34.7, 31.4)),
    (85, (57.4, 56.9, 55.5, 53.2, 51.3, 49.4, 47.1, 44.3, 40.8, 36.3, 33.2)), (110, (60.3, 59.9, 58.5, 56.3, 54.1, 51.7, 48.9, 45.6, 41.9, 37.6, 34.6)),
    (140, (62.2, 61.8, 60.5, 58.4, 56.2, 53.6, 50.5, 46.9, 43.0, 38.8, 35.8)), (170, (62.7, 62.3, 61.2, 59.3, 57.5, 55.4, 52.7, 49.0, 44.5, 39.5, 36.5)),
    (195, (62.3, 62.0, 60.9, 59.2, 57.5, 55.9, 53.9, 50.9, 47.0, 42.9, 40.1))))
OUTLINE = [(69.5, 4.0), (75.0, 5.7), (80.5, 7.9), (86.0, 10.6), (91.5, 13.6), (97.0, 16.8), (101.6, 19.9), (105.4, 23.1), (108.4, 26.6), (110.5, 30.4),
           (111.8, 35.0), (112.3, 40.0), (112.4, 48.0), (112.4, 78.0), (112.4, 108.0), (112.4, 138.0), (112.4, 168.0)]     # its right side, from the nose
SEAM, BAND = (20.6, 19.8), 13.3                                  # the joint between its two halves; its lower half's foot
FOOT = [(69.5, 25.6), (74.0, 27.9), (78.6, 30.3), (83.0, 32.8), (87.0, 35.2), (90.6, 37.5), (93.6, 39.4), (95.8, 40.8), (97.0, 41.6), (97.0, 43.0),
        (97.0, 45.0), (97.0, 48.0), (97.0, 54.0), (97.0, 80.0), (97.0, 110.0), (97.0, 140.0), (97.0, 168.0)]              # under each of OUTLINE's points
CUT = [(112.4, 168.0), (106.0, 172.4), (96.0, 177.6), (86.0, 182.2), (74.2, 187.2), (64.2, 190.8)]                         # where it stops for the slats
FEET = dict(at=(78.6, 58.0, 235.0), r=5.4, under=2.6)

# ---- The nose ----------------------------------------------------------------------------------------------------------------
NOSE = Surface((0, 14, 28, 42, 56, 68), ((-6, (31.4, 31.4, 30.9, 30.0, 28.6, 27.1)), (2, (34.8, 34.8, 34.0, 33.0, 31.7, 30.0)), (10, (38.4, 38.0, 36.8, 35.7, 34.7, 33.6)),
                                         (18, (41.6, 40.8, 39.3, 38.0, 37.4, 37.2)), (26, (43.9, 43.0, 41.5, 40.1, 39.6, 39.8)), (35, (45.9, 45.1, 43.8, 42.6, 42.2, 42.4))))
ARC = [(0.0, 34.4), (12.4, 34.1), (21.0, 33.7), (28.5, 32.9), (35.5, 31.8), (41.6, 30.4), (47.5, 28.6), (52.8, 26.2), (57.5, 23.4), (61.3, 20.2), (64.3, 16.6), (66.2, 12.8),
       (66.9, 9.6), (66.0, 7.2)]                                 # the panel's back edge, to its tip
GROOVE = [(0.0, 35.7), (12.6, 35.4), (21.4, 35.0), (29.1, 34.2), (36.3, 33.1), (42.6, 31.7), (48.8, 29.8), (54.4, 27.3), (59.5, 24.2), (63.8, 20.6), (67.4, 16.4), (69.7, 11.8),
          (70.4, 7.6), (69.5, 4.0)]                              # the shell's edge round it
FRONT = [(0.0, -5.8), (11.0, -5.5), (22.0, -4.6), (33.0, -2.9), (43.0, -0.8), (52.0, 1.8), (59.5, 4.6), (66.0, 7.2)]        # its front, to its tip
LIP = 23.2                                                       # its front's lower edge
PORTS = dict(x=21.0, half=10.3, z=(8.4, 17.8), wall=(6.2, 0.0024), block=((51.4, 2.4), (57.0, 2.9), (63.0, 3.4), (69.6, 4.2)), top=21.4)      # the wall they are in: y at the middle, how it bows
BUTTON = dict(at=(0.0, 34.9), size=(24.8, 11.4), low=43.0, high=47.2)
LED = dict(at=(0.0, 20.5), r=2.3)

# ---- The channel ---------------------------------------------------------------------------------------------------------------
RIM = dict(r=64.2, at=113.0, foot=61.2)                          # half its width at the top, its round end's middle, half at its floor
DISH = dict(at=112.5, r=53.5, deep=4.6)
SLOT = dict(half=54.4, lip=172.0, front=184.5, back=((0.0, 217.0), (18.0, 216.0), (32.0, 214.6), (44.0, 212.8), (54.4, 210.6)), floor=13.0)
CREASE = [(0.0, 238.0), (14.0, 237.4), (28.0, 235.8), (41.0, 233.2), (52.0, 230.0), (63.8, 226.0)]                          # the floor's back edge

# ---- The slats and the deck behind -----------------------------------------------------------------------------------------------
SLATS = dict(first=(63.8, 66.6), pitch=4.88, count=12, wide=2.9, deep=7.0)
SLAT_X = (65.0, 70.0, 75.0, 80.0, 85.0, 90.0, 95.0, 100.0, 105.0, 110.0, 114.0)
SLAT_TOP, SLAT_END = (57.6, 56.6, 55.0, 53.0, 51.0, 48.9, 46.6, 43.9, 41.3, 38.5, 36.4), (231.6, 231.0, 229.8, 228.2, 226.3, 224.2, 221.8, 219.2, 216.6, 213.9, 211.6)
RUNNER = dict(x=(112.9, 115.6), y=(75.0, 211.6), low=8.0, top=(27.4, 36.2))                      # the last slat but one, down the side
SKIRT = dict(x=(117.3, 120.6), y=(76.4, 207.4), low=(6.5, 7.4), outer=(24.6, 31.2), inner=(28.0, 33.6))          # and the last
REAR = dict(half=105.6, xs=(0, 45, 62, 76, 91, 106), edge=(43.7, 43.7, 43.5, 39.2, 33.2, 26.4), rise=((0, 28, 45, 60, 70, 106), (0.31, 0.24, 0.20, 0.09, 0.0, 0.0)),
            band=((0, 62, 84, 106), (35.4, 35.2, 28.8, 22.4)), out=(3.2, 9.0), front=211.0, corner=(7.3, 97.2, 242.4), lip=(38.3, 206.0, 3.1))

# ---- The script and the lettering --------------------------------------------------------------------------------------------------
# From a point of the logo's drawing, 900 wide, to the plan: x = a u + b v + c, y = d u + e v + f.
SCRIPT = (0.0672, 0.0348, -109.6, 0.0343, -0.0719, 44.15)
CD_SCRIPT = (0.0555, 0.0007, -5.0, 0.0038, -0.0647, 113.9)
INK, RED = (224, 226, 230), (214, 42, 22)


def floor(x, y):
    """The channel's floor, the dish in it."""
    level = 46.9 + 1.4 * min(1.0, max(0.0, (y - 112.0) / 52.0))
    away = math.hypot(x, y - DISH["at"]) / DISH["r"]
    return level - (DISH["deep"] * (1 - away * away) if away < 1 else 0.0)


def rim(r, back, steps=28):
    """The channel's U, r from its middle, from its left end round its front to its right end, both at y = back."""
    y = RIM["at"]
    side = [(r, y + (back - y) * k / 4) for k in range(1, 5)]
    turn = [(r * math.cos(a), y + r * math.sin(a)) for a in (math.pi + math.pi * k / steps for k in range(steps + 1))]
    return [(-a, b) for a, b in reversed(side)] + turn + side


def slat(k):
    """A slat: its two sides, its back end, its top there."""
    a, b = SLATS["first"]
    a, b = (a, b) if k == 0 else (b + SLATS["pitch"] * k - SLATS["wide"], b + SLATS["pitch"] * k)
    middle = (a + b) / 2
    return a, b, through(SLAT_X, SLAT_END, middle), through(SLAT_X, SLAT_TOP, middle)


def cut_at(x):
    """Where the shell stops, along y."""
    line = sorted(CUT)
    return through([p[0] for p in line], [p[1] for p in line], abs(x))


def deck(x, y):
    """The deck behind the slats and the channel."""
    return through(REAR["xs"], REAR["edge"], abs(x)) + max(0.0, back_at(x) - 0.8 - y) * max(0.0, through(*REAR["rise"], abs(x)))


def back_at(x):
    """How far back its edge is: it stands out over the back, but for its corners."""
    out, over = REAR["out"]
    return BACK + out * min(1.0, max(0.0, REAR["half"] - abs(x)) / over)


def band(x):
    """The lower edge of its back."""
    xs, zs = REAR["band"]
    k = min(bisect.bisect_right(xs, abs(x)), len(xs) - 1)
    return zs[k - 1] + (zs[k] - zs[k - 1]) * (abs(x) - xs[k - 1]) / (xs[k] - xs[k - 1])


def port_wall(x):
    y, bow = PORTS["wall"]
    return y + bow * x * x


# ---- The Jaguar CD -------------------------------------------------------------------------------------------------------------------
CD = dict(at=112.4, r=76.5, back=196.7, seam=(78.4, 79.2), low=71.4, top=87.0, under=67.2, drum=((62.6, 47.6), (69.0, 67.4)))
LID = dict(at=113.4, r=64.7, crease=57.3, low=87.2, edge=90.0, corner=200.9, bow=9.6, gap=0.9)       # its back edge bows from corner by bow
WINDOW = [(-39.0, 96.7), (-34.5, 98.7), (-29.5, 97.1), (-24.6, 90.0), (-16.6, 83.2), (-7.2, 78.1), (0.3, 76.9), (5.2, 76.7), (8.0, 72.3), (6.7, 66.4), (1.9, 65.0),
          (-8.8, 67.2), (-20.9, 71.8), (-30.6, 79.3), (-38.4, 88.8)]
OVAL = [(-41.0, 117.4), (-46.5, 110.5), (-47.0, 100.3), (-42.3, 87.3), (-32.9, 74.5), (-22.4, 65.9), (-8.4, 60.6), (5.7, 59.2), (18.4, 61.9), (29.4, 68.5), (38.2, 78.3),
        (45.6, 91.6), (48.6, 102.3), (46.7, 111.7), (42.9, 117.9), (37.3, 120.6), (26.3, 122.3), (5.4, 122.5), (-15.0, 121.8), (-34.1, 119.6)]
CLOSE_HERE, OPEN = dict(at=(47.9, 77.2), turn=52.6), dict(angle=-39.4, r=69.6, size=(21.0, 4.6), high=1.7)
SCOOP = dict(angle=231.0, wide=13.0, deep=5.4)                   # the thumb's hollow in the round body's edge
WELL = dict(floor=79.6, hub=17.0, disc=87.5)
DISC = dict(r=60.0, hole=7.5, thick=1.2)
BOX = dict(half=64.0, vents=86.2, foot=216.4, edge=221.0, deck=89.7, wall=253.0, crown=(95.3, 95.8), back=264.0, low=(277.0, 82.8), rear=(275.0, 51.0), keel=(258.0, 40.5),
           bows=(10.6, 12.4, 12.2, 13.4), bars=25)               # bows: how much further back the edge, the wall, the crown's back and the rear are in the middle
CD_SLOT = dict(half=54.4, front=234.8, floor=62.0)
CD_LABEL = dict(x=(-44.6, 28.1), jack=(31.0, 43.5, 51.4, 64.2))      # on the box's sloping underside; the socket in its back


def lid(x, y):
    """The lid's top: domed across, falling a little to its front, and turned down outside its crease."""
    top = 100.7 - 0.0021 * x * x - 0.050 * max(0.0, 160.0 - y)
    out = abs(x) if y > LID["at"] else math.hypot(x, y - LID["at"])
    if out <= LID["crease"]:
        return top
    t = (out - LID["crease"]) / (LID["r"] - LID["crease"])
    return top + (LID["edge"] - top) * t


def bowed(x, ends, bow, half=None):
    """A line across the box or the lid, bowed back in its middle."""
    half = half or BOX["half"]
    return ends + bow * (1 - (x / half) ** 2)


def d_shape(r, middle, back, steps=36):
    """A D's outline, open at its back: from its left end round its front to its right."""
    return [(-r, back)] + [(r * math.cos(a), middle + r * math.sin(a)) for a in (math.pi + math.pi * k / steps for k in range(steps + 1))] + [(r, back)]


# ---- The controller --------------------------------------------------------------------------------------------------------------------
PAD_OUTLINE = [(-70.9, 1.9), (-75.9, 13.2), (-79.5, 30.7), (-81.0, 48.3), (-80.3, 61.5), (-77.7, 79.0), (-73.3, 91.3), (-67.2, 100.1), (-59.3, 107.1), (-49.6, 112.4), (-34.2, 117.6)]
PAD = dict(
    fold=76.0, high=30.6, front=0.078, back=0.495,               # its face: the fold's y and height, how it falls to its front and to its back
    ring=(-40.5, 95.4, 18.7), hollow=13.2, arm=5.2, reach=12.4,
    a=((47.7, 104.9), [(-9.4, -0.9), (-3.2, 6.0), (9.4, 0.9), (3.8, -6.5)]), b=((36.4, 94.1), [(-8.9, -0.6), (-1.0, 5.6), (8.7, 0.0), (1.2, -7.4)]),
    c=((25.7, 83.0), [(-10.0, -4.0), (-1.8, 6.2), (9.8, 0.4), (5.7, -6.7)]), button=3.6,
    pause=(-9.8, 84.4), option=(2.5, 84.4), pill=(10.4, 3.8, 58.0),
    keys=dict(x=(-19.9, 0.0, 19.9), y=(54.9, 41.9, 29.1, 16.2), size=(11.6, 3.8), well=(14.2, 6.8)), plate=(34.7, 5.2, 62.8), groove=(53.4, 67.9),
    door=[(-48.6, 3.4), (-54.6, 18.0), (-58.6, 36.0), (-59.4, 54.0), (-58.2, 67.0), (-55.0, 71.6), (55.0, 71.6), (58.2, 67.0), (59.4, 54.0), (58.6, 36.0), (54.6, 18.0), (48.6, 3.4)],
    ledge=((34.4, 112.2), (30.6, 121.8)), ridges=((29.6, 105.6), (22.6, 100.7), (14.8, 95.9)))
PAD_VIEW = (-82.0, 82.0, 0.0, 124.0)
PAD_AT = (168.8, -100.6, 16.0, 12.0)                             # where it lies: its front edge's middle, how it is turned, how far its back is tipped up
PAD_LEAD = [(127.5, 38.5, 31.0), (121.5, 38.0, 25.0), (117.0, 29.0, 14.0), (109.5, 15.0, 4.0), (97.0, 4.0, 0.0), (78.0, -5.0, 0.0), (52.0, -14.0, 0.0), (22.0, -26.0, 0.0),
            (2.0, -41.0, 0.0), (-7.0, -54.0, 0.0)]               # its cable's way down to the table and over it
KEYS = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#")


def pad_line(per=4):
    """The body's plan but for its front edge, smooth, from its front left corner round its back."""
    points = PAD_OUTLINE + [(-x, y) for x, y in reversed(PAD_OUTLINE)]
    along = [0.0]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        along.append(along[-1] + math.hypot(x1 - x0, y1 - y0))
    at = [a + (b - a) * k / per for a, b in zip(along, along[1:]) for k in range(per)] + along[-1:]
    return [tuple(through(along, [p[axis] for p in points], t) for axis in (0, 1)) for t in at]


PAD_LINE = pad_line()


def within(outline, x, y):
    """Whether a point is inside a closed outline."""
    hit = False
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            hit = not hit
    return hit


def to_line(points, x, y):
    """How far a point is from an open line."""
    best = 1e9
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = min(1.0, max(0.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x0 + dx * t - x, y0 + dy * t - y))
    return best


def pad_face(x, y):
    """The controller's face without its rounded sides."""
    return PAD["high"] + (y - PAD["fold"]) * (PAD["front"] if y < PAD["fold"] else -PAD["back"])


def pad_top(x, y):
    """The controller's top: its face, and its sides falling away, wide by the keypad and narrow round the back."""
    wide, deep = through((0.0, 50.0, 74.0, 92.0, 118.0), (21.0, 18.0, 11.0, 5.5, 4.0), y), through((0.0, 50.0, 80.0, 118.0), (17.0, 17.0, 11.0, 4.0), y)
    away = min(1.0, to_line(PAD_LINE, x, y) / wide)
    t = 1 - away if within(PAD_LINE, x, y) else 1 + away
    return pad_face(x, y) - deep * t * t


# ---- The light in them ------------------------------------------------------------------------------------------------------------------
# They are black on a dark grid and stay black: what a studio's lamps would leave on them, seen as the card is turned, is in their
# vertex colours and their printing, as the PlayStation 2's is.
VIEW = dict(atarijaguar=(-16.0, 44.0), atarijaguarcd=(-16.0, 38.0))      # degrees: the right side to the viewer, the top tipped up
LAMPS = (((-0.25, 0.90, 0.36), 0.030, 4.0), ((-0.45, 0.80, 0.40), 0.085, 22.0), ((0.05, 0.45, 0.89), 0.070, 20.0), ((0.72, 0.52, 0.46), 0.100, 16.0),
         ((0.05, -0.20, 0.98), 0.034, 14.0), ((0.92, -0.10, 0.36), 0.060, 8.0))
PAD_LAMPS = LAMPS[:2] + ((LAMPS[2][0], 0.034, 20.0),) + LAMPS[3:]      # its broad face would outshine the console
BOXES = (((-0.42, 0.90, 0.10), 0.90, 0.30), ((0.50, 0.80, -0.30), 0.95, 0.26))
SATIN = (176, 184, 200)


def lit(n, view, share=1.0, colour=SATIN, lamps=LAMPS):
    """The colour of a black satin face looking along n, as the printing has it."""
    v = light.sheen("body", light.seen(n, *view), BOXES, lamps) * share
    return tuple(srgb(linear(c / 255.0) * v) for c in colour)


# ---- The textures --------------------------------------------------------------------------------------------------------------------------
TOP_VIEW, SCRIPT_VIEW, NOSE_VIEW, BACK_VIEW = (-114.0, 114.0, 0.0, 244.0), (-113.0, -32.0, 20.0, 77.0), (-71.0, 71.0, -7.0, 40.0), (-106.0, 106.0, -4.0, 36.0)
REGIONS = dict(nose=(0, 0, 1024, 339), back=(0, 342, 1024, 193), script=(0, 538, 584, 411), top=(588, 538, 436, 466))
SWATCHES = {name: (16 + 34 * k, 988) for k, name in enumerate((
    "body", "gloss", "dark", "gap", "under", "rubber", "red", "led", "led_lit", "metal", "claw", "deep", "pale"))}
MEDIA = dict(face=(0, 0, 1024, 774))
MEDIA_SWATCHES = {name: (16 + 34 * k, 800) for k, name in enumerate(("body", "gloss", "dark", "gap", "cable", "red", "key", "plate"))}
LID_VIEW, REAR_VIEW, LABEL_VIEW = (-66.0, 66.0, 47.0, 213.0), (-64.0, 64.0, 51.0, 79.0), (-64.0, 64.0, 0.0, 20.0)
CD_REGIONS = dict(lid=(0, 0, 640, 805), disc=(644, 0, 380, 380), rear=(0, 809, 900, 197), label=(644, 480, 380, 59))
CD_SWATCHES = {name: (660 + 34 * k, 400) for k, name in enumerate(("body", "gloss", "silver", "hub"))}
HOLLOWS = ("dark", "gap", "under", "deep")                      # swatches of `print` for what is in the shade, in a matte material: the launcher's lights shine on satin
COLOURS = dict.fromkeys(("satin", "matte", "media", "gloss", "cd", "disc"), "#FFFFFF")

# ---- The claws --------------------------------------------------------------------------------------------------------------------------------
# Three slashes over the dish, the way of the script's own: how far each is from the middle, where it starts and ends, half its width.
CLAWS = dict(way=(0.84, -0.54), lines=((17.0, -44.0, 40.0, 2.9), (0.0, -50.0, 50.0, 3.5), (-17.0, -40.0, 45.0, 2.9)), steps=6, over=0.35)

FPS = 30
LENGTH = 300                 # 10 s
