"""The Dragon 32 and Tano Dragon cards' printing, for the console theme's models (dragon32.py). dragon32_layout.py has the
measurements, where each part is in the atlas and what differs between the two.

Writes two images into a folder:
- <kind>_print.png: the computer seen from above (the badge, the grooves across it, the fine line round the keys, the opening they
  stand in, each key's top with its legend, the vents), its two ends with the groove between its halves and the sockets, its front
  and its back; the cartridge's top (a made-up game's, on a label in the manner of Dragon Data's); the television's front and top;
  swatches. The badges' words, the Dragon's mark and the legends are the real ones (dragon32_lettering.svg).
- <kind>_screen.png: the glass with the start-up screen, the `video` material's texture: the video's first frame.

Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system Python (Pillow, numpy, scipy):

    python tools/console-models/dragon32_print.py dragon32 artifacts/made-up-games <out folder>

and the same with tanodragon.
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_print as c64_print  # noqa: E402
import dragon32_layout as L  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from dragon32_screens import Screens  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import gradient  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
W = L.WIDTH / 2


class View(c64_print.View):
    """The Commodore 64's View, into these cards' regions and with their words."""

    def __init__(self, name, x0, x1, y0, y1, ground, up=True):
        super().__init__(L.REGIONS[name], x0, x1, y0, y1, ground, up)

    def ink(self, name, fill, place):
        """One of the traced words: place(x, down) stands its points here. fill: a colour, or the colours across it from its left
        to its right, (from, colour)."""
        loops = [[self.p(*self.at(*place(*q))) for q in loop] for loop in L.outlines(name)]
        xs, ys = [p[0] for loop in loops for p in loop], [p[1] for loop in loops for p in loop]
        x0, y0 = math.floor(min(xs)) - 2, math.floor(min(ys)) - 2
        size = (math.ceil(max(xs)) + 3 - x0, math.ceil(max(ys)) + 3 - y0)
        paint = Image.new("RGBA", size, fill + (255,)) if isinstance(fill, tuple) else \
            gradient((size[1], size[0]), fill).transpose(Image.ROTATE_90)
        self.img.paste(paint, (x0, y0), loops_mask(size, lambda x, y: (x - x0, y - y0), loops))


# ---- The computer ----------------------------------------------------------------------------------------------------

def badge(view, kind):
    """The badge in its recess: the mark, the name in its colours, and the maker's words."""
    x0, x1, y0, y1 = L.BADGE
    look = L.KINDS[kind]
    place = lambda x, down: (x, L.LETTERS_BACK - down)  # noqa: E731
    view.fill(x0 - 0.9, x1 + 0.9, y0 - 0.9, y1 + 0.9, tone(0.74, rgb(look["case"])), r=2.0)
    view.fill(x0, x1, y0, y1, C["badge"], r=1.6)
    rainbow = [(at, rgb(colour)) for at, colour in look["rainbow"]]
    if kind == "dragon32":
        for name, fill in (("d_mark", rgb(look["mark"])), ("d_dragon", rainbow), ("d_32", C["white"]), ("d_data", C["white"])):
            view.ink(name, fill, place)
        return
    # The Tano's mark is the same one, smaller.
    (mx, my), (nx, ny), k = (-136.0, 3.1), (-129.9, 6.6), 0.64
    view.ink("d_mark", rgb(look["mark"]), lambda x, down: place(nx + (x - mx) * k, ny + (down - my) * 0.735))
    for name, fill in (("t_dragon", rainbow), ("t_by", rgb(look["mark"])), ("t_tano", rgb(look["mark"]))):
        view.ink(name, fill, place)


def key_top(view, key, letters):
    """A key's top seen from above, with its legend: where the model's planar UVs find them."""
    half = key.w * L.U / 2 - 0.4
    view.fill(key.x - half, key.x + half, key.y - key.deep / 2 - 1.5, key.y + key.deep / 2 + 1.5, C["key"])
    name = f"{letters}_{'shift' if key.name == 'shift2' else key.name}"
    if not L.outlines(name):
        return
    # A little smaller, clear of the round edges; the back row's, a figure under a sign, about their middle.
    downs = [down for loop in L.outlines(letters + "_d2") for _, down in loop]
    tall, middle = (0.84, (min(downs) + max(downs)) / 2) if key.row == 0 else (0.92, L.LEGEND_Y[key.row] + 7.0 - key.y)
    view.ink(name, C["ink"], lambda x, down: (key.x + 0.94 * x, key.y + tall * (middle - down)))


