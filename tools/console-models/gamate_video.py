"""The console theme's Gamate card's video (godot/themes/console/videos/gamate.mp4): its LCD and the clear glass round its picture, through the
card's focused clip, which the launcher plays on the card's `video` material, starting it again each time the clip loops (A6 Card videos).

It follows the clip (gamate.py) frame for frame, by gamate_layout.py's timing: off while the card goes in; the console's own start-up, its
layout from a photograph of it (Nintendo Life's) and its order as the Audiovisual Identity Database describes it (GAMATE scrolls up, a large BIT
follows with a trail, the small line flickers in); the title of a made-up game, Sandstorm Lancer (tools/made-up-games), until START; its
hover-tank driven and fired in step with the model's D-pad, A and B; then off again, which is also the first frame.

The LCD is 160 x 150 in four shades (gamate_layout.SHADES, after a running one), three of the video's pixels each, slow to change, and each
column a little darker for what stands in it, as the real one is known for. Run from the repo root (Pillow, numpy, scipy, ImageMagick; ffmpeg
on the PATH):

    python tools/console-models/gamate_video.py godot/themes/console/videos/gamate.mp4
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamate_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from gamate_print import off, pane  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from supervision_video import number, text, width  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

W, H = L.LCD
SLOW = 0.55                                     # how much of the last frame the LCD keeps
STREAK = 0.30                                   # how much of a shade a column full of ink darkens by
SHADES = np.array([rgb(c) for c in L.SHADES], np.float32)
LIGHT, PALE, MID, DARK = range(4)
GROUND = 1.15                                   # how far the desert scrolls a frame


def eased(f, f0, f1):
    t = min(1.0, max(0.0, (f - f0) / (f1 - f0)))
    return t * t * (3 - 2 * t)


# ---- The start-up ----------------------------------------------------------------------------------------------------------------

def inked(words, font, wide, high):
    """A word as a 1-bit mask of a size."""
    ink = Image.new("L", (220 * len(words), 400), 0)
    ImageDraw.Draw(ink).text((40, 40), words, font=ImageFont.truetype(FONTS + font, 220), fill=255)
    return ink.crop(ink.getbbox()).resize((wide, high), Image.LANCZOS).point(lambda v: 255 if v > 105 else 0)


def bit():
    """The large BIT, 55 x 24: each letter solid on its left and ruled across on its right, leaning a little."""
    solid, ruled = Image.new("1", (58, 24), 0), Image.new("1", (58, 24), 0)
    s, r = ImageDraw.Draw(solid), ImageDraw.Draw(ruled)
    for x0, y0, x1, y1 in ((0, 0, 3, 1), (1, 0, 7, 23), (0, 22, 3, 23), (21, 0, 26, 1), (23, 0, 28, 23), (21, 22, 26, 23), (36, 0, 40, 3), (40, 0, 45, 23)):
        s.rectangle([x0, y0, x1, y1], fill=1)
    for x0, y0, x1, y1 in ((8, 0, 15, 4), (11, 2, 18, 10), (8, 9, 16, 13), (12, 11, 19, 21), (8, 19, 16, 23), (29, 0, 33, 23), (46, 0, 48, 23), (46, 0, 55, 4)):
        r.rectangle([x0, y0, x1, y1], fill=1)
    a, b = np.asarray(solid), np.asarray(ruled) & (np.arange(24)[:, None] % 2 == 0)
    out = np.zeros((24, 60), bool)
    for y in range(24):                                                           # leaning
        k = round((23 - y) / 14)
        out[y, k:k + 58] = a[y] | b[y]
    return Image.fromarray((out * 255).astype(np.uint8))


GAMATE, BIT, TM = inked("GAMATE", "timesbi.ttf", 79, 14), bit(), inked("TM", "arialbd.ttf", 9, 5)
NAME = inked("SANDSTORM", "ariblk.ttf", 136, 19), inked("LANCER", "ariblk.ttf", 94, 19)


def boot(img, d, f):
    t = f - L.ON
    y = round(52 + 100 * (1 - min(1.0, t / 13)))                                   # up from the foot
    img.paste(DARK, (30, y), GAMATE)
    img.paste(DARK, (109, y + 9), TM)
    if t >= 14:
        x = round(45 + 62 * (1 - eased(t, 14, 21)))
        for k in (3, 2, 1):                                                       # the trail it leaves
            if t - k < 21:
                img.paste(PALE if k > 1 else MID, (x + 9 * k, 70), BIT)
        img.paste(DARK, (x, 70), BIT)
    if t >= 21:
        d.ellipse([101, 84, 108, 92], outline=DARK)
        d.rectangle([103, 86, 105, 89], fill=MID)
    if t >= 24 and (t >= 32 or t // 2 % 2 == 0):
        d.ellipse([36, 97, 42, 103], outline=DARK)
        d.point([(39, 99), (38, 100), (39, 101)], fill=DARK)
        small(d, "BIT CORP.", 43, 97, DARK)


FONT = dict(B="1111010001111101000111110", I="0111000100001000010001110", T="1111100100001000010000100", C="0111110000100001000001111", O="0111010001100011000101110",
            R="1111010001111101001010001", P="1111010001111101000010000")


def small(d, words, x, y, ink):
    """Words in 5 x 6 letters on an 8-pixel grid, as the small line has."""
    for k, ch in enumerate(words):
        if ch == ".":
            d.rectangle([x + 8 * k, y + 4, x + 8 * k + 1, y + 5], fill=ink)
        for i, dot in enumerate(FONT.get(ch, "")):
            if dot == "1":
                row = i // 5
                d.rectangle([x + 8 * k + i % 5, y + row + (row > 2), x + 8 * k + i % 5, y + row + (row > 1)], fill=ink)


# ---- The game: a hover-tank seen from above ------------------------------------------------------------------------------------

def dunes(d, f, top=0):
    """The desert's ridges, scrolling down."""
    for k in range(9):
        y = (k * 34 + f * GROUND) % 306 - 60
        x = (k * 67) % 150 - 20
        for way, wide in ((0, 74), (46, 52)):
            box = [x + way, y + way * 0.35, x + way + wide, y + way * 0.35 + 26]
            if box[3] > top:
                d.arc(box, 200, 335, fill=PALE, width=3)


