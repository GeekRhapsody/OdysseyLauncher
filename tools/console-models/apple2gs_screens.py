"""What the Apple IIGS card's monitor shows, for its video and the glass's still (apple2gs_video.py, apple2gs_print.py): Check
startup device!, the apple sliding along under it; Apple IIgs, the machine's name as it starts; Welcome to the IIGS, its
thermometer filling; and a made-up game, Odyssey, its title and a moment of play.

The words and their places are those of screens recorded from a real one. Each picture is drawn on 640 x 400 (the text screen's
280 x 192 and super hi-res's 320 x 200 at two pixels each), then set in the glass, the border's colour out to its edges. The text
screens' words are larger than life, by up to two thirds, and Welcome's box by a half, so that they can be made out on a card.
System Python (numpy, Pillow).
"""

import math
import random

from PIL import Image, ImageDraw, ImageFont

import apple2gs_layout as L
from apple2_screens import LETTERS as CAPITALS
from psp_print import ship
from windows_pc_print import FONTS

W, H = 640, 400
PICTURE = (512, 370)                                # the picture within the glass, in its pixels; the rest is border
BLUE, WHITE, INK = (42, 54, 226), (246, 250, 255), (14, 14, 24)
FRAME = (84, 88, 136)                               # Welcome's thin black frame, so wide that it doesn't break up in the grid
STEP = (112, 128, 236)                              # GS/OS's blue and white stripes, which only shimmer at a card's size

SMALL = {letter: bytes.fromhex(rows) for letter, rows in (pair.split("=") for pair in """
M=111B1515111111 a=00000E010F110F c=00000E1010110E d=01010F1111110F g=00000F11110F010E h=10101E11111111 i=04000C0404040E k=101011121C1211
m=00001A15151511 n=00001E11111111 o=00000E1111110E p=00001E11111E1010 r=00001619101010 s=00000F100E011E t=08081E08080906 u=0000111111130D
v=00001111110A04 y=00001111110F010E !=04040404040004 .=00000000000004 ,=0000000000040408 -=0000001F000000""".split())}
LETTERS = {**CAPITALS, **SMALL}
SLIDER = ("....##..", "...##...", ".##..##.", "########", "######..", "######..", "########", ".######.")


def text(d, x, y, words, size, colour=WHITE):
    """Words in the text screen's letters about x, their top at y; size: how many pixels to one of its own."""
    left = x - len(words) * 7 * size / 2
    for k, letter in enumerate(words):
        for row, line in enumerate(LETTERS.get(letter, b"")):
            for column in range(5):
                if line >> (4 - column) & 1:
                    x0, y0 = left + (k * 7 + 1 + column) * size, y + row * size
                    d.rectangle([x0, y0, x0 + size * 1.4, y0 + size * 1.3], fill=colour)


def paper(colour):
    img = Image.new("RGB", (W, H), colour)
    return img, ImageDraw.Draw(img)


def missing(f):
    """No disk: the message, and the apple sliding to and fro along its line, up over what it has yet to pass."""
    img, d = paper(BLUE)
    text(d, W / 2, 84, "Check startup device!", 3.6)
    t = f % 120 / 120
    x, foot, size = 64 + 512 * (2 * t if t < 0.5 else 2 - 2 * t), 214, 5.0
    d.rectangle([24, foot - 8, x - 22, foot], fill=WHITE)
    d.rectangle([x + 22, foot - 40, W - 24, foot - 32], fill=WHITE)
    for row, line in enumerate(SLIDER):
        for column, on in enumerate(line):
            if on == "#":
                x0, y0 = x + (column - 4) * size, foot - (8 - row) * size
                d.rectangle([x0, y0, x0 + size, y0 + size], fill=WHITE)
    return img


def name():
    """What it shows as it starts."""
    img, d = paper(BLUE)
    text(d, W / 2, 16, "Apple IIgs", 3.6)
    for y, words in ((292, "Copyright Apple Computer, Inc. 1977-1989"), (328, "All Rights Reserved."), (364, "ROM Version 3")):
        text(d, W / 2, y, words, 2.1)
    return img


def welcome(t):
    """GS/OS starting, t of its thermometer full."""
    img, d = paper(STEP)
    d.rectangle([68, 110, W - 69, 278], fill=WHITE)
    d.rectangle([74, 116, W - 75, 272], fill=FRAME)
    d.rectangle([85, 127, W - 86, 261], fill=WHITE)
    small_set(d, 152, 194)
    face = ImageFont.truetype(FONTS + "ARIALNB.TTF", 37)
    d.text((388, 178), "Welcome to the IIGS", font=face, fill=INK, anchor="mm")
    d.rectangle([244, 204, 532, 240], fill=FRAME)
    d.rectangle([252, 212, 524, 232], fill=WHITE)
    d.rectangle([252, 212, 252 + 272 * min(1.0, max(0.02, t)), 232], fill=(188, 24, 30))
    return img


