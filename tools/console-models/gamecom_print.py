"""The Game.com card's printing (gamecom_print.png) and its display switched off (gamecom_still.png), for the console theme's Game.com
model (gamecom.py).

`gamecom_print.png`, laid out as gamecom_layout.REGIONS says, each region in millimetres as the model's UVs map it: the front (the
silver shell over the charcoal band, their words, the speaker, the keys' letters and the stylus's word), the back (the sticker, the
two doors, the screws, the moulded words), a cartridge's label and its end (Titan Frame, a made-up game from tools/made-up-games),
and swatches. The lettering is gamecom_lettering.svg, traced from Evan-Amos's public domain photographs; the sticker's is Arial.
Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system Python (Pillow, numpy, scipy):

    python tools/console-models/gamecom_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamecom_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(hex_) for name, hex_ in L.COLOURS.items()}


class View(Region):
    """A region drawn in its view's own millimetres, up being up."""

    def __init__(self, name, background):
        self.x0, x1, z0, self.z1 = L.VIEWS[name]
        super().__init__(L.REGIONS[name], x1 - self.x0, self.z1 - z0, background)

    def p(self, x, z):
        return ((x - self.x0) * self.sx, (self.z1 - z) * self.sy)

    def box(self, x0, y0, x1, y1):
        (a, b), (c, d) = self.p(x0, y0), self.p(x1, y1)
        return [min(a, c), min(b, d), max(a, c), max(b, d)]

    def word(self, outlines, ink, place=lambda x, z: (x, z)):
        """Traced lettering, its counters open."""
        mask = Image.new("1", self.img.size)
        for line in outlines:
            one = Image.new("1", self.img.size)
            ImageDraw.Draw(one).polygon([self.p(*place(x, z)) for x, z in line], fill=1)
            mask = ImageChops.logical_xor(mask, one)
        self.img.paste(ink, (0, 0), mask.convert("L"))

    def grade(self, amount, dx, dz):
        """Darkens slowly across the view, by amount of the colour at its far corner: (dx, dz) is the way it gets darker."""
        w, h = self.img.size
        across, down = np.meshgrid(np.linspace(-0.5, 0.5, 96), np.linspace(-0.5, 0.5, 64))
        t = np.clip(0.5 + across * dx - down * dz, 0, 1)
        veil = Image.fromarray((255 * amount * t).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        self.img.paste((0, 0, 0), (0, 0), veil)


def capsule(x, z, length, width, slant, n=8):
    """A small key's outline."""
    r, half, a = width / 2, (length - width) / 2, math.radians(slant)
    points = [(way * half + r * math.cos(q), r * math.sin(q)) for way, start in ((1, -90), (-1, 90)) for q in (math.radians(start + 180 * k / n) for k in range(n + 1))]
    return [(x + u * math.cos(a) - v * math.sin(a), z + u * math.sin(a) + v * math.cos(a)) for u, v in points]


# ---- The front ----------------------------------------------------------------------------------------------------------

def band(reg):
    reg.poly([(-96.0, -1.0)] + L.BAND + [(96.0, -1.0)], C["band"])
    reg.line([(x, z - 0.9) for x, z in L.BAND], shade(C["band"], -0.25), 0.25)
    reg.line(L.BAND, shade(C["band"], -0.45), 0.55)


def bezel(reg):
    """The display's slopes, each its own tone: metallic paint shows a slope of seven degrees far more than plain plastic does."""
    (x0, x1), (z0, z1) = L.BEZEL["x"], L.BEZEL["z"]
    (a0, a1), (b0, b1) = L.GLASS["x"], L.GLASS["z"]
    for points, tone in (([(x0, z0), (x0, z1), (a0, b1), (a0, b0)], 0.05), ([(x0, z1), (x1, z1), (a1, b1), (a0, b1)], -0.02),
                         ([(x1, z1), (x1, z0), (a1, b0), (a1, b1)], -0.03), ([(x1, z0), (x0, z0), (a0, b0), (a1, b0)], -0.06)):
        reg.poly(points, shade(C["silver"], tone))
    # Under the pane: near the slopes' own tone, as a dark one broke into dashes along its edge in the grid.
    reg.rect_(a0, b0, a1, b1, shade(C["silver"], -0.38))


def speaker(reg):
    """The middle holes go through; the ones round them are only dimples, smaller towards the ends."""
    for row, ((x0, z0), (x1, z1), count) in enumerate(L.SPEAKER):
        outer = row in (0, 4)
        for k in range(count):
            t, edge = k / (count - 1), min(k, count - 1 - k)
            r = 0.42 if edge == 0 else 0.5 if outer or edge == 1 else 0.68
            reg.circle(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, r, C["dark"] if edge >= 3 and (not outer or k < 6) else shade(C["silver"], -0.42))


def pad(reg):
    """The D-pad's well and, over it, the D-pad's own front: the cross's edges and its four small marks."""
    d, (x, z) = L.DPAD, L.DPAD["at"]
    reg.circle(x, z, d["well"][0], shade(C["silver"], -0.30))
    reg.circle(x, z, d["well"][1] + 0.1, C["dark"])
    reg.circle(x, z, d["disc"][1], C["disc"])
    a = math.radians(d["turn"])
    turned = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), z + u * math.sin(a) + v * math.cos(a))  # noqa: E731
    s, h = d["half"], d["arm"]
    line = [(s, -h), (s, h), (h, h), (h, s), (-h, s), (-h, h), (-s, h), (-s, -h), (-h, -h), (-h, -s), (h, -s), (h, -h)]
    reg.line([turned(*p) for p in line + line[:2]], shade(C["disc"], 0.22), 0.45)
    for way in range(4):
        q = math.radians(45 + 90 * way)
        tip = [(9.6 * math.cos(q) + u * math.cos(q) - v * math.sin(q), 9.6 * math.sin(q) + u * math.sin(q) + v * math.cos(q)) for u, v in ((0.9, 0.0), (-0.9, 0.45), (-0.9, -0.45))]
        reg.poly([turned(*p) for p in tip], shade(C["disc"], -0.35))


