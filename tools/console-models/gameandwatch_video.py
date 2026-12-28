"""The console theme's Game & Watch card's video (godot/themes/console/videos/gameandwatch.mp4): both LCDs through the card's focused clip,
the upper's picture above the lower's, which the launcher plays on the model's `video` material, starting it again each time the clip
loops (A6 Card videos). gameandwatch_print.py takes its first frame, the clock, for the picture the card shows at rest.

An LCD like a real Game & Watch's: every figure is a fixed segment that is on or off, none overlapping another, a faint ghost where it is
off, its shadow on the reflector behind; the colours are printed scenery that never moves. The game ticks (gameandwatch_layout.TICKS). It is
made up: Odyssey, an explorer leaping the rocks a saucer drops, up the ladder to the upper screen and away in a rocket.

Run it from the repo root with the system Python (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/gameandwatch_video.py godot/themes/console/videos/gameandwatch.mp4
"""

import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gameandwatch_layout as L  # noqa: E402
from card_video import encode  # noqa: E402

SIZE = L.VIDEO[1][2:]                                           # one screen, in the video's pixels
WIDE = 53.2                                                     # and its width in millimetres
SS = 4
K = SIZE[0] * SS / WIDE                                         # drawn pixels a millimetre
HIGH = SIZE[1] * SS / K

REFLECTOR, INK, FRAME = (206, 208, 188), (34, 35, 30), (24, 24, 22)
GHOST, SHADOW = 0.075, 0.20
RED, BROWN, GREEN, LEAF, BLUE, ORANGE = (206, 62, 44), (170, 84, 48), (44, 138, 84), (128, 172, 62), (36, 112, 176), (226, 142, 56)


