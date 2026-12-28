"""The Amiga card's measurements, shared by amiga_print.py (which draws its printing, the glass's still and the screens of
its video), amiga_video.py (which draws the video), and amiga_computer.py and amiga_monitor.py (which build the machines
for amiga.py). Plain Python: Blender's Python imports it too.

The set: an Amiga 500 (the first version, with the square Commodore badge, its keys the UK layout) in front of a
Commodore 1084S monitor, the one with the door under its bezel. Everything is measured from photographs whose cameras
were solved with the machines' own points:

- The Amiga 500: Bill Bertram's of it with its monitor (Wikimedia Commons, CC BY-SA 2.5) and three of the Big Book of
  Amiga Hardware's (from above, and square to each end), solved together, scaled by its keys' 19.05 mm pitch, which makes
  it 470 mm wide, 320 deep and 61 high. Its back is from AMIGA500-3.jpg (Commons, public domain).
- The 1084S: three of the 1084 and the 1084S-P, which share their mouldings (Commons, CC BY-SA 4.0, and the CRT Database),
  solved together, scaled to its 350 mm. A museum's photograph of the two together (Commons, CC BY 3.0) has it at the
  same size beside the computer, within 1%. Its tube stands 20 mm in, 7 less than the real one's, and the picture low in
  it, so that the wall above doesn't hide the picture's top from where the launcher looks.

Millimetres. The computer: x from its middle (left to right), y back from its front edge, z up from the table. Its deck is
a plane at SLOPE: a place on it is (x, s, h), s up the slope from y = 0 and h off it (deck_point). A Key's top leans its
own way in each row (TOPS). The monitor: x from its middle, y back from its chin's front, z from the table; its front above
the chin leans back by LEAN, and a place on it is (x, v), v up it from its foot, FRONT. It stands at AT.

The words are amiga_lettering.svg (`outlines`). Everything printed is one texture (ATLAS square, REGIONS, SWATCHES). The
other is the glass's own, amiga_screen.png (VIDEO_PX): Kickstart 1.3's hand holding a disk, the still of the model's `video`
material, and the first and last frame of the card's video (amiga_video.py), which the launcher plays on the glass while
the card is focused. Each of the video's frames is the glass's whole width and height, the Amiga's 320 x 256 picture in its
middle (RASTER, 4:3).

The `focused` clip's timing, in frames at FPS, is here so that the video follows the clip (amiga.py) frame for frame:
the launcher starts the video with the clip, and again each time the clip loops.
"""

import math
import os
import re
from collections import namedtuple

# ---- The computer ----------------------------------------------------------------------------------------------------

WIDTH, DEPTH, HEIGHT = 470.0, 320.5, 60.6
DECK, SLOPE = 12.9, math.atan(0.2809)           # the deck's height at y = 0, and its slope
CREASE = (142.1, 52.8)                          # where the deck turns steeper, (y, z)
CREST = (168.3, 60.6)                           # and the top of that, before the raised back
SEAM = [(0.0, 8.8), (141.2, 41.5), (149.6, 26.4), (DEPTH, 27.0)]       # the line round it, (y, z)

# Its full width's side outline: up its back, over the ledge, the wall up to the crest, down the deck, the round nose, and
# back along its underside.
SHELL = [(319.6, 16.6), (DEPTH, 27.0), (319.6, 38.0), (181.0, 37.3), (169.8, 60.4), CREST, CREASE, (9.0, 15.4),
         (4.0, 13.8), (1.2, 11.6), (0.0, 8.8), (0.6, 6.9), (2.4, 5.0), (5.8, 3.4), (10.3, 3.5), (142.5, 31.4), (151.7, 15.6)]
# The raised back, its sides a little in from the shell's; the comb behind it; the base under the shell.
BACK = dict(half=231.0, profile=[(160.0, 40.0), (294.0, 36.0), (293.0, 38.5), (286.0, 56.8), (284.4, 58.1), (192.0, 58.4),
                                 (169.0, 60.45), (160.0, 57.0)])
