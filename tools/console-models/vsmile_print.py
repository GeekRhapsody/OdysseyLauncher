"""The V.Smile card's printing (vsmile_print.png), for the console theme's V.Smile model (vsmile.py).

One image, laid out as vsmile_layout.REGIONS says, each region in millimetres as the model's UVs map it (VIEWS): the blue panel from the front
(vtech, the players over their ports, V.SMILE and its mascot, ON's sun and OFF's moon under their domes), the smoked lid from above (its ripples
and its name), RESTART's word, the joystick's plate from above (its buttons, ENTER and the three small ones), the Smartridge's face (a made-up game
from tools/made-up-games on its label), the lit buttons, and swatches. V.SMILE and vtech are vsmile_lettering.svg, public domain; the small words
are near fonts, the mascot is drawn here. Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system Python
(Pillow, numpy, scipy):

    python tools/console-models/vsmile_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screens_print as S  # noqa: E402
import vsmile_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from colecovision_print import View as Drawing  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(hex_) for name, hex_ in L.COLOURS.items()}
GAME = ("Budling - Sky Garden (Europe)", "n64")   # the friendliest of the made-up games, as a learning game
SMALL = "trebucbd.ttf"
GLINT = (150, 118, 176)                           # the light on the lid's ripples
SPACED = " ".join("TV LEARNING SYSTEM")


class View(Drawing):
    """A region of the model's faces, drawn in its own millimetres."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def ink(self, name, fill, x, y, k=1.0):
        """A word of the lettering, its top left at (x, y), k times its size on the panel."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):                       # a letter's counter takes away from it
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(x + k * u, y - k * v) for u, v in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(fill, (0, 0), mask)

    def word(self, words, size, x, y, fill, turn=0.0, wide=1.0, font=SMALL):
        """Words, their capitals size high, their middle at (x, y), turned anticlockwise by turn degrees."""
        f = ImageFont.truetype(FONTS + font, round(size * self.reg.sy / 0.72))
        box = f.getbbox(words)
        one = Image.new("L", (box[2] - box[0] + 8, box[3] - box[1] + 8), 0)
        ImageDraw.Draw(one).text((4 - box[0], 4 - box[1]), words, font=f, fill=255)
        one = one.resize((round(one.width * wide), one.height), Image.LANCZOS).rotate(turn, Image.BICUBIC, expand=True)
        px, py = self.p(x, y)
        self.reg.img.paste(fill, (round(px - one.width / 2), round(py - one.height / 2)), one)

    def arc(self, words, size, cx, cy, r, middle, step, fill, font=SMALL):
        """Letters along an arc round (cx, cy): the middle one at an angle (degrees, up is 90), step degrees apart; read from inside the
        circle's top, or from its bottom for an angle under 0."""
        way = 1 if middle > 0 else -1
        for k, letter in enumerate(words):
            a = middle - way * (k - (len(words) - 1) / 2) * step
            if letter != " ":
                self.word(letter, size, cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)), fill, a - 90 * way, font=font)

    def glass(self, x, y, r, tone, deep=0.45, core=0.25):
        """A coloured dome from above: dark at its rim, a paler ring inside it."""
        for k in range(24):
            t = 1 - k / 24
            self.disc(x, y, r * t, shade(tone, -deep * t ** 3 + (core if t < 0.55 else 0.0) * (1 - t)))


def logo(view, x, y, k):
    view.ink("v_edge", C["white"], x, y, k)
    view.ink("v", C["sky"], x, y, k)
    view.ink("dot", C["sky"], x, y, k)
    view.ink("smile", C["word"], x, y, k)


