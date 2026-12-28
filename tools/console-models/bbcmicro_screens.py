"""The BBC Micro card's screen, drawn with Pillow and numpy: Mode 7's pages (the banner, the disc's boot file at the prompt, the
game's title in teletext's blocks), the game played in Mode 2, and the Cub's glass over them. bbcmicro_print.py makes the
glass's still of the banner, bbcmicro_video.py the card's video. The game, Odyssey, is made up.

Mode 7 is 40 columns by 25 rows of the teletext chip's characters, each 5 x 9 dots in a cell of 6 x 10, drawn at twice that with
its half dots put in between dots that touch at a corner, as the chip (the SAA5050) does; or, in its graphics, two by three blocks.
A cell has one colour, and changing it takes a cell. Mode 2 is 160 x 256 in eight colours.

The characters' dots (GLYPHS) are read from the 10-pixel specimen of Bedstead, Ben Harris's copy of the chip's own shapes, which he has
put in the public domain (bjh21.me.uk/bedstead).
"""

import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bbcmicro_layout as L  # noqa: E402
from retro_pc_layout import phase  # noqa: E402

BLACK, RED, GREEN, YELLOW, BLUE, MAGENTA, CYAN, WHITE = ((255 * (k & 1), 255 * (k >> 1 & 1), 255 * (k >> 2 & 1)) for k in range(8))
COLUMNS, ROWS = 40, 25

# Space to tilde: each character's 6 x 10 cell, a bit a dot, its top left first.
GLYPHS = """
    000000000000000 004104104004000 00a28a000000000 00a29f29f28a000 00e55438554e000 0186421084c3000 00851421548d000
    004104000000000 002108208102000 008102082108000 00454e10e544000 0001047c4100000 000000000104200 000000380000000
    000000000004000 000042108400000 004291451284000 00430410410e000 00e44118841f000 01f04218144e000 00218a49f082000
    01f41e04144e000 00621079144e000 01f042108208000 00e45139144e000 00e4513c108c000 000004000004000 000004000104200
    002108408102000 00001f01f000000 008102042108000 00e442104004000 00e45755740e000 00429145f451000 01e45179145e000
    00e45041044e000 01e45145145e000 01f41079041f000 01f410790410000 00e45041344f000 0114517d1451000 00e10410410e000
    00104104144e000 011494614491000 01041041041f000 0116d5551451000 011459553451000 00e45145144e000 01e451790410000
    00e45145548d000 01e451794491000 00e45038144e000 01f104104104000 01145145144e000 01145128a104000 01145155554a000
    01144a10a451000 01144a104104000 01f04210841f000 00f20820820f000 000408102040000 01e08208209e000 004291000000000
    00000000001f000 008102000000000 00000e04f44f000 01041e45145e000 00000f41040f000 00104f45144f000 00000e45f40e000
    002104384104000 00000f45144f04e 01041e451451000 00400c10410e000 004004104104108 00820928c289000 00c10410410e000
    00001a555555000 00001e451451000 00000e45144e000 00001e45145e410 00000f45144f041 00000b308208000 00000f40e05e000
    00410e104102000 00001145144f000 00001144a284000 00001145554a000 000011284291000 00001145144f04e 00001f08421f000
    003104204103000 004104104104000 018104084118000 008542000000000
""".split()


def dots(character):
    """A character's cell: 10 rows of 6 dots."""
    bits = int(GLYPHS[ord(character) - 32], 16)
    return np.array([bits >> k & 1 for k in range(59, -1, -1)], bool).reshape(10, 6)


def rounded(cell):
    """The chip's own smoothing: a cell at twice its size, with a half dot in each corner between two dots that touch only there."""
    big = np.kron(cell, np.ones((2, 2), bool)).astype(bool)
    at = lambda y, x: 0 <= y < 10 and 0 <= x < 6 and cell[y, x]  # noqa: E731
    for y in range(10):
        for x in range(6):
            for dy, dx in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                if not cell[y, x] and at(y + dy, x) and at(y, x + dx) and not at(y + dy, x + dx):
                    big[2 * y + (dy > 0), 2 * x + (dx > 0)] = True
    return big


