"""The WonderSwans' printing, for the console theme's WonderSwan and WonderSwan Color cards (wonderswan.py).
wonderswan_layout.py has the measurements and where each part is in the textures.

Writes three images for each into a folder:
- <kind>_shell.png: the clear plastic, its colour and how much it hides (alpha): the face from the front (the wells
  round the buttons and their moulded crosses, the legends moulded beside them, the speaker's slots, the shade the
  buttons and the screen's surround hold) and the back from behind (the battery's door, the moulded lines). Denser
  round the edges, where a real case is seen through more of itself.
- <kind>_print.png: everything solid: what shows through the plastic (`inside`, the main board's front, and `board`, its
  back), the screen's surround with its printing, the sticker, the buttons' tops, the cartridge's two sides (a made-up
  game) and swatches.
- <kind>_screen.png: the window with the screen switched off, the `video` material's own texture.

WonderSwan's name, its swan and Color are Bandai's own shapes (wonderswan_logo.svg: Wikimedia Commons'
Wonderswan-Color-Logo.svg, public domain), in the colours the consoles have them. Run it with the system Python (Pillow,
numpy, ImageMagick for the SVG):

    python tools/console-models/wonderswan_print.py artifacts/made-up-games artifacts/wonderswans
"""

import io
import math
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wonderswan_layout as L  # noqa: E402
from gba_print import Canvas, circle, mix, rgb, rounded_rect, stadium  # noqa: E402

WHITE, BLACK = (255, 255, 255), (0, 0, 0)
LOGO_VIEW = (2659.3, 2159.0)      # the SVG's own size, and where its three parts are in it
LOGO_PARTS = dict(swan=(490, 0, 2170, 1420), name=(0, 1470, 2659, 1700), color=(480, 1750, 2170, 2159))


# ---- Bandai's lettering -----------------------------------------------------------------------------------------------

