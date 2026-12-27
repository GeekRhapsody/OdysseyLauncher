"""The SuperGrafx's printing, for the console theme's SuperGrafx model (tools/console-models/supergrafx.py).

Two images, their regions as supergrafx_layout.py places them, each in millimetres as the model's UVs map it. supergrafx_print.png:
the plate down the spine (SUPER GRAFX and PC Engine in light blue), the blocks' plates (NEC, POWER, OFF and ON; HE System), the
S EXP door, the words moulded on the ledge and the tail, the channel's floor with its ribs and arrow, the expansion connector, the
mains socket, and swatches. supergrafx_parts.png: the pad's face (pc_engine_pad_print.py's PI-PD6), the HuCard's (a made-up game) and
swatches. SUPER GRAFX is Wikimedia Commons' SuperGrafx_logo.svg (supergrafx_logo.svg, public domain as a text logo), PC Engine and NEC
the PC Engine's card's. Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system Python
(Pillow, ImageMagick):

    python tools/console-models/supergrafx_print.py artifacts/made-up-games <out folder>
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_engine_layout as P  # noqa: E402
import pc_engine_pad_print  # noqa: E402
import screens_print as S  # noqa: E402
import supergrafx_layout as L  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

CASE = rgb(L.COLOURS["case"])
BLUE = rgb(L.COLOURS["blue"])
GREEN = rgb(L.COLOURS["green"])
WORD = "arialbi.ttf"
GAME = ("Concrete Knuckles (Europe)", "snes")       # a made-up beat-'em-up, on its HuCard


class Face:
    """A region of the console, x across and y (or z) up it, in millimetres."""

    def __init__(self, name):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, CASE)

    def at(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def ink(self):
        ink = Image.new("L", self.reg.img.size, 0)
        return ink, ImageDraw.Draw(ink)

    def set(self, ink, art, at, height, turn=0):
        """A mask's ink about a point, height mm high before it is turned."""
        h = round(height * self.reg.sy)
        art = art.resize((round(art.width * h / art.height), h), Image.LANCZOS).rotate(turn, expand=True)
        x, y = self.at(*at)
        ink.paste(art, (round(x - art.width / 2), round(y - art.height / 2)), art)

    def word(self, ink, text, height, at, width=None, font=WORD):
        """A word in capitals height mm high, its middle at a point; width squeezes it to fit."""
        size = ImageFont.truetype(FONTS + font, 120)
        x0, y0, x1, y1 = size.getbbox(text)
        art = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(art).text((-x0, -y0), text, font=size, fill=255)
        if width:
            art = art.resize((max(1, round(art.height * width / height)), art.height), Image.LANCZOS)
        self.set(ink, art, at, height)

    def moulded(self, ink, step=0.22, light=0.34, dark=-0.42, across=0.0):
        """What ink covers, stood out of the plastic: its edges away from the back dark, those towards it light; across: how much
        its sides show too."""
        px = max(1, round(step * self.reg.sx))
        base = self.reg.img.copy()
        for way, tone in ((-1, shade(CASE, light)), (1, shade(CASE, dark))):
            moved = Image.new("L", ink.size, 0)
            moved.paste(ink, (round(way * px * across), way * px))
            self.reg.img.paste(tone + (255,), (0, 0), moved.filter(ImageFilter.GaussianBlur(px * 0.4)))
        self.reg.img.paste(base, (0, 0), ink)

    def bar(self, x0, x1, y0, y1, tone, r=0.0):
        self.reg.rect_(x0 - self.x0, self.y1 - y1, x1 - self.x0, self.y1 - y0, tone, r=r)


def strip():
    """The plate down the spine: its fine brushed lines, SUPER GRAFX reading up it, PC Engine at its foot."""
    f = Face("strip")
    draw = ImageDraw.Draw(f.reg.img)
    for x in range(f.reg.img.width):                        # the same on every run: no random numbers
        draw.line([(x, 0), (x, f.reg.img.height)], fill=shade(CASE, 0.030 * ((x * 7919 % 13) / 6 - 1)) + (255,))
    for art, at, height, turn in ((mask("supergrafx_logo.svg", 1000), (0.5, 69.6), 33.4, 90), (mask("pc_engine_logo.svg", 700), (0.4, 23.9), 14.2, 0)):
        ink, _ = f.ink()
        f.set(ink, art, at, height, turn)
        f.reg.img.paste(BLUE + (255,), (0, 0), ink)
    return f.reg