def top(kind):
    """The computer from above."""
    look, case = L.KINDS[kind], rgb(L.KINDS[kind]["case"])
    view = View("top", -W, W, 0.0, L.DEPTH, case)
    view.fill(-W, W, L.STEP[0], L.RIDGE[0], tone(0.91, case))   # the step, steeper than the rest, catches less light from above
    g = L.GROOVES
    for k in range(g["count"]):                                 # their feet shaded, the edge that faces the viewer light
        y = g["first"] + g["pitch"] * k
        view.fill(-W, W, y, y + g["wide"], tone(0.8, case))
        view.fill(-W, W, y + g["wide"] - 0.9, y + g["wide"], tone(0.68, case))
    badge(view, kind)
    x, y0, y1 = L.PANEL
    view.fill(-x - 0.5, x + 0.5, y0 - 0.5, y1 + 0.5, tone(0.84, case), r=4.0)
    view.fill(-x + 0.3, x - 0.3, y0 + 0.3, y1 - 0.3, case, r=3.4)
    v = L.VENTS
    x, y0, y1 = v["panel"]
    view.fill(-x - 0.4, x + 0.4, y0 - 0.4, y1, tone(0.86, case), r=4.0)
    view.fill(-x + 0.3, x - 0.3, y0 + 0.3, y1, case, r=3.4)
    for side in (-1, 1):
        for k in range(v["count"]):
            at = side * (v["x"][0] + (v["x"][1] - v["x"][0]) * k / (v["count"] - 1))
            view.fill(at - v["wide"] / 2, at + v["wide"] / 2, *v["y"], tone(0.6, case))         # any darker, they'd dot in the grid
    view.poly(L.WELL, C["well"])
    for key in L.keyboard():
        key_top(view, key, look["letters"])
    return view


def seam(view, points, case):
    """The groove between the case's halves, no darker than its shade so that it doesn't break up when small."""
    for (y0, z0), (y1, z1) in zip(points, points[1:]):
        view.line([view.at(y0, z0 + 1.5), view.at(y1, z1 + 1.5)], tone(1.05, case), 0.8)
        view.line([view.at(y0, z0), view.at(y1, z1)], tone(0.56, case), 1.9)


def right(kind):
    """The right end: the seam, the joints either side of the cartridge's slot, and the slot's housing."""
    case = rgb(L.KINDS[kind]["case"])
    view = View("right", 0.0, L.DEPTH, 0.0, L.TALL, case)
    seam(view, L.SEAM, case)
    for (y0, z0), (y1, z1) in (((146.0, 53.0), L.SLOT["top"][:1] + (36.0,)), ((281.0, 57.0), (276.5, 36.0))):
        view.line([view.at(y0, z0), view.at(y1, z1)], tone(0.8, case), 0.7)
    return view


def left(kind):
    """The left end, seen from there: the seam and the sockets: the television's, reset, the joysticks' and the cassette
    recorder's in their window, the printer's."""
    case = rgb(L.KINDS[kind]["case"])
    view = View("left", 0.0, L.DEPTH, 0.0, L.TALL, case)
    view.at = lambda y, z, at=view.at: at(L.DEPTH - y, z)
    seam(view, L.SEAM, case)
    view.disc(293.0, 21.6, 7.2, C["metal"])
    view.disc(293.0, 21.6, 4.6, C["dark"])
    view.disc(293.0, 21.6, 2.2, C["gold"])
    view.disc(267.0, 20.0, 5.4, C["dark"])
    view.fill(170.0, 249.0, 12.6, 30.4, C["dark"], r=8.8)
    count = 3 if kind == "dragon32" else 4                      # the Dragon 64's serial socket fills the last place
    for k in range(count):
        view.disc(239.0 - 20.0 * k, 21.6, 7.0, (54, 54, 56))
        for pin in range(5):
            a = math.radians(200 + 35 * pin)
            view.disc(239.0 - 20.0 * k + 4.0 * math.cos(a), 21.6 + 4.0 * math.sin(a), 0.7, C["gold"])
    view.fill(123.0, 164.0, 9.6, 21.4, C["dark"])
    view.fill(127.0, 160.0, 13.0, 18.0, (52, 52, 54))
    return view


def front(kind):
    case = rgb(L.KINDS[kind]["front"])
    view = View("front", -W, W, 0.0, L.FRONT_TALL, case)
    seam(view, [(-W, L.SEAM[0][1]), (W, L.SEAM[0][1])], case)
    return view


def back(kind):
    """The back, seen from behind: the seam, the power supply's socket, the switch (on the Tano, whose switch is on its supply, the
    television's channel) and the monitor's."""
    case = rgb(L.KINDS[kind]["case"])
    view = View("back", -W, W, 0.0, L.BACK_TALL, case)
    view.at = lambda x, z, at=view.at: at(-x, z)
    seam(view, [(-W, L.SEAM[2][1]), (W, L.SEAM[2][1])], case)
    view.fill(-34.0, 3.0, 10.0, 28.0, tone(1.05, case), r=2.0)
    view.fill(-32.0, 1.0, 11.6, 26.4, tone(0.8, case), r=1.4)
    view.fill(-25.0, -6.0, 13.6, 24.4, C["metal"], r=2.5)
    for row, pins in ((21.0, 5), (17.0, 4)):
        for k in range(pins):
            view.disc(-15.5 + (k - (pins - 1) / 2) * 3.2, row, 0.8, C["dark"])
    if kind == "dragon32":
        view.disc(-47.0, 18.5, 6.4, C["dark"])
    else:
        view.fill(-53.0, -41.0, 15.6, 21.4, C["dark"], r=0.8)
        view.fill(-51.5, -47.0, 16.4, 20.6, C["metal"])
    view.disc(-82.0, 21.0, 11.4, tone(1.05, case))
    view.disc(-82.0, 21.0, 9.4, C["dark"])
    view.disc(-82.0, 21.0, 6.6, (54, 54, 56))
    return view


