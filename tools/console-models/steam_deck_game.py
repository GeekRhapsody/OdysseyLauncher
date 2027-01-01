"""The game on the Steam Deck card's screen, for steam_deck_screens.py: Titan Frame (made up: tools/made-up-games), remade in HD and
played from behind the giant robot.

It's played by the clip's own controls, frame for frame (steam_deck_layout.py): the left stick walks and sidesteps (stick() of
LEFT_STICK), the right stick turns and raises the aim, each pull of the trigger fires the cannon (two tanks, then the walker), a press
of the right trackpad locks the missiles on to the walker and the next lets them go, and the walker blows up as the Deck rumbles. The
ground is one texture in true perspective, so it slides as the robot walks. The paintings are Codex's (paintings.py: steam_titan_*).
"""

import math
import os
import random
import sys
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from scipy.ndimage import map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ds_lite_screens as shared  # noqa: E402
import steam_deck_layout as L  # noqa: E402

W, H = L.VIDEO_PX
LENS = 700                       # the camera's focal length, pixels
EYE = 11.0                       # its height over the ground, metres
LEVEL = 180                      # the horizon's height on the screen with the aim level
SIGHTS = (545, 262)              # where the cannon points, on the screen
TURN, RAISE = 0.027, 8.6         # the right stick's full push: radians across and pixels up, a frame
PACE, SIDESTEP = 0.42, 0.36      # the left stick's: metres forward and across, a frame
TEXELS = 26                      # the ground's pixels a metre
FRAME = dict(x=285, foot=865, tall=570, behind=14.0)   # the robot: on the screen, and how far it is before the camera
MUZZLE, PODS = (437, 303), ((198, 362), (372, 362))    # its cannon's mouth and its missile pods, on the screen
SHOT = 4                         # frames a shell flies for
MISSILES, FLIGHT = 6, 15         # how many, and the frames each flies for
TANK, WALKER = 9.5, 21.0         # heights, metres
WALKER_IN = 234                  # when it comes out of the dust
WALKER_FIRES = 241
AMBER, RED, WHITE, INK = (255, 168, 48), (255, 70, 50), (255, 255, 255), (30, 14, 12)
FONT = "AGENCYB.TTF"


@dataclass
class View:
    """Where the camera is at a frame."""
    x: float
    z: float
    yaw: float
    horizon: float
    steps: float                 # how far it has walked, for the robot's gait
    lean: float


def journey():
    """The camera at each frame of the game, from the sticks."""
    x = z = yaw = raised = steps = 0.0
    views = {}
    for f in range(L.PLAY[0], L.PLAY[1] + 10):
        (lx, ly), (rx, ry) = L.stick(f, L.LEFT_STICK), L.stick(f, L.RIGHT_STICK)
        yaw, raised = yaw + TURN * rx, raised + RAISE * ry
        across, ahead = SIDESTEP * lx, PACE * ly
        x += across * math.cos(yaw) + ahead * math.sin(yaw)
        z += ahead * math.cos(yaw) - across * math.sin(yaw)
        steps += math.hypot(across, ahead)
        views[f] = View(x, z, yaw, LEVEL + raised, steps, 2.6 * lx + 1.6 * rx)
    return views


def outlined(d, xy, text, size, fill=WHITE, anchor="lm", wide=3):
    d.text(xy, text, font=shared.font(FONT, size), fill=fill, anchor=anchor, stroke_width=wide, stroke_fill=INK)


def roomy(sprite, share=0.12):
    """A sprite with a clear margin round it, so that turning it doesn't cut its corners; its foot stays on the edge."""
    edge = round(share * sprite.width)
    out = Image.new("RGBA", (sprite.width + 2 * edge, sprite.height + edge))
    out.paste(sprite, (edge, edge))
    return out


