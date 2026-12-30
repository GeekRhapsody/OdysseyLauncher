"""The SAM Coupé card's printing, for the console theme's model (samcoupe.py). samcoupe_layout.py has the measurements and where each part
is in the atlas.

Writes two images into a folder:
- samcoupe_print.png: the computer seen from above (the lines between its covers, the vents along its back, its two badges and every key's
  legend), its front with the drive, its back with the sockets and their names; the monitor's front; the disk's label (a made-up game's);
  swatches. The badges are drawn over the maker's own (samcoupe_layout.py's outlines); small words are in Windows' fonts.
- samcoupe_screen.png: the glass with the start-up screen, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow, numpy, scipy):

    python tools/console-models/samcoupe_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_print as c64_print  # noqa: E402
import samcoupe_layout as L  # noqa: E402
import samcoupe_screens as screens  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
BOLD, PLAIN = "arialbd.ttf", "arial.ttf"
# The two signs on a key, upper first, for those with more than their own letter.
SIGNS = {"1": "!", "2": "@", "3": "#", "4": "$", "5": "%", "6": "&", "7": "'", "8": "(", "9": ")", "0": "~", "-": "/", "+": "*", "Q": "<", "W": ">",
         "R": "[", "T": "]", "=": "–", '"': "©", "F": "{", "G": "}", "H": "↑", "L": "£", "X": "?"}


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


    def tone_at(self, y):
        """The case's colour as drawn at y back."""
        x, down = self.p(*self.at(L.HALF - 1.0, y))
        return self.img.getpixel((round(x), round(down)))[:3]


# ---- The computer ----------------------------------------------------------------------------------------------------

def seen(x, b, h=0.0):
    """Where a point over the deck stands from above."""
    return L.place(x, b, h)[:2]


def drawn(badge):
    """Where a pixel of a badge's picture stands from above."""
    (px0, px1, py0, py1), (x0, x1, b0, b1) = badge["px"], badge["at"]
    return lambda x, y: seen(x0 + (x - px0) * (x1 - x0) / (px1 - px0), b1 - (y - py0) * (b1 - b0) / (py1 - py0))


def stroke(view, at, points, thick, colour):
    """A brush's stroke through points, its ends round."""
    points = [at(*p) for p in points]
    view.line([view.at(*p) for p in points], colour, thick)
    for p in points:
        view.disc(*p, thick / 2, colour)


def sam(view):
    """SAM coupé on the deck: the blue letters and their triangle, the red word over it in a line of the case's."""
    at, case = drawn(L.SAM), view.tone_at(L.LIP + 20.0)
    for loop in L.SAM_BLUE:
        view.poly([at(*p) for p in loop], C["blue"])
    view.poly([at(*p) for p in L.SAM_HOLE], case)
    mm = (L.SAM["at"][1] - L.SAM["at"][0]) / (L.SAM["px"][1] - L.SAM["px"][0])
    for ink, more in ((case, 13.0), (C["red"], 0.0)):
        for points in L.SCRIPT[:1] if more else L.SCRIPT:
            stroke(view, at, points, (L.SCRIPT_THICK + more) * mm, ink)
    stroke(view, at, L.ACCENT, 24.0 * mm, C["red"])


def mgt(view):
    """MGT by the back edge: blue pieces with the letters left between them, three red stops, the maker's name under it."""
    at, case = drawn(L.MGT), view.tone_at(L.LIP + 184.0)
    for loop in L.MGT_BLUE:
        view.poly([at(*p) for p in loop], C["blue"])
    cx, cy = L.MGT_RING["at"]
    for (rx, ry), ink in ((L.MGT_RING["outer"], case), (L.MGT_RING["inner"], C["blue"])):
        view.poly([at(cx + rx * math.cos(math.radians(6 * k)), min(1097.0, max(773.0, cy + ry * math.sin(math.radians(6 * k))))) for k in range(60)],
                  ink)
    for (x0, x1, y0, y1), ink in ((L.MGT_OPEN, C["blue"]), (L.MGT_BAR, case), (L.MGT_STEM, case)):
        view.poly([at(x0, y0), at(x1, y0), at(x1, y1), at(x0, y1)], ink)
    for x0, x1 in L.MGT_RED:
        view.poly([at(x0, 1055), at(x1, 1055), at(x1, 1097), at(x0, 1097)], C["red"])
    (x0, high), (x1, low) = at(235, L.MGT["words"][0]), at(1300, L.MGT["words"][1])
    view.fitted("MILES GORDON TECHNOLOGY plc", "ARIALNB.TTF", x0, x1, (high + low) / 2 - 0.2, (high - low) * 1.25, C["blue"])


