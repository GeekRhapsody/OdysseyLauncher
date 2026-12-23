"""The later Mega-CD sets' printing, for the console theme's models (mega_cd.py): one print and one disc label a region.
mega_cd_layout.py and mega_drive2_layout.py have the measurements and where each part is in the print.

Writes into a folder:
- <kind>_print.png (megacd, segacd, megacdjp): the lettering on the console and on the lid, SEGA's badge, the moulded words, the
  sockets front and back, the notice under the lid, and swatches. Where the lettering lies on black plastic, its ground is that
  plastic with the light in it, worked out from the surface it lies on as the vertex colours' is (mega_drive_layout.sheen), so no
  edge shows round it.
- megacd_disc.png, segacd_disc.png: the disc's label, a made-up game, Odyssey.

The lettering is the units' own, redrawn (mega_cd_lettering.svg), with SEGA's mark (sega_logo.svg) and the Sega CD's
(sega_cd_logo.svg, Wikimedia Commons, public domain). Run it with the system Python (Pillow) and ImageMagick:

    python tools/console-models/mega_cd_print.py <out folder>
"""

import os
import re
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mega_cd_layout as L  # noqa: E402
import mega_drive2_layout as MD  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from mega_drive_print import caps, light, linear, rgb, slopes, socket, swatches  # noqa: E402
from psp_print import ship, space  # noqa: E402
from sega32x_print import sega_mark  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

WHITE, SILVER, GREY = (236, 236, 232), (206, 208, 210), (188, 190, 191)
FINE = 4                                     # pixels a millimetre when working out the light


class Ground(Region):
    """A region of a surface, seen from above: view, its left, right, front and back; height(x, y); relief, a mask drawn on it that
    stands `up` millimetres out of it (or, below 0, into it)."""

    def __init__(self, name, view, height, tone="body", relief=None, up=0.0):
        self.view = view
        x0, x1, y0, y1 = view
        super().__init__(L.REGIONS[name], x1 - x0, y1 - y0, (0, 0, 0))
        w, h = self.img.size
        n = (max(8, round((x1 - x0) * FINE)), max(8, round((y1 - y0) * FINE)))
        xs = x0 + (np.arange(n[0]) + 0.5) * (x1 - x0) / n[0]
        ys = y1 - (np.arange(n[1]) + 0.5) * (y1 - y0) / n[1]
        z = np.array([[height(x, y) for x in xs] for y in ys])
        normals = slopes(z, (x1 - x0) / n[0])
        if relief is not None:
            normals = np.stack([np.asarray(Image.fromarray(normals[..., k].astype("f4")).resize((w, h), Image.BICUBIC)) for k in range(3)], -1)
            step = (x1 - x0) / w
            raised = np.asarray(relief(self).filter(ImageFilter.GaussianBlur(0.16 / step))).astype(float) / 255 * up
            normals = normals + slopes(raised, step) - np.array([0.0, 0.0, 1.0])
        share = light(normals, tone, L.YAW, L.PITCH, L.LAMPS)
        colour = np.array([linear(c) for c in rgb(L.COLOURS[tone])])
        value = np.clip(share, 0.0, 1.0)[..., None] * colour
        grey = np.where(value <= 0.0031308, value * 12.92, 1.055 * np.maximum(value, 1e-6) ** (1 / 2.4) - 0.055)
        self.img = Image.fromarray(np.uint8(np.clip(grey * 255, 0, 255) + 0.5)).resize((w, h), Image.BICUBIC).convert("RGBA")
        self.draw = ImageDraw.Draw(self.img)

    def at(self, x, y):
        return x - self.view[0], self.view[3] - y

    def ink(self, coverage, colour):
        self.img.paste(Image.new("RGBA", self.img.size, colour + (255,)), (0, 0), coverage)

    def loops(self, name):
        """A word of the lettering as a mask: its loops cut each other."""
        out = Image.new("1", self.img.size, 0)
        for loop in lettering(name):
            one = Image.new("1", self.img.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*self.at(x, y)) for x, y in loop], fill=1)
            out = ImageChops.logical_xor(out, one)
        return out.convert("L")

    def words(self, name, colour):
        self.ink(self.loops(name), colour)

    def mark(self, view, colour, coverage=None):
        """SEGA's mark (or another) filling a view."""
        x0, x1, y0, y1 = view
        word = coverage or sega_mark()
        (a, b), (c, d) = self.p(*self.at(x0, y1)), self.p(*self.at(x1, y0))
        word = word.resize((round(c - a), round(d - b)), Image.LANCZOS)
        self.img.paste(Image.new("RGBA", word.size, colour + (255,)), (round(a), round(b)), word)


