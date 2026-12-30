"""The Commodore Plus/4 card's printing, for the console theme's model (plus4.py). plus4_layout.py has the measurements and where
each part is in the atlas.

Writes two images into a folder:
- plus4_print.png: the computer seen from above (the badge, the line round the keys, the opening they stand in, each key's top
  with its legend, the function keys' names), the fronts of the keys that have a second legend, its two ends and its back with
  their sockets; the 1531 from above (its silver plate, Commodore's band and stripes, the keys' names, the counter, the light);
  the cassette (a made-up game's, Odyssey); the monitor's front, and its foot again, finer; swatches. The badge's words, on the
  1531 and the monitor too, are the real ones (plus4_lettering.svg); the graphics signs are those traced for the Commodore 64's card, whose keys have the
  same; the keys' legends, a plain sans serif on the real ones, are set in Arial at their measured size and place.
- plus4_screen.png: the glass with the start-up screen, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow, numpy):

    python tools/console-models/plus4_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_layout as c64  # noqa: E402
import commodore_64_print as c64_print  # noqa: E402
import plus4_layout as L  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from plus4_screens import still  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
W = L.W


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions and with its words."""

    def __init__(self, region, x0, x1, y0, y1, ground, up=True):
        super().__init__(L.REGIONS[region] if isinstance(region, str) else region, x0, x1, y0, y1, ground, up)

    def loops(self, outlines, colour, place):
        """Traced outlines: place(x, down) stands their points here."""
        loops = [[self.p(*self.at(*place(*q))) for q in loop] for loop in outlines]
        xs, ys = [p[0] for loop in loops for p in loop], [p[1] for loop in loops for p in loop]
        x0, y0 = math.floor(min(xs)) - 2, math.floor(min(ys)) - 2
        size = (math.ceil(max(xs)) + 3 - x0, math.ceil(max(ys)) + 3 - y0)
        self.img.paste(colour + (255,), (x0, y0), loops_mask(size, lambda x, y: (x - x0, y - y0), loops))

    def ink(self, name, colour, place):
        self.loops(L.outlines(name), colour, place)

    def stripes(self, place, dim=1.0):
        """The badge's 37 stripes; place(x, down) stands the badge's points here."""
        s, k = L.STRIPES, 0
        for colour, count in s["colours"]:
            for _ in range(count):
                x = s["x"] + s["pitch"] * k
                (x0, y0), (x1, y1) = place(x, s["y"][0]), place(x + s["w"], s["y"][1])
                self.fill(x0, x1, min(y0, y1), max(y0, y1), tone(dim, rgb(colour)))
                k += 1


# ---- The computer ----------------------------------------------------------------------------------------------------

SIGNS = {"plus": "+", "minus": "\u2212", "equals": "=", "at": "@", "pound": "\u00a3", "star": "*"}
PAIRS = {"d1": "!1", "d2": '"2', "d3": "#3", "d4": "$4", "d5": "%5", "d6": "&6", "d7": "'7", "d8": "(8", "d9": ")9", "d0": "\u21910",
         "colon": "[:", "semi": "];", "comma": "<,", "stop": ">.", "slash": "?/"}
WORDS = {"esc": "Esc", "clear": "Clear Home", "inst": "Inst Del", "control": "Control", "control2": "Control", "run": "Run Stop",
         "lock": "Shift Lock", "return": "Return", "shift": "Shift", "shift2": "Shift"}


def key_top(view, key):
    """A key's top seen from above, with its legend: where the model's planar UVs find them."""
    x1, back = key.x + key.w * L.U, key.back[0]
    view.fill(key.x, x1, key.front[0] - 1.6, back + 1.6, C["key"])
    left, ink = key.x + 4.9, C["ink"]
    if key.name == "cbm":
        view.ink("mark", ink, lambda x, down: (left + (x - 2.1) * 0.68, back - 2.6 - (down - 1.9) * 0.68))
    elif key.name in WORDS:
        for k, word in enumerate(WORDS[key.name].split(" ")):
            view.words(word, 3.7, left, back - 3.6 - 3.5 * k, ink, font="arial.ttf", anchor="lm")
    elif key.name in PAIRS:
        for k, sign in enumerate(PAIRS[key.name]):
            font = "seguisym.ttf" if sign == "\u2191" else "arialbd.ttf"
            view.words(sign, 5.0, left, back - 4.0 - 4.6 * k, ink, font=font, anchor="lm")
    elif key.name != "space":
        view.words(SIGNS.get(key.name, key.name.upper()), 6.4, left, back - 5.0, ink, anchor="lm")


