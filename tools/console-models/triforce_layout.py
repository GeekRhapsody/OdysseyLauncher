"""Triforce's card, Sega's F-Zero AX Deluxe cabinet: the measurements and the clip's timing, shared by triforce_print.py (the printing and the still
screen), triforce_game.py, triforce_screens.py and triforce_video.py (the screen's video) and triforce.py (the model). Plain Python: Blender's Python
imports it too.

Triforce is the arcade board Namco, Sega and Nintendo made from the GameCube, and F-Zero AX (2003) its best known game. This is its Deluxe cabinet,
the one most photographs and videos of the game show: a blue shell round the screen, a fin behind the player in the same blue, two red pipes joining
them overhead, and a seat that swings with the wheel. Sega's European flyer gives its size (1200 x 2640 x 2240 mm); Sega's studio photograph and four of owners' cabinets
solved together with it gave the rest (they agree to 2 to 3 pixels).

Millimetres: x from the cabinet's middle (to the player's right), y towards the screen from the rear of its base, z up from the floor. The fin stands
out behind the base, so its y goes below 0. What both sides have is given once, for the right.

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed, phase, pressed, smooth

ATLAS = 2048

# ---- The base and the black body the fin stands on -------------------------------------------------------------------------

BASE = dict(x=540.0, y=(0.0, 2010.0), z=(55.0, 272.0))
TREAD = dict(x=(286.0, 524.0), y=(716.0, 1610.0), high=26.0, edge=20.0)        # the step each side of the seat, its edge a strip of steel
FEET = [(-470.0, 90.0), (470.0, 90.0), (-470.0, 1900.0), (470.0, 1900.0)]
# The side panels, from the foot up: z, then x and y of the rear edge, then of the front edge
PANEL = [(272.0, 470.0, 70.0, 512.0, 540.0), (605.0, 462.0, 24.0, 504.0, 534.0), (900.0, 318.0, -64.0, 382.0, 372.0), (1206.0, 158.0, -142.0, 244.0, 10.0)]
# The silver struts that lie on them: z, rear x, rear y, front x, front y
STRUT = [(262.0, 486.0, 64.0, 528.0, 246.0), (588.0, 482.0, 14.0, 526.0, 190.0), (1236.0, 166.0, -160.0, 256.0, 16.0)]
STRUT_OUT = 24.0
PLATE = dict(half=400.0, z=(292.0, 444.0), y=(30.0, 50.0))                      # the name plate on the body's rear: it leans with the wall

# ---- The fin -----------------------------------------------------------------------------------------------------------------

# Its sections from the foot up: the rear band's y, z and half width, then the front edge's y, z and half width
BLADE = [(-62.0, 590.0, 98.0, 41.0, 552.0, 117.0), (-145.0, 812.0, 101.0, -20.0, 772.0, 136.0), (-236.0, 1045.0, 104.0, -86.0, 1010.0, 158.0),
         (-338.0, 1304.0, 107.0, -150.0, 1290.0, 176.0)]
HELM = [(-340.0, 1306.0, 108.0, -8.0, 1262.0, 188.0), (-362.0, 1435.0, 109.0, 10.0, 1424.0, 196.0), (-348.0, 1510.0, 110.0, 36.0, 1520.0, 208.0),
        (-306.0, 1590.0, 110.0, 50.0, 1604.0, 214.0), (-250.0, 1668.0, 111.0, 56.0, 1680.0, 212.0), (-189.0, 1738.0, 112.0, 46.0, 1738.0, 202.0)]
CONE = [(-196.0, 1730.0, 111.0, 28.0, 1724.0, 184.0), (-110.0, 1812.0, 110.0, 78.0, 1800.0, 176.0), (-20.0, 1896.0, 108.0, 128.0, 1872.0, 168.0),
        (70.0, 1965.0, 106.0, 170.0, 1934.0, 158.0), (150.0, 2022.0, 102.0, 186.0, 1956.0, 150.0)]
HOOK = [(-160.0, 1258.0, 1326.0, 180.0), (-60.0, 1234.0, 1296.0, 206.0), (32.0, 1211.0, 1264.0, 234.0)]       # the lip over the struts: y, its foot, its top, half width
PIPES = dict(r=25.0, path=[(50.0, 150.0, 1986.0), (64.0, 262.0, 2012.0), (97.0, 500.0, 2050.0), (112.0, 590.0, 2044.0), (187.0, 1196.0, 1948.0)])

# ---- The shell and the screen ------------------------------------------------------------------------------------------------

# The shell's sections from the tip down: for each, (x, y, z) at the edge by the screen, the flange's outer edge, the side's bulge and the back's ridge
SHELL = [((383.0, 1106.0, 2036.0), (386.0, 1116.0, 2037.0), (386.0, 1128.0, 2038.0), (382.0, 1140.0, 2038.0)),
         ((386.0, 1180.0, 1954.0), (408.0, 1244.0, 1962.0), (400.0, 1420.0, 1980.0), (362.0, 1590.0, 1942.0)),
         ((398.0, 1262.0, 1850.0), (442.0, 1386.0, 1860.0), (424.0, 1610.0, 1874.0), (352.0, 1812.0, 1846.0)),
         ((408.0, 1322.0, 1730.0), (466.0, 1506.0, 1736.0), (436.0, 1780.0, 1744.0), (350.0, 1984.0, 1732.0)),
         ((410.0, 1330.0, 1560.0), (470.0, 1540.0, 1560.0), (444.0, 1900.0, 1556.0), (350.0, 2160.0, 1560.0)),
         ((410.0, 1330.0, 1400.0), (470.0, 1552.0, 1400.0), (448.0, 1960.0, 1390.0), (350.0, 2258.0, 1390.0)),
         ((410.0, 1330.0, 1270.0), (468.0, 1552.0, 1262.0), (446.0, 1970.0, 1244.0), (350.0, 2292.0, 1230.0))]
# The lip round its foot, which runs forward into the two caps beside the dashboard: (x, y) round its plan, its top and its foot there
LIP = [(364.0, 1290.0, 1284.0, 1165.0), (446.0, 1284.0, 1284.0, 1167.0), (486.0, 1552.0, 1272.0, 1078.0), (462.0, 1976.0, 1250.0, 1092.0), (352.0, 2300.0, 1236.0, 1100.0)]
SIGN = dict(top=(297.0, 1042.0, 2240.0), foot=(387.0, 1121.0, 1978.0), deep=86.0)
CARD = dict(top=(378.0, 1182.0, 1953.0), foot=(372.0, 1306.0, 1785.0))
TUBE = dict(size=(560.0, 420.0), bulge=12.0, y=1396.0, z=1528.0)
BEZEL = dict(half=408.0, wing=318.0, y=1332.0, z=(1264.0, 1782.0), frame=18.0)
DASH = dict(half=366.0, y=(1300.0, 1420.0), z=(1164.0, 1264.0), lean=8.0)
START_AT, START_R = (-286.0, 1216.0), 15.0
VIEWS_AT = [(-216.0, "red"), (-184.0, "blue"), (-152.0, "yellow"), (-120.0, "green")]
STOP_AT = (226.0, 1222.0)

# ---- What the shell stands on: the coin box on the right, a leg on the left, and the beam between ------------------------------

COIN_BOX = dict(x=(284.0, 560.0), y=(1680.0, 2012.0), z=(262.0, 1106.0))
LEG = dict(x=(-560.0, -476.0), y=(1700.0, 2012.0), z=(262.0, 1106.0))
YOKE = dict(x=(-560.0, 560.0), y=(1840.0, 2012.0), z=(960.0, 1106.0))           # the box under the shell that joins them
DISPENSER = dict(x=(398.0, 556.0), y=(1660.0, 1890.0), z=(1102.0, 1112.0, 1348.0))
COIN = dict(money=40.0, slot=(366.0, 916.0), slots=[(366.0, 916.0), (438.0, 916.0)])              # a 100 yen coin is 22.6 mm across, and is drawn larger, to be seen

# ---- What swings: the beam with the seat, the pedals and the post the wheel stands on ------------------------------------------

PIVOT = (0.0, 1770.0, 0.0)                     # where the beam turns, under the screen
SWING = 4.2                                    # how far, in degrees, at the wheel's full turn
BEAM = dict(x=226.0, y=(640.0, 1766.0), z=(470.0, 606.0))
STRIP = (612.0, 688.0)                         # the bright strip along the beam's sides: its foot and top
RAIL = dict(x=250.0, y=(640.0, 1766.0))
SLIDE = dict(x=252.0, y=(676.0, 1176.0), z=(686.0, 746.0))
COLUMN = dict(x=27.0, path=[(1262.0, 686.0), (1262.0, 940.0), (1246.0, 1060.0), (1222.0, 1196.0)], deep=52.0)
WHEEL = dict(at=(0.0, 1164.0, 1242.0), lean=24.0)
PEDALS = [(-76.0, 64.0, 742.0, 884.0), (58.0, 64.0, 742.0, 884.0)]              # the brake and the accelerator: their middle, width, foot and top
SHIELD = dict(half=268.0, y=(1652.0, 1668.0), z=(664.0, 918.0))

# The seat, from its top down: z, the rear's y and half width, the wings' front y and half width, the middle's y (the padding) and its half width
SEAT = [(1540.0, 352.0, 84.0, 392.0, 96.0, 398.0), (1522.0, 338.0, 92.0, 404.0, 110.0, 408.0), (1440.0, 332.0, 96.0, 414.0, 128.0, 418.0), (1392.0, 334.0, 97.0, 462.0, 172.0, 430.0),
        (1362.0, 337.0, 98.0, 560.0, 226.0, 440.0), (1318.0, 344.0, 99.0, 640.0, 246.0, 456.0), (1250.0, 360.0, 99.0, 622.0, 236.0, 474.0), (1170.0, 392.0, 99.0, 610.0, 222.0, 498.0),
        (1090.0, 442.0, 98.0, 650.0, 222.0, 540.0), (1000.0, 524.0, 96.0, 756.0, 236.0, 600.0), (920.0, 600.0, 94.0, 846.0, 246.0, 668.0), (850.0, 662.0, 92.0, 862.0, 246.0, 740.0),
        (780.0, 728.0, 90.0, 836.0, 236.0, 800.0), (748.0, 756.0, 90.0, 816.0, 226.0, 806.0)]
CUSHION = [(820.0, 748.0, 800.0, 836.0), (900.0, 748.0, 812.0, 862.0), (1100.0, 748.0, 830.0, 872.0), (1230.0, 748.0, 840.0, 864.0), (1284.0, 752.0, 812.0, 828.0), (1298.0, 764.0, 786.0, 794.0)]
CUSHION_HALF = 214.0                           # y, its foot, its middle's top, its bolsters' top

# ---- The print ---------------------------------------------------------------------------------------------------------------

COLOURS = dict(blue=(10, 90, 166), deep=(8, 54, 112), navy=(26, 40, 92), black=(31, 31, 35), ink=(13, 13, 16), base=(38, 38, 42), top=(46, 46, 50), silver=(166, 168, 172),
               steel=(132, 134, 139), pale=(192, 194, 198), pipe=(176, 44, 26), rubber=(27, 27, 30), foam=(34, 34, 38), mat=(52, 52, 57), dash=(30, 30, 34), white=(232, 232, 230),
               glow=(60, 170, 255), lamp=(252, 216, 40), red=(214, 30, 34), view=(28, 100, 210), yellow=(250, 212, 20), green=(24, 156, 70), paddle=(214, 176, 24), slit=(238, 130, 40),
               cyan=(70, 190, 230), chrome=(196, 196, 198), money=(180, 180, 176), hood=(22, 30, 62))
REGIONS = dict(band=(4, 4, 236, 1776), fin_right=(248, 4, 400, 930), fin_left=(656, 4, 400, 930), strut_right=(1064, 4, 164, 930), strut_left=(1236, 4, 164, 930),
               sign=(1408, 4, 636, 232), card=(1408, 244, 636, 172), panel=(1408, 424, 400, 330), side_right=(248, 942, 620, 480), side_left=(876, 942, 620, 480),
               plate=(1408, 762, 636, 130), dash=(248, 1430, 1000, 138), strip=(248, 1576, 1000, 66), door=(1504, 900, 260, 610), seat=(1772, 900, 210, 760), hub=(1256, 1430, 240, 240),
               shield=(1504, 1518, 260, 130), paper=(1816, 424, 180, 250))
VIEWS = dict(band=(-118.0, 118.0, 0.0, 1776.0), fin_right=(-370.0, 200.0, 760.0, 2030.0), fin_left=(-200.0, 370.0, 760.0, 2030.0), strut_right=(0.0, 200.0, 0.0, 1060.0),
             strut_left=(-200.0, 0.0, 0.0, 1060.0), sign=(-392.0, 392.0, 0.0, 276.0), card=(-378.0, 378.0, 0.0, 210.0), panel=(-150.0, 560.0, 600.0, 1210.0),
             side_right=(1230.0, 2310.0, 1080.0, 2040.0), side_left=(-2310.0, -1230.0, 1080.0, 2040.0), plate=(-400.0, 400.0, 0.0, 152.0), dash=(-370.0, 370.0, 0.0, 102.0),
             strip=(0.0, 1126.0, 0.0, 76.0), door=(284.0, 560.0, 440.0, 1090.0), seat=(-104.0, 104.0, 740.0, 1545.0), hub=(-84.0, 84.0, -84.0, 84.0), shield=(-268.0, 268.0, 664.0, 918.0),
             paper=(398.0, 556.0, 0.0, 236.0))
SWATCH_AT = (8, 1800)                          # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows -------------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
SCREEN_PX = (640, 480)                         # what the board drew
VIDEO_PX = (512, 384)                          # and how large it is in the video: as large as a card shows it
COIN_IN = ((14, 24), (28, 42))                 # the coin comes up at its slot, then goes in
CREDIT = 43
START_PRESS = 64
PLAY = (78, 330)                               # the race, from the flash after START
TITLE = (330, 352)                             # back to the title
GO = (84, 108)
BOOSTS = [(126, 132), (262, 268)]              # the wheel's BOOST button, and how long it's held
BURN = 44                                      # how many frames a boost lasts
FINAL = 300                                    # the final lap's line

# The track by metres along it: how hard it turns (1 is right, -1 left), climbs, and rolls (degrees, its right side down)
TURNS = [(0.0, 0.0), (160.0, 0.0), (270.0, 1.0), (520.0, 1.0), (640.0, -0.1), (720.0, -1.15), (1010.0, -1.15), (1130.0, 0.1), (1230.0, 0.9), (1400.0, 0.9), (1520.0, 0.0), (3000.0, 0.0)]
CLIMBS = [(0.0, 0.0), (200.0, 0.0), (420.0, 0.55), (620.0, 0.5), (760.0, -0.5), (960.0, -0.75), (1160.0, 0.0), (1400.0, 0.4), (1600.0, 0.0), (3000.0, 0.0)]
ROLLS = [(0.0, 0.0), (180.0, 0.0), (300.0, 42.0), (500.0, 48.0), (690.0, -40.0), (980.0, -58.0), (1160.0, 0.0), (1260.0, 34.0), (1400.0, 34.0), (1540.0, 0.0), (3000.0, 0.0)]
RADIUS = 240.0                                 # the bends', in metres, at 1
SPEEDS = [(78, 96.0), (126, 140.0), (138, 205.0), (168, 200.0), (200, 160.0), (262, 168.0), (274, 232.0), (306, 226.0), (360, 205.0)]                 # metres a second
LANES = [(78, 3.0), (120, 3.0), (160, -4.5), (196, -4.0), (226, 5.0), (262, 4.0), (300, -1.0), (360, 0.0)]                                            # metres right of the track's middle
TURN = 62.0                                    # how far the wheel turns in a full bend, in degrees


def _driven():
    at = [0.0]
    for f in range(PLAY[0], LENGTH):
        at.append(at[-1] + keyed(SPEEDS, f) / FPS)
    return at


_ALONG = _driven()


def along(f):
    """Metres along the track for the player's machine at frame f."""
    k = min(max(0.0, f - PLAY[0]), len(_ALONG) - 1.0)
    i = min(int(k), len(_ALONG) - 2)
    return _ALONG[i] + (_ALONG[i + 1] - _ALONG[i]) * (k - i)


def drift(f):
    """How fast the machine crosses the track, in metres a second."""
    return (keyed(LANES, f + 2) - keyed(LANES, f - 2)) * FPS / 4


def steer(f):
    """How far the wheel is turned at frame f, in degrees, clockwise to the player: into the bend a little ahead of the machine, and across the track."""
    on = smooth(phase(f, PLAY[0], PLAY[0] + 8)) * (1 - smooth(phase(f, PLAY[1] - 4, PLAY[1] + 12)))
    shake = 1.8 * math.sin(f * 0.55) + 1.2 * math.sin(f * 0.23)
    return on * (TURN * keyed(TURNS, along(f) + 30.0) + 2.2 * drift(f + 3) + shake)


def swing(f):
    """How far the seat has swung out at frame f, in degrees (positive when its rear goes to the player's left): after the wheel, and a little late."""
    return SWING * sum(steer(f - k) for k in range(4, 13)) / 9 / TURN


def boosting(f):
    """How hard the machine is boosting at frame f (0 to 1)."""
    return max(smooth(phase(f, a + 1, a + 6)) * (1 - smooth(phase(f, a + BURN - 12, a + BURN))) for a, _ in BOOSTS)


def boost_pressed(f):
    return pressed(f, BOOSTS)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
