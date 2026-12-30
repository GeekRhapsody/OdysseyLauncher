"""The MSX turbo R's pictures for the console theme's MSX turbo R card: the title and the game, Odyssey, a made-up one, that
msxturbor_video.py plays; the title is also the still msxturbor_print.py sets on the glass, and its painting is on the disk's label.

They keep to what the machine's V9958 shows, 256 x 212: the title in SCREEN 12's many colours, each four pixels across sharing theirs; the
game in SCREEN 5's sixteen out of 512, flown into the picture over a ground that rushes past, which is what the turbo R's R800 was fast
enough for. System Python (Pillow, numpy).
"""

import functools
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import msxturbor_layout as L
from msx_screens import write
from windows_pc_print import FONTS, gradient

W, H = 256, 212
LEVELS = ["000", "013", "025", "247", "467", "765", "753", "731", "033", "144", "366", "777", "444", "222", "720", "772"]
PALETTE = np.array([[round(int(v) * 255 / 7) for v in entry] for entry in LEVELS], np.uint8)
BLACK, DEEP, BLUE, SKY, PALE, PEACH, AMBER, ORANGE, SEA, FIELD, CREST, WHITE, GREY, DARK, RED, YELLOW = range(16)
CLEAR = 255                                     # in a layer: what lies behind it shows
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47
HORIZON = 92


def in_palette(image, spread=30.0):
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

def craft(d, x, y, k, flame=True):
    """Odyssey's ship from behind and a little above, its nose into the picture."""
    p = lambda *points: [(x + a * k, y + b * k) for a, b in points]  # noqa: E731
    d.polygon(p((-3, 1), (-26, 9), (-27, 12), (-3, 6)), fill=(150, 168, 206))
    d.polygon(p((3, 1), (26, 9), (27, 12), (3, 6)), fill=(206, 220, 240))
    d.polygon(p((-26, 9), (-29, 2), (-27, 12)), fill=(236, 96, 44))
    d.polygon(p((26, 9), (29, 2), (27, 12)), fill=(255, 130, 62))
    d.polygon(p((0, -13), (-6, 3), (-6, 8), (0, 9), (6, 8), (6, 3)), fill=(222, 232, 246))
    d.polygon(p((0, -13), (-6, 3), (-6, 8), (0, 9)), fill=(172, 188, 220))
    d.polygon(p((0, -8), (-2.4, 0), (0, 2), (2.4, 0)), fill=(36, 150, 190))
    if flame:
        for a in (-3.2, 3.2):
            d.ellipse(p((a - 2.3, 5.6), (a + 2.3, 10.2)), fill=(255, 190, 70))
            d.ellipse(p((a - 1.2, 6.7), (a + 1.2, 9.1)), fill=(255, 250, 220))


