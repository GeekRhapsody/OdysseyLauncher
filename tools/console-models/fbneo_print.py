"""Draws the printing of the FinalBurn Neo card, and its screen at rest, for fbneo.py. fbneo_layout.py has the sizes, the regions and the colours.

fbneo_print.png: a side, the sign with its four title cards, the control panel's overlay, the front with its coin door, the plate for the headphones and the memory
card, the speakers' board, the back and the swatches plain parts take their colour from. fbneo_still.png: the game's title, the video's first frame.

The cabinet's own words are its maker's: NEO-GEO (neogeo_logo.svg), SNK (snk_logo.svg) and MVS (neogeo_mvs_logo.svg, traced from MVS-Logo.png), all public domain on
Wikimedia Commons. Its four title cards were real games', so made-up ones take their places. Run it with the system Python (Pillow, NumPy, ImageMagick), after
tools/made-up-games has made its library and paintings.py the fbneo_hoop_* paintings:

    python tools/console-models/fbneo_print.py artifacts/made-up-games artifacts/console-paintings artifacts/fbneo
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fbneo_layout as L  # noqa: E402
from arcade_kit_print import Face, font, swatches  # noqa: E402
from big_blue_print import drawn  # noqa: E402
from classic_upright_print import board, glow  # noqa: E402
from fbneo_screens import GLASS, Screens  # noqa: E402

C = L.COLOURS
WHITE, BLACK, PALE = (240, 240, 236), (18, 18, 20), (246, 240, 226)
SIGN_RED = (226, 24, 26)                       # lit from behind
NARROW = "ARIALNB.TTF"
# The four title cards: the made-up game's painting, its logo, the part of the painting shown (its middle, and its width in the painting's) and the card's colours
GAMES = [("console-paintings/fbneo_hoop_keyart.png", "arcade/logos/hoophero.png", (0.52, 0.34, 0.80), (250, 246, 236), (22, 20, 60)),
         ("made-up-games/paintings/deep-fathom/keyart.png", "megadrive/logos/Deep Fathom (Europe).png", (0.56, 0.48, 0.92), (12, 40, 60), (236, 244, 246)),
         ("made-up-games/paintings/ring-royale/keyart.png", "n64/logos/Ring Royale (Europe).png", (0.52, 0.46, 0.50), (250, 214, 40), (30, 16, 20)),
         ("made-up-games/paintings/sandstorm-lancer/keyart.png", "arcade/logos/sandlanc.png", (0.56, 0.62, 0.95), (240, 232, 214), (70, 30, 16))]
MOVES = [("SHOOT", "PASS", "SPIN", "STEAL"), ("FIRE", "TORPEDO", "SONAR", "DIVE"), ("PUNCH", "KICK", "GRAB", "RUN"), ("CANNON", "GUN", "MORTAR", "SMOKE")]
CARDS = [(-239.0, -138.0), (-113.0, -12.0), (12.0, 113.0), (138.0, 239.0)]                            # each card's left and right
CARD_V = (31.0, 160.0)                         # their foot and top, up from the sign's


def ink(svg, colour, high=300):
    """A maker's own word in one colour, as a picture."""
    out = Image.new("RGBA", drawn(svg, high).size, colour + (0,))
    out.putalpha(drawn(svg, high).getchannel("A"))
    return out


def maker(reg, x, v, high, colour=WHITE):
    """SNK's square mark and its letters on a side, from the mark's left: a slanting S of two strokes in a thin frame, and SNK."""
    w = high * 1.12
    reg.seam([(x, v), (x + w, v), (x + w, v + high), (x, v + high), (x, v)], colour, 3.0)
    for k in (0, 1):
        path = [(0.97 - 0.10 * k, 0.83 - 0.13 * k), (0.52, 0.83 - 0.13 * k), (0.41 + 0.02 * k, 0.77 - 0.10 * k), (0.44 + 0.04 * k, 0.63 - 0.06 * k), (0.62 - 0.02 * k, 0.43 - 0.05 * k), (0.60 - 0.04 * k, 0.33 - 0.06 * k), (0.48, 0.28 - 0.12 * k), (0.05 + 0.08 * (1 - k), 0.28 - 0.12 * k)]
        reg.seam([(x + a * w, v + b * high) for a, b in path], colour, high * 0.095)
    word = ink("snk_logo.svg", colour)
    wide = high * word.width / word.height * 0.92
    reg.stamp(word, x + w + high * 0.10 + wide / 2, v + high * 0.5, wide)


