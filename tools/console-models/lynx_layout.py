"""The Atari Lynx II card's measurements, shared by lynx_print.py (which draws its printing, its glass and its screens),
lynx.py (which builds it) and lynx_video.py (which draws its video). Plain Python: Blender's Python imports it too.

An Atari Lynx II (1991, PAG-0401), measured from Evan-Amos's photographs of one on Wikimedia Commons (public domain):
Atari-Lynx-II-Front-Flat, -Front-Laid, -Top-Laid, -Handheld-Angled, -Back-Flat and -Battery-Compartment. The six cameras
were solved together with 70 of its points, to 1 to 2.7 pixels of 3840 to 5550 (about a tenth of a millimetre); scaled by
the face, the case comes out at 235.3 mm wide (235 is the published figure) and the LCD's window at 88 mm across its
corners (its 3 1/2 inches are 89). The plan was then read off the photographs flattened onto the measured surfaces, and
the face's depth checked by matching the plastic's grain between them. The game card is off photographs of real ones, its
size by its contacts' board, 55 mm wide.

Millimetres: x from the middle (left to right), z up from the middle, y back from the level the face passes through
65 mm from the middle (negative: in front of it). Everything on the grips runs in arcs, and one rule gives them: a place
at (x, z) has the depth its line has at z = 0, arc() further out.

Two print textures (ATLAS square, REGIONS in pixels (x, y, width, height), and SWATCHES), the glass's and the screen's
(SCREEN_PX: the LCD, and under it a patch, LAMP_PX, which the power light shows). The lettering is the console's own
(lynx_lettering.svg, traced from the photographs).
"""

import math
import os
import re

ARC, BACK_ARC = 0.0042, 0.0036                 # how far in the arcs run: this times z squared, on the face and on the back


def between(points, t):
    """A height at t from a curve's (t, height) points: a monotone cubic through them, so that it has no bumps."""
    if t <= points[0][0]:
        return points[0][1]
    if t >= points[-1][0]:
        return points[-1][1]
    k = next(i for i in range(len(points) - 1) if t <= points[i + 1][0])
    slope = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(points, points[1:])]

    def lean(i):
        if i in (0, len(points) - 1):
            return slope[min(i, len(slope) - 1)]
        a, b = slope[i - 1], slope[i]
        return 0.0 if a * b <= 0 else 2 * a * b / (a + b)
    (x0, y0), (x1, y1) = points[k], points[k + 1]
    w = x1 - x0
    u = (t - x0) / w
    return (y0 * (1 + 2 * u) * (1 - u) ** 2 + lean(k) * w * u * (1 - u) ** 2
            + y1 * u * u * (3 - 2 * u) - lean(k + 1) * w * u * u * (1 - u))


# ---- The case ---------------------------------------------------------------------------------------------------------

EDGE = 65.0                                    # where the black panel meets the grips, at z = 0
CREASE = 108.0                                 # the fine line round each end, where the face starts to roll away
END = 117.7                                    # the ends
PANEL_FACE = [(0.0, -3.35), (24.0, -2.95), (40.0, -2.6), (50.0, -2.2), (56.0, -1.65), (62.0, -0.95), (65.0, -0.5)]
GRIP_FACE = [(64.0, -0.1), (70.0, 0.95), (75.0, 1.9), (82.0, 3.3), (88.0, 4.7), (94.0, 5.95), (100.35, 7.25), (108.0, 9.2)]
# The roll from the crease to the seam: how far out, of the way to the end, and how far back, of the way to the seam.
ROLL = [(0.0, 0.0), (0.18, 0.025), (0.35, 0.08), (0.48, 0.145), (0.58, 0.215), (0.71, 0.355), (0.81, 0.52), (0.88, 0.65),
        (0.93, 0.78), (0.97, 0.9), (1.0, 1.0)]
SEAM = 25.6
# The handles behind the ends, from the seam round to the back's flat middle: how far out at z = 0, and the depth.
HANDLE = [(117.7, 25.6), (117.5, 28.4), (116.8, 31.0), (115.5, 34.5), (114.0, 37.0), (112.2, 39.3), (110.0, 41.4), (107.5, 43.3),
          (104.5, 45.0), (100.5, 46.5), (97.5, 47.1), (94.5, 47.3), (90.5, 46.9), (86.5, 45.7), (82.5, 43.9)]
