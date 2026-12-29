"""The Acorn Archimedes card's printing, for the console theme's Archimedes model (archimedes.py). archimedes_layout.py has the measurements
and where each part is in the atlas.

Writes two images into a folder:

- archimedes_print.png: the A3000 from above (its vents, Acorn's badge on the shoulder, the BBC's and the A3000's beside the keys with its
  two lights, the wells, each key's top with its legend), its front edge, its two ends (the drive's front, the speakers' slots, the
  switches, the seams), its back with its sockets; the monitor's front and side vents; the mouse from above and its heel; the
  floppy's two sides; and swatches for the plain colours. The vents are printed: cut, lines so thin break into dots in the grid.
- archimedes_screen.png: the glass, RISC OS's desktop: the still of the model's `video` material, and the first frame of its video
  (archimedes_screens.py draws it).

The badge's A is measured from the Archimedes's logo on Wikimedia Commons (public domain), the BBC's owl is bbcmicro_print.py's, and the
acorn is drawn after Acorn's own brochure. Its words are Baskerville, Arial and Calibri, set where the real ones are; the keys' legends are
Arial, set out as on the real keys. Run it with the system Python (Pillow):

    python tools/console-models/archimedes_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archimedes_layout as L  # noqa: E402
import archimedes_screens as S  # noqa: E402
from atari7800_print import margin  # noqa: E402
from bbcmicro_print import OWL  # noqa: E402
from macintosh_print import View, tone  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
HALF, INK = L.WIDTH / 2, C["ink"]


class Face(View):
    """A region of this card's atlas in the model's millimetres: a across from a0, b up from b0, its foot."""

    def __init__(self, name, a0, a1, b0, b1, ground):
        self.name, self.a0, self.b1, self.ground = name, a0, b1, C[ground]
        Region.__init__(self, L.REGIONS[name], a1 - a0, b1 - b0, self.ground)

    def dot(self, a, b, r, colour):
        self.circle(*self.at(a, b), r, colour)

    def stroke(self, points, width, colour):
        """A line, its ends and its corners round."""
        self.line([self.at(*p) for p in points], colour, width)
        for p in points:
            self.dot(*p, width / 2, colour)

    def legend(self, text, size, a, b, bold=0.1, colour=INK, face="arial.ttf", anchor="ls"):
        """bold: how much thicker than the font's its strokes are, each side, so that a key's legend holds in the grid."""
        font = ImageFont.truetype(FONTS + face, max(1, round(size * self.sx)))
        self.draw.text(self.p(*self.at(a, b)), text, font=font, fill=colour, anchor=anchor, stroke_width=round(bold * self.sx), stroke_fill=colour)

    def fitted(self, text, face, a0, a1, foot, top, colour, bold=0.0):
        """Words between two sides, their capitals from foot to top."""
        font = ImageFont.truetype(FONTS + face, 400)
        x0, y0, x1, y1 = font.getbbox(text, anchor="ls")
        cap = -font.getbbox("H", anchor="ls")[1]
        mask = Image.new("L", (x1 - x0 + 40, y1 - y0 + 40))
        ImageDraw.Draw(mask).text((20 - x0, 20 - y0), text, font=font, fill=255, anchor="ls", stroke_width=round(bold * 400))
        k, (px, py) = (top - foot) / cap, self.p(*self.at(a0, foot))
        across = (a1 - a0) / (x1 - x0)
        size = (max(1, round(mask.width * across * self.sx)), max(1, round(mask.height * k * self.sy)))
        place = (round(px - 20 * across * self.sx), round(py + (y0 - 20) * k * self.sy))
        self.img.paste(colour + (255,), place, mask.resize(size, Image.LANCZOS))

    def place(self, atlas):
        self.paste(atlas)
        margin(atlas, self.rect)


# ---- The badges ------------------------------------------------------------------------------------------------------

def acorn(view, a, foot, tall, colour, ground):
    """Acorn's acorn, tall over foot, its middle at a: the nut, a gap, the cup, and the twig it stands on."""
    k = tall / 200.0
    at = lambda x, y: (a + x * k, foot + y * k)  # noqa: E731
    nut = [at(58 * math.cos(math.radians(t)) * (1.0 if t in (0, 180) else 0.985), 100 + 100 * math.sin(math.radians(t))) for t in range(0, 181, 10)]
    cup = [at(61 * math.cos(math.radians(t)), 88 + 54 * math.sin(math.radians(t))) for t in range(180, 361, 12)]
    view.shape(nut, colour)
    view.shape(cup, colour)
    view.shape([at(4, 40), at(-3, 40), at(2, 14), at(9, 14)], colour)
    view.shape([at(-66, 32), at(72, -6), at(70, -14), at(-62, 24)], colour)
    view.shape([at(-60, 88), at(60, 88), at(60, 98), at(-60, 98)], ground)


