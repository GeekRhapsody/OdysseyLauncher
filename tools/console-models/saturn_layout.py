"""The Sega Saturn's measurements, shared by saturn_print.py (which draws its printing), saturn.py (which builds it) and
saturn_pad.py (its controllers). Plain Python: Blender's Python imports it too.

The European Sega Saturn of 1995 (MK-80200-50, the first model, black), 260 mm wide, 230 deep and 82 high at the middle
of its lid, with the controller it came with (MK-80301, the large one the West had). Millimetres: x from the console's
middle (left to right), y back from its front, z up from the table.

Measured from photographs, scaled by the 260 mm width the Science Museum Group and others give. Evan-Amos's five of a
grey Japanese one on Wikimedia Commons (from the front and the back at either side, and from underneath: the same
mould, and its edges show), his of a black American one, and SEGA SATURN SHIRO's of a black one from straight above:
one adjustment solved the seven cameras and 26 landmarks' places together, within 1 to 2 pixels (about 0.3 mm), and
edges were then read off pairs of photographs, or off the photographs flattened onto the front, the sides and the back.
The disc's well, and how the lid opens, come from solving the camera of ConsolesShop's photograph of a European one open.

The console: the top's middle is one crowned surface (top_z), the lid a dome that carries it on (lid_z), with a hollow
across it (SWEEP) whose right half is a smoked window. The front stands nearly upright (FRONT: how the top turns down into
it). The smoked strip with POWER, OPEN and RESET runs from the top down over the front's edge (BAND). The upper shell
comes down between the two front feet to the ports' recess; the seam runs from the sides down to it (seam_z). The sides
lean in towards the bottom (lean), their vents in the upper shell (VENTS), upright ribs under them between the feet.

use("saturnjp") switches these to Saturn (JP)'s card (MK2): the white Saturn of Japan, the HST-3220, whose case is the
same but for its top (no smoked strip; round POWER and RESET, one light), its sides, which have neither vents nor ribs,
and its back's vents. Its top is read off SEGADriven's photograph of the same model from straight above, laid over the
first's by the lid and the slot. It has the smaller pad Japan's Saturns came with.

Two textures: `print` (REGIONS: the console from above, swatches) and `media` (MEDIA: the front's ports, the back, the
sides' ribs, the well, the controller from above, the CD's label). A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH = 262.0, 232.0                                # what `top` shows
HALF = 129.9                                               # half the width, at the seam
BACK = 228.6                                               # the upper shell's back; the lower shell's is at LOWER_BACK
LOWER_BACK = 224.5
CORNERS = (9.0, 11.0)                                      # the plan's corners' radii: front, back
BASE = 3.7                                                 # the underside between the feet

# How the walls turn into the top, from the top's edge down: (how far in from the wall's foot, how far below the top).
FRONT = [(14.0, 0.0), (9.4, 0.6), (6.0, 1.9), (3.8, 4.4), (2.9, 8.2), (2.2, 13.6), (0.0, 45.0)]
SIDE = [(11.8, 0.0), (8.6, 0.4), (6.2, 1.5), (4.4, 3.6), (3.0, 6.6), (1.2, 13.4), (0.0, 22.0)]
REAR = [(9.4, 0.0), (6.4, 0.6), (3.8, 2.2), (1.8, 4.8), (0.6, 8.0), (0.0, 12.6), (0.0, 22.0)]

PANELS = 93.9                                              # the lines between the top's middle and its side panels
CROSS = 99.0                                               # the line across each side panel, on down the side

# The top's height along the side panels' lines, by y, and how much its middle rises over them.
EDGE = [(0.0, 68.4), (46.0, 68.4), (60.0, 69.0), (99.0, 69.8), (150.0, 69.8), (185.0, 69.6), (232.0, 69.4)]
CROWN = [(0.0, 2.2), (22.0, 2.6), (36.0, 4.0), (48.0, 4.4), (62.0, 6.0), (73.0, 8.5), (86.0, 11.0), (100.0, 12.5),
         (120.0, 13.0), (138.0, 11.0), (152.0, 6.4), (166.0, 2.2), (186.0, 1.2), (232.0, 0.6)]

# The lid's outline, its left half from the back's middle round to the front's; the gap round it; the bevel down to the
# gap (its width at the sides and front, and at the back; its depth); its underside, and how it opens: about a point
# behind it, on curved arms, so its back edge lifts clear.
LID = dict(outline=[(0.0, 169.4), (-14.6, 169.0), (-25.7, 168.0), (-36.8, 166.8), (-47.9, 165.0), (-57.9, 162.6),
                    (-62.6, 161.2), (-66.4, 159.0), (-69.0, 156.4), (-70.7, 153.4), (-71.8, 149.8), (-72.4, 145.4),
                    (-72.9, 140.6), (-73.4, 135.0), (-73.6, 129.0), (-73.7, 122.6), (-73.6, 114.7), (-73.2, 106.4),
                    (-72.7, 98.7), (-71.9, 91.1), (-70.8, 82.9), (-69.2, 74.9), (-67.4, 67.6), (-65.3, 61.6),
                    (-62.5, 56.4), (-59.2, 52.2), (-55.4, 48.9), (-51.0, 46.0), (-45.7, 43.0), (-40.3, 40.3),
                    (-35.0, 38.0), (-29.6, 36.0), (-24.3, 34.3), (-18.9, 32.9), (-13.6, 31.9), (-7.2, 31.2),
                    (0.0, 30.9)],
           gap=1.5, bevel=(0.7, 3.2), deep=(0.5, 2.6), skirt=5.0, hinge=(188.5, 65.5), open=-44.5, arms=64.4)
DOME = dict(top=81.0, y=103.0, across=0.00129, front=0.0016, back=0.0024)

# The hollow across the lid: its edges by x, front and back, and its depth; where the smoked window starts in it.
SWEEP = dict(back=[(-65.4, 105.4), (-62.0, 107.4), (-57.2, 108.8), (-47.6, 110.0), (-37.9, 110.9), (-28.2, 111.7),
                   (-14.0, 112.3), (0.0, 112.5), (14.0, 112.3), (29.6, 111.5), (45.2, 110.0), (57.8, 107.8),
                   (62.8, 106.4), (64.6, 105.4)],
             front=[(-65.4, 105.4), (-62.0, 103.8), (-57.1, 102.4), (-49.3, 101.0), (-41.6, 100.2), (-33.6, 99.5),
                    (-16.4, 98.6), (0.0, 98.4), (14.0, 98.6), (29.6, 99.4), (45.2, 101.2), (57.8, 103.4),
                    (62.8, 104.6), (64.6, 105.4)],
             depth=2.8, window=[(-2.8, 98.5), (1.8, 102.9), (7.9, 107.1), (14.1, 110.0), (20.2, 112.0)])
PLANET = dict(at=(-1.2, 135.4), size=(19.0, 11.8))
WORDMARK = dict(at=(-2.0, 76.6), size=(52.0, 5.6))
TICKS = [((-12.0, 38.7), (-6.6, 43.5)), ((-3.7, 38.7), (2.1, 43.9)), ((5.5, 38.8), (10.9, 43.6))]
MAKER = dict(at=(-107.6, 18.7), size=(18.6, 6.4))          # SEGA, at the top's front left
FRONT_SEGA = None                                          # and on the HST-3220, on its front (x, z) instead
DOTS = [(-117.0, 217.5), (-107.4, 217.0), (-116.8, 200.3), (-106.8, 199.0), (-117.6, 183.4), (-107.6, 182.4),
        (-110.2, 208.7), (-100.4, 208.2), (-110.4, 191.2)]     # the pips on the side panels, left; the right's mirror

# The smoked strip: its back edge from its left corner to the middle, its left side and corner, all on the top (x, y);
# then down the front, (x, height).
BAND = dict(back=[(-93.4, 46.0), (-86.0, 42.8), (-80.0, 39.9), (-70.0, 35.8), (-60.0, 32.2), (-50.0, 29.3),
                  (-40.0, 26.9), (-30.0, 25.0), (-20.0, 23.6), (-10.0, 22.8), (0.0, 22.5)],
            side=[(-93.9, 41.8), (-94.0, 32.0), (-94.0, 23.0), (-93.7, 18.6), (-93.2, 15.4), (-92.2, 12.4),
                  (-90.6, 9.7), (-88.4, 7.6)],
            front=[(-85.8, 65.6), (-82.4, 64.7), (-78.0, 63.6), (-70.0, 62.0), (-60.0, 60.0), (-50.0, 58.4),
                   (-40.0, 57.2), (-30.0, 56.2), (-20.0, 55.4), (-10.0, 54.8), (0.0, 54.6)])

# POWER and RESET: leaning ovals (middle, half its length and its width, its lean in degrees), a thumb's dish at the front
# of each (its middle from the button's, its radius). OPEN: a bar (half its length, its back, its ends' and middle's
# fronts). The words on the strip, and where the lights behind it are.
BUTTONS = dict(power=(-68.7, 18.3), reset=(68.4, 18.9), oval=(11.6, 4.5, 26.5), dish=(3.4, -4.6, 5.0),
               open=dict(half=19.2, back=(20.4, 19.6), front=(15.9, 11.5)))
WORDS = dict(POWER=(-41.7, 16.4, 17.8), ACCESS=(43.8, 16.4, 21.4))
LIGHTS = dict(access=(43.8, 11.6))

# The cartridge slot: the hollow round it (its crest from the back's left round the front to the middle; its slope's
# width; its depth), the hole (half its width, front, back at its ends and in its middle, and half the middle's width) and
# the flap's thumb groove (half its length, its front and back).
SLOT = dict(crest=[(-69.4, 219.2), (-66.3, 203.3), (-64.2, 192.2), (-63.0, 185.4), (-61.8, 182.6), (-59.6, 181.2),
                   (-56.4, 180.8), (-49.8, 181.9), (-42.0, 183.4), (-33.3, 184.7), (-25.4, 185.7), (-16.6, 186.3),
                   (-8.0, 186.6), (0.0, 186.6)],
            slope=2.6, depth=2.3, half=56.6, front=196.2, ends=212.3, back=215.2, middle=45.8,
            groove=(36.0, 203.2, 209.9))

# The well under the lid: its floor, the disc's middle, the hub's top; the laser's plate; the two hollows for fingers.
WELL = dict(floor=63.5, at=(0.0, 101.0), hub=68.4, plate=(-27.0, 26.0, 99.0, 171.0), arcs=(41.5, 60.6),
            hollows=[(-76.0, -36.0, 82.0, 115.0), (56.0, 76.0, 90.0, 116.0)])

# The seam's lower lip on the front feet, by x, and how far above it the upper shell's edge is.
SEAM = [(54.0, 20.4), (60.0, 22.6), (70.0, 27.2), (80.0, 31.2), (90.0, 34.9), (100.0, 37.9), (110.0, 40.6),
        (118.0, 42.8), (124.0, 44.4)]
FEET = dict(inner=55.0, front=46.0, back=186.0, lip=44.6, over=3.7, ribs=47.2)
RIBS = [177.3 - 4.03 * k for k in range(34)]               # the sides' upright grooves
SIDE_FOOT = [(47.2, 0.1), (35.0, 1.3), (22.0, 2.9), (10.0, 5.1), (BASE, 15.0)]     # the sides between the feet: height, inset
VENTS = dict(first=103.6, pitch=3.53, slits=4, group=20.5, groups=5, z=(51.6, 60.9), half=0.85)

PORTS = dict(x=(-22.8, 22.8), half=12.8, z=(12.2, 21.5), cut=(2.4, 2.6), panel=(53.0, 24.5), recess=1.4, depth=6.0,
             tongue=(9.4, 15.2, 17.7), pins=8)
LEDGE = dict(half=49.8, y=(-0.8, 0.3), z=(BASE, 9.0, 10.2))

# The back, seen from in front (x still left to right): its vents' middles; the battery's door, the mains inlet and the
# communication connector, each (left, right, bottom, top); the door's latch (its notch, its tab, bottom, top); A/V OUT's
# middle and radius; the grooves the cables run in; the rating plate.
REAR_VENTS = dict(x=[-57.2, -52.2, -47.1, -42.1, -37.0, -22.0, -17.0, -12.0, -7.0, 7.4, 12.4, 17.4, 22.4, 27.4, 37.3,
                     42.3], z=(49.4, 60.2), half=1.35)
REAR_PARTS = dict(door=(57.4, 122.0, 11.4, 43.6), inlet=(-101.2, -80.8, 32.6, 45.6), comm=(-79.6, -58.4, 16.2, 24.8),
                  latch=(73.6, 103.8, 82.4, 96.4, 46.2, 53.0), av=(-94.9, 24.4, 6.6),
                  grooves=[(45.6, 54.4), (-121.4, -113.8)], plate=(-49.4, 41.0, 13.2, 39.4))

# The controller Europe's first Saturn came with (MK-80301), in its own frame: x from its middle, y away from the player
# from START's middle, z from the table's height under its crest's 36. Solved from three photographs (two of it alone, one
# beside the console, which gives its size). Its outline's and its glossy plate's left halves, from the back's middle
# round to the front's; its face: the height along its middle by y, and how fast that falls to the sides; the face's
# edge's rounding; how thick its upper shell is at the edge. The D-pad (middle, radius, its dish's), a dished disc with
# four pips; the hollow round the six buttons (middle, radius); START's recess and its button; where L and R are let into
# the back, either side; SEGA and the planet over SEGA SATURN; where it lies, its turn, and its cable on the way to port 1.
PAD = dict(outline=[(0.0, 62.0), (-9.7, 61.3), (-18.6, 60.0), (-23.7, 54.6), (-25.4, 55.4), (-33.8, 53.4), (-42.2, 48.8),
                    (-50.5, 42.2), (-55.9, 36.8), (-59.5, 32.6), (-66.1, 24.6), (-70.4, 16.0), (-73.0, 7.4), (-74.4, -0.6),
                    (-74.5, -8.8), (-73.7, -16.2), (-72.2, -23.4), (-70.3, -28.8), (-67.6, -33.2), (-64.4, -36.0),
                    (-49.4, -42.2), (-46.2, -42.8), (-43.2, -41.8), (-37.3, -36.8), (-26.4, -26.9), (-13.4, -27.0),
                    (0.0, -27.1)],
           plate=[(0.0, 46.0), (-15.9, 44.5), (-29.5, 40.5), (-40.3, 35.7), (-50.8, 28.5), (-58.5, 19.2), (-62.6, 9.6),
                  (-63.6, 0.9), (-62.2, -8.1), (-58.8, -14.6), (-53.6, -18.9), (-47.2, -20.8), (-39.8, -20.1),
                  (-32.0, -17.3), (-23.3, -12.3), (-15.4, -9.0), (-7.3, -7.3), (0.0, -6.9)],
           ridge=[(-46.0, 12.5), (-38.0, 17.5), (-27.0, 24.3), (-19.0, 28.2), (0.0, 33.0), (14.0, 35.4), (26.0, 36.0),
                  (40.0, 34.6), (52.0, 31.6), (62.0, 28.4)],
           fall=0.0044, edge=2.6, thick=9.0, dpad=((-40.0, 7.3), 13.8, 21.2), pips=10.8, hollow=((40.4, 7.2), 20.8),
           start=((0.0, 0.3), (15.4, 8.8), (11.2, 5.0)), abc=[(26.4, -8.9), (41.2, 0.2), (57.4, 5.6)], abc_r=7.0,
           xyz=[(23.6, 6.9), (35.6, 15.0), (49.0, 20.2)], xyz_r=5.4, letter=5.6,
           shoulder=[(-24.2, 54.6), (-30.2, 40.2), (-40.3, 35.7), (-50.8, 28.5), (-54.8, 24.0), (-59.8, 32.4)],
           sega=((0.0, -16.6), 16.4), name=((0.4, 25.4), 31.2), planet=((0.2, 32.4), 6.6), word=8.4,
           at=(-24.0, -130.0, 16.0), leaves=(0.0, 59.0, 13.0),
           lead=[(-52.0, -55.0, 6.0), (-74.0, -62.0, 2.7), (-74.0, -92.0, 4.0), (-36.0, -96.0, 6.0), (-23.4, -78.0, 13.0)])
PAD_VIEW = (-80.0, 80.0, -50.0, 80.0)                      # what `pad` shows: left, right, bottom, top
PAD_SPOTS = {name: (-76.0 + 8.0 * k, 76.0) for k, name in enumerate((
    "case", "shoulder", "black", "button", "dpad", "a", "b", "c", "accent", "plate"))}     # plain colours, in its corner

DISC = dict(r=60.0, hole=7.5, thickness=1.4)

COLOURS = dict(case="#2B2B2E", print="#FFFFFF")
REGIONS = dict(top=(0, 0, 1024, 907))
SWATCHES = {name: (18 + 34 * (k % 30), 928 + 34 * (k // 30)) for k, name in enumerate((
    "case", "lower", "line", "gap", "black", "vent", "smoke", "window", "well", "skirt", "plate", "steel", "gold", "flap",
    "tab", "cable", "plug", "nose", "lit", "green", "green_off", "button", "accent"))}
MEDIA = dict(pad=(0, 0, 640, 520), disc=(648, 0, 372, 372), well=(648, 380, 372, 344), back=(0, 528, 640, 164),
             sega=(648, 732, 192, 61), front=(0, 700, 640, 146), side=(0, 854, 640, 168))
FRONT_VIEW = (-56.0, 56.0, 0.0, 25.6)                      # what `front` shows: left, right, bottom, top
BACK_VIEW = (-124.0, 124.0, 0.0, 63.5)
SIDE_VIEW = (40.0, 188.0, BASE, 47.6)
WELL_VIEW = (-76.0, 76.0, 29.0, 172.0)

FPS = 30
LENGTH = 240                 # 8 s

KIND = "saturn"
MK2 = dict(                                                # what the HST-3220 has otherwise
    VENTS=dict(VENTS, groups=0), RIBS=[],
    WORDMARK=dict(at=(-1.0, 138.6), size=(58.0, 12.0)), FRONT_SEGA=dict(at=(0.0, 38.6), size=(24.0, 7.6)),
    BUTTONS=dict(power=(-69.6, 17.9), reset=(69.4, 18.3), oval=(8.8, 8.8, 0.0), dish=None,
                 open=dict(half=15.2, back=(20.4, 20.0), front=(11.4, 9.8))),
    LIGHTS=dict(power=(-43.8, 11.6)),
    REAR_VENTS=dict(x=[-26.0 + 4.0 * k for k in range(14)], z=(49.4, 60.2), half=1.2),
    PAD=dict(                                              # Japan's smaller pad, HSS-0101, 140 mm wide, from above
        outline=[(0.0, 45.2), (-6.1, 45.4), (-14.0, 46.5), (-23.0, 48.5), (-31.0, 49.2), (-40.0, 47.0), (-47.9, 42.5),
                 (-54.6, 35.7), (-60.3, 25.5), (-65.3, 13.1), (-68.6, -0.5), (-69.6, -11.7), (-66.8, -19.6),
                 (-60.3, -25.9), (-52.4, -28.5), (-44.5, -26.9), (-37.7, -22.6), (-29.8, -16.7), (-20.8, -11.9),
                 (-10.6, -9.0), (0.0, -8.1)],
        plate=[(0.0, 43.1), (-19.6, 42.0), (-35.5, 38.4), (-46.7, 31.2), (-54.6, 19.9), (-57.6, 6.3), (-54.6, -5.0),
               (-46.7, -14.0), (-34.6, -20.4)],
        ridge=[(-30.0, 17.0), (-9.0, 23.0), (0.0, 25.4), (20.0, 27.0), (35.0, 26.4), (50.0, 22.6)],
        fall=0.0021, edge=6.5, thick=8.0, dpad=((-36.6, 11.7), 14.0, 19.6), pips=0.0, hollow=None,
        start=((0.0, 0.0), (15.0, 8.0), (11.7, 5.2)), abc=[(24.8, -0.7), (38.2, 8.6), (53.7, 14.5)], abc_r=6.8,
        xyz=[(19.6, 14.9), (31.2, 22.8), (44.0, 27.8)], xyz_r=5.0, letter=5.0, shoulder=None,
        sega=((0.0, 30.7), 19.0), name=None, planet=None, word=7.2, at=(-26.0, -119.0, 14.0), leaves=(0.0, 44.0, 13.0),
        lead=[(-50.0, -56.0, 6.0), (-72.0, -62.0, 2.7), (-74.0, -88.0, 4.0), (-38.0, -94.0, 6.0), (-23.4, -78.0, 13.0)]),
    COLOURS=dict(case="#D2D3CF", print="#FFFFFF"),
)
# The HST-3220's moulded lines on the top, left; the right's mirror.
MK2_LINES = [[(-128.0, 177.4), (-101.6, 177.4), (-100.9, 147.3), (-98.3, 108.2), (-95.0, 82.2), (-90.6, 60.5),
              (-84.8, 45.4), (-80.6, 40.4), (-76.0, 38.8), (-70.0, 39.4), (-63.6, 37.4), (-57.8, 33.3), (-53.2, 27.4),
              (-50.6, 22.0), (-46.8, 18.4), (-39.3, 14.8), (-28.4, 12.6), (-16.0, 11.4)],
             [(-129.0, 49.8), (-97.8, 49.8), (-95.6, 43.1), (-90.6, 34.4), (-84.8, 28.0), (-78.6, 24.0)]]


def use(kind):
    """Sets this module's measurements to the kind's: saturn (Europe's first model, as above) or saturnjp (MK2's)."""
    global KIND
    KIND = kind
    if kind == "saturnjp":
        globals().update(MK2)


def open_bar():
    """OPEN's outline, anticlockwise from its back right: its back a little hollow, its front bowed."""
    half, (b0, b1), (f0, f1) = (BUTTONS["open"][k] for k in ("half", "back", "front"))
    ts = [1 - k / 6 for k in range(13)]
    return [(t * half, b1 + (b0 - b1) * t * t) for t in ts] + [(-t * half, f1 + (f0 - f1) * t * t) for t in ts]


