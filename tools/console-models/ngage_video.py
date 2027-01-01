"""The console theme's N-Gage card's video (godot/themes/console/videos/ngage.mp4): the LCD through the card's focused clip,
which the launcher plays on the model's `video` material, starting it again each time the clip loops (A6 Card videos).

It follows the clip (ngage.py) frame for frame, by the timing in ngage_layout.py: the screen lights as the power key is
held, NOKIA comes up on white, then the phone's menu, its frame moving with the D-pad to the game's icon; the game's
title, until 5 is pressed; and a round of it, the player's plane flown by the D-pad, 5 firing and 7 dropping a bomb
that clears the screen, until the power key is held again and the picture goes. The screen is off in the first and the
last frames, so the loop is seamless.

The game is Vermilion Squadron (tools/made-up-games), its ground and aircraft paintings.py's `ws_verm_ground` and
`ws_verm_sprites`, as on the WonderSwan Color's card, whose drawing helpers this uses. Everything is drawn at the
screen's 176 x 208 pixels in its 4,096 colours, two video pixels to each, and encoded by card_video.py. Run from the
repo root (ffmpeg on the PATH; artifacts/console-paintings beside the made-up games):

    python tools/console-models/ngage_video.py artifacts/made-up-games godot/themes/console/videos/ngage.mp4
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngage_layout as L  # noqa: E402
import ngage_print as P  # noqa: E402
from card_video import encode  # noqa: E402
from gba_print import pixel_text, text_width  # noqa: E402
from screens_print import made_up  # noqa: E402
from wonderswan_video import cut, put  # noqa: E402

WIDE, TALL = L.SCREEN_PX
LIGHT, FADE = 6, 7                   # frames the screen takes to light and to go
SHOT = 8                             # pixels a shot flies a frame
PLAYER_Y = 172
WAVES = [(2, 40, 1), (24, 132, -1), (46, 60, 1), (68, 120, -1)]      # (frame of play, x, which way they weave), three planes each
SHIP = 86                            # the battleship comes in at this frame of play


def words(img, y, s, colour, x=None):
    """Bitmap words, across the middle unless x is given."""
    return pixel_text(img, (WIDE - text_width(s)) // 2 if x is None else x, y, s, colour)


def colours(img):
    """A picture in the screen's 4,096 colours."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    return Image.fromarray((np.round(a / 17.0) * 17).astype(np.uint8))


