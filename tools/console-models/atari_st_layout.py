"""The Atari ST card's measurements, shared by atari_st_print.py (which draws its printing, the glass's still and the screens
of its video), atari_st_video.py (which draws the video), and atari_st_computer.py and atari_st_monitor.py (which build
the machines for atari_st.py). Plain Python: Blender's Python imports it too.

The set: an Atari 520STFM (the UK layout), its mouse beside it, in front of an SC1224 monitor. Everything is measured from
photographs whose cameras were solved with the machines' own points:

- The computer: four of the case the 520STFM shares with the 1040STF and the 1040STFM (Wikimedia Commons:
  from above, both ends, and Bill Bertram's from the front, CC BY-SA and CC BY), solved together (medians 1.4 to 1.7
  pixels of up to 3,840), scaled by its keys' 19.05 mm pitch, which makes it 474 mm wide and 294 deep: 476 x 292 in a
  published list. Its badge is from the Centre for Computing History's 520STFM; its left end and its sockets from
  PCWorld's 1040ST.
- The SC1224: the version with its badge in a slanted plate, from three photographs (Commons, medians 1.1 to 2.1 pixels),
  scaled to 326 mm: the width Atari's manual gives the other version, which a photograph of the two side by side has at
  the same size within 1%, and which makes its tube a twelve-inch one. Its case is cut short behind, so that the computer
  leads.
- The mouse: 64 x 100 mm, from a photograph of it beside the computer, its shape from one of it alone.

Millimetres. The computer: x from its middle (left to right), y back from its front edge, z up from its underside. Its
deck is a plane at SLOPE: a place on it is (x, s, h), s up the slope from y = 0 and h off it (deck_point). A Key's top
leans its own way in each row (TOPS). The monitor: x from its middle, y back from its front, z up from its front's foot;
it stands at AT, LIFT over the table. The mouse: from its middle, its buttons towards +y; it lies at MOUSE["at"].

The words are atari_st_lettering.svg's (`outlines`). Everything printed is one texture (ATLAS square, REGIONS, SWATCHES).
The glass's still, at VIDEO_PX, is a second one. The clip's timing is at the end.
"""

import math
import os
import re
from collections import namedtuple

# ---- The computer ----------------------------------------------------------------------------------------------------

WIDTH, DEPTH, HEIGHT = 474.0, 294.0, 56.0
DECK, SLOPE = 16.3, math.atan(0.2258)           # the deck's height at y = 0, and its slope
BAND, RISE = 20.45, 0.2188                      # the band's: its plane's height at y = 0, and its rise

# Side outlines, (y, z), each across its part's whole width. The deck's shell, its nose round; the base under it, the seam
# between them; the band with the function keys, its cheeks reaching down to a point; the raised back with the vents.
SHELL = dict(half=237.0, outline=[(6.0, 3.0), (2.0, 3.2), (0.6, 4.4), (0.0, 8.6), (0.2, 12.4), (1.0, 14.7), (2.6, 16.4), (4.6, 17.35),
                                  (122.0, 43.85), (122.0, 36.2), (8.0, 10.4)])
BASE = dict(half=234.0, outline=[(1.4, 3.0), (13.0, 2.2), (26.0, 0.0), (283.0, 0.0), (283.0, 40.0), (130.0, 40.0), (1.4, 9.6)])
BANDED = dict(half=236.7, outline=[(119.4, 40.0), (119.6, 43.9), (120.6, 45.7), (122.6, 46.9), (125.6, 47.9), (152.6, 53.8), (156.0, 53.9),
                                   (158.0, 52.6), (159.0, 50.0), (159.6, 6.4), (156.6, 5.2), (125.6, 23.6), (121.0, 30.0)])
RAISED = dict(half=236.0, outline=[(161.8, 5.2), (165.4, 50.0), (166.4, 53.0), (168.6, 55.2), (171.6, 56.0), (284.6, 56.0), (288.0, 55.0),
                                   (290.2, 52.6), (291.2, 49.6), (294.0, 5.2)])
FILLER = dict(half=229.6, y=(140.0, 170.0), top=47.5)     # what shows in the groove behind the band

VENT = dict(x=(-222.2, 222.2), y=(182.8, 294.0), pitch=7.15, slope=0.953)   # the vents' ribs: across, and how steeply they lean
VENT_TALL = 9.0                                 # how far down the back they curl
SLITS = [(192.0, 213.0), (221.0, 250.0), (258.0, 281.0)]       # where they're cut through, right of the middle

