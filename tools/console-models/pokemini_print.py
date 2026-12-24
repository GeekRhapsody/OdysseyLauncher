"""The Pokémon mini's printing, for the console theme's model (pokemini.py). pokemini_layout.py has the measurements and
where each part is in the textures.

Writes three images into a folder:
- pokemini_shell.png: the clear front half, its colour and how much it hides (alpha): denser at its edges, where it is
  seen through more of itself, and in the rings and wells moulded in it round the lens, the D-pad and the buttons.
- pokemini_print.png: everything solid: what shows through the plastic (`inside`: the grey rubber sheet under the
  buttons, the white board at the lower right, the screw posts), the black lens, the back's print and its rating label,
  the buttons' tops, the cartridge's two sides and swatches.
- pokemini_screen.png: the lens's window with the LCD switched off, the `video` material's own texture.

Pokémon mini is its real logo (pokemini_logo.svg) and Nintendo's name nintendo_logo.svg (Wikimedia Commons, public
domain as text logos). The cartridge is a made-up game, Odyssey: its label's rocket is paintings.py's `pokemini_label`.
Run it with the system Python (Pillow, numpy, ImageMagick for the SVGs):

    python tools/console-models/pokemini_print.py artifacts/pokemini
"""

import io
import math
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pokemini_layout as L  # noqa: E402
from gba_print import Canvas, circle, mix, rgb, rounded_rect, stadium  # noqa: E402
from n64_print import coverage  # noqa: E402
from wonderswan_print import Clear, soft, stamp  # noqa: E402

PAINTINGS = os.path.join(HERE, "..", "..", "artifacts", "console-paintings")
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
C = {name: rgb(value) for name, value in L.COLOURS.items()}
NAME_SPLIT = 0.66                 # how far along the logo Pokémon ends and mini starts


# ---- The logos --------------------------------------------------------------------------------------------------------

@lru_cache
def pokemon_mini():
    """The logo's letters as two masks the same size, Pokémon's and mini's, cropped to both."""
    png = subprocess.run(["magick", "-density", "900", os.path.join(HERE, "pokemini_logo.svg"), "png:-"], check=True,
                         capture_output=True).stdout
    ink = Image.open(io.BytesIO(png)).convert("RGB").getchannel("R")
    ink = ink.crop((8, 8, ink.width - 8, ink.height - 8))     # its black box's edge fades to the page
    ink = ink.crop(ink.point(lambda v: 255 if v > 40 else 0).getbbox())
    split = round(ink.width * NAME_SPLIT)
    first, second = ink.copy(), ink.copy()
    first.paste(0, (split, 0, ink.width, ink.height))
    second.paste(0, (0, 0, split, ink.height))
    return first, second


def name(c, box, first, second):
    """Pokémon mini across a box (x0, x1, z0, z1), in its two colours."""
    for mask, colour in zip(pokemon_mini(), (first, second)):
        stamp(c, mask, *box, colour)


# ---- The clear front half -----------------------------------------------------------------------------------------------

def oval_ring(grow, n=96):
    (x, z), (rx, rz) = L.OVAL["at"], L.OVAL["r"]
    return [(x + (rx + grow) * math.cos(2 * math.pi * k / n), z + (rz + grow) * math.sin(2 * math.pi * k / n))
            for k in range(n)]


def moulded_line(s, points, width, base, closed=True):
    """A ridge or a wall moulded in the plastic: a dark line with a lit one beside it, up and to the left."""
    loop = points + points[:1] if closed else points
    s.stroke(loop, width, mix(base, BLACK, 0.34), 150, blur=0.12, strength=0.8)
    s.stroke([(x - 0.28, z + 0.28) for x, z in loop], width * 0.6, mix(base, WHITE, 0.75), 160, blur=0.08, strength=0.8)


def button_well(s, key, base):
    """The well round A or B, with its three lugs."""
    x, z = L.BUTTONS[key]
    for degrees in L.TABS[key]:
        a = math.radians(degrees)
        lug = stadium(x + 4.6 * math.cos(a), z + 4.6 * math.sin(a), 4.4, 3.4, degrees)
        moulded_line(s, lug, 0.32, base)
    s.shape(circle(x, z, L.BUTTONS["well"]), mix(base, WHITE, 0.2), 95)
    moulded_line(s, circle(x, z, L.BUTTONS["well"]), 0.32, base)
    s.shape(circle(x - 0.2, z - 0.3, L.BUTTONS["r"] + 0.55), mix(base, BLACK, 0.6), 200, blur=0.35)


