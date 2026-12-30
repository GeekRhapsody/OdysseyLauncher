"""The Mega Duck card's printing (megaduck_print.png) and its display switched off (megaduck_still.png), for the console theme's Mega Duck
model (megaduck.py).

`megaduck_print.png`, laid out as megaduck_layout.REGIONS says, each region in millimetres as the model's UVs map it: the face (the lens
with its words, the blue dots and the dark battery light, the keys' names, Mega Duck, the speaker's openings and the small grooves that
point at the controls), the back, the two sides, the top and the bottom (the seam's ends, the sockets, the switch's slot), the cartridge's
label (Flipside Pinball, a made-up game from tools/made-up-games) and swatches. The lettering is megaduck_lettering.svg, traced from
Evan-Amos's public domain photographs. Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system
Python (Pillow, numpy, scipy):

    python tools/console-models/megaduck_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import megaduck_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(hex_) for name, hex_ in L.COLOURS.items()}
LOW, HIGH = shade(C["shell"], -0.16), shade(C["shell"], 0.25)       # a moulded edge's shadow and its light


class View(Region):
    """A region drawn in its view's own millimetres, up being up."""

    def __init__(self, name, background):
        self.x0, x1, z0, self.z1 = L.VIEWS[name]
        super().__init__(L.REGIONS[name], x1 - self.x0, self.z1 - z0, background)

    def p(self, x, z):
        return ((x - self.x0) * self.sx, (self.z1 - z) * self.sy)

    def box(self, x0, y0, x1, y1):
        (a, b), (c, d) = self.p(x0, y0), self.p(x1, y1)
        return [min(a, c), min(b, d), max(a, c), max(b, d)]

    def word(self, name, ink, place=lambda x, z: (x, z)):
        """Traced lettering, its counters open."""
        mask = Image.new("1", self.img.size)
        for line in L.lettering(name):
            one = Image.new("1", self.img.size)
            ImageDraw.Draw(one).polygon([self.p(*place(x, z)) for x, z in line], fill=1)
            mask = ImageChops.logical_xor(mask, one)
        self.img.paste(ink, (0, 0), mask.convert("L"))

    def moulded(self, points, width=0.35, raised=False):
        """A moulded line: its shadow, and its light a little down and to the right (or the other way round)."""
        lit, dim = (LOW, HIGH) if raised else (HIGH, LOW)
        self.line([(x + 0.22, z - 0.22) for x, z in points], lit, width)
        self.line(points, dim, width)


def oblong(x0, x1, z0, z1, r, n=6):
    """A rectangle's outline with round corners, closed."""
    out = []
    for cx, cz, a in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        out += [(cx + r * math.cos(math.radians(a + 90 * k / n)), cz + r * math.sin(math.radians(a + 90 * k / n))) for k in range(n + 1)]
    return out + out[:1]


# ---- The face -----------------------------------------------------------------------------------------------------------

def face():
    reg = View("face", C["shell"])
    grown = [(x * 1.02, 105.5 + (z - 105.5) * 1.02) for x, z in L.LENS]
    reg.line(grown + grown[:2], shade(C["shell"], -0.10), 0.5)
    reg.poly(L.LENS, C["lens"])
    (x0, x1), (z0, z1) = L.WINDOW["x"], L.WINDOW["z"]
    reg.rect_(x0, z1, x1, z0, C["lens"])
    for name in ("off", "dc", "ext", "battery", "vol", "contrast"):
        reg.word(name, C["letter"])
    for x, z in ((31.25, 125.75), (32.1, 94.1)):                                # the full stops of EXT. and VOL.
        reg.circle(x, z, 0.24, C["letter"])
    for name in ("super", "high"):
        reg.word(name, C["teal"])
    for k in range(L.DOTS["count"]):
        reg.circle(L.DOTS["first"] + L.DOTS["step"] * k, L.DOTS["z"], L.DOTS["r"], C["dot"])
    (x, z), r = L.LIGHT["at"], L.LIGHT["r"]
    reg.circle(x, z, r, C["lamp"])
    reg.circle(x + 0.3, z + 0.35, r * 0.3, shade(C["lamp"], 0.35))
    for name in ("name", "a", "b", "select", "start", "phones"):
        reg.word(name, C["slate"])
    for (xa, za), (xb, zb) in L.MARKS:
        reg.line([(xa, za), (xb, zb)], shade(C["shell"], -0.05), 1.3)
        reg.circle(xb, zb, 0.95, shade(C["shell"], -0.07))
    reg.circle(*L.DIMPLE, 1.2, shade(C["shell"], -0.07))
    for a, b in L.SLITS:
        reg.line([a, b], (92, 84, 78), 0.42)
    return reg


