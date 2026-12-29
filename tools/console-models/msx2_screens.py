"""The MSX2's pictures for the console theme's MSX2 card: the title and the game, Odyssey, a made-up one, that msx2_video.py plays;
the title is also the still msx2_print.py sets on the glass, and its painting is on the disk's label. They keep to the V9938's
SCREEN 5: 256 x 212, 16 colours out of its 512 (three bits each of red, green and blue), any of them in any pixel, which is what sets
an MSX2's games apart from an MSX's. System Python (Pillow, numpy).
"""

import functools
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import msx2_layout as L
from msx_screens import write
from psp_print import ship as painted_ship
from windows_pc_print import FONTS, gradient

W, H = 256, 212
LEVELS = ["000", "002", "103", "215", "415", "624", "732", "752", "764", "777", "567", "346", "223", "445", "711", "256"]
PALETTE = np.array([[round(int(v) * 255 / 7) for v in entry] for entry in LEVELS], np.uint8)
BLACK, NAVY, INDIGO, VIOLET, PURPLE, ROSE, CORAL, AMBER, CREAM, WHITE, ICE, STEEL, SLATE, GREY, RED, TEAL = range(16)
CLEAR = 255                                     # in a layer: what lies behind it shows
BLUE = (36, 36, 219)                            # the machine's own ground before a program sets its colours
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47


