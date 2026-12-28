"""The Commodore 64 card's measurements, shared by commodore_64_print.py (which draws its printing and its screens),
commodore_64_video.py (which draws the card's video) and commodore_64.py (which builds it). Plain Python: Blender's
Python imports it too.

The set: the C64 (1982, the breadbin) in front, a Commodore 1702 colour monitor behind it and a Commodore 1541 disk drive
at the monitor's left. Everything is measured from photographs on Wikimedia Commons whose cameras were solved with the
machines' own points: the C64 from Evan-Amos's four corner views (public domain), scaled to Commodore's 404 mm, its
outline from the Museo della Scienza of Milan's side views, which are square on; the 1541 from Evan-Amos's two and a
third from its front, scaled to its manual's 200 by 374 mm; the 1702 from two, scaled to its manual's 373 mm.

Millimetres. Each machine has its own frame, x to the right, y back, z up from the bottom of its case, and stands in the
set at its AT. The C64: x from its middle, y from its front, its outline `profile()`. Its deck slopes: a place on it is
(x, s, h), s up the slope from y = 0 and h off it (`deck_point`). A Key's top leans its own way in each row (TOPS), as
the real ones' do, and its skirt goes down to FEET. The 1541: x from its left end, z = 0 two millimetres under its case.
The 1702: x from its left, y from its head's front, which hangs over the strip under it, z from the table.

The words and the keys' legends are commodore_64_lettering.svg (`outlines`): the keys', the drive's 1541 and POWER traced
from Evan-Amos's photographs, the badge's from the public domain Commodore 64.svg. Everything printed is one texture
(ATLAS square, REGIONS); `screen` is the glass showing the C64's start-up screen, the video's first frame (SCREEN_PX, the
video's size).

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
import os
import re
from collections import namedtuple

# ---- The C64 ---------------------------------------------------------------------------------------------------------
WIDTH, DEPTH, HEIGHT = 404.0, 216.0, 75.2
SEAM = 28.3                                     # the seam round it, between the base and the top
DECK, SLOPE = 53.0, math.atan(0.141)            # the deck's height at y = 0, and its slope
CREASE = 153.0                                  # where the deck meets the level top (y)

LOWER = [(205.7, 2.0), (210.4, 3.1), (213.5, 5.5), (214.8, 9.6), (216.0, SEAM)]        # up its back, to the seam
BACK = [(209.6, 68.3), (208.2, 72.0), (205.3, 74.4), (201.0, 75.2), (188.0, 75.1),
        (CREASE, DECK + 0.141 * CREASE)]                                                # and on over its top
FRONT = [(16.0, 55.1), (11.8, 53.9), (7.2, 51.2), (3.2, 47.0), (0.9, 42.0), (0.0, 36.5), (0.3, SEAM)]
CHIN = [(0.6, 23.0), (1.7, 15.6), (4.1, 9.8), (8.7, 5.4), (14.9, 2.7), (21.1, 2.0)]


def profile():
    """The side outline, (y, z): up the back, over the top, down the deck and the front's rounding to the base."""
    return LOWER + BACK + FRONT + CHIN


def deck_point(s, h):
    """(y, z) of the point s up the deck and h off it."""
    c, k = math.cos(SLOPE), math.sin(SLOPE)
    return s * c - h * k, DECK + s * k + h * c


# The keyboard: rows from the front (5, the space bar's) to the back (1, the digits'). TOPS: each row's keys' tops, from
# their front edge to their back, (s, h); SKIRTS: the front of their skirts, FEET below the deck.
U = 19.05                                       # a key's pitch
FEET = -5.0
ROW_X = {1: -184.7, 2: -184.7, 3: -189.5, 4: -189.5, 5: -194.6}       # the left of each row's first unit
TOPS = {1: ((113.9, 12.2), (127.0, 11.7)), 2: ((93.6, 10.7), (106.5, 9.0)), 3: ((72.9, 11.2), (85.9, 8.0)),
        4: ((53.9, 11.5), (66.0, 8.4)), 5: ((31.4, 10.0), (41.0, 10.0))}