def legend(s, word, x, z, size, base):
    """A word moulded in the plastic, no other colour than its own shade."""
    for d, tone, hides in ((0.11, mix(base, BLACK, 0.45), 190), (-0.07, mix(base, WHITE, 0.6), 170)):
        s.colour.text(word, "arial.ttf", size, x + d, z - d, tone, stretch=1.12)
        s.hides.text(word, "arial.ttf", size, x + d, z - d, (hides,) * 3, stretch=1.12)


def shell(atlas, outline):
    base = C["clear"]
    s = Clear(L.SHELL_REGIONS["front"], L.FACE_BOX, base, 82)
    loop = outline + outline[:1]
    s.stroke(loop, 7.0, mix(base, C["blue"], 0.16), 132, blur=1.2, strength=0.85)
    s.stroke(loop, 1.6, mix(base, WHITE, 0.5), 175, blur=0.35, strength=0.8)
    inner = [(x * 0.915, 37.0 + (z - 37.0) * 0.935) for x, z in outline]
    moulded_line(s, inner, 0.3, base)
    # The groove round the lens, its two walls catching the light.
    s.stroke(oval_ring(0.95) + oval_ring(0.95)[:1], 1.9, mix(base, BLACK, 0.26), 150, blur=0.25)
    moulded_line(s, oval_ring(L.OVAL["ring"]), 0.34, base)
    s.stroke(oval_ring(0.35) + oval_ring(0.35)[:1], 0.6, mix(base, BLACK, 0.7), 225, blur=0.1)
    (dx, dz) = L.DPAD["at"]
    moulded_line(s, circle(dx, dz, L.DPAD["well"], 72), 0.35, base)
    for key in "ab":
        button_well(s, key, base)
    for spec in (L.POWER, L.RESET):
        x, z = spec["at"]
        s.shape(circle(x, z, spec["ring"]), mix(base, WHITE, 0.3), 120)
        moulded_line(s, circle(x, z, spec["ring"]), 0.34, base)
        hole = spec.get("hole", spec["r"] + 0.55)
        s.shape(circle(x, z, hole), mix(base, BLACK, 0.5), 200, blur=0.15)
    s.shape(circle(*L.RESET["at"], L.RESET["r"]), mix(base, BLACK, 0.82), 245)
    legend(s, "POWER", 0.0, 27.9, 1.75, base)
    legend(s, "RESET", 0.0, 18.9, 1.6, base)
    s.paste(atlas)


# ---- What shows through it ----------------------------------------------------------------------------------------------

