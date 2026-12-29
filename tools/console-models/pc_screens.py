"""The IBM PC card's screen through its `focused` clip, frame for frame (pc_layout.py has the clip's timing). The Monochrome Display
shows only text, 80 x 25 characters in two brightnesses of green, so the made-up game Blackwater Manor (tools/made-up-games) is drawn
as the games of its day were on it: from code page 437's characters, in Windows' Terminal font (raster_fonts.py). pc_print.py takes
the first frame for the glass's still, pc_video.py all of them. System Python (Pillow, numpy).
"""

import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_layout as L  # noqa: E402
import raster_fonts as R  # noqa: E402

COLS, ROWS = L.TEXT
CW, CH = L.CELL
GLASS = np.array((9, 16, 12), np.float32)
GREEN, BRIGHT = np.array((48, 208, 88), np.float32), np.array((120, 255, 142), np.float32)
AREA = (592, 404)                                        # the characters' part of the glass
STEP = 3                                                 # a held key's repeat, in frames

FILES = (("MANOR", "EXE", 48640), ("CELLAR", "MAP", 6144), ("HALL", "MAP", 5120), ("KITCHEN", "MAP", 4608), ("LIBRARY", "MAP", 7168),
         ("STUDY", "MAP", 5632), ("NURSERY", "MAP", 3072), ("ATTIC", "MAP", 4096), ("GARDEN", "MAP", 6656), ("CHAPEL", "MAP", 3584),
         ("LAKE", "MAP", 4608), ("TORCH", "DAT", 1024), ("MATCHES", "DAT", 512), ("DIARY", "TXT", 9216), ("SISTER", "TXT", 2560),
         ("SAVED", "DAT", 2048))
LISTING = ["", " Volume in drive A is MANOR", " Directory of  A:\\", ""]
LISTING += [f"{name:<8} {kind}  {size:>7}   1-01-80  12:00a" for name, kind, size in FILES]
LISTING += [f"{len(FILES):>9} File(s)    {160256 - sum(size for *_, size in FILES)} bytes free", ""]

# The manor: solid walls (from column, to, from row, to), the doors in them, and what's in the rooms.
WALLS = ((8, 72, 3, 3), (8, 72, 21, 21), (8, 9, 3, 21), (71, 72, 3, 21), (26, 27, 3, 21), (49, 50, 3, 21), (8, 72, 11, 11), (26, 50, 17, 17),
         (49, 72, 17, 17))
DOORS = ((26, 27, 19, 19), (31, 33, 17, 17), (43, 45, 17, 17), (49, 50, 19, 19), (57, 59, 17, 17), (16, 18, 11, 11), (37, 39, 11, 11),
         (60, 62, 11, 11), (26, 27, 7, 7), (49, 50, 6, 6))
THINGS = ((11, 5, "≡≡≡≡≡≡≡"), (11, 9, "≡≡≡≡≡≡≡"), (34, 6, "╔═══════╗"), (34, 7, "║       ║"), (34, 8, "╚═══════╝"), (55, 5, "♣ ♣ ♣ ♣ ♣"), (55, 8, "♣ ♣ ♣ ♣ ♣"),
          (11, 14, "┌────┐"), (11, 15, "└────┘"), (35, 14, "≈≈≈"), (64, 14, "┬──┬"), (65, 19, "♦"))
KEY_AT = (44, 19)
BEGIN = (20, 19)


class Screen:
    """80 x 25 characters, each normal or bright."""

    def __init__(self):
        self.text = [[" "] * COLS for _ in range(ROWS)]
        self.bright = np.zeros((ROWS, COLS), bool)

    def put(self, col, row, words, bright=False):
        for k, ch in enumerate(words):
            if 0 <= col + k < COLS and 0 <= row < ROWS:
                self.text[row][col + k] = ch
                self.bright[row, col + k] = bright

    def key(self):
        return tuple("".join(row) for row in self.text), self.bright.tobytes()

    def draw(self):
        font = R.terminal(CW, CH)
        ink = Image.new("RGB", (COLS * CW, ROWS * CH))
        for row, line in enumerate(self.text):
            font.draw(ink, 0, row * CH, "".join(line), (255, 255, 255))
        lit = np.asarray(ink)[..., :1].astype(np.float32) / 255
        colours = np.where(np.kron(self.bright, np.ones((CH, CW)))[..., None] > 0, BRIGHT, GREEN)
        return np.uint8(lit * colours)


def cursor(screen, col, row, f):
    if f % 16 < 8:
        screen.put(col, row, "_", True)


def prompt(typed, f, blink=True):
    """DOS's prompt at the top of a clear screen, with what's been typed."""
    screen = Screen()
    screen.put(0, 0, "A>" + typed)
    if blink:
        cursor(screen, 2 + len(typed), 0, f)
    return screen


def listing(lines, f, typed="", blink=True):
    """The directory under its command, down to a line, and the next prompt when it's all there."""
    screen = prompt("dir", f, False)
    for k, line in enumerate(LISTING[:lines]):
        screen.put(0, 1 + k, line)
    if lines >= len(LISTING):
        row = 1 + len(LISTING)
        screen.put(0, row, "A>" + typed)
        if blink:
            cursor(screen, 2 + len(typed), row, f)
    return screen


