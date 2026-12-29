"""The Acorn Electron card's printing, for the console theme's model (electron.py). electron_layout.py has the measurements and
where each part is in the atlas.

Writes two images into a folder:
- electron_print.png: the computer and its Plus 1 seen from above (the dark band with its lines, acorn electron and the acorn, the
  joints, the well, each key's top with its legend, the flaps over the slots), each key's front with its BASIC word, both ends,
  the front and the back; the cartridge's front (a made-up game's, Odyssey, on a label in the manner of Acornsoft's);
  the television's front and its wood, drawn by the ZX Spectrum's card; swatches. The words and legends are the real ones
  (electron_lettering.svg).
- electron_screen.png: the glass with the start-up screen, the `video` material's texture: the video's first frame.

Run with the system Python (Pillow):

    python tools/console-models/electron_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_print as c64_print  # noqa: E402
import electron_layout as L  # noqa: E402
import electron_screens as screens  # noqa: E402
import zx_spectrum_layout as ZX  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from zx_spectrum_print import television, wood  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
W = L.WIDTH / 2


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions and with this card's words."""

    def __init__(self, name, x0, x1, y0, y1, ground, up=True):
        super().__init__(L.REGIONS[name] if isinstance(name, str) else name, x0, x1, y0, y1, ground, up)

    def ink(self, name, colour, place):
        """One of the traced words: place(x, down) stands its points here."""
        self.shape(L.outlines(name), colour, place)

    def shape(self, outline, colour, place):
        loops = [[self.p(*self.at(*place(*q))) for q in loop] for loop in outline]
        xs, ys = [p[0] for loop in loops for p in loop], [p[1] for loop in loops for p in loop]
        x0, y0 = math.floor(min(xs)) - 2, math.floor(min(ys)) - 2
        size = (math.ceil(max(xs)) + 3 - x0, math.ceil(max(ys)) + 3 - y0)
        self.img.paste(colour + (255,), (x0, y0), loops_mask(size, lambda x, y: (x - x0, y - y0), loops))


# ---- The computer and the Plus 1 -------------------------------------------------------------------------------------

def band(view):
    """The dark band: its lines, the two words and the acorn."""
    (y0, y1), x, g = L.BAND["y"], L.BAND["x"], L.LINES
    view.fill(-x, x, y0, y1, C["band"])
    half, at = g["wide"] / 2, g["x"]
    while at < x:
        view.fill(at - half, at + half, y0, y1, C["line"])
        at += g["step"]
    at = g["y"]
    while at > y0:
        view.fill(-x, x, at - half, at + half, C["line"])
        at -= g["step"]
    view.ink("acorn", C["acorn"], lambda a, down: (a, y1 - down))
    view.ink("words", C["words"], lambda a, down: (a, y1 - down))


def key_top(view, key):
    """A key's top seen from above, with its legend: where the model's planar UVs find them."""
    (y0, _), (y1, _) = key.top
    half = key.w * L.U / 2
    view.fill(key.x - half, key.x + half, y0 - 2.0, y1 + 2.0, C["key"])
    if L.outlines("t_" + key.name):                             # a little smaller, clear of the round edges
        middle, deep = (y0 + y1) / 2, y1 - y0                   # traced over a top 10.8 deep
        view.ink("t_" + key.name, C["ink"], lambda x, down: (key.x + 0.95 * x, middle - 0.9 * deep * (down / 10.8 - 0.5)))


def joints(view, y0, y1):
    """The joints between a case's middle and its smooth ends."""
    for x in (-L.JOINT, L.JOINT):
        view.fill(x - 0.45, x + 0.45, y0, y1, tone(0.7, C["case"]))


