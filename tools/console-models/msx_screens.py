"""The MSX's pictures for the console theme's MSX card: MSX BASIC as it starts, which msx_print.py sets on the glass as its still,
and the start-up screen, the title and the game that msx_video.py plays. All of it is drawn here, in the MSX's own pixels,
256 x 192, and in its video chip's 15 colours; a picture of characters has no more than two of them in any eight pixels of a line
(checked()), its sprites one each, 16 x 16, no more than four to a line. The words on the first two screens are laid out as a
VG-8020 shows them (valoroso.it's pictures of one), in letters of our own; the game, Odyssey, is made up. System Python (Pillow,
numpy).
"""

import math
import random

import numpy as np
from PIL import Image

import msx_layout as L

W, H = 256, 192
# The TMS9918's colours, 1 to 15; blue as in valoroso.it's pictures of a VG-8020's screen.
PALETTE = np.array([(0, 0, 0), (0, 0, 0), (33, 200, 66), (94, 220, 120), (36, 36, 222), (112, 108, 250), (212, 82, 77), (66, 235, 245),
                    (252, 85, 84), (255, 121, 120), (212, 193, 84), (230, 206, 128), (33, 150, 59), (201, 91, 186), (190, 190, 190),
                    (240, 240, 240)], np.uint8)
BLACK, GREEN, BLUE, SKY, CYAN, RED, YELLOW, CREAM, FOREST, MAGENTA, WHITE = 1, 2, 4, 5, 7, 8, 10, 11, 12, 13, 15

# Each letter: five columns, their lowest bit at the top.
LETTERS = {pair[0]: bytes.fromhex(pair[2:]) for pair in """
A=7E1111117E B=7F49494936 C=3E41414122 D=7F4141221C E=7F49494941 F=7F09090901 G=3E4149497A H=7F0808087F I=00417F4100
K=7F08142241 L=7F40404040 M=7F020C027F N=7F0408107F O=3E4141413E P=7F09090906 R=7F09192946 S=4649494931 T=01017F0101
U=3F4040403F V=1F2040201F W=3F4038403F X=6314081463 Y=0708700807 a=2054545478 b=7F48444438 c=3844444420 e=3854545418
f=087E090102 g=0C5252523E h=7F08040478 i=00447D4000 k=7F10284400 l=00417F4000 m=7C04180478 n=7C08040478 o=3844444438
p=7C14141408 r=7C08040408 s=4854545420 t=043F444020 u=3C4040207C v=1C2040201C y=0C5050503C 0=3E5149453E 1=00427F4000
2=4261514946 3=2141454B31 4=1814127F10 5=2745454539 6=3C4A494930 7=0171090503 8=3649494936 9=064949291E .=0060600000""".split()}


def blank(colour):
    return np.full((H, W), colour, np.uint8)


def write(screen, x, y, words, colour, wide=8):
    """Words, a character every `wide` pixels from (x, y)."""
    for k, letter in enumerate(words):
        for col, bits in enumerate(LETTERS.get(letter, b"")):
            for row in range(7):
                if bits >> row & 1:
                    screen[y + row, x + k * wide + col] = colour


