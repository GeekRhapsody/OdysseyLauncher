"""The Casio PV-1000 card's printing (pv1000_print.png), for the console theme's PV-1000 model (pv1000.py).

One image, laid out as pv1000_layout.REGIONS says, each region in the millimetres the model maps it in: the console from above (the grooves, the
vents, the lamp's window, the lettering), its ends, the line where its halves meet, the two sockets, the joystick from above, its sides and its end, a
game pack's label and the swatches plain parts take their colour from. The grooves are printed, not cut: they're half a pixel wide in the grid, where
the mipmaps blend them and an edge would break into dots.

The lettering is traced from Evan-Amos's public domain photographs (pv1000_lettering.svg). The pack is laid out as the real ones are, from scans, with
a made-up arcade game from tools/made-up-games: make that library first (tools/made-up-games/README.md), then run it with the system Python (Pillow):

    python tools/console-models/pv1000_print.py artifacts/made-up-games <out folder>
"""

import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pv1000_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from atari7800_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
CASE, WHITE, AQUA = C["case"], rgb(L.WHITE), rgb(L.AQUA)
GAME = ("musemyhm", "arcade")                               # a made-up arcade game of 1982, ported as the PV-1000's games were
NUMBER = "GPA-120"                                          # past the real series' numbers
FINE = 4                                                    # the lettering's oversampling
PANEL, BAND, RED = (26, 24, 120), (214, 22, 24), (226, 40, 52)


def tone(k, colour=CASE):
    return tuple(min(255, round(v * k)) for v in colour)


def lettering():
    """pv1000_lettering.svg's traced loops, by name."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pv1000_lettering.svg"), encoding="utf-8") as f:
        text = f.read()
    return {name: [[tuple(map(float, p.split(","))) for p in loop.split()] for loop in re.findall(r"M([^z]+)z", d)]
            for name, d in re.findall(r'id="(\w+)"[^>]* d="([^"]+)"', text)}


LETTERS = lettering()


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground=CASE):
        self.name = name
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def box(self, x0, x1, y0, y1, colour, r=0.0):
        self.reg.rect_(x0 - self.x0, self.y1 - y1, x1 - self.x0, self.y1 - y0, colour, r=r)

    def disc(self, x, y, r, colour):
        self.reg.circle(x - self.x0, self.y1 - y, r, colour)

    def ring(self, x, y, r, colour, width):
        self.reg.circle(x - self.x0, self.y1 - y, r, None, outline=colour, width=width)

    def text(self, text, font, size, x, y, colour, anchor="mm"):
        self.reg.text(text, font, size, x - self.x0, self.y1 - y, colour, anchor=anchor)

    def stamp(self, loops, place, colour):
        """Traced loops in one colour, place(point) standing each of their points in the view."""
        w, h = self.reg.img.size
        ink = Image.new("1", (w * FINE, h * FINE))
        for loop in loops:
            one = Image.new("1", ink.size)
            ImageDraw.Draw(one).polygon([tuple(c * FINE for c in self.p(*place(q))) for q in loop], fill=1)
            ink = ImageChops.logical_xor(ink, one)
        self.reg.img.paste(colour, (0, 0), ink.convert("L").resize((w, h), Image.BOX))

    def traced(self, name, colour):
        """A traced word where it was traced."""
        self.stamp(LETTERS[name], lambda q: (q[0], -q[1]), colour)


def groove(view, low, width, x0, x1, deep=1.0):
    """A groove across a view from low up: dark, darkest against its near wall, the far edge catching the light."""
    view.box(x0, x1, low, low + width, tone(1 - 0.42 * deep))
    view.box(x0, x1, low, low + 0.4, tone(1 - 0.6 * deep))
    view.box(x0, x1, low + width, low + width + 0.35, tone(1 + 0.16 * deep))


# ---- The console -----------------------------------------------------------------------------------------------------------------

def top():
    v = View("top")
    for low in L.GROOVES:
        groove(v, low, L.GROOVE, v.x0, v.x1)
        for a, b in zip((-L.VENTS["x"], *(x + L.VENTS["bar"] / 2 for x in L.VENTS["bars"])), (*(x - L.VENTS["bar"] / 2 for x in L.VENTS["bars"]), L.VENTS["x"])):
            v.box(a, b, low + 0.1, low + L.GROOVE, tone(0.2))
    groove(v, *L.LINE, v.x0, v.x1)
    v.box(*L.LAMP["x"], *L.LAMP["y"], (98, 36, 48))
    v.box(*L.LAMP["x"], L.LAMP["y"][1] - 0.4, L.LAMP["y"][1], (40, 20, 32))
    x0, x1, foot, high = L.POWER
    for off, k in ((-0.18, 1.14), (0.18, 0.76), (0.0, 0.93)):                   # moulded: its edges alone show
        for letter, x in zip("POWER", (0.09, 0.30, 0.53, 0.74, 0.92)):
            v.text(letter, "arialbd.ttf", high * 1.05, x0 + (x1 - x0) * x, foot + high / 2 + off, tone(k))
    v.traced("pv1000", AQUA)
    v.traced("casio", WHITE)
    d = L.DOTS
    for y in d["y"]:
        for k in range(d["count"]):
            v.disc(d["x"][0] + (d["x"][1] - d["x"][0]) * k / (d["count"] - 1), y, d["r"], AQUA)
    v.traced("use", WHITE)
    v.traced("arrow", WHITE)
    return v


def side():
    """The ends: y across, z up. The grooves come down over them."""
    v = View("side")
    for low, width in [(g, L.GROOVE) for g in L.GROOVES] + [L.LINE]:
        v.box(low, low + width, v.y0, v.y1, tone(0.58))
        v.box(low, low + 0.4, v.y0, v.y1, tone(0.4))
        v.box(low + width, low + width + 0.35, v.y0, v.y1, tone(1.16))
    seam(v)
    return v


def seam(v, high=L.SEAM):
    """The line where a case's halves meet, the lower one a little behind it."""
    v.box(v.x0, v.x1, high - 0.75, high, tone(0.36))
    v.box(v.x0, v.x1, high, high + 0.35, tone(1.1))


