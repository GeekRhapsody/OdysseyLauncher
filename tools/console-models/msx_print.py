"""The MSX card's printing, for the console theme's MSX model (tools/console-models/msx.py). msx_layout.py has the measurements and
where each part is in the atlas.

Writes two images into a folder:
- msx_print.png: the VG-8020 seen from above (each key's top with its legend, the cursor keys' arrows, the silver back's words
  and its two lights' windows, the black lid's), its front with the joystick ports, its two ends, its back with its vents and
  sockets, its power switch; the cartridge's front (a made-up game, Odyssey); the monitor's strip of controls and its back;
  swatches. PHILIPS and MSX are the real ones (msx_lettering.svg); VG-8020 is drawn as strokes after the badge; the rest is Arial.
- msx_screen.png: the glass at VIDEO_PX showing MSX BASIC: the still of the model's `video` material, and the first and last frame
  of its video (msx_screens.py draws it).

Run it with the system Python (Pillow, numpy):

    python tools/console-models/msx_print.py <out folder>
"""

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atari_st_print  # noqa: E402
import msx_layout as L  # noqa: E402
import msx_screens as S  # noqa: E402
from atari_st_print import arc, tone  # noqa: E402
from psp_print import ship  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region, gradient  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
WHITE, INK, SILVER = C["white"], C["ink"], C["silver"]


class View(atari_st_print.View):
    """A region of the model's faces, drawn in millimetres: x from x0, and y up from y0, its foot."""

    def __init__(self, name, x0, x1, y0, y1, ground):
        Region.__init__(self, L.REGIONS[name], x1 - x0, y1 - y0, ground)
        self.at = lambda x, y: (x - x0, y1 - y)

    def lettering(self, name, ends, foot, top, colour):
        """One of the real words between its ends across, from its foot to its top; a counter takes away from its letter."""
        loops = L.outlines(name)
        wide = max(x for loop in loops for x, _ in loop)
        mask = Image.new("L", self.img.size, 0)
        for loop in loops:
            one = Image.new("L", self.img.size, 0)
            points = [(ends[0] + x / wide * (ends[1] - ends[0]), top - down / 10 * (top - foot)) for x, down in loop]
            ImageDraw.Draw(one).polygon([self.p(*self.at(*p)) for p in points], fill=255)
            mask = ImageChops.difference(mask, one)
        self.img.paste(colour + (255,), (0, 0), mask)

    def fitted(self, text, tall, x0, x1, y, colour, font="arial.ttf"):
        """Text `tall` high (its capitals), squeezed or stretched to run from x0 to x1, its foot at y."""
        face = ImageFont.truetype(FONTS + font, max(8, round(tall / 0.716 * self.sy)))
        a, b, c, d = face.getbbox(text, anchor="ls")
        word = Image.new("L", (c - a + 2, d - b + 2), 0)
        ImageDraw.Draw(word).text((1 - a, 1 - b), text, font=face, fill=255, anchor="ls")
        (px, py), wide = self.p(*self.at(x0, y)), round((x1 - x0) * self.sx)
        word = word.resize((max(1, wide), word.height), Image.LANCZOS)
        self.img.paste(colour + (255,), (round(px), round(py + b - 1)), word)


# ---- The keys --------------------------------------------------------------------------------------------------------

def shaft(view, x, y, k, width, colour):
    """An arrow up, its middle at (x, y), k high."""
    view.stroke([(x, y - k / 2), (x, y + k / 2 - 0.6)], width, colour)
    view.shape([(x - 0.26 * k, y + 0.14 * k), (x + 0.26 * k, y + 0.14 * k), (x, y + 0.56 * k)], colour)


def leftwards(view, x, y, k, width, colour):
    view.stroke([(x - k / 2 + 0.5, y), (x + k / 2, y)], width, colour)
    view.shape([(x - 0.12 * k, y + 0.24 * k), (x - 0.12 * k, y - 0.24 * k), (x - 0.56 * k, y)], colour)


