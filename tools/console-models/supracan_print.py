"""The Super A'Can card's printing (supracan_print.png), for the console theme's Super A'Can model (supracan.py and supracan_pad.py).

One image, laid out as supracan_layout.REGIONS says, each region in the millimetres the model maps it in: the console from above (the words, the
lines between its parts, the logo moulded at its front), the hollow in its front with the two ports, the back's sockets, the cover over the
expansion's contacts, the height of its walls (the line where the case's halves meet), the controller from above, a cartridge's face (a made-up
game's label) and the swatches plain parts take their colour from.

The logo is traced from Evan-Amos's public domain photograph of the controller; the words are drawn stroke by stroke (GLYPHS), to the widths and
heights measured on the photographs. Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system Python
(Pillow):

    python tools/console-models/supracan_print.py artifacts/made-up-games <out folder>
"""

import os
import sys

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screens_print as S  # noqa: E402
import supracan_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
WHITE = rgb(L.WHITE)
GAME = ("Stormfist (Europe)", "snes")                       # a made-up 16-bit fighter, as the A'Can's own Sango Fighter was

# The words' wide square letters: each a few strokes on a box 1 wide and 1 high.
GLYPHS = dict(
    A=(((0, 0), (.36, 1), (.64, 1), (1, 0)), ((.17, .32), (.83, .32))), B=(((0, 0), (.92, 0), (1, .25), (.85, .5), (1, .75), (.92, 1), (0, 1), (0, 0)), ((0, .5), (.85, .5))),
    C=(((1, .25), (1, .08), (.9, 0), (.1, 0), (0, .1), (0, .9), (.1, 1), (.9, 1), (1, .92), (1, .75)),), E=(((1, 0), (0, 0), (0, 1), (1, 1)), ((0, .5), (.92, .5))),
    F=(((0, 0), (0, 1), (1, 1)), ((0, .48), (.9, .48))), H=(((0, 0), (0, 1)), ((1, 0), (1, 1)), ((0, .5), (1, .5))), I=(((.5, 0), (.5, 1)),),
    J=(((0, .3), (0, .1), (.1, 0), (.9, 0), (1, .1), (1, 1)),), L=(((0, 1), (0, 0), (1, 0)),), N=(((0, 0), (0, 1), (1, 0), (1, 1)),),
    O=(((.1, 0), (.9, 0), (1, .1), (1, .9), (.9, 1), (.1, 1), (0, .9), (0, .1), (.1, 0)),), P=(((0, 0), (0, 1), (.9, 1), (1, .9), (1, .48), (.9, .38), (0, .38)),),
    R=(((0, 0), (0, 1), (.9, 1), (1, .9), (1, .5), (.9, .4), (0, .4)), ((.6, .4), (1, 0))),
    S=(((0, 0), (.9, 0), (1, .1), (1, .4), (.9, .5), (.1, .5), (0, .6), (0, .9), (.1, 1), (1, 1)),), T=(((0, 1), (1, 1)), ((.5, 1), (.5, 0))),
    U=(((0, 1), (0, .1), (.1, 0), (.9, 0), (1, .1), (1, 1)),), W=(((0, 1), (.25, 0), (.5, .9), (.75, 0), (1, 1)),), X=(((0, 0), (1, 1)), ((0, 1), (1, 0))),
    Y=(((0, 1), (.5, .45), (1, 1)), ((.5, .45), (.5, 0))))
NARROW = dict(I=0.3, W=1.35)


def tone(colour, k):
    return tuple(min(255, round(v * k)) for v in colour)


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.name = name
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def poly(self, points, colour):
        self.reg.draw.polygon([self.p(*q) for q in points], fill=colour)

    def box(self, x0, x1, y0, y1, colour, r=0.0):
        self.reg.rect_(x0 - self.x0, self.y1 - y1, x1 - self.x0, self.y1 - y0, colour, r=r)

    def disc(self, x, y, r, colour):
        self.reg.circle(x - self.x0, self.y1 - y, r, colour)

    def ring(self, x, y, r, colour, width):
        self.reg.circle(x - self.x0, self.y1 - y, r, None, outline=colour, width=width)

    def line(self, points, colour, width):
        self.reg.line([(x - self.x0, self.y1 - y) for x, y in points], colour, width)

    def word(self, text, x0, x1, foot, high, weight, colour=WHITE):
        """A word in the wide letters from x0 to x1, its strokes weight wide."""
        widths = [0.45 if c == " " else NARROW.get(c, 1.0) for c in text]
        gap = 1.45 * weight
        unit = (x1 - x0 - weight - gap * (len(text) - 1)) / sum(widths)
        x = x0 + weight / 2
        for c, w in zip(text, widths):
            for stroke in GLYPHS.get(c, ()):
                points = [(x + a * w * unit, foot + weight / 2 + b * (high - weight)) for a, b in stroke]
                self.line(points, colour, weight)
                for q in points:
                    self.disc(*q, weight * 0.48, colour)
            x += w * unit + gap

    def logo(self, loops, place, colour, edge=None, width=0.0):
        """Loops of traced points, place(point) standing them in the view; edge: their outline's tone."""
        for loop in loops:
            points = [place(q) for q in loop]
            self.poly(points, colour)
            if edge:
                self.line([*points, points[0]], edge, width)


