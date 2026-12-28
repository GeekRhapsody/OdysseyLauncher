"""The Amstrad CPC card's screen, drawn with Pillow: the CPC's text screens (its boot screen, the loader's messages), the game's title
picture in mode 0 and its loading, and the CTM644's glass over them. amstrad_cpc_print.py makes the glass's still of the boot
screen, amstrad_cpc_video.py the card's video. The game, Odyssey, and its picture are made up.
"""

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import amstrad_cpc_layout as L  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

# The CPC's 40 x 25 characters of 8 x 8 pixels (mode 1), its firmware's colours, and its mode 0 picture (160 x 200
# pixels, twice as wide as they're tall).

BLUE, YELLOW, BLACK = (30, 58, 226), (240, 242, 104), (0, 0, 0)
BOOT = [" Amstrad 64K Microcomputer  (v1)", "", " ©1984 Amstrad Consumer Electronics plc",
        "           and Locomotive Software Ltd.", "", " BASIC 1.0", "", "Ready"]
PRESS = BOOT + ['run"', "Press PLAY then any key:"]
LOADING = PRESS + ["Loading ODYSSEY block 1"]
SCREEN_BYTES = 16384   # the CPC's screen memory: eight blocks of 2048, each one pixel row of all 25 character rows


def text_screen(lines, cursor=None):
    """A 320 x 200 mode 1 screen: lines from the top, the cursor (a solid block) at (column, row) if there is one."""
    font = ImageFont.truetype(FONTS + "lucon.ttf", 9)
    ink = Image.new("1", (320, 200), 0)
    d = ImageDraw.Draw(ink)
    d.fontmode = "1"
    for row, line in enumerate(lines):
        for col, ch in enumerate(line):
            d.text((col * 8, row * 8), ch, font=font, fill=1)
    ink = ImageChops.lighter(ink, ImageChops.offset(ink, 1, 0))   # the CPC's characters have two-pixel strokes
    if cursor is not None:
        col, row = cursor
        ImageDraw.Draw(ink).rectangle([col * 8, row * 8, col * 8 + 7, row * 8 + 7], fill=1)
    screen = Image.new("RGB", (320, 200), BLUE)
    screen.paste(Image.new("RGB", (320, 200), YELLOW), (0, 0), ink.convert("L"))
    return screen, BLUE


# The CPC's 27 colours are every mix of three levels of red, green and blue.
def cpc(r, g, b):
    return tuple((0, 128, 255)[c] for c in (r, g, b))


def small_text(img, text, y, colour):
    """A line of mode 1 characters, halved to mode 0's wide pixels, centred at row y of a 160 x 200 picture."""
    line = Image.new("1", (320, 8), 0)
    d = ImageDraw.Draw(line)
    d.fontmode = "1"
    d.text((160, 4), text, font=ImageFont.truetype(FONTS + "lucon.ttf", 9), fill=1, anchor="mm")
    line = ImageChops.lighter(line, ImageChops.offset(line, 1, 0)).resize((160, 8), Image.NEAREST)
    img.paste(Image.new("RGB", (160, 8), colour), (0, y), line.convert("L"))


