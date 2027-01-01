"""Draws the printing of the Atomiswave card, and its screen at rest, for atomiswave.py. atomiswave_layout.py has the sizes, the regions and the colours.

atomiswave_print.png: the sides with their stripe and flames, the front round the black glass with its speakers, the lit sign, the control panel's overlay
with its instruction strip, the card reader, the doors, the back, and the swatches plain parts take their colour from. atomiswave_still.png: the game's
title, the video's first frame.

The cabinet's own name is drawn from outlines measured on its side, its mark on its sign and the maker's name on its front: none of them has a public domain
file. The instructions were a game's own, so they are the made-up Scrapheap Commandos'. Run it with the system Python (Pillow, NumPy, SciPy), after
tools/made-up-games has made its library and paintings.py the atomiswave_scrap_* paintings:

    python tools/console-models/atomiswave_print.py artifacts/made-up-games artifacts/console-paintings artifacts/atomiswave
"""

import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atomiswave_layout as L  # noqa: E402
from arcade_kit_print import Face, swatches  # noqa: E402
from atomiswave_screens import CHEER, CROUCH, GLASS, LEAP, LEVEL, THROW, Screens  # noqa: E402
from big_blue_print import logo  # noqa: E402
from candy_print import LINE, blend, box_points, doors, ink, wash  # noqa: E402

C = L.COLOURS
WHITE, INK, GREEN = (250, 250, 248), (22, 22, 24), (16, 140, 62)

# The cabinet's name as its side writes it, each letter an outline and its holes: (along, up) in mm, from where the stripe bends. It leans forward and its feet
# are at -61
NAME = [
    ([(63, -63), (73.6, -15.6), (108, -15.6), (110, -19), (114, -62.5), (98, -62.5), (97, -51.2), (81, -51.2), (78, -63)], [(83, -45), (88.6, -21.6), (93.6, -21.4), (96.2, -45)]),
    ([(113.4, -15.4), (165, -14.8), (163.6, -21), (147.6, -21.4), (137.6, -62), (125, -62), (122.4, -59), (131.6, -21.4), (115, -21.4)],),
    ([(169, -15), (208, -14.6), (211.4, -18), (201, -61.6), (161.6, -62), (159, -59)], [(184, -21), (195, -21), (186.4, -55.4), (175, -55.4)]),
    ([(220, -14.6), (279, -14.4), (282, -18), (271.4, -61.4), (255.6, -61.4), (265.6, -20.6), (258, -20.6), (248, -61.4), (232, -61.4), (242, -20.6), (234.4, -20.6), (224, -61.4), (208.4, -61.4)],),
    ([(291, -14.4), (307, -13.8), (296, -61), (282.4, -61.4), (280.4, -58.5)],),
    ([(315.4, -13.8), (356.4, -13.6), (354.6, -19.8), (329.4, -20.2), (326.6, -31.4), (349.6, -31.4), (352, -35.2), (345.6, -60.8), (302.6, -61.2), (304.4, -55.2), (332, -54.8), (336, -38), (312.4, -37.8),
      (309.6, -34.2)],),
    ([(365.6, -13.8), (381.4, -13.8), (371.4, -54.6), (378, -54.6), (388.4, -13.8), (404.6, -13.8), (394.6, -54.6), (402, -54.6), (412.2, -13.8), (428, -13.8), (416, -60.8), (356.6, -60.8), (354.4, -57.2)],),
    ([(423.4, -60.8), (434.4, -13.7), (468, -13.7), (470.5, -17), (474.4, -60.6), (458.4, -60.6), (457.4, -49.2), (441.6, -49.2), (438.8, -60.8)], [(443.4, -43), (449.2, -19.7), (454.2, -19.5), (456.6, -43)]),
    ([(477, -13.8), (493, -13.8), (497.4, -54.2), (502.4, -54.2), (513, -13.8), (528.6, -13.8), (516.6, -60.2), (483.6, -60.2), (481.4, -57.2)],),
    ([(536.4, -13.4), (577.4, -13.2), (575.8, -19.4), (550.6, -19.6), (547.6, -30.6), (570.4, -30.6), (568.8, -36.8), (546, -37), (541.2, -54.2), (568.4, -54.2), (566.8, -60.2), (528, -60.2), (525.4, -57.2)],)]
