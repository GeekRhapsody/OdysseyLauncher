"""The PlayStation 5 card's printing (ps5_print.png, ps5_parts.png), for the console theme's model (ps5.py, ps5_pad.py).

Two images, laid out as ps5_layout.REGIONS and PARTS say, each face in millimetres as the model's planar UVs map it. `print`: the
core's glossy front (a soft reflection down it, the USB ports, the eject and power buttons and their marks), the louvres beside
it, the ribbed back with its ports, the PlayStation mark as it is cut through the left panel, SONY as it is moulded inside the
right one, the lights' glow in blue and in white, and swatches. `parts`: the DualSense's face, its buttons, the disc's label (a
made-up game, Odyssey), and swatches. SONY and the PlayStation mark are ps2_lettering.svg (Wikimedia Commons, public domain as
text logos), PS5 ps5_logo.svg (the same). Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/ps5_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps5_layout as L  # noqa: E402
from ps2_print import drawn  # noqa: E402
from ps4_print import disc, filled, mark, swell  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import Region, mix  # noqa: E402
from xbox_print import stamped, swatches  # noqa: E402

WHITE = (224, 226, 231)                          # the panels' plastic, before the light the model bakes in
GLOSS, SHEEN = (9, 9, 12), (60, 63, 71)
MATTE, SLIT = (38, 39, 44), (7, 7, 9)
BLUE, LAMP = (46, 96, 255), (244, 248, 255)
GLOWS = dict(blue_low=(BLUE, 0.4), blue=(BLUE, 1.0), white_low=(LAMP, 0.4), white=(LAMP, 1.0))
TONES = dict(panel=WHITE, rim=(236, 238, 242), inside=(206, 208, 214), gloss=GLOSS, gloss_top=(34, 36, 41), wall=(15, 15, 18), dark=(5, 5, 6), stand=(46, 47, 53), groove=(14, 14, 16),
             trough=(214, 216, 221))
BODY, BLACK = (224, 226, 231), (62, 64, 71)
CLEAR = (188, 191, 199)
PART_TONES = dict(body=BODY, black=BLACK, key=CLEAR, cap=(44, 45, 51), cap_top=(56, 58, 64), dark=(12, 12, 14), shoulder=(56, 58, 64), unlit=(196, 199, 206), blue=BLUE, white=LAMP,
                  metal=(170, 172, 178), bowl=(10, 10, 12))
INK = (128, 131, 140)


# ---- The console -----------------------------------------------------------------------------------------------------------------

def gloss_light(i, j):
    """The gloss from its foot up: nearly black, a room's soft light where it curves over the top and a little at its foot."""
    top = swell(1.0 - abs(j - 0.075) / 0.105)
    foot = 0.34 * swell((j - 0.885) / 0.03) * swell((0.985 - j) / 0.03)
    across = 1.0 - 0.45 * abs(2 * i - 1) ** 2
    return mix(GLOSS, SHEEN, min(1.0, (0.10 * (1 - i) + 0.95 * top) * across + foot))


