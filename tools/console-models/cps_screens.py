"""What the Mini Cute's screen shows, frame by frame, for cps_video.py (the video) and cps_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Crimson Kunai: its title with INSERT COIN, CREDIT 1 and PRESS START as the coin and START do their part, then a
stretch of its first stage at the board's 384 x 224. A ninja runs and leaps through it from left to right, as Strider did on the first of these boards:
along a mossy rock face under a red moon, over a gap onto a castle's wall, through the guards on it, and up onto an iron spider, which he cuts open. He
answers the stick and the buttons. paintings.py had him, his foes and the country painted. No photograph of a board's own start-up was looked for, so
there's none. cps_layout.py has the timing.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps_layout as L  # noqa: E402
from arcade_kit import keyed, phase  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from arcade_sprites import crescent, put, reel, scenery, shadow, shown, spark, sprites, title_card, turned, words  # noqa: E402
from big_blue_print import logo  # noqa: E402

W, H = L.DRAWN
GLASS = Glass(L.SCREEN_PX)
FLOOR = 187                                    # where they stand
WHITE, GOLD, EMBER, ICE = (255, 255, 255), (255, 224, 60), (255, 120, 20), (150, 236, 255)
RUN = (0, 1, 2, 5, 4, 3)                       # the ninja's run, by his poses' places in the sheet
READY, LOW, DRAWN, THROWN, BACK, SWUNG, SPRING, CURLED, DIVE = range(6, 15)
GUARD, SLASH, HURL, STRUCK, FLUNG, DOWN = range(3, 9)          # the guards', after the three of their run
REARED, BROKEN = 2, 3                                          # the spider's, after the two of its walk
EDGE, WALL, LAST = 445, 535, 1425              # where the rock ends, and the castle's wall starts and ends, along the stage

# What the ninja does from a frame on (-1 running), and where he is along the stage
NINJA = [(78, -1), (107, DRAWN), (110, THROWN), (117, DRAWN), (121, THROWN), (127, -1), (140, SPRING), (144, CURLED), (156, LOW), (159, BACK), (162, SWUNG), (169, -1), (187, BACK), (190, SWUNG),
         (197, -1), (211, READY), (215, DRAWN), (217, THROWN), (223, READY), (234, LOW), (236, SPRING), (241, CURLED), (247, DIVE), (255, LOW), (257, SWUNG), (264, BACK), (268, SWUNG),
         (275, SPRING), (279, CURLED), (292, LOW), (297, -1)]
NINJA_X = [(78, 205), (105, 335), (126, 335), (140, 418), (156, 572), (168, 578), (187, 690), (196, 694), (211, 770), (222, 770), (233, 742), (236, 744), (254, 884), (275, 890), (292, 1032), (297, 1036), (334, 1262)]
LEAPS = [((140, 156), 62, 0, 0), ((236, 255), 42, 0, 92), ((275, 292), 52, 92, 0)]            # its frames, its height, and how high he starts and lands
PERCH = (255, 275, 92)                         # he stands on the spider
CAMERA = [(78, 150), (90, 168), (126, 232), (156, 430), (187, 560), (211, 648), (232, 660), (254, 700), (275, 730), (297, 880), (334, 1030)]
GUARDS = [                                     # each guard: what he does (-1 running), where, when he's there
    ([(78, -1), (104, HURL), (118, STRUCK), (122, FLUNG), (133, DOWN)], [(78, 690), (104, 558), (118, 558), (133, 612), (142, 614)], (78, 144)),
    ([(94, -1), (118, GUARD), (131, STRUCK), (134, FLUNG), (146, DOWN)], [(94, 720), (118, 588), (131, 588), (146, 640), (154, 642)], (94, 156)),
    ([(138, -1), (156, GUARD), (164, STRUCK), (167, FLUNG), (179, DOWN)], [(138, 760), (156, 642), (164, 644), (179, 700), (190, 702)], (138, 190)),
    ([(166, -1), (186, SLASH), (191, STRUCK), (194, FLUNG), (206, DOWN)], [(166, 900), (186, 748), (191, 750), (206, 806), (216, 808)], (166, 216))]
STARS = [(106, 524, 124)]                       # a guard's steel star, which goes by over the ninja's shoulder
KNIVES = [(110, 548, 134), (122, 580, 136), (218, 880, 120)]   # the ninja's knives: thrown, and where each strikes
SPIDER_X = [(196, 1180), (222, 930), (236, 924), (256, 924), (300, 936)]
SPIDER = [(196, -1), (222, 0), (227, REARED), (240, 0), (269, BROKEN)]
HITS = [(118, 552, 132, 20), (131, 582, 134, 20), (163, 636, 136, 24), (191, 742, 136, 24), (221, 872, 118, 18), (257, 930, 98, 28), (268, 934, 96, 34)]
BURSTS = [(270, 900, 120, 30), (276, 966, 104, 34), (281, 924, 84, 40), (287, 884, 140, 32), (292, 984, 136, 36), (297, 934, 112, 46), (304, 912, 92, 34)]


def cut_out(path, scale, top):
    """A stretch of the path painted on magenta, at the board's pixels: top is how much of its sky is cut off."""
    img = Image.open(path).convert("RGB")
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    rgb = np.asarray(img, float)
    clear = np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]
    solid = clear < 60
    for c in (0, 2):                                                          # no magenta left along the edges
        rgb[..., c] = np.where(clear > 20, np.minimum(rgb[..., c], rgb[..., 1] + 24), rgb[..., c])
    out = Image.fromarray(rgb.astype("uint8")).quantize(64, Image.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE).convert("RGBA")
    out.putalpha(Image.fromarray((solid * 255).astype("uint8")))
    return out.crop((0, top, out.width, top + H))


