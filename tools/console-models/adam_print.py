"""The Coleco ADAM card's printing, for the console theme's model (adam.py). adam_layout.py has the measurements and where each part is in
the atlas.

Writes two images into a folder:
- adam_print.png: the memory console seen from above (its badge, vents, lid and cartridge slot), its front with the drive's window, its
  ends and its back; the keyboard's slope with its badge, the dark gaps round its keys and every legend; the controller's face, drawn by
  colecovision_print.py in this card's colours; the television's front; the data pack; swatches. The ADAM logo is a public domain one's
  outlines (adam_lettering.svg), the keys' legends are strokes (coco_layout.py's letters), other small words are in Windows' fonts.
- adam_screen.png: the glass with the word processor, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow, numpy, scipy):

    python tools/console-models/adam_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adam_layout as L  # noqa: E402
import adam_screens as screens  # noqa: E402
import colecovision_layout as pad_layout  # noqa: E402
import colecovision_print as pad_print  # noqa: E402
import commodore_64_print as c64_print  # noqa: E402
from coco_layout import LETTERS  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
BOLD, LIGHT = "arialbd.ttf", "bahnschrift.ttf"
# The badges' colours, from their left end to their right one, as in the photographs.
RAINBOW = ((0.0, (124, 38, 88)), (0.14, (132, 42, 56)), (0.26, (144, 70, 38)), (0.4, (128, 100, 34)), (0.56, (110, 120, 42)), (0.7, (52, 112, 70)),
           (0.84, (26, 106, 124)), (1.0, (26, 98, 162)))
# The second sign on a key with two, above the other.
SIGNS = {"\\": "|", "1": "!", "2": "@", "3": "#", "4": "$", "5": "%", "6": "_", "7": "&", "8": "*", "9": "(", "0": ")", "-": "`", "+": "=", "^": "~",
         "[": "{", "]": "}", ";": ":", "'": '"', ",": "<", ".": ">", "/": "?"}


FIGURES = {"*": [[(3, 0.4), (3, 3.6)], [(0.4, 1.1), (5.6, 2.9)], [(0.4, 2.9), (5.6, 1.1)]],
           "#": [[(2.2, 0.2), (2.8, 3.8)], [(3.8, 0.2), (4.4, 3.8)], [(0.8, 1.4), (5.4, 1.4)], [(1.2, 2.7), (5.8, 2.7)]]}


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions."""

    def __init__(self, region, x0, x1, y0, y1, ground, up=True):
        super().__init__(L.REGIONS[region], x0, x1, y0, y1, ground, up)

    def fitted(self, words, font, x0, x1, y, size, colour):
        """Words size tall, set to reach from x0 to x1, their middle at y."""
        f = ImageFont.truetype(FONTS + font, 160)
        a, b, c, d = f.getbbox(words)
        mask = Image.new("L", (c - a, d - b), 0)
        ImageDraw.Draw(mask).text((-a, -b), words, font=f, fill=255)
        (px, py), (qx, qy) = self.p(*self.at(x0, y + size / 2)), self.p(*self.at(x1, y - size / 2))
        mask = mask.resize((max(1, round(abs(qx - px))), max(1, round(abs(qy - py)))), Image.LANCZOS)
        self.img.paste(colour + (255,), (round(min(px, qx)), round(min(py, qy))), mask)

    def logo(self, x0, x1, y0, y1, colour):
        """ADAM in a box."""
        loops = L.outlines("adam")
        tall = max(b for loop in loops for _, b in loop)
        mask = Image.new("L", self.img.size, 0)
        for loop in loops:                                      # a letter's counter takes away from it
            one = Image.new("L", mask.size, 0)
            ImageDraw.Draw(one).polygon([self.p(*self.at(x0 + a / 100 * (x1 - x0), y1 - b / tall * (y1 - y0))) for a, b in loop], fill=255)
            mask = c64_print.ImageChops.difference(mask, one)
        self.img.paste(colour + (255,), (0, 0), mask)

    def letters(self, words, x, y, w, h, colour, thick=0.42):
        """Capitals w x h in strokes, about (x, y)."""
        pitch = w * 1.24
        for k, ch in enumerate(words):
            for stroke in LETTERS.get(ch, ()):
                x0 = x + pitch * (k - (len(words) - 1) / 2)
                at = [self.at(x0 + (a / 6 - 0.5) * w, y + (b / 4 - 0.5) * h) for a, b in stroke]
                self.line(at, colour, thick)
                for p in at:
                    self.circle(*p, thick / 2, colour)


