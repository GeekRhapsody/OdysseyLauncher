"""The PC-98 card's printing, for the console theme's PC-98 model (pc98.py). pc98_layout.py has the measurements.

Two images:

- pc98_print.png: the unit's front (the badge, the brown band, the louvres, the drives, the switches), its side and back, the keyboard
  from above with its legends, the display's front, top, side and back, a disk (a made-up game, tools/made-up-games) and swatches for the plain
  colours. The louvres, vents and joints are printed: cut, lines so thin break into dots in the grid.
- pc98_screen.png: the glass: the made-up game being played, the still of the model's `video` material and the first frame of its
  video (pc98_screens.py draws it).

NEC and the glyphs of PC-980 are pc98_lettering.svg, from public domain drawings of NEC's logo and of the PC-9800 series'; the badge's 1, its
striped VM and V, and the display's KD852 are drawn here where the photographs have them. The keys' legends are Arial and MS Gothic, set
where a photograph from above has them. Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system
Python (Pillow, numpy, scipy):

    python tools/console-models/pc98_print.py artifacts/made-up-games <out folder>
"""

import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc98_layout as L  # noqa: E402
import pc98_screens as S  # noqa: E402
import screens_print  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}


def tone(k, colour):
    return tuple(min(255, round(v * k)) for v in colour)


class View(Region):
    """A region in the model's millimetres: a across, b up from its foot."""

    def __init__(self, name, box, ground):
        self.a0, a1, b0, self.b1 = box
        self.ground = C[ground]
        super().__init__(L.REGIONS[name], a1 - self.a0, self.b1 - b0, self.ground)

    def at(self, a, b):
        return a - self.a0, self.b1 - b

    def fill(self, a0, a1, b0, b1, colour, r=0.0):
        self.rect_(*self.at(a0, b1), *self.at(a1, b0), colour, r=r)

    def dot(self, a, b, r, colour):
        self.circle(*self.at(a, b), r, colour)

    def shape(self, points, colour):
        self.poly([self.at(*p) for p in points], colour)

    def path(self, points, colour, width):
        self.line([self.at(*p) for p in points], colour, width)

    def tone(self, k):
        return tone(k, self.ground)

    def frame(self, a0, a1, b0, b1, colour, width):
        self.path([(a0, b0), (a1, b0), (a1, b1), (a0, b1), (a0, b0)], colour, width)

    def words(self, text, size, a, b, colour, anchor="m", face="arial.ttf", squash=1.0, wide=None):
        """Words, their capitals size millimetres high about b; squash is their width over the type's own, or wide their width."""
        font = ImageFont.truetype(FONTS + face, max(6, round(size * self.sy / 0.72)))
        x0, y0, x1, y1 = font.getbbox(text)
        cap0, cap1 = font.getbbox("H")[1::2]
        mask = Image.new("L", (x1 - x0 + 8, max(y1, cap1) + 8), 0)
        ImageDraw.Draw(mask).text((4 - x0, 4), text, font=font, fill=255)
        across = wide * self.sx / (x1 - x0) if wide else squash * self.sx / self.sy
        mask = mask.resize((max(1, round(mask.width * across)), mask.height), Image.LANCZOS)
        x, y = self.p(*self.at(a, b))
        x -= {"l": 4 * across, "m": mask.width / 2, "r": mask.width - 4 * across}[anchor]
        self.img.paste(colour + (255,), (round(x), round(y - 4 - (cap0 + cap1) / 2)), mask)

    def glyph(self, name, box, colour):
        """Lettering from pc98_lettering.svg, filling a box."""
        a0, a1, b0, b1 = box
        loops = L.lettering(name)
        wide = max(x for loop in loops for x, _ in loop)
        mask = loops_mask(self.img.size, lambda x, y: self.p(*self.at(a0 + x / wide * (a1 - a0), b1 - y * (b1 - b0))), loops)
        self.img.paste(colour + (255,), (0, 0), mask)

    def striped(self, shapes, b0, b1, bars, colour):
        """Shapes cut into bars from b1 down to b0, as the VM and the V are."""
        mask = Image.new("L", self.img.size, 0)
        d = ImageDraw.Draw(mask)
        for points in shapes:
            d.polygon([self.p(*self.at(*q)) for q in points], fill=255)
        stripes = Image.new("L", self.img.size, 0)
        d = ImageDraw.Draw(stripes)
        step = (b1 - b0) / bars
        for k in range(bars):
            (x0, y0), (x1, y1) = self.p(*self.at(self.a0, b1 - step * k)), self.p(*self.at(self.a0 + 9999, b1 - step * (k + 0.68)))
            d.rectangle([x0, y0, x1, y1], fill=255)
        self.img.paste(colour + (255,), (0, 0), ImageChops.multiply(mask, stripes))


