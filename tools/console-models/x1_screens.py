"""The X1 card's screens, drawn with Pillow: the start-up program, a made-up game's title and its play, and the display's glass over them.
x1_print.py makes the glass's still of the game, x1_video.py the card's video.

The start-up program's words are the machine's own, after photographs of one (setsuhiwa.com): what it asks when it finds nothing to start, and
what it says while it loads a cassette. The game is made up and drawn here in the machine's eight colours at 320 x 200: Skylance, whose jet
flies over the sea with the keypad's arrows and fires with the space bar (x1_layout.py's RIGHT, LEFT_, UP, DOWN and FIRE).
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x1_layout as L  # noqa: E402
from fm7_screens import SMALL  # noqa: E402

C = dict(k=(0, 0, 0), b=(28, 48, 240), r=(250, 40, 34), m=(250, 60, 240), g=(22, 214, 70), c=(60, 226, 250), y=(255, 232, 44), w=(255, 255, 255))
GLYPHS = dict(SMALL, **{",": "0000000000060C"})
WIDE, TALL, HORIZON = 320, 200, 136
ASK = ((52, "Make ready any device"), (68, "Push (F,R,C or T) key"), (92, "F:Floppy"), (102, "R:ROM"), (112, "C:CMT"), (122, "T:Timer"))
JET = ("....w................", "....ww...............", "....www..............", ".bb.wwww.....ccc.....", "rbbbwwwwwwwwwccccww..", "yrbbwwwwwwwwwwwwwwwww", "rbbbbbbbbwwwwwwwwww..", ".....bbbbbbbbb.......",
       "......bbbb...........", "......bb.............")
ENEMY = ("....rr...", "..rrrrrr.", ".rryyrrrm", "mrryyrrmm", ".rrrrrrrm", "..rrrrrr.", "....rr...")
SHOT = 9.0                                      # the shots' speed, dots a frame
HIT = 13                                        # frames from a shot to what it hits


def write(img, x, y, words, ink, scale=1, step=6):
    """Words in cells step dots wide, their dots scale times as large, the first cell's corner at (x, y)."""
    d = ImageDraw.Draw(img)
    for k, ch in enumerate(words):
        for row, bits in enumerate(bytes.fromhex(GLYPHS[ch])):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    a, b = x + (k * step + col) * scale, y + row * scale
                    d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=ink)


def middle(img, y, words, ink, scale=1, step=6):
    write(img, round((img.width - (len(words) * step - (step - 5)) * scale) / 2), y, words, ink, scale, step)


def sprite(img, rows, x, y, scale=2):
    d = ImageDraw.Draw(img)
    for j, line in enumerate(rows):
        for i, dot in enumerate(line):
            if dot != ".":
                a, b = round(x) + i * scale, round(y) + j * scale
                d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=C[dot])


# ---- The game --------------------------------------------------------------------------------------------------------

def game_time(f):
    """Frames since the game began: the clip's end runs on into its beginning."""
    return f - L.GAME if f >= L.GAME else f + L.LENGTH - L.GAME


def spent(spans, g):
    """Frames a key has been down by game time g."""
    out = 0
    for a, b in spans:
        a, b = game_time(a), game_time(a) + b - a
        out += max(0, min(g, b) - a)
    return out


def jet(g):
    """Where the jet is, its middle; when the stage is cleared it flies off."""
    x = 62 + 2.0 * (spent(L.RIGHT, g) - spent(L.LEFT_, g))
    y = 84 - 2.0 * (spent(L.UP, g) - spent(L.DOWN, g))
    away = max(0, g - CLEAR)
    return x + 0.12 * away ** 2, y


CLEAR = game_time(63)
SHOTS = sorted(game_time(f) for f in L.FIRE)