def sign(view, a0, a1, foot, top):
    """The A3000's sign: the Archimedes's A (its white lines, its red tip, its yellow foot) and 3000 on blue."""
    h = top - foot
    view.fill(a0, a1, foot, top, C["blue"])
    at = lambda x, y: (a0 + x / 218.0 * h, top - y / 218.0 * h)  # noqa: E731
    view.shape([at(2, 218), at(168, 0), at(187, 0), at(187, 218)], C["white"])
    view.shape([at(20, 218), at(92, 122), at(118, 110), at(146, 107), at(171, 113), at(171, 218)], C["yellow"])
    view.shape([at(115, 95), at(171, 21), at(171, 104), at(146, 97)], C["tip"])
    view.fitted("3000", "calibrii.ttf", a0 + 1.02 * h, a1 - 0.22 * h, foot + 0.18 * h, top - 0.18 * h, C["white"], bold=0.004)


def owl(view, a0, top, pitch):
    """The BBC's owl: round dots on every other point of a grid, those that touch at a corner joined."""
    there = set(OWL)
    at = lambda i, j: (a0 + i * pitch, top - j * pitch)  # noqa: E731
    for i, j in there:
        view.dot(*at(i, j), 0.66 * pitch, C["foil_ink"])
        for step in (-1, 1):
            if (i + step, j + 1) in there:
                view.stroke([at(i, j), at(i + step, j + 1)], 0.8 * pitch, C["foil_ink"])


def plate(view, a0, a1, b0, b1):
    """A foil plate let into the case, a little brighter to its middle."""
    view.sunk(a0 - 0.9, a1 + 0.9, b0 - 0.9, b1 + 0.9, 0.9, dark=0.66, light=1.14)
    steps = 40
    for k in range(steps):
        glow = 0.94 + 0.13 * math.sin(math.pi * (k + 0.5) / steps)
        view.fill(a0 + (a1 - a0) * k / steps, a0 + (a1 - a0) * (k + 1) / steps, b0, b1, tone(glow, C["foil"]))


def badges(view):
    a0, a1, b0, b1 = L.ACORN
    plate(view, a0, a1, b0, b1)
    view.fitted("Acorn", "BASKVILL.TTF", a0 + 4.6, a0 + 26.6, b0 + 6.2, b0 + 14.6, C["foil_ink"], bold=0.012)
    acorn(view, a0 + 31.8, b0 + 5.4, 10.4, C["leaf"], C["foil"])
    a0, a1, b0, b1 = L.BADGE
    plate(view, a0, a1, b0, b1)
    owl(view, a0 + 5.0, b1 - 3.6, 0.42)
    for k, word in enumerate(("BRITISH", "BROADCASTING", "CORPORATION")):
        foot = b1 - 5.9 - 3.0 * k
        view.fitted(word, "arialbi.ttf", a0 + 13.4, a0 + 13.4 + (9.4, 19.2, 17.8)[k], foot, foot + 2.2, C["foil_ink"])
    view.fitted("MICROCOMPUTER SYSTEM", "times.ttf", a0 + 4.8, a0 + 33.4, b0 + 2.9, b0 + 4.5, C["foil_ink"])
    sign(view, a0 + 38.0, a0 + 56.6, b0 + 4.7, b1 - 4.8)
    for (x0, x1, y0, y1), colour, word in ((L.POWER, "green", "POWER"), (L.DISC, "unlit", "DISC")):
        view.fill(x0 - 0.4, x1 + 0.4, y0 - 0.4, y1 + 0.4, tone(0.5, C["foil"]))
        view.fill(x0, x1, y0, y1, C[colour])
        view.fitted(word, "arial.ttf", x0 + 0.4, x0 + (6.4 if word == "POWER" else 4.4), y0 - 2.6, y0 - 1.0, C["foil_ink"])


