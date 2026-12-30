"""The Spectravideo card's printing, for the console theme's model (spectravideo.py). spectravideo_layout.py has the measurements and where
each part is in the atlas.

Writes two images into a folder:
- spectravideo_print.png: the SV-318 seen from above (its badge, the slot's vents and frame, the panel's lines, its two lights' windows, the
  dark gaps round its keys, every legend and graphics sign, and the joystick's arrows), its front, its right side with the sockets and its
  back; the television's dark face; the cartridge's label and top; swatches. The badge's words are a public domain drawing's outlines
  (spectravideo_lettering.svg), the keys' are in Windows' Arial, which is close to theirs.
- spectravideo_screen.png: the glass with the start-up screen, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow):

    python tools/console-models/spectravideo_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spectravideo_layout as L  # noqa: E402
import spectravideo_screens as screens  # noqa: E402
import commodore_64_print as c64_print  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
BOLD = "arialbd.ttf"
SIGNS = {"1": "!", "2": "@", "3": "#", "4": "$", "5": "%", "6": "^", "7": "&", "8": "*", "9": "(", "0": ")", "-": "–", "=": "+", "[": "{", "]": "}",
         "\\": "~", ";": ":", "'": "”", ",": "<", ".": ">", "/": "?"}
LOWER = {"-": "–", ";": ":", "'": ","}
UPPER = dict(SIGNS, **{";": ";", "'": "”"})
WORDS = {"ESC": 2.7, "STOP": 2.9, "SELECT": 2.5, "CTRL": 2.7, "ENTER": 2.9, "SHIFT": 2.9, "space": 2.9}
STACKED = {"CAPS": ("CAPS", "LOCK"), "LEFT": ("LEFT", "GRPH"), "RIGHT": ("RIGHT", "GRPH")}
EDITING = {"CLS": ("CLS/HM", "COPY"), "INS": ("INS", "PASTE"), "DEL": ("DEL", "CUT")}

# The two graphics signs over each letter: what's dark in a square whose sides run from 0 to 1 (y up), and the lines across it.
Q = [(0, 0), (0.45, 0), (0.45, 0.45), (0, 0.45)]
HALF_TILE = [(0, 0), (1, 0), (1, 0.5), (0, 0.5)]
CHECK = [Q, [(0.5, 0.5), (1, 0.5), (1, 1), (0.5, 1)]]
OCTAGON = [(0.3, 0), (0.7, 0), (1, 0.3), (1, 0.7), (0.7, 1), (0.3, 1), (0, 0.7), (0, 0.3)]
TILES = {
    "Q": (dict(lines=[[(0.5, 0), (0.5, 0.5), (1, 0.5)]]), dict(fills=[[(0, 0), (0, 1), (1, 1)]])),
    "W": (dict(lines=[[(0, 0.5), (1, 0.5)], [(0.5, 0), (0.5, 0.5)]]), dict(fills=[[(0, 1), (1, 1), (1, 0)]])),
    "E": (dict(lines=[[(0, 0.5), (0.5, 0.5), (0.5, 0)]]), dict(lines=[[(0, 1), (1, 0)]])),
    "R": (dict(fills=[[(0.5, 0), (1, 0), (1, 0.5), (0.5, 0.5)]]), dict(fills=[HALF_TILE], grey=True)),
    "T": (dict(fills=[HALF_TILE]), dict(fills=[[(0, 0), (0.5, 0), (0.5, 1), (0, 1)]], grey=True)),
    "Y": (dict(fills=[Q]), dict(fills=[[(0, 0), (1, 0), (1, 1), (0, 1)]], grey=True)),
    "U": (dict(lines=[[(0.12, 0), (0.12, 0.9), (1, 0.9)]]), dict(lines=[[(0.45, 0), (0.55, 0.4), (1, 0.5)]])),
    "I": (dict(lines=[[(0.88, 0), (0.88, 0.9), (0, 0.9)]]), dict(lines=[[(0.55, 0), (0.45, 0.4), (0, 0.5)]])),
    "O": (dict(lines=[[(0, 0.9), (1, 0.9)]]), dict(lines=[[(0.88, 0), (0.88, 1)]])),
    "P": (dict(lines=[[(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9), (0.1, 0.1)]]), dict(fills=[[(0, 0), (1, 0), (1, 1), (0, 1)]])),
    "A": (dict(lines=[[(0.5, 0), (0.5, 1)], [(0.5, 0.5), (1, 0.5)]]), dict(fills=[[(0, 1), (1, 0), (0, 0)]])),
    "S": (dict(lines=[[(0.5, 0), (0.5, 1)], [(0, 0.5), (1, 0.5)]]), dict(fills=[[(0, 0), (1, 1), (1, 0)]])),
    "D": (dict(lines=[[(0.5, 0), (0.5, 1)], [(0, 0.5), (0.5, 0.5)]]), dict(lines=[[(0, 0), (1, 1)], [(0, 1), (1, 0)]])),
    "F": (dict(fills=[[(0.5, 0), (1, 0), (1, 1), (0.5, 1)]]), dict(lines=[OCTAGON + OCTAGON[:1]])),
    "G": (dict(fills=CHECK), dict(fills=CHECK)),
    "H": (dict(fills=[[(0, 0), (0.5, 0), (0.5, 1), (0, 1)]]), dict(fills=[OCTAGON])),
    "J": (dict(lines=[[(0.12, 1), (0.12, 0.1), (1, 0.1)]]), dict(lines=[[(0.45, 1), (0.55, 0.6), (1, 0.5)]])),
    "K": (dict(lines=[[(0.88, 1), (0.88, 0.1), (0, 0.1)]]), dict(lines=[[(0.55, 1), (0.45, 0.6), (0, 0.5)]])),
    "L": (dict(lines=[[(0, 0.1), (1, 0.1)]]), dict(lines=[[(0.12, 0), (0.12, 1)]])),
    "Z": (dict(lines=[[(0.5, 1), (0.5, 0.5), (1, 0.5)]]), dict(lines=[[(0.5, 0), (0.5, 1)]])),
    "X": (dict(lines=[[(0, 0.5), (1, 0.5)], [(0.5, 1), (0.5, 0.5)]]), dict(lines=[[(0, 0.5), (1, 0.5)]])),
    "C": (dict(lines=[[(0, 0.5), (0.5, 0.5), (0.5, 1)]]), dict(lines=[[(0, 0), (1, 1)]])),
    "V": (dict(fills=[[(0.5, 0.5), (1, 0.5), (1, 1), (0.5, 1)]]), dict(fills=[[(0.5, 1), (1, 0.35), (0.65, 0.1), (0.35, 0.1), (0, 0.35)]])),
    "B": (dict(fills=[[(0, 0.5), (1, 0.5), (1, 1), (0, 1)]]), dict(fills=[[(0.5, 0), (1, 0.55), (0.85, 0.9), (0.5, 0.7), (0.15, 0.9), (0, 0.55)]])),
    "N": (dict(fills=[[(0, 0.5), (0.5, 0.5), (0.5, 1), (0, 1)]]), dict(fills=[[(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]])),
    "M": (dict(lines=[[(0, 0.33), (1, 0.33)], [(0, 0.67), (1, 0.67)]]), dict(fills=[[(0.3, 0), (0.7, 0), (1, 0.35), (0.75, 0.95), (0.25, 0.95), (0, 0.35)]]))}


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions; on() stands a point of the deck (x, b up its slope, h off it) in the plan."""

    def __init__(self, region, x0, x1, y0, y1, ground):
        super().__init__(L.REGIONS[region], x0, x1, y0, y1, ground)

    @staticmethod
    def on(x, b, h=0.0):
        return L.place(x, b, h)[:2]

    def ink(self, name, colour, where):
        """Some of the badge's words, a counter taking away from its letter: where(x, down) stands their points here."""
        mask = Image.new("L", self.img.size, 0)
        for loop in L.outlines(name):
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*self.at(*where(*q))) for q in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.img.paste(colour + (255,), (0, 0), mask)

    def stroke(self, points, colour, width):
        self.line([self.at(*p) for p in points], colour, width)

    def frame(self, x0, x1, y0, y1, colour, width):
        self.stroke([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], colour, width)


