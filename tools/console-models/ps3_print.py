"""The PlayStation 3 card's printing (ps3_print.png, ps3_parts.png), for the console theme's model (ps3.py, ps3_pad.py).

Two images, laid out as ps3_layout.REGIONS and PARTS say, each face in millimetres as the model's planar UVs map it. `print`:
the console's two ends (the right one's vents and format marks, the left one's hard disk cover), its back with its sockets, the
lid's light, the patch of it PLAYSTATION 3 is on, the grille along the base's front edge, and swatches. `parts`: the drive's
chrome face with the PlayStation mark, the black shelf with the eject and power marks and SONY, the SIXAXIS's face and buttons,
the disc's label (a made-up game, Odyssey), and swatches. PLAYSTATION 3 is ps3_lettering.svg, SONY and the PlayStation mark
ps2_lettering.svg, DVD and Compact Disc their own files (all from Wikimedia Commons, public domain as text logos); the other
format marks are only words. Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/ps3_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps3_layout as L  # noqa: E402
from n64_print import coverage  # noqa: E402
from ps2_layout import arm  # noqa: E402
from ps2_print import cross_plate, drawn  # noqa: E402
from ps4_print import SYMBOLS, filled, mark, swell, view  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import Region, mix  # noqa: E402
from xbox_print import stamped, swatches  # noqa: E402

LID, SHEEN = (9, 9, 11), (66, 69, 78)
BODY, BACK, HOLE = (42, 43, 46), (40, 41, 44), (7, 7, 8)
CHROME = (190, 193, 200)
TONES = dict(lid=LID, lid_edge=(58, 60, 66), flap=(15, 15, 18), body=(40, 41, 45), body_edge=(66, 68, 73), under=(24, 24, 26), base=(27, 27, 30), gap=(5, 5, 6),
             rubber=(20, 20, 21), dark=(4, 4, 5), groove=(13, 13, 15))
PAD_BODY, PAD_DISC = (80, 82, 88), (70, 72, 78)
PART_TONES = dict(chrome=CHROME, chrome_edge=(202, 205, 211), recess=(120, 122, 127), slot=(12, 12, 13), slot_edge=(60, 61, 64), shelf=(12, 12, 14), unlit=(118, 121, 128),
                  red=(255, 44, 30), green=(56, 255, 120), blue=(60, 130, 255), body=PAD_BODY, shine=(52, 54, 60), key=(116, 120, 131), cap=(108, 112, 122), boot=(50, 52, 57),
                  dark=(8, 8, 9), white=(236, 238, 242), metal=(112, 114, 120), port=(150, 34, 28))
MARK = dict(yellow=(240, 186, 40), green=(44, 160, 130), blue=(64, 130, 200), red=(206, 40, 44))


# ---- The ends --------------------------------------------------------------------------------------------------------------

def outline(d):
    """The lens's outline from the side, d in from its edge: (y, z), from its front edge round over the top."""
    top = [(y, z - d) for y, z in L.arc_points(L.TOP, 1.2 + d, L.LID[1] - d, 40)]
    low = [(y, z + d) for y, z in L.arc_points(L.LOW, L.REAR[0][0] - d, L.NOSE[2][0] + d, 40)]
    return top + [(L.REAR[1][0] - d, L.REAR[1][1]), *low, (d, L.NOSE[1][1])]


def end(region, colour, flipped):
    """An end's print and where a point (y, z) of it is: from the right the front is at the left, from the left at the right."""
    y0, y1, z0, z1 = L.END_VIEW
    reg = filled(region, y1 - y0, z1 - z0, lambda i, j: shade(colour, 0.10 - 0.24 * j))
    return reg, lambda y, z: (y1 - y if flipped else y - y0, z1 - z)


def seam(reg, at):
    (y0, z0), (y1, z1) = L.SEAM
    reg.line([at(y0, z0), at(y1, z1)], (6, 6, 7), 0.8)
    reg.line([at(y0, z0 - 0.7), at(y1, z1 - 0.7)], shade(BODY, 0.25), 0.4)


