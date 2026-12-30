"""The Mega Duck card's measurements and timing, shared by megaduck_print.py (its printing), megaduck_video.py (its display) and
megaduck.py (which builds it). Plain Python: Blender's Python imports it too.

Welback's Mega Duck WG-108 (1993), the white one. Evan-Amos's six photographs of it on Wikimedia Commons (public domain) were solved
together: the printing on its face matched between four of them (93 to 138 points each, to a tenth of a millimetre), the back's screws,
doors and dots between the other two, and the case's outline in all six (medians of 0.4 to 1.5 pixels of 1920). The scale is
Wikipedia's 155 x 97 x 32 mm, which the solved shape has within a millimetre with its power knob and its D-pad: 97.0 wide, 150.4 tall
without the knob, 30 deep without the D-pad. The 2.54 mm pins of its cartridge connector, in a photograph of its inside, agree within
1%. The cartridge is Wikipedia's 63 x 54 x 7 mm, its contacts from a 1200 dpi scan of its board.

Millimetres, standing up: x from the middle, left to right; z up from the bottom edge; y back from the face, so what stands out of the
face has a negative y. Seen from the front unless it says otherwise.
"""

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- The case --------------------------------------------------------------------------------------------------------
BAY = dict(half=27.45, floor=20.5, bottom=126.0, lip=28.3)                        # the cartridge's, in the top of the back: its half width, its floor's depth
HALF = [(0.0, 0.0), (8.81, 0.12), (17.47, 0.63), (23.47, 1.11), (27.78, 1.59), (30.85, 2.07), (33.47, 2.67), (35.88, 3.47), (38.04, 4.47),
        (40.05, 5.74), (41.87, 7.31), (43.38, 9.06), (44.59, 10.95), (45.58, 13.06), (46.4, 15.5), (47.06, 18.42), (47.66, 22.91), (47.98, 28.45),
        (48.4, 44.16), (48.5, 63.91), (48.43, 66.57), (48.23, 68.84), (47.03, 75.76), (46.53, 79.75), (46.09, 84.9), (45.88, 89.49), (45.88, 94.02),
        (46.07, 98.68), (46.34, 101.65), (47.26, 109.07), (47.54, 114.3), (47.35, 131.54), (47.18, 134.85), (46.86, 137.75), (46.56, 139.43),
        (46.15, 141.02), (45.69, 142.34), (45.13, 143.55), (44.55, 144.5), (43.78, 145.45), (42.92, 146.26), (41.86, 147.02), (40.71, 147.65),
        (39.36, 148.21), (37.95, 148.64), (36.36, 148.99), (32.93, 149.43), (27.45, 149.71), (13.0, 150.2), (0.0, 150.4)]   # its right half, from the bottom
OUTLINE = HALF + [(-x, z) for x, z in reversed(HALF[1:-1])]                       # anticlockwise
FRONT = dict(r=3.2, draft=0.28)                  # how its edges round over
BACK = dict(r=4.7, draft=0.16)
SEAM = (13.0, 15.0)                              # the groove between its two halves


def depth(z):
    """The back's depth: it leans 0.8 degrees."""
    return 29.86 - 0.014 * (z - 75.0)


def half(z):
    """Half the case's width at a height."""
    side = [(x, h) for x, h in HALF if x > 40.0]
    for (x0, z0), (x1, z1) in zip(side, side[1:]):
        if z <= z1:
            return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
    return side[-1][0]


# ---- The face -------------------------------------------------------------------------------------------------------
LENS_HALF = [(0.0, 74.49), (6.56, 74.62), (12.04, 74.94), (18.7, 75.57), (24.45, 76.36), (26.68, 76.88), (28.39, 77.6), (29.94, 78.55), (31.56, 79.95),
             (32.89, 81.61), (33.91, 83.48), (34.49, 85.19), (35.02, 88.04), (35.84, 94.2), (36.49, 101.02), (36.84, 107.43), (36.93, 114.03), (36.67, 122.6),
             (36.3, 127.74), (36.01, 130.25), (35.57, 131.82), (35.02, 132.86), (34.0, 134.03), (33.04, 134.73), (31.9, 135.24), (31.03, 135.46),
             (26.82, 135.81), (12.49, 136.42), (0.0, 136.57)]
