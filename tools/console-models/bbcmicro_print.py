"""The BBC Micro card's printing (tools/console-models/bbcmicro.py builds the card; bbcmicro_layout.py has the measurements and
where each part is in the atlas).

Writes two images into a folder:
- bbcmicro_print.png: the keyboard from above (the black plate, each key with its legend, the three lights and their labels, the
  clear strip with the speaker's grille, BRITISH BROADCASTING CORPORATION MICROCOMPUTER SYSTEM and the owl), the computer's side with
  its seam and its back with its sockets; the Viglen's front; the Cub's bezel, its badge and its side; the floppy's two sides;
  swatches. The legends, the labels and the strip's words are the real ones (bbcmicro_lettering.svg); the owl is drawn dot by dot
  from the photographs.
- bbcmicro_screen.png: the Cub's glass with the banner on it, the still of the model's `video` material and the first frame of its
  video (bbcmicro_screens.py draws it).

`game`, `mode7` and `title` drew this card's screens until 2026-12-28 and the Acorn Electron's until 2026-12-29; no card uses them
now. Run this with the system Python (Pillow, numpy):

    python tools/console-models/bbcmicro_print.py <out folder>
"""

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bbcmicro_layout as L  # noqa: E402
import bbcmicro_screens as S  # noqa: E402
from atari7800_print import margin  # noqa: E402
from psp_print import ship  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
# Mode 2's and Mode 7's eight colours.
COLOURS = dict(black=(0, 0, 0), red=(255, 0, 0), green=(0, 255, 0), yellow=(255, 255, 0), blue=(0, 0, 255),
               magenta=(255, 0, 255), cyan=(0, 255, 255), white=(255, 255, 255))


# ---- The first cards' screens ----------------------------------------------------------------------------------------

def mode7(cells, sixels=None):
    """A Mode 7 screen: 40 x 25 cells of (row, column, text, colour, double); sixels (x, y, colour) on its 80 x 75
    block grid."""
    w, h = 480, 360
    cw, ch = w / 40, h / 25
    img = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(img)
    for x, y, colour in sixels or []:
        d.rectangle([x * cw / 2, y * ch / 3, (x + 1) * cw / 2 - 1, (y + 1) * ch / 3 - 1], fill=COLOURS[colour])
    font = ImageFont.truetype(FONTS + "consolab.ttf", round(ch * 0.95))
    for row, col, text, colour, double in cells:
        if double:
            layer = Image.new("L", (round(cw * len(text)), round(ch)), 0)
            ImageDraw.Draw(layer).text((0, 0), text, font=font, fill=255)
            layer = layer.resize((layer.width, round(ch * 2)), Image.NEAREST)
            img.paste(COLOURS[colour], (round(col * cw), round(row * ch)), layer)
        else:
            d.text((col * cw, row * ch), text, font=font, fill=COLOURS[colour])
    return img


BLOCK_FONT = {   # 5 x 7, for teletext's block-graphics titles
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
}


def title():
    sixels = []
    word = "ODYSSEY"
    x0 = (80 - (len(word) * 6 - 1)) // 2
    for k, letter in enumerate(word):                           # the title in block graphics
        for j, row in enumerate(BLOCK_FONT[letter]):
            for i, bit in enumerate(row):
                if bit == "#":
                    sixels.append((x0 + k * 6 + i, 5 + j, "yellow"))
    cx, cy, r = 52, 44, 12
    for y in range(75):
        for x in range(80):
            dx, dy = (x - cx) / r, (y - cy) / (r * 1.0)
            if dx * dx + dy * dy <= 1.0:
                sixels.append((x, y, "red" if dx + dy > -0.4 else "yellow"))
            elif abs((x - cx) ** 2 / (2.0 * r) ** 2 + (y - cy) ** 2 / (0.4 * r) ** 2 - 1.0) < 0.12 and not (
                    dy < 0 and abs(dx) < 1.0):
                sixels.append((x, y, "white"))
    for x, y in ((8, 22), (20, 30), (70, 18), (14, 56), (36, 64), (66, 62), (30, 14), (76, 50)):
        sixels.append((x, y, "white"))
    for x, y in ((16, 45), (17, 45), (18, 45), (19, 45), (20, 45), (17, 44), (18, 44), (17, 46), (18, 46), (14, 43),
                 (14, 47), (15, 44), (15, 46)):
        sixels.append((x, y, "cyan"))
    return mode7([(21, 14, "PRESS SPACE", "cyan", True), (24, 8, "Z / X  MOVE   RETURN  FIRE", "green", False)],
                 sixels)


