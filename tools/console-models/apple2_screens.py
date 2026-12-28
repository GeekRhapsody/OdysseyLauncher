"""The Apple II card's monitor picture: the glass's still for apple2_print.py and the pictures of the video for apple2_video.py.

Everything is the machine's own: the 40-column text in its 7 x 8 cells, and hi-res, 280 x 192 with one bit a pixel, which a
Monitor II shows in one colour, its green phosphor. A picture is an array of 192 rows of 280, 0 or 1; glass_image() lights it:
the phosphor's glow round each lit pixel, which also keeps thin strokes whole when the grid draws them small.

The banner, the title of a made-up game, Odyssey, arriving in the order its bytes lie in memory (every eighth line first),
and a moment of the game: its ship under a formation of saucers. System Python (numpy, scipy, Pillow).
"""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

import apple2_layout as L
from psp_print import ship
from windows_pc_print import FONTS

W, H = L.PICTURE
DARK, LIT = np.array((13, 29, 24)), np.array((104, 255, 178))        # the phosphor unlit and lit, as two photographs show it

LETTERS = {letter: bytes.fromhex(rows) for letter, rows in (pair.split("=") for pair in """
A=040A11111F1111 C=0E11101010110E D=1E11111111111E E=1F10101E10101F H=1111111F111111 I=0E04040404040E K=11121418141211 L=1010101010101F
N=11111915131111 O=0E11111111110E P=1E11111E101010 R=1E11111E141211 S=0E11100E01110E T=1F040404040404 U=1111111111110E V=11111111110A04
W=11111115151B11 Y=11110A04040404 0=0E11131519110E 1=040C040404040E 2=0E11010608101F 3=1F01020601110E 4=02060A121F0202 5=1F101E0101110E
6=0708101E11110E 7=1F010204080808 8=0E11110E11110E 9=0E11110F01021C p=00001E11111E1010 l=0C04040404040E e=00000E111F100F /=00010204081000""".split())}


def text(bits, column, row, words):
    """Words on the 40-column text screen's cells."""
    for k, letter in enumerate(words):
        for y, line in enumerate(LETTERS.get(letter, b"")):
            for x in range(5):
                if line >> (4 - x) & 1:
                    bits[row * 8 + y, (column + k) * 7 + 1 + x] = 1


def blank():
    return np.zeros((H, W), np.uint8)


def banner():
    """What an Enhanced IIe shows while it looks for a disk."""
    bits = blank()
    text(bits, 15, 0, "Apple //e")
    return bits


def drawn(draw):
    """A hi-res picture from draw(d), d a Pillow drawing on one-bit paper."""
    img = Image.new("1", (W, H))
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    draw(d)
    return np.array(img, np.uint8)


