"""The TRS-80 card's printing, for the console theme's model (trs80.py). trs80_layout.py has the measurements and where each part is in
the atlas.

Writes two images into a folder:
- trs80_print.png: the computer's deck (its silver slope, the black rim and the panel the keys stand in, the badge, each key's top with
  its legends), its shelf and back (the ventilation slots, the sockets, the expansion port's door) and its ends; the display's front
  (the badge, the grille, the controls' letters); the recorder from above; the cassette (a made-up game's, Odyssey); swatches. The
  legends and the badges are the real ones (trs80_lettering.svg, traced from public domain and CC0 photographs); the recorder's words
  are Arial, its maker's name left out.
- trs80_screen.png: the glass with the start-up screen, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow, numpy):

    python tools/console-models/trs80_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_print as c64_print  # noqa: E402
import trs80_layout as L  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from trs80_screens import still  # noqa: E402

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


# ---- The computer ----------------------------------------------------------------------------------------------------

def key_top(view, key):
    """A key's top, with its legends: where the model's planar UVs find them."""
    x0, x1, _, _, front, back = L.cell(key)
    cream, middle = key.name in L.CREAM, (x0 + x1) / 2
    view.fill(x0 + 0.6, x1 - 0.6, front - 1.6, back + 1.6, C["cream" if cream else "key"])
    if key.name != "space":
        view.ink(key.name, C["creamink" if cream else "ink"], lambda x, down: (middle + x, back - down))


def deck():
    """The computer's slope, in its own frame."""
    case = C["case"]
    view = View("deck", -L.CHEEK, L.CHEEK, -2.0, 176.0, case)
    # The round front edge catches the light, as in every photograph of it, and the slope darkens a little towards its back.
    for k in range(178):
        s = -2.0 + k
        turn = min(1.0, max(0.0, (14.0 - s) / 3.5))             # into the front's own tone, round the edge
        colour = tuple(a + (b * 1.04 - a) * turn for a, b in zip(case, C["front"]))
        view.fill(-L.CHEEK, L.CHEEK, s, s + 1.1, tone(1.03 - 0.10 * s / 176.0 + 0.11 * math.exp(-((s - 17.5) / 6.0) ** 2), colour))
    x0, x1, s0, s1 = L.RIM
    view.fill(x0, x1, s0, s1, C["rim"], r=L.RIM_R)
    view.fill(*L.PANEL, C["panel"], r=L.PANEL_R)
    for well in L.WELLS:
        view.poly(well, C["well"])
    x, s, r = L.LED
    view.disc(x, s, r, tone(1.35, C["panel"]))
    view.disc(x, s, r - 0.9, C["led"])
    badge(view)
    for key in L.KEYS:
        key_top(view, key)
    return view


def badge(view):
    """The keyboard's badge: Radio Shack and MICROCOMPUTER SYSTEM on black, TRS-80 between them on the metal."""
    x0, x1, s0, s1 = L.BADGE
    view.fill(x0, x1, s0, s1, C["badge"])
    for a, w in L.BADGE_BOXES:
        view.fill(x0 + a, x0 + a + w, s0 + 1.7, s1 - 1.7, C["badgeblack"], r=1.2)
    a, w = L.BADGE_BOXES[0]
    k = 0.75                                     # the display's badge's words, at this one's size
    view.ink("radio_shack", C["ink"], lambda x, down: (x0 + a + w / 2 + k * (x - 29.6), (s0 + s1) / 2 - k * (down - 15.8)))
    for name, colour in (("small_trs80", "badgeblack"), ("small_words", "ink")):
        view.ink(name, C[colour], lambda x, down: (x0 + x, s1 - down))


def slots(view, y0, y1):
    k = L.SLOTS
    for n in range(k["count"]):
        x = k["x0"] + k["pitch"] * n
        view.fill(x - k["w"] / 2, x + k["w"] / 2, y0, y1, C["slot"])


def shelf():
    """The step's foot and the shelf behind it, from above: the slots and the expansion port's door."""
    view = View("shelf", -L.CHEEK, L.CHEEK, 176.0, 206.0, C["case"])
    slots(view, L.SLOTS["y0"], 207.0)
    line = tone(0.72, C["case"])
    for x in L.DOOR:
        view.fill(x - 0.5, x + 0.5, 178.0, 207.0, line)
    view.fill(*L.DOOR, 178.0, 179.0, line)
    return view


