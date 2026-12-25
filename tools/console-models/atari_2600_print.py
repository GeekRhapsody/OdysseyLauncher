"""The Atari 2600's printing, for the console theme's Atari 2600 model (tools/console-models/atari_2600.py).

Draws its two textures, their regions as atari_2600_layout.py places them. atari2600_print.png: the switch panel's three printed
parts and the wood's Fuji and ATARI, all the console's own lettering (atari_2600_lettering.svg, traced from public domain
photographs), the legends moulded in its top, the joystick's bezel (cx40_print.py) and the swatches everything else takes its
colour from. atari2600_wood.png: the wood-grain foil unfolded, and the cartridge's picture and end labels (a made-up game,
Odyssey). Run it with the system Python (Pillow, numpy and scipy):

    python tools/console-models/atari_2600_print.py <out folder>
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atari_2600_layout as L  # noqa: E402
import cx40_print  # noqa: E402
from cx40_print import ink, traced  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
GRAIN = 6                                                  # the wood's pixels a millimetre along it; twice that across


def region(name, ground):
    """A region of the first texture, and how a point of its view lands in it."""
    x0, x1, y0, y1 = L.VIEWS[name]
    return Region(L.REGIONS[name], x1 - x0, y1 - y0, ground), lambda x, y: (x - x0, y1 - y)


def panel():
    """The switch panel's printed parts."""
    words = dict(vcs=[("vcs", "white")], left=[("power", "salmon"), ("on", "salmon"), ("off", "salmon"), ("tvtype", "amber"), ("color", "amber"), ("bw", "amber")],
                 right=[("select", "amber"), ("reset", "amber"), ("arrow", "amber")])
    out = []
    for name, parts in words.items():
        reg, at = region(name, C["floor"])
        for word, colour in parts:
            ink(reg, traced(word), at, C[colour])
        if name == "right":                                # GAME RESET's arrow is GAME SELECT's again
            ink(reg, traced("arrow"), lambda x, y: at(x + L.SWITCHES["game_reset"] - L.SWITCHES["game_select"], y), C["amber"])
        out.append(reg)
    return out


def legends():
    """The ports' names, moulded in the housing's top: its own colour, their edges catching the light."""
    reg, at = region("legends", C["body"])
    lines = [("LEFT", -75.5, 17.2, 2.6), ("CONTROLLER", -75.5, 13.8, 2.6), ("RIGHT", 78.0, 17.2, 2.6), ("CONTROLLER", 78.0, 13.8, 2.6),
             ("DIFFICULTY", -27.0, 17.2, 2.6), ("DIFFICULTY", 30.0, 17.2, 2.6), ("POWER", 1.0, 17.2, 2.6), ("CHANNEL", 111.0, 17.2, 2.6), ("2   3", 111.0, 13.8, 2.6)]
    for x in (-27.0, 30.0):
        lines += [("EXPERT", x - 8.6, 10.6, 2.4), ("NOVICE", x + 8.6, 10.6, 2.4)]
    for text, x, y, size in lines:
        for move, tone in ((-0.16, -0.30), (0.16, 0.34), (0.0, 0.05)):
            reg.text(text, "GOTHICB.TTF", size, *at(x, y - move), shade(C["body"], tone))
    return reg


def wood():
    """The wood-grain foil, GRAIN pixels a millimetre along it: a walnut brown, fine pale and dark flecks, and long broken dark lines."""
    rng = np.random.default_rng(2600)
    long = L.wood_path()[-1][0]
    wide, high = round(2 * L.WOOD_VIEW * GRAIN), round(long * 2 * GRAIN)

    def noise(along, across):
        """Noise drawn out along the grain (millimetres), its spread 1."""
        n = gaussian_filter(rng.standard_normal((high, wide)), (across * 2 * GRAIN, along * GRAIN), mode="wrap")
        return n / n.std()
    step = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))  # noqa: E731
    ragged = noise(0.5, 0.05)
    lines = step(noise(30.0, 0.24) + 0.45 * ragged + 0.40 * noise(6.0, 0.24), 1.25, 1.85)
    fine = step(noise(12.0, 0.11) + 0.5 * ragged, 1.2, 2.2)
    tone = 1.0 + 0.10 * noise(60.0, 2.2) + 0.055 * noise(6.0, 0.10) + 0.05 * ragged
    base, dark = np.array((106, 65, 32), float), np.array((40, 23, 13), float)
    colour = base * tone[..., None] * np.array((1.0, 1.0, 1.0))
    amount = np.clip(0.88 * lines + 0.45 * fine, 0, 0.92)[..., None]
    return Image.fromarray(np.uint8(np.clip(colour * (1 - amount) + dark * amount, 0, 255)))