FINS = dict(half=226.8, profile=[(280.0, 36.0), (317.8, 36.0), (317.6, 38.0), (312.8, 53.6), (311.0, 54.9), (280.0, 54.9)],
            count=75, pitch=6.0, gap=3.0, start=287.5)
BASE = [(0.0, 220.0, 10.0, 310.3), (15.5, 229.5, 50.0, 316.6), (31.0, 230.0, 100.0, 146.0)]   # (z, half its width, y0, y1)

GROOVES = dict(y=[221.4 + 6.16 * k for k in range(9)], width=2.9, end=218.9,   # the vents: open at the left end
               slits=[(-229.0, -200.5), (-197.5, -169.5), (-165.8, -135.5), (-132.0, -102.0), (-98.8, -68.0), (-65.2, -35.0),
                      (-32.0, -2.4), (0.7, 30.2), (34.0, 63.2)])   # where all but the last are cut through
LETTERS = dict(x=112.3, y=203.6)                # AMIGA's top left corner, in relief on the raised back
BADGE = dict(x=(201.7, 215.9), y=(149.1, 162.9))
LIGHTS = dict(x=(200.8, 216.6), power=136.1, drive=128.4, tall=1.8, words=199.0)

# Its right end: the drive's slot in the raised back's wall, the hollow above it for the fingers, the scoop in the ledge
# under it, and the eject button in its gap; each (y0, y1, z0, z1).
SLOT = (182.5, 278.6, 36.6, 42.8)
FINGERS = dict(y=(213.4, 247.3), deep=4.0)
SCOOP = dict(y=(218.0, 246.0), z=(29.2, 40.0), lip=33.4, deep=5.5)
EJECT_BUTTON = (262.2, 278.4, 24.8, 30.2, 1.3)         # and how far it stands out
PORT = (79.5, 217.5, 0.0, 12.8)                 # the expansion port's opening, in its left end
# The back's openings, each (from its left end seen from behind, z, kind, its word)
BACK_PORTS = [(104.0, 16.5, "d9", "1 JOYSTICK"), (140.7, 16.5, "d9", "2 JOYSTICK"), (169.7, 17.5, "red", "R AUDIO"),
              (185.6, 17.5, "red", "L AUDIO"), (225.0, 16.5, "d23", "DISK DRIVE"), (283.6, 16.5, "d25", "SERIAL PORT"),
              (344.4, 16.5, "d25", "PARALLEL PORT"), (370.0, 19.5, "power", "POWER"), (413.5, 16.5, "d23", "RGB VIDEO"),
              (441.8, 17.5, "red", "MONO")]


def deck_point(s, h):
    """(y, z) of the point s up the deck and h off it."""
    c, k = math.cos(SLOPE), math.sin(SLOPE)
    return s * c - h * k, DECK + s * k + h * c


# The keyboard: rows from the front (5, the space bar's) to the back (1, the digits'), and the function keys' (0). FEET: the
# front of each row's keys, up the slope; TOPS: their tops, from their front edge to their back, (s from the foot, h).
U = 19.05                                       # a key's pitch
FEET = {5: 23.8, 4: 42.8, 3: 61.9, 2: 80.9, 1: 100.0, 0: 127.6}
TOPS = {5: ((4.4, 8.3), (15.6, 5.8)), 4: ((3.6, 8.1), (16.0, 6.0)), 3: ((3.4, 7.6), (16.2, 5.8)),
        2: ((3.4, 7.5), (16.4, 6.3)), 1: ((3.4, 8.4), (16.8, 7.8)), 0: ((4.0, 7.9), (16.6, 7.2))}
WELL, SKIRT = 8.4, 4.8                          # the wells' depth, and how far into them the keys' skirts go
PRESS = 3.0                                     # how far a key goes down
MAIN, F_LEFT, F_RIGHT, EDIT, PAD = -224.1, -196.3, -67.7, 81.7, 148.4      # each block's left edge

Key = namedtuple("Key", "name x row w dark top front rows", defaults=(1,))


