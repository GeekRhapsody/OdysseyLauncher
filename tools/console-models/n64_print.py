"""The Nintendo 64's printing (n64_print.png and n64_media.png), for the console theme's Nintendo 64 and 64DD models
(n64.py, n64dd.py), laid out as n64_layout.REGIONS and MEDIA say.

`print`: the console from above (what is moulded in the case: Nintendo's name behind the slot, ON and OFF, POWER, RESET
and MEMORY EXPANSION; the dark gap round the lid) and swatches. `media`: the window (NINTENDO 64 over the cube N), the
controller from above (its buttons, the D-pad's dish, the stick's bowl, Nintendo's name) and the cartridge's label (a
made-up game, Odyssey).

Nintendo's name in its rounded frame and the NINTENDO 64 wordmark are the real ones (nintendo_logo.svg and
nintendo64_wordmark.svg: Wikimedia Commons' Nintendo.svg and Nintendo_64_wordmark.svg, public domain as text logos),
each drawn from its shape in our ink. The cube N is traced from Evan-Amos's photograph of the window. Run it with the
system Python (Pillow) and ImageMagick's `magick`:

    python tools/console-models/n64_print.py <out folder>
"""

import io
import math
import os
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import n64_layout as L  # noqa: E402
from dreamcast_print import shade, soft, stamp  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

CASE = rgb(L.COLOURS["case"])
PAD = rgb(L.COLOURS["controller"])
INK = dict(green=(74, 178, 60), blue=(18, 84, 190), red=(208, 26, 54), yellow=(250, 206, 24))
LETTERS = "C:/Windows/Fonts/ARIALNB.TTF"

# The cube N in the window, (x, z) in millimetres, back to front.
CUBE = [("green", [(-6.7, 47.5), (-4.5, 46.7), (-1.8, 41.2), (-1.6, 45.6), (0.4, 44.8), (0.2, 35.8), (-2.1, 36.6),
                   (-4.8, 42.5), (-4.9, 37.9), (-7.1, 38.7)]),
        ("yellow", [(-6.7, 47.5), (-4.6, 48.4), (-2.5, 47.5), (-4.5, 46.7)]),
        ("red", [(-4.5, 46.7), (-2.5, 47.5), (-1.6, 45.6), (-1.8, 41.2)]),
        ("blue", [(-4.8, 42.5), (-3.0, 38.7), (-4.9, 37.9)]),
        ("green", [(-2.5, 47.5), (-1.5, 49.6), (0.4, 48.8), (-1.1, 46.1), (-1.6, 45.6)]),
        ("yellow", [(-1.5, 49.6), (0.6, 50.5), (2.5, 49.5), (0.4, 48.8)]),
        ("blue", [(0.4, 48.8), (2.5, 49.5), (2.4, 46.1), (0.6, 46.6), (-1.1, 46.1)]),
        ("yellow", [(-1.6, 45.6), (0.5, 46.5), (2.6, 45.6), (0.4, 44.8)]),
        ("blue", [(0.4, 44.8), (2.6, 45.6), (5.4, 41.6), (5.5, 46.8), (7.5, 47.6), (7.2, 38.8), (5.1, 37.9), (2.3, 41.7),
                  (2.1, 36.6), (0.2, 35.8)]),
        ("red", [(2.3, 41.7), (5.1, 37.9), (2.7, 38.8), (2.2, 39.4)]),
        ("green", [(2.4, 46.1), (3.6, 47.6), (5.5, 46.8), (5.4, 41.6), (2.6, 45.6)]),
        ("yellow", [(3.6, 47.6), (5.5, 48.4), (7.5, 47.6), (5.5, 46.8)])]


def coverage(svg, channel, height):
    """An SVG's ink, cropped, height pixels high: where `channel` of what it draws on white is bright (Nintendo's white
    name on red) or, for None, wherever it draws."""
    png = subprocess.run(["magick", "-background", "white", "-density", "600", os.path.join(HERE, svg), "-resize",
                          f"x{height}", "png:-"], check=True, capture_output=True).stdout
    drawn = Image.open(io.BytesIO(png)).convert("RGBA")
    drawn = Image.alpha_composite(Image.new("RGBA", drawn.size, "white"), drawn).convert("RGB")
    ink = ImageChops.invert(drawn.convert("L")).point(lambda v: min(255, v * 2)) if channel is None \
        else drawn.getchannel(channel)
    return ink.crop(ink.getbbox())


def name(reg, at, size, base):
    """Nintendo's name in its frame, sunk in the plastic: its floor dark, its lower edge catching the light."""
    logo = coverage("nintendo_logo.svg", "G", 900)
    d = size[1] * 0.035
    for dy, tone in ((d, 0.24), (-d * 0.7, -0.5), (0.0, -0.3)):
        stamp(reg, logo, at[0], at[1] + dy, size[1], shade(base, tone))


