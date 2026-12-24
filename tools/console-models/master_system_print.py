"""The Sega Master System's printing, for the console theme's Master System model (master_system.py, master_system_pad.py).
master_system_layout.py has the measurements and where each part is in the two atlases.

Writes two images into a folder:
- mastersystem_print.png: what is printed on the console: the red panel (read off the flattened photograph), SEGA MASTER
  SYSTEM/Power Base, the deck's legends, the back's, the cartridge's label (a made-up game, Odyssey, on the red grid) and
  swatches. The words' ground is the hood's own black with the light in it (mega_drive_layout.sheen), so they meet it without
  an edge, and the legends' the deck's.
- mastersystem_pad.png: the Control Pad's label from above, and swatches.

Run it with the system Python (Pillow) and ImageMagick (the lettering):

    python tools/console-models/master_system_print.py <out folder>
"""

import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import master_system_layout as L  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from mega_drive_layout import seen, sheen  # noqa: E402
from mega_drive_print import caps, linear, rgb, srgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

LEGEND = (226, 227, 226)
BLACK = (13, 13, 14)
RED = (196, 48, 43)
GRID = (112, 22, 24)


def sega(reg, x, y, size, fill, outline=None, anchor="lm"):
    """SEGA's mark in plain heavy capitals (an outline round them if given): the SG-1000's print uses it."""
    layer = reg.layer()
    d = ImageDraw.Draw(layer)
    f = ImageFont.truetype(FONTS + "ariblk.ttf", max(1, round(size * reg.sx)))
    if outline is not None:
        d.text(reg.p(x, y), "SEGA", font=f, fill=outline + (255,), anchor=anchor, stroke_width=max(1, round(0.3 * reg.sx)),
               stroke_fill=outline + (255,))
    d.text(reg.p(x, y), "SEGA", font=f, fill=fill + (255,), anchor=anchor)
    yc = reg.p(0, y)[1]
    reg.over(layer.transform(layer.size, Image.AFFINE, (1, 0.2, -0.2 * yc, 0, 1, 0)))


