"""The ZX Spectrum 48K and the portable television behind it: the measurements shared by zx_spectrum_print.py (which draws
their printing), zx_spectrum_video.py (the television's picture) and zx_spectrum.py (which builds them). Plain Python:
Blender's Python imports it too.

Millimetres. The computer: x from its middle (left to right), y back from its lip's front edge, z up from the table. Its
plan, its legends and the heights of its keys and hump come from three photographs of one machine (Commons, CC BY 2.0:
"Sinclair ZX Spectrum 48k (7160141482)", "(7160143184)" and "(7160144604)": straight above, from the front and from the
back), their cameras solved together from about 130 printed marks (medians 0.4 to 0.6 pixels of 1,920) and scaled to its
233 mm width, which makes it 143.9 deep (published: 144). Its outline comes from the Milan science museum's square views
of another's ends, front and back (inventory 12399, CC BY-SA 4.0). The photographs are only measured.

The case is two shells: the lower one a base set in from an overhanging lip, the upper one curving in over the ends. A
metal plate, the keyboard's, covers the front two thirds and folds down over both ends (FOLD, its outline from the lip
in); behind it the hump rises across a slope that cuts straight through the case, from the hump's top to the plate's lower
edge. The 40 rubber keys stand through the plate.

The television is a real one's shape, a Sylvania CAF 140 WA (the Milan science museum, inventory 14848, CC BY-SA 4.0: its
camera solved from the one photograph, held to the museum's 38 x 33 x 35 cm): a grey front with a dark mask round the
tube, the controls in a strip below, wood-grain sides. It carries no name here, its tail is shortened, and it stands at its
real size on monitor_stand.py's plain stand, which lifts its whole front over the computer. The Electron's card has it too.

One `print` texture (ATLAS square; REGIONS, (x, y, width, height) in pixels, and SWATCHES), and the glass's still.
"""

import math

import monitor_stand

# -- The computer ------------------------------------------------------------------------------------------------------

WIDTH, DEPTH = 233.0, 144.0
FOOT = 1.2                                      # its rubber feet
PLATE_Z, PLATE_SLOPE = 23.7, 0.0195             # the plate's height at its front, and its rise per millimetre back
HUMP_Z, HUMP_SLOPE = 28.0, 0.0202               # the hump's top the same way
SLOPE_AT = (104.6, 30.1)                        # the slope's top edge, (y, z): it falls 45 degrees forwards from there

# The section across an end, (in from the lip's side, up): the lip and the lower shell, up to the plate's lower edge.
LIP = [(5.9, 8.0), (3.5, 8.0), (2.5, 8.4), (1.2, 9.3), (0.3, 11.0), (0.0, 12.6), (0.2, 14.2), (0.45, 16.4)]
FOLD = [(0.45, 16.4), (0.9, 18.0), (2.0, 20.1), (3.5, 22.0), (5.6, 23.2), (7.7, 23.7)]       # the plate's, at its front
END = [(0.45, 16.4), (0.8, 18.6), (2.9, 23.8), (6.3, 28.4), (9.5, 30.3), (12.5, 30.9)]       # the hump's, at its back
# How far back the front stands at each height, and the back forward of DEPTH.
FRONT = [(8.0, 3.2), (8.4, 2.0), (9.3, 0.9), (11.0, 0.1), (12.6, 0.0), (14.2, 0.3), (16.4, 0.8), (18.0, 1.1), (20.1, 1.4),
         (22.0, 1.9), (23.2, 2.8), (23.7, 3.8)]
BACK = [(8.0, 1.6), (8.4, 1.3), (9.3, 0.7), (11.0, 0.2), (12.6, 0.0), (16.4, 0.2), (18.6, 0.4), (23.8, 0.8), (28.4, 1.1),
        (30.3, 1.5), (30.9, 2.4)]
# The base under them: how far in from the lip, and its sections up its sides, (z, in); its front and back stand upright.
BASE = dict(side=6.0, front=7.0, back=1.7, rings=[(8.1, 0.0), (5.6, 0.2), (3.2, 1.1), (1.7, 2.6), (1.2, 4.2)])
FEET = [(-101.0, 121.0, 7.0, 9.7), (101.0, 121.0, 7.0, 9.7), (-94.0, 16.4, 9.5, 7.0), (94.0, 16.4, 9.5, 7.0)]