def typed_by(keys, f):
    return "".join(name for name, at in keys if len(name) == 1 and f >= at)


def blocks(screen, words, row, wide, tall, bright):
    """Words in blocks, a font's pixel wide columns by tall half rows."""
    font = R.terminal(8, 8)
    ink = Image.new("RGB", (font.width(words), 8))
    font.draw(ink, 0, 0, words, (255, 255, 255))
    dots = np.asarray(ink)[..., 0] > 0
    dots = np.delete(dots, np.arange(7, dots.shape[1], 8), axis=1)
    dots = np.repeat(np.repeat(dots, wide, axis=1), tall, axis=0)
    col = (COLS - dots.shape[1]) // 2
    for r in range(dots.shape[0] // 2):
        for c in range(dots.shape[1]):
            up, down = dots[2 * r, c], dots[2 * r + 1, c]
            if up or down:
                screen.put(col + c, row + r, "█" if up and down else "▀" if up else "▄", bright)


def title(f):
    screen = Screen()
    screen.put(0, 0, "╔" + "═" * 78 + "╗")
    screen.put(0, 24, "╚" + "═" * 78 + "╝")
    for row in range(1, 24):
        screen.put(0, row, "║")
        screen.put(79, row, "║")
    blocks(screen, "BLACKWATER", 4, 1, 1, False)
    blocks(screen, "MANOR", 10, 2, 2, True)
    if (f - L.TITLE) % 16 < 11:
        words = "Press SPACE to go in"
        screen.put((COLS - len(words)) // 2, 21, words, True)
    return screen


def walker(f):
    """Where the player is, and how many steps have been taken: a step is two columns or one row."""
    col, row = BEGIN
    steps = 0
    for way, a, b in L.WALK:
        n = max(0, (min(f, b) - a) // STEP + 1) if f >= a else 0
        steps += n
        col += {"right": 2 * n, "left": -2 * n}.get(way, 0)
        row += {"down": n, "up": -n}.get(way, 0)
    return col, row, steps


def manor(f):
    """The game: the manor from above, its walls solid, the floor lit round the player's torch."""
    screen = Screen()
    col, row, steps = walker(f)
    found = f >= 193
    walls = np.zeros((ROWS, COLS), bool)
    for c0, c1, r0, r1 in WALLS:
        walls[r0:r1 + 1, c0:c1 + 1] = True
    for c0, c1, r0, r1 in DOORS:
        walls[r0:r1 + 1, c0:c1 + 1] = False
    if not found:
        screen.put(49, 19, "▒▒")
    for r in range(3, 22):
        for c in range(8, 73):
            near = ((c - col) / 9.5) ** 2 + ((r - row) / 4.0) ** 2 < 1.0
            if walls[r, c]:
                screen.put(c, r, "█", near)
            elif near:
                screen.put(c, r, "░")
    for c, r, words in THINGS:
        screen.put(c, r, words)
    if not found:
        screen.put(*KEY_AT, "♀", True)
    drift = (f - L.START) // 9
    screen.put(66 - abs(drift % 12 - 6), 5 + drift % 4, "Ω", True)
    screen.put(col - 1, row, " ☻ ", True)
    screen.put(8, 1, "BLACKWATER MANOR", True)
    screen.put(50, 1, f"Keys {int(found)}   Steps {steps:>3}")
    words = "A rusty key. The east door will open now." if found and f < 226 else "Something moves upstairs." if f >= 226 else "It is dark. Your torch is lit."
    screen.put(8, 23, words)
    return screen


def picture(f):
    """The characters on the screen at a frame."""
    enter, again = L.TYPED[-1][1], L.AGAIN[-1][1]
    if f < enter + 8:
        return listing(len(LISTING), f, typed_by(L.TYPED, f), f < enter)
    if f < L.TITLE:
        return Screen()
    if f < L.START:
        return title(f)
    if f < L.OVER:
        return manor(f)
    if f < L.LISTED:
        return prompt(typed_by(L.AGAIN, f), f, f < again)
    return listing(2 * (f - L.LISTED) + 1, f + 16 - L.LENGTH % 16)          # the cursor's blink meets the first frame's


@lru_cache(8)
def glass(key):
    """The glass showing some characters: their light, its glow, and the dark tube round them."""
    screen = Screen()
    screen.text = [list(row) for row in key[0]]
    screen.bright = np.frombuffer(key[1], bool).reshape(ROWS, COLS)
    light = Image.fromarray(screen.draw()).resize((COLS * CW * 2, ROWS * CH * 3), Image.NEAREST).resize(AREA, Image.LANCZOS)
    w, h = L.SCREEN_PX
    img = Image.new("RGB", (w, h))
    img.paste(light, ((w - AREA[0]) // 2, (h - AREA[1]) // 2))
    a = np.asarray(img, np.float32)
    glow = np.asarray(img.filter(ImageFilter.GaussianBlur(5)), np.float32)
    return Image.fromarray(np.uint8(np.clip(GLASS + a + 0.35 * glow * (1 - a / 255), 0, 255)))


def frame(f):
    return glass(picture(f).key())
