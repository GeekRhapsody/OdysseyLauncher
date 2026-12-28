"""The Amiga CD32 card's printing (cd32_print.png), for the console theme's Amiga CD32 model (cd32.py).

One image, laid out as cd32_layout.REGIONS says, each region in the millimetres the model maps it in: the lid from above (32bit, the step
across the dome), the right half (Commodore, the vents, the nameplate, the marks moulded under the controls), the gamepad's face, what's under
the lid (the metal plate over the laser), the back's and the left side's sockets, a CD (Odyssey, a made-up game) and the swatches plain parts
take their colour from.

The words are cd32_lettering.svg, traced from Evan-Amos's public domain photographs; the small moulded marks are drawn where they stand on
them. Run it with the system Python (Pillow):

    python tools/console-models/cd32_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cd32_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
INK = {name: rgb(colour) for name, colour in L.INKS.items()}


def tone(colour, k):
    return tuple(min(255, round(v * k)) for v in colour)


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.name = name
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def poly(self, points, colour):
        self.reg.draw.polygon([self.p(*q) for q in points], fill=colour)

    def box(self, x0, x1, y0, y1, colour):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], colour)

    def disc(self, x, y, r, colour):
        self.reg.circle(x - self.x0, self.y1 - y, r, colour)

    def ring(self, x, y, r, colour, width):
        self.reg.circle(x - self.x0, self.y1 - y, r, None, outline=colour, width=width)

    def line(self, points, colour, width):
        self.reg.line([(x - self.x0, self.y1 - y) for x, y in points], colour, width)

    def word(self, name, colour):
        """One of the traced words: a letter's counter takes away from it."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(u, -v) for u, v in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(colour, (0, 0), mask)


# ---- The top ---------------------------------------------------------------------------------------------------------------------

def lid():
    v = View("lid", C["case"])
    (cx, cy), r = L.DOME["at"], L.DOME["edge"] - 1.6
    low, high = L.SEAM
    half = math.sqrt(r * r - (high - cy) ** 2)
    v.box(cx - half, cx + half, low, high, tone(C["case"], 0.62))
    v.box(cx - half, cx + half, high, high + 0.5, tone(C["case"], 1.18))
    v.word("bit32", INK["white"])
    v.box(L.GAP[0] - 1.6, v.x1, v.y0, v.y1, tone(C["case"], 0.6))       # the gap beside the lid
    return v


LETTERS = dict(R=(((0, 0), (0, 1), (0.85, 1), (1, 0.75), (0.85, 0.45), (0, 0.45)), ((0.6, 0.45), (1, 0))),
               E=(((1, 0), (0, 0), (0, 1), (1, 1)), ((0, 0.5), (0.9, 0.5))),
               S=(((0, 0.05), (0.9, 0.05), (1, 0.25), (0.9, 0.5), (0.1, 0.5), (0, 0.75), (0.1, 0.95), (1, 0.95)),), T=(((0, 1), (1, 1)), ((0.5, 1), (0.5, 0))))


def marks(v):
    """What's moulded under the controls: RESET and its sign, the CD's, the volume's wedge, the headphones."""
    shade, thin = tone(C["case"], 0.78), 0.34
    for k, letter in enumerate("RESET"):
        for stroke in LETTERS[letter]:
            v.line([(24.4 + 2.75 * k + 2.2 * a, -203.4 + 2.2 * b) for a, b in stroke], shade, thin)
    v.ring(42.0, -202.3, 2.7, shade, thin)
    v.line([(39.4, -202.0), (40.6, -202.0), (42.0, -203.0), (43.4, -202.0), (44.6, -202.0)], shade, thin)
    for r in (2.8, 1.1):
        v.ring(71.2, -202.3, r, shade, thin)
    v.line([(69.3, -203.4), (69.0, -202.0), (69.8, -200.9)], shade, thin)
    for k in range(12):
        x = 89.0 + 1.86 * k
        v.box(x, x + 0.75, -204.7, -204.2 + 0.36 * k, shade)
    v.line([(135.4 + 3.1 * math.cos(math.radians(a)), -202.4 + 3.1 * math.sin(math.radians(a))) for a in range(-10, 191, 10)], shade, thin)
    for way in (-1, 1):
        v.box(135.4 + way * 3.1 - 0.6, 135.4 + way * 3.1 + 0.6, -204.7, -202.9, shade)


