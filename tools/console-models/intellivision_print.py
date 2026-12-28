"""The Intellivision set's printing, for the console theme's Intellivision model (tools/console-models/intellivision.py).

Draws its atlas, its regions as intellivision_layout.py places them, each in millimetres as the model maps it: the console's top seen from
above (the gold plates and their lettering, the vents, the switches' well), the wood grain panel its front and back share, a controller's
face, its disc and the cartridge's label (a made-up game, Odyssey); and the swatches plain parts take their colour from. The vents are only
drawn, so that the mipmaps even them out where the card is small.

All the console's lettering is intellivision_lettering.svg, traced from public domain photographs of it; the wood grain is made here, to
their colours. Run it with the system Python (Pillow, NumPy, SciPy):

    python tools/console-models/intellivision_print.py <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import intellivision_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from colecovision_print import View as Drawing  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}


class View(Drawing):
    """A region of the model's faces, drawn in its own millimetres."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def ink(self, name, fill, at=(0.0, 0.0)):
        """A traced word, its origin at a point of the view."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):                       # a letter's counter takes away from it
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(at[0] + x, at[1] - y) for x, y in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(fill, (0, 0), mask)

    def grid(self):
        """Each pixel's x and y in the view."""
        w, h = self.reg.img.size
        return np.meshgrid(np.linspace(self.x0, self.x1, w), np.linspace(self.y1, self.y0, h))


def plate(view, name):
    """A gold plate, a fine line a little way in from its edge, brushed along its length."""
    x0, x1, y0, y1 = L.PLATES[name]
    view.rect(x0 - 1.0, x1 + 1.0, y0 - 1.0, y1 + 1.0, C["gold"])
    view.rect(x0 + 2.0, x1 - 2.0, y0 + 2.0, y1 - 2.0, None, 2.0, C["line"], 0.42)
    view.brushed(x0 - 1.0, x1 + 1.0, y0 - 1.0, y1 + 1.0, seed=79 + len(name))


def vents(view):
    """The vents' slots: black, the wall the light reaches at their front end, the bar that crosses them lower down."""
    v = L.VENTS
    (y0, y1), half = v["y"], v["width"] / 2
    for k in range(v["count"]):
        x = v["pitch"] * (k - v["count"] // 2)
        for low, high, bar in ((y0, y1, v["bar"]), (-y1, -y0, -v["bar"])):
            view.rect(x - half, x + half, low, high, C["dark"], half)
            view.rect(x - half + 0.5, x + half, bar - 0.8, bar + 0.8, C["deep"])


def top():
    view = View("top", C["case"])
    for name in L.PLATES:
        plate(view, name)
    vents(view)
    x0, x1, y0, y1 = L.WELL
    view.rect(x0 - 0.7, x1 + 0.7, y0 - 0.7, y1 + 0.7, shade(C["gold"], -0.35), 4.6)
    view.rect(x0, x1, y0, y1, C["button"], 4.0)
    for word, colour in (("mattel", "ink"), ("intellivision", "ink"), ("intelligent", "grey"), ("reset", "ink"), ("onoff", "ink")):
        view.ink(word, C[colour])
    return view.reg


def wood():
    """The wood grain: fine lines along it that wander a little, darker veins among them, a dark line round the panel."""
    view = View("wood", C["wood"])
    xs, ys = view.grid()
    h, w = xs.shape
    mm = view.reg.sx
    rng = np.random.default_rng(1979)

    def noise(along, across):
        """Even noise, smoothed along and across the grain, by its millimetres."""
        field = gaussian_filter(rng.normal(0.0, 1.0, (h, w)), (across * mm, along * mm), mode="wrap")
        return field / field.std()
    wander = 1.1 * noise(34.0, 6.0) * mm
    rows, columns = np.mgrid[0:h, 0:w]

    def wandering(field):
        return map_coordinates(field, [rows + wander, columns], order=1, mode="wrap")
    fine, broad, veins = wandering(noise(9.0, 0.16)), wandering(noise(40.0, 1.6)), wandering(noise(26.0, 0.42))
    tone = np.clip(0.52 + 0.13 * fine + 0.12 * broad, 0.0, 1.0)
    dark, mid, light = (np.array(C[name], float) for name in ("woodDark", "wood", "woodLight"))
    k = tone[..., None]
    colour = np.where(k < 0.5, dark + (mid - dark) * k * 2, mid + (light - mid) * (k - 0.5) * 2)
    vein = np.clip((veins - 1.0) / 0.9, 0.0, 1.0)[..., None] * 0.62
    colour = colour * (1 - vein) + dark * vein
    view.reg.img = Image.fromarray(np.clip(colour, 0, 255).astype(np.uint8)).convert("RGBA")
    return view.reg


def cap(a, b, half, bow):
    """A key's cap: a square whose sides bow out."""
    steps = 8
    side = [(-half + 2 * half * k / steps, half + bow * (1 - (2 * k / steps - 1) ** 2)) for k in range(steps)]
    turns = ((1, 0, 0, 1), (0, 1, -1, 0), (-1, 0, 0, -1), (0, -1, 1, 0))
    return [(a + x * p + y * q, b + x * r + y * s) for p, q, r, s in turns for x, y in side]


def pad():
    """A controller's face, up its length: the key plate, each key's black square and domed cap."""
    view = View("pad", C["case"])
    across = lambda a, b: (b, -a)  # noqa: E731
    (ha, hb), k = L.KEY_PLATE["half"], L.KEYS
    view.rect(-hb, hb, -ha, ha, C["key"])
    for name, a, b in L.key_middles():
        x, y = across(a, b)
        view.rect(x - k["block"], x + k["block"], y - k["block"], y + k["block"], C["block"], 2.0)
        view.poly(cap(x, y, k["cap"] - 0.5, 0.7), shade(C["key"], -0.08))
        view.disc(x - 0.35, y + 0.35, 4.6, shade(C["key"], -0.24))
        view.disc(x + 0.25, y - 0.25, 4.6, shade(C["key"], 0.30))
        view.disc(x, y, 4.35, shade(C["key"], 0.06))
        word = Image.new("L", view.reg.img.size, 0)
        for loop in L.outlines("key_" + name):
            one = Image.new("L", word.size, 0)
            ImageDraw.Draw(one).polygon([view.p(*across(a + p, b - q)) for p, q in loop], fill=255)
            word = ImageChops.difference(word, one)
        view.reg.img.paste(C["ink"], (0, 0), word)
    return view.reg


def disc():
    """The disc, spun metal paler than the plates: the light on it falls in wedges."""
    view = View("disc", C["disc"])
    xs, ys = view.grid()
    turn, out = np.arctan2(ys, xs), np.hypot(xs, ys)
    rings = gaussian_filter(np.random.default_rng(16).normal(0.0, 1.0, 2000), 3.0)
    wedges = 0.13 * np.cos(2 * (turn - math.radians(70))) + 0.07 * np.cos(4 * (turn - math.radians(20)))
    view.weigh((0.98 + wedges + 0.05 * rings[np.clip(out * 60, 0, 1999).astype(int)]).astype(np.float32))
    return view.reg


def label():
    """The made-up game's label, on the cartridge's sloping end."""
    view = View("label", C["red"])
    view.reg.text("ODYSSEY", "arialbi.ttf", 9.2, 29.0, 7.0, C["white"])
    return view.reg


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for reg in (top(), wood(), pad(), disc(), label()):
        reg.paste(image)
        margin(image, reg.rect)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "intellivision_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