def inside(atlas, outline):
    """The front of what's inside, a little out of focus, as the plastic is slightly frosted."""
    c = Canvas(L.REGIONS["inside"], L.FACE_BOX, mix(C["rubber"], WHITE, 0.32))
    dark, pale = mix(C["rubber"], BLACK, 0.5), mix(C["rubber"], WHITE, 0.62)
    # The rubber sheet under the buttons, the pale frame at the top and the sides, the LCD's black ends.
    c.poly([(-24.5, 31.5), (24.0, 31.5), (24.4, 17.0), (12.0, 13.6), (3.0, 11.4), (-19.0, 11.4), (-24.8, 17.0)], C["rubber"])
    c.poly(rounded_rect(-24.0, 62.0, 23.0, 72.0, 2.0), pale)
    c.poly(rounded_rect(-10.0, 68.0, 10.0, 71.6, 0.6), (34, 32, 44))
    for x in (-22.8, 20.2):
        c.poly(rounded_rect(x, 38.5, x + 2.8, 60.0, 0.5), dark)
        for z in (41.0, 47.4, 53.8):
            c.poly(rounded_rect(x - 0.6, z, x + 3.4, z + 3.0, 0.4), pale)
    for x, z, w in ((-14.6, 65.6, 3.0), (-6.4, 66.0, 2.2), (6.0, 66.0, 2.2), (14.0, 65.0, 3.6)):
        c.poly(rounded_rect(x - w / 2, z - 1.4, x + w / 2, z + 1.4, 0.3), dark)
    c.poly(rounded_rect(-24.6, 39.0, -20.6, 43.6, 1.8), mix(pale, WHITE, 0.4))
    c.poly(rounded_rect(21.8, 38.0, 26.0, 46.0, 0.4), mix(C["blue"], pale, 0.35))
    # The board's end at the lower right: white, its parts, its solder.
    c.poly([(6.4, 12.4), (13.0, 14.6), (14.8, 19.6), (24.6, 18.8), (25.0, 11.4), (18.4, 5.4), (12.0, 7.6)], C["board"])
    for x, z, w, h in ((15.8, 15.6, 2.0, 3.4), (19.0, 16.6, 1.6, 2.6), (22.6, 13.4, 1.6, 2.0)):
        c.poly(rounded_rect(x - w / 2, z - h / 2, x + w / 2, z + h / 2, 0.2), mix(C["green"], BLACK, 0.35))
    for x, z in ((8.9, 11.0), (15.2, 11.0)):
        c.ellipse(x, z, 0.75, 0.75, mix(C["green"], BLACK, 0.4))
    for x, z in ((9.6, 8.6), (14.8, 8.4)):
        c.ellipse(x, z, 1.5, 1.1, (150, 142, 134))
        c.ellipse(x - 0.3, z + 0.3, 0.6, 0.4, (232, 224, 206))
    c.poly(rounded_rect(20.6, 15.6, 23.6, 17.2, 0.7), (206, 178, 132))
    c.poly([(20.4, 10.0), (26.6, 10.0), (26.0, 4.0), (23.0, 2.6), (20.4, 3.4)], mix(C["blue"], pale, 0.25))
    c.line([(-19.0, 11.6), (-7.4, 10.0)], dark, 0.7)
    c.line([(-7.4, 10.1), (7.6, 8.2)], dark, 0.7)
    for x, z, r in L.POSTS:
        c.ellipse(x, z, r + 0.5, r + 0.5, mix(pale, WHITE, 0.2))
        c.ellipse(x, z, r - 0.7, r - 0.7, mix(pale, dark, 0.35))
        c.ellipse(x, z, 0.8, 0.8, (112, 112, 122))
        c.ellipse(x - 0.25, z + 0.25, 0.35, 0.35, WHITE)
    c.line(outline + outline[:1], mix(C["blue"], pale, 0.45), 4.4)
    c.img = c.img.filter(ImageFilter.GaussianBlur(0.22 * c.sx))
    c.paste(atlas)


# ---- The lens and the screen --------------------------------------------------------------------------------------------

def lens(atlas):
    c = Canvas(L.REGIONS["oval"], L.OVAL_BOX, C["lens"])
    x0, x1, z0, z1 = L.BADGE
    line = 0.42
    stamp(c, coverage("nintendo_logo.svg", "G", 600), x0, x1, z0, z1, (236, 238, 242))
    edge = L.window_outline(line * 0.35)
    c.line(edge + edge[:2], (70, 74, 78), 0.18)
    name(c, L.NAME, (240, 242, 246), (222, 204, 44))
    c.paste(atlas)


def window(picture=None):
    """The window as the video has it: the LCD's picture (an RGB image of VIDEO's size) or, for none, switched off; the
    lens's edge shades it, most at the top."""
    w, h = L.VIDEO
    img = picture if picture is not None else Image.new("RGB", (w, h), C["lcd"])
    edge = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(edge)
    d.rectangle([0, 0, w, 9], fill=130)
    d.rectangle([0, 0, 11, h], fill=110)
    d.rectangle([w - 6, 0, w, h], fill=60)
    edge = edge.filter(ImageFilter.GaussianBlur(7))
    return Image.composite(Image.new("RGB", (w, h), (46, 56, 52)), img, edge)


# ---- The back -----------------------------------------------------------------------------------------------------------

def flipped(points):
    return [(-x, z) for x, z in points]


