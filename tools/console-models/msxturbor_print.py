"""The MSX turbo R card's printing, for the console theme's MSX turbo R model (tools/console-models/msxturbor.py). msxturbor_layout.py has
the measurements and where each part is in the atlas.

Writes two images into a folder:
- msxturbor_print.png: the FS-A1GT's keyboard from above (each key's top with its letter, signs and kana, the MSX VIEW badge, the maker's
  name), its black band (A1 GT, the switches, PCM, MIDI, the lights' names), its back from above, its two ends, its back's sockets; the
  3.5-inch disk's two sides (a made-up game, Odyssey); the display's strip of controls and its back; swatches. MSX and Panasonic are the
  real ones (msx_lettering.svg, threedo_lettering.svg); A1 GT is drawn after the photographs; the rest is Arial and Yu Gothic.
- msxturbor_screen.png: the glass at VIDEO_PX showing the game's title: the still of the model's `video` material, and the first and last
  frame of its video (msxturbor_screens.py draws it).

Run it with the system Python (Pillow, numpy):

    python tools/console-models/msxturbor_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import msx_print as M  # noqa: E402
import msxturbor_layout as L  # noqa: E402
import msxturbor_screens as S  # noqa: E402
from atari_st_print import arc, tone  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
INK, VIOLET, LABEL, CREAM, MARK, CASE, BLACK = (C[n] for n in ("ink", "violet", "label", "cream", "mark", "case", "black"))
KANA = "YuGothB.ttc"


class View(M.View):
    """A region of the model's faces, drawn in millimetres: x from x0, and y up from y0, its foot."""

    def __init__(self, name, ground, span=None):
        x0, x1, y0, y1 = L.SPAN[span or name]
        Region.__init__(self, L.REGIONS[name], x1 - x0, y1 - y0, ground)
        self.at = lambda x, y: (x - x0, y1 - y)

    def fill(self, x0, x1, y0, y1, colour, r=0.0):
        (ax, ay), (bx, by) = self.at(x0, y1), self.at(x1, y0)
        self.rect_(min(ax, bx), ay, max(ax, bx), by, colour, r=r)        # a turned view's left is its right

    def text(self, words, tall, x, y, colour, anchor="mm", font="arial.ttf", bold=0.0):
        """Words `tall` high (their capitals, or a kana's square)."""
        size = tall / (0.716 if font.startswith("arial") else 0.86)
        face = ImageFont.truetype(FONTS + font, max(8, round(size * self.sx)))
        self.draw.text(self.p(*self.at(x, y)), words, font=face, fill=colour, anchor=anchor, stroke_width=round(bold * self.sx), stroke_fill=colour)

    def shaped(self, loops, colour):
        """Loops of points filled, a counter taking away from its letter."""
        mask = Image.new("L", self.img.size, 0)
        for loop in loops:
            one = Image.new("L", self.img.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*self.at(*p)) for p in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.img.paste(colour + (255,), (0, 0), mask)

    def real(self, name, ends, foot, top, colour):
        """One of the real words, between its ends and from its foot to its top."""
        loops = L.outlines(name)
        wide = max(x for loop in loops for x, _ in loop)
        self.shaped([[(ends[0] + x / wide * (ends[1] - ends[0]), top - down / 10 * (top - foot)) for x, down in loop] for loop in loops], colour)

    def outline(self, points, width, colour):
        self.stroke(list(points) + [points[0]], width, colour)

    def soft(self, x0, x1, y0, y1, k0, k1, ground, steps=10):
        """A strip whose tone runs from k0 at its foot to k1 at its top."""
        for j in range(steps):
            a, b = y0 + (y1 - y0) * j / steps, y0 + (y1 - y0) * (j + 1) / steps
            self.fill(x0, x1, a, b + 0.05, tone(k0 + (k1 - k0) * (j + 0.5) / steps, ground))


# ---- The deck --------------------------------------------------------------------------------------------------------

