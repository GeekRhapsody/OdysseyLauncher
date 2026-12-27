"""The PlayStation 4 card's printing (ps4_print.png, ps4_parts.png), for the console theme's model (ps4.py, ps4_pad.py).

Two images, laid out as ps4_layout.REGIONS and PARTS say, each face in millimetres as the model's planar UVs map it. `print`: the
console's top (the matte piece, the glossy one with a soft reflection across it, the PlayStation mark's patch), the fronts
(SONY; PS4 sunk in the plastic), the groove's floor down the front (the light bar unlit, the touch buttons' marks), the slit's
inner walls (the disc slot's surround, the vents), a side, the back (its openings' floors: vents, sockets, the maker's plate,
the seals), and swatches. `parts`: the DualShock 4's face, its buttons, the disc's label (a made-up game, Odyssey), and
swatches. PS4 is ps4_logo.svg, SONY and the PlayStation mark ps2_lettering.svg (all from Wikimedia Commons, public domain as
text logos). Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/ps4_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps4_layout as L  # noqa: E402
from n64_print import coverage  # noqa: E402
from ps2_layout import lettering  # noqa: E402
from ps2_print import drawn  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import Region, mix  # noqa: E402
from xbox_print import stamped, swatches  # noqa: E402

T = L.TONES
SLIT, WALL = (7, 7, 8), (26, 26, 28)
UNLIT = (62, 64, 69)
WHITE = (226, 228, 232)
TONES = dict(gloss=T["gloss"], gloss_edge=(30, 31, 36), matte=T["front"], matte_edge=(54, 55, 58), low=T["low"], ledge=(34, 34, 37), wall=(16, 16, 17), dark=(4, 4, 5),
             under=(22, 22, 24), rubber=(18, 18, 19), metal=(132, 134, 138), tongue=(38, 38, 42), bar=UNLIT, blue_low=(12, 36, 112), blue=(26, 78, 214),
             blue_high=(58, 122, 255), white=(250, 252, 255), white_low=(122, 126, 134), vent=SLIT)
BODY, FLAT = (74, 76, 82), (63, 65, 70)
PART_TONES = dict(body=BODY, disc=FLAT, key=(72, 74, 79), cap=(50, 52, 56), cap_top=(60, 62, 66), dark=(6, 6, 7), shoulder=(66, 68, 73), unlit=(150, 153, 160),
                  lit=(40, 104, 255), ring=(84, 86, 93), white=(236, 238, 242), metal=(170, 172, 178))
SYMBOLS = dict(triangle=(70, 214, 176), circle=(255, 112, 106), cross=(140, 170, 248), square=(244, 156, 214))


def ramp(size, light):
    """An image of light(across, down), each 0 to 1."""
    small = Image.new("RGB", (48, 48))
    small.putdata([light(i / 47, j / 47) for j in range(48) for i in range(48)])
    return small.resize(size, Image.BICUBIC).convert("RGBA")


def filled(region, w, h, light):
    reg = Region(region, w, h, (0, 0, 0))
    reg.img = ramp(reg.img.size, light)
    reg.draw = ImageDraw.Draw(reg.img)
    return reg


def swell(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# ---- The console -----------------------------------------------------------------------------------------------------------

def matte_light(i, j):
    """The matte top: a little lighter towards its back left."""
    return shade(T["top"], 0.10 * (0.6 * (1 - j) + 0.4 * (1 - i)) - 0.05)


def gloss_light(i, j):
    """The glossy top: a lamp's soft edge across it, bright at its far end."""
    return mix(T["gloss"], T["sheen"], 0.06 + 0.94 * swell((0.80 - j - 0.28 * i) / 0.72))


def top_mark():
    """The mark's patch, its ground the glossy top's own light there."""
    (cx, cy), (w, h) = L.MARK["at"], L.MARK_VIEW
    y0, y1, x0 = L.front_y(L.HEIGHT), L.back_y(L.HEIGHT), -L.HALF
    wide = L.GROOVE["x"][0] - x0
    reg = filled(L.REGIONS["mark"], w, h, lambda i, j: gloss_light((cx - w / 2 + i * w - x0) / wide, (y1 - cy - h / 2 + j * h) / (y1 - y0)))
    stamped(reg, mark().rotate(90, expand=True), (w / 2, h / 2), L.MARK["size"], (190, 192, 197))
    return reg


