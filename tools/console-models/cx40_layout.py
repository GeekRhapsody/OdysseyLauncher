"""The CX40 joystick's measurements, shared by cx40.py (which builds it), cx40_print.py (which draws its marks) and the
cards it stands on: atari_2600.py, atari800.py and xegs.py. Plain Python: Blender's Python imports it too.

Millimetres, about the middle of its base: x to the right, y away from the player (towards the cord), z up from the table.
From three photographs solved together, to 1 to 5 pixels in 1920 and 2480 and to 1 to 16 in 3675, the worst the stick's top: one
from right above ("Atari CX40 Joystick.jpg", Rama, on Wikimedia Commons: measured only, as its licence is CC BY-SA), Evan-Amos's
three-quarter view there (Atari-2600-Joystick.jpg) and iFixit's teardown 3541, in which it lies beside a four-switch 2600 on one
table and so gives its size.

Its base isn't square: 86.4 wide and 94.4 deep. The ring and the stick are 4.1 nearer the player than its middle; the button is by
the far left corner, TOP is by the cord, and the cord leaves right of the middle.
"""

import math

BASE = dict(half=(43.2, 47.2), r=9.0, seam=26.8, side=30.3, top=32.0, bevel=2.6,    # its half width and depth at the seam
            step=11.3, under=0.9, foot=(41.6, 45.6), round=1.8)                      # the step round it, and its foot
RING = dict(at=(0.0, -4.1), r=34.7, sunk=0.8, channel=28.3, floor=29.5)              # the bezel; the hollow round the boot
LOBE = dict(at=(-27.4, 30.6), r=11.6)                                                # the bezel's round end, about the button
BUTTON = dict(at=(-27.4, 30.6), r=8.2, hole=8.9, top=34.3, dish=0.8, press=2.0)
# The boot's section, (radius, z): three rings, the rubber going down between them. Each piece leans with the stick.
BOOT = dict(boot=[(24.8, 29.4), (24.6, 31.2), (23.9, 33.8), (23.0, 34.7), (22.1, 34.2), (21.0, 31.6), (19.0, 31.0)],
            bellows=[(20.6, 30.4), (20.4, 35.6), (19.9, 36.8), (19.1, 37.2), (18.3, 36.6), (17.0, 33.6), (15.2, 33.0)],
            shaft=[(16.7, 32.6), (16.5, 37.8), (16.1, 39.0), (15.4, 39.4), (14.7, 38.9), (13.4, 36.4), (12.0, 36.2),
                   (11.5, 41.4), (10.9, 42.3), (8.0, 42.9)])
STICK = dict(foot=(42.0, 9.7), top=(102.4, 8.4), high=103.6, cap=7.6, turn=45.0)     # (z, its corners' radius); a corner's turn
PIVOT = 12.0                                                                         # how high it leans about
LEAN = 8.5                                                                           # degrees, at most
CORD = dict(at=(27.5, 13.0), r=2.15)                                                 # where it leaves: x, z
MARKS = dict(r=(30.0, 31.9), first=15.0, step=10.0, count=7, long=3.3)               # the ring's dashes, between its arrows
VIEW = (-41.0, 36.0, -40.5, 43.5)                                                    # what its print shows: x and y


def base_outline(inset=0.0, half=None, n=6):
    """The base's outline, anticlockwise, inset."""
    a, b = (v - inset for v in (half or BASE["half"]))
    r = max(0.5, BASE["r"] - inset)
    out = []
    for cx, cy, start in ((a - r, b - r, 0), (r - a, b - r, 90), (r - a, r - b, 180), (a - r, r - b, 270)):
        out += [(cx + r * math.cos(math.radians(start + 90 * k / n)), cy + r * math.sin(math.radians(start + 90 * k / n)))
                for k in range(n + 1)]
    return out


def circle(at, r, n=48, turn=0.0):
    return [(at[0] + r * math.cos(2 * math.pi * k / n + turn), at[1] + r * math.sin(2 * math.pi * k / n + turn)) for k in range(n)]


def bezel_outline():
    """The sunk bezel's outline, anticlockwise: the ring, its neck and the round end about the button."""
    (x, y), r, (bx, by), br = RING["at"], RING["r"], LOBE["at"], LOBE["r"]
    arc = lambda cx, cy, q, a0, a1, n: [(cx + q * math.cos(math.radians(a0 + (a1 - a0) * k / n)),  # noqa: E731
                                         cy + q * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    return arc(x, y, r, 155.7, 470.2, 52) + [(-13.9, 31.3)] + arc(bx, by, br, 24.0, 200.0, 18) + [(-31.6, 15.3)]
