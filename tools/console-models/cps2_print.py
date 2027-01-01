"""Draws the printing of the CPS-2 card, and its screen at rest, for cps2.py. cps2_layout.py has the sizes, the regions and the colours.

cps2_print.png: the sign, the control panel's overlay, the speakers, the screen's black surround, the front with its coin door, the red band across
the sides and the swatches plain parts take their colour from. cps2_still.png: the game's title, the video's first frame.

Super Street Fighter II's artwork is Capcom's, so a made-up game's takes its places in its own manner and colours: Concrete Knuckles' painting on the
sign, and on the control panel, where that game had an orange and blue map of the world with its fighters about it, the streets of this one's harbour
town with its brawlers. CAPCOM's letters and QSound's mark are public domain (Wikimedia Commons). Run it with the system Python (Pillow, NumPy, SciPy,
ImageMagick), after tools/made-up-games has made its library and paintings.py the cps2_conk_* paintings:

    python tools/console-models/cps2_print.py artifacts/made-up-games artifacts/console-paintings artifacts/cps2
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps2_layout as L  # noqa: E402
from arcade_kit_print import Face, swatches  # noqa: E402
from big_blue_print import INK, RED, capcom, coin_door, drawn, logo, plate, side  # noqa: E402
from cps2_screens import GLASS, Screens  # noqa: E402

C = L.COLOURS
WHITE, WATER, LAND, STREET = (246, 246, 244), (64, 84, 184), (240, 142, 34), (196, 210, 246)


def sign(made_up):
    """The sign, lit from behind: the game's painting, its name across the foot, and the maker's in the corner."""
    reg = Face(L, "sign", (10, 8, 20))
    w, h = reg.img.size
    art = Image.open(os.path.join(made_up, "paintings", "concrete-knuckles", "keyart.png")).convert("RGB")
    high = round(art.width * h / w)
    art = art.crop((0, 150, art.width, 150 + high)).resize((w, h), Image.LANCZOS)
    art = ImageEnhance.Color(ImageEnhance.Brightness(art).enhance(1.45)).enhance(1.15)                  # lit from behind
    shade = np.ones((h, 1, 1))
    shade[round(h * 0.52):, 0, 0] = np.linspace(1.0, 0.30, h - round(h * 0.52))                         # darker at its foot, for the name
    reg.img.paste(Image.fromarray((np.asarray(art, float) * shade).clip(0, 255).astype("uint8")), (0, 0))
    reg.stamp(logo(made_up, "conknuck"), 0, 84, 372)
    reg.stamp(capcom(), 284, 24, 84)
    return reg


def town(reg):
    """The town's map: orange land in blue water, cut by its streets, with pale lines of latitude over both."""
    w, h = reg.img.size
    rng = np.random.default_rng(21)
    field = np.zeros((h, w))
    for k, rows in enumerate((3, 6, 12, 26)):
        grid = Image.fromarray((rng.random((rows + 1, round(rows * w / h) + 1)) * 255).astype("uint8"))
        field += np.asarray(grid.resize((w, h), Image.BICUBIC), float) / 255 / 1.7 ** k
    land = field > np.quantile(field, 0.56)
    streets = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(streets)
    for lean, gap, wide in ((14, 27, 2.4), (-76, 41, 2.4), (14, 108, 5.0), (-76, 123, 5.0)):
        a = math.radians(lean)
        dx, dy = math.cos(a), math.sin(a)
        for k in range(-40, 41):
            cx, cy = w / 2 - dy * gap * k * reg.sx, h / 2 + dx * gap * k * reg.sy
            d.line([cx - dx * 3000, cy - dy * 3000, cx + dx * 3000, cy + dy * 3000], fill=255, width=round(wide * reg.sx))
    rgb = np.where(land[..., None], np.array(LAND, float), np.array(WATER, float))
    cut = (np.asarray(streets, float) / 255)[..., None] * land[..., None]
    rgb = rgb * (1 - cut) + np.array((92, 96, 176), float) * cut
    img = Image.fromarray(rgb.astype("uint8"))
    lines = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(lines)
    for k in range(-4, 5):                                                    # the meridians bow out from the middle
        d.line([(w / 2 + k * 96 * reg.sx * (0.78 + 0.22 * math.sin(math.pi * t / 20)), h * t / 20) for t in range(21)], fill=150, width=round(1.4 * reg.sx), joint="curve")
    for k in range(6):
        d.line([0, h * (k + 0.5) / 6, w, h * (k + 0.5) / 6], fill=110, width=round(1.4 * reg.sx))
    img.paste(STREET, (0, 0), lines.filter(ImageFilter.GaussianBlur(0.6)))
    reg.img.paste(img, (0, 0))
    reg.draw = ImageDraw.Draw(reg.img)


