"""The Neo Geo CD card's printing (neogeocd_print.png, neogeocd_pad.png), for the console theme's model (neogeocd.py, neogeocd_pad.py).

Two images, laid out as neogeocd_layout.py says, each face in millimetres as the model's planar UVs map it. `print`: the lid from above
and its lettering again, larger, POWER's button, the console's front (the seams, the ports' sunk plates) and back (its label and sockets), and swatches.
`pad`: the controller's face and swatches. The parts are black: the light on them, as the card is turned, is neogeocd_layout.lit()'s, the
same as in the model's vertex colours.

NEO-GEO CD is neogeocd_logo.svg, NEO-GEO neogeo_logo.svg, SNK snk_logo.svg and the Compact Disc's mark compact_disc_logo.svg (Wikimedia
Commons, public domain as text logos). Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/neogeocd_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neogeocd_layout as L  # noqa: E402
from jaguar_print import Face  # noqa: E402
from neogeo_print import line, mark, words  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from xbox_print import stamped, swatches  # noqa: E402

TONES = dict(body=L.SATIN, gloss=L.SATIN, dark=(4, 5, 7), gap=(7, 8, 10), under=(15, 16, 20), deep=(11, 12, 15), metal=(168, 156, 104), slat=(19, 21, 26), power=(150, 152, 156),
             led=(44, 14, 14), led_lit=(255, 60, 40), cavity=(24, 26, 31))
PAD_TONES = dict(body=L.SATIN, gloss=L.SATIN, dark=(4, 5, 6), gap=(8, 9, 11), cable=(24, 25, 28), red=L.RED, yellow=L.YELLOW, green=L.GREEN, blue=L.BLUE, pill=(98, 100, 108), stick=(42, 44, 50))


# ---- The console ---------------------------------------------------------------------------------------------------------------

def lid_light(x, y):
    return L.normal(L.arch, x, y)


def lettering(face):
    for ink, place in ((mark("snk_logo.svg"), L.SNK), (mark("neogeocd_logo.svg"), L.NAME), (words("PRO-GEAR SPEC", "arial.ttf"), L.SPEC),
                       (words("ADVANCED ENTERTAINMENT SYSTEM", "arial.ttf"), L.SYSTEM), (mark("compact_disc_logo.svg"), L.DISC)):
        x, y, w, h = place
        stamped(face.reg, ink, face.at(x, y), (w, h), L.INK)


def lid():
    face = Face(L.REGIONS["lid"], L.LID_VIEW, None, lid_light, coarse=90, lit=L.lit)
    lettering(face)
    for x, y in L.DOTS:
        face.reg.circle(*face.at(x, y), 0.75, shade(face.tone(x, y - 2.5), -0.45))
        face.reg.circle(*face.at(x - 0.15, y + 0.15), 0.4, shade(face.tone(x, y - 2.5), 0.3))
    return face.reg


def name():
    face = Face(L.REGIONS["name"], L.NAME_VIEW, None, lid_light, coarse=60, lit=L.lit)
    lettering(face)
    return face.reg


def power():
    """POWER on its pale button."""
    r = L.POWER["r"]
    face = Face(L.REGIONS["power"], (-r, r, -r, r), None, lambda x, y: (0.0, 0.0, 1.0), coarse=4, lit=lambda n, share: TONES["power"])
    line(face, "POWER", 0.0, 0.0, 2.9, (96, 98, 102))
    return face.reg


def front():
    face = Face(L.REGIONS["front"], L.FRONT_VIEW, None, lambda x, z: (0.0, -1.0, 0.06), coarse=60, lit=lambda n, share: L.lit(n, share, L.FACE))
    reg, at = face.reg, face.at
    base = face.tone(0.0, 30.0)
    dark, light = shade(base, -0.75), shade(base, 0.2)
    for s in (-1, 1):
        seam, foot = L.SEAM[0], L.LIP_FOOT[0]
        reg.line([at(s * 142.0, seam), at(s * 55.6, seam)], dark, 0.7)
        curve = [(s * (60.6 - 21.0 * t), foot + 13.2 * t * t * (3 - 2 * t)) for t in (k / 16 for k in range(17))]      # the lower half's edge, rising between the ports
        reg.line([at(*p) for p in curve + [(0.0, curve[-1][1])]], shade(base, 0.32), 0.6)
        reg.line([at(x, z - 0.5) for x, z in curve + [(0.0, curve[-1][1])]], shade(base, -0.3), 0.5)
    a, b, z0, z1 = L.PLATE
    for s, digit in ((-1, "1"), (1, "2")):
        x0, x1 = sorted((s * a, s * b))
        reg.rect_(*at(x0, z1), *at(x1, z0), shade(base, -0.22), 1.0, dark, 0.7)
        reg.line([at(x0 + 1.0, z0), at(x1 - 1.0, z0)], light, 0.5)
        line(face, digit, s * 86.0, 35.4, 5.0, light)
    return reg


def back():
    """The back, as it is looked at: its left is the console's right."""
    _, x1, _, z1 = L.BACK_VIEW
    face = Face(L.REGIONS["back"], L.BACK_VIEW, None, lambda x, z: (0.0, -1.0, 0.06), share=lambda x, z: 1.1, coarse=60, lit=L.lit)
    reg, at = face.reg, lambda x, z: (x1 - x, z1 - z)  # noqa: E731
    base = face.tone(0.0, 60.0)
    dark, light = shade(base, -0.75), shade(base, 0.22)
    half, high = L.PANEL
    for s in (-1, 1):
        reg.line([at(s * half, 15.5), at(s * 142.0, 15.5)], dark, 0.7)
        reg.line([at(s * 73.4, 70.0), at(s * 73.4, 66.0)], dark, 0.7)
    reg.rect_(*at(half, high), *at(-half, -2.0), shade(base, 0.05), 1.6, dark, 0.7)
    reg.rect_(*at(86.0, 47.6), *at(38.4, 24.2), (9, 10, 12), 1.6, shade(base, 0.2), 0.3)      # the label, without a serial number
    stamped(reg, mark("snk_logo.svg"), at(62.0, 44.6), (8.0, 2.1), L.INK)
    reg.line([at(83.6, 42.4), at(40.8, 42.4)], L.INK, 0.25)
    for k, text in enumerate(("MODEL NO : NEOGEO-CD", "ITEM NO : CD-T01", "RATING : 29W", "USE CD-POW AC ADAPTOR ONLY", "SERIAL", "SNK CORPORATION        MADE IN JAPAN")):
        reg.text(text, "arialbd.ttf", 1.9, *at(81.8, 40.4 - 2.6 * k), L.INK, anchor="lm")
    reg.rect_(*at(71.0, 31.6), *at(42.0, 28.8), (196, 198, 200))
    reg.rect_(*at(25.4, 46.0), *at(12.6, 34.4), shade(base, -0.25), 0.6, dark, 0.4)
    reg.rect_(*at(23.8, 44.6), *at(14.2, 36.0), (5, 5, 6), 0.8)
    for dx, dz in ((-2.0, 1.6), (2.0, 1.6), (0.0, -1.3)):
        reg.circle(*at(19.0 + dx, 40.2 + dz), 1.1, (150, 152, 150))
    for x in (0.0, -48.0):
        reg.circle(*at(x, 45.0), 2.0, (112, 112, 108))
    for x, r in ((-19.2, 7.6), (-38.4, 5.8)):
        reg.circle(*at(x, 42.4 if r > 7 else 40.4), r, dark)
        reg.circle(*at(x, 42.4 if r > 7 else 40.4), r - 2.0, (26, 27, 30), (120, 122, 124), 0.4)
    reg.rect_(*at(-51.4, 47.2), *at(-93.2, 34.4), dark, 6.2)
    for x, colour in ((-57.8, (206, 190, 60)), (-72.2, (176, 62, 44)), (-86.6, (212, 212, 206))):
        reg.circle(*at(x, 40.8), 3.9, (166, 166, 160))
        reg.circle(*at(x, 40.8), 3.2, colour)
        reg.circle(*at(x, 40.8), 1.5, (6, 6, 7))
    for text, x, z in (("DC IN", 19.0, 26.0), ("A/V OUT", -19.2, 26.0), ("S-VIDEO", -38.4, 26.0), ("VIDEO", -57.8, 26.0), ("AUDIO OUT", -79.4, 26.0)):
        reg.text(text, "arial.ttf", 2.6, *at(x, z), light)
    return reg


