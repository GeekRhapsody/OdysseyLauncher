"""The Gamate's texture (gamate.py builds the model): its face, its back, the top of the screen's section, the walls round the grips, the
game card's two sides and plain swatches, all measured in gamate_layout.py, and the `video` material's still, its LCD switched off.

GAMATE is Wikimedia Commons' Gamate_Logo.svg (gamate_logo.svg, public domain as a text logo), its letters set as far apart as on the
console; the other words are set in Windows' and Office's fonts at their measured sizes. The card's label is a made-up game's
(tools/made-up-games): make that library first. Run it with the system Python (Pillow, numpy, scipy and ImageMagick):

    python tools/console-models/gamate_print.py artifacts/made-up-games artifacts/gamate
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamate_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from ds_lite_print import View  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
GROOVE, GLINT = shade(C["case"], -0.42), shade(C["case"], 0.16)
MADE_UP = ("Sandstorm Lancer (Europe)", "megadrive")


def view(name, colour="case"):
    return View(L.REGIONS[name], L.VIEWS[name], C[colour])


def stamp(v, ink, x0, x1, z0, z1, colour):
    """A mask, filling a box."""
    wide, high = round((x1 - x0) * v.reg.sx), round((z1 - z0) * v.reg.sy)
    at = tuple(round(c) for c in v.reg.p(*v.at(x0, z1)))
    v.reg.img.paste(colour + (255,), at, ink.resize((wide, high), Image.LANCZOS))


def word(v, text, font, x, z, wide, high, colour, turned=False):
    """A word, its ink stretched to wide x high with its middle at (x, z)."""
    ink = Image.new("L", (260 * len(text) + 80, 420), 0)
    ImageDraw.Draw(ink).text((40, 60), text, font=ImageFont.truetype(FONTS + font, 220), fill=255)
    ink = ink.crop(ink.getbbox())
    stamp(v, ink.rotate(180) if turned else ink, x - wide / 2, x + wide / 2, z - high / 2, z + high / 2, colour)


def moulded(v, text, x, z, wide, high, turned=False):
    """A word moulded in the plastic: its lit side, then its shaded one."""
    d = -0.12 if turned else 0.12
    word(v, text, "arial.ttf", x - d, z + d, wide, high, GLINT, turned)
    word(v, text, "arial.ttf", x + d / 2, z - d / 2, wide, high, shade(C["case"], -0.2), turned)


# ---- The face --------------------------------------------------------------------------------------------------------------------

def speaker(v):
    s = L.SPEAKER
    for i in range(s["cols"]):
        for j in range(s["rows"]):
            x, z = s["x"] + s["pitch"][0] * i, s["z"] - s["pitch"][1] * j
            v.dot(x, z - 0.1, s["r"] + 0.45, GLINT)
            v.dot(x, z + 0.1, s["r"] + 0.4, shade(C["case"], -0.22))
            v.dot(x, z, s["r"], shade(C["case"], -0.34) if (i, j) in s["blind"] else C["dark"])


def keys(v):
    (ax, az), (bx, bz), r = L.AB["a"], L.AB["b"], L.AB["band"]
    turn = math.degrees(math.atan2(az - bz, ax - bx))
    for grow, tone in ((0.0, GLINT), (-0.28, shade(C["case"], -0.2)), (-0.5, shade(C["case"], -0.05))):
        v.reg.poly([v.at(x + (r + grow) * math.cos(math.radians(turn + side + a)), z + (r + grow) * math.sin(math.radians(turn + side + a)))
                    for (x, z), side in (((ax, az), -90), ((bx, bz), 90)) for a in range(0, 181, 9)], tone)
    for x, z in ((ax, az), (bx, bz)):
        v.dot(x, z, L.AB["r"] + 0.28, C["dark"])
    for text, (x, z, wide) in L.WORDS.items():
        moulded(v, text, x, z, wide, 2.15 if len(text) > 1 else 2.7)


def pad(v):
    """The D-pad's own marks: an arrow on each arm and the dot in the middle, moulded."""
    (x, z), dark, light = L.DPAD["at"], shade(C["yellow"], -0.16), shade(C["yellow"], 0.25)
    v.dot(x, z, L.DPAD["r"] + 0.35, C["yellow"])
    for k in range(4):
        c, s = math.cos(math.pi / 2 * k), math.sin(math.pi / 2 * k)
        place = lambda a, b: v.at(x + a * c - b * s, z + a * s + b * c)  # noqa: E731
        v.reg.poly([place(10.0, 0.0), place(8.0, 1.25), place(8.0, -1.25)], dark)
        v.reg.poly([place(9.5, 0.0), place(8.3, 0.75), place(8.3, -0.75)], light)
    v.dot(x, z, 1.0, dark)
    v.dot(x - 0.1, z + 0.1, 0.8, light)


