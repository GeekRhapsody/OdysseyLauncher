"""The ZX Spectrum Next card's screens, drawn with Pillow at the Next's own 320 x 256: the start-up menu, the Browser, the game (its
title and its play) and the glass over them. zxnext_print.py makes the glass's still from the first, zxnext_video.py the card's video.

The menu and the Browser are laid out as in NextZXOS 2.10's own screens (specnext.com and the Next's wiki), in the ZX Spectrum ROM's
letters; the files in the list are tools/made-up-games's names. The game is one of them, Rotorstorm, as Layer 2 shows a picture: 256
colours of the Next's 512, three bits each of red, green and blue. Its title is its key art, and its play uses the layers and sprites
painted for the DOS card (paintings.py's dos_rotor_*).
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zxnext_layout as L  # noqa: E402
from retro_pc_screens import keyed, scaled  # noqa: E402
from zx_spectrum_screens import ROM  # noqa: E402

GREY, WHITE, BLACK, CYAN, BLUE = (182, 182, 182), (255, 255, 255), (0, 0, 0), (0, 255, 255), (0, 0, 219)
RAINBOW = [(255, 0, 0), (255, 255, 0), (0, 255, 0), (0, 255, 255)]
ITEMS = ["Browser", "Command Line", "NextBASIC", "Calculator", "Guide", "More..."]
HOT = [0, 8, 0, 0, 0, 0]                        # each entry's letter in blue
STARTED = ["\u00a91982, 1986, 1987 Amstrad Plc.", "\u00a92000-2026 Garry Lancaster v2.10", "Logical drives: CM"]
FILES = ["..", "DeepFathom.nex", "Kaleidrop.nex", "Rotorstorm.nex", "Skylance.nex", "Springheel.nex", "Tidecaller.nex"]
# The words' inks, nearer their grounds than the real black and white: thin text at full contrast breaks into dots in the grid.
ON_WHITE, ON_GREY, ON_BLACK = (92, 92, 96), (104, 104, 108), (176, 176, 176)
GIVEN_BACK = (0.96, 1.05, 0.95)
FIRST = 1                                       # the file the list opens on
NAMES = ("sky", "ground", "sprites")


def rgb333(img):
    """A picture in the Next's colours: three bits each of red, green and blue."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    return Image.fromarray((np.round(a / 255 * 7) * 255 / 7).astype(np.uint8))


# ---- NextZXOS --------------------------------------------------------------------------------------------------------

class Paper:
    """The 256 x 192 paper in its border, written in 8 x 8 cells."""

    def __init__(self):
        self.img = Image.new("RGB", L.FRAME_PX, GREY)
        self.draw = ImageDraw.Draw(self.img)

    def fill(self, col, row, cols, rows, colour):
        x, y = L.PAPER_AT[0] + 8 * col, L.PAPER_AT[1] + 8 * row
        self.draw.rectangle([x, y, x + 8 * cols - 1, y + 8 * rows - 1], fill=colour)

    def text(self, x, y, words, ink, narrow=False):
        """Words from the paper's pixel (x, y); narrow: five pixels a letter, as the Browser's lists are."""
        wide = 5 if narrow else 8
        for k, ch in enumerate(words):
            code = 127 if ch == "\u00a9" else ord(ch)
            glyph = np.unpackbits(np.frombuffer(ROM[(code - 32) * 8:(code - 31) * 8], np.uint8)).reshape(8, 8).astype(bool)
            if narrow:
                glyph = np.stack([glyph[:, 1], glyph[:, 2] | glyph[:, 3], glyph[:, 4] | glyph[:, 5], glyph[:, 6]], axis=1)
            for r, c in zip(*np.nonzero(glyph)):
                self.img.putpixel((L.PAPER_AT[0] + x + wide * k + int(c), L.PAPER_AT[1] + y + int(r)), ink)

    def rainbow(self, right, row, rows):
        """The four stripes, sloping, their right end at a pixel across."""
        x, y, h = L.PAPER_AT[0] + right, L.PAPER_AT[1] + 8 * row, 8 * rows
        for k, colour in enumerate(RAINBOW):
            a = x - h - 8 * (3 - k)
            self.draw.polygon([(a - 8, y + h - 1), (a, y + h - 1), (a + h, y), (a + h - 8, y)], fill=colour)


