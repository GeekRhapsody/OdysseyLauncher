"""Draws the printing of a NAOMI card, and its screen at rest, for naomi.py. naomi_layout.py has the sizes, the regions and the colours.

<kind>_print.png: the billboard's card, the lamp under it, the monitor's front with the speakers' grilles, the control panel's top (the
overlay, the instruction card, the coin plate), the box's front with its two doors, its top and its sides, both rails with their lettering, the
monitor cover's louvres and the swatches plain parts take their colour from. <kind>_still.png: the board's start-up, the video's first frame.

NAOMI's billboard is Sega's own "display card", as on its flyer; NAOMI 2's and NAOMI GD-ROM's show the made-up game on the screen, Contrail
Aces, with the board's mark in the corner where Sega's games had it. Only the small NAOMI mark is public domain (naomi_screens.py), and SEGA's
(sega_logo.svg); the cabinet's own lettering is drawn here from its measured corners, and the overlay's sunset is our own. The marks on the
billboards are drawn larger than the real ones, to be read. Run it with the system Python (Pillow, NumPy, ImageMagick), after
tools/made-up-games has made its library:

    python tools/console-models/naomi_print.py naomi artifacts/made-up-games artifacts/naomi
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naomi_layout as L  # noqa: E402
import naomi_screens as S  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = L.COLOURS
SEGA_BLUE = (24, 84, 200)

# The cabinet's lettering, NAOMI under a bar that runs on from its N, in hundredths of its width (x right, y down), measured from a flat print
NAOMI_SLANTED = [
    [(5.7, 24.3), (12.7, 6.1), (13.3, 4.9), (14.7, 4.4), (17.8, 4.4), (18.7, 5.4), (20.5, 15.6), (25, 6.1), (26.2, 4.4), (91.5, 4.4), (93.3, 5.6),
     (93.3, 6.7), (30.5, 6.7), (23.7, 23.3), (22.5, 24.3), (19, 24.3), (17.8, 23.3), (15.2, 10.8), (9.5, 24.3)],
    [(24.5, 24.2), (36.4, 8.4), (38, 7.9), (43, 7.9), (43, 24), (37.5, 24), (37.5, 20.8), (29.9, 20.8), (27.4, 24.2)],
    [(45.1, 22.2), (45.5, 19.5), (49.7, 9.2), (50.6, 8.3), (52, 7.9), (62.2, 7.9), (63.6, 8.5), (64.1, 9.8), (60.4, 20), (59, 22.5), (57, 23.8),
     (46.6, 23.8), (45.5, 23.2)],
    [(60.8, 23.8), (67, 8.2), (68, 7.7), (74.1, 7.7), (73, 16.3), (78.5, 8.2), (79.5, 7.7), (85.9, 7.7), (79.3, 23.8), (74.1, 23.8), (79.2, 11.6),
     (70.5, 23.8), (66.7, 23.8), (68.7, 11.6), (63.6, 23.8)],
    [(81.9, 23.8), (88, 8.2), (89, 7.6), (93, 7.6), (86.5, 23.8)]]
NAOMI_HOLES = [
    [(33, 17.1), (37.6, 11.2), (37.6, 17.1)],
    [(49.4, 20.5), (53.4, 11), (54.5, 10.5), (59.2, 10.5), (59.8, 11.2), (56, 20.5), (55.2, 21.1), (50, 21.1)]]


class Face(Region):
    """A region drawn in its face's own millimetres (naomi_layout.VIEWS): x to the right, v up."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.v0, self.v1 = L.VIEWS[name]
        super().__init__(L.REGIONS[name], self.x1 - self.x0, self.v1 - self.v0, ground + (255,))

    def at(self, x, v):
        return (x - self.x0, self.v1 - v)

    def px(self, x, v):
        return self.p(*self.at(x, v))

    def area(self, points, fill):
        self.poly([self.at(*q) for q in points], fill)

    def box_(self, x0, x1, v0, v1, fill, r=0.0):
        self.rect_(*self.at(x0, v1), *self.at(x1, v0), fill, r=r)

    def dot(self, x, v, r, fill):
        self.circle(*self.at(x, v), r, fill)

    def soft(self, points, colour, blur, strength=1.0):
        """A shape with soft edges, blur millimetres wide."""
        cover = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(cover).polygon([self.px(*q) for q in points], fill=round(255 * strength))
        self.img.paste(colour + (255,), (0, 0), cover.filter(ImageFilter.GaussianBlur(blur * self.sx)))

    def seam(self, points, colour, width):
        self.draw.line([self.px(*q) for q in points], fill=colour, width=max(1, round(width * self.sx)), joint="curve")

    def cut(self, points):
        cover = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(cover).polygon([self.px(*q) for q in points], fill=255)
        return cover

    def stamp(self, image, x, v, width, over=None):
        """A picture (RGBA), width across, its middle at (x, v), kept inside the shape over."""
        size = (round(width * self.sx), round(width * image.height / image.width * self.sy))
        layer = self.layer()
        cx, cy = self.px(x, v)
        layer.paste(image.resize(size, Image.LANCZOS), (round(cx - size[0] / 2), round(cy - size[1] / 2)))
        if over is not None:
            blank = self.layer()
            blank.paste(layer, (0, 0), over)
            layer = blank
        self.over(layer)


