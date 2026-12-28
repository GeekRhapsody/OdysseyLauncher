"""The SG-1000 card's printing (sg1000_print.png), for the console theme's SG-1000 model (sg1000.py).

One image, laid out as sg1000_layout.REGIONS says, each region in the millimetres the model maps it in: the console's label (SEGA on
brushed metal, the red stripe, SG-1000 and Computer Video Game on the blue, "power on" and "hold"), its grilles, the joystick's label, the second
player's port, the cartridge's label and top (a made-up game from tools/made-up-games) and the swatches plain parts take their colour from.

The lettering is sg1000_lettering.svg, the console's own, traced from Evan-Amos's public domain photographs. Make the made-up games'
library first (tools/made-up-games/README.md), then run it with the system Python (Pillow, NumPy, SciPy):

    python tools/console-models/sg1000_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screens_print as S  # noqa: E402
import sg1000_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

INK = {name: rgb(colour) for name, colour in L.INKS.items()}
GAME = ("spellbrk", "arcade")            # a made-up arcade game of 1980, ported


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def poly(self, points, colour):
        self.reg.draw.polygon([self.p(*q) for q in points], fill=colour)

    def box(self, x0, x1, y0, y1, colour):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], colour)

    def word(self, name, colour, k=1.0, x=0.0, y=0.0):
        """One of the traced words, k its size, moved by (x, y): a letter's counter takes away from it."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(x + u * k, y - v * k) for u, v in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(colour, (0, 0), mask)


def brushed(view):
    """The label's metal: its fine grain along it, and the slow sheen across it, brightest left of the middle."""
    w, h = view.reg.img.size
    rows = np.random.default_rng(1000).normal(0.0, 1.0, h)
    along = np.linspace(-1.0, 1.0, w)
    tone = (0.93 + 0.12 * np.exp(-((along + 0.25) / 0.45) ** 2))[None, :] * (1.0 + 0.018 * rows[:, None])
    view.reg.img = Image.fromarray(np.clip(np.array(INK["silver"]) * tone[..., None], 0, 255).astype(np.uint8)).convert("RGBA")
    view.reg.draw = ImageDraw.Draw(view.reg.img)


def white(a, b):
    """The white of what's printed on the top between two of its points, (y, z): the case's, as the plastic beside it shows it once the light is
    baked in, less what's baked into the print."""
    (y0, z0), (y1, z1) = a, b
    long = math.hypot(y1 - y0, z1 - z0)
    n = (0.0, (z0 - z1) / long, (y1 - y0) / long)
    share = L.lit(n) / (0.7 + 0.3 * L.lit(n))
    linear = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4  # noqa: E731
    return tuple(round(255 * (1.055 * (linear(v / 255) * share) ** (1 / 2.4) - 0.055)) for v in rgb(L.COLOURS["case"]))


def label():
    """The console's label: the metal, its blue frame, the red stripe, the blue panel with the metal line along its foot, the words."""
    view, long = View("label", INK["blue"]), L.LABEL_LONG
    half = lambda s, d=0.0: L.LABEL["front"][2] + (L.LABEL["back"][2] - L.LABEL["front"][2]) * s / long - d  # noqa: E731
    band = lambda s0, s1, d, colour: view.poly([(-half(s0, d), s0), (half(s0, d), s0), (half(s1, d), s1), (-half(s1, d), s1)], colour)  # noqa: E731
    brushed(view)
    metal = view.reg.img.copy()
    view.box(view.x0, view.x1, view.y0, view.y1, white(L.LABEL["front"][:2], L.LABEL["back"][:2]))
    band(0.0, long, 0.0, INK["blue"])
    mask = Image.new("L", metal.size, 0)
    for s0, s1, d in ((22.7, long - 1.8, 2.1), (1.8, 4.0, 2.4)):
        ImageDraw.Draw(mask).polygon([view.p(*q) for q in ((-half(s0, d), s0), (half(s0, d), s0), (half(s1, d), s1), (-half(s1, d), s1))], fill=255)
    view.reg.img.paste(metal, (0, 0), mask)
    band(18.4, 22.7, 2.0, INK["red"])
    for name, ink in (("sega", "blue"), ("model", "red"), ("name", "white"), ("power", "red"), ("hold", "red")):
        view.word(name, INK[ink])
    return view.reg


