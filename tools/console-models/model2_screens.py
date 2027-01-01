"""What the Model 2 card's two screens show, frame by frame, for model2_video.py (the video) and model2_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Turbo Tarmac, a driving game as the board's best known one was: its title with INSERT COIN, CREDIT 1 and PRESS
START BUTTON on each screen as its seat's coin and START do their part, then one race the two seats share, each from behind its own car, whose frames
model2_game.py renders in 3D, with the place, the lap, the clock, the speed and the gear drawn over them here. Each is drawn at 496 x 384, as Model 2
drew, and both() puts them side by side at the size a card shows them. model2_layout.py has the timing.
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model2_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402

W, H = L.SCREEN_PX
GLASS = Glass(L.SCREEN_PX)
SS = GLASS.SS
GOLD, WHITE, EDGE, GREEN = (255, 206, 54), (255, 255, 255), (16, 10, 30), (70, 240, 90)
CARS = 8


def logo(made_up):
    """The game's logo, as tools/made-up-games draws it."""
    img = Image.open(os.path.join(made_up, "library", "media", "arcade", "logos", "turbotar.png")).convert("RGBA")
    return img.crop(img.getbbox())


class Screens:
    def __init__(self, made_up, play=None):
        self.play, self.logo = play, logo(made_up)
        self.art = Image.open(os.path.join(made_up, "paintings", "turbo-tarmac", "screen-arcade.png")).convert("RGB")
        self.marks = None
        if play:
            with open(os.path.join(play, "marks.json"), encoding="utf-8") as f:
                self.marks = json.load(f)

    def title(self, seat, f):
        """The title, the picture drawing slowly nearer all the while it's up, round the loop."""
        t = phase(L.title_time(f), 0, L.PLAY[0] + L.LENGTH - L.TITLE[0])
        wide = 640 - 60 * t
        high = wide * H / W
        x, y = 382 - wide * 0.5, 511 - high
        img = self.art.resize((W * SS, H * SS), Image.BICUBIC, box=(x, y, x + wide, y + high))
        img = ImageEnhance.Brightness(img.filter(ImageFilter.GaussianBlur(2.2 * SS))).enhance(1.15)       # its fine lights would flicker, drawn small
        name = self.logo.resize((452 * SS, round(452 * SS * self.logo.height / self.logo.width)), Image.LANCZOS)
        at = ((W * SS - name.width) // 2, 34 * SS)
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        glow.paste((6, 8, 40, 255), at, name.getchannel("A"))
        img = Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(9 * SS)))
        img.alpha_composite(name, at)
        img = img.convert("RGB")
        d = ImageDraw.Draw(img)
        credit = L.CREDITS[seat] <= f < L.TITLE[0]
        since = f - L.CREDITS[seat] if credit else L.title_time(f) - L.LENGTH + L.TITLE[0]             # lit at frame 0, the card at rest
        if L.STARTS[seat] <= f < L.TITLE[0] or since % 16 < 11:
            GLASS.centred(d, "PRESS START BUTTON" if credit else "INSERT COIN", 322, 31 if credit else 38, GOLD, EDGE, "ariblk.ttf", thick=4)
        GLASS.centred(d, "CREDIT 1" if credit else "CREDIT 0", 360, 22, WHITE, EDGE, x=W - 20, anchor="rm", thick=3)
        GLASS.centred(d, "© ARCWAVE 1994", 360, 18, (226, 228, 240), EDGE, x=20, anchor="lm", thick=3)
        return GLASS.small(img)

    def display(self, d, seat, f, mark):
        """The place, the clock, the lap, the speed with its bar of revs, and the gear."""
        place = mark["place"][seat]
        GLASS.centred(d, f"{place}/{CARS}", 40, 46, GREEN if place == 1 else WHITE, EDGE, "ariblk.ttf", x=W - 20, anchor="rm", thick=4)
        GLASS.centred(d, "TIME", 22, 18, GOLD, EDGE, "ariblk.ttf", thick=3)
        GLASS.centred(d, str(mark["clock"]), 56, 44, WHITE if mark["clock"] > 10 else (255, 70, 50), EDGE, "ariblk.ttf", thick=4)
        GLASS.centred(d, "LAP", 24, 18, GOLD, EDGE, "ariblk.ttf", x=20, anchor="lm", thick=3)
        GLASS.centred(d, "2/3", 52, 34, WHITE, EDGE, "ariblk.ttf", x=20, anchor="lm", thick=4)
        speed, gear = keyed(L.SPEEDS[seat], f) * 3.6, max(1, L.gear(seat, f))
        revs = max(0.25, min(1.0, speed / (128.0, 168.0, 232.0, 290.0)[gear - 1]))
        for k in range(12):
            lit = k < round(12 * revs)
            colour = ((70, 220, 90) if k < 7 else (255, 200, 40) if k < 10 else (255, 60, 40)) if lit else (40, 44, 70)
            x = W - 146 + 11 * k
            d.rectangle([x * SS, (338 - 2.0 * k) * SS, (x + 8) * SS, 346 * SS], fill=colour, outline=EDGE, width=SS)
        GLASS.centred(d, f"{speed:.0f}", 364, 26, WHITE, EDGE, "ariblk.ttf", x=W - 64, anchor="rm", thick=3)
        GLASS.centred(d, "km/h", 366, 16, WHITE, EDGE, x=W - 16, anchor="rm", thick=3)
        GLASS.centred(d, str(gear), 352, 38, GOLD, EDGE, "ariblk.ttf", x=W - 164, anchor="mm", thick=4)

    def game(self, seat, f):
        """A frame of the race from a seat: model2_game.py's, with the display over it."""
        mark = self.marks[str(f)]
        img = Image.open(os.path.join(self.play, f"{seat + 1}-{f:04d}.png")).convert("RGB").resize((W * SS, H * SS), Image.BICUBIC)
        d = ImageDraw.Draw(img)
        self.display(d, seat, f, mark)
        if L.GO[0] <= f < L.GO[1]:
            GLASS.centred(d, "GO!", 140, 92, GOLD, (150, 20, 30), "ariblk.ttf", thick=6)
        elif L.CHECKPOINT <= f and (f - L.CHECKPOINT) % 10 < 7:
            GLASS.centred(d, "CHECKPOINT!", 118, 46, GOLD, (150, 20, 30), "ariblk.ttf", thick=5)
        elif mark["passed"] == seat:
            GLASS.centred(d, "1ST PLACE!", 118, 44, GREEN, (10, 50, 30), "ariblk.ttf", thick=5)
        return GLASS.small(img)

    def frame(self, seat, f):
        """A seat's screen at frame f of the clip."""
        (p0, p1), (b0, b1) = L.PLAY, L.TITLE
        white, black = (Image.new("RGB", (W, H), colour) for colour in ("white", "black"))
        if f < p0:
            return Image.blend(self.title(seat, f), white, smooth(phase(f, L.STARTS[1] + 2, p0)))
        if f < p1:
            return Image.blend(self.game(seat, f), white, 1 - smooth(phase(f, p0, p0 + 8)))
        middle = (b0 + b1) // 2
        if f < middle:
            return Image.blend(self.game(seat, p1 - 1), black, smooth(phase(f, b0 - 1, middle - 1)))
        return Image.blend(black, self.title(seat, f), smooth(phase(f, middle, b1)))

    def both(self, f):
        """The video's frame: the two screens side by side, each with its tube's dark round corners."""
        wide, high = L.TUBE_PX
        img = Image.new("RGB", (2 * wide, high))
        for seat in (0, 1):
            img.paste(GLASS.framed(self.frame(seat, f)).resize(L.TUBE_PX, Image.LANCZOS), (seat * wide, 0))
        return img