# ---- The keys --------------------------------------------------------------------------------------------------------

ARROWS = dict(left=(-1, 0), right=(1, 0), up=(0, 1), down=(0, -1), back=(-1, 0))


def arrow(view, name, x, y, long=2.2):
    """An arrow, its middle at (x, y): a line with a solid head."""
    dx, dy = ARROWS[name]
    tip, tail = (x + long * dx, y + long * dy), (x - long * dx, y - long * dy)
    view.stroke([tail, tip], 0.5, INK)
    view.shape([(tip[0] + 0.3 * dx, tip[1] + 0.3 * dy)] + [(tip[0] - 1.7 * dx + 1.1 * side * dy, tip[1] - 1.7 * dy + 1.1 * side * dx) for side in (-1, 1)], INK)


def legend(view, key, x, y0, y1):
    """A key's legend, on its top from its left edge x, between its front y0 and its back y1."""
    text = key.legend
    if text in ARROWS:
        arrow(view, text, x + 6.4, y1 - 5.4)
    elif text == "Tab":
        view.legend(text, 3.3, x + 1.0, y1 - 6.6)
        for name, down in (("left", 3.8), ("right", 7.6)):
            arrow(view, name, x + 11.0, y1 - down, 1.9)
    elif text == "Shift":
        a, b = x + 2.0, y1 - 7.0
        view.shape([(a, b), (a + 1.5, b), (a + 1.5, b + 2.2), (a + 2.8, b + 2.2), (a + 0.75, b + 4.6), (a - 1.3, b + 2.2), (a, b + 2.2)], INK)
        view.legend(text, 3.4, x + 5.8, y1 - 6.8)
    elif text == "Return":
        arrow(view, "left", x + 4.4, y1 - 5.6, 1.9)
        view.legend(text, 3.3, x + 7.6, y1 - 6.8)
    elif "\n" in text and len(text) > 3:
        for k, word in enumerate(text.split("\n")):
            view.legend(word, 3.0, x + 1.4, y1 - 4.0 - 3.5 * k)
    elif "\n" in text:
        upper, lower = text.split("\n")
        view.legend(upper, 4.2, x + 2.2, y1 - 4.8, 0.14)
        view.legend(lower, 4.4, x + 2.2, y1 - 9.8, 0.14)
    elif len(text) > 1:
        view.legend(text, 3.2, x + 1.2, y1 - 5.4)
    elif text:
        view.legend(text, 5.4, x + 2.0, y1 - 5.8, 0.2)


def top_edges(row, rows=1):
    """Where a key's top's front and back edges are seen from above, y."""
    (sf, hf), (sb, hb) = L.TOPS[row][0], L.TOPS[row - rows + 1][1]
    return L.deck_point(L.FEET[row] + sf, hf)[0], L.deck_point(L.FEET[row - rows + 1] + sb, hb)[0]


def key_tops(view):
    for key in L.keyboard():
        y0, y1 = top_edges(key.row, key.rows)
        x0, x1 = key.x + L.SIDE, key.x + key.w * L.U - L.SIDE
        for grow, k in ((1.2, 1.08), (-0.7, 1.0)):                       # its colour a little past its edges, a lighter rim round it
            view.fill(x0 - grow, x1 + grow, y0 - grow, y1 + grow, tone(k, C[key.tint]), r=1.6)
        legend(view, key, x0, y0, y1)
        if key.name in ("scroll", "numlock", "caps"):                    # their lights' windows, not lit
            view.dot(x0 + 1.6, y1 - 0.9, 0.8, (52, 74, 58))


# ---- The computer ----------------------------------------------------------------------------------------------------

