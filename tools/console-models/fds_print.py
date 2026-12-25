"""The Famicom Disk System's printing, for the console theme's Famicom Disk System model (tools/console-models/fds.py).

Draws its two textures, their regions as fds_layout.py places them. fds_print.png: the controllers' faces, the red band, the deck's
stickers and moulded words, the back's label, and the swatches the white and red parts take their colours from. fds_dark.png: the
drive's front, the adapter's plate and words, the back's tags, the disk card's two sides (a made-up game, Odyssey) and the dark
parts' swatches.

The lettering is the real one. FAMILY COMPUTER and the disk's ファミリーコンピュータ ディスクシステム are famicom_logo.svg (Wikimedia
Commons' Family Computer Disk System logo.svg) and Nintendo is nes_logo.svg's, both public domain; the rest is fds_lettering.svg, traced from
Evan-Amos's public domain photographs. Set in fonts, as the photographs show their shapes but no public domain drawing of them was
found: the Japanese (Yu Gothic), POWER, RESET and EJECT and the back's label. The disk's foot and label are the Disk System case's
(fds_case_print.py). Run it with the system Python (Pillow) and ImageMagick:

    python tools/console-models/fds_print.py <out folder>
"""

import functools
import io
import os
import random
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fds_layout as L  # noqa: E402
from nes_print import logo, stamp  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from snes_print import fitted, ink  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
C = {name: rgb(value) for name, value in L.COLOURS.items()}
JP, JP_BOLD, SANS, SANS_BOLD = "YuGothM.ttc", "YuGothB.ttc", "arial.ttf", "arialbd.ttf"
LINE = (58, 42, 26)                                        # the thin lines on the gold
CREAM = (232, 217, 184)                                    # the gold's cut edge


@functools.cache
def famicom_logo():
    """The Disk System logo's words as coverage: FAMILY COMPUTER, and the line of kana under it."""
    png = subprocess.run(["magick", "-background", "white", "-density", "1200", os.path.join(HERE, "famicom_logo.svg"), "-flatten", "png:-"], check=True,
                         capture_output=True).stdout
    whole = ImageChops.invert(Image.open(io.BytesIO(png)).convert("L"))
    w, h = whole.size

    def cut(y0, y1):
        part = whole.crop((0, round(y0 * h), w, round(y1 * h)))
        return part.crop(part.point(lambda v: 255 if v > 60 else 0).getbbox())
    return dict(family=cut(0.0, 0.205), kana=cut(0.86, 1.0))


def region(name, ground, regions=L.REGIONS):
    """A region of a texture, and how a point of its view lands in it."""
    x0, x1, y0, y1 = L.VIEWS[name]
    return Region(regions[name], x1 - x0, y1 - y0, ground), lambda x, y: (x - x0, y1 - y)


def put(reg, at, mask, x0, x1, y0, y1, colour):
    (a, b), (c, d) = at(x0, y1), at(x1, y0)
    stamp(reg, mask, a, c, b, d, colour)


def panel(reg, at, x0, x1, y0, y1, fill, r=0.0):
    (a, b), (c, d) = at(x0, y1), at(x1, y0)
    reg.rect_(a, b, c, d, fill, r=r)


# ---- The Famicom ----------------------------------------------------------------------------------------------------------------------

def band():
    """The red band across the slope: FAMILY COMPUTER, the gold line and Nintendo's name in it."""
    reg, at = region("band", C["white"])
    x, (b0, b1) = L.BANDS["x"], L.BANDS["b"]
    panel(reg, at, -x, x, b0 + 0.25, b1 + 0.25, shade(C["white"], -0.16), L.BANDS["r"])      # let into the slope: its upper edge's shade
    panel(reg, at, -x, x, b0, b1, C["red"], L.BANDS["r"])
    gilt = C["gilt"]
    for a, b in ((-x, 37.2), (57.2, x)):
        panel(reg, at, a, b, 2.65, 3.5, gilt)
    put(reg, at, famicom_logo()["family"], -34.2, 33.6, 4.85, 11.4, gilt)
    reg.text("TM", SANS_BOLD, 2.3, *at(36.2, 10.5), gilt)
    put(reg, at, logo()["nintendo"], 38.0, 55.6, 1.95, 4.75, gilt)
    put(reg, at, logo()["registered"], 55.7, 57.0, 4.0, 5.3, gilt)
    return reg


