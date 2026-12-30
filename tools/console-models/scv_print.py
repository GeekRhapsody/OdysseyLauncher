"""The Super Cassette Vision card's printing (scv_print.png), for the console theme's Super Cassette Vision model (tools/console-models/scv.py).

Draws its atlas, its regions as scv_layout.py places them, each in millimetres as the model maps it: the console from above (the vents, the black panel with its green stripe,
its words, the frames and the keys), the two controllers' faces, the cartridge's label, the back's plate with its sockets, and the smoked flap; and the swatches plain parts take their
colour from. The image's alpha is how much the flap hides: its outer face nearly all, as the light has to go through it twice to come back out of a shut bay, its inner face
(the "clear" swatch, seen when it's open) nine tenths, as in the photograph of it open.

The panel's words, the keys' legends and CONTROLLER are scv_lettering.svg, traced from public domain photographs; the back's words are in a near font. The cartridge is a made-up game,
Nebula Swarm (tools/made-up-games), its label laid out as the real ones are: the title over the top edge, the controls in front. Run it with the system Python (Pillow, NumPy):

    python tools/console-models/scv_print.py <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scv_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from colecovision_print import View as Drawing  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
GROOVE = shade(C["pad"], -0.15)                              # between two of a controller's ribs
SHUT, OPEN = 0.996, 0.89                                    # how much the flap hides, from outside and from inside


class View(Drawing):
    """A region of the model's faces, drawn in its own millimetres."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def traced(self, name, fill, place=lambda x, y: (x, -y), keep=lambda x: True):
        """A traced word in a colour; place stands a point of it (x, y down) in the view; keep(x) picks its letters by where they start."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):                       # a letter's counter takes away from it
            if not keep(min(x for x, _ in loop)):
                continue
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*place(x, y)) for x, y in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(fill, (0, 0), mask)

    def typed(self, words, font, size, x, y, fill, anchor="mm"):
        self.reg.text(words, font, size, x - self.x0, self.y1 - y, fill, anchor)


# ---- The console from above ----------------------------------------------------------------------------------------------------------

def framed(view, part, inside):
    """A white frame round a hole, its inner edge in a little shade."""
    x0, x1, y0, y1 = part["frame"]
    view.rect(x0, x1, y0, y1, C["white"], 0.7)
    x0, x1, y0, y1 = part["hole"]
    view.rect(x0, x1, y0, y1, inside, 0.4)


def top():
    view = View("top", C["case"])
    v = L.VENTS
    for y in v["rows"]:                                     # soft enough not to break into dots when it's small
        view.rect(-v["half"], v["half"], y - 0.45, y + 0.45, shade(C["case"], -0.075))
        for x0, x1 in v["slits"]:
            view.rect(x0, x1, y - 0.45, y + 0.45, shade(C["case"], -0.24))
    p = L.PANEL
    view.rect(-p["half"], p["half"], *p["y"], C["panel"])
    view.rect(-p["half"], p["half"], *L.GREEN, C["green"])
    view.traced("epoch", C["panel"])
    view.traced("select", C["panel"])
    x0, x1, y = L.RULE
    view.rect(x0, x1, y - 0.3, y + 0.3, C["orange"])
    view.traced("super_shade", C["orange"])
    view.traced("super", C["print"])
    view.traced("cassette_vision", C["print"])
    view.rect(*L.GREY, C["grey"])
    for name in ("cassette", "component"):
        view.traced(name, C["print"])
    view.traced("analog", C["dim"])
    x0, x1, y0, y1 = L.SLOT["frame"]
    view.rect(x0, x1, y0, y1, C["white"], 2.0)
    for part in (L.SWITCH, L.RESET, L.PAUSE):
        framed(view, part, C["button"])
    for name in ("power", "off", "on", "reset", "pause"):
        view.traced(name, C["print"])
    t, k = L.TRAY, L.KEYS
    view.rect(*t["frame"], C["white"], 0.7)
    view.rect(*t["hole"], shade(C["white"], -0.05), 0.4)
    w, d = k["foot"]
    for y, row in zip(k["y"], L.LEGENDS):
        for x, legend in zip(k["x"], row):
            view.rect(x - w / 2 - 0.4, x + w / 2 + 0.4, y - d / 2 - 0.4, y + d / 2 + 0.4, shade(C["white"], -0.28), 0.6)
            view.rect(x - w / 2, x + w / 2, y - d / 2, y + d / 2, C["key"], 0.5)
            view.traced("key_" + legend, C["print"], lambda a, b: (a + x, y - b))
    x = k["x"][1]                                           # the slit over the 8
    view.rect(x - 2.6, x + 2.6, 149.0, 149.7, shade(C["white"], -0.5))
    return view.reg


# ---- The controllers and the cartridge -----------------------------------------------------------------------------------------------

def controller(name, colour):
    """A controller's face: v runs down it, from its cord's end."""
    view, p = View(name, C["pad"]), L.PAD
    at = lambda x, v: (x, L.VIEWS[name][3] - 2.4 - v)  # noqa: E731
    faint = shade(C["pad"], -0.13)

    def across(x0, x1, v, wide, fill):
        view.rect(x0, x1, at(0, v)[1] - wide / 2, at(0, v)[1] + wide / 2, fill)
    for v in p["lines"]:
        across(-18.0, 18.0, v, 0.45, faint)
    view.typed("START", "arialbd.ttf", 2.7, *at(0.0, 2.2), shade(C["pad"], -0.09))
    for v in p["ribs"]:
        for way in (-1, 1):
            across(*sorted((way * p["rib"], way * 28.0)), v, 0.9, GROOVE)
    w, v0, v1 = p["label"]
    across(-w, w, (v0 + v1) / 2, v1 - v0, C[colour])
    (a, b0), (c, b1) = p["band"]
    view.poly([at(-a - 0.55, b0), at(a + 0.55, b0), at(c + 0.35, b1 + 0.45), at(-c - 0.35, b1 + 0.45)], C["print"])
    view.poly([at(-a, b0), at(a, b0), at(c, b1), at(-c, b1)], C["band"])
    view.traced("controller", C[colour], at)
    k = 0.335
    for word in ("super", "cassette_vision"):
        view.traced(word, C["print"], lambda x, y: at((x + 46.4) * k, 34.4 + (y + 148.1) * k))
    x, y = at(0.0, p["stick"])
    r = p["ring"]
    view.disc(x, y, r + 0.25, faint)
    view.disc(x, y, r - 0.25, C["pad"])
    for turn in range(8):
        a = math.radians(45 * turn + 22.5)
        view.line([(x + d * math.cos(a), y + d * math.sin(a)) for d in (9.6, 12.4)], faint, 0.5)
    view.disc(x, y, p["hole"] + 0.35, C["dark"])
    return view.reg


def wall():
    """The case's sides, z up them: the joint round it, drawn so that it's softened when it's small."""
    view = View("wall", C["case"])
    view.rect(0.0, 10.0, L.SEAM - 0.4, L.SEAM + 0.3, C["seam"])
    return view.reg


