"""What the FinalBurn Neo card's screen shows, frame by frame, for fbneo_video.py (the video) and fbneo_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Hoop Heroes, as the Neo Geo had its street basketball: its title with INSERT COIN, then the last seconds of a match at the
board's 320 x 224, with very big sprites and the board's trick of growing them, as the picture closes in on a dunk. The player's man, in orange, answers the stick and
the buttons: he spins round his marker (C), dunks a burning ball over a second (A), takes the ball back (B) and throws from far out as the clock runs down (A). Then
comes the board's own picture, as photographs of its screen show it, which it puts up between games. paintings.py had the court, the basket, the players' poses and
the title's picture painted. fbneo_layout.py has the timing.
"""

import colorsys
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fbneo_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from arcade_sprites import put, reel, scenery, shadow, shown, spark, sprites, title_card, words  # noqa: E402
from big_blue_print import drawn, logo  # noqa: E402

W, H = L.DRAWN
GLASS = Glass(L.SCREEN_PX)
WHITE, GOLD, FIRE, SKY = (255, 255, 255), (255, 226, 60), (255, 110, 20), (90, 170, 255)
FLOOR, UNDER_RIM = 204, 180                    # where the players run, and where they stand under the basket
# The player's man's poses, and his markers'
RUN, LOW, SPIN, GATHER, SPRING, RISE, COCK, SLAM, HANG, LAND, THROW, ROAR, PROUD = 0, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
GUARD, LUNGE, BLOCK, STUMBLE, SIT, CHASE, DESPAIR = 0, 2, 3, 4, 5, 6, 8
# What each does from a frame on (-1 running, -2 dribbling on the spot or on guard), and where they are along the court
ACE = [(78, -2), (103, -1), (130, SPIN), (138, -1), (156, GATHER), (160, SPRING), (166, RISE), (173, COCK), (184, SLAM), (189, HANG), (212, LAND), (219, ROAR), (238, -1), (249, LOW), (255, -1), (267, GATHER),
       (270, THROW), (286, PROUD), (300, ROAR)]
ACE_X = [(78, 128), (104, 128), (130, 208), (138, 236), (158, 330), (166, 348), (174, 366), (184, 384), (190, 430), (212, 430), (219, 414), (238, 400), (239, 196), (250, 240), (256, 238), (267, 196), (316, 196)]
ACE_UP = [(160, 0), (167, 30), (174, 50), (182, 56), (186, 48), (190, 28), (211, 28), (216, 0), (268, 0), (274, 17), (278, 17), (284, 0)]
MARK = [(78, -2), (126, LUNGE), (138, STUMBLE), (148, SIT), (238, -1), (251, STUMBLE), (262, SIT), (302, DESPAIR)]
MARK_X = [(78, 212), (104, 212), (126, 236), (132, 226), (138, 222), (148, 214), (238, 214), (239, 330), (250, 284), (262, 318), (316, 318)]
TALL = [(78, -2), (164, BLOCK), (185, STUMBLE), (194, SIT), (238, -2), (262, -1), (272, BLOCK), (288, DESPAIR)]      # the second marker, a man of other colours
TALL_X = [(78, 372), (150, 372), (164, 384), (184, 392), (194, 346), (238, 346), (239, 372), (262, 368), (272, 288), (316, 288)]
TALL_UP = [(165, 0), (174, 26), (185, 20), (194, 0), (272, 0), (279, 24), (286, 0)]
CAMERA = [(78, 46), (104, 46), (132, 116), (160, 196), (172, 222), (238, 222), (239, 146), (250, 150), (266, 142), (316, 148)]
CLOSER = [(160, 1.0), (176, 1.5), (190, 1.5), (202, 1.12), (214, 1.0)]                                # how much the picture is grown, round the dunk
RIM = (426.0, 52.0)                            # the basket's middle
STAND = (530.0, 184.0)                         # its pole's foot
BALL_OUT = (274, 300)                          # the last throw's flight
DUNKED, WON = 186, 300                         # the two scores
WORN = {"blue": 0.74, "skin": (0.62, 0.66), "hair": (30, 22, 24)}                                     # the second marker's: his kit's hue, his skin's shade


