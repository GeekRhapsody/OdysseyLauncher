"""The Virtual Boy's measurements, shared by virtualboy_print.py (which draws its printing and screens) and virtualboy.py and
virtualboy_pad.py (which build it). Plain Python: Blender's Python imports it too.

The Virtual Boy (VUE-001, 1995) on its stand, a cartridge in it and its controller plugged in in front of it. Three frames, all in
millimetres, x to the right from in front, y back, z up: the unit's (y from about its front, z from a little over its keel), the
stand's (on the table, under its joint), which is the card's too, and the controller's face's (x across it, y up it, z out of it).

One adjustment solved the cameras of six photographs of the unit together with 21 points, each mirrored in its other half: four of
Evan-Amos's on Wikimedia Commons (from the front left and the front right, straight from behind and from below) and two of iFixit's
teardown (guide 3540: from above and from below), to a median of 2 to 4 pixels of 2400 and 3840 (about a third of a millimetre).
Scaled by Nintendo's 10 inches (254 mm) across its badges, it comes out 112 mm deep without the eye shade (published: 4.3 inches, 109 mm).
The faces were then read off in millimetres from the photographs flattened onto them. The stand is off his two photographs of it and
the two of the whole console, solved the same way: the unit sits level on it, within 2 degrees in both, at STAND_AT. The controller is
off four photographs, its size by where its grips stand on the stand's table in two of them, which agree within 1.5%.

The unit: the red shell (SHELL: at each station round it, its lower edge, its crest, and the heights of its lower edge and of the
ridge along it, which climbs from the V in the middle of the front to the back of the sides), the black rim and base under it, its
keel with the cartridge's slot, the black speaker panels at the back of its sides with Nintendo's badges, the focus slider and the IPD
dial on its top, and at the back the eye shade round the two windows.

The texture is ATLAS square (REGIONS): the controller's face, what the windows show, VIRTUAL BOY on the red, Nintendo's oval, and
swatches. A region is (x, y, width, height) in pixels.
"""

import math

import mega_drive_layout as light
from xbox_layout import linear, srgb

ATLAS = 1024

# ---- The red shell -----------------------------------------------------------------------------------------------------------
# Round its right half from the middle of the front to the middle of the back: its lower edge (x, y), its crest (x, y) where its face
# would meet the top, the height of its lower edge and of the ridge, how far the face under the ridge leans in for each millimetre up,
# and the radius of its crest.
SHELL = [
    ((0.0, -4.9), (0.0, 16.0), 31.0, 41.2, 0.35, 3.0), ((2.6, -4.9), (2.6, 16.0), 30.7, 40.9, 0.34, 3.0), ((5.5, -4.9), (5.5, 16.0), 29.4, 39.7, 0.32, 3.0),
    ((12.0, -4.8), (12.0, 16.1), 26.2, 36.7, 0.28, 3.0), ((17.5, -4.7), (17.5, 16.2), 23.5, 34.2, 0.26, 3.0), ((20.6, -4.65), (20.6, 16.3), 22.1, 32.9, 0.25, 3.0),
    ((23.6, -4.6), (23.6, 16.4), 21.4, 32.3, 0.24, 3.0), ((27.5, -4.4), (27.5, 16.6), 21.3, 32.2, 0.24, 3.0), ((34.0, -4.0), (34.0, 16.9), 21.3, 32.3, 0.23, 3.0),
    ((50.0, -2.4), (50.0, 18.0), 21.5, 33.2, 0.22, 3.0), ((62.0, -0.4), (62.0, 19.1), 21.8, 34.0, 0.22, 3.0), ((75.0, 2.6), (75.0, 20.6), 22.2, 35.0, 0.22, 3.0),
    ((88.0, 6.2), (88.0, 22.7), 22.8, 36.4, 0.22, 3.2), ((92.2, 7.8), (91.9, 23.4), 23.0, 37.0, 0.22, 3.4), ((100.0, 10.0), (97.8, 25.0), 23.2, 39.0, 0.20, 3.8),
    ((108.0, 14.0), (102.9, 28.6), 23.3, 41.8, 0.18, 4.2), ((113.7, 20.2), (106.3, 33.8), 23.4, 44.8, 0.16, 4.6), ((117.5, 28.0), (108.1, 40.6), 23.6, 48.0, 0.145, 5.0),
    ((119.4, 36.4), (108.8, 49.0), 23.9, 51.3, 0.135, 5.2), ((120.2, 45.0), (109.0, 57.0), 24.2, 54.6, 0.135, 5.2), ((120.0, 53.0), (109.2, 65.0), 24.5, 57.5, 0.135, 5.2),
    ((119.2, 60.5), (109.3, 73.0), 24.8, 59.8, 0.12, 5.2), ((117.0, 70.0), (109.4, 82.0), 25.5, 60.2, 0.10, 5.2), ((116.0, 90.0), (109.5, 92.5), 27.0, 60.2, 0.10, 5.0),
    ((114.6, 97.2), (109.2, 97.6), 27.6, 60.2, 0.05, 3.0), ((112.4, 99.4), (107.4, 99.4), 18.0, 60.2, 0.0, 2.6), ((97.0, 98.9), (97.0, 99.4), 18.0, 60.2, 0.0, 2.4),
    ((90.4, 98.6), (90.2, 99.2), 18.0, 60.2, 0.0, 2.2), ((88.7, 97.4), (88.6, 97.8), 18.0, 60.2, 0.0, 1.8), ((88.4, 94.2), (88.4, 94.2), 18.0, 60.2, 0.0, 1.6),
    ((60.0, 94.2), (60.0, 94.2), 18.0, 60.2, 0.0, 1.6), ((30.0, 94.2), (30.0, 94.2), 18.0, 60.2, 0.0, 1.6), ((0.0, 94.2), (0.0, 94.2), 18.0, 60.2, 0.0, 1.6)]
