"""The CPS-3 card, Capcom's Impress cabinet running the board: the measurements and the clip's timing, shared by cps3_print.py (the printing and the
still screen), cps3_screens.py and cps3_video.py (the screen's video) and cps3.py (the model). Plain Python: Blender's Python imports it too.

The CP System III is Capcom's arcade board of 1996. Capcom brought the Impress out that same year, and the cabinet's flyer shows it running the board's
first game, Warzard. The flyer also gives its size (730 x 920 x 1460 mm, without the card on its top) and a small three-sided drawing, which set the
depths; an owner's two photographs of its front and its panel, the flyer's picture and a dealer's corner view, solved together, gave the rest (they agree
to about a pixel), and a seller's photograph the back. It is drawn as on the flyer: green and yellow controls, pink START buttons and the card on top.

Millimetres: x from the cabinet's middle (to the right), y back from the control panel's front, z up from the floor. The body is a stack of plans,
half_plan(z) at each height; the slopes have their own frames: x across, s up the slope from its foot; the panel's is x across and v up its lean.

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed
from model3_layout import along

ATLAS = 2048

# ---- The body: its plan at each height -------------------------------------------------------------------------------------

SIDE = 365.0                                   # half its width
LOW, DECK, SHOULDER, HIGH = 24.0, 700.0, 1318.0, 1388.0      # its foot, where the control panel meets the monitor, and where its shoulders begin and end
MONITOR = ((306.0, 720.0), (633.0, 1260.0))    # the monitor's black front: its foot and its top, (y, z)
DOOR = 274.0                                   # the front under the panel
FACE = [(DOOR, LOW), (DOOR, 655.0), (MONITOR[0][0], DECK), MONITOR[0], MONITOR[1], (711.0, HIGH)]
REAR = [(855.0, LOW), (855.0, 600.0), (920.0, 712.0), (920.0, 1000.0), (905.0, 1150.0), (863.0, 1290.0), (819.0, 1345.0), (717.0, HIGH)]      # its back
TURN = [(727.0, LOW), (727.0, 690.0), (898.0, 1000.0), (884.0, 1150.0), (842.0, 1290.0), (798.0, 1345.0), (715.0, HIGH)]      # where the sides turn in to it
BEHIND = [(322.0, LOW), (322.0, 690.0), (344.0, 1000.0), (344.0, HIGH)]      # half the back's width, given the way along() reads it
STATIONS = [LOW, 120.0, 250.0, 400.0, 520.0, 600.0, 655.0, DECK, 712.0, 720.0, 800.0, 880.0, 960.0, 1000.0, 1075.0, 1150.0, 1220.0, 1260.0, 1290.0, SHOULDER, 1338.0, 1356.0, 1371.0, 1382.0, HIGH]
BASE = dict(x=300.0, y=(292.0, 830.0), z=(4.0, LOW + 2.0))      # the dark plinth


def half_plan(z):
    """The body's right half at the height z, from the face's edge round to the back."""
    face, turn, rear, behind = (along(path, z) for path in (FACE, TURN, REAR, BEHIND))
    high = min(1.0, max(0.0, (z - 655.0) / (DECK - 655.0)))             # the corners are broad under the panel and a rail beside the monitor
    flat = 296.0 + (322.0 - 296.0) * high - 9.0 * max(0.0, (z - DECK) / (1260.0 - DECK))
    lip = 9.0 * high                                                    # the rail stands a little proud of the glass
    deep = min(74.0, max(1.0, (turn - face) * 0.45))
    over = max(0.0, (z - SHOULDER) / (HIGH - SHOULDER))                  # the shoulders are round
    wide = SIDE - 34.0 * (1.0 - math.sqrt(1.0 - 0.96 * over ** 2))
    nose = flat + (wide - flat) * (0.42 + 0.10 * high)
    return [(flat, face), (flat + 4.0, face - lip * 0.8), (nose, face - lip), (nose + (wide - nose) * 0.62, face + deep * 0.16), (wide - 2.5, face + deep * 0.48), (wide, face + deep),
            (wide, turn), ((wide + behind) / 2 + 8.0 * (1.0 - over), (turn * 0.45 + rear * 0.55)), (min(behind, wide - 2.0), rear)]


OPENING = dict(x=303.0, s=(22.0, 606.0), deep=24.0)                  # the hole in the monitor's front, its sides running in to the tube
SCREEN = dict(tube=(572.0, 424.0), bulge=13.0, s=321.0, depth=22.0)

# ---- The head: the speakers and the lit sign between them, and the card on top ------------------------------------------------

HEAD = dict(x=316.0, side=[(617.0, 1200.0), (647.0, 1312.0), (668.0, 1435.0), (692.0, 1455.0), (791.0, 1460.0), (812.0, 1356.0), (812.0, 1200.0)])      # (y, z); cut off level with the monitor's top
SPEAKERS = dict(slope=((647.0, 1312.0), (668.0, 1435.0)), x=(109.0, 313.5), s=(1.0, 124.0), out=5.0)
NOSE = dict(x=105.0, side=[(648.0, 1296.0), (632.0, 1302.0), (630.0, 1306.0), (632.5, 1400.0), (648.0, 1424.0), (668.0, 1438.0), (680.0, 1438.0), (680.0, 1296.0)])      # the block the sign is on
SIGN = ((628.6, 1309.0), (631.1, 1396.0))      # the lit sign's foot and top
MARK = (0.0, 1284.0, 25.0, 8.0)                # the maker's oval over the monitor: its middle (x, z), its half width and half height
CARD = dict(foot=(686.0, 1452.0), lean=-25.0, high=345.0, half=(292.0, 249.0), thick=4.0)      # it leans out over the player; its half width at foot and top

# ---- The control panel, in its own frame: (x, v) -----------------------------------------------------------------------------

SLOPE = math.atan(0.11)                        # its lean
PANEL_Z = 686.0                                # its top's height at its front edge
TOP = 0.0                                      # its top, in its own frame (the kit's name)
PANEL_RINGS = [(-58.0, 30.0), (-54.0, 14.0), (-40.0, 3.0), (-28.0, 0.0), (-16.0, 0.0), (-6.0, 4.0), (0.0, 13.0)]      # how far under its top, and how far inside its outline


def panel_outline(inset):
    """The control panel's outline, inset all round but at its back: anticlockwise from above, from its back left."""
    w, r = SIDE - 1.0 - inset, 46.0 - inset * 0.5
    corner = [(w - r + r * math.sin(a), 21.0 + inset + r - r * math.cos(a)) for a in (math.radians(18 * k) for k in range(1, 6))]
    right = [(0.0, inset), (160.0, 3.0 + inset), (290.0, 15.0 + inset)] + corner + [(w, 200.0), (w, 330.0)]
    return [(-x, y) for x, y in reversed(right[1:])] + right


