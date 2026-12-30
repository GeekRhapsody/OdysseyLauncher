"""The ZX81, its 16K RAM pack and the portable television behind it: the measurements shared by zx81_print.py (which draws
their printing), zx81_screens.py (the television's picture) and zx81.py (which builds them). Plain Python: Blender's Python
imports it too.

Millimetres. The computer: x from its middle (left to right), y back from its front edge, z up from the table. The side
outline, the back and the left end's sockets are read off a public domain photograph that shows both ends square on (Commons,
"ZX81 Interface.jpg"), scaled to the published 167 x 175 mm, which makes it 39.3 high (published: 40). The keys and their
legends come from a flat scan of the membrane ("ZX81Folientastatur.jpg", CC BY-SA 3.0); the scan's scale, the plan and the
moulded words from three photographs ("Sinclair ZX81.jpg", public domain; "Sinclair-ZX81.jpg" and "Sinclair ZX 81.jpg", CC
BY-SA 3.0), their cameras solved together on the 40 keys and the case's corners (the keys' medians 1.1 to 2.1 pixels of
1,920 to 2,442: 0.2 mm). The photographs under a licence are only measured.

The case is two shells. The upper one's top rises gently to the back, where it turns up steeply under the moulded sinclair;
in front it folds down to the keyboard, a flat membrane let into a rim. The lower one draws in under the seam.

The RAM pack stands in the slot at the back, its face 5 mm behind the case: placed and sized from three photographs of
computers wearing one ("ZX81 - rampack - ZX Printer.jpg", CC BY-SA 2.0; "ZX-81 side view.jpg" and "ZX-81 to view.jpg", CC
BY-SA 3.0), which agree within 1 to 3 mm; the connector spans 23 contacts of 2.54 mm.

The television is a real one's shape, a 14-inch Ferguson portable in a photograph of a ZX81 at work ("Sinclair ZX81
Setup.jpg", CC BY 2.0), its front flattened from that one photograph and scaled by the computer beside it. It carries no name
here, it's shortened, and it stands at its real size on monitor_stand.py's plain stand, which lifts its whole front over the
RAM pack.

One `print` texture (ATLAS square; REGIONS, (x, y, width, height) in pixels, and SWATCHES), and the glass's still.
"""

import math

import monitor_stand

# -- The computer ------------------------------------------------------------------------------------------------------

WIDTH, DEPTH = 167.0, 175.0
# The top's height along the case, front to back: the membrane's rim, the fold, the long slope, the turn up at the back.
DECK = [(0.0, 16.35), (3.1, 16.6), (69.6, 22.0), (71.3, 22.5), (76.3, 26.9), (78.0, 27.2), (110.0, 30.1), (140.0, 32.8),
        (145.5, 33.4), (151.0, 34.4), (158.0, 36.1), (165.0, 37.9), (175.0, 40.2)]
# The shells' joint, along the ends.
SEAM = [(0.0, 9.8), (76.0, 13.1), (118.0, 15.4), (139.0, 16.2), (166.0, 22.4), (175.0, 24.6)]
EDGE = [(0.0, 1.3), (69.6, 1.6), (78.0, 3.0), (175.0, 4.2)]                    # the radius the top rounds over its ends with
# The upper shell's lean, in from the seam to where that rounding starts: at the front, the ends and the back.
LEAN = dict(front=1.6, side=0.9, back=2.6)
CORNER = 4.0                                                                   # the corners', from above
# The lower shell, down from the seam: (z as a share of the seam's height, in at the front, the ends and the back).
LOWER = [(1.0, 0.0, 0.0, 0.0), (0.78, 0.6, 0.3, 0.2), (0.55, 4.4, 2.4, 0.9), (0.04, 10.2, 7.2, 2.7), (0.0, 11.0, 8.0, 3.5)]
STATIONS = (12.0, 30.0, 50.0, 69.6, 71.3, 76.3, 78.0, 94.0, 110.0, 126.0, 140.0, 145.5, 151.0, 158.0, 165.0)

