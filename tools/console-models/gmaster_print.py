"""The Game Master's texture (gmaster.py builds the model): its face, its back, the sockets on its foot, the power switch on its top, the walls
round it, the cartridge's label side and plain swatches, all measured in gmaster_layout.py, and the `video` material's still, its LCD switched
off.

GAME MASTER is drawn from its measured strokes (gmaster_layout.LETTERS), as the scan it was measured on has no free licence; the other words are
set in Windows' fonts at their measured sizes. The cartridge's label is a made-up game's (tools/made-up-games): make that library first. Run it
with the system Python (Pillow, numpy and scipy):

    python tools/console-models/gmaster_print.py artifacts/made-up-games artifacts/gmaster
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gmaster_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from ds_lite_print import View  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
GROOVE, GLINT, FAINT = shade(C["case"], -0.5), shade(C["case"], 0.14), shade(C["case"], -0.16)
SEAM = 0.3                                       # half the width of the line where the two shells meet
WIDE = "arialbd.ttf"                             # the words on the case: a wide, bold sans, stretched to their measured size
MADE_UP = ("Gravel Kings (Europe)", "megadrive")


def view(name, colour="case"):
    return View(L.REGIONS[name], L.VIEWS[name], C[colour])


def stamp(v, ink, x0, x1, z0, z1, colour):
    """A mask, filling a box."""
    wide, high = round((x1 - x0) * v.reg.sx), round((z1 - z0) * v.reg.sy)
    at = tuple(round(c) for c in v.reg.p(*v.at(x0, z1)))
    v.reg.img.paste(colour + (255,), at, ink.resize((wide, high), Image.LANCZOS))


def word(v, text, x, z, wide, high, colour, font=WIDE, turned=False):
    """A word, its ink stretched to wide x high with its middle at (x, z)."""
    ink = Image.new("L", (260 * len(text) + 80, 420), 0)
    ImageDraw.Draw(ink).text((40, 60), text, font=ImageFont.truetype(FONTS + font, 220), fill=255)
    ink = ink.crop(ink.getbbox())
    stamp(v, ink.rotate(180) if turned else ink, x - wide / 2, x + wide / 2, z - high / 2, z + high / 2, colour)


def turned(points, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(x * c - z * s, x * s + z * c) for x, z in points]


def cross(arm, half):
    return [(sx * a, sz * b) for sx, sz, pairs in ((1, 1, ((arm, half), (half, half), (half, arm))), (-1, 1, ((half, arm), (half, half), (arm, half))), (-1, -1, ((arm, half), (half, half), (half, arm))),
                                                   (1, -1, ((half, arm), (half, half), (arm, half)))) for a, b in pairs]


# ---- The face --------------------------------------------------------------------------------------------------------------------

def speaker(v):
    s = L.SPEAKER
    for z, count in s["rows"]:
        for k in range(count):
            x = s["x"] - s["pitch"] * k
            v.dot(x, z - 0.1, s["r"] + 0.55, GLINT)
            v.dot(x, z + 0.1, s["r"] + 0.45, FAINT)
            v.dot(x, z, s["r"], C["dark"])


def creases(v):
    """The steps down to the wings: their shadow, wider as they deepen."""
    for name, line in L.CREASES.items():
        ends = L.CREASE_FOOT[name]
        points = line + [(ends[1], L.FRONT[0] + 0.7), (ends[0], 1.0)]
        for k, (p, q) in enumerate(zip(points, points[1:])):
            v.line([p, q], shade(C["case"], -0.34), 0.35 + 0.3 * min(1.0, k / 5))


def rings(v):
    """The gaps round the keys, and the D-pad's own marks: an arrow on each arm, moulded, and the dish's edge."""
    for x, z in (L.AB["a"], L.AB["b"]):
        v.dot(x, z, L.AB["r"] + 0.3, C["dark"])
    for x, z in (L.PINS["start"], L.PINS["select"]):
        v.dot(x, z, L.PINS["r"] + 0.45, C["dark"])
    d, (x, z) = L.DPAD, L.DPAD["at"]
    dark, light = shade(C["button"], -0.24), shade(C["button"], 0.2)
    for grow, tone in ((0.4, C["dark"]), (-0.1, C["button"])):
        v.reg.poly([v.at(x + p, z + q) for p, q in turned(cross(d["arm"] + grow, d["half"] + grow), d["turn"])], tone)
    for a in range(0, 360, 90):
        place = lambda p, q: v.at(*(o + w for o, w in zip((x, z), turned([(p, q)], a + d["turn"])[0])))  # noqa: B023, E731
        arrow = [(8.6, 0.0), (6.5, 2.1), (6.5, 1.15), (4.0, 1.15), (4.0, -1.15), (6.5, -1.15), (6.5, -2.1), (8.6, 0.0)]
        for shift, tone in ((-0.14, light), (0.0, dark)):
            v.reg.line([(p + shift, q - shift) for p, q in (place(*w) for w in arrow)], tone, 0.24)
    v.dot(x, z, d["dish"] + 0.12, shade(C["button"], -0.14))
    v.dot(x, z, d["dish"] - 0.12, C["button"])


def strokes(v):
    """GAME MASTER: its strokes in red, black round them."""
    scale = 40
    x0, x1, z0, z1 = -25.0, 27.0, 22.5, 31.0
    ink = Image.new("L", (round((x1 - x0) * scale), round((z1 - z0) * scale)), 0)
    d = ImageDraw.Draw(ink)
    for points, wide in L.LETTERS:
        path = [((x - x0) * scale, (z1 - z) * scale) for x, z in points]
        d.line(path, fill=255, width=round(wide * scale))
        for px, py in path[1:-1]:                                                 # the bends, filled
            r = wide * scale / 2
            d.ellipse([px - r, py - r, px + r, py + r], fill=255)
    near = ndimage.distance_transform_edt(np.asarray(ink) < 128)
    black = Image.fromarray((np.clip(L.OUTLINED * scale + 0.5 - near, 0, 1) * 255).astype(np.uint8))
    stamp(v, black, x0, x1, z0, z1, C["ink"])
    stamp(v, ink, x0, x1, z0, z1, C["red"])


def silver(v):
    """The band, and the panel in it: the two lines round the LCD, broken by the name."""
    v.reg.poly([v.at(x, z) for x, z in L.band_outline()], C["band"])
    (x0, x1), (z0, z1), r = L.PANEL["x"], L.PANEL["z"], L.PANEL["r"]
    v.box(x0 - 0.35, x1 + 0.35, z0 - 0.35, z1 + 0.35, shade(C["band"], 0.22), r=r + 0.35)
    v.box(x0 - 0.15, x1 + 0.15, z0 - 0.15, z1 + 0.15, C["dark"], r=r + 0.15)
    v.box(x0, x1, z0, z1, C["panel"], r=r)
    for line, tone in zip(L.LINES, (C["red"], C["ink"])):
        (x0, x1), (z0, z1), w = line["x"], line["z"], line["width"]
        v.box(x0, x1, z0, z1, None, r=line["r"], line=tone, width=w)
        v.box(*line["gap"], z0 - 0.1, z0 + w + 0.1, C["panel"])
    strokes(v)
    (x0, x1), (z0, z1) = L.WINDOW["x"], L.WINDOW["z"]
    v.box(x0 - 0.1, x1 + 0.1, z0 - 0.1, z1 + 0.1, C["well"])


def face():
    v = view("face")
    speaker(v)
    creases(v)
    rings(v)
    silver(v)
    for text, (x, z, wide, high) in L.WORDS.items():
        word(v, text, x, z, wide, high, C["white"])
    return v


# ---- The edges -------------------------------------------------------------------------------------------------------------------

def wheel(v, item):
    """A wheel in its slot, its rim ribbed, and its word."""
    (x0, x1), (y0, y1) = item["x"], item["y"]
    v.box(x0, x1, -y1, -y0, C["dark"], r=0.2)
    v.box(x0 + 0.5, x1 - 0.5, -y1 + 1.0, -y0, shade(C["wheel"], 0.12), r=0.2)
    for k in range(17):
        x = x0 + 1.0 + (x1 - x0 - 2.0) * k / 16
        v.line([(x, -y1 + 1.0), (x, -y0)], C["dark"], 0.28)
    word(v, item["word"], item["at"][0], -item["at"][1], item["wide"], 1.9, C["white"])


def foot():
    """The foot's middle, its front up: the wheels, the two sockets, the joint running through them."""
    v = view("foot")
    v.box(-49.0, 49.0, -L.JOINT - SEAM, -L.JOINT + SEAM, GROOVE)
    wheel(v, L.CONTRAST)
    wheel(v, L.VOLUME)
    (x0, x1), (y0, y1), (px, py) = L.DC["x"], L.DC["y"], L.DC["pin"]
    v.box(x0 - 0.25, x1 + 0.25, -y1 - 0.25, -y0, GROOVE, r=0.4)
    v.box(x0, x1, -y1, -y0, C["wheel"], r=0.2)
    v.dot(px, -py, 2.75, C["dark"])
    v.dot(px, -py + 0.5, 0.75, C["steel"])
    (x, y), r = L.PHONES["at"], L.PHONES["r"]
    v.dot(x, -y, L.PHONES["well"], GROOVE)
    v.dot(x, -y, L.PHONES["well"] - 0.3, FAINT)
    for d, tone in ((0.0, C["steel"]), (0.35, shade(C["steel"], 0.35)), (0.75, shade(C["steel"], -0.2)), (1.15, C["dark"])):
        v.dot(x, -y, r - d, tone)
    x, y, wide = L.PHONES["word"]
    word(v, "PHONE JACK", x, -y, wide, 1.9, C["white"])
    x, y, wide = L.DC["word"]
    word(v, "DC6V", x, -y, wide, 1.9, C["white"])
    polarity(v, x + wide / 2 + 0.9, -y)
    return v


