"""Draws the printing of Model 3's card, and its screen at rest, for model3.py. model3_layout.py has the sizes, the regions and the colours.

model3_print.png: the side art of both sides, the billboard with the cabinet's name under its card, the control panel's top, the doors, the
monitor's black front, the back and the swatches plain parts take their colour from. model3_still.png: the game's title, the video's first frame.

The art on a Blast City is Sega's own, so it's drawn afresh: its lettering from corners measured on a flat print, its sky our own cloud in its
colours. SEGA's mark is public domain (sega_logo.svg). The billboard's card is the made-up game on the screen, Steel Lotus, with the words Sega put on
Virtua Fighter 3's control panel in its corner, "Powered by Model3", larger than they were, to be read. Run it with the system Python (Pillow,
NumPy, ImageMagick), after tools/made-up-games has made its library:

    python tools/console-models/model3_print.py artifacts/made-up-games artifacts/model3
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model3_layout as L  # noqa: E402
import model3_screens as S  # noqa: E402
from arcade_kit_print import Face, font, sega, sunset, swatches  # noqa: E402

C = L.COLOURS
BLACK, RED, SHADOW = (16, 15, 19), (204, 44, 50), (172, 210, 228)            # the letters' outline, its edge, and the pale blue shadow behind the art

# BLAST CITY, each letter's face, measured from a flat print of the side art, in its pixels: the B's point is at START, the Y's at END
START, END = (575.0, 515.0), (3955.0, 480.0)
SLANT = (END[1] - START[1]) / (END[0] - START[0])                             # the print lay a little askew
LETTERS = [
    [(646, 530), (991, 530), (1051, 535), (1086, 548), (1097, 569), (1094, 600), (1077, 625), (1038, 637), (1077, 647), (1101, 666), (1108, 690), (1103, 720),
     (1086, 739), (1051, 748), (739, 748), (739, 601), (715, 582)],
    [(1133, 526), (1256, 526), (1256, 680), (1368, 680), (1297, 744), (1133, 744)],
    [(1603, 524), (1756, 524), (1756, 667), (1853, 680), (1760, 742), (1760, 752), (1630, 759), (1630, 742), (1430, 742), (1348, 809), (1230, 809), (1392, 680)],
    [(2241, 522), (2034, 522), (1961, 533), (1909, 554), (1882, 580), (1884, 608), (1909, 631), (1965, 651), (2086, 675), (1880, 680), (1808, 737), (2086, 737),
     (2163, 724), (2202, 699), (2213, 666), (2191, 631), (2133, 605), (2008, 582), (2172, 578)],
    [(2266, 520), (2652, 506), (2539, 575), (2444, 575), (2444, 736), (2326, 736), (2326, 576), (2198, 576)],
    [(2836, 507), (2763, 513), (2702, 535), (2664, 574), (2652, 617), (2659, 664), (2689, 703), (2745, 726), (2840, 733), (2935, 727), (2991, 703), (3015, 664),
     (3017, 630), (2883, 630), (2875, 664), (2858, 675), (2819, 675), (2793, 660), (2790, 617), (2793, 582), (2814, 565), (2845, 565), (2866, 578), (2881, 590),
     (2994, 590), (2994, 569), (2983, 539), (2952, 522), (2901, 511)],
    [(3043, 506), (3159, 506), (3159, 720), (3047, 720)],
    [(3174, 506), (3433, 506), (3506, 561), (3383, 562), (3388, 718), (3269, 718), (3264, 562), (3174, 562)],
    [(3457, 505), (3616, 505), (3675, 561), (3737, 507), (3928, 494), (3810, 561), (3730, 623), (3730, 718), (3612, 718), (3609, 623)]]
HOLES = [[(877, 572), (952, 572), (967, 582), (967, 604), (952, 618), (877, 618)], [(877, 657), (961, 657), (977, 668), (977, 692), (961, 703), (877, 703)],
         [(1626, 604), (1626, 668), (1540, 668)]]
# What a letter's face shows from its head to its foot: a sky, a dark horizon, and violet in the chrome under it
CHROME = [(0.0, (250, 250, 252)), (0.24, (236, 236, 240)), (0.29, (22, 20, 26)), (0.37, (40, 38, 46)), (0.46, (170, 170, 176)), (0.56, (226, 220, 238)), (0.68, (122, 84, 176)),
          (0.76, (244, 242, 248)), (0.88, (164, 156, 158)), (1.0, (232, 230, 232))]


def rounded(cover, r):
    """A mask with its corners rounded off by about r pixels, for the letters whose curves are few points."""
    return cover.filter(ImageFilter.GaussianBlur(r)).point(lambda a: 255 if a > 127 else 0)


def name_mask(k, grow=0.0, shift=(0.0, 0.0), size=None, origin=(0.0, 0.0)):
    """BLAST CITY as a mask at k pixels for each of the flat print's, grown by grow of its pixels all round."""
    cover = Image.new("L", size, 0)
    d = ImageDraw.Draw(cover)

    def at(points):
        return [((x - origin[0] + shift[0]) * k, (y - (x - START[0]) * SLANT - origin[1] + shift[1]) * k) for x, y in points]
    for letter in LETTERS:
        if len(letter) < 15:
            d.polygon(at(letter), fill=255)
    for letter, hole in ((0, HOLES[:2]), (3, []), (5, [])):
        curved = Image.new("L", size, 0)
        ImageDraw.Draw(curved).polygon(at(LETTERS[letter]), fill=255)
        for points in hole:
            ImageDraw.Draw(curved).polygon(at(points), fill=0)
        cover.paste(255, (0, 0), rounded(curved, 9.0 * k))
    d.polygon(at(HOLES[2]), fill=0)
    r = round(grow * k)
    return cover.filter(ImageFilter.MaxFilter(2 * r + 1)) if r else cover


