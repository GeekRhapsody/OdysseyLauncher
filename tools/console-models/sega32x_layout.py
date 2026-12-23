"""The Sega 32X card's measurements, shared by sega32x_print.py (which draws its printing) and sega32x.py (which builds it).
Plain Python: Blender's Python imports it too. The Mega Drive under it is mega_drive_layout.py's.

Millimetres: x from its middle (left to right), y towards the back, z up from its flat underside. (x, y) = 0 stands at PLACE on
the Mega Drive, whose slot's middle it is over.

The 32X is the European one, 212 mm wide. Eight pictures of it on its own had their cameras solved together with 25 landmarks and
its four mould lines, its two halves mirrored: Evan-Amos's four of a Genesis one (Wikimedia Commons, Sega-Genesis-32X-01 to 04,
from the front, the back and below; the same mould), two of a European one from the front, and two renders of BitBuilt's scan of
one. They agree to about half a millimetre. Three more of it plugged into a Mega Drive (from the front left, the
front and the back) had theirs solved from the console's known points: they give its place, and its size against the console.

- SEAM, WAVE, GLOSS and DISH are half of each mould line, from the front's middle round to the back's: the seam between its two
  halves; the wave, a ledge where the matt skirt ends and the hood rises behind it, low in the middle of the front; the edge of the
  glossy shield; and the edge of the satin dish round the slot. CORNERS: where along each its two corners start and end.
- The skirt bulges between the seam and the wave, the hood between the wave and the shield; the shield is all but flat.
- FLOOR: the dish's floor; OPENING, half of the hole in it, pointed at its ends and notched behind; FLAP, the two dust flaps that
  meet along its middle, a trough across them.
- COLLAR: the skirt under it that goes round the Mega Drive's dome, its edge cut to the dome's shape. PLUG goes into the slot.
  (The deep ring two of the photographs show round the plug is the spacer for a Mega Drive II: this console goes without.)
- VENTS: six slits over each end's shoulder, three long and three short. REAR: the sockets' plate at the back.
- BADGE: the European badge, a plate on the shield: u across, v up the shield's slope from its front edge.

The badge's lettering (LETTERS) was redrawn over the two European photographs, flattened; SEGA's mark is sega_logo.svg.

The print is ATLAS square; a region is (x, y, width, height) in pixels, a swatch a block's middle.
"""

import math

import mega_drive_layout as MD

PLACE = (29.5, 44.0, 65.0)

SEAM = [(0.0, -55.7, 15.0), (20.3, -55.0, 15.0), (40.6, -53.4, 15.0), (61.1, -50.8, 15.0), (76.6, -48.0, 15.0),
        (90.0, -44.3, 15.0), (98.4, -40.0, 15.0), (103.4, -34.6, 15.0), (105.4, -27.5, 15.0), (105.9, -18.4, 15.0),
        (106.1, -5.0, 15.0), (106.1, 10.3, 15.0), (106.0, 25.6, 15.0), (105.2, 39.0, 15.0), (102.8, 48.1, 15.0),
        (97.2, 54.8, 15.0), (88.7, 58.4, 15.0), (76.3, 60.7, 15.0), (55.9, 62.5, 15.0), (30.5, 63.3, 15.0), (0.0, 63.5, 15.0)]
WAVE = [(0.0, -44.9, 28.6), (8.6, -43.9, 28.5), (18.8, -40.6, 28.6), (29.2, -35.9, 29.7), (39.2, -30.6, 31.8),
        (51.3, -25.6, 34.3), (63.6, -20.9, 36.1), (76.0, -17.0, 36.9), (86.3, -14.4, 36.7), (93.6, -11.7, 36.2),
        (98.8, -7.6, 35.2), (101.8, -1.8, 34.1), (103.0, 6.4, 33.3), (103.3, 19.1, 32.8), (103.0, 30.3, 32.2),
        (101.3, 39.4, 31.5), (97.5, 47.0, 31.2), (91.3, 52.5, 31.2), (82.2, 55.7, 31.3), (66.8, 57.1, 31.4),
        (41.1, 57.9, 31.4), (0.0, 58.4, 31.5)]
