"""The PC-88 card's printing, for the console theme's PC-88 model (pc88.py). pc88_layout.py has the measurements.

Two images:

- pc88_print.png: the unit's front (its badge, the grey band's lettering and louvres, the drives, POWER, the foot), its lid, sides and back, the
  keyboard from above with its legends, the display (drawn by pc98_print.py: it's that card's), a disk (a made-up game,
  tools/made-up-games) and swatches for the plain colours. The louvres, vents and joints are printed: cut, lines so thin break into dots
  in the grid.
- pc88_screen.png: the glass: the made-up game being played, the still of the model's `video` material and the first frame of its
  video (pc88_screens.py draws it).

NEC and the glyphs of PC-880 are the PC-98 card's (pc98_lettering.svg, from public domain drawings: the PC-8800 series' logo, public domain
too, has the same ones); the badge's 1, its mkII and its SR are drawn here where the photographs have them. The keys' legends are Arial and
Yu Gothic, set where a photograph from above has them. Make the made-up games' library first (tools/made-up-games/README.md), then run it
with the system Python (Pillow, numpy, scipy):

    python tools/console-models/pc88_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc88_layout as L  # noqa: E402
import pc88_screens as S  # noqa: E402
import pc98_print as P  # noqa: E402
import screens_print  # noqa: E402
from pc98_print import tone  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}


class View(P.View):
    """pc98_print.View on this card's atlas."""

    def __init__(self, name, box, ground):
        self.a0, a1, b0, self.b1 = box
        self.ground = C[ground]
        Region.__init__(self, L.REGIONS[name], a1 - self.a0, self.b1 - b0, self.ground)

    def stroke(self, points, colour, width):
        """A line with round joints and ends."""
        self.path(points, colour, width)
        for a, b in points:
            self.dot(a, b, width / 2, colour)


# ---- The badge -------------------------------------------------------------------------------------------------------

def badge(view, a, b, ink, k=1.0):
    """NEC | PC-8801mkII SR over PERSONAL COMPUTER, the foot of its line at (a, b); k is its size over the unit's."""
    at = lambda x, z: (a + x * k, b + z * k)  # noqa: E731
    box = lambda x0, x1, z0, z1: (a + x0 * k, a + x1 * k, b + z0 * k, b + z1 * k)  # noqa: E731
    view.glyph("nec", box(-15.4, -1.3, 6.4, 11.3), ink)
    view.fill(*box(-0.25, 0.25, 0.0, 11.7), ink)
    for name, x0, x1 in (("gp", 1.2, 6.2), ("gc", 6.4, 11.0), ("g8", 13.3, 18.6), ("g8", 18.8, 24.1), ("g0", 24.3, 29.9)):
        view.glyph(name, box(x0, x1, 3.7, 11.5), ink)
    view.fill(*box(10.7, 13.1, 7.0, 8.1), ink)
    view.fill(*box(30.2, 31.7, 3.8, 11.4), ink)
    wide = 1.25 * k
    foot, top = 4.4, 8.4
    view.stroke([at(33.8, foot), at(33.8, top - 0.6), at(34.6, top), at(35.6, top), at(36.4, top - 0.7), at(36.4, foot)], ink, wide)                    # m
    view.stroke([at(36.4, top - 0.7), at(37.2, top), at(38.2, top), at(39.0, top - 0.7), at(39.0, foot)], ink, wide)
    view.stroke([at(41.2, foot), at(41.2, top + 0.2)], ink, wide)                                                                                       # K
    view.stroke([at(44.0, top + 0.1), at(41.8, 6.4), at(44.2, foot)], ink, wide)
    for z in (4.2, 11.0):                                                                                                                               # II
        view.fill(*box(44.8, 49.9, z - 0.45, z + 0.45), ink)
    for x in (46.0, 48.6):
        view.fill(*box(x - 0.7, x + 0.7, 4.2, 11.0), ink)
    wide = 1.0 * k
    view.stroke([at(54.0, 9.2), at(53.0, 9.4), at(52.3, 8.8), at(52.3, 7.6), at(52.9, 6.6), at(52.9, 5.2), at(52.1, 4.3), at(51.0, 4.4)], ink, wide)      # S
    view.stroke([at(55.5, 4.2), at(55.5, 9.3), at(56.9, 9.3), at(57.6, 8.4), at(57.5, 7.4), at(56.7, 6.7), at(55.9, 6.7)], ink, wide)                    # R
    view.stroke([at(56.5, 6.6), at(58.0, 4.2)], ink, wide)
    view.words("PERSONAL COMPUTER", 1.75 * k, *at(1.3, 1.3), ink, "l", wide=30.6 * k)


