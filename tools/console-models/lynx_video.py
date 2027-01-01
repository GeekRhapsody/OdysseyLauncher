"""The console theme's Atari Lynx card's video (godot/themes/console/videos/atarilynx.mp4): its LCD and its power light
through the card's focused clip, which the launcher plays on the model's `video` material, starting it again each time the
clip loops (A6 Card videos).

It follows the clip (lynx.py) frame for frame, by the timing in lynx_layout.py: off while the game card goes in; ON, and the
light comes on, red, and the backlight; the title of a made-up road racer, PRESS A blinking; A, and the race: the road bends
as the D-pad steers, palms and the other cars growing as they near, as the Lynx's hardware scaled them; FLIP, and the picture
is turned over for as long as the console is; OFF, and it goes dark, as in the first frame, so the loop is seamless.

The picture is the Lynx's: 160 x 102 pixels in its 4,096 colours (four bits a channel), a little of the last frame staying,
as its LCD was slow. The cars and the palm are paintings.py's `lynx_riviera_sprites`. Encoded by card_video.py. Run from the
repo root (ffmpeg on the PATH), after the made-up games' library and the paintings:

    python tools/console-models/lynx_video.py artifacts/made-up-games godot/themes/console/videos/atarilynx.mp4

With a third argument, a folder, it also saves the frames `--frames=0,80,130` names there as PNGs, to check.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lynx_layout as L  # noqa: E402
import lynx_print as P  # noqa: E402
from made_up_game import Game  # noqa: E402
from card_video import encode  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SPRITES = os.path.join(HERE, "..", "..", "artifacts", "console-paintings", "lynx_riviera_sprites.png")
W, H = L.LCD_PX
HORIZON = 43
ROAD = 74.0                                    # half the road's width at the screen's foot, in pixels
NEAR = 1.0                                     # the distance at the screen's foot
SPEED = 0.26                                   # how far the car goes a frame
PALMS = 2.6                                    # how far apart the palms are, on either side
RIVALS = [(7.0, -0.42), (15.0, 0.4), (24.5, -0.1), (33.0, 0.45), (41.0, -0.45)]    # how far on, how far across
SKY = [(84, 44, 144), (140, 48, 144), (204, 60, 116), (240, 90, 72), (252, 128, 48), (255, 170, 52)]


def lynx_colours(img):
    """Each channel to the nearest of the Lynx's 16 levels."""
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    return Image.fromarray((np.round(a / 17) * 17).clip(0, 255).astype(np.uint8))


def cut_out():
    """The painting's four sprites, cut out of their green: the car, the car turning, a rival, a palm."""
    sheet = Image.open(SPRITES).convert("RGB")
    half = sheet.width // 2
    out = []
    for k in range(4):
        x, y = k % 2 * half, k // 2 * half
        panel = np.asarray(sheet.crop((x + 4, y + 4, x + half - 4, y + half - 4)), dtype=int)
        red, green, blue = (panel[..., i] for i in range(3))
        solid = ~((green > 200) & (red < 90) & (blue < 90))
        img = Image.fromarray(np.dstack([panel, solid * 255]).astype(np.uint8), "RGBA")
        out.append(img.crop(img.getchannel("A").getbbox()))
    return out


def sized(sprite, height):
    """A sprite at a height, as the Lynx scaled them: whole pixels, solid or not."""
    w, h = max(1, round(sprite.width * height / sprite.height)), max(1, round(height))
    small = sprite.resize((w, h), Image.BOX)
    solid = small.getchannel("A").point(lambda a: 255 if a > 120 else 0)
    img = lynx_colours(small.convert("RGB"))
    img.putalpha(solid)
    return img


