"""The Othello Multivision card's measurements, shared by multivision_print.py (which draws its printing) and multivision.py (which builds it).
Plain Python: Blender's Python imports it too.

Tsukuda Original's Othello Multivision FG-1000 (1983), an SG-1000 made under licence with Othello built in. Measured from seven photographs
(owners', shops' and a museum's: none has a licence for tracing, so nothing is traced), their cameras solved together with the console's shape:
from above with the flap open and shut, from the front with a cartridge in, from the left, the back, the underside and from the front left. No
maker's figure was found. The scale is the SG-1000 cartridge's in the slot, 82 mm across (sg1000_layout.py), with which the 2.77 mm between the
port's pins and the 3.175 mm between the slot's contacts agree to about 2%. Millimetres: x from the middle (left to right), y back from the
front edge's foot, z up from the table.

A cream shell on a navy base. Its top is level behind (the slot under its smoked flap, the name, twelve grooves running out through the back edge)
and from CREASE falls 13.7 degrees to a rounded front edge. From the crease forwards a panel is let into the slope, 2.2 deep at the crease and
nothing at the front, and on it stand three plates: the keys', PAUSE's and the stick's, which is dished round it. The base stands higher round the
back, where the second player's port is, steps down in front of it and runs as a thin strip, set in at the front. The keys, the stick and its
skirt are one colour each, their legends moulded.

One texture (ATLAS square, REGIONS, each its VIEWS' millimetres): `top`, everything that faces up, seen from above; the smoked flap; the
cartridge's label and its fold over the top; the port; the back's two bays; swatches.
"""

ATLAS = 2048
MARGIN = 8                                                  # the pixels each region's edges are carried out round it

# ---- The shell ---------------------------------------------------------------------------------------------------------------------
HALF = ((0.0, 131.2), (102.6, 129.9), (156.8, 128.9))       # its half width along its top edge, at y
FOOT = ((0.0, 131.4), (159.6, 130.1))                       # and where it meets the base
BACK, BACK_FOOT = 156.8, 159.6                              # its back edge's top and foot
CORNER = (6.0, 4.0)                                         # the corners' radius in plan, front and back
SOFT = (2.8, 1.6, 2.0)                                      # its rounded edges: front, sides, back
DECK, CREASE, FALL = 41.3, 102.6, 0.243                     # the level part's height, where the slope starts, how fast it falls
BEND = 1.4                                                  # half the width of the bend between them
SEAM = ((0.0, 8.4), (107.8, 8.4), (114.6, 15.6), (160.0, 15.6))     # the base's top edge along the sides
BOTTOM = 2.0                                                # the base's underside, on its feet
BASE_IN = (2.6, 0.5, 1.0)                                   # how far its foot is set in: front, sides, back

PANEL = dict(x=112.1, y=(5.0, 102.6), r=5.0, deep=2.25, edge=1.8)      # let into the slope: deep at the crease, nothing at the front
PLATES = dict(keys=(-103.5, 60.9, 26.0, 96.0), pause=(62.4, 103.9, 69.8, 96.0), stick=(62.4, 103.9, 26.7, 67.8))
PLATE = dict(high=1.5, r=3.0, edge=1.3)
SLOT = dict(x=45.1, y=(118.5, 147.4), deep=33.0)
GROOVE = dict(first=58.6, pitch=5.0, wide=2.7, count=12, front=125.3, deep=3.0)

# ---- What stands in it -------------------------------------------------------------------------------------------------------------
FLAP = dict(x=44.7, y=(118.9, 147.1), back=-2.2, front=-0.1, thick=1.2, lip=1.3, open=84.0)      # hinged at its back edge, its front lip proud
KEY = dict(high=2.3, gap=0.5, draft=0.5)                    # how far the keys stand out of their plate, the gap round them
_K = dict(w=10.9, pitch=15.16, a=-79.8)
KEYS = ([("0*", -95.1, -84.2, 62.7, 85.1), ("9#", 41.6, 52.5, 62.7, 85.1)]
        + [(c, _K["a"] + k * _K["pitch"], _K["a"] + k * _K["pitch"] + _K["w"], 72.6, 85.1) for k, c in enumerate("ABCDEFGH")]
        + [(c, _K["a"] + k * _K["pitch"], _K["a"] + k * _K["pitch"] + _K["w"], 56.4, 69.1) for k, c in enumerate("12345678")]
        + [("S-1", -74.4, -33.1, 36.7, 46.6), ("S-2", -13.3, 27.7, 36.7, 46.6), ("PAUSE", 68.9, 96.9, 76.2, 85.4)])
STICK_AT = (83.6, 48.0)
DISH = ((18.0, 0.0), (13.9, -1.2), (0.0, -1.2))             # round the stick: radius, height from its plate
# The stick and its skirt: radius, height from its plate.
STICK = ((11.6, 1.0), (12.8, 1.2), (13.0, 1.8), (12.4, 2.8), (10.4, 4.3), (8.2, 5.6), (6.6, 6.8), (5.7, 8.2), (5.3, 9.8), (5.05, 20.4), (4.3, 21.3), (4.1, 25.0),
         (3.7, 27.1), (2.8, 28.7), (1.5, 29.4), (0.0, 29.6))

