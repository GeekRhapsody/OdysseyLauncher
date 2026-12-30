"""The Bally Astrocade card's printing (astrocade_print.png), for the console theme's model (astrocade.py).

One image, laid out as astrocade_layout.REGIONS says, each region in the millimetres the model maps it in: the panel from above (its gold frame, the keypad's
brushed plate with its operators' yellow column and the keys' legends, the plate round the cassette's well, RESET and EJECT), the badge, the walnut's grain, the
rim's gold line, the controller's knurled side with its Bally roundel, a Videocade's label (Hive Hustle, a made-up game from tools/made-up-games), the base's back
with its sockets, the pins at the back of the well, and the swatches plain parts take their colour from. The smoked cover's two regions (face, top) have an alpha: how
much of what lies behind it hides.

Bally, PROFESSIONAL arcade and TM are the badge's own (astrocade_lettering.svg, traced from a public domain photograph); videocade is set in arcade's letters, its v, i and
o drawn to go with them. The rest is set in near fonts where the photographs have it. Run it with the system Python (Pillow, NumPy, SciPy):

    python tools/console-models/astrocade_print.py <out folder>
"""

import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import astrocade_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
TITLE = "HIVE HUSTLE"                                       # tools/made-up-games's hivehstl, as a Videocade
SEE_THROUGH = ("face", "top")
TINT = dict(wood=(1.36, 1.42, 0.98), flank=(0.96, 1.0, 0.80))      # against the launcher's lights, which redden what faces the viewer: with it the app shows the photographs' browns


def tone(name, k):
    return tuple(max(0, min(255, round(v * k))) for v in C[name])


def outlines(name):
    """A traced word's loops, in millimetres, y down: astrocade_lettering.svg says from where."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "astrocade_lettering.svg"), encoding="utf-8") as f:
        path = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    return [[tuple(map(float, q.split(","))) for q in loop.split()] for loop in re.findall(r"M([^z]+)z", path)]


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def box(self, x0, x1, y0, y1, fill, r=0.0, outline=None, width=0.0):
        self.reg.rect_(x0 - self.x0, self.y1 - y1, x1 - self.x0, self.y1 - y0, fill, r, outline, width)

    def poly(self, points, fill):
        self.reg.draw.polygon([self.p(*q) for q in points], fill=fill)

    def line(self, points, fill, width):
        self.reg.draw.line([self.p(*q) for q in points], fill=fill, width=self.reg.width(width), joint="curve")

    def ink(self, loops, fill, place=lambda x, y: (x, -y)):
        """Outlines filled with a colour, a letter's counter left out of it; place stands a point of them (x, y down) in the view."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in loops:
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*place(x, y)) for x, y in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(fill, (0, 0), mask)

    def words(self, text, font, high, x, y, fill, length=None, angle=0.0, hollow=0.0):
        """Words with capitals high tall, their middle at (x, y), stretched to a length, turned, or only their outline drawn."""
        f = ImageFont.truetype(FONTS + font, 200)
        a, b, c, d = f.getbbox(text)
        size = f.getbbox("H")
        k = high * self.reg.sy / (size[3] - size[1])
        line = max(1, round(hollow * self.reg.sy / k)) if hollow else 0
        mask = Image.new("L", (c - a + 2 * line, d - b + 2 * line), 0)
        if line:
            ImageDraw.Draw(mask).text((line - a, line - b), text, font=f, fill=0, stroke_width=line, stroke_fill=255)
            inner = Image.new("L", mask.size, 0)
            ImageDraw.Draw(inner).text((line - a, line - b), text, font=f, fill=255)
            mask = ImageChops.subtract(mask, inner)
        else:
            ImageDraw.Draw(mask).text((-a, -b), text, font=f, fill=255)
        wide = length * self.reg.sx if length else mask.width * k * self.reg.sx / self.reg.sy
        mask = mask.resize((max(1, round(wide)), max(1, round(mask.height * k))), Image.LANCZOS).rotate(angle, expand=True, resample=Image.BICUBIC)
        px, py = self.p(x, y)
        self.reg.img.paste(fill, (round(px - mask.width / 2), round(py - mask.height / 2)), mask)

    def noise(self, along, across, seed):
        """Even noise as big as the region, smoothed by millimetres each way, its spread 1."""
        h, w = self.reg.img.height, self.reg.img.width
        field = gaussian_filter(np.random.default_rng(seed).normal(0.0, 1.0, (h, w)), (across * self.reg.sy, along * self.reg.sx), mode="wrap")
        return field / field.std()

    def weigh(self, by, x0=-1e9, x1=1e9, y0=-1e9, y1=1e9):
        """Lightens or darkens a box of the view by a field."""
        h, w = self.reg.img.height, self.reg.img.width
        xs, ys = self.x0 + (np.arange(w) + 0.5) / self.reg.sx, self.y1 - (np.arange(h) + 0.5) / self.reg.sy
        on = ((ys > y0) & (ys < y1))[:, None] & ((xs > x0) & (xs < x1))[None, :]
        self.paint(np.asarray(self.reg.img.convert("RGB"), float) * np.where(on, by, 1.0)[..., None])

    def paint(self, colour):
        self.reg.img = Image.fromarray(np.clip(colour, 0, 255).astype(np.uint8)).convert("RGBA")
        self.reg.draw = ImageDraw.Draw(self.reg.img)