NAME_LONG = 578.0 - 63.0
# The mark before the name on the sign, in strokes: (across, up) in mm from the sign's middle and foot
MARK = [("amber", [(-121.7, 8.5), (-114.2, 8.5), (-109.5, 28), (-113.6, 39)]), ("amber", [(-104.5, 14.5), (-97.5, 14.5), (-94.5, 26), (-100.8, 36.8), (-106.5, 27)]), ("amber", [(-91, 34.2), (-83, 34.2), (-88, 18), (-93, 24)]),
        ("mint", [(-113.6, 39), (-105.5, 33.5), (-99.2, 14.3), (-108, 14.3)]), ("mint", [(-100.8, 36.8), (-91, 34.2), (-88.3, 18), (-96.7, 18)])]
# The maker's name on the front, in strokes 3.7 mm thick: (across, up) in mm from its first letter's foot
M = [[(0, 1.6), (3, 13.6)], [(2.6, 11.2), (6, 14), (8.6, 12.6), (6, 1.6)], [(8.4, 11.2), (12, 14), (14.6, 12.6), (12, 1.6)]]
SAMMY = [[(13.4, 15.6), (11, 19.2), (6, 19.4), (3.6, 16.6), (4.2, 12.8), (10, 8.8), (11, 5.2), (8.6, 1.9), (3.4, 1.7), (0.6, 4.8)], [(17.6, 11.4), (20.6, 13.9), (24.8, 13.2), (24.6, 9), (22.8, 1.6)],
         [(24.2, 8.4), (18.2, 7.4), (16.2, 4.2), (17.8, 1.8), (20.8, 2.1), (23.2, 4.4)]] + [[(x + dx, v) for x, v in line] for dx in (28.4, 46.8) for line in M] + [
    [(65.6, 13.8), (67.8, 2.4)], [(75.4, 13.8), (68.4, -2.6), (64.8, -4.8), (62, -4.4)]]


def written(x, v, size):
    """Puts the name on a level face: its middle at (x, v), size the share of the side's."""
    return lambda a, b: (x + (a - 63.0 - NAME_LONG / 2) * size, v + (b + 37.5) * size)


def sammy(reg, x, v, size, ground=None):
    """The maker's green ball and name, its first letter's foot at (x, v); ground: what the ball's curl is cut in."""
    reg.dot(x - 14.0 * size, v + 9.0 * size, 10.6 * size, GREEN)
    reg.seam([(x + (-14.0 + a) * size, v + (9.0 + b) * size) for a, b in ((-10, 2.4), (-5.4, 0.8), (-1.6, 3.4), (0.4, 9.8))], ground or WHITE, 2.6 * size)
    reg.dot(x - 17.6 * size, v + 14.0 * size, 2.8 * size, (150, 206, 90))
    for line in SAMMY:
        points = [(x + a * size, v + b * size) for a, b in line]
        reg.seam(points, INK, 3.7 * size)
        for q in points:
            reg.dot(*q, 1.85 * size, INK)


def blocks(x, v, seed, size):
    """The sides' and the panel's pattern: squares of cloth, some fine and some plain, as an array of -1 to 1."""
    rng = np.random.default_rng(seed)
    table = rng.random((40, 40)) * 2 - 1
    i, j = (np.floor(a / size).astype(int) % 40 for a in (x, v))
    return table[i, j]


