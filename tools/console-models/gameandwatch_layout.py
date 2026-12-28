"""The Game & Watch's measurements, shared by gameandwatch_print.py (which draws its printing), gameandwatch_video.py (which draws the
game on its two screens) and gameandwatch.py (which builds it). Plain Python: Blender's Python imports it too.

A Game & Watch Multi Screen in Donkey Kong II's brown and cream (JR-55, 1983), open, a made-up game, Odyssey, on it. Millimetres. The
lower half: x from its middle, y back from its cream face's front edge, z up from that face. The upper half is given in its own frame:
x, v out from the hinge's axis, w off the axis towards the viewer; it stands OPEN degrees up from lying flat. One adjustment solved the
cameras of four photographs of open ones on Wikimedia Commons with the two faces, the hinge's axis and each one's opening (medians 1.0
to 1.8 pixels of 1,280); flattened onto each face, they gave every place below, to about 0.3 mm. The scale is the 115 mm two museums
give for the width of another Multi Screen, Donkey Kong (the Victoria and Albert Museum, Museums Victoria): its depth, shut, then comes
out at 73.6 (75 and 73). A photograph of a shut one gave the halves' heights, 9.3 and 9.6, and one of the front right corner the same.

The lid stands 41, 47, 76 and 77 degrees up from flat in those photographs, 21 in one of a museum's case.

Two textures: gameandwatch_print.png (REGIONS: the faces, the lid's plate and the underside, those two lying on their sides) and the
screens' (VIDEO: both in one picture, the upper above the lower). A region is (x, y, width, height) in pixels.
"""

from clamshell_layout import stacked

HALF = 57.4                                     # half its width
OPEN = 62.0                                     # the lid, up from flat

# ---- The lower half -------------------------------------------------------------------------------------------------------------
FACE = dict(x=55.55, y=(0.0, 64.85), r=0.9)     # the cream face, sunk in the brown rim
RIM = 0.5                                       # how far the rim stands over it
FRONT, BACK = -2.7, 65.3                        # the case's ends at the rim
MIDDLE = dict(x=32.6, y=66.2)                   # between the hinge's barrels the cream runs on
LIP = dict(z=-1.5, over=0.8)                    # the front's rim, standing out over the wall under it
FOOT = dict(z=-8.3, front=(2.6, -5.6), back=(3.9, -3.9), side=0.6)      # its underside; the bevels up to its ends: how far in, from how high
PLINTH = dict(z=-9.1, x=55.6, y=(1.8, 60.2))
NOTCH = dict(x=6.4, deep=1.7, z=-4.6, tongue=3.5)       # where the latch goes, in the front's rim

SCREEN = dict(half=26.6, r=0.7, bevel=1.1, down=1.0, under=1.9)         # both screens' windows: how far the bevel's edge and the LCD lie under the face
LOWER_LCD = (17.0, 51.4)                        # y
RIDGE = dict(x=27.6, y=(55.4, 56.4))            # the moulded line behind it

SHEETS = dict(left=(-54.2, -30.7), right=(30.7, 54.2), y=(1.3, 63.3), r=0.9)            # the two printed metal sheets
BROWN = dict(edge=52.4, inner=33.3, kink=(34.0, 27.3), r=1.2)           # the brown on them: down to the kinks, then a strip along the outside
BADGE = dict(x=(-48.6, -35.95), y=(46.2, 57.0), r=0.6)
DPAD = dict(at=(-41.9, 18.0), arm=8.0, half=2.95, well=0.35, collar=0.85, up=2.6)
JUMP = dict(at=(41.85, 18.05), r=3.95, collar=4.95, up=1.5, press=0.9)
SMALL = dict(x=40.9, y=dict(game_a=56.2, game_b=48.7, time=41.1), size=(5.2, 3.0), collar=(6.9, 4.7), up=1.1, press=0.6)
HOLES = dict(alarm=(48.2, 52.4), acl=(48.2, 44.9))
HOLE = 0.85
PLATE = dict(half=14.75, y=(5.1, 11.0), rim=1.15)                       # Nintendo's
WORDS = dict(controller=(-41.9, 6.3, 16.3), jump=(41.85, 10.2, 6.6), game_a=(40.9, 52.4, 8.0), game_b=(40.9, 44.9, 8.0), time=(40.9, 37.4, 4.5),
             alarm=(48.3, 49.6, 4.1), acl=(48.3, 42.1, 2.3))            # each word's middle and its width

# ---- The upper half, in its own frame -------------------------------------------------------------------------------------------
AXIS = (67.3, 0.6)                              # the hinge's (y, z)
UP = -0.5                                       # its cream face, w
LID = dict(v=(2.0, 70.0), side=-5.6, back=-9.5, bevel=4.3, frame=0.7, sunk=0.35)       # its ends; its walls down to a wide bevel, and the plate let into its back
LID_FACE = (2.45, 67.3)                         # the cream, v
LID_MIDDLE = 1.5                                # between the barrels it runs on to here
UPPER_LCD = (17.3, 51.9)
TITLE = dict(half=14.8, v=(57.4, 63.4), up=0.25)
SCREWS = [(-27.65, 58.35), (27.65, 58.35), (-42.35, 12.1), (42.35, 12.1)]
SCREW = dict(r=1.5, well=2.3, down=1.1)
TRAYS = dict(x=(33.2, 52.8), v=(5.4, 65.2), step=35.0, deep=2.4, shallow=0.9, slope=0.9)      # room for the keys when it shuts
GROOVE = dict(x=(30.7, 54.3), v=(4.0, 66.0))    # the line round them
LATCH = dict(x=6.1, v=(69.4, 71.3), w=(-6.2, 4.0), hook=1.0)

