"""The MO5 card's screens, drawn with Pillow: the MO5's BASIC as it starts, a made-up game's title and its play, and the television's glass over
them. moto_print.py makes the glass's still of BASIC, moto_video.py the card's video.

BASIC's screen is the machine's own, its words and letters after an emulator's picture of it on Wikimedia Commons (DCMO5-Start.png). The game is
made up and drawn here, 320 x 200 in the MO5's sixteen colours with only two in any eight dots of a line, as the machine has them: Chat perche,
a cat running over the roofs of Paris with the right arrow and jumping from one to the next with the space bar (moto_layout.py's RUN and JUMPS).
"""

import functools
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moto_layout as L  # noqa: E402

SIZE = (320, 200)
# The sixteen colours, near enough.
C = dict(k=(0, 0, 0), r=(236, 40, 30), g=(40, 200, 60), y=(255, 240, 60), b=(20, 30, 190), m=(220, 50, 200), c=(40, 226, 236), w=(255, 255, 255), e=(176, 176, 182),
         p=(236, 130, 140), l=(130, 222, 120), s=(250, 232, 150), n=(104, 112, 216), v=(200, 112, 226), a=(180, 246, 250), o=(246, 164, 30))
PAGE, INK = C["c"], C["b"]
GLYPHS = {"M": "0042665A42424200", "O": "003C424242423C00", "5": "007E407C02423C00", "B": "007C223C22227E00", "A": "001824427E424200", "S": "003C403C02423C00",
          "I": "0038101010103800", "C": "003C424040423C00", "1": "0008182808083C00", ".": "0000000000181800", "0": "003C464A52623C00", "(": "0008101010100800",
          "c": "00003C4240423C00", ")": "0010080808081000", "i": "0800180808081C00", "r": "00005C6240404000", "o": "00003C4242423C00", "s": "00003C403C027C00",
          "f": "000C12107C101000", "t": "0010381010120C00", "9": "003C42423E043800", "8": "003C423C42423C00", "4": "00040C14247E0400", "K": "0044487050484400"}


def basic(f):
    """BASIC as the machine starts, its cursor blinking."""
    img = Image.new("RGB", SIZE, PAGE)
    d = ImageDraw.Draw(img)
    for row, words in enumerate(("MO5 BASIC 1.0", "(c) Microsoft 1984", "OK")):
        for col, ch in enumerate(words):
            for j, bits in enumerate(bytes.fromhex(GLYPHS.get(ch, "00" * 8))):
                for i in range(8):
                    if bits >> (7 - i) & 1:
                        d.point((col * 8 + i, 8 + row * 8 + j), fill=INK)
    if f // 10 % 2 == 0:
        d.rectangle([0, 38, 7, 39], fill=INK)
    return img


# ---- The game --------------------------------------------------------------------------------------------------------
CAT_X, SPEED, LEAP = 104, 4.0, 18               # where the cat is across the screen; dots a frame; a jump's frames
ROOFS = (136, 122, 146, 128, 114, 138, 126, 142)                             # each house's roof, down from the top of the screen
GAP = 30


def travelled(f):
    """How far the cat has run by frame f, in dots."""
    return SPEED * sum(max(0, min(f, b) - a) for a, b in L.RUN)


def houses():
    """The houses, (left, right, roof): the cat reaches the edge of one at each jump, and lands on the next."""
    out, left = [], -220
    for jump, roof in zip(L.JUMPS + (L.JUMPS[-1] + 40,), ROOFS):
        edge = travelled(jump) + CAT_X + 14
        out.append((left, edge, roof))
        left = edge + GAP
    return out + [(left, left + 400, ROOFS[len(out)])]


HOUSES = houses()


def cat_at(f):
    """The cat's feet, down the screen, and how far through a jump it is (0 to 1), if it's in one."""
    for n, jump in enumerate(L.JUMPS):
        if jump <= f < jump + LEAP:
            t, a, b = (f - jump) / LEAP, HOUSES[n][2], HOUSES[n + 1][2]
            return a + (b - a) * t - 30 * 4 * t * (1 - t), t
    done = sum(1 for jump in L.JUMPS if f >= jump)
    return HOUSES[done][2], None