def _line(row, x, entries):
    """A row's keys from x: each (name, its width in units, whether it's dark, its top's legend, its front's)."""
    keys = []
    for name, w, dark, top, *front in entries:
        keys.append(Key(name, x, row, w, dark, top, front[0] if front else ""))
        x += w * U
    return keys


def _light(names, legends):
    return [(name, 1, False, legend) for name, legend in zip(names, legends)]


def keyboard():
    """Every key. A legend's line break splits its upper and lower characters."""
    digits = ["!\n1", '"\n2', "£\n3", "$\n4", "%\n5", "^\n6", "&\n7", "*\n8", "(\n9", ")\n0", "_\n-", "+\n=", "¦\n\\"]
    keys = _line(0, MAIN, [("esc", 1, True, "Esc")])
    keys += _line(0, F_LEFT, [(f"f{k}", 1.25, True, f"F{k}") for k in range(1, 6)])
    keys += _line(0, F_RIGHT, [(f"f{k}", 1.25, True, f"F{k}") for k in range(6, 11)])
    names = [f"d{k}" for k in "1234567890"] + ["minus", "equals", "backslash"]
    keys += _line(1, MAIN, [("grave", 1.5, True, "~\n`")] + _light(names, digits) + [("backspace", 1, True, "left")])
    keys += _line(2, MAIN, [("tab", 2, True, "tab")] + _light("qwertyuiop", "QWERTYUIOP") + _light(["lbracket", "rbracket"],
                                                                                              ["{\n[", "}\n]"]))
    keys += _line(3, MAIN, [("ctrl", 1.25, True, "Ctrl"), ("caps", 1, True, "caps")] + _light("asdfghjkl", "ASDFGHJKL")
                  + _light(["semicolon", "hash"], [":\n;", "@\n#"]))
    keys += _line(4, MAIN, [("lshift", 2.75, True, "shift")] + _light("zxcvbnm", "ZXCVBNM")
                  + _light(["comma", "period", "slash"], ["<\n,", ">\n.", "?\n/"]) + [("rshift", 2.75, True, "shift")])
    keys += _line(5, MAIN + 0.75 * U, [("lalt", 1.25, True, "Alt"), ("lamiga", 1.25, True, "amiga"), ("space", 9, False, ""),
                                       ("ramiga", 1.25, True, "amiga_line"), ("ralt", 1.25, True, "Alt")])
    keys += _line(1, EDIT, [("del", 1.5, True, "Del"), ("help", 1.5, True, "Help")])
    keys += _line(3, EDIT + U, [("up", 1, False, "up")])
    keys += _line(4, EDIT, _light(["left", "down", "right"], ["left", "down", "right"]))
    keys += _line(1, PAD, [("np_lpar", 1, True, "(", "Num L"), ("np_rpar", 1, True, ")", "Scr L"), ("np_slash", 1, True, "/"),
                           ("np_star", 1, True, "*", "Prt Sc")])
    keys += _line(2, PAD, [("np7", 1, False, "7", "Home"), ("np8", 1, False, "8", "up"), ("np9", 1, False, "9", "Pg Up"),
                           ("np_minus", 1, True, "-")])
    keys += _line(3, PAD, [("np4", 1, False, "4", "left"), ("np5", 1, False, "5"), ("np6", 1, False, "6", "right"),
                           ("np_plus", 1, True, "+")])
    keys += _line(4, PAD, [("np1", 1, False, "1", "End"), ("np2", 1, False, "2", "down"), ("np3", 1, False, "3", "Pg Dn")])
    keys += _line(5, PAD, [("np0", 2, False, "0", "Ins"), ("np_dot", 1, False, ".", "Del")])
    return keys + [Key("np_enter", PAD + 3 * U, 5, 1, True, "enter", "", 2)]


# Return's L, over two rows: where its foot, its upper part and its right side are, in units from MAIN.
RETURN = (13.25, 14.0, 15.5)


