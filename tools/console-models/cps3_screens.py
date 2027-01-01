"""What the CPS-3's screen shows, frame by frame, for cps3_video.py (the video) and cps3_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Ironpetal, a duel of swords: its title with INSERT COIN, CREDIT 1 and PRESS START as the coin and START do their
part, then a round at the board's 384 x 224. Every game on this board was a one-on-one fight, known for how smoothly it moved, and its first, Warzard,
set a hero against a giant; so Sayo, the swordswoman the player has, fights a samurai twice her size under cherry trees. Her strokes go through four
drawings each with the blade's sweep and the shadows she leaves behind, and both of them breathe and sway on every frame. She answers the stick and the
buttons. paintings.py had the stage, the title's picture and their poses painted. No photograph shows the board's own start-up, so there's none.
cps3_layout.py has the timing.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps3_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from arcade_sprites import crescent, put, reel, scenery, shadow, shown, spark, sprites, title_card, words  # noqa: E402
from big_blue_print import logo  # noqa: E402

W, H = L.DRAWN
GLASS = Glass(L.SCREEN_PX)
FLOOR = 208                                    # where they stand
WHITE, GOLD, ROSE, PETAL, BLOOD = (255, 255, 255), (255, 226, 70), (255, 120, 176), (255, 186, 214), (230, 30, 70)
# Sayo's poses: the first sheet's, then her strokes from 16 on, four drawings to each
REST, STEP, BLOCK, SPRING, DIVE, LAND, HIT, SLIDE, SHEATHE, CALM = 0, 4, 8, 9, 10, 11, 12, 13, 14, 15
LEVEL, RISING, SPIN, FALL = 16, 20, 24, 28
# The giant's
STAND, SHIFT, TREAD, HIGH, SWING, SMITE, REEL, KNEEL, SLUMP = range(9)

# What each does from a frame on: a pose, or a run of poses (first, how many, frames each, over and over or once)
SAYO = [(78, (REST, 4, 6, True)), (110, (STEP, 4, 4, True)), (127, (LEVEL, 4, 2, False)), (137, (LEVEL, 4, 2, False)), (146, SPRING), (158, LAND), (162, (STEP, 4, 2, True)), (168, (RISING, 4, 3, False)),
        (182, (SPIN, 4, 3, False)), (196, (REST, 4, 6, True)), (209, BLOCK), (217, SLIDE), (225, LAND), (228, SPRING), (236, DIVE), (241, (FALL, 4, 2, False)), (250, LAND), (254, (LEVEL, 4, 1, False)),
        (262, (SPIN, 4, 2, True)), (286, (FALL + 3, 1, 1, False)), (298, SHEATHE), (312, CALM)]
SAYO_X = [(78, 104), (110, 104), (126, 178), (146, 184), (158, 128), (162, 128), (168, 200), (182, 212), (196, 214), (209, 206), (216, 206), (224, 172), (228, 174), (244, 236), (250, 238), (256, 240), (262, 262),
          (268, 352), (274, 256), (280, 358), (286, 392), (334, 392)]
JUMPS = [((146, 158), 44), ((228, 242), 62)]
OGRE = [(78, 0), (129, REEL), (135, STAND), (140, REEL), (147, HIGH), (155, SWING), (158, SMITE), (171, REEL), (181, 0), (186, REEL), (198, TREAD), (204, HIGH), (213, SWING), (216, SMITE), (232, 0), (243, REEL),
        (252, 0), (260, REEL), (290, KNEEL), (306, SLUMP)]
OGRE_X = [(78, 322), (110, 322), (126, 292), (129, 292), (134, 300), (147, 296), (157, 276), (171, 276), (180, 296), (186, 298), (197, 312), (212, 292), (232, 292), (243, 294), (251, 306), (260, 308), (290, 302), (334, 300)]
CAMERA = [(78, 24), (126, 26), (200, 30), (262, 42), (286, 52), (334, 52)]      # how far along the stage the picture starts
CUTS = [(130, 262, 128, 18), (140, 264, 122, 20), (172, 268, 110, 24), (186, 280, 128, 20), (190, 284, 112, 22), (243, 274, 92, 26)]      # each stroke that lands: when, where, how big
STORM = [(262 + 3 * k, 300 + (-26, 18, -8, 30, -20, 10, -30, 22)[k], (92, 132, 70, 112, 148, 84, 120, 100)[k], 24) for k in range(8)]
CLASHES = [(158, 222, 198), (216, 226, 148)]   # his sword on the ground, and on her guard
SWEEPS = [                                     # each stroke's crescent: when, its middle from hers (across and up), its size, its way round
    (129, 18, 62, 58, 168, -28), (139, 18, 62, 58, -40, 150), (171, 14, 66, 66, -70, 112), (185, 8, 58, 60, 196, -20), (189, 8, 58, 60, 196, -20), (242, 14, 66, 66, 128, -66)]
SUPER = (254, 290)                             # her last art
LEFT = [(78, 1.0), (130, 0.93), (140, 0.86), (172, 0.76), (186, 0.68), (190, 0.61), (243, 0.49), (262, 0.42), (283, 0.0)]      # what each blow leaves him


class Screens:
    def __init__(self, made_up, paintings):
        def path(name):
            return os.path.join(paintings, f"cps3_petal_{name}.png")
        self.sayo = sprites(path("sayo1"), 0.40, 24, 4, 4) + sprites(path("sayo2"), 0.40, 24, 4, 4)
        self.ogre = sprites(path("ogre"), 0.475, 24)
        stage = scenery(path("stage"), 0.285, (0, 68, 437, 292), 192)
        self.stage = Image.blend(stage, Image.new("RGB", stage.size, (170, 176, 206)), 0.24)           # a little paler than the fighters
        self.art = scenery(path("keyart"), 0.282, (0, 20, 433, 288), 160)
        name = logo(made_up, "ironptl")
        self.logo = name.resize((270, round(270 * name.height / name.width)), Image.LANCZOS)
        rng = np.random.default_rng(3)
        self.petals = np.stack([rng.random(64) * 460, rng.random(64) * 250, 0.5 + rng.random(64), rng.random(64) * 6.28], 1)

    def title(self, f):
        return self.blossom(title_card(L, f, self.art, self.logo, 190, "© HANABIRA", ((255, 110, 150), (255, 240, 246))), L.title_time(f), 0)

    def blossom(self, img, f, storm):
        """Petals on the wind, all the time; storm (0 to 1) drives them round and round."""
        d = ImageDraw.Draw(img)
        for n, (x, y, fast, turn) in enumerate(self.petals):
            px = (x - f * (1.3 + 5.5 * storm) * fast + 9 * math.sin(f * 0.07 * fast + turn)) % 460 - 30
            py = (y + f * (0.9 - 0.5 * storm) * fast + 5 * math.sin(f * 0.11 + turn)) % 250 - 14
            long, wide = 2.6 + fast, 1.0 + abs(math.sin(f * 0.16 * fast + turn)) * 1.6
            a = f * 0.09 * fast + turn
            dx, dy = math.cos(a), math.sin(a)
            d.polygon([(px + dx * long, py + dy * long), (px - dy * wide, py + dx * wide), (px - dx * long, py - dy * long), (px + dy * wide, py - dx * wide)],
                      fill=(PETAL, ROSE, (255, 222, 234))[n % 3])
        return img

    def doing(self, script, f):
        """A fighter's pose at frame f, and since when."""
        start, now = [(at, p) for at, p in script if at <= f][-1]
        if isinstance(now, tuple):
            first, count, each, over = now
            k = (f - start) // each
            return first + (k % count if over else min(k, count - 1)), start
        return now, start

    def alive(self, sprite, f, breath, sway, beat=40.0):
        """A sprite breathing and swaying at frame f: it rises and falls a pixel or two, and its upper rows lean with the wind."""
        img, middle, high = sprite
        tall = high + round(breath * math.sin(f * 6.283 / beat))
        img = img.resize((img.width, tall), Image.NEAREST)
        pad = math.ceil(sway) + 1
        data = np.zeros((tall, img.width + 2 * pad, 4), "uint8")
        data[:, pad:-pad] = np.asarray(img)
        for row in range(tall):
            up = 1 - row / tall
            by = round(sway * up * up * math.sin(f * 6.283 / beat + 1.2 - 2.2 * up))
            data[row] = np.roll(data[row], by, axis=0)
        return Image.fromarray(data), middle + pad, tall

    def height(self, f):
        for (a, b), high in JUMPS:
            if a <= f < b:
                t = phase(f, a, b)
                return high * 4 * t * (1 - t)
        return 0.0

    def heroine(self, img, f, camera):
        """Sayo, with the shadows she leaves as she strikes."""
        pose, _ = self.doing(SAYO, f)
        x, up = keyed(SAYO_X, f) - camera, self.height(f)
        shadow(img, x, FLOOR - 1, 30 - up * 0.12)
        fast = pose >= LEVEL and f < 290 or pose in (SPRING, DIVE)
        if fast:
            for back, share in ((6, 0.30), (4, 0.42), (2, 0.55)):
                ghost = self.sayo[self.doing(SAYO, f - back)[0]]
                layer = img.copy()
                put(layer, ghost, keyed(SAYO_X, f - back) - camera, FLOOR - self.height(f - back), tint=(ROSE, (190, 110, 250), (110, 150, 255))[back // 2 - 1], share=0.8)
                img.paste(Image.blend(img, layer, share), (0, 0))
        left = f >= 268 and (f < 274 or 280 <= f < 286)                                                       # back through him, she faces the other way
        img_, middle, high = self.sayo[pose]
        if left and f < 274:
            img_, middle = img_.transpose(Image.FLIP_LEFT_RIGHT), img_.width - middle
        sprite = (img_, middle, high) if fast else self.alive((img_, middle, high), f, 1.0, 2.0 if pose < 8 or pose >= SHEATHE else 1.0)
        put(img, sprite, x, FLOOR - up)

    def giant(self, img, f, camera):
        pose, start = self.doing(OGRE, f)
        x = keyed(OGRE_X, f) - camera
        struck = any(at <= f < at + 2 for at, *_ in CUTS) or (SUPER[0] + 8 <= f < 286 and f % 3 == 0)
        jolt = (2 if f % 2 else -2) if struck or (pose == SMITE and f - start < 4) else 0
        shadow(img, x, FLOOR - 1, 56)
        sprite = self.ogre[(STAND, SHIFT)[(f - start) // 14 % 2] if pose == STAND else pose]
        put(img, self.alive(sprite, f, 2.0 if pose in (STAND, KNEEL) else 1.0, 2.0, 54.0), x + jolt, FLOOR, tint=WHITE if struck else None, share=0.55)

    def strokes(self, img, f, camera):
        """The blade's sweeps, the blows they land, and his sword on the ground and on her guard."""
        for at, dx, dy, r, a0, a1 in SWEEPS:
            if at <= f < at + 7:
                t = min(1.0, (f - at + 1) / 3)
                tail = a0 + (a1 - a0) * 0.9 * max(0.0, (f - at - 2) / 4)
                crescent(img, keyed(SAYO_X, f) - camera + dx, FLOOR - self.height(f) - dy, r, tail, a0 + (a1 - a0) * t, 26 if t == 1.0 else 18, (ROSE, (255, 214, 232), WHITE), 0.82)
        for n, (at, x, y, size) in enumerate(CUTS + STORM):
            if at <= f < at + 9:
                spark(img, x - camera, y, f - at, size, (BLOOD, ROSE, (255, 236, 200), WHITE), n + 21, 10)
        d = ImageDraw.Draw(img)
        for n, (at, x, y) in enumerate(CLASHES):
            if at <= f < at + 10:
                t = f - at
                spark(img, x - camera, y, t, 22, ((90, 130, 255), (170, 220, 255), WHITE) if n else ((150, 120, 100), (214, 190, 160), (250, 236, 210)), n + 60, 12)
                if not n:
                    for k in range(-5, 6):
                        px, py = x - camera + k * (4 + t * 2.1), FLOOR - 3 - max(0.0, (6 - abs(k)) * t * 1.5 - t * t * 0.4)
                        d.ellipse([px - 5 + t * 0.3, py - 4 + t * 0.3, px + 5 - t * 0.3, py + 4 - t * 0.3], fill=((186, 162, 140), (226, 206, 184))[k % 2])

    def art_of_petals(self, img, f, camera):
        """Her last art: the stage goes dark, a ring of light closes on her, and the giant is cut from every side."""
        dark = smooth(phase(f, SUPER[0], SUPER[0] + 4)) * (1 - smooth(phase(f, SUPER[1] - 8, SUPER[1])))
        if dark:
            img.paste(Image.blend(img, Image.new("RGB", img.size, (44, 6, 46)), 0.72 * dark), (0, 0))
        d = ImageDraw.Draw(img)
        if SUPER[0] <= f < SUPER[0] + 9:
            t, x, y = f - SUPER[0], keyed(SAYO_X, f) - camera, FLOOR - 62
            for k in range(14):
                a = k * 0.4488 + f * 0.05
                far = 250 - t * 22
                d.polygon([(x + far * math.cos(a), y + far * math.sin(a)), (x + (far - 74) * math.cos(a + 0.03), y + (far - 74) * math.sin(a + 0.03)), (x + (far - 74) * math.cos(a - 0.03), y + (far - 74) * math.sin(a - 0.03))],
                          fill=(PETAL, WHITE)[k % 2])
            r = 8 + t * 4
            d.ellipse([x - r, y - r, x + r, y + r], outline=WHITE, width=3)

    def slashes(self, img, f, camera):
        """The cuts of her last art, each a line of light across him."""
        d = ImageDraw.Draw(img)
        for n, (at, x, y, _) in enumerate(STORM):
            if at <= f < at + 7:
                t = (f - at) / 7
                a = (0.5, 2.5, -0.2, 0.9, 2.1, 0.1, 2.8, -0.6)[n]
                dx, dy, wide = math.cos(a) * 104, math.sin(a) * 74, 5.0 * (1 - t)
                for grow, colour in ((1.8, ROSE), (1.0, WHITE)):
                    d.polygon([(x - camera - dx, y - dy), (x - camera + wide * grow * math.sin(a), y - wide * grow * math.cos(a)), (x - camera + dx, y + dy), (x - camera - wide * grow * math.sin(a), y + wide * grow * math.cos(a))], fill=colour)

    def panel(self, img, f):
        """Both fighters' strength, their names, the clock, her petals and the count of her blows."""
        d = ImageDraw.Draw(img)
        left = [v for at, v in LEFT if at <= f][-1]
        last = [at for at, _ in LEFT if at <= f][-1]
        before = ([1.0] + [v for at, v in LEFT if at < last])[-1]
        slow = before + (left - before) * smooth(phase(f, last + 6, last + 22))
        for x0, x1, level, trail in ((14, 166, 0.9 if f >= 216 else 1.0, 1.0), (W - 166, W - 14, left, slow)):
            d.polygon([(x0 - 3, 14), (x1 + 3, 14), (x1 + 3, 27), (x0 - 3, 27)], fill=(250, 246, 236))
            d.rectangle([x0 - 1, 16, x1 + 1, 25], fill=(74, 8, 26))
            near, far = (x1, -1) if x0 < W / 2 else (x0, 1)
            for share, colour in ((trail if x0 > W / 2 else level, (236, 60, 40)), (level, (255, 206, 40))):
                if share > 0.01:
                    d.rectangle([*sorted((near, near + far * 152 * share))[:1], 17, sorted((near, near + far * 152 * share))[1], 24], fill=colour)
                    if colour[1] > 100:
                        d.rectangle([*sorted((near, near + far * 152 * share))[:1], 17, sorted((near, near + far * 152 * share))[1], 19], fill=(255, 244, 150))
        words(img, str(77 - (f - L.PLAY[0]) // 30), W // 2, 21, 21, GOLD, top=WHITE, thick=2)
        words(img, "SAYO", 14, 36, 11, WHITE, edge=(90, 10, 50), anchor="lm")
        words(img, "GENKURO", W - 14, 36, 11, WHITE, edge=(90, 10, 50), anchor="rm")
        charge = keyed([(78, 0.55), (130, 0.6), (190, 0.9), (243, 1.0), (254, 1.0), (257, 0.0), (334, 0.05)], f)
        d.rectangle([12, 211, 118, 219], fill=(250, 246, 236))
        d.rectangle([14, 213, 116, 217], fill=(40, 10, 60))
        d.rectangle([14, 213, 14 + 102 * charge, 217], fill=(255, 90, 170) if charge < 0.99 or f % 6 < 3 else WHITE)
        self.calls(img, f)

    def calls(self, img, f):
        """The words over the duel."""
        (a, b), (c, e) = L.READY, L.GO
        if a <= f < b:
            words(img, "DUEL 1", W // 2, 92, 34, (255, 90, 150), top=WHITE, thick=3)
        elif c <= f < e:
            words(img, "DRAW!", W // 2, 92, 44 if f < c + 3 else 38, (255, 60, 60), top=(255, 240, 170), thick=3)
        landed = [at for at, *_ in CUTS + STORM if at <= f]
        runs = [0]
        for p, q in zip(landed, landed[1:]):
            runs.append(runs[-1] + 1 if q - p < 20 else 0)
        if landed and runs[-1] and f < landed[-1] + 24:
            words(img, str(runs[-1] + 1), 30, 72, 32, (255, 110, 30), top=(255, 250, 170), thick=2)
            words(img, "CUTS", 52, 79, 14, (255, 110, 30), anchor="lm", top=(255, 250, 170), thick=2)
        if f >= 300:
            grow = 46 - 12 * smooth(phase(f, 300, 305))
            words(img, "ONE STROKE", W // 2, 88, grow, (236, 40, 70), top=(255, 236, 244), thick=3)

    def game(self, f):
        """A frame of the duel."""
        camera = round(keyed(CAMERA, f))
        img = self.stage.crop((camera, 0, camera + W, H))
        self.art_of_petals(img, f, camera)
        self.giant(img, f, camera)
        self.heroine(img, f, camera)
        self.strokes(img, f, camera)
        self.slashes(img, f, camera)
        shake = (3 if f % 2 else -3) * (158 <= f < 165) + (2 if f % 2 else -2) * (262 <= f < 286)
        if shake:
            img = img.transform(img.size, Image.AFFINE, (1, 0, 0, 0, 1, shake))
        storm = smooth(phase(f, SUPER[0], SUPER[0] + 8)) * (1 - 0.6 * smooth(phase(f, 300, 330)))
        img = self.blossom(img, f, storm)
        self.panel(img, f)
        return img

    def frame(self, f):
        """The tube at frame f of the clip."""
        return shown(reel(L, f, self.title, self.game), L.SCREEN_PX)
