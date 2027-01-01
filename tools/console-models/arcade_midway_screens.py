"""What the Arcade card's screen shows, frame by frame, for arcade_midway_video.py (the video) and arcade_midway_print.py (the card's still, frame 0).

A made-up game of 1981, tools/made-up-games's Hive Hustle: a bee gathers the nectar in a maze of six-sided cells with three wasps after her. Its title with INSERT
COIN, CREDIT 1 and PUSH START BUTTON as the coin and START do their part, then the maze at 224 x 288, as boards like Pac-Man's drew. The bee takes the turns the
stick takes (arcade_midway_layout.ROUTE), and each wasp picks its way towards her by the game's own rule; the lump of wax she picks up seals the next of them
into the cell it follows her through. All of it is drawn here, dot by dot (eight_bit.py).
"""

import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcade_midway_layout as L  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from arcade_sprites import reel  # noqa: E402
from eight_bit import CYAN, WHITE, YELLOW, asked, beam, name, put, say, scores, sprite  # noqa: E402

W, H = L.DRAWN
GLASS = Glass(L.SCREEN_PX)
WIDE, TALL, SIDE, TOP = 26, 22.5, 15.0, 31     # a cell's width, the rows' spacing, a cell's edge and the first row's top
ROWS, COLUMNS = 10, 8                          # every other row has one cell fewer, half a cell in
AMBER, HONEY, DEEP = (255, 150, 20), (255, 196, 40), (214, 84, 8)
NECTAR, PINK, SKY = (255, 236, 150), (255, 120, 190), (60, 150, 255)
WAX, NEST = (5, 6), (4, 3)                     # the lump of wax's cell, and the cell the wasps come from
WASPS = [(SKY, 0, 13, 84), ((255, 48, 40), 3, 14, 96), (PINK, -5, 15, 108)]        # each one's colour, how far ahead of her it aims, its frames a cell and when it sets off

BEE = [["....WW..........", "...WWWW.WW......", "...WWWWWWWW.....", "....WWWWWWW..A..", ".....WWWWW..A...", "....YKYYKYYYY...", "..YYKKYKKYYYYY..", ".AYYKKYKKYYEYYY.",
        "AAYYKKYKKYYEYYY.", ".AYYKKYKKYYYYYY.", "..YYKKYKKYYRRY..", "....YKYYKYYYY...", ".....A..A..A....", "....A..A..A....."],
       ["................", "................", "..WWW...WWW..A..", "..WWWWWWWWW.A...", "....WWWWWW......", "....YKYYKYYYY...", "..YYKKYKKYYYYY..", ".AYYKKYKKYYEYYY.",
        "AAYYKKYKKYYEYYY.", ".AYYKKYKKYYYYYY.", "..YYKKYKKYYRRY..", "....YKYYKYYYY...", ".....A..A..A....", "......A..A..A..."]]
WASP = [["....CCC.........", "..CCCCCC........", "..CCCCCCCC...B..", "....CCCCCC..B...", "......CCC.BBBB..", "....BB.BBBBBBBB.", "..YYBBBBBBBWWBB.", ".BBYYBBBBBBWKBB.",
         ".BBBYBBYB.BBBBB.", "YYBBBBYYB..BRRR.", "..YYBBBB.B..RR..", "W...BB..B..B....", ".......B..B....."],
        ["................", "................", ".CCCC...CCC..B..", ".CCCCCCCCCC.B...", "...CCCCCC.BBBB..", "....BB.BBBBBBBB.", "..YYBBBBBBBWWBB.", ".BBYYBBBBBBWKBB.",
         ".BBBYBBYB.BBBBB.", "YYBBBBYYB..BRRR.", "..YYBBBB.B..RR..", "W...BB...B..B...", "........B..B...."]]
FLOWER = ["..PP.PP..", "..PPPPP..", "PPPYYYPPP", "PPPYYYPPP", "..PPPPP..", "..PP.PP..", "....G....", ".GG.G.GG.", "..GGGGG..", "....G...."]


# ---- The honeycomb -------------------------------------------------------------------------------------------------------

CELLS = [(c, r) for r in range(ROWS) for c in range(COLUMNS - r % 2)]


def middle(cell):
    """A cell's middle on the screen."""
    c, r = cell
    return W / 2 + (c - (COLUMNS - 1) / 2 + (r % 2) / 2) * WIDE, TOP + SIDE + r * TALL


def beside(cell, way):
    """The cell a move away."""
    (c, r), (dx, dy) = cell, L.COMPASS[way]
    if not dy:
        return c + round(dx), r
    return c + (1 if dx > 0 else 0) - (1 if r % 2 == 0 else 0), r + round(dy)


def mirrored(cell):
    return COLUMNS - 1 - cell[1] % 2 - cell[0], cell[1]


