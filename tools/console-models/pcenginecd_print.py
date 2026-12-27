"""The PC Engine Duo's printing, for the console theme's PC Engine CD model (tools/console-models/pcenginecd.py).

Draws its two atlases, their regions as pcenginecd_layout.py places them, each in millimetres as the model maps it:

- pcenginecd_print.png: the front's strip from above, in halves (the HuCard's door, the moulded line with its zigzag, POWER, BUSY,
  LOCK, OPEN), the front's left half (the line's end, the door's tab, POWER's frame, PAD), the panel's logo;
- pcenginecd_parts.png: the pad's face (pc_engine_pad_print.py's pd8), the CD's label (a made-up game, Odyssey), the moulded marks
  (HE System's, NEC, the Compact Disc's, PUSH CLOSE, AV OUT, DC IN 10V) and the sockets' faces.

The logo is the real one (pc_engine_duo_logo.svg, traced from public domain files), as NEC's is (pc_engine_lettering.svg) and the
Compact Disc's (compact_disc_logo.svg). Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/pcenginecd_print.py <out folder>
"""

import math
import os
import re
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_engine_pad_print  # noqa: E402
import pcenginecd_layout as L  # noqa: E402
from cx40_print import ink  # noqa: E402
from dreamcast_print import mask, stamp  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

CASE, DARK, LOGO, LIGHT = (rgb(L.COLOURS[k]) for k in ("case", "dark", "logo", "light"))
LOW, HIGH, GAP, BAND = shade(CASE, -0.5), shade(CASE, 0.2), (18, 18, 20), shade(CASE, -0.09)
SANS = "arial.ttf"


class View:
    """A region of the model's faces, drawn in the case's millimetres: (x, up)."""

    def __init__(self, name, regions, ground=CASE):
        self.x0, x1, y0, self.y1 = L.VIEWS[name]
        self.reg = Region(regions[name], x1 - self.x0, self.y1 - y0, ground)

    def at(self, x, y):
        return x - self.x0, self.y1 - y

    def poly(self, points, fill):
        self.reg.poly([self.at(*p) for p in points], fill)

    def line(self, points, fill, width):
        self.reg.line([self.at(*p) for p in points], fill, width)

    def block(self, x0, x1, y0, y1, fill, r=0.0):
        self.reg.rect_(*self.at(x0, y1), *self.at(x1, y0), fill, r=r)

    def ring(self, at, r, fill):
        self.reg.circle(*self.at(*at), r, fill)

    def moulded(self, words, size, at, font=SANS):
        """Raised letters in the case's colour: their shade below them, their light above."""
        x, y = at
        for dx, dy, tone in ((0.12, -0.14, LOW), (-0.10, 0.12, HIGH), (0.0, 0.0, BAND)):
            self.reg.text(words, font, size, *self.at(x + dx, y + dy), tone)

    def pressed(self, coverage, height, at):
        x, y = at
        for dx, dy, tone in ((0.13, -0.14, LOW), (-0.10, 0.12, HIGH), (0.0, 0.0, BAND)):
            stamp(self.reg, coverage, *self.at(x + dx, y + dy), height, tone)


# ---- The strip along the front ---------------------------------------------------------------------------------------------------

def strip(name):
    """Both halves draw the whole strip, each in its own view."""
    v = View(name, L.REGIONS)
    (y0, y1), (px0, px1), (ox, oy) = L.LINE["y"], L.LINE["power"], L.OPEN["at"]
    d0, d1 = L.DOOR["x"]
    upper, lower = L.zigzag("upper"), L.zigzag("lower")
    top = [(px0, -2.0), (px0, y1)] + upper + [(ox - 11.0, y1)]
    low = [(px1, -2.0), (px1, y0)] + lower + [(ox - 11.0, y0)]
    v.poly(top + low[::-1], BAND)
    for line, tone in ((top, LOW), (low, shade(CASE, -0.3))):
        v.line(line, tone, 0.4)
    v.line([(x, y - 0.35) for x, y in low[1:]], HIGH, 0.25)
    v.line([(x, y + 0.35) for x, y in top[1:]], shade(CASE, 0.1), 0.25)
    v.ring((ox, oy), L.OPEN["ring"] + 0.3, shade(CASE, 0.12))
    v.ring((ox, oy), L.OPEN["ring"], LOW)
    v.ring((ox, oy), L.OPEN["ring"] - 0.35, BAND)
    v.ring((ox, oy), L.OPEN["well"] + 0.35, GAP)
    for x in (d0, d1):                                     # the HuCard's door
        v.block(x - 0.95, x + 0.95, -2.0, 60.0, shade(CASE, 0.13))
        v.block(x - 0.6, x + 0.6, -2.0, 60.0, GAP)
    v.moulded("POWER", 3.6, (-108.0, 28.6))
    for word, x in (("OFF", -120.0), ("ON", -108.2)):
        v.moulded(word, 3.0, (x, 3.4))
    v.moulded("BUSY", 3.6, (-6.2, 28.6))
    v.moulded("LOCK", 3.6, (46.8, 28.6))
    v.poly([(52.6, 27.3), (52.6, 29.9), (54.9, 28.6)], LOW)
    v.poly([(53.0, 27.9), (53.0, 29.3), (54.3, 28.6)], BAND)
    v.moulded("OPEN", 3.6, (87.8, 28.6))
    (bx0, bx1), (by0, by1) = L.BUSY["x"], L.BUSY["y"]
    v.block(bx0 - 0.3, bx1 + 0.3, by0 - 0.3, by1 + 0.3, LOW, r=1.2)
    v.block(bx0, bx1, by0, by1, shade(CASE, 0.24), r=1.0)
    return v.reg


