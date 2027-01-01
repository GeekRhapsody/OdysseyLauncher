"""The Game Master card's measurements and timing, shared by gmaster_print.py (its printing), gmaster_video.py (its display) and gmaster.py
(which builds it). Plain Python: Blender's Python imports it too.

Hartung's Game Master (1990), slate grey under a glossy black band, with its name on the silver panel. Its plan, its controls and its edges are
off 1200 dpi flatbed scans of all six sides and both shells (archive.org, hartung-game-master-console-with-board: measured, not traced). Such a
scanner shrinks what stands off its glass across its lamp, so the outline is from the two shells' rims, which lay on it: 170.2 x 97.4 mm, each
side averaged with its mirror image (0.1 mm apart); across the face x is from one scan and z from the other, whose lamps stood at right angles.
The depths are from six studio photographs of another one (an eBay seller's), their cameras solved with 11 to 16 points each (medians 0.4 to 1.3
pixels of 1500), and agree with the scans of its edges to about a millimetre.

Millimetres, standing up: x from the middle, left to right; z up from the foot; y back from the face, so what stands out of it has a negative
y. Seen from the front unless it says otherwise.
"""

import math

# ---- The case --------------------------------------------------------------------------------------------------------------------
JOINT = 11.8                                     # where the two shells meet: y
DEPTH, MID_DEPTH = 32.5, 26.2                    # the back: the battery lobes stand out behind its middle
STEP = (32.5, 39.3)                              # between them, a slope: x
BAY = dict(x=28.8, z=50.2, y=15.4, mouth=24.1)   # the cartridge's, open at the top and the back: its foot, its floor, and its narrower mouth
LIP = [(24.1, 51.1), (24.1, 79.0), (25.0, 81.1), (27.1, 82.0), (28.8, 82.0)]                                    # the mouth's edge, up to where it widens
# The right half of the outline where the shells meet, from the foot up: the back's steps and the bay have corners of their own in it.
HALF = [(0.0, 0.0), (12.0, 0.1), (24.0, 0.3), (STEP[0], 0.65), (STEP[1], 0.9), (48.0, 1.35), (60.0, 2.2), (68.8, 3.0), (73.2, 3.8), (76.5, 5.3), (79.2, 7.4), (81.6, 9.8),
        (83.5, 12.3), (84.5, 15.2), (84.95, 18.4), (85.1, 22.0), (85.1, 34.0), (84.9, 43.0), (84.5, 52.0), (83.9, 60.0), (83.1, 69.0), (82.2, 76.0), (81.4, 83.0), (80.7, 88.5),
        (80.1, 90.7), (79.0, 92.5), (77.3, 93.7), (75.3, 94.2), (70.0, 94.75), (60.0, 95.45), (STEP[1], 96.6), (STEP[0], 96.9), (BAY["x"], 97.05), (14.0, 97.32), (0.0, 97.4)]
SHOULDER = dict(at=(74.6, 88.0), x=75.0, z=88.4) # the top corners, too tight for the edges round them: what's above z and beyond x closes on a point
FRONT = (6.0, 7.0)                               # the edge round the face: how far in it ends, and where the walls start
BACK = (1.0, 26.0, 5.5)                          # the walls' draught, where the back's edge starts to turn, how far in it ends

# The two creases, from where each fades out to the foot: below them the face steps back, more the nearer the middle.
CREASES = dict(left=[(-76.0, 40.0), (-70.5, 38.1), (-65.0, 36.1), (-60.5, 34.5), (-56.5, 32.7), (-53.0, 30.3), (-50.2, 27.3), (-47.9, 23.6), (-46.0, 19.2), (-44.3, 13.9), (-42.9, 9.3)],
               right=[(76.0, 38.5), (71.3, 34.7), (63.0, 27.7), (54.6, 20.6), (46.5, 13.6), (41.5, 9.3)])
CREASE_FOOT = dict(left=(-41.5, -42.3), right=(33.1, 37.5))       # where each crosses the edge round the face: x at the wall and at the face
STEP_BACK = 2.4


def bulge(x):
    """How far the face stands out at x: it is a little convex across."""
    return 1.2 * max(0.0, 1 - (x / 80.0) ** 2)


def sunk(x):
    """How far back a wing steps below its crease: not at all where the crease starts, which is only printed."""
    return STEP_BACK * min(1.0, max(0.0, (69.0 - abs(x)) / 24.0))


