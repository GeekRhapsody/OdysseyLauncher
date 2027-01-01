"""Draws the printing of the PC Arcade Systems card, and its screen at rest, for pcarcade.py. pcarcade_layout.py has the sizes, the regions and the colours.

pcarcade_print.png: the lit board, the black front round the screen with its badges, the amber lamp, the speakers' plate, the coin unit's ribbed front with the
game's card, the control panel, the lit instructions, the doors, the back, and the swatches plain parts take their colour from. pcarcade_still.png: the game's
title, the video's first frame.

Sega's mark is a public domain file. The Lindbergh's name is drawn from outlines measured on Sega's flyer: I found no public domain file of it. The board, the
card and the instructions were a game's own, so they are the made-up Groove Courier's. Run it with the system Python (Pillow, NumPy, SciPy), after
tools/made-up-games has made its library and paintings.py the pcarcade_groove_* paintings:

    python tools/console-models/pcarcade_print.py artifacts/made-up-games artifacts/console-paintings artifacts/pcarcade
"""

import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcarcade_layout as L  # noqa: E402
from arcade_kit_print import Face, sega, swatches  # noqa: E402
from candy_print import blend, box_points, ink, wash  # noqa: E402
from hd_screens import edged, fitted  # noqa: E402
from pcarcade_screens import CYAN, PINK, YELLOW, Screens  # noqa: E402

C = L.COLOURS
INK, WHITE, SILVER = (20, 20, 23), (250, 250, 248), (190, 190, 194)

# The Lindbergh's name, each letter outlines (along, down) in the flyer's pixels, and the bar under it
NAME = [[(48, 0), (78, 0), (62, 58), (68, 74), (84, 82), (152, 82), (149, 90), (58, 90), (32, 80), (23, 62)], [(190, 0), (236, 0), (214, 90), (175, 90), (193, 8), (188, 6)], [(262, 0), (298, 0), (276, 90), (248, 90)],
        [(262, 0), (340, 0), (337, 7), (262, 7)], [(318, 12), (342, 9), (362, 76), (336, 76)], [(372, 0), (402, 0), (383, 74), (366, 90), (334, 90), (338, 83), (352, 83)],
        [(620, 0), (630, 0), (610, 90), (582, 90), (604, 0)], [(618, 0), (700, 0), (718, 11), (712, 29), (694, 41), (640, 41), (642, 34), (670, 34), (684, 25), (687, 12), (676, 6), (618, 6)],
        [(684, 40), (694, 41), (718, 54), (714, 74), (690, 90), (640, 90), (642, 83), (668, 83), (684, 72), (687, 54), (674, 42)],
        [(775, 0), (865, 0), (862, 7), (802, 7), (791, 29), (850, 29), (846, 38), (786, 38), (778, 62), (784, 76), (800, 82), (832, 82), (828, 90), (768, 90), (744, 81), (738, 61), (752, 18)],
        [(884, 0), (914, 0), (892, 90), (862, 90)], [(900, 0), (990, 0), (1010, 13), (1004, 33), (980, 43), (930, 43), (932, 36), (955, 36), (973, 26), (978, 11), (967, 6), (900, 6)], [(944, 42), (974, 42), (996, 90), (964, 90)],
        [(1060, 0), (1165, 0), (1161, 7), (1085, 7), (1063, 22), (1052, 62), (1060, 76), (1080, 82), (1100, 81), (1112, 55), (1096, 55), (1098, 47), (1144, 47), (1134, 90), (1050, 90), (1024, 76), (1021, 55), (1034, 18)],
        [(1192, 0), (1222, 0), (1200, 90), (1168, 90)], [(1290, 0), (1320, 0), (1290, 90), (1258, 90)], [(1210, 30), (1284, 30), (1282, 38), (1208, 38)],
        [(28, 122), (156, 122), (143, 167), (17, 167)], [(172, 111), (1318, 113), (1304, 157), (1172, 157), (1163, 168), (150, 168)]]
RING = [(446, 0), (545, 0), (570, 13), (560, 58), (530, 90), (425, 90)], [(476, 8), (528, 8), (538, 16), (529, 55), (508, 81), (457, 81)]       # its D
NAME_LONG = 1300.0