def band():
    """The gloss's front: across from its middle, down from L.BAND's height."""
    wide, high = L.BAND
    reg = filled(L.REGIONS["band"], wide, high, gloss_light)
    at = lambda x, z: (x + wide / 2, high - z)  # noqa: E731
    line, faint = (150, 152, 158), (104, 106, 114)
    for name, corner in (("a", 0.7), ("c", 1.7)):
        z, w, h = L.USB[name]
        reg.rect_(*at(-w / 2, z + h / 2), *at(w / 2, z - h / 2), line, corner)
        reg.rect_(*at(-w / 2 + 0.55, z + h / 2 - 0.55), *at(w / 2 - 0.55, z - h / 2 + 0.55), (3, 3, 4), corner * 0.7)
        reg.rect_(*at(-0.95 if name == "a" else -0.4, z + h / 2 - 1.6), *at(0.5 if name == "a" else 0.4, z - h / 2 + 1.6), (92, 94, 100))
    M = L.MARKS
    z = M["bolt"]
    reg.poly([at(x, z + v) for x, v in ((0.5, 2.0), (-1.0, -0.3), (-0.1, -0.3), (-0.5, -2.0), (1.0, 0.3), (0.1, 0.3))], faint)
    reg.line([at(0.0, M["speed"] + 2.6), at(0.0, M["speed"] - 2.6)], faint, 0.4)
    reg.line([at(-0.9, M["speed"] - 0.4), at(-0.9, M["speed"] + 1.0), at(0.0, M["speed"] + 1.8)], faint, 0.35)
    for name in ("eject_bar", "power_bar"):
        z0, z1 = M[name]
        w = 0.55 if name == "eject_bar" else 0.8
        reg.rect_(*at(-w, z1), *at(w, z0), (104, 107, 115), w)
        reg.rect_(*at(-w + 0.3, z1 - 0.3), *at(w, z0 + 0.2), (24, 25, 29), w * 0.7)
    z = M["eject"]
    reg.poly([at(-1.15, z), at(0.0, z + 1.5), at(1.15, z)], faint)
    reg.rect_(*at(-1.15, z - 0.45), *at(1.15, z - 1.0), faint)
    x, y = at(0.0, M["power"])
    reg.draw.arc(reg.box(x - 1.4, y - 1.4, x + 1.4, y + 1.4), -60, 240, fill=faint, width=reg.width(0.4))
    reg.line([(x, y - 1.8), (x, y - 0.1)], faint, 0.4)
    return reg


def louvre():
    """The louvres beside the gloss: thin blades rising to it, lost in the dark where the gap closes. Across from the gloss."""
    reg = Region(L.REGIONS["louvre"], 22.0, L.BAND[1], SLIT)
    for k in range(60):
        z = L.RIBS["low"] + L.RIBS["pitch"] * k
        if z > L.BAND[1] + 20:
            break
        light = swell((z - L.RIBS["low"] + 10) / 90.0)
        curve = [(x, L.BAND[1] - (z - 0.62 * x - 0.024 * x * x)) for x in range(0, 23, 2)]
        reg.line([(x, y + 1.0) for x, y in curve], mix(SLIT, MATTE, 0.75 * light), 2.2)
        reg.line(curve, mix(SLIT, (150, 153, 162), light), 0.8)
    return reg


def back():
    """The back as seen from behind: two rows of ribs either side of a bar, the ports let into it below."""
    wide, high = 90.0, L.CORE["top"]
    reg = Region(L.REGIONS["back"], wide, high, (13, 13, 15))
    at = lambda x, z: (45.0 - x, high - z)  # noqa: E731
    rib, edge = (44, 45, 51), (74, 76, 84)
    z = 14.0
    while z < 322.0:
        reg.rect_(*at(46, z + 1.1), *at(-46, z - 1.1), rib)
        reg.rect_(*at(46, z + 1.1), *at(-46, z + 0.5), edge)
        z += 9.6
    reg.rect_(*at(46, 13.0), *at(-46, 0.0), (42, 43, 49))
    reg.rect_(*at(4.2, 322.0), *at(-4.8, 170.0), (50, 51, 57))
    reg.rect_(*at(46, high), *at(-46, 322.0), (46, 47, 53))
    reg.rect_(*at(12.5, 171.0), *at(-8.0, 13.0), (50, 51, 57))
    reg.rect_(*at(12.5, 171.0), *at(-8.0, 170.2), (24, 24, 27))
    P, metal, hole = L.PORTS, (150, 152, 158), (6, 6, 7)
    x, z = P["ac"]
    reg.rect_(*at(x + 6.0, z + 10.4), *at(x - 6.0, z - 10.4), (30, 31, 35), 0.8)
    for way in (-1, 1):
        reg.circle(*at(x, z + way * 4.3), 4.0, hole)
        reg.circle(*at(x, z + way * 4.3), 1.2, metal)
    x, z = P["hdmi"]
    reg.rect_(*at(x + 2.8, z + 7.6), *at(x - 2.8, z - 7.6), metal, 1.0)
    reg.rect_(*at(x + 2.2, z + 7.0), *at(x - 2.2, z - 7.0), hole, 0.8)
    x, z = P["lan"]
    reg.rect_(*at(x + 5.6, z + 7.4), *at(x - 5.6, z - 7.4), metal, 0.5)
    reg.rect_(*at(x + 5.0, z + 6.8), *at(x - 4.6, z - 6.8), hole)
    for x, z in P["usb"]:
        reg.rect_(*at(x + 3.1, z + 7.2), *at(x - 3.1, z - 7.2), metal, 0.6)
        reg.rect_(*at(x + 2.5, z + 6.6), *at(x - 2.5, z - 6.6), hole)
        reg.rect_(*at(x - 0.1, z + 5.8), *at(x - 1.9, z - 5.8), (40, 92, 206))
    x, z = P["lock"]
    reg.rect_(*at(x + 1.7, z + 3.7), *at(x - 1.7, z - 3.7), hole, 0.8)
    return reg


