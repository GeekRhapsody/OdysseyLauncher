"""The Macintosh card's printing, for the console theme's Macintosh model (macintosh.py). macintosh_layout.py has the measurements.

Two images:

- macintosh_print.png: the front face (its sunk edges' shade, the rainbow apple on its plate, the pinhole beside the slot), a side
  (the seam between its two mouldings, the vents), the top (the seam, the ribbed panels either side of
  the handle), the back (its badge, its label, its connectors), the chin (the brightness wheel's sun, the keyboard's jack in its
  plate), the keyboard and the mouse from above, the floppy's top, and swatches for the plain colours. Lines so thin that cutting
  them would break them into dots in the grid are printed.
- macintosh_screen.png: the glass, the disk asking with its question mark: the still of the model's `video` material, and the first
  frame of its video (macintosh_screens.py draws it).

The rainbow apple is the one on Wikimedia Commons (public domain; apple2_lettering.svg has it), "Macintosh" on the back traced
from a public domain photograph (macintosh_lettering.svg). The keys' legends are Arial, set where the photographs have them. Run
it with the system Python (Pillow):

    python tools/console-models/macintosh_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apple2_layout  # noqa: E402  (the rainbow apple's outline and bands)
import macintosh_layout as L  # noqa: E402
import macintosh_screens as S  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
CASE, FRONT, DECK, KEY, DARK = C["case"], C["front"], C["deck"], C["key"], C["dark"]


def tone(k, colour=CASE):
    return tuple(min(255, round(v * k)) for v in colour)


class View(Region):
    """A region in the model's millimetres: a across, b up from its foot."""

    def __init__(self, name, box, ground=CASE):
        self.a0, a1, b0, self.b1 = box
        self.ground = ground
        super().__init__(L.REGIONS[name], a1 - self.a0, self.b1 - b0, ground)

    def at(self, a, b):
        return a - self.a0, self.b1 - b

    def fill(self, a0, a1, b0, b1, colour, r=0.0):
        self.rect_(*self.at(a0, b1), *self.at(a1, b0), colour, r=r)

    def shape(self, points, colour):
        self.poly([self.at(*p) for p in points], colour)

    def path(self, points, colour, width):
        self.line([self.at(*p) for p in points], colour, width)
        for p in points[1:-1]:
            self.circle(*self.at(*p), width / 2, colour)

    def tone(self, k):
        return tone(k, self.ground)

    def sunk(self, a0, a1, b0, b1, wide, middle=1.0, r=1.5, dark=0.72, light=1.12):
        """A plate let into a face: its upper and left edges in shade, its lower and right ones catching the light."""
        self.fill(a0, a1, b0, b1, self.tone(light), r=r)
        self.fill(a0, a1 - wide, b0 + wide, b1, self.tone(dark), r=r)
        self.fill(a0 + wide, a1 - wide, b0 + wide, b1 - wide, self.tone(middle), r=max(0.1, r - wide))

    def outlined(self, a0, a1, b0, b1, wide, r=1.5):
        """A square moulded into a face, only its edge showing."""
        self.sunk(a0, a1, b0, b1, wide, r=r, dark=0.84, light=1.06)

    def words(self, text, size, a, b, colour, anchor="lm", face="arial.ttf"):
        font = ImageFont.truetype(FONTS + face, max(1, round(size * self.sx)))
        self.draw.text(self.p(*self.at(a, b)), text, font=font, fill=colour, anchor=anchor)

    def apple(self, a0, a1, foot, top, colour=None):
        """The apple between two sides, a foot and a top: in its six bands, or in one colour."""
        loops = apple2_layout.outlines("rainbow")
        wide, down = (max(p[k] for loop in loops for p in loop) for k in (0, 1))

        def place(x, y):
            return self.p(*self.at(a0 + x / wide * (a1 - a0), top - y / down * (top - foot)))
        mask = loops_mask(self.img.size, place, loops)
        bands = Image.new("RGBA", self.img.size, (colour or rgb(apple2_layout.RAINBOW[0])) + (255,))
        if colour is None:
            paper = ImageDraw.Draw(bands)
            for band, tint in zip(apple2_layout.BANDS, apple2_layout.RAINBOW[1:]):
                paper.rectangle([0, place(0.0, band)[1], bands.width, bands.height], fill=rgb(tint) + (255,))
        self.img.paste(bands, (0, 0), mask)
        return mask

    def moulded_apple(self, a0, a1, foot, top, wide):
        """The apple moulded in the plastic: only its edge, lit from above."""
        k = round(wide * self.sx)
        body = self.apple(a0, a1, foot, top, self.ground)
        for step, shade in ((k, 0.8), (-k, 1.1)):
            edge = ImageChops.subtract(body, ImageChops.offset(body, 0, step))
            self.img.paste(self.tone(shade) + (255,), (0, 0), edge)


