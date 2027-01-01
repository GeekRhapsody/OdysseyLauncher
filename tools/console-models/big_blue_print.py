"""The two "Big Blue" cards' printing kit, for Pillow (cps1_print.py and cps2_print.py): CAPCOM's letters (capcom_logo.svg, public domain on Wikimedia
Commons) as the cabinets wear them, the coin door, which is the same on both, and the made-up games' logos and paintings. Each works on a Face
(arcade_kit_print.py), a region drawn in its own millimetres.
"""

import io
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arcade_kit_print import Face, font  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RED, YELLOW, INK = (206, 28, 32), (232, 218, 40), (18, 18, 20)


def drawn(svg, high):
    """An SVG as a picture (RGBA), high pixels high."""
    png = subprocess.run(["magick", "-background", "none", "-density", "300", os.path.join(HERE, svg), "-trim", "+repage", "-resize", f"x{high}", "png:-"],
                         check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA")


def capcom(letters=(255, 255, 255), edge=None, high=300):
    """CAPCOM's letters in one colour, on their edge in another or on nothing, without the mark of registration after them."""
    logo = drawn("capcom_logo.svg", high)
    logo = logo.crop((0, 0, round(logo.width * 0.945), high))
    rgba = np.asarray(logo, float)
    inner = np.clip((rgba[..., 0] - rgba[..., 2]) / 160.0, 0, 1) * rgba[..., 3]
    out = Image.new("RGBA", logo.size, (edge or letters) + (0,))
    if edge:
        out.putalpha(logo.getchannel("A"))
    face = Image.new("RGBA", logo.size, letters + (0,))
    face.putalpha(Image.fromarray(inner.astype("uint8")))
    out = Image.alpha_composite(out, face)
    return out.crop(out.getbbox())


def plate(reg, x0, x1, v0, v1, ground=RED, share=0.78, edge=INK, rim=2.5):
    """CAPCOM in white on a coloured plate with a dark edge."""
    if edge:
        reg.box_(x0 - rim, x1 + rim, v0 - rim, v1 + rim, edge)
    reg.box_(x0, x1, v0, v1, ground)
    reg.stamp(capcom(), (x0 + x1) / 2, (v0 + v1) / 2, (x1 - x0) * share)


def granite(reg, seed, pale, dark, grain=1.9, share=0.34):
    """Speckled stone over a whole region: dark flecks about grain millimetres across over share of a pale ground."""
    w, h = reg.img.size
    rng = np.random.default_rng(seed)
    flecks = np.zeros((h, w))
    for size, weight in ((grain, 1.0), (grain * 2.2, 0.55)):
        cells = Image.fromarray((rng.random((round(h / reg.sy / size) + 1, round(w / reg.sx / size) + 1)) * 255).astype("uint8"))
        flecks += np.asarray(cells.resize((w, h), Image.BICUBIC), float) * weight
    edge = np.quantile(flecks, share)
    cover = np.clip((edge - flecks) / 26.0 + 0.5, 0, 1)[..., None]
    soft = Image.fromarray((rng.random((9, 14)) * 255).astype("uint8")).resize((w, h), Image.BICUBIC)
    tone = 1.0 + (np.asarray(soft, float)[..., None] / 255 - 0.5) * 0.10
    rgb = (np.array(pale, float) * (1 - cover) + np.array(dark, float) * cover) * tone
    reg.img.paste(Image.fromarray(rgb.clip(0, 255).astype("uint8")), (0, 0))
    reg.draw = ImageDraw.Draw(reg.img)


def leaning(reg, picture, x, v, width, degrees):
    """A small picture, leaning, its middle at (x, v)."""
    turned = picture.convert("RGBA").rotate(degrees, Image.BICUBIC, expand=True)
    reg.stamp(turned, x, v, width * turned.width / picture.width)


def sign_plate(lines, size, ground, ink, name="arialbi.ttf", px=420, edge=INK):
    """A small printed plate, its words as large as its lines allow. size: its width and height, in any unit."""
    w, h = px, round(px * size[1] / size[0])
    img = Image.new("RGBA", (w, h), edge + (255,))
    d = ImageDraw.Draw(img)
    rim = round(px * 0.02)
    d.rectangle([rim, rim, w - rim - 1, h - rim - 1], fill=ground)
    row = h * 0.88 / len(lines)
    big = min(row * 0.98, min(w * 0.90 / font(name, 100).getlength(t) * 100 for t in lines))
    for k, text in enumerate(lines):
        d.text((w / 2, h * 0.06 + row * (k + 0.5)), text, font=font(name, big), fill=ink, anchor="mm")
    return img


def words(reg, x0, x1, v1, size, lines, ink=INK, name="arialbi.ttf"):
    """Lines of small print, size mm high, down from v1."""
    for k, text in enumerate(lines):
        f = font(name, size * reg.sy)
        if k == 0 and len(lines) > 1:
            f = font("arialbi.ttf", size * 1.15 * reg.sy)
        x, y = reg.px(x0, v1 - size * 1.28 * (k + 0.5))
        fit = min(1.0, (x1 - x0) * reg.sx / max(1.0, f.getlength(text)))
        if fit < 1.0:
            f = font("arialbi.ttf" if k == 0 and len(lines) > 1 else name, f.size * fit)
        reg.draw.text((x, y), text, font=f, fill=ink, anchor="lm")


def coin_door(reg, L):
    """The coin door: a black plastic frame and its two doors in it, over and under, the slots with their red windows, the returns and the locks' places."""
    (x0, x1), (z0, z1), r = L.DOOR["x"], L.DOOR["z"], L.DOOR["r"]
    high = z1 - z0
    edge, face, line, shine = (26, 26, 29), (19, 19, 22), (6, 6, 7), (66, 67, 73)
    reg.box_(x0 - 3, x1 + 3, z0 - 3, z1 + 3, line, r=r + 3)
    reg.box_(x0, x1, z0, z1, shine, r=r)
    reg.box_(x0 + 3, x1 - 3, z0 + 3, z1 - 3, edge, r=r - 2)
    reg.box_(x0 + 14, x1 - 14, z0 + 14, z1 - 14, line, r=r - 10)
    split = z0 + high * 0.50
    for low, top in ((z0 + 16, split - 4), (split + 4, z1 - 16)):
        reg.box_(x0 + 16, x1 - 16, low, top, shine, r=r - 12)
        reg.box_(x0 + 18.5, x1 - 18.5, low, top - 2.5, face, r=r - 13)
    for x, z in L.SLOTS:
        reg.box_(x - 19, x + 19, z - 31, z + 31, line, r=3)
        reg.box_(x - 17, x + 17, z - 29, z + 29, (38, 38, 42), r=3)
        reg.box_(x - 12, x + 12, z - 20, z + 20, (196, 26, 20), r=1)
        reg.soft([(x - 10, z - 16), (x + 10, z - 16), (x + 10, z + 10), (x - 10, z + 10)], (255, 92, 50), 5.0)
        reg.box_(x - 2, x + 2, z - 19, z + 16, (20, 4, 4))
        reg.text("25¢", "arialbd.ttf", 9.0, *reg.at(x + 1, z - 15), (255, 214, 190))
    shelf = split + high * 0.17
    reg.box_(x0 + 30, x1 - 66, shelf + 30, shelf + 36, shine, r=2)
    for k in (0, 1):
        x = x0 + 32 + k * 44
        reg.box_(x, x + 36, shelf - 16, shelf + 22, shine, r=3)
        reg.box_(x + 3, x + 33, shelf - 13, shelf + 19, line, r=2)
    reg.box_(x0 + 30, x1 - 30, z0 + high * 0.24, z0 + high * 0.252, shine)


def side(L):
    """A side's blue laminate, a slow light down it from the top of its front: the launcher lights a flat face all over alike."""
    reg = Face(L, "side", L.COLOURS["body"])
    w, h = reg.img.size
    across, down = np.linspace(0, 1, w)[None, :], np.linspace(0, 1, h)[:, None]
    light = 1.10 - 0.16 * across - 0.14 * down - 0.05 * np.cos((across + down * 1.3) * 5.0)
    rgb = np.array(L.COLOURS["body"], float) * light[..., None]
    reg.img.paste(Image.fromarray(rgb.clip(0, 255).astype("uint8")), (0, 0))
    return reg


def logo(made_up, game):
    """A made-up game's logo, as tools/made-up-games draws it."""
    img = Image.open(os.path.join(made_up, "library", "media", "arcade", "logos", f"{game}.png")).convert("RGBA")
    return img.crop(img.getbbox())