def atari(grain):
    """The Fuji and ATARI on their piece of the wood."""
    reg, at = region("atari", C["wood_end"])
    x0, x1, y0, y1 = L.VIEWS["atari"]
    top = L.wood_path()[-1][0]
    box = [(x0 + L.WOOD_VIEW) * GRAIN, (top - y1) * 2 * GRAIN, (x1 + L.WOOD_VIEW) * GRAIN, (top - y0) * 2 * GRAIN]
    reg.img.paste(grain.resize(reg.img.size, Image.BICUBIC, box=box), (0, 0))
    ink(reg, traced("atari"), at, C["white"])
    return reg


def mark(reg, x, y, high, colour):
    """The Fuji alone, its middle at (x, y)."""
    loops = [loop for loop in traced("atari") if min(v for _, v in loop) > 12.4]
    xs, ys = [p for loop in loops for p, _ in loop], [p for loop in loops for _, p in loop]
    k, cx, cy = high / (max(ys) - min(ys)), (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    ink(reg, loops, lambda a, b: (x + (a - cx) * k, y - (b - cy) * k), colour)


def labels():
    """The cartridge's picture label, black with a rounded picture, and its end label."""
    w, h, _ = L.CART["label"]
    ground, teal = (17, 17, 19), (88, 196, 214)
    face = Region(L.WOOD_REGIONS["label"], w, h, ground)
    face.text("game program™", "GOTHICB.TTF", 5.0, w / 2, 6.2, C["white"])
    face.text("ODYSSEY", "GOTHICB.TTF", 7.6, w / 2, 13.6, teal)
    face.text("Use with Joystick Controllers", "GOTHICB.TTF", 2.7, w / 2, 19.6, C["amber"])
    art = space((520, 440))
    ship(ImageDraw.Draw(art), 190, 262, 2.7, "#FFFFFF", "#FFB23C")
    x0, y0, x1, y1 = (round(v) for v in face.box(8.0, 22.8, w - 8.0, h - 12.4))
    hole = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(hole).rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], radius=face.width(5.0), fill=255)
    face.img.paste(art.convert("RGB").resize(hole.size, Image.LANCZOS), (x0, y0), hole)
    mark(face, 12.6, h - 6.4, 7.0, C["white"])
    face.text("ATARI", "GOTHICB.TTF", 4.2, 18.4, h - 5.6, C["white"], anchor="lm")
    face.text("CX2600", "GOTHICB.TTF", 2.6, w - 8.4, h - 5.6, C["white"], anchor="rm")
    ew, eh = L.CART["end"]
    end = Region(L.WOOD_REGIONS["end"], ew, eh, ground)
    end.text("ODYSSEY", "GOTHICB.TTF", 7.4, ew / 2, eh / 2, teal)
    return face, end


def bled(image, rect, by=4):
    """Carries a region's edges on past them, so its smaller mipmaps don't bring in what is beside it."""
    x, y, w, h = rect
    a = np.asarray(image).copy()
    y0, y1, x0, x1 = max(0, y - by), min(a.shape[0], y + h + by), max(0, x - by), min(a.shape[1], x + w + by)
    rows, columns = np.clip(np.arange(y0, y1), y, y + h - 1), np.clip(np.arange(x0, x1), x, x + w - 1)
    a[y0:y1, x0:x1] = a[rows][:, columns]
    return Image.fromarray(a)


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["floor"])
    grain = wood()
    for reg in panel() + [legends(), atari(grain), cx40_print.bezel(L.REGIONS["stick"], C["bezel"], C["amber"])]:
        reg.paste(image)
        image = bled(image, reg.rect)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 16, y - 16, x + 15, y + 15], fill=C[name])
    foil = Image.new("RGB", (L.ATLAS, L.ATLAS), C["cart"])
    x, y, w, h = L.WOOD_REGIONS["wood"]
    foil.paste(grain.resize((w, h), Image.LANCZOS), (x, y))
    foil = bled(foil, L.WOOD_REGIONS["wood"])
    for reg in labels():
        reg.paste(foil)
    for name, picture in (("print", image), ("wood", foil)):
        path = os.path.join(out, f"atari2600_{name}.png")
        picture.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