def name(px, flat=None):
    """BLAST CITY as a picture about px wide, in chrome on its black and red outline, or flat in one colour on a dark one."""
    x0, y0, x1, y1 = 530.0, 470.0, 4000.0, 850.0
    k = px * 2 / (x1 - x0)
    size = (px * 2, round((y1 - y0) * k))
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    for colour, grow in ((RED, 34.0), (BLACK, 22.0)) if flat is None else ((BLACK, 20.0),):
        img.paste(colour + (255,), (0, 0), name_mask(k, grow, size=size, origin=(x0, y0)))
    face = Image.new("RGBA", size, (flat or (0, 0, 0)) + (255,)) if flat else chrome(size, (508.0 - y0) * k, (752.0 - y0) * k)
    img.paste(face, (0, 0), name_mask(k, size=size, origin=(x0, y0)))
    return img.resize((px, size[1] // 2), Image.LANCZOS)


def chrome(size, top, foot):
    level = (np.arange(size[1]) - top) / (foot - top)
    at = [s[0] for s in CHROME]
    rows = np.stack([np.interp(level, at, [s[1][c] for s in CHROME]) for c in range(3)] + [np.full(size[1], 255.0)], -1)
    return Image.fromarray(np.repeat(rows[:, None, :], size[0], 1).astype("uint8"), "RGBA")


# ---- The faces -------------------------------------------------------------------------------------------------------------

def flame(reg, side):
    """The clouds behind the letters, our own in the flame's colours: dark blue along its front edge from the wide end, crimson and red under it,
    yellow among them towards its tip. The left side's is the right's turned end for end."""
    w, h = reg.img.size
    rng = np.random.default_rng(12)
    noise, patches = np.zeros((h, w)), np.zeros((h, w))
    for field, sizes in ((noise, (4, 8, 16)), (patches, (3, 6, 12))):
        for k, rows in enumerate(sizes):
            grid = Image.fromarray((rng.random((rows + 1, round(rows * w / h / 4.5) + 1)) * 255).astype("uint8"))
            field += np.asarray(grid.resize((w, h), Image.BICUBIC), float) / 255 / 1.6 ** k
        field -= field.mean()
        field /= field.std()
    u = np.linspace(0.0, 1.0, w)[None, :]                                     # from the wide end
    v = np.linspace(reg.v1, reg.v0, h)[:, None]
    edge = np.interp(u * (reg.x1 - reg.x0) - 114.0, [p[0] for p in L.FLAME], [p[1] for p in L.FLAME])
    level = np.clip(v / np.maximum(edge, 8.0), -0.4, 1.0) * 0.92 - 0.62 * np.clip(u - 0.3, 0, 1) + 0.12 + 0.15 * noise
    little = v > 74.0                                                         # the little flame in front: dark blue, a red streak along its foot
    level = np.where(little, np.clip((v - 84.0) / 14.0, 0, 1) * 0.7 + 0.42 + 0.12 * noise, level)
    stops = [(-0.3, (250, 190, 110)), (0.0, (236, 92, 40)), (0.22, (222, 40, 38)), (0.42, (206, 26, 62)), (0.56, (132, 20, 104)), (0.68, (30, 26, 128)), (1.1, (12, 22, 104))]
    at = [q[0] for q in stops]
    rgb = np.stack([np.interp(level, at, [q[1][c] for q in stops]) for c in range(3)], -1)
    gold = np.clip((patches + 1.6 * (u - 0.55)) * 1.5 - 0.5, 0, 1) * np.clip((0.56 - level) * 5.0, 0, 1) * np.where(little, 0.0, 1.0)
    rgb += (np.array((252.0, 226.0, 84.0)) - rgb) * gold[..., None]
    fade = np.where(little, np.clip((u * 1.12 - 0.20) / 0.20, 0, 1), np.clip((u - 0.72) / 0.16, 0, 1))[..., None]                   # both tips fade away
    rgb += (np.array(C["side"], float) - rgb) * fade
    sky = Image.fromarray(rgb.astype("uint8"))
    return sky if side == "right" else sky.transpose(Image.FLIP_LEFT_RIGHT)


def side_art(side):
    """A side's stickers: the flame, the name over it, and what the cabinet's for, in the letters' own frame."""
    reg = Face(L, f"art_{side}", C["side"])
    sky = flame(reg, side)
    wide = L.turned(L.FLAME, side)
    foot = [(700.0, -12.0), (170.0, -30.0), (26.0, -6.0)] if side == "right" else [(736.0, -6.0), (590.0, -30.0), (60.0, -12.0)]
    shapes = (wide + foot, L.turned(L.SWOOSH[:-4] + [(60.0, 91.0), (-52.0, 84.0)], side))
    sign = -1 if side == "right" else 1
    reg.area([(u + sign * 2.0, v - 9.0) for u, v in shapes[0]], SHADOW)
    for shape in shapes:
        reg.img.paste(sky, (0, 0), reg.cut([(u, v - 1.2) for u, v in shape]))

    k = L.ART_LONG / math.dist(START, END)                      # mm for each of the flat print's pixels
    scale = reg.sx * k
    ox, oy = reg.px(0.0, 0.0)
    size, origin = reg.img.size, (START[0] - ox / scale, START[1] - oy / scale)
    for colour, grow, shift in ((SHADOW, 30.0, (-14.0, 22.0)), (RED, 30.0, (0.0, 0.0)), (BLACK, 19.0, (0.0, 0.0)), (None, 0.0, (0.0, 0.0))):
        cover = name_mask(scale, grow, shift, size, origin)
        face = Image.new("RGBA", size, colour + (255,)) if colour else chrome(size, (508.0 - origin[1]) * scale, (752.0 - origin[1]) * scale)
        reg.img.paste(face, (0, 0), cover)
    reg.box_(226.0, 389.0, -72.5, -60.5, (20, 20, 22))
    words(reg, "MODEL 3 with:", 235.0, 383.0, -66.6, 9.6, (250, 250, 250))
    words(reg, "29inch \"3-mode scan display\"", 407.0, 727.0, -70.0, 9.4, (62, 62, 68))
    words(reg, "and \"3-way speaker system.\"", 407.0, 708.0, -79.4, 9.4, (62, 62, 68))
    return reg


def words(reg, text, x0, x1, v, high, fill):
    """Wide black letters, high mm tall, stretched from x0 to x1."""
    f = font("ariblk.ttf", high * reg.sy)
    box = f.getbbox(text)
    line = Image.new("L", (box[2] + 4, box[3] + 4), 0)
    ImageDraw.Draw(line).text((0, 0), text, font=f, fill=255)
    line = line.crop(line.getbbox()).resize((round((x1 - x0) * reg.sx), round(high * 0.74 * reg.sy)), Image.LANCZOS)
    x, y = reg.px(x0, v)
    reg.img.paste(fill + (255,), (round(x), round(y - line.height / 2)), line)


def billboard(made_up):
    """The cover over the card, its ribbed edges, the game's card, and the cabinet's name on its strip, all lit from behind."""
    reg = Face(L, "billboard", (196, 190, 188))
    w, h = reg.img.size
    rows = np.asarray(reg.img.convert("RGB"), float)
    ribs = 10.0 * np.cos(np.linspace(0, 2 * math.pi * 58, h))[:, None, None]
    reg.img = Image.fromarray((rows + ribs).clip(0, 255).astype("uint8")).convert("RGBA")
    reg.draw = ImageDraw.Draw(reg.img)

    def sheet(s0, s1, inset):
        steps = [s0 + (s1 - s0) * k / 8 for k in range(9)]
        side = [(L.board_half(s) - inset, s) for s in steps]
        return side + [(-x, s) for x, s in reversed(side)]
    reg.area(sheet(97.0, 341.0, 11.0), (24, 22, 26))
    card = sheet(103.0, 336.0, 16.0)
    (x0, y0), (x1, y1) = reg.px(-305.0, 336.0), reg.px(305.0, 103.0)
    art = Image.open(os.path.join(made_up, "paintings", "steel-lotus", "screen-arcade3d.png")).convert("RGB")
    high = 1330 * (y1 - y0) / (x1 - x0)
    art = art.crop((90, 92, 1420, round(92 + high)))
    art = ImageEnhance.Color(ImageEnhance.Brightness(art).enhance(1.22)).enhance(1.18)                  # lit from behind
    whole = Image.new("RGB", (w, h))
    whole.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.BICUBIC), (round(x0), round(y0)))
    cover = reg.cut(card)
    reg.img.paste(whole, (0, 0), cover)
    low = np.clip((np.linspace(reg.v1, reg.v0, h) - 190.0) / -60.0, 0, 1) * 150                           # darker at its foot, for the logo
    dark = Image.fromarray(np.repeat(low[:, None], w, 1).astype("uint8"))
    reg.img.paste((16, 20, 40, 255), (0, 0), Image.composite(dark, Image.new("L", (w, h), 0), cover))
    logo = S.logo(made_up)
    reg.stamp(logo, 0, 146, 350, cover)
    mark = powered(720)
    reg.stamp(mark, -146, 301, 176, cover)

    strip = sheet(5.0, 88.0, 11.0)
    cover = reg.cut(strip)
    reg.img.paste(streaks(w, h, reg), (0, 0), cover)
    reg.stamp(name(1500, (255, 226, 96)), 0, 32, 384)
    reg.stamp(sega((34, 104, 214)), 0, 68, 66)
    return reg


