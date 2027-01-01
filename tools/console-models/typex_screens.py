"""What the Type X's screen shows, frame by frame, for typex_video.py (the video) and typex_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Voltcrown: its title with INSERT COIN, CREDIT 1 and PRESS START as the coin and START do their part, then a round of it at
1280 x 720. The board's best known games are fights drawn or built in high definition, seen from the side with a camera that closes in on the great blows; so
Juno, whom the player has, fights Sable on a roof over a city at sunset, answering the stick and the buttons: jabs and a heavy punch, a guard, a roundhouse
kick, a flying kick, a rising uppercut, and the finisher his volt meter pays for. paintings.py had the stage, the title's picture and their poses painted. I
found no photograph of the board's own start-up, so there's none. typex_layout.py has the timing.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import typex_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from big_blue_print import logo  # noqa: E402
from daphne_cels import cels  # noqa: E402
from hd_screens import edged, fitted, prompt, put, reel, shadow, shine, shown, window, words  # noqa: E402

W, H = L.DRAWN
STAGE = (1400, 933)                            # the stage, and the ground line on it
GROUND = 768
SIZE = 1.10                                    # the fighters' share of the paintings' size
WHITE, CYAN, AMBER, CRIMSON = (255, 255, 255), (70, 226, 255), (255, 196, 40), (255, 52, 74)
# Juno's poses, the first sheet's and then the second's
REST, LOW, DASH, JAB, PUNCH, DRAW, GUARD, STRUCK, WIN, KNEE, KICK, SPIN, TUCK, FLY, LAND, CHARGE, RISE, BLAST = range(18)
# and Sable's
STAND, SWAY, STRIDE, WIND, SLASH, BLOCK, REEL, DOUBLE, FLUNG = range(9)

JUNO = [(78, REST), (111, DASH), (126, JAB), (131, DRAW), (134, JAB), (140, DRAW), (143, PUNCH), (155, DRAW), (159, REST), (162, GUARD), (179, REST), (184, KNEE), (186, KICK), (194, SPIN), (199, REST), (201, TUCK),
        (208, FLY), (219, LAND), (227, CHARGE), (235, RISE), (250, TUCK), (256, LAND), (262, REST), (266, CHARGE), (274, BLAST), (304, REST), (309, WIN)]
JUNO_X = [(78, 480), (110, 480), (125, 700), (143, 712), (147, 752), (160, 752), (168, 744), (174, 700), (184, 712), (190, 792), (199, 790), (219, 930), (233, 940), (238, 990), (256, 1000), (264, 990), (271, 800), (334, 800)]
JUMPS = [((201, 219), 170), ((235, 256), 190)]
SABLE = [(78, STAND), (128, REEL), (133, SWAY), (136, DOUBLE), (143, SWAY), (145, REEL), (157, STAND), (159, STRIDE), (165, WIND), (169, SLASH), (178, STAND), (188, REEL), (200, STAND), (204, BLOCK), (224, STAND), (236, FLUNG), (264, DOUBLE),
         (270, SWAY), (278, REEL), (300, FLUNG)]
SABLE_X = [(78, 940), (128, 940), (134, 952), (142, 966), (145, 974), (157, 1060), (162, 1052), (170, 972), (178, 984), (188, 992), (198, 1072), (212, 1064), (220, 1104), (236, 1104), (264, 1190), (278, 1180), (300, 1190), (318, 1220), (334, 1220)]
FLIGHTS = [((236, 264), 210), ((300, 318), 110)]
CAMERA = [(78, 60, 1.04), (118, 40, 1.06), (145, 130, 1.16), (160, 130, 1.08), (172, 150, 1.10), (190, 210, 1.16), (204, 150, 1.05), (228, 220, 1.12), (238, 330, 1.20), (258, 190, 1.04), (268, 190, 1.06), (273, 330, 1.44), (279, 180, 1.03),
          (298, 190, 1.05), (306, 200, 1.08), (322, 420, 1.28), (334, 430, 1.30)]
# The blows that land: when, where on the stage, how big, and whether she blocked it
HITS = [(128, 930, 470, 110, False), (136, 948, 500, 120, False), (145, 964, 470, 190, False), (188, 1000, 430, 210, False), (213, 1040, 470, 130, True), (236, 1086, 440, 260, False)] + [
    (278 + 3 * k, 1150 + (-16, 24, -30, 14, 30, -12, 6, 0)[k], 520 + (-40, 20, -70, 46, -10, -60, 30, 0)[k], 150, False) for k in range(8)] + [(302, 1180, 510, 330, False)]
PARRY = (170, 782, 470, 150)                   # her blade on his guard
SWEEPS = [(186, 60, 250, 210, -60, 40, AMBER), (208, 70, 130, 150, -40, 20, AMBER), (235, 30, 210, 230, -70, 84, CYAN)]                # his great strokes: when, from his middle across and up, how big, from and to
SUPER = (268, 304)
LEFT = [(78, 1.0), (128, 0.95), (136, 0.90), (145, 0.79), (188, 0.67), (213, 0.66), (236, 0.50), (278, 0.44), (281, 0.38), (284, 0.32), (287, 0.26), (290, 0.20), (293, 0.14), (296, 0.08), (299, 0.04), (302, 0.0)]


def now(script, f):
    """A fighter's pose at frame f, and since when."""
    start, pose = [(at, p) for at, p in script if at <= f][-1]
    return pose, f - start


