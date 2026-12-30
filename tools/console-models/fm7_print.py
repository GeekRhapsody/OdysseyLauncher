"""The Fujitsu FM-7 card's printing, for the console theme's model (fm7.py). fm7_layout.py has the measurements and where each part is in the
atlas.

Writes two images into a folder:
- fm7_print.png: the computer from above (its badge, the louvres, the power switch's plate, the grooves and the dark gaps round its keys,
  every legend with its kana), what's on the fronts of its keys, its side, front and back; the display's front; the recorder's top; the
  cassette's label (a made-up game's); swatches. The badge is drawn here after a photograph's measurements, letter by letter; the keys'
  legends are in Windows' Arial and Yu Gothic, which are close to theirs.
- fm7_screen.png: the glass with BASIC waiting, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow):

    python tools/console-models/fm7_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fm7_layout as L  # noqa: E402
import fm7_screens as screens  # noqa: E402
import commodore_64_print as c64_print  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from retro_pc_print import rgb  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
SANS, BOLD, KANA = "arial.ttf", "arialbd.ttf", "YuGothB.ttc"

# What's on each light key: the kana, then what SHIFT gives, then the small or second kana at its top right.
LEGENDS = {"1": "ヌ!", "2": "フ\"", "3": "ア#ァ", "4": "ウ$ゥ", "5": "エ%ェ", "6": "オ&ォ", "7": "ヤ'ャ", "8": "ユ(ュ", "9": "ヨ)ョ", "0": "ワ ヲ", "-": "ホ=",
           "^": "ヘ¯", "YEN": "ー|", "Q": "タ", "W": "テ", "E": "イ ィ", "R": "ス", "T": "カ", "Y": "ン", "U": "ナ", "I": "ニ", "O": "ラ", "P": "セ",
           "@": "゛`", "[": "゜{「", "A": "チ", "S": "ト", "D": "シ", "F": "ハ", "G": "キ", "H": "ク", "J": "マ", "K": "ノ", "L": "リ", ";": "レ+",
           ":": "ケ*", "]": "ム}」", "Z": "ツ ッ", "X": "サ", "C": "ソ", "V": "ヒ", "B": "コ", "N": "ミ", "M": "モ", ",": "ネ<、", ".": "ル>。",
           "/": "メ?・", "_": "ロ\""}
WORDS = {"KANA": ("カナ", 4.2), "BREAK": ("BREAK", 3.1), "GRAPH": ("GRAPH", 3.7), "SHIFT": ("SHIFT", 3.7), "HOME": ("HOME", 3.4), "space": ("", 1.0)}
# On the fronts: a word, or shapes in a square from (0, 0) to (1, 1), y up.
KANJI = dict(zip("1234567890", "市区町村年月日時分秒"), YEN="円", Q="人", W="〒", I="♠", O="♥", J="♦", K="♣")
FULL = [(0, 0), (1, 0), (1, 1), (0, 1)]
BLOCKS = {"-": (0.55, 1), "^": (0.45, 1), "P": (0.75, 1), "@": (0.35, 1), "L": (0.9, 1), ";": (0.4, 1), "Z": (1, 0.12), "X": (1, 0.24), "C": (1, 0.36), "V": (1, 0.48),
          "B": (1, 0.6), "N": (1, 0.72), "M": (1, 0.86), ",": (1, 1), ".": (0.14, 1), "/": (0.24, 1), ":": (1, 0.16)}
WEDGES = {"E": [(0, 0), (1, 0), (1, 1)], "R": [(0, 0), (1, 0), (0, 1)], "D": [(0, 1), (1, 1), (1, 0)], "F": [(0, 1), (1, 1), (0, 0)]}
LINES = {"A": [[(0, 0.5), (1, 0.5)]], "S": [[(0.5, 0), (0.5, 1)]], "U": [[(0, 0), (1, 1)], [(0, 1), (1, 0)]], "_": [[(0, 0.35), (1, 0.35)], [(0, 0.65), (1, 0.65)]]}
ARCS = {"T": (90, 180, 1, 0), "Y": (0, 90, 0, 0), "G": (180, 270, 1, 1), "H": (270, 360, 0, 1)}          # from, to, and the circle's middle


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions; on() stands a point of the deck (x, b up its slope, h off it) in the plan."""

    def __init__(self, region, x0, x1, y0, y1, ground):
        super().__init__(L.REGIONS[region], x0, x1, y0, y1, ground)

    @staticmethod
    def on(x, b, h=0.0):
        return L.place(x, b, h)[:2]

    def stroke(self, points, colour, width):
        self.line([self.at(*p) for p in points], colour, width)

    def frame(self, x0, x1, y0, y1, colour, width, r=0.0):
        (ax, ay), (bx, by) = self.at(x0, y1), self.at(x1, y0)
        self.rect_(ax, ay, bx, by, None, r=r, outline=colour, width=width)