# ---- The console -----------------------------------------------------------------------------------------------------------------

def ball(v, place, scale, body, drops, shine):
    """The logo's ball with its tail, its three drops and its highlight: place stands a traced point, scale is a unit's millimetres."""
    b = L.BALL
    v.disc(*place(b["at"]), b["r"] * scale, body)
    v.poly([place(q) for q in b["tail"]], body)
    v.poly([place(b["at"]), *(place(q) for q in (b["tail"][0], b["tail"][-1]))], body)
    for loop, ink in zip(b["drops"], drops):
        v.poly([place(q) for q in loop], ink)
    x, y, rx, ry = b["shine"]
    (px, py) = place((x, y))
    v.reg.draw.ellipse([*v.p(px - rx * scale, py + ry * scale), *v.p(px + rx * scale, py - ry * scale)], fill=shine)


def moulded_logo(v):
    """The logo moulded at the front right: smooth shapes in the grained plastic, a ring round them."""
    case = C["case"]
    light, dark = tone(case, 1.2), tone(case, 0.74)
    x, y, r = L.LOGO["ring"]
    v.ring(x, y, r, dark, 0.55)
    v.ring(x, y - 0.3, r, light, 0.25)
    bx, by, br = L.LOGO["ball"]
    k = br / L.BALL["r"]
    for off, body in ((0.35, dark), (-0.3, light), (0.0, tone(case, 0.88))):       # the far edge in shade, the near one lit
        ball(v, lambda q: (bx + (q[0] - 250.0) * k, by - (q[1] - 483.0) * k + off), k, body, (body,) * 3, body)
    x0, x1, foot = L.LOGO["word"]
    k = (x1 - x0) / (1685 - 410)
    for off, ink in ((0.25, dark), (-0.25, light), (0.0, tone(case, 0.88))):
        place = lambda q, off=off: (x0 + (q[0] - 410) * k, foot - (q[1] - 585) * k + off)  # noqa: E731
        v.logo(L.WORD, place, ink)
        v.logo([L.WORD_HOLE], place, case)


def top():
    v = View("top", C["case"])
    seam = tone(C["case"], 0.58)
    g, h = L.GROOVE, L.HOUSING
    for s in (-g, g):                                       # the lines between the middle and the sides, and round the housing
        v.line([(s, v.y0), (s, L.PANEL["y"][0])], seam, 1.1)
        v.line([(s, h["y"][1]), (s, v.y1)], seam, 1.1)
    for s in (-h["x"], h["x"]):
        v.line([(s, h["y"][0]), (s, h["y"][1])], seam, 1.1)
    v.line([(-h["x"], h["y"][0] - 0.2), (h["x"], h["y"][0] - 0.2)], tone(C["case"], 0.62), 0.9)
    v.line([(-h["x"], h["y"][1] + 0.2), (h["x"], h["y"][1] + 0.2)], tone(C["case"], 0.62), 0.9)
    # The flap, its two ridges, its words and the arrow.
    x0, x1, y0, y1 = L.FLAP["rect"]
    v.box(x0, x1, y0, y1, C["flap"])
    for s in (-48.9, 48.9):
        v.box(s - 1.1, s + 1.1, 149.4, 167.0, tone(C["flap"], 0.66), r=1.0)
        v.box(s - 0.6, s + 0.8, 149.6, 166.8, tone(C["flap"], 1.12), r=0.7)
    v.word("USE CASSETTE WITH FUNTECH ONLY", -35.7, 35.7, 157.2, 2.6, 0.62)
    for s in (-1, 1):
        v.poly([(s * 0.7, 149.5), (s * 0.7, 153.4), (s * 5.6, 153.4)], tone(C["flap"], 0.7))
    # The controls' words.
    v.word("POWER", -54.7, -38.1, 101.1, 2.7, 0.78)
    v.word("EJECT", -7.0, 9.0, 97.6, 2.7, 0.78)
    v.word("RESET", 39.8, 55.8, 97.6, 2.7, 0.78)
    v.word("ON", -68.6, -64.1, 84.0, 2.0, 0.4)
    v.word("OFF", -69.5, -63.2, 77.2, 2.0, 0.4)
    x0, x1, y0, y1 = L.EJECT["rect"]                        # the gap round EJECT
    v.box(x0 - 0.9, x1 + 0.9, y0 - 0.9, y1 + 0.7, tone(C["case"], 0.7), r=1.8)
    v.box(x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, C["case"], r=1.3)
    for name in ("EJECT", "RESET"):                         # the hollow a finger goes in
        control = getattr(L, name)
        x0, x1, y0, y1 = control["rect"]
        v.ring((x0 + x1) / 2, (y0 + y1) / 2, control["dimple"], tone(C["case"], 0.82), 0.3)
    # The power light's window: clear, dark round its edge, nothing lit behind it.
    (x, y), (w, d) = L.LIGHT["at"], L.LIGHT["size"]
    v.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, tone(C["case"], 0.36), r=w / 2)
    v.box(x - w / 2 + 0.7, x + w / 2 - 0.7, y - d / 2 + 0.7, y + d / 2 - 1.3, C["window"], r=w / 2 - 0.7)
    v.box(x - 0.4, x + 0.7, y - 1.6, y + 2.6, tone(C["window"], 1.2), r=0.5)
    moulded_logo(v)
    return v


