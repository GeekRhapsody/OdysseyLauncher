"""The Acorn Electron card's screen, drawn with Pillow: Mode 6's start-up screen, the game's title and its play in Mode 5, and
the television's glass over them. electron_print.py makes the glass's still of the start-up screen, electron_video.py the
card's video. The game, Odyssey, is made up.

The Electron has no teletext (the BBC Micro's Mode 7). It starts in Mode 6, 40 columns by 25 rows, white on black: its user guide
gives the words, and two photographs of Electrons with an expansion on the back show the small acorn after its name. Mode 5 is
160 x 256 in four colours, black, red, yellow and white here, a dot twice as wide as it's tall.

The characters (GLYPHS) are 8 x 8 with upright strokes two dots wide, drawn by eye after the same photographs.
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import electron_layout as L  # noqa: E402
from retro_pc_layout import phase  # noqa: E402

BLACK, RED, YELLOW, WHITE = (0, 0, 0), (255, 0, 0), (255, 255, 0), (255, 255, 255)

# Each character's eight rows, a bit a dot, its left first. "*" is the acorn.
GLYPHS = {
    "A": "3C66667E66666600", "B": "7C66667C66667C00", "C": "3C66606060663C00", "D": "786C6666666C7800", "E": "7E60607C60607E00",
    "I": "7E18181818187E00", "H": "6666667E66666600", "L": "6060606060607E00", "N": "66767E6E66666600", "O": "3C66666666663C00",
    "P": "7C66667C60606000", "R": "7C66667C6C666600", "S": "3C66603C06663C00", "T": "7E18181818181800", "V": "66666666663C1800",
    "W": "63636B6B7F776300", "Y": "6666663C18181800", "a": "00003C063E663E00", "c": "00003C6660663C00", "e": "00003C667E603C00",
    "l": "3818181818183C00", "n": "00007C6666666600", "o": "00003C6666663C00", "r": "00006C7660606000", "t": "30307C3030301C00",
    "0": "3C666E7E76663C00", "1": "1838181818187E00", "2": "3C66060C18307E00", "3": "3C66061C06663C00", "4": "0C1C3C6C7E0C0C00",
    "5": "7E607C0606663C00", "6": "1C30607C66663C00", "7": "7E060C1830303000", "8": "3C66663C66663C00", "9": "3C66663E060C3800",
    ">": "30180C060C183000", "_": "00000000000000FF", "*": "10387C7C007C3800", " ": "0000000000000000"}

# The sprites, a letter a block of the picture's dots (BLOCK): r, y or w.
SHIP = ("....ww....", "....ww....", "...wyyw...", "...wyyw...", "..wwyyww..", "..wwwwww..", ".rwwwwwwr.", "rrwwwwwwrr", "rrwwrrwwrr",
        "rr..rr..rr")
MOTHS = (("r........r", "rr.yyyy.rr", "rrryyyyrrr", ".rywyywyr.", "..yyyyyy..", "...yrry...", "..r....r..", ".r......r."),
         ("..........", "...yyyy...", "rrryyyyrrr", "rrywyywyrr", "rryyyyyyrr", "r..yrry..r", "...r..r...", "...r..r..."))
MOTH2 = {"r": "w", "y": "r", "w": "y"}                          # the back row's colours
INKS = dict(r=RED, y=YELLOW, w=WHITE)

BLOCK = (4, 3)
COLUMNS, RANKS = 5, 3                                           # the formation
GUN = 220                                                       # the ship's height
RISE = 10                                                       # a shot's frames up to the formation


def picture():
    return Image.new("RGB", L.PICTURE_PX)


def write(img, x, y, words, ink=WHITE, scale=(1, 1)):
    """Words in 8 x 8 cells, their dots scale times as large, from (x, y)."""
    d, (sx, sy) = ImageDraw.Draw(img), scale
    for k, ch in enumerate(words):
        for row, bits in enumerate(bytes.fromhex(GLYPHS[ch])):
            for col in range(8):
                if bits >> (7 - col) & 1:
                    a, b = x + (k * 8 + col) * sx, y + row * sy
                    d.rectangle([a, b, a + sx - 1, b + sy - 1], fill=ink)


def prompt(cursor=True, language=True):
    """What it starts with, or, with no language, what a cartridge's game leaves of it while it loads."""
    img = picture()
    write(img, 0, 10, "Acorn Electron *")
    if language:
        write(img, 0, 30, "BASIC")
        write(img, 0, 50, ">_" if cursor else ">")
    return img


def sprite(img, rows, x, y, change=None):
    d, (w, h) = ImageDraw.Draw(img), BLOCK
    for j, row in enumerate(rows):
        for i, dot in enumerate(row):
            if dot != ".":
                a, b = 2 * round(x / 2) + i * w, round(y) + j * h
                d.rectangle([a, b, a + w - 1, b + h - 1], fill=INKS[(change or {}).get(dot, dot)])


def stars(img, f):
    """Two depths of stars drifting down, a Mode 5 dot each."""
    d, dice = ImageDraw.Draw(img), random.Random(7)
    for k in range(46):
        x, y, near = 2 * dice.randrange(160), dice.random() * 256, k % 3 == 0
        y = int(y + f * (1.5 if near else 0.6)) % 256
        d.rectangle([x, y, x + 1, y + 1], fill=WHITE if near else RED)


