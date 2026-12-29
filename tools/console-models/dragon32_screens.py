"""The Dragon 32 and Tano Dragon cards' screens, drawn with Pillow: the start-up message, a cartridge's game (its title and its
play), and the television's glass over them. dragon32_print.py makes the glass's stills of the start-up screen, dragon32_video.py
the cards' videos. Both games are made up: the Dragon 32's is Odyssey, drawn here, the Tano's Ghoulish Gus, one of
tools/made-up-games's (its logo from there, the rest drawn here).

The words are each machine's own: the manual gives the Dragon 32's, Dragon Data's listing of its BASIC the Dragon 64's, which the
Tano is. The video chip (a Motorola 6847) writes in capitals, 32 columns by 16 rows, dark on green in a black border, a black
block flashing for the cursor. Its colours (VDG) are MAME's, worked out from the chip's voltages, and its characters (GLYPHS) are
drawn by eye after a picture of its set.

Odyssey is in the mode a British set showed in colour: 128 x 192 in green, yellow, blue and red, its border green, as in Dragon
Data's own photographs. Ghoulish Gus is in the one American games were drawn for: 256 x 192 in black and white, where an NTSC set
shows alternate dots as blue or orange, so 128 x 192 in four colours, its border white. Both draw dots two across.
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dragon32_layout as L  # noqa: E402
import screens_print as made  # noqa: E402
from retro_pc_layout import phase  # noqa: E402

VDG = dict(g=(48, 210, 0), y=(193, 229, 0), b=(76, 58, 180), r=(154, 50, 54), w=(214, 220, 200), k=(12, 14, 10), dark=(0, 124, 0))
NTSC = dict(k=VDG["k"], w=(236, 238, 232), b=(60, 98, 250), o=(255, 124, 34))

# Each character's seven rows, five dots a row, its left first (two hexadecimal digits a row).
GLYPHS = {
    "A": "040A11111F1111", "B": "1E09090E09091E", "C": "0E11101010110E", "D": "1E09090909091E", "E": "1F10101E10101F",
    "F": "1F10101E101010", "G": "0F10101311110F", "H": "1111111F111111", "I": "0E04040404040E", "K": "11121418141211",
    "L": "1010101010101F", "M": "111B1515111111", "N": "11191513111111", "O": "1F11111111111F", "P": "1E11111E101010",
    "R": "1E11111E141211", "S": "0E11080402110E", "T": "1F040404040404", "U": "1111111111110E", "V": "1111110A0A0404",
    "Y": "11110A04040404", "0": "0C12121212120C", "1": "040C040404040E", "2": "0E11010E10101F", "3": "0E11010601110E",
    "4": "02060A1F020202", "5": "1F101E0101110E", "6": "0E10101E11110E", "7": "1F010204081010", "8": "0E11110E11110E",
    "9": "0E11110F01010E", "(": "02040808080402", ")": "08040202020408", ".": "00000000000C0C", " ": "00000000000000"}

BANNERS = {"dragon32": ("(C) 1982 DRAGON DATA LTD", "16K BASIC INTERPRETER 1.0", "(C) 1982 BY MICROSOFT", "", "OK"),
           "tanodragon": ("(C) 1983 DRAGON DATA LTD", "16K BASIC INTERPRETER 1.0", "(C) 1983 BY MICROSOFT", "", "OK")}

# The sprites, a letter a block (BLOCK dots) of a colour.
SHIP = ("rr..........", "rrr...rr....", "yrrrrrbbrr..", "yyrrrrbbrrrr", "yrrrrrrrrr..", "rrr..rr.....", "rr..........")
SAUCER = ("...yyyy...", "..ybyyby..", "bbbbbbbbbb", ".byybbyyb.", "..b....b..")
ROCK = ("..bbbb..", ".bbyybbb", "bbyybbbb", "bbbbbbyb", ".bbbbbb.", "..bbb...")
GHOST = (".....wwww...", "....wwwwww..", "oo.wwwwkwkw.", ".ooowwwkwkw.", "..ooooooooo.", "oooowwwwwww.", "..wwwwwwww..",
         ".wwwwwww....", "www..ww.....")
BAT = (("oo......oo", "ooo.oo.ooo", ".oooooooo.", "...o.wo...", "...oooo..."),
       ("..........", "...o..o...", ".oooooooo.", "ooooowoooo", "oo.oooo.oo"))
PUMPKIN = ("...bb...", ".oooooo.", "ookookoo", "oooooooo", "okkkkkko", ".oooooo.")
BLOCK = (4, 3)

CLIMB = 3.4                                      # how far the keys take the hero a frame
HERO_X, REACH, DRIFT = 26, 10, 2.6               # where it flies; a shot's frames to what it hits; what comes at it a frame


def plain(colour):
    return Image.new("RGB", L.PICTURE_PX, colour)


def write(img, x, y, words, ink, scale=(1, 1)):
    """Words in 8 x 12 cells, their dots scale times as large, the first cell's corner at (x, y)."""
    d, (sx, sy) = ImageDraw.Draw(img), scale
    for k, ch in enumerate(words):
        for row, bits in enumerate(bytes.fromhex(GLYPHS[ch])):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    a, b = x + (k * 8 + col + 2) * sx, y + (row + 3) * sy
                    d.rectangle([a, b, a + sx - 1, b + sy - 1], fill=ink)


