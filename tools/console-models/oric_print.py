"""The Oric card's printing, for the console theme's model (oric.py). oric_layout.py has the measurements and where each part is in the
atlas.

Writes two images into a folder:
- oric_print.png: the Atmos from above (the shiny inlay, the loudspeaker's holes, the badge, the words moulded along its back, the
  opening its keys stand in, each key's top with its legends), its back with its sockets; the recorder from above (its silver plate, the
  loudspeaker, the counter, the lid, the keys' names); the cassette (a made-up game's, Odyssey); the television's front; swatches. The
  legends and the badge are the real ones (oric_lettering.svg, traced from a CC0 photograph); the recorder's and the television's words
  are Arial, their makers' names left out.
- oric_screen.png: the glass with the start-up screen, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow, numpy):

    python tools/console-models/oric_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_print as c64_print  # noqa: E402
import oric_layout as L  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from oric_screens import still  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions and with its lettering."""

    def __init__(self, region, x0, x1, y0, y1, ground, up=True):
        super().__init__(L.REGIONS[region], x0, x1, y0, y1, ground, up)

    def ink(self, name, colour, place):
        """A traced legend: place(x, down) stands its points here."""
        loops = [[self.p(*self.at(*place(*q))) for q in loop] for loop in L.outlines(name)]
        xs, ys = [p[0] for loop in loops for p in loop], [p[1] for loop in loops for p in loop]
        x0, y0 = math.floor(min(xs)) - 2, math.floor(min(ys)) - 2
        size = (math.ceil(max(xs)) + 3 - x0, math.ceil(max(ys)) + 3 - y0)
        self.img.paste(colour + (255,), (x0, y0), loops_mask(size, lambda x, y: (x - x0, y - y0), loops))


# ---- The Atmos -------------------------------------------------------------------------------------------------------

def key_top(view, key):
    """A key's top seen from above, with its legends: where the model's planar UVs find them."""
    front, back = L.ROW_S[key.row], L.ROW_S[key.row] + L.TOP_DEEP
    top = C["redkey" if key.name in L.RED else "key"]
    view.fill(key.x - 1.4, key.x + key.w + 1.4, front - 1.6, back + 1.6, top)
    if key.name == "space":
        return
    middle = key.x + key.w / 2
    view.ink(key.name, C["ink"], lambda x, down: (middle + x, back - down))


def top():
    """The Atmos from above, in its deck's frame."""
    raised = C["raised"]
    view = View("top", -139.5, 139.5, -20.6, 157.7, C["shell"])
    # The round front edge catches the light, as in every photograph of it.
    for k in range(24):
        s = -18.4 + 0.42 * k
        view.fill(-139.5, 139.5, s, s + 0.6, tone(1.0 + 0.34 * math.exp(-((s + 13.6) / 2.0) ** 2), C["shell"]))
    for word, x in L.WORDS:
        view.words(word, 3.4, x, 153.0, C["word"])
    view.fill(-135.4, 135.4, -3.4, 151.2, raised)
    view.poly(L.BAND, C["band"])
    h = L.HOLES
    for i in range(h["columns"]):
        for j in range(h["rows"]):
            x = h["x"][0] + (h["x"][1] - h["x"][0]) * i / (h["columns"] - 1)
            s = h["s"][0] + (h["s"][1] - h["s"][0]) * j / (h["rows"] - 1)
            if j < 2:                                           # the inlay's holes have a rim that shines
                view.disc(x, s, h["r"] + 0.45, tone(1.9, C["band"]))
            view.disc(x, s, h["r"], C["hole"])
    badge(view)
    view.poly(L.WELL, C["well"])
    for key in L.KEYS:
        key_top(view, key)
    return view