def game(frame):
    """A moment of play in Mode 2: 160 x 256 logical pixels, shown at 4:3 as blocks."""
    w, h = 480, 360
    img = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(img)
    px, py = w / 160, h / 128

    def block(x, y, colour, size=1):
        d.rectangle([x * px, y * py, (x + size) * px - 1, (y + size) * py - 1], fill=COLOURS[colour])

    rng = random.Random(9 + frame)
    for _ in range(40):
        block(rng.randrange(160), rng.randrange(14, 128), "white")
    ship_x = (62, 84)[frame]
    for dx, dy, colour in ((0, 0, "yellow"), (-1, 1, "yellow"), (1, 1, "yellow"), (0, 1, "white"), (-2, 2, "yellow"),
                           (2, 2, "yellow"), (-1, 2, "white"), (0, 2, "white"), (1, 2, "white")):
        block(ship_x + dx * 3, 108 + dy * 3, colour, 3)
    for k, (x, y, s) in enumerate(((30, 40, 9), (110, 30, 12), (80, 66, 7))):
        y += frame * 6
        for i in range(-s, s + 1, 2):
            for j in range(-s, s + 1, 2):
                if i * i + j * j <= s * s:
                    block(x + i, y + j, "magenta" if (i + j) % 4 else "red", 2)
    if frame == 1:
        for j in range(4):
            block(ship_x, 96 - j * 8, "cyan", 2)
    font = ImageFont.truetype(FONTS + "consolab.ttf", 22)
    d.text((12, 6), "SCORE 0" + ("120" if frame == 0 else "240"), font=font, fill=COLOURS["yellow"])
    d.text((330, 6), "SHIPS 3", font=font, fill=COLOURS["green"])
    return img

# ---- The faces, drawn in the machines' millimetres -------------------------------------------------------------------

def tone(k, colour):
    return tuple(min(255, round(v * k)) for v in colour)


class View(Region):
    """A region of the model's faces, drawn in millimetres: x from x0, and y up from y0, its foot."""

    def __init__(self, name, x0, x1, y0, y1, ground):
        self.name = name
        super().__init__(L.REGIONS[name], x1 - x0, y1 - y0, ground)
        self.at = lambda x, y: (x - x0, y1 - y)

    def fill(self, x0, x1, y0, y1, colour, r=0.0):
        (ax, ay), (bx, by) = self.at(x0, y1), self.at(x1, y0)
        self.rect_(ax, ay, bx, by, colour, r=r)

    def frame(self, x0, x1, y0, y1, colour, width, r=0.0):
        (ax, ay), (bx, by) = self.at(x0, y1), self.at(x1, y0)
        self.rect_(ax, ay, bx, by, None, r=r, outline=colour, width=width)

    def shape(self, points, colour):
        self.poly([self.at(*p) for p in points], colour)

    def dot(self, x, y, r, colour):
        self.circle(*self.at(x, y), r, colour)

    def stroke(self, points, width, colour):
        """A line, its ends and its corners round."""
        self.line([self.at(*p) for p in points], colour, width)
        for p in points:
            self.dot(*p, width / 2, colour)

    def words(self, text, size, x, y, colour, anchor="mm", face="arial.ttf"):
        self.text(text, face, size, *self.at(x, y), colour, anchor=anchor)

    def lettering(self, name, x, y, colour, wide=1.0):
        """One of the real legends, its own middle at (x, y); each loop inside another cuts it."""
        mask = Image.new("L", self.img.size, 0)
        for loop in L.outlines(name):
            one = Image.new("L", self.img.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*self.at(x + wide * a, y + b)) for a, b in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.img.paste(colour + (255,), (0, 0), mask)

    def place(self, image):
        self.paste(image)
        margin(image, L.REGIONS[self.name])