def right():
    v = View("right", C["case"])
    vents = L.VENTS
    a, b = vents["ends"]
    first, last = vents["first"], vents["first"] - vents["pitch"] * (vents["count"] - 1) - vents["wide"]
    v.box(v.x0, v.x1, last, first, C["rib"])
    back, front = L.GROOVE
    for k in range(vents["count"]):
        y = first - k * vents["pitch"]
        for n in range(12):                                 # the wall at its back, then its floor
            low, high = (y - vents["wide"] * (n + d) / 12 for d in (1, 0))
            v.box(a, b, low, high, tone(C["rib"], back if n < 7 else front))
        for x0, x1 in ((v.x0, a), (b, v.x1)):               # its shallow ends
            v.box(x0, x1, y - vents["wide"], y, tone(C["rib"], 0.66))
        v.box(v.x0, v.x1, y, y + 0.35, tone(C["rib"], 1.2))
    x0, x1, y0, y1 = L.PLATE
    v.box(x0 - 0.4, x1 + 0.4, y0 - 0.4, y1 + 0.4, tone(C["case"], 0.72))
    v.box(x0, x1, y0, y1, tone(C["case"], 1.02))
    v.word("commodore", INK["white"])
    for name, ink in (("amiga", "red"), ("cd", "white"), ("small32", "red")):
        v.word(name, INK[ink])
    marks(v)
    v.box(v.x0, L.GAP[1] + 0.7, v.y0, v.y1, tone(C["case"], 0.5))        # the gap beside the lid
    controls(v)
    return v


def controls(v):
    """RESET's ridges, and the volume's slot under its ridged knob."""
    (x0, x1), (y0, y1) = L.RESET["x"], L.RESET["y"]
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    r, (a, b) = (y1 - y0) / 2, L.RESET["hole"]              # the gap round it
    v.box(a + r, b - r, y0 - 0.1, y1 + 0.1, C["dark"])
    for end in (a + r, b - r):
        v.disc(end, y, r + 0.1, C["dark"])
    v.box(x0 + r, x1 - r, y0, y1, C["case"])
    for end in (x0 + r, x1 - r):
        v.disc(end, y, r, C["case"])
    for k in range(-4, 5):
        half = 8.0 * math.sqrt(1 - (k / 5.2) ** 2)
        v.box(x - half, x + half, y + 1.75 * k - 0.2, y + 1.75 * k + 0.2, tone(C["case"], 0.72))
    v.box(*L.VOLUME["plate"], tone(C["case"], 0.9))
    v.box(*L.VOLUME["slot"], C["dark"])
    x0, x1, y0, y1 = L.VOLUME["knob"]
    v.box(x0, x1, y0, y1, C["case"])
    for k in range(20):
        a = y0 + (y1 - y0) * (k + 0.5) / 20
        v.box(x0, x1, a - 0.18, a + 0.18, tone(C["case"], 0.55))


# ---- Under the lid, and the sockets -----------------------------------------------------------------------------------------------

def well():
    """The hollow behind the disc, the plate over the laser and its slot."""
    v = View("well", C["inside"])
    (cx, _), chord = L.DOME["at"], L.RING["chord"]
    v.poly([(cx - 55.0, -21.0), (cx + 55.0, -21.0), (cx + 42.0, chord), (cx - 42.0, chord)], tone(C["inside"], 0.8))
    v.poly([(cx - 42.0, chord), (cx + 42.0, chord), (cx + 18.0, chord - 22.0), (cx - 18.0, chord - 22.0)], tone(C["inside"], 0.62))
    v.box(cx - 55.0, cx + 55.0, -21.4, -20.8, tone(C["inside"], 1.4))
    (x0, x1), (y0, y1) = L.SLED["x"], L.SLED["y"]
    v.box(x0 - 0.9, x1 + 0.9, y0 - 0.9, y1 + 2.0, C["dark"])
    v.box(x0, x1, y0, y1 + 2.0, tone(C["metal"], 0.62))
    v.box(x0, x1, y0, y0 + 1.0, C["metal"])
    a, b, c, d = L.SLED["slot"]
    r, x = (b - a) / 2, (a + b) / 2
    v.box(a, b, c + r, d - r, C["dark"])
    for y in (c + r, d - r):
        v.disc(x, y, r, C["dark"])
    v.disc(x, L.SLED["lens"], 3.4, (70, 78, 90))
    v.disc(x, L.SLED["lens"], 2.2, (150, 168, 196))
    return v


