"""The Atari Jaguar cards' printing (jaguar_print.png, jaguar_media.png, jaguar_cd.png), for the console theme's models (jaguar.py,
jaguar_pad.py, jaguar_cd.py).

Three images for each card, laid out as jaguar_layout.py says, each face in millimetres as the model's planar UVs map it. `print`:
the shell from above, the script and the nose again, larger, the back, and swatches. `media`: the controller's face and swatches.
`cd`: the Jaguar CD's lid and back, the disc as it shows through the window, and swatches. The parts are black: the light on them,
as the card is turned, is jaguar_layout.lit()'s, the same as in the model's vertex colours, so each card has its own images.

JAGUAR and CD are jaguar_logo.svg, Atari's mark and name atari_logo.svg (Wikimedia Commons, public domain as text logos), and the
Compact Disc's mark compact_disc_logo.svg. Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/jaguar_print.py <out folder> <atarijaguar or atarijaguarcd>
"""

import colorsys
import io
import math
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jaguar_layout as L  # noqa: E402
from n64_print import coverage  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402
from xbox_print import stamped, swatches  # noqa: E402

TONES = dict(body=L.SATIN, gloss=L.SATIN, dark=(4, 5, 7), gap=(8, 9, 11), under=(13, 15, 19), rubber=(24, 24, 26), red=L.RED, led=(26, 34, 26), led_lit=(90, 255, 90),
             metal=(150, 152, 156), claw=(255, 70, 26), deep=(11, 12, 15), pale=(70, 72, 78))
MEDIA_TONES = dict(body=L.SATIN, gloss=L.SATIN, dark=(5, 5, 6), gap=(9, 9, 10), cable=(24, 25, 28), red=L.RED, key=(12, 12, 14), plate=(60, 62, 68))
CD_TONES = dict(body=L.SATIN, gloss=L.SATIN, silver=(196, 200, 208), hub=(70, 72, 78))


class Face:
    """A region that shows view (from, to, from, to: across it and up), its plastic lit where it faces: by lit(normal, share), or
    as the Jaguar's card is."""

    def __init__(self, region, view, card, normal, share=lambda x, y: 1.0, coarse=96, lamps=L.LAMPS, lit=None):
        lit = lit or (lambda n, much: L.lit(n, L.VIEW[card], much, lamps=lamps))
        self.x0, self.x1, self.y0, self.y1 = view
        self.reg = Region(region, self.x1 - self.x0, self.y1 - self.y0, (0, 0, 0))
        rows = max(2, round(coarse * region[3] / region[2]))
        small = Image.new("RGB", (coarse, rows))
        for i in range(coarse):
            for j in range(rows):
                x, y = self.x0 + (self.x1 - self.x0) * (i + 0.5) / coarse, self.y1 - (self.y1 - self.y0) * (j + 0.5) / rows
                small.putpixel((i, j), lit(normal(x, y), share(x, y)))
        self.reg.img = small.resize(self.reg.img.size, Image.BICUBIC).convert("RGBA")
        self.reg.draw = ImageDraw.Draw(self.reg.img)

    def at(self, x, y):
        return x - self.x0, self.y1 - y

    def tone(self, x, y):
        return self.reg.img.getpixel(tuple(int(v) for v in self.reg.p(*self.at(x, y))))[:3]


def part(svg, name, across):
    """A group of an SVG as ink on its whole drawing, across pixels wide."""
    with open(os.path.join(HERE, svg), encoding="utf-8") as f:
        text = f.read()
    for other in re.findall(r'<g id="(\w+)">', text):
        if other not in name.split():
            text = re.sub(rf'<g id="{other}">.*?</g>', "", text, flags=re.S)
    png = subprocess.run(["magick", "-background", "white", "-density", "300", "svg:-", "-resize", f"{across}x", "png:-"], input=text.encode(), check=True, capture_output=True).stdout
    return Image.eval(Image.open(io.BytesIO(png)).convert("L"), lambda v: 255 - v)