VALLEY, FLAT = 82.5, 43.9                      # where the handles rise from the back's flat, and its depth
# The top and bottom walls: how far from the middle at the seam, by x, and how much less at each depth.
WALL = [(0.0, 52.5), (54.2, 52.5), (66.8, 55.6), (120.0, 55.6)]
LEAN = [(-6.0, 2.9), (0.0, 2.3), (SEAM, 0.0), (45.0, 3.7), (50.0, 4.7)]
ROUND = [(9.2, 2.7), (22.0, 1.6)]              # the edges' radius where the walls meet the face and the back, by depth
FOLD = 3.6                                     # the black panel's
LEDGE = [(55.0, 14.4), (73.0, 14.4), (76.0, 14.0), (80.0, 12.9), (85.0, 11.5), (90.0, 10.4), (95.4, 9.6)]   # a fine step in the walls

# The middle: the black panel folds over the top and bottom edges as far as STRIP; the battery door's ridges (and the top
# edge's) run along it, each RIDGE wide and high.
MIDDLE, STRIP = 54.2, 8.3
DOOR = (13.0, 44.8, 53.7)                      # the battery door in the bottom edge: its front, its back, its half width
RIDGES = dict(bottom=[15.6, 20.0, 24.3, 28.7, 33.2, 37.8, 42.4], top=[14.4, 18.6, 35.2, 39.6], half=52.9, size=(2.3, 0.75))

# The back's middle: the hump between the handles, the recess for the game card, the clips' two, the labels'.
HUMP = dict(depth=48.5, flat=40.0, foot=60.0, run=(3.0, 1.2))                      # run: its ends' slopes, at flat and at foot
SLOT = dict(half=31.0, foot=10.0, floor=39.6)
CLIP = dict(inner=40.2, outer=59.6, inside=(-11.6, -30.2), tip=(-17.4, -36.0), floor=43.4)
LABEL = dict(x=(62.2, 77.3), z=(-36.6, 29.6), deep=0.3)
BADGE = dict(mark=(30.2, 12.6), name=(10.6, -29.2), z=(-8.9, 5.0), high=0.5)       # Atari's mark and name, moulded
RUBBER = dict(v=(90.4, 103.4), z=(-50.4, 49.2), high=0.7, bumps=4)                 # the handles' rubber strips

# ---- What is on the face -----------------------------------------------------------------------------------------------

# The window's outline, its right half's upper half (the rest are mirrors), its rim standing RISE proud, the pit's floor
# and the LCD's opening and depth.
WINDOW_QUARTER = [(47.8, 0.0), (47.6, 6.0), (47.1, 12.0), (46.3, 18.0), (45.2, 24.0), (43.9, 29.0), (42.7, 31.7), (40.6, 33.8),
                  (37.4, 34.8), (30.0, 35.0), (15.0, 35.0), (0.0, 35.0)]
RIM = dict(rise=1.0, out=1.3, flat=0.9, pane=0.35)
PIT, LCD, LCD_AT = 0.2, (37.0, 23.5), 1.0
LAMP = (-49.5, 42.2, 1.35)                     # the power light: x, z, radius

KEY = dict(size=(4.7, 11.2), well=(6.3, 12.8), r=1.3, high=0.9, deep=2.6, skirt=1.0)
KEYS = dict(on=(-56.2, 16.6, -8.0), off=(-57.4, 0.3, 0.0), backlight=(-56.4, -16.2, 8.0),
            option1=(56.6, 16.5, 8.0), pause=(57.4, 0.2, 0.0), option2=(56.6, -16.1, -8.0))       # x, z, turn
COLLAR = 0.95                                  # the raised frame round ON
LINES = [[(-49.3, 25.8), (-47.5, 25.8), (-49.0, 16.8), (-53.0, 17.3)], [(-53.0, 16.4), (-49.2, 15.9), (-49.9, 1.4), (-54.1, 1.4)],
         [(-54.1, 0.6), (-49.7, 0.6), (-49.5, -7.4), (-50.8, -7.4)], [(-59.4, -16.0), (-60.8, -16.2), (-59.6, -24.0), (-58.4, -24.0)],
         [(59.6, 25.2), (60.6, 25.2), (61.8, 17.7), (59.4, 17.3)], [(53.2, 16.6), (50.1, 16.3), (50.7, 9.2), (51.9, 9.2)],
         [(51.9, 8.3), (50.8, 8.3), (50.9, 1.3), (54.3, 1.3)], [(54.3, 0.3), (51.0, 0.3), (50.8, -6.9), (51.9, -6.9)],
         [(51.9, -7.8), (50.8, -7.8), (50.1, -15.1), (53.3, -15.5)], [(59.4, -16.2), (61.6, -16.6), (60.4, -24.4), (59.4, -24.4)],
         [(62.9, 1.0), (62.9, -0.1)], [(63.8, 1.0), (63.8, -0.1)]]
