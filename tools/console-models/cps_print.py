"""Draws the printing of the CPS card, and its screen at rest, for cps.py. cps_layout.py has the sizes, the regions and the colours.

cps_print.png: CAPCOM down the sides, the control panel's plate, the sign between the speakers, the plate with the lock and the coin return, the foot
plate's ribs, the chamfers and the back, the black round the tube, the maker's oval, and the swatches plain parts take their colour from.
cps_still.png: the game's title, the video's first frame.

CAPCOM's letters are public domain (capcom_logo.svg, Wikimedia Commons); the sign's own lettering is drawn from strokes measured on it. Run it with the
system Python (Pillow, NumPy, SciPy, ImageMagick), after tools/made-up-games has made its library and paintings.py the cps_kunai_* paintings:

    python tools/console-models/cps_print.py artifacts/made-up-games artifacts/console-paintings artifacts/cps
"""

import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps_layout as L  # noqa: E402
from arcade_kit_print import Face, swatches  # noqa: E402
from big_blue_print import capcom  # noqa: E402
from cps_screens import GLASS, Screens  # noqa: E402

C = L.COLOURS
YELLOW, BLUE, INK = (252, 208, 44), (16, 62, 148), (26, 26, 30)
CREAM, GREY, LOZENGE, BEIGE = (222, 221, 210), (146, 152, 162), (160, 163, 172), (196, 178, 140)
RED, GREEN, GOLD = (206, 42, 62), (34, 150, 84), (246, 196, 40)


def side():
    """A side: CAPCOM down it, the letters' tops to its right."""
    reg = Face(L, "side", C["box"])
    (y0, y1), (z0, z1) = L.LETTERS["y"], L.LETTERS["z"]
    word = capcom(YELLOW, BLUE, 900).transpose(Image.ROTATE_270)
    word = word.resize((round((y1 - y0) * reg.sx), round((z1 - z0) * reg.sy)), Image.LANCZOS)
    layer = reg.layer()
    layer.paste(word, tuple(round(v) for v in reg.px(y0, z1)))
    reg.over(layer)
    return reg


def panel():
    """The steel plate: a grey lozenge on cream, yellow marks round the sticks, 1P and 2P, and the maker's name in gold."""
    reg = Face(L, "panel", CREAM)
    reg.box_(-236, 222, 19, 112, LOZENGE, r=46)
    (x1, v1), (x2, v2) = L.BUTTONS["start"]
    reg.dot(x2, v2, 20, LOZENGE)
    for who in ("p1", "p2"):
        x, v = L.STICKS[who]
        for dx, dv in ((-26, 0), (26, 0), (0, -26), (0, 26)):
            reg.dot(x + dx, v + dv, 3.6, GOLD)
    for text, x, v in (("1", x1 - 20, v1 + 5), ("P", x1 - 20, v1 - 5), ("2", x2 + 20, v2 + 5), ("P", x2 + 20, v2 - 5)):
        reg.text(text, "ariblk.ttf", 9.0, *reg.at(x, v), (222, 222, 226))
    reg.stamp(capcom((214, 178, 40), None, 200), -213, 119.5, 38)
    reg.box_(-29, -1, 114.5, 122.5, (236, 236, 232), r=1)
    reg.text("100円投入口", "YuGothB.ttc", 4.6, *reg.at(-15, 118.5), INK)
    return reg


def strokes(reg, line, colour, width, edge=None):
    """A stroke of lettering through the points line, its ends round, with a darker edge."""
    for grow, paint in (((1.4, edge), (0.0, colour)) if edge else ((0.0, colour),)):
        reg.seam(line, paint, width + grow)
        for x, v in (line[0], line[-1]):
            reg.dot(x, v, (width + grow) / 2, paint)


def bow(x0, v0, x1, v1, out, n=10):
    """Points along a bow from one place to another, its middle out to the left of the way."""
    dx, dv = x1 - x0, v1 - v0
    far = math.hypot(dx, dv)
    return [(x0 + dx * k / n - dv / far * out * math.sin(math.pi * k / n), v0 + dv * k / n + dx / far * out * math.sin(math.pi * k / n)) for k in range(n + 1)]