def vents(view):
    """The slots across the back: each its dark and the edge right of it, which catches the light; the long ones in a panel of their own."""
    v, case = L.SLOTS, C["case"]
    wide, x = v["wide"], lambda k: v["x"] + k * v["pitch"]
    first, last = (x(k) for k in v["panel"])
    corner = 15.0
    panel = [(first, v["front"]), (first, v["foot"] + corner)]
    panel += [(first + corner * (1 - math.cos(t)), v["foot"] + corner * (1 - math.sin(t))) for t in (math.pi / 8 * k for k in range(1, 5))]
    panel += [(last - corner * (1 - math.sin(t)), v["foot"] + corner * (1 - math.cos(t))) for t in (math.pi / 8 * k for k in range(1, 5))]
    view.stroke([(a - 0.5, b - 0.5) for a, b in panel + [(last, v["front"])]], 1.0, tone(0.72, case))
    view.stroke([(a + 0.4, b + 0.4) for a, b in panel + [(last, v["front"])]], 0.8, tone(1.12, case))
    a, b = v["long"]
    slots = [(x(k), v["deep"] + (5.0 if k in (a, b) else 0.0) if a <= k <= b else v["front"]) for k in range(v["left"])]
    start, count, pitch = v["right"]
    slots += [(start + k * pitch, v["front"]) for k in range(count)]
    for at, front in slots:
        view.fill(at + wide / 2, at + wide / 2 + 1.0, front, L.DEPTH, tone(1.12, case))
        view.fill(at - wide / 2, at + wide / 2, v["back"], L.DEPTH, tone(0.76, case))         # past its end, a groove over the back's edge
        view.fill(at - wide / 2, at + wide / 2, front, v["back"], tone(0.4, case))


def top():
    """The computer from above."""
    view = Face("top", -HALF, HALF, 0.0, L.DEPTH, "case")
    case, edge = C["case"], L.BLOCK["half"]
    half, s0 = L.PANEL
    vents(view)
    view.fill(-edge, edge, L.RISER - 2.4, L.RISER + 1.0, tone(0.86, case))                 # the shade at the step's foot
    for side in (-1, 1):
        view.stroke([(side * (edge + 0.4), L.RISER), (side * (edge + 0.4), 189.0)], 0.9, tone(0.62, case))      # the tray's cheeks' joints
        view.stroke([(side * half, s0), (side * half, L.RISER)], 1.0, tone(0.8, case))
    view.stroke([(-half, s0), (half, s0)], 1.0, tone(0.84, case))
    view.stroke([(-half, s0 - 1.0), (half, s0 - 1.0)], 0.9, tone(1.08, case))
    for outline in L.wells():
        view.shape([(x, L.deck_point(s, 0.0)[0]) for x, s in outline], C["well"])
    badges(view)
    key_tops(view)
    return view


def seams(view, across):
    """The joints along an end: the tray's shell on its lip, and the back's two."""
    case = C["case"]
    view.stroke([(across(y), z) for y, z in L.SEAM], 1.1, tone(0.74, case))
    view.stroke([(across(y), z) for y, z in ((29.0, 3.6), (183.0, 35.6))], 1.2, tone(0.8, case))
    view.stroke([(across(y), 20.0) for y in (192.0, L.DEPTH)], 0.9, tone(0.72, case))
    for y in L.SPEAKERS["y"]:
        z0, z1 = L.SPEAKERS["z"]
        lean = 0.2087 * (y - L.SPEAKERS["y"][-1])
        half = L.SPEAKERS["wide"] / 2
        view.fill(across(y) - half, across(y) + half, z0, z1 + lean, C["black"])


def right():
    """Its right end: the drive's front (its slot and the hollow under it are cut in), the reset switch, the speaker's slots."""
    view = Face("right", 0.0, L.DEPTH, 0.0, L.HEIGHT, "case")
    case, drive = C["case"], C["drive"]
    seams(view, lambda y: y)
    y0, y1, z0, z1 = L.DRIVE
    view.stroke([(y1, 34.6), (L.DEPTH, 34.6)], 0.9, tone(0.6, case))
    view.fill(y0 - 0.7, y1 + 0.7, z0 - 0.7, z1 + 0.7, tone(0.55, case))
    view.fill(y0, y1, z0, z1, drive)
    a, b, c, d = L.SLOT
    view.fill(a - 0.8, b + 0.8, c - 0.8, d + 0.8, tone(0.7, drive))
    a, b = L.DOOR
    view.fill(a - 0.6, b + 0.6, L.HOLLOW[2] - 0.6, d + 1.8, tone(0.78, drive))
    view.fill(a, b, L.HOLLOW[2], d + 1.2, tone(1.05, drive))
    a, b, c, d = L.EJECT_BUTTON
    view.fill(a - 0.8, b + 0.8, c - 0.8, d + 0.8, tone(0.45, drive))
    a, b, c, d = L.DRIVE_LIGHT
    view.fill(a, b, c, d, tone(0.62, drive))
    a, b, c, d = L.RESET
    view.fill(a, b, c, d, tone(0.8, case), r=1.5)
    for k in range(3):
        view.fill(a + 0.8, b - 0.8, c + 3.0 + 3.2 * k, c + 3.9 + 3.2 * k, tone(0.64, case))
    return view


