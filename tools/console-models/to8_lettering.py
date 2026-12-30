"""The TO8D's lettering, drawn from shapes measured in photographs: THOMSON with its sign (from the monitor's manual, where it's largest) and
the model's name, whose TO8 is only an outline. For to8_print.py and to8_screens.py; Pillow.
"""

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

FINE = 4                                        # masks are drawn this many times too large, then shrunk


def block(cx, cy, hx, hy, squareness, n=48):
    """A box with round sides, between an ellipse (2) and a rectangle."""
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        out.append((cx + hx * math.copysign(abs(c) ** (2 / squareness), c), cy + hy * math.copysign(abs(s) ** (2 / squareness), s)))
    return out


def bow(cx, cy, hx, hy):
    """The right half of a block, from its foot up."""
    points = [p for p in block(cx, cy, hx, hy, 2.9) if p[0] >= cx - 0.01]
    return sorted(points, key=lambda p: math.atan2(p[1] - cy, p[0] - cx))


# THOMSON, right and down from its top left: each letter's outline, then its hole. T and H share their bar.
WORD = (1078.0, 126.0)
WORDMARK = [
    ([(0, 3), (172, 3), (172, 43), (243, 43), (243, 3), (280, 3), (280, 126), (243, 126), (243, 80), (172, 80), (172, 126), (136, 126), (136, 36), (85, 36),
      (85, 126), (47, 126), (47, 36), (0, 36)], None),
    (block(361, 65, 75.5, 62, 3.4), block(361.5, 65, 39.7, 30.2, 4.5)),
    ([(440, 2), (495, 2), (533, 76), (570, 2), (626, 2), (626, 124), (590, 124), (590, 45), (549, 124), (520, 124), (478, 46), (478, 124), (440, 124)], None),
    ([(761, 38), (761, 14), (755, 5), (736, 0), (694, 0), (653, 0), (636, 5), (630, 18), (629, 35), (631, 56), (636, 68), (648, 74), (673, 75), (719, 75),
      (729, 77), (731, 83), (731, 87), (728, 93), (715, 94), (678, 94), (667, 92), (664, 82), (630, 82), (630, 98), (635, 112), (646, 119), (678, 122),
      (724, 122), (749, 119), (760, 110), (765, 93), (765, 72), (761, 58), (753, 49), (736, 46), (678, 45), (668, 43), (665, 38), (665, 33), (667, 29),
      (682, 27), (715, 27), (725, 30), (728, 38)], None),
    (block(845, 61, 76.3, 62.3, 3.4), block(844.5, 61, 39.6, 30.6, 4.5)),
    ([(923, 0), (978, 0), (1042, 85), (1042, 0), (1078, 0), (1078, 124), (1021, 124), (960, 40), (960, 124), (923, 124)], None),
]
# Its sign, a box seen from a corner, right and down from its top left (147 x 135): the two sides that are filled, and the two that are outlines.
SIGN = (147.0, 135.0)
SIGN_FULL = [[(0, 27), (72, 0), (72, 31), (45, 42), (45, 94), (14, 82), (14, 54), (0, 58)], [(147, 107), (72, 135), (72, 104), (101, 93), (101, 43), (132, 54), (132, 80), (147, 76)]]
SIGN_OPEN = [[(72, 0), (147, 30), (147, 60), (72, 31)], [(0, 76), (72, 104), (72, 135), (0, 108)]]

# TO8D in millimetres, right and up from its foot's left: the outer shapes, then the holes.
NAME = (53.3, 9.4)
LETTERS = {
    "T": ([[(0, 9.4), (10.9, 9.4), (10.9, 7.1), (6.9, 7.1), (6.9, 0), (3.9, 0), (3.9, 7.1), (0, 7.1)]], []),
    "O": ([block(18.0, 4.7, 6.2, 4.7, 3.6)], [block(18.0, 4.7, 3.75, 2.6, 4.2)]),
    "8": ([block(31.6, 7.0, 5.3, 2.4, 3.0), block(31.6, 2.5, 5.4, 2.5, 3.0)], [block(31.6, 7.0, 2.8, 1.25, 3.4), block(31.6, 2.5, 3.2, 1.4, 3.4)]),
    "D": ([[(40.7, 0), *bow(46.4, 4.7, 6.9, 4.7), (40.7, 9.4)]], [[(43.9, 2.5), *bow(47.0, 4.7, 2.9, 2.2), (43.9, 6.9)]]),
}


def shape(size, outers, holes, at):
    """A mask (0 or 255) of some shapes with their holes cut out."""
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    for points in outers:
        draw.polygon([at(*p) for p in points], fill=255)
    for points in holes:
        draw.polygon([at(*p) for p in points], fill=0)
    return mask


def name_mask(size, line, full=""):
    """The model's name in a box of `size` pixels: outlines `line` pixels wide, or whole, for the letters in full."""
    w, h = size[0] * FINE, size[1] * FINE
    out = Image.new("L", (w, h), 0)
    for letter, (outers, holes) in LETTERS.items():
        mask = shape((w, h), outers, holes, lambda x, y: (x / NAME[0] * (w - 1), (1 - y / NAME[1]) * (h - 1)))
        if letter not in full:
            framed = Image.new("L", (w + 2, h + 2), 0)          # its edge is in the box, so the letter thins from there too
            framed.paste(mask, (1, 1))
            for _ in range(max(1, round(line * FINE))):         # a pixel at a time: one large filter is very slow
                framed = framed.filter(ImageFilter.MinFilter(3))
            mask = ImageChops.subtract(mask, framed.crop((1, 1, w + 1, h + 1)))
        out = ImageChops.lighter(out, mask)
    return out.resize(size, Image.LANCZOS)


def word_mask(size):
    """THOMSON in a box of `size` pixels."""
    w, h = size[0] * FINE, size[1] * FINE
    out = Image.new("L", (w, h), 0)
    for outer, hole in WORDMARK:
        out = ImageChops.lighter(out, shape((w, h), [outer], [hole] if hole else [], lambda x, y: (x / WORD[0] * (w - 1), y / WORD[1] * (h - 1))))
    return out.resize(size, Image.LANCZOS)


def sign_mask(size, line):
    """Its sign: two sides filled, two in outline."""
    w, h = size[0] * FINE, size[1] * FINE
    at = lambda x, y: (x / SIGN[0] * (w - 1), y / SIGN[1] * (h - 1))  # noqa: E731
    out = shape((w, h), SIGN_FULL, [], at)
    draw = ImageDraw.Draw(out)
    for points in SIGN_OPEN:
        draw.line([at(*p) for p in points + points[:1]], fill=255, width=max(1, round(line * FINE)), joint="curve")
    return out.resize(size, Image.LANCZOS)
