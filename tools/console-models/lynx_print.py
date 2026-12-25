"""The Atari Lynx II card's printing, for the console theme's Lynx model (lynx.py). lynx_layout.py has the measurements and
where each part is in the textures.

Writes four images into a folder:
- lynx_panel.png: the black panel's printing (LYNX, ATARI, the keys' names and brackets, all the console's own shapes from
  lynx_lettering.svg) and the glossy parts' swatches;
- lynx_case.png: the game card's label side (a made-up game from tools/made-up-games under a LYNX band, its contacts at its
  foot), the two moulded labels on the back, the words along the top edge and the case's swatches;
- lynx_glass.png: the window's clear pane, how much it hides in its alpha: nearly nothing, but where it catches the light;
- lynx_screen.png: the LCD switched off and the power light out, the texture of the model's `video` material and the first
  and last frames of its video (lynx_video.py).

Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system Python (Pillow, numpy,
scipy):

    python tools/console-models/lynx_print.py artifacts/made-up-games artifacts/lynx
"""

import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lynx_layout as L  # noqa: E402
from arcade_print import Game  # noqa: E402
from game_gear_print import FONTS, mix, paste, rgb, shade  # noqa: E402

SS = 4                                         # supersampling while drawing
C = {name: rgb(value) for name, value in L.COLOURS.items()}


class Face:
    """A region drawn in millimetres: x across from x0, z up to z1 at its top; supersampled."""

    def __init__(self, size, span, fill, ss=SS):
        self.size, (self.x0, self.x1, self.z0, self.z1) = size, span
        self.img = Image.new("RGB", (size[0] * ss, size[1] * ss), fill)
        self.draw = ImageDraw.Draw(self.img)
        self.sx, self.sz = size[0] * ss / (self.x1 - self.x0), size[1] * ss / (self.z1 - self.z0)

    def p(self, x, z):
        return (x - self.x0) * self.sx, (self.z1 - z) * self.sz

    def rect(self, x0, z0, x1, z1, fill):
        self.draw.rectangle([*self.p(x0, z1), *self.p(x1, z0)], fill=fill)

    def line(self, points, fill, width):
        self.draw.line([self.p(*q) for q in points], fill=fill, width=max(1, round(width * self.sx)), joint="curve")

    def shape(self, loops, fill, place=lambda x, z: (x, z)):
        """Outlines filled even-odd, so that a letter's holes stay open. fill: a colour, or a picture the face's size."""
        ink = Image.new("L", self.img.size, 0)
        for loop in loops:
            layer = Image.new("L", self.img.size, 0)
            ImageDraw.Draw(layer).polygon([self.p(*place(x, z)) for x, z in loop], fill=255)
            ink = ImageChops.difference(ink, layer)
        self.img.paste(fill if isinstance(fill, Image.Image) else Image.new("RGB", self.img.size, fill), (0, 0), ink)

    def text(self, s, font, cap, x, z, fill, anchor="mm"):
        """Text whose capitals are cap millimetres tall."""
        probe = ImageFont.truetype(FONTS + font, 400)
        top, bottom = probe.getbbox("H")[1], probe.getbbox("H")[3]
        face = ImageFont.truetype(FONTS + font, max(4, round(400 * cap * self.sz / (bottom - top))))
        self.draw.text(self.p(x, z), s, font=face, fill=fill, anchor=anchor)

    def image(self):
        return self.img.resize(self.size, Image.LANCZOS)


def swatches(atlas, places):
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in places.items():
        d.rectangle([x - 28, y - 28, x + 27, y + 27], fill=C[name])


# ---- The black panel -----------------------------------------------------------------------------------------------------

def panel():
    f = Face(L.REGIONS["panel"][2:], L.PANEL_SPAN, C["gloss"], ss=3)
    for name in ("lynx", "power", "on", "power2", "off", "backlight", "option1", "restart", "flip", "option2"):
        f.shape(L.lettering(name), C["orange"])
    f.shape(L.lettering("atari"), C["white"])
    for points in L.LINES:
        f.line(points, C["white"], L.LINE)
    return f.image()


# ---- The game card and the case ------------------------------------------------------------------------------------------

