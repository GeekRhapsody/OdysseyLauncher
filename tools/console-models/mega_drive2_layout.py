"""The Mega Drive II's measurements (the Genesis 2 is the same mould), for the Mega-CD's cards: mega_drive2.py builds it and
mega_cd_print.py draws its printing. Plain Python: Blender's Python imports it too.

Millimetres: x from the console's middle (left to right), y from its middle towards the back, z up from its underside.

Six photographs had their cameras solved together, with the Mega-CD II's landmarks (mega_cd_layout.py): Evan-Amos's of a Genesis 2
from the front and the back, alone and on its Sega CD (Wikimedia Commons, Sega-Genesis-Mk2-Console-01 and 02,
Sega-CD-Model2-Set.jpg and Sega-CD-Base-Mk2-wSystem-Back.jpg), one of a European one from above and one of the Mega-CD II's base.
They agree to 2 to 4 pixels of 3840, about a quarter of a millimetre, scaled by Sega's 220 mm width; the depth then comes out at
213 mm, Sega's own being 212. The lines were then fitted in all of them at once, or read off the photographs flattened.

- PLAN: the seam's outline: cut corners in front, round ones behind. ROLL: how big its top edge's round is.
- The top is two sheets: the deck (deck_z), nearly level and a little crowned, that falls away to the front corners, and the face
  (face_z), which curves down to the nose. CREASE is the line between them: a step in the middle, dying out to a crease at the sides.
- RIM, RING and DOME: the oval: its outer edge in the deck, the glossy ring's edges, and the satin dome inside it.
- DISH, HOLE and door_z: the hollow round the cartridge slot, the slot and the door shut in it. Japan's door is straight-ended.
- BADGE: the plate with SEGA on it; TROUGH, BAR and BUTTON: the hollow in the face, the glossy bar in it with three light slits, and
  POWER and RESET at its ends.
- VENT: the vent over the back's edge, RIBS across it.
"""

import bisect
import math

HALF = 110.0
FRONT, BACK = -106.5, 106.6
SEAM = (19.8, 20.6)
CUT = (89.7, -87.3)                          # the front's cut corners: where the front ends (x) and the side starts (y)
CORNER = 15.6                                # the back corners' radius
ROLL = dict(front=17.0, side=12.6, back=15.0)
NOSE = FRONT + ROLL["front"]                 # where the nose's round starts
FACE = [(NOSE, 37.2), (-76.0, 39.1), (-57.0, 42.1), (-51.0, 42.9), (-40.0, 44.2), (-32.0, 45.2), (-22.0, 46.2)]
DECK = [(NOSE, 39.4), (-76.0, 41.2), (-65.0, 43.1), (-52.0, 44.9), (-40.0, 46.1), (-32.0, 46.9), (-22.0, 47.4), (-10.0, 47.7), (90.0, 47.7)]
CROWN = 2.3                                  # how far the deck falls from its middle to x = 90
# Half of it, from the middle; the last point is where the front's round starts.
CREASE = [(0.0, -28.7), (12.0, -28.6), (25.0, -28.1), (30.3, -27.5), (37.0, -26.4), (46.0, -24.8), (54.0, -23.4), (60.0, -22.8),
          (66.5, -23.4), (72.8, -25.9), (79.4, -32.0), (83.8, -40.0), (86.3, -51.8), (87.6, -65.0), (88.6, -76.0), (89.3, NOSE)]
STEP = (4.0, 80.0)                           # the step's width in the middle, and the x where it has died out

OVAL = 32.4                                  # the oval's middle, y
RIM, RING, DOME = (89.7, 52.3), (87.4, 50.0), (71.8, 41.1)      # half its width and depth at each edge
DOME_Z = (51.0, 54.5)                        # the dome at its edge and at its middle

DISH = [(-54.5, 20.4), (-57.8, 22.6), (-59.8, 27.0), (-60.2, 33.0), (-59.2, 38.6), (-56.4, 42.8), (-52.0, 45.0), (-40.0, 46.6), (-20.0, 48.0),
        (0.0, 48.4), (20.0, 48.0), (40.0, 46.6), (52.0, 45.0), (56.4, 42.8), (59.2, 38.6), (60.2, 33.0), (59.8, 27.0), (57.8, 22.6),
        (54.5, 20.4), (36.0, 20.2), (18.0, 20.2), (0.0, 20.2), (-18.0, 20.2), (-36.0, 20.2)]
HOLE = [(-36.0, 20.9), (-43.0, 21.9), (-49.0, 24.2), (-53.2, 27.6), (-55.0, 31.6), (-55.1, 37.7), (-49.0, 37.7), (-49.0, 41.8),
        (49.0, 41.8), (49.0, 37.7), (55.1, 37.7), (55.0, 31.6), (53.2, 27.6), (49.0, 24.2), (43.0, 21.9), (36.0, 20.9), (18.0, 20.8),
        (0.0, 20.8), (-18.0, 20.8)]
