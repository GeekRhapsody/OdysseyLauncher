"""What the Atomiswave's screen shows, frame by frame, for atomiswave_video.py (the video) and atomiswave_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Scrapheap Commandos, a run and gun, as the board's own Metal Slug 6 and Dolphin Blue were: its title with INSERT COIN,
CREDIT 1 and PRESS START as the coin and START do their part, then a run through a junkyard at the board's 640 x 480, drawn in sprites as sharp as its own.
The commando runs, fires, leaps, kneels and throws as the stick and the three buttons tell him; robots made of washing machines and toasters come apart, and
a walking crane fires its boiler at him until he blows it up. paintings.py had the scenery, the title's picture and the figures painted. No photograph
shows the board's own start-up, so there's none. atomiswave_layout.py has the timing.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atomiswave_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from arcade_sprites import put, reel, scenery, shadow, spark, sprites, words  # noqa: E402
from big_blue_print import logo  # noqa: E402

W, H = L.DRAWN
GLASS = Glass(L.SCREEN_PX)
FLOOR = 414                                    # where they stand
STRETCH = 960                                  # how wide each painted stretch of the yard is
WHITE, GOLD, FLAME, EMBER, SMOKE = (255, 255, 255), (255, 232, 96), (255, 160, 30), (232, 74, 20), (112, 98, 102)
# The commando's poses; the robots' and the toasters'; the crane's
LEVEL, BREATH, FIRE, KICK, CROUCH, AIM, LEAP, FALL, THROW, CHEER = 0, 1, 2, 3, 10, 11, 12, 13, 14, 15
RUN = (4, 5, 6, 7, 8, 9)
HIT, APART, HOVER, DIVE, BROKEN = 4, 5, 6, 7, 8
STAND, STEP, SWING, WRECK = range(4)

# What the commando does from a frame on, and where he is along the yard
HERO = [(78, LEVEL), (108, RUN), (154, LEVEL), (172, RUN), (184, THROW), (192, LEVEL), (194, AIM), (214, RUN), (222, LEAP), (236, LEVEL), (236, CROUCH), (256, LEAP), (274, LEVEL), (279, THROW), (290, LEVEL), (306, CHEER)]
HERO_X = [(78, 150), (108, 150), (154, 560), (172, 560), (193, 720), (214, 720), (232, 596), (257, 596), (274, 740), (334, 740)]
JUMPS = [((144, 162), 84), ((222, 236), 92), ((256, 274), 118)]
CAMERA = [(78, 0), (112, 0), (156, 352), (172, 360), (196, 520), (214, 540), (236, 560), (334, 560)]
# The robots: when and where each comes in, where it is when it's shot, the blows it takes and when it comes apart
ROBOTS = [dict(path=[(78, 700), (126, 520), (140, 520)], blows=(122, 128), dead=134), dict(path=[(96, 1040), (150, 850), (176, 812)], blows=(162, 168), dead=173),
          dict(path=[(150, 1180), (196, 930), (204, 930)], blows=(), dead=199), dict(path=[(160, 1280), (196, 1010), (206, 1010)], blows=(), dead=202)]
TOASTERS = [dict(path=[(166, 980, 90), (196, 900, 150), (206, 872, 170)], blows=(202,), dead=205), dict(path=[(172, 1080, 60), (200, 960, 130), (214, 920, 142)], blows=(208,), dead=213)]
BOMBS = [(188, 740, 200, 965), (284, 760, 294, 985)]       # thrown from, and where and when it lands
CRANE = dict(path=[(206, 1330), (236, 1050), (262, 1030), (334, 1030)], swing=(214, 234), fires=223, blows=(240, 246, 252, 258, 270, 276), dead=294)
LANDED = 231                                   # the iron ball meets the road
LEFT = [(206, 1.0), (240, 0.9), (246, 0.8), (252, 0.7), (258, 0.6), (270, 0.5), (276, 0.4), (294, 0.0)]      # what each blow leaves the crane


def cut_out(path, scale, top, pale):
    """A stretch of the yard painted on magenta, at the board's pixels, top rows of its sky cut off, what stands above the road a little paler than the figures."""
    img = Image.open(path).convert("RGB")
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    rgb = np.asarray(img, float).copy()
    clear = np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1] > 84
    for c in (0, 2):                                                          # no magenta left along the edges
        edge = np.minimum(rgb[..., 0], rgb[..., 2]) > rgb[..., 1] + 14
        rgb[..., c] = np.where(edge, rgb[..., 1] + 14, rgb[..., c])
    row = np.arange(rgb.shape[0])[:, None, None]
    share = np.where(row < top + FLOOR - 24, pale, 0.0)
    rgb = rgb * (1 - share) + np.array((206, 196, 190.0)) * share
    out = Image.fromarray(rgb.astype("uint8")).quantize(160, Image.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE).convert("RGBA")
    out.putalpha(Image.fromarray((~clear * 255).astype("uint8")))
    return out.crop((0, top, STRETCH, top + H))