def script(face, name, place, colour):
    """The script where place puts its drawing (900 wide) on the plan."""
    a, b, c, d, e, f = place
    k, ink = 2.0, part("jaguar_logo.svg", name, 1800)
    size, det = face.reg.img.size, a * e - b * d
    sx, sy = face.reg.sx, face.reg.sy                       # a pixel of the region back to the drawing's
    p, q = lambda x, y: k * (e * (x - c) - b * (y - f)) / det, lambda x, y: k * (a * (y - f) - d * (x - c)) / det
    row = lambda g: (g(face.x0 + 1 / sx, face.y1) - g(face.x0, face.y1), g(face.x0, face.y1 - 1 / sy) - g(face.x0, face.y1), g(face.x0, face.y1))  # noqa: E731
    mask = ink.transform(size, Image.AFFINE, row(p) + row(q), Image.BICUBIC)
    face.reg.img.paste(Image.new("RGBA", size, colour + (255,)), (0, 0), mask)


def atari(face, x, y, wide, high, colour):
    """Atari's mark and its name beside it, slanting, their feet on y, the mark's left end at x."""
    mark, name = (coverage_of(p) for p in ("mark", "name"))
    ink = Image.new("L", (round(mark.width * 1.02) + round(name.width * mark.height * 0.86 / name.height), mark.height), 0)
    word = name.resize((ink.width - round(mark.width * 1.02), round(mark.height * 0.86)), Image.LANCZOS)
    ink.paste(mark, (0, 0))
    ink.paste(word, (ink.width - word.width, ink.height - word.height))
    lean = round(ink.height * 0.2)
    ink = ink.transform((ink.width + lean, ink.height), Image.AFFINE, (1, lean / ink.height, -lean, 0, 1, 0), Image.BICUBIC)
    stamped(face.reg, ink, face.at(x + wide / 2, y + high / 2), (wide, high), colour)


def coverage_of(name):
    ink = part("atari_logo.svg", name, 600)
    return ink.crop(ink.getbbox())


def along(face, words, path, size, colour, pitch):
    """Letters one by one along path(t), t in millimetres from its middle, each turned as it runs."""
    font = ImageFont.truetype(FONTS + "trebucbi.ttf", round(size * 1.38 * face.reg.sx))
    start = -pitch * (len(words) - 1) / 2
    for k, letter in enumerate(words):
        t = start + pitch * k
        (x, y), (u, v) = path(t), path(t + 0.5)
        tile = Image.new("L", (font.size * 2, font.size * 2), 0)
        ImageDraw.Draw(tile).text((font.size, font.size), letter, font=font, fill=255, anchor="mm")
        tile = tile.rotate(math.degrees(math.atan2(v - y, u - x)), Image.BICUBIC)
        px, py = face.reg.p(*face.at(x, y))
        face.reg.img.paste(Image.new("RGBA", tile.size, colour + (255,)), (round(px - font.size), round(py - font.size)), tile)


# ---- The Jaguar --------------------------------------------------------------------------------------------------------------

def shell(card, region, view):
    return Face(region, view, card, L.SHELL.normal)


def nose(card):
    face = Face(L.REGIONS["nose"], L.NOSE_VIEW, card, L.NOSE.normal)
    (x, y), r = L.LED["at"], L.LED["r"]
    face.reg.circle(*face.at(x, y), r + 0.9, shade(face.tone(x, y + 4.0), 0.12))
    face.reg.circle(*face.at(x, y), r + 0.4, (6, 6, 7))
    atari(face, -9.4, 10.3, 16.9, 3.7, L.INK)
    along(face, "64-BIT INTERACTIVE MULTIMEDIA SYSTEM", lambda t: (t, 2.8 + 5.8 * (t / 50.0) ** 2), 2.35, L.INK, 2.79)
    return face.reg


