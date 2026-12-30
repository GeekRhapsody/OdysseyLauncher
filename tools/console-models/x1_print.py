"""The Sharp X1 card's printing, for the console theme's model (x1.py). x1_layout.py has the measurements and where each part is in the atlas.

Writes two images into a folder:
- x1_print.png: the computer's front (the logo, the deck's door, its counter, the black panel with its signs, the power switch's plate), its
  top with the vents, and its back; the keyboard from above with every legend and its kana; the display's front and side; the cassette's label
  (a made-up game's), the deck's inside and what shows of a cassette through the door's window; swatches. The vents, the lines and the gaps
  are printed: cut, lines so thin break up in the grid.
- x1_screen.png: the glass with the game, the `video` material's texture: the video's first frame.

The X1's logo and SHARP are Wikimedia Commons' public domain ones (x1_lettering.svg); the rest is Windows' Arial and Yu Gothic, which are close
to the real lettering. Run it with the system Python (Pillow):

    python tools/console-models/x1_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x1_layout as L  # noqa: E402
import x1_screens as screens  # noqa: E402
import commodore_64_print as c64_print  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from retro_pc_print import rgb  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
SANS, BOLD, KANA = "arial.ttf", "arialbd.ttf", "YuGothB.ttc"

# What's on each dark key: its kana, then what SHIFT gives, then the small or second kana.
LEGENDS = {"1": "ヌ!", "2": "フ\"", "3": "ア#ァ", "4": "ウ$ゥ", "5": "エ%ェ", "6": "オ&ォ", "7": "ヤ'ャ", "8": "ユ(ュ", "9": "ヨ)ョ", "0": "ワ ヲ", "-": "ホ=",
           "^": "ヘ~", "YEN": "ー|", "Q": "タ", "W": "テ", "E": "イ ィ", "R": "ス", "T": "カ", "Y": "ン", "U": "ナ", "I": "ニ", "O": "ラ", "P": "セ",
           "@": "゛`", "[": "゜{「", "A": "チ", "S": "ト", "D": "シ", "F": "ハ", "G": "キ", "H": "ク", "J": "マ", "K": "ノ", "L": "リ", ";": "レ+",
           ":": "ケ*", "]": "ム}」", "Z": "ツ ッ", "X": "サ", "C": "ソ", "V": "ヒ", "B": "コ", "N": "ミ", "M": "モ", ",": "ネ<、", ".": "ル>。",
           "/": "メ?・", "_": "ロ"}
WORDS = {"H TAB": ("H TAB", 4.0), "SHIFT ": ("SHIFT", 4.0), "GRAPH": ("GRAPH", 2.9), "KANA": ("カナ", 4.4), "ESC": ("ESC", 4.0)}
STACKED = {"CAPS": ("CAPS", "LOCK"), "pad CLR": ("CLR", "HOME"), "INS": ("INS", "DEL")}


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions."""

    def __init__(self, region, x0, x1, y0, y1, ground):
        super().__init__(L.REGIONS[region], x0, x1, y0, y1, ground)

    def stroke(self, points, colour, width):
        self.line([self.at(*p) for p in points], colour, width)

    def frame(self, x0, x1, y0, y1, colour, width, r=0.0):
        (ax, ay), (bx, by) = self.at(x0, y1), self.at(x1, y0)
        self.rect_(min(ax, bx), ay, max(ax, bx), by, None, r=r, outline=colour, width=width)

    def name(self, which, left, foot, high, colour):
        """The logo or SHARP, high tall, standing at (left, foot): its inner loops take away from its outer ones."""
        place = lambda x, down: self.p(*self.at(left + high * x, foot + high * (1 - down)))  # noqa: E731
        self.img.paste(colour + (255,), (0, 0), loops_mask(self.img.size, place, L.outlines(which)))


# ---- The computer ----------------------------------------------------------------------------------------------------

def tape_sign(view, x, y, way, size, colour):
    for k in (-1, 1):
        a = x + k * size * 0.45
        view.poly([(a - way * size * 0.45, y - size * 0.45), (a - way * size * 0.45, y + size * 0.45), (a + way * size * 0.45, y)], colour)


