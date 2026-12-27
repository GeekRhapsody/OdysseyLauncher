"""What the Wii U card's GamePad shows, frame for frame through the card's clip (its timing is wiiu_layout.py's), for wiiu_video.py,
and its first frame for wiiu_print.py.

The Wii U Menu, its tiles made-up games' key art; the disc's tile fills as the disc goes in, the cursor comes along to it, and A
opens the game: Whirligig Karts, its painting and name, then a race in a giant toy shop, steered by the left stick, with A held to
drive and B to hop; HOME, and the game closes, back to the menu; the disc goes and its tile empties. The first and last frames are
the same. The menu is drawn after the real one's plan (three rows of five tiles, five round buttons under them) with no artwork of
Nintendo's; the race's far background and its sprites are Codex's paintings (paintings.py: wiiu_karts_*), its track is drawn here.
"""

import functools
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wiiu_layout as L  # noqa: E402

W, H = L.VIDEO_PX
FONTS = "C:/Windows/Fonts/"
PAINTINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "artifacts", "console-paintings")
GAME = "whirligig-karts"
TILES = [GAME, "wyrmspire", "redline-riviera", "budling", "starhallow", "titan-frame", "springheel-sam", "deep-fathom", "rotorstorm", "gravel-kings", "ghoulish-gus", "halcyon-strike", "puck-rush",
         "sandstorm-lancer", "skylance"]
GRID = dict(x=113, y=66, w=112, h=90, dx=129, dy=104)
REST = 2                                         # the tile the cursor waits on
BLUE = (0, 158, 216)


def font(name, size):
    return ImageFont.truetype(FONTS + name, size)


