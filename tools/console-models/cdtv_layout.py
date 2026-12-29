"""The Commodore CDTV's measurements, shared by cdtv_print.py (which draws its printing) and cdtv.py (which builds it). Plain Python: Blender's
Python imports it too.

The CDTV (1991) and its infrared remote controller. Millimetres: x from its middle (left to right), y back from the front's face, z up from the
table. Solved from owners' and collections' photographs, measured only: ten of them together, their cameras from the front's own openings (medians
0.5 to 5.5 pixels; the worst is a close-up). The scale is a cutting mat's: the front, taken off, lies on its 1 cm lines in one of them, and comes
out 430 mm across, the figure a review of the time gives (430 x 330 x 95 on 15 mm feet).

The front: one flat face over a groove (GROOVE), where the four small keys are, and a lower part (FOOT) whose middle is the memory card's door
(CARD). In the face the caddy's panel (PANEL), its mouth a funnel (MOUTH to SLOT, a finger's notch cut in its lower slope), and the openings: the
power key, the headphones' jack, eject, the display's window, and the keys at its right.

Its lights: a green bar at the panel's left edge while it's on, a yellow one at its right edge while the CD is read, an amber lamp beside CD in the
window, and the display, blue-white: the clock, its colon blinking, over the headphones' volume, a group of dots a step. It shows the clock even
while an audio CD plays.

The remote (REMOTE), in its own frame: x along it, y away from the player, both from its keys' panel's middle, z up from the table; from two
photographs on the mat and two of it lying on a CDTV, which agree when its face is 16 mm up.

One texture (ATLAS square, REGIONS, each a window of the model in VIEWS, and SWATCHES).
"""

import math

HALF, DEEP, TOP, LOW = 215.0, 330.0, 95.0, 15.4             # the case: half its width, its back, its top, its underside
SEAM = 27.0                                                 # where the steel cover begins, behind the plastic front
EDGE = 1.6                                                  # how far the front's top edge is rounded
FACE = 37.0                                                 # the foot of the front's face
GROOVE = dict(z=(32.7, FACE), deep=6.0)
FOOT = dict(y=1.5, z=21.0, back=7.0)                        # the lower part: its face, where that turns under, and where it meets the underside
CARD = (6.5, 95.0)
FEET = dict(x=179.6, y=(41.4, 279.8), r=23.7)

# Openings and what stands in them: x0, x1, z0, z1.
POWER = (-206.3, -181.0, 67.0, 82.4)
JACK = dict(at=(-193.9, 47.0), r=5.0, hole=3.1)
PANEL = (-172.0, -30.4, FACE, 82.4)
MOUTH = (-168.0, -34.5, 43.3, 68.0)                         # the funnel's edge in the face
SLOT = dict(x=(-164.5, -38.5), z=(52.3, 62.0), y=10.0, notch=(-120.0, -83.0, 47.8), flap=12.0, deep=150.0)     # where it ends; the finger's notch: x, foot
EJECT = (-71.0, -44.0, FACE, 43.9)
WINDOW = (-21.3, 119.0, 43.3, 67.5)
CLUSTER = (119.0, 206.3, 43.3, 68.6)                        # the hole the keys at the right stand in
PLAY, STOP, BETWEEN = (120.3, 159.6, 58.9, 67.7), (120.3, 159.6, 43.9, 52.9), (120.3, 160.0, 53.6, 57.9)
POST, VOLUME = (161.3, 164.0, 43.5, 68.3), (165.0, 205.3, 44.0, 67.9)
SPLIT = ((188.5, 67.9), (182.5, 44.0))                      # the line between DOWN and UP
SMALL = dict(rew=(120.0, 138.9), ff=(140.6, 159.4), cd_tv=(168.5, 182.2), reset=(189.0, 203.0))      # in the groove
KEY_OUT = dict(power=3.6, eject=1.4, play=1.4, volume=0.7)

# The lights: x0, x1, z0, z1.
ON_BAR, READ_BAR, LAMP = (-173.2, -171.8, 70.8, 80.6), (-31.2, -29.8, 71.0, 80.8), (103.8, 109.4, 54.9, 56.4)
# The display: its digits' left feet, their foot, their size and lean; the colon's dots; the dots' groups (each five by two) under them.
DIGITS = dict(x=(32.6, 39.0, 49.2, 55.6), foot=52.8, size=(4.0, 6.9), lean=0.13, stroke=0.8)
COLON = ((46.6, 57.6), (46.1, 54.4))
GROUPS = dict(x=(32.4, 38.5, 44.5, 50.5, 56.5), z=(49.9, 50.8), pitch=0.92)

VENTS = dict(columns=23, rows=8, x=(-171.8, 170.7), y=(78.0, 122.5), slot=(9.8, 2.1))
SIDE_VENTS = dict(count=23, y=(77.0, 214.8), z=((65.6, 74.9), (80.6, 90.1)), width=2.0)
SCREWS = ((50.0, 37.0), (278.6, 37.0))                      # the cover's, in each side: y, z

CADDY = dict(size=(125.0, 131.0, 8.0), z=57.2, end=9.0, travel=160.0, tab=(36.0, 1.6))      # its end stays this far inside; how far it comes out; the end's tab

