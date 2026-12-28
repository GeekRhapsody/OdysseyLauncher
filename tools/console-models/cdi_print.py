"""The Philips CD-i 220's printing, for the console theme's CD-i model (tools/console-models/cdi.py).

Draws one texture, cdi_print.png, its regions as cdi_layout.py places them, each in millimetres as the model maps it: the front (the door's
seven dots, the Compact Disc's mark, PHILIPS, the keys' openings and names, the display's dark window), what lights in the display (dashes; CD-I;
COMPACT DISC INTERACTIVE; the play mark), the plate of sockets behind the flap, the vents, the back, the gamepad's face, the CD's
label (a made-up game, Odyssey) and the swatches plain parts take their colour from.

The markings are the real ones: cdi_lettering.svg, traced from public domain photographs of the player; the CD-i logo is cdi_logo.svg
(Wikimedia Commons' Philips CD-i logo.svg, public domain as a text logo) and the disc's mark compact_disc_logo.svg. The back's smallest words
and its serial number's labels are left out or plain. Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/cdi_print.py <out folder>
"""

import io
import math
import os
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdi_layout as L  # noqa: E402
from cd32_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
INK = {name: rgb(colour) for name, colour in L.INKS.items()}
SANS, BOLD = "arial.ttf", "arialbd.ttf"


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.name, (self.x0, self.x1, self.y0, self.y1) = name, L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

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

    def text(self, words, size, at, fill, font=SANS):
        self.reg.text(words, font, size, *self.at(*at), fill)

    def marking(self, name, fill, by=(0.0, 0.0)):
        """One of the traced words: a letter's counter takes away from it."""
        ink = Image.new("1", self.reg.img.size)
        for loop in L.outlines(name, 1.0, by):
            one = Image.new("1", ink.size)
            ImageDraw.Draw(one).polygon([self.reg.p(*self.at(*p)) for p in loop], fill=1)
            ink = ImageChops.logical_xor(ink, one)
        self.reg.img.paste(Image.new("RGBA", ink.size, fill + (255,)), (0, 0), ink)

    def artwork(self, file, x0, x1, middle, fill, edge=0.0):
        """An SVG's shape in one colour, from x0 to x1 about a height; edge: only its outline, that wide."""
        width = round((x1 - x0) * self.reg.sx)
        png = subprocess.run(["magick", "-background", "none", "-density", "900", os.path.join(HERE, file), "-resize", f"{width}x", "png:-"], check=True, capture_output=True).stdout
        mask = Image.open(io.BytesIO(png)).convert("RGBA").getchannel("A")
        if edge:
            pad = Image.new("L", (mask.width + 16, mask.height + 16))
            pad.paste(mask, (8, 8))
            size = max(3, round(edge * self.reg.sx) | 1)
            mask = ImageChops.subtract(pad.filter(ImageFilter.MaxFilter(size)), pad.filter(ImageFilter.MinFilter(3)))
        x, y = self.reg.p(*self.at((x0 + x1) / 2, middle))
        self.reg.img.paste(Image.new("RGBA", mask.size, fill + (255,)), (round(x - mask.width / 2), round(y - mask.height / 2)), mask)


# ---- The front -------------------------------------------------------------------------------------------------------------------

def glass(v):
    """The display's window: smoked, the tube behind it a shade redder."""
    x0, x1, _, _ = (*L.PARTS["window"], 0, 0)
    v.block(x0, x1, *L.GLASS["z"], C["glass"])
    v.block(60.0, 149.0, 54.0, 77.0, (48, 36, 43), r=1.0)
    v.block(63.0, 146.0, 56.0, 75.0, (53, 38, 47), r=1.0)


def disc_mark(v):
    """COMPACT disc, Interactive in the bar under it, on the door."""
    x0, x1, z0, z1 = -187.0, -174.6, 37.2, 46.8
    v.artwork("compact_disc_logo.svg", x0, x1, 43.6, INK["faint"])
    v.block(x0, x1, z0, z0 + 2.7, INK["faint"])
    v.text("Interactive", 2.5, ((x0 + x1) / 2, z0 + 1.4), C["front"])


