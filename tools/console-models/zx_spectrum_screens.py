"""The ZX Spectrum card's television picture, frame by frame (zx_spectrum_video.py encodes it, zx_spectrum_print.py keeps
its first frame as the glass's still). System Python (Pillow, numpy).

The Spectrum's own limits hold throughout: 256 x 192 pixels in a border, one ink and one paper to each 8 x 8 cell, both
of the same brightness, from its 15 colours. The letters are its ROM's, read from Commons' "ZX Spectrum character
set.png" (CC0). The border's stripes are what the ROM's loader makes of the tape: it changes the border's colour on every
pulse (2,168 T-states each in the pilot tone, red and cyan; two of 855 for a 0 and two of 1,710 for a 1 in the data, blue
and yellow) while the beam draws a line every 224, so a stripe can end part way along one. The picture loads as it lies
in memory: a third of the screen at a time, every character row's first pixel line, then every second one, and last the
colours, a cell at a time. The tape is quicker than a real one (a picture took about 40 seconds).

The game is one of the project's made-up ones, Springheel Sam: its loading screen is its painting
(artifacts/made-up-games/paintings) put into those colours, and its play a screen drawn here.
"""

import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

import zx_spectrum_layout as L
from windows_pc_print import FONTS

PAPER = (256, 192)
VIEW = (320, 240)                                       # what the television shows: the paper and some of its border
BLACK, BLUE, RED, MAGENTA, GREEN, CYAN, YELLOW, WHITE = range(8)
LEVEL = (196, 238)                                      # an ordinary colour's level and a bright one's, short of burnt out
PALETTE = np.array([[[LEVEL[b] * (c >> 1 & 1), LEVEL[b] * (c >> 2 & 1), LEVEL[b] * (c & 1)] for c in range(8)]
                    for b in (0, 1)], float)
NEUTRAL = np.array((0.95, 1.0, 0.88))                    # the launcher's lights are lilac on a face turned to the viewer
SPEED = 3_500_000                                       # the processor's T-states a second
LINE = 224                                              # T-states to a line of the picture
FIRST_LINE = 40                                         # the first one the television shows

ROM = bytes.fromhex(
    "00000000000000000010101010001000002424000000000000247e24247e240000083e283e0a3e080062640810264600001028102a443a00"
    "000810000000000000040808080804000020101010102000000014083e081400000008083e0808000000000000080810000000003e000000"
    "00000000001818000000020408102000003c464a52623c000018280808083e00003c42023c407e00003c420c02423c0000081828487e0800"
    "007e407c02423c00003c407c42423c00007e020408101000003c423c42423c00003c42423e023c0000000010000010000000100000101020"
    "00000408100804000000003e003e00000000100804081000003c420408000800003c4a565e403c00003c42427e424200007c427c42427c00"
    "003c424040423c000078444242447800007e407c40407e00007e407c40404000003c42404e423c000042427e42424200003e080808083e00"
    "0002020242423c0000444870484442000040404040407e000042665a42424200004262524a464200003c424242423c00007c42427c404000"
    "003c4242524a3c00007c42427c444200003c403c02423c0000fe1010101010000042424242423c00004242424224180000424242425a2400"
    "00422418182442000082442810101000007e040810207e00000e080808080e00000040201008040000701010101070000010385410101000"
    "00000000000000ff001c227820207e00000038043c443c000020203c22223c0000001c2020201c000004043c44443c000000384478403c00"
    "000c10181010100000003c44443c043800404078444444000010003010103800000400040404241800202830302824000010101010100c00"
    "000068545454540000007844444444000000384444443800000078444478404000003c44443c040600001c20202020000000384038047800"
    "0010381010100c00000044444444380000004444282810000000445454542800000044281028440000004444443c043800007c0810207c00"
    "000e083008080e0000080808080808000070100c1010700000142800000000003c4299a1a199423c"
)


# ---- The paper: its bitmap and its attributes --------------------------------------------------------------------------