def deck_door(view):
    """The door's face: the smoked window and the tape counter between its brow and its ledge, and the arrow."""
    d, (x0, x1) = L.DOOR, L.DOOR["x"]
    view.fill(x0, x1, d["brow"] - 0.6, d["brow"] + 0.5, tone(0.62, C["case"]))
    view.fill(x0, x1, *d["ledge"], tone(1.12, C["case"]))
    view.words("CENTRAL PROCESSING UNIT", 2.5, 1.0, 79.3, C["white"], font=SANS)
    a, b, c, e = L.WINDOW
    view.fill(a, b, c, e, C["pane"])
    a, b, c, e = L.COUNTER
    view.fill(a, b, c, e, C["pane"])
    view.fill(a + 7.0, b - 11.0, c + 2.6, e - 2.2, C["hole"])
    for k in range(3):
        view.words("0", 6.2, 74.0 + 5.0 * k, (c + e) / 2, C["white"], font=SANS)
    view.fill(b - 8.0, b - 4.6, c + 3.0, e - 3.0, C["faint"])
    for y in (51.0, 52.6):
        view.fill(-26.6, 27.8, y - 0.3, y + 0.35, C["white"])
    view.stroke([(27.8, 52.7), (20.4, 55.0)], C["white"], 0.6)


def panel(view):
    """The black panel: EJECT, and the signs that light behind it, dark; POWER's is a part of its own."""
    x0, x1, z0, z1 = L.PANEL
    view.fill(x0, x1, z0, z1, C["black"])
    view.words("EJECT", 3.6, 139.6, 88.6, C["word"], font=SANS)
    s = L.SIGNS
    for z in s["lines"]:
        view.fill(111.0, 147.4, z - 0.3, z + 0.3, C["word"])
    view.fill(128.8, 129.4, s["lines"][1], 73.4, C["word"])
    for z, words in zip(s["rows"], (("TIMER", "POWER"), ("READ", "WRITE"), (-1, 1))):
        for (a, b), sign in zip(s["x"], words):
            view.frame(a, b, z - s["high"] / 2, z + s["high"] / 2, C["faint"], 0.4, r=0.5)
            if isinstance(sign, str):
                view.words(sign, 3.1, (a + b) / 2, z, C["faint"], font=SANS)
            else:
                tape_sign(view, (a + b) / 2, z, sign, 3.2, C["faint"])
    view.name("sharp", 116.6, 24.6, 3.5, C["white"])


def front():
    view = View("front", -L.HALF, L.HALF, 11.0, 106.0, C["case"])
    for k in range(48):                                         # a little lighter up the front, as nothing else shades it
        z = 11.0 + 2 * k
        view.fill(-L.HALF, L.HALF, z, 106.0, tone(0.93 + 0.09 * k / 47, C["case"]))
    lid = L.FRONT["lid"]
    view.fill(-L.HALF, L.HALF, lid - 0.6, lid + 0.5, C["seam"])
    view.fill(-L.HALF, L.HALF, L.FRONT["top"] - 1.0, 106.0, tone(1.16, C["case"]))
    view.fill(L.DECK["x"][0] - 1.0, L.DECK["x"][1] + 0.8, L.DECK["z"][0] - 0.8, L.DECK["z"][1] + 0.8, C["groove"])
    (x0, x1), (z0, z1) = L.DOOR["x"], L.DOOR["z"]
    for k in range(40):
        z = z0 + (z1 - z0) * k / 40
        view.fill(x0, x1, z, z1, tone(0.93 + 0.09 * (z - 11.0) / 94.0, C["case"]))
    deck_door(view)
    panel(view)
    x0, x1, z0, z1 = L.POWER["frame"]
    view.frame(x0, x1, z0, z1, C["seam"], 0.8, r=0.4)
    a, b, c, e = L.POWER["hole"]
    view.fill(a - 0.8, b + 0.8, c - 0.8, e + 0.8, C["seam"], r=0.6)
    view.fill(a, b, c, e, C["hole"])
    view.words("POWER", 3.4, 184.4, 90.0, C["white"], font=SANS)
    x0, x1, z0, z1 = L.JACK["plate"]
    view.frame(x0, x1, z0, z1, C["seam"], 0.5)
    view.words("KEY BOARD", 2.9, (x0 + x1) / 2, 30.4, C["white"], font=SANS)
    x, z = L.JACK["at"]
    view.disc(x, z, 3.2, C["chrome"])
    view.disc(x, z, 2.2, C["hole"])
    view.name("x1", -183.2, 85.4, 9.5, C["white"])
    return view