# ---- The cartridge ---------------------------------------------------------------------------------------------------

def cartridge(kind):
    """The cartridge's top, its grip away from the computer: x across it, y up from the end that goes in. The label is laid out as
    Dragon Data's are, in red on white, with the made-up game's name."""
    long, wide, _ = L.CART["size"]
    view = View("cart", -wide / 2, wide / 2, 0.0, long, C["carttop"])
    for side in (-1, 1):
        view.fill(side * 44.6 - 0.4, side * 44.6 + 0.4, 0.0, long, tone(0.6, C["carttop"]))
    view.fill(-29.0, 29.0, 62.0, 74.0, tone(0.45, C["carttop"]), r=2.0)
    view.fill(-28.0, 28.0, 62.8, 71.6, tone(0.72, C["carttop"]), r=2.0)
    red = (206, 58, 40)
    view.fill(-41.5, 41.5, 33.0, 51.0, C["white"], r=1.6)
    names, start = (("d_dragon", "d_32"), -75.7) if kind == "dragon32" else (("t_dragon", "t_by", "t_tano"), -106.6)
    k, reach = 0.17, 18.0 - start                               # the badge's mark and name, small and in one colour
    view.ink("d_mark", red, lambda x, down: ((x + 102.0 - 2.0 - reach / 2 + 10.0) * k, 48.6 - (down - 12.0) * k * 0.8))
    for name in names:
        view.ink(name, red, lambda x, down: ((x - start - reach / 2 + 10.0) * k, 48.6 - (down - 12.5) * k))
    view.words("ODYSSEY" if kind == "dragon32" else "GHOULISH GUS", 8.4, 0.0, 41.4, red, font="arial.ttf")
    for side in (-1, 1):
        view.disc(side * 38.0, 8.0, 2.0, tone(0.5, C["carttop"]))
    return view


# ---- The television --------------------------------------------------------------------------------------------------

def tv_front():
    """Its front: the loudspeaker's slots under the screen, and a warmer line round the bezel."""
    t, face = L.TV, C["set"]
    view = View("tv", -t["width"] / 2, t["width"] / 2, 0.0, t["height"], face)
    x0, x1, z0, z1 = t["bezel"]
    view.fill(x0 - 2.0, x1 + 2.0, z0 - 2.0, z1 + 2.0, tone(0.8, face), r=8.0)
    view.fill(x0, x1, z0, z1, C["bezel"], r=6.0)
    a, b, low, high = t["grille"]
    for k in range(22):
        x = a + (b - a) * k / 21
        view.fill(x - 1.4, x + 1.4, low, high, tone(0.62, face))
    return view


def tv_top():
    """Its top, from the front's edge back: the dark strip its handle and its controls lie in."""
    t, face = L.TV, C["set"]
    deep = t["width"] * L.REGIONS["tvtop"][3] / L.REGIONS["tvtop"][2]
    view = View("tvtop", -t["width"] / 2, t["width"] / 2, 0.0, deep, face)
    x0, x1, y0, y1 = t["strip"]
    view.fill(x0 - 2.0, x1 + 2.0, y0 - 2.0, y1 + 2.0, tone(0.8, face), r=4.0)
    view.fill(x0, x1, y0, y1, C["strip"], r=3.0)
    view.fill(x0 + 10.0, x1 - 50.0, (y0 + y1) / 2 - 3.0, (y0 + y1) / 2 + 3.0, (54, 55, 58), r=2.0)
    return view


# ---- Main ------------------------------------------------------------------------------------------------------------

def print_atlas(kind, out):
    case = rgb(L.KINDS[kind]["case"])
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), case)
    for view in (top(kind), right(kind), left(kind), front(kind), back(kind), cartridge(kind), tv_front(), tv_top()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 27, y - 27, x + 27, y + 27], fill=case if name == "case" else C[name])
    path = os.path.join(out, f"{kind}_print.png")
    atlas.save(path, optimize=True)
    print(path)


def main(kind, made_up_dir, out):
    os.makedirs(out, exist_ok=True)
    print_atlas(kind, out)
    path = os.path.join(out, f"{kind}_screen.png")
    Screens(kind, made_up_dir).frame(0).save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3]))
