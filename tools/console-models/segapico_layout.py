"""The Sega Pico card's measurements, shared by segapico_print.py (which draws its printing and the Storyware book's
pages) and segapico.py (which builds it). Plain Python: Blender's Python imports it too.

Sega's Pico (1993; the Western one, a teal base and a violet lid), open like a laptop: the base with its drawing pad
(the Magic Pen's touch pad), the red button and the four coloured direction buttons at its left and the pen's channel at
its right; the lid standing open behind it, a Storyware book (a made-up game's picture book) clipped into it. Sega
published no measurements: the size is a fan wiki's 370 x 200 x 250 mm for the box, taken down to a laptop's proportions
as photographs on Wikimedia Commons show them (Kids Computer Pico-01.jpg, the Japanese one open; SEGA Pico folded.png,
the Western one closed) and Batocera's Carbon theme's picture of the Western one open, which also gives the colours.
Every measurement is an estimate from those pictures.

Millimetres: x from the middle (left to right), y back from the base's front edge, z up from the table. The lid has its
own frame (LID): u across it as the base's x, h up it from the hinge, w out of its inner face towards the viewer;
lid_point() takes a point in it to the model's.

Two textures in one atlas (ATLAS square, REGIONS): `top` (the base from above: the pad with its dots, the buttons'
wells), `lid` (the lid's inner face: the book's recess, the page sensor, the lights), `lid_back` (its outer face: the
PICO sticker and SEGA, seen from behind), the book's four pages (`page_l1` and `page_r1` the first spread, `page_l2` and
`page_r2` the one after the page turns: `page_r1` on the leaf's front, `page_l2` on its back) and swatches. A region is
(x, y, width, height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH, THICK = 340.0, 225.0, 34.0
CORNER = 30.0                                     # the base's corners in plan
PAD = dict(rect=(-78.0, 112.0, 22.0, 180.0), proud=1.6, r=6.0, dots=(9, 7))   # x0, x1, y0, y1 (the yellow pad)
RED = dict(at=(-128.0, 148.0), r=17.0, h=5.0)    # the big red button
ARROWS = dict(at=(-128.0, 78.0), step=15.0, r=7.5, h=4.0)   # the four direction buttons round their middle
ARROW_COLOURS = dict(up="white", left="blue", right="green", down="orange")
CHANNEL = dict(rect=(136.0, 156.0, 36.0, 188.0), depth=6.0)  # the pen's channel along the right
CLIP = dict(rect=(138.0, 154.0, 172.0, 196.0), h=12.0)      # the red clip at the channel's back end
HINGE = dict(y=212.0, z=THICK + 4.0, r=9.0, half=150.0)

LID = dict(size=(WIDTH, 205.0), thick=20.0, corners=(8.0, 32.0), lean=18.0)   # w, h; bottom and top corners; degrees
RECESS = dict(rect=(-152.0, 152.0, 22.0, 188.0), depth=3.0, r=6.0)            # u0, u1, h0, h1 (the book's bed)
SENSOR = dict(rect=(96.0, 150.0, 24.0, 52.0))     # the yellow page sensor at the recess's bottom right
LIGHTS = [(118.0, 196.5), (128.0, 196.5), (138.0, 196.5)]
SWITCH = dict(h=(120.0, 150.0), out=6.0, w=(4.0, 14.0))     # the red power switch on the lid's right edge

BOOK = dict(size=(296.0, 160.0), thick=7.0, at=(0.0, 104.0))  # w, h; its middle in the lid's (u, h)
PAGE = (144.0, 156.0)                              # a page's w, h
LEAF = 0.6                                         # the turning leaf's thickness
RINGS = dict(count=9, r=4.0)                       # the binder's rings down the middle

PEN = dict(length=138.0, r=7.5, grip=(14.0, 42.0), tip=(30.0, 122.0), back=(120.0, 58.0))   # tip and back end in plan

COLOURS = dict(teal="#1FA3A0", violet="#4B48B0", yellow="#F4D21E", red="#E2231A", blue="#2848C8", green="#2DA84A",
               orange="#F28A1E", white="#F4F1E8", dark="#0F3B3A", pen="#F2C81E", grip="#2C4FC0", ink="#C0281E",
               page="#FBF6E6", ring="#B9BCC4", hole="#151618", light="#30302E")

REGIONS = dict(top=(0, 0, 510, 338), lid=(514, 0, 510, 308), lid_back=(0, 346, 510, 308),
               page_l1=(518, 346, 215, 233), page_r1=(741, 346, 215, 233), page_l2=(518, 587, 215, 233),
               page_r2=(741, 587, 215, 233))
SWATCHES = {name: (24 + 32 * (k % 12), 880 + 32 * (k // 12)) for k, name in enumerate(COLOURS)}

MADE_UP = ("Kaleidrop (Europe)", "megadrive")

FPS = 30
LENGTH = 240                 # 8 s


def lean():
    return math.radians(LID["lean"])


def lid_point(u, h, w):
    """The model's point u across the lid, h up it from the hinge and w out of its inner face."""
    a = lean()
    y0, z0 = HINGE["y"] - LID["thick"] / 2, HINGE["z"]
    return u, y0 - w * math.cos(a) + h * math.sin(a), z0 + w * math.sin(a) + h * math.cos(a)


def pen_dir():
    """The pen's direction at rest, from its tip to its back end, in plan."""
    (tx, ty), (bx, by) = PEN["tip"], PEN["back"]
    return math.degrees(math.atan2(by - ty, bx - tx))
