"""The PC-88 card's measurements, shared by its model (pc88.py, pc88_devices.py), its print (pc88_print.py), its screens
(pc88_screens.py) and its video (pc88_video.py). Millimetres: x from the middle of the unit's front (left to right), y back from its
drives' fronts, z up from a line 6.2 over the table.

An NEC PC-8801mkII SR model 30 (1985) with its keyboard, and NEC's PC-KD852 colour display, as NEC's own advertisement shows them.

The unit and the keyboard come from eleven photographs whose cameras were solved together (medians 0.5 to 1.2 pixels): AKIBA PC Hotline!'s
front, sides, set and keyboard from above, and sellers' machines. The keys' 19.05 mm gives them their size: the unit comes out at
407 x 348 x 126 and the keyboard at 410 x 191, where NEC's specification has 406.5 x 345 x 127 and 412 x 195. The display is the PC-98
card's, measured there (pc98_layout.py): its regions and swatches keep their places in this card's atlas, so that pc98_devices.py and
pc98_print.py make it here too.
"""

import math

import pc98_layout as P

# ---- The unit --------------------------------------------------------------------------------------------------------
UNIT = dict(half=203.4, foot=-6.2, high=120.2, seam=30.2, back=348.4, join=28.6)     # join: the lid's edge over the base, along its sides
# The front's profile, from its foot up: a height, how far back its face stands there, how far in its sides are. Its grooves are over the
# lower bezel and under the hood are printed: cut, they break into dots in the grid.
FRONT = [(28.8, 20.0, 1.6), (30.4, 9.0, 1.2), (33.0, 1.2, 0.8), (52.6, 1.2, 0.8), (54.7, 0.0, 1.4), (109.6, 0.0, 1.4), (111.6, 1.3, 0.0), (115.8, 1.5, 0.0),
         (118.6, 3.4, 0.6), (120.2, 7.0, 2.2)]
CORNER = 5.0                                                     # the front's upright corners
BAND = (54.6, 109.6, 17.5)                                       # the grey band: its foot, its top, how far it goes round the sides
SKIRT = dict(face=14.8, half=200.8, high=28.0, corner=4.0)       # the part under the bezel, set back
SKIRT_PARTS = dict(reset=(-155.0, 4.0), flap=(-131.0, 30.0), socket=(89.0, 11.0), recess=(79.0, 131.0, -2.0, 20.0))
DRIVES = dict(x=(-190.0, -23.6), wide=155.0, foot=64.2, high=45.0)       # drive 2's left side, drive 1's
# In a drive's own frame, from its left side and up from its foot: its slot, the bevelled mouth round it, the hollows the lever and the
# fingers go into, its light, the arrow printed beside the lever.
DRIVE = dict(slot=(9.0, 148.0, 26.0, 29.4), mouth=(2.4, 153.0, 24.7, 31.6), lever=(30.0, 68.5, 9.0, 33.0), fingers=(68.5, 111.5, 8.6, 41.8),
             light=(126.4, 37.9, 2.7))
LEVER = dict(at=(35.0, 39.8), r=5.4, long=28.8, arm=(-4.6, 1.2), back=1.6, out=9.5)      # its hub's middle, its arm to the right, its thickness
POWER = (133.2, 156.2, 30.7, 52.6)
MODES = dict(names=("N-MODE", "N88V1-MODE", "N88V2-MODE"), top=99.4, pitch=2.1, count=7, x=(181.8, 176.0), lamp=5.4, right=201.6)
MODE_LAMP = (176.0, 181.4, 86.7, 1.5)                            # N88V2-MODE's: the first of its line, its height
LOUVRES = dict(top=81.2, pitch=2.04, count=7, left=130.8)
SIDE_FEET = dict(y=((61.0, 90.4), (278.4, 307.8)), z=((57.4, 115.0), (-2.4, 56.2)), out=7.0)     # on its right side, for standing it up
VENTS = dict(rows=((78.4, 107.6), (40.3, 70.1)), pitch=5.12, right=(171.0, 20), left=(130.0, 33))    # the first's y, how many
SCREWS = (46.4, 317.0, 51.0)
RIBS = dict(x=(-138.2, -69.1, 0.0, 69.1, 138.2), y=(54.0, 320.0))        # pressed into the lid
GRILLE = dict(x=(148.6, 179.8), y=63.8, rise=18.2, pitch=6.5, count=7)   # the lid's slanted slots over the loudspeaker

# ---- The display (pc98_layout.py has it): SHOWN of its size, so that the computer stays the larger ------------------------------------
SHOWN = 0.78
DISPLAY_AT = (0.0, 24.0)