def legend(view, key, x, y0, y1):
    """A key's legend, its middle across at x, on its top from y0 to y1."""
    text, middle = key.legend, (y0 + y1) / 2
    if text == "shift":
        shaft(view, x, middle, 5.4, 0.8, WHITE)
    elif text == "caps":
        view.stroke(arc(x, middle, 3.6, 3.6, 0, 360, 28), 0.55, WHITE)
        shaft(view, x, middle, 4.6, 0.7, WHITE)
    elif text == "accents":
        for dx, dy, word in ((-2.4, 1.6, "´"), (2.4, 1.6, "¨"), (-2.4, -3.2, "`"), (2.4, -3.2, "^")):
            view.words(word, 5.0, x + dx, middle + dy - 1.8, WHITE, "ms", 0.15)
    elif text.startswith("BS"):
        view.words("BS", 3.4, x, middle + 1.2, WHITE, "ms", 0.15)
        leftwards(view, x, middle - 2.2, 5.4, 0.7, WHITE)
    elif key.tone == "light":
        if "\n" in text:
            upper, lower = text.split("\n")
            view.words(upper, 4.3, x, middle + 1.5, WHITE, "ms", 0.12)
            view.words(lower, 4.6, x, middle - 3.7, WHITE, "ms", 0.12)
        else:
            view.words(text, 5.6, x, middle - 1.9, WHITE, "ms", 0.18)
    else:
        lines, size = text.split("\n"), 3.3 if "\n" in text or len(text) > 3 else 3.6
        for k, line in enumerate(lines):
            view.words(line, size, x, middle - 1.2 + ((len(lines) - 1) / 2 - k) * 4.4, WHITE, "ms", 0.16)


def cap(view, box, colour):
    """A key's top: a little lighter in its hollow, its front edge catching the light."""
    x0, x1, y0, y1 = box
    view.fill(x0 - 3.0, x1 + 3.0, y0 - 4.6, y1 + 4.0, tone(0.94, colour))
    view.fill(x0, x1, y0, y1, colour, r=1.2)
    view.fill(x0 + 0.8, x1 - 0.8, y0 + 0.5, y0 + 1.3, tone(1.12, colour), r=0.4)


def key_tops(view):
    flat = lambda s: s * math.cos(L.SLOPE)  # noqa: E731
    for key in L.KEYS:
        x0, x1, s0, s1 = L.key_top(*L.place(key))
        cap(view, (x0, x1, flat(s0), flat(s1)), C[key.tone])
        if key.legend:
            legend(view, key, (x0 + x1) / 2, flat(s0), flat(s1))
    a, b, c, d = (L.MAIN + u * L.U for u in L.RETURN)
    foot, step, back = L.FEET[3], L.FEET[2], L.FEET[2] + L.U
    view.fill(a, d, flat(step), flat(back), tone(0.94, C["dark"]))
    view.fill(b, d, flat(foot), flat(step), tone(0.94, C["dark"]))
    cap(view, (c + L.INSET["side"], d - L.INSET["side"], flat(foot + L.INSET["front"]), flat(back - L.INSET["back"])), C["dark"])
    x, y = 95.8, flat(foot + 11.5)
    view.words("RETURN", 2.7, x, y, WHITE, "ms", 0.12)
    view.stroke([(x + 5.0, y - 1.8), (x + 5.0, y - 4.4), (x - 3.4, y - 4.4)], 0.55, WHITE)
    view.shape([(x - 2.6, y - 3.2), (x - 2.6, y - 5.6), (x - 5.4, y - 4.4)], WHITE)


ARROW = [(0.0, 0.5), (0.5, -0.02), (0.24, -0.02), (0.24, -0.5), (-0.24, -0.5), (-0.24, -0.02), (-0.5, -0.02)]


def cursor_block(view):
    """The four cursor keys' tops, their red arrows, and the plug between them."""
    flat = math.cos(L.SLOPE)
    x0, x1, s0, s1 = L.CURSOR["well"]
    view.fill(x0, x1, s0 * flat, s1 * flat, C["dark"])
    a0, a1, b0, b1 = L.CURSOR["square"]
    view.fill(a0, a1, b0 * flat, b1 * flat, tone(0.9, C["deck"]))
    for name, x, s, (ux, uy) in (("up", (a0 + a1) / 2, 86.2, (0, 1)), ("down", (a0 + a1) / 2, 47.8, (0, -1)),
                                 ("left", 129.4, 67.0, (-1, 0)), ("right", 166.3, 67.0, (1, 0))):
        view.shape([(x + L.ARROW * (p * uy + q * ux), s * flat + L.ARROW * 0.86 * (q * uy - p * ux)) for p, q in ARROW], C["arrow"])