LEDGE = 1.7                                                      # the ridge stands this far out of the face over it
TOP = (72.05, 0.1306)                                            # the top: its height at y = 0, and how it climbs to the back
PRINT_ROWS = (51.0, 68.5)                                        # the heights the front's face is cut at, round VIRTUAL BOY
LOGO = dict(view=(-88.0, -34.0), bleed=(-89.0, -33.0, 50.6, 68.9), x=(-84.6, -37.0), z=(53.9, 65.3))
SEAMS = dict(x=91.9, back=88.5)                                  # the joints in the shell, at each side

# ---- The black under it -------------------------------------------------------------------------------------------------------
# The base's outline from station 20 of SHELL on (as far as there it is the shell's own), and the height of the top of its rim.
REAR_RIM = [((121.2, 53.0), 24.6), ((121.5, 70.0), 25.6), ((121.6, 90.0), 26.8), ((121.6, 101.6), 27.6), ((120.4, 105.4), 28.0), ((117.0, 106.7), 28.0),
            ((101.0, 108.4), 28.0), ((90.6, 108.4), 28.0), ((88.2, 107.2), 28.0), ((87.4, 104.0), 26.0), ((82.0, 103.6), 20.4), ((56.0, 103.6), 20.4), ((29.5, 103.6), 20.4),
            ((18.6, 97.2), 20.4), ((9.0, 95.8), 20.4), ((0.0, 95.4), 20.4)]
BASE = (13.3, 0.058)                                             # its underside: its height at y = 0, and how it climbs to the back
VEE = dict(top=22.4, slope=0.47, half=21.5, back=(1.0, 11.0))    # the V under the front, running out over y = back
KEEL = dict(half=60.0, y=(30.0, 92.5), z=(-10.6, -8.4), foot=(36.6, 60.0, 13.6), low=-12.6, wall=(5.0, 12.0, -1.6))
CARTRIDGE = dict(half=35.6, y=(16.0, 27.0), z=(-12.0, 4.0))
PLATES = dict(x=(64.0, 98.6, 110.0), y=(60.0, 92.0), low=9.6)    # the two blocks beside the keel: their bottoms' x, and the foot of their slopes
CLIP = dict(half=22.5, y=(59.0, 97.0), z=(-16.0, -8.0))
PORT = dict(at=(-95.0, 42.0), size=(25.0, 17.0))                 # the controller's port in the base