def left():
    """Its left end: the mains switch and the speaker's slots."""
    view = Face("left", 0.0, L.DEPTH, 0.0, L.HEIGHT, "case")
    across = lambda y: L.DEPTH - y  # noqa: E731
    seams(view, across)
    view.stroke([(across(190.0), 35.2), (across(L.DEPTH), 34.8)], 0.9, tone(0.6, C["case"]))
    y0, y1, z0, z1 = L.POWER_SWITCH
    a, b = across(y1), across(y0)
    view.fill(a, b, z0, z1, C["black"], r=0.8)
    view.fill(a + 1.6, b - 1.6, z0 + 1.6, z1 - 1.6, (44, 44, 48))
    view.fill(a + 6.0, a + 6.8, z0 + 4.0, z1 - 4.0, C["white"])
    view.circle(*view.at(b - 6.0, (z0 + z1) / 2), 2.0, outline=C["white"], width=0.6)
    return view


def d_socket(view, a, z, pins, male=False):
    """One of the back's D sockets: its screws, its shell and its rows of pins."""
    wide = 16.0 + (pins - 9) * 1.38
    for side in (-1, 1):
        view.dot(a + side * (wide / 2 + 3.6), z, 2.2, tone(0.7, C["steel"]))
    view.fill(a - wide / 2, a + wide / 2, z - 4.6, z + 4.6, C["steel"], r=2.4)
    view.fill(a - wide / 2 + 1.0, a + wide / 2 - 1.0, z - 3.6, z + 3.6, C["black"], r=2.0)
    count = (pins + 1) // 2
    for row, n in ((1.4, count), (-1.4, pins - count)):
        for k in range(n):
            view.dot(a + (k - (n - 1) / 2) * 2.76, z + row, 0.55, C["gold"] if male else tone(0.5, C["steel"]))


PORT_WORDS = {97.0: "EXPANSION", 161.6: "ANALOGUE RGB", 189.6: "MONO VIDEO", 208.6: "HEADPHONES", 247.8: "PARALLEL PRINTER", 297.6: "SERIAL", 327.2: "ECONET"}


def back():
    """Its back, seen from behind: the expansion's plate and the sockets in it, the mains lead's box, and the vents' grooves over its edge."""
    wide, tall = 2 * L.BLOCK["half"], L.HEIGHT
    view = Face("back", 0.0, wide, 0.0, tall, "case")
    case = C["case"]
    middle = wide / 2
    for k in range(L.SLOTS["left"]):
        a = middle - (L.SLOTS["x"] + k * L.SLOTS["pitch"])
        view.fill(a - 1.1, a + 1.1, 58.5, tall, tone(0.72, case))
    for k in range(L.SLOTS["right"][1]):
        a = middle - (L.SLOTS["right"][0] + k * L.SLOTS["right"][2])
        view.fill(a - 1.1, a + 1.1, 58.5, tall, tone(0.72, case))
    view.fill(37.0, 359.0, 3.6, 57.0, tone(0.7, case))
    view.fill(38.6, 358.0, 4.6, 54.0, tone(0.97, case))
    view.stroke([(190.0, 53.6), (190.0, 31.0), (346.0, 31.0), (346.0, 53.6)], 0.8, tone(0.62, case))
    for a, z, r in ((56.0, 43.0, 2.4), (124.0, 43.0, 2.4), (186.8, 38.6, 1.8), (349.6, 38.6, 1.8)):
        view.dot(a, z, r, tone(0.45, case))
    for a, z, kind in L.BACK_PORTS:
        if kind == "podule":
            view.fill(a - 46.0, a + 46.0, z - 5.6, z + 5.6, C["black"])
            view.fill(a - 41.0, a + 37.0, z - 4.0, z + 4.0, C["white"])
            for row in range(3):
                for k in range(32):
                    view.dot(a - 38.6 + 2.34 * k, z - 2.4 + 2.4 * row, 0.5, INK)
        elif kind[0] == "d" and kind != "din":
            d_socket(view, a, z, int(kind[1:].strip("m")), male=kind.endswith("m"))
        elif kind == "mains":
            view.fill(a - 18.0, a + 18.0, 0.0, 51.0, tone(0.86, case), r=1.5)
            view.fill(a - 17.2, a + 17.2, 0.0, 50.2, case, r=1.5)
            view.dot(a, z, 7.6, C["black"])
            view.dot(a, z, 4.4, C["cord"])
        else:
            for r, colour in ((6.4, C["black"]), (3.4, C["steel"]), (1.8, C["black"])) if kind != "din" else ((7.8, C["black"]), (6.4, (44, 44, 48))):
                view.dot(a, z, r, colour)
        if a in PORT_WORDS:
            view.legend(PORT_WORDS[a], 2.6, a, 25.6, 0.0, anchor="ms")
    for a in (30.0, wide - 26.0):
        view.fill(a - 7.0, a + 7.0, 11.0, 26.0, tone(0.72, case), r=1.0)
        view.fill(a - 2.0, a + 2.0, 12.0, 24.0, tone(1.05, case), r=1.0)
    return view


