"""Draws the printing of the Daphne card, and its screen at rest, for daphne.py. daphne_layout.py has the sizes, the regions and the colours.

daphne_print.png: a side's sticker and the black board round it, the lit sign, the control panel's overlay with its front, the scores' black panel and the red figures on it,
the front with its coin door, the back and the swatches plain parts take their colour from. daphne_still.png: the game's title, the video's first frame.

Dragon's Lair's artwork is its makers', so a made-up game's takes its places in its own manner and colours: Cinderspire, whose young lamplighter goes up a burnt tower after
the thing that grows in it. Its name stands on a burst of flame on each side, as the real one's did, with the fire-breathing vine over it and the lamplighter under it; the sign
has the two of them under a red sky; and thorns grow round the blue and pink control panel. Run it with the system Python (Pillow, NumPy, SciPy), after paintings.py has had
the daphne_spire_* paintings made:

    python tools/console-models/daphne_print.py artifacts/console-paintings artifacts/daphne
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import daphne_layout as L  # noqa: E402
from arcade_kit_print import Face, font, swatches  # noqa: E402
from classic_upright_print import glow, lifted  # noqa: E402
from daphne_cels import cels, name, outlined  # noqa: E402
from daphne_screens import GLASS, Screens  # noqa: E402

C = L.COLOURS
YELLOW, INK, WHITE = (246, 214, 52), (16, 14, 18), (238, 238, 234)
OPTIMA = "GILB____.TTF"


def vinyl(reg, middle=None):
    """Lays a side's black vinyl over a region: a slow light down it from the top of its front, as the launcher lights a flat face all over alike, and a black one would be a hole in
    a dark grid. With middle, the whole region takes the light of that depth and its height from there: the sticker, which goes on both sides."""
    w, h = reg.img.size
    y = np.linspace(reg.x0, reg.x1, w)[None, :] * np.ones((h, 1))
    z = np.linspace(reg.v1, reg.v0, h)[:, None] * np.ones((1, w))
    if middle:
        y, z = np.full_like(y, middle[0]), z + middle[1]
    light = 1.34 - 0.34 * np.clip(y / 794.0, 0, 1) - 0.30 * (1 - np.clip(z / 1823.0, 0, 1)) - 0.05 * np.cos((y + z * 0.6) / 240.0)
    reg.img.paste(Image.fromarray((np.array(C["body"], float) * light[..., None]).clip(0, 255).astype("uint8")), (0, 0))
    reg.draw = ImageDraw.Draw(reg.img)


def art(paintings):
    """The sticker on a side: the vine breathing fire, the flame with the game's name on it, and the lamplighter."""
    reg = Face(L, "art", C["body"])
    vinyl(reg, L.ART["right"])
    img = lifted(os.path.join(paintings, "daphne_spire_side.png"), (0, 0, 0), 30.0)
    rgba = np.asarray(img).astype(float)
    r, g, b = (rgba[..., k].copy() for k in range(3))
    head = (r > 90) & (r > g * 1.9) & (b > g * 1.1) & (np.arange(rgba.shape[0])[:, None] < 360)        # the pod was painted crimson here: green, as in the game
    for k, v in enumerate((r * 0.30 + g * 0.2, r * 0.78 + g * 0.3, r * 0.34)):
        rgba[..., k] = np.where(head, v, rgba[..., k])
    img = Image.fromarray(rgba.clip(0, 255).astype("uint8"))
    img = img.crop(img.getchannel("A").point(lambda a: 255 if a > 90 else 0).getbbox())
    high = L.ART["high"] - 26.0
    wide = high * img.width / img.height
    under = outlined(img, (20, 20, 22), 9)                                     # the sticker's own black, a little darker than the vinyl round it
    reg.stamp(under, 0, L.ART["high"] / 2, wide * under.width / img.width)
    words = outlined(name(300, (214, 20, 16), (58, 4, 6), (240, 52, 24)), (255, 240, 70), 7).rotate(3.0, Image.BICUBIC, expand=True)
    reg.stamp(words, -14, L.ART["high"] / 2 + high * 0.108, wide * 0.84)
    return reg


def side():
    reg = Face(L, "side", C["body"])
    vinyl(reg)
    return reg


