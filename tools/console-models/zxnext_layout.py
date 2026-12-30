"""The ZX Spectrum Next and the flat panel behind it: the measurements shared by zxnext_print.py (which draws their printing),
zxnext_screens.py and zxnext_video.py (the panel's picture) and zxnext.py (which builds them). Plain Python: Blender's Python
imports it too.

Millimetres. The computer: x from its middle (left to right), y back from its front lip, z up from under its back. No size of it is
published. It comes from eight of Time Extension's photographs of one machine (from above, both ends, the front and the back), their
cameras solved together from its keys' legends, grooves, stripes, buttons and sockets (medians 0.5 to 1.9 pixels of 1,920) and scaled
by its keys, 19.05 mm apart; its VGA socket's screws then come out 25.1 mm apart (24.99 by the standard) and its HDMI socket 15.1 wide.
The photographs are only measured.

The case: a top skin with a lip along its front and its left end, its right end curling down almost to the table; the lower part set in
under it. Six grooves carry the keyboard's rows across the top, and the four in the middle hold the coloured bars, straight, where the
end curls over. The keys are gloss blocks, each with a matt pad on it: a stadium cut flat at its back, standing up at its front.

The panel is a real one's shape, a black 5:4 IBM ThinkVision in Hackaday's article on the Next, without its name: its front from that
photograph (its picture taken as 17 inches: it comes out 405 wide, where IBM's manual for its 17-inch L170p has 399.8), its back and
foot, which the photograph hides, made plain. It stands at its real size on monitor_stand.py's plain stand, behind the computer.

One `print` texture (ATLAS square; REGIONS, (x, y, width, height) in pixels, and SWATCHES), and the glass's still.
"""

import math

import monitor_stand

# ---- The computer ----------------------------------------------------------------------------------------------------
LEFT, RIGHT, DEPTH = -166.0, 166.05, 147.2
TOP, SKIN = 28.0, 3.0                           # the top's height, and how thick its skin is
# The right end's curl: (x, how far below the top), to its lower edge.
CURL = [(140.9, 0.0), (146.4, 0.2), (150.4, 0.9), (154.9, 2.9), (159.1, 6.2), (162.4, 10.8), (164.5, 15.8), (165.7, 20.5), (166.05, 24.1)]
CORNER = 5.5                                    # the lip's front left corner's radius
CURL_CORNER = (8.6, 17.0)                       # the curl's front lower corner: how far back, how far up
WALL = dict(x=-161.6, y=7.0, r=5.0)             # the lower part's left and front faces, under the lip
# The lower part's height at its front and its back, and its rounding there: (above it, in from the left, back from the front).
UNDER = (4.7, 0.5)
UNDERCUT = [(0.0, 9.0, 5.5), (1.6, 3.6, 3.0), (4.2, 0.9, 1.2), (8.0, 0.0, 0.0)]
SEAM = dict(z=13.2, step=(-107.0, -7.0), up=17.7, back=3.6)     # between its two halves: it steps up round the joystick sockets

U = 19.05                                       # a key's pitch, both ways
KEYS_X, KEYS_Y = -158.4, 104.8                  # the keyboard's left edge and its back edge
ACROSS = 13.5                                   # keys across it
GROOVES = [KEYS_Y - U * k for k in range(6)]
BAR = dict(x=145.4, drop=17.6, width=3.2, out=0.35)             # a coloured bar: where it starts, how far down it ends
BARS = ["red", "yellow", "green", "blue"]       # in the second groove to the fifth, from the back

KEY = dict(gap=0.35, low=0.3, high=1.35, r=7.95, flat=5.0, centre=10.0, side=1.25, back=1.5, front=2.5, travel=1.2)

LIGHT = (94.4, 143.4, 2.15)                     # the power light, at the vents' right end: x, y, radius
VENTS = dict(x=(12.5, 89.3), count=20, y=143.4, width=2.1, down=2.8)
COVER = dict(x=(-10.1, 8.5), y=139.5, z=17.7, up=1.9)           # over the DIGITAL VIDEO DEBUG socket, standing a little proud
LOGO = dict(x=-157.2, y=131.8, width=70.4, name_y=126.2, name_width=41.6)       # their left ends and baselines

# The left end's buttons (y, colour) and slot, and the notches in its wall.
BUTTONS = dict(reset=113.5, drive=94.9, nmi=41.3)
BUTTON = dict(z=16.4, r=3.2, out=1.2)
SD = dict(y=(55.5, 81.2), z=13.4, h=2.8)
NOTCHES = [(101.6, 105.6), (27.2, 30.6)]