def in_palette(image, spread=34.0):
    """A picture in the sixteen colours, dithered in a 4 x 4 pattern."""
    rgb = np.asarray(image.convert("RGB"), np.float32)
    rows, columns = rgb.shape[:2]
    rgb = rgb + spread * np.tile(BAYER, (rows // 4 + 1, columns // 4 + 1))[:rows, :columns, None]
    apart = ((rgb[:, :, None] - PALETTE[None, None].astype(np.float32)) ** 2 * (0.3, 0.5, 0.2)).sum(axis=3)
    return apart.argmin(axis=2).astype(np.uint8)


def put(screen, layer, x, y):
    """A layer over the screen from (x, y), cut at its edges."""
    h, w = layer.shape
    x0, x1, y0, y1 = max(0, x), min(W, x + w), max(0, y), min(H, y + h)
    if x0 < x1 and y0 < y1:
        part, place = layer[y0 - y:y1 - y, x0 - x:x1 - x], screen[y0:y1, x0:x1]
        place[part != CLEAR] = part[part != CLEAR]


# ---- The title -------------------------------------------------------------------------------------------------------

@functools.lru_cache(None)
def painting(size=(1024, 848)):
    """The title's painting: a ringed planet over a glowing horizon, and the ship flying out of it."""
    w, h = size
    sky = [(0.0, (2, 0, 24)), (0.45, (38, 10, 96)), (0.72, (150, 40, 150)), (0.88, (250, 120, 80)), (1.0, (255, 200, 90))]
    img = gradient(size, sky).convert("RGB")
    d = ImageDraw.Draw(img)
    rng = random.Random(8250)
    for _ in range(110):
        x, y, r = rng.randrange(w), rng.randrange(int(h * 0.62)), rng.choice((2, 2, 3))
        d.ellipse([x - r, y - r, x + r, y + r], fill=rng.choice(((255, 255, 255), (182, 219, 255))))
    cx, cy, r = 0.76 * w, 0.44 * h, 0.2 * h
    for k in range(40):                                     # the planet, lit from its upper left
        t = k / 39
        at = r * (1 - 0.92 * t)
        shade = [round(a + (b - a) * t) for a, b in zip((74, 20, 110), (255, 180, 110))]
        d.ellipse([cx - at - 0.28 * r * t, cy - at - 0.28 * r * t, cx + at - 0.28 * r * t, cy + at - 0.28 * r * t], fill=tuple(shade))
    ring = Image.new("L", (int(4 * r), int(4 * r)), 0)
    rd = ImageDraw.Draw(ring)
    middle = 2 * r
    for k, tone in ((1.72, 255), (1.62, 0), (1.56, 220), (1.36, 0)):
        rd.ellipse([middle - k * r, middle - 0.34 * k * r, middle + k * r, middle + 0.34 * k * r], fill=tone)
    behind = Image.new("L", ring.size, 0)
    ImageDraw.Draw(behind).ellipse([middle - r, middle - r, middle + r, middle], fill=255)
    ring.paste(0, (0, 0), behind)
    ring = ring.rotate(18, Image.BICUBIC)
    img.paste((255, 226, 190), (round(cx - middle), round(cy - middle)), ring)
    d = ImageDraw.Draw(img)
    for base, tall, seed, colour in ((0.93, 0.13, 3, (70, 20, 100)), (1.0, 0.13, 8, (14, 4, 40))):
        ridge = [(x, h * (base - tall * peak(x / w, seed))) for x in range(0, w + 8, 8)]
        d.polygon([(0, h)] + ridge + [(w, h)], fill=colour)
    x, y, k = 0.32 * w, 0.62 * h, 0.0125 * w
    painted_ship(d, x, y, k, (222, 232, 246), (255, 120, 60))
    for points, colour in ((((16, 0), (-4, 0), (-8, 7)), (110, 146, 219)), (((-2, 3), (-14, 13), (-9, 2)), (78, 100, 182)),
                           (((9, -1.2), (2, -3.2), (0, -1.2)), (36, 182, 200))):                        # its far side in shade, its canopy
        d.polygon([(x + a * k, y + b * k) for a, b in points], fill=colour)
    return img


def peak(t, seed):
    """A mountain skyline's height, 0 to 1, at t across it: the same at 0 and at 1."""
    wave = sum(math.sin(2 * math.pi * (n * t + seed * 0.37 * n)) / k for n, k in ((2, 1.6), (5, 2.6), (11, 5.0), (23, 9.0)))
    return min(1.0, max(0.05, 0.55 + 0.34 * wave))


@functools.lru_cache(None)
def title_picture():
    screen = in_palette(painting().resize((W, H), Image.LANCZOS))
    face = ImageFont.truetype(FONTS + "ariblk.ttf", 47)
    word = Image.new("1", (W, 48), 0)
    ImageDraw.Draw(word).text((W // 2, 24), "ODYSSEY", font=face, fill=1, anchor="mm")
    letters = np.asarray(word)
    edge = np.zeros_like(letters)
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (1, -1), (-1, 1), (2, 2), (3, 3)):
        edge |= np.roll(letters, (dy, dx), (0, 1))
    steps = (WHITE, WHITE, ICE, ICE, STEEL, NAVY, CREAM, AMBER, AMBER, CORAL, ROSE)
    rows = np.flatnonzero(letters.any(axis=1))
    layer = np.where(edge, INDIGO, CLEAR).astype(np.uint8)
    for y in rows:
        layer[y][letters[y]] = steps[(y - rows[0]) * len(steps) // (len(rows))]
    put(screen, layer, 0, 14)
    return screen


def title(t):
    """The title, its line of words flashing: t counts from when it's shown, and comes round every 40 frames."""
    screen = title_picture().copy()
    if t % 40 < 28:
        for dx, dy, colour in ((1, 1, BLACK), (0, 0, WHITE)):
            write(screen, 72 + dx, 180 + dy, "PUSH SPACE KEY", colour)
    return screen


def loading(share):
    """The title's picture as it's read from the disk: down the screen to share of its height."""
    screen = title_picture().copy()
    screen[round(H * share / 8) * 8:] = BLACK
    return screen


# ---- The game --------------------------------------------------------------------------------------------------------

LONG = 512                                      # how far the scenery goes before it comes round again


def scenery():
    """The two layers that slide by: the sky with its far mountains, and the base on the ground, its lamps lit."""
    dusk = [(0.0, (0, 0, 20)), (0.5, (30, 6, 84)), (0.75, (120, 36, 150)), (0.9, (230, 90, 110)), (1.0, (255, 170, 90))]
    sky = gradient((LONG, H), dusk).convert("RGB")
    d = ImageDraw.Draw(sky)
    rng = random.Random(1986)
    d.ellipse([300, 34, 372, 106], fill=(92, 40, 150))
    d.ellipse([303, 36, 356, 90], fill=(170, 80, 160))
    d.ellipse([308, 40, 338, 70], fill=(240, 150, 120))
    for base, tall, seed, colour in ((180, 46, 5, (96, 30, 130)), (190, 30, 9, (44, 14, 84))):
        d.polygon([(0, H)] + [(x, base - tall * peak(x / LONG, seed)) for x in range(0, LONG + 1, 2)] + [(LONG, H)], fill=colour)
    far = in_palette(sky)
    for _ in range(90):
        far[rng.randrange(14, 100), rng.randrange(LONG)] = rng.choice((WHITE, ICE, ICE, GREY))
    near = np.full((44, LONG), CLEAR, np.uint8)
    x = 0
    while x < LONG:                                         # the base's blocks, each with its lit edge, its joints and its lamps
        wide, tall = rng.choice((32, 48, 64)), rng.choice((12, 16, 24, 30))
        end = min(LONG, x + wide)
        near[44 - tall:, x:end] = SLATE
        near[44 - tall:46 - tall, x:end] = ICE
        near[46 - tall:47 - tall, x:end] = GREY
        near[44 - tall:, x:x + 1] = GREY
        near[44 - tall:, end - 2:end] = NAVY
        near[52 - tall:53 - tall, x + 2:end - 2] = NAVY
        for lamp in range(x + 6, end - 6, 8):
            near[56 - tall:58 - tall, lamp:lamp + 3] = rng.choice((AMBER, AMBER, TEAL, RED))
        x = end
    return far, near


def sprite(wide, tall, draw):
    """A sprite drawn eight times as large, then brought down to its pixels in the sixteen colours."""
    big = Image.new("RGBA", (wide * 8, tall * 8), (0, 0, 0, 0))
    draw(ImageDraw.Draw(big))
    small = big.resize((wide, tall), Image.BOX)
    layer = in_palette(small.convert("RGB"), 0.0)
    layer[np.asarray(small)[:, :, 3] < 128] = CLEAR
    return layer


def fighter(flame):
    def draw(d):
        painted_ship(d, 152, 88, 6.4, (214, 226, 240), (255, 140, 60) if flame else (255, 226, 150))
        d.polygon([(152 + 70, 88), (152 - 10, 88 + 20), (152 - 30, 88)], fill=(110, 140, 214))
        d.ellipse([160, 72, 196, 90], fill=(70, 214, 214))
    return sprite(36, 22, draw)


def saucer(colour):
    def draw(d):
        d.ellipse([8, 40, 152, 96], fill=colour)
        d.ellipse([16, 40, 144, 70], fill=tuple(min(255, v + 70) for v in colour))
        d.pieslice([48, 14, 112, 86], 180, 360, fill=(182, 219, 255))
        for x in (32, 72, 112):
            d.rectangle([x, 76, x + 12, 86], fill=(255, 219, 110))
    return sprite(20, 14, draw)


def travel():
    """The ship's place in each frame of the game, as the cursor keys move it."""
    x, y, way = 36.0, 84.0, {}
    held = lambda f, name: any(a <= f < b for a, b in L.STEER[name])  # noqa: E731
    for f in range(L.PLAY, L.GAME_OFF + 1):
        y += 2.0 * (held(f, "down") - held(f, "up"))
        x += 1.7 * (held(f, "right") - held(f, "left"))
        way[f] = (round(x), round(y))
    return way


class Game:
    """The game, frame by frame: a flying saucer meets each shot."""

    HIT = 7                                                 # frames from the shot to the saucer

    def __init__(self):
        self.way, (self.far, self.near) = travel(), scenery()
        self.ships = fighter(True), fighter(False)
        kinds = [saucer(c) for c in ((219, 36, 36), (146, 36, 182), (36, 182, 182))]
        self.foes = []                                      # (the frame it's hit; its place then; its picture)
        for k, shot in enumerate(L.FIRE):
            x, y = self.way[shot]
            self.foes.append((shot + self.HIT, x + 34 + 13 * self.HIT, y + 4, kinds[k % 3]))

    def frame(self, f):
        along = f - L.PLAY
        screen = self.far[:, (np.arange(W) + along // 2) % LONG].copy()
        put(screen, self.near[:, (np.arange(W) + along * 3) % LONG], 0, H - 44)
        x, y = self.way[f]
        for hit, fx, fy, picture in self.foes:
            before = hit - f
            if before > 0:
                put(screen, picture, fx + 3 * before, fy + round(16 * math.sin(before / 9.0)))
            elif before > -12:
                self.burst(screen, fx + 10, fy + 7, -before)
        for shot in L.FIRE:
            age = f - shot
            if 0 <= age < self.HIT:
                a = x + 34 + 13 * age
                screen[y + 10:y + 12, a:a + 12] = CREAM
                screen[y + 9:y + 13, a + 3:a + 9] = AMBER
                screen[y + 10:y + 12, a + 2:a + 11] = WHITE
        put(screen, self.ships[f // 3 % 2], x, y)
        hits = sum(f >= foe[0] for foe in self.foes)
        screen[:12] = BLACK
        write(screen, 8, 2, f"SCORE {hits * 500:06d}", WHITE)
        write(screen, 152, 2, "HI 050000", AMBER)
        return screen

    @staticmethod
    def burst(screen, x, y, age):
        yy, xx = np.ogrid[:H, :W]
        apart = np.hypot(xx - x, yy - y)
        for size, colour in ((3 + age, CORAL), (2 + 0.8 * age, AMBER), (4 - 0.2 * age, WHITE)):
            screen[(apart < size) & (apart > 1.3 * age - 5)] = colour


# ---- The glass -------------------------------------------------------------------------------------------------------

def glass_image(picture, border=BLACK):
    """The glass at VIDEO_PX: the picture in its border."""
    whole = np.full(L.VIDEO_PX[::-1], border, np.uint8)
    x, y = L.PICTURE_AT
    whole[y:y + H, x:x + W] = picture
    return Image.fromarray(PALETTE[whole])


def still():
    return glass_image(title(0))


def ground():
    """The glass while the machine starts: its blue, and nothing on it yet."""
    return Image.new("RGB", L.VIDEO_PX, BLUE)


def off(fade=0.0):
    """The glass with the computer off: the tube dark, `fade` of the light left."""
    return Image.new("RGB", L.VIDEO_PX, tuple(round(12 + 50 * fade) for _ in range(3)))
