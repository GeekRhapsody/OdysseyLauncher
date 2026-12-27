"""The PC Engine's printing, for the console theme's PC Engine model (tools/console-models/pc_engine.py).

Two images, their regions as pc_engine_layout.py places them, each in millimetres as the model's planar UVs map it.
pc_engine_print.png: the console from above (the PC Engine logo; what is moulded in the plastic, drawn as its edges catch the light:
NEC, HE System, the words sunk in their panels, the channel's ribs), its front (the two arrows down to POWER and the pad's
socket), the expansion port, the mains socket, the aerial's socket and switch, and swatches. pc_engine_parts.png: the pad's face
(pc_engine_pad_print.py), the HuCard's (its contacts, a made-up game's label, Odyssey) and swatches. The logo is Wikimedia Commons'
PC_engine_logo_red.svg (pc_engine_logo.svg, public domain as a text logo), NEC its lettering of the time (pc_engine_lettering.svg,
traced from a public domain photograph). Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/pc_engine_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_engine_layout as L  # noqa: E402
import pc_engine_pad_layout as P  # noqa: E402
import pc_engine_pad_print  # noqa: E402
from dreamcast_print import mask, stamp  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

CASE = rgb(L.COLOURS["case"])
DARK = rgb(L.COLOURS["dark"])
GREEN = rgb(L.COLOURS["green"])
RED = (228, 78, 54)
LOW, HIGH = shade(CASE, -0.42), shade(CASE, 0.5)            # a moulded edge turned from the light, and one that catches it
WORD = "arialbi.ttf"


class Face:
    """A region with y (or z) up it, in millimetres."""

    def __init__(self, rect, view):
        self.x0, self.x1, self.y0, self.y1 = view
        self.reg = Region(rect, self.x1 - self.x0, self.y1 - self.y0, CASE)

    def at(self, x, y):
        return x - self.x0, self.y1 - y

    def ink(self):
        ink = Image.new("L", self.reg.img.size, 0)
        return ink, ImageDraw.Draw(ink)

    def pixels(self, points):
        return [self.reg.p(*self.at(*p)) for p in points]

    def raise_(self, ink, step=0.2, sunk=False, dark=LOW, light=HIGH):
        """What ink covers, stood out of the plastic (or sunk in it): its edges away from the back dark, the others light."""
        px = max(1, round(step * self.reg.sx))
        back, front = (light, dark) if not sunk else (dark, light)
        base = self.reg.img.copy()
        for dy, tone in ((-px, back), (px, front)):
            moved = Image.new("L", ink.size, 0)
            moved.paste(ink, (0, dy))
            self.reg.img.paste(tone + (255,), (0, 0), moved.filter(ImageFilter.GaussianBlur(px * 0.45)))
        self.reg.img.paste(base, (0, 0), ink)

    def words(self, draw, text, size, at, turn=0, squeeze=1.0):
        """A word's ink about a point, turned by quarter turns."""
        font = ImageFont.truetype(FONTS + WORD, round(size * self.reg.sx))
        x0, y0, x1, y1 = font.getbbox(text)
        word = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(word).text((-x0, -y0), text, font=font, fill=255)
        word = word.resize((round(word.width * squeeze), word.height), Image.LANCZOS).rotate(turn, expand=True)
        x, y = self.reg.p(*self.at(*at))
        draw.bitmap((round(x - word.width / 2), round(y - word.height / 2)), word, fill=255)


def panel(face, points, step=0.32):
    """A panel sunk a little into the plastic."""
    ink, draw = face.ink()
    draw.polygon(face.pixels(points), fill=255)
    face.raise_(ink, step, sunk=True, dark=shade(CASE, -0.46))


def arch(x, r, y):
    """A half round top about x, y its height, anticlockwise from its right."""
    return [(x + r * math.cos(math.radians(a)), y - r + r * math.sin(math.radians(a))) for a in range(0, 181, 15)]


def corner_panel(side):
    """AC ADAPTER's and ANT SWITCH's: a strip in over the deck's edge, and down beside the word, its foot round."""
    foot = [(-49.1 + 2.9 * math.cos(math.radians(a)), 70.0 + 2.9 * math.sin(math.radians(a))) for a in range(-180, 1, 15)]
    turn = [(-48.7 + 2.5 * math.cos(math.radians(a)), 93.5 + 2.5 * math.sin(math.radians(a))) for a in range(0, 91, 15)]
    return [(-side * x, y) for x, y in [(-66.0, 90.0), (-52.0, 90.0)] + foot + turn + [(-66.0, 96.0)]]


