"""The Amstrad CPC card's measurements, shared by amstrad_cpc_print.py (its printing), amstrad_cpc_screens.py and
amstrad_cpc_video.py (its screen) and amstrad_cpc.py with amstrad_cpc_computer.py and amstrad_cpc_monitor.py (its model).
Plain Python: Blender's Python imports it too.

**The computer** is a CPC 464, measured from photographs whose cameras were solved together with its case and its keys'
19.05 mm pitch: seven of the Bibliotheque nationale de France's (Wikimedia Commons, public domain: from above, in front, behind,
both ends and two corners), and the Victoria and Albert Museum's of a British one with its monitor (O1172044, only measured),
which gives the English lettering. It comes out 569 mm wide, 168 deep and 66 high without its feet; the Computer History Museum
says 22 3/8 x 6 1/2 x 2 3/4 inches (568 x 165 x 70).

**The monitor** is a CTM644, from the same V&A photograph through the same camera, so its size against the computer is the
photograph's, with a second one of the V&A's and two on Commons ("Amstrad CPC464.jpg", CC BY-SA 2.5, and "Amstrad CPC-6128
(monochrome and colour) - Retrosystems 2010.jpg", CC BY-SA 2.0, only measured). It comes out 358 mm wide and 338 high; the
museum's record says 351 x 342 x 310, and the depth is the record's.

Millimetres. The computer: x from its middle, y back from its front, z up from its underside; on its deck, h is off the slope.
The monitor: x from its middle, y back from its front, z up from the table.
"""

import math
import os
import re
from collections import namedtuple

# ---- The computer's case ---------------------------------------------------------------------------------------------

DECK, FALL = 45.4, 0.13                         # the deck's top: its height at the front (y 0), and its rise for each mm back
SLOPE = math.atan(FALL)
LEVEL = math.cos(SLOPE)                         # the deck's y is flat: along the slope it's y / LEVEL
SEAM = (6.0, 0.125)                             # the joint with the base, sloping too: its height at the front, and its rise
TOP = dict(half=281.6, y=(0.0, 161.6), r=6.0)   # the case at the deck, seen from above, its corners round
SKIRT = dict(half=284.6, y=(0.4, 168.3), r=7.0)                                    # and at the joint
FOOT = dict(front=278.0, back=269.5, y=(9.5, 163.5), r=5.0)                        # the base's underside: its half widths


def deck(y):
    return DECK + FALL * y


def seam(y):
    return SEAM[0] + SEAM[1] * y


def plug(z):
    """Where the back stands at a height, for what plugs into it: y."""
    foot, head = seam(SKIRT["y"][1]), deck(TOP["y"][1])
    return SKIRT["y"][1] + (TOP["y"][1] - SKIRT["y"][1]) * (z - foot) / (head - foot)


# ---- The keys --------------------------------------------------------------------------------------------------------
# A key is `name, x (its left edge, in units of U from MAIN), row, width in units, tone, legend`; row 0 is the digits', row 4 the space
# bar's, and the cursor keys' rows are a little above them.

U = 19.05
MAIN = -249.4
ROW = {row: 97.2 - 18.89 * row for row in range(5)}                                # each row's middle, back from the front
CURSOR = {"up": 140.8, "copy": 121.9, "down": 103.0}
PADS = 64.8                                     # the numeric pad's left edge, and the cursor keys'
FLOOR, SINK, HIGH, PRESS = -6.5, -3.0, 5.6, 3.0  # off the deck: the wells' floors, the keys' feet and their tops; how far one goes down
SIDE = 0.55                                     # the gap at a key's foot, each side
INSET = 3.5                                     # a key's top, in from its place

Key = namedtuple("Key", "name x row w tone legend")


def _row(row, x, entries):
    keys = []
    for name, w, tone, legend in entries:
        keys.append(Key(name, x, row, w, tone, legend))
        x += w
    return keys


def _ones(names, legends):
    return [(name, 1, "dark", legend) for name, legend in zip(names, legends)]