SKIRTS = {1: 107.6, 2: 88.5, 3: 69.5, 4: 50.4, 5: 27.0}
SKIRT = 18.0                                    # a skirt's depth, and a unit key's width
FKEYS_X, FKEY_W = 142.2, 1.5
PRESS = 3.5                                     # how far a key goes down

Key = namedtuple("Key", "name x row w top foot front")


def _key(name, x, row, w, front):
    return Key(name, x, row, w, TOPS[row], (SKIRTS[row], FEET), front)


def keyboard():
    """Every key: its name, its left edge, its row, its width in units, its top, its skirt's front, and whether its
    front has a legend."""
    rows = {1: [("arrow", 1, False)] + [(f"d{k}", 1, True) for k in "1234567890"]
            + [("plus", 1, True), ("minus", 1, True), ("pound", 1, True), ("home", 1, False), ("del", 1, False)],
            2: [("ctrl", 1.5, False)] + [(k, 1, True) for k in "qwertyuiop"]
            + [("at", 1, True), ("star", 1, True), ("up", 1, True), ("restore", 1.5, False)],
            3: [("stop", 1, False), ("lock", 1, False)] + [(k, 1, True) for k in "asdfghjkl"]
            + [("colon", 1, False), ("semicolon", 1, False), ("equals", 1, False), ("return", 2, False)],
            4: [("cbm", 1, False), ("lshift", 1.5, False)] + [(k, 1, True) for k in "zxcvbnm"]
            + [("comma", 1, False), ("period", 1, False), ("slash", 1, False), ("rshift", 1.5, False),
               ("crsr_v", 1, False), ("crsr_h", 1, False)]}
    keys = []
    for row, names in rows.items():
        x = ROW_X[row]
        for name, w, front in names:
            keys.append(_key(name, x, row, w, front))
            x += w * U
    keys.append(_key("space", -137.0, 5, 9, False))
    return keys + [_key(f"f{2 * k + 1}", FKEYS_X, k + 1, FKEY_W, True) for k in range(4)]


# The wells the keys stand in, (x, s) outlines: the main block's and the function keys'.
WELLS = [[(-137.5, 25.6), (35.1, 25.6), (35.1, 45.6), (116.2, 45.6), (116.2, 86.3), (120.9, 86.3), (120.9, 129.0),
          (-185.5, 129.0), (-185.5, 88.0), (-190.3, 88.0), (-190.3, 45.6), (-137.5, 45.6)],
         [(141.2, 45.6), (171.8, 45.6), (171.8, 129.0), (141.2, 129.0)]]
WELL = 9.0                                      # their depth

PLATE = dict(x=196.0, s=(17.5, 137.6), r=4.0)   # the line round the keyboard: half its width, its front and its back
RIBS = [170.3 + 4.17 * k for k in range(6)]     # the grooves across its top (y)
RIB = 1.7                                       # a groove's width
BADGE = dict(x=(-181.0, -67.6), y=182.4, h=11.4, rainbow=(-118.0, -89.2))
POWER = dict(x=(136.9, 162.8), y=182.0, h=11.2, word=145.1, light=157.6, r=2.5, ring=4.2)
SLITS = [(-24.0, 41.0), (45.0, 111.0)]          # where the middle four grooves are open (x)

# The recess in its right end, (y0, y1, z0, z1), what's in it, and the openings in its back, (x0, x1, z0, z1).
RECESS = dict(y=(92.0, 203.0), z=(6.2, 33.4), depth=4.0, r=4.0, rim=2.6)
PORTS = dict(control1=(99.0, 120.5), control2=(133.8, 154.6), switch=(159.6, 173.2), socket=(177.6, 194.0))
SWITCH = dict(z=(9.6, 22.6), out=1.6, rock=9.0)
BACK_PORTS = [(86.0, 158.0, 6.0, 27.5), (-98.0, -48.0, 7.0, 17.6), (-184.0, -109.0, 7.0, 17.6)]
FOOT = 1.4                                      # its rubber feet: how far they lift it (its case starts at z = 2)

