"""The Spectravideo card's screens, drawn with Pillow: the SV-318's start-up screen and its BASIC, a made-up game's title and its play, and
the television's glass over them. spectravideo_print.py makes the glass's still of the start-up screen, spectravideo_video.py the card's video.

The start-up screen and BASIC are the machine's own, drawn after pictures of them (samdal.com's, Commons' `SV328boot.jpg` and the stills of
two owners' videos): in a cyan border, the maker's name on blue, green, then yellow, then white over its three stripes; then BASIC 1.1's lines
and the function keys' words along the foot. The name is the badge's outlines. A cartridge starts by itself with its maker's name on black,
as Spectravideo's Super Cross Force does. The game is made up and drawn here: Comet Courier, 256 x 192 in the fifteen colours of the
machine's video chip. A little ship flies over a moon after the parcels, flown with the stick (spectravideo_layout.py's PLAYED), and fires
with the space bar.
"""

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spectravideo_layout as L  # noqa: E402

# The video chip's colours, by the letters the sprites use.
C = dict(k=(8, 8, 10), g=(33, 200, 66), h=(94, 220, 120), n=(84, 85, 237), b=(125, 118, 252), m=(212, 82, 77), c=(66, 235, 245), r=(252, 85, 84),
         p=(255, 121, 120), y=(212, 193, 84), l=(230, 206, 128), d=(33, 176, 59), v=(201, 91, 186), s=(204, 204, 204), w=(246, 246, 246))
NAMES = dict(green="h", yellow="y", white="s")
THIN = (150, 152, 246)                          # BASIC's white, nearer its blue: a video breaks lines a dot thick into specks in the grid

# Each character's seven rows, five dots a row, its left first (two hexadecimal digits a row).
GLYPHS = {
    "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E", "E": "1F10101E10101F", "I": "0E04040404040E", "M": "111B1515111111",
    "N": "11191513111111", "O": "0E11111111110E", "P": "1E11111E101010", "R": "1E11111E141211", "S": "0F10100E01011E", "T": "1F040404040404",
    "U": "1111111111110E", "V": "111111110A0A04", "0": "0E11131519110E", "1": "040C040404040E", "2": "0E11010E10101F", "3": "0E11010601110E",
    "4": "02060A121F0202", "5": "1F101E0101110E", "6": "0E10101E11110E", "7": "1F010204080808", "8": "0E11110E11110E", "9": "0E11110F01010E", "a": "00000E010F110F", "b": "10101E1111111E", "c": "00000F1010100F",
    "d": "01010F1111110F", "e": "00000E111F100E", "f": "0609081C080808", "g": "00000F110F010E", "h": "10101E11111111", "i": "04000C0404040E",
    "k": "10101214181412", "l": "0C04040404040E", "n": "00001E11111111", "o": "00000E1111110E", "p": "00001E111E1010", "r": "00001619101010",
    "s": "00000F100E011E", "t": "08081C08080906", "u": "0000111111110F", "v": "00001111110A04", "x": "0000110A040A11", "y": "0000110F01110E",
    ".": "00000000000C0C", "(": "02040808080402", ")": "08040202020408", " ": "00000000000000"}

SHIP = ("....ww..........", "....www.........", "r...wccw........", "rr.wwccwww......", "yrrwwwwwwwwwss..", "yyrsssrrrrrsssss", "yrrwwwwwwwwwss..",
        "rr.sssssss......", "r...sss.........", "....ss..........")
PARCEL = ("..r..r..", "...rr...", "yyyrryyy", "yyyrryyy", "rrrrrrrr", "yyyrryyy", "yyyrryyy", "yyyrryyy")
ROCK = ("...mmm..", ".mmppmm.", "mmpmmmmm", "mmmmmkmm", "mkmmmmmm", "mmmmpmm.", ".mmmmm..", "...mm...")
SPEED = 2.6                                     # how far everything drifts to the left in a frame


def write(img, x, y, words, ink, scale=1, step=6):
    """Words in cells step dots wide, their dots scale times as large, the first cell's corner at (x, y)."""
    d = ImageDraw.Draw(img)
    for k, ch in enumerate(words):
        for row, bits in enumerate(bytes.fromhex(GLYPHS[ch])):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    a, b = x + (k * step + col) * scale, y + row * scale
                    d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=ink)


