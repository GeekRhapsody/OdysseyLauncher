"""The Apple IIGS card's printing, for the console theme's Apple IIGS model (apple2gs.py). apple2gs_layout.py has the measurements.

Two images:

- apple2gs_print.png: the computer's front (the rainbow apple, Apple IIGS), its shelf (the power light), the joint round its foot,
  its lid's grooves, a side, its back; the monitor's foot (its apple, its light), its slots, a side and its back; the 3.5 drive's
  front, top and side; the keyboard's keys and the strip behind them; the mouse; the disk; and swatches for the plain colours.
  Snow White's grooves are printed: cut, lines so thin break into dots in the grid.
- apple2gs_screen.png: the glass, Check startup device!: the still of the model's `video` material, and the first frame of its
  video (apple2gs_screens.py draws it).

The rainbow apple is the one on Wikimedia Commons (public domain; apple2_lettering.svg has it), Apple IIGS that of its own logo
there (public domain; apple2gs_lettering.svg). The keys' legends are Arial Narrow's italic, set where the photographs have the
real ones, which are Univers's. Run it with the system Python (Pillow):

    python tools/console-models/apple2gs_print.py <out folder>
"""

import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apple2gs_layout as L  # noqa: E402
import apple2gs_screens as S  # noqa: E402
from macintosh_print import View, tone  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
INK = C["ink"]


class Face(View):
    """A region of this card's atlas in the model's millimetres: a across, b up from its foot."""

    def __init__(self, name, ground):
        self.a0, a1, b0, self.b1 = L.BOXES[name]
        self.ground = C[ground]
        Region.__init__(self, L.REGIONS[name], a1 - self.a0, self.b1 - b0, self.ground)

    def groove(self, a0, a1, b0, b1, wide, dark, light=1.1):
        """A groove along a line, `wide` across: its floor, and the edge that catches the light below or right of it."""
        half = wide / 2
        if abs(b1 - b0) > abs(a1 - a0):
            self.path([(a0 + half + 0.35, b0), (a1 + half + 0.35, b1)], self.tone(light), 0.7)
        else:
            self.path([(a0, b0 - half - 0.3), (a1, b1 - half - 0.3)], self.tone(light), 0.6)
        self.path([(a0, b0), (a1, b1)], self.tone(dark), wide)


