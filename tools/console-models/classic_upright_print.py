"""The printing kit of the golden age's upright cabinets, for Pillow (arcade_midway_print.py and mame_print.py): their artwork's figures, cut from paintings on
green, and its lettering, each letter with a coloured ghost of itself to one side and another to the other, set along an arc as their side art was. It adds to
arcade_kit_print.py's Face, a region drawn in its own millimetres.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arcade_kit_print import font  # noqa: E402

INK = (16, 16, 18)
SS = 4                                         # how much larger a letter is drawn than it's printed


def cast(path, across=2, down=2):
    """The figures of a sheet painted on green, left to right and down, as pictures with nothing round them."""
    rgb = np.asarray(Image.open(path).convert("RGB"), float)
    h, w = rgb.shape[:2]
    green = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    cover = np.clip((150 - green) / 90, 0, 1)
    rgb[..., 1] = np.minimum(rgb[..., 1], np.maximum(rgb[..., 0], rgb[..., 2]) + 6)           # no green left along the edges
    sheet = np.dstack([rgb, cover * 255]).clip(0, 255).astype("uint8")
    out = []
    for k in range(across * down):
        x, y = k % across, k // across
        cell = sheet[y * h // down:(y + 1) * h // down, x * w // across:(x + 1) * w // across]
        ys, xs = np.where(cell[..., 3] > 128)
        out.append(Image.fromarray(cell[ys.min():ys.max() + 1, xs.min():xs.max() + 1]))
    return out


def lifted(path, ground, reach=46.0):
    """A painting on a plain coloured ground, the ground taken away."""
    rgb = np.asarray(Image.open(path).convert("RGB"), float)
    away = np.abs(rgb - np.array(ground, float)).max(-1)
    cover = np.clip((away - reach) / 40, 0, 1)
    pieces, count = ndimage.label(cover > 0.3)
    sizes = ndimage.sum(cover > 0.3, pieces, range(1, count + 1))
    cover[np.isin(pieces, [k + 1 for k, size in enumerate(sizes) if size < 60])] = 0          # specks of the ground's own grain
    return Image.fromarray(np.dstack([rgb, cover * 255]).clip(0, 255).astype("uint8"))


def letter(ch, face, size, fill, left, right, rim=0.035, shift=0.085):
    """A letter size pixels high on a square twice that, its middle on the square's: its colour inside a dark edge, over a ghost of it up to the left in one
    colour and down to the right in another."""
    side = round(size * 2)
    img = Image.new("RGBA", (side * SS, side * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(face, size * SS * 1.3)
    thick, move = max(1, round(size * SS * rim)), size * SS * shift
    for colour, way in ((left, -1), (right, 1), (fill, 0)):
        d.text((side * SS / 2 + way * move, side * SS / 2 + way * move * 0.8), ch, font=f, fill=colour, anchor="mm", stroke_width=thick, stroke_fill=INK)
    return img.resize((side, side), Image.LANCZOS)


def spaced(text, face, gap=0.06):
    """Where each letter's middle falls along a line, and the line's length, in letters' heights."""
    f, at, places = font(face, 130), 0.0, []
    for ch in text:
        wide = f.getlength(ch) / 100
        places.append(at + wide / 2)
        at += wide + gap
    return places, at - gap


def arched(reg, text, face, high, middle, radius, grow=0.0, **colours):
    """Words along an arc of a region: high mm letters, their middles on a circle of radius mm about middle; grow makes the outer letters larger (or smaller, below 0) than the middle's."""
    places, length = spaced(text, face)
    for ch, at in zip(text, places):
        if ch == " ":
            continue
        share = (at - length / 2) * high
        a = share / radius
        size = high * (1 + grow * (2 * share / (length * high)) ** 2)
        tile = letter(ch, face, size * reg.sy, **colours).rotate(-math.degrees(a), Image.BICUBIC)
        reg.stamp(tile, middle[0] + radius * math.sin(a), middle[1] + radius * math.cos(a), size * 2)


def arc(reg, middle, radius, a0, a1, colour, width, steps=40):
    """A line along a circle about middle, from a0 to a1 degrees clockwise from its top."""
    spots = [math.radians(a0 + (a1 - a0) * k / steps) for k in range(steps + 1)]
    reg.seam([(middle[0] + radius * math.sin(a), middle[1] + radius * math.cos(a)) for a in spots], colour, width)


def board(reg, colour, strength=0.13):
    """A painted board over a whole region, with a slow light down it from its upper front corner: the launcher lights a flat face all over alike."""
    w, h = reg.img.size
    across, down = np.linspace(0, 1, w)[None, :], np.linspace(0, 1, h)[:, None]
    light = 1.02 - strength * across - strength * 0.9 * down - 0.02 * np.cos((across + down * 1.3) * 5.0)
    rgb = np.array(colour, float) * light[..., None]
    reg.img.paste(Image.fromarray(rgb.clip(0, 255).astype("uint8")), (0, 0))


def plate(reg, text, x, v, wide, high, face="ariblk.ttf", ground=(246, 246, 242), ink=INK, rim=3.0, share=0.60):
    """A rounded plate with a dark edge and a word on it."""
    reg.box_(x - wide / 2 - rim, x + wide / 2 + rim, v - high / 2 - rim, v + high / 2 + rim, INK, r=high / 2 + rim)
    reg.box_(x - wide / 2, x + wide / 2, v - high / 2, v + high / 2, ground, r=high / 2)
    size = high * share
    size *= min(1.0, wide * 0.84 / (font(face, 100).getlength(text) / 100 * size))
    reg.text(text, face, size, *reg.at(x, v), ink)


def badge(reg, picture, x, v, r, ground, rings, share=1.5, drop=0.0):
    """A round badge: rings of (radius, colour) from the outside in, a ground, and a figure inside it, share of its radius wide and dropped by a share of it."""
    for size, colour in rings:
        reg.dot(x, v, size, colour)
    reg.dot(x, v, r, ground)
    cover = Image.new("L", reg.img.size, 0)
    cx, cy = reg.px(x, v)
    ImageDraw.Draw(cover).ellipse([cx - r * reg.sx, cy - r * reg.sy, cx + r * reg.sx, cy + r * reg.sy], fill=255)
    reg.stamp(picture, x, v - drop * r, r * share, cover)


def glow(reg, colour):
    """A lit sheet: brightest along the lamp behind its middle."""
    w, h = reg.img.size
    down = np.abs(np.linspace(-1, 1, h))[:, None, None]
    rgb = np.asarray(reg.img.convert("RGB"), float) * (1.0 - 0.16 * down ** 2) + np.array(colour, float) * 0.03
    reg.img.paste(Image.fromarray(rgb.clip(0, 255).astype("uint8")), (0, 0))


def worn(reg, blur=0.4):
    """Takes the hardest edge off small print, blur millimetres wide."""
    reg.img = reg.img.filter(ImageFilter.GaussianBlur(blur * reg.sx))
    reg.draw = ImageDraw.Draw(reg.img)