# ---- The remote -------------------------------------------------------------------------------------------------------------------
REMOTE_AT, REMOTE_TURN = (58.0, -92.0), 5.0
REMOTE_TOP, REMOTE_END = 16.0, 17.0                         # the keys' panel's height, and its two ends'


def bend(p, by, q, n=5):
    """A rounded corner from p to q, drawn towards by."""
    return tuple(tuple(round(a * (1 - t) ** 2 + 2 * c * t * (1 - t) + b * t * t, 3) for a, c, b in zip(p, by, q)) for t in (k / n for k in range(n + 1)))


# Its right half's outline, from its back's middle round to its front's.
OUTLINE = ((0.0, 36.3), (60.0, 36.3), *bend((101.6, 36.3), (107.4, 36.3), (107.0, 30.6)), (104.8, 0.0), *bend((103.2, -15.0), (101.8, -30.0), (86.0, -31.2), 7), (74.0, -32.0),
           (62.0, -33.0), (40.0, -34.8), (20.0, -35.8), (0.0, -36.1))
STEP = (61.6, 64.2)                                         # where the panel's step up to an end begins and ends
KEYPAD = (-60.4, 59.6, -28.4, 27.2)                         # the keys' panel's own edge
SENDER = (-20.6, 19.8, 33.4, 37.6)                          # the infrared window in its back edge
COLUMNS, LINES = (-52.3, -38.0, -23.7, -9.6, 4.6, 18.6, 32.7), (7.0, -5.7, -18.3)
KEYS = {**{name: (COLUMNS[c], LINES[r], 8.6) for r, row in enumerate((("1", "2", "3", "ESCAPE", "GENLOCK", "CD/TV", "JOY/MOUSE"), ("4", "5", "6", "0"), ("7", "8", "9", "ENTER")))
           for c, name in enumerate(row)},
        "REW": (4.8, -5.7, 8.6), "PLAY/PAUSE": (20.8, -5.7, 12.6), "FF": (36.8, -5.7, 8.6), "STOP": (20.8, -18.3, 12.6),
        "POWER": (51.4, 7.0, 8.2), "up": (51.0, -5.7, 8.6), "down": (51.0, -18.3, 8.6)}       # x, y, width
KEY = dict(deep=4.9, high=2.2)
PAD = dict(at=(-85.3, -4.2), reach=13.4, width=9.2, tip=2.4, high=3.0)
BUTTONS = dict(a=(73.1, -11.0), b=(92.6, -10.7), r=6.1, ring=7.1, high=3.2)
RIBS = (28.5, 24.7, 21.0, 17.4)

YAW, PITCH = -10.0, 24.0                                    # the card's turn (its right end to the viewer) and tip


def mirrored(half):
    """A closed outline, anticlockwise from above, from its right half."""
    return [*half[::-1], *((-x, y) for x, y in half[1:-1])]


def sheen(y):
    """How much light the cover's top holds from its front to its back: the most just behind the seam."""
    return 0.80 + 0.32 * math.exp(-(((y - 60.0) / 120.0) ** 2))


# ---- The texture ------------------------------------------------------------------------------------------------------------------
COLOURS = dict(front="#444445", cover="#4C4C4E", side="#525254", key="#6E6E6E", dark_key="#4C4C4D", groove="#29292A", gap="#101011", under="#1A1A1B", inside="#0A0A0B", felt="#242426", slope="#4B4B4C", metal="#8E8A83",
               ring="#A5A29C", hole="#060606", caddy="#3A3A3E", back="#37383A", remote="#454546", panel="#3C3C3D", remote_key="#80807C", orange="#EE5A22", button="#303134",
               sender="#141012", white="#DEDEDA", red="#B8463A", yellow="#D8C24A", screw="#1C1C1E")
INKS = dict(white="#E6E7E8", grey="#C4C5C7", faint="#8E8F92", orange="#F0662A", lit="#E2F7FF", glow="#1C7CFF", green="#7CFF6A", read="#FFF07A", lamp="#FFB43C", glass="#0B0B0E")

ATLAS = 2048
MARGIN = 10                                                 # the pixels each region's edges are carried out round it
VIEWS = dict(left=(-HALF, 0.0, LOW, TOP), right=(0.0, HALF, LOW, TOP), remote=(-108.0, 108.0, -38.0, 38.0), caddy=(-62.5, 62.5, 0.0, 131.0), back=(-HALF, HALF, LOW, TOP),
             vents=(-176.0, 176.0, 74.0, 127.0), sides=(72.0, 220.0, 61.0, 94.0), colon=(45.2, 47.6, 53.4, 58.8), louder=(50.0, 55.4, 49.4, 51.4), read=(-31.8, -29.2, 70.2, 81.6))
REGIONS = dict(left=(12, 12, 1410, 522), right=(12, 556, 1410, 522), remote=(12, 1100, 1296, 456), back=(12, 1578, 1470, 272), vents=(12, 1872, 1056, 159), caddy=(1446, 12, 560, 587),
               sides=(1092, 1872, 444, 99), colon=(1446, 640, 48, 108), louder=(1520, 640, 108, 40), read=(1520, 700, 26, 114))
SWATCHES = {name: (1580 + 44 * (k % 5), 1130 + 44 * (k // 5)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
