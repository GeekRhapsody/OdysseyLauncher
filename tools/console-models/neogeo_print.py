"""The Neo Geo AES card's printing (neogeo_print.png, neogeo_stick.png), for the console theme's model (neogeo.py, neogeo_stick.py).

Two images, laid out as neogeo_layout.py says, each face in millimetres as the model's planar UVs map it. `print`: the console from
above with its panels' seams, the lettering again, larger, its front (the ports' panel, PHONES, VOLUME, the memory card's slot) and
its back, and swatches. `stick`: the stick from above, its lettering again, larger, and swatches. The parts are black: the light on
them, as the card is turned, is neogeo_layout.lit()'s, the same as in the model's vertex colours.

NEO-GEO is neogeo_logo.svg and SNK snk_logo.svg (Wikimedia Commons, public domain as text logos). Run it with the system Python
(Pillow, ImageMagick):

    python tools/console-models/neogeo_print.py <out folder>
"""

import functools
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neogeo_layout as L  # noqa: E402
from jaguar_print import Face  # noqa: E402
from n64_print import coverage  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402
from xbox_print import stamped, swatches  # noqa: E402

TONES = dict(body=L.SATIN, gloss=L.SATIN, dark=(4, 5, 7), gap=(8, 9, 11), under=(15, 16, 20), rubber=(24, 24, 26), metal=(168, 156, 104),
             deep=(11, 12, 15), button=(92, 92, 106))
STICK_TONES = dict(body=L.SATIN, gloss=L.SATIN, dark=(4, 5, 6), gap=(10, 11, 13), cable=(24, 25, 28), button=(100, 100, 115), ball=(82, 81, 94), shaft=(30, 30, 34))


@functools.lru_cache
def mark(svg):
    return coverage(svg, None, 400)