def sticker(name, lines):
    """One of the deck's two warnings: a clear sticker, its text in a box, an arrow under it to the switch it means."""
    reg, at = region(name, C["white"])
    half, (y0, y1), line = L.STICKER["half"], L.STICKER["y"], (52, 50, 48)
    panel(reg, at, -half, half, y0, y1, shade(C["white"], -0.10), 1.8)
    panel(reg, at, -half + 0.12, half - 0.12, y0 + 0.12, y1 - 0.12, shade(C["white"], 0.12), 1.7)
    box = [at(x, y) for x, y in ((-10.8, 99.2), (10.8, 99.2), (10.8, 80.0), (-10.8, 80.0), (-10.8, 99.2))]
    reg.line(box, line, 0.28)
    for (text, left, right), y in zip(lines, (95.9, 91.9, 87.9, 83.9)):
        size = 200
        font = ImageFont.truetype(FONTS + JP_BOLD, size)
        x0, _, x1, _ = font.getbbox(text)
        glyphs = Image.new("L", (x1 - x0, size), 0)
        ImageDraw.Draw(glyphs).text((-x0, size * 0.5), text, font=font, fill=255, anchor="lm")
        put(reg, at, glyphs, left, right, y - 1.35, y + 1.35, line)
    reg.circle(*at(-9.0, 95.9), 0.75, line)
    arrow = [(-3.0, 79.2), (3.0, 79.2), (3.0, 74.8), (7.7, 74.8), (0.0, 67.8), (-7.7, 74.8), (-3.0, 74.8), (-3.0, 79.2)]
    reg.line([at(*p) for p in arrow], line, 0.28)
    return reg


