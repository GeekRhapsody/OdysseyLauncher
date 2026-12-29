"""The TI-99/4A card's printing, for the console theme's TI-99/4A model (ti99.py). ti99_layout.py has the measurements and
where each part is in the atlas.

Writes two images into a folder:
- ti99_print.png: the computer seen from above (the brushed aluminium, its vents and its words, the black panel with the
  card over the keys, each key's top with its legend, the module bay), each key's front with its character, its ends, its
  back and its front; the switch's ribs; the command module's label (a made-up game's, Odyssey); the joystick's top; the
  monitor's front; swatches. TI's words are ti99_lettering.svg; the legends are Arial (the machine's are a Helvetica), and
  "computer" and Solid State Software are Bahnschrift, stretched to the real ones' widths.
- ti99_screen.png: the glass with the title screen, the `video` material's texture: the video's first frame.

Run with the system Python (Pillow, numpy):

    python tools/console-models/ti99_print.py <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_print as c64_print  # noqa: E402
import ti99_layout as L  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from ti99_screens import title_glass  # noqa: E402
from windows_pc_print import FONTS, mix  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
WIDE = "bahnschrift.ttf"


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions and with this card's words."""

    def __init__(self, name, x0, x1, y0, y1, ground, up=True):
        super().__init__(L.REGIONS[name] if isinstance(name, str) else name, x0, x1, y0, y1, ground, up)

    def ink(self, name, colour, place=lambda x, y: (x, y)):
        """TI's words, at their places on the deck unless place moves them."""
        loops = [[self.p(*self.at(*place(*q))) for q in loop] for loop in L.outlines(name)]
        self.img.paste(colour + (255,), (0, 0), loops_mask(self.img.size, lambda x, y: (x, y), loops))

    def stretched(self, text, font, size, x0, x1, y, colour, weight=None):
        """Text from x0 to x1, its middle at y, its letters as much wider or narrower as that takes."""
        face = ImageFont.truetype(FONTS + font, 96)
        if weight:
            face.set_variation_by_axes([weight, 100])
        a, b, c, d = face.getbbox(text)
        word = Image.new("L", (c - a, d - b), 0)
        ImageDraw.Draw(word).text((-a, -b), text, font=face, fill=255)
        (px, py), (qx, _) = self.p(*self.at(x0, y)), self.p(*self.at(x1, y))
        word = word.resize((round(abs(qx - px)), max(1, round(size * self.sy))), Image.LANCZOS)
        self.img.paste(colour + (255,), (round(min(px, qx)), round(py - word.height / 2)), word)

    def outline(self, x0, x1, y0, y1, colour, width, r):
        (ax, ay), (bx, by) = self.at(x0, y1), self.at(x1, y0)
        self.rect_(min(ax, bx), ay, max(ax, bx), by, None, r=r, outline=colour, width=width)


# ---- The computer ----------------------------------------------------------------------------------------------------

