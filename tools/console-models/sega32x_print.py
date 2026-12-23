"""The Sega 32X's printing (sega32x_print.png), for the console theme's model (sega32x.py). sega32x_layout.py has the measurements
and where each part is in the atlas.

One image: the European badge (its dark brushed plate in a silver line, MEGA DRIVE over 32X, SEGA in the tab at its foot), the
sockets' plate at the back, the cartridge's label (a made-up game, Odyssey, in the European 32X labels' layout: the art, the yellow
corner ticks, MEGA DRIVE 32X over a blue burst with SEGA up its side) and swatches. The lettering is sega32x_layout.letters()',
SEGA's mark sega_logo.svg. The Mega Drive's own print is mega_drive_print.console_print(), for this card's turn. Run it with the
system Python (Pillow) and ImageMagick (SEGA's mark):

    python tools/console-models/sega32x_print.py <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sega32x_layout as L  # noqa: E402
from dreamcast_print import mask, stamp  # noqa: E402
from mega_drive_print import caps, console_print, odyssey_label, rgb, swatches  # noqa: E402
from psp_print import ship, space  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

SILVER = rgb(L.COLOURS["silver"])
YELLOW = (250, 208, 40)


def sega_mark():
    """SEGA's mark, without its registered sign."""
    word = mask("sega_logo.svg", 600)
    word.paste(0, (round(word.width * 0.934), 0, word.width, round(word.height * 0.19)))
    return word.crop(word.getbbox())


def lettering(size, place):
    """A mask of MEGA DRIVE over 32X; place(u, v) gives a point's pixel."""
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    for loop in L.letters():
        d.polygon([place(u, v) for u, v in loop], fill=255)
    return m


# ---- The badge -------------------------------------------------------------------------------------------------------