def right():
    reg, at = end(L.REGIONS["right"], BODY, False)
    frame = [at(*p) for p in outline(1.7)]
    reg.line(frame + frame[:1], shade(BODY, -0.55), 0.5)
    seam(reg, at)
    H = L.HOLES
    for y0, y1, z0 in H["rows"]:
        for k in range(int((y1 - y0) / H["pitch"] + 1.5)):
            y = y0 + H["pitch"] * k
            z, s = z0 + H["rise"] * (y - 55.0), H["size"] / 2
            reg.rect_(*at(y - s, z + s), *at(y + s, z - s), HOLE, 0.3)
    ink = shade(BODY, 0.42)
    on = lambda y: at(y, 51.6 + H["rise"] * (y - 85.0))  # noqa: E731
    for svg, y, size in (("dvd_logo.svg", 99.0, (7.0, 3.6)), ("compact_disc_logo.svg", 123.0, (6.4, 4.2))):
        stamped(reg, coverage(svg, None, 300), on(y), size, ink)
    for word, y, size in (("Blu-ray", 86.0, 3.2), ("SA-CD", 111.0, 2.6), ("DOLBY", 134.0, 2.7), ("DOLBY", 147.0, 2.7), ("dts", 160.0, 4.0), ("Bluetooth", 176.0, 2.8), ("HDMI", 192.0, 4.2)):
        reg.text(word, "arialbd.ttf", size, *on(y), ink)
    return reg


def left():
    reg, at = end(L.REGIONS["left"], BODY, True)
    line, lift = shade(BODY, -0.6), shade(BODY, 0.2)
    top = [at(y, z - 1.7) for y, z in L.arc_points(L.TOP, 3.0, L.LID[1] - 1.5, 40)]
    low = [at(y, z + 1.0) for y, z in L.arc_points(L.LOW, L.NOSE[2][0], L.BASE["back"], 40)]
    reg.line(top, line, 0.6)
    reg.line(low, line, 0.6)
    reg.line([(x, y + 1.9) for x, y in low], line, 0.4)
    (y0, z0), (y1, z1) = L.SEAM
    reg.line([at(0.0, z0 - 1.6), at(y1, z1)], (6, 6, 7), 0.8)
    reg.rect_(*at(205.0, 35.5), *at(89.0, 11.0), None, 1.4, line, 0.6)
    for k in range(3):                                      # what it says on the hard disk's cover, too small to read
        reg.rect_(*at(177.0, 29.6 - 3.4 * k), *at(108.0 + 6.0 * k, 28.2 - 3.4 * k), lift)
    reg.rect_(*at(150.0, 88.0), *at(118.0, 72.0), None, 0.8, shade(BODY, 0.12), 0.4)
    for k in range(8):
        y = 91.5 + 14.6 * k
        reg.rect_(*at(y + 11.4, 4.6), *at(y, 2.4), HOLE, 0.5)
    return reg


# ---- The back ---------------------------------------------------------------------------------------------------------------

def louvres(reg, at, xs, zs, skip=()):
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            if (i, j) not in skip:
                reg.rect_(*at(x, z + 1.5), *at(x + 12.6, z - 1.5), HOLE, 0.4)


def back():
    """The back as seen from behind: a is how far right of the middle that way."""
    a0, a1, z0, z1 = L.BACK_VIEW
    reg, at = view(L.REGIONS["back"], a0, a1, z0, z1, lambda i, j: shade(BACK, 0.06 - 0.12 * j))
    line, ink = shade(BACK, -0.6), (128, 130, 136)
    seam_z = L.REAR[2][1]
    reg.rect_(*at(a0, z1), *at(a1, seam_z + 0.4), (24, 24, 27))
    reg.line([at(a0, seam_z), at(a1, seam_z)], (6, 6, 7), 0.8)
    reg.line([at(a0, 53.4), at(a1, 53.4)], line, 0.4)
    # The base's cover plate, its lower corner stepped where the base is.
    reg.line([at(-113.0, 44.0), at(-111.0, 13.6), at(-79.6, 13.6), at(-77.4, 6.6), at(152.0, 6.6), at(154.0, 47.0)], line, 0.6)
    louvres(reg, at, [-86.6 + 14.3 * k for k in range(6)], [29.4, 24.6, 20.0, 15.2, 10.6], skip=((0, 3), (0, 4)))
    louvres(reg, at, [13.8 + 14.3 * k for k in range(6)], [24.6, 19.8, 15.2, 10.4])
    reg.rect_(*at(-61.6, 40.6), *at(-1.4, 33.0), (222, 223, 226), 0.8)
    for word, a in (("SERIAL:", -52.0), ("CECHA01", -12.0)):
        reg.text(word, "arial.ttf", 2.6, *at(a, 35.6), (110, 111, 115))
    for word, a, z in (("HDMI OUT", 25.6, 46.4), ("LAN", 46.0, 46.4), ("DIGITAL OUT", 68.0, 46.4), ("AV MULTI OUT", 90.0, 46.4), ("(OPTICAL)", 69.0, 29.0),
                       ("AC IN", 114.6, 16.2), ("MAIN POWER", 137.0, 47.6)):
        reg.text(word, "arial.ttf", 2.7, *at(a, z), ink)
    sockets(reg, at)
    return reg


