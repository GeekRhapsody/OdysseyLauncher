"""The Desktop Apps card's screen, for its still (desktop_print.py) and its video (desktop_video.py); desktop_layout.py
has the layout, in the screen's units, and the clip's timing.

Everything on it is the card's own: a wallpaper of ridges at sunset, six shortcuts (a game, notes, music, photos, a
folder, a browser), each picture with a shortcut's arrow at its corner, a floating bar with a few apps and the clock, and
the first made-up game, Odyssey, in its window: its title, then its play, the ship steered by the keys the clip presses
and each shot hitting its asteroid. No real system's wallpaper, icons or marks.
"""

import math
import os
import random
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desktop_layout as L  # noqa: E402
from windows_pc_print import ARROW, FONTS, gradient, phase, smooth  # noqa: E402

SW, SH = L.SCREEN
K = L.VIDEO_PX[0] / SW * 2                         # pixels a unit while drawing: twice the video's, then resampled
SIZE = (L.VIDEO_PX[0] * 2, L.VIDEO_PX[1] * 2)
WHITE = (250, 248, 246)
INK = (30, 34, 52)


@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(FONTS + name, max(1, round(size * K)))


def px(*values):
    return [v * K for v in values]


def wide(units):
    return max(1, round(units * K))


def mixed(a, b, t):
    """Between two colours, for t an array."""
    return np.array(a, float) + (np.array(b, float) - np.array(a, float)) * t[..., None]


# ---- The desktop -----------------------------------------------------------------------------------------------------

@lru_cache(None)
def wallpaper():
    """Ridges at sunset: a sky from plum to gold round a low sun on the right, five ridges, each darker and nearer."""
    w, h = SIZE
    xs, ys = np.meshgrid(np.arange(w) / w, np.arange(h) / h)
    sun = (0.70, 0.47)
    far = np.hypot((xs - sun[0]) * 1.5, ys - sun[1])
    sky = mixed((255, 206, 122), (238, 112, 84), np.clip(far / 0.42, 0, 1))
    deep = np.clip((far - 0.36) / 0.75, 0, 1)
    sky = sky + (np.array((86, 38, 92), float) - sky) * deep[..., None]
    disc = np.clip((0.085 - np.hypot((xs - sun[0]) * 1.5, ys - sun[1])) * h / 3, 0, 1)
    sky = sky + (np.array((255, 243, 208), float) - sky) * disc[..., None]
    ridges = [(0.56, 0.050, (222, 104, 92), 1.0), (0.64, 0.060, (178, 70, 88), 2.3), (0.73, 0.055, (126, 48, 84), 4.1),
              (0.83, 0.060, (82, 34, 72), 5.2), (0.93, 0.045, (48, 24, 54), 0.4)]
    for base, swing, colour, seed in ridges:
        line = base + swing * (0.6 * np.sin(xs[0] * 5.1 + seed * 2) + 0.3 * np.sin(xs[0] * 11.7 + seed * 5)
                               + 0.13 * np.sin(xs[0] * 27.0 + seed * 3))
        cover = np.clip((ys - line) * h / 2, 0, 1)
        haze = np.clip(1 - (ys - line) / 0.16, 0, 1) * 0.28 * np.exp(-((xs - sun[0]) / 0.42) ** 2)
        tone = mixed(colour, (255, 168, 112), haze)
        sky = sky + (tone - sky) * cover[..., None]
    return Image.fromarray(np.uint8(np.clip(sky, 0, 255))).convert("RGBA")


def _tile(d, s, top, bottom, img):
    """A rounded tile graded from top to bottom."""
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([s * 0.03, s * 0.03, s * 0.97, s * 0.97], radius=s * 0.22, fill=255)
    img.paste(gradient((s, s), [(0.0, top), (1.0, bottom)]), (0, 0), mask)
    return mask