class Screens:
    def __init__(self, made_up, paintings):
        def path(name):
            return os.path.join(paintings, f"cps_kunai_{name}.png")
        self.ninja, self.guard, self.spider = sprites(path("ninja"), 0.345, 15, 4, 4), sprites(path("foe"), 0.235), sprites(path("spider"), 0.385, 24, 2, 2)
        self.far = scenery(path("far"), 0.31, (0, 8, 476, 8 + H), 64)
        rock, wall = (cut_out(path(name), 0.29, 36) for name in ("near1", "near2"))
        self.near = Image.new("RGBA", (LAST, H))
        self.near.paste(rock.crop((0, 0, EDGE, H)), (0, 0))
        for x, part in ((WALL, wall), (WALL + EDGE, wall.transpose(Image.FLIP_LEFT_RIGHT))):
            self.near.paste(part.crop((0, 0, EDGE, H)), (x, 0))
        art = Image.open(os.path.join(made_up, "paintings", "crimson-kunai", "keyart.png")).convert("RGB")
        art = art.resize((430, 645), Image.LANCZOS).crop((0, 190, 430, 454))
        self.art = art.quantize(96, Image.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE).convert("RGB")
        name = logo(made_up, "crimkuna")
        self.logo = name.resize((232, round(232 * name.height / name.width)), Image.LANCZOS)

    def title(self, f):
        return title_card(L, f, self.art, self.logo, 184, "© ZEPHYRIX", ((255, 150, 30), (255, 250, 190)))

    def doing(self, script, f, run, beat):
        """A figure's pose at frame f, running by turns of beat frames, and when it was struck."""
        start, now = [(at, p) for at, p in script if at <= f][-1]
        return (run[((f - start) // beat) % len(run)] if now == -1 else now), start

    def height(self, f):
        """How high the ninja is at frame f: in a leap, or on the spider's back."""
        for (a, b), high, low, end in LEAPS:
            if a <= f < b:
                t = phase(f, a, b)
                return low + (end - low) * t + high * 4 * t * (1 - t)
        return PERCH[2] if PERCH[0] <= f < PERCH[1] else 0.0

    def hero(self, img, f, camera):
        pose, start = self.doing(NINJA, f, RUN, 3)
        x, up = keyed(NINJA_X, f) - camera, self.height(f)
        if not PERCH[0] <= f < PERCH[1] and not EDGE - camera < x < WALL - camera:
            shadow(img, x, FLOOR - 1, 21 - up * 0.12)
        sprite = self.ninja[pose]
        if pose == CURLED:
            sprite = turned(sprite, -45 * ((f - start) // 2))
        put(img, sprite, x, FLOOR - up)
        if pose == SWUNG and f - start < 7:
            t = min(1.0, (f - start + 1) / 3)
            tail = 125 - 110 * max(0.0, (f - start - 2) / 4)
            crescent(img, x + 6, FLOOR - up - 34, 54, tail, 125 - 185 * t, 24 if t == 1.0 else 17, ((40, 130, 236), ICE, WHITE), 0.95)

    def guards(self, img, f, camera):
        for script, where, (born, gone) in GUARDS:
            if not born <= f < gone or (f > gone - 12 and f % 4 < 2):                          # the fallen flicker, then go
                continue
            pose, start = self.doing(script, f, (0, 1, 2, 1), 4)
            x = keyed(where, f) - camera
            up = 26 * math.sin(math.pi * phase(f, start, start + 12)) if pose == FLUNG else 0.0
            shadow(img, x, FLOOR - 1, 20)
            put(img, self.guard[pose], x, FLOOR - up, tint=WHITE if pose == STRUCK and f - start < 2 else None)

    def beast(self, img, f, camera):
        """The iron spider, and how it blows up."""
        if not SPIDER[0][0] <= f < 312:
            return
        pose, start = self.doing(SPIDER, f, (0, 1), 5)
        x = keyed(SPIDER_X, f) - camera
        jolt = (2 if f % 2 else -2) if 269 <= f or 257 <= f < 262 or 221 <= f < 225 else 0
        struck = any(at <= f < at + 2 for at, *_ in HITS[4:])
        if f < 300 or f % 4 < 2:
            shadow(img, x, FLOOR - 1, 84)
            put(img, self.spider[pose], x + jolt, FLOOR + 1 - (1 if pose < 2 and f % 10 < 5 else 0), tint=WHITE if struck else None)
        for n, (at, bx, by, size) in enumerate(BURSTS):
            if at <= f < at + 13:
                spark(img, bx - camera, by, (f - at) * 0.8, size, ((120, 20, 10), (226, 50, 10), EMBER, GOLD, WHITE), n + 40, 11)

    def missiles(self, img, f, camera):
        """Knives and stars in the air, each on its way from a hand."""
        d = ImageDraw.Draw(img)
        for at, x1, y in KNIVES:
            x = keyed(NINJA_X, at) + 34 + (f - at) * 24
            if at <= f and x < x1:
                x -= camera
                d.polygon([(x - 20, y), (x - 5, y - 2), (x + 8, y), (x - 5, y + 2)], fill=(216, 234, 250))
                d.line([x - 46, y, x - 20, y], fill=(120, 170, 220), width=2)
        for at, x0, y in STARS:
            x = x0 - (f - at) * 12 - camera
            if at <= f and x > -12:
                for turn in (0, 1, 2, 3):
                    a = f * 0.7 + turn * math.pi / 2
                    d.polygon([(x + 8 * math.cos(a), y + 8 * math.sin(a)), (x + 3 * math.cos(a + 0.9), y + 3 * math.sin(a + 0.9)), (x + 3 * math.cos(a - 0.9), y + 3 * math.sin(a - 0.9))],
                              fill=(226, 236, 246))

    def leaves(self, img, f, camera):
        """Leaves and embers on the wind."""
        rng = np.random.default_rng(5)
        d = ImageDraw.Draw(img)
        for x, y, fast, hue in zip(rng.random(26) * 440, rng.random(26) * 200, 0.6 + rng.random(26), rng.random(26)):
            px = (x - f * 2.4 * fast - camera * 0.7) % 440 - 20
            py = (y + f * 0.9 * fast + 5 * math.sin(f * 0.12 + x)) % 210
            wide = 2 + math.sin(f * 0.3 * fast + y) * 1.5
            d.line([px - wide, py, px + wide, py + 1], fill=(206, 46, 40) if hue < 0.5 else (240, 130, 40), width=2)

    def panel(self, img, f):
        """The score, the clock, and his strength in blocks."""
        score = 12600 + 300 * sum(at <= f for at, *_ in HITS) + (5000 if f >= 270 else 0)
        words(img, "1UP", 12, 13, 11, (255, 90, 60), anchor="lm", face="arialbd.ttf")
        words(img, f"{score:06d}", 40, 13, 12, WHITE, anchor="lm", face="arialbd.ttf")
        words(img, "HI", W // 2 - 34, 13, 11, GOLD, anchor="lm", face="arialbd.ttf")
        words(img, "050000", W // 2 - 16, 13, 12, WHITE, anchor="lm", face="arialbd.ttf")
        words(img, f"TIME {93 - (f - L.PLAY[0]) // 30}", W - 12, 13, 12, WHITE, anchor="rm", face="arialbd.ttf")
        d = ImageDraw.Draw(img)
        for k in range(5):
            x = 12 + k * 15
            d.rectangle([x - 1, 23, x + 12, 33], fill=(16, 10, 24))
            d.rectangle([x + 1, 25, x + 10, 31], fill=(70, 220, 110) if k < 4 else (70, 30, 50))
        if 222 <= f < 300:                                                     # the spider's
            left = 1.0 - 0.14 * (f >= 221) - 0.36 * (f >= 257) - 0.5 * (f >= 268)
            d.rectangle([W - 142, 23, W - 11, 33], fill=(16, 10, 24))
            d.rectangle([W - 140, 25, W - 140 + 127 * max(0.0, left), 31], fill=(255, 110, 30))
        if f < 116:
            words(img, "STAGE 1", W // 2, 74, 24, (255, 90, 30), top=(255, 244, 150), thick=2)
            words(img, "THE CASTLE ROAD", W // 2, 95, 14, (150, 210, 255), top=WHITE, thick=2)
        if f >= 306:
            words(img, "STAGE CLEAR", W // 2, 84, 27, (255, 90, 30), top=(255, 250, 170), thick=2)

    def game(self, f):
        """A frame of the stage."""
        camera = round(keyed(CAMERA, f))
        shake = (2 if f % 2 else -2) if 270 <= f < 306 else 0
        away = round((camera - 150) * 0.1)
        img = self.far.crop((away, 0, away + W, H))
        near = self.near.crop((camera, 0, camera + W, H))
        img.paste(near, (0, shake), near)
        self.guards(img, f, camera)
        self.beast(img, f, camera)
        self.missiles(img, f, camera)
        self.hero(img, f, camera)
        for n, (at, x, y, size) in enumerate(HITS):
            if at <= f < at + 9:
                spark(img, x - camera, y, f - at, size, ((226, 40, 20), EMBER, GOLD, WHITE), n + 7)
        self.leaves(img, f, camera)
        self.panel(img, f)
        return img

    def frame(self, f):
        """The tube at frame f of the clip."""
        return shown(reel(L, f, self.title, self.game), L.SCREEN_PX)