# ---- The Macintosh ---------------------------------------------------------------------------------------------------

def front():
    view = View("face", L.FACE_BOX, FRONT)
    u0, u1, v0, v1 = L.BADGE
    view.fill(u0 - 0.5, u1 + 0.5, v0 - 0.5, v1 + 0.5, view.tone(0.62), r=2.0)
    view.fill(u0, u1, v0, v1, C["plate"], r=1.6)
    view.apple(u0 + 2.5, u1 - 2.5, v0 + 1.5, v1 - 1.5)
    u, v, r = L.PINHOLE
    view.circle(*view.at(u, v), r, DARK)
    return view


def side():
    """A side: y back from the front, z up."""
    view = View("side", L.SIDE_BOX)
    seam = [L.face(0.0, L.RIM["v"][1], L.SEAM)[1:], L.face(0.0, 0.0, L.SEAM)[1:]] + L.SEAM_SIDE
    view.path([(y + 0.7, z) for y, z in seam], view.tone(1.1), 0.7)
    view.path(seam, view.tone(0.6), 0.9)
    y0, y1 = L.VENTS["y"]
    for z in L.VENTS["z"]:
        view.fill(y0, y1, z - L.VENTS["wide"] / 2, z + L.VENTS["wide"] / 2, view.tone(0.36), r=0.8)
        view.fill(y0, y1, z - L.VENTS["wide"] / 2 - 0.5, z - L.VENTS["wide"] / 2, view.tone(1.1))
    return view


def top():
    """The top: x across, t back along it from its front edge."""
    view = View("top", L.TOP_BOX, DECK)
    half, t = L.WIDTH / 2, L.RIM["w"] - L.SEAM
    view.fill(-half, half, t - 0.5, t + 0.5, view.tone(0.66))
    view.fill(-half, half, t + 0.5, t + 1.1, view.tone(1.08))
    x0, x1, t0, t1 = L.RIBS["frame"]
    (a, b), (c, d) = L.RIBS["x"], L.RIBS["t"]
    for sign in (-1, 1):
        for x in (x0, x1):
            view.fill(sign * x - 0.35, sign * x + 0.35, t0, t1, view.tone(0.8))
        left, right = sorted((sign * a, sign * b))
        for k in range(int((d - c) / L.RIBS["step"])):
            at = c + k * L.RIBS["step"]
            view.fill(left, right, at, at + 0.42 * L.RIBS["step"], view.tone(0.8))
            view.fill(left, right, at + 0.42 * L.RIBS["step"], at + 0.62 * L.RIBS["step"], view.tone(1.08))
    return view


def connector(view, x0, x1, z0, z1, pins):
    """One of the back's D connectors, its screws either side."""
    mid = (z0 + z1) / 2
    view.fill(x0, x1, z0, z1, C["metal"])
    view.fill(x0 + 8.0, x1 - 8.0, z0 + 1.6, z1 - 1.6, C["black"], r=2.6)
    for x in (x0 + 4.0, x1 - 4.0):
        view.circle(*view.at(x, mid), 2.4, tone(0.5, C["metal"]))
        view.circle(*view.at(x, mid), 1.3, tone(1.2, C["metal"]))
    for k in range(pins):
        view.circle(*view.at(x0 + 11.0 + k * (x1 - x0 - 22.0) / (pins - 1), mid + (1.5 if k % 2 else -1.5)), 0.6, C["metal"])