def back(card):
    """The back, as it is looked at: its left is the console's right."""
    x0, x1, z0, z1 = L.BACK_VIEW
    face = Face(L.REGIONS["back"], (x0, x1, z0, z1), card, lambda x, y: (0.0, -1.0, 0.0), share=lambda x, y: 1.1)      # its own light, whichever way the card is turned
    reg, plastic = face.reg, face.tone(0.0, 5.0)
    at = lambda x, z: (x1 - x, z1 - z)  # noqa: E731
    light, dark = shade(plastic, 0.25), (4, 4, 5)
    for k in range(29):                                     # the vents
        for z in (31.0, 27.2):
            x = 56.7 - 113.4 * k / 28
            reg.rect_(*at(x + 1.0, z + 1.0), *at(x - 1.0, z - 1.0), dark)
    reg.rect_(*at(35.4, 16.9), *at(-35.4, 0.4), dark)       # the expansion port, its board's two edges and its floor
    reg.rect_(*at(35.0, 16.6), *at(-35.0, 13.2), (96, 98, 100))
    for a, b in ((30.4, 13.0), (2.4, -29.4)):
        reg.rect_(*at(a, 10.4), *at(b, 8.0), (118, 118, 104))
        for k in range(int((a - b) / 1.5)):
            reg.rect_(*at(a - 0.6 - 1.5 * k, 10.0), *at(a - 1.4 - 1.5 * k, 8.4), (142, 116, 60))
    for x in (27.0, 17.4, -4.0, -19.4):
        reg.rect_(*at(x + 0.6, 5.0), *at(x - 0.6, 0.4), light)
    reg.circle(*at(83.4, 15.1), 5.4, dark)                  # the power socket
    reg.circle(*at(83.4, 15.1), 3.4, (22, 22, 24))
    reg.circle(*at(83.0, 15.6), 0.9, (150, 130, 90))
    reg.rect_(*at(-59.3, 18.8), *at(-71.2, 11.9), (150, 152, 150))
    reg.rect_(*at(-62.4, 17.6), *at(-67.6, 13.2), dark)
    reg.rect_(*at(-75.0, 23.2), *at(-89.0, 8.2), (128, 130, 132), 1.6)
    for r, colour in ((6.0, (96, 98, 100)), (4.6, (190, 192, 194)), (2.9, (84, 46, 38)), (1.2, dark)):
        reg.circle(*at(-82.4, 15.5), r, colour)
    ink = shade(plastic, 0.13)
    for word, x, z in (("DSP", 29.0, 22.0), ("AV", -8.0, 22.0), ("Power", 86.0, 6.4), ("L", -61.0, 22.0), ("H", -69.0, 22.0), ("TV", -76.0, 3.8)):
        reg.text(word, "arial.ttf", 3.0, *at(x, z), ink)
    return reg


# ---- The controller ------------------------------------------------------------------------------------------------------------

def pad_normal(x, y):
    a, b = L.pad_top(x + 0.8, y) - L.pad_top(x - 0.8, y), L.pad_top(x, y + 0.8) - L.pad_top(x, y - 0.8)
    size = math.sqrt(a * a + b * b + 2.56)
    turn, tip = (math.radians(v) for v in L.PAD_AT[2:])
    n = -a / size, -b / size, 1.6 / size
    y, z = n[1] * math.cos(tip) - n[2] * math.sin(tip), n[1] * math.sin(tip) + n[2] * math.cos(tip)
    return n[0] * math.cos(turn) - y * math.sin(turn), n[0] * math.sin(turn) + y * math.cos(turn), z


