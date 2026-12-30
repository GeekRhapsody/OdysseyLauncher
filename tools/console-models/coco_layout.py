"""The TRS-80 Color Computer card's measurements, shared by coco_print.py (which draws its printing), coco_screens.py (the television's
screens), coco_video.py (which draws the card's video), coco_devices.py (the television, the joystick and the Program Pak) and coco.py
(which builds it). Plain Python: Blender's Python imports it too.

The set, as in Radio Shack's 1981 computer catalogue (RSC-4): the first, silver-grey TRS-80 Color Computer of 1980 with its black
keyboard panel and its 16K plate, the TRS-80 Color Video receiver behind it and one of its joysticks in front. The computer is measured
from seven photographs whose cameras were solved together (Wikimedia Commons' three of a later grey one, whose case is the same, the
Home Computer Museum's, The Henry Ford's and Retro Tech Restoration's two; medians 0.5 to 2.9 pixels, about 0.3 mm), scaled by the
keys' 19.05 mm: 376 mm wide, 348 deep, 84 high; the catalogue's 14 3/4 x 13 3/4 x 3 1/2 inches is 375 x 349 x 89. Its panel, badge and
plate are read off the Home Computer Museum's and The Henry Ford's photographs, which agree to 2 mm. The television is measured from the
catalogue's two pictures, scaled by its 18 inches across, and it's drawn at that size, on monitor_stand.py's plain stand, which
lifts its whole screen over the computer; the joystick and the Program Pak from The Henry Ford's photograph of the whole set, on the
table beside the solved computer.

Millimetres: x from the computer's middle (left to right), y back from its front, z up from the table. The keys' legends and the badge's
small words are strokes (LETTERS), drawn after the photographs; "Radio Shack" and "TRS-80" are trs80_lettering.svg's.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
from collections import namedtuple

import monitor_stand

# ---- The case --------------------------------------------------------------------------------------------------------
HALF, DEPTH, HEIGHT = 188.0, 348.0, 83.6
SEAM = 24.6                                     # where its top half meets its bottom half
LEAN = 3.0                                      # how far its sides lean in from there to its top
EDGE = 8.0                                      # its ends' round edges
TILT = 9.64                                     # the keyboard's slope
SLOPE, FOOT = math.tan(math.radians(TILT)), 37.8            # the slope's height is FOOT + SLOPE * y
# How light the sweep under the raised back's edge is, (y, tone): dark under the edge, light at its foot.
SWEEP = [(153.0, 1.0), (165.0, 1.07), (171.0, 1.1), (175.0, 1.0), (179.0, 0.82), (182.0, 0.68), (183.6, 0.62)]
RAISED = (0.92, 0.97)                            # the raised back's tone, at its front edge and at its back
# Its outline from its right end, (y, z): the round front, the slope, the sweep up to the raised back, down its back, under it.
OUTLINE = [(1.2, 24.6), (0.5, 29.0), (1.8, 33.4), (4.8, 37.0), (9.3, 39.4), (67.0, 49.2), (117.0, 57.7), (163.0, 65.5), (170.0, 66.9),
           (175.0, 68.6), (178.5, 71.4), (180.8, 75.5), (182.2, 79.8), (183.4, HEIGHT), (257.0, HEIGHT), (336.0, HEIGHT), (341.5, 82.2),
           (345.3, 78.6), (346.9, 73.5), (347.6, 48.0), (DEPTH, 24.6), (347.3, 17.0), (343.8, 11.2), (337.5, 8.5), (177.0, 8.5),
           (20.0, 8.9), (13.6, 10.8), (7.5, 14.8), (3.2, 19.6)]
BASE = dict(x=159.0, y=(40.0, 316.0), z=(4.0, 9.5))         # the narrower tray under it
FEET = [(x, y) for x in (-138.0, 138.0) for y in (60.0, 297.0)]
SIDE_LINE = [(6.6, 33.0), (45.6, 38.6), (130.1, 49.8), (202.0, 60.6), (331.9, 60.6), (339.1, 57.1), (343.8, 49.3), (345.5, SEAM)]
LOW_LINE = [(16.0, 15.0), (341.0, 13.2)]                    # the edges moulded along its ends, (y, z)

VENTS = dict(x=161.0, y=(203.5, 326.2), count=20, wide=3.0, foot=73.7)                      # over both its top edges
PANEL, PANEL_R = (-172.2, 172.2, 16.0, 147.8), 16.0          # the black panel let into the slope (x0, x1, y0, y1), its corners
INNER, INNER_R = (-141.2, 141.4, 29.0, 136.8), 5.0          # the part the keys stand in, a little lower
PANEL_H, INNER_H = -2.6, -4.6                               # off the slope
BADGE = (-162.4, -6.0, 152.2, 167.6)
BADGE_BOXES = ((-158.2, -101.2), (-66.3, -10.1))            # its black fields (x0, x1), and their height (y0, y1)
BADGE_Y = (155.8, 165.8)
CHIPS = ((-94.8, "red"), (-83.9, "green"), (-72.9, "blue"))
PLATE = (118.0, 138.2, 199.4, 219.0)                        # the RAM plate on its raised back

# Its back, seen from behind: the sockets' middles (x), what each is, and their middle's height.
SOCKETS = dict(z=32.6, din=(-44.4, -70.1, -108.9, -134.9), phono=14.4, switch=-16.5, reset=108.0, power=-166.0)
WORDS = ((108.0, "RESET", 43.0), (14.4, "TO TV", 45.5), (-16.5, "CHANNEL", 46.0), (-44.4, "CASSETTE", 47.5), (-70.1, "SERIAL I/O", 47.5),
         (-108.9, "RIGHT", 52.0), (-108.9, "JOYSTK", 48.0), (-134.9, "LEFT", 52.0), (-134.9, "JOYSTK", 48.0), (-166.0, "POWER", 43.0))

# ---- The keys --------------------------------------------------------------------------------------------------------
U = 19.05
KEY = dict(half=7.4, deep=7.1, lean=1.0, foot=-5.4)         # a key's half width and depth at its foot, how far its sides lean in, its foot
Key = namedtuple("Key", "name x y half deep colour")
CREAM = {"up", "down", "left", "right", "enter", "clear", "shift"}


def keyboard():
    """Every key, the rows from the back to the front; x and y are its top's middle."""
    rows = [(-116.6, 118.6, "d1 d2 d3 d4 d5 d6 d7 d8 d9 d0 colon minus break".split()),
            (-126.4, 99.7, "up q w e r t y u i o p at left right".split()),
            (-121.7, 80.6, "down a s d f g h j k l semi enter clear".split()),
            (-117.0, 61.9, "shift z x c v b n m comma stop slash shift".split())]
    out = []
    for r, (x, y, names) in enumerate(rows):
        for name in names:
            units = 2.0 if name == "enter" else 1.5 if name == "shift" else 1.0
            if name == "shift" and out[-1].name == "slash":
                x += 0.25 * U
            elif name == "enter":
                x += 0.5 * U
            half = KEY["half"] + dict(shift=4.7, enter=8.9).get(name, 0.0)
            out.append(Key(name, x, y, half, KEY["deep"], "red" if name == "break" else "cream" if name in CREAM else "key"))
            x += U * (1.25 if units == 1.5 else 1.5 if units == 2.0 else 1.0)
    return out + [Key("space", -2.9, 43.0, 51.4, KEY["deep"], "key")]