def front():
    """The computer's front edge, square on: the joint under the tray's shell."""
    view = Face("front", -HALF, HALF, 0.0, 18.0, "case")
    view.fill(-HALF, HALF, 5.8, 7.4, tone(0.88, C["case"]))
    return view


# ---- The monitor and the mouse ---------------------------------------------------------------------------------------

def monitor():
    """The monitor's front: the line round its screen's frame, the bar under it with its joints, Acorn's badge, its name and its light."""
    m = L.MONITOR
    view = Face("mon", -m["half"], m["half"], 0.0, m["tall"], "monitor")
    case, (half, low, high) = C["monitor"], m["frame"]
    view.fill(-half - 1.4, half + 1.4, low - 1.4, high + 1.4, tone(0.5, case), r=4.0)
    view.fill(-half, half, low, high, C["frame"], r=3.0)
    view.fill(-m["half"], m["half"], m["chin"][1] - 1.0, m["chin"][1] + 0.4, tone(0.62, case))
    for a in m["gaps"]:
        view.fill(a - 0.6, a + 0.6, 0.0, m["chin"][1] - 1.0, tone(0.6, case))
    a0, a1, b0, b1 = m["badge"]
    view.fill(a0, a1, b0, b1, tone(1.1, case))
    view.fitted("Acorn", "BASKVILL.TTF", a0 + 4.0, a0 + 23.0, b0 + 3.6, b0 + 10.6, INK, bold=0.012)
    acorn(view, a0 + 28.4, b0 + 3.2, 8.2, C["leaf"], tone(1.1, case))
    a0, a1, b0, b1 = m["words"]
    view.fitted("RGB Colour Monitor", "times.ttf", a0, a1, b0, b1 - 2.0, tone(0.55, case))
    a0, a1, b0, b1 = m["light"]
    view.fill(a0 - 0.8, a1 + 0.8, b0 - 0.8, b1 + 0.8, tone(0.45, case))
    view.fill(a0, a1, b0, b1, C["green"])
    return view


def monitor_vents():
    """The slits in the monitor's side, a rib between each, three columns of them open."""
    m = L.MONITOR["vents"]
    (y0, y1), (z0, z1) = m["y"], m["z"]
    view = Face("mvent", y0, y1, z0, z1, "monitor")
    case, count = C["monitor"], 16
    pitch = (z1 - z0) / count
    for k in range(count):
        z = z0 + pitch * (k + 0.5)
        view.fill(y0, y1, z - 0.9, z + 0.9, tone(0.8, case))
        for a, b in ((0.03, 0.27), (0.36, 0.6), (0.72, 0.96)):
            view.fill(y0 + a * (y1 - y0), y0 + b * (y1 - y0), z - 1.1, z + 1.1, tone(0.42, case))
    return view


