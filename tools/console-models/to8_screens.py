"""The TO8 card's screens, drawn with Pillow: the TO8D's start screen, a made-up game's title and its flight, and the monitor's glass over them.
to8_print.py makes the glass's still of the start screen, to8_video.py the card's video.

The start screen is the machine's own, after a photograph of one (fplanque.com) and a screen grab of a TO8's (boitasite.com). The game is made
up and drawn here in dots twice as wide as they are high, as the TO8's sixteen-colour mode has them: Montgolfière, a hot-air balloon flown
over a valley for its stars with the arrow keys (to8_layout.py's UP, DOWN and RIGHT), started with the space bar.
"""

import functools
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import to8_layout as L  # noqa: E402
import to8_lettering as lettering  # noqa: E402
from spectravideo_screens import GLYPHS  # noqa: E402

SMALL = dict(GLYPHS, **{"D": "1C12111111121C", "F": "1F10101E101010", "K": "11121418141211", "L": "1010101010101F", "G": "0E11101711110F", "X": "11110A040A1111",
                        "Y": "11110A04040404", ":": "000C0C000C0C00", "-": "0000001F000000", "j": "0200060202120C", "m": "00001A15151515", "é": "02040E111F100E",
                        "q": "00000F110F0101", "È": "08041F101E101F", "H": "1111111F111111", "!": "04040404040004"})

# ---- The start screen ------------------------------------------------------------------------------------------------
PAGE, TEAL, BUTTON, INK = (194, 248, 248), (0, 124, 158), (219, 220, 142), (0, 7, 11)
LINES = ((341, "1 BASIC 512 MICROSOFT 1.0", "B"), (360, "2 BASIC MICROSOFT 1.0", "C"), (397, "3 Réglage et préférences", ""), (417, "4 Appel de programme", "E"),
         (436, "5 Exploitation de fichiers", ""))


def text(img, x, y, words, ink):
    """Words in the start screen's wide letters, 16 dots to a letter, their middle at y."""
    d = ImageDraw.Draw(img)
    for k, ch in enumerate(words):
        for row, bits in enumerate(bytes.fromhex(SMALL[ch])):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    a, b = x + k * 16 + col * 3, y - 7 + row * 2
                    d.rectangle([a, b, a + 2, b + 1], fill=ink)


@functools.lru_cache
def start_screen(chosen=None):
    """The menu, 640 x 400; chosen: the letter whose button is pressed, in the ink's colour."""
    img = Image.new("RGB", (640, 400), PAGE)
    d = ImageDraw.Draw(img)
    down = lambda y: round((y - 8) * 0.826)  # noqa: E731
    d.rectangle([24, 14, 616, 140], fill=TEAL)
    img.paste(PAGE, (42, 30), lettering.name_mask((440, 92), 4))
    img.paste(INK, (476, 150), lettering.word_mask((132, 17)))
    y = down(302)
    text(img, 26, y, "DATE: jj-mm-aa", TEAL)
    text(img, 472, y, "RAM: 256K", TEAL)
    for y in (320, 378, 454):
        d.rectangle([24, down(y) - 1, 616, down(y)], fill=TEAL)
    for y, words, letter in LINES:
        y = down(y)
        for x, there in ((25, True), (528, letter)):
            if there:
                d.rectangle([x, y - 8, x + 58, y + 8], fill=TEAL if letter and letter == chosen else BUTTON, outline=TEAL, width=2)
        text(img, 100, y, words, INK)
        if letter:
            text(img, 602, y, letter, INK)
    return img


# ---- The game --------------------------------------------------------------------------------------------------------
# The machine's own sixteen colours, near enough: a dot is two pixels wide and one high.
C = dict(k=(10, 10, 24), w=(255, 255, 255), r=(232, 40, 36), y=(255, 226, 72), b=(28, 74, 190), n=(18, 36, 104), s=(98, 178, 250), p=(176, 222, 255), g=(62, 178, 72),
         d=(22, 112, 62), l=(150, 216, 92), o=(255, 150, 46), v=(120, 84, 170), t=(140, 92, 52), e=(206, 206, 214), m=(238, 120, 150))
FLIGHT = 1.6                                    # dots the valley passes in a frame; faster while the right arrow is held


def dots(rows, img, x, y):
    d = ImageDraw.Draw(img)
    for j, row in enumerate(rows):
        for i, dot in enumerate(row):
            if dot != ".":
                d.point((round(x) + i, round(y) + j), fill=C[dot])