def title():
    """Odyssey's title: its name over a ringed planet and the ship, and the line under them."""
    def draw(d):
        for k in range(46):
            x, y = (k * 7919) % W, 62 + (k * 104729 // 7) % 100
            d.rectangle([x, y, x + k % 2, y + k % 2], fill=1)
        d.text((W // 2, 31), "ODYSSEY", font=ImageFont.truetype(FONTS + "ariblk.ttf", 50), fill=1, anchor="mm")
        d.rectangle([12, 58, 267, 61], fill=1)
        cx, cy, r = 206, 116, 33
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=1)
        for k in range(5):                                          # its night side, in lines
            d.arc([cx - r - 14 + 2 * k, cy - r - 8, cx + r - 14 + 2 * k, cy + r + 8], -75, 75, fill=0, width=1)
        d.arc([cx - 60, cy - 15, cx + 60, cy + 17], -28, 208, fill=0, width=9)
        d.arc([cx - 57, cy - 13, cx + 57, cy + 15], -40, 220, fill=1, width=4)
        ship(d, 88, 114, 2.9, 1, 1)
        for y, x0 in ((100, 14), (114, 4), (128, 14)):
            d.rectangle([x0, y - 1, x0 + 24, y], fill=1)
    bits = drawn(draw)
    text(bits, 9, 22, "PRESS SPACE TO LAUNCH")
    return bits


def memory_order():
    """Hi-res's lines in the order their bytes lie in memory: every eighth line, and each third of the screen in turn."""
    return [first + 8 * block + 64 * third for first in range(8) for block in range(8) for third in range(3)]


def arrived(bits, t):
    """A hi-res picture part loaded, t from 0 to 1, a sector (six lines) at a time."""
    out, sectors = blank(), int(t * 32)
    rows = memory_order()[:sectors * 6]
    out[rows] = bits[rows]
    return out


# ---- The game --------------------------------------------------------------------------------------------------------

def sprite(rows):
    return np.array([[c == "#" for c in row] for row in rows.split()], np.uint8).repeat(2, 0).repeat(2, 1)


SHIP = sprite("....##.... ....##.... ...####... ...#..#... ..##..##.. .###..###. ########## ##.####.## #...##...#")
SAUCERS = (sprite("...###... .#######. ##.#.#.## ######### ..#...#.. .#.....#."),
           sprite("...###... .#######. ##.#.#.## ######### ..#...#.. ...#.#..."))
BURST = (sprite("...#.#... .#.....#. ...#.#... #..#.#..# ...#.#... .#.....#."), sprite("#...#...# ......... .#.....#. ......... .#.....#. #...#...#"))
COLUMNS, ROWS, PITCH = 7, 3, (34, 22)
TICK = 2                                        # the game moves every second frame of the video
SHOT = 7                                        # how far a shot goes in a tick


def put(bits, image, x, y):
    """A sprite, its top left corner at (x, y), cut off at the screen's edges."""
    h, w = image.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x0 < x1 and y0 < y1:
        bits[y0:y1, x0:x1] |= image[y0 - y:y1 - y, x0 - x:x1 - x]


class Game:
    """The game from L.PLAY on, worked out a tick at a time: the ship steered by the arrow keys, a shot for each press of the space
    bar, the saucers swaying as one."""

    def __init__(self):
        self.ticks = []
        x, shots, alive, bursts, score = 129, [], {(c, r) for c in range(COLUMNS) for r in range(ROWS)}, [], 240
        for n in range((L.QUIT - L.PLAY) // TICK + 1):
            f = L.PLAY + n * TICK
            way = sum(sign for name, sign in (("left", -1), ("right", 1)) if any(a <= f < b for a, b in L.STEER[name]))
            x = min(W - 24, max(4, x + 5 * way))
            if any(f <= at < f + TICK for at in L.FIRE):
                shots.append([x + 9, 150])
            ox, oy = self.formation(n)
            for shot in shots:
                shot[1] -= SHOT
            for shot in list(shots):
                hit = [(c, r) for c, r in alive if 0 <= shot[0] - ox - c * PITCH[0] + 2 < 20 and 0 <= shot[1] - oy - r * PITCH[1] < 14]
                if hit or shot[1] < 14:
                    shots.remove(shot)
                if hit:
                    c, r = hit[0]
                    alive.discard((c, r))
                    bursts.append((n, ox + c * PITCH[0], oy + r * PITCH[1]))
                    score += 30
            self.ticks.append((x, [tuple(s) for s in shots], set(alive), list(bursts), score))

    @staticmethod
    def formation(n):
        """Its top left corner: it steps across every third tick."""
        return round(24 + 14 * math.sin(n // 3 * 0.42)), 28

    def picture(self, f):
        n = min(len(self.ticks) - 1, (f - L.PLAY) // TICK)
        x, shots, alive, bursts, score = self.ticks[n]
        bits, (ox, oy) = blank(), self.formation(n)
        for k in range(30):
            bits[16 + (k * 104729 // 7) % 150, (k * 7919) % W] = 1
        for c, r in alive:
            put(bits, SAUCERS[(n // 3) % 2], ox + c * PITCH[0], oy + r * PITCH[1])
        for at, bx, by in bursts:
            if n - at < 6:
                put(bits, BURST[(n - at) // 3], bx, by)
        for sx, sy in shots:
            bits[max(0, sy):sy + 9, sx:sx + 3] = 1
        put(bits, SHIP, x, 156)
        bits[179:181] = 1
        text(bits, 1, 0, f"SCORE {score:05d}")
        text(bits, 27, 0, "HI 04820")
        text(bits, 1, 23, "LIVES 3")
        return bits


# ---- The glass -------------------------------------------------------------------------------------------------------

def glow(light):
    """How lit each point of the glass is, 0 to 1, from the picture's light (0 to 1 a pixel): the phosphor spreads it a little."""
    whole = np.zeros(L.VIDEO_PX[::-1])
    x, y = L.PICTURE_AT
    whole[y:y + H, x:x + W] = light
    return np.clip(0.8 * whole + 0.6 * gaussian_filter(whole, 1.0) + 0.1 * gaussian_filter(whole, 5.0), 0.0, 1.0)


def glass_image(light):
    """The glass at VIDEO_PX: a picture lit in green phosphor."""
    lit = glow(light)[..., None]
    return Image.fromarray(np.round(DARK + (LIT - DARK) * lit).astype(np.uint8))