def front():
    v = View("front", C["front"])
    low = shade(C["front"], -0.55)
    for k in range(7):                                      # the dots along the door's top, raised
        x = -195.0 + 4.98 * k
        v.ring((x + 0.15, 74.1), 0.85, low)
        v.ring((x - 0.1, 74.5), 0.75, shade(C["front"], 0.35))
    disc_mark(v)
    for d, fill in ((0.75, shade(C["front"], -0.72)), (0.4, shade(C["front"], -0.72))):       # the raised letters' own shadow
        for dx, dy in ((d, -d), (-d, -d), (d, d), (-d, d), (0.0, d), (d, 0.0), (0.0, -d)):
            v.marking("philips", fill, (dx, dy))
    v.marking("philips", INK["white"])
    glass(v)
    for name in ("previous", "play", "next", "open", "on_off", "pause", "stop"):
        v.marking(name, INK["grey"])
    v.marking("model", INK["faint"])
    v.marking("pull", INK["grey"])
    for x0, x1, z0, z1 in L.KEYS.values():
        v.block(x0 - 0.35, x1 + 0.35, z0 - 0.35, z1 + 0.35, C["gap"], r=(z1 - z0) / 2 + 0.3)
    v.block(L.PARTS["window"][0], L.PARTS["window"][1], 42.4, 43.5, C["gap"])
    for z0, z1, k in ((29.8, 31.6, -0.12), (28.3, 29.8, -0.42), (27.5, 28.3, 0.08)):           # the groove along its foot
        v.block(-210.0, 210.0, z0, z1, shade(C["front"], k))
    v.block(-210.0, 210.0, 87.4, 89.0, shade(C["front"], -0.3))                                 # under the strip along its top
    # The lines between its parts, over the rest.
    for x in (L.PARTS["door"][1], *L.PARTS["window"]):
        v.block(x - L.GROOVE, x + L.GROOVE, 15.0, 89.0, shade(C["front"], -0.55))
    return v


# ---- The display -----------------------------------------------------------------------------------------------------------------
DOTS = {"C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"), "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
        "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"), "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110")}


def characters(v, words, first):
    """Characters of five by seven dots, leaning as the tube's do; first: the place of the first of the tube's seven."""
    (w, h), foot, ink = L.VFD["size"], L.VFD["foot"], C["lit"]
    dx, dz = w / 5, h / 7
    for k, letter in enumerate(words):
        x0 = L.VFD["base"] + L.VFD["pitch"] * (first + k) - w / 2
        for row, line in enumerate(DOTS[letter]):
            z = foot + h - dz * (row + 1)
            lean = lambda up: (up - foot) * L.VFD["slant"] - h * L.VFD["slant"] / 2  # noqa: E731
            for column, on in enumerate(line):
                if on == "1":
                    x = x0 + dx * column
                    v.poly([(x + 0.06 + lean(z), z + 0.05), (x + dx - 0.06 + lean(z), z + 0.05), (x + dx - 0.06 + lean(z + dz), z + dz - 0.05), (x + 0.06 + lean(z + dz), z + dz - 0.05)], ink)


def glow(v):
    """A little of the light round what's lit."""
    soft = v.reg.img.filter(ImageFilter.GaussianBlur(5))
    v.reg.img = ImageChops.lighter(v.reg.img, soft)
    v.reg.draw = ImageDraw.Draw(v.reg.img)
    return v


def dashes():
    v = View("dashes", C["glass"])
    glass(v)
    characters(v, "-----", 2)
    return glow(v)


def name():
    v = View("name", C["glass"])
    glass(v)
    characters(v, "CD-I", 2)
    return glow(v)


def mark():
    v = View("mark", C["glass"])
    glass(v)
    x, z, ink = L.VFD["disc"], L.VFD["foot"] + 3.1, C["lit"]
    v.text("COMPACT", 2.3, (x + 0.8, z + 6.0), ink, BOLD)
    v.text("DISC", 2.3, (x + 0.4, z + 3.6), ink, BOLD)
    v.block(x - 6.8, x + 6.8, z - 0.6, z + 2.2, ink)
    v.block(x - 6.4, x + 6.4, z - 0.25, z + 1.85, C["glass"])
    v.text("INTERACTIVE", 1.9, (x, z + 0.8), ink, BOLD)
    return glow(v)