# ---- The controller --------------------------------------------------------------------------------------------------------------

def pad():
    face = Face(L.PAD_REGIONS["face"], L.PAD_VIEW, None, lambda x, y: (0.0, 0.0, 1.0), coarse=40, lit=lambda n, share: L.lit(n, share, lamps=L.PAD_LAMPS))
    reg, at = face.reg, face.at
    base = face.tone(0.0, 0.0)
    cx, cy = L.RING
    reg.circle(*at(cx, cy), L.PAD["ring"], shade(base, 0.05), shade(base, -0.8), 0.45)
    for k in range(8):                                      # the arrows round the stick: four large, four small between them
        a, big = math.radians(45.0 * k), k % 2 == 0
        inner, outer, half = (19.6, 24.4, 2.1) if big else (19.2, 22.6, 1.5)
        turn = lambda r, w, a=a: at(cx + r * math.cos(a) - w * math.sin(a), cy + r * math.sin(a) + w * math.cos(a))  # noqa: E731
        reg.poly([turn(inner, -half), turn(outer, 0.0), turn(inner, half)], L.INK)
    (x, y), (nx, ny) = L.on_pad(8.0, 23.4), L.on_pad(7.6, 16.4)
    stamped(reg, mark("snk_logo.svg"), at(x, y), (16.2, 4.2), L.INK)
    stamped(reg, mark("neogeo_logo.svg"), at(nx, ny), (21.4, 4.2), L.INK)
    for word, u, v in (("SELECT", 7.0, 7.5), ("START", 3.8, -15.8)):
        line(face, word, *L.on_pad(u, v), 2.5, font="ariali.ttf")
    for key, (x, y) in L.LETTERS.items():
        line(face, key.upper(), x, y, 3.8, font="arialbi.ttf")
    w, h, turn = L.PAD["pill"]
    a = math.radians(turn)
    for x, y in L.PILLS.values():                           # the gap round SELECT and START
        ends = [at(x + s * (w - h) / 2 * math.cos(a), y + s * (w - h) / 2 * math.sin(a)) for s in (-1, 1)]
        reg.line(ends, (5, 5, 6), h + 1.4)
        for end in ends:
            reg.circle(*end, h / 2 + 0.7, (5, 5, 6))
    for x, y in L.KEYS.values():
        reg.circle(*at(x, y), L.PAD["r"] + 0.7, (6, 6, 7))
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    for file, regions, places, tones in (("print", (lid(), name(), power(), front(), back()), L.SWATCHES, TONES), ("pad", (pad(),), L.PAD_SWATCHES, PAD_TONES)):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), (20, 20, 22))
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        path = os.path.join(out, f"neogeocd_{file}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
