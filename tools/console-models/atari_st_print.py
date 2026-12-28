"""The Atari ST card's printing, for the console theme's Atari ST model (tools/console-models/atari_st.py).
atari_st_layout.py has the measurements and where each part is in the atlas.

Writes two images into a folder:
- atari_st_print.png: the computer seen from above (the vents' ribs, the function keys, the badge, the two lights' slots,
  the wells, each key's top with its legend), its nose, its two ends, its back with its sockets; the SC1224's front under
  its screen, with its badge and its light, and its back; the mouse's back and its heel; the floppy's two sides (its
  label, Odyssey's, and its hub); swatches. The mark, ATARI and ST are the real ones (atari_st_lettering.svg); 520, FM and
  SC1224 are drawn as strokes after the badges, and the keys' legends are Arial, set out as on the real keys.
- atari_st_screen.png: the glass at VIDEO_PX showing GEM's desktop: the still of the model's `video` material, and the
  first and last frame of its video (atari_st_screens.py draws it).

Run it with the system Python (Pillow, numpy):

    python tools/console-models/atari_st_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atari_st_layout as L  # noqa: E402
import atari_st_screens as S  # noqa: E402
from atari7800_print import margin  # noqa: E402
from psp_print import ship  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region, gradient  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
INK = C["ink"]


def tone(k, colour):
    return tuple(min(255, round(v * k)) for v in colour)


class View(Region):
    """A region of the model's faces, drawn in millimetres: x from x0, and y up from y0, its foot."""

    def __init__(self, name, x0, x1, y0, y1, ground):
        super().__init__(L.REGIONS[name], x1 - x0, y1 - y0, ground)
        self.at = lambda x, y: (x - x0, y1 - y)

    def shape(self, points, fill):
        self.poly([self.at(*p) for p in points], fill)

    def fill(self, x0, x1, y0, y1, colour, r=0.0):
        (ax, ay), (bx, by) = self.at(x0, y1), self.at(x1, y0)
        self.rect_(ax, ay, bx, by, colour, r=r)

    def dot(self, x, y, r, colour):
        self.circle(*self.at(x, y), r, colour)

    def stroke(self, points, width, colour):
        """A line, its ends and its corners round."""
        self.line([self.at(*p) for p in points], colour, width)
        for p in points:
            self.dot(*p, width / 2, colour)

    def words(self, text, size, x, y, colour, anchor="ls", bold=0.0):
        """bold: how much thicker than Arial its strokes are, each side, so that a key's legend holds in the grid."""
        face = ImageFont.truetype(FONTS + "arial.ttf", max(1, round(size * self.sx)))
        self.draw.text(self.p(*self.at(x, y)), text, font=face, fill=colour, anchor=anchor, stroke_width=round(bold * self.sx),
                       stroke_fill=colour)

    def lettering(self, name, ends, foot, top, colour):
        """One of the real words between its ends across, from its foot to its top; a counter takes away from its letter."""
        loops = L.outlines(name)
        wide = max(x for loop in loops for x, _ in loop)
        mask = Image.new("L", self.img.size, 0)
        for loop in loops:
            one = Image.new("L", self.img.size, 0)
            points = [(ends[0] + x / wide * (ends[1] - ends[0]), top - down / 10 * (top - foot)) for x, down in loop]
            ImageDraw.Draw(one).polygon([self.p(*self.at(*p)) for p in points], fill=255)
            mask = ImageChops.difference(mask, one)
        self.img.paste(colour + (255,), (0, 0), mask)

    def place(self, atlas):
        self.paste(atlas)
        margin(atlas, self.rect)


# ---- The badges' figures ---------------------------------------------------------------------------------------------
# Drawn after the badges as strokes, each in a cell 0.62 wide and 1 high, its foot at 0.

def arc(cx, cy, rx, ry, a0, a1, n=12):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
            for k in range(n + 1)]


