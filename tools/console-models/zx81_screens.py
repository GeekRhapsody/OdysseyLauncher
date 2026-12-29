"""The ZX81 card's television picture, frame by frame (zx81_video.py encodes it, zx81_print.py keeps its first frame as the
glass's still). System Python (Pillow, numpy).

The machine's own limits hold: 32 x 24 characters of 8 x 8, black on white or inverse, in a white border, and nothing
between a character's places: pictures are made of its block graphics (a quarter of a character each, 64 x 48) and move a
whole character at a time. The capitals, digits and signs are those of the ZX Spectrum's ROM (zx_spectrum_screens.py),
which took them over from the ZX81's.

While a tape loads, the machine stops drawing its picture and the signal shows through as broad, unsteady bands of black and
white across the whole screen, border and all (a ZX81 user guide of the 1980s describes them so). They drift here and never
flash the screen from one to the other.

The game is a made-up one, Odyssey: its ship falls through a field of rocks which scrolls up, as the machine's own SCROLL
moves a picture, while 5 and 8 steer it.
"""

import random

import numpy as np
from PIL import Image, ImageFilter

import zx81_layout as L
from zx_spectrum_screens import ROM

VIEW = (320, 256)
ORIGIN = 32                                              # the border round the 256 x 192 of characters
INK, PAPER = np.array((26, 27, 30), float), np.array((192, 212, 186), float)      # a black and white tube's, short of burnt out
SHIP_ROW, STEP, START = 5, 4, 15                         # the ship's row; frames to a move; the column it starts at


class Screen:
    """The display file: which pixels of the 320 x 256 are black."""

    def __init__(self):
        self.black = np.zeros(VIEW[::-1], bool)

    def cell(self, col, row):
        x, y = ORIGIN + col * 8, ORIGIN + row * 8
        return self.black[y:y + 8, x:x + 8]

    def text(self, col, row, words, inverse=False):
        for k, ch in enumerate(words):
            code = ord(ch) - 32
            glyph = np.unpackbits(np.frombuffer(ROM[code * 8:code * 8 + 8], np.uint8)).reshape(8, 8).astype(bool)
            self.cell(col + k, row)[:] = glyph ^ inverse

    def block(self, col, row, quarters):
        """A block graphic: a quarter each, from the top left, white (0), black (1) or the chequer (2)."""
        cell = self.cell(col, row)
        chequer = np.add.outer(np.arange(4), np.arange(4)) % 2 == 0
        for q, kind in enumerate(quarters):
            y, x = 4 * (q // 2), 4 * (q % 2)
            cell[y:y + 4, x:x + 4] = kind == "1" if kind != "2" else chequer


# ---- The game ----------------------------------------------------------------------------------------------------------

ROCKS = [[(0, 0, "0111"), (1, 0, "1111"), (2, 0, "1011"), (0, 1, "1101"), (1, 1, "1111"), (2, 1, "1110")],
         [(0, 0, "0122"), (1, 0, "1122"), (2, 0, "1022"), (0, 1, "0100"), (1, 1, "1100"), (2, 1, "1000")],
         [(0, 0, "0111"), (1, 0, "1011"), (0, 1, "1101"), (1, 1, "1110")], [(0, 0, "2222"), (1, 0, "2222")]]
SHIP = [(-1, 0, "1101"), (0, 0, "1111"), (1, 0, "1110"), (0, 1, "1111")]


def ship_column(step):
    """The ship's column after `step` moves: one to the side for each move with 5 or 8 held."""
    col = START
    for k in range(step):
        f = L.CUT["game"] + k * STEP
        col += L.held("8", f) - L.held("5", f)
    return min(28, max(2, col))


def field():
    """The rocks, by the row they come in at: none where the ship will pass, its way kept clear."""
    rng, steps = random.Random(81), (L.CUT["over"] - L.CUT["game"]) // STEP + 24
    rows = {}
    for row in range(8, steps + 24):
        if row % 2:
            continue
        clear = {ship_column(max(0, at)) for at in range(row - SHIP_ROW - 3, row - SHIP_ROW + 3)}
        for _ in range(2):
            col, kind = rng.randrange(1, 28), rng.randrange(len(ROCKS))
            if all(not col - 3 <= c <= col + 5 for c in clear):
                rows.setdefault(row, []).append((col, kind))
    return rows


def game(f, rocks):
    step = (f - L.CUT["game"]) // STEP
    out = Screen()
    for row, found in rocks.items():
        for col, kind in found:
            for dx, dy, quarters in ROCKS[kind]:
                at = row + dy - step
                if 1 <= at <= 23:
                    out.block(col + dx, at, quarters)
    col = ship_column(step)
    for dx, dy, quarters in SHIP:
        out.block(col + dx, SHIP_ROW + dy, quarters)
    out.text(0, 0, f" ODYSSEY         SCORE {step * 5:05d}    ", inverse=True)
    return out


# ---- The tape ----------------------------------------------------------------------------------------------------------

def bands(f):
    """The tape's bands: broad, about as much black as white, drifting up, their edges never still."""
    rng = random.Random(1981)
    edges, y = [], -20.0
    while y < 900:
        edges.append(y)
        y += rng.uniform(15, 34)
    drift = 2.6 * (f - L.CUT["bands"])
    lines = np.arange(VIEW[1])[:, None] + np.arange(VIEW[0])[None, :] / VIEW[0]        # a band can end part way along a line
    out = np.zeros(VIEW[::-1], bool)
    for k, edge in enumerate(edges):
        shake = random.Random(f * 997 + k).uniform(-1.6, 1.6)
        out ^= lines >= edge - drift + shake
    return out


# ---- The frames --------------------------------------------------------------------------------------------------------

def picture(f):
    """What the machine sends at frame f of the clip: which pixels are black."""
    t, cut, out = L.TYPE, L.CUT, Screen()
    if cut["blank"] <= f < cut["bands"] or cut["over"] <= f < cut["message"]:
        return out.black
    if cut["bands"] <= f < cut["game"]:
        return bands(f)
    if cut["game"] <= f < cut["over"]:
        return game(f, field()).black
    typed, cursor = "", "K"
    if t["j"] <= f < cut["blank"]:
        typed, cursor = "LOAD " + '"' * sum(f >= at for at in t["p"]), "L"
    out.text(0, 23, typed)
    out.text(len(typed), 23, cursor, inverse=True)
    return out.black


def frame(f):
    """The television's picture at frame f."""
    black = picture(f).repeat(2, 0).repeat(2, 1)
    pixels = np.where(black[..., None], INK, PAPER)
    image = Image.fromarray(pixels.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
    across, down = np.meshgrid(np.linspace(-1, 1, L.SCREEN[0]), np.linspace(-1, 1, L.SCREEN[1]))
    falloff = 1 - 0.13 * (across ** 2 + down ** 2)                                      # a tube's corners are dimmer
    return Image.fromarray((np.asarray(image, float) * falloff[..., None]).astype(np.uint8))
