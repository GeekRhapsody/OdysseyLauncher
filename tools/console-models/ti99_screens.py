"""The screens on the TI-99/4A card's monitor, drawn as its TMS9918A draws them: 32 x 24 characters of 8 x 8 dots in 15
colours, and a border. ti99_print.py makes the glass's still from them and ti99_video.py the card's video. Plain Python
(Pillow).

The title screen is laid out as a screenshot on Wikimedia Commons shows it, character for character; the list after it is
from descriptions of it (PRESS, 1 FOR TI BASIC, 2 FOR the module's program, on the same cyan). The characters are drawn in
the manner of the title screen's. The game, Odyssey, is made up: a ship over a scrolling planet, which the joystick
steers and its button fires. Everything is worked out from the clip's frame, so each run draws the same frames.
"""

import math
import random

from PIL import Image, ImageDraw, ImageFilter

import ti99_layout as L

# The TMS9918A's colours, by their numbers.
PALETTE = {1: (0, 0, 0), 2: (33, 200, 66), 3: (94, 220, 120), 4: (84, 85, 237), 5: (125, 118, 252), 6: (212, 82, 77),
           7: (66, 235, 245), 8: (252, 85, 84), 9: (255, 121, 120), 10: (212, 193, 84), 11: (230, 206, 128), 12: (33, 176, 59),
           13: (201, 91, 186), 14: (204, 204, 204), 15: (255, 255, 255)}
BLACK, CYAN, WHITE = PALETTE[1], PALETTE[7], PALETTE[15]
BARS = (6, 3, 1, 11, 12, 13, 15, 4, 2, 13, 8, 14, 5, 9, 10, 6)

# Each character's rows, top to bottom, as the bits of a byte.
GLYPHS = {
    "A": "78 84 84 84 FC 84 84 84", "B": "F8 44 44 78 44 44 44 F8", "C": "78 84 80 80 80 80 84 78", "D": "F8 44 44 44 44 44 44 F8",
    "E": "FC 80 80 F0 80 80 80 FC", "F": "FC 80 80 F0 80 80 80 80", "G": "78 84 80 80 9C 84 84 78", "H": "84 84 84 FC 84 84 84 84",
    "I": "7C 10 10 10 10 10 10 7C", "K": "88 90 A0 C0 A0 90 88 84", "L": "80 80 80 80 80 80 80 FC", "M": "84 CC B4 84 84 84 84 84",
    "N": "84 C4 A4 94 8C 84 84 84", "O": "FC 84 84 84 84 84 84 FC", "P": "F8 84 84 84 F8 80 80 80", "R": "F8 84 84 84 F8 90 88 84",
    "S": "78 84 80 78 04 04 84 78", "T": "7C 10 10 10 10 10 10 10", "U": "84 84 84 84 84 84 84 78", "V": "84 84 84 84 48 48 30 30",
    "X": "84 84 48 30 30 48 84 84", "Y": "44 44 44 28 10 10 10 10", "0": "78 84 84 84 84 84 84 78", "1": "10 30 50 10 10 10 10 7C",
    "2": "78 84 04 08 10 20 40 FC", "3": "78 84 04 38 04 04 84 78", "4": "08 18 28 48 FC 08 08 08", "5": "FC 80 80 F8 04 04 84 78",
    "6": "78 80 80 F8 84 84 84 78", "7": "FC 04 08 10 20 20 20 20", "8": "78 84 84 78 84 84 84 78", "9": "78 84 84 84 7C 04 04 78",
    "-": "00 00 00 00 7C 00 00 00", "@": "3C 42 99 A1 A1 99 42 3C", " ": "00",
}
# TI's mark on the title screen, three characters square.
MARK = ("01FC00 030480 030540 030540 030480 030600 03020C 030C12 FF19BA 80218A C0218A 403DBA 6005A1 3805A1 1C05A1 0EC422 "
        "03E24C 013190 001020 001840 000C40 000720 0003E0")
SHIP = "C00000 F00000 7C0000 7F0000 3FC1C0 3FFFF8 FFFFFF 3FFFF8 7F8000 7C0000 E00000"
SAUCERS = ("07E0 1FF8 366C 7FFE FFFF 2AA8 1008", "07E0 1FF8 6DB6 7FFE FFFF 1554 2004")


def stamp(img, rows, x, y, ink, wide=8, scale=(1, 1)):
    """A shape of hexadecimal rows, its top left at (x, y)."""
    d = ImageDraw.Draw(img)
    sx, sy = scale
    for j, row in enumerate(rows.split()):
        bits = int(row, 16)
        for i in range(wide):
            if bits >> (wide - 1 - i) & 1:
                d.rectangle([x + i * sx, y + j * sy, x + (i + 1) * sx - 1, y + (j + 1) * sy - 1], fill=ink)


def write(img, col, row, text, ink=BLACK, scale=(1, 1)):
    for k, ch in enumerate(text):
        stamp(img, GLYPHS[ch], (col + k * scale[0]) * 8, row * 8, ink, scale=scale)


def picture(colour):
    return Image.new("RGB", L.PICTURE_PX, colour)


def title():
    """The title screen and its border."""
    img = picture(CYAN)
    d = ImageDraw.Draw(img)
    for row in (0, 18):
        for k, colour in enumerate(BARS):
            d.rectangle([16 * k, 8 * row, 16 * k + 15, 8 * row + 23], fill=PALETTE[colour])
    stamp(img, MARK, 120, 40, BLACK, wide=24)
    for col, row, text in ((8, 9, "TEXAS INSTRUMENTS"), (10, 11, "HOME COMPUTER"), (2, 16, "READY-PRESS ANY KEY TO BEGIN"),
                           (4, 22, "@1981  TEXAS INSTRUMENTS")):
        write(img, col, row, text)
    return img, CYAN