def lettering(name):
    with open(os.path.join(HERE, "mega_cd_lettering.svg"), encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in loop.split())]
            for loop in path.replace("M", "").split("z") if loop.strip()]


# ---- The console -------------------------------------------------------------------------------------------------------

def words(kind):
    """What is printed across the face: Europe's 16-BIT and MEGA DRIVE II; Japan's, with its switches' legends."""
    if kind == "megacd":
        reg = Ground("words_eu", MD.WORDS["eu"], MD.nose_z)
        reg.words("16-bit-ii", WHITE)
        reg.words("mega-drive-ii", WHITE)
        return reg
    reg = Ground("words", MD.WORDS["jp"], MD.nose_z)
    reg.words("mega-drive-2", GREY)
    reg.words("16bit", GREY)
    for s, x in (("ON", -54.3), ("POWER", -38.9), ("OFF", -23.7)):
        caps(reg, s, 2.0, *reg.at(x, -82.2), GREY, stretch=1.2)
    for x in (-54.2, -23.9):
        (a, b), (c, d) = reg.at(x - 4.9, -80.3), reg.at(x + 4.9, -84.1)
        reg.rect_(a, b, c, d, None, r=1.85, outline=GREY + (255,), width=0.26)
    caps(reg, "RESET", 2.0, *reg.at(43.9, -81.8), SILVER, stretch=1.2)
    return reg


def badge(kind):
    reg = Ground("sega", MD.LOGOS["sega"], lambda x, y: MD.face_z(x, y), "gloss")
    reg.mark((-12.4, 12.4, -46.8, -39.3), GREY if kind == "megacdjp" else WHITE)
    if kind == "segacd":
        caps(reg, "TM", 1.1, *reg.at(12.6, -39.9), WHITE, font="arialbd.ttf", stretch=1.1)
    return reg


def genesis():
    reg = Ground("genesis", MD.LOGOS["genesis"], MD.dome_z)
    reg.words("genesis", (226, 227, 224))
    caps(reg, "TM", 1.1, *reg.at(33.4, 58.9), (226, 227, 224), font="arialbd.ttf", stretch=1.2)
    return reg


def moulded_input():
    """CARTRIDGE INPUT and the arrow over it, moulded into the dome."""
    def drawn(reg):
        m = Region(L.REGIONS["input"], MD.LOGOS["input"][1] - MD.LOGOS["input"][0], MD.LOGOS["input"][3] - MD.LOGOS["input"][2], (0, 0, 0))
        caps(m, "CARTRIDGE INPUT", 2.5, *reg.at(0.0, 5.6), (255, 255, 255), stretch=1.06)
        m.poly([reg.at(-5.0, 9.6), reg.at(5.0, 9.6), reg.at(0.0, 14.6)], (255, 255, 255))
        return m.img.convert("L")
    return Ground("input", MD.LOGOS["input"], MD.dome_z, relief=drawn, up=-0.28)


def ports():
    (z0, _), half = MD.PORTS["z"], MD.PORTS["half"]
    z1 = 28.18                                             # where the nose's round crosses the recess
    reg = Region(L.REGIONS["ports"], 2 * half, z1 - z0, (22, 23, 25))
    for x in MD.PORTS["sockets"]:
        socket(reg, x + half, z1 - MD.PORTS["at"])
    return reg