def place(x, y, h=0.0):
    """A point over the slope: y back along the table, h off the slope."""
    a = math.radians(TILT)
    return x, y - h * math.sin(a), FOOT + SLOPE * y + h * math.cos(a)


# ---- The Program Pak and its slot ------------------------------------------------------------------------------------
SLOT = dict(y=(218.0, 328.2), z=(SEAM - 0.2, 46.6), deep=62.0)                              # in the right end
# The Pak, label up: how far it goes in (x), its width (y) and thickness; its shoulder, whose outer part stays outside.
PAK = dict(size=(75.0, 104.0, 20.8), grip=20.0, neck=101.0, out=66.0)

# ---- The joystick ----------------------------------------------------------------------------------------------------
# Its two halves meet at its seam; the stick stands in a dish of rings; its red button is in the face towards the player.
JOY = dict(half=33.0, deep=35.0, high=41.0, seam=17.0, top=73.0, pivot=36.0, button=(-9.0, 7.2, 19.5), dish=21.0, tilt=15.0)
JOY_AT = (-104.0, -52.0)

# ---- The television --------------------------------------------------------------------------------------------------
# In its own millimetres: x from its middle, y back from its front, z up from the table.
TV = dict(half=228.5, foot=26.0, face=317.0, high=330.0, stand=(196.0, 16.0, 190.0), line=4.5, surround=(-215.0, 119.0, 50.4, 310.0),
          surround_r=9.0, glass=(-191.0, 99.0, 67.5, 294.0), corner=20.0, swell=6.0, recess=24.0, bulge=8.0, cabinet=170.0,
          tail=(170.0, 60.0, 285.0, 250.0), split=125.0, panel=(140.5, 218.5, 129.5, 300.5), grille=(126.5, 224.0, 36.0, 122.0))