def small(img, x, y, words, ink, scale=1):
    d = ImageDraw.Draw(img)
    for k, ch in enumerate(words):
        for row, bits in enumerate(bytes.fromhex(SMALL[ch])):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    a, b = x + (k * 6 + col) * scale, y + row * 2 * scale
                    d.rectangle([a, b, a + scale - 1, b + 2 * scale - 1], fill=C[ink])


def travelled(f):
    """How far the valley has passed by frame f, in dots."""
    held = sum(max(0, min(f, b) - a) for a, b in L.RIGHT)
    return FLIGHT * (f - L.GAME) + 1.4 * held


def height(f):
    """The balloon's middle, down from the top of the picture, at frame f."""
    y, speed = 96.0, 0.0
    for g in range(L.GAME, f):
        way = -1 if any(a <= g < b for a, b in L.UP) else 1 if any(a <= g < b for a, b in L.DOWN) else 0
        speed += (way * 3.0 - speed) * 0.14
        y = min(122.0, max(56.0, y + speed))
    return y


def stars():
    """Where the stars hang, across the valley and down: along the way the balloon will fly."""
    return [(62 + travelled(g), height(g)) for g in range(L.GAME + 22, L.EJECT + 60, 13)]


STARS = stars()


def balloon(img, x, y, flame=False):
    """The balloon, its middle at (x, y): striped red and yellow, 36 dots high to its basket's foot."""
    d = ImageDraw.Draw(img)
    for j in range(-26, 24):
        t = j / 26 if j < 0 else j / 40
        half = 14.5 * math.sqrt(max(0.0, 1 - t * t)) if j < 0 else 14.5 * (1 - (j / 24) ** 1.7 * 0.72)
        for i in range(-round(half), round(half) + 1):
            stripe = int((math.asin(max(-1, min(1, i / (half + 0.6)))) / math.pi + 0.5) * 7)
            colour = "r" if stripe % 2 == 0 else "y"
            if i > half * 0.72:
                colour = "v" if colour == "r" else "o"
            d.point((round(x) + i, round(y) + j), fill=C[colour])
    for side in (-1, 1):
        d.line([x + side * 4, y + 24, x + side * 3, y + 33], fill=C["t"])
    if flame:
        d.rectangle([x - 1, y + 24, x + 1, y + 29], fill=C["o"])
        d.rectangle([x, y + 22, x, y + 27], fill=C["w"])
    d.rectangle([x - 4, y + 33, x + 4, y + 42], fill=C["t"])
    d.rectangle([x - 4, y + 33, x + 4, y + 34], fill=C["o"])
    d.rectangle([x - 1, y + 28, x + 1, y + 32], fill=C["n"])


def ridge(x, seed, steps):
    """A smooth line of hills, from 0 to 1."""
    return 0.5 + 0.5 * sum(math.sin(x * k + seed * (n + 1.7)) * a for n, (k, a) in enumerate(steps))


def valley(offset):
    """The sky in bands, clouds, two lines of hills, and the ground with its trees, houses and a castle."""
    img = Image.new("RGB", (160, 200), C["s"])
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 160, 26], fill=C["b"])
    for y in range(26, 34, 2):
        d.line([0, y, 160, y], fill=C["b"])
    d.rectangle([0, 104, 160, 200], fill=C["p"])
    for y in range(96, 104, 2):
        d.line([0, y, 160, y], fill=C["p"])
    dice = random.Random(4)
    for n in range(12):
        x = (n * 47 + dice.randrange(20) - offset * 0.35) % 560 - 40
        y = 40 + dice.randrange(50)
        for a, b, w in ((0, 0, 22), (4, -4, 13), (-4, 4, 28)):
            d.rectangle([x + a, y + b, x + a + w, y + b + 4], fill=C["w"])
    for x in range(160):
        far = 118 + 22 * ridge(x + offset * 0.2, 1.0, ((0.021, 0.7), (0.05, 0.3)))
        d.line([x, far, x, 200], fill=C["v"])
        near = 146 + 18 * ridge(x + offset * 0.55, 3.0, ((0.03, 0.6), (0.011, 0.4)))
        d.line([x, near, x, 200], fill=C["d"])
        d.line([x, near, x, near + 2], fill=C["g"])
    d.rectangle([0, 176, 160, 200], fill=C["g"])
    d.rectangle([0, 176, 160, 178], fill=C["l"])
    for n in range(26):
        x = n * 34 + (n * 13) % 17 - offset
        if not -40 < x < 170:
            continue
        kind = n % 5
        if kind == 2:                                           # a castle
            d.rectangle([x, 150, x + 24, 178], fill=C["e"])
            for a in (-3, 21):
                d.rectangle([x + a, 140, x + a + 6, 178], fill=C["w"])
                d.polygon([(x + a - 1, 140), (x + a + 7, 140), (x + a + 3, 126)], fill=C["b"])
            d.rectangle([x + 10, 166, x + 14, 178], fill=C["k"])
        elif kind == 4:                                         # a house
            d.rectangle([x, 164, x + 13, 178], fill=C["w"])
            d.polygon([(x - 2, 164), (x + 15, 164), (x + 6, 152)], fill=C["r"])
            d.rectangle([x + 5, 170, x + 8, 178], fill=C["t"])
        else:                                                   # a poplar
            d.rectangle([x + 2, 172, x + 3, 180], fill=C["t"])
            d.ellipse([x, 150, x + 5, 174], fill=C["d"])
    d.rectangle([0, 188, 160, 200], fill=C["l"])
    for n in range(30):
        x = n * 17 - (offset * 1.3) % 17
        d.rectangle([x, 192, x + 7, 193], fill=C["g"])
    return img