def sockets(reg, at):
    metal, line = (150, 152, 157), (12, 12, 13)
    shape = [(18.6, 42.6), (34.4, 42.6), (34.4, 38.6), (31.8, 36.4), (21.2, 36.4), (18.6, 38.6)]
    reg.poly([at(*p) for p in shape], metal)
    reg.poly([at(26.5 + (a - 26.5) * 0.88, 39.6 + (z - 39.6) * 0.7) for a, z in shape], HOLE)
    for a0, a1, z0, z1 in ((39.6, 58.6, 30.4, 43.4), (63.0, 74.4, 32.0, 42.2), (78.4, 101.8, 33.0, 42.2), (125.2, 149.0, 28.4, 44.0)):
        reg.rect_(*at(a0, z1), *at(a1, z0), None, 0.8, line, 0.6)
    reg.rect_(*at(43.4, 41.2), *at(55.8, 34.0), HOLE)
    reg.rect_(*at(46.4, 34.2), *at(52.8, 31.4), HOLE)
    reg.rect_(*at(65.0, 41.4), *at(72.6, 34.0), (26, 26, 28), 1.0, line, 0.4)
    reg.rect_(*at(81.0, 40.6), *at(99.6, 35.0), HOLE, 0.4, metal, 0.4)
    reg.rect_(*at(84.0, 39.4), *at(97.4, 38.0), (92, 93, 97))
    reg.rect_(*at(128.4, 41.6), *at(146.4, 30.0), (30, 30, 33), 0.6, line, 0.8)
    reg.rect_(*at(131.6, 35.4), *at(132.4, 32.0), (226, 228, 232))
    reg.circle(*at(141.8, 35.6), 1.7, None, (226, 228, 232), 0.5)
    reg.poly([at(*p) for p in ((124.6, 24.6), (149.4, 24.6), (149.4, 12.4), (145.2, 8.2), (128.8, 8.2), (124.6, 12.4))], HOLE)
    for a, z in ((132.6, 22.6), (146.4, 22.6), (138.4, 16.4)):
        reg.rect_(*at(a - 0.9, z + 2.0), *at(a + 0.9, z - 2.0), metal)


# ---- The lid and the grille ----------------------------------------------------------------------------------------------------

def lid_light(x, y):
    """The glossy lid's own colour at a point of it: a window's soft reflection down its far half, strongest at the top as it
    stands, and a fainter one along the strip."""
    edge = 176.0 + 0.10 * x
    window = swell((y - edge) / 16.0) * (1.0 - 0.45 * swell((y - 215.0) / 60.0)) * (0.62 + 0.38 * swell((x + L.HALF) / (2 * L.HALF)))
    near = 0.30 * swell((78.0 - y) / 30.0)
    return mix(LID, SHEEN, min(1.0, 0.72 * window + near))


def lid():
    y0, y1 = L.LID
    return filled(L.REGIONS["top"], 2 * L.HALF, y1 - y0, lambda i, j: lid_light(-L.HALF + 2 * L.HALF * i, y1 - (y1 - y0) * j))


def word():
    """PLAYSTATION 3's patch, read from the back of the lid to its front, its ground the lid's own light there."""
    x0, x1, y0, y1 = L.WORD_VIEW
    reg = filled(L.REGIONS["word"], y1 - y0, x1 - x0, lambda i, j: lid_light(x1 - (x1 - x0) * j, y1 - (y1 - y0) * i))
    x, y = L.WORD["at"]
    stamped(reg, coverage("ps3_lettering.svg", None, 260), (y1 - y, x1 - x), L.WORD["size"], (186, 188, 194))
    return reg