def between(stops, t):
    for (t0, a), (t1, b) in zip(stops, stops[1:]):
        if t <= t1:
            return tuple(round(p + (q - p) * (t - t0) / (t1 - t0)) for p, q in zip(a, b))
    return stops[-1][1]


def badge(view, box, band, second=None):
    """A badge: ADAM on grey, then the maker's line over a band that runs through the colours, on black."""
    x0, x1, y0, y1 = box
    a, b = band
    view.fill(x0, x1, y0, y1, C["strip"], r=0.8)
    start = x0 + 28.6
    view.fill(x0, start - 1.0, a, b, (58, 62, 70))
    for k in range(120):
        t = k / 120
        view.fill(start + (x1 - start) * t, start + (x1 - start) * (t + 0.012) if k < 119 else x1, a, b, between(RAINBOW, t))
    tall = b - a
    view.logo(x0 + 3.4, x0 + 22.6, a + tall * 0.16, a + tall * 0.84, C["white"])
    view.fitted("The COLECOVISION Family Computer System", LIGHT, start + 2.2, start + 108.0, (a + b) / 2, tall * 0.74, C["white"])
    if second:
        view.fitted(second, LIGHT, start + 2.2, start + 40.0, a - 3.2, 3.0, C["white"])


# ---- The memory console ----------------------------------------------------------------------------------------------

def slot(view):
    """The cartridge slot's sunk frame, and the two switches beside it."""
    s = L.SLOT
    x0, x1, y0, y1 = s["frame"]
    view.fill(x0, x1, y0, y1, C["crease"], r=1.0)
    view.fill(x0 + 0.8, x1 - 0.8, y0 + 0.8, y1 - 0.8, tone(0.97, C["case"]), r=1.0)
    view.fill(*s["x"], *s["y"], C["slot"])
    for reset, word in zip(L.RESETS, ("COMPUTER", "CARTRIDGE")):
        x0, x1 = reset["x"]
        view.fill(x0, x1, *reset["y"], C["slot"])
        view.words(word, 2.5, (x0 + x1) / 2, reset["y"][0] - 2.4, C["crease"], font=BOLD)
    view.words("INSERT CARTRIDGE HERE", 2.3, sum(s["x"]) / 2, 26.0, C["crease"], font=BOLD)


def top():
    """The memory console from above."""
    case, crease, half = C["case"], C["crease"], L.HALF
    view = View("top", -half, half, 0.0, L.DEPTH, case)
    for k in range(54):                                         # a little lighter towards the back, as nothing else shades it
        view.fill(-half, half, 5.0 * k, L.DEPTH, tone(0.955 + 0.05 * k / 53, case))
    view.fill(-half, half, 0.0, L.BAND, C["band"])
    view.fill(-half, half, L.BAND - 0.5, L.BAND + 0.4, tone(0.9, C["band"]))
    lid = L.LID
    (x0, x1), back = lid["x"], lid["back"]
    view.line([view.at(*p) for p in ((x0, 0.0), (x0, back - 3.0), (x0 + 3.0, back), (x1 - 3.0, back), (x1, back - 3.0), (x1, 0.0))], crease, 0.9)
    view.line([view.at(L.DOORS[1], 0.0), view.at(L.DOORS[1], L.BAND)], C["line"], 0.9)
    for x in lid["x"]:
        view.line([view.at(x, 0.0), view.at(x, L.BAND)], C["line"], 0.9)
    view.fill(*lid["notch"], tone(0.8, case), r=1.4)
    v = L.VENTS
    for x, count, y0, y1 in v["rows"]:
        for k in range(count):
            view.fill(x + v["pitch"] * k - v["wide"] / 2, x + v["pitch"] * k + v["wide"] / 2, y0, y1, C["vent"], r=0.6)
    badge(view, L.STRIP, L.STRIP_BAND, "MEMORY CONSOLE")
    slot(view)
    x0, x1, y0, y1 = L.EJECT
    view.fill(x0 - 0.7, x1 + 0.7, y0 - 0.7, y1 + 0.7, C["line"])
    view.words("EJECT", 2.3, (x0 + x1) / 2 - 2.0, y0 - 2.4, C["line"], font=BOLD)
    return view