# ---- The panel -------------------------------------------------------------------------------------------------------------------

def arrow(view, x, s, high, fill):
    """The keypad's up and down arrows: a filled head on a short stem."""
    way = 1 if high > 0 else -1
    view.line([(x, s - way * 1.3), (x, s + way * 0.4)], fill, 0.45)
    view.poly([(x - 0.95, s - way * 0.1), (x + 0.95, s - way * 0.1), (x, s + way * 1.4)], fill)


def keypad(view):
    """The brushed plate, the yellow column, the line round the keys, their legends and the shade each key throws."""
    x0, x1 = L.PANEL["x"][0] + L.PANEL["line"], L.PANEL["middle"]
    view.box(x0, x1, 0.0, L.PANEL["s"][1], C["plate"])
    view.weigh(1.0 + 0.022 * view.noise(9.0, 0.12, 5), x0, x1)
    f, y = L.FENCE, L.YELLOW
    line = tone("plate", 0.58)
    view.box(*y["x"], 0.0, y["s"], C["yellow"])
    view.line([(f["x"][0], 0.0), (f["x"][0], f["s"]), (f["x"][1], f["s"]), (f["x"][1], 0.0)], line, 0.6)
    (w, h), dark = L.KEYS["foot"], C["ink"]
    for legend, x, s in L.keys():
        view.box(x - w / 2 - 0.4, x + w / 2 + 0.6, s - h / 2 - 0.5, s + h / 2 + 0.3, tone("plate", 0.55), 0.8)
        up = s + h / 2 + 2.5
        if legend in ("up", "down"):
            arrow(view, x, up, 1 if legend == "up" else -1, dark)
        elif legend == ".":
            view.box(x - 0.35, x + 0.35, up - 0.9, up - 0.2, dark)
        elif legend in "÷-+=x":
            view.words({"-": "–", "x": "X"}.get(legend, legend), "arialbd.ttf", 2.5 if legend != "x" else 2.2, x, up, dark)
        else:
            view.words(legend, "arialbd.ttf", 2.3, x, up, dark)


def lip_words(view):
    """INSERT, the hollow arrow and CASSETTE, moulded in the slope over the slot: lit below, dark above."""
    s = 87.6
    for shift, k in ((-0.22, 1.38), (0.0, 0.62)):
        fill = tone("right", k)
        view.words("INSERT", "arial.ttf", 5.2, 20.5, s + shift, fill, 28.0, hollow=0.28)
        view.words("CASSETTE", "arial.ttf", 5.2, 80.5, s + shift, fill, 39.5, hollow=0.28)
        points = [(43.9, 93.0), (50.1, 93.0), (51.5, 85.4), (54.9, 85.4), (48.0, 80.9), (40.6, 85.4), (44.6, 85.4), (43.9, 93.0)]
        view.line([(x, y + shift) for x, y in points], fill, 0.4)


