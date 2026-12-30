"""The MSX turbo R card's measurements, shared by msxturbor_print.py and msxturbor_screens.py (which draw it), msxturbor_computer.py and
msxturbor.py (which build it) and msxturbor_video.py. Plain Python: Blender's Python imports it too.

The machine is Panasonic's FS-A1GT (1991), the last MSX: a home computer in one piece, its keyboard in front, a black band across it
with the lights and the switches, and behind that the cartridge slots and, in its right end, the 3.5-inch drive. Its measurements come
from five photographs of FS-A1GTs whose cameras were solved together (msx.org's wiki: from above, from each end and from behind; Home
Computer Museum's from in front), its width and depth held to its manual's specification (425 x 292 x 89 mm); its roof then comes out
84 mm over its own foot, and its drive's slot 91 mm long for a 90 mm disk. Its keys stand 19.5 mm apart.

The display is Panasonic's TH-14G2, a 14-inch colour monitor with a tuner, which MSX Magazine (December 1990) names and pictures for the
turbo R. That picture, from in front, is the only one found: its front is measured from it, scaled by its 14-inch tube; its depth is an
ordinary 14-inch set's. It stands at its real size on monitor_stand.py's plain stand, which lifts its whole screen over the computer.

Millimetres: x from the middle, y back from the keyboard's front, z up from the machine's own foot (which stands FEET over the table).
The keyboard's deck has a frame of its own: x across, s up its slope, h off it.
"""

import math
import os
import re

import monitor_stand
from msx2_layout import inset  # noqa: F401  (msxturbor_computer.py takes it from here)

HERE = os.path.dirname(os.path.abspath(__file__))
FEET = 4.0

# ---- The deck and its keys -------------------------------------------------------------------------------------------

SLOPE = 0.14                                    # the deck's slope, in radians
LINE = 23.75                                    # its height at s = 0
DECK = dict(half=204.5, back=180.0, corner=17.0, foot=12.6)         # half its width, how far it runs under the band, its front corners, its lower edge
WELL, KEY_FOOT = 6.0, -2.9                      # how deep the keys' wells are, and where the keys' feet stand in them, off the deck
KEY_TOP, CURSOR_TOP = 8.2, 6.4                  # the keys' tops, off the deck

U = 19.51
MAIN, ROW = -188.6, 34.6                        # the main block's left edge and its lowest row's front edge
PAD, PAD_ROW = 111.0, 79.8                      # the number pad's
INSET = dict(foot=0.5, side=3.6, front=4.7, back=0.8)               # a key's foot in its place; its top in its foot
WELLS = [(-189.6, 105.2, 53.8, 133.4), (-145.8, 105.2, 33.4, 60.0), (-181.4, -48.6, 137.2, 153.8), (-44.4, 10.8, 137.2, 153.8),
         (15.2, 96.4, 137.2, 153.8), (110.2, 189.6, 79.0, 159.6)]   # (x0, x1, s0, s1): the main block's two, the function keys' three, the number pad's
CURSOR_WELL = dict(up=(133.4, 163.8, 24.0, 74.6), across=(110.4, 188.6, 33.9, 63.6))
BADGE = (-190.0, -147.4, 34.4, 52.6)            # the MSX VIEW badge, in the main well's corner
PANEL = (-189.6, 105.2, 159.4)                  # the line round the function keys' panel: its ends, its top


class Key:
    """A key: where it stands, in units from its block's left edge and up from its lowest row, and what its top says: the letter or
    word, the sign over it, its kana, the small kana over that, and the sign in a box."""

    def __init__(self, name, x, row, w=1.0, tall=1, tone="dark", sign="", kana="", small="", boxed="", pad=False):
        self.name, self.tone, self.sign, self.kana, self.small, self.boxed, self.pad = name, tone, sign, kana, small, boxed, pad
        left, foot = (PAD, PAD_ROW) if pad else (MAIN, ROW)
        self.box = (left + x * U, left + (x + w) * U, foot + row * U, foot + (row + tall) * U)

    def foot(self):
        i = INSET["foot"]
        x0, x1, s0, s1 = self.box
        return x0 + i, x1 - i, s0 + i, s1 - i

    def top(self):
        x0, x1, s0, s1 = self.box
        return x0 + INSET["side"], x1 - INSET["side"], s0 + INSET["front"], s1 - INSET["back"]


