"""The TRS-80 card's screens, drawn with Pillow: Level II BASIC and a cassette's loading, the made-up game, Odyssey, and the display's
glass over them. trs80_print.py makes the glass's still of the start-up screen, trs80_video.py the card's video.

The TRS-80 shows 64 x 16 characters of 6 x 12 dots, or graphics of 128 x 48 blocks, two across and three down in a character, in one
colour: its display's tube is black and white and glows a pale blue, as photographs of two running ones show, one with the whole
character set on it (Commons). At its start Level II asks MEMORY SIZE?, and after ENTER prints its name and READY
(electrickery's description of the machine). While a cassette loads an asterisk blinks at the screen's top right.

The characters (GLYPHS) are drawn by eye after that photograph. The game's shapes are whole blocks, as the machine's are.
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trs80_layout as L  # noqa: E402
from retro_pc_layout import phase  # noqa: E402

GLOW = (188, 230, 246)

# Each character's seven rows, five dots a row, its left first (two hexadecimal digits a row).
GLYPHS = {
    "A": "040A11111F1111", "B": "1E09090E09091E", "C": "0E11101010110E", "D": "1E09090909091E", "E": "1F10101E10101F", "F": "1F10101E101010",
    "G": "0F10101311110F", "H": "1111111F111111", "I": "0E04040404040E", "K": "11121418141211", "L": "1010101010101F", "M": "111B1515111111",
    "N": "11191513111111", "O": "1F11111111111F", "P": "1E11111E101010", "R": "1E11111E141211", "S": "0E11100E01110E", "T": "1F040404040404",
    "U": "1111111111110E", "V": "1111110A0A0404", "Y": "11110A04040404", "Z": "1F01020408101F", "0": "0E11131519110E", "1": "040C040404040E",
    "2": "0E11010E10101F", "3": "0E11010601110E", "4": "02060A121F0202", "5": "1F101E0101110E", "6": "0608101E11110E", "7": "1F010204080808",
    "8": "0E11110E11110E", "9": "0E11110F01020C", "?": "0E110102040004", ">": "08040201020408", "*": "0415150E151504", "_": "0000000000001F",
    " ": "00000000000000"}

BANNER = ["MEMORY SIZE? ", "RADIO SHACK LEVEL II BASIC", "READY"]


def write(img, col, row, words):
    """Words in the characters' cells, from a column and a row of the 64 x 16."""
    for k, ch in enumerate(words):
        for down, bits in enumerate(bytes.fromhex(GLYPHS[ch])):
            for across in range(5):
                if bits >> (4 - across) & 1:
                    img.putpixel(((col + k) * 6 + across, row * 12 + 2 + down), 255)


def page(lines, cursor=True, star=None):
    """A screen of BASIC: its lines, the cursor after the last one, and a loading cassette's asterisks (star: whether the second shows)."""
    img = Image.new("L", L.PICTURE_PX, 0)
    for row, words in enumerate(lines):
        write(img, 0, row, words)
    if cursor:
        write(img, len(lines[-1]), len(lines) - 1, "_")
    if star is not None:
        write(img, 62, 0, "**" if star else "*")
    return img


# ---- The game --------------------------------------------------------------------------------------------------------

SHIP = ("##........", ".####.....", "##########", ".####.....", "##........")
ROCK = (".####.", "######", "######", ".####.")
BIG = {"O": ("####", "#..#", "#..#", "#..#", "####"), "D": ("###.", "#..#", "#..#", "#..#", "###."), "Y": ("#..#", "#..#", "####", ".##.", ".##."),
       "S": ("####", "#...", "####", "...#", "####"), "E": ("####", "#...", "###.", "#...", "####")}
CLIMB = 0.62
ROCKS = [(0.02, 9), (0.18, 30), (0.34, 5), (0.50, 22), (0.64, 34), (0.80, 13)]     # when each comes on, and how far down (blocks)


def block(img, x, y, w=1, h=1):
    """Some of the 128 x 48 blocks, lit."""
    if x + w > 0 and x < 128:
        ImageDraw.Draw(img).rectangle([x * 3, y * 4, (x + w) * 3 - 1, (y + h) * 4 - 1], fill=255)


def stamp(img, rows, x, y, wide=1, high=1):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "#":
                block(img, x + i * wide, y + j * high, wide, high)


def stars(img, scroll, seed=80, foot=40):
    dice = random.Random(seed)
    for k in range(16):
        x, y, speed = dice.randrange(128), dice.randrange(5, foot), (0.3, 0.6, 1.0)[k % 3]
        block(img, round(x - scroll * speed) % 128, y)


def planet(img, x, y, r):
    """A ringed planet: its bands lit and dark, its ring across it. A block is about 2.2 times as tall as it's wide."""
    for j in range(-r, r + 1):
        half = math.sqrt(r * r - j * j) * 2.2
        if j % 3 != 1:
            block(img, round(x - half), y + j, round(2 * half) + 1)
    for i in range(-round(r * 3.6), round(r * 3.6) + 1):
        up = round(-i * 0.16)
        if abs(i) > r * 2.3 or up > 0:
            block(img, round(x + i), y + up)


