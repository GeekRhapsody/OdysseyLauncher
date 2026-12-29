"""The FM Towns card's printing, for the console theme's FM Towns model (fmtowns.py). fmtowns_layout.py has the measurements.

Two images:

- fmtowns_print.png: the tower's front (FUJITSU, the drives, OPEN, the CD door with its black ring, the controls and the jacks), its
  sides (FM TOWNS), its top and its back, the display's front and side, a CD (a made-up game, tools/made-up-games) as it is and as
  it looks behind the door's dark window, the CD sign lit, the pad from above, and swatches for the plain colours.
- fmtowns_screen.png: the glass, the game being played: the still of the model's `video` material, and the first frame of its
  video (fmtowns_screens.py draws it).

FM and FUJITSU are Wikimedia Commons' public domain logos (fmtowns_lettering.svg), the Compact Disc's mark compact_disc_logo.svg. The
machine's own TOWNS is thinner than that logo's, so it's drawn stroke by stroke after a close photograph of the case. The rest is
Arial, set where the photographs have it. Make the made-up games' library first (tools/made-up-games/README.md), then run it with
the system Python (Pillow, numpy, scipy) and ImageMagick:

    python tools/console-models/fmtowns_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dreamcast_print  # noqa: E402
import fmtowns_layout as L  # noqa: E402
import fmtowns_screens as S  # noqa: E402
import screens_print  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
TAGLINE = "FUJITSU FM SERIES PERSONAL COMPUTER"


def tone(k, colour):
    return tuple(min(255, round(v * k)) for v in colour)


def around(cx, cy, r, a0=0.0, a1=360.0, steps=72):
    """Points round a circle, from angle a0 to a1 (degrees)."""
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in (math.radians(a0 + (a1 - a0) * k / steps) for k in range(steps + 1))]


class View(Region):
    """A region in the model's millimetres: a across, b up from its foot."""

    def __init__(self, name, box, ground):
        self.a0, a1, b0, self.b1 = box
        self.ground = C[ground]
        super().__init__(L.REGIONS[name], a1 - self.a0, self.b1 - b0, self.ground)

    def at(self, a, b):
        return a - self.a0, self.b1 - b

    def fill(self, a0, a1, b0, b1, colour, r=0.0):
        self.rect_(*self.at(a0, b1), *self.at(a1, b0), colour, r=r)

    def dot(self, a, b, r, colour):
        self.circle(*self.at(a, b), r, colour)

    def shape(self, points, colour):
        self.poly([self.at(*p) for p in points], colour)

    def path(self, points, colour, width):
        self.line([self.at(*p) for p in points], colour, width)

    def tone(self, k):
        return tone(k, self.ground)

    def stamp(self, mask, a, b, colour):
        """A mask in a colour, its middle at (a, b)."""
        x, y = self.p(*self.at(a, b))
        self.img.paste(colour + (255,), (round(x - mask.width / 2), round(y - mask.height / 2)), mask)

    def loops(self, loops, a0, foot, top, colour, wide):
        """Closed loops over their height, (x, down), between a foot and a top from a0, wide across."""
        k = wide / max(p[0] for loop in loops for p in loop)
        mask = loops_mask(self.img.size, lambda x, y: self.p(*self.at(a0 + x * k, top - y * (top - foot))), loops)
        self.img.paste(colour + (255,), (0, 0), mask)

    def letters(self, text, size, face, turn=0.0):
        """Words as a mask, size millimetres high (the type's; its capitals 0.72 of it), turned."""
        font = ImageFont.truetype(FONTS + face, max(6, round(size * self.sy * 4)))
        x0, y0, x1, y1 = font.getbbox(text)
        mask = Image.new("L", (x1 - x0 + 16, y1 - y0 + 16), 0)
        ImageDraw.Draw(mask).text((8 - x0, 8 - y0), text, font=font, fill=255)
        mask = mask.resize((max(1, round(mask.width * self.sx / self.sy / 4)), max(1, mask.height // 4)), Image.LANCZOS)
        return mask.rotate(turn, expand=True, resample=Image.BICUBIC) if turn else mask

    def words(self, text, size, a, b, colour, face="arial.ttf", wide=None):
        """Words about (a, b); wide: how wide they come out."""
        mask = self.letters(text, size, face)
        if wide:
            mask = mask.resize((max(1, round(wide * self.sx)), mask.height), Image.LANCZOS)
        self.stamp(mask, a, b, colour)

    def round_words(self, text, size, centre, r, ends, colour):
        """Words along a circle's foot, their tops to its middle, between two angles (degrees)."""
        font = ImageFont.truetype(FONTS + "arialbd.ttf", 200)
        for k, c in enumerate(text):
            at = (font.getlength(text[:k]) + font.getlength(c) / 2) / font.getlength(text)
            a = ends[0] + (ends[1] - ends[0]) * at
            if c != " ":
                self.stamp(self.letters(c, size, "arialbd.ttf", a + 90.0), centre[0] + r * math.cos(math.radians(a)),
                           centre[1] + r * math.sin(math.radians(a)), colour)

    def name(self, a0, a1, foot, top, colour):
        """FM TOWNS as the machine has it, and the line under it."""
        wide, tall = a1 - a0, top - foot
        self.img.paste(colour + (255,), (0, 0), towns(self, a0, wide, foot, tall))
        self.loops(L.lettering("fm"), a0, foot, foot + 0.475 * tall, colour, 0.193 * wide)
        self.words(TAGLINE, 0.245 * tall, a0 + wide / 2, foot - 0.27 * tall, colour, wide=wide)


def towns(view, a0, wide, foot, tall):
    """TOWNS as a mask, from the name's left, wide across all of it: strokes measured on the photograph, in its pixels (a letter
    195 tall, the name 1379 wide from x = 68)."""
    s = 4
    mask = Image.new("L", (view.img.width * s, view.img.height * s), 0)
    d = ImageDraw.Draw(mask)

    def p(x, v):
        return tuple(s * t for t in view.p(*view.at(a0 + (x - 68) / 1379 * wide, foot + v / 195 * tall)))

    def poly(*points):
        d.polygon([p(*q) for q in points], fill=255)

    def bar(x0, x1, v0, v1):
        poly((x0, v0), (x1, v0), (x1, v1), (x0, v1))

    def ring(cx, cv, outer, inner, b0=0.0, b1=360.0):
        arc = lambda r, c0, c1: [(cx + r[0] * math.cos(t), cv + r[1] * math.sin(t))  # noqa: E731
                                 for t in (math.radians(c0 + (c1 - c0) * k / 40) for k in range(41))]
        poly(*arc(outer, b0, b1), *arc(inner, b1, b0))
    bar(357, 552, 167, 195)                                                      # T
    bar(441, 468, 0, 170)
    ring(655, 98, (110, 102), (82, 75))                                          # O
    poly((768, 195), (797, 195), (837, 0), (808, 0))                             # W
    poly((821, 0), (850, 0), (917, 195), (886, 195))
    poly((886, 195), (917, 195), (960, 0), (931, 0))
    poly((947, 0), (977, 0), (1033, 195), (1003, 195))
    bar(1049, 1076, 0, 181)                                                      # N
    ring(1063, 181, (14, 14), (0, 0), 90, 180)
    bar(1063, 1100, 167, 195)
    poly((1078, 195), (1108, 195), (1206, 0), (1175, 0))
    bar(1185, 1222, 0, 28)
    ring(1222, 14, (14, 14), (0, 0), 270, 360)
    bar(1208, 1236, 14, 195)
    bar(1300, 1447, 167, 195)                                                    # S
    ring(1303, 150, (45, 45), (17, 17), 90, 270)
    bar(1300, 1396, 105, 133)
    ring(1393, 66.5, (56, 66.5), (28, 38.5), -90, 90)
    bar(1250, 1396, 0, 28)
    d.rectangle([*p(340, 106), *p(1460, 94)], fill=0)                            # the cut across the letters
    return mask.resize(view.img.size, Image.LANCZOS)


# ---- The tower ---------------------------------------------------------------------------------------------------------

def drive(view, z, number):
    """A floppy drive's face, its foot at z: its slot, its shutter, the scoop under it, its button and its lamp."""
    x0, x1 = L.FLOPPIES["x"]
    ground, dark = C["drive"], C["dark"]
    lit, shade = tone(1.13, ground), tone(0.62, ground)
    x = lambda t: x0 + t * (x1 - x0) / 102.5  # noqa: E731
    top = z + L.FLOPPIES["high"]
    view.fill(x0 - 1.4, x1 + 1.4, z - 0.8, top + 0.8, dark)
    view.fill(x0, x1, z, top, ground)
    view.fill(x0, x1, top - 0.8, top, lit)
    view.fill(x(4.4), x(96.6), top - 8.6, top - 3.4, tone(0.5, ground))           # the slot
    view.fill(x(4.4), x(96.6), top - 9.6, top - 8.4, lit)
    view.fill(x(33.0), x(69.0), top - 9.0, top - 0.9, tone(0.86, ground))         # the shutter
    view.path([(x(33.0), top - 3.2), (x(33.0), top - 0.7), (x(69.0), top - 0.7), (x(69.0), top - 3.2)], shade, 0.5)
    for t0, t1 in ((4.4, 33.0), (69.0, 96.6)):
        view.path([(x(t0), top - 3.3), (x(t1), top - 3.3)], tone(0.4, ground), 0.6)
    view.fill(x(33.0), x(69.5), z + 3.2, top - 10.0, tone(0.92, ground))           # the scoop, lit at its foot
    view.fill(x(33.0), x(69.5), z + 3.2, z + 7.0, lit)
    view.fill(x(33.0), x(69.5), top - 11.4, top - 9.8, shade)
    view.fill(x(76.0), x(88.0), z + 3.0, z + 9.4, shade, r=0.8)
    view.fill(x(76.6), x(87.4), z + 3.7, z + 8.9, lit, r=0.6)
    view.fill(x(16.0), x(21.0), z + 3.2, z + 5.2, dark)
    view.words(number, 4.6, sum(L.FLOPPIES["strip"]) / 2, z + 15.0, C["white"])


def door(view):
    """The CD door: its joint, the black ring with its words, FM TOWNS on the disc in its middle, the Compact Disc's mark."""
    outline = L.door_outline()
    view.path(outline + outline[:1], view.tone(0.42), 1.1)
    cx, cz = L.DISC
    view.dot(cx, cz, L.RING + 0.8, view.tone(1.22))
    view.dot(cx, cz, L.RING, C["ring"])
    view.path(around(cx, cz, L.RING - 1.0, 20.0, 88.0), (58, 62, 64), 0.7)        # the gloss along its edge
    view.dot(cx, cz, L.HUB + 0.7, (70, 74, 74))
    view.dot(cx, cz, L.HUB, C["hub"])
    view.name(54.8, 97.2, 145.0, 151.4, C["green"])
    view.round_words("FUJITSU PERSONAL COMPUTER", 4.1, (cx, cz), 49.0, (-80.5, -10.0), C["white"])
    solid = dreamcast_print.mask("compact_disc_logo.svg", 400)                     # its mark is moulded: an outline
    edge = ImageChops.subtract(solid, solid.filter(ImageFilter.MinFilter(13)))
    view.stamp(edge.resize((round(22.0 * view.sx), round(10.4 * view.sy)), Image.LANCZOS), 31.0, 89.4, view.tone(0.6))


def buttons(view):
    """VOLUME's pair and POWER, with their names and POWER's lamp."""
    white, key = C["white"], C["key"]
    view.words("VOLUME", 4.1, 73.4, 54.6, white, wide=16.2)
    view.words("POWER", 4.1, 119.8, 54.5, white, wide=14.0)
    view.dot(*L.LAMP, 1.6, view.tone(0.6))
    view.dot(*L.LAMP, 1.2, C["lit"])
    for a0, a1, b0, b1 in (L.VOLUME, L.POWER):
        view.fill(a0, a1, b0, b1, view.tone(0.5), r=(b1 - b0) / 2)
        view.fill(a0 + 0.7, a1 - 0.7, b0 + 0.6, b1 - 0.7, key, r=(b1 - b0) / 2 - 0.7)
        view.fill(a0 + 5.0, a1 - 5.0, b1 - 2.6, b1 - 1.5, tone(1.9, key), r=0.5)
    view.fill(72.2, 74.4, L.VOLUME[2] + 0.6, L.VOLUME[3] - 0.6, tone(0.55, key))
    for a, up in ((64.4, -1), (82.0, 1)):
        view.path([(a - 2.4, 46.3 - 1.2 * up), (a, 46.3 + 1.2 * up), (a + 2.4, 46.3 - 1.2 * up)], white, 0.6)


def controls(view):
    """The panel under the door: the CD sign, the meter, the buttons."""
    white, dark = C["white"], C["dark"]
    x0, x1, z0, z1 = L.PANEL
    view.path([(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)], view.tone(0.8), 0.5)
    x0, x1, z0, z1 = L.CD
    view.fill(x0, x1, z0, z1, view.tone(0.9))
    view.path([(x0, z0 + 0.4), (x0, z1), (x1, z1), (x1, z0 + 0.4)], C["lens"], 0.6)
    view.path([(x0, z0), (x1, z0)], dark, 0.5)
    view.words("CD", 5.4, (x0 + x1) / 2, z0 + 2.6, C["lens"])
    x0, x1, z0, z1 = L.METER
    view.fill(x0 - 0.4, x1 + 0.4, z0 - 0.3, z1 + 0.4, view.tone(0.7))
    view.fill(x0, x1, z0, z1, dark)
    middle = (z0 + z1) / 2
    view.shape([(55.4, middle), (58.6, middle + 1.3), (58.6, middle - 1.3)], C["blue"])
    view.shape([(130.2, middle), (127.0, middle + 1.3), (127.0, middle - 1.3)], C["blue"])
    view.words("MIN", 3.5, 51.4, middle, white, wide=6.3)
    view.words("MAX", 3.5, 134.8, middle, white, wide=7.4)
    buttons(view)


def jacks(view):
    """The front's foot: the microphone's slits, the keyboard's jack, MIC, PHONES, and the two ports."""
    white, dark = C["white"], C["dark"]
    for k in range(6):
        view.fill(15.4 + 2.15 * k, 16.5 + 2.15 * k, 31.5, 36.0, dark)
    view.words("KEYBOARD", 3.9, 20.7, 26.7, white, wide=21.3)
    view.words("MIC", 3.4, 41.0, 21.3, white, wide=6.0)
    view.words("PHONES", 3.4, 56.8, 21.1, white, wide=13.6)
    view.words("PAD & MOUSE", 4.1, 107.4, 26.8, white, wide=27.0)
    a, b = L.KEYBOARD_JACK
    view.dot(a, b, 7.4, view.tone(1.14))
    view.dot(a, b, 6.6, C["steel"])
    view.dot(a, b, 4.9, dark)
    for a, b in (L.MIC, L.PHONES):
        view.dot(a, b, 3.2, (150, 146, 128))
        view.dot(a, b, 1.7, (30, 28, 24))
    for a0, a1, b0, b1 in L.PORTS:
        view.fill(a0, a1, b0, b1, view.tone(0.8), r=1.6)
        view.fill(a0 + 0.6, a1 - 0.6, b0, b0 + 2.0, view.tone(1.16), r=0.9)
        view.fill(a0 + 1.6, a1 - 1.6, b0 + 2.2, b1 - 0.8, dark, r=0.6)
    a0, a1, b0, b1 = L.PORTS[1]                          # nothing's in the second: its cover, a plug's outline moulded in it
    view.fill(a0 + 1.7, a1 - 1.7, b0 + 2.3, b1 - 0.9, view.tone(1.1), r=0.6)
    a, b = (a0 + a1) / 2, (b0 + b1) / 2 + 0.8
    view.path([(a - 5.4, b + 2.4), (a + 5.4, b + 2.4), (a + 4.2, b - 2.4), (a - 4.2, b - 2.4), (a - 5.4, b + 2.4)], view.tone(0.82), 0.4)


def front():
    view = View("front", L.FRONT_BOX, "front")
    a0, a1, b0, _ = L.MAKER
    tall = (a1 - a0) / 2.049                              # the logo with its loops and its J's tail
    view.loops(L.lettering("fujitsu"), a0, b0 - 0.17 * tall, b0 + 0.83 * tall, C["white"], a1 - a0)
    s = L.FLOPPIES
    x0, x1, z0, z1 = s["inside"]
    view.fill(x0 - 1.0, x1 + 1.0, z0 - 1.0, z1 + 1.0, C["bay"])
    view.fill(x0, x1, z1 - 2.2, z1 + 1.0, C["dark"])
    view.fill(*s["strip"], z0 - 0.2, z1, C["dark"])
    for z, number in zip(s["z"], "01"):
        drive(view, z, number)
    view.path([(0.0, L.SEAM), (L.WIDE, L.SEAM)], view.tone(0.46), 0.9)
    view.path([(0.0, L.SEAM - 0.9), (L.WIDE, L.SEAM - 0.9)], view.tone(1.18), 0.7)
    a, b, r = L.OPEN
    view.dot(a, b, r + 1.3, view.tone(0.72))
    view.dot(a, b, r, C["key"])
    view.dot(a, b + 0.8, r - 2.4, tone(1.45, C["key"]))
    view.words("OPEN", 4.0, 112.2, b + 0.2, C["white"], wide=10.6)
    door(view)
    controls(view)
    jacks(view)
    return view


def side(name="side"):
    """A side: y back from the front, z up. The left one, seen from its own side, has FM TOWNS alone."""
    view = View(name, L.SIDE_BOX, "side")
    y0, y1, z0, z1, r = L.SIDE_PANEL
    line = view.tone(0.72)
    corners = ((y1 - r, z1 - r, 0), (y0 + r, z1 - r, 90), (y0 + r, z0 + r, 180), (y1 - r, z0 + r, 270))
    frame = [p for cy, cz, a in corners for p in around(cy, cz, r, a, a + 90, 6)]
    view.path([(y, z - 1.0) for y, z in frame + frame[:1]], view.tone(1.1), 1.0)
    view.path(frame + frame[:1], line, 1.2)
    view.name(*L.SIDE_NAME, C["green"])
    view.path([(0.0, L.SEAM), (y0, L.SEAM)], line, 1.2)
    if name == "side":
        a0, a1, b0, b1 = L.SPEAKER
        for i in range(121):
            view.dot(a0 + (a1 - a0) * (i % 11) / 10, b0 + (b1 - b0) * (i // 11) / 10, 1.05, view.tone(0.5))
        a, b, r = L.KNOB
        view.dot(a, b, r + 0.8, view.tone(0.8))
        view.dot(a, b, r, C["key"])
        view.dot(a - 1.5, b + 1.8, r - 4.5, tone(1.35, C["key"]))
        view.dot(*L.SCREW, view.tone(0.42))
        for k in range(5):
            view.path([(82.0 + 6.4 * k, 1.0), (84.0 + 6.4 * k, 11.0), (87.5 + 6.4 * k, 20.0)], view.tone(0.76), 1.3)
    return view


def top():
    """The tower from above: x across, y back."""
    view = View("top", L.TOP_BOX, "top")
    line, dark = view.tone(0.66), view.tone(0.36)
    view.path([(0.0, 43.0), (62.0, 43.0), (62.0, 56.0), (96.0, 56.0), (96.0, 43.0), (L.WIDE, 43.0)], line, 0.8)
    view.path([(74.0, 62.0), (85.0, 62.0)], dark, 1.4)
    for y in L.VENTS:
        view.fill(*L.VENTS_X, y - 1.2, y + 1.2, view.tone(0.5), r=1.1)
    x0, x1, y0, y1 = L.HANDLE
    view.path([(x0, y0), (x0, y1), (x1, y1)], line, 1.0)
    view.fill(x1, x1 + 3.0, y0 - 2.0, y1, dark)
    view.path([(55.0, 254.0), (55.0, 342.0)], line, 0.8)
    return view


def back():
    """The tower from behind; a is across it as it's seen from behind."""
    view = View("back", L.FRONT_BOX, "case")
    dark, steel = C["dark"], C["steel"]
    view.fill(4.0, 97.0, 146.0, 300.0, dark)
    for a0 in (8.0, 38.5, 69.0):
        view.fill(a0, a0 + 27.0, 149.0, 299.0, steel)
        for z in (156.0, 291.0):
            view.fill(a0 + 6.0, a0 + 21.0, z - 5.0, z + 5.0, tone(0.7, steel))
            view.dot(a0 + 13.5, z, 3.2, tone(1.2, steel))
    view.fill(102.0, 149.0, 290.0, 309.0, (176, 170, 158))
    view.fill(103.0, 147.0, 161.0, 284.0, tone(0.86, steel))
    for a0, a1, z0, z1, colour in ((108.0, 122.0, 222.0, 282.0, dark), (137.0, 146.0, 238.0, 274.0, dark), (112.0, 125.0, 174.0, 212.0, (36, 48, 120)),
                                   (128.0, 142.0, 106.0, 154.0, dark), (121.0, 140.0, 28.0, 94.0, dark)):
        view.fill(a0 - 2.4, a1 + 2.4, z0 - 2.4, z1 + 2.4, tone(1.1, steel), r=3.0)
        view.fill(a0, a1, z0, z1, colour, r=2.4)
        view.path([((a0 + a1) / 2, z0 + 4.0), ((a0 + a1) / 2, z1 - 4.0)], (120, 122, 118), 1.6)
    for k in range(11):                                  # the fan's vents
        z, short = 127.0 - 6.7 * k, 13.0 if k in (0, 10) else 0.0
        for a0, a1 in ((3.5 + short, 46.0), (51.0, 93.0 - short)):
            view.fill(a0, a1, z - 1.8, z + 1.8, dark, r=1.7)
    view.fill(39.0, 90.0, 39.0, 55.0, (150, 146, 136))
    view.fill(39.0, 88.0, 10.0, 34.0, dark, r=1.0)
    for k, colour in enumerate(((196, 192, 180), (156, 36, 32)) * 2):
        view.dot(104.0, 72.0 - 15.0 * k, 5.6, dark)
        view.dot(104.0, 72.0 - 15.0 * k, 3.6, colour)
    view.path([(0.0, 318.0), (L.WIDE, 318.0)], view.tone(0.6), 0.8)
    return view


# ---- The display ---------------------------------------------------------------------------------------------------------

def display():
    view = View("display", L.DISPLAY_BOX, "display_front")
    seam = L.DISPLAY["seam"]
    view.path([(a, seam - 1.0 + 4.0 * (a / 180.0) ** 2) for a in range(-180, 181, 12)], view.tone(0.5), 1.3)
    tall = 10.5
    view.loops(L.lettering("fujitsu"), -164.0, 326.0 - 0.17 * tall, 326.0 + 0.83 * tall, C["white"], 2.049 * tall)
    view.name(-165.0, -124.0, 52.0, 58.4, C["green"])
    a, b, w, h = L.SWITCH
    view.fill(a - w / 2 - 0.8, a + w / 2 + 0.8, b - h / 2 - 0.8, b + h / 2 + 0.8, view.tone(0.5), r=5.6)
    view.fill(a - w / 2, a + w / 2, b - h / 2, b + h / 2, C["key"], r=5.0)
    view.fill(a - 9.0, a + 9.0, b + 1.5, b + 2.8, tone(1.8, C["key"]), r=0.6)
    view.words("POWER", 5.0, a + 1.0, b + 9.5, C["white"], wide=17.0)
    view.dot(a - 11.5, b + 9.5, 1.5, C["lit"])
    return view


def display_side():
    """The display's side, y back from its front: the joint behind its bezel."""
    view = View("display_side", L.DISPLAY_SIDE_BOX, "display")
    view.path([(62.0, 38.0), (62.0, 345.0)], view.tone(0.62), 2.4)
    return view


# ---- The CD, the sign and the pad ----------------------------------------------------------------------------------

def disc(made_up):
    """The CD's label: the game's painting between a disc's clear middle and its rim, and its logo."""
    view = View("disc", L.CD_BOX, "disc")
    game = screens_print.made_up(*L.GAME, made_up)
    r0, r1 = L.CD_LABEL
    across = round(2 * r1 * view.sx)
    art = ImageOps.fit(game.keyart, (across, across), Image.LANCZOS, centering=(0.5, 0.45))
    art = ImageEnhance.Color(art).enhance(1.15)
    mask = Image.new("L", art.size, 0)
    d, m, hole = ImageDraw.Draw(mask), across / 2, r0 * view.sx
    d.ellipse([0, 0, across, across], fill=255)
    d.ellipse([m - hole, m - hole, m + hole, m + hole], fill=0)
    x, y = view.p(*view.at(-r1, r1))
    view.img.paste(art, (round(x), round(y)), mask)
    view.dot(0.0, 0.0, 17.0, tone(0.84, C["disc"]))
    view.dot(0.0, 0.0, 15.4, tone(0.94, C["disc"]))
    view.dot(0.0, 0.0, L.CD_HOLE, C["dark"])
    logo = game.logo.crop(game.logo.getbbox())
    k = min(82.0 * view.sx / logo.width, 34.0 * view.sy / logo.height)
    logo = logo.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS)
    x, y = view.p(*view.at(0.0, 36.0))
    view.img.alpha_composite(logo, (round(x - logo.width / 2), round(y - logo.height / 2)))
    return view


def dimmed(cd):
    """The CD as it looks behind the door's dark window."""
    view = View("dim", L.CD_BOX, "ring")
    small = cd.img.convert("RGB").resize(view.img.size, Image.LANCZOS)
    view.img.paste(Image.blend(Image.new("RGB", small.size, C["ring"]), small, 0.5), (0, 0))
    return view


def sign():
    """The CD sign lit: its frame, open at its foot, and its letters."""
    x0, x1, z0, z1 = L.CD
    view = View("sign", L.CD, "dark")
    lit = C["lit"]
    view.fill(x0, x1, z0, z1, (24, 60, 16))
    view.fill(x0, x1, z1 - 0.7, z1, lit)
    for a in (x0, x1 - 0.7):
        view.fill(a, a + 0.7, z0, z1, lit)
    view.words("CD", 5.6, (x0 + x1) / 2, z0 + 2.4, lit, face="arialbd.ttf")
    return view


def pad():
    view = View("pad", L.PAD_BOX, "pad")
    p, dark, white = L.PAD, C["pad_key"], C["white"]
    a, b = p["cross"]
    view.loops(L.lettering("fujitsu"), a - 17.0, b + 14.6, b + 22.4, tone(0.86, white), 16.0)
    view.dot(a, b, 13.4, view.tone(0.6))
    view.dot(a, b, 12.8, dark)
    for turn in (45, 135):                               # the disc's four arms, parted by thin lines
        dx, dy = 12.0 * math.cos(math.radians(turn)), 12.0 * math.sin(math.radians(turn))
        view.path([(a - dx, b - dy), (a + dx, b + dy)], tone(1.7, dark), 0.6)
    view.fill(p["select"][0] - 4.6, p["run"][0] + 4.6, p["select"][1] - 4.2, p["select"][1] + 4.2, view.tone(0.92), r=4.0)
    for name, text in (("select", "SELECT"), ("run", "RUN")):
        a, b = p[name]
        view.words(text, 3.6, a - (1.0 if name == "select" else 0.0), b + 6.2, white)
    for name in ("b", "a"):
        a, b = p[name]
        view.words(name.upper(), 4.6, a - 2.0, b + 9.0, white)
        view.dot(a, b, 6.4, view.tone(0.6))
    return view


def main():
    made_up, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    img = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    cd = disc(made_up)
    for view in (front(), side(), side("left"), top(), back(), display(), display_side(), cd, dimmed(cd), sign(), pad()):
        view.paste(img)
    draw = ImageDraw.Draw(img)
    for name, (x, y) in L.SWATCHES.items():
        draw.rectangle([x - 22, y - 22, x + 21, y + 21], fill=C[name])
    img.save(os.path.join(out, "fmtowns_print.png"))
    S.frame(0, made_up).save(os.path.join(out, "fmtowns_screen.png"))
    print("fmtowns_print.png, fmtowns_screen.png")


if __name__ == "__main__":
    main()
