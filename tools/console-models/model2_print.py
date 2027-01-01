"""Draws the printing of the Model 2 card, for model2.py: one texture (model2_print.png) and the two screens' still (model2_still.png, the video's first
frame). Run it with the system Python (Pillow):

    python tools/console-models/model2_print.py artifacts/made-up-games artifacts/model2

The cabinet's own artwork is Daytona USA's, a real game's, so the card has a made-up one's in its places, sizes and colours: the sign's pack of cars
under a yellow to magenta sky with RACE LEADER at both ends, the chequered bands on the orange sides, the numbered seats with their script. The game is
tools/made-up-games's Turbo Tarmac (1994, "a sit-down cabinet with a gear stick"). SEGA's mark is sega_logo.svg, public domain.
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model2_layout as L  # noqa: E402
from arcade_kit_print import Face, font, sega, swatches  # noqa: E402
from model2_screens import GLASS, Screens, logo  # noqa: E402
from windows_pc_print import gradient  # noqa: E402

INK = (16, 12, 18)
ORANGE, MAGENTA = L.COLOURS["orange"], (194, 38, 120)
SKY_BLUE = (52, 176, 226)
STEEL = L.COLOURS["steel"]


# ---- Pieces ----------------------------------------------------------------------------------------------------------------

def words(text, name, size, stops, edges, slant=0.0):
    """Words as a picture, graded from top to bottom through stops, inside edges: (width, colour) from the inside out. size and the widths are in
    pixels; slant leans them to the right."""
    f = font(name, size)
    pad = sum(w for w, _ in edges) + 6
    x0, y0, x1, y1 = f.getbbox(text)
    cover = Image.new("L", (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), 0)
    ImageDraw.Draw(cover).text((pad - x0, pad - y0), text, font=f, fill=255)
    if slant:
        w, h = cover.size
        cover = cover.transform((w + round(h * slant), h), Image.AFFINE, (1, slant, -h * slant, 0, 1, 0), Image.BICUBIC)
    out = Image.new("RGBA", cover.size, (0, 0, 0, 0))
    for k in reversed(range(len(edges))):
        grown = cover
        for _ in range(sum(w for w, _ in edges[:k + 1])):
            grown = grown.filter(ImageFilter.MaxFilter(3))
        out.paste(edges[k][1] + (255,), (0, 0), grown)
    out.paste(gradient(cover.size, stops), (0, 0), cover)
    return out


def racer(body, stripe, size=420):
    """A car of the game's seen from the front, as a picture: a low wedge with its lamps up, outlined as the sign's are."""
    w, h = size, round(size * 0.66)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def area(points, fill, line=7):
        points = [(x * w, y * h) for x, y in points]
        d.polygon(points, fill=fill)
        d.line(points + points[:2], fill=INK, width=line, joint="curve")
    dark = tuple(round(c * 0.62) for c in body)
    for x in (0.10, 0.76):
        area([(x, 0.72), (x + 0.14, 0.72), (x + 0.14, 0.97), (x, 0.97)], (26, 24, 30))
    area([(0.27, 0.05), (0.73, 0.05), (0.86, 0.38), (0.14, 0.38)], body)
    area([(0.30, 0.10), (0.70, 0.10), (0.80, 0.38), (0.20, 0.38)], (150, 206, 236))
    d.polygon([(0.40 * w, 0.12 * h), (0.52 * w, 0.12 * h), (0.38 * w, 0.37 * h), (0.25 * w, 0.37 * h)], fill=(222, 244, 252))
    area([(0.14, 0.38), (0.86, 0.38), (0.97, 0.60), (0.03, 0.60)], body)
    d.polygon([(0.42 * w, 0.40 * h), (0.58 * w, 0.40 * h), (0.61 * w, 0.58 * h), (0.39 * w, 0.58 * h)], fill=stripe)
    area([(0.03, 0.60), (0.97, 0.60), (0.95, 0.88), (0.05, 0.88)], dark)
    area([(0.28, 0.68), (0.72, 0.68), (0.70, 0.80), (0.30, 0.80)], (24, 22, 28), 4)
    for x in (0.09, 0.74):
        area([(x, 0.62), (x + 0.17, 0.62), (x + 0.16, 0.76), (x + 0.01, 0.76)], (255, 244, 190), 5)
    return img


def chequers(face, x0, x1, v0, v1, rows, fade):
    """Rows of chequers between two heights, their black going from full to nothing: fade is -1 to fade downwards, 1 upwards."""
    high = (v1 - v0) / rows
    wide = 24.0
    layer = face.layer()
    d = ImageDraw.Draw(layer)
    for r in range(rows):
        level = 1 - r / rows
        top = v1 - high * r if fade < 0 else v0 + high * (r + 1)
        k = 0
        while x0 + wide * k < x1:
            if (k + r) % 2 == 0:
                d.rectangle([*face.px(x0 + wide * k, top), *face.px(x0 + wide * (k + 1), top - high)], fill=INK + (round(245 * level),))
            k += 1
    face.over(layer)


def chequered_flag(face, corners):
    """A waving chequered flag between (x, v) corners: its left edge's foot and top, its right edge's foot and top."""
    (ax, a0, a1), (bx, b0, b1) = corners
    cols, rows = 7, 5

    def at(i, j):
        t, s = i / cols, j / rows
        return ax + (bx - ax) * t, (a0 + (a1 - a0) * s) * (1 - t) + (b0 + (b1 - b0) * s) * t + 7 * math.sin(t * 6.3)
    for i in range(cols):
        for j in range(rows):
            face.area([at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], INK if (i + j) % 2 else (246, 244, 240))


# ---- The sign, the sides and the seats -------------------------------------------------------------------------------------

CARS = [((250, 204, 30), (30, 30, 34)), ((40, 78, 190), (244, 244, 244)), ((238, 238, 238), (36, 90, 200)), ((214, 40, 46), (250, 220, 60)), ((60, 170, 96), (244, 244, 244)),
        ((130, 60, 170), (250, 210, 60))]


def pack(face, side):
    """A pack of cars coming on, the nearest three in front, fading into the sky towards the sign's middle."""
    rows = [(5, 300.0, 1776.0, 34.0, 26.0), (6, 360.0, 1766.0, 44.0, 33.0), (5, 420.0, 1752.0, 60.0, 46.0), (4, 500.0, 1732.0, 84.0, 66.0)]
    n = 1
    for k, (count, near, v, size, step) in enumerate(rows):
        for i in range(count):
            car = racer(*CARS[(2 * n + n // 3) % len(CARS)])
            car.putalpha(car.getchannel("A").point(lambda a, k=k: round(a * (0.45 + 0.17 * k))))
            face.stamp(car, side * (near + step * i), v + 3.0 * math.sin(i * 2.0), size)
            n += 1
    for (x, v), spec in zip(((652.0, 1690.0), (378.0, 1698.0), (514.0, 1674.0)), (0, 2, 1) if side < 0 else (3, 1, 0)):
        face.stamp(racer(*CARS[spec]), side * x, v, 136.0)


def draw_sign(image, name):
    face = Face(L, "sign", ORANGE)
    w, h = face.img.size
    face.img.paste(gradient((w, h), [(0.0, (252, 238, 168)), (0.22, (252, 214, 110)), (0.42, (246, 128, 96)), (0.60, MAGENTA), (1.0, (200, 42, 126))]))
    for side in (-1, 1):
        pack(face, side)
    low, high = 1532.0, 1617.0
    for side in (-1, 1):
        ends = [(810.0, low), (810.0, high), (404.0, high), (356.0, low)]
        cover = face.cut([(side * x, v) for x, v in ends])
        face.img.paste(gradient((w, h), [(0.0, (18, 60, 170)), (0.67, (18, 60, 170)), (0.82, (30, 138, 222)), (0.96, (18, 70, 180)), (1.0, (18, 60, 170))]), (0, 0), cover)
        face.seam([(side * 810.0, high), (side * 404.0, high), (side * 356.0, low)], INK, 3.0)
        for k in range(3):
            x = 384.0 - 32.0 * k
            face.area([(side * x, high - 2.0), (side * (x - 13.0), high - 2.0), (side * (x - 61.0), low + 2.0), (side * (x - 48.0), low + 2.0)], (36, 146, 226))
            face.seam([(side * (x - 13.0), high - 2.0), (side * (x - 61.0), low + 2.0)], INK, 2.5)
        leader = words("RACE LEADER", "impact.ttf", 150, [(0.0, (255, 240, 90)), (1.0, (255, 196, 20))], [(9, (214, 36, 22))], 0.24)
        face.stamp(leader, side * 592.0, 1574.0, 334.0)
    face.box_(-804.0, 804.0, 1520.0, low, (18, 60, 170))
    face.stamp(sega(SKY_BLUE, (246, 250, 252)), -168.0, 1758.0, 112.0)
    face.stamp(shadowed(name), 4.0, 1660.0, 560.0)
    return face


def shadowed(name):
    """The game's logo on a dark glow of its own shape, as it stands on a pale ground."""
    pad = 60
    out = Image.new("RGBA", (name.width + 2 * pad, name.height + 2 * pad), (10, 14, 60, 0))
    cover = Image.new("L", out.size, 0)
    cover.paste(name.getchannel("A").point(lambda a: 255 if a > 90 else 0), (pad, pad))
    cover = cover.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(7))
    out.putalpha(cover.point(lambda a: min(255, round(a * 1.1))))
    out.alpha_composite(name, (pad, pad))
    return out


def draw_side(name, which):
    """A side's art: orange, and across its middle a yellow band between rows of fading chequers, with the game's name."""
    face = Face(L, which, ORANGE)
    low, high = 840.0, 1326.0
    w, h = face.img.size
    span = face.v1 - face.v0

    def t(v):
        return (face.v1 - v) / span
    bands = [(0.0, ORANGE), (t(high + 1.0), ORANGE), (t(high), (232, 52, 120)), (t(1280.0), (244, 134, 60)), (t(1236.0), (250, 212, 40)), (t(1150.0), (252, 226, 90)),
             (t(1085.0), (252, 246, 214)), (t(1010.0), (252, 226, 90)), (t(924.0), (250, 212, 40)),
             (t(880.0), (244, 134, 60)), (t(low), (232, 52, 120)), (t(low - 1.0), ORANGE), (1.0, ORANGE)]
    face.img.paste(gradient((w, h), bands))
    chequers(face, face.x0, face.x1, 1242.0, high, 6, -1)
    chequers(face, face.x0, face.x1, low, 917.0, 5, 1)
    for v in (1414.0, 1396.0, 1378.0):
        face.seam([(face.x0, v), (face.x1, v)], tuple(round(c * 0.78) for c in ORANGE), 5.0)     # the grooves moulded over the art
    middle = 1222.0 if which == "right" else -1222.0
    face.stamp(shadowed(name), middle, 1068.0, 470.0)
    face.stamp(sega(SKY_BLUE, (250, 252, 252)), middle - 150.0, 1190.0, 118.0)
    return face


def draw_seat(number):
    """A seat's back: its number, and the game's line in script between its flags."""
    face = Face(L, f"seat{number}", ORANGE)
    face.soft([(-200.0, 640.0), (200.0, 640.0), (200.0, 655.0), (-200.0, 655.0)], tuple(round(c * 0.72) for c in ORANGE), 5.0)
    digit = words(str(number), "ariblk.ttf", 420, [(0.0, (255, 232, 40)), (0.45, (255, 214, 30)), (1.0, (246, 110, 24))], [(12, INK)], 0.26)
    shade = Image.new("RGBA", digit.size, INK + (0,))
    shade.putalpha(digit.getchannel("A"))
    wide = 168.0 if number == 2 else 142.0
    face.stamp(shade, 26.0, 938.0, wide)
    face.stamp(digit, 14.0, 946.0, wide)
    chequered_flag(face, ((-172.0, 800.0, 884.0), (-52.0, 786.0, 880.0)))
    for text, v, x, wide in (("Six Cities", 804.0, 30.0, 262.0), ("One Night", 744.0, 18.0, 272.0), ("No Limits", 685.0, -2.0, 248.0)):
        line = words(text, "BRUSHSCI.TTF", 210, [(0.0, (226, 44, 74)), (0.55, (176, 40, 130)), (1.0, (80, 40, 160))], [(4, (196, 40, 110)), (8, (255, 238, 166)), (8, INK)])
        face.stamp(line, x, v, wide)
    for x, v in ((-160.0, 1004.0), (160.0, 1004.0)):
        face.dot(x, v, 4.0, (196, 190, 186))
    return face


# ---- The dashboard ---------------------------------------------------------------------------------------------------------

def draw_dash():
    """The dashboard's face: the sticker over START and the view buttons, the steel arch with its three gauges, and the two small speakers."""
    face = Face(L, "dash", L.COLOURS["dash"])
    middle, half, foot, top = L.POD
    arch = [(middle + half * math.cos(a), max(foot, foot + 40.0 + (top - foot - 40.0) * math.sin(a))) for a in (math.pi * k / 40 for k in range(41))]
    face.area([(x, v) for x, v in arch] + [(middle - half, foot), (middle + half, foot)], STEEL)
    for k in range(5):
        x = middle - 120.0 + 60.0 * k
        face.soft([(x - 7.0, foot + 6.0), (x + 7.0, foot + 6.0), (x + 7.0, top - 34.0), (x - 7.0, top - 34.0)], (172, 172, 174) if k % 2 else (128, 128, 131), 9.0, 0.6)
    for k, (x, v, r) in enumerate(L.GAUGES):
        face.dot(x, v, r + 4.0, (22, 22, 25))
        face.dot(x, v, r, (238, 236, 228))
        for i in range(11):
            a = math.radians(225 - 27 * i)
            face.seam([(x + r * 0.78 * math.cos(a), v + r * 0.78 * math.sin(a)), (x + r * 0.93 * math.cos(a), v + r * 0.93 * math.sin(a))], (40, 40, 44), 1.6)
        a = math.radians((196, 146, 120)[k])
        face.seam([(x - r * 0.15 * math.cos(a), v - r * 0.15 * math.sin(a)), (x + r * 0.72 * math.cos(a), v + r * 0.72 * math.sin(a))], (214, 30, 26), 3.0)
        face.dot(x, v, 3.6, (60, 60, 64))
    for x, v in L.GRILLES:
        face.dot(x, v, 19.0, (16, 16, 18))
        face.dot(x, v, 16.0, (78, 78, 80))
        for i in range(-2, 3):
            for j in range(-2, 3):
                if i * i + j * j < 6:
                    face.dot(x + 6.2 * i, v + 6.2 * j, 2.0, (18, 18, 20))
    face.area(L.STICKER, (30, 78, 206))
    face.area([(-304.0, 889.0), (-262.0, 889.0), (-262.0, 937.0), (-298.0, 933.0)], (250, 168, 40))
    face.area([(-254.0, 889.0), (-170.0, 889.0), (-170.0, 905.0), (-190.0, 926.0), (-200.0, 946.0), (-254.0, 939.0)], (112, 214, 164))
    for points in ([(-296.0, 936.0), (-266.0, 939.0), (-266.0, 930.0), (-296.0, 927.0)], [(-250.0, 941.0), (-204.0, 947.0), (-204.0, 937.0), (-250.0, 931.0)]):
        face.area(points, (208, 30, 34))
    face.area([(-291.0, 901.0), (-277.0, 899.0), (-271.0, 920.0), (-276.0, 920.0), (-280.0, 905.0), (-291.0, 906.0)], (150, 40, 20))        # the seat's picture
    for v in (925.0, 915.0, 905.0, 896.0):
        face.seam([(-248.0, v), (-190.0 - (v - 896.0) * 0.5, v)], (28, 96, 78), 2.6)
    at = face.at(-312.0, 879.0)
    face.text("START", "ariblk.ttf", 13.0, *at, (255, 226, 40), "lm")
    x0, x1, v0, v1 = L.PLATE
    face.box_(x0, x1, v0, v1, STEEL)
    face.box_(-290.0, -184.0, 823.5, 858.5, (34, 34, 37), 2.0)
    face.dot(*L.START_AT, 15.5, (40, 40, 43))
    for x in (x0 + 7.0, x1 - 7.0):
        for v in (v0 + 7.0, v1 - 7.0):
            face.dot(x, v, 3.0, (92, 92, 95))
    return face


def draw_header():
    """The instruction card over a tube: two orange panels of small print with a wheel between them, and SEGA."""
    face = Face(L, "header", (34, 110, 196))
    for x0, x1 in ((-264.0, -84.0), (62.0, 226.0)):
        face.box_(x0, x1, 6.0, 36.0, (252, 196, 96), 2.0)
        for v, end in ((28.0, 0.92), (20.0, 0.7), (12.0, 0.84)):
            face.seam([(x0 + 10.0, v), (x0 + 10.0 + (x1 - x0 - 20.0) * end, v)], (196, 120, 44), 2.4)
    face.box_(-82.0, 56.0, 6.0, 36.0, (252, 214, 138), 2.0)
    face.circle(*face.at(-46.0, 21.0), 11.0, None, (40, 34, 36), 4.0)
    face.seam([(-56.0, 21.0), (-36.0, 21.0)], (40, 34, 36), 3.4)
    face.area([(-22.0, 27.0), (-8.0, 21.0), (-22.0, 15.0)], (214, 44, 36))
    for x in (8.0, 30.0):
        face.box_(x, x + 12.0, 10.0, 32.0, (70, 66, 70), 3.0)
    face.stamp(sega((255, 255, 255), (34, 110, 196)), 262.0, 21.0, 46.0)
    return face


def draw_rear():
    """A base's end: three sets of louvres, each with its row of screws."""
    face = Face(L, "rear", L.COLOURS["base"])
    for x in (-196.0, -46.0, 104.0):
        for k in range(6):
            v = 168.0 + 17.0 * k
            face.box_(x + 18.0, x + 96.0, v, v + 9.0, (12, 12, 14), 4.0)
            face.box_(x + 18.0, x + 96.0, v + 9.0, v + 12.0, (78, 78, 84), 1.5)
            face.dot(x + 6.0, v + 5.0, 2.4, (112, 112, 116))
    for x in (-234.0, -78.0, 78.0, 234.0):
        face.dot(x, 292.0, 4.5, (120, 120, 124))
    return face


def draw_coin():
    """The coin box's front: its upper door with a slot and a lit red window for each seat and the return, and the cash door under it."""
    face = Face(L, "coin", L.COLOURS["black"])
    line, dark = (66, 66, 70), (16, 16, 18)
    for v0, v1 in ((470.0, 728.0), (216.0, 458.0)):
        face.box_(-90.0, 90.0, v0, v1, line, 12.0)
        face.box_(-87.0, 87.0, v0 + 3.0, v1 - 3.0, (26, 26, 29), 10.0)
    for x, v in L.COIN["slots"]:
        face.box_(x - 9.0, x + 47.0, v - 30.0, v + 30.0, dark, 5.0)
        face.box_(x - 5.0, x + 5.0, v - 23.0, v + 23.0, (152, 152, 154), 2.0)
        face.box_(x - 1.8, x + 1.8, v - 19.0, v + 19.0, (10, 10, 12))
        face.box_(x + 11.0, x + 42.0, v - 21.0, v + 21.0, (236, 38, 34), 3.0)
        face.box_(x + 16.0, x + 37.0, v + 3.0, v + 13.0, (255, 196, 180), 1.0)
    face.box_(-62.0, 26.0, 500.0, 552.0, dark, 5.0)
    for x in (-56.0, -14.0):
        face.box_(x, x + 34.0, 506.0, 546.0, (58, 58, 62), 3.0)
    for x, v in ((56.0, 560.0), (62.0, 390.0)):
        face.dot(x, v, 9.0, (150, 150, 152))
        face.dot(x, v, 4.5, (60, 60, 64))
    return face


def draw_shifter():
    """The gear lever's plate: the gate's four numbers and the square boot the lever comes out of."""
    face = Face(L, "shifter", (52, 52, 56))
    face.box_(182.0, 307.0, 14.0, 166.0, (30, 30, 33), 8.0)
    face.box_(218.0, 286.0, 62.0, 130.0, (150, 104, 74), 9.0)
    face.box_(226.0, 278.0, 70.0, 122.0, (22, 22, 25), 7.0)
    for text, x, v in (("1", 200.0, 142.0), ("2", 200.0, 50.0), ("3", 298.0, 142.0), ("4", 298.0, 50.0)):
        face.text(text, "ariblk.ttf", 17.0, *face.at(x, v), (232, 232, 230))
    face.stamp(sega((210, 210, 212), (30, 30, 33)), 246.0, 28.0, 44.0)
    for x in (189.0, 300.0):
        for v in (8.0, 172.0):
            face.dot(x, v, 3.6, (140, 140, 142))
    return face


def draw_boss():
    """The steel plate of a wheel's boss, its screws and its brushed shine."""
    face = Face(L, "boss", STEEL)
    for k, x in enumerate((-44.0, -8.0, 30.0, 58.0)):
        face.soft([(x - 9.0, -64.0), (x + 9.0, -64.0), (x + 22.0, 64.0), (x + 4.0, 64.0)], (178, 178, 180) if k % 2 else (126, 126, 129), 8.0, 0.7)
    for x, v in ((-48.0, 14.0), (48.0, 14.0), (0.0, -46.0)):
        face.dot(x, v, 5.5, (84, 84, 88))
        face.dot(x, v, 3.6, (168, 168, 170))
    return face


def main():
    made_up, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    name = logo(made_up)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), L.COLOURS["black"])
    faces = [draw_sign(image, name), draw_side(name, "right"), draw_side(name, "left"), draw_seat(1), draw_seat(2), draw_dash(), draw_header(), draw_rear(), draw_coin(),
             draw_shifter(), draw_boss()]
    for face in faces:
        face.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "model2_print.png"))
    screens = Screens(made_up)
    screens.both(0).save(os.path.join(out, "model2_still.png"))
    print("model2_print.png", image.size)


if __name__ == "__main__":
    main()