def prompt(kind, cursor=True):
    img = plain(VDG["g"])
    for row, line in enumerate(BANNERS[kind]):
        write(img, 0, 12 * row, line, VDG["dark"])
    if cursor:
        ImageDraw.Draw(img).rectangle([0, 60, 7, 71], fill=VDG["k"])
    return img


def sprite(img, rows, x, y, colours, block=BLOCK):
    d, (w, h) = ImageDraw.Draw(img), block
    for j, row in enumerate(rows):
        for i, dot in enumerate(row):
            if dot != ".":
                a, b = 2 * round(x / 2) + i * w, round(y) + j * h
                d.rectangle([a, b, a + w - 1, b + h - 1], fill=colours[dot])


def hills(img, f, colour, high, speed):
    """A ridge scrolling past along the foot of the picture."""
    d = ImageDraw.Draw(img)
    for x in range(0, L.PICTURE_PX[0], 4):
        at = (x + int(f * speed)) / 256 * 2 * math.pi
        top = round((high + 12 * math.sin(at) + 7 * math.sin(3 * at + 1)) / 4) * 4
        d.rectangle([x, L.PICTURE_PX[1] - top, x + 3, L.PICTURE_PX[1]], fill=colour)


# ---- The games -------------------------------------------------------------------------------------------------------

def hero_y(f):
    """The hero's height: the arrow keys take it up and down."""
    y = 92.0
    for spans, way in ((L.UP, -1), (L.DOWN, 1)):
        y += sum(way * CLIMB * min(L.HELD, max(0, f - start)) for start in spans)
    return y


def foes():
    """What each shot hits: (when, where across, how high), in its path."""
    return [(start + REACH, 176 + 12 * (k % 3), hero_y(start) + 4) for k, start in enumerate(L.FIRE)]


FOES = foes()