def sega(colour=SEGA_BLUE, outline=(250, 250, 250)):
    """SEGA's mark in its colour, with a pale line round it, as a picture."""
    ink = mask("sega_logo.svg", 200)
    cover = Image.new("L", (ink.width + 40, ink.height + 40), 0)
    cover.paste(ink, (20, 20))
    out = Image.new("RGBA", cover.size, outline + (0,))
    out.putalpha(cover.filter(ImageFilter.MaxFilter(25)))
    top = Image.new("RGBA", cover.size, colour + (0,))
    top.putalpha(cover)
    return Image.alpha_composite(out, top)


def cabinet_mark(px, ink=(20, 20, 22), bar=True):
    """NAOMI, and with bar UNIVERSAL CABINET in white on its red bar and the red triangle, as a picture px wide."""
    k = px * 2 / 100.0
    img = Image.new("RGBA", (px * 2, round((34.0 if bar else 25.0) * k)), ink + (0,))
    d = ImageDraw.Draw(img)
    for letter in NAOMI_SLANTED:
        d.polygon([(x * k, y * k) for x, y in letter], fill=ink + (255,))
    for hole in NAOMI_HOLES:
        d.polygon([(x * k, y * k) for x, y in hole], fill=ink + (0,))
    if bar:
        d.polygon([(x * k, y * k) for x, y in ((94.3, 13.1), (99.3, 23.9), (90.0, 23.9))], fill=(222, 44, 36, 255))
        d.polygon([(x * k, y * k) for x, y in ((4.8, 26.0), (100.0, 25.2), (100.0, 32.3), (2.0, 33.3))], fill=(222, 44, 36, 255))
        f = S.ImageFont.truetype(S.FONTS + "arialbd.ttf", round(7.6 * k))
        words = Image.new("L", (round(d.textlength("UNIVERSAL CABINET", font=f)), round(8.0 * k)), 0)
        ImageDraw.Draw(words).text((0, 4.0 * k), "UNIVERSAL CABINET", font=f, fill=255, anchor="lm")
        words = words.resize((round(89.5 * k), words.height), Image.LANCZOS)      # its letters are wide
        img.paste((250, 250, 250, 255), (round(6.3 * k), round(25.3 * k)), words)
    return img.resize((px, img.height // 2), Image.LANCZOS)


def sunset(w, h, stops, seed, streak=7.0):
    """A band of cloudy colour, our own: stops of (height 0 at the foot to 1, colour), pulled out sideways by noise."""
    rng = np.random.default_rng(seed)
    noise = np.zeros((h, w))
    for k, size in enumerate((4, 8, 16, 32)):
        grid = Image.fromarray((rng.random((size + 1, max(2, round(size * w / h / streak)) + 1)) * 255).astype("uint8"))
        noise += np.asarray(grid.resize((w, h), Image.BICUBIC), float) / 255 / 2 ** k
    noise = (noise - noise.mean()) / noise.std()
    level = np.clip(np.linspace(1, 0, h)[:, None] + 0.045 * noise, 0, 1)
    at = [s[0] for s in stops]
    return Image.fromarray(np.stack([np.interp(level, at, [s[1][c] for s in stops]) for c in range(3)], -1).clip(0, 255).astype("uint8"))


# ---- The faces -------------------------------------------------------------------------------------------------------------

def billboard(kind, made_up):
    reg = Face("billboard", C["white"])
    foot, top, high = L.BILLBOARD["frame"]
    lift = L.BILLBOARD["lift"]
    frame = [(-foot, lift), (foot, lift), (top, lift + high - 8), (top - 10, lift + high), (-top + 10, lift + high), (-top, lift + high - 8)]
    reg.area(frame, (16, 16, 19))
    foot, top, high = L.BILLBOARD["card"]
    low = lift + 18
    card = [(-foot, low), (foot, low), (top, low + high), (-top, low + high)]
    cover = reg.cut(card)
    size = reg.img.size
    if kind == "naomi":                                       # Sega's display card: orange, a burst of light in the yellow over it
        art = Image.new("RGB", size, (255, 138, 16))
        d = ImageDraw.Draw(art)
        d.rectangle([0, 0, size[0], reg.px(0, low + high * 0.42)[1]], fill=(255, 190, 22))
        rays = Image.new("L", size, 0)
        rd = ImageDraw.Draw(rays)
        rng = np.random.default_rng(3)
        cx, cy = reg.px(0, low + high * 0.72)
        for a in np.sort(rng.uniform(0, 2 * math.pi, 46)):
            reach, wide = rng.uniform(0.10, 0.27) * size[0], rng.uniform(0.02, 0.07)
            rd.polygon([(cx, cy)] + [(cx + reach * math.cos(a + s * wide), cy + 0.5 * reach * math.sin(a + s * wide)) for s in (-1, 1)], fill=235)
        rd.rectangle([0, reg.px(0, low + high * 0.42)[1], size[0], size[1]], fill=0)
        art.paste((255, 250, 214), (0, 0), rays.filter(ImageFilter.GaussianBlur(2.2 * reg.sx)))
        reg.img.paste(art, (0, 0), cover)
        reg.stamp(cabinet_mark(900), 0, low + high * 0.60, 300)
        reg.stamp(sega(), 0, low + high * 0.17, 92)
    else:
        name = Image.open(os.path.join(made_up, "library", "media", "ps2", "logos", "Contrail Aces (Europe).png")).convert("RGBA")
        name = name.crop(name.getbbox())
        if kind == "naomi2":
            art = Image.open(os.path.join(made_up, "paintings", "contrail-aces", "keyart.png")).convert("RGB").crop((0, 690, 1024, 1130))
        else:
            art = Image.open(os.path.join(made_up, "paintings", "contrail-aces", "screen-ps2.png")).convert("RGB").crop((60, 130, 766, 433))
        x0, y0 = reg.px(-foot, low + high)
        x1, y1 = reg.px(foot, low)
        art = ImageEnhance.Color(ImageEnhance.Brightness(art).enhance(1.35 if kind == "naomi2" else 1.6)).enhance(1.15)      # lit from behind
        whole = Image.new("RGB", size)
        whole.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.BICUBIC), (round(x0), round(y0)))
        reg.img.paste(whole, (0, 0), cover)
        glow = Image.new("RGBA", name.size, (6, 10, 40, 0))
        glow.putalpha(name.getchannel("A").filter(ImageFilter.GaussianBlur(40)).point(lambda v: min(255, v * 2)))
        for picture in (glow, name):
            reg.stamp(picture, 0, low + 52, 380, cover)
        plate(reg, kind, low + high - 40)
    for x in (-290.0, 0.0, 290.0):
        reg.dot(x, lift + 9, 4.5, C["steel"])
    return reg