STICKS = dict(p1=(-258.0, 93.0), p2=(119.0, 93.0), washer=20.0, shaft=5.0, ball=17.5, high=52.0, pivot=30.0)
BUTTONS = dict(p1=[(-176.0, 99.0), (-139.0, 113.0), (-101.0, 113.0), (-177.0, 63.0), (-141.0, 77.0), (-102.0, 77.0)],
               p2=[(203.0, 99.0), (239.0, 113.0), (278.0, 113.0), (203.0, 63.0), (239.0, 77.0), (279.0, 77.0)],
               start=[(-33.5, 124.0), (30.0, 124.0)], rim=17.0, cap=12.4, start_rim=14.0, start_cap=10.0, high=8.0)
BORDER = (-267.0, 217.0, 161.0, 247.0)         # the strip behind, for a game's instructions
COIN = dict(plate=(253.0, 275.0, 189.0, 238.0), high=2.5, at=(264.0, 213.0), slot=(3.4, 30.0), money=34.0)     # a 100 yen coin is 22.6 mm across, and is
# drawn half as large again, to be seen
REJECT = (292.0, 244.0)                        # the button that gives a stuck coin back

# ---- The doors, and the sides' stripe -----------------------------------------------------------------------------------------

DOORS = [(-305.0, 29.0, 62.0, 585.0, 12.0), (76.0, 303.0, 320.0, 585.0, 12.0), (76.0, 303.0, 62.0, 291.0, 12.0)]      # x0, x1, z0, z1, corner radius
LOCKS = [(-139.0, 520.0), (107.0, 432.0), (106.0, 175.0)]
RETURN = (225.0, 286.0, 335.0, 391.0)          # the coin return: x0, x1, z0, z1
STRIPE = ((440.0, 774.0), (784.0, 1328.0))     # from its foot to its top, (y, z)
BOW = 16.0                                     # how far its middle is out from the line between them, towards the front
WORD = (168.0, 512.0)                          # where the cabinet's name is on it, from its foot
OVAL = (505.0, 243.0, 34.0, 16.0)              # the maker's oval low on the right side: its middle (y, z), half width and half height