# The front's sockets (their middles) and the back's (seen from behind, so x falls to the right).
JOYSTICKS = dict(x=(-71.9, -31.0), z=14.5, size=(17.8, 9.2))
BACK = dict(power=(104.5, 16.2), door=(89.6, 12.9, 1.7, 13.9), hdmi=(-5.9, 12.0), usb=(-29.1, -42.1), usb_z=22.0, ear=(-26.8, 10.7),
            audio=(-41.8, 10.7), vga=(-68.5, 14.5), screws=(-55.9, -81.05), mouse=(-92.8, 14.9))


def curl(at, by="x"):
    """The curl's outline: how far below the top it is at an x, or its x at a height below the top."""
    table = CURL if by == "x" else [(d, x) for x, d in CURL[1:]]
    if at <= table[0][0]:
        return table[0][1]
    for (a, u), (b, v) in zip(table, table[1:]):
        if at <= b:
            return u + (v - u) * (at - a) / (b - a)
    return table[-1][1]


def _along():
    out = [0.0]
    for a, b in zip(CURL, CURL[1:]):
        out.append(out[-1] + math.dist(a, b))
    return out


ALONG = _along()                                # how far along the curl each of its points is
FLAT = CURL[0][0]
UNROLLED = FLAT + ALONG[-1]                     # the top's width with its end laid flat


def unrolled(x, z):
    """Where a point of the skin is across the top with its end laid flat: the grooves and the print follow the curl so."""
    drop = TOP - z
    if x <= FLAT or drop <= 0.0:
        return x
    for (_, a), (_, b), s, t in zip(CURL, CURL[1:], ALONG, ALONG[1:]):
        if drop <= b:
            return FLAT + s + (t - s) * (drop - a) / (b - a)
    return UNROLLED


def curl_at(s):
    """The point (x, z) s along the unrolled top past FLAT, and the way out of the skin there."""
    for k, (a, b) in enumerate(zip(ALONG, ALONG[1:])):
        if s <= b or k == len(ALONG) - 2:
            t = (s - a) / (b - a)
            (x0, d0), (x1, d1) = CURL[k], CURL[k + 1]
            way = math.hypot(x1 - x0, d1 - d0)
            return x0 + (x1 - x0) * t, TOP - d0 - (d1 - d0) * t, ((d1 - d0) / way, (x1 - x0) / way)


# ---- The keys --------------------------------------------------------------------------------------------------------
# Each row from the back: (name, width in keys). A letter's or a digit's name is its main character.
ROWS = [
    [("break", 1), ("edit", 1)] + [(c, 1) for c in "1234567890"] + [("delete", 1.5)],
    [("true", 1.25), ("inv", 1.25)] + [(c, 1) for c in "QWERTYUIOP"],
    [("caps", 1.5), ("graph", 1.25)] + [(c, 1) for c in "ASDFGHJKL"],
    [("shift", 2.25), ("extend", 1.25)] + [(c, 1) for c in "ZXCVBNM"] + [("up", 1), ("shift2", 2)],
    [("symbol", 1), (";", 1), ('"', 1), (",", 1), (".", 1), ("space", 4.5), ("left", 1), ("down", 1), ("right", 1),
     ("symbol2", 1)],
]
ENTER = dict(x=(12.5, 11.75), rows=(1, 2))      # an L: its left edge in each of its rows, in keys from the keyboard's


class Key:
    def __init__(self, name, x0, x1, row):
        self.name, self.x0, self.x1, self.row = name, x0, x1, row
        self.back = KEYS_Y - U * row            # its cell's back edge
        self.x, self.y = (x0 + x1) / 2, self.back - U / 2


def keyboard():
    """Every key but ENTER."""
    out = []
    for r, row in enumerate(ROWS):
        x = KEYS_X
        for name, w in row:
            out.append(Key(name, x, x + w * U, r))
            x += w * U
    return out


# The words over a letter's or digit's pad, those on it over its character, and the sign beside them.
OVER = dict(zip("1234567890QWERTYUIOPASDFGHJKLZXCVBNM", (
    "BLUE|DEF FN", "RED|FN", "MAGENTA|LINE", "GREEN|OPEN #", "CYAN|CLOSE #", "YELLOW|MOVE", "WHITE|ERASE", "|POINT", "|CAT", "BLACK|FORMAT",
    "SIN|ASN", "COS|ACS", "TAN|ATN", "INT|VERIFY", "RND|MERGE", "STR$|[", "CHR$|]", "CODE|IN", "PEEK|OUT", "TAB|(C)",
    "READ|~", "RESTR||", "DATA|\\", "SGN|{", "ABS|}", "SQR|CIRCLE", "VAL|VAL$", "LEN|SCRN$", "USR|ATTR",
    "LN|BEEP", "EXP|INK", "LPRINT|PAPER", "LLIST|FLASH", "BIN|BRIGHT", "INKEY$|OVER", "PI|INVERSE")))
