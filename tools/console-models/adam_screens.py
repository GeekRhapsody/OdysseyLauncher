"""The Coleco ADAM card's screens, drawn with Pillow: the word processor the machine starts in, a made-up game's title and its play, and the
television's glass over them. adam_print.py makes the glass's still of the word processor, adam_video.py the card's video.

The word processor, SmartWRITER, is drawn after a photograph of a real one on Wikimedia Commons: the ruler with its stops, the page's gauge
at the left, the dark platen the words are typed on, and what the six Smart Keys do. The game is made up and drawn here: Pylon Patrol,
256 x 192 in the fifteen colours of the ADAM's video chip. A ship flies between pylons over a planet, shooting saucers, steered with the
controller's knob (adam_layout.py's GATES and SHOTS).
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adam_layout as L  # noqa: E402

BLACK, WHITE = (4, 5, 8), (244, 244, 244)
# The video chip's colours.
C = dict(k=BLACK, w=WHITE, g=(33, 200, 66), l=(94, 220, 120), b=(84, 85, 237), i=(125, 118, 252), r=(212, 82, 77), c=(66, 235, 245), m=(252, 85, 84),
         p=(255, 121, 120), y=(212, 193, 84), s=(230, 206, 128), d=(33, 176, 59), v=(201, 91, 186), a=(204, 204, 204))
PAGE, PLATEN, KEYS = (40, 190, 186), (52, 70, 68), (44, 92, 200)                             # the word processor's, as a television shows them

# Each character's seven rows, five dots a row, its left first (two hexadecimal digits a row).
GLYPHS = {
    "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E", "D": "1E11111111111E", "E": "1F10101E10101F", "F": "1F10101E101010",
    "G": "0E11101713110E", "H": "1111111F111111", "I": "0E04040404040E", "L": "1010101010101F", "M": "111B1515111111", "N": "11191513111111",
    "O": "0E11111111110E", "P": "1E11111E101010", "R": "1E11111E141211", "S": "0F10100E01011E", "T": "1F040404040404", "U": "1111111111110E",
    "V": "11111111110A04", "X": "11110A040A1111", "Y": "11110A04040404", "0": "0E11131519110E", "1": "040C040404040E", "2": "0E11010E10101F",
    "3": "0E11010601110E", "4": "02060A121F0202", "5": "1F101E0101110E", "6": "0E10101E11110E", "7": "1F010204080808", "8": "0E11110E11110E",
    "9": "0E11110F01010E", "/": "01020204080810", "-": "0000001F000000", " ": "00000000000000"}

SHIP = (".......ww.......", ".......ww.......", "......waaw......", "......waaw......", ".....waccaw.....", ".....waccaw.....", "....waaccaaw....",
        "..waaaaaaaaaaw..", "waaabaaaaaabaaaw", "wab..maaaam..baw", "w....m.mm.m....w", ".....r....r.....")
FLAME = ((5, "yy"), (9, "yy")), ((5, "mm"), (9, "mm"))
SAUCER = ("...llll...", "..lcccwl..", "vvvvvvvvvv", ".v.y.y.y..")
SMART = (("MARGIN/", "TAB/ETC"), ("SCREEN", "OPTIONS"), ("SEARCH",), ("HI-LITE",), ("HI-LITE", "ERASE"), ("SUPER/", "SUBSCR"))
NUMERALS = ("I", "II", "III", "IV", "V", "VI")
HORIZON, NEAR = 78, 172                         # the planet's edge, and the row the ship flies on


def write(img, x, y, words, ink, scale=1):
    """Words six dots a letter (four an I), their dots scale times as large, from (x, y)."""
    d = ImageDraw.Draw(img)
    for ch in words:
        first = 1 if ch == "I" else 0
        for row, bits in enumerate(bytes.fromhex(GLYPHS[ch])):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    a, b = x + (col - first) * scale, y + row * scale
                    d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=ink)
        x += (4 if first else 6) * scale


def middle(img, x, y, words, ink, scale=1):
    """Words about x."""
    write(img, round(x - (6 * len(words) - 2 * words.count("I") - 1) * scale / 2), y, words, ink, scale)


def sprite(img, rows, x, y, scale=1):
    """A picture of dots about (x, y), its foot there."""
    d, w, h = ImageDraw.Draw(img), len(rows[0]) * scale, len(rows) * scale
    for j, row in enumerate(rows):
        for i, dot in enumerate(row):
            if dot != ".":
                a, b = round(x - w / 2) + i * scale, round(y - h) + j * scale
                d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=C[dot])


# ---- The word processor ----------------------------------------------------------------------------------------------

def smart_writer():
    img = Image.new("RGB", L.PICTURE_PX, PAGE)
    d, (w, _) = ImageDraw.Draw(img), L.PICTURE_PX
    d.rectangle([0, 8, w, 18], fill=(60, 96, 92))                     # the ruler, a tab's stop every ten
    for k in range(64):
        d.rectangle([2 + 4 * k, 13, 2 + 4 * k, 16], fill=(84, 126, 120))
    for k in range(15):
        d.rectangle([7 + 17 * k, 9, 8 + 17 * k, 11], fill=(132, 160, 154))
    d.rectangle([21, 9, 23, 16], fill=WHITE)
    d.rectangle([218, 10, 220, 16], fill=C["r"])
    write(img, 4, 34, "1", PLATEN)
    d.rectangle([4, 43, 9, 124], fill=KEYS)                     # how far down the page the platen is
    for y in (48, 117):
        d.rectangle([3, y, 10, y + 2], fill=C["p"])
    d.rectangle([0, 134, w, 151], fill=PLATEN)
    d.rectangle([16, 138, 21, 139], fill=WHITE)
    d.rectangle([0, 152, w, 183], fill=KEYS)
    for k, (numeral, words) in enumerate(zip(NUMERALS, SMART)):
        x = 21.5 + 42.6 * k
        d.rectangle([x - 12, 152, x + 12, 159], fill=PLATEN)
        middle(img, x, 152, numeral, (150, 172, 166))
        for row, word in enumerate(words):
            middle(img, x, 163 + 9 * row, word, (84, 130, 214))
    return img


# ---- The game --------------------------------------------------------------------------------------------------------

def space():
    """The sky: stars, and a ringed planet low over the horizon."""
    img = Image.new("RGB", L.PICTURE_PX, BLACK)
    d, dice = ImageDraw.Draw(img), random.Random(9)
    for _ in range(54):
        x, y = dice.randrange(0, 254, 2), dice.randrange(12, HORIZON - 4, 2)
        d.rectangle([x, y, x + 1, y + 1], fill=C["i"] if dice.random() < 0.5 else C["a"])
    d.ellipse([176, 22, 212, 58], fill=C["v"])
    d.ellipse([182, 24, 200, 40], fill=C["p"])
    d.line([(162, 52), (226, 28)], fill=C["s"], width=4)
    return img


SPACE = space()


def down(near):
    """Where something stands on the ground, from the horizon (0) to the ship (1): its row, and how large it is."""
    size = 0.06 / (1.06 - near)
    return HORIZON + (NEAR - HORIZON) * size, size


def ground(img, f):
    """The planet: bands that come nearer, and lines running to the horizon."""
    d, (w, h) = ImageDraw.Draw(img), L.PICTURE_PX
    d.rectangle([0, HORIZON, w, h], fill=C["b"])
    rows = sorted(down((k + f / 10.0 % 1.0) / 12.0)[0] for k in range(12))
    for k, (a, b) in enumerate(zip([HORIZON] + rows, rows + [h])):
        if (k + int(f / 10.0)) % 2:
            d.rectangle([0, a, w, b], fill=(60, 62, 190))
    for k in range(-9, 10):
        d.line([(128 + k * 7, HORIZON), (128 + k * 74, h + 20)], fill=C["i"], width=2)
    d.rectangle([0, HORIZON - 2, w, HORIZON], fill=C["c"])


def pylons(img, f):
    """The gates ahead of the ship, the far ones first."""
    d = ImageDraw.Draw(img)
    for at, side in reversed(L.GATES[1:]):
        near = 1.0 - (at - f) / 46.0
        if not 0.0 < near < 1.03:
            continue
        y, size = down(near)
        for way, ink in ((-1, "y"), (1, "y")):
            x, wide, tall = 128 + (side + way * 40.0) * size, max(1.0, 7.0 * size), 66.0 * size
            d.rectangle([x - wide, y - tall, x + wide, y], fill=C[ink])
            for k in range(1, 4):
                d.rectangle([x - wide, y - tall * k / 4 - tall / 16, x + wide, y - tall * k / 4], fill=C["r"])


def burst(img, x, y, since):
    d = ImageDraw.Draw(img)
    for k in range(10):
        a, r = math.radians(36 * k), 3 + 2.2 * since
        d.rectangle([x + r * math.cos(a) - 1, y + r * math.sin(a) - 1, x + r * math.cos(a) + 1, y + r * math.sin(a) + 1], fill=C["wymr"[since // 3 % 4]])


def play(f):
    img = SPACE.copy()
    ground(img, f)
    pylons(img, f)
    d, x = ImageDraw.Draw(img), 128 + L.steer(f)
    for k, shot in enumerate(L.SHOTS):                          # each brings a saucer down
        aim, high = 128 + L.steer(shot), HORIZON - 14 + 6 * math.sin(k)
        since = f - shot - 5
        if -22 < since < 0:
            sprite(img, SAUCER, aim + since * (2.2 if k % 2 else -2.2), high + 4, 2)
        elif 0 <= since < 12:
            burst(img, aim, high, since)
        if 0 <= f - shot < 5:
            for way in (-1, 1):
                d.line([(x + way * 12, NEAR - 12), (aim, high)], fill=C["w"], width=2)
    sprite(img, SHIP, x, NEAR, 2)
    for col, dots in FLAME[f // 2 % 2]:
        d.rectangle([x - 16 + 2 * col, NEAR, x - 13 + 2 * col, NEAR + 4], fill=C[dots[0]])
    passed = sum(at <= f for at, _ in L.GATES[1:])
    d.rectangle([0, 0, 256, 10], fill=BLACK)
    write(img, 6, 2, f"SCORE {passed * 500 + sum(f > s + 5 for s in L.SHOTS) * 250:05d}", C["s"])
    write(img, 112, 2, f"GATES {passed}", C["l"])
    write(img, 206, 2, "SHIPS 3", C["c"])
    return img


def title(n):
    """The game's title over the planet, and what to press."""
    img = SPACE.copy()
    ground(img, n)
    for y, words, ink, shade in ((14, "PYLON", "s", "r"), (54, "PATROL", "c", "b")):
        for shift, colour in ((4, BLACK), (2, C[shade]), (0, C[ink])):
            middle(img, 128 + shift, y + shift, words, colour, 5)
    sprite(img, SHIP, 128, 156, 3)
    ImageDraw.Draw(img).rectangle([0, 172, 256, 192], fill=BLACK)
    if n // 8 % 2 == 0 or L.LOADED + n >= L.START:
        middle(img, 128, 179, "PRESS FIRE", C["w"])
    return img


# ---- The glass -------------------------------------------------------------------------------------------------------

def shown(f):
    """The picture at a frame of the clip, and the colour round it."""
    if f < L.RESET[0] + 5 or f >= L.RESTART:
        return smart_writer(), PAGE
    if f < L.LOADED or f >= L.RESET[1] + 2:
        return Image.new("RGB", L.PICTURE_PX, BLACK), BLACK
    return (title(f - L.LOADED) if f < L.GAME else play(min(f, L.OVER + 4))), BLACK


def screen(f):
    """The television's glass (SCREEN_PX) at a frame of the clip: a tube's soft dots, darker towards its corners, its black a lit room's
    dark grey, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    picture, border = shown(f)
    image = Image.new("RGB", L.FRAME_PX, border)
    image.paste(picture, L.PICTURE_AT)
    image = image.resize(size, Image.NEAREST).filter(ImageFilter.GaussianBlur(0.7))
    image = Image.blend(image, Image.new("RGB", size, (112, 116, 116)), 0.1)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.03, h * 0.04, w * 0.97, h * 0.96], radius=w * 0.08, fill=255)
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.35), edge.filter(ImageFilter.GaussianBlur(w * 0.05)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=16)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