def vee(a0, a1, b0, b1, arm):
    """The V of VM and of the keyboard's V: its two arms, arm wide at their tops."""
    middle, foot = (a0 + a1) / 2, b0 + (b1 - b0) * 0.42
    return [(a0, b1), (a0 + arm, b1), (middle, foot), (a1 - arm, b1), (a1, b1), (middle + 0.5, b0), (middle - 0.5, b0)]


def badge(view, ink, scale=1.0, at=(0.0, 0.0)):
    """NEC | PC-9801 over PERSONAL COMPUTER, as measured on the unit's front, moved and scaled for the keyboard's; where its end is."""
    a, b = lambda x: at[0] + (x + 183.1) * scale, lambda z: at[1] + (z - 104.0) * scale
    box = lambda x0, x1, z0, z1: (a(x0), a(x1), b(z0), b(z1))  # noqa: E731
    view.glyph("nec", box(-183.1, -164.3, 112.7, 119.7), ink)
    view.fill(*box(-162.85, -162.1, 104.0, 120.1), ink)
    for name, x0, x1 in (("gp", -160.5, -153.4), ("gc", -153.3, -146.5), ("g9", -142.9, -135.5), ("g8", -135.6, -128.3), ("g0", -128.2, -120.8)):
        view.glyph(name, box(x0, x1, 109.1, 119.9), ink)
    view.fill(*box(-146.7, -143.3, 113.7, 115.1), ink)
    view.fill(*box(-120.2, -117.8, 109.2, 119.7), ink)
    view.words("PERSONAL COMPUTER", 2.75 * scale, a(-160.5), b(105.8), ink, "l", wide=42.7 * scale)
    return a, b


# ---- The unit --------------------------------------------------------------------------------------------------------

def front():
    """The unit from the front: every part of it that faces the viewer, whatever its depth."""
    view = View("front", L.FRONT_BOX, "case")
    left, right, top = L.PANEL
    joint = view.tone(0.72)
    view.path([(left, L.BAND[0][1]), (left, top), (right, top)], joint, 0.6)
    view.shape(L.BAND, C["band"])
    view.path(L.BAND[:4], tone(0.6, C["band"]), 1.0)                # the panel stands proud over it: its shadow
    view.path([(L.BAND[5][0], L.BAND[5][1] + 0.9), (right, L.BAND[5][1] + 0.9)], tone(1.35, C["band"]), 0.6)
    louvres(view)
    a, _ = badge(view, C["band"], at=(-183.1, 104.0))
    view.striped([vee(-116.4, -104.4, 103.8, 119.7, 5.0), *em(-104.9, -87.4, 104.1, 119.9)], 104.1, 119.7, 12, C["band"])
    x, z, w, h = L.LAMP
    view.fill(x - w / 2 - 0.5, x + w / 2 + 0.5, z - h / 2 - 0.5, z + h / 2 + 0.5, tone(0.7, C["band"]))
    view.fill(x - w / 2, x + w / 2, z - h / 2, z + h / 2, C["dim"])
    for foot in L.DRIVE_FEET:
        drive(view, foot)
    for number, z in (("1", 86.2), ("2", 37.0)):
        view.words(number, 4.9, 189.6, z, C["ink"], face="arialbd.ttf")
    skirt(view)
    return view


def em(a0, a1, b0, b1):
    """The m of VM: three legs under two arches."""
    leg = (a1 - a0) * 0.205
    gap = (a1 - a0 - 3 * leg) / 2
    spring, crown = b1 - (b1 - b0) * 0.33, b1 - (b1 - b0) * 0.2
    shapes = [[(a0, b0), (a0, b1), (a0 + leg, b1), (a0 + leg, b0)]]
    for k in range(2):
        x0 = a0 + k * (leg + gap)
        x1 = x0 + 2 * leg + gap
        shapes.append([(x0 + leg * 0.6, spring), (x0 + leg * 0.6, crown + 0.6), (x0 + leg + 0.9, b1), (x1 - leg, b1), (x1 - 0.8, b1 - 1.3), (x1, spring),
                       (x1, b0), (x1 - leg, b0), (x1 - leg, spring), (x1 - leg - 0.7, crown), (x0 + leg + 0.7, crown), (x0 + leg, spring)])
    return shapes


