"""Draws the printing of the Console Arcade Systems card, and its two screens at rest, for consolearcade.py: consolearcade_print.png (the sides' silver and red
sticker, the lit sign, the red panel, the ridge's instructions and its buttons' legends, the front with its two doors, the apron with its speakers, and the
swatches plain parts take their colour from) and consolearcade_still.png (the video's first frame). Run it with the system Python (Pillow, numpy):

    python tools/console-models/consolearcade_print.py artifacts/console-paintings artifacts/consolearcade

PlayChoice-10 is drawn from strokes laid over a photograph of the sign (NAME), and NINTENDO is nintendo_logo.svg, public domain as a text logo. Small print
that can't be read at the card's size is grey lines.
"""

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import consolearcade_layout as L  # noqa: E402
from arcade_kit_print import Face, swatches  # noqa: E402
from classic_upright_print import board, glow  # noqa: E402
from consolearcade_screens import Screens  # noqa: E402
from dreamcast_print import mask  # noqa: E402

C = L.COLOURS
RED, INK, WHITE, SILVER = (204, 28, 38), (14, 14, 17), (244, 244, 240), (176, 180, 184)
PURPLE, MAUVE, GREY, BLUE, AQUA = (74, 44, 150), (136, 108, 196), (112, 112, 124), (20, 84, 176), (84, 184, 222)
# The name's strokes, in the photograph's pixels: each letter's pen, from stroke to stroke
NAME = [
    [(186, 62), (150, 138), (108, 200), (66, 246)], [(140, 78), (176, 48), (222, 52), (254, 84), (236, 122), (190, 148), (142, 158)],                                     # P
    [(352, 48), (306, 130), (256, 208), (246, 242), (276, 232), (322, 198)],                                                                                             # l
    [(436, 128), (398, 118), (356, 160), (334, 214), (346, 244), (384, 216), (436, 140)], [(436, 134), (408, 204), (410, 242), (440, 222), (470, 192)],                     # a
    [(494, 122), (474, 176), (484, 212), (524, 188), (566, 124)], [(628, 112), (570, 196), (506, 270), (462, 322), (434, 322), (470, 276), (540, 222), (610, 188)],        # y
    [(738, 148), (778, 108), (792, 62), (758, 48), (694, 92), (642, 164), (632, 226), (664, 250), (716, 234), (774, 192)],                                                  # C
    [(896, 42), (846, 128), (766, 246)], [(812, 178), (862, 126), (896, 122), (890, 158), (846, 218), (848, 246), (884, 232), (926, 196)],                                  # h
    [(1004, 120), (956, 138), (926, 194), (932, 240), (966, 240), (1012, 188), (1026, 136), (1004, 120)],                                                                   # o
    [(1092, 116), (1048, 192), (1034, 238), (1062, 236), (1112, 198)], [(1136, 50), (1118, 64)],                                                                            # i
    [(1204, 148), (1228, 122), (1196, 116), (1146, 164), (1126, 222), (1150, 246), (1208, 212)],                                                                            # c
    [(1244, 184), (1302, 164), (1340, 128), (1318, 112), (1268, 138), (1234, 196), (1242, 242), (1286, 238), (1340, 194)],                                                  # e
    [(1374, 180), (1458, 174)],                                                                                                                                            # -
    [(1530, 92), (1592, 54), (1540, 148), (1474, 246)],                                                                                                                    # 1
    [(1726, 54), (1678, 72), (1620, 144), (1594, 214), (1614, 246), (1662, 224), (1724, 142), (1744, 80), (1726, 54)],                                                      # 0
]
PEN = 32.0


# ---- Pieces --------------------------------------------------------------------------------------------------------------

