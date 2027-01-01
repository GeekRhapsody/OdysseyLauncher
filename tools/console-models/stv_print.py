"""Draws the printing of the ST-V card, and its screen at rest, for stv.py. stv_layout.py has the sizes, the regions and the colours.

stv_print.png: the strips down the sides, the lit sign with the cabinet's name and its lamp, the green strip over it, the monitor's black front, the control
panel's overlay with the instruction space behind it, the doors, the back, and the swatches plain parts take their colour from. stv_still.png: the game's
title, the video's first frame.

SEGA's mark is public domain (sega_logo.svg); the cabinet's own name has no public domain file, so it's drawn from outlines measured on Sega's flyer, and its
two lines of small lettering are set in an ordinary typeface. The instructions were a game's own, so they are the made-up Kaleidrop's. Run it with the
system Python (Pillow, NumPy, SciPy, ImageMagick), after tools/made-up-games has made its library:

    python tools/console-models/stv_print.py artifacts/made-up-games artifacts/stv
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stv_layout as L  # noqa: E402
from arcade_kit_print import Face, font, sega, swatches  # noqa: E402
from candy_print import LINE, blend, box_points, doors, ink, wash  # noqa: E402
from stv_screens import GLASS, STONE, Screens  # noqa: E402

C = L.COLOURS
WHITE, BLACK, LIME, LAMP, MAGENTA = (250, 250, 248), (17, 17, 20), (126, 204, 60), (206, 232, 130), (240, 90, 160)
SILVER, SHADOW = (168, 170, 178), (38, 52, 30)


def letters(foot, left, shapes):
    """Outlines from the flyer's title, in capital heights: their feet on the line foot, from left."""
    return [[[((x - 52.5) / 78.5 + left, (foot - y) / 78.5) for x, y in part] for part in shape] for shape in shapes]


# The cabinet's name as its flyer writes it, its S and its T in one and its T and its Y nearly: each an outline and its holes, in the scan's own pixels
ASTRO = letters(182.0, 0.0, [
    [[(52.5, 182), (89.5, 108.8), (97, 103.5), (125.5, 103.5), (133, 108.8), (170.8, 182), (136.5, 182), (114, 140.5), (111, 138.2), (108.5, 140.2), (98, 161.8), (107, 161.8), (118, 182)]],
    [[(169, 161.8), (250, 161.8), (253.8, 157.5), (250, 153.2), (192.5, 153.2), (180, 150.5), (171.2, 143.8), (168.5, 136.2), (168.5, 121.2), (172.5, 111.2), (181, 105.5), (192.5, 103.5), (350, 103.5), (359.2, 124),
      (341.5, 124), (341.5, 182), (306.8, 182), (306.8, 124), (201, 124), (197, 128.5), (201, 133), (262.5, 133), (275, 137.5), (281, 147.5), (281, 165), (276, 175), (265, 180.5), (255, 182), (180, 182)]],
    [[(358.4, 103.5), (457, 103.5), (468, 106), (476.4, 112), (480.6, 118), (480.6, 135), (476.4, 143), (468, 150), (458, 153.6), (404, 153.6), (399.4, 155), (398, 159.4), (398, 182), (368.4, 182), (368.4, 153), (371, 143),
      (378, 136.4), (388, 133), (449, 133), (453, 128.6), (449, 124.4), (369.4, 124.4)], ],
    [[(440.4, 159), (474.6, 159), (481, 172), (489, 182), (451.4, 182)]],
    [[(494, 126), (497, 115), (506, 107), (520, 103.5), (586, 103.5), (600, 107), (609, 115), (612, 126), (612, 160), (609, 170.6), (600, 178.4), (586, 182), (520, 182), (506, 178.4), (497, 170.6), (494, 160)],
     [(523, 131), (525, 126), (530, 124), (576, 124), (581, 126), (583, 131), (583, 154.6), (581, 159.4), (576, 161.6), (530, 161.6), (525, 159.4), (523, 154.6)]]])