KEYS = (
    _row(0, 0.0, [("esc", 1, "red", "ESC")] + _ones([f"d{k}" for k in "1234567890"] + ["minus", "pound", "clr"],
         ["!\n1", "\"\n2", "#\n3", "$\n4", "%\n5", "&\n6", "'\n7", "(\n8", ")\n9", "_\n0", "=\n-", "£\n↑", "CLR"]) + [("del", 1.5, "green", "DEL")])
    + _row(1, 0.0, [("tab", 1.5, "green", "TAB")] + _ones(list("qwertyuiop") + ["at", "lbracket"], list("QWERTYUIOP") + ["¦\n@", "["]))
    + _row(2, 0.0, [("caps", 1.75, "green", "CAPS\nLOCK")]
           + _ones(list("asdfghjkl") + ["colon", "semicolon", "rbracket"], list("ASDFGHJKL") + ["*\n:", "+\n;", "]"]))
    + _row(3, 0.0, [("lshift", 2.25, "green", "SHIFT")]
           + _ones(list("zxcvbnm") + ["comma", "period", "slash", "backslash"], list("ZXCVBNM") + ["<\n,", ">\n.", "?\n/", "\\"])
           + [("rshift", 2.25, "green", "SHIFT")])
    + _row(4, 3.25, [("space", 9, "dark", ""), ("ctrl", 1, "green", "CTRL")]))
PAD = [Key("pad" + word, column, row, 1, "blue" if word == "ENTER" else "dark", word)
       for row, words in ((1, "789"), (2, "456"), (3, "123"), (4, ("0", ".", "ENTER"))) for column, word in enumerate(words)]
ARROWS = [Key("up", 1, "up", 1, "dark", "up"), Key("left", 0, "copy", 1, "dark", "left"), Key("copy", 1, "copy", 1, "green", "COPY"),
          Key("right", 2, "copy", 1, "dark", "right"), Key("down", 1, "down", 1, "dark", "down")]
ALL_KEYS = [(key, MAIN) for key in KEYS] + [(key, PADS) for key in PAD + ARROWS]


def place(key, left):
    """A key's place on the deck: x0, x1, y0, y1."""
    x, y = left + key.x * U, ROW[key.row] if key.row in ROW else CURSOR[key.row]
    return x, x + key.w * U, y - U * LEVEL / 2, y + U * LEVEL / 2


def key_top(x0, x1, y0, y1):
    """A key's top, from its place."""
    return x0 + INSET, x1 - INSET, y0 + INSET + 0.1, y1 - INSET - 0.1


# ENTER, over two rows: its outline, a step out at its upper left.
_a, _b, _c = (MAIN + u * U for u in (13.5, 13.75, 15.5))
_y0, _y1, _y2 = ROW[2] - U * LEVEL / 2, ROW[2] + U * LEVEL / 2, ROW[1] + U * LEVEL / 2
ENTER_KEY = [(_b, _y0), (_c, _y0), (_c, _y2), (_a, _y2), (_a, _y1), (_b, _y1)]
ENTER_MIDDLE = (28.9, 68.4)                     # its word's

# The wells the keys stand in, as (x, y) outlines.
WELLS = ([(-249.8, 30.8), (-187.8, 30.8), (-187.8, 11.8), (3.6, 11.8), (3.6, 30.8), (46.2, 30.8), (46.2, 107.3), (-249.8, 107.3)],
         [(63.4, 11.4), (122.2, 11.4), (122.2, 88.0), (63.4, 88.0)],
         [(82.6, 93.2), (102.8, 93.2), (102.8, 112.2), (122.2, 112.2), (122.2, 131.8), (102.8, 131.8), (102.8, 150.8), (82.6, 150.8), (82.6, 131.8),
          (63.4, 131.8), (63.4, 112.2), (82.6, 112.2)])

# ---- The datacorder --------------------------------------------------------------------------------------------------