FIGURES = {
    "0": [arc(0.31, 0.5, 0.25, 0.44, 0, 360, 28)],
    "1": [[(0.14, 0.86), (0.31, 0.94), (0.31, 0.06)]],
    "2": [arc(0.31, 0.69, 0.24, 0.25, 160, -35) + [(0.07, 0.06), (0.56, 0.06)]],
    "4": [[(0.44, 0.06), (0.44, 0.94), (0.05, 0.32), (0.58, 0.32)]],
    "5": [[(0.53, 0.94), (0.16, 0.94), (0.12, 0.56)] + arc(0.29, 0.34, 0.26, 0.28, 125, -145)],
    "S": [arc(0.3, 0.71, 0.21, 0.2, 20, 270, 9) + arc(0.3, 0.29, 0.22, 0.22, 90, -160, 9)],
    "C": [arc(0.33, 0.5, 0.26, 0.4, 50, 310, 16)],
    "F": [[(0.14, 0.06), (0.14, 0.94), (0.52, 0.94)], [(0.14, 0.52), (0.44, 0.52)]],
    "M": [[(0.08, 0.06), (0.12, 0.94), (0.32, 0.3), (0.52, 0.94), (0.56, 0.06)]],
}


def figures(view, text, ends, foot, tall, width, colour, heavy="", bold=0.0):
    """Text between its ends across, its strokes width thick; the characters in heavy bold thicker."""
    step = (ends[1] - ends[0]) / len(text)
    for k, letter in enumerate(text):
        for line in FIGURES[letter]:
            view.stroke([(ends[0] + step * (k + x / 0.62), foot + tall * y) for x, y in line],
                        width + (bold if letter in heavy else 0.0), colour)


# ---- The keys --------------------------------------------------------------------------------------------------------

ARROWS = dict(left=(-1, 0), right=(1, 0), up=(0, 1), down=(0, -1))


def arrow(view, name, x, y):
    """A cursor key's arrow, its middle at (x, y): a line with an open head."""
    dx, dy = ARROWS[name]
    tip = (x + 2.1 * dx, y + 2.1 * dy)
    view.stroke([(x - 2.1 * dx, y - 2.1 * dy), tip], 0.55, INK)
    for side in (-1, 1):
        view.stroke([(tip[0] - 1.8 * dx + 1.8 * side * dy, tip[1] - 1.8 * dy + 1.8 * side * dx), tip], 0.55, INK)


def legend(view, key, x, y0, y1):
    """A key's legend, on its top from its left edge x, between its front y0 and its back y1."""
    text = key.legend
    if text in ARROWS:
        arrow(view, text, x + 4.0, y1 - 4.6)
    elif text == "Clr\nHome":
        for k, word in enumerate(text.split("\n")):
            view.words(word, 3.5, x + 1.6, y1 - 4.6 - 3.5 * k, INK, bold=0.1)
    elif "\n" in text:
        upper, lower = text.split("\n")
        view.words(upper, 4.0, x + 2.4, y1 - 5.0, INK, bold=0.12)
        view.words(lower, 4.0, x + 2.4, y0 + 2.4, INK, bold=0.12)
    elif len(text) > 1:
        view.words(text, 3.6, x + 2.2, y1 - 4.8, INK, bold=0.1)
    elif text:
        size, bold = (6.4, 0.24) if text.isalpha() else (5.0, 0.16)
        view.words(text, size, x + 2.2, y1 - 6.4, INK, bold=bold)


def top_edges(row, rows=1):
    """Where a key's top's front and back edges are seen from above, y."""
    (sf, hf), (sb, hb) = L.TOPS[row][0], L.TOPS[row - rows + 1][1]
    return L.deck_point(L.FEET[row] + sf, hf)[0], L.deck_point(L.FEET[row - rows + 1] + sb, hb)[0]


def key_face(view, boxes):
    """A key's top seen from above, of (x0, x1, y0, y1) boxes: its colour a little past its edges, a lighter rim round it."""
    for grow, colour in ((1.2, tone(1.07, C["key"])), (-0.7, C["key"])):
        for x0, x1, y0, y1 in boxes:
            view.fill(x0 - grow, x1 + grow, y0 - grow, y1 + grow, colour, r=1.6)


def key_tops(view):
    for key in L.keyboard():
        y0, y1 = top_edges(key.row, key.rows)
        x0, x1 = key.x + L.SIDE, key.x + key.w * L.U - L.SIDE
        key_face(view, [(x0, x1, y0, y1)])
        legend(view, key, x0, y0, y1)
    a, b, c = (L.MAIN + u * L.U for u in L.RETURN)
    (y0, step), (_, y1) = top_edges(3), top_edges(2)
    key_face(view, [(a + L.SIDE, c - L.SIDE, y0, step), (b + L.SIDE, c - L.SIDE, y0, y1)])
    view.words("Return", 3.6, a + L.SIDE + 2.2, step - 4.8, INK, bold=0.1)


# ---- The computer ----------------------------------------------------------------------------------------------------