def back():
    """The computer's back, seen from behind."""
    view = View("back", -L.CHEEK, L.CHEEK, L.FOOT, 54.0, C["side"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    view.fill(-L.CHEEK, L.CHEEK, L.SEAM - 0.5, L.SEAM + 0.5, C["seam"])
    slots(view, L.SLOTS["z0"], 55.0)
    line = tone(0.72, C["side"])
    for x in L.DOOR:
        view.fill(x - 0.5, x + 0.5, L.SEAM, 55.0, line)
    k = L.SOCKETS
    view.fill(*k["x"], *k["z"], C["dark"])
    view.fill(k["x"][0] + 0.6, k["x"][1] - 0.6, k["z"][0] + 0.6, k["z"][1] - 0.6, C["rim"])
    for x in k["din"]:
        view.disc(x, k["din_z"], k["r"], tone(1.5, C["rim"]))
        view.disc(x, k["din_z"], k["r"] - 0.8, C["dark"])
        for a in range(0, 181, 45):
            view.disc(x + 4.2 * math.cos(math.radians(a)), k["din_z"] + 4.2 * math.sin(math.radians(a)), 0.7, C["metal"])
    view.disc(k["button"], k["din_z"] + 4.0, 4.2, tone(1.4, C["rim"]))
    return view


def front():
    """The computer's front, darker towards its foot: the line between its halves."""
    view = View("front", -L.CHEEK, L.CHEEK, L.FOOT, 54.0, C["front"])
    for z in range(7, 54):
        view.fill(-L.CHEEK, L.CHEEK, z, z + 1.1, tone(0.88 + 0.0042 * (z - 7) - (0.03 if z < L.SEAM else 0.0), C["front"]))
    view.fill(-L.CHEEK, L.CHEEK, L.SEAM - 0.6, L.SEAM + 0.6, C["seam"])
    return view


def end():
    """One of its end panels, its front at the left: the line between its halves."""
    view = View("end", 0.0, L.DEPTH, L.FOOT, L.FOOT + 46.2, C["cheek"])
    view.fill(0.0, L.DEPTH, L.FOOT, L.SEAM, tone(0.93, C["cheek"]))
    view.fill(0.0, L.DEPTH, L.SEAM - 0.5, L.SEAM + 0.5, C["seam"])
    return view


# ---- The display -----------------------------------------------------------------------------------------------------

def display():
    """The display's front: x from its middle, z up from its case's foot."""
    k = L.DISPLAY
    view = View("display", -k["half"], k["half"], 0.0, 311.7, C["dispfront"])
    for z in range(0, 40, 2):                    # the band under the screen, lighter at its round foot
        view.fill(-k["half"], k["half"], z, z + 2.2, tone(1.06 - 0.0022 * z, C["dispfront"]))
    x0, x1, z0, z1 = k["opening"]
    view.fill(x0, x1, z0, z1 + 20.0, C["blackfront"], r=k["opening_r"])
    view.fill(*k["mask"], C["mask"], r=k["mask_r"])
    first, pitch, count, w, foot, head = k["grille"]
    for n in range(count):
        view.fill(first + pitch * n - w / 2, first + pitch * n + w / 2, foot, head, C["slot"], r=1.2)
    view.fill(*k["panel"], tone(1.18, C["blackfront"]), r=k["panel_r"])
    a, b, c, e = k["badge"]
    view.fill(a, b, c, e, C["plate"])
    for low, high in ((e - 28.6, e - 3.4), (c + 3.2, e - 42.0)):
        view.fill(a + 3.3, b - 2.9, low, high, tone(0.9, C["blackfront"]), r=2.4)
    for name, colour in (("radio_shack", "ink"), ("trs80", "badgeblack"), ("video_display", "ink")):
        view.ink(name, C[colour], lambda x, down: (a + x, e - down))
    view.words("Power", 4.2, *k["word"], C["ink"], font="arial.ttf")
    x, z, r, _ = k["power"]
    view.disc(x, z, r + 2.2, C["dark"])
    for x, letter in k["knobs"] + (k["socket"],):
        view.words(letter, 4.4, x, k["letter_z"], tone(0.62, C["dispfront"]), font="arial.ttf")
    view.disc(k["socket"][0], k["knob_z"], 6.6, C["dark"])
    view.disc(k["socket"][0], k["knob_z"], 5.2, C["black"])
    return view


# ---- The recorder ----------------------------------------------------------------------------------------------------

def recorder():
    """The recorder from above: x from its middle, y back from its front."""
    r = L.RECORDER
    view = View("recorder", -r["half"], r["half"], 0.0, r["depth"], C["rectop"])
    a, b, c, e = r["speaker"]
    across, along, hole = r["holes"]
    for i in range(across):
        for j in range(along):
            view.disc(a + (b - a) * (i + 0.5) / across, c + (e - c) * (j + 0.5) / along, hole, C["grille"])
    a, b, c, e = r["counter"]
    view.fill(a - 1.0, b + 1.0, c - 1.0, e + 1.0, C["grille"])
    view.fill(a + 5.0, b - 6.0, c + 2.4, e - 2.4, C["steel"])
    view.words("000", 4.0, (a + b) / 2 - 0.5, (c + e) / 2, C["dark"])
    view.fill(*r["panel"], C["window"])
    a, b, c, e = r["mic"]
    view.fill(a, b, c, e, C["steel"], r=0.8)
    for i in range(6):
        for j in range(6):
            x, y = a + (b - a) * (i + 0.8) / 6.6, c + (e - c) * (j + 0.8) / 6.6
            view.fill(x - 0.7, x + 0.7, y - 0.7, y + 0.7, C["dark"])
    view.words("CTR-80", 4.6, 6.0, 48.0, C["ink"], font="arial.ttf")
    view.disc(*r["light"], 1.7, C["led"])                       # its battery and record light: lit only while it records
    view.fill(*r["strip"], C["steel"])
    k = r["keys"]
    for n, name in enumerate(k["names"]):
        view.words(name, 2.7, k["x0"] + k["pitch"] * (n + 0.5), 31.5, C["dark"], font="arial.ttf")
    view.fill(*r["lid"], C["window"])
    a, b, c, e = r["lid"]
    view.fill(a + 0.6, b - 0.6, c + 0.6, r["window"][2] - 0.2, C["steel"])
    view.fill(a + 0.6, b - 0.6, r["window"][3] + 0.2, e - 0.6, C["steel"])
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


# ---- Main ------------------------------------------------------------------------------------------------------------

def print_atlas(out):
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (deck(), shelf(), back(), front(), end(), display(), recorder(), cassette()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 22, y - 21, x + 22, y + 21], fill=C[name])
    path = os.path.join(out, "trs80_print.png")
    atlas.save(path, optimize=True)
    print(path)


def main(out):
    os.makedirs(out, exist_ok=True)
    print_atlas(out)
    path = os.path.join(out, "trs80_screen.png")
    still().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