LINE = 0.32

DPAD = dict(at=(-90.8, 0.2), half=15.7, arm=6.7, r=1.7, inner=2.2, gap=0.55, lobe=14.5, lobe_arm=5.55, rim=1.4, dish=1.5,
            corner=-0.9, deep=4.6, skirt=2.2)
AB = dict(b=(71.9, 36.55), a=(91.7, 42.0), size=(15.2, 14.7), turn=15.1, r=1.3, disc=6.0, off=(0.5, 0.2), rim=1.4, dish=1.1,
          corner=-1.3, gap=0.5, deep=4.4, skirt=2.2)
LETTERS = dict(a=(81.9, 50.3), b=(61.1, 44.8), height=2.6)
# The grooves: each its x at z = 0, its half length, and whether the speaker's holes are in it: their half height and how
# far apart they are.
GROOVES = [(-71.8 - 1.4, 21.6, None), (-68.8 - 1.0, 20.7, None), (69.8, 20.9, None), (72.8, 21.8, None), (75.6, 22.7, (11.3, 4.1)),
           (80.7, 23.9, (12.6, 4.75)), (85.7, 25.4, (13.9, 5.2)), (92.8, 27.4, (16.0, 5.9)), (99.9, 29.5, (18.0, 6.65))]
GROOVE = dict(width=1.15, deep=0.8, arc=0.0036)

# The top edge, x along it, y back: the wheels' slots, the sockets, the words under them.
WHEELS = [(43.6, 7.6), (-43.6, 7.6)]           # VOLUME, BRIGHTNESS: x, half the slot's length
WHEEL_Y = (24.7, 27.3)
SOCKETS = [(21.6, 27.3, 3.3, True), (0.6, 27.6, 3.0, True), (-21.1, 26.5, 3.0, False)]   # x, y, radius, metal
WORDS = [("VOLUME", 43.4), ("HEADPHONES", 21.4), ("COMLYNX", 0.6), ("POWER", -21.2), ("BRIGHTNESS", -43.4)]
WORDS_Y = 31.8

# The game card: its label faces the front, into the console; its plain back shows in the recess. Its foot's middle at its
# origin; seat: where that is, pushed in.
CARD = dict(size=(58.5, 60.7), thick=2.8, lip=(13.0, 6.0), r=1.6, contacts=(3.0, 8.6), label=(8.6, 47.8), seat=(0.0, 44.4, -12.0))

# ---- The textures ------------------------------------------------------------------------------------------------------

ATLAS = 1024
PANEL_SPAN = (-65.2, 65.2, -51.3, 51.3)        # x and z across the panel's region
REGIONS = dict(panel=(0, 0, 1024, 806))
PANEL_SWATCHES = {name: (40 + 64 * k, 900) for k, name in enumerate(("gloss", "key", "pad", "rubber", "well", "rim"))}
CASE_REGIONS = dict(card=(0, 0, 468, 486), label=(476, 0, 122, 530), serial=(606, 0, 122, 530), top=(0, 540, 864, 64))
TOP_SPAN = (-54.0, 54.0, 28.4, 36.4)
CASE_SWATCHES = {name: (40 + 64 * k, 700) for k, name in enumerate(
    ("case", "dark", "groove", "metal", "card", "gold", "raised", "gap", "ledge", "bezel"))}
GLASS_PX = (512, 384)
SCREEN_PX = (640, 440)
LCD_PX = (160, 102)                            # each four by four
LAMP_PX = (608, 424, 24)                       # the patch's middle and side