def front():
    """The front's left part: the drive's door and the empty bay's cover, dark windows in both, the drive's plate seen through the first."""
    ground = C["front"]
    view = View("front", -L.HALF, 50.0, L.LOW - 1.0, 103.0, ground)
    a, b = L.DOOR_Z
    for x0, x1 in zip(L.DOORS, L.DOORS[1:]):
        for line in ([(x0, a), (x1, a)], [(x0, b), (x1, b)], [(x0, a), (x0, b)], [(x1, a), (x1, b)]):
            view.line([view.at(*p) for p in line], C["line"], 1.0)
    low, high = L.WINDOW_Z
    for (x0, x1) in L.WINDOWS:
        view.fill(x0, x1, low, high, C["window"])
    for x0, _ in L.WINDOWS:
        view.words("DIGITAL DATA DRIVE", 2.4, x0 + 16.0, low + 3.6, tone(1.9, C["window"]), font=BOLD)
    x0, x1 = L.WINDOWS[0]
    middle = (x0 + x1) / 2
    view.fill(middle - 10.6, middle + 10.6, 58.0, 70.4, (92, 90, 84), r=0.6)
    for dx, z in ((-14.0, 75.0), (14.0, 75.0), (-33.0, 64.0), (33.0, 64.0), (-14.0, 53.6), (14.0, 53.6)):
        view.disc(middle + dx, z, 1.2, (96, 94, 90))
    return view


def vents():
    """The step under the front, right of the drives: its slits, and the socket the keyboard plugs into."""
    s = L.SKIRT
    x0, x1, pitch, z0, z1 = s["vents"]
    view = View("vents", 45.0, 212.0, 0.0, 16.0, C["skirt"])
    k0, k1, low, high = s["jack"]
    for k in range(int((x1 - x0) / pitch) + 1):
        x = x0 + k * pitch
        if not k0 - 3.0 < x < k1 + 3.0:
            view.fill(x - 1.1, x + 1.1, z0, z1, tone(0.45, C["skirt"]))
    view.fill(k0, k1, low, high, C["jack"])
    return view


def end(name):
    """One of its ends: taupe in front, the line between its halves, and where things plug in. From the side, y back."""
    view = View(name, 0.0, L.DEPTH, L.LOW - 1.0, 103.0, C["side"])
    if name == "left":                                          # its front is at the right
        view.at = lambda y, z, at=view.at: at(L.DEPTH - y, z)
    view.poly([(0.0, 0.0), (L.DEPTH, 0.0), (L.DEPTH, L.SEAM), (0.0, L.SEAM)], C["low"])
    view.fill(0.0, L.DEPTH, L.SEAM - 0.5, L.SEAM + 0.5, C["crease"])
    view.fill(0.0, L.BAND, 0.0, 110.0, C["band"])
    port = L.PORT if name == "right" else L.LEFT_PORT
    (y0, y1), (z0, z1) = port["y"], port["z"]
    view.fill(y0, y1, z0, z1, C["crease"])
    view.fill(y0 + 3.0, y1 - 3.0, z0 + 3.0, z1 - 1.0, C["jack"])
    return view


