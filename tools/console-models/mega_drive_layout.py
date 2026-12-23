"""The Mega Drive card's measurements, shared by mega_drive_print.py (which draws its printing) and mega_drive.py and
mega_drive_pad.py (which build it). Plain Python: Blender's Python imports it too. The 32X's and Mega-CD's cards build on
the same console (mega_drive.build()).

Millimetres: x from the console's middle (left to right), y from its middle towards the back, z up from the table.

The console is the first European Mega Drive. Seven photographs had their cameras solved together with 30 landmarks and the
two circles of its round platform, scaled by its 280 mm width: Evan-Amos's of a European one (Wikimedia Commons,
Sega-Mega-Drive-EU-Mk1-wController-FL.jpg), one of a sealed European one from the front right, and Gametrog's five of a
Genesis, the same mould, from above, the front, the back and both ends. They agree to 1 to 3 pixels, about 1 mm at worst, and
the depth then comes out at Sega's own 212 mm. The photographs were then flattened onto each surface and read off:

- PROFILE: the top from front to back: the rounded nose, the shelf rising in a shallow curve to the foot of the shoulder,
  the plateau, and the back's big round. SHOULDER is the slope between the shelf and the plateau.
- TOP_EDGE, EDGE and LOW_EDGE: the ends' chamfer, from the top's edge down to the side, running into the plan's cut corners.
- PLATFORM: the round platform on the plateau: its wall (WALL) falls to the shelf in front and overhangs the round at the
  back; in it the glossy ring, a shallow cone, and inside that the disc, a dome 8.5 mm high.
- SLOT: the recess across the dome, deep in its middle and shallow at its ends, and the door in its floor.
- WINDOW: the glossy plate with 16-BIT on it, sunk in the dome; STRIP: the cream strip with POWER, on the ring.
- PANEL: the control panel, a wedge standing on the shelf's left; its wells and what stands in them.
- VENT: the vent over the left end's edge, 19 ribs.
- PORTS, JACK, REAR: the front's and the back's sockets.

The lettering is mega_drive_lettering.svg (16-BIT and MEGA DRIVE, redrawn over the photograph) and SEGA's mark sega_logo.svg.

The control pad (PAD) is the three-button one, 165 x 98 mm: its plan from Solomon203's photograph from above, its heights from
that, Evan-Amos's of the European set and his of a Genesis one, solved together the same way. x from its middle, y away from
the player, z up from the table.

The print is ATLAS square, the pad's PAD_ATLAS; a region is (x, y, width, height) in pixels, a swatch a block's middle.
"""

import bisect
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
LETTERING = os.path.join(HERE, "mega_drive_lettering.svg")

WIDTH, DEPTH = 280.0, 212.0
SEAM = (16.6, 17.3)                          # the gap between its two halves
FRONT, BACK = -106.2, 106.2

# ---- The top's profile -----------------------------------------------------------------------------------------------
TOP = 51.2                                   # the plateau
SHOULDER = (-44.4, -34.3)                    # y of the shoulder's foot and top
NOSE = [(FRONT, SEAM[1]), (-106.1, 22.0), (-105.8, 25.6), (-104.9, 28.4), (-103.4, 31.0), (-101.4, 33.2), (-99.0, 34.8),
        (-96.5, 35.9), (-93.5, 36.8), (-90.0, 37.7), (-86.8, 38.5), (-75.8, 40.4), (-62.0, 42.1), (-53.0, 43.0),
        (SHOULDER[0], 43.7)]
ROUND = (86.5, 33.0, 18.0)                   # the back's round: its middle (y, z) and radius
PROFILE = NOSE + [(SHOULDER[1], TOP), (60.0, TOP)] + [
    (ROUND[0] + ROUND[2] * math.sin(math.radians(a)), ROUND[1] + ROUND[2] * math.cos(math.radians(a)))
    for a in (0, 12, 24, 36, 48, 60, 72, 82, 90)] + [(BACK, SEAM[1])]

# The ends' chamfer: half the width at its upper edge, along y; on the plateau it falls from there to EDGE (its upper x, its
# lower x and z). Its lower edge is LOW_EDGE (y, z) along the side; at each end of the side it runs on across the plan's cut
# corner, up to where the front and the back turn over (y, z).
TOP_EDGE = [(FRONT, 130.2), (-105.0, 130.3), (-101.0, 131.0), (-92.0, 131.8), (-75.0, 131.9), (-60.0, 131.4), (SHOULDER[0], 131.1),
            (SHOULDER[1], 124.0), (86.0, 124.2), (BACK, 125.4)]