def menu():
    p = Paper()
    x, y = L.PAPER_AT
    p.draw.rectangle([x + 63, y + 39, x + 192, y + 112], fill=BLACK)
    p.fill(8, 5, 16, 2, BLACK)
    p.fill(8, 7, 16, 7, WHITE)
    p.fill(8, 7, 16, 1, CYAN)
    p.rainbow(182, 5, 2)
    p.text(72, 40, "NextZXOS", ON_BLACK)
    p.text(72, 48, "3.5MHz >", ON_BLACK)
    for k, (item, hot) in enumerate(zip(ITEMS, HOT)):
        p.text(72, 56 + 8 * k, item, ON_WHITE)
        p.text(72 + 8 * hot, 56 + 8 * k, item[hot], BLUE)
    p.text(144, 104, "1792K", ON_WHITE)
    for k, line in enumerate(STARTED):
        p.text(0, 168 + 8 * k, line, ON_GREY)
    p.fill(16, 23, 1, 1, ON_GREY)
    p.text(128, 184, "C", GREY)
    return p.img


def browser(chosen):
    p = Paper()
    p.fill(0, 0, 32, 2, BLACK)
    p.text(1, 0, "C:/GAMES/", ON_BLACK, True)
    p.text(2, 8, "Order:name +-  miX on  searcH Name Area  Info:none", ON_BLACK, True)
    p.fill(0, 2 + chosen, 32, 1, CYAN)
    for k, name in enumerate(FILES):
        p.text(1, 16 + 8 * k, name, ON_GREY, True)
    p.text(230, 16, "<DIR>", ON_GREY, True)
    p.fill(0, 21, 32, 1, BLACK)
    p.text(0, 168, "Browser", ON_BLACK)
    p.text(76, 168, "Filter:*.*", ON_BLACK, True)
    p.rainbow(248, 21, 1)
    p.text(1, 176, "Guide Links ENTER=select EDIT=up EXTEND=more BREAK", ON_GREY, True)
    p.text(1, 184, "Drive Copy moVe Rename Erase mKdir Unmount reMount", ON_GREY, True)
    return p.img


# ---- The game --------------------------------------------------------------------------------------------------------