def moulded(reg, word, at, size, base):
    """A word in the tall narrow letters moulded in the plastic, drawn to its measured (w, h): lit above, shaded below."""
    font = ImageFont.truetype(LETTERS, 200)
    x0, y0, x1, y1 = font.getbbox(word)
    ink = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(ink).text((-x0, -y0), word, font=font, fill=255)
    ink = ink.resize((round(size[0] * reg.sx), round(size[1] * reg.sy)), Image.LANCZOS)
    d = size[1] * 0.06
    for dy, tone in ((-d, 0.22), (d, -0.42), (0.0, -0.2)):
        x, y = reg.p(at[0], at[1] + dy)
        corner = (round(x - ink.width / 2), round(y - ink.height / 2))
        reg.img.paste(Image.new("RGBA", ink.size, shade(base, tone) + (255,)), corner, ink)


# ---- The console -------------------------------------------------------------------------------------------------------

def top():
    """The console from above: x across (-WIDTH/2 at the left), y down from the back to the front."""
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, CASE)

    def at(x, y):
        return x + L.WIDTH / 2, L.DEPTH - y
    name(reg, at(*L.LOGO["at"]), L.LOGO["size"], CASE)
    x, (y0, y1), r = L.LID["x"], L.LID["y"], L.LID["r"]
    reg.rect_(*at(-x - 0.1, y1 + 0.1), *at(x + 0.1, y0 - 0.1), None, r=r, outline=shade(CASE, -0.72), width=0.75)
    lx, l0, l1 = L.LID["latch"]
    reg.rect_(*at(-lx, l1 + 0.6), *at(lx, l0), shade(CASE, -0.62), r=1.2)
    for dot in L.LID["dots"]:
        reg.circle(*at(dot, L.LID["dots_y"]), 0.75, shade(CASE, -0.4))
        reg.circle(*at(dot, L.LID["dots_y"] - 0.2), 0.42, shade(CASE, 0.35))
    moulded(reg, "MEMORY EXPANSION", at(0.0, L.LID["text_y"]), (25.6, 3.1), CASE)
    for word, (x, y) in (("ON", L.MARKS["on"]), ("OFF", L.MARKS["off"])):
        reg.circle(*at(x, y), 0.8, shade(CASE, -0.35))
        moulded(reg, word, at(x - 4.6, y), (1.75 * len(word), 2.8), CASE)
    for word, spec, y, wide in (("POWER", L.POWER, 36.3, 13.2), ("RESET", L.RESET, 36.0, 11.4)):
        moulded(reg, word, at(spec["at"][0], y), (wide, 5.6), CASE)
    return reg


def window():
    """The window from in front."""
    x0, x1, z0, z1 = L.WINDOW_VIEW
    reg = Region(L.MEDIA["window"], x1 - x0, z1 - z0, (9, 9, 11))

    def at(x, z):
        return x - x0, z1 - z
    mark = coverage("nintendo64_wordmark.svg", None, 700)
    ImageDraw.Draw(mark).rectangle([mark.width * 0.845, mark.height * 0.8, mark.width * 0.885, mark.height], fill=0)
    wide = L.WORDMARK["right"] - L.WORDMARK["left"]                           # without its (R)
    high = wide * mark.height / mark.width
    stamp(reg, mark, *at((L.WORDMARK["left"] + L.WORDMARK["right"]) / 2, L.WORDMARK["bottom"] + high / 2), high,
          (214, 214, 216))
    for ink, points in CUBE:
        reg.poly([at(x, z) for x, z in points], INK[ink])
    return reg


# ---- The controller ----------------------------------------------------------------------------------------------------

def arrow(reg, x, y, way, size, base):
    """An arrowhead moulded in a button, pointing way: up, down, left or right."""
    points = [(0.0, 0.62), (0.55, -0.42), (-0.55, -0.42)]
    turn = dict(up=0, left=90, down=180, right=270)[way]
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    shape = [(x + size * (c * a - s * b), y - size * (s * a + c * b)) for a, b in points]
    reg.poly(shape, shade(base, 0.1))
    reg.line(shape + shape[:1], shade(base, -0.24), size * 0.1)


def dpad(reg, at):
    (dx, dy), reach, arm = L.PAD["dpad"]
    soft(reg, [at(dx + L.PAD["dpad_dish"] * math.cos(math.radians(a)), dy + L.PAD["dpad_dish"] * math.sin(math.radians(a)))
               for a in range(0, 361, 6)], 0.5, shade(PAD, -0.14), 0.25)
    tone = (76, 76, 80)
    for grow, fill in ((1.0, (38, 38, 40)), (-0.02, tone)):
        a, b = reach + grow, arm / 2 + grow
        reg.rect_(*at(dx - a, dy + b), *at(dx + a, dy - b), fill, r=1.0)
        reg.rect_(*at(dx - b, dy + a), *at(dx + b, dy - a), fill, r=1.0)
    reg.circle(*at(dx, dy), 2.3, shade(tone, -0.12))
    for way, (ax, ay) in dict(up=(0, 1), down=(0, -1), left=(-1, 0), right=(1, 0)).items():
        arrow(reg, *at(dx + 7.9 * ax, dy + 7.9 * ay), way, 3.4, tone)


