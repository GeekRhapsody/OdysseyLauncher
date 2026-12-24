"""The console theme's Pokémon mini card's video (godot/themes/console/videos/pokemini.mp4): its LCD through the card's
focused clip, which the launcher plays on the model's `video` material, starting it again each time the clip loops (A6
Card videos).

It follows the clip (pokemini.py) frame for frame, by the timing in pokemini_layout.py: the LCD is off while the cartridge
goes in; POWER, and the title of a made-up game, Odyssey, comes up; A, and the ship flies among rocks, moved as the D-pad
is pressed and firing with A; the rocks crowd in, SHAKE!, and as the console is shaken they all burst; C, and the ship
jumps away; POWER, and it's off again, as in the first frame, so the loop is seamless.

The picture is the real LCD's: 96 x 64 pixels, black or nothing, on its grey-green with no light behind it, each pixel
SCALE video pixels with a gap round it, and a little of the last frame staying, as it was slow. The title's picture is
paintings.py's `pokemini_title`. Encoded by card_video.py. Run from the repo root (ffmpeg on the PATH):

    python tools/console-models/pokemini_video.py godot/themes/console/videos/pokemini.mp4
"""

import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pokemini_layout as L  # noqa: E402
import pokemini_print as P  # noqa: E402
from card_video import encode  # noqa: E402

WIDE, TALL = L.LCD_PX
GHOST = 0.42                          # how much of the last frame stays
GAP = 0.6                             # how dark the gap round a dark pixel is: any lighter, it shimmers at grid size
GLYPHS = {   # 5 high
    "0": "111 101 101 101 111", "1": "010 110 010 010 111", "2": "111 001 111 100 111", "3": "111 001 011 001 111",
    "4": "101 101 111 001 001", "5": "111 100 111 001 111", "6": "111 100 111 101 111", "7": "111 001 010 010 010",
    "8": "111 101 111 101 111", "9": "111 101 111 001 111", " ": "00 00 00 00 00", "!": "1 1 1 0 1", "+": "000 010 111 010 000",
    "A": "010 101 111 101 101", "C": "111 100 100 100 111", "D": "110 101 101 101 110", "E": "111 100 110 100 111",
    "H": "101 101 111 101 101", "K": "101 101 110 101 101", "O": "111 101 101 101 111", "P": "111 101 111 100 100",
    "R": "110 101 110 101 101", "S": "111 100 111 001 111", "U": "101 101 101 101 111", "W": "10001 10001 10101 11011 10001",
    "Y": "101 101 010 010 010",
}
SHIP = ["0011100000000000", "0001111000000000", "1100111111111000", "0111110000110110", "1110100000100011",
        "0111110000110110", "1100111111111000", "0001111000000000", "0011100000000000"]
ROCKS = [["00111100", "01100110", "11000011", "10010001", "10000101", "11000011", "01100110", "00111100"],
         ["011110", "110011", "100101", "101001", "110011", "011110"]]
SHOT, ROCK = 5.0, 1.15                # pixels a frame
NOSE, MIDDLE = 26, 36                 # the ship's nose across, and its height when nothing's pressed
FLIGHT = 9                            # frames a shot flies before it hits


# ---- Drawing on the LCD -------------------------------------------------------------------------------------------------

def blit(lcd, rows, x, y, solid=False):
    """A sprite of "1" pixels; solid: what's behind its outline is cleared."""
    x, y = round(x), round(y)
    for j, row in enumerate(rows):
        first, last = row.find("1"), row.rfind("1")
        for i, bit in enumerate(row):
            if 0 <= x + i < WIDE and 0 <= y + j < TALL and (bit == "1" or (solid and first < i < last)):
                lcd[y + j, x + i] = bit == "1"


def width(s, scale=1):
    return sum(len(GLYPHS[c].split()[0]) + 1 for c in s) * scale - scale


def words(lcd, s, y, x=None, scale=1):
    x = (WIDE - width(s, scale)) // 2 if x is None else x
    for c in s:
        rows = GLYPHS[c].split()
        big = [("".join(b * scale for b in row)) for row in rows for _ in range(scale)]
        blit(lcd, big, x, y)
        x += (len(rows[0]) + 1) * scale


def plate(lcd, s, y):
    """Words in a cleared box with an outline, over the game."""
    w = width(s, 2) + 8
    x = (WIDE - w) // 2
    lcd[y:y + 18, x:x + w] = False
    lcd[[y, y + 17], x:x + w] = True
    lcd[y:y + 18, [x, x + w - 1]] = True
    words(lcd, s, y + 4, scale=2)


# ---- The game -----------------------------------------------------------------------------------------------------------

def title_picture():
    img = Image.open(os.path.join(P.PAINTINGS, "pokemini_title.png")).convert("L").resize((WIDE, TALL), Image.BOX)
    return np.asarray(img) < 128


