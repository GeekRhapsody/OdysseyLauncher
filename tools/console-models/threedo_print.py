"""The Panasonic FZ-1's printing, for the console theme's 3DO model (tools/console-models/threedo.py).

Draws its two textures, their regions as threedo_layout.py places them, each in millimetres as the model maps it:

- threedo_print.png: the front's strip (READY and the 3DO mark, R.E.A.L. 3DO INTERACTIVE MULTIPLAYER FZ-1, ACCESS and the Compact Disc's
  mark), the tray door's gold Panasonic, R.E.A.L. on the top, the back with its sockets, POWER, OPEN/CLOSE and CONTROLLER, the
  controller's face, and the swatches plain parts take their colour from;
- threedo_disc.png: the CD's label (a made-up game, Odyssey, with the 3DO logo).

The markings are the real ones: threedo_lettering.svg, traced from public domain photographs of the console, and Panasonic's name from
Wikimedia Commons' Panasonic logo.svg; the 3DO logo is threedo_logo.svg (Commons' 3DO Logo.svg; both public domain as text logos). Run it
with the system Python (Pillow, ImageMagick):

    python tools/console-models/threedo_print.py <out folder>
"""

import io
import math
import os
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import threedo_layout as L  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
SANS = "arial.ttf"


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.x0, x1, y0, self.y1 = L.VIEWS[name]
        self.ground = ground
        self.reg = Region(L.REGIONS[name], x1 - self.x0, self.y1 - y0, ground)

    def at(self, x, y):
        return x - self.x0, self.y1 - y

    def poly(self, points, fill):
        self.reg.poly([self.at(*p) for p in points], fill)

    def line(self, points, fill, width):
        self.reg.line([self.at(*p) for p in points], fill, width)

    def block(self, x0, x1, y0, y1, fill, r=0.0):
        self.reg.rect_(*self.at(x0, y1), *self.at(x1, y0), fill, r=r)

    def ring(self, at, r, fill, outline=None, width=0.0):
        self.reg.circle(*self.at(*at), r, fill, outline=outline, width=width)

    def marking(self, name, fill, scale=1.0, at=(0.0, 0.0)):
        """One of the real markings, its outlines filled where an odd number of them lie one in another."""
        ink = Image.new("1", self.reg.img.size)
        for loop in L.outlines(name, scale, at):
            one = Image.new("1", ink.size)
            ImageDraw.Draw(one).polygon([self.reg.p(*self.at(*p)) for p in loop], fill=1)
            ink = ImageChops.logical_xor(ink, one)
        self.reg.img.paste(Image.new("RGBA", ink.size, fill + (255,)), (0, 0), ink)

    def moulded(self, words, size, at, font=SANS, depth=0.12):
        """Raised letters in the part's own colour: their shade below them, their light above."""
        x, y = at
        for dx, dy, tone in ((depth, -depth, shade(self.ground, -0.5)), (-depth, depth, shade(self.ground, 0.24)), (0.0, 0.0, shade(self.ground, -0.07))):
            self.reg.text(words, font, size, *self.at(x + dx, y + dy), tone)


# ---- The console ---------------------------------------------------------------------------------------------------------------

def front():
    v = View("front", C["strip"])
    for name in ("front", "ready", "mark", "access"):
        v.marking(name, C["ink"])
    return v


def door():
    v = View("door", C["door"])
    v.marking("panasonic", C["gold"], 0.438, (-1.0, 67.3))
    return v


def real():
    v = View("real", C["case"])
    v.marking("real_top", C["ink_top"])
    return v


def words(name, text, size, ground, at=(0.0, 0.0)):
    v = View(name, ground)
    v.moulded(text, size, at, depth=0.16)
    return v


