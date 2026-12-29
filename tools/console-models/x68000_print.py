"""The X68000 card's printing, for the console theme's X68000 model (x68000.py). x68000_layout.py has the measurements.

Two images:

- x68000_print.png: the towers' fronts (the badge, the lamps, the drives' slots, their eject buttons, SHARP), the plinth's front
  (its jacks), the grilles on top, the back (its sockets), the side's joint, the keyboard from above, the display's front, side and
  back, the mouse from above, a disk (a made-up game, tools/made-up-games) and swatches for the plain colours. The slots, joints and
  ribs are printed: cut, lines so thin break into dots in the grid.
- x68000_screen.png: the glass, the game's title: the still of the model's `video` material, and the first frame of its video
  (x68000_screens.py draws it).

SHARP is Wikimedia Commons' public domain logo (x68000_lettering.svg); the badge is drawn after a close photograph of it, line by
line; the rest is Arial and MS Gothic, set where the photographs have it. Make the made-up games' library first
(tools/made-up-games/README.md), then run it with the system Python (Pillow, numpy, scipy):

    python tools/console-models/x68000_print.py artifacts/made-up-games <out folder>
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screens_print  # noqa: E402
import x68000_layout as L  # noqa: E402
import x68000_screens as S  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
WHITE = (214, 216, 212)
GOTHIC = "msgothic.ttc"
KANA = dict(zip("1234567890-^¥QWERTYUIOP@[ASDFGHJKL;:]ZXCVBNM,./_",
                "ぬふあうえおやゆよわほへーたていすかんなにらせ゛゜ちとしはきくまのりれけむつさそひこみもねるめろ"))
SHIFTED = dict(zip("1234567890-^¥@[;:],./", "!\"#$%&'()を=~|`{+*}<>?"))


def tone(k, colour):
    return tuple(min(255, round(v * k)) for v in colour)


class View(Region):
    """A region in the model's millimetres: a across, b up from its foot."""

    def __init__(self, name, box, ground):
        self.a0, a1, b0, self.b1 = box
        self.ground = C[ground]
        super().__init__(L.REGIONS[name], a1 - self.a0, self.b1 - b0, self.ground)

    def at(self, a, b):
        return a - self.a0, self.b1 - b

    def fill(self, a0, a1, b0, b1, colour, r=0.0):
        self.rect_(*self.at(a0, b1), *self.at(a1, b0), colour, r=r)

    def dot(self, a, b, r, colour):
        self.circle(*self.at(a, b), r, colour)

    def shape(self, points, colour):
        self.poly([self.at(*p) for p in points], colour)

    def path(self, points, colour, width):
        self.line([self.at(*p) for p in points], colour, width)

    def tone(self, k):
        return tone(k, self.ground)

    def frame(self, a0, a1, b0, b1, colour, width):
        self.path([(a0, b0), (a1, b0), (a1, b1), (a0, b1), (a0, b0)], colour, width)

    def words(self, text, size, a, b, colour, anchor="mm", face="arial.ttf", squash=1.0):
        """Words size millimetres high, squash their width over the type's own."""
        font = ImageFont.truetype(FONTS + face, max(6, round(size * self.sy)))
        x0, y0, x1, y1 = font.getbbox(text)
        pad = 4
        mask = Image.new("L", (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), 0)
        ImageDraw.Draw(mask).text((pad - x0, pad - y0), text, font=font, fill=255)
        mask = mask.resize((max(1, round(mask.width * squash * self.sx / self.sy)), mask.height), Image.LANCZOS)
        x, y = self.p(*self.at(a, b))
        x -= {"l": 0, "m": mask.width / 2, "r": mask.width}[anchor[0]]
        self.img.paste(colour + (255,), (round(x), round(y - mask.height / 2)), mask)

    def loops(self, loops, a0, foot, top, colour, wide=None):
        """Closed loops over their height, (x, down), between a foot and a top from a0; wide, if given, their width."""
        k = top - foot
        across = k if wide is None else wide / max(p[0] for loop in loops for p in loop)
        mask = loops_mask(self.img.size, lambda x, y: self.p(*self.at(a0 + x * across, top - y * k)), loops)
        self.img.paste(colour + (255,), (0, 0), mask)

    def badge(self, a0, a1, foot, top, colour):
        """X68000 as the badge has it: the X an outlined bar with an outlined triangle either side, then the figures, leaning."""
        tall, wide = top - foot, a1 - a0
        x = lambda t: a0 + t * wide  # noqa: E731
        thin = tall * 0.12
        bar = [(0.047, 1.0), (0.18, 1.0), (0.283, 0.0), (0.147, 0.0)]
        right = [(0.193, 1.0), (0.32, 1.0), (0.24, 0.47)]
        left = [(0.003, 0.0), (0.128, 0.0), (0.082, 0.46)]
        for outline in (bar, right, left):
            points = [(x(t), foot + thin / 2 + v * (tall - thin)) for t, v in outline]
            self.path(points + points[:2], colour, thin)
        lean, w, r = 0.13 * tall, 0.118 * wide, 0.24 * tall
        for k, figure in enumerate("68000"):
            left_ = x(0.318 + 0.1385 * k) + 0.02 * wide
            self.figure(figure, left_, w, foot + 0.02 * tall, 0.93 * tall, lean, r, thin * 1.15, colour)

    def figure(self, figure, a, w, foot, tall, lean, r, thin, colour):
        """A figure of the badge: rounded loops, leaning."""
        def loop(b0, b1, start=0.0, stop=1.0):
            points = []
            for cx, cy, a0 in ((w - r, b1 - r, 0), (r, b1 - r, 90), (r, b0 + r, 180), (w - r, b0 + r, 270)):
                for i in range(7):
                    s, c = S.turn(a0 + 15 * i)
                    points.append((cx + r * c, cy + r * s))
            points = points + points[:1]
            n = len(points) - 1
            points = points[round(start * n):round(stop * n) + 1]
            place = [(a + u + lean * v / tall, foot + v) for u, v in points]
            self.path(place, colour, thin)
            for u, v in place:
                self.dot(u, v, thin / 2, colour)
        half = thin / 2
        if figure == "0":
            loop(half, tall - half)
        else:
            r = min(r, tall * 0.2)
            loop(half, tall * 0.52)
            if figure == "8":
                loop(tall * 0.52, tall - half)
            else:                                        # the 6's top: open at its right
                loop(tall * 0.3, tall - half, 0.0, 0.62)