def front():
    """The hollow's back wall, square on: the ports' pins and the players' numbers."""
    v = View("front", C["case"])
    n, p = L.NUMBERS, L.PORTS
    for s, digit in ((-1, "1"), (1, "2")):
        x = s * n["x"]
        for off, k in ((0.3, 0.5), (-0.25, 1.45), (0.0, 0.8)):
            v.ring(x, n["z"] + off, n["r"], tone(C["case"], k), 0.45)
        for off, k in ((0.3, 0.45), (-0.2, 1.5), (0.0, 0.7)):
            v.reg.text(digit, "georgiab.ttf", 5.4, x - v.x0, v.y1 - n["z"] - off - 0.3, tone(C["case"], k))
        w, low, h = p["size"]
        v.poly([(s * p["x"] + u, p["z"] + up) for u, up in ((1 - low / 2, 0.5 - h / 2), (low / 2 - 1, 0.5 - h / 2), (w / 2, h / 2), (-w / 2, h / 2))], C["dark"])
        for row, count, z in ((0, 5, 1.5), (1, 4, -1.4)):
            for k in range(count):
                v.disc(s * p["x"] + (k - (count - 1) / 2) * 2.77, p["z"] + z, 0.5, C["pin"])
    return v


def back():
    """The sockets' wall, x as it's looked at."""
    v = View("back", C["case"])
    z = L.SOCKET_Z
    for name, x in L.SOCKETS.items():
        r = 5.3 if name in ("red", "white", "yellow", "rf") else 4.3
        v.disc(-x, z, r, C["dark"])
    for text, x, size in (("R", 2.6, 2.6), ("AUDIO", 12.4, 2.6), ("L", 22.0, 2.6), ("VIDEO", 32.2, 2.6), ("RF", 64.4, 2.6), ("POWER", 79.0, 2.6)):
        for off, k in ((0.18, 0.62), (-0.14, 1.22), (0.0, 0.9)):
            v.reg.text(text, "arial.ttf", size * 1.25, x - v.x0, v.y1 - 13.6 - off, tone(C["case"], k))
    v.box(v.x0, v.x1, 7.0, 7.5, tone(C["case"], 1.2))
    v.box(v.x0, v.x1, 6.6, 7.0, tone(C["case"], 0.7))
    return v


def side():
    """The cover over the expansion's contacts, in the lower half of the right side's block, and the catch over it."""
    v = View("side", C["case"])
    line, seam = tone(C["case"], 0.5), L.SEAM
    v.box(v.x0, v.x1, seam - 0.4, seam + 0.4, line)
    v.line([(118.0, seam), (118.0, 3.0), (206.5, 3.0), (206.5, seam)], tone(C["case"], 0.62), 0.7)
    v.box(166.0, 184.0, seam, seam + 4.6, tone(C["case"], 0.6))
    v.box(167.0, 183.4, seam, seam + 3.6, tone(C["case"], 0.84))
    v.box(163.0, 166.0, seam - 2.6, seam, C["dark"])
    return v


def wall():
    """The walls from the table up: the line where the case's two halves meet."""
    v = View("wall", C["case"])
    v.box(v.x0, v.x1, L.SEAM - 0.45, L.SEAM + 0.45, tone(C["case"], 0.48))
    v.box(v.x0, v.x1, L.SEAM - 0.9, L.SEAM - 0.45, tone(C["case"], 1.12))
    return v


# ---- The cartridge, the controller -------------------------------------------------------------------------------------------------