def glass(v):
    """The black glass: the red line, broken by DOT MATRIX LCD and GAMATE."""
    f, (z0, z1) = L.FRAME, L.FRAME["z"]
    v.reg.poly([v.at(x, z) for x, z in L.lens(0.3)], GROOVE)
    v.reg.poly([v.at(x, z) for x, z in L.lens()], C["lens"])
    w = f["width"] / 2
    v.box(-f["half"] - w, f["half"] + w, z0 - w, z1 + w, C["red"], r=f["r"] + w)
    v.box(-f["half"] + w, f["half"] - w, z0 + w, z1 - w, C["lens"], r=f["r"] - w)
    for (x0, x1), z in zip(f["gaps"], (z1, z0)):
        v.box(x0, x1, z - 1.0, z + 1.0, C["lens"])
    d = L.DOT_MATRIX
    word(v, "DOT MATRIX LCD", "TCB_____.TTF", sum(d["x"]) / 2, d["z"], d["x"][1] - d["x"][0], d["height"], C["lime"])
    name(v)


def letters():
    """GAMATE's six letters, left to right, each its own mask."""
    ink = np.asarray(mask("gamate_logo.svg", 400))
    marks, count = ndimage.label(ink > 40)
    if count != 6:
        raise ValueError(f"gamate_logo.svg: {count} letters, not 6")
    return [Image.fromarray(np.where(marks[box] == k + 1, ink[box], 0).astype(np.uint8)) for box, k in sorted(((box, k) for k, box in enumerate(ndimage.find_objects(marks))), key=lambda found: found[0][1].start)]


def name(v):
    (z0, z1), (x, z, r) = L.NAME["z"], L.NAME["registered"]
    for ink, (x0, x1) in zip(letters(), L.NAME["letters"]):
        stamp(v, ink, x0, x1, z0, z1, C["name"])
    v.dot(x, z, r, C["name"])
    v.dot(x, z, r - 0.17, C["lens"])
    word(v, "R", "arialbd.ttf", x, z, 0.7, 0.85, C["name"])


def face():
    v = view("face")
    speaker(v)
    keys(v)
    pad(v)
    glass(v)
    return v


# ---- The edges -------------------------------------------------------------------------------------------------------------------

def slotted(v, x0, x1, y0, y1, ribs):
    """A wheel in its slot, its rim ribbed."""
    v.box(x0, x1, y0, y1, C["dark"], r=0.3)
    v.box(x0 + 0.6, x1 - 0.6, y0 + 0.5, y1 - 0.7, C["knob"], r=0.3)
    for k in range(ribs):
        x = x0 + 1.2 + (x1 - x0 - 2.4) * k / (ribs - 1)
        v.line([(x, y0 + 0.5), (x, y1 - 0.7)], C["dark"], 0.25)


def top():
    v = view("top")
    v.line([(-42.5, L.JOINT), (42.5, L.JOINT)], GROOVE, 0.5)
    c = L.CONTRAST
    (y0, y1), (half, s0, s1) = c["y"], c["slot"]
    v.box(-c["half"], c["half"], y0, y1, GROOVE)
    v.box(-c["half"] + 0.35, c["half"], y0, y1 - 0.5, shade(C["case"], -0.1))
    slotted(v, -half, half, s0, s1, 13)
    moulded(v, "CONTRAST", 0.0, c["word"], 11.6, 1.7)
    return v


