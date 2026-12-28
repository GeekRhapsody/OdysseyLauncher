"""The GX4000 card's printing (gx4000_print.png), for the console theme's Amstrad GX4000 model (gx4000.py).

One image, laid out as gx4000_layout.REGIONS says, each region in the millimetres the model maps it in: the console's top from above (its fine lines,
the channels along its back, the moulded signs: so thin that they're drawn, for the mipmaps to soften), its front and back faces with their ports,
the AMSTRAD badge, the controller's face and D-pad, the cartridge's label (a made-up game from tools/made-up-games) and the swatches plain parts take
their colour from.

The lettering is gx4000_lettering.svg, traced from Evan-Amos's public domain photographs. Make the made-up games' library first
(tools/made-up-games/README.md), then run it with the system Python (Pillow, NumPy, SciPy):

    python tools/console-models/gx4000_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gx4000_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from atari7800_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
INK = {name: rgb(colour) for name, colour in L.INKS.items()}
GAME = ("redlnriv", "arcade")               # Redline Riviera, a made-up racer, as the console came with one


def tone(name, k):
    return tuple(min(255, round(v * k)) for v in C[name])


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

    def disc(self, x, y, r, colour):
        self.poly([(x + r * math.cos(a), y + r * math.sin(a)) for a in (2 * math.pi * k / 48 for k in range(48))], colour)

    def ring(self, x, y, r, wide, colour, inner):
        self.disc(x, y, r + wide / 2, colour)
        self.disc(x, y, r - wide / 2, inner)

    def line(self, points, wide, colour):
        for a, b in zip(points, points[1:]):
            d = math.dist(a, b)
            u, v = (b[0] - a[0]) / d * wide / 2, (b[1] - a[1]) / d * wide / 2
            self.poly([(a[0] - v - u, a[1] + u - v), (b[0] - v + u, b[1] + u + v), (b[0] + v + u, b[1] - u + v), (a[0] + v - u, a[1] - u - v)], colour)

    def word(self, name, colour, x=0.0, y=0.0):
        """One of the traced words, moved by (x, y): a letter's counter takes away from it."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(x + u, y - v) for u, v in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(colour, (0, 0), mask)


# ---- The console -----------------------------------------------------------------------------------------------------------------

def across(k):
    """One of the lines across the top, its left half from the middle out."""
    y, (a, b) = L.LINES[k], L.KINK
    if k == 1:
        return [(0.0, y), (L.HALF + 3.0, y)]
    way = -1 if k == 0 else 1
    line = [(0.0, y), (a[0], y + way * a[1]), (b[0], y + way * b[1])]
    return line if k in (0, 3) else line + [(L.HALF + 3.0, y + way * b[1])]


def top():
    """The console's top: the lines across it, the channels along its back, the signs."""
    view, r = View("top", C["case"]), L.RIBS
    for k in range(len(L.LINES)):
        for way in (-1, 1):
            line = [(way * x, y) for x, y in across(k)]
            view.line([(x, y - 0.5) for x, y in line], 0.5, tone("case", 1.04))
            view.line(line, 0.62, tone("case", 0.76))
    for k in range(r["count"]):
        x, (y0, y1) = r["first"] + k * r["pitch"], r["y"]
        lean = lambda y, x=x: x + (y - y0) / (y1 - y0) * r["slant"]  # noqa: E731
        view.poly([(x, y0), (x + r["wide"], y0), (lean(y1 + 2) + r["wide"], y1 + 2), (lean(y1 + 2), y1 + 2)], tone("case", 0.955))
        view.line([(x, y0), (lean(y1 + 2), y1 + 2)], 0.5, tone("case", 0.80))
        view.line([(x + r["wide"], y0), (lean(y1 + 2) + r["wide"], y1 + 2)], 0.5, tone("case", 0.88))
        view.line([(x, y0), (x + r["wide"], y0)], 0.45, tone("case", 0.86))
    (x, (y0, y1), (nx, ny)), d = (L.SLOT["x"], L.SLOT["y"], L.SLOT["notch"]), 0.45
    view.box(-x - d, x + d, y0 - d, y1 + d, tone("case", 0.80))                 # the slot's edge
    view.box(-nx - d, nx + d, y1, ny + d, tone("case", 0.80))
    x, y = L.LED["sign"]
    view.ring(x, y, 1.9, 0.35, tone("case", 0.86), C["case"])
    view.box(x - 0.2, x + 0.2, y - 1.0, y + 1.0, tone("case", 0.80))
    return view.reg


def pause():
    """PAUSE: its two bars, sunk in it."""
    view, p = View("pause", C["pause"]), L.PAUSE
    (w, h), y = p["size"], p["at"]
    for x in p["bars"]:
        view.box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, tone("pause", 0.84))
        view.box(x - w / 2 + 0.35, x + w / 2, y - h / 2, y + h / 2 - 0.35, tone("pause", 0.96))
    return view.reg


