"""What the Triforce card's screen shows, frame by frame, for triforce_video.py (the video) and triforce_print.py (the card's still, frame 0).

Novalane, a race of hovering machines made up for this card, as the board's best known game is one: its title with INSERT COIN, CREDIT 1 and PRESS
START as the coin and START do their part, then a race above the clouds, whose frames triforce_game.py renders in 3D, with a glow, the place, the
lap, the clock, the energy and the speed drawn over them here. Drawn at 640 x 480, as the GameCube drew. triforce_layout.py has the timing. The
title's picture is one of paintings.py's.
"""

import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import triforce_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from model2_print import words  # noqa: E402

W, H = L.SCREEN_PX
GLASS = Glass(L.SCREEN_PX)
SS = GLASS.SS
GOLD, WHITE, EDGE, CYAN, PINK = (255, 214, 70), (255, 255, 255), (12, 14, 44), (90, 230, 255), (255, 80, 170)
MACHINES = 30
PLACES = [(78, 9), (118, 8), (150, 6), (188, 5), (222, 4), (272, 3), (284, 2), (296, 1)]        # the player's place from a frame on


def logo():
    """The game's name: NOVA in bright steel and LANE in blue, leaning forward in a dark edge."""
    steel = [(0.0, (255, 255, 255)), (0.44, (196, 204, 216)), (0.5, (92, 100, 120)), (1.0, (226, 232, 240))]
    blue = [(0.0, (150, 232, 255)), (0.44, (40, 150, 240)), (0.5, (10, 54, 150)), (1.0, (70, 180, 250))]
    parts = [words(text, "ariblk.ttf", 210, stops, [(5, (255, 255, 255)), (9, (18, 22, 52))], 0.28) for text, stops in (("NOVA", steel), ("LANE", blue))]
    lap = 74                                                      # the slant lets the halves stand close
    out = Image.new("RGBA", (parts[0].width + parts[1].width - lap, parts[0].height), (0, 0, 0, 0))
    out.alpha_composite(parts[0], (0, 0))
    out.alpha_composite(parts[1], (parts[0].width - lap, 0))
    return out.crop(out.getbbox())


def italic(d, text, x, y, size, fill, anchor="lm", thick=3):
    GLASS.centred(d, text, y, size, fill, EDGE, "arialbi.ttf", x=x, anchor=anchor, thick=thick)