# ---- The badge -------------------------------------------------------------------------------------------------------
# Each letter's shapes in a photograph's own small units, right and down from its top left: bars (x0, x1, y0, y1) and rings (the middle, the
# outer radii, the inner ones, from and to in degrees clockwise from the right).
LETTERS = {
    "F": ([(8, 136, 0, 14), (118, 136, 0, 32), (20, 58, 0, 84), (0, 66, 70, 84), (56, 96, 34, 47), (82, 96, 26, 56)], []),
    "U": ([(0, 54, 0, 14), (80, 132, 0, 14), (12, 48, 0, 46), (94, 114, 0, 46)], [((63, 44), (51, 44), (24, 28), 0, 180)]),
    "J": ([(38, 108, 0, 14), (56, 92, 0, 50), (0, 30, 44, 60)], [((46, 48), (46, 40), (14, 24), 0, 180)]),
    "I": ([(0, 57, 0, 14), (11, 46, 0, 84), (0, 57, 70, 84)], []),
    "T": ([(0, 133, 0, 14), (0, 16, 0, 32), (117, 133, 0, 32), (48, 85, 0, 84), (28, 105, 70, 84)], []),
    "S": ([(98, 114, 0, 30), (6, 22, 56, 88)], [((58, 25), (54, 27), (24, 10), 90, 340), ((66, 61), (60, 27), (28, 10), 270, 520), ]),
    "M": ([(10, 66, 0, 14), (110, 174, 0, 14), (28, 46, 0, 92), (124, 160, 0, 92), (0, 62, 78, 92), (106, 174, 78, 92)], []),
    "C": ([(102, 121, 2, 36)], [((62, 46), (62, 48), (26, 32), 38, 330)]),
    "R": ([(0, 80, 0, 14), (14, 50, 0, 92), (0, 64, 78, 92), (46, 82, 40, 52), (108, 136, 78, 92)], [((80, 26), (44, 26), (18, 14), 270, 450)]),
    "O": ([], [((70, 46), (70, 48), (32, 34), 0, 360)]),
}
STROKES = {"M": [(30, 0), (66, 0), (100, 62), (86, 92)], "M2": [(110, 0), (128, 0), (96, 92), (82, 92)], "R": [(62, 50), (92, 46), (118, 80), (128, 92), (96, 92)]}
PLACED = [("F", 62, 93), ("U", 215, 93), ("J", 352, 93), ("I", 478, 93), ("T", 555, 93), ("S", 706, 93), ("U", 850, 93), ("M", 298, 198), ("I", 490, 201),
          ("C", 562, 198), ("R", 696, 198), ("O", 845, 198)]


def seven():
    """The 7's outline, in the badge's units from its box's top left."""
    def bend(p, q, r, n=12):
        return [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(p, q, r)) for t in (k / n for k in range(n + 1))]
    return [(34, 18), (290, 18), (290, 50)] + bend((290, 50), (208, 96), (206, 192)) + [(124, 192)] + bend((124, 192), (128, 104), (200, 52)) + [(80, 52), (80, 76), (34, 76)]