# ---- The keyboard, in its own frame: x from its middle, y back along its deck from the front of its flat, z over the deck. It stands on
# its legs, as in both photographs that show it with the unit ------------------------------------------------------------------------------
U = 19.05
KEYBOARD = dict(half=204.9, front=-6.6, back=184.2, corner=9.0, crease=151.5, drop=0.125, under=(-16.4, -0.062), at=(0.0, -26.0), high=19.0, tilt=0.18)
KEY_TOP = 8.8
WELL_DEEP = 5.0
ROW = dict(f=137.7, d=109.6, q=90.0, a=71.0, z=52.1, s=32.9)     # the rows' middles
WELLS = [(-193.0, -151.6, 127.0, 146.6), (-140.6, 50.4, 127.0, 146.6), (62.4, 101.6, 127.0, 146.6), (115.8, 193.4, 127.0, 146.6),
         (-193.0, 101.8, 42.0, 119.2), (-145.4, 45.0, 22.4, 43.0), (115.8, 193.4, 22.4, 119.2)]
BADGE_AT = (126.8, 160.9)                                        # the foot of the line beside NEC, on the keyboard
CORD = dict(x=160.0, coil=(150.0, -118.0), turns=30, r=6.2, wire=2.6)

# ---- The disk ----------------------------------------------------------------------------------------------------------------------
DISK = dict(size=133.35, thick=1.7, inside=5.0, wait=50.0)

# ---- Colours: the plastics as they were new, after NEC's advertisements (the yellow in most photographs is age): white ivory, the
# drives' a little warmer, round them a grey band. The launcher's lights redden what faces the viewer, so those are greener --------------
OWN = dict(steel="#BFC0B0", steel_top="#BCB8A2", ivory="#DAE0B8", ivory_side="#D1CEB4", ivory_top="#C6C1A4", bezel="#E4F2C2", band="#A2AA80", band_side="#9A977F",
           skirt="#C8D3AA", drive="#E1EABD", drive_dark="#100F0C", hollow="#9C9C7E", ramp="#C7C59C", mouth="#45433A", lever="#DDE4BA", lever_top="#B8B392", gap="#4A483C", power="#E1EBC0", ink="#3A3530",
           lens="#3A1210", unlit="#35382C", red="#FF3A2C", green="#7CFF3A", board="#CFCAB2", board_side="#C8C5AA", board_front="#CFD3AE", well="#2B2925",
           lip="#E2EBC0", light="#BAB594", light_side="#8F8B76", light_front="#96977A", dark="#6A6754", dark_side="#484639", dark_front="#4D4F3C", pale="#E9E6DA", key_ink="#2E2C28",
           cord="#AFAD9C", socket="#17171A", metal="#8C8C82", back="#8E8B7C", disk="#1B1B1E", label="#F0EBDC", stripe="#8C2F2A", hub="#060608")
COLOURS = {**P.COLOURS, **OWN}

# ---- The atlas: a region shows a box in millimetres ------------------------------------------------------------------------------------
ATLAS = P.ATLAS
FRONT_BOX = (-203.5, 203.5, -6.3, 120.7)
KEYS_BOX = (-206.0, 206.0, -8.0, 188.0)
SIDE_BOX = (0.0, 349.0, -6.3, 120.7)
BACK_BOX = (-203.5, 203.5, -6.3, 120.7)
LID_BOX = (-203.5, 203.5, 0.0, 349.0)
DISK_BOX = (0.0, 133.35, 0.0, 133.35)
REGIONS = dict({name: P.REGIONS[name] for name in ("face", "display_top", "display_side", "display_back")},
               front=(4, 4, 1400, 437), keys=(4, 449, 1480, 704), right=(1412, 4, 620, 222), left=(1412, 230, 600, 211), lid=(1492, 449, 424, 362),
               disk=(1764, 1160, 280, 280), back=(792, 1634, 560, 174))
