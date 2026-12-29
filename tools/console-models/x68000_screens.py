"""The X68000 card's screens through its `focused` clip, frame for frame (x68000_layout.py has the clip's timing): the made-up
fighting game Stormfist's title (tools/made-up-games), a bout of it, a dark screen while its disk is out, Human68k's start as a
photograph of a CZ-600C shows it, and the title again. x68000_print.py takes the first for the glass's still, x68000_video.py
all of them. System Python (Pillow, numpy, scipy).
"""

import math
import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screens_print  # noqa: E402
import x68000_layout as L  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

W, H = L.GAME_PX
BAR = 26                                                 # the health bars' band, which nothing moves
FIST = (138, 117)                                        # where the punch's lightning is
BARS = ((9, 103), (217, 311))                            # the health bars: x from, to
KIRA, OSHO = (70.0, 46.0), (244.0, 50.0)                 # each fighter's middle, and half the width that moves whole


def turn(degrees):
    """An angle's sine and cosine."""
    a = math.radians(degrees)
    return math.sin(a), math.cos(a)


def phase(f, f0, f1):
    return min(1.0, max(0.0, (f - f0) / (f1 - f0)))


def smooth(t):
    return t * t * (3 - 2 * t)


@lru_cache
def pictures(made_up):
    """The game's screen, and its title without the prompt."""
    game = screens_print.made_up(*L.GAME, made_up)
    shot = game.shot.convert("RGB").resize((W, H), Image.LANCZOS) if game.shot.size != (W, H) else game.shot.convert("RGB")
    return np.asarray(shot), screens_print.title(game, (W, H), prompt="")


def held(f, name):
    """How far a key is down at a frame, eased."""
    return max(smooth(phase(f, a, a + 4)) * (1 - smooth(phase(f, b, b + 7))) for a, b in L.PRESSES[name])


def reach(x, fighter):
    """How much of a fighter's move a column makes: all of it over the fighter, none further off."""
    middle, half = fighter
    d = np.clip((np.abs(x - middle) - half) / 24.0, 0.0, 1.0)
    return 1 - d * d * (3 - 2 * d)


def bout(f, made_up):
    """The game at a frame: the fighters breathing, stepping and striking, the lightning, the rain, the bars going down."""
    shot, _ = pictures(made_up)
    t = f - L.START
    strike = held(f, "punch") + held(f, "kick")
    kira = 13.0 * held(f, "right") - 13.0 * held(f, "left") + 11.0 * strike
    osho = 9.0 * strike - 7.0 * math.sin(2 * math.pi * t / 66) * smooth(phase(t, 0, 20))
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    k, o = reach(x, KIRA), reach(x, OSHO)
    breathe = lambda at: 1.6 * math.sin(2 * math.pi * (t / 30.0 + at)) * np.clip((205.0 - y) / 90.0, 0.0, 1.0)  # noqa: E731
    dx = k * kira + o * osho
    dy = k * breathe(0.0) + o * breathe(0.4)
    fade = np.clip((y - BAR) / 18.0, 0.0, 1.0)
    sx = np.clip(np.rint(x - dx * fade), 0, W - 1).astype(int)
    sy = np.clip(np.rint(y - dy * fade), BAR, H - 1).astype(int)
    out = np.where((y < BAR)[..., None], shot, shot[sy, sx]).astype(np.float32)
    glow = 0.25 + 0.2 * math.sin(2 * math.pi * t / 9) + 0.9 * strike
    d = np.hypot(x - FIST[0] - kira, y - FIST[1])
    out += (np.exp(-(d / 17.0) ** 2) * glow * fade)[..., None] * np.array((90, 150, 235), np.float32)
    flash = max(0.0, 1 - phase(t, 78, 88)) if t >= 78 else 0.0
    out[BAR:] *= 1 + 0.45 * flash
    img = Image.fromarray(np.uint8(np.clip(out, 0, 255)))
    d = ImageDraw.Draw(img)
    for i in range(46):                                  # the rain
        a, b = (i * 73 + 5 * t) % (W + 40) - 20, BAR + (i * 131 + 11 * t) % (H - BAR)
        d.line([a, b, a - 2, min(H - 1, b + 6)], fill=(150, 170, 205))
    bars(d, t)
    return img