def ease_out(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def part(f, f0, f1):
    return min(1.0, max(0.0, (f - f0) / (f1 - f0)))


def cut_out(name):
    """A painting's four sprites, cut out of their green and cropped."""
    sheet = Image.open(os.path.join(PAINTINGS, name + ".png")).convert("RGB")
    half, out = sheet.width // 2, []
    for k in range(4):
        x, y = k % 2 * half, k // 2 * half
        a = np.asarray(sheet.crop((x + 4, y + 4, x + half - 4, y + half - 4)), dtype=np.float32)
        most = np.maximum(a[..., 0], a[..., 2])
        alpha = np.clip(1.0 - (a[..., 1] - most - 24) / 90.0, 0.0, 1.0)
        a[..., 1] = np.minimum(a[..., 1], most + 24 * alpha + 40 * (alpha > 0.99))        # no green left round the edges
        img = Image.fromarray(np.dstack([a, alpha * 255]).astype(np.uint8), "RGBA")
        out.append(img.crop(img.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()))
    return out


class Art:
    """The game's painting and name."""

    def __init__(self, made_up):
        self.folder = os.path.join(made_up, "paintings")
        self.key = Image.open(os.path.join(self.folder, GAME, "keyart.png")).convert("RGB")
        self.logo = Image.open(os.path.join(made_up, "library", "media", "n64", "logos", "Whirligig Karts (Europe).png")).convert("RGBA")

    def tile(self, name, size):
        """A game's picture on its tile."""
        picture = Image.open(os.path.join(self.folder, name, "keyart.png")).convert("RGB")
        w, h = picture.size
        return ImageOps.fit(picture.crop((w // 6, 0, w - w // 6, h)), size, Image.LANCZOS)

    def name(self, wide):
        return self.logo.resize((wide, round(wide * self.logo.height / self.logo.width)), Image.LANCZOS)


# ---- The race ------------------------------------------------------------------------------------------------------------------------

HORIZON, EYE = 196, 330.0                        # the horizon's row; the lens: pixels a metre at a metre away, times the eye's height
ROAD = 5.2                                       # half the track's width, metres


class Race:
    """The race at a frame of the clip: the track running towards the viewer, its bends following the left stick."""

    def __init__(self):
        self.cat, self.props = cut_out("wiiu_karts_cat"), cut_out("wiiu_karts_props")
        far = Image.open(os.path.join(PAINTINGS, "wiiu_karts_horizon.png")).convert("RGB")
        wide = 1240
        self.far = far.resize((wide, round(wide * far.height / far.width)), Image.LANCZOS)
        speed, self.gone, self.heading = 0.0, [0.0], [0.0]
        for f in range(L.RACE[0], L.RACE[1] + 40):
            wanted = 0.62 if any(a <= f < b for a, b in L.GAS) else 0.36 if f > L.GAS[0][0] else 0.0
            speed += (wanted - speed) * 0.11
            self.gone.append(self.gone[-1] + speed)
            self.heading.append(self.heading[-1] + L.steer(f) * speed)
        rows = np.arange(HORIZON + 1, H, dtype=np.float32)
        self.near = EYE * 1.5 / (rows - HORIZON)                         # each row's distance, metres
        self.x = np.arange(W, dtype=np.float32) - W / 2

    def bend(self, f):
        """How far the track has curved across at a distance, metres for each metre squared."""
        return 0.017 * L.steer(f + 5)

    def ground(self, f, gone):
        """The track and the floor beside it, each row at its distance."""
        z = self.near[:, None]
        across = self.x[None, :] * z / EYE - self.bend(f) * z * z - self.swerve(f)
        along = z + gone
        out = np.empty(across.shape + (3,), np.float32)
        tile = ((np.floor(across / 3.2) + np.floor(along / 3.2)) % 2)[..., None]
        out[:] = np.where(tile > 0, (246, 214, 158), (236, 196, 134))                       # the shop's floor, light wood
        side = np.abs(across)
        lane = (np.floor(along / 4.0) % 4).astype(int)
        colours = np.array([(222, 58, 52), (250, 200, 52), (52, 126, 224), (250, 200, 52)], np.float32)
        road = side < ROAD
        block = np.broadcast_to(colours[np.broadcast_to(lane, across.shape)], out.shape)
        out[road] = block[road]
        u, v = (across / 1.3) % 1.0 - 0.5, (along / 1.3) % 1.0 - 0.5                      # the blocks' studs
        stud = (u * u + v * v < 0.085) & road
        lit = np.clip(1.12 - 0.02 * z, 1.0, 1.12)
        out[stud] = (out * lit[..., None] + 14)[stud]
        kerb = (side >= ROAD) & (side < ROAD + 0.8)
        white = np.broadcast_to((np.floor(along / 1.6) % 2)[..., None] > 0, out.shape)
        out[kerb] = np.where(white, (250, 250, 250), (222, 58, 52)).astype(np.float32)[kerb]
        haze = np.clip((z - 14.0) / 80.0, 0.0, 0.75)[..., None]
        out = out * (1 - haze) + np.array((214, 226, 240), np.float32) * haze
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

    def swerve(self, f):
        """Where the kart is across the track, metres."""
        return 1.5 * L.steer(f - 6)

    def place(self, img, f, sprite, across, z, high):
        """A sprite standing on the track at a distance."""
        if z < 1.55:
            return
        k = EYE / z
        x = W / 2 + (across + self.bend(f) * z * z + self.swerve(f)) * k
        y, h = HORIZON + EYE * 1.5 / z, high * k
        w = h * sprite.width / sprite.height
        if h < 3 or x + w < 0 or x - w > W or h > 900:
            return
        sized = sprite.resize((max(1, round(w)), max(1, round(h))), Image.LANCZOS)
        img.paste(sized, (round(x - w / 2), round(y - h)), sized)

    def frame(self, f):
        k = f - L.RACE[0]
        gone, turned = self.gone[k], self.heading[k]
        img = Image.new("RGB", (W, H))
        x = round((self.far.width - W) / 2 + turned * 8.0)
        img.paste(self.far.crop((x, self.far.height - HORIZON - 1, x + W, self.far.height)), (0, 0))
        img.paste(self.ground(f, gone), (0, HORIZON + 1))
        img = img.convert("RGBA")
        frog, robot, bubble, tower = self.props
        things = [(12.0 * n + 5.0 - gone, tower, (-1) ** n * (ROAD + 2.6), 4.6) for n in range(1, 12)]
        things += [(self.gone[34] + 1.8 + 0.4 * n - gone, bubble, (n - 1) * 2.6 - 1.4, 1.25) for n in range(3)]
        things += [(1.9 + (31 - k) * 0.09, robot, 2.1, 1.35), (1.9 + (73 - k) * 0.085, frog, -2.2, 1.45)]        # passed as the place changes
        for z, sprite, across, high in sorted(things, key=lambda t: -t[0]):
            if z < 70:
                self.place(img, f, sprite, across, z, high)
        self.kart(img, f, k)
        self.panel(img, f, k)
        return img.convert("RGB")

    def kart(self, img, f, k):
        """The cat's kart, leaning into the bends, hopping on B."""
        lean = L.steer(f)
        sprite = self.cat[1] if lean < -0.35 else self.cat[2] if lean > 0.35 else self.cat[3] if f >= 226 else self.cat[0]
        hop = max(math.sin(math.pi * part(f, f0, f0 + 9)) for f0 in L.HOPS)
        size = round(212 + 4 * math.sin(k * 0.9))
        sized = sprite.resize((round(size * sprite.width / sprite.height), size), Image.LANCZOS)
        x, y = W / 2 + 34 * lean, 462 - 30 * hop + 1.5 * math.sin(k * 1.7)
        shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(shadow).ellipse([x - 104, 436, x + 104, 474], fill=(30, 10, 10, 120))
        img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5)))
        img.alpha_composite(sized, (round(x - sized.width / 2), round(y - size)))

    def panel(self, img, f, k):
        """Its place, its lap, and what it picked up."""
        pen = ImageDraw.Draw(img)
        place, suffix = ("3", "RD") if k < 31 else ("2", "ND") if k < 73 else ("1", "ST")
        big = font("ariblk.ttf", 92 + round(26 * (1 - part(k, 31, 37))) * (31 <= k < 37) + round(26 * (1 - part(k, 73, 79))) * (73 <= k < 79))
        pen.text((26, H - 18), place, font=big, fill=(255, 212, 48), anchor="ls", stroke_width=6, stroke_fill=(120, 30, 16))
        pen.text((30 + pen.textlength(place, font=big), H - 20), suffix, font=font("ariblk.ttf", 34), fill=(255, 212, 48), anchor="ls", stroke_width=5, stroke_fill=(120, 30, 16))
        pen.text((W - 24, 22), "LAP 3/3", font=font("ariblk.ttf", 34), fill=(255, 255, 255), anchor="rt", stroke_width=4, stroke_fill=(20, 40, 90))
        pen.rounded_rectangle([22, 18, 104, 100], radius=18, fill=(20, 40, 90, 255), outline=(255, 255, 255), width=5)
        if k >= 36:
            s = round(68 * ease_out(part(k, 36, 42)))
            wheel = self.props[2].resize((max(1, s), max(1, s)), Image.LANCZOS).rotate(-k * 11, Image.BICUBIC)
            img.alpha_composite(wheel, (63 - s // 2, 59 - s // 2))
        if k < 16:
            pen.text((W / 2, 150), "GO!", font=font("ariblk.ttf", 120), fill=(120, 230, 70), anchor="mm", stroke_width=8, stroke_fill=(20, 70, 20))


# ---- Everything it shows ----------------------------------------------------------------------------------------------------------------

class Screens:
    def __init__(self, made_up):
        self.art = Art(made_up)

    @functools.cached_property
    def race(self):
        return Race()

    @functools.cached_property
    def tiles(self):
        return [self.rounded(self.art.tile(name, (GRID["w"], GRID["h"])), 14) for name in TILES]

    @staticmethod
    def rounded(img, r):
        mask = Image.new("L", (img.width * 4, img.height * 4), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, mask.width - 1, mask.height - 1], radius=r * 4, fill=255)
        img = img.convert("RGBA")
        img.putalpha(mask.resize(img.size, Image.LANCZOS))
        return img

    @functools.cached_property
    def ground(self):
        """The menu without its disc's tile: its pale ground, the other tiles, the buttons under them."""
        t = np.linspace(0, 1, H)[:, None, None]
        sheet = np.broadcast_to(np.array((250, 251, 253)) * (1 - t) + np.array((206, 212, 222)) * t, (H, W, 3))
        img = Image.fromarray(sheet.astype(np.uint8)).convert("RGBA")
        pen = ImageDraw.Draw(img)
        pen.rectangle([0, 0, W, 44], fill=(255, 255, 255))
        pen.line([(0, 44), (W, 44)], fill=(188, 194, 204), width=2)
        pen.ellipse([18, 6, 50, 38], fill=(BLUE))
        pen.ellipse([28, 11, 40, 23], fill=(255, 255, 255))
        pen.pieslice([23, 23, 45, 45], 180, 360, fill=(255, 255, 255))
        pen.text((62, 22), "Ana", font=font("seguisb.ttf", 22), fill=(70, 76, 88), anchor="lm")
        pen.text((W - 20, 22), "19:42", font=font("seguisb.ttf", 24), fill=(70, 76, 88), anchor="rm")
        for k in range(15):
            x, y = self.at(k)
            shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(shadow).rounded_rectangle([x - 4, y - 2, x + GRID["w"] + 4, y + GRID["h"] + 7], radius=17, fill=(90, 100, 120, 110))
            img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(3)))
            ImageDraw.Draw(img).rounded_rectangle([x - 4, y - 4, x + GRID["w"] + 4, y + GRID["h"] + 4], radius=17, fill=(255, 255, 255))
            if k:
                img.alpha_composite(self.tiles[k], (x, y))
        for k, colour in enumerate(((104, 190, 60), (244, 140, 36), (36, 150, 220), (232, 74, 110), (150, 110, 210))):
            self.round_button(img, W // 2 + (k - 2) * 92, 424, colour, k)
        return img

    @staticmethod
    def round_button(img, x, y, colour, k):
        """One of the five buttons along the menu's foot, each with a plain mark of its own."""
        pen, white = ImageDraw.Draw(img), (255, 255, 255)
        pen.rounded_rectangle([x - 38, y - 30, x + 38, y + 30], radius=20, fill=white, outline=(190, 196, 206), width=2)
        pen.rounded_rectangle([x - 32, y - 24, x + 32, y + 24], radius=15, fill=colour)
        if k == 0:
            pen.ellipse([x - 15, y - 13, x + 15, y + 9], fill=white)
            pen.polygon([(x - 8, y + 5), (x + 2, y + 6), (x - 10, y + 16)], fill=white)
        elif k == 1:
            pen.rectangle([x - 11, y - 5, x + 11, y + 13], fill=white)
            pen.arc([x - 7, y - 15, x + 7, y + 3], 180, 360, fill=white, width=4)
        elif k == 2:
            pen.ellipse([x - 14, y - 14, x + 14, y + 14], outline=white, width=4)
            pen.ellipse([x - 6, y - 14, x + 6, y + 14], outline=white, width=3)
            pen.line([(x - 13, y), (x + 13, y)], fill=white, width=3)
        elif k == 3:
            pen.rectangle([x - 3, y - 14, x + 3, y + 5], fill=white)
            pen.ellipse([x - 4, y + 8, x + 4, y + 15], fill=white)
        else:
            pen.rectangle([x - 3, y - 14, x + 3, y + 3], fill=white)
            pen.polygon([(x - 11, y + 1), (x + 11, y + 1), (x, y + 13)], fill=white)

    @staticmethod
    def at(k):
        return GRID["x"] + k % 5 * GRID["dx"], GRID["y"] + k // 5 * GRID["dy"]

    def cursor(self, f):
        """The tile the cursor is on, between two as it slides."""
        k = REST - sum(ease_out(part(f, f0 + 1, f0 + 6)) for f0 in L.LEFT_KEYS) + sum(ease_out(part(f, f0 + 1, f0 + 6)) for f0 in L.RIGHT_KEYS)
        return k

    def menu(self, f):
        img = self.ground.copy()
        x, y = self.at(0)
        cx, cy = x + GRID["w"] / 2, y + GRID["h"] / 2
        pen = ImageDraw.Draw(img)
        for r, tone in ((33, (206, 211, 220)), (12, (184, 190, 201)), (6, (255, 255, 255))):          # the empty tile: a disc
            pen.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tone)
        size = ease_out(part(f, L.READ + 2, L.READ + 9)) if f < L.GONE else 1 - part(f, L.GONE, L.GONE + 5)
        if size > 0.02:
            art = self.tiles[0].resize((max(1, round(GRID["w"] * size)), max(1, round(GRID["h"] * size))), Image.LANCZOS)
            img.alpha_composite(art, (round(cx - art.width / 2), round(cy - art.height / 2)))
        k = self.cursor(f)
        (x0, y0), grow = self.at(0), 7
        x = x0 + k * GRID["dx"]
        ring = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(ring).rounded_rectangle([x - grow, y0 - grow, x + GRID["w"] + grow, y0 + GRID["h"] + grow], radius=20, outline=BLUE + (255,), width=6)
        img.alpha_composite(ring)
        return img.convert("RGB")

    def opening(self, f):
        """The disc's tile opening over the menu into the game's own screen, on white."""
        t = ease_out(part(f, L.SPLASH[0], L.SPLASH[0] + 9))
        (x, y), w, h = self.at(0), GRID["w"], GRID["h"]
        img = Image.blend(self.menu(f), Image.new("RGB", (W, H), "white"), t)
        w1, h1 = 420, 280
        size = (round(w + (w1 - w) * t), round(h + (h1 - h) * t))
        art = self.rounded(ImageOps.fit(self.art.key, size, Image.LANCZOS), 14 + 8 * t)
        cx, cy = x + w / 2 + (W / 2 - x - w / 2) * t, y + h / 2 + (212 - y - h / 2) * t
        img.paste(art, (round(cx - size[0] / 2), round(cy - size[1] / 2)), art)
        if t > 0.6:
            ImageDraw.Draw(img).text((W / 2, 404), "Whirligig Karts", font=font("seguisb.ttf", 34), fill=(70, 76, 88), anchor="mm")
        return img

    def title(self, f):
        k = f - L.TITLE[0]
        s = 1.06 + 0.0016 * k
        w = round(W * s)
        art = self.art.key.resize((w, round(w * self.art.key.height / self.art.key.width)), Image.LANCZOS)
        x, y = (w - W) // 2, round((art.height - H) * 0.62)
        img = art.crop((x, y, x + W, y + H)).convert("RGBA")
        name = self.art.name(430)
        img.alpha_composite(name, ((W - name.width) // 2, 14))
        blink = k % 14 < 10 if f < L.BEGIN else k % 4 < 2
        if blink:
            ImageDraw.Draw(img).text((W / 2, H - 40), "PRESS A", font=font("ariblk.ttf", 38), fill="white", anchor="mm", stroke_width=5, stroke_fill=(150, 30, 20))
        img = img.convert("RGB")
        img = Image.blend(Image.new("RGB", (W, H), "white"), img, part(f, L.TITLE[0], L.TITLE[0] + 6))
        return Image.blend(img, Image.new("RGB", (W, H), "white"), part(f, L.TITLE[1] - 4, L.TITLE[1]))

    def home(self, f):
        """The game held still behind the HOME menu, Close chosen."""
        t = ease_out(part(f, L.HOME + 2, L.HOME + 9))
        held = self.race.frame(L.HOME + 2)
        img = ImageEnhance.Brightness(held).enhance(1 - 0.62 * t).convert("RGBA")
        panel = Image.new("RGBA", (520, 250), (0, 0, 0, 0))
        pen = ImageDraw.Draw(panel)
        pen.rounded_rectangle([0, 0, 519, 249], radius=26, fill=(248, 249, 252, 255))
        pen.text((260, 48), "Whirligig Karts", font=font("seguisb.ttf", 34), fill=(60, 66, 78), anchor="mm")
        pressed = L.CLOSE <= f < L.CLOSE + 4
        pen.rounded_rectangle([60, 92, 460, 152], radius=22, fill=(228, 232, 238, 255))
        pen.text((260, 121), "Continue", font=font("seguisb.ttf", 28), fill=(90, 96, 108), anchor="mm")
        pen.rounded_rectangle([60, 168, 460, 228], radius=22, fill=((0, 118, 170) if pressed else BLUE) + (255,))
        pen.text((260, 197), "Close software", font=font("seguisb.ttf", 28), fill="white", anchor="mm")
        img.alpha_composite(panel, ((W - 520) // 2, round(H + (115 - H) * t)))
        return img.convert("RGB")

    def frame(self, f):
        """The screen at a frame of the clip."""
        if f < L.SPLASH[0] or f >= L.MENU:
            img = self.menu(f)
            if L.MENU <= f < L.MENU + 6:
                img = Image.blend(self.home(L.MENU - 1), img, part(f, L.MENU - 1, L.MENU + 6))
            return img
        if f < L.SPLASH[1]:
            return self.opening(f)
        if f < L.TITLE[1]:
            return self.title(f)
        if f < L.HOME + 2:
            return Image.blend(Image.new("RGB", (W, H), "white"), self.race.frame(f), part(f, L.RACE[0] - 1, L.RACE[0] + 5))
        return self.home(f)
