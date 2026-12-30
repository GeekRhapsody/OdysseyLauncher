"""The PC-88 card's screens through its `focused` clip, frame for frame (pc88_layout.py has the clip's timing): the made-up game Starhallow
(tools/made-up-games) being played as the machine's own role-playing games looked, 640 x 200 in 8 colours, dithered, a window on the
village, the party's strength beside it and what's said under it; a dark screen while the machine is off; N88-BASIC with its own words
and its function keys along the foot, as photographs of the machine show it; the game's title; and the game again. pc88_print.py takes
the first for the glass's still, pc88_video.py all of them. System Python (Pillow, numpy, scipy).
"""

import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc88_layout as L  # noqa: E402
import screens_print  # noqa: E402
from pc98_screens import BAYER, fade, phase  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

W, H = L.GAME_PX                                          # its dots are twice as tall as they're wide
VILLAGE = (330, 275, 1050, 725)                           # what the window shows of the game's painting
WINDOW, PARTY, TALK = (16, 9, 464, 149), (482, 9, 624, 149), (16, 159, 624, 193)
HERO = (572, 556, 658, 704)                               # the hero in the painting
AWAY = (-104.0, 84.0)                                     # where they come from: how far from there
PLAYING = [(0, 0, 0), (7, 7, 6), (6, 5, 3), (4, 3, 3), (1, 3, 1), (1, 3, 6), (6, 1, 1), (3, 1, 0)]       # 9-bit colours, as the SR picks its 8 from 512
TITLED = [(0, 0, 0), (7, 7, 6), (7, 5, 2), (6, 3, 3), (4, 3, 4), (2, 3, 5), (0, 1, 3), (3, 1, 0)]
FACES = ("レン", "魔道士", "狩人")
STRENGTH = ((52, 0.92, 0.5), (38, 0.8, 0.9), (44, 0.65, 0.35))       # each one's strength, and how full their two bars are
SAYS = (("長老「星は北の峠のむこうに落ちた。", "　　　王冠を取りもどしておくれ、レン。」"), ("レン「夜明けとともに発ちます。」", ""))
KEYS = ('load "', "auto", "go to", "list", "run")         # the function keys along BASIC's foot
START = ("Disk version [May 24,1985]", "How many files(0-15)?", "NEC N-88 BASIC Version 2.0", "Copyright (C) 1981 by Microsoft", "48695 Bytes free", "Ok")
TYPED = 'run"STARHLW"'


def bits(colour):
    return tuple(round(v * 255 / 7) for v in colour)


def reduced(img, palette, spread=62.0):
    """A picture in 8 colours, dithered in a 4 x 4 pattern."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    h, w = a.shape[:2]
    a = a + np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * spread
    colours = np.array([bits(c) for c in palette], np.float32)
    near = np.argmin(((a[:, :, None] - colours) ** 2 * (0.9, 1.6, 0.7)).sum(3), 2)
    return Image.fromarray(np.uint8(colours[near]))


@lru_cache
def painting(made_up, name):
    return Image.open(os.path.join(made_up, "paintings", "starhallow", name)).convert("RGB")


@lru_cache
def pieces(made_up):
    """The village without the hero, and the hero cut out: what their dark outline shuts in."""
    shot = np.asarray(painting(made_up, "screen-16bit.png")).copy()
    x0, y0, x1, y1 = HERO
    part = shot[y0:y1, x0:x1].copy()
    outside, _ = ndimage.label(part.astype(int).sum(2) > 150)
    rim = np.unique(np.concatenate([outside[0], outside[-1], outside[:, 0], outside[:, -1]]))
    body = ndimage.binary_opening(~np.isin(outside, rim[rim > 0]), iterations=2)
    labels, count = ndimage.label(body)
    body = labels == 1 + int(np.argmax(ndimage.sum(body, labels, range(1, count + 1))))
    shot[y0:y1, x0:x1] = shot[y0 + 150:y1 + 150, x0:x1].copy()          # the paving under their feet goes on
    return Image.fromarray(shot), Image.fromarray(np.dstack([part, np.uint8(255 * body)]), "RGBA")


def words(img, x, y, text, colour, size=16, palette=PLAYING):
    """The machine's 16-dot characters: whole dots, never smoothed."""
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    d.text((x, y), text, font=ImageFont.truetype(FONTS + "msgothic.ttc", size), fill=bits(palette[colour]))