def badge(view):
    """FUJITSU over MICRO, and the 7 in its box."""
    left, foot = L.BADGE
    kx, ky = 78.7 / 1290.0, 16.8 / 204.0
    at = lambda px, py: (left + (px - 62) * kx, foot + (302 - py) * ky)  # noqa: E731
    ink = C["badge"]
    for name, px, py in PLACED:
        bars, rings = LETTERS[name]
        for x0, x1, y0, y1 in bars:
            view.poly([at(px + x, py + y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], ink)
        for (cx, cy), (rx, ry), (ix, iy), a0, a1 in rings:
            n = max(6, (a1 - a0) // 10)
            turn = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
            outer = [(px + cx + rx * math.cos(a), py + cy + ry * math.sin(a)) for a in turn]
            inner = [(px + cx + ix * math.cos(a), py + cy + iy * math.sin(a)) for a in reversed(turn)]
            view.poly([at(*p) for p in outer + inner], ink)
        for key in (name, name + "2"):
            if key in STROKES:
                view.poly([at(px + x, py + y) for x, y in STROKES[key]], ink)
    x, y = 1020, 98
    view.poly([at(x + a, y + b) for a, b in seven()], ink)
    (x0, y1), (x1, y0) = at(x, y), at(x + 332, y + 204)
    view.frame(x0, x1, y0, y1, tone(1.35, ink), 0.4)


# ---- The computer from above -----------------------------------------------------------------------------------------

def arrow(view, x, y, turn, colour, long=4.2):
    """A thin arrow pointing right, turned."""
    a = math.radians(turn)
    at = lambda p, q: (x + p * math.cos(a) - q * math.sin(a), y + p * math.sin(a) + q * math.cos(a))  # noqa: E731
    view.stroke([at(-long, 0), at(long, 0)], colour, 0.42)
    view.stroke([at(long - 1.9, 1.3), at(long, 0), at(long - 1.9, -1.3)], colour, 0.42)


def hollow_arrow(view, x, y, points, colour):
    view.stroke([(x + a, y + b) for a, b in points + points[:1]], colour, 0.42)


RETURN_ARROW = [(2.6, 5.6), (4.0, 5.6), (4.0, -2.4), (-1.6, -2.4), (-1.6, -1.0), (-4.6, -3.2), (-1.6, -5.4), (-1.6, -4.0), (2.6, -4.0), (2.6, -3.4)]
BACK_ARROW = [(5.0, 0.8), (-2.2, 0.8), (-2.2, 2.0), (-5.0, 0.0), (-2.2, -2.0), (-2.2, -0.8), (5.0, -0.8)]


def legend(view, key):
    b, high, ink = L.ROWS_B[key.row], L.TOPS_H[key.row], C["ink"]
    x = key.raised if key.raised is not None else (key.x0 + key.x1) / 2

    def words(text, size, dx, db, font=SANS):
        view.words(text, size, x + dx, view.on(x, b + 0.5 + db, high)[1], ink, font=font)
    y = view.on(x, b + 0.5, high)[1]
    if key.name in ("up", "down", "left", "right"):
        arrow(view, x, y, dict(up=90, down=270, left=180, right=0)[key.name], ink)
    elif key.name == "BS":
        hollow_arrow(view, x, y, BACK_ARROW, ink)
    elif key.pad:
        words(key.name, 8.4 if key.name.isdigit() else 9.0, 0.0, 0.0 if key.name != "*" else -1.4, SANS if key.light else BOLD)
    elif not key.light:
        text, size = WORDS.get(key.name, (key.name, 3.7))
        words(text, size, 0.0, 0.0, KANA if key.name == "KANA" else BOLD)
    else:
        signs = LEGENDS[key.name].ljust(3)
        letter = key.name.isalpha() and key.name != "YEN"
        words({"YEN": "¥", "_": "–"}.get(key.name, key.name), 5.2, -3.4, (-0.6 if letter else -0.9) if key.name != "_" else 3.0)
        words(signs[0], 4.7, 2.8, -3.0, KANA)
        words(signs[1], 4.3, -1.6 if key.name != "_" else -5.0, 4.4 if signs[1] not in "*`\"'" else 3.2)
        words(signs[2], 3.9 if signs[2] in "ァゥェォャュョィッ" else 4.4, 3.4, 2.4, KANA)


def key_tops(view):
    """Each key's top, a little lighter in the middle than a flat tone, and its legend; its step round it."""
    k = L.KEY
    for key in L.keyboard():
        b, high = L.ROWS_B[key.row], L.TOPS_H[key.row]
        fill = C["key"] if key.light else C["dark"]
        view.fill(key.x0, key.x1, view.on(0, b - L.U / 2)[1], view.on(0, b + L.U / 2)[1], fill)
        middle = key.raised if key.raised is not None else (key.x0 + key.x1) / 2
        half = (k["raised"] if key.raised is not None else key.x1 - key.x0 - L.U + k["top"]) / 2
        if key.raised is not None:                              # a thin shadow round the raised part, printed on its step
            view.fill(middle - half - 2.6, middle + half + 2.6, view.on(0, b - 8.4, high)[1], view.on(0, b + 8.8, high)[1], tone(0.82, fill), r=1.6)
        view.fill(middle - half, middle + half, view.on(0, b - k["deep"] / 2 + 0.5, high)[1], view.on(0, b + k["deep"] / 2 + 0.5, high)[1], tone(1.05, fill), r=1.6)
        legend(view, key)
    x0, x1, x2 = L.RETURN["x"]
    b0, b1 = L.ROWS_B[2] - L.U / 2, L.ROWS_B[3] + L.U / 2
    a, c = L.RETURN["raised"]
    view.fill(x0, x2, view.on(0, b0)[1], view.on(0, b1)[1], C["dark"])
    view.fill(a, c, view.on(0, b0 + 3.8, 8.9)[1], view.on(0, b1 - 3.4, 8.9)[1], tone(1.05, C["dark"]), r=1.6)
    hollow_arrow(view, (a + c) / 2, view.on(0, (b0 + b1) / 2 - 1.5, 8.9)[1], RETURN_ARROW, C["ink"])
    x0, x1 = L.PAD_RETURN["x"]
    c, d = L.PAD_RETURN["raised"]
    view.fill(x0, x1, view.on(0, L.ROWS_B[0] - L.U / 2)[1], view.on(0, L.ROWS_B[1] + L.U / 2)[1], C["dark"])
    view.fill(x0 + 2.7, x1 - 2.7, view.on(0, c + 2.0, 8.6)[1], view.on(0, d - 1.6, 8.6)[1], tone(1.05, C["dark"]), r=1.6)
    hollow_arrow(view, (x0 + x1) / 2, view.on(0, (c + d) / 2, 8.6)[1], RETURN_ARROW, C["ink"])


def deck(view):
    """The keys' deck: the groove round it, the one across it, and its lights' plates."""
    f, half = L.FRAME, L.FRAME["half"]
    y0, y1 = view.on(0, f["front"])[1], view.on(0, f["back"] + 12.0)[1]
    view.frame(-half - 0.6, half + 0.6, y0 - 0.6, y1, tone(1.03, C["case"]), 0.6, r=f["r"])
    view.frame(-half, half, y0, y1, C["split"], 0.7, r=f["r"])
    y = view.on(0, f["line"])[1]
    view.stroke([(-half + 0.6, y), (half - 0.6, y)], C["split"], 0.8)
    for x, b, way in L.LEDS:                                    # each plate runs on under the nearest keys
        a, c = sorted((x - way * 6.2, x + way * 16.0))
        y0, y1 = view.on(0, b - 6.0)[1], view.on(0, b + 6.0)[1]
        view.fill(a, c, y0, y1, tone(1.02, C["case"]), r=3.0)
        view.frame(a, c, y0, y1, tone(0.9, C["case"]), 0.5, r=3.0)
        view.disc(*view.on(x, b), 3.0, tone(0.86, C["case"]))


def cover(view):
    """The cream cover: its louvres, the smooth block round the switch's window, the plate in it, and the badge."""
    s, w = L.SLOTS, L.SWITCH
    half = L.COVER_HALF[0]
    view.fill(-half, half, 171.0, 274.5, C["cream"])
    a, b = w["block"]
    view.fill(-L.COVER_HALF[2], L.COVER_HALF[2], 222.9, 224.6, C["slot"])
    for k in range(s["count"]):
        y = s["first"] + s["pitch"] * k
        for x0, x1 in ((-s["end"], a - 1.6), (b + 1.6, s["end"])):
            view.fill(x0, x1, y - s["wide"] / 2, y + s["wide"] / 2, C["slot"])
            view.fill(x0, x1, y - s["wide"] / 2, y - s["wide"] / 2 + 0.8, tone(1.14, C["slot"]))
    for x in (a, b):
        view.fill(x - 0.35, x + 0.35, 224.0, 273.0, tone(0.82, C["cream"]))
    x0, x1, y0, y1 = w["window"]
    view.fill(x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, C["plate"])
    view.words("POWER", 3.4, 146.0, w["light"][1] - 0.4, C["platemark"], font=BOLD)
    view.words("OFF", 3.2, 144.0, w["light"][1] - 6.2, C["platemark"], font=BOLD)
    view.words("ON", 3.2, w["light"][0], w["light"][1] - 6.2, C["platemark"], font=BOLD)
    x0, x1, y0, y1 = w["rocker"]
    view.fill(x0, x1, y0, y1, C["rocker"])
    view.disc(x1 - 7.0, (y0 + y1) / 2 + 0.6, 1.7, C["dot"])
    view.disc(*w["light"], 2.8, tone(0.6, C["plate"]))
    view.disc(*w["light"], 2.2, C["lens"])
    badge(view)


def top():
    view = View("top", -L.HALF, L.HALF, 0.0, L.DEPTH, C["case"])
    for k in range(40):                                         # a little lighter towards the back, as nothing else shades it
        view.fill(-L.HALF, L.HALF, 172.0 * k / 40, 172.0, tone(0.965 + 0.04 * k / 39, C["case"]))
    deck(view)
    key_tops(view)
    cover(view)
    return view


def fronts():
    """What's on the fronts of the light keys: a cell each, its top at the key's top."""
    w, h = 12 * L.U, 4 * 13.0
    view = View("fronts", 0.0, w, 0.0, h, C["keyfront"])
    for key in L.keyboard():
        if not key.light or key.pad:
            continue
        column, line = L.front_cell(key)
        x, y, name, ink = (column + 0.5) * L.U, h - line * 13.0 - 6.6, key.name, C["ink"]
        at = lambda p, size=3.9, x=x, y=y: (x + (p[0] - 0.5) * size, y + (p[1] - 0.5) * size)  # noqa: E731
        if name in KANJI:
            view.words(KANJI[name], 4.4, x, y, ink, font="seguisym.ttf" if name in "IOJK" else KANA)
        elif name in BLOCKS:
            a, b = BLOCKS[name]
            low = 0.42 if name == ":" else 0.0
            view.poly([at((0.5 - a / 2 + a * p, low + b * q)) for p, q in FULL], ink)
        elif name in WEDGES:
            view.poly([at(p) for p in WEDGES[name]], ink)
        elif name in ARCS:
            a0, a1, cx, cy = ARCS[name]
            turn = [math.radians(a0 + (a1 - a0) * k / 8) for k in range(9)]
            view.stroke([at((cx + math.cos(a), cy + math.sin(a))) for a in turn], ink, 0.4)
        elif name in "[]":
            view.disc(x, y, 2.0, ink)
            if name == "[":
                view.disc(x, y, 1.55, C["keyfront"])
        for line_ in LINES.get(name, ()):
            view.stroke([at(p) for p in line_], ink, 0.4)
    return view


# ---- Its sides -------------------------------------------------------------------------------------------------------

def front():
    """The front: the white shell over the cream rim."""
    view = View("front", -L.HALF, L.HALF, 0.0, 48.0, C["front"])
    z = L.seam(2.0)
    view.fill(-L.HALF, L.HALF, 0.0, z, C["creamfront"])
    view.fill(-L.HALF, L.HALF, z - 0.5, z + 0.4, tone(0.82, C["creamfront"]))
    return view


def side():
    """An end from the side, y back: the white over the cream, the groove, and the belly's ribs, whose gaps are dark."""
    view = View("side", 0.0, L.DEPTH, 0.0, 95.0, C["side"])
    ys = [L.DEPTH * k / 60 for k in range(61)]
    view.poly([(y, L.seam(y)) for y in ys] + [(L.DEPTH, 0.0), (0.0, 0.0)], C["low"])
    b, r = L.BELLY, L.RIBS
    under = lambda y: L.seam(y) - L.LIP  # noqa: E731
    view.poly([(b["front"], 0.0), (b["front"], under(b["front"])), (178.0, under(172.0)), (183.0, 0.0)], C["belly"])
    y = r["y0"]
    while y < r["y1"] + 1.0:
        view.poly([(y, under(y)), (y + r["wide"], under(y)), (y + r["wide"] + 3.6, 0.0), (y + 3.6, 0.0)], C["rib"])
        y += r["pitch"]
    view.stroke([(y, L.seam(y)) for y in ys], tone(0.9, C["low"]), 0.8)      # seen edge-on: a dark one would break up in the grid
    return view


def back():
    """The back as seen from behind: the mains inlet, the row of round sockets, the two ports and the small switches."""
    view = View("back", -L.HALF, L.HALF, 0.0, 95.0, C["side"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    b, black, z = L.BACK, C["socket"], L.seam(283.0)
    view.fill(-L.HALF, L.HALF, 0.0, z, C["low"])
    view.fill(-L.HALF, L.HALF, 0.0, L.BODY["over"], tone(0.93, C["low"]))
    view.fill(-L.HALF, L.HALF, z - 0.5, z + 0.4, C["crease"])
    x0, x1, z0, z1 = b["inlet"]
    view.fill(x0, x1, z0, z1, black)
    for x0, x1 in b["clips"]:
        view.fill(x0, x1, z0, z1, tone(0.8, C["low"]))
    for x0, x1 in b["tabs"]:                                    # the cover's hooks, over the white shell
        view.fill(x0, x1, z + 14.0, z + 24.0, C["cream"])
        view.fill(x0, x1, z + 11.5, z + 14.0, C["crease"])
    for x in b["din"]:
        view.disc(x, b["z"] + 1.5, b["din_r"], black)
    x, r = b["reset"]
    view.disc(x, b["z"] - 1.0, r, black)
    view.disc(b["jack"], b["z"] - 1.0, 4.2, black)
    view.disc(b["jack"], b["z"] - 1.0, 2.2, C["silver"])
    for x in b["volumes"]:
        view.disc(x, b["z"] - 1.0, 2.8, black)
    z0, z1 = b["port_z"]
    for x0, x1 in b["ports"]:
        view.fill(x0, x1, z0, z1, black, r=1.0)
        view.fill(x0 + 6.0, x1 - 6.0, (z0 + z1) / 2 - 1.8, (z0 + z1) / 2 + 1.8, tone(0.42, C["silver"]))
    x0, x1, z0, z1 = b["switches"]
    view.fill(x0, x1, z0, z1, black)
    words = [("AC", 152.0, 48.0), ("RESET", 166.0, 7.0), ("AUDIO", 133.0, 35.5), ("CASSETTE", 133.0, 32.0), ("COLOR", 112.0, 35.5), ("CRT", 112.0, 32.0),
             ("GREEN", 87.6, 35.5), ("CRT", 87.6, 32.0), ("EXT", 66.0, 35.5), ("SPEAKER", 66.0, 32.0), ("VOLUME", 46.0, 35.5), ("SOUND", 52.5, 32.0),
             ("BUZZER", 39.0, 32.0), ("EXPANSION PORT", -27.0, 33.0), ("PRINTER", -125.0, 33.0)]
    for text, x, up in words:
        view.words(text, 3.2, x, up, tone(0.84, C["low"]), font=SANS)
    return view


# ---- What stands behind ----------------------------------------------------------------------------------------------

def display():
    """The display's front: its dark panel, the edge of the tube's hollow, the strip with its light, its two knobs' words and the name."""
    d = L.DISPLAY
    half = d["half"]
    view = View("display", -half, half, d["foot"], d["high"], C["front"])
    x0, x1, z0, z1 = d["panel"]
    view.fill(x0, x1, z0, z1, C["bezel"], r=d["panel_r"])
    view.frame(x0 + 0.4, x1 - 0.4, z0 + 0.4, z1 - 0.4, tone(0.62, C["bezel"]), 1.4, r=d["panel_r"])
    view.fill(d["strip"], x1 - 4.0, z0 + 4.0, z1 - 4.0, C["strip"])
    view.fill(d["strip"] - 1.6, d["strip"], z0 + 3.0, z1 - 3.0, tone(0.6, C["bezel"]))
    a, b, c, e = d["glass"]
    view.fill(a - 9.0, b + 9.0, c - 9.0, e + 9.0, tone(0.8, C["bezel"]), r=d["corner"] + 6.0)
    x, z = d["light"]
    view.disc(x, z, 2.2, C["red"])
    view.words("POWER", 4.6, x, z - 6.6, C["word"])
    view.words("OFF", 4.2, x - 6.6, z - 11.6, C["word"])
    view.words("ON", 4.2, x + 7.0, z - 11.6, C["word"])
    view.words("BRIGHT", 4.6, x, d["knobs"][1][1] + 11.2, C["word"])
    for up in (134.0, 127.2):                                   # Fujitsu's name between its two bars
        view.fill(x - 10.0, x + 10.0, up - 1.2, up + 1.2, C["bar"])
    view.words("FUJITSU", 4.2, x, 130.6, C["word"], font="ROCKEB.TTF")
    return view


def recorder():
    """The recorder's top: the keys, the strip with its counter, the lid's window, its name plate."""
    r = L.RECORDER
    half, k = r["half"], r["keys"]
    view = View("recorder", -half, half, 0.0, r["depth"], C["rec"])
    view.fill(k["x0"] - 0.6, k["x0"] + k["count"] * k["pitch"] + 0.6, 0.0, k["y"][1] + 1.0, C["reckey"])
    for n in range(k["count"]):
        x = k["x0"] + k["pitch"] * n
        view.fill(x + 1.0, x + k["pitch"] - 1.0, k["y"][1] - 14.0, k["y"][1] - 1.0, tone(1.28, C["reckey"]), r=1.0)
    x0, x1, y0, y1 = r["strip"]
    view.fill(x0, x1, y0, y1, C["lid"])
    view.fill(x0, x1, y0, y0 + 1.6, C["floor"])
    view.fill(x0 + 1.0, x0 + 17.0, y0 + 5.0, y1 - 3.0, C["paper"])
    x0, x1, y0, y1 = r["lid"]
    view.fill(x0 - 1.0, x1 + 1.0, y0 - 1.0, y1 + 1.0, tone(0.7, C["lid"]))
    view.fill(x0, x1, y0, y1, C["lid"])
    a, b, c, e = r["window"]
    view.fill(a, b, c, e, C["window"], r=1.6)
    view.fill(a + 1.0, b - 1.0, e - 5.0, e - 1.0, tone(1.5, C["window"]))
    x0, x1, y0, y1 = r["plate"]
    view.fill(x0, x1, y0, y1, C["paper"])
    x0, x1, y0, y1 = r["counter"]
    view.fill(x0, x1, y0, y1, C["paper"])
    view.disc(x1 + 4.0, (y0 + y1) / 2, 2.4, C["floor"])
    return view


def cassette():
    """The cassette's label: a tower in the dusk with its lanterns lit, the made-up game's name, and the window over the two hubs."""
    w, d, _ = L.CASSETTE["size"]
    view = View("cassette", -w / 2, w / 2, -d / 2, d / 2, C["cassette"])
    view.fill(-45.0, 45.0, -13.0, 28.0, C["paper"], r=1.6)
    view.fill(-44.0, 44.0, 2.0, 27.0, (32, 44, 120), r=1.0)
    for k, x in enumerate((-37.0, 35.0)):
        view.fill(x - 5.0, x + 5.0, 2.0, 20.0, (24, 22, 40))
        for row in range(3):
            view.fill(x - 1.4, x + 1.4, 5.0 + 5.4 * row, 8.0 + 5.4 * row, (255, 206, 72))
        view.poly([(x - 7.0, 20.0), (x + 7.0, 20.0), (x, 25.4)], (178, 40, 44))
    view.words("LANTERN", 10.0, 0.0, 19.6, (255, 206, 72), font=BOLD)
    view.words("TOWER", 10.0, 0.0, 9.6, (246, 244, 236), font=BOLD)
    view.words("FM-7", 5.0, -38.5, -8.6, C["ink"], font=BOLD)
    view.fill(-30.0, 30.0, -11.5, 0.5, C["cassette"], r=5.0)
    view.fill(-11.0, 11.0, -10.0, -1.0, tone(1.7, C["cassette"]), r=1.0)
    for x in (-21.25, 21.25):
        view.disc(x, -5.5, 5.2, C["paper"])
        view.disc(x, -5.5, 3.6, C["black"])
    view.poly([(-30.0, -d / 2), (30.0, -d / 2), (27.0, -21.0), (-27.0, -21.0)], tone(1.5, C["cassette"]))
    return view


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["side"])
    for view in (top(), fronts(), front(), side(), back(), display(), recorder(), cassette()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 18, y - 18, x + 18, y + 18], fill=C[name])
    atlas.save(os.path.join(out, "fm7_print.png"))
    screens.screen(0).save(os.path.join(out, "fm7_screen.png"))
    print("fm7_print.png", atlas.size, "fm7_screen.png", L.SCREEN_PX)


if __name__ == "__main__":
    main()
