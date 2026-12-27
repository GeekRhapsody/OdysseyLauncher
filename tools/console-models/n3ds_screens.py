"""What the Nintendo 3DS card's two screens show, frame for frame through the card's clip (its timing is n3ds_layout.py's), for
n3ds_video.py, and its first frame, both screens off, for n3ds_print.py.

The menu, the picked game's picture above its icon, laid out as the real one's with no artwork of Nintendo's; then Powder Peak, a made-up
snowboarding game: the piste from behind the rider above, who carves as the Circle Pad does (n3ds_layout.sway and carve) and leaves two
ramps when A is pressed, and the mountain's piste map below, his place on it. Its horizon, sprites and map are Codex's paintings
(paintings.py: n3ds_peak_*); the titles are the made-up games' own paintings and names. Everything is drawn at the 3DS's own pixels, and
flat: a photograph of a 3DS's screen shows no depth.
"""

import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n3ds_layout as L  # noqa: E402
from ds_lite_screens import PAINTINGS, cut_out, font, part, sized  # noqa: E402

(UW, UH), (LW, LH) = L.SCREEN_PX["upper"], L.SCREEN_PX["lower"]
OFF = ((56, 59, 66), (36, 38, 44))                        # a screen that is off, from its top to its foot
GAMES = (("skylance", "Skylance", "Skylance"), ("whirligig-karts", "Whirligig Karts", "Whirligig Karts"), ("powder-peak", "Powder Peak", "Powder Peak"))
WHITE, NAVY, ORANGE = (255, 255, 255), (18, 44, 92), (255, 138, 24)

HORIZON, FOOT = 92, 212                                   # the rows of the skyline's foot and of the rider's board
SPEED, FAR = 0.15, 15.0                                   # how far he goes a frame, and how far he sees: he is at 1
WIDE, REACH = 165.0, 104.0                                # half the piste's width at him, and how far across it he swings, in pixels
PEAKS = [L.PLAY + 13.5 + 27 * k for k in range(6)]        # the frames his swings are widest: where the gates stand
TRAIL = ((640, 145), (770, 180), (890, 245), (960, 335), (1090, 390), (1235, 440), (1290, 515), (1240, 595), (1140, 670), (1020, 755), (900, 835), (790, 900), (735, 950))
MAP = (1448, 1086)


def gone(f):
    """How far down the piste he is at a frame."""
    t = f - L.PLAY
    return SPEED * (t if t > 16 else t * t / 32 + 0.5 * t)


def bend(d):
    """Where the piste's middle is, d down it."""
    return 70.0 * math.sin(d * 0.21) + 34.0 * math.sin(d * 0.47 + 1.0)


def aloft(f):
    """How high he is over the snow, in pixels."""
    return max(64.0 * 4 * t * (1 - t) if 0 < t < 1 else 0.0 for t in ((f - a) / (b - a) for a, b in L.HOPS))


def put(img, sprite, x, y):
    """A sprite with its foot at (x, y), cut off at the picture's edges."""
    img.paste(sprite, (round(x - sprite.width / 2), round(y - sprite.height)), sprite)


def words(d, x, y, text, size, fill=WHITE, edge=NAVY, wide=2, anchor="mm", face="seguibl.ttf"):
    d.text((x, y), text, font=font(face, size), fill=fill, anchor=anchor, stroke_width=wide, stroke_fill=edge)