EDGE = (124.0, 139.1, 36.0)
LOW_EDGE = [(-99.4, 27.8), (-96.0, 29.6), (-85.0, 32.8), (-74.0, 34.6), (-60.0, 35.8), (-31.0, 36.0), (91.9, 36.0)]
TURNS = (-105.8, 104.5)
SIDE = 139.2                                 # the side's top; it leans out to WIDTH / 2 at the seam
CORNER_FRONT, CORNER_BACK = ((130.2, 140.0), (-106.2, -99.0)), ((125.4, 140.0), (106.2, 91.4))   # the plan's cut corners: x, y

# ---- The platform ----------------------------------------------------------------------------------------------------
CENTRE = (29.5, 15.1)
DISC, RING, LIP = 70.6, (71.2, 82.4), 83.1   # the dome's radius, the glossy ring's, the matt lip's inside
DOME = (64.0, 55.4)                          # the dome's height at its middle and at its edge
RING_Z = (55.2, 52.1)                        # the ring's at its inside and outside
WALL = [(83.1, 52.0), (85.2, 52.0), (86.4, 51.6), (87.4, 50.5)]     # the lip and its rounded edge (radius, height); then
WALL_SLOPE = (2.15, 14.0)                    # its wall falls this much a millimetre in front, and at the back

SLOT = dict(x=(-35.6, 94.3), y=(25.2, 46.7), floor=53.0)
DOOR = dict(x=(-26.6, 85.0), y=(26.2, 45.9), notch=(6.2, 41.6), z=53.3, thick=1.4, open=90.0)    # hinged along its front
                                             # edge; notch, what its back corners lack: how wide, and from which y
WINDOW = dict(x=(-0.9, 59.5), top=-2.2, inner=(1.0, 57.7), inner_top=-4.6, r=2.6, deep=1.5)
STRIP = (1.0, 57.7)
LIGHT = dict(at=(29.5, -61.7), r=1.55)
LETTERS_UP = 0.7                             # how far 16-BIT stands out of its plate

# ---- The control panel -------------------------------------------------------------------------------------------------
PANEL = dict(x=(-117.2, -50.5), y=(-96.0, -36.5), side=0.9)     # its top; its sides lean out by side times their height
PANEL_TOP = [(-97.5, 35.4), (-96.0, 36.15), (-92.0, 38.1), (-86.0, 40.2), (-76.0, 42.9), (-66.0, 45.1), (-55.0, 47.1), (-45.0, 48.8), (-36.5, 50.0)]
# Its wells: the rim (x, y) and how far in the floor's edge is at the left, right, front and back.
WELLS = dict(volume=dict(x=(-107.9, -93.3), y=(-90.0, -43.8), inside=(1.6, 0.5, 0.5, 2.0)),
             power=dict(x=(-83.4, -57.4), y=(-56.9, -44.0), inside=(1.6, 0.5, 0.5, 2.0)),
             reset=dict(x=(-82.9, -57.2), y=(-90.0, -77.1), inside=(2.8, 0.6, 0.5, 3.8)))
VOLUME = dict(x=(-106.0, -94.2), rear=-68.0, ridge=-76.5, front=-89.0, height=7.2)
POWER = dict(x=-68.0, half=8.8, y=(-55.7, -46.9), height=5.6, on=-4.2)         # its ridge's x at OFF; how far ON is
RESET = dict(x=(-79.6, -58.3), y=(-88.7, -81.9), up=0.3)

# ---- The rest ----------------------------------------------------------------------------------------------------------
VENT = dict(x=-91.0, y=(-16.6, 82.6), floor=46.8, foot=26.0, rib_x=-93.6, rib_foot=29.0, ribs=19, first=78.5, pitch=5.08, width=3.1)
PORTS = dict(x=(40.3, 100.0), z=(11.0, 23.3), deep=1.5, sockets=(53.2, 86.0), at=17.9)     # their recess; the sockets' middles
JACK = dict(at=(-88.0, 17.0), r=3.2, hole=1.9)
REAR = dict(x=(-123.0, -17.0), z=(8.6, 31.0), deep=0.7)
UNDER = 3.6                                  # the underside's height, on the feet
MARK = (103.3, 122.8, -97.6, -91.75)          # SEGA's mark on the shelf: left, right, front, back

CART = dict(y=32.9, seat=11.0, above=77.0)   # the cartridge's y, its foot's height when it is in, how far over that it appears


def along(points, t):
    """A height between points (each a place and its height), by a smooth curve through them."""
    k = min(max(bisect.bisect_right([p[0] for p in points], t) - 1, 0), len(points) - 2)
    (a, za), (b, zb) = points[k], points[k + 1]

    def slope(i):
        if 0 < i < len(points) - 1:
            return (points[i + 1][1] - points[i - 1][1]) / (points[i + 1][0] - points[i - 1][0])
        j = min(i, len(points) - 2)
        return (points[j + 1][1] - points[j][1]) / (points[j + 1][0] - points[j][0])
    h = b - a
    u = min(1.0, max(0.0, (t - a) / h))
    return ((1 + 2 * u) * (1 - u) ** 2 * za + u * (1 - u) ** 2 * h * slope(k) + u * u * (3 - 2 * u) * zb
            + u * u * (u - 1) * h * slope(k + 1))


