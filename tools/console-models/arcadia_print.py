"""The Arcadia 2001 card's printing (arcadia_print.png), for the console theme's Arcadia 2001 model (tools/console-models/arcadia.py).

Draws its atlas, its regions as arcadia_layout.py places them, each in millimetres as the model maps it: the console's silver panel, its
grille, the wood grain round its band and the band's back (the socket and the channel switch), a controller's keypad, its label and its spun
metal disc, the strips naming the two controllers, and the cartridge's front and end (a made-up game, Halcyon Strike); and the swatches plain
parts take their colour from. The grille's slots are only drawn, so that the mipmaps even them out where the card is small.

The panel's and the keys' lettering is arcadia_lettering.svg, traced from public domain photographs; the strips', the band's and the
cartridge's words are set in near fonts. Make the made-up games' paintings first (tools/made-up-games/README.md). Run it with the system
Python (Pillow, NumPy, SciPy):

    python tools/console-models/arcadia_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcadia_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from colecovision_print import View as Drawing  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
BARS = ("barRed", "barGreen", "barBlue")
RAINBOW = [(250, 214, 60), (246, 130, 48), (232, 70, 150), (150, 90, 200), (70, 170, 220), (80, 200, 120)]   # down and along a title's letters


class View(Drawing):
    """A region of the model's faces, drawn in its own millimetres."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def ink(self, name, fill, place=lambda x, y: (x, -y)):
        """A traced word; place stands a point of it (x, y down) in the view."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):                       # a letter's counter takes away from it
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*place(x, y)) for x, y in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(fill, (0, 0), mask)

    def grid(self):
        """Each pixel's x and y in the view."""
        w, h = self.reg.img.size
        return np.meshgrid(np.linspace(self.x0, self.x1, w), np.linspace(self.y1, self.y0, h))

    def text(self, words, font, size, x, y, fill, anchor="mm", wide=1.0):
        """Words size high, stretched wide times, their anchor at (x, y)."""
        f = ImageFont.truetype(FONTS + font, round(size * self.reg.sy))
        box = f.getbbox(words, anchor=anchor)
        w, h = box[2] - box[0] + 8, box[3] - box[1] + 8
        one = Image.new("L", (w, h), 0)
        ImageDraw.Draw(one).text((4 - box[0], 4 - box[1]), words, font=f, fill=255, anchor=anchor)
        one = one.resize((round(w * wide), h), Image.LANCZOS)
        px, py = self.p(x, y)
        self.reg.img.paste(fill, (round(px + (box[0] - 4) * wide), round(py + box[1] - 4)), one)


def bars(view, x, y0, y1, width, step, lean):
    """The red, green and blue bars: x is the first one's foot."""
    for k, name in enumerate(BARS):
        a = x + k * step
        view.poly([(a, y0), (a + width, y0), (a + width + lean, y1), (a + lean, y1)], C[name])


def satin(view, slope=0.05):
    """Satin silver: a slow change of tone up it."""
    _, ys = view.grid()
    view.weigh((1.0 + slope * (2 * (ys - view.y0) / (view.y1 - view.y0) - 1)).astype(np.float32))


def panel():
    view = View("panel", C["silver"])
    satin(view)
    b = L.BUTTONS
    x0, x1, y0, y1 = b["frame"]
    view.rect(x0, x1, y0, y1, C["frame"], 1.0)
    for x in b["cuts"]:                                    # each button's own block shows as a line between them
        view.rect(x - 0.3, x + 0.3, y0, y1, C["gap"])
    for x in b["x"]:
        view.disc(x, b["v"], b["r"] + 0.45, C["gap"])
    px0, px1, py0, py1 = L.POWER["box"]
    h = L.POWER["hole"]
    view.rect(px0 - h, px1 + h, py0 - h, py1 + h, C["gap"], 0.8)
    for word in ("arcadia", "tm", "by", "emerson", "reset", "select", "option", "start", "power", "poweron"):
        view.ink(word, C["ink"])
    bars(view, -40.7, 38.1, 43.95, 3.45, 4.2, 1.5)
    x, y = L.LIGHT["x"], L.LIGHT["v"]
    view.disc(x, y, L.LIGHT["r"] + 0.45, shade(C["silver"], 0.35))
    view.line([(x + 0.1, 44.6), (x + 0.1, 47.0)], C["ink"], 0.22)
    view.disc(x + 0.1, 46.8, 0.3, C["ink"])
    return view.reg