def tank(d, x, y, flame):
    x, y = round(x), round(y)
    d.polygon([(x - 11, y + 12), (x - 11, y - 5), (x - 6, y - 12), (x + 6, y - 12), (x + 11, y - 5), (x + 11, y + 12)], fill=DARK)
    d.rectangle([x - 7, y - 6, x + 7, y + 9], fill=MID)
    d.ellipse([x - 6, y - 4, x + 6, y + 8], fill=DARK)
    d.rectangle([x - 1, y - 19, x + 1, y + 2], fill=DARK)
    d.rectangle([x - 2, y + 1, x + 2, y + 4], fill=LIGHT)
    for way in (-8, 5):
        d.rectangle([x + way, y + 13, x + way + 3, y + 15 + 3 * flame], fill=MID)


def turret(d, x, y, f):
    x, y = round(x), round(y)
    d.polygon([(x + 12 * math.cos(math.tau * (k + 0.5) / 8), y + 12 * math.sin(math.tau * (k + 0.5) / 8)) for k in range(8)], fill=DARK)
    d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=PALE)
    d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=DARK)
    a = math.pi / 2 + 0.5 * math.sin(f / 14 + x)
    d.line([(x, y), (x + 15 * math.cos(a), y + 15 * math.sin(a))], fill=DARK, width=4)


def burst(d, x, y, t):
    q = 5 + 2.2 * t
    for k in range(8):
        a = k * math.tau / 8 + 0.3
        d.rectangle([x + q * math.cos(a) - 2, y + q * math.sin(a) - 2, x + q * math.cos(a) + 2, y + q * math.sin(a) + 2], fill=DARK if t < 5 else MID)
    if t < 4:
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=LIGHT, outline=DARK, width=3)


def place(f):
    """Where the tank is, by the D-pad's steps."""
    x = 80.0 + sum(23.0 * way * eased(f, f0, f0 + 12) for f0, way, _ in L.STEPS)
    y = 116.0 - sum(15.0 * up * eased(f, f0, f0 + 12) for f0, _, up in L.STEPS)
    return x, y


SHOT = 6.5                                      # how far a shot flies a frame
STRIKES = {128: 10, 142: 9, 160: 11, 190: 10, 206: 8, 234: 9}                      # the shots that hit a turret, and how long each takes to get there
TURRETS = [(place(fired)[0], fired + t, place(fired)[1] - 18 - SHOT * t) for fired, t in STRIKES.items()] + [(26.0, 400, 300.0), (138.0, 400, 236.0), (20.0, 400, 196.0)]


def game(d, f):
    dunes(d, f)
    for x, hit, y in TURRETS:                                                     # each where its shot will find it
        now = y + GROUND * (f - hit)
        if f < hit and -14 < now < H + 14:
            turret(d, x, now, f)
        elif hit <= f < hit + 9:
            burst(d, x, now, f - hit)
    for name, shots in L.SHOTS.items():
        for fired in shots:
            x, y = place(fired)
            y -= 18 + SHOT * (f - fired)
            if fired <= f < fired + STRIKES.get(fired, 99) and y > 16:
                half = 1 if name == "a" else 3
                d.rectangle([x - half, y - 8, x + half, y], fill=DARK)
    tank(d, *place(f), f // 2 % 2)
    d.rectangle([0, 0, W, 16], fill=DARK)
    number(d, 2400 + 300 * sum(f >= hit for _, hit, _ in TURRETS), 6, 3, 1, LIGHT)
    for k in range(3):
        x = 112 + 15 * k
        d.polygon([(x, 13), (x, 7), (x + 3, 3), (x + 7, 3), (x + 10, 7), (x + 10, 13)], fill=LIGHT)


def title(img, d, f):
    dunes(d, f)
    d.rectangle([0, 10, W, 61], fill=DARK)
    for words, y in zip(NAME, (15, 37)):
        img.paste(LIGHT, ((W - words.width) // 2, y), words)
    tank(d, 80 + 8 * math.sin(f / 10), 98, f // 2 % 2)
    if (f - L.TITLE) % 12 < 8 or f >= L.START:
        text(d, "PUSH START", (W - width("PUSH START", 10, 3, 3)) // 2, 128, 10, 13, 3, DARK, 3)


def drawn(f):
    """The LCD's colours at a frame, or None while it's off."""
    if not L.ON <= f < L.OFF:
        return None
    img = Image.new("L", (W, H), LIGHT)
    d = ImageDraw.Draw(img)
    if f < L.TITLE:
        boot(img, d, f)
    else:
        title(img, d, f) if f < L.START + 3 else game(d, f)
    shade = np.asarray(img).astype(np.float32)
    shade = np.minimum(DARK, shade + STREAK * shade.mean(0, keepdims=True) / DARK)
    low = np.minimum(shade.astype(int), DARK - 1)
    part = (shade - low)[..., None]
    return SHADES[low] * (1 - part) + SHADES[low + 1] * part


def frames():
    lcd, on = off(), 0.0
    for f in range(L.LENGTH):
        now = drawn(f)
        if f:
            lcd = lcd * SLOW + (off() if now is None else now) * (1 - SLOW)
            on = on * SLOW + (now is not None) * (1 - SLOW)
        yield pane(lcd, on)


if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO, L.FPS, frames(), "Gamate")