def curve_at(points, t):
    """A smooth curve through (t, value) points (cubic Hermite, its slopes from its neighbours')."""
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


# ---- The surfaces ----------------------------------------------------------------------------------------------------

def top_z(x, y):
    """The top's height before the hollow round the slot: crowned between the side panels, falling a little outside."""
    edge, x = curve_at(EDGE, y), abs(x)
    if x < PANELS:
        return edge + curve_at(CROWN, y) * (1 - (x / PANELS) ** 2)
    return edge - 0.9 * min(1.0, (x - PANELS) / 24.0)


def slot_drop(y):
    """How deep the hollow round the slot is at y: a little less towards the back, where it runs out over the edge."""
    return SLOT["depth"] * (1.0 - 0.35 * min(1.0, max(0.0, (y - 200.0) / 19.0)))


def sweep_edges(x):
    """The front and back edges of the lid's hollow at x."""
    return curve_at(SWEEP["front"], x), curve_at(SWEEP["back"], x)


def sweep_drop(x, y):
    """How deep the lid's hollow is at a point: it drops at its front and rises slowly to its back."""
    if abs(x) >= 64.6:
        return 0.0
    y0, y1 = sweep_edges(x)
    if not y0 < y < y1:
        return 0.0
    t = (y - y0) / (y1 - y0)
    return SWEEP["depth"] * (1 - (x / 65.4) ** 2) * (t / 0.16 if t < 0.16 else 1 - ((t - 0.16) / 0.84) ** 2)


