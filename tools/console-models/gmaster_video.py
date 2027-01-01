"""The console theme's Game Master card's video (godot/themes/console/videos/gmaster.mp4): its LCD and the clear glass round its dots, through
the card's focused clip, which the launcher plays on the card's `video` material, starting it again each time the clip loops (A6 Card videos).

It follows the clip (gmaster.py) frame for frame, by gmaster_layout.py's timing: off while the cartridge goes in; then the title of a made-up
game, Gravel Kings (tools/made-up-games), slides in from the right, as Bubble Boy's does on an owner's video (the console shows nothing of its
own first); PRESS START, until START; its rally car driven in step with the model's D-pad, A (the throttle) and B (the brake); then off again,
which is also the first frame.

The LCD is 64 x 64 dots, each on or off, six of the video's pixels each with a hairline between them, slow to change, and each column a little
darker for what stands in it, as the real one is known for. Run from the repo root (Pillow, numpy and scipy; ffmpeg on the PATH):

    python tools/console-models/gmaster_video.py godot/themes/console/videos/gmaster.mp4
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gmaster_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from gmaster_print import pane  # noqa: E402

N = L.LCD
SLOW = 0.55                                     # how much of the last frame the LCD keeps
STREAK = 0.34                                   # how dark a column full of ink makes its own ground
SPEED, TOP, BRAKED = 1.0, 1.9, 0.5              # how many dots the road scrolls a frame: cruising, with A, with B
ROAD = 16.0                                     # half its width

# Its letters, 5 x 7, and the small ones, 3 x 5: rows from the top, a dot for each 1.
BIG = dict(G="01110 10001 10000 10111 10001 10001 01110", R="11110 10001 10001 11110 10100 10010 10001", A="01110 10001 10001 11111 10001 10001 10001", V="10001 10001 10001 10001 01010 01010 00100",
           E="11111 10000 10000 11110 10000 10000 11111", L="10000 10000 10000 10000 10000 10000 11111", K="10001 10010 10100 11000 10100 10010 10001", I="111 010 010 010 010 010 111",
           N="10001 11001 10101 10101 10011 10001 10001", S="01111 10000 10000 01110 00001 00001 11110")
SMALL = dict(P="110 101 110 100 100", R="110 101 110 101 101", E="111 100 110 100 111", S="011 100 010 001 110", T="111 010 010 010 010", A="010 101 111 101 101", K="101 101 110 101 101", M="101 111 111 101 101")
SMALL.update({str(k): rows for k, rows in enumerate(("111 101 101 101 111", "010 110 010 010 111", "111 001 111 100 111", "111 001 011 001 111", "101 101 111 001 001", "111 100 111 001 111",
                                                     "111 100 111 101 111", "111 001 010 010 010", "111 101 111 101 111", "111 101 111 001 111"))})


def letters(d, words, x, y, table, size=1, gap=1):
    """Words in one of the tables, their top left at (x, y): each of its dots size dots high, its strokes as thick; returns where they end."""
    for ch in words:
        if ch == " ":
            x += 3
            continue
        rows = table[ch].split()
        for r, row in enumerate(rows):
            for c, dot in enumerate(row):
                if dot == "1":
                    d.rectangle([x + c, y + r * size, x + c + size - 1, y + r * size + size - 1], fill=1)
        x += len(rows[0]) + size - 1 + gap
    return x


def wide(words, table, gap=1):
    return sum(3 if ch == " " else len(table[ch].split()[0]) + gap for ch in words) - gap


def eased(f, f0, f1):
    t = min(1.0, max(0.0, (f - f0) / (f1 - f0)))
    return t * t * (3 - 2 * t)


# ---- The title -------------------------------------------------------------------------------------------------------------------

def title(d, f):
    """GRAVEL over KINGS between two bands of its road, sliding in from the right a column at a time; then PRESS START."""
    slide = round(N * max(0.0, 1 - (f - L.TITLE) / 28.0))
    for y in (2, 41):
        d.rectangle([slide, y, N, y + 3], fill=1)
        for k in range(8):                                                        # its kerb
            d.rectangle([slide + 8 * k + 2, y + 1, slide + 8 * k + 5, y + 2], fill=0)
    letters(d, "GRAVEL", slide + (N - wide("GRAVEL", BIG, 3)) // 2, 8, BIG, 2, gap=2)
    letters(d, "KINGS", slide + (N - wide("KINGS", BIG, 3)) // 2, 25, BIG, 2, gap=2)
    if f >= L.PROMPT and ((f - L.PROMPT) % 12 < 8 or f >= L.START):
        letters(d, "PRESS START", (N - wide("PRESS START", SMALL)) // 2, 53, SMALL)


# ---- The stage: a rally car seen from above ------------------------------------------------------------------------------------

def held(f, presses, length=14):
    return max(eased(f, f0 - 2, f0 + 3) * (1 - eased(f, f0 + length, f0 + length + 8)) for f0 in presses)


def _travel():
    """How far the road has come by each frame."""
    total, out = 0.0, []
    for f in range(L.LENGTH):
        out.append(total)
        pull, brake = held(f, L.SHOTS["a"], 18), held(f, L.SHOTS["b"], 8)
        total += (SPEED + (TOP - SPEED) * pull) * (1 - brake) + BRAKED * brake if f >= L.START else 0.0
    return out


TRAVEL = _travel()


def car_x(f):
    """Where the car is across the screen, by the D-pad's presses."""
    return 32.0 + sum(way * 7.0 * eased(f, f0, f0 + 12) for f0, way in L.STEPS)


