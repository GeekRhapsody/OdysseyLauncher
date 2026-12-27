"""The PC Engine's measurements, shared by pc_engine_print.py (which draws its printing) and pc_engine.py (which builds
it). Plain Python: Blender's Python imports it too.

The PC Engine (PI-TG001, 1987) and its HuCard (54 x 85 mm). Millimetres: x from the console's middle (left to right), y back
from its front, z up from the table. The shape is six photographs' on Wikimedia Commons (Evan-Amos's four corners, public domain,
and two of another console's top), their cameras solved together with it, to 1 to 5 pixels (medians) of 1,920 to 3,720; the size is
the 140 mm width usually given, which a HuCard in its channel bears out. Its pad is pc_engine_pad_layout.py's.

The case: two halves, the lower drawn in to its foot, the upper leaning in; on it a ledge, and inside that a deck with round
edges, open to the front; out of the deck, from its front to near its back, swells the hump that ends in a half round and carries
the logo. The HuCard's channel is cut into the hump from the front to the slot under its lip, a round scoop for a thumb at its
front. In the front: POWER's green slider, off at its left, and the pad's socket in a raised ring.

One texture (ATLAS square, REGIONS): `top` (all that faces up, from above), `front` (the face over the seam, from in front),
`back` (the expansion port), `jack` (the mains socket), `rf` (the aerial's socket and its switch) and swatches; PARTS is the
other: the pad's face, the HuCard's, and swatches. A region is (x, y, width, height) in pixels.
"""

import math

HALF, DEPTH, CORNERS = 70.0, 133.4, (3.0, 9.5)              # half its width; its corners' radii, front and back
SEAM = (12.9, 13.7)
UNDER = ((0.0, 5.0), (0.6, 3.2), (1.9, 1.8), (4.0, 0.9), (6.5, 0.55), (SEAM[0], 0.0))      # the lower half: (z, how far in)
LEAN = 0.085                                                # how far back the front leans for each mm up
WALL = ((SEAM[1], 0.0, 0.0), (28.6, 1.38, 1.29), (29.9, 1.5, 1.4), (30.648, 1.95, 1.8), (31.0, 2.8, 2.6))      # the upper half: (z, in at the sides, the back)
ROUND = 1.1                                                 # the front's top edge, rounded over: the last three of WALL are its rows
LEDGE, DECK = 31.0, 36.5
FOOT = dict(x=64.0, back=128.8, r=7.0)                      # the deck's foot on the ledge
SIDE = ((0.0, 0.0), (0.5, 2.1), (1.5, 3.7), (3.1, 4.9), (5.4, 5.5))                       # its edge's section: (in, up)
HUMP = dict(r=38.5, y=84.5, slope=24.5, height=3.6, power=1.25)

CHANNEL = dict(half=28.0, floor=26.6, back=54.9, lip=31.3, top=57.4)
SCOOP = dict(r=15.2, y=16.0, deep=10.4, side=5.0, back=12.5)
LOCK = dict(y=(3.3, 5.7), x=-19.0, top=35.2)                # the tab's way: across the floor, up the left wall
GRILLES = dict(x=(37.8, 63.2), y=[20.0 + 4.05 * k for k in range(5)], width=1.9, deep=2.2)
POWER = dict(window=(-54.9, -35.3, 8.3, 21.2), deep=3.2, block=(-54.1, -45.4, 9.5, 20.3), rib=(-51.6, -48.2, 9.0, 19.8), out=(0.5, 2.6),
             travel=9.0)
PORT = dict(x=45.0, z=15.3, r=(6.1, 8.1))
EXPANSION = dict(x=36.6, z=(7.4, 20.7), deep=5.0)
RIBS = dict(count=23, pitch=3.0, width=1.1, out=0.6)
JACK = dict(y=(88.4, 97.6), z=(9.0, 20.4))
RF = dict(y=93.4, z=15.8, r=(6.2, 7.6), pin=3.7, switch=(71.5, 80.5, 14.2, 16.2))
LOGO = dict(at=(0.15, 74.65), size=(40.5, 19.6))

CARD = dict(size=(54.0, 85.0), thickness=2.0, front=-0.8)   # its front edge's y once in
SEAT = (0.0, CARD["front"] + CARD["size"][1] / 2, CHANNEL["floor"] + CARD["thickness"] / 2 + 0.06)

YAW, PITCH = 17.0, 41.0                                     # the card's turn (its left side to the viewer) and tip
PAD_AT, PAD_TURN = (-58.0, -50.0), -14.0                    # the pad, in front of it, its cable's end clear
CABLE = ((-20.0, -11.0, 9.0), (8.0, -17.0, 3.6), (30.0, -42.0, 3.2), (43.5, -46.0, 9.0))      # through, to its plug

COLOURS = dict(case="#DAD9D5", green="#2F9A5C", dark="#19191B")