ON = dict(zip("QWERTYUIOPASDFGHJKLZXCVBNM", (
    "PLOT", "DRAW", "REM", "RUN", "RAND", "RETURN|AND", "IF|OR", "INPUT|AT", "POKE", "PRINT",
    "NEW|STOP", "SAVE|NOT", "DIM|STEP", "FOR|TO", "GOTO|THEN", "GOSUB", "LOAD", "LIST", "LET",
    "COPY", "CLEAR", "CONT", "CLS", "BORDER", "NEXT", "PAUSE")))
BESIDE = dict(zip("1234567890QWERTHJKLZXCVB", (
    "!", "@", "#", "$", "%", "&", "'", "(", ")", "_", "<=", "<>", ">=", "<", ">", "^", "-", "+", "=", ":", "\u00a3", "?", "/", "*")))
# The block graphics on 1 to 8: which quarters are white, top left first.
BLOCKS = {"1": "0100", "2": "1000", "3": "1100", "4": "0001", "5": "0101", "6": "1001", "7": "1101", "8": "0000"}
WORDS = dict(zip(("break", "edit", "delete", "true", "inv", "caps", "graph", "shift", "extend", "shift2", "symbol", "symbol2"), (
    "BREAK", "EDIT", "DELETE", "TRUE|VIDEO", "INV|VIDEO", "CAPS|LOCK", "GRAPH", "CAPS SHIFT", "EXTEND|MODE", "CAPS SHIFT", "SYMBOL|SHIFT",
    "SYMBOL|SHIFT")))

# ---- The panel -------------------------------------------------------------------------------------------------------
# x from its middle, y back from its front, z up from what it stands on; its foot's size, and how far back its middle is.
PANEL = dict(half=202.5, low=78.0, high=419.5, r=6.0, thick=24.0, picture=(337.9, 270.3), middle=249.5, rim=6.0, recess=5.0,
             swell=(150.0, 118.0, 30.0), neck=(58.5, 28.0), foot=(120.0, 200.0, 12.0), foot_y=20.0)
STAND_HIGH = 44.0                               # the stand it's on
PANEL_AT = (0.0, 247.0, STAND_HIGH)             # the middle of its front, in the computer's (x, y, z)

# ---- Colours ---------------------------------------------------------------------------------------------------------
COLOURS = dict(case="#34363A", edge="#3C3E43", wall="#292A2E", groove="#1A1B1E", gap="#0C0C0E", block="#1D1E22", pad="#37393F", rise="#3E4147",
               legend="#E9EAEC", name="#E4452B", red="#D8142A", yellow="#EBD63C", green="#76BE44", blue="#3CBEF0", light="#FF4A24",
               glint="#5E6168", lip="#1C1D20",
               reset="#D42A3C", drive="#8CC35C", nmi="#EFDB55", dark="#0B0B0C", metal="#A9ABAE", frame="#3D4340", rim="#131314",
               panelback="#333638", stand="#1E1E20", mark="#8D8E92", shelf=monitor_stand.COLOUR)

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(top=(0, 0, 2040, 872), back=(0, 880, 2040, 180), front=(0, 1068, 2040, 172), left=(0, 1248, 904, 172),
               panel=(1136, 1248, 904, 764))
SWATCHES = {name: (40 + 56 * (k % 16), 1460 + 56 * (k // 16)) for k, name in enumerate(COLOURS)}

# ---- The screens -----------------------------------------------------------------------------------------------------
FRAME_PX = (320, 256)                           # the Next's whole picture: Layer 2's, or the 256 x 192 paper and its border
PAPER_AT = (32, 32)
DOT = 2                                         # a pixel of it on the glass
SCREEN_PX = (FRAME_PX[0] * DOT, FRAME_PX[1] * DOT)

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 330                                    # 11 s
BROWSER = 24                                    # ENTER on the menu's Browser
DOWNS = (42, 54)                                # down the list to the game
LOAD = 70                                       # ENTER again: the game's title
START = 104                                     # SPACE
PLAY = 112
CLIMB, DIVE = [(128, 146), (212, 236)], [(160, 188), (250, 262)]        # the up and down keys, held
FIRE = (124, 152, 194, 240, 268)                # SPACE again
FLIGHT = 13                                     # a rocket's frames to what it hits
RESET = 296                                     # the button on the left end
MENU = 306


def height(f):
    """How high the helicopter is at a frame, in pixels down the picture: it climbs and dives while its keys are held."""
    y = 118.0
    for spans, way in ((CLIMB, -2.3), (DIVE, 2.3)):
        for a, b in spans:
            for k in range(a, min(b + 8, max(a, round(f)))):
                y += way * min(1.0, (k - a + 1) / 6) * (1.0 if k < b else 1.0 - (k - b + 1) / 9)
    return y