def grille():
    """The base's leaning front edge: two rows of square holes, chrome round its foot and its ends."""
    G, B = L.GRILLE, L.BASE
    w, h = B["right"] - B["left"], math.hypot(B["front"] - B["lean"][0], B["lean"][1])
    reg, at = view(L.REGIONS["grille"], 0.0, w, 0.0, h, lambda i, j: (31, 31, 34))
    for k in range(int(w / G["pitch"])):
        for b in G["rows"]:
            a = 1.6 + G["pitch"] * k
            reg.rect_(*at(a, b + G["high"]), *at(a + G["wide"], b), (4, 4, 5), 0.3)
    reg.rect_(*at(0.0, 0.9), *at(w, 0.0), CHROME)
    for a in (0.0, w - 0.9):
        reg.rect_(*at(a, h), *at(a + 0.9, 0.0), CHROME)
    return reg


# ---- The drive ----------------------------------------------------------------------------------------------------------------

def drive():
    """The drive's chrome face, brightest up by the strip; the mark on it stands upright when the console does."""
    reg, at = view(L.PARTS["drive"], L.FLAP["right"], L.HALF, 0.0, L.SLOPE, lambda i, j: mix((206, 209, 215), (150, 153, 161), swell(j * 1.2 - 0.15)))
    reg.line([at(L.FLAP["right"], 2.7), at(L.HALF, 2.7)], (122, 125, 132), 0.35)
    x, b = L.MARK["at"]
    w, h = L.MARK["size"]
    wide = max(px for name in MARK for px in [drawn([name], 100).width])
    for name, colour in MARK.items():
        ink = Image.new("L", (wide * 6, 600), 0)
        ink.paste(drawn([name]), (0, 0))
        turned = ink.rotate(-90, expand=True)
        stamped(reg, turned, (at(x, b)[0] - 0.35, at(x, b)[1] + 0.35), (w, h), (96, 98, 104), 0.4)
        stamped(reg, turned, at(x, b), (w, h), colour)
    return reg


def shelf():
    """The black shelf in front of the drive, its chrome face reflected along the back of it."""
    y0, y1 = L.NOSE[0][0], L.FOOT[0]
    reg, at = view(L.PARTS["shelf"], L.FLAP["right"], L.HALF, y0, y1, lambda i, j: mix((11, 11, 13), (74, 77, 84), swell(1.0 - 2.1 * j) * 0.9))
    ink = (224, 226, 231)
    x, y = L.EJECT
    peak = [(x, y + 3.6), (x + 3.0, y + 0.2), (x - 3.0, y + 0.2)]
    reg.line([at(*p) for p in peak + peak[:2]], ink, 0.55)
    reg.rect_(*at(x - 3.0, y - 0.8), *at(x + 3.0, y - 2.7), None, 0.0, ink, 0.5)
    x, y = L.POWER
    reg.line([at(x - 8.9, y + 2.8), at(x - 8.9, y - 2.8)], ink, 0.6)
    reg.line([at(x - 4.4, y + 2.8), at(x - 6.6, y - 2.8)], ink, 0.6)
    cx, cy = at(x, y - 0.3)
    reg.draw.arc(reg.box(cx - 2.6, cy - 2.6, cx + 2.6, cy + 2.6), -60, 240, fill=ink, width=reg.width(0.6))
    reg.line([at(x, y + 3.4), at(x, y + 0.2)], ink, 0.6)
    along, tall = L.SONY["size"]
    stamped(reg, drawn(["sony"]).rotate(-90, expand=True), at(*L.SONY["at"]), (tall, along), (150, 153, 160))
    return reg


# ---- The SIXAXIS and the disc ---------------------------------------------------------------------------------------------------

