"""The Amstrad CPC card's printing, for the console theme's Amstrad CPC model (tools/console-models/amstrad_cpc.py).
amstrad_cpc_layout.py has the measurements and where each part is in the atlas.

Writes two images into a folder:
- cpc_print.png: the CPC 464 seen square onto its deck, in two halves (each key's top with its legend, the name's strip, the vents,
  the counter, the datacorder's door, its panel and its keys), its back and its two ends with their sockets and controls; a
  cassette (a made-up game, Odyssey) and a hub; the monitor's strip of controls and its top with the handle; swatches. AMSTRAD is the
  badge's own lettering (gx4000_lettering.svg, traced from public domain photographs); CPC 464 is drawn as strokes over one of the
  Bibliotheque nationale de France's, public domain too; the rest is Arial.
- cpc_screen.png: the CTM644's glass showing BASIC 1.0's boot screen: the still of the model's `video` material, and the first
  and last frame of its video (amstrad_cpc_screens.py draws it).

Run it with the system Python (Pillow, numpy):

    python tools/console-models/amstrad_cpc_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import amstrad_cpc_layout as L  # noqa: E402
import amstrad_cpc_screens as S  # noqa: E402
import msx_print  # noqa: E402
from atari_st_print import tone  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
WHITE, CASE = C["white"], C["case"]


class View(msx_print.View):
    """A region of the model's faces, drawn in the layout's millimetres, over the window the layout gives it."""

    def __init__(self, name, ground):
        x0, x1, y0, y1 = L.WINDOWS[name]
        Region.__init__(self, L.REGIONS[name], x1 - x0, y1 - y0, ground)
        self.at = lambda x, y: (x - x0, y1 - y)

    def frame(self, x0, x1, y0, y1, width, colour):
        """A box's outline, inside its edges."""
        for box in ((x0, x1, y0, y0 + width), (x0, x1, y1 - width, y1), (x0, x0 + width, y0, y1), (x1 - width, x1, y0, y1)):
            self.fill(*box, colour)

    def amstrad(self, box, colour, line=0.0):
        """The badge's AMSTRAD in a box (x0, x1, y0, y1): solid, or only its letters' outlines, line thick."""
        x0, x1, y0, y1 = box
        loops = L.outlines("amstrad")
        xs, ys = [x for loop in loops for x, _ in loop], [y for loop in loops for _, y in loop]
        wide, tall = (x1 - x0) / (max(xs) - min(xs)), (y1 - y0) / (max(ys) - min(ys))
        mask = Image.new("L", self.img.size, 0)
        for loop in loops:
            points = [self.p(*self.at(x0 + (x - min(xs)) * wide, y1 - (y - min(ys)) * tall)) for x, y in loop]
            one = Image.new("L", self.img.size, 0)
            if line:
                ImageDraw.Draw(one).line(points + points[:2], fill=255, width=round(line * self.sx), joint="curve")
                mask = ImageChops.lighter(mask, one)
            else:
                ImageDraw.Draw(one).polygon(points, fill=255)
                mask = ImageChops.difference(mask, one)
        self.img.paste(colour + (255,), (0, 0), mask)

    def embossed(self, text, size, x, y, colour, anchor="ms"):
        """Words moulded in the plastic, their upper edges catching the light."""
        self.words(text, size, x, y - 0.14, tone(0.74, colour), anchor)
        self.words(text, size, x, y + 0.1, tone(1.22, colour), anchor)


# ---- The keys --------------------------------------------------------------------------------------------------------

def arrow(view, x, y, name, long, colour):
    """An arrow with a solid head, its middle at (x, y)."""
    turn = {"right": (1, 0), "left": (-1, 0), "up": (0, 1), "down": (0, -1)}[name]
    at = lambda a, b: (x + a * turn[0] - b * turn[1], y + a * turn[1] + b * turn[0])  # noqa: E731
    view.stroke([at(-long / 2, 0), at(long * 0.1, 0)], 0.8, colour)
    view.shape([at(long * 0.02, 1.35), at(long / 2, 0), at(long * 0.02, -1.35)], colour)