def cat(img, x, y, f, leap, running):
    """The cat, black, its feet at (x, y): running, in the air, or sitting on a roof's edge."""
    d = ImageDraw.Draw(img)
    k = C["k"]
    if running or leap is not None:
        lift = 0 if leap is not None else (f // 3) % 2 * 2
        d.ellipse([x - 20, y - 24 - lift, x + 14, y - 10 - lift], fill=k)
        d.ellipse([x + 8, y - 34 - lift, x + 25, y - 18 - lift], fill=k)
        for a in (10, 19):
            d.polygon([(x + a, y - 31 - lift), (x + a + 5, y - 31 - lift), (x + a + 1, y - 40 - lift)], fill=k)
        d.line([(x - 18, y - 19 - lift), (x - 28, y - 26 - lift), (x - 36, y - 24 - lift), (x - 41, y - 32 - lift)], fill=k, width=4)
        swing = 10 if leap is not None else 9 * math.sin(f * 1.1)
        for hip, s in ((-14, -swing), (-9, swing), (6, -swing * 0.7), (10, swing)):
            d.line([(x + hip, y - 13 - lift), (x + hip + s, y - (6 if leap is not None else 1))], fill=k, width=4)
        d.rectangle([x + 18, y - 28 - lift, x + 20, y - 26 - lift], fill=C["y"])
        return
    d.ellipse([x - 12, y - 25, x + 10, y], fill=k)
    d.ellipse([x - 5, y - 38, x + 13, y - 21], fill=k)
    for a in (-4, 7):
        d.polygon([(x + a, y - 34), (x + a + 5, y - 35), (x + a + 2, y - 44)], fill=k)
    d.line([(x - 9, y - 4), (x - 22, y - 3), (x - 28, y - 9)], fill=k, width=4)
    for a in (1, 7):
        d.rectangle([x + a, y - 32, x + a + 2, y - 30], fill=C["y"])


def fish(d, x, y):
    d.ellipse([x - 8, y - 5, x + 7, y + 5], fill=C["y"])
    d.polygon([(x - 6, y), (x - 14, y - 6), (x - 14, y + 6)], fill=C["y"])
    d.rectangle([x + 2, y - 2, x + 3, y - 1], fill=C["k"])


def fishes():
    """Where the fish hang: at the top of every other jump, and along the roofs."""
    out = []
    for n, jump in enumerate(L.JUMPS):
        for g, up in ((jump + LEAP // 2, 22), (jump - 14, 20)):
            if g > L.GAME + 6 and all(abs(g - other) > 9 for _, _, other in out):
                out.append((travelled(g) + CAT_X + 14, cat_at(g)[0] - up, g))
    return out


FISHES = fishes()


@functools.lru_cache
def sky():
    """Dusk over Paris: bands of colour, the moon, and the Eiffel Tower over the far roofs."""
    img = Image.new("RGB", SIZE, C["b"])
    d = ImageDraw.Draw(img)
    for top, ink in ((26, "n"), (58, "v"), (92, "p"), (122, "o")):
        d.rectangle([0, top, 319, 199], fill=C[ink])
        d.rectangle([0, top - 8, 319, top - 5], fill=C[ink])
    d.ellipse([228, 28, 274, 66], fill=C["s"])
    return img


def far(img, offset):
    """What stands far off, passing slowly."""
    d = ImageDraw.Draw(img)
    ink, x = C["n"], 196 - offset * 0.12
    d.polygon([(x - 3, 58), (x + 3, 58), (x + 6, 100), (x - 6, 100)], fill=ink)
    d.polygon([(x - 7, 100), (x + 7, 100), (x + 14, 128), (x - 14, 128)], fill=ink)
    d.polygon([(x - 15, 128), (x + 15, 128), (x + 32, 172), (x - 32, 172)], fill=ink)
    d.pieslice([x - 16, 142, x + 16, 200], 180, 360, fill=C["o"])
    d.line([x, 46, x, 60], fill=ink, width=2)
    dice = random.Random(7)
    for n in range(22):
        w, h = 26 + dice.randrange(16), 132 + dice.randrange(26)
        a = n * 34 - offset * 0.22 - 20
        d.rectangle([a, h, a + w, 199], fill=ink)
        d.rectangle([a + 5, h - 8, a + 10, h], fill=ink)


def house(d, x0, x1, roof, seed):
    """One of the houses the cat runs over: a zinc roof with its chimneys, and lit windows under it."""
    dice = random.Random(seed)
    d.rectangle([x0, roof, x1, 199], fill=C["b"])
    d.rectangle([x0 - 4, roof, x1 + 4, roof + 5], fill=C["w"])
    d.rectangle([x0 - 2, roof + 6, x1 + 2, roof + 24], fill=C["e"])
    for x in range(round(x0) + 12, round(x1) - 14, 26):
        d.rectangle([x, roof + 10, x + 9, roof + 24], fill=C["y"] if dice.random() < 0.7 else C["k"])
        for y in range(roof + 32, 200, 24):
            d.rectangle([x, y, x + 9, y + 14], fill=C["y"] if dice.random() < 0.6 else C["k"])
    d.rectangle([x0 - 4, roof + 25, x1 + 4, roof + 27], fill=C["w"])


FONT = {size: ImageFont.truetype("ariblk.ttf", size) for size in (13, 40)}


def words(img, text, size, x, y, ink):
    """Words in square dots, their middle at (x, y)."""
    mask = Image.new("L", SIZE, 0)
    ImageDraw.Draw(mask).text((x, y), text, font=FONT[size], fill=255, anchor="mm")
    img.paste(C[ink], (0, 0), mask.point(lambda v: 255 if v > 127 else 0))


def two_colours(img):
    """The MO5's rule: only two colours in any eight dots of a line. The commonest two stay, and the others take the nearer."""
    a = np.asarray(img, dtype=np.int32).reshape(200, 40, 8, 3)
    codes = a[..., 0] * 65536 + a[..., 1] * 256 + a[..., 2]
    out = a.copy()
    for j, i in zip(*np.where(np.array([[len(set(cell)) > 2 for cell in line] for line in codes.tolist()]))):
        values, counts = np.unique(codes[j, i], return_counts=True)
        best = values[np.argsort(-counts)[:2]]
        pair = np.stack([best >> 16, best >> 8 & 255, best & 255], 1)
        nearest = ((a[j, i][:, None] - pair[None]) ** 2).sum(-1).argmin(1)
        out[j, i] = pair[nearest]
    return Image.fromarray(out.reshape(200, 320, 3).astype(np.uint8))


def play(f):
    offset = travelled(f)
    img = sky().copy()
    far(img, offset)
    d = ImageDraw.Draw(img)
    for n, (x0, x1, roof) in enumerate(HOUSES):
        if x1 - offset > -10 and x0 - offset < 330:
            house(d, x0 - offset, x1 - offset, roof, n)
            for x in (x0 + 40, x1 - 70):                          # its chimneys stand behind the cat, low enough to run over
                d.rectangle([x - offset, roof - 12, x - offset + 15, roof], fill=C["r"])
                d.rectangle([x - offset - 2, roof - 14, x - offset + 17, roof - 12], fill=C["o"])
    caught = 0
    for x, y, g in FISHES:
        if f >= g:
            caught += 1
        elif x - offset < 340:
            fish(d, x - offset, y + (f // 6) % 2)
    y, leap = cat_at(f)
    running = any(a <= f < b for a, b in L.RUN)
    cat(img, CAT_X, round(y), f, leap, running)
    d.rectangle([0, 0, 319, 15], fill=C["k"])
    words(img, f"SCORE {caught * 50:04d}", 13, 60, 7, "w")
    words(img, "CHATS 3", 13, 280, 7, "y")
    return two_colours(img)


def title(f):
    """The game's name over the roofs, the cat sitting under it, and what to press."""
    img = sky().copy()
    far(img, -520)
    d = ImageDraw.Draw(img)
    house(d, -20, 340, 150, 3)
    for x in (44, 250):
        d.rectangle([x, 128, x + 18, 150], fill=C["r"])
        d.rectangle([x - 3, 125, x + 21, 128], fill=C["o"])
    cat(img, 118, 150, f, None, False)
    for dx, dy, ink in ((3, 3, "k"), (0, 0, "y")):
        words(img, "CHAT", 40, 100 + dx, 30 + dy, ink)
        words(img, "PERCHÉ", 40, 122 + dx, 72 + dy, ink)
    if (f - L.TITLE) // 8 % 2 == 0 or f >= L.START:
        d.rectangle([96, 178, 223, 195], fill=C["k"])
        words(img, "ESPACE", 13, 160, 186, "w")
    return two_colours(img)


# ---- The glass -------------------------------------------------------------------------------------------------------

def picture(f):
    """The picture at a frame of the clip, and its border's colour."""
    if f < L.BOOT or f >= L.BASIC:
        return basic(f), PAGE
    if f < L.TITLE:
        return Image.new("RGB", SIZE, C["k"]), C["k"]
    if f < L.GAME:
        return title(f), C["k"]
    return play(min(f, L.CART_OUT[0] + 4)), C["k"]                # it stops as the cartridge comes out, until INITIAL PROG.


def screen(f):
    """The television's glass (SCREEN_PX) at a frame of the clip: a tube's soft dots, darker towards its corners, and a faint sheen."""
    size = w, h = L.SCREEN_PX
    x0, y0, x1, y1 = L.PICTURE_BOX
    shown, border = picture(f)
    image = Image.new("RGB", size, border)
    image.paste(shown.resize((960, 600), Image.NEAREST).resize((x1 - x0, y1 - y0), Image.BILINEAR), (x0, y0))
    image = image.filter(ImageFilter.GaussianBlur(1.3))            # the launcher shrinks it many times, without smoothing
    image = Image.blend(image, Image.new("RGB", size, (90, 98, 100)), 0.08)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([w * 0.02, h * 0.03, w * 0.98, h * 0.97], radius=w * 0.08, fill=255)
    image = Image.composite(image, Image.blend(image, Image.new("RGB", size), 0.3), edge.filter(ImageFilter.GaussianBlur(w * 0.04)))
    sheen = Image.new("L", size, 0)
    ImageDraw.Draw(sheen).ellipse([-w * 0.3, -h * 0.6, w * 0.75, h * 0.42], fill=14)
    return Image.composite(Image.new("RGB", size, (255, 255, 255)), image, sheen.filter(ImageFilter.GaussianBlur(w * 0.08)))