def menu():
    """The list of what's there to run."""
    img = picture(CYAN)
    for col, row, text in ((8, 2, "TEXAS INSTRUMENTS"), (10, 4, "HOME COMPUTER"), (2, 8, "PRESS"), (2, 11, "1 FOR TI BASIC"),
                           (2, 14, "2 FOR ODYSSEY")):
        write(img, col, row, text)
    return img, CYAN


# ---- The game --------------------------------------------------------------------------------------------------------

SHIP_X, SPEED = 34, 3.0                         # where the ship flies, and how fast the ground goes by (dots a frame)


def ship_y(f):
    """The ship's height at clip frame f: the joystick moves it while it's held."""
    y = 92.0
    for start, held, way in L.STICK:
        y -= way * 1.9 * min(held, max(0, f - start))
    return round(y)


def ground(x):
    """The planet's height under the picture's foot, at a place along it."""
    return round(20 + 9 * math.sin(x * 0.021) + 6 * math.sin(x * 0.057 + 1.0) + 3 * math.sin(x * 0.13))


def saucers():
    """A saucer for each shot, in the ship's way as the shot gets there: (the frame it's hit, x, y)."""
    out = []
    for k, start in enumerate(L.FIRE):
        reach = 96 + 26 * (k % 3)
        out.append((start + round(reach / 13.0), SHIP_X + 24 + reach, ship_y(start) + 5))
    return out


def burst(d, x, y, since):
    for k in range(14):
        rng = random.Random(k)
        a, r = rng.uniform(0, 2 * math.pi), (3 + since * 1.9) * rng.uniform(0.4, 1.0)
        px, py = x + r * math.cos(a), y + 0.7 * r * math.sin(a)
        d.rectangle([px, py, px + 1, py + 1], fill=PALETTE[(15, 11, 8)[k % 3]])


def land(d, t):
    """The planet's surface scrolling by, and the hills behind it at a third of its speed."""
    w, h = L.PICTURE_PX
    for x in range(0, w, 2):
        far = 24 + 0.8 * ground(x * 1.4 + t * SPEED / 3 + 400)
        d.rectangle([x, h - far, x + 1, h], fill=PALETTE[4])
        near = ground(x + t * SPEED)
        d.rectangle([x, h - near, x + 1, h], fill=PALETTE[12])
        d.rectangle([x, h - near, x + 1, h - near + 1], fill=PALETTE[3])


def game(f):
    """The game at clip frame f."""
    t = f - L.GAME
    img = picture(BLACK)
    d = ImageDraw.Draw(img)
    rng = random.Random(4)
    for k in range(44):
        x, y = rng.randrange(256), rng.randrange(14, 150)
        d.point(((x - t * (1 + k % 2)) % 256, y), fill=PALETTE[(15, 14, 5)[k % 3]])
    d.ellipse([186, 24, 222, 60], fill=PALETTE[9])
    d.ellipse([178, 20, 212, 54], fill=BLACK)
    land(d, t)
    score = 1200
    for k, (hit, x, y) in enumerate(saucers()):
        since = f - hit
        if -46 < since < 0:
            wave = 10 * math.sin(since * 0.22)
            stamp(img, SAUCERS[t // 4 % 2], round(x - 8 - since * 2.6), round(y - 3 + wave * min(1.0, -since / 20)),
                  PALETTE[(13, 11, 8)[k % 3]], wide=16)
        elif 0 <= since < 9:
            burst(d, x, y, since)
        score += 100 * (since >= 0)
    for start, (hit, _, _) in zip(L.FIRE, saucers()):
        if start <= f < hit:
            x = SHIP_X + 24 + 13 * (f - start)
            d.rectangle([x, ship_y(start) + 5, x + 14, ship_y(start) + 6], fill=PALETTE[11])
    stamp(img, SHIP, SHIP_X, ship_y(f), WHITE, wide=24)
    flame = 5 + 3 * (t // 2 % 2)
    d.rectangle([SHIP_X - flame, ship_y(f) + 5, SHIP_X - 1, ship_y(f) + 7], fill=PALETTE[8])
    write(img, 1, 0, f"SCORE {score:05d}", WHITE)
    write(img, 20, 0, "HI 25000", PALETTE[11])
    if t < 22:
        write(img, 9, 5, "ODYSSEY", PALETTE[11], scale=(2, 2))
    return img, BLACK


# ---- The glass -------------------------------------------------------------------------------------------------------

def glass(shown, brightness=1.0):
    """The monitor's glass (SCREEN_PX) with a picture and its border on it, or grey and dark with none: a tube's soft dots,
    darker towards its corners, and a faint sheen."""
    size = L.SCREEN_PX
    dark = Image.new("RGB", size, (30, 33, 34))
    image = dark
    if shown is not None:
        image = Image.new("RGB", L.FRAME_PX, shown[1])
        image.paste(shown[0], tuple((a - b) // 2 for a, b in zip(L.FRAME_PX, L.PICTURE_PX)))
        image = Image.blend(dark, image.resize(size, Image.NEAREST).filter(ImageFilter.GaussianBlur(0.8)), brightness * 0.94)
    w, h = size
    vignette = Image.new("L", size, 0)
    ImageDraw.Draw(vignette).rounded_rectangle([w * 0.03, h * 0.04, w * 0.97, h * 0.96], radius=w * 0.1, fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(w * 0.05))
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.25), vignette)
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=20)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))


def title_glass():
    """The title screen on the glass: the video's first and last frames, and the still shown when none plays."""
    return glass(title())