def ribs():
    """A controller's sides, z up them: its ribs going on down, and the joint round it; and an orange button's ribs. v runs along them."""
    side, button = View("ribs", C["pad"]), View("cap", C["cap"])
    for v in L.PAD["ribs"]:
        side.rect(v - 0.45, v + 0.45, 1.2, 18.2, GROOVE)
    side.rect(-2.4, 88.4, L.PAD["seam"] - 0.3, L.PAD["seam"] + 0.3, C["seam"])
    for k in range(6):
        v = 5.2 + 2.5 * k
        button.rect(v - 0.35, v + 0.35, 0.0, 5.0, shade(C["cap"], -0.24))
    return side.reg, button.reg


def label():
    """The cartridge's label: 31.5 mm down its front, the rest over its top edge."""
    view = View("label", C["cartLabel"])
    x0, x1, _, top_ = L.VIEWS["label"]
    view.poly([(x0, top_), (0.0, top_), (x0, 23.5)], C["yellow"])
    a, k = math.radians(36.0), 0.36

    def stood(cx, cy, mx, my):
        """A word's middle (mx, my) put at (cx, cy), climbing along the corner's edge."""
        def place(x, y):
            u, v = (x - mx) * k, -(y - my) * k
            return cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a)
        return place
    view.traced("super", C["black"], stood(-23.4, 38.7, -81.0, -147.7))
    view.traced("cassette_vision", C["black"], stood(-20.6, 36.9, -48.7, -148.1), lambda x: x < -29.0)
    view.traced("cassette_vision", C["black"], stood(-18.6, 33.4, -14.6, -148.1), lambda x: x > -29.0)
    for words, y in (("NEBULA", 39.7), ("SWARM", 35.2)):
        view.typed(words, "ariblk.ttf", 5.2, 14.0, y, C["yellow"])
    white, wide = C["line"], 0.3
    view.line([(-4.2, 3.6), (-4.2, 22.0), (-2.6, 23.4), (6.6, 23.4), (8.2, 22.0), (8.2, 3.6), (-4.2, 3.6)], white, wide)      # a controller, its buttons and its stick
    for x in (-4.2, 6.6):
        view.rect(x, x + 1.6, 17.6, 22.2, white)
    for y in (18.4, 19.6, 20.8):
        view.line([(-2.0, y), (6.0, y)], white, 0.25)
    for r, fill in ((3.2, white), (2.9, C["cartLabel"]), (1.5, white)):
        view.disc(2.0, 10.0, r, fill)
    for x, y, way in ((-6.2, 20.0, 1), (10.2, 20.0, -1), (-3.6, 10.0, -1), (7.6, 10.0, 1)):
        view.poly([(x + way * 1.0, y), (x - way * 0.2, y + 1.1), (x - way * 0.2, y - 1.1)], white)
        view.rect(*sorted((x - way * 1.2, x - way * 0.2)), y - 0.45, y + 0.45, white)
    for words, x, y, anchor in (("ファイヤー", -8.2, 20.0, "rm"), ("ファイヤー", 12.2, 20.0, "lm"), ("左移動", -6.2, 10.0, "rm"), ("右移動", 10.4, 10.0, "lm")):
        view.typed(words, "YuGothB.ttc", 2.9, x, y, white, anchor)
    return view.reg