def play():
    v = View("play", C["glass"])
    glass(v)
    x, z = L.VFD["play"], L.VFD["foot"] + 3.1
    v.poly([(x - 1.6, z + 2.4), (x - 1.6, z - 2.4), (x + 2.2, z)], C["lit"])
    return glow(v)


# ---- Behind the flap, the vents, the back -------------------------------------------------------------------------------------------

def ports():
    v = View("ports", C["ports"])
    p = L.PORTS
    v.marking("phones", INK["grey"])
    v.marking("volume", INK["grey"])
    v.text("INPUT 1", 2.7, (41.8, 29.4), INK["grey"], SANS)
    x, z, r = p["input"]
    v.ring((x, z), r, C["gap"])
    v.ring((x, z), r - 1.2, (52, 53, 55))
    v.ring((x, z), r - 1.8, C["inside"])
    x, z, r = p["phones"]
    v.ring((x, z), r, C["gap"])
    v.ring((x, z), r - 0.8, (66, 67, 70))
    v.ring((x, z), r - 1.6, C["inside"])
    x, z, r = p["volume"]
    v.ring((x, z), r + 0.8, C["inside"])
    v.block(20.0, 166.0, 14.0, 16.2, C["gap"])
    return v


def vents():
    v = View("vents", C["cover"])
    (y0, y1), n, w = L.VENTS["y"], L.VENTS["count"], L.VENTS["width"]
    for x0, x1 in L.VENTS["columns"]:
        for k in range(n):
            y = y0 + (y1 - y0) * k / (n - 1)
            v.block(x0 - 0.1, x1 + 0.1, y - w / 2 - 0.3, y + w / 2 + 0.1, shade(C["cover"], 0.12), r=1.0)
            v.block(x0, x1, y - w / 2, y + w / 2, C["gap"], r=1.0)
    return v