def flap(view, y0, y1):
    """A flap over a slot: smooth, in the shade of the bright rim before it."""
    x0, x1 = L.PLUS1["x"]
    view.fill(x0, x1, y0 - 1.6, y1, tone(1.06, C["case"]))
    view.fill(x0, x1, y0, y1, C["flap"])
    view.fill(x0, x1, y0, y0 + 1.0, tone(0.7, C["case"]))
    view.fill(x0, x1, y1 - 1.0, y1, tone(0.8, C["case"]))


def top():
    """The computer and the Plus 1 from above."""
    view = View("top", -W, W, 0.0, L.PLUS1["y"][1], C["case"])
    joints(view, 0.0, L.PLUS1["y"][1])
    band(view)
    view.poly(L.WELL, C["well"])
    for key in L.keyboard():
        key_top(view, key)
    lamp = L.LAMP
    view.disc(lamp["x"], lamp["y"], lamp["r"] + 0.7, tone(0.62, C["case"]))
    x0, _ = L.PLUS1["x"]
    view.fill(x0 - 0.9, x0, L.PLUS1["flaps"][0][0] - 1.6, L.PLUS1["flaps"][1][1], tone(0.62, C["case"]))
    for y0, y1 in L.PLUS1["flaps"]:
        flap(view, y0, y1)
    return view


def fronts(atlas):
    """Each key's front with its word, FRONT_TALL down from its top's front edge, darker towards its foot, where the next row
    keeps the light off it."""
    for key in L.keyboard():
        if key.name != "space":
            half = key.w * L.U / 2
            cell = View(L.front_cell(key), -half, half, 0.0, L.FRONT_TALL, C["keyfront"], up=False)
            for k in range(24):
                down = L.FRONT_TALL * k / 24
                cell.fill(-half, half, down, L.FRONT_TALL, tone(1.0 - 0.36 * (k / 23) ** 1.6, C["keyfront"]))
            if L.outlines("f_" + key.name):
                cell.ink("f_" + key.name, C["brown"], lambda x, down: (x, down))
            cell.paste(atlas)


def seam(view, a, b):
    """The groove round the case, no darker than its shade so that it doesn't break up when small."""
    low, high = L.SEAM
    view.fill(a, b, low, high, tone(0.64, C["case"]))
    view.fill(a, b, low - 0.6, low, tone(1.08, C["case"]))


def front():
    """The front, on its side in the atlas (up it to the right, across it upwards): the seam and the joints. Greener than the
    top: the launcher's light reddens it."""
    colour, (low, high) = C["front"], L.SEAM
    view = View("front", 0.0, L.TALL, -W, W, colour)
    for x in (-L.JOINT, L.JOINT):
        view.fill(0.0, L.TALL, x - 0.45, x + 0.45, tone(0.7, colour))
    view.fill(low, high, -W, W, tone(0.64, colour))
    view.fill(low - 0.6, low, -W, W, tone(1.08, colour))
    return view


def end(name):
    """One of the ends, the computer's and the Plus 1's: the seam, and the sockets, the power's at the right, the television's,
    the monitor's two and the cassette recorder's at the left."""
    deep = L.PLUS1["y"][1]
    view = View(name, 0.0, deep, 0.0, L.TALL, C["case"])
    if name == "left":                                          # seen from its left the front is at the right
        view.at = lambda y, z, at=view.at: at(deep - y, z)
    seam(view, 0.0, deep)
    if name == "right":
        view.fill(130.0, 140.2, 6.3, 17.9, C["dark"])
        view.disc(135.0, 12.6, 4.4, (44, 44, 46))
        view.disc(135.0, 12.6, 3.4, C["dark"])
        view.disc(135.0, 12.6, 1.1, (150, 146, 138))
        return view
    for y, z, r in ((94.3, 15.7, 6.3), (76.8, 15.0, 6.3), (58.3, 16.7, 8.5), (37.9, 16.9, 8.6)):
        view.disc(y, z, r + 0.6, tone(1.08, C["case"]))
        view.disc(y, z, r, C["dark"])
        if r < 7:
            view.disc(y, z, 4.0, (92, 90, 86))
            view.disc(y, z, 2.0, C["dark"])
        else:
            for k in range(5):
                a = math.radians(45 * k)
                view.disc(y + 4.2 * math.cos(a), z + 4.2 * math.sin(a), 0.6, (150, 146, 138))
    return view


