"""What the Nintendo Switch card's screen shows, frame for frame through the card's clip (its timing is switch_layout.py's), for
switch_video.py.

Canopy Runners, a made-up game remade in HD: its title, then Tala running, leaping and swinging through the treetops as the left stick is
pushed and A pressed. When the right Joy-Con slides off its rail the game waits and says so, as a real one does in its own way (the notice
is drawn anew: nothing of Nintendo's is copied), and when it clicks home its colour shows at that edge of the screen. The forest and the
sprites are Codex's paintings (paintings.py: switch_canopy_*); the title is the made-up game's own painting and logo.
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import switch_layout as L  # noqa: E402
from ds_lite_screens import PAINTINGS, cut_out, font, part, sized  # noqa: E402
from switch_print import still  # noqa: E402

W, H = L.VIDEO_PX
WHITE, DARK = (255, 255, 255), (16, 44, 30)
SPEED, AT = 8.5, 330                                      # how far she runs a frame, and where on the screen she stays
TALL = 156                                                # how tall she is
FLOORS = (430, 385, 452, 402)                             # the heights of the branches she runs on, the big leaf's the third
BRANCHES = ((-150, 0, 460), (90, 0, 380), (468, 1, 350), (1085, 3, 470), (1690, 1, 460))              # each one's middle, its floor, its width
VINE = dict(x=1430, y=-150, long=395)                     # what she swings on: where it hangs from, and its length to her hands
BELLS = ((289, 232), (770, 226), (835, 172), (905, 206), (1050, 296), (1110, 296))
HAZY = ((120, 330, 250), (560, 210, 300), (930, 370, 230), (1330, 250, 280))                         # branches further off: x, y, width


def height(g):
    """How high up the screen her feet are at a frame of the game, and what she is doing."""
    a, b, leaf, c = FLOORS
    for (g0, g1), y0, y1, up in ((L.HOPS[0], a, b, 118), (L.HOPS[1], b, leaf, 74), (L.BOUNCE, leaf, c, 214)):
        if g0 <= g < g1:
            t = (g - g0) / (g1 - g0)
            return y0 + (y1 - y0) * t - up * 4 * t * (1 - t), "leap"
    return (a if g < L.HOPS[0][0] else b if g < L.HOPS[1][0] else c), "run"


def tala(g):
    """Where her feet are in the forest, what she is doing, and how far she leans."""
    x = SPEED * g
    (g0, g1), (s0, s1) = L.HOPS[2], L.SWING
    if g < g0:
        return (x, *height(g), 0.0)
    swing = lambda t: math.radians(-31 + 62 * L.ease(t))  # noqa: E731
    hang = lambda a: (VINE["x"] + math.sin(a) * VINE["long"], VINE["y"] + math.cos(a) * VINE["long"] + TALL * 0.96)  # noqa: E731
    if g >= s0:
        a = swing((g - s0) / (s1 - s0))
        return (*hang(a), "hang", math.degrees(a))
    (x0, y0), t = hang(swing(0.0)), (g - g0) / (s0 - g0)
    start = SPEED * g0
    return start + (x0 - start) * t, FLOORS[3] + (y0 - FLOORS[3]) * t - 60 * 4 * t * (1 - t), "leap", 0.0


def put(img, sprite, x, y):
    """A sprite with the middle of its foot at (x, y)."""
    img.paste(sprite, (round(x - sprite.width / 2), round(y - sprite.height)), sprite)


def hazed(sprite, amount):
    """A sprite further off, paler with the forest's mist."""
    pale = Image.blend(sprite.convert("RGB"), Image.new("RGB", sprite.size, (196, 226, 190)), amount)
    pale.putalpha(sprite.getchannel("A"))
    return pale


def outlined(d, x, y, text, size, fill=WHITE, edge=DARK, wide=4, anchor="mm"):
    d.text((x, y), text, font=font("seguibl.ttf", size), fill=fill, anchor=anchor, stroke_width=wide, stroke_fill=edge)