# ---- The computer from above -----------------------------------------------------------------------------------------

def badge(view):
    """The badge on the raised part, a public domain drawing's shapes."""
    x0, x1, y0, y1 = L.BADGE
    a, b, c, d = L.PLATE_PX
    where = lambda px, down: (x0 + (px - a) / (b - a) * (x1 - x0), y1 - (down - c) / (d - c) * (y1 - y0))  # noqa: E731
    view.fill(x0, x1, y0, y1, C["black"], r=1.2)
    p, q, r, s = L.PLATE_SILVER
    (sx0, sy1), (sx1, sy0) = where(p, r), where(q, s)
    view.fill(sx0, sx1, sy0, sy1, C["silver"], r=0.9)
    for name, up, down, left, right in L.STRIPES:
        lean = (down - up) * 0.84
        view.poly([where(left, up), where(right, up), where(right - lean, down), where(left + lean, down)], C[name])
    view.ink("spectravideo", C["white"], where)
    for name in ("s318", "v", "personal"):
        view.ink(name, C["black"], where)
    px, down, r = L.DOT_318
    view.disc(*where(px, down), r / (b - a) * (x1 - x0), C["stripe_red"])


def key_print(view, key):
    """A key's dark gap, its top and its legend."""
    b0, b1 = L.ROWS_B[key.row]
    (x0, x1), high, i = (key.x0, key.x1), L.KEY["high"], L.KEY["inset"]
    view.fill(x0 - 0.5, x1 + 0.5, view.on(0, b0 - 0.5)[1], view.on(0, b1 + 0.5)[1], tone(0.42, C["crease"]), r=1.2)
    view.fill(x0 + i - 0.4, x1 - i + 0.4, view.on(0, b0 + i - 0.4, high)[1], view.on(0, b1 - i + 0.4, high)[1], C["key"], r=0.9)
    middle, ink = (b0 + b1) / 2, C["ink"]

    def words(text, size, x, b):
        view.words(text, size, x, view.on(x, b, high)[1], ink, font=BOLD)
    x = (x0 + x1) / 2
    if key.name in WORDS:
        words("SPACE" if key.name == "space" else key.name, WORDS[key.name] * 1.36, x, middle)
    elif key.name in STACKED:
        for k, word in enumerate(STACKED[key.name]):
            words(word, 3.6, x, middle + 1.55 - 3.1 * k)
    elif key.name in EDITING:
        for k, word in enumerate(EDITING[key.name]):
            words(word, 3.2, x, middle + 1.7 - 3.4 * k)
        y = view.on(0, middle, high)[1]
        view.stroke([(x0 + 1.9, y), (x1 - 1.9, y)], ink, 0.36)
    elif key.row == 0:                                          # a function key: what SHIFT gives over what it gives
        n = int(key.name[1:])
        for k, number in enumerate((n + 5, n)):
            words("F", 3.4, x - 2.6, middle + 1.6 - 3.2 * k)
            words(str(number), 3.4, x + 2.0, middle + 1.6 - 3.2 * k)
    elif key.name in ("tab", "back"):                           # a long hollow arrow
        way = 1 if key.name == "tab" else -1
        y, long = view.on(0, middle, high)[1], (x1 - x0) / 2 - 3.2
        points = [(-long, 0.75), (long - 3.2, 0.75), (long - 3.2, 2.0), (long, 0.0), (long - 3.2, -2.0), (long - 3.2, -0.75), (-long, -0.75), (-long, 0.75)]
        view.stroke([(x + way * a, y + c) for a, c in points], ink, 0.42)
    elif key.name in UPPER:
        words(UPPER[key.name], 4.6, x0 + 3.2, middle + 1.7)
        words(LOWER.get(key.name, key.name), 5.0, x1 - 3.4, middle - 1.9)
    else:
        words(key.name, 7.4, x, middle)


