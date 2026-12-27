"""The Nintendo 3DS's printing, for the console theme's model (tools/console-models/n3ds.py).

Three images, their regions as n3ds_layout.py places them, each in millimetres as the model's planar UVs map it. n3ds_print.png: the
lower face (SELECT, HOME and START under the touch screen, POWER, the microphone's hole) and the lid's black one (the speakers' holes,
the camera, OFF and the 3D slider's wedge), and swatches. n3ds_parts.png: the case's front (the lights and their marks, the strap's holes), its sides (the volume and wireless sliders, the SD card's door) and back (the metal strip with the card's slot
and the stylus), its underside, the lid's back and the darkening up its sides, the keys' letters, the 3D mark, and swatches.
n3ds_still.png: the video's first frame, both screens off. The logo underneath is Wikimedia Commons' 3ds_logo.svg (nintendo_3ds_logo.png: CC0,
kept as a picture, its drawing being 1.2 MB); the small print there is left as bars. Run it with the system Python (Pillow, numpy, ImageMagick):

    python tools/console-models/n3ds_print.py artifacts/made-up-games <out folder>
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n3ds_layout as L  # noqa: E402
from dreamcast_print import mask, stamp  # noqa: E402
from ds_lite_print import View  # noqa: E402
from n3ds_screens import Screens  # noqa: E402
from retro_pc_print import shade  # noqa: E402

AQUA, PALE, BLACK = L.AQUA, L.PALE, (27, 29, 33)
INK, SEAM, HOLE = (226, 242, 248), (12, 60, 82), (10, 14, 18)
METAL, CHROME = (150, 146, 142), (166, 169, 176)
FONT = "C:/Windows/Fonts/GILB____.TTF"
TONES = dict(face=AQUA, well=(20, 84, 112), deep=(10, 40, 54), ledge=(14, 66, 90), facet=L.DEEP, seam=SEAM, black=(15, 16, 19), pit=(9, 10, 12), rubber=(40, 42, 46), foot=(20, 92, 114))
PART_TONES = dict(pale=PALE, mid=AQUA, navy=(12, 34, 46), aqua=AQUA, black=BLACK, pad=(204, 207, 216), pad_side=(172, 175, 187), chrome=CHROME, blue=(84, 160, 255), dark=HOLE,
                  metal=METAL, seam=SEAM, key=(44, 166, 196), ring=(74, 78, 86))
RISE = ((0.0, (30, 130, 156)), (22.0, (24, 110, 136)), (46.0, (17, 74, 94)), (60.0, (12, 38, 52)), (69.0, (9, 22, 31)))         # the lid's colour up it: v, tone


class Plate(View):
    """A region in millimetres whose words are cut to a width."""

    def cut(self, text, x, y, wide, tall, colour=INK, font=FONT):
        """A word, its left end at x and its middle at height y, as wide and as tall as given."""
        ink = Image.new("L", (2000, 420), 0)
        ImageDraw.Draw(ink).text((40, 60), text, font=ImageFont.truetype(font, 220), fill=255)
        ink = ink.crop(ink.getbbox())
        self.ink(ink, x, y, wide, tall, colour)

    def ink(self, ink, x, y, wide, tall, colour):
        reg = self.reg
        ink = ink.resize((max(1, round(wide * reg.sx)), max(1, round(tall * reg.sy))), Image.LANCZOS)
        px, py = reg.p(*self.at(x, y))
        reg.img.paste(Image.new("RGBA", ink.size, colour + (255,)), (round(px), round(py - ink.height / 2)), ink)

    def poly(self, points, colour):
        self.reg.poly([self.at(*p) for p in points], colour)


def drawn(size, draw):
    """A mark drawn four times over: draw(d, size)."""
    ink = Image.new("L", (size, size), 0)
    draw(ImageDraw.Draw(ink), size)
    return ink


def power_mark(d, s):
    d.arc([s * 0.1, s * 0.12, s * 0.9, s * 0.92], -62, 242, fill=255, width=round(s * 0.13))
    d.rounded_rectangle([s * 0.435, 0, s * 0.565, s * 0.52], s * 0.06, fill=255)


def plug_mark(d, s):
    for x in (0.3, 0.6):
        d.rectangle([s * x, 0, s * (x + 0.12), s * 0.3], fill=255)
    d.rounded_rectangle([s * 0.2, s * 0.22, s * 0.8, s * 0.72], s * 0.12, fill=255)
    d.rectangle([s * 0.43, s * 0.6, s * 0.57, s], fill=255)


def house_mark(d, s):
    d.polygon([(s * 0.5, 0), (s, s * 0.46), (s * 0.86, s * 0.46), (s * 0.86, s), (s * 0.14, s), (s * 0.14, s * 0.46), (0, s * 0.46)], fill=255)
    d.rectangle([s * 0.38, s * 0.5, s * 0.62, s * 0.74], fill=0)


def lower():
    view = Plate(L.REGIONS["lower"], L.LOWER_VIEW, AQUA)
    f = L.FRAME
    view.box(-f["half"] + 0.2, f["half"] - 0.2, L.STRIP - 0.16, L.STRIP + 0.16, L.DEEP)
    for name, (x, wide, y) in L.WORDS.items():
        view.cut(name.upper(), x, y, wide, 1.75)
    x0, x1, y = L.HOUSE
    view.ink(drawn(400, house_mark), x0, y + 0.1, x1 - x0, x1 - x0, INK)
    view.box(27.2, 28.4, 0.8, 1.4, HOLE)                             # the microphone
    return view.reg


def gloss_at(v):
    """The black face's tone at height v up it: a little lighter towards its free edge, as it mirrors the room."""
    t = min(1.0, max(0.0, v / 66.0))
    return tuple(round(p + (q - p) * t) for p, q in zip((20, 22, 26), (40, 43, 50)))