def mark():
    """The PlayStation mark's ink, cropped."""
    ink = Image.new("L", (900, 700), 0)
    for part in ("red", "yellow", "blue", "green"):
        one = Image.new("L", ink.size, 0)
        for loop in lettering(part):                        # a part's hole takes its ink away again
            shape = Image.new("L", ink.size, 0)
            ImageDraw.Draw(shape).polygon([(x * 6, y * 6) for x, y in loop], fill=255)
            one = ImageChops.difference(one, shape)
        ink = ImageChops.lighter(ink, one)
    return ink.crop(ink.getbbox())


def view(region, x0, x1, b0, b1, light):
    """A face's stretch from x0 to x1 and b0 to b1 up its slope, and where a point of it is in its region."""
    return filled(region, x1 - x0, b1 - b0, light), lambda x, b: (x - x0, b1 - b)


UP = L.SLIT[1] * L.RISE / L.HEIGHT                          # where the upper deck starts, up the slope


def fronts():
    gx0, gx1 = L.GROOVE["x"]
    gloss, at = view(L.REGIONS["front_gloss"], -L.HALF, gx0, UP, L.RISE, lambda i, j: mix(T["gloss_front"], (24, 25, 29), swell(1 - 3.4 * j)))
    x0, x1, b0, b1 = L.SONY
    stamped(gloss, drawn(["sony"]), at((x0 + x1) / 2, (b0 + b1) / 2), (x1 - x0, b1 - b0), (128, 130, 135))
    matte, at = view(L.REGIONS["front_matte"], gx1, L.HALF, UP, L.RISE, lambda i, j: shade(T["front"], 0.05 - 0.10 * j))
    x0, x1, b0, b1 = L.LOGO
    logo, (x, y), size = coverage("ps4_logo.svg", None, 700), at((x0 + x1) / 2, (b0 + b1) / 2), (x1 - x0, b1 - b0)
    stamped(matte, logo, (x + 0.2, y + 0.32), size, shade(T["front"], 0.34))
    stamped(matte, logo, (x, y), size, (12, 12, 13))
    return gloss, matte


def groove():
    """The groove's floor down the front: the light bar above, unlit, the touch buttons' marks on black below."""
    gx0, gx1 = L.GROOVE["x"]
    w = gx1 - gx0
    reg, at = view(L.REGIONS["groove"], gx0, gx1, 0.0, L.RISE, lambda i, j: (9, 9, 10))
    mid = (gx0 + gx1) / 2
    b0, b1 = L.BAR
    reg.rect_(*at(mid - w * 0.36, L.RISE), *at(mid + w * 0.36, b0), UNLIT)
    ink = (206, 208, 212)
    reg.circle(*at(mid, L.POWER), 0.78, None, ink, 0.26)
    reg.line([at(mid, L.POWER), at(mid, L.POWER + 1.0)], ink, 0.26)
    reg.poly([at(mid - 0.8, L.EJECT), at(mid + 0.8, L.EJECT), at(mid, L.EJECT + 0.9)], ink)
    reg.rect_(*at(mid - 0.8, L.EJECT - 0.3), *at(mid + 0.8, L.EJECT - 0.62), ink)
    reg.rect_(*at(mid - 0.7, L.SENSOR + 0.4), *at(mid + 0.7, L.SENSOR - 0.2), (150, 152, 156))
    return reg


def slit_front():
    x1 = L.CORE[0][0]
    z0, z1 = L.SLIT
    reg, at = view(L.REGIONS["slit_front"], -x1, x1, z0, z1, lambda i, j: mix((10, 10, 11), (24, 24, 26), j))
    a, b = L.PANEL
    reg.rect_(*at(a, z1), *at(b, z0 + 2.2), (40, 40, 43))
    a, b = L.DISC_SLOT["x"]
    reg.rect_(*at(a, L.DISC_SLOT["z"][0]), *at(b, L.DISC_SLOT["z"][0] - 0.5), (92, 93, 98))
    reg.rect_(*at(b, z1), *at(L.RECESS[0], z0 + 0.4), (38, 38, 41))
    for a, b in L.USB["x"]:
        z = L.USB["z"][0]
        reg.rect_(*at(a - 0.5, z), *at(b + 0.5, z - 0.75), (204, 206, 210))
    a, b = L.RECESS
    reg.rect_(*at(a, z1), *at(b, z0), (15, 15, 16))
    for k in range(int((b - a - 10.0) / L.VENTS["pitch"])):
        x = a + 8.0 + L.VENTS["pitch"] * k
        reg.rect_(*at(x, z0 + 2.4), *at(x + L.VENTS["wide"], z0 + 0.5), (3, 3, 3))
    return reg


