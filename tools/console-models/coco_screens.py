"""The TRS-80 Color Computer card's screens, drawn with Pillow: the start-up message, the Program Pak's game (its title and its play)
and the television's glass over them. coco_print.py makes the glass's still of the start-up screen, coco_video.py the card's video.

The start-up message is Extended Color BASIC's, laid out as in a later version's screen on Wikimedia Commons (Coco2boot.png, public
domain), whose cursor is a blue block too. The video chip (a Motorola 6847) writes in capitals, 32 columns by 16 rows, dark on green in
a black border; its characters (GLYPHS) are drawn by eye after a picture of its set.

The game is made up: Hive Hustle, one of tools/made-up-games's names, drawn here. It is in the way American games were drawn for this
machine: 256 x 192 in black and white, where a television shows alternate dots as blue or orange, so 128 x 192 in four colours.
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coco_layout as L  # noqa: E402

GREEN, INK, BLACK, CURSOR = (32, 214, 28), (0, 124, 0), (12, 14, 10), (38, 40, 236)
HUES = dict(w=(236, 238, 232), b=(60, 98, 250), o=(255, 124, 34), k=BLACK)

# Each character's seven rows, five dots a row, its left first (two hexadecimal digits a row).
GLYPHS = {
    "A": "040A11111F1111", "B": "1E09090E09091E", "C": "0E11101010110E", "D": "1E09090909091E", "E": "1F10101E10101F",
    "F": "1F10101E101010", "G": "0F10101311110F", "H": "1111111F111111", "I": "0E04040404040E", "K": "11121418141211",
    "L": "1010101010101F", "M": "111B1515111111", "N": "11191513111111", "O": "1F11111111111F", "P": "1E11111E101010",
    "R": "1E11111E141211", "S": "0E11080402110E", "T": "1F040404040404", "U": "1111111111110E", "V": "1111110A0A0404",
    "X": "11110A040A1111", "Y": "11110A04040404", "0": "0C12121212120C", "1": "040C040404040E", "2": "0E11010E10101F",
    "3": "0E11010601110E", "4": "02060A1F020202", "5": "1F101E0101110E", "6": "0E10101E11110E", "7": "1F010204081010",
    "8": "0E11110E11110E", "9": "0E11110F01010E", "(": "02040808080402", ")": "08040202020408", ".": "00000000000C0C",
    " ": "00000000000000"}
MESSAGE = ("EXTENDED COLOR BASIC 1.0", "COPYRIGHT (C) 1980 BY TANDY", "UNDER LICENSE FROM MICROSOFT", "", "OK")

# The sprites, a letter a block (BLOCK dots) of a colour; the bee's and the wasps' wings beat.
BEE = (("..ww.ww.", "..wwwww.", ".ooooo..", "wowowowo", "wowowoww", ".ooooo.."),
       ("........", ".ww..ww.", ".ooooo..", "wowowowo", "wowowoww", ".ooooo.."))
WASP = (("b.w..w.b", ".bbbbbb.", "bbwbbwbb", "bbbbbbbb", ".b.bb.b."), ("..w..w..", "bbbbbbbb", "bbwbbwbb", ".bbbbbb.", "b..bb..b"))
BLOCK = (2, 2)

MAZE, CELL_PX, MAZE_AT = (12, 8), (20, 20), (8, 26)             # its cells across and down, their size, its corner
STEP = dict(R=(1, 0), L=(-1, 0), U=(0, -1), D=(0, 1))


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


def prompt():
    img = plain(GREEN)
    for row, line in enumerate(MESSAGE):
        write(img, 0, 12 * row, line, INK)
    ImageDraw.Draw(img).rectangle([0, 60, 7, 71], fill=CURSOR)
    return img


def sprite(img, rows, x, y, scale=1):
    d, (w, h) = ImageDraw.Draw(img), (BLOCK[0] * scale, BLOCK[1] * scale)
    for j, row in enumerate(rows):
        for i, dot in enumerate(row):
            if dot != ".":
                a, b = 2 * round(x / 2) + i * w, round(y) + j * h
                d.rectangle([a, b, a + w - 1, b + h - 1], fill=HUES[dot])


# ---- The game --------------------------------------------------------------------------------------------------------

def route():
    """The cells the bee passes through, from its first."""
    cells = [(0, 1)]
    for move in L.MOVES:
        dx, dy = STEP[move]
        cells.append((cells[-1][0] + dx, cells[-1][1] + dy))
    return cells


ROUTE = route()


def openings():
    """The maze: which neighbours each cell opens onto, a tree grown at random that has the bee's route in it, and a few more ways."""
    dice, joined, seen = random.Random(11), set(), set(ROUTE)
    for a, b in zip(ROUTE, ROUTE[1:]):
        joined.add(frozenset((a, b)))
    edge = list(seen)
    while edge:
        cell = dice.choice(edge)
        ways = [(cell[0] + dx, cell[1] + dy) for dx, dy in STEP.values()]
        ways = [w for w in ways if 0 <= w[0] < MAZE[0] and 0 <= w[1] < MAZE[1] and w not in seen]
        if not ways:
            edge.remove(cell)
            continue
        way = dice.choice(ways)
        joined.add(frozenset((cell, way)))
        seen.add(way)
        edge.append(way)
    for _ in range(9):
        x, y = dice.randrange(MAZE[0] - 1), dice.randrange(MAZE[1])
        joined.add(frozenset(((x, y), (x + 1, y))))
    return joined