# ---- The computer ----------------------------------------------------------------------------------------------------

def key(view, key):
    """A key from above: its sides, its front a little lighter, and its top with its light front edge and its legend."""
    k, (x0, x1, s0, s1) = L.KEY, L.foot(key)
    level = lambda s, h: s * math.cos(L.ANGLE) - h * math.sin(L.ANGLE)  # noqa: E731
    low, high = -L.PLATE, k["rise"]
    side, top = C["key_side" if key.tone == "black" else key.tone + "_side"], C["key" if key.tone == "black" else key.tone]
    view.fill(x0 - 0.3, x1 + 0.3, level(s0, low) - 0.3, level(s1, low) + 0.3, side)
    ax, bx, ay, by = x0 + k["side"], x1 - k["side"], level(s0 + k["front"], high), level(s1 - k["back"], high)
    view.shape([(x0, level(s0, low)), (x1, level(s0, low)), (bx, ay), (ax, ay)], tone(1.35, side))
    view.fill(ax, bx, ay, by, top, r=k["r"])
    view.stroke([(ax + 1.4, ay + 0.3), (bx - 1.4, ay + 0.3)], 0.55, tone(1.55, top))
    if key.name != "space":
        view.lettering(key.name, (x0 + x1) / 2, level((s0 + s1) / 2 + k["lead"], high), C["cream"])


OWL = ([(k, 0) for k in range(0, 17, 2)] + [(1, 1), (0, 2), (15, 1), (16, 2), (7, 1), (9, 1), (8, 2)]                 # the ears and the brow
       + [(x + dx, 3 + dy) for x in (4, 12) for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1))]                       # the eyes
       + [(7, 5), (8, 6), (9, 5), (15, 5), (14, 6), (13, 7), (12, 8), (10, 8), (6, 8), (8, 8), (7, 9), (8, 10)]     # the beak, the face
       + [(16, k) for k in range(4, 21, 2)] + [(k, k + 4) for k in range(6, 16)]                                    # its back and its tail
       + [(i, j) for i in range(12) for j in range(4, 17) if (i + j) % 2 == 0 and i + 4 <= j <= i + 10]             # the wing
       + [(12, 16), (7, 17), (11, 17), (6, 18), (10, 18)] + [(k, 19) for k in range(1, 12, 2)])                     # the feet and the perch


def owl(view):
    """The BBC Micro's owl: round dots on every other point of a grid, those that touch at a corner joined."""
    o, there = L.OWL, set(OWL)
    at = lambda i, j: (o["x"] + i * o["pitch"], o["y"] - j * o["pitch"])  # noqa: E731
    for i, j in there:
        view.dot(*at(i, j), 0.66 * o["pitch"], C["cream"])
        for step in (-1, 1):
            if (i + step, j + 1) in there:
                view.stroke([at(i, j), at(i + step, j + 1)], 0.8 * o["pitch"], C["cream"])