def smoothed(points, n=14):
    """A smooth curve through points (Catmull-Rom)."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for p0, p1, p2, p3 in zip(pts, pts[1:], pts[2:], pts[3:]):
        out += [tuple(0.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1))
                for t in (j / n for j in range(n))]
    return out + [points[-1]]


def title(fill=WHITE, shade=(96, 98, 104)):
    """PlayChoice-10 as its brush wrote it, over its shadow, as a picture."""
    cover = Image.new("L", (1830, 360), 0)
    d = ImageDraw.Draw(cover)
    for stroke in NAME:
        line = smoothed(stroke) if len(stroke) > 2 else stroke
        for k, (x, y) in enumerate(line):
            r = PEN / 2 * (0.84 + 0.16 * math.sin(math.pi * k / max(1, len(line) - 1)))
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
            if k:
                d.line([line[k - 1], (x, y)], fill=255, width=round(2 * r))
    out = Image.new("RGBA", cover.size, shade + (0,))
    out.putalpha(ImageChops.lighter(ImageChops.offset(cover, 16, 8), ImageChops.offset(cover, 9, 4)))
    top = Image.new("RGBA", cover.size, fill + (0,))
    top.putalpha(cover)
    return Image.alpha_composite(out, top).crop((40, 24, 1790, 344))


def maker(ink, ground):
    """NINTENDO in its racetrack, as a picture: the word and the ring in one colour on another."""
    cover = mask("nintendo_logo.svg", 120)                                 # what the file fills is the ground round the word and the ring
    body = Image.new("L", cover.size, 0)
    ImageDraw.Draw(body).rounded_rectangle([0, 0, cover.width - 1, cover.height - 1], cover.height // 2, fill=255)
    out = Image.new("RGB", cover.size, ink)
    out.paste(ground, (0, 0), cover)
    out.putalpha(body)
    return out


def ragged(reg, x0, x1, v, high, colour, rng):
    """A stripe brushed across from x0 to x1, its ends and its edges ragged."""
    n = 40
    upper = [(x0 + (x1 - x0) * k / n, v + high / 2 + rng.uniform(-2.6, 2.6)) for k in range(n + 1)]
    lower = [(x0 + (x1 - x0) * k / n, v - high / 2 + rng.uniform(-2.6, 2.6)) for k in range(n + 1)]
    ends = [(x1 + rng.uniform(-16, 14), v + high * (0.3 - 0.2 * k)) for k in range(4)]
    reg.area(upper + ends + lower[::-1] + [(x0 + rng.uniform(-14, 16), v - high * (0.3 - 0.2 * k)) for k in range(4)], colour)


# ---- The faces -----------------------------------------------------------------------------------------------------------

def side(words):
    """A side: black board with its silver sticker, brushed with red and grey stripes, and the name climbing across it."""
    reg = Face(L, "side", C["body"])
    board(reg, tuple(c + 5 for c in C["body"]), 0.22)
    y0, y1, z0, z1 = L.STICKER
    for grow, colour, r in ((0.0, (206, 208, 208), 30.0), (5.0, INK, 26.0), (10.0, SILVER, 22.0)):
        reg.box_(y0 + grow, y1 - grow, z0 + grow, z1 - grow, colour, r=r)
    rng = random.Random(10)
    for k in range(11):
        z = z1 - 42.0 - 64.0 * k
        gap = 0.22 * (1 - abs(k - 5) / 5)                                   # the stripes stop short in the middle, where the name is
        a, b = y0 + 24.0, y1 - 24.0
        left, right = (a, b - (b - a) * gap * 2.2) if k < 6 else (a + (b - a) * gap * 2.2, b)
        if k < 10:
            ragged(reg, left + 14.0, right - 6.0, z - 30.0, 17.0, (132, 136, 142), rng)
        ragged(reg, left, right - 22.0, z, 25.0 if k not in (4, 5) else 11.0, RED, rng)
    reg.stamp(words.rotate(19.0, Image.BICUBIC, expand=True), (y0 + y1) / 2 + 2.0, (z0 + z1) / 2 + 12.0, 486.0)
    reg.stamp(maker(RED, SILVER), y0 + 76.0, z0 + 232.0, 76.0)
    return reg


def sign(words):
    """The lit sign: the name on black between red lines."""
    reg = Face(L, "sign", INK)
    for v, high in ((93.0, 5.0), (85.0, 7.0), (76.5, 4.0), (70.0, 2.0), (3.5, 5.0), (11.5, 7.0), (20.0, 4.0), (26.5, 2.0)):
        reg.box_(-290.0, 290.0, v - high / 2, v + high / 2, (226, 34, 40))
    glow(reg, (255, 236, 220))
    reg.stamp(words, 0.0, 47.0, 506.0)
    reg.stamp(maker(WHITE, INK), 128.0, 82.0, 72.0)
    return reg


def panel():
    """The control panel: two red halves in fine black lines with a black band between them, and each player's number and letters."""
    reg = Face(L, "panel", C["dark"])
    for x0, x1 in ((-276.0, -31.0), (31.0, 276.0)):
        reg.box_(x0, x1, 5.0, 160.0, RED)
        for k in range(18):
            v = 12.0 + 8.4 * k
            reg.box_(x0, x1, v, v + 1.9, (124, 16, 26))
    for x, v in [L.STICKS["p1"], L.STICKS["p2"]]:
        reg.dot(x, v, 24.0, (20, 20, 23))
    for name in ("b", "a"):
        for x, v in L.BUTTONS[name]:
            reg.dot(x, v, 21.0, (140, 20, 28))
            reg.text(name.upper(), "arialbd.ttf", 12.0, *reg.at(x, v - 31.0), WHITE)
    for x, text in ((-86.0, "1"), (214.0, "2")):
        reg.text(text, "ariali.ttf", 32.0, *reg.at(x, 48.0), WHITE)
    return reg