# ---- The unit --------------------------------------------------------------------------------------------------------

def front():
    """The unit from the front: every part of it that faces the viewer, whatever its depth."""
    view = View("front", L.FRONT_BOX, "ivory")
    ink = C["ink"]
    low, high, _ = L.BAND
    view.fill(-210.0, 210.0, 28.0, low, C["bezel"])
    view.fill(-210.0, 210.0, low, high, C["band"])
    view.fill(-210.0, 210.0, high, high + 2.4, tone(0.74, C["band"]))            # the joint under the hood; the one over the bezel
    view.fill(-210.0, 210.0, low - 2.0, low, tone(0.78, C["band"]))
    for x0, name in zip(L.DRIVES["x"], ("DRIVE 2", "DRIVE 1")):
        drive(view, x0)
        view.words(name, 2.5, x0 + 1.2, 58.6, ink, "l", squash=1.05)
    modes(view)
    louvres(view, L.LOUVRES["left"], 210.0)
    louvres(view, -210.0, L.DRIVES["x"][0] - 1.4)
    view.words("POWER", 2.4, 144.6, 58.6, ink, squash=1.1)
    x0, x1, z0, z1 = L.POWER
    view.fill(x0 - 0.8, x1 + 0.8, z0 - 0.8, z1 + 0.6, tone(0.62, C["bezel"]))
    badge(view, -173.3, 33.8, ink)
    skirt(view)
    return view


def louvres(view, x0, x1):
    v = L.LOUVRES
    for k in range(v["count"]):
        z = v["top"] - v["pitch"] * k
        view.fill(x0, x1, z - 0.45, z + 0.45, tone(0.45, C["band"]))
        view.fill(x0, x1, z - 0.95, z - 0.45, tone(1.12, C["band"]))