def panel():
    view = View("panel", C["right"])
    keypad(view)
    (x0, x1), (s0, s1), t = L.PANEL["x"], L.PANEL["s"], L.PANEL["line"]
    m = L.PANEL["middle"]
    lip_words(view)
    a, b = L.TAB
    view.box(*a, *b, tone("metal", 1.25))
    view.box(*a, b[1] - 1.8, b[1], tone("metal", 0.35))
    for name, high, long, font in (("reset", 5.0, 15.6, "ARLRDBD.TTF"), ("eject", 4.8, 21.0, "GOTHICB.TTF")):
        (a, b), (c, d) = L.BUTTONS[name][:2]
        view.box(a - 1.2, b + 1.6, c - 1.4, d + 0.8, C["dark"], 1.0) if name == "reset" else None
        view.box(a, b, c, d, C["button"], 0.6)
        view.words(name.upper(), font, high, (a + b) / 2 - 0.4, (c + d) / 2 + 1.2, C["gold"], long)
    x2, x3, s2, s3 = x0 - L.PANEL["border"], x1 + L.PANEL["border"], s0 - L.PANEL["border"], s1 + L.PANEL["border"]
    for box in ((x2, x3, s2, s0), (x2, x3, s1, s3), (x2, x0, s2, s3), (x1, x3, s2, s3)):
        view.box(*box, C["case"])
    for box in ((x0 - 1.5, x1, s1, s1 + 1.8), (x0 - 1.5, x0, s0, s1)):      # the groove shows behind the line and at its left
        view.box(*box, tone("case", 0.55))
    view.box(m + t / 2, m + t / 2 + 1.2, s0, s1, tone("right", 0.7))
    for box in ((x0, x1, s0, s0 + t), (x0, x1, s1 - t, s1), (x0, x0 + t, s0, s1), (x1 - t, x1, s0, s1), (m - t / 2, m + t / 2, s0, s1)):
        view.box(*box, C["gold"])
    return view.reg


def pins():
    """What shows under the lip: the cartridge connector's row of contacts."""
    view = View("pins", C["dark"])
    view.box(14.0, 92.0, -16.5, -9.5, (28, 28, 30))
    for k in range(26):
        x = 21.0 + 63.0 * k / 25
        view.box(x - 0.55, x + 0.55, -14.6, -12.8, (150, 150, 146))
    return view.reg


# ---- The badge -------------------------------------------------------------------------------------------------------------------

def badge():
    """The badge: a stepped frame, Bally raised on white, PROFESSIONAL arcade in white on red."""
    view = View("badge", C["silver"])
    w, h = view.x1, view.y1
    view.box(0.0, w, 0.0, 0.5, tone("silver", 0.62))
    view.box(1.7, w - 1.7, 1.7, h - 1.7, tone("silver", 1.18))
    view.box(2.4, w - 2.4, 2.4, h - 2.4, tone("silver", 0.72))
    view.box(3.3, 44.9, 3.6, h - 3.6, C["white"], 0.6)
    view.box(46.6, w - 3.3, 3.6, h - 3.6, C["red"], 0.4)
    view.ink(outlines("bally"), tone("white", 1.06), lambda x, y: (x - 0.2, h - y + 0.25))
    view.ink(outlines("bally"), tone("silver", 0.66), lambda x, y: (x, h - y))
    for name in ("professional", "arcade", "tm"):
        view.ink(outlines(name), C["white"], lambda x, y: (x, h - y))
    return view.reg


# ---- The case --------------------------------------------------------------------------------------------------------------------

def wood(name):
    """The walnut: broad bands that wander, dark veins and fine short pores, all along the grain."""
    view = View(name, C["wood"])
    h, w = view.reg.img.height, view.reg.img.width
    wander = 2.2 * view.reg.sy * view.noise(40.0, 9.0, 21)
    rows, columns = np.mgrid[0:h, 0:w]
    bands, veins = (map_coordinates(view.noise(*size), [rows + wander, columns], order=1, mode="wrap") for size in ((50.0, 1.9, 32), (30.0, 0.7, 33)))
    k = np.clip(0.54 + 0.15 * bands + 0.10 * view.noise(8.0, 0.3, 25), 0.0, 1.0)[..., None]
    dark, mid, light = (np.array(C["wood" + part], float) for part in ("Dark", "", "Light"))
    colour = np.where(k < 0.5, dark + (mid - dark) * (0.35 + 1.3 * k), mid + (light - mid) * (k - 0.5) * 2)
    for field, start, wide, most in ((veins, 0.7, 1.0, 0.62), (view.noise(4.5, 0.18, 24), 0.9, 1.2, 0.5)):
        share = np.clip((field - start) / wide, 0.0, 1.0)[..., None] * most
        colour = colour * (1 - share) + dark * share
    view.paint(colour * np.array(TINT[name]))
    return view.reg


