"""What Model 3's screen shows, frame by frame, for model3_video.py (the video) and model3_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Steel Lotus, a 3D fighter as the board's first game was: its title with INSERT COIN, CREDIT 1 and PRESS START
BUTTON as the coin and START do their part, then a round, whose frames model3_game.py renders in 3D, with the bars, the names and the clock drawn over
them here. 496 x 384, as Model 3 drew. No photograph shows the board's own start-up, so there's none. model3_layout.py has the timing.
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model3_layout as L  # noqa: E402
from arcade_kit import phase, smooth  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402

W, H = L.SCREEN_PX
GLASS = Glass(L.SCREEN_PX)
SS = GLASS.SS
GOLD, WHITE, EDGE = (255, 206, 54), (255, 255, 255), (20, 10, 26)
NAMES = ("RIN", "KORVAC")


def logo(made_up):
    """The game's logo, as tools/made-up-games draws it."""
    img = Image.open(os.path.join(made_up, "library", "media", "arcade", "logos", "stllotus.png")).convert("RGBA")
    return img.crop(img.getbbox())


class Screens:
    def __init__(self, made_up, play=None):
        self.play, self.logo = play, logo(made_up)
        self.art = Image.open(os.path.join(made_up, "paintings", "steel-lotus", "screen-arcade3d.png")).convert("RGB")
        self.marks = None
        if play:
            with open(os.path.join(play, "marks.json"), encoding="utf-8") as f:
                self.marks = json.load(f)

    def title(self, f):
        """The title, the picture drawing slowly nearer all the while it's up, round the loop."""
        t = phase(L.title_time(f), 0, L.PLAY[0] + L.LENGTH - L.TITLE[0])
        wide = 1288 - 100 * t
        high = wide * H / W
        x, y = 740 - wide * 0.5, 1000 - high
        img = self.art.resize((W * SS, H * SS), Image.BICUBIC, box=(x, y, x + wide, y + high))
        img = ImageEnhance.Brightness(img).enhance(1.12)
        shade = Image.new("L", (1, H * SS))
        shade.putdata([round(150 * max(0.0, v / (H * SS) - 0.50) / 0.50) for v in range(H * SS)])
        img.paste((8, 12, 30), (0, 0), shade.resize(img.size))
        name = self.logo.resize((430 * SS, round(430 * SS * self.logo.height / self.logo.width)), Image.LANCZOS)
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        at = ((W * SS - name.width) // 2, 182 * SS)
        glow.paste((6, 8, 24, 255), at, name.getchannel("A"))
        img = Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(8 * SS)))
        img.alpha_composite(name, at)
        img = img.convert("RGB")
        d = ImageDraw.Draw(img)
        credit = L.CREDIT <= f < L.TITLE[0]
        since = f - L.CREDIT if credit else L.title_time(f) - L.LENGTH + L.TITLE[0]             # lit at frame 0, the card at rest
        if L.START <= f < L.TITLE[0] or since % 16 < 11:
            GLASS.centred(d, "PRESS START BUTTON" if credit else "INSERT COIN", 322, 31 if credit else 38, GOLD, EDGE, "ariblk.ttf", thick=4)
        GLASS.centred(d, "CREDIT 1" if credit else "CREDIT 0", 360, 22, WHITE, EDGE, x=W - 20, anchor="rm", thick=3)
        GLASS.centred(d, "© ZEPHYRIX 1998", 360, 18, (226, 228, 240), EDGE, x=20, anchor="lm", thick=3)
        return GLASS.small(img)

    def bars(self, d, mark):
        """The fighters' bars, emptying from their outer ends, a red part where the last hits fell; their names, rounds won and the clock."""
        for k, side in enumerate((-1, 1)):
            inner, outer = W / 2 + side * 34, W / 2 + side * 230
            d.rectangle([min(inner, outer) * SS - 5, 20 * SS - 5, max(inner, outer) * SS + 5, 36 * SS + 5], fill=WHITE)
            d.rectangle([min(inner, outer) * SS, 20 * SS, max(inner, outer) * SS, 36 * SS], fill=(40, 12, 50))
            for level, colour in ((mark["was"][k], (214, 24, 34)), (mark["health"][k], (255, 210, 30))):
                end = inner + (outer - inner) * level
                if level > 0.004:
                    d.rectangle([min(inner, end) * SS, 20 * SS, max(inner, end) * SS, 36 * SS], fill=colour)
            GLASS.centred(d, NAMES[k], 52, 20, WHITE, EDGE, x=outer, anchor="lm" if side < 0 else "rm", thick=3)
            for n in range(2):
                x = inner + side * (8 + 18 * n)
                d.rectangle([(x - 6) * SS, 46 * SS, (x + 6) * SS, 58 * SS], fill=GOLD if mark["rounds"][k] > n else (46, 38, 60), outline=WHITE, width=2 * SS)
        GLASS.centred(d, str(mark["clock"]), 32, 36, GOLD, EDGE, "ariblk.ttf", thick=4)

    def game(self, f):
        """A frame of the round: model3_game.py's, with the display over it."""
        mark = self.marks[str(f)]
        img = Image.open(os.path.join(self.play, f"{f:04d}.png")).convert("RGB").resize((W * SS, H * SS), Image.BICUBIC)
        d = ImageDraw.Draw(img)
        self.bars(d, mark)
        if mark["hits"] > 1:
            GLASS.centred(d, f"{mark['hits']} HITS", 82, 26, GOLD, (120, 20, 20), "ariblk.ttf", x=22, anchor="lm", thick=3)
        big = None
        if L.READY[0] <= f < L.READY[1]:
            big = ("ROUND 1", 54, WHITE)
        elif L.GO[0] <= f < L.GO[1]:
            big = ("FIGHT!", 62, GOLD)
        elif L.OVER <= f < L.OVER + 24:
            big = ("K.O.", 92, (255, 84, 40))
        elif f >= L.OVER + 26:
            big = ("RIN WINS", 54, GOLD)
        if big:
            GLASS.centred(d, big[0], 176 if f < L.OVER else 128 if f < L.OVER + 24 else 322, big[1], big[2], (40, 10, 30), "ariblk.ttf", thick=5)
        return GLASS.small(img)

    def frame(self, f):
        """The screen at frame f of the clip."""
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