def slit_side():
    """A side's inner wall: a row of small square vents under the upper deck."""
    V = L.VENTS
    y0, y1 = L.CORE[2][1], L.CORE[3][1]
    reg, at = view(L.REGIONS["slit_side"], y0, y1, *L.SLIT, lambda i, j: (30, 30, 32))
    y = V["y"][0]
    while y + V["wide"] < V["y"][1]:
        reg.rect_(*at(y, V["z"][1]), *at(y + V["wide"], V["z"][0]), (4, 4, 4), 0.4)
        y += V["pitch"]
    return reg


def side():
    return filled(L.REGIONS["side"], 305.0, L.HEIGHT, lambda i, j: shade(T["side"], 0.12 * (1 - j) - 0.06 + 0.08 * i))


# ---- The back ---------------------------------------------------------------------------------------------------------------

def back():
    """The back as seen from behind: its plate, and what each opening has at its floor."""
    reg, at = view(L.REGIONS["back"], -L.HALF, L.HALF, 0.0, L.RISE, lambda i, j: T["back"])
    C = L.CELL
    for cells, foot in ((L.UPPER, C["upper"]), (L.LOWER, C["lower"])):
        for x, w, kind in cells:
            CELLS[kind](reg, at, x, x + w, foot, foot + C["high"])
    return reg


def vent(reg, at, x0, x1, b0, b1):
    reg.rect_(*at(x0, b1), *at(x1, b0), SLIT)
    for b, tone in ((b0 + 1.4, 18), (b0 + 6.8, 26), (b0 + 12.4, 34)):
        reg.rect_(*at(x0, b + 0.5), *at(x1, b - 0.5), (tone,) * 3)
    reg.rect_(*at(x1 - 3.0, b1), *at(x1 - 2.2, b0), (20, 20, 21))


def plate(reg, at, x0, x1, b0, b1):
    ground, x = (40, 40, 43), (x0 + x1) / 2
    reg.rect_(*at(x0, b1), *at(x1, b0), ground)
    ink = shade(ground, 0.34)
    stamped(reg, coverage("ps4_logo.svg", None, 300), at(x, b1 - 4.4), (11.0, 2.4), ink)
    for k, words in enumerate(("Designed and Engineered", "by Sony Computer", "Entertainment in JAPAN")):
        reg.text(words, "arial.ttf", 1.75, *at(x, b1 - 8.8 - 2.6 * k), ink)


def socket(words):
    """A socket's opening: a grey floor with its name over the socket."""
    def draw(reg, at, x0, x1, b0, b1, inner):
        reg.rect_(*at(x0, b1), *at(x1, b0), (33, 33, 36))
        reg.text(words, "arial.ttf", 1.9, *at((x0 + x1) / 2, b1 - 2.4), (120, 121, 126))
        inner(reg, at, (x0 + x1) / 2, b0 + 8.0)
    return draw


def optical(reg, at, x, b):
    reg.rect_(*at(x - 4.2, b + 4.6), *at(x + 4.2, b - 5.4), (10, 10, 11), 0.8)
    reg.rect_(*at(x - 3.2, b + 3.6), *at(x + 3.2, b - 4.4), (36, 36, 39), 0.6)


def hdmi(reg, at, x, b):
    shape = [(-7.4, 2.9), (7.4, 2.9), (7.4, -0.6), (5.2, -2.9), (-5.2, -2.9), (-7.4, -0.6)]
    reg.poly([at(x + u, b + v) for u, v in shape], TONES["metal"])
    reg.poly([at(x + u * 0.90, b + v * 0.76) for u, v in shape], (8, 8, 9))
    reg.rect_(*at(x - 5.2, b + 1.0), *at(x + 5.2, b - 0.1), (52, 52, 56))


def lan(reg, at, x, b):
    reg.rect_(*at(x - 6.0, b + 4.0), *at(x + 6.0, b - 2.6), (5, 5, 6), 0.0, (96, 97, 101), 0.35)
    reg.rect_(*at(x - 2.8, b - 2.4), *at(x + 2.8, b - 5.0), (5, 5, 6))
    for k in range(8):
        reg.rect_(*at(x - 4.4 + 1.2 * k, b + 3.6), *at(x - 4.0 + 1.2 * k, b + 1.8), (150, 128, 70))


def aux(reg, at, x, b):
    reg.rect_(*at(x - 6.4, b + 3.2), *at(x + 6.4, b - 3.4), (8, 8, 9), 0.8, TONES["metal"], 0.6)
    reg.rect_(*at(x - 4.8, b + 0.6), *at(x + 4.8, b - 1.6), (50, 50, 54))