def rim():
    """The black rim with its gold line, a slow gleam along the metal."""
    view = View("rim", C["rim"])
    a, b = L.RIM["gold"]
    view.box(0.0, 1.0, a, b, C["gold"])
    t = (np.arange(view.reg.img.width) + 0.5) / view.reg.img.width
    view.weigh((0.98 + 0.14 * np.sin(2 * math.pi * (5.0 * t + 0.2)) * np.sin(math.pi * t))[None, :], y0=a, y1=b)
    view.box(0.0, 1.0, a, a + 0.5, tone("gold", 0.72))
    return view.reg


def back():
    """The base's back in the case's opening: four sockets for the controllers, the expansion's cover."""
    view = View("back", C["base"])
    view.box(-19.5, 56.0, 3.0, 25.0, tone("base", 0.55))
    view.box(-18.3, 54.8, 4.2, 23.8, tone("base", 0.92))
    for x in L.PORTS:
        view.box(x - 9.5, x + 9.5, 10.0, 21.0, C["dark"], 2.0)
        view.box(x - 7.0, x + 7.0, 13.0, 18.0, tone("base", 0.7), 1.5)
    return view.reg


# ---- The controller and the Videocade ----------------------------------------------------------------------------------------------

def grip():
    """The controller's side: the knurled panel sunk in glossy black, and Bally in its ring."""
    view = View("grip", C["pad"])
    ring = [(u, -v) for u, v in L.KNURL]
    view.poly(ring, tone("knurl", 0.62))
    mask = Image.new("L", view.reg.img.size, 0)
    ImageDraw.Draw(mask).polygon([view.p(*q) for q in ring], fill=255)
    lines = Image.new("RGBA", view.reg.img.size, (*C["knurl"], 255))
    d = ImageDraw.Draw(lines)
    step = 2.6
    for k in range(-60, 120):
        for way in (1, -1):
            d.line([view.p(k * step, way * -60.0), view.p(k * step + 70.0, way * 60.0)], fill=tone("knurl", 0.60), width=view.reg.width(0.6))
    view.reg.img.paste(lines, (0, 0), mask)
    view.reg.draw = ImageDraw.Draw(view.reg.img)
    view.line([*ring, ring[0]], tone("pad", 0.6), 0.5)
    x, y, r = L.GRIP["circle"]
    view.reg.circle(x - view.x0, view.y1 + y, r, None, C["gold"], 0.8)
    turn, k = math.radians(-76.0), 0.35                     # it reads with the knob up: here the knob is to the right
    c, s = math.cos(turn), math.sin(turn)
    view.ink(outlines("bally"), C["gold"], lambda a, b: (x + k * ((a - 24.0) * c + (b - 15.1) * s), -y + k * ((a - 24.0) * s - (b - 15.1) * c)))
    return view.reg


def videocade_letters():
    """videocade in the badge's letters, a unit a millimetre of the badge, y down from its x-height: each letter's loops and width."""
    a, r, c, a2, d, e = sorted((loop for loop in outlines("arcade")), key=lambda loop: min(x for x, _ in loop))
    top = min(y for _, y in a)
    foot = max(y for _, y in a)
    own = {n: [(x - min(q[0] for q in loop), y - top) for x, y in loop] for n, loop in (("a", a2), ("c", c), ("d", d), ("e", e))}
    high, wide = foot - top, 10.9
    ring = lambda rx, ry: [(wide / 2 + rx * math.cos(t), high / 2 + ry * math.sin(t)) for t in (math.pi * k / 8 + math.pi / 16 for k in range(16))]  # noqa: E731
    letters = {n: ([loop], max(x for x, _ in loop)) for n, loop in own.items()}
    letters["o"] = ([ring(wide / 2, high / 2), ring(wide / 2 - 3.6, high / 2 - 4.0)], wide)
    letters["i"] = ([[(0.0, 0.0), (3.5, 0.0), (3.5, high), (0.0, high)], [(0.0, -3.4), (3.5, -3.4), (3.5, -0.8), (0.0, -0.8)]], 3.5)
    letters["v"] = ([[(0.0, 0.0), (3.7, 0.0), (5.6, high * 0.62), (7.5, 0.0), (11.2, 0.0), (7.3, high), (3.9, high)]], 11.2)
    return letters, high


