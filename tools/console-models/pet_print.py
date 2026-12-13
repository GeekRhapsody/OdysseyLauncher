"""The Commodore PET card's printing and screens (pet_print.png, pet_media.png), for the console theme's PET model
(pet.py).

`pet_print.png`, laid out as pet_layout.REGIONS says, each region in millimetres as the model's UVs map it: the black
band (the Commodore mark and commodore, PET with 2001 Series under it, personal computer), the keys' tops from above
along the deck's slope (each key's face, a lighter square sunk in its middle, its legend and, on the main keys, the
graphics character over it), the cassette deck's housing round its door (the piano keys' names, the deck's badge), the
door's smoked window, the cassette (a made-up game from tools/made-up-games: its label, its window and the tape's two
spools) and swatches. `pet_media.png`: the screens, 40 x 25 characters of 8 x 8 pixels, light on dark: BASIC's start-up
screen, LOAD typed key by key, PRESS PLAY ON TAPE #1, OK and SEARCHING, FOUND and LOADING, READY. and RUN, and two
frames of the game drawn in the PET's quarter-block graphics (its screenshot cut to 80 x 50 blocks). Make the made-up
games' library first (tools/made-up-games/README.md), then run it with the system Python (Pillow, numpy, scipy):

    python tools/console-models/pet_print.py artifacts/made-up-games <out folder>
"""

import os
import sys

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pet_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from vic20_print import chars  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(hex_) for name, hex_ in L.COLOURS.items()}
INK, PAPER = rgb(L.SCREEN["ink"]), rgb(L.SCREEN["paper"])
GLYPHS = "▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"


