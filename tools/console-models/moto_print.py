"""The Thomson MO5 card's printing, for the console theme's model (moto.py). moto_layout.py has the measurements and where each part is in the
atlas.

Writes two images into a folder:
- moto_print.png: the computer from above (its slots, its badge, every key with its white, yellow and black legends), its right end with the two
  sockets, its back, front and underside; the cartridge's label (a made-up game's); the television's front; swatches. The lettering is
  moto_lettering.svg's, traced from a public domain photograph (its header names it).
- moto_screen.png: the glass with BASIC on it, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow):

    python tools/console-models/moto_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moto_layout as L  # noqa: E402
import moto_screens as screens  # noqa: E402
import commodore_64_print as c64_print  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from retro_pc_print import rgb  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions and with its lettering; on() stands a point of the deck in the plan."""

    def __init__(self, region, x0, x1, y0, y1, ground):
        super().__init__(L.REGIONS[region], x0, x1, y0, y1, ground)

    @staticmethod
    def on(x, b, h=0.0):
        return L.place(x, b, h)[:2]

    def ink(self, name, colour, place, bold=1):
        """The words traced under a name, a loop in another taking away from it: place(x, down) stands their points here; bold: an odd number of
        pixels, to thicken lines that are drawn much smaller than they were traced."""
        loops = [[self.p(*self.at(*place(*q))) for q in loop] for loop in L.outlines(name)]
        mask = Image.new("L", self.img.size, 0)
        for loop in loops:
            x0, y0 = math.floor(min(p[0] for p in loop)) - 1, math.floor(min(p[1] for p in loop)) - 1
            x1, y1 = math.ceil(max(p[0] for p in loop)) + 2, math.ceil(max(p[1] for p in loop)) + 2
            one = Image.new("L", (x1 - x0, y1 - y0), 0)
            ImageDraw.Draw(one).polygon([(x - x0, y - y0) for x, y in loop], fill=255)
            mask.paste(ImageChops.difference(mask.crop((x0, y0, x1, y1)), one), (x0, y0))
        self.img.paste(colour + (255,), (0, 0), mask if bold == 1 else mask.filter(ImageFilter.MaxFilter(bold)))


# ---- The computer ----------------------------------------------------------------------------------------------------

def slots(view):
    """The slots across the back: each a sloping floor, dark at the back, with an open slit along its front."""
    v = L.VENTS
    for k in range(v["count"]):
        y = v["first"] + v["pitch"] * k
        for x0, x1 in ((-L.HALF, v["left"]), (v["right"], L.HALF)):
            for n in range(8):
                view.fill(x0, x1, y + v["wide"] * n / 8, y + v["wide"] * (n + 1) / 8 + 0.05, tone(1.12 - 0.05 * n, C["floor"]))
            view.fill(max(x0, -L.EDGE), min(x1, L.EDGE), y, y + 0.7, C["slot"])


def door(view):
    """The cartridges' door: its rim, and the two smoked flaps that meet in the middle."""
    (x0, x1), (y0, y1), e = L.DOOR["x"], L.DOOR["y"], L.DOOR["edge"]
    view.fill(x0, x1, y0, y1, C["rim"])
    view.fill(x0 + e, x1 - e, y0 + e, y1 - e, tone(1.3, C["flap"]))
    middle = (y0 + y1) / 2
    for n in range(10):                                         # a little lighter towards the front, as the photographs show them
        view.fill(x0 + e, x1 - e, y0 + e + n * 1.2, y0 + e + (n + 1) * 1.2 + 0.05, tone(2.1 - 0.06 * n, C["flap"]))
    view.fill(x0 + e, x1 - e, middle - 0.45, middle + 0.45, C["black"])


def key_tops(view):
    """Each key's top, the dark gap round it in the deck, and the coloured faces of SHIFT and BASIC inside their taupe rims."""
    high = L.KEY["high"]
    half = L.KEY["size"] / 2
    for key in L.keyboard():
        a, b = (view.on(0, key.b + s * (half + 0.55))[1] for s in (-1, 1))
        view.fill(key.x0 - 0.55, key.x1 + 0.55, a, b, C["seam"], r=1.6)
    for key in L.keyboard():
        a, b = (view.on(0, key.b + s * half, high)[1] for s in (-1, 1))
        view.fill(key.x0, key.x1, a, b, tone(0.76, C["key"]) if key.colour == "basic" else C["key"], r=L.KEY["r"])
        if key.colour != "key":
            view.fill(key.x0 + 0.5, key.x1 - 0.5, a + 0.5, b - 0.5, C[key.colour], r=1.0)