def panel(screens):
    """The control panel: the map, a black round under each stick, PUNCH and KICK over and under the buttons in black and yellow, and the brawlers."""
    reg = Face(L, "panel", WATER)
    town(reg)
    heads = [(sheet[0], band) for sheet, band in ((screens.cass, (250, 226, 120)), (screens.thug, (210, 190, 250)), (screens.boss, (250, 190, 150)))]
    for n, (x, v) in enumerate(((-348, 318), (-300, 60), (-72, 318), (-110, 62), (52, 262), (20, 340), (158, 62), (292, 318), (330, 236), (276, 60), (-20, 205), (-366, 226))):
        (img, middle, _), ground = heads[n % 3]
        side = 36 if n % 3 < 2 else 48
        head = img.crop((round(middle) - side // 2 + (4 if n % 3 == 0 else -6), 0, round(middle) + side // 2 + (4 if n % 3 == 0 else -6), round(side * 0.62)))
        shape = [(x + 31 * math.cos(math.radians(a)), v + 17 * math.sin(math.radians(a))) for a in range(0, 360, 10)]
        reg.area([(x + (px - x) * 1.07, v + (pv - v) * 1.12) for px, pv in shape], INK)
        reg.area(shape, ground)
        reg.stamp(head.resize((head.width * 12, head.height * 12), Image.NEAREST), x, v + 1, 46, reg.cut(shape))
        reg.box_(x - 27, x + 27, v - 31, v - 18, INK)
        reg.text(("CASS", "SPIKE", "BIG ROLLO")[n % 3], "arialbd.ttf", 9.0, *reg.at(x, v - 24.5), WHITE)
    for who in ("p1", "p2"):
        reg.dot(*L.STICKS[who], L.STICKS["ring"], INK)
        spots = L.BUTTONS[who]
        for k, (x, v) in enumerate(spots):
            way = 1 if k < 3 else -1
            reg.area([(x - 19, v + way * 8), (x + 19, v + way * 8), (x, v + way * 31)], INK)
            reg.area([(x - 14, v + way * 11), (x + 14, v + way * 11), (x, v + way * 28)], (246, 214, 40))
        for text, v in (("PUNCH", spots[0][1] + 38), ("KICK", spots[3][1] - 38)):
            x = spots[1][0]
            reg.area([(x - 62, v), (x - 40, v - 9), (x + 40, v - 9), (x + 62, v), (x + 40, v + 9), (x - 40, v + 9)], INK)
            reg.text(text, "ariblk.ttf", 13.0, *reg.at(x, v), (246, 214, 40))
    for (x, v), text in zip(L.BUTTONS["start"], ("1P", "2P")):
        reg.area([(x - 38, v), (x, v - 24), (x + 38, v), (x, v + 24)], INK)
        reg.text(text, "ariblk.ttf", 9.0, *reg.at(x - 25, v), (246, 214, 40))
    plate(reg, 12, 82, 22, 42, RED)
    return reg


def speakers():
    """The blue panel over the screen: a speaker behind its grille at each end, and QSound's plate between them."""
    reg = Face(L, "speakers", C["body"])
    for x in (-213, 213):
        reg.box_(x - 118, x + 118, 32, 202, (20, 42, 100), r=14)
        reg.box_(x - 115, x + 115, 35, 199, (52, 53, 58), r=12)
        reg.box_(x - 112, x + 112, 38, 196, (28, 28, 31), r=10)
        reg.box_(x - 84, x + 84, 50, 184, (12, 12, 14), r=3)
        reg.dot(x, 117, 60, (27, 27, 30))
        reg.dot(x, 117, 54, (17, 17, 19))
        reg.dot(x, 117, 24, (36, 36, 40))
        for k in range(1, 22):
            reg.box_(x - 84 + 8 * k - 1.2, x - 84 + 8 * k + 1.2, 51, 183, (21, 21, 24))
        for sx, sv in ((-102, 48), (102, 48), (-102, 186), (102, 186)):
            reg.dot(x + sx, sv, 4.0, (120, 122, 128))
    reg.box_(-60, 54, 96, 139, (70, 72, 80))
    reg.box_(-58, 52, 98, 137, (206, 208, 212))
    for k in range(7):
        reg.seam([(-54, 104 + 4.5 * k), (-22, 117.5), (16, 117.5), (48, 104 + 4.5 * k)], (150, 152, 160), 1.0)
    reg.box_(-18, 12, 99, 136, INK)
    reg.stamp(drawn("qsound_logo.svg", 300), -3, 117.5, 28)
    return reg


def decal():
    """The red band across each side, with CAPCOM on it."""
    reg = Face(L, "decal", RED)
    reg.stamp(capcom(), 748, 1245, 400)
    return reg


def front():
    """The front under the control panel."""
    reg = Face(L, "front", C["body"])
    coin_door(reg, L)
    return reg


def surround():
    """The screen's black surround: matt, a soft light across its top, and the glass's own dark edge."""
    reg = Face(L, "surround", (19, 19, 22))
    (x, (foot, top)) = L.OPENING["x"], L.OPENING["s"]
    reg.soft([(-330, top + 34), (330, top + 34), (330, 516), (-330, 516)], (40, 41, 46), 12.0)
    reg.box_(-x - 5, x + 5, foot - 5, top + 5, (52, 53, 58), r=8)
    reg.box_(-x - 1, x + 1, foot - 1, top + 1, (12, 12, 14), r=6)
    return reg


def main(made_up, paintings, out):
    os.makedirs(out, exist_ok=True)
    screens = Screens(made_up, paintings)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["body"])
    for reg in (sign(made_up), panel(screens), speakers(), decal(), front(), surround(), side(L)):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "cps2_print.png"), optimize=True)
    GLASS.framed(screens.frame(0)).save(os.path.join(out, "cps2_still.png"), optimize=True)
    print(f"CPS-2: cps2_print.png, cps2_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