def lid_z(x, y):
    """The lid's height: a dome, with the hollow across it."""
    back = DOME["back"] if y > DOME["y"] else DOME["front"]
    return DOME["top"] - DOME["across"] * x * x - back * (y - DOME["y"]) ** 2 - sweep_drop(x, y)


# ---- The plan --------------------------------------------------------------------------------------------------------

def front_y(x):
    """The front wall's foot, bowed a little."""
    return 0.3 + 3.2 * (x / 121.0) ** 2


def lean(z):
    """How far the feet's sides are in from the seam's width at a height."""
    return curve_at([(1.0, 7.8), (8.0, 5.6), (22.0, 2.9), (35.0, 1.3), (47.0, 0.0)], z)


def seam_z(x, y):
    """The seam's lower lip at a point of the plan: on the feet, on the ribs between them, or on the back."""
    if y > 215.0 and abs(x) < 121.0:
        return 43.6
    if y < 20.0:
        return curve_at(SEAM, abs(x))
    return FEET["lip"] if y < FEET["front"] or y > FEET["back"] - 4.0 else FEET["ribs"]


def mirrored(half):
    """A closed outline, anticlockwise from above, from its left half listed from the back's middle to the front's."""
    return half + [(-x, y) for x, y in half[-2:0:-1]]