class Squadron:
    """The game: a scrolling countryside, enemy biplanes in waves, a flying battleship at the end; a frame at a time."""

    def __init__(self, folder):
        paintings = os.path.join(folder, "..", "console-paintings")
        self.game = made_up(*L.MADE_UP, folder)
        land = Image.open(os.path.join(paintings, "ws_verm_ground.png")).convert("RGB")
        land = land.resize((WIDE, round(WIDE * land.height / land.width)), Image.LANCZOS)
        self.land = Image.blend(land, Image.new("RGB", land.size, (70, 116, 140)), 0.34)        # hazy, so that aircraft stand out
        art, back = Image.open(os.path.join(paintings, "ws_verm_sprites.png")), (255, 0, 255)
        self.player = cut(art, (56, 70, 570, 572), 32, back)
        self.plane = cut(art, (676, 50, 1206, 560), 26, back)
        self.ship = cut(art, (622, 646, 1254, 1210), 128, back)
        fire = cut(art, (84, 720, 522, 1142), 60, back)
        self.boom = [fire.resize((n, n), Image.LANCZOS) for n in (10, 17, 24, 28, 24, 15)]
        self.shot = Image.new("RGBA", (3, 9), (255, 236, 120, 255))
        self.shots, self.booms, self.gone, self.score = [], [], set(), 41200

    def ground(self, t):
        img, h = Image.new("RGB", L.SCREEN_PX), self.land.height
        y = (t * 2 + 300) % h                            # the river in sight as play starts, and again at its end
        for top in (y - h, y):
            img.paste(self.land, (0, top))
        return img

    def enemies(self, t):
        out = []
        for k, (t0, x, way) in enumerate(WAVES):
            for n in range(3):
                u = t - t0 - 9 * n
                if 0 <= u < 110:
                    out.append(((k, n), self.plane, x + way * 28 * math.sin(u / 15), -16 + 2.8 * u))
        if t > SHIP:
            out.append(("ship", self.ship, WIDE / 2 + 5 * math.sin(t / 14), min(62.0, -62 + 4.2 * (t - SHIP))))
        return [e for e in out if e[0] not in self.gone]

    def step(self, f):
        t = f - L.GAME
        x, bombed = WIDE / 2 + L.steer(f), min([f - b for b in L.BOMB if f >= b + 2] + [99])
        if f in [f0 + 2 for f0 in L.FIRE]:
            self.shots += [[x - 6, PLAYER_Y - 16], [x + 6, PLAYER_Y - 16]]
        img, enemies = self.ground(t), self.enemies(t)
        if bombed == 6:
            for name, sprite, ex, ey in enemies:
                self.hit(name, ex, ey if name != "ship" else ey + 26)
        for shot in self.shots:
            shot[1] -= SHOT
            for name, sprite, ex, ey in enemies:
                if abs(shot[0] - ex) < sprite.width * 0.45 and abs(shot[1] - ey) < sprite.height * 0.42 and name not in self.gone:
                    self.hit(name, shot[0] if name == "ship" else ex, shot[1])
                    shot[1] = -99
                    break
        self.shots = [s for s in self.shots if s[1] > 14]
        for name, sprite, ex, ey in enemies:
            if name not in self.gone:
                put(img, sprite, ex, ey)
        for shot in self.shots:
            put(img, self.shot, *shot)
        put(img, self.player, x, PLAYER_Y)
        if 1 < bombed < 20:                                # the bomb: a ring opening over the screen, then a flash
            d = ImageDraw.Draw(img)
            for w, colour in ((14, (255, 170, 60)), (6, (255, 244, 190))):
                r = bombed * 11 + w
                d.ellipse([x - r, 96 - r, x + r, 96 + r], outline=colour, width=w)
            img = Image.blend(img, Image.new("RGB", img.size, (255, 246, 210)), max(0.0, 0.55 - abs(bombed - 7) * 0.08))
        for boom in self.booms:
            put(img, self.boom[boom[2] // 2], boom[0], boom[1])
            boom[2] += 1
        self.booms = [b for b in self.booms if b[2] < 12]
        img = words(img, 4, f"{self.score:07d}", (255, 255, 255), 5)
        return words(img, 4, "HI 187600", (255, 208, 64), WIDE - text_width("HI 187600") - 5)

    def hit(self, name, x, y):
        self.booms.append([x, y, 0])
        self.score += 100
        if name != "ship":
            self.gone.add(name)

    def title(self, t, pressed):
        """The title, over the ground going by, darkened."""
        img = Image.blend(self.ground(t), Image.new("RGB", L.SCREEN_PX, (8, 10, 34)), 0.42)
        mark = self.game.logo.crop(self.game.logo.getbbox())
        mark = mark.resize((158, round(158 * mark.height / mark.width)), Image.LANCZOS)
        img.paste(mark, (9, 62 - mark.height // 2), mark)
        put(img, self.player, WIDE / 2, 128)
        if pressed is not None and pressed % 4 < 2 or pressed is None and t % 16 < 11:
            img = words(img, 162, "PRESS 5", (255, 255, 255))
        return words(img, 192, f"{self.game.year} {self.game.publisher}".upper(), (200, 210, 225))


def level(f):
    """How lit the screen is at frame f, 0 to 1."""
    if f < L.BOOT or f >= L.OFF + FADE:
        return 0.0
    return min(1.0, (f - L.BOOT + 1) / LIGHT, (L.OFF + FADE - f) / FADE)


def pictures(folder):
    """The screen's pixels at each frame of the clip, or None while it's off."""
    game = Squadron(folder)
    for f in range(L.LENGTH):
        if level(f) == 0.0:
            yield None
        elif f < L.MENU:
            yield P.boot(f - L.BOOT - 4)
        elif f < L.TITLE:
            at = 0
            for f0, way in L.MOVES:
                at += {"right": 1, "down": 3}[way] * (f >= f0 + 2)
            yield P.menu(at, f >= L.OPEN + 2)
        elif f < L.GAME:
            yield colours(game.title(f - L.TITLE, f - L.START if f >= L.START else None))
        else:
            yield colours(game.step(f))


def main():
    folder, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    size = (WIDE * L.VIDEO_SCALE, TALL * L.VIDEO_SCALE)
    encode(out, size, L.FPS, (P.frame(picture, level(f)) for f, picture in enumerate(pictures(folder))), "N-Gage", crf=24)


if __name__ == "__main__":
    main()