def top():
    view = View("top", -L.HALF, L.HALF, 0.0, L.DEPTH, C["case"])
    view.fill(-L.HALF, L.HALF, 0.0, L.TOP[1][0], tone(1.1, C["case"]))          # the front slope and the flat back catch a little more light
    view.fill(-L.HALF, L.HALF, L.TOP[2][0], L.DEPTH, tone(1.06, C["case"]))
    slots(view)
    door(view)
    key_tops(view)
    flat = lambda x, down: (x, -down)  # noqa: E731
    view.ink("mo5", C["badge"], flat)
    view.ink("thomson", C["white"], flat)
    view.ink("initial", C["white"], flat)
    view.ink("accents", C["accent"], lambda x, down: view.on(x, -down))
    for name, colour in (("dark", "ink"), ("white", "white"), ("yellow", "sign")):
        view.ink(name, C[colour], lambda x, down: view.on(x, -down, L.KEY["high"]))
    return view


def seam_line(view, points):
    view.line([view.at(*p) for p in points], C["seam"], 1.1)


def right():
    """The right end, y back: the line between the shells, and the two DIN sockets in their raised outline with the pen's sign and a cassette's."""
    view = View("right", 0.0, L.DEPTH, 0.0, 49.0, C["side"])
    view.poly(L.SEAM + [(L.DEPTH, L.SEAM[-1][1]), (L.DEPTH, 0.0), (0.0, 0.0)], C["lower"])
    seam_line(view, L.SEAM)
    line, black = C["relief"], C["black"]
    y0, y1, z0, z1 = L.RELIEF
    (ax, ay), (bx, by) = view.at(y0, z1), view.at(y1, z0)
    view.rect_(ax, ay, bx, by, None, r=(z1 - z0) / 2 - 0.4, outline=line, width=0.45)
    for (y, z), pins in zip(L.SOCKETS, ((150, 200, 270, 340, 30), (160, 215, 270, 325, 20))):
        view.disc(y, z, 8.4, tone(0.7, C["lower"]))
        view.disc(y, z, 7.0, black)
        view.disc(y, z, 5.4, tone(1.9, black))
        view.fill(y - 1.1, y + 1.1, z + 3.4, z + 6.4, black)
        for a in pins:
            view.disc(y + 3.3 * math.cos(math.radians(a)), z + 3.3 * math.sin(math.radians(a)), 0.75, black)
    stroke = lambda points: view.line([view.at(*p) for p in points], line, 0.5)  # noqa: E731
    stroke([(118.4, 22.8), (120.0, 21.6), (128.0, 21.6), (128.0, 24.0), (120.4, 24.0), (118.4, 22.8)])
    for y in (129.2, 130.2, 131.2):
        stroke([(y, 21.6), (y + 0.5, 24.0)])
    for y in (173.2, 175.8):
        view.disc(y, 22.8, 1.3, line)
        view.disc(y, 22.8, 0.7, C["lower"])
    return view