def mains(reg, at, x0, x1, b0, b1):
    x, b = (x0 + x1) / 2, (b0 + b1) / 2 + 0.6
    reg.rect_(*at(x0, b1), *at(x1, b0), (32, 32, 35))
    for way in (-1, 1):
        reg.circle(*at(x + way * 3.9, b), 4.2, (6, 6, 7))
        reg.circle(*at(x + way * 4.3, b), 1.2, TONES["metal"])
    reg.rect_(*at(x - 4.0, b + 4.2), *at(x + 4.0, b - 1.0), (6, 6, 7))
    for way in (-1, 1):
        reg.circle(*at(x + way * 4.3, b), 1.2, TONES["metal"])


def seal(reg, at, x0, x1, b0, b1):
    reg.rect_(*at(x0, b1), *at(x1, b0), (74, 75, 79))
    for k in range(5):
        reg.rect_(*at(x0 + 2.2 + 1.3 * k, b1 - 3.0), *at(x0 + 2.7 + 1.3 * k, b0 + 3.0 + (k % 2) * 3.0), (104, 105, 110))


CELLS = dict(vent=vent, plate=plate, mains=mains, seal=seal)
for _kind, _words, _inner in (("optical", "DIGITAL OUT", optical), ("hdmi", "HDMI OUT", hdmi), ("lan", "LAN", lan), ("aux", "AUX", aux)):
    CELLS[_kind] = lambda reg, at, x0, x1, b0, b1, _d=socket(_words), _i=_inner: _d(reg, at, x0, x1, b0, b1, _i)


# ---- The DualShock 4 and the disc -----------------------------------------------------------------------------------------------

def pad_face():
    """The DualShock 4 from above. Its light is the model's (ps4_layout.glow), so this is its plastic's own colour."""
    x0, x1, y0, y1 = L.PAD_VIEW
    P = L.PAD
    reg = Region(L.PARTS["face"], x1 - x0, y1 - y0, BODY)

    def at(x, y):
        return x - x0, y1 - y
    line, ink = shade(BODY, -0.42), (222, 224, 228)
    d, r = P["disc"], P["disc_r"]
    for side_ in (-1, 1):
        reg.circle(*at(side_ * d, 0.0), r + 0.35, shade(BODY, -0.30))
        reg.circle(*at(side_ * d, 0.0), r, FLAT)
        (ax, ay), (bx, by) = P["seam"]                       # where the grips' textured ends begin
        arc = [(side_ * (ax + (bx - ax) * t), ay + (by - ay) * t - 9.6 * math.sin(math.pi * t) ** 0.8) for t in [k / 20 for k in range(21)]]
        reg.line([at(*p) for p in arc], line, 0.5)
    K = P["key"]
    for turn in range(4):                                   # the d-pad's wells, and the arrows round it
        c, s = (1, 0, -1, 0)[turn], (0, 1, 0, -1)[turn]
        place = lambda u, v: at(-d + u * c - v * s, u * s + v * c)  # noqa: E731, B023
        reg.poly([place(*p) for p in L.key_shape(0.75)], (14, 14, 16))
        reg.poly([place(u, v) for u, v in ((K["far"] + 4.2, 0.0), (K["far"] + 1.9, -2.0), (K["far"] + 1.9, 2.0))], shade(FLAT, 0.36))
    b = P["button"]
    for u, v in ((0, b), (b, 0), (0, -b), (-b, 0)):
        reg.circle(*at(d + u, v), P["button_r"] + 0.55, (14, 14, 16))
    half, low, high = P["touch"]
    reg.rect_(*at(-half - 0.7, high + 2.0), *at(half + 0.7, low - 0.7), (18, 18, 20), P["touch_r"] + 0.6)
    reg.rect_(*at(-half, high + 2.0), *at(half, low), shade(BODY, -0.16), P["touch_r"])
    dots = shade(BODY, 0.02)
    for i in range(37):
        for j in range(18):
            reg.circle(*at(-half + 2.0 + 1.31 * i, low + 2.0 + 1.31 * j), 0.24, dots)
    y, step, row, hole = P["speaker"]
    for n, up in ((5, row), (4, 0.0), (3, -row)):
        for k in range(n):
            reg.circle(*at((k - (n - 1) / 2) * step, y + up), hole, (8, 8, 9))
    (sx, sy), (w, h) = P["share"], P["small"]
    for side_, words in ((-1, "SHARE"), (1, "OPTIONS")):
        x, y = at(side_ * sx, sy)
        reg.rect_(x - w / 2 - 0.45, y - h / 2 - 0.45, x + w / 2 + 0.45, y + h / 2 + 0.45, (16, 16, 18), w / 2 + 0.4)
        reg.text(words, "arialbd.ttf", 1.9, x, y - h / 2 - 2.0, ink)
    y, words = P["ext"]
    reg.rect_(*at(-7.0, y + 0.45), *at(1.4, y - 0.45), (10, 10, 11), 0.4)         # on a steep slope: drawn flatter
    reg.rect_(*at(3.0, y + 0.6), *at(5.8, y - 0.6), (10, 10, 11), 0.6)
    reg.text("EXT", "arialbd.ttf", 1.8, *at(-3.0, words + 1.0), shade(BODY, 0.30))
    reg.circle(*at(*P["ps"]), P["ps_r"] + 0.5, (14, 14, 16))
    return reg