def mouse():
    """The mouse from above: the plate its three buttons are in, from its crest to its cable."""
    (w, d), b = L.MOUSE["size"], L.MOUSE["buttons"]
    view = Face("mouse", -w / 2, w / 2, -d / 2, d / 2, "mouse")
    case, crest, y1 = C["mouse"], d / 2 - L.MOUSE["slope"], d / 2
    view.stroke([(-28.6, crest), (-28.6, y1 - 9.0), (28.6, y1 - 9.0), (28.6, crest)], 0.7, tone(0.74, case))
    view.fill(-w / 2, w / 2, crest - 0.5, crest + 0.5, tone(1.08, case))
    for k in (-1, 0, 1):
        x, near, far = k * b["pitch"], y1 - b["y"][1], y1 - b["y"][0]
        view.fill(x - b["w"] / 2 - 0.8, x + b["w"] / 2 + 0.8, near - 0.8, far + 0.8, tone(0.5, case), r=0.6)
    return view


def heel():
    """The mouse's end nearest the viewer: the joint across it."""
    w, tall = L.MOUSE["size"][0], L.MOUSE["heights"][0]
    view = Face("heel", -w / 2, w / 2, 0.0, tall, "mouse")
    view.fill(-w / 2, w / 2, L.MOUSE["seam"] - 0.6, L.MOUSE["seam"] + 0.6, tone(0.6, C["mouse"]))
    return view


# ---- The floppy ------------------------------------------------------------------------------------------------------

def disk_side(name, label):
    """One side of the floppy, seen looking at it, its shutter's edge to the left: the shell, the shutter (its window showing the disk), and
    either the label (the label side) or the hub."""
    shell = C["disk"]
    reg = Region(L.REGIONS[name], L.DISK["length"], L.DISK["width"], shell)
    reg.rect_(0.0, 15.0, 36.0, 75.0, tone(0.8, shell))
    reg.rect_(0.0, 19.0, 32.0, 71.0, (186, 190, 196))
    reg.rect_(8.0, 37.0, 27.0, 53.0, (40, 38, 44), r=1.5)
    reg.rect_(9.5, 38.5, 25.5, 51.5, (92, 64, 44), r=1.0)
    reg.circle(88.0, 7.0, 2.2, (16, 16, 20))
    if not label:
        for r, colour in ((14.5, tone(0.7, shell)), (12.5, (176, 180, 186)), (11.0, (196, 200, 206))):
            reg.circle(52.0, 45.0, r, colour)
        reg.rect_(49.8, 42.8, 54.2, 47.2, (30, 30, 34))
        reg.rect_(56.0, 47.0, 60.0, 51.5, (30, 30, 34))
        return reg
    art = Image.new("RGB", (780, 515), (236, 234, 226))
    d = ImageDraw.Draw(art)
    art.paste(space((780, 270)).convert("RGB"), (0, 0))
    ship(d, 210, 190, 3.2, (255, 255, 255), (255, 176, 48))
    big, small = (ImageFont.truetype(FONTS + face, size) for face, size in (("ariblk.ttf", 128), ("arialbd.ttf", 46)))
    d.text((390, 82), "ODYSSEY", font=big, fill=(255, 214, 60), anchor="mm", stroke_width=5, stroke_fill=(150, 30, 30))
    d.text((390, 330), "ARCHIMEDES  ·  RISC OS", font=small, fill=(40, 40, 60), anchor="mm")
    for y in (390, 452):
        d.line([(60, y), (720, y)], fill=(180, 176, 168), width=4)
    art = art.rotate(90, expand=True)                                    # it reads with the shutter at the top
    x0, y0, x1, y1 = reg.box(39.5, 6.0, 91.5, 84.0)
    reg.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    reg.poly([(3.0, 6.0), (8.0, 3.5), (8.0, 8.5)], tone(1.6, shell))     # the arrow: this edge goes in first
    return reg


def print_atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), front(), right(), left(), back(), monitor(), monitor_vents(), mouse(), heel()):
        view.place(image)
    for name, label in (("disk_top", True), ("disk_bottom", False)):
        disk_side(name, label).paste(image)
        margin(image, L.REGIONS[name])
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 18, y - 18, x + 17, y + 17], fill=C[name])
    return image


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, image in (("archimedes_print.png", print_atlas()), ("archimedes_screen.png", S.glass_image(S.desktop(L.pointer(0))))):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