class Peak:
    """The game: the piste above, the map below."""

    def __init__(self):
        sky = Image.open(os.path.join(PAINTINGS, "n3ds_peak_horizon.png")).convert("RGB")
        sky = sized(sky, width=UW + 110)
        self.sky = sky.crop((0, sky.height - HORIZON - 1, sky.width, sky.height))
        self.straight, self.right, self.left, self.leap = cut_out("n3ds_peak_rider")
        self.tree, self.red, self.blue, self.ramp = cut_out("n3ds_peak_props")
        self.map = ImageOps.fit(Image.open(os.path.join(PAINTINGS, "n3ds_peak_map.png")).convert("RGB"), (LW, LH), Image.LANCZOS)
        rng = random.Random(7)
        self.things = [(0.6 + k * 0.33, side * (WIDE + 60 + rng.random() * 330), "tree", 190 + rng.random() * 90) for k in range(150) for side in (1, -1)]
        for k, at in enumerate(PEAKS):
            if not any(a - 4 < at < b + 2 for a, b in L.HOPS):
                side = math.copysign(1.0, L.sway(round(at)))
                self.things.append((gone(at) + 1.0, L.sway(round(at)) * REACH + side * 62, "red" if side > 0 else "blue", 104))
        self.things += [(gone(a) + 1.12, L.sway(a) * REACH, "ramp", 50) for a, _ in L.HOPS]
        self.things.sort(reverse=True)
        self.trail = [(x * LW / MAP[0], y * LH / MAP[1]) for x, y in TRAIL]

    def snow(self, img, f, eye, d0):
        """The snow to the horizon: groomed inside the piste, its bands coming nearer."""
        y = np.arange(HORIZON, UH)[:, None]
        z = (FOOT - HORIZON) / np.maximum(y - HORIZON + 0.5, 0.5)
        middle = np.vectorize(bend)(d0 + z)
        x = (np.arange(UW)[None, :] - UW / 2) * z + eye
        on = np.abs(x - middle) < WIDE
        band = (np.floor((d0 + z) * 1.6) % 2) * np.clip(1.4 - z / 9, 0, 1)
        comb = (np.floor((x - middle) / 11) % 2) * np.clip(1.2 - z / 3.0, 0, 1)
        edge = np.clip(1 - np.abs(np.abs(x - middle) - WIDE) / 5.0, 0, 1)
        light = np.where(on, 1.0 - 0.045 * band - 0.03 * comb, 0.90 - 0.05 * band)
        tint = np.dstack([light * 247, (0.35 + 0.65 * light) * 251, light * 0 + 255]) * (1 - 0.35 * edge[..., None]) + 0.35 * edge[..., None] * np.array((90, 140, 214))
        haze = np.clip(z / 22.0, 0, 1)[..., None] * 0.55
        rows = tint * (1 - haze) + np.array((196, 220, 248)) * haze
        img.paste(Image.fromarray(np.clip(np.broadcast_to(rows, (UH - HORIZON, UW, 3)), 0, 255).astype(np.uint8)), (0, HORIZON))

    def seen(self, f, thing, eye, d0):
        """Where a thing on the snow shows: its foot, its size, or None."""
        d, across, _, tall = thing
        z = d - d0
        if not 0.45 < z < FAR:
            return None
        k = 1.0 / z
        return UW / 2 + (bend(d) + across - eye) * k, HORIZON + (FOOT - HORIZON) * k, max(2, tall * k)

    def upper(self, f):
        d0, x0 = gone(f), L.sway(f) * REACH
        eye = bend(d0 + 1.0) + 0.62 * x0
        img = Image.new("RGB", (UW, UH), WHITE)
        img.paste(self.sky, (round((UW - self.sky.width) / 2 - max(-54, min(54, eye * 0.2))), HORIZON - self.sky.height + 1))
        self.snow(img, f, eye, d0)
        d, stood = ImageDraw.Draw(img), False
        sprites = dict(tree=self.tree, red=self.red, blue=self.blue, ramp=self.ramp)
        for thing in self.things:
            if not stood and thing[0] - d0 < 1.0:
                stood = True
                self.rider(img, d, f, UW / 2 + 0.38 * x0)
            place = self.seen(f, thing, eye, d0)
            if place and -120 < place[0] < UW + 120:
                sprite = sized(sprites[thing[2]], place[2])
                if thing[0] - d0 > FAR - 2:                                     # they come up out of the haze
                    sprite.putalpha(sprite.getchannel("A").point(lambda v: round(v * (FAR - thing[0] + d0) / 2)))
                put(img, sprite, place[0], place[1])
        self.line(img, eye, d0)
        self.score(d, f)
        return img

    def rider(self, img, d, f, x):
        lean, high = L.carve(f), aloft(f)
        sprite = self.leap if high > 6 else self.right if lean > 0.3 else self.left if lean < -0.3 else self.straight
        y = FOOT + 8
        d.ellipse([x - 30 + high * 0.1, y - 9, x + 30 - high * 0.1, y - 1], fill=(168, 190, 224))
        put(img, sized(sprite, 98 if sprite is self.leap else 92), x, y - high)
        if abs(lean) > 0.3 and high <= 6:                                       # snow off the board's edge
            rng = random.Random(f)
            for _ in range(46):
                t = rng.random()
                px, py, r = x - math.copysign(18 + 62 * t, lean), y - 4 - 46 * t * rng.random(), 1.0 + 3.4 * (1 - t) * rng.random()
                d.ellipse([px - r, py - r, px + r, py + r], fill=(255, 255, 255) if rng.random() < 0.7 else (206, 224, 246))

    def line(self, img, eye, d0):
        """The finish: a chequered banner over two posts."""
        d = gone(L.FINISH) + 1.0
        z = d - d0
        if not 0.5 < z < FAR:
            return
        k, dr = 1.0 / z, ImageDraw.Draw(img)
        x0, x1 = (UW / 2 + (bend(d) + s * WIDE - eye) * k for s in (-1, 1))
        y, top, deep = HORIZON + (FOOT - HORIZON) * k, 190 * k, 44 * k
        for x in (x0, x1):
            dr.rectangle([x - 4 * k, y - top, x + 4 * k, y], fill=(206, 40, 44))
        size = max(1.0, deep / 2)
        for a in range(2):
            for b in range(int((x1 - x0) / size) + 1):
                dr.rectangle([x0 + b * size, y - top + a * size, min(x1, x0 + (b + 1) * size), y - top + (a + 1) * size], fill=(24, 26, 34) if (a + b) % 2 else WHITE)

    def passed(self, f):
        return sum(1 for d, _, kind, _ in self.things if kind in ("red", "blue") and d - 1.0 <= gone(f))

    def score(self, d, f):
        total = self.passed(10 ** 4)
        time = 41.0 + (min(f, L.FINISH) - L.PLAY) / L.FPS
        words(d, 12, 18, f"0:{time:05.2f}", 19, anchor="lm")
        words(d, UW - 12, 18, f"GATES {self.passed(f)}/{total}", 16, anchor="rm")
        words(d, UW - 12, UH - 16, f"{round(58 + 24 * part(f, L.PLAY, L.PLAY + 40) + 7 * math.sin(f / 9))} km/h", 16, anchor="rm")
        for k, (a, b) in enumerate(L.HOPS):
            if a + 6 <= f < b + 10:
                words(d, UW / 2, 42, ("INDY GRAB +400", "BIG AIR +650")[k], 24, (255, 224, 70), wide=3)
        if f >= L.FINISH:
            words(d, UW / 2, 66, "FINISH!", 42, ORANGE, WHITE, 4)

    def along(self, t):
        """A place on the map's trail, 0 to 1 down it."""
        spans = [math.dist(a, b) for a, b in zip(self.trail, self.trail[1:])]
        left = t * sum(spans)
        for (a, b), long in zip(zip(self.trail, self.trail[1:]), spans):
            if left <= long:
                return a[0] + (b[0] - a[0]) * left / long, a[1] + (b[1] - a[1]) * left / long
            left -= long
        return self.trail[-1]

    def lower(self, f):
        img = self.map.copy()
        d, t = ImageDraw.Draw(img), 0.06 + 0.94 * min(1.0, gone(f) / gone(L.FINISH))
        dots = [self.along(k / 90) for k in range(91)]
        d.line(dots, fill=(26, 74, 150), width=7, joint="curve")
        d.line(dots, fill=(120, 190, 255), width=3, joint="curve")
        d.line([self.along(t * k / 60) for k in range(61)], fill=ORANGE, width=5, joint="curve")
        x, y = self.along(1.0)
        d.line([(x, y), (x, y - 20)], fill=(40, 42, 50), width=2)
        for a in range(4):
            for b in range(3):
                d.rectangle([x + 1 + a * 4, y - 20 + b * 4, x + 4 + a * 4, y - 17 + b * 4], fill=(24, 26, 34) if (a + b) % 2 else WHITE)
        x, y = self.along(t)
        r = 7 + 1.5 * math.sin(f / 3)
        d.ellipse([x - r - 2, y - r - 2, x + r + 2, y + r + 2], fill=WHITE)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(226, 44, 40))
        d.rounded_rectangle([8, 8, 118, 50], 6, fill=NAVY)
        d.text((16, 20), "GLACIER RUN", font=font("segoeuib.ttf", 13), fill=WHITE, anchor="lm")
        d.text((16, 38), f"{2840 - round(1210 * (t - 0.06) / 0.94)} m", font=font("seguibl.ttf", 15), fill=(255, 208, 70), anchor="lm")
        return img


