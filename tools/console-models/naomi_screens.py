"""What the three NAOMI cards' screens show, frame by frame, for naomi_video.py (the videos) and naomi_print.py (each card's still, frame 0).

The board's start-up: its logo on white, as photographs of the real screens show (NAOMI GD-ROM's with its orange bar and NOW LOADING); then a
made-up game, tools/made-up-games's Contrail Aces: its title with INSERT COIN, CREDIT 1 and PRESS START BUTTON as the coin and START do their
part, and its play, whose frames naomi_game.py renders in 3D, with the display drawn over them here. 640 x 480, as NAOMI drew. The start-up is all
that differs from card to card. naomi_layout.py has the timing. The NAOMI logo's letters are points of "Sega NAOMI logo.png" on Wikimedia
Commons (public domain); NAOMI 2's 2 is drawn in the same stroke, as on Sega's GD-ROM flyer. Lines are two video pixels thick or more: the
launcher doesn't smooth a video it shrinks.
"""

import json
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naomi_layout as L  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

W, H = L.SCREEN_PX
SS = 2
INK, ORANGE = (18, 18, 20), (238, 85, 34)
PAPER = (236, 238, 240)                        # a tube's white, which a photograph of one shows a little blue
LOGO = (603.0, 132.0)                          # the logo's width and height, in the file's pixels; its letters stand from 4 to 127
LETTERS = [[(5, 126), (5, 7), (97, 82), (97, 5), (117, 5), (117, 126), (22, 49), (22, 126)],
           [(196, 6), (197, 6), (263, 127), (239, 127), (196.5, 43), (153, 127), (130, 127)],
           [(131, 84), (240, 84), (249, 102), (131, 102)],
           [(415, 127), (415, 7), (482, 92), (549, 7), (549, 127), (528, 127), (528, 63), (482, 119), (435, 63), (435, 127)],
           [(588, 4), (607, 4), (607, 127), (588, 127)]]


def logo(d, cx, cy, width, two=False, ink=INK):
    """NAOMI's logo on a Pillow draw, width across (the 2 not counted), its middle at (cx, cy)."""
    k = width / LOGO[0]
    extra = 128.0 * k if two else 0.0
    x0, y0 = cx - (width + extra) / 2 - 5 * k, cy - 66 * k

    def p(x, y):
        return (x0 + x * k, y0 + y * k)
    for outline in LETTERS:
        d.polygon([p(*q) for q in outline], fill=ink)
    d.ellipse([p(263, 3), p(395, 135)], outline=ORANGE, width=max(1, round(19.5 * k)))
    if two:
        bowl = [(690 + 38 * math.cos(math.radians(a)), 42 + 35 * math.sin(math.radians(a))) for a in range(172, 405, 8)]
        line = bowl + [(655, 117), (735, 117)]
        d.line([p(*q) for q in line], fill=ORANGE, width=max(1, round(19.5 * k)), joint="curve")


def gd_bar(d, cx, top, width, height):
    """NAOMI GD-ROM's orange bar, GD-ROM SYSTEM in white."""
    d.rectangle([cx - width / 2, top, cx + width / 2, top + height], fill=ORANGE)
    f = ImageFont.truetype(FONTS + "arialbd.ttf", max(1, round(height * 0.86)))
    spare = (width * 0.95 - d.textlength("GD-ROM SYSTEM", font=f)) / 12
    x = cx - width * 0.475
    for letter in "GD-ROM SYSTEM":
        d.text((x, top + height * 0.52), letter, font=f, fill=(250, 250, 250), anchor="lm")
        x += d.textlength(letter, font=f) + spare


def font(name, size):
    return ImageFont.truetype(FONTS + name, round(size * SS))


def centred(d, text, y, size, fill, edge=None, name="arialbd.ttf", x=W / 2, anchor="mm", thick=2):
    d.text((x * SS, y * SS), text, font=font(name, size), fill=fill, anchor=anchor, stroke_width=thick * SS if edge else 0, stroke_fill=edge)


