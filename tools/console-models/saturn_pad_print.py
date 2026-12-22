"""The Saturn card's controller from above, for saturn_print.py's `media` image: the European one's glossy plate with
the planet and SEGA SATURN, SEGA in front of it, START and the buttons' letters moulded; or Japan's, white, with SEGA in
its frame, its D-pad's cross, and its coloured buttons. The measurements are saturn_layout.PAD's.
"""

import math

import saturn_layout as L
from dreamcast_print import mask, moulded, shade, soft, stamp
from saturn_print import INK, cropped, sega
from windows_pc_print import Region

LETTERS = "BOOKOSB.TTF"
P = L.PAD


def tones():
    """Its plain colours, by the names of saturn_layout.PAD_SPOTS."""
    if L.KIND == "saturn":
        return dict(case=(39, 39, 42), shoulder=(100, 104, 108), black=(8, 8, 9), button=(30, 30, 33), dpad=(24, 24, 27),
                    a=(30, 30, 33), b=(30, 30, 33), c=(30, 30, 33), accent=(38, 38, 41), plate=(21, 21, 25))
    return dict(case=(210, 211, 207), shoulder=(210, 211, 207), black=(96, 98, 98), button=(150, 154, 159),
                dpad=(84, 88, 93), a=(20, 146, 100), b=(240, 196, 36), c=(36, 88, 196), accent=(178, 44, 104),
                plate=(212, 213, 209))


def at(x, y):
    return x - L.PAD_VIEW[0], L.PAD_VIEW[3] - y


def letters(reg, colours):
    """A, B, C and X, Y, Z on their buttons."""
    for names, places, r in (("abc", P["abc"], P["abc_r"]), ("xyz", P["xyz"], P["xyz_r"])):
        for name, (x, y) in zip(names, places):
            tone = colours.get(name, colours["button"])
            reg.circle(*at(x, y), r + 0.9, shade(colours["plate"], -0.7 if L.KIND == "saturn" else -0.35))
            reg.circle(*at(x, y), r + 0.2, tone)
            size = P["letter"] * (1.0 if r > 6 else 0.86)
            d = size * 0.05
            reg.text(name.upper(), LETTERS, size, *at(x + d, y - d), shade(tone, 0.5))
            reg.text(name.upper(), LETTERS, size, *at(x, y), shade(tone, -0.45))


def dpad_marks(reg, colours):
    """The D-pad's dish; on Japan's, its disc, its cross and the arrows between."""
    (x, y), r, wide = P["dpad"]
    if P["pips"]:
        reg.circle(*at(x, y), wide * 0.74, (10, 10, 12))
        return
    soft(reg, [at(x + wide * math.cos(math.radians(a)), y + wide * math.sin(math.radians(a))) for a in range(0, 361, 6)],
         0.6, shade(colours["plate"], -0.18), 0.4, 150)
    reg.circle(*at(x, y), r + 1.0, shade(colours["plate"], -0.55))
    reg.circle(*at(x, y), r, colours["dpad"])
    for a in range(45, 360, 90):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        tip, base = 0.8 * r, 0.62 * r
        reg.poly([at(x + c * tip, y + s * tip), at(x + c * base - s * 1.1, y + s * base + c * 1.1),
                  at(x + c * base + s * 1.1, y + s * base - c * 1.1)], shade(colours["dpad"], 0.3))
    reg.circle(*at(x, y), 2.2, shade(colours["dpad"], -0.18))


def european(reg, colours):
    """The plate, L and R, the hollow, the names."""
    dark = shade(colours["case"], -0.7)
    for s in (-1, 1):
        reach = [(s * x, y) for x, y in P["shoulder"]] + [(-s * 70.0, 44.0), (-s * 46.0, 64.0), (-s * 23.4, 66.0)]
        reg.poly([at(x, y) for x, y in reach], colours["shoulder"])
        for a, b in (P["shoulder"][:2], P["shoulder"][-2:]):
            reg.line([at(s * a[0], a[1]), at(s * b[0], b[1])], dark, 0.7)
    plate = [at(x, y) for x, y in L.rounded_off(L.mirrored(P["plate"]), 3)]
    reg.poly(plate, colours["plate"])
    reg.line(plate + plate[:1], dark, 0.8)
    (x, y), r = P["hollow"]
    reg.circle(*at(x, y), r - 1.8, shade(colours["plate"], -0.12))
    logo = mask("saturn_logo.svg", 900)
    planet, name = cropped(logo, 0.0, 0.21), cropped(logo, 0.21, 1.0)
    (px, py), tall = P["planet"]
    stamp(reg, planet, *at(px, py), tall, INK)
    (nx, ny), wide = P["name"]
    stamp(reg, name, *at(nx, ny), wide * name.height / name.width, INK)


def japanese(reg, colours):
    """The line round its plate and SEGA's frame."""
    line = shade(colours["case"], -0.16)
    left = P["plate"]
    reg.line([at(x, y) for x, y in left[::-1] + [(-x, y) for x, y in left[1:]]], line, 0.5)
    frame = [(-14.0, 23.6), (-11.4, 36.0), (11.4, 36.0), (14.0, 23.6)]
    reg.line([at(x, y) for x, y in frame], line, 0.45)


def pad():
    colours = tones()
    x0, x1, y0, y1 = L.PAD_VIEW
    reg = Region(L.MEDIA["pad"], x1 - x0, y1 - y0, colours["case"])
    (european if L.KIND == "saturn" else japanese)(reg, colours)
    dpad_marks(reg, colours)
    letters(reg, colours)
    (x, y), (w, h), _ = P["start"]
    reg.rect_(*at(x - w / 2 + 0.6, y + h / 2 - 0.6), *at(x + w / 2 - 0.6, y - h / 2 + 0.6),
              shade(colours["plate"], -0.6 if L.KIND == "saturn" else -0.14), r=h / 2 - 0.8)
    word = shade(colours["plate"], 1.1 if L.KIND == "saturn" else 0.0)
    moulded(reg, "START", 2.9, *at(x, P["word"]), word, "arialbi.ttf")
    (sx, sy), wide = P["sega"]
    logo = sega()
    stamp(reg, logo, *at(sx, sy), wide * logo.height / logo.width, INK if L.KIND == "saturn" else (66, 72, 80))
    for name, (sx, sy) in L.PAD_SPOTS.items():
        reg.rect_(*at(sx - 3.6, sy + 3.6), *at(sx + 3.6, sy - 3.6), colours[name])
    return reg
