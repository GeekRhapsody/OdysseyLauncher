"""The console theme's WonderSwan and WonderSwan Color cards' videos (godot/themes/console/videos/wonderswan.mp4 and
wonderswancolor.mp4): each window, its screen and its border, through the card's focused clip, which the launcher plays
on the model's `video` material, starting it again each time the clip loops (A6 Card videos).

Each follows the clip (wonderswan.py) frame for frame, by the timing in wonderswan_layout.py: the screen is off while
the cartridge goes in; switched on, it shows the console's name, across; as the console hops onto its left end the
game's title comes up the other way, upright, a quarter turn clockwise in the video; START, and a round of a made-up
shooter, the player's craft moving and firing as the buttons are pressed; and it goes off again for the cartridge to come
out, as in the first frame, so the loop is seamless. The WonderSwan plays Nebula Swarm in its eight greys, dark on light
as its screen has no light of its own; the Color plays Vermilion Squadron. Both are tools/made-up-games's; Vermilion
Squadron's ground and aircraft are paintings.py's `ws_verm_ground` and `ws_verm_sprites`. A frame keeps a little of the
last, as these screens did.

Each frame is wonderswan_print.window()'s, two video pixels a screen pixel, encoded by card_video.py. Run from the repo
root (ffmpeg on the PATH):

    python tools/console-models/wonderswan_video.py artifacts/made-up-games wonderswan godot/themes/console/videos/wonderswan.mp4
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wonderswan_layout as L  # noqa: E402
import wonderswan_print as P  # noqa: E402
from card_video import encode  # noqa: E402
from gba_print import pixel_text, text_width  # noqa: E402
from screens_print import made_up  # noqa: E402

WIDE, TALL = L.SCREEN_PX, L.SCREEN_PX[::-1]
PAINTINGS = os.path.join(P.HERE, "..", "..", "artifacts", "console-paintings")
GREYS = [(164, 174, 160), (146, 156, 144), (128, 138, 127), (110, 120, 111), (92, 101, 94), (74, 83, 78), (57, 65, 62),
         (40, 48, 47)]                # the WonderSwan's screen, lightest first
LIGHT, FADE, GHOST = 6, 6, 0.28     # frames to come on and to go off, how much of the last frame stays
OFF = L.POWER_OFF[0] + 2
SHOT = 7                             # pixels a shot flies a frame


def greys(img):
    """A picture as the WonderSwan shows it: its light and dark swapped, in eight greys."""
    a = np.asarray(img.convert("RGB")).astype(float)
    level = np.clip(a.max(axis=2) * 0.75 + a.mean(axis=2) * 0.25, 0, 255) / 255 * 7.49
    return Image.fromarray(np.array(GREYS, dtype="uint8")[level.astype(int)])


def cut(img, box, width, key=None):
    """A sprite: a box of a painting, width pixels wide; see-through where it's black, or key's colour."""
    part = img.convert("RGB").crop(box)
    a = np.asarray(part).astype(int)
    solid = a.max(axis=2) > 46 if key is None else np.abs(a - np.array(key)).sum(axis=2) > 130
    mask = Image.fromarray((solid * 255).astype("uint8"))
    size = (width, max(1, round(width * part.height / part.width)))
    flat = Image.composite(part, Image.new("RGB", part.size, (0, 0, 0)), mask)
    sprite = flat.resize(size, Image.LANCZOS).convert("RGBA")
    sprite.putalpha(mask.resize(size, Image.LANCZOS).point(lambda v: 255 if v > 120 else 0))
    return sprite


def put(img, sprite, x, y):
    img.paste(sprite, (round(x - sprite.width / 2), round(y - sprite.height / 2)), sprite)


def words(img, y, s, colour, x=None, scale=1):
    x = (img.width - text_width(s, scale)) // 2 if x is None else x
    return pixel_text(img, x, y, s, colour, scale=scale)


# ---- The two games: what's behind them, and what flies in ------------------------------------------------------------

class Swarm:
    """Nebula Swarm: four rows of insects swaying in formation over the stars, some of them diving."""
    WAVE = [(20, 0), (58, 4), (92, 2)]                      # (frame of play, column) of the divers

    def __init__(self, folder):
        self.game = made_up("nebswarm", "arcade", folder)
        art = Image.open(self.game.painting)
        self.player = cut(art, (328, 886, 420, 1004), 18)
        self.shot = cut(art, (364, 726, 384, 764), 3)
        self.bugs = [cut(art, (36, y0, 136, y1), 18) for y0, y1 in ((188, 262), (264, 334), (340, 404), (409, 476))]
        self.diver = cut(art, (516, 676, 580, 794), 13)
        rng = np.random.default_rng(5)
        self.stars = [(int(x), int(y), int(v)) for x, y, v in zip(rng.integers(0, 144, 46), rng.integers(0, 224, 46),
                                                                  rng.integers(90, 200, 46))]
        self.boom = [burst(r) for r in (4, 7, 9, 7)]
        self.score = 4320

    def ground(self, t):
        img = Image.new("RGB", TALL)
        for x, y, v in self.stars:
            img.putpixel((x, (y + t * (1 + v // 130)) % 224), (v, v, v))
        return img

    def enemies(self, t):
        """Each enemy at frame t of play: (its name, its sprite, x, y)."""
        sway = 7 * math.sin(t / 13)
        diving = {(col, 3) for t0, col in self.WAVE if t >= t0}
        out = [((col, row), self.bugs[row], 17 + 22 * col + sway, 34 + 17 * row + (t // 8 + col) % 2)
               for row in range(4) for col in range(6) if (col, row) not in diving]
        for t0, col in self.WAVE:
            u = t - t0
            if 0 <= u < 70:
                out.append((("dive", col), self.diver, 17 + 22 * col + 26 * math.sin(u / 11), 88 + 2.4 * u))
        return out


class Squadron:
    """Vermilion Squadron: a scrolling countryside, enemy biplanes in waves, a flying battleship at the end."""
    WAVES = [(4, 38, 1), (26, 104, -1), (50, 40, 1), (74, 100, -1)]   # (frame of play, x, which way they weave)

    def __init__(self, folder):
        self.game = made_up("vermsqdn", "arcade", folder)
        land = Image.open(os.path.join(PAINTINGS, "ws_verm_ground.png")).convert("RGB")
        land = land.resize((144, round(144 * land.height / land.width)), Image.LANCZOS)
        self.land = Image.blend(land, Image.new("RGB", land.size, (60, 104, 128)), 0.42)   # hazy, so that aircraft stand out
        art, key = Image.open(os.path.join(PAINTINGS, "ws_verm_sprites.png")), (255, 0, 255)
        self.player = cut(art, (56, 70, 570, 572), 25, key)
        self.plane = cut(art, (676, 50, 1206, 560), 21, key)
        self.ship = cut(art, (622, 646, 1254, 1210), 104, key)
        fire = cut(art, (84, 720, 522, 1142), 40, key)
        self.boom = [fire.resize((n, n), Image.LANCZOS) for n in (9, 16, 20, 14)]
        self.shot = Image.new("RGBA", (3, 7), (255, 236, 120, 255))
        self.score = 187600

    def ground(self, t):
        img, h = Image.new("RGB", TALL), self.land.height
        y = (t * 3 // 2 + 40) % h
        img.paste(self.land, (0, y - h))
        img.paste(self.land, (0, y))
        return img

    def enemies(self, t):
        out = []
        for k, (t0, x, way) in enumerate(self.WAVES):
            for n in range(3):
                u = t - t0 - 9 * n
                if 0 <= u < 110:
                    out.append(((k, n), self.plane, x + way * 24 * math.sin(u / 15), -14 + 2.5 * u))
        if t > 88:
            out.append(("ship", self.ship, 72 + 4 * math.sin(t / 14), min(52.0, -46 + 3.2 * (t - 88))))
        return out


def burst(r):
    """A small star-shaped flash."""
    img = Image.new("RGBA", (2 * r + 1, 2 * r + 1))
    d = ImageDraw.Draw(img)
    for k in range(8):
        a = math.pi * k / 4
        d.line([(r, r), (r + r * math.cos(a), r + r * math.sin(a))], fill=(255, 220, 150, 255), width=2)
    return img


# ---- The screens ------------------------------------------------------------------------------------------------------

def boot(kind, t):
    """The start-up, across the screen: the swan and the console's name coming in from either side."""
    colour = kind == "wonderswancolor"
    img = Image.new("RGB", WIDE, (250, 250, 252) if colour else (0, 0, 0))
    ease = 1 - (1 - min(1.0, t / 14)) ** 3
    ink = (40, 40, 46) if colour else (255, 255, 255)

    def stamp(part, width, x, y, tone):
        mask = P.logo(part)
        mask = mask.resize((width, round(width * mask.height / mask.width)), Image.LANCZOS)
        img.paste(Image.new("RGB", mask.size, tone), (round(x - mask.width / 2), round(y - mask.height / 2)), mask)

    stamp("swan", 72, 112 - 170 * (1 - ease), 46, (226, 30, 40) if colour else (220, 220, 220))
    stamp("name", 134, 112 + 190 * (1 - ease), 88, ink)
    if colour and t > 12:
        stamp("color", 74, 112, 111, (12, 156, 198))
    if t > 18:
        img = words(img, 130, "BANDAI", (110, 112, 120) if colour else (190, 190, 190))
    return img