def polarity(v, x, z):
    """The sign for a plug positive outside: a plus, a ring open to it, and a minus from its middle."""
    ink, w = C["white"], 0.32
    v.line([(x, z - 0.2), (x + 2.0, z - 0.2)], ink, w)
    v.line([(x + 1.0, z + 0.4), (x + 1.0, z + 1.7)], ink, w)
    v.line([(x + 0.35, z + 1.05), (x + 1.65, z + 1.05)], ink, w)
    v.line([(x + 3.0 + math.cos(math.radians(a)), z - 0.2 + math.sin(math.radians(a))) for a in range(70, 291, 20)], ink, w)
    v.dot(x + 3.0, z - 0.2, 0.35, ink)
    v.line([(x + 3.0, z - 0.2), (x + 5.2, z - 0.2)], ink, w)
    v.line([(x + 3.9, z + 1.05), (x + 5.2, z + 1.05)], ink, w)


def top():
    """The power switch, seen from above with the back up: its words read from behind."""
    v = view("top")
    v.box(28.8, 60.0, L.JOINT - SEAM, L.JOINT + SEAM, GROOVE)
    (x0, x1), (y0, y1) = L.POWER["x"], L.POWER["y"]
    v.box(x0, x1, y0, y1, C["dark"], r=0.2)
    for text, x, y, wide in (("POWER", (x0 + x1) / 2, 17.9, 9.0), ("ON", 37.3, 14.5, 3.9), ("OFF", 51.1, 14.5, 5.0)):
        word(v, text, x, y, wide, 1.8, C["white"], turned=True)
    return v