class Race:
    """The road and what is on it, worked out from the frame's place in the race."""

    def __init__(self, game):
        self.car, self.turning, self.rival, self.palm = cut_out()
        self.cars = {way: sized(img, 31) for way, img in ((0, self.car), (1, self.turning), (-1, ImageOps.mirror(self.turning)))}
        self.game = game
        self.heading, total = {}, 0.0           # how far the scenery behind has slid by each frame
        for f in range(L.RACE, L.LENGTH):
            total += L.steer(f)
            self.heading[f] = total

    def place(self, away, across, bend, shift):
        """Where something `away` on and `across` the road (-1 to 1 its edges) is on the screen: x, y, its scale."""
        scale = NEAR / away
        y = HORIZON + (H - HORIZON) * scale
        x = W / 2 + across * ROAD * scale - shift * scale + bend * 26.0 * (1 - scale) ** 2
        return x, y, scale

    def backdrop(self, slide):
        img = Image.new("RGB", (W, H), SKY[0])
        d = ImageDraw.Draw(img)
        bands = [0, 9, 17, 24, 31, 37]
        for top, colour in zip(bands, SKY):
            d.rectangle([0, top, W, HORIZON], fill=colour)
        x = 46 - slide * 0.35
        d.ellipse([x - 13, 17, x + 13, 43], fill=(255, 221, 85))
        for y in (31, 35, 39):
            d.line([(x - 14, y), (x + 14, y)], fill=SKY[-1] if y > 36 else SKY[-2])
        d.rectangle([0, HORIZON - 3, W, HORIZON], fill=(34, 68, 153))                    # the sea
        for k in range(5):
            d.line([(x - 7 + 2 * k, HORIZON - 3 + k % 3), (x + 1 + 2 * k, HORIZON - 3 + k % 3)], fill=(255, 187, 85))
        for shift, tall, colour in ((0.5, 13, (102, 51, 119)), (0.7, 8, (68, 34, 85))):         # two rows of hills
            ridge = []
            for px in range(0, W + 1, 3):
                swell = max(0.0, math.sin((px + slide * shift + 30) * 0.021) - 0.1)
                ridge.append((px, HORIZON - 1 - tall * swell * (0.8 + 0.2 * math.sin(px * 0.33 + tall))))
            d.polygon([(0, HORIZON), *ridge, (W, HORIZON)], fill=colour)
        return img

    def road(self, img, gone, bend, shift):
        a = np.asarray(img).copy()
        for y in range(HORIZON, H):
            scale = max(0.012, (y + 0.5 - HORIZON) / (H - HORIZON))
            away = NEAR / scale
            stripe = int((gone + away) / 0.9) % 2
            x = W / 2 - shift * scale + bend * 26.0 * (1 - scale) ** 2
            half = ROAD * scale
            u = (np.arange(W) + 0.5 - x) / half
            row = np.empty((W, 3), np.uint8)
            row[:] = (187, 153, 85) if stripe else (170, 136, 68)
            kerb = np.abs(u) < 1.09
            row[kerb] = (221, 34, 34) if stripe else (238, 238, 238)
            tar = np.abs(u) < 1.0
            row[tar] = (85, 85, 102) if stripe else (80, 80, 96)
            if int((gone + away) / 0.6) % 2:
                for lane in (-0.34, 0.34):
                    row[np.abs(u - lane) < max(0.022, 0.4 / half)] = (238, 238, 238)
            a[y] = row
        return Image.fromarray(a)

    def frame(self, f):
        t = f - L.RACE
        gone = SPEED * (t - 9 * (1 - math.exp(-t / 9)))                                  # it pulls away from the line
        way = L.steer(f)
        ahead = L.steer(min(f + 8, L.OFF - 1))
        shift = 13.0 * way
        img = self.road(self.backdrop(self.heading[f]), gone, ahead * 1.5, shift).convert("RGBA")
        things = []
        first = math.floor(gone / PALMS)
        for k in range(first, first + 8):
            for side in (-1, 1):
                things.append((k * PALMS + (0.0 if side < 0 else PALMS / 2) + 1.0 - gone, side * 1.42, self.palm, 74))
        for start, across in RIVALS:
            things.append((start - gone * 0.52, across, self.rival, 27))
        for away, across, sprite, tall in sorted(things, key=lambda q: -q[0]):
            if not 1.02 < away < 16.0:
                continue
            x, y, scale = self.place(away, across, ahead * 1.5, shift)
            small = sized(sprite if across < 0 or sprite is self.rival else ImageOps.mirror(sprite), tall * scale)
            left, top = round(x - small.width / 2), round(y - small.height)
            if -small.width < left < W:
                img.alpha_composite(small, (max(0, left), max(0, top)), (max(0, -left), max(0, -top)))
        car = self.cars[0 if abs(way) < 0.42 else 1 if way > 0 else -1]
        shake = 1 if t % 4 < 2 else 0
        img.alpha_composite(car, (round(W / 2 - car.width / 2 + 9 * way), H - car.height - 3 + shake))
        speed = round(187 * (1 - math.exp(-t / 16)) - 9 * abs(way))
        a = np.asarray(img.convert("RGB")).copy()
        text = self.game.screens.text
        text(a, 3, 3, f"TIME {59 - t // 30:02d}", "#FFFFFF", shadow="#000000")
        line = f"{speed} KM/H"
        text(a, W - 7 * len(line) - 2, 3, line, "#FFDD55", shadow="#000000")
        return Image.fromarray(a)