BAY = dict(x=(143.7, 262.9), y=(54.5, 130.2), floor=-17.0)                         # the well under the door
DOOR = dict(x=(144.9, 262.0), y=(55.7, 125.5), t=2.2, top=0.3, hinge=(126.0, -2.4), rails=((146.4, 149.6), (256.6, 259.8)), rail_h=(-15.0, -1.6))
OPEN = 33.0                                     # degrees: how far it lifts, measured from a photograph with it open
WINDOW = dict(clear=(86.0, 124.6), hole=(158.6, 247.2, 87.4, 119.4))               # its clear part, and the opening behind that
SPINDLES = dict(x=(182.0, 224.6), y=93.4, r=2.4, top=-4.5, ring=5.9)
CLIPS = ((197.6, 204.6, -4.4), (171.0, 176.0, -8.4), (229.6, 234.6, -8.4))           # the springs behind the cassette: ends across, top
MIRROR = (186.0, 210.6, 87.0, 99.6)             # the strip that shows how much tape is left
TRAY = dict(x=(143.4, 262.8), y=21.4, h=-4.4)   # the piano keys' tray, open to the front, and the slot in it
SLOT = dict(x=(148.2, 257.2), y=(2.8, 20.6), h=-18.0)
PIANO = ("rec", "play", "rew", "ff", "eject", "pause")
PIANO_KEY = dict(x=158.4, pitch=17.76, foot=(-8.6, 8.6, 3.3, 19.6), top=(-5.6, 6.5, 5.5, 16.7), h=(-13.0, 4.1), press=3.8)         # a key about its x
CASSETTE = dict(size=(100.4, 63.8, 8.7), thick=12.0, edge=(66.0, 58.0, 14.0), hubs=42.6, hub=6.4, bore=3.2, from_top=30.0)
#                                                 a compact cassette; the thicker part along its tape's edge: its width there and behind, and its depth
SEAT = (203.3, 93.4 + 30.0 - 31.9, -9.6)        # its middle in the well, off the deck

# ---- The deck's printing ---------------------------------------------------------------------------------------------

STRIP = (-249.8, 46.2, 115.6, 139.0)
AMSTRAD = (-239.4, -195.2, 119.8, 131.8)
WORDS = dict(computer=(-189.8, -101.2, 119.9, 3.5), colour=(17.2, 33.4, 120.4, 2.6), on=(25.0, 29.4, 131.3, 2.2))        # ends, foot, height
BLOCKS = (-5.0, 15.9, 119.9, 127.1)
LED, LED_R = (32.8, 132.3), 2.2
VENTS = dict(first=-265.2, pitch=5.99, count=89, wide=2.9, y=154.0, down=11.0)     # the slots over the back's top edge
COUNTER, SUNK = (161.2, 187.0, 133.6, 141.8), -1.4                               # and how deep it's let in
RESET_KEY = (180.6, 184.0, 135.4, 140.8)
PANEL = (143.4, 262.2, 24.8, 51.8)

# ---- The monitor -----------------------------------------------------------------------------------------------------

AT = (-10.0, 232.0)                             # its front's middle, in the computer's (x, y)
MONITOR = dict(
    half=172.0, z=(21.0, 328.0),                # its frame's front, and behind the bevel round it the joint with the case
    joint=(17.0, 176.4, 12.4, 337.2), case=((17.0, 176.4, 337.2), (18.4, 178.0, 338.4), (160.0, 180.0, 332.4), (166.0, 176.0, 328.0)),   # (y, half width, top)
    hump=((164.0, 172.0, 40.0, 302.0), (293.0, 162.5, 44.0, 268.0), (300.0, 157.0, 49.0, 262.0)),            # (y, half width, foot, top)
    opening=dict(half=162.2, z=(58.7, 317.8), r=3.0),
    ledge=dict(size=(297.0, 226.0), z=185.0, r=7.0, swell=5.0, y=21.0),            # where its walls meet the tube's surround
    tube=dict(size=(276.0, 211.0), z=181.0, r=10.0, swell=5.5, y=34.0),
    glass=dict(size=(302.0, 230.0), z=181.0, bulge=11.0),
    lines=(52.0, 44.0), badge=(-152.4, -108.4, 25.2, 37.6), name=(-77.0, -50.0, 31.0), jack=(-33.9, 33.4), power=(161.0, 27.6),
    foot=dict(half=158.0, y=(6.0, 285.0), z=(12.0, 24.0)), feet=((-137.0, 26.0), (137.0, 26.0), (-125.0, 260.0), (125.0, 260.0)),
    groove=(17.6, 19.8), handle=dict(slots=((-81.6, -78.4), (78.4, 81.6)), y=(92.0, 166.0), line=131.0, inner=67.0))
SOCKETS = dict(floppy=(-137.6, -41.0, 24.0, 33.6), printer=(-271.0, -192.0, 24.0, 33.8), monitor=(-163.9, 38.0), power=(-182.7, 33.4))      # in the back
LEADS = (dict(start=(-62.0, 8.0, 20.0), end="monitor", r=2.6, plug=6.4), dict(start=(-38.0, 8.0, 20.0), end="power", r=1.8, plug=4.4))

