"""The console theme's Game.com card's video (godot/themes/console/videos/gamecom.mp4): its display through the card's focused clip, which
the launcher plays on the card's `video` material, starting it again each time the clip loops (A6 Card videos).

It follows the clip (gamecom.py) frame for frame, by gamecom_layout.py's timing: off while the cartridge goes in; the console's menu,
its six round pictures drawn here after the running one in Commons' "Game com.jpg", CARTRIDGE turning dark as the stylus taps it; the
title of Titan Frame, a made-up game; the game, its machine walked by the D-pad, firing with A, B and D and jumping with C; then off
again, which is also the first frame. What the real one shows between ON/OFF and its menu wasn't found, so nothing is shown.

The LCD is 200 x 160 in four shades, two of the video's pixels each, under the touch screen's fine lines, and slow to change, as the
real one is known for. Lines are two of its pixels thick or more, so that none breaks up in the grid. Make the made-up games' library
first (tools/made-up-games/README.md), then run from the repo root (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/gamecom_video.py artifacts/made-up-games godot/themes/console/videos/gamecom.mp4
"""

import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamecom_layout as L  # noqa: E402
import screens_print as S  # noqa: E402
from card_video import encode  # noqa: E402
from gamecom_print import pane  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from supervision_video import number  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

W, H = L.LCD
SLOW = 0.4                                       # how much of the last frame the LCD keeps
SHADES = np.array([rgb(c) for c in L.SHADES], np.float32)
OFF = np.array(rgb(L.LCD_OFF), np.float32)
DARK, MID, PALE, LIGHT = range(4)
GROUND = 138                                     # where the machine's feet are


def words(d, text, x, y, size, ink):
    d.fontmode = "1"
    d.text((x, y), text, font=ImageFont.truetype(FONTS + "consolab.ttf", size), fill=ink, anchor="mm")


# ---- The menu -------------------------------------------------------------------------------------------------------------

def cartridges(d, x, y):
    d.polygon([(x - 23, y - 7), (x - 9, y - 11), (x - 5, y + 2), (x - 19, y + 6)], fill=LIGHT, outline=DARK, width=2)
    d.polygon([(x + 2, y - 11), (x + 27, y - 4), (x + 26, y + 14), (x + 1, y + 14)], fill=LIGHT, outline=DARK, width=2)
    d.line([(x + 2, y - 7), (x + 27, y + 1)], fill=DARK, width=3)


