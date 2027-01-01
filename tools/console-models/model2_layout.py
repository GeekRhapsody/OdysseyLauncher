"""Model 2's card, Sega's twin sit-down driving cabinet: the measurements and the clip's timing, shared by model2_print.py (the printing and the still
screens), model2_game.py and model2_video.py (the screens' video) and model2.py (the model). Plain Python: Blender's Python imports it too.

Model 2 is Sega's arcade board of 1993, and Daytona USA (1994) its best known game. This is the cabinet it's remembered in, the "Twin Type" of
Sega's Japanese flyer (May 1994): two seats side by side, orange shells numbered 1 and 2, each with its own 29-inch monitor, under one lit sign.
The flyer gives its size (1632 x 1617 x 1814 mm) and a drawing of three sides; seven photographs solved together with it gave the rest (they agree
to 2 to 5 pixels), three of them of the export model, which has the same housing, dashboard and sign on other legs.

Millimetres: x from the middle between the seats (to the right), y back from the seats' rear (towards the screens), z up from the floor. What both
halves have is in a half's own x, from UNITS' middles.

The print (ATLAS square, REGIONS): each region is (x, y, width, height) in pixels, and VIEWS says what part of its face it shows, in mm.
"""

import math

from arcade_kit import keyed, phase, pressed, smooth

ATLAS = 2048
UNITS = (-409.0, 409.0)                        # the middles of the two halves
HIGH = 1814.0

# ---- The housing: an outline (y, z) from the front's top, down the front's curve, and round the back -----------------------

SIDE = [(858.0, 1514.0), (868.0, 1468.0), (888.0, 1422.0), (911.0, 1365.0), (932.0, 1312.0), (949.0, 1247.0), (962.0, 1203.0), (971.0, 1148.0),
        (977.0, 1092.0), (979.0, 989.0), (974.0, 870.0), (968.0, 776.0), (1310.0, 690.0), (1530.0, 628.0), (1546.0, 1250.0), (1310.0, 1514.0)]
OUTER, INNER = 406.0, 366.0                    # a half's moulded sides run from INNER out to OUTER
TUCK = (1310.0, 1548.0, 100.0)                 # the outer sides turn in towards the back: from y, to y, by how much
WELL = [(872.0, 1508.0), (1308.0, 1508.0), (1540.0, 1248.0), (1524.0, 636.0), (1306.0, 698.0), (985.0, 782.0), (1000.0, 985.0), (1066.0, 992.0), (1066.0, 1424.0),
        (884.0, 1430.0)]                       # what lies between them: the roof over the tube, the mask round it, the back and the floor
TUBE = dict(size=(541.0, 401.0), bulge=14.0, y=1056.0, z=1193.0, frame=18.0)
HEADER = dict(x=296.0, y=870.0, z=(1446.0, 1488.0))         # the instruction card over the tube
SIGN = dict(front=856.0, rings=[(1520.0, 804.0, 1205.0), (1616.0, 804.0, 1205.0), (HIGH, 688.0, 1046.0)], edge=13.0)       # the sign: (z, half its width, its back)

# ---- The dashboard, the same way round in both halves: the shifter on the right ------------------------------------------

DASH = dict(y=868.0, back=1060.0, foot=796.0, top=[(-366.0, 930.0), (-330.0, 950.0), (-196.0, 964.0), (-130.0, 976.0), (-60.0, 987.0), (-12.0, 990.0), (40.0, 987.0),
                                                   (110.0, 975.0), (190.0, 956.0), (300.0, 946.0), (366.0, 930.0)])