LENS = LENS_HALF + [(-x, z) for x, z in reversed(LENS_HALF[1:-1])]
WINDOW = dict(x=(-24.5, 24.4), z=(82.65, 128.15), down=2.4)
LIGHT = dict(at=(33.4, 105.6), r=1.05)           # BATTERY's: dark in two owners' photographs of a running one, so it stays dark here
DOTS = dict(z=78.95, first=-23.62, step=2.244, count=22, r=0.38)                    # the blue ones under HIGH RESOLUTION
DPAD = dict(at=(-23.15, 50.4), disc=11.2, nub=(4.6, 14.6), r=3.0, up=3.0, gap=0.4)
BUTTONS = dict(b=(11.75, 56.4), a=(31.0, 58.9))
BUTTON = dict(r=6.4, up=2.4, gap=0.3)
PILLS = dict(select=(12.3, 36.6, 3.3), start=(30.7, 38.6, 9.1))                     # each one's middle and slant
PILL = dict(length=16.3, width=2.9, up=0.5)
TROUGH = dict(path=[(5.0, 36.0), (21.4, 37.1), (37.0, 39.7)], r=2.95, down=1.1)
SPEAKER = [(2.6, 19.3, 6.6, 5.0), (9.2, 15.4, 16.4, 4.4), (18.6, 15.8, 17.0, 4.4), (28.1, 16.9, 17.6, 4.4), (35.1, 13.3, 6.6, 5.0)]     # each hollow: its middle, length and width
SPEAKER_SLANT = 60.0
SLITS = [((9.0, 10.9), (13.4, 18.5)), ((14.7, 13.5), (19.1, 21.0)), ((18.4, 11.2), (22.8, 18.9)), ((24.4, 14.6), (28.8, 22.1))]      # the openings along the hollows' sides
RIDGE = dict(x=(-26.4, 25.4), z=142.65, r=1.55)                                     # the long hollow over the lens
MARKS = [((-32.0, 149.0), (-32.0, 143.0)), ((-45.5, 126.0), (-42.6, 126.0)), ((-45.0, 92.0), (-41.9, 92.0)), ((45.5, 126.0), (42.6, 126.0)),
         ((45.0, 92.0), (41.9, 92.0)), ((-9.6, 2.0), (-9.6, 5.4))]                     # the little grooves that point at the switch, the wheels and the sockets
DIMPLE = (31.3, 142.3)

# ---- The sides, the top and the bottom -------------------------------------------------------------------------------
WHEEL = dict(at=(13.9, 92.0), foot=(11.5, 14.6), slot=(6.4, 17.8), rows=((1.0, 0.0), (0.97, 1.0), (0.92, 1.55), (0.83, 2.05), (0.7, 2.6), (0.56, 2.95), (0.45, 2.95)),
             lip=2.5, floor=0.6, gear=dict(r=14.0, thick=(12.6, 15.4), out=2.2))        # rows: how far out from its middle, and out of the case's waist
WAIST = 45.9
PLUG = dict(y=(10.4, 16.8), z=(119.6, 133.3), around=1.7)                           # EXT. CONNECTOR's rubber plug, in the right side
SOCKET = dict(y=(10.9, 15.9), z=(122.3, 130.2), around=(2.3, 1.7))                  # DC 6V, in the left
JACK = dict(at=(-10.1, 10.5), r=2.8)                                                  # PHONES, in the bottom
KNOB = dict(at=(-35.5, 13.0, 149.6), r=3.35, travel=7.0, slot=(-38.4, -24.6, 8.3, 17.9))      # where it is when it's off

