"""The Gamate card's measurements and timing, shared by gamate_print.py (its printing), gamate_video.py (its display) and gamate.py (which
builds it). Plain Python: Blender's Python imports it too.

Bit Corporation's Gamate (1990), model G1002, the dark grey one with yellow keys. Its plan, its controls, its back and its card are off
1200 dpi flatbed scans of all six sides, both shells and a game card (archive.org, gamate-g-1002-console-front and
bit-corporation-gamate-brick-blaster-cartridge-front: measured, not traced). Such a scanner shrinks what stands off its glass across its lamp,
so the outline is from the two shells' rims, which lay on it: 166.2 x 96.7 mm, each side averaged with its mirror image (0.15 mm apart). The
depths are from four photographs (Nintendo Life's), their cameras solved with 34 to 43 points each (medians 0.4 to 0.8 pixels of 1000).

Millimetres, standing up: x from the middle, left to right; z up from the bottom edge; y back from the grips' face, so what stands out of it
has a negative y. Seen from the front unless it says otherwise.
"""

import math

# ---- The case --------------------------------------------------------------------------------------------------------------------
WIDTH, HEIGHT = 166.2, 96.7
JOINT = 13.4                                     # where the two shells meet: y
DEPTH, MID_DEPTH = 30.0, 27.0                    # the back: the grips' stands out behind the middle's
STEP = (41.5, 43.3)                              # between them, a slope: x
BAY = dict(x=28.4, z=71.5, y=16.4, roof=20.6)    # the card's, open at the top and the back: its foot, its floor, and how deep the slot under its foot is
# The right half of the grips' outline where the shells meet, from the foot up; behind the screen's section it only closes the shape.
HALF = [(0.0, 0.0), (21.3, 0.2), (36.9, 0.8), (STEP[0], 1.2), (STEP[1], 1.35), (54.8, 2.0), (62.5, 2.5), (66.8, 3.0), (70.3, 4.1), (73.2, 5.7), (75.3, 7.4), (77.0, 9.2),
        (78.5, 11.4), (79.8, 14.1), (80.6, 17.1), (81.3, 21.6), (82.4, 30.5), (83.0, 39.3), (83.1, 46.0), (83.0, 52.3), (82.5, 62.0), (81.6, 69.9), (80.4, 76.2), (79.4, 79.5),
        (78.1, 82.1), (76.2, 84.6), (73.9, 86.7), (71.1, 88.5), (67.7, 89.7), (63.6, 90.4), (54.1, 90.6), (STEP[1], 91.3), (STEP[0], 91.5), (BAY["x"], 92.0), (0.0, 92.0)]
FRONT = (11.0, 12.0)                             # the edge round the grips' face: how far in it starts to turn, and where the walls start
BACK = (1.2, 24.5, 6.0)                          # the walls' draught, where the back's edge starts to turn, how far in it ends


def grips():
    """The outline, anticlockwise from the foot's middle."""
    return HALF + [(-x, z) for x, z in HALF[-2:0:-1]]


def edge(steps=7):
    """The edge round the face: (inset, y), from the walls to the flat."""
    d, y = FRONT
    return [(d * (1 - math.cos(math.pi / 2 * k / steps)), y * (1 - math.sin(math.pi / 2 * k / steps))) for k in range(steps + 1)]


def back_edge(steps=4):
    d, y, end = BACK
    return [(d + (end - d) * (1 - math.cos(math.pi / 2 * k / steps)), y + (DEPTH - y) * math.sin(math.pi / 2 * k / steps)) for k in range(steps + 1)]


def back_y(x, y):
    """A place on the back's edge, brought forward where the back's middle is."""
    a, b = STEP
    t = min(1.0, max(0.0, (abs(x) - a) / (b - a)))
    full = MID_DEPTH + (DEPTH - MID_DEPTH) * t
    return y if y <= BACK[1] else BACK[1] + (y - BACK[1]) * (full - BACK[1]) / (DEPTH - BACK[1])


# ---- The screen's section, standing out of the face and over the top ------------------------------------------------------------
PROUD = 2.6
# From the joint to its flat: y, half its width, its top, its foot at the corners and in the middle (the foot bows down), the top corners' radius.
SECTION = [(JOINT, 41.2, 96.7, 14.6, 11.2, 3.6), (8.0, 40.2, 96.0, 14.6, 11.2, 3.6), (0.0, 37.9, 95.0, 14.6, 11.2, 3.4), (-1.0, 37.2, 94.7, 15.2, 12.0, 3.3),
           (-1.9, 36.2, 94.2, 16.1, 13.1, 3.0), (-2.45, 35.2, 93.5, 16.9, 14.1, 2.6), (-PROUD, 34.5, 92.9, 17.5, 14.8, 2.3)]
