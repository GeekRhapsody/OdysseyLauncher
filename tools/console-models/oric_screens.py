"""The Oric card's screens, drawn with Pillow: BASIC and a cassette's loading, the made-up game, Odyssey, and the television's glass over
them. oric_print.py makes the glass's still of the start-up screen, oric_video.py the card's video.

The Oric shows 40 x 28 characters of 6 x 8 dots, or 240 x 200 dots over three lines of text, in eight colours, in a black border. BASIC is
black on white, its top line the status line, black, with CAPS at its right (a picture of the Oricutron emulator's screen). The start-up
message is the Atmos manual's, its number of free bytes an owner's post's (comp.sys.oric). The loading is the manual's: CLOAD"", RETURN,
then PLAY; Searching .. on the status line, then Loading .. with the program's name and B, for a BASIC one; one saved to do so starts by
itself. The manual's way to start afresh is to pull the power out and put it back, as the Oric has no switch.

The characters (GLYPHS) are drawn by eye after that picture. A row of a shape has one colour, as the Oric's attributes work, and the
shapes are in blocks of three dots or more, to read at the grid's size.
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oric_layout as L  # noqa: E402
from retro_pc_layout import phase  # noqa: E402

BLACK, RED, GREEN, YELLOW = (0, 0, 0), (255, 0, 0), (0, 255, 0), (255, 255, 0)
BLUE, MAGENTA, CYAN, WHITE = (0, 0, 255), (255, 0, 255), (0, 255, 255), (255, 255, 255)

# Each character's eight rows, five dots a row, its left first (two hexadecimal digits a row). "*" is the copyright sign.
GLYPHS = {
    "A": "040A11111F111100", "B": "1E11111E11111E00", "C": "0E11101010110E00", "D": "1E11111111111E00", "E": "1F10101E10101F00",
    "F": "1F10101E10101000", "G": "0F10101013110F00", "H": "1111111F11111100", "I": "0E04040404040E00", "K": "1112141814121100",
    "L": "1010101010101F00", "M": "111B151511111100", "N": "1111191513111100", "O": "0E11111111110E00", "P": "1E11111E10101000",
    "R": "1E11111E14121100", "S": "0E11100E01110E00", "T": "1F04040404040400", "U": "1111111111110E00", "V": "11111111110A0400",
    "W": "1111111515150A00", "X": "11110A040A111100", "Y": "11110A0404040400", "0": "0E11131519110E00", "1": "040C040404040E00",
    "2": "0E11010204081F00", "3": "1F01020601110E00", "4": "02060A121F020200", "5": "1F101E0101110E00", "6": "0608101E11110E00",
    "7": "1F01020408080800", "8": "0E11110E11110E00", "9": "0E11110F01020C00", "a": "00000E010F110F00", "c": "00000F1010100F00",
    "d": "01010F1111110F00", "e": "00000E111F100E00", "g": "00000F11110F010E", "h": "10101E1111111100", "i": "04000C0404040E00",
    "n": "00001E1111111100", "o": "00000E1111110E00", "r": "0000171810101000", "y": "00001111110F010E", ".": "0000000000000400",
    '"': "0A0A0A0000000000", "*": "0E1115171515110E", " ": "0000000000000000"}

BANNER = ["ORIC EXTENDED BASIC V1.1", "* 1983 TANGERINE", "", " 37631 BYTES FREE", "", "Ready"]


def write(img, x, y, words, ink, scale=1):
    """Words in 6 x 8 cells, their dots scale times as large, from (x, y)."""
    d = ImageDraw.Draw(img)
    for k, ch in enumerate(words):
        for row, bits in enumerate(bytes.fromhex(GLYPHS[ch])):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    a, b = x + (k * 6 + col) * scale, y + row * scale
                    d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=ink)


def paper(typed="", status="", cursor=True):
    """BASIC's screen: the status line, the banner, what's typed under it and the cursor."""
    img = Image.new("RGB", L.PICTURE_PX, WHITE)
    img.paste(BLACK, (0, 0, L.PICTURE_PX[0], 8))
    write(img, 12, 0, status, WHITE)
    write(img, 35 * 6, 0, "CAPS", WHITE)
    lines = BANNER + [typed]
    for row, words in enumerate(lines):
        write(img, 12, 8 * (row + 2), words, BLACK)
    if cursor:
        x, y = 12 + 6 * len(typed), 8 * (len(lines) + 1)
        img.paste(BLACK, (x, y, x + 6, y + 8))
    return img


# ---- The game --------------------------------------------------------------------------------------------------------

SHIP = ("rrr.........", "wwww...cc...", "wwwwwwwwwww.", "wwwwwwwwwwww", "wwwwwwwwwww.", "wwww........", "rrr.........")
ROCK = ("..mmmm..", ".mmmmmm.", "yyyyyyyy", "yyyyyyyy", ".mmmmmm.", "..mmmm..")
INKS = dict(r=RED, w=WHITE, c=CYAN, y=YELLOW, m=MAGENTA)
BLOCK = 3
CLIMB = 3.2
ROCKS = [(0.06, 40), (0.26, 130), (0.46, 26), (0.62, 104), (0.80, 52)]              # when each comes on, and how far down (y)
GROUND = 176                                     # the ground's mean height: the Atmos hides the picture's foot


def stamp(img, rows, x, y, block=BLOCK):
    d = ImageDraw.Draw(img)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                d.rectangle([x + i * block, y + j * block, x + (i + 1) * block - 1, y + (j + 1) * block - 1], fill=INKS[ch])


def stars(img, scroll, seed=48):
    dice, d = random.Random(seed), ImageDraw.Draw(img)
    for k in range(22):
        x, y, speed = dice.randrange(240), dice.randrange(6, 180), (0.5, 1.0, 1.8)[k % 3]
        x = (x - scroll * speed) % 240
        d.rectangle([x, y, x + 1 + k % 2, y + 1], fill=(CYAN, WHITE, YELLOW)[k % 3])


def planet(img, x, y, r):
    """A ringed planet in bands, a colour a band."""
    d = ImageDraw.Draw(img)
    bands = [RED, YELLOW, RED, RED, YELLOW, RED]
    for j in range(-r, r, 2):
        half = math.sqrt(max(0, r * r - j * j)) / 1.2           # its dots are wider than they're tall
        d.rectangle([x - half, y + j, x + half, y + j + 1], fill=bands[min(5, (j + r) * 6 // (2 * r))])
    for k in range(-2, 3):
        d.line([(x - r * 1.4, y + r * 0.42 + k), (x + r * 1.4, y - r * 0.42 + k)], fill=GREEN)


def title(t, prompt=True):
    """The game's title, t from 0 to 1 while it shows."""
    img = Image.new("RGB", L.PICTURE_PX, BLACK)
    stars(img, 34 * t)
    planet(img, 176, 104, 36)
    write(img, 18, 14, "ODYSSEY", YELLOW, scale=5)
    stamp(img, SHIP, 22 + 40 * t, 84, 5)
    if prompt:
        write(img, 54, 160, "PRESS SPACE", CYAN, scale=2)
    return img