def plate(reg, kind, v):
    """The board's mark in the card's top corner: NAOMI 2's on the left, NAOMI GD-ROM's on the right, each on white."""
    px = 1000
    img = Image.new("RGBA", (px, 330 if kind == "naomi2" else 420), (248, 248, 248, 255))
    d = ImageDraw.Draw(img)
    S.logo(d, px / 2, 165, 720 if kind == "naomi2" else 860, kind == "naomi2")
    if kind == "naomigd":
        S.gd_bar(d, px / 2, 272, 870, 112)
    reg.stamp(img, -146 if kind == "naomi2" else 146, v, 170)


def lamp():
    """The strip under the billboard, its tube alight: yellow in the middle, red towards its ends, ribbed along its length."""
    reg = Face("lamp", C["red"])
    w, h = reg.img.size
    across = np.abs(np.linspace(reg.x0, reg.x1, w)) / 341.0
    up = np.linspace(0, 1, h)
    heat = np.clip(1.12 - across ** 3.2, 0, 1)[None, :] * (0.66 + 0.34 * np.exp(-((up - 0.56) / 0.27) ** 2))[:, None]
    heat *= (1 - 0.10 * (0.5 - 0.5 * np.cos(up * 2 * math.pi * 5)))[:, None]
    stops = [0.0, 0.35, 0.62, 0.82, 1.0]
    colours = [(196, 16, 10), (232, 40, 10), (255, 110, 10), (255, 190, 30), (255, 244, 170)]
    rgb = np.stack([np.interp(heat, stops, [c[k] for c in colours]) for k in range(3)], -1)
    reg.img = Image.fromarray(rgb.astype("uint8")).convert("RGBA")
    return reg


