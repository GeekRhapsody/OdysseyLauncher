"""The GP32 card's printing and screens (gp32_print.png, gp32_media.png), for the console theme's GP32 model (gp32.py).

`gp32_print.png`, laid out as gp32_layout.REGIONS says, each region in millimetres as the model's UVs map it: the face
(the greige frame with GAME PARK in its oval under the dark window; the D-pad's ring and its cross, START, SELECT, A and
B, each button's letter or name, the speakers' holes), the raised middle of the back (the black label, the batteries'
door with OPEN and GAME PARK moulded in it), the SmartMedia card's label (a made-up game from tools/made-up-games: its
painting and logo) and its gold contacts, and swatches. `gp32_media.png`: the screens at the 320 x 240 TFT's pixels:
the start-up screen, the made-up game's title and two moments of it. Make the made-up games' library first
(tools/made-up-games/README.md), then run it with the system Python (Pillow, numpy, scipy):

    python tools/console-models/gp32_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp32_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(hex_) for name, hex_ in L.COLOURS.items()}
WHITE = (236, 236, 232)


def speaker(reg, at, x, z):
    for radius, count in L.SPEAKER["rings"]:
        for k in range(count):
            a = 2 * math.pi * k / count
            reg.circle(*at(x + radius * math.cos(a), z + radius * math.sin(a)), L.SPEAKER["hole"], C["dark"])


def face():
    x0, x1, z0, z1 = L.SPAN
    reg = Region(L.REGIONS["face"], x1 - x0, z1 - z0, C["body"])

    def at(x, z):
        return x - x0, z1 - z

    fx0, fx1, fz0, fz1 = L.FRAME["rect"]
    reg.rect_(*at(fx0, fz1), *at(fx1, fz0), C["frame"], r=L.FRAME["r"])
    wx0, wx1, wz0, wz1 = L.WINDOW["rect"]
    reg.rect_(*at(wx0, wz1), *at(wx1, wz0), C["lcd"], r=L.WINDOW["r"])
    (ex, ez), (ew, eh) = L.EMBLEM["at"], L.EMBLEM["size"]
    reg.rect_(*at(ex - ew / 2, ez + eh / 2), *at(ex + ew / 2, ez - eh / 2), None, r=eh / 2,
              outline=shade(C["frame"], -0.3), width=0.35)
    reg.text("GAME PARK", "arialbd.ttf", 2.5, *at(ex, ez), shade(C["frame"], -0.3))

    dx, dz = L.DPAD["at"]
    reg.circle(*at(dx, dz), L.DPAD["ring"], shade(C["body"], -0.05))
    reg.circle(*at(dx, dz), L.DPAD["ring"] - 1.2, C["body"])
    reg.circle(*at(dx, dz), L.DPAD["r"], C["button"])
    arm, half = L.DPAD["arm"], L.DPAD["half"]
    cross = shade(C["button"], 0.08)
    reg.rect_(*at(dx - half, dz + arm), *at(dx + half, dz - arm), cross, r=0.8)
    reg.rect_(*at(dx - arm, dz + half), *at(dx + arm, dz - half), cross, r=0.8)
    reg.circle(*at(dx, dz), 1.6, shade(C["button"], -0.08))

    r = L.BUTTONS["r"]
    for name in ("a", "b"):
        x, z = L.BUTTONS[name]
        reg.circle(*at(x, z), r, C["button"])
        reg.text(name.upper(), "arialbd.ttf", 5.4, *at(x, z), shade(C["button"], -0.35))
    for name, side in (("start", -1), ("select", 1)):
        x, z = L.BUTTONS[name]
        reg.circle(*at(x, z), L.BUTTONS["small"], C["button"])
        reg.text(name.upper(), "arial.ttf", 2.6, *at(x + side * (L.BUTTONS["small"] + 1.2), z - 3.6), C["print"],
                 anchor="lm" if side > 0 else "rm")
    for x, z in L.SPEAKERS:
        speaker(reg, at, x, z)
    return reg


def rear():
    """The raised middle of the back, seen from behind: its left is the GP32's right."""
    bx0, bx1, bz0, bz1 = L.BLOCK["rect"]
    reg = Region(L.REGIONS["rear"], bx1 - bx0, bz1 - bz0, C["body"])

    def at(x, z):
        return x - bx0, bz1 - z

    lx0, lx1, lz0, lz1 = L.LABEL["rect"]
    reg.rect_(*at(lx0, lz1), *at(lx1, lz0), (18, 18, 20), r=2.0)
    reg.text("GAME PARK", "arialbd.ttf", 3.0, *at(lx0 + 4.0, lz1 - 4.0), WHITE, anchor="lm")
    for k, line in enumerate(("MODEL NO : GP32-001", "BATTERY : (AA)1.5V x 2", "ADAPTER INPUT 3V 300mA")):
        reg.text(line, "arial.ttf", 1.7, *at(lx0 + 4.0, lz1 - 8.0 - 2.8 * k), WHITE, anchor="lm")
    reg.text("MADE IN KOREA", "arialbd.ttf", 2.0, *at(lx0 + 4.0, lz0 + 3.5), WHITE, anchor="lm")
    dx0, dx1, dz0, dz1 = L.DOOR["rect"]
    reg.rect_(*at(dx0, dz1), *at(dx1, dz0), None, r=2.0, outline=shade(C["body"], -0.25), width=0.4)
    reg.text("OPEN", "arial.ttf", 2.2, *at(0.0, dz1 - 3.0), shade(C["body"], -0.3))
    reg.text("GAME PARK", "arial.ttf", 6.0, *at(4.0, (dz0 + dz1) / 2 - 3.0), shade(C["body"], -0.1))
    return reg