def front():
    v = View("front", L.REGIONS)
    (x0, x1, z0, z1), d = L.POWER["frame"], L.DOOR
    px0, px1 = L.LINE["power"]
    v.block(px0, px1, z1, 40.0, BAND)
    v.block(px0 - 0.4, px0, z1, 40.0, LOW)
    v.block(px1, px1 + 0.3, z1, 40.0, HIGH)
    v.block(x0 - 0.4, x1 + 0.4, z0 - 0.4, z1 + 0.4, LOW)
    v.block(x0, x1 + 0.4, z0 - 0.4, z1, HIGH)
    v.block(x0, x1, z0, z1, shade(CASE, -0.22))
    (a, b), (p, q), ((ta, tb), (tc, td)) = d["x"], d["foot"], d["tab"]
    step, low = d["step"], d["low"]
    edge = [(a, 40.0), (a, 33.0), (p, step), (ta, step), (tc, low), (td, low), (tb, step), (q, step), (b, 33.0), (b, 40.0)]
    v.line([(x, z - 0.6) for x, z in edge], HIGH, 0.5)
    v.line(edge, GAP, 1.1)
    x, z, r = L.PORT["x"], L.PORT["z"], L.PORT["ring"]
    v.block(x + 6.0, x + 19.3, z - 1.9, z + 1.9, LOW, r=1.9)
    v.block(x + 6.0, x + 19.0, z - 1.7, z + 1.6, BAND, r=1.6)
    v.moulded("PAD", 3.4, (x + 13.4, z))
    v.ring((x, z), r + 0.3, HIGH)
    v.ring((x, z), r, LOW)
    v.ring((x, z), r - 0.4, shade(CASE, -0.25))
    return v.reg


def word(v, name, x0, x1, base, cap, fill, reach):
    """One of the logo file's words, drawn from x0 to x1 on its base line, cap tall: reach is its capitals' (top, foot) in the file."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pc_engine_duo_logo.svg"), encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(map(float, p.split(","))) for p in loop.split()] for loop in path.replace("M", "").split("z") if loop.strip()]
    low, high = (pick(x for loop in loops for x, _ in loop) for pick in (min, max))
    ink(v.reg, loops, lambda x, y: v.at(x0 + (x - low) / (high - low) * (x1 - x0), base + (reach[1] - y) / (reach[1] - reach[0]) * cap), fill + (255,))


def logo():
    v, middle = View("logo", L.REGIONS), 197.6
    word(v, "engine", -124.2, -108.4, middle - 1.3, 2.6, LOGO, (0.6, 12.8))
    word(v, "duo", -107.4, -82.0, middle - 3.0, 6.0, LOGO, (24.5, 100.4))
    word(v, "engine", -80.5, -68.0, middle - 0.98, 1.95, LOGO, (0.6, 12.8))
    word(v, "with", -66.9, -39.0, middle - 0.98, 1.95, LOGO, (125.0, 157.0))
    return v.reg


# ---- The parts -------------------------------------------------------------------------------------------------------------------

def disc():
    """The CD's label: Odyssey, a made-up game."""
    v = View("disc", L.PARTS, rgb("#D2D4DA"))
    reg, c = v.reg, L.DISC["diameter"] / 2
    art = space((600, 600)).convert("RGB")
    ship(ImageDraw.Draw(art), 180, 330, 4.0, "#FFFFFF", "#FFB23C")
    cut = Image.new("L", reg.img.size, 0)
    draw = ImageDraw.Draw(cut)
    draw.ellipse(reg.box(c - 58.0, c - 58.0, c + 58.0, c + 58.0), fill=255)
    draw.ellipse(reg.box(c - 21.0, c - 21.0, c + 21.0, c + 21.0), fill=0)
    x0, y0, x1, y1 = reg.box(c - 58.0, c - 58.0, c + 58.0, c + 58.0)
    layer = reg.layer()
    layer.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    reg.img.paste(layer, (0, 0), cut)
    reg.circle(c, c, 21.0, (176, 180, 186), outline=(150, 150, 156), width=0.4)
    reg.text("ODYSSEY", "ariblk.ttf", 11.0, c, c - 36.0, (255, 214, 70))
    return reg