def badge(view):
    """ORIC, its O struck through by the red line that runs on under it, and ATMOS 48K, on their black plate."""
    x, s, w, d = L.BADGE
    view.fill(x - 0.3, x + w + 0.3, s - 0.3, s + d + 0.3, tone(1.5, C["raised"]), r=1.8)
    view.fill(x + 0.25, x + w - 0.25, s + 0.25, s + d - 0.25, C["badge"], r=1.5)
    for name, colour in (("badge_oric", "logo"), ("badge_red", "slash"), ("badge_atmos", "logo")):
        view.ink(name, C[colour], lambda a, down: (x + a, s + d - down))


def back():
    """The box's back, seen from behind: the television's socket, RGB and tape, the printer's and the expansion's edges, power."""
    k = L.SOCKETS
    view = View("back", -L.BOX_X, L.BOX_X, 0.0, L.BACK_TALL, C["tray"], up=False)
    view.at = lambda x, down, at=view.at: at(-x, down)
    x, down = k["uhf"]
    view.fill(x - 6.6, x + 5.4, 6.8, down + 4.0, C["dark"], r=3.0)
    for r, colour in ((4.6, C["metal"]), (2.9, tone(0.5, C["metal"])), (1.6, C["dark"])):
        view.disc(x, down, r, colour)
    x0, x1, y0, y1 = k["dins"]
    view.fill(x0, x1, y0, y1, C["dark"], r=6.0)
    view.fill(x0, x1, y0, y0 + 6.0, C["dark"])
    for name in ("rgb", "tape"):
        x, down = k[name]
        view.disc(x, down, 6.6, tone(1.7, C["black"]))
        view.disc(x, down, 5.9, tone(0.8, C["black"]))
        for a in range(0, 226, 45):
            view.disc(x + 3.7 * math.cos(math.radians(a - 22)), down - 3.7 * math.sin(math.radians(a - 22)), 0.7, C["dark"])
    x0, x1, y0, y1 = k["edge"]
    view.fill(x0, x1, y0, y1, C["dark"], r=1.6)
    for a, b, pins in ((-33.0, -2.4, 10), (-81.4, -35.6, 17)):
        view.fill(a, b, y0 + 1.0, y1 - 1.4, tone(1.2, C["black"]))
        view.fill(a + 1.6, b - 1.6, y0 + 2.2, y1 - 3.0, C["dark"])
        for n in range(pins):
            for row in (0.0, 2.54):
                x = a + 4.0 + (b - a - 8.0) * n / (pins - 1)
                view.fill(x - 0.35, x + 0.35, y0 + 3.0 + row, y0 + 4.4 + row, (188, 164, 104))
    x, down = k["power"]
    view.disc(x, down, 3.4, tone(1.4, C["black"]))
    view.disc(x, down, 2.6, C["dark"])
    view.disc(x, down, 0.8, C["metal"])
    return view


# ---- The recorder ----------------------------------------------------------------------------------------------------

def recorder():
    """The recorder from above: x from its left, y back from its front."""
    r = L.RECORDER
    silver, black = C["silver"], C["black"]
    view = View("recorder", 0.0, r["size"][0], 0.0, r["size"][1], C["paint"])
    view.fill(*r["plate"], silver, r=1.4)
    a, b, c, e = r["speaker"]
    across, along = round((b - a) / r["mesh"]), round((e - c) / r["mesh"])
    for i in range(across):
        for j in range(along):
            view.disc(a + (b - a) * (i + 0.5) / across, c + (e - c) * (j + 0.5) / along, 0.66, black)
    a, b, c, e = r["counter"]
    view.fill(a, b, c, e, black)
    a, b, c, e = r["digits"]
    view.fill(a, b, c, e, C["pale"])
    view.words("046", 3.6, (a + b) / 2, (c + e) / 2, C["dark"])
    view.fill(*r["lid"], C["gap"], r=1.6)
    view.fill(*r["lid_plate"], C["lid"], r=1.0)
    a, b, c, e = r["window"]
    view.fill(a - 0.5, b + 0.5, c - 0.5, e + 0.5, C["gap"], r=1.8)
    view.words("AUTOMATIC DATA RECORDER", 3.4, 57.7, 52.4, black, font="arial.ttf")
    for x, y in r["mic"]:
        view.disc(x, y, 1.4, C["dark"])
    view.disc(*r["light"], 1.6, C["dark"])                      # its load/monitor light, unlit
    for (a, b), name in zip(r["keys"]["at"], r["keys"]["names"]):
        view.words(name, 2.9 if name != "STOP/EJECT" else 2.6, (a + b) / 2, 21.0, black, font="arial.ttf")
    return view


