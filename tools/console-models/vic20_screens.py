"""The screens on the VIC-20 card's television, drawn as the VIC draws them: 22 x 23 characters of 8 x 8 dots, a colour to
a character's cell, in a border of its own. vic20_print.py makes the glass's still from them and vic20_video.py the card's
video. Plain Python (Pillow).

The characters are drawn here in the manner of Commodore's thin 1977 set, which the VIC has. The game, Odyssey, is made
up: a title, then a ship (Z and X steer it, the space bar fires) under rows of saucers. Everything is worked out from the
clip's frame, so each run draws the same frames.
"""

import random

from PIL import Image, ImageDraw, ImageFilter

import vic20_layout as L

# The VIC's colours as a television shows them.
BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW, ORANGE = (
    (0, 0, 0), (222, 228, 220), (178, 48, 44), (92, 214, 224), (176, 72, 208), (80, 200, 72), (44, 40, 200), (226, 218, 92),
    (204, 104, 40))

# Each character's rows, top to bottom, as the bits of a byte (the 8th row is blank unless given).
GLYPHS = {
    "A": "18 24 42 7E 42 42 42", "B": "7C 22 22 3C 22 22 7C", "C": "1C 22 40 40 40 22 1C", "D": "78 24 22 22 22 24 78",
    "E": "7E 40 40 78 40 40 7E", "F": "7E 40 40 78 40 40 40", "G": "1C 22 40 4E 42 22 1C", "H": "42 42 42 7E 42 42 42",
    "I": "1C 08 08 08 08 08 1C", "J": "0E 04 04 04 04 44 38", "K": "42 44 48 70 48 44 42", "L": "40 40 40 40 40 40 7E",
    "M": "42 66 5A 5A 42 42 42", "N": "42 62 52 4A 46 42 42", "O": "18 24 42 42 42 24 18", "P": "7C 42 42 7C 40 40 40",
    "Q": "18 24 42 42 4A 24 1A", "R": "7C 42 42 7C 48 44 42", "S": "3C 42 40 3C 02 42 3C", "T": "3E 08 08 08 08 08 08",
    "U": "42 42 42 42 42 42 3C", "V": "42 42 42 24 24 18 18", "W": "42 42 42 5A 5A 66 42", "X": "42 42 24 18 24 42 42",
    "Y": "22 22 22 1C 08 08 08", "Z": "7E 02 04 18 20 40 7E", "0": "3C 42 46 5A 62 42 3C", "1": "08 18 28 08 08 08 3E",
    "2": "3C 42 02 0C 30 40 7E", "3": "3C 42 02 1C 02 42 3C", "4": "04 0C 14 24 7E 04 04", "5": "7E 40 78 04 02 44 38",
    "6": "1C 20 40 7C 42 42 3C", "7": "7E 42 04 08 10 10 10", "8": "3C 42 42 3C 42 42 3C", "9": "3C 42 42 3E 02 04 38",
    "*": "08 2A 1C 3E 1C 2A 08", ".": "00 00 00 00 00 18 18", "-": "00 00 00 7E 00 00 00", " ": "00",
}
SHIP = "18 18 3C 24 66 7E FF DB 99 18 3C 24"         # 8 dots wide, drawn twice as wide
SAUCERS = ("0FF0 3FFC 6DB6 FFFF 3FFC 0C30 1818", "0FF0 3FFC DB6D FFFF 3FFC 0C30 300C")
SAUCER_AT = [(col, row) for row in range(3) for col in range(5)]
SAUCER_INK = (PURPLE, YELLOW, GREEN)


def stamp(img, rows, x, y, ink, wide=8, scale=(1, 1)):
    """A shape of hexadecimal rows, its top left at (x, y)."""
    d = ImageDraw.Draw(img)
    sx, sy = scale
    for j, row in enumerate(rows.split()):
        bits = int(row, 16)
        for i in range(wide):
            if bits >> (wide - 1 - i) & 1:
                d.rectangle([x + i * sx, y + j * sy, x + (i + 1) * sx - 1, y + (j + 1) * sy - 1], fill=ink)


def write(img, col, row, text, ink, scale=(1, 1)):
    for k, ch in enumerate(text):
        stamp(img, GLYPHS[ch], (col + k * scale[0]) * 8, row * 8, ink, scale=scale)


def picture(colour):
    return Image.new("RGB", L.VIC_PX, colour)


def boot(cursor=True):
    """The start-up screen and its border."""
    img = picture(WHITE)
    for row, text in ((0, "**** CBM BASIC V2 ****"), (2, "3583 BYTES FREE"), (4, "READY.")):
        write(img, 0, row, text, BLUE)
    if cursor:
        ImageDraw.Draw(img).rectangle([0, 40, 7, 47], fill=BLUE)
    return img, CYAN


def stars(img, t, seed=20):
    """Dots drifting down, a third of them twice as fast."""
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    w, h = L.VIC_PX
    for k in range(42):
        x, y = rng.randrange(w), rng.randrange(h)
        d.point((x, (y + t * (2 if k % 3 == 0 else 1)) % h), fill=(WHITE, CYAN, YELLOW)[k % 3])


