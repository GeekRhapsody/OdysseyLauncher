"""The console theme's Watara Supervision card's video (godot/themes/console/videos/supervision.mp4): its LCD, and under it the battery light's
colour, through the card's focused clip, which the launcher plays on the card's `video` material, starting it again each time the clip loops (A6
Card videos).

It follows the clip (supervision.py) frame for frame, by supervision_layout.py's timing: off while the cartridge goes in; the start-up, where
SUPER and VISION slide up from below to the middle, as an owner's video and the Audiovisual Identity Database's description show it, its letters
drawn here after theirs; the title of a made-up game, Odyssey, until START; its ship flown and fired in step with the model's +pad, A and B;
then off again, which is also the first frame.

The LCD is 160 x 160 in four shades (supervision_layout.SHADES, after a running one), three of the video's pixels each, and as slow to change as
the real one is known for. Every line is three LCD pixels thick or nearly, so that none breaks up in the grid. Run from the repo root (Pillow,
numpy; ffmpeg on the PATH):

    python tools/console-models/supervision_video.py godot/themes/console/videos/supervision.mp4
"""

import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import supervision_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from supervision_print import screen  # noqa: E402

W = 160
SLOW = 0.45                                     # how much of the last frame the LCD keeps
SHADES = np.array([rgb(c) for c in L.SHADES], np.float32)
OFF = np.array(rgb(L.LCD_OFF), np.float32)
LIGHT, PALE, MID, DARK = range(4)

# The start-up's letters: each a polyline on a 3 x 4 grid of strokes, drawn three pixels thick.
STROKES = dict(S=[(3, 0), (0, 0), (0, 2), (3, 2), (3, 4), (0, 4)], U=[(0, 0), (0, 4), (3, 4), (3, 0)], P=[(0, 4), (0, 0), (3, 0), (3, 2), (0, 2)],
               E=[(3, 0), (0, 0), (0, 2), (3, 2), (0, 2), (0, 4), (3, 4)], R=[(0, 4), (0, 0), (3, 0), (3, 2), (0, 2), (3, 2), (3, 4)], V=[(0, 0), (0, 3), (1.5, 4), (3, 3), (3, 0)],
               I=[(0, 0), (0, 4)], O=[(0, 0), (0, 4), (3, 4), (3, 0), (0, 0)], N=[(0, 4), (0, 0), (3, 4), (3, 0)], D=[(0, 0), (0, 4), (2.2, 4), (3, 3), (3, 1), (2.2, 0), (0, 0)],
               Y=[(0, 0), (0, 2), (3, 2), (3, 0), (3, 4), (0, 4)], T=[(0, 0), (3, 0), (1.5, 0), (1.5, 4)], H=[(0, 0), (0, 4), (0, 2), (3, 2), (3, 0), (3, 4)],
               A=[(0, 4), (0, 0), (3, 0), (3, 4), (3, 2), (0, 2)], C=[(3, 0), (0, 0), (0, 4), (3, 4)])
DIGITS = ("111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001", "111100111001111", "111100111101111", "111001001001001",
          "111101111101111", "111101111001111")


def text(d, words, x, y, wide, high, thick, ink, gap=3):
    """Words in the stroked letters, their top left at (x, y); returns where they end."""
    for ch in words:
        if ch == " ":
            x += wide // 2 + gap
            continue
        points = [(x + round(a / 3 * (wide - thick)), y + round(b / 4 * (high - thick))) for a, b in STROKES[ch]]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            for k in range(max(abs(x1 - x0), abs(y1 - y0)) + 1):
                t = k / max(1, abs(x1 - x0), abs(y1 - y0))
                px, py = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)
                d.rectangle([px, py, px + thick - 1, py + thick - 1], fill=ink)
        x += (thick if ch == "I" else wide) + gap
    return x