def outline():
    """The case's outline, anticlockwise from the foot's middle, and which of its corners are the creases' (the raised side's and the sunk
    side's, 1 mm apart)."""
    points = HALF + [(-x, z) for x, z in HALF[-2:0:-1]]
    marks = {}
    for name, (x, _) in CREASE_FOOT.items():
        way = 1 if x > 0 else -1
        k = next(i for i, (p, q) in enumerate(zip(points, points[1:] + points[:1])) if max(p[1], q[1]) < 5.0 and min(p[0], q[0]) < x < max(p[0], q[0]))
        (x0, z0), (x1, z1) = points[k], points[(k + 1) % len(points)]
        pair = [(x + way * s, z0 + (z1 - z0) * (x + way * s - x0) / (x1 - x0)) for s in (-0.5, 0.5)]
        points[k + 1:k + 1] = pair if way > 0 else pair[::-1]
        marks[name] = pair
    return points, {name: [points.index(p) for p in pair] for name, pair in marks.items()}


def edge(steps=7):
    """The edge round the face: (inset, how much of the way from the face to the walls), from the walls in."""
    return [(FRONT[0] * (1 - math.cos(math.pi / 2 * k / steps)), 1 - math.sin(math.pi / 2 * k / steps)) for k in range(steps + 1)]


def back_edge(steps=4):
    d, y, end = BACK
    return [(d + (end - d) * (1 - math.cos(math.pi / 2 * k / steps)), y + (DEPTH - y) * math.sin(math.pi / 2 * k / steps)) for k in range(steps + 1)]


def back_y(x, y):
    """A place on the back's edge, brought forward where the back's middle is."""
    a, b = STEP
    full = MID_DEPTH + (DEPTH - MID_DEPTH) * min(1.0, max(0.0, (abs(x) - a) / (b - a)))
    return y if y <= BACK[1] else BACK[1] + (y - BACK[1]) * (full - BACK[1]) / (DEPTH - BACK[1])


# ---- The black band, and the silver panel in it ---------------------------------------------------------------------------------
# Its outline, anticlockwise from its foot's left: the right arm, the top edge, the left arm.
BAND = [(-34.0, 14.6), (0.0, 14.5), (34.0, 14.6), (38.2, 15.9), (41.7, 18.4), (44.0, 21.9), (44.9, 26.0), (44.9, 50.0), (44.9, 80.6), (45.5, 82.9), (47.2, 84.7), (49.6, 85.5),
        (56.0, 85.6), (63.6, 85.5), (66.1, 86.2), (67.7, 87.8), (68.3, 90.0), (68.2, 94.9), (60.0, 95.55), (STEP[1], 96.7), (20.0, 97.3), (0.0, 97.5), (-20.0, 97.3),
        (-STEP[1], 96.7), (-60.0, 95.55), (-70.0, 94.85), (-75.3, 94.3), (-77.4, 93.8), (-79.1, 92.6), (-80.2, 90.8), (-80.8, 88.5), (-81.3, 84.8), (-75.0, 85.3), (-66.6, 85.3),
        (-63.7, 84.6), (-61.5, 83.0), (-60.0, 80.6), (-58.9, 77.6), (-55.0, 64.0), (-51.0, 49.6), (-47.5, 35.0), (-45.4, 25.8), (-43.8, 21.1), (-41.3, 17.6), (-38.2, 15.5)]
SHARP = ((68.2, 94.9), (-81.3, 84.8))             # its corners that stay sharp; the others are rounded off a little by band_outline()
LEVEL_TOP = 84.0                                 # above this it stands at the case's edge: its back is there, behind the face
VISOR_Y = 7.3
PROUD, TIPS = 4.6, 2.9                           # how far its middle stands out of the face, and its two tips
ROUND = [(0.0, 1.9), (0.25, 1.05), (0.8, 0.4), (1.5, 0.08), (2.1, 0.0)]                                         # its edge: how far in, and how far down
PANEL = dict(x=(-37.8, 38.1), z=(19.7, 89.8), r=6.4)
WINDOW = dict(x=(-18.25, 21.85), z=(32.6, 75.3), down=1.7)
LINES = [dict(x=(-28.13, 29.89), z=(26.2, 82.85), r=1.0, width=1.0, gap=(-25.2, 26.85)), dict(x=(-29.42, 31.31), z=(24.95, 84.1), r=1.9, width=0.5, gap=(-25.0, 27.0))]