def title(play, t, pressed):
    """The game's title, upright, over its play going on by itself, darkened."""
    img = play.ground(t)
    for _, sprite, x, y in play.enemies(t):
        put(img, sprite, x, y)
    img = Image.blend(img, Image.new("RGB", TALL, (8, 10, 34)), 0.45)
    mark = play.game.logo.crop(play.game.logo.getbbox())
    mark = mark.resize((132, round(132 * mark.height / mark.width)), Image.LANCZOS)
    img.paste(mark, (6, 66 - mark.height // 2), mark)
    if pressed is not None and pressed % 4 < 2 or pressed is None and t % 20 < 13:
        img = words(img, 142, "PRESS START", (255, 255, 255))
    return words(img, 206, f"{play.game.year} {play.game.publisher}".upper(), (200, 210, 225))


class Round:
    """A round of play, a frame at a time: the craft where the presses have taken it, its shots, and what they hit."""

    def __init__(self, play):
        self.play, self.shots, self.booms, self.gone = play, [], [], set()

    def step(self, f):
        play, t = self.play, f - L.GAME
        x, y = 72 + L.player_x(f), 196
        if any(f == f0 for f0, _, _ in L.FIRE):
            self.shots += [[x - 5, y - 12], [x + 5, y - 12]] if isinstance(play, Squadron) else [[x, y - 12]]
        img = play.ground(t)
        enemies = [e for e in play.enemies(t) if e[0] not in self.gone]
        for shot in self.shots:
            shot[1] -= SHOT
            self.hit(shot, enemies)
        self.shots = [s for s in self.shots if s[1] > 14]
        for name, sprite, ex, ey in enemies:
            if name not in self.gone:
                put(img, sprite, ex, ey)
        for shot in self.shots:
            put(img, play.shot, *shot)
        put(img, play.player, x, y)
        for boom in self.booms:
            put(img, play.boom[boom[2] // 2], boom[0], boom[1])
            boom[2] += 1
        self.booms = [b for b in self.booms if b[2] < 8]
        img = words(img, 3, f"{play.score:07d}", (255, 255, 255), x=4)
        return words(img, 3, "HI 1000000", (255, 208, 64), x=TALL[0] - text_width("HI 1000000") - 4)

    def hit(self, shot, enemies):
        for name, sprite, ex, ey in enemies:
            near = abs(shot[0] - ex) < sprite.width * 0.45 and abs(shot[1] - ey) < sprite.height * 0.45
            if not near or name in self.gone:
                continue
            self.booms.append([shot[0], shot[1], 0])
            self.play.score += 100
            shot[1] = -99
            if name != "ship":
                self.gone.add(name)
            return


# ---- The video --------------------------------------------------------------------------------------------------------

def level(f):
    """How lit the screen is at frame f, 0 to 1."""
    if f < L.BOOT or f >= OFF + FADE:
        return 0.0
    return min(1.0, (f - L.BOOT + 1) / LIGHT, (OFF + FADE - f) / FADE)


def pictures(kind, folder):
    """The screen's 224 x 144 pixels at each frame of the clip, or None while it's off."""
    play = (Squadron if kind == "wonderswancolor" else Swarm)(folder)
    round_ = Round(play)
    for f in range(L.LENGTH):
        if level(f) == 0.0:
            yield None
        elif f < L.TITLE:
            yield boot(kind, f - L.BOOT)
        elif f < L.GAME:
            yield title(play, f - L.TITLE, f - L.START if f >= L.START else None).rotate(-90, expand=True)
        else:
            yield round_.step(f).rotate(-90, expand=True)


def frames(kind, folder):
    m, last = L.MODELS[kind], None
    for f, picture in enumerate(pictures(kind, folder)):
        if picture is not None and kind == "wonderswan":
            picture = greys(picture)
        if picture is not None and last is not None:
            picture = ImageChops.blend(picture, last, GHOST)
        last = picture
        yield P.window(m, picture, level(f))


def main():
    folder, kind, out = os.path.abspath(sys.argv[1]), sys.argv[2], os.path.abspath(sys.argv[3])
    m = L.MODELS[kind]
    encode(out, L.video_size(m), L.FPS, frames(kind, folder), m["name"])


if __name__ == "__main__":
    main()