@lru_cache(None)
def picture(name):
    """An app's picture, 512 pixels square."""
    s = 512
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def at(*points):
        return [(x * s, y * s) for x, y in points]
    if name == "game":
        mask = _tile(d, s, (44, 26, 104), (104, 48, 156), img)
        art = img.copy()
        a = ImageDraw.Draw(art)
        a.ellipse([s * 0.40, s * 0.36, s * 1.10, s * 1.06], fill=(240, 120, 58))
        a.ellipse([s * 0.44, s * 0.38, s * 0.98, s * 0.90], fill=(250, 158, 88))
        for x, y, r in ((0.2, 0.2, 9), (0.45, 0.16, 6), (0.8, 0.2, 8), (0.16, 0.78, 7), (0.32, 0.9, 5)):
            a.ellipse([x * s - r, y * s - r, x * s + r, y * s + r], fill=WHITE)
        ship(a, s * 0.44, s * 0.50, s * 0.0155, 1.0)
        img.paste(art, (0, 0), mask)
    elif name == "notes":
        _tile(d, s, (255, 226, 112), (250, 190, 52), img)
        d.rounded_rectangle([s * 0.22, s * 0.17, s * 0.78, s * 0.83], radius=s * 0.05, fill=WHITE)
        for k in range(4):
            d.rounded_rectangle([s * 0.31, s * (0.30 + 0.125 * k), s * (0.69 if k < 3 else 0.52), s * (0.345 + 0.125 * k)],
                                radius=s * 0.02, fill=(122, 126, 142))
    elif name == "music":
        _tile(d, s, (38, 196, 178), (12, 128, 146), img)
        for x, y in ((0.35, 0.70), (0.67, 0.63)):
            d.ellipse([s * (x - 0.115), s * (y - 0.09), s * (x + 0.115), s * (y + 0.09)], fill=WHITE)
        d.rectangle([s * 0.41, s * 0.29, s * 0.465, s * 0.70], fill=WHITE)
        d.rectangle([s * 0.73, s * 0.22, s * 0.785, s * 0.63], fill=WHITE)
        d.polygon(at((0.41, 0.29), (0.785, 0.21), (0.785, 0.34), (0.41, 0.42)), fill=WHITE)
    elif name == "photos":
        mask = _tile(d, s, (120, 204, 250), (206, 236, 252), img)
        art = img.copy()
        a = ImageDraw.Draw(art)
        a.ellipse([s * 0.62, s * 0.16, s * 0.82, s * 0.36], fill=(255, 214, 82))
        a.polygon(at((0.0, 0.80), (0.34, 0.34), (0.72, 0.86), (0.72, 1.0), (0.0, 1.0)), fill=(56, 128, 92))
        a.polygon(at((0.38, 0.90), (0.68, 0.52), (1.0, 0.86), (1.0, 1.0), (0.38, 1.0)), fill=(92, 170, 108))
        img.paste(art, (0, 0), mask)
    elif name == "folder":
        d.rounded_rectangle([s * 0.05, s * 0.15, s * 0.50, s * 0.60], radius=s * 0.06, fill=(222, 150, 40))
        d.rounded_rectangle([s * 0.05, s * 0.23, s * 0.95, s * 0.86], radius=s * 0.06, fill=(232, 164, 48))
        d.rounded_rectangle([s * 0.13, s * 0.29, s * 0.87, s * 0.62], radius=s * 0.03, fill=WHITE)
        d.rounded_rectangle([s * 0.05, s * 0.38, s * 0.95, s * 0.88], radius=s * 0.06, fill=(255, 206, 92))
    else:
        d.ellipse([s * 0.05, s * 0.05, s * 0.95, s * 0.95], fill=(38, 112, 232))
        d.ellipse([s * 0.11, s * 0.08, s * 0.83, s * 0.80], fill=(74, 152, 250))
        for box in ([0.05, 0.05, 0.95, 0.95], [0.29, 0.05, 0.71, 0.95]):
            d.ellipse([v * s for v in box], outline=WHITE, width=round(s * 0.045))
        d.line(at((0.06, 0.5), (0.94, 0.5)), fill=WHITE, width=round(s * 0.045))
        for y in (0.27, 0.73):
            d.line(at((0.13, y), (0.87, y)), fill=WHITE, width=round(s * 0.04))
    return img