# ---- The back, seen from behind --------------------------------------------------------------------------------------------

def back():
    reg = View("back", C["shell"])
    x0, x1, z0, z1 = L.DOOR
    reg.moulded(oblong(x0, x1, z0, z1, 1.2), 0.5)
    for a, b in ((57.6, 58.8), (54.2, 55.2)):                                    # the door's thumb grip
        reg.moulded(oblong(-9.2, 9.2, a, b, 0.5), 0.3)
    reg.moulded([(-9.2, 51.0), (9.2, 51.0), (9.2, 47.8), (0.0, 45.0), (-9.2, 47.8), (-9.2, 51.0)], 0.35)
    x0, x1, z0, z1 = L.CATCH
    arch = oblong(x0, x1, z0 - 9.0, z1, 2.6)[:14]                               # its two upper corners
    reg.moulded([(x1, z0 + 0.4)] + arch + [(x0, z0 + 0.4)], 0.4)
    reg.rect_(-5.4, z0 + 2.4, 5.4, z0 + 0.3, (74, 74, 74))
    reg.rect_(-4.8, z0 + 4.6, 4.8, z0 + 1.7, C["shell"], r=1.2, outline=LOW, width=0.3)
    x0, x1, z0, z1 = L.PANEL
    reg.moulded([(x0, z0), (x0, z1), (x1, z1), (x1, z0), (x0, z0)], 0.35)
    for x, z in L.SCREWS:
        for way in (-1, 1):
            reg.circle(way * x, z, 1.95, shade(C["shell"], -0.18))
            reg.circle(way * x + 0.25, z - 0.4, 1.35, shade(C["shell"], -0.34))
    for x, z in L.BUMPS:
        for way in (-1, 1):
            reg.circle(way * x + 0.2, z - 0.2, 0.75, LOW)
            reg.circle(way * x, z, 0.7, HIGH)
    return reg


# ---- The sides, the top and the bottom: depth from the face across, and height up ------------------------------------------

def sides(name):
    reg = View(name, C["shell"])
    if name == "right":
        (y0, y1), (z0, z1), d = L.PLUG["y"], L.PLUG["z"], L.PLUG["around"]
        reg.poly(oblong(y0 - d, y1 + d, z0 - d, z1 + d, 1.8), shade(C["shell"], -0.09))
        reg.moulded(oblong(y0 - d, y1 + d, z0 - d, z1 + d, 1.8), 0.5)
        reg.poly(oblong(y0, y1, z0, z1, 1.4), C["shell"])
        reg.moulded(oblong(y0, y1, z0, z1, 1.4), 0.55, raised=True)
        return reg
    (y0, y1), (z0, z1), (dy, dz) = L.SOCKET["y"], L.SOCKET["z"], L.SOCKET["around"]
    reg.moulded(oblong(y0 - dy, y1 + dy, z0 - dz, z1 + dz, 1.8), 0.5)
    reg.rect_(y0, z1, y1, z0, (40, 41, 44))
    y = (y0 + y1) / 2
    reg.circle(y, z1 - 2.7, 1.95, C["dark"])
    reg.circle(y, z1 - 2.7, 0.55, (150, 148, 142))
    reg.rect_(y - 1.0, z0 + 2.0, y + 1.0, z0 + 0.9, C["dark"])
    return reg


def ends(name):
    reg = View(name, C["shell"])
    if name == "top":
        x0, x1, y0, y1 = L.KNOB["slot"]
        reg.moulded(oblong(x0 - 0.5, x1 + 0.5, y0, y1, 3.6), 0.5)
        reg.poly(oblong(x0 + 0.4, x1 - 0.4, y0 + 1.7, y1 - 1.7, 2.6), (70, 70, 72))
        return reg
    x, y = L.JACK["at"]
    for r, tone in ((L.JACK["r"], (168, 168, 164)), (L.JACK["r"] - 0.7, (118, 116, 112)), (L.JACK["r"] - 1.15, (38, 36, 34))):
        reg.circle(x, y, r, tone)
    return reg