def recoloured(sprite):
    """The marker in the second marker's colours, as the board gave a sprite another palette: purple for blue, dark hair for fair, darker skin."""
    img, middle, high = sprite
    a = np.asarray(img).copy()
    for colour in np.unique(a[..., :3][a[..., 3] > 0].reshape(-1, 3), axis=0):
        h, s, v = colorsys.rgb_to_hsv(*(colour / 255.0))
        if 0.55 < h < 0.72 and s > 0.35:
            new = colorsys.hsv_to_rgb(WORN["blue"], s * 0.9, v)
        elif 0.02 < h < 0.11 and 0.15 < s < 0.75 and v > 0.35:
            new = tuple(c * WORN["skin"][0] for c in colorsys.hsv_to_rgb(h, min(1.0, s + 0.16), v))
        elif 0.11 <= h < 0.17 and s > 0.3 and v > 0.3:
            new = tuple(c * 0.25 for c in (v, v * 0.8, v * 0.85))
        else:
            continue
        a[(a[..., :3] == colour).all(-1), :3] = np.round(np.array(new) * 255).astype("uint8")
    return Image.fromarray(a), middle, high


def faced(sprite, left):
    """A sprite turned to face the other way."""
    img, middle, high = sprite
    return (img.transpose(Image.FLIP_LEFT_RIGHT), img.width - middle, high) if left else sprite