def sky(img, x0, x1, size):
    """A stretch of the sign's painting, x0 to x1 of its width, over the middle of its height, at a size."""
    w, h = img.size
    return img.crop((round(x0 * w), round(0.262 * h), round(x1 * w), round(0.805 * h))).resize(size, Image.LANCZOS)


def sign(paintings):
    """The sign, lit from behind: the lamplighter at its left end and the vine at its right under a burning sky, and the game's name between them."""
    reg = Face(L, "sign", (220, 60, 20))
    w, h = reg.img.size
    img = Image.open(os.path.join(paintings, "daphne_spire_marquee.png")).convert("RGB")
    scale = h / (0.543 * img.height)
    left, right = round(0.335 * img.width * scale), round(0.235 * img.width * scale)
    banner = sky(img, 0.34, 0.74, (w, h))
    for x0, x1, wide, at in ((0.0, 0.335, left, 0), (0.765, 1.0, right, w - right)):
        part = sky(img, x0, x1, (wide, h))
        fade = np.ones(wide)
        edge = round(wide * 0.22)
        fade[:edge] = np.linspace(0, 1, edge)
        cover = Image.fromarray((np.broadcast_to(fade if at else fade[::-1], (h, wide)) * 255).astype("uint8"))
        banner.paste(part, (at, 0), cover)
    reg.img.paste(banner, (0, 0))
    words = name(300, (250, 176, 20), (52, 8, 8), (255, 244, 120), 0.07)
    reg.stamp(words, 8, (L.VIEWS["sign"][3]) * 0.50, 372)
    glow(reg, (255, 200, 150))
    return reg


def clouds(w, h, seed):
    """Soft cloudy noise, 0 to 1."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w))
    for k, size in enumerate((3, 6, 12, 24)):
        grid = Image.fromarray((rng.random((size + 1, round(size * w / h / 2.6) + 2)) * 255).astype("uint8"))
        out += np.asarray(grid.resize((w, h), Image.BICUBIC), float) / 255 / 1.8 ** k
    return (out - out.min()) / np.ptp(out)


def thorns(reg, points, seed, thick=7.0):
    """A bramble along a path (x, v): two stems twisted round one another, dark brown with a paler edge, and thorns to either side."""
    rng = np.random.default_rng(seed)
    path, n = [], 5
    for (x0, v0), (x1, v1) in zip(points, points[1:]):
        steps = max(2, round(math.hypot(x1 - x0, v1 - v0) / n))
        path += [(x0 + (x1 - x0) * k / steps, v0 + (v1 - v0) * k / steps) for k in range(steps)]
    path.append(points[-1])
    bend = np.arange(len(path)) * 0.62 + seed
    path = np.array(path) + np.stack([np.sin(bend * 0.83) * 2.6, np.cos(bend) * 2.6], 1) + rng.normal(0, 0.35, (len(path), 2))
    way = np.gradient(path, axis=0)
    way /= np.maximum(1e-6, np.hypot(*way.T))[:, None]
    across = np.stack([-way[:, 1], way[:, 0]], 1)
    turn = np.arange(len(path)) * 0.30
    for k in range(0, len(path), 3):                                           # the thorns
        s = (-1) ** (k // 3)
        p, q = path[k] + across[k] * s * (thick * 0.7 + 8.0) + way[k] * 3, path[k]
        reg.area([tuple(q - way[k] * 2.1), tuple(p), tuple(q + way[k] * 2.1)], (40, 24, 20))
    for phase0, colour, wide in ((0.0, (40, 24, 20), thick), (math.pi, (52, 32, 24), thick * 0.9), (0.0, (106, 70, 44), thick * 0.34), (math.pi, (128, 88, 56), thick * 0.26)):
        line = path + across * (np.sin(turn + phase0) * thick * 0.42)[:, None] + (np.array([0.0, 1.0]) if wide < 3 else 0.0)
        reg.seam([tuple(p) for p in line], colour, wide)


def figure(img, colour):
    """A cel's silhouette in one colour."""
    out = Image.new("RGBA", img.size, colour + (0,))
    out.putalpha(img.getchannel("A"))
    return out