TV_PANEL = (137.5, 221.5, 126.5, 303.5)         # what `tvpanel` prints of its front: its panel, and 3 mm round it
TV_AT, STAND_HIGH = (0.0, 390.0), 66.0          # the middle of its front in the set, and the height of the stand it's on

COLOURS = dict(case="#9A9A8F", front="#97A198", side="#93938A", seam="#5E5F5C", vent="#2B2B2A", panel="#2A2A2B",
               panelwall="#36363A", inner="#242426", key="#B4B1A6", keyside="#A09D92", cream="#EFE8D6", creamside="#D8CFB9", red="#CB2A2C",
               redside="#A81F22", ink="#232323", white="#F2F0E8", chrome="#C6C8C2", black="#121213", dark="#0D0D0E", chipred="#D93A3E",
               chipgreen="#3DA24C", chipblue="#2F5CC4", foot="#1B1B1C", pak="#1E1E21", paktop="#242428", joy="#232326", joyside="#2A2A2E",
               joyline="#151517", metal="#8F918E", button="#D2302F", cable="#6E675C", tvface="#B6CBAE", tvside="#85867F", tvcap="#26272B",
               slope="#A0A69C", tvstand="#1C1D20", tvpanel="#1E2230", gold="#B49A5C", shelf=monitor_stand.COLOUR)

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(top=(0, 0, 1480, 1342), tv=(1488, 0, 552, 368), tvpanel=(1796, 900, 208, 438), pak=(1488, 376, 552, 398), spine=(1488, 782, 552, 110),
               joy=(1488, 900, 300, 318), right=(0, 1350, 1000, 246), left=(1008, 1350, 1000, 246), front=(0, 1604, 1100, 123),
               back=(0, 1735, 1100, 246))