def middle(img, y, words, ink, scale=1, step=6):
    write(img, round((L.PICTURE_PX[0] - (len(words) * step - (step - 5)) * scale) / 2), y, words, ink, scale, step)


def sprite(img, rows, x, y, scale=2):
    d = ImageDraw.Draw(img)
    for j, row in enumerate(rows):
        for i, dot in enumerate(row):
            if dot != ".":
                a, b = round(x) + i * scale, round(y) + j * scale
                d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=C[dot])


# ---- The machine's own screens ---------------------------------------------------------------------------------------

def makers_name(img, y, ink, stripes):
    """SPECTRAVIDEO as the machine writes it, 176 dots wide in hard dots, over its three stripes."""
    k, x0, across = 176 / 512.0, 40, 4
    mask = Image.new("L", (256 * across, 20 * across), 0)
    for loop in L.outlines("spectravideo"):
        one = Image.new("L", mask.size, 0)
        ImageDraw.Draw(one).polygon([((x0 + (a - 26.5) * k) * across, (b - 59.0) * k * across) for a, b in loop], fill=255)
        mask = ImageChops.difference(mask, one)
    mask = mask.resize((256, 20), Image.BOX).point(lambda v: 255 if v > 118 else 0)
    img.paste(ink, (0, y), mask)
    d = ImageDraw.Draw(img)
    for n, colour in enumerate(stripes):                        # the real ones have gaps, which would break up in the grid
        a, b = 15 + 4 * n, 163 - 4 * n
        d.rectangle([x0 + a, y + 20 + 4 * n, x0 + b, y + 23 + 4 * n], fill=C[colour])


def start_up(colour):
    img = Image.new("RGB", L.PICTURE_PX, C["n"])
    makers_name(img, 82, C[NAMES[colour]], "vry")
    return img


def basic(f):
    img = Image.new("RGB", L.PICTURE_PX, C["n"])
    for row, words in enumerate(("SV extended BASIC version 1.1", "Copyright 1983 (C) by Microsoft corp.", "12815 Bytes free", "Ok")):
        write(img, 8, row * 8, words, THIN)
    d = ImageDraw.Draw(img)
    if f // 8 % 2 == 0:
        d.rectangle([8, 32, 13, 39], fill=C["w"])
    for k, words in enumerate(("color", "auto", "goto", "list", "run")):
        d.rectangle([8 + 48 * k, 184, 49 + 48 * k, 191], fill=(214, 214, 250))
        write(img, 14 + 48 * k, 184, words, C["n"])
    return img


# ---- The game --------------------------------------------------------------------------------------------------------

def space(f, moon=True):
    """The sky, its stars drifting; with moon, a ringed planet in it and the moon's ground below."""
    img = Image.new("RGB", L.PICTURE_PX, C["k"])
    d, dice = ImageDraw.Draw(img), random.Random(7)
    for k in range(34):
        x, y, deep = dice.randrange(256), dice.randrange(12, 150), 0.3 + 0.25 * (k % 3)
        x = int((x - f * SPEED * deep) % 256) // 2 * 2
        d.rectangle([x, y, x + 1, y + 1], fill=C["s"] if k % 4 else C["l"])
    if not moon:
        return img
    x, y = 196 - f * 0.22, 50
    d.ellipse([x - 24, y - 24, x + 24, y + 24], fill=C["v"])
    d.chord([x - 24, y - 24, x + 24, y + 24], 20, 160, fill=C["b"])
    d.line([(x - 42, y + 12), (x + 42, y - 12)], fill=C["l"], width=5)
    shift = f * SPEED
    ridge = [(x, 158 + 7 * math.sin((x + shift) * 0.045) + 5 * math.sin((x + shift) * 0.021 + 1.0)) for x in range(-4, 264, 4)]
    d.polygon([(-4, 192)] + [(x, round(y / 2) * 2) for x, y in ridge] + [(264, 192)], fill=C["d"])
    d.line([(x, round(y / 2) * 2) for x, y in ridge], fill=C["h"], width=4)
    for k in range(8):
        x = (k * 47 - shift) % 376 - 40
        d.ellipse([x, 172 + 5 * (k % 2), x + 22, 179 + 5 * (k % 2)], fill=C["g"])
    d.rectangle([0, 0, 256, 11], fill=C["k"])
    return img