# ---- The back's top --------------------------------------------------------------------------------------------------

# VG-8020's figures, square with cut corners as the badge's are: strokes in a cell 1 wide and 1 high.
FIGURES = {
    "V": [[(0.02, 0.94), (0.42, 0.06), (0.98, 0.94)]],
    "G": [[(0.96, 0.94), (0.16, 0.94), (0.05, 0.8), (0.05, 0.2), (0.16, 0.06), (0.95, 0.06), (0.95, 0.5), (0.55, 0.5)]],
    "8": [[(0.14, 0.94), (0.86, 0.94), (0.92, 0.84), (0.92, 0.62), (0.82, 0.52), (0.18, 0.52), (0.08, 0.62), (0.08, 0.84), (0.14, 0.94)],
          [(0.18, 0.52), (0.05, 0.4), (0.05, 0.18), (0.14, 0.06), (0.86, 0.06), (0.95, 0.18), (0.95, 0.4), (0.82, 0.52)]],
    "0": [[(0.16, 0.94), (0.84, 0.94), (0.95, 0.82), (0.95, 0.18), (0.84, 0.06), (0.16, 0.06), (0.05, 0.18), (0.05, 0.82), (0.16, 0.94)]],
    "2": [[(0.06, 0.7), (0.06, 0.84), (0.16, 0.94), (0.84, 0.94), (0.95, 0.84), (0.95, 0.62), (0.84, 0.52), (0.16, 0.5), (0.05, 0.38), (0.05, 0.06),
           (0.96, 0.06)]],
}


def model_name(view):
    """The lid's red words: VG-8020 over its rule, HOME COMPUTER under it."""
    (x0, x1), (y0, y1), red = L.MODEL["ends"], L.MODEL["y"], C["red"]
    at, wide = x0, (x1 - x0 - 4.4 - 5 * 0.95) / 6
    for letter in "VG-8020":
        if letter == "-":
            view.fill(at + 0.5, at + 2.6, (y0 + y1) / 2 - 0.65, (y0 + y1) / 2 + 0.65, red)
            at += 3.5
            continue
        for line in FIGURES[letter]:
            view.stroke([(at + wide * x, y0 + (y1 - y0) * y) for x, y in line], 1.25, red)
        at += wide + 1.05
    a, b, y = L.MODEL["rule"]
    view.fill(a, b, y - 0.3, y + 0.3, red)
    for y, word, wide in L.MODEL["words"]:
        view.fitted(word, 3.0, x1 - wide, x1, y, red)


def crest(view):
    """Philips's shield, in outline: its band, and in its circle the waves and the stars."""
    (x0, x1), (y0, y1), grey = L.SHIELD["x"], L.SHIELD["y"], (96, 98, 102)
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    view.stroke([(x0, y1), (x1, y1), (x1, y0 + r)] + arc(cx, y0 + r, r, r, 0, -180, 14) + [(x0, y1)], 0.42, grey)
    view.lettering("philips", (x0 + 0.9, x1 - 0.9), y1 - 2.5, y1 - 0.9, grey)
    view.stroke(arc(cx, y0 + r, r - 0.7, r - 0.7, 0, 360, 24), 0.3, grey)
    for k in (-0.6, 0.6):
        view.stroke([(cx + r * 0.86 * t / 6, y0 + r + k + 0.55 * math.sin(t / 6 * math.pi)) for t in range(-6, 7)], 0.35, grey)
    for x, y in ((-1.8, 2.2), (-0.4, 2.7), (0.6, -2.9), (1.9, -2.1)):
        view.stroke([(cx + x - 0.5, y0 + r + y), (cx + x + 0.5, y0 + r + y)], 0.28, grey)
        view.stroke([(cx + x, y0 + r + y - 0.5), (cx + x, y0 + r + y + 0.5)], 0.28, grey)