def small_set(d, x, y):
    """The little computer in Welcome's box: a monitor on its IIGS, seen from a corner."""
    def block(x0, y0, wide, deep, tall):
        top = [(x0, y0), (x0 + wide, y0 + wide / 2), (x0 + wide + deep, y0 + wide / 2 - deep / 2), (x0 + deep, y0 - deep / 2)]
        d.polygon(top, fill=WHITE, outline=INK, width=4)
        d.polygon([top[0], top[1], (top[1][0], top[1][1] + tall), (x0, y0 + tall)], fill=WHITE, outline=INK, width=4)
        d.polygon([top[1], top[2], (top[2][0], top[2][1] + tall), (top[1][0], top[1][1] + tall)], fill=(196, 200, 216), outline=INK, width=4)
    block(x - 44, y + 6, 44, 48, 18)
    block(x - 38, y - 36, 36, 38, 36)
    d.polygon([(x - 32, y - 26), (x - 8, y - 14), (x - 8, y + 8), (x - 32, y - 4)], fill=BLUE)


# ---- The game --------------------------------------------------------------------------------------------------------

SKY = [(10, 8, 40), (24, 14, 66), (48, 22, 92), (86, 32, 112), (138, 48, 118)]
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
LINE = 160                                          # where the panel under the game starts, of super hi-res's 200 lines