def between(table, at):
    """table's value at `at`, along straight lines between its (at, value) points."""
    table = sorted(table)
    if at <= table[0][0]:
        return table[0][1]
    for (a, u), (b, v) in zip(table, table[1:]):
        if at <= b:
            return u + (v - u) * (at - a) / (b - a)
    return table[-1][1]


def plate_z(y):
    return PLATE_Z + PLATE_SLOPE * y


def slope_y(z):
    """Where the slope is at a height."""
    return SLOPE_AT[0] - (SLOPE_AT[1] - z)


# The keys: each row's middle y, its first key's middle x; the wide ones their own. `letters` is the row in order.
KEY = dict(width=14.9, depth=11.0, height=3.3, radius=1.7)
PITCH = 19.87
ROWS = [(83.1, -97.7, "1234567890"), (63.5, -87.8, "QWERTYUIOP"), (43.7, -82.8, "ASDFGHJKL"), (23.8, -72.9, "ZXCVBNM")]
WIDE = dict(enter=(96.3, 43.7, 14.9), caps_shift=(-95.0, 23.8, 19.7), symbol_shift=(66.4, 23.8, 15.1), space=(91.2, 23.8, 25.1))


def keys():
    """Each key's footprint, by name: (middle x, middle y, width)."""
    out = {c.lower(): (x + PITCH * i, y, KEY["width"]) for y, x, letters in ROWS for i, c in enumerate(letters)}
    return dict(out, **WIDE)


# The words on the plate: their left ends start at x and follow every WORD_PITCH, on the baseline y.
WORD_PITCH = 19.98
WORDS = [
    ("green", -94.0, 70.4, "SIN|COS|TAN|INT|RND|STR $|CHR $|CODE|PEEK|TAB"),
    ("red", -93.6, 55.2, "ASN|ACS|ATN|VERIFY|MERGE|[|]|IN|OUT|©"),
    ("green", -89.4, 50.4, "READ|RESTORE|DATA|SGN|ABS|SQR|VAL|LEN|USR"),
    ("red", -88.8, 35.45, "~|||\\|{|}|CIRCLE|VAL $|SCREEN $|ATTR"),
    ("green", -79.3, 30.3, "LN|EXP|L PRINT|L LIST|BIN|IN KEY $|PI"),
    ("red", -78.7, 15.15, "BEEP|INK|PAPER|FLASH|BRIGHT|OVER|INVERSE"),
    ("red", -103.7, 75.15, "DEF FN|FN|LINE|OPEN #|CLOSE #|MOVE|ERASE|POINT|CAT|FORMAT"),
]
# Over the digits, two lines, each word at its own x: the colours' names, and what the digit does with CAPS SHIFT.
COLOUR_WORDS = [("BLUE", -104.2), ("RED", -84.8), ("MAGENTA", -65.2), ("GREEN", -45.4), ("CYAN", -24.5), ("YELLOW", -4.1),
                ("WHITE", 15.2), ("BLACK", 76.8)]
EDIT_WORDS = [("EDIT", -103.9), ("CAPS LOCK", -85.0), ("TRUE VIDEO", -65.4), ("INV. VIDEO", -45.0), ("<", -24.5), ("v", -4.6),
              ("^", 15.4), (">", 35.4), ("GRAPHICS", 55.5), ("DELETE", 75.6)]
COLOURS_AT, EDITS_AT = 93.6, 90.1               # their baselines
CAPITALS = 1.95                                 # the words' capitals' height; the keys' smaller ones are the same
KEYWORDS = dict(zip("QWERTYUIOPASDFGHJKLZXCVBNM", (
    "PLOT DRAW REM RUN RAND RETURN IF INPUT POKE PRINT NEW SAVE DIM FOR GOTO GOSUB LOAD LIST LET COPY CLEAR CONT CLS BORDER "
    "NEXT PAUSE").split()))
SYMBOLS = dict(zip("1234567890QWERTYUIOPASDFGHJKLZXCVBNM", (
    "! @ # $ % & ' ( ) _ <= <> >= < > AND OR AT ; \" STOP NOT STEP TO THEN ↑ - + = : £ ? / * , .").split()))
# The block graphics on 1 to 8, a quarter each: which are white, from the top left (as printed, ink is the key's colour).
BLOCKS = {"1": "1011", "2": "0111", "3": "0011", "4": "1110", "5": "0101", "6": "1001", "7": "0001", "8": "1111"}