def left():
    """The left block's plate: NEC, and POWER over its window, OFF and ON under it."""
    f = Face("left")
    ink, _ = f.ink()
    f.set(ink, mask("pc_engine_lettering.svg", 200), (-129.4, 160.9), 3.9)
    f.word(ink, "POWER", 2.6, (-94.6, 159.6), 12.6)
    f.word(ink, "OFF", 2.5, (-101.6, 142.7), 6.6)
    f.word(ink, "ON", 2.5, (-87.6, 142.7), 5.0)
    f.moulded(ink)
    return f.reg


def right():
    """The right block's plate: HE System's mark in its corner."""
    f = Face("right")
    ink, draw = f.ink()
    for a, b, c, d in pc_engine_pad_print.HE:
        (x0, y0), (x1, y1) = f.at(131.0 + a * 0.98, 141.4 + d * 0.8), f.at(131.0 + b * 0.98, 141.4 + c * 0.8)
        draw.rectangle((x0, y0, x1, y1), fill=255)
    f.word(ink, "SYSTEM", 1.3, (131.4, 138.9), 9.4)
    f.moulded(ink)
    return f.reg


def panel():
    """The panel in the right wing's front: the S EXP door, the gap round it, the notch a finger opens it by."""
    f = Face("panel")
    (x0, x1), (z0, z1), g = L.DOOR["x"], L.DOOR["z"], L.DOOR["gap"]
    f.bar(x0, x1, z0, z1, shade(CASE, -0.7), r=0.8)
    f.bar(x0 + g, x1 - g, z0 + g, z1 - g, CASE, r=0.4)
    ink, _ = f.ink()
    f.word(ink, "S EXP", 3.0, (91.0, 23.4), 9.6)
    f.moulded(ink)
    f.bar(86.0, 96.0, z0 + g, z0 + g + 1.7, shade(CASE, -0.7))
    return f.reg


def vents():
    """In a vent's hollow: its three slots, the slats between them."""
    f = Face("vents")
    f.bar(f.x0, f.x1, f.y0, f.y1, shade(CASE, -0.12))
    for y0, y1 in L.VENTS["y"]:
        f.bar(f.x0, f.x1, y0, y1, shade(CASE, -0.5))
    return f.reg


def cap():
    """A pipe's cap from above: the groove round its middle, the two dimples."""
    f = Face("cap")
    middle, r = (-f.x0, f.y1), L.CAPS["disc"]
    f.reg.circle(*middle, r + 0.32, shade(CASE, -0.66))
    f.reg.circle(*middle, r - 0.12, CASE)
    for s in (-1, 1):
        at = (middle[0], middle[1] + s * L.CAPS["dimple"])
        f.reg.circle(*at, 1.45, shade(CASE, -0.34))
        f.reg.circle(at[0], at[1] + 0.3, 1.3, shade(CASE, -0.14))
    return f.reg


def seam():
    """The gap between the halves, across a band of the walls."""
    f = Face("seam")
    f.bar(f.x0, f.x1, L.SEAM - 0.45, L.SEAM + 0.45, shade(CASE, -0.72))
    return f.reg


def ledge():
    f = Face("ledge")
    ink, _ = f.ink()
    f.word(ink, "S EXP", 1.9, (90.0, 21.2), 9.6)
    f.word(ink, "PAD", 1.9, (119.8, 21.2), 6.4)
    f.moulded(ink)
    return f.reg


def adapter():
    f = Face("adapter")
    ink, _ = f.ink()
    f.word(ink, "AC ADAPTER", 3.2, (-46.6, 203.0), 21.0)
    f.moulded(ink)
    return f.reg


def floor():
    """The channel's floor: the ribs the card slides on and the arrow it goes by, the hole the lock's tab comes out of."""
    f = Face("floor")
    ink, draw = f.ink()
    slot = L.CHANNEL["slot"]
    ribs = [(s * (2.4 + 2.9 * k), 0.5, slot, 134.0) for s in (-1, 1) for k in range(1, 5)] + [(s * 17.2, 0.5, slot, 135.4) for s in (-1, 1)]
    ribs += [(s * x, 0.55, slot, 163.0) for s in (-1, 1) for x in (20.8, 23.9)]
    for x, half, y0, y1 in ribs:
        draw.rectangle((*f.at(x - half, y1), *f.at(x + half, y0)), fill=255)
    draw.polygon([f.at(*p) for p in ((-2.4, 134.0), (2.4, 134.0), (2.4, 118.6), (0.0, 116.2), (-2.4, 118.6))], fill=255)
    f.moulded(ink, 0.26, 0.16, -0.34, 1.0)
    f.reg.poly([(x - f.x0, f.y1 - y) for x, y in L.HOLE], rgb(L.COLOURS["dark"]))
    return f.reg