@lru_cache
def drawn_logo():
    png = subprocess.run(["magick", "-background", "white", "-density", "96", os.path.join(HERE, "wonderswan_logo.svg"),
                          "-flatten", "-resize", "2659x", "png:-"], check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")


@lru_cache
def logo(part):
    """One part of the logo as a mask, cropped to its ink."""
    img = drawn_logo()
    k = img.width / LOGO_VIEW[0]
    cut = img.crop([round(v * k) for v in LOGO_PARTS[part]])
    ink = ImageChops.invert(cut.convert("HSV").getchannel("S")) if part != "name" else cut.convert("L")
    ink = ImageChops.invert(ink)
    return ink.crop(ink.point(lambda v: 255 if v > 40 else 0).getbbox())


def stamp(c, mask, x0, x1, z0, z1, colour):
    """A mask drawn in colour across a box of the canvas."""
    (px0, py0), (px1, py1) = c.p(x0, z1), c.p(x1, z0)
    size = (round(px1 - px0), round(py1 - py0))
    c.img.paste(Image.new("RGBA", size, colour + (255,)), (round(px0), round(py0)), mask.resize(size, Image.LANCZOS))


def soft(c, draw, colour, alpha, blur):
    """draw(ImageDraw) in white on black, blurred by blur mm, laid over the canvas as colour at alpha."""
    mask = Image.new("L", c.img.size, 0)
    draw(ImageDraw.Draw(mask))
    if blur:
        mask = mask.filter(ImageFilter.GaussianBlur(blur * c.sx))
    layer = Image.new("RGBA", c.img.size, colour + (0,))
    layer.putalpha(mask.point(lambda v: round(v * alpha)))
    c.over(layer)


# ---- The clear plastic ------------------------------------------------------------------------------------------------

class Clear:
    """A region of the shell: its colour, and beside it how much it hides, 0 to 255, drawn together."""

    def __init__(self, rect, box, colour, hides):
        self.colour = Canvas(rect, box, colour)
        self.hides = Canvas(rect, box, (hides,) * 3)

    def shape(self, points, colour, hides, blur=0.0, strength=1.0):
        for c, tone in ((self.colour, colour), (self.hides, (hides,) * 3)):
            soft(c, lambda d, c=c: d.polygon([c.p(*p) for p in points], fill=255), tone, strength, blur)

    def stroke(self, points, width, colour, hides, blur=0.0, strength=1.0):
        for c, tone in ((self.colour, colour), (self.hides, (hides,) * 3)):
            soft(c, lambda d, c=c: d.line([c.p(*p) for p in points], fill=255, width=max(1, round(width * c.sx)),
                                          joint="curve"), tone, strength, blur)

    def letters(self, s, x, z, size, base, turn=0.0, stretch=1.0):
        """A moulded legend: its dark side, then its lit one."""
        for d, tone, hides in ((0.14, mix(base, BLACK, 0.6), 235), (-0.08, mix(base, WHITE, 0.25), 200)):
            self.colour.text(s, "arialbi.ttf", size, x + d, z - d, tone, turn=turn, stretch=stretch)
            self.hides.text(s, "arialbi.ttf", size, x + d, z - d, (hides,) * 3, turn=turn, stretch=stretch)

    def paste(self, atlas):
        x, y, w, h = self.colour.rect
        rgb_, a = (c.img.convert("RGB").resize((w, h), Image.LANCZOS) for c in (self.colour, self.hides))
        out = np.dstack([np.asarray(rgb_), np.asarray(a)[..., :1]])
        out = np.pad(out, ((L.PAD, L.PAD), (L.PAD, L.PAD), (0, 0)), mode="edge")
        atlas.paste(Image.fromarray(out), (x - L.PAD, y - L.PAD))


def rim(s, outline, base, hides):
    """The case's edge: darker and denser, as it's seen through its own depth."""
    loop = outline + outline[:1]
    s.stroke(loop, 5.0, mix(base, BLACK, 0.18), hides, blur=1.1, strength=0.8)
    s.stroke(loop, 1.6, mix(base, BLACK, 0.4), min(255, hides + 25), blur=0.25, strength=0.9)


def star(cx, cz, reach, half, degrees):
    """A thin four-sided spike both ways through (cx, cz): one line of a clover's moulded cross."""
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return [(cx + x * c - z * s, cz + x * s + z * c) for x, z in ((reach, 0), (2.5, half), (-2.5, half), (-reach, 0),
                                                                  (-2.5, -half), (2.5, -half))]


def clover(s, m, name, base):
    """The well a clover (or A and B) sits in: the shade round its buttons, its cross, on the Color its round key pad."""
    cx, cz = m["clovers"][name]
    dark = mix(base, BLACK, 0.62)
    leaves = [n for n, (c, _) in L.LEAVES.items() if c == name]
    if "disc" in m and name != "AB":
        ring = circle(cx, cz, m["disc"], 72)
        s.shape(ring, mix(base, BLACK, 0.22), 150)
        s.stroke(ring + ring[:1], 0.55, dark, 225)
        s.stroke(circle(cx - 0.15, cz + 0.15, m["disc"] - 0.6, 72), 0.25, mix(base, WHITE, 0.4), 190, strength=0.8)
    elif "disc" in m:
        well = stadium(*[(a + b) / 2 for a, b in zip(L.leaf_middle(m, "A"), L.leaf_middle(m, "B"))], 23.5, 14.0, 45.0)
        s.shape(well, mix(base, BLACK, 0.22), 150)
        s.stroke(well + well[:1], 0.5, dark, 220)
    for n in leaves:
        s.shape(L.leaf(m, n, 1.5), dark, 215, blur=0.7, strength=0.75)
    if name != "AB":
        for degrees in (45.0, 135.0):
            s.shape(star(cx, cz, 10.6, 0.95, degrees), mix(base, BLACK, 0.72), 235, blur=0.12)
            s.shape(star(cx - 0.25, cz + 0.3, 10.0, 0.22, degrees), mix(base, WHITE, 0.35), 205, blur=0.08)
    for n in leaves:
        s.shape(L.leaf(m, n, 0.42), mix(base, BLACK, 0.82), 250)


def dots(s, m, name, base):
    """The dots moulded outside each of the WonderSwan's leaves: one to four."""
    cx, cz = m["clovers"][name]
    for k in range(4):
        a = math.radians(90.0 - 90.0 * k)
        for i in range(k + 1):
            u, v = 11.2, (i - k / 2) * 1.5
            x, z = cx + u * math.cos(a) - v * math.sin(a), cz + u * math.sin(a) + v * math.cos(a)
            s.shape(circle(x + 0.1, z - 0.1, 0.42, 16), mix(base, BLACK, 0.6), 230)
            s.shape(circle(x - 0.08, z + 0.08, 0.2, 12), mix(base, WHITE, 0.4), 220)


def legends(s, m, base):
    """What's moulded into the WonderSwan's face: the clovers' letters and dots, A, B, ON and OFF."""
    for name in "YX":
        dots(s, m, name, base)
        cx, cz = m["clovers"][name]
        s.letters(name, cx - 8.4, cz - 8.7, 3.0, base, turn=-45.0)
    ax, az = L.leaf_middle(m, "A")
    bx, bz = L.leaf_middle(m, "B")
    s.letters("A", ax - 4.4, az + 4.9, 2.9, base)
    s.letters("B", bx - 4.6, bz + 4.8, 2.9, base)
    s.letters("ON", -57.6, 43.2, 1.9, base, turn=-90.0)
    s.letters("OFF", -57.7, 35.2, 1.9, base, turn=-90.0)
    fin = [(46.8, 44.6), (50.0, 41.0), (53.6, 37.4), (55.8, 34.2), (56.8, 29.0), (56.8, 21.0), (55.4, 16.4), (52.4, 13.0),
           (48.0, 11.2), (44.6, 11.0)]
    s.stroke(fin, 0.7, mix(base, BLACK, 0.55), 215, blur=0.2, strength=0.9)
    s.stroke([(x + 0.6, z - 0.4) for x, z in fin], 0.35, mix(base, WHITE, 0.35), 180, blur=0.15, strength=0.8)


def speaker(s, m, base):
    """The disc over the speaker, the clearest part of the case, and the slots over the edge beside it."""
    x, z, r = m["speaker"]
    s.shape(circle(x, z, r - 0.4, 64), mix(base, WHITE, 0.22), 70, blur=0.2)
    s.stroke(circle(x, z, r, 64), 0.6, mix(base, BLACK, 0.5), 205, blur=0.08)
    end = m["width"] / 2
    start = 49.4 if "disc" not in m else 58.6
    for k in range(5):
        zz = z + 4.1 - 2.04 * k
        if "disc" not in m:
            s.shape(rounded_rect(start, zz - 0.62, end - 1.2, zz + 0.62, 0.6), mix(base, BLACK, 0.3), 120)
        s.shape(rounded_rect(max(start, end - 4.2), zz - 0.55, end + 1.0, zz + 0.55, 0.3), mix(base, BLACK, 0.85), 245)


def shell_front(atlas, m, outline, surround):
    base = rgb(m["colours"]["shell"])
    s = Clear(L.SHELL_REGIONS["front"], L.FACE_BOX, base, 122)
    rim(s, outline, base, 170)
    flat = [(x, z) for x, z in outline if z < 9.0]
    s.stroke([(x, max(z + 6.0, 6.6)) for x, z in flat], 0.35, mix(base, WHITE, 0.35), 170, blur=0.2, strength=0.5)
    speaker(s, m, base)
    for name in ("Y", "X", "AB"):
        clover(s, m, name, base)
    if "disc" not in m:
        legends(s, m, base)
    s.stroke(surround + surround[:1], 2.6, mix(base, BLACK, 0.55), 215, blur=0.5, strength=0.8)
    s.stroke(surround + surround[:1], 1.3, mix(base, BLACK, 0.8), 250)
    length, width, _ = m["pill"]
    for x, z in m["pills"].values():
        s.shape(stadium(x, z, length + 2.4, width + 2.4), mix(base, BLACK, 0.6), 230, blur=0.3)
        s.shape(stadium(x, z, length + 0.9, width + 0.9), mix(base, BLACK, 0.85), 252)
    s.paste(atlas)


def flipped(points):
    return [(-x, z) for x, z in points]


def shell_back(atlas, m, outline):
    """The back from behind: x is the front's, negated."""
    base = rgb(m["colours"]["back"])
    clear = m["colours"]["back"] != m["colours"]["shell"] and "disc" in m
    s = Clear(L.SHELL_REGIONS["back"], L.FACE_BOX, base, 62 if clear else 125)
    line, hides = mix(base, BLACK, 0.55), 190
    rim(s, flipped(outline), mix(base, BLACK, 0.1), 130 if clear else 175)
    x0, x1 = -m["door"][1], -m["door"][0]
    s.stroke([(x0, -1.0), (x0, 26.2), (x1, 26.2), (x1, -1.0)], 0.45, line, hides)
    b0, b1 = -m["bulge"][1], -m["bulge"][0]
    pill = stadium((b0 + b1) / 2, 14.7, b1 - b0, 17.0)
    s.stroke(pill + pill[:1], 1.2, line, 140, blur=0.4, strength=0.8)
    s.letters("RELEASE", (x0 + x1) / 2 - 12.0, 2.4 if not clear else 3.4, 1.7, base)
    c0, c1 = -m["bay"][1], -m["bay"][0]
    s.stroke([(c0, 75.0), (c0, 43.6), (c1, 43.6), (c1, 75.0)], 0.7, line, hides + 20)
    plate = rounded_rect((c0 + c1) / 2 - 15.5, 46.3, (c0 + c1) / 2 + 15.5, 48.9, 0.3)
    s.stroke(plate + plate[:1], 0.25, line, hides)
    s.letters(f"© BANDAI {'2000' if clear else '1998'} MADE IN JAPAN", (c0 + c1) / 2, 47.6, 1.45, base, stretch=1.1)
    for x, z in m["screws"]:
        s.shape(circle(-x, z, 2.9, 32), mix(base, BLACK, 0.45), 200, blur=0.2)
    s.paste(atlas)


# ---- What's inside ----------------------------------------------------------------------------------------------------

def traces(c, rng, box, colour, count):
    """A board's tracks: short runs at 0, 45 and 90 degrees between vias."""
    x0, x1, z0, z1 = box
    for _ in range(count):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        points = [(x, z)]
        for _ in range(rng.integers(2, 5)):
            a, d = math.radians(45.0 * rng.integers(0, 8)), rng.uniform(1.5, 6.0)
            x = min(x1, max(x0, x + d * math.cos(a)))
            z = min(z1, max(z0, z + d * math.sin(a)))
            points.append((x, z))
        c.line(points, colour, 0.22)
        for p in (points[0], points[-1]):
            c.ellipse(*p, 0.42, 0.42, mix(colour, WHITE, 0.5))
            c.ellipse(*p, 0.18, 0.18, mix(colour, BLACK, 0.5))


def tracks(c, box, k):
    """The board beside the screen: a bundle of tracks down it, bending round its test pads."""
    x0, x1, z0, z1 = box
    dark = mix(k["board"], BLACK, 0.4)
    for i in range(6):
        x = x0 + 1.4 + 0.75 * i
        c.line([(x, z1 - 2.0), (x, z0 + 21.0 - 0.9 * i), (x + 3.4, z0 + 17.6 - 0.9 * i), (x + 3.4, z0 + 1.0)], dark, 0.24)
    for x, z, r in ((6.0, 21.0, 1.0), (9.0, 22.0, 1.0), (9.4, 18.6, 1.0), (6.2, 18.0, 0.5), (7.2, 16.8, 0.5),
                    (9.2, 15.4, 0.5), (8.2, 20.4, 0.45), (6.0, 37.6, 0.9), (8.4, 37.6, 0.9)):
        c.ellipse(x0 + x, z0 + z, r, r, mix(k["board"], WHITE, 0.55))
        c.ellipse(x0 + x, z0 + z, r * 0.45, r * 0.45, mix(k["board"], BLACK, 0.5))


def inside_front(atlas, m, outline):
    """The front of what's inside: the board behind the buttons and beside the screen, the battery's place under it. The
    WonderSwan's green plastic is frosted, so it blurs."""
    k = {n: rgb(v) for n, v in m["colours"].items() if v}
    c = Canvas(L.REGIONS["inside"], L.FACE_BOX, k["liner"])
    left, right = min(m["surround"])[0] - 1.0, max(m["surround"])[0] - 3.0
    x_end = m["width"] / 2
    boards = [(-x_end + 8.5, left + 1.0, 14.0, 64.0), (right, x_end - 7.0, 11.5, 51.5)]
    for x0, x1, z0, z1 in boards:
        c.poly(rounded_rect(x0, z0, x1, z1, 1.0), k["board"])
    tracks(c, boards[1], k)
    for x, z in ((-x_end + 13.0, 42.3), (-x_end + 17.0, 41.4), (-x_end + 15.6, 37.8), (-x_end + 15.6, 35.0),
                 (-x_end + 21.6, 38.0), (-x_end + 23.0, 35.8)):
        c.ellipse(x, z, 1.0, 1.0, mix(k["board"], WHITE, 0.45))
        c.ellipse(x, z, 0.45, 0.45, k["dark"])
    # Under the screen: the battery's cradle, its two halves clear and green.
    c.poly(rounded_rect(-x_end + 8.0, 2.0, -4.0, 8.4, 0.6), mix(k["liner"], k["board"], 0.35))
    c.poly(rounded_rect(5.0, 2.4, 12.6, 10.0, 0.4), k["dark"])
    c.poly(rounded_rect(13.4, 1.0, 26.0, 10.4, 0.6), mix(k["liner"], WHITE, 0.42))
    c.poly(rounded_rect(28.0, 1.0, x_end - 10.0, 10.4, 0.6), k["board"])
    for x in (-x_end + 27.0, -14.0, 6.0, 26.8, 39.5):
        c.line([(x, 0.0), (x + 0.6, 9.0)], k["dark"], 0.8)
    # Over it: the light the top edge lets in, and the shield's flap.
    c.poly(rounded_rect(left + 6.0, 69.6, 34.0, 73.6, 0.6), mix(k["liner"], WHITE, 0.12))
    c.poly(rounded_rect(-x_end + 26.5, 64.0, -x_end + 28.3, 74.0, 0.3), k["dark"])
    c.poly(rounded_rect(36.0, 66.0, 37.4, 74.0, 0.3), k["dark"])
    # The speaker's magnet lets the light through; its wires run to the board.
    x, z, r = m["speaker"]
    c.ellipse(x, z, r + 1.6, r + 1.6, k["dark"])
    c.ellipse(x, z, r, r, k["glow"])
    c.poly([(x - r * 0.9, z + 2.0), (x - 1.0, z + r * 0.92), (x + 2.0, z + r * 0.9), (x - r * 0.55, z - r * 0.75)],
           mix(k["glow"], WHITE, 0.22))
    for dx, colour in ((0.0, (150, 40, 70)), (0.9, (20, 20, 30))):
        c.line([(x - 3.2 + dx, z - r - 1.0), (x - 5.0 + dx, z - r - 9.0), (x - 4.6 + dx, z - r - 13.5),
                (x - 3.0 + dx, z - r - 11.0), (x - 2.8 + dx, z - r - 3.0)], mix(colour, k["board"], 0.35), 0.45)
    for dx in (-4.6, -1.2):
        c.poly(rounded_rect(x + dx, 40.4, x + dx + 1.9, 43.4, 0.6), (188, 206, 214))
    # The link port's housing at the right.
    z0, z1 = m["link"]
    c.poly(rounded_rect(x_end - 11.5, z0 - 0.6, x_end - 1.5, z1 + 0.6, 0.6), k["dark"])
    c.poly(rounded_rect(x_end - 10.6, z0 + 0.4, x_end - 1.5, z1 - 0.4, 0.4), mix(k["liner"], WHITE, 0.3))
    for i in range(3):
        zz = z0 + 3.4 + 3.2 * i
        c.line([(x_end - 10.0, zz), (x_end - 1.5, zz)], k["dark"], 0.6)
    if "disc" not in m:
        c.poly(rounded_rect(-x_end + 4.2, 25.0, -x_end + 6.6, 50.0, 0.5), mix(k["liner"], WHITE, 0.4))
    loop = [(px, pz) for px, pz in outline]
    c.line(loop + loop[:1], mix(k["liner"], k["dark"], 0.6), 4.4)
    c.img = c.img.filter(ImageFilter.GaussianBlur((0.15 if "disc" in m else 0.55) * c.sx))
    c.paste(atlas)


def chip(c, x, z, w, h, pins, colour=(30, 31, 34)):
    """A chip from above: its legs on the sides pins names, its body."""
    leg = (176, 182, 184)
    for k in range(int(w / 0.8)):
        for side in (-1, 1):
            if "tb" in pins:
                u = x - w / 2 + 0.6 + k * 0.8
                c.line([(u, z + side * h / 2), (u, z + side * (h / 2 + 0.8))], leg, 0.34)
    for k in range(int(h / 0.8)):
        for side in (-1, 1):
            if "lr" in pins:
                v = z - h / 2 + 0.6 + k * 0.8
                c.line([(x + side * w / 2, v), (x + side * (w / 2 + 0.8), v)], leg, 0.34)
    c.poly(rounded_rect(x - w / 2, z - h / 2, x + w / 2, z + h / 2, 0.25), colour)
    c.ellipse(x - w / 2 + 1.0, z + h / 2 - 1.0, 0.35, 0.35, mix(colour, WHITE, 0.25))


def tint_of(m):
    """What the green shell does to what's behind it; the Color's back is clear."""
    return (lambda colour, t=0.0: colour) if "disc" in m else \
        (lambda colour, t=0.42: mix(colour, rgb(m["colours"]["board"]), t))


def board(atlas, m):
    """The main board's back, from behind."""
    green = (74, 134, 92) if "disc" in m else rgb(m["colours"]["board"])
    tint = tint_of(m)
    c = Canvas(L.REGIONS["board"], L.FACE_BOX, mix(green, BLACK, 0.12))
    rng = np.random.default_rng(11)
    half = m["width"] / 2 - 4.0
    c.poly(rounded_rect(-half, 5.0, half, 72.0, 5.0), green)
    traces(c, rng, (-half + 2, half - 2, 8.0, 70.0), mix(green, WHITE, 0.16), 70 if "disc" in m else 16)
    traces(c, rng, (-half + 2, half - 2, 8.0, 70.0), mix(green, BLACK, 0.3), 50 if "disc" in m else 12)
    silver = tint((196, 200, 200))
    for _ in range(90):
        x, z = rng.uniform(-half + 3, 4.0), rng.uniform(45.0, 70.0)
        w, h = ((1.7, 0.9), (0.9, 1.7))[rng.integers(0, 2)]
        c.poly(rounded_rect(x - w / 2, z - h / 2, x + w / 2, z + h / 2, 0.1), silver)
        c.poly(rounded_rect(x - w * 0.22, z - h * 0.22, x + w * 0.22, z + h * 0.22, 0.05), tint((52, 46, 44)))
    chip(c, -17.0, 63.0, 5.4, 6.4, "tb", tint((36, 37, 40)))
    chip(c, -21.6, 50.0, 3.4, 5.0, "lr", tint((36, 37, 40)))
    chip(c, 0.5, 56.2, 14.0, 14.0, "tblr", tint((38, 39, 42)))
    chip(c, 13.4, 47.2, 4.0, 4.6, "tb", tint((36, 37, 40)))
    c.poly(rounded_rect(-11.2, 55.4, -8.2, 62.2, 0.8), tint((206, 208, 204)))
    c.poly(rounded_rect(-10.5, 56.0, -8.9, 61.6, 0.5), tint((42, 42, 46)))
    # The screen's ribbon, over the top and into its connector.
    ribbon = tint((196, 138, 72))
    c.poly([(10.0, 75.0), (18.0, 75.0), (18.0, 66.0), (21.4, 65.0), (21.4, 53.0), (10.0, 53.0)], ribbon)
    for k in range(12):
        c.line([(11.0 + 0.55 * k, 75.0), (11.0 + 0.55 * k, 62.0 - 0.6 * k), (21.4, 61.0 - 0.6 * k)],
               mix(ribbon, BLACK, 0.22), 0.16)
    c.poly(rounded_rect(21.4, 52.0, 26.6, 66.0, 0.3), tint((208, 210, 206)))
    c.poly(rounded_rect(22.6, 52.8, 25.0, 65.2, 0.2), tint((150, 154, 152)))
    # The cartridge's connector, under the sticker's plate, and the capacitors in the blocks.
    c.poly(rounded_rect(-34.0, 39.6, 34.0, 44.2, 0.4), tint((28, 28, 30)))
    for x, z, r in ((-41.0, 30.0, 3.4), (-49.0, 20.0, 2.8), (41.0, 49.0, 3.4), (-46.0, 62.0, 5.0)):
        c.ellipse(x, z, r, r, tint((60, 62, 66)))
        c.ellipse(x, z, r * 0.8, r * 0.8, silver if r < 5 else tint((40, 40, 44)))
    c.paste(atlas)


# ---- The screen's surround --------------------------------------------------------------------------------------------

def slanted(c, m, s, name, colour, size):
    """SOUND, START and POWER: along a line falling to the button at 43 degrees."""
    x, z = m["pills"][name]
    length, _, _ = m["pill"]
    top = m["window"][2] - (0.6 if "disc" not in m else 2.4)
    x1, z1 = x - length / 2 + 0.4, 13.1 if "disc" not in m else 13.9
    x0 = x1 - (top - z1) / math.tan(math.radians(43.0))
    c.line([(x0, top), (x1, z1)], colour, 0.16)
    c.text(s, "arial.ttf", size, (x0 + x1) / 2 + 0.95, (top + z1) / 2 + 0.7, colour, turn=-43.0)


def surround(atlas, m, outline):
    k = m["colours"]
    base, ink = rgb(k["surround"]), rgb(k["ink"])
    c = Canvas(L.REGIONS["surround"], L.SURROUND_BOX, base)
    if "disc" not in m:                                     # silver paint: a fine metal grain, a little light at the top
        grain = np.random.default_rng(3).normal(0.0, 13.0, (L.REGIONS["surround"][3] * 2, L.REGIONS["surround"][2] * 2))
        grain = np.asarray(Image.fromarray(grain.astype("float32")).resize(c.img.size, Image.BILINEAR))
        fall = np.linspace(7.0, -9.0, c.img.height)[:, None]
        a = np.asarray(c.img).astype("float32")
        a[..., :3] += (grain + fall)[..., None]
        c.img = Image.fromarray(a.clip(0, 255).astype("uint8"))
        c.draw = ImageDraw.Draw(c.img)
    loop = outline + outline[:1]
    soft(c, lambda d: d.line([c.p(*p) for p in loop], fill=255, width=round(1.2 * c.sx)), mix(base, BLACK, 0.45), 0.7, 0.2)
    soft(c, lambda d: d.line([c.p(*p) for p in loop], fill=255, width=round(0.35 * c.sx)), mix(base, BLACK, 0.7), 0.9, 0.05)
    if "frame" in m:
        c.poly(L.smooth_loop(m["frame"], 4), rgb(k["frame"]))
    x0, x1, z0, z1 = m["window"]
    c.poly(rounded_rect(x0, z0, x1, z1, 0.3), (16, 16, 20))
    stamp(c, logo("name"), *m["logo"], ink)
    if "logo_color" in m:
        stamp(c, logo("color"), *m["logo_color"], rgb(k["colour_ink"]))
    legend = 2.0 if "disc" not in m else 1.9
    for s in m["pills"]:
        slanted(c, m, s.upper(), s, rgb(k["colour_ink"]) if s == "power" else ink, legend)
    c.paste(atlas)


# ---- The buttons, the sticker and the cartridge -----------------------------------------------------------------------

def tops(atlas, m):
    """Each button's top, square on, its middle at its leaf's. The Color's are clear caps over a pale blue inlay, their
    letters turned a little, so that they read either way up."""
    k = m["colours"]
    base = rgb(k["leaf"])
    half = L.TOP / 2 / 6.6
    for name in L.LEAVES:
        x, z = L.leaf_middle(m, name)
        c = Canvas(L.top_region(name), (x - half, x + half, z - half, z + half), base)
        if "disc" in m:
            inlay = L.leaf(m, name, -1.05)
            soft(c, lambda d: d.polygon([c.p(*p) for p in L.leaf(m, name, -0.55)], fill=255), mix(base, BLACK, 0.35), 0.8, 0.12)
            c.poly(inlay, rgb(k["inlay"]))
            alone = len(name) == 1
            c.text(name, "arialbd.ttf", 3.3 if alone else 2.9, x + (0.0 if alone else 0.1), z, (112, 122, 130),
                   turn=0.0 if alone else -45.0)
        else:
            soft(c, lambda d: d.polygon([c.p(*p) for p in L.leaf(m, name, -1.6)], fill=255), mix(base, WHITE, 0.35), 0.6, 0.8)
        x_, y_, w, h = c.rect
        atlas.paste(c.img.convert("RGB").resize((w, h), Image.LANCZOS), (x_, y_))


def sticker(atlas, m):
    x0, x1, z0, z1 = m["sticker"]
    w, h = x1 - x0, z1 - z0
    paper = (214, 217, 222) if "disc" not in m else (232, 232, 230)
    ink = (30, 30, 34)
    c = Canvas(L.REGIONS["sticker"], (0.0, w, 0.0, h), paper)
    c.poly(rounded_rect(2.6, 2.2, 10.0, 9.4, 0.8), ink)
    c.text("BAN", "ariblk.ttf", 3.6, 6.3, 7.4, paper)
    c.text("DAI", "ariblk.ttf", 3.6, 6.3, 4.4, paper)
    year, model = ("1998", "SW-001") if "disc" not in m else ("2000", "WSC-001")
    for k, s in enumerate((f"©BANDAI {year}", "BATTERY:LR6(AA)×1", "RATING:DC1.5V 0.3W")):
        c.text(s, "arial.ttf", 1.75, 11.4, 9.9 - 1.95 * k, ink, anchor="lm")
    for k, s in enumerate((f"MODEL No.{model}", "Pat.Issued and pend.  MADE IN JAPAN")):
        c.text(s, "arial.ttf", 1.75, 36.4, 9.9 - 1.95 * k, ink, anchor="lm")
    c.text("S/N: 0000000001", "arial.ttf", 2.9, 41.0, 4.4, ink, anchor="lm", stretch=1.1)
    c.paste(atlas)


def cart_box():
    c = L.CART
    return (-c["width"] / 2, c["width"] / 2, 0.0, c["height"])


def picture(game):
    """The label's picture: the made-up game's own screen, the sky over it left out."""
    img = game.keyart
    return img.crop((0, round(img.height * 0.14), img.width, img.height))


def cart_label(atlas, m, game):
    """The label side: the smoky shell, WonderSwan sunk in its finger grip, the label, the contacts under it."""
    base = rgb(m["colours"]["cart"])
    c = Canvas(L.REGIONS["label"], cart_box(), base)
    w, h, foot = L.CART["width"] / 2, L.CART["height"], L.CART["foot"] / 2
    split = h - L.CART["body"]
    c.poly([(-foot, 0.0), (foot, 0.0), (foot, split), (-foot, split)], mix(base, BLACK, 0.5))
    c.poly([(-foot + 1.0, 1.0), (foot - 1.0, 1.0), (foot - 1.0, split), (-foot + 1.0, split)], (66, 140, 116))
    c.poly([(-foot + 1.0, split - 1.4), (foot - 1.0, split - 1.4), (foot - 1.0, split), (-foot + 1.0, split)], (206, 214, 204))
    pitch = 2 * (foot - 1.6) / 48
    for k in range(48):
        x = -foot + 1.6 + pitch * (k + 0.5)
        c.poly([(x - pitch * 0.36, 1.3), (x + pitch * 0.36, 1.3), (x + pitch * 0.36, 8.0), (x - pitch * 0.36, 8.0)], (214, 170, 70))
    c.line([(-w, split), (w, split)], mix(base, BLACK, 0.6), 0.5)
    grip = rounded_rect(-14.6, h - 4.4, 14.6, h - 1.0, 1.6)
    c.poly(grip, mix(base, BLACK, 0.4))
    stamp(c, logo("name"), -11.8, 11.8, h - 3.9, h - 1.6, mix(base, WHITE, 0.16))
    x0, x1, z0, z1 = L.CART["label"]
    colour = "disc" in m
    c.poly(rounded_rect(x0, z0, x1, z1, 1.0), (246, 246, 244))
    # The picture at the right, fading into the white; the swan at the left; the game's logo over both.
    (px0, py0), (px1, py1) = c.p(x0 + 17.0, z1), c.p(x1, z0)
    size = (round(px1 - px0), round(py1 - py0))
    art = picture(game)
    k = max(size[0] / art.width, size[1] / art.height)
    art = art.resize((round(art.width * k), round(art.height * k)), Image.LANCZOS)
    top = round((art.height - size[1]) * (0.02 if colour else 0.05))
    art = art.crop((0, top, size[0], top + size[1])).convert("RGBA")
    fade = np.clip(np.linspace(0.0, 3.2, size[0]), 0.0, 1.0) * 255
    mask = Image.fromarray(np.repeat(fade[None, :].astype("uint8"), size[1], 0))
    corners = Image.new("L", size, 0)
    ImageDraw.Draw(corners).rounded_rectangle([-40, 0, size[0] - 1, size[1] - 1], round(1.0 * c.sx), fill=255)
    c.img.paste(art, (round(px0), round(py0)), ImageChops.multiply(mask, corners))
    stamp(c, logo("swan"), x0 + 4.0, x0 + 11.0, z1 - 8.6, z1 - 2.6, (222, 32, 44))
    stamp(c, logo("name"), x0 + 2.4, x0 + 12.6, z1 - 10.4, z1 - 9.5, (24, 24, 28))
    if colour:
        stamp(c, logo("color"), x0 + 4.4, x0 + 10.8, z1 - 12.6, z1 - 10.9, rgb(m["colours"]["colour_ink"]))
    mark = game.logo.crop(game.logo.getbbox())
    width = 30.0
    height = min(10.0, width * mark.height / mark.width)
    width = height * mark.width / mark.height
    (a, b), (a1, b1) = c.p(x0 + 2.6, z0 + 2.0 + height), c.p(x0 + 2.6 + width, z0 + 2.0)
    layer = c.layer()
    layer.alpha_composite(mark.resize((round(a1 - a), round(b1 - b)), Image.LANCZOS), (round(a), round(b)))
    c.over(layer)
    c.text("SWJ-ZPXC01" if colour else "SWJ-ARW001", "arialbd.ttf", 1.5, x1 - 1.6, z1 - 1.6, WHITE,
           anchor="rm")
    c.text("MADE IN JAPAN", "arialbd.ttf", 1.3, x1 - 1.6, z0 + 1.3, WHITE, anchor="rm")
    c.paste(atlas)


def cart_plain(atlas, m):
    """The other side, towards the console: the shell, its two screws, the moulded line."""
    base = rgb(m["colours"]["cart"])
    c = Canvas(L.REGIONS["plain"], cart_box(), mix(base, WHITE, 0.05))
    w, h = L.CART["width"] / 2, L.CART["height"]
    c.poly(rounded_rect(-w + 3.0, 11.6, w - 3.0, h - 3.0, 1.0), mix(base, (40, 90, 70), 0.25))
    for x in (-w + 5.2, w - 5.2):
        c.ellipse(x, 14.6, 2.2, 2.2, mix(base, BLACK, 0.5))
        c.ellipse(x, 14.6, 1.5, 1.5, (150, 152, 156))
        c.line([(x - 1.0, 14.6), (x + 1.0, 14.6)], (60, 60, 64), 0.35)
        c.line([(x, 13.6), (x, 15.6)], (60, 60, 64), 0.35)
    c.text("© BANDAI 1998 MADE IN JAPAN", "arialbd.ttf", 1.5, 0.0, h - 11.0, mix(base, WHITE, 0.22))
    c.line([(-w, h - L.CART["body"]), (w, h - L.CART["body"])], mix(base, BLACK, 0.5), 0.5)
    c.paste(atlas)


def swatches(atlas, m):
    extra = dict(black="#0A0A0C", metal="#A9ADB2", gold="#D0A046", white="#D9DCDC", power="#F4553C")
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 12, y - 12, x + 11, y + 11], fill=rgb(m["colours"].get(name) or extra[name]))