def top():
    f = Face(L.REGIONS["top"], L.TOP_VIEW)
    for side, word, turn in ((-1, "AC ADAPTER", -90), (1, "ANT SWITCH", 90)):
        panel(f, corner_panel(side))
        ink, draw = f.ink()
        f.words(draw, word, 3.5, (side * 49.2, 81.0), turn, 1.02)
        f.raise_(ink)
    panel(f, [(-46.5, 1.0), (-46.5, 2.6), (-42.2, 2.6), (-42.2, 11.5), (-46.4, 11.5)] + arch(-49.2, 2.8, 15.8) + [(-52.0, 11.5), (-56.4, 11.5), (-56.4, 2.6),
              (-51.9, 2.6), (-51.9, 1.0)])
    panel(f, [(51.9, 1.0)] + arch(49.0, 2.9, 15.3) + [(46.1, 1.0)])
    ink, draw = f.ink()
    f.words(draw, "POWER", 3.6, (-49.2, 9.1), -90)
    f.words(draw, "OFF", 3.1, (-54.2, 7.0), -90)
    f.words(draw, "ON", 3.1, (-44.4, 7.0), -90)
    f.words(draw, "PAD", 3.5, (49.1, 7.8), 90)
    f.words(draw, "CH", 2.6, (64.6, 70.6), 90)
    nec = mask("pc_engine_lettering.svg", round(4.1 * f.reg.sy))
    x, y = f.reg.p(*f.at(-51.9, 119.4))
    draw.bitmap((round(x - nec.width / 2), round(y - nec.height / 2)), nec, fill=255)
    for a, b, c, d in pc_engine_pad_print.HE:
        draw.rectangle(f.reg.box(*f.at(47.8 + a * 0.98, 43.8 + d * 0.8), *f.at(47.8 + b * 0.98, 43.8 + c * 0.8)), fill=255)
    f.words(draw, "system", 2.0, (48.4, 41.6), 0, 1.35)
    f.raise_(ink)
    ink, draw = f.ink()
    for k in range(-5, 6):                                   # the channel's ribs, and the arrow the card goes by
        draw.rectangle(f.reg.box(*f.at(5.0 * k - 0.35, 54.0), *f.at(5.0 * k + 0.35, 20.8 if abs(k) > 3 else 33.8)), fill=255)
    for side in (-1, 1):
        draw.line(f.pixels([(0.0, 51.4), (side * 3.2, 48.2)]), fill=255, width=round(0.6 * f.reg.sx))
    f.raise_(ink, 0.16, light=shade(CASE, 0.2), dark=shade(CASE, -0.14))
    for x0, x1, y0, y1 in ((62.6, 70.0, 66.0, 66.3), (62.6, 70.0, 75.8, 76.1)):          # the aerial switch's panel on the ledge
        f.reg.rect_(*f.at(x0, y1), *f.at(x1, y0), LOW)
    logo = mask("pc_engine_logo.svg", 700)
    stamp(f.reg, logo, *f.at(*L.LOGO["at"]), L.LOGO["size"][1], RED)
    return f.reg


def front():
    """The front over the seam: the panels' arrows down to POWER and the pad's socket."""
    f = Face(L.REGIONS["front"], L.FRONT_VIEW)
    for x in (-49.2, 49.0):
        panel(f, [(x + 2.9, 41.0), (x - 2.9, 41.0), (x - 2.9, 26.6), (x, 23.9), (x + 2.9, 26.6)], 0.24)
    return f.reg


def back():
    """In the expansion port: two rows of pins, the board's edge under them."""
    e = L.EXPANSION
    f = Face(L.REGIONS["back"], (-e["x"], e["x"], *e["z"]))
    f.reg.rect_(0.0, 0.0, 2 * e["x"], 40.0, (20, 20, 22))
    for z in (18.6, 16.4):
        for k in range(23):
            x = -30.5 + 2.77 * k
            f.reg.line([f.at(x, z), f.at(x + 0.5, z - 1.4)], (112, 104, 84), 0.4)
    for x0, x1 in ((-33.0, -3.5), (3.5, 33.0)):
        f.reg.rect_(*f.at(x0, 12.0), *f.at(x1, 11.3), (92, 94, 98))
    f.reg.rect_(*f.at(-34.0, 10.6), *f.at(34.0, 9.6), (74, 56, 38))
    f.reg.rect_(*f.at(-36.6, 8.6), *f.at(36.6, 6.0), shade(CASE, -0.45))
    return f.reg