# ---- The 1541 --------------------------------------------------------------------------------------------------------
# Its case's outline at each height, widest at the seam: (z, in from the left and the right, from the front, the back).
DRIVE = dict(width=200.0, height=96.0, depth=374.0, seam=38.0, foot=1.5)
DRIVE_RINGS = [(2.0, 6.5, 9.0, 9.0), (3.2, 4.6, 6.4, 6.4), (6.5, 3.2, 4.2, 4.2), (38.0, 0.0, 1.0, 0.6),
               (78.0, 2.3, 5.4, 4.8), (85.5, 2.8, 7.4, 6.8), (90.3, 3.7, 10.8, 10.0), (93.6, 5.0, 15.4, 14.4),
               (95.4, 7.0, 20.8, 19.6), (96.0, 10.0, 27.0, 25.0)]
BAND = dict(x=(6.8, 194.3), z=(59.7, 77.8), r=2.0, rainbow=(77.8, 123.3), stripes=(61.7, 75.7))
BEZEL = dict(x=(25.1, 175.4), z=(11.6, 54.8), face=-0.3)
SLOT = dict(x=(30.8, 168.0), z=(36.7, 39.3))    # the disk's slot
LEAD_INS = [(28.5, 51.0, 34.0, 41.6), (136.0, 171.4, 33.6, 42.0)]     # the hollows the slot's two ends lie in
POCKET = [(92.0, 136.0, 16.0, 52.4), (51.0, 58.4, 16.0, 52.4), (58.4, 92.0, 16.0, 43.0)]  # fingers', the lamp's, the lever's
LEVER = dict(x=64.9, z=48.2, knob=4.3, out=13.9, handle=(28.0, 4.5, 11.0, -1.9))   # the pivot; the handle's length,
#                                                             thickness, how far it stands out, how far under the pivot
DRIVE_LIGHT = dict(x=54.6, z=17.6, size=(5.4, 1.7))       # the red drive light
GREEN = dict(x=14.1, z=22.4, r=2.7, ring=4.4)              # the green power light
GROOVES = dict(y=(257.0, 347.0), count=22, down=8.0)      # across the back of its top
EMBLEM = dict(at=(100.5, 223.4), size=27.0)               # Commodore's mark, sunk into its top
DISK = dict(size=133.35, thickness=1.8, behind=3.0)         # a 5.25-inch floppy; how far its end goes in past the front

# ---- The 1702 --------------------------------------------------------------------------------------------------------
MONITOR = dict(
    width=373.0, height=353.0, joint=26.4, back=193.0,        # the head's front frame, then the case behind it
    head=65.0, base=11.0,                                     # the undersides of the head and of the case
    frame=dict(x=(8.6, 364.5), z=(71.0, 347.0), recess=1.6),  # the dark frame let into its front
    opening=dict(x=(21.5, 351.5), z=(84.8, 329.6)),           # the frame's opening, its walls sloping back
    ledge=dict(x=(39.4, 333.6), z=(100.7, 313.8), y=21.4),    # to a ledge round the tube
    tube=dict(x=(42.0, 331.0), z=(96.6, 314.6), corner=5.6, r=7.0, y=30.0, bulge=11.0),
    strip=dict(z=(38.5, 65.0), set=12.0),                     # the sloping strip under the head
    badge=dict(x=(128.0, 243.0), z=(45.0, 62.5), y=1.5, rainbow=(193.9, 216.8), window=(219.7, 232.9)),
    plate=dict(x=(278.9, 339.6), z=(46.3, 59.6)),             # VIDEO MONITOR MODEL 1702
    button=dict(x=(345.0, 360.4), z=(47.3, 58.6), y=0.4),
    door=dict(x=(2.0, 309.0), z=(11.0, 37.4)),
    jacks=((322.2, 26.6), (340.2, 26.6)),
    side=dict(ribs=(247.6, 301.4), count=12, hold=(86.8, 167.4, 260.0, 292.5)),
    lid=dict(x=(22.0, 351.0), y=(88.5, 224.0), z=360.0, ribs=17),
    rear=[(192.0, 23.0, 350.0, 13.0, 351.5), (225.0, 23.0, 350.0, 13.0, 351.5), (231.0, 23.0, 350.0, 13.0, 330.0), (297.0, 25.0, 348.0, 24.0, 302.0),
          (311.0, 30.0, 343.0, 85.0, 296.0)],                 # its housing: (y, x0, x1, z0, z1)
    hump=(370.0, 95.0, 278.0, 105.0, 270.0))                  # and the tube's neck's

