"""The NES card's printing (nes_print.png), for the console theme's model (nes.py, nes_pad.py).

One image, laid out as nes_layout.REGIONS says: the controller's face from above, the door's lettering, POWER and RESET, 1
and 2, the plates in the back and the right end, the cartridge's label (a made-up game, Odyssey), and swatches. Nintendo
and ENTERTAINMENT SYSTEM are the console's own shapes (nes_logo.svg: Wikimedia Commons' NES logo.svg, public domain as a
text logo), drawn in the console's ink and in its proportions; the other words, which no drawing has, are strokes on the
same letters' grid (STROKES), measured off the photographs. Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/nes_print.py <out folder>
"""

import io
import os
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nes_layout as L  # noqa: E402
from psp_print import ship, space  # noqa: E402
from windows_pc_print import Region  # noqa: E402

RED = (190, 38, 44)
TONES = dict(case=(200, 199, 194), base=(140, 136, 137), seam=(52, 50, 51), black=(44, 44, 47), ink=(30, 32, 35),
             dark=(16, 16, 17), inside=(26, 26, 28), rib=(188, 187, 182), slot=(58, 57, 56), button=(150, 147, 146),
             off=(58, 52, 50), lit=(255, 52, 36), metal=(176, 174, 168), red=(206, 30, 34), yellow=(232, 190, 40),
             white=(232, 231, 226), pad=(204, 203, 198), rubber=(40, 41, 44), cable=(38, 38, 40), cart=(122, 122, 124),
             cart_rib=(108, 108, 110), groove=(104, 101, 102), well=(150, 149, 146), tray=(48, 48, 51), crease=(118, 114, 115))
STRIPE = (158, 159, 153)

# The lettering's other words: strokes through each letter's cell, x right and y down from 0 to 1.
STROKES = dict(
    A=[[(0, 1), (0, 0), (1, 0), (1, 1)], [(0, .6), (1, .6)]], B=[[(0, 0), (.95, 0), (.95, 1), (0, 1), (0, 0)], [(0, .5), (1, .5)]],
    C=[[(1, 0), (0, 0), (0, 1), (1, 1)]], D=[[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]],
    E=[[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, .5), (.95, .5)]], F=[[(0, 1), (0, 0), (1, 0)], [(0, .5), (.95, .5)]],
    H=[[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, .5), (1, .5)]], I=[[(.5, 0), (.5, 1)]], L=[[(0, 0), (0, 1), (1, 1)]],
    M=[[(0, 1), (0, 0), (1, 0), (1, 1)], [(.5, 0), (.5, 1)]], O=[[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]],
    P=[[(0, 1), (0, 0), (1, 0), (1, .62), (0, .62)]], R=[[(0, 1), (0, 0), (.96, 0), (.96, .56), (0, .56)], [(.8, .56), (1, .76), (1, 1)]],
    S=[[(1, 0), (0, 0), (0, .5), (1, .5), (1, 1), (0, 1)]], T=[[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]],
    U=[[(0, 0), (0, 1), (1, 1), (1, 0)]], V=[[(0, 0), (.5, 1), (1, 0)]], W=[[(0, 0), (0, 1), (1, 1), (1, 0)], [(.5, .1), (.5, 1)]])
STROKES.update({"1": [[(.2, 0), (.62, 0), (.62, 1)]], "2": [[(0, 0), (1, 0), (1, .5), (0, .5), (0, 1), (1, 1)]],
                "3": [[(0, 0), (1, 0), (1, 1), (0, 1)], [(.2, .5), (1, .5)]], "4": [[(0, 0), (0, .62), (1, .62)], [(.72, .3), (.72, 1)]],
                "-": [[(.3, .5), (.7, .5)]]})


def words(reg, text, x0, x1, y0, y1, ink, weight=0.24, gap=0.2):
    """Text in the console's lettering, filling x0 to x1 and y0 to y1 of a region: weight, a stroke's share of its height;
    gap, a letter's space's of its width."""
    t = weight * (y1 - y0)
    widths = [0.45 if c in "I1" else 0.7 if c in " -" else 1.0 for c in text]
    cell = (x1 - x0) / (sum(widths) + gap * (len(text) - 1))
    x = x0
    for c, w in zip(text, widths):
        for stroke in STROKES.get(c, []):
            points = [reg.p(x + t / 2 + px * (w * cell - t), y0 + t / 2 + py * (y1 - y0 - t)) for px, py in stroke]
            reg.draw.line(points, fill=ink, width=round(t * reg.sx), joint="curve")
            for px, py in points:
                r = t * reg.sx / 2 - 0.5
                reg.draw.ellipse([px - r, py - r, px + r, py + r], fill=ink)
        x += (w + gap) * cell