# ---- Mode 7 ----------------------------------------------------------------------------------------------------------

class Page:
    """A Mode 7 page: 480 x 500, 12 x 20 a cell."""

    def __init__(self):
        self.light = np.zeros((ROWS * 20, COLUMNS * 12, 3), np.uint8)

    def write(self, row, column, words, colour=WHITE, double=False):
        for k, character in enumerate(words):
            cell = rounded(dots(character))
            if double:                                         # two rows high
                cell = np.repeat(cell, 2, axis=0)
            self.light[row * 20:row * 20 + len(cell), (column + k) * 12:(column + k + 1) * 12][cell] = colour

    def blocks(self, row, column, art, colour):
        """Teletext graphics: art's rows of # on the grid of 80 x 75 blocks, from a cell's corner."""
        heights = (0, 6, 14, 20)
        for j, line in enumerate(art):
            y = (row + j // 3) * 20
            for i, mark in enumerate(line):
                if mark == "#":
                    x = column * 12 + i * 6
                    self.light[y + heights[j % 3]:y + heights[j % 3 + 1], x:x + 6] = colour

    def picture(self):
        return Image.fromarray(self.light).resize(L.PICTURE[2:], Image.BOX)


def prompt(memory, typed="", cursor=True):
    """What the machine starts with: `memory` is what follows BBC Computer (32K when it's switched on or reset with Control and Break,
    nothing after Break alone); then the filing system, the language and its prompt."""
    page = Page()
    for row, words in ((1, "BBC Computer" + memory), (3, "Acorn DFS"), (5, "BASIC"), (7, ">" + typed)):
        page.write(row, 0, words)
    if cursor:
        page.light[7 * 20 + 16:7 * 20 + 20, (1 + len(typed)) * 12:(2 + len(typed)) * 12] = WHITE
    return page.picture()


LETTERS = dict(
    O=(".######.", "########", "##....##", "##....##", "##....##", "##....##", "##....##", "########", ".######."),
    D=("#######.", "########", "##....##", "##....##", "##....##", "##....##", "##....##", "########", "#######."),
    Y=("##....##", "##....##", "##....##", "########", ".######.", "...##...", "...##...", "...##...", "...##..."),
    S=(".#######", "########", "##......", "#######.", ".#######", "......##", "......##", "########", "#######."),
    E=("########", "########", "##......", "######..", "######..", "##......", "##......", "########", "########"))
SHIP = ("....##..............", "....####............", "##..######..........", "..############......", "##..###############.",
        "....################", "##..###############.", "..############......", "##..######..........", "....####............",
        "....##..............")


def planet(radius=11.5, wide=30, tall=27):
    """A ringed planet in blocks; the ring passes behind its top and in front of its foot, a dark line round it."""
    art = []
    for j in range(tall):
        y, line = j - (tall - 1) / 2, ""
        for i in range(wide):
            x = i - (wide - 1) / 2
            tilt = y + 0.32 * x
            ring = (x / 14.6) ** 2 + (tilt / 4.6) ** 2
            on_ring, near = 0.72 < ring < 1.12, 0.45 < ring < 1.4
            ball = x * x + (y * 1.13) ** 2 < radius ** 2
            front = tilt > 0
            line += "#" if (on_ring and (front or not ball)) or (ball and not (near and front)) else "."
        art.append(line)
    return art


def title(rows=ROWS):
    """The game's title, a teletext page, as far down as `rows`."""
    page = Page()
    word = ["..".join(LETTERS[c][j] for c in "ODYSSEY") for j in range(9)]
    page.blocks(1, 3, word, YELLOW)
    page.blocks(5, 3, ["#" * 68], RED)
    page.blocks(9, 4, SHIP, CYAN)
    page.blocks(7, 22, planet(), YELLOW)
    for row, column in ((7, 6), (8, 17), (13, 18), (15, 8), (16, 15), (14, 2)):
        page.write(row, column, ".")
    page.write(18, 9, "PRESS SPACE TO LAUNCH", CYAN, double=True)
    page.write(22, 7, "Z X  STEER", GREEN)
    page.write(22, 21, "RETURN  FIRE", GREEN)
    page.light[rows * 20:] = 0
    return page.picture()


# ---- Mode 2 ----------------------------------------------------------------------------------------------------------

SPEED, HOME = 1.35, 56.0                        # how far the craft goes a frame, and where it starts: Mode 2's pixels are twice as wide as high
GUN, HIT = 204, 96                              # the rows its shots start from, and reach the rock on
SHOT = 9.0                                      # rows a frame


def steered(f):
    """Where the craft is at frame f."""
    x = HOME
    for way, spans in ((1, L.STEER["x"]), (-1, L.STEER["z"])):
        x += way * SPEED * sum(max(0.0, min(f, end) - start) for start, end in spans)
    return x


def craft(draw, x, y, f):
    """The player's craft, its nose at (x, y): 18 pixels wide and 40 rows tall."""
    x = round(x)
    for side in (-1, 1):
        draw.polygon([(x + side * 2, y + 14), (x + side * 9, y + 30), (x + side * 9, y + 36), (x + side * 2, y + 30)], fill=CYAN)
        draw.rectangle([min(x + side * 4, x + side * 6), y + 31, max(x + side * 4, x + side * 6), y + 35], fill=RED)
        draw.rectangle([min(x + side * 4, x + side * 6), y + 36, max(x + side * 4, x + side * 6), y + 39 + 3 * (f // 3 % 2)], fill=YELLOW)
    draw.polygon([(x, y), (x + 3, y + 14), (x + 3, y + 33), (x - 3, y + 33), (x - 3, y + 14)], fill=WHITE)
    draw.rectangle([x - 1, y + 13, x + 1, y + 20], fill=BLUE)


def rock(draw, x, y):
    """A rock, its middle at (x, y): 20 pixels wide and 38 rows tall."""
    x, y = round(x), round(y)
    draw.polygon([(x - 4, y - 19), (x + 5, y - 17), (x + 10, y - 6), (x + 9, y + 9), (x + 3, y + 19), (x - 6, y + 16), (x - 10, y + 4),
                  (x - 9, y - 9)], fill=MAGENTA)
    for dx, dy, r in ((-3, -6, 2), (4, 2, 3), (-4, 8, 1), (3, -12, 1)):
        draw.ellipse([x + dx - r, y + dy - 2 * r, x + dx + r, y + dy + 2 * r], fill=RED)
    draw.line([(x - 8, y - 8), (x - 4, y - 17), (x + 3, y - 16)], fill=WHITE)


def label(image, words, x, y, colour):
    """The game's own lettering: the capitals' 5 x 7 dots, two rows a dot."""
    pixels = image.load()
    for k, character in enumerate(words):
        for j, i in zip(*np.nonzero(dots(character)[1:8])):
            for row in (0, 1):
                pixels[int(x + 6 * k + i), int(y + 2 * j + row)] = colour


def burst(image, x, y, age):
    """A rock breaking up: its pieces fly apart, white, then yellow, then red."""
    rng, pixels, colour = random.Random(int(x) * 7), image.load(), (WHITE, YELLOW, YELLOW, RED)[min(3, age // 3)]
    for _ in range(46):
        turn, far = rng.uniform(0, 2 * math.pi), rng.uniform(0.25, 1.0) * (4 + 1.6 * age)
        px, py = round(x + far * math.cos(turn)), round(y + 1.9 * far * math.sin(turn))
        for at in ((px, py), (px, py + 1)):
            if 0 <= at[0] < 160 and 16 <= at[1] < 256:
                pixels[at] = colour


def game(f):
    """The game at frame f: the craft flies up through the rocks, and each shot breaks one."""
    image, t = Image.new("RGB", (160, 256)), f - L.PLAY
    pixels, draw, rng = image.load(), ImageDraw.Draw(image), random.Random(32)
    for k in range(54):
        x, y, near = rng.randrange(160), rng.randrange(240), k % 3
        pixels[x, 16 + (y + (near + 1) * t) % 240] = (BLUE, CYAN, WHITE)[near]
    score, flight = 0, (GUN - HIT) / SHOT
    for k, fired in enumerate(L.FIRE):
        x, struck = steered(fired), fired + flight
        age = f - math.ceil(struck)
        if age < 0:
            rock(draw, x, HIT - 18 + (f - struck) * (2.2 + 0.3 * (k % 3)))
        elif age < 12:
            burst(image, x, HIT - 16, age)
        score += 150 if age >= 0 else 0
        if fired <= f < struck:
            y = round(GUN - SHOT * (f - fired))
            draw.rectangle([round(x) - 1, y - 14, round(x), y], fill=YELLOW)
    for x, start, slide in ((18, -10, 0.05), (140, 70, -0.04), (118, -170, 0.03), (22, -260, -0.02)):               # some go by
        rock(draw, x + slide * t, start + 2.0 * t)
    craft(draw, steered(f), GUN, f)
    draw.rectangle([0, 0, 159, 17], fill=BLACK)
    label(image, "SCORE", 2, 1, CYAN)
    label(image, f"{score:05d}".replace("0", "O"), 38, 1, WHITE)
    label(image, "SHIPS", 110, 1, CYAN)
    label(image, "3", 146, 1, WHITE)
    return image.resize((480, 512), Image.NEAREST).resize(L.PICTURE[2:], Image.BOX)


# ---- The glass -------------------------------------------------------------------------------------------------------

SWELL = 11.0                                    # how far the lit face's edges swell out in their middles, in pixels


def barrel(cx, cy, w, h, r, swell):
    """A rounded rectangle's outline, its sides swelling out."""
    out = []
    for sx, sy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        out += [(cx + sx * (w / 2 - r) + r * math.cos(math.radians(start + 15 * k)), cy + sy * (h / 2 - r) + r * math.sin(math.radians(start + 15 * k)))
                for k in range(7)]
        (ax, ay), side = out[-1], (w - 2 * r if start in (0, 180) else h - 2 * r)
        turn = math.radians(start + 90)
        for k in range(1, 12):                                 # the side that follows, bowed outwards
            t = k / 12
            out.append((ax - math.sin(turn) * side * t + math.cos(turn) * swell * 4 * t * (1 - t),
                        ay + math.cos(turn) * side * t + math.sin(turn) * swell * 4 * t * (1 - t)))
    return out


def glass_image(picture=None):
    """The Cub's glass at VIDEO_PX: its dark edge, its grey face, and the picture's light on that."""
    size = L.VIDEO_PX
    x0, y0, x1, y1 = L.FACE
    mask = Image.new("L", size, 0)
    edge = barrel((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 - 2 * SWELL, y1 - y0 - 2 * SWELL, 22.0, SWELL)
    ImageDraw.Draw(mask).polygon([(round(x), round(y)) for x, y in edge], fill=255)
    fall = np.linspace(1.18, 0.82, size[1])[:, None, None]                 # the room's light on the glass, less towards its foot
    face = Image.fromarray(np.clip(np.array([37, 43, 46]) * fall * np.ones((1, size[0], 1)), 0, 255).astype(np.uint8))
    image = Image.composite(face, Image.new("RGB", size, (9, 9, 10)), mask.filter(ImageFilter.GaussianBlur(1.6)))
    if picture is None:
        return image
    light = Image.new("RGB", size)
    light.paste(picture, L.PICTURE[:2])
    glow = light.filter(ImageFilter.GaussianBlur(5)).point(lambda v: v * 0.22)
    return ImageChops.add(ImageChops.lighter(image, light.filter(ImageFilter.GaussianBlur(0.45))), glow)


def picture(f):
    """What the computer shows at frame f of the clip; nothing while it changes mode."""
    if f < L.BANNER - 4 or f >= L.AGAIN + 4:
        on = f < L.BOOT - 20 and f // 10 % 2 == 0 or f < 10 or f >= L.LENGTH - 10 or f // 10 % 2 == 0
        return prompt(" 32K", cursor=on)
    if f < L.BANNER or f >= L.RESET + 4 or L.TITLE[0] - 4 <= f < L.TITLE[0] or L.START + 3 <= f < L.PLAY:
        return None
    if f < L.TITLE[0]:
        return prompt("", 'CHAIN"ODYSSEY"'[:round(14 * phase(f, *L.TYPED))])
    if f < L.PLAY:
        return title(round(ROWS * phase(f, *L.TITLE)))
    return game(f)
