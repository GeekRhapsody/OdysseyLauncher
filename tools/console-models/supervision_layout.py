"""The Watara Supervision's measurements, shared by supervision_print.py (which draws its printing), supervision_video.py (its screen) and
supervision.py (which builds it). Plain Python: Blender's Python imports it too.

The Supervision (1992), Watara's own two-piece model, number 9205: its controls and its screen, joined by a bellows neck. Measured from
photographs whose cameras were solved together: Evan-Amos's three-quarter views from either end, its side bent and flat, and Letzte*Spieler's from
above, on Wikimedia Commons, and the Home Computer Museum's from above (medians 0.6 to 2.0 pixels of 1920). Their scale is a 2 euro coin's,
25.75 mm across, beside it in Letzte*Spieler's: it makes the bezel's window 60 mm square (Wikipedia gives the screen 61). The backs are from two
straight photographs of the plain back, without the fold-out legs that some have (an eBay seller's and trooper.se's).

Millimetres, each unit in its own frame: x from its middle to the right, y back from its face, z up; the controls' z = 0 is the +pad's
middle, the screen unit's the window's. The neck has two positions, 3 and 31 degrees in the photographs; both units turn about its middle
(HINGE in the controls' frame, UNIT_HINGE in the screen unit's).

One texture (ATLAS square, REGIONS, each with its view in VIEWS): the two faces, the two backs, the two walls unrolled (their view: along the
wall from the outline's first corner, and back from the face), the cartridge's label side, and swatches. The LCD and the battery light are the
card's `video` material (VIDEO: the LCD over a strip of the light's colour).
"""

import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


# ---- The controls ----------------------------------------------------------------------------------------------------------------
CONTROLS = dict(half=52.6, z=(-51.1, 33.3), depth=26.8, top=8.0, foot=45.0)      # its outline's corners' radii
RIM = dict(x=45.3, z=(-45.6, 8.0), r=38.0)                                       # the groove round the face, which runs over the edges at its top


def controls_outline():
    """The controls seen from the front, anticlockwise from the right side's middle, at their widest."""
    h, (z0, z1), t, r = CONTROLS["half"], CONTROLS["z"], CONTROLS["top"], CONTROLS["foot"]
    return arc(h - t, z1 - t, t, 0, 90, 6) + arc(-h + t, z1 - t, t, 90, 180, 6) + arc(-h + r, z0 + r, r, 180, 270, 14) + arc(h - r, z0 + r, r, 270, 360, 14)


def rim_line():
    """The groove on the face, from its top left round the foot to its top right."""
    x, (z0, z1), r = RIM["x"], RIM["z"], RIM["r"]
    return [(-x, z1)] + arc(-x + r, z0 + r, r, 180, 270, 20) + arc(x - r, z0 + r, r, 270, 360, 20) + [(x, z1)]


DPAD = dict(at=(-21.7, 0.0), half=14.2, r=3.6, up=2.0, ridge=2.45, dome=1.9)      # its middle to a corner; the cross's ridges' half width
AB = dict(b=(12.0, -6.0), a=(31.2, 5.0), r=6.75, up=2.7)
PILLS = dict(select=(2.9, 21.2), start=(22.4, 21.2), size=(11.8, 3.3), up=1.9)
SLOTS = [((22.4, 37.1), -19.4), ((19.5, 34.2), -22.45), ((16.5, 31.2), -25.4)]     # the speaker's: x from and to, z
SLOT = 1.25
NAME = dict(x=(-32.6, 11.3), z=(-26.0, -20.2))
JACK = dict(at=(0.0, 11.2), r=2.6)                                                # PHONES, in the foot's wall: x and y
DOOR = dict(plate=(-35.0, 35.0, -37.5, 28.5), latch=(-9.5, 9.5, 29.4), door=(-30.0, 30.0, -37.5, 25.0), up=0.9)


def door_outline():
    """The raised plate round the batteries' door, seen from the front, anticlockwise from its foot's right end."""
    x0, x1, z0, z1 = DOOR["plate"]
    a0, a1, top = DOOR["latch"]
    return [(31.0, z0), (x1, z0 + 5.0), (x1, z1 - 2.0), (x1 - 2.0, z1), (a1 + 1.2, z1), (a1 - 1.2, top), (a0 + 1.2, top), (a0 - 1.2, z1), (x0 + 2.0, z1), (x0, z1 - 2.0), (x0, z0 + 5.0), (-31.0, z0)]


SCREWS = [(-42.0, 27.5), (42.0, 27.5)]

