"""The Othello Multivision card's printing (multivision_print.png), for the console theme's Othello Multivision model (multivision.py).

One image, laid out as multivision_layout.REGIONS says, each region in its VIEWS' millimetres: everything that faces up, seen from above (the name,
the keys' tops, their legends and the gaps round them, the arrows round the stick, the maker's name), the smoked flap with the slot's contacts
faintly through it, the cartridge's label in the manner of Tsukuda's (a made-up game from tools/made-up-games), the port, the back's two bays, and
swatches. No photograph of the console has a licence for tracing, so the names are drawn from their measured strokes: Othello Multivision in
`othello`, Tsukuda Original in `maker`. Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system Python
(Pillow):

    python tools/console-models/multivision_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multivision_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from atari7800_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

TONE = {name: rgb(colour) for name, colour in {**L.COLOURS, **L.INKS}.items()}
GAME = ("hivehstl", "arcade")            # a made-up arcade game of 1981, ported


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def poly(self, points, colour):
        self.reg.draw.polygon([self.p(*q) for q in points], fill=colour)

    def box(self, x0, x1, y0, y1, colour, r=0.0):
        self.reg.rect_(x0 - self.x0, self.y1 - y1, x1 - self.x0, self.y1 - y0, colour, r=r)

    def text(self, s, font, size, x, y, colour, anchor="mm"):
        self.reg.text(s, font, size, x - self.x0, self.y1 - y, colour, anchor=anchor)

    def stamp(self, mask, x0, x1, y0, y1, colour):
        """A mask laid over a rectangle."""
        a, b = self.p(x0, y1), self.p(x1, y0)
        size = (max(1, round(b[0] - a[0])), max(1, round(b[1] - a[1])))
        self.reg.img.paste(colour, (round(a[0]), round(a[1])), mask.resize(size, Image.LANCZOS))


class Strokes:
    """A mask drawn in a word's own units (x right, y down), `fine` pixels to each."""

    def __init__(self, width, height, fine=4):
        self.fine, self.img = fine, Image.new("L", (width * fine, height * fine), 0)
        self.draw = ImageDraw.Draw(self.img)

    def scaled(self, *values):
        return [v * self.fine for v in values]

    def box(self, x0, y0, x1, y1, ink=255, r=0.0, corners=(True, True, True, True)):
        self.draw.rounded_rectangle(self.scaled(x0, y0, x1, y1), radius=r * self.fine, fill=ink, corners=corners)

    def oval(self, cx, cy, rx, ry, ink=255):
        self.draw.ellipse(self.scaled(cx - rx, cy - ry, cx + rx, cy + ry), fill=ink)

    def poly(self, points, ink=255):
        self.draw.polygon([tuple(self.scaled(*p)) for p in points], fill=ink)

    def line(self, points, width):
        """A stroke with round joints."""
        at = [tuple(self.scaled(*p)) for p in points]
        self.draw.line(at, fill=255, width=round(width * self.fine), joint="curve")

    def arc(self, cx, cy, rx, ry, a0, a1, width, n=24):
        """Part of an oval's stroke, from a0 to a1 degrees (0 to the right, clockwise)."""
        turn = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
        self.line([(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in turn], width)


# ---- The names ---------------------------------------------------------------------------------------------------------------------

OTHELLO = (66, 8, 966, 346)              # the part of its drawing the name fills: 16 units to a solved millimetre, x from -118, y from 143


def othello():
    """Othello Multivision, its letters' strokes as measured on the flattened photographs: geometric, close set, several of them joined."""
    s = Strokes(1000, 360)
    # Othello
    s.oval(143, 91, 75, 79)
    s.oval(146, 91, 42, 61, 0)
    s.box(212, 58, 274, 74)
    s.box(232, 24, 259, 150)
    s.box(232, 120, 290, 164, r=22, corners=(False, False, False, True))
    s.box(259, 74, 290, 147, 0, r=8, corners=(False, False, False, True))
    s.box(284, 16, 312, 164)
    s.box(300, 50, 383, 164, r=30, corners=(False, True, False, False))
    s.box(312, 67, 354, 166, 0, r=17, corners=(True, True, False, False))
    s.oval(443, 108, 62, 58)
    s.oval(446, 108, 34, 41, 0)
    s.box(412, 98, 503, 115)
    s.poly([(446, 115), (520, 115), (520, 137), (470, 137), (460, 130)], 0)
    s.box(474, 131, 501, 147)
    s.box(501, 12, 529, 164)
    s.box(538, 12, 566, 164)
    s.oval(631, 107, 57, 59)
    s.oval(629, 107, 29, 42, 0)
    # Multivision
    s.box(74, 200, 101, 340)
    s.box(179, 200, 207, 340)
    s.poly([(74, 204), (80, 191), (92, 187), (103, 192), (141, 242), (179, 192), (190, 187), (201, 191), (207, 204), (207, 226), (179, 219), (147, 268), (140, 272), (134, 268), (101, 219), (74, 226)])
    s.box(219, 226, 320, 339, r=38, corners=(False, False, False, True))
    s.box(247, 224, 292, 320, 0, r=22, corners=(False, False, True, True))
    s.box(292, 300, 320, 340)
    s.box(331, 186, 358, 340)
    s.box(350, 228, 422, 244)
    s.box(376, 195, 404, 320)
    s.box(376, 290, 436, 338, r=22, corners=(False, False, False, True))
    s.box(404, 244, 432, 320, 0, r=8, corners=(False, False, False, True))
    s.box(432, 224, 459, 338)
    s.box(432, 194, 459, 208)
    s.poly([(459, 224), (491, 224), (517, 306), (544, 224), (599, 224), (599, 240), (572, 240), (534, 331), (524, 338), (509, 338), (500, 331), (459, 240)])
    s.box(572, 224, 599, 338)
    s.box(572, 193, 599, 207)
    s.line([(590, 329), (672, 329)], 17)
    s.line([(640, 232), (735, 232)], 17)
    s.arc(641, 256, 21, 24, 90, 270, 20)
    s.line([(641, 280), (670, 281)], 18)
    s.arc(669, 305, 20, 24, -90, 90, 20)
    s.box(708, 224, 735, 338)
    s.box(708, 192, 735, 206)
    s.oval(799, 279, 63, 60)
    s.oval(799, 279, 31, 43, 0)
    s.box(858, 220, 886, 336)
    s.box(874, 218, 960, 336, r=34, corners=(False, True, False, False))
    s.box(886, 236, 931, 338, 0, r=19, corners=(True, True, False, False))
    return s.img.crop([v * s.fine for v in OTHELLO])


def maker():
    """Tsukuda Original: blocky letters, their counters no more than slits. 10 units to a letter's stem's 2.9."""
    s, x = Strokes(940, 110, 3), 0

    def letter(width, *parts):
        nonlocal x
        for ink, x0, y0, x1, y1, r in parts:
            s.box(x + x0, y0, x + x1, y1, ink, r=r)
        x += width
    body = lambda w, r=12: (255, 0, 17, w, 84, r)  # noqa: E731
    slit = lambda x0, y0, x1, y1: (0, x0, y0, x1, y1, 2)  # noqa: E731
    letter(70, (255, 0, 0, 76, 22, 3), (255, 22, 10, 54, 84, 3))
    letter(50, body(46), slit(22, 32, 50, 39), slit(-4, 57, 24, 64))
    letter(64, body(60), slit(26, 14, 35, 68))
    letter(63, (255, 0, 0, 28, 84, 3), (255, 24, 17, 60, 84, 10), slit(28, 14, 38, 40), slit(28, 60, 38, 86), slit(48, 46, 66, 54))
    letter(64, body(60), slit(26, 14, 35, 68))
    letter(64, body(60), (255, 32, 0, 60, 84, 3), slit(25, 34, 34, 68))
    letter(80, body(60), slit(-4, 33, 27, 40), slit(25, 54, 34, 69))
    letter(90, (255, 0, -2, 84, 86, 34), slit(36, 20, 48, 64))
    letter(50, (255, 0, 17, 28, 84, 3), (255, 20, 17, 48, 40, 6), slit(27, 32, 31, 86))
    letter(34, (255, 0, 17, 29, 84, 3), (255, 0, 0, 29, 11, 3))
    letter(64, body(60), slit(25, 34, 34, 66), (255, 2, 90, 60, 106, 8), (255, 32, 60, 60, 102, 6))
    letter(34, (255, 0, 17, 29, 84, 3), (255, 0, 0, 29, 11, 3))
    letter(64, body(60), slit(25, 32, 34, 88))
    letter(64, body(60), slit(-4, 33, 27, 40), slit(25, 54, 34, 69))
    letter(34, (255, 0, 0, 29, 84, 3))
    return s.img.crop((0, 0, x * 3, 108 * 3))


# ---- The top -----------------------------------------------------------------------------------------------------------------------

def moulded(view, mask, x0, x1, y0, y1, ground, light=0.06, dark=-0.12, d=0.22):
    """Lettering standing out of the plastic in its own colour: lit from behind it on the left, shaded in front on the right."""
    view.stamp(mask, x0 + d, x1 + d, y0 - d, y1 - d, shade(ground, dark))
    view.stamp(mask, x0 - d, x1 - d, y0 + d, y1 + d, shade(ground, light))
    view.stamp(mask, x0, x1, y0, y1, shade(ground, 0.01))


def name(view):
    """Othello Multivision, moulded, its tops painted navy: a fine shade at the letters' feet."""
    across, down = (lambda u: (u / 16 - 118.0) * 1.025), (lambda v: (143.0 - v / 16) * 1.025)
    box = across(OTHELLO[0]), across(OTHELLO[2]), down(OTHELLO[3]), down(OTHELLO[1])
    mask = othello()
    view.stamp(mask, box[0] + 0.3, box[1] + 0.3, box[2] - 0.3, box[3] - 0.3, shade(TONE["case"], -0.2))
    view.stamp(mask, *box, TONE["logo"])
    x, y = across(739), down(40)
    view.reg.circle(x - view.x0, view.y1 - y, 1.55, outline=TONE["logo"], width=0.25)
    view.text("R", "arial.ttf", 2.1, x, y, TONE["logo"])


def key_legend(view, legend, x0, x1, y0, y1):
    """A key's legend, moulded in the key's own plastic."""
    x, y, key = (x0 + x1) / 2, (y0 + y1) / 2, TONE["key"]
    places = [(c, x, y + 0.2) for c in legend]
    if len(legend) == 2:
        places = [(legend[0], x - 0.4, y1 - 5.9), (legend[1], x - 0.4, y0 + 6.0)]
    elif legend.startswith("S-"):
        places = [("S", x - 9.7, y), ("-", x, y), (legend[2], x + 9.3, y)]
    elif len(legend) > 1:
        places = [(c, x + (k - 2) * 4.55, y) for k, c in enumerate(legend)]
    for d, tone in ((0.16, shade(key, -0.5)), (-0.14, shade(key, 0.16)), (0.0, shade(key, -0.28))):
        for c, u, v in places:
            if c == "-":
                view.box(u - 2.4 + d, u + 2.4 + d, v - 0.3 - d, v + 0.3 - d, tone)
            elif c == "*":
                for k in range(3):
                    a = math.radians(90 + 60 * k)
                    p, q = 2.6 * math.cos(a), 2.6 * math.sin(a)
                    view.reg.line([(u + d - p - view.x0, view.y1 - v + d - q), (u + d + p - view.x0, view.y1 - v + d + q)], tone, 0.5)
            else:
                view.text(c, "arial.ttf", 5.6, u + d, v - d, tone)


def arrows(view):
    """The eight marks moulded round the stick: arrowheads in front, behind and at the sides, strokes between them."""
    (x, y), case = L.STICK_AT, TONE["case"]
    for k in range(8):
        a = math.pi * k / 4
        c, s = math.cos(a), math.sin(a)
        at = lambda r, t, c=c, s=s: (x + r * c - t * s, y + r * s + t * c)  # noqa: E731
        for d, tone in ((0.0, shade(case, -0.16)), (0.35, shade(case, 0.05))):
            if k % 2:
                view.poly([at(19.3 + d, -1.3), at(20.2 + d, -1.3), at(20.2 + d, 1.3), at(19.3 + d, 1.3)], tone)
            else:
                view.poly([at(16.4 + d, -1.9 + d), at(18.0 - d, 0.0), at(16.4 + d, 1.9 - d)], tone)


def outlines(view):
    """The soft lines round the plates and the panel, at the foot of their edges: printed, so that the mipmaps draw them in the grid."""
    case, e = TONE["case"], L.PLATE["edge"]
    for x0, x1, y0, y1 in L.PLATES.values():
        for d, tone in ((0.35, -0.05), (0.1, -0.11), (-e, 0.0)):
            view.box(x0 - d, x1 + d, y0 - d, y1 + d, shade(case, tone), r=L.PLATE["r"] + d)
    (y0, y1), x = L.PANEL["y"], L.PANEL["x"]
    for way in (-1, 1):                                     # the panel's sides, fading as it runs out in front
        for k in range(24):
            a, b = (y0 + (y1 - 6.0 - y0) * (k + d) / 24 for d in (0, 1))
            view.box(*sorted((way * (x - 1.0), way * (x + 0.1))), a, b + 0.1, shade(case, -0.03 - 0.07 * (k / 23) ** 0.5))


def top():
    view, case = View("top", TONE["case"]), TONE["case"]
    name(view)
    moulded(view, maker(), 58.7, 105.4, 11.5, 17.2, case)
    g = L.GROOVE
    for k in range(g["count"]):                             # the grooves' floors, in the shade their depth keeps
        x = g["first"] + k * g["pitch"]
        view.box(x, x + g["wide"], g["front"], view.y1, shade(case, -0.15))
        view.box(x + g["wide"] - 0.7, x + g["wide"] + 0.1, g["front"], view.y1, shade(case, -0.24))
    outlines(view)
    arrows(view)
    gap, side = L.KEY["gap"], L.KEY["gap"] + L.KEY["draft"]
    for legend, x0, x1, y0, y1 in L.KEYS:
        view.box(x0, x1, y0, y1, TONE["gap"], r=0.8)
        view.box(x0 + gap, x1 - gap, y0 + gap, y1 - gap, TONE["key_side"], r=0.6)
        view.box(x0 + side, x1 - side, y0 + side, y1 - side, TONE["key"], r=0.5)
        key_legend(view, legend, x0, x1, y0, y1)
    return view.reg


def flap():
    """The smoked flap: nearly black, the slot's contacts and its cream ends faintly through it."""
    view = View("flap", TONE["flap"])
    for way in (-1, 1):
        view.box(*sorted((way * 36.5, way * 42.5)), 4.0, 10.5, (37, 28, 20))
    for k in range(22):
        x = (k - 10.5) * 3.175
        view.box(x - 0.75, x - 0.3, 7.6, 9.4, (46, 38, 36))
        view.box(x + 0.3, x + 0.75, 7.6, 9.4, (46, 38, 36))
    view.box(view.x0, view.x1, 0.0, 1.0, (48, 44, 43))      # light along its front edge
    return view.reg


# ---- The back, the side ------------------------------------------------------------------------------------------------------------

def port():
    """The second player's port: a plug's shell round its nine pins."""
    view = View("port", TONE["dark"])
    y0, y1, z0, z1 = L.VIEWS["port"]
    y, z = (y0 + y1) / 2, (z0 + z1) / 2
    for d, tone in ((0.0, (30, 30, 32)), (1.0, (9, 9, 10))):
        view.poly([(y - 9.3 + d, z + 4.9 - d), (y + 9.3 - d, z + 4.9 - d), (y + 7.9 - d, z - 4.9 + d), (y - 7.9 + d, z - 4.9 + d)], tone)
    for count, up in ((5, 1.4), (4, -1.4)):
        for k in range(count):
            at = y + (k - (count - 1) / 2) * 2.77
            view.box(at - 0.45, at + 0.45, z + up - 0.55, z + up + 0.55, (176, 172, 164))
    return view.reg


def bay(name_, stickers, draw):
    """One of the back's bays, seen from behind: the cream over the navy, its white sticker, and what draw adds."""
    view = View(name_, TONE["case"])
    x0, x1, z0, _ = L.VIEWS[name_]
    view.box(x0, x1, z0, L.SEAM[-1][1], TONE["navy"])
    (a, b, low, high), words = stickers
    view.box(a, b, low, high, TONE["sticker"])
    mirror = Image.new("RGBA", view.reg.img.size, (0, 0, 0, 0))        # the region is seen from the front: words go in the other way round
    keep, view.reg.img = view.reg.img, mirror
    view.reg.draw = ImageDraw.Draw(mirror)
    for word, font, size, x in words:
        view.text(word, font, size, x0 + x1 - x, (low + high) / 2, TONE["grey"])
    view.reg.img = keep
    view.reg.img.alpha_composite(ImageOps.mirror(mirror))
    view.reg.draw = ImageDraw.Draw(view.reg.img)
    draw(view)
    return view.reg


def bay_a(view):
    view.box(97.0, 105.4, 7.0, 18.2, (40, 42, 44))          # the adaptor's socket
    view.box(62.6, 85.0, 9.8, 16.2, TONE["dark"])           # the power switch's hole
    view.reg.circle(101.0 - view.x0, view.y1 - 13.3, 3.1, fill=(8, 8, 9))
    view.reg.circle(101.0 - view.x0, view.y1 - 13.3, 0.8, fill=(190, 186, 178))


def bay_b(view):
    view.box(-106.5, -97.4, 6.4, 15.6, TONE["case"])        # the channel switch under a tongue of the shell
    view.box(-106.5, -97.4, 6.4, 11.0, (58, 58, 58))
    view.box(-104.5, -99.6, 7.0, 10.6, (20, 20, 21))
    view.reg.circle(-82.0 - view.x0, view.y1 - 13.1, 6.2, fill=TONE["dark"])


# ---- The cartridge -----------------------------------------------------------------------------------------------------------------

def cartridge(made_up):
    """The label as Tsukuda's are: on blue, the game's name and the maker's over its painting, and the name again on the fold over the top."""
    game = S.made_up(*GAME, made_up)
    view = View("cart", TONE["label"])
    img = view.reg.img
    (a, b), (c, d) = view.p(-33.4, 46.5), view.p(33.4, 1.6)
    size = round(c - a), round(d - b)
    img.paste(ImageOps.fit(game.keyart.convert("RGB"), size, Image.LANCZOS, centering=(0.5, 0.45)), (round(a), round(b)))
    logo = lambda w, h, k=view.reg.sx: ImageOps.contain(game.logo, (round(w * k), round(h * k)), Image.LANCZOS)  # noqa: E731
    small = logo(33.0, 9.5)
    at = view.p(-32.5, 57.5)
    img.alpha_composite(small, (round(at[0]), round(at[1])))
    view.stamp(maker(), 9.6, 32.6, 50.0, 52.8, TONE["white"])
    fold = View("cart_top", TONE["label"])
    big = logo(50.0, 8.2)
    at = fold.p(0.0, 12.0)
    fold.reg.img.alpha_composite(big, (round(at[0] - big.width / 2), round(at[1])))
    fold.text("FOR OTHELLO MULTIVISION", "arialbd.ttf", 2.0, 12.0, 1.9, TONE["white"])
    return [view.reg, fold.reg]


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), TONE["case"])
    bays = (("bay_a", ((54.9, 107.4, 18.7, 25.8), (("ACアダプター", "msgothic.ttc", 3.0, 97.5), ("ON", "arial.ttf", 3.2, 75.5), ("OFF", "arial.ttf", 3.2, 61.0))), bay_a),
            ("bay_b", ((-111.7, -71.5, 20.2, 25.5), (("RF", "arial.ttf", 3.2, -79.5), ("2ch/1ch", "arial.ttf", 3.0, -101.0))), bay_b))
    regions = dict(top=top(), flap=flap(), port=port(), **{name_: bay(name_, *rest) for name_, *rest in bays})
    regions["cart"], regions["cart_top"] = cartridge(made_up)
    for name_, reg in regions.items():
        reg.paste(image)
        margin(image, L.REGIONS[name_], L.MARGIN)
    swatches(image, L.SWATCHES, {name_: rgb(colour) for name_, colour in L.COLOURS.items()})
    path = os.path.join(out, "multivision_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
