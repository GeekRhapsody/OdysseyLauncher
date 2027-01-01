"""Draws the printing of the MAME card, and its screen at rest, for mame.py. mame_layout.py has the sizes, the regions and the colours.

mame_print.png: the sides with their oval sticker, the sign, the control panel's overlay, the striped border of the screen, the front with its coin door, the
apron with the speaker in it, the instructions and the swatches plain parts take their colour from. mame_still.png: the game's title, the video's first frame.

Donkey Kong's artwork is Nintendo's, so a made-up game's takes its places in its manner and colours: Museum Mayhem's burglar before its skeleton and mummy's
case in the oval, its name on the green plate over it, the watchman and the cat on the striped sign, and the cast in the border's round badges and the
panel's three arches, with its maker's name where Nintendo's was. Run it with the system Python (Pillow, NumPy, SciPy, ImageMagick), after
tools/made-up-games has made its library and paintings.py the side_musemyhm and mame_museum_* paintings:

    python tools/console-models/mame_print.py artifacts/made-up-games artifacts/console-paintings artifacts/mame
"""

import math
import os
import sys

from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mame_layout as L  # noqa: E402
from arcade_kit_print import Face, swatches  # noqa: E402
from big_blue_print import logo  # noqa: E402
from classic_upright_print import INK, badge, board, cast, glow, plate, worn  # noqa: E402
from mame_screens import GLASS, Screens  # noqa: E402

C = L.COLOURS
WHITE, RED, ORANGE, OCHRE, MAROON = (244, 242, 236), (226, 40, 42), (250, 134, 56), (238, 160, 44), (176, 34, 44)
GREEN, GOLD, PINK = (104, 168, 62), (246, 206, 46), (240, 150, 190)
MAKER = "ARCWAVE"


