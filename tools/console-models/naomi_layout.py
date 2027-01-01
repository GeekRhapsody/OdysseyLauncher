"""NAOMI's, NAOMI 2's and NAOMI GD-ROM's cards, each Sega's NAOMI Universal Cabinet running its board: the measurements and the clip's
timing, shared by naomi_print.py (the printing and the still screens), naomi_game.py and naomi_video.py (the screen's video) and naomi.py
(the model). Plain Python: Blender's Python imports it too.

NAOMI is an arcade board. Sega sold its games in the white NAOMI Universal Cabinet (March 1999), the one on its flyer "The Birth of NAOMI":
two leaning silver rails that hold the monitor and the control panel, and a low white box behind them with the board in it. This is the
sit-down one, 760 x 980 x 1750 mm (the Hard*Candy wiki's and Wikipedia's figures), with the billboard standing on its top. Six photographs
solved together gave the rest: the wiki's front, left, right and control panel, and two owners' corner views; they agree to 1 to 2 pixels.

Millimetres: x from the cabinet's middle (to the right), y back from the control panel's front, z up from the floor. Faces on the monitor's
slope are in its own frame: x across, s up the slope from SLOPE's foot, h out of it towards the player.

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

ATLAS = 2048


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def phase(f, f0, f1):
    return min(1.0, max(0.0, (f - f0) / (f1 - f0)))


# ---- The cabinet, seen from its side: (y, z) ---------------------------------------------------------------------------

LEAN = 0.387                                  # how far back the rails go for each millimetre up


def rail_front(z):
    return 27.0 + LEAN * (z - 78.0)


RAIL = dict(x=(350.0, 370.0), back=126.0, top=1750.0, cap=46.0)      # its faces, its depth, and the plastic cap at its foot
RAIL_OUTLINE = [(rail_front(78.0), 78.0), (118.0, 20.0), (rail_front(1750.0) + 126.0, 1750.0), (rail_front(1750.0), 1750.0)]
LEG = dict(x=(318.0, 351.0), outline=[(24.0, 48.0), (105.0, 28.0), (192.0, 38.0), (200.0, 190.0), (262.0, 388.0), (480.0, 985.0), (388.0, 985.0)])
SLOPE = ((344.0, 1060.0), (587.0, 1673.0))    # the monitor's front: its foot and its top, (y, z)
BULGE = 14.0                                  # and how far its middle stands out of a straight line between them
CHEEK = dict(x=(338.0, 351.0), front=7.0, deep=90.0, z=(950.0, 1746.0))     # the white that closes the gap between housing and rail
HOUSING = dict(x=342.0, foot=-33.0, back=[(790.0, 1750.0), (512.0, 1005.0), (372.0, 1005.0)], top=[(624.0, 1683.0), (636.0, 1728.0), (640.0, 1743.0), (668.0, 1750.0)])
LAMP = dict(z=(1686.0, 1725.0), lean=14.0, plan=[(-341.0, 640.0), (-341.0, 611.0), (-318.0, 601.0), (-160.0, 592.0), (0.0, 589.0), (160.0, 592.0),
                                                 (318.0, 601.0), (341.0, 611.0), (341.0, 640.0)])
GLASS = dict(x=315.0, s=(-10.0, 620.0), arch=6.0)                    # the monitor's grey surround; its top edge arches a little
SCREEN = dict(x=293.0, s=(90.0, 528.0), arch=5.0, depth=34.0, tube=(588.0, 441.0), bulge=17.0)    # the opening, 4:3, and the tube in it
SPEAKERS = dict(s=(-106.0, -33.0), x=(118.0, 314.0), back=10.0)      # the speakers' grilles, under the monitor
EMBLEM = dict(s=(-29.0, -12.0), x=26.0)
COLLAR = dict(x=301.0, outline=[(744.0, 1605.0), (459.0, 868.0), (546.0, 872.0), (815.0, 1570.0)])
TUB = dict(front=302.0, back=256.0, near=[(796.0, 1518.0), (548.0, 880.0)], far=[(980.0, 1317.0), (845.0, 948.0), (782.0, 914.0)])
BILLBOARD = dict(foot=(692.0, 1752.0), lean=-12.6, outer=(345.0, 272.0, 297.0), frame=(316.0, 253.0, 269.0), card=(294.0, 236.0, 241.0),
                 depth=46.0, lift=14.0)       # each half its foot's width, half its top's and its height; the frame's foot is lift up


def slope_point(s):
    """The point (y, z) s up the monitor's slope, bulge included."""
    (y0, z0), (y1, z1) = SLOPE
    n = math.hypot(y1 - y0, z1 - z0)
    t = s / n
    out = 4 * BULGE * t * (1 - t) if 0 < t < 1 else 0.0
    return (y0 + (y1 - y0) * t - out * (z1 - z0) / n, z0 + (z1 - z0) * t + out * (y1 - y0) / n)