def side(name):
    """A side: the stripe with the cabinet's name, black to green to yellow, over the flames; the same on both, but that the name runs up one and down the other."""
    reg = Face(L, f"side_{name}", C["side"])
    way = 1 if name == "right" else -1
    (y0, z0), (y1, z1) = L.ART
    long = math.hypot(y1 - y0, z1 - z0)
    dy, dz = (y1 - y0) / long, (z1 - z0) / long

    def along_(x, v):
        """How far up the stripe a place is, and how far back across it."""
        y = way * x
        return (y - y0) * dy + (v - z0) * dz, (y - y0) * dz - (v - z0) * dy

    def stripe(x, v):
        u, b = along_(x, v)
        green = blend([(-60, (24, 25, 26)), (230, (26, 28, 30)), (360, (28, 62, 50)), (480, (20, 108, 66)), (600, (38, 146, 62)), (690, (116, 178, 52)), (780, (190, 206, 44)), (830, (206, 212, 52))], u)
        cloth = blocks(u - 0.5 * b, b + 0.4 * u, 5, 34.0)[..., None] * np.interp(u, [480, 620, 760], [0, 20, 34])[..., None]
        return green + cloth * np.array((1.0, 0.7, -0.4))

    rng, size = np.random.default_rng(4), reg.img.size
    streaks = sum(np.asarray(Image.fromarray((rng.random((n, 3 * n)) * 255).astype("uint8")).resize((size[0], size[1]), Image.BICUBIC), float) * w for n, w in ((12, 0.6), (26, 0.4)))
    fire = np.clip(streaks / 255, 0, 1)                                        # tongues of flame, taller than they are wide

    def flames(x, v):
        y = way * x
        heat = blend([(52, (226, 200, 16)), (150, (222, 176, 16)), (260, (216, 142, 16)), (330, (196, 108, 20)), (385, (150, 72, 24)), (425, (40, 30, 28)), (450, (25, 25, 26)), (575, (24, 24, 26))], v)
        cloth = blocks(y, v * 0.30, 11, 30.0)[..., None] * np.interp(v, [60, 200, 380, 430], [10, 18, 22, 0])[..., None]
        tongue = cloth + (fire - 0.5)[..., None] * np.interp(v, [60, 180, 380, 440], [40, 110, 130, 0])[..., None]
        return heat + tongue * np.array((0.6, 1.0, 0.1))
    wash(reg, [(way * y, z) for y, z in L.STRIPE], stripe)
    wash(reg, [(way * y, z) for y, z in L.FLAMES], flames)
    reg.seam([(way * 413.0, 576.0), (way * 533.0, 576.0)], (150, 151, 150), 1.6)
    start = L.WORD[name]

    def place(a, b):
        u = a - 63.0 + start
        if name == "left":                                                     # from the top of the stripe down
            return -(y1 - u * dy - b * dz), z1 - u * dz + b * dy
        return y0 + u * dy - b * dz, z0 + u * dz + b * dy
    ink(reg, NAME, place, (236, 237, 234))
    reg.seam([(way * 403.5, 60.0), (way * 403.5, 588.0), (way * 843.0, 1343.0)], LINE, 2.4)                # where the moulded front meets the side
    return reg


def front():
    """The front from the panel to the hood: the black glass with the rim of the tube's hole, the speakers and the maker's name."""
    reg = Face(L, "front", C["white"])
    half, long = 309.0, L.LONG
    arch = [(half * (1 - 2 * k / 16), long + 9.0 * (1 - (1 - 2 * k / 16) ** 2)) for k in range(17)]
    r = 26.0
    turn = [(half - r + r * math.sin(a), r - r * math.cos(a)) for a in (math.radians(15 * k) for k in range(7))]
    glass = turn + [(half, long - r)] + [(half - r + r * math.cos(a), long - r + r * math.sin(a)) for a in (math.radians(18 * k) for k in range(1, 5))] + [q for q in arch if abs(q[0]) < half - r]
    glass += [(-x, s) for x, s in reversed([q for q in glass if q[0] > half - r - 1.0])]
    reg.area(glass, (18, 18, 21))
    cover = reg.cut(glass)
    for points, tone, blur in (([(-half, 556), (half, 556), (half, 640), (-half, 640)], (44, 45, 50), 20.0), ([(-half, 0), (half, 0), (half, 34), (-half, 34)], (42, 43, 48), 14.0),
                               ([(half - 12, 30), (half, 30), (half, 590), (half - 12, 590)], (60, 61, 66), 5.0), ([(-half, 30), (12 - half, 30), (12 - half, 590), (-half, 590)], (60, 61, 66), 5.0)):
        before = reg.img.copy()
        reg.soft(points, tone, blur)
        reg.img.paste(before, (0, 0), cover.point(lambda a: 255 - a))
    (x, (s0, s1)) = L.OPENING["x"], L.OPENING["s"]
    reg.box_(-x - 8, x + 8, s0 - 8, s1 + 8, (34, 35, 39), r=12)
    reg.box_(-x - 4, x + 4, s0 - 4, s1 + 4, (10, 10, 12), r=9)
    for way in (-1, 1):                                                       # the speakers behind their punched plates
        plate = [(way * a, b) for a, b in ((142, 628), (138, 654), (137, 680), (141, 704), (279, 704), (284, 680), (284, 654), (281, 628))]
        reg.area([(a + way * (2.4 if abs(a) > 200 else -2.4), b + (2.4 if b > 666 else -2.4)) for a, b in plate], (158, 159, 158))
        reg.area(plate, (190, 191, 188))
    sammy(reg, -42.0, 649.0, 0.96)
    return reg