CITY = letters(288.2, 8.05, [
    [[(146.2, 209.5), (82.5, 209.5), (66, 212.5), (56, 220), (52.7, 231), (52.7, 267.5), (56, 278.7), (67.5, 286), (82.5, 288.2), (146.2, 288.2), (146.2, 268), (95, 268), (86, 265), (81.5, 258.8), (81.5, 240), (85, 232.5),
      (95, 229.2), (146.2, 229.2)]],
    [[(155, 209.5), (178.8, 209.5), (189.2, 230), (189.2, 288.2), (155, 288.2)]],
    [[(187.5, 209.5), (307.5, 210), (320, 215), (334.2, 233.8), (317, 256.5), (297.5, 232), (292.5, 230.2), (261.5, 230.2), (261.5, 288.2), (226.8, 288.2), (226.8, 230.2), (198, 230.2)]],
    [[(301.8, 288.2), (361, 210.4), (395.6, 210.4), (341, 283), (332.5, 288.2)]]])
NAME = ASTRO + CITY
LONG = 12.42                                   # the two words, in capital heights


def name(reg, x, v, size, fill, shadow=None, shapes=NAME, long=LONG):
    """The name on a level face, its middle at (x, v), its capitals size high."""
    if shadow:
        ink(reg, shapes, lambda a, b: (x + (a - long / 2 + 0.11) * size, v + (b - 0.61) * size), shadow)
    ink(reg, shapes, lambda a, b: (x + (a - long / 2) * size, v + (b - 0.5) * size), fill)


def side(which):
    """The strip down a side: the green stripe with the bars at its ends and the cabinet's name beside it, which runs up one side and down the other."""
    reg = Face(L, f"side_{which}", C["side"])
    way = 1 if which == "right" else -1

    def at(b, z):
        return way * (L.edge(z) + b), z
    wash(reg, [at(q, z) for z in np.linspace(612, 1240, 60) for q in (2.0,)] + [at(q, z) for z in np.linspace(1240, 612, 60) for q in (8.0,)], lambda x, v: np.broadcast_to(np.array((226.0, 227, 224)), x.shape + (3,)))
    fine = [at(*q) for q in L.STRIPE]
    reg.area([(x + way * 2.6, z - 2.2) for x, z in fine], SHADOW)
    reg.area(fine, LIME)
    for z0, z1, b in L.BARS:
        for dx, dz, colour in ((2.6, -2.2, SHADOW), (0.0, 0.0, LIME)):
            reg.area([(x + way * dx, z + dz) for x, z in (at(b, z0), at(b + 68, z0), at(b + 70, z1), at(b + 2, z1))], colour)
    for z in (1196.0, 1206.0, 1216.0):
        reg.area([at(22, z), at(78, z), at(78, z + 6.4), at(22, z + 6.4)], LIME)
        reg.area([at(66, z), at(78, z), at(78, z + 6.4), at(66, z + 6.4)], (70, 92, 52))
    (z0, z1), (head, foot) = L.WORD, L.LETTERS

    def place(a, b, off=0.0):
        """Along the name and up its letters, whose heads are towards the front: up the strip on the right side, down it on the left."""
        t = a / LONG
        z = z0 + (z1 - z0) * (t if way > 0 else 1 - t)
        return at(foot + (head - foot) * b + off, z - off)
    ink(reg, NAME, lambda a, b: place(a, b, 2.6), SHADOW)
    ink(reg, NAME, place, LIME)
    for k in range(5):                                                         # the small grey words over it: too small to read on any photograph
        reg.seam([at(50 + 6.4 * k, 962 + 3 * k), at(50 + 6.4 * k, 1062 - 2 * k)], (168, 169, 168), 2.2)
    return reg