GLOSS = [(0.0, -38.4, 41.6), (7.3, -37.4, 41.4), (16.5, -34.1, 41.3), (26.0, -29.5, 41.6), (35.8, -25.1, 42.2),
         (45.8, -20.1, 43.3), (56.0, -14.3, 44.8), (65.6, -7.0, 46.3), (74.1, -0.3, 47.4), (81.1, 6.3, 47.9),
         (85.8, 13.6, 47.3), (88.1, 21.5, 46.0), (88.2, 29.2, 44.8), (86.8, 36.8, 44.0), (82.5, 43.8, 43.9),
         (75.4, 47.3, 44.6), (63.2, 48.8, 45.7), (45.9, 49.7, 46.6), (25.5, 50.5, 47.1), (0.0, 50.9, 47.3)]
DISH = [(0.0, 2.2, 52.4), (20.1, 2.2, 52.2), (38.4, 2.4, 51.7), (52.6, 2.9, 51.1), (61.9, 4.4, 50.8), (68.4, 7.8, 50.6),
        (72.4, 12.9, 50.6), (74.3, 18.6, 50.6), (74.6, 24.6, 50.6), (73.4, 30.4, 50.6), (70.4, 35.4, 50.8), (66.0, 39.2, 51.4),
        (58.3, 41.3, 52.3), (45.1, 42.3, 53.3), (25.6, 42.8, 54.0), (0.0, 43.0, 54.1)]
FLOOR = [(0.0, 12.3, 49.9), (52.0, 12.3, 49.9), (57.2, 12.5, 49.9), (58.5, 13.6, 49.9), (58.9, 18.0, 50.2), (58.9, 26.5, 50.7),
         (58.5, 30.8, 51.0), (57.2, 31.8, 51.1), (52.0, 32.0, 51.1), (0.0, 32.0, 51.1)]
# Each line's points where its front corner starts and ends, and its back one.
CORNERS = dict(seam=(5, 9, 13, 17), wave=(8, 12, 14, 18), gloss=(7, 10, 12, 16), dish=(4, 7, 9, 12), floor=(1, 4, 5, 8))
UNDER = [(23.0, 0.0), (17.5, 0.5), (12.5, 2.0), (8.0, 4.5), (4.2, 7.8), (1.6, 11.4)]      # its foot's round: how far in, how high
ROOT = (68.3, -36.7, 46.9, 24.0)             # the collar's foot on the underside: half its width, its front, its back, its corners
COLLAR = dict(over=0.5, thick=2.2, least=0.6, most=11.0)     # how far its edge is off the dome, and how far down it goes at least

OPENING = [(0.0, 12.9), (30.0, 13.0), (38.0, 13.3), (45.0, 14.0), (50.5, 15.2), (54.8, 17.0), (58.2, 19.5), (58.2, 27.6), (50.6, 27.6),
           (50.3, 28.0), (50.3, 31.3), (0.0, 31.3)]
SHAFT, ROOM = 13.0, 5.5                      # the hole's foot, and how much wider it is under the floor
FLAP = dict(gap=0.9, middle=22.2, z=48.7, deep=3.2, trough=(33.4, 31.4), open=90.0)   # trough: half its length at its top, its foot

PLUG = dict(half=55.2, front=-14.9, back=1.9, ends=(49.0, -3.2), foot=-48.9, r=7.0, windows=((7.3, 33.7), (-36.5, -19.1)))
VENTS = dict(y=(16.7, 32.6), count=6, width=1.9, foot=(102.0, 31.6), top=((92.4, 43.8), (94.0, 41.9)), deep=2.4, lean=1.6)
REAR = dict(x=(-30.2, 30.2), z=(5.6, 31.0), y=58.3, wide=9.0)          # its plate; how wide the case's hollow is beside it
SOCKETS = (("A/V OUT", 17.1, 6.1), ("A/V IN", -3.1, 6.1), ("ADAPTOR", -19.7, 5.1))      # their x and radius, all at SOCKET_Z
SOCKET_Z = 22.8

# ---- The badge -----------------------------------------------------------------------------------------------------------
BADGE_VIEW = (-40.5, 40.5, 2.5, 39.5)        # what its region shows: u and v
OUTLINE = [(0.0, 37.3), (5.0, 37.2), (12.5, 36.4), (19.4, 35.4), (24.9, 34.3), (28.1, 33.0), (30.9, 31.2), (33.4, 28.5), (35.6, 25.0),
           (37.5, 21.0), (38.5, 17.9), (38.5, 17.2), (38.1, 16.8), (33.0, 14.6), (26.6, 12.0), (20.7, 9.6), (15.3, 7.7), (10.3, 6.3), (5.3, 5.3),
           (0.0, 4.9)]                       # half of it, from its top's middle round to its foot's