def groove(c, points, base, width=0.5):
    """A gap between two pieces of plastic: dark, its lower lip lit."""
    c.line([(x + 0.18, z - 0.24) for x, z in points], mix(base, WHITE, 0.32), width * 0.7)
    c.line(points, mix(base, BLACK, 0.62), width)


def door():
    """The battery door's outline with its tab round the screw, from behind."""
    x0, x1, z0, z1 = L.DOOR["box"]
    x0, x1 = -x1, -x0
    (cx, cz), r = L.DOOR["tab"][:2], L.DOOR["tab"][2]
    corner = lambda x, z, a0, a1, q=1.8: [(x + q * math.cos(math.radians(a)), z + q * math.sin(math.radians(a)))  # noqa: E731
                                          for a in np.linspace(a0, a1, 7)]
    tab = [(cx + r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a))) for a in np.linspace(195, 345, 24)]
    foot = [(cx - r - 1.6, z0), (cx - r - 0.5, z0 - 0.4)] + tab + [(cx + r + 0.5, z0 - 0.4), (cx + r + 1.6, z0)]
    points = corner(x0 + 1.8, z0 + 1.8, 180, 270) + foot + corner(x1 - 1.8, z0 + 1.8, -90, 0)
    points += corner(x1 - 1.8, z1 - 1.8, 0, 90) + corner(x0 + 1.8, z1 - 1.8, 90, 180)
    return points + points[:1]


def back(atlas):
    """The blue back from behind: the door's gap, the label's frame, UNLOCK, the shade in the thumb's hollow."""
    base = C["blue"]
    c = Canvas(L.REGIONS["back"], L.FACE_BOX, base)
    groove(c, door(), base)
    x0, x1, z0, z1 = L.PLATE
    frame = rounded_rect(-x1 - 0.6, z0 - 0.6, -x0 + 0.6, z1 + 0.6, 0.8)
    groove(c, frame + frame[:1], base, 0.35)
    x, z = L.SCREW["at"]
    c.ellipse(-x, z, L.SCREW["r"] + 0.75, L.SCREW["r"] + 0.75, mix(base, BLACK, 0.7))
    lx, lz = L.LATCH["at"]
    for d, tone in ((0.12, mix(base, BLACK, 0.5)), (-0.08, mix(base, WHITE, 0.25)), (0.0, mix(base, BLACK, 0.16))):
        c.text("UNLOCK", "arial.ttf", 1.9, -lx + 0.4 + d, lz - 4.3 - d, tone, stretch=1.1)
    for sx, sz in L.SPEAKER:
        c.ellipse(-sx, sz, 0.55, 0.55, (6, 8, 16))
    c.paste(atlas)


def rating(atlas):
    """The rating label, as printed on the first ones, from behind; its serial number's box left out."""
    x0, x1, z0, z1 = L.PLATE
    w, h = x1 - x0, z1 - z0
    c = Canvas(L.REGIONS["plate"], (0.0, w, 0.0, h), (62, 64, 72))
    ink = (222, 225, 230)
    name(c, (1.1, 16.4, h - 3.3, h - 1.2), ink, ink)
    c.text("MODEL NO.", "arialbd.ttf", 1.3, 18.6, h - 2.5, ink, anchor="lm")
    c.text("MIN-001", "arialbd.ttf", 1.95, 25.7, h - 2.4, ink, anchor="lm")
    c.line([(1.1, h - 4.0), (w - 1.1, h - 4.0)], ink, 0.16)
    for k, line in enumerate(("©2001 Nintendo PAT. PEND.", "RATING: 1.5V        0.03W", "BATTERY: LR03/R03(AAA)", "MADE IN CHINA")):
        c.text(line, "arialbd.ttf", 1.42, 1.2, h - 5.6 - 1.95 * k, ink, anchor="lm")
    c.line([(10.4, h - 7.35), (12.1, h - 7.35)], ink, 0.16)
    for k in range(3):
        c.line([(10.4 + 0.65 * k, h - 7.8), (10.8 + 0.65 * k, h - 7.8)], ink, 0.16)
    c.text("L-MIN-JPN", "arialbd.ttf", 1.1, 1.2, 1.2, ink, anchor="lm")
    c.paste(atlas)


# ---- The buttons --------------------------------------------------------------------------------------------------------