def silver_back(view):
    rng = random.Random(8020)
    y0, y1 = L.LID["y"][0] - 1.0, L.DEPTH
    for k in range(75):                                     # the paint's grain, and the light falling off towards its front
        y = y0 + (y1 - y0) * k / 75
        view.fill(-L.HALF, L.HALF, y, y + (y1 - y0) / 75 + 0.1, tone(0.91 + 0.11 * k / 74 + rng.uniform(-0.006, 0.006), SILVER))
    view.lettering("philips", L.PHILIPS["ends"], *L.PHILIPS["y"], INK)
    crest(view)
    x, tall = L.MEMORY["x"], L.MEMORY["height"]
    for y, first, second in L.MEMORY["lines"]:
        if second:
            view.fitted(first, tall, x, x + 7.6, y, INK, "arialbd.ttf")
            view.fitted(second, tall, x + 9.0, x + 17.4, y, INK)
        else:
            view.fitted(first, tall, x, x + 41.4, y, INK)
    (a, b), y = L.RULE["x"], L.RULE["y"]
    view.fill(a, b, y - 0.22, y + 0.22, tone(0.45, SILVER))
    (a, b), (c, d) = L.BADGE["x"], L.BADGE["y"]
    view.fill(a, b, c, d, INK)
    view.lettering("msx", (a + 1.1, b - 1.1), c + 0.95, d - 0.95, (236, 236, 236))
    w, h = L.LIGHTS["size"]
    for name, colour in (("power", C["off_red"]), ("caps", C["off_green"])):
        x, y = L.LIGHTS[name]
        view.fill(x - w / 2 - 0.4, x + w / 2 + 0.4, y - h / 2 - 0.4, y + h / 2 + 0.4, tone(0.5, SILVER))
        view.fill(x - w / 2, x + w / 2, y - h / 2, y + h / 2, colour)
        half = 5.3 if name == "power" else 4.4
        view.fitted(name.upper(), L.LIGHTS["names"][1], x - half, x + half, L.LIGHTS["names"][0], INK)


def top():
    """The computer from above."""
    view = View("top", -L.HALF, L.HALF, 0.0, L.DEPTH, C["deck"])
    key_tops(view)
    cursor_block(view)
    silver_back(view)
    x0, x1 = L.LID["x"]
    view.fill(x0 - 0.8, x1 + 0.8, L.LID["y"][0] - 1.0, L.DEPTH, C["lid"])
    model_name(view)
    return view


# ---- Its front, its ends and its back --------------------------------------------------------------------------------

def shells(view, back, front):
    """The case's colours seen from its side: the dark deck to one side of its joint with the back (in the view's own x), the silver
    to the other, the base under both and the groove between."""
    view.fill(*front, L.SEAM, 80.0, C["deck"])
    view.fill(*back, L.SEAM, 80.0, SILVER)
    view.fill(-999.0, 999.0, -10.0, L.SEAM, C["base"])
    view.fill(-999.0, 999.0, L.SEAM - 0.9, L.SEAM + 0.2, tone(0.62, C["base"]))


def nose():
    """The front: the groove, and the joystick ports in their place, with HAND CONTROL under them."""
    base = C["base"]
    view = View("nose", -L.HALF, L.HALF, 0.0, 42.0, C["deck"])
    view.fill(-L.HALF, L.HALF, 0.0, L.SEAM, base)
    view.fill(-L.HALF, L.HALF, L.SEAM - 1.0, L.SEAM + 0.2, tone(0.6, base))
    first, second, (z0, z1) = L.PORTS
    for x0, x1 in (first, second):
        view.fill(x0 - 0.8, x1 + 0.8, z0 - 0.8, z1 + 0.6, C["black"])
        cx = (x0 + x1) / 2
        view.shape([(cx - 8.2, z1 - 0.6), (cx + 8.2, z1 - 0.6), (cx + 7.0, z0 + 1.0), (cx - 7.0, z0 + 1.0)], (44, 45, 48))
        for row, pins in ((z1 - 2.8, 5), (z0 + 3.0, 4)):
            for k in range(pins):
                view.dot(cx + 2.6 * (k - (pins - 1) / 2), row, 0.5, C["metal"])
    middle = (first[0] + second[1]) / 2
    for shift, k in ((-0.18, 1.12), (0.0, 0.84)):
        view.words("1    HAND CONTROL    2", 3.0, middle, 6.6 + shift, tone(k, base), "ms")
    return view