def modes(view):
    """The three modes' names, each at the end of a groove whose first part is its lamp, dark here."""
    m, ink = L.MODES, C["ink"]
    (x0, x1), last = m["x"], m["count"] - 1
    for k in range(m["count"]):
        z, x = m["top"] - m["pitch"] * k, x0 + (x1 - x0) * k / last
        view.fill(x, 210.0, z - 0.42, z + 0.42, tone(0.5, C["band"]))
        view.fill(x, 210.0, z - 0.9, z - 0.42, tone(1.1, C["band"]))
        if k % 3 == 0:
            view.fill(x, x + m["lamp"], z - 0.7, z + 0.7, C["unlit"])
            before, small, after = m["names"][k // 3].rpartition("88")
            view.words(after, 2.35, x - 1.6, z, ink, "r")
            if small:                                     # N88V2-MODE's 88 is small, at the foot of its N
                view.words(small, 1.6, x - 16.0, z - 0.4, ink, "r")
                view.words(before, 2.35, x - 18.2, z, ink, "r")


def drive(view, x0):
    """What's printed on a drive's front: the dark gap round it, its light's lens in its ring, the arrow beside its lever; and the slot's dark a
    little way over and under it, as alone it's under a pixel in the grid."""
    d, foot, wide, high, plastic = L.DRIVE, L.DRIVES["foot"], L.DRIVES["wide"], L.DRIVES["high"], C["drive"]
    view.fill(x0, x0 + wide, foot, foot + high, plastic)
    view.frame(x0 - 0.7, x0 + wide + 0.7, foot - 0.7, foot + high + 0.5, C["gap"], 1.6)
    a, b, r = d["light"]
    view.dot(x0 + a, foot + b, r + 1.4, tone(0.82, plastic))
    view.dot(x0 + a, foot + b, r, C["lens"])
    view.dot(x0 + a - 0.8, foot + b + 0.9, 0.6, (150, 90, 84))
    a0, a1, b0, b1 = d["slot"]
    for k in range(6):
        view.fill(x0 + a0 - 3.0, x0 + a1 + 3.0, foot + b0 - 2.2 + 0.36 * k, foot + b1 + 1.6 - 0.26 * k, tone(0.86 - 0.09 * k, plastic))
    for a0, a1, low, _ in (d["lever"], d["fingers"]):     # the hollows' floors face up into the light: darker, to look as they do in photographs
        for k in range(8):
            view.fill(x0 + a0, x0 + a1, foot + low - 0.6 + 2.2 * k, foot + b0, tone(1.0 - 0.018 * k, C["ramp"]))
    ink = tone(0.58, plastic)
    curve = [(x0 + 42.6 + 13.4 * math.cos(math.radians(t)), foot + 24.4 + 11.6 * math.sin(math.radians(t))) for t in range(0, -91, -10)]
    view.path(curve, ink, 0.8)
    x, z = curve[0]
    view.shape([(x - 1.5, z - 2.4), (x + 1.3, z - 2.4), (x, z + 1.2)], ink)


def skirt(view):
    """The unit's foot: RESET in its hollow, the flap over the DIP switches shut, the keyboard's socket in its."""
    s, foot, top = L.SKIRT_PARTS, L.UNIT["foot"], 28.8
    ground = C["skirt"]
    view.fill(-210.0, 210.0, foot - 1.0, top, ground)
    x0, x1 = s["flap"]
    view.frame(x0, x1, foot - 2.0, top + 2.0, tone(0.66, ground), 0.8)
    x, z = s["reset"]
    view.fill(x - 14.5, x + 14.5, z - 9.0, z + 9.6, tone(0.84, ground), r=9.0)
    view.fill(x - 9.6, x + 9.6, z - 4.6, z + 5.4, tone(0.5, ground), r=4.6)
    view.fill(x - 8.6, x + 8.6, z - 3.8, z + 4.6, C["power"], r=4.0)
    a0, a1, b0, b1 = s["recess"]
    view.fill(a0, a1, b0, b1, tone(0.86, ground), r=10.9)
    view.dot(*s["socket"], 8.6, C["socket"])


def side(name):
    """A side of the unit: the front's end with its grey band, the lid's vents and screws, its edge over the base. y runs back from the front, left to
    right on its right side; mirrored on its left."""
    view = View(name, L.SIDE_BOX, "steel")
    turned = name == "left"
    at = lambda y: L.SIDE_BOX[1] - y if turned else y  # noqa: E731
    span = lambda y0, y1: (at(y1), at(y0)) if turned else (at(y0), at(y1))  # noqa: E731
    u, ivory = L.UNIT, C["ivory_side"]
    view.fill(*span(-1.0, u["seam"]), -7.0, 121.0, ivory)
    low, high, back = L.BAND
    view.fill(*span(-1.0, back), low, high, C["band_side"])
    v = L.LOUVRES
    for k in range(v["count"]):
        z = v["top"] - v["pitch"] * k
        view.fill(*span(-1.0, back), z - 0.45, z + 0.45, tone(0.5, C["band_side"]))
        if name == "right":
            z = L.MODES["top"] - L.MODES["pitch"] * k
            view.fill(*span(-1.0, back), z - 0.42, z + 0.42, tone(0.55, C["band_side"]))
    view.fill(*span(u["seam"] - 0.7, u["seam"] + 0.5), -7.0, 121.0, view.tone(0.62))
    view.fill(*span(u["seam"], 360.0), u["join"] - 0.5, u["join"] + 0.5, view.tone(0.6))
    first, count = L.VENTS[name]
    for z0, z1 in L.VENTS["rows"]:
        for k in range(count):
            y = first + L.VENTS["pitch"] * k
            view.fill(*span(y - 0.9, y + 0.9), z0, z1, view.tone(0.34), r=0.7)
    y0, y1, z = L.SCREWS
    for y in (y0, y1):
        view.dot(at(y), z, 9.0, view.tone(0.94))
        view.dot(at(y), z, 4.2, C["metal"])
        view.path([(at(y) - 2.0, z), (at(y) + 2.0, z)], tone(0.4, C["metal"]), 0.9)
    if name == "right":
        for pair in L.SIDE_FEET["y"]:
            for (z0, z1), screw in zip(L.SIDE_FEET["z"], (1, 0)):
                side_foot(view, *pair, z0, z1, screw)
    else:
        view.dot(at(61.0), 12.4, 9.0, view.tone(0.3))                   # its other socket for the keyboard, its cover in it
        view.dot(at(60.0), 12.4, 7.6, view.tone(0.9))
        view.fill(*span(57.0, 63.0), 5.6, 19.6, C["power"])
    return view


def side_foot(view, y0, y1, z0, z1, screw):
    """A foot for standing it on its side: its slot, and its screw at the slot's end away from the other foot."""
    ground, y = C["ivory_side"], (y0 + y1) / 2
    view.fill(y0 - 0.5, y1 + 0.5, z0 - 0.5, z1 + 0.5, ground)
    view.fill(y - 8.0, y + 8.0, z0 + (10.0 if screw else 5.0), z1 - (5.0 if screw else 10.0), tone(0.88, ground), r=7.9)
    view.fill(y - 1.9, y + 1.9, z0 + 15.0, z1 - 15.0, tone(0.62, ground), r=1.8)
    view.dot(y, z1 - 9.6 if screw else z0 + 9.6, 6.0, C["metal"])
    view.path([(y - 5.0, (z1 - 8.8 if screw else z0 + 8.8)), (y + 5.0, (z1 - 10.4 if screw else z0 + 10.4))], tone(0.5, C["metal"]), 1.2)


def lid():
    """The lid from above: the ribs pressed into it, the loudspeaker's slanted slots."""
    view = View("lid", L.LID_BOX, "steel_top")
    y0, y1 = L.RIBS["y"]
    for x in L.RIBS["x"]:
        view.fill(x - 1.4, x + 0.2, y0, y1, view.tone(0.9), r=0.7)
        view.fill(x + 0.2, x + 1.6, y0, y1, view.tone(1.05), r=0.6)
    g = L.GRILLE
    x0, x1 = g["x"]
    for k in range(g["count"]):
        y = g["y"] + g["pitch"] * k
        view.stroke([(x0, y), (x1, y + g["rise"])], (30, 30, 30), 2.0)
    return view


def back():
    """The unit from behind: a from its right side, as it's seen."""
    view = View("back", L.BACK_BOX, "back")
    dark, metal, steel = (26, 26, 28), C["metal"], C["steel"]
    a = lambda px: -203.5 + (px - 10.0) / 468.0 * 407.0  # noqa: E731  (the photograph's pixels)
    z = lambda py: 120.7 - (py - 4.0) / 146.0 * 127.0  # noqa: E731
    box = lambda x0, y0, x1, y1, colour, r=0.0: view.fill(a(x0), a(x1), z(y1), z(y0), colour, r)  # noqa: E731
    view.frame(-203.5, 203.5, -6.3, 120.7, steel, 3.0)
    view.dot(a(58), z(50), 9.6, dark)
    box(78, 41, 172, 88, dark, 1.0)
    box(134, 46, 162, 82, (52, 52, 54), 1.0)
    for k in range(3):
        box(196, 18 + 31.4 * k, 472, 42 + 31.4 * k, steel)
        box(196, 42 + 31.4 * k, 472, 44 + 31.4 * k, view.tone(0.6))
    box(16, 112, 472, 114, view.tone(0.8))
    for x, r, colour in ((50, 4.6, dark), (160, 7.4, (226, 222, 196)), (184, 7.4, dark), (218, 5.4, metal), (368, 7.4, dark)):
        view.dot(a(x), z(128), r, colour)
    for x0, x1, colour in ((72, 124, dark), (130, 142, dark), (232, 300, (60, 74, 120)), (312, 352, (206, 212, 214)), (396, 450, dark)):
        box(x0, 119, x1, 138, metal, 2.0)
        box(x0 + 4, 122, x1 - 4, 135, colour, 2.0)
    return view


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def arrow(view, a, b, turn, size, ink):
    """An arrow drawn in a line, its head open."""
    u, v = turn
    at = lambda s, t: (a + size * (s * u - t * v), b + size * (s * v + t * u))  # noqa: E731
    view.path([at(-1.0, 0.0), at(1.0, 0.0)], ink, 0.62)
    view.path([at(0.45, 0.42), at(1.0, 0.0), at(0.45, -0.42)], ink, 0.62)


def turned_arrow(view, a, b, k, ink):
    """RETURN's: an outlined arrow, down and to the left."""
    points = [(3.0, 5.4), (5.4, 5.4), (5.4, -1.8), (4.4, -3.2), (3.0, -3.8), (-1.2, -3.8), (-1.2, -5.6), (-4.6, -2.4), (-1.2, 0.6), (-1.2, -1.2), (2.4, -1.2), (3.0, -0.6)]
    ring = [(a + x * k, b + y * k) for x, y in points]
    view.path(ring + ring[:2], ink, 1.0 if k > 0.6 else 0.6)


def legends(view, key):
    """A key's legends where the photograph has them."""
    name, words, _, _, row, last, dark = key
    a0, a1, b0, b1 = L.cap(key)
    middle, centre = (a0 + a1) / 2, (b0 + b1) / 2
    ink = C["pale"] if dark else C["key_ink"]
    if not words:
        return
    word = words[0]
    if word in P.ARROWS:
        arrow(view, middle, centre, P.ARROWS[word], 3.1, ink)
    elif word == "↵":
        turned_arrow(view, middle + (3.2 if row != last else 0.0), centre, 1.0 if row != last else 0.5, ink)
    elif len(words) == 2:
        for k, text in enumerate(words):
            view.words(text, 2.1, middle, centre + 1.7 - 3.4 * k, ink, squash=0.96)
    elif word == "カナ":
        view.words(word, 2.6, middle, centre - 0.2, ink, face="YuGothB.ttc")
    elif len(word) > 1:
        view.words(word, 2.9 if word.startswith("f") else 2.4, middle, centre, ink, squash=1.0)
    elif len(name) > 1 and name.startswith("n"):           # the keypad's
        view.words(word, 4.2, middle, centre, ink)
    else:
        letter(view, word, middle, centre, ink)


def letter(view, c, a, b, ink):
    """A letter key's: its letter or digit at the left, what Shift gives over it, its kana under them, the small one at the right."""
    digit = c in "1234567890-^¥"
    down = 0.0 if digit else -0.6
    view.words(c, 2.9, a - 3.6, b + down, ink)
    shifted = L.SHIFTED.get(c, " ")
    if shifted != " ":
        view.words(shifted, 2.2, a + 0.2, b + 4.2, ink)
    view.words(L.KANA[c], 2.5, a + (0.2 if digit else 0.8), b - (3.8 if digit else 3.9), ink, face="YuGothB.ttc")
    if c in L.SMALL:
        view.words(L.SMALL[c], 2.1, a + 4.2, b + down, ink, face="YuGothB.ttc")


def keyboard():
    """The keyboard from above, a across and b back from the front of its flat."""
    view = View("keys", L.KEYS_BOX, "board")
    k = L.KEYBOARD
    view.fill(-206.0, 206.0, k["crease"], 188.0, view.tone(0.975))
    view.fill(-206.0, 206.0, k["crease"] - 1.0, k["crease"] + 1.2, view.tone(1.05))
    view.fill(-206.0, 206.0, k["crease"] - 2.4, k["crease"] - 1.0, view.tone(0.95))
    view.frame(-k["half"] + 3.6, k["half"] - 3.6, k["front"] + 3.6, k["back"] - 3.6, view.tone(0.86), 0.8)
    for a0, a1, b0, b1 in L.WELLS:
        view.fill(a0 - 1.0, a1 + 1.0, b0 - 1.0, b1 + 1.0, view.tone(0.88))
    for a0, a1, b0, b1 in L.WELLS:
        view.fill(a0, a1, b0, b1, C["well"])
    for key in L.keys():
        a0, a1, b0, b1 = L.cap(key)
        colour = C["dark" if key[6] else "light"]
        y0, y1 = L.ROW[key[5]] - L.U / 2, L.ROW[key[4]] + L.U / 2
        view.fill(key[2] + 0.6, key[3] - 0.6, y0 + 0.6, y1 - 0.6, tone(0.8, colour))
        view.fill(a0 - 0.5, a1 + 0.5, b0 - 0.5, b1 + 0.5, colour, r=1.2)
        for n in range(8):                                # the tops are hollow: their middles a little darker
            view.fill(a0 + 0.7 + 0.35 * n, a1 - 0.7 - 0.35 * n, b0 + 0.8 + 0.4 * n, b1 - 0.6 - 0.1 * n, tone(1.0 - 0.006 * n, colour), r=2.0)
        legends(view, key)
    badge(view, *L.BADGE_AT, C["ink"], 0.935)
    return view


# ---- The disk --------------------------------------------------------------------------------------------------------

def disk(made_up):
    """The disk from above: b back from its outer edge, where its label is, which reads from in front of the drive."""
    view = View("disk", L.DISK_BOX, "disk")
    middle = L.DISK["size"] / 2
    for r, colour in ((20.0, tone(1.7, C["disk"])), (17.6, C["hub"]), (16.0, (196, 196, 192)), (14.4, C["hub"])):
        view.dot(middle, middle, r, colour)
    view.fill(middle - 6.0, middle + 6.0, 92.0, 128.0, C["hub"], r=6.0)
    view.fill(10.0, 123.0, 4.0, 42.0, C["label"], r=1.5)
    view.fill(10.0, 123.0, 37.0, 42.0, C["stripe"], r=1.5)
    logo = screens_print.made_up(*L.GAME, made_up).logo.convert("RGBA")
    logo = logo.crop(logo.getbbox())
    k = min(96.0 * view.sx / logo.width, 29.0 * view.sy / logo.height)
    logo = logo.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS)
    x, y = view.p(*view.at(middle, 20.5))
    view.img.alpha_composite(logo, (round(x - logo.width / 2), round(y - logo.height / 2)))
    return view


def main():
    made_up, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    img = Image.new("RGB", (L.ATLAS, L.ATLAS), C["ivory"])
    for view in (front(), side("right"), side("left"), lid(), back(), keyboard(), P.face(), P.display_top(), P.display_side(), P.display_back(), disk(made_up)):
        view.paste(img)
    draw = ImageDraw.Draw(img)
    for name, (x, y) in L.SWATCHES.items():
        draw.rectangle([x - 24, y - 24, x + 23, y + 23], fill=C[name])
    img.save(os.path.join(out, "pc88_print.png"))
    S.frame(0, made_up).save(os.path.join(out, "pc88_screen.png"))
    print("pc88_print.png, pc88_screen.png")


if __name__ == "__main__":
    main()
