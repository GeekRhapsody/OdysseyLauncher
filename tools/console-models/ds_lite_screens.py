"""What the DS Lite card's two screens show, frame for frame through the card's clip (its timing is ds_lite_layout.py's), for
ds_lite_video.py, and its first frame, both screens off, for ds_lite_print.py.

The start-up screen; the menu, a calendar and a clock over the game's tile, laid out as the real one's with no artwork of Nintendo's; then
Budling: Sky Garden on two screens, one tall garden. The D-pad walks him, the stylus draws a vine from the lower screen up into the
upper one, A hops him to its leaf and to the island it reaches, where the seed is. The garden's sky and sprites are Codex's paintings
(paintings.py: nds_budling_*); the title is the made-up game's own painting and name. Everything is drawn at the DS's own pixels.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ds_lite_layout as L  # noqa: E402
from dreamcast_print import mask  # noqa: E402

W, H = L.SCREEN_PX
FONTS = "C:/Windows/Fonts/"
PAINTINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "artifacts", "console-paintings")
OFF = ((62, 64, 69), (44, 46, 51))                        # a screen that is off, from its top to its foot
PAPER, RULE, BLUE = (244, 246, 249), (222, 227, 235), (58, 128, 206)
GROUND, ISLAND = H + 146, 128                             # the lower screen's ground and the upper one's island, down the whole garden
LEAF_T = 0.46                                             # the leaf Budling hops to, along the vine
SEED_AT = (229, ISLAND - 19)


def font(name, size):
    return ImageFont.truetype(FONTS + name, size)


def part(f, f0, f1):
    return min(1.0, max(0.0, (f - f0) / (f1 - f0)))


def ease(t):
    return t * t * (3 - 2 * t)


def cut_out(name):
    """A painting's four sprites, cut out of their magenta and cropped."""
    sheet = Image.open(os.path.join(PAINTINGS, name + ".png")).convert("RGB")
    half, out = sheet.width // 2, []
    for k in range(4):
        x, y = k % 2 * half, k // 2 * half
        a = np.asarray(sheet.crop((x + 4, y + 4, x + half - 4, y + half - 4)), dtype=np.float32)
        excess = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]
        alpha = np.clip(1.0 - (excess - 30) / 110.0, 0.0, 1.0)
        spill = np.maximum(0.0, excess)[..., None] * np.array((1.0, 0.0, 1.0), np.float32)                # no magenta left round the edges
        img = Image.fromarray(np.dstack([np.clip(a - spill, 0, 255), alpha * 255]).astype(np.uint8), "RGBA")
        out.append(img.crop(img.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()))
    return out


def sized(img, height=None, width=None):
    k = height / img.height if height else width / img.width
    return img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)


def put(img, sprite, x, y, foot=False):
    """A sprite with its middle at (x, y), or its foot there."""
    img.alpha_composite(sprite, (max(0, round(x - sprite.width / 2)), max(0, round(y - (sprite.height if foot else sprite.height / 2))))) if x > sprite.width / 2 else img.paste(
        sprite, (round(x - sprite.width / 2), round(y - (sprite.height if foot else sprite.height / 2))), sprite)


