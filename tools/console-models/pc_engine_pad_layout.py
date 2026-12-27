"""The PC Engine pad's measurements, for pc_engine_pad.py (which builds it) and pc_engine_pad_print.py (which draws its
face). Plain Python: Blender's Python imports it too.

The PI-PD001 (1987), and the pads after it in the same shell with turbo switches (the SuperGrafx's PI-PD6). Millimetres: x from
its middle, y up its face, z from the table. The face is off Evan-Amos's photograph of the PC Engine with its pad (Wikimedia
Commons, public domain), flattened by its round parts; the heights are from that and his photograph of the SuperGrafx's pad; the
size is from a photograph of a console and a pad on one table, by the console's 140 mm.
"""

import math

HALF, FRONT, BACK, BOW = 72.0, -27.0, 28.6, 4.6   # half its width, its front edge, its back one at the corners, how far that bows
TOP, SEAM = 21.0, 9.0                              # the face; the gap between its halves
CORNER = 6.0
EDGE = ((9.5, 0.0), (15.5, 0.35), (18.4, 1.1), (20.2, 2.5), (TOP, 4.8))   # its upper half's section: (z, how far in)
UNDER = ((0.0, 3.6), (0.7, 1.9), (2.4, 0.8), (8.5, 0.0))
VIEW = (-74.0, 74.0, -30.0, 38.0)                  # what the face's print covers: x0, x1, y0, y1

PLATE = dict(x=58.5, y=(-22.7, 23.7), r=3.0)       # the grey plate
HUMP = dict(half=20.1, y=(17.4, 37.0), top=24.4, low=4.0, clear=5.8)   # the cable's: a half round and its sides, the plate's gap
DPAD = dict(at=(-48.4, -7.4), well=13.0, disc=12.0, half=3.4, reach=11.6, dimple=3.0, gap=14.7, arc=(16.8, 17.9, -53.0, 118.0))
BUTTONS = dict(ii=(34.7, -12.7), i=(50.8, -12.7), r=5.6, well=6.0, ring=6.7, red=8.5, bulge=9.9)
PILLS = dict(select=(-7.9, -12.7), run=(8.6, -12.7), size=(10.0, 4.2), well=(10.6, 4.8), ring=(12.0, 6.2))
CABLE = dict(r=2.4, z=13.0)

COLOURS = dict(shell="#DAD9D5", plate="#605E60", ink="#D9463C", button="#7B7B7D", cross="#747577", pill="#3A3A3C", ring="#EDECE8",
               well="#1B1B1C", cable="#1F1F21", hem="#8A8984")


def outline(inset=0.0, steps=5):
    """The shell from above, anticlockwise from its front left, inset all round: its front straight, its back bowed."""
    r = max(0.6, CORNER - inset * 0.7)
    x, y0 = HALF - inset, FRONT + inset
    back = lambda a: BACK - inset + BOW * (1 - (a / HALF) ** 2)  # noqa: E731
    turn = lambda cx, cy, a0: [(cx + r * math.cos(math.radians(a0 + 90 * k / steps)),  # noqa: E731
                                cy + r * math.sin(math.radians(a0 + 90 * k / steps))) for k in range(steps + 1)]
    points = turn(-x + r, y0 + r, 180) + [(a, y0) for a in (-40.0, -20.0, 0.0, 20.0, 40.0)] + turn(x - r, y0 + r, 270)
    points += turn(x - r, back(x - r) - r, 0)
    points += [(a, back(a)) for a in (54.0, 40.0, 26.0, 13.0, 0.0, -13.0, -26.0, -40.0, -54.0)]
    return points + turn(-x + r, back(x - r) - r, 90)


def hump(grow=0.0, steps=16):
    """The cable's hump from above, anticlockwise from its back left, grown all round."""
    h, (y0, y1) = HUMP["half"] + grow, HUMP["y"]
    return [(-h, y1)] + [(-h * math.cos(math.pi * k / steps), y0 - h * math.sin(math.pi * k / steps))
                         for k in range(steps + 1)] + [(h, y1)]


def pill(size, at=(0.0, 0.0), steps=5):
    w, h = size
    r, a = h / 2, (w - h) / 2
    return [(at[0] + s * a + r * math.cos(math.radians(b + 180 * k / steps)), at[1] + r * math.sin(math.radians(b + 180 * k / steps)))
            for s, b in ((1, -90), (-1, 90)) for k in range(steps + 1)]


def round_(at, r, count=28):
    return [(at[0] + r * math.cos(2 * math.pi * k / count), at[1] + r * math.sin(2 * math.pi * k / count)) for k in range(count)]
