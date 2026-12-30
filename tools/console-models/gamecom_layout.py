"""The Game.com card's measurements and timing, shared by gamecom_print.py (its printing), gamecom_video.py (its display) and
gamecom.py (which builds it). Plain Python: Blender's Python imports it too.

Tiger's first Game.com (1997). Five photographs were solved together (Evan-Amos's four of 2014 and his square-on one of 2010, all
on Wikimedia Commons), each camera from 20 to 25 points and the case's own outline in 120 directions: the outlines agree to half a
pixel of 1920. The width is Wikipedia's 190 mm. They make it 112 mm tall and 23 mm deep where Wikipedia says 108 and 19: with a
19 mm case the outlines fit clearly worse, and its four AA cells (14.5 mm) lie under the stylus.

Millimetres, standing up: x from the middle, left to right; z up from the bottom edge; y back from the flat of the face, so what
stands out of the face has a negative y. Seen from the front unless it says otherwise.
"""

import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- The case --------------------------------------------------------------------------------------------------------
WIDTH, HEIGHT, DEPTH = 190.0, 111.7, 23.0
HALF = WIDTH / 2
EDGE = 3.0                                       # how deep the sloping edge round the face goes: the front shell's own
# Half the width at each height, where the face's flat ends (CREASE) and where the front shell's sloping edge does (LIP).
CREASE = [(0.0, 89.2), (14.0, 90.0), (25.0, 90.3), (45.0, 90.5), (60.0, 89.9), (80.0, 88.25), (95.0, 86.2), (112.0, 83.4)]
LIP = [(0.0, 91.2), (14.0, 92.4), (25.0, 93.1), (45.0, 94.2), (60.0, 94.4), (80.0, 94.0), (95.0, 93.4), (112.0, 92.4)]
SLOTS = ((11.0, 53.0), (55.5, 97.5))             # the cartridges', in its right end: their heights
SLOT_Y = (6.5, 21.2)
SLOT_DEEP = 50.0
NOTCH = dict(z=(32.0, 76.5), r=6.0)              # the thumb's, in the back's edge
SIDE = (11.0, 22.0, 32.0, 42.5, 53.0, 55.5, 66.0, 76.5, 87.0, 97.5)      # corners of the sides, so that the slots end on some
BACK = ((0.0, 8.0), (0.6, 15.7), (0.95, 18.5), (1.9, 20.8), (3.4, 22.4), (5.2, 23.0))      # (inset, y): the walls, and the back's edge


def between(table, z):
    """The table's value at z, straight between its rows."""
    for (z0, v0), (z1, v1) in zip(table, table[1:]):
        if z <= z1:
            return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return table[-1][1]


def bow(kind):
    """The top and bottom edges' heights at x: their middles, and how far they have bent by x = 75."""
    top, sag, bottom, rise = dict(crease=(109.0, 2.4, 6.3, -0.3), lip=(111.2, 2.3, 1.2, 1.1), rim=(111.7, 2.1, 0.0, 1.55))[kind]
    return (lambda x: top - sag * (x / 75.0) ** 2), (lambda x: bottom + rise * (x / 75.0) ** 2)


def half(kind, z):
    return between(CREASE, z) if kind == "crease" else between(LIP, z) + (0.7 if kind == "rim" else 0.0)


def corner(a, c, b, n=7):
    """A corner c rounded from a to b."""
    k = 0.55
    p, q = ([u + (w - u) * k for u, w in zip(s, c)] for s in (a, b))
    out = []
    for i in range(n):
        t = i / (n - 1)
        out.append(tuple((1 - t) ** 3 * s + 3 * t * (1 - t) ** 2 * u + 3 * t * t * (1 - t) * v + t ** 3 * e for s, u, v, e in zip(a, p, q, b)))
    return out


def outline(kind):
    """An edge of the case, anticlockwise from the right end of its bottom, the same number of corners whichever it is."""
    top, bottom = bow(kind)
    low, high = (12.8, 102.5) if kind == "crease" else (SIDE[0], 100.6)
    side = [z for z in SIDE if low < z < high] if kind == "crease" else SIDE[1:]
    r = 5.0 if kind == "crease" else 9.0
    xb, xt = half(kind, bottom(85.0)) - (low - bottom(85.0)), half(kind, top(85.0)) - r
    right = corner((xb, bottom(xb)), (half(kind, bottom(85.0)), bottom(88.0)), (half(kind, low), low))
    right += [(half(kind, z), z) for z in side]
    right += corner((half(kind, high), high), (half(kind, top(85.0)), top(88.0)), (xt, top(xt)))
    across = [xt * k / 6 for k in range(5, -6, -1)]
    along = [xb * k / 6 for k in range(-5, 6)]
    return (right + [(x, top(x)) for x in across] + [(-x, z) for x, z in reversed(right)] + [(x, bottom(x)) for x in along])