def slope_angle():
    """The slope, in degrees from upright."""
    (y0, z0), (y1, z1) = SLOPE
    return math.degrees(math.atan2(y1 - y0, z1 - z0))


# ---- The control panel: its top is level, TOP up; (x, y) -----------------------------------------------------------------

TOP = 962.0
PANEL_RINGS = [(878.0, 5.0), (890.0, 1.0), (914.0, 0.0), (946.0, 0.0), (TOP, 14.0)]    # z, inset
PANEL_SPLIT = 914.0                           # where its upper moulding sits on its lower one, which is a shade darker here


def panel_outline(inset):
    """The control panel's outline, inset all round but at its back: anticlockwise from above, from its back left."""
    w, r = 380.0 - inset, 38.0 - inset * 0.5
    corner = [(w - r + r * math.sin(a), 6.0 + inset + r - r * math.cos(a)) for a in (math.radians(18 * k) for k in range(1, 6))]
    right = [(0.0, -14.0 + inset), (180.0, -13.0 + inset), (300.0, -2.0 + inset)] + corner + [(w - 1.0, 180.0), (w - 20.0, 350.0)]
    return [(-x, y) for x, y in reversed(right[1:])] + right


OVERLAY = [(-321.0, 139.0), (-321.0, 46.0), (-314.0, 30.0), (-300.0, 20.0), (-190.0, 6.0), (190.0, 6.0), (300.0, 20.0), (314.0, 30.0), (321.0, 46.0),
           (321.0, 139.0)]
SCREWS = [(-312.0, 131.0), (0.0, 131.0), (312.0, 131.0), (-314.0, 46.0), (314.0, 46.0), (0.0, 13.0)]
STICKS = dict(p1=(-228.0, 72.0), p2=(129.0, 72.0), washer=18.0, shaft=5.0, ball=17.5, high=52.0, pivot=30.0)
BUTTONS = dict(p1=[(-163.0, 98.0), (-126.0, 114.0), (-87.0, 107.0), (-168.0, 58.0), (-134.0, 73.0), (-95.0, 66.0)],
               p2=[(196.0, 94.0), (228.0, 114.0), (264.0, 114.0), (196.0, 53.0), (228.0, 74.0), (264.0, 73.0)],
               start=[(-18.0, 81.0), (18.0, 81.0)], rim=16.5, cap=12.0, start_rim=14.0, start_cap=10.0, high=8.0)
CARD = dict(x=268.0, y=(143.0, 225.0), clip=18.0)                    # the instruction card under its glass, and the clips at its ends
COIN = dict(plate=[(190.0, 232.0), (318.0, 232.0), (308.0, 346.0), (203.0, 346.0)], high=5.0, window=(204.0, 246.0, 256.0, 284.0), push=(228.0, 241.0),
            lock=(293.0, 245.0), guide=(257.0, 290.0), r=(31.0, 41.0), width=25.0, slot=4.4, money=34.0)     # a 100 yen coin is 22.6 mm across,
# and is drawn half as large again, to be seen
BRACKET = dict(left=(-345.0, -250.0), right=(170.0, 345.0), outline=[(24.0, 884.0), (54.0, 871.0), (150.0, 851.0), (184.0, 833.0), (200.0, 800.0),
                                                                    (209.0, 760.0), (272.0, 717.0), (338.0, 884.0)], hole=(259.0, 311.0, 772.0, 828.0))

# ---- The box behind, and what stands on the floor ------------------------------------------------------------------------

BOX = dict(x=319.0, outline=[(190.0, 42.0), (857.0, 42.0), (857.0, 205.0), (312.0, 370.0), (190.0, 388.0)],
           ridge=[(857.0, 112.0), (205.0, 182.0)])         # a soft ridge along each side, which is printed
SEAM = (312.0, 316.0)                                                       # the gap in front of its lid, which lifts off
DOORS = [(-296.0, 62.0, 57.0, 333.0, 2.0), (96.0, 298.0, 78.0, 333.0, 13.0)]       # x0, x1, z0, z1 and the corners' radius
LOCKS = [(-119.0, 292.0), (147.0, 200.0)]
CHUTE = dict(x=(258.0, 318.0), z=(386.0, 740.0), depth=70.0)                        # the coins' way down to the box
VENTS = [(284.0, 344.0), (290.0, 322.0), (296.0, 300.0)]                            # three slots a side: the front end's (y, z)
VENT = (36.0, 7.0)
FEET = dict(front=(338.0, 66.0), back=(270.0, 775.0))