def wall():
    """The walls round the case, along them from the foot's middle, anticlockwise; up it, the face's side."""
    _, whole = L.perimeter(L.outline()[0])
    v = View(L.REGIONS["wall"], (0.0, whole, -L.WALL_Y[1], -L.WALL_Y[0]), C["case"])
    v.box(0.0, whole, -L.JOINT - SEAM, -L.JOINT + SEAM, GROOVE)
    return v


# ---- The back, seen from behind: across it runs from the right side to the left -------------------------------------------------

def back():
    v = view("back")
    (x0, x1), (z0, z1) = L.DOOR["x"], L.DOOR["z"]
    for way in (1, -1):
        v.line([(way * (x0 - 2.3), z1 - 1.8), (way * x0, z1), (way * x1, z1), (way * x1, z0), (way * x0, z0), (way * (x0 - 2.3), z0 - 1.8)], GROOVE, 0.55)
        for k in range(4):                                                        # the grip: three ribs and an arrow's head
            x = way * (62.5 - 2.1 * k)
            v.line([(x, 43.0), (x, 56.0)], FAINT, 0.35)
            v.line([(x + 0.3, 43.0), (x + 0.3, 56.0)], GLINT, 0.25)
        v.line([(way * 54.5, 43.0), (way * 49.0, 49.5), (way * 54.5, 56.0)], FAINT, 0.35)
    for x, z in L.SCREWS:
        v.dot(-x, z, 2.9, GROOVE)
        v.dot(-x, z, 2.6, C["dark"])
    x0, x1, z0, z1 = L.PLATE
    v.box(x0, x1, z0, z1, FAINT, r=1.0, line=GROOVE, width=0.35)
    for d, tone in ((0.12, GLINT), (-0.06, GROOVE)):
        word(v, "RATING: DC 6V", -3.2 - d, 26.6 + d, 20.5, 1.9, tone, "arial.ttf")
        word(v, "0.3 W MAX", 5.9 - d, 23.4 + d, 13.6, 1.9, tone, "arial.ttf")
        for z, pieces in ((27.1, ((8.4, 12.2),)), (26.1, ((8.4, 9.4), (9.8, 10.8), (11.2, 12.2)))):
            for a, b_ in pieces:
                v.line([(a - d, z + d), (b_ - d, z + d)], tone, 0.35)
    return v


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------