def side(made_up, paintings):
    """A side: the oval sticker with its name on a green plate at the top and its maker's on a yellow one at the foot."""
    reg = Face(L, "side", C["body"])
    board(reg, C["body"], 0.08)
    s, x = L.STICKER, L.ART_MIDDLE
    (z0, z1), half = s["z"], s["half"]
    middle, high = (z0 + z1) / 2, (z1 - z0) / 2

    def oval(grow):
        """The sticker's outline: an oval a little squarer than an ellipse."""
        spots = [math.radians(a) for a in range(0, 360, 4)]
        return [(x + (half + grow) * math.copysign(abs(math.cos(a)) ** 0.88, math.cos(a)), middle + (high + grow) * math.copysign(abs(math.sin(a)) ** 0.88, math.sin(a))) for a in spots]
    for grow, colour in ((9, WHITE), (0, INK), (-5, GREEN), (-13, INK), (-17, WHITE)):
        reg.area(oval(grow), colour)
    art = Image.open(os.path.join(paintings, "side_musemyhm.png")).convert("RGBA")
    reg.area(oval(-20), art.getpixel((40, 300))[:3])                               # the painting's own red, out to the oval's edge
    reg.stamp(art, x + 4, 1214.0, 470.0, reg.cut(oval(-20)))
    for (z, w, h), ground, rim in ((s["title"], GREEN, 7), (s["maker"], GOLD, 5)):
        for grow, colour in ((rim + 7, WHITE), (rim, INK), (0, ground)):
            reg.box_(x - w - grow, x + w + grow, z - h - grow, z + h + grow, colour, r=(h + grow) * (0.9 if h > 40 else 0.35))
    name = logo(made_up, "musemyhm")
    top, low = name.crop((0, 0, name.width, name.height // 2)), name.crop((0, name.height // 2, name.width, name.height))
    reg.stamp(top.crop(top.getbbox()), x, s["title"][0] + 24, 246)
    reg.stamp(low.crop(low.getbbox()), x, s["title"][0] - 25, 250)
    reg.text(MAKER, "ariblk.ttf", 38.0, *reg.at(x, s["maker"][0]), INK)
    return reg


def sign(made_up, people):
    """The sign, lit from behind: stripes of orange, white and red, the name slanting up a white band across them, the watchman after the cat."""
    reg = Face(L, "sign", WHITE)
    for k in range(-14, 22):
        v = -260 + 27 * k
        reg.area([(-300, v), (300, v + 160), (300, v + 160 + 14), (-300, v + 14)], (ORANGE, RED)[k % 2])
    reg.area([(-300, 4), (300, 60), (300, 128), (-300, 72)], WHITE)
    guard, cat = people[0], people[1]
    name = logo(made_up, "musemyhm")
    half = name.height // 2
    top, low = (part.crop(part.getbbox()) for part in (name.crop((0, 0, name.width, half)), name.crop((0, half, name.width, name.height))))
    for part, x, v, wide in ((top, -106, 62, 214), (low, 110, 82, 214)):
        turned = part.rotate(5.3, Image.BICUBIC, expand=True)
        dark = Image.new("RGBA", turned.size, (40, 16, 60, 0))
        dark.putalpha(turned.getchannel("A").filter(ImageFilter.MaxFilter(9)))
        for dx, dv in ((-1.6, 1.2), (1.6, 1.2), (-1.6, -1.6), (1.6, -1.6)):
            reg.stamp(dark, x + dx, v + dv, wide)
        reg.stamp(turned, x, v, wide)
    reg.stamp(guard, -256, 66, 88)
    reg.stamp(cat, 260, 70, 80)
    plate(reg, MAKER, 96, 21, 96, 21)
    glow(reg, (255, 236, 190))
    return reg


def grown(points, by):
    """A four-sided outline, every edge moved out by mm."""
    out = []
    for k in range(4):
        (ax, ay), (bx, by_), (cx, cy) = points[k - 1], points[k], points[(k + 1) % 4]
        edges = []
        for (px, py), (qx, qy) in (((ax, ay), (bx, by_)), ((bx, by_), (cx, cy))):
            size = math.hypot(qx - px, qy - py)
            nx, ny = (qy - py) / size, -(qx - px) / size
            edges.append((nx, ny, nx * px + ny * py + by))
        (a, b, e), (c, d, f) = edges
        det = a * d - b * c
        out.append(((e * d - b * f) / det, (a * f - e * c) / det))
    return out


def surround(people, things):
    """The border printed on the glass: bands of red, white and orange round the opening, a round badge at each corner and small things along them."""
    reg = Face(L, "surround", OCHRE)
    inner = L.OPENING
    bands = [(44, WHITE), (39, MAROON), (30, WHITE), (25, ORANGE), (14, WHITE), (10, MAROON), (3, WHITE)]
    for by, colour in bands:
        reg.area(grown(inner, by), colour)
    reg.area(inner, C["inside"])
    guard, cat = people[2], people[3]
    skull, mummy, _, gem = things
    for picture, x, s, wide in ((gem, -248, 330, 40), (skull, -236, 200, 46), (gem, 250, 350, 40), (skull, 238, 214, 46), (gem, -70, 46, 40), (gem, 84, 46, 40), (skull, 6, 47, 46)):
        reg.stamp(picture, x, s, wide)
    for (x, s, r), picture, ground, share, drop in zip(L.BADGES, (mummy, guard, cat, skull), (MAROON, ORANGE, OCHRE, (70, 130, 190)), (1.7, 1.75, 1.75, 1.6), (0.10, 0.06, 0.06, 0.0)):
        badge(reg, picture, x, s, r - 9, ground, ((r + 4, WHITE), (r, INK), (r - 5, WHITE), (r - 7, INK)), share, drop)
    return reg


def arch(reg, picture, x, wide, v0, v1, ground):
    """A figure looking out of an arch."""
    for grow, colour in ((0, INK), (-4, (150, 92, 92)), (-10, INK), (-13, ground)):
        half = wide / 2 + grow
        reg.area([(x - half, v0)] + [(x - half * math.cos(a), v1 - wide / 2 + half * math.sin(a)) for a in (math.pi * k / 20 for k in range(21))] + [(x + half, v0)], colour)
    half = wide / 2 - 13
    cover = reg.cut([(x - half, v0 + 1)] + [(x - half * math.cos(a), v1 - wide / 2 + half * math.sin(a)) for a in (math.pi * k / 20 for k in range(21))] + [(x + half, v0 + 1)])
    high = half * 2.15
    reg.stamp(picture, x, v0 + high * picture.height / picture.width / 2 - 3, high, cover)


def panel(made_up, people, things):
    """The control panel's overlay: the rules in a black box, arrows round the stick, a tab behind each button and three of the cast in their arches."""
    reg = Face(L, "panel", RED)
    for v0, v1, colour in ((2, 10, (30, 30, 33)), (10, 42, WHITE), (11, 20, ORANGE), (24, 30, ORANGE), (33, 38, ORANGE)):
        reg.box_(-300, 300, v0, v1, colour)
    reg.box_(-274, -143, 26, 194, INK)
    reg.stamp(logo(made_up, "musemyhm"), -208, 172, 84)
    for k in range(13):
        reg.box_(-262, (-156, -182, -168)[k % 3], 136 - 8.4 * k, 139.2 - 8.4 * k, ((210, 210, 206), (210, 210, 206), (236, 214, 70), (96, 140, 226))[k % 4])
    plate(reg, "MUSEUM MAYHEM", -78, 176, 112, 24, ink=RED, share=0.5)
    (x, v) = L.STICKS["p1"]
    for dx, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for grow, colour in ((2.5, INK), (0, WHITE)):
            tip, wing, tail = 38 + grow * 1.6, 9 + grow * 1.2, 23 - grow
            spots = [(tip, 0), (tip - 9 - grow * 0.6, wing), (tip - 9 - grow * 0.6, 4.5 + grow), (tail, 4.5 + grow), (tail, -4.5 - grow), (tip - 9 - grow * 0.6, -4.5 - grow), (tip - 9 - grow * 0.6, -wing)]
            reg.area([(x + a * dx - b * dv, v + a * dv + b * dx) for a, b in spots], colour)
    plate(reg, "CONTROLLER", -101, 54, 74, 15, "bahnschrift.ttf", ORANGE, rim=2.5, share=0.86)
    for (bx, bv), text, ground, half in zip(L.BUTTONS["start"] + L.BUTTONS["jump"], ("1 PLAYER", "2 PLAYER", "JUMP"), (WHITE, WHITE, ORANGE), (17.5, 17.5, 26)):
        for grow, colour in ((2.5, INK), (0, ground)):
            reg.area([(bx - half - grow, bv + 31 + grow), (bx + half + grow, bv + 31 + grow)] + [(bx + (17 + grow) * math.cos(a), bv - 4 + (21 + grow) * math.sin(a)) for a in (-math.pi * k / 12 for k in range(13))], colour)
        reg.text(text, "arialbd.ttf", 6.5 if half < 20 else 10.5, *reg.at(bx, bv + 24), INK)
    plate(reg, MAKER, 232, 172, 88, 20)
    for px, picture, ground in ((6, people[3], ORANGE), (117, things[1], MAROON), (228, people[2], ORANGE)):
        arch(reg, picture, px, 104, 41, 134, ground)
    worn(reg)
    return reg


def front():
    """The front under the apron: the black coin door with its two coin plates in bare metal, each with its slot, and the lock."""
    reg = Face(L, "front", C["front"])                                                                   # the launcher's light is colder on the front than on the side
    board(reg, C["front"], 0.03)
    reg.soft([(-320, 700), (320, 700), (320, 642), (-320, 642)], (30, 64, 92), 18.0, 0.85)               # the shade under the apron
    (x0, x1), (z0, z1) = L.DOOR["x"], L.DOOR["z"]
    reg.box_(x0 - 2, x1 + 2, z0 - 2, z1 + 2, (10, 10, 11))
    reg.box_(x0, x1, z0, z1, (48, 48, 53), r=3)
    reg.box_(x0 + 3, x1 - 3, z0 + 3, z1 - 3, (23, 23, 26), r=2)
    reg.box_(x1 - 32, x1 - 29.5, z0 + 6, z1 - 6, (12, 12, 13))
    for (x, z), (sx, sz) in zip(L.PLATES, L.SLOTS):
        reg.box_(x - 39, x + 39, z - 64, z + 64, (8, 8, 9), r=12)
        for k in range(16):
            reg.box_(x - 37, x + 37, z + 62 - 7.75 * (k + 1), z + 62 - 7.75 * k, tuple(round(c - 2.2 * abs(k - 4)) for c in (178, 180, 184)), r=11 if k in (0, 15) else 0)
        reg.box_(sx - 2.6, sx + 2.6, sz - 15, sz + 15, (16, 16, 18))
        reg.dot(x, z, 15, (116, 118, 124))
        reg.dot(x, z, 12, (22, 20, 30))
        reg.dot(x - 4, z + 4, 3.5, (150, 150, 170))
        reg.box_(x - 20, x + 20, z - 52, z - 28, (88, 90, 95), r=4)
        reg.box_(x - 17, x + 17, z - 49, z - 32, (14, 14, 15), r=3)
    return reg


def apron():
    """The blue board over the coin door: the slots of the speaker in a round, and the black badge beside them."""
    reg = Face(L, "apron", C["front"])
    board(reg, C["front"], 0.02)
    cx, cz, r = -165, 785, 54
    for k in range(9):
        x = cx - 48 + 12 * k
        half = math.sqrt(max(0.0, (r + 2) ** 2 - (x - cx) ** 2)) * 0.96
        reg.box_(x - 2.9, x + 2.9, cz - half, cz + half, (28, 44, 56), r=2.5)
    for grow, colour in ((3, WHITE), (0, INK)):
        reg.area([(-40 - grow, 762 + grow), (32 + grow, 762 + grow), (32 + grow, 716), (20, 706 - grow), (-28, 706 - grow), (-40 - grow, 716)], colour)
    for k, wide in enumerate((26, 22, 24)):
        reg.box_(-4 - wide, -4 + wide, 749 - 12 * k, 753 - 12 * k, (GOLD, WHITE, WHITE)[k])
    return reg


def card(people, things):
    """The black strip behind the control panel, with how to play on its left half."""
    reg = Face(L, "card", C["dark"])
    reg.box_(-284, 10, 6, 62, (150, 40, 44))
    reg.box_(-282, 8, 8, 60, (17, 17, 19))
    for k, picture in enumerate((people[0], people[1], things[3], things[2])):
        x = -258 + 72 * k
        reg.stamp(picture, x, 34, 38)
        for j in range(4):
            reg.box_(x + 22, x + (44, 38, 42, 32)[j], 47 - 8 * j, 50 - 8 * j, (186, 186, 182))
    return reg


def main(made_up, paintings, out):
    os.makedirs(out, exist_ok=True)
    people, things = (cast(os.path.join(paintings, f"mame_museum_{name}.png")) for name in ("cast", "guards"))
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["body"])
    for reg in (side(made_up, paintings), sign(made_up, people), panel(made_up, people, things), surround(people, things), front(), apron(), card(people, things)):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "mame_print.png"), optimize=True)
    GLASS.framed(Screens(paintings).frame(0)).save(os.path.join(out, "mame_still.png"), optimize=True)
    print(f"MAME: mame_print.png, mame_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
