"""What the MAME card's screen shows, frame by frame, for mame_video.py (the video) and mame_print.py (the card's still, frame 0).

A made-up game of 1982, tools/made-up-games's Museum Mayhem: a night watchman after the cats who burgle his museum. Its title with INSERT COIN, CREDIT 1 and PUSH
START BUTTON as the coin and START do their part, then one screen of floors, ladders and a lift at 224 x 256, as boards like Donkey Kong's drew. The watchman
goes the way the stick takes him and jumps with the button (mame_layout.WAY and JUMPS): over the balls two old cannons fire along the floors, up the ladders,
after a cat with a sack, and onto the lift. The figures are drawn here, dot by dot (eight_bit.py), and the exhibits brought down from a painting
(paintings.py's mame_museum_guards) to five colours each.
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mame_layout as L  # noqa: E402
from arcade_kit import phase  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from arcade_sprites import reel, sprites  # noqa: E402
from eight_bit import CYAN, RED, WHITE, YELLOW, asked, beam, name, put, say, scores, sprite  # noqa: E402

W, H = L.DRAWN
GLASS = Glass(L.SCREEN_PX)
FLOORS = (232, 192, 152, 112, 72)              # each floor's top
SHAFT = (184, 210)                             # the lift's shaft, cut through every floor but the lowest
LADDERS = [(136, 0), (40, 1), (120, 2), (56, 3)]                              # each ladder's middle, and the floor it stands on
LIFT = (80, 1.5)                               # the cars' spacing and speed, in dots and dots a frame
BALLS = [(200, 0, -2.0, 88), (24, 1, 2.0, 150), (174, 2, -1.6, 196)]         # the cannons' balls: where each starts, its floor, its speed and its frame
CATCH = (272, 132)                             # when the watchman has the cat, and where
STEEL, BLUE, TAN = (150, 158, 172), (52, 108, 255), (255, 190, 150)

GUARD = dict(
    run=["....BBBBB.......", "...BBBBBBBB.....", "...BBBYBBBBBB...", "....FFFKFFF.....", "...WFFFKFFFF....", "...WWFFFFFF.....", "...WWWWWWWR.....", "....WWWWWW......", "..BBBBWWB..YY...",
         ".BBBBBBBBFYYYYY.", ".FBBBYBBBFYYYYY.", ".FFBBBBB...YY...", "...BBBBBB.......", "..BBB..BBB......", ".GGB....BGG.....", ".GG......GGG...."],
    step=["....BBBBB.......", "...BBBBBBBB.....", "...BBBYBBBBBB...", "....FFFKFFF.....", "...WFFFKFFFF....", "...WWFFFFFF.....", "...WWWWWWWR.....", "....WWWWWW......", "...BBBWWB..YY...",
          "..BBBBBBBFYYYYY.", "..FFBYBBBFYYYYY.", "...FBBBB...YY...", "...BBBBB........", "....BBBB........", "....BGGB........", "....GGGGG......."],
    climb=["....BBBBBBBB....", "...BBBBBBBBBB...", "...BBBBBBBBBB...", "....WWWWWWWW....", "....WFFFFFFW..F.", ".....FFFFFF..BF.", "..F.BBBBBBBB.BB.", ".FB.BBBBBBBBBB..", ".BBBBBBBBBBB....",
           "..BBBBBBBBBB....", "....BBBBBBBB....", "....BBBBBBBB....", "....BBB..BBB....", "....BBB..BBB....", "....GGG..BB.....", ".........GGG...."])
CAT = [["..........S...S.", "..........SSSSS.", "..TTT....SSSSSSS", ".TTTTT...KKWKKWK", "TTTTTTT..SSSSSSS", "TTTTTTTT.SSSSRRS", "TTTTTTT..WSSSSS.", ".TTTTT.WWWWWWW..", "..TTT.SKKKKKKS..", "S.....SWWWWWWSS.",
        "S......KKKKKK...", "SS.....WWWWWW...", ".SSSSSSSSSSSS...", "......SSS.SSS...", ".....SSS...SSS..", ".....WW.....WW.."],
       ["..........S...S.", "..........SSSSS.", "..TTT....SSSSSSS", ".TTTTT...KKWKKWK", "TTTTTTT..SSSSSSS", "TTTTTTTT.SSSSRRS", "TTTTTTT..WSSSSS.", ".TTTTT.WWWWWWW..", "S.TTT.SKKKKKKS..", "SS....SWWWWWWSS.",
        ".S.....KKKKKK...", ".SS....WWWWWW...", "..SSSSSSSSSSS...", ".......SSSSS....", ".......SSSS.....", ".......WWWW....."]]
JEWEL = ["..JJJJJ..", ".JWWJJJJ.", "JWWJJJJJJ", ".JJJJJJJ.", "..JJJJJ..", "...JJJ...", "....J...."]
BALL = ["...GGGG...", "..GGGGGG..", ".GWWGGGGG.", "GGWWGGGGGG", "GGGGGGGGDG", "GGGGGGGDDG", ".GGGGGDDG.", "..GGGDGG..", "...GGGG..."]
CANNON = ["..............GG", "..........GGGGGG", "......GGGGGGGGGG", "..GGGGGGGGGGGGGG", ".GGGGGGGGGGGGG..", ".GGGGGGOOOO.....", "..GGGOOYYYYOO...", "....OOYOYYOYOO..", "....OYYYOOYYYO..", "....OOYOYYOYOO..",
          ".....OOYYYYOO...", "......OOOOOO...."]
URN = ["..PPPPPP..", "...PPPP...", "...PPPP...", "..PPPPPP..", ".PYYPPYYP.", "PPPPPPPPPP", "PYPYPPYPYP", ".PPPPPPPP.", "..PPPPPP..", "...PPPP...", "..PPPPPP.."]


def tile(img, x, y):
    """A floor's tile, eight dots square: blue marble with a pale edge along its top."""
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + 7, y + 6], fill=(34, 62, 200))
    d.rectangle([x, y, x + 7, y + 1], fill=(120, 210, 255))
    d.rectangle([x + 1, y + 3, x + 5, y + 4], fill=(90, 130, 255))