def keys(reg):
    reg.circle(*L.POWER["at"], L.POWER["well"], shade(C["silver"], -0.22))
    reg.circle(*L.POWER["at"], L.POWER["r"] + 0.5, C["dark"])
    for name, (x, z) in L.KEYS.items():
        reg.circle(x, z, L.KEY["r"] + 0.45, C["dark"])
        reg.circle(x, z, L.KEY["r"] - 0.1, C["key"])
        reg.word(L.lettering(name), C["letter"])
    for x, z, slant in L.TEALS.values():
        reg.poly(capsule(x, z, L.TEAL["length"] + 0.9, L.TEAL["width"] + 0.7, slant), shade(C["silver"], -0.5))


def stylus(reg):
    """The stylus's front, where it lies at rest: its word, the marks in the thumb's rest and the slot of its clip."""
    for grow, tone in ((0.4, "dark"), (0.0, "stylus")):
        side = [(x + math.copysign(grow, x - 13.0), r + grow) for x, r in L.STYLUS]
        reg.poly([(x, L.AXIS - r) for x, r in side] + [(x, L.AXIS + r) for x, r in reversed(side)], C[tone])
    for x in (-12.7, -10.0, -7.2, 1.3):
        reg.circle(x, L.AXIS, 0.4, C["dark"])
    for x in (-14.6, -5.3):
        reg.circle(x, L.AXIS, 1.0, shade(C["stylus"], 0.10))
    reg.poly(capsule(20.0, L.AXIS, 3.4, 0.8, 0.0), C["dark"])
    reg.word(L.lettering("tiger"), C["letter"], lambda x, z: (x + L.STYLUS_WORD, z - 35.7 + L.AXIS))


def face():
    reg = View("face", C["silver"])
    bezel(reg)
    band(reg)
    speaker(reg)
    reg.grade(0.13, 0.7, -0.7)
    pad(reg)
    keys(reg)
    stylus(reg)
    for name in ("gamecom", "tiger", "onoff", "menu", "sound", "pause"):
        reg.word(L.lettering(name), C["ink"])
    return reg


