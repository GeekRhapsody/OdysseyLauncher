"""The ZX Spectrum's and its television's printing, for the console theme's ZX Spectrum model
(tools/console-models/zx_spectrum.py).

Draws its one atlas, zx_spectrum_print.png, its regions as zx_spectrum_layout.py places them: `top`, the computer from
above in millimetres, its ends unfolded, as the model's UVs map it (the black plate with its words and the flash, which
runs on down the right end; the keys' tops; the hump, grained, with the moulded sinclair and ZX Spectrum); the
television's front; the computer's back, with the words over its openings; the television's wood grain; and the swatches.
The legends' places are the photographs'; their type is Arial Bold, close to the real one, sinclair is the real logo
(sinclair_logo.svg, public domain). It also keeps the television's first frame, zx_spectrum_screen.png, for the glass's
still. Run it with the system Python (Pillow, numpy; and ImageMagick for the logo):

    python tools/console-models/zx_spectrum_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zx_spectrum_layout as L  # noqa: E402
import zx_spectrum_screens as screens  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

BOLD = "arialbd.ttf"
CONDENSED = 0.955                               # the real words' width against Arial Bold's, measured on eleven of them


# ---- Words -------------------------------------------------------------------------------------------------------------

def words(reg, text, x, y, capitals, fill, anchor="l", across=CONDENSED, face=BOLD, width=None):
    """A line of type by its capitals' height: its left end, middle or right end at x, its baseline at y (both in the
    region's units, down from its top), squeezed across, or to a width."""
    size = 400
    font = ImageFont.truetype(FONTS + face, size)
    x0, y0, x1, y1 = font.getbbox(text, anchor="ls")
    tall = -font.getbbox("H", anchor="ls")[1]
    pad = 8
    piece = Image.new("L", (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), 0)
    ImageDraw.Draw(piece).text((pad - x0, pad - y0), text, font=font, fill=255, anchor="ls")
    ky = capitals / tall * reg.sy
    kx = width / (x1 - x0) * reg.sx if width else capitals / tall * across * reg.sx
    w, h = max(1, round(piece.width * kx)), max(1, round(piece.height * ky))
    piece = piece.resize((w, h), Image.LANCZOS)
    px, py = reg.p(x, y)
    left = px - {"l": pad * kx, "m": w / 2, "r": w - pad * kx}[anchor]
    ink = fill if isinstance(fill, tuple) else rgb(fill)
    reg.img.paste(ink + (255,), (round(left), round(py - (pad - y0) * ky)), piece)


def arrow(reg, x, y, way, fill):
    """One of the cursor keys' outlined arrows over 5 to 8, its middle at (x, y)."""
    dx, dy = {"<": (-1, 0), ">": (1, 0), "^": (0, -1), "v": (0, 1)}[way]
    long = 2.1 if dx else 1.0
    shape = [(1.0, 0.0), (0.05, 1.0), (0.05, 0.45), (-1.0, 0.45), (-1.0, -0.45), (0.05, -0.45), (0.05, -1.0)]
    points = [(x + a * long * dx - b * 0.95 * dy * (2.0 if dy else 1), y + a * long * dy + b * 0.95 * dx) for a, b in shape]
    reg.line(points + points[:2], rgb(fill), 0.32)


# ---- The computer's top ------------------------------------------------------------------------------------------------

def at(x, y):
    """A point of the computer, seen from above, in the region's millimetres."""
    return x + L.TOP_WIDTH / 2, L.DEPTH - y


def flash(reg):
    f = L.FLASH
    for k, colour in enumerate(L.COLOURS["flash"]):
        a = f["x"] + k * f["width"]
        reg.poly([at(a + f["slope"] * y + d, y) for y, d in ((0, 0), (0, f["width"]), (L.DEPTH, f["width"]), (L.DEPTH, 0))],
                 rgb(colour))


def legends(reg):
    """The words on the plate round the keys, and the colours' names over the digits."""
    c = L.COLOURS
    for colour, x, y, row in L.WORDS:
        row = ["~", "|", "\\", "{", "}", "CIRCLE", "VAL $", "SCREEN $", "ATTR"] if row.startswith("~") else row.split("|")
        for k, word in enumerate(row):
            words(reg, word.replace(" $", "\u2009$"), *at(x + k * L.WORD_PITCH, y), L.CAPITALS, c[colour])
    for word, x in L.EDIT_WORDS:
        px, py = at(x, L.EDITS_AT)
        if len(word) == 1:
            arrow(reg, px + 2.2, py - 0.9, word, c["white"])
        else:
            words(reg, word.replace(" ", "\u2009"), px, py, L.CAPITALS, c["white"])
    for name, x in L.COLOUR_WORDS:
        px, py = at(x, L.COLOURS_AT)
        if name == "BLACK":
            reg.rect_(px - 1.2, py - 2.5, px + 9.9, py + 0.5, rgb(c["white"]))
            words(reg, name, px, py, 1.9, (20, 20, 22), face="arial.ttf", width=8.7)
        else:
            words(reg, name, px, py, L.CAPITALS, c[name.lower()])