def legend(view, key):
    """A key's top and what stands on it: its letter low at the left and its second sign over it, a word in the middle."""
    x0, x1, b0, b1, height = L.key_top(key)
    at = lambda x, b: seen(x, b, height(b))  # noqa: E731
    ground, ink = C[key.colour], C["ink"]
    corners = ((x0 - 1.2, b0 - 1.2), (x1 + 1.2, b0 - 1.2), (x1 + 1.2, b1 + 1.2), (x0 - 1.2, b1 + 1.2))
    view.poly([at(*p) for p in corners], ground)
    middle, name = (b0 + b1) / 2, key.name
    if name == "RETURN":
        view.poly([at(x1 - L.U * 1.25 + 6.3, b0), at(x1 + 1.2, b0), at(x1 + 1.2, b1 + L.U + 1.2), at(x1 - L.U * 1.25 + 5.0, b1 + L.U + 1.2)], ground)
    if key.colour == "grey":
        centre = x0 + 6.2 if name == "ESC" else (x0 + x1) / 2
        view.words(name, 3.1, *at(centre, middle + 0.4), ink, font=PLAIN)
    elif name in ("up", "down", "left", "right"):
        dx, dy = dict(up=(0, 1), down=(0, -1), left=(-1, 0), right=(1, 0))[name]
        cx, cy = at(x0 + 6.3 + 2.4 * dx, middle + 2.2 * dy)
        arms = [(cx - 1.5 * dx + 1.7 * s * dy, cy - 1.5 * dy + 1.7 * s * dx) for s in (-1, 1)]
        for arm in arms:
            view.line([view.at(*arm), view.at(cx, cy)], ink, 0.62)
    elif name == "dot":
        view.disc(*at(x0 + 7.2, middle + 0.6), 0.55, ink)
    elif name == "INV":
        view.words("INV", 2.7, *at(x0 + 4.6, middle - 3.0), ink, font=PLAIN)
        view.words("\\", 3.2, *at(x0 + 4.0, middle + 3.2), ink, font=PLAIN)
    elif name[0] == "F" and len(name) == 2:
        view.words(name, 2.9, *at(x0 + 3.4, middle + 0.4), ink, font=PLAIN)
    elif name != "space":
        view.words(name, 5.0, *at(x0 + 4.0, middle - 2.7), ink, font=PLAIN)
        if name in SIGNS:
            view.words(SIGNS[name], 3.5, *at(x0 + 4.0, middle + 3.4), ink, font=BOLD)


def top():
    """The computer from above."""
    view = View("top", -L.HALF, L.HALF, 0.0, L.DEPTH, C["case"])
    for (y0, a), (y1, b) in zip(L.DECK, L.DECK[1:]):
        for k in range(24):
            view.fill(-L.HALF, L.HALF, y0 + (y1 - y0) * k / 24, y1, tone(a + (b - a) * (k + 0.5) / 24, C["case"]))
    crease = C["crease"]
    view.fill(L.SEAMS[0], L.SEAMS[-1], L.LIP - 0.5, L.LIP + 0.5, crease)
    for x in L.SEAMS:
        view.fill(x - 0.5, x + 0.5, 0.0, L.LIP, crease)
    v = L.VENTS
    for k in range(v["count"]):                                 # grooves over the back's edge, open for the half nearer the wedge
        x = v["first"] + k * v["step"]
        view.fill(x - 0.7, x + 0.7, *v["y"], tone(0.86, C["case"]))
        view.fill(x - 0.75, x + 0.75, *v["open"], C["well"])
    sam(view)
    mgt(view)
    for key in L.keyboard():
        legend(view, key)
    return view


def front():
    """The front: the lines between the covers, and the SAM Drive's light and button in the left one."""
    view = View("front", -L.HALF, L.HALF, L.FOOT, L.TOP, C["front"])
    for x in L.SEAMS:
        view.fill(x - 0.5, x + 0.5, L.FOOT, L.TOP, tone(0.8, C["front"]))
    a, b, low, high = L.LIGHT
    view.fill(a, b, low, high, C["lens"])
    a, b, low, high = L.BUTTON
    view.fill(a - 0.6, b + 0.6, low - 0.6, high + 0.6, tone(0.78, C["front"]))
    return view


def din(view, x, z, pins):
    view.disc(x, z, 8.6, C["socket"])
    view.disc(x, z, 7.2, C["black"])
    for k in range(pins):
        a = math.radians(-30 + 240 * k / (pins - 1))
        view.disc(x + 4.2 * math.cos(a), z + 4.2 * math.sin(a), 0.7, C["metal"])


