"""The Famicom Disk System case's printing, for memory-card's fds_case template (godot/src/Tools/FdsCaseBuilder.cs,
which puts it in the case's texture beside its colours).

Draws, each at its size in millimetres (FdsCaseBuilder's measurements):
- fds_case_band.png: the disk card's foot as the case's front shows it below the insert, 76 x 14 mm: the yellow shell,
  the moulded frame along it and NINTENDO sunk inside the frame, lit from the top left, as Evan-Amos's photograph of a
  disk card on Wikimedia Commons has them (Nintendo-Famicom-Disk-System-Floppy.jpg); the card's back shows it too;
- fds_case_label.png: the disk card's label on its back, 64 x 26 mm, the same for every game: its header (ファミリー
  コンピュータ ディスクシステム) and the side's letter, on white;
- fds_case_seal.png: the round seal on the outer box's flap, 13 mm across: the disk card mascot (a yellow card with
  eyes) and DISK CARD on silver;
- fds_case_barcode.png: the barcode sticker on the outer box's back, 34 x 15 mm: a made-up code (its digits don't check
  out) and model number;
- fds_case_index.png: the case's index card, 84 x 59.4 mm, the back slot's own picture for a game with no back scan:
  ファミリーコンピュータ ディスクカード over an empty A and B table, the lines of small print below it greys. Stored
  upside down, as ScreenScraper's scans of these cards are, since the template's back face shows its art turned.

Run it with the system Python (Pillow) when the printing changes, then generate the models:

    python tools/console-models/fds_case_print.py tools/console-models

It writes the PNGs there, which are committed: the models' generator reads them.
"""

import os
import random
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

PX_PER_MM = 8
YELLOW = rgb("#F3B700")     # the disk card's shell, as the console theme's Famicom Disk System card has it
INK = (24, 24, 26)
RED = (214, 32, 40)
PAPER = (246, 245, 240)
SMALL_PRINT = (150, 150, 152)
JP_BOLD = "YuGothB.ttc"

BAND = (76.0, 14.0)         # the disk card's width, and its foot as the case's front shows it
LABEL = (64.0, 26.0)
SEAL = 13.0
BARCODE = (34.0, 15.0)
INDEX = (84.0, 84.0 * 481 / 680)   # as wide as the case's insert, as high as ScreenScraper's scans (680 x 481) make it


def region(w_mm, h_mm, background, px_per_mm=PX_PER_MM):
    return Region((0, 0, round(w_mm * px_per_mm), round(h_mm * px_per_mm)), w_mm, h_mm, background)


def finished(reg):
    """The region at its size in pixels."""
    _, _, w, h = reg.rect
    return reg.img.convert("RGB").resize((w, h), Image.LANCZOS)


def band():
    """The disk card's foot, its bottom edge at the image's: the frame moulded round the lettering stands a little proud
    of the shell, and NINTENDO is sunk into it, so the light from the top left shades each letter's top and left walls
    and lights its bottom and right ones."""
    w, h = BAND
    reg = region(w, h, YELLOW)

    # The frame: a rim 0.8 mm wide, its top and left edges lit, its bottom and right ones in shadow.
    x0, y0, x1, y1 = 1.6, 1.4, w - 1.6, h - 1.0
    reg.rect_(x0, y0, x1, y1, None, r=1.4, outline=shade(YELLOW, -0.22), width=0.8)
    reg.rect_(x0 - 0.25, y0 - 0.25, x1 - 0.25, y1 - 0.25, None, r=1.4, outline=shade(YELLOW, 0.3), width=0.45)
    reg.rect_(x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1, None, r=1.3, outline=YELLOW, width=0.5)

    # The lettering, wide and heavy, nearly filling the frame: each letter's walls, then its floor.
    for (dx, dy), colour in (((-0.4, -0.4), shade(YELLOW, -0.5)), ((0.35, 0.35), shade(YELLOW, 0.4)),
                             ((0.0, 0.0), shade(YELLOW, -0.16))):
        reg.text("NINTENDO", "ariblk.ttf", 9.6, w / 2 + dx, (y0 + y1) / 2 + 0.2 + dy, colour)

    # The shell's bottom edge, rounded off.
    reg.rect_(0.0, h - 0.35, w, h, shade(YELLOW, -0.18))
    return finished(reg)


