"""The PlayStation 2 card's printing (ps2_print.png, ps2_media.png), for the console theme's model (ps2.py, ps2_pad.py).

Two images, laid out as ps2_layout.REGIONS and MEDIA say, each face in millimetres as the model's planar UVs map it. `print`: the
top from above (PS2 in its colours and PlayStation 2 sunk in the plastic, both reading from the back, as they do when it stands;
the formats' marks along the front), the back (its label, the expansion bay's door, the switch and the sockets), the base's
front (the blue panel, the fan's grille), and swatches. `media`: the DualShock 2's face, its four buttons, what is printed on
the console's fins, shutters and buttons (POWER dark and lit), the memory card, and swatches. The parts are black: the light on
them, as the card is turned, is ps2_layout.lit()'s, the same as in the model's vertex colours. PS2 and PlayStation 2 are
ps2_logo.svg (Wikimedia Commons' PlayStation 2 logo.svg), MagicGate and DVD drawn from magicgate_logo.svg and dvd_logo.svg,
SONY and the PlayStation mark ps2_lettering.svg (all public domain as text logos). Run it with the system Python (Pillow,
ImageMagick):

    python tools/console-models/ps2_print.py <out folder>
"""

import io
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ps2_layout as L  # noqa: E402
from n64_print import coverage  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import Region, mix  # noqa: E402
from xbox_print import stamped, swatches  # noqa: E402

WHITE, GREY = (214, 216, 220), (150, 153, 160)
RED, GREEN = (255, 60, 30), (70, 255, 110)
TONES = dict(body=L.SATIN, gloss=L.SATIN, dark=(5, 5, 6), root=(22, 23, 26), gap=(9, 9, 10), under=(20, 20, 23), rubber=(24, 24, 26), white=(222, 224, 228),
             red=(222, 0, 41), yellow=(243, 194, 2), blue=(50, 109, 179), green=(0, 170, 158), metal=(150, 152, 156))
MEDIA_TONES = dict(body=tuple(round(c * 0.76) for c in L.SATIN), gloss=L.SATIN, dark=(5, 5, 6), grey=(66, 68, 74), cable=(26, 27, 30), led=(44, 12, 12),
                   led_lit=(255, 60, 36), gap=(9, 9, 10), arm=(52, 54, 59))


def logo(part):
    """PS2 or PlayStation 2 of the logo's file, its ink, cropped."""
    png = subprocess.run(["magick", "-background", "white", "-density", "500", os.path.join(HERE, "ps2_logo.svg"), "png:-"], check=True, capture_output=True).stdout
    drawn = Image.open(io.BytesIO(png)).convert("L").point(lambda v: 255 if v < 215 else 0)
    k = drawn.width / 800.0
    if part == "ps2":
        drawn = drawn.crop((0, 0, round(752 * k), round(131 * k)))
    else:                                                   # the console's has no registered mark
        ImageDraw.Draw(drawn).rectangle([499 * k, 206 * k, 518.5 * k, 226 * k], fill=0)
        drawn = drawn.crop((0, round(160 * k), drawn.width, drawn.height))
    return drawn.crop(drawn.getbbox())


def drawn(names, height=600):
    """Parts of the lettering as ink."""
    loops = [loop for name in names for loop in L.lettering(name)]
    wide = max(x for loop in loops for x, _ in loop)
    img = Image.new("L", (round(wide * height / 100), height), 0)
    for loop in loops:                                      # a letter's hole takes its ink away again
        one = Image.new("L", img.size, 0)
        ImageDraw.Draw(one).polygon([(x * height / 100, y * height / 100) for x, y in loop], fill=255)
        img = Image.composite(Image.eval(img, lambda v: 255 - v), img, one)
    return img


def view(region, x0, x1, z0, z1, colour):
    """A face drawn into a region, and where a point of it is in it (across, down)."""
    return Region(region, x1 - x0, z1 - z0, colour), lambda x, z: (x - x0, z1 - z)


# ---- The top -----------------------------------------------------------------------------------------------------------