# ---- The towers ------------------------------------------------------------------------------------------------------

def front():
    view = View("front", L.FRONT_BOX, "front")
    ink = C["ink"]
    view.badge(*L.BADGE, ink)
    for z0, z1 in (L.SCOOPS["left"], L.SCOOPS["right"]):  # the scoops' upper halves: they face down, and come out near black
        x0, x1 = L.LEFT if z0 < 200.0 else L.RIGHT
        for k in range(10):
            view.fill(x0, x1, z1 - (z1 - z0) * (0.45 - 0.045 * k), z1, view.tone(1.0 + 0.022 * (k + 1)))
    a0, a1, b0, b1 = L.MAKER
    view.loops(L.maker(), a0, b0, b1, ink, a1 - a0)
    for x, name in zip(L.SLOT_X, "01"):
        view.dot(x, L.DOTS_Z, 1.15, C["dark"])
        view.words(name, 2.2, x, L.NUMBERS_Z, view.tone(0.55))
        z0, z1, half = *L.SLOT_Z, L.SLOT_WIDE / 2
        view.fill(x - half - 0.5, x + half + 0.7, z0 - 0.7, z1 + 0.3, view.tone(1.13), r=half + 0.6)
        view.fill(x - half, x + half, z0, z1, C["dark"], r=half)
        z = L.EJECT_Z
        view.fill(x - 2.1, x + 2.1, z - 4.1, z + 4.1, view.tone(0.7), r=0.9)
        view.fill(x - 1.7, x + 1.7, z - 3.6, z + 3.7, C["cream"], r=0.7)
        view.fill(x - 0.6, x + 0.6, z - 1.0, z + 1.0, C["dark"])
    view.words("EJECT", 2.5, sum(L.SLOT_X) / 2, L.EJECT_Z + 0.4, view.tone(0.5))
    z = L.SCOOPS["right"][1] + 3.3
    for x, name, lit in zip(L.LAMPS_X, ("HIGH RESO.", "TIMER", "POWER"), ("ruby", None, "green")):
        view.words(name, 2.9, x - 0.4, z, view.tone(0.42), squash=0.95)
        if lit:
            view.dot(x, L.LAMPS_Z, 2.0, tuple(round(0.6 * a + 0.4 * b) for a, b in zip(view.ground, C[lit])))
        view.dot(x, L.LAMPS_Z, 1.25, C[lit] if lit else C["dark"])
    return view