def back():
    """The back, seen from behind (x runs the other way): the moulded notices, the vents and the sockets."""
    v = View("back", C["case"])
    dark, low, high = C["dark"], shade(C["case"], -0.4), shade(C["case"], 0.2)
    for x0, x1, y0, y1 in ((-83.0, 39.0, 55.6, 80.2), (-83.0, 38.6, 42.4, 53.0)):              # the two sunk notices
        v.block(x0, x1, y0, y1, shade(C["case"], -0.12))
        v.line([(x0, y0), (x1, y0)], high, 0.4)
        v.line([(x0, y0), (x0, y1), (x1, y1)], low, 0.4)
    v.marking("panasonic", low, 0.34, (-62.0, 75.4))
    for text, size, x, y in (("INTERACTIVE MULTIPLAYER", 3.0, -55.0, 70.6), ("MODEL NO. FZ-1", 3.0, -64.0, 67.4), ("POWER SOURCE: AC120V 60Hz 30W", 2.8, -48.0, 63.8),
                             ("MATSUSHITA ELECTRIC INDUSTRIAL CO.,LTD.", 2.4, -48.0, 60.2), ("MADE IN JAPAN", 2.2, 22.0, 60.2),
                             ("THIS PRODUCT CONTAINS A CLASS 1 CD-ROM DRIVE UNIT WHICH COMPLIES WITH DHHS RULES.", 2.0, -24.0, 49.0),
                             ("EXPANSION", 2.6, -71.0, 16.6), ("CH SELECT", 2.4, -40.0, 14.8), ("RF OUT", 2.6, -24.0, 16.6), ("S-VIDEO OUT", 2.6, 2.0, 16.6),
                             ("VIDEO OUT", 2.6, 22.0, 16.6), ("AUDIO OUT", 2.6, 44.5, 14.6)):
        v.moulded(text, size, (x, y))
    v.line([(-88.4, L.SEAM), (88.4, L.SEAM)], dark, 0.5)
    for x in (43.0, 49.2, 55.2, 65.2, 71.4, 77.4):                                             # the vents, each in three
        for y0, y1 in ((61.4, 66.0), (67.2, 71.6), (72.8, 77.4)):
            v.block(x - 1.4, x + 1.4, y0, y1, dark, r=0.7)
    v.block(-91.0, -49.6, 22.6, 30.4, dark)                                                    # the expansion bus
    v.block(-90.4, -50.2, 23.4, 25.4, (120, 122, 118))
    v.block(-45.0, -36.4, 26.0, 32.6, dark)
    for x, ring, core in ((-24.6, (120, 122, 126), (70, 60, 56)), (0.8, (96, 98, 102), (30, 30, 32)), (21.6, (150, 152, 156), (222, 196, 60)),
                          (36.8, (150, 152, 156), (150, 56, 44)), (52.2, (150, 152, 156), (226, 228, 230))):
        v.ring((x, 28.6), 6.8 if x != 0.8 else 7.4, dark)
        v.ring((x, 28.6), 4.4 if x != 0.8 else 5.4, ring)
        v.ring((x, 28.6), 3.3 if x != 0.8 else 4.6, core)
        v.ring((x, 28.6), 1.3, (24, 24, 26))
    v.block(60.0, 82.0, 13.0, 21.6, (206, 204, 194))                                           # its serial number's label, left without one
    v.ring((74.0, 48.4), 5.0, dark)                                                            # where the mains lead goes in
    return v


# ---- The controller ------------------------------------------------------------------------------------------------------------

def pad():
    v, p = View("pad", C["pad"]), L.PAD
    ink, low = (196, 198, 200), shade(C["pad"], -0.45)
    x, _, width = p["logo"]
    v.marking("panasonic", ink, width / 100, p["logo"][:2])
    v.marking("mark", ink, 0.93, (p["mark"][0] + 70.0 * 0.93, p["mark"][1] - 37.7 * 0.93))
    (sx, y), (px, _) = p["pills"]
    v.block(sx - 1.3, sx + 0.9, y + 3.6, y + 5.8, ink)
    v.poly([(px - 4.4, y + 3.4), (px - 4.4, y + 5.8), (px - 1.8, y + 4.6)], ink)
    v.line([(px - 1.2, y + 3.4), (px + 0.4, y + 5.8)], ink, 0.35)
    for bar in (1.2, 2.5):
        v.block(px + bar - 0.4, px + bar + 0.4, y + 3.4, y + 5.8, ink)
    w, h = p["pill"]
    for x, _ in p["pills"]:
        v.block(x - w / 2 - 0.9, x + w / 2 + 0.9, y - h / 2 - 0.9, y + h / 2 + 0.9, C["dark"], r=h / 2 + 0.8)
    for words_, size, at in (("X", 3.0, (sx, y - 5.6)), ("P", 3.0, (px, y - 5.6)), ("PHONES", 2.6, (-4.4, -22.0)), ("VOL", 2.6, (12.8, -22.0)),
                             ("L", 3.0, (-40.0, 33.0)), ("R", 3.0, (34.0, 36.0))):
        v.reg.text(words_, SANS, size, *v.at(*at), low)
    v.poly([(16.0, -23.0), (21.0, -23.0), (21.0, -20.8)], low)
    for (x, y), name in zip(p["abc"], "ABC"):
        v.ring((x, y), p["abc_r"] + 0.8, C["dark"])
        layer = Image.new("RGBA", (400, 400))
        big = Region((0, 0, 100, 100), 10.0, 10.0, (0, 0, 0, 0))
        big.text(name, "arialbd.ttf", 4.6, 5.0, 5.0, ink)
        layer = big.img.rotate(45, resample=Image.BICUBIC)
        size = (round(10.0 * v.reg.sx), round(10.0 * v.reg.sy))
        at = v.reg.p(*v.at(x - 7.4, y + 6.0))
        v.reg.img.alpha_composite(layer.resize(size, Image.LANCZOS), (round(at[0] - size[0] / 2), round(at[1] - size[1] / 2)))
    cx, cy, outer, inner = p["ring"]                                                           # the ring round the D-pad, its marks moulded in it
    v.ring((cx, cy), outer, C["ring"])
    mark = shade(C["ring"], 0.42)
    for a in (0, 90, 180, 270):
        x, y = cx + 17.4 * math.cos(math.radians(a)), cy + 17.4 * math.sin(math.radians(a))
        way = 1 if a in (0, 90) else -1
        for k in (-1.5, 0.5):
            v.poly([(x + way * k, y + 1.1), (x + way * k, y - 1.1), (x + way * (k + 1.7), y)], mark)
        if a in (0, 180):
            v.block(x + way * 2.3 - 0.2, x + way * 2.3 + 0.2, y - 1.1, y + 1.1, mark)
    return v