def width(words, wide, thick, gap=3):
    return sum(wide // 2 + gap if ch == " " else (thick if ch == "I" else wide) + gap for ch in words) - gap


def number(d, value, places, x, y, ink):
    """A number in 3 x 5 digits, three pixels a dot."""
    for k, ch in enumerate(str(value).zfill(places)):
        for i, dot in enumerate(DIGITS[int(ch)]):
            if dot == "1":
                px, py = x + k * 12 + i % 3 * 3, y + i // 3 * 3
                d.rectangle([px, py, px + 2, py + 2], fill=ink)


def ship(d, x, y, flame):
    """The ship, its nose at the right, its middle at (x, y)."""
    x, y = round(x), round(y)
    d.polygon([(x - 13, y - 11), (x - 6, y - 11), (x + 3, y - 3), (x + 15, y), (x + 3, y + 3), (x - 6, y + 11), (x - 13, y + 11), (x - 8, y)], fill=DARK)
    d.polygon([(x - 4, y - 2), (x + 5, y - 1), (x + 5, y + 1), (x - 4, y + 2)], fill=LIGHT)
    d.polygon([(x - 10, y - 3), (x - 10, y + 3), (x - 16 - 5 * flame, y)], fill=MID)


def planet(d, x, y, r):
    x, y = round(x), round(y)
    d.ellipse([x - r, y - r, x + r, y + r], fill=PALE)
    for dx, dy, q in ((-0.35, -0.3, 0.2), (0.2, 0.25, 0.28), (-0.2, 0.55, 0.13)):
        d.ellipse([x + (dx - q) * r, y + (dy - q) * r, x + (dx + q) * r, y + (dy + q) * r], fill=MID)


def rock(d, x, y, r, turn):
    points = [(x + r * (0.82 + 0.18 * ((k * 7) % 3)) * math.cos(turn + k * math.tau / 9), y + r * (0.82 + 0.18 * ((k * 5) % 3)) * math.sin(turn + k * math.tau / 9)) for k in range(9)]
    d.polygon(points, fill=DARK)
    d.ellipse([x - r * 0.5, y - r * 0.5, x + r * 0.2, y + r * 0.2], fill=MID)


STARS = [(x, y, s) for rng in (random.Random(5),) for x, y, s in ((rng.randrange(200), rng.randrange(16, W), rng.choice((1.0, 1.6))) for _ in range(16))]
# The rocks: when each is at the right edge, its height, its size, its speed, and the shot that breaks it (or none).
ROCKS = [(104, 62, 10, 1.9), (122, 44, 8, 2.1), (136, 76, 12, 1.8), (152, 106, 9, 2.0), (168, 96, 11, 2.0), (186, 58, 9, 2.1), (204, 70, 12, 1.9), (222, 98, 10, 2.1)]


def height(f):
    """The ship's height, by the +pad's steps."""
    y = 84.0
    for f0, _, up in L.STEPS:
        t = min(1.0, max(0.0, (f - f0) / 9))
        y -= 22.0 * up * t * t * (3 - 2 * t)
    return y


def forward(f):
    return 34.0 + sum(14.0 * x * math.sin(math.pi * min(1.0, max(0.0, (f - f0) / 26))) for f0, x, _ in L.STEPS)


def struck():
    """Which rock each shot breaks, and when: a shot flies 7 pixels a frame from the ship's nose, along its height when fired."""
    hits, gone = {}, set()
    for fired in sorted(f for shots in L.SHOTS.values() for f in shots):
        y = height(fired)
        for f in range(fired, fired + 24):
            x = forward(fired) + 18 + 7 * (f - fired)
            k = next((k for k, (f0, ry, r, v) in enumerate(ROCKS) if k not in gone and abs(ry - y) < r + 4 and f >= f0 and abs(170 - v * (f - f0) - x) < r + 5), None)
            if k is not None:
                hits[fired] = (k, f)
                gone.add(k)
                break
    return hits


HITS = struck()


def sky(d, f):
    for x, y, s in STARS:
        px = (x - f * s) % 200
        d.rectangle([px, y, px + 1, y + 1], fill=MID)


def boot(d, f):
    t = f - L.ON
    ease = lambda a, b, p: min(1.0, max(0.0, (t - a) / (b - a))) ** p  # noqa: E731
    wide, x = width("SUPER VISION", 9, 3, 2), 0
    x = (W - wide) // 2
    y1, y2 = round(170 - 102 * ease(2, 18, 1.0)), round(170 - 102 * ease(2, 18, 2.2))
    end = text(d, "SUPER", x, y1, 9, 15, 3, DARK, 2)
    text(d, "VISION", end + 6, y2, 9, 15, 3, DARK, 2)


def title(d, f):
    sky(d, f)
    planet(d, 118, 104, 44)
    ship(d, 52 + 4 * math.sin(f / 9), 96, f // 2 % 2)
    text(d, "ODYSSEY", (W - width("ODYSSEY", 17, 4, 4)) // 2, 20, 17, 26, 4, DARK, 4)
    if (f - L.TITLE) % 12 < 8:
        text(d, "PUSH START", (W - width("PUSH START", 11, 3, 3)) // 2, 137, 11, 15, 3, DARK, 3)


def game(d, f):
    sky(d, f)
    planet(d, 150 - (f - L.START) * 0.35, 122, 34)
    broken = {k: at for k, at in HITS.values()}
    for k, (f0, y, r, v) in enumerate(ROCKS):
        at = broken.get(k, 10 ** 6)
        x = 170 - v * (min(f, at) - f0)
        if f < f0 or x < -20:
            continue
        if f < at:
            rock(d, x, y, r, f * 0.06 + k)
        elif f < at + 8:
            q = r * 0.6 + (f - at) * 2.4
            for i in range(8):
                a = i * math.tau / 8 + k
                px, py = x + q * math.cos(a), y + q * math.sin(a)
                d.rectangle([px - 2, py - 2, px + 1, py + 1], fill=DARK if f < at + 5 else MID)
    for fired in (f0 for shots in L.SHOTS.values() for f0 in shots):
        x, end = forward(fired) + 18 + 7 * (f - fired), HITS.get(fired, (0, 10 ** 6))[1]
        if fired <= f < end and x < W:
            d.rectangle([x, height(fired) - 1, x + 11, height(fired) + 1], fill=DARK)
    ship(d, forward(f), height(f), f // 2 % 2)
    d.rectangle([0, 0, W, 18], fill=DARK)
    number(d, 1200 + 150 * sum(f >= at for at in broken.values()), 6, 4, 2, LIGHT)
    for k in range(3):
        d.polygon([(110 + 16 * k, 4), (122 + 16 * k, 9), (110 + 16 * k, 14)], fill=LIGHT)


def drawn(f):
    """The LCD's shades at a frame, or None while it's off."""
    if not L.ON <= f < L.OFF:
        return None
    img = Image.new("L", (W, W), LIGHT)
    (boot if f < L.TITLE else title if f < L.START + 3 else game)(ImageDraw.Draw(img), f)
    return SHADES[np.asarray(img)]


def frames():
    lcd = np.broadcast_to(OFF, (W, W, 3)).copy()
    for f in range(L.LENGTH):
        now = drawn(f)
        lit = now is not None
        lcd = lcd * SLOW + (now if lit else OFF) * (1 - SLOW) if f else lcd
        picture = Image.fromarray(np.clip(lcd + 0.5, 0, 255).astype(np.uint8)).resize((L.LCD_PX, L.LCD_PX), Image.NEAREST)
        yield screen(picture, rgb(L.LED_LIT if lit else L.LED_OFF))


if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO, L.FPS, frames(), "Watara Supervision")
