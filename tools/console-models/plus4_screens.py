"""The Commodore Plus/4 card's screens, drawn with Pillow: BASIC and a cassette's loading, the made-up game, Odyssey, and the
monitor's glass over them. plus4_print.py makes the glass's still of the start-up screen, plus4_video.py the card's video.

The start-up screen is the real one's, after a picture of it on Wikimedia Commons (Commodore Plus-4 Splash.png): black on white
in the border's violet blue. The loading follows the user's manual: PRESS PLAY ON TAPE, the screen blank while the tape is read,
FOUND and the program's name, the Commodore key to load it (blank again), READY., RUN.

The colours (ink) are the TED chip's sixteen hues at its eight brightnesses: each hue's two chroma signals and the brightnesses
as Wikipedia's article on the chip gives them, their strength fitted to that picture's border. The characters are the
Commodore 64's card's, whose set the TED's is. The game's shapes are in blocks of three dots or more, to read at the grid's size.
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plus4_layout as L  # noqa: E402
from commodore_64_print import glass, glyph  # noqa: E402
from retro_pc_layout import phase  # noqa: E402

BLACK, WHITE, BORDER = (0, 0, 0), (255, 255, 255), (108, 94, 181)
CHROMA = 0.19
# Each hue's Pb and Pr, as shares of the chip's strongest.
HUES = dict(red=(-0.383, 0.924), cyan=(0.383, -0.924), green=(-0.707, -0.707), blue=(1.0, 0.0), yellow=(-1.0, 0.0),
            orange=(-0.707, 0.707), light_blue=(0.707, -0.707), dark_blue=(0.924, 0.383), purple=(0.707, 0.707))


def ink(hue, brightness):
    """One of the chip's colours: a hue at a brightness from 0 to 7."""
    y, (pb, pr) = (brightness + 1) / 8, (CHROMA * v for v in HUES[hue])
    return tuple(max(0, min(255, round(255 * v))) for v in (y + 1.402 * pr, y - 0.344 * pb - 0.714 * pr, y + 1.772 * pb))


BANNER = [" COMMODORE BASIC V3.5 60671 BYTES FREE", " 3-PLUS-1 ON KEY F1", "", "READY."]


def write(img, col, row, words, colour, scale=1):
    for k, ch in enumerate(words):
        cell = glyph(ch).resize((8 * scale, 8 * scale), Image.NEAREST)
        img.paste(colour, (col * 8 + k * 8 * scale, row * 8), cell)


def paper(lines, cursor=True):
    """BASIC's screen: the lines under the banner, and the cursor below them."""
    img = Image.new("RGB", L.PICTURE_PX, WHITE)
    lines = BANNER + lines
    for row, words in enumerate(lines):
        write(img, 0, row, words, BLACK)
    if cursor:
        col, row = (len(lines[-1]), len(lines) - 1) if len(lines) > len(BANNER) and lines[-1] in ("L", "LO", "LOA", "LOAD", "R", "RU", "RUN") \
            else (0, len(lines))
        img.paste(BLACK, (col * 8, row * 8, col * 8 + 8, row * 8 + 8))
    return img


# ---- The game --------------------------------------------------------------------------------------------------------

SHIP = ("rr..........", "wrr...ww....", "wwwwwwbbww..", "wwwwwwbbwwww", "wwwwwwwwww..", "wrr..ww.....", "rr..........")
ROCK = ("..oooo..", ".ooyyooo", "ooyyoooo", "oooooodo", ".odoooo.", "..ooo...")
INKS = dict(r=ink("red", 3), w=ink("blue", 7), b=ink("light_blue", 4), o=ink("orange", 3), y=ink("yellow", 5), d=ink("orange", 1),
            c=ink("cyan", 6))
BLOCK = 4
CLIMB = 3.6
ROCKS = [(0.10, 108), (0.33, 42), (0.52, 142), (0.74, 50), (0.93, 150)]              # when each comes on, and how far down (y)


def stamp(img, rows, x, y, block=BLOCK):
    d = ImageDraw.Draw(img)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                d.rectangle([x + i * block, y + j * block, x + (i + 1) * block - 1, y + (j + 1) * block - 1], fill=INKS[ch])


def stars(img, scroll, seed=41):
    rng, d = random.Random(seed), ImageDraw.Draw(img)
    for k in range(26):
        x, y, speed = rng.randrange(320), rng.randrange(16, 194), (0.5, 1.0, 2.0)[k % 3]
        x = (x - scroll * speed) % 320
        d.rectangle([x, y, x + 1 + k % 2, y + 1], fill=(ink("blue", 3), ink("blue", 5), WHITE)[k % 3])