class Garden:
    """The game: its sky and sprites, and the garden at a frame, both screens tall."""

    def __init__(self):
        self.sky = ImageOps.fit(Image.open(os.path.join(PAINTINGS, "nds_budling_sky.png")).convert("RGB"), (W, 2 * H), Image.LANCZOS).convert("RGBA")
        hero = cut_out("nds_budling_hero")
        self.run, self.leap, self.cheer = [sized(s, 44) for s in hero[:2]], sized(hero[2], 47), sized(hero[3], 52)
        self.isle, self.flower, self.seed, self.leaf = cut_out("nds_budling_props")

    def vine(self, t):
        """The vine's line down the whole garden: the stylus's on the lower screen (0 to 1), then on up to the island (to 1.6)."""
        if t <= 1.0:
            x, y = L.vine(t)
            return x, y + H
        (x0, y0), u = self.vine(1.0), (t - 1.0) / 0.6
        return x0 + 6 * math.sin(math.pi * u) - 8 * u, y0 + (ISLAND - 4 - y0) * u

    def hero(self, f):
        """Budling's picture, and where his feet are."""
        (a, b), (c, d), (e, g), (i, j) = L.WALKS
        hop, big = L.HOPS
        leaf, stops = self.vine(LEAF_T), ((22, GROUND), (88, GROUND), (104, GROUND))
        step = self.run[f // 4 % 2]
        if f < c:
            return (step if a <= f < b else self.run[0]), (22 + 66 * part(f, a, b), GROUND)
        if f < hop:
            return (step if f < d else self.run[0]), (88 + 16 * part(f, c, d), GROUND)
        if f < e:
            t = part(f, hop, hop + 13)
            return (self.leap if t < 1 else self.run[0]), (stops[2][0] + (leaf[0] - stops[2][0]) * t, GROUND + (leaf[1] - 2 - GROUND) * t - 60 * t * (1 - t))
        if f < big:
            return (step if f < g else self.run[0]), (leaf[0] + 8 * part(f, e, g), leaf[1] - 2)
        if f < i:
            t = part(f, big, i - 1)
            return (self.leap if t < 1 else self.run[0]), (leaf[0] + 8 + (190 - leaf[0] - 8) * t, leaf[1] - 2 + (ISLAND - leaf[1] + 2) * t - 90 * t * (1 - t))
        if f < L.SEED:
            return step, (190 + 32 * part(f, i, j), ISLAND)
        return self.cheer, (222, ISLAND - 6 * abs(math.sin(math.pi * (f - L.SEED) / 12)))

    def plant(self, img, f):
        """The line under the stylus, and the vine growing along it: its stem, its leaves, its flower."""
        a, b = L.DRAW
        drawn, grown = part(f, a, b), 1.6 * part(f, a + 6, b + 14)
        d = ImageDraw.Draw(img)
        if a <= f < b + 10:
            for k in range(round(drawn * 26) + 1):
                x, y = self.vine(k / 26)
                d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 250, 190, 255))
        if grown <= 0:
            return
        line = [self.vine(grown * k / 60) for k in range(61)]
        for wide, tone in ((7, (32, 104, 34, 255)), (5, (86, 176, 52, 255)), (2, (160, 222, 90, 255))):
            d.line(line, fill=tone, width=wide, joint="curve")
        for k, t in enumerate((0.14, 0.3, LEAF_T, 0.66, 0.84, 1.08, 1.26, 1.44)):
            size = ease(part(grown, t, t + 0.12)) * (30 if t == LEAF_T else 19)
            if size > 3:
                x, y = self.vine(t)
                left = k % 2 == 0 and t != LEAF_T
                leaf = sized(self.leaf, size).rotate(-68 if left else 68, expand=True, resample=Image.BICUBIC)
                put(img, leaf, x + (-0.55 if left else 0.55) * leaf.width, y - 1)
        bloom = ease(part(f, b + 12, b + 24))
        if bloom > 0.1:
            x, y = self.vine(1.6)
            put(img, sized(self.flower, 40 * bloom).rotate(40 * (1 - bloom), resample=Image.BICUBIC), x - 6, y - 8)

    def frame(self, f):
        img = self.sky.copy()
        put(img, sized(self.isle, width=250), 88, GROUND + 38)
        put(img, sized(self.isle, width=130), 226, ISLAND + 21)
        self.plant(img, f)
        if f < L.SEED:
            put(img, sized(self.seed, 24), SEED_AT[0], SEED_AT[1] + 2.5 * math.sin(f / 5))
        sprite, (x, y) = self.hero(f)
        put(img, sprite, x, y + 2, foot=True)
        d = ImageDraw.Draw(img)
        put(img, sized(self.seed, 18), 16, 17)
        d.text((28, 17), f"{1 if f >= L.SEED else 0} / 8", font=font("seguibl.ttf", 15), fill="white", anchor="lm", stroke_width=2, stroke_fill=(30, 90, 40))
        if f >= L.SEED + 8:
            d.text((W / 2, 56), "SEED FOUND!", font=font("seguibl.ttf", 25), fill=(255, 226, 70), anchor="mm", stroke_width=3, stroke_fill=(40, 96, 40))
        return img.crop((0, 0, W, H)), img.crop((0, H, W, 2 * H))