# ---- The back and the flap -----------------------------------------------------------------------------------------------------------

def back():
    """The back's plate, seen from behind: black over the joint, the case's colour under it, its sockets through both."""
    view = View("back", C["case"])
    line, black, ink = shade(C["case"], -0.12), C["black"], (176, 176, 176)
    view.rect(-72.0, 37.4, 7.6, 34.0, line, 3.6)
    view.rect(-71.6, 37.0, 8.0, 34.0, C["case"], 3.4)
    view.rect(-72.0, 37.4, 16.6, 35.6, black, 3.2)
    view.rect(-72.0, 37.4, 16.6, 24.0, black)
    for x, y, r in ((-53.3, 18.0, 4.9), (3.5, 16.8, 6.4)):                 # the sockets' rings
        view.disc(x, y, r, C["case"])
        view.disc(x, y, r - 1.4, C["dark"])
    view.rect(-22.6, -5.4, 13.0, 21.4, C["case"], 1.6)
    view.disc(-14.0, 20.9, 8.6, C["case"])
    view.rect(-21.2, -6.8, 14.4, 21.0, C["dark"], 1.0)
    view.disc(-14.0, 20.9, 7.2, C["dark"])
    view.disc(-14.0, 20.4, 6.0, (44, 44, 46))
    for k in range(8):
        a = math.radians(-60 + 300 / 7 * k)
        view.disc(-14.0 + 3.7 * math.cos(a), 20.4 + 3.7 * math.sin(a), 0.8, C["dark"])
    view.disc(-14.0, 20.4, 0.8, C["dark"])
    view.disc(-53.3, 18.0, 0.9, C["metal"])
    for r, fill in ((4.15, C["metal"]), (3.1, C["dark"]), (2.4, C["print"]), (1.1, C["dark"])):
        view.disc(3.3, 16.2, r, fill)
    view.rect(13.0, 24.0, 10.0, 16.6, C["case"])
    view.rect(13.6, 23.2, 12.0, 16.6, C["dark"])
    view.rect(18.8, 21.2, 12.4, 16.2, (58, 58, 60))
    for words, x, y in (("AC ADAPTER", -53.3, 26.9), ("RGB CONNECTOR", -14.2, 33.8), ("RF CORD", 3.4, 29.5), ("RGB", 11.8, 25.4), ("2-CH", 18.2, 22.6), ("1-CH", 28.6, 22.6), ("RF", 23.4, 25.6)):
        view.typed(words, "arial.ttf", 2.2, x, y, ink)
    for x, y0, y1 in ((-53.3, 22.6, 25.6), (-14.0, 30.4, 32.5), (3.5, 24.2, 28.2)):
        view.line([(x, y0), (x, y1)], ink, 0.35)
        view.disc(x, y0, 0.55, ink)
    for path in (((11.8, 24.0), (11.8, 20.2), (15.8, 20.2), (15.8, 18.4)), ((18.2, 21.2), (18.2, 18.4)), ((18.2, 23.8), (18.2, 25.8), (21.6, 25.8)), ((25.2, 25.8), (28.6, 25.8), (28.6, 23.8)),
                 ((28.6, 21.2), (28.6, 20.2), (20.6, 20.2), (20.6, 18.4))):
        view.line(path, ink, 0.35)
    for x in (15.8, 18.2, 20.6):
        view.disc(x, 18.4, 0.55, ink)
    return view.reg