def slashed(view, text, size, x, y, bold):
    """A character, a nought with the CPC's stroke through it."""
    view.words(text, size, x, y, WHITE, "ms", bold)
    if text == "0":
        view.stroke([(x - 0.17 * size, y + 0.1 * size), (x + 0.17 * size, y + 0.62 * size)], 0.45, WHITE)


def legend(view, key, x, y):
    """A key's legend about its top's middle."""
    text = key.legend
    if text in ("up", "down", "left", "right"):
        arrow(view, x, y, text, 5.8, WHITE)
    elif text == "£\n↑":
        view.words("£", 4.4, x, y + 1.1, WHITE, "ms", 0.14)
        arrow(view, x, y - 2.6, "up", 3.8, WHITE)
    elif text == ".":
        view.dot(x, y - 0.4, 0.75, WHITE)
    elif len(text) == 1:
        size = 7.6 if key.name[:3] != "pad" else 7.2
        slashed(view, text, size, x, y - 0.36 * size, 0.2)
    elif len(text) == 3 and "\n" in text:
        upper, lower = text.split("\n")
        slashed(view, upper, 5.0, x, y + 1.0, 0.16)
        slashed(view, lower, 5.0, x, y - 4.4, 0.16)
    else:
        lines = text.split("\n")
        for k, line in enumerate(lines):
            view.words(line, 3.5, x, y - 1.2 + ((len(lines) - 1) / 2 - k) * 3.9, WHITE, "ms", 0.14)


def cap(view, box, colour):
    """A key's top, its moulded edge catching the light."""
    x0, x1, y0, y1 = box
    view.fill(x0 - 2.0, x1 + 2.0, y0 - 2.0, y1 + 2.0, tone(0.92, colour))
    view.fill(x0, x1, y0, y1, tone(1.2, colour), r=1.2)
    view.fill(x0 + 0.35, x1 - 0.35, y0 + 0.35, y1 - 0.35, colour, r=1.0)


def keys(view):
    for key, left in L.ALL_KEYS:
        box = L.key_top(*L.place(key, left))
        cap(view, box, C[key.tone])
        if key.legend:
            legend(view, key, (box[0] + box[1]) / 2, (box[2] + box[3]) / 2)
    view.shape(L.ENTER_KEY, C["blue"])
    view.words("ENTER", 3.5, *L.ENTER_MIDDLE, WHITE, "ms", 0.14)


def piano(view):
    """The datacorder's keys: their symbols and their names."""
    k = L.PIANO_KEY
    x0, x1, y0, y1 = k["top"]
    symbols = {"play": (1,), "rew": (-1, -1), "ff": (1, 1)}
    names = dict(rec="REC", play="PLAY", rew="REW", ff="F.F.", eject="STOP\nEJECT", pause="PAUSE")
    for n, name in enumerate(L.PIANO):
        at = k["x"] + n * k["pitch"]
        cap(view, (at + x0, at + x1, y0, y1), C["red" if name == "rec" else "piano"])
        x, y = at + (x0 + x1) / 2, (y0 + y1) / 2
        if name == "rec":
            view.dot(x, y + 2.7, 1.1, WHITE)
        for i, way in enumerate(symbols.get(name, ())):
            cx = x + (i - (len(symbols[name]) - 1) / 2) * 2.5
            view.shape([(cx - way * 1.3, y + 4.0), (cx + way * 1.3, y + 2.7), (cx - way * 1.3, y + 1.4)], WHITE)
        lines = names[name].split("\n")
        for i, line in enumerate(lines):
            view.words(line, 4.1, x, y + (-3.2 if name in ("rec",) + tuple(symbols) else -1.4) + ((len(lines) - 1) / 2 - i) * 3.6, WHITE, "ms", 0.14)


# ---- The deck --------------------------------------------------------------------------------------------------------

