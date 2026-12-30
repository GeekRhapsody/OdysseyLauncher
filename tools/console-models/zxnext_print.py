"""The ZX Spectrum Next card's printing, for the console theme's model (zxnext.py). zxnext_layout.py has the measurements and where each
part is in the atlas.

Writes two images into a folder:
- zxnext_print.png: the computer seen from above with its right end laid flat (the grooves, the vents, the logo, every key's gloss block
  and matt pad with its legends), its back with the sockets and their names, its front with the joystick sockets, its left end; the
  panel's front; swatches. The logo is sinclair_logo.svg (public domain); the legends are set in Century Gothic, the nearest face to the
  real ones here, each where the photograph from above, flattened, has it.
- zxnext_screen.png: the panel's glass with the start-up menu, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow, numpy; ImageMagick for the logo):

    python tools/console-models/zxnext_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_print as c64_print  # noqa: E402
import zxnext_layout as L  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from zx_spectrum_print import words as line_of_type  # noqa: E402
from zxnext_screens import Game, screen  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
HEAVY = "GOTHICB.TTF"


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions and with its lettering."""

    def __init__(self, region, x0, x1, y0, y1, ground):
        super().__init__(L.REGIONS[region], x0, x1, y0, y1, ground)

    def words(self, text, x, y, capitals, colour, anchor="m", face=HEAVY, across=0.94, width=None):
        """A line of type by its capitals' height, their middle at y."""
        a, b = self.at(x, y - capitals / 2)
        line_of_type(self, text, a, b, capitals, colour, anchor, across, face, width)

    def way(self, points, thick, colour):
        self.line([self.at(*p) for p in points], colour, thick)


# ---- The keys --------------------------------------------------------------------------------------------------------

def pad_outline(x0, x1, middle, k=L.KEY, steps=20):
    """A pad's outline: a stadium cut flat at its back, its two back corners eased. Clockwise from its back left."""
    r, flat = k["r"], k["flat"]
    a = math.asin(flat / r)
    turn = [a - (math.pi + 2 * a) * t / steps for t in range(steps + 1)]
    points = [(x1 - r + r * math.cos(v), middle + r * math.sin(v)) for v in turn if v >= -math.pi / 2 - 1e-6]
    points += [(x0 + r + r * math.cos(v), middle + r * math.sin(v)) for v in turn if v <= -math.pi / 2 + 1e-6]
    return points


def sign(view, ch, x, y, colour):
    """One of the signs beside a word, drawn: the face's own are too light."""
    if ch == "^":
        view.way([(x, y - 1.0), (x, y + 1.1)], 0.34, colour)
        view.way([(x - 0.7, y + 0.4), (x, y + 1.2), (x + 0.7, y + 0.4)], 0.34, colour)
    elif ch in "_-":
        view.way([(x - 1.0, y), (x + 1.0, y)], 0.42, colour)
    else:
        view.words(ch, x, y, 2.4 if ch in "!@#$%&'()" else 1.9, colour)