def name(reg, x, v, width, fill, under):
    """The cabinet's name, its middle at x and its letters' feet at v, width across; under: what its bar's words are cut in."""
    k = width / NAME_LONG

    def place(a, b):
        return x + (a - 670.0) * k, v + (90.0 - b) * k
    ink(reg, [(shape,) for shape in NAME] + [RING], place, fill)
    reg.text("UNIVERSAL CABINET", "timesi.ttf", 46.0 * k, *reg.at(x, v - 45.0 * k), under)


def ribs(reg, v0, v1, x0, x1, step=5.2):
    """Fine ribs along a silver plate, their tones close, so that they don't break up when the launcher shrinks them."""
    for k in range(int((v1 - v0) / step)):
        reg.box_(x0, x1, v0 + step * k, v0 + step * (k + 0.42), tuple(c - 20 for c in C["silver"]))


def board(screens):
    """The lit board: the game's picture, brighter towards its foot, where its lamp is, in a black border inside a clear rim, drawn dark, or it would break up in the grid."""
    reg = Face(L, "board", C["rim"])
    half, high = L.BOARD_HALF, L.BOARD_HIGH
    reg.box_(-half + 4, half - 4, 4, high - 4, INK, r=11)
    x0, x1, v0, v1 = L.ART
    wide, tall = round((x1 - x0) * reg.sx), round((v1 - v0) * reg.sy)
    art = fitted(screens.keyart, (wide, tall), (0.0, 0.035, 1.0, 0.035 + 1.5 * tall / wide))
    light = np.interp(np.linspace(1, 0, tall), [0.0, 0.16, 0.5, 1.0], [1.14, 1.06, 0.94, 0.82])[:, None, None]
    reg.img.paste(Image.fromarray((np.asarray(art, float) * light).clip(0, 255).astype("uint8")), tuple(round(a) for a in reg.px(x0, v1)))
    reg.stamp(edged(screens.logo, INK, 12), -196.0, 196.0, 330.0)
    reg.text("VELVET COMET", "ariblk.ttf", 15.0, *reg.at(x0 + 68, v1 - 18), WHITE)
    return reg


def glass():
    """The black front: a little paler at its top, where the lamp spills over it, with the maker's mark and the two labels."""
    reg = Face(L, "glass", (24, 25, 28))
    reg.soft([(-374, 548), (374, 548), (374, 649), (-374, 649)], (60, 44, 26), 26.0)
    x, (s0, s1) = L.OPENING["x"], L.OPENING["s"]
    reg.box_(-x - 3, x + 3, s0 - 3, s1 + 3, (14, 14, 16))
    reg.stamp(sega(SILVER, (24, 25, 28)), *L.BADGES["maker"], 40)
    x0, x1, v0, v1 = L.BADGES["player"]
    reg.area([(x0, v0 + 12), (x0 + 14, v0), (x1, v0 + 4), (x1, v1 - 8), (x1 - 16, v1 - 6), (x1 - 20, v1), (x0, v1)], (206, 32, 44))
    reg.text("1P", "arialbd.ttf", 21.0, *reg.at((x0 + x1) / 2, (v0 + v1) / 2 + 1), WHITE)
    x0, x1, v0, v1 = L.BADGES["notice"]
    reg.box_(x0, x1, v0, v1, (232, 230, 220))
    reg.box_(x0, x1, v1 - 10, v1, (236, 200, 40))
    for k in range(4):
        reg.seam([(x0 + 6, v0 + 24 - 5.6 * k), (x1 - 8 - 14 * (k == 3), v0 + 24 - 5.6 * k)], (150, 148, 142), 1.8)
    return reg


def lamp():
    """The amber lamp behind its ribbed window: almost white in its middle, through amber to dark at its ends, with the cabinet's name."""
    reg = Face(L, "lamp", (20, 12, 6))
    (v0, v1) = L.LAMP["s"]

    def glow(x, v):
        t = np.abs(x) / 350.0 + 0.10 * np.abs((v - (v0 + v1) / 2) / ((v1 - v0) / 2)) ** 2
        tone = blend([(0, (255, 244, 190)), (0.30, (255, 226, 110)), (0.52, (255, 190, 40)), (0.70, (244, 140, 14)), (0.84, (168, 70, 8)), (0.95, (62, 26, 8)), (1.1, (26, 14, 8))], t)
        return tone * (1 - 0.05 * (np.floor(v / 2.9) % 2)[..., None])
    wash(reg, box_points(-355, 355, v0 - 6, v1 + 6), glow)
    name(reg, 0.0, 607.0, 128.0, (120, 74, 10), (255, 244, 190))
    return reg


