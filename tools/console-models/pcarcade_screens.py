"""What the PC Arcade Systems card's screen shows, frame by frame, for pcarcade_video.py (the video) and pcarcade_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Groove Courier: its title with INSERT COIN, CREDIT 1 and PRESS START as the coin and START do their part, then a song of it
at 1280 x 720. Many of the arcades' PC-based machines play music games, and no other cabinet on the cards shows one: Pip skates down a street that dances with
her, notes run along the bar at the foot of the picture to a ring, and each button, or each push of the stick, answers the note in the ring as it gets there.
paintings.py had the street, Pip's poses and the people painted. pcarcade_layout.py has the timing.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcarcade_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from daphne_cels import cels  # noqa: E402
from hd_screens import edged, fitted, prompt, put, reel, shadow, shine, shown, window, words  # noqa: E402

W, H = L.DRAWN
PINK, CYAN, YELLOW, WHITE, INK, PURPLE = (255, 42, 150), (20, 200, 240), (255, 222, 30), (255, 255, 255), (24, 8, 40), (128, 40, 200)
NOTE = dict(pink=PINK, blue=CYAN, gold=YELLOW, left=WHITE, right=WHITE, all=(255, 120, 30))
FAR = 489                                      # where the road meets the houses
ROAD = (154, 2.87)                             # half its width there, and how fast it widens
STAND = 588                                    # where Pip's skates are
BAR = (604, 704)                               # the notes' bar
RING = (236, 654, 46)                          # the ring they run to: its middle and radius
SPEED = 11.0                                   # pixels a frame
# Pip's poses, the first sheet's and then the second's
GROOVE_L, GROOVE_R, CLAP, SKATE_L, SKATE_R, CROUCH, STAR, SPIN, POINT, PUNCH_L, PUNCH_R, HIPS_L, HIPS_R, KICK_L, KICK_R, PARCEL, THROW_R, THROW_L = range(18)
PIP = [(78, GROOVE_L), (84, GROOVE_R), (92, GROOVE_L), (100, GROOVE_R), (108, GROOVE_L), (116, PUNCH_L), (126, GROOVE_L), (132, HIPS_L), (140, HIPS_R), (148, CLAP), (158, CROUCH), (164, SKATE_L), (175, GROOVE_L), (180, PUNCH_R),
       (188, PUNCH_L), (196, KICK_L), (204, PARCEL), (212, SKATE_R), (223, GROOVE_R), (228, THROW_R), (236, HIPS_R), (244, CLAP), (252, KICK_R), (260, SKATE_L), (268, SKATE_R), (276, SPIN), (284, CROUCH), (292, STAR), (308, POINT)]
PIP_X = [(78, 640), (160, 640), (174, 470), (208, 470), (224, 800), (256, 800), (267, 590), (276, 660), (292, 640), (334, 640)]
LEAP = (292, 308, 120)
THROWN = [(229, 920, 300, 1130, 470)]          # the parcel she throws: when, from where and to where
PEOPLE = [(108, 578, 0.60, 0), (286, 540, 0.47, 3), (W - 286, 540, 0.47, 4), (W - 108, 578, 0.60, 8)]        # where they dance, how big, and who


def now(f):
    """Pip's pose at frame f, and since when."""
    start, pose = [(at, p) for at, p in PIP if at <= f][-1]
    return pose, f - start


def hop(f, late=0.0):
    """A dancer's hop, 0 to 1, on every beat of the song."""
    return abs(math.sin(math.pi * ((f - L.NOTES[0][0]) / L.BEAT - late)))