def upper():
    view = Plate(L.REGIONS["upper"], L.UPPER_VIEW, BLACK)
    for k in range(140):
        view.box(-L.HALF, L.HALF, k / 2, k / 2 + 0.6, gloss_at(k / 2))
    d, s, k = L.LID, L.SPEAKERS, L.CAMERA
    wall = L.HALF - d["wall"]
    for way in (1, -1):
        view.box(*sorted((way * (wall + 0.05), way * L.HALF)), 0.0, 80.0, (15, 16, 19))
        for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            x, v = way * s["x"] + a * s["step"], s["v"] + b * s["step"]
            view.dot(x, v, s["r"] + 0.16, (46, 48, 53))
            view.dot(x, v, s["r"], (4, 4, 6))
        view.box(*sorted((way * (L.HINGE["seam"] - 0.6), way * (wall + 0.2))), 0.0, d["tab"], AQUA)
    view.box(-L.HALF, L.HALF, d["v"][1] - d["wall"] + 0.05, 80.0, (15, 16, 19))
    for r, tone in ((k["r"], (92, 94, 98)), (k["r"] - 0.5, (70, 72, 76)), (1.15, (30, 31, 35)), (0.6, (12, 12, 15))):
        view.dot(0.0, k["v"], r, tone)
    view.dot(-0.35, k["v"] + 0.4, 0.22, (170, 176, 188))
    x0, x1, v = L.OFF_WORD
    view.cut("OFF", x0, v, x1 - x0, 1.6, (232, 234, 236), "C:/Windows/Fonts/GIL_____.TTF")
    view.poly(L.WEDGE, (232, 234, 236))
    return view.reg


def layers(name, view_):
    """A side of the case: the base, and the middle over it, the line between them."""
    view = Plate(L.PARTS[name], view_, PALE)
    view.box(view_[0] - 1, view_[1] + 1, L.SEAM, 20.0, AQUA)
    view.box(view_[0] - 1, view_[1] + 1, L.SEAM - 0.12, L.SEAM + 0.22, SEAM)
    return view


def front():
    view = layers("front", L.FRONT_VIEW)
    w, s = L.LIGHTS, L.STRAPS
    (a, b), z = w["half"], w["z"]
    for name, mark in (("power", power_mark), ("charge", plug_mark)):
        x = w[name]
        view.box(x - a, x + a, z - b, z + b, (24, 30, 38), r=0.2)
        view.ink(drawn(400, mark), x - 1.05, w["marks"], 2.1, 2.3, (232, 248, 252))
    (a, b) = s["half"]
    for way in (1, -1):
        view.box(way * s["x"] - a, way * s["x"] + a, s["z"] - b, s["z"] + b, HOLE, r=0.2)
    return view.reg