def sunk(c, points, base):
    """A shape pressed into a button's top."""
    c.poly([(x - 0.12, z + 0.14) for x, z in points], mix(base, BLACK, 0.5))
    c.poly([(x + 0.12, z - 0.14) for x, z in points], mix(base, WHITE, 0.22))
    c.poly(points, mix(base, BLACK, 0.17))


def tops(atlas):
    base = C["key"]
    half = L.DPAD["size"] / 2
    c = Canvas(L.REGIONS["dpad"], (-half, half, -half, half), base)
    for a in range(0, 360, 90):
        t = math.radians(a)
        turn = lambda u, v: (u * math.cos(t) - v * math.sin(t), u * math.sin(t) + v * math.cos(t))  # noqa: E731
        sunk(c, [turn(5.75, 0.0), turn(3.9, 1.1), turn(3.9, -1.1)], base)
    sunk(c, circle(0.0, 0.0, 1.75), base)
    c.paste(atlas)
    r = L.BUTTONS["r"]
    for key in "ab":
        c = Canvas(L.REGIONS[key], (-r, r, -r, r), base)
        letter(c, key.upper(), 3.7, 0.0, 0.0, base)
        c.paste(atlas)
    w, h = (d / 10 for d in L.REGIONS["c"][2:])
    c = Canvas(L.REGIONS["c"], (0.0, w, 0.0, h), base)      # C's face: 10 pixels a mm, y across, z up from its point
    foot = L.C["rows"][-1][0]
    letter(c, "C", 2.9, 7.6, L.C["letter"] - foot, base)
    for z in L.C["dots"]:
        for y in (6.6, 8.8):
            c.ellipse(y + 0.1, z - foot - 0.1, 0.4, 0.4, mix(base, BLACK, 0.4))
            c.ellipse(y, z - foot, 0.33, 0.33, mix(base, WHITE, 0.25))
    c.paste(atlas)


def letter(c, s, size, x, z, base):
    """A letter pressed into the plastic in its thin outline."""
    for d, tone in ((-0.09, mix(base, BLACK, 0.5)), (0.1, mix(base, WHITE, 0.2)), (0.0, mix(base, BLACK, 0.24))):
        c.text(s, "arial.ttf", size, x + d, z - d, tone)


def screw(atlas):
    r = L.SCREW["r"]
    c = Canvas(L.REGIONS["screw"], (-r, r, -r, r), (150, 152, 156))
    soft(c, lambda d: d.ellipse([*c.p(-r * 0.9, r * 0.9), *c.p(r * 0.5, -r * 0.4)], fill=255), (206, 208, 212), 0.8, 0.8)
    a = math.radians(-40.0)
    bar = lambda k, g: [(k * math.cos(a) + g * math.sin(a) * s, k * math.sin(a) - g * math.cos(a) * s)  # noqa: E731
                        for k, s in ((-r, 1), (r, 1), (r, -1), (-r, -1))]
    c.poly(bar(r, 0.62), (54, 54, 58))
    c.poly([(x + 0.2, z - 0.35) for x, z in bar(r, 0.16)], (226, 228, 232))
    c.paste(atlas)


# ---- The cartridge ------------------------------------------------------------------------------------------------------

def cart_box():
    w = L.CART["width"]
    return (-w / 2, w / 2, 0.0, L.CART["height"])


def cart_foot(x):
    """The cartridge's bowed foot: how high its lower edge is at x."""
    return L.CART["foot"] * (2 * x / L.CART["body"]) ** 2


def cart_side(rect):
    """A side of the cartridge: smoky clear plastic with the green board and its chip showing in its cap."""
    c = Canvas(rect, cart_box(), mix(C["cap"], (120, 126, 134), 0.45))
    w, h, cap = L.CART["width"] / 2, L.CART["height"], L.CART["cap"]
    c.poly([(-w, h - cap), (w, h - cap), (w, h), (-w, h)], C["cap"])
    c.poly(rounded_rect(-w + 1.6, h - cap + 0.4, w - 1.8, h - 3.0, 1.2), (86, 168, 146))
    c.poly(rounded_rect(-10.5, h - cap + 0.4, 9.6, h - 4.2, 0.4), (52, 84, 88))
    c.line([(-w, h - 2.3), (w, h - 2.3)], mix(C["cap"], WHITE, 0.6), 0.6)
    c.line([(-w, h - cap), (w, h - cap)], (84, 92, 96), 0.4)
    return c