# ---- The screen unit -------------------------------------------------------------------------------------------------------------
UNIT = dict(half=60.0, z=(-48.9, 48.9), depth=27.9, r=12.0)
BAY = dict(x=28.3, z=22.3, y=16.6)                                                # the cartridge's, open at the top of its back


def unit_outline():
    """The screen unit seen from the front, anticlockwise from its right side, at its widest; the bay's sides are corners of its top."""
    h, (z0, z1), r, b = UNIT["half"], UNIT["z"], UNIT["r"], BAY["x"]
    return (arc(h - r, z1 - r, r, 0, 90, 8) + [(b, z1), (-b, z1)] + arc(-h + r, z1 - r, r, 90, 180, 8) + arc(-h + r, z0 + r, r, 180, 270, 8)
            + arc(h - r, z0 + r, r, 270, 360, 8))


BEZEL = dict(x=(-49.2, 49.9), z=(-39.0, 38.5), r=4.2)
WINDOW = dict(half=30.0, down=4.2)
RULES = dict(z=33.9, x=((-46.4, -21.6), (21.8, 46.5)), width=0.75)
LED = dict(at=(37.0, -3.7), r=1.05)
COVER = dict(x=33.0, z=(-38.0, 22.3), up=1.7)                                      # the raised plate over the cartridge's end
STICKER = (-20.5, 20.5, -14.5, 5.0)
UNIT_SCREWS = [(-49.0, 40.0), (49.0, 40.0), (-43.0, -39.5), (43.0, -39.5)]
SWITCH = dict(x=-28.8, y=15.1)                                                    # in the top wall
WHEELS = dict(volume=(1, -20.0, -5.2), contrast=(-1, -21.6, -6.4))                 # which side, and their recesses' z
WHEEL_Y = (11.3, 17.9)
COMM = dict(z=(4.2, 27.5), y=(11.2, 24.0))
DC = dict(z=(19.2, 25.7), y=(9.8, 16.5))

# ---- The neck --------------------------------------------------------------------------------------------------------------------
HINGE, UNIT_HINGE = (12.7, 40.4), (14.3, -55.2)                                   # (y, z)
NECK = dict(half=43.0, y=(3.4, 21.8), front=9.0, back=4.0, ribs=5, pitch=2.6, deep=2.7)
FLAT, BENT = 2.6, 31.2                                                            # its two positions, degrees


def neck_outline():
    h, (y0, y1), f, b = NECK["half"], NECK["y"], NECK["front"], NECK["back"]
    return arc(h - b, y1 - b, b, 0, 90, 3) + arc(-h + b, y1 - b, b, 90, 180, 3) + arc(-h + f, y0 + f, f, 180, 270, 6) + arc(h - f, y0 + f, f, 270, 360, 6)


# ---- The cartridge: from its contacts' foot up, its label on its back ------------------------------------------------------------
CART = dict(half=26.8, head=27.6, height=56.5, contacts=(24.6, 5.3), body=(0.0, 7.6), top=(0.0, 9.6), head_z=45.6, scoop=(22.6, 47.2, 54.8), label=(-23.8, 23.8, 11.0, 42.2))
SEAT = dict(y=16.9, z=48.4 - 56.5)

# ---- Both cases' edges: (inset, y) from the face to the walls, and from the walls to the back ------------------------------------
FRONT = dict(controls=(7.3, 7.6), unit=(8.6, 7.4))                                # how far in the face starts to turn, and where the walls start
SEAM = dict(controls=9.8, unit=10.8)                                              # the joint round the walls: y
BACK = dict(controls=(1.4, 24.6, 3.2), unit=(1.2, 25.4, 3.4))                      # the walls' draught, where the back's edge starts to turn, how far in it ends


def edge(kind, steps=5):
    d, y = FRONT[kind]
    return [(d * (1 - math.sin(math.pi / 2 * k / steps)), y * (1 - math.cos(math.pi / 2 * k / steps))) for k in range(steps + 1)]


def back_edge(kind, steps=3):
    depth = dict(controls=CONTROLS, unit=UNIT)[kind]["depth"]
    d, y, end = BACK[kind]
    return [(d + (end - d) * (1 - math.cos(math.pi / 2 * k / steps)), y + (depth - y) * math.sin(math.pi / 2 * k / steps)) for k in range(steps + 1)]


# ---- The pose and the light in it ------------------------------------------------------------------------------------------------
YAW, PITCH = -28.0, -21.0                      # its right end towards the viewer, as in Evan-Amos's portrait; the screen, bent, leans a little forward
LAMPS = (((-0.42, -0.74, 0.52), 0.50, 1.3), ((0.10, -0.10, 0.99), 0.30, 1.4), ((0.90, -0.42, 0.10), 0.10, 1.0), ((0.0, 0.95, 0.31), 0.24, 1.0))
AMBIENT, LEVEL = 0.46, 1.10