def sign():
    """The lit sign: green to white to orange, the mark and the name on it."""
    reg = Face(L, "sign", (236, 240, 200))
    shade = [(-312, (36, 84, 30)), (-296, (70, 140, 48)), (-262, (118, 176, 74)), (-222, (158, 204, 100)), (-176, (214, 232, 160)), (-130, (240, 246, 200)), (0, (250, 252, 228)), (132, (242, 247, 200)), (148, (240, 238, 160)),
             (160, (238, 226, 96)), (212, (240, 206, 84)), (256, (232, 176, 58)), (288, (216, 128, 40)), (312, (160, 70, 20))]

    def glow(x, v):
        cloth = blocks(x + 0.4 * v, v * 1.6, 21, 30.0)[..., None] * np.interp(np.abs(x), [150, 190, 300], [0, 14, 18])[..., None]
        return blend(shade, x) * (1 - 0.10 * np.abs(v / 30 - 1)[..., None] ** 3) + cloth
    wash(reg, box_points(-312, 312, -5.6, 65.6), glow)
    for colour, points in MARK:
        reg.area(points, dict(amber=(226, 144, 56), mint=(70, 178, 118))[colour])
    ink(reg, NAME, written(17.0, 26.0, 0.379), (48, 50, 36))
    reg.text("™", "arialbd.ttf", 9.0, *reg.at(121, 20), (120, 124, 96))
    return reg


def panel(made_up, screens):
    """The overlay, green through black to orange and yellow, with START, the maker's name and the cabinet's; the instruction strip and the coin's sticker."""
    reg = Face(L, "panel", C["white"])
    tone = [(-340, (0, 142, 62)), (-290, (10, 146, 58)), (-230, (18, 136, 52)), (-170, (10, 104, 48)), (-120, (4, 52, 30)), (-84, (16, 16, 18)), (30, (20, 16, 16)), (70, (70, 26, 16)), (110, (126, 42, 20)), (150, (196, 92, 24)),
            (200, (222, 142, 30)), (260, (226, 170, 26)), (310, (230, 204, 20)), (340, (232, 210, 24))]

    def cloth(x, v):
        ways = np.interp(np.abs(x + 20), [60, 120, 200, 330], [0, 14, 26, 12])[..., None]
        return blend(tone, x) + blocks(x + 0.35 * v, v * 0.5, 8, 38.0)[..., None] * ways * np.array((1.0, 0.9, 0.1))
    reg.area([(x * 1.008, v + (1.6 if v > 100 else -1.6)) for x, v in L.OVERLAY], LINE)
    wash(reg, L.OVERLAY, cloth)
    for x0, x1, v0, v1 in ((-282, -68, 131, 152), (-240, -62, 56, 72)):           # the white bars, each fading out to the right
        under = np.asarray(reg.img.convert("RGB"), float)

        def faded(x, v, x0=x0, x1=x1, under=under):
            t = np.clip(1.25 - 1.25 * (x - x0) / (x1 - x0), 0, 1)[..., None] * np.clip((x - x0) / 14, 0, 1)[..., None]
            return under * (1 - t) + 246.0 * t
        wash(reg, box_points(x0, x1, v0, v1), faded)
    reg.text("START", "arialbi.ttf", 12.5, *reg.at(-256, 140), INK)
    sammy(reg, -166.0, 134.6, 0.66)
    for colour, points in MARK:
        reg.area([(x * 0.62 - 120, 54.5 + v * 0.42) for x, v in points], dict(amber=(214, 112, 46), mint=(32, 140, 84))[colour])
    ink(reg, NAME, written(-136.0, 64.0, 0.155), INK)
    for x, v in L.SCREWS:
        reg.dot(x, v, 3.4, (150, 152, 154))
    instructions(reg, made_up, screens)
    x0, x1, v0, v1 = L.STICKER
    reg.box_(x0, x1, v0, v1, (244, 150, 34), r=3)
    reg.box_(x0, x1, v0, v0 + 18, (246, 200, 28), r=3)
    reg.box_(x0, x1, 207, 254, INK)
    reg.box_(x0, x1, 207, 225, WHITE)
    reg.text("100", "ariblk.ttf", 19.0, *reg.at(x0 + 25, 240), WHITE)
    reg.text("yen", "arialbd.ttf", 11.0, *reg.at(x1 - 13, 236), WHITE)
    reg.text("INSERT COIN", "arialbd.ttf", 9.4, *reg.at((x0 + x1) / 2, 216), INK)
    return reg