def back():
    """The back, seen from behind: a across from its left (the machine's right)."""
    view = View("back", L.BACK_BOX)
    (x0, x1), wide = L.BACK_VENTS["x"], L.BACK_VENTS["wide"]
    for sign in (-1, 1):
        left, right = sorted((sign * x0, sign * x1))
        for z in L.BACK_VENTS["z"]:
            view.fill(left, right, z - wide / 2, z + wide / 2, view.tone(0.24), r=0.9)
    for a0, a1 in ((-112.0, -95.5), (-93.0, -37.3)):                    # the badge's two plates
        view.fill(a0 - 0.4, a1 + 0.4, 240.6, 257.9, view.tone(0.5), r=1.6)
        view.fill(a0, a1, 241.0, 257.5, C["grey"], r=1.3)
    view.apple(-109.4, -98.1, 243.0, 256.0)
    loops = L.outlines("macintosh")
    mask = loops_mask(view.img.size, lambda x, y: view.p(*view.at(-93.0 + x, 257.5 - y)), loops)
    view.img.paste(C["label"] + (255,), (0, 0), mask)
    view.sunk(81.0, 109.0, 74.5, 256.0, 0.8, 0.97, r=3.0)         # the battery's door, the switch, the power's inlet
    view.outlined(82.5, 107.5, 176.0, 252.0, 0.5, r=1.0)
    view.fill(90.0, 99.5, 249.5, 255.0, DARK, r=0.6)
    view.fill(87.5, 102.5, 132.5, 164.0, DARK, r=1.6)
    view.fill(90.8, 99.2, 135.5, 161.0, C["button"], r=0.8)
    view.fill(83.0, 107.0, 81.5, 113.0, C["black"], r=4.0)
    view.fill(-8.6, 78.6, 74.4, 175.6, view.tone(0.8), r=2.6)                # the maker's label, its small print left out
    view.fill(-8.0, 78.0, 75.0, 175.0, C["label"], r=2.2)
    view.fill(-111.0, -104.5, 74.5, 109.0, DARK, r=0.6)                 # the security slot
    for a in (-99.0, 98.0):
        view.circle(*view.at(a, 42.0), 4.6, view.tone(0.62))
        view.circle(*view.at(a, 42.0), 3.6, DARK)
    for a in (-75.0, -30.0, 15.0, 53.0, 80.0):                          # the squares its connectors' pictures stand in
        view.outlined(a - 6.2, a + 6.2, 36.4, 48.4, 0.35, r=1.0)
    view.sunk(-110.0, 110.0, 13.5, 35.0, 1.0, 0.94, r=3.0)
    for a0, a1, pins in ((-90.0, -56.5, 9), (-51.5, -6.0, 19), (0.0, 32.0, 9), (37.5, 70.0, 9)):
        connector(view, a0, a1, 16.0, 28.0, pins)
    view.circle(*view.at(79.0, 22.0), 4.6, C["metal"])
    view.circle(*view.at(79.0, 22.0), 2.0, DARK)
    return view


def chin():
    view = View("chin", L.CHIN_BOX, FRONT)
    x0, x1, z0, z1 = L.SUN
    view.outlined(x0, x1, z0, z1, 0.6)
    mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
    view.circle(*view.at(mx, mz), 2.3, outline=view.tone(0.78), width=0.5)
    for k in range(8):
        a = math.pi * k / 4
        view.path([(mx + r * math.cos(a), mz + r * math.sin(a)) for r in (3.3, 4.8)], view.tone(0.78), 0.6)
    view.sunk(*L.JACK_PLATE, 1.1, 0.96, r=2.4)
    for a0, a1, step in ((63.4, 74.3, 1.8), (80.0, 83.0, 1.5)):         # its pictures: a keyboard / a keypad
        view.fill(a0, a1, 20.4, 26.0, view.tone(0.76), r=0.6)
        view.fill(a0 + 0.5, a1 - 0.5, 20.9, 25.5, view.tone(0.98), r=0.3)
        for i in range(int((a1 - a0 - 0.6) / step)):
            for z in (21.6, 23.0, 24.4):
                view.fill(a0 + 0.8 + i * step, a0 + 1.7 + i * step, z - 0.4, z + 0.4, view.tone(0.78))
    view.path([(75.6, 20.6), (78.6, 26.2)], view.tone(0.76), 0.5)
    x0, x1, z0, z1 = L.JACK
    view.fill(x0, x1, z0, z1, C["black"], r=0.8)
    return view


