"""What the Steam Deck card's screen shows, frame for frame through the card's clip (its timing is steam_deck_layout.py's), for
steam_deck_video.py.

POWER wakes it: SteamOS starts (the Steam Deck logo, its orb and its half ring drawn from the shapes of Wikimedia Commons' Steam Deck
colored logo.svg, public domain, a glow running round it), then its home in Gaming Mode, laid out as screenshots and photographs of it
show: the search, notifications, network, battery and clock along the top, Recent Games with the chosen game enlarged in a pale frame
and named under it, the first one wide, What's New under them, and STEAM, OPTIONS, A and B along the foot. The left stick moves on to
Titan Frame, A opens its page and A again presses Play, green as it is while it's chosen; then the launch screen (the game's picture, darkened,
its logo, a drawing of the Deck's controls, the shaders being processed, SKIP), and the game (steam_deck_game.py). The games and
their pictures are made up (tools/made-up-games).
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steam_deck_layout as L  # noqa: E402
from ds_lite_screens import font, sized  # noqa: E402
from steam_deck_game import TitanFrame  # noqa: E402
from steam_deck_print import still  # noqa: E402

W, H = L.VIDEO_PX
WHITE, GREY, FOOT = (255, 255, 255), (168, 178, 190), (8, 10, 14)
GREEN, BLUE = (89, 191, 64), (26, 159, 255)
BOLD, PLAIN = "segoeuib.ttf", "segoeui.ttf"
BAR, NEWS, TALL = 550, 486, 226                            # the foot's bar, the news, and how tall a game in the row is
WIDE, NARROW, GAP, ROW, EDGE = 484, 152, 12, 112, 32       # the first game's width, the others', between them, their top, the left margin
SCROLLED = 190                                             # how far the row has moved when the second game is chosen
# Recent Games: the made-up game's folder of paintings, its name, and its system, whose folder has its logo and hero.
GAMES = (("nightline-gt", "Nightline GT", "ps2"), ("titan-frame", "Titan Frame", "megadrive"), ("ninefold-blade", "Ninefold Blade", "ps2"),
         ("aetherwake", "Aetherwake", "ps2"), ("bolt-and-bramble", "Bolt & Bramble", "ps2"), ("cold-meridian", "Cold Meridian", "ps2"))
NEWS_OF = ((3, "MAJOR UPDATE", (240, 214, 150)), (5, "REGULAR UPDATE", (98, 172, 226)), (4, "NEWS", (190, 200, 210)))


def words(d, xy, text, size, fill=WHITE, anchor="lm", name=BOLD):
    d.text(xy, text, font=font(name, size), fill=fill, anchor=anchor)


def faded(d, k):
    return Image.blend(Image.new("RGB", d.size), d, k)


class Art:
    """The made-up games' pictures."""

    def __init__(self, made_up):
        self.folder = made_up

    def media(self, k, kind, ending):
        _, name, system = GAMES[k]
        return Image.open(os.path.join(self.folder, "library", "media", system, kind, f"{name} (Europe).{ending}"))

    def hero(self, k, size, centre=(0.5, 0.4)):
        return ImageOps.fit(self.media(k, "heroes", "jpg").convert("RGB"), size, Image.LANCZOS, centering=centre)

    def logo(self, k, width, height):
        logo = self.media(k, "logos", "png").convert("RGBA")
        s = min(width / logo.width, height / logo.height)
        return sized(logo, width=logo.width * s)

    def poster(self, k, size):
        """A game's upright picture, its logo over it."""
        painting = Image.open(os.path.join(self.folder, "paintings", GAMES[k][0], "keyart.png")).convert("RGB")
        img = ImageOps.fit(painting, size, Image.LANCZOS)
        logo = self.logo(k, size[0] * 0.88, size[1] * 0.3)
        img.paste(logo, ((size[0] - logo.width) // 2, round(size[1] * 0.17 - logo.height / 2)), logo)
        return img

    def banner(self, k, size):
        """A game's wide picture, its logo in a corner."""
        img = self.hero(k, size)
        logo = self.logo(k, size[0] * 0.5, size[1] * 0.42)
        img.paste(logo, (round(size[0] * 0.05), round(size[1] * 0.93 - logo.height)), logo)
        return img


class SteamOS:
    """The home screen, the game's page and its start."""

    def __init__(self, made_up):
        self.art = art = Art(made_up)
        big = 1.07
        self.tiles = [art.banner(0, (round(WIDE * big), round(TALL * big)))]
        self.tiles += [art.poster(k, (round(NARROW * big), round(TALL * big))) for k in range(1, len(GAMES))]
        self.grounds = [self.ground(k) for k in (0, 1)]
        self.face = ImageOps.fit(self.art.hero(4, (960, 540)).crop((330, 90, 630, 390)), (36, 36), Image.LANCZOS)
        self.over = self.home_over()
        self.page = self.page_with()
        self.launch = self.launch_page()

    def ground(self, k):
        """Behind everything: the chosen game's picture, blurred, going down into dark blue."""
        img = ImageEnhance.Brightness(self.art.hero(k, (W, H)).filter(ImageFilter.GaussianBlur(26))).enhance(0.55)
        y = np.linspace(0, 1, H)[:, None, None]
        k = np.clip(0.42 + 0.95 * y, 0, 1)
        return Image.fromarray((np.asarray(img, np.float32) * (1 - k) + np.array((27, 38, 50), np.float32) * k).astype(np.uint8))

    # ---- The top and the foot, on every page ------------------------------------------------------------------------------

    def status(self, img):
        d = ImageDraw.Draw(img)
        d.ellipse([603, 21, 619, 37], outline=WHITE, width=3)                                      # search
        d.line([(617, 35), (624, 42)], fill=WHITE, width=4)
        d.pieslice([655, 20, 675, 42], 180, 360, fill=WHITE)                                       # the bell
        d.rectangle([655, 30, 675, 37], fill=WHITE)
        d.ellipse([661, 37, 669, 44], fill=WHITE)
        for r in (7, 14, 21):                                                                      # the network
            d.arc([706 - r, 41 - r, 706 + r, 41 + r], 270, 360, fill=WHITE, width=4)
        words(d, (784, 31), "87%", 20, anchor="rm")
        d.rounded_rectangle([792, 21, 824, 41], 3, outline=WHITE, width=3)
        d.rectangle([825, 27, 828, 35], fill=WHITE)
        d.rectangle([797, 26, 815, 36], fill=GREEN)
        words(d, (900, 31), "10:41", 20, anchor="rm")
        img.paste(self.face, (910, 13))

    def foot(self, img, hints):
        """The bar along the foot: STEAM's menu, and what the buttons do here."""
        d = ImageDraw.Draw(img)
        d.rectangle([0, BAR, W, H], fill=FOOT)
        y = (BAR + H) // 2
        d.rounded_rectangle([26, y - 14, 98, y + 14], 14, fill=WHITE)
        words(d, (62, y - 1), "STEAM", 17, FOOT, "mm")
        words(d, (110, y - 1), "MENU", 17, GREY)
        x = W - 28
        for button, text in reversed(hints):
            words(d, (x, y - 1), text, 17, GREY, "rm")
            x -= round(font(BOLD, 17).getlength(text)) + 24
            if button:
                d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=WHITE)
                words(d, (x, y - 1), button, 19, FOOT, "mm")
            else:                                                                                  # the Menu button
                d.rounded_rectangle([x - 20, y - 11, x + 16, y + 11], 11, fill=WHITE)
                for dy in (-5, 0, 5):
                    d.line([(x - 9, y + dy), (x + 5, y + dy)], fill=FOOT, width=2)
                x -= 6
            x -= 36

    @staticmethod
    def tabs(d, y, names, chosen):
        """The pills along the middle."""
        wide = [round(font(BOLD, 16).getlength(n)) for n in names]
        x = (W - sum(wide) - 44 * (len(names) - 1)) // 2
        for k, (name, w) in enumerate(zip(names, wide)):
            if k == chosen:
                d.rounded_rectangle([x - 20, y - 18, x + w + 20, y + 18], 18, fill=(76, 92, 110))
            words(d, (x, y - 1), name, 16, WHITE if k == chosen else (206, 214, 222))
            x += w + 44

    # ---- Home -----------------------------------------------------------------------------------------------------------

    def home_over(self):
        """What stays still on the home screen, clear where the games are."""
        over = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(over)
        words(d, (EDGE, 86), "Recent Games", 24)
        self.tabs(d, 428, ("WHAT'S NEW", "FRIENDS", "RECOMMENDED"), 0)
        for n, (k, kind, colour) in enumerate(NEWS_OF):
            x = EDGE + 326 * n
            words(d, (x, NEWS - 14), kind, 15, colour)
            over.paste(self.art.hero(k, (314, 180), (0.5, 0.2)), (x, NEWS))
        self.status(over)
        self.foot(over, (("", "OPTIONS"), ("A", "SELECT"), ("B", "BACK")))
        return over

    def home(self, chosen, pressed=0.0):
        """The home screen: chosen goes from the first game (0) to the second (1)."""
        img = Image.blend(*self.grounds, chosen)
        x, at = EDGE - SCROLLED * chosen, []
        for k, tile in enumerate(self.tiles):
            lit = (1 - chosen) if k == 0 else chosen if k == 1 else 0.0
            w, grown = WIDE if k == 0 else NARROW, 1 + (0.07 - 0.05 * pressed) * lit
            at.append((lit, tile, x + w / 2, w * grown, TALL * grown))
            x += w + GAP
        d = ImageDraw.Draw(img)
        for lit, tile, cx, w, h in sorted(at, key=lambda a: a[0]):
            x0, y0 = round(cx - w / 2), round(ROW + TALL / 2 - h / 2)
            if x0 < W and x0 + w > 0:
                if lit > 0.05:
                    edge = tuple(round(a + (b - a) * lit) for a, b in zip((60, 74, 90), (236, 242, 248)))
                    d.rectangle([x0 - 6, y0 - 6, x0 + round(w) + 5, y0 + round(h) + 5], fill=edge)
                img.paste(tile.resize((round(w), round(h)), Image.BILINEAR), (x0, y0))
        for k in (0, 1):                                                          # its name, under it
            lit = L.ease(((1 - chosen) if k == 0 else chosen) * 2 - 1)
            if lit > 0:
                name = Image.new("L", (W, 64))
                left = EDGE - 12 if k == 0 else round(at[1][2] - NARROW / 2) - 4
                nd = ImageDraw.Draw(name)
                nd.text((left + 2, 18), GAMES[k][1], font=font(BOLD, 24), fill=255, anchor="lm")
                nd.polygon([(left + 2, 40), (left + 2, 54), (left + 14, 47)], fill=200)
                nd.text((left + 22, 47), ("LAST TWO WEEKS: 3.2 HRS", "LAST TWO WEEKS: 6.5 HRS")[k], font=font(BOLD, 15), fill=190, anchor="lm")
                img.paste(WHITE, (0, 346), name.point(lambda a, lit=lit: round(a * lit)))
        img.paste(self.over, (0, 0), self.over)
        return img

    # ---- The game's page ---------------------------------------------------------------------------------------------------

    def page_with(self):
        """Titan Frame's page: its picture and logo, Play, how long it's been played, and the tabs."""
        img = Image.new("RGB", (W, H), (27, 33, 42))
        img.paste(self.art.hero(1, (W, 540), (0.5, 0.3)).crop((0, 0, W, 318)), (0, 0))
        shade = Image.linear_gradient("L").resize((W, 90)).point(lambda a: round(a * 0.9))
        img.paste((27, 33, 42), (0, 230), shade)
        img.paste((27, 33, 42), (0, 318, W, H))
        logo = self.art.logo(1, 360, 168)
        img.paste(logo, (W - 60 - logo.width, 96), logo)
        d = ImageDraw.Draw(img)
        for x, name, value in ((330, "LAST PLAYED", "Today"), (488, "PLAY TIME", "24.1 hours"), (640, "ACHIEVEMENTS", "19/40")):
            words(d, (x, 356), name, 15, GREY)
            words(d, (x, 381), value, 20)
        d.rectangle([706, 378, 800, 386], fill=(66, 78, 92))
        d.rectangle([706, 378, 751, 386], fill=BLUE)
        for x in (836, 890):
            d.rounded_rectangle([x, 346, x + 44, 390], 3, fill=(62, 72, 86))
        d.rounded_rectangle([845, 360, 871, 376], 8, fill=WHITE)                                   # the controller, and the cog
        d.ellipse([902, 358, 922, 378], outline=WHITE, width=6)
        self.tabs(d, 470, ("ACTIVITY", "YOUR STUFF", "COMMUNITY", "GAME INFO"), 0)
        words(d, (EDGE, 522), "TODAY", 16, GREY)
        self.status(img)
        self.foot(img, (("A", "SELECT"), ("B", "BACK")))
        return img

    def details(self, pressed):
        """The page, its Play button chosen, and pressed in."""
        img = self.page.copy()
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = 28 + 4 * pressed, 340 + 3 * pressed, 300 - 4 * pressed, 396 - 3 * pressed
        d.rectangle([x0, y0, x1, y1], fill=GREEN)
        d.polygon([(54, 355), (54, 381), (77, 368)], fill=WHITE)
        words(d, (94, 366), "Play", 27)
        return img

    def launch_page(self):
        """The launch screen, but for what changes on it."""
        img = ImageEnhance.Brightness(self.art.hero(1, (W, H))).enhance(0.42)
        logo = self.art.logo(1, 300, 132)
        img.paste(logo, ((W - logo.width) // 2, 64), logo)
        controls(img, (W / 2, 276), 330)
        d = ImageDraw.Draw(img)
        text, name = "This game will use the ", "Official Layout"
        x = (W - font(PLAIN, 21).getlength(text) - font(BOLD, 21).getlength(name)) / 2
        words(d, (x, 374), text, 21, name=PLAIN)
        words(d, (x + font(PLAIN, 21).getlength(text), 374), name, 21)
        d.rectangle([392, 474, 568, 520], fill=BLUE)
        words(d, (W / 2, 496), "SKIP", 20, WHITE, "mm")
        self.status(img)
        self.foot(img, (("A", "SELECT"), ("B", "BACK")))
        return img

    def launching(self, done, turn):
        """The launch screen: so much of the shaders processed (0 to 1), and the spinner turned so many degrees."""
        img = self.launch.copy()
        text = f"Processing Vulkan shaders ({round(100 * done)}%)"
        words(ImageDraw.Draw(img), (332, 436), text, 21)
        spokes(img, (306, 437), 15, turn)
        return img


def controls(img, at, wide):
    """A line drawing of the Deck's front, as wide, from the card's own measurements (steam_deck_layout.py); drawn twice as large."""
    k = 2 * wide / L.WIDTH
    size = (round(L.WIDTH * k) + 12, round(L.HEIGHT * k) + 12)
    mask = Image.new("L", size)
    d = ImageDraw.Draw(mask)

    def box(x, z, w, h, r, line=6):
        cx, cy = size[0] / 2 + x * k, size[1] / 2 - (z - L.HEIGHT / 2) * k
        d.rounded_rectangle([cx - w * k / 2, cy - h * k / 2, cx + w * k / 2, cy + h * k / 2], r * k, outline=255, width=line)

    box(0, L.HEIGHT / 2, L.WIDTH, L.HEIGHT, 24)
    box(L.SCREEN["x"], L.SCREEN["z"], L.SCREEN["width"], L.SCREEN["height"], 1)
    for side in ("left", "right"):
        box(*L.PADS[side], L.PADS["size"], L.PADS["size"], L.PADS["r"])
        box(*L.STICKS[side], 2 * L.STICK["top"], 2 * L.STICK["top"], L.STICK["top"])
    for x, z, length, width in L.PILLS.values():
        box(x, z, length, width, width / 2, 5)
    for _, degrees in L.FACE_BUTTONS:
        a, r = math.radians(degrees), L.ABXY["r"]
        box(L.ABXY["x"] + L.ABXY["reach"] * math.cos(a), L.ABXY["z"] + L.ABXY["reach"] * math.sin(a), 2 * r, 2 * r, r, 5)
    half, arm = L.DPAD["span"] / 2, L.DPAD["arm"] / 2
    cx, cy = size[0] / 2 + L.DPAD["x"] * k, size[1] / 2 - (L.DPAD["z"] - L.HEIGHT / 2) * k
    cross = [(arm, half), (arm, arm), (half, arm), (half, -arm), (arm, -arm), (arm, -half)]
    cross += [(-x, -y) for x, y in cross]
    d.line([(cx + x * k, cy + y * k) for x, y in cross + cross[:2]], fill=255, width=5, joint="curve")
    small = mask.resize((size[0] // 2, size[1] // 2), Image.LANCZOS)
    img.paste(WHITE, (round(at[0] - small.width / 2), round(at[1] - small.height / 2)), small)


def spokes(img, at, r, turn):
    """The spinner: eight spokes, fading round it, drawn four times as large."""
    size = 8 * (r + 3)
    mask = Image.new("L", (size, size))
    d, c = ImageDraw.Draw(mask), size / 2
    for n in range(8):
        a = math.radians(45 * n)
        bright = 1 - ((turn / 360 - n / 8) % 1.0)
        ends = [(c + 4 * s * math.cos(a), c + 4 * s * math.sin(a)) for s in (0.5 * r, r)]
        d.line(ends, fill=round(40 + 215 * bright), width=14)
    small = mask.resize((size // 4, size // 4), Image.LANCZOS)
    img.paste(WHITE, (round(at[0] - small.width / 2), round(at[1] - small.height / 2)), small)


def boot(t):
    """SteamOS starting, t from 0 to 1: the Steam Deck's orb swells up, its half ring sweeps round it, and a glow runs round them."""
    k, r = 2, 2 * 62                                          # drawn twice as large; the orb's radius
    size = 600 * k
    img = Image.new("RGB", (size, size))
    d, c = ImageDraw.Draw(img), size // 2
    shown = L.ease(t / 0.22)
    glow = Image.new("RGB", (size, size))
    ends = ((201, 87, 230), (26, 159, 255))                   # the orb's two colours in the logo
    gd = ImageDraw.Draw(glow)
    for n in range(72):
        mixed = tuple(round(a + (b - a) * (0.5 + 0.5 * math.cos(math.radians(5 * n)))) for a, b in zip(*ends))
        bright = max(0.0, 1 - n / 60) * L.ease((t - 0.1) / 0.25)
        gd.arc([c - 2.5 * r, c - 2.5 * r, c + 2.5 * r, c + 2.5 * r], 760 * t - 5 * n - 7, 760 * t - 5 * n, fill=tuple(round(v * bright) for v in mixed), width=18)
    img.paste(glow.filter(ImageFilter.GaussianBlur(9)), (0, 0))
    outer, inner = r * 24.69 / 12.35, r * 15.83 / 12.35        # the half ring's radii beside the orb's, in the logo
    sweep = 180 * L.ease((t - 0.12) / 0.3)
    if sweep > 1:
        d.arc([c - outer, c - outer, c + outer, c + outer], -90, -90 + sweep, fill=WHITE, width=round(outer - inner))
    rr = r * shown * (1 + 0.12 * math.sin(math.pi * min(1.0, t / 0.34)))
    if rr > 2:
        y, x = np.mgrid[0:size, 0:size]
        across = np.clip(((x - c) * 0.9 + (y - c) * 0.435) / (2 * r) + 0.5, 0, 1)[..., None]
        orb = Image.fromarray((np.array(ends[0]) * (1 - across) + np.array(ends[1]) * across).astype(np.uint8))
        disc = Image.new("L", (size, size))
        ImageDraw.Draw(disc).ellipse([c - rr, c - rr, c + rr, c + rr], fill=255)
        img.paste(orb, (0, 0), disc)
    out = Image.new("RGB", (W, H))
    out.paste(img.resize((600, 600), Image.LANCZOS), ((W - 600) // 2, 0))
    return out


class Screens:
    def __init__(self, made_up):
        self.os, self.game, self.off = SteamOS(made_up), TitanFrame(), still()

    def frame(self, f):
        """The display at clip frame f."""
        if f < L.BOOT[0] or f >= L.SLEEP[1]:
            return self.off
        if f < L.BOOT[1]:
            t = (f - L.BOOT[0]) / (L.BOOT[1] - L.BOOT[0])
            return Image.blend(self.off, faded(boot(t), 1 - L.ease((t - 0.86) / 0.14)), L.ease((f - L.BOOT[0] + 1) / 3))
        if f < L.PAGE[0] + 8:
            return self.home(f)
        if f < L.LAUNCHING[0]:
            return self.os.details(self.tap(f, L.LAUNCH))
        if f < L.PLAY[0]:
            return self.starting(f)
        img = self.game.frame(f)
        if f < L.PLAY[0] + 8:
            img = faded(img, L.ease((f - L.PLAY[0] + 1) / 8))
        if f < L.SLEEP[0]:
            return img
        return Image.blend(faded(img, 1 - L.ease((f - L.SLEEP[0] + 1) / 5)), self.off, L.ease((f - L.SLEEP[0] - 3) / 5))

    @staticmethod
    def tap(f, at):
        return L.ease((f - at + 1) / 2) * (1 - L.ease((f - at - 2) / 3))

    def home(self, f):
        img = self.os.home(L.ease((f - L.BROWSE) / 11), self.tap(f, L.CHOOSE))
        if f < L.HOME[0] + 8:
            img = faded(img, L.ease((f - L.HOME[0] + 1) / 8))
        opened = L.ease((f - L.CHOOSE - 1) / 7)
        return Image.blend(img, self.os.details(0), opened) if opened else img

    def starting(self, f):
        """The launch screen comes up over the page, its shaders are processed, and it goes dark for the game."""
        f0, f1 = L.LAUNCHING
        img = self.os.launching(0.12 + 0.88 * L.ease((f - f0) / (f1 - f0 - 6)), 15 * (f - f0))
        if f < f0 + 6:
            return Image.blend(self.os.details(0), img, L.ease((f - f0 + 1) / 6))
        return faded(img, 1 - L.ease((f - f1 + 5) / 5))
