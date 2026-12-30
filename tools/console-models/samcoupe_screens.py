"""The SAM Coupé card's screens, drawn with Pillow: the start-up screen, a made-up game's title and its play, and the monitor's glass over
them. samcoupe_print.py makes the glass's still of the start-up screen, samcoupe_video.py the card's video.

The start-up screen is the machine's own (512K, as a video of a real one shows it): the ROM's fourteen stripes, dark then bright, over its
two lines. The game is made up and drawn here: Tinpot Tower, 256 x 192 in sixteen of the machine's 128 colours, as its mode 4 has them. A
tin robot runs, jumps and climbs after the tower's cogs, played with the cursor keys and the space bar (samcoupe_layout.py's PLAYED).
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import samcoupe_layout as L  # noqa: E402

BLACK, WHITE = (6, 6, 8), (246, 250, 238)
THIN = (132, 136, 130)                          # white for lines a dot thick, which a video breaks into specks in the grid
DARK, BRIGHT = 146, 220                         # a stripe's level in the start-up screen's two sets
STRIPES = [(0, 0, 1), (1, 0, 0), (1, 0, 1), (0, 1, 0), (0, 1, 1), (1, 1, 0), (1, 1, 1)]
# The game's colours, each a mix of the machine's eight levels.
C = dict(k=BLACK, w=WHITE, n=(24, 28, 84), i=(48, 60, 146), b=(72, 146, 236), c=(120, 226, 240), r=(224, 58, 48), m=(140, 32, 46), o=(246, 146, 40),
         y=(252, 222, 72), g=(64, 184, 72), d=(26, 104, 56), s=(170, 180, 190), t=(104, 112, 130), p=(206, 92, 170), f=(250, 196, 150))

# Each character's seven rows, five dots a row, its left first (two hexadecimal digits a row).
GLYPHS = {
    "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E", "D": "1E11111111111E", "E": "1F10101E10101F", "G": "0E11101713110E",
    "H": "1111111F111111", "I": "0E04040404040E", "K": "11121418141211", "L": "1010101010101F", "M": "111B1515111111", "N": "11191513111111",
    "O": "0E11111111110E", "P": "1E11111E101010", "R": "1E11111E141211", "S": "0F10100E01011E", "T": "1F040404040404", "U": "1111111111110E",
    "V": "111111110A0A04", "W": "1111111515150A", "Y": "11110A04040404", "0": "0E11131519110E", "1": "040C040404040E", "2": "0E11010E10101F",
    "3": "0E11010601110E", "4": "02060A121F0202", "5": "1F101E0101110E", "6": "0E10101E11110E", "7": "1F010204080808", "8": "0E11110E11110E",
    "9": "0E11110F01010E", "o": "00000E1111110E", "u": "0000111111110F", "p": "00001E11111E10", "e": "02040E111F100E",
    "@": "0E15171517150E", " ": "00000000000000"}

ROBOT = ("...oo...", "..ssss..", ".swkwks.", ".ssssss.", "..tttt..", ".rrrrrr.", "srwrrwrs", "s.rrrr.s", "..tttt..")
LEGS = (("..s..s..", "..s..s..", ".kk..kk."), (".s....s.", "s......s", "kk....kk"), ("...ss...", "..s.s...", "..kk.kk."))
CRAWLER = ((".pppp.", "pwpwpp", "pppppp", "k.kk.k"), (".pppp.", "pwpwpp", "pppppp", ".k..k."))
COG = (("..yy..", "yyooyy", ".okko.", ".okko.", "yyooyy", "..yy.."), (".y..y.", "yyoooy", ".okko.", ".okko.", "yoooyy", ".y..y."))
DOTS = 2                                        # a sprite's dots, in the picture's

FLOORS = ((168, 0, 256), (120, 40, 256), (72, 0, 216))          # each floor's top, and its ends
LADDERS = ((214, 120, 168),)                                    # each ladder's left edge, its top and its foot
COGS = [(62, 157), (100, 142), (134, 157), (166, 142), (196, 157), (180, 109), (150, 94), (124, 109), (98, 109), (52, 94)]


def write(img, x, y, words, ink, scale=1, step=8):
    """Words in cells step dots wide, their dots scale times as large, the first cell's corner at (x, y)."""
    d = ImageDraw.Draw(img)
    for k, ch in enumerate(words):
        for row, bits in enumerate(bytes.fromhex(GLYPHS[ch])):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    a, b = x + (k * step + col) * scale, y + row * scale
                    d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=ink)