def passages(seed=11):
    """The ways open between the cells, the right half the left's mirror: enough to reach every cell, and then no dead ends."""
    def drawn():
        nonlocal seed
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        return seed / 2 ** 31
    pairs = []
    for cell in CELLS:
        for way in "EAB":
            other = beside(cell, way)
            twin = tuple(sorted((mirrored(cell), mirrored(other))))
            if other in CELLS and (twin, tuple(sorted((cell, other)))) not in pairs:
                pairs.append((tuple(sorted((cell, other))), twin))
    pairs = [pair for _, pair in sorted((drawn(), pair) for pair in pairs)]
    group, ways = {cell: cell for cell in CELLS}, set()

    def root(cell):
        while group[cell] != cell:
            cell = group[cell]
        return cell
    for pair in pairs:
        if any(root(a) != root(b) for a, b in pair):
            for a, b in pair:
                group[root(a)] = root(b)
            ways |= set(pair)
    for pair in pairs:
        if any(sum(cell in way for way in ways) < 2 for cell in (*pair[0], *pair[1])):
            ways |= set(pair)
    return ways


WAYS = passages()


def open_ways(cell):
    return [way for way in L.COMPASS if tuple(sorted((cell, beside(cell, way)))) in WAYS]


def moves_apart():
    """How many moves lie between any two cells."""
    near = {cell: [beside(cell, way) for way in open_ways(cell)] for cell in CELLS}
    out = {}
    for start in CELLS:
        out[start, start] = 0
        line = [start]
        for cell in line:
            for other in near[cell]:
                if (start, other) not in out:
                    out[start, other] = out[start, cell] + 1
                    line.append(other)
    return out


APART = moves_apart()


# ---- The chase -------------------------------------------------------------------------------------------------------------

def flight(route, first):
    """The cells the bee flies through, from her first."""
    cells = [first]
    for way in route:
        cells.append(beside(cells[-1], way))
    return cells


def along(cells, f, start, step):
    """Where a flier is at frame f, and its heading across: cells it takes step frames each, from start on."""
    t = max(0.0, min((f - start) / step, len(cells) - 1.001))
    k = int(t)
    (x0, y0), (x1, y1) = middle(cells[k]), middle(cells[k + 1])
    return x0 + (x1 - x0) * (t - k), y0 + (y1 - y0) * (t - k), x1 - x0, k