# ---- The face -------------------------------------------------------------------------------------------------------
BAND = [(-96.0, 37.2), (-90.0, 37.4), (-85.0, 37.7), (-80.0, 37.5), (-75.0, 36.6), (-70.0, 35.6), (-65.0, 34.7), (-58.0, 33.8),
        (-50.0, 33.0), (-40.0, 32.8), (40.0, 32.8), (50.0, 33.1), (55.0, 33.4), (60.0, 34.1), (65.0, 35.0), (70.0, 35.9), (75.0, 36.7),
        (80.0, 37.2), (85.0, 37.6), (90.0, 37.7), (96.0, 37.6)]                      # the charcoal band's top edge
BEZEL = dict(x=(-45.2, 45.2), z=(39.4, 99.4))                                    # the slope round the display
GLASS = dict(x=(-32.75, 32.75), z=(42.4, 96.3), down=1.6)
SPEAKER = [((-77.7, 98.4), (-54.6, 96.8), 9), ((-81.0, 96.5), (-55.0, 93.3), 10), ((-81.3, 94.2), (-55.6, 89.7), 10), ((-81.7, 91.9), (-56.3, 86.0), 10),
           ((-79.3, 88.9), (-57.0, 82.6), 9)]                                     # its rows: the first hole, the last, how many
DPAD = dict(at=(-65.0, 58.9), well=(15.4, 14.1), disc=(13.3, 12.2, 11.5), up=3.3, half=9.9, arm=3.1, dome=2.9, turn=-4.0)
POWER = dict(at=(56.8, 92.6), well=4.15, r=2.75, down=1.2)
KEYS = dict(a=(57.9, 68.9), b=(74.7, 74.2), c=(59.0, 53.9), d=(75.7, 59.1))
KEY = dict(r=4.85, up=1.0)
PILLS = (((55.7, 68.0), (77.0, 74.8)), ((56.7, 52.9), (77.9, 59.6)))              # each dish's two round ends
PILL = dict(r=5.9, down=1.6)
GUTTER = dict(path=[(52.8, 38.0), (58.1, 38.9), (64.4, 40.0), (70.7, 40.9), (77.0, 41.75), (83.2, 42.3), (90.6, 42.5)], r=2.4, down=1.5)
TEALS = dict(menu=(58.1, 38.85, 8.5), sound=(70.6, 40.85, 6.5), pause=(82.9, 42.2, 3.0))      # each small key's middle and slant
TEAL = dict(length=11.6, width=2.5, up=-0.4)

# ---- The stylus: a pen lying half out of its groove, between a nose and a tail moulded into the band -----------------
AXIS = 20.2                                      # its height
STYLUS = [(-21.0, 0.5), (-20.6, 2.3), (-19.6, 3.7), (-18.0, 4.45), (-14.0, 4.75), (0.0, 4.8), (12.0, 4.6), (24.0, 4.05), (36.0, 3.25), (45.2, 2.6), (45.7, 2.3), (48.4, 0.35)]
REST = dict(x=(-19.2, 0.6), floor=2.7, ramp=3.4)                                   # the thumb's rest, scooped out of it
NOSE = [(-54.7, 0.5), (-54.2, 1.2), (-52.0, 1.75), (-48.0, 2.6), (-43.0, 3.5), (-37.0, 4.35), (-30.0, 5.1), (-24.0, 5.6), (-18.0, 5.85)]
TAIL = [(62.4, 0.4), (62.0, 1.0), (60.0, 1.4), (56.0, 2.0), (51.0, 2.7), (46.6, 3.2)]
LEAN = 3.6                                       # how far the nose's mouth leans back, from the face to its top
STYLUS_WORD = 7.1                                # how far right of the face's TIGER the stylus's is