def top():
    reg, at = view(L.REGIONS["top"], -L.HALF, L.HALF, 0.0, L.DEPTH, (0, 0, 0))
    small = Image.new("RGB", (76, 45))
    for i in range(small.width):                            # the lamp's light across the satin, brighter towards its back left
        for j in range(small.height):
            t = 0.55 * (1 - i / 75) + 0.45 * (1 - j / 44)
            small.putpixel((i, j), L.lit((0.0, 0.0, 1.0), 0.62 + 0.50 * t * t * (3 - 2 * t), L.LID))
    reg.img = small.resize(reg.img.size, Image.BICUBIC).convert("RGBA")
    reg.draw = ImageDraw.Draw(reg.img)
    base = L.lit((0.0, 0.0, 1.0), colour=L.LID)
    (x0, x1), (y0, y1) = L.LOGO["x"], L.LOGO["y"]
    left, high, right, low = (round(v) for v in reg.box(*at(x0, y1), *at(x1, y0)))
    ink = logo("ps2").rotate(-90, expand=True).resize((right - left, low - high), Image.LANCZOS)
    ink = ink.filter(ImageFilter.MaxFilter(2 * round(0.2 * reg.sx) + 1))                       # its lines as wide as the console's
    ramp = Image.new("RGB", (64, 1))
    for i in range(64):
        t = i / 63 * 2
        ramp.putpixel((i, 0), mix(L.PS2_INK[int(min(1, t))], L.PS2_INK[int(min(1, t)) + 1], t - int(min(1, t))))
    reg.img.paste(ramp.resize(ink.size, Image.BILINEAR), (left, high), ink)
    (x0, x1), (y0, y1) = L.WORDMARK["x"], L.WORDMARK["y"]
    word = logo("word").rotate(-90, expand=True).filter(ImageFilter.MaxFilter(5))
    middle, size = at((x0 + x1) / 2, (y0 + y1) / 2), (x1 - x0, y1 - y0)
    stamped(reg, word, (middle[0] + 0.2, middle[1] + 0.3), size, shade(base, 0.12))          # its far edges catch the light
    stamped(reg, word, middle, size, (3, 3, 4))
    formats(reg, at, base)
    return reg


def formats(reg, at, base):
    """The formats' marks, faint in the plastic: Compact Disc, Dolby Digital, dts, DVD and DVD Video."""
    F = L.FORMATS
    y0, y1 = F["y"]
    ink = shade(base, 0.05)
    where = lambda name, share=1.0: (at(sum(F[name]) / 2, (y0 + y1) / 2 + (1 - share) * (y1 - y0) / 2), (F[name][1] - F[name][0], (y1 - y0) * share))  # noqa: E731
    stamped(reg, coverage("compact_disc_logo.svg", None, 300), *where("disc"), ink)
    for name in ("dvd", "video"):
        stamped(reg, coverage("dvd_logo.svg", None, 300), *where(name), ink)
    for name, word in (("dolby", "DOLBY"), ("dts", "dts")):
        (x0, x1) = F[name]
        reg.rect_(*at(x0, y1), *at(x1, y0), ink)
        reg.text(word, "arialbd.ttf", 5.2 if name == "dolby" else 7.4, *at((x0 + x1) / 2, (y0 + y1) / 2 + (0.0 if name == "dolby" else 0.8)), shade(base, -0.14))


# ---- The base's front and the back -----------------------------------------------------------------------------------------