def boxed(view, sign, x, y):
    """The sign a graph key gives, in its little box: a kanji, or a corner of a table."""
    r = 1.45
    view.outline([(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)], 0.22, INK)
    lines = {"┌": "ES", "┬": "WES", "┐": "WS", "│": "NS", "├": "NES", "┼": "NESW", "┤": "NSW", "└": "NE", "┴": "NWE", "┘": "NW"}.get(sign)
    if lines:
        for way in lines:
            dx, dy = {"N": (0, r), "S": (0, -r), "E": (r, 0), "W": (-r, 0)}[way]
            view.stroke([(x, y), (x + dx, y + dy)], 0.24, INK)
    elif sign == "╳":
        view.stroke([(x - r, y - r), (x + r, y + r)], 0.24, INK)
        view.stroke([(x - r, y + r), (x + r, y - r)], 0.24, INK)
    else:
        view.text(sign, 2.1, x, y, INK, font=KANA)


SMALL_WORDS = {"ESC": "中断", "BS": "後退", "CTRL": "機能切替", "CAPS": "大/小", "GRAPH": "全角/半角", "かな": "かな/カナ"}


def word_key(view, key, x0, x1, s0, s1):
    """A grey key: its word, and the word processor's small one over it."""
    x, name = (x0 + x1) / 2, key.name
    if name == "PAUSE":
        view.fill(x - 10.6, x + 10.6, s0 + 1.4, s1 - 1.0, tone(0.4, C["house"]), r=5.2)
        view.fill(x - 10.0, x + 10.0, s0 + 2.0, s1 - 1.6, C["dark"], r=4.7)
        view.fitted("PAUSE", 3.7, x - 6.6, x + 6.6, (s0 + s1) / 2 - 1.7, INK)
    elif name == "SPACE":
        view.fitted("SPACE", 3.4, -35.6, -18.8, s0 + 5.6, INK, "arialbd.ttf")
        view.text("前候補", 2.3, -50.4, s1 - 5.3, INK, font=KANA)
        view.text("変換/次候補", 2.3, -50.4, s1 - 8.6, INK, font=KANA)
    elif name == "RETURN":
        view.text("部分確定", 2.4, x, s1 - 3.0, INK, font=KANA)
        a, b = x + 0.2, s1 - 9.4                             # the arrow, an outline
        view.outline([(a, b), (a + 2.8, b), (a + 2.8, b - 10.6), (a + 1.6, b - 13.0), (a - 2.0, b - 13.6), (a - 2.0, b - 15.4), (a - 6.2, b - 12.4),
                      (a - 2.0, b - 9.6), (a - 2.0, b - 11.2), (a - 0.4, b - 11.0), (a, b - 9.8)], 0.42, INK)
        view.fitted("RETURN", 3.4, x - 6.2, x + 6.2, s0 + 2.0, INK)
    elif name in ("取消", "実行"):
        view.text("実　行" if name == "実行" else name, 4.0, x, (s0 + s1) / 2, INK, font=KANA)
    elif name == "かな":
        view.text(name, 4.0, x, s0 + 4.6, INK, font=KANA)
        view.text(SMALL_WORDS[name], 2.0, x, s1 - 4.0, INK, font=KANA)
    else:
        small = SMALL_WORDS.get(name)
        half = min((x1 - x0) / 2 - 0.9, 1.42 * len(name))
        view.fitted(name, 3.7, x - half, x + half, s0 + (3.0 if small else 5.6), INK)
        if small:
            view.text(small, 2.2, x, s1 - 4.2, INK, font=KANA)


def light_key(view, key, x0, s0):
    """A light key: its letter and its sign at the left, its kana at the right, the small kana and the boxed sign over that."""
    if key.name != "_":
        view.text(key.name, 3.5, x0 + 2.6, s0 + 3.6, INK, bold=0.05)
    if key.sign:
        view.text(key.sign, 3.3, x0 + 2.6, s0 + 10.4, INK, bold=0.05)
    view.text(key.kana, 3.6, x0 + 8.6, s0 + 3.6, INK, font=KANA)
    if key.small:
        view.text(key.small, 2.0, x0 + 8.8, s0 + 7.8, INK, font=KANA)
    if key.boxed:
        boxed(view, key.boxed, x0 + 9.0, s0 + 11.8)