# ---- The keyboard, the mouse and the floppy --------------------------------------------------------------------------

def legend(view, text, x0, x1, back):
    """A key's legend, from its top's back left corner: a pair one over the other, a word, or a letter."""
    x, ink = x0 + L.KEY["inset"] + 1.5, C["ink"]
    if text == "⌘":
        view.words(text, 4.6, x - 0.2, back - 3.0, ink, face="seguisym.ttf")
    elif len(text) == 2:
        for char, down in zip(text, (3.0, 9.0)):
            view.words(char, 3.5, x + 1.4, back - down, ink)
    elif len(text) == 1:
        view.words(text, 3.9, x + 0.6, back - 2.9, ink)
    elif text:
        view.words(text, 2.5, x - 0.2, back - 2.2, ink)


def keyboard():
    """The keyboard from above its deck: x across, s up it. The keys' tops take their legends by where they stand (x, s)."""
    view = View("keys", L.KEYS_BOX, DECK)
    x, size, s = L.EMBLEM
    view.outlined(x, x + size, s - size, s, 0.45, r=0.9)
    view.moulded_apple(x + 2.3, x + size - 2.3, s - size + 1.5, s - 1.5, 0.45)
    for text, x0, x1, s, _, _ in L.keys():
        view.fill(x0, x1, s, s + L.U, KEY)
        legend(view, text, x0, x1, s + L.U - L.KEY["back"])
    return view


def mouse():
    """The mouse from above, the end under the hand at its foot."""
    m = L.MOUSE
    view = View("mouse", (-m["half"], m["half"], -m["long"] / 2, m["long"] / 2), DECK)
    half, y0, y1 = m["button"]
    view.fill(-half - 0.7, half + 0.7, y0 - 0.7, y1 + 0.7, view.tone(0.42), r=1.4)
    view.fill(-half, half, y0, y1, C["button"], r=0.9)
    x, y, size = m["emblem"]
    view.outlined(x, x + size, y - size, y, 0.4, r=0.8)
    view.moulded_apple(x + 1.7, x + size - 1.7, y - size + 1.1, y - 1.1, 0.4)
    return view


def floppy():
    """The floppy's top, a made-up game's: its shutter's end up."""
    w, d = L.FLOPPY["width"], L.FLOPPY["long"]
    view = View("floppy", (-w / 2, w / 2, 0.0, d), C["floppy"])
    wide, deep = L.FLOPPY["shutter"]
    view.fill(-wide / 2, wide / 2, d - deep, d, C["shutter"])
    view.fill(3.0, 13.0, d - deep + 4.0, d - 5.0, DARK, r=0.8)
    view.fill(-37.0, 37.0, 4.0, 54.0, C["label"], r=1.2)
    art = space((444, 192)).convert("RGB")
    ship(ImageDraw.Draw(art), 130, 98, 2.4, "#FFFFFF", "#FFB23C")
    (x0, y0), (x1, y1) = view.p(*view.at(-34.0, 36.0)), view.p(*view.at(34.0, 7.0))
    view.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    view.words("ODYSSEY", 9.4, 0.0, 45.0, (30, 34, 48), anchor="mm", face="ariblk.ttf")
    return view


def edge():
    """The foot of the keyboard and of the mouse, up from the table, a millimetre to a row: the seam round it; each on its sides,
    then towards the viewer."""
    view = View("edge", (0.0, 20.0, 0.0, 30.0))
    for k, (seam, ground) in enumerate((seam, ground) for seam in (L.KEYBOARD["seam"], L.MOUSE["seam"]) for ground in (CASE, FRONT)):
        view.fill(5.0 * k, 5.0 * k + 5.0, 0.0, 30.0, ground)
        view.fill(5.0 * k, 5.0 * k + 5.0, seam - 0.6, seam + 0.6, tone(0.58, ground))
    return view


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
    for view in (front(), side(), top(), back(), chin(), keyboard(), mouse(), floppy(), edge()):
        view.paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 20, y - 20, x + 19, y + 19], fill=C[name])
    for name, picture in (("macintosh_print.png", image), ("macintosh_screen.png", S.frame(0))):
        path = os.path.join(out, name)
        picture.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