def grille():
    """A grille: five slots, each falling from its front edge to the back, in a fine frame."""
    g, plain = L.GRILLE, white(*L.TOP[2:4])
    view = View("grille", plain)
    half, front, back = g["line"]
    tone = lambda k: tuple(round(v * k) for v in plain)  # noqa: E731
    view.box(-half, half, front, back, tone(0.91))
    view.box(0.5 - half, half - 0.5, front + 0.5, back - 0.5, plain)
    for k in range(g["count"]):
        y0 = g["first"] + k * g["pitch"]
        for n in range(24):
            low, high = (y0 + g["slot"] * (n + d) / 24 for d in (0, 1))
            view.box(-g["half"], g["half"], low, high, tone(0.93 - 0.23 * (n / 23) ** 1.4))
        for way in (-1, 1):                                 # its ends
            view.poly([(way * g["half"], y0), (way * g["half"], y0 + g["slot"]), (way * (g["half"] - 2.2), y0 + g["slot"])], tone(0.86))
    return view.reg


def pad():
    """The joystick's label: SEGA on black over SJ-200 on white."""
    view = View("pad", INK["black"])
    view.box(view.x0, view.x1, view.y0, L.PAD_LABEL["black"], INK["white"])
    view.word("sega", INK["sky"], 0.474, 0.4, -21.0)
    view.word("sj200", INK["black"])
    return view.reg


def port():
    """The second player's port: the plug's shell round its nine pins."""
    view = View("port", rgb(L.COLOURS["dark"]))
    (y0, y1), (z0, z1) = L.PORT["y"], L.PORT["z"]
    y, z = (y0 + y1) / 2, (z0 + z1) / 2
    for d, tone in ((0.0, (92, 92, 90)), (0.6, (24, 24, 25))):
        view.poly([(y - 8.6 + d, z + 4.4 - d), (y + 8.6 - d, z + 4.4 - d), (y + 7.4 - d, z - 4.4 + d), (y - 7.4 + d, z - 4.4 + d)], tone)
    for count, up in ((5, 1.4), (4, -1.4)):
        for k in range(count):
            at = y + (k - (count - 1) / 2) * 2.77
            view.box(at - 0.45, at + 0.45, z + up - 0.45, z + up + 0.45, (196, 192, 182))
    return view.reg


def cartridge(made_up):
    """The cartridge's label, the made-up game's painting under its logo with SEGA at its foot, and its name along the top."""
    game = S.made_up(*GAME, made_up)
    view = View("cart", INK["black"])
    img = view.reg.img
    art = ImageOps.fit(game.keyart.convert("RGB"), img.size, Image.LANCZOS)
    img.paste(ImageChops.lighter(art, Image.new("RGB", img.size, INK["night"])), (0, 0))      # the lights brown a black face
    logo = ImageOps.contain(game.logo, (round(img.width * 0.84), round(img.height * 0.36)), Image.LANCZOS)
    img.alpha_composite(logo, ((img.width - logo.width) // 2, round(img.height * 0.05)))
    for ink, d in (("white", 0.35), ("blue", 0.0)):
        for a, b in ((-d, 0.0), (d, 0.0), (0.0, -d), (0.0, d)):
            view.word("sega", INK[ink], 0.42, 22.6 + a, -6.6 + b)
    edge = View("cart_top", INK["black"])
    small = ImageOps.contain(game.logo, (round(edge.reg.img.width * 0.6), round(edge.reg.img.height * 0.8)), Image.LANCZOS)
    edge.reg.img.alpha_composite(small, (round(edge.reg.img.width * 0.05), (edge.reg.img.height - small.height) // 2))
    return [view.reg, edge.reg]


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), rgb(L.COLOURS["case"]))
    for name, reg in zip(("label", "grille", "pad", "port", "cart", "cart_top"), [label(), grille(), pad(), port()] + cartridge(made_up)):
        reg.paste(image)
        margin(image, L.REGIONS[name], L.MARGIN)
    swatches(image, L.SWATCHES, {name: rgb(colour) for name, colour in L.COLOURS.items()})
    path = os.path.join(out, "sg1000_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