# ---- The CD -------------------------------------------------------------------------------------------------------------------------

def disc():
    """The CD's label: Odyssey, a made-up game, the 3DO logo under it."""
    r = L.DISC["r"]
    reg = Region((0, 0, L.DISC_ATLAS, L.DISC_ATLAS), 2 * r, 2 * r, rgb("#D2D4DA"))
    art = space((600, 600)).convert("RGB")
    ship(ImageDraw.Draw(art), 180, 330, 4.0, "#FFFFFF", "#FFB23C")
    x0, y0, x1, y1 = reg.box(2.0, 2.0, 2 * r - 2.0, 2 * r - 2.0)
    cut = Image.new("L", reg.img.size, 0)
    draw = ImageDraw.Draw(cut)
    draw.ellipse((x0, y0, x1, y1), fill=255)
    draw.ellipse(reg.box(r - 20.0, r - 20.0, r + 20.0, r + 20.0), fill=0)
    layer = reg.layer()
    layer.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    reg.img.paste(layer, (0, 0), cut)
    reg.circle(r, r, 20.0, (176, 180, 186), outline=(150, 150, 156), width=0.4)
    reg.text("ODYSSEY", "ariblk.ttf", 11.0, r, r - 36.0, (255, 214, 70))
    png = subprocess.run(["magick", "-background", "none", "-density", "400", os.path.join(HERE, "threedo_logo.svg"), "-resize", f"x{round(26 * reg.sy)}", "png:-"],
                         check=True, capture_output=True).stdout
    logo = Image.open(io.BytesIO(png)).convert("RGBA")
    px, py = reg.p(r + 36.0, r + 22.0)
    plate = Image.new("RGBA", (logo.width + 24, logo.height + 24), (226, 228, 232, 255))
    plate.alpha_composite(logo, (12, 12))
    reg.img.alpha_composite(plate, (round(px - plate.width / 2), round(py - plate.height / 2)))
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (front(), door(), real(), back(), words("power", "POWER", 3.6, C["bronze"]), words("open", "OPEN/CLOSE", 3.6, C["bronze"]),
                 words("word", "CONTROLLER", 2.7, C["case"], (58.0, 15.4)), pad()):
        view.reg.paste(image)
    tones = dict(C, under=shade(C["case"], -0.35), seam=C["dark"], taupe_low=shade(C["taupe"], -0.16), metal=(168, 170, 174), cable=(52, 53, 57),
                 plug=(64, 65, 69), tray=(58, 58, 62), silver=(196, 198, 204), name=shade(C["case"], -0.22))
    swatches(image, L.SWATCHES, tones)
    image.save(os.path.join(out, "threedo_print.png"), optimize=True)
    label = Image.new("RGB", (L.DISC_ATLAS, L.DISC_ATLAS))
    disc().paste(label)
    label.save(os.path.join(out, "threedo_disc.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