def bars(d, t):
    """The health bars and the clock, over the game's own."""
    hits = [b - L.START + 1 for name in ("punch", "kick") for a, b in L.PRESSES[name]]
    lost = sum(smooth(phase(t, h, h + 6)) for h in hits)
    for (x0, x1), full, right in ((BARS[0], 0.9, False), (BARS[1], 0.62 - 0.1 * lost, True)):
        d.rectangle([x0, 6, x1, 10], fill=(16, 16, 20))
        for x in range(x0, x0 + round((x1 - x0) * full)):
            k = (x - x0) / (x1 - x0)
            d.line([x, 6, x, 10], fill=(255, round(60 + 180 * k), round(40 + 30 * k)))
    d.rectangle([144, 2, 164, 13], fill=BAND)
    number = f"{99 - t // 20:02d}"
    for k, c in enumerate(number):
        img = digit(c)
        d.bitmap((147 + 7 * k, 5), img, fill=(255, 208, 64))


BAND = (2, 2, 52)
DIGITS = {"0": "0E1B1B1B1B1B0E", "1": "060E060606060F", "2": "0E1B03060C181F", "3": "0E1B030E031B0E", "4": "060E16161F0606",
          "5": "1F181E03031B0E", "6": "0E181E1B1B1B0E", "7": "1F030306060C0C", "8": "0E1B1B0E1B1B0E", "9": "0E1B1B0F03030E"}


@lru_cache
def digit(c):
    img = Image.new("1", (5, 7))
    for y, bits in enumerate(bytes.fromhex(DIGITS[c])):
        for x in range(5):
            img.putpixel((x, y), bits >> (4 - x) & 1)
    return img


def title(f, made_up):
    """The game's title, its prompt blinking."""
    img = pictures(made_up)[1].copy()
    if f % 20 < 13:
        screens_print.chars(img, (W / 8 - 10) / 2, H * 0.74 / 8, "PUSH START", (255, 255, 255))
    return img


def start(f):
    """Human68k starting: its lines one after the other, in letters 8 x 16."""
    img = Image.new("RGB", (W, H))
    if f < L.BOOT:
        return img
    lines = ["Command version 3.00", "", "A>ECHO OFF", "A>STORMFST"][:1 + (f - L.BOOT) // 9]
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    for k, line in enumerate(lines):
        d.text((16, 16 + 18 * k), line, font=ImageFont.truetype(FONTS + "msgothic.ttc", 16), fill=(232, 232, 232))
    y = 16 + 18 * len(lines)
    d.rectangle([16, y, 23, y + 15], fill=(232, 232, 232))
    return img


def picture(f, made_up):
    if f < L.START:
        return title(f, made_up)
    if f < L.OVER:
        return bout(f, made_up)
    if f < L.OVER + 12:
        return Image.eval(bout(L.OVER - 1, made_up), lambda v: round(v * (1 - phase(f, L.OVER, L.OVER + 11))))
    if f < L.TITLE:
        return start(f)
    return Image.eval(title(f - L.LENGTH + 40, made_up), lambda v: round(v * smooth(phase(f, L.TITLE, L.TITLE + 10))))


def frame(f, made_up):
    """The glass at a frame: the picture twice its size, a tube's black round it."""
    w, h = L.SCREEN_PX
    img = Image.new("RGB", (w, h), (4, 4, 6))
    img.paste(picture(f, made_up).resize((2 * W, 2 * H), Image.NEAREST).crop((0, 0, w, 2 * H)), ((w - 2 * W) // 2, (h - 2 * H) // 2))
    return img