@lru_cache(None)
def shortcut(name):
    """A shortcut's picture with its arrow at the lower left, and the soft shadow under both."""
    s = 512
    img = picture(name).copy()
    d = ImageDraw.Draw(img)
    b, e = s * 0.40, s * 0.03
    d.rounded_rectangle([e, s - e - b, e + b, s - e], radius=b * 0.16, fill=WHITE, outline=(70, 74, 92), width=6)
    x0, y0 = e, s - e - b
    d.line([(x0 + b * 0.24, y0 + b * 0.82), (x0 + b * 0.27, y0 + b * 0.60), (x0 + b * 0.40, y0 + b * 0.46),
            (x0 + b * 0.60, y0 + b * 0.42)], fill=(28, 82, 200), width=round(b * 0.17), joint="curve")
    d.polygon([(x0 + b * 0.54, y0 + b * 0.14), (x0 + b * 0.90, y0 + b * 0.43), (x0 + b * 0.54, y0 + b * 0.72)],
              fill=(28, 82, 200))
    return img


def placed(img, picture_, cx, cy, side, shadow=0):
    """A picture laid on img, side units across, its middle at (cx, cy)."""
    n = wide(side)
    small = picture_.resize((n, n), Image.LANCZOS)
    x, y = round(cx * K - n / 2), round(cy * K - n / 2)
    if shadow:
        pad = wide(shadow * 3)
        soft = Image.new("L", (n + 2 * pad, n + 2 * pad), 0)
        soft.paste(small.getchannel("A").point(lambda v: v * 0.55), (pad, pad + wide(shadow * 0.6)))
        dark = Image.new("RGBA", soft.size, (20, 8, 30, 0))
        dark.putalpha(soft.filter(ImageFilter.GaussianBlur(wide(shadow))))
        left, top = max(0, pad - x), max(0, pad - y)                       # a shadow can start off the screen
        img.alpha_composite(dark.crop((left, top, *dark.size)), (x - pad + left, y - pad + top))
    img.alpha_composite(small, (x, y))


def shaded_text(img, words, x, y, size):
    """A label with a soft shadow, as desktops draw them over a wallpaper."""
    layer = Image.new("RGBA", (wide(260), wide(70)), (20, 8, 30, 0))
    d, middle = ImageDraw.Draw(layer), (layer.width / 2, layer.height / 2)
    d.text((middle[0], middle[1] + K * 1.5), words, font=font("seguisb.ttf", size), fill=(20, 8, 30, 230), anchor="mm")
    layer = layer.filter(ImageFilter.GaussianBlur(K * 2.2))
    ImageDraw.Draw(layer).text(middle, words, font=font("seguisb.ttf", size), fill=WHITE, anchor="mm")
    left = max(0, round(layer.width / 2 - x * K))
    img.alpha_composite(layer.crop((left, 0, *layer.size)), (round(x * K - layer.width / 2) + left,
                                                              round(y * K - layer.height / 2)))


@lru_cache(None)
def desktop(chosen=0.0, running=False):
    """The desktop: chosen, how strongly the game's shortcut is lit (hovered, then selected); running, the game's mark on
    the bar."""
    img = wallpaper().copy()
    half = L.ICON / 2
    if chosen:
        x, y = L.SHORTCUTS[0][2]
        lit = Image.new("RGBA", SIZE, (0, 0, 0, 0))
        ImageDraw.Draw(lit).rounded_rectangle(px(x - half - 14, y - half - 12, x + half + 14, y + half + 54), radius=wide(14),
                                              fill=(255, 255, 255, round(105 * chosen)),
                                              outline=(255, 255, 255, round(190 * chosen)), width=wide(2))
        img.alpha_composite(lit)
    for name, label, (x, y) in L.SHORTCUTS:
        placed(img, shortcut(name), x, y, L.ICON, shadow=6)
        shaded_text(img, label, x, y + half + 25, 32)
    bar = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    d = ImageDraw.Draw(bar)
    d.rounded_rectangle(px(452, 716, 748, 788), radius=wide(20), fill=(36, 18, 46, 190), outline=(255, 220, 200, 70),
                        width=wide(1.5))
    d.rounded_rectangle(px(1052, 722, 1184, 782), radius=wide(20), fill=(36, 18, 46, 190))
    img.alpha_composite(bar)
    for k, name in enumerate(("game", "folder", "browser", "music")):
        placed(img, picture(name), 492 + 72 * k, 750, 52)
    d = ImageDraw.Draw(img)
    if running:
        d.rounded_rectangle(px(480, 780, 504, 785), radius=wide(2.5), fill=(255, 206, 122))
    d.text(px(1118, 751), "18:42", font=font("seguisb.ttf", 32), fill=WHITE, anchor="mm")
    return img