def ship(f):
    """Where the ship's left and top are at a frame of the clip."""
    x, y = 60.0, 92.0
    for a, b, way in L.PLAYED:
        n = 3.4 * max(0, min(f, b) - a)
        x += n * {"right": 1, "left": -1}.get(way, 0)
        y += n * {"down": 1, "up": -1}.get(way, 0)
    return x, y


# When each parcel meets the ship; each drifts in along the height it's caught at. And each shot's rock, hit so many frames later.
CAUGHT = (136, 152, 170, 188, 206, 222, 238)
HIT = 9


def adrift(img, f, art, when, x, y):
    at = x + (when - f) * SPEED * 1.5
    if f < when and at < 256:
        sprite(img, art, at, y)


def play(f):
    img = space(f)
    for when in CAUGHT:
        x, y = ship(when)
        adrift(img, f, PARCEL, when, x + 24, y + 2)
    d = ImageDraw.Draw(img)
    for shot in L.SHOTS:
        x, y = ship(shot)
        hit = shot + HIT
        adrift(img, f, ROCK, hit, x + 96, y + 2)
        if shot <= f < hit:
            a = x + 32 + (f - shot) * 7.4
            d.rectangle([a, y + 9, a + 13, y + 12], fill=C["l"])
        if hit <= f < hit + 7:
            r = 5 + 2 * (f - hit)
            for k in range(8):
                a, b = x + 104 + r * math.cos(k * 0.785), y + 10 + r * math.sin(k * 0.785)
                d.rectangle([a - 2, b - 2, a + 2, b + 2], fill=C["y" if k % 2 else "r"])
    x, y = ship(f)
    sprite(img, SHIP, x, y)
    score = 50 * sum(f >= t for t in CAUGHT) + 20 * sum(f >= t + HIT for t in L.SHOTS)
    write(img, 6, 2, f"SCORE {score:04d}", C["y"])
    write(img, 196, 2, "SPARES 3", C["c"])
    return img


def presents():
    img = Image.new("RGB", L.PICTURE_PX, C["k"])
    makers_name(img, 66, C["y"], "rry")
    middle(img, 120, "PRESENTS", C["s"], 2)
    return img


def title(n):
    """The game's title, and what to press."""
    img = space(n, moon=False)
    for y, words, ink, shade in ((18, "COMET", "y", "m"), (66, "COURIER", "c", "n")):
        for shift, colour in ((3, C["k"]), (2, C[shade]), (0, C[ink])):
            middle_at = round((256 - (len(words) * 6 - 1) * 5) / 2)
            write(img, middle_at + shift, y + shift, words, colour, 5)
    sprite(img, SHIP, 76 + n, 116, 4)
    sprite(img, PARCEL, 176, 122, 3)
    if n // 8 % 2 == 0 or L.TITLE + n >= L.START:
        middle(img, 172, "PRESS SPACE", C["w"], 2)
    return img


# ---- The glass -------------------------------------------------------------------------------------------------------

def shown(f):
    """The picture at a frame of the clip and its border's colour; None while the computer is off."""
    if f < L.BASIC:
        return start_up("white"), C["c"]
    if f < L.OFF + 2:
        return basic(f), C["n"]
    if f < L.ON + 3 or L.OFF_AGAIN + 2 <= f < L.LOGO[0][0]:
        return None, C["k"]
    if f >= L.LOGO[0][0]:
        return start_up([colour for at, colour in L.LOGO if f >= at][-1]), C["c"]
    if f < L.TITLE:
        return presents(), C["k"]
    return (title(f - L.TITLE) if f < L.GAME else play(f)), C["k"]


def screen(f):
    """The television's glass (SCREEN_PX) at a frame of the clip: a tube's soft dots, darker towards its corners, its black a lit room's
    dark grey, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    picture, border = shown(f)
    image = Image.new("RGB", L.FRAME_PX, border)
    if picture:
        image.paste(picture, L.PICTURE_AT)
    image = image.resize(size, Image.NEAREST).filter(ImageFilter.GaussianBlur(0.8))
    image = Image.blend(image, Image.new("RGB", size, (112, 118, 116)), 0.1)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.03, h * 0.04, w * 0.97, h * 0.96], radius=w * 0.08, fill=255)
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.3), edge.filter(ImageFilter.GaussianBlur(w * 0.05)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=16)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