def badge(view):
    """The badge let into the block: Commodore's mark and name, the stripes, plus/4."""
    x0, y0, w, h = L.BADGE
    view.fill(x0 - 0.5, x0 + w + 0.5, y0 - 0.5, y0 + h + 0.5, tone(1.3, C["case"]), r=0.8)
    view.fill(x0, x0 + w, y0, y0 + h, tone(0.72, C["case"]), r=0.6)
    place = lambda x, down: (x0 + x, y0 + h - down * h / 10.6)  # noqa: E731
    for name in ("mark", "commodore", "plus4"):
        view.ink(name, C["white"], place)
    view.stripes(place)


def top():
    """The computer from above."""
    case = C["case"]
    view = View("top", -W, W, 0.0, L.DEPTH, case)
    view.fill(-W, W, L.LIP - 0.5, L.LIP + 0.6, tone(0.74, case))      # the joint behind the front lip
    middle = [sum(p[k] for p in L.PLATE) / 4 for k in (0, 1)]
    view.poly(L.PLATE, tone(0.62, case))
    view.poly([(x - math.copysign(0.6, x - middle[0]), y - math.copysign(0.6, y - middle[1])) for x, y in L.PLATE], case)
    view.poly(L.WELL, C["well"])
    badge(view)
    for key in L.keyboard():
        key_top(view, key)
    return view


def function_keys():
    """The function keys' faces, one over the other: each with its two names."""
    f = L.FKEYS
    tall = f["foot"][1] - f["foot"][0]
    view = View("fkeys", 0.0, f["width"], 0.0, tall * len(f["names"]), C["fkey"], up=False)
    for k, name in enumerate(f["names"]):
        view.words(name, 3.9, 1.8, tall * k + 3.0, C["ink"], font="arial.ttf", anchor="lm")
    return view


def fronts(atlas):
    """The keys' fronts' second legends, grey: a colour's or a mode's name in two lines, or the two graphics signs."""
    grey = C["sign"]
    for name, rect in L.front_cells().items():
        cell = View(rect, -L.U / 2, L.U / 2, 0.0, L.FRONT_TALL, C["keyfront"], up=False)
        if name in L.FRONT_WORDS:
            for k, word in enumerate(L.FRONT_WORDS[name].split(" ")):
                cell.words(word.replace("_", " "), 3.4, -3.2 + k * 0.6, 2.6 + 3.0 * k, grey, font="arialbd.ttf", anchor="lm")
        elif name == "equals":
            cell.words("\u03c0", 4.6, -1.8, 2.8, grey, font="arialbd.ttf")
            cell.words("\u2190", 5.0, 2.6, 3.0, grey, font="seguisym.ttf")
        else:
            loops = c64.outlines("f_" + name)
            low = min(down for loop in loops for _, down in loop)
            cell.loops(loops, grey, lambda x, down: (0.8 * x + 0.4, 1.7 + 0.8 * (down - low)))
        cell.paste(atlas)


def end(region, right):
    """One of its ends: the groove between its halves; on the right the reset button and the power switch, on the left the
    television's socket and the channel switch."""
    case = C["case"]
    view = View(region, 0.0, L.DEPTH, 0.0, 66.0, case)
    if not right:                                               # seen from its left the front is at the right
        view.at = lambda y, z, at=view.at: at(L.DEPTH - y, z)
    line = [view.at(y, L.seam_z(y)) for y in (L.LIP, L.REAR)]
    view.line(line, tone(0.52, case), 1.3)
    view.line([view.at(L.LIP, L.seam_z(L.LIP)), view.at(L.LIP, 26.0)], tone(0.52, case), 1.3)
    if right:
        view.fill(129.4, 140.6, 10.6, 20.6, C["dark"])
        view.fill(133.5, 138.5, 13.4, 18.4, (206, 200, 178))
        view.fill(147.4, 161.4, 10.8, 25.0, C["metal"])
        view.fill(149.0, 160.2, 12.2, 24.2, C["dark"])
        view.fill(154.4, 160.2, 12.2, 24.2, (52, 52, 54))
    else:
        view.disc(162.0, 17.0, 6.2, C["metal"])
        view.disc(162.0, 17.0, 3.8, (74, 52, 50))
        view.disc(162.0, 17.0, 1.6, C["dark"])
        view.fill(140.0, 149.0, 13.0, 20.0, (40, 40, 42))
    return view