def framed(d, box):
    x0, y0, x1, y1 = box
    for k, colour in ((6, 3), (4, 1), (2, 5)):            # two dots across to one down: they're twice as tall
        d.rectangle([x0 - k, y0 - k // 2, x1 + k - 1, y1 + k // 2 - 1], fill=bits(PLAYING[colour]))
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(0, 0, 0))


@lru_cache
def board(made_up):
    """The game's screen without what moves in it."""
    scene, _ = pieces(made_up)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for box in (WINDOW, PARTY, TALK):
        framed(d, box)
    a0, b0, a1, b1 = WINDOW
    img.paste(reduced(scene.crop(VILLAGE).resize((a1 - a0, b1 - b0), Image.LANCZOS), PLAYING), (a0, b0))
    for k, (name, (strength, first, second)) in enumerate(zip(FACES, STRENGTH)):
        x, y = PARTY[0] + 8, PARTY[1] + 4 + 46 * k
        words(img, x, y, name, 1)
        words(img, PARTY[2] - 28, y, str(strength), 2)
        for row, (full, colour) in enumerate(((first, 6), (second, 5))):
            wide = PARTY[2] - PARTY[0] - 16
            d.rectangle([x, y + 20 + 10 * row, x + wide - 1, y + 26 + 10 * row], fill=bits(PLAYING[3]))
            d.rectangle([x, y + 20 + 10 * row, x + round(wide * full) - 1, y + 26 + 10 * row], fill=bits(PLAYING[colour]))
    return img


def moves():
    return sorted(((f - L.PLAY) % L.LENGTH, name) for name, f in L.MOVES)


def play(p, made_up):
    """The game p frames into its play: the hero walks up to the elder on the arrows, and the space bar has them talk."""
    img = board(made_up).copy()
    steps = [f for f, name in moves() if name != "space"]
    talks = [f for f, name in moves() if name == "space"]
    rights, ups = [f for f, name in moves() if name == "right"], [f for f, name in moves() if name == "up"]
    gone = lambda pressed: sum(phase(p, f, f + 11) for f in pressed) / len(pressed)  # noqa: E731
    dx, dy = AWAY[0] * (1 - gone(rights)), AWAY[1] * (1 - gone(ups))
    walking = any(f < p < f + 11 for f in steps)
    _, hero = pieces(made_up)
    (a0, b0, a1, b1), (x0, y0, x1, y1) = WINDOW, VILLAGE
    sx, sy = (a1 - a0) / (x1 - x0), (b1 - b0) / (y1 - y0)
    small = hero.resize((round(hero.width * sx), round(hero.height * sy)), Image.LANCZOS)
    view = Image.new("RGBA", (a1 - a0, b1 - b0), (0, 0, 0, 0))
    bob = -1 if walking and (p // 3) % 2 else 0
    view.paste(reduced(small.convert("RGB"), PLAYING, 40.0), (round((HERO[0] + dx - x0) * sx), round((HERO[1] + dy - y0) * sy) + bob), small.getchannel("A").point(lambda v: 255 if v > 110 else 0))
    img.paste(view.convert("RGB"), (a0, b0), view.getchannel("A"))
    for line, f in reversed(list(zip(SAYS, talks))):
        if p >= f + 2:
            shown = round((p - f) * 1.4)                  # it's written out a character at a time
            words(img, TALK[0] + 10, TALK[1] + 1, line[0][:shown], 1)
            words(img, TALK[0] + 10, TALK[1] + 18, line[1][:max(0, shown - len(line[0]))], 1)
            break
    return img


@lru_cache
def title(made_up):
    """The game's title: its key art and its logo, in the machine's colours."""
    img = reduced(painting(made_up, "keyart.png").crop((0, 30, 1536, 990)).resize((W, H), Image.LANCZOS), TITLED)
    logo = screens_print.made_up(*L.GAME, made_up).logo.convert("RGBA")
    logo = logo.crop(logo.getbbox())
    k = min(400 / logo.width, 190 / logo.height)
    logo = logo.resize((round(logo.width * k), round(logo.height * k / 2)), Image.LANCZOS)
    solid = logo.getchannel("A").point(lambda v: 255 if v > 120 else 0)
    x, y = (W - logo.width) // 2, 12
    edge = ImageOps.expand(solid, 8).filter(ImageFilter.MaxFilter(5))
    img.paste((0, 0, 0), (x - 8, y - 8), edge)            # it stands off the sky
    img.paste(reduced(logo.convert("RGB"), TITLED, 36.0), (x, y), solid)
    return img


def title_at(f, made_up):
    img = title(made_up).copy()
    if (f - L.TITLE) % 24 < 17:
        for dx, dy, colour in ((2, 1, 0), (-2, 0, 0), (0, 0, 1)):
            words(img, 264 + dx, 172 + dy, "PUSH SPACE KEY", colour, palette=TITLED)
    return img


def basic(f):
    """N88-BASIC, at twice the lines: its start, the game's name typed at it, and its function keys along the foot."""
    img = Image.new("RGB", (W, 2 * H))
    ink = lambda x, y, text, colour=1: words(img, x, y, text, colour)  # noqa: E731
    a, b = L.TYPES
    lines = list(START) + [TYPED[:round(len(TYPED) * phase(f, a, b))]]
    for row, line in enumerate(lines):
        ink(0, 16 * row, line)
    d = ImageDraw.Draw(img)
    if f < b + 2:
        x = 8 * len(lines[-1])
        d.rectangle([x, 16 * (len(lines) - 1), x + 7, 16 * len(lines) - 1], fill=bits(PLAYING[1]))
    for k, name in enumerate(KEYS):
        x = 32 + 120 * k
        d.rectangle([x, 382, x + 87, 398], fill=bits(PLAYING[1]))
        ink(x + 2, 382, name, 0)
    return img


def picture(f, made_up):
    dark = Image.new("RGB", (W, H))
    if f < L.OFF:
        return play(f + L.LENGTH - L.PLAY, made_up)
    if f < L.BASIC:
        return dark
    if f < L.TITLE - 4:
        return basic(f)
    if f < L.SPACE + 4:
        return fade(title_at(f, made_up), phase(f, L.TITLE, L.TITLE + 6))
    if f < L.PLAY:
        return dark
    return fade(play(f - L.PLAY, made_up), phase(f, L.PLAY, L.PLAY + 5))


def frame(f, made_up):
    """The glass at a frame: the picture as the tube stretches it, the tube's black round it."""
    (w, h), (pw, ph) = L.SCREEN_PX, L.PICTURE_PX
    img = Image.new("RGB", (w, h), (4, 4, 6))
    shown = picture(f, made_up).resize((W, 2 * H), Image.NEAREST)
    img.paste(shown.resize((pw, ph), Image.BICUBIC), ((w - pw) // 2, (h - ph) // 2))
    return img