def pointer(img, x, y):
    """The pointer, its tip at (x, y), twice a desktop's usual size so that it's seen in the grid."""
    points = [((x + a * 2.1) * K, (y + b * 2.1) * K) for a, b in ARROW]
    d = ImageDraw.Draw(img)
    d.polygon(points, fill=(255, 255, 255))
    d.line(points + points[:2], fill=(24, 20, 34), width=wide(3.4), joint="curve")


# ---- The game: Odyssey -----------------------------------------------------------------------------------------------

GW, GH = L.WINDOW[2] - L.WINDOW[0], L.WINDOW[3] - L.WINDOW[1] - L.BAR       # its picture, in the screen's units
SPEED, REACH = 34.0, 9                          # a bolt's units a frame, and the frames it takes to hit
NOSE = 66.0


def ship(d, x, y, s, burn):
    """The ship, pointing right, its middle at (x, y), s pixels to a unit of its drawing (32 long); burn, its flame."""
    def at(*points):
        return [(x + a * s, y + b * s) for a, b in points]
    d.polygon(at((-9, -4), (-9 - 13 * burn, 0), (-9, 4)), fill=(255, 158, 44))
    d.polygon(at((-9, -2.2), (-9 - 7.5 * burn, 0), (-9, 2.2)), fill=(255, 238, 170))
    d.polygon(at((3, -3), (-12, -14), (-8, -2)), fill=(196, 202, 226))
    d.polygon(at((3, 3), (-12, 14), (-8, 2)), fill=(150, 156, 188))
    d.polygon(at((17, 0), (4, -5), (-10, -4.4), (-7, 0), (-10, 4.4), (4, 5)), fill=(250, 250, 255))
    d.polygon(at((17, 0), (-7, 0), (-10, 4.4), (4, 5)), fill=(206, 210, 230))
    d.polygon(at((9, -1.2), (3, -3.2), (-1, -2.4), (0, -0.4)), fill=(56, 178, 226))