# The function keys: the first's left edge at the band's foot and at their top, a key's pitch, and the gap round them.
FKEYS = dict(foot=(119.5, -219.0), top=(137.4, -202.6), pitch=29.25, gap=1.5)
BADGE = dict(foot=(138.0, 121.6, 212.8), top=(147.9, 131.0, 222.4))         # (y, its left end, its right end)
FUJI, ATARI, MODEL, FM = (128.6, 138.9), (140.1, 163.0), (183.4, 213.4), (213.9, 218.0)      # its words' ends, x
LETTERS = (138.8, 146.8)                        # their foot and top, y
DRIVE_LIGHT = (192.4, 204.1, 128.1, 129.6)      # x0, x1, y0, y1: a slot, its ends slanted
POWER_LIGHT = (-223.4, -211.9, 12.6, 13.8)
SIGN = (219.8, 131.6)                           # the floppy sign's middle, in relief

# Its right end: the drive's bezel, a slot with a notch for the fingers across it, (y0, y1, z0, z1); the eject button, its
# ends slanted, and how far it stands out.
SLOT, NOTCH, MOUTH = (169.8, 266.0, 27.7, 36.9), (198.0, 237.4, 18.4, 41.8), (172.6, 263.4, 30.0, 34.6)
EJECT_BUTTON = dict(outline=[(243.8, 18.6), (258.4, 18.6), (263.4, 24.4), (248.8, 24.4)], out=1.2)
# Its left end: the opening over the MIDI sockets and the cartridge slot.
ALCOVE, MIDI, CARTRIDGE = (171.9, 288.2, 0.0, 19.2), ((248.0, 11.9), (224.6, 11.9)), (174.0, 211.0, 5.0, 13.6)
# The back's sockets, each (from its left end seen from behind, z, kind)
BACK_PORTS = [(66.0, 18.0, "d25"), (142.0, 18.0, "d25"), (210.0, 18.0, "d19"), (259.0, 20.0, "din"), (303.0, 20.0, "din"),
              (338.0, 20.0, "phono"), (374.0, 22.0, "switch"), (410.0, 22.0, "power"), (440.0, 12.0, "reset")]


def deck_point(s, h):
    """(y, z) of the point s up the deck and h off it."""
    c, k = math.cos(SLOPE), math.sin(SLOPE)
    return s * c - h * k, DECK + s * k + h * c


# The keyboard: rows from the front (5, the space bar's) to the back (1, the digits'). FEET: the front of each row's keys, up
# the slope; TOPS: their tops, from their front edge to their back, (s from the foot, h).
U = 19.05                                       # a key's pitch
FEET = {row: 14.1 + U * (5 - row) for row in range(1, 6)}
TOPS = {5: ((4.7, 9.4), (17.6, 5.8)), 4: ((4.6, 6.6), (17.8, 4.0)), 3: ((4.3, 5.8), (18.0, 3.8)), 2: ((4.2, 6.2), (18.1, 4.9)),
        1: ((4.3, 8.3), (18.3, 7.2))}
SIDE = 2.0                                      # how far in from its cell a key's top is, each side
WELL, SKIRT = 5.7, 3.2                          # the wells' depth, and how far into them the keys' skirts go
PRESS = 2.3                                     # how far a key goes down
MAIN, CURSOR, PAD = -221.6, 80.9, 145.5         # each block's left edge

Key = namedtuple("Key", "name x row w legend rows", defaults=(1,))


def _line(row, x, entries):
    """A row's keys from x: each (name, its width in units, its legend)."""
    keys = []
    for name, w, legend in entries:
        keys.append(Key(name, x, row, w, legend))
        x += w * U
    return keys


def _ones(names, legends):
    return [(name, 1, legend) for name, legend in zip(names, legends)]


