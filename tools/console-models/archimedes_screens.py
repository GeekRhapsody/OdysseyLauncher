"""The Acorn Archimedes's pictures for the console theme's Archimedes card: RISC OS 2's desktop, which archimedes_print.py sets on the
glass as its still, and the filer window, the title and the game archimedes_video.py plays. All of it is drawn here, 320 x 256 pixels.

The desktop is laid out as Acorn's Welcome Guide and Personal Computer World's photographs of January 1989 show it (the icon bar with
the floppy drive on its left, the palette and the Archimedes's sign on its right; a filer window's title bar, icons and scroll bar; the
Applications disc's window),
in RISC OS's sixteen desktop colours. Those photographs show its 640 x 256 mode; this is the 320 x 256 one, whose letters are twice as
wide, so that they hold on a card. The icons are our own drawings. The game, Odyssey, is made up: a ship over a patchwork land, its
faces filled with flat colours. System Python (Pillow).
"""

import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import archimedes_layout as L
from windows_pc_print import FONTS

W, H = 320, 256
WHITE, LIGHT, PALE, MID, GREY, DARK, BLACK = ((v,) * 3 for v in (255, 221, 187, 153, 119, 85, 0))
NAVY, YELLOW, GREEN, RED, CREAM, OLIVE, ORANGE, BLUE = ((0, 68, 153), (238, 238, 0), (0, 204, 0), (221, 0, 0), (238, 238, 187), (85, 136, 0),
                                                       (255, 187, 0), (0, 187, 255))

EDGE = (96, 96, 96)

# The letters: eight rows of eight.
TEXT = {letter: bytes.fromhex(rows) for letter, rows in (pair.split("=") for pair in """
!=1818181818001800 $=0C3F683E0B7E1800 .=0000000000181800 :=0000181800181800 0=3C666E7E76663C00 1=1838181818187E00 2=3C66060C18307E00
3=3C66061C06663C00 4=0C1C3C6C7E0C0C00 5=7E607C0606663C00 6=1C30607C66663C00 7=7E060C1830303000 8=3C66663C66663C00 9=3C66663E060C3800
A=183C66667E666600 D=786C6666666C7800 E=7E60607C60607E00 F=7E60607C60606000 H=6666667E66666600 L=6060606060607E00
M=63777F6B6B636300 O=3C66666666663C00 P=7C66667C60606000 R=7C66667C6C666600 S=3C66603C06663C00
a=00003C063E663E00 c=00003C6660663C00 d=06063E6666663E00 e=00003C667E603C00 f=1C30307C30303000 i=1800381818183C00 l=3818181818183C00
m=0000367F6B6B6300 n=00007C6666666600 o=00003C6666663C00 p=00007C66667C6060 r=00006C7660606000 s=00003E603C067C00 t=30307C3030301C00
u=0000666666663E00 v=00006666663C1800 w=0000636B6B7F3600 y=00006666663E063C""".split())}


def text(d, x, y, words, colour=BLACK):
    """Words in the eight-pixel letters, their top left corner at (x, y)."""
    for k, letter in enumerate(words):
        for row, bits in enumerate(TEXT.get(letter, b"")):
            for col in range(8):
                if bits >> (7 - col) & 1:
                    d.point((x + 8 * k + col, y + row), fill=colour)


# ---- RISC OS's desktop -----------------------------------------------------------------------------------------------

BAR = 212                                       # the icon bar's top
DRIVE = (24, 234)                               # the floppy's icon's middle
TITLE, SCROLL = 13, 13                          # a window's title bar's height, its scroll bar's width
# The two windows, each its box (x0, y0, x1, y1), its name and its files (kind, name, x, y): the Applications disc's, left open, as a
# filer window stays when its disc is taken out, and the game's.
APPS = ((76, 10, 308, 152), "adfs::App1.$", [(kind, name, x, y) for y, row in (
    (42, (("draw", "!Draw"), ("edit", "!Edit"), ("paint", "!Paint"))), (84, (("help", "!Help"), ("fonts", "!Fonts"), ("system", "!System"))),
    (126, (("folder", "DrawDemo"), ("text", "ReadMe"), ("folder", "PaintDemo")))) for x, (kind, name) in zip((116, 188, 258), row)])
GAME = ((18, 86, 232, 204), "adfs::Odyssey.$", [("odyssey", "!Odyssey", 58, 126), ("text", "ReadMe", 128, 126), ("folder", "Levels", 184, 126),
                                               ("folder", "Pictures", 58, 168), ("folder", "Sounds", 128, 168), ("text", "Scores", 184, 168)])