def back():
    """The back, as it's looked at (x runs the other way): the American model's sockets and labels, without the small print."""
    v = View("back", C["back"])
    steel, dark = C["cover"], C["gap"]
    for x0, x1, y0, y1 in ((-210.0, -201.5, 1.0, 91.0), (201.5, 210.0, 1.0, 91.0), (-210.0, 210.0, 82.0, 91.0)):        # the cover's folded edge
        v.block(x0, x1, y0, y1, steel)
    for x in (-1, 1):
        v.line([(x * 210.0, 90.5), (x * 201.5, 82.0)], dark, 0.7)
    v.line([(-201.5, 1.0), (-201.5, 82.0), (201.5, 82.0), (201.5, 1.0)], dark, 0.6)
    v.marking("class1", INK["faint"])
    v.block(-104.0, 45.0, 30.0, 79.6, INK["pink"], r=1.0)                                      # the label over the Digital Video slot
    v.poly([(-46.0, 30.4), (-41.0, 25.6), (-34.0, 25.6), (-29.0, 30.4)], INK["pink"])
    v.marking("extension", INK["label"])
    for x, y in ((-99.0, 65.0), (39.5, 65.0)):
        v.ring((x, y), 2.7, dark)
        v.block(x - 1.4, x + 1.4, y + 6.4, y + 12.0, dark, r=0.8)
    for x, y in ((-103.0, 54.0), (43.0, 54.0)):
        v.ring((x, y), 2.4, C["steel"])
    for x, y in ((-131.0, 85.0), (-1.0, 85.4), (130.0, 85.4), (-174.6, 6.4), (32.6, 6.0), (173.4, 5.4), (-160.0, 45.0), (91.0, 35.0), (147.0, 34.6)):     # screws
        v.ring((x, y), 2.4, (52, 53, 56))
        v.ring((x, y), 1.1, dark)
    v.marking("mains", INK["faint"])
    v.block(-170.4, -146.6, 25.0, 40.0, dark, r=0.6)
    v.poly([(-166.6, 27.4), (-149.0, 27.4), (-149.0, 33.6), (-152.4, 37.4), (-166.6, 37.4)], (62, 63, 66))
    v.poly([(-165.4, 28.4), (-150.2, 28.4), (-150.2, 33.2), (-153.0, 36.2), (-165.4, 36.2)], C["inside"])
    for x in (-161.6, -154.4):
        v.block(x - 1.2, x + 1.2, 31.4, 33.6, C["silver"])
    for word in ("input2", "channel", "from_ant", "to_tv"):
        v.marking(word, INK["faint"])
    for words, at in (("(CD/DA ONLY)", (-55.0, 8.4)), ("DIG.OUT", (-55.0, 5.2)), ("R", (-34.6, 8.4)), ("L", (-19.0, 8.4)), ("AUDIO", (-27.0, 5.2)), ("(CVBS)", (-6.0, 8.4)),
                      ("VIDEO OUT", (-6.0, 5.2)), ("Y/C(S-VIDEO)", (13.0, 8.4)), ("OUT", (13.0, 5.2))):
        v.text(words, 2.5, at, INK["faint"])
    for x, inner in ((-74.6, 1), (13.0, 0)):                                                    # INPUT 2, Y/C
        v.ring((x, 17.4), 5.8, (58, 59, 62))
        v.ring((x, 17.4), 4.7, C["inside"])
        for dx in ((-2.0, 0.0, 2.0) if inner else (-1.8, 1.8)):
            for dy in (-1.6, 1.4):
                v.ring((x + dx, 17.4 + dy), 0.55, (120, 120, 118))
    for x in (-52.0, -34.6, -19.6, -5.6):
        v.ring((x, 18.0), 6.4, C["metal"])
        v.ring((x, 18.0), 5.2, dark)
    v.block(53.0, 104.0, 57.0, 75.6, INK["faint"])                                               # CAUTION
    v.block(65.0, 92.0, 64.0, 73.0, C["back"])
    v.text("CAUTION", 3.6, (78.4, 70.6), INK["faint"], BOLD)
    v.block(65.6, 91.4, 64.4, 68.4, INK["faint"])
    v.text("RISK OF ELECTRIC SHOCK", 1.9, (78.4, 67.4), C["back"], BOLD)
    v.text("DO NOT OPEN", 1.9, (78.4, 65.4), C["back"], BOLD)
    for x, mark in ((59.4, "bolt"), (97.6, "stop")):
        v.poly([(x - 5.0, 64.0), (x + 5.0, 64.0), (x, 73.6)], C["back"])
        v.poly([(x - 3.8, 64.7), (x + 3.8, 64.7), (x, 72.0)], INK["faint"])
        if mark == "bolt":
            v.line([(x + 0.4, 70.4), (x - 0.7, 68.0), (x + 0.6, 67.6), (x - 0.2, 65.4)], C["back"], 0.5)
        else:
            v.line([(x, 70.2), (x, 67.2)], C["back"], 0.8)
            v.ring((x, 65.8), 0.5, C["back"])
    v.block(54.0, 103.0, 58.0, 62.6, C["back"])
    v.block(63.0, 102.4, 58.6, 62.0, INK["faint"])
    v.text("AVIS", 2.8, (58.6, 60.3), INK["faint"], BOLD)
    v.text("RISQUE DE CHOC ELECTRIQUE / NE PAS OUVRIR", 1.6, (82.6, 60.3), C["back"], BOLD)
    v.block(100.4, 105.0, 46.4, 52.6, C["inside"])
    v.block(101.6, 103.8, 47.0, 49.6, (96, 97, 100))
    for y in (47.6, 19.6):                                                                       # the aerial's
        v.ring((125.6, y), 6.6, (70, 71, 74))
    v.line([(128.0, 29.0), (128.0, 40.0)], INK["faint"], 0.35)
    v.block(150.0, 193.0, 6.6, 70.0, (214, 215, 212), r=1.6)                                    # its two paper labels, left plain
    v.block(91.0, 121.0, 4.6, 16.0, (200, 202, 198), r=0.6)
    v.block(91.0, 94.4, 4.6, 16.0, (128, 170, 110))
    return v


# ---- The gamepad ------------------------------------------------------------------------------------------------------------------