def sign():
    """The sign: cream in grey round the two speakers, and the cabinet's name over its lens, with its coloured shapes about it."""
    reg = Face(L, "sign", GREY)
    z, s = L.SPEAKERS["z"], L.SPEAKERS
    for x in (-s["x"], s["x"]):
        reg.dot(x, z, 59, CREAM)
    reg.area([(x, z + way * (53 + 5 * (1 - (x / 96) ** 2))) for way in (1, -1) for x in range(-96 * way, 97 * way, 12 * way)], CREAM)
    for way, colour in ((1, RED), (-1, INK)):
        reg.area([(-59, z)] + [(x, z + way * 18 * (1 - (x / 59) ** 2)) for x in range(-55, 59, 5)] + [(57, z)], colour)
    for x, v, kind, colour in ((-55, 25, "dot", GREEN), (-33, 34, "kite", GOLD), (-3, 35, "box", GREEN), (24, 34, "dot", RED), (47, 26, "kite", GOLD),
                               (-57, -27, "wedge", GREEN), (-35, -31, "dot", GOLD), (-3, -35, "box", RED), (26, -32, "wedge", GREEN), (50, -25, "kite", RED)):
        v += z
        if kind == "dot":
            reg.dot(x, v, 6.2, colour)
        elif kind == "box":
            reg.box_(x - 6, x + 6, v - 6, v + 6, colour)
        elif kind == "kite":
            reg.area([(x - 7, v + 2), (x - 2, v - 7), (x + 7, v - 2), (x + 2, v + 7)], colour)
        else:
            reg.area([(x - 7, v + 5), (x + 7, v + 2), (x - 3, v - 7)], colour)
    edge = (110, 62, 20)
    for line in (bow(-34, z + 31, -35, z - 15, -10), [(-20, z + 31), (-19, z - 6)] + bow(-19, z - 6, -11, z - 6, -8) + [(-10, z + 31)], [(8, z + 31), (9, z - 15)], [(31, z + 31), (30, z - 15)],
                 [(1, z + 30), (16, z + 32)], [(31, z + 31), (39, z + 32)], [(31, z + 8), (37, z + 9)], [(30, z - 15), (38, z - 15)]):
        strokes(reg, line, GOLD, 3.6, edge)
    reg.text("CAPCOM·MINI", "arialbd.ttf", 6.0, *reg.at(-3, z + 45), INK)
    for k, letter in enumerate("KIDDY GAME-MACHINE"):
        x = -48 + 5.4 * k
        reg.text(letter, "arialbd.ttf", 6.6, *reg.at(x, z - 31 - 5 * (1 - (x / 52) ** 2)), INK)
    return reg


def plate():
    """The plate under the panel: the door's lock at its top, the coin return at its foot."""
    reg = Face(L, "plate", BEIGE)
    lock, back = L.RETURN["lock"], L.RETURN["at"]
    for v in (lock, back):
        reg.dot(0, v, 22.5, (150, 134, 102))
        reg.dot(0, v, 21.2, (204, 187, 150))
        for x in (-22, 22):
            reg.dot(x, v, 4.2, (88, 80, 64))
    reg.dot(0, lock, 5, (96, 88, 72))
    strokes(reg, [(0, lock), (14, lock - 9)], (88, 80, 64), 4.0)
    reg.box_(-14.5, 14.5, back - 14.5, back + 14.5, (66, 62, 54))
    reg.box_(-12.5, 12.5, back - 12.5, back + 12.5, (14, 14, 15))
    return reg


def tread():
    """The foot plate's ribbed rubber."""
    reg = Face(L, "tread", C["tread"])
    for k in range(19):
        reg.box_(-243, 243, 3 + 6 * k - 1.3, 3 + 6 * k + 1.3, (98, 101, 106))
    return reg


def vent(reg, x, z, r=44):
    """A round of little holes in the steel."""
    dark = tuple(round(v * 0.62) for v in C["box"])
    n = int(r / 6)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            if math.hypot(i + 0.5 * (j % 2), j * 0.87) * 6 < r:
                reg.dot(x + 6 * (i + 0.5 * (j % 2)), z + 5.2 * j, 1.7, dark)


def chamfer():
    """A chamfer behind: its access panel, its handle and its vent."""
    reg = Face(L, "cham", C["box"])
    line = tuple(round(v * 0.68) for v in C["box"])
    reg.seam([(12, 718), (12, 1122), (196, 1122)], line, 3.0)
    reg.seam([(12, 718), (196, 718)], line, 3.0)
    for v in (750, 1086):
        reg.dot(22, v, 5, INK)
    reg.box_(50, 152, 596, 646, INK, r=4)
    reg.box_(54, 148, 600, 626, (44, 44, 48), r=3)
    vent(reg, 104, 440, 48)
    return reg


def rear():
    """The back: two vents, the label, and the steel round the mains."""
    reg = Face(L, "rear", C["box"])
    line = tuple(round(v * 0.68) for v in C["box"])
    reg.seam([(-110, 1122), (110, 1122)], line, 3.0)
    for x in (-62, 62):
        reg.dot(x, 1112, 4.5, INK)
    vent(reg, 0, 1030)
    vent(reg, 0, 440)
    reg.box_(-52, 52, 905, 940, (232, 168, 172))
    reg.text("キケン 高電圧", "YuGothB.ttc", 11.0, *reg.at(0, 922), (190, 40, 50))
    reg.box_(-80, 80, 60, 130, C["steel"], r=4)
    return reg


def bezel():
    """The black plate the tube looks out of: a soft light across its top and the tube's own edge."""
    reg = Face(L, "bezel", C["well"])
    (wide, high), v = L.SCREEN["tube"], L.SCREEN["s"]
    reg.soft([(-250, 380), (250, 380), (250, 469), (-250, 469)], (28, 28, 32), 14.0)
    reg.box_(-wide / 2 - 9, wide / 2 + 9, v - high / 2 - 9, v + high / 2 + 9, (34, 34, 38), r=22)
    reg.box_(-wide / 2 - 4, wide / 2 + 4, v - high / 2 - 4, v + high / 2 + 4, (8, 8, 9), r=18)
    return reg


def badge():
    reg = Face(L, "badge", INK)
    reg.stamp(capcom((214, 190, 90), None, 200), 0, 0, 46)
    return reg


def main(made_up, paintings, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["white"])
    for reg in (side(), panel(), sign(), plate(), tread(), chamfer(), rear(), bezel(), badge()):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "cps_print.png"), optimize=True)
    GLASS.framed(Screens(made_up, paintings).frame(0)).save(os.path.join(out, "cps_still.png"), optimize=True)
    print(f"CPS: cps_print.png, cps_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