def smoke():
    """The flap's outer face, from its front edge (0) back: its slope catches the light, its level part behind the bend doesn't."""
    view = View("smoke", C["smoke"])
    h, w = view.reg.img.height, view.reg.img.width
    s = np.linspace(L.VIEWS["smoke"][3], 0.0, h)[:, None] * np.ones((1, w))
    skirt = math.dist(*L.FLAP["line"][2:4])
    bend = skirt + math.dist(*L.FLAP["line"][1:3])
    x = np.linspace(-1.0, 1.0, w)[None, :]
    light = np.where((s > skirt) & (s < bend), 0.62 + 0.38 * s / bend, 0.0) * (1.0 - 0.18 * (x + 0.25) ** 2)
    tone = np.array(C["smoke"], np.float32) + light[..., None] * (np.array((66, 66, 67), np.float32) - np.array(C["smoke"], np.float32))
    view.reg.img = Image.fromarray(tone.astype(np.uint8)).convert("RGBA")
    return view.reg


# ---- The atlas ---------------------------------------------------------------------------------------------------------------------------

def main(out):
    os.makedirs(out, exist_ok=True)
    image, hides = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"]), Image.new("L", (L.ATLAS, L.ATLAS), 255)
    for reg in (top(), controller("pad1", "label1"), controller("pad2", "label2"), label(), *ribs(), wall(), back(), smoke()):
        reg.paste(image)
        margin(image, reg.rect, 8)
    swatches(image, L.SWATCHES, C)
    x, y, w, h = L.REGIONS["smoke"]
    ImageDraw.Draw(hides).rectangle([x - 8, y - 8, x + w + 7, y + h + 7], fill=round(255 * SHUT))
    x, y = L.SWATCHES["clear"]
    ImageDraw.Draw(hides).rectangle([x - 22, y - 22, x + 21, y + 21], fill=round(255 * OPEN))
    image.putalpha(hides)
    path = os.path.join(out, "scv_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