def panel():
    """The keyboard's opening from above: x across, y back."""
    (y0, y1), half, plate = L.OPENING["y"], L.OPENING["x"], C["plate"]
    view = View("panel", -half, half, y0, y1, plate)
    x0, x1, c0, c1 = L.COVER
    view.frame(x0, x1, c0, c1, tone(1.5, plate), 0.5)
    for k in L.keyboard():                                     # the holes in the plate, a light edge round them
        a, b, s0, s1 = L.foot(k)
        view.fill(a - 1.7, b + 1.7, s0 - 2.0, s1 + 0.6, tone(1.35, plate), r=1.0)
    for k in L.keyboard():
        a, b, s0, s1 = L.foot(k)
        view.fill(a - 1.2, b + 1.2, s0 - 1.5, s1 + 0.2, C["black"], r=0.8)
    for k in L.keyboard():
        key(view, k)
    lights = L.LIGHTS
    for k, name in enumerate(("motor", "capslight", "shiftlight")):
        x = lights["first"] + k * lights["pitch"]
        view.lettering(name, x, lights["y"], C["cream"])
        view.dot(x, lights["y"], lights["r"] + 0.5, C["black"])
        view.dot(x, lights["y"], lights["r"], C["lamp"] if name == "capslight" else C["unlit"])
        if name == "capslight":
            view.dot(x, lights["y"], 1.0, (255, 196, 170))
    s0, s1 = L.STRIP["y"]
    view.fill(-half, half, s0, s1 + 1.0, C["strip"])
    view.fill(-half, half, s1 - 0.9, s1 + 1.0, tone(1.7, C["strip"]))
    view.fill(-half, half, s0 + 0.8, s0 + 2.6, tone(0.72, C["clear"]))    # its near edge catches the light
    g = L.GRILLE
    view.fill(g["first"] - 5.0, g["first"] + 6 * g["pitch"] + 7.0, s0 + 2.6, s1 - 1.4, tone(1.45, C["strip"]))
    for k in range(g["count"]):
        x = g["first"] + k * g["pitch"]
        view.fill(x, x + g["width"], *g["y"], tone(1.55, C["clear"]), r=1.4)
    for word in L.WORDS:
        view.lettering(word, 0.0, 0.0, C["cream"])
    owl(view)
    return view


def side():
    """The computer's end, its seam rising to the back: across from its front."""
    view = View("side", 0.0, L.DEPTH, 0.0, L.TOP, C["case"])
    view.stroke([(y, L.seam(y)) for y in range(0, int(L.DEPTH) + 1, 5)], 0.8, tone(0.66, C["case"]))
    return view


def back():
    """The computer's back, seen from behind: the sockets' panel and the mains'."""
    view, dark, cream = View("back", -L.HALF, L.HALF, 0.0, L.TOP, C["case"]), C["black"], C["cream"]
    view.fill(-L.HALF, L.HALF, 50.4, 51.4, tone(0.66, C["case"]))
    view.shape([(-189.5, 51.0), (98.0, 51.0), (94.0, 2.2), (-191.0, 2.2)], dark)
    view.shape([(127.0, 45.0), (188.0, 45.0), (185.0, 2.6), (129.0, 2.6)], dark)
    for x0, x1 in ((-153.0, -57.0), (-33.0, 65.0)):
        view.fill(x0, x1, 46.6, 50.6, (4, 4, 5))
        view.fill(x0, x1, 45.6, 46.8, tone(0.8, C["case"]))
    view.words("Designed by Acorn Computers Limited, Cambridge. England", 4.4, -72.0, 37.6, cream, face="arialbd.ttf")
    for x, words in ((-165.0, "UHF out"), (-137.0, "video out"), (-105.0, "RGB"), (-86.0, "RS423"), (-65.0, "cassette"), (3.0, "analogue in"),
                     (74.0, "econet")):
        view.words(words, 4.2, x, 29.6, cream)
    for x, r, tint in ((-168.0, 3.6, 2.4), (-139.0, 5.6, 2.2), (-107.0, 8.0, 0.4), (-87.0, 8.0, 0.4), (-67.0, 8.0, 0.4), (76.0, 8.0, 0.4)):
        view.dot(x, 13.6, r + 0.8, tone(0.55, C["case"]))
        view.dot(x, 13.6, r, tone(tint * 2.0, (30, 30, 32)))
    view.fill(-16.0, 22.0, 7.0, 19.0, tone(0.7, C["case"]), r=1.0)
    view.fill(-10.0, 14.0, 9.4, 17.2, (222, 220, 210), r=1.6)
    view.fill(133.0, 154.0, 6.0, 35.0, (40, 40, 44), r=1.0)
    view.fill(134.5, 152.5, 22.0, 27.0, (170, 170, 172))
    view.dot(176.0, 14.0, 4.4, (30, 30, 32))
    return view