def outline(name):
    with open(os.path.join(HERE, "apple2gs_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'<path id="{name}" d="([^"]+)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()] for loop in d.split("z") if loop.strip()]


# ---- The computer ----------------------------------------------------------------------------------------------------

def front():
    view = Face("front", "front")
    x0, x1, z0, z1 = L.APPLE
    view.apple(x0, x1, z0, z1)
    a0, a1, b0, b1 = L.NAME
    loops = outline("iigs")
    wide = max(p[0] for loop in loops for p in loop)
    mask = loops_mask(view.img.size, lambda x, y: view.p(*view.at(a0 + x / wide * (a1 - a0), b1 - y / 10.0 * (b1 - b0))), loops)
    view.img.paste(INK + (255,), (0, 0), mask)
    return view


def light(view, foot, top, wide, colour):
    """A power light: a slot leaning as the machine's do, lit."""
    corners = L.leaning(foot, top, wide)
    (x0, y0), (x1, y1) = foot, top
    view.shape(L.leaning((x0, y0 - 0.7), (x1, y1 + 0.7), wide + 1.4), view.tone(0.5))
    view.shape(corners, colour)


def lip():
    view = Face("lip", "deck")
    light(view, L.LIGHT["foot"], L.LIGHT["top"], L.LIGHT["wide"], C["green"])
    view.fill(-146.0, 146.0, 39.6, 43.0, view.tone(0.6))                # the shade under the lid's foot
    view.fill(-146.0, 146.0, 38.0, 39.6, view.tone(0.86))
    return view


def foot():
    view = Face("foot", "front")
    view.fill(-146.0, 146.0, L.GROOVE["z"] - 0.9, L.GROOVE["z"] + 0.7, view.tone(0.55))
    view.fill(-146.0, 146.0, L.GROOVE["z"] - 1.7, L.GROOVE["z"] - 0.9, view.tone(1.08))
    return view


def top():
    """The lid from above: its grooves, all but the middle three open to the inside for most of their length."""
    view = Face("top", "deck")
    g = L.TOP_GROOVES
    for k in range(g["count"]):
        x = (k - (g["count"] - 1) / 2) * L.PITCH
        view.groove(x, x, *g["y"], g["wide"], 0.66)
        if k not in g["shut"]:
            view.fill(x - 1.0, x + 1.0, *g["open"], view.tone(0.34))
    return view


def side():
    """A side: y back from the front, z up."""
    view = Face("side", "case")
    g = L.SIDE_GROOVES
    for z in g["z"]:
        view.groove(*g["y"], z, z, g["wide"], 0.46)
    back, end = L.LIP["back"], L.DEPTH
    view.groove(back, end, L.lip_top(back), L.lip_top(end), 1.0, 0.56)
    view.groove(0.0, end, L.groove(0.0), L.groove(end), 1.3, 0.56)
    view.path([(back + 1.6, L.lip_top(back)), (back + 1.6, L.groove(back))], view.tone(0.5), 1.0)
    return view


def connector(view, x0, x1, z0, z1):
    """One of the back's D connectors, between its two screws."""
    view.fill(x0, x1, z0, z1, C["metal"], r=2.4)
    view.fill(x0 + 1.2, x1 - 1.2, z0 + 1.2, z1 - 1.2, C["black"], r=2.0)
    for x in (x0 - 3.6, x1 + 3.6):
        view.circle(*view.at(x, (z0 + z1) / 2), 2.6, C["metal"])
        view.circle(*view.at(x, (z0 + z1) / 2), 1.3, C["black"])


def back():
    """The back, seen from behind: a across from its left (the machine's right)."""
    view = Face("back", "case")
    view.fill(-133.0, 133.0, 0.0, 102.0, view.tone(0.55))
    view.fill(-131.0, 131.0, 0.0, 98.0, view.tone(0.95))
    for a in (-88.0, 2.0, 91.0):
        view.fill(a - 2.6, a, 0.0, 97.0, view.tone(0.6))
        view.fill(a, a + 2.4, 0.0, 97.0, view.tone(1.06))
    for a0, a1, b0, b1 in ((-129.0, -111.0, 41.0, 90.0), (-108.0, -93.0, 41.0, 90.0), (-80.0, -65.0, 32.0, 89.0), (-60.0, -45.0, 32.0, 89.0),
                           (-39.0, -24.0, 32.0, 89.0), (-19.0, -1.0, 31.0, 66.0), (10.0, 26.0, 30.0, 88.0)):
        view.outlined(a0, a1, b0, b1, 0.9)
        if b1 > 80.0:
            view.fill(a0 + 1.5, a1 - 0.5, 94.5, 97.0, C["dark"])
    view.fill(52.0, 78.5, 51.0, 68.5, C["black"], r=2.0)                # the mains inlet, the switch
    view.fill(95.0, 109.0, 50.0, 69.0, C["black"], r=1.0)
    for a, r in ((-131.0, 3.2), (-115.5, 5.0), (-98.5, 5.0), (57.5, 6.2), (74.0, 5.4)):
        view.circle(*view.at(a, 23.5 if a < 0 else 20.5), r, C["metal"])
        view.circle(*view.at(a, 23.5 if a < 0 else 20.5), r * 0.62, C["black"])
    for a0, a1 in ((-77.0, -60.0), (-40.0, -10.0), (12.0, 40.0)):
        connector(view, a0, a1, 18.5, 27.5)
    return view


# ---- The monitor and the drive -----------------------------------------------------------------------------------------

def monitor_foot():
    """The strip of the monitor's front below the screen: its apple, its light."""
    view = Face("mfoot", "front")
    m = L.MONITOR
    view.apple(*m["apple"])
    light(view, *m["light"], C["green"])
    return view


def monitor_top():
    view = Face("mtop", "deck")
    s, back = L.MONITOR["slots"], L.MONITOR["back"]
    for k in range(s["count"]):
        x = (k - (s["count"] - 1) / 2) * L.PITCH
        reach = back["edge"]                                             # to where the back curves round
        while L.back_half(reach + 7.0) > abs(x) and reach < back["middle"] - 8.0:
            reach += 1.0
        view.groove(x, x, 129.0, reach, s["wide"], 0.36)
    return view


def monitor_side():
    view = Face("mside", "case")
    g = L.MONITOR["grooves"]
    for k in range(g["count"]):
        z = g["first"] + k * L.PITCH
        view.groove(*g["y"], z, z, g["wide"], 0.42)
    return view


def monitor_back():
    """The monitor's back, seen from behind; its label's small print left out."""
    view = Face("mback", "case")
    view.fill(-146.0, 146.0, 0.0, 47.0, view.tone(0.9))
    view.fill(-146.0, 146.0, 47.0, 48.6, view.tone(0.6))
    view.fill(-36.0, 33.0, 52.0, 154.0, C["label"], r=2.0)
    view.fill(-116.0, -88.0, 24.0, 45.0, view.tone(0.7), r=3.0)
    connector(view, -70.0, -42.0, 30.0, 40.0)
    view.sunk(-30.0, 30.0, 11.0, 45.0, 1.4, 0.8)
    for a in (-18.0, 0.0, 18.0):
        view.circle(*view.at(a, 36.0), 5.0, view.tone(1.05), outline=view.tone(0.6), width=0.8)
    return view


def drive_front():
    """The drive's front: the joint across it, running into the slot and the eject button; its light; its apple."""
    view = Face("dfront", "front")
    d = L.DRIVE
    x0, x1, z0, z1 = d["slot"]
    view.fill(-60.5, x0, d["seam"] - 0.5, d["seam"] + 0.6, view.tone(0.6))
    a0, a1, b0, b1 = d["light"]
    view.fill(a0, a1 + 0.5, b0 - 0.5, b1 + 0.5, view.tone(0.5))
    view.fill(a0, a1, b0, b1, C["red_off"])
    view.fill(x0 - 1.0, x1 + 1.0, z0 - 1.4, z1 + 0.8, view.tone(0.7), r=0.8)
    view.fill(x0 - 1.0, x1 + 1.0, z0 - 1.8, z0 - 0.4, view.tone(1.1), r=0.5)
    a0, a1, b0, b1 = d["button"]
    view.fill(a0 - 0.8, a1, b0 - 0.8, b1 + 0.8, view.tone(0.45))
    view.apple(*d["apple"])
    return view


def drive_top():
    view = Face("dtop", "deck")
    g = L.DRIVE["grooves"]
    for k in range(g["count"]):
        x = g["first"] + k * L.PITCH
        view.groove(x, x, *g["y"], g["wide"], 0.6)
    return view


def drive_side():
    view = Face("dside", "case")
    view.groove(0.0, 208.0, L.DRIVE["seam"], L.DRIVE["seam"], 1.2, 0.56)
    return view


# ---- The keyboard, the mouse and the disk ----------------------------------------------------------------------------

ARROWS = {"\u2190": (-1, 0), "\u2192": (1, 0), "\u2193": (0, -1), "\u2191": (0, 1)}


def legend(view, words, x, foot):
    """A key's legend, its left end at x, its line `foot` up: a pair one over the other, a word, a letter or an arrow."""
    if words in ARROWS:
        dx, dy = ARROWS[words]
        cx, cy = x + 3.4, foot + 2.0
        view.path([(cx - 2.6 * dx, cy - 2.6 * dy), (cx + 2.6 * dx, cy + 2.6 * dy)], INK, 0.7)
        view.path([(cx + 0.9 * dx - 1.7 * dy, cy + 0.9 * dy - 1.7 * dx), (cx + 2.8 * dx, cy + 2.8 * dy),
                   (cx + 0.9 * dx + 1.7 * dy, cy + 0.9 * dy + 1.7 * dx)], INK, 0.7)
    elif words == "\u2318":
        view.words(words, 5.0, x + 18.0, foot + 1.6, INK, face="seguisym.ttf")
        view.apple(x + 0.4, x + 4.6, foot - 0.6, foot + 4.6, INK)
    elif "\n" in words:
        over, under = words.split("\n")
        size = 4.4 if len(over) > 1 else 5.4
        for line, up in ((over, 6.0), (under, 1.4)):
            view.words(line, size, x, foot + up, INK, face="ARIALNI.TTF")
    elif words:
        view.words(words, 6.0 if len(words) == 1 else 4.8, x, foot + 1.6, INK, face="ARIALNI.TTF")


def keyboard():
    """The keyboard from above, its keys' tops where they stand: x across, y back."""
    view = Face("keys", "deck")
    x0, x1, y0, y1 = L.kx(L.BLANK[0]), L.kx(L.BLANK[1]), L.ROW_Y[5], L.ROW_Y[0]
    view.fill(x0, x1, y0, y1, view.tone(0.97))
    for row in range(1, 5):
        view.fill(x0 + 0.4, x1 - 0.4, L.ROW_Y[row] - 0.4, L.ROW_Y[row] + 0.4, view.tone(0.6))
    for _, x, row, wide, words, *rows in L.KEYS:
        a0, a1, b0, b1 = L.key_box(x, row, wide, *rows)
        view.fill(a0, a1, b0, b1, C["key"])
        legend(view, words, a0 + L.KEY["side"] + 1.0, b0 + L.KEY["front"] + 1.0)
    a0, a1, b0, b1 = L.key_box(L.RETURN_TOP, 2, 1.0)
    view.fill(a0, a1, b0 - 2.0, b1, C["key"])
    return view


def strip():
    """The strip behind the keys: its apple, and Reset with its triangle."""
    view = Face("strip", "deck")
    k = L.KEYBOARD
    view.apple(*k["apple"])
    x0, x1, y0, y1, _ = k["power"]
    view.fill(x0 - 0.9, x1 + 0.9, y0 - 0.9, y1 + 0.9, C["dark"], r=1.4)
    view.fill(x0, x1, y0, y1, C["key"], r=0.8)
    x, y = k["triangle"], (y0 + y1) / 2
    points = [(x - 2.6, y), (x + 2.2, y + 2.8), (x + 2.2, y - 2.8)]
    view.path(points + points[:2], tone(0.55, C["key"]), 0.7)
    return view


def mouse():
    """The mouse from above, the end under the palm at its foot."""
    view = Face("mouse", "deck")
    m = L.MOUSE
    half, y0, y1 = m["button"]
    view.outlined(-half, half, y0, y1, 0.8, r=0.8)
    view.moulded_apple(*m["apple"], 0.6)
    return view


def mouse_side():
    """The mouse from its side, y along it: the joint, following its top."""
    view = Face("mouse_side", "case")
    ys = [y for y, _ in L.MOUSE["top"]]
    for (a, b) in zip(ys, ys[1:]):
        view.groove(a, b, L.mouse_top(a) - L.MOUSE["seam"], L.mouse_top(b) - L.MOUSE["seam"], 0.9, 0.55)
    return view


def disk():
    """The 3.5-inch disk's top, a made-up game's: its shutter's end up."""
    view = Face("disk", "shell")
    view.fill(-20.0, 20.0, 60.0, 94.0, C["shutter"])
    view.fill(-9.0, 5.0, 66.0, 88.0, C["dark"], r=1.2)
    view.fill(-36.0, 36.0, 3.0, 55.0, C["label"], r=1.4)
    art = space((444, 192)).convert("RGB")
    ship(ImageDraw.Draw(art), 130, 98, 2.4, "#FFFFFF", "#FFB23C")
    (x0, y0), (x1, y1) = view.p(*view.at(-33.0, 37.0)), view.p(*view.at(33.0, 6.0))
    view.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    view.words("ODYSSEY", 9.4, 0.0, 46.0, (30, 34, 48), anchor="mm", face="ariblk.ttf")
    return view


VIEWS = (front, lip, foot, top, side, back, monitor_foot, monitor_top, monitor_side, monitor_back, drive_front, drive_top, drive_side,
         keyboard, strip, mouse, mouse_side, disk)


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in VIEWS:
        view().paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 20, y - 20, x + 19, y + 19], fill=C[name])
    for name, picture in (("apple2gs_print.png", image), ("apple2gs_screen.png", S.frame(0))):
        path = os.path.join(out, name)
        picture.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
