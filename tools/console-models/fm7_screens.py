"""The FM-7 card's screens, drawn with Pillow: F-BASIC's start-up screen and what's typed on it, a made-up game's title and its play, and the
display's glass over them. fm7_print.py makes the glass's still of BASIC waiting, fm7_video.py the card's video.

The start-up lines are the machine's own, after a photograph of one (hachibitto.com), white on black, 80 columns of its 640 x 200 dots; the
words a cassette brings up (Searching, Found) are not confirmed by one. The game is made up and drawn here in the machine's eight colours:
Lantern Tower, whose climber lights the lanterns of a tower floor by floor, walked and climbed with the keypad and jumping with the space bar
(fm7_layout.py's RIGHT, LEFT, UP and JUMP).
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fm7_layout as L  # noqa: E402
from spectravideo_screens import GLYPHS  # noqa: E402

C = dict(k=(0, 0, 0), b=(30, 50, 255), r=(255, 40, 30), m=(255, 60, 255), g=(20, 230, 70), c=(60, 240, 255), y=(255, 236, 40), w=(255, 255, 255))
SMALL = dict(GLYPHS, **{"F": "1F10101E101010", "J": "0702020202120C", "Y": "11110A04040404", "L": "1010101010101F", "W": "11111115151B11", "G": "0E11101711110F",
                        "K": "11121418141211", "D": "1C12111111121C", "H": "1111111F111111", "X": "11110A040A1111", "/": "01010204081010", ":": "000C0C000C0C00",
                        "-": "0000001F000000", "m": "00001A15151515", "w": "0000111115150A", "\"": "0A0A0A00000000", "&": "0C12140815120D"})

# ---- F-BASIC ---------------------------------------------------------------------------------------------------------

BANNER = ("FUJITSU F-BASIC Version 3.0", "Copyright (C) 1981 By FUJITSU/MICROSOFT", "30530 Bytes Free", "", "Ready")


def typed(f, keys, ink=""):
    return "".join(name.lower() for name, at in keys if f >= at)


def basic(f):
    """BASIC's screen, and its cursor's cell: its lines, then what's been typed and answered by frame f."""
    lines = list(BANNER)
    if f >= L.BANNER:
        return lines + [""]
    lines.append(typed(f, L.LOAD))
    for at, words in ((L.SEARCH, "Searching"), (L.FOUND, "Found:TOWER"), (L.READY, "Ready")):
        if f >= at:
            lines.append(words)
    if f >= L.READY:
        lines.append(typed(f, L.RUN))
    elif f >= L.RETURNS[0]:
        lines.append("")
    return lines


def text_screen(f):
    """The lines in the machine's 8 x 8 cells, a dot two wide for the grid's sake: 40 of its 80 columns' width each."""
    img = Image.new("RGB", (320, 200))
    d = ImageDraw.Draw(img)
    lines = basic(f)
    for row, words in enumerate(lines):
        write(img, 2, 3 + row * 10, words, (214, 216, 214), step=7)
    if f // 8 % 2 == 0 or f in range(L.LOAD[0][1] - 4, L.RETURNS[1] + 4):
        x, y = 2 + 7 * len(lines[-1]), 2 + 10 * (len(lines) - 1)
        d.rectangle([x, y, x + 5, y + 8], fill=C["w"])
    return img


def write(img, x, y, words, ink, scale=1, step=6):
    """Words in cells step dots wide, their dots scale times as large, the first cell's corner at (x, y)."""
    d = ImageDraw.Draw(img)
    for k, ch in enumerate(words):
        for row, bits in enumerate(bytes.fromhex(SMALL[ch])):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    a, b = x + (k * step + col) * scale, y + row * scale
                    d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=ink)


def middle(img, y, words, ink, scale=1, step=6):
    write(img, round((img.width - (len(words) * step - (step - 5)) * scale) / 2), y, words, ink, scale, step)


# ---- The game --------------------------------------------------------------------------------------------------------