def keyboard():
    """Every key but Return (RETURN). A legend's line break splits its upper and lower characters, or its two words."""
    digits = ["!\n1", '"\n2', "£\n3", "$\n4", "%\n5", "^\n6", "&\n7", "*\n8", "(\n9", ")\n0", "_\n-", "+\n=", "¯\n`"]
    keys = _line(1, MAIN, [("esc", 1, "Esc")] + _ones([f"d{k}" for k in "1234567890"] + ["minus", "equals", "grave"], digits)
                 + [("backspace", 1.5, "Backspace")])
    keys += _line(2, MAIN, [("tab", 1.5, "Tab")] + _ones("qwertyuiop", "QWERTYUIOP")
                  + _ones(["lbracket", "rbracket"], ["{\n[", "}\n]"]))
    keys += _line(2, MAIN + 14.5 * U, [("delete", 1, "Delete")])
    keys += _line(3, MAIN, [("control", 1.75, "Control")] + _ones("asdfghjkl", "ASDFGHJKL")
                  + _ones(["semicolon", "quote"], [":\n;", "@\n'"]))
    keys += _line(3, MAIN + 14.5 * U, [("hash", 1, "~\n#")])
    keys += _line(4, MAIN, [("lshift", 1.25, "Shift")] + _ones(["backslash"], ["|\n\\"]) + _ones("zxcvbnm", "ZXCVBNM")
                  + _ones(["comma", "period", "slash"], ["<\n,", ">\n.", "?\n/"]) + [("rshift", 1.55, "Shift")])
    keys += _line(5, MAIN + 1.25 * U, [("alternate", 1.5, "Alternate"), ("space", 9, ""), ("caps", 1.5, "CapsLock")])
    keys += _line(1, CURSOR, [("help", 1.5, "Help"), ("undo", 1.5, "Undo")])
    keys += _line(2, CURSOR, _ones(["insert", "up", "home"], ["Insert", "up", "Clr\nHome"]))
    keys += _line(3, CURSOR, _ones(["left", "down", "right"], ["left", "down", "right"]))
    keys += _line(1, PAD, _ones(["np_lpar", "np_rpar", "np_slash", "np_star"], "()/*"))
    for row, digits in ((2, "789-"), (3, "456+"), (4, "123")):
        keys += _line(row, PAD, _ones([f"np{k}" for k in digits], digits))
    keys += _line(5, PAD, [("np0", 2, "0"), ("np_dot", 1, ".")])
    return keys + [Key("np_enter", PAD + 3 * U, 5, 1, "Enter", 2)]


# Return's L, over two rows: where its foot, its upper part and its right side are, in units from MAIN.
RETURN = (12.75, 13.5, 14.5)


def wells():
    """The wells the keys stand in, each an (x, s) outline."""
    m, end = 0.8, U + 0.8

    def block(x0, x1, front, back):
        a, b = FEET[front] - m, FEET[back] + end
        return [(x0 - m, a), (x1 + m, a), (x1 + m, b), (x0 - m, b)]
    x = lambda u: MAIN + u * U  # noqa: E731
    s5, s4, s3, back = FEET[5] - m, FEET[4] - m, FEET[3] - m, FEET[1] + end
    return [[(x(1.25) - m, s5), (x(13.25) + m, s5), (x(13.25) + m, s4), (x(13.8) + m, s4), (x(13.8) + m, s3), (x(15.5) + m, s3),
             (x(15.5) + m, back), (x(0) - m, back), (x(0) - m, s4), (x(1.25) - m, s4)],
            block(CURSOR, CURSOR + 3 * U, 3, 1), block(PAD, PAD + 4 * U, 5, 1)]


# ---- The monitor -----------------------------------------------------------------------------------------------------

LIFT = 10.0                                     # its feet, under its front's edge
MONITOR = dict(
    half=163.0, tall=267.8, r=14.0,             # its front, its corners round
    front=34.4, hood=126.0, deep=285.0,         # how far back its front moulding, the hood behind it and its case go (really 349)
    hooded=((162.2, 0.8, 267.0), (158.6, 4.0, 264.4)),               # the hood's half width, foot and top, at its front and its back
    case=((150.0, 7.0, 241.0), (141.5, 13.4, 239.1)),                # the case's behind it, the same
    opening=dict(half=123.6, z=(38.7, 224.7), r=5.0),                # the opening at its front's face, sloping in to the tube's
    tube=dict(size=(236.0, 172.0), z=131.4, r=7.0, swell=3.6, deep=14.0),
    glass=dict(size=(246.0, 181.0), z=131.4, bulge=8.0),
    plate=dict(z=(16.6, 28.9), x=((-134.9, -20.8), (-120.0, -7.1))),       # its badge: its foot's and its top's ends
    words=dict(fuji=(-123.4, -112.6), atari=(-110.6, -86.4), model=(-55.0, -24.0), z=(18.5, 27.0)),
    light=(102.6, 107.8, 18.6, 21.0),
    feet=dict(half=132.0, y=(24.0, 260.0)))

# ---- The mouse, the floppy and the set -------------------------------------------------------------------------------

MOUSE = dict(at=(286.0, 80.0), size=(64.0, 100.0), heights=(25.0, 33.0, 20.0), buttons=35.0)   # its heights: at its
                                                # foot, where its buttons begin and at their ends; their length
CORD = [(0.0, 46.0, 14.0), (0.0, 60.0, 11.0), (-8.0, 74.0, 5.0), (-24.0, 79.0, 2.8), (-39.0, 68.0, 2.6), (-46.0, 44.0, 2.6),
        (-53.0, 18.0, 3.0), (-66.0, 4.0, 6.0)]  # from its middle: out between its buttons, and in under the case to its socket