LEGS = [(JOINT, 41.2, 96.7), (BAY["y"], 41.0, 96.5), (23.6, 40.2, 95.8), (25.8, 39.4, 95.0), (26.7, 38.5, 94.2), (MID_DEPTH, 37.7, 93.4)]      # either side of the bay: y, its outer side, its top
LENS = dict(half=32.5, top=91.5, low=20.8, sag=2.8, r=1.1)                          # the black glass, its foot bowed
FRAME = dict(half=29.7, z=(28.8, 87.35), r=2.3, width=0.95, gaps=((-15.0, 14.4), (-17.0, 17.4)))       # the red line: its breaks at the top and the foot
WINDOW = dict(x=(-25.7, 26.0), z=(33.7, 83.0), down=2.2)
DOT_MATRIX = dict(x=(-13.1, 13.1), z=87.55, height=2.3)
NAME = dict(letters=((-16.1, -11.29), (-11.14, -6.15), (-6.02, 0.18), (0.02, 5.06), (5.96, 10.25), (10.20, 14.88)), z=(27.43, 30.83), registered=(16.05, 28.0, 0.8))      # GAMATE's letters', left to right


def section(half, top, low, sag, r, n=4):
    """The section's outline, anticlockwise from its foot's left corner: the foot an arc, the corners round."""
    foot = [(half * t, low - (low - sag) * (1 - t * t)) for t in (-0.94, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 0.94)]
    side = [(half * 0.985, low + 0.35), (half, low + 1.3)]
    crown = [(half - r + r * math.cos(math.pi / 2 * k / n), top - r + r * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
    return foot + side + crown + [(-x, z) for x, z in crown[::-1]] + [(-x, z) for x, z in side[::-1]]


def lens(grow=0.0):
    b = LENS
    half, top, r = b["half"] + grow, b["top"] + grow, b["r"]
    foot = [(half * t, b["low"] - grow - b["sag"] * (1 - t * t)) for t in (-0.97, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 0.97)]
    crown = [(half - r + r * math.cos(math.pi / 6 * k), top - r + r * math.sin(math.pi / 6 * k)) for k in range(4)]
    side = [(half * 0.994, b["low"] - grow + 0.25), (half, b["low"] - grow + 0.9)]
    return foot + side + crown + [(-x, z) for x, z in crown[::-1]] + [(-x, z) for x, z in side[::-1]]


# ---- The controls ----------------------------------------------------------------------------------------------------------------
DPAD = dict(at=(-56.0, 37.5), r=12.7, well=15.0, wall=13.3, arm=3.75, end=11.7)
AB = dict(a=(62.15, 43.1), b=(50.75, 31.95), r=4.5, up=1.7, band=6.75)
PILLS = dict(select=(49.3, 70.4), start=(63.35, 70.6), size=(7.0, 3.45), well=(12.5, 6.8), up=2.0, slant=45.5)
SPEAKER = dict(x=-64.9, z=78.9, pitch=(3.462, 3.446), cols=6, rows=7, r=1.05, blind=((0, 0), (5, 0), (0, 5), (5, 5), (0, 6), (1, 6), (4, 6), (5, 6)))      # the blind ones only dimples
WORDS = dict(SELECT=(48.45, 77.2, 10.3), START=(62.35, 77.2, 8.9), A=(56.1, 50.4, 2.3), B=(44.7, 38.9, 2.0))                                                 # moulded: their middles and widths

# The edges: where each part is, x along them and y.
SWITCH = dict(x=(44.8, 54.6), y=(12.6, 18.0), knob=(50.3, 54.3), travel=-5.0, label=(42.0, 56.5, 9.2))       # right is off
CONNECTOR = dict(x=(-61.7, -45.7), y=(12.9, 19.4), label=(-63.6, -42.6, 9.2))
CONTRAST = dict(half=9.75, y=(3.3, 13.1), slot=(6.0, 6.6, 9.2), word=4.9)
PHONES, DC = dict(x=43.6, y=13.9, r=3.0), dict(x=58.8, y=14.1, r=2.3)
VOLUME = dict(x=(-50.7, -37.7), y=(11.8, 14.3))

# The back, across it as seen from behind (-x).
DOORS = dict(x=(49.2, 80.5), z=(16.4, 75.2), open=(68.5, 46.0))
SCREWS = [(67.2, 81.8), (-67.2, 81.8), (32.6, 7.6), (-32.6, 7.6)]
SERIAL = (-12.6, 12.6, 50.5, 55.3)
PLATE = (-21.0, 21.0, 21.9, 41.0)

CARD = dict(size=(52.4, 85.5, 3.4), r=1.0, label=(24.8, 31.3, 75.3), band=68.6, board=(24.7, 3.4, 29.0), contacts=(8.5, 4.2))      # its foot's middle at its origin
SEAT = dict(y=16.6, z=95.6 - 85.5)

# ---- The textures ----------------------------------------------------------------------------------------------------------------
COLOURS = dict(case="#5C5E61", yellow="#FBEA20", orange="#F2682A", lens="#0E0D0C", red="#D8421F", lime="#A9D873", name="#EBDD22", dark="#121314", well="#55604A", card="#4E5154",
               gold="#C9A34C", brass="#B08A4A", knob="#2A2C2F", steel="#9A9A94")
ATLAS = 2048
VIEWS = dict(face=(-84.0, 84.0, -1.0, 97.5), back=(-84.0, 84.0, -1.0, 97.5), label=(-26.8, 26.8, -0.6, 86.2), notes=(-26.8, 26.8, -0.6, 86.2), top=(-42.5, 42.5, -3.5, 27.5))
REGIONS = dict(face=(8, 8, 1848, 1084), back=(8, 1100, 1260, 739), label=(1276, 1100, 350, 567), notes=(1634, 1100, 350, 567), top=(1276, 1676, 680, 248), wall=(8, 1936, 2032, 104))
SWATCHES = {name: (1900 + 64 * (k % 2), 40 + 64 * (k // 2)) for k, name in enumerate(COLOURS)}
WALL_Y = (8.0, 28.0)                             # how much of the walls' depth their region shows

LCD, SCALE = (160, 150), 3                       # its pixels, and the video's to each
VIDEO = (528, 504)                               # the whole window: the picture, and the clear glass round it
LCD_AT = (24, 30)
# A running display's four shades, lightest first, the glass round its picture, and switched off: after Nintendo Life's photographs, the ink a little
# darker than they show it.
SHADES = ("#7BA47F", "#68897A", "#566E70", "#434F58")
MARGIN, LCD_OFF = "#97B354", "#8CA654"


def perimeter(outline):
    """How far along a closed outline each corner is, and the way all round."""
    s = [0.0]
    for p, q in zip(outline, outline[1:] + outline[:1]):
        s.append(s[-1] + math.dist(p, q))
    return s[:-1], s[-1]


def along(x, top):
    """How far along the grips' wall the place at x is, on the top or the foot."""
    outline = grips()
    s, _ = perimeter(outline)
    for k, ((x0, z0), (x1, z1)) in enumerate(zip(outline, outline[1:] + outline[:1])):
        if min(x0, x1) <= x <= max(x0, x1) and x0 != x1 and ((z0 + z1) / 2 > HEIGHT / 2) == top:
            return s[k] + math.dist((x0, z0), (x1, z1)) * (x - x0) / (x1 - x0)
    raise ValueError("no such place on the wall")


# ---- The pose, and the focused clip, which the video follows ---------------------------------------------------------------------
YAW, PITCH = -27.0, 13.0                          # its right end towards the viewer, seen a little from above
LEVEL = 1.0                                       # how much of supervision_layout.plastic's light its own dark plastic takes
SLOPES = 1.0                                      # the least light on the section's narrow slopes
FPS, LENGTH = 30, 300
APPEARS, TURNS, DROPS, SEATED = 4, (24, 32), 41, 50                # TURNS: the card goes up, and back over the top
SLIDES, ON, TITLE, START = 52, 57, 97, 114
CUT, OFF, RISES, GONE = 258, 262, 268, 284        # the switch slid back, and the card taken out
SHOTS = dict(a=(128, 142, 160, 176, 206, 224, 244), b=(150, 190, 234))
STEPS = [(124, -1, 0), (138, 1, 0), (154, 1, 0), (170, -1, 0), (184, -1, 0), (200, 0, 1), (216, 1, 0), (230, 0, -1), (240, -1, 0)]      # the D-pad: when, and which way (x, up)