def instructions(reg, made_up, screens):
    """The strip under its clear cover: the game's name, its stick and its buttons, and what each does."""
    x0, x1, v0, v1 = L.STRIP
    reg.box_(x0 - 2, x1 + 2, v0 - 2, v1 + 2, LINE, r=2)
    reg.box_(x0, x1, v0, v1, (224, 190, 120))
    reg.box_(x0, -168, v0, v1, (58, 40, 26))
    reg.stamp(logo(made_up, "scrapcmd"), (x0 - 168) / 2, (v0 + v1) / 2, 142)
    for k, (word, pose) in enumerate((("RUN", LEVEL), ("FIRE", CROUCH), ("LEAP", LEAP), ("BOMB", THROW), ("HOORAY!", CHEER))):
        x = -128 + 76 * k
        reg.box_(x - 34, x + 34, v0 + 5, v1 - 5, (250, 236, 206), r=3)
        sprite = screens.hero[pose][0]
        high = 52.0 * sprite.height / 130.0
        reg.stamp(sprite, x + 5, v0 + 20 + high / 2, high * sprite.width / sprite.height)
        reg.box_(x - 34, x + 34, v0 + 5, v0 + 18, (150, 44, 20), r=3)
        if 0 < k < 4:
            reg.dot(x - 25, v1 - 15, 6.4, INK)
            reg.dot(x - 25, v1 - 15, 5.2, C["green"])
        reg.text(word, "ariblk.ttf", 9.0, *reg.at(x, v0 + 11.5), (255, 240, 200))


def reader():
    """The card reader's top: the notch for a thumb on its slot's side, its arrows and its words."""
    reg = Face(L, "reader", C["zinc"])
    (x0, x1), (v0, v1) = L.READER["x"], L.READER["v"]
    reg.soft([(x0 - 6, v1 - 24), (x1 + 6, v1 - 24), (x1 + 6, v1 + 4), (x0 - 6, v1 + 4)], (186, 187, 188), 8.0)
    reg.soft([(x0 - 6, v0 - 6), (x1 + 6, v0 - 6), (x1 + 6, v0 + 10), (x0 - 6, v0 + 10)], (120, 121, 123), 8.0)
    reg.dot(x0 - 4, 114, 22, (104, 105, 108))
    reg.dot(x0 - 6, 113, 20, (190, 191, 193))
    for k in (0, 1):
        reg.seam([(x0 + 34 + 11 * k, 130), (x0 + 42 + 11 * k, 116), (x0 + 34 + 11 * k, 102)], (96, 97, 100), 3.2)
    for v in (v0 + 11, v1 - 11):
        reg.text("INSERT CARD", "arialbd.ttf", 9.0, *reg.at(x0 + 50, v), (92, 93, 96))
    return reg


def back():
    """The back: the hood's hinge, the two handles, the ledge, the door with its plate and the makers' labels."""
    reg = Face(L, "back", (206, 207, 203))
    reg.box_(-380, 380, 1296, 1420, (222, 223, 219))
    reg.box_(-210, 210, 1324, 1330, (150, 151, 150))
    reg.box_(-380, 380, 872, 990, (216, 217, 213))
    for x in (-184, 184):
        reg.box_(x - 52, x + 52, 1090, 1134, LINE, r=3)
        reg.box_(x - 47, x + 47, 1095, 1129, (176, 177, 174), r=2)
    reg.box_(-202, 202, 128, 876, LINE)
    reg.box_(-199, 199, 130, 790, (196, 197, 195))
    reg.box_(-199, 199, 793, 874, C["white"])
    reg.box_(-42, 42, 800, 850, (240, 226, 190))
    reg.box_(-42, 42, 838, 850, (240, 150, 40))
    reg.area([(-34, 806), (-12, 806), (-23, 828)], (240, 200, 30))
    reg.box_(-40, 40, 176, 262, C["white"], r=2)
    reg.box_(-24, 22, 134, 164, (52, 50, 46))
    reg.box_(-36, 36, 266, 290, (150, 152, 158))
    reg.dot(-268, 906, 30, (110, 52, 44))
    reg.box_(-286, -250, 888, 912, WHITE)
    reg.area([(-290, 912), (-246, 912), (-256, 926), (-280, 926)], WHITE)
    reg.box_(-294, -244, 800, 834, (170, 168, 160))
    reg.text("約110Kg", "msgothic.ttc", 13.0, *reg.at(-269, 815), INK)
    return reg


def main(made_up, paintings, out):
    os.makedirs(out, exist_ok=True)
    screens = Screens(made_up, paintings)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["white"])
    under = Face(L, "doors", C["white"])
    doors(under, L, C["white"], (228, 229, 225))
    for reg in (side("right"), side("left"), panel(made_up, screens), sign(), front(), under, back(), reader()):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "atomiswave_print.png"), optimize=True)
    GLASS.framed(screens.frame(0)).save(os.path.join(out, "atomiswave_still.png"), optimize=True)
    print(f"Atomiswave: atomiswave_print.png, atomiswave_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