class Paper:
    """The Spectrum's screen memory: a bitmap, and each cell's ink, paper and brightness."""

    def __init__(self, ink=BLACK, paper=WHITE, bright=0):
        self.bits = np.zeros((192, 256), bool)
        self.cells = np.zeros((24, 32, 3), int)
        self.cells[:] = (ink, paper, bright)

    def copy(self):
        other = Paper()
        other.bits, other.cells = self.bits.copy(), self.cells.copy()
        return other

    def text(self, col, row, words, ink=None, paper=None, bright=0, inverse=False):
        for k, ch in enumerate(words):
            code = 127 if ch == "©" else ord(ch)
            glyph = np.unpackbits(np.frombuffer(ROM[(code - 32) * 8:(code - 31) * 8], np.uint8)).reshape(8, 8).astype(bool)
            x, y = (col + k) * 8, row * 8
            self.bits[y:y + 8, x:x + 8] = glyph ^ inverse
            if ink is not None:
                self.cells[row, col + k] = (ink, paper, bright)

    def fill(self, col, row, cols, rows, pattern, ink, paper=BLACK, bright=0):
        """Cells filled with an 8 x 8 pattern (eight bytes)."""
        tile = np.unpackbits(np.array(pattern, np.uint8)).reshape(8, 8).astype(bool)
        self.bits[row * 8:(row + rows) * 8, col * 8:(col + cols) * 8] = np.tile(tile, (rows, cols))
        self.cells[row:row + rows, col:col + cols] = (ink, paper, bright)

    def sprite(self, x, y, rows, ink, bright=1):
        """A sprite's pixels ('#') or-ed in at (x, y), every cell it touches taking its ink, as the machine's games did."""
        for j, line in enumerate(rows):
            for i, ch in enumerate(line):
                if ch == "#" and 0 <= y + j < 192 and 0 <= x + i < 256:
                    self.bits[y + j, x + i] = True
                    self.cells[(y + j) // 8, (x + i) // 8, 0] = ink
                    self.cells[(y + j) // 8, (x + i) // 8, 2] = bright

    def rgb(self):
        cells = self.cells.repeat(8, 0).repeat(8, 1)
        return PALETTE[cells[..., 2], np.where(self.bits, cells[..., 0], cells[..., 1])]


# ---- The loading screen ------------------------------------------------------------------------------------------------

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32


def converted(image):
    """A picture in the Spectrum's colours: each cell takes the pair whose mixes come nearest its pixels, dithered."""
    pixels = np.asarray(image.convert("RGB"), float)
    cells = pixels.reshape(24, 8, 32, 8, 3).transpose(0, 2, 1, 3, 4)                     # row, column, y, x, colour
    best, error = np.zeros((24, 32, 3), int), np.full((24, 32), 1e18)
    for bright in (0, 1):
        for ink in range(8):
            for paper in range(ink):
                a, b = PALETTE[bright, paper], PALETTE[bright, ink]
                span = float(((b - a) ** 2).sum())
                t = (((cells - a) @ (b - a)) / span).clip(0, 1)
                off = ((cells - a - t[..., None] * (b - a)) ** 2).sum(-1) + 0.16 * span * t * (1 - t)
                total = off.sum((2, 3))
                better = total < error
                error[better], best[better] = total[better], (ink, paper, bright)
    out = Paper()
    out.cells = best
    a, b = PALETTE[best[..., 2], best[..., 1]], PALETTE[best[..., 2], best[..., 0]]
    span = ((b - a) ** 2).sum(-1)
    t = ((cells - a[:, :, None, None]) * (b - a)[:, :, None, None]).sum(-1) / span[..., None, None]
    t = ((t - 0.5) * 1.25 + 0.5).clip(0, 1)
    out.bits = (t > np.tile(BAYER, (2, 2))).transpose(0, 2, 1, 3).reshape(192, 256)
    return out


def loading_screen(made_up_dir):
    """Springheel Sam's: its painting, its title over the sky, a line of text at the foot."""
    art = Image.open(os.path.join(made_up_dir, "paintings", "springheel-sam", "keyart.png")).convert("RGB")
    w, h = art.size
    wide = round(h * 4 / 3 * 0.96)
    left = round((w - wide) * 0.42)
    art = art.crop((left, round(h * 0.04), left + wide, h)).resize(PAPER, Image.LANCZOS)
    art = ImageEnhance.Color(ImageEnhance.Contrast(art).enhance(1.35)).enhance(1.7)
    out = converted(art.filter(ImageFilter.UnsharpMask(2, 90, 0)))
    title = Image.new("1", PAPER, 0)
    d = ImageDraw.Draw(title)
    d.fontmode = "1"
    d.text((6, 6), "SPRING", font=ImageFont.truetype(FONTS + "ariblk.ttf", 21), fill=1, anchor="lt")
    d.text((6, 26), "HEEL", font=ImageFont.truetype(FONTS + "ariblk.ttf", 21), fill=1, anchor="lt")
    d.text((250, 14), "SAM", font=ImageFont.truetype(FONTS + "ariblk.ttf", 30), fill=1, anchor="rt")
    ink = np.asarray(title)
    for row in range(24):
        for col in range(32):
            piece = ink[row * 8:row * 8 + 8, col * 8:col * 8 + 8]
            if piece.any():
                out.bits[row * 8:row * 8 + 8, col * 8:col * 8 + 8] = piece
                out.cells[row, col] = (YELLOW, BLUE, 1)
    out.text(0, 23, "  Brightmoor        Press SPACE  ".ljust(32)[:32], WHITE, BLACK, 1)
    return out


def loaded(picture, bitmap, colours):
    """The screen part way through loading the picture: bitmap and colours are the shares of each that have arrived."""
    out = Paper()
    order = np.array([(y // 64) * 64 + (y % 8) * 8 + (y % 64) // 8 for y in range(192)])     # each line's place in memory
    here = order < bitmap * 192
    out.bits[here] = picture.bits[here]
    count = round(colours * 768)
    flat, new = out.cells.reshape(768, 3), picture.cells.reshape(768, 3)
    flat[:count] = new[:count]
    return out


# ---- The game ----------------------------------------------------------------------------------------------------------

SAM = ["....######......", "...########.....", "...##########...", "....#..#.#......", "....#....##.....", "....#...#.......",
       ".....####.......", "...#######......", "..###.######....", ".##.######.#....", ".##.######.##...", "..#########.#...",
       "....######.#####", "....######..#...", "...####.###.#...", "...###...##.#...", "..###...###.#...", "..##..#####.#..."]
SPRING = [["...#########....", "........#.......", ".......###......", "........#.......", ".......###......", "........#......."],
          ["...#########....", ".......###......", ".......###......"]]
SOLDIER = [["..####..", "..####..", ".######.", "..#.##..", "..####..", ".######.", "########", "#.####.#", "#.####.#", "..####..",
            "..#..#..", "..#..#..", ".##..##.", ".#....##", "##......", "........"],
           ["..####..", "..####..", ".######.", "..#.##..", "..####..", ".######.", "########", "#.####.#", "#.####.#", "..####..",
            "...##...", "...##...", "...##...", "...##...", "...###..", "........"]]
TOP = ["......##........", "......##........", ".....####.......", "......##........", "...########.....", ".############...",
       "##..##..##..##..", "##..##..##..##..", "##############..", ".############...", "..##..##..##....", "...########.....",
       "....######......", ".....####.......", "......##........", "......##........"]
SCREW = [["..####..", "..#..#..", "..####..", "...##...", "..####..", "...##...", "..####..", "...##..."],
         ["...##...", "...##...", "...##...", "...##...", "...##...", "...##...", "...##...", "...##..."]]
BRICK = (0xFF, 0x10, 0x10, 0x10, 0xFF, 0x01, 0x01, 0x01)
FLOOR = 144                                             # where Sam's pogo stands, in pixels from the top
STEPS = [(9, 14, 6, "ABC", (RED, GREEN, BLUE)), (17, 10, 6, "TOY", (MAGENTA, CYAN, RED)), (25, 6, 6, "XYZ", (GREEN, YELLOW, MAGENTA))]
SCREWS = [(8, 11), (11, 11), (16, 7), (21, 7), (27, 3), (5, 16)]


def room():
    """The room without its creatures: a floor, three platforms of lettered blocks, a toy castle, the panel."""
    out = Paper(WHITE, BLACK)
    out.fill(0, 18, 32, 2, BRICK, RED, YELLOW)
    for col, row in ((1, 2), (4, 5), (12, 1), (20, 2), (14, 4), (29, 1), (7, 3), (23, 5)):       # stars
        out.fill(col, row, 1, 1, (0, 0, 0x10, 0x38, 0x10, 0, 0, 0), WHITE, BLACK, 1)
    for col, row, cols, letters, colours in STEPS:
        for k, (ch, colour) in enumerate(zip(letters, colours)):
            block = np.zeros((16, 16), bool)
            block[0], block[15], block[:, 0], block[:, 15] = True, True, True, True
            glyph = np.unpackbits(np.frombuffer(ROM[(ord(ch) - 32) * 8:(ord(ch) - 31) * 8], np.uint8)).reshape(8, 8).astype(bool)
            block[4:12, 4:12] = glyph
            x, y = (col + 2 * k) * 8, row * 8
            out.bits[y:y + 16, x:x + 16] = block
            out.cells[row:row + 2, col + 2 * k:col + 2 * k + 2] = (WHITE if colour in (RED, BLUE, MAGENTA) else BLACK, colour, 1)
    # The castle, on the left.
    wall = (0x00, 0x7E, 0x7E, 0x7E, 0x00, 0xE7, 0xE7, 0xE7)
    for col, row, cols, rows in ((0, 9, 3, 9), (3, 13, 4, 5)):
        out.fill(col, row, cols, rows, wall, CYAN)
    for col in (0, 2):
        out.fill(col, 8, 1, 1, (0, 0, 0xE7, 0xE7, 0xFF, 0xFF, 0xFF, 0xFF), CYAN)
    out.fill(4, 15, 2, 3, (0,) * 8, BLACK, BLACK)
    out.fill(0, 20, 32, 4, (0,) * 8, WHITE, BLUE, 0)
    out.text(0, 20, "       The Toy King's Attic     ", BLACK, YELLOW, 1)
    return out


def hop(f, f0, f1, y0, y1, high):
    t = (f - f0) / (f1 - f0)
    return y0 + (y1 - y0) * t - high * 4 * t * (1 - t)


def sam(f):
    """Where Sam's pogo stands at a frame of the clip, (x, y), and whether its spring is down."""
    x = 30.0
    for f0, f1 in L.PLAY["right"]:
        x += 2.2 * max(0, min(f, f1) - f0)
    ground, last = FLOOR, L.CUT["start"]
    for jump, top in zip(L.PLAY["jumps"], (112, 80)):
        if f < jump:
            break
        if f < jump + 15:
            return x, hop(f, jump, jump + 15, ground, top, 22), False
        ground, last = top, jump + 15
    t = (f - last) % 8
    return x, hop(t, 0, 8, ground, ground, 7), t < 2


def playing(background, f):
    """The game at a frame of the clip."""
    out = background.copy()
    n = f - L.CUT["start"]
    got = sum(f >= at for at in (307, 311, 340))
    taken = [f >= 307, f >= 311, f >= 340, False, False, False]
    for (col, row), gone in zip(SCREWS, taken):
        if not gone:
            out.sprite(col * 8, row * 8, SCREW[(n // 5) % 2], YELLOW)
    out.sprite(214 - n // 2, FLOOR - 16, SOLDIER[(n // 5) % 2], GREEN)
    out.sprite(236 - n // 2, FLOOR - 16, SOLDIER[(n // 5 + 1) % 2], GREEN)
    spin = [line[-(n // 2 % 4):] + line[:-(n // 2 % 4)] if 5 < j < 11 and n // 2 % 4 else line for j, line in enumerate(TOP)]
    out.sprite(120 + abs((n * 2) % 120 - 60), FLOOR - 16, spin, MAGENTA)
    x, y, down = sam(f)
    rows = SAM + SPRING[1 if down else 0]
    out.sprite(round(x), round(y) - len(rows), rows, WHITE)
    out.text(1, 22, f"SCREWS {got:02d}/30", YELLOW, BLUE, 1)
    out.text(18, 22, f"SCORE {4520 + 150 * got:06d}", WHITE, BLUE, 1)
    return out


# ---- The border --------------------------------------------------------------------------------------------------------

def border(kind, f):
    """The border's colour under each of the view's pixels at a frame, as indices into the ordinary colours."""
    time = (np.arange(VIEW[1])[:, None] + FIRST_LINE) * LINE + np.arange(VIEW[0])[None, :] // 2
    if kind == "pilot":
        return np.where((time + f * SPEED // L.FPS) // 2168 % 2 == 0, RED, CYAN)
    if kind == "data":
        rng, edges, at = random.Random(f), [], 0
        while at < (FIRST_LINE + VIEW[1] + 1) * LINE:
            pulse = rng.choice((855, 855, 1710))
            edges += [at + pulse, at + 2 * pulse]
            at += 2 * pulse
        return np.where(np.searchsorted(np.array(edges), time) % 2 == 0, BLUE, YELLOW)
    return np.full((VIEW[1], VIEW[0]), kind)


# ---- The whole picture -------------------------------------------------------------------------------------------------

class Screens:
    """The television's picture at each frame of the clip."""

    def __init__(self, made_up_dir):
        self.picture, self.room = loading_screen(made_up_dir), room()

    def shown(self, f):
        """The paper and the border's kind."""
        c = L.CUT
        typed = [(L.TYPE["j"], "LOAD "), (L.TYPE["p"][0], 'LOAD "'), (L.TYPE["p"][1], 'LOAD ""')]
        if f < L.TYPE["j"] or f >= c["message"]:
            out = Paper()
            out.text(0, 23, "© 1982 Sinclair Research Ltd")
            return out, WHITE
        if f < c["clear"]:
            out, words = Paper(), [w for at, w in typed if f >= at][-1]
            out.text(0, 23, words)
            out.text(len(words), 23, "L", inverse=(f // 10) % 2 == 0)                         # the cursor, flashing
            return out, WHITE
        if f < c["loaded"]:
            return self.loading(f)
        if f < c["start"]:
            return self.picture, BLACK
        if f < c["over"]:
            return playing(self.room, f), BLACK
        blank = Paper(BLACK, BLACK if f < c["over"] + 4 else WHITE)                          # switched off and on again
        return blank, BLACK if f < c["over"] + 4 else WHITE

    def loading(self, f):
        c = L.CUT
        kind = next((name for name, key in (("pilot", "pilot"), ("data", "header"), ("pilot", "pilot2"), ("data", "data"))
                     if c[key][0] <= f < c[key][1]), WHITE)
        (d0, _), (a0, a1) = c["data"], c["attributes"]
        out = loaded(self.picture, max(0.0, (f - d0) / (a0 - d0)), max(0.0, min(1.0, (f - a0) / (a1 - 2 - a0))))
        if f >= c["name"] and f < d0 + 12:
            named = Paper()
            named.text(0, 1, "Program: SPRINGHEEL")
            out.bits |= named.bits
        return out, kind

    def frame(self, f):
        paper, kind = self.shown(f)
        view = PALETTE[0][border(kind, f)]
        if kind in ("pilot", "data"):                       # softened down the screen, or the stripes shimmer in the grid
            above, below = np.roll(view, 1, 0), np.roll(view, -1, 0)
            view = view * 0.44 + (above + below) * 0.28
        x, y = (VIEW[0] - PAPER[0]) // 2, (VIEW[1] - PAPER[1]) // 2
        view[y:y + PAPER[1], x:x + PAPER[0]] = paper.rgb()
        a, b = np.linspace(-1, 1, VIEW[0])[None, :, None], np.linspace(-1, 1, VIEW[1])[:, None, None]
        view = (view + 7) * NEUTRAL * (1 - 0.10 * (a * a + b * b))                                      # the tube: a little darker outwards
        return Image.fromarray(view.clip(0, 255).round().astype(np.uint8)).resize(L.SCREEN, Image.NEAREST)