def panel(paintings):
    """The control panel's overlay: a blue sky that turns pink to the right, thorns round it, the name at its back, a word over each button, and on its front a sword in
    yellow fire."""
    reg = Face(L, "panel", (70, 150, 210))
    w, h = reg.img.size
    t = np.linspace(0, 1, w)[None, :] + (clouds(w, h, 3) - 0.5) * 0.34
    puff = clouds(w, h, 8)[..., None]
    stops = [(0.0, (62, 168, 226)), (0.36, (84, 176, 232)), (0.52, (136, 116, 214)), (0.64, (232, 84, 164)), (1.0, (246, 64, 140))]
    rgb = np.stack([np.interp(t, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], -1)
    shade = np.stack([np.interp(t, [0.0, 0.5, 1.0], v) for v in ((34, 96, 112), (92, 72, 62), (178, 130, 178))], -1)
    rgb = rgb * (1 - 0.42 * puff ** 2) + shade * 0.42 * puff ** 2 + 34 * np.clip(0.42 - puff, 0, 1)
    reg.img.paste(Image.fromarray(rgb.clip(0, 255).astype("uint8")), (0, 0))
    reg.draw = ImageDraw.Draw(reg.img)
    foot, long = L.VIEWS["panel"][2], L.LONG

    rng = np.random.default_rng(5)                                             # the front: the fire round the sword
    for colour, reach, blur in (((246, 222, 40), 38.0, 1.4), ((255, 244, 130), 24.0, 3.0)):
        edge = [(-236 + 472 * k / 40, foot * 0.5 + (reach + rng.normal(0, 5)) * (0.55 + 0.45 * math.sin(math.pi * (0.1 + 0.8 * k / 40)))) for k in range(41)]
        edge += [(236 - 472 * k / 40, foot * 0.5 - (reach + rng.normal(0, 5)) * (0.55 + 0.45 * math.sin(math.pi * (0.1 + 0.8 * k / 40)))) for k in range(41)]
        reg.soft(edge, colour, blur)
    reg.draw = ImageDraw.Draw(reg.img)
    mid = foot * 0.5
    blade = [(-186, mid), (-166, mid + 7), (92, mid + 8.5), (92, mid - 8.5), (-166, mid - 7)]
    reg.area([(x + (-4 if x < 0 else 0), v + (2 if v > mid else -2 if v < mid else 0)) for x, v in blade], INK)
    reg.area(blade, (206, 214, 224))
    reg.area([(-186, mid), (-166, mid + 7), (92, mid + 8.5), (92, mid + 1)], (150, 164, 184))
    for x0, x1, v, colour in ((92, 100, 24, (196, 138, 30)), (100, 142, 5.5, (70, 40, 26)), (142, 156, 9, (196, 138, 30))):
        reg.box_(x0 - 1.5, x1 + 1.5, mid - v - 1.5, mid + v + 1.5, INK, r=3)
        reg.box_(x0, x1, mid - v, mid + v, colour, r=3)

    for k, (path, thick) in enumerate((([(-290, 10), (-250, 7), (-120, 12), (0, 7), (120, 12), (250, 7), (290, 10)], 6.0), ([(-288, 12), (-290, 90), (-286, 170), (-290, long - 10)], 6.0), ([(288, 12), (290, 90), (286, 170), (290, long - 10)], 6.0),
                                       ([(-290, long - 10), (-200, long - 13), (-118, long - 9), (-112, long - 42), (-60, long - 56), (0, long - 62), (64, long - 56), (114, long - 42), (120, long - 9), (200, long - 13), (290, long - 10)], 5.5),
                                       ([(-44, 12), (-46, 70), (-38, 130), (-4, long - 64)], 5.0), ([(40, 12), (42, 70), (34, 130), (4, long - 64)], 5.0),
                                       ([(-292, foot + 8), (-150, foot + 7), (0, foot + 9), (150, foot + 7), (292, foot + 8)], 5.0), ([(-284, foot + 10), (-288, -14)], 5.0), ([(284, foot + 10), (288, -14)], 5.0))):
        thorns(reg, path, 20 + k, thick)
    reg.dot(L.STICKS["p1"][0], L.drawn_at(L.STICKS["p1"][1]), 34, (34, 22, 24))
    for x in (-36, 30):
        for dv in (-32, 30):
            reg.dot(x, L.drawn_at(L.STICKS["p1"][1]) + dv, 6.0, (150, 150, 152))
            reg.dot(x - 1, L.drawn_at(L.STICKS["p1"][1]) + dv + 1, 3.0, (206, 206, 206))
    reg.stamp(name(200, (246, 190, 30), (40, 14, 10), (255, 236, 110), 0.07), 0, long - 32, 196)
    for x, v in L.BUTTONS["sword"]:
        reg.text("SWORD", "ariblk.ttf", 10.5, *reg.at(x, L.drawn_at(v) + 31), INK)
    wick1, wick2 = (cels(os.path.join(paintings, f"daphne_spire_{sheet}.png"), n, n) for sheet, n in (("wick1", 4), ("wick2", 3)))
    small = figure(wick2[7][0], INK)
    for (x, v), count in zip(L.BUTTONS["start"], (1, 2)):
        for k in range(count):
            reg.stamp(small, x + 40 + 23 * k, L.drawn_at(v), 24)
    reg.stamp(wick1[15][0], 92, L.drawn_at(88), 80)
    vine = cels(os.path.join(paintings, "daphne_spire_vine.png"), 2, 2, magenta=True)[1][0].transpose(Image.FLIP_LEFT_RIGHT)
    reg.stamp(vine, -92, L.drawn_at(80), 88)
    return reg


def scores():
    """The black panel over the screen: a grille at each end, and between them the words and the dark red windows of the players' scores."""
    reg = Face(L, "scores", (20, 20, 23))
    reg.soft([(-299, 1470), (299, 1500), (299, 1544), (-299, 1544)], (38, 39, 44), 26.0)
    z0, z1 = L.GRILLE_Z
    for x0, x1 in L.GRILLES:
        reg.box_(x0 - 1.5, x1 + 1.5, z0 - 1.5, z1 + 1.5, (8, 8, 9))
        reg.box_(x0, x1, z0, z1, (52, 53, 58))
        reg.soft([((x0 + x1) / 2 + 58 * math.cos(a), (z0 + z1) / 2 + 58 * math.sin(a)) for a in np.linspace(0, 6.283, 40)], (34, 35, 39), 5.0)
        reg.dot((x0 + x1) / 2, (z0 + z1) / 2, 15, (46, 47, 52))
        for x in (x0 + 7, x1 - 7):
            for z in (z0 + 7, z1 - 7):
                reg.dot(x, z, 4.2, (150, 150, 154))
    for who, (x0, x1, v0, v1) in L.WINDOWS.items():
        reg.box_(x0 - 1.5, x1 + 1.5, v0 - 1.5, v1 + 1.5, (8, 4, 5))
        reg.box_(x0, x1, v0, v1, (44, 10, 14))
    for text, x, v, anchor in (("PLAYER 1 SCORE", 3, 1500, "mm"), ("LIVES", 20, 1443, "lm"), ("PLAYER 2 SCORE", 3, 1421, "mm"), ("LIVES", 20, 1366, "lm"), ("CREDITS", 21, 1321, "lm")):
        reg.draw.text(reg.px(x, v), text, font=font(OPTIMA, 14.5 * reg.sy), fill=(226, 220, 60), anchor=anchor)
    return reg


def segments(d, x, y, w, h, ch, colour):
    """A figure of seven segments in a box."""
    t = h * 0.13
    bars = dict(a=(0, 0, 1, 0), g=(0, 0.5, 1, 0.5), d=(0, 1, 1, 1), f=(0, 0, 0, 0.5), b=(1, 0, 1, 0.5), e=(0, 0.5, 0, 1), c=(1, 0.5, 1, 1))
    on = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}[ch]
    lean = h * 0.10
    for s in on:
        x0, y0, x1, y1 = bars[s]
        pts = [(x + x0 * w + lean * (0.5 - y0), y + y0 * h), (x + x1 * w + lean * (0.5 - y1), y + y1 * h)]
        d.line(pts, fill=colour, width=max(1, round(t)))
        for px, py in pts:
            d.ellipse([px - t / 2, py - t / 2, px + t / 2, py + t / 2], fill=colour)


