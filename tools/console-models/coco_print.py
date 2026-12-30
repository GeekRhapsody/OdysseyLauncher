"""The TRS-80 Color Computer card's printing, for the console theme's model (coco.py). coco_layout.py has the measurements and where each
part is in the atlas.

Writes two images into a folder:
- coco_print.png: the computer seen from above (its silver-grey case, the vents over its edges, the black panel, the badge, the RAM plate,
  each key's top with its legend), its two ends, its front and its back with the sockets; the television's front; the Program Pak's label
  and its spine (a made-up game's, laid out as Radio Shack's are); the joystick's top; swatches. "Radio Shack" and "TRS-80" are the real
  ones (trs80_lettering.svg, traced from public domain and CC0 photographs), the legends and the badge's other words strokes drawn after
  the photographs.
- coco_screen.png: the glass with the start-up screen, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow, numpy, scipy):

    python tools/console-models/coco_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coco_layout as L  # noqa: E402
import commodore_64_print as c64_print  # noqa: E402
from coco_screens import BEE, screen  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from trs80_layout import outlines  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}


def eased(points, reach=1.1):
    """A stroke's points with its corners rounded; one that ends where it starts is closed."""
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        ab, bc = math.dist(a, b), math.dist(b, c)
        s, t = min(reach, ab / 2) / ab, min(reach, bc / 2) / bc
        p, q = [b[i] + (a[i] - b[i]) * s for i in (0, 1)], [b[i] + (c[i] - b[i]) * t for i in (0, 1)]
        for k in range(5):
            u = k / 4
            out.append(tuple((1 - u) ** 2 * p[i] + 2 * u * (1 - u) * b[i] + u * u * q[i] for i in (0, 1)))
    return out + [points[-1]]


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions and with its lettering."""

    def __init__(self, region, x0, x1, y0, y1, ground, up=True):
        super().__init__(L.REGIONS[region], x0, x1, y0, y1, ground, up)

    def letter(self, ch, x, y, w, h, thick, colour):
        """A letter's strokes in a box w x h about (x, y)."""
        for stroke in L.LETTERS[ch]:
            points = stroke if ch in L.SHARP else eased(stroke)
            at = [self.at(x + (a / 6 - 0.5) * w, y + (b / 4 - 0.5) * h) for a, b in points]
            self.line(at, colour, thick)
            for p in at:
                self.circle(*p, thick / 2, colour)

    def lettering(self, words, x, y, pitch, w, h, thick, colour):
        """Words in those letters, about (x, y)."""
        for k, ch in enumerate(words):
            if ch != " ":
                self.letter(ch, x + pitch * (k - (len(words) - 1) / 2), y, w, h, thick, colour)

    def traced(self, name, colour, x, y, w, h):
        """One of the TRS-80's traced words, fitted into w x h about (x, y)."""
        loops = outlines(name)
        xs, ys = [p[0] for loop in loops for p in loop], [p[1] for loop in loops for p in loop]
        kx, ky = w / (max(xs) - min(xs)), h / (max(ys) - min(ys))
        mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        loops = [[self.p(*self.at(x + (a - mx) * kx, y - (b - my) * ky)) for a, b in loop] for loop in loops]
        self.img.paste(colour + (255,), (0, 0), loops_mask(self.img.size, lambda a, b: (a, b), loops))


# ---- The computer ----------------------------------------------------------------------------------------------------

def badge(view):
    """The chrome badge across the slope: its two black fields, TRS-80 between them over the three colours."""
    a, b, c, d = L.BADGE
    view.fill(a - 0.8, b + 0.8, c - 0.8, d + 0.8, tone(0.6, C["case"]))
    view.fill(a, b, c, d, C["chrome"])
    y0, y1 = L.BADGE_Y
    middle = (y0 + y1) / 2
    for x0, x1 in L.BADGE_BOXES:
        view.fill(x0, x1, y0, y1, C["black"], r=0.8)
    (x0, x1), (x2, x3) = L.BADGE_BOXES
    view.traced("radio_shack", C["white"], (x0 + x1) / 2, middle, 42.0, 7.4)
    view.traced("trs80", C["ink"], L.CHIPS[1][0], y1 - 1.7, 21.0, 3.4)
    for x, colour in L.CHIPS:
        view.fill(x - 4.0, x + 4.0, y0 + 0.1, y0 + 4.2, C["chip" + colour], r=0.5)
    view.lettering("COLOR", (x2 + x3) / 2, middle + 2.3, 3.4, 2.5, 2.4, 0.65, C["white"])
    view.lettering("COMPUTER", (x2 + x3) / 2, middle - 2.3, 3.4, 2.5, 2.4, 0.65, C["white"])