def tiles(view, key):
    """The two graphics signs printed on the panel over a letter."""
    x, b, size = (key.x0 + key.x1) / 2, L.ROWS_B[key.row][1] + 1.9, 3.3
    for k, sign in enumerate(TILES[key.name]):
        left = x - 3.9 + 4.4 * k
        at = lambda p: view.on(left + p[0] * size, b + p[1] * size)  # noqa: E731
        for shape in sign.get("fills", ()):
            view.poly([at(p) for p in shape], tone(1.9, C["mark"]) if sign.get("grey") else C["mark"])
        for line in sign.get("lines", ()) or ():
            view.stroke([at(p) for p in line], C["mark"], 0.42)
        view.stroke([at(p) for p in ((0, 0), (1, 0), (1, 1), (0, 1), (0, 0))], C["mark"], 0.36)


def window(view, x0, x1, b0, b1):
    """A light's window, dark: its red shows only when it's lit."""
    view.fill(x0, x1, view.on(0, b0)[1], view.on(0, b1)[1], C["lens"])


def panel(view):
    """The keys' panel: the groove round it, the line under the function keys, the frames round its lights."""
    half, (b0, b1) = L.PANEL["half"], L.PANEL["b"]
    y0, y1 = view.on(0, b0)[1], view.on(0, b1)[1]
    view.frame(-half, half, y0, y1, tone(1.05, C["case"]), 2.2)
    view.frame(-half + 0.9, half - 0.9, y0 + 0.9, y1 - 0.9, C["crease"], 0.8)
    view.stroke([(-half + 1.0, y0 + 0.7), (half - 0.7, y0 + 0.7), (half - 0.7, y1 - 0.9)], C["groove"], 0.8)
    y = view.on(0, L.PANEL["line"])[1]
    view.stroke([(-half + 1.4, y), (half - 1.4, y)], C["crease"], 0.7)
    for x0, x1, a, b in ((127.8, 162.6, 109.0, 117.0), (-177.2, -159.4, 37.0, 62.6)):
        view.frame(x0, x1, view.on(0, a)[1], view.on(0, b)[1], tone(0.93, C["case"]), 0.5)
    window(view, 130.6, 135.8, 111.6, 113.9)
    window(view, -170.6, -165.2, 42.2, 44.4)
    view.words("POWER ON", 3.5, 149.0, view.on(0, 112.6)[1], tone(0.88, C["case"]), font=BOLD)