class Screens:
    def __init__(self, made_up, paintings):
        def path(name):
            return os.path.join(paintings, f"pcarcade_groove_{name}.png")
        self.pip = [self.cut(cel, 9) for cel in cels(path("pip1"), 3, 3) + cels(path("pip2"), 3, 3)]
        self.people = [self.cut(cel, 7) for cel in cels(path("crowd"), 3, 3)]
        street = fitted(path("street"), (W, H), (0.0, 0.127, 1.0, 0.971)).filter(ImageFilter.GaussianBlur(2.4))
        self.street = Image.blend(street, Image.new("RGB", (W, H), (84, 60, 190)), 0.50)       # in violet shade, so that the dancers stand out from it
        self.keyart = path("keyart")                                              # the board's and the card's picture (pcarcade_print.py)
        mark = Image.open(os.path.join(made_up, "library", "media", "ps2", "logos", "Groove Courier (Europe).png")).convert("RGBA")
        self.logo = mark.crop(mark.getbbox())

    @staticmethod
    def cut(cel, thick):
        """A figure with a white edge, as if cut out of paper."""
        figure, middle, foot = cel
        return edged(figure, WHITE, thick), middle + thick + 2, foot + 2 * thick

    # ---- The title --------------------------------------------------------------------------------------------------------

    def title(self, f):
        t = L.title_time(f)
        img = self.street.copy()
        self.road(img, t)
        late = L.NOTES[0][0] + t                                                  # the street dances on from the last beat of the song
        self.dancers(img, late, PEOPLE[2:] + [(730, 578, 0.60, 0)])
        beat = 0.5 + 0.5 * math.cos(2 * math.pi * t / L.BEAT)                     # and the name swells on each
        shadow(img, 270, STAND + 10, 190)
        side = (t + L.BEAT // 2) // L.BEAT % 2
        put(img, self.pip[(POINT, GROOVE_R)[side]], 270, STAND + 10 - 12 * hop(late), 1.34, 1 + 0.05 * beat)
        wide = round(730 * (1 + 0.035 * beat))
        mark = edged(edged(self.logo.resize((wide, round(wide * self.logo.height / self.logo.width)), Image.LANCZOS), INK, 10), WHITE, 5)
        img.paste(mark, (846 - mark.width // 2, 186 - mark.height // 2), mark)
        ImageDraw.Draw(img).rectangle([0, BAR[0] + 6, W, H], fill=(44, 14, 74))
        ImageDraw.Draw(img).rectangle([0, BAR[0] - 2, W, BAR[0] + 6], fill=WHITE)
        return prompt(L, f, img, "© VELVET COMET", (YELLOW, INK, WHITE), y=662)

    # ---- The song ---------------------------------------------------------------------------------------------------------

    def road(self, img, f):
        """The road running towards her: bands and a broken line that come out of the distance."""
        d = ImageDraw.Draw(img)

        def at(z):
            return FAR + (H - FAR) / z

        def half(y):
            return ROAD[0] + (y - FAR) * ROAD[1]
        run = f * 0.045
        for k in range(14):
            near, far = 1.0 + (k * 0.5 - run) % 7.0, 1.0 + (k * 0.5 - run) % 7.0 + 0.25
            y0, y1 = at(far), at(near)
            d.polygon([(W / 2 - half(y0), y0), (W / 2 + half(y0), y0), (W / 2 + half(y1), y1), (W / 2 - half(y1), y1)], fill=(104, 30, 150))
            for side in (-1, 1):
                x0, x1, r0, r1 = W / 2 + side * half(y0) * 0.5, W / 2 + side * half(y1) * 0.5, 2 + (y0 - FAR) * 0.05, 2 + (y1 - FAR) * 0.05
                d.polygon([(x0 - r0, y0), (x0 + r0, y0), (x1 + r1, y1), (x1 - r1, y1)], fill=(PINK, YELLOW)[k % 2])

    def dancers(self, img, f, people=PEOPLE):
        """The people of the city, hopping to the beat."""
        for n, (x, foot, scale, who) in enumerate(people):
            up = hop(f, 0.12 * (n % 3))
            shadow(img, x, foot, 150 * scale, 110)
            put(img, self.people[who], x, foot - 26 * up, scale, 0.94 + 0.10 * up, 5.0 * math.sin(math.pi * (f - 78) / L.BEAT + n))

    def skater(self, img, f):
        """Pip, each new pose with a spring in it."""
        pose, since = now(f)
        a, b, high = LEAP
        t = phase(f, a, b)
        up = high * 4 * t * (1 - t) if a <= f < b else 10 * hop(f)
        tall = 1 + 0.13 * math.exp(-since / 3.2) * math.cos(since * 1.25)
        x = keyed(PIP_X, f)
        shadow(img, x, STAND, 130 - up * 0.3)
        if pose in (SKATE_L, SKATE_R, STAR, SPIN):
            for back, tint in ((6, CYAN), (3, PINK)):
                t = phase(f - back, a, b)
                lift = high * 4 * t * (1 - t) if a <= f - back < b else 0
                put(img, self.pip[now(f - back)[0]], keyed(PIP_X, f - back), STAND - lift, 0.92, tint=tint, share=1.0, alpha=0.30)
        put(img, self.pip[pose], x, STAND - up, 0.92, tall)

    def parcels(self, img, f):
        """The parcel she throws, turning over as it goes."""
        for at, x0, y0, x1, y1 in THROWN:
            t = phase(f, at, at + 15)
            if 0 < t < 1:
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - 230 * t * (1 - t)
                box = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
                d = ImageDraw.Draw(box)
                d.rectangle([4, 10, 60, 54], fill=(206, 146, 84), outline=INK, width=6)
                d.rectangle([27, 10, 37, 54], fill=PINK)
                box = box.rotate(-400 * t, Image.BICUBIC, expand=True)
                img.paste(box, (round(x - box.width / 2), round(y - box.height / 2)), box)

    def note(self, d, kind, x, y, r):
        """A note: a disc in its button's colour, or a white one with the way to push the stick."""
        d.ellipse([x - r - 7, y - r - 7, x + r + 7, y + r + 7], fill=INK)
        d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE)
        if kind in ("left", "right"):
            way = -1 if kind == "left" else 1
            d.polygon([(x + way * r * 0.72, y), (x - way * r * 0.1, y - r * 0.68), (x - way * r * 0.1, y - r * 0.28), (x - way * r * 0.66, y - r * 0.28), (x - way * r * 0.66, y + r * 0.28), (x - way * r * 0.1, y + r * 0.28),
                       (x - way * r * 0.1, y + r * 0.68)], fill=PURPLE)
            return
        s = r * 0.80
        d.ellipse([x - s, y - s, x + s, y + s], fill=NOTE[kind])
        if kind == "all":
            d.polygon([(x + s * (0.9 if k % 2 == 0 else 0.42) * math.sin(math.pi * k / 5), y - s * (0.9 if k % 2 == 0 else 0.42) * math.cos(math.pi * k / 5)) for k in range(10)], fill=WHITE)
        else:
            d.ellipse([x - s * 0.62, y - s * 0.72, x + s * 0.1, y - s * 0.1], fill=tuple(round(c + (255 - c) * 0.7) for c in NOTE[kind]))

    def bar(self, img, f):
        """The bar the notes run along, and the ring they're struck in."""
        d = ImageDraw.Draw(img)
        (y0, y1), (x, y, r) = BAR, RING
        d.rectangle([0, y0 - 8, W, y1 + 8], fill=WHITE)
        d.rectangle([0, y0, W, y1], fill=(44, 14, 74))
        for k in range(12):                                                       # the beats
            bx = x + ((L.NOTES[0][0] - f + 0.0) % L.BEAT + k * L.BEAT) * SPEED - L.BEAT * SPEED
            d.line([(bx, y0), (bx, y1)], fill=(92, 44, 136), width=5)
        struck = [(at, kind) for at, kind in L.NOTES if at <= f]
        fresh = f - struck[-1][0] if struck else 99
        lit = NOTE[struck[-1][1]] if fresh < 6 else (120, 70, 170)
        d.ellipse([x - r - 12, y - r - 12, x + r + 12, y + r + 12], fill=WHITE)
        d.ellipse([x - r - 4, y - r - 4, x + r + 4, y + r + 4], fill=lit)
        d.ellipse([x - r + 10, y - r + 10, x + r - 10, y + r - 10], fill=(44, 14, 74))
        for at, kind in reversed(L.NOTES):
            nx = x + (at - f) * SPEED
            if at > f and nx < W + 80:
                self.note(d, kind, nx, y, 44 if kind == "all" else 33)
        if fresh < 9:
            light = Image.new("RGB", img.size)
            g = ImageDraw.Draw(light)
            fade = 1 - fresh / 9
            big = (150 if struck[-1][1] == "all" else 84) * (0.5 + 0.10 * fresh)
            star = [(x + big * (1.0 if k % 2 == 0 else 0.5) * math.cos(math.pi * k / 8 + 0.2), y + big * (1.0 if k % 2 == 0 else 0.5) * math.sin(math.pi * k / 8 + 0.2)) for k in range(16)]
            g.polygon(star, fill=tuple(round(c * fade) for c in NOTE[struck[-1][1]]))
            img = shine(img, light, 16, 0.5)
            d = ImageDraw.Draw(img)
            for k in range(8):                                                    # bits of paper in the three colours
                a, fast = k * 0.785 + struck[-1][0], 12 + 5 * (k % 3)
                px, py = x + fast * fresh * math.cos(a), y + fast * fresh * math.sin(a) + fresh * fresh * 0.9
                d.rectangle([px - 8, py - 8, px + 8, py + 8], fill=(PINK, CYAN, YELLOW)[k % 3])
        return img

    def panel(self, img, f):
        """The score, the count of notes struck, the parcels delivered and the words."""
        struck = [at for at, _ in L.NOTES if at <= f]
        words(img, f"{284500 + 1250 * len(struck) * len(struck):07d}", 34, 50, 54, YELLOW, edge=INK, thick=7, top=WHITE, anchor="lm")
        given = sum(1 for at, kind in L.NOTES if at <= f and kind in ("gold", "all"))
        d = ImageDraw.Draw(img)
        for k in range(5):
            x0, y0 = W - 54 - 66 * (4 - k) - 26, 26
            d.rectangle([x0 - 6, y0 - 6, x0 + 52, y0 + 46], fill=INK)
            d.rectangle([x0, y0, x0 + 46, y0 + 40], fill=(214, 150, 84) if k < given else (110, 70, 150))
            if k < given:
                d.rectangle([x0 + 18, y0, x0 + 28, y0 + 40], fill=PINK)
        (a, b), (c, e) = L.READY, L.GO
        if a <= f < b:
            words(img, "READY?", W / 2, 130, 110, CYAN, edge=INK, thick=12, top=WHITE)
        elif c <= f < e:
            words(img, "SKATE!", W / 2, 130, 150 - 20 * smooth(phase(f, c, c + 4)), PINK, edge=INK, thick=14, top=(255, 214, 236))
        elif f >= L.OVER + 6:
            words(img, "FULL COMBO!", W / 2, 130, 124 - 24 * smooth(phase(f, L.OVER + 6, L.OVER + 11)), YELLOW, edge=INK, thick=13, top=WHITE)
        elif struck:
            pop = 1 + 0.3 * (1 - smooth(phase(f, struck[-1], struck[-1] + 4)))
            words(img, f"{47 + len(struck)}", W / 2 - 20, 72, 92 * pop, PINK, edge=INK, thick=10, top=(255, 190, 224), anchor="rm")
            words(img, "COMBO", W / 2, 84, 46, PINK, edge=INK, thick=8, top=(255, 190, 224), anchor="lm")
            if f < struck[-1] + 7:
                words(img, "PERFECT!", RING[0] + 20, BAR[0] - 50 - 3 * (f - struck[-1]), 50, YELLOW, edge=INK, thick=8, top=WHITE)

    def game(self, f):
        """A frame of the song."""
        beat = math.exp(-((f - L.NOTES[0][0]) % L.BEAT) / 4.0)
        img = self.street.copy()
        self.road(img, f)
        img = window(img, W * 0.005 * beat, H * 0.007 * beat, 1 + 0.010 * beat, (W, H))      # the whole street jumps with the beat
        self.dancers(img, f)
        self.skater(img, f)
        self.parcels(img, f)
        img = self.bar(img, f)
        self.panel(img, f)
        if f >= L.OVER - 8:                                                       # paper streams down at the end
            d = ImageDraw.Draw(img)
            rng = np.random.default_rng(8)
            for n, (x, y, fast) in enumerate(zip(rng.random(70) * W, rng.random(70) * 760, rng.random(70))):
                py = (f - L.OVER + 8) * (16 + 12 * fast) - y
                px, turn = x + 20 * math.sin(f * 0.2 + n), abs(math.sin(f * 0.25 + n))
                if 0 < py < BAR[0] - 10:
                    d.rectangle([px - 9, py - 3 - 9 * turn, px + 9, py + 3 + 9 * turn], fill=(PINK, CYAN, YELLOW, WHITE)[n % 4])
        return img

    def frame(self, f):
        """The screen at frame f of the clip."""
        return shown(reel(L, f, self.title, self.game), L.SCREEN_PX)