def band():
    """The black band, a across from the PET's left, b down from its top edge."""
    (y0, z0), (y1, z1) = L.BAND
    h = ((y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5
    reg = Region(L.REGIONS["band"], L.WIDTH, h, C["band"])
    mid = h / 2
    reg.circle(34.0, mid, 6.0, None, outline=C["silver"], width=2.4)
    reg.rect_(34.0, mid - 6.0, 41.0, mid + 6.0, C["band"])
    reg.poly([(36.0, mid - 1.2), (41.0, mid - 5.0), (41.0, mid - 1.2)], C["blue"])
    reg.poly([(36.0, mid + 1.2), (41.0, mid + 5.0), (41.0, mid + 1.2)], C["red"])
    reg.text("commodore", "arial.ttf", 11.0, 46.0, mid, C["silver"], anchor="lm")
    reg.text("PET", "ariblk.ttf", 22.0, L.WIDTH / 2, mid - 6.0, C["silver"])
    reg.text("™", "arial.ttf", 5.0, L.WIDTH / 2 + 27.0, mid - 15.0, C["silver"])
    reg.text("2001 Series", "arialbd.ttf", 7.5, L.WIDTH / 2, mid + 12.0, C["blue"])
    reg.text("personal", "arialbd.ttf", 10.0, L.WIDTH - 96.0, mid - 7.0, C["silver"], anchor="lm")
    reg.text("computer", "arialbd.ttf", 10.0, L.WIDTH - 96.0, mid + 7.0, C["silver"], anchor="lm")
    return reg


def keys():
    """The keys' tops from above along the slope: a across from the region's left, b down from its back edge."""
    x0, x1, s0, s1 = L.keys_span()
    reg = Region(L.REGIONS["keys"], x1 - x0, s1 - s0, C["plate"])
    w, top = L.KEYS["cap"]
    for k, (legend, kx0, kx1, ks0, ks1) in enumerate(L.key_rects()):
        cx, cb = (kx0 + kx1) / 2 - x0, s1 - (ks0 + ks1) / 2
        hw, hh = (kx1 - kx0 - (L.U - top)) / 2, (ks1 - ks0 - (L.U - top)) / 2
        colour = C[L.KEY_COLOURS.get(legend, "key")]
        reg.rect_(cx - hw, cb - hh, cx + hw, cb + hh, colour, r=1.2)
        if legend in L.KEY_COLOURS:
            size = 2.6 if len(legend) > 3 else 3.2
            lines = ("RUN", "STOP") if legend == "STOP" else ("OFF", "RVS") if legend == "RVS" else (
                ("CLR", "HOME") if legend == "CLR" else ("INST", "DEL") if legend == "DEL" else (legend,))
            for n, line in enumerate(lines):
                reg.text(line, "arialbd.ttf", size, cx, cb + (n - (len(lines) - 1) / 2) * 3.4, (244, 244, 240))
            continue
        reg.rect_(cx - hw + 2.0, cb - hh + 2.0, cx + hw - 2.0, cb + hh - 2.0, C["face"], r=1.0)
        reg.text(legend, "arialbd.ttf", 4.2, cx, cb + 2.2, (30, 30, 32))
        if kx0 < L.PAD_X:
            reg.text(GLYPHS[k % len(GLYPHS)], "seguisym.ttf", 3.6, cx, cb - 2.6, (40, 40, 44))
    return reg


def housing():
    """The cassette deck's top round the door: a across from its left, b down from its back edge."""
    (x0, x1), (s0, s1) = L.CASSETTE_DECK["x"], L.CASSETTE_DECK["s"]
    reg = Region(L.REGIONS["housing"], x1 - x0, s1 - s0, C["dark"])
    p0, p1 = L.PIANO["s"]
    for name, kx0, kx1 in L.piano_rects():
        reg.text(name.upper().replace("FFWD", "F.FWD"), "arial.ttf", 2.6, (kx0 + kx1) / 2 - x0, s1 - p1 - 3.0,
                 C["silver"])
    reg.text("COMMODORE  DATASSETTE", "arialbd.ttf", 2.8, (x1 - x0) / 2, 4.0, C["silver"])
    return reg


def door():
    """The door's top: its smoked window, a across from its left, b down from its back edge."""
    (x0, x1), (s0, s1) = L.DOOR["x"], L.DOOR["s"]
    reg = Region(L.REGIONS["door"], x1 - x0, s1 - s0, C["piano"])
    reg.rect_(8.0, 10.0, x1 - x0 - 8.0, s1 - s0 - 28.0, C["smoke"], r=3.0)
    reg.poly([(14.0, 14.0), (34.0, 14.0), (20.0, 50.0), (10.0, 50.0)], shade(C["smoke"], 0.12))
    reg.text("EJECT", "arialbd.ttf", 3.2, (x1 - x0) / 2, s1 - s0 - 14.0, C["silver"])
    return reg


def cassette(game):
    """The cassette's label side, a across from its left, b down from its far end."""
    w, d, _ = L.CASSETTE["size"]
    reg = Region(L.REGIONS["cassette"], w, d, C["cassette"])
    a, b, c, e = reg.box(4.0, 4.0, w - 4.0, d - 4.0)
    logo = game.logo
    k = min((c - a) * 0.8 / logo.width, (e - b) * 0.32 / logo.height)
    sized = logo.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS)
    reg.img.alpha_composite(sized, (round((a + c - sized.width) / 2), round(b + 2 * reg.sy)))
    reg.rect_(22.0, 30.0, w - 22.0, 46.0, C["tape"], r=3.0)
    for x in (32.0, w - 32.0):
        reg.circle(x, 38.0, 6.0, (240, 238, 230))
        reg.circle(x, 38.0, 2.5, C["tape"])
    reg.text("COMMODORE PET  ·  CASSETTE", "arialbd.ttf", 3.0, w / 2, d - 9.0, C["blue"])
    return reg


# ---- The screens -----------------------------------------------------------------------------------------------------

BOOT = ["*** COMMODORE BASIC ***", "", " 7167 BYTES FREE", "", "READY."]


def text(lines):
    return S.text_screen(L.SCREEN["pixels"], lines, INK, PAPER)


def blocks(game, eaten):
    """The game in quarter blocks: its screenshot's playfield cut to 80 x 48 blocks of 4 x 4 pixels, under a line of
    score; `eaten` takes some dots away, for a second frame."""
    w, h = L.SCREEN["pixels"]
    field = game.shot.convert("L").crop((0, 44, 224, 268))
    grid = ImageOps.fit(field, (80, 48), Image.BILINEAR).point(lambda v: 255 if v > 70 else 0)
    if eaten:                                  # the dots (blocks standing alone) in the lower left eaten
        alone = [(x, y) for y in range(25, 47) for x in range(1, 40) if grid.getpixel((x, y))
                 and not any(grid.getpixel((x + i, y + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j)]
        for p in alone:
            grid.putpixel(p, 0)
    img = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(img)
    for y in range(48):
        for x in range(80):
            if grid.getpixel((x, y)):
                d.rectangle([x * 4, 8 + y * 4, x * 4 + 3, 8 + y * 4 + 3], fill=INK)
    chars(img, 0, 0, f"SCORE {2400 if eaten else 2350:06d}     HIGH 010000", INK)
    return img


def screens(game):
    out = dict(boot=text(BOOT))
    for n in range(1, 5):
        out["load"[:n]] = text(BOOT + ["LOAD"[:n]])
    out["play"] = text(BOOT + ["LOAD", "", "PRESS PLAY ON TAPE #1"])
    out["search"] = text(BOOT + ["LOAD", "", "PRESS PLAY ON TAPE #1", "OK", "", "SEARCHING"])
    out["found"] = text(BOOT + ["LOAD", "", "PRESS PLAY ON TAPE #1", "OK", "", "SEARCHING", "FOUND " + L.NAME,
                                "LOADING"])
    out["ready"] = text(BOOT + ["LOAD", "", "PRESS PLAY ON TAPE #1", "OK", "", "SEARCHING", "FOUND " + L.NAME,
                                "LOADING", "READY."])
    out["run"] = text(BOOT + ["LOAD", "", "PRESS PLAY ON TAPE #1", "OK", "", "SEARCHING", "FOUND " + L.NAME,
                              "LOADING", "READY.", "RUN"])
    out["game1"], out["game2"] = blocks(game, False), blocks(game, True)
    return out


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    game = S.made_up(*L.MADE_UP, made_up)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for reg in (band(), keys(), housing(), door(), cassette(game)):
        reg.paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 12, y - 12, x + 11, y + 11], fill=C[name])
    image.save(os.path.join(out, "pet_print.png"), optimize=True)
    media = Image.new("RGB", (L.ATLAS, L.ATLAS), PAPER)
    for name, img in screens(game).items():
        x, y, w, h = L.MEDIA_REGIONS[name]
        media.paste(img.convert("RGB").resize((w, h), Image.NEAREST), (x, y))
    media.save(os.path.join(out, "pet_media.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