class Screens:
    """Every frame of the video."""

    def __init__(self, made_up):
        folder = os.path.join(made_up, "paintings", "budling")
        self.key = Image.open(os.path.join(folder, "keyart.png")).convert("RGB")
        self.logo = Image.open(os.path.join(made_up, "library", "media", "n64", "logos", "Budling - Sky Garden (Europe).png")).convert("RGBA")
        self.garden = Garden()
        self.off = Image.new("RGB", (1, H))
        for y in range(H):
            self.off.putpixel((0, y), tuple(round(a + (b - a) * y / (H - 1)) for a, b in zip(*OFF)))
        self.off = self.off.resize((W, H))

    def starting(self):
        """The start-up screen: the console's own name, over a line to touch."""
        upper, lower = Image.new("RGB", (W, H), "white"), Image.new("RGB", (W, H), "white")
        ink = mask("nintendo_ds_lite_logo.svg", 60)
        ink = ink.crop((0, 0, round(ink.width * 0.822), ink.height))                 # NINTENDO DS, without Lite
        ink = ink.resize((168, round(168 * ink.height / ink.width)), Image.LANCZOS)
        upper.paste((92, 94, 100), ((W - ink.width) // 2, 84), ink)
        ImageDraw.Draw(lower).text((W / 2, 150), "Touch the screen to continue", font=font("segoeui.ttf", 13), fill=(120, 122, 130), anchor="mm")
        return upper, lower

    def paper(self):
        img = Image.new("RGB", (W, H), PAPER)
        d = ImageDraw.Draw(img)
        for v in range(0, W, 16):
            d.line([(v, 0), (v, H)], fill=RULE)
            d.line([(0, v), (W, v)], fill=RULE)
        return img

    def menu(self, f):
        """The menu: a clock and a month above, the game's tile and the rest below, the tile picked by the stylus."""
        upper, lower = self.paper(), self.paper()
        d = ImageDraw.Draw(upper)
        d.rectangle([0, 0, W, 15], fill=BLUE)
        d.text((8, 7), "Odyssey", font=font("segoeuib.ttf", 11), fill="white", anchor="lm")
        d.text((W - 8, 7), "09:41", font=font("segoeuib.ttf", 11), fill="white", anchor="rm")
        d.rectangle([15, 48, 112, 145], fill="white", outline=(150, 156, 168))
        for k in range(12):
            x, y = 63.5 + 40 * math.sin(math.pi * k / 6), 96.5 - 40 * math.cos(math.pi * k / 6)
            r = 3 if k % 3 == 0 else 1.5
            d.rectangle([x - r, y - r, x + r, y + r], fill=(108, 114, 128))
        for turn, long, wide in ((9 + 41 / 60, 22, 4), (41 / 5, 34, 3)):
            d.line([(63.5, 96.5), (63.5 + long * math.sin(math.pi * turn / 6), 96.5 - long * math.cos(math.pi * turn / 6))], fill=(60, 66, 80), width=wide)
        d.text((184, 38), "06 / 2006", font=font("segoeuib.ttf", 13), fill=(60, 66, 80), anchor="mm")
        for k in range(7):
            tone = (214, 72, 72) if k == 0 else BLUE if k == 6 else (104, 110, 124)
            d.rectangle([128 + k * 16, 49, 143 + k * 16, 60], fill=tone)
        for day in range(1, 31):                                              # June 2006 began on a Thursday
            x, y = (day + 3) % 7, (day + 3) // 7
            d.rectangle([128 + x * 16, 64 + y * 16, 143 + x * 16, 79 + y * 16], fill="white", outline=RULE)
            d.text((136 + x * 16, 72 + y * 16), str(day), font=font("segoeui.ttf", 10), fill=(214, 72, 72) if x == 0 else BLUE if x == 6 else (60, 66, 80), anchor="mm")
        d = ImageDraw.Draw(lower)
        x, y = L.TILE
        picked = f >= L.PICK
        d.rounded_rectangle([x - 98, y - 26, x + 98, y + 26], 4, fill=(224, 238, 255) if picked else "white", outline=BLUE if picked else (140, 146, 160), width=3 if picked else 2)
        lower.paste(ImageOps.fit(self.key.crop((250, 100, 900, 850)), (36, 36), Image.LANCZOS), (x - 88, y - 18))
        d.text((x - 42, y - 9), "Budling", font=font("segoeuib.ttf", 15), fill=(50, 56, 70), anchor="lm")
        d.text((x - 42, y + 9), "Sky Garden", font=font("segoeui.ttf", 13), fill=(90, 96, 110), anchor="lm")
        for x0, word in ((30, "Chat"), (132, "Download")):
            d.rounded_rectangle([x0, 92, x0 + 94, 130], 4, fill="white", outline=(170, 176, 188), width=2)
            d.text((x0 + 47, 111), word, font=font("segoeuib.ttf", 13), fill=(104, 110, 124), anchor="mm")
        d.rounded_rectangle([30, 142, 226, 166], 4, fill=(236, 239, 244), outline=(200, 205, 214), width=2)
        return upper, lower

    def title(self, f):
        """The game's title: its painting and name above, TOUCH TO START below."""
        w, h = self.key.size
        upper = ImageOps.fit(self.key.crop((0, 0, w * 8 // 10, h)), (W, H), Image.LANCZOS, centering=(0.4, 0.6)).convert("RGBA")
        logo = sized(self.logo, width=168)
        upper.alpha_composite(logo, (W - 176, 4))
        lower = ImageEnhance.Brightness(self.garden.sky.crop((0, H, W, 2 * H))).enhance(1.0).convert("RGBA")
        put(lower, sized(self.garden.isle, width=300), 128, 218)
        put(lower, sized(self.garden.flower, 40), 40, 158)
        put(lower, sized(self.garden.flower, 32), 218, 164)
        put(lower, sized(self.garden.cheer, 78), W / 2, 98, foot=True)
        x, y = L.BUTTON
        down = 2 if f >= L.START else 0
        d = ImageDraw.Draw(lower)
        d.rounded_rectangle([x - 74, y - 13 + 3, x + 74, y + 13 + 3], 12, fill=(150, 78, 18))
        d.rounded_rectangle([x - 74, y - 13 + down, x + 74, y + 13 + down], 12, fill=(255, 222, 120) if down else (255, 178, 48), outline="white", width=2)
        d.text((x, y - 1 + down), "TOUCH TO START", font=font("seguibl.ttf", 14), fill=(92, 44, 10), anchor="mm")
        return upper, lower

    def shown(self, f):
        """The two screens at a frame, before their fades."""
        if f < L.MENU:
            return self.starting()
        return self.menu(f) if f < L.TITLE else self.title(f) if f < L.PLAY else self.garden.frame(f)

    def frame(self, f):
        upper, lower = (self.off, self.off) if not L.ON <= f < L.OFF else self.shown(f)
        glow = min(part(f, L.ON - 1, L.ON + 3), 1 - part(f, L.OFF - 3, L.OFF))
        white = max(1 - abs(f - g + 0.5) / 4 for g in (L.TITLE, L.PLAY))                      # a flash of white between the game's screens
        picture = Image.new("RGB", L.VIDEO[0], (30, 31, 35))
        for screen, (x, y, w, h) in ((upper, L.VIDEO[1]), (lower, L.VIDEO[2])):
            screen = screen.convert("RGB")
            if white > 0:
                screen = Image.blend(screen, Image.new("RGB", screen.size, "white"), white)
            if 0 < glow < 1:
                screen = Image.blend(self.off, screen, glow)
            picture.paste(screen.resize((w, h), Image.NEAREST), (x, y))
        return picture
