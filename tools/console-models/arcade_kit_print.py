"""The arcade cabinets' printing kit, for Pillow (arcade_kit.py says what the kit is and what it reads from a card's layout): a region of the print
drawn in its face's own millimetres, SEGA's mark (sega_logo.svg, public domain), a band of cloudy colour for a control panel's overlay, and the
words and the edges of a screen's picture.
"""

import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arcade_kit import swatch  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

SEGA_BLUE = (24, 84, 200)


def font(name, size):
    return ImageFont.truetype(FONTS + name, round(size))


class Face(Region):
    """A region of the layout L's print, drawn in its face's own millimetres (L.VIEWS): x to the right, v up."""

    def __init__(self, L, name, ground):
        self.x0, self.x1, self.v0, self.v1 = L.VIEWS[name]
        super().__init__(L.REGIONS[name], self.x1 - self.x0, self.v1 - self.v0, ground + (255,))

    def at(self, x, v):
        return (x - self.x0, self.v1 - v)

    def px(self, x, v):
        return self.p(*self.at(x, v))

    def area(self, points, fill):
        self.poly([self.at(*q) for q in points], fill)

    def box_(self, x0, x1, v0, v1, fill, r=0.0):
        self.rect_(*self.at(x0, v1), *self.at(x1, v0), fill, r=r)

    def dot(self, x, v, r, fill):
        self.circle(*self.at(x, v), r, fill)

    def soft(self, points, colour, blur, strength=1.0):
        """A shape with soft edges, blur millimetres wide."""
        cover = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(cover).polygon([self.px(*q) for q in points], fill=round(255 * strength))
        self.img.paste(colour + (255,), (0, 0), cover.filter(ImageFilter.GaussianBlur(blur * self.sx)))

    def seam(self, points, colour, width):
        self.draw.line([self.px(*q) for q in points], fill=colour, width=max(1, round(width * self.sx)), joint="curve")

    def cut(self, points):
        cover = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(cover).polygon([self.px(*q) for q in points], fill=255)
        return cover

    def stamp(self, image, x, v, width, over=None):
        """A picture (RGBA), width across, its middle at (x, v), kept inside the shape over."""
        size = (round(width * self.sx), round(width * image.height / image.width * self.sy))
        layer = self.layer()
        cx, cy = self.px(x, v)
        layer.paste(image.resize(size, Image.LANCZOS), (round(cx - size[0] / 2), round(cy - size[1] / 2)))
        if over is not None:
            blank = self.layer()
            blank.paste(layer, (0, 0), over)
            layer = blank
        self.over(layer)


def sega(colour=SEGA_BLUE, outline=(250, 250, 250)):
    """SEGA's mark in its colour, with a pale line round it, as a picture."""
    ink = mask("sega_logo.svg", 200)
    cover = Image.new("L", (ink.width + 40, ink.height + 40), 0)
    cover.paste(ink, (20, 20))
    out = Image.new("RGBA", cover.size, outline + (0,))
    out.putalpha(cover.filter(ImageFilter.MaxFilter(25)))
    top = Image.new("RGBA", cover.size, colour + (0,))
    top.putalpha(cover)
    return Image.alpha_composite(out, top)


def sunset(w, h, stops, seed, streak=7.0):
    """A band of cloudy colour, our own: stops of (height 0 at the foot to 1, colour), pulled out sideways by noise."""
    rng = np.random.default_rng(seed)
    noise = np.zeros((h, w))
    for k, size in enumerate((4, 8, 16, 32)):
        grid = Image.fromarray((rng.random((size + 1, max(2, round(size * w / h / streak)) + 1)) * 255).astype("uint8"))
        noise += np.asarray(grid.resize((w, h), Image.BICUBIC), float) / 255 / 2 ** k
    noise = (noise - noise.mean()) / noise.std()
    level = np.clip(np.linspace(1, 0, h)[:, None] + 0.045 * noise, 0, 1)
    at = [s[0] for s in stops]
    return Image.fromarray(np.stack([np.interp(level, at, [s[1][c] for s in stops]) for c in range(3)], -1).clip(0, 255).astype("uint8"))


def swatches(L, image):
    d = ImageDraw.Draw(image)
    for name, colour in L.COLOURS.items():
        x, y = swatch(L, name)
        d.rectangle([x - 16, y - 16, x + 15, y + 15], fill=colour)


class Glass:
    """A screen's picture, size pixels, drawn at twice its size (SS) and shrunk. Its lines must be two video pixels thick or more: the launcher
    doesn't smooth a video it shrinks."""

    SS = 2

    def __init__(self, size):
        self.size = size

    def centred(self, d, text, y, size, fill, edge=None, name="arialbd.ttf", x=None, anchor="mm", thick=2):
        """Text on the Pillow draw d, in the picture's pixels, its middle at (x, y) (x the picture's middle unless it's given)."""
        x = self.size[0] / 2 if x is None else x
        d.text((x * self.SS, y * self.SS), text, font=font(name, size * self.SS), fill=fill, anchor=anchor, stroke_width=thick * self.SS if edge else 0,
               stroke_fill=edge)

    def small(self, img):
        return img.resize(self.size, Image.LANCZOS)

    def framed(self, img):
        """The picture as the tube shows it: its corners dark and round, so that none of it runs to the edge of its glass."""
        (w, h), ss = self.size, self.SS
        mask = Image.new("L", (w * ss, h * ss), 0)
        ImageDraw.Draw(mask).rounded_rectangle([3 * ss, 3 * ss, (w - 3) * ss - 1, (h - 3) * ss - 1], radius=16 * ss, fill=255)
        return ImageChops.multiply(img, Image.merge("RGB", [self.small(mask)] * 3))