def pad_face():
    """The SIXAXIS from above. Its light is the model's (ps3_layout.glow), so this is its plastic's own colour."""
    x0, x1, y0, y1 = L.PAD_VIEW
    P = L.PAD
    reg = Region(L.PARTS["face"], x1 - x0, y1 - y0, PAD_BODY)
    at = lambda x, y: (x - x0, y1 - y)  # noqa: E731
    line, edge, ink = shade(PAD_DISC, -0.5), shade(PAD_DISC, 0.22), (206, 208, 214)
    for side in (-1, 1):
        x = side * P["disc"]
        reg.circle(*at(x, 0.0), P["disc_r"], PAD_DISC)
        for dx, tone in ((0.35, edge), (0.0, line)):
            reg.line([at(u + dx, v - dx) for u, v in cross_plate(x, 20.4, 7.4)], tone, 0.5)
        for c, s in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            if side > 0:
                reg.circle(*at(x + P["button"] * c, P["button"] * s), P["button_r"] + 0.8, (10, 10, 11))
            else:
                reg.poly([at(x + u * s + v * c, -u * c + v * s) for u, v in arm(0.8)], (10, 10, 11))
                reg.line([at(x + u * s + v * c, -u * c + v * s) for u, v in ((-1.9, 15.6), (0.0, 17.6), (1.9, 15.6))], line, 0.4)
        reg.circle(*at(side * P["stick"][0], P["stick"][1]), P["bowl_r"] + 0.4, (12, 12, 13))
    x, y, w = P["sony"]
    stamped(reg, drawn(["sony"]), at(x, y), (w, w / 5.69), (176, 179, 186))
    for name in ("select", "start"):
        x, y, w, h = P[name]
        reg.text(name.upper(), "arialbd.ttf", 2.9, *at(x, P["words"]), ink)
        shape = [(x - w / 2 - 0.8, y - h / 2 - 0.8), (x + w / 2 + 1.2, y), (x - w / 2 - 0.8, y + h / 2 + 0.8)] if name == "start" else \
            [(x - w / 2 - 0.7, y - h / 2 - 0.7), (x + w / 2 + 0.7, y - h / 2 - 0.7), (x + w / 2 + 0.7, y + h / 2 + 0.7), (x - w / 2 - 0.7, y + h / 2 + 0.7)]
        reg.poly([at(*p) for p in shape], (10, 10, 11))
    reg.circle(*at(*P["ps"]), P["ps_r"] + 0.7, (16, 16, 18))
    return reg


def button(name):
    r = L.PAD["button_r"]
    reg = Region(L.PARTS[name], 2 * r, 2 * r, PART_TONES["shine"])
    ink, w, at = SYMBOLS[name], 0.72, lambda u, v: (r + u, r - v)
    if name == "circle":
        reg.circle(*at(0, 0), 3.5, None, ink, w)
        return reg
    lines = dict(triangle=[[(0.0, 3.6), (3.5, -2.3), (-3.5, -2.3), (0.0, 3.6), (3.5, -2.3)]], cross=[[(-3.0, -3.0), (3.0, 3.0)], [(-3.0, 3.0), (3.0, -3.0)]],
                 square=[[(-2.9, -2.9), (2.9, -2.9), (2.9, 2.9), (-2.9, 2.9), (-2.9, -2.9), (2.9, -2.9)]])[name]
    for points in lines:
        reg.draw.line([reg.p(*at(*p)) for p in points], fill=ink, width=reg.width(w), joint="curve")
    return reg


def ps_button():
    r = L.PAD["ps_r"]
    reg = Region(L.PARTS["ps"], 2 * r, 2 * r, (66, 68, 74))
    stamped(reg, mark(), (r, r), (7.4, 5.8), (240, 241, 245))
    return reg


def disc():
    """The Blu-ray's label, the art over it all but its hub, PLAYSTATION 3 in a band down its left side."""
    dm = L.DISC["diameter"]
    c = dm / 2
    reg = Region(L.PARTS["disc"], dm, dm, (20, 20, 24))
    art = space((600, 600)).convert("RGB")
    ship(ImageDraw.Draw(art), 200, 330, 4.0, "#FFFFFF", "#FFB23C")
    whole = Image.new("L", reg.img.size, 0)
    ImageDraw.Draw(whole).ellipse(reg.box(2.0, 2.0, dm - 2.0, dm - 2.0), fill=255)
    reg.img.paste(art.resize(reg.img.size, Image.LANCZOS).convert("RGBA"), (0, 0), whole)
    band = Image.new("L", reg.img.size, 0)
    ImageDraw.Draw(band).rectangle(reg.box(0.0, 0.0, 22.0, dm), fill=255)
    reg.img.paste((16, 16, 19, 255), (0, 0), ImageChops.darker(band, whole))
    stamped(reg, coverage("ps3_lettering.svg", None, 200).rotate(90, expand=True), (13.0, c), (2.4, 62.0), (232, 234, 238))
    reg.circle(c, c, 21.0, (176, 180, 186), outline=(150, 150, 156), width=0.4)
    reg.text("ODYSSEY", "ariblk.ttf", 10.0, c + 6.0, c - 36.0, (255, 214, 70))
    reg.circle(c, c, 7.5, (40, 40, 44))
    return reg


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, regions, places, tones in (("print", [right(), back(), left(), lid(), word(), grille()], L.SWATCHES, TONES),
                                         ("parts", [drive(), shelf(), pad_face(), ps_button(), disc()] + [button(b) for b in SYMBOLS], L.PART_SWATCHES, PART_TONES)):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), (12, 12, 13))
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        path = os.path.join(out, f"ps3_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