class Forest:
    """The game."""

    def __init__(self):
        far = Image.open(os.path.join(PAINTINGS, "switch_canopy_forest.png")).convert("RGB")
        self.far = ImageEnhance.Color(sized(far, width=1260)).enhance(1.25)
        run_a, run_b, leap, hang = cut_out("switch_canopy_tala")
        k = TALL / run_a.height
        self.run = [sized(s, height=s.height * k) for s in (run_a, run_b)]
        self.leap, self.hang = sized(leap, height=leap.height * k), sized(hang, height=hang.height * k)
        self.branch, self.bell, self.drone, self.leaf = cut_out("switch_canopy_props")
        self.drone, self.leaf, self.small = sized(self.drone, width=190), sized(self.leaf, width=230), sized(self.bell, height=62)

    def moss(self, width):
        """A branch so wide, and how far down it her feet go."""
        sprite = sized(self.branch, width=width)
        return sprite, round(sprite.height * 0.24)

    def frame(self, g):
        x, y, doing, lean = tala(g)
        eye = SPEED * g - AT
        img = Image.new("RGB", (W, H))
        img.paste(self.far, (round(-10 - 0.14 * (eye + AT)), -78))
        for bx, by, wide in HAZY:
            sprite = hazed(self.moss(wide)[0], 0.55)
            put(img, sprite, bx + 200 - 0.42 * eye, by + sprite.height)
        for bx, floor, wide in BRANCHES:
            sprite, down = self.moss(wide)
            put(img, sprite, bx - eye, FLOORS[floor] - down + sprite.height)
        dip = 16 * math.exp(-max(0, g - L.BOUNCE[0]) / 5) * math.cos((g - L.BOUNCE[0]) * 0.7) if g >= L.BOUNCE[0] - 1 else 0
        put(img, self.leaf, SPEED * L.BOUNCE[0] - eye, FLOORS[2] - 18 + dip + self.leaf.height)
        put(img, self.drone, SPEED * 100 - eye - 0.9 * (g - 60), 400 + 7 * math.sin(g / 4))
        self.vine(img, g, eye, lean)
        d = ImageDraw.Draw(img)
        self.bells(img, d, g, eye)
        sprite = self.run[g // 5 % 2] if doing == "run" else self.leap if doing == "leap" else self.hang.rotate(lean * 0.7, resample=Image.BICUBIC, expand=True)
        put(img, sprite, x - eye, y + (5 if doing == "run" else 0) - (4 if doing == "run" and g // 5 % 2 else 0))
        self.score(img, d, g)
        return img

    def vine(self, img, g, eye, lean):
        """What she swings on: it hangs straight until she has it."""
        a = math.radians(lean) if g >= L.SWING[0] else math.radians(-31 * L.ease((g - 118) / 30))
        top, d = (VINE["x"] - eye, VINE["y"]), ImageDraw.Draw(img)
        foot = (top[0] + math.sin(a) * VINE["long"], top[1] + math.cos(a) * VINE["long"])
        d.line([top, foot], fill=(58, 82, 30), width=11)
        d.line([(top[0] - 2, top[1]), (foot[0] - 2, foot[1])], fill=(112, 146, 52), width=5)
        d.ellipse([foot[0] - 9, foot[1] - 9, foot[0] + 9, foot[1] + 9], fill=(84, 112, 40))

    def bells(self, img, d, g, eye):
        for bx, by in BELLS:
            age = g - bx / SPEED
            if age < 0:
                sprite = self.small.rotate(7 * math.sin(g / 5 + bx), resample=Image.BICUBIC, expand=True)
                put(img, sprite, bx - eye, by + 31)
            elif age < 9:
                r = 16 + 5 * age
                d.ellipse([bx - eye - r, by - r, bx - eye + r, by + r], outline=(255, 236, 140), width=max(1, round(7 - age * 0.7)))

    def score(self, img, d, g):
        got = 24 + sum(1 for bx, _ in BELLS if g >= bx / SPEED)
        d.rounded_rectangle([26, 22, 196, 82], 30, fill=(20, 62, 40), outline=(230, 244, 200), width=4)
        icon = sized(self.bell, height=62)
        img.paste(icon, (40, 14), icon)
        outlined(d, 138, 51, f"x {got}", 34, wide=2)


class Screens:
    """Every frame of the video."""

    def __init__(self, made_up):
        key = Image.open(os.path.join(made_up, "paintings", "canopy-runners", "keyart.png")).convert("RGB")
        self.key = sized(key, width=1040)
        self.logo = sized(Image.open(os.path.join(made_up, "library", "media", "megadrive", "logos", "Canopy Runners (Europe).png")).convert("RGBA"), height=172)
        self.forest, self.off = Forest(), still()

    def title(self, f):
        t = part(f, L.ON, L.PLAY)
        img = self.key.crop((round(80 * t), 0, round(80 * t) + W, H))
        img.paste(self.logo, ((W - self.logo.width) // 2, 6), self.logo)
        d, down = ImageDraw.Draw(img), f >= L.START
        d.rounded_rectangle([W / 2 - 132, 452, W / 2 + 132, 514], 31, fill=(255, 236, 150) if down else (24, 72, 44), outline=WHITE, width=4)
        d.ellipse([W / 2 - 104, 463, W / 2 - 64, 503], fill=(40, 40, 44))
        d.text((W / 2 - 84, 482), "A", font=font("segoeuib.ttf", 28), fill=WHITE, anchor="mm")
        d.text((W / 2 + 22, 482), "START", font=font("seguibl.ttf", 34), fill=DARK if down else WHITE, anchor="mm")
        return img

    @staticmethod
    def console(d, x, y, k, up):
        """A little console, its right Joy-Con up off it."""
        d.rounded_rectangle([x - 74 * k, y - 44 * k, x + 74 * k, y + 44 * k], 6 * k, fill=(44, 46, 52))
        d.rectangle([x - 60 * k, y - 34 * k, x + 60 * k, y + 34 * k], fill=(120, 170, 130))
        for way, tone, lift in ((-1, L.BLUE, 0), (1, L.RED, up)):
            a, b = sorted((x + way * 76 * k, x + way * 105 * k))
            d.rounded_rectangle([a, y - 44 * k - lift, b, y + 44 * k - lift], 15 * k, fill=tone, corners=(way < 0, way > 0, way > 0, way < 0))
            for q, r in ((-20, 7), (14, 7)):
                d.ellipse([(a + b) / 2 - r * k, y + q * k - lift - r * k, (a + b) / 2 + r * k, y + q * k - lift + r * k], fill=(34, 35, 40))

    def waiting(self, img, f):
        """The notice over the game while the Joy-Con is off."""
        shown = L.ease((f - L.PAUSE) / 6) * (1 - L.ease((f - L.DOWN[1] - 2) / 6))
        if shown <= 0:
            return img
        veiled = Image.blend(img, Image.new("RGB", img.size, (8, 20, 14)), 0.58 * shown)
        card = veiled.copy()
        d = ImageDraw.Draw(card)
        d.rounded_rectangle([W / 2 - 250, 96, W / 2 + 250, 444], 26, fill=(246, 248, 246))
        off = 46 * (1 - L.ease((f - L.DOWN[0]) / (L.DOWN[1] - L.DOWN[0]))) * L.ease((f - L.UP[0]) / (L.UP[1] - L.UP[0]))
        self.console(d, W / 2, 264, 1.55, off * 1.2)
        d.text((W / 2, 398), "Slide the Joy-Con back on", font=font("segoeuib.ttf", 32), fill=(48, 52, 58), anchor="mm")
        return Image.blend(veiled, card, shown)

    @staticmethod
    def home(img, f):
        """The Joy-Con's colour at its edge of the screen as it clicks home."""
        t = part(f, L.DOWN[1], L.DOWN[1] + 16)
        if not 0 < t < 1:
            return img
        glow = Image.new("L", img.size, 0)
        wide = 20 + 46 * math.sin(math.pi * min(1.0, t * 1.4) / 2)
        ImageDraw.Draw(glow).rounded_rectangle([W - wide, 26, W + 60, H - 26], 46, fill=round(255 * (1 - t) ** 0.7))
        img.paste(Image.new("RGB", img.size, L.RED), (0, 0), glow.filter(ImageFilter.GaussianBlur(5)))
        return img

    def frame(self, f):
        if f < L.ON or f >= L.OFF + 5:
            return self.off
        if f < L.PLAY:
            img = self.title(f)
        else:
            img = self.home(self.waiting(self.forest.frame(L.game(f)), f), f)
        if f < L.ON + 6:
            img = Image.blend(self.off, img, (f - L.ON + 1) / 7)
        if L.START + 3 <= f < L.PLAY + 5:                 # a dip through the forest's dark
            dark = 1 - abs(f - L.PLAY) / 5
            img = Image.blend(img, Image.new("RGB", img.size, (6, 22, 14)), max(0.0, dark))
        return Image.blend(self.off, img, 1 - (f - L.OFF + 1) / 5) if f >= L.OFF else img