def plate(view):
    """The RAM plate: a chrome rim round a light face, 16K over RAM."""
    a, b, c, d = L.PLATE
    x, y = (a + b) / 2, (c + d) / 2
    view.fill(a - 0.6, b + 0.6, c - 0.6, d + 0.6, tone(0.7, C["case"]))
    view.fill(a, b, c, d, C["chrome"])
    view.fill(a + 2.4, b - 2.4, c + 2.4, d - 2.4, C["ink"], r=0.8)
    view.fill(a + 3.1, b - 3.1, c + 3.1, d - 3.1, (232, 232, 226), r=0.6)
    view.lettering("16K", x, y + 2.6, 3.5, 2.6, 2.6, 0.7, C["ink"])
    view.lettering("RAM", x, y - 3.2, 3.0, 2.2, 1.9, 0.5, C["ink"])


def key_top(view, key):
    """A key's top, with its legend: where the model's planar UVs find them."""
    ink = C["white"] if key.colour == "red" else C["ink"]
    view.fill(key.x - key.half - 0.4, key.x + key.half + 0.4, key.y - key.deep - 0.4, key.y + key.deep + 0.4, C[key.colour])
    if key.name in ("enter", "shift"):
        view.lettering(key.name.upper(), key.x, key.y, 3.0, 2.2, 2.6, 0.55, ink)
    elif key.name in ("clear", "break"):
        view.lettering(key.name.upper(), key.x, key.y, 2.1, 1.5, 3.0, 0.5, ink)
    elif key.name in L.LEGENDS:
        for ch, up in zip(L.LEGENDS[key.name], (2.7, -2.5)):
            view.letter(ch, key.x, key.y + up, 3.5, 2.8, 0.7, ink)
    elif key.name != "space":
        ch = L.SIGNS.get(key.name, key.name.upper())
        small = key.name in L.SIGNS
        view.letter(ch, key.x, key.y, 3.9 if small else 5.0, 3.6 if small else 3.8, 0.8, ink)


def top():
    """The computer from above."""
    view = View("top", -L.HALF, L.HALF, 0.0, L.DEPTH, C["case"])
    edge = L.SWEEP[-1][0]
    for (y0, a), (y1, b) in list(zip(L.SWEEP, L.SWEEP[1:])) + [((edge, L.RAISED[0]), (L.DEPTH, L.RAISED[1]))]:
        for k in range(8):
            view.fill(-L.HALF, L.HALF, y0 + (y1 - y0) * k / 8, y1, tone(a + (b - a) * (k + 0.5) / 8, C["case"]))
    v = L.VENTS
    for k in range(v["count"]):                                 # over its edges, their inner ends round
        y = v["y"][0] + (v["y"][1] - v["y"][0]) * k / (v["count"] - 1)
        for side in (-1, 1):
            view.fill(side * v["x"], side * (L.HALF + 9.0), y - v["wide"] / 2, y + v["wide"] / 2, C["vent"], r=v["wide"] / 2)
    x0, x1, y0, y1 = L.PANEL
    view.fill(x0 - 0.7, x1 + 0.7, y0 - 0.7, y1 + 0.7, tone(0.5, C["case"]), r=L.PANEL_R)
    view.fill(x0, x1, y0, y1, C["panelwall"], r=L.PANEL_R)
    view.fill(x0 + 2.8, x1 - 2.8, y0 + 2.8, y1 - 2.8, C["panel"], r=L.PANEL_R - 2.8)
    x0, x1, y0, y1 = L.INNER
    view.fill(x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, tone(0.6, C["panel"]), r=L.INNER_R)
    view.fill(x0 + 1.0, x1 - 1.0, y0 + 1.0, y1 - 1.0, C["inner"], r=L.INNER_R)
    badge(view)
    plate(view)
    for key in L.keyboard():
        key_top(view, key)
    return view


def end(name):
    """An end of the case: the edges moulded along it, the line between its halves, the vents' feet."""
    view = View(name, 0.0, L.DEPTH, 0.0, 84.0, C["side"])
    if name == "left":
        view.at = lambda y, z, at=view.at: at(L.DEPTH - y, z)
    side = C["side"]
    for line in (L.SIDE_LINE, L.LOW_LINE):                      # light along the edge, its shade under it
        view.line([view.at(y, z + 0.9) for y, z in line], tone(1.16, side), 1.6)
        view.line([view.at(y, z - 0.9) for y, z in line], tone(0.8, side), 1.6)
    view.fill(0.0, L.DEPTH, L.SEAM - 0.8, L.SEAM + 0.8, tone(0.5, side))
    v = L.VENTS
    for k in range(v["count"]):
        y = v["y"][0] + (v["y"][1] - v["y"][0]) * k / (v["count"] - 1)
        view.fill(y - v["wide"] / 2, y + v["wide"] / 2, v["foot"], 90.0, C["vent"], r=v["wide"] / 2)
    if name == "right":
        (y0, y1), (z0, z1) = L.SLOT["y"], L.SLOT["z"]
        view.fill(y0 - 0.8, y1 + 0.8, z0 - 0.8, z1 + 0.8, C["dark"], r=2.0)
    return view


