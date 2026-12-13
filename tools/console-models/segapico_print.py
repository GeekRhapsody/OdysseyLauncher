"""The Sega Pico card's printing (segapico_print.png), for the console theme's Sega Pico model (segapico.py).

Laid out as segapico_layout.REGIONS says, each region in millimetres as the model's UVs map it: the base from above (the
yellow pad with its grid of red dots, the wells round the buttons, the pen's channel), the lid's inner face (the book's
recess, the yellow page sensor, the three lights, PICO), the lid's outer face seen from behind (the PICO sticker and
SEGA), the Storyware book's four pages (a made-up game from tools/made-up-games, its paintings, logo and screens as a
picture book's spreads) and swatches. Make the made-up games' library first (tools/made-up-games/README.md), then run it
with the system Python (Pillow, numpy, scipy):

    python tools/console-models/segapico_print.py artifacts/made-up-games <out folder>
"""

import os
import sys

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screens_print as S  # noqa: E402
import segapico_layout as L  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(hex_) for name, hex_ in L.COLOURS.items()}


def top():
    """The base from above: a across from its left, b down from its back edge (y = DEPTH)."""
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, C["teal"])

    def at(x, y):
        return x + L.WIDTH / 2, L.DEPTH - y

    x0, x1, y0, y1 = L.PAD["rect"]
    reg.rect_(*at(x0 - 3.0, y1 + 3.0), *at(x1 + 3.0, y0 - 3.0), shade(C["teal"], -0.18), r=L.PAD["r"] + 3.0)
    reg.rect_(*at(x0, y1), *at(x1, y0), C["yellow"], r=L.PAD["r"])
    cols, rows = L.PAD["dots"]
    for i in range(cols):
        for j in range(rows):
            x = x0 + (x1 - x0) * (i + 0.5) / cols
            y = y0 + (y1 - y0) * (j + 0.5) / rows
            reg.circle(*at(x, y), 1.1, C["ink"])
    rx, ry = L.RED["at"]
    reg.circle(*at(rx, ry), L.RED["r"] + 4.0, shade(C["teal"], -0.18))
    ax, ay = L.ARROWS["at"]
    reg.circle(*at(ax, ay), L.ARROWS["step"] + L.ARROWS["r"] + 3.5, shade(C["teal"], -0.18))
    reg.circle(*at(ax, ay), 4.0, shade(C["teal"], -0.3))
    cx0, cx1, cy0, cy1 = L.CHANNEL["rect"]
    reg.rect_(*at(cx0, cy1), *at(cx1, cy0), C["dark"], r=(cx1 - cx0) / 2)
    reg.text("SEGA", "ariblk.ttf", 9.0, *at(-128.0, 28.0), shade(C["teal"], -0.3))
    return reg


def lid():
    """The lid's inner face: a across from its left, b down from its top."""
    w, h = L.LID["size"]
    reg = Region(L.REGIONS["lid"], w, h, C["violet"])

    def at(u, v):
        return u + w / 2, h - v

    u0, u1, v0, v1 = L.RECESS["rect"]
    reg.rect_(*at(u0, v1), *at(u1, v0), shade(C["violet"], -0.25), r=L.RECESS["r"])
    s0, s1, t0, t1 = L.SENSOR["rect"]
    reg.rect_(*at(s0, t1), *at(s1, t0), C["yellow"], r=3.0)
    reg.rect_(*at(s0 + 4.0, t1 - 6.0), *at(s1 - 4.0, t1 - 9.0), shade(C["yellow"], -0.2), r=1.0)
    for u, v in L.LIGHTS:
        reg.circle(*at(u, v), 2.4, C["light"])
    reg.text("PICO", "ariblk.ttf", 7.0, *at(-130.0, 197.0), C["yellow"], anchor="lm")
    return reg


def lid_back():
    """The lid's outer face seen from behind (its left the Pico's right): the PICO sticker and SEGA."""
    w, h = L.LID["size"]
    reg = Region(L.REGIONS["lid_back"], w, h, C["teal"])
    reg.rect_(70.0, 20.0, w - 70.0, 112.0, shade(C["teal"], 0.06), r=10.0)
    reg.poly([(108.0, 44.0), (236.0, 38.0), (232.0, 78.0), (104.0, 84.0)], C["violet"])
    reg.text("PICO", "ariblk.ttf", 26.0, 170.0, 61.0, C["yellow"])
    reg.text("SEGA", "ariblk.ttf", 13.0, w / 2, 100.0, C["blue"])
    return reg


def page(name, picture, game, logo=False, words=None):
    """One of the book's pages: a picture with a rounded frame, the game's logo over it or words under it."""
    w, h = L.PAGE
    reg = Region(L.REGIONS[name], w, h, C["page"])
    a, b, c, d = reg.box(8.0, 8.0, w - 8.0, h - (30.0 if words else 8.0))
    art = ImageOps.fit(picture.convert("RGB"), (round(c - a), round(d - b)), Image.LANCZOS, centering=(0.5, 0.45))
    mask = Image.new("L", art.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, art.width - 1, art.height - 1], radius=round(8 * reg.sx), fill=255)
    reg.img.paste(art, (round(a), round(b)), mask)
    if logo:
        k = min((c - a) * 0.86 / game.logo.width, (d - b) * 0.3 / game.logo.height)
        sized = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
        reg.img.alpha_composite(sized, (round((a + c - sized.width) / 2), round(b + 6 * reg.sy)))
    for k, line in enumerate(words or ()):
        reg.text(line, "comicbd.ttf", 7.5, w / 2, h - 21.0 + 10.0 * k, C["blue"])
    reg.rect_(1.0, 1.0, w - 1.0, h - 1.0, None, r=3.0, outline=shade(C["page"], -0.15), width=0.8)
    return reg


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    game = S.made_up(*L.MADE_UP, made_up)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["teal"])
    regions = [top(), lid(), lid_back(),
               page("page_l1", game.keyart, game, logo=True),
               page("page_r1", game.shot, game, words=("Touch a gem", "with the pen!")),
               page("page_l2", game.keyart.crop((0, game.keyart.height * 2 // 5, game.keyart.width * 3 // 5,
                                                  game.keyart.height)), game, words=("Find the", "matching colours")),
               page("page_r2", ImageOps.mirror(game.keyart), game, words=("Now press", "the red button!"))]
    for reg in regions:
        reg.paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 12, y - 12, x + 11, y + 11], fill=C[name])
    image.save(os.path.join(out, "segapico_print.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