def key_tops(view):
    for key in L.KEYS:
        x0, x1, s0, s1 = key.top()
        ground = C[key.tone]
        view.fill(x0 - 1.4, x1 + 1.4, s0 - 1.4, s1 + 0.7, tone(0.97, ground))
        view.fill(x0, x1, s0, s1, ground, r=1.2)
        view.fill(x0 + 0.6, x1 - 0.6, s0, s0 + 0.9, tone(1.1, ground), r=0.4)
        if key.pad:
            view.text(key.name, 3.8, x0 + 3.0, s1 - 4.2, INK, bold=0.05)
        elif key.tone == "light":
            light_key(view, key, x0, s0)
        else:
            word_key(view, key, x0, x1, s0, s1)
    for x0, legend, kanji in L.FUNCTION:
        view.fill(x0, x0 + L.F_STEP, 139.6, 148.5, C["dark"])
        view.fill(x0, x0 + L.F_STEP, 148.5, 153.0, tone(0.9, C["dark"]))
        middle = x0 + L.F_STEP * (0.36 if kanji else 0.5)
        half = min(11.0, 1.2 * len(legend.replace(" ", "")) + (1.4 if "/" in legend else 0.6))
        view.fitted(legend, 3.3, middle - half, middle + half, 142.2, INK)
        if kanji:
            view.text(kanji, 2.4, x0 + 19.4, 143.8, INK, font=KANA)
    for name, ((x, s), (tx, ts), words) in L.CURSOR_MARKS.items():
        points = L.CURSOR[name]
        view.shape(points, C["dark"])
        if name in ("left", "right"):                        # the hollow for the finger
            view.circle(*view.at(tx, ts), 8.6, tone(0.93, C["dark"]))
        dx, dy = {"up": (0, -1), "down": (0, 1), "left": (1, 0), "right": (-1, 0)}[name]
        view.stroke([(x + 5.6 * dx + 5.9 * dy, s + 5.6 * dy + 5.9 * dx), (x, s), (x + 5.6 * dx - 5.9 * dy, s + 5.6 * dy - 5.9 * dx)], 0.8, INK)
        view.text(words, 2.3, tx, ts, INK, font=KANA)


def badge(view):
    """MSX VIEW, in the keys' corner."""
    x0, x1, s0, s1 = L.BADGE
    split = -169.4
    view.fill(x0 - 0.4, x1 + 0.4, s0 - 0.4, s1 + 0.4, tone(0.62, CASE), r=1.2)
    view.fill(x0, x1, s0, s1, C["slate"], r=1.0)
    view.fill(x0, split, s0, s1, C["navy"], r=1.0)
    view.real("msx", (-187.4, -171.4), 42.5, 48.2, CREAM)
    view.fitted("VIEW", 5.2, -168.4, -152.0, 42.7, CREAM, "arialbd.ttf")
    view.fitted("MUSIC AND", 1.6, -182.4, -170.4, 39.2, CREAM)
    view.fitted("VISUAL", 1.6, -168.2, -160.8, 39.2, CREAM)


def deck():
    """The keyboard from above, in the deck's own frame."""
    view = View("deck", CASE)
    view.soft(-206.0, 206.0, 160.0, 173.0, 1.0, 0.86, CASE)               # where it turns up to the band
    x0, x1, top = L.PANEL
    for d, k in ((0.0, 0.62), (-0.55, 1.16)):
        view.stroke([(x0, 133.0), (x0, top + d), (x1, top + d), (x1, 133.0)], 0.5, tone(k, CASE))
    badge(view)
    view.real("panasonic", (-25.8, 23.9), 15.4, 22.8, C["name"])
    key_tops(view)
    return view


# ---- The band --------------------------------------------------------------------------------------------------------