def height(arcs, f):
    for (a, b), high in arcs:
        if a <= f < b:
            t = phase(f, a, b)
            return high * 4 * t * (1 - t)
    return 0.0


def bolt(d, x0, y0, x1, y1, rng, colour, wide, wild):
    """A fork of lightning."""
    n = max(3, round(math.hypot(x1 - x0, y1 - y0) / 34))
    line = [(x0 + (x1 - x0) * k / n + (rng.random() - 0.5) * wild * 0.5 * (0 < k < n), y0 + (y1 - y0) * k / n + (rng.random() - 0.5) * wild * (0 < k < n)) for k in range(n + 1)]
    d.line(line, fill=colour, width=wide, joint="curve")


class Screens:
    def __init__(self, made_up, paintings):
        def path(name):
            return os.path.join(paintings, f"typex_volt_{name}.png")
        self.juno = cels(path("juno1"), 3, 3) + cels(path("juno2"), 3, 3)
        self.sable = cels(path("sable"), 3, 3)
        self.stage = fitted(path("stage"), STAGE).filter(ImageFilter.GaussianBlur(1.6))           # a little out of focus, behind the fighters
        self.art = fitted(path("keyart"), (1408, 830), (0.0, 0.0, 1.0, 0.885))
        mark = logo(made_up, "voltcrwn")
        self.logo = mark.resize((760, round(760 * mark.height / mark.width)), Image.LANCZOS)
        face, middle, _ = self.juno[REST]
        self.faces = dict(JUNO=self.portrait(face, middle + 22, False), SABLE=self.portrait(self.sable[STAND][0], self.sable[STAND][1] - 16, True))

    def portrait(self, figure, x, red):
        """A fighter's face for the strength bars."""
        box = (round(x - 46), 0, round(x + 46), 92)
        back = Image.new("RGBA", (92, 92), ((120, 24, 40) if red else (20, 84, 120)) + (255,))
        back.alpha_composite(figure.crop(box))
        return back.convert("RGB").resize((84, 84), Image.LANCZOS)

    # ---- The title --------------------------------------------------------------------------------------------------------

    def title(self, f):
        t = L.title_time(f) / (L.PLAY[0] + L.LENGTH - L.TITLE_AT[0])
        img = window(self.art, 64 - 20 * t, 20 * t, 1.02 + 0.06 * t, (W, H))
        light = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(light)
        k = L.title_time(f) // 3
        rng = np.random.default_rng(k)
        for n in range(3):                                                       # the blow they both strike goes on crackling
            a = rng.random() * 6.28
            bolt(d, 636, 150, 636 + 300 * math.cos(a), 150 + 150 * math.sin(a), rng, (CYAN, (255, 120, 140))[n % 2], 5, 60)
        d.ellipse([590, 104, 682, 196], fill=(150, 150, 160))
        img = shine(img, light, 26, 0.8)
        shade = np.ones((H, 1, 1))
        shade[400:, 0, 0] = np.linspace(1.0, 0.42, H - 400)
        img = Image.fromarray((np.asarray(img, float) * shade).astype("uint8"))
        mark = edged(self.logo, (26, 10, 44), 9)
        img.paste(mark, ((W - mark.width) // 2, 552 - mark.height), mark)
        return prompt(L, f, img, "© ARCWAVE", ((255, 170, 40), (40, 10, 50), (255, 246, 200)))

    # ---- The round --------------------------------------------------------------------------------------------------------

    def man(self, img, f):
        """Juno, with the shadows he leaves as he strikes."""
        pose, since = now(JUNO, f)
        x, up = keyed(JUNO_X, f), height(JUMPS, f)
        shadow(img, x, GROUND - 2, 150 - up * 0.2)
        if pose in (DASH, KICK, FLY, RISE) or pose == PUNCH and since < 5:
            for back, faint in ((6, 0.22), (4, 0.34), (2, 0.48)):
                old, _ = now(JUNO, f - back)
                put(img, self.juno[old], keyed(JUNO_X, f - back), GROUND - height(JUMPS, f - back), SIZE, tint=CYAN, share=0.85, alpha=faint)
        struck = PARRY[0] <= f < PARRY[0] + 3
        calm = pose in (REST, GUARD, WIN, CHARGE)
        tall = 1.0 + (0.016 * math.sin(f * 0.21) if calm else 0.05 * max(0, 3 - since) / 3)
        put(img, self.juno[pose], x + (6 * (-1) ** f if struck else 0), GROUND - up, SIZE, tall, tint=WHITE if struck else None, share=0.4)

    def woman(self, img, f):
        """Sable."""
        pose, since = now(SABLE, f)
        x, up = keyed(SABLE_X, f), height(FLIGHTS, f)
        shadow(img, x, GROUND - 2, 150 - up * 0.2)
        flash = any(at <= f < at + 2 for at, _, _, _, held in HITS if not held)
        jolt = 9 * (-1) ** f if any(at <= f < at + 4 for at, *_ in HITS) else 0
        turn = 0.0
        if pose == FLUNG:                                                       # she turns over as she falls, and lies flat at the end
            turn = keyed([(236, 10), (250, -20), (263, -44)], f) if f < 264 else keyed([(300, 6), (318, -33)], f)
        calm = pose in (STAND, SWAY, BLOCK)
        tall = 1.0 + (0.016 * math.sin(f * 0.19 + 2.0) if calm else 0.0)
        put(img, self.sable[pose], x + jolt, GROUND - up + (12 if f >= 318 else 0), SIZE, tall, turn, tint=CYAN if flash and f >= SUPER[0] else WHITE if flash else None, share=0.7)

    def sweeps(self, d, f):
        """The light behind his great strokes, each a crescent that opens and thins."""
        for at, dx, dy, r, a0, a1, colour in SWEEPS:
            t = f - at
            if not 0 <= t < 9:
                continue
            x, y = keyed(JUNO_X, f) + dx, GROUND - height(JUMPS, f) - dy
            lead, tail = a0 + (a1 - a0) * min(1.0, (t + 1) / 4), a0 + (a1 - a0) * max(0.0, (t - 3) / 6)
            fade = 1 - max(0.0, (t - 3) / 6)
            for deep, share in ((0.40, 0.45), (0.16, 1.0)):
                outer, inner = [], []
                for k in range(19):
                    a = math.radians(tail + (lead - tail) * k / 18)
                    thin = deep * math.sin(math.pi * (0.06 + 0.9 * k / 18)) * fade
                    outer.append((x + r * math.cos(a), y - r * math.sin(a)))
                    inner.append((x + r * (1 - thin) * math.cos(a), y - r * (1 - thin) * math.sin(a)))
                d.polygon(outer + inner[::-1], fill=tuple(round(c * share * fade) for c in colour))

    def blows(self, d, f):
        """Every blow's burst: a star that opens, a ring, and sparks that fly and fall; blue where it was blocked."""
        for n, (at, x, y, size, held) in enumerate(HITS + [(*PARRY, True)]):
            t = f - at
            if not 0 <= t < 12:
                continue
            fade = 1 - t / 12
            colours = ((60, 150, 255), (200, 236, 255)) if held else ((60, 190, 255), (220, 250, 255)) if 268 <= at else ((255, 120, 20), (255, 236, 170))
            rng = np.random.default_rng(n + 5)
            if t < 6:
                for share, colour in zip((1.0, 0.55), colours):
                    r = size * share * (0.55 + 0.14 * t)
                    star = []
                    for k in range(18):
                        a = math.pi * k / 9 + n
                        out = r * (0.7 + 0.5 * rng.random()) if k % 2 == 0 else r * (0.26 - 0.03 * t)
                        star.append((x + out * math.cos(a), y + out * math.sin(a)))
                    d.polygon(star, fill=tuple(round(c * (1 - t / 7)) for c in colour))
            ring = size * (0.4 + 0.11 * t)
            d.ellipse([x - ring, y - ring * 0.9, x + ring, y + ring * 0.9], outline=tuple(round(c * fade * 0.7) for c in colours[0]), width=max(3, round(11 * fade)))
            for _ in range(12):
                a, fast = rng.random() * 6.28, size * (0.07 + 0.11 * rng.random())
                px, py = x + fast * t * math.cos(a), y + fast * t * math.sin(a) + 1.1 * t * t
                d.line([(px, py), (px - fast * 1.5 * math.cos(a), py - fast * 1.5 * math.sin(a) - 1.6 * t)], fill=tuple(round(c * fade) for c in colours[1]), width=5)

    def volts(self, d, f):
        """The lightning: about his fist as he charges, and the storm of his finisher."""
        x, up = keyed(JUNO_X, f), height(JUMPS, f)
        rng = np.random.default_rng(f // 2)
        pose, since = now(JUNO, f)
        if pose == CHARGE:
            cx, cy = x - 118, GROUND - 128
            for k in range(7):
                a = k * 0.9 + f
                far = (150 - 10 * since) * (0.6 + rng.random() * 0.6)
                bolt(d, cx + far * math.cos(a), cy + far * math.sin(a), cx, cy, rng, (40, 170, 255), 5, 40)
            d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(120, 230, 255))
        if pose == RISE and f < 248:
            for _ in range(4):
                bolt(d, x + 60, GROUND - up - 440, x + (rng.random() - 0.5) * 240, GROUND - up + 90, rng, (40, 150, 255), 6, 60)
        if 276 <= f < 302:
            x0, x1, y = x + 210, keyed(SABLE_X, f) + 20, GROUND - 268
            grow = smooth(phase(f, 276, 279)) * (1 - smooth(phase(f, 298, 302)))
            pulse = 1 + 0.16 * math.sin(f * 2.1)
            for wide, colour in ((92, (10, 70, 190)), (56, (30, 150, 255)), (24, (200, 246, 255))):
                r = wide * grow * pulse
                d.polygon([(x0 - 20, y), (x0 + 50, y - r), (x1, y - r * 1.25), (x1 + 60, y), (x1, y + r * 1.25), (x0 + 50, y + r)], fill=colour)
            for k in range(6):
                bolt(d, x0, y, x1 + 30, y + (k - 2.5) * 74, rng, ((90, 210, 255), (230, 250, 255))[k % 2], 6, 130)

    def panel(self, img, f):
        """The strength bars, the faces, the clock, the volt meters and the count of his blows."""
        left = [v for at, v in LEFT if at <= f][-1]
        last = [at for at, _ in LEFT if at <= f][-1]
        before = ([1.0] + [v for at, v in LEFT if at < last - 20])[-1]
        slow = max(left, before + (left - before) * smooth(phase(f, last + 8, last + 24)))
        mine = keyed([(78, 1.0), (170, 1.0), (174, 0.94), (334, 0.94)], f)
        charge = keyed([(78, 0.5), (128, 0.55), (188, 0.75), (236, 0.95), (244, 1.0), (272, 1.0), (276, 0.0), (334, 0.1)], f)
        flash = charge > 0.99 and f % 6 < 3
        self.fighter(img, 1, "JUNO", (mine, mine), (charge, WHITE if flash else (60, 210, 255), (150, 236, 255)), int(f >= 306))
        self.fighter(img, -1, "SABLE", (slow, left), (0.35 + (f - 78) * 0.001, (230, 70, 90), (255, 160, 170)), 0)
        ImageDraw.Draw(img).polygon([(584, 18), (696, 18), (680, 92), (600, 92)], fill=(16, 12, 28))
        words(img, str(82 - (f - L.PLAY[0]) // 15), W / 2, 54, 58, AMBER, edge=(16, 12, 28), thick=2, top=WHITE)
        self.calls(img, f)

    def fighter(self, img, way, tag, strength, volts, won):
        """A fighter's half of the panel, the left one for way 1 and its mirror image for -1: the name, the strength (what the last blow took, then what's left),
        the volt meter (how full, its colour and its word's) and the rounds won."""
        d = ImageDraw.Draw(img)
        side = "lm" if way > 0 else "rm"

        def x(a):
            return a if way > 0 else W - a

        def bar(a0, a1, y0, y1, fill, lean=14):
            d.polygon([(x(a0), y0), (x(a1), y0), (x(a1 + lean), y1), (x(a0 + lean), y1)], fill=fill)
        bar(112, 566, 30, 74, (16, 12, 28))
        bar(122, 556, 36, 68, (74, 18, 34))
        for share, high, low in zip(strength, ((255, 80, 60), (255, 240, 120)), ((200, 30, 30), (255, 160, 20))):       # the bars empty from the clock outwards
            if share > 0.004:
                a1 = 122 + 434 * share
                bar(122, a1, 36, 52, high, 7)
                bar(129, a1 + 7, 52, 68, low, 7)
        at = (min(x(22), x(22 + 84)), 24)
        d.rectangle([at[0] - 5, at[1] - 5, at[0] + 88, at[1] + 88], fill=(240, 236, 226))
        img.paste(self.faces[tag], at)
        words(img, tag, x(126), 92, 28, WHITE, edge=(16, 12, 28), thick=4, name="arialbi.ttf", anchor=side)
        for k in range(2):
            d.ellipse([x(530 - 34 * k) - 11, 84, x(530 - 34 * k) + 11, 106], fill=AMBER if k < won else (40, 34, 56), outline=(240, 236, 226), width=4)
        full, colour, ink = volts
        bar(40, 400, 664, 694, (16, 12, 28), -12)
        bar(48, 390, 670, 688, (50, 40, 80), -8)
        bar(48, 48 + 342 * full, 670, 688, colour, -8)
        words(img, "VOLT", x(44), 648, 24, ink, edge=(16, 12, 28), thick=4, name="arialbi.ttf", anchor=side)

    def calls(self, img, f):
        """The words over the round."""
        (a, b), (c, e) = L.READY, L.GO
        if a <= f < b:
            words(img, "ROUND 1", W / 2, 320, 110, (255, 170, 30), edge=(30, 10, 50), thick=12, top=WHITE, slant=0.18)
        elif c <= f < e:
            words(img, "FIGHT!", W / 2, 320, 170 - 24 * smooth(phase(f, c, c + 4)), (255, 50, 60), edge=(30, 10, 50), thick=14, top=(255, 236, 150), slant=0.18)
        landed = [at for at, *_, held in HITS if at <= f and not held]
        run = 0
        for p, q in zip(landed, landed[1:]):
            run = run + 1 if q - p < 20 else 0
        if landed and run and f < landed[-1] + 26 and f < 306:
            pop = 1 + 0.35 * (1 - smooth(phase(f, landed[-1], landed[-1] + 4)))
            words(img, str(run + 1), 120, 260, 120 * pop, (255, 120, 30), edge=(30, 10, 50), thick=10, top=(255, 250, 170), slant=0.18)
            words(img, "HITS", 176, 286, 50, (255, 120, 30), edge=(30, 10, 50), thick=8, top=(255, 250, 170), slant=0.18, anchor="lm")
        if 304 <= f < 319:
            words(img, "K.O.", W / 2, 330, 260 - 50 * smooth(phase(f, 304, 308)), (255, 40, 60), edge=(30, 10, 50), thick=18, top=(255, 240, 180), slant=0.18)
        elif f >= 319:
            words(img, "JUNO WINS", W / 2, 560, 104, (60, 210, 255), edge=(20, 10, 60), thick=12, top=WHITE, slant=0.18)

    def game(self, f):
        """A frame of the round."""
        img = self.stage.copy()
        dark = smooth(phase(f, SUPER[0], SUPER[0] + 5)) * (1 - smooth(phase(f, SUPER[1] - 4, SUPER[1] + 4)))
        if dark:
            img = Image.blend(img, Image.new("RGB", img.size, (8, 6, 44)), 0.78 * dark)
        behind, before = (self.woman, self.man) if f >= 126 else (self.man, self.woman)
        behind(img, f)
        before(img, f)
        light = Image.new("RGB", img.size)
        d = ImageDraw.Draw(light)
        self.sweeps(d, f)
        self.volts(d, f)
        self.blows(d, f)
        if light.getbbox():
            img = shine(img, light, 22)
        at = [(a, x) for a, x, _ in CAMERA], [(a, z) for a, _, z in CAMERA]
        zoom = keyed(at[1], f)
        shake = 10 * (-1) ** f if any(a <= f < a + 4 for a in (145, 188, 236, 302)) else 4 * (-1) ** f if 278 <= f < 302 else 0
        rise = 0.9 * max(height(JUMPS, f), height(FLIGHTS, f))                       # the camera goes up with them
        img = window(img, keyed(at[0], f) + shake, GROUND + 90 - H / zoom + shake * 0.6 - rise, zoom, (W, H))
        if f in (236, 302, 303):
            img = ImageChops.add(img, Image.new("RGB", img.size, (90, 90, 100)))
        self.panel(img, f)
        return img

    def frame(self, f):
        """The screen at frame f of the clip."""
        return shown(reel(L, f, self.title, self.game), L.SCREEN_PX)