# ---- The back, seen from behind --------------------------------------------------------------------------------------------

def sticker(reg):
    x0, x1, z0, z1 = L.STICKER
    a, ink = -x1, C["letter"]
    reg.rect_(a, z1, -x0, z0, C["sticker"], r=1.2)
    for z, words in ((81.2, "RATING: 6V       (DC)0.48W"), (78.6, 'BATTERY: 1.5V "AA" or "LR6" x 4'), (75.7, "ADAPTOR: 9V DC 300mA"), (69.9, "®, TM & ©1997 TIGER ELECTRONICS, INC"),
                     (66.7, "PATENTS PENDING"), (63.7, "ALL RIGHTS RESERVED"), (60.8, "MADE IN CHINA")):
        reg.text(words, "arial.ttf", 2.55, a + 1.5, z, ink, anchor="lm")
    reg.line([(a + 17.6, 81.6), (a + 20.8, 81.6)], ink, 0.25)
    for k in range(3):
        reg.line([(a + 17.6 + 1.2 * k, 80.8), (a + 18.4 + 1.2 * k, 80.8)], ink, 0.25)
    reg.line([(a, 72.9), (-x0, 72.9)], ink, 0.4)


def doors(reg):
    dark, glint = shade(C["shell"], -0.45), shade(C["shell"], 0.14)
    left, right, top = L.DOOR
    h0, h1, low, high = L.HATCH
    door = [(-right, -1.0), (-right, top), (-left, top), (-left, -1.0)]
    hatch = [(-h1, low), (-h1, high), (-h0 - 7.5, high), (-h0, high - 7.5), (-h0, low), (-h1, low), (-h1, high)]
    for line in (door, hatch):
        reg.line([(x + 0.25, z - 0.35) for x, z in line], glint, 0.3)
        reg.line(line, dark, 0.5)
    for x in (-19.0, 66.5):                                                      # the arrows that say which way the door slides
        for i in range(5):
            for j in range(3):
                reg.circle(x + 1.85 * (i - 2), 32.2 - 1.75 * j, 0.4, dark)
        reg.line([(x - 4.0, 26.6), (x + 4.0, 26.6), (x, 24.2), (x - 4.0, 26.6)], dark, 0.35)


def back():
    reg = View("back", C["shell"])
    moulded = shade(C["shell"], 0.13)
    doors(reg)
    for x, z in L.SCREWS + L.HOLES:
        reg.circle(-x, z, 1.7, shade(C["shell"], -0.5))
    for x, z in L.SCREWS:
        reg.circle(-x, z, 0.95, (92, 92, 94))
        reg.line([(-x - 0.6, z), (-x + 0.6, z)], C["dark"], 0.25)
        reg.line([(-x, z - 0.6), (-x, z + 0.6)], C["dark"], 0.25)
    for words, x, z in (("DC 9V IN", 48.3, 97.0), ("EARPHONE", -43.0, 7.0), ("RESET", 47.8, 57.6)):
        reg.text(words, "arial.ttf", 2.1, x, z, moulded)
    for k, words in enumerate(("CARTRIDGE 2", "CARTRIDGE 1")):
        upright(reg, words, -79.6, L.NOTCH["z"][k], moulded)
    sticker(reg)
    return reg


def upright(reg, words, x, z, ink):
    """Words that read upwards."""
    part = Image.new("L", (round(20 * reg.sx), round(3.4 * reg.sx)))
    font = ImageFont.truetype(FONTS + "arial.ttf", round(2.1 * reg.sx))
    ImageDraw.Draw(part).text((part.width / 2, part.height / 2), words, font=font, fill=255, anchor="mm")
    part = part.rotate(90, expand=True)
    a, b = reg.p(x, z)
    reg.img.paste(ink, (round(a - part.width / 2), round(b - part.height / 2)), part)


# ---- The cartridge ---------------------------------------------------------------------------------------------------------