def middle(img, y, words, ink, scale=1, step=8):
    write(img, round((L.PICTURE_PX[0] - (len(words) * step - (step - 5)) * scale) / 2), y, words, ink, scale, step)


def sprite(img, rows, x, y, scale=DOTS, flip=False):
    d = ImageDraw.Draw(img)
    for j, row in enumerate(rows):
        for i, dot in enumerate(reversed(row) if flip else row):
            if dot != ".":
                a, b = round(x) + i * scale, round(y) + j * scale
                d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=C[dot])


# ---- The start-up screen ---------------------------------------------------------------------------------------------

def start_up():
    img = Image.new("RGB", L.PICTURE_PX, BLACK)
    d, (w, h) = ImageDraw.Draw(img), L.PICTURE_PX
    for half, level in enumerate((DARK, BRIGHT)):
        for k, on in enumerate(STRIPES):
            y = half * 80 + k * 10
            white = 236 if half else 184
            d.rectangle([0, y, w, y + 9], fill=(white,) * 3 if all(on) else tuple(level * v for v in on))
    middle(img, 158, "MILES GORDON TECHNOLOGY PLC", THIN)
    middle(img, 168, "@ 1990  SAM Coupe 512K", THIN)
    return img


def loading():
    """What F9 leaves on the screen while the drive reads."""
    img = Image.new("RGB", L.PICTURE_PX, BLACK)
    write(img, 2, 174, "BOOT", WHITE, 2)
    return img


# ---- The game --------------------------------------------------------------------------------------------------------

def night(moon=(206, 34)):
    """The sky over the town: the moon, stars, and roofs with lit windows."""
    img = Image.new("RGB", L.PICTURE_PX, C["n"])
    d, dice = ImageDraw.Draw(img), random.Random(4)
    for _ in range(46):
        x, y = dice.randrange(0, 254, 2), dice.randrange(0, 150, 2)
        d.rectangle([x, y, x + 1, y + 1], fill=C["c"] if dice.random() < 0.4 else C["b"])
    if moon:
        x, y = moon
        d.ellipse([x - 20, y - 20, x + 20, y + 20], fill=C["f"])
        d.ellipse([x - 14, y - 10, x - 6, y - 2], fill=C["o"])
        d.ellipse([x + 2, y + 2, x + 8, y + 8], fill=C["o"])
    x = -6
    while x < 256:
        w, h = dice.randrange(26, 44, 2), dice.randrange(40, 96, 2)
        d.rectangle([x, 176 - h, x + w, 176], fill=C["i"])
        d.polygon([(x - 4, 176 - h), (x + w / 2, 176 - h - 14), (x + w + 4, 176 - h)], fill=C["i"])
        for a in range(x + 6, x + w - 6, 10):
            for b in range(176 - h + 8, 168, 16):
                if dice.random() < 0.35:
                    d.rectangle([a, b, a + 3, b + 5], fill=C["y"])
        x += w + dice.randrange(4, 12, 2)
    return img


def girder(d, x0, x1, y):
    """A floor: a course of bricks under a pale edge."""
    d.rectangle([x0, y, x1 - 1, y + 11], fill=C["m"])
    d.rectangle([x0, y, x1 - 1, y + 1], fill=C["o"])
    for row in range(2):
        for x in range(x0 + (8 if row else 0), x1, 16):
            d.rectangle([x, y + 2 + row * 5, min(x1 - 1, x + 13), y + 5 + row * 5], fill=C["r"])


def tower():
    """The floors and the ladder between two of them, over the town."""
    img = night()
    d = ImageDraw.Draw(img)
    for y, x0, x1 in FLOORS:
        girder(d, x0, x1, y)
    for x, y0, y1 in LADDERS:
        for a in (x, x + 14):
            d.rectangle([a, y0 - 2, a + 1, y1 - 1], fill=C["s"])
        for y in range(y0 + 2, y1, 8):
            d.rectangle([x, y, x + 15, y + 1], fill=C["s"])
    d.rectangle([0, 180, 256, 192], fill=BLACK)
    return img


