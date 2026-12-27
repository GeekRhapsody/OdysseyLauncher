"""The ColecoVision set's printing, for the console theme's ColecoVision model (tools/console-models/colecovision.py).

Draws its atlas, its regions as colecovision_layout.py places them, each in millimetres as the model maps it: the console's top seen from
above (the channels, the ribs, the brushed plate and the slot's door), the brushed band across its front, the expansion interface's door,
a controller's face and the cartridge's label (a made-up game, Odyssey, in the style of Coleco's own); and the swatches plain parts take
their colour from. The ribs are drawn as well as built, so that the mipmaps even them out where the card is small.

All its lettering is colecovision_lettering.svg, traced from public domain photographs of the console. Run it with the system Python
(Pillow, NumPy, SciPy):

    python tools/console-models/colecovision_print.py <out folder>
"""

import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import colecovision_layout as L  # noqa: E402
from atari7800_print import graded, margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
# The rainbow's colours along the band, by x.
RAINBOW = ((-163.0, (214, 150, 188)), (-158.5, (214, 138, 128)), (-155.0, (212, 128, 70)), (-150.0, (212, 158, 78)), (-146.0, (216, 200, 84)), (-141.0, (226, 232, 98)),
           (-136.0, (204, 226, 98)), (-132.5, (160, 206, 112)), (-129.0, (124, 192, 172)), (-126.0, (108, 180, 214)), (-121.5, (92, 168, 212)), (-117.0, (104, 184, 168)),
           (-113.5, (136, 196, 122)), (-109.0, (214, 230, 104)), (-103.0, (222, 216, 92)), (-99.0, (216, 186, 86)), (-95.0, (210, 130, 68)), (-90.5, (204, 120, 74)),
           (-86.0, (212, 146, 170)))


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up), or a controller's (up it, across it downwards)."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def rect(self, x0, x1, y0, y1, fill, r=0.0, outline=None, width=0.0):
        self.reg.rect_(x0 - self.x0, self.y1 - y1, x1 - self.x0, self.y1 - y0, fill, r, outline, width)

    def line(self, points, fill, width):
        self.reg.draw.line([self.p(*q) for q in points], fill=fill, width=self.reg.width(width), joint="curve")

    def poly(self, points, fill):
        self.reg.draw.polygon([self.p(*q) for q in points], fill=fill)

    def disc(self, x, y, r, fill):
        self.reg.circle(x - self.x0, self.y1 - y, r, fill)

    def ink(self, name, fill, place=lambda x, y: (x, -y)):
        """A traced word, filled with a colour or a picture; place stands a point of it (x, y down) in the view."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):                       # a letter's counter takes away from it
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*place(x, y)) for x, y in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(fill, (0, 0), mask)

    def grained(self, amount, boxes, seed=82):
        """The leather's grain, faint, in some boxes."""
        w, h = self.reg.img.size
        noise = gaussian_filter(np.random.default_rng(seed).normal(0.0, 1.0, (h, w)), 0.22 * self.reg.sx)
        noise *= amount / noise.std()
        on = Image.new("L", (w, h), 0)
        for x0, x1, y0, y1 in boxes:
            ImageDraw.Draw(on).rectangle([*self.p(x0, y1), *self.p(x1, y0)], fill=255)
        self.weigh(1.0 + noise * (np.asarray(on, np.float32) / 255.0))

    def weigh(self, by):
        lit = np.asarray(self.reg.img.convert("RGB"), np.float32) * by[..., None]
        self.reg.img = Image.fromarray(np.clip(lit, 0, 255).astype(np.uint8)).convert("RGBA")
        self.reg.draw = ImageDraw.Draw(self.reg.img)

    def brushed(self, x0, x1, y0, y1, seed=78):
        """Fine level lines in the silver of a box."""
        w, h = self.reg.img.size
        rows = gaussian_filter(np.random.default_rng(seed).normal(0.0, 1.0, h), 1.2)
        rows = 1.0 + 0.016 * rows / rows.std()
        (a, b), (c, d) = self.p(x0, y1), self.p(x1, y0)
        bright = np.asarray(self.reg.img.convert("L"), np.float32) > 150
        inside = np.zeros((h, w), bool)
        inside[round(b):round(d), round(a):round(c)] = True
        self.weigh(np.where(bright & inside, rows[:, None], 1.0).astype(np.float32))