def face(made_up):
    """The cartridge's face: the label (a made-up game's painting and logo, the A'can mark and a number), the ribs and two windows under it."""
    cart = C["cart_face"]                                   # less red than its sides: the launcher lights what faces the viewer warmly
    v = View("face", cart)
    for k in range(15):                                     # the ribs under the label
        z = 8.0 + 2.25 * k
        v.box(-45.0, 45.0, z, z + 0.9, tone(cart, 0.72))
    for s in (-45.0, 45.0):
        v.line([(s, 6.4), (s, L.CART["high"])], tone(cart, 0.6), 0.6)
    for x in (-20.6, 20.6):
        v.box(x - 10.9, x + 10.9, 28.2, 35.2, tone(cart, 1.1))
        v.box(x - 10.0, x + 10.0, 29.2, 34.4, C["dark"])
    v.box(-49.6, 49.6, 41.0, 78.8, tone(cart, 0.5), r=3.2)
    v.box(-49.0, 49.0, 41.6, 78.2, (244, 243, 238), r=2.6)
    game = S.made_up(*GAME, made_up)
    a, b = v.p(-48.2, 77.4)
    c, d = v.p(48.2, 42.4)
    art = ImageOps.fit(game.keyart, (round(c - a), round(d - b)), Image.LANCZOS, centering=(0.5, 0.35))
    mask = Image.new("L", art.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, art.width - 1, art.height - 1], radius=round(2.0 * v.reg.sx), fill=255)
    v.reg.img.paste(art, (round(a), round(b)), mask)
    k = min((c - a) * 0.55 / game.logo.width, (d - b) * 0.36 / game.logo.height)
    logo = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
    v.reg.img.alpha_composite(logo, (round(c - logo.width - 2.5 * v.reg.sx), round(d - logo.height - 2.5 * v.reg.sy)))
    v.box(-46.2, -36.4, 67.4, 77.0, (246, 246, 243))
    at = lambda q: (-41.6 + (q[0] - 250.0) * 0.0222, 72.9 - (q[1] - 483.0) * 0.0222)  # noqa: E731
    ball(v, at, 0.0222, (18, 84, 52), ((206, 42, 90), (236, 168, 40), (34, 84, 168)), (150, 196, 170))
    at = lambda q: (-45.0 + (q[0] - 410) * 0.0058, 67.9 - (q[1] - 585) * 0.0058)  # noqa: E731
    v.logo(L.WORD, at, (200, 32, 40))
    return v


def pad():
    v = View("pad", C["pad"])
    base = C["pad"]
    x, y = L.DPAD["at"]
    v.ring(x, y, L.DPAD["well"] + 0.5, tone(base, 1.14), 0.5)
    v.ring(x, y, L.DPAD["well"], tone(base, 0.55), 0.6)
    v.disc(x, y, L.DPAD["well"] - 0.6, tone(base, 0.82))
    v.disc(x, y, L.DPAD["disc"] + 0.8, C["well"])
    arm, half = L.DPAD["arm"] + 0.8, L.DPAD["half"] + 0.8
    v.box(x - arm, x + arm, y - half, y + half, C["well"], r=1.0)
    v.box(x - half, x + half, y - arm, y + arm, C["well"], r=1.0)
    for x, y in L.KEYS.values():
        v.disc(x, y, L.KEY["r"] + 0.7, C["well"])
    w, h = L.PILLS["size"]
    for name in ("select", "start"):
        x, y = L.PILLS[name]
        v.box(x - w / 2 - 0.6, x + w / 2 + 0.6, y - h / 2 - 0.6, y + h / 2 + 0.6, C["well"], r=h / 2 + 0.6)
        v.reg.text(name.upper(), "arialnb.ttf", 3.0, x - v.x0, v.y1 - (y - 5.2), WHITE)
    for letter, x, y, w in (("Y", 62.6, 9.9, 3.1), ("B", 76.3, -0.9, 3.1), ("X", 39.4, -10.9, 3.4), ("A", 53.1, -21.2, 3.5)):
        v.word(letter, x - w / 2, x + w / 2, y, 2.6, 0.75)
    plate = L.traced(L.PLATE)
    v.logo([plate], lambda q: q, C["plate"], tone(base, 0.5), 0.55)
    mark = tone(C["plate"], 1.26)
    place = lambda q: L.traced([q])[0]  # noqa: E731
    ball(v, place, L.TRACE, mark, (mark,) * 3, C["plate"])
    v.logo(L.WORD, place, mark)
    v.logo([L.WORD_HOLE], place, C["plate"])
    return v


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), front(), back(), side(), wall(), face(made_up), pad()):
        view.reg.paste(image)
        margin(image, L.REGIONS[view.name], L.MARGIN)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "supracan_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