def vents(view):
    """The ribs across the raised back: each a broad face falling to a dark gap, then a narrow bright edge."""
    (x0, x1), (y0, y1) = L.VENT["x"], L.VENT["y"]
    base, pitch = C["vent"], L.VENT["pitch"]
    layer = View("top", -L.WIDTH / 2, L.WIDTH / 2, 0.0, L.DEPTH, base)
    lean = (y1 - y0) / L.VENT["slope"]
    x = x0 - lean
    while x < x1:
        for a, b, k in ((0.0, 0.18, 1.34), (0.18, 0.5, 1.1), (0.5, 0.78, 0.96), (0.78, 1.0, 0.62)):
            layer.shape([(x + a * pitch, y0), (x + b * pitch, y0), (x + b * pitch + lean, y1), (x + a * pitch + lean, y1)], tone(k, base))
        x += pitch
    slits(layer, x0 - lean, pitch)
    view.fill(x0 - 0.8, x1 + 0.8, y0 - 0.8, L.DEPTH, tone(0.62, C["case"]))
    (ax, ay), (bx, by) = view.p(*view.at(x0, y1)), view.p(*view.at(x1, y0))
    box = tuple(round(v) for v in (ax, ay, bx, by))
    view.img.paste(layer.img.crop(box), box[:2])


def slits(view, start, pitch):
    """The slits through the vents' right half, in the gaps between their ribs."""
    y0 = L.VENT["y"][0]
    for a, b in L.SLITS:
        x = start
        while x < L.VENT["x"][1]:
            at = lambda y: x + pitch * 0.92 + (y - y0) / L.VENT["slope"]  # noqa: B023, E731
            if at(a) > 60.0:
                view.shape([(at(a) - 0.6, a), (at(a) + 0.6, a), (at(b) + 0.6, b), (at(b) - 0.6, b)], tone(0.36, C["case"]))
            x += pitch


def function_keys(view):
    """The ten slanted keys: the gap round them dark, their names in a lighter grey."""
    (y0, x0), (y1, xt), pitch, gap = L.FKEYS["foot"], L.FKEYS["top"], L.FKEYS["pitch"], L.FKEYS["gap"]
    end = 10 * pitch
    view.shape([(x0 - gap, y0 - gap), (x0 + end + gap * 0.4, y0 - gap), (xt + end + gap, y1 + gap * 0.6),
                (xt - gap * 0.4, y1 + gap * 0.6)], tone(0.16, C["case"]))
    for k in range(10):
        a, b = x0 + k * pitch, x0 + (k + 1) * pitch - gap
        lean = xt - x0
        view.shape([(a, y0), (b, y0), (b + lean, y1), (a + lean, y1)], C["fkey"])
        view.words(f"F{k + 1}", 3.4, a + lean + 1.4, y1 - 6.0, tone(1.27, C["fkey"]), bold=0.12)


def slot(view, light, colour):
    """A light's window: a slot, its ends slanted."""
    x0, x1, y0, y1 = light
    for grow, fill in ((0.35, tone(0.5, C["case"])), (0.0, colour)):
        view.shape([(x0 - grow, y0 - grow), (x1 - 1.4 + grow, y0 - grow), (x1 + grow, y1 + grow), (x0 + 1.4 - grow, y1 + grow)], fill)


def badge(view):
    """The plate: the mark and the model in silver, ATARI in blue."""
    (y0, a0, b0), (y1, a1, b1) = L.BADGE["foot"], L.BADGE["top"]
    foot, top = L.LETTERS
    view.shape([(a0 - 0.7, y0 - 0.4), (b0, y0 - 0.4), (b1 + 0.7, y1 + 0.5), (a1 - 0.3, y1 + 0.5)], tone(0.5, C["case"]))
    view.shape([(a0, y0), (b0, y0), (b1, y1), (a1, y1)], C["plate"])
    split = L.MODEL[0] + 0.565 * (L.MODEL[1] - L.MODEL[0])
    for d, colour in ((0.28, tone(0.62, C["plate"])), (0.0, C["silver"])):
        view.lettering("fuji", [x + d for x in L.FUJI], foot - d, top - d, colour)
        figures(view, "520", (L.MODEL[0] + d, split + d), foot - d, top - foot, 1.15, colour)
        view.lettering("st", (split + 0.5 + d, L.MODEL[1] + d), foot - d, top - d, colour)
        figures(view, "FM", [x + d / 2 for x in L.FM], top - 2.0 - d / 2, 2.0, 0.34, colour)
    view.lettering("atari", L.ATARI, foot, top, C["blue"])