def planet(img, x, y, r):
    """A ringed planet in bands."""
    d = ImageDraw.Draw(img)
    bands = [ink("orange", 2), ink("orange", 4), ink("yellow", 5), ink("orange", 4), ink("red", 2)]
    for j in range(-r, r, 2):
        half = math.sqrt(max(0, r * r - j * j))
        d.rectangle([x - half, y + j, x + half, y + j + 1], fill=bands[min(4, (j + r) * 5 // (2 * r))])
    for k in range(-3, 4):
        d.line([(x - r * 1.7, y + r * 0.42 + k), (x + r * 1.7, y - r * 0.42 + k)], fill=ink("cyan", 6 if abs(k) < 2 else 4))


def title(t):
    """The game's title, t from 0 to 1 while it shows."""
    img = Image.new("RGB", L.PICTURE_PX, BLACK)
    stars(img, 40 * t)
    planet(img, 236, 112, 40)
    write(img, 6, 2, "ODYSSEY", ink("yellow", 6), scale=4)
    stamp(img, SHIP, 30 + 50 * t, 96, 6)
    write(img, 6, 21, "PRESS A CURSOR KEY", ink("cyan", 6))
    return img


def held(f, spans):
    return any(a <= f < b for a, b in spans)


def flight():
    """Where the ship is at each frame of the game, steered by the cursor keys the clip presses."""
    out, x, y = {}, 48.0, 88.0
    for f in range(L.GAME, L.RESET + 1):
        x = min(140.0, max(20.0, x + 2.8 * (held(f, L.RIGHT) - held(f, L.LEFT))))
        y = min(156.0, max(24.0, y + CLIMB * (held(f, L.DOWN) - held(f, L.UP))))
        out[f] = (x, y)
    return out


FLIGHT = flight()


def game(f):
    """The game at a frame of the clip: the ship among rocks, a planet going by."""
    img = Image.new("RGB", L.PICTURE_PX, BLACK)
    n = f - L.GAME
    stars(img, 2.4 * n)
    planet(img, 330 - n, 100, 34)
    for when, y in ROCKS:
        x = 330 - (n - when * (L.RESET - L.GAME) + 26) * 5.2
        if -40 < x < 320:
            stamp(img, ROCK, round(x), y, BLOCK)
    x, y = FLIGHT[f]
    stamp(img, SHIP, round(x), round(y))
    if n % 4 < 2:                                               # its engine
        ImageDraw.Draw(img).rectangle([round(x) - 10, round(y) + 10, round(x) - 1, round(y) + 17], fill=ink("yellow", 6))
    write(img, 0, 0, "SCORE %05d" % (n * 10), ink("yellow", 6))
    write(img, 32, 0, "SHIPS 3", ink("cyan", 6))
    return img


# ---- Through the clip ------------------------------------------------------------------------------------------------

def typed(f, word, frames):
    return word[:sum(f >= at + 2 for at in frames)]


def shown(f):
    """The picture at a frame of the clip (None while the screen is blank) and its border."""
    if f < L.LOAD[0] or f >= L.RESET + 2:
        since = f - L.RESET if f >= L.RESET else f + L.LENGTH - L.RESET
        return paper([], since // 10 % 2 == 0), BORDER
    if f < L.BLANK:
        lines = [typed(f, "LOAD", L.LOAD)]
        return paper(lines + (["", "PRESS PLAY ON TAPE"] if f >= L.PRESS_PLAY else []), f < L.RETURN[0] + 2), BORDER
    if L.FOUND <= f < L.BLANK_2:
        return paper(["LOAD", "", "PRESS PLAY ON TAPE", "OK", "", "FOUND ODYSSEY"], False), BORDER
    if L.READY <= f < L.TITLE:
        lines = ["LOAD", "", "PRESS PLAY ON TAPE", "OK", "", "FOUND ODYSSEY", "LOADING", "READY."]
        word = typed(f, "RUN", L.RUN)
        return paper(lines + ([word] if word else [])), BORDER
    if f < L.TITLE:
        return None, BORDER
    if f < L.GAME:
        return title(phase(f, L.TITLE, L.GAME)), BLACK
    return game(min(f, L.RESET)), BLACK


def screen(f):
    """The monitor's glass at a frame of the clip."""
    picture, border = shown(f)
    image = Image.new("RGB", L.FRAME_PX, border)
    if picture:
        image.paste(picture, L.PICTURE_AT)
    return glass(image)


def still():
    return screen(0)