def pins(view, x, z, rows, colour, r=0.45, pitch=2.77, apart=2.84):
    for k, count in enumerate(rows):
        for n in range(count):
            view.disc(x + (n - (count - 1) / 2) * pitch, z + (0.5 - k) * apart, r, colour)


def shell(view, x, z, w, h, d, colour):
    """A D plug's outline, d in from its w x h edge."""
    a, b, up = w / 2 - d, w / 2 - 1.5 - d, h / 2 - d
    view.poly([(x - a, z + up - 1.0), (x - a + 1.0, z + up), (x + a - 1.0, z + up), (x + a, z + up - 1.0), (x + b, z - up + 1.0), (x + b - 1.0, z - up), (x - b + 1.0, z - up),
               (x - b, z - up + 1.0)], colour)


def front():
    """The front face: the line where the two halves meet."""
    view = View("front", C["case"])
    view.box(-125.0, 125.0, L.SEAM - 0.3, L.SEAM + 0.3, tone("case", 0.74))
    return view.reg


def ports():
    """The floors of the front's ports."""
    view = View("ports", C["dark"])
    (w, h), z = L.STICKS["size"], L.STICKS["z"]
    metal, black = (150, 148, 140), (38, 38, 40)
    for x in L.STICKS["x"]:
        view.box(x - w / 2 - 1, x + w / 2 + 1, z - h / 2 - 1, z + h / 2 + 1, tone("metal", 0.72))
        for d, colour in ((1.0, (206, 203, 190)), (1.7, black)):
            shell(view, x, z, w, h, d, colour)
        pins(view, x, z, (5, 4), (196, 160, 92))
    x, z, (w, h) = L.ANALOGUE["x"], L.ANALOGUE["z"], L.ANALOGUE["size"]
    view.box(x - w / 2 - 1, x + w / 2 + 1, z - h / 2 - 1, z + h / 2 + 1, metal)
    for d, colour in ((1.4, (214, 210, 196)), (2.1, (58, 58, 60))):
        shell(view, x, z, w, h, d, colour)
    pins(view, x, z, (8, 7), (14, 14, 15), 0.6)
    (x0, x1), (z0, z1) = L.GUN["x"], L.GUN["z"]
    view.box(x0 - 1, x1 + 1, z0 - 1, z1 + 1, (48, 48, 50))
    view.poly([(x0 + 2.4, z1 - 2.0), (x1 - 2.4, z1 - 2.0), (x1 - 2.4, z0 + 3.4), (x1 - 4.0, z0 + 3.4), (x1 - 4.0, z0 + 0.8), (x0 + 4.0, z0 + 0.8), (x0 + 4.0, z0 + 3.4), (x0 + 2.4, z0 + 3.4)],
              (14, 14, 15))
    for k in range(6):
        view.box(x0 + 4.4 + k * 0.95, x0 + 4.8 + k * 0.95, z1 - 5.0, z1 - 2.4, (150, 118, 60))
    return view.reg


def back():
    """The back face, as it's looked at: the seam, the power sockets, the monitor's, SCART, the channel switch and the aerial's."""
    view = View("back", C["case"])
    view.box(-125.0, 125.0, L.SEAM - 0.25, L.SEAM + 0.25, tone("case", 0.72))
    black, grey = (30, 30, 32), (62, 63, 66)
    (z0, z1) = L.DC["z"]
    for a, b in L.DC["x"]:
        view.box(-b, -a, z0, z1, black)
        view.box(0.5 - b, -a - 0.5, z0 + 0.5, z1 - 0.7, grey)
        view.disc(-(a + b) / 2, z0 + 7.0, 3.1, black)
        view.disc(-(a + b) / 2, z0 + 7.0, 1.0, (176, 168, 146))
    x, z, r = -L.DIN["x"], L.DIN["z"], L.DIN["r"]
    view.disc(x, z, r, grey)
    view.box(x - r, x + r, z - r, z, grey)
    view.disc(x, z, 6.9, black)
    view.disc(x, z, 6.2, grey)
    for k in range(8):
        a = math.radians(-30 + 40 * k)
        at = (x + 3.6 * math.cos(a), z + 3.6 * math.sin(a)) if k < 7 else (x, z)
        view.disc(*at, 0.75, black)
    (x0, x1), (z0, z1) = L.SCART["x"], L.SCART["z"]
    view.poly([(-x1, z1 - 2), (-x1 + 1.4, z1), (-x0 - 2, z1), (-x0, z1 - 2), (-x0, z0 + 2), (-x0 - 2, z0), (-x1 + 5, z0), (-x1 + 3.2, z0 + 1.6)], black)
    view.poly([(-x1 + 2.6, z1 - 2.6), (-x0 - 2.4, z1 - 2.6), (-x0 - 2.4, z0 + 2.4), (-x1 + 5.4, z0 + 2.4)], grey)
    for row, count in ((z1 - 5.6, 10), (z0 + 5.0, 11)):
        for k in range(count):
            at = -(x0 + x1) / 2 + 0.6 + (k - (count - 1) / 2) * 3.8
            view.box(at - 1.2, at + 1.2, row - 0.45, row + 0.45, black)
            view.box(at - 0.45, at + 0.45, row - 1.4, row + 1.4, black)
    (x0, x1), (z0, z1) = L.CHANNEL["x"], L.CHANNEL["z"]
    view.box(-x1, -x0, z0, z1, black)
    view.box(-x1 + 2.8, -x0 - 0.8, z0 + 1.4, z1 - 0.5, grey)
    x, z, r = -L.AERIAL["x"], L.AERIAL["z"], L.AERIAL["r"]
    view.disc(x, z, r + 0.9, (132, 131, 124))
    view.box(x - r - 0.9, x + r + 0.9, z - r - 1.6, z, (132, 131, 124))
    for d, colour in ((r, (206, 203, 192)), (2.6, (150, 146, 132)), (1.3, black)):
        view.disc(x, z, d, colour)
    return view.reg