def cpc_464(view):
    """CPC 464, over the photograph's strokes."""
    c = [(4.4, 5.6), (4.4, 7.2), (1.0, 7.2), (0.4, 6.6), (0.4, 1.0), (1.0, 0.4), (4.4, 0.4), (4.4, 2.0)]
    p = [[(1.6, 0.4), (1.6, 7.2)], [(0.4, 7.2), (4.6, 7.2), (5.2, 6.6), (5.2, 4.4), (4.6, 3.8), (1.6, 3.8)], [(0.4, 0.4), (2.4, 0.4)]]
    four = [(3.8, 0.4), (3.8, 7.2), (0.4, 2.2), (4.8, 2.2)]
    six = [(4.4, 5.6), (4.4, 6.6), (3.8, 7.2), (1.0, 7.2), (0.4, 6.6), (0.4, 1.0), (1.0, 0.4), (3.8, 0.4), (4.4, 1.0), (4.4, 3.4), (3.8, 4.0), (0.4, 4.0)]
    for x, lines in ((-43.0, [c]), (-37.6, p), (-31.6, [c]), (-24.8, [four]), (-19.0, [six]), (-13.7, [four])):
        for line in lines:
            view.draw.line([view.p(*view.at(x + a, 120.0 + b)) for a, b in line], fill=WHITE, width=view.width(0.85), joint="curve")


def name_strip(view):
    x0, x1, y0, y1 = L.STRIP
    view.fill(x0, x1, y0, y1, tone(0.72, CASE))
    view.fill(x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, tone(1.05, CASE))
    view.amstrad(L.AMSTRAD, WHITE)
    for name, text in (("computer", "64k COLOUR PERSONAL COMPUTER"), ("colour", "COLOUR"), ("on", "ON")):
        a, b, foot, tall = L.WORDS[name]
        view.fitted(text, tall, a, b, foot, WHITE)
    cpc_464(view)
    a, b, c, d = L.BLOCKS
    view.fill(a, b, c, d, WHITE, r=0.4)
    for k, colour in enumerate((C["bar_red"], (86, 172, 78), (78, 138, 214))):
        for row in (0, 1):
            view.fill(a + 0.9 + 6.45 * k, a + 6.85 + 6.45 * k, c + 1.0 + 2.75 * row, c + 3.3 + 2.75 * row, colour, r=0.5)


def vents(view):
    v = L.VENTS
    for k in range(v["count"]):
        x = v["first"] + v["pitch"] * k
        view.fill(x - v["wide"] / 2, x + v["wide"] / 2, v["y"], 170.0, C["well"])
        view.fill(x - v["wide"] / 2, x + v["wide"] / 2, v["y"], v["y"] + 0.6, tone(0.7, CASE))


def counter(view):
    x0, x1, y0, y1 = L.COUNTER
    view.fill(x0, x1, y0, y1, tone(0.55, CASE))
    view.fill(x0 + 3.4, x0 + 13.8, y0 + 1.9, y1 - 1.7, (14, 14, 15))
    for k in range(3):
        view.words("0", 3.9, x0 + 5.3 + 3.3 * k, y0 + 2.6, WHITE, "ms", 0.05)
    view.fill(x0 + 19.6, x0 + 24.2, y0 + 1.4, y1 - 1.0, C["well"])
    for text, x in (("COUNTER", x0 + 8.4), ("RESET", x0 + 21.8)):
        view.embossed(text, 2.7, x, 144.0, CASE)


def door(view):
    """The door: its clear window, the opening behind that, the tape's scale and the red band."""
    (x0, x1), (y0, y1), (c0, c1) = L.DOOR["x"], L.DOOR["y"], L.WINDOW["clear"]
    a, b, c, d = L.WINDOW["hole"]
    view.fill(x0 - 1.4, x1 + 1.4, y0 - 1.4, 131.0, C["well"])
    view.fill(x0, x1, y0, y1, CASE)
    view.frame(x0 + 0.7, x1 - 0.7, y0 + 0.9, c0 - 0.3, 0.35, tone(0.6, CASE))
    view.fill(x0, x1, c0, c1, C["smoke"])
    view.shape([(x0 + 62.0, c1), (x1, c1), (x1, c0), (x0 + 30.0, c0)], tone(1.12, C["smoke"]))                # the window's sheen
    view.fill(x0, x1, c0 - 0.25, c0 + 0.35, tone(1.5, C["smoke"]))
    view.frame(a - 0.5, b + 0.5, c - 0.5, d + 0.5, 0.6, tone(0.6, C["smoke"]))
    view.stroke([(182.8, 84.0), (182.8, 77.0), (224.7, 77.0), (224.7, 84.0)], 0.45, WHITE)
    for x in (182.8, 224.7):
        view.stroke([(x - 2.0, 80.4), (x + 2.0, 80.4)], 0.45, WHITE)
    for x, foot, top in ((193.8, 77.0, 83.6), (203.7, 74.2, 83.6), (213.8, 77.0, 83.6)):
        view.stroke([(x, foot), (x, top)], 0.45, WHITE)
    for k in (1, 2, 3, 4, 6, 7, 8, 9):
        view.stroke([(193.8 + 2.0 * k, 77.0), (193.8 + 2.0 * k, 79.2)], 0.4, WHITE)
    view.fill(160.9, 245.2, 59.9, 66.0, C["bar_red"])
    view.fitted("MICRO COMPUTER SOFTWARE DATACORDER", 3.0, 163.4, 242.8, 61.5, (64, 22, 20), "arialbd.ttf")