class TitanFrame:
    def __init__(self):
        self.sky = shared.sized(self.painting("steam_titan_canyon"), width=1560)
        self.haze = np.asarray(self.sky.crop((0, self.sky.height - 12, self.sky.width, self.sky.height - 2)),
                               np.float32).mean((0, 1))
        self.mips = self.ground_mips()
        stand, _, _, pods = shared.cut_out("steam_titan_frame")
        k = FRAME["tall"] / stand.height
        self.robot, self.opened = (roomy(shared.sized(s, height=s.height * k)) for s in (stand, pods))
        self.tank, self.wreck, walker, self.fire = shared.cut_out("steam_titan_foes")
        self.walker = roomy(walker, 0.05)
        y, x = np.mgrid[-1:1:128j, -1:1:128j]
        self.ball = Image.fromarray((np.clip(1 - np.hypot(x, y), 0, 1) ** 1.3 * 255).astype(np.uint8), "L")
        self.views = journey()
        first, second, third = L.TRIGGER_PULLS
        self.tanks = [(first, self.ahead(first, 55.0)), (second, self.ahead(second, 52.0))]
        self.walker_at = self.ahead(third, 60.0)

    @staticmethod
    def painting(name):
        return Image.open(os.path.join(shared.PAINTINGS, name + ".png")).convert("RGB")

    def ground_mips(self):
        """The ground's texture at halving sizes, each tiled as its own mirror image, so that it has no seam."""
        tile = self.painting("steam_titan_ground").resize((1024, 1024), Image.LANCZOS)
        mips = []
        for level in range(7):
            a = np.asarray(tile.resize((1024 >> level,) * 2, Image.BOX), np.float32)
            a = np.concatenate([a, a[::-1]])
            mips.append(np.concatenate([a, a[:, ::-1]], 1))
        return mips

    def ahead(self, f, away):
        """The place on the ground the sights are on at frame f, so far away."""
        v = self.views[f]
        a = v.yaw + math.atan((SIGHTS[0] - W / 2) / LENS)
        return v.x + away * math.sin(a), v.z + away * math.cos(a)

    def seen(self, v, x, z):
        """A place on the ground: where it is on the screen, and how many pixels a metre is there."""
        dx, dz = x - v.x, z - v.z
        right, deep = dx * math.cos(v.yaw) - dz * math.sin(v.yaw), dx * math.sin(v.yaw) + dz * math.cos(v.yaw)
        k = LENS / max(4.0, deep)
        return W / 2 + right * k, v.horizon + EYE * k, k

    # ---- The world ---------------------------------------------------------------------------------------------------

    def land(self, v):
        """The canyon and the ground, a little out of focus: the machines stand out, and it doesn't shimmer in the grid."""
        img = Image.new("RGB", (W, H))
        img.paste(self.sky, (round(W / 2 - self.sky.width * 0.56 - LENS * v.yaw), round(v.horizon + 3 - self.sky.height)))
        y0 = max(0, int(v.horizon) + 3)
        rows = np.arange(y0, H)
        deep = LENS * EYE / (rows - v.horizon)
        right = (np.arange(W) - W / 2)[None] / LENS * deep[:, None]
        wx = v.x + right * math.cos(v.yaw) + deep[:, None] * math.sin(v.yaw)
        wz = v.z - right * math.sin(v.yaw) + deep[:, None] * math.cos(v.yaw)
        grain = TEXELS * np.sqrt(deep / LENS * deep ** 2 / (LENS * EYE))           # the ground's pixels to one of the screen's
        levels = np.clip(np.round(np.log2(grain) + 0.9), 0, len(self.mips) - 1).astype(int)
        out = np.empty((len(rows), W, 3), np.float32)
        for level in np.unique(levels):
            at, mip = levels == level, self.mips[level]
            uv = np.stack([wz[at], wx[at]]) * TEXELS / (1 << level)
            for c in range(3):
                out[at, :, c] = map_coordinates(mip[..., c], uv, order=1, mode="grid-wrap")
        clear = np.exp(-deep / 110)[:, None, None]
        img.paste(Image.fromarray(np.clip(out * clear + self.haze * (1 - clear), 0, 255).astype(np.uint8)), (0, y0))
        return img.filter(ImageFilter.GaussianBlur(0.9))

    def soft(self, img, x, y, r, colour, alpha):
        """A soft ball of a colour: smoke, dust or a glow."""
        if r < 1 or alpha <= 0:
            return
        size = max(2, round(2 * r))
        mask = self.ball.resize((size, size)).point(lambda a: round(a * min(1.0, alpha)))
        img.paste(colour, (round(x - r), round(y - r)), mask)

    def blast(self, img, x, y, size, age, turn=0):
        """An explosion, age frames old: it swells, turns and thins out to smoke."""
        if not 0 <= age < 30:
            return
        self.smoke(img, x, y - 1.2 * age, size * 0.5, age)
        k = 1 - (1 - min(1.0, (age + 1) / 9)) ** 2
        sprite = shared.sized(self.fire, width=size * (0.35 + 0.75 * k)).rotate(turn + 1.5 * age, Image.BICUBIC)
        fade = 1 - L.ease((age - 7) / 15)
        mask = sprite.getchannel("A").point(lambda a: round(a * fade))
        self.soft(img, x, y, size * 1.0, (255, 214, 120), 0.9 * (1 - age / 7))
        img.paste(sprite, (round(x - sprite.width / 2), round(y - sprite.height / 2)), mask)
        self.soft(img, x, y, size * 0.45, (255, 250, 220), 1.5 * (1 - age / 6))

    def smoke(self, img, x, y, r, age):
        rng = random.Random(7)
        for k in range(6):
            a, off = rng.uniform(0, 6.28), rng.uniform(0.2, 0.9) * r
            up = age * rng.uniform(0.6, 2.0)
            self.soft(img, x + off * math.cos(a), y + 0.5 * off * math.sin(a) - up, r * (0.5 + 0.03 * age),
                      (64, 42, 38), 0.55 * L.ease(age / 6) * (1 - L.ease((age - 14) / 16)))

    def plume(self, img, x, y, k, f):
        """The smoke that goes on rising from a wreck."""
        for n in range(7):
            t = ((f + 6 * n) % 42) / 42
            self.soft(img, x + (10 * math.sin(n * 2.1) + 22 * t) * k / 12, y - 15 * t * k, (1.6 + 3.2 * t) * k, (58, 40, 38),
                      0.6 * L.ease(t * 5) * (1 - t))

    def stand(self, img, sprite, x, foot, tall, alpha=1.0):
        """A machine standing on the ground over its shadow."""
        sprite = shared.sized(sprite, height=max(4, tall))
        shadow = self.ball.resize((round(sprite.width * 1.25), max(2, round(tall * 0.34)))).point(lambda a: round(a * 0.75 * alpha))
        img.paste((52, 22, 18), (round(x - shadow.width / 2), round(foot - shadow.height * 0.55)), shadow)
        mask = sprite.getchannel("A").point(lambda a: round(a * alpha))
        img.paste(sprite, (round(x - sprite.width / 2), round(foot - sprite.height)), mask)

    def draw_tank(self, img, v, f, pulled, place):
        x, foot, k = self.seen(v, *place)
        hit = f - pulled - SHOT
        tall = TANK * k
        self.stand(img, self.wreck if hit >= 3 else self.tank, x, foot, tall)
        if hit > 8:
            self.plume(img, x, foot - tall * 0.5, k, f)
        self.blast(img, x, foot - tall * 0.5, tall * 2.3, hit, turn=pulled)
        return x, foot - tall * 0.5

    def walker_place(self, f):
        x, z = self.walker_at
        nearer = 0.55 * max(0, min(L.RUMBLE[0], 276) - f)
        v = self.views[276]
        return x + nearer * math.sin(v.yaw), z + nearer * math.cos(v.yaw)

    def walker_eye(self, v, f):
        x, foot, k = self.seen(v, *self.walker_place(f))
        return x, foot - 0.58 * WALKER * k, k

    def draw_walker(self, img, v, f):
        """The walker: it strides out of the dust, and breaks up under the missiles."""
        if f < WALKER_IN:
            return
        x, foot, k = self.seen(v, *self.walker_place(f))
        gone = f - L.RUMBLE[0]
        stride = math.sin((f - WALKER_IN) * 0.42)
        fallen = L.ease(gone / 12)
        sprite = self.walker.rotate((1.6 * stride if gone < 0 else 0) + 7 * fallen, Image.BICUBIC)
        if fallen:                                                 # down on its broken legs, burnt black
            sprite = ImageEnhance.Brightness(sprite).enhance(1 - 0.72 * fallen)
            sprite = sprite.resize((sprite.width, round(sprite.height * (1 - 0.5 * fallen))), Image.LANCZOS)
        lifted = 0.5 * abs(stride) * k if gone < 0 else 0
        self.stand(img, sprite, x + (0.4 * stride * k if gone < 0 else 0), foot - lifted, WALKER * k * (1 - 0.5 * fallen),
                   L.ease((f - WALKER_IN) / 9))
        for n in range(5):                                         # the dust it comes out of
            self.soft(img, x + (n - 2) * 6 * k, foot - 2 * k, (5 + 0.14 * (f - WALKER_IN)) * k, (206, 122, 88),
                      0.8 * (1 - L.ease((f - WALKER_IN - 4) / 26)))
        if gone > 10:
            self.plume(img, x, foot - 4 * k, k * 1.6, f)
        for n, (dx, dy, late, size) in enumerate(((0, 11, 0, 20), (-7, 7, 3, 15), (7, 9, 5, 16), (0, 6, 8, 30), (3, 15, 12, 17))):
            self.blast(img, x + dx * k, foot - dy * k, size * k, gone - late, turn=70 * n)

    # ---- The player's --------------------------------------------------------------------------------------------------

    def shell(self, img, f, pulled, to):
        """The cannon's shell on its way, and the flash at the cannon's mouth."""
        age = f - pulled
        if not 0 <= age < SHOT + 1:
            return
        mx, my = MUZZLE
        self.soft(img, mx, my, 130 - 14 * age, (255, 186, 70), 1.6 - 0.3 * age)
        self.soft(img, mx, my, 66 - 9 * age, (255, 252, 225), 2.4 - 0.4 * age)
        a, b = max(0.05, (age - 0.5) / SHOT), min(1.0, (age + 1) / SHOT)
        if a < 1:
            ends = [(mx + (to[0] - mx) * t, my + (to[1] - my) * t) for t in (a, b)]
            d = ImageDraw.Draw(img)
            d.line(ends, fill=(255, 150, 40), width=round(20 - 2.6 * age))
            d.line(ends, fill=(255, 250, 205), width=round(10 - 1.2 * age))

    def missiles(self, img, f, to):
        d = ImageDraw.Draw(img)
        for n in range(MISSILES):
            t = (f - L.PAD_TAPS[1] - 1.2 * n) / FLIGHT
            if not 0 <= t < 1.5:
                continue
            (x0, y0), fan = PODS[n % 2], (-1, 1)[n % 2] * (60 + 50 * (n // 2))

            def at(s, x0=x0, y0=y0, fan=fan):
                u, w = 1 - s, s
                return (u ** 3 * x0 + 3 * u * u * w * (x0 + fan) + 3 * u * w * w * (to[0] + fan * 1.3) + w ** 3 * to[0],
                        u ** 3 * y0 + 3 * u * u * w * (y0 - 250) + 3 * u * w * w * (to[1] - 130) + w ** 3 * to[1])
            for s in np.arange(0, min(t, 1.0), 0.018):             # its trail, thinning out behind it
                old = (t - s) * FLIGHT
                self.soft(img, *at(s), (20 - 9 * s) * (0.75 + old / 14), (250, 232, 220), 0.6 * (1 - old / 17))
            if t < 1:
                x, y = at(t)
                self.soft(img, x, y, 46 - 22 * t, (255, 176, 70), 1.5)
                r = 11 - 5 * t
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 252, 226))

    def player(self, img, v, f):
        """The robot from behind: it rocks as it walks, leans as it turns, and kicks as the cannon fires."""
        fired = min((f - p for p in L.TRIGGER_PULLS if f >= p), default=99)
        kick = math.exp(-fired / 3.5)
        gait = v.steps * 0.62
        opened = L.PAD_TAPS[0] + 3 <= f < L.PAD_TAPS[1] + 14
        sprite = (self.opened if opened else self.robot).rotate(-0.8 * v.lean + 1.1 * math.sin(gait) - 1.5 * kick, Image.BICUBIC,
                                                               center=(self.robot.width * 0.5, self.robot.height * 0.9))
        x = FRAME["x"] + 7 * v.lean + 5 * math.sin(gait) - 7 * kick
        y = FRAME["foot"] - 9 * abs(math.cos(gait)) + 12 * kick
        img.paste(sprite, (round(x - sprite.width / 2), round(y - sprite.height)), sprite)

    def walker_shots(self, img, v, f):
        """The walker's two red shots, at where the robot was: it has stepped aside."""
        for n in range(2):
            age = f - WALKER_FIRES - 5 * n
            if not 0 <= age < 34:
                continue
            (x, y, k), was = self.walker_eye(v, f), self.views[WALKER_FIRES]
            away = math.hypot(v.x - was.x, v.z - was.z) * LENS / 26
            to = (FRAME["x"] - 40 - 60 * n - away, 520)
            if age < 7:
                ends = [(x + (to[0] - x) * t ** 1.7, y + 4 * k + (to[1] - y) * t ** 1.7) for t in (age / 7, (age + 1.1) / 8)]
                d = ImageDraw.Draw(img)
                d.line(ends, fill=RED, width=9 + 2 * age)
                d.line(ends, fill=(255, 226, 210), width=4 + age)
            else:
                self.blast(img, *to, 190, age - 7, turn=40 * n)

    # ---- What's over it ------------------------------------------------------------------------------------------------

    def sights(self, d, f):
        x, y = SIGHTS
        fired = min((f - p for p in L.TRIGGER_PULLS if f >= p), default=99)
        r = 24 + 12 * math.exp(-fired / 3)
        hot = any(p - 8 <= f < p + 8 for p in L.TRIGGER_PULLS)
        for colour, wide in ((INK, 8), (RED if hot else WHITE, 4)):
            for a in (0, 90, 180, 270):
                d.arc([x - r, y - r, x + r, y + r], a + 18, a + 72, fill=colour, width=wide)
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                d.line([(x + c * (r - 8), y + s * (r - 8)), (x + c * (r + 10), y + s * (r + 10))], fill=colour, width=wide)

    def lock(self, d, v, f):
        """The brackets that close on the walker as the trackpad is pressed."""
        t = (f - L.PAD_TAPS[0]) / 8
        if t < 0 or f >= L.RUMBLE[0] + 2:
            return
        x, y, k = self.walker_eye(v, f)
        r = 8.5 * k * (1 + 1.1 * (1 - L.ease(t)))
        held = t >= 1
        for colour, wide in ((INK, 11), (RED if held else AMBER, 6)):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    cx, cy = x + sx * r, y + sy * r
                    d.line([(cx - sx * 0.45 * r, cy), (cx, cy), (cx, cy - sy * 0.45 * r)], fill=colour, width=wide, joint="curve")
        if held:
            outlined(d, (x, y - r - 20), "LOCKED", 34, RED, "mm")

    def gauges(self, d, f):
        """The armour, what's left to fire, and the walker's own gauge while it's there."""
        shot = f >= WALKER_FIRES + 8
        outlined(d, (30, 36), "ARMOUR", 30)
        self.gauge(d, 126, 24, 190, 24, 0.86 if not shot else 0.78, AMBER)
        outlined(d, (930, 528), f"CANNON {36 - sum(f >= p for p in L.TRIGGER_PULLS)}", 34, WHITE, "rm")
        fired = min(MISSILES, max(0, math.ceil((f - L.PAD_TAPS[1]) / 1.2)))
        outlined(d, (930, 566), f"MISSILES {24 - fired}", 34, AMBER, "rm")
        if WALKER_IN + 4 <= f < L.RUMBLE[0] + 16:
            left = 1.0 - 0.3 * L.ease((f - L.TRIGGER_PULLS[2] - SHOT) / 4) - 0.7 * L.ease((f - L.RUMBLE[0]) / 10)
            outlined(d, (640, 36), "SIEGE WALKER", 30, WHITE, "rm")
            self.gauge(d, 656, 24, 274, 24, left, RED)

    @staticmethod
    def gauge(d, x, y, w, h, full, colour):
        d.rectangle([x - 3, y - 3, x + w + 3, y + h + 3], fill=INK)
        d.rectangle([x, y, x + w, y + h], fill=(92, 60, 54))
        if full > 0.01:
            d.rectangle([x, y, x + round(w * full), y + h], fill=colour)

    def words(self, img, f):
        """The mission's name as it starts, and its end."""
        for f0, f1, text, colour in ((L.PLAY[0] + 2, L.PLAY[0] + 26, "HOLD THE LINE", WHITE),
                                     (L.RUMBLE[0] + 14, L.PLAY[1] + 9, "TARGET DESTROYED", AMBER)):
            shown = L.ease((f - f0) / 4) * (1 - L.ease((f - f1 + 5) / 5))
            if shown > 0:
                over = img.copy()
                outlined(ImageDraw.Draw(over), (560, 112), text, 64, colour, "mm", 5)
                img.paste(Image.blend(img, over, shown))

    def frame(self, f):
        """The game at clip frame f."""
        v = self.views[f]
        img = self.land(v)
        eye = self.walker_eye(v, f)
        self.draw_walker(img, v, f)
        aimed = [self.draw_tank(img, v, f, pulled, place) for pulled, place in self.tanks] + [eye[:2]]
        self.walker_shots(img, v, f)
        for pulled, to in zip(L.TRIGGER_PULLS, aimed):
            self.shell(img, f, pulled, to)
        self.player(img, v, f)
        self.missiles(img, f, eye[:2])
        img = self.shaken(img, f)
        d = ImageDraw.Draw(img)
        self.lock(d, v, f)
        if f < L.RUMBLE[0]:
            self.sights(d, f)
        self.gauges(d, f)
        self.words(img, f)
        return img

    def shaken(self, img, f):
        """The picture jolts as the walker blows up (the Deck rumbles), and a little at each shot."""
        g = f - L.RUMBLE[0]
        fired = min((f - p for p in L.TRIGGER_PULLS if f >= p), default=99)
        big = 15 * math.exp(-g / 7) if g >= 0 else 5 * math.exp(-fired / 2)
        if big < 0.6:
            return img
        dx, dy = round(big * math.sin(f * 2.7)), round(big * math.cos(f * 3.4))
        edge = 16
        grown = img.resize((W + 2 * edge, H + 2 * edge), Image.BILINEAR)
        return grown.crop((edge + dx, edge + dy, edge + dx + W, edge + dy + H))