def back():
    """The back, seen from behind: its panel with the channel switch, the television's and the monitor's sockets and the auxiliary one."""
    view = View("back", -L.HALF, L.HALF, L.LOW - 1.0, 103.0, C["side"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    view.fill(-L.HALF, L.HALF, 0.0, L.SEAM, C["low"])
    view.fill(-L.HALF, L.HALF, L.SEAM - 0.5, L.SEAM + 0.5, C["crease"])
    (x0, x1), (z0, z1) = L.PANEL["x"], L.PANEL["z"]
    view.fill(x0, x1, z0, z1, C["crease"])
    view.fill(x0 + 4.0, x1 - 4.0, z0 + 1.0, z1 - 8.0, tone(0.96, C["side"]))
    view.fill(x1 - 32.0, x1 - 14.0, 57.0, 71.0, C["jack"])
    for x, r in ((x1 - 54.0, 8.6), (x1 - 78.0, 8.2), (x0 + 28.0, 9.6)):
        view.disc(x, 62.0, r, C["jack"])
        view.disc(x, 62.0, r * 0.42, C["crease"])
    return view


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def arrow(view, x, y, way, ink):
    dx, dy = dict(up=(0, 1), down=(0, -1), left=(-1, 0), right=(1, 0))[way]
    view.line([view.at(x - 2.4 * dx, y - 2.4 * dy), view.at(x + 2.2 * dx, y + 2.2 * dy)], ink, 0.55)
    for s in (-1, 1):
        view.line([view.at(x + 2.6 * dx, y + 2.6 * dy), view.at(x + 0.6 * dx + 1.5 * s * dy, y + 0.6 * dy + 1.5 * s * dx)], ink, 0.55)


def legend(view, key):
    """A key's top and what stands on it."""
    x0, x1, u0, u1, _ = L.key_top(key)
    ground, ink = C[key.colour], C["white" if key.colour == "slate" else "ink"]
    view.fill(x0 - 1.4, x1 + 1.4, u0 - 1.4, u1 + 1.4, ground)
    cx, cy, name = (x0 + x1) / 2, (u0 + u1) / 2, key.name
    if name == "RETURN":                                        # its upper part, a row up
        view.fill(x1 - L.U + 6.1, x1 + 1.4, u0, u1 + L.U + 1.4, ground)
        view.letters(name, cx + 1.6, cy, 1.9, 1.9, ink, 0.4)
    elif key.colour == "slate":
        view.words(name, 6.0, cx, cy, ink, font=BOLD)
    elif name in ("up", "down", "left", "right"):
        arrow(view, cx, cy, name, ink)
    elif name.count("/") and len(name) > 1:
        above, below = name.split("/")
        for word, dy in ((above, 2.3), (below, -2.3)):
            view.letters(word, cx, cy + dy, min(1.75, 10.4 / len(word)), 2.0, ink, 0.4)
        view.fill(cx - 4.6, cx + 4.6, cy - 0.2, cy + 0.2, ink)
    elif " " in name:
        for word, dy in zip(name.split(), (1.7, -1.7)):
            view.letters(word, cx, cy + dy, 1.8, 2.0, ink, 0.4)
    elif len(name) > 1 and name != "space":
        view.letters(name, cx, cy, min(1.9, 10.6 / len(name)), 2.0, ink, 0.4)
    elif name in SIGNS:
        view.words(name, 4.6, x0 + 3.9, cy - 3.2, ink, font=BOLD)
        view.words(SIGNS[name], 4.6, x0 + 3.9, cy + 3.2, ink, font=BOLD)
    elif name != "space":
        view.letters(name, x0 + 3.6, cy + 2.6, 4.0, 3.5, ink, 0.85)


def deck():
    """The keyboard square to its slope: the badge, the sunk tray's edge, the gaps round the keys, and the keys' tops."""
    case = C["case"]
    view = View("deck", -191.0, 191.0, -34.0, 136.0, case)
    t = L.TRAY
    x, (u0, u1), s = t["x"], t["u"], t["slope"]
    view.fill(-x + s, x - s, u0 + s, u1 - s, tone(0.985, case), r=1.0)
    for box in L.WELLS:
        view.fill(*box, C["well"])
    badge(view, L.KB_STRIP, L.KB_BAND)
    x, u, r = L.LAMP
    view.disc(x, u, r + 0.5, C["crease"])
    view.disc(x, u, r, C["red"])
    view.words("POWER ON", 2.9, x + 14.5, u, C["crease"], font=BOLD)
    for key in L.keyboard():
        legend(view, key)
    return view


# ---- What stands round it --------------------------------------------------------------------------------------------

def tv():
    """The television's front: wood round a silver moulding, the dark surround, and the control panel at its right."""
    t = L.TV
    view = View("tv", -t["half"], t["half"], 0.0, t["high"], C["wood"])
    half, high = t["half"], t["high"]
    for k in range(26):                                         # the grain
        z = high * (k + 0.5) / 26
        view.fill(-half, half, z - 2.0, z + 1.0 + k % 3, tone(1.0 + 0.09 * math.sin(k * 2.4), C["wood"]))
    side, over = t["wood"]
    for inset, name in ((0.0, "mould"), (4.4, "mouldline"), (6.4, "mould"), (9.6, "mouldline")):
        view.fill(-half + side + inset, half - side - inset, over + inset, high - over - inset, C[name], r=8.0)
    x0, x1, z0, z1 = t["inner"]
    view.fill(x0, half - side - t["mould"], z0, z1, C["surround"], r=4.0)
    x0, x1, z0, z1 = t["panel"]
    view.fill(x0 + 2.0, t["split"] - 2.0, z0 + 2.0, z1 - 2.0, C["panel"])
    view.fill(t["split"] + 1.0, half - side - t["mould"] - 2.0, z0 + 2.0, z1 - 2.0, C["panel"])
    x0, x1, z, pitch, count = t["buttons"]
    for k in range(count):
        view.pill(x0, x1, z - pitch * k, 9.0, C["surround"])
        view.pill(x1 - 16.0, x1 - 2.5, z - pitch * k, 5.0, C["mouldline"])
    x0, x1, z0, z1 = t["grille"]
    view.fill(x0, x1, z1 + 2.0, z1 + 4.5, C["mouldline"])
    for k in range(int((z1 - z0) / 7.0)):
        view.fill(x0 + 4.0, x1 - 4.0, z0 + 7.0 * k, z0 + 7.0 * k + 3.4, C["grille"])
    for x, z, kind in t["knobs"]:
        if kind == "knob":
            view.disc(x, z, 8.5, C["surround"])
            view.disc(x, z, 4.5, C["mould"])
        else:
            view.fill(x - 10.0, x + 10.0, z - 4.0, z + 4.0, C["mouldline" if kind == "badge" else "surround"], r=2.0)
    return view


def pack():
    """The data pack's side: a cassette in clear plastic, its label a made-up game's, its two reels."""
    w, _, h = L.PACK["size"]
    view = View("pack", 0.0, w, 0.0, h, C["pack"])
    view.fill(3.0, w - 3.0, 14.0, h - 3.0, C["packdark"], r=2.0)
    view.fill(6.0, w - 6.0, 44.0, h - 5.0, C["label"], r=1.0)
    view.logo(9.0, 32.0, 50.2, 55.4, rgb("#2D93CC"))
    view.fitted("SUPER GAME PACK", BOLD, 35.0, 80.0, 52.8, 3.8, C["ink"])
    view.fitted("PYLON PATROL", "ariblk.ttf", 9.0, 72.0, 47.0, 3.6, C["red"])
    for x in (29.0, w - 29.0):
        view.disc(x, 30.0, 11.5, tone(0.6, C["pack"]))
        view.disc(x, 30.0, 5.6, C["white"])
        view.disc(x, 30.0, 3.6, C["packdark"])
    view.fill(41.0, w - 41.0, 24.0, 36.0, tone(0.75, C["pack"]))
    view.poly([(18.0, 0.0), (w - 18.0, 0.0), (w - 22.0, 13.0), (22.0, 13.0)], tone(1.2, C["pack"]))
    return view


def pad():
    """The controller's face: the ColecoVision's plate and windows, in white, its keys grey with this machine's own figures."""
    view = pad_print.View("pad", C["pad"])
    face, (w0, _), waist, k = pad_layout.FACE, pad_layout.WAIST["b"], pad_layout.WAIST["half"] - 0.6, pad_layout.KEYS
    half, (b0, b1) = face["half"], face["b"]
    across = lambda a, b: (b, -a)  # noqa: E731
    plate = [(-half, b0), (half, b0), (half, w0 - 2.0), (waist, w0 + 1.4), (waist, b1), (-waist, b1), (-waist, w0 + 1.4), (-half, w0 - 2.0)]
    view.line([across(*p) for p in [*plate, plate[0]]], C["padwell"], 0.7)
    x0, x1, y0, y1 = pad_layout.NAME
    for down, tint in ((0.12, "padwell"), (0.0, "crease")):
        view.ink("coleco", C[tint], lambda x, y, d=down: across(x0 + (x - 142.3) / 21.5 * (x1 - x0) + d, y1 - (y + 36.6) / 4.9 * (y1 - y0) - d))
    for name, a, b in pad_layout.key_middles():
        plain, h = name in "*#", k["half"]
        view.rect(b - h - 0.35, b + h + 0.35, -a - h - 0.35, -a + h + 0.35, C["padwell"], k["r"])
        view.rect(b - h, b + h, -a - h, -a + h, C["slate" if plain else "padkey"], k["r"])
        for stroke in FIGURES.get(name) or LETTERS[name]:
            view.line([across(a + (x / 6 - 0.5) * 5.4, b - 1.6 + (y / 4 - 0.5) * 5.4) for x, y in stroke], C["white"] if plain else tone(1.7, C["ink"]), 0.95)
    return view.reg


# ---- Main ------------------------------------------------------------------------------------------------------------

def main(out):
    os.makedirs(out, exist_ok=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), front(), vents(), end("right"), end("left"), back(), deck(), tv(), pack()):
        view.place(atlas)
    face = pad()
    face.paste(atlas)
    pad_print.margin(atlas, face.rect)
    d = ImageDraw.Draw(atlas)
    for places, colours in ((L.SWATCHES, C), (pad_layout.SWATCHES, {name: C[L.PAD_SWATCHES.get(name, "pad")] for name in pad_layout.SWATCHES})):
        for name, (x, y) in places.items():
            d.rectangle([x - 21, y - 21, x + 21, y + 21], fill=colours[name])
    for name, image in (("print", atlas), ("screen", screens.screen(0))):
        path = os.path.join(out, f"adam_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