def land(img, g):
    """The sky with its clouds, far hills along the horizon, the sea and an island going by."""
    d, dice = ImageDraw.Draw(img), random.Random(3)
    d.rectangle([0, 0, WIDE, HORIZON], fill=C["c"])
    for _ in range(5):
        x, y, w = (dice.randrange(420) - g * 0.5) % 420 - 60, dice.randrange(26, 92), dice.randrange(34, 60)
        d.ellipse([x, y, x + w, y + 9], fill=C["w"])
        d.ellipse([x + w * 0.25, y - 7, x + w * 0.7, y + 8], fill=C["w"])
    for k in range(6):
        x = (k * 88 - g * 0.8) % 528 - 100
        high = (22, 32, 16, 28, 20, 34)[k]
        d.polygon([(x, HORIZON), (x + 44, HORIZON - high), (x + 92, HORIZON)], fill=C["g"])
        d.polygon([(x + 44, HORIZON - high), (x + 92, HORIZON), (x + 58, HORIZON)], fill=C["b"])
    d.rectangle([0, HORIZON, WIDE, TALL], fill=C["b"])
    for k in range(22):
        y = HORIZON + 4 + (k * 37) % 60
        x = (k * 71 - g * (1.0 + (y - HORIZON) * 0.05)) % 360 - 30
        d.rectangle([x, y, x + 8 + (y - HORIZON) // 5, y + 1], fill=C["c"])
    x = (330 - g * 2.6) % 640 - 200
    d.ellipse([x, 162, x + 168, 196], fill=C["y"])
    d.ellipse([x + 10, 158, x + 156, 188], fill=C["g"])


def play(f):
    g = game_time(f)
    img = Image.new("RGB", (WIDE, TALL))
    land(img, g)
    d = ImageDraw.Draw(img)
    score = 0
    for n, shot in enumerate(SHOTS):
        x0, y0 = jet(shot)
        hx, t = x0 + 26 + SHOT * HIT, g - shot
        if t >= HIT:
            score += 100
        if t < HIT:                                             # what it will hit comes in on a wave
            sprite(img, ENEMY, hx + 2.6 * (HIT - t) - 9, y0 + 16 * math.sin((HIT - t) * 0.09 + n) - 16 * math.sin(n) * (1 if t < 0 else 1 - t / HIT) - 7)
        elif t < HIT + 9:
            r = 5 + 2 * (t - HIT)
            for k, ink in enumerate("ryw"):
                s = r * (1 - k * 0.3)
                d.ellipse([hx - s, y0 - s, hx + s, y0 + s], fill=C[ink])
        if 0 <= t < HIT:
            x = x0 + 26 + SHOT * t
            d.rectangle([x - 9, y0 - 1, x + 5, y0 + 1], fill=C["y"])
    x, y = jet(g)
    sprite(img, JET, x - 22, y - 11)
    if g % 4 < 2:
        d.polygon([(x - 22, y - 3), (x - 32, y), (x - 22, y + 3)], fill=C["y"])
    d.rectangle([0, 0, WIDE, 13], fill=C["k"])
    write(img, 8, 3, f"SCORE {score:05d}", C["w"])
    write(img, 238, 3, "STAGE 1", C["y"])
    if g >= CLEAR + 6:
        for off, ink in ((3, "k"), (0, "y")):
            write(img, 30 + off, 66 + off, "STAGE CLEAR", C[ink], 4)
    return img


def title(f):
    img = Image.new("RGB", (WIDE, TALL))
    land(img, (f - L.LOADED) * 1.5 + 40)
    left = round((WIDE - (8 * 6 - 1) * 6) / 2)
    for off, ink in ((4, "k"), (0, "r")):
        write(img, left + off, 34 + off, "SKYLANCE", C[ink], 6)
    sprite(img, JET, 104 + (f - L.LOADED) * 0.6, 92, 4)
    if (f - L.LOADED) // 7 % 2 == 0 or f >= L.START:
        middle(img, 172, "HIT SPACE KEY", C["w"], 2)
    return img


def text_screen(f):
    """The start-up program: what it asks, then what it's loading."""
    img = Image.new("RGB", (WIDE, TALL))
    if f < L.ASKED + 6:
        for y, words in ASK:
            middle(img, y, words, (226, 228, 226), step=7) if y < 80 else write(img, 126, y, words, (226, 228, 226), step=7)
    else:
        write(img, 30, 40, "IPL is loading SKYLANCE", (226, 228, 226), step=7)
    return img


# ---- The glass -------------------------------------------------------------------------------------------------------

def shown(f):
    """The picture at a frame of the clip; None while the computer is off."""
    if L.OFF <= f < L.IPL:
        return None
    if L.IPL <= f < L.LOADED:
        return text_screen(f)
    return title(f) if L.LOADED <= f < L.GAME else play(f)


def screen(f):
    """The display's glass (SCREEN_PX) at a frame of the clip: a tube's soft dots, darker towards its corners, its black a lit room's dark
    grey, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    x0, y0, x1, y1 = L.PICTURE_BOX
    image, picture = Image.new("RGB", size), shown(f)
    if picture:
        image.paste(picture.resize((640, 400), Image.NEAREST).resize((x1 - x0, y1 - y0), Image.BILINEAR), (x0, y0))
    image = image.filter(ImageFilter.GaussianBlur(0.7))
    image = Image.blend(image, Image.new("RGB", size, (92, 96, 98)), 0.1)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.03, h * 0.04, w * 0.97, h * 0.96], radius=w * 0.08, fill=255)
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.3), edge.filter(ImageFilter.GaussianBlur(w * 0.05)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=16)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