def marks():
    """The moulded marks, each on a patch of the case."""
    he, nec, cd, push, avout, dc = (View(name, L.PARTS) for name in ("he", "nec", "cd", "push", "avout", "dc"))
    for dx, dy, tone in ((0.2, -0.22, LOW), (-0.14, 0.16, HIGH), (0.0, 0.0, BAND)):
        for x0, x1, y0, y1 in pc_engine_pad_print.HE:
            he.block(133.5 + x0 + dx, 133.5 + x1 + dx, 12.6 + y0 + dy, 12.6 + y1 + dy, tone)
    he.reg.text("SYSTEM", "arialbd.ttf", 1.7, *he.at(134.0, 10.4), LOW)
    nec.pressed(mask("pc_engine_lettering.svg", 400), 4.7, (115.5, 195.8))
    cd.pressed(mask("compact_disc_logo.svg", 300), 5.2, (97.0, 86.9))
    push.moulded("PUSH CLOSE", 3.0, (112.6, 60.5))
    avout.moulded("AV OUT", 2.4, (-166.5, -140.7))
    x0, x1 = -98.0, -70.0
    dc.block(x0 - 0.4, x1 + 0.4, 24.6, 40.4, LOW, r=0.6)
    dc.block(x0, x1, 25.0, 40.0, shade(CASE, 0.04), r=0.4)
    dc.moulded("DC IN 10V", 3.4, (-84.0, 35.4))
    dc.moulded("⊖-●-⊕", 3.0, (-84.0, 30.0), "seguisym.ttf")
    dc.block(-89.0, -78.0, 10.0, 24.6, DARK, r=0.4)
    dc.ring((-83.5, 17.6), 4.1, (64, 64, 67))
    dc.ring((-83.5, 17.6), 3.0, DARK)
    dc.ring((-83.5, 17.6), 0.9, (170, 140, 80))
    return [v.reg for v in (he, nec, cd, push, avout, dc)]


def sockets():
    """The left side's: the AV socket's face, and PHONES and VOLUME on their plate."""
    av, phones = View("av", L.PARTS, DARK), View("phones", L.PARTS)
    av.ring((0.0, 0.0), 8.6, (70, 70, 73))
    av.ring((0.0, 0.0), 7.9, (24, 24, 26))
    av.block(-1.4, 1.4, 6.0, 8.4, (8, 8, 9))
    for k in range(5):
        a = math.radians(180 + 45 * k)
        av.ring((5.0 * math.cos(a), 5.0 * math.sin(a)), 1.0, (120, 114, 96))
    x0, x1, z0, z1 = L.VIEWS["phones"]
    phones.block(x0, x1, 16.0, 16.4, LOW)
    phones.ring((-134.9, 16.2), 2.5, LOW)
    phones.ring((-134.9, 16.2), 1.9, (120, 120, 122))
    phones.ring((-134.9, 16.2), 1.4, (6, 6, 7))
    phones.block(-121.2, -108.8, 13.4, 16.4, (10, 10, 11))
    for k in range(15):
        phones.block(-120.8 + 0.82 * k, -120.4 + 0.82 * k, 13.8, 16.0, (72, 72, 75))
    phones.poly([(-119.5, 18.2), (-110.4, 18.2), (-110.4, 19.8)], LOW)
    phones.moulded("PHONES", 2.8, (-134.0, 11.4))
    phones.moulded("VOLUME", 2.8, (-115.0, 11.4))
    return [av.reg, phones.reg]


def main(out):
    os.makedirs(out, exist_ok=True)
    pad, lavender, teal = {k: rgb(v) for k, v in L.PAD_COLOURS.items()}, rgb(L.COLOURS["lavender"]), rgb(L.COLOURS["teal"])
    sheets = dict(
        pcenginecd_print=([strip("strip_l"), strip("strip_r"), front(), logo()], L.SWATCHES,
                          dict(case=CASE, groove=GAP, dark=DARK, under=shade(CASE, -0.45))),
        pcenginecd_parts=([pc_engine_pad_print.face(L.PARTS["pad"], "pd8", L.PAD_COLOURS, ""), disc(), *marks(), *sockets()], L.PART_SWATCHES,
                          dict(shell=pad["shell"], hem=pad["hem"], well=pad["well"], button=pad["button"], cross=pad["cross"],
                               dimple=shade(pad["cross"], -0.25), pill=pad["pill"], cable=pad["cable"], plug=shade(CASE, -0.3), lavender=lavender,
                               lavender_deep=shade(lavender, -0.45), teal=teal, teal_deep=shade(teal, -0.3), lit=(255, 58, 40), silver=(200, 204, 210),
                               hub=(104, 100, 90), metal=(176, 178, 180), glass=(64, 96, 150), bay=shade(CASE, -0.08), black=(10, 10, 11),
                               inner=shade(CASE, -0.12))))
    for name, (regions, places, tones) in sheets.items():
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        path = os.path.join(out, name + ".png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
