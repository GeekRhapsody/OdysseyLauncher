"""What the two widescreen cabinets' games share (typex_screens.py and pcarcade_screens.py), for Pillow: pictures at 1280 x 720, drawn soft-edged as these boards
drew them, with lettering, light that adds to what's under it, and the clip's reel: the title, the game and back. They are shrunk to the video's frame, whose
outermost pixels are dark, so that the launcher, which repeats a texture, shows none of its far side at the screen's edges. Lines are four pixels thick or
more: the launcher doesn't smooth a video it shrinks.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arcade_kit import phase, smooth  # noqa: E402
from arcade_kit_print import font  # noqa: E402


def fitted(path, size, box=None):
    """A painting brought to a size, or the part of it in box (left, top, right, bottom, each a share of the painting)."""
    img = Image.open(path).convert("RGB")
    if box:
        img = img.crop((round(box[0] * img.width), round(box[1] * img.height), round(box[2] * img.width), round(box[3] * img.height)))
    return img.resize(size, Image.LANCZOS)


def window(img, x, y, zoom, size):
    """The part of a picture a camera sees: its left and top edges, and how much it magnifies."""
    w, h = size[0] / zoom, size[1] / zoom
    x, y = min(max(0.0, x), img.width - w), min(max(0.0, y), img.height - h)
    return img.resize(size, Image.BILINEAR, (x, y, x + w, y + h))


def put(img, cel, x, foot, scale, tall=1.0, turn=0.0, tint=None, share=0.6, alpha=1.0, flip=False):
    """A figure on the picture: its body's middle at x and its feet at foot, tall its height's stretch, turned by degrees, washed with a colour or faint."""
    figure, middle, high = cel
    if flip:
        figure, middle = figure.transpose(Image.FLIP_LEFT_RIGHT), figure.width - middle
    size = (max(1, round(figure.width * scale * (2 - tall) ** 0.5)), max(1, round(figure.height * scale * tall)))
    middle, high = middle * size[0] / figure.width, high * size[1] / figure.height
    figure = figure.resize(size, Image.BILINEAR)
    if tint:
        cover = figure.getchannel("A")
        figure = Image.blend(figure.convert("RGB"), Image.new("RGB", size, tint), share).convert("RGBA")
        figure.putalpha(cover)
    if alpha < 1.0:
        figure.putalpha(figure.getchannel("A").point(lambda a: round(a * alpha)))
    if turn:
        figure = figure.rotate(turn, Image.BICUBIC, expand=True)
        figure = figure.crop(figure.getbbox())
        middle, high = figure.width / 2, figure.height
    img.paste(figure, (round(x - middle), round(foot - high)), figure)


def shadow(img, x, foot, half, strength=120):
    """A soft shadow on the ground."""
    size = (round(half * 2.6), round(half * 0.6))
    cover = Image.new("L", size, 0)
    ImageDraw.Draw(cover).ellipse([size[0] * 0.12, size[1] * 0.16, size[0] * 0.88, size[1] * 0.84], fill=strength)
    img.paste((10, 6, 20), (round(x - size[0] / 2), round(foot - size[1] / 2)), cover.filter(ImageFilter.GaussianBlur(half * 0.06)))


def shine(img, light, blur=14, bloom=1.0):
    """Adds a picture of light, drawn on black, and its glow."""
    img = ImageChops.add(img, light)
    small = light.resize((light.width // 4, light.height // 4), Image.BOX).filter(ImageFilter.GaussianBlur(blur / 4)).resize(light.size, Image.BILINEAR)
    return ImageChops.add(img, small.point(lambda a: min(255, round(a * 1.5 * bloom))))


def words(img, text, x, y, size, fill, edge=None, thick=4, name="ariblk.ttf", anchor="mm", top=None, slant=0.0, gap=0):
    """Lettering, its edge round it; top, if given, is the colour its upper half starts from; slant leans it forward; gap spreads its letters."""
    f = font(name, size)
    if gap:
        text = (" " * gap).join(text)
    x0, y0, x1, y1 = f.getbbox(text, stroke_width=thick)
    pad = math.ceil(abs(slant) * (y1 - y0)) + 4
    cover, rim = Image.new("L", (x1 - x0 + 2 * pad, y1 - y0 + 8), 0), Image.new("L", (x1 - x0 + 2 * pad, y1 - y0 + 8), 0)
    at = (pad - x0, 4 - y0)
    ImageDraw.Draw(cover).text(at, text, font=f, fill=255)
    ImageDraw.Draw(rim).text(at, text, font=f, fill=255, stroke_width=thick)
    if slant:
        lean = (1, slant, -slant * cover.height / 2, 0, 1, 0)
        cover, rim = (layer.transform(layer.size, Image.AFFINE, lean, Image.BICUBIC) for layer in (cover, rim))
    left = x - {"l": pad, "m": cover.width / 2, "r": cover.width - pad}[anchor[0]]
    place = (round(left), round(y - cover.height / 2))
    if edge:
        img.paste(edge, place, rim)
    t = np.clip(np.linspace(-0.2, 1.2, cover.height), 0, 1)[:, None, None]
    face = np.array(top or fill, float) * (1 - t) + np.array(fill, float) * t
    img.paste(Image.fromarray(np.broadcast_to(face, (cover.height, cover.width, 3)).astype("uint8")), place, cover)


def edged(img, colour, thick):
    """A picture with a line of colour round it."""
    pad = thick + 2
    big = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), colour + (0,))
    cover = Image.new("L", big.size, 0)
    cover.paste(img.getchannel("A"), (pad, pad))
    big.putalpha(cover.filter(ImageFilter.MaxFilter(2 * thick + 1)).filter(ImageFilter.GaussianBlur(0.8)))
    big.alpha_composite(img, (pad, pad))
    return big


def prompt(L, f, img, maker, colours, x=None, y=640):
    """The title's words at frame f: INSERT COIN, or PRESS START once the coin is in, the maker's name and the credits."""
    w, h = img.size
    credit = L.CREDIT <= f < L.TITLE_AT[0]
    since = f - L.CREDIT if credit else L.title_time(f) - L.LENGTH + L.TITLE_AT[0]                     # lit at frame 0, the card at rest
    if L.START <= f < L.TITLE_AT[0] or since % 18 < 12:
        words(img, "PRESS START" if credit else "INSERT COIN", x or w / 2, y, 54, colours[0], edge=colours[1], thick=7, top=colours[2])
    words(img, maker, 34, h - 28, 24, (255, 255, 255), edge=(20, 14, 30), thick=3, name="arialbd.ttf", anchor="lm")
    words(img, f"CREDIT {int(credit)}", w - 34, h - 28, 24, (255, 255, 255), edge=(20, 14, 30), thick=3, name="arialbd.ttf", anchor="rm")
    return img


def reel(L, f, title, game):
    """The picture at frame f of the clip: the title, a white flash as START goes down, the game, and a dip to black back to the title."""
    (p0, p1), (b0, b1) = L.PLAY, L.TITLE_AT
    white, black = (Image.new("RGB", L.DRAWN, colour) for colour in ("white", "black"))
    if f < p0:
        return Image.blend(title(f), white, smooth(phase(f, L.START + 1, p0)))
    if f < p1:
        return Image.blend(game(f), white, 1 - smooth(phase(f, p0, p0 + 8)))
    middle = (b0 + b1) // 2
    if f < middle:
        return Image.blend(game(p1 - 1), black, smooth(phase(f, b0 - 1, middle - 1)))
    return Image.blend(black, title(f), smooth(phase(f, middle, b1)))


def shown(img, size):
    """The board's picture as the video has it: shrunk, its outermost pixels dark."""
    img = img.resize(size, Image.LANCZOS)
    frame = Image.new("RGB", size, (0, 0, 0))
    frame.paste(img.crop((2, 2, size[0] - 2, size[1] - 2)), (2, 2))
    return frame