def end(name, turned):
    """One of the case's ends; turned: seen with its front to the right."""
    y = (lambda v: L.DEPTH - v) if turned else (lambda v: v)
    view = View(name, 0.0, L.DEPTH, 0.0, 63.0, C["deck"])
    joint = 144.5
    shells(view, sorted((y(joint), y(L.DEPTH))), sorted((y(0.0), y(joint))))
    return view


def din(view, x, z):
    """A round eight-pin socket."""
    view.dot(x, z, 9.4, (24, 24, 27))
    view.dot(x, z, 7.2, (40, 40, 44))
    view.dot(x, z, 6.4, (16, 16, 18))
    for k in range(8):
        a = math.radians(-54 + 41 * k)
        view.dot(x + 4.0 * math.cos(a), z + 4.0 * math.sin(a), 0.75, C["metal"])


def back():
    """The back, seen from behind: the vents and the mains inlet, and the sockets in the base's own colour under the silver."""
    base = C["base"]
    view = View("back", -L.HALF, L.HALF, 0.0, 63.0, SILVER)
    flip = lambda x: -x  # noqa: E731
    view.fill(-L.HALF, L.HALF, 0.0, L.SEAM, base)
    view.fill(-L.HALF, L.HALF, L.SEAM - 0.9, L.SEAM + 0.2, tone(0.6, base))
    view.fill(flip(63.0), flip(-179.0), 0.0, 34.0, base)
    view.fill(flip(63.0), flip(-179.0), 33.6, 34.4, tone(0.6, base))
    (x0, x1), (z0, z1), count = L.VENTS["x"], L.VENTS["z"], L.VENTS["count"]
    for k in range(count):
        x = flip(x1) + (x1 - x0) * k / (count - 1)
        view.fill(x - 1.1, x + 1.1, z0, z1, tone(0.6, SILVER))
        view.fill(x + 0.5, x + 1.1, z0, z1, tone(0.8, SILVER))
    view.fill(flip(183.0), flip(162.5), 23.4, 34.0, C["black"], r=4.6)
    for x in (176.5, 169.0):
        view.dot(flip(x), 30.0, 1.1, C["metal"])
    view.fill(flip(51.0), flip(43.6), 14.2, 22.8, C["black"])
    view.fill(flip(32.0), flip(-7.0), 15.4, 31.0, C["metal"])
    view.fill(flip(27.4), flip(-2.4), 16.6, 29.8, C["blue"], r=2.0)
    view.fill(flip(22.6), flip(2.4), 20.4, 26.0, (24, 34, 70))
    for k in range(7):
        view.fill(flip(20.6 - 2.7 * k) - 0.7, flip(20.6 - 2.7 * k) + 0.7, 21.2, 25.2, (204, 190, 140))
    for x in (-24.6, -119.6):
        din(view, flip(x), 25.2)
    view.dot(flip(-161.4), 23.4, 6.6, (40, 40, 44))
    view.dot(flip(-161.4), 23.4, 5.2, C["metal"])
    view.dot(flip(-161.4), 23.4, 1.6, (30, 30, 34))
    for x, words in ((47.3, "RESET"), (12.5, "PRINTER"), (-24.6, "RECORDER"), (-119.6, "MONITOR"), (-161.4, "TV")):
        view.words(words, 3.0, flip(x), 6.8, tone(0.86, base), "ms")
    return view


def rocker():
    """The power switch: a ring for off, a bar for on."""
    y0, y1, z0, z1 = L.SWITCH["rocker"]
    view = View("rocker", y0, y1, z0, z1, C["rocker"])
    middle = (z0 + z1) / 2
    view.dot(y0 + 2.8, middle, 1.5, WHITE)
    view.dot(y0 + 2.8, middle, 0.95, C["rocker"])
    view.fill(y1 - 3.1, y1 - 2.5, middle - 1.5, middle + 1.5, WHITE)
    return view


