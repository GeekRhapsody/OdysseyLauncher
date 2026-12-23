"""The Sega Game Gear card's measurements, shared by game_gear_print.py (which draws its printing, its lens and its
screens), game_gear.py (which builds it) and game_gear_video.py (which draws its video). Plain Python: Blender's Python
imports it too.

A black Game Gear (1991's MODEL 2110), measured from Evan-Amos's photographs of one on Wikimedia Commons: the cameras of
the four that show its front solved together (to about 0.7 pixels of 3840), scaled by Sega's width, 210 mm (its height
then comes out at 112.4 mm; Sega's is 113), the plan read off them flattened, and the depth of its face at each point
by matching the plastic's grain between them. The back's plan is off his two photographs of it, flattened by SEGA's
mark on its label, whose shape is known; the depths of the edges off dealers' photographs of all four edges square on.
From the lens to the back's battery doors is 33.4 mm, by those edges and Sega's 38 mm for the whole; solving the back's
cameras from the front's gave anything from 31 to 40, so it's the least certain.

Millimetres in handheld.py's frame: x from its middle (left to right), z up from its bottom edge, y back from the lens's
face (negative: standing out in front of it). Outlines run anticlockwise as seen from the front.

One print texture (ATLAS square, REGIONS in pixels (x, y, width, height), and SWATCHES); the lens's video (LENS_PX) is the
whole lens, its still the lens switched off. The lettering is the console's own (game_gear_lettering.svg, traced from the
photographs) and SEGA's mark sega_logo.svg.
"""

import math
import os
import re

from wonderswan_layout import smooth_loop

WIDTH, HEIGHT = 210.0, 112.4

# The outline, its right half from the bottom's middle to the top's (the left is its mirror).
HALF = [(0.0, 0.0), (15.0, 0.05), (30.0, 0.25), (50.0, 0.95), (70.0, 2.2), (80.0, 3.0), (87.5, 4.0), (92.5, 5.6), (96.4, 8.0),
        (100.2, 12.0), (102.4, 16.0), (103.5, 20.0), (104.4, 28.0), (104.9, 40.0), (105.0, 50.0), (104.7, 60.0),
        (104.1, 70.0), (103.2, 80.0), (102.0, 90.0), (101.2, 95.0), (100.3, 100.0), (99.3, 103.4), (97.6, 106.0),
        (94.4, 107.7), (90.0, 108.4), (80.0, 109.3), (70.0, 110.0), (50.0, 111.1), (30.0, 111.9), (15.0, 112.3), (0.0, 112.4)]

# How deep things are: the lens's face at 0, the belt round its middle (its two edges and the seam between the halves),
# the back's flat middle and the battery doors either side of it.
BELT, SEAM, PANEL, BACK = (11.3, 19.6), 15.4, 31.0, 33.4
ROUND = dict(top=9.0, side=11.0, bottom=14.0)  # how far in the front's rounded edge reaches from the outline, by its side
BACK_ROUND = dict(top=14.0, side=9.0, bottom=9.0)

# The glossy island: its groove from the top edge down round the lens (the right half, from the bottom's middle up).
ISLAND_HALF = [(0.0, 27.8), (20.0, 28.1), (33.0, 28.7), (40.0, 30.0), (45.5, 32.6), (50.2, 37.2), (53.3, 42.6), (55.6, 48.0),
               (60.0, 60.4), (66.4, 79.0), (71.6, 95.0), (74.6, 104.0)]
ISLAND_TOP = 75.6                              # where the groove meets the top edge
ISLAND_FACE = -0.1
LENS_HALF = [(0.0, 32.3), (20.0, 32.5), (34.5, 33.3), (40.0, 35.0), (44.4, 38.3), (48.2, 42.6), (51.2, 47.4), (54.9, 57.5),
             (60.0, 71.6), (63.6, 82.0), (65.2, 88.6), (65.2, 92.6), (64.0, 96.2), (61.2, 99.4), (57.0, 101.8), (51.0, 103.5),
             (43.0, 104.5), (20.0, 105.0), (0.0, 105.2)]
# The window in the lens: the grey frame's outer edge (bowed at its top and bottom: its sides, its corners' and its
# middle's heights, its corners' radius), its flat lip, the foot of its bevel, and the LCD's opening.
FRAME = dict(half=39.4, corner=(40.6, 100.8), middle=(39.3, 101.7), r=2.0, lip=1.5, foot=(33.6, 45.0, 96.3), lcd=(32.6, 45.6, 95.8))
FRAME_DEPTH = dict(lip=0.7, foot=2.1, lcd=2.6)