@functools.lru_cache
def words(text, font, tall=300):
    """A line of lettering as ink, cropped."""
    face = ImageFont.truetype(FONTS + font, tall)
    ink = Image.new("L", (round(face.getlength(text)) + tall, tall * 2), 0)
    ImageDraw.Draw(ink).text((tall // 2, tall // 2), text, font=face, fill=255)
    return ink.crop(ink.getbbox())


def lettering(face, places):
    """NEO-GEO and the three lines under it, each stretched to the size it is on the real one."""
    for name, ink, colour in (("name", mark("neogeo_logo.svg"), L.GOLD), ("max", words("MAX 330 MEGA", "ariblk.ttf"), L.INK), ("spec", words("PRO\u2013GEAR SPEC", "arial.ttf"), L.INK),
                              ("system", words("ADVANCED ENTERTAINMENT SYSTEM", "arial.ttf"), L.INK)):
        x, y, w, h = places[name]
        stamped(face.reg, ink, face.at(x, y), (w, h), colour)


def snk(face, place):
    x, y, w, h = place
    stamped(face.reg, mark("snk_logo.svg"), face.at(x, y), (w, h), L.INK)


def line(face, text, x, y, size, colour=L.INK, font="arial.ttf"):
    """A small line, size high, its middle at a point."""
    ink = words(text, font)
    stamped(face.reg, ink, face.at(x, y), (size * ink.width / ink.height, size), colour)


# ---- The console ---------------------------------------------------------------------------------------------------------------

def light_on(height):
    return lambda x, y: L.normal(height, x, y)


def console_top(region, view, coarse):
    return Face(region, view, None, light_on(L.surface), coarse=coarse, lit=L.lit)


def seams(face):
    """The panels' gaps: a dark line, its far edge catching the light."""
    half, back = L.INSERT
    slot = L.SLOT["front"], L.SLOT["back"]
    lines = [[(s * half, 0.0), (s * half, slot[0])] for s in (-1, 1)]
    lines.append([(-half, slot[1]), (-half, back), (half, back), (half, slot[1])])
    lines += [[(-154.0, 0.0), (-154.0, 57.4), (-128.0, 68.2), (-120.0, 66.6)], [(-106.0, 0.0), (-106.0, 49.4), (-102.6, 56.6)]]
    for shift, change, width in ((0.45, 0.24, 0.5), (0.0, -0.82, 0.85)):
        for points in lines:
            tone = face.tone(points[0][0], points[0][1] + 2.0)
            face.reg.line([face.at(x + shift, y + shift) for x, y in points], shade(tone, change), width)


def top():
    face = console_top(L.REGIONS["top"], L.TOP_VIEW, 150)
    seams(face)
    lettering(face, L.LETTERING)
    snk(face, L.SNK)
    line(face, "RESET", -127.4, 48.4, 2.7)
    line(face, "POWER", -127.6, 14.6, 2.6)
    line(face, "ON\u2013OFF", -127.6, 11.0, 2.6)
    line(face, "MEMORY CARD IN", 125.0, 11.0, 2.7)
    face.reg.poly([face.at(*p) for p in ((123.0, 8.7), (127.0, 8.7), (125.0, 5.9))], L.INK)
    return face.reg


def name():
    face = console_top(L.REGIONS["name"], L.NAME_VIEW, 40)
    lettering(face, L.LETTERING)
    return face.reg


def front():
    face = Face(L.REGIONS["front"], L.FRONT_VIEW, None, lambda x, z: (0.0, -1.0, 0.06), coarse=40, lit=lambda n, share: L.lit(n, share, L.FRONT))
    reg, at = face.reg, face.at
    base = face.tone(0.0, 14.0)
    dark, light = shade(base, -0.75), shade(base, 0.2)
    for x in (-154.0, -106.5, -87.0, 87.0):
        reg.line([at(x, 26.0), at(x, L.SEAM)], dark, 0.6)
    half, low = L.PANEL
    reg.line([at(-half, low + 1.0), at(half, low + 1.0)], dark, 0.7)
    reg.line([at(-half - 0.2, 0.0), at(-half - 0.2, 18.0)], dark, 0.7)
    reg.line([at(half + 0.2, 0.0), at(half + 0.2, 18.0)], dark, 0.7)
    a, b, z0, z1 = L.SLIDER["well"]
    reg.rect_(*at(a, z1), *at(b, z0), (5, 6, 7), 0.8)
    reg.rect_(*at(91.0, 13.0), *at(145.6, 9.5), dark)       # the memory card's slot
    reg.circle(*at(-25.4, 9.4), 3.7, shade(base, -0.4))
    reg.circle(*at(-25.4, 9.4), 3.0, light)
    reg.circle(*at(-25.4, 9.4), 1.7, (4, 4, 5))
    reg.rect_(*at(-5.0, 10.8), *at(22.4, 8.0), (5, 6, 7))
    reg.rect_(*at(16.0, 11.2), *at(19.2, 7.6), light)
    reg.rect_(*at(17.2, 11.2), *at(18.0, 7.6), L.INK)
    ink = shade(base, 0.22)
    for word, x, z in (("PHONES", -25.4, 15.0), ("VOLUME", 0.6, 14.0), ("1", -41.0, 12.0), ("2", 40.4, 12.0)):
        line(face, word, x, z, 2.4, ink)
    return reg


def back():
    """The back, as it is looked at: its left is the console's right."""
    _, x1, _, z1 = L.BACK_VIEW
    face = Face(L.REGIONS["back"], L.BACK_VIEW, None, lambda x, z: (0.0, -1.0, 0.06), share=lambda x, z: 1.1, coarse=40, lit=L.lit)
    reg, at = face.reg, lambda x, z: (x1 - x, z1 - z)  # noqa: E731
    base = face.tone(0.0, 20.0)
    dark, light = shade(base, -0.75), shade(base, 0.22)
    a, b, low, high = L.REAR["panel"]
    reg.rect_(*at(b, high), *at(a, low), shade(base, 0.06), 1.0, dark, 0.5)
    reg.line([at(b + 1.0, high), at(b + 1.0, L.SEAM)], dark, 1.6)
    x, z, r = L.REAR["av"]
    reg.circle(*at(x, z), r + 1.2, dark)
    reg.circle(*at(x, z), r - 0.6, (26, 27, 30), light, 0.4)
    for px, pz in ((0.0, 4.4), (0.0, 0.0), (0.0, -4.2), (3.6, 2.4), (-3.6, 2.4), (4.4, -1.0), (-4.4, -1.0), (2.6, -3.8), (-2.6, -3.8)):
        reg.circle(*at(x + px, z + pz), 0.75, (4, 4, 5))
    x, z, r = L.REAR["dc"]
    reg.circle(*at(x, z), r + 1.0, dark)
    reg.circle(*at(x, z), r - 1.0, (22, 23, 26))
    reg.circle(*at(x, z), 0.9, (196, 176, 104))
    font = ImageFont.truetype(FONTS + "arial.ttf", round(3.0 * reg.sx))
    for word, wx in (("A/V OUT", -109.0), ("DC IN", -139.6)):
        reg.draw.text(reg.p(*at(wx, 28.6)), word, font=font, fill=light, anchor="mm")
    return reg


# ---- The stick -------------------------------------------------------------------------------------------------------------------

def stick_light(n, share=1.0):
    return L.lit(n, share, lamps=L.STICK_LAMPS)


def stick_top():
    face = Face(L.STICK_REGIONS["top"], L.STICK_VIEW, None, light_on(L.bowl), coarse=150, lit=stick_light)
    ridge = [(-138.0 + 276.0 * k / 46, L.ridge(-138.0 + 276.0 * k / 46)[0] + 0.5) for k in range(47)]
    face.reg.line([face.at(*p) for p in ridge], shade(face.tone(0.0, 150.0), -0.8), 0.8)
    lettering(face, L.STICK_LETTERING)
    snk(face, L.STICK_SNK)
    for key, (x, y) in L.PADS.items():
        line(face, "PAD " + key.upper(), x, y, 2.5)
    for word, x in (("SELECT", -19.4), ("START", 18.2)):
        line(face, word, x, 152.6, 2.6)
    for x, y, _ in L.PILLS.values():                        # the gap round each
        w, h = L.PILL["size"]
        (px, py) = face.at(x, y)
        face.reg.rect_(px - w / 2 - 0.9, py - h / 2 - 1.4, px + w / 2 + 0.9, py + h / 2 + 1.4, (6, 6, 7), h / 2)
    return face.reg


def stick_name():
    face = Face(L.STICK_REGIONS["name"], L.STICK_NAME_VIEW, None, light_on(L.stick_top), coarse=30, lit=stick_light)
    lettering(face, L.STICK_LETTERING)
    return face.reg


def main(out):
    os.makedirs(out, exist_ok=True)
    for file, regions, places, tones in (("print", (top(), front(), back(), name()), L.SWATCHES, TONES), ("stick", (stick_top(), stick_name()), L.STICK_SWATCHES, STICK_TONES)):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), (20, 20, 22))
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        path = os.path.join(out, f"neogeo_{file}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
