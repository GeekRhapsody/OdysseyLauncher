"""What the Macintosh card's screen shows, for its video and the glass's still (macintosh_video.py, macintosh_print.py): the disk
asking with its question mark, the happy Mac, Welcome to Macintosh. and a made-up game, Odyssey, in its window.

Each screen is drawn a pixel to each of the Macintosh's 512 x 342, black or white as it had, then set in the glass. The
desktop's checkerboard is one even tone here, the light it gives: at the size a card shows it, its pixels would only shimmer.
The icons are three times their size, so that they can be made out on a card. Python (Pillow).
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import macintosh_layout as L  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

W, H = L.MAC_PX
BLACK, WHITE, DESK = 0, 255, 188
ICON = 3                                         # the icons' pixels, in the screen's
GLOW = ((20, 240), (24, 255), (22, 226))         # black and white, red, green and blue: a cool white under the launcher's lights
WINDOW = (26, 32, W - 28, H - 14)                # the game's window, inside its frame from its title bar down


def font(size):
    return ImageFont.truetype(FONTS + "arialbd.ttf", size)


def words(d, at, text, size, fill, anchor="mm"):
    d.fontmode = "1"
    d.text(at, text, font=font(size), fill=fill, anchor=anchor)


def desktop():
    """The grey desktop, its corners round as the Macintosh drew them."""
    img = Image.new("L", (W, H), BLACK)
    ImageDraw.Draw(img).rounded_rectangle([0, 0, W - 1, H - 1], 8, fill=DESK)
    return img


def blocks(d, x, y, parts):
    for x0, y0, x1, y1, fill in parts:
        d.rectangle([x + x0 * ICON, y + y0 * ICON, x + x1 * ICON - 1, y + y1 * ICON - 1], fill=fill)


def asking(mark=True):
    """The disk, its question mark blinking."""
    img = desktop()
    d = ImageDraw.Draw(img)
    x, y = W // 2 - 15 * ICON, H // 2 - 15 * ICON
    blocks(d, x, y, [(0, 0, 30, 30, BLACK), (1, 1, 29, 29, WHITE), (7, 1, 22, 11, BLACK), (8, 1, 21, 10, WHITE),
                     (16, 2, 19, 9, BLACK), (4, 14, 26, 29, BLACK), (5, 15, 25, 29, WHITE)])
    if mark:
        words(d, (x + 15 * ICON, y + 22 * ICON + 1), "?", 11 * ICON, BLACK)
    return img


def happy():
    """The happy Mac."""
    img = desktop()
    blocks(ImageDraw.Draw(img), W // 2 - 11 * ICON, H // 2 - 16 * ICON,
           [(0, 0, 22, 28, BLACK), (1, 1, 21, 27, WHITE), (3, 3, 19, 17, BLACK), (4, 4, 18, 16, WHITE),
            (7, 6, 8, 8, BLACK), (14, 6, 15, 8, BLACK), (11, 6, 12, 11, BLACK), (10, 10, 11, 11, BLACK),
            (7, 12, 8, 13, BLACK), (8, 13, 14, 14, BLACK), (14, 12, 15, 13, BLACK),
            (12, 21, 19, 22, BLACK), (3, 21, 5, 22, BLACK), (1, 28, 21, 32, BLACK), (2, 28, 20, 31, WHITE)])
    return img


def welcome():
    img = desktop()
    d = ImageDraw.Draw(img)
    x, y = W // 2, H // 2 - 24
    d.rectangle([x - 158, y - 38, x + 158, y + 38], fill=WHITE, outline=BLACK)
    d.rectangle([x - 154, y - 34, x + 154, y + 34], outline=BLACK, width=2)
    words(d, (x, y), "Welcome to Macintosh.", 25, BLACK)
    return img


def bar(d, title):
    """The menu bar, and the window's frame with its title."""
    d.rounded_rectangle([0, 0, W - 1, 19], 8, fill=WHITE)
    d.rectangle([0, 10, W - 1, 19], fill=WHITE)
    d.line([0, 20, W - 1, 20], fill=BLACK)
    d.ellipse([13, 5, 24, 15], fill=BLACK)                  # the Apple menu's
    d.polygon([(18, 4), (22, 0), (21, 4)], fill=BLACK)
    for x, word in ((40, "File"), (84, "Edit"), (130, "Game")):
        words(d, (x, 11), word, 15, BLACK, "lm")
    x0, y0, x1, y1 = WINDOW
    d.rectangle([x0 + 2, y0 + 2, x1 + 3, y1 + 3], fill=BLACK)
    d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=WHITE, outline=BLACK)
    d.rectangle([x0 + 2, y0 + 4, x1 - 2, y0 + 15], fill=130)           # its stripes, one tone as the desktop is
    d.rectangle([W // 2 - 42, y0 + 1, W // 2 + 42, y0 + 17], fill=WHITE)
    words(d, (W // 2, y0 + 10), title, 16, BLACK)
    d.rectangle([x0, y0 + 19, x1, y1], fill=BLACK)


def ship(d, x, y, flame):
    d.polygon([(x + 34, y), (x - 26, y - 17), (x - 14, y), (x - 26, y + 17)], fill=WHITE)
    d.polygon([(x - 18, y - 5), (x - 28 - flame, y), (x - 18, y + 5)], fill=WHITE)


def planet(img, cx, cy, r):
    """The ringed planet, in shade to its right, the ring behind it hidden."""
    d = ImageDraw.Draw(img)
    ring = [cx - round(1.8 * r), cy - r // 3, cx + round(1.8 * r), cy + r // 3]
    d.arc(ring, 180, 360, fill=WHITE, width=3)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)
    px = img.load()
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r and (x - cx + 0.45 * r) ** 2 + (y - cy + 0.25 * r) ** 2 > (1.1 * r) ** 2:
                px[x, y] = 85                                # a quarter of its dots
    d.arc([ring[0] - 2, ring[1] - 2, ring[2] + 2, ring[3] + 2], 0, 180, fill=BLACK, width=8)
    d.arc(ring, 0, 180, fill=WHITE, width=3)


def rocks():
    """Each rock: the click that hits it, and how high it flies."""
    out = []
    for f in L.CLICKS:
        x, y = ship_at(f)
        out.append((f + 8, x + 34 + 8 * 17, y))
    return out


def ship_at(f):
    """Where the ship is: the mouse moves it."""
    x, y = L.mouse_at(f)
    return 108 + 4.2 * x, 188 - 8.5 * y


def game(f):
    """The game at a frame: the ship goes where the mouse does and fires on its clicks; each shot breaks a rock."""
    img = desktop()
    d = ImageDraw.Draw(img)
    bar(d, "Odyssey")
    x0, y0, x1, y1 = WINDOW
    y0 += 20
    rng = random.Random(5)
    for k in range(70):                                      # the stars go by, the near ones faster
        speed, x, y = 1 + k % 3, rng.randint(0, x1 - x0 - 4), rng.randint(y0 + 2, y1 - 3)
        x = x0 + 1 + (x - speed * f) % (x1 - x0 - 4)
        d.rectangle([x, y, x + 1, y + 1], fill=WHITE if k % 3 else 150)
    planet(img, 382 - (f - L.GAME) // 6, 128, 40)
    hits = 0
    for hit, x, y in rocks():
        if f < hit:
            at, r = x + (hit - f) * 5, 15
            if at < x1 - 20:
                d.polygon([(at + r * k * math.cos(a), y + r * k * math.sin(a)) for a, k in
                           zip([2 * math.pi * i / 9 + 0.04 * f for i in range(9)], (1, 0.8, 1.1, 0.9, 1, 0.75, 1.1, 0.95, 0.8))],
                          fill=170, outline=WHITE)
        else:
            hits += 1
            if f < hit + 9:                                  # it flies apart
                for i in range(10):
                    a, s = 2 * math.pi * i / 10, 6 + 4 * (f - hit)
                    d.rectangle([x + s * math.cos(a) - 2, y + s * math.sin(a) - 2, x + s * math.cos(a) + 2, y + s * math.sin(a) + 2],
                                fill=WHITE)
    for click in L.CLICKS:
        if click <= f < click + 8:
            x, y = ship_at(click)
            x += 36 + 17 * (f - click)
            d.rectangle([x, y - 2, x + 22, y + 1], fill=WHITE)
    x, y = ship_at(f)
    ship(d, x, y, 8 + 5 * (f % 4 // 2))
    words(d, (x0 + 10, y1 - 14), f"SCORE {hits * 100:04d}", 18, WHITE, "lm")
    return img


def glass(picture):
    """A picture set in the glass: black round it, and what the tube makes of black and white."""
    gw, gh = L.SCREEN_PX
    out = Image.new("L", (gw, gh), BLACK)
    out.paste(picture, ((gw - W) // 2, (gh - H) // 2))
    tones = [out.point([round(lo + (hi - lo) * v / 255) for v in range(256)]) for lo, hi in GLOW]
    return Image.merge("RGB", tones)


def frame(f):
    """The glass at a frame of the clip."""
    if f < L.HAPPY or f >= L.ASKS:
        return glass(asking((f if f < L.HAPPY else f - L.LENGTH) // L.BLINK % 2 == 0))
    if f < L.WELCOME:
        return glass(happy())
    if f < L.GAME:
        return glass(welcome())
    return glass(game(f))