def brushed(view):
    """The aluminium: the grain along it, and a slow change of tone from left to right and from back to front. The sheet's
    turned edge shines all round it."""
    w, h = view.img.size
    rng = np.random.default_rng(7)
    fine = rng.normal(0.0, 1.0, (h, w // 90 + 2))
    grain = np.asarray(Image.fromarray(fine.astype(np.float32)).resize((w, h), Image.BICUBIC)) * 0.016
    x, y = np.linspace(0.0, 1.0, w)[None, :], np.linspace(0.0, L.DEPTH, h)[::-1, None]
    slow = 0.84 + 0.23 * np.sin(math.pi * (0.06 + 0.74 * x)) - 0.04 * x
    level = np.where(y > L.CREASE, 0.94 + 0.05 * (y - L.CREASE) / (L.DEPTH - L.CREASE), 1.0 - 0.05 * y / L.CREASE)
    rows = np.array(C["alu"])[None, None, :] * (slow * level * (1.0 + grain))[..., None]
    view.img.paste(Image.fromarray(np.uint8(np.clip(rows, 0, 255))))
    edge, half = 2.6, L.WIDTH / 2
    for x0, x1, y0, y1 in ((-half, half, 0.0, edge), (-half, half, L.DEPTH - edge, L.DEPTH), (-half, edge - half, 0.0, L.DEPTH),
                           (half - edge, half, 0.0, L.DEPTH)):
        view.fill(x0, x1, y0, y1, C["edge"])


def opening(view, spec, colour):
    """An opening in the aluminium: its bright turned edge, then what's in it."""
    (x0, x1), (y0, y1), r = spec["x"], spec["y"], spec["r"]
    view.fill(x0 - 1.0, x1 + 1.0, y0 - 1.0, y1 + 1.0, C["edge"], r=r + 1.0)
    view.fill(x0, x1, y0, y1, colour, r=r)


def key_top(view, key):
    """A key's top seen from above, with its legend."""
    name, x, y, _, w = key
    (tx, ty), ink = (w, L.KEY_TOP[1]), C["ink"]
    for k in range(12):                                         # the top's hollow: lighter at its back
        t = k / 12
        view.fill(x - tx / 2 - 1, x + tx / 2 + 1, y - ty / 2 - 1 + t * (ty + 2), y + ty / 2 + 1, tone(0.92 + 0.3 * t, C["key"]))
    word = lambda text, size, dx=0.0, dy=0.0, font="arial.ttf": view.words(text, size, x + dx, y + dy, ink, font=font)  # noqa: E731
    if name in L.SHIFTED:
        word("Ø" if name == "0" else name, 5.8 if name.isdigit() else 5.2, dy=-2.9)
        word(L.SHIFTED[name], 5.0, dy=3.1)
    elif name == "ALPHA":
        word("ALPHA", 2.9, dy=1.5, font="arialbd.ttf")
        word("LOCK", 2.9, dy=-1.5, font="arialbd.ttf")
    elif len(name) > 1:
        word(name.rstrip("2"), 2.9, font="arialbd.ttf")
    elif name.strip():
        word(name, 6.6)


def strip(view):
    """The white card over the keys: what each does with FCTN, and the dots that say which key's which."""
    (x0, x1), (y0, y1) = L.STRIP["x"], L.STRIP["y"]
    view.fill(x0 - 1.0, x1 + 1.0, y1 + 1.6, y1 + 2.6, tone(2.6, C["surround"]))              # its clear holder's edge
    view.fill(x0, x1, y0, y1, C["card"])
    line, middle = (112, 111, 106), (y0 + y1) / 2 + 0.3
    view.fill(x0, x0 + 11 * L.U, middle - 0.14, middle + 0.14, line)
    for k, word in enumerate(L.OVERLAY):
        x = x0 + (k + 1) * L.U
        view.fill(x - 0.14, x + 0.14, y0, y1, line)
        if word:
            view.words(word, 3.3, x - L.U / 2, (y0 + middle) / 2, C["mark"], font="bahnschrift.ttf")
    x, (first, second) = L.STRIP["dots"]
    view.disc(x, first, 1.8, C["red"])
    view.disc(x, second, 1.8, mix(C["card"], C["blue"], 0.45))


def top():
    """The computer from above."""
    view = View("top", -L.WIDTH / 2, L.WIDTH / 2, 0.0, L.DEPTH, C["alu"])
    brushed(view)
    view.fill(-L.WIDTH / 2, L.WIDTH / 2, *L.JOINT, (38, 37, 36))
    view.fill(-L.WIDTH / 2, L.WIDTH / 2, L.JOINT[0] - 0.7, L.JOINT[0], C["edge"])
    for y in L.VENTS["y"]:
        view.pill(*L.VENTS["x"], y - 0.35, L.VENTS["width"] + 0.7, C["edge"])
        view.pill(*L.VENTS["x"], y, L.VENTS["width"], (26, 25, 25))
    for name in ("mark", "texas_instruments", "ti_99"):
        view.ink(name, C["mark"])
    for loop in L.outlines("model_line"):                       # /4A is only its outline
        view.line([view.at(*q) for q in loop + loop[:2]], C["mark"], 0.36)
    view.stretched("computer", WIDE, 3.4, 10.9, 33.0, 129.9, C["mark"])
    opening(view, L.SURROUND, C["surround"])
    (x0, x1), (y0, y1) = L.SURROUND["x"], L.SURROUND["y"]
    view.outline(x0 + 0.9, x1 - 0.9, y0 + 0.9, y1 - 0.9, tone(1.5, C["surround"]), 0.5, L.SURROUND["r"] - 0.9)
    view.poly(L.WELL, C["well"])
    strip(view)
    opening(view, L.BAY, C["black"])
    bay(view)
    for key in L.keys():
        key_top(view, key)
    return view


def bay(view):
    """The bay's floor, a little lighter to the front, and the plate at its foot."""
    (x0, x1), (y0, y1), r = L.BAY["x"], L.BAY["y"], L.BAY["r"]
    for k in range(40):
        a = y0 + r + (y1 - y0 - 2 * r) * k / 40
        view.fill(x0, x1, a, y1 - r, tone(1.22 - 0.5 * k / 40, C["black"]))
    view.fill(x0 + r, x1 - r, y0 + 1.6, y0 + r + 0.5, tone(1.22, C["black"]))
    (x0, x1), (y0, y1) = L.PLATE["x"], L.PLATE["y"]
    view.outline(x0 - 1.8, x1 + 1.8, y0 - 1.6, y1 + 1.6, tone(0.7, C["black"]), 0.5, 1.8)
    view.fill(x0, x1, y0, y1, tone(0.75, C["black"]), r=1.0)
    view.outline(x0, x1, y0, y1, tone(2.0, C["black"]), 0.4, 1.0)
    view.stretched("Solid State Software", WIDE, 3.7, 90.5, 144.5, (y0 + y1) / 2, (222, 222, 218), weight=600)
    view.fill(L.BAY["x"][0], L.BAY["x"][1], L.SILL["y"], L.BAY["y"][1] - r, tone(1.35, C["black"]))


ARROWS = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}


def fronts(atlas):
    """Each key's front with its character, an arrow or a dot."""
    w, h = L.FRONT_CELL
    for name, rect in L.front_cells().items():
        cell = View(rect, -w / 2, w / 2, -h, 0.0, C["key"])
        for k in range(12):                                     # darker to its foot
            cell.fill(-w / 2, w / 2, -h, -h * k / 12, tone(1.0 - 0.5 * k / 12, C["key"]))
        what, y = L.FRONTS[name], -4.6
        if what in C:
            cell.disc(0.0, y, 1.9, C[what])
        elif what in ARROWS:
            (dx, dy), turn = ARROWS[what], lambda a, b: (a * dx - b * dy, y + a * dy + b * dx)
            cell.poly([turn(*q) for q in ((3.2, 0), (0, 2.0), (0, 0.7), (-3.0, 0.7), (-3.0, -0.7), (0, -0.7), (0, -2.0))], C["grey"])
        else:
            low = {"~": -1.2, "'": 1.6, '"': 1.6, "`": 1.6}.get(what, 0.0)
            cell.words(what, 7.0, 0.0, y - low, C["grey"])
        cell.paste(atlas)


def end(name, sign):
    """One of the computer's ends under the aluminium: its joint; the joystick port in the left one, the expansion port's
    door in the right one."""
    black = C["side"]
    view = View(name, 0.0, L.DEPTH, 0.0, 60.0, black)
    if sign < 0:                                                # seen from its left the front is at the right
        view.at = lambda y, z, at=view.at: at(L.DEPTH - y, z)
    joint, y1 = tone(0.45, black), 152.0 if sign > 0 else 156.0
    view.poly([(0.0, L.SEAM - 0.5), (y1, 9.4), (y1, 10.4), (0.0, L.SEAM + 0.5)], joint)
    if sign > 0:
        view.fill(157.0, 223.0, 6.6, 22.0, tone(0.78, black), r=2.0)
        view.outline(155.0, 225.0, 2.0, 24.0, tone(0.55, black), 0.6, 3.0)
        view.fill(168.0, 212.0, 4.0, 6.2, joint)
    else:
        y, z = L.PORT["y"], L.PORT["z"]
        view.fill(y - 11.0, y + 11.0, z - 9.0, z + 7.0, tone(0.7, black), r=2.0)
        view.fill(y - 8.8, y + 8.8, z - 4.8, z + 4.8, C["dark"], r=3.0)
        view.outline(157.0, 256.0, 1.6, 25.0, tone(0.6, black), 0.6, 3.0)
    return view


def back():
    """The computer's back, seen from behind: its grille and its three sockets. The label some have is left out."""
    half, black, (z0, z1) = L.WIDTH / 2, C["black"], L.GRILLE["z"]
    view = View("back", -half, half, 0.0, 60.0, black)
    view.at = lambda x, z, at=view.at: at(-x, z)
    for k in range(int((2 * half - 12.0) / L.GRILLE["pitch"])):
        x = -half + 8.0 + k * L.GRILLE["pitch"]
        view.fill(x, x + 2.0, z0, z1, tone(0.35, black))
    view.fill(-half, half, 22.4, 23.2, tone(0.6, black))
    for x, wide, tall, z in ((158.0, 19.0, 9.0, 19.0), (121.5, 23.0, 12.5, 24.0)):          # the cassette's, the power's
        view.fill(x - wide / 2, x + wide / 2, z - tall / 2, z + tall / 2, C["dark"], r=2.0)
    view.disc(-167.0, 23.0, 8.0, C["dark"])                     # the monitor's
    view.disc(-167.0, 23.0, 6.0, tone(0.8, black))
    return view


def front():
    """The black front under the aluminium: its joint, and the panel with the power light's hole and the switch's slot."""
    half, black = L.WIDTH / 2, C["front"]
    view = View("front", -half, half, 0.0, 24.0, black)
    view.fill(-half, half, L.SEAM - 0.55, L.SEAM + 0.55, tone(0.45, black))
    x0, x1 = L.PANEL
    view.fill(x0, x1, 0.0, 12.6, black)
    view.fill(x0 - 0.4, x0 + 0.4, 0.0, 12.0, tone(0.45, black))
    view.fill(L.SLIDER["x"][0] - 0.8, x1 + 0.4, 0.0, 12.6, C["dark"])
    view.disc(L.LIGHT["x"], L.LIGHT["z"], L.LIGHT["hole"], C["dark"])
    return view


def slider():
    """The switch's face: its ribs, across it."""
    (x0, x1), n = L.SLIDER["x"], L.SLIDER["ribs"]
    view, pitch = View("slider", 0.0, x1 - x0, 0.0, 10.0, C["black"]), (x1 - x0) / n
    for k in range(n):
        view.fill(k * pitch, k * pitch + 0.5 * pitch, 0.0, 10.0, tone(1.5, C["black"]))
        view.fill(k * pitch + 0.72 * pitch, (k + 1) * pitch, 0.0, 10.0, tone(0.45, C["black"]))
    return view


# ---- The module, the joystick, the monitor ---------------------------------------------------------------------------

def label():
    """The command module's front: its label, as TI's own are laid out, for the made-up game. The number is left out."""
    m, ink = L.MODULE, C["ink"]
    half, h = m["width"] / 2, m["thick"]
    view = View("label", -half, half, 0.0, h, C["module_front"])
    view.fill(-half + 4.0, half - 7.0, 1.6, h - 1.6, C["label"], r=0.8)
    mark(view, -40.0, h / 2, 8.6, tone(0.72, ink))
    view.fill(-31.8, -31.4, 3.0, h - 3.0, tone(0.7, ink))
    view.stretched("COMMAND MODULE", "arial.ttf", 1.7, -27.6, -4.0, h - 4.2, tone(0.85, ink))
    face = "ariblk.ttf"
    view.stretched("ODYSSEY", face, 5.4, -27.6, 14.0, h / 2 - 1.4, C["orange"])
    return view


def mark(view, x, y, tall, colour):
    """TI's mark, tall high, its middle at (x, y)."""
    points = [q for loop in L.outlines("mark") for q in loop]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    cx, cy, k = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, tall / (max(ys) - min(ys))
    view.ink("mark", colour, lambda a, b: (x + (a - cx) * k, y + (b - cy) * k))


def stick():
    """The joystick's top: the arrows round its shaft and TI's name moulded at its end."""
    j, black = L.JOYSTICK, C["stick"]
    w, d = j["top"]
    view = View("stick", -w / 2, w / 2, -d / 2, d / 2, black)
    for k in range(20):
        view.fill(-w / 2 + w * k / 20, w / 2, -d / 2, d / 2, tone(1.24 - 0.3 * k / 20, black))
    pale = tone(2.1, black)
    for a in range(4):
        dx, dy = ((1, 0), (0, 1), (-1, 0), (0, -1))[a]
        p = lambda u, v, dx=dx, dy=dy: (j["shaft"] + u * dx - v * dy, u * dy + v * dx)       # noqa: E731
        view.poly([p(14.5, 0.0), p(11.6, 2.0), p(11.6, -2.0)], pale)
    view.disc(j["shaft"], 0.0, j["collar"] + 1.0, tone(0.5, black))
    return view


def monitor_front():
    """The monitor's front: the control strip's lines, TI's name, color monitor, the switch's and the light's places."""
    m = L.MONITOR
    half, high, frame = m["half"], m["height"], C["frame"]
    view = View("monitor", -half, half, 0.0, high, frame)
    for k in range(30):                                         # its light falls off down it
        view.fill(-half, half, 0.0, high * (1 - k / 30), tone(1.05 - 0.13 * k / 30, frame))
    line = tone(0.55, frame)
    view.fill(-half, half, 34.0, 35.4, line)
    view.fill(-half, half, 0.0, 5.0, C["mon_case"])
    for x in (-62.0, 74.0):
        view.fill(x - 0.4, x + 0.4, 5.0, 34.0, line)
    mark(view, -128.0, 17.0, 10.5, C["mark"])
    xs = [q[0] for loop in L.outlines("texas_instruments") for q in loop]
    ys = [q[1] for loop in L.outlines("texas_instruments") for q in loop]
    k = 49.0 / (max(xs) - min(xs))
    view.ink("texas_instruments", C["mark"], lambda a, b: (-117.0 + (a - min(xs)) * k, 17.0 + (b - (min(ys) + max(ys)) / 2) * k))
    view.stretched("color monitor", WIDE, 6.4, -56.0, -8.0, 17.5, C["mark"], weight=600)
    view.disc(*m["toggle"], 4.0, tone(0.45, frame))
    view.disc(*m["lamp"], 2.0, (74, 28, 26))
    return view


def print_atlas(out):
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["black"])
    for view in (top(), end("right", 1), end("left", -1), back(), front(), slider(), label(), stick(), monitor_front()):
        view.place(atlas)
    fronts(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 17, y - 17, x + 17, y + 17], fill=C[name])
    path = os.path.join(out, "ti99_print.png")
    atlas.save(path, optimize=True)
    print(path)


def main(out):
    os.makedirs(out, exist_ok=True)
    print_atlas(out)
    path = os.path.join(out, "ti99_screen.png")
    title_glass().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