# ---- The sides and the back ---------------------------------------------------------------------------------------------------
PANEL = dict(plan=[(48.6, 24.6), (59.6, 56.4), (59.0, 59.4), (57.2, 61.2), (80.6, 71.8), (99.6, 72.3), (101.8, 71.3), (104.4, 67.4), (105.8, 57.0), (107.5, 41.0), (106.9, 28.2)], inner=102.4, outer=((24.6, 121.7), (72.0, 116.6)))
VENTS = dict(x=106.5, z=(57.2, 53.0, 48.8, 44.6, 40.4, 36.2), high=1.9)
BADGE = dict(at=(80.0, 38.8), size=(36.0, 16.6), face=(27.0, 9.6), x=(119.0, 122.4, 127.0))
EAR = dict(x=(87.6, 102.6), split=46.4, top=71.8, back=((17.6, 103.0), (22.5, 104.8), (28.0, 106.9), (41.0, 107.5), (57.0, 105.8), (67.4, 104.4), (71.8, 101.6)))
HOOD = dict(line=[(87.0, 57.0), (85.6, 63.0), (82.6, 69.2), (77.6, 75.4), (70.8, 80.6), (62.6, 83.6), (54.0, 84.8), (44.0, 85.0), (36.0, 85.0)], y=(93.0, 103.0), thick=2.0)
FRAME = dict(y=100.4, outline=(148.0, 54.0, 25.0, 48.5), window=((6.6, 51.0), (35.4, 61.0), 3.0), deep=5.0)     # the panel round the windows
POST = dict(r=4.9, top=47.8, y=101.0)                            # the bar between them, and under it the hollow for the nose
NOSE = [(-17.4, -6.0), (-15.6, 14.0), (-12.0, 25.0), (-6.4, 29.6), (0.0, 30.8), (6.4, 29.6), (12.0, 25.0), (15.6, 14.0), (17.4, -6.0)]

# The eye shade: round its right half from the middle of its top to the edge of the gap for the nose, where it leaves the unit (x, z) and
# its rim (x, y, z).
SHADE = [((0.0, 84.4), (0.0, 119.0, 88.0)), ((18.0, 84.4), (19.0, 121.0, 88.2)), ((34.0, 84.4), (35.0, 127.0, 88.0)), ((48.0, 84.0), (49.0, 137.0, 86.4)),
         ((60.0, 81.8), (60.6, 149.0, 83.6)), ((69.5, 77.0), (69.6, 161.0, 77.0)), ((77.0, 69.0), (75.2, 170.0, 68.4)), ((81.4, 58.0), (77.6, 174.6, 57.6)),
         ((82.6, 46.0), (78.2, 172.0, 46.4)), ((80.8, 35.0), (76.8, 164.0, 36.6)), ((76.0, 26.4), (73.6, 159.0, 28.4)), ((68.0, 20.6), (66.0, 151.0, 21.4)),
         ((56.0, 18.4), (55.0, 145.0, 16.8)), ((42.0, 18.0), (41.0, 140.0, 14.8)), ((28.0, 18.0), (27.0, 136.0, 14.8)), ((19.6, 19.0), (18.6, 131.0, 16.4))]
SHADE_ROWS = ((0.0, 0.0), (0.10, 1.6), (0.24, 2.4), (0.40, 0.4), (0.52, -1.0), (0.66, 0.2), (0.88, 0.8), (1.0, 0.0))      # its waist: how far out it is, along it
SHADE_THICK = 3.0

# ---- The top ------------------------------------------------------------------------------------------------------------------
DECK = dict(foot=[(17.0, 21.0), (22.0, 22.6), (25.6, 25.8), (32.0, 36.4), (41.6, 58.0), (41.6, 72.0), (39.0, 104.0), (35.6, 106.8), (24.0, 104.8), (12.0, 103.4), (0.0, 103.0)],
            rim=[(14.4, 24.0), (19.4, 25.4), (23.0, 28.6), (29.4, 39.0), (39.6, 59.6), (39.6, 72.0), (36.6, 102.6), (34.0, 105.0), (23.0, 103.0), (11.5, 101.7), (0.0, 101.3)],
            low=83.6, height=(84.5, 0.069))                      # the raised deck: its outline at its foot and at its rim; its height at y = 24.5, its climb