def planet(img, x, y, r):
    """A ringed planet, its shadow side dithered as the VIC's two colours to a cell make it."""
    d = ImageDraw.Draw(img)
    d.ellipse([x - r, y - r, x + r, y + r], fill=ORANGE)
    shade = Image.new("1", img.size, 0)
    ImageDraw.Draw(shade).ellipse([x - r, y - r, x + r, y + r], fill=1)
    ImageDraw.Draw(shade).ellipse([x - r - 14, y - r - 10, x + r - 14, y + r - 10], fill=0)
    for j in range(y - r, y + r + 1):
        for i in range(x - r, x + r + 1):
            if shade.getpixel((i, j)) and (i + j) % 2:
                img.putpixel((i, j), BLACK)
    d.arc([x - r - 18, y - 9, x + r + 18, y + 9], -28, 208, fill=YELLOW, width=2)


def title(t):
    """The game's title, t frames in: its name, the planet, PRESS F1 blinking."""
    img = picture(BLACK)
    stars(img, t // 2)
    write(img, 4, 2, "ODYSSEY", YELLOW, scale=(2, 3))
    planet(img, 88, 98, 30)
    if t % 20 < 13:
        write(img, 7, 19, "PRESS F1", GREEN)
    write(img, 0, 22, "1 PLAYER    HI 0025000", WHITE)
    return img, BLACK


def ship_x(f):
    """The ship's left edge at clip frame f: Z and X move it four dots a frame while they're held."""
    x = 80
    for spans, way in ((L.LEFT, -4), (L.RIGHT, 4)):
        for start in spans:
            x += way * min(L.HELD, max(0, f - start))
    return x


def saucer(col, row, t):
    """Where a saucer is, t frames into the game: the rows step across and back, and down a little."""
    step = t // 6 % 16
    return 12 + 30 * col + 2 * (step if step < 8 else 16 - step), 28 + 20 * row + t // 24 * 2


def hits():
    """The saucer each shot takes: {saucer: the clip frame it goes}, worked out shot by shot."""
    gone = {}
    for start in L.FIRE:
        x = ship_x(start) + 7
        for f in range(start, start + 24):
            y = shot_y(f, start)
            left = {at: saucer(*at, f - L.GAME) for at in SAUCER_AT if at not in gone}
            struck = [at for at, (sx, sy) in left.items() if sx - 2 <= x <= sx + 17 and sy - 6 <= y <= sy + 7]
            if struck:
                gone[struck[0]] = f
                break
    return gone


def shot_y(f, start):
    return 148 - 7 * (f - start)


HITS = {}


def game(f):
    """The game at clip frame f."""
    HITS.update(HITS or hits())
    t = f - L.GAME
    img = picture(BLACK)
    d = ImageDraw.Draw(img)
    stars(img, t)
    for at in SAUCER_AT:
        x, y = saucer(*at, t)
        since = f - HITS.get(at, f + 1)
        if since < 0:
            stamp(img, SAUCERS[t // 6 % 2], x, y, SAUCER_INK[at[1]], wide=16)
        elif since < 7:
            for k in range(10):                                 # it bursts
                a, b = random.Random(k).uniform(-1, 1), random.Random(k + 50).uniform(-1, 1)
                px, py = x + 8 + a * (3 + since * 1.8), y + 4 + b * (3 + since * 1.6)
                d.rectangle([px, py, px + 1, py + 1], fill=(WHITE, YELLOW, RED)[k % 3])
    for start in L.FIRE:
        y, ended = shot_y(f, start), min([at for at in HITS.values() if start <= at < start + 24] or [start + 24])
        if start <= f < ended and y > 10:
            d.rectangle([ship_x(start) + 7, y, ship_x(start) + 8, y + 6], fill=WHITE)
    stamp(img, SHIP, ship_x(f), 156, CYAN, scale=(2, 1))
    if t % 4 < 2:
        d.rectangle([ship_x(f) + 7, 169, ship_x(f) + 8, 172], fill=ORANGE)
    score = 50 * sum(1 for at in HITS.values() if at <= f)
    write(img, 0, 0, f"SCORE {score:05d}  HI 25000", WHITE)
    d.rectangle([0, 176, 175, 176], fill=GREEN)
    for k in range(3):
        stamp(img, "18 3C 7E FF DB", 2 + 12 * k, 178, CYAN)
    return img, BLACK


# ---- The glass -------------------------------------------------------------------------------------------------------

def glass(shown, brightness=1.0):
    """The television's glass (SCREEN_PX) with a picture and its border on it, or grey and dark with none: a tube's soft
    dots, darker towards its corners, and a faint sheen."""
    size = L.SCREEN_PX
    dark = Image.new("RGB", size, (20, 22, 23))
    image = dark
    if shown is not None:
        image = Image.new("RGB", L.FRAME_PX, shown[1])
        image.paste(shown[0], L.PICTURE_AT)
        image = Image.blend(dark, image.resize(size, Image.NEAREST).filter(ImageFilter.GaussianBlur(0.8)), brightness)
    w, h = size
    vignette = Image.new("L", size, 0)
    ImageDraw.Draw(vignette).rounded_rectangle([w * 0.05, h * 0.06, w * 0.95, h * 0.94], radius=w * 0.14, fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(w * 0.07))
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.3), vignette)
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=22)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))


def boot_glass():
    """The start-up screen on the glass: the video's first and last frames, and the still shown when none plays."""
    return glass(boot())