class Odyssey:
    """The game's picture at each frame of the clip."""

    def __init__(self):
        rng = random.Random(11)
        self.stars = [(rng.random() * GW, rng.random() * GH, layer) for layer in (0, 0, 0, 1, 1, 2) for _ in range(20)]
        self.path = self._steer()
        self.rocks = [self._rock(shot, k, rng) for k, shot in enumerate(L.SHOTS)]
        self.sky = self._sky()

    @staticmethod
    def _steer():
        """The ship's place at each frame, from the keys held: it gathers speed and coasts to a stop."""
        held = lambda name, f: any(a <= f < b for a, b in L.STEER[name])   # noqa: E731
        x, y, vx, vy, out = 170.0, GH * 0.60, 0.0, 0.0, []
        for f in range(L.LENGTH + 1):
            if f >= L.PLAY[0]:
                vy += ((11.0 if held("down", f) else 0.0) - (11.0 if held("up", f) else 0.0) - vy) * 0.22
                vx += ((7.0 if held("right", f) else (170.0 - x) * 0.05) - vx) * 0.2
                x, y = x + vx, y + vy
            out.append((x, y, vy))
        return out

    def _rock(self, shot, k, rng):
        """An asteroid that is where shot's bolt is when it hits."""
        x, y, _ = self.path[shot]
        corners = [(2 * math.pi * j / 9, rng.uniform(0.82, 1.12)) for j in range(9)]
        return dict(hit=shot + REACH, x=x + NOSE + SPEED * REACH, y=y, vx=-rng.uniform(6.5, 8.5), vy=rng.uniform(-0.9, 0.9),
                    r=rng.uniform(38, 54), spin=rng.uniform(-0.06, 0.06), corners=corners, points=(100, 150)[k % 2])

    @staticmethod
    def _sky():
        """Deep violet, with soft clouds of magenta and blue; twice as wide as the window, joining end to end."""
        w, h = wide(GW), wide(GH)
        xs, ys = np.meshgrid(np.arange(2 * w) / w, np.arange(h) / h)
        base = mixed((24, 14, 66), (72, 30, 118), ys)
        for cx, cy, r, colour in ((0.35, 0.3, 0.42, (150, 44, 150)), (1.2, 0.75, 0.5, (54, 70, 190)),
                                  (1.75, 0.25, 0.36, (168, 52, 132))):
            gap = np.abs(xs - cx)
            near = np.exp(-((np.minimum(gap, 2 - gap) * 1.4) ** 2 + (ys - cy) ** 2) / (r * r) * 2.2) * 0.55
            base = base + (np.array(colour, float) - base) * near[..., None]
        return Image.fromarray(np.uint8(base))

    def _planet(self, img, f):
        cx, cy, r = GW * 0.80 - 0.42 * f, GH * 0.62, GH * 0.40
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        ring = px(cx - r * 1.75, cy - r * 0.40, cx + r * 1.75, cy + r * 0.40)
        d.arc(ring, 180, 360, fill=(236, 206, 255, 255), width=wide(17))
        ball = Image.new("L", img.size, 0)
        ImageDraw.Draw(ball).ellipse(px(cx - r, cy - r, cx + r, cy + r), fill=255)
        face = Image.new("RGBA", img.size, (226, 98, 48, 255))
        fd = ImageDraw.Draw(face)
        fd.ellipse(px(cx - r * 1.12, cy - r * 1.12, cx + r * 0.80, cy + r * 0.80), fill=(244, 132, 66))
        fd.ellipse(px(cx - r * 1.04, cy - r * 1.06, cx + r * 0.42, cy + r * 0.40), fill=(252, 170, 98))
        bands = Image.new("RGBA", img.size, (0, 0, 0, 0))
        bd = ImageDraw.Draw(bands)
        for y, tall in ((-0.46, 0.14), (-0.02, 0.20), (0.46, 0.13)):
            bd.rectangle(px(cx - r, cy + r * (y - tall / 2), cx + r, cy + r * (y + tall / 2)), fill=(255, 214, 160, 62))
        face.alpha_composite(bands)
        layer.paste(face, (0, 0), ball)
        ImageDraw.Draw(layer).arc(ring, 0, 180, fill=(236, 206, 255, 255), width=wide(17))
        img.paste(layer, (0, 0), layer)

    @staticmethod
    def _asteroid(d, rock, f):
        x, y = rock["x"] + rock["vx"] * (f - rock["hit"]), rock["y"] + rock["vy"] * (f - rock["hit"])
        if x > GW + 90:
            return
        turn, r = rock["spin"] * f, rock["r"]
        ring = [(x + r * k * math.cos(a + turn), y + r * k * math.sin(a + turn)) for a, k in rock["corners"]]
        d.polygon([(a * K, b * K) for a, b in ring], fill=(116, 100, 122))
        lit = [(x + (a - x) * 0.80 - r * 0.13, y + (b - y) * 0.80 - r * 0.15) for a, b in ring]
        d.polygon([(a * K, b * K) for a, b in lit], fill=(176, 158, 172))
        for a, k, s in ((0.6, 0.42, 0.20), (2.9, 0.36, 0.15), (4.6, 0.46, 0.13)):
            cx, cy = x + r * k * math.cos(a + turn) - r * 0.08, y + r * k * math.sin(a + turn) - r * 0.1
            d.ellipse(px(cx - r * s, cy - r * s, cx + r * s, cy + r * s), fill=(132, 114, 136))

    @staticmethod
    def _burst(d, rock, age):
        """An asteroid blown up: a flash, a ring and its pieces flying."""
        x, y, t = rock["x"], rock["y"], age / 15
        if t < 0.45:
            r = rock["r"] * (0.7 + 1.4 * t)
            d.ellipse(px(x - r, y - r, x + r, y + r), fill=(255, 246, 206) if t < 0.2 else (255, 190, 84))
        r = rock["r"] * (0.8 + 2.0 * t)
        d.ellipse(px(x - r, y - r, x + r, y + r), outline=(255, 206, 122), width=wide(11 * (1 - t)))
        for k in range(11):
            a, far = 2.4 * k, rock["r"] * (0.4 + (1.6 + 0.9 * (k % 3)) * t)
            size = (15 - 2 * (k % 4)) * (1 - t)
            cx, cy = x + far * math.cos(a) + rock["vx"] * age * 0.5, y + far * math.sin(a)
            d.ellipse(px(cx - size, cy - size, cx + size, cy + size), fill=((255, 226, 150), (196, 170, 182))[k % 2])

    def _hud(self, d, f):
        score = sum(rock["points"] for rock in self.rocks if rock["hit"] <= f)
        d.text(px(26, 18), "SCORE", font=font("bahnschrift.ttf", 26), fill=(206, 190, 255))
        d.text(px(26, 46), f"{score:05d}", font=font("bahnschrift.ttf", 50), fill=WHITE)
        for k in range(3):
            ship(d, (GW - 160 + 56 * k) * K, 42 * K, 1.35 * K, 0.5)

    def _title(self, img, f):
        """The title over the sky: it slides off as the game starts."""
        away = phase(f, L.START + 2, L.PLAY[0] + 6) ** 2
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        y = GH * 0.30 - away * GH * 0.7
        words, big = "ODYSSEY", font("ariblk.ttf", 142)
        d.text(px(GW / 2 + 5, y + 8), words, font=big, fill=(48, 14, 70, 255), anchor="mm")
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).text(px(GW / 2, y), words, font=big, fill=255, anchor="mm")
        top, bottom = max(0, round((y - 60) * K)), round((y + 60) * K)
        if bottom > top:
            gold = gradient((img.width, bottom - top), [(0.0, (255, 240, 170)), (0.5, (255, 196, 70)), (1.0, (244, 116, 56))])
            whole = Image.new("RGBA", img.size, (244, 116, 56, 255))
            whole.paste(gold, (0, top))
            layer.paste(whole, (0, 0), mask)
        if (f // 9) % 2 == 0 and f < L.START:
            d.text(px(GW / 2, GH * 0.84), "PRESS SPACE", font=font("bahnschrift.ttf", 50), fill=WHITE, anchor="mm")
        img.paste(layer, (0, 0), layer)

    def frame(self, f):
        w, h = wide(GW), wide(GH)
        shift = round(1.2 * f * K) % (2 * w)
        img = Image.new("RGB", (w, h))
        img.paste(self.sky, (-shift, 0))
        img.paste(self.sky, (2 * w - shift, 0))
        d = ImageDraw.Draw(img)
        for x, y, layer in self.stars:
            at, r = (x - f * (1.6, 4.0, 8.0)[layer]) % GW, (2.0, 2.6, 2.8)[layer]
            d.ellipse(px(at - r - 2 * layer, y - r, at + r + 2 * layer, y + r), fill=((176, 164, 226), (226, 220, 250), WHITE)[layer])
        self._planet(img, f)
        d = ImageDraw.Draw(img)
        if f >= L.PLAY[0]:
            for rock in self.rocks:
                if f < rock["hit"]:
                    self._asteroid(d, rock, f)
                elif f < rock["hit"] + 15:
                    self._burst(d, rock, f - rock["hit"])
            for shot in L.SHOTS:
                if shot <= f < shot + REACH:
                    bx, by = self.path[shot][0] + NOSE + SPEED * (f - shot), self.path[shot][1]
                    d.rounded_rectangle(px(bx - 34, by - 7, bx + 24, by + 7), radius=wide(7), fill=(94, 236, 255))
                    d.rounded_rectangle(px(bx - 24, by - 3, bx + 18, by + 3), radius=wide(3), fill=WHITE)
        x, y, _ = self.path[f]
        ship(d, x * K, y * K, 4.0 * K, 1.0 + 0.22 * math.sin(f * 1.9))
        if f >= L.PLAY[0]:
            self._hud(d, f)
        if f < L.PLAY[0] + 8:
            self._title(img, f)
        return img


# ---- The window ------------------------------------------------------------------------------------------------------

def window(content, close_lit):
    """The game's window: its title bar and its picture, its corners rounded."""
    x0, y0, x1, y1 = L.WINDOW
    img = Image.new("RGBA", (wide(x1 - x0), wide(y1 - y0)), (34, 26, 48, 255))
    img.paste(content, (0, wide(L.BAR)))
    d = ImageDraw.Draw(img)
    middle = L.BAR / 2
    placed(img, picture("game"), 28, middle, 32)
    d.text(px(54, middle), "Odyssey", font=font("seguisb.ttf", 25), fill=WHITE, anchor="lm")
    cx = L.CLOSE[0] - x0
    if close_lit:
        d.rectangle(px(cx - 30, 0, x1 - x0, L.BAR), fill=(226, 66, 62))
    d.line(px(cx - 9, middle - 9, cx + 9, middle + 9), fill=WHITE, width=wide(3))
    d.line(px(cx - 9, middle + 9, cx + 9, middle - 9), fill=WHITE, width=wide(3))
    d.rectangle(px(cx - 65, middle - 8, cx - 49, middle + 8), outline=WHITE, width=wide(2.6))
    d.line(px(cx - 122, middle, cx - 104, middle), fill=WHITE, width=wide(3))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=wide(13), fill=255)
    img.putalpha(mask)
    return img