def floppy_sign(view, x, y, k=1.0):
    """The floppy's sign in relief: three leaves on the slant, the top one with its hub."""
    case = C["case"]
    diamond = [(-3.0, 0.4), (0.0, 3.0), (3.0, 0.6), (0.0, -2.0), (-3.0, 0.4)]
    for d, colour in ((-0.2, tone(1.14, case)), (0.2, tone(0.7, case))):
        for drop in (0.0, -1.1, -2.2):
            points = diamond if drop == 0.0 else [diamond[0], diamond[3], diamond[2]]
            view.stroke([(x + d + a * k, y - d + (b + drop) * k) for a, b in points], 0.36, colour)
        view.stroke([(x + d - 0.5 * k, y - d + 0.2 * k), (x + d + 0.5 * k, y - d + 1.0 * k)], 0.5, colour)


def top():
    """The computer from above."""
    case, w = C["case"], L.WIDTH / 2
    view = View("top", -w, w, 0.0, L.DEPTH, case)
    vents(view)
    function_keys(view)
    badge(view)
    slot(view, L.DRIVE_LIGHT, C["unlit"])
    slot(view, L.POWER_LIGHT, C["green"])
    floppy_sign(view, *L.SIGN)
    for outline in L.wells():
        view.shape([(x, L.deck_point(s, 0.0)[0]) for x, s in outline], C["well"])
    key_tops(view)
    return view


def seam(view, across):
    """The line under the deck's shell; across(y) gives where a place back from the front is."""
    view.stroke([(across(y), z) for y, z in ((0.0, 9.0), (8.0, 10.0), (122.0, 36.0))], 0.9, tone(0.55, C["case"]))


def right():
    """Its right end: the seam and the floppy's sign (the drive is cut in)."""
    view = View("right", 0.0, L.DEPTH, 0.0, 59.0, C["case"])
    seam(view, lambda y: y)
    floppy_sign(view, 281.0, 31.0)
    return view


def left():
    """Its left end: the seam, and in its alcove the MIDI sockets and the cartridge slot."""
    view = View("left", 0.0, L.DEPTH, 0.0, 59.0, C["case"])
    across = lambda y: L.DEPTH - y  # noqa: E731
    seam(view, across)
    y0, y1, _, top_ = L.ALCOVE
    view.fill(across(y1), across(y0), 0.0, top_, tone(0.8, C["case"]))
    for y, z in L.MIDI:
        din(view, across(y), z, 5)
    a, b, low, high = L.CARTRIDGE
    view.fill(across(b), across(a), 0.0, top_, tone(0.3, C["case"]))
    view.fill(across(b) + 1.0, across(a) - 1.0, low, high, C["black"])
    for k in range(20):
        view.fill(across(b) + 2.4 + 1.7 * k, across(b) + 3.3 + 1.7 * k, low + 2.2, high - 2.2, tone(0.8, C["steel"]))
    return view


def din(view, x, z, pins):
    """A round socket and its pins."""
    view.dot(x, z, 7.6, tone(0.72, C["case"]))
    view.dot(x, z, 6.8, C["black"])
    for k in range(pins):
        a = math.radians(180 + 180 * k / (pins - 1))
        view.dot(x + 4.0 * math.cos(a), z - 4.0 * math.sin(a) - 1.0, 0.7, tone(0.5, C["steel"]))


def socket(view, x, z, pins):
    """One of the back's D sockets: its plate, its shell and its rows of pins."""
    wide = 19.0 + (pins - 9) * 1.38
    view.fill(x - wide / 2 - 8.0, x + wide / 2 + 8.0, z - 7.0, z + 7.0, tone(0.9, C["steel"]))
    for side in (-1, 1):
        view.dot(x + side * (wide / 2 + 4.0), z, 2.2, tone(0.6, C["steel"]))
    view.fill(x - wide / 2, x + wide / 2, z - 5.0, z + 5.0, tone(1.12, C["steel"]), r=3.0)
    view.fill(x - wide / 2 + 1.0, x + wide / 2 - 1.0, z - 4.0, z + 4.0, C["black"], r=2.4)
    count = (pins + 1) // 2
    for row, n in ((1.5, count), (-1.5, pins - count)):
        for k in range(n):
            view.dot(x + (k - (n - 1) / 2) * 2.76, z + row, 0.55, C["gold"])