def title(t, prompt=True):
    """The game's title, t from 0 to 1 while it shows."""
    img = Image.new("L", L.PICTURE_PX, 0)
    stars(img, 26 * t)
    for k, ch in enumerate("ODYSSEY"):
        stamp(img, BIG[ch], 5 + 17 * k, 4, 3, 2)
    planet(img, 92, 28, 7)
    stamp(img, SHIP, round(10 + 18 * t), 24, 2, 2)
    if prompt:
        write(img, 21, 14, " ".join("PRESS SPACE"))
    return img


def held(f, spans):
    return any(a <= f < b for a, b in spans)


def flight():
    """Where the ship is at each frame of the game, steered by the arrow keys the clip presses."""
    out, x, y = {}, 12.0, 20.0
    for f in range(L.GAME, L.OFF + 1):
        x = min(46.0, max(4.0, x + 1.0 * (held(f, L.RIGHT) - held(f, L.LEFT))))
        y = min(33.0, max(5.0, y + CLIMB * (held(f, L.DOWN) - held(f, L.UP))))
        out[f] = (x, y)
    return out


FLIGHT = flight()


def game(f):
    """The game at a frame of the clip: the ship among rocks, a planet going by over the ground."""
    img = Image.new("L", L.PICTURE_PX, 0)
    n = f - L.GAME
    stars(img, 1.1 * n)
    planet(img, round(122 - 0.4 * n), 15, 6)
    for when, y in ROCKS:
        stamp(img, ROCK, round(134 - (n - when * (L.OFF - L.GAME)) * 2.4), y, 2, 1)
    x, y = FLIGHT[f]
    stamp(img, SHIP, round(x), round(y), 2, 1)
    if n % 4 < 2:                                               # its engine
        block(img, round(x) - 4, round(y) + 2, 3)
    for k in range(0, 128, 2):                                  # the ground
        up = round(2 + 1.6 * math.sin((k + 2 * n) * 0.12))
        block(img, k, 47 - up, 2, 1 + up)
    write(img, 1, 0, "SCORE %05d" % (n * 10))
    write(img, 55, 0, "SHIPS 3")
    return img


# ---- Through the clip ------------------------------------------------------------------------------------------------

def shown(f):
    """The picture at a frame of the clip, or None while it's switched off."""
    if L.OFF <= f < L.SIZE:
        return None
    if L.SIZE <= f < L.ENTER3 + 2:
        return page(BANNER[:1], cursor=(f - L.SIZE) // 8 % 2 == 0)
    if f < L.TITLE or f >= L.ENTER3:
        lines = BANNER + [">"]
        if f >= L.ENTER3:
            return page(lines, cursor=(f - L.ENTER3) // 8 % 2 == 0)
        lines[-1] += "".join(key.upper() for key, at in L.COMMAND if f >= at + 2)
        if f < L.ENTER + 2:
            return page(lines, cursor=(f + L.LENGTH - L.ENTER3) // 8 % 2 == 0)
        if f < L.LOADED:
            return page(lines, False, None if f < L.LOADING else (f - L.LOADING) // 6 % 2 == 0)
        lines += ["READY", ">" + "".join(key.upper() for key, at in L.RUN if f >= at + 2)]
        return page(lines, f < L.ENTER2 + 2, True)
    if f < L.GAME:
        return title(phase(f, L.TITLE, L.GAME), f >= L.START or (f - L.TITLE) // 5 % 2 == 0)
    return game(f)


def glass(picture):
    """The display's glass (SCREEN_PX) with a picture on it, or dark: a tube's soft dots and their glow, its black a lit room's grey,
    darker towards its corners, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    glow = Image.new("L", size, 0)
    if picture:
        a, b, c, d = L.PICTURE_BOX
        big = picture.resize((picture.width * 4, picture.height * 6), Image.NEAREST)
        glow.paste(big.resize((c - a, d - b), Image.LANCZOS), (a, b))
        soft = glow.filter(ImageFilter.GaussianBlur(5.0)).point(lambda v: v * 0.22)
        glow = Image.composite(glow, soft, glow)
    base = Image.new("RGB", size, (34, 50, 54))
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.03, h * 0.04, w * 0.97, h * 0.96], radius=w * 0.1, fill=255)
    base = Image.composite(base, Image.new("RGB", size, (20, 28, 31)), edge.filter(ImageFilter.GaussianBlur(w * 0.05)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=20)
    base = Image.composite(Image.new("RGB", size, (255, 255, 255)), base, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
    return Image.composite(Image.new("RGB", size, GLOW), base, glow)


def screen(f):
    """The glass at a frame of the clip."""
    return glass(shown(f))


def still():
    return screen(0)