STAR = ("...y...", "...y...", "..yyy..", "yyywyyy", ".ywwwy.", ".ywwwy.", "..yyy..", ".yy.yy.", ".y...y.")


def play(f):
    offset = travelled(f)
    img = valley(offset)
    y = height(f)
    count = 0
    for x, up in STARS:
        at = x - offset
        if at < 44:
            count += 1
        elif at < 170:
            dots(STAR, img, at - 3, up - 4 + (f // 5 + round(x)) % 2)
    balloon(img, 44, y, any(a <= f < b for a, b in L.UP))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 160, 17], fill=C["n"])
    small(img, 5, 2, f"SCORE {count * 50:04d}", "w")
    small(img, 100, 2, "VOL", "y")
    small(img, 122, 2, f"{int(offset) // 4:03d}M", "w")
    return img


def title(f):
    """The game's name in the sky over the balloon, and what to press."""
    img = valley(60)
    balloon(img, 80, 104 - (f - L.TITLE) * 0.5, True)
    d = ImageDraw.Draw(img)
    for x, y, ink in ((10, 14, "n"), (9, 11, "y")):
        small(img, x, y, "MONTGOLFIÈRE", ink, 2)
    d.rectangle([44, 178, 116, 197], fill=C["n"])
    if (f - L.TITLE) // 8 % 2 == 0 or f >= L.START:
        small(img, 63, 181, "ESPACE", "y")
    return img


# ---- The glass -------------------------------------------------------------------------------------------------------

def picture(f):
    """The picture at a frame of the clip, and its border's colour."""
    if f < L.LOADING or f >= L.MENU:
        return start_screen("B" if L.PRESS_B <= f < L.LOADING else None), PAGE
    if f < L.TITLE:                                             # the title comes in from the top as the disk is read
        img = Image.new("RGB", (160, 200), C["k"])
        done = 200 * (f - L.LOADING - 6) // (L.TITLE - L.LOADING - 8)
        if done > 0:
            img.paste(title(L.TITLE).crop((0, 0, 160, min(200, done))), (0, 0))
        return img, C["k"]
    return title(f) if f < L.GAME else play(f), C["k"]


def screen(f):
    """The monitor's glass (SCREEN_PX) at a frame of the clip: a tube's soft dots, darker towards its corners, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    x0, y0, x1, y1 = L.PICTURE_BOX
    shown, border = picture(f)
    image = Image.new("RGB", size, border)
    image.paste(shown.resize((640, 400), Image.NEAREST).resize((x1 - x0, y1 - y0), Image.BILINEAR), (x0, y0))
    image = image.filter(ImageFilter.GaussianBlur(1.3))            # the launcher shrinks it threefold and more, without smoothing
    image = Image.blend(image, Image.new("RGB", size, (90, 98, 100)), 0.08)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.02, h * 0.03, w * 0.98, h * 0.97], radius=w * 0.08, fill=255)
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.3), edge.filter(ImageFilter.GaussianBlur(w * 0.04)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=14)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