HINGE = dict(r=2.55, end=57.5, split=45.7, inner=33.2, pin=(29.4, 1.6), bore=1.5)
RIBBON = dict(x=29.3, stripes=(-25.0, 25.0), count=34)

# ---- The pose and the light in it ------------------------------------------------------------------------------------------------
# Cream plastic burns out under the launcher's lights, and they turn it lilac: it is darkened and tinted by the way it faces on the card.
YAW, PITCH = -9.0, 43.0
LAMPS = (((-0.2, -0.9, 0.39), 0.34, 1.2), ((0.0, -0.9, -0.44), 0.19, 2.0), ((0.9, -0.3, 0.3), 0.12, 1.5), ((-0.5, 0.1, 0.86), 0.10, 1.5), ((0.0, 0.0, -1.0), 0.20, 3.0))
AMBIENT = 0.35


def plastic(n):
    """How much of its colour plastic shows where it faces n, one of the card's own directions."""
    return min(1.0, AMBIENT + sum(power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp for lamp, power, sharp in LAMPS))


def cast(n):
    """The tint that takes the launcher's lights' own colours back out: blue from above, on the lower half; violet on the lid, which looks
    a little down."""
    down = min(1.0, max(0.0, (0.73 - n[2]) / 0.99))
    return tuple(a + (b - a) * down for a, b in zip((1.0, 0.976, 0.81), (0.923, 1.0, 0.80)))


# ---- The textures ----------------------------------------------------------------------------------------------------------------
ATLAS = 2048
VIEWS = dict(lower=(-56.0, 56.0, -0.5, 66.5), upper=(-56.0, 56.0, 1.2, 68.0), lid=(-53.2, 53.2, 6.7, 66.1), under=(-56.0, 56.0, 1.4, 60.6),
             dpad=(-8.2, 8.2, -8.2, 8.2), screw=(-1.7, 1.7, -1.7, 1.7), ribbon=(-30.0, 30.0, 0.0, 4.0))             # x0, x1 and up: y0, y1
REGIONS = dict(lower=(8, 8, 1456, 871), upper=(8, 903, 1456, 868), lid=(1492, 8, 535, 958), under=(1492, 992, 414, 784),
               dpad=(8, 1800, 213, 213), screw=(248, 1800, 96, 96), ribbon=(372, 1800, 900, 60))
ON_SIDE = ("lid", "under")                      # these lie on their sides: across them runs down the texture
SWATCHES = {name: (400 + 64 * k, 1920) for k, name in enumerate(("brown", "cream", "well", "dark", "key", "rubber", "metal", "steel", "white", "bore"))}

LCD_PX = (212, 138)                             # one screen: 4 pixels a millimetre, each 2 of the video's
VIDEO = stacked(LCD_PX, LCD_PX)

# ---- What it plays ---------------------------------------------------------------------------------------------------------------
FPS, LENGTH = 30, 300
PRESS, START, TICK = 22, 30, 8                  # GAME A; the game's first tick, and how long each lasts
SHUT, SHUT_AT, OPENS, OPENED = 234, 247, 254, 276                       # the lid's snap shut and open

# Each tick: the explorer's place, the lower screen's rocks, the upper's, the saucer's place, the rocket's state and the score.
TICKS = [
    ("low_1", (), (), 3, "stands", 0), ("low_2", (), ("fall_3a",), 3, "stands", 0), ("low_2", (), ("fall_3b",), 2, "stands", 0),
    ("low_3", ("drop_a",), (), 2, "stands", 0), ("low_3", ("drop_b",), ("fall_3a",), 3, "stands", 0), ("low_3", ("roll_4",), ("fall_3b",), 2, "stands", 0),
    ("leap_3", ("roll_3", "drop_a"), (), 1, "stands", 0), ("leap_3", ("roll_2", "drop_b"), (), 1, "stands", 1), ("low_3", ("roll_1", "roll_4"), ("fall_1a",), 1, "stands", 1),
    ("leap_3", ("roll_3",), ("fall_1b",), 2, "stands", 1), ("leap_3", ("roll_2",), ("land_1",), 2, "stands", 2), ("low_4", ("roll_1",), (), 3, "stands", 2),
    ("low_5", (), (), 3, "stands", 2), ("climb_1", (), ("fall_2a",), 2, "stands", 2), ("climb_2", (), ("fall_2b",), 1, "stands", 2),
    ("climb_3", (), ("land_2",), 1, "stands", 3), ("high_4", (), ("land_3",), 1, "stands", 3), ("hop_4", (), ("land_4",), 2, "stands", 3),
    ("high_3", (), (), 2, "stands", 4), ("high_2", (), (), 3, "stands", 4), ("high_1", (), (), 3, "stands", 4),
    ("aboard", (), (), 3, "lights", 4), ("aboard", (), (), 3, "burns", 4), ("away", (), (), 2, "climbs", 9), ("away", (), (), 1, "climbs", 14),
]
PADS = {"low": (1, 0), "high": (-1, 0), "climb": (0, 1)}                # which way the +Control Pad is pressed for each kind of step