def mascot(view, x, y, s):
    """The slice of toast with a face, its arms up; s half its width."""
    limb, hand = C["violet"], shade(C["violet"], 0.25)
    for a, b, r in (((-0.8, 0.0), (-1.95, 0.55), 0.38), ((0.8, 0.1), (2.05, 0.85), 0.38), ((-0.4, -0.8), (-0.75, -1.95), 0.36), ((0.45, -0.8), (0.65, -1.8), 0.36)):
        view.line([(x + a[0] * s, y + a[1] * s), (x + b[0] * s, y + b[1] * s)], C["white"], 0.2 * s)
        view.disc(x + b[0] * s, y + b[1] * s, r * s, hand if b[1] > 0 else limb)
    lean = [(-1.0, 0.9), (-0.5, 1.02), (0.0, 0.9), (0.5, 0.98), (1.08, 0.82), (1.0, 0.0), (1.02, -0.9), (0.0, -0.92), (-1.0, -0.98), (-0.93, 0.0)]
    view.poly([(x + u * s, y + v * s) for u, v in lean], C["word"])
    view.poly([(x + 0.76 * u * s, y + 0.76 * v * s) for u, v in lean], C["white"])
    ink = (40, 36, 60)
    for dx in (-0.2, 0.2):
        view.disc(x + dx * s, y + 0.25 * s, 0.12 * s, ink)
    view.line([(x + 0.42 * s * math.cos(a), y - 0.02 * s + 0.36 * s * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 10)], C["word"], 0.12 * s)


def sun(view, x, y, s, face, ink):
    for k in range(9):
        a = 2 * math.pi * k / 9
        view.poly([(x + s * 1.02 * math.cos(a + d) * f, y + s * 1.02 * math.sin(a + d) * f) for d, f in ((-0.3, 0.72), (0.0, 1.05), (0.3, 0.72))], face)
    view.disc(x, y, 0.8 * s, face)
    for dx in (-0.26, 0.26):
        view.disc(x + dx * s, y + 0.18 * s, 0.1 * s, ink)
    view.line([(x + 0.44 * s * math.cos(a), y - 0.02 * s + 0.4 * s * math.sin(a)) for a in np.linspace(math.pi * 1.1, 1.9 * math.pi, 10)], ink, 0.1 * s)


def front():
    v = View("front", C["blue"])
    v.ink("vtech", C["white"], *L.LOGO["vtech"])
    y = L.LOGO["players"]
    v.word("PLAYER 1", 2.9, -87.0, y - 1.0, C["white"], -3.0, 0.98)
    v.word("PLAYER 2", 2.9, -64.2, y - 0.6, C["white"], 5.0, 0.98)
    logo(v, *L.LOGO["v"], 1.0)
    v.word(SPACED, 2.0, -10.8, L.LOGO["sub"], C["white"], -1.0, 1.15)
    mascot(v, *L.LOGO["mascot"], 5.6)
    v.word("ON", 3.3, 67.0, 69.0, C["white"], 0.0, 1.15)
    v.word("OFF", 3.1, 79.6, 33.6, C["white"], 4.0, 1.15)
    v.glass(*L.SUN["at"], L.SUN["r"] + 0.4, C["glass"], 0.5, 0.1)
    sun(v, L.SUN["at"][0], L.SUN["at"][1] - 0.4, 5.6, C["sun"], (60, 52, 20))
    x, y = L.MOON["at"]
    v.glass(x, y, L.MOON["r"] + 0.4, C["glass"], 0.5, 0.1)
    v.disc(x + 0.3, y - 0.2, 4.0, C["sun"])
    v.disc(x - 1.7, y + 1.4, 3.6, shade(C["glass"], 0.04))
    return v.reg