def back():
    """Its back, seen from behind: power, serial, cassette, user port, memory expansion, two joysticks and video."""
    view = View("back", -W, W, 0.0, 66.0, C["case"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    view.fill(125.0, 137.0, 15.6, 27.6, C["dark"], r=2.0)       # the power supply's, square
    view.fill(126.6, 135.4, 17.2, 26.0, (56, 56, 58), r=1.6)
    for x, z, r in ((104.2, 21.6, 7.4), (83.8, 17.4, 5.2), (-85.0, 18.3, 5.0), (-101.8, 18.3, 5.0), (-129.6, 22.0, 7.4)):
        view.disc(x, z, r, C["dark"])
        view.disc(x, z, r * 0.84, (92, 92, 92))
        view.disc(x, z, r * 0.72, (30, 30, 32))
        for k in range(6):
            a = math.radians(30 + 60 * k)
            view.disc(x + r * 0.42 * math.cos(a), z + r * 0.42 * math.sin(a), r * 0.09, C["gold"])
    view.fill(0.6, 72.4, 1.8, 24.0, C["dark"])                  # the user port: the board's edge in it
    view.fill(4.0, 69.0, 9.0, 11.6, C["gold"])
    view.fill(-70.0, -5.0, 7.6, 29.6, C["dark"])                # memory expansion, where a cartridge goes
    view.fill(-66.0, -9.0, 13.0, 21.0, (62, 62, 64))
    view.fill(-62.0, -13.0, 15.6, 18.4, C["gold"])
    return view


# ---- The 1531 --------------------------------------------------------------------------------------------------------

def deck():
    """The Datassette from above: x from its left, y back from its front."""
    d = L.DECK
    case, plate = C["deck"], C["plate"]
    view = View("deck", 0.0, d["size"][0], 0.0, d["size"][1], case)
    x0, x1, y0, y1 = d["plate"]
    view.fill(x0 - 0.5, x1 + 0.5, y0 - 1.0, y1 + 0.5, tone(0.7, case), r=3.0)
    view.fill(x0, x1, y0, y1, plate, r=2.6)
    for a, b in d["arms"]:
        view.fill(a, b, -1.0, y0 - 0.8, plate)
    view.fill(0.0, x0 - 0.8, d["seam"] - 0.5, d["seam"] + 0.5, tone(0.5, case))
    view.fill(x1 + 0.8, d["size"][0], d["seam"] - 0.5, d["seam"] + 0.5, tone(0.5, case))
    a, b, c, e = d["lid"]
    view.fill(a, b, c, e, tone(0.52, plate), r=2.0)              # the gap round the lid, light enough not to dot in the grid
    view.fill(a + 1.5, b - 1.5, c + 1.5, e - 1.5, plate, r=1.4)
    view.poly([(x + (1.1 if x > 81.0 else -1.1), y + (1.1 if y > 95.0 else -1.1)) for x, y in d["window"]], tone(0.52, plate))
    view.fill(*d["band"], C["band"], r=1.6)
    for a, b in d["stripes"]:
        view.fill(a, b, d["band"][2], d["band"][3], C["band"])
    # The badge's mark and name, twice their size on the badge.
    bx, by = d["band"][0] + 2.6, d["band"][2] + 1.8
    for name in ("mark", "commodore"):
        view.ink(name, tone(0.96, C["white"]), lambda x, down: (bx + (x - 2.1) * 1.36, by + (8.7 - down) * 1.5))
    k = d["keys"]
    for n, name in enumerate(k["names"]):
        middle = k["x"] + k["pitch"] * (n + 0.5)
        view.words(name, 2.7, middle, 30.4, C["band"], font="arial.ttf")
        if name == "RECORD":
            view.disc(middle, 26.4, 1.1, C["band"])
        elif name == "STOP":
            view.fill(middle - 1.1, middle + 1.1, 25.4, 27.4, C["band"])
        elif name == "EJECT":
            view.poly([(middle - 1.8, 25.4), (middle + 1.8, 25.4), (middle, 27.6)], C["band"])
        else:
            for side in ((0.0,) if name == "PLAY" else (-2.6, 2.6)):
                way = -1 if name == "REWIND" else 1
                view.poly([(middle + side - way * 2.2, 25.2), (middle + side - way * 2.2, 27.6), (middle + side + way * 2.2, 26.4)], C["band"])
    for place in (d["counter"], d["save"]):
        view.fill(*place, tone(0.86, case))
        a, b, c, e = place
        view.fill(a, b, e - 0.6, e, tone(0.6, case))
    a, b, c, e = d["digits"]
    view.fill(a, b, c, e, C["dark"])
    for n in range(3):
        view.words("0", 5.0, a + (b - a) * (n + 0.5) / 3, (c + e) / 2, C["white"], font="arial.ttf")
    view.words("COUNTER", 3.0, 158.0, 60.4, tone(1.5, case), font="arial.ttf")
    view.words("SAVE", 3.4, 163.0, 46.6, tone(1.5, case), font="arial.ttf")
    x, y, r = d["light"]
    view.disc(x, y, r + 0.9, tone(1.3, case))
    view.disc(x, y, r, C["unlit"])                              # lit only while it records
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
    view.words("ODYSSEY", 7.4, w / 2, 26.4, (60, 40, 120), font="ariblk.ttf")
    view.fill(24.0, w - 24.0, 32.0, 44.0, (46, 46, 52), r=3.0)
    for x in (w / 2 - 21.25, w / 2 + 21.25):
        view.disc(x, 38.0, 5.2, (236, 232, 220))
        view.disc(x, 38.0, 3.2, C["dark"])
    view.poly([(22.0, h - 0.4), (w - 22.0, h - 0.4), (w - 25.0, h - 11.4), (25.0, h - 11.4)], tone(1.5, C["cassette"]))
    return view


# ---- The monitor -----------------------------------------------------------------------------------------------------

def monitor(region, low, high):
    """Its front between two heights: the dark panel in its frame, the opening's steps, the badge, the light and the knobs' words."""
    m = L.MONITOR
    half, panel = m["half"], C["panel"]
    view = View(region, -half, half, low, high, C["framefront"])
    x0, x1, z0, z1 = m["panel"]
    view.fill(x0 - 1.6, x1 + 1.6, z0 - 1.6, z1 + 1.6, tone(0.4, panel), r=3.0)
    view.fill(x0, x1, z0, z1, panel, r=2.4)
    x0, x1, z0, z1 = m["opening"]
    view.fill(x0, x1, z0, z1, tone(1.18, panel), r=3.0)
    view.fill(x0 + 3.0, x1 - 3.0, z0 + 3.0, z1 - 3.0, C["opening"], r=3.0)
    x0, x1, z0, z1 = m["badge"]
    view.fill(x0 - 1.2, x1 + 1.2, z0 - 1.2, z1 + 1.2, tone(1.5, panel))
    view.fill(x0, x1, z0, z1, tone(0.8, panel))
    grow = 1.26                                                 # its name over its stripes, both the badge's drawn larger
    for name in ("mark", "commodore"):
        view.ink(name, C["white"], lambda x, down: (x0 + 4.0 + (x - 2.1) * grow, z1 - 1.0 - (down - 1.9) * grow))
    s = L.STRIPES
    view.stripes(lambda x, down: (x0 + 5.0 + (x - s["x"]) * 1.16, z0 + 2.4 + (s["y"][1] - down) * 1.05))
    pale = (206, 206, 204)
    view.words("Power", 6.4, m["light"][0], 47.2, pale)
    for (x, _), word in zip(m["knobs"], ("Volume", "Brightness")):
        view.words(word, 6.4, x, 51.6, pale)
    x, z = m["light"]
    view.fill(x - 3.4, x + 3.4, z - 2.0, z + 2.0, C["dark"])
    view.fill(x - 2.6, x + 2.6, z - 1.3, z + 1.3, C["lit"])
    return view


# ---- Main ------------------------------------------------------------------------------------------------------------

def print_atlas(out):
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), function_keys(), end("right", True), end("left", False), back(), deck(), cassette(), monitor("monitor", 0.0, L.MONITOR["height"]),
                 monitor("strip", *L.MONITOR_STRIP)):
        view.place(atlas)
    fronts(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 22, y - 21, x + 22, y + 21], fill=C[name])
    path = os.path.join(out, "plus4_print.png")
    atlas.save(path, optimize=True)
    print(path)


def main(out):
    os.makedirs(out, exist_ok=True)
    print_atlas(out)
    path = os.path.join(out, "plus4_screen.png")
    still().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