def left():
    """Seen from the left: the back at its left end, so along it runs DEPTH - y."""
    view, y = layers("left", L.SIDE_VIEW), lambda v: L.DEPTH - v
    v, c = L.VOLUME, L.CARD_DOOR
    view.box(y(v["y"][1]), y(v["y"][0]), *v["z"], (12, 58, 80), r=0.25)
    k0, k1 = y(v["knob"][1]), y(v["knob"][0])
    view.box(k0, k1, v["z"][0] + 0.25, v["z"][1] - 0.25, (92, 196, 226), r=0.2)
    view.box((k0 + k1) / 2 - 0.25, (k0 + k1) / 2 + 0.25, v["z"][0] + 0.25, v["z"][1] - 0.25, SEAM)
    for at in c["y"]:
        view.box(y(at) - 0.14, y(at) + 0.14, 0.0, L.SEAM, SEAM)
    at, r = c["notch"]
    view.reg.draw.pieslice(view.reg.box(*view.at(y(at) - r, L.SEAM + r), *view.at(y(at) + r, L.SEAM - r)), 180, 360, fill=(12, 58, 80, 255))
    at, wide, z = c["word"]
    dark = shade(PALE, -0.42)
    view.cut("SD CARD", y(at) - wide / 2, z, wide, 1.9, dark)
    x = y(c["mark"])
    view.box(x - 1.3, x + 1.3, z - 1.6, z + 1.4, None, r=0.3, line=dark, width=0.3)
    for k in (-0.7, 0.0, 0.7):
        view.box(x + k - 0.18, x + k + 0.18, z + 0.2, z + 1.1, dark)
    return view.reg


def right():
    view, w = layers("right", L.SIDE_VIEW), L.WIRELESS
    view.box(*w["y"], *w["z"], (12, 58, 80), r=0.25)
    k0, k1 = w["knob"]
    view.box(k0, k1, w["z"][0] + 0.25, w["z"][1] - 0.25, (92, 196, 226), r=0.2)
    for k in range(3):
        x = k0 + (k1 - k0) * (0.27 + 0.23 * k)
        view.poly([(x - 0.4, 11.4), (x + 0.5, 10.8), (x - 0.4, 10.2)], SEAM)
    view.box(w["light"] - 0.85, w["light"] + 0.85, 10.0, 11.7, (24, 30, 38), r=0.2)
    return view.reg


def back():
    """Seen from behind: R at its left end. The metal strip, the mains socket, the card's slot, the stylus's end, the infrared window."""
    view, r = layers("back", L.FRONT_VIEW), L.REAR
    (z0, z1), dark = r["z"], (22, 22, 24)
    view.box(-r["half"], r["half"], z0, z1, METAL)
    for x in (-50.0, 50.0):
        view.box(x - 0.9, x + 0.9, 7.6, 9.6, dark, r=0.2)
    for x in (-45.6, -36.0):
        view.box(x - 1.0, x + 1.0, 6.4, 9.6, (208, 170, 96), r=0.3)
    view.box(-43.6, -38.0, 5.6, 10.2, dark, r=0.6)
    view.box(-19.5, 19.5, 6.6, 11.4, (10, 10, 12), r=0.4)
    view.poly([(-19.5, 6.8), (-12.0, 6.6), (-7.0, 4.4), (7.0, 4.4), (12.0, 6.6), (19.5, 6.8)], (10, 10, 12))
    s = L.STYLUS
    view.dot(-s["x"], s["z"], s["r"] + 0.5, (70, 68, 66))
    view.dot(-s["x"], s["z"], s["r"], (18, 18, 20))
    view.box(-s["x"] - s["r"], -s["x"] + s["r"], z0, s["z"], (18, 18, 20))
    view.box(37.0, 45.0, 6.2, 9.8, (14, 10, 14), r=0.3)
    return view.reg


def tone_at(v):
    """The lid's colour at height v up it."""
    for (v0, a), (v1, b) in zip(RISE, RISE[1:]):
        if v <= v1:
            t = max(0.0, (v - v0) / (v1 - v0))
            return tuple(round(p + (q - p) * t) for p, q in zip(a, b))
    return RISE[-1][1]


def rising(view, low, high, x0, x1):
    steps = 260
    for k in range(steps):
        v = low + (high - low) * k / steps
        view.box(x0, x1, v, v + (high - low) / steps + 0.1, tone_at(v))


