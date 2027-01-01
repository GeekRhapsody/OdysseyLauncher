"""An arcade game of 1980 to 1983 on a cabinet's screen, for Pillow (arcade_midway_screens.py and mame_screens.py): sprites drawn here dot by dot in three or four
flat colours, the 8 x 8 letters such boards wrote everything in, a title built of the same letters enlarged, and the scores along the top. The picture is the
board's own 224 dots wide, and only then enlarged to the video's pixels, each dot whole.
"""

import os
import sys

from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commodore_64_print import GLYPHS  # noqa: E402

WHITE, RED, CYAN, YELLOW = (255, 255, 255), (255, 40, 32), (64, 224, 255), (255, 232, 40)


def sprite(rows, colours):
    """A sprite from its rows of dots, a letter a colour; anything else is see-through."""
    img = Image.new("RGBA", (max(map(len, rows)), len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colours:
                img.putpixel((x, y), (*colours[ch], 255))
    return img


def put(screen, picture, x, y, left=False):
    """A sprite with its middle at x and its feet at y, turned to face left if asked."""
    if left:
        picture = picture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    screen.paste(picture, (round(x - picture.width / 2), round(y - picture.height)), picture)


def say(screen, text, x, y, colour, scale=1, middle=False, tall=None):
    """Text in 8 x 8 letters, its top left corner at (x, y), or its top's middle; each dot scale wide and tall high (as wide
    unless it's given), and each row of them in a colour of its own if colour lists several."""
    tall = tall or scale
    if middle:
        x -= len(text) * 4 * scale
    x, y = round(x), round(y)
    for k, ch in enumerate(text):
        for row, dots in enumerate(GLYPHS.get(ch, [])):
            ink = colour[row % len(colour)] if isinstance(colour[0], tuple) else colour
            for col, dot in enumerate(dots):
                if dot == "#":
                    px, py = x + (k * 8 + col) * scale, y + row * tall
                    screen.paste(ink, (px, py, px + scale, py + tall))


def name(screen, text, y, colour, shadow, edge=None, move=2, scale=4, tall=6):
    """A title's word, large across the screen's middle and taller than it's wide, so that its level strokes hold in the grid, over its shadow, with an edge if asked."""
    x = screen.width / 2
    say(screen, text, x + move, y + move, shadow, scale, True, tall)
    if edge:
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            say(screen, text, x + dx, y + dy, edge, scale, True, tall)
    say(screen, text, x, y, colour, scale, True, tall)


def scores(screen, mine, best, colour=RED):
    """The scores along the top: the player's, and the best there has been."""
    say(screen, "1UP", 24, 1, colour)
    say(screen, f"{mine:>7}", 0, 10, WHITE)
    say(screen, "HIGH SCORE", 112, 1, colour, 1, True)
    say(screen, f"{best:>6}", 112, 10, WHITE, 1, True)


def asked(screen, f, L, y, colour=WHITE, started="PUSH START BUTTON"):
    """What the title asks for: a coin, blinking, and then START."""
    coin = L.CREDIT <= f < L.TITLE[0]
    text = started if coin else "INSERT COIN"
    if coin or (L.title_time(f) // 12) % 2 == 0:
        say(screen, text, screen.width / 2, y, colour, 1, True)
    say(screen, f"CREDIT {1 if coin else 0}", 8, screen.height - 9, WHITE)


def beam(screen, size):
    """The board's picture on its tube, size pixels: each of its dots whole, and then a little soft, as a tube's beam draws them, which also keeps them steadier when
    the launcher shrinks the video, as it doesn't smooth one."""
    return screen.resize(size, Image.NEAREST).filter(ImageFilter.GaussianBlur(0.75 * size[0] / screen.width))