def rounded_off(outline, steps, longest=0.0):
    """A closed outline through the same points, its shallow turns curved (Hermite) and its corners, turns of over 25
    degrees, left sharp: steps points to a side, or enough that none is longer than longest."""
    n, out = len(outline), []

    def way(k):
        a, b = outline[k % n], outline[(k + 1) % n]
        d = math.dist(a, b)
        return (b[0] - a[0]) / d, (b[1] - a[1]) / d

    def slope(k, side):
        """The direction at a point: its two sides' mean, or at a corner its own side's."""
        (ax, ay), (bx, by) = way(k - 1), way(k)
        if ax * bx + ay * by < math.cos(math.radians(25.0)):
            return (ax, ay) if side else (bx, by)
        m = math.hypot(ax + bx, ay + by)
        return (ax + bx) / m, (ay + by) / m
    for k in range(n):
        a, b = outline[k], outline[(k + 1) % n]
        d, (ux, uy), (vx, vy) = math.dist(a, b), slope(k, 0), slope(k + 1, 1)
        count = steps or max(1, math.ceil(d / longest))
        for i in range(count):
            t = i / count
            h1, h2, h3, h4 = 2 * t ** 3 - 3 * t * t + 1, t ** 3 - 2 * t * t + t, 3 * t * t - 2 * t ** 3, t ** 3 - t * t
            out.append((h1 * a[0] + h3 * b[0] + d * (h2 * ux + h4 * vx), h1 * a[1] + h3 * b[1] + d * (h2 * uy + h4 * vy)))
    return out