def label(game):
    """The cartridge's label side: ribs along its top, the label in its hollow, and its board's contacts below."""
    v = view("label", "cart")
    half, z0, z1 = L.CART["label"]
    w, _, h = L.CART["size"]
    for k in range(3):
        v.line([(-w / 2 + 6.0, h - 2.2 - 1.5 * k), (w / 2 - 6.0, h - 2.2 - 1.5 * k)], shade(C["cart"], 0.16), 0.35)
    size = round(2 * half * v.reg.sx), round((z1 - z0) * v.reg.sy)
    art = ImageOps.fit(game.keyart.convert("RGB"), size, Image.LANCZOS, centering=(0.5, 0.6)).convert("RGBA")
    k = min(size[0] * 0.86 / game.logo.width, size[1] * 0.42 / game.logo.height)
    logo = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
    art.alpha_composite(logo, ((size[0] - logo.width) // 2, round(size[1] * 0.05)))
    corners = Image.new("L", size, 0)
    ImageDraw.Draw(corners).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=2.4 * v.reg.sx, fill=255)
    v.reg.img.paste(art.convert("RGBA"), tuple(round(c) for c in v.reg.p(*v.at(-half, z1))), corners)
    bw, _, bh = L.CART["board"]
    v.box(-bw - 0.5, bw + 0.5, -bh - 0.5, 0.0, C["board"])
    for k in range(L.CART["pins"]):
        x = (2 * bw - 2.6) * (k / (L.CART["pins"] - 1) - 0.5)
        v.box(x - 0.8, x + 0.8, -bh + 0.5, 0.0, C["gold"])
    return v


# ---- The LCD ---------------------------------------------------------------------------------------------------------------------

def _shadow():
    """The panel's edge over the LCD: its shadow along the top and the left."""
    w, h = L.VIDEO
    down, across = np.arange(h)[:, None], np.arange(w)[None]
    return ((1 - 0.34 * np.exp(-down / 9.0)) * (1 - 0.20 * np.exp(-across / 7.0)))[..., None].astype(np.float32)


SHADOW = _shadow()
GAP = 0.3                                        # how much fainter the hairlines between its dots are than the dots


def _dots():
    """How much of each of the video's pixels is dot: full but for the hairline between two."""
    one = np.ones(L.SCALE, np.float32)
    one[-1] = 1 - GAP
    line = np.tile(one, L.LCD)
    return np.minimum(line[:, None], line[None])


DOTS = _dots()


def pane(ink, on):
    """The `video` material's picture: the LCD, from how dark each of its dots is (0 to 1), its ground cooler once it's on."""
    x, y = L.LCD_AT
    ground = np.array(rgb(L.LCD_OFF), np.float32) * (1 - on) + np.array(rgb(L.GROUND), np.float32) * on
    whole = np.empty((L.VIDEO[1], L.VIDEO[0], 3), np.float32)
    whole[:] = ground
    big = (np.repeat(np.repeat(ink, L.SCALE, 0), L.SCALE, 1) * DOTS)[..., None]
    size = L.LCD * L.SCALE
    whole[y:y + size, x:x + size] = ground * (1 - big) + np.array(rgb(L.INK), np.float32) * big
    return Image.fromarray(np.clip(whole * SHADOW + 0.5, 0, 255).astype(np.uint8))


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    game = S.made_up(*MADE_UP, made_up)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for v in (face(), back(), foot(), top(), wall(), label(game)):
        v.reg.paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 26, y - 26, x + 25, y + 25], fill=C[name])
    image.save(os.path.join(out, "gmaster_print.png"), optimize=True)
    pane(np.zeros((L.LCD, L.LCD), np.float32), 0.0).save(os.path.join(out, "gmaster_still.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