# The left end's openings: the television's square one, and the three round ones in their shallow panel, by (y, z).
TV_HOLE = dict(y=(124.7, 138.4), z=(11.7, 25.4), r=2.4, deep=5.0)
JACKS = dict(y=dict(ear=112.6, mic=97.8, power=82.8), z=14.4, r=6.2, deep=6.0, panel=(76.6, 118.9, 5.0, 20.4), sunk=0.8)
SOCKET = dict(y=130.9, z=19.2, r=3.8, hole=1.6)
SLOT = (11.9, 74.2, 2.4, 14.5)                                                 # the back's: x and z, open at the board's edge

# The membrane: the flat keyboard let into the rim, its keys PITCH apart; each row's middle y, its first key's middle x.
MEMBRANE = dict(x=79.3, y=(4.7, 68.9), r=2.2)
KEY = dict(width=11.05, depth=8.45, radius=1.0)
PITCH = 13.93
ROWS = [(57.65, -67.4, "1234567890"), (43.9, -60.3, "QWERTYUIOP"), (30.7, -57.25, "ASDFGHJKL\n"), (17.2, -63.9, "^ZXCVBNM. ")]
NAMES = {"\n": "newline", "^": "shift", " ": "space", ".": "stop"}


def between(table, at):
    """table's value at `at`, along straight lines between its (at, value) points."""
    if at <= table[0][0]:
        return table[0][1]
    for (a, u), (b, v) in zip(table, table[1:]):
        if at <= b:
            return u + (v - u) * (at - a) / (b - a)
    return table[-1][1]


def keys():
    """Each key's middle, by name."""
    return {NAMES.get(c, c.lower()): (x + PITCH * i, y) for y, x, row in ROWS for i, c in enumerate(row)}


# What's printed on and round each key: its red word or sign, the word over it and the word under it.
LEGENDS = dict(zip("1234567890", ("EDIT", "AND", "THEN", "TO", "<", "v", "^", ">", "GRAPHICS", "RUBOUT")))
SIGNS = dict(zip("qwertyuiop", ('""', "OR", "STEP", "<=", "<>", ">=", "$", "(", ")", '"')), **dict(zip(
    "asdfghjkl", ("STOP", "LPRINT", "SLOW", "FAST", "LLIST", "**", "–", "+", "="))), **dict(zip("zxcvbnm", ":;?/*<>")))
OVER = dict(zip("qwertyuiopasdfghjklzxcvbnm", (
    "PLOT UNPLOT REM RUN RAND RETURN IF INPUT POKE PRINT NEW SAVE DIM FOR GOTO GOSUB LOAD LIST LET COPY CLEAR CONT CLS SCROLL "
    "NEXT PAUSE").split()))
UNDER = dict(zip("qwertyuiopasdfghjklzxcbnm", (
    "SIN COS TAN INT RND STR$ CHR$ CODE PEEK TAB ARCSIN ARCCOS ARCTAN SGN ABS SQR VAL LEN USR LN EXP AT IN_KEY$ NOT π").split()))
# The block graphics: each a quarter's ink from the top left, 0 white, 1 black, 2 the fine chequer.
BLOCKS = {"1": "1000", "2": "0100", "3": "0001", "4": "0010", "5": "1010", "6": "0011", "7": "1100", "8": "0101",
          "q": "0111", "w": "1011", "e": "1110", "r": "1101", "t": "0110", "y": "1001",
          "a": "2222", "s": "2200", "d": "0022", "f": "2211", "g": "1122", "h": "2222"}

SINCLAIR = (-75.2, 157.4, 74.6)                 # the moulded name: its left end, its foot and its length

# -- The RAM pack ------------------------------------------------------------------------------------------------------

PACK = dict(x=(1.4, 75.6), z=(1.5, 73.2), y=(180.3, 193.0, 203.8), draft=0.8, r=1.6,        # its face, its joint and its back
            # On its face, from its top left: the name's left, top and length; the words' left and top.
            sinclair=(6.0, 3.0, 29.6), ram=(6.2, 12.2))
CONNECTOR = (13.0, 74.0, 4.6, 14.2)

# -- The television; its own x from its middle, y back from its front, z up from its foot --------------------------------