def joystick(view):
    """The dish round it, the round pad with its four arrows, and the hole the stick stands in."""
    s = L.STICK
    x, b = s["at"]
    outer, inner = s["dish"]
    for k in range(6):                                          # a shallow dish, darkest at the pad
        view.disc(*view.on(x, b), outer - (outer - inner) * k / 6, tone(0.985 - 0.02 * k, C["case"]))
    view.disc(*view.on(x, b), inner, C["padside"])
    view.disc(*view.on(x, b, s["high"]), s["pad"], C["pad"])
    for turn in range(4):
        a = math.radians(90 * turn)
        cos, sin = math.cos(a), math.sin(a)
        cx, cb = x + s["arrows"] * cos, b + s["arrows"] * sin
        view.disc(*view.on(cx, cb, s["high"]), s["arrow_r"] + 0.35, C["padlight"])
        view.disc(*view.on(cx, cb, s["high"]), s["arrow_r"] - 0.35, tone(0.86, C["pad"]))
        arrow = ([(-3.6, 0.0), (3.6, 0.0)], [(1.0, 2.2), (3.6, 0.0), (1.0, -2.2)])
        for line in arrow:
            view.stroke([view.on(cx + p * cos - q * sin, cb + p * sin + q * cos, s["high"]) for p, q in line], tone(1.28, C["padlight"]), 0.8)
    view.disc(*view.on(x, b, s["high"]), s["hole"], C["hole"])


def slot(view):
    """The vents behind the cartridge slot, and the shade of its sunk frame."""
    v = L.VENTS
    x0, x1 = v["x"]
    for k in range(v["count"]):
        y = v["y"] + v["step"] * k
        view.fill(x0, x1, y - v["wide"] / 2, y + v["wide"] / 2, C["vent"])
        view.fill(x0, x1, y - v["wide"] / 2, y - v["wide"] / 2 + 0.7, tone(1.12, C["vent"]))


def top():
    case, h = C["case"], L.DEPTH
    view = View("top", -L.HALF, L.HALF, 0.0, h, case)
    for k in range(54):                                         # a little lighter towards the back, as nothing else shades it
        view.fill(-L.HALF, L.HALF, h * k / 54, h, tone(0.955 + 0.055 * k / 53, case))
    panel(view)
    joystick(view)
    for key in L.keyboard():
        key_print(view, key)
        if key.name in TILES:
            tiles(view, key)
    badge(view)
    slot(view)
    return view


# ---- Its sides -------------------------------------------------------------------------------------------------------

def front():
    """The front: the line between the case's halves."""
    view = View("front", -L.HALF, L.HALF, 26.0, 48.0, C["front"])
    z = L.SEAM[0]
    view.fill(-L.HALF, L.HALF, 0.0, z, tone(0.97, C["front"]))
    view.fill(-L.HALF, L.HALF, z - 0.5, z + 0.3, C["crease"])
    return view