def pad():
    s = L.PAD_SCALE
    v, base = View("pad", C["pad"]), C["pad"]
    low, high = shade(base, -0.42), shade(base, 0.26)
    v.artwork("cdi_logo.svg", -14.4 * s, 14.4 * s, 21.2 * s, low, edge=0.5)
    cx = -L.PAD_MIDDLE * s
    r = L.RING
    v.ring((cx, 0.0), (r["r"] + 0.35) * s, shade(base, -0.62))
    v.ring((cx, 0.0), (r["r"] - 0.2) * s, C["pad_ring"])
    v.ring((cx, 0.0), r["slope"] * s, shade(C["pad_ring"], -0.12))
    v.ring((cx, 0.0), (r["disc"] + 0.3) * s, C["gap"])
    mark = shade(C["pad_ring"], 0.42)
    for a in range(0, 360, 90):                             # the ring's marks: an arrow each way, a dot between
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        t = lambda along, across, x=x, y=y: (cx + (x * along - y * across) * s, (y * along + x * across) * s)  # noqa: E731
        v.poly([t(17.8, 1.1), t(17.8, -1.1), t(20.2, 0.0)], mark)
        v.ring((cx + 19.3 * math.cos(math.radians(a + 45)) * s, 19.3 * math.sin(math.radians(a + 45)) * s), 0.62 * s, mark)
    (ax, ay), _, (bx, by) = L.BUTTONS["at"]
    way = math.atan2(by - ay, bx - ax)
    for grow, fill in ((0.35, shade(base, -0.62)), (-0.15, C["pad_seat"])):
        w, points = (L.BUTTONS["slot"] + grow), []
        for (x, y), a0 in (((bx, by), way - math.pi / 2), ((ax, ay), way + math.pi / 2)):
            points += [((x + w * math.cos(a0 + math.pi * k / 18)) * s, (y + w * math.sin(a0 + math.pi * k / 18)) * s) for k in range(19)]
        v.poly(points, fill)
    for x, y in L.BUTTONS["at"]:
        v.ring((x * s, y * s), (L.BUTTONS["r"] + 0.5) * s, C["gap"])
    for x, y in ((13.8, -0.8), (26.2, 7.4), (28.2, 8.6), (37.8, 14.8), (41.6, 17.2), (43.4, 18.2)):       # one dot, two, and three: its buttons' numbers
        v.ring((x * s, y * s), 0.7 * s, low)
        v.ring((x * s - 0.1, y * s + 0.1), 0.5 * s, high)
    v.text("SPEED", 3.1 * s, (38.4 * s, -24.6 * s), low, BOLD)
    for k, words in enumerate(("N", "I", "II")):
        v.text(words, 2.6 * s, ((33.6 + 2.1 * k) * s, (-32.6 - 0.8 * k) * s), low, BOLD)
        v.line([((32.8 + 2.0 * k) * s, (-34.8 - 0.8 * k) * s), ((31.6 + 2.0 * k) * s, (-38.0 - 0.8 * k) * s)], low, 0.45)
    return v


# ---- The CD -----------------------------------------------------------------------------------------------------------------------

def disc():
    """The CD's label: Odyssey, a made-up game, with the CD-i logo."""
    v = View("disc", rgb("#D2D4DA"))
    img = v.reg.img
    art = space((560, 560)).convert("RGB")
    ship(ImageDraw.Draw(art), 175, 300, 3.8, "#FFFFFF", "#FFB23C")
    cut = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(cut)
    for r, fill in ((58.0, 255), (20.0, 0)):
        draw.ellipse([*v.reg.p(*v.at(-r, r)), *v.reg.p(*v.at(r, -r))], fill=fill)
    img.paste(art.resize(img.size, Image.LANCZOS), (0, 0), cut)
    v.ring((0.0, 0.0), 20.0, (176, 180, 186))
    v.reg.text("ODYSSEY", "ariblk.ttf", 11.0, 60.0, 24.0, (255, 214, 70))
    v.artwork("cdi_logo.svg", -21.0, 21.0, -38.0, (240, 242, 246))
    return v


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["cover"])
    for view in (front(), back(), vents(), pad(), disc(), ports(), dashes(), name(), mark(), play()):
        view.reg.paste(image)
        margin(image, L.REGIONS[view.name], L.MARGIN)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "cdi_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