def title(n):
    """The title, n frames after it comes up: the name, a ringed planet, and what to press."""
    img = picture()
    stars(img, n)
    d = ImageDraw.Draw(img)
    for dx, ink in ((4, RED), (0, YELLOW)):
        write(img, 20 + dx, 24 + dx, "ODYSSEY", ink, (5, 6))
    cx, cy = 160, 140
    ring = lambda a: (cx + 92 * math.cos(a), cy + 20 * math.sin(a) - 0.16 * 92 * math.cos(a))  # noqa: E731
    back = [ring(math.pi + math.pi * k / 40) for k in range(41)]
    front = [ring(math.pi * k / 40) for k in range(41)]
    d.line(back, fill=WHITE, width=6)
    for y in range(-46, 47, 2):                                 # the planet, in bands as Mode 5 mixes its colours
        half = int(math.sqrt(46 * 46 - y * y)) // 2 * 2
        for x in range(-half, half, 2):
            lit = -x * 0.7 - y * 0.6 > (6 if (x // 2 + y // 2) % 2 else -14)
            d.rectangle([cx + x, cy + y, cx + x + 1, cy + y + 1], fill=YELLOW if lit else RED)
    d.line(front, fill=WHITE, width=6)
    if n // 8 % 2 == 0 or L.TITLE + n >= L.START:
        write(img, 72, 218, "PRESS SPACE", WHITE, (2, 1))
    return img


def ship_x(f):
    """The ship's left."""
    x = 140.0
    for spans, way in ((L.LEFT, -1), (L.RIGHT, 1)):
        x += sum(way * 5.0 * min(L.HELD, max(0, f - start)) for start in spans)
    return x


def moth_at(column, rank, f):
    return 24 + column * 58 + 18 * math.sin((f - L.GAME) * 0.045), 34 + rank * 34 + 3 * math.sin(f * 0.09 + column)


def hits():
    """The moths shot down: {(column, rank): (when, the shot's start)}, each shot straight up from the ship's nose."""
    down = {}
    for start in L.FIRE:
        for rank in reversed(range(RANKS)):
            f = start + RISE
            struck = [c for c in range(COLUMNS) if (c, rank) not in down and abs(moth_at(c, rank, f)[0] - ship_x(start)) < 20]
            if struck:
                down[(struck[0], rank)] = (f, start)
                break
    return down


HITS = hits()


def burst(img, x, y, age):
    d = ImageDraw.Draw(img)
    for k in range(10):
        a, r = math.radians(36 * k + 11), 5 + 3.6 * age
        u, v = 2 * round((x + 20 + r * math.cos(a)) / 2), round(y + 12 + r * math.sin(a))
        d.rectangle([u, v, u + 5, v + 4], fill=(WHITE, YELLOW, RED)[min(2, age // 3)])


def shots(img, f):
    d, aimed = ImageDraw.Draw(img), {start: moth for moth, (_, start) in HITS.items()}
    for start in L.FIRE:
        if start <= f < start + 2 * RISE:
            foot = moth_at(*aimed[start], start + RISE)[1] + 20 if start in aimed else -20
            y, x = GUN - (GUN - 60) * phase(f, start, start + RISE), 2 * round(ship_x(start) / 2) + 18
            if y > foot and (start in aimed or f < start + RISE):
                d.rectangle([x, y, x + 3, y + 13], fill=YELLOW)


def game(f):
    img = picture()
    stars(img, f)
    for rank in range(RANKS):
        for column in range(COLUMNS):
            when = HITS.get((column, rank), (L.LENGTH, 0))[0]
            if f < when:
                sprite(img, MOTHS[(f // 6 + column) % 2], *moth_at(column, rank, f), MOTH2 if rank == 0 else None)
            elif f < when + 9:
                burst(img, *moth_at(column, rank, when), f - when)
    shots(img, f)
    sprite(img, SHIP, ship_x(f), GUN)
    write(img, 8, 8, "SCORE", YELLOW, (2, 1))
    write(img, 104, 8, f"{sum(f >= when for when, _ in HITS.values()) * 30:04d}", WHITE, (2, 1))
    write(img, 200, 8, "SHIPS", YELLOW, (2, 1))
    write(img, 296, 8, "3", WHITE, (2, 1))
    return img


# ---- The glass -------------------------------------------------------------------------------------------------------

def glass(shown):
    """The television's glass (SCREEN_PX) with a picture on it: a tube's soft dots, darker towards its corners, its black a
    lit room's dark grey, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    image = Image.new("RGB", L.FRAME_PX)
    image.paste(shown, L.PICTURE_AT)
    image = image.resize(size, Image.NEAREST).filter(ImageFilter.GaussianBlur(0.7))
    image = Image.blend(image, Image.new("RGB", size, (112, 120, 118)), 0.16)
    vignette = Image.new("L", size, 0)
    ImageDraw.Draw(vignette).rounded_rectangle([w * 0.04, h * 0.05, w * 0.96, h * 0.95], radius=w * 0.12, fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(w * 0.06))
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.35), vignette)
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=18)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