def front():
    view = View("front", -L.HALF, L.HALF, 0.0, L.FRONT_TALL, C["front"])
    view.fill(-L.HALF, L.HALF, L.SEAM - 0.9, L.SEAM + 0.9, tone(0.55, C["front"]))
    return view


def back():
    """The back, seen from behind: its words over the reset button, the television's socket, the channel switch, the four round sockets
    and the power button."""
    s, z = L.SOCKETS, L.SOCKETS["z"]
    view = View("back", -L.HALF, L.HALF, 0.0, 84.0, C["side"])
    view.at = lambda x, h, at=view.at: at(-x, h)
    view.fill(-L.HALF, L.HALF, L.SEAM - 0.8, L.SEAM + 0.8, tone(0.5, C["side"]))
    for x in (s["reset"], s["power"]):
        view.fill(x - 5.4, x + 5.4, L.SEAM, z + 3.0, C["dark"], r=3.0)
        view.disc(x, z - 1.0, 4.4, (44, 44, 46))
    view.fill(s["phono"] - 6.6, s["phono"] + 6.6, L.SEAM, z + 6.0, C["dark"], r=3.0)
    view.disc(s["phono"], z, 5.0, C["metal"])
    view.disc(s["phono"], z, 2.8, C["dark"])
    view.fill(s["switch"] - 5.4, s["switch"] + 5.4, L.SEAM + 1.0, L.SEAM + 7.0, C["dark"])
    for x in s["din"]:
        view.fill(x - 7.6, x + 7.6, L.SEAM, z + 7.6, C["dark"], r=6.6)
        view.disc(x, z, 6.2, (52, 52, 54))
        for pin in range(5):
            a = math.radians(-20 + 55 * pin)
            view.disc(x + 3.6 * math.cos(a), z + 3.6 * math.sin(a), 0.7, C["gold"])
    for x, words, h in L.WORDS:
        view.words(words, 4.0, x, h, C["ink"])
    return view


# ---- What stands round it --------------------------------------------------------------------------------------------

def tv():
    """The television's front, but for its panel: black lines round its silver face, round the screen and beside it, and the
    loudspeaker's slots."""
    t, face, black = L.TV, C["tvface"], C["tvcap"]
    half = t["half"]
    view = View("tv", -half, half, 0.0, t["high"], C["tvside"])
    view.fill(-half, half, t["foot"], t["face"], face)
    i = t["line"]
    view.fill(-half + i, half - i, t["foot"] + i, t["face"] - i, black, r=3.0)
    i += 3.0
    view.fill(-half + i, half - i, t["foot"] + i, t["face"] - i, face, r=2.0)
    x0, x1, z0, z1 = t["surround"]
    view.fill(x0 - 4.0, x1 + 4.0, z0 - 4.0, z1 + 4.0, black, r=13.0)
    view.fill(x0, x1, z0, z1, C["slope"], r=9.0)                  # cut away; were it black too, the line would break into dots in the grid
    view.fill(t["split"] - 1.6, t["split"] + 1.6, t["foot"] + 4.5, t["face"] - 4.5, black)
    a, b, low, high = t["grille"]
    for k in range(13):
        z = low + (high - low) * k / 12
        view.fill(a, b, z - 2.0, z + 2.0, tone(0.42, face))
    return view