def wall():
    v = View("wall")
    seam(v)
    return v


def front():
    """The sockets, in the floor of their recess."""
    v = View("front", tone(0.9))
    v.box(v.x0, v.x1, L.SEAM - 0.3, L.SEAM, tone(0.5))
    for x in L.SOCKETS["at"]:
        y, r = L.SOCKETS["high"], L.SOCKETS["size"]
        v.disc(x, y, r + 0.9, tone(0.66))
        v.disc(x, y, r, C["black"])
        v.ring(x, y, r - 0.9, (150, 146, 136), 0.55)
        v.disc(x, y, r - 1.5, (70, 69, 68))
        for a, b in ((-2.3, 1.9), (0.0, 1.9), (2.3, 1.9), (-2.3, -0.3), (0.1, -0.3), (2.3, -0.3), (-1.3, -2.5), (1.3, -2.5)):
            v.box(x + a - 0.75, x + a + 0.75, y + b - 0.75, y + b + 0.75, (16, 15, 15))
    return v


# ---- The joystick ----------------------------------------------------------------------------------------------------------------

def joy():
    """The joystick from above: the lines down its panel, the ribs' grooves past them, the lettering."""
    v = View("joy")
    first, pitch, count, wide = L.JOY["groove"]
    for s in (-1, 1):
        for k in range(count):
            y = first + pitch * k
            a, b = sorted((s * (L.JOY["panel"] + 0.6), s * 40.0))
            v.box(a, b, y, y + wide, tone(0.55))
            v.box(a, b, y + wide, y + wide + 0.35, tone(1.16))
        v.box(*sorted((s * L.JOY["panel"], s * (L.JOY["panel"] + 0.45))), 6.0, v.y1, tone(0.5))
    x0, x1 = -7.2, 7.2
    for off, k in ((-0.15, 1.12), (0.15, 0.78), (0.0, 0.94)):
        v.text("ATTACK-B", "arialbd.ttf", 2.1, (x0 + x1) / 2, 56.2 + off, tone(k))
    for s in (-1, 1):
        v.ring(s * L.BUTTONS["x"], L.BUTTONS["y"], L.BUTTONS["r"] + 0.95, tone(0.7), 0.7)
    for name in ("tj1", "emblem", "start", "select"):
        v.traced(name, WHITE)
    return v


def joy_side():
    v = View("joy_side")
    first, pitch, count, wide = L.JOY["groove"]
    for k in range(count):
        y = first + pitch * k
        v.box(y, y + wide, v.y0, v.y1, tone(0.45))
        v.box(y + wide, y + wide + 0.35, v.y0, v.y1, tone(1.14))
    seam(v, L.JOY["seam"])
    return v