def top():
    """The top: the strip in front of the crease, and the vents across the back."""
    view = View("top", -L.HALF, L.HALF, 0.0, L.DEPTH, C["case"])
    y, v = L.FRONT["crease"], L.VENTS
    view.fill(-L.HALF, L.HALF, y - 0.9, y + 0.9, C["crease"])
    step = (v["y"][1] - v["y"][0]) / (v["slots"] - 1)
    for k in range(v["count"]):
        x = v["first"] + v["pitch"] * k
        for n in range(v["slots"]):
            at = v["y"][0] + step * n
            view.fill(x - v["wide"] / 2, x + v["wide"] / 2, at - 0.9, at + 0.9, C["vent"])
    return view


def back():
    """The back as seen from behind: the power switch and the mains lead, the I/O slots' covers, and the row of sockets."""
    view = View("back", -L.HALF, L.HALF, 11.0, 106.0, C["back"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    black = C["hole"]
    left = lambda x: 195.0 - x  # noqa: E731
    view.frame(left(384.0), left(6.0), 15.0, 102.0, C["seam"], 0.8)
    for a in (92.0, 236.0):
        view.frame(left(a + 92.0), left(a - 6.0), 52.0, 96.0, C["seam"], 0.6)
        for z in (58.0, 77.0):
            view.frame(left(a + 78.0), left(a), z, z + 13.0, C["seam"], 0.7, r=2.0)
            for x in (a - 3.0, a + 84.0):
                view.disc(left(x), z + 6.5, 2.0, C["metal"])
    view.fill(left(36.0), left(25.0), 52.0, 78.0, black, r=1.0)
    view.words("POWER", 3.2, left(30.0), 84.0, C["white"], font=SANS)
    view.disc(left(31.0), 24.0, 9.0, black)
    for x in (85.0, 109.0):
        view.disc(left(x), 32.0, 8.0, black)
    view.disc(left(134.0), 32.0, 3.2, black)
    view.disc(left(158.0), 29.0, 5.0, C["chrome"])
    view.disc(left(158.0), 29.0, 2.6, black)
    view.disc(left(228.0), 26.0, 5.0, black)
    view.fill(left(283.0), left(243.0), 20.0, 31.0, black, r=1.0)
    for x in (296.0, 328.0):
        view.fill(left(x + 20.0), left(x), 20.0, 31.0, black, r=1.0)
    view.disc(left(366.0), 26.0, 4.2, C["chrome"])
    view.disc(left(366.0), 26.0, 2.2, black)
    for text, x, z in (("I/O SLOT", 210.0, 72.0), ("RGB OUT", 85.0, 43.0), ("TV CONTROL", 111.0, 43.0), ("VOL", 134.0, 43.0), ("AUDIO OUT", 158.0, 43.0), ("RESET", 228.0, 38.0),
                       ("PRINTER", 263.0, 38.0), ("1  JOY STICK  2", 322.0, 38.0), ("KEY BOARD", 366.0, 38.0), ("AC 100V", 31.0, 38.0)):
        view.words(text, 3.0, left(x), z, C["white"], font=SANS)
    return view


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def arrow(view, x, y, turn, colour):
    """A hollow arrow pointing right, turned."""
    a = math.radians(turn)
    points = [(-4.6, -0.9), (1.4, -0.9), (1.4, -2.4), (4.8, 0.0), (1.4, 2.4), (1.4, 0.9), (-4.6, 0.9), (-4.6, -0.9)]
    view.stroke([(x + p * math.cos(a) - q * math.sin(a), y + p * math.sin(a) + q * math.cos(a)) for p, q in points], colour, 0.5)


def return_sign(view, x, y0, y1, reach, colour):
    """RETURN's long arrow: down a wide stroke and off to the left."""
    points = [(x - 1.1, y1), (x + 1.1, y1), (x + 1.1, y0 - 1.0), (x - reach + 3.4, y0 - 1.0), (x - reach + 3.4, y0 - 2.4), (x - reach, y0), (x - reach + 3.4, y0 + 2.4),
              (x - reach + 3.4, y0 + 1.0), (x - 1.1, y0 + 1.0), (x - 1.1, y1)]
    view.stroke(points, colour, 0.5)


def legend(view, key):
    x, y = L.on((key.x0 + key.x1) / 2, L.ROW_B[key.row] + L.CAP["back"])[:2]
    name = key.name.removeprefix("pad ")

    def words(text, size, dx, dy, colour=C["white"], font=SANS):
        view.words(text, size, x + dx, y + dy, colour, font=font)
    if name in ("up", "down", "left", "right"):
        arrow(view, x, y, dict(up=90, down=270, left=180, right=0)[name], C["white"])
    elif key.kind == "digit":
        words(name, 7.6, 0.0, 0.0, C["ink"])
    elif key.name in STACKED:
        for text, dy in zip(STACKED[key.name], (2.0, -2.0)):
            words(text, 3.3, 0.0, dy, font=BOLD)
    elif key.name.startswith("pad "):
        words(name, 7.0, 0.0, -1.4 if name == "*" else 0.0, font=BOLD)
    elif key.kind == "named":
        text, size = WORDS.get(key.name, (key.name, 4.0))
        words(text, size, 0.0, 0.0, font=KANA if key.name == "KANA" else BOLD)
    elif key.name != "space":
        signs = LEGENDS[key.name].ljust(3)
        letter = key.name.isalpha() and key.name != "YEN"
        words({"YEN": "¥", "_": "–"}.get(key.name, key.name), 5.0 if letter else 4.6, -3.0, 1.6 if letter else -0.4, font=BOLD)
        words(signs[0], 4.2, 2.4, -2.9, font=KANA)
        words(signs[1], 4.0, 0.2, 3.7, font=BOLD)
        words(signs[2], 3.4, 4.0, 1.4, font=KANA)


def cap_top(view, x0, x1, b0, b1, colour):
    """A key's top, its middle a little lighter than its rim."""
    (_, y0, _), (_, y1, _) = L.on(0, b0), L.on(0, b1)
    view.fill(x0 - 1.4, x1 + 1.4, y0 - 1.4, y1 + 1.4, colour)
    view.fill(x0 + 0.9, x1 - 0.9, y0 + 0.9, y1 - 0.9, tone(1.07, colour), r=1.8)


def keys(view):
    side, half, back = (L.U - L.CAP["wide"]) / 2, L.CAP["deep"] / 2, L.CAP["back"]
    for key in L.KEYBOARD + L.PAD:
        b = L.ROW_B[key.row] + back
        cap_top(view, key.x0 + side, key.x1 - side, b - half, b + half, C[key.kind])
    x0, x1, x2 = L.RETURN["x"]
    low, high = (L.ROW_B[r] + back for r in L.RETURN["rows"])
    cap_top(view, x0 + side, x2 - side, low - half, low + half, C["named"])
    cap_top(view, x1 + side, x2 - side, low - half, high + half, C["named"])
    view.fill(x1 + side - 2.0, x1 + side + 2.0, L.on(0, low - half + 0.9)[1], L.on(0, low + half - 0.9)[1], tone(1.07, C["named"]))
    return_sign(view, x2 - side - 4.0, L.on(0, low)[1], L.on(0, high + 3.6)[1], 12.4, C["white"])
    x0, x1 = L.PAD_RETURN["x"]
    low, high = (L.ROW_B[r] + back for r in L.PAD_RETURN["rows"])
    cap_top(view, x0 + side, x1 - side, low - half, high + half, C["named"])
    return_sign(view, x1 - side - 3.4, L.on(0, low + 1.0)[1], L.on(0, high + 3.0)[1], 9.0, C["white"])
    for key in L.KEYBOARD + L.PAD:
        legend(view, key)


def board():
    """The keyboard from above: its case, its well, its flat keys and their words, and the keys' tops."""
    y0, y1 = L.BOARD["y"]
    view = View("board", -L.BOARD["half"], L.BOARD["half"], y0, y1, C["case"])
    for k in range(48):
        y = y0 + (y1 - y0) * k / 48
        view.fill(-L.BOARD["half"], L.BOARD["half"], y, y1, tone(0.97 + 0.05 * k / 47, C["case"]))
    view.poly([(x + (0.6 if x > 0 else -0.6), y) for x, y in L.WELL], C["well"])
    x0, x1, a, b = L.STRIP
    view.fill(x0, x1, a, b, C["strip"])
    view.fill(x0, x1, b - 0.7, b, C["faint"])
    for x0, x1, a, b in L.FLAT["key"]:
        view.fill(x0, x1, a - 1.2, b + 0.6, C["hole"])
        view.fill(x0 + 0.5, x1 - 0.5, a + 0.6, b, C["key"])
    for x0, x1, a, b in L.FLAT["silver"]:
        view.fill(x0, x1, a - 1.4, b + 0.5, C["seam"])
        view.fill(x0 + 0.4, x1 - 0.4, a, b, C["silver"])
    keys(view)
    view.name("sharp", -178.6, 179.4, 3.6, C["white"])
    for k in range(5):
        view.words(f"F {k + 1}", 3.4, -170.4 + 29.8 * k, 172.8, C["white"], font=SANS)
    for text, x in (("∨ CHANNEL ∧", 15.6), ("∨ VOLUME ∧", 55.4), ("COMPUTER/TV", 86.0)):
        view.words(text, 3.4, x, 172.4, C["white"], font="arial.ttf" if "/" in text else "YuGothM.ttc")
    for x, way in ((121.0, -1), (178.0, 1)):
        tape_sign(view, x, 167.4, way, 3.8, C["white"])
    view.fill(148.0, 151.6, 165.6, 169.2, C["white"])
    view.name("x1", -178.6, 28.0, 9.2, C["white"])
    return view


# ---- The display -----------------------------------------------------------------------------------------------------

def display():
    """The display's front: the dark frame round its smoked pane, the tube's hollow, the band of words, and the red strip with its buttons."""
    d = L.DISPLAY
    half = d["half"]
    view = View("display", -half, half, d["foot"], d["high"], C["bezel"])
    x0, x1, z0, z1 = d["pane"]
    view.frame(x0 - 1.4, x1 + 1.4, z0 - 1.4, z1 + 1.4, C["inner"], 1.6)
    view.fill(x0, x1, z0, z1, C["bevel"])
    a, b, c, e = d["mouth"]
    view.fill(a, b, c, e, C["inner"], r=8.0)
    view.fill(x0 - 14.0, x1 + 14.0, z0 - 1.8, z0 - 0.8, C["faint"])
    view.fill(-half, half, d["strip"] + 1.0, 41.4, C["inner"])
    view.fill(-half, half, 40.8, 41.6, C["faint"])
    x, z, wide = d["maker"]
    view.name("sharp", x - wide / 2, z - wide / 14.04, wide / 7.021, C["white"])
    for x, word in d["signs"]:
        view.words(word, 3.3, x, 53.8, C["word"], font=SANS)
        view.fill(x - 1.4, x + 1.4, 47.6, 50.4, C["lens"])
    for x, word, wide in ((40.0, "COMPUTER/TV", 21.0), (59.6, "CH. CALL", 13.0)):
        view.words(word, 2.9, x, 53.8, C["word"], font=SANS)
        view.fill(x - wide / 2, x + wide / 2, 50.6, 51.1, C["word"])
    for x in d["small"]:
        view.fill(x - 0.25, x + 0.25, 43.8, 50.8, C["word"])
    for text, x in (("∨ CHANNEL ∧", 92.4), ("∨ VOLUME ∧", 134.0), ("POWER", 165.0)):
        view.words(text, 3.6, x, 37.4, C["white"], font=SANS if text == "POWER" else "YuGothM.ttc")
    strip = d["strip"]
    view.fill(-half, half, d["foot"], strip, C["case"])
    view.fill(-half, half, strip - 1.0, strip, tone(1.18, C["case"]))
    view.fill(d["split"] - 0.6, d["split"] + 0.6, d["foot"], strip, C["seam"])
    for x in d["small"]:
        view.fill(x - 2.4, x + 2.4, strip - 1.6, strip + 0.8, C["white"])
    x, z, high = d["logo"]
    view.name("x1", x, z, high, C["white"])
    return view


def side():
    """The display's side, its front at the left: the dark frame, a dark band along the top, and the red panel under it."""
    d = L.DISPLAY
    view = View("dside", 0.0, d["hood"], d["foot"], d["high"], C["bezel"])
    y, z = d["side"]
    view.fill(y, d["hood"], d["foot"], z, C["side"])
    view.fill(y, d["hood"], z - 1.8, z, C["crease"])
    view.fill(y, y + 1.6, d["foot"], z, C["seam"])
    return view


# ---- The cassette and the deck ---------------------------------------------------------------------------------------

def cassette():
    """The cassette's label: a jet over the sea, the made-up game's name, and the window over the two hubs."""
    w, h, _ = L.CASSETTE["size"]
    view = View("cassette", -w / 2, w / 2, -h / 2, h / 2, C["shell"])
    view.fill(-45.0, 45.0, -13.0, 28.0, C["paper"], r=1.6)
    view.fill(-44.0, 44.0, 3.0, 27.0, C["blue"], r=1.0)
    view.fill(-44.0, 44.0, 3.0, 8.0, (40, 190, 226))
    view.poly([(18.0, 11.0), (40.0, 15.0), (30.0, 17.6), (24.0, 23.6), (21.6, 17.6), (14.0, 15.6)], C["paper"])
    view.poly([(24.0, 12.0), (31.0, 13.4), (22.0, 8.0)], C["red"])
    view.words("SKYLANCE", 9.6, -15.0, 15.6, C["paper"], font="arialbi.ttf")
    view.name("x1", -42.6, -9.6, 4.6, C["blue"])
    view.fill(-26.0, 26.0, -10.6, 1.2, C["shell"], r=5.0)
    view.fill(-10.0, 10.0, -9.0, -0.4, tone(1.7, C["shell"]), r=1.0)
    for x in (-21.25, 21.25):
        view.disc(x, -4.7, 4.6, C["paper"])
        view.disc(x, -4.7, 3.2, C["hole"])
    view.poly([(-30.0, -h / 2), (30.0, -h / 2), (27.0, -21.0), (-27.0, -21.0)], tone(1.5, C["shell"]))
    return view


def seen():
    """What shows of the cassette through the smoked window: its label either side of the hubs, and the green behind them."""
    x0, x1, z0, z1 = L.WINDOW
    view = View("seen", x0, x1, z0, z1, C["pane"])
    z = (z0 + z1) / 2
    view.fill(-39.0, 41.0, z0 + 1.6, z1 - 1.6, tone(0.34, C["paper"]))
    view.fill(-39.0, 41.0, z0 + 4.4, z1 - 3.4, tone(0.42, C["blue"]))
    view.fill(-24.0, 26.0, z0 + 1.6, z1 - 1.6, tone(0.8, C["shell"]))
    view.fill(-9.0, 11.0, z0 + 3.0, z1 - 3.0, tone(0.62, C["green"]))
    for x in (-18.0, 20.0):
        view.disc(x, z, 4.0, tone(0.32, C["paper"]))
        view.disc(x, z, 2.7, C["hole"])
    return view


def inner():
    """The deck's back wall, seen past the open door: its two spindles, and the green patch that shows behind a cassette's window."""
    (x0, x1), (z0, z1) = L.DECK["x"], L.DECK["z"]
    view = View("inner", x0, x1, z0, z1, C["inner"])
    view.fill(-53.0, 55.0, z0 + 6.0, z1 - 4.0, tone(1.4, C["inner"]), r=2.0)
    view.fill(-12.0, 14.0, 63.0, 72.0, C["green"])
    for x in (-20.2, 22.2):
        view.disc(x, 67.2, 4.4, C["metal"])
        view.disc(x, 67.2, 2.6, C["hole"])
    return view


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (board(), front(), top(), back(), display(), side(), cassette(), inner(), seen()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 20, y - 20, x + 20, y + 20], fill=C[name])
    atlas.save(os.path.join(out, "x1_print.png"))
    screens.screen(0).save(os.path.join(out, "x1_screen.png"))
    print("x1_print.png", atlas.size, "x1_screen.png", L.SCREEN_PX)


if __name__ == "__main__":
    main()