def lid():
    """The smoked lid: one dark purple, its moulded ripples only a little lighter along their crests, thinner and wider apart the further out they
    run, a few glints on them, the dark of its thick edge all round it and its notch, and its name."""
    x0, x1, y0, y1 = L.VIEWS["lid"]
    v = View("lid", C["lid"])
    w, h = v.reg.img.size
    x, y = np.meshgrid(np.linspace(x0, x1, w), np.linspace(y1, y0, h))
    r = np.hypot(x, (y - 120.0) * 1.06)
    turns = np.log1p(r * 0.05 / 6.4) / 0.05                 # the ripples' pitch: 6.4 mm at their middle, a twentieth more for each one out
    crest = (0.5 + 0.5 * np.cos(2 * np.pi * turns)) ** 3 * np.interp(r, (0.0, 12.0, 45.0, 115.0), (0.3, 1.0, 0.8, 0.35))
    pixels = np.array(C["lid"]) + (np.array(C["ripple"], float) - C["lid"]) * crest[..., None]
    angle = np.degrees(np.arctan2(y - 120.0, x))
    glint = sum(np.exp(-((angle - a) / 5.0) ** 2 - ((r - far) / 9.0) ** 2) * power for a, far, power in ((133.0, 46.0, 0.5), (126.0, 64.0, 0.4), (141.0, 78.0, 0.45), (84.0, 58.0, 0.25)))
    pixels += (np.array(GLINT, float) - pixels) * (glint * crest)[..., None]
    outline = Image.new("L", (w, h), 0)
    ImageDraw.Draw(outline).polygon([v.p(L.LID["x"], y1), *(v.p(*q) for q in L.lid_front()), v.p(-L.LID["x"], y1)], fill=255)
    inwards = distance_transform_edt(np.asarray(outline)) / v.reg.sx
    dark = np.clip(2.0 - inwards / 1.5, 0, 1) + np.clip((y - 204.0) / 26.0, 0, 0.5)
    pixels += (np.array(C["rim"], float) - pixels) * np.clip(dark, 0, 1)[..., None]
    v.reg.img.paste(Image.fromarray(pixels.clip(0, 255).astype("uint8")).convert("RGBA"))
    logo(v, -38.3, 135.9, 1.085)
    v.word(SPACED, 2.1, -9.8, 121.8, C["white"], 0.0, 1.17)
    mascot(v, 31.5, 131.4, 5.8)
    return v.reg


def top():
    v = View("top", C["orange"])
    x, y = L.RESTART["at"]
    v.arc("RESTART", 3.0, x, y, L.RESTART["word"], 90.0, 13.0, C["word"])
    return v.reg


def pad():
    v = View("pad", C["blue"])
    plate = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a, r in enumerate(L.pad_lines(360)[1])]
    v.poly([(x * 1.012, y * 1.012) for x, y in plate], shade(C["blue"], -0.2))
    v.poly(plate, C["silver"])
    inner, outer = L.PAD["ring"]
    v.disc(0, 0, outer, C["metal"])
    v.disc(0, 0, outer - 0.7, shade(C["silver"], 0.12))
    v.disc(0, 0, inner + 1.2, shade(C["silver"], -0.12))
    v.arc("HELP", 1.8, 0, 0, 42.4, -145.0, 4.2, C["blue"])
    v.arc("EXIT", 1.8, 0, 0, 42.4, -126.0, 4.0, C["blue"])
    v.arc("LEARNING ZONE", 1.8, 0, 0, 42.4, -91.0, 3.6, C["blue"])
    v.disc(0, 0, inner, C["well"])
    v.disc(0, 0, L.PAD["enter"], C["orange"])
    v.ink("vtech", C["white"], -10.0, 28.6, 20.0 / 30.5)
    v.line([(-6.4, -9.2), (-2.6, -13.6), (6.8, -7.4)], C["yellow"], 2.0)
    v.arc("ENTER", 6.6, 0, 14.0, 35.0, -90.0, 14.2, C["yellow"], font="ariblk.ttf")
    logo(v, -19.4, 49.4, 0.7)
    for x, y, tone in L.PAD["toes"]:
        v.disc(x, y, L.PAD["button"] + 1.4, shade(C["silver"], -0.55))
        v.glass(x, y, L.PAD["button"], C[{"yellow": "yellowOff", "blue": "blueOff"}.get(tone, tone)])
    for (x, y, r), sign in zip(L.PAD["small"], "?|"):
        v.disc(x, y, r + 0.8, shade(C["blue"], -0.4))
        v.disc(x, y, r, C["violet"])
        if sign == "?":
            v.word("?", 6.0, x, y, C["white"], font="arialbd.ttf")
        else:                                               # a door, ajar
            v.poly([(x - 2.0, y + 3.0), (x + 1.8, y + 2.2), (x + 1.8, y - 3.4), (x - 2.0, y - 2.4)], C["white"])
            v.poly([(x + 0.2, y + 2.4), (x + 1.8, y + 2.2), (x + 1.8, y - 3.4), (x + 0.2, y - 2.6)], shade(C["violet"], 0.35))
    x, y, half, deep = L.PAD["zone"]
    moon = lambda more: [(x - half - more, y + deep * 0.6 + more)] + [(x + (half + more) * math.cos(a), y + deep * 0.4 + (deep * 1.5 + more) * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 40)] \
        + [(x + half + more, y + deep * 0.6 + more), (x, y + deep * 0.25 + more)]
    v.poly(moon(0.9), shade(C["blue"], -0.4))
    v.poly(moon(0.0), C["violet"])
    v.rect(x - 5.6, x + 5.6, y - 4.2, y + 1.4, C["white"], r=2.4)
    v.word("ABC", 3.0, x, y - 1.4, C["violet"], font="arialbd.ttf")
    return v.reg


