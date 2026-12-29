"""The console theme's ZX81's printing (tools/console-models/zx81.py): one atlas, its regions as zx81_layout.py places them.

The computer's top seen from above (the moulded sinclair, ZX81 in orange-red, the rim and the membrane keyboard with every
key's letter, sign, keyword and block graphic at the scan's places), its two ends (the shells' joint, and the left one's
words), the RAM pack's face, the television's front, the keys the clip presses as they look pressed (dimpled under a finger),
and the swatches. The lettering is zx81_lettering.svg's, traced from public domain photographs, and sinclair_logo.svg's; the
keys' legends are Arial Narrow Bold and Arial, fitted to the scan's sizes. Run it with the system Python (Pillow, numpy;
ImageMagick on the PATH for the logo):

    python tools/console-models/zx81_print.py <out folder>

It writes zx81_print.png and zx81_screen.png (the glass's still, the video's first frame) there.
"""

import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zx81_layout as L  # noqa: E402
import zx81_screens as screens  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402
from zx_spectrum_print import grain, words  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
NARROW, REGULAR = "ARIALNB.TTF", "arial.ttf"


# ---- Lettering ---------------------------------------------------------------------------------------------------------

def traced(name):
    """A word's loops from zx81_lettering.svg."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "zx81_lettering.svg"), encoding="utf-8") as f:
        path = re.search(rf'id="{name}" d="([^"]*)"', f.read())[1]
    return [[tuple(map(float, point.split(","))) for point in loop[1:].split()] for loop in path.split("z")[:-1]]


def stamp(reg, coverage, colour, dx=0.0, dy=0.0, at=(0, 0)):
    """coverage (pixels of the region) in a colour, moved (dx, dy) millimetres."""
    reg.img.paste(colour + (255,), (round(at[0] + dx * reg.sx), round(at[1] + dy * reg.sy)), coverage)


def raised(reg, coverage, face, ground, at=(0, 0), edge=0.2):
    """Moulded letters: their face, lit along the top left and in shade along the bottom right."""
    stamp(reg, coverage, shade(ground, -0.6), edge, edge, at)
    stamp(reg, coverage, shade(ground, 0.32), -edge * 0.8, -edge * 0.8, at)
    stamp(reg, coverage, face, 0, 0, at)


def sinclair(reg, x, foot, length, ground):
    wide = round(length * reg.sx)
    logo = mask("sinclair_logo.svg", round(wide * 519.3 / 3840))
    logo = logo.resize((wide, round(length * 519.3 / 3840 * reg.sy)), Image.LANCZOS)
    left, bottom = reg.p(x, foot)
    raised(reg, logo, shade(ground, 0.14), ground, (round(left), round(bottom) - logo.height), 0.24)


# ---- The keys ----------------------------------------------------------------------------------------------------------

def arrow(reg, x, y, way, w=4.7, h=2.6):
    """5 to 8's outlined arrows, their middles at (x, y)."""
    shape = [(-1.0, 0.0), (0.0, -1.0), (0.0, -0.45), (1.0, -0.45), (1.0, 0.45), (0.0, 0.45), (0.0, 1.0)]
    turn = {"<": lambda a, b: (a, b), ">": lambda a, b: (-a, b), "^": lambda a, b: (b, a), "v": lambda a, b: (b, -a)}[way]
    points = [(x + a * w / 2, y + b * h / 2) for a, b in (turn(*p) for p in shape)]
    reg.line(points + points[:2], C["red"], 0.17)