def pad():
    """The controller from above."""
    x0, x1, y0, y1 = L.PAD_VIEW
    reg = Region(L.MEDIA["pad"], x1 - x0, y1 - y0, PAD)
    p = L.PAD

    def at(x, y):
        return x - x0, y1 - y
    name(reg, at(*p["logo"][0]), p["logo"][1], PAD)
    dpad(reg, at)
    ring = p["stick"]["ring"]
    reg.circle(*at(0.0, 0.0), ring + 0.5, shade(PAD, -0.45))
    reg.circle(*at(0.0, 0.0), ring - 0.1, (78, 78, 82))
    cap = p["stick"]["cap"]
    reg.circle(*at(0.0, 0.0), cap + 0.6, (186, 186, 186))
    for r in (2.2, 3.5, 4.8, 6.1):                         # the cap's ridges
        reg.circle(*at(0.0, 0.0), r, outline=(148, 148, 149), width=0.35)
    reg.circle(*at(0.0, 0.0), 0.7, (50, 50, 52))
    cx = sum(x for x, _ in p["c"].values()) / 4
    cy = sum(y for _, y in p["c"].values()) / 4
    reg.circle(*at(cx, cy), 10.8, outline=shade(PAD, -0.34), width=0.5)
    moulded(reg, "C", at(cx, cy), (2.9, 5.6), PAD)
    (sx, sy), (ax, ay), (bx, by) = (p[k][0] for k in ("start", "a", "b"))
    reg.line([at(ax, ay), at(bx, by)], shade(PAD, -0.34), 2.2)
    reg.line([at(ax, ay), at(bx, by)], shade(PAD, -0.06), 1.3)
    reg.circle(*at(sx, sy), 7.5, shade(PAD, -0.07))
    tones = dict(start=(206, 44, 34), a=(38, 58, 176), b=(18, 132, 78), c=(248, 196, 34))
    for key, (x, y), r in [(k, *p[k]) for k in ("start", "a", "b")] + [("c", at_, p["c_r"]) for at_ in p["c"].values()]:
        reg.circle(*at(x, y), r + 0.55, shade(PAD, -0.72))
        reg.circle(*at(x, y), r + 0.1, tones[key])
    for word, size in (("START", (8.7, 3.9)), ("A", (3.6, 5.5)), ("B", (3.2, 5.5))):
        moulded(reg, word, at(*p[word.lower()][0]), size, tones[word.lower()])
    for way, (x, y) in p["c"].items():
        arrow(reg, *at(x, y), way, 3.2, tones["c"])
    return reg


def label():
    """The cartridge's label."""
    lw, lh = L.CART["label"]
    reg = Region(L.MEDIA["label"], lw, lh, (20, 14, 40))
    art = space((736, 416))
    ship(ImageDraw.Draw(art), 250, 250, 3.4, "#FFFFFF", "#FFB23C")
    size = reg.img.size
    scale = size[1] / art.height
    art = art.convert("RGB").resize((round(art.width * scale), size[1]), Image.LANCZOS)
    left = (art.width - size[0]) // 2
    reg.img.paste(art.crop((left, 0, left + size[0], size[1])), (0, 0))
    reg.text("ODYSSEY", "ariblk.ttf", 10.6, lw / 2, 9.6, (20, 10, 40))
    reg.text("ODYSSEY", "ariblk.ttf", 10.6, lw / 2 - 0.5, 9.0, (255, 214, 70))
    reg.rect_(lw - 14.0, lh - 14.6, lw - 2.0, lh - 2.0, (244, 244, 244), r=0.8)
    for ink, points in CUBE:
        reg.poly([(lw - 8.1 + x * 0.6, lh - 7.4 - (z - 43.2) * 0.6) for x, z in points], INK[ink])
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    grey = (148, 149, 151)
    tones = dict(case=CASE, lower=shade(CASE, -0.05), line=shade(CASE, -0.75), black=(14, 14, 16), vent=(20, 20, 22),
                 inside=(34, 34, 37), flap=(140, 141, 143), ring=grey, hole=(26, 26, 28), lit=(255, 52, 36),
                 unlit=(46, 36, 38), cart=(126, 127, 130), foot=(24, 24, 26), cable=(44, 44, 47), plug=(140, 140, 142),
                 nose=(36, 36, 39), knob=shade(CASE, -0.08))
    for kind, regions in (("print", (top(),)), ("media", (window(), pad(), label()))):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE if kind == "print" else PAD)
        for reg in regions:
            reg.paste(image)
        if kind == "print":
            d = ImageDraw.Draw(image)
            for swatch, (x, y) in L.SWATCHES.items():
                d.rectangle([x - 16, y - 16, x + 16, y + 16], fill=tones[swatch])
        path = os.path.join(out, f"n64_{kind}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