def card(game):
    w, _, h = L.CARD["size"]
    reg = Region(L.REGIONS["card"], w, h, C["card"])
    a, b, c, d = reg.box(2.0, 2.0, w - 2.0, h - 6.0)
    reg.img.paste(ImageOps.fit(game.keyart, (round(c - a), round(d - b)), Image.LANCZOS, centering=(0.5, 0.4)),
                  (round(a), round(b)))
    k = min((c - a) * 0.88 / game.logo.width, (d - b) * 0.34 / game.logo.height)
    logo = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
    reg.img.alpha_composite(logo, (round((a + c - logo.width) / 2), round(b + 1.5 * reg.sy)))
    reg.text("SmartMedia", "arialbd.ttf", 2.4, w / 2, h - 3.0, WHITE)
    return reg


def pads():
    """The card's other side, seen from the front: its gold contacts near its top."""
    w, _, h = L.CARD["size"]
    reg = Region(L.REGIONS["pads"], w, h, C["card"])
    reg.rect_(4.0, 3.0, w - 4.0, 14.0, C["gold"], r=1.0)
    for k in range(11):
        x = 5.5 + k * (w - 11.0) / 10
        reg.line([(x, 3.5), (x, 13.5)], shade(C["gold"], -0.3), 0.25)
    return reg


def boot():
    w, h = L.SCREEN["pixels"]
    img = Image.new("RGB", (w, h), (8, 10, 40))
    d = ImageDraw.Draw(img)
    for y in range(h):                                     # a deep blue fading down
        d.line([(0, y), (w, y)], fill=(8, 10 + y // 12, 40 + y // 3))
    d.text((w / 2, h * 0.42), "GP32", font=ImageFont.truetype(FONTS + "ariblk.ttf", 72), fill=(70, 70, 210),
           anchor="mm")
    d.text((w / 2, h * 0.66), "GAME PARK", font=ImageFont.truetype(FONTS + "arialbd.ttf", 18), fill=(230, 230, 240),
           anchor="mm")
    return img


def screens(game):
    size = L.SCREEN["pixels"]
    title = S.title(game, size)
    game1, game2 = S.play(game, size)
    return dict(boot=boot(), title=title, game1=game1, game2=game2)


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    game = S.made_up(*L.MADE_UP, made_up)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["body"])
    for reg in (face(), rear(), card(game), pads()):
        reg.paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 12, y - 12, x + 11, y + 11], fill=C[name])
    image.save(os.path.join(out, "gp32_print.png"), optimize=True)
    media = Image.new("RGB", (L.ATLAS, L.ATLAS), (0, 0, 0))
    for name, img in screens(game).items():
        x, y, w, h = L.MEDIA_REGIONS[name]
        media.paste(img.convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
    media.save(os.path.join(out, "gp32_media.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