class Screens:
    def __init__(self, kind, made_up, play=None):
        self.kind, self.play = kind, play
        media = os.path.join(made_up, "library", "media", "ps2", "logos", "Contrail Aces (Europe).png")
        art = Image.open(os.path.join(made_up, "paintings", "contrail-aces", "keyart.png")).convert("RGB")
        self.art = art.crop((0, 560, 1024, 1536))
        name = Image.open(media).convert("RGBA")
        self.name = name.crop(name.getbbox())
        self.marks = None
        if play:
            with open(os.path.join(play, "marks.json"), encoding="utf-8") as f:
                self.marks = json.load(f)

    def boot(self, f):
        """The board's start-up. NAOMI GD-ROM loads its game from the disc: the count runs on round the loop."""
        img = Image.new("RGB", (W * SS, H * SS), PAPER)
        d = ImageDraw.Draw(img)
        if self.kind != "naomigd":
            logo(d, W * SS / 2, H * SS * 0.5, (410 if self.kind == "naomi2" else 480) * SS, self.kind == "naomi2")
            return self.small(img)
        logo(d, W * SS / 2, H * SS * 0.33, 430 * SS)
        gd_bar(d, W * SS / 2, 215 * SS, 436 * SS, 58 * SS)
        done = 40 + round(60 * L.phase(f, 0, L.TITLE[0] - 4)) if f < L.BOOT[0] else round(40 * L.phase(f, L.BOOT[1] - 8, L.LENGTH))
        centred(d, f"NOW LOADING...  {done}%", 334, 34, INK)
        centred(d, "PLEASE WAIT...", 384, 28, (96, 98, 110))
        return self.small(img)

    @staticmethod
    def small(img):
        return img.resize((W, H), Image.LANCZOS)

    def title(self, f):
        """The made-up game's title, the picture drawing nearer all the while."""
        t = L.phase(f, L.TITLE[0], L.PLAY[0])
        wide = 1024 - 130 * t
        high = wide * H / W
        x, y = (1024 - wide) * 0.45, (976 - high) * 0.25
        img = self.art.resize((W * SS, H * SS), Image.BICUBIC, box=(x, y, x + wide, y + high))
        dark = Image.new("L", (1, H * SS))
        dark.putdata([round(150 * max(0.0, v / (H * SS) - 0.62) / 0.38) for v in range(H * SS)])
        img.paste((6, 8, 30), (0, 0), dark.resize(img.size))
        name = self.name.resize((580 * SS, round(580 * SS * self.name.height / self.name.width)), Image.LANCZOS)
        shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        at = ((W * SS - name.width) // 2, 26 * SS)
        shadow.paste((4, 6, 40, 255), at, name.getchannel("A"))
        img = Image.alpha_composite(img.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(9 * SS)))
        img.alpha_composite(name, at)
        img = img.convert("RGB")
        d = ImageDraw.Draw(img)
        credit = f >= L.CREDIT
        lit = f >= L.START or (f - (L.CREDIT if credit else L.TITLE[0])) % 16 < 11
        if lit:
            centred(d, "PRESS START BUTTON" if credit else "INSERT COIN", 372, 44 if credit else 54, (255, 236, 90), (20, 10, 40), "ariblk.ttf", thick=4)
        centred(d, "CREDIT 1" if credit else "CREDIT 0", 448, 28, (255, 255, 255), (20, 10, 40), x=W - 22, anchor="rm", thick=3)
        centred(d, "© ARCWAVE 1999", 448, 22, (230, 230, 240), (20, 10, 40), x=22, anchor="lm", thick=3)
        return self.small(img)

    def game(self, f):
        """A frame of play: naomi_game.py's, with the score, the time, the missiles and the sight on the jet ahead."""
        mark = self.marks[str(f)]
        img = Image.open(os.path.join(self.play, f"{f:04d}.png")).convert("RGB").resize((W * SS, H * SS), Image.BICUBIC)
        d = ImageDraw.Draw(img)
        green, edge = (120, 255, 150), (0, 30, 20)
        if mark["target"]:
            x, y, r = (v * SS for v in mark["target"])
            locked = mark["locked"]
            colour = (255, 70, 50) if locked else green
            r = max(r, 22 * SS)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    d.line([(x + sx * r, y + sy * r * 0.45), (x + sx * r, y + sy * r), (x + sx * r * 0.45, y + sy * r)], fill=colour, width=4 * SS)
            if locked:
                centred(d, "LOCK", y / SS + r / SS + 16, 22, colour, (40, 0, 0), thick=2, x=x / SS)
        centred(d, "1P", 30, 28, (255, 214, 70), edge, x=20, anchor="lm", thick=3)
        centred(d, f"{mark['score']:07d}", 30, 30, (255, 255, 255), edge, x=66, anchor="lm", thick=3)
        centred(d, "TIME", 24, 20, (255, 255, 255), edge, thick=3)
        centred(d, f"{60 - (f - L.PLAY[0]) // L.FPS}", 56, 42, (255, 214, 70), edge, "ariblk.ttf", thick=3)
        centred(d, f"HIT {mark['hits']}", 30, 30, (255, 255, 255), edge, x=W - 20, anchor="rm", thick=3)
        for k in range(6):
            x = W - 30 - 24 * k
            full = k < 6 - mark["fired"]
            d.polygon([(x * SS, 420 * SS), ((x + 7) * SS, 434 * SS), ((x + 7) * SS, 460 * SS), ((x - 7) * SS, 460 * SS), ((x - 7) * SS, 434 * SS)],
                      fill=green if full else (40, 70, 60), outline=edge, width=2 * SS)
        centred(d, "MISSILES", 402, 18, green, edge, x=W - 20, anchor="rm", thick=3)
        if f < L.PLAY[0] + 34:
            centred(d, "MISSION 1", 170, 58, (255, 255, 255), (20, 40, 120), "ariblk.ttf", thick=5)
        return self.small(img)

    def frame(self, f):
        """The screen at frame f of the clip."""
        (t0, t1), (p0, p1), (b0, b1) = L.TITLE, L.PLAY, L.BOOT
        if f < t0:
            return self.boot(f)
        if f < t1:
            return Image.blend(self.boot(f), self.title(f), L.smooth(L.phase(f, t0, t1)))
        if f < p0:
            flash = L.smooth(L.phase(f, L.START + 1, p0))
            return Image.blend(self.title(f), Image.new("RGB", (W, H), "white"), flash)
        if f < p1:
            img = self.game(f)
            flash = 1 - L.smooth(L.phase(f, p0, p0 + 8))
            return Image.blend(img, Image.new("RGB", (W, H), "white"), flash) if flash > 0 else img
        last = ImageEnhance.Brightness(self.game(p1 - 1)).enhance(1 - L.smooth(L.phase(f, b0, b0 + 8)))
        if f < b0 + 8:
            return last
        return Image.blend(Image.new("RGB", (W, H), "black"), self.boot(f), L.smooth(L.phase(f, b0 + 8, b1)))


def framed(img):
    """The picture as the tube shows it: its corners dark and round, so that none of it runs to the edge of its glass."""
    mask = Image.new("L", (W * SS, H * SS), 0)
    ImageDraw.Draw(mask).rounded_rectangle([3 * SS, 3 * SS, (W - 3) * SS - 1, (H - 3) * SS - 1], radius=16 * SS, fill=255)
    return ImageChops.multiply(img, Image.merge("RGB", [mask.resize((W, H), Image.LANCZOS)] * 3))