# The lens's video: LENS_PX pixels across LENS (x0, x1, z0, z1); the LCD's 160 x 144 pixels, each 2 x 2, fill LCD_PX (x, y,
# width, height) of it. The Game Gear's pixels are a fifth wider than they're tall: the picture is 64.0 x 48.6 mm.
LENS_PX = (656, 432)
LENS = (-65.6, 65.6, 32.27, 105.23)
LCD = (160, 144)
LCD_PX = (168, 62, 320, 288)
OVALS = [(-54.7, "#C5281F"), (-49.9, "#2FC4A0"), (-44.95, "#1C6FD6")]   # the logo's three: x, colour
OVAL = (94.6, 3.1, 1.2, 52.0)                  # their middles' height, half length, half width and lean
LED = (-48.0, 78.4, 1.55)                      # the power light: x, z, radius
SEGA = (43.3, 58.3, 88.15)                     # SEGA's mark: its left, its right, its foot

# The controls. The D-pad: one dished disc, its cross's arms standing over the quarters between them, an X cut at its middle.
DPAD = dict(at=(-80.8, 66.8), r=11.8, well=12.7, face=-2.0, rim=-3.2, arm=4.3, step=0.7)
BUTTONS = dict(one=(71.3, 59.7), two=(86.8, 71.6))
BUTTON = dict(r=6.0, well=6.8, top=-4.3, dish=0.8)
START = [(68.8, 84.0), (69.3, 83.1), (70.6, 82.7), (72.8, 83.4), (74.7, 85.0), (75.9, 87.2), (76.3, 89.4), (75.8, 91.6),
         (74.8, 93.2), (73.7, 94.0), (72.8, 93.9), (72.3, 93.2),
         (71.2, 90.2), (70.0, 87.0)]
START_AT, START_TOP, START_DOT = (72.2, 88.4), -2.6, (72.0, 87.9, 0.55)
SPEAKER = dict(x=-69.9, pitch=3.4, r=0.95, rows=[(31.4, 6, False), (27.7, 6, True), (24.4, 6, True), (20.9, 6, True), (17.4, 6, False)])

# The grips. Their upper plates fall away outwards (plate()); below them the case swells out in front of the lens
# (swell()). The left thumb's crescent: the edge between them round the D-pad; the right one's hollow, below 1 and 2.
CRESCENT = [(-65.3, 73.0), (-64.9, 66.0), (-65.2, 59.0), (-66.6, 53.0), (-69.3, 48.0), (-73.0, 43.4), (-78.0, 39.2), (-83.6, 36.4),
            (-90.0, 34.8)]
HOLLOW = [(59.6, 41.6), (60.2, 37.6), (64.0, 36.0), (70.0, 37.8), (76.4, 41.8), (82.6, 47.4), (88.6, 54.2), (93.6, 61.6),
          (97.6, 69.6), (98.6, 75.4), (95.4, 78.2), (89.4, 77.4), (82.6, 73.0), (74.8, 66.6), (67.0, 58.8), (62.0, 50.0)]

# The top edge: x along it, y back from the lens. The cartridge's bay is open at the top and the back.
POWER = dict(slot=(76.4, 84.8, 14.9, 20.4), knob=(5.0, 4.0, 2.6), off=79.4, travel=2.6)
DC = dict(block=(61.6, 73.3, 14.5, 22.4), jack=(65.2, 19.0, 2.7))
EXT = (-60.0, -43.4, 9.6, 15.0)
PHONE = (-74.2, 23.0, 2.9, 1.6)                # x, y, its ring's radius, its hole's
VOLUME = (-94.4, -83.0, 19.7, 24.0)
BRIGHT = (94.2, 103.8, 8.0, 11.6)              # the BRIGHT wheel's slot in the right end: z, z, y, y
LATCHES = (27.2, 34.3, 15.9, 19.4)             # the two square holes beside the bay, either side
SLOTS = (52.8, 68.4, 11.4, 19.2)               # the bottom edge's two, either side, each with a rib down its middle
BAY = dict(half=34.7, foot=78.6, r=5.0, floor=20.4, mouth=91.0, deep=44.0, screw=101.0)

# The back.
DOOR = dict(x=(52.0, 99.4), z=(13.4, 69.0), tab=(69.6, 86.4), foot=6.4)
VALLEY = [(45.0, -5.0), (45.0, 53.0), (46.5, 65.0), (50.0, 77.0), (55.5, 89.0), (62.0, 100.0)]   # the flat middle's edge, x at z
STANDS = dict(bar=(35.6, 44.6, 63.6, 68.0), stem=(38.4, 41.8, 52.6))
SCREWS = [(95.4, 78.2), (42.2, 8.6)]           # either side
NUT = (0.0, 18.6)
LABEL, SERIAL = (-30.0, 30.0, 28.3, 48.0), (-15.0, 15.0, 53.0, 62.6)

