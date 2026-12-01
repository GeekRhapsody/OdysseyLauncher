"""The Sega Saturn card's measurements, shared by saturn_print.py (which draws its printing) and saturn.py (which builds
it). Plain Python: Blender's Python imports it too.

The Sega Saturn (1994), the black Model 1 of Europe and America, 260 mm wide, 230 deep and 70 high (dimensions.com's 260
x 230; the museums give 254 to 260 by 225 to 230), its black control pad (the Mk II, the one the Japanese Saturn came
with) in front of it at its left, a CD with a made-up game, Odyssey, going under its lid. Millimetres: x from its middle
(left to right), y back from its front, z up from the table. Measured from Evan-Amos's photographs on Wikimedia Commons
(from the front left, with each pad, from the back right) and others.

use("saturnjp") switches these to Saturn (JP)'s card (MK2): the white Saturn of Japan (HST-3220, 1996), the second
model's case in Japan's very light grey. Its POWER and RESET are round and grey, its OPEN a magenta bar, and its one
light POWER's, green (it has no ACCESS light); its lid is narrower and further forward, and the cartridge slot's grey
flap behind it, where a photograph from straight above (ExcultureJapan's listing) puts them; its right side has no
vents, and SEGA is on its front. Its pad is the same Mk II pad, white, with a dark grey D-pad, A B C green, yellow and
blue, X Y Z grey, and START, L and R magenta (Evan-Amos's photographs of the console set and the pad).

The console: its side outline (PROFILE: the lower front, the brow leaning over it, the top, the back) cut round its
plan's corners (CORNER); the ports' band recessed under the brow (BAND), the two ports in it (PORTS); the top's front
band with POWER (an oval), OPEN (a bar), the ACCESS light and RESET (round: BUTTONS); the CD lid, a dome over the CD's
well, hinged at its back (LID, WELL); the cartridge slot's flap behind it (SLOT); the vents in the right side (VENTS).
The pad: its outline (PAD: two lobes, the cable's bump at the top, the front concave), the D-pad's disc on the left, A B
C and X Y Z on the right, START in the middle, L and R on its top edge.

One texture (ATLAS square, REGIONS): `top` (the console from above: the lid's planet and SEGA SATURN, its two sweeps,
the front band's names, SEGA, CARTRIDGE INPUT), `front` (the front: the ports' band, CONTROL 1 and 2), `pad` (the pad
from above: SEGA SATURN, START, the buttons' letters), `disc` (the CD's label), and swatches. A region is (x, y, width,
height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH, HEIGHT = 260.0, 230.0, 66.0
FEET = 3.0
PROFILE = [                       # the side outline (y, z), round from the front's foot
    (10.0, FEET), (DEPTH - 4.0, FEET), (DEPTH, FEET + 4.0), (DEPTH, HEIGHT - 6.0), (DEPTH - 6.0, HEIGHT),
    (14.0, HEIGHT), (4.0, HEIGHT - 6.0), (0.0, 50.0), (0.0, 34.0), (6.0, 30.0), (8.0, FEET + 2.0),
]
CORNER = 16.0                     # the plan's corners' radius
BAND = dict(x=(-62.0, 50.0), y=(-1.0, 9.0), z=(FEET + 2.0, 30.0))     # the ports' band, cut back under the brow
PORTS = dict(x=[-28.0, 17.0], z=17.0, size=(28.0, 9.0))
BUTTONS = dict(power=(-88.0, 24.0, 26.0, 10.0), open=(-6.0, 22.0, 40.0, 9.0), reset=(78.0, 20.0, 9.0),
               access=(46.0, 22.0))  # POWER, OPEN: middle (x, y), w, d; RESET: middle and radius; ACCESS: middle
# The CD lid: its front's middle and its back (y); its half widths at the front and back; its dome's height and how
# far in its top is from its foot; how far it opens (degrees).
LID = dict(front=55.0, back=206.0, x=(88.0, 72.0), height=8.0, inset=10.0, open=-72.0)
WELL = dict(at=(0.0, 132.0), r=64.0, depth=26.0)
SLOT = dict(x=(-62.0, 62.0), y=(210.0, 224.0), depth=4.0)
VENTS = dict(y=(40.0, 150.0), z=(30.0, 54.0), count=9)

DISC = dict(r=60.0, hole=7.5, thickness=1.6, above=60.0)     # the CD; how far above the well it appears

# The pad: its outline's points (x across, y away from the player) round from its top left, smoothed; its height; the
# D-pad (middle, radius); A B C and X Y Z (middles, radius); START (middle, size); where it lies (x, y) and its turn.
PAD = dict(points=[(-62.0, 33.0), (-38.0, 42.0), (-14.0, 41.0), (0.0, 46.0), (14.0, 41.0), (38.0, 42.0), (62.0, 33.0),
                   (74.0, 10.0), (71.0, -20.0), (57.0, -41.0), (38.0, -46.0), (21.0, -34.0), (0.0, -24.0),
                   (-21.0, -34.0), (-38.0, -46.0), (-57.0, -41.0), (-71.0, -20.0), (-74.0, 10.0)],
           height=24.0, dpad=((-42.0, 2.0), 17.0), abc=[(26.0, -12.0), (43.0, -7.0), (60.0, -9.0)], abc_r=7.0,
           xyz=[(22.0, 9.0), (38.0, 14.0), (54.0, 13.0)], xyz_r=5.2, start=((0.0, -9.0), (11.0, 6.0)),
           at=(-160.0, -96.0, 12.0))

COLOURS = dict(case="#18181A", print="#FFFFFF")

REGIONS = dict(top=(0, 0, 640, 566), front=(0, 576, 640, 160), pad=(648, 0, 376, 236), disc=(648, 244, 300, 300))
SWATCHES = dict(case=(680, 600), dark=(712, 600), button=(744, 600), lit=(776, 600), off=(808, 600), disc=(840, 600),
                pad=(680, 632), cable=(712, 632))
TONES = {}                   # a part's swatch where it isn't its default ("button", the plug's "cable"): MK2's

FPS = 30
LENGTH = 240                 # 8 s

KIND = "saturn"
# Saturn (JP)'s white HST-3220: what differs from the Model 1 above. Its profile's top runs flat to 6 mm from the front,
# where its buttons sit; its lid's front is half an ellipse (out to its straight sides at LID's "sides", its back
# corners rounded by "corner"); the slot's flap sits 1.5 mm down, so the top's printing reaches it.
MK2 = dict(
    PROFILE=[(10.0, FEET), (DEPTH - 4.0, FEET), (DEPTH, FEET + 4.0), (DEPTH, HEIGHT - 6.0), (DEPTH - 6.0, HEIGHT),
             (6.0, HEIGHT), (1.0, HEIGHT - 4.0), (0.0, 50.0), (0.0, 34.0), (6.0, 30.0), (8.0, FEET + 2.0)],
    BUTTONS=dict(power=(-70.5, 15.0, 17.0, 17.0), open=(0.0, 11.5, 30.0, 11.0), reset=(70.5, 15.0, 8.5),
                 access=(-43.0, 8.0)),
    LID=dict(front=23.0, back=171.0, x=(77.0, 77.0), height=8.0, inset=10.0, open=-72.0, sides=80.0, corner=15.0),
    WELL=dict(at=(0.0, 100.0), r=64.0, depth=26.0),
    SLOT=dict(x=(-59.0, 59.0), y=(197.0, 214.0), depth=1.5),
    VENTS=dict(y=(40.0, 150.0), z=(30.0, 54.0), count=0),
    COLOURS=dict(case="#DEDFDB", print="#FFFFFF"),
    SWATCHES=dict(SWATCHES, accent=(744, 632), a=(776, 632), b=(808, 632), c=(840, 632), dpad=(872, 632),
                  plug=(872, 600)),
    TONES=dict(open="accent", start="accent", shoulder="accent", a="a", b="b", c="c", dpad="dpad", plug="plug"),
)


def use(kind):
    """Sets this module's measurements to the kind's: saturn (the black Model 1, as above) or saturnjp (MK2's)."""
    global KIND
    KIND = kind
    if kind == "saturnjp":
        globals().update(MK2)


def lid_outline(segments=10):
    """The lid's plan (x, y), anticlockwise. The Model 1's: its front an arc bulging forward, its sides narrowing to
    its back. With LID's "sides" (the HST-3220's): its front half an ellipse, its sides straight, its back corners
    rounded."""
    if "sides" in LID:
        hw, front, back, sides, r = LID["x"][0], LID["front"], LID["back"], LID["sides"], LID["corner"]
        arc = [(-hw * math.cos(math.pi * k / segments), sides - (sides - front) * math.sin(math.pi * k / segments))
               for k in range(segments + 1)]
        corners = [(side * (hw - r) + r * math.cos(a), back - r + r * math.sin(a))
                   for side, a0 in ((1, 0.0), (-1, 90.0)) for a in [math.radians(a0 + 22.5 * j) for j in range(5)]]
        return arc + corners
    (fx, bx), front, back = LID["x"], LID["front"], LID["back"]
    side = front + 16.0                                  # where the front's arc meets the sides
    arc = [(-fx + 2 * fx * k / segments, side - 16.0 * math.cos(math.pi * (k / segments - 0.5)))
           for k in range(segments + 1)]
    return arc + [(bx, back), (-bx, back)]