def sign():
    """The lit sign: black, its light bar along its foot, and the cabinet's name under SEGA's between four bars of pink a side."""
    reg = Face(L, "sign", BLACK)
    for way in (-1, 1):                                                        # the speakers' grilles at either side
        grille = [(way * 152, 112), (way * 262, 112), (way * 276, 62), (way * 134, 62)]
        reg.area(grille, (38, 38, 42))
        reg.area([(x - way * 1.5 * (1 if abs(x) > 200 else -1), v - 1.6 * (1 if v > 90 else -1)) for x, v in grille], (24, 24, 27))
    wash(reg, [(-289, 14), (291, 13), (286, 40), (-285, 40)], lambda x, v: blend([(-290, (176, 218, 84)), (-120, LAMP), (120, LAMP), (290, (176, 218, 84))], x))
    frame = [(-142, 117), (142, 117), (118, 47), (-118, 47)]
    reg.area(frame, SILVER)
    reg.area([(-130, 119), (130, 119), (108, 52), (-108, 52)], BLACK)
    for way in (-1, 1):
        for k in range(4):
            x0, x1 = 127 - 10.5 * k, 105.5 - 8.5 * k
            reg.area([(way * x0, 117), (way * (x0 - 7.4), 117), (way * (x1 - 6.0), 52.5), (way * x1, 52.5)], (255, 150, 206))
    reg.area([(-79, 61), (79, 61), (77, 53), (-77, 53)], (255, 150, 206))
    mark = sega((70, 176, 250), (17, 17, 20))
    reg.stamp(mark, 0, 109, 42)
    name(reg, 0, 85, 13.4, (250, 240, 110))
    reg.text("AERO DYNAMIC SHAPE", "ariblk.ttf", 9.4, *reg.at(0, 68), (214, 236, 130))
    return reg


def spread(word, colour, shape):
    """A word in heavy capitals, drawn out sideways to shape times as wide as it's high."""
    img = Image.new("RGBA", (900, 200), colour + (0,))
    ImageDraw.Draw(img).text((450, 100), word, font=font("ariblk.ttf", 110), fill=colour + (255,), anchor="mm")
    img = img.crop(img.getbbox())
    return img.resize((round(100 * shape), 100), Image.LANCZOS)


def strip():
    """The green strip under the hood, lit from behind, brightest in its middle, and the words on it."""
    reg = Face(L, "strip", (150, 214, 60))

    def glow(x, v):
        far = np.hypot(x / 250.0, (v - 18) / 46.0)
        return blend([(0.0, (240, 246, 120)), (0.45, (206, 236, 92)), (0.9, (140, 212, 60)), (1.25, (96, 180, 48))], far)
    wash(reg, box_points(-286, 286, -1, 38.4), glow)
    for dx, dv, colour in ((1.2, -1.2, (150, 96, 90)), (0.0, 0.0, (250, 120, 160))):
        for word, x, wide in (("FLAT", -103, 72), ("SQUARE", 15, 122), ("29", 116, 36)):
            reg.stamp(spread(word, colour, wide / 12.5), x + dx, 16.5 + dv, wide)
    return reg


def front():
    """The monitor's black front, which fills its opening corner to corner: a soft light along its edges, and the rim of the tube's hole."""
    reg = Face(L, "front", C["white"])
    half, long = 313.0, L.LONG
    reg.box_(-half, half, 0, long, BLACK, r=7)
    inside = reg.cut(box_points(-half, half, 0, long))
    for points, tone, blur in ((box_points(-half, half, long - 62, long), (46, 47, 52), 20.0), (box_points(-half, half, 0, 30), (44, 45, 50), 14.0), (box_points(half - 11, half, 20, long - 20), (62, 63, 68), 5.0),
                               (box_points(-half, 11 - half, 20, long - 20), (62, 63, 68), 5.0)):
        before = reg.img.copy()
        reg.soft(points, tone, blur)
        reg.img.paste(before, (0, 0), inside.point(lambda a: 255 - a))
    (x, (s0, s1)) = L.OPENING["x"], L.OPENING["s"]
    reg.box_(-x - 9, x + 9, s0 - 9, s1 + 9, (44, 45, 50), r=5)
    reg.box_(-x - 3, x + 3, s0 - 3, s1 + 3, (10, 10, 12), r=4)
    return reg