def round_socket(reg, x, y, r, pins=False):
    reg.circle(x, y, r + 0.5, (58, 59, 63))
    reg.circle(x, y, r, (7, 7, 8))
    if pins:
        reg.circle(x, y, r - 1.7, (30, 31, 34))
        for k in range(8):
            a = np.radians(-20 + 220 / 7 * k)
            reg.circle(x + (r - 3.4) * np.cos(a), y - (r - 3.4) * np.sin(a), 0.55, (4, 4, 5))
    else:
        reg.circle(x, y, 1.1, (168, 160, 130))


def rear():
    """The console's back, seen from behind: A/V OUT and ADAPTOR."""
    (x0, x1), (z0, z1) = MD.REAR["x"], MD.REAR["z"]
    reg = Region(L.REGIONS["rear"], x1 - x0, z1 - z0, (27, 28, 30))
    for s, a, r in (("A/V OUT", 24.6, 6.9), ("ADAPTOR", 41.0, 6.0)):
        round_socket(reg, a + x1, z1 - 21.6, r, s == "A/V OUT")
        caps(reg, s, 2.0, a + x1, z1 - 12.6, (56, 57, 61), stretch=1.1)
    return reg


# ---- The CD unit -------------------------------------------------------------------------------------------------------

def sega_cd():
    x0, x1, y0, y1 = L.LOGOS["segacd"]
    reg = Ground("segacd", L.LOGOS["segacd"], L.case_z)
    reg.mark((162.0, 230.4, 55.5, 65.5), (222, 223, 221), mask("sega_cd_logo.svg", 700))
    caps(reg, "TM", 1.4, *reg.at(232.2, 65.0), (222, 223, 221), font="arialbd.ttf", stretch=1.2)
    return reg


def marks():
    """Europe's MEGA-CD II and SEGA, on one line."""
    reg = Ground("marks", L.LOGOS["marks"], L.case_z)
    reg.words("mega-cd-ii", WHITE)
    reg.mark((230.6, 253.6, 23.8, 30.8), WHITE)
    return reg


def compact(view, ink):
    """The Compact Disc mark: disc in outline under COMPACT."""
    reg = Ground("compact", L.LOGOS[view], L.case_z)
    dx, dy = L.LOGOS[view][0] - L.LOGOS["compact"][0], L.LOGOS[view][2] - L.LOGOS["compact"][2]
    letters = (
        [(150.4, -34.5), (152.35, -34.5), (152.35, -43.4), (148.2, -43.4), (147.3, -42.5), (147.3, -37.7), (148.2, -36.8), (150.4, -36.8)],
        [(149.9, -37.9), (150.6, -38.6), (150.6, -41.8), (149.9, -42.4), (149.2, -41.8), (149.2, -38.6)],
        [(153.5, -36.8), (155.4, -36.8), (155.4, -43.4), (153.5, -43.4)],
        [(161.0, -36.8), (157.4, -36.8), (156.5, -37.7), (156.5, -40.1), (157.4, -41.0), (159.2, -41.0), (159.5, -41.4), (159.2, -41.8),
         (156.5, -41.8), (156.5, -43.4), (160.3, -43.4), (161.2, -42.5), (161.2, -40.1), (160.3, -39.2), (158.5, -39.2), (158.2, -38.8),
         (158.5, -38.3), (161.0, -38.3)],
        [(163.0, -36.8), (166.0, -36.8), (166.9, -37.7), (166.9, -39.3), (165.0, -39.3), (165.0, -38.6), (164.4, -38.0), (163.8, -38.6),
         (163.8, -41.7), (164.4, -42.3), (165.0, -41.7), (165.0, -40.7), (166.9, -40.7), (166.9, -42.5), (166.0, -43.4), (163.0, -43.4),
         (162.1, -42.5), (162.1, -37.7)])
    for loop in letters:
        points = [reg.p(*reg.at(x + dx, y + dy)) for x, y in loop]
        reg.draw.line(points + points[:2], fill=ink + (255,), width=reg.width(0.44), joint="curve")
    caps(reg, "COMPACT", 1.85, *reg.at(160.1 + dx, -35.2 + dy), ink, font="arialbd.ttf", stretch=1.2)
    return reg