def _row(letters, x, row, signs=None, kana="", small=None, boxed=None):
    """Light keys side by side; signs, small and boxed: {letter: its sign}."""
    signs, small, boxed = signs or {}, small or {}, boxed or {}
    return [Key(c, x + k, row, tone="light", sign=signs.get(c, ""), kana=kana[k], small=small.get(c, ""), boxed=boxed.get(c, ""))
            for k, c in enumerate(letters)]


KEYS = (
    [Key("ESC", 0.0, 4), Key("BS", 14.0, 4), Key("TAB", 0.0, 3, 1.5), Key("CTRL", 0.0, 2, 1.75), Key("RETURN", 13.7, 2, 1.3, 2),
     Key("SHIFT", 0.0, 1, 2.25), Key("SHIFT", 13.25, 1, 1.75), Key("CAPS", 2.25, 0), Key("GRAPH", 3.25, 0), Key("取消", 4.25, 0),
     Key("SPACE", 5.25, 0, 5.0), Key("実行", 10.25, 0, 2.0), Key("かな", 12.25, 0), Key("PAUSE", 13.25, 0, 1.75, tone="house")]
    + _row("1234567890-^¥", 1.0, 4, dict(zip("123456789-^¥", "!\"#$%&'()=~¦")), "ぬふあうえおやゆよわほへー",
           dict(zip("3456789", "ぁぅぇぉゃゅょ")) | {"0": "を"}, dict(zip("1234567890-¥", "日月火水木金土百千万一円")))
    + _row("QWERTYUIOP@[", 1.5, 3, {"@": "`", "[": "{"}, "たていすかんなにらせ゛゜", {"E": "ぃ", "[": "「"},
           {"E": "┌", "R": "┬", "T": "┐", "Y": "年", "I": "│", "P": "π", "[": "○"})
    + _row("ASDFGHJKL;:]", 1.75, 2, {";": "+", ":": "*", "]": "}"}, "ちとしはきくまのりれけむ", {"]": "」"},
           {"S": "秒", "D": "├", "F": "┼", "G": "┤", "H": "時", "L": "中", ";": "♣", ":": "♥", "]": "●"})
    + _row("ZXCVBNM,./_", 2.25, 1, {",": "<", ".": ">", "/": "?", "_": "–"}, "つさそひこみもねるめろ", {"Z": "っ", ",": "、", ".": "。", "/": "・"},
           {"X": "╳", "C": "└", "V": "┴", "B": "┘", "M": "分", ",": "小", ".": "大", "/": "♠", "_": "♦"})
    + [Key(c, k, row, pad=True) for row, letters in enumerate(("0.,+", "123-", "456*", "789/")) for k, c in enumerate(letters)]
)
STEP = (13.5, 13.75)                            # the low step beside RETURN's upper half, in units

# The function keys: bars whose tops fold along a ridge: (left, right, legend, the kanji after it).
F_STEP = 25.82
FUNCTION = ([(-179.8 + F_STEP * k, legend, "") for k, legend in enumerate(("F6 / F1", "F7 / F2", "F8 / F3", "F9 / F4", "F10 / F5"))]
            + [(-42.9 + F_STEP * k, legend, "") for k, legend in enumerate(("STOP", "CLS/HOME"))]
            + [(16.9 + F_STEP * k, legend, kanji) for k, (legend, kanji) in enumerate((("SELECT", ""), ("INS", "増加"), ("DEL", "減少")))])
F_PROFILE = [(137.9, -2.0), (138.9, 3.7), (140.0, 4.7), (148.4, 7.7), (151.4, 5.0), (152.8, -2.0)]      # their side outline, (s, h)

# The cursor keys: four plates round a point, each an (x, s) outline; the words between them and the arrows' tips.
CURSOR = dict(
    up=[(135.2, 72.0), (135.2, 60.2), (145.6, 49.7), (150.8, 49.7), (161.7, 60.2), (161.7, 72.0)],
    down=[(161.0, 26.2), (161.0, 37.4), (150.8, 47.6), (145.6, 47.6), (134.6, 37.4), (134.6, 26.2)],
    left=[(112.2, 35.8), (133.6, 35.8), (133.6, 38.2), (144.6, 48.6), (133.8, 59.4), (133.8, 61.7), (112.2, 61.7)],
    right=[(184.6, 61.7), (163.2, 61.7), (163.2, 59.4), (151.8, 48.6), (162.4, 38.2), (162.4, 35.8), (184.6, 35.8)])