FLANGE = dict(x=(36.8, 41.4), at=(71.5, 80.5), r=13.2)           # the discs at the focus slider's ends
SLIDER = dict(x=(-22.0, 26.5), r=13.0, ridge=(-0.4, 5.0, 15.8), bar=10.4)
WINGS = [(40.0, 71.5, 12.6, 7.0), (50.0, 71.4, 12.4, 6.8), (60.0, 71.1, 11.8, 6.2), (70.0, 70.5, 10.8, 5.4), (78.0, 69.8, 9.2, 4.4), (84.0, 69.2, 6.9, 3.2), (87.6, 68.8, 4.2, 2.0), (89.4, 68.6, 1.4, 0.7)]
WING_SKIRT = 1.2                                                 # x, the middle's y, half its width, its height over the top and this
DIAL = dict(at=(0.0, 40.0), base=[(19.6, 3.4), (19.6, -3.0), (6.0, -11.4), (-6.0, -11.4), (-19.6, -3.0), (-19.6, 3.4), (-6.0, 11.4), (6.0, 11.4)], high=2.8, bar=((18.0, 3.7), (15.5, 2.6)), top=10.8)
TABS = dict(x=(15.6, 30.0), top=(17.5, 27.8), y=(93.6, 98.6), high=3.6)

# ---- The stand, in its own frame ----------------------------------------------------------------------------------------------
STAND_AT = (0.0, -50.7, 234.6)                                   # the unit's frame's origin in it
PIVOT = (0.0, 29.3, 199.4)                                       # where the unit turns and tilts: the middle of the stand's barrel
BARREL = dict(at=(29.3, 199.4), r=13.8, x=(-17.6, 13.0), latch=(12.6, (10.0, 30.0), (184.6, 213.0)), knob=((13.0, 26.0, 4.6), (26.0, 37.4), (14.0, 5.6)), nut=((-27.0, -17.6), 3.6))
BRACKET = dict(line=[(15.0, 190.0), (14.0, 176.0), (11.0, 171.4), (6.0, 167.2), (2.4, 152.0)], half=(14.0, 14.6), thick=2.2, tab=(33.0, 172.0))
JOINT = dict(at=(0.0, 0.0, 156.0), lean=12.0, deep=(-8.0, 7.0), outline=[(20.6, -5.0), (20.0, 2.0), (18.0, 7.6), (14.4, 11.4), (9.0, 13.0), (-9.0, 13.0), (-14.4, 11.4), (-18.0, 7.6), (-20.0, 2.0), (-20.6, -5.0),
             (-14.0, -10.4), (-7.0, -12.8), (7.0, -12.8), (14.0, -10.4)])
LEG = dict(top=(10.8, 1.0, 146.0), s1=(48.2, -26.8, 95.2), s2=(87.2, -54.8, 41.5), bend=(112.6, -72.6, 6.4), foot=(114.6, -66.0, 2.4), rise=(108.6, -45.0, 3.4), s3=(102.7, -22.8, 5.5),
           s4=(84.3, 48.3, 7.0), tip=(59.0, 147.1, 7.6), wire=2.3, sleeve=4.1, ball=(7.6, 4.2, 27.0), web=2.2)

# ---- The controller, in its face's frame ----------------------------------------------------------------------------------------
LOBE = dict(big=(48.3, 3.7, 21.8), small=(21.5, -9.0, 16.5), over=1.5, under=-15.0)
PADS = dict(at=(48.2, 3.2), arm=3.5, reach=10.2, high=3.4)
BUTTONS = dict(select=(-29.9, -4.6), start=(-18.4, -10.0), b=(18.1, -9.9), a=(29.3, -4.6))
BUTTON = (4.35, 3.0)
BLOCK = dict(half=(22.0, 26.0), y=(12.4, -41.0, -52.6), slope=5.2, under=-12.0)      # the middle: its top edge, the fold, its foot
PACK = dict(half=26.6, y=(2.0, -53.0), z=(-39.0, -11.0))
GRIPS = [(49.0, -2.0, -8.0, 15.0, 7.0), (50.0, -11.0, -8.8, 13.6, 8.2), (51.6, -19.0, -9.6, 11.2, 9.2), (53.4, -27.0, -10.4, 10.0, 10.0), (55.6, -36.0, -11.4, 10.3, 11.0), (57.8, -46.0, -12.4, 11.2, 12.0),
         (59.2, -57.0, -13.4, 11.9, 12.7), (59.8, -68.0, -14.2, 12.0, 12.8), (59.4, -78.0, -14.9, 11.4, 12.2), (58.8, -86.0, -15.4, 10.0, 10.8), (58.2, -92.0, -15.8, 7.8, 8.4), (57.7, -95.6, -16.0, 5.0, 5.4), (57.5, -97.2, -16.0, 2.2, 2.4)]       # the middle's x, y, z; half its width, half its depth