def arched(x, s0, s1, arch, n=12):
    """A rectangle -x to x, s0 to s1, its top edge arched up by arch in the middle."""
    top = [(x * (1 - 2 * k / n), s1 + arch * (1 - (1 - 2 * k / n) ** 2)) for k in range(n + 1)]
    return [(-x, s0), (x, s0)] + top


def monitor():
    reg = Face("monitor", C["white"])
    g, s, sp = L.GLASS, L.SCREEN, L.SPEAKERS
    reg.soft(arched(g["x"] + 5, g["s"][0] - 5, g["s"][1] + 5, g["arch"]), C["shade"], 3.0)
    reg.area(arched(g["x"], *g["s"], g["arch"]), C["surround"])
    reg.soft([(-g["x"] + 20, s["s"][1] + 24), (g["x"] - 20, s["s"][1] + 24), (g["x"] - 20, g["s"][1] - 8), (-g["x"] + 20, g["s"][1] - 8)], (60, 62, 71), 14.0)
    reg.soft([(-g["x"] + 20, 2), (g["x"] - 20, 2), (g["x"] - 20, s["s"][0] - 22), (-g["x"] + 20, s["s"][0] - 22)], (61, 63, 72), 14.0)
    reg.soft(arched(s["x"] + 5, s["s"][0] - 5, s["s"][1] + 5, s["arch"]), C["well"], 2.0)
    reg.stamp(cabinet_mark(400), 0, sum(L.EMBLEM["s"]) / 2, 2 * L.EMBLEM["x"])
    reg.box_(-346, 346, -110, L.HOUSING["foot"], C["white"])                     # below the monitor: the speakers
    reg.soft([(-346, L.HOUSING["foot"] - 7), (346, L.HOUSING["foot"] - 7), (346, L.HOUSING["foot"]), (-346, L.HOUSING["foot"])], (158, 160, 160), 3.0)
    for side in (-1, 1):
        x0, x1 = (sp["x"][0], sp["x"][1]) if side > 0 else (-sp["x"][1], -sp["x"][0])
        reg.box_(x0, x1, sp["s"][0] + 16, L.HOUSING["foot"] - 2, (38, 39, 44))
        for i in range(int((x1 - x0) / 7) - 1):
            for j in range(8):
                reg.dot(x0 + 5 + i * 7 + (j % 2) * 3.5, sp["s"][0] + 20 + j * 6.6, 1.9, (62, 63, 69))
        reg.seam([(side * 46, L.HOUSING["foot"]), (side * 46, -110)], C["shade"], 2.5)
    return reg