# ---- The cartridge ---------------------------------------------------------------------------------------------------

def cartridge():
    """The cartridge's front: the ribs of its grip, and its label, Odyssey's."""
    w, _, h = L.CART["size"]
    shell = C["cart"]
    view = View("cart", 0.0, w, 0.0, h, shell)
    for k in range(8):
        z = h - 8.0 - 5.0 * k
        view.fill(2.6, 11.4, z - 0.9, z, tone(0.55, shell))
        view.fill(2.6, 11.4, z, z + 0.6, tone(1.5, shell))
    x0, x1, z0, z1 = L.CART["label"]
    art = Image.new("RGB", (905, 635), (238, 236, 228))
    d = ImageDraw.Draw(art)
    art.paste(gradient((845, 440), [(0.0, (12, 14, 46)), (0.6, (62, 30, 120)), (1.0, (236, 110, 70))]).convert("RGB"), (30, 120))
    rng = random.Random(3)
    for _ in range(60):
        x, y = rng.randrange(40, 865), rng.randrange(125, 400)
        d.ellipse([x, y, x + 3, y + 3], fill=(236, 236, 255))
    d.ellipse([560, 180, 820, 440], fill=(214, 92, 176))
    d.pieslice([560, 180, 820, 440], -60, 120, fill=(150, 52, 140))
    ship(d, 270, 330, 6.4, (255, 255, 255), (255, 80, 60))
    big, small, tiny = (ImageFont.truetype(FONTS + name, size) for name, size in (("ariblk.ttf", 104), ("arialbd.ttf", 34), ("arial.ttf", 30)))
    d.text((452, 62), "ODYSSEY", font=big, fill=(214, 44, 40), anchor="mm")
    d.text((40, 598), "GAME CARTRIDGE", font=small, fill=(40, 40, 60), anchor="lm")
    d.text((866, 598), "FOR MSX COMPUTERS", font=tiny, fill=(40, 40, 60), anchor="rm")
    a, b = view.p(*view.at(x0, z1)), view.p(*view.at(x1, z0))
    size = (round(b[0] - a[0]), round(b[1] - a[1]))
    view.img.paste(art.resize(size, Image.LANCZOS), (round(a[0]), round(a[1])))
    return view


# ---- The monitor -----------------------------------------------------------------------------------------------------

def chin():
    """The strip under its screen: PHILIPS on its plate, the door over the controls with New Media Systems on it, and the power
    switch under its green light."""
    m, ground = L.MONITOR, C["chin"]
    z0, z1 = m["chin"]["z"]
    view = View("chin", -m["half"], m["half"], z0, z1, ground)
    (a, b), (c, d) = m["plate"]["x"], m["plate"]["z"]
    view.fill(a, b, c, d, (16, 16, 18))
    view.lettering("philips", (a + 4.4, b - 4.4), c + 2.0, d - 1.9, WHITE)
    for x in m["door"] + m["power"][1:]:
        view.fill(x - 0.5, x + 0.5, z0, z1, tone(0.45, ground))
    view.words("New Media Systems", 4.4, 95.0, 28.4, C["arrow"], "rs", 0.05)
    view.fill(97.6, 108.0, 28.4, 36.6, C["arrow"])
    view.dot(102.8, 36.6, 1.7, ground)
    view.dot(97.4, 32.4, 1.7, C["arrow"])
    x, z = m["light"]
    view.fill(x - 3.2, x + 3.2, z - 1.2, z + 1.2, tone(0.5, ground))
    view.fill(x - 2.7, x + 2.7, z - 0.8, z + 0.8, C["lit_green"])
    view.words("POWER", 2.8, x, 32.0, WHITE, "ms", 0.06)
    view.dot(x, 26.8, 1.9, WHITE)
    view.dot(x, 26.8, 1.45, ground)
    view.fill(x - 0.25, x + 0.25, 26.0, 28.0, WHITE)
    return view