def leds():
    """The lit figures, each a strip as wide as its window: red, as the real ones are in a photograph of a machine that's on."""
    reg = Face(L, "leds", (44, 10, 14))
    for key, (window, figures) in L.FIGURES.items():
        x0, x1, v0, v1 = L.strip(key)
        left, top = reg.px(x0, v1)
        right, foot = reg.px(x1, v0)
        cell = (right - left) / len(figures)
        for k, ch in enumerate(figures):
            wide = min(cell * 0.52, (foot - top) * (0.52 if len(figures) > 2 else 5.5))
            segments(reg.draw, left + cell * (k + 0.5) - wide / 2, top + (foot - top) * 0.15, wide, (foot - top) * 0.70, ch, (255, 52, 40))
    return reg


def front():
    """The black front: the steel frame of the coin door and the door in it, its two slots with their red windows, a plate between them and the returns, and the lock."""
    reg = Face(L, "front", C["body"])
    w, h = reg.img.size
    light = 1.16 - 0.30 * np.linspace(0, 1, h)[:, None] * np.ones((1, w)) - 0.10 * np.abs(np.linspace(-1, 1, w))[None, :]
    reg.img.paste(Image.fromarray((np.array(C["body"], float) * light[..., None]).clip(0, 255).astype("uint8")), (0, 0))
    reg.draw = ImageDraw.Draw(reg.img)
    steel, face, line, shine = (54, 56, 61), (46, 47, 52), (12, 12, 14), (88, 90, 97)
    (x0, x1), (z0, z1) = L.PLATE["x"], L.PLATE["z"]
    reg.box_(x0 - 2, x1 + 2, z0 - 2, z1 + 2, line, r=3)
    reg.box_(x0, x1, z0, z1, steel, r=2)
    for x, z in ((0, z1 - 9), (0, z0 + 9), (x0 + 8, 580), (x1 - 8, 580)):
        reg.dot(x, z, 4, (20, 20, 22))
    (x0, x1), (z0, z1), r = L.DOOR["x"], L.DOOR["z"], L.DOOR["r"]
    reg.box_(x0 - 2, x1 + 2, z0 - 2, z1 + 2, (36, 37, 41), r=r + 2)
    reg.box_(x0, x1, z0, z1, shine, r=r)
    reg.box_(x0 + 2.5, x1 - 2.5, z0 + 2.5, z1 - 2.5, face, r=r - 2)
    for x, z in L.SLOTS:
        reg.box_(x - 27, x + 27, z - 26, z + 26, line, r=4)
        reg.box_(x - 25, x + 25, z - 24, z + 24, (64, 66, 72), r=4)
        reg.box_(x - 20, x + 20, z - 19, z + 19, (20, 20, 22), r=2)
        reg.box_(x - 17, x - 11, z - 17, z + 17, (96, 98, 104))
        reg.box_(x - 15, x - 13, z - 15, z + 15, (4, 4, 4))
        reg.box_(x - 5, x + 17, z - 17, z + 17, (168, 16, 22), r=1)
        reg.soft([(x - 2, z - 13), (x + 14, z - 13), (x + 14, z + 13), (x - 2, z + 13)], (226, 34, 32), 4.0)
        reg.text("25¢", "arialbd.ttf", 10.0, *reg.at(x + 6, z), (255, 206, 190))
    reg.box_(-105, 76, 541, 611, line, r=8)
    reg.box_(-103, 74, 543, 609, (38, 39, 43), r=7)
    reg.text("ARCWAVE", "ariblk.ttf", 24.0, *reg.at(-14.5, 575), (122, 124, 130))
    for x, _ in L.SLOTS:
        reg.box_(x - 27, x + 27, 474, 522, line, r=4)
        reg.box_(x - 25, x + 25, 476, 520, (64, 66, 72), r=4)
        reg.box_(x - 20, x + 20, 480, 510, (12, 12, 14), r=2)
    return reg


def back():
    """The back: a handle's slot in its upper board, the lines of its door, and the vent at its foot."""
    reg = Face(L, "back", C["dark"])
    line = (40, 41, 46)
    for z in (1540, 660, 330):
        reg.seam([(-300, z), (300, z)], line, 4)
    reg.box_(-130, 130, 1680, 1712, (8, 8, 9), r=10)
    for k in range(5):
        reg.box_(-110, 110, 140 + 22 * k, 149 + 22 * k, (8, 8, 9), r=3)
    return reg


def main(paintings, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["dark"])
    for reg in (art(paintings), side(), front(), leds(), back(), sign(paintings), panel(paintings), scores()):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "daphne_print.png"), optimize=True)
    GLASS.framed(Screens(paintings).frame(0)).save(os.path.join(out, "daphne_still.png"), optimize=True)
    print(f"Daphne: daphne_print.png, daphne_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