# ---- The back, seen from the front (so its left is the back view's right) -----------------------------------------
DOOR = (-29.5, 29.5, 7.6, 66.1)
PANEL = (-23.2, 23.2, 86.4, 103.4)
CATCH = (-9.0, 9.0, 66.1, 78.0)
SCREWS = [(39.7, 138.3), (41.2, 65.0), (37.0, 14.6)]                                   # and the same on the left
BUMPS = [(35.3, 55.8), (35.3, 45.2), (35.3, 34.5), (35.3, 23.9), (41.1, 50.5), (41.1, 39.8), (41.1, 29.2)]

# ---- The cartridge: its label on its back ------------------------------------------------------------------------------
CART = dict(wide=54.0, tall=55.0, thick=7.0, tongue=(48.2, 8.0, 1.6), seat=(24.3, 126.6))   # seat: where its middle comes to (y, z)

# ---- The pose ---------------------------------------------------------------------------------------------------------
YAW, PITCH = -24.0, 8.0

# ---- The textures ---------------------------------------------------------------------------------------------------
COLOURS = dict(shell="#E3E3E3", lens="#3A4048", turquoise="#50B0B6", slate="#4A515C", ring="#4E5A67", letter="#A9AFB6", teal="#57A3A6", dot="#4F72B0",
               dark="#15161A", pit="#2A2A2C", cart="#1E1F22", gold="#B79A4E", lamp="#5A2A33", groove="#C4C4C4")
ATLAS = 2048
VIEWS = dict(face=(-49.0, 49.0, -1.0, 151.5), back=(-49.0, 49.0, -1.0, 151.5), right=(-1.0, 32.0, -1.0, 151.5), left=(-1.0, 32.0, -1.0, 151.5),
             top=(-49.0, 49.0, -1.0, 32.0), bottom=(-49.0, 49.0, -1.0, 32.0), label=(0.0, 54.0, 0.0, 55.0))
REGIONS = dict(face=(8, 8, 980, 1525), back=(1000, 8, 490, 762), right=(1500, 8, 165, 762), left=(1675, 8, 165, 762), top=(1000, 780, 588, 198),
               bottom=(1000, 990, 588, 198), label=(1600, 780, 432, 440))
SWATCHES = {name: (40 + 64 * k, 1990) for k, name in enumerate(COLOURS)}

LCD = (160, 144)
SCALE = 2                                        # the video's pixels to one of the LCD's
VIDEO = (344, 320)                               # the whole window; the LCD in its middle
LCD_AT = (12, 16)
# The LCD's four shades, darkest first: its paper is the photographs' (switched off), its ink the dark blue-green of a running one
# (hackaday.io, project 191431), stronger than there, as that one's contrast is turned down.
SHADES = ("#2E4148", "#4A6156", "#697F62", "#859F70")
LCD_CAST = (0.96, 1.0, 0.885)                    # as gamecom_layout's: takes back the launcher's bluish light
MADE_UP = ("Flipside Pinball (Europe)", "megadrive")


def lettering(name):
    """Words of megaduck_lettering.svg: their outlines, (x, z) where they stand on the face."""
    source = open(os.path.join(HERE, "megaduck_lettering.svg"), encoding="utf-8").read()
    drawn = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', source).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in part.split())] for part in drawn.replace("z", "").split("M")[1:]]


# ---- The focused clip, which the video follows ----------------------------------------------------------------------
FPS, LENGTH = 30, 300                            # 10 s
APPEARS, TURNS, FLIPPED, SEATED = 6, 18, 32, 46
ON, LOGO, TITLE, START, PLAY = 50, 55, 88, 112, 116
OFF, RISES, GONE = 260, 266, 288
SHOTS = dict(b=(124,), a=(198,))                 # B lets the ball go; A is the right flipper
LEFT = 236                                       # and the D-pad's left the left one