def pad(card):
    P = L.PAD
    face = Face(L.MEDIA["face"], L.PAD_VIEW, card, pad_normal, coarse=164, lamps=L.PAD_LAMPS)
    reg, at = face.reg, face.at
    base = face.tone(0.0, 40.0)
    dark, light = shade(base, -0.72), shade(base, 0.22)
    reg.line([at(*p) for p in P["door"]], dark, 0.55)
    half, low, high = P["plate"]
    reg.rect_(*at(-half, high), *at(half, low - 3.0), shade(base, 0.08), 1.6, dark, 0.6)
    x, y = P["groove"]
    reg.rect_(*at(-x, y + 1.7), *at(x, y - 1.7), dark, 1.6)
    reg.rect_(*at(-x + 1.0, y - 0.7), *at(x - 1.0, y - 1.5), light, 0.4)
    x, y, r = P["ring"]
    around = face.tone(x + r + 2.0, y)
    reg.circle(*at(x, y), r, shade(around, 0.14), shade(around, -0.4), 0.45)
    reg.circle(*at(x, y), P["hollow"] + 0.9, (5, 5, 6))
    for k in range(8):
        a = math.radians(45 * k)
        reg.circle(*at(x + 15.9 * math.cos(a), y + 15.9 * math.sin(a)), 0.55 if k % 2 else 0.9, shade(around, -0.55))
    for name in ("a", "b", "c"):
        (x, y), _ = P[name]
        turned(face, name.upper(), 4.6, x - 10.2, y + 7.6, 52.0)
    for name in ("pause", "option"):
        x, y = P[name]
        turned(face, name.upper(), 3.0, x - 3.4, y + 2.4, P["pill"][2])
    K = P["keys"]
    w, h = K["well"]
    for k, digit in enumerate(L.KEYS):
        x, y = K["x"][k % 3], K["y"][k // 3]
        reg.rect_(*at(x - w / 2, y + h / 2), *at(x + w / 2, y - h / 2), (7, 7, 8), h / 2)
        reg.text(digit, "ariali.ttf", 3.6, *at(x, y + 5.4), shade(base, 0.5))
    return reg


def turned(face, word, size, x, y, turn):
    font = ImageFont.truetype(FONTS + "arialbd.ttf", round(size * face.reg.sx))
    half = font.size * 4
    tile = Image.new("L", (half * 2, half * 2), 0)
    ImageDraw.Draw(tile).text((half, half), word, font=font, fill=255, anchor="mm")
    tile = tile.rotate(turn, Image.BICUBIC)
    px, py = face.reg.p(*face.at(x, y))
    face.reg.img.paste(Image.new("RGBA", tile.size, L.INK + (255,)), (round(px - half), round(py - half)), tile)


# ---- The Jaguar CD ----------------------------------------------------------------------------------------------------------------

def lid(card):
    def normal(x, y):
        a, b = L.lid(x + 0.6, y) - L.lid(x - 0.6, y), L.lid(x, y + 0.6) - L.lid(x, y - 0.6)
        size = math.sqrt(a * a + b * b + 1.44)
        return -a / size, -b / size, 1.2 / size
    face = Face(L.CD_REGIONS["lid"], L.LID_VIEW, card, normal, coarse=150)
    reg = face.reg
    base = face.tone(0.0, 150.0)
    oval = smooth(L.OVAL)
    reg.line([face.at(*p) for p in oval + oval[:2]], shade(base, -0.8), 0.7)
    script(face, "jaguar cd", L.CD_SCRIPT, L.RED)
    window = smooth(L.WINDOW)
    reg.line([face.at(*p) for p in window + window[:2]], (6, 6, 7), 2.6)
    curve = lambda t: (t, 196.0 - 5.2 * (t / 46.0) ** 2)  # noqa: E731
    along(face, "COMPACT DIGITAL MEDIA PLAYER", curve, 2.6, L.INK, 3.42)
    atari(face, -7.1, 199.9, 16.4, 3.7, L.INK)
    C = L.CLOSE_HERE
    turned(face, "CLOSE HERE", 2.9, *C["at"], C["turn"])
    stamped(reg, coverage("compact_disc_logo.svg", None, 300), face.at(-36.0, 158.0), (9.0, 6.2), shade(base, -0.35))
    return reg


def smooth(points, per=6):
    n, out = len(points), []
    for i in range(n):
        a, b, c, d = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out


def disc():
    """The disc's silver, its colours turning round it as light takes them apart."""
    size = L.CD_REGIONS["disc"][2]
    img = Image.new("RGB", (size, size), (120, 124, 132))
    for i in range(size):
        for j in range(size):
            x, y = (i + 0.5) / size * 2 - 1, 1 - (j + 0.5) / size * 2
            a, r = math.atan2(y, x), math.hypot(x, y)
            swirl = 2 * a - 1.6 * r                         # two glints, each running through the colours
            glint = max(0.0, math.cos(swirl)) ** 2.5
            hue = (0.5 + 1.5 * (((swirl / (2 * math.pi)) + 0.5) % 1.0 - 0.5) + 0.5 * r) % 1.0
            colour = [round(255 * v) for v in colorsys.hsv_to_rgb(hue, 0.05 + 0.78 * glint, 0.46 + 0.54 * glint)]
            if r < 0.36:
                colour = (150, 154, 162) if r > 0.3 else (190, 194, 200)
            img.putpixel((i, j), tuple(colour))
    return img


def cd_back(card):
    """The Jaguar CD's back, as it is looked at, with its socket."""
    _, x1, _, z1 = L.REAR_VIEW
    face = Face(L.CD_REGIONS["rear"], L.REAR_VIEW, card, lambda x, y: (0.0, -1.0, 0.0), share=lambda x, y: 1.1)
    at = lambda x, z: (x1 - x, z1 - z)  # noqa: E731
    a, b, low, high = L.CD_LABEL["jack"]
    face.reg.rect_(*at(b, high), *at(a, low), (6, 6, 7))
    face.reg.circle(*at((a + b) / 2, low + 5.4), 3.4, (26, 26, 28))
    face.reg.circle(*at((a + b) / 2, low + 5.4), 1.0, (170, 150, 90))
    return face.reg


def cd_label(card):
    """The slope under the back, with its label; no serial number."""
    _, x1, _, y1 = L.LABEL_VIEW
    face = Face(L.CD_REGIONS["label"], L.LABEL_VIEW, card, lambda x, y: (0.0, -1.0, 0.0), share=lambda x, y: 0.5)
    reg, at = face.reg, lambda x, y: (x1 - x, y1 - y)
    (a, b), low, high, ink = L.CD_LABEL["x"], 1.6, 18.0, (24, 24, 26)
    reg.rect_(*at(b, high), *at(a, low), (170, 170, 164), 1.0)
    mark = part("jaguar_logo.svg", "jaguar cd", 900)
    stamped(reg, mark.crop(mark.getbbox()), at(b - 19.0, high - 5.6), (30.0, 9.0), ink)
    for k, line in enumerate(("ATARI JAGUAR CD-ROM", "MODEL NO. J8800", "MADE IN THE U.S.A.", "ATARI CORPORATION")):
        reg.text(line, "arial.ttf", 1.9, *at(-9.0, high - 2.2 - 2.0 * k), ink, anchor="lm")
    for k in range(2):
        reg.rect_(*at(b - 3.0, low + 4.4 - 1.9 * k), *at(b - 44.0 + 9.0 * k, low + 3.6 - 1.9 * k), (110, 110, 106))
    return reg


def main(out, card):
    os.makedirs(out, exist_ok=True)
    label = shell(card, L.REGIONS["script"], L.SCRIPT_VIEW)
    script(label, "jaguar", L.SCRIPT, L.RED)
    sheets = [("print", (shell(card, L.REGIONS["top"], L.TOP_VIEW).reg, label.reg, nose(card), back(card)), L.SWATCHES, TONES), ("media", (pad(card),), L.MEDIA_SWATCHES, MEDIA_TONES)]
    if card == "atarijaguarcd":
        sheets.append(("cd", (lid(card), cd_back(card), cd_label(card)), L.CD_SWATCHES, CD_TONES))
    for name, regions, places, tones in sheets:
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), (20, 20, 22))
        for reg in regions:
            reg.paste(image)
        if name == "cd":
            image.paste(disc(), L.CD_REGIONS["disc"][:2])
        swatches(image, places, tones)
        path = os.path.join(out, f"jaguar_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