def card(game):
    """The card's label side: the lip's plastic, the LYNX band, the game's picture, its small print, the contacts."""
    w, h = L.CARD["size"]
    f = Face(L.CASE_REGIONS["card"][2:], (-w / 2, w / 2, 0.0, h), C["card"])
    z0, z1 = L.CARD["contacts"]
    f.rect(-w / 2 + 1.0, z0 - 0.3, w / 2 - 1.0, z1, (74, 68, 48))
    count = 34
    pitch = (w - 3.0) / count
    for k in range(count):
        x = -w / 2 + 1.5 + k * pitch
        f.rect(x + pitch * 0.14, z0, x + pitch * 0.86, z1, C["gold"])
    z0, z1 = L.CARD["label"]
    left, right = -w / 2 + 0.7, w / 2 - 0.7
    f.rect(left, z0, right, z1, (12, 12, 14))
    foot, head = 15.6, 40.0
    (a, b), (c, d) = f.p(left, head), f.p(right, foot)
    box = (round(c) - round(a), round(d) - round(b))
    art = game.keyart
    top = art.height * 0.54
    art = ImageOps.fit(art.crop((0, round(top), art.width, round(top + art.width * box[1] / box[0]))), box, Image.LANCZOS)
    f.img.paste(art, (round(a), round(b)))
    logo = game.logo
    k = min(box[0] * 0.8 / logo.width, box[1] * 0.5 / logo.height)
    logo = logo.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS)
    f.img.paste(logo, (round(a + (box[0] - logo.width) / 2), round(b + box[1] * 0.04)), logo)
    band(f, left, head, right, z1)
    for k, line in enumerate((f"{game.title} TM & © 1991 {game.publisher}.", "All rights reserved.   Video game card.")):
        f.text(line, "arial.ttf", 1.45, 0.0, 13.4 - 2.7 * k, (226, 226, 224))
    return f.image()


def band(f, left, z0, right, z1):
    """LYNX across the label's top, gold running to orange, its X red, with Atari's name standing at its left."""
    loops = L.lettering("lynx")
    x0, x1 = min(p[0] for q in loops for p in q), max(p[0] for q in loops for p in q)
    feet, heads = min(p[1] for q in loops for p in q), max(p[1] for q in loops for p in q)
    a, b, low, high = left + 5.6, right - 6.0, z0 + 1.5, z1 - 1.5
    place = lambda x, z: (a + (b - a) * (x - x0) / (x1 - x0), low + (high - low) * (z - feet) / (heads - feet))  # noqa: E731
    size, tall = f.img.size, round((high - low) * f.sz)
    start = round(f.p(0, high)[1])
    for red, top, bottom in ((False, (255, 226, 92), (240, 128, 30)), (True, (250, 120, 60), (206, 30, 26))):
        t = np.clip((np.arange(size[1]) - start) / tall, 0, 1)[:, None]
        rows = (np.array(top) * (1 - t) + np.array(bottom) * t).astype(np.uint8)
        ink = Image.fromarray(np.broadcast_to(rows[:, None, :], (size[1], size[0], 3)).copy())
        f.shape([q for q in loops if (min(p[0] for p in q) > 12.0) == red], ink, place)
    name = L.lettering("atari")
    n0, n1 = min(p[0] for q in name for p in q), max(p[0] for q in name for p in q)
    m0 = min(p[1] for q in name for p in q)
    k = (z1 - z0 - 1.4) / (n1 - n0)
    f.shape(name, (226, 226, 224), lambda x, z: (left + 3.4 - (z - m0) * k, z0 + 0.7 + (x - n0) * k))
    f.text("TM", "arial.ttf", 0.9, right - 3.0, high - 0.5, (226, 226, 224))


def moulded(name, lines, frame=None):
    """One of the back's labels: words standing out of its floor in the plastic's own colour, read from its foot up."""
    w, h = L.CASE_REGIONS[name][2:]
    z0, z1 = L.LABEL["z"]
    wide = L.LABEL["x"][1] - L.LABEL["x"][0]
    f = Face((h, w), (z0, z1, 0.0, wide), C["case"], ss=3)     # drawn lying down, then stood up
    lit, dark = shade(C["case"], 0.2), shade(C["case"], -0.4)
    for x, z, size, s in lines:
        for dx, dz, ink in ((0.09, -0.12, dark), (0.0, 0.0, lit)):
            f.text(s, "arialnb.ttf", size, z0 + x + dx, wide - z + dz, ink, anchor="lm")
    for points in frame or ():
        for dz, ink in ((-0.12, dark), (0.0, lit)):
            f.line([(z0 + x, wide - z + dz) for x, z in points], ink, 0.16)
    return f.image()


def label():
    lines = [(2.0, 2.3, 1.9, "ATARI  PAG-0401  9V DC 3.0W"), (8.0, 5.6, 1.35, "COMPLIES WITH THE LIMITS FOR A CLASS B"),
             (8.0, 7.7, 1.35, "COMPUTING DEVICE PURSUANT TO SUBPART J OF"), (8.0, 9.8, 1.35, "PART 15 OF FCC RULES.        U.S. PAT. PENDING"),
             (2.0, 12.9, 1.35, "ATARI CORPORATION, SUNNYVALE, CA 94089     MADE IN TAIWAN")]
    return moulded("label", lines, [[(1.6, 3.9), (62.0, 3.9)]]).rotate(90, expand=True)