def front_y(z):
    """Where the front is at a height."""
    if z >= SEAM[1]:
        return LEAN * (z - SEAM[1])
    for (z0, a), (z1, b) in zip(UNDER, UNDER[1:]):
        if z <= z1:
            return a + (b - a) * (z - z0) / (z1 - z0)
    return 0.0


def rise(x, y):
    """How high the deck stands over the ledge at a point: 0 on the ledge, its round edge, then flat."""
    r, x = FOOT["r"], abs(x)
    cx, cy = FOOT["x"] - r, FOOT["back"] - r
    d = r - math.hypot(x - cx, y - cy) if x > cx and y > cy else min(FOOT["x"] - x, FOOT["back"] - y)
    if d <= 0.0:
        return 0.0
    for (a, za), (b, zb) in zip(SIDE, SIDE[1:]):
        if d <= b:
            return za + (zb - za) * (d - a) / (b - a)
    return SIDE[-1][1]


def swell(x, y):
    """How high the hump stands over the deck."""
    h = HUMP
    t = min(1.0, max(0.0, (h["r"] - math.hypot(x, max(0.0, y - h["y"]))) / h["slope"]))
    return h["height"] * (t * t * (3 - 2 * t)) ** h["power"]


def top_z(x, y):
    return LEDGE + rise(x, y) + swell(x, y)


def floor_z(x, y):
    """The channel's floor, the scoop in it: its sides steep, its back a bowl."""
    s = SCOOP
    d = s["r"] - math.hypot(x, max(0.0, y - s["y"]))
    if d <= 0.0:
        return CHANNEL["floor"]
    turn = min(1.0, max(0.0, (y - 5.0) / 18.0))
    t = min(1.0, d / (s["side"] + (s["back"] - s["side"]) * turn))
    return CHANNEL["floor"] - s["deep"] * math.sqrt(1 - (1 - t) ** 2)


def rolled(z):
    """How far behind the front's own line its edge has turned, at a height of WALL's top rows."""
    return {WALL[-1][0]: ROUND, WALL[-2][0]: 0.32 * ROUND}.get(z, 0.0)


def plan(side, front, back, corners=CORNERS, grow=0.0):
    """The case from above, anticlockwise from its front right corner's end round to its front left's, open at the front."""
    (rf, rb), x = corners, HALF - side
    y0, y1, rb = front, DEPTH - back, max(1.0, rb - grow)

    def turn(cx, cy, r, a0, steps):
        return [(cx + r * math.cos(math.radians(a0 + 90 * k / steps)), cy + r * math.sin(math.radians(a0 + 90 * k / steps))) for k in range(steps + 1)]
    right = turn(x - rf, y0 + rf, rf, 270, 4) + [(x, y) for y in (24.0, 46.0, 68.0, 90.0, 108.0)] + turn(x - rb, y1 - rb, rb, 0, 6)
    middle = [(a, y1) for a in (42.0, 20.0, 0.0)]
    return right + middle + [(-a, b) for a, b in reversed(right + middle[:-1])]


# ---- The light in it ------------------------------------------------------------------------------------------------------------
# White plastic burns out under the launcher's lights: it is a light grey, shaded by the way it faces as the photographs show it.
LAMPS = (((-0.50, 0.45, 0.74), 0.95, 3.0), ((-0.35, -0.90, 0.25), 0.30, 1.4), ((-1.0, 0.0, 0.0), 0.16, 1.2))
AMBIENT, LEVEL = 0.40, 0.92


def plastic(n):
    """How much of its colour white plastic shows where it faces n."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
    return min(1.0, LEVEL * total)


# ---- The textures ---------------------------------------------------------------------------------------------------------------
ATLAS = 1024
TOP_VIEW = (-72.0, 72.0, -4.0, 134.0)                       # x0, x1, y0, y1
FRONT_VIEW = (-71.0, 71.0, 13.0, 41.0)                      # x0, x1, z0, z1
REGIONS = dict(top=(0, 0, 756, 725), front=(0, 729, 756, 149), back=(0, 882, 384, 70), jack=(388, 882, 56, 70), rf=(448, 882, 160, 128))
SWATCHES = {name: (784 + 40 * (k % 6), 24 + 40 * (k // 6)) for k, name in enumerate((
    "case", "groove", "slot", "dark", "green", "green_deep", "inside", "metal", "pin", "under"))}
PAD_FACE = (0, 0, 962, 442)
PARTS = dict(pad=PAD_FACE, card=(0, 446, 360, 566))
PART_SWATCHES = {name: (384 + 40 * (k % 12), 470 + 40 * (k // 12)) for k, name in enumerate((
    "shell", "hem", "well", "button", "cross", "dimple", "pill", "cable", "plug", "card", "metal"))}

FPS = 30
LENGTH = 240                 # 8 s