def note(view, x0, x1, b0, b1):
    """The quaver in its box."""
    view.outline([(x0, b0), (x1, b0), (x1, b1), (x0, b1)], 0.36, LABEL)
    view.shape([(x0 + 2.2 + 1.45 * math.cos(t / 8 * math.pi), b0 + 1.7 + 1.1 * math.sin(t / 8 * math.pi) + 0.35 * math.cos(t / 8 * math.pi))
                for t in range(16)], LABEL)
    view.fill(x0 + 3.2, x0 + 3.65, b0 + 1.8, b1 - 0.7, LABEL)
    view.shape([(x0 + 3.2, b1 - 0.7), (x1 - 0.6, b0 + 3.9), (x1 - 0.7, b0 + 2.7), (x0 + 3.6, b0 + 4.6)], LABEL)


def switches(view):
    """The band's left half: the autofire's light and slider, the switch for the built-in software, RESET's word."""
    ground = C["band"]
    view.outline([(-129.6, 5.8), (-7.6, 5.8), (-7.6, 25.6), (-129.6, 25.6)], 0.5, tone(0.5, ground))
    view.dot(-121.8, 18.7, 2.3, tone(1.9, ground))
    view.dot(-121.8, 18.7, 1.6, C["off_red"])
    view.text("連射", 3.0, -121.8, 13.5, VIOLET, font=KANA)
    a, b, c, d = L.RATE["slot"]
    view.fill(a, b, c, d, tone(0.45, ground))
    view.text("切", 2.6, -109.6, 17.2, VIOLET, font=KANA)
    for k in range(10):
        view.fill(-106.2 + 2.05 * k, -105.85 + 2.05 * k, 15.8, 18.4, VIOLET)
    view.text("速い", 2.4, -84.7, 17.3, VIOLET, font=KANA)
    view.text("連射速度", 3.2, -74.4, 17.2, VIOLET, font=KANA)
    for x0, x1 in ((-110.9, -108.2), (-87.4, -82.0), (-34.2, -31.4), (-27.8, -24.8)):
        view.fill(x0, x1, 15.2, 15.5, VIOLET)
    view.text("内蔵ソフト", 3.2, -44.2, 17.2, VIOLET, font=KANA)
    view.text("入", 2.6, -32.8, 17.2, VIOLET, font=KANA)
    view.text("切", 2.6, -26.3, 17.2, VIOLET, font=KANA)
    view.text("リセット", 3.1, -15.2, 17.2, VIOLET, font=KANA)
    view.fill(-33.7, -14.6, 6.4, 14.4, tone(0.45, ground))
    view.fill(-29.6, -19.6, 7.0, 13.8, C["knob"])
    for k in range(6):
        view.dot(-27.6 + 3.0 * (k % 3), 8.8 + 3.2 * (k // 3), 1.0, tone(1.6, C["knob"]))
    view.fill(-6.4, 0.2, 8.6, 25.6, tone(0.4, ground))


def lights(view):
    """The band's right half: PCM, MIDI and the microphone, the six lights' windows over their names, the ribs."""
    ground = C["band"]
    view.fill(0.6, 13.6, 6.4, 25.6, tone(0.82, ground))
    for k in range(11):
        x = 21.2 + 16.38 * k
        for b0, b1 in ((0.0, 6.2), (26.6, 37.5)):
            view.fill(x - 0.45, x + 0.45, b0, b1, tone(0.55, ground))
            view.fill(x + 0.45, x + 0.9, b0, b1, tone(1.7, ground))
    view.fill(18.4, 187.6, 9.8, 22.6, BLACK)
    note(view, 20.8, 27.4, 13.3, 20.0)
    view.fitted("PCM", 4.9, 28.6, 41.6, 15.1, LABEL)
    view.fitted("MSX-MUSIC", 1.6, 28.6, 42.0, 13.2, tone(0.62, LABEL))
    view.fitted("MIDI", 6.8, 44.5, 63.2, 13.2, C["teal"], "arialbd.ttf")
    view.dot(73.0, 19.2, 1.7, tone(1.6, ground))
    view.dot(73.0, 19.2, 1.2, (4, 4, 5))
    view.fitted("MIC", 3.1, 69.0, 76.6, 12.5, LABEL)
    step, dark = L.LIGHTS["step"], C["navy"]
    for k, words in enumerate(("電　源", "CAPS", "か　な", "PAUSE", "高速モード", "FDD IN USE")):
        x = 87.4 + step * k
        view.fill(x, x + step - 0.65, 12.3, 16.9, LABEL)
        if words.isascii():
            half = min(6.6, 1.05 * len(words) + 1.0)
            view.fitted(words, 3.0, x + 7.8 - half, x + 7.8 + half, 13.1, dark)
        else:
            view.text(words, 2.7 if len(words) > 3 else 3.3, x + 7.8, 14.6, dark, font=KANA)
        w, h = L.LIGHTS["size"]
        at = L.LIGHTS["first"] + step * k
        view.fill(at - w / 2, at + w / 2, L.LIGHTS["b"] - h / 2, L.LIGHTS["b"] + h / 2, C["off_red"])


def band():
    """The black face, turning over to the roof: b up it from its foot. Black, but its shape shows: lighter where it turns to the light."""
    ground = C["band"]
    view = View("band", ground)
    view.soft(-213.5, 213.5, 0.0, 24.0, 1.0, 0.9, ground)
    view.soft(-213.5, 213.5, 24.0, 30.0, 0.95, 2.3, ground)
    view.soft(-213.5, 213.5, 30.0, 37.5, 2.3, 2.7, ground)
    view.shaped(L.A1, VIOLET)
    for letter in L.GT:
        view.shaped([letter], C["gold"])
    switches(view)
    lights(view)
    return view


# ---- The back, from above --------------------------------------------------------------------------------------------

def top():
    """The roof, the lip behind it, and the back's top with the first cartridge slot's lid."""
    ground = CASE
    view = View("top", ground)
    at = lambda t: 212.0 + t * 0.994  # noqa: E731                         # t up the back's top, as the photograph was read
    for x0, x1 in ((-193.4, -110.6), (18.3, 193.5)):                       # the shallow channel along its back
        view.soft(x0, x1, at(45.0), at(50.6), 1.16, 0.82, ground)
    a, b = L.LID["x"]
    y0, y1 = L.LID["y"]
    c, d, foot = L.LID["notch"]
    view.fill(a, b, y0, y1, tone(1.03, ground))
    for k, off in ((0.6, 0.0), (1.14, 0.55)):
        view.outline([(a + off, y0 + off), (b - off, y0 + off), (b - off, y1), (a + off, y1)], 0.55, tone(k, ground))
    view.fill(c, d, foot, y0, tone(0.72, ground), r=1.6)
    view.fill(c + 0.8, d - 0.8, foot + 0.4, foot + 3.0, tone(0.98, ground), r=1.0)
    view.fitted("DOUBLE SLOTS", 2.9, -156.2, -126.0, at(35.4), MARK, "arialbd.ttf")
    view.shape([(-123.9, at(35.3)), (-120.2, at(35.3)), (-120.2, at(38.7)), (-122.05, at(43.0)), (-123.9, at(38.7))], MARK)
    view.shape([(-118.8, at(35.3)), (-115.2, at(35.3)), (-111.2, at(37.0)), (-115.2, at(38.7)), (-118.8, at(38.7))], MARK)
    for digit, x in (("2", -122.05), ("1", -117.0)):
        view.text(digit, 2.2, x, at(37.0), ground, font="arialbd.ttf")
    view.outline([(-156.0, at(25.9)), (-148.2, at(25.9)), (-148.2, at(30.2)), (-156.0, at(30.2))], 0.3, MARK)
    view.text("ご注意", 2.1, -152.1, at(28.0), MARK, font=KANA)
    view.text("カートリッジの抜き差しは電源", 2.0, -145.0, at(28.3), MARK, "lm", KANA)
    view.text("切の状態で行なってください。", 2.0, -145.0, at(24.6), MARK, "lm", KANA)
    view.fitted("PERSONAL COMPUTER FS-A1GT", 3.0, 47.9, 124.0, at(35.7), MARK, "arialbd.ttf")
    view.fill(47.6, 70.8, at(24.9), at(34.3), MARK)
    view.real("msx", (49.6, 59.6), at(29.2), at(32.9), ground)
    view.fitted("turbo", 2.4, 49.3, 59.6, at(26.4), ground, "arialbd.ttf")
    view.fill(62.0, 70.0, at(25.6), at(33.5), ground)
    view.fitted("R", 6.6, 63.4, 68.8, at(26.2), MARK, "ariblk.ttf")
    view.fitted("RAM512K", 2.0, 72.4, 86.4, at(28.6), MARK, "arialbd.ttf")
    view.fitted("VRAM128K", 2.0, 72.4, 88.8, at(24.8), MARK, "arialbd.ttf")
    for words, x1, t in (("MIDI  INTERFACE", 123.7, 31.8), ("MSX  VIEW  SOFT", 123.6, 28.3), ("COLOR  WORD  PROCESSOR", 142.8, 24.6)):
        view.fill(95.9, 97.3, at(t + 0.3), at(t + 1.7), MARK)
        view.fitted(words, 2.0, 98.0, x1, at(t), MARK, "arialbd.ttf")
    drive_mark(view, at)
    return view


def drive_mark(view, at):
    """FDD and the arrow to the drive, as outlines."""
    line = lambda points: view.outline([(x, at(t)) for x, t in points], 0.42, MARK)  # noqa: E731
    line([(158.0, 23.3), (158.6, 37.3), (163.4, 37.3), (163.3, 35.6), (160.0, 35.5), (159.9, 31.3), (162.7, 31.3), (162.7, 29.7), (159.7, 29.7), (159.2, 23.3)])
    for x in (164.0, 170.9):
        line([(x, 23.2), (x + 0.6, 37.3), (x + 3.6, 37.2), (x + 5.1, 35.0), (x + 5.8, 30.0), (x + 5.0, 25.4), (x + 3.2, 23.2)])
        line([(x + 1.6, 24.8), (x + 2.0, 35.6), (x + 3.2, 35.5), (x + 4.0, 33.8), (x + 4.3, 30.0), (x + 3.8, 26.4), (x + 2.8, 24.8)])
    line([(178.4, 23.4), (178.8, 36.9), (185.4, 30.0)])


# ---- The two ends and the sockets ------------------------------------------------------------------------------------

def side(name):
    """An end from the side, y across from the front: the band's black, the roof's end and the lip's, their seams. The left one is
    drawn turned, as it's seen, its front at the right."""
    turned = name == "left"
    view = View(name, C["side"], "end")
    if turned:
        view.at = lambda y, z: (292.0 - y, 85.0 - z)
    ground = C["side"]
    foot = lambda y: 55.0 if turned else 56.0 + 6.0 * min(1.0, max(0.0, (y - 172.0) / 8.0))  # noqa: E731
    view.shape([(170.5, foot(170.5)), (189.2, foot(189.2)), (189.2, 90.0), (180.0, 90.0)], C["band"])
    view.shape([(189.2, foot(189.2)), (206.8, foot(206.8)), (209.4, 90.0), (189.2, 90.0)], C["roof"])
    dark = tone(0.6, ground)
    view.stroke([(172.0, foot(172.0) - 0.3), (189.2, foot(189.2) - 0.3), (206.8, foot(206.8) - 0.3)], 0.6, dark)
    view.stroke([(189.2, foot(189.2)), (189.2, 82.0)], 0.6, dark)
    view.stroke([(206.8, foot(206.8)), (209.0, 82.0)], 0.6, dark)
    if turned:
        power(view, ground)
    else:
        drive(view, ground)
    return view


def power(view, ground):
    """The left end: the battery's lid and the power switch."""
    view.fill(170.0, 208.8, 9.6, 26.8, tone(0.62, ground), r=2.4)
    view.fill(170.8, 187.0, 10.4, 26.0, tone(0.86, ground), r=1.8)
    view.fill(190.4, 208.0, 10.4, 26.0, tone(1.02, ground), r=1.8)
    view.fill(174.0, 188.6, 0.8, 13.0, C["well"])
    view.text("0", 2.4, 176.8, 31.6, tone(0.78, ground))
    view.text("1", 2.4, 183.8, 31.6, tone(0.78, ground))


def joystick(view, y0, y1, z0, z1, ground):
    """A joystick's socket in its notch."""
    view.shape([(y0 - 2.0, z0), (y0, z1 - 1.4), (y0 + 1.4, z1), (y1 - 1.4, z1), (y1, z1 - 1.4), (y1 + 2.0, z0)], C["tray"])
    middle = (y0 + y1) / 2 - 2.0
    view.shape([(middle - 9.0, z1), (middle + 9.0, z1), (middle + 7.6, z1 - 8.2), (middle - 7.6, z1 - 8.2)], tone(0.62, C["metal"]))
    view.shape([(middle - 8.0, z1), (middle + 8.0, z1), (middle + 6.8, z1 - 7.4), (middle - 6.8, z1 - 7.4)], C["well"])
    for k in range(9):
        row = k // 5
        view.dot(middle - 5.4 + 2.7 * (k % 5) + 1.35 * row, z1 - 2.0 - 3.0 * row, 0.55, tone(0.8, C["metal"]))


def drive(view, ground):
    """The right end: the drive's slot with its flap, the finger's hollow, the eject button's place, the two joystick sockets."""
    (y0, y1), (z0, z1) = L.DRIVE["y"], L.DRIVE["z"]
    view.fill(y0 - 1.0, y1 + 3.6, z0 - 1.4, z1 + 1.0, tone(1.1, ground), r=2.6)
    view.fill(213.4, 236.0, z1 - 1.0, z1 + 2.8, C["well"])
    view.fill(y0, y1, z0, z1, C["well"])
    view.fill(y0 + 1.4, y1 - 3.6, z0 + 2.0, z1 - 0.6, tone(0.72, ground))
    view.fill(216.0, 240.4, 39.6, 49.4, tone(1.14, ground), r=3.2)
    view.soft(216.8, 239.4, 41.0, 49.4, 0.98, 0.8, ground)
    (a, b), (c, d) = L.EJECT["y"], L.EJECT["z"]
    view.fill(a - 3.4, b + 3.4, c - 10.0, d + 1.4, tone(0.7, ground), r=1.2)
    view.fill(a - 2.8, b + 2.6, c - 9.2, d + 0.8, tone(0.95, ground), r=1.0)
    view.stroke([(178.2, 55.0), (168.6, 32.0)], 0.5, tone(0.76, ground))
    view.soft(169.0, 216.4, 28.4, 30.4, 1.18, 0.84, ground, 4)
    joystick(view, 120.4, 148.8, 12.0, 24.2, ground)
    joystick(view, 232.0, 260.0, 17.0, 26.4, ground)


def back():
    """The back from behind, its right-hand end (the machine's left) at its right: the sockets' housing, the second slot, the lead's hole."""
    ground = C["side"]
    view = View("back", ground)                             # drawn as it's seen: its x is -x
    a, b = L.PORTS["x"]
    view.fill(-b, -a, *L.PORTS["z"], tone(0.84, ground))
    for x, r in ((175.0, 6.6), (151.0, 9.2), (127.0, 9.0), (105.0, 9.0), (86.0, 6.0)):       # S video, RGB, MIDI out and in, sound
        view.dot(-x, 20.6, r, C["well"])
        view.stroke(arc(-x, 20.6, r - 0.6, r - 0.6, 0, 360, 20), 0.8, tone(0.6, C["metal"]))
        for k in range(5):
            t = math.radians(200 + 35 * k)
            view.dot(-x + 0.55 * r * math.cos(t), 20.6 + 0.55 * r * math.sin(t), 0.8, C["metal"])
    view.fill(-73.0, -31.0, 15.4, 26.6, C["well"])
    view.shape([(-65.4, 25.6), (-38.6, 25.6), (-40.6, 15.8), (-63.4, 15.8)], C["metal"])
    view.fill(-61.0, -43.0, 18.0, 23.4, C["well"])
    a, b = L.SLOT_2["x"]
    view.fill(-b, -a, *L.SLOT_2["z"], tone(0.8, C["tray"]))
    view.fill(-b + 2.0, -a - 2.0, L.SLOT_2["z"][0] + 1.4, 22.0, C["black"])
    view.dot(155.0, 15.6, 4.6, C["black"])
    return view


# ---- The disk and the display ----------------------------------------------------------------------------------------

def disk(name):
    """One of the disk's sides, its shutter's end up: the top with the game's label, or the bottom with its hub."""
    (w, long), body = L.DISK["size"], C["disk"]
    L.SPAN[name] = (0.0, w, 0.0, long)
    view = View(name, body)
    x0, x1 = (24.0, 70.0) if name == "disk_top" else (20.0, 66.0)
    view.fill(x0 - 1.0, x1 + 1.0, long - 32.0, long, tone(0.75, body))
    view.fill(x0, x1 - 14.0, long - 31.0, long, C["shutter"])
    view.fill(x0 + 18.0, x0 + 27.0, long - 27.0, long - 4.0, tone(0.5, body))
    if name == "disk_bottom":
        view.dot(w / 2, 46.0, 14.5, tone(0.7, body))
        view.dot(w / 2, 46.0, 12.6, C["metal"])
        view.fill(w / 2 - 2.0, w / 2 + 2.0, 44.0, 48.0, tone(0.4, body))
        view.fill(8.0, w - 8.0, 0.0, 12.0, (228, 226, 216))
        return view
    a, b, high = 9.0, w - 9.0, 56.0
    view.fill(a, b, 7.0, high, (232, 230, 220))
    art = S.painting(logo=True).resize((700, 400), Image.LANCZOS)
    (px, py), (qx, qy) = view.p(*view.at(a + 1.5, high - 1.5)), view.p(*view.at(b - 1.5, 18.0))
    view.img.paste(art.resize((round(qx - px), round(qy - py)), Image.LANCZOS), (round(px), round(py)))
    view.words("2DD", 5.4, a + 3.0, 10.4, (40, 40, 60), "ls", 0.2)
    view.words("MSX turbo R", 5.4, b - 3.0, 10.4, (40, 40, 60), "rs", 0.2)
    return view


def chin():
    """The display's strip under the glass: its row of small controls and the red line."""
    ground = C["set"]
    view = View("chin", ground)
    half = L.SET["half"]
    view.soft(-half, half, 26.0, 38.0, 0.9, 1.0, ground, 5)
    view.fill(-half, half, 27.0, 28.6, tone(0.45, ground))
    for x0, x1 in ((-162.0, -148.0), (-128.0, -114.0), (-99.0, -82.0), (-66.0, -44.0), (-34.0, -28.0), (-22.0, -16.0), (-10.0, -4.0), (8.0, 14.0)):
        view.fill(x0, x1, 19.4, 22.6, tone(2.6, ground))
    view.fill(122.0, 144.0, 19.6, 22.4, tone(3.0, ground))
    view.fill(-half, half, 13.4, 16.0, C["red_line"])
    return view


def rear():
    """The display's back: its vents, its sockets."""
    ground = C["set"]
    view = View("rear", ground)
    for k in range(16):
        view.fill(-70.0, 70.0, 140.0 + 3.6 * k, 141.6 + 3.6 * k, tone(0.4, ground))
    view.fill(-60.0, 60.0, 62.0, 92.0, tone(0.6, ground))
    for k in range(3):
        view.dot(-40.0 + 24.0 * k, 77.0, 6.0, C["black"])
    view.fill(22.0, 50.0, 71.0, 84.0, C["black"])
    return view


# ---- The atlas -------------------------------------------------------------------------------------------------------

def print_atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
    for view in (deck(), band(), top(), side("right"), side("left"), back(), disk("disk_top"), disk("disk_bottom"), chin(), rear()):
        view.place(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 18, y - 18, x + 17, y + 17], fill=C[name])
    return image


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, image in (("msxturbor_print.png", print_atlas()), ("msxturbor_screen.png", S.still())):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
