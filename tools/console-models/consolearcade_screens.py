"""What the Console Arcade Systems card's two screens show, frame by frame, for consolearcade_video.py (the video) and consolearcade_print.py (the card's
stills, frame 0).

The upper one is the PlayChoice-10's menu as photographs show it: ten games in black on green under CHANNEL SELECT MENU, the one chosen in white, and below
them which buttons to press and the time a coin has bought; once a game runs, its name in large letters and the time running down. The games are
tools/made-up-games's. The lower one is the game, Springheel Sam, as the console itself would have drawn it: its title, then Sam on his pogo stick, bouncing
over the toy room on dominoes and tin soldiers' heads. Each is drawn in the console's own 256 x 240 and only then enlarged. The figures are one of
paintings.py's sheets, taken dot for dot; everything else is drawn here. consolearcade_layout.py has the timing.
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import consolearcade_layout as L  # noqa: E402
from arcade_kit import phase, smooth  # noqa: E402
from arcade_kit_print import Glass  # noqa: E402
from eight_bit import name, say, sprite  # noqa: E402

W, H = L.DRAWN
GLASS = Glass(L.SCREEN_PX)
BLACK, WHITE, RED, GOLD = (0, 0, 0), (252, 252, 252), (216, 40, 0), (252, 188, 60)
GREEN, LEAF, CREAM, SCARLET = (52, 148, 76), (20, 92, 44), (236, 236, 176), (200, 44, 56)
SKY, TEAL, BLUE, ORANGE, PINK, BARK = (92, 180, 252), (0, 148, 136), (32, 76, 220), (248, 120, 24), (252, 152, 184), (136, 72, 0)
GAMES = ("STORMFIST", "PUCK RUSH", "GHOULISH GUS", "SPRINGHEEL SAM", "CRIMSON KUNAI", "DEEP FATHOM", "TOP CORNER", "KALEIDROP", "GRAVEL KINGS", "BASELINE HEROES")
FOR_TWO = (0, 1, 6, 7, 8, 9)
CELL = 64                                      # the sheet's squares, in its own dots, each DOT of the painting's pixels across
DOT = 8
SCREW = ["..YYYY..", ".YOOOOY.", "YOOKKOOY", "YOOKKOOY", ".YOOOOY.", "..YYYY..", "...OO...", "..YOOY..", "...OO...", "..YOOY..", "...OO...", "..YOOY..", "...OO...", "...OO..."]
# The level: its dominoes (the frames Sam lands on and leaves each row, and how high it is), its soldiers (the frame each is bounced on), and its screws
ROWS = [(166, 182, 56), (228, 243, 80)]
SCREWS = [(146, 92), (152, 112), (158, 108), (174, 92), (214, 122), (220, 124), (236, 112), (271, 108), (277, 116), (283, 108)]           # when he reaches it, and its height
FAR = 0.35                                     # how fast the far castle goes by


def figures(paintings):
    """The sheet's six figures at its own dots: each a square with its ground at the foot, its magenta ground taken away."""
    img = Image.open(os.path.join(paintings, "consolearcade_sam_poses.png")).convert("RGB")
    dots = np.asarray(img.resize((img.width // DOT, img.height // DOT), Image.NEAREST), int)
    bare = (dots[..., 0] > 190) & (dots[..., 2] > 190) & (dots[..., 1] < 90)
    sheet = Image.fromarray(np.dstack([dots, np.where(bare, 0, 255)]).astype("uint8"))
    flat = sheet.convert("RGB").quantize(14, Image.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE).convert("RGB")
    sheet = Image.merge("RGBA", [*flat.split(), sheet.getchannel("A")])
    out = []
    for k in range(6):
        x, y = k % 3 * CELL, k // 3 * CELL
        cell = sheet.crop((x, y, x + CELL, y + CELL))
        box = cell.getbbox()
        out.append((cell.crop(box), CELL // 2 - 1 - box[0]))
    return out


def put(screen, figure, x, foot, left=False):
    """A figure with the middle of its square at x and its feet at foot, turned to the left if asked."""
    img, middle = figure
    if left:
        img, middle = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT), img.width - middle
    screen.paste(img, (round(x - middle), round(foot - img.height)), img)


# ---- The upper screen ------------------------------------------------------------------------------------------------------------

def plate(d, box, fill, edge):
    d.rounded_rectangle(box, 5, fill=edge)
    d.rounded_rectangle([box[0] + 2, box[1] + 2, box[2] - 2, box[3] - 2], 4, fill=fill)


def foot_bar(screen, d, lines, time):
    """The bar along the foot: which buttons to press, and the time left."""
    d.rectangle([0, 200, W, H], fill=BLACK)
    plate(d, [6, 204, 166, 234], LEAF, CREAM)
    plate(d, [172, 204, 249, 234], LEAF, SCARLET)
    say(screen, lines[0], 14, 209, CREAM)
    say(screen, lines[1], 14, 221, CREAM)
    say(screen, "BUTTONS", 104, 215, CREAM)
    say(screen, "TIME", 178, 215, (255, 96, 72))
    say(screen, f"{time:>4}", 213, 215, GOLD)


def menu(f):
    """The menu: its ten games, the chosen one in white, and INSERT COIN blinking until the time's bought."""
    screen = Image.new("RGB", (W, H), GREEN)
    d = ImageDraw.Draw(screen)
    plate(d, [38, 8, 218, 27], SCARLET, CREAM)
    say(screen, "CHANNEL SELECT MENU", W / 2, 14, WHITE, 1, True)
    lit = L.chosen(f)
    for k, title in enumerate(GAMES):
        y, ink = 34 + 12 * k, WHITE if k == lit else BLACK
        say(screen, f"{k + 1:>2}", 12, y, ink)
        say(screen, title, 44, y, ink)
        d.line([44 + 8 * len(title) + 6, y + 4, 206, y + 4], fill=ink if k == lit else LEAF, width=1)
        if k in FOR_TWO:
            for x, colour in ((212, PINK), (226, (150, 190, 255))):
                d.ellipse([x, y - 1, x + 8, y + 7], fill=colour)
                d.rectangle([x + 2, y + 2, x + 6, y + 3], fill=BLACK)
    d.line([12, 158, 243, 158], fill=CREAM, width=2)
    if f < L.CREDIT or f >= L.RESET:
        if (L.title_time(f) // 12) % 2:
            say(screen, "INSERT COIN", W / 2, 166, CREAM, 2, True)
    else:
        say(screen, "SELECT CHANNEL", 20, 166, CREAM)
        say(screen, "AND PRESS ENTER!", 236 - 128, 182, CREAM)
    foot_bar(screen, d, ("CHANNEL", "ENTER"), L.seconds(f) if f < L.RESET else 0)
    return screen


def playing(f):
    """While a game runs: its name in large letters, and the time running down."""
    screen = Image.new("RGB", (W, H), GREEN)
    d = ImageDraw.Draw(screen)
    say(screen, "SPRINGHEEL", W / 2, 52, GOLD, 3, True, 5)
    say(screen, "SAM", W / 2, 118, GOLD, 4, True, 6)
    foot_bar(screen, d, ("GAME", "START"), L.seconds(f))
    return screen


# ---- The lower screen ------------------------------------------------------------------------------------------------------------

def block(d, screen, x, y, size, colour, letter, high=None):
    """A wooden building block with its letter, lit along its top and left."""
    high = high or size
    d.rectangle([x, y, x + size - 1, y + high - 1], fill=BLACK)
    d.rectangle([x + 1, y + 1, x + size - 2, y + high - 2], fill=colour)
    light = tuple(min(255, c + 90) for c in colour)
    d.rectangle([x + 1, y + 1, x + size - 3, y + 2], fill=light)
    d.rectangle([x + 1, y + 1, x + 2, y + high - 3], fill=light)
    if letter:
        say(screen, letter, x + (size - 8) / 2, y + (size - 8) / 2 + 1, WHITE)


def dominoes(d, x0, x1, y):
    """A row of dominoes lying end to end, its top at y."""
    for k, x in enumerate(range(round(x0), round(x1) - 12, 24)):
        d.rounded_rectangle([x, y, x + 23, y + 13], 2, fill=BLACK)
        d.rounded_rectangle([x + 1, y + 1, x + 22, y + 12], 2, fill=(252, 240, 214))
        d.line([x + 11, y + 2, x + 11, y + 11], fill=BLACK, width=2)
        for px, py in (((5, 4), (5, 9)), ((5, 6), (5, 6)), ((3, 4), (7, 9)))[k % 3] + (((17, 6),), ((15, 4), (19, 9)), ((15, 4), (15, 9), (19, 4), (19, 9)))[k % 3]:
            d.rectangle([x + px, y + py, x + px + 1, y + py + 1], fill=BLACK)


class Toys:
    """The toy room's far side, drawn once: clouds, a castle and round trees, which go by slower than the floor."""

    def __init__(self):
        self.wide = 512
        img = Image.new("RGB", (self.wide, H), SKY)
        d = ImageDraw.Draw(img)
        for x, y, s in ((24, 52, 1.0), (150, 38, 1.3), (300, 58, 0.9), (420, 42, 1.2)):
            for dx, dy, r in ((0, 4, 9), (12, 0, 12), (26, 3, 10), (38, 6, 7)):
                d.ellipse([x + s * (dx - r), y + s * (dy - r), x + s * (dx + r), y + s * (dy + r)], fill=WHITE)
            d.rectangle([x - 8 * s, y + 6 * s, x + 44 * s, y + 15 * s], fill=SKY)
            d.line([x - 7 * s, y + 6 * s, x + 43 * s, y + 6 * s], fill=(188, 224, 252), width=2)
        for base in (88, 348):
            for dx, wide, top, roof in ((0, 26, 120, SCARLET), (30, 46, 142, None), (80, 26, 104, TEAL), (110, 20, 138, SCARLET)):
                x = base + dx
                d.rectangle([x, top, x + wide, 200], fill=(252, 216, 168))
                d.rectangle([x + wide - 5, top, x + wide, 200], fill=(228, 164, 104))
                if roof:
                    d.polygon([(x - 4, top), (x + wide + 4, top), (x + wide / 2, top - 30)], fill=roof)
                else:
                    for k in range(4):
                        d.rectangle([x + 12 * k, top - 7, x + 12 * k + 7, top], fill=(252, 216, 168))
                d.rectangle([x + wide / 2 - 3, top + 14, x + wide / 2 + 3, top + 26], fill=(96, 60, 120))
        for x, r in ((30, 30), (70, 20), (226, 34), (270, 24), (316, 18), (470, 32), (506, 18)):
            d.ellipse([x - r, 190 - r, x + r, 190 + r], fill=(0, 152, 72))
            d.ellipse([x - r + 4, 192 - r, x + r - 9, 184 + r], fill=(76, 204, 92))
        self.img = img

    def behind(self, left):
        """What's behind when the floor's left edge is at left in the level."""
        at = round(left * FAR) % self.wide
        out = self.img.crop((at, 0, at + W, H))
        if at + W > self.wide:
            out.paste(self.img.crop((0, 0, at + W - self.wide, H)), (self.wide - at, 0))
        return out


class Screens:
    """The clip's two screens."""

    def __init__(self, paintings):
        self.tall, self.low, self.glad, self.stride, self.stand, self.flat = figures(paintings)
        self.screw = sprite(SCREW, dict(Y=(252, 224, 120), O=(228, 148, 20), K=(120, 60, 0)))
        self.toys = Toys()

    def sam(self, screen, x, foot, t, glad=False, left=False):
        """Sam, t of the way through a bounce: crouched as his spring lands, stretched between."""
        pose = self.low if t < 0.12 or t > 0.93 else self.glad if glad and 0.25 < t < 0.75 else self.tall
        put(screen, pose, x, foot, left)

    def floor(self, screen, left):
        """The floor of blocks, 24 dots each, from the level's left."""
        d = ImageDraw.Draw(screen)
        first = int(left // 24)
        for k in range(first, first + 12):
            block(d, screen, round(k * 24 - left), L.GROUND, 24, (SCARLET, BLUE, ORANGE, TEAL)[k % 4], "TOYSBOING"[k % 9])
            block(d, screen, round(k * 24 - left) - 12, L.GROUND + 24, 24, (ORANGE, TEAL, SCARLET, BLUE)[k % 4], "", 8)

    def level(self, f):
        """The game at frame f: the floor, the dominoes, the soldiers and the screws as they stand, and Sam in his bounce."""
        x = L.along(f)
        left = max(0.0, x - 104)
        screen = self.toys.behind(left)
        d = ImageDraw.Draw(screen)
        self.floor(screen, left)
        for f0, f1, high in ROWS:
            dominoes(d, L.along(f0) - 34 - left, L.along(f1) + 30 - left, L.GROUND - high)
            for px in (L.along(f0) - 26, L.along(f1) - 2):
                for y in range(L.GROUND - high + 14, L.GROUND, 14):
                    block(d, screen, round(px - left), y, 14, (TEAL, SCARLET)[y // 14 % 2], "", min(14, L.GROUND - y))
        taken = 0
        for at, high in SCREWS:
            if f >= at:
                taken += 1
                if f < at + 14:
                    say(screen, "100", L.along(at) - left, L.GROUND - high - 26 - (f - at), WHITE, 1, True)
            else:
                screen.paste(self.screw, (round(L.along(at) - left - 4), L.GROUND - high - 14 - (at + f // 5) % 2), self.screw)
        for k, at in enumerate(L.STOMPS):
            if f < at:
                put(screen, self.stride if f // 6 % 2 else self.stand, L.along(at) + 0.5 * (at - f) - left, L.GROUND, True)
            elif f < at + 22:
                put(screen, self.flat, L.along(at) - left, L.GROUND, True)
                say(screen, "500", L.along(at) - left, L.GROUND - 62 - (f - at) // 2, GOLD, 1, True)
        up, t = L.height(f)
        self.sam(screen, x - left, L.GROUND - up, t, any(f0 <= f < f1 for f0, f1 in ((140, 166), (204, 228), (263, 292))), L.stick(f) < -0.4)
        d.rectangle([0, 0, W, 27], fill=BLACK)
        score = 4200 + 100 * taken + sum(500 for at in L.STOMPS if f >= at)
        for text, px, colour in (("SCORE", 16, GOLD), ("SCREWS", 104, GOLD), ("TIME", 200, GOLD)):
            say(screen, text, px, 6, colour)
        for text, px in ((f"{score:06}", 16), (f"x{17 + taken:02}".upper(), 112), (f"{240 - (f - L.PLAY[0]) // 12:>4}", 200)):
            say(screen, text, px, 16, WHITE)
        return screen

    def title(self, f):
        """The game's title, Sam bouncing on the spot under it."""
        t = L.title_time(f)
        screen = self.toys.behind(t * 0.7)
        self.floor(screen, 0.0)
        name(screen, "SPRINGHEEL", 30, (252, 224, 72), BLACK, SCARLET, 3, 3, 5)
        name(screen, "SAM", 78, WHITE, BLACK, BLUE, 3, 5, 5)
        hop = (t % 24) / 24
        self.sam(screen, 54, L.GROUND - 4 * 34 * hop * (1 - hop), hop)
        put(screen, self.stride if t // 8 % 2 else self.stand, 206, L.GROUND, True)
        for text, y, on in (("PUSH START", 140, t // 12 % 2 or L.START <= f < L.PLAY[0]), ("(C)1987 ARCWAVE", 156, True)):
            for move, colour in ((1, BLACK), (0, WHITE)):
                if on:
                    say(screen, text, 130 + move, y + move, colour, 1, True)
        return screen

    def frame(self, f):
        """The two screens at frame f of the clip, as the console draws them."""
        (p0, p1), (b0, b1) = L.PLAY, L.MENU
        black = Image.new("RGB", (W, H), BLACK)
        middle = (b0 + b1) // 2
        if f < p0 - 4:
            lower = self.title(f)
        elif f < p0:
            lower = black                                                     # the console cuts from one to the other
        elif f < middle:
            lower = Image.blend(self.level(min(f, p1)), black, smooth(phase(f, b0 - 1, middle - 1)))
        else:
            lower = Image.blend(black, self.title(f), smooth(phase(f, middle, b1)))
        return (playing(f) if L.ENTER <= f < L.RESET else menu(f)), lower

    def both(self, f):
        """The video's frame: the two screens side by side, the upper first, each with its tube's dark round corners."""
        wide, high = L.SCREEN_PX
        img = Image.new("RGB", (2 * wide, high))
        for k, screen in enumerate(self.frame(f)):
            shown = screen.resize((W * 3, H * 3), Image.NEAREST).resize(L.SCREEN_PX, Image.BOX).filter(ImageFilter.GaussianBlur(0.5))
            img.paste(GLASS.framed(shown), (k * wide, 0))
        return img