def cut_mark():
    """The PlayStation mark cut through the panel, the dark behind it."""
    w = L.LOGO["size"] * 1.25
    reg = Region(L.REGIONS["mark"], w, w, WHITE)
    ink = mark()
    high = L.LOGO["size"] * ink.height / ink.width
    stamped(reg, ink, (w / 2 + 0.25, w / 2 + 0.3), (L.LOGO["size"], high), (238, 240, 244))
    stamped(reg, ink, (w / 2, w / 2), (L.LOGO["size"], high), (26, 27, 31))
    return reg


def moulded_sony():
    long = L.SONY["z"][1] - L.SONY["z"][0]
    reg = Region(L.REGIONS["sony"], long, 8.4, TONES["inside"])
    ink = drawn(["sony"])
    wide = 4.0 * ink.width / ink.height
    stamped(reg, ink, (long / 2 + 0.12, 4.35), (wide, 4.0), (226, 228, 232))
    stamped(reg, ink, (long / 2, 4.2), (wide, 4.0), (150, 152, 160))
    return reg


def glow(name, colour, strength):
    """What the lit strips throw: across, the strip itself, the louvres and the panel's inner face, out from the core; down, from
    the top's curve to where it fades."""
    line, side = L.LIGHT["line"], L.LIGHT["side"]

    def light(i, j):
        k = L.fading(j) * strength
        if i < line + 0.02:
            return mix(SLIT, colour, k)
        if i < side:
            return mix(SLIT, colour, k * 0.6 * (1.0 - (i - line) / (side - line)) ** 1.3)
        return mix(TONES["inside"], colour, k * L.spreading((i - side) / (1 - side)))
    return filled(L.REGIONS[name], 1.0, 1.0, light)


# ---- The DualSense and the disc -----------------------------------------------------------------------------------------------------