def wells():
    """The wells the keys stand in, each an (x, s) outline."""
    m, end = 1.3, U + 1.0

    def block(x0, x1, front, back):
        a, b = FEET[front] - m, FEET[back] + end
        return [(x0 - m, a), (x1 + m, a), (x1 + m, b), (x0 - m, b)]
    x = lambda u: MAIN + u * U  # noqa: E731
    s5, s4, back = FEET[5] - m, FEET[4] - m, FEET[1] + end
    up = FEET[3] - m
    return [[(x(0.75) - m, s5), (x(14.75) + m, s5), (x(14.75) + m, s4), (x(15.5) + m, s4), (x(15.5) + m, back), (x(0) - m, back),
             (x(0) - m, s4), (x(0.75) - m, s4)],
            block(MAIN, MAIN + U, 0, 0), block(F_LEFT, F_LEFT + 6.25 * U, 0, 0), block(F_RIGHT, F_RIGHT + 6.25 * U, 0, 0),
            block(EDIT, EDIT + 3 * U, 1, 1), block(PAD, PAD + 4 * U, 5, 1),
            [(EDIT - m, s4), (EDIT + 3 * U + m, s4), (EDIT + 3 * U + m, up), (EDIT + 2 * U + m, up),
             (EDIT + 2 * U + m, FEET[3] + end), (EDIT + U - m, FEET[3] + end), (EDIT + U - m, up), (EDIT - m, up)]]


# ---- The monitor -----------------------------------------------------------------------------------------------------

LEAN = math.radians(4.74)                       # its front leans back
FRONT = (3.7, 53.0)                             # the foot of that, behind the chin, (y, z)
MONITOR = dict(
    half=175.0, chin=(25.5, 51.2),              # half its width; its chin's heights
    # The seam behind its front, the front's top edge, then its case's sections back: (y, half its width at its foot and at
    # its top, its foot's and its top's heights).
    joint=74.4, top=(25.9, 321.2),
    case=[(74.0, 174.9, 174.9, 11.8, 322.7), (179.8, 174.4, 157.5, 19.5, 311.4), (185.2, 174.4, 157.0, 20.0, 296.3),
          (328.7, 173.0, 173.0, 37.2, 238.4), (334.0, 173.0, 173.0, 42.0, 235.7)],
    hump=[(325.0, 104.0, 57.0, 206.0), (350.0, 100.0, 58.0, 204.0), (386.0, 87.0, 62.0, 189.0)],   # (y, half, z0, z1)
    foot=(45.0, 291.0, 150.0),                  # what it stands on: y0, y1, half its width
    bezel=dict(half=167.8, v=(-0.4, 256.0), gap=2.4, deep=6.0, face=0.05),   # the bezel's place in the front; the gap round it
    opening=dict(half=146.0, v=(16.8, 236.8), r=4.0),                      # the opening, sloping in to the tube's
    tube=dict(size=(275.0, 201.8), v=127.2, r=7.0, swell=6.0, deep=20.0),
    glass=dict(size=(305.6, 212.3), v=118.2, bulge=9.0),                   # the picture low in the tube, clear of the wall above
    door=(-56.2, 118.0), button=(118.0, 143.4),                            # the controls' door and the power button, in the chin
    plate=(-166.9, -124.4, 29.8, 40.4),                                    # 1084S
    logo=(-29.0, 28.6, 35.6), light=(125.0, 131.2, 44.6, 47.4),            # Commodore; the power light, (x0, x1, z0, z1)
    grille=dict(y=(222.0, 331.0), z=[96.6 + 4.7 * k for k in range(16)]))  # the slots in its sides


# ---- The floppy and the set ------------------------------------------------------------------------------------------

DISK = dict(length=94.0, width=90.0, thickness=3.3)   # its shutter's edge first: length along x, width along y
SEAT = (WIDTH / 2 - DISK["length"] / 2 - 12.0, (SLOT[0] + SLOT[1]) / 2, (SLOT[2] + SLOT[3]) / 2)   # its middle, in the drive
AT = (0.0, 346.0)                               # the monitor's chin's front's middle, in the computer's (x, y)