CURSOR_MARKS = dict(up=((149.0, 67.0), (148.4, 54.4), "前候補群"), down=((148.2, 29.0), (148.2, 41.2), "次候補群"),
                    left=((114.6, 48.4), (131.0, 47.7), "文節縮"), right=((182.6, 48.4), (165.8, 48.0), "文節伸"))

# ---- The band, the roof and the back ---------------------------------------------------------------------------------

HALF = 212.5                                    # half its width, at the band
# The band's side outline: the grey flank under it down to its foot; the black face, turning over to the roof; the roof; the lip behind
# it, down to the back's top; and the foot's back edge. (y, z).
FLANK = [(152.5, 0.0), (155.6, 9.0), (161.8, 27.5), (167.9, 45.6), (171.7, 55.3)]
FACE = [(172.0, 55.5), (177.0, 66.8), (181.0, 76.0), (182.7, 79.3), (185.3, 82.2), (188.3, 83.7), (191.0, 84.2)]
ROOF = [(191.0, 84.2), (200.0, 84.4), (208.8, 84.2)]
LIP = [(208.8, 84.2), (212.2, 83.2), (214.6, 80.6), (218.4, 74.6)]
BEHIND = (221.5, 0.0)
# How far its top droops towards its ends, and how far its face goes back there: (x, droop, back).
ENDS = [(0.0, 0.0, 0.0), (45.0, 0.2, 0.0), (90.0, 0.7, 0.0), (125.0, 1.1, 0.0), (150.0, 1.6, 0.0), (170.0, 2.2, 0.0), (184.0, 2.9, 0.0),
        (195.0, 3.8, 0.0), (202.0, 4.6, 0.0), (207.0, 5.3, 0.1), (210.2, 6.2, 0.6), (211.9, 7.6, 1.5), (212.5, 9.2, 2.8)]
DROOP_FROM = 58.0                               # below this height nothing droops
FACE_SLOPE = math.atan2(78.0 - 55.9, 181.9 - 172.1)                 # the black face's

BACK_TOP = [(214.0, 75.8), (222.0, 74.9), (264.4, 70.4), (282.6, 68.6), (285.0, 67.6), (286.0, 64.6)]              # the back's top, (y, z), over its rear edge
BACK_FOOT, BACK_DEEP = 17.5, 289.0
SHOULDER = dict(left=[(-211.0, 0.0), (-208.0, 40.0), (-206.0, 47.5), (-202.8, 51.6), (-198.0, 53.6)],
                right=[(212.0, 0.0), (209.8, 44.0), (208.6, 46.6), (205.0, 47.6), (203.2, 49.4), (201.4, 52.2), (197.4, 53.6)])
#                                                 its ends, (x, height over the foot where the top is 54.6 up); the right one has the drive's ledge
TEETH = dict(count=24, step=15.2, width=4.7, y=(264.4, 282.0), floor=64.0, foot=52.0)               # the grooves over its rear edge
TRAY = dict(y=280.0, half=205.0, front=8.0, front_half=198.0, foot=6.0, level=120.0)                # the dark tray under it all
PORTS = dict(x=(13.0, 189.0), z=(4.5, 41.0), out=292.0)             # the sockets' housing on the back
SLOT_2 = dict(x=(-113.0, 8.0), z=(5.0, 30.0), out=291.0)            # the second cartridge slot
LID = dict(x=(-109.2, 15.6), y=(233.8, 263.8), notch=(-56.8, -35.8, 224.4))                         # the first one's, in the top

DRIVE = dict(y=(178.4, 269.4), z=(49.8, 56.4))                      # the drive's slot in the right end
EJECT = dict(y=(250.4, 264.6), z=(39.8, 45.8), out=2.0)
POWER = dict(y=(174.6, 185.2), z=(14.2, 25.6), out=1.4)             # the power switch, in the left end