def burst(img, x, y, age, inks):
    d = ImageDraw.Draw(img)
    for k in range(10):
        a, r = math.radians(36 * k + 11), 5 + 3.4 * age
        u, v = 2 * round((x + 18 + r * math.cos(a)) / 2), round(y + 8 + r * math.sin(a))
        d.rectangle([u, v, u + 5, v + 4], fill=inks[min(2, age // 3)])


def flying(img, f, draw, inks):
    """What comes at the hero until its shot gets there, and what's left of it then."""
    for k, (when, x, y) in enumerate(FOES):
        if f < when:
            draw(img, x + (when - f) * DRIFT, y, k)
        elif f < when + 9:
            burst(img, x, y, f - when, inks)


def shots(img, f, ink):
    d = ImageDraw.Draw(img)
    for start, (when, x, _) in zip(L.FIRE, FOES):
        if start <= f < when:
            at = 2 * round((HERO_X + 46 + (x - HERO_X - 46) * phase(f, start, when)) / 2)
            y = round(hero_y(start)) + 9
            d.rectangle([at, y, at + 13, y + 3], fill=ink)


def score(f):
    return sum(f >= when for when, _, _ in FOES)


def odyssey_title(n):
    """The Dragon 32's game's title: its name, a ringed planet, and what to press."""
    img = plain(VDG["g"])
    d = ImageDraw.Draw(img)
    for x, y, size in ((22, 84, 5), (44, 112, 3), (214, 66, 5), (228, 108, 3), (30, 160, 3), (200, 160, 3)):
        d.rectangle([x, y, x + size, y + size - 1], fill=VDG["y"])
    write(img, 12, 4, "ODYSSEY", VDG["b"], (4, 5))
    write(img, 8, 0, "ODYSSEY", VDG["r"], (4, 5))
    ring = lambda a: (128 + 62 * math.cos(a), 92 + 13 * math.sin(a) - 10 * math.cos(a))  # noqa: E731
    d.line([ring(math.pi + math.pi * k / 30) for k in range(31)], fill=VDG["y"], width=5)
    d.ellipse([98, 62, 158, 122], fill=VDG["b"])
    d.line([ring(math.pi * k / 30) for k in range(31)], fill=VDG["y"], width=5)
    if n // 8 % 2 == 0 or L.ON + 4 + n >= L.START:
        write(img, 36, 124, "PRESS SPACE", VDG["r"], (2, 2))
    return img


def odyssey(f):
    """Its play: the red ship over blue hills, saucers and rocks coming at it."""
    img = plain(VDG["g"])
    d, dice = ImageDraw.Draw(img), random.Random(32)
    for k in range(16):
        x, y = (dice.randrange(256) - int(f * 1.2)) % 256 // 2 * 2, 26 + dice.randrange(116)
        d.rectangle([x, y, x + 3, y + 2], fill=VDG["y"])
    hills(img, f, VDG["b"], 34, 2.0)
    flying(img, f, lambda im, x, y, k: sprite(im, ROCK if k % 3 == 2 else SAUCER, x, y, VDG), (VDG["y"], VDG["r"], VDG["b"]))
    shots(img, f, VDG["r"])
    sprite(img, SHIP, HERO_X, hero_y(f), VDG)
    write(img, 0, -1, "SCORE", VDG["b"], (2, 1))
    write(img, 92, -1, f"{score(f) * 50:04d}", VDG["r"], (2, 1))
    write(img, 184, -1, "UP 3", VDG["b"], (2, 1))
    return img


def fairground(img, f):
    """A white moon, a big wheel turning behind the hills and pumpkins passing along them."""
    d = ImageDraw.Draw(img)
    d.ellipse([184, 24, 232, 72], fill=NTSC["w"])
    cx, cy = 150 - (f - L.GAME) * 0.35, 128
    d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], outline=NTSC["b"], width=4)
    for k in range(6):
        a = math.radians(60 * k + f * 1.5)
        x, y = cx + 38 * math.cos(a), cy + 38 * math.sin(a)
        d.line([(cx, cy), (x, y)], fill=NTSC["b"], width=3)
        d.rectangle([x - 5, y, x + 4, y + 7], fill=NTSC["o"])
    hills(img, f, NTSC["b"], 30, 2.0)
    for k in range(3):
        sprite(img, PUMPKIN, (k * 118 + 330 - f * 2.0) % 354 - 44, 170, NTSC)


def gus_title(n, logo):
    img = plain(NTSC["k"])
    hills(img, n, NTSC["b"], 34, 0.0)
    for k in (0, 1):
        sprite(img, PUMPKIN, 34 + 156 * k, 166, NTSC)
    img.paste(logo, (0, 0), logo.convert("L").point(lambda v: 255 if v > 40 else 0))
    sprite(img, GHOST, 104, 92 + 5 * math.sin(n * 0.16), NTSC)
    if n // 8 % 2 == 0 or L.ON + 4 + n >= L.START:
        write(img, 36, 124, "PRESS SPACE", NTSC["w"], (2, 2))
    return img


def gus(f):
    """The Tano's game's play: Gus over the fairground, saying boo to the bats."""
    img = plain(NTSC["k"])
    fairground(img, f)
    flying(img, f, lambda im, x, y, k: sprite(im, BAT[(f // 5 + k) % 2], x, y, NTSC), (NTSC["w"], NTSC["o"], NTSC["b"]))
    shots(img, f, NTSC["w"])
    sprite(img, GHOST, HERO_X, hero_y(f) - 4, NTSC)
    write(img, 0, -1, "SCORE", NTSC["w"], (2, 1))
    write(img, 92, -1, f"{score(f) * 50:04d}", NTSC["o"], (2, 1))
    write(img, 184, -1, "UP 3", NTSC["w"], (2, 1))
    return img


class Screens:
    """A machine's screens through the clip."""

    def __init__(self, kind, made_up_dir):
        self.kind = kind
        if kind == "tanodragon":                                # Gus's logo in the four colours, over black
            logo = made.made_up("Ghoulish Gus (Europe)", "megadrive", made_up_dir).logo
            half = (L.PICTURE_PX[0] // 2, L.PICTURE_PX[1])
            page = Image.new("RGBA", half, (0, 0, 0, 255))
            page.alpha_composite(logo.resize((116, 72), Image.LANCZOS), (6, 10))
            palette = ["#%02X%02X%02X" % c for c in ((0, 0, 0), NTSC["w"], NTSC["b"], NTSC["o"])]
            self.logo = made.native(page.convert("RGB"), half, palette).resize(L.PICTURE_PX, Image.NEAREST)

    def shown(self, f):
        """The picture at a frame of the clip, and its border."""
        since = f - L.ON_2 if f >= L.ON_2 else f                # the cursor on as the clip starts again
        if f < L.OFF or f >= L.ON_2 + 3:
            return prompt(self.kind, cursor=since // 8 % 2 == 0), VDG["k"]
        if f < L.ON + 4 or f >= L.OFF_2:
            return None, None
        odyssey_kind = self.kind == "dragon32"
        border = VDG["g"] if odyssey_kind else VDG["w"]
        if f < L.GAME:
            n = f - L.ON - 4
            return (odyssey_title(n) if odyssey_kind else gus_title(n, self.logo)), border
        return (odyssey(f) if odyssey_kind else gus(f)), border

    def frame(self, f):
        return glass(*self.shown(f))


def glass(shown, border):
    """The television's glass (SCREEN_PX) with a picture on it in its border, or dark: a tube's soft dots, darker towards its
    corners, its black a lit room's dark grey, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    image = Image.new("RGB", L.FRAME_PX, border or VDG["k"])
    if shown:
        image.paste(shown, L.PICTURE_AT)
    image = image.resize(size, Image.NEAREST).filter(ImageFilter.GaussianBlur(0.7))
    image = Image.blend(image, Image.new("RGB", size, (112, 118, 116)), 0.13)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.03, h * 0.04, w * 0.97, h * 0.96], radius=w * 0.1, fill=255)
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.35), edge.filter(ImageFilter.GaussianBlur(w * 0.05)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=18)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