def block_graphic(view, name, x, y):
    """The character a digit gives with GRAPH: a white line round it, the quarters it fills in white."""
    s, line = 1.6, 0.32
    view.fill(x - s, x + s, y - s, y + s, C["legend"])
    view.fill(x - s + line, x + s - line, y - s + line, y + s - line, C["block"])
    for k, on in enumerate(L.BLOCKS[name]):
        if on == "1":
            view.fill(x - s * (1 - k % 2), x + s * (k % 2), y - s * (k // 2), y + s * (1 - k // 2), C["legend"])


def over(view, key):
    """The words on a key's gloss part, over its pad."""
    first, second = L.OVER[key.name].split("|", 1)
    x, a, b = key.x, key.back - 2.0, key.back - 3.85
    if key.name == "0":                                       # BLACK stands dark in a white box
        view.fill(x - 3.7, x + 3.7, a - 1.15, a + 1.15, C["legend"])
        view.words(first, x, a, 1.6, tone(1.6, C["block"]))
    elif first:
        view.words(first, x + (0.9 if second and second in "[]{|}\\" else 0.0), a, 1.6, C["legend"])
    if second and second in "[]{|}\\~":
        if second == "~":
            view.way([(x - 1.9, b - 0.3), (x - 0.7, b + 0.7), (x + 0.5, b - 0.3), (x + 1.7, b + 0.7)], 0.34, C["legend"])
        else:
            view.words(second, x - 2.6, b + 0.2, 1.5, C["legend"])
    else:
        view.words(second, x, b, 1.6, C["legend"])


def character(view, key):
    """A letter's or digit's pad: its words, its sign and the character it's named after."""
    x, back = key.x, key.back
    if key.name in L.ON:
        lines = L.ON[key.name].split("|")
        for k, word in enumerate(lines):
            view.words(word, x, back - 7.7 - 2.3 * k, 1.75, C["legend"], face=HEAVY)
    if key.name in L.BLOCKS:
        block_graphic(view, key.name, x - 2.5, back - 9.0)
    if key.name in L.BESIDE:
        digit = key.name.isdigit()
        far = (3.7 if digit else 3.4) - 0.5 * (len(L.BESIDE[key.name]) - 1)
        y = back - (9.0 if digit else 10.0)
        if len(L.BESIDE[key.name]) > 1:
            view.words(L.BESIDE[key.name], x + far + 0.5, y, 1.7, C["legend"])
        else:
            sign(view, L.BESIDE[key.name], x + far, y, C["legend"])
    view.words(key.name, x, back - 13.9, 3.2, C["legend"])
    if key.name == "0":
        view.way([(x - 1.0, back - 15.0), (x + 1.0, back - 12.8)], 0.4, C["legend"])


def arrow(view, x, y, dx, dy):
    """A cursor key's outlined arrow, pointing along (dx, dy)."""
    points = [(3.1, 0.0), (0.4, 2.45), (0.4, 1.05), (-3.1, 1.05), (-3.1, -1.05), (0.4, -1.05), (0.4, -2.45)]
    at = [(x + a * dx - b * dy, y + a * dy + b * dx) for a, b in points]
    view.way(at + at[:2], 0.62, C["legend"])


ARROWS = dict(left=(-1, 0), right=(1, 0), up=(0, 1), down=(0, -1))


def legends(view, key):
    if key.name in L.OVER:
        over(view, key)
        character(view, key)
    elif key.name in ARROWS:
        arrow(view, key.x, key.back - 11.5, *ARROWS[key.name])
    elif key.name in L.WORDS:
        lines = L.WORDS[key.name].split("|")
        for k, word in enumerate(lines):
            view.words(word, key.x - (1.3 if key.name in ("caps", "true") else 0.0), key.back - (9.0 if len(lines) == 1 else 7.9 + 2.25 * k), 1.75,
                       C["legend"])
    elif key.name in ";\",.":
        view.words({'"': "\u201d"}.get(key.name, key.name), key.x, key.back - 10.2 - (0.9 if key.name in ",." else 0.0), 3.0, C["legend"])


def rise(view, points):
    """The light a pad's standing front edge catches."""
    n = len(points)
    view.way(points[n // 8: n - n // 8], 0.5, C["rise"])


def keyboard(view):
    k = L.KEY
    view.fill(L.KEYS_X, L.KEYS_X + L.ACROSS * L.U, L.KEYS_Y - 5 * L.U, L.KEYS_Y, C["gap"])
    for key in L.keyboard():
        view.fill(key.x0 + k["gap"], key.x1 - k["gap"], key.back - L.U + k["gap"], key.back - k["gap"], C["block"], r=0.5)
        points = pad_outline(key.x0 + k["side"], key.x1 - k["side"], key.back - k["centre"])
        view.poly(points, C["pad"])
        rise(view, points)
        legends(view, key)
    a, b = (L.KEYS_X + v * L.U for v in L.ENTER["x"])
    right, back = L.KEYS_X + L.ACROSS * L.U, L.KEYS_Y - L.U
    view.fill(a + k["gap"], right - k["gap"], back - 2 * L.U + k["gap"], back - k["gap"], C["block"], r=0.5)
    view.fill(b + k["gap"], right - k["gap"], back - 2 * L.U + k["gap"], back - L.U - k["gap"], C["block"], r=0.5)
    points = enter_outline()
    view.poly(points, C["pad"])
    view.way(points[8:-3], 0.5, C["rise"])
    view.words("ENTER", 82.6, back - L.U - 9.2, 1.75, C["legend"])


def enter_outline():
    """ENTER's pad, an L with its corners rounded, clockwise from its back left."""
    k = L.KEY
    a, b = (L.KEYS_X + v * L.U + k["side"] for v in L.ENTER["x"])
    right, back = L.KEYS_X + L.ACROSS * L.U - k["side"], L.KEYS_Y - L.U
    top, step, low, r = back - 5.0, back - L.U - 5.0, back - 2 * L.U + k["centre"] - 8.95, 7.95
    bend = lambda cx, cy, a0, a1, n=5: [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * t / n)),  # noqa: E731
                                         cy + r * math.sin(math.radians(a0 + (a1 - a0) * t / n))) for t in range(n + 1)]
    return ([(a + 1.2, top), (right - 1.8, top), (right - 0.4, top - 1.6)] + bend(right - r, low + r, 0, -90) + bend(b + r, low + r, -90, -180)
            + [(b + 0.6, step - 1.2), (b + 1.8, step), (a - 0.6, step), (a, step + 0.8)])


# ---- The computer ----------------------------------------------------------------------------------------------------

def logo(view):
    """sinclair, raised in gloss black, and the machine's name in red under it."""
    g, w = L.LOGO, L.LOGO["width"]
    wide = round(w * view.sx)
    tall = round(w * 519.3 / 3840 * view.sy)
    letters = mask("sinclair_logo.svg", round(wide * 519.3 / 3840)).resize((wide, tall), Image.LANCZOS)
    px, py = view.p(*view.at(g["x"], g["y"]))
    for dx, dy, ink in ((0.4, 0.45, C["dark"]), (-0.28, -0.32, tone(2.1, C["case"])), (0, 0, C["gap"])):
        view.img.paste(ink + (255,), (round(px + dx * view.sx), round(py - tall + dy * view.sy)), letters)
    view.words("ZX Spectrum Next", g["x"], g["name_y"] + 1.75, 3.5, C["name"], "l", "arialbd.ttf", width=g["name_width"])


def vents(view):
    """The ribs along the back edge: dark slots, each with a glint at its front end."""
    v = L.VENTS
    a, b = v["x"]
    for k in range(v["count"]):
        x = a + (b - a) * k / (v["count"] - 1)
        view.fill(x - v["width"] / 2, x + v["width"] / 2, v["y"], L.DEPTH + 1, C["dark"], r=0.7)
        view.disc(x, v["y"] + 0.1, 0.55, C["glint"])


def top():
    """The computer from above, its right end laid flat (zxnext_layout.unrolled)."""
    view = View("top", L.LEFT, L.UNROLLED, 0.0, L.DEPTH, C["case"])
    for x0, x1 in ((L.LEFT, L.KEYS_X), (L.KEYS_X + L.ACROSS * L.U, L.UNROLLED)):
        for y in L.GROOVES:
            view.fill(x0, x1, y - 0.42, y + 0.42, C["groove"])
            view.fill(x0, x1, y - 0.72, y - 0.42, C["edge"])
    # Under each coloured bar, its colour: half a pixel deep in the grid, the bar has gaps there, which would show as dots.
    b = L.BAR
    ends = [L.unrolled(x, L.TOP - drop) for x, drop in ((b["x"], L.curl(b["x"])), (L.curl(b["drop"], "drop"), b["drop"]))]
    for name, y in zip(L.BARS, L.GROOVES[1:5]):
        view.fill(*ends, y - b["width"] / 2, y + b["width"] / 2, C[name], r=b["width"] / 2)
    keyboard(view)
    logo(view)
    vents(view)
    x, y, r = L.LIGHT
    view.disc(x, y, r + 0.7, C["gap"])
    view.disc(x, y, r, C["light"])
    view.disc(x, y + 0.2, r * 0.55, (255, 158, 96))
    return view


def dee(view, x, z, w, h, colour):
    """A D-shaped socket's outline, wide at its top."""
    a, b, c = w / 2, w / 2 - h * 0.17, h / 2
    view.poly([(x - a, z + c), (x + a, z + c), (x + b, z - c), (x - b, z - c)], colour)


def pins(view, x, z, rows, pitch, r, colour):
    for row, count in enumerate(rows):
        for k in range(count):
            view.disc(x + pitch * (k - (count - 1) / 2), z + 1.4 * (len(rows) - 1) - 2.8 * row, r, colour)


def front():
    """The lower part's front: the seam, stepping up round the two joystick sockets."""
    view = View("front", L.LEFT, L.RIGHT, 0.0, L.TOP, C["wall"])
    s, (a, b) = L.SEAM, L.SEAM["step"]
    for low, colour, thick in ((-0.55, C["edge"], 0.4), (0.0, C["groove"], 0.7)):
        view.way([(L.LEFT, s["z"] + low), (a, s["z"] + low), (a + 1.5, s["up"] + low), (b - 1.5, s["up"] + low), (b, s["z"] + low),
                  (L.RIGHT, s["z"] + low)], thick, colour)
    j = L.JOYSTICKS
    for k, x in enumerate(j["x"]):
        w, h = j["size"]
        dee(view, x, j["z"], w + 1.6, h + 1.6, C["wall"])
        dee(view, x, j["z"], w, h, C["metal"])
        dee(view, x, j["z"], w - 1.2, h - 1.2, C["dark"])
        pins(view, x, j["z"], (5, 4), 2.77, 0.55, C["metal"])
        view.words(f"JOY {k + 1}", x + (-16.0 if k == 0 else 16.5), j["z"] - 1.4, 2.3, C["mark"])
    return view


def back():
    """The back, seen from behind: its left is the computer's right end."""
    view = View("back", -L.RIGHT, -L.LEFT, 0.0, L.TOP + 1.0, C["wall"])
    b, ink = L.BACK, C["legend"]
    vent = L.VENTS
    for k in range(vent["count"]):
        x = -(vent["x"][0] + (vent["x"][1] - vent["x"][0]) * k / (vent["count"] - 1))
        view.fill(x - vent["width"] / 2, x + vent["width"] / 2, L.TOP - vent["down"], L.TOP + 1, C["dark"], r=0.6)
    view.fill(-L.RIGHT, -L.LEFT, L.SEAM["back"] - 0.3, L.SEAM["back"] + 0.3, C["groove"])
    x0, x1, z0, z1 = b["door"]
    view.fill(-x0, -x1, z0, z1, C["groove"])
    view.fill(-x0 + 0.5, -x1 - 0.5, z0 - 2.0, z1 - 0.6, C["wall"])
    x, z = b["power"]
    view.disc(-x, z, 6.1, C["dark"])
    view.disc(-x, z - 0.4, 3.6, tone(1.5, C["dark"]))
    view.disc(-x, z, 1.0, C["metal"])
    view.words("DC 9V  - o +", -x, z - 9.0, 2.0, ink)
    x, z = b["hdmi"]
    view.fill(-x - 8.0, -x + 8.0, z - 3.2, z + 3.2, C["metal"], r=1.0)
    view.fill(-x - 7.3, -x + 7.3, z - 2.5, z + 2.5, C["dark"], r=0.8)
    view.words("DIGITAL VIDEO", -x, z - 5.6, 1.9, ink, width=16.6)
    view.words("DIGITAL VIDEO DEBUG", -9.6, 20.0, 2.0, ink, "r")
    for x in b["usb"]:
        view.fill(-x - 5.0, -x + 5.0, b["usb_z"] - 2.5, b["usb_z"] + 2.5, C["groove"], r=2.0)
        view.fill(-x - 3.7, -x + 3.7, b["usb_z"] - 1.3, b["usb_z"] + 1.3, C["dark"], r=0.8)
    view.words("USB", -b["usb"][0] - 6.6, b["usb_z"], 2.0, ink, "r")
    for name in ("ear", "audio"):
        x, z = b[name]
        view.disc(-x, z, 5.0, C["dark"])
        view.disc(-x, z, 3.3, C["metal"])
        view.disc(-x, z, 1.8, C["dark"])
    x, z = b["ear"]
    view.words("EAR", -x - 6.2, z - 2.0, 2.0, ink, "r")
    view.words("MIC", -x - 6.2, z - 4.8, 2.0, ink, "r")
    x, z = b["audio"]
    view.words("AUDIO", -x + 6.2, z - 2.0, 2.0, ink, "l")
    view.words("OUT", -x + 6.2, z - 4.8, 2.0, ink, "l")
    x, z = b["vga"]
    view.fill(-x - 16.2, -x + 16.2, z - 3.2, z + 3.2, C["metal"], r=1.6)
    dee(view, -x, z, 17.6, 9.6, C["metal"])
    dee(view, -x, z, 15.6, 7.6, C["dark"])
    pins(view, -x, z + 0.4, (5, 5, 5), 2.3, 0.42, C["metal"])
    for x in b["screws"]:
        view.disc(-x, z, 2.2, C["dark"])
        view.disc(-x, z, 1.5, C["metal"])
    view.words("RGB/VGA", -b["vga"][0], z - 8.2, 2.0, ink)
    x, z = b["mouse"]
    view.disc(-x, z, 6.2, C["dark"])
    view.disc(-x, z, 5.0, tone(2.2, C["dark"]))
    for k in range(6):
        view.disc(-x + 2.7 * math.cos(math.radians(60 * k)), z + 2.7 * math.sin(math.radians(60 * k)), 0.6, C["dark"])
    view.words("KEYBOARD/MOUSE", -x, z - 8.5, 2.0, ink)
    return view


def left():
    """The left end, seen from the left: its front at the right."""
    view = View("left", -L.DEPTH, 0.0, 0.0, L.TOP, C["wall"])
    ink = C["legend"]
    view.fill(-L.NOTCHES[1][0], 0.0, L.SEAM["z"] - 0.3, L.SEAM["z"] + 0.3, C["groove"])
    view.fill(-L.DEPTH, -L.NOTCHES[1][0], L.SEAM["back"] - 0.3, L.SEAM["back"] + 0.3, C["groove"])
    for a, b in L.NOTCHES:
        view.fill(-b, -a, L.SEAM["back"], L.TOP, C["dark"], r=0.6)
    s = L.SD
    view.fill(-s["y"][1], -s["y"][0], s["z"] - s["h"] / 2, s["z"] + s["h"] / 2, C["dark"], r=1.2)
    for y in L.BUTTONS.values():
        view.disc(-y, L.BUTTON["z"], L.BUTTON["r"] + 0.5, C["dark"])
    view.words("RESET", -L.BUTTONS["reset"] - 5.4, L.BUTTON["z"], 2.2, ink, "r")
    view.words("DRIVE", -L.BUTTONS["drive"], L.BUTTON["z"] + 5.6, 2.2, ink)
    view.words("SD", -s["y"][1] + 2.4, s["z"] + 4.4, 2.2, ink)
    view.words("NMI", -L.BUTTONS["nmi"], L.BUTTON["z"] + 5.6, 2.2, ink)
    return view


# ---- The panel -------------------------------------------------------------------------------------------------------

def panel():
    """The panel's front: its frame, the dark rim round the picture and its row of buttons, their bar a wave."""
    p = L.PANEL
    view = View("panel", -p["half"], p["half"], p["low"], p["high"], C["frame"])
    w, h = p["picture"][0] / 2 + p["rim"], p["picture"][1] / 2 + p["rim"]
    view.fill(-w - 1.2, w + 1.2, p["middle"] - h - 1.2, p["middle"] + h + 1.2, tone(1.35, C["frame"]))
    view.fill(-w, w, p["middle"] - h, p["middle"] + h, C["rim"])
    z = p["low"] + 9.0
    wave = [(46.0 + 128.0 * t / 60, z + 1.6 * math.cos(2 * math.pi * 5 * t / 60)) for t in range(61)]
    view.way(wave, 3.6, C["rim"])
    for k in range(5):
        view.disc(58.6 + 25.6 * k, z + 8.0, 1.7, C["mark"])
    return view


# ---- Main ------------------------------------------------------------------------------------------------------------

def print_atlas(out):
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), back(), front(), left(), panel()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 24, y - 24, x + 24, y + 24], fill=C[name])
    path = os.path.join(out, "zxnext_print.png")
    atlas.save(path, optimize=True)
    print(path)


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    print_atlas(out)
    path = os.path.join(out, "zxnext_screen.png")
    screen(Game(made_up), 0).save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], os.path.abspath(sys.argv[2]))