def powered(px):
    """SEGA over "Powered by Model3", as on Virtua Fighter 3's control panel, as a picture px wide."""
    mark = sega()
    mark = mark.resize((round(px * 0.54), round(px * 0.54 * mark.height / mark.width)), Image.LANCZOS)
    text = "Powered by Model3"
    f = font("ROCCB___.TTF", px * 0.16)
    f = font("ROCCB___.TTF", px * 0.16 * 0.95 * px / f.getlength(text))
    img = Image.new("RGBA", (px, mark.height + round(px * 0.20)), (10, 20, 60, 0))
    img.alpha_composite(mark, ((px - mark.width) // 2, 0))
    ImageDraw.Draw(img).text((px / 2, mark.height + px * 0.08), text, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=round(px * 0.012),
                             stroke_fill=(12, 26, 84))
    return img


def streaks(w, h, reg):
    """The strip's ground: crimson, streaked darker and paler along it, a pale slash at its left."""
    rng = np.random.default_rng(9)
    grid = Image.fromarray((rng.random((46, 9)) * 255).astype("uint8")).resize((w, h), Image.BICUBIC)
    level = np.asarray(grid, float) / 255
    stops = [(0.0, (104, 12, 52)), (0.3, (186, 20, 58)), (0.55, (226, 34, 62)), (0.75, (238, 62, 84)), (1.0, (255, 176, 176))]
    at = [s[0] for s in stops]
    img = Image.fromarray(np.stack([np.interp(level, at, [s[1][c] for s in stops]) for c in range(3)], -1).astype("uint8"))
    pale = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(pale)
    for points in ([(-312, 88), (-190, 88), (-262, 66), (-214, 62), (-312, 44)], [(120, 88), (312, 88), (312, 70), (190, 80)]):
        d.polygon([reg.px(*q) for q in points], fill=210)
    img.paste((255, 226, 222), (0, 0), pale.filter(ImageFilter.GaussianBlur(1.6 * reg.sx)))
    return img


def panel():
    """The control panel's top: the overlay, the instruction card under its glass, the coin slot and its sticker."""
    reg = Face(L, "panel", C["white"])
    (x0, x1), (y0, y1), (left, right) = L.CARD["x"], L.CARD["y"], L.CARD["clip"]
    reg.box_(x0 - 2, x1 + 2, y0 - 2, y1 + 2, (126, 127, 130))
    reg.box_(x0, x1, y0, y1, (64, 65, 70))
    inner = (x0 + left, x1 - right, y0 + 3, y1 - 3)
    reg.box_(*inner, (16, 24, 52))
    wide = (inner[1] - inner[0] - 16) / 4
    for k, (head, line) in enumerate((("PUNCH", "1"), ("KICK", "2"), ("GUARD", "3"), ("THROW", "1+3"))):       # the game's own card, its moves on it
        x = inner[0] + 8 + k * wide
        reg.box_(x + 3, x + wide - 3, inner[2] + 7, inner[3] - 7, (226, 230, 236), r=4)
        reg.box_(x + 3, x + wide - 3, inner[3] - 27, inner[3] - 7, (168, 30, 40), r=4)
        reg.text(head, "arialbd.ttf", 15, *reg.at(x + wide / 2, inner[3] - 17), (250, 250, 250))
        reg.text(line, "ariblk.ttf", 26, *reg.at(x + wide / 2, inner[2] + 24), (24, 40, 90))

    reg.area([(x * 1.006, y + (1.5 if y > 100 else -1.5)) for x, y in L.OVERLAY], (150, 150, 150))
    sky = [(0.0, (232, 74, 110)), (0.16, (240, 92, 84)), (0.30, (226, 52, 50)), (0.40, (246, 156, 120)), (0.47, (150, 60, 150)), (0.58, (70, 34, 128)), (0.70, (26, 18, 60)), (0.82, (12, 10, 20)),
           (1.0, (10, 9, 13))]
    art = Image.new("RGB", reg.img.size)
    (px0, top), (px1, low) = reg.px(-324, 170), reg.px(324, 36)
    art.paste(sunset(round(px1 - px0), round(low - top), sky, 4), (round(px0), round(top)))
    reg.img.paste(art, (0, 0), reg.cut(L.OVERLAY))
    reg.stamp(sega((40, 130, 226), (206, 232, 250)), -3, 142, 44)
    for x, way in ((-58.0, -1), (52.0, 1)):
        reg.area([(x - way * 9, 120), (x, 120), (x, 125), (x + way * 9, 112), (x, 99), (x, 104), (x - way * 9, 104)], (238, 236, 236))
        reg.area([(x - way * 7.5, 118.5), (x + way * 1.5, 118.5), (x + way * 1.5, 121.5), (x + way * 7, 112), (x + way * 1.5, 102.5), (x + way * 1.5, 105.5), (x - way * 7.5, 105.5)],
                 (206, 32, 38))
    for x, text in ((-19.5, "1PLAY"), (14.5, "2PLAY")):
        reg.text(text, "ariblk.ttf", 7.0, *reg.at(x, 91.0), (246, 214, 60))
    reg.stamp(name(1000), -3, 77, 140)
    for k, text in enumerate(("New sound & graphics", "A state-of-the-art high performance", "cabinet that fits 3D CG games.")):
        reg.text(text, "arialbi.ttf", 5.2 if k == 0 else 4.4, *reg.at(-3, 64 - 5.4 * k), (34, 16, 28))
    for x, y in L.SCREWS:
        reg.dot(x, y, 4.4, (70, 62, 66))
        reg.dot(x, y, 3.5, C["steel"])

    x0, x1, y0, y1 = L.COIN["plate"]
    reg.box_(x0 - 1, x1 + 1, y0 - 1, y1 + 1, C["steel"])
    (x, y), (wide, high) = L.COIN["at"], L.COIN["slot"]
    reg.box_(x - wide / 2 - 2.5, x + wide / 2 + 2.5, y - high / 2 - 3, y + high / 2 + 3, (104, 106, 110), r=3)
    reg.box_(x - wide / 2, x + wide / 2, y - high / 2, y + high / 2, (12, 12, 14))
    x0, x1, y0, y1 = L.STICKER
    reg.box_(x0, x1, y0, y1, (74, 64, 150), r=2)
    reg.box_(x0 + 1.5, x1 - 1.5, y0 + 1.5, y1 - 1.5, (250, 250, 248), r=1)
    reg.text("INSERT COIN", "arialbd.ttf", 4.2, *reg.at((x0 + x1) / 2, y1 - 6), (60, 56, 150))
    reg.text("¥100", "ariblk.ttf", 11.0, *reg.at((x0 + x1) / 2, y0 + 12), (240, 110, 24))
    return reg


def doors():
    """The box's front: its doors, each in a dark seam with its rounded corners, the frame round the coin box, and the coin return."""
    reg = Face(L, "doors", C["box"])
    line, soft = (112, 112, 112), (168, 169, 166)
    x0, x1, z0, z1 = L.COIN_BOX
    reg.box_(x0 - 1.5, x1 + 1.5, z0, z1 + 1.5, soft, r=4)
    reg.box_(x0 + 1, x1 - 1, z0, z1 - 1, C["box"], r=3)
    for x0, x1, z0, z1, r in L.DOORS:
        reg.box_(x0 - 2.6, x1 + 2.6, z0 - 2.6, z1 + 2.6, line, r=r + 2)
        reg.box_(x0 + 0.8, x1 - 0.8, z0 + 0.8, z1 - 0.8, (199, 200, 196), r=r)
    x0, x1, z0, z1 = L.RETURN
    reg.box_(x0 - 2, x1 + 2, z0 - 2, z1 + 2, (150, 150, 150))
    reg.box_(x0, x1, z0, z1, (62, 62, 64))
    x, z = L.LOCKS[0]
    reg.box_(x - 11, x + 21, z + 13, z + 26, (30, 30, 32))
    reg.seam([(304, 360), (304, 470)], (150, 150, 148), 5.0)                       # the upper door's hinge
    return reg


def monitor():
    """The monitor's black front: glossy, so a soft light lies across its top and down its sides."""
    reg = Face(L, "monitor", (19, 19, 22))
    (x, (s0, s1)) = L.OPENING["x"], L.OPENING["s"]
    reg.soft([(-300, 566), (300, 566), (300, 628), (-300, 628)], (46, 47, 53), 14.0)
    reg.soft([(-300, 12), (300, 12), (300, 82), (-300, 82)], (34, 35, 40), 16.0)
    reg.soft([(-312, 40), (-300, 40), (-300, 600), (-312, 600)], (40, 41, 46), 4.0)
    reg.soft([(300, 40), (312, 40), (312, 600), (300, 600)], (40, 41, 46), 4.0)
    reg.area([(-x - 3, s0 - 3), (x + 3, s0 - 3), (x + 3, s1 + 3), (-x - 3, s1 + 3)], (62, 63, 69))
    reg.area([(-x, s0), (x, s0), (x, s1), (-x, s1)], (12, 12, 14))
    return reg


def label():
    """The red label under the monitor, on every one of them: design registration applied for."""
    reg = Face(L, "label", (222, 44, 48))
    f = font("YuGothB.ttc", 10.0 * reg.sy)
    x, y = reg.px(41.0, 7.2)
    reg.draw.text((x, y), "意匠登録出願中", font=f, fill=(70, 10, 14), anchor="mm")
    return reg


def back():
    """The back: the upper panel's louvres, the handles let into the cover's shoulder, the wide opening under its overhang, and the mains inlet's recess."""
    reg = Face(L, "back", C["white"])
    for side in (-1, 1):
        for k in range(3):
            z = 1440 + 22 * k
            reg.area([(side * 84, z), (side * 160, z), (side * 160, z + 11), (side * 84, z + 11)], (142, 144, 146))
        reg.area([(side * 100, 1150), (side * 244, 1150), (side * 236, 1228), (side * 108, 1228)], (176, 177, 174))
        reg.area([(side * 108, 1176), (side * 236, 1176), (side * 232, 1222), (side * 112, 1222)], (120, 121, 122))
    reg.area([(-268, 530), (268, 530), (232, 742), (-232, 742)], (30, 31, 35))
    reg.seam([(0, 530), (0, 742)], (150, 151, 150), 12.0)
    reg.area([(-52, 45), (196, 45), (186, 300), (-42, 300)], (38, 39, 43))
    reg.area([(-178, 60), (-104, 60), (-108, 210), (-174, 210)], (60, 61, 66))
    return reg


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["white"])
    for reg in (side_art("right"), side_art("left"), billboard(made_up), panel(), doors(), monitor(), label(), back()):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "model3_print.png"), optimize=True)
    S.GLASS.framed(S.Screens(made_up).frame(0)).save(os.path.join(out, "model3_still.png"), optimize=True)
    print(f"Model 3: model3_print.png, model3_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