def drive_icon(d, x, y, chosen):
    """The floppy drive: its cream front, its dark slot with a disc's red edge in it, its button."""
    d.rectangle([x - 15, y - 8, x + 15, y + 6], fill=DARK)
    d.rectangle([x - 13, y - 6, x + 13, y + 2], fill=ORANGE if chosen else CREAM)
    d.rectangle([x - 10, y - 4, x + 10, y - 2], fill=BLACK)
    d.rectangle([x - 9, y - 2, x + 8, y - 1], fill=RED)
    d.rectangle([x + 4, y + 3, x + 11, y + 6], fill=PALE)
    d.rectangle([x - 9, y + 4, x - 6, y + 5], fill=RED)


def palette_icon(d, x, y):
    colours = (WHITE, LIGHT, PALE, MID, GREY, DARK, (51, 51, 51), BLACK, NAVY, YELLOW, GREEN, RED, CREAM, OLIVE, ORANGE, BLUE)
    for k, colour in enumerate(colours):
        a, b = x + 6 * (k % 4), y + 5 * (k // 4)
        d.rectangle([a, b, a + 5, b + 4], fill=colour)


def sign_icon(d, x, y, w=26, h=20):
    """The Archimedes's sign, which RISC OS 2's task manager has."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=BLUE)
    right = x + w - 4
    d.polygon([(x + 1, y + h - 1), (right, y), (right, y + h - 1)], fill=YELLOW)
    d.polygon([(x + 13, y + 9), (right, y + 1), (right, y + 9)], fill=RED)
    d.line([(x + 1, y + h - 1), (right, y)], fill=WHITE, width=2)
    d.line([(x + 12, y + 10), (right, y + 10)], fill=WHITE, width=2)
    d.rectangle([right, y, right + 1, y + h - 1], fill=WHITE)


def folder(d, x, y):
    d.polygon([(x - 12, y - 11), (x - 3, y - 11), (x - 1, y - 8), (x + 12, y - 8), (x + 12, y + 8), (x - 12, y + 8)], fill=BLUE, outline=BLACK)
    d.line([(x - 11, y - 5), (x + 11, y - 5)], fill=WHITE)


def sprite(d, kind, x, y):
    """A file's picture, its middle at (x, y)."""
    if kind in ("folder", "fonts", "system"):
        folder(d, x, y)
        if kind == "fonts":
            text(d, x - 4, y - 2, "F", WHITE)
        elif kind == "system":
            d.polygon([(x - 6, y + 6), (x + 6, y - 3), (x + 6, y + 6)], fill=YELLOW, outline=WHITE)
    elif kind == "text":
        d.rectangle([x - 9, y - 12, x + 9, y + 8], fill=WHITE, outline=BLACK)
        for k in range(5):
            d.line([(x - 6, y - 8 + 3 * k), (x + 6 - 4 * (k % 2), y - 8 + 3 * k)], fill=GREY)
    elif kind == "odyssey":
        d.rectangle([x - 13, y - 12, x + 13, y + 8], fill=NAVY, outline=BLACK)
        d.ellipse([x - 1, y - 9, x + 10, y + 2], fill=ORANGE)
        d.polygon([(x - 11, y + 6), (x - 4, y - 6), (x, y + 6), (x - 4, y + 3)], fill=WHITE)
    elif kind == "help":
        d.rectangle([x - 11, y - 12, x + 11, y + 8], fill=NAVY, outline=BLACK)
        d.rectangle([x - 1, y - 9, x + 2, y - 7], fill=WHITE)
        d.polygon([(x - 4, y - 4), (x + 2, y - 4), (x + 2, y + 3), (x + 5, y + 3), (x + 5, y + 5), (x - 4, y + 5), (x - 4, y + 3), (x - 1, y + 3),
                   (x - 1, y - 2), (x - 4, y - 2)], fill=WHITE)
    elif kind == "draw":
        d.line([(x - 5, y - 12), (x - 11, y + 8)], fill=BLACK, width=2)
        d.line([(x - 5, y - 12), (x + 1, y + 8)], fill=BLACK, width=2)
        d.line([(x - 9, y), (x - 1, y)], fill=BLACK)
        d.polygon([(x + 5, y - 12), (x + 10, y - 12), (x + 10, y + 3), (x + 7, y + 9), (x + 5, y + 3)], fill=YELLOW, outline=BLACK)
    elif kind == "edit":
        d.polygon([(x + 8, y - 12), (x + 11, y - 9), (x, y + 6), (x - 6, y + 9), (x - 3, y + 3)], fill=NAVY, outline=BLACK)
        d.rectangle([x - 11, y - 9, x - 4, y - 3], fill=NAVY, outline=BLACK)
        d.rectangle([x - 9, y - 12, x - 6, y - 9], fill=RED, outline=BLACK)
    else:
        for a, b, colour in ((-8, -7, RED), (0, -9, ORANGE), (8, -6, GREEN), (-9, 2, BLUE), (8, 3, NAVY)):
            d.ellipse([x + a - 4, y + b - 3, x + a + 4, y + b + 3], fill=colour)
        d.line([(x - 4, y + 8), (x + 4, y - 5)], fill=BLACK, width=3)


def file_icon(d, kind, name, x, y, chosen):
    """A file in a window, its sprite over its name; chosen, its name is white on black."""
    sprite(d, kind, x, y)
    left = x - 4 * len(name)
    if chosen:
        d.rectangle([left - 2, y + 12, left + 8 * len(name) + 1, y + 21], fill=BLACK)
    text(d, left, y + 13, name, WHITE if chosen else BLACK)


def arrow(d, x, y, way):
    d.polygon([(x, y + 3 * way), (x - 3, y - 2 * way), (x + 3, y - 2 * way)], fill=BLACK)


def window(d, spec, chosen=False):
    """A filer window, its lines greys rather than black, which would break into dots in the grid: the back and close
    icons, its name, the toggle size icon; its scroll bar; its files, the first one perhaps chosen."""
    (x0, y0, x1, y1), name, files = spec
    d.rectangle([x0, y0, x1, y1], fill=EDGE)
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], fill=LIGHT)
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y0 + TITLE], fill=PALE)
    d.rectangle([x1 - SCROLL, y0 + TITLE, x1 - 1, y1 - 1], fill=PALE)
    for x in (x0 + 12, x0 + 24, x1 - SCROLL):
        d.line([(x, y0 + 1), (x, y0 + TITLE)], fill=GREY)
    d.line([(x0 + 1, y0 + TITLE), (x1 - 1, y0 + TITLE)], fill=GREY)
    d.line([(x1 - SCROLL, y0 + TITLE), (x1 - SCROLL, y1 - 1)], fill=GREY)
    d.rectangle([x0 + 3, y0 + 3, x0 + 7, y0 + 7], fill=WHITE, outline=DARK)
    d.rectangle([x0 + 5, y0 + 5, x0 + 9, y0 + 10], fill=GREY, outline=DARK)
    for a in (0, 1):
        d.line([(x0 + 15 + a, y0 + 4), (x0 + 20 + a, y0 + 9)], fill=BLACK)
        d.line([(x0 + 20 + a, y0 + 4), (x0 + 15 + a, y0 + 9)], fill=BLACK)
    d.rectangle([x1 - 9, y0 + 3, x1 - 3, y0 + 10], fill=WHITE, outline=DARK)
    d.rectangle([x1 - 9, y0 + 7, x1 - 6, y0 + 10], fill=GREY, outline=DARK)
    text(d, (x0 + 24 + x1 - SCROLL) // 2 - 4 * len(name), y0 + 3, name)
    for y, way in ((y0 + TITLE + 7, -1), (y1 - 7, 1)):
        d.line([(x1 - SCROLL, y - 7 * way), (x1 - 1, y - 7 * way)], fill=GREY)
        arrow(d, x1 - SCROLL // 2, y, way)
    d.rectangle([x1 - SCROLL + 3, y0 + TITLE + 17, x1 - 4, y1 - 17], fill=LIGHT, outline=GREY)
    for k, (kind, words, x, y) in enumerate(files):
        file_icon(d, kind, words, x, y, chosen and k == 0)


def pointer(d, x, y, busy):
    """RISC OS's blue arrow; or its hourglass, while the disc is read."""
    x, y = round(x), round(y)
    if busy:
        d.polygon([(x - 7, y - 10), (x + 7, y - 10), (x, y), (x + 7, y + 10), (x - 7, y + 10), (x, y)], fill=BLUE, outline=NAVY)
        return
    d.polygon([(x, y), (x + 12, y + 9), (x + 7, y + 10), (x + 10, y + 16), (x + 6, y + 18), (x + 3, y + 11), (x, y + 14)], fill=BLUE, outline=NAVY)


def desktop(at, opened=False, chosen="", busy=False):
    """The desktop: its icon bar, the Applications disc's window, the game's over it if it's open, and the pointer. chosen: the icon a click has turned dark."""
    img = Image.new("RGB", (W, H), GREY)
    d = ImageDraw.Draw(img)
    d.rectangle([0, BAR, W - 1, H - 1], fill=LIGHT)
    d.line([(0, BAR), (W, BAR)], fill=EDGE)
    drive_icon(d, *DRIVE, chosen == "drive")
    text(d, DRIVE[0] - 8, 244, ":0")
    palette_icon(d, 252, 224)
    sign_icon(d, 285, 224)
    window(d, APPS)
    if opened:
        window(d, GAME, chosen == "app")
    pointer(d, *at, busy)
    return img


# ---- Odyssey ---------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=None)
def face(name, size):
    return ImageFont.truetype(FONTS + name, size)


def sky():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = min(1.0, y / 120)
        d.line([(0, y), (W, y)], fill=(int(8 + 60 * t), int(12 + 74 * t), int(56 + 120 * t)))
    rng = random.Random(9)
    for _ in range(60):
        x, y, v = rng.randrange(W), rng.randrange(70), rng.randrange(120, 256)
        d.point((x, y), fill=(v, v, 255))
    d.ellipse([218, 18, 266, 66], fill=(238, 120, 60))
    d.ellipse([222, 20, 258, 54], fill=(250, 158, 88))
    return img


def ground(x, z):
    """The land's height at a corner of its patchwork; the sea is at 0."""
    h = 2.2 * math.sin(0.55 * x + 0.8) + 1.7 * math.sin(0.43 * z + 0.4 * x) + 1.3 * math.cos(0.9 * z - 0.35 * x)
    return max(0.0, 0.5 * round(2 * h * 0.62))


def land_colour(x, z, h, tilt):
    if h <= 0.01:
        base = (30, 84, 190) if (x + z) % 2 else (38, 98, 206)
    elif h < 0.8:
        base = (214, 190, 104)
    else:
        base = ((62, 158, 52), (92, 178, 60), (44, 132, 60), (120, 170, 70))[(3 * x + 5 * z + x * z) % 4]
    k = 1.0 + 0.16 * max(-2.0, min(2.0, tilt))
    return tuple(min(255, max(0, int(v * k))) for v in base)


HORIZON, FOCAL, EYE, NEAR, FAR, SIDE = 92, 250.0, 6.4, 5.0, 25, 13


def seen(x, y, z):
    """A place in front of the eye (x across, y up, z away) on the raster."""
    return W / 2 + x * FOCAL / z, HORIZON + (EYE - y) * FOCAL / z


def land(d, px, pz):
    """The patchwork round (px, pz), its far rows first, faded into the distance."""
    x0, z0 = math.floor(px), math.floor(pz)
    for row in range(FAR, 3, -1):
        for col in sorted(range(-SIDE, SIDE), key=lambda c: -abs(c + 0.5)):
            x, z = x0 + col, z0 + row
            corners = [(x, z), (x + 1, z), (x + 1, z + 1), (x, z + 1)]
            high = [ground(*c) for c in corners]
            if z - pz < NEAR - 0.6:
                continue
            colour = land_colour(x, z, max(high), high[0] - high[1] + 0.6 * (high[3] - high[0]))
            t = max(0.0, (row - FAR + 9) / 9)
            colour = tuple(int(a + (b - a) * t * 0.8) for a, b in zip(colour, (68, 86, 176)))
            d.polygon([seen(a - px, h, max(NEAR - 0.6, b - pz)) for (a, b), h in zip(corners, high)], fill=colour)
            if (7 * x + 11 * z) % 13 == 0 and min(high) > 0.9:
                tree(d, x + 0.5 - px, sum(high) / 4, z + 0.5 - pz)


def tree(d, x, y, z):
    foot, top = seen(x, y, z), seen(x, y + 1.3, z)
    half = 0.36 * FOCAL / z
    d.polygon([(foot[0] - half, foot[1]), (foot[0] + half, foot[1]), top], fill=(20, 92, 44))
    d.polygon([(foot[0], foot[1]), (foot[0] + half, foot[1]), top], fill=(12, 68, 36))


SHIP_Z = 8.6


def craft(d, x, y, bank, climb, thrust, f):
    """The ship from behind and above, banking as it turns, its engine's flame under it."""
    c, s = math.cos(bank), math.sin(bank)

    def at(a, b, away):
        a, b = a * c - b * s, a * s + b * c
        return seen(x + a, y + b + 0.35 * climb * away, SHIP_Z + away)
    left, right, nose, tail, top = at(-1.25, -0.1, -0.7), at(1.25, -0.1, -0.7), at(0, 0.0, 1.5), at(0, 0.12, -0.8), at(0, 0.75, -0.25)
    if thrust:
        low = at(0, -1.0 - 0.35 * (f % 3), -1.0)
        d.polygon([at(-0.35, 0, -0.8), at(0.35, 0, -0.8), low], fill=(255, 196, 40))
        d.polygon([at(-0.18, 0, -0.8), at(0.18, 0, -0.8), ((low[0] + tail[0]) / 2, (low[1] + tail[1]) / 2)], fill=(255, 252, 200))
    d.polygon([left, nose, top], fill=(236, 240, 250))
    d.polygon([right, nose, top], fill=(150, 166, 206))
    d.polygon([left, top, tail], fill=(214, 40, 40))
    d.polygon([right, top, tail], fill=(150, 20, 28))
    mid = at(0, 0.42, 0.55)
    d.ellipse([mid[0] - 3, mid[1] - 2, mid[0] + 3, mid[1] + 2], fill=(40, 200, 250))


class Game:
    """Odyssey: the ship over the patchwork, steered by the cursor keys as the clip presses them (L.TURNS)."""

    def __init__(self):
        self.backdrop = sky()
        self.states = {}
        x, z, y, side, rise, score = 3.0, 2.0, 3.6, 0.0, 0.0, 0
        for f in range(L.GAME_IN[0], L.DESKTOP + 1):
            held = {name: any(a <= f < b for a, b in spans) for name, spans in L.TURNS.items()}
            side += (0.105 * (held["right"] - held["left"]) - side) * 0.16
            rise += (0.075 * (held["up"] - held["down"]) - rise) * 0.14
            x, z, y = x + side, z + 0.13, max(3.0, min(5.2, y + rise))
            score += 10 if f % 6 == 0 else 0
            self.states[f] = (x, z, y, side / 0.105, rise / 0.075, held["up"], score)

    def frame(self, f):
        x, z, y, bank, climb, thrust, score = self.states[f]
        img = self.backdrop.copy()
        d = ImageDraw.Draw(img)
        land(d, x, z)
        floor = seen(0, max(ground(round(x), round(z + SHIP_Z)), 0.0) + 0.05, SHIP_Z)
        d.ellipse([floor[0] - 20, floor[1] - 4, floor[0] + 20, floor[1] + 4], fill=(14, 52, 40))
        craft(d, 0.0, y, -0.55 * bank, climb, thrust or f % 8 < 5, f)
        self.panel(d, score, f)
        return img

    def panel(self, d, score, f):
        """The score and the fuel, over the sky."""
        font = face("ariblk.ttf", 17)
        d.text((9, 4), f"{score:05d}", font=font, fill=(255, 236, 90))
        d.rectangle([224, 10, 310, 19], fill=(20, 24, 60), outline=WHITE)
        left = 1 - (f - L.GAME_IN[0]) / 260
        d.rectangle([226, 12, 226 + int(82 * left), 17], fill=(60, 224, 90))


def title(n):
    """The title screen, n frames on: Odyssey's name over its land, and how to start."""
    img = sky()
    d = ImageDraw.Draw(img)
    land(d, 3.0, 2.0 + 0.02 * n)
    font = face("ariblk.ttf", 58)
    for dx, dy, colour in ((3, 4, (10, 12, 40)), (0, 0, (255, 214, 60))):
        d.text((160 + dx, 70 + dy), "ODYSSEY", font=font, fill=colour, anchor="mm", stroke_width=2, stroke_fill=(150, 30, 30) if colour[0] > 99 else colour)
    if n % 24 < 17:
        d.text((160, 226), "PRESS SPACE", font=face("ariblk.ttf", 22), fill=WHITE, anchor="mm", stroke_width=2, stroke_fill=(10, 12, 40))
    return img


def faded(img, t):
    return img if t >= 1 else Image.blend(Image.new("RGB", img.size), img, max(0.0, t))


def glass_image(img, border=GREY):
    """A picture on the glass: the raster in its border, a little soft, as the tube shows it (and so that its letters don't break into black
    dots in the grid)."""
    glass = Image.new("RGB", L.VIDEO_PX, border)
    glass.paste(img, L.RASTER_AT)
    return glass.filter(ImageFilter.GaussianBlur(0.75))