def back():
    """The back, as it's looked at (x turned round): the cover's seam, the hinge's joints and the sockets, whose fittings the model has."""
    v = View("back", C["case"])
    dark, line = C["dark"], tone(C["case"], 0.35)
    (a, b), z = L.COVER["x"], L.COVER["z"]
    at, up = L.COVER["screw"]
    v.line([(-b, z), (-at - 6.6, z)], line, 0.6)
    v.line([(-at + 6.6, z), (-a - 2.0, z), (-a - 1.0, 0.0)], line, 0.6)
    v.line([(-at - 6.6, z), (-at - 6.6, up)] + [(-at - 6.6 * math.cos(math.radians(t)), up + 6.6 * math.sin(math.radians(t))) for t in range(0, 181, 15)] + [(-at + 6.6, z)], line, 0.9)
    v.line([(2.0, 14.0), (144.0, 14.0)], line, 0.5)
    (x0, x1), (z0, z1) = L.SWITCH["x"], L.SWITCH["z"]
    v.box(-x1 - 0.7, -x0 + 0.7, z0 - 0.7, z1 + 0.7, dark)
    for x, z, r in L.SOCKETS.values():
        v.disc(-x, z, r + 1.2, dark)
    for (x0, x1), (z0, z1) in ((L.AERIAL["x"], L.AERIAL["z"]), (L.PHONO["x"], L.PHONO["z"])):
        r = (z1 - z0) / 2
        for grow, ink in ((0.0, dark), (-1.2, tone(C["metal"], 0.55))):
            v.box(-x1 + r, -x0 - r, z0 - grow, z1 + grow, ink)
            for x in (-x1 + r, -x0 - r):
                v.disc(x, (z0 + z1) / 2, r + grow, ink)
    v.disc(143.6, 45.0, 2.8, dark)
    v.disc(143.6, 45.0, 2.0, tone(C["case"], 0.6))
    return v


def ports():
    """The left side's sockets, y across: the two pads' ports and AUX."""
    v = View("ports", C["case"])
    for y in L.PORTS["y"]:
        for d, ink in ((0.0, tone(C["metal"], 0.8)), (1.0, C["dark"])):
            z = L.PORTS["z"]
            v.poly([(y - 9.6 + d, z + 5.2 - d), (y + 9.6 - d, z + 5.2 - d), (y + 8.0 - d, z - 5.2 + d), (y - 8.0 + d, z - 5.2 + d)], ink)
        for count, up in ((5, 1.4), (4, -1.4)):
            for k in range(count):
                v.disc(y + (k - (count - 1) / 2) * 2.77, L.PORTS["z"] + up, 0.5, (200, 176, 104))
    y, z = L.PORTS["aux"]
    v.disc(y, z, 5.6, C["dark"])
    v.ring(y, z, 4.6, tone(C["metal"], 0.8), 0.6)
    for a in range(20, 361, 60):
        v.disc(y + 2.4 * math.cos(math.radians(a)), z + 2.4 * math.sin(math.radians(a)), 0.5, tone(C["metal"], 0.6))
    v.box(*L.NOTCH, 16.4, 19.5, C["dark"])
    return v


# ---- The gamepad's face, and the CD -----------------------------------------------------------------------------------------------

def triangle(v, x, y, size, turn, ink):
    v.line([(x + size * math.cos(math.radians(turn + a)), y + size * math.sin(math.radians(turn + a))) for a in (0, 120, 240, 0)], ink, 0.3)