def label():
    """The label every game's card shows on its back (no scan streams there): white, its header on a grey band, and
    side B's letter in a red box under it. The art and title are the game's own on a real card; here the paper is
    blank, behind the case's index card and the box's barcode sticker."""
    w, h = LABEL
    reg = region(w, h, PAPER, px_per_mm=5)
    reg.rect_(0.0, 0.0, w, 5.4, (222, 222, 220))
    reg.text("ファミリーコンピュータ ディスクシステム", JP_BOLD, 2.9, w / 2, 2.7, INK)
    reg.rect_(2.0, 7.2, 9.0, 14.2, RED, r=0.8)
    reg.text("B", "arialbd.ttf", 5.4, 5.5, 10.8, (255, 255, 255))
    reg.rect_(0.0, 0.0, w, h, None, outline=(206, 206, 204), width=0.3)
    return finished(reg)


def index_card():
    """The case's index card, upright, then turned upside down as the scans are: ファミリーコンピュータ in black and
    ディスクカード in red, the A and B table, and its small print as grey lines."""
    w, h = INDEX
    reg = region(w, h, PAPER, px_per_mm=3)
    reg.text("ファミリーコンピュータ", JP_BOLD, 6.6, w / 2, 7.0, INK)
    reg.text("ディスクカード", JP_BOLD, 6.6, w / 2, 15.4, RED)
    x0, x1, y0, y1 = 4.0, w - 4.0, 23.0, 39.0
    reg.rect_(x0, y0, x1, y1, None, outline=INK, width=0.45)
    reg.line([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)], INK, 0.45)
    reg.line([(x0 + 9.0, y0), (x0 + 9.0, y1)], INK, 0.45)
    for row, letter in ((0, "A"), (1, "B")):
        reg.text(letter, "arialbd.ttf", 6.0, x0 + 4.5, y0 + 4.2 + row * 8.0, INK)
    for line_y, reach in ((44.0, 0.92), (48.5, 0.84), (53.0, 0.6)):
        reg.line([(5.0, line_y), (5.0 + (w - 10.0) * reach, line_y)], SMALL_PRINT, 1.6)
    return finished(reg).rotate(180)


def seal():
    """The seal: silver, a thin grey rim, the mascot (a yellow disk card with round eyes and two feet) over DISK CARD."""
    s = SEAL
    reg = region(s, s, (232, 234, 237))
    reg.circle(s / 2, s / 2, s / 2 - 0.15, (226, 229, 233), outline=(150, 154, 160), width=0.3)
    reg.circle(s / 2, s / 2, s / 2 - 1.0, None, outline=(196, 200, 206), width=0.2)
    cx, top = s / 2, 2.6
    reg.rect_(cx - 2.2, top + 4.3, cx - 1.0, top + 5.6, YELLOW, r=0.4)              # the feet
    reg.rect_(cx + 1.0, top + 4.3, cx + 2.2, top + 5.6, YELLOW, r=0.4)
    reg.rect_(cx - 2.9, top, cx + 2.9, top + 5.0, YELLOW, r=0.9, outline=shade(YELLOW, -0.45), width=0.18)
    for ex in (cx - 1.15, cx + 1.15):                                               # the eyes
        reg.circle(ex, top + 1.9, 0.95, (255, 255, 255), outline=INK, width=0.15)
        reg.circle(ex + 0.15, top + 2.05, 0.42, INK)
    reg.text("DISK CARD", "ariblk.ttf", 1.55, s / 2, top + 7.3, INK)
    return finished(reg)


def barcode():
    """The sticker: white, a made-up model number and lot over the bars, the digits under them."""
    w, h = BARCODE
    reg = region(w, h, (250, 250, 246))
    reg.text("FMC-ODY", "arialbd.ttf", 1.9, 2.0, 2.0, INK, anchor="lm")
    reg.text("L29V 0101", "arialbd.ttf", 1.6, w - 2.0, 2.0, (70, 70, 74), anchor="rm")
    rnd = random.Random(7)
    x = 3.0
    while x < w - 3.0:
        bar = rnd.choice((0.25, 0.25, 0.5, 0.75))
        reg.rect_(x, 3.6, x + bar, 11.0, INK)
        x += bar + rnd.choice((0.25, 0.5))
    digits = "T4 " + "".join(str(rnd.randrange(10)) for _ in range(6)) + " " + "".join(str(rnd.randrange(10)) for _ in range(6))
    reg.text(digits, "OCRAEXT.TTF", 2.3, w / 2, 12.9, INK)
    return finished(reg)


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, image in (("fds_case_band.png", band()), ("fds_case_label.png", label()), ("fds_case_seal.png", seal()),
                        ("fds_case_barcode.png", barcode()), ("fds_case_index.png", index_card())):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
