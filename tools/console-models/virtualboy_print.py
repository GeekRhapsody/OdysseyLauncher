"""The Virtual Boy's printing and screens (virtualboy_print.png), for the console theme's model (virtualboy.py, virtualboy_pad.py).

One image, laid out as virtualboy_layout.REGIONS says: the controller's face in millimetres (its lobes, SELECT, START, B, A, the power
switch's slot, VIRTUAL BOY and Nintendo's oval), with the light on its black plastic (virtualboy_layout.lit()); what each window shows, in the
Virtual Boy's four shades of red on black (its own name as it starts, then a made-up game, Odyssey: its title, and the ship over a grid
running into the distance, twice, a shot apart); VIRTUAL BOY on the red front; Nintendo's oval; and swatches.

VIRTUAL BOY is virtualboy_logo.svg and Nintendo's name nintendo_logo.svg, their real shapes (Wikimedia Commons, public domain as text
logos). Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/virtualboy_print.py <out folder>
"""

import functools
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import virtualboy_layout as L  # noqa: E402
from n64_print import coverage  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402
from xbox_print import moulded, stamped, swatches  # noqa: E402

LETTERS = (206, 208, 214)
# The windows' four shades of red.
SHADES = [(0, 0, 0), (96, 6, 4), (176, 14, 8), (255, 34, 20)]
TONES = dict(body=L.SATIN, gloss=L.SATIN, red=L.RED, grey=L.GREY, dark=(7, 7, 9), gap=(10, 10, 12), cloth=(38, 40, 46), fold=(26, 27, 32), glass=(62, 20, 20), pale=(196, 199, 206),
             cart=(128, 131, 140), rubber=(24, 25, 28), seam=(110, 8, 14))


@functools.lru_cache
def ink(svg, channel, height):
    return coverage(svg, channel, height)


def wordmark(across):
    logo = ink("virtualboy_logo.svg", None, 400)
    return logo.resize((across, round(logo.height * across / logo.width)), Image.LANCZOS)


# ---- The unit and the controller ---------------------------------------------------------------------------------------------

def front():
    """VIRTUAL BOY on the red: the patch of the front between PRINT_ROWS."""
    x0, x1, z0, z1 = L.LOGO["bleed"]
    reg = Region(L.REGIONS["logo"], x1 - x0, z1 - z0, L.RED)
    (a, b), (c, d) = L.LOGO["x"], L.LOGO["z"]
    stamped(reg, ink("virtualboy_logo.svg", None, 400), ((a + b) / 2 - x0, z1 - (c + d) / 2), (b - a, d - c), L.INK)
    return reg


def oval():
    """Nintendo's oval in relief on black plastic, for the badges, the stand and the panel at the back."""
    base = L.lit((0.0, -1.0, 0.25))
    reg = Region(L.REGIONS["oval"], 27.9, 8.4, base)
    moulded(reg, ink("nintendo_logo.svg", "G", 600), (13.95, 4.2), (24.6, 6.6), shade(base, 0.12))
    return reg


def slanted(reg, word, at, size, turn):
    """A word in the controller's wide slanting letters, its middle at a point, turned."""
    font = ImageFont.truetype(FONTS + "arialbi.ttf", 160)
    mask = Image.new("L", (round(font.getlength(word)) + 60, 220), 0)
    ImageDraw.Draw(mask).text((30, 110), word, font=font, fill=255, anchor="lm")
    mask = mask.crop(mask.getbbox())
    k = size * reg.sy / mask.height
    mask = mask.resize((round(mask.width * k * 1.25), round(mask.height * k)), Image.LANCZOS).rotate(turn, Image.BICUBIC, expand=True)
    x, y = reg.p(*at)
    reg.img.paste(Image.new("RGBA", mask.size, LETTERS + (255,)), (round(x - mask.width / 2), round(y - mask.height / 2)), mask)


def face():
    """The controller's face, looked at straight on."""
    x0, x1, y0, y1 = L.PAD_VIEW
    plastic = L.lit(L.pad_out(), share=0.8)
    reg = Region(L.REGIONS["face"], x1 - x0, y1 - y0, plastic)
    at = lambda x, y: (x - x0, y1 - y)  # noqa: E731
    dark = shade(plastic, -0.72)
    for side in (-1, 1):                                    # the d-pads' wells
        x, y = L.PADS["at"]
        arm, reach = L.PADS["arm"] + 0.7, L.PADS["reach"] + 0.7
        reg.circle(*at(side * x, y), 8.9, shade(plastic, -0.4))
        reg.circle(*at(side * x, y), 8.6, plastic)
        reg.rect_(*at(side * x - arm, y + reach), *at(side * x + arm, y - reach), dark, r=1.0)
        reg.rect_(*at(side * x - reach, y + arm), *at(side * x + reach, y - arm), dark, r=1.0)
    slanted(reg, "SELECT", at(-27.0, 3.4), 1.85, -23.0)
    slanted(reg, "START", at(-15.2, -2.0), 1.85, -23.0)
    slanted(reg, "B", at(14.7, -2.2), 2.4, 24.0)
    slanted(reg, "A", at(26.2, 3.0), 2.4, 24.0)
    (sx, sy), (w, h) = L.SWITCH["at"], L.SWITCH["size"]
    slot = [(sx - w / 2, sy + h / 2), (sx + w / 2, sy + h / 2), (sx + w / 2 - 3.4, sy - h / 2), (sx - w / 2 + 3.4, sy - h / 2)]
    reg.poly([at(*p) for p in slot], (190, 16, 22))
    stamped(reg, ink("virtualboy_logo.svg", None, 400), at(0.0, -33.6), (33.0, 8.3), LETTERS)
    y = (L.BLOCK["y"][1] + L.BLOCK["y"][2]) / 2
    reg.rect_(*at(-40.0, L.BLOCK["y"][1]), *at(40.0, y1 - 200.0), shade(plastic, -0.16))
    moulded(reg, ink("nintendo_logo.svg", "G", 600), at(0.0, y), (18.6, 4.6), shade(plastic, 0.1))
    return reg