def bar():
    """The speakers' plate: ribbed, two speakers and a round vent at each end."""
    reg = Face(L, "bar", C["silver"])
    (v0, v1), s = L.BAR["s"], L.SPEAKERS
    ribs(reg, v0 + 4, v1 - 2, -414, 414)
    for way in (-1, 1):
        for x in s["x"]:
            reg.dot(way * x, s["s"], s["r"] + 3.5, (212, 212, 214))
            reg.dot(way * x, s["s"], s["r"], (18, 18, 20))
            reg.dot(way * x, s["s"], s["r"] * 0.62, (34, 34, 37))
            reg.dot(way * x, s["s"], s["r"] * 0.24, (24, 24, 26))
        x, r = s["vent"]
        reg.dot(way * x, s["s"], r, (138, 138, 141))
        for k in range(-2, 3):
            reg.seam([(way * x - (r * r - (5 * k) ** 2) ** 0.5 + 1, s["s"] + 5 * k), (way * x + (r * r - (5 * k) ** 2) ** 0.5 - 1, s["s"] + 5 * k)], (84, 84, 88), 2.0)
    return reg


def unit(screens):
    """The coin unit's ribbed front: the game's card in the middle, the price on its left, the card reader, the coin's plate and its label on its right."""
    reg = Face(L, "unit", C["silver"])
    ribs(reg, 2, L.UNIT_HIGH - 2, -187, 187)
    x0, x1, v0, v1 = L.PRICE
    reg.box_(x0 - 3, x1 + 3, v0 - 3, v1 + 3, (150, 150, 153), r=3)
    reg.box_(x0, x1, v0, v1, WHITE, r=2)
    reg.box_(x0 + 7, x1 - 7, v0 + 8, v1 - 8, (255, 176, 208), r=5)
    reg.text("1 PLAY", "arialbd.ttf", 12.0, *reg.at((x0 + x1) / 2, v0 + 33), (150, 20, 80))
    reg.text("3 SONGS", "arialbd.ttf", 10.5, *reg.at((x0 + x1) / 2, v0 + 19), (150, 20, 80))
    x0, x1, v0, v1 = L.CARD
    reg.box_(x0 - 2.5, x1 + 2.5, v0 - 2.5, v1 + 2.5, (150, 150, 153))
    wide, tall = round((x1 - x0) * reg.sx), round((v1 - v0) * reg.sy)
    reg.img.paste(fitted(screens.keyart, (wide, tall), (0.38, 0.0, 1.0, 0.93 * tall / wide)), tuple(round(a) for a in reg.px(x0, v1)))
    reg.stamp(edged(screens.logo, INK, 12), (x0 + x1) / 2, v0 + 30, 126)
    x0, x1, v0, v1 = L.MONEY
    reg.box_(x0, x1, v0, v1, (128, 126, 124))
    x0, x1, v0, v1 = L.READER
    reg.box_(x0 - 3, x1 + 3, v0 - 3, v1 + 3, (206, 206, 208), r=3)
    reg.box_(x0, x1, v0, v1, (16, 16, 18), r=2)
    reg.box_(x0 + 12, x1 - 12, v0 + 12, v0 + 22, (48, 48, 52), r=2)
    x0, x1, v0, v1 = L.PRICED
    reg.box_(x0, x1, v0, v1, (246, 212, 40))
    reg.text("1 PLAY", "arialbd.ttf", 8.4, *reg.at((x0 + x1) / 2, v1 - 6), INK)
    reg.text("¥100", "ariblk.ttf", 10.0, *reg.at((x0 + x1) / 2, v0 + 6), INK)
    for k in range(3):
        reg.seam([(82, 62 - 6 * k), (102, 62 - 6 * k)], (196, 196, 196), 1.6)
    return reg