def badge():
    """The plate: brushed dark metal, so a little lighter than the plastic round it, lit from its top left."""
    u0, u1, v0, v1 = L.BADGE_VIEW
    reg = Region(L.REGIONS["badge"], u1 - u0, v1 - v0, SILVER)
    w, h = reg.img.size
    ys, xs = np.mgrid[0:h, 0:w]
    across, down = xs / w, ys / h
    grain = np.random.default_rng(7).normal(0.0, 1.0, (h + w) // 3 + 2)[((xs + ys * 0.55) / 3).astype(int)]
    shine = lambda at, wide: np.exp(-((across - at - 0.25 * down) / wide) ** 2)  # noqa: E731
    value = 30 + 15 * shine(0.30, 0.20) + 7 * shine(0.78, 0.12) + grain
    face = Image.fromarray(np.uint8(np.stack([value, value, value + 2], -1).clip(0, 255))).convert("RGBA")
    at = lambda u, v: reg.p(u - u0, v1 - v)  # noqa: E731

    # The face is the outline moved in by the line's width, which is wider along the top.
    outline = L.outline()
    inner = []
    for k, (u, v) in enumerate(outline):
        (a, b), (c, d) = outline[k - 1], outline[(k + 1) % len(outline)]
        n = math.hypot(c - a, d - b)
        rim = L.RIM[1] + (L.RIM[0] - L.RIM[1]) * min(1.0, max(0.0, (v - 20.0) / 12.0))
        inner.append((u + (d - b) / n * rim, v - (c - a) / n * rim))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon([at(*p) for p in inner], fill=255)
    reg.img.paste(face, (0, 0), m)

    lines = Image.new("L", (w, h), 0)
    ImageDraw.Draw(lines).line([at(*p) for p in L.TAB], fill=255, width=reg.width(0.72), joint="curve")
    white = Image.new("RGBA", (w, h), SILVER + (255,))
    reg.img.paste(white, (0, 0), ImageChops.multiply(lines, m))
    reg.img.paste(white, (0, 0), lettering((w, h), at))
    (u, v), height = L.MARK["at"], L.MARK["height"]
    stamp(reg, sega_mark(), u - u0, v1 - v, height, SILVER)
    return reg


# ---- The back --------------------------------------------------------------------------------------------------------

def rear():
    """The sockets' plate, seen from behind: A/V OUT, A/V IN and ADAPTOR, their names moulded under them."""
    (x0, x1), (z0, z1) = L.REAR["x"], L.REAR["z"]
    reg = Region(L.REGIONS["rear"], x1 - x0, z1 - z0, (30, 31, 33))
    for name, x, r in L.SOCKETS:
        px, py = x1 - x, z1 - L.SOCKET_Z
        reg.circle(px, py, r + 0.5, (72, 73, 77))
        reg.circle(px, py, r, (7, 7, 8))
        if name == "ADAPTOR":
            reg.circle(px, py, 3.4, (40, 41, 44))
            reg.circle(px, py, 2.4, (4, 4, 5))
            reg.circle(px, py, 0.8, (214, 196, 140))
        else:
            reg.circle(px, py, 4.9, (176, 178, 182))
            reg.circle(px, py, 4.4, (38, 39, 42))
            for row, count in ((-1.9, 3), (0.0, 4), (1.9, 3)):
                for k in range(count):
                    a = px + (k - (count - 1) / 2) * 1.9
                    reg.rect_(a - 0.55, py + row - 0.55, a + 0.55, py + row + 0.55, (6, 6, 7))
        caps(reg, name, 2.0, px, z1 - 12.6, (74, 75, 79), stretch=1.15)
    return reg


# ---- The cartridge's label -------------------------------------------------------------------------------------------

def label():
    x0, x1, z0, z1 = L.CART["label"]
    w, h = x1 - x0, z1 - z0
    reg = Region(L.REGIONS["label"], w, h, (14, 14, 22))
    art = space((900, 560)).convert("RGB")
    d = ImageDraw.Draw(art)
    ship(d, 280, 235, 5.4, "#FFFFFF", "#FFB23C")
    d.text((590, 78), "ODYSSEY", font=ImageFont.truetype(FONTS + "ariblk.ttf", 92), fill=YELLOW, anchor="mm", stroke_width=5,
           stroke_fill=(52, 22, 74))
    # The burst at the foot: blue wedges on black, lined in yellow; the art over it.
    top = h - 14.6
    reg.rect_(0, top, w, h, (10, 10, 16))
    middle = (w / 2 + 2.0, h - 6.0)
    for a0, a1 in ((150, 172), (188, 206), (-26, -8), (8, 30), (52, 74), (106, 128), (232, 250), (290, 308)):
        far = [(middle[0] + 60 * math.cos(math.radians(a)), middle[1] - 60 * math.sin(math.radians(a))) for a in (a0, a1)]
        reg.poly([middle] + far, (42, 62, 178))
        for p in far:
            reg.line([middle, p], YELLOW, 0.35)
    reg.rect_(0, 0, w, top, (14, 14, 22))
    a, b, c, e = reg.box(3.0, 1.5, w - 3.0, top)
    art = art.resize((round(c - a), round((c - a) * art.height / art.width)), Image.LANCZOS)
    reg.img.paste(art.crop((0, 0, art.width, round(e - b))), (round(a), round(b)))
    reg.rect_(0, top - 0.25, w, top + 0.25, YELLOW)

    # The yellow lines and ticks up both sides, and the lettering.
    for x in (2.0, w - 2.0):
        reg.line([(x, 1.5), (x, top)], YELLOW, 0.4)
        inwards = 1 if x < w / 2 else -1
        for k in range(3):
            for y in (3.0, top - 5.0):
                reg.line([(x, y + 1.3 * k), (x + inwards * 3.4, y + 1.3 * k)], YELLOW, 0.45)

    size, scale = reg.img.size, 1.17
    place = lambda grow: lambda u, v: reg.p(w / 2 + 2.0 + u * scale, h - 7.4 - (v - 24.2) * scale)  # noqa: E731
    word = lettering(size, place(0))
    reg.img.paste(Image.new("RGBA", size, (10, 10, 24, 255)), (0, 0), word.filter(ImageFilter.MaxFilter(7)))
    reg.img.paste(Image.new("RGBA", size, (240, 241, 245, 255)), (0, 0), word)
    mark = sega_mark().rotate(90, expand=True)
    stamp(reg, mark, 9.4, h - 7.3, 11.4, (244, 245, 248))
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), (36, 37, 39))
    for reg in (badge(), rear(), label()):
        reg.paste(image)
    swatches(ImageDraw.Draw(image), L.SWATCHES, L.COLOURS)
    path = os.path.join(out, "sega32x_print.png")
    image.save(path, optimize=True)
    odyssey_label(os.path.join(out, "megadrive_odyssey.png"))
    console_print(os.path.join(out, "megadrive_print.png"), os.path.join(out, "megadrive_odyssey.png"), L.YAW, L.PITCH)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