# ---- The cartridge ---------------------------------------------------------------------------------------------------------

def label(game):
    """The cartridge's back: three ribs over a black label, the picture in it and the console's name under it."""
    reg = View("label", C["cart"])
    for k in range(3):
        reg.line([(7.0, 52.6 - 1.7 * k), (47.0, 52.6 - 1.7 * k)], shade(C["cart"], -0.5), 0.6)
        reg.line([(7.0, 52.1 - 1.7 * k), (47.0, 52.1 - 1.7 * k)], shade(C["cart"], 0.18), 0.3)
    reg.rect_(5.0, 46.0, 49.0, 4.0, (12, 12, 14), r=2.0)
    a, b, c, d = reg.box(10.5, 45.0, 48.0, 11.0)
    reg.img.paste(ImageOps.fit(game.keyart, (round(c - a), round(d - b)), Image.LANCZOS, centering=(0.5, 0.4)), (round(a), round(b)))
    k = min((c - a) * 0.88 / game.logo.width, (d - b) * 0.36 / game.logo.height)
    logo = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
    reg.img.alpha_composite(logo, (round((a + c - logo.width) / 2), round(b + 1.2 * reg.sy)))
    one_line(reg, 18.0, 5.6, 0.42)
    for x in (2.6, 51.4):
        reg.circle(x, 25.0, 0.8, C["dark"])
    return reg


def one_line(reg, x0, z0, size):
    """The console's name on one line, white: Duck follows Mega."""
    mask = Image.new("1", reg.img.size)
    for line in name_line():
        one = Image.new("1", reg.img.size)
        ImageDraw.Draw(one).polygon([reg.p(x0 + x * size, z0 + z * size) for x, z in line], fill=1)
        mask = ImageChops.logical_xor(mask, one)
    reg.img.paste((236, 236, 236), (0, 0), mask.convert("L"))


def name_line():
    """Mega Duck's outlines with its two words on one line, from (0, 0), as the games' own start-up and labels write it."""
    out = []
    for line in L.lettering("name"):
        x, z = (sum(p[k] for p in line) / len(line) for k in (0, 1))
        tm = z > 30.0 and x > -13.5 and len(line) < 40
        duck = z < 22.0 and not tm
        out.append([(u + (62.4 if tm else 56.8 if duck else 36.5), v - (13.4 if duck else 22.0)) for u, v in line])
    return out


# ---- The display -----------------------------------------------------------------------------------------------------------

def _shadow():
    """The lens's edge over the display: its shadow along the top and the left."""
    w, h = L.VIDEO
    down, across = np.arange(h)[:, None], np.arange(w)[None]
    return ((1 - 0.30 * np.exp(-down / 7.0)) * (1 - 0.24 * np.exp(-across / 7.0)))[..., None].astype(np.float32)


SHADOW = _shadow()


def pane(lcd):
    """The `video` material's picture: the LCD (an array of its colours) in the middle of the window."""
    x, y = L.LCD_AT
    whole = np.empty((L.VIDEO[1], L.VIDEO[0], 3), np.float32)
    whole[:] = np.array(rgb(L.SHADES[3]), np.float32)
    big = np.repeat(np.repeat(lcd, L.SCALE, 0), L.SCALE, 1)
    whole[y:y + big.shape[0], x:x + big.shape[1]] = big
    return Image.fromarray(np.clip(whole * SHADOW * np.array(L.LCD_CAST, np.float32) + 0.5, 0, 255).astype(np.uint8))


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    game = S.made_up(*L.MADE_UP, made_up)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["shell"])
    for reg in (face(), back(), sides("right"), sides("left"), ends("top"), ends("bottom"), label(game)):
        reg.paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 26, y - 26, x + 25, y + 25], fill=C[name])
    image.save(os.path.join(out, "megaduck_print.png"), optimize=True)
    pane(np.broadcast_to(np.array(rgb(L.SHADES[3]), np.float32), (L.LCD[1], L.LCD[0], 3))).save(os.path.join(out, "megaduck_still.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