def logo():
    """The logo's lettering as coverage: Nintendo with its (R), ENTERTAINMENT and SYSTEM, each cut to its edges."""
    png = subprocess.run(["magick", "-background", "white", "-density", "1500", os.path.join(HERE, "nes_logo.svg"),
                          "-flatten", "png:-"], check=True, capture_output=True).stdout
    whole = ImageChops.invert(Image.open(io.BytesIO(png)).convert("RGB").getchannel("G"))     # red and black both
    w, h = whole.size

    def cut(x0, y0, x1, y1):
        part = whole.crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
        return part.crop(part.point(lambda v: 255 if v > 40 else 0).getbbox())
    # Shares of the drawing: inside the frame, the two lines (its TM is left out: the console's is its own).
    registered = cut(0.826, 0.14, 0.866, 0.236)
    whole.paste(0, (round(0.826 * w), 0, round(0.87 * w), round(0.236 * h)))              # it overhangs the o
    return dict(nintendo=cut(0.158, 0.13, 0.845, 0.45), registered=registered,
                entertainment=cut(0.0, 0.60, 1.0, 0.82), system=cut(0.2, 0.83, 0.742, 1.0))


def stamp(reg, mask, x0, x1, y0, y1, ink):
    """A shape's coverage in ink, stretched over x0 to x1 and y0 to y1 of a region."""
    left, top, right, bottom = (round(v) for v in reg.box(x0, y0, x1, y1))
    shape = mask.resize((right - left, bottom - top), Image.LANCZOS)
    reg.img.paste(Image.new("RGBA", shape.size, ink + (255,)), (left, top), shape)


def pad(shapes):
    """The controller's top: x right from PAD_VIEW's left, y down from its top. The case shows round the black face."""
    left, right, bottom, top = L.PAD_VIEW
    P, reg = L.PAD, Region(L.REGIONS["pad"], right - left, top - bottom, TONES["pad"])

    def rect(x0, x1, y0, y1, fill, r=0.0):
        reg.rect_(x0 - left, top - y1, x1 - left, top - y0, fill, r=r)
    x0, x1, y0, y1 = P["face"]
    rect(x0, x1, y0, y1, TONES["ink"], 1.0)
    for k, (s0, s1) in enumerate(P["stripes"]):
        rect(*P["stripe"], s0, s1, STRIPE, 1.7)
        if k in (0, 3):                                      # the first and the last run off the face's edge, square
            rect(*P["stripe"], (s0 + s1) / 2 if k == 0 else s0, s1 if k == 0 else (s0 + s1) / 2, STRIPE)
    h = P["housing"]
    rect(h[0], h[1], h[2], h[3], TONES["pad"], 1.6)
    (cx, cy), (reach, half) = P["cross"][0], P["cross"][1]
    rect(cx - reach, cx + reach, cy - half, cy + half, TONES["pad"], 1.0)
    rect(cx - half, cx + half, cy - reach, cy + reach, TONES["pad"], 1.0)
    side, r = P["square"]
    for x, y in P["ba"].values():
        rect(x - side / 2, x + side / 2, y - side / 2, y + side / 2, TONES["pad"], r)
    words(reg, "SELECT", -19.5 - left, -5.0 - left, top - 0.3, top + 1.75, RED, 0.27)
    words(reg, "START", -1.5 - left, 11.4 - left, top - 0.3, top + 1.75, RED, 0.27)
    words(reg, "B", 29.0 - left, 31.9 - left, top + 19.2, top + 21.9, RED, 0.27)
    words(reg, "A", 44.9 - left, 48.1 - left, top + 19.2, top + 21.9, RED, 0.27)
    stamp(reg, shapes["nintendo"], 21.2 - left, 44.5 - left, top - 9.95, top - 6.45, RED)
    stamp(reg, shapes["registered"], 45.0 - left, 46.9 - left, top - 10.4, top - 8.5, RED)
    return reg