# ---- The printing ----------------------------------------------------------------------------------------------------

# `front` and `frame` lean to green: the launcher's light on faces towards the viewer is pink, and the photographs' grey is neutral.
COLOURS = dict(case="#4D4E4F", front="#4A504D", base="#434445", dark="#424346", dark_side="#28292C", green="#6EAE67", green_side="#589552", blue="#566EAC", blue_side="#465C96",
               red="#CC4836", red_side="#AE3829", piano="#2F3033", piano_side="#1E1F21", well="#161719", bay="#55575A", white="#E8E8E4", smoke="#5A5C5F",
               lit_red="#FF3426", bar_red="#B23F35", bar_green="#4F8846", mirror="#B4B6B8", frame="#434946", ledge="#3A3B3C", surround="#343536",
               monitor="#4B4C4D", tube="#0E0F10", lead="#2C2D30", shell="#232428", metal="#8E9290", hub="#ECEAE2")
ATLAS = 2048
REGIONS = dict(left=(4, 4, 1994, 968), right=(4, 980, 1357, 968), chin=(4, 1956, 860, 88), cassette=(1371, 980, 660, 419), end_right=(1371, 1409, 420, 168),
               end_left=(1801, 1409, 230, 92), back=(1371, 1587, 672, 80), lid=(1371, 1677, 330, 138), hub=(1711, 1923, 116, 116))
WINDOWS = dict(left=(-284.0, 54.0, 0.0, 164.0), right=(54.0, 284.0, 0.0, 164.0), chin=(-172.0, 172.0, 21.0, 56.2), end_right=(0.0, 170.0, 0.0, 68.0),
               end_left=(-170.0, 0.0, 0.0, 68.0), back=(-285.6, 285.6, 0.0, 68.0), lid=(-180.0, 180.0, 16.0, 166.5),
               cassette=(-50.2, 50.2, -31.9, 31.9), hub=(-6.4, 6.4, -6.4, 6.4))
#                                                 what each region shows, in mm: across from its left to its right, up from its foot to its top;
#                                                 the back's and the left end's are seen from their own side, so their x or y is turned over
SWATCHES = {name: (1391 + 40 * (k % 8), 1845 + 40 * (k // 8)) for k, name in enumerate(COLOURS)}

HERE = os.path.dirname(os.path.abspath(__file__))


def outlines(name):
    """A word's outlines from the GX4000's lettering, whose badge is the same: closed lines of (x, y down) points."""
    with open(os.path.join(HERE, "gx4000_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [loop for loop in loops if len(loop) > 2]


# ---- The screen ------------------------------------------------------------------------------------------------------

SCREEN_PX = (1024, 780)               # the glass's still (the boot screen), the video material's texture
VIDEO_PX = (640, 488)                 # the video's frames: the glass's proportions, even sides for H.264's 4:2:0
GLASS = (294.0, 224.0)                # the glass as the screens are drawn, in millimetres,
RASTER = (286.0, 216.0)               # the lit raster on it: the glass but its hidden edge,
PAPER = (0.80, 0.74)                  # and the CPC's paper (40 x 25 characters) inside its border, as fractions of the raster

# ---- The focused clip, in frames at FPS ------------------------------------------------------------------------------
# The video (amstrad_cpc_video.py) follows it frame for frame: it's as long as the clip, and the launcher restarts it when the clip loops.

FPS = 30
LENGTH = 270
EJECT = (12, 200)      # STOP/EJECT pressed: the door pops open to load, then to take the tape out
TAPE_IN = (24, 34, 42, 54, 62)        # the cassette appears; hangs there, its label to the viewer; turns level; slides in
DOOR_SHUT = 80         # the door has shut on the cassette
RUN = dict(r=84, u=87, n=90, d2=93, enter=97)     # RUN" typed (its quote is SHIFT and 2), and its own ENTER
PLAY = 104             # PLAY goes down (and stays down until the second eject)
ENTER = 112            # ENTER: "any key"
TAPE_OUT = (218, 232, 240, 248)       # it slides out; turns its label up; is gone
DOOR_AGAIN = (246, 258)
RESET = 250            # the cassette is out: the computer resets to its boot screen