def side():
    """A red side: NEO-GEO, MVS and SNK in white, over one another towards the back."""
    reg = Face(L, "side", C["body"])
    board(reg, C["body"], 0.15)
    reg.stamp(ink("neogeo_logo.svg", WHITE, 400), 639, 1384, 484)
    reg.stamp(ink("neogeo_mvs_logo.svg", WHITE, 300), 652, 1240, 244)
    maker(reg, 462, 868, 74)
    return reg


def cover(path, size, where):
    """Part of a painting, size pixels: where has its middle and its width, in the painting's own widths and heights."""
    img = Image.open(path).convert("RGB")
    cx, cy, share = where
    w = share * img.width
    h = w * size[1] / size[0]
    if h > img.height:
        w, h = w * img.height / h, img.height
    x, y = min(max(cx * img.width - w / 2, 0), img.width - w), min(max(cy * img.height - h / 2, 0), img.height - h)
    return img.crop((round(x), round(y), round(x + w), round(y + h))).resize(size, Image.LANCZOS)


def card(art, k):
    """A game's title card: its painting with its name over it, and under it what the stick and each of the four buttons do."""
    path, name, where, ground, text = GAMES[k]
    w, h = 404, 516
    img = Image.new("RGB", (w, h), ground)
    img.paste(cover(os.path.join(art, path), (w - 20, 300), where), (10, 10))
    logo = Image.open(os.path.join(art, "made-up-games", "library", "media", name)).convert("RGBA")
    logo = logo.crop(logo.getbbox())
    wide = min(w - 36, round(120 * logo.width / logo.height))
    logo = logo.resize((wide, round(wide * logo.height / logo.width)), Image.LANCZOS)
    img.paste(logo, ((w - wide) // 2, 306 - logo.height // 2 - 26), logo)
    d = ImageDraw.Draw(img)
    for n, (move, colour) in enumerate(zip(MOVES[k], L.COLOURED["p1"])):
        x, y = 38 + (n % 2) * 192, 404 + (n // 2) * 62
        d.ellipse([x - 24, y - 24, x + 24, y + 24], fill=C[colour], outline=BLACK, width=3)
        d.text((x, y), "ABCD"[n], font=font("ariblk.ttf", 28), fill=WHITE if colour != "yellow" else BLACK, anchor="mm")
        d.text((x + 34, y), move, font=font(NARROW, 34), fill=text, anchor="lm")
    return img


def sign(art):
    """The sign: red, lit from behind, NEO-GEO over the four games' title cards, each with its number."""
    reg = Face(L, "sign", SIGN_RED)
    reg.stamp(ink("neogeo_logo.svg", PALE, 400), 1, 186, 231)
    reg.stamp(ink("snk_logo.svg", PALE, 160), -271, 199, 45)
    for k, (x0, x1) in enumerate(CARDS):
        v0, v1 = CARD_V
        reg.box_(x0 - 1.2, x1 + 1.2, v0 - 1.2, v1 + 1.2, (110, 10, 14), r=5)
        layer = Image.new("L", reg.img.size, 0)
        ImageDraw.Draw(layer).rounded_rectangle([*reg.px(x0, v1), *reg.px(x1, v0)], radius=round(5 * reg.sx), fill=255)
        reg.stamp(card(art, k), (x0 + x1) / 2, (v0 + v1) / 2, x1 - x0, layer)
        reg.text(str(k + 1), "ariblk.ttf", 15, *reg.at((x0 + x1) / 2, 12), PALE)
    glow(reg, (255, 210, 190))
    return reg


def stripes(reg, shape, left):
    """The overlay's slanting white stripes, each between two thin ones, the two players' halves leaning in towards the middle."""
    layer = Image.new("RGBA", reg.img.size, WHITE + (0,))
    d = ImageDraw.Draw(layer)
    foot, top = L.on(12), L.on(190)
    lean = 83.0 if left else -82.0
    for k, wide in enumerate((4.5, 7.5, 10.0, 12.0, 14.0, 16.0)):            # from the middle out, each broader than the last
        x = -119.0 - 39.4 * k - wide if left else 112.0 + 41.0 * k
        for at, size in ((0.0, wide), (-4.2, 1.5), (wide + 2.7, 1.5)):
            d.polygon([reg.px(x + at, top), reg.px(x + at + size, top), reg.px(x + at + size + lean, foot), reg.px(x + at + lean, foot)], fill=WHITE + (255,))
    keep = Image.new("RGBA", reg.img.size, (0, 0, 0, 0))
    keep.paste(layer, (0, 0), shape)
    reg.over(keep)


def cluster(reg, spots):
    """The black field round a player's four buttons, curving up from A to D, and their letters."""
    ring = []
    for x, v in spots:
        for k in range(24):
            a = k * np.pi / 12
            ring.append((x + 24.0 * np.cos(a), v + 22.0 * np.sin(a)))
    (ax, av), (bx, bv), (cx, cv), (dx, dv) = spots
    for hull in (((ax - 18, av + 14), (bx - 16, bv + 16), (cx - 6, cv + 21.5), (dx, dv + 21.5), (dx, dv - 20), (cx, cv - 17), (bx + 12, bv - 26), (bx - 4, av - 21.5), (ax, av - 21.5)),
                 ((cx, cv + 21.5), (dx + 18, dv + 14), (dx + 10, dv - 36), (dx - 8, dv - 36), (cx - 10, cv - 30), (bx, bv - 20))):
        reg.area(hull, BLACK)
    for x, v in spots:
        reg.dot(x, v, 22.0, BLACK)
    reg.box_(bx - 12, bx + 9, av - 21.5, av + 10, BLACK, r=4)
    for text, (x, v) in zip("ABCD", ((ax + 25, av - 6), (bx + 23, bv - 15), (cx + 13, cv - 28), (dx, dv - 29))):
        reg.text(text, "ariblk.ttf", 11.5, *reg.at(x, v), WHITE)


def display(reg, x0, x1):
    """The window of a player's credits: dark red, its figures unlit, in the white band beside START."""
    v0, v1 = L.on(197), L.on(249)
    reg.box_(x0, x1, v0, v1, WHITE)
    mid = (x0 + x1) / 2
    reg.box_(mid - 14, mid + 14, L.on(211), L.on(235), (34, 8, 12))
    for k in (-1, 1):
        reg.draw.text(reg.px(mid + k * 6, L.on(223)), "8", font=font("arialbd.ttf", 19 * reg.sy), fill=(66, 14, 20), anchor="mm")


def panel():
    """The control panel's overlay: black, the white-ringed strip of START buttons at its back, and the red field with its stripes round the two players' controls."""
    reg = Face(L, "panel", BLACK)
    shape = Image.new("L", reg.img.size, 0)
    d = ImageDraw.Draw(shape)
    d.rounded_rectangle([*reg.px(-292, L.on(187)), *reg.px(292, L.on(15))], radius=round(24 * reg.sx), fill=255)
    reg.img.paste((214, 30, 32), (0, 0), shape)
    halves = Image.new("L", reg.img.size, 0)
    for left, (x0, x1) in ((True, (-292, 20)), (False, (20, 292))):
        half = Image.new("L", reg.img.size, 0)
        ImageDraw.Draw(half).rectangle([*reg.px(x0, 282), *reg.px(x1, 0)], fill=255)
        halves.paste(0, (0, 0, *halves.size))
        halves.paste(shape, (0, 0), half)
        stripes(reg, halves, left)
    top, foot = L.on(250), L.on(195)
    reg.box_(-287, 287, foot, top, WHITE, r=(top - foot) / 2)
    reg.box_(-285.2, 285.2, foot + 1.8, top - 1.8, BLACK, r=(top - foot) / 2 - 1.8)
    display(reg, -201, -167)
    display(reg, 99, 134)
    for lines, x in ((("LEFT", "PLAYER", "START"), -224), (("SELECT", "GAME"), -71), (("RIGHT", "PLAYER", "START"), 76)):
        for k, text in enumerate(lines):
            reg.text(text, NARROW, 14.0, *reg.at(x, L.on(223) + 13.5 * ((len(lines) - 1) / 2 - k)), WHITE)
    for who in ("p1", "p2"):
        cluster(reg, L.BUTTONS[who])
    reg.stamp(ink("neogeo_logo.svg", WHITE, 300), 5, L.on(68), 90)
    reg.stamp(ink("neogeo_mvs_logo.svg", WHITE, 300), 3, L.on(46), 62)
    reg.stamp(ink("snk_logo.svg", WHITE, 160), 3, L.on(26), 36)
    for x, v in ((-287, 13), (-104, 13), (107, 13), (287, 13), (-287, 252), (287, 252)):
        reg.dot(x, L.on(v), 5.2, (150, 150, 152))
        reg.dot(x - 1, L.on(v) + 1, 2.6, (206, 206, 206))
    return reg


def door(reg):
    """The coin door: a tall black plastic frame with its two doors in it, the slots with their yellow windows, the returns under them and the locks."""
    (x0, x1), (z0, z1), r = L.DOOR["x"], L.DOOR["z"], L.DOOR["r"]
    edge, face, line, shine = (27, 27, 30), (20, 20, 23), (7, 7, 8), (58, 58, 63)
    reg.box_(x0 - 2, x1 + 2, z0 - 2, z1 + 2, line, r=r + 2)
    reg.box_(x0, x1, z0, z1, shine, r=r)
    reg.box_(x0 + 3, x1 - 3, z0 + 3, z1 - 3, edge, r=r - 3)
    for low, top in ((z0 + 16, 404.0), (412.0, z1 - 16)):
        reg.box_(x0 + 14, x1 - 14, low, top, line, r=r - 16)
        reg.box_(x0 + 17, x1 - 17, low + 2, top - 2, shine, r=r - 18)
        reg.box_(x0 + 19, x1 - 19, low + 2, top - 5, face, r=r - 19)
    for x, z in L.SLOTS:
        reg.box_(x - 27, x + 27, z - 31, z + 31, line, r=6)
        reg.box_(x - 25, x + 25, z - 29, z + 29, (40, 40, 44), r=5)
        reg.box_(x - 20, x + 20, z - 24, z + 24, (14, 14, 16), r=3)
        reg.box_(x - 15, x - 9, z - 20, z + 20, (78, 78, 82), r=1)
        reg.box_(x - 13, x - 11, z - 18, z + 18, (4, 4, 4))
        reg.box_(x - 4, x + 15, z - 19, z + 19, (92, 84, 10), r=1)
        reg.box_(x - 2.5, x + 13.5, z - 17, z + 17, (34, 34, 12))
        reg.text("25¢", "arialbd.ttf", 9.5, *reg.at(x + 5.5, z + 4), (236, 226, 60))
        reg.box_(x + 0, x + 11, z - 9, z - 7, (176, 168, 50))
    for x in (-42.0, 32.0):
        reg.box_(x - 27, x + 27, 428, 482, shine, r=4)
        reg.box_(x - 24, x + 24, 431, 478, line, r=3)
        reg.box_(x - 20, x + 20, 434, 470, (16, 16, 18), r=2)
    reg.box_(x0 + 34, x1 - 42, 498, 500, shine)
    reg.box_(x0 + 32, x1 - 34, 330, 332, shine)


def front():
    """The red front: the white band across its top that turns down into an arrow for each player's slot, a dark label, and the coin door."""
    reg = Face(L, "front", C["body"])
    board(reg, C["body"], 0.10)
    for s, shaft, tip in ((-1, (-35.0, -14.5), -25.0), (1, (17.5, 38.0), 27.0)):
        band = [(s * 300, 744), (shaft[1] if s < 0 else shaft[0], 744), (shaft[1] if s < 0 else shaft[0], 679), (tip + s * -21.5, 680), (tip, 653), (tip + s * 21.5, 680), (shaft[0] if s < 0 else shaft[1], 679),
                (shaft[0] if s < 0 else shaft[1], 698), (s * 300, 698)]
        reg.area(band, WHITE)
    for lines, x in ((("LEFT", "PLAYER"), -84.0), (("RIGHT", "PLAYER"), 90.0)):
        for k, text in enumerate(lines):
            reg.text(text, NARROW, 21, *reg.at(x, 731.5 - 20.5 * k), (206, 40, 42))
    reg.box_(-300, 300, 769, 778, (22, 22, 24))                              # the hinge along its top
    reg.box_(196, 286, 628, 668, (30, 30, 34), r=2)
    for k in range(4):
        reg.box_(203, 262 + 16 * (k % 2), 657 - 8 * k, 659.5 - 8 * k, (112, 108, 108))
    door(reg)
    return reg


def plate():
    """The plate on the control panel's front: a headphone jack at either end and the memory card's slot between them, red on cream."""
    red = (206, 30, 32)
    reg = Face(L, "plate", red)
    reg.box_(-88.5, 88.5, 4.5, 47.0, PALE, r=3)
    for x in (-66.0, 66.0):
        reg.seam([(x - 9, 24), (x - 9, 33), (x - 6, 39), (x, 41.5), (x + 6, 39), (x + 9, 33), (x + 9, 24)], red, 1.3)
        for s in (-1, 1):
            reg.box_(x + s * 9 - 1.8, x + s * 9 + 1.8, 22, 28, red)
        reg.dot(x, 34, 3.8, BLACK)
        reg.text("HEADPHONE", NARROW, 7.4, *reg.at(x, 15), red)
    reg.box_(-29, 29, 30, 39.5, BLACK)
    reg.text("MEMORY CARD", NARROW, 7.4, *reg.at(0, 23), red)
    return reg


def under():
    """The black board under the sign, with a set of slots for the speaker at each end."""
    reg = Face(L, "under", C["dark"])
    for x in (-178.0, 178.0):
        for k in range(6):
            reg.box_(x - 62 + 6 * (k % 2), x + 62 - 6 * (k % 2), 92 + 11 * k, 96.5 + 11 * k, (5, 5, 6), r=2)
    return reg


def back():
    """The back's upper board: the vent's metal mesh, and the line of its door."""
    reg = Face(L, "back", C["dark"])
    for x0, x1, v0, v1 in ((-296, 296, 896, 1236), (-262, 262, 916, 1216)):
        reg.seam([(x0, v0), (x1, v0), (x1, v1), (x0, v1), (x0, v0)], (34, 34, 38), 3)
    reg.box_(-122, 122, 1296, 1366, (8, 8, 9), r=2)
    for k in range(-32, 33):                                                 # the mesh: two sets of slanting wires, each kept inside the vent
        for lean in (-1, 1):
            ends = sorted((max(0.0, min(70.0, (edge - k * 10.0) * lean))) for edge in (-122.0, 122.0))
            if ends[1] - ends[0] > 1:
                reg.seam([(k * 10.0 + lean * t, 1296 + t) for t in ends], (74, 74, 80), 1.6)
    return reg


def main(made_up, paintings, out):
    os.makedirs(out, exist_ok=True)
    art = os.path.dirname(os.path.abspath(paintings))
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["dark"])
    for reg in (side(), sign(art), panel(), front(), plate(), under(), back()):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "fbneo_print.png"), optimize=True)
    GLASS.framed(Screens(made_up, paintings).frame(0)).save(os.path.join(out, "fbneo_still.png"), optimize=True)
    print(f"FinalBurn Neo: fbneo_print.png, fbneo_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