class Video:
    """What the LCD shows, frame by frame."""

    def __init__(self, made_up):
        stem, system = L.MADE_UP
        self.game = Game(stem, made_up, system)
        self.race = Race(self.game)
        art = self.game.keyart
        tall = round(art.width * H / W)
        top = round(art.height * 0.43)
        art = ImageOps.fit(art.crop((0, top, art.width, min(art.height, top + tall))), (W, H), Image.LANCZOS)
        self.art = lynx_colours(art.quantize(16).convert("RGB"))
        logo = self.game.logo
        logo = logo.resize((116, round(116 * logo.height / logo.width)), Image.LANCZOS)
        solid = logo.getchannel("A").point(lambda a: 255 if a > 120 else 0)
        self.logo = lynx_colours(logo)
        self.logo.putalpha(solid)

    def title(self, f):
        """The key art, the logo dropping in over it, PRESS A blinking, fast once A is down."""
        t = f - L.TITLE[0]
        img = self.art.convert("RGBA")
        drop = round(-self.logo.height * max(0.0, 1 - t / 8) ** 2)
        img.alpha_composite(self.logo, ((W - self.logo.width) // 2, max(0, 3 + drop)), (0, max(0, -3 - drop)))
        a = np.asarray(img.convert("RGB")).copy()
        if (t % 16 < 10) if f < L.START + 2 else (f % 4 < 2):
            self.game.screens.text(a, (W - 7 * 7) // 2, 80, "PRESS A", "#FFFFFF", shadow="#000000")
        line = "1991 " + self.game.publisher.upper()
        self.game.screens.text(a, (W - 7 * len(line)) // 2, 92, line, "#FFBB55", shadow="#000000")
        return Image.fromarray(a)

    def picture(self, f):
        if f < L.LIT or f >= L.DARK:
            return None
        if f < L.TITLE[0]:
            return Image.new("RGB", (W, H), (0, 0, 0))
        if f < L.TITLE[1]:
            return faded(self.title(f), min(1.0, (f - L.TITLE[0] + 1) / 5, (L.TITLE[1] - f) / 4))
        if f < L.RACE:
            return Image.new("RGB", (W, H), (0, 0, 0))
        img = faded(lynx_colours(self.race.frame(f)), (f - L.RACE + 1) / 5)
        return img.rotate(180) if L.flipped(f) else img

    def frames(self):
        shown, off = None, Image.new("RGB", (W, H), P.C["lcd"])
        for f in range(L.LENGTH):
            picture = self.picture(f)
            if picture is None:
                level = max(0.0, 1 - (f - L.DARK + 1) / 4) if f >= L.DARK else 0.0
                shown = Image.blend(off, shown, level) if level > 0 else None
                yield P.screen(shown, level)
                continue
            level = min(1.0, (f - L.LIT + 1) / 4)
            picture = picture.point(lambda v: round(8 + v * 0.95))                       # the LCD's blacks aren't black
            sharp = shown is None or f in (flip + 3 for flip in L.FLIPS)
            shown = Image.blend(off, picture, level) if sharp else Image.blend(shown, picture, 0.72)
            yield P.screen(shown, level)


def faded(img, level):
    """A fade through the palette, in the Lynx's 16 steps."""
    level = round(max(0.0, min(1.0, level)) * 15) / 15
    return img.point(lambda v: round(v * level / 17) * 17)


def main():
    made_up, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    keep, folder = set(), None
    for arg in sys.argv[3:]:
        if arg.startswith("--frames="):
            keep = {int(v) for v in arg.split("=", 1)[1].split(",")}
        else:
            folder = os.path.abspath(arg)

    def frames():
        for f, img in enumerate(Video(made_up).frames()):
            if folder and f in keep:
                os.makedirs(folder, exist_ok=True)
                img.save(os.path.join(folder, f"f{f:03d}.png"))
            yield img
    encode(out, L.SCREEN_PX, L.FPS, frames(), "Atari Lynx", crf=24)


if __name__ == "__main__":
    main()