def back():
    """The Plus 1's back, seen from behind: the seam, the joints, and the analogue and printer sockets."""
    view = View("back", -W, W, 0.0, L.TALL, C["case"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    seam(view, -W, W)
    joints(view, 0.0, L.TALL)
    for k, (x, wide, tall) in enumerate(L.SOCKETS):
        z, half = sum(L.SEAM) / 2, wide / 2
        view.fill(x - half, x + half, z - tall / 2, z + tall / 2, C["dark"], r=0.6)
        view.fill(x - half + 4.0, x + half - 4.0, z - tall / 2 + 1.4, z + tall / 2 - 1.4, C["pin"], r=1.0)
        for row, count in ((1, 8), (-1, 7)) if k == 0 else ((1, 13), (-1, 13)):
            for n in range(count):
                step = (wide - 13.0) / (count - 1 if k else 7)
                view.disc(x + (n - (count - 1) / 2) * step, z + row * tall * 0.15, 0.55, C["dark"])
    return view


# ---- The cartridge ---------------------------------------------------------------------------------------------------

def cartridge():
    """The cartridge's front: cream, its label dark with a blue grid as Acornsoft's have, and the made-up game's name."""
    cart = L.CART
    w = cart["width"] / 2
    x0, x1, z0, z1 = cart["label"]
    view = View("label", -w, w, 0.0, cart["height"], C["front"])
    view.fill(x0 - 0.7, x1 + 0.7, z0 - 0.7, z1 + 0.7, tone(0.68, C["front"]))
    view.fill(x0, x1, z0, z1, C["label"])
    foot, step = z0 + 9.6, 5.05
    for k in range(18):
        x = x0 + 1.6 + step * k
        if x < x1 - 1.0:
            view.fill(x - 0.3, x + 0.3, foot, z1 - 1.6, C["grid"])
    for k in range(8):
        z = foot + step * k
        if z < z1 - 1.0:
            view.fill(x0 + 1.6, x1 - 1.0, z - 0.3, z + 0.3, C["grid"])
    view.words("ELECTRON", 5.4, x0 + 4.0, z1 - 7.0, C["acorn"], font="arialbi.ttf", anchor="lm")
    layer, middle = View("label", -w, w, 0.0, cart["height"], (0, 0, 0)), (foot + z1) / 2 - 2.0
    layer.words("Odyssey", 20.0, 0.0, middle, (255, 255, 255), font="segoescb.ttf")
    word = layer.img.convert("L").rotate(12, center=layer.p(*layer.at(0.0, middle)), resample=Image.BICUBIC)
    view.img.paste(C["yellow"] + (255,), (0, 0), word)
    for k, long in enumerate((34.0, 62.0, 50.0)):               # its small print, as bars
        view.fill(x0 + 9.0, x0 + 9.0 + long, z0 + 6.6 - 2.1 * k, z0 + 7.3 - 2.1 * k, (120, 121, 124))
    return view


def print_atlas(out):
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), front(), end("right"), end("left"), back(), cartridge()):
        view.place(atlas)
    fronts(atlas)
    television().paste(atlas)
    atlas.paste(wood(), L.REGIONS["wood"][:2])
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 26, y - 26, x + 26, y + 26], fill=rgb(ZX.COLOURS[name]) if name in L.SETS else C[name])
    path = os.path.join(out, "electron_print.png")
    atlas.save(path, optimize=True)
    print(path)


def main(out):
    os.makedirs(out, exist_ok=True)
    print_atlas(out)
    path = os.path.join(out, "electron_screen.png")
    screens.glass(screens.prompt()).save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