SWITCH = dict(at=(0.0, 4.4), size=(18.0, 4.6))
PAD_VIEW = (-72.0, 72.0, -56.0, 27.0)
PAD_AT = dict(at=(-22.0, -92.0), turn=26.0, lean=19.0)           # the middle of its foot on the table, how it is turned and leant back

# ---- The cable ------------------------------------------------------------------------------------------------------------------
# From the plug in the unit's port, which rides with it, to the controller: a chain of short links that follows the unit round, each as
# long as its share of the cable at its longest and lapping over the next when it is shorter (the launcher moves and turns a part but
# doesn't stretch it). hang: how far it hangs straight down from the plug, with the unit at rest and, less, halfway round; lead:
# how far it stands up from the controller at rest, and which way it leaves it with the unit round, to pass the stand's joint on its right.
PLUG = dict(size=(25.0, 15.0), body=(15.0, -4.0), boot=((14.0, 9.0), -13.0), choke=((21.0, 16.0), (-27.0, -62.0)))      # heights in the unit's frame
CABLE = dict(r=2.3, links=16, hang=(88.0, 26.0), lead=(90.0, (60.0, 34.0, 66.0)))

# ---- The light ------------------------------------------------------------------------------------------------------------------
# The black parts are black on a dark grid and stay black: what a studio's lamps would leave on them, seen as the card is turned, is in
# their vertex colours and their printing, as the PlayStation 2's and the Jaguar's is.
VIEW = (-20.0, 30.0)                                             # degrees: the right side to the viewer, the top tipped up
LAMPS = (((-0.25, 0.90, 0.36), 0.036, 4.0), ((-0.45, 0.80, 0.40), 0.085, 22.0), ((0.05, 0.45, 0.89), 0.060, 20.0), ((0.72, 0.52, 0.46), 0.100, 16.0),
         ((0.05, -0.20, 0.98), 0.036, 14.0), ((0.92, -0.10, 0.36), 0.060, 8.0))
BOXES = (((-0.42, 0.90, 0.10), 0.90, 0.30), ((0.50, 0.80, -0.30), 0.95, 0.26))
SATIN = (176, 184, 200)


def lit(n, view=VIEW, share=1.0):
    """The colour of a black satin face looking along n, as the printing has it."""
    v = light.sheen("body", light.seen(n, *view), BOXES, LAMPS) * share
    return tuple(srgb(linear(c / 255.0) * v) for c in SATIN)


def pad_out():
    """The way out of the controller's face, where it stands."""
    turn, lean = math.radians(PAD_AT["turn"]), math.radians(PAD_AT["lean"])
    return math.sin(turn) * math.cos(lean), -math.cos(turn) * math.cos(lean), math.sin(lean)


# ---- The texture ----------------------------------------------------------------------------------------------------------------
SCREENS = ("boot", "title", "game_1", "game_2")
REGIONS = dict(face=(0, 0, 1024, 590), **{name: (256 * k, 596, 252, 146) for k, name in enumerate(SCREENS)}, logo=(0, 750, 640, 207), oval=(648, 750, 372, 112))
TONES = ("body", "gloss", "red", "grey", "dark", "gap", "cloth", "fold", "glass", "pale", "cart", "rubber", "seam")
SWATCHES = {name: (16 + 34 * k, 988) for k, name in enumerate(TONES)}
COLOURS = dict.fromkeys(("satin", "matte", "red", "screen"), "#FFFFFF")
INK, RED, GREY = (58, 46, 52), (206, 14, 24), (98, 103, 114)

FPS = 30
LENGTH = 300                 # 10 s