def back():
    """The back as seen from behind: the clips' slots, the power socket, where the television's lead comes out, and the expansion port."""
    view = View("back", -L.HALF, L.HALF, 0.0, 49.0, C["lower"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    black, line = C["black"], C["relief"]
    view.fill(-L.HALF, L.HALF, 42.6, 43.4, line)
    for x in (131.2, 0.0, -129.7):
        view.fill(x - 4.5, x + 4.5, 40.4, 42.6, black)
    for x in (134.4, -132.0):
        view.fill(x - 6.0, x + 6.0, 23.2, 25.4, black)
        view.disc(x, 24.3, 2.6, black)
    view.disc(36.4, 20.5, 4.6, black)
    view.disc(36.4, 20.5, 1.4, C["metal"])
    view.fill(-11.6, 13.2, 11.4, 15.8, black)
    view.disc(0.8, 13.5, 6.6, black)
    view.disc(0.8, 13.5, 4.8, tone(1.6, black))
    for x in (-37.7, -115.0):
        view.fill(x - 0.5, x + 0.5, 5.0, 27.0, line)
    view.fill(-115.0, -37.7, 4.6, 5.4, line)
    view.fill(-105.0, -48.4, 7.8, 20.0, black)
    view.fill(-102.6, -50.8, 12.6, 15.6, tone(0.72, C["metal"]))
    return view


def front():
    view = View("front", -L.HALF, L.HALF, 0.0, 26.0, C["front"])
    z = L.SEAM[0][1]
    view.fill(-L.HALF, L.HALF, 0.0, z, C["lower"])
    view.fill(-L.HALF, L.HALF, z - 0.7, z + 0.5, C["seam"])
    return view


def under():
    """The underside as seen from below: its two panels of slots."""
    view = View("under", -L.HALF, L.HALF, 0.0, L.DEPTH, C["under"])
    for x0 in (-79.0, 13.0):
        view.fill(x0, x0 + 61.0, 27.0, 130.0, tone(1.12, C["under"]))
        for k in range(13):
            view.fill(x0 + 6.0, x0 + 54.0, 33.0 + 7.5 * k, 34.6 + 7.5 * k, C["black"])
    return view


# ---- What goes with it -----------------------------------------------------------------------------------------------

def label():
    """A MEMO5 cartridge's label, in the manner of the real ones: a pale field ruled in blue, and MO5 in a yellow point under it, which shows
    which way it goes in."""
    (x0, x1), (z0, z1) = L.LABEL["x"], L.LABEL["z"]
    view = View("label", x0, x1, z0, z1, C["labelblack"])
    view.fill(-20.0, 20.0, -47.0, -19.4, C["paper"], r=3.6)
    for k in range(5):
        view.fill(-20.0, 20.0, -24.6 - 4.8 * k, -24.1 - 4.8 * k, C["rule"])
    art = screens.title(L.START).crop((10, 8, 226, 156)).resize((864, 592), Image.NEAREST)
    (ax, ay), (bx, by) = view.p(*view.at(-14.0, -21.2)), view.p(*view.at(14.0, -45.2))
    view.img.paste(art.resize((round(bx - ax), round(by - ay)), Image.LANCZOS), (round(ax), round(ay)))
    view.poly([(-20.0, -48.4), (20.0, -48.4), (20.0, -50.4), (0.0, -57.0), (-20.0, -50.4)], C["arrow"])
    loops = [p for loop in L.outlines("mo5") for p in loop]
    x, y, k = (min(p[0] for p in loops) + max(p[0] for p in loops)) / 2, (min(p[1] for p in loops) + max(p[1] for p in loops)) / 2, 0.235
    view.ink("mo5", C["labelblack"], lambda a, down: ((a - x) * k, -51.5 - (down - y) * k), bold=5)
    return view


def ribs():
    """The cartridge's back, seen from behind: ribs to hold it by."""
    wide, high = L.CART["wide"], L.CART["long"]
    view = View("ribs", 0.0, wide, 0.0, high * 0.5, C["cartside"])
    for k in range(13):
        view.fill(3.0, wide - 3.0, 4.0 + 2.6 * k, 5.2 + 2.6 * k, tone(0.6, C["cartside"]))
    return view


def television():
    """The television's front: the pale line round it, its dark frame with the maker's name, and the panel under it with the keys."""
    t = L.TV
    half, (z0, z1) = t["half"], t["frame"]
    view = View("tv", -half, half, 0.0, z1, C["tv"])
    view.fill(-half, half, z0, z1, C["trim"], r=t["r"])
    e = t["trim"] * 1.6
    view.fill(-half + e, half - e, z0 + 1.0, z1 - e, C["bezel"], r=t["r"] - e)
    view.fill(-half, half, z0, z0 + 6.0, tone(1.5, C["bezel"]))
    x0, x1, foot, top_ = t["name"]
    loops = [p for loop in L.outlines("thomson") for p in loop if p[0] > 83.0]
    a, b, c, d = min(p[0] for p in loops), max(p[0] for p in loops), min(p[1] for p in loops), max(p[1] for p in loops)
    words = lambda x, down: (x0 + (x - a) * (x1 - x0) / (b - a), top_ - (down - c) * (top_ - foot) / (d - c)) if x > 83.0 else (0.0, 610.0)  # noqa: E731
    view.ink("thomson", C["white"], words)
    p0, p1 = t["panel"]
    view.fill(-half, half, 0.0, p1 + 6.0, C["bezel"])
    for part, colour in (("left", "panel"), ("smoked", "smoked"), ("keys", "panel")):
        view.fill(*t[part], p0, p1, C[colour])
    x, z, w, h = t["knob"]
    view.disc(x - 30.0, z, 7.0, tone(0.7, C["panel"]))
    view.fill(x - w, x + w, z - h, z + h, C["black"], r=w)
    for k in range(9):
        for row in range(3):
            if row < 2 or k < 4:
                x = -2.0 + 38.0 * k + (20.0 if k > 3 else 0.0)
                view.fill(x - 12.0, x + 12.0, 100.0 - 28.0 * row, 114.0 - 28.0 * row, C["tvkey"], r=2.0)
    return view


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), right(), back(), front(), under(), label(), ribs(), television()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 16, y - 16, x + 16, y + 16], fill=C[name])
    atlas.save(os.path.join(out, "moto_print.png"))
    screens.screen(0).save(os.path.join(out, "moto_screen.png"))
    print("moto_print.png", atlas.size, "moto_screen.png", L.SCREEN_PX)


if __name__ == "__main__":
    main()