# On the band's face, b up it from its foot: the slider that sets the autofire's rate (off at its left end), RESET, the lights.
RATE = dict(slot=(-113.4, -41.6, 6.2, 14.6), x=(-112.6, -66.6), b=(7.0, 13.9), travel=24.0, grip=15.0)
RESET = dict(x=(-5.2, -1.0), b=(10.0, 24.4), out=1.6)
LIGHTS = dict(first=89.4, step=16.3, b=19.1, size=(2.2, 2.5), names=("power", "caps", "kana", "pause", "r800", "fdd"))

# ---- The display and the disk ----------------------------------------------------------------------------------------

SET = dict(half=168.5, tall=307.0, cut=(13.0, 16.0), deep=64.0, foot=15.0, chin=38.0,
           opening=dict(half=139.0, z=(52.0, 266.0), r=9.0), tube=dict(size=(268.0, 201.0), r=17.0, swell=3.5, deep=15.0, z=159.0),
           glass=dict(size=(278.0, 211.0), bulge=9.0),
           case=[(62.0, 162.0, 8.0, 299.0), (150.0, 148.0, 12.0, 284.0), (330.0, 104.0, 40.0, 214.0)])      # (y, half, foot, top)
SET_AT, STAND_HIGH = (0.0, 311.0), 74.0         # the middle of its front in the set, and the height of the stand it's on

DISK = dict(size=(90.0, 94.0), thickness=3.3)
SEAT = (HALF - DISK["size"][1] / 2 - 4.0, sum(DRIVE["y"]) / 2, sum(DRIVE["z"]) / 2 + 0.6)           # its middle, in the drive

# ---- Places ----------------------------------------------------------------------------------------------------------


def on_table(s, h):
    """A point of the deck's slope as (y, z)."""
    return s * math.cos(SLOPE) - h * math.sin(SLOPE), LINE + s * math.sin(SLOPE) + h * math.cos(SLOPE)


def up_deck(y, z):
    """How far up the deck's slope a point stands."""
    return y * math.cos(SLOPE) + (z - LINE) * math.sin(SLOPE)


def lengths(line):
    """How far along a line of points each stands."""
    out = [0.0]
    for (y0, z0), (y1, z1) in zip(line, line[1:]):
        out.append(out[-1] + math.hypot(y1 - y0, z1 - z0))
    return out


FACE_LONG = lengths(FACE)[-1]