# ---- The printing ----------------------------------------------------------------------------------------------------

COLOURS = dict(case="#C5BE9D", light="#CCC7AE", dark="#9A9271", light_side="#BDB79D", dark_side="#8A8264", well="#8A806A",
               ink="#24221F", monitor="#CAC3A8", bezel="#A09B7B", gap="#3A362D", black="#141312", badge="#8D8784",
               mark="#E4E3DE", red="#FF3B45", unlit="#4A423F", green="#4CF26A", steel="#A9A7A2",
               gold="#C9B878", blue="#23366B", disk="#24439C")
ATLAS = 2048
REGIONS = dict(top=(4, 4, 2000, 1364), chin=(4, 1380, 1120, 176), right=(4, 1564, 1120, 212), back=(4, 1784, 1120, 146),
               left=(4, 1938, 560, 106), fronts=(572, 1938, 544, 80), rear=(1132, 1380, 330, 306), side=(1470, 1380, 330, 306),
               disk_top=(1132, 1694, 330, 316), disk_bottom=(1470, 1694, 220, 210),
               bezel=(1704, 1700, 336, 258))
FRONT_CELL = (68, 40)                           # a key's front's cell, pixels, a unit's width by FRONT_TALL
FRONT_TALL = 11.0                               # millimetres down from its top's front edge
SWATCHES = {name: (1822 + 40 * (k % 5), 1396 + 40 * (k // 5)) for k, name in enumerate(COLOURS)}


def front_cells():
    """The keys whose fronts have a legend, each with its cell in REGIONS["fronts"], (x, y, w, h) pixels."""
    fx, fy, fw, _ = REGIONS["fronts"]
    w, h = FRONT_CELL
    names = [key.name for key in keyboard() if key.front]
    across = fw // w
    return {name: (fx + w * (k % across), fy + h * (k // across), w, h) for k, name in enumerate(names)}


HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A word's or sign's loops, [(x, down)], from amiga_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "amiga_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS[name]


# The video's frames and the glass's still: the glass's proportions, even sides for H.264, about a video pixel to each
# of the Amiga's (more than the details screen shows of the glass at 1080p, and minified little in the grid, where the
# launcher draws a card's video without mipmaps); the lit picture in its middle, 4:3.
VIDEO_PX = (380, 272)
RASTER = (342, 256)

# -- The focused clip, in frames at FPS ------------------------------------------------------------------------------

FPS = 30
LENGTH = 360                 # 12 s
DISK_IN = (10, 18, 26, 34, 44)   # the floppy appears beside the drive; shows its label; levels at the slot; slides in
READ = (48, 118)             # the drive light, while the disk is read
BOOT = 48                    # the hand goes: the screen's black while the boot block loads
DECRUNCH = (62, 96)          # the loader decrunching the game: the background's colour flickering in stripes
TITLE_IN = (96, 110)         # the title screen fades in (a palette fade, in the Amiga's 16 steps)
START = 164                  # SPACE starts the game: the title fades out, and the game fades in (GAME_IN)
TITLE_OUT = (166, 176)
GAME_IN = (178, 186)
UP = ((196, 206), (240, 250))    # the cursor keys held: the ship climbs and dives
DOWN = ((214, 228), (262, 276))
FIRE = (202, 222, 236, 256, 282)  # SPACE: a laser each, each meeting an enemy
EJECT = 292                  # the eject button: the floppy pops out (DISK_OUT), the game playing on from memory
DISK_OUT = (294, 300, 307, 313, 320)  # pops out; drawn out level, clear of the drive; lifted; gone
RESET = (318, 334)           # Ctrl, then each Amiga key, goes down three frames apart; all three let go together
BLACK = 326                  # the reset, all three down: the screen black
HAND = 338                   # Kickstart's hand again, the first frame


def held(f, spans):
    """Whether one of the (from, to) spans holds a key down at frame f."""
    return any(f0 <= f < f1 for f0, f1 in spans)