def notes():
    """The ridge's face: what the buttons above it do, in a purple, a grey and a blue box."""
    reg = Face(L, "notes", INK)
    for x0, x1, colour, lines in ((-282.0, -152.0, MAUVE, (0.9, 0.96, 0.6)), (-147.0, 142.0, GREY, (0.96, 0.9)), (147.0, 282.0, AQUA, (0.9, 0.7))):
        reg.box_(x0, x1, 3.0, 48.0, colour, r=7.0)
        for k, share in enumerate(lines):
            half = (x1 - x0 - 16.0) / 2 * share
            v = 39.0 - 9.0 * k
            reg.seam([((x0 + x1) / 2 - half, v), ((x0 + x1) / 2 + half, v)], WHITE, 2.6)
    reg.text("ENJOY SEVERAL GAMES WHILE TIME REMAINS!", "arialbd.ttf", 11.0, *reg.at(-2.0, 13.0), WHITE)
    return reg


def keys():
    """The ridge's slope: the small buttons' legends, each on a slanting tab, over the same three colours."""
    reg = Face(L, "keys", INK)
    for x0, x1, colour in ((-282.0, -152.0, PURPLE), (147.0, 282.0, BLUE)):
        reg.box_(x0, x1, 0.0, 39.0, colour)
    for key, text, tab in (("channel", "CHANNEL", MAUVE), ("enter", "ENTER", MAUVE), ("game", "SELECT", GREY), ("start", "START", GREY), ("reset", "RESET", AQUA)):
        x, v = L.KEY_AT[key], 16.0
        side_ = -1 if key == "reset" else 1
        reg.area([(x - 2.0 * side_, v - 8.0), (x + 40.0 * side_, v + 6.0), (x + 46.0 * side_, v + 20.0), (x + 4.0 * side_, v + 11.0)], tab)
        reg.dot(x, v, 12.5, (20, 20, 23))
        reg.text(text, "arialbd.ttf", 6.4, *reg.at(x + 27.0 * side_, v + 9.5), WHITE)
    reg.stamp(maker((230, 50, 50), INK), 92.0, 18.0, 44.0)
    return reg


def front():
    """The front: black, its two doors with their rims, the coin plates with their red price windows over the returns."""
    reg = Face(L, "front", C["body"])
    board(reg, tuple(c + 4 for c in C["body"]), 0.10)
    reg.soft([(-320, 800), (320, 800), (320, 728), (-320, 728)], (10, 10, 12), 18.0, 0.8)                 # the shade under the apron
    for (x0, x1), (z0, z1) in L.DOORS:
        reg.box_(x0, x1, z0, z1, (66, 66, 72), r=14.0)
        reg.box_(x0 + 4, x1 - 4, z0 + 4, z1 - 4, (26, 26, 30), r=11.0)
        reg.box_(x0 + 13, x1 - 13, z0 + 13, z1 - 13, (48, 48, 54), r=8.0)
        reg.box_(x0 + 16, x1 - 16, z0 + 16, z1 - 16, (30, 30, 34), r=7.0)
    for k, (x, z) in enumerate(L.PLATES):
        reg.box_(x - 25, x + 25, z - 24, z + 24, (196, 198, 200), r=2.5)
        reg.box_(x - 20, x + 20, z - 19, z + 19, (34, 34, 38), r=1.5)
        if k < 2:
            reg.box_(x - 6, x + 17, z - 16, z + 16, (150, 24, 26), r=1.5)
            reg.box_(x + 1, x + 11, z - 9, z + 9, (236, 190, 180), r=1.0)
            reg.box_(x - 14, x - 8, z - 17, z + 17, (196, 198, 200), r=1.0)
            reg.box_(x - 12.2, x - 9.8, z - 14, z + 14, (8, 8, 9))
        else:
            reg.box_(x - 16, x + 16, z - 15, z + 15, (92, 94, 98), r=1.5)
            reg.box_(x - 16, x + 16, z - 15, z - 2, (58, 60, 64), r=1.5)
    return reg


def apron():
    """The black board under the control panel, with the two speakers' slots."""
    reg = Face(L, "apron", C["body"])
    board(reg, tuple(c + 7 for c in C["body"]), 0.06)
    for cx, cz in L.GRILLES:
        for k in range(7):
            x = cx - 42.0 + 14.0 * k
            half = math.sqrt(L.GRILLE_R ** 2 - (x - cx) ** 2)
            reg.box_(x - 4.0, x + 4.0, cz - half, cz + half, (78, 76, 74), r=3.5)
            reg.box_(x - 2.6, x + 2.6, cz - half + 1.5, cz + half - 1.5, (12, 12, 14), r=2.5)
    return reg


def main(paintings, out):
    os.makedirs(out, exist_ok=True)
    words = title()
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["body"])
    for reg in (side(words), sign(words), panel(), notes(), keys(), front(), apron()):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "consolearcade_print.png"), optimize=True)
    Screens(paintings).both(0).save(os.path.join(out, "consolearcade_still.png"), optimize=True)
    print(f"Console Arcade Systems: consolearcade_print.png, consolearcade_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