def straight(points, t):
    k = min(max(bisect.bisect_right([p[0] for p in points], t) - 1, 0), len(points) - 2)
    (a, za), (b, zb) = points[k], points[k + 1]
    return za + (zb - za) * min(1.0, max(0.0, (t - a) / (b - a)))


def base_z(y):
    """The top's height at y with nothing standing on it."""
    if y >= SHOULDER[0]:
        if y > ROUND[0] + ROUND[2]:
            return straight([(ROUND[0] + ROUND[2], ROUND[1]), (BACK, SEAM[1])], y)
        if y > ROUND[0]:
            return ROUND[1] + math.sqrt(max(0.0, ROUND[2] ** 2 - (y - ROUND[0]) ** 2))
        return straight([(SHOULDER[0], NOSE[-1][1]), (SHOULDER[1], TOP)], y)
    return along(NOSE[1:], y)


def panel_z(y):
    return along(PANEL_TOP, y)


def wall_z(r, angle):
    """The platform's lip and wall at a radius, angle in radians from the back."""
    if r <= WALL[-1][0]:
        return straight(WALL, r)
    front, back = WALL_SLOPE
    t = max(0.0, math.cos(angle)) ** 2
    return WALL[-1][1] - (r - WALL[-1][0]) * (front + (back - front) * t)


def dome_z(x, y):
    top, edge = DOME
    h = top - edge
    big = (DISC ** 2 + h * h) / (2 * h)
    r2 = (x - CENTRE[0]) ** 2 + (y - CENTRE[1]) ** 2
    return top - big + math.sqrt(max(0.0, big * big - r2))


def ring_z(x, y):
    r = math.hypot(x - CENTRE[0], y - CENTRE[1])
    return straight([(RING[0], RING_Z[0]), (RING[1], RING_Z[1])], r)


def lettering(name):
    """One of the lettering's words: its loops, each a list of (x, y) in millimetres (a letter's holes included)."""
    with open(LETTERING, encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in loop.split())]
            for loop in path.replace("M", "").split("z") if loop.strip()]


# ---- The print ---------------------------------------------------------------------------------------------------------
ATLAS = 1024
REGIONS = dict(panel=(0, 0, 600, 536), strip=(0, 540, 590, 190), ports=(0, 734, 597, 123), rear=(0, 861, 848, 160),
               label=(604, 0, 420, 350), mark=(604, 354, 400, 120))
