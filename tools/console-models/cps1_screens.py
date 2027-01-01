"""What the CPS-1's screen shows, frame by frame, for cps1_video.py (the video) and cps1_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Stormfist, a one-on-one fighter as the cabinet's own was: its title with INSERT COIN, CREDIT 1 and PRESS START
as the coin and START do their part, then a round of it in flat sprites at the board's 384 x 224, each fighter a handful of poses in 15 colours. The
player's fighter, Kira, answers the stick and the buttons: she walks in and jabs, kicks, steps back and guards, throws a ball of lightning, and ends
it with a leaping uppercut. paintings.py had her poses, the monk's and the stage painted. No photograph shows the board's own start-up, so there's
none. cps1_layout.py has the timing.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps1_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from arcade_sprites import bolt, put, rain, scenery, shadow, shown, spark, sprites, words  # noqa: E402
from big_blue_print import logo  # noqa: E402

W, H = L.DRAWN
GLASS = Glass(L.SCREEN_PX)
FLOOR = 206                                    # where the fighters stand
WHITE, GOLD, EMBER = (255, 255, 255), (255, 224, 40), (255, 140, 20)
BLUE = ((60, 110, 255), (170, 220, 255), WHITE)
STANCE, CROUCH, STEP, PUNCH, KICK, RISE, CAST, GUARD, WIN = range(9)                          # Kira's poses, in the sheet's order
PALM, BLOCK, FACE, BELLY, FLUNG, LYING = range(3, 9)                                          # the monk's, whose first three are as hers
# The round: each fighter's pose from a frame on (-1 standing and breathing, -2 walking), and where they are
KIRA = [(78, -1), (114, -2), (131, -1), (134, PUNCH), (140, -1), (143, PUNCH), (150, -1), (156, KICK), (165, -1), (167, -2), (173, GUARD), (184, -1), (190, CROUCH), (196, CAST), (211, -1),
        (215, -2), (230, STANCE), (232, KICK), (241, -1), (245, CROUCH), (250, RISE), (270, CROUCH), (274, -1), (284, WIN)]
KIRA_X = [(78, 158), (114, 158), (131, 218), (156, 220), (160, 226), (167, 224), (173, 206), (176, 206), (181, 196), (196, 194), (200, 200), (215, 200), (231, 262), (236, 268), (249, 270),
          (262, 292), (272, 296)]
MONK = [(78, -1), (135, FACE), (141, STANCE), (144, FACE), (151, STANCE), (158, FACE), (167, -2), (174, PALM), (183, -2), (194, -1), (205, BLOCK), (213, BELLY), (226, -1), (234, FACE), (248, STANCE),
        (252, FACE), (255, FLUNG), (278, LYING)]
MONK_X = [(78, 288), (135, 288), (139, 292), (144, 292), (148, 297), (158, 298), (164, 312), (168, 312), (174, 280), (182, 280), (194, 334), (213, 334), (218, 342), (234, 340), (240, 346), (252, 334),
          (278, 382), (300, 384)]
# The blows the monk takes: when, what his bar falls to, and where each lands on him
HITS = [(135, 0.93, -20, 78), (144, 0.86, -20, 78), (158, 0.70, -20, 78), (213, 0.44, -20, 62), (234, 0.27, -20, 78), (252, 0.0, -8, 70)]
BLOCKED = 175                                  # his palm on her guard
BALL = (199, 213)                              # the ball of lightning, from her hands to him
FLASHES = [(118, 5), (186, 4), (252, 9), (300, 5)]                                            # lightning over the whole sky: when, and for how long
NAMES = ("KIRA", "OSHO")


class Screens:
    def __init__(self, made_up, paintings):
        def path(name):
            return os.path.join(paintings, f"cps1_storm_{name}.png")
        self.kira, self.monk = sprites(path("kira"), 0.285), sprites(path("osho"), 0.285)
        self.stage = scenery(path("stage"), 0.30, (0, 62, 461, 286))
        self.bright = ImageEnhance.Brightness(ImageEnhance.Color(self.stage).enhance(0.55)).enhance(2.3)
        art = Image.open(os.path.join(made_up, "paintings", "stormfist", "keyart.png")).convert("RGB")
        self.art = art.resize((432, 288), Image.LANCZOS).quantize(72, Image.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE).convert("RGB")
        name = logo(made_up, "stormfst")
        self.logo = name.resize((300, round(300 * name.height / name.width)), Image.LANCZOS)

    def title(self, f):
        """The title: the two fighters meeting in the storm, the picture drifting slowly all the while it's up, round the loop."""
        t = phase(L.title_time(f), 0, L.PLAY[0] + L.LENGTH - L.TITLE[0])
        x, y = round(44 - 40 * t), round(10 + 8 * t)
        img = self.art.crop((x, y, x + W, y + H))
        shade = np.ones((H, 1, 1))
        shade[120:, 0, 0] = np.linspace(1.0, 0.25, H - 120)
        img = Image.fromarray((np.asarray(img, float) * shade).astype("uint8"))
        dark = Image.new("RGBA", self.logo.size, (4, 8, 30, 0))
        dark.putalpha(self.logo.getchannel("A").point(lambda a: min(255, a * 2)))
        at = ((W - self.logo.width) // 2, 88)
        img.paste(dark, at, dark)
        img.paste(self.logo, at, self.logo)
        credit = L.CREDIT <= f < L.TITLE[0]
        since = f - L.CREDIT if credit else L.title_time(f) - L.LENGTH + L.TITLE[0]             # lit at frame 0, the card at rest
        if L.START <= f < L.TITLE[0] or since % 16 < 11:
            words(img, "PUSH 1P START" if credit else "INSERT COIN", W // 2, 186, 21, EMBER, top=(255, 250, 160), thick=2)
        words(img, "© ZEPHYRIX 1993", 10, 213, 10, WHITE, anchor="lm", face="arialbd.ttf")
        words(img, "CREDIT 1" if credit else "CREDIT 0", W - 10, 213, 10, WHITE, anchor="rm", face="arialbd.ttf")
        return img

    def pose(self, script, f, rate=8):
        """A fighter's pose at frame f, standing and walking by turns."""
        start, now = [(at, p) for at, p in script if at <= f][-1]
        if now == -1:
            return (STANCE, CROUCH)[(f // rate) % 2]
        if now == -2:
            return (STEP, STANCE)[((f - start) // 5) % 2]
        return now

    def bars(self, img, f):
        """The two bars emptying from their outer ends, a red part where the last blow fell, the names, K.O. between them and the clock."""
        d = ImageDraw.Draw(img)
        health = (0.96 if f >= BLOCKED else 1.0, ([1.0] + [level for at, level, *_ in HITS if f >= at])[-1])
        was = (1.0 if f < BLOCKED + 12 else 0.96, ([1.0] + [level for at, level, *_ in HITS if f >= at + 14])[-1])
        for k, side in enumerate((-1, 1)):
            inner, outer = W // 2 + side * 15, W // 2 + side * 171
            d.rectangle([min(inner, outer) - 2, 19, max(inner, outer) + 2, 32], fill=WHITE)
            d.rectangle([min(inner, outer), 21, max(inner, outer), 30], fill=(150, 16, 20))
            for level, colour in ((was[k], (255, 255, 255)), (health[k], (255, 222, 20))):
                end = inner + (outer - inner) * level
                if level > 0.01:
                    d.rectangle([min(inner, end), 21, max(inner, end), 30], fill=colour)
            words(img, NAMES[k], outer, 41, 14, (255, 190, 30), anchor="lm" if side < 0 else "rm", top=(255, 255, 190))
        words(img, "K.O.", W // 2, 26, 11, (240, 40, 30), edge=WHITE, top=(255, 120, 60))
        words(img, str(99 - (max(0, f - 112) // 14)), W // 2, 47, 20, (255, 170, 30), top=(255, 250, 170), thick=2)
        words(img, "1P   24800", 20, 10, 10, WHITE, anchor="lm", face="arialbd.ttf")
        words(img, "HI  120000", W // 2 + 4, 10, 10, (255, 90, 80), face="arialbd.ttf")

    def ball(self, img, x, y, f):
        """The ball of lightning: a white heart in blue, crackling."""
        d = ImageDraw.Draw(img)
        for r, colour in ((17 + f % 2 * 2, (40, 70, 220)), (13, (90, 160, 255)), (8 + f % 2, (240, 250, 255))):
            d.ellipse([x - r, y - r * 0.9, x + r, y + r * 0.9], fill=colour)
        for k in range(4):
            a = (f * 0.9 + k * 1.57) % 6.28
            bolt(img, x, y, x + 25 * math.cos(a) - 6, y + 20 * math.sin(a), f * 11 + k, step=6.0, wild=8.0, widths=(2, 1))

    def game(self, f):
        """A frame of the round."""
        kx, mx = keyed(KIRA_X, f), keyed(MONK_X, f)
        up = 74 * math.sin(math.pi * phase(f, 250, 270)) if 250 <= f < 270 else 0.0
        flung = 44 * math.sin(math.pi * phase(f, 253, 278)) if 253 <= f < 278 else 0.0
        camera = round(min(self.stage.width - W, max(0, (kx + mx) / 2 - W / 2)))
        lit = any(at <= f < at + long and (f - at) % 4 < 2 for at, long in FLASHES)
        img = (self.bright if lit else self.stage).crop((camera, 0, camera + W, H))
        if lit:
            bolt(img, 300 - camera * 0.5, 0, 250 - camera * 0.5 + f % 7 * 9, 96, f, step=12.0, wild=18.0)
        kx, mx = kx - camera, mx - camera
        kira, monk = self.pose(KIRA, f), self.pose(MONK, f, 9)
        for x, high in ((kx, up), (mx, flung)):
            shadow(img, x, FLOOR - 1, 30 - high * 0.12)
        hurt = next((at for at, *_ in HITS if at <= f < at + 3), None)
        jolt = (2 if f % 2 else -2) if hurt else 0                            # a blow shakes whoever it lands on
        put(img, self.monk[monk], mx + jolt, FLOOR - flung, tint=WHITE if hurt and f == hurt else None)
        if 250 <= f < 264:
            for k in range(3):
                bolt(img, kx - 22 + 18 * k, FLOOR - 4, kx - 4 + 16 * k, FLOOR - up - 90, f * 5 + k, wild=14.0)
        put(img, self.kira[kira], kx, FLOOR - up)
        self.blows(img, f, kx, mx, up)
        img = rain(img, f, 3, 32, share=0.4)
        self.bars(img, f)
        self.calls(img, f)
        return img

    def blows(self, img, f, kx, mx, up):
        """The ball of lightning in her hands and on its way, and the burst of every blow."""
        if 190 <= f < BALL[0]:
            self.ball(img, kx + 20, FLOOR - 50, f)
        if BALL[0] <= f < BALL[1]:
            self.ball(img, kx + 44 + (mx - 26 - kx - 44) * phase(f, *BALL), FLOOR - 58, f)
        for n, (at, _, dx, high) in enumerate(HITS):
            if at <= f < at + 9:
                big = high < 78                                                # the lightning's own: bigger, and blue
                spark(img, mx + dx, FLOOR - high - (up * 0.5 if at == L.OVER else 0.0), f - at, 34 if big else 23, BLUE if big else (EMBER, GOLD, WHITE), n + 3)
        if BLOCKED <= f < BLOCKED + 7:
            spark(img, kx + 24, FLOOR - 66, f - BLOCKED, 17, ((40, 90, 240), (140, 200, 255), WHITE), 41, 7)

    def calls(self, img, f):
        """The words over the round."""
        if L.READY[0] <= f < L.READY[1]:
            words(img, "ROUND 1", W // 2, 96, 30, (255, 150, 20), top=(255, 255, 180), thick=2)
        elif L.GO[0] <= f < L.GO[1]:
            words(img, "FIGHT!", W // 2, 96, 36, (240, 50, 20), top=(255, 236, 90), thick=2)
        elif L.OVER + 20 <= f < L.OVER + 44:
            words(img, "K.O.", W // 2, 104, 54, (230, 30, 20), top=(255, 200, 60), thick=3)
        elif f >= L.OVER + 48:
            words(img, "KIRA WINS", W // 2, 92, 30, (40, 110, 255), top=(230, 250, 255), thick=2)
        if 145 <= f < 166:
            words(img, f"{3 if f >= 159 else 2} HITS", 22, 62, 18, (255, 90, 20), anchor="lm", top=(255, 240, 120), thick=2)

    def drawn(self, f):
        """The board's own picture at frame f of the clip."""
        (p0, p1), (b0, b1) = L.PLAY, L.TITLE
        white, black = (Image.new("RGB", (W, H), colour) for colour in ("white", "black"))
        if f < p0:
            return Image.blend(self.title(f), white, smooth(phase(f, L.START + 1, p0)))
        if f < p1:
            return Image.blend(self.game(f), white, 1 - smooth(phase(f, p0, p0 + 8)))
        middle = (b0 + b1) // 2
        if f < middle:
            return Image.blend(self.game(p1 - 1), black, smooth(phase(f, b0 - 1, middle - 1)))
        return Image.blend(black, self.title(f), smooth(phase(f, middle, b1)))

    def frame(self, f):
        """The tube at frame f of the clip."""
        return shown(self.drawn(f), L.SCREEN_PX)