COLOURS = dict(case="#3C3F42", dark="#050506", groove="#424547", metal="#B9B7B0", card="#33373C", gold="#B99A55", raised="#45484B",
               gap="#0E0F10", ledge="#54575A", gloss="#151617", key="#212226", pad="#232427", rim="#3C3D41", rubber="#1A1B1C", bezel="#1A1B1D",
               well="#0A0A0C", orange="#F28A1C", white="#CFCFCB", lcd="#33363A", lamp="#6E6A66", lit="#FF4A1E")

MADE_UP = ("Redline Riviera (Europe)", "megadrive")  # tools/made-up-games's road racer: its card's label and its title

# ---- The focused clip's timing, in frames at FPS, which lynx_video.py follows frame for frame --------------------------

FPS = 30
LENGTH = 330                                   # 11 s
CARD_IN = (6, 14, 28, 40)                      # the card grows in over the console, shows its label, drops in, is home
ON, OFF = 50, 288
LIT = ON + 3                                   # the light and the backlight come on
TITLE = (62, 104)
START = 98                                     # A: the race
RACE = 108
FLIPS = (150, 236)                             # PAUSE and OPTION 2: the picture turns over
TURN = (4, 32)                                 # and the console after it: from and to, frames after each
DARK = OFF + 3
CARD_OUT = (300, 314, 322)

LETTERING = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lynx_lettering.svg")


def steer(f):
    """The road's bends as the driver steers them, from -1 (left, as the player sees it) to 1: the video's car and the
    D-pad follow it."""
    if not RACE <= f < OFF:
        return 0.0
    t = (f - RACE) / FPS
    return max(-1.0, min(1.0, 1.35 * math.sin(2 * math.pi * t / 2.9) * min(1.0, t)))


def flipped(f):
    """Whether the picture is turned over."""
    return FLIPS[0] + 3 <= f < FLIPS[1] + 3


# ---- The surfaces ------------------------------------------------------------------------------------------------------

def arc(z):
    return ARC * z * z


def back_arc(z):
    return BACK_ARC * z * z


def panel_depth(x, z):
    """The black panel's face: its arcs fade into a plain bow towards the middle."""
    x = abs(x)
    return between(PANEL_FACE, x + arc(z) * min(1.0, x / 55.0) ** 2)


def grip_depth(x, z):
    return between(GRIP_FACE, abs(x) + arc(z))


def wall(x, y):
    """How far the top and bottom walls are from the middle."""
    def level(points, t):
        for (a, b), (c, d) in zip(points, points[1:]):
            if t <= c:
                return b + (d - b) * max(0.0, (t - a) / (c - a))
        return points[-1][1]
    return level(WALL, abs(x)) - level(LEAN, y)


def ramp(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def back_edge(x):
    """How far up the back's edge is, where its flat meets the walls' rounded edge."""
    return wall(x, FLAT) - between(ROUND, FLAT)


def hump_end(x):
    """How far up the hump's end starts to slope down to the back's edge."""
    h = HUMP
    out = min(1.0, max(0.0, (abs(x) - h["flat"]) / (h["foot"] - h["flat"])))
    return back_edge(x) - h["run"][0] - (h["run"][1] - h["run"][0]) * out


def back_depth(x, z):
    """The back between the handles: its flat, and the hump on it, its sides and ends sloping."""
    h, x = HUMP, abs(x)
    side = min(1.0, max(0.0, (h["foot"] - x) / (h["foot"] - h["flat"])))
    edge = back_edge(x)
    return FLAT + (h["depth"] - FLAT) * side * ramp((edge - abs(z)) / (edge - hump_end(x)))


def window(inset=0.0):
    """The window's outline, moved in by inset, anticlockwise from the right."""
    q = WINDOW_QUARTER
    whole = q + [(-x, z) for x, z in q[-2::-1]] + [(-x, -z) for x, z in q[1:]] + [(x, -z) for x, z in q[-2:0:-1]]
    out = []
    for k, (x, z) in enumerate(whole):
        (x0, z0), (x1, z1) = whole[k - 1], whole[(k + 1) % len(whole)]
        n = math.hypot(x1 - x0, z1 - z0)
        out.append((x - (z1 - z0) / n * inset, z + (x1 - x0) / n * inset))
    return out


def lettering(name):
    """One of the lettering's shapes: its loops, each a list of (x, z) in millimetres (a letter's holes included)."""
    with open(LETTERING, encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in loop.split())]
            for loop in path.replace("M", "").split("z") if loop.strip()]