# ---- The back and the side: sockets, as photographed --------------------------------------------------------------------------------
BAYS = dict(bay_a=(52.5, 115.3, 27.6), bay_b=(-115.3, -69.7, 27.1))      # let into the back wall: x0, x1, the top; down to the base's foot
BAY_DEEP = 3.0
PORT = dict(y=(118.6, 137.2), z=(7.9, 17.8))                # the second player's, in the left side

# The cartridge, an SG-1000's (sg1000_layout.CART) with Tsukuda's label, which folds over its top; its label's foot and how deep it stands.
CART = dict(size=(82.0, 17.0, 108.0), label=(70.0, 59.0), fold=12.5, sunk=29.0, y=128.9)

# ---- The card ----------------------------------------------------------------------------------------------------------------------
YAW, PITCH = 18.0, 42.0                                     # its turn (its left end, with the port, to the viewer) and tip

COLOURS = dict(case="#E8E3D4", navy="#3F4C68", under="#2A3347", key="#7C2035", key_side="#6E1C2F", stick="#2B4371", gap="#2A1016", dark="#121214", well="#B8B3A5", flap="#131111",
               cart="#1B292D", metal="#A9A9A6", foot="#1C1C1E")
INKS = dict(logo="#1D3060", white="#F2F2EE", label="#20379B", sticker="#E9E8E2", grey="#6E7396")

VIEWS = dict(top=(-131.5, 131.5, 0.0, 160.0), cart=(-35.0, 35.0, 0.0, 59.0), cart_top=(-35.0, 35.0, 0.0, 12.5), port=(118.6, 137.2, 7.9, 17.8),
             bay_a=(52.5, 115.3, 2.0, 27.6), bay_b=(-115.3, -69.7, 2.0, 27.1), flap=(-44.7, 44.7, 0.0, 28.2))
REGIONS = dict(top=(16, 16, 2016, 1226), cart=(16, 1276, 560, 472), cart_top=(16, 1780, 560, 100), port=(620, 1276, 223, 119), bay_a=(620, 1420, 377, 154),
               bay_b=(1030, 1420, 274, 151), flap=(880, 1276, 536, 120))
SWATCHES = {name: (640 + 48 * k, 1640) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                                                # 8 s


def between(points, t):
    """A line through (t, value) points, at t."""
    for (a, one), (b, two) in zip(points, points[1:]):
        if t <= b:
            return one + (two - one) * max(0.0, t - a) / (b - a)
    return points[-1][1]


def top(y):
    """The case's height at y: level behind, then the bend, then the slope."""
    return between(((-10.0, DECK - FALL * (CREASE + 10.0)), (CREASE - BEND, DECK - FALL * BEND), (CREASE + BEND, DECK), (BACK, DECK)), y)


def panel(y):
    """The height of the panel's floor at y."""
    (front, back), deep = PANEL["y"], PANEL["deep"]
    return DECK - FALL * (CREASE - y) - deep * (y - front) / (back - front)


def plate(y):
    """The height of the plates' tops at y."""
    return panel(y) + PLATE["high"]


# The light baked into the plastic: ambient, then lamps (towards it, power, sharpness), from the photographs' own shade.
AMBIENT = 0.285
LAMPS = (((0.0, 0.0, 1.0), 0.20, 1.0), ((0.1, -0.75, 0.65), 0.20, 1.6), ((-0.95, -0.1, 0.3), 0.3, 2.0), ((0.0, -1.0, 0.0), 0.14, 2.0))


def lit(n):
    """How much of its colour plastic shows where it faces n, one of the set's own directions."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
    return min(1.0, total)


def evened(n):
    """The light that makes a narrow face look, in the launcher, nearly as bright as the top beside it, whichever way it faces: in the grid it's under a
    pixel wide, and would break into a row of dots."""
    return lit((0.0, 0.0, 1.0)) * (1.0 + 1.0 * max(0.0, -n[0]) + 1.2 * max(0.0, n[1]) - 0.1 * max(0.0, -n[1]))


def cast(n, dark):
    """The tint that takes the launcher's lights' own colour back out (as sg1000_layout.cast): violet from the left, cream from the right, and, by
    how much of it a dark part shows (dark, 0 for cream), warm from below on what faces forwards and to the right."""
    ahead, left, right = max(0.0, -n[1]), max(0.0, -n[0]), max(0.0, n[0])
    if dark:
        return (1.0 - dark * ahead - 0.6 * dark * right, 1.0 - 0.1 * dark * ahead, 1.0)
    return (1.0 - 0.025 * ahead - 0.2 * ahead ** 8 - 0.06 * left - 0.08 * right, 1.0 - 0.05 * right, 1.0 - 0.05 * ahead - 0.03 * max(0.0, n[2]) - 0.28 * left)