BRACKET = dict(x=(324.0, 367.0), y=(852.0, 930.0), z=(778.0, 948.0))
PLATE = (-332.0, -161.0, 814.0, 867.0)         # the steel plate START and the view buttons are on: x0, x1, z0, z1
START_AT, START_R = (-313.0, 841.0), 12.5
VIEWS_AT = [(-276.0, "red"), (-250.0, "blue"), (-224.0, "yellow"), (-198.0, "green")]
VIEW_KEY = dict(size=(22.0, 31.0), z=841.0, high=7.0)
STICKER = [(-326.0, 869.0), (-318.0, 905.0), (-304.0, 944.0), (-196.0, 957.0), (-186.0, 932.0), (-164.0, 912.0), (-157.0, 869.0)]
GAUGES = [(-63.0, 909.0, 27.0), (5.0, 938.0, 27.0), (83.0, 911.0, 32.0)]
POD = (-12.0, 148.0, 800.0, 984.0)             # the steel arch round them: its middle, half its width, its foot and its top
GRILLES = [(-154.0, 912.0), (146.0, 910.0)]
WHEEL = dict(at=(-12.0, 777.0, 909.0), lean=18.0, r=122.0, tube=14.5, spokes=(0.0, 180.0, 270.0), boss=21.0)
SHIFTER = dict(x=(172.0, 317.0), side=[(742.0, 862.0), (900.0, 938.0), (900.0, 790.0), (800.0, 748.0), (758.0, 796.0)], at=(252.0, 826.0), long=104.0, knob=15.0)

# ---- The seat ------------------------------------------------------------------------------------------------------------

# The shell's plans from the foot up: z, its rear y, its front y, half its width at the rear and at the front
SHELL = [(412.0, 168.0, 232.0, 216.0, 226.0), (430.0, 156.0, 300.0, 224.0, 238.0), (520.0, 104.0, 262.0, 206.0, 232.0), (600.0, 56.0, 218.0, 188.0, 226.0),
         (642.0, 32.0, 190.0, 180.0, 221.0), (658.0, 8.0, 180.0, 178.0, 219.0), (780.0, 8.0, 112.0, 176.0, 198.0), (892.0, 17.0, 62.0, 172.0, 176.0),
         (1000.0, 26.0, 62.0, 169.0, 171.0), (1052.0, 32.0, 64.0, 166.0, 168.0), (1072.0, 42.0, 68.0, 156.0, 158.0), (1078.0, 54.0, 70.0, 146.0, 148.0)]
# The foam's: z, its back y, its middle's y, its bolsters' y, half its width
BACKREST = [(440.0, 262.0, 276.0, 292.0, 218.0), (520.0, 224.0, 268.0, 316.0, 226.0), (600.0, 180.0, 250.0, 340.0, 224.0), (680.0, 140.0, 226.0, 356.0, 216.0),
            (750.0, 104.0, 204.0, 354.0, 206.0), (810.0, 78.0, 186.0, 320.0, 197.0), (880.0, 54.0, 168.0, 246.0, 184.0), (940.0, 48.0, 152.0, 190.0, 173.0),
            (1040.0, 50.0, 124.0, 138.0, 167.0), (1082.0, 56.0, 110.0, 118.0, 160.0), (1101.0, 72.0, 96.0, 98.0, 146.0)]
CUSHION = [(262.0, 430.0, 496.0, 530.0), (420.0, 428.0, 500.0, 542.0), (600.0, 428.0, 512.0, 552.0), (690.0, 430.0, 514.0, 540.0), (732.0, 438.0, 498.0, 516.0),
           (751.0, 456.0, 474.0, 482.0)]       # y, its foot, its middle's top, its bolsters' top
CUSHION_HALF = 238.0
PLINTH = (-236.0, 236.0, 196.0, 800.0, 400.0)  # the black box under it: x0, x1, y0, y1 and its top

# ---- What it stands on ---------------------------------------------------------------------------------------------------

BASE = dict(x=266.0, y=(82.0, 1548.0), z=(100.0, 306.0))
STRIPE = (131.0, 155.0)                        # the red line along the base's sides, half as deep again as life, to hold in the grid
TREAD = (-225.0, 225.0, 806.0, 1170.0)         # the steel floor in front of the seat
LEG = dict(x=290.0, r=21.0, path=[(1586.0, 660.0), (1586.0, 190.0), (1577.0, 148.0), (1550.0, 117.0), (1508.0, 104.0), (1240.0, 104.0), (1212.0, 116.0), (1202.0, 142.0),
                                  (1202.0, 740.0)])