def back():
    """The back, seen from behind: its black panel, the sockets and their names."""
    view = View("back", -L.HALF, L.HALF, 0.0, 70.0, C["back"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    x, (_, high) = L.RECESS["x"], L.RECESS["z"]
    view.fill(-x, x, 0.0, high, C["panel"])
    white = C["white"]
    word = lambda s, a, z, size=3.6: view.words(s, size, a, z, white, font="ARIALNB.TTF")  # noqa: E731
    for a, name in L.DINS:
        din(view, a, 26.0, 6 if name == "POWER" else 7)
        word(name, a, 14.6)
    word("NETWORK", (L.DINS[0][0] + L.DINS[1][0]) / 2, 11.6, 3.2)
    j = L.JOYSTICK
    view.poly([(j - 10.0, 29.5), (j + 10.0, 29.5), (j + 8.0, 20.0), (j - 8.0, 20.0)], C["black"])
    for k in range(9):
        a, z = (j - 5.6 + 2.8 * k, 26.6) if k < 5 else (j - 4.2 + 2.8 * (k - 5), 23.2)
        view.disc(a, z, 0.6, C["pins"])
    word("JOYSTICK", j, 14.6)
    view.disc(L.CASSETTE, 22.5, 2.9, C["metal"])
    view.disc(L.CASSETTE, 22.5, 1.8, C["black"])
    word("CASSETTE", L.CASSETTE + 2.0, 14.6)
    word("AUDIO", L.DINS[3][0], 11.6, 3.2)
    view.fill(L.SWITCH - 6.0, L.SWITCH + 6.0, 19.0, 27.0, C["black"])
    word("ON/OFF", L.SWITCH, 14.6)
    a, b = L.SCART
    view.poly([(a, 31.0), (b, 31.0), (b, 21.0), (b - 4.0, 18.0), (a, 18.0)], C["black"])
    for k in range(20):
        view.disc(a + 5.0 + 3.5 * (k % 10) + 1.2 * (k // 10), 27.2 - 5.0 * (k // 10), 0.6, C["metal"])
    word("SCART", (a + b) / 2, 14.6)
    word("BREAK", L.BREAK, 14.6)
    word("RESET", L.RESET, 14.6)
    word("EXPANSION CONNECTOR", sum(L.CONNECTOR["x"]) / 2, 12.6)
    return view


# ---- What stands round it --------------------------------------------------------------------------------------------

def tv():
    """The monitor's front: a dark plate under the screen, whose words can't be read, and a button beside it."""
    t = L.TV
    view = View("tv", -t["half"], t["half"], 0.0, t["high"], C["tv"])
    x0, x1, z0, z1 = t["surround"]
    view.fill(x0 - 1.2, x1 + 1.2, z0 - 1.2, z1 + 1.2, tone(0.86, C["tv"]), r=5.0)
    for name in ("plate", "knob"):
        a, b, low, high = t[name]
        view.fill(a - 0.9, b + 0.9, low - 0.9, high + 0.9, tone(0.8, C["tv"]), r=1.6)
        view.fill(a, b, low, high, C["plate"], r=1.2)
    return view


def disk():
    """The disk, label up, its shutter towards the drive: the label is a made-up game's."""
    w, long, _ = L.DISK["size"]
    view = View("disk", -w / 2, w / 2, 0.0, long, C["disk"])
    view.fill(-23.0, 23.0, long - 31.0, long + 1.0, C["shutter"], r=1.0)
    view.fill(4.0, 15.0, long - 27.0, long - 5.0, tone(0.4, C["shutter"]), r=1.0)
    view.fill(-37.0, 37.0, -1.0, 56.0, C["label"], r=1.5)
    view.fill(-37.0, 37.0, 33.0, 54.5, tuple(screens.C["n"]))
    view.fitted("TINPOT", "ariblk.ttf", -31.0, 31.0, 47.5, 9.0, screens.C["y"])
    view.fitted("TOWER", "ariblk.ttf", -26.0, 26.0, 37.5, 7.0, screens.C["c"])
    for j, row in enumerate(screens.ROBOT + screens.LEGS[1]):
        for i, dot in enumerate(row):
            if dot != ".":
                a, b = -31.0 + 2.0 * i, 29.0 - 2.0 * j
                view.fill(a, a + 2.05, b - 2.05, b, screens.C[dot])
    for k, words in enumerate(("SAM COUPÉ 512K", "ONE PLAYER")):
        view.words(words, 4.6, 12.0, 23.0 - 9.0 * k, C["ink"], font=BOLD)
    return view


# ---- Main ------------------------------------------------------------------------------------------------------------

def main(out):
    os.makedirs(out, exist_ok=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), front(), back(), tv(), disk()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 24, y - 24, x + 24, y + 24], fill=C[name])
    for name, image in (("print", atlas), ("screen", screens.screen(0))):
        path = os.path.join(out, f"samcoupe_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