class Sheet:
    """A drawing in the screen's millimetres, x across and y down from its top left."""

    def __init__(self, mode, ground):
        self.img = Image.new(mode, (SIZE[0] * SS, SIZE[1] * SS), ground)
        self.draw = ImageDraw.Draw(self.img)

    def poly(self, points, fill):
        self.draw.polygon([(x * K, y * K) for x, y in points], fill=fill)

    def oval(self, x, y, rx, ry, fill):
        self.draw.ellipse([(x - rx) * K, (y - ry) * K, (x + rx) * K, (y + ry) * K], fill=fill)

    def bar(self, x0, y0, x1, y1, fill, r=0.0):
        self.draw.rounded_rectangle([x0 * K, y0 * K, x1 * K, y1 * K], radius=r * K, fill=fill)

    def limb(self, points, width, fill):
        """A line with round joints and ends."""
        self.draw.line([(x * K, y * K) for x, y in points], fill=fill, width=round(width * K), joint="curve")
        for x, y in points:
            self.oval(x, y, width / 2, width / 2, fill)

    def word(self, text, x, y, size, fill):
        self.draw.text((x * K, y * K), text, font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", round(size * K)), fill=fill, anchor="lm")


# ---- The segments: each a mask ---------------------------------------------------------------------------------------------------

POSES = dict(                                                   # the explorer's arms and legs, from the feet's middle, y up
    stride=([(0.2, 3.5), (1.5, 2.9), (2.2, 3.7)], [(-0.2, 3.5), (-1.5, 2.6)], [(0.4, 1.9), (1.4, 1.2), (1.7, 0.3)], [(-0.4, 1.9), (-1.0, 0.9), (-2.0, 0.6)]),
    step=([(0.2, 3.5), (1.4, 2.4)], [(-0.2, 3.5), (-1.7, 3.0), (-2.1, 3.8)], [(0.4, 1.9), (0.6, 0.3)], [(-0.4, 1.9), (-1.2, 1.2), (-1.0, 0.3)]),
    leap=([(0.2, 3.6), (1.7, 4.3), (2.2, 5.1)], [(-0.2, 3.6), (-1.7, 4.2), (-2.2, 5.0)], [(0.4, 1.9), (1.7, 1.6), (2.2, 0.8)], [(-0.4, 1.9), (-1.4, 1.0), (-2.2, 1.4)]),
    left_up=([(0.3, 3.6), (1.5, 3.9)], [(-0.3, 3.6), (-1.5, 4.6), (-1.5, 5.9)], [(0.5, 1.9), (1.2, 0.3)], [(-0.5, 1.9), (-1.3, 1.6)]),
    right_up=([(0.3, 3.6), (1.5, 4.6), (1.5, 5.9)], [(-0.3, 3.6), (-1.5, 3.9)], [(0.5, 1.9), (1.3, 1.6)], [(-0.5, 1.9), (-1.2, 0.3)]))


def explorer(s, x, y, pose, way=1):
    """The explorer, its feet at (x, y), facing way: a round helmet with its visor left clear, a pack, two arms and two legs."""
    def at(points):
        return [(x + way * px, y - py) for px, py in points]
    for limb in POSES[pose]:
        s.limb(at(limb), 0.85, 255)
    s.bar(x - 1.15, y - 4.1, x + 1.15, y - 1.7, 255, 0.5)
    (px0, _), (px1, _) = at([(-1.95, 0), (-1.45, 0)])
    s.bar(min(px0, px1), y - 4.1, max(px0, px1), y - 2.2, 255, 0.15)
    s.oval(x, y - 6.0, 1.95, 1.85, 0)                           # the gap round the helmet
    s.oval(x, y - 6.0, 1.7, 1.6, 255)
    s.oval(x + way * 0.45, y - 6.0, 1.0, 0.85, 0)
    s.oval(x + way * 0.8, y - 6.0, 0.28, 0.4, 255)


def rock(s, x, y, turn=0.0):
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    at = lambda px, py: (x + px * c - py * n, y + px * n + py * c)  # noqa: E731
    s.poly([at(*p) for p in ((-1.25, -0.2), (-0.8, -0.95), (0.1, -1.2), (0.75, -0.8), (1.25, -0.45), (1.1, 0.45), (0.5, 0.75), (0.05, 1.2), (-0.75, 0.9))], 255)
    s.oval(*at(0.35, -0.2), 0.42, 0.34, 0)


def saucer(s, x, y):
    s.oval(x, y - 0.9, 1.9, 1.7, 255)
    s.oval(x, y + 0.4, 4.1, 1.45, 0)
    s.oval(x, y + 0.5, 3.9, 1.2, 255)
    for k in (-2, 0, 2):
        s.oval(x + k * 1.1, y + 0.5, 0.42, 0.42, 0)


def rocket(s, x, top, k=1.0):
    """A rocket k times 11 mm high, its nose at (x, top)."""
    side = [(0.0, 0.0), (1.1, 1.6), (1.75, 3.6), (1.9, 6.0), (1.6, 8.6)]
    s.poly([(x + a * k, top + b * k) for a, b in side] + [(x - a * k, top + b * k) for a, b in reversed(side)], 255)
    for way in (1, -1):
        s.poly([(x + way * a * k, top + b * k) for a, b in ((2.15, 6.2), (3.5, 8.4), (3.5, 10.8), (1.9, 9.0))], 255)
    s.bar(x - 1.2 * k, top + 9.0 * k, x + 1.2 * k, top + 9.9 * k, 255)
    s.oval(x, top + 4.4 * k, 0.85 * k, 0.85 * k, 0)


DIGITS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def digit_part(s, part, x, y, w=3.0, h=5.6, t=0.6, gap=0.09):
    m = y + h / 2
    across = {"a": y + t / 2, "g": m, "d": y + h - t / 2}
    if part in across:
        c = across[part]
        s.poly([(x + gap + t / 2, c), (x + gap + t, c - t / 2), (x + w - gap - t, c - t / 2), (x + w - gap - t / 2, c), (x + w - gap - t, c + t / 2), (x + gap + t, c + t / 2)], 255)
        return
    c = x + t / 2 if part in "fe" else x + w - t / 2
    y0, y1 = (y + t / 2, m) if part in "fb" else (m, y + h - t / 2)
    s.poly([(c, y0 + gap), (c + t / 2, y0 + gap + t / 2), (c + t / 2, y1 - gap - t / 2), (c, y1 - gap), (c - t / 2, y1 - gap - t / 2), (c - t / 2, y0 + gap + t / 2)], 255)


DIGIT_X = (31.4, 35.2, 41.0, 44.8)                              # the lower screen's four digits, the colon between the pairs
DIGIT_Y = 26.6


def segments():
    """{name: (upper, drawing)}: every segment of the two screens."""
    men = {f"low_{k + 1}": (0, x, 22.9, pose, 1) for k, (x, pose) in enumerate(((8.0, "step"), (14.5, "stride"), (21.0, "step"), (34.0, "step"), (40.6, "stride")))}
    men.update(leap_3=(0, 27.5, 17.4, "leap", 1), climb_1=(0, 48.0, 18.6, "left_up", 1), climb_2=(0, 48.0, 9.4, "right_up", 1), climb_3=(1, 48.0, 32.6, "left_up", 1),
               high_4=(1, 41.0, 22.9, "stride", -1), hop_4=(1, 34.5, 17.4, "leap", -1), high_3=(1, 28.0, 22.9, "step", -1), high_2=(1, 21.5, 22.9, "step", -1),
               high_1=(1, 15.0, 22.9, "step", -1))
    out = {name: (up, lambda s, a=(x, y, pose, way): explorer(s, *a)) for name, (up, x, y, pose, way) in men.items()}
    rocks = dict(drop_a=(0, 44.3, 4.2), drop_b=(0, 44.3, 11.0), roll_4=(0, 36.9, 21.6), roll_3=(0, 30.7, 21.6), roll_2=(0, 24.3, 21.6), roll_1=(0, 17.8, 21.6),
                 fall_1a=(1, 18.2, 10.0), fall_1b=(1, 18.2, 14.6), land_1=(1, 18.1, 21.6), fall_2a=(1, 24.7, 10.0), fall_2b=(1, 24.7, 14.6), land_2=(1, 24.8, 21.6),
                 land_3=(1, 31.2, 21.6), land_4=(1, 37.4, 21.6), fall_3a=(1, 44.8, 10.0), fall_3b=(1, 44.8, 14.6))
    for k, (name, (up, x, y)) in enumerate(rocks.items()):
        out[name] = (up, lambda s, a=(x, y, 55.0 * k): rock(s, *a))
    for k, x in enumerate((20.0, 31.0, 42.5)):
        out[f"saucer_{k + 1}"] = (1, lambda s, a=(x, 4.4): saucer(s, *a))
    out["rocket"] = (1, lambda s: rocket(s, 6.8, 9.8))
    out["flame"] = (1, lambda s: s.poly([(5.7, 20.1), (7.9, 20.1), (8.3, 21.4), (7.5, 21.1), (6.8, 23.0), (6.1, 21.1), (5.3, 21.4)], 255))
    out["away"] = (1, lambda s: rocket(s, 6.8, 1.9, 0.5))
    out["trail"] = (1, lambda s: s.oval(6.8, 8.0, 0.55, 0.65, 255))
    for k, x in enumerate(DIGIT_X):
        for part in "abcdefg":
            out[f"{k}{part}"] = (0, lambda s, a=(part, x, DIGIT_Y): digit_part(s, *a))
    out["colon"] = (0, lambda s: [s.oval(39.6, DIGIT_Y + dy, 0.45, 0.45, 255) for dy in (1.7, 3.9)])
    for name, text, y in (("am", "AM", 27.6), ("pm", "PM", 31.1)):
        out[name] = (0, lambda s, a=(text, 26.2, y, 2.2): s.word(*a, 255))
    out["game_a"] = (0, lambda s: s.word("GAME A", 4.2, 30.7, 2.2, 255))
    return out


# ---- The printed scenery ---------------------------------------------------------------------------------------------------------

def soil(s, x0, x1, y, seed):
    """A band of red ground with paler stones in it."""
    rng = random.Random(seed)
    n = round((x1 - x0) / 2.0)
    top = [(x0 + (x1 - x0) * k / n, y + rng.uniform(-0.15, 0.15)) for k in range(n + 1)]
    s.poly(top + [(x, 2 * y + 1.7 - v) for x, v in reversed(top)], BROWN + (255,))
    for x, v in top[1:-1:2]:
        s.oval(x, y + 0.85, 0.65, 0.26, (222, 150, 104, 255))


def plant(s, x, y, h, colour):
    """A coral-like plant from the ground up."""
    s.limb([(x, y), (x, y - h)], 0.7, colour)
    for way, k in ((1, 0.45), (-1, 0.62)):
        s.limb([(x, y - h * k), (x + way * h * 0.32, y - h * (k + 0.12)), (x + way * h * 0.34, y - h * (k + 0.38))], 0.6, colour)


def planet(s, x, y, r):
    s.oval(x, y, r, r, ORANGE + (255,))
    for dy, w in ((-0.45, 0.8), (0.1, 0.95), (0.55, 0.75)):
        s.bar(x - r * w, y + r * dy - 0.25, x + r * w, y + r * dy + 0.2, (240, 186, 104, 255), 0.2)
    ring = [(x + 1.75 * r * math.cos(a) , y + 0.42 * r * math.sin(a) - 0.22 * r * math.cos(a)) for a in [math.radians(v) for v in range(-200, 21, 10)]]
    front = [(x + 1.75 * r * math.cos(a), y + 0.42 * r * math.sin(a) - 0.22 * r * math.cos(a)) for a in [math.radians(v) for v in range(0, 181, 10)]]
    s.limb([p for p in ring if abs(p[0] - x) > r * 0.98 or p[1] > y], 0.65, BLUE + (255,))
    s.limb(front, 0.65, BLUE + (255,))


def star(s, x, y, r, colour):
    s.poly([(x + (r if k % 2 == 0 else r * 0.3) * math.sin(math.pi * k / 4), y - (r if k % 2 == 0 else r * 0.3) * math.cos(math.pi * k / 4)) for k in range(8)], colour)


def ladder(s, y0, y1):
    for x in (45.9, 50.1):
        s.bar(x - 0.35, y0, x + 0.35, y1, BLUE + (255,))
    for k in range(int((y1 - y0 - 1.5) / 2.6) + 1):
        s.bar(45.9, y0 + 1.0 + 2.6 * k, 50.1, y0 + 1.5 + 2.6 * k, BLUE + (255,))


def scenery(upper):
    s = Sheet("RGBA", (0, 0, 0, 0))
    if upper:
        for x, y, c in ((13.4, 3.4, BLUE), (25.4, 7.6, RED), (36.6, 3.0, BLUE), (50.6, 9.4, RED), (12.4, 11.0, RED), (50.4, 3.0, BLUE)):
            star(s, x, y, 0.95, c + (255,))
        soil(s, 11.6, 43.2, 23.4, 5)
        s.bar(1.6, 23.4, 11.6, 25.0, RED + (255,))              # the launch pad, its legs braced, and the tower beside it
        for x in (2.6, 6.6, 10.6):
            s.bar(x - 0.35, 25.0, x + 0.35, 34.5, RED + (255,))
        for a, b in ((2.6, 6.6), (6.6, 10.6)):
            s.limb([(a, 25.4), (b, 29.6), (a, 33.8)], 0.5, RED + (255,))
        s.bar(1.6, 9.0, 2.4, 23.4, RED + (255,))
        for y in (10.5, 14.5, 18.5, 22.0):
            s.bar(1.6, y, 3.0, y + 0.6, RED + (255,))
        ladder(s, 23.6, 34.5)
        s.poly([(12.6, 34.5), (14.2, 31.6), (17.4, 30.2), (20.8, 31.8), (23.0, 30.8), (26.4, 28.8), (30.2, 30.4), (32.8, 32.6), (36.2, 31.4), (40.0, 32.4), (43.6, 34.5)], LEAF + (255,))
        s.poly([(12.6, 34.5), (17.6, 32.8), (23.6, 33.4), (29.0, 32.0), (35.0, 33.6), (43.6, 34.5)], GREEN + (255,))
        plant(s, 40.6, 32.8, 4.6, GREEN + (255,))
        plant(s, 15.4, 32.0, 4.2, GREEN + (255,))
    else:
        planet(s, 11.2, 7.0, 3.7)
        for x, y, c in ((22.4, 4.0, RED), (32.6, 6.2, BLUE), (38.6, 3.2, RED), (3.4, 12.6, BLUE), (19.6, 11.2, BLUE)):
            star(s, x, y, 0.95, c + (255,))
        soil(s, 1.2, 52.0, 23.4, 9)
        ladder(s, 0.0, 23.3)
        for x, h, c in ((2.7, 6.4, GREEN), (52.0, 5.0, GREEN)):
            plant(s, x, 23.4, h, c + (255,))
        s.poly([(1.0, 25.0), (3.0, 26.8), (8.0, 26.2), (12.6, 27.6), (18.0, 26.0), (22.4, 26.4), (24.0, 25.0)], (142, 66, 44, 255))      # what hangs under the ground
        for x, y in ((14.6, 33.4), (19.2, 33.8), (22.6, 33.2)):
            s.oval(x, y, 2.4, 1.1, LEAF + (255,))
    return s.img


# ---- A screen --------------------------------------------------------------------------------------------------------------------

def moved(mask, dx, dy, soft):
    """A mask's shadow on the reflector, a little behind it."""
    return ImageChops.offset(mask, round(dx * K), round(dy * K)).filter(ImageFilter.GaussianBlur(soft * K))


class Screens:
    def __init__(self):
        self.masks = {}
        ghosts = [np.zeros((SIZE[1] * SS, SIZE[0] * SS), np.uint8) for _ in range(2)]
        for name, (upper, drawing) in segments().items():
            s = Sheet("L", 0)
            drawing(s)
            ink = np.asarray(s.img)
            if name != "trail" and (np.minimum(ghosts[upper], ink) > 128).sum() > 40:
                raise ValueError(f"the segment {name} overlaps another")
            ghosts[upper] = np.maximum(ghosts[upper], ink)
            self.masks[name] = (upper, s.img)
        self.ground = [self.printed(upper, Image.fromarray(ghosts[upper])) for upper in (0, 1)]
        self.edge = self.frame_mask()
        self.kept = {}

    @staticmethod
    def printed(upper, ghosts):
        """The reflector with the printed scenery, its shadow, and every segment's ghost."""
        down = np.linspace(1.03, 0.96, SIZE[1] * SS)[:, None, None]
        ground = Image.fromarray(np.clip(np.array(REFLECTOR) * down * np.ones((1, SIZE[0] * SS, 1)), 0, 255).astype(np.uint8))
        art = scenery(upper)
        for mask, level in ((moved(art.getchannel("A"), 0.45, 0.6, 0.25), 0.20), (ghosts, GHOST)):
            ground.paste(INK, (0, 0), mask.point(lambda v, k=level: round(v * k)))
        ground.paste(art.convert("RGB"), (0, 0), art.getchannel("A").point(lambda v: round(v * 0.94)))
        return ground

    @staticmethod
    def frame_mask():
        """The dark border under the glass."""
        s = Sheet("L", 255)
        s.bar(1.05, 1.35, WIDE - 1.05, HIGH - 1.05, 0, 0.8)
        return s.img.filter(ImageFilter.GaussianBlur(0.06 * K))

    def screen(self, upper, lit):
        key = (upper, lit)
        if key not in self.kept:
            on = Image.new("L", (SIZE[0] * SS, SIZE[1] * SS), 0)
            for name in lit:
                if self.masks[name][0] == upper:
                    on = ImageChops.lighter(on, self.masks[name][1])
            img = self.ground[upper].copy()
            img.paste(INK, (0, 0), moved(on, 0.35, 0.45, 0.18).point(lambda v: round(v * SHADOW)))
            img.paste(INK, (0, 0), on.point(lambda v: round(v * 0.93)))
            img.paste(FRAME, (0, 0), self.edge)
            self.kept[key] = img.resize(SIZE, Image.LANCZOS)
        return self.kept[key]

    def frame(self, f):
        """Both screens at frame f of the clip, as the card's video has them."""
        size, over, under = L.VIDEO
        lit = frozenset(lit_at(f))
        img = Image.new("RGB", size, FRAME)
        img.paste(self.screen(1, lit), over[:2])
        img.paste(self.screen(0, lit), under[:2])
        return img


def number(value, places):
    """A number's segments, its last digits only."""
    return {f"{k}{part}" for k, ch in enumerate(f"{value:4d}") if ch != " " and k >= 4 - places for part in DIGITS[ch]}


def lit_at(f):
    """The segments that are on at frame f."""
    if not L.PRESS <= f < L.SHUT_AT:                            # the clock, its colon blinking each second, the rocket waiting
        clock = {f"{k}{part}" for k, ch in enumerate("1024") for part in DIGITS[ch]}
        return clock | {"am", "low_1", "saucer_2", "rocket"} | ({"colon"} if f % 30 < 15 else set())
    tick = min(len(L.TICKS) - 1, max(0, (f - L.START) // L.TICK))
    if f < L.START:                                             # GAME A is down
        return {"game_a", "rocket"} | number(0, 4)
    place, low, high, saucer_at, state, score = L.TICKS[tick]
    on = {"game_a", f"saucer_{saucer_at}"} | set(low) | set(high) | number(score, 4)
    on |= {"climbs": {"away"}, "stands": {"rocket"}}.get(state, {"rocket"})
    if state == "burns" or (state == "lights" and (f - L.START) % L.TICK < 4):
        on.add("flame")
    if state == "climbs" and (f - L.START) % L.TICK < 4:
        on.add("trail")
    return on | ({place} if place not in ("aboard", "away") else set())


if __name__ == "__main__":
    screens = Screens()
    encode(sys.argv[1], L.VIDEO[0], L.FPS, (screens.frame(f) for f in range(L.LENGTH)), "Game & Watch")