def back():
    """Its back, seen from behind: the vents' ribs curling over its edge, the line round its case, and its sockets."""
    case, w = C["case"], L.WIDTH
    view = View("back", 0.0, w, 0.0, 59.0, case)
    x0, x1 = (w / 2 + x for x in L.VENT["x"])
    foot = L.HEIGHT - L.VENT_TALL
    view.fill(x0, x1, foot, 59.0, C["vent"])
    for k in range(round((x1 - x0) / L.VENT["pitch"])):
        x = x0 + k * L.VENT["pitch"]
        view.fill(x, x + 1.8, foot, 59.0, tone(0.72, C["vent"]))
        view.fill(x + 5.4, x + L.VENT["pitch"], foot, 59.0, tone(1.18, C["vent"]))
    view.fill(0.0, w, foot - 2.4, foot - 1.6, tone(0.72, case))
    for x, z, kind in L.BACK_PORTS:
        if kind[0] == "d" and kind != "din":
            socket(view, x, z, int(kind[1:]))
        elif kind == "din":
            din(view, x, z, 7)
        elif kind == "phono":
            for r, colour in ((5.0, C["steel"]), (3.4, C["black"]), (1.4, C["steel"])):
                view.dot(x, z, r, colour)
        elif kind == "reset":
            view.fill(x - 2.6, x + 2.6, z - 3.4, z + 3.4, tone(0.5, case))
            view.fill(x - 2.2, x + 2.2, z - 1.0, z + 3.0, tone(1.12, case))
        else:
            high = 10.0 if kind == "power" else 6.0
            view.fill(x - 11.0, x + 11.0, z - high, z + high, C["black"], r=2.0)
    return view


def nose():
    """The computer's front edge, square on: the line under the deck's shell."""
    view = View("front", -L.WIDTH / 2, L.WIDTH / 2, 0.0, 17.0, C["case"])
    view.fill(-L.WIDTH / 2, L.WIDTH / 2, 8.6, 9.6, tone(0.55, C["case"]))
    return view


# ---- The monitor and the mouse ---------------------------------------------------------------------------------------

def chin():
    """The monitor's front under its screen: the badge in its slanted plate and the light."""
    case, m = C["monitor"], L.MONITOR
    view = View("chin", -m["half"], m["half"], 0.0, m["opening"]["z"][0], case)
    (z0, z1), ((a0, b0), (a1, b1)) = m["plate"]["z"], m["plate"]["x"]
    view.shape([(a0 - 0.9, z0 - 0.5), (b0 + 0.3, z0 - 0.5), (b1 + 0.9, z1 + 0.5), (a1 - 0.3, z1 + 0.5)], tone(0.5, case))
    view.shape([(a0, z0), (b0, z0), (b1, z1), (a1, z1)], tone(1.08, case))
    words = m["words"]
    foot, top_ = words["z"]
    view.lettering("fuji", words["fuji"], foot, top_, tone(1.35, case))
    view.lettering("atari", words["atari"], foot, top_, C["blue"])
    figures(view, "SC1224", words["model"], foot, top_ - foot, 1.1, C["dull"], heavy="SC", bold=1.0)
    x0, x1, y0, y1 = m["light"]
    view.fill(x0 - 0.5, x1 + 0.5, y0 - 0.5, y1 + 0.5, tone(0.5, case))
    view.fill(x0, x1, y0, y1, C["green"])
    return view


def rear():
    """The monitor's back, as Atari's manual draws the other version's: vents over a plate, and the sockets' strip."""
    case, m = C["monitor"], L.MONITOR
    half, tall = m["half"], m["tall"]
    view = View("rear", 0.0, 2 * half, 0.0, tall, case)
    for side in (-1, 1):
        for k in range(16):
            x = half + side * (18.0 + 6.2 * k)
            view.fill(x - 1.4, x + 1.4, 176.0, 220.0, tone(0.5, case))
        for z in (190.0, 205.0):
            view.fill(half + side * 65.0 - 50.0, half + side * 65.0 + 50.0, z, z + 3.0, case)
    view.fill(half - 78.0, half + 78.0, 88.0, 164.0, tone(0.84, case), r=2.0)
    view.fill(half - 77.2, half + 77.2, 88.8, 163.2, tone(1.03, case), r=2.0)
    view.fill(half - 108.0, half + 108.0, 32.0, 66.0, tone(0.66, case), r=3.0)
    view.fill(half - 84.0, half - 56.0, 38.0, 60.0, C["black"], r=2.0)
    din(view, half - 22.0, 49.0, 7)
    for k in range(6):
        view.dot(half + 16.0 + 14.0 * k, 49.0, 3.0, C["black"])
    return view