# ---- The print ------------------------------------------------------------------------------------------------------------------

COLOURS = dict(white=(227, 226, 220), flank=(199, 198, 193), ledge=(20, 23, 27), black=(22, 23, 27), rubber=(26, 26, 29), steel=(140, 142, 146), money=(176, 176, 172),
               green=(40, 168, 62), greenrim=(28, 122, 46), yellow=(248, 196, 30), yellowrim=(206, 152, 14), pink=(238, 92, 138), pinkrim=(196, 62, 106))
REGIONS = dict(panel=(4, 4, 1440, 560), card=(4, 570, 1180, 690), stripe_right=(4, 1266, 1380, 150), stripe_left=(4, 1420, 1380, 150), sign=(1190, 570, 560, 260), monitor=(1190, 836, 520, 420),
               doors=(4, 1576, 560, 464), back=(570, 1576, 300, 464), speaker=(1450, 4, 430, 280), mark=(1450, 290, 260, 124))
# Wider than the faces they're for, so that what's beside them in the print doesn't show along an edge when the launcher shrinks it
VIEWS = dict(panel=(-345.0, 345.0, 18.0, 284.0), card=(-296.0, 296.0, 0.0, 346.0), stripe_right=(-6.0, 660.0, -34.0, 42.0), stripe_left=(-6.0, 660.0, -34.0, 42.0), sign=(-106.0, 106.0, -10.0, 97.0),
             monitor=(-350.0, 350.0, -26.0, 657.0), doors=(-330.0, 330.0, LOW, 612.0), back=(-370.0, 370.0, LOW, HIGH), speaker=(97.0, 326.0, -11.0, 136.0),
             mark=(-40.0, 40.0, -20.0, 20.0))
SWATCH_AT = (880, 1580)                                               # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows ----------------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (384, 224)                             # what the board drew
SCREEN_PX = (640, 480)                         # the video's frame, the tube's 4:3
COIN_SHOWN, COIN_IN = (20, 28), (34, 48)       # the coin comes up over its slot, then drops in
CREDIT = 49
START = 72                                     # START goes down
PLAY = (78, 334)                               # the game, from the flash after START
TITLE = (334, 354)                             # back to the title
READY, GO = (84, 104), (104, 118)              # the duel's words
# The duel, on the 1P stick and three buttons: the swordswoman answers each
SLASHES = [128, 138, 240]
RISES = [168, 254]
SPINS = [183, 254]
LEANS = [(110, 0.0), (113, 1.0), (124, 1.0), (127, 0.0), (144, 0.0), (147, -1.0), (157, -1.0), (160, 0.0), (161, 0.0), (163, 1.0), (167, 1.0), (170, 0.0), (206, 0.0), (209, -1.0), (221, -1.0),
         (224, 0.0), (226, 0.0), (229, 1.0), (238, 1.0), (242, 0.0), (248, 0.0), (250, 1.0), (254, 1.0), (258, 0.0)]
PULLS = [(144, 0.0), (147, -1.0), (152, -1.0), (156, 0.0), (226, 0.0), (229, -1.0), (234, -1.0), (238, 0.0), (246, 0.0), (249, 1.0), (252, 0.0)]


def stick(f):
    """Where the 1P stick is at frame f: (across, towards the player), each -1 to 1. The swordswoman follows it."""
    return keyed(LEANS, f), keyed(PULLS, f)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