# ---- The screen's window ----------------------------------------------------------------------------------------------

def window(m, picture_=None, lit=0.0):
    """The window as the video has it: the screen (a 224 x 144 picture, or None) lit by lit (0 to 1), its border, the
    WonderSwan's icon strip, and the shade its edge throws on the glass."""
    w, h = L.video_size(m)
    mono = "disc" not in m
    off = (146, 156, 148) if mono else (40, 38, 54)
    img = Image.new("RGB", (w, h), off)
    sx, sy = L.screen_at(m)
    if picture_ is not None and lit > 0.0:
        big = picture_.convert("RGB").resize((L.SCREEN_PX[0] * L.SCALE, L.SCREEN_PX[1] * L.SCALE), Image.NEAREST)
        img.paste(Image.blend(Image.new("RGB", big.size, off), big, lit), (sx, sy))
        if mono:                                            # the strip's icons: the sound, the battery, which way up
            d = ImageDraw.Draw(img)
            y = sy + L.SCREEN_PX[1] * L.SCALE + 5
            ink = mix(off, (30, 38, 36), lit)
            d.ellipse([sx + 4, y, sx + 9, y + 7], fill=ink)
            d.rectangle([w - 40, y + 1, w - 26, y + 7], outline=ink, width=1)
            d.rectangle([w - 38, y + 3, w - 32, y + 5], fill=ink)
    edge = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(edge)
    d.rectangle([0, 0, w, 7], fill=190)
    d.rectangle([0, 0, 5, h], fill=150)
    d.rectangle([w - 2, 0, w, h], fill=90)
    edge = edge.filter(ImageFilter.GaussianBlur(2.2))
    return Image.composite(Image.new("RGB", (w, h), (24, 28, 30) if mono else (6, 5, 12)), img, edge)


def main():
    from screens_print import made_up
    folder, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    for kind, m in L.MODELS.items():
        outline, edge = L.smooth_loop(m["outline"], 4), L.smooth_loop(m["surround"], 4)
        shell = Image.new("RGBA", (L.SHELL, L.SHELL), rgb(m["colours"]["shell"]) + (150,))
        shell_front(shell, m, outline, edge)
        shell_back(shell, m, outline)
        shell.save(os.path.join(out, f"{kind}_shell.png"), optimize=True)
        atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), rgb(m["colours"]["board"]))
        game = made_up(m["game"][1], "arcade", folder)
        surround(atlas, m, edge)
        inside_front(atlas, m, outline)
        board(atlas, m)
        cart_label(atlas, m, game)
        cart_plain(atlas, m)
        sticker(atlas, m)
        tops(atlas, m)
        swatches(atlas, m)
        atlas.save(os.path.join(out, f"{kind}_print.png"), optimize=True)
        window(m).save(os.path.join(out, f"{kind}_screen.png"), optimize=True)
        print(kind, "done")


if __name__ == "__main__":
    main()