def cassette():
    """The cassette's face, its tape's edge at the foot: its label (a made-up game's) round its window and reels."""
    w, h, _ = L.CASSETTE["size"]
    view = View("cassette", 0.0, w, 0.0, h, C["cassette"], up=False)
    view.fill(4.0, w - 4.0, 4.0, h - 13.0, (236, 232, 220), r=2.0)
    art = space((440, 120)).convert("RGB")
    ship(ImageDraw.Draw(art), 120, 60, 2.0, "#FFFFFF", "#FFB23C")
    x0, y0, x1, y1 = view.box(6.0, 6.0, w - 6.0, 21.0)
    view.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    view.words("ODYSSEY", 7.4, w / 2, 26.4, (178, 44, 28), font="ariblk.ttf")
    view.fill(24.0, w - 24.0, 32.0, 44.0, (46, 46, 52), r=3.0)
    for x in (w / 2 - 21.25, w / 2 + 21.25):
        view.disc(x, 38.0, 5.2, (236, 232, 220))
        view.disc(x, 38.0, 3.2, C["dark"])
    view.poly([(22.0, h - 0.4), (w - 22.0, h - 0.4), (w - 25.0, h - 11.4), (25.0, h - 11.4)], tone(1.5, C["cassette"]))
    return view


# ---- The television --------------------------------------------------------------------------------------------------

def television():
    """Its front: the silver cap, the dark panel, the loudspeaker's mesh, the controls, the station numbers and the red switch."""
    t = L.TV
    half, panel, pale = t["half"], C["panel"], C["pale"]
    view = View("tv", -half, half, 0.0, t["height"], panel)
    view.fill(-half, half, t["cap"], t["height"], C["tvfront"])
    x0, x1, z0, z1 = t["speaker"]
    view.fill(x0, x1, z0, z1, tone(1.35, panel))
    for z in t["rules"]:
        view.fill(x0 + 2.0, x1, z - 0.6, z + 0.6, tone(0.72, pale))
    for word, z in t["words"]:
        view.fill(x0 + 4.0, x0 + 36.0, z - 0.5, z + 0.5, tone(0.55, pale))
        view.words(word, 5.0, x1 - 1.0, z, pale, font="arial.ttf", anchor="rm")
    a, b = t["numbers"]
    for k in range(8):
        view.words(str(k + 1), 4.8, x1 - 3.0, a + (b - a) * k / 7, pale, font="arial.ttf")
    x0, x1, z0, z1 = t["switch"]
    view.fill(x0, x1, z0, z1, C["switch"], r=0.8)
    view.words("ON-OFF", 4.6, x0 - 3.0, (z0 + z1) / 2, pale, font="arial.ttf", anchor="rm")
    view.disc(*t["light"], 2.6, tone(0.8, pale))
    return view


# ---- Main ------------------------------------------------------------------------------------------------------------

def print_atlas(out):
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["shell"])
    for view in (top(), back(), recorder(), cassette(), television()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 22, y - 21, x + 22, y + 21], fill=C[name])
    path = os.path.join(out, "oric_print.png")
    atlas.save(path, optimize=True)
    print(path)


def main(out):
    os.makedirs(out, exist_ok=True)
    print_atlas(out)
    path = os.path.join(out, "oric_screen.png")
    still().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