def panel(view):
    """The panel between the door and the keys: what feeds what."""
    x0, x1, y0, y1 = L.PANEL
    red, green = C["bar_red"], C["bar_green"]
    view.frame(x0, x1, y0, y1, 0.5, tone(0.62, CASE))
    view.fill(192.5, 195.2, 51.6, 54.8, C["well"])
    view.fill(153.0, 188.3, 43.7, 48.7, green)
    view.fill(153.0, 188.3, 35.2, 40.3, red)
    view.frame(152.9, 188.1, 26.8, 32.0, 0.45, WHITE)
    for text, y, colour in (("MONITOR", 44.7, WHITE), ("TAPE", 36.2, (70, 24, 22)), ("COMPUTER", 27.9, WHITE)):
        view.words(text, 4.4, 170.6, y, colour, "ms", 0.06)
    view.stroke([(188.3, 46.2), (222.6, 46.2)], 0.4, green)
    view.stroke([(237.4, 46.2), (244.6, 46.2), (244.6, 35.4)], 0.4, green)
    view.stroke([(188.3, 37.8), (199.1, 37.8), (199.1, 32.3), (209.7, 32.3)], 0.45, red)
    view.stroke([(188.1, 29.4), (209.7, 29.4)], 0.45, WHITE)
    view.fill(222.5, 237.5, 37.9, 48.4, WHITE)
    view.fill(223.0, 237.0, 38.4, 47.9, green)
    view.frame(209.6, 251.6, 26.4, 35.3, 0.45, WHITE)
    view.frame(212.5, 237.5, 28.4, 31.3, 0.4, WHITE)
    view.fill(239.7, 249.7, 28.3, 33.4, red)


def half(name):
    """One half of the deck, seen square on; what the other holds falls outside it."""
    view = View(name, CASE)
    view.fill(-284.0, 284.0, 0.0, 1.6, tone(1.14, CASE))                          # the front edge catches the light
    vents(view)
    if name == "left":
        name_strip(view)
    else:
        for draw in (counter, door, panel, piano):
            draw(view)
    keys(view)
    return view


# ---- Its back and its ends -------------------------------------------------------------------------------------------

def back():
    """The back, seen from behind: the slots over its top edge and along its foot, the loudspeaker's, and its sockets."""
    view, s, dark = View("back", CASE), L.SOCKETS, C["well"]
    v, y, flip = L.VENTS, L.SKIRT["y"][1], lambda x: -x  # noqa: E731
    view.fill(-300.0, 300.0, 0.0, L.seam(y), C["base"])
    for k in range(v["count"]):
        x = flip(v["first"] + v["pitch"] * k)
        view.fill(x - v["wide"] / 2, x + v["wide"] / 2, 56.0, 70.0, dark)
        view.fill(x - v["wide"] / 2, x + v["wide"] / 2, 2.0, 14.6, dark)
    view.fill(-300.0, 300.0, L.seam(y) - 0.5, L.seam(y) + 0.4, tone(0.7, CASE))
    for k in range(7):
        view.fill(-206.0 + 6.0 * k, -203.0 + 6.0 * k, 37.0, 56.0, dark)
    for name in ("floppy", "printer"):
        x0, x1, z0, z1 = s[name]
        view.fill(flip(x1), flip(x0), z0 - 7.0, z1, dark, r=1.0)
        view.fill(flip(x1) + 2.0, flip(x0) - 2.0, z0 + 4.4, z0 + 6.0, (120, 138, 104))
    (mx, mz), (px, pz) = s["monitor"], s["power"]
    view.dot(flip(mx), mz, 7.8, dark)
    view.dot(flip(mx), mz, 6.6, (58, 59, 61))
    view.fill(flip(px) - 5.6, flip(px) + 5.6, pz - 6.4, pz + 6.0, dark)
    view.dot(flip(px), pz, 1.6, C["metal"])
    for text, x, z in (("FLOPPY DISC", sum(s["floppy"][:2]) / 2, 38.0), ("PRINTER", sum(s["printer"][:2]) / 2, 38.0), ("MONITOR", mx, 48.0),
                       ("5V DC", px, 43.0)):
        view.embossed(text, 3.2, flip(x), z, CASE)
    return view