def band():
    """MEGA-CD moulded across the lid's back: rounded strokes standing out of it."""
    strokes = (
        [(152.0, 60.4), (152.0, 68.0), (153.6, 69.0), (159.0, 61.2), (164.6, 69.0), (166.2, 68.0), (166.2, 60.4)],
        [(183.2, 69.0), (171.6, 69.0), (170.2, 67.6), (170.2, 61.8), (171.6, 60.4), (183.2, 60.4)], [(170.4, 64.7), (182.4, 64.7)],
        [(200.2, 69.0), (188.4, 69.0), (187.0, 67.6), (187.0, 61.8), (188.4, 60.4), (199.0, 60.4), (200.4, 61.6), (200.4, 64.7), (193.0, 64.7)],
        [(204.4, 60.4), (204.4, 67.0), (206.2, 69.0), (215.4, 69.0), (217.2, 67.0), (217.2, 60.4)], [(204.6, 63.8), (217.0, 63.8)],
        [(220.8, 64.7), (221.2, 64.7)],
        [(236.0, 69.0), (226.0, 69.0), (224.6, 67.6), (224.6, 61.8), (226.0, 60.4), (236.0, 60.4)],
        [(239.6, 69.0), (246.4, 69.0), (248.4, 67.0), (248.4, 62.4), (246.4, 60.4), (239.6, 60.4), (239.6, 69.0), (241.0, 69.0)])

    def drawn(reg):
        m = Image.new("L", reg.img.size, 0)
        d = ImageDraw.Draw(m)
        for stroke in strokes:
            points = [reg.p(*reg.at(196.0 + (x - 200.2) * 0.97, y - 0.4)) for x, y in stroke]
            r = reg.width(1.5) / 2
            d.line(points, fill=255, width=reg.width(1.5), joint="curve")
            for x, y in (points[0], points[-1]):
                d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        return m
    return Ground("band", L.LOGOS["band"], L.case_z, relief=drawn, up=0.75)


def sockets():
    """The unit's back, seen from behind: AC ADAPTOR, MIXING and LINE OUT."""
    s = L.SOCKETS
    (x0, x1), (z0, z1) = s["x"], s["z"]
    reg = Region(L.REGIONS["sockets"], x1 - x0, z1 - z0, (27, 28, 30))
    at, moulded = z1 - s["at"], (56, 57, 61)
    adaptor, mixing, right, left = (x1 - x for x in s["places"])
    round_socket(reg, adaptor, at, 5.0)
    round_socket(reg, mixing, at, 5.0, True)
    reg.rect_(right - 7.0, at - 6.0, left + 7.0, at + 5.0, (7, 7, 8), r=4.5)
    for x, colour in ((right, (176, 34, 40)), (left, (222, 218, 206))):
        reg.circle(x, at, 4.0, (196, 196, 194))
        reg.circle(x, at, 3.2, colour)
        reg.circle(x, at, 1.5, (18, 16, 16))
    names = (("AC ADAPTOR", adaptor, 14.8), ("MIXING", mixing, 14.8), ("LINE OUT", (right + left) / 2, 14.8), ("RIGHT", right, 11.4),
             ("LEFT", left, 11.4))
    for word, x, z in names:
        caps(reg, word, 1.8, x, 26.6 - z - 0.6, moulded, stretch=1.1)
    return reg