class Screens:
    def __init__(self, made_up, paintings):
        def path(name):
            return os.path.join(paintings, f"atomiswave_scrap_{name}.png")
        self.hero = sprites(path("hero"), 0.52, 64, 4, 4)
        self.robots, self.crane = sprites(path("foes"), 0.45, 64), sprites(path("crane"), 0.58, 64, 2, 2)
        self.far = scenery(path("far"), 0.53, (0, 24, 814, 24 + H), 160)
        self.near = Image.new("RGBA", (2 * STRETCH, H))
        cars, shed = cut_out(path("near1"), 0.625, 92, 0.16), cut_out(path("near2"), 0.625, 55, 0.16)
        self.near.paste(cars, (0, 0))
        self.near.paste(shed, (STRETCH, 0))
        row = np.arange(H)[:, None]                                            # the two yards' earth runs from one into the other
        join = np.where(row > FLOOR - 26, np.clip((np.arange(120)[None] - 0.0) / 120, 0, 1), np.asarray(shed.getchannel("A"), float)[:, :120] / 255)
        under = np.asarray(cars.crop((STRETCH - 120, 0, STRETCH, H)).transpose(Image.FLIP_LEFT_RIGHT).convert("RGB"), float)
        both = under * (1 - join[..., None]) + np.asarray(shed.crop((0, 0, 120, H)).convert("RGB"), float) * join[..., None]
        clear = np.where(row > FLOOR - 26, 255, np.asarray(shed.getchannel("A"))[:, :120])
        self.near.paste(Image.fromarray(np.dstack([both, clear]).clip(0, 255).astype("uint8")), (STRETCH, 0))
        self.art = scenery(path("keyart"), 0.48, (0, 0, 695, 521), 224)
        name = logo(made_up, "scrapcmd")
        self.logo = name.resize((530, round(530 * name.height / name.width)), Image.LANCZOS)
        self.tips = [self.tip(s, k) for k, s in enumerate(self.hero)]

    def tip(self, sprite, pose):
        """Where a pose's gun ends, from its middle and up from its feet."""
        img, middle, high = sprite
        solid = np.asarray(img.getchannel("A")) > 128
        ys, xs = np.where(solid[:round(high * 0.72)])
        k = xs >= xs.max() - 3
        return xs.max() - middle, high - ys[k].mean()

    # ---- The title -------------------------------------------------------------------------------------------------------------

    def title(self, f):
        """The title at frame f: the picture drifting slowly all the while it's up, round the loop, the game's name plate over it."""
        t = L.title_time(f) / (L.PLAY[0] + L.LENGTH - L.TITLE[0])
        x, y = round((self.art.width - W) * (0.1 + 0.8 * t)), round((self.art.height - H) * (0.9 - 0.8 * t))
        shade = np.ones((H, 1, 1))
        shade[330:, 0, 0] = np.linspace(1.0, 0.25, H - 330)
        img = Image.fromarray((np.asarray(self.art.crop((x, y, x + W, y + H)), float) * shade).astype("uint8"))
        at = ((W - self.logo.width) // 2, 20)
        dark = Image.new("RGBA", self.logo.size, (20, 10, 6, 0))
        dark.putalpha(self.logo.getchannel("A").point(lambda a: round(a * 0.6)))
        img.paste(dark, (at[0] + 5, at[1] + 7), dark)
        img.paste(self.logo, at, self.logo)
        credit = L.CREDIT <= f < L.TITLE[0]
        since = f - L.CREDIT if credit else L.title_time(f) - L.LENGTH + L.TITLE[0]                 # lit at frame 0, the card at rest
        if L.START <= f < L.TITLE[0] or since % 16 < 11:
            words(img, "PRESS START" if credit else "INSERT COIN", W // 2, 404, 42, FLAME, top=(255, 250, 200), thick=4)
        words(img, "© NINEBOLT / ZEPHYRIX", 24, 455, 17, WHITE, anchor="lm", face="arialbd.ttf", thick=2)
        words(img, "CREDIT 1" if credit else "CREDIT 0", W - 24, 455, 19, WHITE, anchor="rm", face="arialbd.ttf", thick=2)
        return img

    # ---- The run ---------------------------------------------------------------------------------------------------------------

    def pose(self, f):
        start, now = [(at, p) for at, p in HERO if at <= f][-1]
        fired = [at for at in L.SHOTS if at <= f < at + 3]
        if now == RUN:
            return RUN[(f - start) // 3 % 6]
        if now == LEVEL:
            return (FIRE if f == fired[-1] else KICK) if fired else (LEVEL, BREATH)[(f - start) // 9 % 2]
        return FALL if now == LEAP and f - start > 11 else now

    def height(self, f):
        for (a, b), high in JUMPS:
            if a <= f < b:
                t = phase(f, a, b)
                return high * 4 * t * (1 - t)
        return 0.0

    def muzzle(self, f):
        """Where the gun's end is at frame f, along the yard and up the screen."""
        dx, up = self.tips[self.pose(f)]
        return keyed(HERO_X, f) + dx, FLOOR - self.height(f) - up

    def soldier(self, img, f, camera):
        x, up, pose = keyed(HERO_X, f) - camera, self.height(f), self.pose(f)
        shadow(img, x, FLOOR, 46 - up * 0.16)
        back = 214 <= f < 222 or 224 <= f < 234
        sprite, middle, high = self.hero[pose]
        if 217 <= f < 222 and pose in RUN:                                     # away from the crane
            sprite, middle = sprite.transpose(Image.FLIP_LEFT_RIGHT), sprite.width - middle
        put(img, (sprite, middle, high), x - (4 if back else 0), FLOOR - up)
        d = ImageDraw.Draw(img)
        for at in L.SHOTS:
            if at <= f < at + 3:
                mx, my = self.muzzle(f)
                self.flash(d, mx - camera, my, f - at, -0.8 if pose == AIM else 0.0)
            if at + 1 <= f < at + 22:                                          # the spent case
                t = f - at - 1
                cx, cy = self.muzzle(at)
                cy = min(FLOOR - 3, cy - 7.0 * t + 0.62 * t * t)
                d.rectangle([cx - camera - 46 - 3.4 * t, cy - 2, cx - camera - 40 - 3.4 * t, cy + 1], fill=(246, 198, 70))

    @staticmethod
    def flash(d, x, y, age, lean):
        long, wide = (58, 20) if age == 0 else (38, 13)
        for share, colour in ((1.0, FLAME), (0.7, GOLD), (0.4, WHITE)):
            points = []
            for k in range(12):
                a = 2 * math.pi * k / 12
                r = 1.0 if k % 2 == 0 else 0.5
                px, py = (0.46 + 0.54 * math.cos(a) * r) * long * share, math.sin(a) * r * wide * share
                points.append((x + px * math.cos(lean) - py * math.sin(lean), y + px * math.sin(lean) + py * math.cos(lean)))
            d.polygon(points, fill=colour)

    def bullets(self, img, f, camera):
        """Each shot's bright streak, until it meets what it was fired at."""
        d = ImageDraw.Draw(img)
        for at in L.SHOTS:
            x, y = self.muzzle(at)
            up = self.pose(at) == AIM
            far = self.meets(at) - x
            gone = (f - at) * 42.0
            if 0 < gone < far:
                dx, dy = (0.72, -0.70) if up else (1.0, 0.0)
                sx, sy = x - camera + gone * dx, y + gone * dy
                for wide, long, colour in ((8, 44, FLAME), (4, 38, (255, 250, 190))):
                    d.line([sx, sy, sx + long * dx, sy + long * dy], fill=colour, width=wide)
            elif 0 <= gone - far < 42 * 5 and not up:
                spark(img, x - camera + far, y, int((gone - far) // 42), 30, (EMBER, FLAME, GOLD, WHITE), at, 9)

    def meets(self, at):
        """How far along the yard a shot goes: to the next machine standing."""
        x = self.muzzle(at)[0]
        ahead = [keyed(r["path"], at) - 56 for r in ROBOTS if at < r["dead"] and keyed(r["path"], at) > x]
        if 206 <= at < CRANE["dead"]:
            ahead.append(keyed(CRANE["path"], at) - (62 if self.muzzle(at)[1] > FLOOR - 130 else 140))      # its legs, or its boiler over them
        return min(ahead + [x + 560])

    def machines(self, img, f, camera):
        """The robots on foot, then those in the air."""
        for n, robot in enumerate(ROBOTS):
            self.machine(img, f, camera, keyed(robot["path"], f), FLOOR, robot, (0, 1, 2, 1), n)
        for n, robot in enumerate(TOASTERS):
            xs, ys = [(a, x) for a, x, _ in robot["path"]], [(a, y) for a, _, y in robot["path"]]
            self.machine(img, f, camera, keyed(xs, f), keyed(ys, f) + 60 + 9 * math.sin(f * 0.35 + n), robot, (HOVER, DIVE), n + 10)

    def machine(self, img, f, camera, x, foot, robot, walk, seed):
        if not robot["path"][0][0] <= f < robot["dead"] + 26:
            return
        flies = walk[0] == HOVER
        if f >= robot["dead"]:
            t = f - robot["dead"]
            if t < 12:
                put(img, self.robots[BROKEN if flies else APART], x - camera + t * 2, foot - t * (-3 if flies else 2), tint=FLAME if t < 4 else None)
            self.blast(img, x - camera, foot - (40 if flies else 62), t, 62 if flies else 92, seed)
            return
        struck = [at for at in robot["blows"] if at <= f < at + 5]
        pose = (walk[1] if flies else HIT) if struck else walk[f // (16 if flies else 5) % len(walk)]
        if not flies:
            shadow(img, x - camera, FLOOR, 52)
        put(img, self.robots[pose], x - camera + (4 if struck else 0), foot, tint=WHITE if struck and f - struck[0] < 2 else None, share=0.7)

    @staticmethod
    def blast(img, x, y, age, size, seed):
        """Something blown up: a white flash, fire that rolls up, then smoke; and bits thrown about."""
        if age >= 26:
            return
        rng = np.random.default_rng(seed + 400)
        smoke = img.copy()
        puffs = [(rng.random() * 6.28, rng.random() ** 0.6, 0.34 + 0.3 * rng.random(), rng.random()) for _ in range(13)]
        for layer, colour in enumerate((SMOKE, EMBER, FLAME, GOLD, WHITE)):
            life = (26, 17, 14, 10, 6)[layer]
            if age >= life:
                continue
            d = ImageDraw.Draw(smoke if layer == 0 else img)
            for a, out, big, late in puffs:
                grow = min(1.0, (age + 1) / 5)
                r = size * big * grow * (1.0, 0.92, 0.72, 0.5, 0.34)[layer] * (1 - max(0.0, (age - life * (0.5 + 0.3 * late)) / (life * 0.5)))
                if r > 1.5:
                    px, py = x + math.cos(a) * out * size * grow * 0.8, y + math.sin(a) * out * size * grow * 0.62 - age * (1.6 + 1.6 * late)
                    d.ellipse([px - r, py - r, px + r, py + r], fill=colour)
            if layer == 0:                                                     # smoke that thins as it goes
                img.paste(Image.blend(img, smoke, 0.8 * (1 - age / life) ** 0.7), (0, 0))
        d = ImageDraw.Draw(img)
        for k in range(12):
            a, fast = rng.random() * 3.14, 5 + 8 * rng.random()
            px, py = x + math.cos(a) * fast * age, y - math.sin(a) * fast * age + 0.55 * age * age
            if py < FLOOR:
                d.polygon([(px - 5, py), (px, py - 4), (px + 5, py + 1), (px + 1, py + 5)], fill=((188, 186, 190), (96, 92, 98), FLAME)[k % 3])

    def boss(self, img, f, camera):
        """The walking crane: it steps in, leans back and fires its boiler where he stood, takes his fire and goes up in flames."""
        if f < CRANE["path"][0][0]:
            return
        x, (a, b) = keyed(CRANE["path"], f) - camera, CRANE["swing"]
        wrecked = f >= CRANE["dead"]
        struck = any(at <= f < at + 2 for at in CRANE["blows"])
        pose = WRECK if wrecked else SWING if a <= f < b else (STAND, STEP)[(f - 206) // 9 % 2] if f < 236 else STAND
        shadow(img, x, FLOOR, 130)
        sink = 10 * smooth(phase(f, 300, 322)) if wrecked else 0
        shake = (2 if f % 2 else -2) * (struck or 294 <= f < 318)
        put(img, self.crane[pose], x + shake, FLOOR + sink, tint=WHITE if struck else FLAME if 294 <= f < 298 else None, share=0.55)
        if wrecked:
            for k in range(9):
                self.blast(img, x + (-96, 40, -20, 92, -60, 64, 4, -110, 80)[k], FLOOR - (190, 110, 240, 200, 90, 250, 150, 130, 70)[k], f - 294 - 4 * k, 96, 50 + k) if f >= 294 + 4 * k else None

    def thrown(self, img, f, camera):
        """The bombs in the air, the iron ball's blow on the road, and what they leave."""
        d = ImageDraw.Draw(img)
        for a, x0, b, x1 in BOMBS:
            if a <= f < b:
                t = phase(f, a, b)
                x, y = x0 + (x1 - x0) * t - camera, FLOOR - 110 - 110 * 4 * t * (1 - t) + 90 * t
                d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(34, 32, 40))
                d.ellipse([x - 5, y - 6, x, y - 1], fill=(190, 190, 200))
                d.ellipse([x - 3 + 9 * math.cos(f), y - 14, x + 4 + 9 * math.cos(f), y - 7], fill=GOLD)
            elif b <= f < b + 26 and b < 290:
                self.blast(img, x1 - camera, FLOOR - 50, f - b, 128, 90)
        if LANDED <= f < LANDED + 14:
            t = f - LANDED
            for k in range(-7, 8):
                px, py, r = 690 - camera + k * (7 + t * 3.0), FLOOR - 4 - max(0.0, (8 - abs(k)) * t * 1.7 - t * t * 0.7), 13 - t * 0.7
                d.ellipse([px - r, py - r, px + r, py + r], fill=((214, 178, 116), (240, 214, 158), (176, 134, 84))[k % 3])

    def shell(self, img, f, camera):
        """The iron ball the crane's boiler fires at him, from its mouth to the road."""
        if not CRANE["fires"] <= f < LANDED:
            return
        t = (f - CRANE["fires"] + 1) / (LANDED - CRANE["fires"])
        x0, y0 = keyed(CRANE["path"], f) - camera - 176, FLOOR - 226
        x, y = x0 + (690 - camera - x0) * t, y0 + (FLOOR - 24 - y0) * t ** 1.5
        d = ImageDraw.Draw(img)
        for k in range(5, 0, -1):                                              # its tail of fire
            s = max(0.0, t - 0.045 * k)
            px, py, r = x0 + (690 - camera - x0) * s, y0 + (FLOOR - 24 - y0) * s ** 1.5, 24 - 3.6 * k
            d.ellipse([px - r, py - r, px + r, py + r], fill=(GOLD, FLAME, FLAME, EMBER, EMBER)[k - 1])
        for r, colour, off in ((24, (38, 30, 36), 0), (20, (112, 78, 72), -2), (10, (190, 140, 112), -7)):
            d.ellipse([x - r + off, y - r + off, x + r + off, y + r + off], fill=colour)
        if f < CRANE["fires"] + 3:
            self.flash(d, x0 + 20, y0 + 4, f - CRANE["fires"], math.pi - 0.2)

    def panel(self, img, f):
        """The score, his arms, the clock, the crane's strength and the words over the run."""
        score = 45200 + 300 * sum(at <= f for r in ROBOTS + TOASTERS for at in r["blows"]) + 1500 * sum(r["dead"] <= f for r in ROBOTS + TOASTERS) + 50000 * (f >= 300)
        words(img, "1P", 26, 30, 24, (90, 190, 255), anchor="lm", thick=3)
        words(img, f"{score:07d}", 66, 30, 24, WHITE, anchor="lm", thick=3)
        words(img, "ARMS", 26, 60, 15, GOLD, anchor="lm", thick=2)
        words(img, str(200 - 7 * sum(at <= f for at in L.SHOTS)), 82, 59, 21, WHITE, anchor="lm", thick=2)
        words(img, "BOMB", 140, 60, 15, GOLD, anchor="lm", thick=2)
        words(img, str(3 - sum(at <= f for at in L.BOMBS)), 198, 59, 21, WHITE, anchor="lm", thick=2)
        words(img, str(59 - (f - L.PLAY[0]) // 30), W // 2, 34, 36, GOLD, top=WHITE, thick=3)
        if f % 30 < 20:
            words(img, "2P PRESS START", W - 26, 30, 20, GOLD, anchor="rm", thick=3)
        if 216 <= f < 304:
            d = ImageDraw.Draw(img)
            left = [v for at, v in LEFT if at <= f][-1]
            d.rectangle([W - 246, 444, W - 26, 462], fill=(20, 12, 16))
            d.rectangle([W - 242, 448, W - 242 + 212 * left, 458], fill=EMBER if left < 0.5 else FLAME)
            words(img, "CRUSHER", W - 246, 432, 16, WHITE, anchor="lm", thick=2)
        a, b = L.READY
        if a <= f < b:
            slide = round(500 * (1 - smooth(phase(f, a, a + 7))) - 560 * smooth(phase(f, b - 6, b)))
            words(img, "MISSION 1", W // 2 + slide, 190, 62, FLAME, top=(255, 250, 170), thick=5)
            words(img, "START!", W // 2 - slide, 252, 62, EMBER, top=(255, 226, 110), thick=5)
        if f >= 308:
            grow = 74 - 20 * smooth(phase(f, 308, 314))
            words(img, "MISSION", W // 2, 168, grow, FLAME, top=(255, 250, 170), thick=5)
            words(img, "COMPLETE!", W // 2, 226, grow, EMBER, top=(255, 226, 110), thick=5)

    def game(self, f):
        """A frame of the run."""
        camera = round(keyed(CAMERA, f))
        shake = (5 if f % 2 else -5) * (LANDED <= f < LANDED + 8) + (4 if f % 2 else -4) * (294 <= f < 316) + (3 if f % 2 else -3) * (200 <= f < 207)
        x = round(camera * 0.22)
        img = self.far.crop((x, 0, x + W, H))
        near = self.near.crop((camera, 0, camera + W, H))
        img.paste(near, (0, shake), near)
        self.boss(img, f, camera)
        self.machines(img, f, camera)
        self.shell(img, f, camera)
        self.soldier(img, f, camera)
        self.bullets(img, f, camera)
        self.thrown(img, f, camera)
        self.panel(img, f)
        return img

    def frame(self, f):
        """The tube at frame f of the clip, a little soft, as a tube's beam is, which also keeps it steadier when the launcher shrinks it."""
        return reel(L, f, self.title, self.game).filter(ImageFilter.GaussianBlur(0.6))
