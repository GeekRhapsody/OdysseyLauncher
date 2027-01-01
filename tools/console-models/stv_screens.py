"""What the ST-V's screen shows, frame by frame, for stv_video.py (the video) and stv_print.py (the card's still, frame 0).

A made-up game, tools/made-up-games's Kaleidrop, where jewels fall in pairs and three of a colour in a line shatter: the board's best-known games were puzzles
against a rival like it, Puyo Puyo Sun and Columns '97 among them. Its title with INSERT COIN, CREDIT 1 and PUSH 1P START as the coin and START do their part,
then a round at the board's 320 x 224. The player's four pairs step across with the stick, turn with the two buttons and hurry down as the stick is pulled; the
last sets off a chain of five, worked out by the game's own rules, and its stones bury the rival. The jewels and the wells are drawn here, and behind them a
kaleidoscope turns and swells, as a Saturn's turning background did. No photograph shows the board's own start-up, so there's none. stv_layout.py has the timing.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stv_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from arcade_sprites import reel, scenery, shown, title_card, words  # noqa: E402

W, H = L.DRAWN
GLASS = Glass(L.SCREEN_PX)
WHITE, GOLD, PINK = (255, 255, 255), (255, 222, 70), (255, 90, 170)
WIDE, TALL, CELL = 6, 12, 15                   # a well's columns and rows, and a jewel's size
WELLS = (20, 210)                              # the two wells' left edges
FOOT = 214                                     # and their floor
STONE = 9
# The jewels: ruby, amber, topaz, emerald, sapphire, amethyst, each its colour and its outline about its middle
JEWELS = [((236, 36, 60), [(math.cos(a), math.sin(a)) for a in (k * math.pi / 8 for k in range(16))]), ((255, 138, 24), [(-0.9, -0.9), (0.9, -0.9), (0.9, 0.9), (-0.9, 0.9)]),
          ((255, 222, 40), [(0, -1.0), (1.0, 0.86), (-1.0, 0.86)]), ((34, 200, 84), [(0, -1.02), (1.02, 0), (0, 1.02), (-1.02, 0)]),
          ((40, 126, 250), [(math.cos(a), math.sin(a)) for a in (k * math.pi / 3 for k in range(6))]), ((176, 70, 240), [(math.cos(a) * 1.04, math.sin(a) * 1.04) for a in (math.pi / 8 + k * math.pi / 4 for k in range(8))])]
# The player's well at the start, from its floor up, and his pairs, the lower jewel first; found by trying positions until the fourth pair set off five in a row
FIELD = [[0, 5, 3, 5, 2, 3], [1, 4, 3, 0, 4, 2], [3, 2, 4, 5, 2, -1], [-1, 4, 0, 3, 3, -1]]
PAIRS = [(4, 4), (0, 0), (4, 5), (4, 2)]
NEXT = (1, 3)
# The rival's well, and where its pairs land: when, and each jewel's column and colour
RIVAL = [[2, 0, 4, 1, 5, 3], [5, 1, 3, 0, 2, 4], [0, 4, 2, 5, 3, 1], [3, -1, 1, 4, -1, 0], [-1, -1, 5, -1, -1, 2]]
RIVAL_PAIRS = [(118, (1, 2), (4, 0)), (144, (0, 4), (0, 5)), (170, (4, 1), (5, 3)), (196, (3, 2), (3, 0)), (222, (1, 5), (2, 4)), (248, (4, 4), (4, 2))]
CHAIN, STEP = 208, 16                          # when the chain starts, and how long each of its steps takes
BURIED = (286, 304)                            # the stones come down on the rival


def lines(grid):
    """The jewels that stand in lines of three or more of a colour."""
    hit = set()
    for y in range(TALL):
        for x in range(WIDE):
            for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
                run = [(x + k * dx, y + k * dy) for k in range(3)]
                if 0 <= grid[y][x] < STONE and all(0 <= a < WIDE and 0 <= b < TALL and grid[b][a] == grid[y][x] for a, b in run):
                    hit |= set(run)
    return hit


def settled(grid, gone):
    """The well once the jewels in gone have shattered: what stands, and how far each of those jewels has to fall."""
    out, falls = [[-1] * WIDE for _ in range(TALL)], {}
    for x in range(WIDE):
        left = [(y, grid[y][x]) for y in range(TALL) if grid[y][x] >= 0 and (x, y) not in gone]
        for to, (y, colour) in enumerate(left):
            out[to][x] = colour
            falls[(x, to)] = y - to
    return out, falls


def filled(rows):
    return [list(row) for row in rows] + [[-1] * WIDE for _ in range(TALL - len(rows))]


def dropped(grid, cells):
    """The well with jewels dropped down their columns, and where each came to rest."""
    grid, rest = [list(row) for row in grid], []
    for x, colour in cells:
        y = next(k for k in range(TALL) if grid[k][x] < 0)
        grid[y][x] = colour
        rest.append((x, y))
    return grid, rest


def jewel(k):
    """A jewel's sprite: its dark rim, its facets and its glint, drawn large and brought down to the board's pixels."""
    big = 16
    size = CELL * big
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    colour, outline = JEWELS[k] if k < STONE else ((134, 136, 150), [(-0.86, -0.94), (0.5, -1.0), (0.96, -0.5), (0.9, 0.7), (0.3, 0.98), (-0.7, 0.92), (-1.0, 0.1)])
    low = 0.10 if k == 2 else 0.0

    def ring(share, dx=0.0, dy=0.0):
        r = size / 2 * 0.98 * share
        return [(size / 2 + x * r + dx * size, size / 2 + (y - low) * r + (dy + low * 0.5) * size) for x, y in outline]
    d.polygon(ring(1.0), fill=tuple(round(c * 0.34) for c in colour))
    outer, inner = ring(0.86), ring(0.46, -0.02, -0.03)
    for (a, b), (c, e) in zip(zip(outer, outer[1:] + outer[:1]), zip(inner, inner[1:] + inner[:1])):
        x, y = (a[0] + b[0]) / 2 - size / 2, (a[1] + b[1]) / 2 - size / 2
        n = math.hypot(x, y) or 1.0
        light = -(0.55 * x + 0.84 * y) / n                                     # lit from above and a little from the left
        tone = tuple(round(min(255, c0 + (255 - c0) * 0.62 * light)) if light > 0 else round(c0 * (1 + 0.46 * light)) for c0 in colour)
        d.polygon([a, b, e, c], fill=tone)
    d.polygon(inner, fill=tuple(round(c0 + (255 - c0) * 0.22) for c0 in colour))
    if k < STONE:
        d.ellipse([size * 0.30, size * 0.26, size * 0.46, size * 0.38], fill=(255, 255, 255, 255))
    small = img.resize((CELL, CELL), Image.BOX)
    solid = np.asarray(small).copy()
    solid[..., 3] = np.where(solid[..., 3] > 110, 255, 0)
    return Image.fromarray(solid)


class Screens:
    def __init__(self, made_up):
        self.jewels = {k: jewel(k) for k in list(range(len(JEWELS))) + [STONE]}
        self.art = scenery(os.path.join(made_up, "paintings", "kaleidrop", "keyart.png"), 0.255, (0, 0, 392, 261), 160)
        name = Image.open(os.path.join(made_up, "library", "media", "snes", "logos", "Kaleidrop (Europe).png")).convert("RGBA")
        name = name.crop(name.getbbox())
        self.logo = name.resize((284, round(284 * name.height / name.width)), Image.LANCZOS)
        y, x = np.mgrid[:H, :W]
        self.far, self.turn = np.hypot(x - W / 2, (y - 118) * 1.08), np.arctan2(y - 118, x - W / 2)
        self.play()
        self.rival()

    # ---- The round, worked out by the game's own rules ---------------------------------------------------------------------------

    def play(self):
        """The player's well through the round: what stands in it from each frame on, where each pair lands, and the chain's steps."""
        grid = filled(FIELD)
        self.mine, self.landings = [(L.PLAY[0], grid)], []
        for n, (low, high) in enumerate(PAIRS):
            cells = [[(4, low), (5, high)], [(0, low), (1, high)], [(3, high), (3, low)], [(0, low), (0, high)]][n]
            grid, rest = dropped(grid, cells)
            self.mine.append((L.PAIRS[n]["lands"], grid))
            self.landings.append(rest)
        self.steps = []
        while lines(grid):
            gone = lines(grid)
            after, falls = settled(grid, gone)
            self.steps.append((grid, gone, after, falls))
            grid = after
        self.left = grid

    def rival(self):
        grid = filled(RIVAL)
        self.theirs = [(L.PLAY[0], grid, [])]
        for at, *cells in RIVAL_PAIRS:
            grid, rest = dropped(grid, cells)
            self.theirs.append((at, grid, list(zip(rest, [c for _, c in cells]))))
        columns = [sum(row[x] >= 0 for row in grid) for x in range(WIDE)]
        self.stones = [(x, y) for y in range(TALL) for x in range(WIDE) if y >= columns[x]]

    # ---- The title -------------------------------------------------------------------------------------------------------------

    def title(self, f):
        """The title at frame f: the picture drifting, the name with a glint that runs along it."""
        img = title_card(L, f, self.art, self.logo, 78, "© VELVET COMET", ((255, 70, 170), (255, 236, 250)))
        t = L.title_time(f) % 52
        if t < 22:
            x = 18 + t * 13
            d = ImageDraw.Draw(img)
            for r, colour in ((9 - abs(t - 11) * 0.5, (255, 190, 240)), (6 - abs(t - 11) * 0.3, WHITE)):
                y = 44 + 12 * math.sin(t)
                d.polygon([(x - r, y), (x - 1.5, y - 1.5), (x, y - r), (x + 1.5, y - 1.5), (x + r, y), (x + 1.5, y + 1.5), (x, y + r), (x - 1.5, y + 1.5)], fill=colour)
        return img

    # ---- The round on the screen -----------------------------------------------------------------------------------------------

    def kaleidoscope(self, f):
        """The turning background: one wedge of colours folded twelve ways round, swelling as the chain goes on."""
        swell = keyed([(78, 1.0), (206, 1.0), (288, 1.7), (334, 1.4)], f)
        turn = self.turn + f * 0.016 + 0.5 * smooth(phase(f, 206, 290))
        a = np.abs((turn / (math.pi / 6)) % 2 - 1)
        r = self.far / 46.0 / swell - f * 0.022
        wave = np.sin(r * 2.6 + a * 2.2) + 0.8 * np.sin(a * 5.2 - r * 1.7 + f * 0.03) + 0.5 * np.sin(r * 5.0 + 1.0)
        level = np.round((np.clip(wave / 4.6 + 0.5, 0, 1)) * 7).astype(int)
        shades = np.array([(26, 8, 74), (48, 12, 108), (84, 18, 140), (128, 26, 160), (172, 36, 164), (212, 54, 158), (120, 50, 190), (60, 60, 200)], float)
        return Image.fromarray((shades[level] * 0.86).astype("uint8"))

    def cell(self, img, side, x, y, colour, lit=None):
        """A jewel in a well, its column and its height from the floor (which may be between two rows)."""
        at = (round(WELLS[side] + x * CELL), round(FOOT - (y + 1) * CELL))
        if at[1] < 34 - CELL:
            return
        sprite = self.jewels[colour]
        if lit:
            wash = Image.new("RGBA", sprite.size, lit + (255,))
            wash.putalpha(sprite.getchannel("A"))
            sprite = wash
        cut = max(0, 34 - at[1])                                               # nothing shows over the well's top
        img.paste(sprite.crop((0, cut, CELL, CELL)), (at[0], at[1] + cut), sprite.crop((0, cut, CELL, CELL)))

    def well(self, img, side):
        """An empty well: a dark glass with a gold frame three pixels thick."""
        x0, y0 = WELLS[side], FOOT - TALL * CELL
        d = ImageDraw.Draw(img)
        for grow, colour in ((6, (92, 48, 10)), (5, (255, 226, 110)), (3, (206, 138, 30))):
            d.rectangle([x0 - grow, y0 - grow, x0 + WIDE * CELL - 1 + grow, FOOT - 1 + grow], fill=colour)
        box = (x0, y0, x0 + WIDE * CELL, FOOT)
        d.rectangle([box[0], box[1], box[2] - 1, box[3] - 1], fill=(14, 12, 44))
        for k in range(1, WIDE):
            d.line([x0 + k * CELL, y0, x0 + k * CELL, FOOT - 1], fill=(26, 24, 66))

    def standing(self, img, side, grid, skip=()):
        for y in range(TALL):
            for x in range(WIDE):
                if grid[y][x] >= 0 and (x, y) not in skip:
                    self.cell(img, side, x, y, grid[y][x])

    def player(self, img, f):
        """The player's well at frame f."""
        k = (f - CHAIN) // STEP
        if f >= CHAIN and k < len(self.steps):
            return self.shatter(img, f, *self.steps[k])
        grid = self.left if f >= CHAIN else [g for at, g in self.mine if at <= f][-1]
        self.standing(img, 0, grid)
        for n, pair in enumerate(L.PAIRS):
            if pair["at"] <= f < pair["lands"]:
                self.falling(img, f, pair, PAIRS[n], self.landings[n])

    def falling(self, img, f, pair, colours, rest):
        """A pair on its way down: across with the stick, round with the buttons, then fast."""
        x = 2 + sum(way * smooth(phase(f, at - 1, at + 2)) for at, way in pair["steps"])
        turn = sum(smooth(phase(f, at - 1, at + 3)) for at in pair["turns"]) * (-math.pi / 2 if pair["back"] else math.pi / 2)
        foot = min(y for _, y in rest)
        pivot = rest[0][1] if not pair["back"] else rest[1][1]
        slow = 12.4 - 0.17 * (f - pair["at"])
        t = phase(f, pair["lands"] - L.DROPS, pair["lands"])
        y = slow + (pivot - slow) * t * t
        self.cell(img, 0, x, max(y, foot), colours[0])
        self.cell(img, 0, x + math.sin(turn), max(y + math.cos(turn), foot), colours[1])

    def shatter(self, img, f, grid, gone, after, falls):
        """A step of the chain: the line flashes, bursts, and what stood on it drops."""
        t = (f - CHAIN) % STEP
        if t < 11:
            self.standing(img, 0, grid, gone)
            for x, y in gone:
                if t < 8:
                    self.cell(img, 0, x, y, grid[y][x], WHITE if t % 4 < 2 else None)
                else:
                    self.burst(img, x, y, t - 8, JEWELS[grid[y][x]][0])
            return
        down = phase(t, 10, STEP - 1) ** 2
        for (x, y), fell in falls.items():
            self.cell(img, 0, x, y + fell * (1 - down), after[y][x])
        for x, y in gone:
            self.burst(img, x, y, t - 8, JEWELS[grid[y][x]][0])

    @staticmethod
    def burst(img, x, y, t, colour):
        """A jewel in splinters, t frames after it broke."""
        cx, cy = WELLS[0] + (x + 0.5) * CELL, FOOT - (y + 0.5) * CELL
        d = ImageDraw.Draw(img)
        for k in range(8):
            a = k * math.pi / 4 + x + y
            r = 4 + 4.2 * t
            px, py, s = cx + r * math.cos(a), cy + r * math.sin(a) + 0.5 * t * t, 3.4 - 0.42 * t
            if s > 0.5:
                d.polygon([(px - s, py), (px, py - s * 1.5), (px + s, py), (px, py + s * 1.5)], fill=WHITE if k % 2 else colour)

    def other(self, img, f):
        """The rival's well: its pairs come down of themselves, until the stones bury it."""
        now = [entry for entry in self.theirs if entry[0] <= f][-1]
        self.standing(img, 1, now[1])
        for at, _, cells in self.theirs[1:]:
            if at - 20 <= f < at:
                t = phase(f, at - 20, at)
                lift = 12.4 * (1 - t) ** 1.25
                for (x, y), colour in cells:
                    slide = (2 - x) * (1 - smooth(phase(f, at - 16, at - 8)))
                    self.cell(img, 1, x + slide, y + lift * max(0.0, 1 - y / 14), colour)
        if f >= BURIED[0]:
            for n, (x, y) in enumerate(self.stones):
                wait = (n * 7 % 11) * 0.5 + y * 0.7
                t = phase(f, BURIED[0] + wait, BURIED[0] + wait + 8)
                if t > 0:
                    self.cell(img, 1, x, y + (TALL + 2 - y) * (1 - t * t), STONE)
        if f >= BURIED[1]:                                                     # it's lost: the colour goes out of its well
            box = (WELLS[1], FOOT - TALL * CELL, WELLS[1] + WIDE * CELL, FOOT)
            part = img.crop(box)
            grey = Image.blend(part.convert("L").convert("RGB"), Image.new("RGB", part.size, (30, 20, 70)), 0.45)
            img.paste(Image.blend(part, grey, smooth(phase(f, *[BURIED[1] + k for k in (0, 10)]))), box)

    def middle(self, img, f):
        """Between the wells: the next pair, and the two gems who play, each with its mood."""
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([141, 30, 179, 74], radius=5, fill=(206, 138, 30), outline=(255, 226, 110), width=2)
        d.rounded_rectangle([144, 33, 176, 71], radius=4, fill=(14, 12, 44))
        n = sum(pair["at"] <= f for pair in L.PAIRS)
        low, high = (PAIRS + [NEXT, NEXT])[n]
        for k, colour in enumerate((high, low)):
            sprite = self.jewels[colour]
            img.paste(sprite, (160 - CELL // 2, 37 + k * (CELL + 1)), sprite)
        words(img, "NEXT", 160, 24, 11, GOLD, face="ariblk.ttf")
        chained = f >= CHAIN + 8
        self.gem(d, 137, 118, (236, 36, 60), 2 if f >= BURIED[1] or chained and f % 14 < 9 else 0, -2 * abs(math.sin(f * (0.45 if chained else 0.14))) * (3 if chained else 1))
        self.gem(d, 183, 172, (60, 90, 220), -2 if f >= BURIED[0] else -1 if chained else 0, (1.5 if f % 4 < 2 else -1.5) if chained else -2 * abs(math.sin(f * 0.14 + 1)))

    @staticmethod
    def gem(d, x, y, colour, mood, hop):
        """A player's gem: a cut stone with a face, happy or not (mood -2 to 2)."""
        y += hop
        dark, pale = tuple(round(c * 0.42) for c in colour), tuple(round(c + (255 - c) * 0.5) for c in colour)
        d.polygon([(x - 20, y - 6), (x - 11, y - 18), (x + 11, y - 18), (x + 20, y - 6), (x, y + 21)], fill=dark)
        d.polygon([(x - 17, y - 6), (x - 9, y - 15), (x + 9, y - 15), (x + 17, y - 6), (x, y + 17)], fill=colour)
        d.polygon([(x - 17, y - 6), (x - 9, y - 15), (x - 5, y - 6)], fill=pale)
        d.polygon([(x - 5, y - 6), (x - 9, y - 15), (x + 9, y - 15), (x + 5, y - 6)], fill=tuple(round(c + (255 - c) * 0.3) for c in colour))
        for side in (-1, 1):
            if mood == 2:
                d.line([(x + side * 6 - 3, y), (x + side * 6, y - 4), (x + side * 6 + 3, y)], fill=(20, 8, 30), width=2)
            else:
                d.ellipse([x + side * 6 - 4, y - 6, x + side * 6 + 3, y + 3], fill=WHITE)
                look = 1 if mood >= 0 else -1
                d.ellipse([x + side * 6 - 2 + look, y - 3, x + side * 6 + 1 + look, y + 1], fill=(20, 8, 30))
        if mood > 0:
            d.pieslice([x - 5, y - 1, x + 5, y + 10], 0, 180, fill=(70, 8, 24))
        elif mood == 0:
            d.line([(x - 3, y + 7), (x + 3, y + 7)], fill=(20, 8, 30), width=2)
        else:
            d.ellipse([x - 4, y + 4, x + 4, y + (12 if mood == -2 else 9)], fill=(20, 8, 40))

    def panel(self, img, f):
        """The scores, the stones on their way, and the chain's words."""
        k = min(len(self.steps), max(0, (f - CHAIN - 8) // STEP + 1)) if f >= CHAIN + 8 else 0
        score = 12340 + 30 * sum(pair["lands"] <= f for pair in L.PAIRS) + sum(90 * 4 ** n for n in range(k))
        words(img, "1P", 14, 13, 12, (255, 110, 130), anchor="lm")
        words(img, f"{score:06d}", 110, 13, 13, WHITE, anchor="rm")
        words(img, "COM", W - 110, 13, 12, (120, 170, 255), anchor="lm")
        words(img, "008870", W - 14, 13, 13, WHITE, anchor="rm")
        if k and f < BURIED[0]:                                                # what's coming to the rival
            for n in range(min(6, k + 1)):
                sprite = self.jewels[STONE]
                img.paste(sprite, (WELLS[1] + n * CELL, 24 + (1 if (f + n) % 6 < 3 else 0)), sprite)
        a, b = L.READY
        if a <= f < b:
            grow = 46 - 14 * smooth(phase(f, a, a + 8))
            words(img, "READY?" if f < b - 9 else "DROP!", W // 2, 112, grow if f < b - 9 else 40, PINK, top=WHITE, thick=3)
        if k and f < BURIED[1]:
            since = (f - CHAIN - 8) % STEP if f < CHAIN + 8 + STEP * len(self.steps) else 9
            size = 30 + 4 * k + max(0, 12 - 3 * since)
            words(img, str(k), 62, 78, size, GOLD, top=WHITE, thick=3)
            words(img, "CHAIN!", 65, 78 + size * 0.5 + 8, 20, PINK, top=WHITE, thick=2)
        if f >= BURIED[1] + 2:
            grow = 52 - 16 * smooth(phase(f, BURIED[1] + 2, BURIED[1] + 10))
            words(img, "YOU", 65, 84, grow, GOLD, top=WHITE, thick=3)
            words(img, "WIN!", 65, 120, grow, PINK, top=WHITE, thick=3)
            words(img, "LOSE", WELLS[1] + 45, 104, 28, (130, 150, 230), top=(226, 232, 255), thick=2)

    def game(self, f):
        """A frame of the round."""
        img = self.kaleidoscope(f)
        for side in (0, 1):
            self.well(img, side)
        self.player(img, f)
        self.other(img, f)
        self.middle(img, f)
        self.panel(img, f)
        shake = (2 if f % 2 else -2) * (BURIED[0] + 6 <= f < BURIED[1])
        return img.transform(img.size, Image.AFFINE, (1, 0, 0, 0, 1, shake)) if shake else img

    def frame(self, f):
        """The tube at frame f of the clip."""
        return shown(reel(L, f, self.title, self.game), L.SCREEN_PX)