def band_outline():
    """The band's outline, each corner but the sharp ones cut in two."""
    out = []
    for p, q, r in zip(BAND[-1:] + BAND[:-1], BAND, BAND[1:] + BAND[:1]):
        out += [q] if q in SHARP else [tuple(a + (b - a) * min(0.25, 1.2 / math.dist(q, o)) for a, b in zip(q, o)) for o in (p, r)]
    return out


def band_y(x):
    """The band's top: level as wide as the panel, then falling away to its tips."""
    return -(TIPS + (PROUD - TIPS) * (1 - min(1.0, max(0.0, (abs(x) - 40.0) / 41.0)) ** 1.6))


# GAME MASTER in its even strokes, each a line of middles and a width: the black is 0.31 mm more all round. x and z from the panel's own.
def _arc(x, z, r, a0, a1, n=24):
    return [(x + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), z + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def _arch(x0, x1, top, foot):
    r = (x1 - x0) / 2
    return [(x0, foot)] + _arc((x0 + x1) / 2, top - r, r, 180, 0) + [(x1, foot)]


def _e(x0, x1):
    return [([(x0 + 0.57, 28.55), (x0 + 0.57, 24.8)], 1.14), ([(x0, 28.62), (x1, 28.62)], 0.7), ([(x0 + 0.5, 26.47), (x1, 26.47)], 0.76), ([(x0 + 0.57, 24.34), (x1, 24.34)], 0.72),
            (_arc(x0 + 1.05, 25.03, 0.69, 180, 270, 8), 0.72)]


LETTERS = ([(_arc(-20.84, 26.55, 2.1, 39, 352, 40), 1.0), ([(-21.05, 26.41), (-18.45, 26.41)], 0.66), (_arch(-16.66, -14.35, 28.62, 24.0), 0.92), ([(-16.6, 25.98), (-14.4, 25.98)], 0.8)]
           + [(_arch(-12.37, -10.04, 28.62, 24.0), 0.92), (_arch(-10.04, -7.7, 28.62, 24.0), 0.92)] + _e(-6.16, -3.65)
           + [(_arch(-0.8, 1.45, 28.62, 24.05), 0.8), (_arch(1.45, 3.67, 28.62, 24.05), 0.8), (_arch(5.75, 8.08, 28.62, 24.05), 0.9), ([(5.8, 25.9), (8.05, 25.9)], 0.76)]
           + [([(9.69, 24.28), (10.25, 24.38), (10.72, 24.75), (11.08, 25.35), (11.35, 26.2), (11.6, 27.15), (11.95, 27.95), (12.4, 28.45), (12.95, 28.66)], 0.82)]
           + [([(14.09, 28.62), (16.53, 28.62)], 0.72), ([(15.32, 28.6), (15.32, 24.05)], 0.87)] + _e(17.6, 19.94)
           + [(_arc(23.07, 27.16, 1.38, 0, 360, 40), 0.95), ([(21.65, 27.3), (21.65, 24.05)], 0.8), ([(22.9, 25.9), (24.45, 24.45)], 0.9)])
OUTLINED = 0.31

# ---- The controls ----------------------------------------------------------------------------------------------------------------
DPAD = dict(at=(-64.35, 22.9), arm=9.95, half=3.4, turn=-19.1, top=-2.9, dish=2.6)                              # turn: anticlockwise
AB = dict(a=(54.6, 20.6), b=(71.3, 30.6), r=5.6, side=1.3, top=4.9)                                            # top: how far each stands out where it is
PINS = dict(start=(56.4, 54.9), select=(68.1, 59.8), r=2.1, top=3.1)
SPEAKER = dict(x=-61.0, pitch=3.88, rows=((72.0, 4), (67.9, 5), (63.9, 5), (59.8, 4)), r=0.95)                 # each row's holes, from the right
WORDS = dict(START=(57.25, 59.5, 8.9, 2.1), SELECT=(69.7, 64.3, 10.9, 2.15), A=(48.05, 28.2, 2.05, 2.3), B=(64.9, 37.9, 1.8, 2.3))      # their middles, width and height


def face_y(x, z):
    """The face at a place, its wings sunk below their creases."""
    name = "left" if x < 0 else "right"
    line = CREASES[name] + [(CREASE_FOOT[name][1], FRONT[0])]
    below = abs(x) >= abs(line[0][0]) or any(min(x0, x1) <= x <= max(x0, x1) and z < z0 + (z1 - z0) * (x - x0) / (x1 - x0) for (x0, z0), (x1, z1) in zip(line, line[1:]))
    return -bulge(x) + (sunk(x) if below else 0.0)


# The edges: where each part is, x along them and y.
CONTRAST, VOLUME = (dict(x=x, y=(11.4, 16.2), word=word, at=(mid, 18.3), wide=wide) for x, word, mid, wide in (((-40.9, -27.9), "CONTRAST", -34.2, 13.7), ((28.5, 41.4), "VOLUME", 35.0, 10.5)))
DC = dict(x=(-14.1, -5.2), y=(11.6, 21.8), pin=(-9.7, 17.6), word=(-13.2, 24.2, 6.9))
PHONES = dict(at=(9.9, 13.6), r=3.0, well=4.8, word=(9.1, 21.7, 16.2))
POWER = dict(x=(40.7, 47.6), y=(11.5, 15.4), knob=3.3, off=45.9, travel=-3.5)                                  # right is off

# The back, across it as seen from behind (-x).
DOOR = dict(x=(37.4, 74.8), z=(16.8, 80.6))
SCREWS = [(69.0, 86.8), (-68.7, 87.1), (68.5, 9.8), (-47.0, 10.1)]
PLATE = (-15.2, 15.2, 17.8, 32.6)

CART = dict(size=(56.8, 8.6, 45.6), r=1.4, label=(23.4, 6.1, 37.4), board=(25.6, 1.6, 8.3), pins=20)            # its foot's middle at its origin, the board below it
SEAT = dict(y=15.7, z=50.6)

# ---- The textures ----------------------------------------------------------------------------------------------------------------
COLOURS = dict(case="#6B7679", band="#1D1D1E", panel="#D2D3D6", red="#CB4A33", ink="#1F2324", button="#B4BABA", white="#E9ECEC", dark="#121414", well="#83888A", cart="#26292B",
               gold="#B99A55", board="#8A7B4E", knob="#BFC3C3", steel="#B9B9B0", plate="#BFC3BF", wheel="#1B1C1D")
ATLAS = 2048
VIEWS = dict(face=(-86.0, 86.0, -0.5, 98.5), back=(-86.0, 86.0, -0.5, 98.5), label=(-28.6, 28.6, -9.0, 46.2), foot=(-49.0, 49.0, -27.0, -6.5), top=(28.8, 60.0, 6.5, 26.5))
REGIONS = dict(face=(8, 8, 1806, 1040), back=(8, 1056, 1204, 693), label=(1220, 1056, 458, 442), foot=(8, 1757, 1012, 212), top=(1030, 1757, 364, 233), wall=(1404, 1757, 600, 126))
SWATCHES = {name: (1856 + 64 * (k % 3), 40 + 64 * (k // 3)) for k, name in enumerate(COLOURS)}
WALL_Y = (6.5, 27.5)                             # how much of the walls' depth their region shows

LCD, SCALE = 64, 6                               # its dots each way, and the video's pixels to each
VIDEO = (420, 416)                               # the whole window: the dots, and the clear glass round them
LCD_AT = (18, 16)
# A running display's ground and its dots, and switched off: after an owner's video of a grey one (levelled by its silver panel), with less blue
# than it shows, as the launcher's light puts that back.
GROUND, INK, LCD_OFF = "#7C8D74", "#384840", "#738369"


def perimeter(points):
    """How far along a closed outline each corner is, and the way all round."""
    s = [0.0]
    for p, q in zip(points, points[1:] + points[:1]):
        s.append(s[-1] + math.dist(p, q))
    return s[:-1], s[-1]


# ---- The pose, and the focused clip, which the video follows ---------------------------------------------------------------------
YAW, PITCH = -25.0, 18.0                         # its right end towards the viewer, seen a little from above
LEVEL = 1.1                                      # how much of supervision_layout.plastic's light its plastic takes
FPS, LENGTH = 30, 300
APPEARS, TURNS, DROPS, SEATED = 4, (24, 32), 41, 50                # TURNS: the cartridge goes up, and back over the top
SLIDES, ON, TITLE, PROMPT, START = 52, 57, 62, 96, 116             # TITLE: it starts to slide in
CUT, OFF, RISES, GONE = 258, 262, 268, 284       # the switch slid back, and the cartridge taken out
SHOTS = dict(a=(124, 150, 178, 206, 232), b=(142, 198))            # A drives, B brakes
STEPS = [(134, -1), (152, 1), (166, 1), (184, -1), (200, -1), (216, 1), (238, 1)]                               # the D-pad: when, and which way