def seamed(view, flip=False):
    """The line between its halves along an end or the back, and the lower half's darker tone."""
    ys = [L.DEPTH * k / 40 for k in range(41)]
    at = lambda y: (L.DEPTH - y if flip else y)  # noqa: E731
    view.poly([(at(y), L.seam(y) - L.LIP) for y in ys] + [(at(L.DEPTH), 0.0), (at(0.0), 0.0)], C["low"])
    view.stroke([(at(y), L.seam(y)) for y in ys], C["crease"], 0.8)


def right():
    """The right end from the side, y back: the joysticks' two sockets, the switch's slot and the power's socket in their sunk panel."""
    view = View("right", 0.0, L.DEPTH, 0.0, 80.0, C["side"])
    seamed(view)
    s, black = L.SOCKETS, C["socket"]
    a, b, foot = s["panel"]
    view.poly([(a, foot), (b, foot), (b, L.seam(b) - 9.0), (L.KINK, L.seam(b) - 9.0), (a, L.seam(a) - 9.0)], tone(1.04, C["low"]))
    z0, z1 = s["port_z"]
    for k, (y0, y1) in enumerate(s["ports"]):
        view.poly([(y0, z1 - 1.0), (y0 + 0.8, z1), (y1 - 0.8, z1), (y1, z1 - 1.0), (y1 - 2.0, z0 + 0.6), (y1 - 2.8, z0), (y0 + 2.8, z0), (y0 + 2.0, z0 + 0.6)], black)
        for row, count in enumerate((5, 4)):
            for n in range(count):
                view.disc((y0 + y1) / 2 + 2.8 * (n - (count - 1) / 2), z1 - 3.8 - 3.0 * row, 0.45, C["silver"])
        view.words(str(k + 1), 3.6, y1 + 3.4, z0 + 1.0, C["crease"])
    view.words("JOYSTICK", 3.6, sum(s["ports"][1]) / 2, z1 + 2.0, C["crease"])
    y0, y1, z0, z1 = s["switch"]
    view.fill(y0, y1, z0, z1, black, r=0.8)
    view.words("ON", 3.4, y0 + 3.4, z1 + 2.2, C["crease"])
    view.words("OFF", 3.4, y1 - 3.4, z1 + 2.2, C["crease"])
    y0, y1, z0, z1 = s["power"]
    view.fill(y0, y1, z0, z1, black, r=1.0)
    for dy, dz in ((-6.4, 3.4), (6.4, 3.4), (-2.8, -0.6), (2.8, -0.6)):
        view.disc((y0 + y1) / 2 + dy, (z0 + z1) / 2 + dz, 0.8, C["silver"])
    view.words("POWER", 3.6, (y0 + y1) / 2, z1 + 2.0, C["crease"])
    return view