def pad():
    v = View("pad", C["pad"])
    ink = tone(C["pad"], 0.7)
    for (a, b), shade in (((0.0, 0.24), 0.58), ((0.24, 0.5), 0.78), ((0.5, 0.86), 1.16), ((0.86, 1.0), 0.86)):          # the channel's hollow
        upper = [(x, one + (two - one) * a) for x, one, two in curved(L.CHANNEL)]
        lower = [(x, one + (two - one) * b) for x, one, two in curved(L.CHANNEL)]
        v.poly(upper + lower[::-1], tone(C["pad"], shade))
    for way in (-1, 1):
        v.line([(way * x, y) for x, y in L.JOINT], tone(C["pad"], 0.42), 0.6)
        v.line([(way * x + 0.6, y) for x, y in L.JOINT], tone(C["pad"], 1.2), 0.4)
    for one, two in (("green", "yellow"), ("red", "blue")):   # the hollows between the keys
        (x0, y0, _), (x1, y1, r) = L.KEYS[one], L.KEYS[two]
        nx, ny = (y0 - y1), (x1 - x0)
        k = (r - 0.5) / math.hypot(nx, ny)
        for t in range(8):
            a, b = ((t + d) / 8 for d in (0, 1))
            f = tone(C["pad"], 0.66 + 0.22 * t / 7)
            ends = [(x0 + (x1 - x0) * s + nx * k * w, y0 + (y1 - y0) * s + ny * k * w) for s, w in ((a, -1), (b, -1), (b, 1), (a, 1))]
            v.poly(ends, f)
    for x, y, r in L.KEYS.values():
        v.disc(x, y, r + 0.45, tone(C["pad"], 0.4))
    for name, colour in (("pad_amiga", "red"), ("pad_cd", "white"), ("pad_32", "red")):
        v.word(name, INK[colour])
    for x, y, turn in ((-62.8, 22.6, 80), (-80.8, 11.6, 167), (-51.0, 4.5, -13), (-69.4, -7.0, -103), (-57.0, 32.6, 180), (-54.0, 32.6, 180), (57.6, 32.6, 0), (60.6, 32.6, 0), (27.0, -23.6, 0)):
        triangle(v, x, y, 1.5, turn, ink)
    v.line([(78.6, -10.0), (82.0, -9.0), (81.0, -5.8), (77.6, -6.8), (78.6, -10.0)], ink, 0.3)
    v.line([(60.6, -15.3), (63.4, -14.6)], ink, 0.5)
    v.line([(62.0, -11.8), (62.4, -13.8)], ink, 0.4)
    for x in (22.0, 23.8):
        v.box(x - 0.55, x + 0.55, -25.2, -22.0, ink)
        v.box(x - 0.25, x + 0.25, -24.9, -22.3, C["pad"])
    return v


def curved(points, n=8):
    """The channel's edges as smooth curves: the points a parabola's step apart."""
    out = []
    for k in range(len(points) - 1):
        p = [points[max(0, k - 1)], points[k], points[k + 1], points[min(len(points) - 1, k + 2)]]
        for s in range(n + (k == len(points) - 2)):
            t = s / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*p)))
    return out


def disc():
    """The CD's label: Odyssey, a made-up game, with the machine's own mark."""
    v = View("disc", rgb("#D2D4DA"))
    img = v.reg.img
    art = space((560, 560)).convert("RGB")
    ship(ImageDraw.Draw(art), 175, 300, 3.8, "#FFFFFF", "#FFB23C")
    cut = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(cut)
    for r, fill in ((58.0, 255), (20.0, 0)):
        draw.ellipse([*v.p(-r, r), *v.p(r, -r)], fill=fill)
    img.paste(art.resize(img.size, Image.LANCZOS), (0, 0), cut)
    v.disc(0.0, 0.0, 20.0, (176, 180, 186))
    v.reg.text("ODYSSEY", "ariblk.ttf", 11.0, 60.0, 24.0, (255, 214, 70))
    for name, ink in (("amiga", "white"), ("cd", "white"), ("small32", "white")):   # the nameplate's words, half as large
        for loop, hole in nested(L.outlines(name)):
            v.poly([((x - 82.6) * 0.5, -(y - 144.0) * 0.5 - 38.0) for x, y in loop], (196, 92, 40) if hole else INK[ink])
    return v


def nested(loops):
    """A word's outlines, the largest first, and whether each is a letter's counter (inside another)."""
    box = lambda loop: (min(p[0] for p in loop), max(p[0] for p in loop), min(p[1] for p in loop), max(p[1] for p in loop))  # noqa: E731
    boxes = [box(loop) for loop in loops]
    order = sorted(range(len(loops)), key=lambda k: -(boxes[k][1] - boxes[k][0]) * (boxes[k][3] - boxes[k][2]))
    within = lambda a, b: a != b and boxes[a][0] > boxes[b][0] and boxes[a][1] < boxes[b][1] and boxes[a][2] > boxes[b][2] and boxes[a][3] < boxes[b][3]  # noqa: E731
    return [(loops[k], any(within(k, j) for j in order)) for k in order]


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (lid(), right(), well(), back(), ports(), pad(), disc()):
        view.reg.paste(image)
        margin(image, L.REGIONS[view.name], L.MARGIN)
    swatches(image, L.SWATCHES, C)
    path = os.path.join(out, "cd32_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