HOLE_JP = [(-55.6, 22.0), (-55.6, 41.2), (55.6, 41.2), (55.6, 22.0)]
DOOR = [(20.0, 53.4), (23.0, 52.7), (28.6, 51.2), (33.6, 48.6), (37.7, 47.4), (41.8, 48.6)]       # its height along y
FOLD = dict(eu=29.2, jp=30.8)                # where the door's two halves meet

BADGE = dict(top=30.3, foot=(27.0, -51.2), r=2.6, deep=0.9)
TROUGH = dict(half=61.4, y=(-75.8, -57.8), deep=3.2)
BAR = dict(half=58.6, y=(-74.6, -61.0), up=1.9)                   # the bar's edges, and how far it stands over the trough's floor
BUTTON = dict(at=42.9, half=14.4, y=(-72.9, -62.8), up=0.5)      # its middle's x, half its length; how far over the face it stands
SLITS = dict(at=(-3.1, 0.0, 3.0), wide=1.75, y=(-69.6, -63.9))

VENT = dict(half=83.6, y=88.0, foot=34.0, deep=3.2, ribs=40, width=2.75)
PORTS = dict(half=30.2, z=(13.6, 27.4), y=-103.6, sockets=(-15.6, 16.8), at=22.6)
REAR = dict(x=(-51.0, -2.6), z=(9.6, 29.4))

LOGOS = dict(sega=(-12.6, 14.2, -46.9, -39.1), genesis=(-38.6, 37.4, 51.6, 62.8), input=(-17.5, 17.5, 3.2, 15.6))
WORDS = dict(eu=(-65.6, 69.6, -92.7, -85.1), jp=(-67.5, 79.5, -98.8, -76.6))     # what the face's printing shows


def straight(points, t):
    k = min(max(bisect.bisect_right([p[0] for p in points], t) - 1, 0), len(points) - 2)
    (a, za), (b, zb) = points[k], points[k + 1]
    return za + (zb - za) * min(1.0, max(0.0, (t - a) / (b - a)))


def along(points, t):
    """A height between points (each a place and its height), by a smooth curve through them."""
    n = len(points)
    k = min(max(bisect.bisect_right([p[0] for p in points], t) - 1, 0), n - 2)

    def slope(i):
        a, b = max(0, i - 1), min(n - 1, i + 1)
        return (points[b][1] - points[a][1]) / (points[b][0] - points[a][0])
    (a, za), (b, zb) = points[k], points[k + 1]
    h, u = b - a, min(1.0, max(0.0, (t - a) / (b - a)))
    return ((1 + 2 * u) * (1 - u) ** 2 * za + u * (1 - u) ** 2 * h * slope(k) + u * u * (3 - 2 * u) * zb
            + u * u * (u - 1) * h * slope(k + 1))


def face_z(x, y):
    return along(FACE, max(NOSE, y))


def nose_z(x, y):
    """The face with the front's round."""
    r = ROLL["front"]
    return face_z(x, y) - (r - math.sqrt(max(0.0, r * r - min(r, max(0.0, NOSE - y)) ** 2)))


def deck_z(x, y):
    return along(DECK, max(NOSE, y)) - CROWN * (min(abs(x), HALF - ROLL["side"]) / 90.0) ** 2


def on_face(x, y):
    """Whether a point is in front of the crease."""
    if abs(x) >= CREASE[-1][0]:
        return False
    steps = [p for p in CREASE if p[0] <= 88.0]
    side = [(-p[1], p[0]) for p in CREASE[9:]]                 # its falling side, by y
    return y < straight(steps, abs(x)) if abs(x) < CREASE[9][0] else abs(x) < straight(side, -y) and y < CREASE[9][1]


def top_z(x, y):
    return face_z(x, y) if on_face(x, y) else deck_z(x, y)


def step_z(x, y):
    """The step between the deck and the face: an S-curve over its width."""
    if not BADGE["top"] - 0.2 < abs(x) < 78.0:
        return top_z(x, y)
    high = straight([p for p in CREASE if p[0] <= 80.0], abs(x))
    wide = STEP[0] * min(1.0, (STEP[1] - abs(x)) / 26.0)
    t = min(1.0, max(0.0, (y - high + wide) / wide))
    return face_z(x, y) + (deck_z(x, y) - face_z(x, y)) * t * t * (3 - 2 * t)


def oval(half, count=72):
    a, b = half
    return [(a * math.cos(2 * math.pi * k / count), OVAL + b * math.sin(2 * math.pi * k / count)) for k in range(count)]


def dome_z(x, y):
    a, b = DOME
    r2 = (x / a) ** 2 + ((y - OVAL) / b) ** 2
    return DOME_Z[0] + (DOME_Z[1] - DOME_Z[0]) * max(0.0, 1.0 - r2) - 1.1 * (x / a) ** 2


def door_z(x, y):
    return along(DOOR, min(DOOR[-1][0], max(DOOR[0][0], y)))


def bar_z(x, y):
    """The glossy bar: a shallow barrel along the trough."""
    y0, y1 = BAR["y"]
    t = min(1.0, max(-1.0, (2 * y - y0 - y1) / (y1 - y0)))
    return face_z(x, y) - TROUGH["deep"] + 0.6 + BAR["up"] * math.sqrt(1.0 - 0.94 * t * t)