WALL = dict(x=(-250.0, 96.0), y=(1330.0, 1350.0), z=(300.0, 720.0), post=(206.0, 246.0), bar=(520.0, 556.0))    # behind the pedals, in from the legs' side
PEDALS = [(-145.0, 62.0, 485.0, 566.0), (-18.0, 54.0, 420.0, 560.0)]        # the brake and the accelerator: their middle, width, foot and top
REST = (-262.0, -186.0, 340.0, 570.0)          # the left foot's plate
STOP = (-134.0, 96.0, 318.0, 372.0)            # and the steel step under the pedals
CASTERS = [(-196.0, 150.0), (196.0, 150.0), (-196.0, 1440.0), (196.0, 1440.0)]
JACKS = [(-244.0, 118.0), (244.0, 118.0)]
COIN_BOX = dict(x=112.0, y=(945.0, 1330.0), z=(196.0, 752.0), corner=24.0)
COIN = dict(money=38.0, slots=[(-62.0, 646.0), (14.0, 646.0)])      # a slot for each seat, left of its red window; a 100 yen coin is 22.6 mm across,
# and is drawn larger, to be seen

# ---- The print -----------------------------------------------------------------------------------------------------------

COLOURS = dict(orange=(230, 90, 42), black=(30, 30, 33), well=(13, 13, 16), dash=(34, 34, 38), bracket=(58, 58, 63), base=(36, 36, 40), basetop=(44, 44, 48),
               frame=(40, 40, 45), leg=(66, 64, 68), sign=(128, 120, 116), edge=(176, 176, 178), foam=(100, 95, 97), seatmid=(84, 79, 82), rubber=(27, 27, 30), tyre=(34, 34, 37),
               steel=(124, 124, 127), pedal=(80, 80, 87), tread=(140, 138, 142), stripe=(232, 48, 36), lamp=(255, 214, 52), red=(206, 30, 34), blue=(20, 104, 206),
               yellow=(250, 214, 20), green=(20, 150, 62), knob=(40, 40, 44), lever=(150, 148, 150), chrome=(190, 190, 192), money=(176, 176, 172))
REGIONS = dict(sign=(4, 4, 2040, 373), right=(4, 384, 640, 811), left=(652, 384, 640, 811), seat1=(1300, 384, 370, 510), seat2=(1678, 384, 366, 510), dash=(4, 1202, 1022, 304),
               header=(4, 1514, 950, 68), rear=(1034, 1202, 480, 186), coin=(1524, 902, 184, 456), shifter=(1300, 902, 214, 262), boss=(1716, 902, 200, 200))
VIEWS = dict(sign=(-804.0, 804.0, 1520.0, HIGH), right=(850.0, 1560.0, 620.0, 1520.0), left=(-1560.0, -850.0, 620.0, 1520.0), seat1=(-250.0, 250.0, 400.0, 1090.0),
             seat2=(-250.0, 250.0, 400.0, 1090.0), dash=(-368.0, 368.0, 780.0, 999.0), header=(-299.0, 299.0, 0.0, 42.0), rear=(-266.0, 266.0, 100.0, 306.0),
             coin=(-112.0, 112.0, 196.0, 752.0), shifter=(172.0, 317.0, 0.0, 178.0), boss=(-64.0, 64.0, -64.0, 64.0))
SWATCH_AT = (8, 1606)                          # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows -----------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
SCREEN_PX = (496, 384)                         # what Model 2 drew
TUBE_PX = (320, 248)                           # and how large each screen is in the video, which has the two side by side: as large as a card shows them
COINS = [((14, 22), (26, 40)), ((24, 32), (36, 50))]        # each seat's coin comes up at its slot, then goes in
CREDITS = (41, 51)
STARTS = (64, 74)
PLAY = (84, 332)                               # the race, from the flash after the second START
TITLE = (332, 352)                             # back to the title
GO = (90, 116)
CHECKPOINT = 310                               # seat 1 goes under the signs
VIEWS_PRESSED = [("red", 172), ("blue", 246)]  # seat 1's view buttons: the camera draws up and away, then comes back
GEARS = [[(84, 0), (88, 2), (104, 3), (124, 4), (228, 3), (258, 4), (328, 4), (336, 0)],
         [(84, 0), (90, 2), (108, 3), (130, 4), (234, 3), (266, 4), (328, 4), (336, 0)]]            # each seat's gear from a frame on; 0 is neutral