@functools.lru_cache(None)
def painting(size=(1024, 848), logo=False):
    """The title's painting: the ship flying in over a sea at dusk, towards a ringed planet low over a city's towers."""
    w, h = size
    img = gradient(size, [(0.0, (4, 10, 46)), (0.28, (20, 64, 130)), (0.46, (120, 150, 190)), (0.58, (255, 196, 120)), (0.605, (255, 236, 180)),
                          (0.61, (30, 96, 132)), (0.8, (12, 48, 92)), (1.0, (4, 14, 44))]).convert("RGB")
    glow = Image.new("L", size, 0)
    ImageDraw.Draw(glow).ellipse([0.2 * w, 0.42 * h, 0.96 * w, 0.8 * h], fill=120)
    img.paste((255, 206, 130), (0, 0), glow.filter(ImageFilter.GaussianBlur(w // 14)))
    d = ImageDraw.Draw(img)
    rng = random.Random(1991)
    for _ in range(90):
        x, y, r = rng.randrange(w), rng.randrange(int(h * 0.36)), rng.choice((1, 2, 2))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(230, 240, 255))
    cx, cy, r = 0.7 * w, 0.47 * h, 0.15 * h
    for k in range(40):                                     # the planet, lit from its lower left
        t = k / 39
        tone = tuple(round(a + (b - a) * t) for a, b in zip((120, 40, 40), (255, 214, 150)))
        rr = r * (1 - 0.94 * t)
        d.ellipse([cx - 0.42 * r * t - rr, cy + 0.42 * r * t - rr, cx - 0.42 * r * t + rr, cy + 0.42 * r * t + rr], fill=tone)
    ring = Image.new("L", (round(4 * r), round(4 * r)), 0)
    rd = ImageDraw.Draw(ring)
    middle = 2 * r
    for k, tone in ((1.8, 235), (1.62, 60), (1.57, 200), (1.36, 0)):
        rd.ellipse([middle - k * r, middle - 0.3 * k * r, middle + k * r, middle + 0.3 * k * r], fill=tone)
    hidden = Image.new("L", ring.size, 0)
    ImageDraw.Draw(hidden).ellipse([middle - r, middle - r, middle + r, middle], fill=255)
    ring.paste(0, (0, 0), hidden)
    ring = ring.rotate(-14, Image.BICUBIC)
    img.paste((255, 236, 200), (round(cx - middle), round(cy - middle)), ring)
    d = ImageDraw.Draw(img)
    line = 0.606 * h
    for wide, tall, tone in ((0.055, 0.12, (96, 78, 110)), (0.04, 0.17, (52, 48, 86))):                       # the city's towers against the glow
        x = -0.01 * w
        while x < w:
            a, b = wide * w * rng.uniform(0.5, 1.2), tall * h * rng.uniform(0.2, 1.0) * (0.35 + 0.65 * abs(x / w - 0.62) ** 0.5)
            d.rectangle([x, line - b, x + a, line], fill=tone)
            x += a * rng.uniform(1.0, 1.9)
    for k in range(26):                                     # the light on the sea
        t = k / 25
        y, half = line + 6 + (h - line) * 0.62 * t ** 1.5, w * (0.03 + 0.15 * t) * rng.uniform(0.5, 1.0)
        d.rectangle([0.55 * w - half, y, 0.55 * w + half, y + 2 + 7 * t], fill=(255, 206, 140) if k % 2 else (196, 160, 150))
    craft(d, 0.38 * w, 0.74 * h, 0.0086 * w)
    if logo:
        face = ImageFont.truetype(FONTS + "ariblk.ttf", round(0.185 * w))
        d.text((w / 2, 0.19 * h), "ODYSSEY", font=face, fill=(255, 244, 214), anchor="mm", stroke_width=round(0.008 * w), stroke_fill=(10, 24, 70))
    return img


def many_colours(image):
    """A picture as SCREEN 12 holds it: a brightness of 32 for each pixel, and one colour for each four across."""
    rgb = np.asarray(image.convert("RGB"), np.float32)
    y = rgb @ (0.299, 0.587, 0.114)
    held = (rgb - y[:, :, None]).reshape(H, W // 4, 4, 3).mean(axis=2).repeat(4, axis=1)
    return np.clip(np.round(y / 255 * 31)[:, :, None] * 255 / 31 + np.round(held / 8) * 8, 0, 255).astype(np.uint8)


@functools.lru_cache(None)
def title_picture():
    picture = painting().resize((W, H), Image.LANCZOS)
    face = ImageFont.truetype(FONTS + "ariblk.ttf", 47)
    d = ImageDraw.Draw(picture)
    d.text((W // 2 + 2, 38), "ODYSSEY", font=face, fill=(6, 14, 50), anchor="mm", stroke_width=3, stroke_fill=(6, 14, 50))
    word = Image.new("L", (W, H), 0)
    ImageDraw.Draw(word).text((W // 2, 36), "ODYSSEY", font=face, fill=255, anchor="mm")
    metal = gradient((W, 36), [(0.0, (255, 255, 255)), (0.46, (120, 176, 230)), (0.5, (24, 48, 110)), (0.54, (255, 226, 150)), (1.0, (236, 110, 40))])
    sheet = Image.new("RGB", (W, H))
    sheet.paste(metal.convert("RGB"), (0, 18))
    picture.paste(sheet, (0, 0), word)
    return many_colours(picture)


def title(t):
    """The title, its line of words flashing: t counts from when it's shown, and comes round every 40 frames."""
    screen = title_picture().copy()
    if t % 40 < 28:
        for dx, dy, colour in ((1, 1, (0, 0, 0)), (0, 0, (255, 255, 255))):
            write(screen, 72 + dx, 197 + dy, "PUSH SPACE KEY", colour)
    return screen


def loading(share):
    """The title's picture as it's read from the disk: down the screen to share of its height."""
    screen = title_picture().copy()
    screen[round(H * share / 8) * 8:] = 0
    return screen


# ---- The game --------------------------------------------------------------------------------------------------------

def layer(wide, tall, draw):
    """A drawing in the sixteen colours, clear where nothing was drawn."""
    big = Image.new("RGBA", (wide * 4, tall * 4))
    draw(ImageDraw.Draw(big))
    small = np.asarray(big.resize((wide, tall), Image.LANCZOS))
    out = in_palette(Image.fromarray(small[:, :, :3]), 0.0)
    out[small[:, :, 3] < 128] = CLEAR
    return out


def ship(bank, flame):
    """The ship from behind, tilted into its turn."""
    def draw(d):
        craft(d, 128, 78, 4.2, flame)
    picture = Image.new("RGBA", (256, 160))
    draw(ImageDraw.Draw(picture))
    small = np.asarray(picture.rotate(-9 * bank, Image.BICUBIC).resize((64, 40), Image.LANCZOS))
    out = in_palette(Image.fromarray(small[:, :, :3]), 0.0)
    out[small[:, :, 3] < 128] = CLEAR
    return out


@functools.lru_cache(None)
def saucer(wide):
    """A saucer drawn `wide` pixels across."""
    tall = max(3, round(wide * 0.5))

    def draw(d):
        s = 4 * wide / 40
        d.ellipse([1 * s, 7 * s, 39 * s, 17 * s], fill=(255, 73, 0))
        d.ellipse([4 * s, 7 * s, 36 * s, 13 * s], fill=(255, 255, 73))
        d.ellipse([12 * s, 1 * s, 28 * s, 12 * s], fill=(146, 219, 255))
        for k in range(4):
            d.ellipse([(8 + 7 * k) * s, 12 * s, (11 + 7 * k) * s, 15 * s], fill=(255, 255, 255))
    return layer(wide, tall, draw)


@functools.lru_cache(None)
def sky():
    """The sky and the far hills, twice as wide as the screen and the same at both ends."""
    img = gradient((2 * W, HORIZON), [(0.0, (0, 20, 100)), (0.45, (60, 130, 230)), (0.8, (190, 210, 230)), (1.0, (255, 200, 130))]).convert("RGB")
    d = ImageDraw.Draw(img)
    for x, r in ((70, 17), (396, 9)):
        d.ellipse([x - r, 40 - r, x + r, 40 + r], fill=(255, 236, 200))
        d.ellipse([x - 0.8 * r + 0.3 * r, 40 - r, x + 1.1 * r, 40 + 0.7 * r], fill=(255, 219, 182))
    points = [(x, HORIZON - 7 - 5 * math.sin(2 * math.pi * 3 * x / (2 * W)) - 3 * math.sin(2 * math.pi * 8 * x / (2 * W) + 1)) for x in range(0, 2 * W + 4, 4)]
    d.polygon([(0, HORIZON)] + points + [(2 * W, HORIZON)], fill=(36, 73, 146))
    return in_palette(img)


def travel():
    """The ship's place in each frame of the game, and how far it leans, as the cursor keys move it."""
    x, y, lean, way = 0.0, 0.0, 0.0, {}
    held = lambda f, name: any(a <= f < b for a, b in L.STEER[name])  # noqa: E731
    for f in range(L.PLAY, L.GAME_OFF + 1):
        turn = held(f, "right") - held(f, "left")
        lean += (turn - lean) * 0.25
        x += 3.4 * lean
        y += 1.5 * (held(f, "down") - held(f, "up"))
        way[f] = (x, y, lean)
    return way


class Game:
    """The game, frame by frame: the ground rushing under the ship, towers to fly between, a saucer for each shot."""

    HIT, SPEED = 9, 5.5                                     # frames from a shot to its saucer; how fast the ground comes

    def __init__(self):
        self.way = travel()
        self.ships = {(b, flame): ship(b, flame) for b in (-2, -1, 0, 1, 2) for flame in (True, False)}
        rng = random.Random(800)
        far = self.SPEED * (L.GAME_OFF - L.PLAY) + 400
        self.towers = sorted(((90 + 34 * k, rng.choice((-1, 1)) * rng.uniform(70, 260), rng.uniform(40, 90)) for k in range(int(far / 34))), reverse=True)
        self.foes = [(shot + self.HIT, (24 * math.sin(1.9 * k), -30 + 10 * math.cos(2.6 * k))) for k, shot in enumerate(L.FIRE)]

    def ground(self, screen, along, x):
        """The chequered ground: each line of the screen a distance of its own."""
        rows = np.arange(HORIZON, H)
        deep = 2600.0 / (rows - HORIZON + 3.0)
        across = (np.arange(W)[None] - W / 2) * deep[:, None] / 150.0 + x
        light = (np.floor((deep[:, None] + along) / 34.0) + np.floor(across / 46.0)) % 2 == 0
        near = np.where(light, FIELD, SEA).astype(np.uint8)
        near[deep > 210] = FIELD                            # too far off to tell one square from the next
        near[deep > 420] = CREST
        screen[HORIZON:] = near

    def tower(self, screen, deep, at, tall, x):
        """A tower standing `deep` into the picture: its lit face, its dark side, its windows when it's near."""
        k = 150.0 / deep
        foot, half = round(HORIZON - 3 + 2600.0 / deep), 13 * k
        left, right = round(W / 2 + (at - x) * k - half), round(W / 2 + (at - x) * k + half)
        head = max(0, round(foot - tall * k * 0.9))
        a, b = max(0, left), min(W, right)
        if a >= b or foot <= head:
            return
        screen[head:foot, a:b] = PALE if deep > 200 else GREY
        side = round(left + (right - left) * (0.3 if at > x else 0.7))
        c, d = (a, min(b, side)) if at > x else (max(a, side), b)
        if c < d:
            screen[head:foot, c:d] = SKY if deep > 200 else DARK
        screen[head:head + max(1, round(3 * k)), a:b] = ORANGE

    def frame(self, f):
        x, y, lean = self.way[f]
        along = self.SPEED * (f - L.PLAY)
        screen = np.zeros((H, W), np.uint8)
        screen[:HORIZON] = sky()[:, (np.arange(W) + round(0.45 * x)) % (2 * W)]
        self.ground(screen, along, x)
        for at, across, tall in self.towers:
            if 26 < at - along < 380:
                self.tower(screen, at - along, across, tall, x)
        cx, cy = round(W / 2 + 14 * lean), round(148 + y)
        for hit, (fx, fy) in self.foes:
            before = hit - f
            if 0 < before < 34:
                put(screen, saucer(max(6, round(34 - 0.8 * before))), round(W / 2 + fx - 17 + 0.4 * before), round(cy - 46 + fy + 0.5 * before))
            elif -10 < before <= 0:
                self.burst(screen, W / 2 + fx, cy - 38 + fy, -before)
        for (hit, (fx, fy)), shot in zip(self.foes, L.FIRE):
            age = f - shot
            if 0 <= age < self.HIT:
                t = (age + 1) / self.HIT
                for off in (-15, 15):
                    px, py = round(cx + off + (W / 2 + fx - cx - off) * t), round(cy + 2 + (fy - 40) * t)
                    r = max(1, round(3 * (1 - t)))
                    screen[py - r - 1:py + r + 1, px - r:px + r] = YELLOW
        bank = max(-2, min(2, round(2 * lean)))
        put(screen, self.ships[bank, f // 2 % 2 == 0], cx - 32, cy - 20)
        self.dials(screen, f)
        return screen

    def dials(self, screen, f):
        """The score, and the speed along the bottom."""
        screen[:13] = BLACK
        write(screen, 8, 3, f"SCORE {sum(f >= foe[0] for foe in self.foes) * 500:06d}", WHITE)
        write(screen, 152, 3, "HI 050000", YELLOW)

    @staticmethod
    def burst(screen, x, y, age):
        yy, xx = np.ogrid[:H, :W]
        apart = np.hypot(xx - x, yy - y)
        for size, colour in ((5 + 1.3 * age, RED), (4 + age, ORANGE), (7 - 0.5 * age, YELLOW)):
            screen[(apart < size) & (apart > 1.7 * age - 7)] = colour


# ---- The glass -------------------------------------------------------------------------------------------------------

def glass_image(picture, border=(0, 0, 0)):
    """The glass at VIDEO_PX: a picture, in colours or in the palette, in its border."""
    whole = np.full((*L.VIDEO_PX[::-1], 3), border, np.uint8)
    x, y = L.PICTURE_AT
    whole[y:y + H, x:x + W] = PALETTE[picture] if picture.ndim == 2 else picture
    return Image.fromarray(whole)


def still():
    return glass_image(title(0))


def dark(fade=0.0):
    """The glass while the machine starts: nothing on it yet, `fade` of the light left."""
    return Image.new("RGB", L.VIDEO_PX, tuple(round(8 + 50 * fade) for _ in range(3)))