def back():
    """In the expansion connector: three rows of 23 pins, the board's edge under them. Drawn from behind."""
    f = Face("back")
    f.bar(-40.0, 40.0, 0.0, 40.0, (18, 18, 20))
    f.bar(-35.6, 35.6, 16.0, 26.0, (30, 31, 34))
    for z in (24.4, 21.6, 18.8):
        for k in range(23):
            x = -29.0 + 2.64 * k
            f.reg.line([(x - f.x0, f.y1 - z), (x + 0.9 - f.x0, f.y1 - z + 1.0)], (150, 112, 70), 0.42)
    f.bar(-36.4, 36.4, 13.0, 14.6, (96, 58, 30))
    return f.reg


def jack():
    f = Face("jack")
    f.bar(0.0, 300.0, 0.0, 40.0, (24, 24, 26))
    f.reg.circle((f.x1 - f.x0) / 2, 6.4, 4.0, (6, 6, 7), outline=(62, 62, 66), width=0.4)
    f.reg.circle((f.x1 - f.x0) / 2, 6.4, 1.1, (128, 120, 98))
    return f.reg


def card(made_up):
    """The HuCard's face, its contacts' end up (pc_engine.hucard lays that end into the slot, here towards the front): drawn the right way
    up, the grip at the top, and turned half round."""
    w, length = P.CARD["size"]
    white = (232, 231, 227)
    reg = Region(L.PARTS["card"], w, length, white)
    x0, x1, y0, y1 = 2.8, w - 2.8, 8.6, 52.0
    a, b, c, d = reg.box(x0, y0, x1, y1)
    art = ImageOps.fit(S.cover(*GAME, made_up), (round(c - a), round(d - b)), Image.LANCZOS, centering=(0.5, 0.35))
    reg.img.paste(art, (round(a), round(b)))
    reg.rect_(x0, y0, x1, y0 + 4.4, (20, 22, 26))
    reg.text("HuCARD", WORD, 3.4, x1 - 1.4, y0 + 2.3, (240, 240, 240), anchor="rm")
    reg.text("HE SYSTEM", "arialbd.ttf", 2.6, x0 + 1.4, y0 + 2.3, (240, 240, 240), anchor="lm")
    logo = mask("supergrafx_logo.svg", 600)
    logo = logo.crop((0, 0, logo.width, round(logo.height * 0.70)))                     # SUPER alone
    logo = logo.crop(logo.getbbox())
    h = round(4.4 * reg.sy)
    logo = logo.resize((round(logo.width * h / logo.height), h), Image.LANCZOS)
    x, y = reg.p(x1 - 1.0, 41.4)
    for grow, tone in ((5, (10, 10, 12)), (0, (255, 255, 255))):
        ink = logo.filter(ImageFilter.MaxFilter(grow)) if grow else logo
        reg.img.paste(tone + (255,), (round(x - logo.width), round(y - h)), ink)
    reg.rect_(1.2, 54.0, w - 1.2, length - 1.6, (22, 22, 24), r=1.6)
    for k in range(38):
        x = 3.1 + k * (w - 6.2) / 38
        reg.rect_(x, length - 6.2, x + 0.75, length - 2.0, (186, 146, 78))
    reg.img = reg.img.rotate(180)
    return reg


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    pad = {k: rgb(v) for k, v in L.PAD_COLOURS.items()}
    sheets = dict(
        supergrafx_print=([strip(), left(), right(), panel(), vents(), cap(), seam(), ledge(), adapter(), floor(), back(), jack()], L.SWATCHES,
                          dict(case=CASE, well=shade(CASE, -0.3), dark=rgb(L.COLOURS["dark"]), slot=shade(CASE, -0.2), edge=shade(CASE, 0.27), lip=shade(CASE, 0.06), green=GREEN,
                               green_deep=shade(GREEN, -0.12), under=shade(CASE, -0.3), metal=(150, 148, 142), inside=(10, 10, 11))),
        supergrafx_parts=([pc_engine_pad_print.face(L.PARTS["pad"], "pd6", L.PAD_COLOURS, "PI-PD6"), card(made_up)], L.PART_SWATCHES,
                          dict(shell=pad["shell"], hem=pad["hem"], well=pad["well"], button=pad["button"], cross=pad["cross"], dimple=shade(pad["cross"], -0.22),
                               pill=pad["pill"], cable=pad["cable"], plug=(34, 34, 37), card=(232, 231, 227), metal=(150, 148, 142))))
    for name, (regions, places, tones) in sheets.items():
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), tones[next(iter(places))])
        for reg in regions:
            reg.paste(image)
        d = ImageDraw.Draw(image)
        for tone, (x, y) in places.items():
            d.rectangle([x - 16, y - 16, x + 15, y + 15], fill=tones[tone])
        path = os.path.join(out, name + ".png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