def traced(name):
    """One of master_system_lettering.svg's words: its loops, in millimetres (y away from the player)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "master_system_lettering.svg"), encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in loop.split())]
            for loop in path.replace("M", "").split("z") if loop.strip()]


def lettered(reg, name, at, ink):
    """Draws a traced word: at(x, y) places a point in the region."""
    ink_ = Image.new("1", reg.img.size, 0)
    for loop in traced(name):                              # a loop inside another is its hole
        one = Image.new("1", reg.img.size, 0)
        ImageDraw.Draw(one).polygon([reg.p(*at(*p)) for p in loop], fill=1)
        ink_ = ImageChops.logical_xor(ink_, one)
    reg.img.paste(Image.new("RGBA", reg.img.size, ink + (255,)), (0, 0), ink_.convert("L"))


def mark(reg, x0, x1, y0, y1, ink):
    """SEGA's mark across a box (in the region's own units, y down)."""
    word = mask("sega_logo.svg", 600)
    word.paste(0, (round(word.width * 0.934), 0, word.width, round(word.height * 0.19)))       # without its registered mark
    word = word.crop(word.getbbox())
    (ax, ay), (bx, by) = reg.p(x0, y0), reg.p(x1, y1)
    word = word.resize((round(bx - ax), round(by - ay)), Image.LANCZOS)
    reg.img.paste(Image.new("RGBA", word.size, ink + (255,)), (round(ax), round(ay)), word)


def frame(reg, points, ink, width):
    reg.line(points + points[:2], ink, width)


# ---- The red panel ---------------------------------------------------------------------------------------------------------

def slanted(x0, x1, y0, y1):
    """A box leaning as the panel's do: x0 and x1 its bottom's corners."""
    k = (y1 - y0) * 0.19
    return [(x0, y0), (x1, y0), (x1 + k, y1), (x0 + k, y1)]


def panel():
    (px0, px1), (py0, py1) = L.PANEL["x"], L.PANEL["y"]
    reg = Region(L.REGIONS["panel"], px1 - px0, py1 - py0, RED)
    at = lambda x, y: (x - px0, py1 - y)  # noqa: E731
    box = lambda points: [at(*p) for p in points]  # noqa: E731
    word = lambda s, cap, x, y, ink=LEGEND, stretch=1.08: caps(reg, s, cap, *at(x, y), ink, stretch=stretch)  # noqa: E731
    reg.rect_(*at(px0, py0 + 0.5), *at(px1, py0), (232, 138, 130))         # its front edge catches the light

    word("CARTRIDGE INPUT", 2.3, 58.0, 99.4)
    for k in range(6):                                     # the arrow up to the slot, in lines
        reg.line([at(76.9 - 0.3 - 0.29 * k, 101.2 - 0.62 * k), at(76.9 + 0.3 + 0.29 * k, 101.2 - 0.62 * k)], LEGEND, 0.32)
    reg.rect_(*at(px0, 94.8), *at(px1, 80.4), BLACK)
    frame(reg, box([(5.6, 83.0), (60.7, 83.0), (62.3, 92.2), (5.6, 92.2)]), LEGEND, 0.28)
    frame(reg, box([(62.9, 83.0), (120.1, 83.0), (120.1, 92.2), (64.5, 92.2)]), LEGEND, 0.28)
    word("RESET", 2.4, 44.9, 87.6)
    word("PAUSE", 2.4, 80.1, 87.6)

    line = lambda *points: reg.line(box(points), LEGEND, 0.3)  # noqa: E731
    head = lambda x, y, dx, dy: reg.poly(box([(x, y), (x - 1.4 * dx - 0.55 * dy, y - 1.4 * dy - 0.55 * dx),  # noqa: E731
                                              (x - 1.4 * dx + 0.55 * dy, y - 1.4 * dy + 0.55 * dx)]), LEGEND)
    line((20.0, 70.8), (17.8, 70.8), (15.3, 57.4), (25.4, 57.4))
    line((19.4, 57.4), (17.0, 44.0), (35.0, 44.0))
    line((58.0, 57.4), (87.4, 57.4))
    line((63.5, 65.2), (62.2, 58.6))
    line((75.0, 49.6), (76.2, 56.0))
    head(25.6, 57.4, 1, 0)
    head(87.6, 57.4, 1, 0)
    head(62.0, 57.7, -0.18, -1)
    head(76.5, 57.1, 0.18, 1)
    reg.poly(box([(27.2, 66.0), (23.9, 48.0), (60.6, 57.4)]), LEGEND)      # POWER ON's arrow
    reg.poly(box([(28.2, 64.4), (25.4, 49.7), (55.9, 57.4)]), BLACK)
    word("POWER ON", 1.75, 33.9, 57.3, stretch=1.0)
    for s, a, ground in (("CARTRIDGE", (19.6, 39.2, 69.0, 72.9), LEGEND), ("CARD", (34.8, 54.5, 42.0, 45.9), LEGEND)):
        points = slanted(*a)
        reg.poly(box(points), ground)
        word(s, 1.65, (points[0][0] + points[2][0]) / 2, (a[2] + a[3]) / 2, (96, 50, 48), 1.05)
    for s, a in (("CONTROL 1", (51.2, 72.4, 65.2, 72.9)), ("CONTROL 2", (63.0, 84.2, 42.0, 49.7))):
        points = slanted(*a)
        frame(reg, box(points), LEGEND, 0.3)
        word(s, 1.75, (points[0][0] + points[2][0]) / 2, (a[2] + a[3]) / 2)
    outer, inner = slanted(86.6, 108.9, 51.9, 62.6), slanted(87.9, 107.8, 52.9, 61.6)
    reg.poly(box(outer), LEGEND)
    reg.poly(box(inner), BLACK)
    word("TV SYSTEM", 1.8, 98.7, 57.3)
    for k in range(60):                                    # the hatching along its foot
        x = 5.0 + 1.905 * k
        reg.poly(box([(x + 0.6, 33.1), (x + 1.55, 33.1), (x + 3.5, 36.9), (x + 2.55, 36.9)]), (60, 14, 14))
    reg.rect_(*at(px0, 40.0), *at(5.6, 32.0), RED)
    reg.rect_(*at(119.9, 40.0), *at(px1, 32.0), RED)
    return reg


# ---- The words and the legends ----------------------------------------------------------------------------------------------

def hood_black():
    """The hood's black with the light in it: the vertex colours' own (master_system.lit())."""
    lean = L.hood_z(1.0) - L.hood_z(0.0)
    share = sheen("body", seen(L.unit((0.0, -lean, 1.0)), L.YAW, L.PITCH), lamps=L.LAMPS)
    return tuple(srgb(linear(c) * share) for c in rgb(L.COLOURS["body"]))


def words():
    x0, x1, y0, y1 = L.WORDS
    reg = Region(L.REGIONS["words"], x1 - x0, y1 - y0, hood_black())
    a, b, c, d = L.SEGA
    mark(reg, a - x0, b - x0, y1 - d, y1 - c, LEGEND)
    reg.circle(-109.7 - x0, y1 - 93.3, 0.85, outline=LEGEND, width=0.16)
    caps(reg, "R", 0.9, -109.7 - x0, y1 - 93.3, LEGEND)
    lettered(reg, "master-system", lambda x, y: (x - x0, y1 - y), LEGEND)
    return reg


def deck():
    """The deck's sheet, its stripe and the bright line behind it, across it: every column's the same, so they thin out evenly
    where the card is small."""
    y0, y1 = L.OVERLAY["y"][0], L.SHEET
    reg = Region(L.REGIONS["deck"], 1.0, y1 - y0, rgb(L.COLOURS["deck"]))
    for a, b, ink in ((*L.STRIPE, RED), (L.OVERLAY["y"][1], y1, hood_black()), (*L.STEP, rgb(L.COLOURS["line"]))):
        reg.rect_(0.0, y1 - b, 1.0, y1 - a, ink)
    return reg


def legend(name, text, box, triangle):
    """A legend on the deck: its frame, its word and the triangle under it."""
    x0, x1, y0, y1 = L.LABELS[name]
    reg = Region(L.REGIONS[name], x1 - x0, y1 - y0, rgb(L.COLOURS["deck"]))
    at = lambda x, y: (x - x0, y1 - y)  # noqa: E731
    a, b, low, high = box
    reg.rect_(*at(a, high), *at(b, low), RED if name == "power" else rgb(L.COLOURS["deck"]), outline=LEGEND, width=0.36)
    caps(reg, text, 2.35, *at((a + b) / 2, (low + high) / 2), LEGEND, stretch=1.12)
    if triangle:
        x = (a + b) / 2 + triangle
        reg.poly([at(x - 0.75, 5.5), at(x + 0.75, 5.5), at(x, 4.0)], LEGEND)
    return reg


def card_arrow(reg):
    """The arrow beside CARD INPUT, in lines growing away from the slot."""
    x0, _, _, y1 = L.LABELS["card"]
    for k in range(7):
        reg.line([(117.1 + 0.58 * k - x0, y1 - 8.55 - 0.28 * (k + 0.4)), (117.1 + 0.58 * k - x0, y1 - 8.55 + 0.28 * (k + 0.4))], LEGEND, 0.3)
    return reg


def rear():
    """The strip under the back's sockets, seen from behind."""
    (x0, x1), low, high = L.REAR["x"], L.REAR["z"][0], L.REAR["label"]
    reg = Region(L.REGIONS["rear"], x1 - x0, high - low, (30, 31, 33))
    for s, key in (("A/V OUT", "din"), ("RF OUT", "rf"), ("AC-ADAPTOR", "dc")):
        caps(reg, s, 2.2, x1 - L.REAR[key][0], (high - low) / 2, LEGEND, "arialbd.ttf", 0.8)
    return reg