def cart(made_up):
    v = View("cart", C["cart"])
    game = S.made_up(*GAME, made_up)
    x0, x1, y0, y1 = L.CART["label"]
    dark, pale = shade(C["cart"], -0.12), shade(C["cart"], 0.1)
    v.rect(x0 - 1.0, x1 + 1.0, y0 - 1.0, y1 + 1.0, dark, r=7.0)
    v.rect(-35.0, 35.0, -2.0, 15.4, pale, r=5.0)
    v.rect(-34.5, 34.5, -2.0, 14.8, C["cart"], r=4.6)
    v.ink("vtech", dark, -10.6, 11.6, 0.7)
    v.ink("vtech", pale, -10.4, 11.3, 0.7)
    v.poly([(-29.0, 10.0), (-25.4, 10.0), (-25.4, 7.4), (-23.4, 7.4), (-27.2, 3.6), (-31.0, 7.4), (-29.0, 7.4)], dark)
    a, b = v.p(x0, y1), v.p(x1, y0)
    size = (round(b[0] - a[0]), round(b[1] - a[1]))
    art = ImageOps.fit(game.keyart.convert("RGBA"), size, Image.LANCZOS, centering=(0.5, 0.4))
    k = min(size[0] * 0.62 / game.logo.width, size[1] * 0.34 / game.logo.height)
    name = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
    art.alpha_composite(name, (round(size[0] * 0.34), round(size[1] * 0.05)))
    mask = Image.new("L", size, 0)
    r = round(6.5 * v.reg.sx)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([0, -2 * r, size[0] - 1, size[1] - 1], radius=r, fill=255)   # its upper corners are nearly square
    v.reg.img.paste(art, (round(a[0]), round(a[1])), mask)
    v.rect(x0 + 2.4, x0 + 20.4, y1 - 9.4, y1 - 2.4, C["tag"])
    v.ink("vtech", C["white"], x0 + 4.0, y1 - 4.0, 0.48)
    return v.reg


def lit():
    """The lamps' domes, lit: ON's, then the four buttons'."""
    v = View("lit", C["glow"])
    v.glass(12.0, 12.0, 12.0, C["glow"], 0.12, 0.2)
    sun(v, 12.0, 11.5, 7.0, C["yellowOn"], (150, 130, 20))
    for k, (_, _, tone) in enumerate(L.PAD["toes"]):
        x = 36.0 + 24.0 * k
        v.rect(x - 12.0, x + 12.0, 0.0, 24.0, C[tone + "On"])
        v.glass(x, 12.0, 12.0, C[tone + "On"], 0.2, 0.5)
    return v.reg


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["orange"])
    for reg in (front(), lid(), top(), pad(), cart(made_up), lit()):
        reg.paste(image)
        margin(image, reg.rect, 10)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "vsmile_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
