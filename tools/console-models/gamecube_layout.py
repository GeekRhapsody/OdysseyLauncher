"""The GameCube card's measurements, shared by gamecube_print.py (which draws its printing), gamecube.py and
gamecube_pad.py (which build it). Plain Python: Blender's Python imports it too.

The Nintendo GameCube (2001) in indigo, DOL-001, 150 mm wide, 162 deep without its handle (195 with it) and 112 high on
its feet; its controller (DOL-003, 138 wide) in front of it, plugged into the first port; an 80 mm disc with a made-up
game, Odyssey, going under its lid. Millimetres: x from its middle (left to right), y back from its front face, z up
from the table.

Measured from photographs. One adjustment solved the cameras of Evan-Amos's five corner views (one with the lid open)
and one from below on Wikimedia Commons, and two photographs from straight above (The Video Game Critic's and PCMag's),
together with the landmarks they share, to within 0.6 to 1 pixel a corner view (0.15 mm), scaled by the 150 mm width.
The plan was then read off the photographs flattened onto the top, heights and depths off pairs of them, the back off a
square-on photograph of it, the well and the lid's swing off two photographs of it open. The height without the feet
comes out at 110 mm and the depth at 162, Nintendo's own figures (110 and 161).

The console: a cube with crisp edges (EDGE, CORNER), its upper shell leaning in a little up to the top (LEAN), a seam
round it (SEAM). The lid (LID) is most of the top: straight sides, cut round the three buttons (BUTTONS), its front edge
bowed over the lens that lights orange (LENS), and it reaches the back edge; its black window (WINDOW) is behind the
middle of the disc under it (SPINDLE). It swings about a pin low at its back (LID's hinge), 49.5 degrees. The grey
panel (PANEL) stands on the seam and bulges forwards, most at half its height (panel_y): the four ports (PORTS) are round
bores in it, the memory card slots (SLOTS) shut by flaps. Each side has a grid of square vents (VENTS) over a crescent
shelf (SHELF). The back is a frame standing out of the cube (FRAME), widest at the seam, round a door (DOOR) with the
connectors in a recess (RECESS); the handle (HANDLE) is half a ring out of it, level, near the top.

The controller (PAD), its frame's origin near its middle, y away from the player, lying on its grips and the bulge
under its back; from a photograph of its top, sides and underside square on (Commons, "Gamecube-controller-breakdown"),
scaled by one of it beside the console (its camera solved from the console).

Two textures: `print` (REGIONS: the console from above, its back, the front panel, the drive under the lid, the lid's
stickers, swatches) and `media` (MEDIA: the controller from above, the lid's window, the disc). A region is (x, y, width,
height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH = 150.4, 154.4       # the cube, without the back's frame
BASE, TOP = 2.0, 112.4            # its underside, on its feet, and its top
EDGE, CORNER = 2.0, 2.6           # its top edge's rounding, and its corners' in the plan
SEAM = 27.1                       # the middle of the groove between the two shells
LEAN = 0.9                        # how far the upper shell's sides lean in by its top

LID = dict(half=57.0, front=17.3, bow=198.6, notch=11.1, gap=1.15, back=153.6, thick=2.6, hinge=(146.5, 99.8), open=-49.5,
           tab=(40.0, 105.6))     # its back's tab: half its width, how low it hangs
BUTTONS = dict(power=(-57.9, 116.4), reset=(-57.9, 22.7), open=(57.9, 22.7), r=8.45, hole=8.95)
WINDOW = dict(at=(0.0, 76.9), r=39.4)
LOGO = dict(nintendo=(-17.2, 17.8, 77.8, 80.7), gamecube=(-18.0, 18.6, 73.0, 76.9))    # left, right, front, back
BADGE = dict(at=(34.3, 141.2), size=(29.6, 7.0))
LENS = dict(half=17.0, front=12.4)

# Under the lid: the drive's deck, the floor round it, the ridge round that, the trench outside it, which the lid's skirt
# reaches down into, and the spindle.
SPINDLE = (0.0, 69.9)
WELL = dict(trench=95.6, ridge=102.4, wide=1.5, floor=98.2, deck=99.5, spindle=104.9, skirt=(3.6, 1.6, 97.0))
FLOOR = [(0.0, 21.8), (20.0, 26.0), (38.0, 37.5), (52.0, 54.5), (55.0, 64.0), (55.0, 90.0), (50.0, 99.0), (39.0, 103.5),
         (34.0, 110.0), (34.5, 128.0), (32.0, 138.0), (24.0, 142.5), (0.0, 143.6)]     # the floor's right half
DECK = dict(r=41.5, half=31.4, back=126.6, shoulder=118.0, ear=(28.5, 84.0, 21.5))      # the ear: its middle and radius

PANEL = dict(half=57.8, z=(27.6, 87.6), top=57.0, out=5.25, r=125.0, round=1.3)
PORTS = dict(x=(-42.5, -14.2, 14.2, 42.5), z=67.0, r=8.4, rim=9.3, depth=5.0, hole=6.1, dots=80.7)
SLOTS = dict(x=(-28.3, 28.3), half=17.2, z=(38.6, 45.2), text=33.0)
FEET = dict(x=(46.7, 53.9), top=6.6, y=(-1.2, 9.0), back=(32.0, 50.0, 147.0, 150.0))   # the back's: ridges, under it

VENTS = dict(y=(52.6, 106.2), z=(35.8, 90.5), count=8, hole=5.95, depth=4.6)
SHELF = dict(y=(52.4, 106.4), out=3.9, top=(32.3, 30.4), low=27.3)       # its top at the wall and at its edge
DOORS = [((29.5, 55.0), (28.5, 56.0), 22.8), ((86.0, 102.8), (85.2, 103.7), 22.8)]     # right: top y, bottom y, top z
HATCH = dict(y=50.6, r=10.6)                                                           # left: half a circle

# The back. FRAME: half its width at each height; and its face's y at each height (the door's too).
FRAME = [(7.4, 68.4), (10.0, 69.4), (27.6, 70.6), (97.0, 66.8), (100.7, 65.2)]
FACE = [(7.4, 158.6), (9.4, 160.4), (12.5, 161.5), (27.6, 161.9), (96.0, 158.0), (99.4, 157.4), (100.7, 156.2)]
DOOR = [(58.6, 97.0), (63.9, 27.6), (63.1, 12.8)]          # its right edge, down
RECESS = dict(half=50.4, z=(14.9, 52.1), floor=155.0)
LEDGE = dict(half=42.2, z=99.5)
HINGES = dict(x=(41.2, 57.8), r=8.6)
CONNECTORS = dict(digital=(3.3, 39.7, 23.6, 9.2), analog=(-30.2, 40.6, 23.2, 11.8), power=(-48.9, 60.6, 14.6, 11.0),
                  slots=(15.6, -42.2, 10, 3.5, 17.8, 29.2))      # each middle (x, z), size; the slots' first and last
HANDLE = dict(y=125.0, turn=25.0, section=[(61.0, 72.4), (59.7, 95.2), (60.5, 96.0), (67.7, 96.0), (68.7, 95.0),
                                           (69.9, 75.0), (68.6, 71.6), (62.0, 71.6)])       # (radius, z)

DISC = dict(r=40.0, hole=7.6, thickness=1.2, away=(0.0, -72.0, 84.0), tip=14.0)

# The controller. The plate's right half, from its back's middle round to its front's; the lobe's edge on it, over the
# lower bridge between the two lobes; heights: the lobes', the bridge's (front, back), the underside's (front, back), and
# the seam's round its side.
PAD_PLATE = [(0.0, 51.9), (15.0, 50.9), (29.0, 48.0), (40.0, 44.4), (47.5, 41.5), (56.0, 37.6), (62.5, 31.0),
             (66.0, 22.5), (66.4, 13.5), (64.2, 4.5), (58.5, -4.5), (50.5, -9.6), (44.0, -12.2), (41.0, -15.5),
             (39.6, -20.0), (36.0, -25.2), (30.0, -29.2), (23.0, -30.6), (16.0, -29.0), (9.8, -24.8), (6.2, -18.6),
             (5.2, -12.0), (6.8, -6.0), (10.6, -0.8), (13.8, 3.2), (15.4, 6.3), (8.0, 7.4), (0.0, 7.8)]
PAD_LOBE = [(45.0, 42.0), (37.0, 41.7), (29.0, 39.0), (22.4, 33.0), (18.4, 25.0), (16.8, 16.0), (16.4, 10.0), (15.9, 7.2)]
PAD = dict(lobe=55.6, bridge=(52.6, 50.0), under=(36.0, 42.0), split=43.8,
           # the grips: at each y, the outer and the inner side's x, the top's and the bottom's z
           grip=[(36.0, 57.0, 34.0, 50.0, 18.0), (27.0, 61.0, 30.0, 52.0, 15.6), (17.0, 64.0, 33.0, 52.5, 14.0),
                 (10.6, 65.4, 36.0, 52.5, 13.4), (3.1, 66.6, 39.5, 53.0, 10.6), (-4.4, 67.4, 41.3, 52.6, 6.4),
                 (-11.9, 68.0, 43.0, 51.2, 3.1), (-19.4, 68.4, 45.0, 49.0, 1.1), (-26.9, 68.2, 47.0, 46.0, 0.0),
                 (-34.4, 67.2, 48.4, 42.5, 0.4), (-38.1, 66.7, 49.0, 40.1, 1.6), (-41.9, 65.8, 49.8, 37.2, 2.8),
                 (-45.6, 65.0, 50.7, 33.6, 4.8), (-47.5, 64.4, 51.3, 31.2, 6.2), (-49.5, 63.1, 52.9, 27.9, 8.8),
                 (-50.8, 61.8, 54.4, 25.0, 11.0), (-51.6, 60.4, 55.8, 22.2, 13.6)],
           seam=[(-51.6, 18.0), (-42.0, 21.5), (-20.0, 27.5), (0.0, 34.0), (20.0, 40.0), (36.0, 43.0)],
           # the bulge under its back: at each x, the back's and the front's y, the top's and the bottom's z
           bulge=[(0.0, 51.6, 8.6, 49.5, 0.0), (12.0, 51.0, 8.2, 49.5, 0.5), (22.0, 49.2, 7.4, 50.0, 3.6),
                  (32.0, 46.4, 6.5, 50.5, 8.6), (42.0, 42.2, 4.4, 51.0, 13.0), (52.0, 36.6, 2.4, 51.0, 15.4),
                  (59.0, 30.0, 2.6, 49.0, 19.0), (63.4, 22.0, 6.0, 44.0, 26.0)],
           trigger=[(57.2, 31.5), (56.4, 36.6), (53.6, 41.4), (49.0, 45.0), (43.0, 46.8), (37.0, 46.6), (33.4, 44.0),
                    (33.0, 37.0), (45.0, 34.0)], trigger_z=(15.8, 36.0),
           z=[(35.0, 44.0), (35.6, 47.6), (42.0, 47.6), (50.4, 44.0), (57.6, 38.4), (57.8, 36.4), (48.0, 40.0)],
           z_z=(43.4, 50.6),
           stick=dict(at=(-41.6, 18.0), ring=16.1, gate=11.4, rise=4.6, cap=8.6, top=68.4),
           c=dict(at=(23.0, -13.0), gate=11.3, cap=6.4, top=62.2), dpad=((-22.8, -13.0), 9.1, 6.7),
           a=((42.0, 17.6), 8.2, 61.4), b=((26.4, 9.6), 5.25, 60.2), start=((0.0, 16.8), 3.2, 54.0),
           kidney=(15.0, 4.1, 12.5), kidneys=dict(x=11.4, y=106.0), kidney_top=61.8,
           logo=(-16.7, 16.9, 37.2, 44.6), start_text=(0.0, 23.6, 16.4, 2.7),
           at=(-10.0, -78.5, 31.0), leaves=(0.0, 50.0, 32.0),
           lead=[(-46.0, -19.0, 25.0), (-61.0, -29.0, 37.0), (-58.0, -47.0, 55.0)])
PAD_VIEW = (-70.0, 70.0, -53.0, 54.0)                      # what `pad` shows: left, right, front, back

COLOURS = dict(case="#60579A", panel="#C6C7C6", handle="#1E1F21", grey="#B9BABB", print="#FFFFFF")

REGIONS = dict(top=(0, 0, 508, 522), back=(512, 0, 512, 382), panel=(512, 386, 512, 265), deck=(0, 526, 300, 330),
               sticker=(304, 660, 200, 62))
SWATCHES = {name: (536 + 40 * (k % 12), 690 + 40 * (k // 12)) for k, name in enumerate((
    "case", "lower", "line", "gap", "wall", "inside", "vent", "panel", "panel_gap", "black", "socket", "ring", "handle",
    "handle_low", "grey", "deck", "lens", "lit", "cable", "steel", "foot", "bore", "blue", "yellow"))}
MEDIA = dict(pad=(0, 0, 720, 550), window=(0, 554, 440, 440), disc=(444, 554, 300, 300), data=(748, 554, 160, 160))
BACK_VIEW = (-75.2, 75.2, 0.0, 112.4)                      # what `back` shows, by its x (seen from behind) and z
PANEL_VIEW = (-58.0, 58.0, 27.5, 87.7)
DECK_VIEW = (-45.0, 52.0, 24.0, 130.7)

FPS = 30
LENGTH = 240                 # 8 s


def curve_at(points, t):
    """A smooth curve through (t, value) points in order (cubic Hermite, its slopes from its neighbours')."""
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


def line_at(points, t):
    """The straight-sided line through (t, value) points in order."""
    t = min(max(t, points[0][0]), points[-1][0])
    i = next((k for k in range(1, len(points)) if t <= points[k][0]), len(points) - 1)
    (t0, v0), (t1, v1) = points[i - 1], points[i]
    return v0 + (v1 - v0) * (t - t0) / (t1 - t0)


def panel_y(z):
    """The front panel's face: an arc, furthest forwards at half its height."""
    return -PANEL["out"] + (z - PANEL["top"]) ** 2 / (2 * PANEL["r"])


def lid_front(x):
    """The lid's front edge."""
    return LID["front"] + x * x / (2 * LID["bow"])


def kidney(turn, grow=0.0):
    """X's or Y's outline round A, `grow` larger, its middle at `turn` degrees: a band of an arc with round ends."""
    (ax, ay), r, half, span = PAD["a"][0], *PAD["kidney"]
    half += grow

    def spot(cx, cy, reach, a):
        return cx + reach * math.cos(math.radians(a)), cy + reach * math.sin(math.radians(a))

    def end(a, start):
        return [spot(*spot(ax, ay, r, a), half, start + 22.5 * k) for k in range(1, 8)]
    outer = [spot(ax, ay, r + half, turn - span + 2 * span * k / 10) for k in range(11)]
    inner = [spot(ax, ay, r - half, turn + span - 2 * span * k / 10) for k in range(11)]
    return outer + end(turn + span, turn + span) + inner + end(turn - span, turn - span + 180.0)