def picture(t=0.0, prompt=False):
    """
    The game's title in mode 0: a sun setting behind mountains over a grid, stars, and the title. t (seconds) runs it:
    the grid's lines roll towards the viewer and the stars twinkle; prompt adds a blinking PRESS FIRE.
    """
    img = Image.new("RGB", (160, 200), cpc(0, 0, 0))
    d = ImageDraw.Draw(img)
    bands = [(0, cpc(0, 0, 0)), (40, cpc(0, 0, 1)), (70, cpc(1, 0, 1)), (92, cpc(2, 0, 1)), (108, cpc(2, 1, 0)),
             (118, cpc(2, 2, 1)), (124, None)]
    for (y0, c0), (y1, c1) in zip(bands, bands[1:]):
        d.rectangle([0, y0, 159, y1 - 1], fill=c0)
        if c1 is not None:                           # a dithered seam between bands
            for x in range(0, 160, 2):
                d.point((x + (y1 // 2) % 2, y1 - 2), fill=c1)
                d.point((x + 1 - (y1 // 2) % 2, y1 - 1), fill=c1)
    rng = random.Random(464)
    for k in range(60):
        x, yy = rng.randrange(160), rng.randrange(4, 66)
        bright = rng.random() < 0.6
        phase = rng.random()
        if t > 0 and (t * 1.7 + phase) % 1.0 < 0.18:   # each star dims for a moment now and then
            continue
        d.point((x, yy), fill=cpc(2, 2, 2) if bright else cpc(1, 2, 2))
    # The sun: bands of yellow to red, cut by widening gaps towards its foot.
    cx, cy, r = 80, 102, 34
    for yy in range(cy - r, cy + 1):
        half = int(round(2 * math.sqrt(max(0, r * r - (yy - cy) ** 2))) / 2)
        f = (yy - (cy - r)) / r
        gap = yy > cy - 14 and (yy - (cy - 14)) % 6 < 1 + (yy - (cy - 14)) // 6
        if not gap:
            c = cpc(2, 2, 1) if f < 0.35 else cpc(2, 2, 0) if f < 0.6 else cpc(2, 1, 0) if f < 0.82 else cpc(2, 0, 1)
            d.line([(cx - half, yy), (cx + half, yy)], fill=c)
    # The mountains, then the grid: its lines roll down towards the viewer, two a second.
    ridge = [(0, 112), (12, 100), (22, 106), (36, 88), (50, 104), (60, 98), (70, 110), (92, 108), (104, 92),
             (118, 104), (128, 96), (142, 108), (152, 100), (160, 106), (160, 126), (0, 126)]
    d.polygon(ridge, fill=cpc(0, 0, 1))
    d.line(ridge[:-2], fill=cpc(1, 0, 2))
    d.rectangle([0, 126, 159, 199], fill=cpc(0, 0, 0))
    roll = (t * 2.0) % 1.0
    for k in range(8):
        yy = 126 + int(round(74 * ((k + roll) / 8) ** 1.8))
        if yy < 200:
            d.line([(0, yy), (159, yy)], fill=cpc(2, 0, 2))
    d.line([(0, 126), (159, 126)], fill=cpc(2, 1, 2))
    for k in range(-10, 11):
        d.line([(80 + k * 4, 126), (80 + k * 26, 199)], fill=cpc(2, 0, 2))
    # The title, chunky: drawn at twice the width, then halved, so its pixels are mode 0's.
    title = Image.new("1", (320, 40), 0)
    td = ImageDraw.Draw(title)
    td.fontmode = "1"
    td.text((160, 20), "ODYSSEY", font=ImageFont.truetype(FONTS + "arialbi.ttf", 34), fill=1, anchor="mm")
    title = title.resize((160, 40), Image.NEAREST)
    shadow = ImageChops.offset(title, 1, 2)
    img.paste(Image.new("RGB", (160, 40), cpc(2, 0, 0)), (0, 10), shadow.convert("L"))
    outline = title.filter(ImageFilter.MaxFilter(3))
    img.paste(Image.new("RGB", (160, 40), cpc(0, 2, 2)), (0, 10), ImageChops.subtract(outline, title).convert("L"))
    img.paste(Image.new("RGB", (160, 40), cpc(2, 2, 1)), (0, 10), title.convert("L"))
    if prompt and t % 1.0 < 0.6:
        small_text(img, "PRESS FIRE", 168, cpc(2, 2, 2))
    small_text(img, "(C) 1985 ODYSSEY SOFTWARE", 190, cpc(1, 2, 2))
    return img.resize((320, 200), Image.NEAREST)


def loading(full, loaded, under=None):
    """
    The picture as it loads into the screen memory, loaded bytes of SCREEN_BYTES in: a block of 2048 holds one pixel
    row of every character row, left to right and top to bottom, so it fills like a venetian blind. Under the rows not
    loaded yet is under (black by default).
    """
    part = under.copy() if under is not None else Image.new("RGB", (320, 200), BLACK)
    for yy in range(200):
        start = (yy % 8) * 2048 + (yy // 8) * 80          # 80 bytes a pixel row: 160 mode 0 pixels, 2 to a byte
        done = max(0, min(80, loaded - start))
        if done:
            part.paste(full.crop((0, yy, done * 4, yy + 1)), (0, yy))
    return part


def glass(paper, border, size):
    """The glass at size (pixels): its lit raster the border's colour round the paper, a vignette and a sheen."""
    cw, ch = size
    gw, gh = L.GLASS
    rw, rh = L.RASTER
    image = Image.new("RGB", (cw, ch), (18, 20, 22))
    x0, y0 = round((gw - rw) / 2 / gw * cw), round((gh - rh) / 2 / gh * ch)
    pw, ph = round(rw / gw * cw), round(rh / gh * ch)
    raster = Image.new("RGB", (pw, ph), border)
    qw, qh = round(pw * L.PAPER[0]), round(ph * L.PAPER[1])
    raster.paste(paper.resize((qw, qh), Image.NEAREST), ((pw - qw) // 2, (ph - qh) // 2))
    raster = raster.filter(ImageFilter.GaussianBlur(0.6 * cw / 1024))          # a CRT's soft dots
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=pw * 0.035, fill=255)
    image.paste(raster, (x0, y0), mask.filter(ImageFilter.GaussianBlur(1.5 * cw / 1024)))
    vignette = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(vignette).rounded_rectangle([x0 + pw * 0.05, y0 + ph * 0.06, x0 + pw * 0.95, y0 + ph * 0.94],
                                               radius=pw * 0.14, fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(pw * 0.07))
    image = Image.composite(image, Image.blend(image, Image.new("RGB", (cw, ch), (0, 0, 0)), 0.35), vignette)
    sheen = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(sheen).ellipse([-cw * 0.3, -ch * 0.6, cw * 0.75, ch * 0.42], fill=24)
    sheen = sheen.filter(ImageFilter.GaussianBlur(cw * 0.08))
    return Image.composite(Image.new("RGB", (cw, ch), (255, 255, 255)), image, sheen)


def boot_glass(size):
    """The boot screen on the glass: the video's first and last frames, and the still shown when no video plays."""
    return glass(*text_screen(BOOT, (0, 8)), size)
