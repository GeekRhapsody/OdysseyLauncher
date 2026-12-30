"""The console theme's Mega Duck card's video (godot/themes/console/videos/megaduck.mp4): its display through the card's focused clip, which
the launcher plays on the card's `video` material, starting it again each time the clip loops (A6 Card videos).

It follows the clip (megaduck.py) frame for frame, by megaduck_layout.py's timing: off while the cartridge goes in; the Mega Duck name,
which wipes in from the top as the Audiovisual Identity Database describes (the games show it: the console has no start-up of its own); the
title of a made-up game, Flipside Pinball, until START; its table, played in step with the model's B (the plunger), A (the right flipper)
and the D-pad's left (the left one); then off again, which is also the first frame.

The LCD is 160 x 144 in four shades (megaduck_layout.SHADES), two of the video's pixels each, and slow to change. Lines are three LCD
pixels thick or nearly, so that none breaks up in the grid. Run from the repo root (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/megaduck_video.py artifacts/made-up-games godot/themes/console/videos/megaduck.mp4
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import megaduck_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from card_video import encode  # noqa: E402
from megaduck_print import name_line, pane  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from supervision_video import number, text, width  # noqa: E402

W, H = L.LCD
SLOW = 0.4                                       # how much of the last frame the LCD keeps
SHADES = np.array([rgb(c) for c in L.SHADES[::-1]], np.float32)
LIGHT, PALE, MID, DARK = range(4)

# ---- The table ---------------------------------------------------------------------------------------------------------
BUMPERS = [(48, 58), (104, 52), (76, 87)]
BUMPER, BALL = 11, 4
FLIPPERS = dict(left=((46, 126), (71, 137), (70, 119)), right=((106, 126), (81, 137), (82, 119)))        # each one's pivot, and its tip at rest and up
# Where the ball touches something: the frame, where it is, and the bumper it hits (or None). Between two it flies free.
PATH = [(L.PLAY, 142, 130, None), (124, 142, 130, None), (137, 126, 33, None), (149, 111, 39, 1), (161, 131, 72, None), (173, 88, 78, 2), (184, 98, 66, 1), (198, 86, 130, None),
        (212, 60, 67, 0), (222, 19, 86, None), (236, 64, 130, None), (248, 68, 100, 2), (262, 26, 60, None)]
PULL = 0.36                                      # the slope of the table, in pixels a frame a frame


def ball(f):
    for (f0, x0, y0, _), (f1, x1, y1, _) in zip(PATH, PATH[1:]):
        if f <= f1:
            t = (f - f0) / (f1 - f0)
            sag = 0.0 if f0 == L.PLAY else PULL / 2 * (f1 - f0) ** 2 * t * (1 - t)
            return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - sag
    return PATH[-1][1:3]


def flipper(d, side, up):
    (x0, y0), rest, raised = FLIPPERS[side]
    x1, y1 = raised if up else rest
    for k in range(13):
        t = k / 12
        x, y, r = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 5 - 2.2 * t
        d.ellipse([x - r, y - r, x + r, y + r], fill=DARK)


def table(d):
    d.rectangle([0, 20, W, H], fill=PALE)
    d.rounded_rectangle([8, 24, 151, H + 40], 30, fill=LIGHT, outline=DARK, width=3)
    d.rectangle([134, 66, 136, H], fill=DARK)
    for x, way in ((12, 1), (132, -1)):                                         # the ways down to the flippers
        d.polygon([(x, 104), (x + way * 34, 122), (x + way * 34, 128), (x, 112)], fill=DARK)
        d.polygon([(x, 113), (x + way * 34, 129), (x + way * 34, H), (x, H)], fill=PALE)
    for k in range(3):                                                          # an arrow of lights up the middle
        d.polygon([(76, 108 - 8 * k), (81, 113 - 8 * k), (71, 113 - 8 * k)], fill=PALE)


def game(d, f):
    table(d)
    hits = [(f0, n) for f0, _, _, n in PATH if n is not None and f0 <= f]
    for n, (x, y) in enumerate(BUMPERS):
        flash = any(n == k and f - f0 < 5 for f0, k in hits)
        r = BUMPER + (2 if flash else 0)
        d.ellipse([x - r, y - r, x + r, y + r], fill=DARK)
        d.ellipse([x - r + 4, y - r + 4, x + r - 4, y + r - 4], fill=LIGHT if flash else MID)
        if not flash:
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=LIGHT)
    flipper(d, "right", any(0 <= f - f0 < 6 for f0 in L.SHOTS["a"]))
    flipper(d, "left", 0 <= f - L.LEFT < 7)
    pulled = 5 if L.PLAY <= f < L.SHOTS["b"][0] else 0
    d.rectangle([138, 135 + pulled, 147, H], fill=MID)
    x, y = ball(f)
    y += pulled
    d.ellipse([x - BALL, y - BALL, x + BALL, y + BALL], fill=DARK)
    d.ellipse([x - 2, y - 2, x, y], fill=LIGHT)
    d.rectangle([0, 0, W, 19], fill=DARK)
    number(d, 24500 + 500 * len(hits), 6, 6, 2, LIGHT)
    for k in range(2):
        d.ellipse([124 + 16 * k, 5, 133 + 16 * k, 14], fill=LIGHT)


# ---- Before it ---------------------------------------------------------------------------------------------------------

def name():
    """The Mega Duck name as the games show it, 142 of the LCD's pixels wide: a mask."""
    lines, big = name_line(), 6
    x0, x1 = min(x for line in lines for x, _ in line), max(x for line in lines for x, _ in line)
    k = 142 / (x1 - x0)
    mask = Image.new("1", (W * big, H * big))
    for line in lines:
        one = Image.new("1", mask.size)
        ImageDraw.Draw(one).polygon([((9 + (x - x0) * k) * big, (85 - z * k) * big) for x, z in line], fill=1)
        mask = ImageChops.logical_xor(mask, one)
    return np.asarray(mask.convert("L").resize((W, H), Image.BOX)) > 110


def titles(made_up):
    """The title with its PUSH START and without it, in the LCD's shades."""
    plain = S.title(S.made_up(*L.MADE_UP, made_up), L.LCD, palette=list(L.SHADES), prompt=" ", ink=rgb(L.SHADES[3])).convert("RGB")
    asking, words = plain.copy(), "PUSH START"
    text(ImageDraw.Draw(asking), words, (W - width(words, 11, 3)) // 2, 98, 11, 15, 3, rgb(L.SHADES[3]))
    return [np.asarray(picture, np.float32) for picture in (asking, plain)]


def drawn(f, logo, title):
    """The LCD's colours at a frame."""
    plain = np.broadcast_to(SHADES[LIGHT], (H, W, 3))
    if not L.LOGO <= f < L.OFF:
        return plain
    if f < L.TITLE:
        rows = np.arange(H)[:, None] < 54 + 36 * min(1.0, (f - L.LOGO) / 12)
        return np.where((logo & rows)[..., None], SHADES[DARK], plain)
    if f < L.PLAY:
        return title[0 if (f - L.TITLE) % 12 < 8 else 1]
    img = Image.new("L", (W, H), LIGHT)
    game(ImageDraw.Draw(img), f)
    return SHADES[np.asarray(img)]


def frames(made_up):
    logo, title, lcd = name(), titles(made_up), None
    for f in range(L.LENGTH):
        now = drawn(f, logo, title)
        lcd = now if lcd is None else lcd * SLOW + now * (1 - SLOW)
        yield pane(lcd)


if __name__ == "__main__":
    encode(sys.argv[2], L.VIDEO, L.FPS, frames(sys.argv[1]), "Mega Duck")