@lru_cache(None)
def window_shadow():
    x0, y0, x1, y1 = L.WINDOW
    soft = Image.new("L", SIZE, 0)
    ImageDraw.Draw(soft).rounded_rectangle(px(x0, y0 + 8, x1, y1 + 10), radius=wide(16), fill=170)
    dark = Image.new("RGBA", SIZE, (20, 6, 30, 0))
    dark.putalpha(soft.filter(ImageFilter.GaussianBlur(wide(14))))
    return dark


def zoomed(img, win, t):
    """The window part of the way (t) from the game's shortcut to its place."""
    x0, y0, x1, y1 = L.WINDOW
    ix, iy = L.SHORTCUTS[0][2]
    scale = 0.12 + 0.88 * t
    cx, cy = ix + ((x0 + x1) / 2 - ix) * t, iy + ((y0 + y1) / 2 - iy) * t
    small = win.resize((max(2, round(win.width * scale)), max(2, round(win.height * scale))), Image.LANCZOS)
    small.putalpha(ImageChops.multiply(small.getchannel("A"), Image.new("L", small.size, round(255 * min(1.0, 0.15 + t * 1.6)))))
    img.alpha_composite(small, (max(0, round(cx * K - small.width / 2)), max(0, round(cy * K - small.height / 2))))