def serial():
    lines = [(1.6, 5.2, 1.9, "SERIAL"), (1.6, 8.6, 1.9, "NUMBER")]
    return moulded("serial", lines, [[(18.0, 3.4), (62.0, 3.4), (62.0, 9.8), (18.0, 9.8), (18.0, 3.4)]]).rotate(-90, expand=True)


def top():
    """The words under the top edge's wheels and sockets, seen from above with the front at the region's top."""
    x0, x1, y0, y1 = L.TOP_SPAN
    f = Face(L.CASE_REGIONS["top"][2:], (x0, x1, -y1, -y0), C["case"])
    for word, x in L.WORDS:
        for dx, dz, ink in ((0.1, -0.14, shade(C["case"], -0.45)), (0.0, 0.0, shade(C["case"], 0.24))):
            f.text(word, "ARIALN.TTF", 2.3, -x + dx, -L.WORDS_Y + dz, ink)
    return f.image()


# ---- The glass and the screen ----------------------------------------------------------------------------------------------

def glass():
    """The clear pane: a broad faint sheen, and its edge catching the light, most down its sides."""
    w, h = L.GLASS_PX
    span = (-48.0, 48.0, -36.0, 36.0)
    mask = Image.new("L", (w * 2, h * 2), 0)
    at = lambda x, z: ((x - span[0]) / 96.0 * w * 2, (span[3] - z) / 72.0 * h * 2)  # noqa: E731
    ImageDraw.Draw(mask).polygon([at(x, z) for x, z in L.window(2.4)], fill=255)
    away = distance_transform_edt(np.asarray(mask) > 127) * 48.0 / w
    x, z = np.meshgrid(np.linspace(span[0], span[1], w * 2), np.linspace(span[3], span[2], h * 2))
    lean = np.clip((np.abs(x) - 36.0) / 6.0, 0.0, 1.0)
    edge = np.exp(-((away - 1.3) / 0.8) ** 2) * (0.04 + 0.26 * lean) + np.exp(-(away / 0.4) ** 2) * 0.16
    streak = np.abs(x - 0.55 * z + 23.0) < 11.0
    sheen = np.asarray(Image.fromarray(streak.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(9)), float) / 255
    alpha = np.clip(0.035 + edge + 0.03 * sheen, 0.0, 1.0)
    tint = [np.full(alpha.shape, level) for level in (232.0, 238.0, 246.0)]
    out = np.dstack([*tint, alpha * 255]).round().astype(np.uint8)
    return Image.fromarray(out, "RGBA").resize((w, h), Image.BOX)


def screen(picture=None, light=0.0):
    """The `video` material's picture: the LCD (picture: what it shows, 160 x 102, or None: off) and the power light."""
    img = Image.new("RGB", L.SCREEN_PX, C["lcd"])
    if picture is not None:
        big = picture.resize((L.LCD_PX[0] * 4, L.LCD_PX[1] * 4), Image.NEAREST).filter(ImageFilter.GaussianBlur(0.6))
        img.paste(big, (0, 0))
    x, y, half = L.LAMP_PX
    ImageDraw.Draw(img).rectangle([0, L.LCD_PX[1] * 4 + 6, img.width, img.height], fill=(0, 0, 0))
    ImageDraw.Draw(img).rectangle([x - half, y - 12, x + half, img.height], fill=mix(C["lamp"], C["lit"], light))
    return img


def main():
    made_up, folder = (os.path.abspath(a) for a in sys.argv[1:3])
    os.makedirs(folder, exist_ok=True)
    stem, system = L.MADE_UP
    game = Game(stem, made_up, system)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["gloss"])
    paste(atlas, L.REGIONS["panel"], panel())
    swatches(atlas, L.PANEL_SWATCHES)
    atlas.save(os.path.join(folder, "lynx_panel.png"), optimize=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for name, img in (("card", card(game)), ("label", label()), ("serial", serial()), ("top", top())):
        paste(atlas, L.CASE_REGIONS[name], img)
    swatches(atlas, L.CASE_SWATCHES)
    atlas.save(os.path.join(folder, "lynx_case.png"), optimize=True)
    glass().save(os.path.join(folder, "lynx_glass.png"), optimize=True)
    screen().save(os.path.join(folder, "lynx_screen.png"), optimize=True)
    print("Atari Lynx: panel, case, glass and screen")


if __name__ == "__main__":
    main()