def label(game):
    """The cartridge's back: its label, with the maker's strip down its right side, and the arrow that points into the slot."""
    reg = View("label", C["cart"])
    x0, x1, d0, d1 = L.CART_LABEL
    top, bottom = 46.0 - d0, 46.0 - d1
    reg.rect_(x0, top, x1, bottom, C["letter"], r=1.4)
    strip = x1 - 5.6
    a, b, c, d = reg.box(x0 + 0.5, top - 0.5, strip, bottom + 0.5)
    reg.img.paste(ImageOps.fit(game.keyart, (round(c - a), round(d - b)), Image.LANCZOS, centering=(0.5, 0.4)), (round(a), round(b)))
    k = min((c - a) * 0.88 / game.logo.width, (d - b) * 0.42 / game.logo.height)
    logo = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
    reg.img.alpha_composite(logo, (round((a + c - logo.width) / 2), round(b + 1.2 * reg.sy)))
    size, middle = 0.56, (top + bottom) / 2
    reg.word(L.lettering("gamecom"), C["ink"], lambda x, z: ((strip + x1) / 2 - (z - 104.2) * size, middle + (x + 0.5) * size))
    reg.line([(17.0, 11.6), (24.0, 11.6), (20.5, 8.0), (17.0, 11.6), (24.0, 11.6)], shade(C["cart"], 0.25), 0.4)
    return reg


def end(game):
    reg = Region(L.REGIONS["end"], *L.CART_END, C["cart"])
    reg.rect_(3.4, 2.6, 37.6, 8.4, C["letter"], r=0.8)
    a, b, c, d = reg.box(3.8, 3.0, 37.2, 8.0)
    reg.img.paste(ImageOps.fit(game.keyart, (round(c - a), round(d - b)), Image.LANCZOS, centering=(0.5, 0.3)), (round(a), round(b)))
    k = min((c - a) * 0.8 / game.logo.width, (d - b) * 0.86 / game.logo.height)
    logo = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
    reg.img.alpha_composite(logo, (round((a + c - logo.width) / 2), round((b + d - logo.height) / 2)))
    return reg


# ---- The display -----------------------------------------------------------------------------------------------------------

def _pane_light():
    """What the touch screen over the LCD does to it: its fine lines, and the frame's shadow along the top and the left."""
    w, h = L.VIDEO
    light = np.ones((h, w))
    step, (x0, y0) = L.ZONE * L.SCALE, L.LCD_AT
    down, across = np.arange(h)[:, None], np.arange(w)[None]
    for from_, at in ((x0 + 4 * L.SCALE, across), (y0, down)):
        off_line = (at - from_ + step / 2) % step - step / 2                     # soft and wide: a sharp one broke into dashes in the grid
        light = light * (1 - 0.024 * np.exp(-(off_line / 2.0) ** 2))
    return (light * (1 - 0.34 * np.exp(-down / 4.0)) * (1 - 0.22 * np.exp(-across / 3.5)))[..., None]


LIGHT = _pane_light().astype(np.float32)


def pane(lcd, ground):
    """The `video` material's picture: the LCD (an array of LCD colours) in the middle of the pane, under the touch screen."""
    x, y = L.LCD_AT
    whole = np.empty((L.VIDEO[1], L.VIDEO[0], 3), np.float32)
    whole[:] = ground
    big = np.repeat(np.repeat(lcd, L.SCALE, 0), L.SCALE, 1)
    whole[y:y + big.shape[0], x:x + big.shape[1]] = big
    return Image.fromarray(np.clip(whole * LIGHT * np.array(L.LCD_CAST, np.float32) + 0.5, 0, 255).astype(np.uint8))


def off():
    ground = np.array(rgb(L.LCD_OFF), np.float32)
    return pane(np.broadcast_to(ground, (L.LCD[1], L.LCD[0], 3)), ground)


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    game = S.made_up(*L.MADE_UP, made_up)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["shell"])
    for reg in (face(), back(), label(game), end(game)):
        reg.paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 26, y - 26, x + 25, y + 25], fill=C[name])
    image.save(os.path.join(out, "gamecom_print.png"), optimize=True)
    off().save(os.path.join(out, "gamecom_still.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