def plinth():
    view = View("plinth", L.PLINTH_BOX, "plinth_front")
    dark, metal = C["dark"], tone(1.35, C["plinth_front"])
    view.fill(0.0, L.WIDE, 28.6, 31.0, view.tone(1.12))
    jack = lambda name: L.JACKS[name]  # noqa: E731
    x, z = jack("phones")
    view.dot(x, z, 4.6, view.tone(0.72))
    view.dot(x, z, 4.0, dark)
    view.dot(x, z, 2.6, (92, 92, 90))
    view.dot(x, z, 1.7, (12, 12, 12))
    x, z = jack("joystick")
    view.shape([(x - 10.6, z + 5.6), (x + 10.6, z + 5.6), (x + 9.0, z - 5.8), (x - 9.0, z - 5.8)], view.tone(0.7))
    view.shape([(x - 9.8, z + 5.0), (x + 9.8, z + 5.0), (x + 8.2, z - 5.2), (x - 8.2, z - 5.2)], dark)
    for row, count in ((1.5, 5), (-1.5, 4)):
        for k in range(count):
            view.dot(x + (k - (count - 1) / 2) * 2.77, z + row, 0.6, (206, 208, 204))
    x, z = jack("volume")
    view.dot(x, z, 7.3, view.tone(0.45))
    view.dot(x, z, 6.6, C["knob"])
    view.fill(x - 1.4, x + 1.4, z - 6.2, z + 6.2, tone(1.12, C["knob"]))
    view.fill(x + 1.0, x + 1.5, z - 6.2, z + 6.2, tone(0.7, C["knob"]))
    for name in ("keyboard", "mouse"):
        x, z = jack(name)
        view.dot(x, z, 6.8, metal)
        view.dot(x, z, 6.2, dark)
        view.dot(x, z, 4.6, (70, 72, 72))
        view.dot(x, z, 3.9, (24, 25, 25))
        for k in range(7):
            s, c = S.turn(-40 + 43 * k)
            view.dot(x + 2.6 * c, z + 2.6 * s, 0.5, (150, 152, 150))
    for name, x in (("PHONES", 20.0), ("JOY STICK 1", 47.0), ("VOLUME", 99.6), ("KEY BOARD", 118.2), ("MOUSE", 136.0)):
        view.words(name, 2.8, x, 6.4, WHITE, squash=0.95)
    view.words("POWER", 2.8, 55.8, 25.8, WHITE, squash=0.95)
    view.path([(62.4, 25.8), (66.6, 25.8)], WHITE, 0.45)
    return view