def panel(kind):
    reg = Face("panel", C["white"])
    w, h = reg.img.size
    reg.seam([(-372, 232), (190, 232)], (168, 170, 168), 2.6)                    # where the panel's front opens
    reg.seam([(-82, 346), (-46, 246), (36, 246), (40, 346)], C["shade"], 2.4)
    c = L.CARD
    y0, y1 = c["y"]
    reg.box_(-c["x"] - 3, c["x"] + 3, y0 - 3, y1 + 3, (150, 152, 152))
    reg.box_(-c["x"], c["x"], y0, y1, (36, 34, 34))
    inner = (-c["x"] + c["clip"], c["x"] - c["clip"], y0 + 2, y1 - 2)
    if kind == "naomi":                                       # Sega's own: an empty card, and the words that say so
        reg.box_(*inner, (246, 122, 22))
        reg.text("INSTRUCTION SPACE", "arialbd.ttf", 15, *reg.at(0, sum(c["y"]) / 2), (255, 244, 224))
    else:
        reg.box_(*inner, (22, 52, 140))
        wide = (inner[1] - inner[0] - 50) / 4
        for k, (colour, words) in enumerate((((240, 196, 40), "STICK  FLY"), ((240, 196, 40), "1  GUN"), ((240, 196, 40), "2  MISSILE"), ((110, 200, 90), "1-2 PLAYERS"))):
            x = inner[0] + 10 + k * (wide + 10)
            reg.box_(x, x + wide, inner[2] + 8, inner[3] - 8, colour, r=5)
            reg.box_(x + 5, x + wide - 5, inner[3] - 26, inner[3] - 12, (190, 30, 40), r=3)
            reg.text("CONTRAIL ACES", "arialbd.ttf", 8, *reg.at(x + wide / 2, inner[3] - 19), (250, 250, 250))
            reg.text(words, "arialbd.ttf", 13, *reg.at(x + wide / 2, inner[2] + 28), (30, 30, 50))
    edge = (244, 118, 20)
    reg.area(L.OVERLAY, edge)
    sky = [(0.0, (255, 224, 60)), (0.22, (255, 206, 42)), (0.42, (250, 150, 20)), (0.66, (206, 70, 14)), (0.82, (96, 22, 14)), (0.93, (22, 10, 12)), (1.0, (12, 8, 10))]
    art = Image.new("RGB", reg.img.size)
    (x0, top), (x1, low) = reg.px(-322, 131), reg.px(322, 8)
    art.paste(sunset(round(x1 - x0), round(low - top), sky, 11), (round(x0), round(top)))
    reg.img.paste(art, (0, 0), reg.cut([(x * 0.966, 131 if y > 130 else max(17.0, y + 8)) for x, y in L.OVERLAY]))
    reg.stamp(sega((34, 120, 220), (190, 226, 250)), 0, 119, 50)
    for x, words in ((-18, "1PLAY"), (18, "2PLAY")):
        reg.text(words, "ariblk.ttf", 7.6, *reg.at(x, 102.5), (236, 222, 60))
    reg.stamp(cabinet_mark(600), 0, 46, 82)
    for k, words in enumerate(("A new interaction starts from here!", "NAOMI CABINET for worldwide common", "use with a new link and lighting system.")):
        reg.text(words, "arialbd.ttf", 4.6 if k == 0 else 4.0, *reg.at(0, 29 - 5 * k), (30, 26, 20))
    for x, y in L.SCREWS:
        reg.dot(x, y, 4.6, (120, 84, 50))
        reg.dot(x, y, 3.6, C["steel"])
    window = L.COIN["window"]
    reg.area(L.COIN["plate"], C["white"])
    reg.box_(window[0], window[1], window[2], window[3], (226, 92, 22))
    reg.text("INSERT COIN", "arialbd.ttf", 6.4, *reg.at((window[0] + window[1]) / 2, window[2] - 5), (206, 60, 30))
    return reg


def front():
    reg = Face("front", C["white"])
    line = (160, 162, 161)
    for x0, x1, z0, z1, r in L.DOORS:
        reg.box_(x0 - 2.4, x1 + 2.4, z0 - 2.4, z1 + 2.4, line, r=r + 2.4)
        reg.box_(x0 + 0.6, x1 - 0.6, z0 + 0.6, z1 - 0.6, C["white"], r=r)
        reg.soft([(x0 + 8, z0 + 8), (x1 - 8, z0 + 8), (x1 - 8, z0 + 60), (x0 + 8, z0 + 60)], C["shade"], 16.0)
    return reg