# ---- The set ---------------------------------------------------------------------------------------------------------
AT = dict(computer=(0.0, 0.0, FOOT), drive=(-373.0, 222.0, 1.5), monitor=(-163.0, 282.0, 0.0))

COLOURS = dict(case="#BBA780", key="#382C1D", fkey="#766C55", badge="#6E6A66", ink="#DDDAD2", dark="#151413",
               drive="#C3BAA0", band="#6A5E56", bezel="#4B3E36", lever="#55463F", monitor="#ADA18E",
               frame="#262322", rear="#3B3A38", disk="#1A1A1C", sleeve="#F2EFE6", port="#25292B", well="#17120E",
               lit="#FF3A2C", unlit="#7A1A16", green="#46F06A", steel="#9A968C")
RAINBOW = ("#D9483E", "#E3922C", "#E8D34B", "#58AE58", "#3F8FD0")

ATLAS = 2048
REGIONS = dict(top=(4, 4, 1454, 778), fronts=(4, 790, 1454, 316), right=(1464, 4, 578, 208), left=(1464, 218, 432, 156),
               drive_top=(1464, 380, 292, 546), monitor_side=(1764, 380, 278, 580), drive_side=(1464, 966, 561, 140),
               drive_front=(4, 1112, 800, 388), floppy=(812, 1112, 392, 392), monitor_top=(1212, 1112, 597, 368),
               monitor_front=(4, 1512, 1194, 211), back=(1206, 1512, 808, 156), drive_back=(4, 1730, 300, 146),
               floppy_under=(312, 1730, 190, 190), monitor_back=(510, 1730, 240, 180), seams=(760, 1730, 48, 200))
FRONT_CELL = (90, 92)                           # a key's front's cell, pixels: a unit's 18 mm by its slope
SWATCHES = {name: (840 + 40 * (k % 12), 1750 + 40 * (k // 12)) for k, name in enumerate(COLOURS)}
FRONT_TALL = 18.4                               # a key's front's cell, millimetres down from its top's front edge


def front_cells():
    """The keys whose fronts have a legend, each with its cell in REGIONS["fronts"], (x, y, w, h) pixels."""
    fx, fy, fw, _ = REGIONS["fronts"]
    cw, ch = FRONT_CELL
    cells, x, y = {}, fx, fy
    for key in keyboard():
        if key.front:
            w = round(cw * key.w)
            if x + w > fx + fw:
                x, y = fx, y + ch
            cells[key.name] = (x, y, w, ch)
            x += w
    return cells


HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A traced word's or legend's loops, [(x, down)], from commodore_64_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "commodore_64_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS.get(name, [])


# ---- The screens -----------------------------------------------------------------------------------------------------
FRAME_PX = (384, 272)          # the C64's picture with its border (PAL), the paper's 320 x 200 in it at PAPER_AT
PAPER_AT = (32, 36)
SCREEN_PX = (800, 600)         # the video's frames and the glass's still: the glass's 4:3, the picture twice its size
RASTER_AT = (16, 28)           # where the doubled picture sits in a frame

MADE_UP = ("Deep Fathom (Europe)", "megadrive", "deep-fathom")   # the made-up game: its release, system and concept

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 300                   # 10 s
DISK_IN = (6, 14, 22, 30, 40)  # appears; shows its label; levels at the slot's mouth; slides in until
LEVER_SHUT = (44, 50)
TYPED = 54                     # LOAD"*",8,1: a key every PER_KEY frames from here
PER_KEY = 4
COMMAND = 'LOAD"*",8,1'
RETURN = 100
SEARCHING = 104                # SEARCHING FOR *
DRIVE_ON = (108, 190)          # the drive's light
LOADING = 124
LOADER = 146                   # the loader clears the screen
PICTURE = (150, 186)           # the loading picture comes in, a character cell at a time
F1 = 206                       # f1 starts the game
GAME = 210
FIRE = (222, 240, 256)         # the space bar fires a torpedo
LEVER_OPEN = (262, 268)
DISK_OUT = (266, 272, 280, 286, 294)  # pops out; drawn out level, clear of the lever; lifted; gone
POWER_OFF = 282                # the switch: off, then on again
POWER_ON = 290
BANNER = 293                   # the start-up screen is back