def top():
    """The towers from above: x across, y back."""
    view = View("top", L.TOP_BOX, "top")
    y0, y1 = L.GRILLES["y"]
    for name in ("left", "right"):
        a, b = L.GRILLES[name]
        view.fill(a - 0.9, b + 0.9, y0 - 1.0, y1 + 0.8, view.tone(0.55), r=3.0)
        view.fill(a, b, y0, y1, view.tone(0.97), r=2.4)
        layer = View("top", L.TOP_BOX, "top")
        c = y0 + a - L.RIBS
        k = 0
        while c < y1 + b:
            layer.path([(a, c - a), (b, c - b)], view.tone(0.6), 1.5)
            if name == "right" and k % 5 != 4:          # the vents between the ribs, in slanting bands
                for i in range(3):
                    s = a + 3.0 + (i + 0.5 * (k // 5 % 2)) * 17.0
                    layer.path([(s, c - s - 3.6), (s + 9.0, c - s - 12.6)], view.tone(0.36), 2.0)
            c += L.RIBS
            k += 1
        mask = Image.new("L", view.img.size, 0)
        ImageDraw.Draw(mask).rectangle([*view.p(*view.at(a + 2.0, y1 - 1.6)), *view.p(*view.at(b - 1.0, y0 + 2.0))], fill=255)
        view.img.paste(layer.img, (0, 0), mask)
    for a0, a1 in ((L.LEFT[0], L.GRILLES["left"][0]), (L.GRILLES["left"][1], L.LEFT[1]), (L.RIGHT[0], L.GRILLES["right"][0]),
                   (L.GRILLES["right"][1], L.RIGHT[1])):
        view.path([(a0, L.SEAM), (a1, L.SEAM)], view.tone(0.55), 0.8)
    (x0, b0), (x1, b1), r = L.BUTTONS
    for x, y in ((x0, b0), (x1, b1)):
        view.dot(x, y, r + 0.9, view.tone(0.45))
        view.dot(x, y, r, C["cream"])
    return view


def back():
    """The towers and the plinth from behind; a is x, so what's drawn is mirrored onto the back."""
    view = View("back", L.BACK_BOX, "case")
    a = lambda px: L.WIDE - (px - 273.0) / 233.0 * L.WIDE  # noqa: E731  (the photograph's pixels)
    z = lambda py: (579.0 - py) / 547.0 * L.HIGH  # noqa: E731
    box = lambda x0, y0, x1, y1, colour, r=0.0: view.fill(a(x1), a(x0), z(y1), z(y0), colour, r)  # noqa: E731
    dark, line, steel = C["dark"], view.tone(0.5), (168, 166, 154)
    view.fill(0.0, L.WIDE, 0.0, 31.0, C["plinth"])
    box(274, 38, 336, 313, line)
    box(275, 39, 304.4, 312, view.tone(1.04))
    box(305.6, 39, 335, 312, view.tone(1.04))
    for x, y in ((282, 45), (324, 45), (346, 45), (292, 305), (323, 305), (348, 322), (440, 56), (434, 286), (434, 500), (349, 504)):
        view.dot(a(x), z(y), 2.2, (78, 76, 70))
    view.dot(a(348), z(186), 7.6, (128, 132, 130))
    box(335, 208, 356, 268, dark, 1.0)
    for x, y in ((318, 326), (445, 229)):
        view.dot(a(x), z(y), 5.0, (150, 138, 104))
    for x, y, r in ((345, 342, 6.6), (340, 373, 9.0), (312, 408, 5.6)):
        view.dot(a(x), z(y), r, dark)
        view.dot(a(x), z(y), r * 0.55, (74, 74, 72))
    for x0, y0, x1, y1 in ((305, 424, 322, 487), (340, 403, 357, 488), (429, 366, 447, 474), (461, 378, 486, 502)):
        box(x0, y0, x1, y1, steel, 1.0)
        box(x0 + 5, y0 + 13, x1 - 5, y1 - 13, dark, 1.0)
    fan = View("back", L.BACK_BOX, "dark")               # the fan's vents: slats one way, wider bars across them
    for k in range(-8, 18):
        fan.path([(a(420 + 12 * k), z(62)), (a(420 + 12 * k + 91), z(153))], view.tone(0.95), 3.2)
    for k in range(1, 8):
        fan.path([(a(420 + 25 * k), z(62)), (a(420 + 25 * k - 91), z(153))], view.tone(0.95), 4.4)
    mask = Image.new("L", view.img.size, 0)
    ImageDraw.Draw(mask).rectangle([*view.p(*view.at(a(501), z(62))), *view.p(*view.at(a(420), z(153)))], fill=255)
    view.img.paste(fan.img, (0, 0), mask)
    box(434, 178, 461, 199, (222, 224, 222), 1.0)
    for x0, y0, x1, y1 in ((425, 249, 465, 276), (467, 281, 484, 319), (419, 301, 446, 329)):
        box(x0, y0, x1, y1, dark, 1.2)
    box(294, 546, 377, 569, steel, 1.0)
    box(306, 551, 365, 564, dark, 1.0)
    for x in (399, 427):
        view.dot(a(x), z(558), 4.2, dark)
    box(451, 549, 482, 567, dark, 1.0)
    return view


def side():
    view = View("side", L.SIDE_BOX, "case")
    view.path([(L.SEAM, 31.0), (L.SEAM, L.HIGH)], view.tone(0.74), 1.0)
    view.path([(L.SEAM + 1.0, 31.0), (L.SEAM + 1.0, L.HIGH)], view.tone(1.05), 0.9)
    return view


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def legends(view, key, box):
    legend, (a0, a1, b0, b1), ink = key[0].strip(), box, C["ink"]
    cx, cz = (a0 + a1) / 2, (b0 + b1) / 2
    if legend in ("⇦", "⇧", "⇨", "⇩"):
        s, c = S.turn({"⇨": 0, "⇧": 90, "⇦": 180, "⇩": 270}[legend])
        arrow = [(-4.0, -1.0), (0.6, -1.0), (0.6, -2.3), (4.2, 0.0), (0.6, 2.3), (0.6, 1.0), (-4.0, 1.0), (-4.0, -1.0)]
        view.path([(cx + u * c - v * s, cz + u * s + v * c) for u, v in arrow], ink, 0.5)
    elif legend == "RETURN":
        view.path([(cx + 3.4, cz + 9.0), (cx + 3.4, cz - 4.0), (cx - 1.0, cz - 4.0)], ink, 0.5)
        view.path([(cx - 1.0, cz - 2.4), (cx - 4.2, cz - 4.0), (cx - 1.0, cz - 5.6), (cx - 1.0, cz - 2.4)], ink, 0.5)
    elif legend in KANA and key[1] < L.KEYBOARD["left"] + L.ED * L.U:
        view.words(legend, 3.9, a0 + 3.4, cz - 0.2, ink)
        view.words(KANA[legend], 3.9, a1 - 3.6, b0 + 3.4, ink, face=GOTHIC)
        if legend in SHIFTED:
            view.words(SHIFTED[legend], 3.6, a0 + 3.4, b1 - 2.6, ink, face=GOTHIC if legend == "0" else "arial.ttf")
    elif ord(legend[:1] or " ") > 0x3000:
        lines = [legend[:2], legend[2:]] if legend == "記号入力" else [legend]
        for k, line in enumerate(lines):
            view.words(line, 4.0, cx, cz + 1.4 + (2.2 - 4.4 * k if len(lines) > 1 else 0.0), ink, face=GOTHIC,
                       squash=min(1.0, 2.9 / len(line)))
    elif legend:
        lines = legend.split("\n")
        for k, line in enumerate(lines):
            size = 4.4 if len(line) == 1 else 3.2
            view.words(line, size, cx, cz + 0.8 + (len(lines) - 1) * 1.9 - 3.8 * k, ink, squash=0.86 if len(line) > 1 else 1.0)
    if legend in L.LED_KEYS:
        view.fill(cx - 2.6, cx + 2.6, b0 + 0.4, b0 + 2.6, (92, 92, 82), r=0.3)


def keyboard():
    view = View("keys", L.KEYS_BOX, "deck")
    left, u = L.KEYBOARD["left"], L.U
    edge, well = view.tone(0.8), C["well"]
    cells = {}
    for key in L.keys():                                 # the wells: a block's keys share one
        _, x0, x1, y0, y1, _ = key
        view.fill(x0 - 1.3, x1 + 1.3, y0 - 1.3, y1 + 1.3, edge, r=1.2)
        cells[key] = (x0 - 0.6, x1 + 0.6, y0 - 0.6, y1 + 0.6)
    for box in cells.values():
        view.fill(*box, well, r=0.8)
    for key in L.keys():
        box = L.key_top(key)
        view.fill(box[0] - 0.4, box[1] + 0.4, box[2] - 0.4, box[3] + 0.4, C["key"], r=1.4)
        legends(view, key, box)
    view.loops(L.maker(), left + 5.0, 171.5, 174.7, C["ink"], 23.5)
    a, foot = left + 21.3 * u - 11.0, 36.0
    view.badge(a, a + 33.0, foot, foot + 5.6, C["ink"])
    view.frame(left + 2.6 * u, left + 15.15 * u, 167.0, 178.0, view.tone(0.84), 0.6)
    strip = (left + 1.65 * u, left + 13.55 * u, 30.5, 42.0)  # the strip that says what the keys under it do
    view.fill(*strip, view.tone(1.05))
    view.path([(strip[0], 36.2), (strip[1], 36.2)], view.tone(0.72), 0.4)
    for x, words in ((4.0, "← 文節移動 →"), (6.8, "次 候 補"), (9.3, "漢字変換"), (11.9, "全文確定")):
        view.words(words, 2.8, left + x * u, 33.4, view.tone(0.55), face=GOTHIC)
    return view


# ---- The display -----------------------------------------------------------------------------------------------------

def display():
    view = View("display", L.DISPLAY_BOX, "display_front")
    a0, a1, b0, b1 = L.DOOR
    view.frame(a0, a1, b0, b1, view.tone(0.6), 0.9)
    view.path([(a0, b1 - 1.1), (a1, b1 - 1.1)], view.tone(1.1), 0.7)
    view.path([(L.LED_PANEL[1], b0), (L.LED_PANEL[1], b1), (a1, b1)], view.tone(0.6), 0.9)
    view.loops(L.maker(), a0 + 7.0, 50.5, 53.4, C["ink"], 20.0)
    for a in (-22.5, -19.0):
        view.dot(a, 57.0, 0.9, C["dark"])
    for i in range(2):
        for k in range(3):
            a, b = 107.5 + 16.5 * i, 55.0 - 11.0 * k
            view.words(("アナログ", "デジタル", "コンピュータ", "テレビ", "ビデオ", "電源")[2 * k + i], 2.8, a, b, view.tone(0.55), face=GOTHIC,
                       squash=0.8)
            view.dot(a, b - 3.6, 1.0, C["dark"])
    a, b, w, h = L.PILL
    view.fill(a - w / 2, a + w / 2, b - h / 2, b + h / 2, view.tone(0.55), r=h / 2)
    view.fill(a - w / 2 + 1.2, a + w / 2 - 1.2, b - h / 2 + 1.2, b + h / 2 - 1.2, C["dark"], r=h / 2 - 1.2)
    view.fill(a - 11.0, a - 2.0, b - 6.6, b + 6.6, (112, 110, 92), r=1.0)
    view.fill(a + 3.0, a + 12.0, b - 6.6, b + 6.6, C["red"], r=1.0)
    a, b, w, h = L.SENSOR
    view.fill(a - w / 2, a + w / 2, b - h / 2, b + h / 2, C["dark"], r=0.8)
    return view


def vents():
    """The display's side: y back from its front, z up."""
    view = View("vents", L.VENTS_BOX, "display")
    view.path([(L.DISPLAY["seam"], 20.0), (L.DISPLAY["seam"], 341.0)], view.tone(0.5), 1.6)
    for z0, z1, rows in ((214.7, 267.5, 11), (68.3, 141.5, 14)):
        for k in range(rows):
            z = z0 + (z1 - z0) * k / (rows - 1)
            view.fill(183.0, 354.0, z - 1.1, z + 1.1, view.tone(0.62))
            for i in range(6):
                view.fill(192.0 + 27.5 * i, 208.0 + 27.5 * i, z - 1.1, z + 1.1, C["dark"])
    return view


def display_back():
    view = View("display_back", L.DISPLAY_BOX, "display")
    a = lambda px: 173.0 - (px - 58.0) / 711.0 * 346.0  # noqa: E731  (the photograph's pixels)
    z = lambda py: 290.0 - (py - 172.0) / 620.0 * 262.0  # noqa: E731
    box = lambda x0, y0, x1, y1, colour: view.fill(a(x1), a(x0), z(y1), z(y0), colour, 1.5)  # noqa: E731
    box(118, 205, 218, 335, C["dark"])
    box(270, 368, 532, 532, C["dark"])
    box(408, 456, 528, 512, (196, 160, 104))
    box(122, 626, 516, 784, view.tone(0.7))
    box(130, 632, 510, 778, (166, 162, 138))
    for x in (148, 184, 218):
        for y in (657, 706):
            view.dot(a(x), z(y), 4.0, (200, 160, 70))
    box(270, 643, 348, 685, C["dark"])
    box(368, 648, 472, 684, (150, 146, 132))
    box(388, 656, 454, 676, C["dark"])
    view.dot(a(304), z(747), 12.0, C["dark"])
    for k in range(12):
        for y0, y1 in ((640, 680), (712, 752)):
            x = 572 + 13 * k
            box(x, y0, x + 6, y1, C["dark"])
    return view


# ---- The mouse and the disk ------------------------------------------------------------------------------------------

def mouse():
    view = View("mouse", L.MOUSE_BOX, "mouse")
    y = 52.5 - L.MOUSE["split"]
    view.path([(-36.5, y), (36.5, y)], view.tone(0.52), 1.0)
    view.path([(0.0, y), (0.0, 52.5)], view.tone(0.52), 1.0)
    for k in range(7):
        s = -5.4 + 1.8 * k
        half = max(0.0, 36.0 - s * s) ** 0.5
        view.path([(-14.0 + s, 42.0 - half), (-14.0 + s, 42.0 + half)], view.tone(0.75), 0.7)
    return view


def disk(made_up):
    """The disk standing in the slot, from the right: a back from its outer edge, b up; its label by that edge, read from below."""
    view = View("disk", L.DISK_BOX, "disk")
    middle = L.DISK["size"] / 2
    view.dot(middle, middle, 19.5, tone(1.7, C["disk"]))
    view.dot(middle, middle, 17.0, C["hub"])
    view.dot(middle, middle, 14.3, (128, 128, 132))
    view.dot(middle, middle, 13.0, C["hub"])
    view.fill(96.0, 129.0, middle - 5.5, middle + 5.5, C["hub"], r=5.5)
    view.fill(6.0, 40.0, 12.0, 121.0, C["label"], r=1.0)
    view.fill(6.0, 9.0, 12.0, 121.0, C["red"])
    game = screens_print.made_up(*L.GAME, made_up)
    logo = game.logo.convert("RGBA")
    logo = logo.crop(logo.getbbox())
    w, h = round(96.0 * view.sy), round(24.0 * view.sx)
    k = min(w / logo.width, h / logo.height)
    logo = logo.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS).rotate(90, expand=True)
    x, y = view.p(*view.at(24.5, 66.5))
    view.img.alpha_composite(logo, (round(x - logo.width / 2), round(y - logo.height / 2)))
    return view


def main():
    made_up, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    img = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (front(), plinth(), top(), back(), side(), keyboard(), display(), vents(), display_back(), mouse(), disk(made_up)):
        view.paste(img)
    draw = ImageDraw.Draw(img)
    for name, (x, y) in L.SWATCHES.items():
        draw.rectangle([x - 22, y - 22, x + 21, y + 21], fill=C[name])
    img.save(os.path.join(out, "x68000_print.png"))
    S.frame(0, made_up).save(os.path.join(out, "x68000_screen.png"))
    print("x68000_print.png, x68000_screen.png")


if __name__ == "__main__":
    main()