def ribs(view, name, ground):
    """The ribs' gaps, and a rib's side in the light."""
    r = L.RIBS[name]
    middles, (y0, y1), half = L.rib_middles(name), r["y"], r["width"] / 2
    view.rect(middles[0] - 4.2, middles[-1] + 4.2, y0 - 1.4, y1 + 1.4, ground)
    for x in middles:
        view.rect(x - half, x + half, y0, y1, C["grain"])
        view.rect(x - half, x - half + 0.35, y0, y1, shade(C["grain"], 0.10))


def plate(view):
    """INSERT CARTRIDGE HERE: brushed aluminium, a black line round it, its lower part black."""
    x0, x1, y0, y1 = L.PLATE
    view.rect(x0 - 0.5, x1 + 0.5, y0 - 0.5, y1 + 0.5, C["dark"])
    view.rect(x0, x1, y0, y1, C["silver"], 1.2)
    view.rect(x0 + 1.4, x1 - 1.4, y0 + 2.0, y1 - 1.3, C["ink"], 2.2)
    view.rect(x0 + 1.9, x1 - 1.9, y0 + 12.0, y1 - 1.8, C["silver"], 1.8)
    view.rect(x0 + 1.9, x1 - 1.9, y0 + 12.0, y0 + 16.0, C["silver"])
    view.brushed(x0, x1, y0, y1)
    for name, colour in (("insert", "ink"), ("on", "ink"), ("off", "orange"), ("reset", "orange")):
        view.ink(name, C[colour])


def slot_door(view):
    """The slot's door: a pressed panel in it, its corners cut."""
    x0, x1, y0, y1 = L.SLOT["floor"]
    view.rect(x0 - 3.0, x1 + 3.0, y0, y1 + 2.4, C["deep"])
    view.rect(x0, x1, y0, y1, C["door"])
    inner = [(x0 + 3.0, y0 + 6.5), (x0 + 4.4, y0 + 2.4), (x1 - 4.4, y0 + 2.4), (x1 - 3.0, y0 + 6.5), (x1 - 3.0, y1 - 3.6), (x1 - 4.4, y1 - 2.4), (x0 + 4.4, y1 - 2.4), (x0 + 3.0, y1 - 3.6)]
    view.poly(inner, shade(C["door"], 0.10))
    view.line([*inner, inner[0]], shade(C["door"], -0.16), 0.35)


def top():
    view = View("top", C["case"])
    for spec in (L.STRIP, L.PANEL):
        view.rect(*spec["floor"], C["dull"])
    ribs(view, "front", C["deep"])
    ribs(view, "back", C["deep"])
    for name in ("strip", "panel"):
        view.rect(*L.LEATHER[name], C["grain"], outline=C["line"], width=0.4)
    x0, x1, y1 = L.HOOD["floor"]
    view.rect(x0 - 0.8, x1 + 0.8, L.PANEL["floor"][2], y1 + 2.0, C["deep"])
    x0, x1, y1 = L.HOOD["top"]
    view.rect(x0, x1, L.STRIP["floor"][3] + 1.0, y1, C["case"])
    grains = [L.LEATHER["strip"], L.LEATHER["panel"]] + [(x - 1.5, x + 1.5, *L.RIBS[name]["y"]) for name in L.RIBS for x in L.rib_middles(name)]
    view.grained(0.05, grains)
    plate(view)
    slot_door(view)
    (x0, x1), (y0, y1) = L.SWITCH["x"], L.SWITCH["y"]
    view.rect(x0, x1, y0, y1, C["dark"], outline=C["line"], width=0.4)
    (x0, x1), (y0, y1) = L.RESET["x"], L.RESET["y"]
    view.rect(x0, x1, y0, y1, C["case"], outline=C["dark"], width=0.5)
    x, y, r = L.RESET["dimple"]
    for k, tone in ((1.0, -0.42), (0.86, -0.22), (0.68, -0.06), (0.48, 0.05)):     # hollow: its far side dark, its near one in the light
        view.disc(x + 0.9 * (1 - k) * r, y - 0.9 * (1 - k) * r, k * r, shade(C["case"], tone))
    line = shade(C["case"], -0.35)                          # where the flange meets the rim
    view.line([(-178.0, L.FLANGE["y"][1]), (178.0, L.FLANGE["y"][1])], line, 0.5)
    return view.reg