JOINED = openings()


def corner(cell):
    return MAZE_AT[0] + cell[0] * CELL_PX[0], MAZE_AT[1] + cell[1] * CELL_PX[1]


def maze():
    """The comb's walls, four dots thick."""
    img = plain(BLACK)
    d, (w, h) = ImageDraw.Draw(img), CELL_PX
    x0, y0 = MAZE_AT
    x1, y1 = corner(MAZE)
    d.rectangle([x0 - 2, y0 - 2, x1 + 1, y1 + 1], outline=HUES["o"], width=4)
    for x in range(MAZE[0]):
        for y in range(MAZE[1]):
            a, b = corner((x, y))
            if x and frozenset(((x - 1, y), (x, y))) not in JOINED:
                d.rectangle([a - 2, b - 2, a + 1, b + h + 1], fill=HUES["o"])
            if y and frozenset(((x, y - 1), (x, y))) not in JOINED:
                d.rectangle([a - 2, b - 2, a + w + 1, b + 1], fill=HUES["o"])
    return img


WALLS = maze()


def along(t, offset=0):
    """Where on its route something is after t cells, its corner in the picture."""
    t = min(len(ROUTE) - 1, max(0.0, t - offset))
    a, b = corner(ROUTE[int(t)]), corner(ROUTE[min(len(ROUTE) - 1, int(t) + 1)])
    return tuple(p + (q - p) * (t - int(t)) for p, q in zip(a, b))


def title(n):
    """The game's title, and what to press."""
    img = plain(BLACK)
    d = ImageDraw.Draw(img)
    for x, y in ((22, 108), (46, 122), (22, 136), (208, 108), (232, 122), (208, 136)):             # honeycomb at both sides
        comb = [(x + 13 * math.cos(math.radians(60 * k)), y + 13 * math.sin(math.radians(60 * k))) for k in range(7)]
        d.line(comb, fill=HUES["o"], width=4)
    write(img, 62, 4, "HIVE", HUES["b"], (4, 5))
    write(img, 58, 0, "HIVE", HUES["w"], (4, 5))
    write(img, 34, 46, "HUSTLE", HUES["b"], (4, 5))
    write(img, 30, 42, "HUSTLE", HUES["o"], (4, 5))
    sprite(img, BEE[n // 4 % 2], 104, 102 + 4 * math.sin(n * 0.2), 3)
    if n // 8 % 2 == 0 or L.ON + 4 + n >= L.START:
        write(img, 28, 150, "PRESS BUTTON", HUES["w"], (2, 2))
    return img


def play(f):
    """The bee after the honey, a wasp behind it and another in the comb's corner."""
    img = WALLS.copy()
    d, t = ImageDraw.Draw(img), (f - L.GAME) / L.CELL
    eaten = set(ROUTE[:int(t + 0.6) + 1])
    for x in range(MAZE[0]):
        for y in range(MAZE[1]):
            if (x, y) not in eaten:
                a, b = corner((x, y))
                d.rectangle([a + 8, b + 8, a + 11, b + 11], fill=HUES["w"])
    for k, (a, b) in enumerate((along(t, 5.0), corner((10 + math.sin(f * 0.06), 7)))):
        sprite(img, WASP[(f // 4 + k) % 2], a + 2, b + 5)
    a, b = along(t)
    sprite(img, BEE[f // 2 % 2], a + 2, b + 4)
    write(img, 0, -2, "SCORE", HUES["b"], (2, 2))
    write(img, 92, -2, f"{len(eaten) * 10:04d}", HUES["w"], (2, 2))
    write(img, 192, -2, "UP3", HUES["o"], (2, 2))
    return img


def shown(f):
    """The picture at a frame of the clip and its border, or nothing while the computer is off."""
    if f < L.OFF or f >= L.ON_2 + 3:
        return prompt(), BLACK
    if f < L.ON + 4 or f >= L.OFF_2:
        return None, None
    return (title(f - L.ON - 4) if f < L.GAME else play(f)), BLACK


def screen(f):
    """The television's glass (SCREEN_PX) at a frame of the clip: a tube's soft dots, darker towards its corners, its black a lit
    room's dark grey, and a faint sheen."""
    picture, border = shown(f)
    size = w, h = L.SCREEN_PX
    image = Image.new("RGB", L.FRAME_PX, border or BLACK)
    if picture:
        image.paste(picture, L.PICTURE_AT)
    image = image.resize(size, Image.NEAREST).filter(ImageFilter.GaussianBlur(0.7))
    image = Image.blend(image, Image.new("RGB", size, (112, 118, 116)), 0.12)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.03, h * 0.04, w * 0.97, h * 0.96], radius=w * 0.1, fill=255)
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.35), edge.filter(ImageFilter.GaussianBlur(w * 0.05)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=18)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