# The cartridge, its foot's middle (and its body's middle, through its thickness) at its origin, its label side +y:
# the body THICK deep, the grip's U standing RIB proud of the label side round the top of the label, rolled over the top.
CART = dict(width=67.0, height=66.0, thick=7.5, rib=2.8, over=0.9, seat=(0.0, 25.2, 46.0),
            label=(-27.7, 27.7, 15.6, 54.4), label_r=(6.0, 2.0), leg=5.2, legs_to=40.5, sega=(0.0, 8.1, 26.5, 7.0))

ATLAS = 1024
REGIONS = dict(face=(0, 0, 680, 364), cart=(684, 0, 340, 330), back=(0, 370, 560, 300), dpad=(566, 370, 220, 220),
               button=(792, 370, 110, 110), top=(0, 676, 560, 84), label=(566, 596, 454, 150), serial=(566, 752, 240, 77),
               ext=(812, 752, 166, 54))
TOP_FROM = 6.0                 # the top region's front edge: y, back from the lens
SWATCHES = {name: (924 + 32 * (k % 3), 386 + 32 * (k // 3)) for k, name in
            enumerate(("shell", "gloss", "black", "blue", "red", "dark", "cart", "wheel", "gold", "metal", "legend", "side"))}

# shell, gloss and black are the plastics at their brightest, where they catch the light (game_gear_shape.studio()).
COLOURS = dict(shell="#5C5E65", gloss="#9C9EA6", black="#6A6C74", blue="#2F5CDF", red="#E8402A", dark="#050506", side="#232428", cart="#1C1C1F",
               wheel="#2A2B2E", gold="#B89A52", metal="#A9A79E", legend="#E4E4DA", grey="#77797E", teal="#2FC4A0",
               frame="#74767B", lcd_off="#3E4140")

MADE_UP = ("Crimson Kunai (Europe)", "megadrive")  # tools/made-up-games's ninja game: its label, its title, its play

# The focused clip's timing, in frames at FPS, which the video (game_gear_video.py) follows frame for frame.
FPS = 30
LENGTH = 285                  # 9.5 s
CART_IN = (6, 15, 34, 46)     # the cartridge grows in over the notch, turns round, drops in and is seated
ON, OFF = 58, 246             # the POWER switch slides on, and off (4 frames each)
LIT = ON + 4                  # the light comes on, the backlight warms up
SPLASH = (76, 112)            # the made-up publisher's splash
TITLE = (112, 156)            # the title, PRESS START BUTTON blinking
START_PRESS = 144             # START goes down
PLAY = (164, 247)             # the game, faded in from black
RUN = 170                     # the D-pad goes right: the ninja runs
JUMPS = (192, 232)            # 1: the ninja leaps
THROWS = (182, 222, 240)      # 2: a knife
DARK = OFF + 3                # the light goes out, the picture fades and the backlight goes off
CART_OUT = (258, 272, 280)    # the cartridge rises out of the notch, and goes

LETTERING = os.path.join(os.path.dirname(os.path.abspath(__file__)), "game_gear_lettering.svg")
LETTERING_TOP = 99.0          # the height its y = 0 stands for


def mirrored(half):
    """A right half's points, from the bottom's middle up to the top's, and their mirror: the whole, anticlockwise."""
    return half + [(-x, z) for x, z in half[::-1] if x > 0]


def outline(per=4):
    return smooth_loop(mirrored(HALF), per)


def lens(per=2):
    return smooth_loop(mirrored(LENS_HALF), per)


def frame(inset=0.0, n=8, arc=4):
    """The window's outer edge, moved in by inset: its top and bottom bowed, its corners rounded."""
    half, r = FRAME["half"] - inset, max(0.05, FRAME["r"] - inset)
    (low, high), (foot, head) = FRAME["corner"], FRAME["middle"]

    def bow(x, corner, middle, side):
        return middle + (corner - middle) * (x / FRAME["half"]) ** 2 + side * inset

    points = [(x, bow(x, low, foot, 1)) for x in ((half - r) * (2 * k / n - 1) for k in range(n + 1))]
    z0, z1 = points[-1][1] + r, bow(half - r, high, head, -1) - r
    points += [(half - r + r * math.sin(a), z0 - r * math.cos(a)) for a in (math.pi / 2 * k / arc for k in range(1, arc + 1))]
    points += [(half - r + r * math.cos(a), z1 + r * math.sin(a)) for a in (math.pi / 2 * k / arc for k in range(arc + 1))]
    top = [(x, bow(x, high, head, -1)) for x in ((half - r) * (1 - 2 * k / n) for k in range(1, n + 1))]
    left = [(-x, z) for x, z in points[n + 1:]][::-1]
    return points + top + left[1:]


def lettering(name):
    """One of the lettering's shapes: its loops, each a list of (x, z) in millimetres (a letter's holes included)."""
    with open(LETTERING, encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), LETTERING_TOP - float(y)) for x, y in (p.split(",") for p in loop.split())]
            for loop in path.replace("M", "").split("z") if loop.strip()]