def plastic(n):
    """How much of its colour plastic shows where it faces n, one of the card's own directions."""
    return min(1.0, LEVEL * (AMBIENT + sum(power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp for lamp, power, sharp in LAMPS)))


# The launcher's lights in the Console theme (theme.toml's look, linear): which way each comes from, seen on the card, and its colour.
LIGHTS = (((0.507, -0.760, 0.405), (1.0, 1.0, 1.0)), ((-0.742, -0.636, 0.212), (0.108, 0.139, 0.5)), ((0.0, -0.406, -0.914), (0.25, 0.070, 0.029)))
GLOOM = (0.030, 0.030, 0.040)


def cast(n):
    """The tint that takes the lights' own colours back out of what faces n: blue ahead and on the left, warm from below. All but a little; none
    on the back, which only shows when the card is turned, into other light."""
    light = [g + sum(colour[c] * max(0.0, sum(p * q for p, q in zip(n, way))) for way, colour in LIGHTS) for c, g in enumerate(GLOOM)]
    much = 0.8 * min(1.0, max(0.0, (0.1 - n[1]) / 0.45, (-n[2] - 0.3) / 0.4))
    return tuple((min(light) / v) ** much for v in light)


# ---- The textures ----------------------------------------------------------------------------------------------------------------
COLOURS = dict(case="#9C9D99", key="#1C1C1E", turquoise="#5FCDB6", teal="#5CB0A3", bezel="#161616", neck="#38383B", ink="#25221C", dark="#101011",
               well="#4A4B49", groove="#7A7B78", glint="#B4B5B2", pins="#B79A4E", board="#6E7A66", steel="#A9A9A6")
ATLAS = 2048
VIEWS = dict(controls=(-54.5, 54.5, -52.5, 34.5), unit=(-61.5, 61.5, -50.0, 50.0), controls_back=(-54.5, 54.5, -52.5, 34.5),
             unit_back=(-61.5, 61.5, -50.0, 50.0), cart=(-28.0, 28.0, 0.0, 57.0))
REGIONS = dict(controls=(8, 8, 981, 783), unit_back=(1005, 8, 984, 800), unit=(8, 816, 1058, 860), controls_back=(1082, 824, 654, 522),
               cart=(1082, 1354, 316, 321), controls_wall=(8, 1692, 2032, 116), unit_wall=(8, 1816, 2032, 116))
SWATCHES = {name: (40 + 64 * k, 1990) for k, name in enumerate(("case", "key", "turquoise", "bezel", "neck", "dark", "well", "pins", "board", "steel"))}
WALL_Y = (7.0, 27.0)                             # how much of the walls' depth their regions show

LCD_PX = 480                                     # 160 x 160, three pixels each
VIDEO = (LCD_PX, LCD_PX + 32)                    # the LCD, and under it the battery light's colour
# The LCD's four shades, lightest first, and switched off: a running one's in three owners' videos, against its grey case; off, Evan-Amos's.
SHADES = ("#97BC50", "#749C52", "#4F7850", "#2C5042")
LCD_OFF = "#7F9443"
LED_OFF, LED_LIT = "#4A4644", "#FF2A3C"


def perimeter(outline):
    """How far along a closed outline each corner is, and the way all round."""
    s = [0.0]
    for p, q in zip(outline, outline[1:] + outline[:1]):
        s.append(s[-1] + math.dist(p, q))
    return s[:-1], s[-1]


def lettering(name):
    """A word of supervision_lettering.svg: its outlines, (x, up) in millimetres."""
    source = open(os.path.join(HERE, "supervision_lettering.svg"), encoding="utf-8").read()
    drawn = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', source).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in part.split())] for part in drawn.replace("z", "").split("M")[1:]]


# ---- The focused clip, which the video follows -----------------------------------------------------------------------------------
FPS, LENGTH = 30, 300
APPEARS, TURNS, DROPS, SEATED = 6, 26, 38, 48
ON, TITLE, START, PLAY = 54, 94, 112, 118
FLATTENS, IS_FLAT, BENDS, IS_BENT = 142, 160, 206, 224                             # the neck straightened, and bent again
OFF, RISES, GONE = 262, 268, 284
SHOTS = dict(a=(130, 152, 176, 214, 236), b=(140, 164, 196, 226, 246))
STEPS = [(122, 0, 1), (146, 0, -1), (158, 0, -1), (182, 0, 1), (190, 1, 0), (218, 0, 1), (230, 0, -1), (242, 0, -1)]      # the +pad: when, and which way (x, up)