def grille():
    """The grille's floor: its slots, each with the light on its far side."""
    view, g = View("grille", C["case"]), L.GRILLE
    (width, end), (y0, y1) = g["slot"], g["y"]
    for k in range(g["count"]):
        x = (k - (g["count"] - 1) / 2) * g["pitch"]
        view.rect(x - width / 2, x + width / 2 + 0.3, y0 + end, y1 - end, shade(C["case"], 0.16), 0.5)
        view.rect(x - width / 2, x + width / 2, y0 + end, y1 - end, C["dark"], 0.5)
    return view.reg


def grain(view, seed):
    """Walnut: fine lines along the band that wander a little, broad bands of tone, darker veins among them."""
    h, w = view.reg.img.size[::-1]
    mm = view.reg.sx
    rng = np.random.default_rng(seed)

    def noise(along, across):
        field = gaussian_filter(rng.normal(0.0, 1.0, (h, w)), (across * mm, along * mm), mode="wrap")
        return field / field.std()
    wander = 0.7 * noise(30.0, 5.0) * mm
    rows, columns = np.mgrid[0:h, 0:w]

    def wandering(field):
        return map_coordinates(field, [rows + wander, columns], order=1, mode="wrap")
    tone = 0.5 + 0.09 * wandering(noise(10.0, 0.16)) + 0.12 * wandering(noise(36.0, 1.8))
    k = np.clip(tone, 0.0, 1.0)[..., None]
    dark, mid, light = (np.array(C[name], float) for name in ("woodDark", "wood", "woodLight"))
    colour = np.where(k < 0.5, dark + (mid - dark) * k * 2, mid + (light - mid) * (k - 0.5) * 2)
    vein = np.clip((wandering(noise(14.0, 0.3)) - 1.3) / 1.0, 0.0, 1.0)[..., None] * 0.5
    view.reg.img = Image.fromarray(np.clip(colour * (1 - vein) + dark * vein, 0, 255).astype(np.uint8)).convert("RGBA")
    view.reg.draw = ImageDraw.Draw(view.reg.img)


def wood():
    view = View("wood", C["wood"])
    grain(view, 2001)
    return view.reg


def back():
    """The band's back, seen from behind: the power socket, the channel switch, their words."""
    view, b = View("back", C["wood"]), L.BACK
    grain(view, 1982)
    x0, x1, y0, y1 = b["power"]
    view.rect(-x1, -x0, y0, y1, C["cord"], 0.8)
    view.disc(-(x0 + x1) / 2, (y0 + y1) / 2, 4.4, C["black"])
    view.disc(-(x0 + x1) / 2, (y0 + y1) / 2, 0.9, C["brass"])
    view.text("DC12V", "arialbd.ttf", 3.4, 80.0, 9.0, C["white"], wide=1.5)
    s = -b["switch"]
    view.rect(s - 5.0, s + 5.0, 3.4, 7.4, C["black"], 0.4)
    view.rect(s - 3.4, s + 0.6, 2.6, 7.8, C["cord"], 0.5)
    for word, x in (("CH3", s - 12.0), ("CH4", s + 12.0)):
        view.text(word, "arialbd.ttf", 3.2, x, 5.6, C["white"], wide=1.45)
    return view.reg


def pad():
    """The keypad, seen from above: its plate, the keys' rings and words, the shade under the edges it slides in below."""
    view, k = View("pad", C["pad"]), L.KEYS
    low, high, half, rail = L.WINDOW
    view.rect(-half, half, view.y0, view.y1, C["champagne"])
    for name, a, b in L.key_middles():
        view.disc(a, b, k["ring"], C["ring"])
        view.disc(a, b, k["ring"] - k["line"], shade(C["champagne"], 0.10))
        view.disc(a - 0.35, b + 0.5, k["ring"] - k["line"] - 0.7, C["champagne"])
        view.ink("key_" + name, C["ring"], lambda x, y, a=a, b=b: (a + x, b - y))
    _, ys = view.grid()
    view.weigh((1.0 - 0.34 * np.exp(-np.clip(high - ys, 0, None) / 1.6) - 0.12 * np.exp(-np.clip(ys - low, 0, None) / 1.2)).astype(np.float32))
    for a in (-1, 1):                                      # the corners of the slot an overlay slides into
        x0, x1 = sorted((a * (half + 0.4), a * (rail - 0.3)))
        view.rect(x0, x1, high - 1.0, high + 1.0, C["black"])
        view.rect(x0, x1, low - 1.0, low + 0.8, C["black"])
    return view.reg


