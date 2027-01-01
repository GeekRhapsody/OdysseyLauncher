"""The MAME card, Nintendo's Donkey Kong upright of 1981 with a made-up game in it: the measurements and the clip's timing, shared by mame_print.py (the
printing and the still screen), mame_screens.py and mame_video.py (the screen) and mame.py (the model). Plain Python: Blender's Python imports it too.

MAME plays every arcade game, so its card is a famous cabinet too, as unlike the Arcade card's as can be: square where that one curves, and sky blue in a white
T-moulding, with a printed oval on each side, a striped surround over a screen that lies back deep inside, and an orange JUMP button. Four photographs of four
machines were solved together (the medians of their errors 0.3 to 4 pixels), and the side's outline read off three of them, which agree to 10 mm or so.
Nintendo's flyer for the same cabinet (Popeye's) gives 1700 mm high, 850 deep and 600 wide: the photographs make that 600 the width between the sides, and 640
across them. MAME's name and mark aren't on it: they are trademarks, and no real cabinet wore them.

Millimetres, in arcade_midway_layout.py's frame: x from the middle (to the player's right), y back from the sides' foremost point, z up from the floor; the
sign, the screen's glass and the tube in their slopes' own frames; the control panel in its own: v back from y = 0, along its top.
"""

import math

from arcade_kit import keyed

ATLAS = 2048

# ---- The cabinet -------------------------------------------------------------------------------------------------------

INNER, OUTER = 300.0, 320.0
# A side's outline (y, z, radius), from the top of its front edge down to its foot: the corners up to MOULDED carry the T-moulding
SIDE = [(249.0, 1700.0, 24.0), (226.0, 1652.0, 0.0), (212.0, 1600.0, 0.0), (199.0, 1540.0, 0.0), (187.0, 1470.0, 0.0), (174.0, 1380.0, 0.0), (165.0, 1305.0, 0.0), (156.0, 1220.0, 0.0),
        (147.0, 1130.0, 0.0), (140.0, 1075.0, 0.0), (128.0, 1034.0, 0.0), (104.0, 995.0, 0.0), (60.0, 950.0, 0.0), (22.0, 916.0, 0.0), (5.0, 888.0, 0.0), (0.0, 862.0, 0.0), (0.0, 669.0, 12.0),
        (30.0, 636.0, 0.0), (43.0, 606.0, 0.0), (51.0, 570.0, 0.0), (56.0, 520.0, 0.0), (59.0, 440.0, 0.0), (61.0, 62.0, 14.0), (693.0, 62.0, 0.0), (850.0, 88.0, 8.0), (850.0, 1700.0, 6.0)]
MOULDED = 23
SIGN = ((204.0, 1537.0), (236.0, 1665.0))      # the sign: its foot and its top (y, z)
SURROUND = ((220.0, 1007.0), (232.0, 1507.0))  # the glass in front of the screen, its striped border printed on it
# The opening in the border: its corners (x, s), and the round badges over them (x, s, radius), the lower pair larger
OPENING = [(-207.0, 73.0), (207.0, 73.0), (238.0, 470.0), (-238.0, 470.0)]
BADGES = [(-224.0, 66.0, 57.0), (224.0, 66.0, 57.0), (246.0, 476.0, 42.0), (-246.0, 476.0, 42.0)]
TUBE = ((250.0, 1062.0), (426.0, 1407.0))      # the tube's face, from its foot to its top. The real one lies back 37 degrees, from (300, 1056) to (535, 1370): at the
# card's angle the border would hide part of it, so here it lies back 27, and nearer its glass
SCREEN = dict(tube=(290.0, 387.0), bulge=10.0, s=196.0, depth=-1.5)
CARD = ((205.0, 936.0), (220.0, 1007.0))       # the black strip between the control panel and the glass, with the instructions on it
BACK = 842.0
BOX = dict(front=88.0, high=676.0, foot=62.0)
APRON = dict(front=4.0, z=(673.0, 866.0), mould=881.0)                     # the board under the control panel's front, and the T-moulding along its top
PLINTH = dict(x=289.0, y=(94.0, 690.0), z=66.0)

# ---- The control panel -----------------------------------------------------------------------------------------------------

SLOPE = math.radians(16.5)
PANEL_Z = 881.0                                # its top's height at y = 0
PANEL = dict(front=6.0, back=206.0, foot=860.0)
TOP = 0.0                                      # the controls are made on a level top, then leant with the panel
STICKS = dict(p1=(-102.0, 110.0), shaft=5.0, ball=17.5, high=42.0, pivot=24.0, washer=17.0)
BUTTONS = dict(start=[(6.0, 158.0), (47.0, 158.0)], jump=[(153.0, 158.0)], rim=17.5, cap=12.5, high=8.0)

# ---- The front and its coin door ------------------------------------------------------------------------------------------