def end_right():
    """The right end: the volume's wheel and the power switch."""
    view = View("end_right", CASE)
    view.fill(57.6, 79.6, 17.6, 24.6, C["well"])
    view.shape([(58.4, 18.6), (78.8, 21.4), (78.8, 24.2), (58.4, 21.4)], (74, 75, 77))
    for k in range(17):
        view.fill(59.0 + 1.2 * k, 59.4 + 1.2 * k, 18.8 + 0.16 * k, 21.4 + 0.16 * k, C["well"])
    view.fill(100.8, 115.2, 24.0, 31.6, C["well"])
    view.fill(101.8, 108.2, 24.8, 30.8, (66, 67, 69))
    for text, x, z in (("VOLUME", 68.6, 30.4), ("POWER", 108.0, 38.4), ("OFF", 103.6, 34.4), ("ON", 112.8, 35.4)):
        view.embossed(text, 3.1, x, z, CASE)
    return view


def end_left():
    """The left end: the joystick's socket (USER PORTS) and the headphones' (I/O)."""
    view = View("end_left", CASE)
    turned = lambda y: -y  # noqa: E731
    view.fill(turned(74.0), turned(53.0), 15.0, 27.6, C["well"], r=1.0)
    for row, z, count in ((0, 23.4, 5), (1, 20.6, 4)):
        for k in range(count):
            view.dot(turned(63.5) + 2.7 * (k - (count - 1) / 2), z, 0.6, C["metal"])
    view.dot(turned(113.4), 23.0, 4.2, C["well"])
    view.dot(turned(113.4), 23.0, 3.3, C["metal"])
    view.dot(turned(113.4), 23.0, 1.8, C["well"])
    view.embossed("USER PORTS (I/O)", 3.1, turned(86.0), 32.0, CASE)
    return view


# ---- The cassette ----------------------------------------------------------------------------------------------------

def cassette():
    """The cassette's side A, its tape's edge at the foot: a sunset band with the game's title, and its window."""
    w, d, _ = L.CASSETTE["size"]
    c, hub, shell = L.CASSETTE, L.CASSETTE["hubs"] / 2, C["shell"]
    view = View("cassette", shell)
    top, middle = d / 2, d / 2 - c["from_top"]
    view.frame(-w / 2 + 1.2, w / 2 - 1.2, -top + 1.2, top - 1.2, 0.5, tone(1.5, shell))
    view.fill(-w / 2 + 5.0, w / 2 - 5.0, top - 45.5, top - 3.0, (238, 232, 214), r=2.0)
    for k, colour in enumerate(((44, 18, 92), (128, 24, 120), (214, 40, 110), (246, 110, 40), (250, 196, 60))):
        view.fill(-w / 2 + 5.0, w / 2 - 5.0, top - 6.6 - 3.4 * k, top - 3.0 - 3.4 * k, colour, r=1.0 if k == 0 else 0.0)
    view.words("ODYSSEY", 13.4, 0.0, top - 16.2, (255, 246, 190), "ms", 0.55)
    view.words("AMSTRAD CPC 464", 3.0, w / 2 - 8.0, top - 43.4, (60, 50, 70), "rs", 0.1)
    view.words("SIDE A", 3.4, -w / 2 + 8.0, top - 43.4, (60, 50, 70), "ls", 0.12)
    view.fill(-hub - 9.0, hub + 9.0, middle - 8.0, middle + 8.0, (214, 206, 186), r=8.0)
    view.fill(-hub + 7.5, hub - 7.5, middle - 5.6, middle + 5.6, (58, 52, 50), r=1.0)
    view.fill(-hub + 7.5, -hub + 15.5, middle - 5.4, middle + 5.4, (92, 52, 30))
    view.fill(hub - 10.0, hub - 7.5, middle - 5.4, middle + 5.4, (92, 52, 30))
    for x in (-hub, hub):
        view.dot(x, middle, c["hub"] + 1.2, shell)
    for x, r in ((-20.0, 1.3), (-9.0, 1.9), (9.0, 1.9), (20.0, 1.3)):
        view.dot(x, -top + 6.0, r, (14, 14, 16))
    for x, y in ((-46.5, top - 3.6), (46.5, top - 3.6), (-46.5, 3.6 - top), (46.5, 3.6 - top)):
        view.dot(x, y, 1.2, (92, 92, 98))
    return view