def chase(bee, ahead, step, start):
    """The cells a wasp flies through: at each it takes the way, never straight back, that leaves the fewest moves to the cell it aims for."""
    cells, came = [NEST], None
    for k in range((L.LENGTH - start) // step + 2):
        at = min(len(bee) - 1, max(0, (start + k * step - L.GO) // L.STEP + ahead))
        ways = [way for way in open_ways(cells[-1]) if beside(cells[-1], way) != came] or open_ways(cells[-1])
        came = cells[-1]
        cells.append(min((beside(cells[-1], way) for way in ways), key=lambda cell: APART[cell, bee[at]]))
    return cells


def trap(bee, wasps):
    """The first wasp that flies into one of the last cells the bee has left since she took the wax: (which, its move, the cell, the frame it's sealed)."""
    if WAX not in bee:
        return None
    armed = bee.index(WAX)
    best = None
    for n, (cells, (_, _, step, start)) in enumerate(zip(wasps, WASPS)):
        for k, cell in enumerate(cells):
            f = start + k * step
            now = (f - L.GO) // L.STEP
            if now > armed + 1 and cell in bee[max(armed, now - 4):now] and (best is None or f < best[3]):
                best = (n, k, cell, f)
                break
    return best


class Screens:
    """The clip's screens: the title and the chase, worked out once, then any frame of them."""

    FIRST = (3, 9)                             # the cell the bee sets off from

    def __init__(self):
        inks = dict(W=WHITE, Y=YELLOW, K=(40, 20, 0), A=AMBER, E=(0, 0, 0), R=(255, 60, 40), C=(196, 236, 255))
        self.bee = [sprite(rows, inks) for rows in BEE]
        self.wasps = [[sprite(rows, dict(inks, B=colour)) for rows in WASP] for colour, *_ in WASPS]
        self.flowers = [sprite(FLOWER, dict(P=petal, Y=YELLOW, G=(40, 200, 70))) for petal in (PINK, WHITE)]
        self.path = flight(L.ROUTE, self.FIRST)
        self.swarm = [chase(self.path, ahead, step, start) for _, ahead, step, start in WASPS]
        self.trap = trap(self.path, self.swarm)
        self.comb = self.maze()

    def cell(self, d, cell, colour, size=1.0):
        x, y = middle(cell)
        d.polygon([(x + size * dx, y + size * dy) for dx, dy in self.corners()], fill=colour)

    @staticmethod
    def corners():
        return [(0, -SIDE), (WIDE / 2, -SIDE / 2), (WIDE / 2, SIDE / 2), (0, SIDE), (-WIDE / 2, SIDE / 2), (-WIDE / 2, -SIDE / 2)]

    def maze(self):
        """The honeycomb's walls, four dots thick, as thinner ones break up in the grid, the outermost darker."""
        img = Image.new("RGB", (W, H), (0, 0, 0))
        d = ImageDraw.Draw(img)
        corners = self.corners()
        edges = dict(D=(0, 1), E=(1, 2), B=(2, 3), A=(3, 4), W=(4, 5), C=(5, 0))
        for outer in (True, False):
            for cell in CELLS:
                x, y = middle(cell)
                for way, (a, b) in edges.items():
                    other = beside(cell, way)
                    if (other not in CELLS) == outer and tuple(sorted((cell, other))) not in WAYS:
                        d.line([(round(x + corners[k][0]), round(y + corners[k][1])) for k in (a, b)], fill=DEEP if outer else AMBER, width=4)
        return img

    def nectar(self, screen, d, k, t):
        """The drops still there once the bee has flown k cells and a share t of the next; how many are gone."""
        gone = set(self.path[:k + 1])
        ways = {tuple(sorted(pair)) for pair in zip(self.path[:k + 1], self.path[1:k + 1 + (t > 0.5)])}
        for cell in CELLS:
            if cell not in gone and cell != WAX and cell != NEST:
                x, y = (round(a) for a in middle(cell))
                d.rectangle([x - 2, y - 2, x + 1, y + 1], fill=NECTAR)
        for a, b in WAYS:
            if (a, b) not in ways:
                x, y = (round((p + q) / 2) for p, q in zip(middle(a), middle(b)))
                d.rectangle([x - 1, y - 1, x, y], fill=AMBER)
        return len(gone) + len(ways)

    def play(self, f):
        screen = self.comb.copy()
        d = ImageDraw.Draw(screen)
        x, y, way, k = along(self.path, f, L.GO, L.STEP)
        t = max(0.0, (f - L.GO) / L.STEP - k)
        eaten = self.nectar(screen, d, k, t) - 1
        waxed = WAX in self.path[:k + 1]
        if not waxed and (f // 6) % 2 == 0:
            self.cell(d, WAX, HONEY, 0.5)
        score = 1280 + 10 * eaten + 50 * waxed
        caught = self.trap and f >= self.trap[3]
        if caught:
            self.cell(d, self.trap[2], AMBER, 0.94)
            self.cell(d, self.trap[2], HONEY, 0.66)
            score += 400
        for n, (cells, (_, _, step, start)) in enumerate(zip(self.swarm, WASPS)):
            wx, wy, turn, _ = along(cells, min(f, self.trap[3]) if caught and n == self.trap[0] else f, start, step)
            put(screen, self.wasps[n][f // 2 % 2], wx, wy + 7, turn < 0)
        facing = [L.COMPASS[c][0] < 0 for c in L.ROUTE[:k + 1]]
        put(screen, self.bee[f // 2 % 2], x, y + 7, bool(facing and facing[-1]))
        if caught and f < self.trap[3] + 34:
            tx, ty = middle(self.trap[2])
            say(screen, "400", tx, ty - 22 - (f - self.trap[3]) // 6, CYAN, 1, True)
        if f < L.GO:
            say(screen, "READY!", W / 2, middle((0, 5))[1] - 4, YELLOW, 1, True)
        scores(screen, score, 10000)
        for n in range(2):
            put(screen, self.bee[0], 20 + 20 * n, H - 3)
        put(screen, self.flowers[0], W - 16, H - 4)
        put(screen, self.flowers[1], W - 32, H - 4)
        return screen

    def title(self, f):
        screen = Image.new("RGB", (W, H), (0, 0, 0))
        t = L.title_time(f)
        scores(screen, 0, 10000)
        honey = [(255, 244, 120), (255, 232, 70), (255, 214, 40), (255, 190, 28), (255, 164, 20), (255, 138, 14), (255, 112, 10)]
        name(screen, "HIVE", 26, honey, (200, 30, 20), None, 3)
        name(screen, "HUSTLE", 76, honey, (200, 30, 20), None, 3)
        d = ImageDraw.Draw(screen)
        for n in range(7):
            hx, hy = 16 + n * 32, 142
            d.polygon([(hx + dx * 0.8, hy + dy * 0.8) for dx, dy in self.corners()], outline=AMBER, width=2)
        run = (t * 2.0) % 330 - 50                                             # the chase flies across the cells
        put(screen, self.bee[t // 2 % 2], run + 46, 149)
        for n in range(3):
            put(screen, self.wasps[n][(t // 2 + n) % 2], run + 12 - 22 * n, 149)
        for n, (text, colour) in enumerate((("NECTAR", "10 PTS"), ("WAX", "50 PTS"))):
            y = 170 + 18 * n
            if n == 0:
                d.rectangle([54, y + 1, 58, y + 5], fill=NECTAR)
            else:
                d.polygon([(56 + dx * 0.5, y + 3 + dy * 0.5) for dx, dy in self.corners()], fill=HONEY)
            say(screen, text, 76, y, WHITE)
            say(screen, colour, 136, y, YELLOW)
        asked(screen, f, L, 220, CYAN)
        say(screen, "(C) 1981 ARCWAVE", W / 2, 246, PINK, 1, True)
        return screen

    def frame(self, f):
        """The video's frame f: the board's picture, each of its dots two by two."""
        return beam(reel(L, f, self.title, self.play), L.SCREEN_PX)
