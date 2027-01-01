"""The two candy cabinets' printing kit, for Pillow (atomiswave_print.py and stv_print.py), on top of arcade_kit_print.py: a colour wash whose tones are
given at places across a face, lettering as outlines measured in millimetres, and the doors and the back both cabinets have.
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LINE = (172, 172, 169)                         # a door's joint, near the white's own tone, so that it doesn't break up in the grid


def blend(stops, t):
    """Colours at the places t (an array) between stops of (place, colour)."""
    at = [s[0] for s in stops]
    return np.stack([np.interp(t, at, [s[1][c] for s in stops]) for c in range(3)], -1)


def wash(reg, points, colour):
    """Fills the shape with colour(x, v), an array of RGB for arrays of places in millimetres."""
    h, w = reg.img.height, reg.img.width
    x = np.broadcast_to(reg.x0 + (np.arange(w) + 0.5) / reg.sx, (h, w))
    v = np.broadcast_to((reg.v1 - (np.arange(h) + 0.5) / reg.sy)[:, None], (h, w))
    reg.img.paste(Image.fromarray(colour(x, v).clip(0, 255).astype("uint8")), (0, 0), reg.cut(points))


def ink(reg, shapes, place, fill):
    """Lettering: each shape an outline and the holes in it, in its own millimetres; place(a, b) puts a point on the face."""
    cover = Image.new("L", reg.img.size, 0)
    d = ImageDraw.Draw(cover)
    for outline, *holes in shapes:
        d.polygon([reg.px(*place(*q)) for q in outline], fill=255)
        for hole in holes:
            d.polygon([reg.px(*place(*q)) for q in hole], fill=0)
    reg.img.paste(tuple(fill) + (255,), (0, 0), cover)


def box_points(x0, x1, v0, v1):
    return [(x0, v0), (x1, v0), (x1, v1), (x0, v1)]


def doors(reg, L, white, door):
    """The front under the panel: its doors, the frame round the coin box's and the coin return. white, door: the front's tone and its doors'."""
    x0, x1, z0, z1 = L.COIN_BOX
    reg.box_(x0 - 2.2, x1 + 2.2, z0 - 2.2, z1 + 2.2, LINE, r=5)
    reg.box_(x0, x1, z0, z1, white, r=4)
    for x0, x1, z0, z1, r in L.DOORS:
        reg.box_(x0 - 2.2, x1 + 2.2, z0 - 2.2, z1 + 2.2, LINE, r=r + 2)
        reg.box_(x0, x1, z0, z1, door, r=r)
    x0, x1, z0, z1 = L.RETURN
    reg.box_(x0, x1, z0, z1, (34, 35, 38), r=1)
    reg.box_(x0 + 5, x1 - 5, z0 + 7, z1 - 4, (12, 12, 14), r=1)