class Game:
    """Rotorstorm in Layer 2: its title and its play. made_up: artifacts/made-up-games; the paintings are beside it."""

    NOSE = (112.0, 9.0)                         # its rockets leave here: across, and below the helicopter's middle

    def __init__(self, made_up):
        paint = {n: Image.open(os.path.join(made_up, "..", "console-paintings", f"dos_rotor_{n}.png")).convert("RGB") for n in NAMES}
        w, h = L.FRAME_PX
        self.sky = paint["sky"].resize((round(paint["sky"].width * h / paint["sky"].height), h), Image.LANCZOS)
        ground = keyed(paint["ground"])
        self.ground = ground.resize((round(ground.width * h / ground.height), h), Image.LANCZOS)
        sheet = keyed(paint["sprites"])
        a, b = sheet.width // 2, sheet.height // 2
        cut = [sheet.crop((x, y, x + a, y + b)) for y in (0, b) for x in (0, a)]
        heli, enemy, _, boom = (c.crop(c.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox()) for c in cut)
        self.heli, self.enemy, self.boom = scaled(heli, 92), scaled(enemy, 72), scaled(boom, 74)
        key = Image.open(os.path.join(made_up, "paintings", "rotorstorm", "keyart.png")).convert("RGB")
        key = key.resize((round(key.width * h / key.height), h), Image.LANCZOS)
        at = (key.width - w) // 2 - 24
        self.key = key.crop((at, 0, at + w, h))
        logo = Image.open(os.path.join(made_up, "library", "media", "megadrive", "logos", "Rotorstorm (Europe).png")).convert("RGBA")
        logo = scaled(logo, 288)
        self.key.paste(logo, ((w - logo.width) // 2, 14), logo)

    def title(self, n):
        img = rgb333(self.key)
        if n // 8 % 2 == 0 or n >= L.START - L.LOAD - 6:
            d = ImageDraw.Draw(img)
            d.rectangle([56, 220, 263, 243], fill=BLACK)
            words = "PRESS SPACE"
            for k, ch in enumerate(words):
                glyph = np.unpackbits(np.frombuffer(ROM[(ord(ch) - 32) * 8:(ord(ch) - 31) * 8], np.uint8)).reshape(8, 8)
                for r, c in zip(*np.nonzero(glyph)):
                    x, y = 72 + 16 * k + 2 * int(c), 224 + 2 * int(r)
                    d.rectangle([x, y, x + 1, y + 1], fill=(255, 219, 36))
        return img

    def paste(self, img, sprite, x, y):
        img.paste(sprite, (round(x - sprite.width / 2), round(y - sprite.height / 2)), sprite)

    def meeting(self, img, f, fired):
        """A rocket and the gunship it meets, which was flying in; then what's left of it."""
        hit, y = fired + L.FLIGHT, L.height(fired) + self.NOSE[1]
        x = 262.0
        if f < hit:
            ex = x + 2.2 * (hit - f)
            if ex - self.enemy.width / 2 < L.FRAME_PX[0]:
                self.paste(img, self.enemy, ex, y + 2.0 * math.sin(f * 0.35))
            if f >= fired:
                rx = self.NOSE[0] + (x - self.NOSE[0]) * (f - fired) / L.FLIGHT
                d = ImageDraw.Draw(img)
                d.rectangle([rx - 44, y - 1, rx - 16, y + 1], fill=(182, 182, 182))
                d.rectangle([rx - 18, y - 2, rx, y + 2], fill=(255, 219, 73))
        elif f < hit + 14:
            grown = scaled(self.boom, self.boom.width * (0.6 + 0.7 * min(1.0, (f - hit) / 4)))
            if f - hit > 8:
                grown.putalpha(grown.getchannel("A").point(lambda v, left=1 - (f - hit - 8) / 6: int(v * left)))
            self.paste(img, grown, x, y)

    def play(self, f):
        t, (w, h) = f - L.PLAY, L.FRAME_PX
        far, near = round(20 + t * 0.6), round(t * 2.2)
        img = self.sky.crop((far, 0, far + w, h))
        strip = self.ground.crop((near, 0, near + w, h))
        img.paste(strip, (0, 0), strip)
        for fired in L.FIRE:
            self.meeting(img, f, fired)
        climb = L.height(f + 2) - L.height(f - 2)
        self.paste(img, self.heli.rotate(-4.0 - climb * 1.2, resample=Image.BICUBIC, expand=True), 64, L.height(f) + 1.5 * math.sin(f * 0.5))
        img = rgb333(img)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, w, 19], fill=BLACK)
        score = 4800 + 500 * sum(f >= fired + L.FLIGHT + 2 for fired in L.FIRE)
        for k, ch in enumerate(f"{score:06d}"):
            glyph = np.unpackbits(np.frombuffer(ROM[(ord(ch) - 32) * 8:(ord(ch) - 31) * 8], np.uint8)).reshape(8, 8)
            for r, c in zip(*np.nonzero(glyph)):
                x, y = 8 + 16 * k + 2 * int(c), 2 + 2 * int(r)
                d.rectangle([x, y, x + 1, y + 1], fill=(255, 219, 73))
        d.rectangle([208, 5, 311, 14], fill=(73, 73, 73))
        d.rectangle([210, 7, 210 + round(99 * (0.86 - 0.0016 * t)), 12], fill=(73, 219, 73))
        return img


# ---- The glass -------------------------------------------------------------------------------------------------------

def shown(game, f):
    """The Next's picture at a frame of the clip; nothing for a moment as a game loads and as RESET is pressed."""
    if f < L.BROWSER + 2 or f >= L.MENU:
        return menu()
    if f < L.LOAD + 2:
        return browser(FIRST + sum(f >= at + 2 for at in L.DOWNS))
    if f < L.LOAD + 8 or f >= L.RESET + 3:
        return Image.new("RGB", L.FRAME_PX, BLACK)
    return game.title(f - L.LOAD) if f < L.PLAY else game.play(f)


def screen(game, f):
    """The panel's glass (SCREEN_PX) at a frame: a flat panel's sharp dots, its black a lit room's dark grey. The theme's light on what
    faces the viewer is a little pink (sampled in the app), so its greys are given back their green."""
    img = shown(game, f).resize(L.SCREEN_PX, Image.NEAREST)
    img = Image.blend(img, Image.new("RGB", L.SCREEN_PX, (104, 108, 118)), 0.07)
    return img.point([min(255, round(v * gain)) for gain in GIVEN_BACK for v in range(256)])