def band():
    view = View("band", C["silver"])                        # silver past its edge too, for the mipmaps, but in its corners
    h, (z0, z1) = L.BAND["half"], L.BAND["z"]
    for x in (-h, h - 1.6):
        for z in (z0, z1 - 1.6):
            view.rect(x, x + 1.6, z, z + 1.6, C["dark"])
    view.rect(-h, h, z0, z1, C["silver"], 1.6)
    view.rect(-h + 2.0, h - 2.0, z0 + 2.0, z1 - 2.4, C["ink"], 2.6)
    view.rect(-h + 2.7, h - 2.7, 41.0, z1 - 3.1, C["silver"], 2.0)
    view.rect(-h + 2.7, h - 2.7, 41.0, 46.0, C["silver"])
    view.brushed(-h, h, z0, z1)
    colours = Image.new("RGB", view.reg.img.size)
    d = ImageDraw.Draw(colours)
    for px in range(round(view.p(-166.0, 0)[0]), round(view.p(-83.0, 0)[0])):
        d.line([(px, 0), (px, colours.height)], fill=graded(RAINBOW, view.x0 + px / view.reg.sx))
    view.ink("rainbow", colours)
    view.ink("video", C["white"])
    view.ink("expansion", C["ink"])
    view.ink("coleco", C["white"])
    return view.reg


def door():
    """The expansion interface's door: the steps of its frame, the sunk panel, the catch's shade."""
    view = View("door", C["case"])
    (x0, x1), (z0, z1) = L.DOOR["x"], L.DOOR["z"]
    for step, tone in ((3.4, -0.45), (4.2, 0.10), (6.4, -0.30)):
        view.rect(x0 + step, x1 - step, z0 + step, z1 - step, None, 0.8, shade(C["case"], tone), 0.5)
    a0, a1, b0, b1 = L.DOOR["frame"]
    view.rect(a0, a1, b0, b1, C["grain"])
    view.line([(a0, b0 + 0.3), (a1, b0 + 0.3)], shade(C["case"], 0.16), 0.5)
    view.grained(0.04, [(a0, a1, b0, b1)])
    return view.reg


def pad():
    """A controller's face: the grained plate, COLECO moulded in it, the keys at the bottom of their windows."""
    view = View("pad", C["case"])
    half, (b0, b1), (w0, w1), waist, k = L.FACE["half"], L.FACE["b"], L.WAIST["b"], L.WAIST["half"] - 0.6, L.KEYS
    across = lambda a, b: (b, -a)  # noqa: E731
    plate_ = [(-half, b0), (half, b0), (half, w0 - 2.0), (waist, w0 + 1.4), (waist, b1), (-waist, b1), (-waist, w0 + 1.4), (-half, w0 - 2.0)]
    view.poly([across(*p) for p in plate_], C["grain"])
    view.line([across(*p) for p in [*plate_, plate_[0]]], C["deep"], 0.5)
    view.grained(0.07, [(b0, b1, -waist, waist)])
    x0, x1, y0, y1 = L.NAME
    place = lambda x, y: across(x0 + (x - 142.3) / 21.5 * (x1 - x0), y1 - (y + 36.6) / 4.9 * (y1 - y0))  # noqa: E731
    view.ink("coleco", shade(C["grain"], -0.34), lambda x, y: tuple(p + 0.12 for p in place(x, y)))
    view.ink("coleco", shade(C["grain"], -0.12), place)
    for name, a, b in L.key_middles():
        plain, h = name in "*#", k["half"]
        view.rect(b - h - 0.35, b + h + 0.35, -a - h - 0.35, -a + h + 0.35, C["dark"], k["r"])
        view.rect(b - h, b + h, -a - h, -a + h, C["dull" if plain else "key"], k["r"])
        word = "key_" + {"*": "star", "#": "hash"}.get(name, name)
        view.ink(word, C["white" if plain else "ink"], lambda x, y, a=a, b=b: across(a + x, b - y))
    return view.reg


def label():
    """The made-up game's label: black, a silver line round it, as Coleco's own were."""
    view = View("label", (22, 22, 26))
    reg = view.reg
    reg.rect_(1.4, 1.4, 60.6, 60.6, (22, 22, 26), 3.0, (206, 207, 212), 0.7)
    reg.rect_(4.0, 34.0, 58.0, 34.4, (206, 207, 212))
    reg.text("ODYSSEY", "ariblk.ttf", 9.4, 31.0, 23.0, (206, 52, 44))
    view.ink("coleco", (206, 207, 212), lambda x, y: (x - 153.05, 20.4 - y))
    reg.text("PRESENTS", "arial.ttf", 2.8, 31.0, 14.4, (206, 207, 212))
    for y, words in ((40.0, "FOR ONE OR TWO PLAYERS"), (45.0, "INSERT WITH THIS SIDE TO THE FRONT")):
        reg.text(words, "arial.ttf", 2.4, 31.0, y, (206, 207, 212))
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for reg in (top(), band(), door(), pad(), label()):
        reg.paste(image)
        margin(image, reg.rect)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "colecovision_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