def lid():
    """Its back, seen from behind: darker towards its free edge, the two cameras near it."""
    v1, tab = L.LID["v"][1], -1.5
    view = Plate(L.PARTS["lid"], (0.0, 2 * L.HALF, tab, v1), AQUA)
    rising(view, tab, v1, -1.0, 2 * L.HALF + 1.0)
    e = L.EYES
    for way in (1, -1):
        for r, tone in ((e["r"], (4, 8, 12)), (e["r"] - 0.45, (56, 62, 70)), (e["r"] - 0.9, (20, 22, 26)), (0.7, (6, 6, 9))):
            view.dot(L.HALF + way * e["x"], e["v"], r, tone)
    view.dot(L.HALF - e["x"] - 6.0, e["v"], 0.4, (6, 10, 14))
    return view.reg


def rise():
    view = Plate(L.PARTS["rise"], (0.0, 1.0, 0.0, L.LID["v"][1]), AQUA)
    rising(view, 0.0, L.LID["v"][1], -0.1, 1.1)
    return view.reg


def under():
    """Its underside as it's read, the hinge at the top."""
    w, h = 2 * L.HALF, L.DEPTH
    view = Plate(L.PARTS["under"], (0.0, w, 0.0, h), PALE)
    ink = shade(PALE, 0.55)
    stamp(view.reg, mask("nintendo_3ds_logo.png", 280), w / 2, 23.0, 5.2, ink)
    for k, wide in enumerate((62, 70, 66, 48)):
        view.box(w / 2 - wide / 2, w / 2 + wide / 2, h - 32.6 - k * 2.6, h - 31.6 - k * 2.6, ink)
    view.box(w / 2 - 6.0, w / 2 + 6.0, 24.6, 27.8, None, r=1.6, line=ink, width=0.4)
    view.box(w / 2 - 19.0, w / 2 + 19.0, 13.0, 18.6, (226, 230, 230), r=0.3)
    view.box(4.0, w - 4.0, 4.0, 63.5, None, r=1.6, line=shade(PALE, -0.3), width=0.35)
    for x in (13.0, 33.0, 101.0, 121.0):
        view.dot(x, 60.0, 1.7, shade(PALE, -0.45))
    return view.reg


def letter(name):
    r = L.KEY["r"]
    view = Plate(L.PARTS["key_" + name], (-r, r, -r, r), PART_TONES["key"])
    wide = dict(a=2.9, b=2.1, x=2.6, y=2.6)[name]
    view.cut(name.upper(), -wide / 2, 0.05, wide, 2.75, font="C:/Windows/Fonts/GIL_____.TTF")
    return view.reg


def power():
    h = L.POWER["half"]
    view = Plate(L.PARTS["power"], (-h, h, -h, h), PART_TONES["key"])
    view.ink(drawn(400, power_mark), -1.3, 0.0, 2.6, 2.6, INK)
    return view.reg


def dpad():
    a, (far, long, wide) = L.DPAD["arm"], L.DPAD["dash"]
    view = Plate(L.PARTS["dpad"], (-a, a, -a, a), PART_TONES["key"])
    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        view.box(x * far - (long if x else wide) / 2, x * far + (long if x else wide) / 2, y * far - (long if y else wide) / 2, y * far + (long if y else wide) / 2, INK, r=wide / 2 - 0.01)
    return view.reg


def three_d():
    half = (L.THREE_D[1] - L.THREE_D[0]) / 2 + 0.3
    view = Plate(L.PARTS["three_d"], (-half - L.MARGIN, half + L.MARGIN, -1.2 - L.MARGIN, 1.2 + L.MARGIN), gloss_at(L.THREE_D[2]))
    view.cut("3D", -half + 0.3, 0.0, 2 * half - 0.6, 1.7, (60, 255, 70), "C:/Windows/Fonts/segoeuib.ttf")
    return view.reg


def sheet(regions, swatches, tones, ground):
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), ground)
    for region in regions:
        region.paste(image)
    draw = ImageDraw.Draw(image)
    for name, (x, y) in swatches.items():
        draw.rectangle([x - 14, y - 14, x + 13, y + 13], fill=tones[name])
    return image


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    parts = [front(), back(), left(), right(), lid(), under(), power(), dpad(), rise(), three_d()] + [letter(n) for n in L.KEYS]
    sheets = dict(print=sheet([lower(), upper()], L.SWATCHES, TONES, AQUA), parts=sheet(parts, L.PART_SWATCHES, PART_TONES, PALE), still=Screens(made_up).frame(0))
    for name, image in sheets.items():
        path = os.path.join(out, f"n3ds_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