def wall():
    """The walls round the grips, along them from the foot's middle, anticlockwise; up it, the face's side."""
    s, whole = L.perimeter(L.grips())
    v = View(L.REGIONS["wall"], (0.0, whole, -L.WALL_Y[1], -L.WALL_Y[0]), C["case"])
    v.line([(0.0, -L.JOINT), (whole, -L.JOINT)], GROOVE, 0.5)
    up = lambda *xs: sorted(L.along(x, True) for x in xs)  # noqa: E731
    foot = lambda *xs: sorted(L.along(x, False) for x in xs)  # noqa: E731
    sw, k = L.SWITCH, L.CONNECTOR
    for (x0, x1, y), text, wide in ((sw["label"], "◀ ON·OFF ▶", 11.5), (k["label"], "EXT. CONNECTOR", 17.5)):
        a, b = up(x0, x1)
        v.box(a, b, -L.JOINT, -y, None, r=1.0, line=shade(C["case"], -0.2), width=0.3)
        word(v, text, "seguisym.ttf" if "◀" in text else "arial.ttf", (a + b) / 2, -(y + L.JOINT - 0.5) / 2, wide, 1.7, shade(C["case"], -0.24), True)
    a, b = up(*sw["x"])
    v.box(a, b, -sw["y"][1], -sw["y"][0], C["dark"], r=0.3)
    a, b = up(*k["x"])
    v.box(a, b, -k["y"][1], -k["y"][0], GROOVE, r=0.8)
    v.box(a + 0.35, b - 0.35, -k["y"][1] + 0.35, -k["y"][0] - 0.35, C["case"], r=0.6)
    for jack, rings in ((L.PHONES, ((0.0, C["brass"]), (1.15, C["dark"]))), (L.DC, ((0.0, C["dark"]), (1.75, C["steel"])))):
        for d, tone in rings:
            v.dot(foot(jack["x"])[0], -jack["y"], jack["r"] - d, tone)
    a, b = foot(36.5, 63.5)
    v.box(a, b, -22.6, -L.JOINT, None, r=1.0, line=shade(C["case"], -0.2), width=0.3)
    moulded(v, "PHONES", foot(L.PHONES["x"])[0], -19.6, 9.4, 1.9)
    moulded(v, "DC 6V", foot(L.DC["x"])[0], -19.6, 6.6, 1.9)
    v.line([(0.0, -L.JOINT), (foot(38.0)[0], -L.JOINT)], GROOVE, 0.5)
    a, b = foot(*L.VOLUME["x"])
    slotted(v, a, b, -L.VOLUME["y"][1], -L.VOLUME["y"][0], 13)
    moulded(v, "VOL", (a + b) / 2 - 2.0, -17.4, 5.2, 1.9)
    v.reg.poly([v.at((a + b) / 2 + 1.6, -18.3), v.at((a + b) / 2 + 6.2, -18.3), v.at((a + b) / 2 + 6.2, -16.4)], shade(C["case"], -0.2))
    return v


# ---- The back, seen from behind: across it runs from the right side to the left -------------------------------------------------

RATING = (("MODEL NO. G1002", 19.0), ("RATING: DC 6V", 16.0), ("BATTERY: SUM-3 (AA,R6)X4", 29.0), ("Complies with the limits for a Class", 37.5), ("B computing device pursuant to", 34.2),
          ("Subpart J of Part 15 of FCC Rules.", 36.0))


def back():
    v = view("back")
    (x0, x1), (z0, z1) = L.DOORS["x"], L.DOORS["z"]
    for way in (1, -1):
        v.line([(way * x1, z1), (way * x0, z1), (way * x0, z0), (way * x1, z0)], GROOVE, 0.55)
        v.line([(way * 57.2, 41.5), (way * 63.4, 50.0), (way * 57.2, 58.5), (way * 57.2, 41.5)], GROOVE, 0.4)
        for k in range(5):
            x = way * (51.2 + 1.3 * k)
            v.line([(x, 41.5), (x, 58.5)], GROOVE, 0.5)
            v.line([(x + 0.4, 41.5), (x + 0.4, 58.5)], GLINT, 0.3)
    for x, z in L.SCREWS:
        v.dot(-x, z, 2.5, GROOVE)
        v.dot(-x, z, 2.2, C["dark"])
    for x0, x1, z0, z1 in (L.SERIAL, L.PLATE):
        v.box(x0, x1, z0, z1, None, line=GROOVE, width=0.35)
    left, high = L.PLATE[0] + 1.5, L.PLATE[3]
    for k, (text, wide) in enumerate(RATING):
        moulded(v, text, left + wide / 2, high - 1.9 - 2.55 * k, wide, 1.55)
    moulded(v, "MADE IN TAIWAN", L.PLATE[1] - 7.8, L.PLATE[2] + 1.5, 12.4, 1.2)
    return v


# ---- The game card ---------------------------------------------------------------------------------------------------------------