def cart_label():
    """The cartridge's label: a band over its end, then the red grid with the made-up game's name and SEGA's mark."""
    w, h = L.CART_LABEL
    reg = Region(L.REGIONS["label"], w, h, (214, 66, 62))
    top = h - 15.2                                         # its front's part starts here
    for k in range(1, int(w / 3.18) + 1):
        reg.line([(k * 3.18 - 0.4, 0.0), (k * 3.18 - 0.4, h)], GRID, 0.2)
    for k in range(int(h / 3.18) + 1):
        reg.line([(0.0, h - 2.9 - k * 3.18), (w, h - 2.9 - k * 3.18)], GRID, 0.2)
    white = (250, 246, 240)
    reg.text("Odyssey", "BOD_R.TTF", 9.6, 3.6, top + 6.6, white, anchor="lm")
    mark(reg, w - 21.4, w - 6.2, top + 7.4, top + 12.0, white)
    return reg


def swatches(image, where, colours):
    d = ImageDraw.Draw(image)
    for name, (x, y) in where.items():
        d.rectangle([x - 15, y - 15, x + 14, y + 14], fill=rgb(colours[name]))


def ground(image):
    """Each region's own colour round it, so that none brings its neighbour's in at its edge where the card is small."""
    d, black, sheet = ImageDraw.Draw(image), rgb(L.COLOURS["deck"]), hood_black()
    d.rectangle([0, 0, 848, 548], fill=RED)
    for y0, y1, colour in ((549, 654, sheet), (655, 739, black), (740, 797, (30, 31, 33))):
        d.rectangle([0, y0, L.ATLAS, y1], fill=colour)
    d.rectangle([0, 798, 712, L.ATLAS], fill=(214, 66, 62))
    x, y, w, h = L.REGIONS["deck"]
    d.rectangle([x, y - 16, x + w, y + h // 2], fill=sheet)
    d.rectangle([x, y + h // 2, x + w, y + h + 16], fill=black)


def console_print(out):
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), (24, 24, 26))
    boxes = dict(power=(-154.0, -123.6, 6.5, 11.3), control1=(-32.1, -1.6, 6.5, 11.3), control2=(0.6, 31.1, 6.5, 11.3),
                 card=(122.8, 153.2, 6.1, 10.9))
    regions = [panel(), words(), deck(), rear(), cart_label()]
    for name, text, triangle in (("power", "POWER", 0.001), ("control1", "CONTROL  1", 0.001), ("control2", "CONTROL  2", 0.001),
                                 ("card", "CARD  INPUT", 0.0)):
        regions.append(legend(name, text, boxes[name], triangle))
    card_arrow(regions[-1])
    ground(image)
    for reg in regions:
        reg.paste(image)
    swatches(image, L.SWATCHES, L.COLOURS)
    image.save(out, optimize=True)


# ---- The Control Pad ----------------------------------------------------------------------------------------------------------

def pad_print(out):
    x0, x1, y0, y1 = L.PAD_VIEW
    ink, grey, red = (15, 15, 16), (104, 106, 112), (190, 48, 42)
    reg = Region(L.PAD_REGIONS["face"], x1 - x0, y1 - y0, ink)
    at = lambda x, y: (x - x0, y1 - y)  # noqa: E731
    reg.rect_(*at(-48.8, 19.8), *at(-9.6, -19.4), None, r=2.4, outline=red, width=0.55)
    reg.rect_(*at(-43.0, 21.0), *at(-14.8, 18.6), ink)     # CONTROL PAD breaks it
    lettered(reg, "control-pad", at, (236, 236, 232))
    a, b, low, high = -47.6, -10.8, -18.3, 17.9
    reg.rect_(*at(a, high), *at(b, low), grey)
    cx, cy = L.PAD["dpad"]["at"]
    for x, y in ((a, low), (b, low), (b, high), (a, high)):
        reg.line([at(x, y), at(cx + (x - cx) * 0.6, cy + (y - cy) * 0.6)], ink, 0.95)
    for ux, uy in ((0, 1), (0, -1), (-1, 0), (1, 0)):
        x, y = cx + ux * 16.9, cy + uy * 16.75
        reg.poly([at(x + ux * 0.75, y + uy * 0.75), at(x - ux * 0.65 - uy * 0.62, y - uy * 0.65 + ux * 0.62),
                  at(x - ux * 0.65 + uy * 0.62, y - uy * 0.65 - ux * 0.62)], (238, 238, 234))
    for k in range(16):
        x = -7.75 + 1.325 * k
        reg.line([at(x, 2.6), at(x, -14.9)], (150, 151, 154), 0.17)
    mark(reg, -6.1 - x0, 10.4 - x0, y1 + 3.6, y1 + 8.6, (238, 238, 234))
    for (x, _), text in zip(L.PAD["buttons"], ("1", "2")):
        left = 13.6 if text == "1" else 33.8
        reg.rect_(*at(left, 6.7), *at(left + 18.2, 3.7), red)
        reg.rect_(*at(left, 2.7), *at(left + 18.2, -15.0), grey)
        caps(reg, text, 1.6, *at(18.8 if text == "1" else 38.9, 5.2), (240, 240, 236), "arialbd.ttf")
    caps(reg, "START", 1.25, *at(26.3, 5.1), (240, 240, 236), "ariblk.ttf", 1.35)
    sheet = Image.new("RGB", L.PAD_ATLAS, (12, 12, 13))
    reg.paste(sheet)
    swatches(sheet, L.PAD_SWATCHES, L.PAD_COLOURS)
    sheet.save(out, optimize=True)


if __name__ == "__main__":
    folder = os.path.abspath(sys.argv[1])
    os.makedirs(folder, exist_ok=True)
    console_print(os.path.join(folder, "mastersystem_print.png"))
    pad_print(os.path.join(folder, "mastersystem_pad.png"))
