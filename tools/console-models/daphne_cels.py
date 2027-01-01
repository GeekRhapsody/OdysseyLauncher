"""The cels of the Daphne card's made-up laserdisc game, Cinderspire, for Pillow (daphne_screens.py, which plays it, and daphne_print.py, which puts its hero and its name on
the cabinet): figures cut out of the sheets paintings.py had painted, with their soft edges, and the game's lettering.
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arcade_kit_print import font  # noqa: E402

NAME = "Cinderspire"
LETTERS = "MATURASC.TTF"


def cels(path, across, down, magenta=False):
    """The figures of a sheet painted on green, or on magenta, left to right and down: each (picture, its body's middle, its feet's height), in the painting's pixels."""
    rgb = np.asarray(Image.open(path).convert("RGB"), float)
    h, w = rgb.shape[:2]
    low, high = (rgb[..., 1], np.minimum(rgb[..., 0], rgb[..., 2])) if magenta else (np.maximum(rgb[..., 0], rgb[..., 2]), rgb[..., 1])
    ground = high - low
    cover = np.clip((150 - ground) / 110, 0, 1)
    for c in (0, 2) if magenta else (1,):                                      # none of the ground's colour left along the edges
        rgb[..., c] -= np.maximum(0, ground)
    pieces, count = ndimage.label(cover > 0.3, np.ones((3, 3)))
    sizes = ndimage.sum(cover > 0.3, pieces, range(1, count + 1))
    owner = np.zeros(count + 1, int) - 1
    for k, ((y, x), size) in enumerate(zip(ndimage.center_of_mass(cover > 0.3, pieces, range(1, count + 1)), sizes), 1):
        if size > 40:                                                          # a pose may reach into the next square: it goes with its middle
            owner[k] = int(y * down / h) * across + int(x * across / w)
    whose = owner[ndimage.grey_dilation(pieces, size=(3, 3))]
    out = []
    for k in range(across * down):
        mine = cover * (whose == k)
        ys, xs = np.where(mine > 0.3)
        box = (max(0, xs.min() - 2), max(0, ys.min() - 2), min(w, xs.max() + 3), min(h, ys.max() + 3))
        sheet = np.dstack([rgb, mine * 255]).clip(0, 255).astype("uint8")
        out.append((Image.fromarray(sheet).crop(box), float(np.median(xs)) - box[0], ys.max() - box[1]))
    return out


def name(high, fill, edge, light=None, rim=0.05):
    """The game's name as a picture, high pixels high: its letters in a colour, lighter towards the top if light is given, in a dark edge."""
    size = round(high * 1.05)
    f = font(LETTERS, size)
    thick = max(1, round(size * rim))
    x0, y0, x1, y1 = f.getbbox(NAME, stroke_width=thick)
    img = Image.new("RGBA", (x1 - x0 + 8, y1 - y0 + 8), edge + (0,))
    at = (4 - x0, 4 - y0)
    ImageDraw.Draw(img).text(at, NAME, font=f, fill=edge, stroke_width=thick, stroke_fill=edge)
    cover = Image.new("L", img.size, 0)
    ImageDraw.Draw(cover).text(at, NAME, font=f, fill=255)
    t = np.linspace(0, 1, img.height)[:, None, None]
    face = np.array(light or fill, float) * (1 - t) + np.array(fill, float) * t
    img.paste(Image.fromarray(np.broadcast_to(face, (img.height, img.width, 3)).astype("uint8")), (0, 0), cover)
    return img


def outlined(img, colour, thick):
    """A picture with a line of colour round it, thick pixels wide."""
    pad = thick + 2
    big = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), colour + (0,))
    alpha = Image.new("L", big.size, 0)
    alpha.paste(img.getchannel("A"), (pad, pad))
    big.putalpha(alpha.filter(ImageFilter.MaxFilter(2 * thick + 1)).filter(ImageFilter.GaussianBlur(0.8)))
    big.alpha_composite(img, (pad, pad))
    return big