def label(atlas):
    """The label side: the yellow label, its foot bowed as the cartridge's is, over the clear plastic and its arrow."""
    c = cart_side(L.REGIONS["label"])
    width, z0, z1 = L.CART["label"]
    half = width / 2
    bow = [(x, z0 + 4.0 * (x / half) ** 2) for x in np.linspace(-half, half, 25)]
    shape = bow + [(half, z1 - 0.8), (half - 0.8, z1), (-half + 0.8, z1), (-half, z1 - 0.8)]
    c.poly([(x, z - 0.5) for x, z in shape], (150, 154, 162))
    art = Image.open(os.path.join(PAINTINGS, "pokemini_label.png")).convert("RGBA")
    (px0, py0), (px1, py1) = c.p(-half, z1), c.p(half, z0)
    size = (round(px1 - px0), round(py1 - py0))
    k = max(size[0] / art.width, size[1] / art.height)
    art = art.resize((round(art.width * k), round(art.height * k)), Image.LANCZOS)
    top = (art.height - size[1]) // 2
    art = art.crop((art.width - size[0], top, art.width, top + size[1]))
    mask = Image.new("L", c.img.size, 0)
    ImageDraw.Draw(mask).polygon([c.p(*p) for p in shape], fill=255)
    layer = c.layer()
    layer.paste(art, (round(px0), round(py0)))
    c.img.paste(layer, (0, 0), mask)
    c.draw = ImageDraw.Draw(c.img)
    for grow, first in ((0.16, WHITE), (0.0, (28, 26, 30))):
        for dx, dz in ((-grow, 0), (grow, 0), (0, grow), (0, -grow)):
            name(c, (-half + 2.0 + dx, half - 10.2 + dx, z1 - 4.4 + dz, z1 - 2.4 + dz), first, first)
    for grow, colour in ((0.55, (184, 26, 38)), (0.24, WHITE), (0.0, (28, 84, 190))):
        for a in range(0, 360, 30):
            x, z = grow * math.cos(math.radians(a)), grow * math.sin(math.radians(a))
            c.text("ODYSSEY", "ariblk.ttf", 3.35, -4.9 + x, z0 + 7.6 + z, colour)
    c.poly([(-1.8, 3.0), (1.8, 3.0), (0.0, 1.4)], (96, 102, 110))
    c.paste(atlas)


def plain(atlas):
    c = cart_side(L.REGIONS["plain"])
    c.poly(rounded_rect(-13.0, 3.6, 13.0, 9.0, 0.3), (92, 150, 134))
    for k in range(16):
        x = -12.0 + 1.6 * k
        c.poly([(x - 0.5, 4.0), (x + 0.5, 4.0), (x + 0.5, 8.4), (x - 0.5, 8.4)], (206, 172, 88))
    c.paste(atlas)


def swatches(atlas):
    extra = dict(black=(10, 10, 13), silver=(196, 198, 200), gold=(208, 160, 70), dark=(24, 26, 34), white=(232, 234, 236),
                 rim=mix(C["rubber"], C["clear"], 0.6), core=mix(C["rubber"], WHITE, 0.32))
    d = ImageDraw.Draw(atlas)
    for swatch, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 13, y - 13, x + 12, y + 12], fill=extra.get(swatch) or C[swatch])


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    outline = L.smooth_loop(L.OUTLINE, 4)
    clear = Image.new("RGBA", (L.SHELL, L.SHELL), C["clear"] + (120,))
    shell(clear, outline)
    clear.save(os.path.join(out, "pokemini_shell.png"), optimize=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["blue"])
    lens(atlas)
    inside(atlas, outline)
    for draw in (back, rating, tops, screw, label, plain, swatches):
        draw(atlas)
    atlas.save(os.path.join(out, "pokemini_print.png"), optimize=True)
    window().save(os.path.join(out, "pokemini_screen.png"), optimize=True)
    print("Pokémon mini: printed")


if __name__ == "__main__":
    main()
