"""The Atari ST's pictures for the console theme's Atari ST card: GEM's desktop, which atari_st_print.py sets on the glass as
its still, and the windows, the title screen and the game atari_st_video.py plays. All of it is drawn here, in the ST's
low resolution: 320 x 200 pixels, its colours on the ST's scale of eight levels a channel (st()), sixteen to a picture,
the sky apart, which changes its one colour from line to line as the ST's games did. The desktop is laid out as TOS lays
it out, with letters and icons of our own; the game, Odyssey, is made up. System Python (Pillow).
"""

import math
import random
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw

import atari_st_layout as L
from psp_print import ship

W, H = 320, 200


def st(r, g, b):
    """A colour from the ST's eight levels a channel."""
    return tuple(v * 255 // 7 for v in (r, g, b))


WHITE, BLACK, GREEN, GREY = st(7, 7, 7), st(0, 0, 0), st(0, 6, 0), st(5, 5, 5)

# ---- The letters: eight rows of eight for the text, five of five for the icons' names -----------------------------------

TEXT = {letter: bytes.fromhex(rows) for letter, rows in (pair.split("=") for pair in """
A=183C66667E666600 B=7C66667C66667C00 C=3C66606060663C00 D=786C6666666C7800 E=7E60607C60607E00 F=7E60607C60606000
G=3C66606E66663E00 H=6666667E66666600 I=3C18181818183C00 K=666C7870786C6600 L=6060606060607E00 M=C6EEFED6C6C6C600
N=66767E7E6E666600 O=3C66666666663C00 P=7C66667C60606000 R=7C66667C6C666600 S=3C66603C06663C00 T=7E18181818181800
U=6666666666663C00 V=66666666663C1800 W=C6C6C6D6FEEEC600 X=66663C183C666600 Y=6666663C18181800 0=3C666E7666663C00
1=1838181818187E00 2=3C66060C18307E00 3=3C66061C06663C00 4=0C1C3C6C7E0C0C00 5=7E607C0606663C00 6=3C60607C66663C00
7=7E060C1830303000 8=3C66663C66663C00 9=3C66663E060C3800 a=00003C063E663E00 b=60607C6666667C00 d=06063E6666663E00
e=00003C667E603C00 i=1800381818183C00 k=6060666C786C6600 l=3818181818183C00 m=00006CFED6D6C600 n=00007C6666666600
o=00003C6666663C00 p=00007C66667C6060 s=00003E603C067C00 t=18187E1818180E00 u=0000666666663E00 w=0000C6D6FE7C6C00
y=00006666663E063C .=0000000000181800 :=0018180000181800 \\=6030301818C0C000""".split())}
SMALL = {letter: bytes.fromhex(rows) for letter, rows in (pair.split("=") for pair in """
A=0E111F1111 B=1E111E111E D=1E1111111E E=1F101E101F F=1F101E1010 G=0F1013110F H=11111F1111 I=0E0404040E K=11121C1211
L=101010101F M=111B151111 O=0E1111110E P=1E111E1010 R=1E111E1211 S=0F100E011E T=1F04040404 V=1111110A04 X=110A040A11
Y=110A040404 .=0000000004 _=000000001F""".split())}


def text(d, x, y, words, colour, scale=1):
    """Words in the eight-pixel letters, their top left corner at (x, y)."""
    for k, letter in enumerate(words):
        for row, bits in enumerate(TEXT.get(letter, b"")):
            for col in range(8):
                if bits >> (7 - col) & 1:
                    a, b = x + (8 * k + col) * scale, y + row * scale
                    d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=colour)


def name(d, cx, y, words, ink, paper):
    """An icon's name in the small letters on its strip, its middle at cx."""
    x = cx - 3 * len(words)
    d.rectangle([x - 1, y, x + 6 * len(words), y + 7], fill=paper)
    for k, letter in enumerate(words):
        for row, bits in enumerate(SMALL.get(letter, b"")):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    d.point((x + 6 * k + col, y + 1 + row), fill=ink)


# ---- GEM's desktop ---------------------------------------------------------------------------------------------------

DRIVE_A, DRIVE_B, TRASH = (40, 32), (40, 80), (40, 172)      # the icons' middles
WINDOW = (77, 20, 313, 141)                                  # drive A's window: x0, y0, x1, y1
FILES = (("prg", "ODYSSEY.PRG", 115), ("txt", "READ_ME.TXT", 189), ("dir", "SAVES", 257))
FILE_Y = 74