def rail(left=False):
    """A rail's outer face, its foot at the left: silver, its groove and its lettering. The right rail's front edge is at the top; the left
    one's at the foot, its lettering read from above, so upside down here."""
    reg = Face("rail_left" if left else "rail", C["rail"])

    def up(u):                                                # where a line u back from the rail's front edge is drawn
        return u if left else 117.0 - u

    def band(u0, u1, colour, s0=reg.x0, s1=reg.x1):
        reg.box_(s0, s1, min(up(u0), up(u1)), max(up(u0), up(u1)), colour)
    for u0, u1, colour in ((-3, 5, (176, 179, 186)), (5, 24, (158, 161, 168)), (80, 84, C["railedge"]), (84, 104, (162, 165, 172)), (104, 120, (134, 137, 144))):
        band(u0, u1, colour)
    band(67.0, 75.5, (206, 26, 40), 318.0, 1728.0)
    k, ink = reg.sx, (18, 18, 20)
    words = Image.new("RGBA", (round(655 * k), round(80 * reg.sy)), ink + (0,))
    name = cabinet_mark(round(222 * k), ink, bar=False)
    words.alpha_composite(name.resize((name.width, round(65 * reg.sy)), Image.LANCZOS), (0, 0))
    f = S.ImageFont.truetype(S.FONTS + "arialbi.ttf", round(47 * k))
    d = ImageDraw.Draw(words)
    text = Image.new("L", (round(d.textlength("UNIVERSAL CABINET", font=f)) + 20, words.height), 0)
    ImageDraw.Draw(text).text((8, 64.0 * reg.sy), "UNIVERSAL CABINET", font=f, fill=255, anchor="ls")
    text = text.resize((round(437 * k), text.height), Image.LANCZOS)
    words.paste(ink + (255,), (round(212 * k), 0), text)
    small = S.ImageFont.truetype(S.FONTS + "arialbi.ttf", round(8.2 * k))
    d.text((207 * k, 71.2 * reg.sy), "NAOMI CABINET for worldwide common use with a new link and lighting system.", font=small, fill=(250, 250, 250, 255), anchor="lm")
    x, y = reg.px(888.0, 80.0 if left else 117.0)
    reg.img.alpha_composite(words.rotate(180) if left else words, (round(x), round(y)))
    band(-3, 120, C["cap"], 0.0, L.RAIL["cap"])
    return reg


def side():
    """The monitor cover's side: dark grey, a ridge, and the louvres under it, a shade apart only."""
    reg = Face("side", C["tub"])
    for k in range(15):
        z = 918 + 9.2 * k
        reg.seam([(585, z + 14), (765, z)], (38, 40, 47), 3.4)
    reg.seam([(588, 1086), (852, 1030)], (66, 68, 77), 7.0)
    return reg


def lid():
    """The box's top: the gap in front of the lid, which lifts off."""
    reg = Face("lid", C["white"])
    reg.box_(-322, 322, L.SEAM[0] - 1.0, L.SEAM[1] + 1.0, (120, 121, 122))
    return reg


def flank():
    """The box's side: the soft ridge along it, a little darker under it, and the three vents."""
    reg = Face("flank", C["white"])
    (y0, z0), (y1, z1) = L.BOX["ridge"]
    reg.soft([(y0 + 20, z0 - 6), (y1, z1 - 6), (y1, 30), (y0 + 20, 30)], C["shade"], 8.0)
    reg.soft([(y0 + 20, z0 - 12), (y1, z1 - 12), (y1, z1 + 4), (y0 + 20, z0 + 4)], (226, 227, 222), 4.0)
    for y, z in L.VENTS:
        reg.box_(y, y + L.VENT[0], z, z + L.VENT[1], (138, 140, 142), r=3)
    return reg


def swatches(image):
    d = ImageDraw.Draw(image)
    for name, colour in C.items():
        x, y = L.swatch(name)
        d.rectangle([x - 16, y - 16, x + 15, y + 15], fill=colour)


def main(kind, made_up, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["white"])
    for reg in (billboard(kind, made_up), lamp(), monitor(), panel(kind), front(), rail(), rail(left=True), side(), lid(), flank()):
        reg.paste(image)
    swatches(image)
    image.save(os.path.join(out, f"{kind}_print.png"), optimize=True)
    S.framed(S.Screens(kind, made_up).frame(0)).save(os.path.join(out, f"{kind}_still.png"), optimize=True)
    print(f"{L.KINDS[kind]}: {kind}_print.png, {kind}_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