class Screens:
    """Every frame of the video."""

    def __init__(self, made_up):
        folder = os.path.join(made_up, "library", "media", "n64", "logos")
        self.keys = [Image.open(os.path.join(made_up, "paintings", name, "keyart.png")).convert("RGB") for name, _, _ in GAMES]
        self.logos = [Image.open(os.path.join(folder, f"{logo} (Europe).png")).convert("RGBA") for _, _, logo in GAMES]
        self.peak = Peak()

    @staticmethod
    def off(size):
        column = Image.new("RGB", (1, size[1]))
        for y in range(size[1]):
            column.putpixel((0, y), tuple(round(a + (b - a) * y / (size[1] - 1)) for a, b in zip(*OFF)))
        return column.resize(size)

    @staticmethod
    def paper(size):
        column = np.linspace(0, 1, size[1])[:, None, None] * np.array((-30, -22, -12)) + np.array((250, 251, 253))
        return Image.fromarray(np.broadcast_to(column, (size[1], size[0], 3)).astype(np.uint8))

    def menu(self, f):
        """The menu: the picked game's picture above, the games' icons below, a frame round the picked one."""
        picked = sum(1 for at in L.PICKS if f >= at)
        slide = picked - (1 - L.ease((f - L.PICKS[picked - 1]) / 6) if picked else 0)
        upper, lower = self.paper((UW, UH)), self.paper((LW, LH))
        d = ImageDraw.Draw(upper)
        d.rectangle([0, 0, UW, 21], fill=(70, 78, 92))
        d.text((10, 10), "Odyssey", font=font("segoeuib.ttf", 13), fill=WHITE, anchor="lm")
        d.text((UW - 44, 10), "09:41", font=font("segoeuib.ttf", 13), fill=WHITE, anchor="rm")
        d.rectangle([UW - 34, 5, UW - 12, 16], outline=WHITE, width=1)
        d.rectangle([UW - 32, 7, UW - 17, 14], fill=(110, 214, 255))
        art = ImageOps.fit(self.keys[picked], (272, 162), Image.LANCZOS, centering=(0.5, 0.4))
        y = 128 + 3 * math.sin(f / 9)
        d.rounded_rectangle([UW / 2 - 140, y - 85, UW / 2 + 140, y + 85], 8, fill=WHITE, outline=(176, 186, 204), width=2)
        upper.paste(art, (UW // 2 - 136, round(y) - 81))
        d = ImageDraw.Draw(lower)
        for k in range(6):
            d.ellipse([22 + k * 50, 8, 42 + k * 50, 28], fill=((255, 178, 60), (120, 200, 90), (90, 170, 240), (240, 120, 120), (170, 140, 230), (90, 200, 200))[k])
        d.rounded_rectangle([40, 38, 280, 86], 10, fill=WHITE, outline=(190, 200, 216), width=2)
        d.text((LW / 2, 62), GAMES[picked][1], font=font("segoeuib.ttf", 20), fill=(60, 66, 80), anchor="mm")
        middle = lambda k: LW / 2 + (k - 1) * 98  # noqa: E731
        for k, art in enumerate(self.keys):
            x = middle(k)
            d.rounded_rectangle([x - 41, 105, x + 41, 187], 12, fill=WHITE, outline=(196, 204, 220), width=2)
            lower.paste(ImageOps.fit(art, (68, 68), Image.LANCZOS, centering=(0.55, 0.4)), (round(x) - 34, 112))
        x, grow = middle(max(0.0, slide)), 5 if f >= L.OPEN_GAME else 0
        d.rounded_rectangle([x - 46 - grow, 100 - grow, x + 46 + grow, 192 + grow], 15, outline=(38, 196, 178), width=6)
        d.rectangle([0, 206, LW, LH], fill=(226, 232, 242))
        d.text((LW / 2, 223), "A   Open", font=font("segoeuib.ttf", 17), fill=(70, 78, 92), anchor="mm")
        return upper, lower

    def title(self, f):
        """The game's title: its painting and name above, PRESS A over the mountain below."""
        w, h = self.keys[2].size
        upper = ImageOps.fit(self.keys[2], (UW, UH), Image.LANCZOS, centering=(0.4, 0.4))
        logo = sized(self.logos[2], width=190)
        upper.paste(logo, (UW - 200, UH - logo.height - 10), logo)
        lower = ImageEnhance.Brightness(self.peak.map).enhance(0.72)
        d = ImageDraw.Draw(lower)
        down = 2 if f >= L.START else 0
        d.rounded_rectangle([62, 100 + down, 258, 142 + down], 14, fill=(255, 186, 80) if down else ORANGE, outline=WHITE, width=3)
        words(d, LW / 2, 120 + down, "PRESS A TO RIDE", 19, edge=(150, 66, 6), wide=1)
        return upper, lower

    def shown(self, f):
        """The two screens at a frame, before their fades."""
        if f < L.MENU:
            return self.paper((UW, UH)), self.paper((LW, LH))
        return self.menu(f) if f < L.TITLE else self.title(f) if f < L.PLAY else (self.peak.upper(f), self.peak.lower(f))

    def frame(self, f):
        dark = [self.off((UW, UH)), self.off((LW, LH))]
        lit = dark if not L.ON <= f < L.OFF else self.shown(f)
        glow = min(part(f, L.ON - 1, L.ON + 4), 1 - part(f, L.OFF - 3, L.OFF))
        white = max(1 - abs(f - g + 0.5) / 4 for g in (L.TITLE, L.PLAY))                      # a flash of white between the game's screens
        picture = Image.new("RGB", L.VIDEO[0], (30, 31, 35))
        for screen, off, (x, y, w, h) in zip(lit, dark, L.VIDEO[1:]):
            if white > 0:
                screen = Image.blend(screen, Image.new("RGB", screen.size, "white"), white)
            if 0 < glow < 1:
                screen = Image.blend(off, screen, glow)
            picture.paste(screen.resize((w, h), Image.NEAREST), (x, y))
        return picture