TV = dict(
    width=400.0, height=281.0, r=11.0,
    panel=(-191.0, 129.0, 9.0, 266.0), sunk=2.5,                # the sunken panel round the tube: x and z
    mask=(-185.5, 114.0, 14.5, 268.0), corner=34.0, swell=6.0,  # the tube's black surround
    glass=(-178.5, 107.0, 24.0, 256.5), recess=9.0, bulge=13.0,
    cabinet=100.0, tail=(150.0, 24.0, 206.0, 138.0),            # the case's back; the tail's half width, z and end
    volume=(168.0, 246.0, 13.0, 17.0),          # x, z, radius, out
    dial=(171.0, 38.0, 25.0, 3.0), tuner=(17.5, 22.0),
    ribs=(142.0, 198.0, 72.0, 201.0), rib=4.3,
)
STAND_HIGH = 61.0                               # the stand it's on
TV_AT = (0.0, 223.0, STAND_HIGH)                # its front's middle, in the computer's (x, y, z)

# -- The atlas ---------------------------------------------------------------------------------------------------------

ATLAS = 2048
MARGIN = 2.0                                    # what the top's and the ends' regions show round the case
REGIONS = dict(top=(0, 0, 1420, 1487), tv=(1428, 0, 612, 430), pack=(1428, 438, 440, 425), left=(0, 1495, 1074, 252),
               right=(0, 1755, 1074, 252), pressed=(1428, 871, 380, 580))
SWATCHES = {name: (1982, 470 + 64 * k) for k, name in enumerate(
    ("case", "lower", "pack", "dark", "metal", "socket", "cream", "side", "tail", "mask", "chrome", "knob", "ring",
     "shelf"))}

COLOURS = dict(case="#2E2E30", lower="#28282A", pack="#2B2B2D", membrane="#161618", key="#D0D3C6", ink="#141416", red="#E0382C",
               name="#E2502A", words="#DADAD8", dark="#0A0A0B", metal="#A8A49A", socket="#17171A", ring="#A85C54",
               cream="#B1AB7E", side="#A69970", tail="#4A443A", mask="#131314", chrome="#B4B4B2", knob="#1E1E20",
               shelf=monitor_stand.COLOUR)

# -- The focused clip, which the video follows frame for frame -----------------------------------------------------------

FPS = 30
LENGTH = 330                                    # 11 s
SCREEN = (640, 512)                             # the picture: the machine's 256 x 192 in its white border, 320 x 256, doubled
TYPE = dict(j=18, shift=(31, 55), p=(37, 47), newline=62)                      # when each key goes down
CUT = dict(blank=65, bands=74, game=164, over=296, message=312)
LEFT, RIGHT = ((196, 206), (236, 254)), ((172, 188), (214, 228), (262, 284))   # when 5 and 8 are held: the ship goes left, right
PRESSED = ("j", "shift", "p", "newline", "5", "8")
PRESSED_SCALE = 15.0                            # the pressed keys' pixels a millimetre


def held(name, f):
    """Whether the key `name` is down at frame f."""
    if name in ("j", "newline"):
        return TYPE[name] <= f < TYPE[name] + 6
    if name == "p":
        return any(at <= f < at + 6 for at in TYPE["p"])
    spans = {"shift": (TYPE["shift"],), "5": LEFT, "8": RIGHT}[name]
    return any(a <= f < b for a, b in spans)


def arc(r, a):
    """How far in and how far down a rounded edge of radius r is, a degrees round from the end to the top."""
    return r * (1 - math.cos(math.radians(a))), r * (1 - math.sin(math.radians(a)))


def pressed_cell():
    """The size in pixels a pressed key is drawn at."""
    return round(PRESSED_SCALE * KEY["width"]), round(PRESSED_SCALE * KEY["depth"])


def pressed_region(name):
    """Where a pressed key is drawn in the atlas, (x, y, width, height) in pixels."""
    x, y, w, h = REGIONS["pressed"]
    k = PRESSED.index(name)
    return (x + (k % 2) * (w // 2) + 8, y + (k // 2) * (h // 3) + 8, *pressed_cell())