# ---- The print -----------------------------------------------------------------------------------------------------------

COLOURS = dict(white=(220, 221, 214), shade=(206, 207, 201), rail=(150, 153, 160), railedge=(112, 115, 123), cap=(118, 121, 126), tub=(47, 49, 57),
               collar=(33, 34, 40), black=(20, 20, 22), rubber=(28, 28, 30), surround=(55, 56, 59), well=(20, 20, 24), steel=(140, 142, 146),
               red=(214, 26, 30), redrim=(160, 16, 22), blue=(26, 70, 214), bluerim=(16, 46, 158), yellow=(244, 200, 24), yellowrim=(206, 160, 12),
               money=(176, 176, 172), guide=(58, 59, 65), glow=(255, 250, 236))
# A region's view: its left, right, foot and top edges, in its face's own millimetres
REGIONS = dict(rail=(4, 4, 2040, 138), rail_left=(4, 150, 2040, 138), monitor=(4, 296, 1060, 1240), front=(4, 1544, 1000, 500),
               billboard=(1072, 296, 972, 420), panel=(1072, 724, 972, 480), lamp=(1072, 1212, 972, 84), side=(1072, 1304, 560, 500), lid=(1640, 1304, 404, 500), flank=(1072, 1900, 972, 144))
VIEWS = dict(rail=(0.0, 1820.0, -3.0, 120.0), rail_left=(0.0, 1820.0, -3.0, 120.0), monitor=(-346.0, 346.0, -110.0, 690.0),
             front=(-360.0, 360.0, 30.0, 390.0), billboard=(-345.0, 345.0, 0.0, 298.0), panel=(-382.0, 382.0, -16.0, 352.0),
             lamp=(-360.0, 360.0, 1680.0, 1730.0), side=(545.0, 985.0, 870.0, 1525.0), lid=(-322.0, 322.0, 185.0, 862.0),
             flank=(185.0, 862.0, 38.0, 392.0))
SWATCH_AT = (1080, 1820)                                               # the first swatch; each 32 px square, 28 to a row


def swatch(name):
    k = list(COLOURS).index(name)
    return SWATCH_AT[0] + 16 + 34 * (k % 28), SWATCH_AT[1] + 16 + 34 * (k // 28)


# The three cards: the billboard and the board's mark on it, and the video. Sega's own photographs show the cabinet with its "display card";
# NAOMI 2's games put the board's mark in the card's left corner (Virtua Striker 3), NAOMI GD-ROM's in its right (Ikaruga).
KINDS = {"naomi": "NAOMI", "naomi2": "NAOMI 2", "naomigd": "NAOMI GD-ROM"}

# ---- The focused clip, which the video follows -----------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
SCREEN_PX = (640, 480)                         # what NAOMI drew
TITLE = (34, 42)                               # the start-up gives way to the title
COIN_SHOWN, COIN_IN = (48, 56), (62, 76)       # the coin comes up over the guide, then drops in
CREDIT = 77
START = 100                                    # START goes down
PLAY = (106, 332)                              # the game, from the flash after START
BOOT = (332, 352)                              # back to the start-up
LEANS = [(112, 0.0), (124, -1.0), (146, -1.0), (164, 1.0), (196, 1.0), (212, -0.7), (232, -0.7), (250, 1.0), (276, 0.9), (292, -0.5), (306, -0.5), (320, 0.0)]
PULLS = [(112, 0.0), (130, 0.7), (152, 0.0), (184, -0.6), (214, 0.5), (244, 0.0), (270, 0.6), (300, 0.0)]
GUN = [(128, 136), (174, 184), (222, 230), (284, 292)]                 # the spans button 1 is held
MISSILES = [150, 200, 256]                                             # the frames button 2 goes down


def keyed(points, f):
    if f <= points[0][0]:
        return points[0][1]
    for (f0, a), (f1, b) in zip(points, points[1:]):
        if f <= f1:
            return a + (b - a) * smooth(phase(f, f0, f1))
    return points[-1][1]


def stick(f):
    """Where the 1P stick is at frame f: (across, towards the player), each -1 to 1. The game's jet follows it."""
    return keyed(LEANS, f), keyed(PULLS, f)


def pressed(f, spans):
    """How far down a button is (0 to 1), held over spans, two frames down and three up."""
    return max(smooth(phase(f, a - 2, a)) * (1 - smooth(phase(f, b, b + 3))) for a, b in spans)