# ---- The screens -----------------------------------------------------------------------------------------------------

def screen(draw_fn):
    """One eye's screen, red on black at twice its size, then softened as the LEDs' lines are."""
    w, h = L.REGIONS["title"][2:]
    img = Image.new("RGB", (w * 2, h * 2), SHADES[0])
    d = ImageDraw.Draw(img)
    draw_fn(d, w * 2, h * 2)
    img = img.resize((w, h), Image.LANCZOS)
    glow = img.filter(ImageFilter.GaussianBlur(1.6))
    return Image.blend(img, glow, 0.35)


def boot(d, w, h):
    """What the real one shows as it starts: its name in a frame, over a band of dots."""
    for x in range(round(w * 0.22), round(w * 0.78), 6):
        for y in range(round(h * 0.06), round(h * 0.94), 6):
            d.rectangle([x, y, x + 2, y + 2], fill=SHADES[2])
    d.rectangle([w * 0.09, h * 0.28, w * 0.91, h * 0.72], fill=SHADES[0], outline=SHADES[3], width=5)
    ink = wordmark(round(w * 0.68))
    d.bitmap((round((w - ink.width) / 2), round((h - ink.height) / 2)), ink, fill=SHADES[3])


def ship(d, cx, cy, s, colour):
    """The ship from behind: its wings and fin as lines."""
    pts = [(cx - 14 * s, cy + 4 * s), (cx, cy - 6 * s), (cx + 14 * s, cy + 4 * s), (cx + 5 * s, cy + 2 * s),
           (cx, cy + 6 * s), (cx - 5 * s, cy + 2 * s)]
    d.line(pts + pts[:1], fill=colour, width=max(2, round(1.4 * s)))
    d.line([(cx, cy - 6 * s), (cx, cy - 13 * s), (cx + 3 * s, cy - 6 * s)], fill=colour, width=max(2, round(1.2 * s)))


def grid(d, w, h, horizon, scroll):
    """A floor of red lines running into the distance from the horizon."""
    for k in range(-9, 10):
        d.line([(w / 2 + k * w * 0.12, h), (w / 2 + k * w * 0.012, horizon)], fill=SHADES[2], width=2)
    for k in range(9):
        t = ((k + scroll) % 9) / 9.0
        y = horizon + (h - horizon) * t ** 2.2
        d.line([(0, y), (w, y)], fill=SHADES[2], width=3 if t > 0.4 else 2)


def planet(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SHADES[1], outline=SHADES[2], width=3)
    d.arc([cx - r * 1.8, cy - r * 0.38, cx + r * 1.8, cy + r * 0.38], 160, 380, fill=SHADES[3], width=3)


def stars(d, w, h, seed):
    rng = random.Random(seed)
    for _ in range(26):
        x, y = rng.uniform(0, w), rng.uniform(0, h * 0.45)
        r = rng.choice((1.5, 2.0, 3.0))
        d.ellipse([x - r, y - r, x + r, y + r], fill=SHADES[rng.choice((2, 3))])


def title(d, w, h):
    stars(d, w, h, 3)
    planet(d, w * 0.78, h * 0.3, h * 0.12)
    f = ImageFont.truetype(FONTS + "ariblk.ttf", round(h * 0.2))
    d.text((w / 2, h * 0.52), "ODYSSEY", font=f, fill=SHADES[3], anchor="mm", stroke_width=4, stroke_fill=SHADES[1])
    ship(d, w * 0.5, h * 0.8, 3.4, SHADES[3])


def game(frame):
    def draw(d, w, h):
        horizon = h * 0.42
        stars(d, w, horizon / 0.45, 5)
        planet(d, w * 0.25, horizon - h * 0.08, h * 0.08)
        grid(d, w, h, horizon, frame * 0.5)
        for k, (x, y, s) in enumerate(((0.7, 0.55, 1.0), (0.32, 0.62, 1.4), (0.62, 0.75, 2.0))):
            r = 9 * s + frame * 3 * s
            cx, cy = w * x - frame * 10 * (k - 1), h * y + frame * 6 * s
            d.polygon([(cx + r * math.cos(a), cy + r * 0.8 * math.sin(a)) for a in
                       [2 * math.pi * j / 7 + k for j in range(7)]], outline=SHADES[3], fill=SHADES[1])
        ship(d, w * (0.5 + 0.05 * frame), h * 0.84, 3.0, SHADES[3])
        if frame:
            for j in range(4):
                y = h * 0.7 - j * h * 0.07
                d.line([(w * 0.55, y), (w * 0.55, y - h * 0.035)], fill=SHADES[3], width=3)
        f = ImageFont.truetype(FONTS + "arialbd.ttf", round(h * 0.07))
        d.text((w * 0.04, h * 0.05), "SCORE 0" + ("120" if frame == 0 else "250"), font=f, fill=SHADES[3])
    return draw


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), (20, 20, 22))
    for reg in (front(), oval(), face()):
        reg.paste(image)
    for name, draw in zip(L.SCREENS, (boot, title, game(0), game(1))):
        image.paste(screen(draw), L.REGIONS[name][:2])
    swatches(image, L.SWATCHES, TONES)
    path = os.path.join(out, "virtualboy_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