def end(x):
    """How far the band's top droops at x, and how far its face goes back."""
    x = abs(x)
    for (x0, d0, b0), (x1, d1, b1) in zip(ENDS, ENDS[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            return d0 + (d1 - d0) * t, b0 + (b1 - b0) * t
    return ENDS[-1][1:]


def back_top(y):
    for (y0, z0), (y1, z1) in zip(BACK_TOP, BACK_TOP[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return BACK_TOP[-1][1]


def outlines(name):
    """A word's loops, [(x, down)], 10 high from its own top left corner: MSX from msx_lettering.svg, Panasonic from
    threedo_lettering.svg, both from public domain logos."""
    source = "msx_lettering.svg" if name == "msx" else "threedo_lettering.svg"
    with open(os.path.join(HERE, source), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z") if loop.strip()]
    xs, ys = [x for loop in loops for x, _ in loop], [y for loop in loops for _, y in loop]
    k = 10 / (max(ys) - min(ys))
    return [[((x - min(xs)) * k, (y - min(ys)) * k) for x, y in loop] for loop in loops]


# A1 GT, drawn after the photograph of the band, (x, b): the first loop of each letter its outline, a second its counter.
A1 = [[(-203.0, 4.9), (-202.0, 5.2), (-199.3, 9.2), (-195.4, 9.2), (-195.5, 6.9), (-192.95, 9.85), (-193.0, 16.95), (-198.9, 10.0),
       (-200.4, 10.0), (-201.0, 9.2), (-199.6, 9.2)], [(-198.1, 10.0), (-195.3, 10.0), (-195.2, 13.4)],
      [(-188.9, 16.95), (-188.95, 9.4), (-191.4, 6.9), (-191.4, 13.0), (-192.3, 13.0)]]
GT = [[(-184.9, 17.4), (-179.8, 21.1), (-159.4, 21.1), (-162.2, 18.0), (-178.8, 18.0), (-181.2, 16.2), (-181.2, 9.6), (-166.4, 9.6),
       (-164.3, 11.3), (-164.3, 12.3), (-174.8, 12.3), (-172.3, 15.4), (-160.5, 15.4), (-160.5, 9.5), (-164.4, 6.6), (-185.0, 6.6)],
      [(-157.6, 21.2), (-133.8, 21.2), (-136.2, 18.2), (-145.1, 18.2), (-145.1, 6.7), (-149.5, 6.7), (-149.5, 18.2), (-160.3, 18.2)]]

# ---- The printing ----------------------------------------------------------------------------------------------------

# The case's grey and the keys' two tones as in Panasonic's flyer and the photograph with a white table in it, not the yellow of old keys.
COLOURS = dict(case="#666C71", side="#62686D", edge="#474C50", flank="#5E646A", roof="#6E7378", house="#596067", light="#C9C9BE", light_side="#A1A196",
               dark="#9E9F98", dark_side="#7A7B75", well="#1C1E21", groove="#33383D", tray="#33383C", band="#17191B", knob="#1E2022",
               ink="#36405C", violet="#8482D6", label="#A5A3E6", gold="#B09764", name="#B3A06A", teal="#42BDB9", cream="#E4E1CC",
               slate="#5A5F78", navy="#1D2130", mark="#2B3036", lit_red="#FF2E1C", off_red="#4A1512", metal="#B9BBBC", disk="#2A3F8C", rim="#1F2F69",
               shutter="#AEB1B3", set="#26282A", set_dark="#17181A", red_line="#A33A30", black="#101113", shelf=monitor_stand.COLOUR)
ATLAS = 2048
REGIONS = dict(deck=(4, 4, 2040, 862), band=(4, 872, 2040, 180), top=(4, 1058, 2040, 392), right=(4, 1456, 993, 289),
               left=(1003, 1456, 993, 289), back=(4, 1751, 1000, 166), disk_top=(1010, 1751, 270, 282), disk_bottom=(1286, 1751, 270, 282),
               chin=(4, 1923, 700, 80), rear=(1562, 1751, 220, 220))
SPAN = dict(deck=(-206.0, 206.0, -1.0, 173.0), band=(-213.5, 213.5, 0.0, 37.5), top=(-213.5, 213.5, 209.0, 291.0), end=(0.0, 292.0, 0.0, 85.0),
            back=(-213.0, 213.0, 0.0, 70.0), chin=(-SET["half"], SET["half"], 0.0, SET["chin"]), rear=(-104.0, 104.0, 40.0, 214.0))
SWATCHES = {name: (1812 + 40 * (k % 6), 1768 + 40 * (k // 6)) for k, name in enumerate(COLOURS)}
VIDEO_PX = (276, 232)                           # the glass: the 256 x 212 picture in its border, on a 4:3 tube
PICTURE_AT = (10, 10)

# ---- The focused clip, in frames at FPS ------------------------------------------------------------------------------

FPS = 30
LENGTH = 440                                    # 14.7 s
START = 14                                      # the space bar starts the game, on the glass from PLAY to GAME_OFF
PLAY, GAME_OFF = 22, 242
RATE_UP, RATE_DOWN = (94, 104), (206, 214)      # the autofire slider, up to fast and back
HOLD = (112, 200)                               # the space bar held, the autofire firing
FIRE = (40, 62, 82) + tuple(range(115, 199, 7))
STEER = dict(up=((30, 44), (124, 142), (186, 200)), down=((70, 88), (152, 172)), right=((46, 64), (108, 128), (176, 190)),
             left=((78, 94), (138, 166)))
EJECT_AT = 246                                  # the eject button; the disk comes out, is pulled clear and goes
DISK_OUT = (249, 255, 264, 278, 288)
DISK_IN = (296, 306, 312, 328)                  # the disk again: it appears; hangs; slides in; is in
RESET_AT = 336                                  # RESET; the glass dark from DARK, the title's picture read from the disk from PICTURE
DARK, PICTURE, TITLE = 339, 368, 408
READING = ((350, 364), (368, 412))              # FDD IN USE