def moulded(name, word):
    """A word standing out of the deck's plastic: its edges catching the light and holding the shade."""
    reg, at = region(name, C["white"])
    x0, x1, y0, y1 = L.VIEWS[name]
    for (dx, dy), t in (((0.12, -0.16), -0.17), ((-0.1, 0.14), 0.55), ((0.0, 0.0), 0.03)):
        reg.text(word, SANS_BOLD, 3.0, *at((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy), shade(C["white"], t))
    return reg


def plate():
    """The back's label, read from behind."""
    reg, at = region("plate", C["ink"])
    white = (226, 226, 222)
    for x in (-20.5, 3.3, 24.5):
        panel(reg, at, x - 0.2, x + 0.2, 12.7, 19.1, white)
    reg.text("AC  ADAPTER", SANS, 3.2, *at(-33.4, 15.9), white)
    reg.text("RF  SWITCH", SANS, 3.2, *at(35.4, 15.9), white)
    for a, mid, b in ((("TV", -17.2), -11.2, ("GAME", -3.0)), (("CH1", 8.2), 13.6, ("CH2", 19.6))):
        for text, x in (a, b):
            reg.text(text, SANS, 3.2, *at(x, 15.9), white)
        for s in (-1, 1):
            reg.poly([at(mid + s * 0.6, 17.0), at(mid + s * 0.6, 14.8), at(mid + s * 2.2, 15.9)], white)
    return reg


# ---- The controllers --------------------------------------------------------------------------------------------------------------------

def gold(reg, at, outline):
    """The brushed gold plate: its cut edge pale, its grain fine lines along it."""
    mask = Image.new("L", reg.img.size, 0)
    points = [reg.p(*at(*p)) for p in outline]
    draw, r = ImageDraw.Draw(mask), reg.width(1.3)
    draw.polygon(points, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(r * 0.55)).point(lambda v: 255 if v > 127 else 0)
    inner = mask.filter(ImageFilter.MinFilter(2 * (reg.width(0.22) // 2) + 1))
    plate_ = Image.new("RGBA", reg.img.size, C["gold"])
    rng, d = random.Random(22), ImageDraw.Draw(plate_)
    for _ in range(2600):
        y, x, long = rng.randrange(plate_.height), rng.randrange(-200, plate_.width), rng.randrange(60, 700)
        d.line([(x, y), (x + long, y)], fill=shade(C["gold"], rng.uniform(-0.09, 0.11)))
    reg.img.paste(CREAM, (0, 0), mask)
    reg.img.paste(plate_, (0, 0), inner)


def pad(number):
    """A controller's face, read from outside, across from its left end: the gold plate, the hollows round its controls, its words."""
    name = "pad1" if number == "I" else "pad2"
    y0, y1, z0, z1 = L.FACE_VIEW
    reg = Region(L.REGIONS[name], y1 - y0, z1 - z0, C["red"])
    at = lambda x, z: (x, z1 - z)  # noqa: E731
    across = (lambda y: y1 - y) if number == "I" else (lambda y: y - y0)  # noqa: E731
    if number == "I":
        gold(reg, at, [(2.5, 14.0), (116.5, 14.0), (116.5, 37.6), (46.9, 37.6), (46.9, 55.2), (2.5, 55.2)])
    else:
        gold(reg, at, [(2.5, 14.0), (116.3, 14.0), (116.3, 37.7), (47.6, 37.7), (47.6, 55.3), (34.9, 55.3), (34.9, 49.2), (16.2, 49.2), (16.2, 55.3), (2.5, 55.3)])
    for z in (21.4, 23.3):
        panel(reg, at, 2.7, 116.3, z - 0.28, z + 0.28, LINE)
    dark, deep = C["ink"], shade(C["red"], -0.62)

    def hollow(shape):
        for grow, colour in ((0.55, CREAM), (0.25, shade(C["red"], -0.5)), (-0.1, C["red"]), (-0.9, deep)):
            shape(grow, colour)
    cx, cz, reach, half = across(L.CROSS_AT[number]), L.CROSS["z"], 12.2, 5.2
    hollow(lambda g, colour: [panel(reg, at, cx - a - g, cx + a + g, cz - b - g, cz + b + g, colour, 0.9) for a, b in ((reach, half), (half, reach))])
    for y, letter in zip(L.BUTTONS[number], "ba"):
        x = across(y)
        hollow(lambda g, colour, x=x: reg.circle(*at(x, L.BUTTONS["z"]), L.BUTTONS["ring"] - 0.55 + g, colour))
        panel(reg, at, x - 3.85, x + 3.85, 32.0, 35.8, dark, 1.9)
        ink(reg, fitted(L.lettering(letter), x - 1.35, x + 1.35, 32.65, 35.15), at, C["gilt"])
    if number == "I":
        x0, x1, b0, b1 = L.PILLS["bed"]
        hollow(lambda g, colour: panel(reg, at, x0 - g, x1 + g, b0 - g, b1 + g, C["red"] if g < -0.5 else colour, (b1 - b0) / 2 + g))
        panel(reg, at, x0 + 3.0, x1 - 3.0, b1 - 3.4, b1 - 1.0, shade(C["red"], -0.35), 1.2)
        panel(reg, at, 4.0, 12.0, 45.4, 53.2, dark)
        words = ("one", "select", "start")
    else:
        a, b = (across(v) for v in L.VOLUME["y"])
        panel(reg, at, a - 0.5, 34.4, 48.9, 51.9, deep)
        reg.poly([at(17.3, 45.0), at(33.2, 46.4), at(33.2, 43.7)], dark)
        panel(reg, at, 5.3, 13.4, 45.4, 53.2, dark)
        words = ("two", "volume", "mic", "micicon")
        reg.circle(*at(62.75, 30.0), 0.26, dark)
    lift = 0.8 if number == "II" else 0.0                  # the set's photograph gives II's words that much low
    for word in words:
        ink(reg, L.lettering(word), lambda x, z: at(x, z + lift), C["gilt"] if word in ("one", "two") else (38, 34, 30))
    return reg


def grille():
    """The microphone's grille: five rows of holes in the red."""
    reg, at = region("grille", C["red"])
    (y0, y1), (z0, z1) = L.MICROPHONE["y"], L.MICROPHONE["z"]
    for row in range(5):
        for k in range(5 - row % 2):
            y, z = (y0 + y1) / 2 + 4.85 * (k - (4 - row % 2) / 2), (z0 + z1) / 2 + 2.75 * (2 - row)
            reg.circle(*at(y, z - 0.12), 0.95, shade(C["red"], 0.2))
            reg.circle(*at(y, z), 0.9, shade(C["red"], -0.72))
    return reg


def cross():
    """The D-pad's top: an arrow cut in each arm, the dish in its middle."""
    reg, at = region("cross", C["ink"])
    arrow = [(-1.5, 4.6), (-1.5, 7.0), (-2.5, 7.0), (0.0, 9.3), (2.5, 7.0), (1.5, 7.0), (1.5, 4.6), (-1.5, 4.6)]
    for turn in (lambda x, y: (x, y), lambda x, y: (-y, x), lambda x, y: (-x, -y), lambda x, y: (y, -x)):
        for move, tone in ((-0.14, 0.24), (0.0, -0.7)):
            reg.line([at(a, b + move) for a, b in (turn(*p) for p in arrow)], shade(C["ink"], tone), 0.3)
    r = L.CROSS["dish"]
    for k in range(12):
        t = k / 11
        reg.circle(*at(0.0, -0.5 * t), r * (1 - 0.8 * t), shade(C["ink"], -0.45 + 0.75 * t))
    return reg


# ---- The drive and the adapter ----------------------------------------------------------------------------------------------------------

def tag(reg, at, name, x0, x1, y0, y1):
    """A model number, dark on its white box."""
    panel(reg, at, x0, x1, y0, y1, C["print"])
    ink(reg, L.lettering(name), at, C["band"])


def front():
    """The words on the drive's front, and the lamp's."""
    white = C["print"]
    reg, at = region("front", C["band"], L.DARK_REGIONS)
    put(reg, at, logo()["nintendo"], -52.2, -26.4, 23.65, 27.6, white)
    tag(reg, at, "hvc022", -52.0, -30.2, 17.9, 21.15)
    put(reg, at, famicom_logo()["family"], -27.2, -1.6, 18.15, 20.65, white)
    ink(reg, L.lettering("disk"), at, white)
    reg.text("イジェクト", JP_BOLD, 3.05, *at(17.8, 31.5), white)
    lamp, there = region("lamp", C["band"], L.DARK_REGIONS)
    lamp.poly([there(57.6, 41.6), there(59.6, 42.75), there(59.6, 40.45)], white)
    lamp.text("作動中", JP_BOLD, 3.15, *there(66.0, 41.6), white)
    return reg, lamp


def adapter():
    """The adapter's plate and the words under it."""
    white = C["print"]
    plate_, at = region("badge", C["black"], L.DARK_REGIONS)
    x0, x1, y0, y1 = L.VIEWS["badge"]
    for d, t in ((0.45, 0.13), (0.65, 0.0)):
        panel(plate_, at, x0 + d, x1 - d, y0 + d, y1 - d, shade(C["black"], t))
    put(plate_, at, logo()["nintendo"], 12.6, 46.5, 63.4, 68.8, white)
    words, there = region("words", C["black"], L.DARK_REGIONS)
    put(words, there, famicom_logo()["family"], -20.9, 4.3, 52.6, 55.2, white)
    ink(words, fitted(L.lettering("disk"), 5.9, 24.7, 52.6, 55.2), there, white)
    panel(words, there, 28.2, 50.3, 52.1, 55.3, white)
    ink(words, L.lettering("hvc023"), there, C["black"])
    return plate_, words


def tags():
    """The labels over the sockets in the drive's back."""
    out = []
    for name, text in (("ram", "RAMアダプタ"), ("ac", "ACアダプタ")):
        reg, at = region(name, C["black"], L.DARK_REGIONS)
        reg.text(text, JP, 3.6, *at(L.VIEWS[name][1] / 2, 3.5), (128, 128, 130))      # cut into its plate, so grey on black
        out.append(reg)
    return out


# ---- The disk card -----------------------------------------------------------------------------------------------------------------------

def disk(side):
    """One side of the disk card, the end with its window at the top: the shell, the window and the hub, the label, NINTENDO in its foot."""
    (w, h), shell = L.DISK["size"], C["disk"]
    reg = Region(L.DARK_REGIONS["side_" + side.lower()], w, h, shell)

    def sunk(x0, y0, x1, y1, r, fill=shell, by=0.3):
        reg.rect_(x0 - by, y0 - by, x1 + by, y1 + by, shade(shell, -0.22), r=r)
        reg.rect_(x0, y0, x1 + by, y1 + by, shade(shell, 0.28), r=r)
        reg.rect_(x0, y0, x1, y1, fill, r=r)
    sunk(21.0, 3.0, 55.0, 48.0, 15.0)
    sunk(35.6, 4.6, 41.2, 27.0, 0.5, (96, 88, 74))
    for x in (3.2, w - 6.4):
        sunk(x, 4.0, x + 3.2, 10.0, 0.4, shade(shell, -0.55))
    cx, cy = w / 2, 36.0
    for r, colour in ((8.2, shade(shell, -0.25)), (7.8, (206, 203, 196)), (7.3, (236, 233, 226)), (2.5, (188, 185, 178)), (2.1, (222, 219, 212))):
        reg.circle(cx, cy, r, colour)
    foot = Image.open(os.path.join(HERE, "fds_case_band.png")).convert("RGB")
    k = w / 76.0
    x0, y0, x1, y1 = (round(v) for v in reg.box(0.0, h - 14.0 * k, w, h))
    reg.img.paste(foot.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    label(reg, side, 10.5, 47.5, w - 10.5, h - 14.6)
    return reg


def label(reg, side, x0, y0, x1, y1):
    """The label: the Disk System's name in orange, the side's letter, and a made-up game's picture and name."""
    blue, orange, dark = (36, 92, 176), (224, 116, 32), (28, 28, 30)
    reg.rect_(x0, y0, x1, y1, (246, 245, 240), r=1.4)
    kana = famicom_logo()["kana"]
    stamp(reg, kana, x0 + 8.0, x1 - 3.0, y0 + 2.0, y0 + 4.6, orange)
    reg.rect_(x0 + 3.0, y0 + 1.7, x0 + 6.4, y0 + 4.9, orange, r=0.6)
    for x in (x0 + 4.0, x0 + 5.4):
        reg.circle(x, y0 + 3.0, 0.5, (250, 246, 236))
    top, foot = y0 + 6.2, y1 - 5.2
    reg.rect_(x0, top - 0.5, x1, top - 0.1, (200, 36, 44))
    reg.rect_(x0, foot + 0.1, x1, foot + 0.5, (200, 36, 44))
    art = space((620, 210))
    ship(ImageDraw.Draw(art), 118, 116, 1.9, "#FFFFFF", "#FFB23C")
    a, b, c, d = (round(v) for v in reg.box(x0 + 12.4, top + 0.6, x1 - 1.6, foot - 0.6))
    reg.img.paste(art.convert("RGB").resize((c - a, d - b), Image.LANCZOS), (a, b))
    reg.text("ODYSSEY", "GOTHICB.TTF", 6.0, x0 + 37.0, (top + foot) / 2 + 0.4, (255, 220, 96))
    reg.rect_(x0 + 2.0, top + 1.6, x0 + 10.4, foot - 1.6, (208, 34, 44) if side == "A" else blue)
    reg.text(side, SANS_BOLD, 6.6, x0 + 6.2, (top + foot) / 2 + 0.2, dark if side == "A" else (246, 245, 240))
    reg.text("© ODYSSEY 1986", SANS_BOLD, 2.9, x0 + 2.4, y1 - 2.3, dark, anchor="lm")
    reg.text("ODY-SSY", SANS_BOLD, 2.4, x1 - 2.4, y1 - 2.3, dark, anchor="rm")


# ---- Main -----------------------------------------------------------------------------------------------------------------------------------

def sheet(path, ground, parts, swatches):
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C[ground])
    d = ImageDraw.Draw(image)
    for part in parts:
        part.paste(image)
        x, y, w, h = part.rect                             # its edges carried on, so its smaller mipmaps don't bring in what's beside it
        for k in range(1, 4):
            image.paste(image.crop((x, y, x + w, y + 1)), (x, y - k)) if y >= k else None
            image.paste(image.crop((x, y + h - 1, x + w, y + h)), (x, y + h - 1 + k)) if y + h + k <= L.ATLAS else None
    for name, (x, y) in swatches.items():
        d.rectangle([x - 15, y - 15, x + 14, y + 14], fill=C[name])
    image.save(path, optimize=True)
    print(path)


def main(out):
    os.makedirs(out, exist_ok=True)
    left = [("カセットを抜き", -7.6, 9.8), ("差しする時は、", -7.4, 9.6), ("必ず本体の電源を", -9.8, 9.9), ("切ってください。", -9.8, 9.4)]
    right = [("リセットスイッチ", -7.8, 9.9), ("を押すと、それまで", -10.0, 10.0), ("記憶されていた", -10.0, 6.4), ("得点が消去されます。", -10.0, 10.5)]
    sheet(os.path.join(out, "fds_print.png"), "white", [pad("I"), pad("II"), band(), sticker("left", left), sticker("right", right), plate(), grille(), cross(), moulded("power", "POWER"),
          moulded("reset", "RESET"), moulded("eject", "EJECT")], L.SWATCHES)
    sheet(os.path.join(out, "fds_dark.png"), "band", [disk("A"), disk("B"), *front(), *adapter(), *tags()], L.DARK_SWATCHES)


if __name__ == "__main__":
    main(sys.argv[1])