# The flash: four stripes from the plate's front edge to over its right fold; the first starts at x + slope * y.
FLASH = dict(x=78.95, slope=0.424, width=3.35)
SINCLAIR = (-106.2, 130.5, 82.6)                # the moulded name: its left end, its foot and its length
NAME = [("ZX", -106.1, -99.8), ("Spectrum", -97.9, -74.1)]      # printed under it: each word's ends
NAME_AT = (122.7, 4.1)                          # its baseline and its capitals' height

# The back's openings, (x0, x1, z0, z1), and the words over them, (x, z).
PORTS = dict(power=(87.1, 99.2, 5.4, 19.6), edge=(1.6, 77.6, 0.0, 12.9), mic=(-45.5, -33.4, 6.4, 18.0),
             ear=(-59.7, -47.9, 6.4, 18.0), tv=(-106.0, -93.2, 11.2, 24.8))
PORT_WORDS = [("9V DC", 94.5, 25.2), ("MIC", -38.5, 21.6), ("EAR", -54.0, 21.6), ("TV", -99.9, 26.3)]

# -- The television; its own x from its middle, y back from its front, z up from its foot --------------------------------

TV = dict(
    width=380.0, height=330.0,
    face=178.0, top=320.0, chamfer=35.0,        # the front face's half width and top; how far back the full size begins
    line=51.0,                                  # the red line between the tube's frame and the strip of controls
    mask=(174.0, 57.0, 307.0), opening=(155.0, 68.0, 294.5), sunk=2.5,       # half widths, and from z to z
    glass=(286.0, 214.0), recess=19.0, bulge=11.0, corner=26.0, barrel=5.0,  # the tube's face: size, depth, curve, outline
    cabinet=192.0, tail=232.0,                  # the wood's back; the tail's end (350 on the real one)
    lip=(170.0, 12.0, 13.0),                    # the ledge along its foot: half width, out, high
    knob=(-150.1, 28.0, 9.0, 9.0),              # x, z, radius, out
    keypad=(-4.8, 132.0, 17.3, 43.6), keys_x=(5.3, 15.5), keys_z=(33.0, 22.0), window=(78.0, 108.0), rocker=121.0,
)
STAND_HIGH = 44.0                               # the stand it's on
TV_AT = (0.0, 175.0, STAND_HIGH)                # its front's middle, in the computer's (x, y, z)

# -- The atlas ---------------------------------------------------------------------------------------------------------

ATLAS = 2048
TOP_WIDTH = 244.0                               # `top`: the plate and the hump from above, their ends unfolded
REGIONS = dict(top=(0, 0, 1920, 1166), tv=(0, 1178, 990, 860), back=(1000, 1178, 1040, 152), wood=(1000, 1340, 600, 420))
SWATCHES = {name: (1984, 32 + 64 * k) for k, name in enumerate(
    ("case", "slope", "front", "key", "dark", "frame", "mask", "tail", "metal", "knob", "foot", "base", "socket",
     "shelf"))}

COLOURS = dict(case="#302F2D", slope="#211F17", front="#26251F", plate="#1B1B1D", key="#4B636A", dark="#08080A", base="#2A2928",
               foot="#19191B", socket="#101012", metal="#8E8A80", frame="#7D7B75", mask="#2E2D2D", tail="#3C3A39",
               knob="#232324", wood="#745641", white="#E9EBEC", red="#D8352B", green="#4FC43A", blue="#1F8FD6",
               magenta="#C04BB4", cyan="#27A3DD", yellow="#E9B223", flash=("#DE3226", "#EDB820", "#46B02E", "#1390D4"),
               shelf=monitor_stand.COLOUR)

# -- The focused clip, which the video follows frame for frame -----------------------------------------------------------

FPS = 30
LENGTH = 390                                    # 13 s
SCREEN = (640, 480)                             # the picture: 320 x 240 of the Spectrum's pixels, each doubled
TYPE = dict(j=18, symbol_shift=(32, 56), p=(38, 48), enter=62)               # when each key goes down
CUT = dict(clear=66, pilot=(70, 98), header=(98, 104), name=104, pilot2=(114, 136), data=(136, 256), attributes=(238, 256),
           loaded=256, start=286, over=372, message=380)
PLAY = dict(start=284, right=((294, 316), (326, 348), (354, 368)), jumps=(300, 332))  # SPACE starts it, then P and SPACE


def arc(points):
    """The length along a section from its last point (its top) down to each of its points."""
    out, total = [(points[-1][0], 0.0)], 0.0
    for (a, u), (b, v) in zip(reversed(points[:-1]), reversed(points[1:])):
        total += math.hypot(a - b, u - v)
        out.append((a, total))
    return out