def panel(made_up, screens):
    """The overlay: a silver sheet with a black panel for each player, green lines under his stick and buttons, and the plate with the STARTs in its middle."""
    reg = Face(L, "panel", C["white"])
    reg.area([(x * 1.007, v + (1.8 if v > 100 else -1.8)) for x, v in L.OVERLAY], LINE)
    wash(reg, L.OVERLAY, lambda x, v: blend([(30, (150, 152, 162)), (80, (176, 178, 188)), (170, (160, 162, 172))], v))
    for points in ([(-313, 161), (-50, 161), (-50, 132), (-64, 76), (-313, 76)], [(313, 161), (50, 161), (50, 132), (64, 76), (313, 76)]):
        reg.area(points, BLACK)
        way = -1 if points[0][0] < 0 else 1
        for k in range(5):
            reg.box_(*sorted((way * 313, way * (62 - 1.2 * k))), 78.0 + 5.0 * k, 79.9 + 5.0 * k, (74, 160, 62))
    for x in (-206, 92):
        reg.text("POWER CONTROL SYSTEM", "arialbd.ttf", 7.0, *reg.at(x, 60), (92, 94, 104), anchor="lm")
    for x in (-278, 66):
        reg.box_(x, x + 3, 134, 148, MAGENTA)
        for k, word in enumerate(("High-resolution graphics and", "stereo of the art sound", "double your playing enjoyment!")):
            reg.text(word, "arialbd.ttf", 4.6, *reg.at(x + 6, 145.5 - 5 * k), (186, 188, 194), anchor="lm")
    reg.area([(x * 1.06, v + (3 if v > 80 else -1)) for x, v in L.CENTRE], SILVER)
    reg.area(L.CENTRE, BLACK)
    reg.box_(-54, 54, 63.4, 65.4, (120, 206, 70))
    for k in range(5):
        for way in (-1, 1):
            reg.box_(*sorted((way * 34, way * (57 + 2 * k))), 59 - 5 * k, 61 - 5 * k, (190, 50, 110))
    reg.stamp(sega((70, 140, 250), BLACK), 0, 72, 22)
    name(reg, 0, 51, 9.0, (244, 232, 90), None, ASTRO, 7.13)
    for x, word in ((-20, "1 PLAY"), (20, "2 PLAY")):
        reg.text(word, "arialbd.ttf", 6.4, *reg.at(x, 80.5), (216, 218, 222))
    for way in (-1, 1):
        reg.area([(way * 40, 80.5), (way * 35, 83), (way * 35, 78)], MAGENTA)
    for x, v in L.SCREWS:
        reg.dot(x, v, 3.2, (200, 201, 204))
    instructions(reg, made_up, screens)
    x0, x1, v0, v1 = L.STICKER
    reg.box_(x0 - 1.5, x1 + 1.5, v0 - 1.5, v1 + 1.5, LINE, r=3)
    reg.box_(x0, x1, v0, v1, BLACK, r=2)
    for v in (v0 + 3.5, v1 - 5.5):
        reg.box_(x0, x1, v, v + 2.2, (110, 200, 70))
    reg.box_(x0 + 6, x0 + 29, v0 + 11, v1 - 10, WHITE, r=3)                    # a player in his seat at a cabinet
    reg.dot(x0 + 16, v1 - 16, 3.6, BLACK)
    reg.seam([(x0 + 15, v1 - 20), (x0 + 14, v0 + 20), (x0 + 22, v0 + 19), (x0 + 22, v0 + 12)], BLACK, 4.0)
    reg.seam([(x0 + 15, v1 - 23), (x0 + 24, v1 - 25)], BLACK, 2.6)
    reg.text("¥100", "ariblk.ttf", 15.0, *reg.at(x0 + 53, v0 + 29), (255, 80, 150))
    reg.text("INSERT COIN", "arialbd.ttf", 6.6, *reg.at(x0 + 53, v0 + 14), WHITE)
    return reg