def pad_face():
    """The DualSense from above. Its light is the model's (ps5_layout.plastic), so this is its plastic's own colour."""
    x0, x1, y0, y1 = L.PAD_VIEW
    P = L.PAD
    reg = Region(L.PARTS["face"], x1 - x0, y1 - y0, BODY)
    at = lambda x, y: (x - x0, y1 - y)  # noqa: E731
    seam = [tuple(a + (b - a) * t for a, b in zip(p, q)) for p, q in zip(L.SEAM, L.SEAM[1:]) for t in (0.0, 0.5)] + [L.SEAM[-1]]
    middle = [(-x, y) for x, y in reversed(seam)] + seam
    reg.poly([at(*p) for p in [*middle, (56.0, y0), (-56.0, y0)]], BLACK)
    for way in (-1, 1):
        reg.line([at(way * x, y) for x, y in seam], (20, 20, 23), 0.55)
    rows = L.touch_rows(P["gap"] + 0.5)
    reg.poly([at(*p) for p in [(-x, y) for y, x in reversed(rows)] + [(x, y) for y, x in rows]], (20, 20, 23))
    d = P["disc"]
    for turn in range(4):                                   # the clear keys, a dark line round each, and their arrows
        c, s = (1, 0, -1, 0)[turn], (0, 1, 0, -1)[turn]
        place = lambda u, v: at(-d + u * c - v * s, u * s + v * c)  # noqa: E731, B023
        reg.poly([place(*p) for p in L.key_shape(0.7)], (104, 107, 115))
        reg.poly([place(*p) for p in L.key_shape(-0.1)], CLEAR)
        reg.poly([place(*p) for p in L.key_shape(-1.0)], shade(CLEAR, 0.34))
        reg.poly([place(u, v) for u, v in ((10.0, 0.0), (8.1, -1.45), (8.1, 1.45))], INK)
    b = P["button"]
    for u, v in ((0, b), (b, 0), (0, -b), (-b, 0)):
        reg.circle(*at(d + u, v), P["button_r"] + 0.6, (118, 121, 130))
    y, step, row, hole = P["speaker"]
    for n, up in ((5, row / 2), (4, -row / 2)):
        for k in range(n):
            reg.circle(*at((k - (n - 1) / 2) * step, y + up), hole, (8, 8, 10))
    ink = mark()
    w = P["ps_size"]
    h = w * ink.height / ink.width
    for dx, dy, tone in ((0.0, 0.0, (150, 153, 162)), (0.22, -0.26, (8, 8, 10))):
        x, y = at(*P["ps"])
        stamped(reg, ink, (x + dx, y - dy), (w, h), tone)
    x, y = at(*P["mic"])
    reg.rect_(x - 1.1, y - 0.35, x + 1.1, y + 0.35, (6, 6, 8), 0.3)
    (px, py), (w, h) = P["pill"], P["small"]
    for way in (-1, 1):
        x, y = at(way * px, py)
        a = math.radians(-P["lean"] * way)
        turned = lambda u, v, x=x, y=y, a=a: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))  # noqa: E731
        reg.line([turned(0, -h / 2 + w / 2), turned(0, h / 2 - w / 2)], (118, 121, 130), w + 0.9)
        for k in (-1, 0, 1):                                # three rays over Create, three lines over Options
            marks = [turned(0.9 * k, -h / 2 - 1.3), turned(1.5 * k, -h / 2 - 2.7)] if way < 0 else [turned(-1.2, -h / 2 - 1.9 + 0.75 * k), turned(1.2, -h / 2 - 1.9 + 0.75 * k)]
            reg.line(marks, INK, 0.3)
    return reg


def button(name):
    r = L.PAD["button_r"]
    reg = Region(L.PARTS[name], 2 * r, 2 * r, CLEAR)
    reg.circle(r, r, r * 0.80, shade(CLEAR, 0.36))
    w, at = 0.62, lambda u, v: (r + u, r - v)
    if name == "circle":
        reg.circle(*at(0, 0), 2.9, None, INK, w)
        return reg
    lines = dict(triangle=[[(0.0, 2.9), (2.9, -1.9), (-2.9, -1.9), (0.0, 2.9), (2.9, -1.9)]], cross=[[(-2.4, -2.4), (2.4, 2.4)], [(-2.4, 2.4), (2.4, -2.4)]],
                 square=[[(-2.3, -2.3), (2.3, -2.3), (2.3, 2.3), (-2.3, 2.3), (-2.3, -2.3), (2.3, -2.3)]])[name]
    for points in lines:
        reg.draw.line([reg.p(*at(*p)) for p in points], fill=INK, width=reg.width(w), joint="curve")
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    sheets = dict(print=((band(), louvre(), back(), cut_mark(), moulded_sony(), *(glow(name, *of) for name, of in GLOWS.items())), L.SWATCHES, TONES),
                  parts=((pad_face(), *(button(n) for n in ("triangle", "circle", "cross", "square")), disc(L.PARTS["disc"], "ps5_logo.svg", (14.0, 3.2))), L.PART_SWATCHES, PART_TONES))
    for name, (regions, places, tones) in sheets.items():
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), (20, 20, 22))
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        path = os.path.join(out, f"ps5_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