def back():
    """The back as seen from behind: the vents, the two openings with their boards' edges, and the television's round socket."""
    view = View("back", -L.HALF, L.HALF, 0.0, 80.0, C["side"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    b, black = L.BACK, C["socket"]
    view.fill(-L.HALF, L.HALF, 0.0, L.SEAM[1] - L.LIP, C["low"])
    view.fill(-L.HALF, L.HALF, L.SEAM[1] - 0.5, L.SEAM[1] + 0.3, C["crease"])
    x, step, count, z0, z1 = b["vents"]
    for k in range(count):
        view.fill(x + step * k - 0.9, x + step * k + 0.9, z0, z1, black, r=0.8)
    z0, z1 = b["z"]
    for (x0, x1), edge in zip(b["openings"], ("silver", "crease")):
        view.fill(x0, x1, z0, z1, black)
        view.fill(x0 + (x1 - x0) * 0.2, x1 - (x1 - x0) * 0.2, 15.0, 20.0, tone(0.8, C[edge]))
    x, r, z0, middle = b["din"]
    view.disc(x, middle, r, black)
    view.fill(x - r, x + r, z0, middle, black)
    return view


# ---- The television and the cartridge --------------------------------------------------------------------------------

def television():
    """The set's dark face: round the tube, and the controls at its right with their dark window and one light button."""
    x0, x1, z0, z1 = L.TV["face"]
    view = View("tv", x0, x1, z0, z1, C["surround"])
    a, b = L.TV["controls"]
    view.fill(a, b, z0, z1, C["controls"])
    view.fill(a - 1.2, a + 0.8, z0, z1, tone(0.6, C["controls"]))
    middle = (a + b) / 2
    view.fill(a + 11.0, b - 11.0, 178.0, 244.0, C["tvblack"], r=4.0)
    view.fill(middle - 12.0, middle + 12.0, 152.0, 164.0, C["silver"], r=3.0)
    for k in range(9):                                          # the loudspeaker's slots
        view.fill(a + 11.0, b - 11.0, 46.0 + 10.0 * k, 51.0 + 10.0 * k, C["tvblack"])
    return view


def shaded_words(view, text, size, x, z, upper, lower):
    """A word whose colour runs from upper to lower."""
    probe = Image.new("L", view.img.size, 0)
    x, y = view.p(*view.at(x, z))
    font = ImageFont.truetype(FONTS + BOLD, round(size * view.sx))
    ImageDraw.Draw(probe).text((x, y), text, font=font, fill=255, anchor="mm")
    a, b = y - size * view.sy * 0.36, y + size * view.sy * 0.36
    ramp = Image.new("RGBA", view.img.size)
    d = ImageDraw.Draw(ramp)
    for row in range(ramp.height):
        t = min(1.0, max(0.0, (row - a) / max(1.0, b - a)))
        d.line([(0, row), (ramp.width, row)], fill=tuple(round(p + (q - p) * t) for p, q in zip(upper, lower)) + (255,))
    view.img.paste(ramp, (0, 0), probe)


def framed(view, x0, x1, z0, z1):
    """A label's black ground in its orange and yellow frame."""
    view.fill(x0, x1, z0, z1, C["stripe_orange"], r=2.4)
    view.fill(x0 + 1.0, x1 - 1.0, z0 + 1.0, z1 - 1.0, C["stripe_yellow"], r=1.8)
    view.fill(x0 + 2.0, x1 - 2.0, z0 + 2.0, z1 - 2.0, C["black"], r=1.2)


def cartridge():
    """The cartridge's front: its label in Spectravideo's frame, the grip that bites into it, the ribs and the opening at its foot."""
    w, _, high = L.CART["size"]
    view = View("cart", -w / 2, w / 2, 0.0, high, C["cart"])
    framed(view, -25.0, 25.0, 23.0, 66.0)
    view.fill(-13.6, 13.6, 57.5, 73.5, C["cart"], r=2.0)
    view.fill(-10.6, 10.6, 60.5, 73.0, C["cartdark"], r=0.8)
    for k in range(4):
        view.fill(-10.0, 10.0, 63.0 + 2.6 * k, 63.6 + 2.6 * k, tone(1.3, C["cart"]))
    shaded_words(view, "COMET", 11.0, 0.0, 50.6, C["stripe_yellow"], C["stripe_orange"])
    shaded_words(view, "COURIER", 8.6, 0.0, 42.0, C["stripe_yellow"], C["stripe_orange"])
    k = 36.0 / 512.0
    view.ink("spectravideo", C["white"], lambda px, down: ((px - 282.0) * k, 34.6 - (down - 59.0) * k))
    for name, up, down, left, right in L.STRIPES:
        view.fill((left - 282.0) * k, (right - 282.0) * k, 34.6 - (down - 57.0) * k, 34.6 - (up - 57.0) * k, C[name])
    for z in (9.0, 12.4, 15.8):
        view.fill(-w / 2, w / 2, z, z + 0.8, C["cartdark"])
    view.fill(-25.0, 25.0, 0.0, 6.0, C["cartdark"])
    return view


def cartridge_top():
    w, thick, _ = L.CART["size"]
    view = View("carttop", -w / 2, w / 2, -thick / 2, thick / 2, C["cart"])
    framed(view, -25.6, 25.6, -7.4, 7.4)
    shaded_words(view, "COMET COURIER", 5.6, 0.0, 0.0, C["stripe_yellow"], C["stripe_orange"])
    return view


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["side"])
    for view in (top(), front(), right(), back(), television(), cartridge(), cartridge_top()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 26, y - 26, x + 26, y + 26], fill=C[name])
    atlas.save(os.path.join(out, "spectravideo_print.png"))
    screens.screen(0).save(os.path.join(out, "spectravideo_screen.png"))
    print("spectravideo_print.png", atlas.size, "spectravideo_screen.png", L.SCREEN_PX)


if __name__ == "__main__":
    main()