def cross():
    """The controller's cross from above: the arrows moulded in its arms."""
    reach = L.PAD["cross"][3][0]
    reg = Region(L.REGIONS["cross"], 2 * reach, 2 * reach, TONES["rubber"])
    arrow = [(3.2, -1.6), (6.4, -1.6), (6.4, -2.5), (9.3, 0.0), (6.4, 2.5), (6.4, 1.6), (3.2, 1.6), (3.2, -1.6)]
    for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        reg.line([(reach + x * c - y * s, reach + x * s + y * c) for x, y in arrow], (66, 67, 72), 0.3)
    return reg


def door(shapes):
    """The door's lettering: x right from DOOR_VIEW's left, y down from its top."""
    left, right, bottom, top = L.DOOR_VIEW
    reg = Region(L.REGIONS["door"], right - left, top - bottom, TONES["case"])
    stamp(reg, shapes["nintendo"], -86.7 - left, -49.8 - left, top - 72.9, top - 67.8, RED)
    stamp(reg, shapes["registered"], -49.4 - left, -47.8 - left, top - 72.9, top - 71.3, RED)
    stamp(reg, shapes["entertainment"], -87.1 - left, -40.1 - left, top - 65.2, top - 62.7, RED)
    stamp(reg, shapes["system"], -37.2 - left, -14.3 - left, top - 65.2, top - 62.7, RED)
    words(reg, "TM", -13.6 - left, -10.7 - left, top - 65.2, top - 64.1, RED, 0.2)
    return reg


def buttons():
    """POWER's and RESET's faces: the word low in each, towards its right."""
    w, h = L.BUTTONS["size"]
    out = []
    for name, x0, x1 in (("power", 2.7, 19.6), ("reset", 4.6, 19.7)):
        reg = Region(L.REGIONS[name], w, h, TONES["button"])
        words(reg, name.upper(), x0, x1, 4.8, 7.2, (168, 52, 52), 0.26)
        out.append(reg)
    return out


def plates():
    """1 and 2 over the ports; the back's plate, read from behind; the right end's."""
    x0, x1 = L.BAND["x"]
    marks = Region(L.REGIONS["marks"], x1 - x0, 4.2, TONES["black"])
    words(marks, "1", 62.2 - x0, 64.9 - x0, 0.7, 3.6, (172, 60, 48), 0.32)
    words(marks, "2", 80.6 - x0, 84.5 - x0, 0.7, 3.6, (172, 60, 48), 0.25)
    glow, tone = (222, 74, 62), (112, 110, 109)
    a, b, z0, z1 = L.BACK["plate"]
    back = Region(L.REGIONS["back"], b - a, z1 - z0, tone)
    for text, x, y in (("AC-ADAPTER", 103.4, 88.0), ("CH3-CH4", 85.3, 74.7), ("RF SWITCH", 71.7, 58.4)):
        words(back, text, b - x, b - y, 1.9, 3.5, glow, 0.24)
    y0, y1, z0, z1 = L.AV["plate"]
    av = Region(L.REGIONS["av"], y1 - y0, z1 - z0, tone)
    words(av, "AUDIO", 8.4, 15.6, 1.5, 2.9, glow, 0.24)
    words(av, "VIDEO", 24.4, 31.4, 1.5, 2.9, glow, 0.24)
    return [marks, back, av]


def label():
    """The cartridge's label: x right, y down from the cartridge's outer end."""
    x0, x1, h = L.CART["label"]
    w = x1 - x0
    reg = Region(L.REGIONS["label"], w, h, (22, 24, 34))
    left, top, right, bottom = (round(v) for v in reg.box(3.0, 21.0, w - 3.0, h - 8.0))
    art = space((360, round(360 * (bottom - top) / (right - left)))).convert("RGB")
    ship(ImageDraw.Draw(art), 120, 230, 2.6, "#FFFFFF", "#FFB23C")
    reg.img.paste(art.resize((right - left, bottom - top), Image.LANCZOS), (left, top))
    reg.text("ODYSSEY", "ariblk.ttf", 9.4, w / 2, 11.6, (245, 196, 72))
    reg.rect_(3.0, 18.6, w - 3.0, 19.6, (206, 48, 48))
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    image, shapes = Image.new("RGB", (L.ATLAS, L.ATLAS), TONES["case"]), logo()
    for reg in [pad(shapes), cross(), door(shapes), label()] + buttons() + plates():
        reg.paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 16, y - 16, x + 15, y + 15], fill=TONES[name])
    path = os.path.join(out, "nes_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