SWATCHES = {name: (1140 + 56 * (k % 16), 1640 + 56 * (k // 16)) for k, name in enumerate(COLOURS)}
FRONT_TALL = 42.0                               # the height the front's region is drawn to

# ---- The lettering ---------------------------------------------------------------------------------------------------
# Each letter as strokes on a grid 6 wide and 4 high (x, up), their corners rounded when drawn; one that closes repeats its first point.
_BOX = [(3, 0), (6, 0), (6, 4), (0, 4), (0, 0), (3, 0)]
LETTERS = {
    "A": [[(0, 0), (2.5, 4), (3.5, 4), (6, 0)], [(1.0, 1.2), (5.0, 1.2)]],
    "B": [[(0, 0), (0, 4)], [(0, 4), (5.6, 4), (5.6, 2.1), (0, 2.1)], [(4, 2.1), (6, 2.1), (6, 0), (0, 0)]],
    "C": [[(6, 2.9), (6, 4), (0, 4), (0, 0), (6, 0), (6, 1.1)]],
    "D": [[(0, 0), (0, 4)], [(0, 4), (6, 4), (6, 0), (0, 0)]],
    "E": [[(5.8, 4), (0, 4), (0, 0), (5.8, 0)], [(0, 2.05), (5.4, 2.05)]],
    "F": [[(5.8, 4), (0, 4), (0, 0)], [(0, 1.95), (5.2, 1.95)]],
    "G": [[(6, 2.9), (6, 4), (0, 4), (0, 0), (6, 0), (6, 1.9), (3.4, 1.9)]],
    "H": [[(0, 0), (0, 4)], [(6, 0), (6, 4)], [(0, 2.05), (6, 2.05)]],
    "I": [[(3, 0), (3, 4)]],
    "J": [[(5, 4), (5, 0), (0.6, 0), (0.6, 1.3)]],
    "K": [[(0, 0), (0, 4)], [(5.6, 4), (2.0, 2.05), (5.9, 0)], [(0, 2.05), (2.0, 2.05)]],
    "L": [[(0.3, 4), (0.3, 0), (5.7, 0)]],
    "M": [[(0, 0), (0, 4), (0.8, 4), (3, 0.6), (5.2, 4), (6, 4), (6, 0)]],
    "N": [[(0, 0), (0, 4), (0.8, 4), (5.2, 0), (6, 0), (6, 4)]],
    "O": [_BOX],
    "P": [[(0, 0), (0, 4), (6, 4), (6, 1.6), (0, 1.6)]],
    "Q": [_BOX, [(3.8, 1.2), (6.3, -0.6)]],
    "R": [[(0, 0), (0, 4), (6, 4), (6, 1.8), (0, 1.8)], [(3.6, 1.8), (6, 0)]],
    "S": [[(5.8, 3.4), (5.8, 4), (0.1, 4), (0.1, 2.05), (6, 2.05), (6, 0), (0, 0), (0, 0.6)]],
    "T": [[(0, 4), (6, 4)], [(3, 4), (3, 0)]],
    "U": [[(0, 4), (0, 0), (6, 0), (6, 4)]],
    "V": [[(0, 4), (2.6, 0), (3.4, 0), (6, 4)]],
    "W": [[(-0.6, 4), (1.2, 0), (1.8, 0), (3, 3.6), (4.2, 0), (4.8, 0), (6.6, 4)]],
    "X": [[(0, 4), (6, 0)], [(0, 0), (6, 4)]],
    "Y": [[(0, 4), (3, 1.7), (6, 4)], [(3, 1.7), (3, 0)]],
    "Z": [[(0.2, 4), (5.8, 4), (0.2, 0), (5.8, 0)]],
    "0": [_BOX, [(0.6, 0.3), (5.4, 3.7)]],
    "1": [[(1.4, 3), (3.4, 4), (3.4, 0)]],
    "2": [[(0.2, 3), (0.2, 4), (5.8, 4), (5.8, 2.1), (0.2, 1.4), (0.2, 0), (5.9, 0)]],
    "3": [[(0.2, 3.5), (0.2, 4), (5.6, 4), (5.6, 2.1), (2.2, 2.1), (6, 2.1), (6, 0), (0, 0), (0, 0.5)]],
    "4": [[(4.4, 0), (4.4, 4), (0, 1.1), (6, 1.1)]],
    "5": [[(5.6, 4), (0.4, 4), (0.4, 2.3), (6, 2.3), (6, 0), (0, 0), (0, 0.5)]],
    "6": [[(5.6, 3.7), (5.4, 4), (0, 4), (0, 0), (6, 0), (6, 2.1), (0, 2.1)]],
    "7": [[(0.2, 4), (5.8, 4), (2.4, 0)]],
    "8": [[(3, 2.1), (0.3, 2.1), (0.3, 4), (5.7, 4), (5.7, 2.1), (3, 2.1), (0, 2.1), (0, 0), (6, 0), (6, 2.1), (3, 2.1)]],
    "9": [[(0.4, 0.3), (0.6, 0), (6, 0), (6, 4), (0, 4), (0, 1.9), (6, 1.9)]],
    "!": [[(3, 4), (3, 1.4)], [(3, 0.3), (3, 0)]],
    '"': [[(2, 4), (2, 2)], [(4, 4), (4, 2)]],
    "#": [[(1.6, 0), (2.6, 4)], [(3.8, 0), (4.8, 4)], [(0.4, 2.7), (5.8, 2.7)], [(0.2, 1.3), (5.6, 1.3)]],
    "$": [[(5.4, 3), (5.4, 3.6), (0.6, 3.6), (0.6, 2), (5.4, 2), (5.4, 0.4), (0.6, 0.4), (0.6, 1)], [(3, 4.3), (3, -0.3)]],
    "%": [[(5, 4), (1, 0)], [(1, 4), (2.4, 4), (2.4, 2.8), (1, 2.8), (1, 4)], [(3.8, 1.2), (5.2, 1.2), (5.2, 0), (3.8, 0), (3.8, 1.2)]],
    "&": [[(5.8, 0), (1.2, 3), (1.2, 4), (4, 4), (4, 3), (0.2, 1.5), (0.2, 0), (4, 0), (5.6, 1.8)]],
    "'": [[(3, 4), (3, 2.6)]],
    "(": [[(3.8, 4), (2.4, 3), (2.4, 1), (3.8, 0)]],
    ")": [[(2.2, 4), (3.6, 3), (3.6, 1), (2.2, 0)]],
    "*": [[(3, 4), (3, 0.6)], [(1, 3.3), (5, 1.3)], [(1, 1.3), (5, 3.3)]],
    ":": [[(3, 3), (3, 2.6)], [(3, 1), (3, 0.6)]],
    ";": [[(3, 3), (3, 2.6)], [(3, 1), (2.4, -0.4)]],
    "=": [[(0.6, 2.8), (5.4, 2.8)], [(0.6, 1.2), (5.4, 1.2)]],
    "-": [[(0.8, 2), (5.2, 2)]],
    "+": [[(0.8, 2), (5.2, 2)], [(3, 3.8), (3, 0.2)]],
    "<": [[(5, 4), (1, 2), (5, 0)]],
    ">": [[(1, 4), (5, 2), (1, 0)]],
    ",": [[(3, 1), (2.4, -0.5)]],
    ".": [[(3, 0.4), (3, 0)]],
    "?": [[(0.6, 3), (0.6, 4), (5.4, 4), (5.4, 2.2), (3, 2.2), (3, 1.3)], [(3, 0.3), (3, 0)]],
    "/": [[(5, 4), (1, 0)]],
    "@": [[(4, 1.2), (4, 2.8), (2, 2.8), (2, 1.2), (5.8, 1.2), (5.8, 4), (0.2, 4), (0.2, 0), (5.4, 0)]],
    "^": [[(3, 0), (3, 4)], [(1.2, 2.4), (3, 4), (4.8, 2.4)]],
    "_": [[(3, 4), (3, 0)], [(1.2, 1.6), (3, 0), (4.8, 1.6)]],
    "{": [[(0, 2), (6, 2)], [(2.2, 3.5), (0, 2), (2.2, 0.5)]],
    "}": [[(0, 2), (6, 2)], [(3.8, 3.5), (6, 2), (3.8, 0.5)]],
}
SHARP = set("AKMNVWXYZ147%/<>^_{}*#+-=")                    # drawn with their corners as they are
# What stands on each key but the plain letters: a word, or two signs, one over the other.
LEGENDS = dict(d1="!1", d2='"2', d3="#3", d4="$4", d5="%5", d6="&6", d7="'7", d8="(8", d9=")9", colon="*:", minus="=-", semi="+;",
               comma="<,", stop=">.", slash="?/")
SIGNS = dict(d0="0", at="@", up="^", down="_", left="{", right="}")

# ---- The screens -----------------------------------------------------------------------------------------------------
PICTURE_PX = (256, 192)        # the video chip's picture
FRAME_PX = (304, 236)          # with what the glass shows of its border, the picture at PICTURE_AT
PICTURE_AT = (24, 22)
DOT = 2                        # a dot on the glass
SCREEN_PX = (FRAME_PX[0] * DOT, FRAME_PX[1] * DOT)          # the video's frames and the glass's still

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 300                   # 10 s
OFF = 14                       # switched off, as the manual says to before a Program Pak goes in or comes out
PAK_IN = (20, 30, 42, 60)      # appears; shows its label; goes in; home
ON = 70                        # switched on, and the Pak's game starts by itself
START = 104                    # the joystick's button
GAME = 108
CELL = 4                       # the frames the bee takes from one cell of the maze to the next
MOVES = "RRRDDLLDDRRRRUURRRRDDRRUUUULLLULLL"                # the way the stick is pushed, a cell at a time
OFF_2 = 244
PAK_OUT = (252, 268, 276, 284)                              # comes out; held; goes
ON_2 = 288                     # and on again, for BASIC


def pushed(f):
    """The way the stick is pushed at a frame: a letter of MOVES, or None."""
    k = (f - GAME) // CELL
    return MOVES[k] if f >= GAME and k < len(MOVES) else None