def tv_panel():
    """The panel on the television's front: its display, badge and keypad, drawn finer than the rest of the front."""
    face = C["tvface"]
    a, b, low, high = L.TV["panel"]
    view = View("tvpanel", *L.TV_PANEL, face)
    view.fill(a - 1.6, b + 1.6, low - 1.6, high + 1.6, tone(1.1, face), r=4.0)
    view.fill(a, b, low, high, C["tvpanel"], r=3.0)
    middle = (a + b) / 2
    view.fill(a + 5.0, a + 38.0, high - 35.0, high - 8.0, C["black"], r=1.0)
    view.disc(b - 15.0, high - 21.0, 7.0, C["metal"])
    view.disc(b - 15.0, high - 21.0, 4.0, tone(0.6, C["metal"]))
    view.fill(a + 3.0, b - 3.0, high - 73.0, high - 39.0, C["chrome"], r=1.0)
    for z in (high - 45.0, high - 67.0):
        view.fill(a + 5.0, b - 5.0, z - 4.4, z + 4.4, C["black"], r=1.0)
    view.traced("radio_shack", C["white"], middle, high - 45.0, 44.0, 6.6)
    view.traced("trs80", C["ink"], middle, high - 53.0, 22.0, 3.6)
    for k, colour in enumerate(("red", "green", "blue")):
        view.fill(middle - 17.0 + 12.0 * k, middle - 7.0 + 12.0 * k, high - 60.6, high - 57.2, C["chip" + colour])
    view.lettering("COLOR VIDEO", middle, high - 67.0, 5.6, 4.0, 4.0, 1.0, C["white"])
    for k in range(10):
        x, z = middle + (0.0 if k == 9 else (k % 3 - 1) * 18.5), high - 91.0 - 20.0 * (k // 3)
        view.fill(x - 6.4, x + 6.4, z - 6.4, z + 6.4, tone(0.55, C["tvpanel"]), r=2.0)
        view.fill(x - 5.2, x + 5.2, z - 4.8, z + 5.6, tone(1.5, C["tvpanel"]), r=1.6)
        view.letter(str((k + 1) % 10) if k < 9 else "O", x, z + 0.4, 4.2, 5.2, 1.0, C["white"])
    return view


def pak():
    """The Pak's label: black, its corner cut across in magenta, the game's name and its bee in a yellow burst; its top towards the end
    that goes in."""
    long, wide, _ = L.PAK["size"]
    view = View("pak", -wide / 2, wide / 2, -long, 0.0, C["paktop"])
    magenta, yellow = (206, 28, 118), (240, 206, 50)
    x0, x1, y0, y1 = -46.0, 46.0, -long - 2.0, -17.0
    view.fill(x0, x1, y0, y1, magenta, r=4.0)
    view.poly([(x0 - 1.0, y0 - 1.0), (x0 - 1.0, y1 - 14.0), (x0 + 58.0, y0 - 1.0)], C["paktop"])
    cx, cy = 8.0, -50.0
    burst = [(cx + r * 1.35 * math.cos(math.radians(15 * k)), cy + r * math.sin(math.radians(15 * k)))
             for k, r in enumerate([19.0, 14.0] * 12)]
    view.poly(burst, yellow)
    for j, row in enumerate(BEE[0]):
        for i, dot in enumerate(row):
            if dot != ".":
                x, y = cx - 12.0 + 3.0 * i, cy + 9.0 - 3.0 * j
                view.fill(x, x + 3.05, y - 3.05, y, C["white"] if dot == "w" else (226, 110, 30))
    view.lettering("HIVE HUSTLE", 2.0, -26.0, 7.0, 5.2, 6.4, 1.7, yellow)
    view.line([view.at(-wide / 2, -long + L.PAK["grip"]), view.at(x0, -long + L.PAK["grip"])], tone(0.6, C["paktop"]), 0.8)
    view.line([view.at(wide / 2, -long + L.PAK["grip"]), view.at(x1, -long + L.PAK["grip"])], tone(0.6, C["paktop"]), 0.8)
    return view


def spine():
    """The Pak's outer end: the label's fold, with Radio Shack's name and the game's."""
    _, wide, thick = L.PAK["size"]
    view = View("spine", -wide / 2, wide / 2, -thick / 2, thick / 2, C["pak"])
    view.fill(-46.0, 46.0, -6.0, thick / 2, C["paktop"])
    view.fill(-8.0, 46.0, -6.0, thick / 2, (206, 28, 118))
    view.traced("radio_shack", C["white"], -27.0, 1.6, 30.0, 5.0)
    view.lettering("HIVE HUSTLE", 19.0, 1.6, 4.3, 3.2, 4.0, 1.0, (240, 206, 50))
    return view


def joy():
    """The joystick's top: the rings its stick stands in."""
    j = L.JOY
    view = View("joy", -j["half"], j["half"], -j["deep"], j["deep"], C["joy"])
    for k in range(5):
        r = j["dish"] - 2.2 * k
        view.disc(0.0, 0.0, r, C["joyline"])
        view.disc(0.0, 0.0, r - 1.0, tone(1.2, C["joy"]))
    return view


# ---- Main ------------------------------------------------------------------------------------------------------------

def print_atlas(out):
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), end("right"), end("left"), front(), back(), tv(), tv_panel(), pak(), spine(), joy()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 24, y - 24, x + 24, y + 24], fill=C[name])
    path = os.path.join(out, "coco_print.png")
    atlas.save(path, optimize=True)
    print(path)


def main(out):
    os.makedirs(out, exist_ok=True)
    print_atlas(out)
    path = os.path.join(out, "coco_screen.png")
    screen(0).save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