def louvres(view):
    v = L.LOUVRES
    (x0, x1), (o0, o1) = v["x"], v["open"]
    for k in range(v["count"]):
        z = v["top"] - v["pitch"] * k
        view.fill(x0, x1, z - 0.8, z + 0.9, C["groove"])
        view.fill(o0, o1, z - 0.7, z + 0.9, C["hole"])
        view.path([(x0, z - 1.2), (x1, z - 1.2)], view.tone(1.07), 0.7)


def drive(view, foot):
    """What's printed on a drive's front, a little warmer than the unit's: the dark gap round it, its light's lens, the arrow in its lower hollow."""
    d, (x0, x1), plastic = L.DRIVE, L.DRIVE_X, C["drive"]
    view.fill(x0, x1, foot, foot + d["high"], plastic)
    view.frame(x0 - 0.7, x1 + 0.7, foot - 0.7, foot + d["high"] + 0.7, C["gap"], 1.6)
    a, b, w, h = d["light"]
    view.fill(x0 + a - w / 2 - 0.4, x0 + a + w / 2 + 0.4, foot + b - h / 2 - 0.4, foot + b + h / 2 + 0.4, tone(0.7, plastic))
    view.fill(x0 + a - w / 2, x0 + a + w / 2, foot + b - h / 2, foot + b + h / 2, C["lens"])
    s0, s1 = foot + d["slot"][0], foot + d["slot"][1]
    a0, a1 = x0 + d["scoop"][0], x0 + d["right"][1]
    for k in range(8):                                    # the slot's dark runs a little way down the scoop under it: alone, it's under a pixel in the grid
        view.fill(a0, a1, s0 - 2.6 + 0.35 * k, s1 + 0.6, tone(0.8 - 0.09 * k, plastic))
    ink = tone(0.86, plastic)
    curve = [(x0 + 123.0 - 17.0 * t, foot + 17.5 - 9.0 * t * t) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    view.path(curve, ink, 0.7)
    x, z = curve[-1]
    view.shape([(x - 3.0, z - 0.8), (x + 1.6, z + 1.8), (x + 1.8, z - 1.4)], ink)


def skirt(view):
    """The unit's foot: RESET and the clock's switch, the flap over the DIP switches, POWER."""
    top, foot = L.BEZEL["foot"], L.UNIT["foot"]
    ground = C["skirt"]
    view.fill(-211.5, 210.0, foot, top, ground)
    for (x0, x1), (s0, s1) in ((L.SKIRT_PARTS["reset"], (-180.5, -163.8)), (L.SKIRT_PARTS["clock"], (-154.8, -143.4))):
        view.fill(x0, x1, foot, top - 1.5, tone(0.9, ground))
        view.fill(s0, s1, 10.0, 19.8, C["band"], r=0.8)
    x0, x1 = L.SKIRT_PARTS["door"]
    view.frame(x0, x1, foot + 1.0, top - 1.0, tone(0.7, ground), 0.7)
    x0, x1, z0, z1 = L.POWER
    view.fill(x0 - 0.7, x1 + 0.7, z0 - 0.7, z1 + 0.7, C["hole"])
    view.words("POWER", 2.6, 192.0, 4.8, tone(0.82, ground))


def side():
    """The lid's side, y back from the front: its two rows of vents and its screws."""
    view = View("side", L.SIDE_BOX, "lid")
    for z0, z1 in ((84.0, 114.0), (43.0, 73.0)):
        for k in range(16):
            y = 58.0 + 4.6 * k
            view.fill(y - 0.8, y + 0.8, z0, z1, view.tone(0.42), r=0.7)
    for y in (54.0, 306.0):
        view.dot(y, 18.0, 9.0, view.tone(0.9))
        view.dot(y, 18.0, 4.6, view.tone(0.62))
    return view


def back():
    """The unit from behind: a from its right side, as it's seen."""
    view = View("back", L.BACK_BOX, "back")
    dark, metal = (26, 26, 28), (166, 164, 154)
    a = lambda px: -210.0 + (px - 304.0) / 292.0 * 421.5  # noqa: E731  (the photograph's pixels)
    z = lambda py: 141.5 - (py - 2.0) / 99.0 * 143.5  # noqa: E731
    box = lambda x0, y0, x1, y1, colour, r=0.0: view.fill(a(x0), a(x1), z(y1), z(y0), colour, r)  # noqa: E731
    for x0, x1 in ((315, 343), (350, 372)):
        box(x0, 21, x1, 46, dark, 3.0)
    box(395, 24, 433, 73, view.tone(0.82), 2.0)
    for row in range(9):
        for k in range(8):
            box(397 + 4.6 * k, 26 + 5.2 * row, 400 + 4.6 * k, 29.6 + 5.2 * row, dark)
    for k in range(4):
        box(470, 14 + 16.5 * k, 588, 28 + 16.5 * k, tone(1.12, view.ground))
        box(470, 27.4 + 16.5 * k, 588, 28.6 + 16.5 * k, view.tone(0.6))
    box(330, 79, 596, 97, view.tone(0.92))
    for x in (336, 350, 364):
        view.dot(a(x), z(87), 6.0, dark)
    for x0, x1, colour in ((374, 400, metal), (405, 458, (44, 62, 120)), (470, 495, metal), (499, 538, metal), (545, 568, (44, 62, 120))):
        box(x0, 83, x1, 92, metal, 1.5)
        box(x0 + 3, 84.5, x1 - 3, 90.5, colour if colour != metal else dark, 1.0)
    return view


# ---- The keyboard ----------------------------------------------------------------------------------------------------

ARROWS = {"↑": (0, 1), "↓": (0, -1), "←": (-1, 0), "→": (1, 0)}


def arrow(view, a, b, turn, size, ink):
    (u, v), back = turn, 0.35
    at = lambda s, t: (a + size * (s * u - t * v), b + size * (s * v + t * u))  # noqa: E731
    view.path([at(-1.0, 0.0), at(0.4, 0.0)], ink, 0.62)
    view.shape([at(1.0, 0.0), at(back - 0.3, 0.55), at(back - 0.3, -0.55)], ink)


def legends(view, key):
    """A key's legends where the photograph has them."""
    name, words, _, _, row, last, dark, _ = key
    a0, a1, b0, b1 = L.cap(key)
    middle, centre = (a0 + a1) / 2, (b0 + b1) / 2
    ink = C["pale"] if dark else C["ink"]
    if not words:
        return
    word = words[0]
    if word in ARROWS:
        arrow(view, middle, centre, ARROWS[word], 3.0, ink)
    elif word == "↵":
        k = 1.0 if row == last else 2.0
        b = centre + (0.0 if row == last else 1.5)
        view.path([(middle + 2.0 * k, b + 2.0 * k), (middle + 2.0 * k, b - 0.8 * k), (middle - 1.0 * k, b - 0.8 * k)], ink, 0.7 * k)
        view.shape([(middle - 2.8 * k, b - 0.8 * k), (middle - 0.6 * k, b + 0.6 * k), (middle - 0.6 * k, b - 2.2 * k)], ink)
    elif len(words) == 2:
        for k, text in enumerate(words):
            view.words(text, 2.1, middle, centre + 1.8 - 3.6 * k, ink, squash=0.94)
    elif word == "カナ":
        view.words(word, 2.6, middle, centre - 0.4, ink, face="YuGothB.ttc")
    elif len(word) > 1:
        view.words(word, 2.5, middle, centre, ink, squash=0.96)
    elif len(name) > 1 and name.startswith("n"):           # the keypad's
        view.words(word, 4.0, middle, centre, ink)
    else:
        letter(view, word, middle, centre, ink)


def letter(view, c, a, b, ink):
    """A letter key's: its letter or digit at the left, what Shift gives over it, its kana under them at the right."""
    shifted = L.SHIFTED.get(c)
    view.words(c, 3.2, a - 3.0, b + (0.9 if not shifted else 0.3), ink)
    if shifted and shifted != "0":
        view.words(shifted, 2.2, a + 0.6, b + 4.6, ink)
    view.words(L.KANA[c], 2.7, a + 1.8, b - 2.9, ink, face="YuGothB.ttc")


def keyboard():
    """The keyboard from above, a across and b back from its front."""
    view = View("keys", L.KEYS_BOX, "keyboard")
    faint, shine = view.tone(0.84), view.tone(1.06)
    for points in ([(-229.0, 157.0), (228.0, 157.0)], [(-229.0, 179.0), (228.0, 179.0)], [(-229.0, 17.3), (226.0, 17.3)], [(-229.0, 17.3), (-229.0, 179.0)],
                   [(226.0, 17.3), (228.0, 179.0)], [(-192.0, 157.0), (-192.0, 179.0)], [(82.5, 157.0), (82.5, 179.0)]):
        view.path(points, faint, 0.7)
        view.path([(a + 0.7, b - 0.7) for a, b in points], shine, 0.5)
    for a0, a1, b0, b1 in L.WELLS:
        view.fill(a0, a1, b0, b1, C["well"])
    for key in L.keys():
        a0, a1, b0, b1 = L.cap(key)
        colour = C["dark" if key[6] else "light"]
        y0, y1 = L.ROW[key[5]] - L.U / 2, L.ROW[key[4]] + L.U / 2
        view.fill(key[2] + 0.6, key[3] - 0.6, y0 + 0.6, y1 - 0.6, tone(0.8, colour))
        view.fill(a0 - 0.5, a1 + 0.5, b0 - 0.5, b1 + 0.5, colour, r=1.2)
        for k in range(8):                                # the tops are hollow: their middles a little darker
            view.fill(a0 + 0.7 + 0.35 * k, a1 - 0.7 - 0.35 * k, b0 + 0.8 + 0.4 * k, b1 - 0.6 - 0.1 * k, tone(1.0 - 0.006 * k, colour), r=2.0)
        legends(view, key)
    a, b = badge(view, C["band"], 0.957, (138.4, 159.3))
    view.striped([vee(202.4, 213.0, 159.4, 174.4, 4.3)], 159.4, 174.4, 11, C["band"])
    return view


# ---- The display -----------------------------------------------------------------------------------------------------

def face():
    """The display from the front: its case, the brown surround that runs in to the tube, its badge, POWER and the controls in its foot."""
    view = View("face", L.FACE_BOX, "display")
    half, foot, top = L.FILTER
    brown = C["brown"]
    view.fill(-half, half, foot, top, brown)
    t = L.TUBE
    g0, g1, h0, h1 = t["x"] - t["wide"] / 2 - 6.0, t["x"] + t["wide"] / 2 + 6.0, t["z"] - t["high"] / 2 - 6.0, t["z"] + t["high"] / 2 + 6.0
    m0, m1, n0, n1 = -half + 14.0, half - 14.0, foot + 9.0, top - 13.0
    view.shape([(m0, n1), (m1, n1), (g1, h1), (g0, h1)], tone(0.62, brown))      # it faces down, in the front's shadow
    view.shape([(m0, n0), (m1, n0), (g1, h0), (g0, h0)], tone(1.28, brown))
    view.shape([(m0, n0), (m0, n1), (g0, h1), (g0, h0)], tone(1.08, brown))
    view.shape([(m1, n0), (m1, n1), (g1, h1), (g1, h0)], tone(0.9, brown))
    view.frame(-half, half, foot, top, tone(0.45, brown), 1.6)
    x, z = L.DISPLAY_LAMP
    view.fill(x - 3.8, x + 3.8, z - 2.2, z + 2.2, tone(0.5, brown))
    view.fill(x - 3.0, x + 3.0, z - 1.4, z + 1.4, C["green"])          # lit: it stays on while the computer's switched off
    ink = C["ink"]
    view.glyph("nec", (-163.0, -149.0, 18.4, 23.6), ink)
    view.fill(-147.9, -147.3, 12.2, 24.0, ink)
    for name, a0, a1 in (("gp", -146.2, -140.9), ("gc", -140.8, -135.7)):
        view.glyph(name, (a0, a1, 16.0, 24.0), ink)
    view.fill(-135.6, -133.2, 19.5, 20.6, ink)
    view.words("KD852", 8.0, -132.8, 20.0, ink, "l", "bahnschrift.ttf", wide=22.0)
    view.words("COLOR DISPLAY", 2.2, -146.2, 13.4, ink, "l", wide=24.0)
    view.words("POWER", 3.0, 86.0, 17.5, ink)
    a0, a1, b0, b1 = L.DISPLAY_POWER
    view.frame(a0, a1, b0, b1, view.tone(0.6), 1.0)
    low = L.DISPLAY["foot"]
    view.fill(-190.0, 190.0, low, -0.3, view.tone(0.9))
    view.frame(-122.0, 72.0, low + 9.0, -4.0, view.tone(0.76), 0.8)
    view.frame(-152.0, -132.0, -13.0, -5.0, view.tone(0.76), 0.8)
    for x in (14.0, 43.0):
        view.dot(x, -1.0, 9.0, view.tone(1.05))
        view.path([(x - 9.0, -1.0), (x - 6.4, -7.4), (x, -10.0), (x + 6.4, -7.4), (x + 9.0, -1.0)], view.tone(0.62), 0.9)
    return view


def display_top():
    """The display from above: x across, y back: the joint, the vents in its lower back."""
    view = View("display_top", L.DISPLAY_TOP_BOX, "display_top")
    view.path([(-190.0, L.DISPLAY["seam"][0] + 0.8), (190.0, L.DISPLAY["seam"][0] + 0.8)], view.tone(0.7), 1.4)
    for side_ in (-1, 1):
        for k in range(10):
            a = side_ * (13.0 + 4.9 * k)
            for row in range(23):
                b = 222.0 + 8.2 * row
                view.fill(a - 1.2, a + 1.2, b - 3.2, b + 3.2, view.tone(0.42))
    return view


def display_side():
    """The display's side, y back from its front: its joint, its vents and its screw."""
    view = View("display_side", L.DISPLAY_SIDE_BOX, "display_side")
    seam = L.DISPLAY["seam"][0]
    view.path([(seam + 0.8, -31.0), (seam + 0.8, 317.0)], view.tone(0.66), 1.5)
    for k in range(11):
        z = 57.0 + 5.1 * k
        view.fill(174.0, 312.0, z - 0.8, z + 0.8, view.tone(0.52), r=0.7)
    view.dot(64.8, 287.0, 5.0, view.tone(0.5))
    return view


def display_back():
    """The display from behind, without the small print its plate bears."""
    view = View("display_back", L.FACE_BOX, "display_side")
    view.frame(-46.0, 46.0, 122.0, 186.0, view.tone(0.8), 1.0)
    view.fill(-140.0, -112.0, 130.0, 214.0, view.tone(0.88), r=2.0)
    view.fill(-132.0, -120.0, 142.0, 186.0, (60, 60, 60), r=2.0)
    view.fill(-52.0, -18.0, 56.0, 82.0, (24, 24, 26), r=2.0)
    return view


# ---- The disk --------------------------------------------------------------------------------------------------------

def disk(made_up):
    """The disk from above: b back from its outer edge, where its label is, which reads from in front of the drive."""
    view = View("disk", L.DISK_BOX, "disk")
    middle = L.DISK["size"] / 2
    view.dot(middle, middle, 20.0, tone(1.7, C["disk"]))
    view.dot(middle, middle, 17.6, C["hub"])
    view.dot(middle, middle, 16.0, (196, 196, 192))
    view.dot(middle, middle, 14.4, C["hub"])
    view.fill(middle - 6.0, middle + 6.0, 92.0, 128.0, C["hub"], r=6.0)
    view.fill(10.0, 123.0, 4.0, 42.0, C["label"], r=1.5)
    view.fill(10.0, 123.0, 4.0, 9.0, (44, 84, 168))
    logo = screens_print.made_up(*L.GAME, made_up).logo.convert("RGBA")
    logo = logo.crop(logo.getbbox())
    k = min(96.0 * view.sx / logo.width, 30.0 * view.sy / logo.height)
    ink = Image.new("RGBA", logo.size, (34, 48, 92, 255))
    ink.putalpha(logo.getchannel("A"))
    ink = ink.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS)
    x, y = view.p(*view.at(middle, 25.5))
    view.img.alpha_composite(ink, (round(x - ink.width / 2), round(y - ink.height / 2)))
    return view


def main():
    made_up, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    img = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (front(), side(), back(), keyboard(), face(), display_top(), display_side(), display_back(), disk(made_up)):
        view.paste(img)
    draw = ImageDraw.Draw(img)
    for name, (x, y) in L.SWATCHES.items():
        draw.rectangle([x - 24, y - 24, x + 23, y + 23], fill=C[name])
    img.save(os.path.join(out, "pc98_print.png"))
    S.frame(0, made_up).save(os.path.join(out, "pc98_screen.png"))
    print("pc98_print.png, pc98_screen.png")


if __name__ == "__main__":
    main()