# ---- The Viglen ------------------------------------------------------------------------------------------------------

def viglen():
    """The drive's front: the case's edge, and the two half-height fronts in it."""
    w, _, tall = L.DRIVE["size"]
    f, slot, lamp = L.DRIVE["front"], L.DRIVE["slot"], L.DRIVE["lamp"]
    view, dark, pale = View("vig", -w / 2, w / 2, 0.0, tall, C["viglen_front"]), (45, 45, 48), (114, 114, 121)
    view.fill(-f["half"], f["half"], *f["z"], dark, r=1.0)
    for n in (0, 1):
        z = f["z"][0] + n * L.DRIVE["tall"]
        view.fill(-f["half"], f["half"], z + 28.0, z + 41.4, tone(1.22, dark))
        view.fill(-13.0, 36.0, z + 28.0, z + 40.0, tone(0.62, dark))
        view.fill(-slot["half"], slot["half"], z + slot["z"][0], z + slot["z"][1], (6, 6, 7))
        view.shape([(-17.0, z + 24.6), (17.0, z + 24.6), (24.0, z + 9.0), (-12.0, z + 9.0)], pale)
        view.shape([(23.0, z + 24.6), (60.0, z + 24.6), (66.0, z + 8.0), (28.0, z + 8.0)], pale)
        view.shape([(17.0, z + 24.6), (23.0, z + 24.6), (28.0, z + 8.0), (24.0, z + 9.0)], (16, 16, 18))
        arc = [(38.0 + 9.4 * math.cos(math.radians(a)), z + 20.4 + 9.4 * math.sin(math.radians(a))) for a in range(-95, 26, 8)]
        view.stroke(arc, 1.3, C["mark"])
        view.fill(lamp[0], lamp[1], z + lamp[2], z + lamp[3], C["unlit"], r=0.6)
        view.frame(-62.0, -19.0, z + 4.6, z + 15.4, C["cream"], 0.8, r=1.2)
        view.words("Viglen", 7.4, -49.5, z + 10.2, C["cream"], face="segoeprb.ttf")
        view.words("DRIVE", 3.6, -29.5, z + 12.4, C["cream"], face="arialbd.ttf")
        view.words(str(n), 4.4, -29.5, z + 8.0, C["cream"], face="arialbd.ttf")
        if n:
            view.fill(-f["half"], f["half"], z - 0.4, z + 0.5, (8, 8, 9))
    return view


# ---- The Cub ---------------------------------------------------------------------------------------------------------

def bezel():
    """The Cub's bezel from the front: its rim, its face in behind it, and the black round the tube."""
    m, front = L.MONITOR, C["bezel_front"]
    view, r, o = View("bezel", -m["half"], m["half"], 0.0, m["tall"], tone(1.12, front)), m["recess"], m["opening"]
    view.fill(-r["half"], r["half"], *r["z"], tone(0.72, front), r=r["r"])
    view.fill(-r["half"] + 2.4, r["half"] - 2.0, r["z"][0] + 1.4, r["z"][1] - 3.0, front, r=r["r"] - 2.0)
    w, h = o["size"]
    for grow, colour in ((3.2, tone(0.78, front)), (1.2, (14, 14, 15))):
        view.fill(-w / 2 - grow, w / 2 + grow, o["z"] - h / 2 - grow, o["z"] + h / 2 + grow, colour, r=o["r"] + grow)
    return view