def notice(kind):
    """The notice under the lid: Europe's yellow one about the laser; elsewhere, not to touch the lens."""
    w, h = 68.0, 14.0
    if kind == "megacd":
        reg = Region(L.REGIONS["label"], w, h, (232, 200, 60))
        reg.rect_(1.8, 1.6, 50.5, h - 1.6, None, r=1.2, outline=(30, 28, 22, 255), width=1.0)
        for k, s in enumerate(("ADVARSEL   USYNLIG   LASERSTRÅLING   VED", "ÅBNING, NÅR SIKKERHEDSAFBRYDER ER UDE AF",
                               "FUNKTION. UNDGÅ UDSÆTTELSE FOR STRÅLING")):
            reg.text(s, "arial.ttf", 1.95, 26.1, 4.6 + 2.5 * k, (40, 36, 24))
        reg.poly([(58.6, 1.4), (65.6, h - 1.6), (51.8, h - 1.6)], (30, 28, 22))
        reg.poly([(58.6, 3.2), (64.0, h - 2.5), (53.4, h - 2.5)], (232, 200, 60))
        for k in range(8):
            a = np.pi * k / 8
            reg.line([(58.6 - 2.2 * np.cos(a), 8.6 - 2.2 * np.sin(a)), (58.6 + 2.2 * np.cos(a), 8.6 + 2.2 * np.sin(a))], (30, 28, 22), 0.3)
        return reg
    reg = Region(L.REGIONS["label"], w, h, (13, 13, 14))
    reg.rect_(0.4, 0.4, w - 0.4, h - 0.4, None, outline=(44, 45, 48, 255), width=0.25)
    if kind == "megacdjp":
        reg.text("レンズには絶対に触れないで下さい。", "msgothic.ttc", 3.0, w / 2, 4.6, (214, 215, 214))
    reg.text("NEVER TOUCH THE LENS.", "arial.ttf", 3.4, w / 2, 9.4 if kind == "megacdjp" else h / 2, (214, 215, 214))
    return reg


def disc_label(kind, out):
    """The disc's label: Odyssey over space, its band black, SEGA and the system's name on it."""
    size = 2 * L.MEDIA
    art = space((size, size)).convert("RGB")
    d = ImageDraw.Draw(art)
    s = size / 121.0
    ship(d, 34 * s, 47 * s, 0.68 * s, "#FFFFFF", "#FFB23C")
    d.text((size / 2, 21 * s), "ODYSSEY", font=ImageFont.truetype(FONTS + "ariblk.ttf", round(13.5 * s)), fill=(255, 214, 70), anchor="mm")
    d.rectangle([0, 84 * s, size, size], fill=(14, 14, 17))
    d.rectangle([0, 83.4 * s, size, 84.4 * s], fill=(255, 178, 60))
    word = sega_mark()
    word = word.resize((round(24 * s), round(24 * s * word.height / word.width)), Image.LANCZOS)
    art.paste((236, 236, 240), (round(size / 2 - word.width / 2), round(90 * s)), word)
    name = "SEGA CD" if kind == "segacd" else "MEGA-CD"
    d.text((size / 2, 104 * s), name, font=ImageFont.truetype(FONTS + "arialbd.ttf", round(5.6 * s)), fill=(214, 214, 220), anchor="mm")
    c = size / 2
    d.ellipse([c - 17.5 * s, c - 17.5 * s, c + 17.5 * s, c + 17.5 * s], fill=(196, 200, 206))
    d.ellipse([c - 11 * s, c - 11 * s, c + 11 * s, c + 11 * s], fill=(168, 172, 180))
    art.resize((L.MEDIA, L.MEDIA), Image.LANCZOS).save(out, optimize=True)


def main(out):
    os.makedirs(out, exist_ok=True)
    shared = [ports(), rear(), sockets(), moulded_input()]
    lids = dict(megacd=lambda: [marks(), compact("compact", WHITE), band(), words("megacd")],
                segacd=lambda: [sega_cd(), compact("compact", (222, 223, 221)), genesis()],
                megacdjp=lambda: [jp_mark("jp2"), jp_mark("jpsega"), compact("jpcompact", GREY), band(), words("megacdjp")])
    for kind, parts in lids.items():
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), (30, 31, 33))
        for reg in shared + [badge(kind), notice(kind)] + parts():
            reg.paste(image)
        swatches(ImageDraw.Draw(image), L.SWATCHES, L.COLOURS)
        path = os.path.join(out, f"{kind}_print.png")
        image.save(path, optimize=True)
        print(path)
    for kind in ("megacd", "segacd"):
        disc_label(kind, os.path.join(out, f"{kind}_disc.png"))


def jp_mark(name):
    reg = Ground(name, L.LOGOS[name], L.case_z)
    if name == "jp2":
        reg.words("mega-cd-2", GREY)
    else:
        x0, x1, y0, y1 = L.LOGOS[name]
        reg.mark((x0 + 0.4, x1 - 0.4, y0 + 0.8, y1 - 0.8), GREY)
    return reg


if __name__ == "__main__":
    main(sys.argv[1])