def graphic(reg, x0, y0, cells, size=3.05):
    """A key's block graphic: a white square in a fine black line, a quarter each of white, black or chequer."""
    reg.rect_(x0, y0, x0 + size, y0 + size, C["ink"])
    inner, half = size - 0.26, size / 2 - 0.13
    for q, kind in enumerate(cells):
        a, b = x0 + 0.13 + half * (q % 2), y0 + 0.13 + half * (q // 2)
        if kind != "1":
            reg.rect_(a, b, a + half, b + half, C["key"])
        if kind == "2":
            step = inner / 12
            for i in range(6):
                for j in range(6):
                    if (i + j) % 2 == 0:
                        reg.rect_(a + i * step, b + j * step, a + (i + 1) * step, b + (j + 1) * step, C["ink"])


def sign(reg, name, right, top):
    """A letter key's red word or sign, at its top right."""
    text = L.SIGNS[name]
    if len(text) > 1 and text.isalpha():
        words(reg, text, right, top + 2.3, 1.55, C["red"], "r", across=0.97, face=REGULAR)
    elif text == "–":
        reg.rect_(right - 2.1, top + 1.95, right - 0.1, top + 2.3, C["red"])
    else:
        tall = {"**": 3.4, "*": 3.6}.get(text, 2.1 if text in "<=>=<>" else 2.5)
        words(reg, text, right - (0.0 if len(text) > 1 else 0.6), top + {"**": 4.2, "*": 4.5}.get(text, 2.9), tall, C["red"], "r",
              across=1.0, face=REGULAR)


def key_top(reg, name, x, y):
    """A key's printing, its middle at (x, y) in the region's millimetres."""
    w, d = L.KEY["width"] / 2, L.KEY["depth"] / 2
    left, right, top, foot = x - w, x + w, y - d, y + d
    reg.rect_(left, top, right, foot, C["key"], r=L.KEY["radius"])
    if name == "shift":
        words(reg, "SHIFT", x, y + 1.2, 2.35, C["red"], "m", across=1.0, face=NARROW)
    elif name == "newline":
        words(reg, "FUNCTION", x, top + 2.3, 1.6, C["red"], "m", face=NARROW, width=8.1)
        words(reg, "NEW", x, top + 5.1, 1.5, C["ink"], "m", across=1.0, face=REGULAR)
        words(reg, "LINE", x, top + 7.3, 1.5, C["ink"], "m", across=1.0, face=REGULAR)
    elif name == "space":
        words(reg, "SPACE", x + 0.4, foot - 1.4, 1.5, C["ink"], "m", face=REGULAR, width=7.2)
        words(reg, "£", right - 2.3, top + 3.2, 2.4, C["red"], "r", across=1.0, face=REGULAR)
    elif name == "stop":
        words(reg, ".", left + 2.6, foot - 2.4, 3.75, C["ink"], across=1.0, face=NARROW)
        words(reg, ",", right - 2.6, top + 2.6, 3.75, C["red"], "r", across=1.0, face=NARROW)
    else:
        words(reg, name.upper(), left + 1.5, foot - 1.3, 3.75, C["ink"], across=1.02, face=NARROW)
        if name == "0":                                                                       # its zero is crossed through
            reg.line([(left + 1.7, foot - 1.1), (left + 3.7, foot - 5.2)], C["ink"], 0.32)
        if name in L.BLOCKS:
            graphic(reg, right - 1.1 - 3.05, foot - 1.3 - 3.05, L.BLOCKS[name])
        if name.isdigit():
            text = L.LEGENDS[name]
            if len(text) == 1:
                arrow(reg, right - 3.6, top + 1.95, text)
            else:
                words(reg, text, right - (0.9 if len(text) > 5 else 1.1), top + 2.3, 1.55, C["red"], "r", across=0.97,
                      face=NARROW if name == "9" else REGULAR, width=8.1 if name == "9" else 9.0 if name == "0" else None)
        else:
            sign(reg, name, right - 1.1, top)


def membrane(reg):
    """The rim's inner edge, the film, and the keys with the words over and under them."""
    m, r = L.MEMBRANE, L.MEMBRANE["r"]
    (a, b), (c, d) = at(-m["x"], m["y"][1]), at(m["x"], m["y"][0])
    case = C["case"]
    reg.rect_(a - 0.45, b - 0.45, c + 0.45, d + 0.45, shade(case, 0.26), r=r + 0.45)
    reg.rect_(a - 0.45, b - 0.45, c, d, shade(case, -0.55), r=r + 0.45)
    reg.rect_(a, b, c, d, C["membrane"], r=r)
    for name, (x, y) in L.keys().items():
        x, y = at(x, y)
        key_top(reg, name, x, y)
        left, top, foot = x - L.KEY["width"] / 2 + 0.95, y - L.KEY["depth"] / 2, y + L.KEY["depth"] / 2
        over = "BREAK" if name == "space" else L.OVER.get(name)
        if over:
            words(reg, over, left, top - 0.7, 1.52, C["words"], across=1.02, face=REGULAR)
        if name in L.UNDER:
            words(reg, L.UNDER[name].replace("_", " "), left, foot + 2.1, 1.52, C["words"], across=1.02, face=REGULAR)


# ---- The regions -------------------------------------------------------------------------------------------------------

def at(x, y):
    """A point of the computer, seen from above, in the top region's millimetres."""
    return x + L.WIDTH / 2 + L.MARGIN, L.DEPTH + L.MARGIN - y


def top():
    reg = Region(L.REGIONS["top"], L.WIDTH + 2 * L.MARGIN, L.DEPTH + 2 * L.MARGIN, C["case"])
    # The rim's front edge is darker: in the grid it's a line under a pixel wide, and lit it breaks into dots.
    a, b = at(-L.WIDTH / 2 - L.MARGIN, 2.7)
    reg.rect_(a, b, a + L.WIDTH + 2 * L.MARGIN, L.DEPTH + 2 * L.MARGIN, shade(C["case"], -0.42))
    grain(reg.img, (0, 0, reg.img.width, round(reg.p(0, L.DEPTH + L.MARGIN - L.MEMBRANE["y"][1])[1])), 4, 81)
    membrane(reg)
    x, y, length = L.SINCLAIR
    sinclair(reg, *at(x, y), length, C["case"])
    name = loops_mask(reg.img.size, lambda x, y: reg.p(x + L.WIDTH / 2 + L.MARGIN, L.DEPTH + L.MARGIN + y), traced("zx81"))
    raised(reg, name, C["name"], C["case"])
    return reg


def end(name, side):
    """An end seen from outside: the left one's back is at its left, the right one's front. The shells' joint, and on the
    left the words under its sockets."""
    long, tall = L.DEPTH + 2 * L.MARGIN, 42.0
    reg = Region(L.REGIONS[name], long, tall, C["case"])

    def p(y, z):
        return (L.DEPTH + L.MARGIN - y if side < 0 else y + L.MARGIN), tall - z
    joint = [p(y, z) for y, z in [(-2.0, L.SEAM[0][1])] + L.SEAM + [(L.DEPTH + 2.0, L.SEAM[-1][1])]]
    reg.poly(joint + [p(L.DEPTH + 2.0, 0.0), p(-2.0, 0.0)], C["lower"])
    reg.line(joint, shade(C["case"], -0.55), 0.5)
    if side < 0:
        for word in ("tv", "ear", "mic", "power"):
            ink = loops_mask(reg.img.size, lambda x, y: reg.p(L.DEPTH + L.MARGIN + x, tall + y), traced(word))
            stamp(reg, ink, (188, 190, 192))
    return reg


def pack():
    """The RAM pack's face."""
    (x0, x1), (z0, z1) = L.PACK["x"], L.PACK["z"]
    reg = Region(L.REGIONS["pack"], x1 - x0, z1 - z0, C["pack"])
    x, y, length = L.PACK["sinclair"]
    sinclair(reg, x, y + length * 519.3 / 3840, length, C["pack"])
    a, b = L.PACK["ram"]
    raised(reg, loops_mask(reg.img.size, lambda x, y: reg.p(x + a, y + b), traced("ram")), C["name"], C["pack"], edge=0.12)
    return reg


def pressed():
    """The keys the clip presses, as they look with a finger on them: the film dimpled, its near side catching the light."""
    x0, y0, w, h = L.REGIONS["pressed"]
    out = Image.new("RGB", (w, h), C["membrane"])
    wide, deep = L.pressed_cell()
    yy, xx = np.mgrid[0:deep, 0:wide]
    u, v = (xx + 0.5) / wide * 2 - 1, (yy + 0.5) / deep * 2 - 1
    dip = np.clip(1 - (u * u + v * v), 0, 1) ** 0.7
    light = 0.88 - 0.30 * dip + 0.30 * v * np.sqrt(np.clip(1 - np.maximum(abs(u), abs(v)), 0, 1))
    for name in L.PRESSED:
        reg = Region((0, 0, wide, deep), L.KEY["width"], L.KEY["depth"], C["membrane"])
        key_top(reg, name, L.KEY["width"] / 2, L.KEY["depth"] / 2)
        piece = Image.new("RGB", (wide, deep))
        reg.paste(piece)
        piece = Image.fromarray((np.asarray(piece, float) * light[..., None]).clip(0, 255).astype(np.uint8))
        rx, ry, _, _ = L.pressed_region(name)
        out.paste(piece, (rx - x0, ry - y0))
    return out


def television():
    """Its front at its full size: the case, the sunken panel's edge, the loudspeaker's ribs, the tuner's ring."""
    T, cream = L.TV, C["cream"]
    w, h = T["width"], T["height"]
    reg = Region(L.REGIONS["tv"], w, h, cream)

    def p(x, z):
        return x + w / 2, h - z
    x0, x1, z0, z1 = T["ribs"]
    z = z0
    while z < z1:
        (a, b), (c, d) = p(x0, z + T["rib"]), p(x1, z)
        reg.rect_(a, b, c, b + 1.5, shade(cream, 0.12))
        reg.rect_(a, d - 1.5, c, d, shade(cream, -0.42))
        z += T["rib"]
    x, z, r, _ = T["volume"]
    reg.circle(*p(x, z), r + 2.0, fill=shade(cream, -0.22))
    x, z, r, _ = T["dial"]
    reg.circle(*p(x, z), r + 1.5, fill=shade(cream, -0.35))
    return reg


# ---- The atlas ---------------------------------------------------------------------------------------------------------

def atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for drawn in (top(), end("left", -1), end("right", 1), pack(), television()):
        drawn.paste(image)
    image.paste(pressed(), L.REGIONS["pressed"][:2])
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 30, y - 30, x + 30, y + 30], fill=C[name])
    return image


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, image in (("zx81_print.png", atlas()), ("zx81_screen.png", screens.frame(0))):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