def hub():
    r, white = L.CASSETTE["hub"], C["hub"]
    view = View("hub", white)
    view.dot(0.0, 0.0, r * 0.64, C["shell"])
    for k in range(6):                                   # the teeth that grip the spindle
        a = math.radians(60 * k)
        view.stroke([(r * p * math.cos(a), r * p * math.sin(a)) for p in (0.42, 0.7)], 1.3, white)
    return view


# ---- The monitor -----------------------------------------------------------------------------------------------------

def chin():
    """The strip under its screen: AMSTRAD's outlined badge, its name, the 12 V socket and the power button."""
    m, ground = L.MONITOR, C["frame"]
    view = View("chin", ground)
    for z in m["lines"]:
        view.fill(-172.0, 172.0, z - 0.5, z + 0.5, tone(0.62, ground))
    view.fill(-170.0, -90.0, 21.6, 40.0, tone(0.94, ground))
    view.amstrad(m["badge"], WHITE, 0.62)
    a, b, foot = m["name"]
    view.fitted("CTM 644", 3.9, a, b, foot, WHITE, "arialbd.ttf")
    view.fitted("Colour  Monitor", 1.9, a + 1.4, b - 1.4, foot - 2.9, WHITE, "arialbd.ttf")
    x, z = m["jack"]
    view.fill(x - 5.0, x + 5.0, z - 6.0, z, tone(0.72, ground))
    view.dot(x, z, 5.0, tone(0.72, ground))
    view.dot(x, z, 3.7, C["well"])
    view.dot(x, z, 1.0, C["metal"])
    view.words("12V DC", 2.9, x, z - 9.2, WHITE, "ms", 0.12)
    for at in (9.5, 144.5):
        view.fill(at - 0.4, at + 0.4, 21.0, m["lines"][1], tone(0.66, ground))
    x, z = m["power"]
    view.words("power", 4.2, x - 1.0, z + 7.0, WHITE, "ms", 0.12)
    view.fill(x - 5.0, x + 5.0, z - 5.0, z + 5.0, tone(0.5, ground))
    view.fill(x - 4.2, x + 3.2, z - 4.2, z + 4.2, tone(1.1, ground))
    return view


def lid():
    """The monitor's top: its joint with the front, and the carrying handle let into it."""
    h, ground = L.MONITOR["handle"], C["monitor"]
    (y0, y1), line, inner = h["y"], h["line"], h["inner"]
    view = View("lid", ground)
    dark = tone(0.6, ground)
    view.fill(-180.0, 180.0, *L.MONITOR["groove"], tone(0.5, ground))
    for a, b in h["slots"]:
        view.fill(a, b, y0, y1, C["well"])
        x, side = (a + b) / 2, 1 if a < 0 else -1
        view.stroke([(x, y0 + 0.6), (x + side * 11.0, y0 + 0.6), (side * -inner + side * 6.0, line), (0.0, line)], 1.0, dark)
    return view


def print_atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
    for view in (half("left"), half("right"), back(), end_right(), end_left(), cassette(), hub(), chin(), lid()):
        view.place(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 18, y - 18, x + 17, y + 17], fill=C[name])
    return image


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, image in (("cpc_print.png", print_atlas()), ("cpc_screen.png", S.boot_glass(L.SCREEN_PX))):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