DOOR = dict(x=(-162.0, 172.0), z=(198.0, 645.0), r=3.0, out=4.0)
PLATES = [(-45.0, 550.0), (62.0, 550.0)]       # the coin plates' middles: (x, z), each 75 x 125
SLOTS = [(-45.0, 590.0), (62.0, 590.0)]
LOCKS = [(-118.0, 441.0)]
COIN = dict(money=40.0)                        # a quarter is 24.3 mm across, and is drawn larger, to be seen
ART_MIDDLE = 522.0                             # the middle of the side's sticker: each side has it the same way round, as its words must read
STICKER = dict(z=(900.0, 1560.0), half=272.0, title=(1556.0, 205.0, 54.0), maker=(886.0, 105.0, 28.0))       # its oval, and its two plates: (z, half its width, half its height)

# ---- The print -----------------------------------------------------------------------------------------------------------

COLOURS = dict(body=(94, 172, 216), front=(100, 184, 212), mould=(226, 226, 220), dark=(19, 19, 21), inside=(12, 12, 14), steel=(166, 168, 172), black=(24, 24, 27), rubber=(30, 30, 33), blue=(28, 98, 208), bluerim=(22, 78, 170),
               orange=(240, 104, 26), orangerim=(204, 84, 20), money=(186, 186, 182))
REGIONS = dict(side=(4, 4, 704, 1356), sign=(716, 4, 1100, 244), panel=(716, 256, 1100, 384), surround=(716, 648, 720, 600), front=(1444, 648, 590, 608), apron=(716, 1256, 800, 268), card=(4, 1368, 704, 86))
VIEWS = dict(side=(0.0, 851.0, 61.0, 1701.0), sign=(-300.0, 300.0, 0.0, 132.0), panel=(-300.0, 300.0, 2.0, 212.0), surround=(-300.0, 300.0, 0.0, 500.2), front=(-300.0, 300.0, 60.0, 678.0), apron=(-300.0, 300.0, 670.0, 870.0),
             card=(-300.0, 300.0, 0.0, 72.6))
SWATCH_AT = (1526, 1266)                       # the first swatch (arcade_kit.swatch)

# ---- The focused clip, which the video follows -----------------------------------------------------------------------------

FPS = 30
LENGTH = 360                                   # 12 s
DRAWN = (224, 256)                             # what boards like this one drew, on a 4:3 tube stood on its side
SCREEN_PX = (448, 512)
COIN_SHOWN, COIN_IN = (16, 26), (34, 46)       # the coin comes up in front of its slot, then goes in
CREDIT = 47
START = 72                                     # START goes down
PLAY = (78, 334)                               # the museum, from the flash after START
TITLE = (334, 352)                             # back to the title
# The watchman's way through the museum: (frame, x, feet's y) in the picture's pixels, straight from one to the next; and his jumps, (frame he leaves the floor, frames in the air)
WAY = [(90, 24, 232), (149, 136, 232), (170, 136, 192), (221, 40, 192), (242, 40, 152), (272, 120, 152), (280, 120, 152), (302, 178, 152), (306, 192, 152), (336, 192, 107)]
JUMPS = [(126, 16), (181, 17), (248, 16), (299, 7)]
RIDES = (336,)                                 # the legs of his way he rides in the lift, by the frame each ends


def opening(steps=7):
    """The opening in the screen's printed border, anticlockwise from its lower left: straight edges, and round each badge where they meet."""
    out = []
    for k, ((x, s), (bx, bs, r)) in enumerate(zip(OPENING, BADGES)):
        ends = []
        for px, ps in (OPENING[k - 1], OPENING[(k + 1) % 4]):                     # where the badge's rim crosses the edges that meet under it
            dx, ds = px - x, ps - s
            size = math.hypot(dx, ds)
            dx, ds = dx / size, ds / size
            b, c = (x - bx) * dx + (s - bs) * ds, (x - bx) ** 2 + (s - bs) ** 2 - r * r
            t = -b + math.sqrt(b * b - c)
            ends.append(math.atan2(s + t * ds - bs, x + t * dx - bx))
        a, turn = ends[0], (ends[1] - ends[0] + math.pi) % (2 * math.pi) - math.pi
        out += [(bx + r * math.cos(a + turn * i / steps), bs + r * math.sin(a + turn * i / steps)) for i in range(steps + 1)]
    return out


def stick(f):
    """Where the stick is at frame f: (across, towards the player), each -1 to 1: across as he runs, up as he climbs, upright as he stands or rides."""
    points = [[(0, 0.0)], [(0, 0.0)]]
    for (f0, x0, y0), (f1, x1, y1) in zip(WAY, WAY[1:]):
        push = ((x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0))
        for axis, value in enumerate(push):
            points[axis] += [(f0 - 1, points[axis][-1][1]), (f0 + 2, float(value) if f1 not in RIDES else 0.0)]
    return keyed(points[0], f), keyed(points[1], f)


def title_time(f):
    """Frames since the title came up, which runs on round the loop."""
    return f - TITLE[0] + (LENGTH if f < TITLE[0] else 0)