def base_front():
    x0, x1, z0, z1 = L.FRONT_VIEW
    plastic = L.lit((0.0, -1.0, 0.0))
    reg, at = view(L.REGIONS["base"], x0, x1, z0, z1, plastic)
    a, b, low, high = L.PANEL
    reg.rect_(*at(a - 0.9, high), *at(b + 0.9, low - 0.9), shade(plastic, -0.5), 1.0)
    reg.rect_(*at(a - 0.9, low - 0.2), *at(b + 0.9, low - 1.0), shade(plastic, 0.35), 0.4)
    panel = Image.new("RGBA", reg.img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(panel)
    for k in range(40):                                     # lighter to its foot
        d.rectangle(reg.box(*at(a, high - (high - low) * k / 40), *at(b, high - (high - low) * (k + 1.2) / 40)), fill=mix((22, 58, 158), (28, 96, 214), k / 39) + (255,))
    reg.img.alpha_composite(panel)
    reg.draw = ImageDraw.Draw(reg.img)
    left, right = L.USB["x"]
    for za, zb in L.USB["z"]:
        reg.rect_(*at(left, zb), *at(right, za), (8, 8, 12))
        reg.rect_(*at(left + 0.7, zb - 0.6), *at(right - 0.7, za + 0.7), (18, 18, 20), 0.0, (150, 152, 158), 0.5)
        reg.rect_(*at(left + 2.2, zb - 2.0), *at(right - 2.2, za + 1.9), (52, 48, 42))
    a, b, low, high = L.ILINK
    reg.rect_(*at(a, high), *at(b, low), (8, 8, 12), 0.8, (146, 150, 160), 0.45)
    reg.rect_(*at(a + 1.7, high - 1.8), *at(b - 1.7, low + 1.9), (60, 56, 50))
    pale = (110, 146, 220)
    x, z = -124.4, 12.6                                     # USB's trident
    reg.line([at(x, z - 4.0), at(x, z + 3.4)], pale, 0.55)
    reg.line([at(x, z - 2.4), at(x - 1.7, z - 0.4), at(x - 1.7, z + 1.4)], pale, 0.45)
    reg.line([at(x, z - 1.2), at(x + 1.7, z + 0.6), at(x + 1.7, z + 2.2)], pale, 0.45)
    reg.circle(*at(x, z - 4.0), 0.9, pale)
    x = -117.4                                              # i.LINK's i
    reg.rect_(*at(x - 0.8, z + 1.4), *at(x + 0.6, z - 4.4), pale, 0.4)
    reg.circle(*at(x - 0.1, z + 3.0), 1.0, pale)
    G = L.GRILLE
    for column in range(G["columns"]):
        for row in range(G["rows"]):
            x, z = G["x"] + G["pitch"] * column, G["z"] + G["up"] * row
            reg.rect_(*at(x, z + G["high"]), *at(x + G["wide"], z), (4, 4, 5))
            reg.rect_(*at(x, z), *at(x + G["wide"], z - 0.3), shade(plastic, 0.3))
    return reg


def back():
    """The back, as it is looked at: its left is the console's right."""
    x0, x1, z0, z1 = L.BACK_VIEW
    plastic = L.lit((0.0, -1.0, 0.0), 1.15)                 # its own light, whichever way the card is turned
    reg, _ = view(L.REGIONS["back"], x0, x1, z0, z1, plastic)
    at = lambda x, z: (x1 - x, z1 - z)  # noqa: E731
    dark, light = shade(plastic, -0.72), shade(plastic, 0.3)

    def cut(a, b, low, high, r=0.8):                        # a part's joint round it
        reg.rect_(*at(b, high), *at(a, low), None, r, dark, 0.5)
        reg.line([at(b - 0.8, high - 0.5), at(a + 0.8, high - 0.5)], light, 0.25)
    label(reg, at, plastic)
    cut(*L.BAY, 1.8)
    reg.rect_(*at(73.0, 39.2), *at(57.4, 37.4), (4, 4, 5), 0.5)
    reg.text("EXPANSION BAY", "arial.ttf", 7.0, *at(53.5, 19.6), shade(plastic, 0.4))
    reg.circle(*at(131.8, 54.9), 1.7, (4, 4, 5))
    reg.line([at(-0.8, 71.7), at(-142.6, 71.7), at(-142.6, 60.0)], dark, 0.45)
    reg.line([at(-0.8, 71.7), at(-0.8, 39.2)], dark, 0.45)
    a, b, low, high = L.FAN["x"] + L.FAN["z"]
    reg.rect_(*at(b, high), *at(a, low), (5, 5, 6))
    cut(*L.SWITCH, 0.6)
    a, b, low, high = L.SWITCH
    reg.rect_(*at(b - 2.2, high - 0.9), *at(a + 2.6, low + 1.2), shade(plastic, 0.12), 0.8, dark, 0.4)
    reg.rect_(*at(b - 5.0, high - 2.7), *at(a + 5.4, low + 2.9), (14, 14, 16), 0.5)
    cut(*L.INLET, 0.6)
    a, b, low, high = L.INLET
    x, z = (a + b) / 2, (low + high) / 2 + 0.7
    reg.rect_(*at(x + 8.4, z + 4.3), *at(x - 8.4, z - 4.3), (4, 4, 5), 4.2)
    for side in (-1, 1):
        reg.circle(*at(x + side * 4.4, z + 0.2), 1.1, (206, 200, 178))
    a, b, low, high = L.OPTICAL
    reg.rect_(*at(b, high), *at(a, low), (12, 12, 13), 1.0, dark, 0.6)
    reg.rect_(*at(b - 2.6, high - 3.4), *at(a + 2.6, low + 1.6), shade(plastic, -0.2), 0.6, light, 0.3)
    a, b, low, high = L.MULTI
    reg.rect_(*at(b, high), *at(a, low), (8, 8, 9), 0.6, light, 0.5)
    reg.rect_(*at(b - 2.6, high - 2.6), *at(a + 2.6, low + 1.8), (30, 30, 33), 0.4)
    for k in range(12):
        reg.rect_(*at(b - 4.0 - 1.45 * k, high - 3.0), *at(b - 4.7 - 1.45 * k, low + 4.0), (150, 132, 70))
    reg.circle(*at(-108.6, 24.2), 1.6, (4, 4, 5))
    ink = shade(plastic, 0.24)
    for words, x, z in (("MAIN\nPOWER", -133.0, 63.8), ("AC IN", -131.8, 44.0), ("DIGITAL OUT\n(OPTICAL)", -95.4, 24.4), ("AV MULTI OUT", -124.8, 24.2)):
        for k, line in enumerate(words.split("\n")):
            reg.text(line, "arialbd.ttf", 2.7, *at(x, z + 1.5 * words.count("\n") - 3.0 * k), ink)
    reg.rect_(*at(-137.4, 59.0), *at(-149.4, 2.0), mix(plastic, (120, 122, 130), 0.25), 1.2, light, 0.25)
    return reg


def label(reg, at, plastic):
    """Its label: Sony's name, the model, and lines where the small print is; no serial number."""
    x0, x1, z0, z1 = L.LABEL
    pale = (146, 152, 172)
    reg.rect_(*at(x1, z1), *at(x0, z0), mix(plastic, (92, 94, 104), 0.4), 1.4, shade(plastic, 0.35), 0.3)
    stamped(reg, drawn(["sony"]), at(119.6, 66.9), (16.4, 2.9), pale)
    stamped(reg, logo("word"), at(118.4, 62.8), (18.8, 3.6), pale)
    reg.text("MODEL NO. SCPH-30001 R", "arialbd.ttf", 2.5, *at(94.0, 66.9), pale)
    reg.rect_(*at(107.4, 64.6), *at(89.4, 61.6), pale)
    reg.text("NTSC      U/C", "arialbd.ttf", 2.4, *at(98.4, 63.1), (40, 42, 50))
    reg.text("Sony Computer Entertainment Inc.", "arialbd.ttf", 2.2, *at(109.0, 59.2), pale)
    reg.text("AC120V  60Hz  79W", "arialbd.ttf", 2.2, *at(117.6, 56.2), pale)
    reg.rect_(*at(128.2, 54.6), *at(89.4, 52.0), pale)
    reg.rect_(*at(51.0, 68.4), *at(5.4, 57.6), (206, 208, 210))
    for k in range(38):                                     # no real one's bars
        reg.rect_(*at(46.4 - 1.0 * k, 68.0), *at(46.4 - 1.0 * k - (0.3 + 0.4 * ((k * 7) % 3 == 0)), 60.8), (20, 20, 22))
    dim = mix(pale, plastic, 0.5)
    for k in range(5):
        reg.rect_(*at(128.0, 50.4 - 1.7 * k), *at(98.0 - (k * 5) % 7, 49.6 - 1.7 * k), dim)
    for k in range(8):
        reg.rect_(*at(86.0, 55.4 - 1.7 * k), *at(6.0 + (k * 11) % 9, 54.6 - 1.7 * k), dim)


# ---- What is printed on the fins, the shutters and the buttons -------------------------------------------------------------

def words():
    x0, x1, z0, z1 = L.WORDS["view"]
    reg, at = view(L.MEDIA["words"], x0, x1, z0, z1, L.lit((0.0, -1.0, 0.0)))
    middle = (z0 + z1) / 2
    for x, number in zip(L.SLOTS, "12"):
        reg.text(number, "arial.ttf", L.WORDS["number"] * 1.32, *at(x, middle), WHITE)
    x, w, h = L.WORDS["magic"]
    stamped(reg, magicgate(), at(x, middle), (w, h), WHITE)
    return reg


def magicgate():
    """MagicGate: its file's strokes are drawn in its own way, so its ink is what differs from its paper."""
    png = subprocess.run(["magick", "-background", "white", "-density", "900", os.path.join(HERE, "magicgate_logo.svg"), "png:-"], check=True, capture_output=True).stdout
    ink = Image.open(io.BytesIO(png)).convert("L").point(lambda v: 255 - v)
    return ink.crop(ink.getbbox())


def shutter():
    S = L.SHUTTER
    reg, at = view(L.MEDIA["shutter"], -S["half"], S["half"], *S["z"], L.lit((0.0, -1.0, 0.0)))
    reg.rect_(*at(-S["half"], S["z"][1]), *at(S["half"], S["z"][1] - 0.3), L.lit((0.0, -0.707, 0.707), 0.8))
    reg.text("MEMORY CARD", "arial.ttf", 3.1, *at(0.0, sum(S["z"]) / 2 - 0.1), WHITE)
    return reg


def button(name, lit=False):
    """POWER (RESET under its sign, its light at its top right: red, or green when lit) or eject."""
    w, h = L.BUTTONS["size"]
    plastic = shade(L.lit((0.0, -1.0, 0.0)), -0.15)
    reg = Region(L.MEDIA["power_lit" if lit else name], w, h, plastic)
    x = w / 2
    if lit:                                                 # the light washes over the button
        glow = reg.layer()
        d = ImageDraw.Draw(glow)
        for k in range(14):
            r = 11.0 * (1 - k / 14)
            d.ellipse(reg.box(w - 1.9 - r, 1.7 - r, w - 1.9 + r, 1.7 + r), fill=GREEN + (round(150 * ((k + 1) / 14) ** 2),))
        reg.over(glow)
    if name == "power":
        ink = (120, 255, 210) if lit else (62, 176, 166)
        box = reg.box(x - 1.8, 2.8, x + 1.8, 6.4)
        reg.draw.arc(box, -58, 238, fill=ink, width=reg.width(0.55))
        reg.rect_(x - 0.28, 2.2, x + 0.28, 4.6, ink)
        reg.text("RESET", "arialbd.ttf", 2.5, x, 8.4, ink)
        reg.circle(w - 1.9, 1.7, 0.95, GREEN if lit else RED)
        reg.circle(w - 1.9, 1.7, 0.5, (225, 255, 230) if lit else (255, 150, 120))
    else:
        ink = (96, 122, 232)
        reg.poly([(x - 1.75, 5.0), (x + 1.75, 5.0), (x, 2.6)], ink)
        reg.poly([(x - 0.8, 4.5), (x + 0.8, 4.5), (x, 3.4)], plastic)
        for y in (5.6, 6.7):
            reg.rect_(x - 1.7, y, x + 1.7, y + 0.6, ink)
        reg.circle(w - 1.9, h - 1.5, 0.75, (28, 30, 38))
    return reg


def card():
    """The memory card from above, its outer end at the foot: SONY sunk in it, and its thumb's hollow."""
    C = L.CARD
    w, h = 2 * C["half"], C["length"]
    plastic = L.lit((0.0, 0.0, 1.0), 1.5)
    reg = Region(L.MEDIA["card"], w, h, plastic)
    reg.rect_(1.6, 1.6, w - 1.6, h - 1.6, shade(plastic, 0.05), 2.6, shade(plastic, 0.3), 0.35)
    reg.rect_(3.4, 3.4, w - 3.4, 27.0, shade(plastic, -0.25), 1.6, shade(plastic, -0.6), 0.35)
    stamped(reg, logo("word"), (w / 2, 11.0), (24.0, 4.7), GREY)
    reg.text("MEMORY CARD (8MB)", "arialbd.ttf", 2.8, w / 2, 18.6, GREY)
    stamped(reg, drawn(["sony"]), (w / 2, h - 9.4 + 0.25), (19.0, 3.4), shade(plastic, 0.35))
    stamped(reg, drawn(["sony"]), (w / 2, h - 9.4), (19.0, 3.4), shade(plastic, -0.55))
    return reg


# ---- The controller --------------------------------------------------------------------------------------------------------

INKS = dict(triangle=(58, 206, 178), circle=(240, 84, 80), cross=(132, 160, 240), square=(236, 140, 206))


def symbol(name):
    """A button's top, black, its sign in its colour."""
    r = L.PAD["button_r"]
    plastic = L.lit((0.0, 0.0, 1.0), 0.75)
    reg = Region(L.MEDIA[name], 2 * r, 2 * r, plastic)
    ink, wide, s = INKS[name], 0.85, 3.15
    if name == "circle":
        reg.circle(r, r, s, None, ink, wide)
    elif name == "square":
        reg.rect_(r - 2.8, r - 2.8, r + 2.8, r + 2.8, None, 0.0, ink, wide)
    elif name == "cross":
        for side in (-1, 1):
            reg.line([(r - 2.9 * side, r - 2.9), (r + 2.9 * side, r + 2.9)], ink, wide)
    else:
        points = [(r, r - 3.5), (r + 3.3, r + 2.2), (r - 3.3, r + 2.2)]
        reg.line(points + points[:2], ink, wide)
        for x, y in points:
            reg.circle(x, y, wide / 2, ink)
    return reg


def cross_plate(x, reach, half):
    """The outline of the plate moulded round the d-pad or the buttons."""
    a, b = half, reach
    return [(x + u, v) for u, v in ((-a, b), (a, b), (a, a), (b, a), (b, -a), (a, -a), (a, -b), (-a, -b), (-a, -a), (-b, -a), (-b, a), (-a, a), (-a, b))]


def pad_face():
    """The controller's face from above: its two discs with the plates moulded in them, what is printed between them."""
    x0, x1, y0, y1 = L.PAD_VIEW
    P = L.PAD
    plastic = L.lit((0.0, 0.0, 1.0), 0.72)
    reg, at = view(L.MEDIA["face"], x0, x1, y0, y1, plastic)
    line, edge = shade(plastic, -0.6), shade(plastic, 0.25)
    for side in (-1, 1):
        x = side * P["disc"]
        for dx, tone in ((0.35, edge), (0.0, line)):
            reg.line([at(u + dx, v - dx) for u, v in cross_plate(x, 20.4, 7.0)], tone, 0.55)
        for turn in range(4):                               # round each button and each of the d-pad's arms, the gap
            c, s = ((0, 1), (1, 0), (0, -1), (-1, 0))[turn]
            if side > 0:
                reg.circle(*at(x + P["button"] * c, P["button"] * s), P["button_r"] + 0.8, (7, 7, 8))
            else:
                reg.poly([at(x + u * s + v * c, -u * c + v * s) for u, v in L.arm(0.8)], (7, 7, 8))
                reg.line([at(x + u * s + v * c, -u * c + v * s) for u, v in ((-2.2, 16.0), (0.0, 18.2), (2.2, 16.0))], line, 0.4)      # its arrowhead
        reg.circle(*at(side * P["stick"][0], P["stick"][1]), P["bowl_r"] + 0.4, (8, 8, 9))
    ink = (138, 141, 148)
    x, y, w = P["sony"]
    stamped(reg, drawn(["sony"]), at(x, y), (w, w / 5.69), ink)
    x, y, h = P["mark"]
    stamped(reg, drawn(["red", "yellow", "blue", "green"]), at(x, y), (h * 1.317, h), ink)
    x, y, w = P["word"]
    word = logo("word")
    word = word.crop((0, 0, round(word.width * 0.825), word.height))                          # PlayStation, without its 2
    stamped(reg, word.crop(word.getbbox()), at(x, y), (w, w * 0.235), ink)
    for word, x, y in (("SELECT", P["select"][0], P["select"][1] - 4.7), ("START", P["start"][0], P["start"][1] - 5.0), ("ANALOG", 0.0, P["analog"][1] + 4.6)):
        reg.text(word, "arial.ttf", 3.1, *at(x, y), ink)
    for name in ("select", "analog", "led"):
        x, y, w, h = P[name]
        reg.rect_(*at(x - w / 2 - 0.8, y + h / 2 + 0.7), *at(x + w / 2 + 0.8, y - h / 2 - 0.7), (7, 7, 8), 0.8)
    x, y, w, h = P["start"]
    reg.poly([at(x - w / 2 - 0.9, y + h / 2 + 0.9), at(x + w / 2 + 1.4, y), at(x - w / 2 - 0.9, y - h / 2 - 0.9)], (7, 7, 8))
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    media = (pad_face(), words(), shutter(), button("power"), button("power", True), button("eject"), card(), *(symbol(name) for name in INKS))
    for name, regions, places, tones in (("print", (top(), back(), base_front()), L.SWATCHES, TONES), ("media", media, L.MEDIA_SWATCHES, MEDIA_TONES)):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), (20, 20, 22))
        for reg in regions:
            reg.paste(image)
        if name == "print":                                 # its swatches are a narrow column beside the faces
            d = ImageDraw.Draw(image)
            for tone, (x, y) in places.items():
                d.rectangle([x - 9, y - 14, x + 9, y + 14], fill=tones[tone])
        else:
            swatches(image, places, tones)
        path = os.path.join(out, f"ps2_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