def title(f, picture):
    """The picture slides up, the name drops in over it, PUSH A blinks."""
    lcd = np.zeros((TALL, WIDE), dtype=bool)
    rise = round(TALL * max(0.0, 1 - (f - L.BOOT) / 12) ** 2)
    lcd[rise:] = picture[:TALL - rise]
    drop = round(-16 + 20 * min(1.0, max(0.0, (f - L.BOOT - 8) / 7)))
    lcd[:16] = False
    words(lcd, "ODYSSEY", drop, scale=2)
    if f > L.BOOT + 18 and ((f - L.BOOT) // 6) % 2:
        words(lcd, "PUSH A", 56, x=60)
    return lcd


def stars(lcd, f, speed):
    """Three layers of stars, the near ones faster; at speed they stretch into streaks."""
    for k in range(20):
        layer = k % 3 + 1
        x = (k * 37 - (f - L.GAME) * 0.45 * layer - speed * layer * 9) % (WIDE + 12)
        y = 11 + (k * 23) % 52
        reach = round(x) + 1 + round(min(1.0, speed) * 14 * layer / 2)
        lcd[y, max(0, round(x)):min(WIDE, reach)] = True


def targets():
    """One rock for each shot, set off so that they meet: (frame hit, its height, which rock)."""
    return [(shot + FLIGHT, MIDDLE + L.ship_y(shot), k % 2) for k, shot in enumerate(L.FIRE)]


def swarm():
    """The crowd that comes in before the console is shaken: (x at the blast, height, which rock)."""
    return [(44 + (k * 19) % 50, 13 + (k * 29) % 44, k % 2) for k in range(13)]


def burst(lcd, x, y, t, reach=9):
    """A rock's pieces flying apart, t from 0 to 1."""
    for k in range(10):
        a = k * 2 * math.pi / 10 + 0.3
        px, py = round(x + reach * t * math.cos(a)), round(y + reach * t * math.sin(a))
        if 0 <= px < WIDE - 1 and 10 <= py < TALL - 1:
            lcd[py:py + (2 if t < 0.5 else 1), px:px + (2 if t < 0.5 else 1)] = True


def rock(lcd, which, x, y):
    rows = ROCKS[which]
    blit(lcd, rows, x - len(rows[0]) / 2, y - len(rows) / 2, solid=True)


def rocks_and_shots(lcd, f):
    where = NOSE + SHOT * FLIGHT
    for hit, y, which in targets():
        if f < hit:
            rock(lcd, which, where + 4 + ROCK * (hit - f), y)
        elif f < hit + 9:
            burst(lcd, where + 4, y, (f - hit) / 9)
        fired = hit - FLIGHT
        if fired <= f < hit:
            x = round(NOSE + SHOT * (f - fired))
            lcd[round(y), x:x + 5] = True
    for x, y, which in swarm():
        if f < L.BLAST:
            rock(lcd, which, x + 1.6 * (L.BLAST - f), y)
        elif f < L.BLAST + 16:
            burst(lcd, x, y, (f - L.BLAST) / 16, 14)


def score(f):
    points = 20 * sum(f >= hit for hit, _, _ in targets())
    return points + (600 if f >= L.BLAST else 0)


def game(f):
    lcd = np.zeros((TALL, WIDE), dtype=bool)
    warp = max(0.0, (f - L.WARP[0]) / 14)
    stars(lcd, f, warp ** 2)
    rocks_and_shots(lcd, f)
    x = NOSE - 16 + (WIDE * max(0.0, warp - 0.75) ** 2 * 3 if warp > 0.75 else -4 * math.sin(math.pi * min(1.0, warp / 0.75)))
    blit(lcd, SHIP, x, MIDDLE + L.ship_y(f) - 4, solid=True)
    if f % 4 < 2 and x > 0:
        lcd[round(MIDDLE + L.ship_y(f)), max(0, round(x) - 3):round(x)] = True
    lcd[:9] = False
    lcd[8] = True
    words(lcd, f"{score(f):04d}", 1, x=WIDE - 17)
    words(lcd, "ODYSSEY", 1, x=2)
    if L.SHAKE[0] - 14 <= f < L.BLAST and (f // 4) % 2:
        plate(lcd, "SHAKE!", 26)
    if L.BLAST <= f < L.BLAST + 8 and (f // 2) % 2 == 0:
        lcd = ~lcd
    if L.RUMBLE <= f < L.WARP[0] and (f // 4) % 2:
        words(lcd, "PUSH C", 54)
    return lcd


# ---- The video ----------------------------------------------------------------------------------------------------------

def pixels(f, picture):
    """What the LCD shows at frame f, or None while it's off."""
    if f < L.BOOT or f >= L.POWER_OFF:
        return None
    if f < L.GAME:
        lcd = title(f, picture)
        return ~lcd if L.START <= f < L.START + 3 else lcd
    return game(f)


def frame(ink):
    """The window with the LCD's pixels, ink how dark each is from 0 to 1."""
    w, h = L.VIDEO
    s = L.SCALE
    paper, dark = np.array(P.C["lcd"], dtype=float), np.array(P.C["ink"], dtype=float)
    cell = np.full((s, s), GAP)
    cell[:s - 1, :s - 1] = 1.0
    cover = np.zeros((h, w))
    top, left = (h - TALL * s) // 2, (w - WIDE * s) // 2
    faint = 0.035                                          # the pixels show a little even when they're off
    cover[top:top + TALL * s, left:left + WIDE * s] = np.kron(np.maximum(ink * 0.92, faint), cell)
    image = paper + (dark - paper) * cover[..., None]
    return P.window(Image.fromarray(image.round().astype("uint8")))


def frames():
    picture = title_picture()
    ink = np.zeros((TALL, WIDE))
    for f in range(L.LENGTH):
        shown = pixels(f, picture)
        ink = ink * GHOST + (0.0 if shown is None else shown * (1 - GHOST))
        yield frame(ink) if shown is not None or ink.max() > 0.02 else P.window()


if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO, L.FPS, frames(), "Pokémon mini")