def checked(screen):
    """The same picture, if the chip could show it: at most two colours in every eight pixels of a line."""
    cells = np.sort(screen.reshape(H, W // 8, 8), axis=2)
    colours = 1 + (np.diff(cells, axis=2) != 0).sum(axis=2)
    if colours.max() > 2:
        y, x = np.argwhere(colours > 2)[0]
        raise ValueError(f"{colours.max()} colours in the eight pixels at ({x * 8}, {y})")
    return screen


# ---- The machine's own screens ---------------------------------------------------------------------------------------

def start_up():
    """What a VG-8020 shows first."""
    screen = blank(BLUE)
    for row, words in ((10, "MSX  system"), (11, "version 1.0"), (13, "Copyright 1983 by Microsoft")):
        write(screen, (32 - len(words)) // 2 * 8, row * 8, words, WHITE)
    return checked(screen)


def basic():
    """MSX BASIC, ready: 40 columns of six pixels, the cursor under Ok, the function keys' words along the foot."""
    screen, left = blank(BLUE), 14
    for row, words in enumerate(("MSX BASIC version 1.0", "Copyright 1983 by Microsoft", "28815 Bytes free", "Ok")):
        write(screen, left, row * 8, words, WHITE, 6)
    screen[4 * 8:5 * 8, left:left + 6] = WHITE
    for k, words in enumerate(("color", "auto", "goto", "list", "run")):
        write(screen, left + k * 42, 23 * 8, words, WHITE, 6)
    return screen                                              # one pair of colours all over: a text screen's


# ---- The game --------------------------------------------------------------------------------------------------------

BIG = dict(O=["01110", "11011", "11011", "11011", "11011", "11011", "01110"], D=["11110", "11011", "11011", "11011", "11011", "11011", "11110"],
           Y=["11011", "11011", "11011", "01110", "00100", "00100", "00100"], S=["01111", "11000", "11000", "01110", "00011", "00011", "11110"],
           E=["11111", "11000", "11000", "11110", "11000", "11000", "11111"])
SHINE = (WHITE, WHITE, CYAN, CYAN, SKY, SKY, SKY)              # the title's letters, a colour to a row of blocks
SHIP = (["11..............", "111.............", "1111............", ".11111..........", ".1111111111.....", "..11111111111111",
         "..11111111111111", ".111111111111111", "..11111111111111", "..11111111111111", ".111111111......", ".11111..........", "1111............",
         "111.............", "11..............", "................"],
        ["................", "................", "................", "11..............", "11111111........", "11111..111111...",
         "11111..11111111.", "11111111111111.1", "11111111111111..", "11111111111.....", "1111............", "................", "................",
         "................", "................", "................"])
STRIPE = ["................", "................", ".11.............", "..111...........", "...111..........", "................", "11..............",
          "111..11111111111", "11..............", "................", "...111..........", "..111...........", ".11.............",
          "................", "................", "................"]
FOE = ["................", "......1111......", "....11111111....", "...11......11...", "...11.1111.11...", "..111111111111..", ".11111111111111.",
       "11.11.11.11.11.1", "1111111111111111", ".11111111111111.", "...1111..1111...", "..11........11..", ".11..........11.",
       "................", "................", "................"]
PUFF = ([(8, 8, 4)], [(6, 6, 3), (10, 9, 4), (7, 11, 3)], [(3, 4, 2), (12, 3, 2), (13, 12, 3), (4, 12, 2), (8, 7, 2)])


def sprite(picture, rows, x, y, colour):
    """A sprite over the picture: its set pixels in its one colour."""
    for r, line in enumerate(rows):
        for c, dot in enumerate(line):
            if dot == "1" and 0 <= y + r < H and 0 <= x + c < W:
                picture[y + r, x + c] = colour


def stars(screen, along, clear=lambda x, y: False):
    rng = random.Random(8020)
    for k in range(46):
        x, y, deep = rng.randrange(W), rng.randrange(12, 112), rng.choice((1, 1, 2))
        x = (x - along * deep // 2) % W
        if not clear(x, y):
            screen[y, x] = WHITE


def planet(screen, cx, cy, r, colour):
    """A planet lit from the upper left, its shade a chequer of its colour and black."""
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                lit = 1.1 - math.hypot(x - cx + 0.45 * r, y - cy + 0.45 * r) / (1.55 * r)
                if lit * 4 > (x % 2 * 2 + (x + y) % 2) + 0.4:
                    screen[y, x] = colour


def hills(x, seed, tall, long):
    """A skyline's height at x, the same again every 256 pixels."""
    a, b = seed % 7, seed % 5
    t = 2 * math.pi * x / W
    wave = 0.5 + 0.28 * math.sin(long * t + a) + 0.22 * math.sin((2 * long + 1) * t + b)
    return round(tall * max(0.0, min(1.0, wave)))


def land(screen, along):
    """The ground passing: blue mountains on the black sky, green hills on the mountains, and the plain; a line has the same two
    colours from end to end, so it can slide a pixel at a time."""
    for x in range(W):
        far, near = 148 - hills((x + along // 2) % W, 3, 30, 3), 172 - hills((x + along) % W, 11, 18, 4)
        screen[far:150, x] = BLUE
        screen[150:, x] = BLUE
        screen[max(near, 152):176, x] = FOREST
    for y in range(176, H - 8):
        for x in range(W):
            screen[y, x] = GREEN if ((x + along * 2) // (3 + (y - 176) // 2) + y) % 3 == 0 else FOREST
    screen[H - 8:] = BLACK


def title(t):
    """The title screen, t frames after it appeared."""
    screen = blank(BLACK)
    planet(screen, 196, 132, 36, MAGENTA)
    stars(screen, 0, lambda x, y: 152 <= x < 240 and y > 88 or 28 <= y < 88)
    for k, letter in enumerate("ODYSSEY"):
        for r, line in enumerate(BIG[letter]):
            for c, dot in enumerate(line):
                if dot == "1":
                    x, y = 16 + k * 32 + c * 6, 34 + r * 7
                    screen[y:y + (6 if r % 2 else 7), x:x + 6] = SHINE[r]
    if t % 20 < 14:
        write(screen, 24, 136, "PUSH SPACE KEY", YELLOW)
    checked(screen)
    ship(screen, 60, 104, t)
    return screen


def ship(picture, x, y, t):
    """The ship: two white sprites side by side, and its red stripes and fire on a third."""
    sprite(picture, SHIP[0], x, y, WHITE)
    sprite(picture, SHIP[1], x + 16, y, WHITE)
    sprite(picture, STRIPE, x - (0 if t % 6 < 3 else 2), y, RED)


def travel():
    """The ship's place in each frame of the game, as the cursor keys move it."""
    x, y, way = 40.0, 70.0, {}
    held = lambda f, name: any(a <= f < b for a, b in L.STEER[name])  # noqa: E731
    for f in range(L.PLAY, L.GAME_OFF + 1):
        y += 2.2 * (held(f, "down") - held(f, "up"))
        x += 1.6 * (held(f, "right") - held(f, "left"))
        way[f] = (round(x), round(y))
    return way


class Game:
    """The game, frame by frame: a flying saucer meets each shot."""

    HIT = 8                                                    # frames from the shot to the saucer

    def __init__(self):
        self.way = travel()
        rng = random.Random(1983)
        self.foes = []                                         # (the frame it's hit, or None; its place then; colour)
        for shot in L.FIRE:
            x, y = self.way[shot]
            self.foes.append((shot + self.HIT, x + 36 + 12 * self.HIT, y, rng.choice((CYAN, YELLOW, MAGENTA))))

    def frame(self, f):
        screen, along = blank(BLACK), (f - L.PLAY) * 2
        stars(screen, along)
        land(screen, along)
        x, y = self.way[f]
        for shot in L.FIRE:
            age = f - shot
            if 0 <= age < self.HIT:
                a = (x + 32 + 12 * age) // 8 * 8
                screen[y + 7:y + 9, a:a + 16] = CREAM
        hits = sum(f >= foe[0] for foe in self.foes)
        write(screen, 8, 0, f"SCORE {hits * 300:06d}", WHITE)
        write(screen, 152, 0, "HI 010000", WHITE)
        write(screen, 8, H - 8, "STAGE 1", CYAN)
        write(screen, 200, H - 8, "REST 3", WHITE)
        checked(screen)
        for hit, fx, fy, colour in self.foes:
            before = hit - f
            if before > 0:
                sprite(screen, FOE, fx + 3 * before, fy + round(14 * math.sin(before / 9.0)), colour)
            elif before > -9:
                self.burst(screen, fx, fy, -before // 3)
        ship(screen, x, y, f)
        return screen

    @staticmethod
    def burst(picture, x, y, stage):
        for cx, cy, r in PUFF[stage]:
            for b in range(cy - r, cy + r + 1):
                for a in range(cx - r, cx + r + 1):
                    if (a - cx) ** 2 + (b - cy) ** 2 <= r * r and 0 <= y + b < H and 0 <= x + a < W:
                        picture[y + b, x + a] = (WHITE, YELLOW, RED)[stage]


def glass_image(picture, border=BLUE):
    """The glass at VIDEO_PX: the picture in its border."""
    whole = np.full(L.VIDEO_PX[::-1], border, np.uint8)
    x, y = L.PICTURE_AT
    whole[y:y + H, x:x + W] = picture
    return Image.fromarray(PALETTE[whole])


def off(fade=0.0):
    """The glass with the computer off: the tube dark, `fade` of the light left."""
    return Image.new("RGB", L.VIDEO_PX, tuple(round(12 + 50 * fade) for _ in range(3)))