def badge():
    """AMSTRAD in white over the red stripe, on grey."""
    view = View("badge", INK["grey"])
    high = view.y1
    view.poly([(13.9, 0.0), (20.4, 0.0), (28.3, high), (21.8, high)], INK["stripe"])
    view.word("amstrad", INK["white"], 0.0, high)
    return view.reg


# ---- The controller --------------------------------------------------------------------------------------------------------------

def pad():
    """The controller's face: the line round its sunk part, the rings round the D-pad and the buttons, 1 and 2."""
    view, line = View("pad", C["pad_face"]), tone("pad_face", 0.80)
    rim = L.HOOD["rim"]
    view.poly([(x, y + (2.0 if y > 20 else 0.0)) for x, y in rim], C["pad"])
    view.line(rim, 0.45, line)
    for (x, y), r in ((L.DPAD["at"], L.DPAD["ring"]), *((at, L.BUTTONS["ring"]) for at in L.BUTTONS["at"])):
        view.disc(x, y, r + 0.25, line)
        view.disc(x, y, r - 0.15, tone("pad", 1.02))
        view.disc(x, y, r - 0.7, C["dish"])
    for name, (x, _) in zip(("one", "two"), L.BUTTONS["at"]):
        view.word(name, INK["print"], x, L.DIGITS)
    return view.reg


def dpad():
    """The D-pad's top: the cross over the four quarters, an arrow sunk in each arm, the hollow in its middle."""
    view, d = View("dpad", tone("dpad", 1.04)), L.DPAD
    line = tone("dpad", 0.84)
    for turn in range(4):
        spin = lambda x, y, k=turn: [(x, y), (-y, x), (-x, -y), (y, -x)][k]  # noqa: E731
        view.poly([spin(*q) for q in ((-1.1, 5.0), (1.1, 5.0), (1.1, 7.4), (2.4, 7.4), (0.0, 10.4), (-2.4, 7.4), (-1.1, 7.4))], line)
        view.poly([spin(*q) for q in ((-0.7, 5.2), (0.9, 5.2), (0.9, 7.2), (1.8, 7.2), (0.1, 9.6), (-1.6, 7.6), (-0.7, 7.6))], tone("dpad", 0.95))
    view.ring(0.0, 0.0, 2.5, 0.5, line, tone("dpad", 0.96))
    view.box(-d["arm"], d["arm"], -0.01, 0.01, tone("dpad", 0.96))
    return view.reg


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------

def cartridge(made_up):
    """The label, folded over the cartridge's top: the orange band fading out across it, the made-up game's painting pale on white, its logo."""
    game, view = S.made_up(*GAME, made_up), View("cart", INK["white"])
    img, band = view.reg.img, 17.0
    w, h = img.size
    split = round(view.p(0.0, view.y1 - band)[1] * h / img.height)
    art = ImageOps.fit(game.keyart.convert("RGB"), (w, h - split), Image.LANCZOS, centering=(0.5, 0.6))
    img.paste(Image.blend(Image.new("RGB", art.size, INK["white"]), art, 0.62), (0, split))
    grid = np.linspace(0.0, 1.0, w)[None, :, None]
    fade = np.clip((grid - 0.45) / 0.65, 0.0, 1.0) ** 1.2 * 0.72
    shade = np.array(INK["orange"]) * (1 - fade) + np.array(INK["white"]) * fade
    img.paste(Image.fromarray(np.repeat(shade, split, axis=0).round().astype(np.uint8)), (0, 0))
    logo = ImageOps.contain(game.logo, (round(w * 0.96), round((h - split) * 0.5)), Image.LANCZOS)
    img.alpha_composite(logo, ((w - logo.width) // 2, split + round((h - split) * 0.03)))
    return view.reg


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for name, reg in dict(top=top(), front=front(), ports=ports(), back=back(), badge=badge(), pause=pause(), pad=pad(), dpad=dpad(), cart=cartridge(made_up)).items():
        reg.paste(image)
        margin(image, L.REGIONS[name], L.MARGIN)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "gx4000_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