SHUFFLE = 0.065                                 # how far it moves for each of the pointer's pixels
DISK = dict(length=94.0, width=90.0, thickness=3.3)   # its shutter's edge first: length along x, width along y
SEAT = (236.0 - DISK["length"] / 2 - 9.0, (MOUTH[0] + MOUTH[1]) / 2, (MOUTH[2] + MOUTH[3]) / 2)   # its middle, in the drive
AT = (0.0, 326.0)                               # the monitor's front's middle, in the computer's (x, y)

# ---- The printing ----------------------------------------------------------------------------------------------------

COLOURS = dict(case="#A0A49C", key="#D2D5C9", key_side="#BDC0B5", fkey="#AEB2AA", well="#646863", ink="#4A4745", vent="#7F837D",
               plate="#BEC9C4", silver="#E2E6E0", dull="#6C7070", blue="#1F4FA3", monitor="#ABAEA5", wall="#B4B7AE", mouse="#9DA199",
               black="#141415", steel="#A9ABA8", gold="#C9B878", green="#58F03C", amber="#FFB02E", unlit="#262829", disk="#33363C",
               cord="#8D918A")
ATLAS = 2048
REGIONS = dict(top=(4, 4, 1992, 1236), chin=(4, 1248, 1304, 156), right=(4, 1412, 1100, 220), left=(4, 1640, 1100, 220),
               back=(4, 1868, 1100, 150), disk_top=(1116, 1412, 330, 316), disk_bottom=(1116, 1736, 220, 210), front=(1116, 1956, 900, 62),
               mouse=(1456, 1412, 280, 432), rear=(1748, 1412, 290, 246), heel=(1748, 1668, 290, 113))
SWATCHES = {name: (1340 + 44 * (k % 12), 1272 + 44 * (k // 12)) for k, name in enumerate(COLOURS)}

HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A word's or sign's loops, [(x, down)], 10 high, from atari_st_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "atari_st_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS[name]


# The video's frames and the glass's still: the ST's 320 x 200 pixel for pixel, in the border an SC1224 shows round it (Bill
# Bertram's photograph: 4.5% of the tube each side, 12% over it, 7% under).
VIDEO_PX = (352, 246)
RASTER_AT = (16, 29)

# -- The focused clip, in frames at FPS ------------------------------------------------------------------------------

FPS = 30
LENGTH = 420                     # 14 s
DISK_IN = (8, 16, 24, 32, 42)    # the floppy appears beside the drive; shows its label; levels at the slot; slides in
OPEN = (62, 68)                  # the double-click on drive A
GROW = (84, 90)                  # its window opening: GEM's box growing from the icon
RUN = (112, 118)                 # the double-click on ODYSSEY.PRG
CLEAR = 126                      # the screen cleared for it
BLACK = 134                      # the game has the screen: black while it loads
READS = ((68, 84), (118, 150))   # the drive light, while the disk is read
TITLE_IN = (150, 164)            # the title fades in, in the ST's eight levels
START = 206                      # the left button starts the game
TITLE_OUT = (208, 215)
GAME_IN = (218, 225)
FIRE = (232, 246, 262, 280, 298, 316)   # the left button: a laser each, each meeting an enemy
QUIT = 330                       # Esc: back to GEM (DESKTOP), the window still open
DESKTOP = 338
CLOSE = 358                      # a click on the window's close box; it shrinks away (SHRINK)
SHRINK = (361, 367)
EJECT = 366                      # the eject button: the floppy pops out (DISK_OUT)
DISK_OUT = (368, 374, 382, 389, 397)    # pops out; drawn out level, clear of the drive; lifted; gone
CLICKS = OPEN + RUN + (START,) + FIRE + (CLOSE,)

# The pointer's way, (frame, x, y), in the ST's pixels, eased between: the mouse makes the same moves on the table. In the game
# its height is the ship's.
WAY = [(0, 196, 112), (44, 196, 112), (58, 27, 31), (92, 27, 31), (106, 114, 74), (226, 114, 74), (238, 114, 44), (244, 114, 44),
       (258, 114, 96), (264, 114, 96), (276, 114, 62), (282, 114, 62), (294, 114, 104), (300, 114, 104), (312, 114, 70), (322, 114, 78),
       (338, 114, 78), (354, 82, 25), (372, 82, 25), (396, 196, 112), (420, 196, 112)]


def pointer(f):
    """Where the pointer is at frame f."""
    for (f0, x0, y0), (f1, x1, y1) in zip(WAY, WAY[1:]):
        if f0 <= f <= f1:
            t = (f - f0) / (f1 - f0)
            t = t * t * (3 - 2 * t)
            return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
    return WAY[-1][1:]