GATE = {0: (0.0, 0.0), 1: (-1.0, 1.0), 2: (-1.0, -1.0), 3: (1.0, 1.0), 4: (1.0, -1.0)}              # where the lever is for it: across, and away from the player

# The road, by metres along it: how hard it bends (1 is right, -1 left), how steeply it's banked (degrees, its outside up)
BENDS = [(0.0, 0.0), (96.0, 0.0), (140.0, -1.0), (286.0, -1.0), (330.0, 0.0), (372.0, 0.0), (402.0, 0.72), (466.0, 0.72), (500.0, 0.0), (900.0, 0.0)]
RADIUS = 165.0                                 # the bend's, in metres, at 1
BANK = 19.0
SPEEDS = [[(84, 44.0), (150, 74.0), (222, 75.0), (244, 66.0), (262, 67.0), (300, 76.0), (360, 76.0)],
          [(84, 46.0), (150, 70.0), (222, 72.0), (244, 65.0), (262, 66.0), (300, 73.0), (360, 73.0)]]              # metres a second
STARTS_AT = (0.0, 13.0)                        # seat 2's car is in front
LANES = [[(84, -2.6), (112, -2.6), (140, -4.4), (232, -4.6), (262, 0.2), (300, 1.0), (332, 0.4)],
         [(84, 2.6), (120, 2.6), (150, 0.6), (226, 0.4), (256, 3.6), (300, 4.2), (332, 4.2)]]                      # metres right of the road's middle
TURN = 96.0                                    # how far a wheel turns in a full bend, in degrees


def _driven(speeds):
    """How far along the road a car is at each frame from the start of play."""
    at = [0.0]
    for f in range(PLAY[0], LENGTH):
        at.append(at[-1] + keyed(speeds, f) / FPS)
    return at


_ALONG = [_driven(speeds) for speeds in SPEEDS]


def along(seat, f):
    """Metres along the road for a seat's car (0 or 1) at frame f."""
    k = min(max(0.0, f - PLAY[0]), len(_ALONG[seat]) - 1.0)
    i = min(int(k), len(_ALONG[seat]) - 2)
    a, b = _ALONG[seat][i], _ALONG[seat][i + 1]
    return STARTS_AT[seat] + a + (b - a) * (k - i)


def bend(s):
    return keyed(BENDS, s)


def drift(seat, f):
    """How fast a car crosses the road, in metres a second."""
    return (keyed(LANES[seat], f + 2) - keyed(LANES[seat], f - 2)) * FPS / 4


def steer(seat, f):
    """How far a seat's wheel is turned at frame f, in degrees, clockwise to the player: into the bend a little ahead of the car, and across the road."""
    on = smooth(phase(f, PLAY[0], PLAY[0] + 8)) * (1 - smooth(phase(f, PLAY[1] - 4, PLAY[1] + 10)))
    shake = 2.5 * math.sin(f * 0.55 + seat * 1.9) + 1.5 * math.sin(f * 0.23 + seat)
    return on * (TURN * bend(along(seat, f) + 14.0) + 5.5 * drift(seat, f + 4) + shake)


def gear(seat, f):
    return [g for at, g in GEARS[seat] if at <= f or at == GEARS[seat][0][0]][-1]


def lever(seat, f):
    """Where a seat's gear lever is at frame f: across (1 is right) and away from the player (1), passing through the gate's middle."""
    at = [(k, GATE[g]) for k, g in GEARS[seat]]
    across, away = [], []
    for (_, (a0, b0)), (k, (a1, b1)) in zip(at, at[1:]):
        across += [(k - 3, a0), (k, a0), (k + 3, a1)] if a0 != a1 else [(k, a0)]
        away += [(k - 3, b0), (k, 0.0), (k + 3, 0.0), (k + 6, b1)] if a0 != a1 else [(k - 3, b0), (k + 3, b1)]
    return keyed(across, f), keyed(away, f)


def wide(f):
    """How far seat 1's camera has drawn away from its car (0 to 1)."""
    (_, out), (_, back) = VIEWS_PRESSED
    return smooth(phase(f, out + 2, out + 16)) * (1 - smooth(phase(f, back + 2, back + 16)))


def view_pressed(name, f):
    return pressed(f, [(at, at + 3) for colour, at in VIEWS_PRESSED if colour == name])


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