STRIP_VIEW = (0.0, 59.0, -68.0, -49.0)       # what the strip's region shows: x and y
SWATCHES = {name: (880 + 36 * (k % 4), 500 + 36 * (k // 4)) for k, name in enumerate(
    ("body", "gloss", "dark", "gold", "white", "steel", "cream", "lit", "unlit", "red", "cart", "pcb", "paper"))}
# A black part's swatch is its brightest: the light baked into the vertex colours takes it down to black.
COLOURS = dict(body="#7C7F86", gloss="#9EA3AC", dark="#070708", gold="#D9B45A", white="#E9E8E2", steel="#B9BBC0", cream="#E9E4D3",
               lit="#FF3A26", unlit="#5A1512", red="#D93A2E", cart="#1B1B1E", pcb="#B8924A", paper="#C9C9C4")

# ---- The control pad ---------------------------------------------------------------------------------------------------
PAD = dict(
    # Half its outline at the seam, from the middle of its top edge round to the middle of its inside; mirrored.
    outline=[(0.0, 48.2), (12.8, 47.5), (26.0, 45.2), (37.5, 42.0), (47.4, 38.4), (57.3, 33.7), (67.2, 27.5), (74.4, 20.5),
             (79.6, 11.8), (82.2, 3.0), (82.4, -5.0), (80.4, -14.0), (76.2, -24.5), (70.5, -33.3), (64.0, -40.3), (57.6, -45.4),
             (52.5, -47.7), (47.5, -48.3), (43.0, -47.7), (39.5, -45.6), (36.8, -42.0), (34.6, -38.0), (31.8, -33.6),
             (27.2, -29.2), (20.0, -25.4), (10.4, -23.3), (0.0, -22.6)],
    seam=7.0, high=27.0, edge=4.5, inside=13.0, round=27.0,       # its height: at the seam, its top, its edge, its inside's edge
    dpad=dict(at=(-42.2, 0.0), ring=24.3, well=19.4, hole=15.6, r=14.5, arm=6.2, z=26.2, lean=0.04),
    trigger=[(15.6, -8.0), (16.2, -2.0), (19.0, 2.8), (26.5, 10.2), (35.5, 14.7), (45.6, 17.0), (55.0, 16.9), (64.5, 14.2),
             (71.6, 8.2), (74.2, 0.4), (72.0, -5.5), (66.0, -8.6), (56.0, -10.6), (45.0, -15.4), (36.0, -20.7), (29.8, -22.9),
             (24.0, -22.9), (18.8, -19.8), (15.9, -14.2)],        # the glossy plate the three buttons are in
    abc=((28.6, -8.4), (44.1, 0.1), (60.6, 6.1)), button=(7.8, 8.7),
    start=((34.1, 22.7), 14.0, 4.0, 27.0), cable=(0.5, 47.6), at=(-35.0, -206.0, -13.0))    # where it lies, and its turn
PAD_ATLAS = (1024, 640)
PAD_REGIONS = dict(face=(0, 0, 1024, 604))
PAD_VIEW = (-84.0, 84.0, -50.0, 49.1)        # what `face` shows: x and y
PAD_SWATCHES = {name: (20 + 36 * k, 622) for k, name in enumerate(("body", "gloss", "dark", "white", "cable"))}
PAD_COLOURS = dict(body="#7C7F86", gloss="#9EA3AC", dark="#070708", white="#DEDDD6", cable="#26272A")


def pad_outline():
    half = PAD["outline"]
    return half[::-1] + [(-x, y) for x, y in half[1:-1]]        # anticlockwise, from the inside's middle


def pad_height(x, y, d):
    """The pad's face at a point d inside its outline: it rises from its edge, which is higher along its inside."""
    p = PAD
    along_ = min(1.0, max(0.0, (44.0 - abs(x)) / 18.0)) * min(1.0, max(0.0, (6.0 - y) / 22.0))
    edge = p["edge"] + (p["inside"] - p["edge"]) * along_ * along_ * (3 - 2 * along_)
    t = 1.0 - min(1.0, max(0.0, d) / p["round"])
    return p["seam"] + edge + (p["high"] - p["seam"] - edge) * (1.0 - t ** 2.6)


FPS = 30
LENGTH = 240                                 # 8 s

# ---- The light in it ---------------------------------------------------------------------------------------------------
# What a studio's lamps would leave on black plastic, seen from where the card is seen: soft on the satin parts, a sharp
# reflection of the softboxes on the glossy ones. Directions are the viewer's: x right, y up, z towards them. The console's
# vertex colours have it, and the print the same where it's printed, so that no edge shows round a printed part.
YAW, PITCH = -12.0, 45.0                     # how the Mega Drive's card is turned: its right end to the viewer, its top up
# Where each lamp is, how bright and how sharp: one over it all, one that catches the nose, the shoulder and the rounded edges,
# one the back's round, and two low ones the platform's wall and the right end.
LAMPS = (((-0.30, 0.90, 0.32), 0.050, 5.0), ((-0.05, 0.24, 0.97), 0.34, 42.0), ((0.0, 0.99, 0.12), 0.26, 44.0),
         ((-0.62, -0.05, 0.78), 0.13, 20.0), ((0.86, 0.30, 0.42), 0.07, 9.0))
BOXES = (((-0.52, 0.85, -0.06), 0.915, 0.46), ((0.46, 0.80, -0.38), 0.955, 0.40))   # where, the cosine of its edge, how bright
BLACK = dict(body=0.048, gloss=0.012)        # a black part's own colour, as a share of its swatch's


def unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def seen(n, yaw=YAW, pitch=PITCH):
    """A direction on the console as the viewer sees it, the card turned by yaw and pitch."""
    a, b = math.radians(yaw), math.radians(pitch)
    x, y = n[0] * math.cos(a) - n[1] * math.sin(a), n[0] * math.sin(a) + n[1] * math.cos(a)
    return x, y * math.sin(b) + n[2] * math.cos(b), n[2] * math.sin(b) - y * math.cos(b)


def sheen(tone, n, boxes=BOXES, lamps=LAMPS):
    """How bright a black part is where it faces n (the viewer's directions), as a share of its swatch's colour; lamps: what
    lights a satin one; boxes: what a glossy one reflects."""
    dot = lambda a, b: sum(p * q for p, q in zip(a, b))  # noqa: E731
    if tone == "body":
        return BLACK[tone] + sum(power * max(0.0, dot(n, unit(lamp))) ** sharp for lamp, power, sharp in lamps)
    bounce = (2 * n[2] * n[0], 2 * n[2] * n[1], 2 * n[2] * n[2] - 1.0)
    value = BLACK[tone]
    for way, wide, power in boxes:
        t = min(1.0, max(0.0, (dot(bounce, unit(way)) - wide) / 0.05))
        value += power * t * t * (3 - 2 * t)
    return value