def label():
    """A controller's label, up from its edge by the keypad."""
    view = View("label", C["pad"])
    height = L.LABEL["b"][1] - L.LABEL["b"][0]
    view.rect(-L.LABEL["half"] - 0.4, L.LABEL["half"] + 0.4, -0.2, height + 0.4, C["silver"], L.LABEL["r"])
    k, (x, y) = 0.72, (-12.4, 4.5)                         # the console's own word, smaller, its foot's left end here
    for word in ("arcadia", "tm"):
        view.ink(word, C["ink"], lambda a, b: (x + (a + 40.8) * k, y - (b + 45.3) * k))
    bars(view, -22.5, 3.4, 7.8, 2.3, 3.1, 1.45)
    return view.reg


def disc():
    """The disc, spun metal: the light on it falls in wedges."""
    view = View("disc", C["disc"])
    xs, ys = view.grid()
    turn, out = np.arctan2(ys, xs), np.hypot(xs, ys)
    rings = gaussian_filter(np.random.default_rng(17).normal(0.0, 1.0, 2000), 2.5)
    wedges = 0.12 * np.cos(2 * (turn - math.radians(75))) + 0.09 * np.cos(4 * (turn - math.radians(28)))
    view.weigh((0.97 + wedges + 0.06 * rings[np.clip(out * 60, 0, 1999).astype(int)]).astype(np.float32))
    return view.reg


def tape(name):
    view = View(name, C["tape"])
    view.text(name.upper() + " HAND CONTROLLER", "ARIALNB.TTF", 3.3, 0.0, 3.0, C["white"], wide=1.12)
    return view.reg


def rainbow(view, words, size, y):
    """A title's line in the cartridges' colours, which change along it and down each letter."""
    w, h = view.reg.img.size
    mask = Image.new("L", (w, h), 0)
    f = ImageFont.truetype(FONTS + "arialbd.ttf", round(size * view.reg.sy))
    ImageDraw.Draw(mask).text(view.p((view.x0 + view.x1) / 2, y), words, font=f, fill=255, anchor="mm")
    xs, ys = view.grid()
    at = (xs - view.x0) / 13.0 + (y - ys) / size * 1.1 + 2.0
    low, colours = np.floor(at).astype(int) % len(RAINBOW), np.array(RAINBOW, float)
    t = np.clip((at % 1.0 - 0.35) / 0.3, 0.0, 1.0)[..., None]
    fill = colours[low] * (1 - t) + colours[(low + 1) % len(RAINBOW)] * t
    view.reg.img.paste(Image.fromarray(fill.astype(np.uint8)).convert("RGBA"), (0, 0), mask)


def cartridge(made_up):
    """The cartridge's front: the title on black, the yellow and blue bands, the picture."""
    view = View("cart", C["black"])
    picture, top_ = Image.open(os.path.join(made_up, "paintings", "halcyon-strike", "keyart.png")).convert("RGB"), 61.0
    (x0, y0), (x1, y1) = view.p(view.x0, top_), view.p(view.x1, view.y0)
    view.reg.img.paste(ImageOps.fit(picture, (round(x1 - x0), round(y1 - y0)), Image.LANCZOS, centering=(0.5, 0.5)), (round(x0), round(y0)))
    view.rect(view.x0, view.x1, top_ + 3.4, top_ + 6.8, C["yellow"])
    view.rect(view.x0, view.x1, top_, top_ + 3.4, C["sky"])
    view.text("VIDEO GAME CARTRIDGE", "arialbd.ttf", 3.6, 0.0, top_ + 3.4, C["black"], wide=1.1)
    rainbow(view, "HALCYON", 11.5, 85.0)
    rainbow(view, "STRIKE", 11.5, 74.6)
    return view.reg


def cartridge_end():
    view = View("end", C["black"])
    rainbow(view, "HALCYON STRIKE", 9.0, 7.5)
    return view.reg


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for reg in (panel(), grille(), wood(), back(), pad(), label(), disc(), tape("left"), tape("right"), cartridge(made_up), cartridge_end()):
        reg.paste(image)
        margin(image, reg.rect, 10)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "arcadia_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