# ---- The frames ------------------------------------------------------------------------------------------------------

def over_game(point):
    """Whether the pointer is on the game's shortcut."""
    x, y = L.SHORTCUTS[0][2]
    return abs(point[0] - x) < L.ICON / 2 + 14 and abs(point[1] - y) < L.ICON / 2 + 30


def frame(f, game):
    """The glass at frame f of the clip."""
    at = L.POINTER.at(f)
    chosen = 1.0 if L.DOUBLE[0] <= f < L.CLOSES[0] else 0.35 if over_game(at) else 0.0
    img = desktop(chosen, L.OPENS[0] <= f < L.CLOSES[1]).copy()
    if L.OPENS[0] <= f < L.CLOSES[1]:
        lit = f > L.POINT_CLOSE[0] and abs(at[0] - L.CLOSE[0]) < 30 and abs(at[1] - L.CLOSE[1]) < 24
        win = window(game.frame(f), lit)
        t = min(smooth(phase(f, *L.OPENS)), 1 - smooth(phase(f, *L.CLOSES)))
        if t >= 1.0:
            img.alpha_composite(window_shadow())
            img.alpha_composite(win, (round(L.WINDOW[0] * K), round(L.WINDOW[1] * K)))
        else:
            zoomed(img, win, t)
    pointer(img, *at)
    return img.convert("RGB").resize(L.VIDEO_PX, Image.LANCZOS)


def still():
    """The desktop with the pointer at rest: the video's first and last frame."""
    return frame(0, None)