def frame_of(img, x, y, wide, high, colour):
    """A painting in a gilt frame, its foot at y."""
    d = ImageDraw.Draw(img)
    d.rectangle([x, y - high, x + wide, y], fill=(255, 196, 40))
    d.rectangle([x + 2, y - high + 2, x + wide - 2, y - 2], fill=(150, 90, 10))
    d.rectangle([x + 3, y - high + 3, x + wide - 3, y - 3], fill=colour)


class Screens:
    """The clip's screens: the museum drawn once, then any frame of the title and the play."""

    def __init__(self, paintings):
        self.guard = {k: sprite(rows, dict(B=BLUE, Y=YELLOW, F=TAN, K=(0, 0, 0), W=WHITE, R=RED, G=(176, 96, 40))) for k, rows in GUARD.items()}
        self.cat = [sprite(rows, dict(S=STEEL, T=(222, 160, 84), K=(70, 74, 90), W=WHITE, R=(255, 120, 160))) for rows in CAT]
        self.jewels = [sprite(JEWEL, dict(J=colour, W=WHITE)) for colour in (CYAN, (255, 80, 200), (70, 240, 90))]
        self.ball = sprite(BALL, dict(G=STEEL, W=WHITE, D=(92, 98, 116)))
        self.cannon = sprite(CANNON, dict(G=(64, 160, 96), O=(196, 110, 30), Y=(250, 190, 60)))
        self.urn = sprite(URN, dict(P=(230, 90, 40), Y=YELLOW))
        sheet = os.path.join(paintings, "mame_museum_guards.png")
        self.bones = sprites(sheet, 46 / 520, 4, 2, 2)[2][0]
        self.mummy = sprites(sheet, 24 / 440, 4, 2, 2)[1][0]
        self.museum = self.drawn()

    def drawn(self):
        """The museum at night: its floors, ladders, shaft and exhibits."""
        img = Image.new("RGB", (W, H), (0, 0, 0))
        d = ImageDraw.Draw(img)
        for x in (SHAFT[0] + 12, SHAFT[0] + 15):
            d.line([x, FLOORS[4] - 20, x, FLOORS[0] - 1], fill=(120, 126, 140), width=1)
        for n, y in enumerate(FLOORS):
            for x in range(8, 216, 8):
                if n == 0 or not SHAFT[0] <= x < SHAFT[1] - 2:
                    tile(img, x, y)
        for x, n in LADDERS:
            foot, top = FLOORS[n], FLOORS[n + 1]
            d.rectangle([x - 6, top, x + 6, top + 6], fill=(0, 0, 0))
            for side in (-6, 5):
                d.rectangle([x + side, top, x + side + 1, foot - 1], fill=(255, 226, 150))
            for y in range(top + 3, foot, 6):
                d.rectangle([x - 5, y, x + 5, y + 1], fill=(222, 166, 84))
        put(img, self.bones, 104, FLOORS[4])
        frame_of(img, 148, FLOORS[4] - 8, 26, 20, (214, 40, 40))
        put(img, self.mummy, 162, FLOORS[3])
        frame_of(img, 66, FLOORS[3] - 9, 30, 18, (30, 150, 90))
        frame_of(img, 64, FLOORS[2] - 9, 22, 22, (40, 90, 220))
        put(img, self.urn, 98, FLOORS[1])
        put(img, self.urn, 62, FLOORS[0])
        put(img, self.cannon, 206, FLOORS[0], True)
        put(img, self.cannon, 18, FLOORS[1])
        return img

    def watchman(self, f):
        """Where he is at frame f and how he looks: (x, feet's y, his sprite, whether he faces left)."""
        x, y, pose, left = L.WAY[0][1], L.WAY[0][2], "step", False
        for (f0, x0, y0), (f1, x1, y1) in zip(L.WAY, L.WAY[1:]):
            if f < f0:
                break
            t = phase(f, f0, f1)
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            left = x1 < x0 if x1 != x0 else left
            going = f < f1
            if y1 != y0 and f1 not in L.RIDES:
                pose, left = "climb", going and (f // 5) % 2 == 0
            elif x1 != x0 and going:
                pose = "run" if (f // 4) % 2 else "step"
            else:
                pose = "step"
        for at, lasts in L.JUMPS:
            if at <= f < at + lasts:
                t = (f - at) / lasts
                y -= 19.0 * 4 * t * (1 - t)
                pose = "run"
        return x, y, self.guard[pose], left

    def cars(self, screen, f):
        """The lift's cars, one after another up the shaft."""
        d = ImageDraw.Draw(screen)
        gap, speed = LIFT
        boarded, _, level = next(leg for leg in L.WAY if leg[0] == L.RIDES[0] - 30)
        for k in range(-3, 4):
            y = round(level - speed * (f - boarded) + gap * k)
            if FLOORS[4] - 12 < y < FLOORS[0] - 2:
                d.rectangle([SHAFT[0] + 2, y, SHAFT[1] - 4, y + 5], fill=(255, 120, 40))
                d.rectangle([SHAFT[0] + 2, y, SHAFT[1] - 4, y + 1], fill=(255, 220, 90))

    def thief(self, screen, f):
        """The cat on the third floor: it runs in with its sack, sees the watchman, turns and is caught; then it sits with stars about its head."""
        caught, at = CATCH
        y = FLOORS[2]
        if f < caught:
            turns = 240
            x = 172 - 1.5 * (f - 205) if f < turns else 119.5 + (at + 10 - 119.5) * phase(f, turns, caught)
            if f >= 205:
                put(screen, self.cat[f // 4 % 2], x, y, f < turns)
            return
        put(screen, self.cat[1], at + 14, y, True)
        for n in range(3):
            a = f / 4 + n * 2.1
            sx, sy = round(at + 12 + 9 * math.cos(a)), round(y - 19 + 3 * math.sin(a))
            screen.paste(YELLOW, (sx, sy, sx + 2, sy + 2))
        if f < caught + 30:
            say(screen, "800", at + 10, y - 34 - (f - caught) // 6, CYAN, 1, True)

    def play(self, f):
        screen = self.museum.copy()
        self.cars(screen, f)
        d = ImageDraw.Draw(screen)
        x, y, pose, left = self.watchman(f)
        score, bag = 2100, [(88, 0, 0), (76, 1, 1), (100, 2, 2)]
        for jx, n, colour in bag:                                             # the jewels the cats have dropped
            took = next((k for k in range(L.PLAY[0], f + 1, 2) if abs(self.watchman(k)[0] - jx) < 5 and abs(self.watchman(k)[1] - FLOORS[n]) < 8), None)
            if took is None:
                put(screen, self.jewels[colour], jx, FLOORS[n] - 1 - (f // 8) % 2)
            else:
                score += 100
                if f < took + 20:
                    say(screen, "100", jx, FLOORS[n] - 30 - (f - took) // 5, WHITE, 1, True)
        for bx, n, speed, start in BALLS:
            at = bx + speed * (f - start)
            if f >= start and 10 < at < (176 if n else 206):
                spin = self.ball if (f // 3) % 2 else self.ball.transpose(Image.Transpose.ROTATE_90)
                put(screen, spin, at, FLOORS[n])
        for jump, lasts in L.JUMPS[:3]:
            score += 200 * (f >= jump + lasts)
        score += 800 * (f >= CATCH[0])
        t = (f * 1.2) % 232                                                     # another cat, off along the fourth floor with its loot
        put(screen, self.cat[f // 4 % 2], 16 + (t if t < 116 else 232 - t), FLOORS[3], t >= 116)
        self.thief(screen, f)
        if left is False and pose in (self.guard["run"], self.guard["step"]) and f % 4:
            d.polygon([(x + 8, y - 7), (x + 22, y - 12), (x + 22, y - 2)], fill=(255, 240, 130))
        put(screen, pose, x, y, left)
        scores(screen, score, 50000)
        say(screen, "BONUS", 176, 1, CYAN)
        say(screen, f"{max(0, 4000 - (f - L.PLAY[0]) // 10 * 50):>4}", 180, 10, CYAN)
        if f < 96:
            say(screen, "READY!", W / 2, 124, YELLOW, 1, True)
        for n in range(2):
            put(screen, self.guard["step"], 18 + 18 * n, 255)
        say(screen, "NIGHT 2", 152, 246, YELLOW)
        return screen

    def title(self, f):
        screen = Image.new("RGB", (W, H), (0, 0, 0))
        t = L.title_time(f)
        scores(screen, 0, 50000)
        ruby = [(255, 120, 96), (255, 70, 56), (255, 44, 36), (255, 36, 30), (236, 28, 26), (210, 20, 24), (186, 14, 22)]
        for text, y in (("MUSEUM", 24), ("MAYHEM", 73)):
            name(screen, text, y, ruby, (255, 214, 50), (255, 214, 50), 2)
        put(screen, self.bones, 62, 154)
        put(screen, self.mummy, 162, 154)
        for x in range(8, 216, 8):
            tile(screen, x, 154)
        for x in range(8, 216, 8):
            tile(screen, x, 187)
        run = (t * 2.0) % 320 - 40                                             # the chase runs along the lower floor
        put(screen, self.cat[t // 4 % 2], run + 34, 187)
        put(screen, self.guard["run" if (t // 4) % 2 else "step"], run, 187)
        asked(screen, f, L, 206, WHITE)
        say(screen, "(C) 1982 ARCWAVE", W / 2, 228, CYAN, 1, True)
        return screen

    def frame(self, f):
        """The video's frame f: the board's picture, each of its dots two by two."""
        return beam(reel(L, f, self.title, self.play), L.SCREEN_PX)