def handset(d, x, y):
    d.rectangle([x + 6, y - 36, x + 9, y - 8], fill=DARK)
    d.rectangle([x - 9, y - 27, x + 8, y + 18], fill=MID, outline=DARK, width=2)
    d.rectangle([x - 6, y - 22, x + 5, y - 13], fill=LIGHT)
    for k in range(9):
        d.rectangle([x - 6 + 4 * (k % 3), y - 8 + 7 * (k // 3), x - 4 + 4 * (k % 3), y - 5 + 7 * (k // 3)], fill=LIGHT)


def month(d, x, y):
    d.rectangle([x - 29, y - 23, x + 29, y + 20], fill=LIGHT, outline=DARK, width=2)
    d.rectangle([x - 29, y - 23, x + 29, y - 14], fill=DARK)
    for k in range(18):
        d.rectangle([x - 23 + 8 * (k % 6), y - 9 + 8 * (k // 6), x - 19 + 8 * (k % 6), y - 5 + 8 * (k // 6)], fill=MID)


def calculator(d, x, y):
    turn = lambda u, v: (x + u * 0.89 - v * 0.45, y + u * 0.45 + v * 0.89)  # noqa: E731
    box = lambda a, b, c, e: [turn(a, b), turn(c, b), turn(c, e), turn(a, e)]  # noqa: E731
    d.polygon(box(-15, -25, 15, 27), fill=LIGHT, outline=DARK, width=2)
    d.polygon(box(-11, -20, 11, -11), fill=MID)
    for k in range(12):
        a, b = -10 + 8 * (k % 3), -6 + 7 * (k // 3)
        d.polygon(box(a, b, a + 4, b + 3), fill=DARK)


def star(d, x, y):
    points = [(x + r * math.sin(math.pi * k / 5), y - r * math.cos(math.pi * k / 5)) for k in range(10) for r in ((17 if k % 2 == 0 else 7),)]
    d.polygon(points, fill=DARK)
    d.polygon([points[0], points[1], (x, y), points[9]], fill=MID)


def cards(d, x, y):
    d.polygon([(x - 6, y - 21), (x + 20, y - 21), (x + 16, y + 18), (x - 20, y + 18)], fill=LIGHT, outline=DARK, width=2)
    for a, b in ((-3, 1), (3, 1), (0, -4)):
        d.ellipse([x + a - 4, y + b - 4, x + a + 4, y + b + 4], fill=DARK)
    d.rectangle([x - 1, y + 2, x + 1, y + 9], fill=DARK)


MENU = (("CARTRIDGE", cartridges), ("PHONE BOOK", handset), ("CALENDAR", month), ("CALCULATOR", calculator), ("HIGH SCORE", star), ("SOLITAIRE", cards))


def menu(d, f):
    for line in ([(0, 12), (12, 12), (20, 24)], [(200, 12), (188, 12), (180, 24)], [(0, 149), (12, 149), (20, 137)], [(200, 149), (188, 149), (180, 137)],
                 [(36, 44), (164, 44)], [(36, 112), (164, 112)], [(36, 44), (36, 112)], [(164, 44), (164, 112)]):
        d.line(line, fill=DARK, width=2)
    for k, (name, picture) in enumerate(MENU):
        x, y = 36 + 64 * (k % 3), 44 + 68 * (k // 3)
        tapped = k == 0 and f >= L.TOUCH
        d.ellipse([x - 29, y - 29, x + 29, y + 29], fill=MID if tapped else PALE, outline=DARK, width=2)
        picture(d, x, y - 2)
        d.rectangle([x - 31, y + 18, x + 30, y + 27], fill=DARK if tapped else LIGHT)
        words(d, name, x, y + 23, 10, LIGHT if tapped else DARK)


# ---- The game --------------------------------------------------------------------------------------------------------------

def titled(game):
    """The made-up game's title in the four shades: its painting behind its logo."""
    back = ImageOps.autocontrast(ImageOps.fit(game.keyart, L.LCD, Image.LANCZOS, centering=(0.5, 0.45)).convert("L"), 2)
    shades = np.digitize(np.asarray(back), (62, 118, 176)).astype(np.uint8)
    img = Image.fromarray(shades)
    k = min(W * 0.84 / game.logo.width, 62 / game.logo.height)
    logo = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
    at, solid = ((W - logo.width) // 2, 8), logo.getchannel("A").point(lambda a: 255 if a > 90 else 0)
    letters = np.asarray(logo.convert("RGB").convert("L")) > 150
    img.paste(DARK, at, solid)
    img.paste(LIGHT, at, ImageChops.darker(solid, Image.fromarray((255 * letters).astype(np.uint8))))
    return img


def walked(f):
    """How far the machine has walked, and whether it is walking."""
    far = sum(way * max(0, min(f, b) - a) for a, b, way in L.STEPS)
    return far * 1.7, any(a <= f < b for a, b, _ in L.STEPS)


def jump(f):
    t = (f - L.SHOTS["c"][0]) / 26
    return 34 * 4 * t * (1 - t) if 0 < t < 1 else 0.0


# The machine's parts about its hips: outlines and shades, far side first.
BODY = (([(-15, -26), (-7, -30), (-7, -12), (-15, -14)], MID), ([(-12, -30), (10, -30), (14, -18), (9, -4), (-9, -4), (-14, -16)], DARK), ([(-6, -27), (7, -27), (10, -19), (-8, -19)], PALE),
        ([(-4, -40), (6, -40), (9, -34), (6, -30), (-5, -30)], DARK), ([(2, -37), (8, -37), (8, -34), (2, -34)], LIGHT), ([(-18, -34), (-8, -36), (-6, -28), (-17, -24)], DARK))
GUN = (([(0, -26), (13, -24), (13, -15), (0, -14)], MID), ([(8, -25), (34, -23), (34, -16), (8, -15)], DARK), ([(12, -22), (30, -21), (30, -19), (12, -19)], PALE))


def leg(d, x, y, swing, raised):
    knee = (x + 6 + 9 * swing, y + 12)
    foot = (x + 16 * swing, y + 27 - raised)
    d.line([(x, y), knee], fill=DARK, width=7)
    d.line([knee, foot], fill=DARK, width=6)
    d.polygon([(foot[0] - 6, foot[1] - 2), (foot[0] + 11, foot[1] - 2), (foot[0] + 13, foot[1] + 4), (foot[0] - 7, foot[1] + 4)], fill=DARK)


def machine(d, f):
    far, walking = walked(f)
    q, up = far / 9.5, jump(f)
    x, y = 48, GROUND - 31 - up + (2 * abs(math.sin(q)) if walking else 0)
    kick = max((3 - (f - f0) for f0 in FIRED if 0 <= f - f0 < 3), default=0)
    pair = (q + math.pi, q) if up == 0 else (3.6, 0.6)
    leg(d, x - 4, y, math.sin(pair[0]), 5 * max(0.0, math.cos(pair[0])) * walking)
    for points, ink in BODY:
        d.polygon([(x + a, y + b) for a, b in points], fill=ink)
    leg(d, x + 3, y, math.sin(pair[1]), 5 * max(0.0, math.cos(pair[1])) * walking)
    for points, ink in GUN:
        d.polygon([(x + a - 2 * kick, y + b) for a, b in points], fill=ink)
    if kick:
        d.polygon([(x + 34, y - 20), (x + 44, y - 28), (x + 41, y - 20), (x + 48, y - 19), (x + 41, y - 17), (x + 44, y - 10)], fill=DARK)


FIRED = sorted(f0 for name in "abd" for f0 in L.SHOTS[name] if f0 >= L.PLAY)
# What comes at it: when it shows at the right edge, its height, how fast, and whether it flies.
FOES = ((124, 100, 2.6, True), (150, 122, 1.5, False), (166, 96, 2.8, True), (190, 104, 2.5, True), (206, 122, 1.6, False), (226, 98, 2.7, True), (244, 122, 1.7, False))


def shot(f0, f):
    """Where a shot is: from the gun's mouth on."""
    return 84 + 8 * (f - f0), GROUND - 50 - jump(f0)


def foe_at(k, f):
    f0, y, v, flies = FOES[k]
    return 214 - v * (f - f0), y + (5 * math.sin((f - f0) / 5) if flies else 0)


def struck():
    """The frame each foe is hit on: each shot takes the nearest one in front of it when it goes."""
    gone = {}
    for f0 in FIRED:
        near = [k for k in range(len(FOES)) if k not in gone and FOES[k][0] < f0 + 6 and foe_at(k, f0)[0] > 90]
        if near:
            k = min(near, key=lambda k: foe_at(k, f0)[0])
            gone[k] = next(f for f in range(f0, f0 + 40) if shot(f0, f)[0] >= foe_at(k, f)[0] - 8), f0
    return gone


HITS = struck()


def drone(d, x, y, f):
    d.polygon([(x - 15, y), (x - 5, y - 8), (x + 10, y - 8), (x + 16, y), (x + 8, y + 8), (x - 6, y + 8)], fill=DARK)
    d.rectangle([x - 9, y - 3, x - 1, y + 2], fill=LIGHT)
    d.rectangle([x - 12, y - 15, x + 12, y - 13], fill=MID if f // 2 % 2 else DARK)
    d.rectangle([x - 1, y - 14, x + 2, y - 7], fill=DARK)


def tank(d, x, y, f):
    d.polygon([(x - 10, y - 2), (x - 6, y - 11), (x + 8, y - 11), (x + 12, y - 2)], fill=DARK)
    d.rectangle([x - 27, y - 9, x - 6, y - 5], fill=DARK)
    d.rounded_rectangle([x - 18, y - 2, x + 20, y + 16], 8, fill=DARK)
    for k in range(3):
        d.ellipse([x - 13 + 11 * k, y + 3, x - 5 + 11 * k, y + 11], fill=PALE)


def burst(d, x, y, t):
    for k in range(9):
        a, r = k * math.tau / 9 + 0.3, 5 + 3.2 * t
        s = max(1, 6 - t * 0.6)
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        d.ellipse([px - s, py - s, px + s, py + s], fill=DARK if t < 5 else MID)
    if t < 5:
        d.ellipse([x - 9 + t, y - 9 + t, x + 9 - t, y + 9 - t], fill=LIGHT, outline=DARK, width=2)


def skyline(seed, low, high, least, most):
    pick, out, x = random.Random(seed), [], 0
    while x < 400:
        wide = pick.randrange(least, most)
        out.append((x, wide, pick.randrange(low, high), pick.random() < 0.4))
        x += wide + pick.randrange(2, 12)
    return out, x


FAR, NEAR = skyline(5, 34, 74, 14, 30), skyline(11, 14, 44, 20, 44)


def city(d, blocks, shift, ink, broken):
    towers, whole = blocks
    for x0, wide, tall, cut in towers:
        x = (x0 - shift) % whole - 50
        top = GROUND - tall
        d.polygon([(x, GROUND), (x, top), (x + wide * 0.5, top + (9 if cut and broken else 0)), (x + wide, top - (4 if cut else 0)), (x + wide, GROUND)], fill=ink)


def play(d, f):
    far, _ = walked(f)
    d.ellipse([132, 26, 166, 60], fill=PALE)
    city(d, FAR, far * 0.25, PALE, False)
    city(d, NEAR, far * 0.6, MID, True)
    d.rectangle([0, GROUND, W, H], fill=PALE)
    d.rectangle([0, GROUND, W, GROUND + 2], fill=DARK)
    for k in range(9):
        x = (k * 31 - far) % 279 - 40
        d.polygon([(x, GROUND + 9), (x + 14, GROUND + 9), (x + 8, GROUND + 13), (x - 7, GROUND + 13)], fill=MID)
    for k, (f0, _, _, flies) in enumerate(FOES):
        hit = HITS.get(k, (10 ** 6,))[0]
        x, y = foe_at(k, min(f, hit))
        if f0 <= f < hit and x > -30:
            (drone if flies else tank)(d, x, y, f)
        elif hit <= f < hit + 12:
            burst(d, x, y, f - hit)
    ends = {f0: hit for hit, f0 in HITS.values()}
    for f0 in FIRED:
        x, y = shot(f0, f)
        if f0 <= f < ends.get(f0, 10 ** 6) and x < W + 16:
            d.rectangle([x, y - 2, x + 13, y + 1], fill=DARK)
    machine(d, f)
    d.rectangle([0, 0, W, 17], fill=DARK)
    number(d, 2400 + 300 * sum(f >= hit for hit, _ in HITS.values()), 6, 4, 2, LIGHT)
    for k in range(4):
        d.rectangle([138 + 14 * k, 5, 148 + 14 * k, 12], fill=LIGHT if k < 3 else MID)


# ---- The video ---------------------------------------------------------------------------------------------------------------

def drawn(f, title):
    """The LCD's shades at a frame, or None while it's off."""
    if not L.MENU <= f < L.OFF:
        return None
    img = Image.new("L", L.LCD, LIGHT)
    d = ImageDraw.Draw(img)
    if f < L.TITLE:
        menu(d, f)
    elif f < L.PLAY:
        img.paste(title)
        if (f - L.TITLE) % 12 < 8:
            d.rectangle([58, 134, 142, 150], fill=DARK)
            words(d, "PRESS A", W // 2, 143, 18, LIGHT)
    else:
        play(d, f)
    return SHADES[np.asarray(img)]


def frames(made_up):
    title = titled(S.made_up(*L.MADE_UP, made_up))
    lcd = np.broadcast_to(OFF, (H, W, 3)).copy()
    ground = OFF.copy()
    for f in range(L.LENGTH):
        now = drawn(f, title)
        to = (OFF, OFF) if now is None else (now, SHADES[LIGHT])
        lcd, ground = (old * SLOW + new * (1 - SLOW) for old, new in zip((lcd, ground), to))
        yield pane(lcd, ground)


if __name__ == "__main__":
    encode(sys.argv[2], L.VIDEO, L.FPS, frames(sys.argv[1]), "Game.com")
