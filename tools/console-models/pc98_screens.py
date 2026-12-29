"""The PC-98 card's screens through its `focused` clip, frame for frame (pc98_layout.py has the clip's timing): the made-up game
Banners of Valour (tools/made-up-games) being played as the machine's own strategy games looked, 640 x 400 in 16 colours, a map, a
portrait and a line of text in their frames; a dark screen while the machine is off and while it reads the disk (a video of a VM21
starting shows it dark until the software takes over); the game's title; and the game again. pc98_print.py takes the first for the
glass's still, pc98_video.py all of them. System Python (Pillow, numpy, scipy).
"""

import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc98_layout as L  # noqa: E402
import screens_print  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

W, H = L.GAME_PX
MAP = (100, 78, 697, 483)                                # what the map's window shows of the game's painting
WINDOW, PORTRAIT, FACTS, TALK = (12, 34, 460, 338), (474, 34, 628, 196), (474, 204, 628, 338), (12, 348, 628, 390)
HEX = 68                                                 # from a hex of the map to the next one down
KNIGHT, KNIGHT_BOX = (267, 237), (241, 206, 295, 270)    # the hex the knight stands on in the painting, and the knight
PATH = [(267, 237), (267, 305), (332, 337), (398, 303), (478, 303)]       # the hexes the knight takes
PALETTE = [(0, 0, 0), (1, 2, 5), (3, 3, 4), (6, 6, 7), (10, 10, 11), (15, 15, 15), (2, 4, 2), (3, 6, 2), (6, 9, 2), (8, 11, 3), (1, 6, 14),
           (5, 11, 15), (5, 3, 2), (10, 7, 4), (13, 2, 2), (14, 12, 6)]  # 12-bit colours, as the machine picks its 16 from 4,096
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47


def phase(f, f0, f1):
    return min(1.0, max(0.0, (f - f0) / (f1 - f0)))


def reduced(img, spread=30.0):
    """A picture in the machine's 16 colours, dithered in its 4 x 4 pattern."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    h, w = a.shape[:2]
    a = a + np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * spread
    colours = np.array(PALETTE, np.float32) * 17
    near = np.argmin(((a[:, :, None] - colours) ** 2 * (0.9, 1.6, 0.7)).sum(3), 2)
    return Image.fromarray(np.uint8(colours[near]))


@lru_cache
def painting(made_up, name):
    return Image.open(os.path.join(made_up, "paintings", "banners-of-valour", name)).convert("RGB")


@lru_cache
def pieces(made_up):
    """The map without the knight and the white hex round it, and the knight cut out."""
    shot = np.asarray(painting(made_up, "screen-16bit.png")).copy()
    x0, y0, x1, y1 = KNIGHT_BOX
    part = shot[y0:y1, x0:x1].astype(int)
    grass = (part[..., 1] > part[..., 0] + 12) & (part[..., 1] > part[..., 2] + 24)
    body = ndimage.binary_opening(~grass, iterations=1)
    labels, count = ndimage.label(ndimage.binary_dilation(body))
    body = labels == 1 + int(np.argmax(ndimage.sum(body, labels, range(1, count + 1))))
    knight = np.dstack([shot[y0:y1, x0:x1], np.uint8(255 * ndimage.binary_fill_holes(body & ~grass))])
    a0, b0, b1, a1 = 222, 198, 278, 314                  # the hex: its foot from another's edge, the rest from the one under it
    shot[b1 - 12:b1, a0:a1] = shot[b1 + 17:b1 + 29, a0 + 65:a1 + 65]
    shot[b0:b1 - 12, a0:a1] = shot[b0 + HEX:b1 - 12 + HEX, a0:a1].copy()
    return Image.fromarray(shot), Image.fromarray(knight, "RGBA")


def on_map(x, y):
    """A point of the painting on the screen."""
    x0, y0, x1, y1 = MAP
    a0, b0, a1, b1 = WINDOW
    return a0 + (x - x0) / (x1 - x0) * (a1 - a0), b0 + (y - y0) / (y1 - y0) * (b1 - b0)


def words(img, x, y, text, colour, size=16):
    """The machine's 16-dot characters: whole pixels, never smoothed."""
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    d.text((x, y), text, font=ImageFont.truetype(FONTS + "msgothic.ttc", size), fill=tuple(17 * v for v in PALETTE[colour]))


def framed(d, box, inside=None):
    x0, y0, x1, y1 = box
    for k, colour in ((5, 2), (4, 15), (3, 13), (2, 5), (1, 3)):
        d.rectangle([x0 - k, y0 - k, x1 + k - 1, y1 + k - 1], outline=tuple(17 * v for v in PALETTE[colour]))
    if inside is not None:
        d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=tuple(17 * v for v in PALETTE[inside]))