def label(game):
    """The card's label side: the finger grip, the label, and the board with its two rows of contacts."""
    v = view("label", "card")
    half, z0, z1 = L.CARD["label"]
    low, lit = shade(C["card"], -0.35), shade(C["card"], 0.2)
    for k in range(9):
        v.line([(-half, 77.0 + 0.9 * k), (half, 77.0 + 0.9 * k)], low, 0.35)
    for way in (1, -1):
        v.reg.poly([v.at(way * 19.0 + a, b) for a, b in ((-2.3, 84.5), (2.3, 84.5), (2.3, 81.2), (4.0, 81.2), (0.0, 77.2), (-4.0, 81.2), (-2.3, 81.2))], lit)
    v.reg.poly([v.at(5.9 * math.cos(math.pi * k / 20), 77.3 + 5.9 * math.sin(math.pi * k / 20)) for k in range(21)], low)
    band = L.CARD["band"]
    a, b, c, d = (*v.reg.p(*v.at(-half, band)), *v.reg.p(*v.at(half, z0)))
    v.reg.img.paste(ImageOps.fit(game.keyart.convert("RGB"), (round(c - a), round(d - b)), Image.LANCZOS, centering=(0.5, 0.75)), (round(a), round(b)))
    v.box(-half, half, band, z1, (196, 208, 200))
    for way in (1, -1):
        for x in (23.6, 21.0):
            v.line([(way * x, band + 0.4), (way * (x - 2.6), (band + z1) / 2), (way * x, z1 - 0.4)], (150, 200, 40), 1.0)
    word(v, "SANDSTORM LANCER", "TCB_____.TTF", 0.0, (band + z1) / 2, 32.0, 3.1, (62, 70, 74))
    star(v, -18.0, 36.6)
    bh, b0, b1 = L.CARD["board"]
    v.box(-bh, bh, b0, b1, (14, 20, 20))
    for z, shift in ((L.CARD["contacts"][0], 0.0), (L.CARD["contacts"][1] + 0.5, 1.25)):
        for k in range(19):
            x = -23.2 + 2.5 * k + shift
            v.box(x - 0.62, x + 0.62, z - 1.35, z + 1.35, C["gold"], r=0.55)
    return v


def star(v, x, z):
    """The six-pointed star with the console's name that every label has."""
    for r, tone in ((4.3, (62, 84, 84)), (3.9, (202, 216, 210))):
        for turn in (90, 270):
            v.reg.poly([v.at(x + r * math.cos(math.radians(turn + 120 * k)), z + r * math.sin(math.radians(turn + 120 * k))) for k in range(3)], tone)
    stamp(v, mask("gamate_logo.svg", 200), x - 2.9, x + 2.9, z - 0.5, z + 0.5, (46, 66, 66))


NOTES = ("1. Don't bend or drop.", "2. Don't touch golden finger by", "    hands.", "3. Keep away from heat, water,", "    static electricity and direct", "    sunlight.", "4. Please put in the storage", "    after use.")


def notes():
    """The card's other side: which way it goes in, and how to look after it."""
    v = view("notes", "card")
    ink = (150, 158, 160)
    for z, high in ((79.6, 1.2), (77.5, 1.3)):
        v.box(-5.0, 5.0, z - high / 2, z + high / 2, ink)
    v.reg.poly([v.at(-5.0, 75.7), v.at(5.0, 75.7), v.at(5.0, 73.3), v.at(0.0, 71.4), v.at(-5.0, 73.3)], ink)
    for x0, x1 in ((-17.0, -7.0), (6.0, 17.0)):
        v.line([(x0, 38.3), (x1, 38.3)], ink, 0.4)
    v.line([(-17.0, 6.4), (16.5, 6.4)], ink, 0.4)
    v.reg.text("Notes:", "ariblk.ttf", 3.0, *v.at(0.0, 38.5), ink)
    for k, line in enumerate(NOTES):
        v.reg.text(line, "arial.ttf", 2.2, *v.at(-17.0, 34.0 - 3.2 * k), ink, "lm")
    return v


# ---- The LCD ---------------------------------------------------------------------------------------------------------------------

def _shadow():
    """The glass's edge over the LCD: its shadow along the top and the left."""
    w, h = L.VIDEO
    down, across = np.arange(h)[:, None], np.arange(w)[None]
    return ((1 - 0.30 * np.exp(-down / 9.0)) * (1 - 0.20 * np.exp(-across / 7.0)))[..., None].astype(np.float32)


SHADOW = _shadow()


def pane(lcd, on):
    """The `video` material's picture: the LCD (an array of its colours) in the clear glass round it, which lightens when it's on."""
    x, y = L.LCD_AT
    whole = np.empty((L.VIDEO[1], L.VIDEO[0], 3), np.float32)
    whole[:] = np.array(rgb(L.LCD_OFF), np.float32) * (1 - on) + np.array(rgb(L.MARGIN), np.float32) * on
    big = np.repeat(np.repeat(lcd, L.SCALE, 0), L.SCALE, 1)
    whole[y:y + big.shape[0], x:x + big.shape[1]] = big
    return Image.fromarray(np.clip(whole * SHADOW + 0.5, 0, 255).astype(np.uint8))


def off():
    return np.broadcast_to(np.array(rgb(L.LCD_OFF), np.float32), (L.LCD[1], L.LCD[0], 3)).copy()


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    game = S.made_up(*MADE_UP, made_up)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for v in (face(), back(), top(), wall(), label(game), notes()):
        v.reg.paste(image)
    d = ImageDraw.Draw(image)
    for name_, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 26, y - 26, x + 25, y + 25], fill=C[name_])
    image.save(os.path.join(out, "gamate_print.png"), optimize=True)
    pane(off(), 0.0).save(os.path.join(out, "gamate_still.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