RIM = (1.2, 0.85)                            # its silver line's width, at the top and below
TAB = [(-14.4, 8.1), (-10.7, 15.1), (-9.7, 15.6), (10.7, 15.6), (11.7, 15.1), (15.4, 8.1)]
MARK = dict(at=(0.5, 10.4), height=6.2)      # SEGA in the tab


def outline(steps=4):
    """The badge's outline, clockwise from its top's middle, its curves smooth and its two tips kept."""
    tip = 10                                 # the point of OUTLINE where the plate's side ends
    half = [(u, v, 0.0) for u, v in OUTLINE]
    path = [spline(half[:tip + 1] + [half[tip]], k / steps)[:2] for k in range(tip * steps)] + OUTLINE[tip:13]
    foot = half[13:]
    path += [spline([half[12]] + foot, k / steps)[:2] for k in range(steps, len(foot) * steps)] + [OUTLINE[-1]]
    return path + [(-u, v) for u, v in path[-2:0:-1]]


def letters():
    """MEGA DRIVE and 32X: loops of (u, v), the middle of the two at u = 0. Each stroke is its own loop."""
    def loop(*points):                       # as read off the photograph, in its pixels: 22 to a millimetre, 986 the middle
        return [((x - 986) / 22, 40.6 - y / 22) for x, y in points]

    def bar(x0, y0, x1, y1):
        return loop((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    top, cut, low, foot = 239, 252, 257, 299                 # a line runs across the small word, under its tops
    out = [
        loop((570, 320), (772, 320), (800, 341), (800, 358), (570, 358)),
        loop((745, 371), (800, 371), (800, 455), (772, 480), (570, 480), (570, 437), (736, 437), (743, 430), (743, 413), (615, 413),
             (615, 386), (728, 386)),
        loop((825, 320), (1028, 320), (1056, 341), (1056, 358), (825, 358)),
        loop((1001, 371), (1056, 371), (1056, 394), (1031, 413), (906, 413), (881, 430), (881, 437), (1056, 437), (1056, 480), (825, 480),
             (825, 411), (851, 386), (985, 386)),
        loop((1072, 320), (1142, 320), (1202, 358), (1126, 358)), loop((1325, 320), (1395, 320), (1337, 358), (1263, 358)),
        loop((1150, 371), (1315, 371), (1276, 402), (1394, 480), (1300, 480), (1232, 432), (1167, 480), (1072, 480), (1194, 402))]
    for x0, x1 in ((570, 673), (698, 776), (789, 868), (883, 967), (996, 1082), (1096, 1187), (1322, 1402)):
        out.append(loop((x0, top), (x1 - 5, top), (x1, top + 5), (x1, cut), (x0, cut)))
    out += [bar(570, low, 673, 262), bar(570, low, 588, foot), bar(618, low, 636, foot), bar(655, low, 673, foot)]          # M
    for x in (698, 1322):                                                                                                    # E
        out += [bar(x, low, x + 17, foot), bar(x, 267, x + 78, 276), bar(x, 288, x + 79, foot)]
    out += [bar(789, low, 806, foot), bar(789, 288, 868, foot), bar(851, 271, 868, foot), bar(828, 271, 868, 280)]           # G
    out += [bar(883, low, 900, foot), bar(950, low, 967, foot), bar(883, 275, 967, 284)]                                     # A
    out += [bar(996, low, 1013, foot), bar(1065, low, 1082, foot), bar(996, 288, 1082, foot)]                                # D
    out += [bar(1096, low, 1113, foot), bar(1170, low, 1187, 281), bar(1096, 272, 1187, 281),
            loop((1140, 281), (1163, 281), (1190, foot), (1163, foot))]
    out += [bar(1199, top, 1214, 247), bar(1199, low, 1214, foot)]                                                           # I
    out += [loop((1218, top), (1240, top), (1247, cut), (1225, cut)), loop((1294, top), (1314, top), (1307, cut), (1287, cut)),
            loop((1228, low), (1249, low), (1268, 284), (1285, low), (1305, low), (1280, foot), (1255, foot))]               # V
    return out


# ---- The cartridge -------------------------------------------------------------------------------------------------------
# The 32X's own shell, from photographs of ones on their own and standing in it. z from its foot, y from its middle.
CART = dict(half=55.5, height=75.0, front=-7.4, back=7.4, ear=(47.5, 44.5), ears=(-4.2, 4.6), corner=5.0, label=(-36.2, 36.2, 21.8, 65.8),
            at=(0.0, 22.2), seat=22.8, above=58.0)      # ear: half the raised front's width at its top, its foot; seat, its foot's z

# ---- The print -----------------------------------------------------------------------------------------------------------
ATLAS = 1024
REGIONS = dict(badge=(0, 0, 1024, 468), label=(0, 472, 672, 408), rear=(0, 884, 330, 138))
SWATCHES = {name: (700 + 36 * (k % 8), 500 + 36 * (k // 8)) for k, name in enumerate(
    ("body", "gloss", "dark", "steel", "silver", "cart", "pcb"))}
COLOURS = dict(body=MD.COLOURS["body"], gloss=MD.COLOURS["gloss"], dark="#070708", steel="#6E7074", silver="#D9DADC", cart="#1B1B1E",
               pcb=MD.COLOURS["pcb"])

FPS = 30
LENGTH = 240                                 # 8 s

YAW, PITCH = -10.0, 40.0                     # how the card is turned: its right end to the viewer, its top up


# ---- Its shape -----------------------------------------------------------------------------------------------------------
STEPS = (26, 11, 5, 10, 13)                    # points between a mould line's front, corners and back


def spline(points, t):
    """A smooth curve through points, t from 0 to their count less one."""
    k = min(int(t), len(points) - 2)
    a, b, c, d = points[max(0, k - 1)], points[k], points[k + 1], points[min(len(points) - 1, k + 2)]
    if k == 0:                               # a mould line runs straight across its middle
        a = (-b[0] - (c[0] - b[0]), c[1], c[2])
    if k == len(points) - 2:
        d = (-b[0], b[1], b[2])
    lengths = [max(1e-6, math.dist(p, q)) ** 0.5 for p, q in ((a, b), (b, c), (c, d))]
    u = t - k
    out = []
    for i in range(3):
        m0 = ((b[i] - a[i]) / lengths[0] - (c[i] - a[i]) / (lengths[0] + lengths[1]) + (c[i] - b[i]) / lengths[1]) * lengths[1]
        m1 = ((c[i] - b[i]) / lengths[1] - (d[i] - b[i]) / (lengths[1] + lengths[2]) + (d[i] - c[i]) / lengths[2]) * lengths[1]
        out.append((2 * u ** 3 - 3 * u * u + 1) * b[i] + (u ** 3 - 2 * u * u + u) * m0 + (3 * u * u - 2 * u ** 3) * c[i]
                   + (u ** 3 - u * u) * m1)
    return tuple(out)


def mould_line(name):
    """Half a mould line's points, STEPS of them between its corners, so that the four lines' points answer to each other."""
    points = globals()[name.upper()]
    marks = (0, *CORNERS[name], len(points) - 1)
    out = []
    for a, b, count in zip(marks, marks[1:], STEPS):
        fine = [spline(points, a + (b - a) * k / 200) for k in range(201)]
        run = [0.0]
        for p, q in zip(fine, fine[1:]):
            run.append(run[-1] + math.dist(p, q))
        for k in range(count):
            want = run[-1] * k / count
            i = next(j for j in range(200) if run[j + 1] >= want)
            t = (want - run[i]) / max(1e-9, run[i + 1] - run[i])
            out.append(tuple(p + (q - p) * t for p, q in zip(fine[i], fine[i + 1])))
    return out + [points[-1]]


def dome(x, y):
    """How high the Mega Drive's platform is under a place on the 32X, in the 32X's heights."""
    mx, my = x + PLACE[0], y + PLACE[1]
    r = math.hypot(mx - MD.CENTRE[0], my - MD.CENTRE[1])
    if r < MD.DISC:
        return MD.dome_z(mx, my) - PLACE[2]
    if r < MD.RING[1]:
        return MD.ring_z(mx, my) - PLACE[2]
    return max(MD.wall_z(r, math.atan2(mx - MD.CENTRE[0], my - MD.CENTRE[1])), MD.base_z(my)) - PLACE[2]


def collar_z(x, y):
    c = COLLAR
    return max(-c["most"], min(-c["least"], dome(x, y) + c["over"]))
