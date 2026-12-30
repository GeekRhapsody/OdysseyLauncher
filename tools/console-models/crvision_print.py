"""The CreatiVision card's printing (crvision_print.png), for the console theme's CreatiVision model (tools/console-models/crvision.py).

Draws its atlas, its regions as crvision_layout.py places them, each in millimetres as the model maps it: the deck's sunk strip with its
moulded words, the ends' wood grain, the back (the vents, the plate with the socket), the two keypads, the woven inlay in a joystick's knob,
the leather grain the body has (a tile the model repeats) and the cartridge's label (a made-up game, Puck Rush); and the swatches plain parts
take their colour from.

The keys' legends and the console's name are crvision_lettering.svg, traced from public domain pictures; OFF, ON, RESET and the cartridge's
title are set in near fonts. Make the made-up games' paintings first (tools/made-up-games/README.md). Run it with the system Python
(Pillow, NumPy, SciPy):

    python tools/console-models/crvision_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crvision_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from colecovision_print import View as Drawing  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}


class View(Drawing):
    """A region of the model's faces, drawn in its own millimetres."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def blank(self):
        return Image.new("L", self.reg.img.size, 0)

    def traced(self, name, place):
        """A traced word as a mask; place stands a point of it (x, y down) in the view."""
        mask = self.blank()
        for loop in L.outlines(name):                       # a letter's counter takes away from it
            one = self.blank()
            ImageDraw.Draw(one).polygon([self.p(*place(x, y)) for x, y in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        return mask

    def typed(self, words, font, size, x, y, wide=1.0):
        """Words as a mask, size high, stretched wide times, their middle at (x, y)."""
        f = ImageFont.truetype(FONTS + font, round(size * self.reg.sy))
        box = f.getbbox(words, anchor="mm")
        one = Image.new("L", (box[2] - box[0] + 8, box[3] - box[1] + 8), 0)
        ImageDraw.Draw(one).text((4 - box[0], 4 - box[1]), words, font=f, fill=255, anchor="mm")
        one = one.resize((round(one.width * wide), one.height), Image.LANCZOS)
        mask, (px, py) = self.blank(), self.p(x, y)
        mask.paste(one, (round(px + (box[0] - 4) * wide), round(py + box[1] - 4)))
        return mask

    def ink(self, mask, fill):
        self.reg.img.paste(fill, (0, 0), mask)

    def raise_(self, mask, edge=0.22, strength=0.85, face=0.16):
        """Moulds a mask's shapes in relief: their far edges catch the light, their near ones are in shade."""
        height = gaussian_filter(np.asarray(mask, np.float32) / 255.0, edge * self.reg.sx)
        slope = np.gradient(height, axis=0) * edge * self.reg.sx * 2.5
        self.weigh((1.0 + strength * slope + face * height).astype(np.float32))

    def grid(self):
        """Each pixel's x and y in the view."""
        w, h = self.reg.img.size
        return np.meshgrid(np.linspace(self.x0, self.x1, w), np.linspace(self.y1, self.y0, h))


def strip():
    """The deck's sunk strip: the name and the controls' words moulded in it, the badge's bed."""
    view = View("strip", C["strip"])
    view.raise_(view.traced("name", lambda x, y: (x, -y)))
    for words, x in (("OFF", -125.5), ("ON", -108.9), ("RESET", -78.9)):
        view.raise_(view.typed(words, "arialbd.ttf", 3.6, x, 106.2, 1.25), 0.16)
    x0, x1, y0, y1 = L.BADGE["recess"]
    view.rect(x0, x1, y0, y1, shade(C["strip"], -0.30), 1.8)
    view.rect(x0 + 0.35, x1, y0, y1 - 0.35, shade(C["strip"], -0.06), 1.6)
    return view.reg


def noise(rng, shape, across, along):
    """Even noise stretched along x, its middle 0 and its spread 1; across and along in pixels."""
    field = gaussian_filter(rng.normal(0.0, 1.0, shape), (across, along), mode="wrap")
    return field / field.std()


def wood():
    """The ends' printed walnut: fine lines along it that wander a little, slow bands of tone, short dark pores."""
    view = View("wood", C["wood"])
    w, h = view.reg.img.size
    mm, rng = view.reg.sx, np.random.default_rng(1981)
    wander = 1.1 * noise(rng, (h, w), 5.0 * mm, 28.0 * mm) * mm
    rows, columns = np.mgrid[0:h, 0:w]

    def wandering(across, along):
        return map_coordinates(noise(rng, (h, w), across * mm, along * mm), [rows + wander, columns], order=1, mode="wrap")
    tone = np.clip(0.5 + 0.13 * wandering(1.6, 22.0) + 0.10 * wandering(0.22, 6.0), 0.0, 1.0)[..., None]
    dark, mid, light = shade(C["wood"], -0.24), np.array(C["wood"], float), np.array(C["woodLight"], float)
    colour = np.where(tone < 0.5, dark + (mid - dark) * tone * 2, mid + (light - mid) * (tone - 0.5) * 2)
    pores = np.clip((wandering(0.17, 2.3) + 0.6 * wandering(1.8, 12.0) - 1.30) / 0.8, 0.0, 1.0)[..., None] * 0.85
    view.reg.img = Image.fromarray(np.clip(colour * (1 - pores) + np.array(C["woodDark"], float) * pores, 0, 255).astype(np.uint8)).convert("RGBA")
    view.reg.draw = ImageDraw.Draw(view.reg.img)
    return view.reg


def back():
    """The back, seen from behind: x runs to the left. The joint under the deck's edge, the vents, the plate with the power socket."""
    view, g, p = View("back", C["case"]), L.GRILLE, L.PLATE
    view.rect(view.x0, view.x1, L.SEAM - 0.45, L.SEAM + 0.45, C["dark"])
    x0, x1 = -g["x"][1], -g["x"][0]
    view.rect(x0, x1, *g["z"], shade(C["case"], -0.10))
    view.rect(x0, x1, g["z"][0], g["z"][0] + 0.7, shade(C["case"], -0.45))
    view.rect(x0, x0 + 0.8, *g["z"], shade(C["case"], -0.45))
    for k in range(g["count"]):
        a = -g["first"] + g["pitch"] * k
        view.rect(a, a + g["width"], g["z"][0] + 1.2, g["z"][1] - 0.4, C["dark"])
        view.rect(a + 1.7, a + g["width"], g["z"][0] + 1.9, g["z"][1] - 0.4, shade(C["case"], -0.30))
    x0, x1 = -p["x"][1], -p["x"][0]
    view.rect(x0, x1, *p["z"], C["dark"], 0.8)
    view.rect(x0 + 0.6, x1 - 0.6, p["z"][0] + 0.6, p["z"][1] - 0.6, C["case"], 0.6)
    x, z, r = p["din"]
    view.disc(-x, z, r, C["dark"])
    view.disc(-x, z, r - 0.9, C["plate"])
    for turn in (0, 45, 90, 135, 180):
        a = math.radians(180 + turn)
        view.disc(-x + 3.7 * math.cos(a), z + 3.7 * math.sin(a), 0.75, C["steel"])
    view.rect(-x - 1.1, -x + 1.1, z + r - 2.6, z + r - 0.9, C["steel"], 0.3)
    for x in p["screws"]:
        view.disc(-x, z, 2.7, C["dark"])
        view.disc(-x, z, 2.4, shade(C["steel"], -0.35))
        view.rect(-x - 1.5, -x + 1.5, z - 0.3, z + 0.3, C["dark"])
        view.rect(-x - 0.3, -x + 0.3, z - 1.5, z + 1.5, C["dark"])
    view.disc(-p["lead"][0], p["lead"][1], 2.5, C["dark"])
    return view.reg


def keypad(name, side):
    """A keypad: its keys, printed under one clear sheet, and the shade its raised frame drops on it."""
    view, k = View(name, C["plate"]), L.KEYS
    (w, h, r), (bw, bh, br) = k["size"], k["block"]
    for key, kind, a, b in L.key_middles(side):
        view.rect(a - w / 2, a + w / 2, b - h / 2, b + h / 2, C["tan"], r)
        view.rect(a - bw / 2, a + bw / 2, b - bh / 2, b + bh / 2, C["brown" if kind == "letter" else "cream"], br)
        place = lambda x, y, a=a, b=b: (a + x, b - y)  # noqa: E731
        if key.isdigit():
            view.ink(view.traced("digit_" + key, place), C["digit"])
        view.ink(view.traced("key_" + key, place), C["ink"])
    xs, ys = view.grid()
    outer = L.WINDOW["floor"][0] - np.abs(xs)
    fall = 0.42 * np.exp(-np.clip(outer, 0, None) / 1.1) + 0.42 * np.exp(-np.clip(L.WINDOW["floor"][2] - ys, 0, None) / 1.1)
    view.weigh((1.0 - np.clip(fall, 0.0, 0.5)).astype(np.float32))
    return view.reg


def mesh():
    """The inlay in a knob's top: a coarse weave."""
    view = View("mesh", C["mesh"])
    xs, ys = view.grid()
    pitch = 1.15
    weave = np.sin(2 * np.pi * xs / pitch) * np.sin(2 * np.pi * ys / pitch)
    view.weigh((0.86 + 0.34 * weave).astype(np.float32))
    return view.reg


def leather():
    """The body's grain, a tile that repeats: pebbles, their near sides in shade."""
    view = View("grain", C["case"])
    w, h = view.reg.img.size
    pebbles = noise(np.random.default_rng(350), (h, w), 0.42 * view.reg.sx, 0.55 * view.reg.sx)
    slope = np.roll(pebbles, -3, 0) - np.roll(pebbles, 3, 0)
    view.weigh((1.0 + 0.055 * slope / slope.std()).astype(np.float32))
    return view.reg


def label(made_up):
    """The cartridge's label: the console's name and the title on black, the game's picture under them."""
    view = View("label", C["dark"])
    top, picture = 35.0, Image.open(os.path.join(made_up, "paintings", "puck-rush", "keyart.png")).convert("RGB")
    (x0, y0), (x1, y1) = view.p(view.x0, top), view.p(view.x1, view.y0)
    view.reg.img.paste(ImageOps.fit(picture, (round(x1 - x0), round(y1 - y0)), Image.LANCZOS, centering=(0.5, 0.4)), (round(x0), round(y0)))
    k = 0.42
    view.ink(view.traced("name", lambda x, y: ((x + 5.5) * k - 6.5, 50.4 - (y + 116.0) * k)), C["white"])
    view.ink(view.typed("PUCK RUSH", "ariblk.ttf", 7.2, 0.0, 40.6, 1.0), C["white"])
    return view.reg


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for reg in (strip(), wood(), back(), keypad("left", -1), keypad("right", 1), mesh(), leather(), label(made_up)):
        reg.paste(image)
        margin(image, reg.rect, 10)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "crvision_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
