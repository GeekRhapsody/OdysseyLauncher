"""The Type X's card, Taito's Vewlix F cabinet running the board: the measurements and the clip's timing, shared by typex_print.py (the printing and the
still screen), typex_screens.py and typex_video.py (the screen's video) and typex.py (the model). Plain Python: Blender's Python imports it too.

The Type X is Taito's PC-based arcade board: 2004, then the Type X2 of 2007 and the Type X3. Its best known games are widescreen fights, and the cabinet they
are remembered in is Taito's own Vewlix, which its flyer of February 2007 says is made for games of 1280 x 768 and 1360 x 768. This is the red one, the
Vewlix F, with the one-player panel a photograph in an arcade shows. Width, depth and height (798 x 798 x 1570 mm, without the board for a card on top) are
the flyer's; its photograph, a second flyer's, and an owner's front and left side from the Hard*Candy wiki, solved together, gave the rest (medians of 0.8
to 1.5 pixels), and the panel is that arcade's photograph laid flat.

Millimetres: x from the cabinet's middle (to the right), y back from the control panel's front, z up from the floor. The front between the columns is drawn in
its slope's own frame (x across, s up it from the waist, out of it), and the control panel in its own (x across, v back along it, out of it).

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed

ATLAS = 2048

# ---- The two columns: a level cut is the same all the way up, but for its depth -----------------------------------------------

SIDE = 399.0                                   # half the cabinet's width
INSIDE, EDGE = 352.0, 363.4                    # a column's inner side, and its front edge, which its front runs out and back from to the side
FOOT, WAIST, LOW_JOINT, HIGH_JOINT, ARCH, HIGH = 104.0, 626.5, 705.0, 1337.0, 1376.0, 1570.0
NOSE = [(570.0, FOOT), (473.6, WAIST), (676.5, ARCH), (690.0, HIGH)]                   # the front edge, (y, z)
CORNER = [(593.0, FOOT), (495.0, WAIST), (698.0, ARCH), (707.0, HIGH)]                 # the corner between the front and the side
BEHIND = [(760.0, FOOT), (576.0, WAIST), (778.0, ARCH), (766.0, 1426.0), (724.0, HIGH)]                 # where the white ends
BACK = [(802.0, 50.0), (802.0, 192.0), (649.0, WAIST), (809.0, 1217.0), (814.0, 1400.0), (806.0, 1460.0), (772.0, 1530.0), (738.0, HIGH)]                 # and the black body behind it
BODY_HALF = 386.0
ROUND = 105.0                                  # the arch's corner
MONITOR = (NOSE[1], NOSE[2])                   # the slope of the front between them
LONG = math.dist(*MONITOR)

# ---- The front between the columns: (x, s), and how far out of the slope ------------------------------------------------------

FACE = dict(s=(-30.0, 783.0), out=-14.0)
TITLE = dict(z=(1370.0, 1524.0), y=698.0)      # the clear red panel, upright behind the arch: its foot and its top, and how far back it stands
SCREEN = dict(tube=(697.7, 392.3), bulge=0.0, s=382.5, depth=18.0)             # a 32-inch panel's picture, flat
OPENING = dict(x=350.5, s=(185.0, 580.0), deep=3.0)
SPEAKERS = dict(top=(294.0, 700.0, 52.0), low=(302.0, 68.0, 44.0))             # x, s and radius
SEAMS = dict(high=(625.0, 756.0), low=140.0, x=240.0)                          # the plate the upper pair is in, with the ledge over it, the joint under the screen, and the plate's ends
LABELS = dict(left=(-347.0, -248.0, 118.0, 138.0), right=(271.0, 337.0, 121.0, 135.0))

# ---- The control panel, in its own frame: (x, v) ------------------------------------------------------------------------------

SLOPE = math.atan(0.03)
PANEL_Z = 699.5                                # its top's height at its front edge
TOP = 0.0                                      # its top, in its own frame (the kit's name)
DEEP = 392.0
SLAB = [(0.0, -66.0), (5.0, -8.0), (12.0, 0.0), (DEEP, 0.0), (DEEP, -66.0)]      # its side, (v, out), between the two end pieces
CAP = [(-14.0, 666.0), (-13.0, 686.0), (12.0, 701.0), (26.0, 706.0), (373.0, 717.0), (385.0, 706.0), (396.0, 646.0), (388.0, 640.0), (31.0, 623.0), (18.0, 628.0)]      # a white end piece, (y, z)
CAP_X = [(362.0, 0.0), (383.0, 0.0), (SIDE, 1.0)]                                              # how much of its bevel it has lost at each place across
CAP_BEVEL = [(7.0, 4.0), (6.0, -5.0), (4.0, -18.0), (4.0, -22.0), (-3.0, -36.0), (-4.0, -24.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (4.0, 2.0)]                         # and the bevel, (y, z)
SHELF = dict(y=(380.0, 560.0), z=(640.0, 692.0))                                               # what closes the gap behind the panel
OVERLAY = (-352.0, 348.0, 28.0, 167.0)         # the red overlay: x0, x1, v0, v1
STRIP = (-342.0, 342.0, 198.0, 274.0)          # the lit instructions
COVERS = [(-218.0, 65.0, 284.0, 386.0), (73.0, 201.0, 284.0, 386.0)]                           # the lids over the room for card readers
COVER_HIGH = 27.0
STICKS = dict(p1=(-50.0, 97.0), washer=22.0, shaft=5.0, ball=17.5, high=50.0, pivot=30.0)
# His buttons as the arcade had them, five white ones and two holes plugged: the first three are the ones the clip presses
BUTTONS = dict(p1=[(17.0, 106.0), (90.0, 119.0), (45.0, 84.0), (52.0, 120.0), (11.0, 69.0)], start=[(-139.0, 124.0)], rim=18.6, cap=12.6, start_rim=15.0, start_cap=10.4, high=8.0)
PLUGS = [(127.0, 121.0), (83.0, 82.0)]
COIN = dict(plate=(249.0, 269.0, 299.0, 354.0), high=4.0, at=(259.0, 330.0), slot=(3.6, 34.0), money=34.0)     # a 100 yen coin is 22.6 mm across, and is
# drawn half as large again, to be seen
STICKER = (281.0, 347.0, 283.0, 363.0)

# ---- Under it ------------------------------------------------------------------------------------------------------------------

BOX = [(-294.0, 315.0), (294.0, 315.0), (318.0, 339.0), (318.0, 660.0), (-318.0, 660.0), (-318.0, 339.0)]      # the box the doors are in, from above
BOX_Z = (67.0, 660.0)
DOORS = [(-286.0, 134.0, 92.0, 600.0), (148.0, 286.0, 302.0, 477.0), (148.0, 286.0, 103.0, 288.0)]             # x0, x1, z0, z1
LOCKS = [(166.0, 394.0), (212.0, 222.0), (-76.0, 560.0)]
RETURN = (226.0, 252.0, 318.0, 354.0)          # the coin return: x0, x1, z0, z1
BARS = dict(x=(355.0, SIDE), y=(200.0, 803.0), z=(52.0, FOOT))                 # the steel feet
FEET = [(377.0, 236.0), (377.0, 770.0)]

# ---- The side art: (y, z), the same on both sides ---------------------------------------------------------------------------------

STRIPES = [((CORNER[1], CORNER[2]), (BEHIND[1], BEHIND[2])), ((CORNER[0], CORNER[1]), (BEHIND[0], BEHIND[1]))]       # each column's front and back edges
WORD = dict(z=(984.0, 1066.0), deep=17.0)      # the cabinet's name along the upper one's back edge

# ---- The print ---------------------------------------------------------------------------------------------------------------------

COLOURS = dict(white=(222, 221, 216), side=(203, 202, 198), body=(33, 34, 37), flank=(58, 59, 64), panel=(36, 37, 40), well=(10, 10, 12), rubber=(24, 24, 27), cream=(232, 230, 222), creamrim=(212, 209, 200),
               steel=(150, 150, 152), steelside=(182, 182, 184), bar=(150, 149, 147), chrome=(186, 188, 192), money=(176, 176, 172), slot=(160, 162, 166), black=(20, 20, 23), plug=(34, 34, 37), lid=(40, 41, 45))
REGIONS = dict(front=(4, 4, 900, 1010), panel=(910, 4, 1134, 604), title=(910, 614, 1134, 232), strip=(4, 1020, 1100, 124), doors=(4, 1150, 640, 600), side_right=(1110, 852, 340, 1180), side_left=(1456, 852, 340, 1180),
               back=(652, 1150, 400, 760), pill=(1802, 852, 240, 60))
# Wider than the faces they're for, so that what's beside them in the print doesn't show along an edge when the launcher shrinks it
VIEWS = dict(front=(-362.0, 362.0, -40.0, 772.0), panel=(-374.0, 374.0, -6.0, 392.0), title=(-362.0, 362.0, 1370.0, 1518.0), strip=(-350.0, 350.0, 196.0, 276.0), doors=(-306.0, 306.0, 60.0, 634.0),
             side_right=(478.0, 796.0, 92.0, 1350.0), side_left=(-796.0, -478.0, 92.0, 1350.0), back=(-400.0, 400.0, 46.0, 1566.0), pill=(0.0, 60.0, 0.0, 15.0))
SWATCH_AT = (8, 1940)                                                 # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows --------------------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (1280, 720)                            # what the board drew
SCREEN_PX = (768, 432)                         # the video's frame
COIN_SHOWN, COIN_IN = (20, 28), (34, 48)       # the coin comes up over its slot, then drops in
CREDIT = 49
START = 72                                     # START goes down
PLAY = (78, 334)                               # the game, from the flash after START
TITLE_AT = (334, 354)                          # back to the title
READY, GO = (82, 104), (104, 120)              # the round's words
# The round, on the stick and three buttons: the player's fighter answers each
JABS = [126, 134]
HEAVIES = [143, 234, 274]
KICKS = [186, 210, 276]
LEANS = [(110, 0.0), (113, 1.0), (124, 1.0), (128, 0.0), (158, 0.0), (161, -1.0), (175, -1.0), (179, 0.0), (197, 0.0), (200, 0.9), (208, 0.9), (213, 0.0), (229, 0.0), (233, 0.9), (238, 0.9), (242, 0.0), (262, 0.0),
         (265, -1.0), (268, -1.0), (272, 1.0), (279, 1.0), (283, 0.0)]
PULLS = [(197, 0.0), (200, -0.9), (206, -0.9), (210, 0.0), (225, 0.0), (228, 1.0), (232, 0.9), (236, 0.0)]


def stick(f):
    """Where the stick is at frame f: (across, towards the player), each -1 to 1. The player's fighter follows it."""
    return keyed(LEANS, f), keyed(PULLS, f)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE_AT[0] + (LENGTH if f < TITLE_AT[0] else 0)
