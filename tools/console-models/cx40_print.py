"""The CX40 joystick's bezel, drawn for the cards it stands on (atari_2600_print.py, atari800_print.py, xegs_print.py): the
ring's orange dashes and arrows, and TOP. TOP and the arrows are the joystick's own (atari_2600_lettering.svg, traced from a
public domain photograph); the dashes are drawn from cx40_layout.py. Run by the system Python, not on its own.
"""

import math
import os
import re

from PIL import Image, ImageChops, ImageDraw

import cx40_layout as S
from windows_pc_print import Region

HERE = os.path.dirname(os.path.abspath(__file__))


def traced(name):
    """One of atari_2600_lettering.svg's words: its loops, in millimetres (y up)."""
    with open(os.path.join(HERE, "atari_2600_lettering.svg"), encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in loop.split())] for loop in path.replace("M", "").split("z") if loop.strip()]


def ink(reg, loops, at, colour):
    """Draws loops, a loop inside another its hole: at(x, y) places a point in the region."""
    mask = Image.new("1", reg.img.size, 0)
    for loop in loops:
        one = Image.new("1", reg.img.size, 0)
        ImageDraw.Draw(one).polygon([reg.p(*at(*p)) for p in loop], fill=1)
        mask = ImageChops.logical_xor(mask, one)
    reg.img.paste(colour, (0, 0), mask)


def bezel(rect, ground, colour):
    """The bezel seen from above (cx40_layout.VIEW) in a region of its card's atlas: ground its own colour, colour its marks'."""
    x0, x1, y0, y1 = S.VIEW
    reg = Region(rect, x1 - x0, y1 - y0, ground)
    cx, cy = S.RING["at"]

    def turned(turn):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        return lambda x, y: (cx + x * c - y * s - x0, y1 - (cy + x * s + y * c))
    (r0, r1), half = S.MARKS["r"], S.MARKS["long"] / 2
    dash = [(-half, r0), (half, r0), (half, r1), (-half, r1)]
    for quarter in range(4):
        for k in range(S.MARKS["count"]):
            ink(reg, [dash], turned(90 * quarter + S.MARKS["first"] + S.MARKS["step"] * k), colour)
    for turn in (0, 90, 270):                              # the player's side, the right and the left
        ink(reg, traced("tips"), turned(turn), colour)
    ink(reg, traced("top"), turned(0), colour)
    return reg
