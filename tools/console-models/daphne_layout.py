"""The Daphne card, Cinematronics's Dragon's Lair upright of 1983 with a made-up laserdisc game in it: the measurements and the clip's timing, shared by daphne_print.py
(the printing and the still screen), daphne_screens.py and daphne_video.py (the screen) and daphne.py (the model). Plain Python: Blender's Python imports it too.

Daphne plays laserdisc games, which everyone knows by this one. Five photographs of five machines were solved together (two of a dealer's, an owner's, a restorer's, and
the front of the Australian museum ACMI's own; medians 1.1 to 1.9 pixels, and 4.3 in the restorer's), and a close photograph of the control panel gave its curve and its
controls. No source gave the cabinet's size (the Smithsonian's page for theirs was behind a bot check), so the scale is its buttons', whose rims are 33 mm across on
machines of the time: 638 mm wide, 794 deep at the top and 1823 high, 25 by 31 by 72 inches.

Millimetres, in arcade_midway_layout.py's frame: x from the middle (to the player's right), y back from the sides' foremost point, their knee, z up from the floor; the screen
in its slope's own frame; the control panel in its own: v along its curved top from its front edge, and down its front below 0.
"""

import math

from arcade_kit import keyed

ATLAS = 2048

# ---- The cabinet -------------------------------------------------------------------------------------------------------

INNER, OUTER = 299.0, 319.0
# A side's outline (y, z, radius), from the top of its front edge down to its foot: the corners up to MOULDED carry the T-moulding. Its back leans in towards the floor
SIDE = [(358.0, 1823.0, 46.0), (0.0, 892.0, 30.0), (0.0, 0.0, 0.0), (744.0, 0.0, 10.0), (794.0, 1823.0, 8.0)]
MOULDED = 3
# The sign, in three faces that stand out between the sides: its foot and its top at the middle face (y, z), half that face's width, and its foot and top at the sides
SIGN = dict(mid=((167.0, 1653.0), (226.0, 1784.0)), half=172.0, end=((291.0, 1646.0), (340.0, 1776.0)), lip=(20.0, 16.0))      # lip: the black frame under it and over it
SCORES = ((529.0, 1260.0), (529.0, 1544.0))    # the black panel with the scores and the speakers
SURROUND = ((238.0, 1001.0), (529.0, 1260.0))     # the black glass over the screen, lying back from the control panel to the scores' foot
SCREEN = dict(tube=(386.0, 290.0), bulge=12.0, s=206.0, depth=14.0)        # a 19-inch tube's picture
OPENING = dict(x=190.0, s=(63.5, 348.5), r=22.0)                           # where it shows: half its width, its foot and top, its corners
BOX = dict(front=6.0, high=800.0)
BACK = [(786.0, 1816.0), (737.0, 6.0), (725.0, 6.0), (774.0, 1804.0)]      # the back, and the lid over everything
LID = [(352.0, 1800.0), (352.0, 1817.0), (786.0, 1817.0), (786.0, 1804.0)]

# ---- The control panel: its front, its flat part and its back turned up -----------------------------------------------------

SLOPE = math.radians(13.5)
RISE = math.tan(SLOPE)
PANEL_Z = 894.6                                # its flat part's height at y = 0
FRONT, FOOT = 14.0, 797.0
CURVE = [(y, PANEL_Z + RISE * y) for y in (FRONT, 58.0, 102.0, 142.0)] + [(160.0, 934.5), (178.0, 942.5), (196.0, 955.0), (214.0, 972.5), (234.0, 998.0)]


def along(y):
    """How far along the control panel's top, from its front edge, the curve is at a depth y."""
    v = 0.0
    for (y0, z0), (y1, z1) in zip(CURVE, CURVE[1:]):
        if y <= y1:
            return v + math.hypot(y1 - y0, z1 - z0) * (y - y0) / (y1 - y0)
        v += math.hypot(y1 - y0, z1 - z0)
    return v


LONG = along(CURVE[-1][0])
TOP = 0.0                                      # the controls are made on a level top, then leant with the panel's flat part
STICKS = dict(p1=(-3.0, 92.0), washer=20.0, shaft=5.0, ball=17.5, high=42.0, pivot=24.0)      # places in the flat part's frame: v back from y = 0
BUTTONS = dict(sword=[(-160.0, 98.0), (149.0, 98.0)], start=[(-262.0, 121.0), (-262.0, 72.0)], rim=16.7, cap=10.5, high=10.0)


def drawn_at(v):
    """A control's place along the panel's print: the flat part's own frame starts at y = 0, the print at the panel's edge."""
    return v - FRONT / math.cos(SLOPE)


# ---- The score panel and the front -----------------------------------------------------------------------------------------

GRILLES = [(-248.0, -97.0), (98.0, 249.0)]     # the speakers' grilles: left and right edges, between the heights below
GRILLE_Z = (1350.0, 1498.0)
WINDOWS = dict(score1=(-57.0, 63.0, 1462.0, 1488.0), lives1=(-6.0, 11.0, 1431.0, 1456.0), score2=(-57.0, 63.0, 1384.0, 1410.0), lives2=(-6.0, 11.0, 1354.0, 1379.0), credits=(-24.0, 13.0, 1309.0, 1334.0))
PLATE = dict(x=(-172.0, 169.0), z=(434.0, 728.0))                                                      # the coin door's steel frame
DOOR = dict(x=(-148.0, 145.0), z=(450.0, 708.0), r=12.0, out=6.0)
SLOTS = [(-60.0, 651.0), (31.0, 651.0)]        # the coin slots' middles: (x, z)
LOCKS = [(113.0, 575.0)]
COIN = dict(money=40.0)                        # a quarter is 24.3 mm across, and is drawn larger, to be seen
# The side's sticker: half its width, its height, and on each side its middle's depth and its foot's height. It reads the same way round on both, and the left one is lower, as
# four of the photographs show on three machines
ART = dict(half=273.0, high=819.0, right=(495.0, 736.0), left=(430.0, 446.0))