def mouse():
    """The mouse from above: the line across it, the line between its buttons, and the mark at its foot."""
    case, (w, d) = C["mouse"], L.MOUSE["size"]
    view = View("mouse", -w / 2, w / 2, -d / 2, d / 2, case)
    split, dark = d / 2 - L.MOUSE["buttons"], tone(0.52, case)
    view.fill(-w / 2, w / 2, split - 0.5, split + 0.5, dark)
    view.fill(-0.5, 0.5, split, d / 2, dark)
    for shift, k in ((-0.35, 0.62), (0.35, 1.18), (0.0, 0.9)):
        view.lettering("fuji", (-6.6 + shift, 6.6 + shift), -34.0 - shift, -23.4 - shift, tone(k, case))
    return view


def heel():
    """The mouse's end nearest the viewer: the two grooves across it."""
    case, w = C["mouse"], L.MOUSE["size"][0]
    view = View("heel", -w / 2, w / 2, 0.0, L.MOUSE["heights"][0], case)
    for z in (9.6, 15.4):
        view.fill(-w / 2, w / 2, z - 0.7, z + 0.7, tone(0.5, case))
        view.fill(-w / 2, w / 2, z - 1.2, z - 0.7, tone(1.1, case))
    return view


# ---- The floppy ------------------------------------------------------------------------------------------------------

def disk_side(rect, label):
    """One side of the floppy, seen looking at it, its shutter's edge to the left: the shell, the shutter (its window showing the
    disk), and either the label (the label side) or the hub."""
    shell = C["disk"]
    reg = Region(rect, L.DISK["length"], L.DISK["width"], shell)
    reg.rect_(0.0, 15.0, 36.0, 75.0, tone(0.8, shell))
    reg.rect_(0.0, 19.0, 32.0, 71.0, (196, 200, 206))
    reg.rect_(8.0, 37.0, 27.0, 53.0, (40, 38, 44), r=1.5)
    reg.rect_(9.5, 38.5, 25.5, 51.5, (92, 64, 44), r=1.0)
    reg.circle(88.0, 7.0, 2.2, (16, 16, 20))
    if not label:
        for r, colour in ((14.5, tone(0.7, shell)), (12.5, (176, 180, 186)), (11.0, (196, 200, 206))):
            reg.circle(52.0, 45.0, r, colour)
        reg.rect_(49.8, 42.8, 54.2, 47.2, (30, 30, 34))
        reg.rect_(56.0, 47.0, 60.0, 51.5, (30, 30, 34))
        return reg
    art = Image.new("RGB", (780, 515), (240, 238, 230))
    d = ImageDraw.Draw(art)
    art.paste(gradient((780, 250), [(0.0, (20, 34, 112)), (1.0, (70, 110, 200))]).convert("RGB"), (0, 0))
    d.ellipse([610, 150, 730, 270], fill=(240, 112, 48))
    ship(d, 190, 170, 3.2, (255, 255, 255), (255, 176, 48))
    big, small = (ImageFont.truetype(FONTS + name, size) for name, size in (("ariblk.ttf", 120), ("arialbd.ttf", 46)))
    d.text((390, 82), "ODYSSEY", font=big, fill=(255, 228, 92), anchor="mm", stroke_width=5, stroke_fill=(20, 20, 60))
    d.text((390, 318), "ATARI ST  ·  DISK 1 OF 1", font=small, fill=(40, 40, 60), anchor="mm")
    for y in (380, 446):
        d.line([(60, y), (720, y)], fill=(180, 176, 168), width=4)
    art = art.rotate(90, expand=True)                  # it reads with the shutter at the top
    reg.rect_(39.0, 5.5, 92.0, 84.5, (226, 224, 216), r=1.2)
    x0, y0, x1, y1 = reg.box(40.0, 6.5, 91.0, 83.5)
    reg.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    reg.poly([(3.0, 6.0), (8.0, 3.5), (8.0, 8.5)], tone(1.6, shell))     # the arrow: this edge goes in first
    return reg


def print_atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), nose(), right(), left(), back(), chin(), rear(), mouse(), heel()):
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
    for name, image in (("atari_st_print.png", print_atlas()), ("atari_st_screen.png", S.glass_image(S.desktop(L.pointer(0))))):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