def key_top(reg, name, x, y, w):
    """A key's top: its hole's edge in the plate, its colour, and its legends."""
    c, d = L.COLOURS, L.KEY["depth"]
    a, b = at(x, y)
    face, edge, white, red = rgb(c["key"]), shade(rgb(c["key"]), -0.18), rgb(c["white"]), shade(rgb(c["red"]), 0.06)
    reg.rect_(a - w / 2 - 0.65, b - d / 2 - 0.65, a + w / 2 + 0.65, b + d / 2 + 0.6, shade(rgb(c["plate"]), 0.10), r=2.3)
    reg.rect_(a - w / 2 - 0.45, b - d / 2 - 0.45, a + w / 2 + 0.45, b + d / 2 + 0.45, (6, 6, 7), r=2.1)
    reg.rect_(a - w / 2, b - d / 2, a + w / 2, b + d / 2, edge, r=L.KEY["radius"])
    reg.rect_(a - w / 2 + 0.7, b - d / 2 + 0.6, a + w / 2 - 0.7, b + d / 2 - 0.8, face, r=1.3)
    if name in L.WIDE:
        lines = dict(enter=[("ENTER", 1.0, 2.0, white)], caps_shift=[("CAPS", -0.35, 2.75, white), ("SHIFT", 3.05, 2.75, white)],
                     symbol_shift=[("SYMBOL", -0.4, 2.05, red), ("SHIFT", 2.7, 2.05, red)],
                     space=[("BREAK", -0.85, 1.95, white), ("SPACE", 3.0, 2.95, white)])[name]
        for text, down, tall, ink in lines:
            words(reg, text, a, b + down, tall, ink, "m")
        return
    symbol = L.SYMBOLS[name.upper()]
    if name.isdigit():
        words(reg, name, a - 5.6, b + 1.3, 3.55, white)
        if name == "0":                                                                       # its zero is crossed through
            reg.line([(a - 5.0, b + 0.5), (a - 3.6, b - 1.45)], white, 0.42)
        if name in L.BLOCKS:
            reg.rect_(a + 0.95, b - 4.0, a + 3.9, b - 1.6, white)
            for q, on in enumerate(L.BLOCKS[name]):
                if on == "0":
                    x0, y0 = a + 1.2 + 1.225 * (q % 2), b - 3.75 + 0.95 * (q // 2)
                    reg.rect_(x0, y0, x0 + 1.225, y0 + 0.95, face)
        words(reg, symbol, a + 2.4, b + 3.4 if symbol != "_" else b + 1.4, 2.1, red, "m",
              width=3.6 if symbol == "_" else None)
        return
    words(reg, name.upper(), a - 6.15, b + 0.05, 3.6, white)
    words(reg, L.KEYWORDS[name.upper()], a + 4.95, b + 3.35, L.CAPITALS, white, "r")
    small = len(symbol) > 1 and symbol.isalpha()
    words(reg, symbol, a + 4.75, b - (0.95 if small else 0.55 if symbol != "," else 0.9), 1.7 if small else 2.35, red, "r")


def grain(image, box, amount, seed):
    """A moulded plastic's fine grain over part of a region, the same on every run."""
    piece = image.crop(box)
    rng = np.random.default_rng(seed)
    noise = Image.fromarray((rng.random((piece.height // 2 + 1, piece.width // 2 + 1)) * 255).astype(np.uint8))
    noise = np.asarray(noise.resize(piece.size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.0)), float) - 127.5
    pixels = np.asarray(piece.convert("RGB"), float) + noise[..., None] * amount / 40
    image.paste(Image.fromarray(pixels.clip(0, 255).astype(np.uint8)).convert("RGBA"), box[:2])


def hump(reg):
    """The hump, back from the slope's foot: grained, the moulded name in smooth relief, ZX Spectrum printed."""
    c = rgb(L.COLOURS["case"])
    foot = L.slope_y(L.plate_z(L.SLOPE_AT[0]))
    reg.rect_(0, 0, L.TOP_WIDTH, L.DEPTH - foot, c)
    grain(reg.img, (0, 0, reg.img.width, round(reg.p(0, L.DEPTH - foot)[1])), 7, 48)
    x, y, w = L.SINCLAIR
    wide = round(w * reg.sx)
    logo = mask("sinclair_logo.svg", round(wide * 519.3 / 3840)).resize((wide, round(w * 519.3 / 3840 * reg.sy)), Image.LANCZOS)
    px, py = reg.p(*at(x, y))
    left, top = round(px), round(py) - logo.height
    for dx, dy, ink in ((0.24, 0.24, shade(c, -0.55)), (-0.2, -0.2, shade(c, 0.34)), (0, 0, shade(c, 0.17))):
        reg.img.paste(ink + (255,), (round(left + dx * reg.sx), round(top + dy * reg.sy)), logo)
    for word, a, b in L.NAME:
        words(reg, word, *at(a, L.NAME_AT[0]), L.NAME_AT[1], (238, 240, 242), width=b - a)


def top():
    reg = Region(L.REGIONS["top"], L.TOP_WIDTH, L.DEPTH + 4.2, rgb(L.COLOURS["plate"]))
    flash(reg)
    legends(reg)
    for name, (x, y, w) in L.keys().items():
        key_top(reg, name, x, y, w)
    hump(reg)
    return reg


# ---- The computer's back -----------------------------------------------------------------------------------------------

def back():
    """The back seen from behind: its left is the computer's right."""
    tall = 34.0
    reg = Region(L.REGIONS["back"], L.WIDTH, tall, rgb(L.COLOURS["case"]))
    reg.rect_(0, tall - 12.75, L.WIDTH, tall - 12.45, shade(rgb(L.COLOURS["case"]), -0.35))      # where the shells meet
    for text, x, z in L.PORT_WORDS:
        words(reg, text, L.WIDTH / 2 - x, tall - z, 2.5, (150, 46, 36), "m", across=1.05)
    return reg


# ---- The television ----------------------------------------------------------------------------------------------------

def television():
    """Its front at its full size: the grey frame, the dark mask, the red line and the strip of controls."""
    T, c = L.TV, L.COLOURS
    w, h = T["width"], T["height"]
    grey = tuple(round(v * k) for v, k in zip(rgb(c["frame"]), screens.NEUTRAL))                # as the picture is
    reg = Region(L.REGIONS["tv"], w, h, grey)

    def p(x, z):
        return x + w / 2, h - z

    def panel(x0, x1, z0, z1, colour, r=0.0):
        a, b = p(x0, z1)
        reg.rect_(a, b, a + x1 - x0, b + z1 - z0, colour, r=r)
    half, z0, z1 = T["mask"]
    panel(-half - 1.6, half + 1.6, z0 - 1.6, z1 + 1.6, shade(grey, -0.45))
    panel(-half, half, z0, z1, rgb(c["mask"]))
    panel(-190, 190, T["line"] - 2.6, T["line"] + 1.0, (46, 44, 44))
    panel(-172, 172, T["line"] - 0.6, T["line"] + 0.7, rgb(c["red"]))
    panel(-165.5, -133.5, 15.0, 44.0, shade(grey, -0.10), r=2.0)
    panel(-131.5, T["keypad"][0] - 2.0, 15.0, 44.0, shade(grey, 0.07), r=2.0)
    x0, x1, z0, z1 = T["keypad"]
    panel(x0, x1, z0, z1, (34, 33, 33))
    first, step = T["keys_x"]
    for row, z in enumerate(T["keys_z"]):
        for k in range(5):
            panel(first + step * k - 5.2, first + step * k + 5.2, z - 2.4, z + 2.4, (78, 77, 75), r=1.6)
            words(reg, str((row * 5 + k + 1) % 10), *p(first + step * k, z + 3.4), 3.0, (190, 188, 184), "m")
    panel(*T["window"], z0 + 3.0, z1 - 3.0, (14, 9, 9), r=1.0)                                  # the channel's window, blank
    for z, way in ((37.5, 1), (23.5, -1)):
        x = T["rocker"]
        reg.poly([p(x - 8.0, z - 3.4 * way), p(x + 8.0, z - 3.4 * way), p(x, z + 3.8 * way)], (96, 94, 92))
    return reg


def wood():
    """The cabinet's printed wood: fine grain running up it, a few darker streaks."""
    _, _, w, h = L.REGIONS["wood"]
    rng = np.random.default_rng(14848)
    across = np.zeros(w)
    for cells, amount in ((9, 0.16), (24, 0.24), (70, 0.30), (170, 0.24)):
        across += np.interp(np.arange(w), np.linspace(0, w, cells + 1), rng.random(cells + 1) - 0.5) * amount
    y, x = np.mgrid[0:h, 0:w]
    sway = 5.0 * np.sin(y / 97.0 + 1.0) + 3.0 * np.sin(y / 41.0 + x / 150.0)
    tone = np.interp((x + sway) % w, np.arange(w), across)
    pixels = np.array(rgb(L.COLOURS["wood"]), float) * (1 + 0.75 * tone)[..., None]
    return Image.fromarray(pixels.clip(0, 255).astype(np.uint8))


# ---- The atlas ---------------------------------------------------------------------------------------------------------

def atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), rgb(L.COLOURS["case"]))
    for drawn in (top(), back(), television()):
        drawn.paste(image)
    image.paste(wood(), L.REGIONS["wood"][:2])
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        colour = rgb(L.COLOURS[name])
        d.rectangle([x - 30, y - 30, x + 30, y + 30], fill=shade(colour, -0.2) if name == "key" else colour)     # its sides
    return image


def main(made_up_dir, out):
    os.makedirs(out, exist_ok=True)
    still = screens.Screens(made_up_dir).frame(0)
    for name, image in (("zx_spectrum_print.png", atlas()), ("zx_spectrum_screen.png", still)):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