def button(name):
    r = L.PAD["button_r"]
    reg = Region(L.PARTS[name], 2 * r, 2 * r, PART_TONES["key"])
    ink, w, at = SYMBOLS[name], 0.62, lambda u, v: (r + u, r - v)
    if name == "circle":
        reg.circle(*at(0, 0), 3.1, None, ink, w)
        return reg
    lines = dict(triangle=[[(0.0, 3.1), (3.1, -2.1), (-3.1, -2.1), (0.0, 3.1), (3.1, -2.1)]], cross=[[(-2.7, -2.7), (2.7, 2.7)], [(-2.7, 2.7), (2.7, -2.7)]],
                 square=[[(-2.6, -2.6), (2.6, -2.6), (2.6, 2.6), (-2.6, 2.6), (-2.6, -2.6), (2.6, -2.6)]])[name]
    for points in lines:
        reg.draw.line([reg.p(*at(*p)) for p in points], fill=ink, width=reg.width(w), joint="curve")
    return reg


def ps_button():
    r = L.PAD["ps_r"]
    reg = Region(L.PARTS["ps"], 2 * r, 2 * r, (30, 30, 33))
    stamped(reg, mark(), (r, r), (6.0, 4.7), (238, 240, 244))
    return reg


def disc(region, logo, size):
    """A disc's label, Odyssey, its console's logo in the blue band."""
    dm = L.DISC["diameter"]
    c = dm / 2
    reg = Region(region, dm, dm, (20, 20, 24))
    art = space((600, 600)).convert("RGB")
    ship(ImageDraw.Draw(art), 200, 330, 4.0, "#FFFFFF", "#FFB23C")
    mask = Image.new("L", reg.img.size, 0)
    pen = ImageDraw.Draw(mask)
    whole = reg.box(c - 58.0, c - 58.0, c + 58.0, c + 58.0)
    pen.ellipse(whole, fill=255)
    pen.ellipse(reg.box(c - 21.0, c - 21.0, c + 21.0, c + 21.0), fill=0)
    layer = Image.new("RGBA", reg.img.size, (0, 0, 0, 0))
    left, high, right, low = (round(v) for v in whole)
    layer.paste(art.resize((right - left, low - high), Image.LANCZOS), (left, high))
    reg.img.paste(layer, (0, 0), mask)
    band = Image.new("L", reg.img.size, 0)                  # the blue band down its left side
    ImageDraw.Draw(band).rectangle(reg.box(0.0, 0.0, 22.0, dm), fill=255)
    reg.img.paste((14, 64, 160, 255), (0, 0), ImageChops.darker(band, mask))
    stamped(reg, coverage(logo, None, 300), (12.6, c), size, (240, 240, 244))
    reg.circle(c, c, 21.0, (176, 180, 186), outline=(150, 150, 156), width=0.4)
    reg.text("ODYSSEY", "ariblk.ttf", 10.0, c + 6.0, c - 36.0, (255, 214, 70))
    reg.circle(c, c, 7.5, (40, 40, 44))
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    plain = [filled(L.REGIONS["top_matte"], 1.0, 1.0, matte_light), filled(L.REGIONS["top_gloss"], 1.0, 1.0, gloss_light)]
    for name, regions, places, tones in (("print", plain + [top_mark(), *fronts(), groove(), slit_front(), slit_side(), side(), back()], L.SWATCHES, TONES),
                                         ("parts", [pad_face(), ps_button(), disc(L.PARTS["disc"], "ps4_logo.svg", (14.0, 3.0))] + [button(b) for b in SYMBOLS], L.PART_SWATCHES, PART_TONES)):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), (12, 12, 13))
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        path = os.path.join(out, f"ps4_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