@lru_cache
def board(made_up):
    """The game's screen without what moves in it."""
    scene, _ = pieces(made_up)
    img = Image.new("RGB", (W, H), (17, 34, 85))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 8):
        for x in range((y // 8) % 2 * 8, W, 16):
            d.point([(x, y), (x + 1, y), (x, y + 1)], fill=(51, 51, 68))
    for box, inside in ((WINDOW, None), (PORTRAIT, None), (FACTS, 1), (TALK, 1)):
        framed(d, box, inside)
    a0, b0, a1, b1 = WINDOW
    img.paste(reduced(scene.crop(MAP).resize((a1 - a0, b1 - b0), Image.LANCZOS)), (a0, b0))
    a0, b0, a1, b1 = PORTRAIT
    face = painting(made_up, "keyart.png").crop((200, 610, 760, 1199))
    img.paste(reduced(ImageOps.fit(face, (a1 - a0, b1 - b0), Image.LANCZOS)), (a0, b0))
    words(img, 14, 8, "BANNERS OF VALOUR", 15)
    words(img, 372, 8, "第12ターン", 5)
    a0, b0 = FACTS[0] + 10, FACTS[1] + 8
    for k, (name, value) in enumerate((("騎士団", ""), ("兵力", "340"), ("士気", " 85"), ("移動", "  4"), ("軍資金", "1200"))):
        words(img, a0, b0 + 24 * k, name, 15 if k == 0 else 11)
        words(img, FACTS[2] - 10 - 8 * len(value), b0 + 24 * k, value, 5)
    return img


def cursor_at(p):
    """The hex the cursor is on, p frames into the play, by the keys the clip presses: how far along the path."""
    return sum(1 for name, f in moves() if name != "return" and p >= f + 2)


def moves():
    return sorted((name, (f - L.PLAY) % L.LENGTH) for name, f in L.MOVES)


def knight_at(p):
    """Where the knight stands: at each RETURN they ride to the cursor, hex by hex."""
    place = 0.0
    for name, f in moves():
        if name == "return" and p >= f:
            goal = cursor_at(f)
            place = min(goal, place + (p - f - 3) / 14.0) if p > f + 3 else place
    k = min(int(place), len(PATH) - 2)
    t = place - k
    (x0, y0), (x1, y1) = PATH[k], PATH[k + 1]
    return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, t if 0 < t < 1 else 0.0


def play(p, made_up):
    """The game p frames into its play: the cursor steps from hex to hex, the knight follows when it's told to."""
    img = board(made_up).copy()
    d = ImageDraw.Draw(img)
    k = cursor_at(p)
    x, y = PATH[k]
    bright = (p // 8) % 2 == 0
    corner = [on_map(x + dx, y + dy) for dx, dy in ((-43, 0), (-21, -35), (21, -35), (43, 0), (21, 35), (-21, 35), (-43, 0))]
    d.line(corner, fill=(255, 255, 255) if bright else (238, 204, 102), width=3)
    x, y, riding = knight_at(p)
    _, knight = pieces(made_up)
    scale = (WINDOW[2] - WINDOW[0]) / (MAP[2] - MAP[0])
    small = knight.resize((round(knight.width * scale), round(knight.height * scale)), Image.LANCZOS)
    small.putalpha(small.getchannel("A").point(lambda v: 255 if v > 110 else 0))
    colours = reduced(small.convert("RGB"), 14.0)
    sx, sy = on_map(x + KNIGHT_BOX[0] - KNIGHT[0], y + KNIGHT_BOX[1] - KNIGHT[1])
    img.paste(colours, (round(sx), round(sy) - (2 if riding and (p // 3) % 2 else 0)), small.getchannel("A"))
    line = "騎士団は進軍した。" if riding or p > moves()[-1][1] else "どこへ進みますか？"
    words(img, TALK[0] + 12, TALK[1] + 13, line, 5)
    return img


@lru_cache
def title(made_up):
    """The game's title: its key art and its logo, in the machine's colours."""
    art = painting(made_up, "keyart.png").crop((0, 330, 1024, 970)).resize((W, H), Image.LANCZOS)
    img = reduced(art)
    logo = screens_print.made_up(*L.GAME, made_up).logo.convert("RGBA")
    logo = logo.crop(logo.getbbox())
    k = min(400 / logo.width, 150 / logo.height)
    logo = logo.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS)
    solid = logo.getchannel("A").point(lambda v: 255 if v > 120 else 0)
    x, y = W - logo.width - 26, 26
    edge = ImageOps.expand(solid, 8).filter(ImageFilter.MaxFilter(9))
    img.paste((17, 34, 85), (x - 8, y - 8), edge)                      # it stands off the clouds
    img.paste(reduced(logo.convert("RGB"), 18.0), (x, y), solid)
    return img


def title_at(f, made_up):
    img = title(made_up).copy()
    if (f - L.TITLE) % 24 < 17:
        for dx, dy, colour in ((2, 2, 0), (0, 0, 5)):
            words(img, 384 + dx, 350 + dy, "PUSH SPACE KEY", colour, 16)
    return img


def fade(img, k):
    return Image.eval(img, lambda v: round(v * min(1.0, max(0.0, k))))


def picture(f, made_up):
    if f < L.OFF:
        return play(f + L.LENGTH - L.PLAY, made_up)
    if f < L.TITLE:
        return Image.new("RGB", (W, H))
    if f < L.SPACE + 4:
        return fade(title_at(f, made_up), phase(f, L.TITLE, L.TITLE + 6))
    if f < L.PLAY:
        return Image.new("RGB", (W, H))
    return fade(play(f - L.PLAY, made_up), phase(f, L.PLAY, L.PLAY + 5))


def frame(f, made_up):
    """The glass at a frame: the picture as the tube stretches it, the tube's black round it."""
    (w, h), (pw, ph) = L.SCREEN_PX, L.PICTURE_PX
    img = Image.new("RGB", (w, h), (4, 4, 6))
    img.paste(picture(f, made_up).resize((pw, ph), Image.BICUBIC), ((w - pw) // 2, (h - ph) // 2))
    return img