def sky(tall):
    """A dusk in five colours, stepped with a pattern as sixteen-colour pictures were; super hi-res's own pixels."""
    img = Image.new("RGB", (W // 2, H // 2))
    px = img.load()
    for y in range(H // 2):
        at = min(0.999, y / tall) * (len(SKY) - 1)
        for x in range(W // 2):
            px[x, y] = SKY[min(len(SKY) - 1, int(at + (BAYER[y % 4][x % 4] + 0.5) / 16))]
    return img


def stars(d, seed, count, shift, colour, tall, size=1):
    place = random.Random(seed)
    for _ in range(count):
        x, y = place.randrange(400), place.randrange(tall)
        x = (x - shift) % 400 - 20
        d.rectangle([x, y, x + size, y + size], fill=colour)


def planet(d, x, y, r):
    """A ringed planet, its night side to the right; super hi-res's pixels are taller than wide, so it's drawn flatter."""
    v = 0.86 * r
    d.ellipse([x - r, y - v, x + r, y + v], fill=(214, 92, 52))
    d.ellipse([x - r, y - v, x + r * 0.62, y + v * 0.86], fill=(244, 148, 70))
    d.ellipse([x - r * 0.86, y - v * 0.9, x + r * 0.2, y + v * 0.42], fill=(255, 196, 108))
    d.arc([x - r * 1.75, y - v * 0.42, x + r * 1.75, y + v * 0.42], -32, 212, fill=(236, 226, 255), width=max(3, round(r * 0.13)))


def craft(d, x, y, s):
    """The player's ship, its flame behind it."""
    ship(d, x, y, s, (236, 240, 255), (255, 176, 48))
    d.polygon([(x + 5 * s, y - 1.6 * s), (x - 1 * s, y - 2.4 * s), (x - 1 * s, y - 0.4 * s), (x + 9 * s, y - 0.2 * s)], fill=(70, 150, 255))


BACKDROPS = {"title": sky(200), "game": sky(LINE)}


def title(f):
    """Odyssey's title, its last line blinking until RETURN goes down."""
    img = BACKDROPS["title"].copy()
    d = ImageDraw.Draw(img)
    stars(d, 4, 60, 0, (190, 196, 255), 130)
    planet(d, 232, 128, 38)
    craft(d, 92, 132, 2.6)
    for y, x in ((118, 12), (132, 4), (146, 12)):
        d.rectangle([x, y, x + 34, y + 2], fill=(120, 180, 255))
    big = img.resize((W, H), Image.NEAREST)
    d = ImageDraw.Draw(big)
    face = ImageFont.truetype(FONTS + "ariblk.ttf", 104)
    d.text((W / 2 + 6, 82), "ODYSSEY", font=face, fill=(60, 14, 70), anchor="mm")
    letters = Image.new("L", (W, H), 0)
    ImageDraw.Draw(letters).text((W / 2, 76), "ODYSSEY", font=face, fill=255, anchor="mm")
    bands = Image.new("RGB", (W, H), (255, 238, 150))
    for y, colour in ((66, (255, 204, 70)), (84, (255, 150, 50)), (100, (238, 92, 60))):
        ImageDraw.Draw(bands).rectangle([0, y, W, H], fill=colour)
    big.paste(bands, (0, 0), letters)
    if f >= L.RETURN or (f - L.TITLE[0]) % 20 < 14:
        text(d, W / 2, 356, "PRESS RETURN", 3.4, WHITE)
    return big


def held(name, f):
    return any(a <= f < b for a, b in L.TAPS[name])


class Game:
    """The game from L.GAME on, worked out frame by frame: the ship climbs and dives with the arrow keys and fires with the space
    bar; saucers come from the right in a wave."""

    WAVE = [(210 + 34 * (k % 3) + 96 * (k // 3), 34 + 38 * ((k * 2) % 3), k) for k in range(12)]

    def __init__(self):
        self.frames, y, shots, bursts, gone, score = [], 84.0, [], [], set(), 12400
        for f in range(*L.GAME):
            y = min(LINE - 18.0, max(20.0, y + 2.3 * (held("down", f) - held("up", f))))
            if any(f == a + 1 for a, _ in L.TAPS["space"]):
                shots.append([74.0, y])
            for shot in shots:
                shot[0] += 9.0
                for x, sy, k in self.saucers(f):
                    if k not in gone and abs(shot[0] - x) < 13 and abs(shot[1] - sy) < 14:
                        gone.add(k)
                        bursts.append((f, x, sy))
                        shot[0] = 999.0
                        score += 250
            shots = [s for s in shots if s[0] < 330]
            self.frames.append((y, [tuple(s) for s in shots], frozenset(gone), tuple(bursts), score))

    def saucers(self, f):
        t = f - L.GAME[0]
        return [(x - 1.5 * t, y + 9 * math.sin(0.09 * t + k), k) for x, y, k in self.WAVE]

    def picture(self, f):
        n = f - L.GAME[0]
        y, shots, gone, bursts, score = self.frames[n]
        img = BACKDROPS["game"].copy()
        d = ImageDraw.Draw(img)
        stars(d, 7, 46, round(0.6 * n), (150, 150, 220), LINE - 20)
        planet(d, 250 - 0.25 * n, 62, 25)
        stars(d, 9, 26, round(2.4 * n), (240, 244, 255), LINE - 14, 2)
        ridge = [(-60, LINE)] + [(x * 40 - (1.8 * n) % 80 - 40, LINE - (26 if x % 2 else 8)) for x in range(12)] + [(420, LINE)]
        d.polygon(ridge, fill=(44, 18, 58))
        for x, sy, k in self.saucers(f):
            if k not in gone and x > -20:
                d.ellipse([x - 7, sy - 9, x + 7, sy + 3], fill=(150, 240, 255))
                d.ellipse([x - 14, sy - 4, x + 14, sy + 6], fill=(98, 214, 92) if k % 2 else (240, 84, 128))
                d.rectangle([x - 9, sy, x + 9, sy + 2], fill=(255, 240, 150))
        for at, x, by in bursts:
            if f - at < 12:
                r = 5 + 1.6 * (f - at)
                d.ellipse([x - r, by - r, x + r, by + r], fill=(255, 150, 44))
                d.ellipse([x - r / 2, by - r / 2, x + r / 2, by + r / 2], fill=(255, 244, 170))
        for x, sy in shots:
            d.rectangle([x, sy - 1, x + 16, sy + 2], fill=(255, 246, 120))
        craft(d, 52, y, 1.5)
        d.rectangle([0, LINE, W, H], fill=(30, 34, 74))
        d.rectangle([0, LINE, W, LINE + 4], fill=(120, 150, 255))
        big = img.resize((W, H), Image.NEAREST)
        d = ImageDraw.Draw(big)
        text(d, 150, 346, f"SCORE {score:06d}", 3.2, (255, 226, 120))
        for k in range(3):
            ship(d, 420 + 72 * k, 358, 1.7, (236, 240, 255), (255, 176, 48))
        return big


GAME = Game()


# ---- The glass -------------------------------------------------------------------------------------------------------

def picture(f):
    """What the screen shows at frame f of the clip, and its border's colour."""
    if L.ROM[0] <= f < L.ROM[1] or L.NAME_AGAIN[0] <= f < L.NAME_AGAIN[1]:
        return name(), BLUE
    if L.WELCOME[0] <= f < L.WELCOME[1]:
        return welcome((f - L.WELCOME[0] - 4) / (L.WELCOME[1] - L.WELCOME[0] - 14)), BLUE
    if L.TITLE[0] <= f < L.TITLE[1]:
        lit = min(1.0, (f - L.TITLE[0] + 1) / 10)                       # its colours come up from black
        return title(f).point(lambda v: round(v * lit)), INK
    if L.GAME[0] <= f < L.GAME[1]:
        return GAME.picture(f), INK
    return missing(f), BLUE


def frame(f):
    """The glass at frame f of the clip, GLASS_PX."""
    drawn, border = picture(f)
    w, h = L.GLASS_PX
    glass = Image.new("RGB", (w, h), border)
    glass.paste(drawn.resize(PICTURE, Image.LANCZOS), ((w - PICTURE[0]) // 2, (h - PICTURE[1]) // 2))
    return glass