def badge():
    """The Cub's badge: MICROVITEC over cub, its letters red, green and blue."""
    b = L.MONITOR["badge"]
    (x0, x1), (z0, z1) = b["x"], b["z"]
    view = View("badge", x0, x1, z0, z1, (28, 27, 28))
    view.words("MICROVITEC", 2.5, x0 + 21.0, z1 - 2.0, (214, 210, 200), face="arialbd.ttf")
    red, green, blue, w, foot, head = (222, 62, 40), (62, 176, 74), (40, 150, 196), 2.5, z0 + 2.7, z0 + 9.3
    a = x0 + 9.6
    view.stroke([(a + 6.2, head), (a, head), (a, foot), (a + 6.2, foot)], w, red)
    a = x0 + 19.0
    view.stroke([(a, head), (a, foot), (a + 5.6, foot), (a + 5.6, head)], w, green)
    a = x0 + 28.0
    view.stroke([(a, head + 0.4), (a, foot), (a + 5.8, foot), (a + 5.8, head - 2.0), (a, head - 2.0)], w, blue)
    return view


def cub_side():
    """The Cub's end: its seam and its slots, across from the case's front edge."""
    m, case = L.MONITOR, C["cub_side"]
    (z0, z1), y0, y1 = m["case"]["z"], m["flange"]["y"], m["case"]["y"]
    view = View("cub_side", y0, y1, z0, z1, case)
    view.fill(y0, y1, m["seam"] - 0.5, m["seam"] + 0.5, tone(0.62, case))
    view.fill(y0, y1, m["seam"] - 1.4, m["seam"] - 0.5, tone(1.1, case))
    for spans, rows in (m["slots"], m["low"]):
        for z in rows:
            for a, b in spans:
                view.fill(a, b, z - 1.2, z + 1.2, tone(0.36, case))
    return view


# ---- The floppy ------------------------------------------------------------------------------------------------------

def disk_side(rect, label):
    """One side of the floppy, the edge that goes in first at the top: its jacket, the hub, the index hole, the slot for the
    drive's head and the notch; and on the label's side the label, along the near edge."""
    s = L.DISK["size"]
    reg, c, jacket = Region(rect, s, s, C["jacket"]), s / 2, C["jacket"]
    reg.rect_(1.2, 1.2, s - 1.2, s - 1.2, tone(1.15, jacket))
    for r, colour in ((19.4, tone(2.2, jacket)), (17.4, (112, 80, 54)), (14.4, (150, 152, 156)), (13.6, (10, 10, 12))):
        reg.circle(c, c, r, colour)
    way = 1 if label else -1
    reg.circle(c + way * 26.0, c - 7.0, 3.2, (112, 80, 54))
    reg.rect_(c - 6.4, 4.0, c + 6.4, c - 24.0, (112, 80, 54), r=6.4)
    edge = s if label else 0.0
    reg.rect_(min(edge, edge - way * 4.0), 26.0, max(edge, edge - way * 4.0), 33.0, (4, 4, 5))
    if not label:
        return reg
    art = Image.new("RGB", (1000, 300), (244, 241, 230))
    d = ImageDraw.Draw(art)
    d.rectangle([0, 0, 1000, 170], fill=(20, 20, 24))
    d.rectangle([0, 170, 1000, 186], fill=C["red"])
    ship(d, 130, 84, 4.4, (255, 255, 255), (255, 176, 48))
    big, small = (ImageFont.truetype(FONTS + name, size) for name, size in (("ariblk.ttf", 132), ("arialbd.ttf", 54)))
    d.text((590, 82), "ODYSSEY", font=big, fill=(255, 236, 60), anchor="mm")
    d.text((500, 242), "BBC MODEL B  ·  40 TRACK", font=small, fill=(44, 44, 56), anchor="mm")
    x0, y0, x1, y1 = reg.box(9.0, s - 37.0, s - 9.0, s - 5.0)
    reg.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    return reg


# ---- The atlas -------------------------------------------------------------------------------------------------------

def print_atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (panel(), side(), back(), viglen(), bezel(), badge(), cub_side()):
        view.place(image)
    for name, label in (("disk_top", True), ("disk_bottom", False)):
        disk_side(L.REGIONS[name], label).paste(image)
        margin(image, L.REGIONS[name])
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 18, y - 18, x + 17, y + 17], fill=C[name])
    return image


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, image in (("bbcmicro_print.png", print_atlas()), ("bbcmicro_screen.png", S.glass_image(S.picture(0)))):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