def instructions(reg, made_up, screens):
    """The instruction space: between its two grey clips, the game's card, with its name, its stick and its buttons."""
    x0, x1, v0, v1 = L.CARD
    reg.box_(x0 - 2, x1 + 2, v0 - 3, v1 + 3, LINE, r=1)
    reg.box_(x0, x1, v0, v1, (88, 30, 140))
    for x in (x0, x1 - 12):
        reg.box_(x, x + 12, v0 - 2, v1 + 2, (150, 152, 158))
        reg.box_(x + 2, x + 8, v0, v1, (186, 188, 194))
    logo = Image.open(os.path.join(made_up, "library", "media", "snes", "logos", "Kaleidrop (Europe).png")).convert("RGBA")
    reg.stamp(logo.crop(logo.getbbox()), -222, (v0 + v1) / 2, 150)
    for k, (word, cells) in enumerate((("MOVE", ((-9, 0, 0), (9, 0, 0))), ("TURN", ((0, 9, 1), (0, -9, 2))), ("THREE IN A LINE!", ((-18, -8, 3), (0, 0, 3), (18, 8, 3))), ("BURY YOUR RIVAL", ((-18, 0, STONE), (0, 0, STONE), (18, 0, STONE))))):
        x = (-112, -46, 32, 124)[k]
        wide = (30, 30, 42, 44)[k]
        reg.box_(x - wide, x + wide, v0 + 5, v1 - 5, (250, 236, 250), r=4)
        for dx, dv, colour in cells:
            sprite = screens.jewels[colour]
            reg.stamp(sprite.resize((sprite.width * 8, sprite.height * 8), Image.NEAREST), x + dx, (v0 + v1) / 2 + 7 + dv, 17)
        reg.text(word, "ariblk.ttf", 7.4 if k < 2 else 7.0, *reg.at(x, v0 + 13), (150, 20, 110))


def back():
    """The back: the head's plate with its two vents, the cover with its two hand-holds and its louvres, and the door under it."""
    reg = Face(L, "back", (207, 208, 205))
    reg.box_(-392, 392, 1238, 1456, (216, 217, 214))
    for x in (-118, 118):
        for k in range(4):
            reg.box_(x - 44, x + 44, 1312 + 15 * k, 1319 + 15 * k, (158, 159, 157), r=2)
    reg.box_(-392, 392, 1236, 1240, LINE)
    for x in (-150, 150):
        reg.box_(x - 62, x + 62, 1010, 1112, LINE, r=4)
        reg.box_(x - 56, x + 56, 1016, 1106, (180, 181, 178), r=3)
        reg.box_(x - 56, x + 56, 1070, 1106, (150, 151, 149), r=3)
    for x in (-262, 262):
        for k in range(4):
            reg.box_(x - 36, x + 36, 740 + 46 * k, 752 + 46 * k, (160, 161, 159), r=4)
    reg.box_(-210, 210, 640, 930, LINE)
    reg.box_(-206, 206, 644, 926, (214, 215, 212))
    reg.box_(-230, 230, 70, 560, LINE)
    reg.box_(-226, 226, 74, 556, (200, 201, 198))
    return reg


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    screens = Screens(made_up)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["white"])
    under = Face(L, "doors", C["white"])
    doors(under, L, C["white"], (229, 230, 227))
    for reg in (side("right"), side("left"), panel(made_up, screens), sign(), strip(), front(), under, back()):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "stv_print.png"), optimize=True)
    GLASS.framed(screens.frame(0)).save(os.path.join(out, "stv_still.png"), optimize=True)
    print(f"ST-V: stv_print.png, stv_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