def _bends():
    """The road's middle at each dot of its length: the car's own way, a car's height up the screen, smoothed."""
    far = [(TRAVEL[f] + 15.0, car_x(f + 3) if f + 3 < L.LENGTH else car_x(f)) for f in range(L.START, L.CUT + 1)]
    at = np.arange(0.0, TRAVEL[-1] + 2.0 * N)
    line = np.interp(at, [p for p, _ in far], [x for _, x in far])
    kernel = np.hanning(19)
    return np.convolve(np.pad(line, 9, mode="edge"), kernel / kernel.sum(), mode="valid")


BENDS = _bends()
RIVALS = ((70.0, 10.0, 0.45), (150.0, -10.0, 0.5), (215.0, 10.0, 0.4))                # other cars: how far up the road, how far off its middle, how fast they go


def car(d, x, y, ink=1):
    """A rally car from above, its nose up: 9 x 13 dots."""
    x, y = round(x), round(y)
    d.rectangle([x - 3, y - 6, x + 3, y + 6], fill=ink)
    for a, b in ((-4, -4), (4, -4), (-4, 3), (4, 3)):                              # its wheels
        d.rectangle([x + a, y + b, x + a, y + b + 2], fill=ink)
    d.rectangle([x - 2, y - 2, x + 2, y - 1], fill=0)                             # its windscreen, its back window, its bonnet's stripe
    d.rectangle([x - 2, y + 3, x + 2, y + 3], fill=0)
    d.rectangle([x, y - 5, x, y - 4], fill=0)


def tree(d, x, y):
    for r, w in enumerate((0, 1, 2, 1, 2, 3)):
        d.rectangle([x - w, y + r, x + w, y + r], fill=1)
    d.rectangle([x, y + 6, x, y + 7], fill=1)


def stage(d, f):
    gone = TRAVEL[f]
    for y in range(N):                                                            # its two edges, in broken kerbs, and gravel on it
        s = gone + N - 1 - y
        mid = BENDS[min(len(BENDS) - 1, int(s))]
        if int(s) % 8 < 5:
            for way in (-1, 1):
                x = round(mid + way * ROAD)
                d.rectangle([x - (way < 0), y, x + (way > 0), y], fill=1)
        if int(s) % 5 == 0:
            d.point((round(mid + 11 * math.sin(int(s) * 2.3)), y), fill=1)
    for k in range(int(gone // 19), int((gone + N) // 19) + 2):                    # trees beside it
        s = 19 * k + 7
        x = BENDS[min(len(BENDS) - 1, s)] + (-1 if k % 2 else 1) * (ROAD + 7 + 3 * (k % 3))
        tree(d, round(x), round(N - 1 - (s - gone)))
    for start, off, pace in RIVALS:
        s = start + pace * (f - L.START)
        y = N - 1 - (s - gone)
        if -8 < y < N + 8:
            car(d, BENDS[min(len(BENDS) - 1, max(0, int(s)))] + off, y)
    car(d, car_x(f), N - 16)
    if held(f, L.SHOTS["a"], 18) > 0.3:                                           # gravel thrown up behind it
        for k in range(4):
            d.point((round(car_x(f)) + (-4, 3, -3, 4)[k] + (f // 2 + k) % 3 - 1, N - 8 + (f // 2 * 2 + 2 * k) % 6), fill=1)
    d.rectangle([0, 0, N, 7], fill=0)                                             # the score's bar
    d.line([(0, 8), (N, 8)], fill=1)
    for k, ch in enumerate(f"{int(gone) * 10:05d}"):
        letters(d, ch, 2 + 4 * k, 2, SMALL)
    left = max(0, 60 - (f - L.START) // 15)
    letters(d, "T", 48, 2, SMALL)
    letters(d, f"{left:02d}", 54, 2, SMALL)


def drawn(f):
    """How dark each dot is at a frame, or None while it's off."""
    if not L.ON <= f < L.OFF:
        return None
    img = Image.new("L", (N, N), 0)
    if f >= L.TITLE:
        (title if f < L.START + 4 else stage)(ImageDraw.Draw(img), f)
    ink = np.asarray(img).astype(np.float32)
    return ink + (1 - ink) * STREAK * ink.mean(0, keepdims=True)


def frames():
    lcd, on = np.zeros((N, N), np.float32), 0.0
    for f in range(L.LENGTH):
        now = drawn(f)
        if f:
            lcd = lcd * SLOW + (0.0 if now is None else now) * (1 - SLOW)
            on = on * SLOW + (now is not None) * (1 - SLOW)
        yield pane(lcd, on)


if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO, L.FPS, frames(), "Game Master")