def jack():
    (y0, y1), (z0, z1) = L.JACK["y"], L.JACK["z"]
    f = Face(L.REGIONS["jack"], (y0, y1, z0, z1))
    f.reg.rect_(0.0, 0.0, 40.0, 40.0, (34, 34, 36))
    f.reg.rect_(0.8, 1.2, y1 - y0 - 0.8, 2.4, (54, 54, 58))
    f.reg.circle(*f.at((y0 + y1) / 2, 15.0), 3.5, (8, 8, 9), outline=(58, 58, 62), width=0.3)
    f.reg.circle(*f.at((y0 + y1) / 2, 15.0), 1.0, (120, 112, 92))
    return f.reg


def rf():
    """The aerial's socket's hollow, and the channel switch's slot beside it."""
    r, (a, b, c, d) = L.RF, L.RF["switch"]
    f = Face(L.REGIONS["rf"], (70.0, 102.0, 4.0, 29.6))
    f.reg.circle(*f.at(r["y"], r["z"]), r["r"][1], shade(CASE, -0.2))
    f.reg.circle(*f.at(r["y"], r["z"]), r["r"][0], (24, 24, 26))
    f.reg.rect_(*f.at(a, d), *f.at(b, c), (40, 40, 42), r=0.4)
    f.reg.rect_(*f.at(a + 0.8, d - 0.4), *f.at(a + 5.0, c), (150, 150, 148))
    for y in (a + 1.6, b - 2.4, b - 1.0):
        f.reg.rect_(*f.at(y - 0.3, 20.4), *f.at(y + 0.3, 17.2), LOW)
    return f.reg


def card():
    """The HuCard's face, its contacts' end up: the board's window with its contacts, the label, the foot."""
    w, length = L.CARD["size"]
    white = (232, 231, 227)
    reg = Region(L.PARTS["card"], w, length, white)
    reg.rect_(1.2, 2.0, w - 1.2, 28.4, (22, 22, 24), r=1.6)
    for k in range(38):
        x = 3.1 + k * (w - 6.2) / 38 + (0.5 if k > 18 else 0.0)
        reg.rect_(x, 2.4, x + 0.75, 6.2, (186, 146, 78))
    x0, x1, y0, y1 = 1.6, w - 1.6, 30.6, length - 7.4
    art = space((512, 460))
    ship(ImageDraw.Draw(art), 175, 262, 3.0, "#FFFFFF", "#FFB23C")
    a, b, c, d = reg.box(x0, y0, x1, y1 - 3.4)
    reg.img.paste(art.convert("RGB").resize((round(c - a), round(d - b)), Image.LANCZOS), (round(a), round(b)))
    reg.text("ODYSSEY", "ariblk.ttf", 9.0, w / 2 + 0.4, 38.4, (120, 26, 30))
    reg.text("ODYSSEY", "ariblk.ttf", 9.0, w / 2, 37.8, (255, 214, 70))
    reg.rect_(x0, y1 - 3.6, x1, y1, (204, 36, 40))
    reg.text("HuCARD", WORD, 3.2, x1 - 1.2, y1 - 1.75, (255, 255, 255), anchor="rm")
    for k in range(3):                                       # the grip moulded in its foot
        reg.line([(w / 2 - 6.0, length - 4.6 + 1.2 * k), (w / 2 + 6.0, length - 4.6 + 1.2 * k)], shade(white, -0.12), 0.4)
    return reg


def swatches(image, places, tones):
    d = ImageDraw.Draw(image)
    for name, (x, y) in places.items():
        d.rectangle([x - 16, y - 16, x + 15, y + 15], fill=tones[name])


def main(out):
    os.makedirs(out, exist_ok=True)
    pad = {k: rgb(v) for k, v in P.COLOURS.items()}
    sheets = dict(
        pc_engine_print=([top(), front(), back(), jack(), rf()], L.SWATCHES,
                         dict(case=CASE, groove=shade(CASE, -0.62), slot=shade(CASE, -0.2), dark=DARK, green=GREEN, green_deep=shade(GREEN, -0.15),
                              inside=(10, 10, 11), metal=(150, 148, 142), pin=(70, 52, 44), under=shade(CASE, -0.1))),
        pc_engine_parts=([pc_engine_pad_print.face(L.PARTS["pad"]), card()], L.PART_SWATCHES,
                         dict(shell=pad["shell"], hem=pad["hem"], well=pad["well"], button=pad["button"], cross=pad["cross"], dimple=shade(pad["cross"], -0.22),
                              pill=pad["pill"], cable=pad["cable"], plug=(27, 27, 29), card=(232, 231, 227), metal=(150, 148, 142))))
    for name, (regions, places, tones) in sheets.items():
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), tones[next(iter(places))])
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        path = os.path.join(out, name + ".png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