SWATCHES = {name: (30 + 48 * (k % 40), 1910 + 48 * (k // 40)) for k, name in enumerate(COLOURS)}     # the PC-98's keep their places

# ---- The screen: 640 x 200 in 8 of the SR's 512 colours, stretched over the tube ---------------------------------------------------------
GAME = ("Starhallow - The Sundered Crown (Europe)", "snes")      # a made-up game (tools/made-up-games)
GAME_PX = (640, 200)
PICTURE_PX = P.PICTURE_PX
SCREEN_PX = P.SCREEN_PX

# ---- The clip: frames at FPS (the video follows them). It starts and ends on the game being played ------------------------------------------
FPS = 30
LENGTH = 348                   # 11.6 s
OPENS = (68, 78)               # drive 1's lever turns up ...
DISK_OUT = (80, 92, 98)        # ... the disk comes out until; it's gone
OFF = 106                      # POWER
DISK_IN = (114, 121, 125, 144)                                   # the disk appears; waits; slides in until
SHUTS = (148, 158)
ON = 166
READS = ((170, 180), (206, 222), (262, 274))                     # drive 1's light flickers
BASIC, TYPES, TITLE, SPACE, PLAY = 178, (186, 202), 222, 258, 276        # N88-BASIC; the game's name typed at it until; the game's title; ...
MOVES = (("right", 288), ("up", 299), ("right", 310), ("space", 324), ("space", 24))      # the keys the game is played with


def presses():
    """When the clip presses each key: {name: [(down, up)]}."""
    out = {"space": [(SPACE, SPACE + 4)]}
    for name, f in MOVES:
        out.setdefault(name, []).append((f, f + 4))
    return out


def lift(x, y, z):
    """A point of the keyboard's own frame where the keyboard stands: tipped up about the front of its flat."""
    k, (cos, sin) = KEYBOARD, (math.cos(KEYBOARD["tilt"]), math.sin(KEYBOARD["tilt"]))
    return x + k["at"][0], k["at"][1] + (y - k["back"]) * cos - z * sin, UNIT["foot"] + k["high"] + y * sin + z * cos


KANA = P.KANA
SMALL = dict(zip("34567890E[Z],./", "ァゥェォャュョヲィ「ッ」、。・"))      # the kana Shift gives, at the right of some keys
SHIFTED = dict(zip("123456789-^¥;:,./_", "!\"#$%&'()= |+*<>? "))


def keys():
    """Every key: (name, legends, x0, x1, its first row, its last, whether it's a dark one)."""
    out = []

    def line(row, x, wide, names, dark):
        for name, legend in names:
            out.append((name, legend, x, x + wide, row, row, dark))
            x += wide
        return x

    def one(name, legend, x0, x1, row, last=None):
        out.append((name, legend, x0, x1, row, last or row, True))

    def letters(row, x, text):
        return line(row, x, U, [({"/": "slash"}.get(c, c.lower()), (c,)) for c in text], False)
    line("f", -192.2, U, [("stop", ("STOP",)), ("copy", ("COPY",))], True)
    line("f", -140.0, 37.95, [(f"f{k}", (f"f·{k}",)) for k in range(1, 6)], True)
    line("f", 63.2, 19.2, [("rollup", ("ROLL", "UP")), ("rolldown", ("ROLL", "DOWN"))], True)
    line("f", 116.6, U, [("up", ("↑",)), ("down", ("↓",)), ("left", ("←",)), ("right", ("→",))], True)
    one("esc", ("ESC",), -192.2, -168.4, "d")
    x = letters("d", -168.4, "1234567890-^¥")
    one("ins", ("INS", "DEL"), x, 101.2, "d")
    one("tab", ("TAB",), -192.2, -160.5, "q")
    x = letters("q", -160.5, "QWERTYUIOP@[")
    one("return", ("↵",), x, 101.2, "q", "a")
    line("a", -192.7, U, [("ctrl", ("CTRL",)), ("caps", ("CAPS",))], True)
    letters("a", -154.7, "ASDFGHJKL;:]")
    one("shift", ("SHIFT",), -192.2, -146.6, "z")
    x = letters("z", -146.6, "ZXCVBNM,./_")
    one("rshift", ("SHIFT",), x, 101.2, "z")
    line("s", -145.0, 18.9, [("kana", ("カナ",)), ("grph", ("GRPH",))], True)
    line("s", -107.2, 151.4, [("space", ())], False)
    for row, names in (("d", ("HOME", "HELP", "−", "/")), ("q", "789*"), ("a", "456+"), ("z", "123="), ("s", "0,.↵")):
        for k, legend in enumerate(names):
            words = ("HOME", "CLR") if legend == "HOME" else (legend,)
            line(row, 116.6 + U * k, U, [("n" + legend, words)], k == 3 or row == "d")
    return out


RETURN_STEP = 5.7                                                # RETURN's lower part starts this much further right than its upper part


def cap(key):
    """The box a key's top fills, seen from above."""
    name, _, x0, x1, row, last, _ = key
    inset = 2.2 if name == "space" else 3.1
    return x0 + inset, x1 - inset, ROW[last] - 7.0, ROW[row] + 7.6