# ---- The print -----------------------------------------------------------------------------------------------------------

COLOURS = dict(body=(30, 31, 34), mould=(62, 64, 70), dark=(22, 22, 25), inside=(13, 13, 15), steel=(172, 174, 178), black=(24, 24, 27), rubber=(60, 61, 66), red=(214, 24, 28), redrim=(182, 16, 22),
               ivory=(232, 231, 222), ivoryrim=(212, 211, 202), lip=(48, 50, 55), frame=(46, 47, 52), money=(186, 186, 182))
# The bright ones stand clear of the sticker, and of the texture's own edges, past which its small copies would fetch their colours
REGIONS = dict(art=(40, 20, 800, 1200), side=(888, 4, 320, 740), front=(1220, 4, 544, 725), leds=(1776, 4, 230, 330), back=(1776, 346, 230, 390), sign=(888, 768, 1120, 232), panel=(888, 1020, 1120, 652),
               scores=(40, 1260, 800, 380))
WING = math.hypot(INNER - SIGN["half"], SIGN["end"][0][0] - SIGN["mid"][0][0])
VIEWS = dict(art=(-ART["half"], ART["half"], 0.0, ART["high"]), side=(0.0, 794.0, 0.0, 1823.0), front=(-300.0, 300.0, 0.0, 800.0), leds=(0.0, 120.0, 0.0, 150.0), back=(-300.0, 300.0, 0.0, 1816.0),
             sign=(-SIGN["half"] - WING, SIGN["half"] + WING, 0.0, math.dist(*SIGN["mid"])), panel=(-299.0, 299.0, FOOT - CURVE[0][1], LONG), scores=(-299.0, 299.0, 1260.0, 1544.0))
SWATCH_AT = (40, 1722)                          # the first swatch (arcade_kit.swatch)
# What the red figures show, each a strip of the print's leds region: (window, its figures, when they come up). The ones at rest are the last game's
FIGURES = dict(last=("score1", "021340"), none1=("lives1", "0"), blank2=("score2", "000000"), none2=("lives2", "0"), broke=("credits", "00"),
               credit=("credits", "01"), zero=("score1", "000000"), three=("lives1", "3"), spent=("credits", "00"), leap=("score1", "000495"), blow=("score1", "001326"), safe=("score1", "002191"))
AT_REST = ("last", "none1", "blank2", "none2", "broke")

# ---- The focused clip, which the video follows -----------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
SCREEN_PX = (640, 480)
COIN_SHOWN, COIN_IN = (16, 26), (34, 46)       # the coin comes up in front of its slot, then goes in
CREDIT = 47
START = 72                                     # START goes down
PLAY = (78, 334)                               # the story, from the cut after START
TITLE = (334, 352)                             # back to the title
SCENES = (78, 168, 258)                        # the hall, the well and the door
LEAP = 136                                     # the stick goes right, and he leaps
SWORD = 214                                    # the sword button, and he strikes
DIVE = 284                                     # the stick goes left, and he dives for the door
FLASHES = ((122, 142), (200, 218), (268, 288))      # what tells the player what to do, flashing until he does it
SHOWN = dict(credit=(CREDIT, START + 1), zero=(PLAY[0], 158), three=(PLAY[0], LENGTH), spent=(START + 1, LENGTH), leap=(158, 224), blow=(224, 302), safe=(302, LENGTH))      # when each figure shows
LEANS = [(LEAP - 1, 0.0), (LEAP + 2, 1.0), (LEAP + 14, 1.0), (LEAP + 18, 0.0), (DIVE - 1, 0.0), (DIVE + 2, -1.0), (DIVE + 14, -1.0), (DIVE + 18, 0.0)]


def stick(f):
    """Where the stick is at frame f: (across, towards the player), each -1 to 1. The hero follows it."""
    return keyed(LEANS, f), 0.0


def opening(steps=4):
    """Where the screen shows through the black glass, anticlockwise from its lower left: (x, s)."""
    x, (s0, s1), r = OPENING["x"], OPENING["s"], OPENING["r"]
    out = []
    for cx, cs, a0 in ((-x + r, s0 + r, 180), (x - r, s0 + r, 270), (x - r, s1 - r, 0), (-x + r, s1 - r, 90)):
        out += [(cx + r * math.cos(math.radians(a0 + 90 * k / steps)), cs + r * math.sin(math.radians(a0 + 90 * k / steps))) for k in range(steps + 1)]
    return out


def strip(name):
    """A figure's strip in the leds region: (left, right, foot, top) in its millimetres, one under another, two to a row for the short ones."""
    k = list(FIGURES).index(name)
    high = 150.0 / len(FIGURES)
    return 0.0, 120.0, 150.0 - high * (k + 1), 150.0 - high * k


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