def panel():
    """The control panel: black with a fine weave, its two names, the thin rings round its controls, and the plate with the moves at the unit's foot."""
    reg = Face(L, "panel", C["panel"])
    rng = np.random.default_rng(6)
    grain = np.round((np.asarray(Image.fromarray((rng.random((160, 280)) * 255).astype("uint8")).resize(reg.img.size, Image.BICUBIC), float)[..., None] / 255 - 0.5) * 3)

    def weave(x, v):
        level = np.interp(v, [0, 90, 170, 280, 470], [40, 36, 33, 30, 27])[..., None]
        return level * np.array((1.0, 1.01, 1.06)) + grain * 2
    wash(reg, box_points(-416, 416, -6, 479), weave)
    reg.seam([(-416, 282), (416, 282)], (16, 16, 18), 3.0)
    reg.box_(-366, 366, 168, 254, (18, 18, 20), r=2)
    for way in (-1, 1):
        reg.box_(*sorted((way * 340, way * 362)), 170, 252, (96, 97, 101))
    reg.stamp(sega(SILVER, C["panel"]), -303.0, 141.0, 70)
    name(reg, 258.0, 40.0, 132.0, SILVER, C["panel"])
    for x, v in L.BUTTONS["p1"] + L.BUTTONS["start"] + [L.STICKS["p1"]]:
        reg.dot(x, v, 23.0, (178, 178, 182))
        reg.dot(x, v, 20.8, (30, 30, 33))
    x, v = L.BUTTONS["start"][0]
    reg.text("START", "arialbd.ttf", 7.0, *reg.at(x, v + 28), SILVER)
    for x, v in L.SCREWS:
        reg.dot(x, v, 4.2, (150, 151, 154))
    x0, x1, v0, v1 = L.APRON
    reg.box_(x0, x1, v0, v1 + 8, (176, 176, 178))
    reg.box_(x0 + 5, x1 - 5, v0 + 5, v1 + 8, (74, 75, 80))
    for k in range(3):
        for n in range(7):
            reg.seam([(x0 + 16 + 118 * k, v1 - 10 - 10 * n), (x0 + 70 + 118 * k + 14 * ((n * 7 + k) % 3), v1 - 10 - 10 * n)], (186, 186, 190), 2.4)
    return reg


def strip(screens):
    """The instructions under their clear cover, lit: fifteen songs, each with its picture and what it's like to play."""
    reg = Face(L, "strip", (246, 250, 252))
    x0, x1, v0, v1 = L.STRIP
    wide = (x1 - x0) / 15
    for k in range(15):
        x = x0 + wide * k
        tone = (PINK, CYAN, YELLOW, (150, 90, 220), (255, 130, 40))[k % 5]
        reg.box_(x + 2, x + wide - 2, v1 - 34, v1 - 3, tone)
        cel = (screens.people if k % 2 else screens.pip)[(k * 2) % 9][0]
        high = 29.0
        reg.stamp(cel, x + wide / 2, v1 - 19, high * cel.width / cel.height)
        reg.seam([(x + 5, v1 - 42), (x + wide - 7, v1 - 42)], (60, 60, 70), 3.4)
        for n in range(3):
            reg.seam([(x + 5, v1 - 51 - 7 * n), (x + wide - 9 - 6 * ((k + n) % 3), v1 - 51 - 7 * n)], (150, 156, 166), 2.4)
    return reg


def doors_():
    """The low box's leaning face: its big door, and the small one the coins fall behind."""
    reg = Face(L, "doors", C["body"])
    for x0, x1, v0, v1 in L.DOORS:
        reg.box_(x0 - 2.6, x1 + 2.6, v0 - 2.6, v1 + 2.6, (19, 19, 21), r=3)
        reg.box_(x0, x1, v0, v1, (40, 41, 45), r=2)
    reg.soft([(-380, 372), (380, 372), (380, 480), (-380, 480)], (14, 14, 16), 34.0, 0.85)      # in the panel's shade
    return reg


def back():
    """The back of the monitor's cover: its slots."""
    reg = Face(L, "back", C["body"])
    for k in range(9):
        for x in (-118, 118):
            reg.box_(x - 84, x + 84, 1060 + 26 * k, 1070 + 26 * k, (18, 18, 20), r=4)
    return reg


def main(made_up, paintings, out):
    os.makedirs(out, exist_ok=True)
    screens = Screens(made_up, paintings)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["body"])
    for reg in (board(screens), glass(), panel(), unit(screens), strip(screens), lamp(), bar(), doors_(), back()):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "pcarcade_print.png"), optimize=True)
    screens.frame(0).save(os.path.join(out, "pcarcade_still.png"), optimize=True)
    print(f"PC Arcade Systems: pcarcade_print.png, pcarcade_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