FLOORS = (184, 146, 108, 70)                    # each floor's top, the lowest first
LADDERS = ((196, 0), (92, 1), (222, 2))         # a ladder's middle, and the floor it stands on
WALK, CLIMB = 4.6, 38 / 12
LANTERNS = tuple((x, floor) for floor in range(4) for x in ((62, 118, 160, 248), (136, 172, 250), (124, 160, 186, 262), (80, 140, 190, 250))[floor])
CLIMBER = ("...gggg...", "..gggggg..", ".gggwwkw..", ".gggwwww..", "..ggwwww..", "..cccccc..", ".ccccccccw", ".cwcccc...", "..cccccc..", "..cc..cc..", ".www..www.")
GHOST = ("..mmmm..", ".mmmmmm.", "mwkmmwkm", "mwwmmwwm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "m.mm.mm.")


def sprite(img, rows, x, y, scale=2, flip=False):
    d = ImageDraw.Draw(img)
    for j, row in enumerate(rows):
        for i, dot in enumerate(reversed(row) if flip else row):
            if dot != ".":
                a, b = round(x) + i * scale, round(y) + j * scale
                d.rectangle([a, b, a + scale - 1, b + scale - 1], fill=C[dot])


def sky(seed=5):
    """A night with its stars and a yellow moon."""
    img = Image.new("RGB", (320, 200))
    d, dice = ImageDraw.Draw(img), random.Random(seed)
    for _ in range(30):
        x, y = dice.randrange(320), dice.randrange(14, 170)
        d.rectangle([x, y, x + 1, y + 1], fill=C["c"] if dice.random() < 0.3 else C["w"])
    d.ellipse([262, 22, 298, 58], fill=C["y"])
    d.ellipse([254, 18, 286, 50], fill=C["k"])
    return img


def climber(f):
    """Where the climber's feet are at a frame, which way he faces, and the floor he's on."""
    x, y, way = 62.0, float(FLOORS[0]), 1
    for a, b, kind in sorted([s + ("right",) for s in L.RIGHT] + [s + ("left",) for s in L.LEFT] + [s + ("up",) for s in L.UP]):
        n = max(0, min(f, b) - a)
        if kind == "up":
            y -= 38.0 * n / (b - a)
        else:
            x += WALK * n * (1 if kind == "right" else -1) * (1.0 if b != L.RIGHT[0][1] else 134 / (WALK * 24))
            way = way if not n else (1 if kind == "right" else -1)
    leap = min(1.0, max(0.0, (f - L.JUMP) / 12))
    return x, y - 22 * math.sin(math.pi * leap), way


def lit(f, lantern):
    """Whether the climber has passed a lantern by frame f."""
    x, floor = lantern
    for g in range(L.GAME, int(f) + 1, 2):
        a, b, _ = climber(g)
        if abs(a - x) < 8 and -26 < b - FLOORS[floor] < 4:
            return True
    return False


def tower(img, f):
    """The tower's four floors of blue bricks, its ladders, and its lanterns, lit or not."""
    d = ImageDraw.Draw(img)
    for n, y in enumerate(FLOORS):
        d.rectangle([28, y, 291, y + 8], fill=C["b"])
        d.rectangle([28, y, 291, y + 2], fill=C["c"])
        for x in range(28 + 12 * (n % 2), 292, 24):
            d.rectangle([x, y + 3, x + 1, y + 8], fill=C["k"])
    for x, n in LADDERS:
        top, foot = FLOORS[n + 1], FLOORS[n]
        for side in (-8, 6):
            d.rectangle([x + side, top, x + side + 2, foot - 1], fill=C["w"])
        for y in range(top + 4, foot - 2, 7):
            d.rectangle([x - 6, y, x + 6, y + 1], fill=C["w"])
    for x, n in LANTERNS:
        y = FLOORS[n] - 27
        on = lit(f, (x, n))
        d.rectangle([x - 1, y - 2, x, y - 1], fill=C["w"])
        if on:
            d.ellipse([x - 7, y - 2, x + 6, y + 11], fill=C["r"])
        d.rectangle([x - 4, y, x + 3, y + 9], fill=C["y"] if on else C["b"])


def play(f):
    img = sky()
    tower(img, f)
    done = sum(lit(f, lantern) for lantern in LANTERNS)
    x, y, way = climber(f)
    walk = f // 3 % 2 and f < L.JUMP
    sprite(img, CLIMBER[:-2] + ((("...cccc...", "...wwww...") if walk else CLIMBER[-2:])), x - 10, y - 22, flip=way < 0)
    # A ghost comes along the third floor, and is jumped.
    meets = climber(L.JUMP + 6)[0]
    sprite(img, GHOST, meets + (L.JUMP + 6 - f) * 1.9 - 8, FLOORS[2] - 16 - f // 6 % 2 * 2)
    write(img, 28, 4, f"SCORE {done * 100:05d}", C["g"], step=6)
    write(img, 222, 4, "LAMPS", C["y"], step=6)
    write(img, 262, 4, f"{len(LANTERNS) - done:02d}", C["w"], step=6)
    return img


def title(f):
    """The game's name over its tower's top, and what to press."""
    img = sky(9)
    d = ImageDraw.Draw(img)
    for y, words, ink, shade in ((26, "LANTERN", "y", "r"), (78, "TOWER", "c", "b")):
        left = round((320 - (len(words) * 6 - 1) * 6) / 2)
        write(img, left + 3, y + 3, words, C[shade], 6)
        write(img, left, y, words, C[ink], 6)
    d.rectangle([28, 164, 291, 172], fill=C["b"])
    d.rectangle([28, 164, 291, 166], fill=C["c"])
    sprite(img, CLIMBER, 60 + (f - L.TITLE) * 2, 142)
    if (f - L.TITLE) // 7 % 2 == 0 or f >= L.START:
        middle(img, 180, "PRESS SPACE", C["w"], 2)
    return img


# ---- The glass -------------------------------------------------------------------------------------------------------

def shown(f):
    """The picture at a frame of the clip; None while the computer is off."""
    if L.OFF <= f < L.BANNER:
        return None
    if f < L.TITLE or f >= L.BANNER:
        return text_screen(f)
    return title(f) if f < L.GAME else play(f)


def screen(f):
    """The display's glass (SCREEN_PX) at a frame of the clip: a tube's soft dots, darker towards its corners, its black a lit room's dark
    grey, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    x0, y0, x1, y1 = L.PICTURE_BOX
    image, picture = Image.new("RGB", size), shown(f)
    if picture:
        image.paste(picture.resize((640, 400), Image.NEAREST).resize((x1 - x0, y1 - y0), Image.BILINEAR), (x0, y0))
    image = image.filter(ImageFilter.GaussianBlur(0.7))
    image = Image.blend(image, Image.new("RGB", size, (96, 102, 100)), 0.1)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.03, h * 0.04, w * 0.97, h * 0.96], radius=w * 0.08, fill=255)
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.3), edge.filter(ImageFilter.GaussianBlur(w * 0.05)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=16)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