def end():
    """The end the cable leaves by, as it's looked at: MAIN ATTACK and the slot its switch slides in."""
    v = View("end")
    seam(v, L.JOY["seam"])
    a, b = L.SLIDE["slot"]
    for x in (-L.JOY["panel"], L.JOY["panel"]):
        v.box(x - 0.2, x + 0.2, L.SLIDE["z"][1], v.y1, tone(0.5))
    v.box(a, b, *L.SLIDE["z"], tone(0.55))
    v.box(a, b, L.SLIDE["z"][1] - 1.6, L.SLIDE["z"][1], tone(0.35))
    for name in ("main", "ways"):                            # seen from behind, and traced with its height counted from the panel
        v.stamp(LETTERS[name], lambda q: (-q[0], L.JOY["high"] - q[1]), WHITE)
    return v


# ---- The game pack ---------------------------------------------------------------------------------------------------------------

def logo(v, game, x0, x1, y0, y1):
    """The game's logo, as large as fits."""
    (a, b), (c, d) = v.p(x0, y1), v.p(x1, y0)
    k = min((c - a) / game.logo.width, (d - b) / game.logo.height)
    art = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
    v.reg.img.paste(art, (round((a + c - art.width) / 2), round((b + d - art.height) / 2)), art)


def face(game):
    """The pack's face: the blue panel that stands out of the slot, the red band, the number and the warning."""
    v, c = View("face", C["cart"]), L.CART
    high = c["size"][1]
    a, b = (x - c["size"][0] / 2 for x in c["label"])
    down = lambda y: high - y  # noqa: E731
    v.box(a, b, down(c["panel"]), high, PANEL)
    v.box(a, b, down(c["end"]), down(c["panel"]), (244, 244, 240))
    v.box(a, b, down(c["band"][1]), down(c["band"][0]), BAND)
    casio(v, 0.0, down(3.2), 4.4, WHITE)
    logo(v, game, a + 6.0, b - 6.0, down(26.2), down(7.0))
    v.text(f"© {game.year} {game.publisher.upper()}", "arialbd.ttf", 2.0, b - 4.0, down(27.8), WHITE, anchor="rm")
    v.text("PV-1000専用ゲームカートリッジ", "YuGothB.ttc", 3.4, -3.0, down(36.0), WHITE)
    v.text(NUMBER, "ariblk.ttf", 3.6, 0.0, down(43.0), (20, 20, 24))
    v.box(b - 20.0, b, down(45.5), down(33.0), (244, 244, 240))
    v.text("手　前", "YuGothB.ttc", 4.2, b - 10.0, down(37.6), RED)
    for k, line in enumerate(("ご注意…PV-1000にはPV-1000専用ゲーム・カートリッジを使用してください。", "抜き差しは、電源スイッチを切ってからおこなってください。")):
        v.text(line, "YuGothM.ttc", 2.0, a + 9.0, down(49.5 + 3.2 * k), (40, 40, 44), anchor="lm")
    return v


def casio(v, x, y, high, colour):
    """CASIO as on the console, its middle at (x, y)."""
    loops = LETTERS["casio"]
    xs, ys = [p[0] for loop in loops for p in loop], [p[1] for loop in loops for p in loop]
    k, cx, cy = high / (max(ys) - min(ys)), (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    v.stamp(loops, lambda q: (x + (q[0] - cx) * k, y - (q[1] - cy) * k), colour)


def cap(game):
    """The pack's top end: the label carried over it, its number in a white square."""
    v, c = View("cap", C["cart"]), L.CART
    a, b = (x - c["size"][0] / 2 for x in c["label"])
    v.box(a, b, v.y0, v.y1 - 1.0, PANEL)
    logo(v, game, a + 8.0, b - 26.0, -6.0, 6.0)
    v.box(b - 20.0, b - 12.0, -4.0, 4.0, (244, 244, 240))
    v.text("20", "ariblk.ttf", 5.0, b - 16.0, 0.0, RED)
    return v


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    game = S.made_up(*GAME, made_up)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
    for view in (top(), side(), wall(), front(), joy(), joy_side(), end(), face(game), cap(game)):
        view.reg.paste(image)
        margin(image, L.REGIONS[view.name], L.MARGIN)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "pv1000_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