def drive_icon(d, x, y, letter, chosen):
    """A floppy drive: a cabinet seen from its corner, its letter over a drawer's handle."""
    ink, paper = (WHITE, BLACK) if chosen else (BLACK, WHITE)
    d.polygon([(x - 13, y - 9), (x - 5, y - 16), (x + 14, y - 16), (x + 14, y + 6), (x + 6, y + 14), (x - 13, y + 14)],
              fill=paper, outline=ink)
    d.line([(x - 13, y - 9), (x + 6, y - 9), (x + 14, y - 16)], fill=ink)
    d.line([(x + 6, y - 9), (x + 6, y + 14)], fill=ink)
    for k in range(8, 14, 2):
        d.line([(x + k, y - 9 - (k - 6) * 7 // 8 + 2), (x + k, y + 13 - (k - 6) + 1)], fill=ink)
    for row, bits in enumerate(SMALL[letter]):
        for col in range(5):
            if bits >> (4 - col) & 1:
                d.point((x - 6 + col, y - 6 + row), fill=ink)
    d.rectangle([x - 7, y + 2, x, y + 5], outline=ink)
    d.line([(x - 8, y + 9), (x + 1, y + 9)], fill=ink)
    name(d, x, y + 17, "FLOPPY DISK", ink, paper)


def trash_icon(d, x, y):
    d.rectangle([x - 9, y - 13, x + 9, y - 10], fill=WHITE, outline=BLACK)
    d.line([(x - 3, y - 15), (x + 3, y - 15)], fill=BLACK)
    d.polygon([(x - 8, y - 9), (x + 8, y - 9), (x + 7, y + 13), (x - 7, y + 13)], fill=WHITE, outline=BLACK)
    for k in (-4, 0, 4):
        d.line([(x + k, y - 6), (x + k, y + 10)], fill=BLACK)
        d.line([(x + k + 1, y - 6), (x + k + 1, y + 10)], fill=GREY)
    name(d, x, y + 16, "TRASH", BLACK, WHITE)


def file_icon(d, x, kind, words, chosen):
    """A file in the window: a program, a document or a folder."""
    ink, paper, y = (WHITE, BLACK, FILE_Y) if chosen else (BLACK, WHITE, FILE_Y)
    if kind == "prg":
        d.rectangle([x - 14, y - 13, x + 14, y + 11], fill=paper, outline=ink)
        d.rectangle([x - 14, y - 13, x + 14, y - 8], fill=ink)
        d.rectangle([x - 11, y - 5, x + 11, y + 8], outline=ink)
    elif kind == "txt":
        for shift in (6, 3, 0):
            d.rectangle([x - 13 + shift, y - 14 + shift, x + 7 + shift, y + 6 + shift], fill=paper, outline=ink)
        for k in range(5):
            d.line([(x - 10, y - 10 + 3 * k), (x + 4 - 4 * (k % 2), y - 10 + 3 * k)], fill=ink)
    else:
        d.polygon([(x - 15, y - 8), (x - 12, y - 12), (x - 3, y - 12), (x, y - 8), (x + 15, y - 8), (x + 15, y + 10), (x - 15, y + 10)],
                  fill=paper, outline=ink)
        d.line([(x - 15, y - 5), (x + 15, y - 5)], fill=ink)
    name(d, x, y + 15, words, ink, paper)


def window(d, chosen):
    """Drive A's window: its title bar with the close and full boxes, the line under it, its files, and its scroll bars."""
    x0, y0, x1, y1 = WINDOW
    d.rectangle([x0, y0, x1, y1], fill=WHITE, outline=BLACK)
    for y in range(y0 + 2, y0 + 10, 2):
        d.line([(x0 + 12, y), (x1 - 12, y)], fill=BLACK)
    middle = (x0 + x1) // 2
    d.rectangle([middle - 22, y0 + 1, middle + 22, y0 + 10], fill=WHITE)
    text(d, middle - 12, y0 + 2, "A:\\", BLACK)
    for y in (y0 + 11, y0 + 22, y1 - 11):
        d.line([(x0, y), (x1, y)], fill=BLACK)
    for x in (x0, x1 - 11):
        d.rectangle([x, y0, x + 11, y0 + 11], fill=WHITE, outline=BLACK)
        d.rectangle([x + 3, y0 + 3, x + 8, y0 + 8], outline=BLACK, fill=BLACK if x == x0 else WHITE)
    text(d, x0 + 6, y0 + 13, "61440 bytes used in 3 items", BLACK)
    d.line([(x1 - 11, y0 + 11), (x1 - 11, y1)], fill=BLACK)
    for x, y, way in ((x1 - 11, y0 + 22, -1), (x1 - 11, y1 - 22, 1)):
        d.rectangle([x, y, x + 11, y + 11], fill=WHITE, outline=BLACK)
        d.polygon([(x + 6, y + 6 + 3 * way), (x + 2, y + 6 - 2 * way), (x + 9, y + 6 - 2 * way)], fill=BLACK)
    d.rectangle([x1 - 10, y0 + 34, x1 - 1, y1 - 23], fill=WHITE)
    d.rectangle([x0 + 12, y1 - 10, x1 - 24, y1 - 1], fill=WHITE)
    for x, way in ((x0, -1), (x1 - 22, 1)):
        d.rectangle([x, y1 - 11, x + 11, y1], fill=WHITE, outline=BLACK)
        d.polygon([(x + 6 + 3 * way, y1 - 5), (x + 6 - 2 * way, y1 - 9), (x + 6 - 2 * way, y1 - 2)], fill=BLACK)
    d.rectangle([x1 - 8, y1 - 8, x1 - 3, y1 - 3], outline=BLACK)
    for kind, words, x in FILES:
        file_icon(d, x, kind, words, chosen=kind == chosen)


ARROW = [(0, 0), (0, 12), (3, 9), (6, 15), (9, 14), (6, 8), (10, 8)]


def bee(d, x, y):
    """The bee that says GEM is busy: its wings, its striped body, its head."""
    for side in (-1, 1):
        d.ellipse([x + (2 if side > 0 else -8), y - 7, x + (8 if side > 0 else -2), y], fill=WHITE, outline=BLACK)
    d.ellipse([x - 3, y - 4, x + 3, y + 8], fill=st(7, 6, 0), outline=BLACK)
    for k in (-1, 2, 5):
        d.line([(x - 3, y + k), (x + 3, y + k)], fill=BLACK)
    d.ellipse([x - 2, y - 7, x + 2, y - 4], fill=BLACK)


@lru_cache(maxsize=None)
def desk(opened, chosen):
    """The desktop without its pointer: opened, with drive A's window; chosen, the icon that's picked."""
    img = Image.new("RGB", (W, H), GREEN)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, 9], fill=WHITE)
    d.line([(0, 10), (W - 1, 10)], fill=BLACK)
    for x, word in ((16, "Desk"), (64, "File"), (112, "View"), (160, "Options")):
        text(d, x, 1, word, BLACK)
    drive_icon(d, *DRIVE_A, "A", chosen == "a")
    drive_icon(d, *DRIVE_B, "B", False)
    trash_icon(d, *TRASH)
    if opened:
        window(d, chosen)
    return img


def desktop(at, opened=False, chosen="", busy=False, grown=None):
    """GEM's desktop, its pointer (or the bee) at `at`; grown: how far the box growing from drive A's icon is (0 to 1)."""
    img = desk(opened, chosen).copy()
    d = ImageDraw.Draw(img)
    if grown is not None:
        small, big = (DRIVE_A[0] - 14, DRIVE_A[1] - 16, DRIVE_A[0] + 14, DRIVE_A[1] + 14), WINDOW
        d.rectangle([round(a + (b - a) * grown) for a, b in zip(small, big)], outline=BLACK, width=2)
    x, y = round(at[0]), round(at[1])
    if busy:
        bee(d, x, y)
    else:
        d.polygon([(x + a, y + b) for a, b in ARROW], fill=BLACK, outline=WHITE)
    return img


def cleared():
    """The screen as a program starts: its name where the menu was."""
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    text(d, (W - 88) // 2, 1, "ODYSSEY.PRG", BLACK)
    d.line([(0, 10), (W - 1, 10)], fill=BLACK)
    return img


# ---- Odyssey ---------------------------------------------------------------------------------------------------------

SCROLLER = "ODYSSEY ON THE ATARI ST ... CLICK TO START ... "
SKY = [(0.0, (0, 0, 1)), (0.45, (2, 0, 4)), (0.78, (5, 1, 4)), (1.0, (7, 4, 2))]


def bands(d, y0, y1, stops):
    """The sky: one colour changed every few lines from y0 to y1, on the ST's levels."""
    for y in range(y0, y1, 2):
        t = (y - y0) / (y1 - y0)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t0 <= t <= t1:
                d.rectangle([0, y, W, y + 1], fill=st(*(round(a + (b - a) * (t - t0) / (t1 - t0)) for a, b in zip(c0, c1))))


def planet(d, x, y, r):
    """The ringed planet."""
    d.ellipse([x - r, y - r, x + r, y + r], fill=st(6, 2, 1))
    d.ellipse([x - 0.88 * r, y - 0.92 * r, x + 0.66 * r, y + 0.5 * r], fill=st(7, 4, 2))
    d.arc([x - 1.7 * r, y - 0.3 * r, x + 1.7 * r, y + 0.3 * r], 160, 380, fill=st(7, 6, 5), width=max(1, round(r / 15)))


def ridge(d, base, tall, along, colour, seed):
    """A range of hills along base, their tops up to tall over it, moved `along` pixels to the left; they repeat."""
    rng, step, count = random.Random(seed), 20, 32
    tops = [rng.uniform(0.25, 1.0) * tall for _ in range(count)]
    first = int(along // step)
    points = [((k * step) - along, base - tops[k % count]) for k in range(first, first + W // step + 3)]
    d.polygon([(points[0][0], base)] + points + [(points[-1][0], base)], fill=colour)


@lru_cache(maxsize=None)
def title_letters():
    """The title's letters, a mask: the text's own, five times as big, their strokes joined."""
    mask = Image.new("L", (W, 48), 0)
    text(ImageDraw.Draw(mask), 6, 4, "ODYSSEY", 255, scale=5)
    slanted = Image.new("L", mask.size, 0)
    for y in range(48):
        slanted.paste(mask.crop((0, y, W, y + 1)), (18 - y * 2 // 5, y))
    return slanted


def title(t):
    """Odyssey's title screen t frames after it came up: the sky, the stars, the planet, the ship over the hills, the title with the
    colour bars rolling through it, and a message running along the foot of the screen."""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    bands(d, 0, 176, SKY)
    rng = random.Random(1040)
    for k in range(70):
        speed = 1 + k % 3
        x, y = (rng.uniform(0, W) - 0.4 * speed * t) % W, rng.uniform(0, 120)
        d.point((round(x), round(y)), fill=(st(3, 3, 5), st(5, 5, 7), WHITE)[k % 3])
    planet(d, 252, 112, 36)
    ridge(d, 176, 46, 0.8 * t, st(3, 0, 3), 5)
    ridge(d, 176, 26, 1.8 * t, st(1, 0, 2), 9)
    y = 116 + round(3 * math.sin(2 * math.pi * t / 40))
    ship(d, 104, y, 2.0, WHITE, st(7, 5, 0) if t % 4 < 2 else st(7, 2, 0))
    mask, bars = title_letters(), Image.new("RGB", (W, 48))
    db = ImageDraw.Draw(bars)
    for row in range(48):
        v = 0.5 + 0.5 * math.sin(2 * math.pi * (row / 30 - t / 36))
        db.line([(0, row), (W, row)], fill=st(7, round(2 + 5 * v), round(7 * (1 - v) * 0.8)))
    img.paste(st(1, 0, 2), (3, 19), mask)
    img.paste(bars, (0, 16), mask)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 176, W, H], fill=BLACK)
    text(d, 8 - 3 * t % (16 * len(SCROLLER)), 180, SCROLLER * 3, st(2, 6, 7), scale=2)
    return img


SHIP_X, NOSE = 60, 77
LASER, WAVE = 11, dict(speed=2.4, height=9.0, period=34.0)
HUD = 12
BURST = [WHITE, st(7, 7, 2), st(7, 4, 0), st(5, 1, 0), st(2, 0, 0)]


def ship_y(f):
    """The ship's height at frame f: the mouse's, as the pointer's way has it."""
    return round(L.pointer(f)[1]) + 14


class Game:
    """Odyssey's game through the clip: each enemy flies to where its laser meets it."""

    def __init__(self):
        self.hits = [(f0 + n, NOSE + LASER * n + 8, ship_y(f0)) for n, f0 in zip((11, 12, 10, 12, 11, 12), L.FIRE)]

    def frame(self, f):
        n = f - L.GAME_IN[0]
        img = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(img)
        bands(d, HUD, 170, [(0.0, (0, 0, 1)), (0.6, (1, 0, 3)), (1.0, (4, 1, 4))])
        for speed, count, colour in ((0.6, 24, st(3, 3, 5)), (1.4, 16, st(5, 5, 7)), (2.8, 10, WHITE)):
            rng = random.Random(count)
            for _ in range(count):
                x, y = (rng.uniform(0, W) - speed * n) % W, rng.uniform(HUD + 2, 150)
                d.line([(round(x), round(y)), (round(x) + (speed > 2), round(y))], fill=colour)
        planet(d, round(268 - 0.12 * n), 44, 18)
        ridge(d, 176, 40, 0.8 * n, st(2, 0, 3), 5)
        ridge(d, 184, 30, 1.8 * n, st(1, 0, 2), 9)
        self.ground(d, 3.6 * n)
        self.foes(d, f)
        ship(d, SHIP_X, ship_y(f), 1.05, WHITE, st(7, 5, 0) if f % 4 < 2 else st(7, 2, 0))
        d.rectangle([0, 0, W, HUD - 1], fill=BLACK)
        score = 250 * sum(1 for hit, _, _ in self.hits if f >= hit)
        text(d, 4, 2, f"SCORE {score:05d}", st(7, 6, 0))
        text(d, W - 76, 2, "HI 09000", st(2, 6, 7))
        return img

    @staticmethod
    def ground(d, along):
        """The surface running past: plates, their joints, a lamp now and then."""
        d.rectangle([0, 180, W, H], fill=st(3, 2, 4))
        d.rectangle([0, 180, W, 182], fill=st(5, 4, 6))
        for k in range(-1, 9):
            x = round(k * 40 - along % 40)
            d.line([(x, 183), (x - 10, H)], fill=st(1, 0, 2), width=2)
        for k in range(-1, 4):
            x = round(k * 120 - along % 120) + 20
            d.rectangle([x, 172, x + 5, 180], fill=st(5, 4, 6))
            d.rectangle([x + 1, 169, x + 4, 172], fill=st(7, 2, 1))

    def foes(self, d, f):
        """The enemies until their lasers meet them, the lasers, and the bursts."""
        for (hit, hx, hy), f0 in zip(self.hits, L.FIRE):
            if f < hit:
                enemy(d, round(hx + WAVE["speed"] * (hit - f)),
                      round(hy + WAVE["height"] * math.sin(2 * math.pi * (f - hit) / WAVE["period"])), f)
            if f0 <= f < hit:
                head = NOSE + LASER * (f - f0 + 1)
                d.rectangle([head - 12, hy - 1, head, hy], fill=st(7, 7, 2))
            if hit <= f < hit + 14:
                burst(d, hx, hy, f - hit, random.Random(hit))


def enemy(d, x, y, f):
    """An enemy, facing left: a saucer, its lamps turning."""
    d.ellipse([x - 5, y - 6, x + 5, y + 3], fill=st(3, 6, 7))
    d.ellipse([x - 10, y - 2, x + 10, y + 4], fill=st(1, 4, 3))
    d.line([(x - 7, y - 1), (x + 7, y - 1)], fill=st(3, 6, 5))
    for k in (-6, 0, 6):
        d.rectangle([x + k - 1, y + 1, x + k, y + 2], fill=st(7, 7, 2) if (f // 3 + k // 6) % 3 == 0 else st(5, 1, 0))


def burst(d, x, y, age, rng):
    """A burst age frames old: a flash, then sparks flying and cooling."""
    if age < 2:
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=WHITE)
    colour = BURST[min(len(BURST) - 1, age * len(BURST) // 14)]
    for k in range(14):
        a, speed = 2 * math.pi * k / 14 + rng.uniform(-0.2, 0.2), rng.uniform(1.2, 3.0)
        sx, sy = round(x + speed * age * math.cos(a)), round(y + speed * age * math.sin(a))
        d.rectangle([sx - 1, sy - 1, sx + 1, sy + 1], fill=colour)


def faded(picture, level):
    """A picture faded to level (0 to 1) in the ST's eight steps, as a palette fade does."""
    k = round(7 * min(1.0, max(0.0, level))) / 7
    return picture if k == 1 else ImageChops.multiply(picture, Image.new("RGB", picture.size, (round(255 * k),) * 3))


def glass_image(picture, border=WHITE):
    """The glass at VIDEO_PX: the picture in its border, which is its first colour's, as the ST's is."""
    image = Image.new("RGB", L.VIDEO_PX, border)
    image.paste(picture, L.RASTER_AT)
    return image