# ---- The back, seen from the front (so its left is the back view's right) -----------------------------------------
STICKER = (-17.5, 38.9, 57.3, 84.7)
DOOR = (-82.8, 35.4, 37.5)                       # the batteries': its left, right and top; it runs on under the bottom edge
HATCH = (-85.9, -55.3, 45.0, 70.0)               # the backup battery's
SCREWS = [(-44.5, 101.4), (-52.6, 71.2), (-81.7, 64.8), (25.2, 42.7), (-48.6, 52.7)]
HOLES = [(85.5, 102.9), (-79.9, 103.7), (85.3, 8.2)]
FEET = [(81.8, 98.0), (-81.5, 98.0), (-85.4, 12.9), (81.2, 12.9)]
FOOT = dict(r=2.6, up=1.2)

# ---- The cartridge: its label on its back, going in to the left ---------------------------------------------------
CART = dict(long=46.0, wide=41.0, thick=(8.4, 19.4), rail=(1.4, 13.6))             # thick: where it lies behind the face; rail: the step in its sides
CART_LABEL = (2.6, 38.4, 2.4, 26.2)              # across its width, and from its outer end
SLOT = 1                                         # the upper

# ---- The pose ---------------------------------------------------------------------------------------------------------
YAW, PITCH = -30.0, 12.0

# ---- The textures ---------------------------------------------------------------------------------------------------
COLOURS = dict(silver="#DCDDDA", band="#4A4C50", shell="#2B2C2F", disc="#434549", key="#44454A", teal="#46B4C4", stylus="#26262A", dark="#101012",
               pit="#1C1D1F", groove="#323438", ink="#26262A", letter="#D9DADA", sticker="#434A51", cart="#232326")
ATLAS = 2048
VIEWS = dict(face=(-96.0, 96.0, -1.0, 113.0), back=(-96.0, 96.0, -1.0, 113.0), label=(0.0, 41.0, 0.0, 46.0))
REGIONS = dict(face=(8, 8, 1920, 1140), back=(8, 1172, 1152, 684), label=(1184, 1172, 410, 460), end=(1184, 1660, 410, 110))
SWATCHES = {name: (40 + 64 * k, 1990) for k, name in enumerate(COLOURS)}
CART_END = (41.0, 11.0)                          # the cartridge's outer end, in the region `end`

LCD = (200, 160)
SCALE = 2                                        # the video's pixels to one of the LCD's
VIDEO = (410, 338)                               # the whole pane; the LCD in its middle
LCD_AT = (5, 9)
ZONE = 16                                        # the touch screen's lines, every so many of the LCD's pixels
# The LCD's four shades, darkest first, and switched off: the menu in Commons' "Game com.jpg", its paper as light as the case around it allows; off,
# Evan-Amos's photographs.
SHADES = ("#3A444E", "#68746C", "#93A287", "#BAC8A4")
LCD_OFF = "#B9C3BD"
# What faces the viewer's left comes out bluer in the launcher: how much of each colour the display keeps, so that it doesn't.
LCD_CAST = (0.96, 1.0, 0.885)
MADE_UP = ("Titan Frame (Europe)", "megadrive")


def lettering(name):
    """A word of gamecom_lettering.svg: its outlines, (x, z) where it stands on the face."""
    source = open(os.path.join(HERE, "gamecom_lettering.svg"), encoding="utf-8").read()
    drawn = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', source).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in part.split())] for part in drawn.replace("z", "").split("M")[1:]]


# ---- The focused clip, which the video follows ----------------------------------------------------------------------
FPS, LENGTH = 30, 300                            # 10 s
APPEARS, TURNS, FLIPPED, SEATED = 6, 18, 30, 42
ON, MENU = 48, 52                                # ON/OFF pressed; the menu shows
LIFTS, OVER, TOUCH, LEAVES, BACK_IN = 58, 76, 82, 88, 110                           # the stylus: out of its groove, over the screen, its tap
TITLE, START, PLAY = 86, 118, 122
OFF, RISES, GONE = 264, 270, 288
SHOTS = dict(a=(START, 142, 166, 190, 226, 248), b=(154, 202, 238), c=(178,), d=(214,))       # A, B and D fire; C jumps
STEPS = [(126, 148, 1), (156, 176, 1), (184, 198, -1), (206, 258, 1)]             # the D-pad: from, to, which way
ICON = (36, 44)                                  # the menu's CARTRIDGE, in the LCD's pixels


def on_glass(px, py):
    """Where one of the LCD's pixels is on the face: (x, z)."""
    k = (GLASS["x"][1] - GLASS["x"][0]) / VIDEO[0]
    return GLASS["x"][0] + (LCD_AT[0] + px * SCALE) * k, GLASS["z"][1] - (LCD_AT[1] + py * SCALE) * k