TOWER = tower()


def hero(f):
    """Where the robot stands (its left and its feet), which way it looks and its legs, at a frame of the clip."""
    x, y, left, legs = 20.0, FLOORS[0][0], False, 0
    for g in range(L.GAME, f + 1):
        keys = {name for a, b, name in L.PLAYED if a <= g < b}
        if "right" in keys or "left" in keys:
            left = "left" in keys
            x += -4.4 if left else 5.0
            legs = 1 + g // 3 % 2
        elif "up" in keys:
            x, y, legs = LADDERS[0][0] - 1.0, max(FLOORS[1][0], y - 3.4), 1 + g // 4 % 2
        else:
            legs = 0
    lift = 0.0
    for a, _, name in L.PLAYED:
        t = (f - a) / 20.0
        if name == "space" and 0.0 < t < 1.0:
            lift, legs = 13.0 * 4 * t * (1 - t), 1
    return min(236.0, max(4.0, x)), y - lift, left, legs


TAKEN = [next((f for f in range(L.GAME, L.LENGTH) if abs(hero(f)[0] + 8 - x) < 13 and abs(hero(f)[1] - 12 - y) < 17), L.LENGTH) for x, y in COGS]


def play(f):
    img = TOWER.copy()
    for (x, y), taken in zip(COGS, TAKEN):
        if f < taken:
            sprite(img, COG[f // 6 % 2], x - 6, y - 6)
    for x, y in ((150 + 24 * math.sin(f * 0.05), FLOORS[2][0]), (60 + 14 * math.sin(f * 0.06), FLOORS[1][0])):
        sprite(img, CRAWLER[f // 5 % 2], x, y - 8)
    x, y, left, legs = hero(f)
    sprite(img, ROBOT + LEGS[legs], x, y - 24, flip=left)
    write(img, 4, 183, f"SCORE {sum(f >= t for t in TAKEN) * 50:05d}", (150, 132, 50))
    write(img, 196, 183, "TIN 3", (76, 136, 144))
    return img


def title(n):
    """The game's title, over the town, and what to press."""
    img = night(None)
    d = ImageDraw.Draw(img)
    for y, words, ink, shade in ((14, "TINPOT", "y", "r"), (58, "TOWER", "c", "b")):
        for shift, colour in ((3, BLACK), (2, C[shade]), (0, C[ink])):
            write(img, round((256 - (len(words) * 6 - 1) * 6) / 2) + shift, y + shift, words, colour, 6, 6)
    girder(d, 0, 256, 164)
    sprite(img, ROBOT + LEGS[n // 5 % 2], 104, 164 - 48, 4)
    sprite(img, COG[n // 6 % 2], 44, 132, 3)
    d.rectangle([0, 176, 256, 192], fill=BLACK)
    if n // 8 % 2 == 0 or L.LOADED + n >= L.START:
        middle(img, 181, "PRESS SPACE", THIN)
    return img


# ---- The glass -------------------------------------------------------------------------------------------------------

def shown(f):
    """The picture at a frame of the clip."""
    if f < L.BOOT + 3 or f >= L.RESTART:
        return start_up()
    if f < L.LOADED:
        return loading()
    return title(f - L.LOADED) if f < L.GAME else play(min(f, L.OVER + 8))


def screen(f):
    """The monitor's glass (SCREEN_PX) at a frame of the clip: a tube's soft dots, darker towards its corners, its black a lit room's dark
    grey, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    image = Image.new("RGB", L.FRAME_PX, BLACK)
    image.paste(shown(f), L.PICTURE_AT)
    image = image.resize(size, Image.NEAREST).filter(ImageFilter.GaussianBlur(0.7))
    image = Image.blend(image, Image.new("RGB", size, (112, 118, 116)), 0.1)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.03, h * 0.04, w * 0.97, h * 0.96], radius=w * 0.08, fill=255)
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.35), edge.filter(ImageFilter.GaussianBlur(w * 0.05)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=16)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