class Screens:
    def __init__(self, made_up, paintings):
        def path(name):
            return os.path.join(paintings, f"fbneo_hoop_{name}.png")
        self.ace = sprites(path("ace"), 0.36, 15, 4, 4)
        self.mark = sprites(path("rival"), 0.375, 15)
        self.tall = [recoloured(s) for s in self.mark]
        self.stand = sprites(path("props"), 0.39, 24, 2, 2)[:2]
        scored, middle, high = self.stand[1]                                                          # its painted ball goes: the match's own one falls there
        data = np.asarray(scored).copy()
        y, x = np.ogrid[:data.shape[0], :data.shape[1]]
        data[(x - 25) ** 2 + (y - 116) ** 2 < 20 ** 2] = 0
        self.stand[1] = (Image.fromarray(data), middle, high)
        self.ball, self.burning = sprites(path("props"), 0.064, 15, 2, 2)[2:]
        whole = Image.open(path("court"))
        court = scenery(path("court"), 0.36, (0, 84, round(whole.width * 0.36), 84 + H), 160)
        self.court = court.transpose(Image.FLIP_LEFT_RIGHT)                                           # the key at the right, under the basket
        self.art = scenery(path("keyart"), 0.262, (0, 0, 379, 242), 128)
        name = logo(made_up, "hoophero")
        self.logo = name.resize((236, round(236 * name.height / name.width)), Image.LANCZOS)
        self.boot = self.splash()

    def splash(self):
        """The board's own picture between games: NEO-GEO, what its cartridges held at most, and SNK."""
        img = Image.new("RGB", (W, H), "black")
        for svg, wide, y, colour in (("neogeo_logo.svg", 236, 72, WHITE), ("snk_logo.svg", 76, 172, (22, 100, 240))):
            word = drawn(svg, 200)
            cover = word.getchannel("A").resize((wide, round(wide * word.height / word.width)), Image.LANCZOS)
            img.paste(colour, ((W - wide) // 2, y - cover.height // 2), cover)
        for text, y in (("MAX 330 MEGA", 120), ("PRO-GEAR SPEC", 138)):
            words(img, text, W // 2, y, 17, WHITE, edge=(0, 0, 0), face="arialbd.ttf", thick=0)
        return img

    def title(self, f):
        return title_card(L, f, self.art, self.logo, 184, "© HOLLOWBROOK 1995", ((255, 130, 20), (255, 246, 170)))

    # ---- The match ---------------------------------------------------------------------------------------------------------

    def doing(self, script, f, still):
        """A player's pose at frame f: running through its frames, or shifting from foot to foot between two of them."""
        start, now = [(at, p) for at, p in script if at <= f][-1]
        if now == -1:
            return (RUN + (f - start) // 4 % 4) if still[0] == LOW else CHASE + (f - start) // 5 % 2
        if now == -2:
            return still[(f // 9) % len(still)]
        return now

    def depth(self, f):
        """How far down the picture the player's man stands: nearer the basket as he goes in, and back for the last play."""
        return keyed([(136, FLOOR), (158, UNDER_RIM), (238, UNDER_RIM), (239, FLOOR)], f)

    def ball_at(self, f):
        """The ball's place on the court, and whether it burns; None while the basket's net has it."""
        x, foot = keyed(ACE_X, f), self.depth(f) - keyed(ACE_UP, f)
        bounce = abs(math.cos((f - 78) * math.pi / 13))
        if f < 130 or 138 <= f < 156:
            return x + 33, foot - 7 - 34 * bounce, False
        if f < 138:
            return x - 26 + (f - 130) * 7, foot - 30, False                                          # round behind him as he spins
        if f < 186:
            held = keyed([(156, 0), (160, 1), (166, 2), (174, 3), (183, 4), (186, 5)], f)
            path = [(26, 54), (40, 92), (30, 106), (-22, 104), (-8, 100), (44, 42)]
            k = min(4, int(held))
            (x0, y0), (x1, y1) = path[k], path[k + 1]
            return x + x0 + (x1 - x0) * (held - k), foot - y0 - (y1 - y0) * (held - k), f >= 166
        if f < 192:
            return None
        if f < 238:
            t = f - 192
            return RIM[0] + t * 0.5, min(UNDER_RIM - 7, RIM[1] + 18 + t * t * 0.36) - 26 * abs(math.sin(max(0, t - 18) * 0.24)) * (t > 18) * 0.9 ** t * 4, False
        if f < L.STEAL + 2:
            return keyed(MARK_X, f) - 34, FLOOR - 8 - 30 * bounce, False                               # the marker's, as he runs the other way
        if f < 267:
            return x - 33, FLOOR - 7 - 32 * bounce, False
        if f < BALL_OUT[0]:
            t = phase(f, 267, BALL_OUT[0])
            return x + 8 + 12 * t, foot - 56 - 58 * t, False
        if f < BALL_OUT[1]:
            t = phase(f, *BALL_OUT)
            x0, y0 = keyed(ACE_X, BALL_OUT[0]) + 20, FLOOR - 17 - 114
            return x0 + (RIM[0] - x0) * t, y0 + (RIM[1] - y0) * t - 150 * t * (1 - t), True
        t = f - BALL_OUT[1]
        return (RIM[0], RIM[1] + 16 + t * t * 0.5, False) if t > 3 else None

    def crowd(self, img, f, camera):
        """The crowd on its feet, each block of it jumping in its own time, higher after a score, and the flashes of its cameras."""
        joy = max(smooth(phase(f, at, at + 6)) * (1 - smooth(phase(f, at + 34, at + 50))) for at in (DUNKED, WON))
        for n in range(-(camera % 24) // 24, W // 24 + 2):
            x = n * 24 - camera % 24
            k = n + camera // 24
            up = round((0.8 + 2.6 * joy) * abs(math.sin(f * (0.16 + 0.05 * joy) + k * 1.9)))
            if up and -24 < x < W:
                block = img.crop((max(0, x), 36, min(W, x + 24), 90))
                img.paste(block, (max(0, x), 36 - up))
        d = ImageDraw.Draw(img)
        rng = np.random.default_rng(f // 2)
        for _ in range(1 + round(7 * joy)):
            x, y = rng.integers(0, W), rng.integers(40, 86)
            if joy or f % 10 < 2:
                d.polygon([(x - 5, y), (x, y - 1), (x, y - 5), (x + 1, y - 1), (x + 5, y), (x + 1, y + 1), (x, y + 5), (x, y + 1)], fill=WHITE)

    def basket(self, img, f, camera):
        scored = any(at <= f < at + 9 for at in (DUNKED, WON))
        jolt = round(2.4 * math.sin(f * 2.2) * (1 - phase(f, DUNKED, DUNKED + 26))) if f >= DUNKED and f < DUNKED + 26 else 0
        sprite, middle, high = self.stand[1 if scored else 0]
        # the two drawings stand on the same pole: both are put down by its right edge
        img.paste(sprite, (round(STAND[0] + 22 - sprite.width - camera), round(STAND[1] - high + jolt)), sprite)

    def man(self, img, f, camera):
        """The player's man, with the fire he leaves in the air."""
        pose = self.doing(ACE, f, (LOW, LOW))
        left = 255 <= f < 267
        x, up = keyed(ACE_X, f) - camera, keyed(ACE_UP, f)
        foot = self.depth(f)
        shadow(img, x, foot - 1, 26 - up * 0.14)
        if 167 <= f < 190:
            for back, share, colour in ((9, 0.24, (255, 60, 10)), (6, 0.36, FIRE), (3, 0.5, GOLD)):
                layer = img.copy()
                put(layer, self.ace[self.doing(ACE, f - back, (LOW, LOW))], keyed(ACE_X, f - back) - camera, foot - keyed(ACE_UP, f - back), tint=colour, share=0.85)
                img.paste(Image.blend(img, layer, share), (0, 0))
        bob = (f // 9) % 2 if pose == LOW and f < 110 else 0
        put(img, faced(self.ace[pose], left), x, foot - up + bob)

    def marker(self, img, f, camera, script, places, rise, looks, foot):
        pose = self.doing(script, f, (GUARD, GUARD + 1))
        x, up = keyed(places, f) - camera, keyed(rise, f)
        if -70 < x < W + 70:
            shadow(img, x, foot - 1, 27 - up * 0.14)
            put(img, looks[pose], x, foot - up)

    def scene(self, f):
        """The court at frame f, without the scores over it."""
        camera = round(keyed(CAMERA, f))
        img = self.court.crop((camera, 0, camera + W, H))
        self.crowd(img, f, camera)
        self.basket(img, f, camera)
        self.marker(img, f, camera, TALL, TALL_X, TALL_UP, self.tall, 190 if f < 239 else 196)
        last = f >= 239
        if not last:
            self.marker(img, f, camera, MARK, MARK_X, [(0, 0)], self.mark, FLOOR - 4)
        self.man(img, f, camera)
        if last:
            self.marker(img, f, camera, MARK, MARK_X, [(0, 0)], self.mark, FLOOR + 4)
        ball = self.ball_at(f)
        if ball:
            x, y, burns = ball
            sprite, _, high = self.burning if burns else self.ball
            if burns:                                                                                 # its flames stream out behind it
                before = self.ball_at(f - 2)
                angle = -math.degrees(math.atan2(y - before[1], x - before[0])) if before else 0
                sprite = sprite.rotate(angle, Image.NEAREST, expand=True)
                r = (sprite.width - 15) * 0.32
                img.paste(sprite, (round(x - camera - sprite.width / 2 - r * math.cos(math.radians(angle))), round(y - sprite.height / 2 + r * math.sin(math.radians(angle)))), sprite)
            else:
                img.paste(sprite, (round(x - camera - sprite.width / 2), round(y - high / 2)), sprite)
        for at in (DUNKED, WON):
            if at <= f < at + 11:
                spark(img, RIM[0] - camera, RIM[1] + 8, f - at, 40 if at == DUNKED else 26, (FIRE, GOLD, WHITE), at, 12)
        return self.grown(img, f, camera)

    def grown(self, img, f, camera):
        """The picture closing in on the dunk, as the board grew its sprites and its ground, and shaken by it."""
        size = keyed(CLOSER, f)
        shake = (3 if f % 2 else -3) * (DUNKED <= f < DUNKED + 9)
        if size < 1.01 and not shake:
            return img
        w, h = W / size, H / size
        x = min(max(keyed(ACE_X, f) - camera - w * 0.45, 0), W - w)
        y = min(max(self.depth(f) - keyed(ACE_UP, f) - 54 - h * 0.52, 0), H - h)
        return img.transform(img.size, Image.EXTENT, (x, y + shake, x + w, y + shake + h), Image.NEAREST)

    def panel(self, img, f):
        """The two sides' scores with the clock between them, and the board's line along the foot."""
        d = ImageDraw.Draw(img)
        ours = 47 + 2 * (f >= DUNKED) + 3 * (f >= WON)
        for x0, x1, colour, shade in ((10, 124, (236, 104, 14), (150, 50, 4)), (W - 124, W - 10, (36, 76, 220), (14, 30, 124))):
            d.rectangle([x0 - 2, 8, x1 + 2, 29], fill=WHITE)
            d.rectangle([x0, 10, x1, 27], fill=shade)
            d.rectangle([x0, 10, x1, 17], fill=colour)
        lit = f >= DUNKED and any(at <= f < at + 24 for at in (DUNKED, WON)) and f % 6 < 3
        words(img, "HOME", 15, 19, 14, WHITE, anchor="lm")
        words(img, str(ours), 120, 19, 19, GOLD if not lit else WHITE, anchor="rm", top=WHITE)
        words(img, "AWAY", W - 15, 19, 14, WHITE, anchor="rm")
        words(img, "51", W - 120, 19, 19, GOLD, anchor="lm", top=WHITE)
        left = max(0.0, (WON - f) / L.FPS)
        d.rectangle([W // 2 - 31, 6, W // 2 + 31, 31], fill=WHITE)
        d.rectangle([W // 2 - 29, 8, W // 2 + 29, 29], fill=(16, 12, 20))
        words(img, f"0:{left:04.1f}", W // 2, 19, 18, (255, 50, 40) if f % 30 < 22 or left > 3 else WHITE, edge=(60, 6, 6), face="arialbd.ttf")
        words(img, "LEVEL-4", W // 2 - 20, 216, 10, WHITE, face="arialbd.ttf")
        words(img, "CREDIT 00", W - 60, 216, 10, WHITE, face="arialbd.ttf")
        self.calls(img, f)

    def calls(self, img, f):
        """The words over the match."""
        if 84 <= f < 106:
            words(img, "LAST PLAY!", W // 2, 74, 34, (255, 150, 20), top=(255, 250, 180), thick=3)
        for at, until, text, big in ((DUNKED + 3, 214, "SLAM!!", 56), (L.STEAL + 2, 266, "STEAL!", 36), (WON + 1, 330, "HOME WINS!", 33)):
            if at <= f < until:
                grow = big * (1.5 - 0.5 * smooth(phase(f, at, at + 5)))
                words(img, text, W // 2, 88 if at != DUNKED + 3 else 150, grow, (255, 70, 20) if f % 6 < 4 else GOLD, top=(255, 246, 150), thick=3)

    def game(self, f):
        img = self.scene(f)
        cut = 1 - abs(f - 238.5) / 5                                                                 # a flash as the picture cuts to the last play
        if cut > 0:
            img = Image.blend(img, Image.new("RGB", img.size, WHITE), cut)
        self.panel(img, f)
        return img

    def board_picture(self, f):
        """The board's picture, in from the match and out to the title through black."""
        black = Image.new("RGB", (W, H), "black")
        if f < L.BOOT[0]:
            return Image.blend(self.game(L.PLAY[1] - 1), black, smooth(phase(f, L.PLAY[1] - 1, L.BOOT[0] - 1)))
        if f < L.BOOT[1]:
            return Image.blend(black, self.boot, smooth(phase(f, L.BOOT[0], L.BOOT[0] + 3)))
        middle = (L.TITLE[0] + L.TITLE[1]) // 2
        if f < middle:
            return Image.blend(self.boot, black, smooth(phase(f, L.TITLE[0] - 1, middle - 1)))
        return Image.blend(black, self.title(f), smooth(phase(f, middle, L.TITLE[1])))

    def frame(self, f):
        """The tube at frame f of the clip."""
        return shown(self.board_picture(f) if f >= L.PLAY[1] else reel(L, f, self.title, self.game), L.SCREEN_PX)