class Screens:
    def __init__(self, paintings, play=None):
        self.play, self.logo = play, logo()
        self.art = ImageOps.fit(Image.open(os.path.join(paintings, "triforce_nova_keyart.png")).convert("RGB"), (W * 2, H * 2), Image.LANCZOS)

    def title(self, f):
        """The title, its picture drawing slowly nearer all the while it's up, round the loop."""
        t = phase(L.title_time(f), 0, L.PLAY[0] + L.LENGTH - L.TITLE[0])
        wide = W * 2 * (1.0 - 0.12 * t)
        high = wide * H / W
        x, y = (W * 2 - wide) * 0.6, (H * 2 - high) * 0.7
        img = self.art.resize((W * SS, H * SS), Image.BICUBIC, box=(x, y, x + wide, y + high)).convert("RGBA")
        name = self.logo.resize((560 * SS, round(560 * SS * self.logo.height / self.logo.width)), Image.LANCZOS)
        at = ((W * SS - name.width) // 2, 52 * SS)
        glow = Image.new("RGBA", img.size, (10, 20, 90, 0))
        glow.paste((10, 20, 90, 255), at, name.getchannel("A"))
        img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(10 * SS)))
        img.alpha_composite(name, at)
        img = img.convert("RGB")
        d = ImageDraw.Draw(img)
        credit = L.CREDIT <= f < L.TITLE[0]
        since = f - L.CREDIT if credit else L.title_time(f) - L.LENGTH + L.TITLE[0]                 # lit at frame 0, the card at rest
        if L.START_PRESS <= f < L.TITLE[0] or since % 16 < 11:
            GLASS.centred(d, "PRESS START" if credit else "INSERT COIN", 392, 46, GOLD, EDGE, "ariblk.ttf", thick=5)
        italic(d, "CREDIT 1" if credit else "CREDIT 0", W - 44, 446, 28, WHITE, "rm", 4)
        italic(d, "© ARCWAVE 2003", 44, 446, 22, WHITE, "lm", 4)
        return GLASS.small(img)

    def display(self, d, f):
        """The place, the lap and the clock along the top, the energy and the speed along the foot."""
        place = [p for at, p in PLACES if at <= f][-1]
        GLASS.centred(d, f"{place:02}", 46, 74, GOLD if place == 1 else WHITE, EDGE, "ariblk.ttf", x=22, anchor="lm", thick=5)
        italic(d, f"/{MACHINES}", 128, 66, 28, WHITE)
        final = f >= L.FINAL
        italic(d, "LAP", W - 102, 34, 26, CYAN, "rm")
        GLASS.centred(d, "3/3" if final else "2/3", 36, 42, GOLD if final else WHITE, EDGE, "ariblk.ttf", x=W - 20, anchor="rm", thick=4)
        ran = 74.3 + (f - L.PLAY[0]) / L.FPS
        italic(d, f"{int(ran // 60)}'{ran % 60:05.2f}".replace(".", '"'), W - 22, 76, 32, WHITE, "rm")
        boost = L.boosting(f)
        energy = keyed([(78, 0.92), (126, 0.92), (170, 0.62), (222, 0.74), (262, 0.78), (306, 0.4), (360, 0.42)], f)
        x0, y0, x1, y1 = 26, H - 50, 270, H - 26
        d.polygon([(x * SS, y * SS) for x, y in ((x0 - 4, y1 + 4), (x0 + 10, y0 - 4), (x1 + 16, y0 - 4), (x1 + 2, y1 + 4))], fill=EDGE)
        for k in range(16):
            a = x0 + 4 + (x1 - x0) * k / 16
            tone = ((255, 90, 170) if boost > 0.1 else (70, 232, 150)) if k < round(16 * energy) else (40, 50, 96)
            d.polygon([(x * SS, y * SS) for x, y in ((a, y1), (a + 9, y0), (a + 21, y0), (a + 12, y1))], fill=tone)
        speed = keyed(L.SPEEDS, f) * 5.4 + 3 * np.sin(f * 0.9)
        GLASS.centred(d, f"{speed:.0f}", H - 42, 58, GOLD if boost > 0.1 else WHITE, EDGE, "ariblk.ttf", x=W - 84, anchor="rm", thick=5)
        italic(d, "km/h", W - 20, H - 32, 26, WHITE, "rm")

    def glowing(self, img, f):
        """The race with its lights glowing into what's round them, and drawn out from the middle when the machine boosts."""
        boost = L.boosting(f)
        if boost > 0.02:
            total = np.zeros((H, W, 3))
            for k in range(7):
                z = 1 + 0.03 * boost * k
                w, h = W / z, H / z
                x, y = (W - w) / 2, (H - h) * 0.46
                total += np.asarray(img.resize((W, H), Image.BILINEAR, box=(x, y, x + w, y + h)), float)
            img = Image.fromarray((total / 7).astype("uint8"))
        bright = img.point(lambda v: max(0, v - 176) * 3)
        soft = ImageChops.add(bright.filter(ImageFilter.GaussianBlur(5)), bright.filter(ImageFilter.GaussianBlur(16)))
        return ImageChops.add(img, ImageEnhance.Brightness(soft).enhance(0.34))

    def game(self, f):
        img = self.glowing(Image.open(os.path.join(self.play, f"{f:04d}.png")).convert("RGB"), f).resize((W * SS, H * SS), Image.BICUBIC)
        d = ImageDraw.Draw(img)
        self.display(d, f)
        if L.GO[0] <= f < L.GO[1]:
            GLASS.centred(d, "GO!", 190, 120, GOLD, (150, 20, 60), "ariblk.ttf", thick=7)
        elif L.FINAL <= f < L.FINAL + 24:
            GLASS.centred(d, "FINAL LAP", 150, 62, PINK, EDGE, "ariblk.ttf", thick=6)
        elif L.boosting(f) > 0.3 and f % 6 < 4:
            GLASS.centred(d, "BOOST!", 140, 56, CYAN, EDGE, "ariblk.ttf", thick=5)
        return GLASS.small(img)

    def frame(self, f):
        """The screen at frame f of the clip."""
        (p0, p1), (b0, b1) = L.PLAY, L.TITLE
        white, black = (Image.new("RGB", (W, H), colour) for colour in ("white", "black"))
        if f < p0:
            return Image.blend(self.title(f), white, smooth(phase(f, L.START_PRESS + 2, p0)))
        if f < p1:
            return Image.blend(self.game(f), white, 1 - smooth(phase(f, p0, p0 + 8)))
        middle = (b0 + b1) // 2
        if f < middle:
            return Image.blend(self.game(p1 - 1), black, smooth(phase(f, b0 - 1, middle - 1)))
        return Image.blend(black, self.title(f), smooth(phase(f, middle, b1)))

    def video(self, f):
        """The video's frame: the screen with its tube's dark round corners, at the size a card shows it."""
        return GLASS.framed(self.frame(f)).resize(L.VIDEO_PX, Image.LANCZOS)
