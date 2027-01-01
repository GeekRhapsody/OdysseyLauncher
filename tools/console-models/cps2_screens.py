"""What the CPS-2's screen shows, frame by frame, for cps2_video.py (the video) and cps2_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Concrete Knuckles, a side-scrolling brawler, as Alien vs. Predator and the Dungeons & Dragons games were on this
board: its title with INSERT COIN, CREDIT 1 and PRESS START as the coin and START do their part, then a stretch of its street at the board's 384 x
224, with bigger sprites than the CPS-1 card's, more of them, and the street going by. The player's brawler, Cass, answers the stick and the buttons:
she walks in, punches and kicks three of the gang down, leaps at the last, steps back from their boss's fists and puts him down in a wheel of fire.
paintings.py had her poses, theirs and the street painted. No photograph shows the board's own start-up, so there's none. cps2_layout.py has the timing.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps2_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from arcade_sprites import put, rain, scenery, shadow, shown, spark, sprites, words  # noqa: E402
from big_blue_print import logo  # noqa: E402

W, H = L.DRAWN
GLASS = Glass(L.SCREEN_PX)
FLOOR = 203                                    # where the brawlers stand, on the wet road
WHITE, GOLD, EMBER = (255, 255, 255), (255, 224, 40), (255, 130, 20)
STAND, WALK, PASS, STRIDE, PUNCH, HOOK, KICK, FLYING, RISE = range(9)                         # Cass's poses, in the sheet's order
SWING, CLUB, FACE, BELLY, FLUNG, LYING = range(3, 9)                                          # the gang's, whose first three are as hers
RAISED, SLAM = 3, 4                                                                           # their boss's two of his own
# What each does from a frame on (-2 walking), and where they are along the street
CASS = [(78, STAND), (86, -2), (117, STAND), (120, PUNCH), (126, STAND), (128, PUNCH), (134, STAND), (136, HOOK), (143, -2), (151, STAND), (152, KICK), (161, -2), (172, PASS), (174, RISE), (180, FLYING),
        (193, STAND), (218, -2), (231, STAND), (236, -2), (243, STAND), (244, PUNCH), (249, STAND), (251, PUNCH), (256, STAND), (258, HOOK), (264, PASS), (266, RISE), (288, STAND), (304, -2)]
CASS_X = [(78, 72), (86, 72), (116, 196), (136, 200), (142, 206), (150, 232), (162, 240), (172, 276), (193, 372), (217, 374), (230, 326), (235, 326), (243, 372), (258, 378), (266, 386), (288, 412), (303, 412), (334, 506)]
LEAP, SPIN = (173, 193), (266, 288)            # her two leaps: the flying kick, and the last blow
GANG = [                                       # each of the gang: what they do, where, and the blows they take
    ([(78, -2), (114, STAND), (121, FACE), (126, STAND), (129, BELLY), (135, BELLY), (138, FLUNG), (157, LYING)], [(78, 400), (114, 258), (121, 260), (129, 266), (137, 270), (157, 344), (170, 346)], (78, 184)),
    ([(112, -2), (146, CLUB), (154, FACE), (157, FLUNG), (176, LYING)], [(112, 470), (146, 300), (154, 300), (176, 376), (190, 378)], (112, 202)),
    ([(150, -2), (176, SWING), (185, FLUNG), (206, LYING)], [(150, 560), (176, 408), (184, 404), (206, 486), (220, 488)], (150, 228))]
BOSS = [(200, -2), (219, RAISED), (229, SLAM), (240, 0), (245, FACE), (250, 0), (252, BELLY), (259, FACE), (265, BELLY), (269, FLUNG), (298, LYING)]
BOSS_X = [(200, 640), (219, 432), (229, 404), (244, 430), (252, 434), (259, 438), (268, 440), (298, 552), (334, 554)]
CAMERA = [(78, 0), (96, 0), (116, 52), (140, 70), (160, 100), (193, 206), (230, 214), (266, 226), (290, 250), (304, 262), (334, 344)]
BLOWS = [(121, 252, 128, 0), (129, 250, 142, 0), (138, 256, 122, 1), (154, 292, 126, 1), (185, 398, 118, 1), (245, 412, 120, 0), (252, 410, 146, 0), (259, 416, 118, 1), (268, 424, 128, 2)]
SLAMMED = 229                                  # the boss's fists on the road


class Screens:
    def __init__(self, made_up, paintings):
        def path(name):
            return os.path.join(paintings, f"cps2_conk_{name}.png")
        self.cass, self.thug, self.boss = sprites(path("cass"), 0.315, 16), sprites(path("thug"), 0.30, 16), sprites(path("brute"), 0.35, 16)
        box = (0, 64, 461, 288)
        self.street = Image.new("RGB", (922, H))
        self.street.paste(scenery(path("street1"), 0.30, box, 128), (0, 0))
        self.street.paste(scenery(path("street2"), 0.30, box, 128), (461, 0))
        d = ImageDraw.Draw(self.street)                                       # a drainpipe where the two stretches meet
        for x, colour in ((455, (16, 14, 30)), (457, (70, 74, 110)), (460, (112, 118, 158)), (463, (52, 54, 86)), (466, (16, 14, 30))):
            d.rectangle([x, 0, x + 2, 158], fill=colour)
        art = Image.open(os.path.join(made_up, "paintings", "concrete-knuckles", "keyart.png")).convert("RGB")
        self.art = art.resize((432, 288), Image.LANCZOS).quantize(96, Image.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE).convert("RGB")
        name = logo(made_up, "conknuck")
        self.logo = name.resize((258, round(258 * name.height / name.width)), Image.LANCZOS)
        body, middle, _ = self.cass[STAND]
        self.face = body.crop((round(middle) - 11, 1, round(middle) + 15, 27))

    def title(self, f):
        """The title: the three of them charging, the picture drifting slowly all the while it's up, round the loop."""
        t = phase(L.title_time(f), 0, L.PLAY[0] + L.LENGTH - L.TITLE[0])
        x, y = round(6 + 36 * t), round(40 - 8 * t)
        shade = np.ones((H, 1, 1))
        shade[110:, 0, 0] = np.linspace(1.0, 0.22, H - 110)
        img = Image.fromarray((np.asarray(self.art.crop((x, y, x + W, y + H)), float) * shade).astype("uint8"))
        at = ((W - self.logo.width) // 2, 84)
        dark = Image.new("RGBA", self.logo.size, (10, 2, 8, 0))
        dark.putalpha(self.logo.getchannel("A").point(lambda a: min(255, a * 2)))
        img.paste(dark, at, dark)
        img.paste(self.logo, at, self.logo)
        credit = L.CREDIT <= f < L.TITLE[0]
        since = f - L.CREDIT if credit else L.title_time(f) - L.LENGTH + L.TITLE[0]             # lit at frame 0, the card at rest
        if L.START <= f < L.TITLE[0] or since % 16 < 11:
            words(img, "PUSH 1P START" if credit else "INSERT COIN", W // 2, 199, 19, (60, 190, 255), top=(240, 255, 255), thick=2)
        words(img, "© ZEPHYRIX", 10, 215, 10, WHITE, anchor="lm", face="arialbd.ttf")
        words(img, "CREDIT 1" if credit else "CREDIT 0", W - 10, 215, 10, WHITE, anchor="rm", face="arialbd.ttf")
        return img

    def doing(self, script, f):
        """A brawler's pose at frame f, walking by turns."""
        start, now = [(at, p) for at, p in script if at <= f][-1]
        return ((WALK, PASS) if script is not CASS else (WALK, PASS, STRIDE, PASS))[((f - start) // 4) % (4 if script is CASS else 2)] if now == -2 else now

    def panel(self, img, f):
        """The player's corner: her face, name, bar and score; the second player's, waiting for a coin; and the bar of whoever she last hit."""
        d = ImageDraw.Draw(img)
        d.rectangle([9, 7, 38, 36], fill=WHITE)
        d.rectangle([11, 9, 36, 34], fill=(30, 50, 150))
        img.paste(self.face, (11, 9), self.face)
        words(img, "CASS", 44, 12, 13, (255, 190, 30), anchor="lm", top=(255, 255, 190))
        score = 31200 + 400 * sum(f >= at for at, *_ in BLOWS) + 4000 * (f >= 268)
        words(img, f"{score}", 160, 12, 11, WHITE, anchor="rm", face="arialbd.ttf")
        self.bar(d, 44, 20, 116, 0.86, (255, 214, 20))
        words(img, "x 2", 44, 37, 11, WHITE, anchor="lm", face="arialbd.ttf")
        if f % 32 < 22:
            words(img, "2P  INSERT COIN", W - 12, 13, 11, (120, 220, 255), anchor="rm", face="arialbd.ttf")
        foe, left = None, 0.0
        for (at, *_), level in zip(BLOWS, (0.7, 0.4, 0.0, 0.0, 0.0, 0.78, 0.6, 0.38, 0.0)):
            if at <= f < at + 34:
                foe, left = ("BIG ROLLO" if at >= 240 else "SPIKE"), level
        if foe:
            words(img, foe, 224, 30, 11, (255, 110, 60), anchor="lm", top=(255, 230, 160))
            self.bar(d, 224, 38, 146, left, (255, 90, 30))

    def bar(self, d, x, y, wide, level, colour):
        d.rectangle([x - 2, y - 2, x + wide + 2, y + 9], fill=WHITE)
        d.rectangle([x, y, x + wide, y + 7], fill=(70, 10, 30))
        if level > 0.01:
            d.rectangle([x, y, x + wide * level, y + 7], fill=colour)

    def fire(self, img, x, y, f):
        """The wheel of fire round her last blow."""
        d = ImageDraw.Draw(img)
        grow = smooth(phase(f, SPIN[0], SPIN[0] + 6)) * (1 - 0.8 * smooth(phase(f, SPIN[1] - 8, SPIN[1])))
        for r, colour, wide in ((52, (190, 26, 10), 15), (47, (255, 110, 10), 11), (42, (255, 214, 50), 6)):
            for arm in range(3):
                ring = []
                for k in range(12):
                    a = -f * 0.62 + arm * 2.094 - k * 0.15
                    out = r * grow * (1 + 0.10 * math.sin(k * 2.3 + f))
                    ring.append((x + out * math.cos(a), y + out * 1.05 * math.sin(a), wide * grow * (1 - k / 12)))
                outer = [(px + w * math.cos(-f * 0.62 + arm * 2.094 - k * 0.15), py + w * math.sin(-f * 0.62 + arm * 2.094 - k * 0.15)) for k, (px, py, w) in enumerate(ring)]
                d.polygon(outer + [(px, py) for px, py, _ in reversed(ring)], fill=colour)

    def game(self, f):
        """A frame of the stage."""
        cx = keyed(CASS_X, f)
        up = 50 * math.sin(math.pi * phase(f, *LEAP)) if LEAP[0] <= f < LEAP[1] else 62 * math.sin(math.pi * phase(f, *SPIN)) if SPIN[0] <= f < SPIN[1] else 0.0
        jolt = (3 if f % 2 else -3) if SLAMMED <= f < SLAMMED + 7 or 268 <= f < 276 else 0
        camera = round(keyed(CAMERA, f))
        img = self.street.crop((camera, 0, camera + W, H))
        if jolt:
            img = img.transform(img.size, Image.AFFINE, (1, 0, 0, 0, 1, jolt))
        self.gang(img, f, camera)
        shadow(img, cx - camera, FLOOR - 1, 27 - up * 0.1)
        if SPIN[0] <= f < SPIN[1]:
            self.fire(img, cx - camera + 4, FLOOR - up - 52, f)
        put(img, self.cass[self.doing(CASS, f)], cx - camera, FLOOR - up)
        self.bursts(img, f, camera)
        img = rain(img, f, 8, 30, (170, 160, 240), 0.36)
        self.panel(img, f)
        self.calls(img, f)
        return img

    def gang(self, img, f, camera):
        """The gang and their boss, whoever of them is there, in front of and behind her."""
        cast = []
        for n, (script, where, (born, gone)) in enumerate(GANG):
            if born <= f < gone and not (f > gone - 16 and f % 4 < 2):                    # the fallen flicker, then go
                cast.append((self.thug, script, keyed(where, f), (-7, 5, -3)[n], 34))
        if BOSS[0][0] <= f < 324 and not (f > 308 and f % 4 < 2):
            cast.append((self.boss, BOSS, keyed(BOSS_X, f), -2, 44))
        struck = [at for at, *_ in BLOWS if at == f]
        for sheet, script, x, lane, half in cast:
            pose = self.doing(script, f)
            begun = [at for at, p in script if at <= f][-1]
            high = (34 if sheet is self.boss else 30) * math.sin(math.pi * phase(f, begun, begun + (29 if sheet is self.boss else 20))) if pose == FLUNG else 0.0
            shadow(img, x - camera, FLOOR + lane - 1, half - high * 0.2)
            put(img, sheet[pose], x - camera, FLOOR + lane - high, tint=WHITE if struck and pose in (FACE, BELLY, FLUNG) and begun >= struck[0] - 1 else None, share=0.6)

    def bursts(self, img, f, camera):
        """The burst of every blow, and the road breaking up under the boss's fists."""
        for n, (at, x, y, big) in enumerate(BLOWS):
            if at <= f < at + 9:
                spark(img, x - camera, y, f - at, (22, 31, 52)[big], ((210, 40, 10), EMBER, GOLD, WHITE) if big else (EMBER, GOLD, WHITE), n + 11, 10)
        if SLAMMED <= f < SLAMMED + 14:
            t = f - SLAMMED
            d = ImageDraw.Draw(img)
            for k in range(9):
                side = k - 4
                x, y = keyed(BOSS_X, SLAMMED) - 44 - camera + side * (5 + t * 2.4), FLOOR - 4 - max(0.0, (5 - abs(side)) * t * 1.5 - t * t * 0.42)
                r = max(1.0, 8 - t * 0.5)
                d.ellipse([x - r * 1.3, y - r, x + r * 1.3, y + r], fill=((120, 116, 150), (176, 172, 200))[k % 2])

    def calls(self, img, f):
        """The words over the stage."""
        if f < 112:
            words(img, "STAGE 2", W // 2, 78, 26, (255, 120, 20), top=(255, 250, 160), thick=2)
            words(img, "CANNERY ROW", W // 2, 100, 15, (90, 200, 255), top=WHITE, thick=2)
        chain = sum(at <= f for at, *_ in BLOWS[:5]) if f < 200 else sum(at <= f for at, *_ in BLOWS[5:])
        last = max([at for at, *_ in BLOWS if at <= f] or [0])
        if chain > 1 and f < last + 26:
            words(img, str(chain), 26, 76, 32, (255, 90, 20), top=(255, 244, 120), thick=2)
            words(img, "CHAIN", 46, 82, 14, (255, 90, 20), anchor="lm", top=(255, 244, 120), thick=2)
        if f >= 300 and f % 14 < 9:
            words(img, "GO", W - 66, 92, 30, (40, 210, 60), top=(230, 255, 160), thick=2)
            x = W - 40
            d = ImageDraw.Draw(img)
            for grow, colour in ((2, (12, 8, 20)), (0, (120, 240, 90))):
                d.polygon([(x - grow, 87 - grow), (x + 12, 87 - grow), (x + 12, 80 - grow * 2), (x + 26 + grow * 2, 92), (x + 12, 104 + grow * 2), (x + 12, 97 + grow), (x - grow, 97 + grow)], fill=colour)

    def drawn(self, f):
        """The board's own picture at frame f of the clip."""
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

    def frame(self, f):
        """The tube at frame f of the clip."""
        return shown(self.drawn(f), L.SCREEN_PX)