def videocade():
    """The Videocade's face: black, and its label: Bally in red up its left end, videocade, the made-up game's name and the series' blue stripe."""
    view = View("cart", C["shell"])
    (x0, x1), (y0, y1) = L.VIDEOCADE["label"]
    view.box(x0 - 0.9, x1 + 0.9, y0 - 0.9, y1 + 0.9, tone("shell", 0.5), 1.0)
    view.box(x0, x1, y0, y1, C["label"], 2.0)
    stripe = [(-10.5, y0), (1.0, y0), (x1, -7.4), (x1, -1.0)]
    view.poly(stripe, C["blue"])
    view.words("ACTION/SKILLS SERIES", "GOTHICB.TTF", 2.3, 20.8, -12.9, C["label"], 38.0, 23.4)
    view.ink(outlines("bally"), C["red"], lambda x, y: (-41.6 + (y - 7.15) * 0.98, -23.0 + (x - 7.46) * 1.10))
    view.words("PROFESSIONAL", "GOTHICB.TTF", 2.3, -8.8, 12.2, C["dark"], 22.0)
    letters, high = videocade_letters()
    word = "videocade"
    long = sum(letters[n][1] + 0.55 for n in word) - 0.55
    kx, ky, at = 62.0 / long, 9.6 / high, -20.0
    for n in word:
        loops, wide = letters[n]
        view.ink(loops, C["dark"], lambda x, y, at=at: (at + x * kx, 8.4 - y * ky))
        at += (wide + 0.55) * kx
    view.words(TITLE, "ARIALNB.TTF", 4.2, -5.0, -6.4, C["blue"], 31.0)
    return view.reg


# ---- The cover -------------------------------------------------------------------------------------------------------------------

def smoked(name):
    """The clear brown of the cover, lit along its bend and fading from there: its colour, and how much it hides."""
    view = View(name, C["smoke"])
    h, w = view.reg.img.height, view.reg.img.width
    v, u = np.mgrid[0:h, 0:w]
    u, v = (u + 0.5) / w, (v + 0.5) / h                     # across; down from its upper (further) edge
    if name == "face":
        sheen = 0.52 * np.exp(-(v / 0.09) ** 1.2) + 0.13 * np.exp(-((v - 0.05) / 0.40) ** 2) * (1.0 - 0.5 * u)
        hides = 0.58
    else:
        sheen = 0.14 * np.exp(-((1 - v) / 0.05) ** 1.2) + 0.11 * np.exp(-((u - 0.28 - 0.35 * (1 - v)) / 0.16) ** 2) + 0.03 + 0.16 * np.exp(-(v / 0.03) ** 1.5)
        hides = 0.48
    light = np.array((172.0, 172.0, 156.0))
    view.paint(np.array(C["smoke"], float) + (light - np.array(C["smoke"], float)) * (sheen / (hides + sheen * (1 - hides)))[..., None])
    alpha = np.clip(hides + sheen * (1 - hides), 0.0, 1.0)
    return view.reg, Image.fromarray(np.round(alpha * 255).astype(np.uint8))


def main(out):
    os.makedirs(out, exist_ok=True)
    image, clear = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"]), Image.new("L", (L.ATLAS, L.ATLAS), 255)
    regions = dict(panel=panel(), pins=pins(), badge=badge(), flank=wood("flank"), wood=wood("wood"), rim=rim(), back=back(), grip=grip(), cart=videocade())
    for name in SEE_THROUGH:
        regions[name], alpha = smoked(name)
        x, y, w, h = L.REGIONS[name]
        clear.paste(alpha.resize((w, h), Image.LANCZOS), (x, y))
        margin(clear, L.REGIONS[name], L.MARGIN)
    for name, reg in regions.items():
        reg.paste(image)
        margin(image, L.REGIONS[name], L.MARGIN)
    swatches(image, L.SWATCHES, C)
    image.putalpha(clear)
    path = os.path.join(out, "astrocade_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