def held(f, spans):
    return any(a <= f < b for a, b in spans)


def flight():
    """Where the ship is at each frame of the game, steered by the arrow keys the clip presses."""
    out, x, y = {}, 34.0, 84.0
    for f in range(L.GAME, L.OFF + 1):
        x = min(96.0, max(14.0, x + 2.2 * (held(f, L.RIGHT) - held(f, L.LEFT))))
        y = min(144.0, max(14.0, y + CLIMB * (held(f, L.DOWN) - held(f, L.UP))))
        out[f] = (x, y)
    return out


FLIGHT = flight()


def game(f):
    """The game at a frame of the clip: the ship among rocks, a planet going by over a green ground."""
    img = Image.new("RGB", L.PICTURE_PX, BLACK)
    n = f - L.GAME
    stars(img, 2.0 * n)
    planet(img, 232 - 0.7 * n, 84, 30)
    for when, y in ROCKS:
        x = 250 - (n - when * (L.OFF - L.GAME) + 22) * 4.4
        if -40 < x < 240:
            stamp(img, ROCK, round(x), y)
    x, y = FLIGHT[f]
    stamp(img, SHIP, round(x), round(y))
    d = ImageDraw.Draw(img)
    if n % 4 < 2:                                               # its engine
        d.rectangle([round(x) - 9, round(y) + 6, round(x) - 1, round(y) + 14], fill=YELLOW)
    for k in range(0, 240, 6):                                  # the ground
        up = 3 * round(2 + 2 * math.sin((k + 6 * (n // 2)) * 0.09))
        d.rectangle([k, GROUND - up, k + 5, 199], fill=GREEN)
    write(img, 12, 0, "SCORE %05d" % (n * 10), YELLOW)
    write(img, 180, 0, "SHIPS 3", CYAN)
    return img


# ---- Through the clip ------------------------------------------------------------------------------------------------

def shown(f):
    """The picture at a frame of the clip, or None while its power is out."""
    if L.OFF <= f < L.ON:
        return None
    if f < L.TITLE or f >= L.ON:
        typed = "".join('"' if key == "quote" else key.upper() for key, at in L.COMMAND if L.ON > f >= at + 2)
        if L.RETURN + 2 <= f < L.TITLE:
            return paper(typed, "" if f < L.SEARCH else "Searching .." if f < L.LOADING else "Loading .. ODYSSEY B", False)
        since = f - L.ON if f >= L.ON else f + L.LENGTH - L.ON
        return paper(typed, cursor=since // 8 % 2 == 0)
    if f < L.GAME:
        return title(phase(f, L.TITLE, L.GAME), f >= L.START or (f - L.TITLE) // 5 % 2 == 0)
    return game(f)


def glass(picture):
    """The television's glass (SCREEN_PX) with a picture on it, or dark: a tube's soft dots, darker towards its corners, its black a lit
    room's dark grey, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    image = Image.new("RGB", L.FRAME_PX)
    if picture:
        image.paste(picture, L.PICTURE_AT)
    image = image.resize(size, Image.NEAREST).filter(ImageFilter.GaussianBlur(0.7))
    image = Image.blend(image, Image.new("RGB", size, (110, 118, 124)), 0.15)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.03, h * 0.04, w * 0.97, h * 0.96], radius=w * 0.1, fill=255)
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.35), edge.filter(ImageFilter.GaussianBlur(w * 0.05)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=18)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))


def screen(f):
    """The glass at a frame of the clip."""
    return glass(shown(f))


def still():
    return screen(0)