def rear():
    """The monitor from behind: its vents, the raised box with its labels, and its sockets."""
    m, ground = L.MONITOR, C["frame"]
    half, tall = m["half"], m["case"][0][2]
    view = View("rear", -half, half, 0.0, tall, ground)
    dark, k = tone(0.45, ground), 5.6
    for x0, x1, z0, z1 in ((-120.0, 120.0, 276.0, 296.0), (-150.0, 150.0, 222.0, 246.0), (-75.0, 75.0, 182.0, 206.0)):
        for n in range(int((x1 - x0) / k)):
            view.fill(x0 + k * n, x0 + k * n + 2.6, z0, z1, dark)
    for w, a, b, colour in ((90.0, 74.0, 216.0, 0.8), (88.6, 75.4, 214.6, 1.06)):
        view.fill(-w, w, a, b, tone(colour, ground))
    for n in range(26):
        view.fill(-75.0 + k * n, -72.4 + k * n, 184.0, 206.0, dark)
    view.fill(-32.0, 30.0, 118.0, 172.0, (168, 172, 178))
    view.fill(-22.0, 20.0, 90.0, 116.0, (196, 194, 180))
    view.fill(-146.0, 146.0, 38.0, 69.0, tone(0.72, ground))
    view.fill(-136.0, -110.0, 41.0, 66.0, (20, 20, 22))
    for x in (-90.0, -75.0):
        view.dot(x, 53.0, 5.0, C["metal"])
        view.dot(x, 53.0, 2.4, (24, 24, 26))
    view.dot(-52.0, 53.0, 9.0, tone(0.9, ground))
    view.fill(-14.0, 36.0, 45.0, 61.0, (20, 20, 22), r=2.0)
    for x in (72.0, 90.0, 126.0):
        view.dot(x, 53.0, 4.2, C["metal"])
    return view


def print_atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["deck"])
    for view in (top(), nose(), end("right", False), end("left", True), back(), chin(), rear(), cartridge(), rocker()):
        view.place(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 18, y - 18, x + 17, y + 17], fill=C[name])
    return image


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, image in (("msx_print.png", print_atlas()), ("msx_screen.png", S.glass_image(S.basic()))):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


# ---- The marks msx2_print.py borrows ---------------------------------------------------------------------------------

def shield(reg, x, y, h, colour):
    """Philips's shield, h tall, its middle at (x, y): its outline, three waves across it, four stars round them."""
    w = h * 0.78
    top, bottom = y - h / 2, y + h / 2
    outline = [(x - w / 2, top), (x + w / 2, top), (x + w / 2, y + 0.05 * h)]
    for k in range(9):
        a = math.radians(k * 22.5)
        outline.append((x + w / 2 * math.cos(a), y + 0.05 * h + (bottom - y - 0.05 * h) * math.sin(a)))
    reg.line(outline + [(x - w / 2, top)], colour, 0.32)
    for k in range(3):
        wy = y - 0.1 * h + k * 0.17 * h
        reg.line([(x - w * 0.42 + w * 0.84 * t / 12, wy + 0.05 * h * math.sin(t / 12 * 2 * math.pi)) for t in range(13)],
                 colour, 0.28)
    for sx, sy in ((-0.22, -0.3), (0.22, -0.3), (-0.2, 0.3), (0.2, 0.3)):
        reg.circle(x + sx * w, y + sy * h, 0.05 * h, colour)


def msx_badge(reg, x0, y0, x1, y1):
    """The MSX badge: the letters in white, in a black box with a fine white rim."""
    reg.rect_(x0, y0, x1, y1, (20, 20, 22), r=0.3)
    reg.rect_(x0 + 0.35, y0 + 0.35, x1 - 0.35, y1 - 0.35, (20, 20, 22), r=0.2, outline=(236, 236, 236), width=0.2)
    layer = reg.layer()
    d = ImageDraw.Draw(layer)
    f = ImageFont.truetype(FONTS + "ariblk.ttf", max(1, round((y1 - y0) * 0.86 * reg.sx)))
    d.text(reg.p((x0 + x1) / 2, (y0 + y1) / 2 + 0.1), "MSX", font=f, fill=(240, 240, 240, 255), anchor="mm")
    reg.over(layer.transform(layer.size, Image.AFFINE, (1, 0.18, -0.18 * reg.p(0, (y0 + y1) / 2)[1], 0, 1, 0)))


if __name__ == "__main__":
    main(sys.argv[1])
