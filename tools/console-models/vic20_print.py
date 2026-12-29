"""The VIC-20 card's printing, for the console theme's VIC-20 model (vic20.py). vic20_layout.py has the measurements and
where each part is in the atlas.

Writes two images into a folder:
- vic20_print.png: the computer seen from above (its grooves, the badge, the POWER plate, the line round the
  keyboard, the wells, each key's top with its legend), each key's front with its legend, its two ends, its back and a
  strip with its seam; the television's front; the cartridge's label (a made-up game's, Odyssey) and the edge of its
  board; swatches. The words and legends are the real ones (vic20_lettering.svg); the sockets' small ones are Arial.
- vic20_screen.png: the glass with the start-up screen, the `video` material's texture: the video's first frame.

cbm_logo() and chars() are here for the cards that draw with them (plus4_print.py, dragon32_print.py, pet_print.py,
screens_print.py). Run with the system Python (Pillow):

    python tools/console-models/vic20_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_layout as C64  # noqa: E402
import commodore_64_print as c64_print  # noqa: E402
import vic20_layout as L  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from ngage_print import loops_mask  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from vic20_screens import boot_glass  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
INK = C["ink"]
PALE = (122, 123, 126)                          # the words on the right end's black plate


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions and with this card's words."""

    def __init__(self, name, x0, x1, y0, y1, ground, up=True):
        super().__init__(L.REGIONS[name] if isinstance(name, str) else name, x0, x1, y0, y1, ground, up)

    def ink(self, name, colour, place):
        """One of the traced words: place(x, down) stands its points here."""
        loops = [[self.p(*self.at(*place(*q))) for q in loop] for loop in L.outlines(name)]
        xs, ys = [p[0] for loop in loops for p in loop], [p[1] for loop in loops for p in loop]
        x0, y0 = math.floor(min(xs)) - 2, math.floor(min(ys)) - 2
        size = (math.ceil(max(xs)) + 3 - x0, math.ceil(max(ys)) + 3 - y0)
        self.img.paste(colour + (255,), (x0, y0), loops_mask(size, lambda x, y: (x - x0, y - y0), loops))

    def rainbow(self, x0, x1, y0, y1, thick=0.68):
        """The badge's five stripes between two heights, red at the top."""
        step = (y1 - y0) / (4 + thick)
        for k, colour in enumerate(L.RAINBOW):
            self.fill(x0, x1, y1 - k * step - step * thick, y1 - k * step, rgb(colour))


# ---- The computer ----------------------------------------------------------------------------------------------------

def key_colour(key):
    return C["fkey"] if key.name[0] == "f" and len(key.name) == 2 else C["key"]


def key_top(view, key):
    """A key's top seen from above, with its legend: where the model's planar UVs find them."""
    (sf, hf), (sb, hb) = key.top
    length, middle, half = math.hypot(sb - sf, hb - hf), key.x + key.w * L.U / 2, key.w * L.U / 2

    def place(x, down):
        t = down / length
        return middle + x, L.deck_point(sb + (sf - sb) * t, hb + (hf - hb) * t)[0]
    view.poly([place(-half, -2.4), place(half, -2.4), place(half, length + 2.4), place(-half, length + 2.4)], key_colour(key))
    if L.outlines("t_" + key.name):                             # a little smaller, clear of the round edges
        view.ink("t_" + key.name, INK, lambda x, down: place(0.95 * x, length / 2 + 0.93 * (down - length / 2)))


def grooves(view, case):
    """The six across the top, stopping short of the badge and the light's plate. The slits through them can't be seen from
    in front, so they're left out."""
    w = L.WIDTH / 2
    for y in L.RIBS:
        view.fill(-w, w, y - L.RIB / 2, y + L.RIB / 2, tone(0.78, case))
        view.fill(-w, w, y - L.RIB / 2 - 0.5, y - L.RIB / 2, tone(1.07, case))
    for plate in (L.BADGE, L.POWER):
        x0, x1 = plate["x"]
        view.pill(x0 - 1.5, x1 + 1.5, plate["y"], plate["h"] + 3.0, tone(1.04, case))
        view.pill(x0 - 0.3, x1 + 0.3, plate["y"], plate["h"] + 0.6, tone(0.72, case))
        view.pill(x0, x1, plate["y"], plate["h"], C["badge"])


def top():
    """The computer from above."""
    case, w = C["case"], L.WIDTH / 2
    view = View("top", -w, w, 0.0, L.DEPTH, case)
    grooves(view, case)
    y0, y1 = (L.deck_point(s, 0.0)[0] for s in L.PLATE["s"])
    x, r = L.PLATE["x"], L.PLATE["r"]
    view.fill(-x, x, y0, y1, tone(0.84, case), r=r)
    view.fill(-x + 0.9, x - 0.9, y0 + 0.9, y1 - 0.9, case, r=r - 0.9)
    for outline in L.WELLS:
        view.poly([(x, L.deck_point(s, 0.0)[0]) for x, s in outline], C["well"])
    b = L.BADGE
    for word, y in (("commodore", b["y"]), ("vic20", b["y"]), ("power", L.POWER["y"])):
        view.ink(word, INK, lambda x, down, y=y: (x, y - down))
    view.rainbow(*b["rainbow"], *(b["y"] + s for s in b["stripes"]))
    for key in L.keyboard():
        key_top(view, key)
    return view


def fronts(atlas):
    """Each key's front with its legend, its cell a unit's width by FRONT_TALL down from its top's front edge."""
    keys = {key.name: key for key in L.keyboard()}
    for name, rect in C64.front_cells().items():
        half = keys[name].w * L.U / 2
        cell = View(rect, -half, half, 0.0, C64.FRONT_TALL, key_colour(keys[name]), up=False)
        cell.ink("f_" + name, INK, lambda x, down: (x, down))
        cell.paste(atlas)


def end(name, sign):
    """One of the computer's ends: its grooves' ends and its seam; the right one's sockets, on the plate in its recess."""
    case = C["case"]
    view = View(name, 0.0, L.DEPTH, 0.0, L.HEIGHT + 2.8, case)
    if sign < 0:                                                # seen from its left the front is at the right
        view.at = lambda y, z, at=view.at: at(L.DEPTH - y, z)
    view.fill(0.0, L.DEPTH, L.SEAM - 0.5, L.SEAM + 0.5, tone(0.66, case))
    for y in L.RIBS:
        view.fill(y - L.RIB / 2, y + L.RIB / 2, L.RIB_END, L.HEIGHT + 2.8, tone(0.72, case))
    if sign > 0:
        plate(view)
    return view


def plate(view):
    """The black plate in the right end's recess: the control port, the power switch's hole, the power socket."""
    (y0, y1), (z0, z1) = L.RECESS["y"], L.RECESS["z"]
    view.fill(y0, y1, z0, z1, C["port"], r=L.RECESS["r"])
    (a, b), (low, high) = L.CONTROL["y"], L.CONTROL["z"]
    view.poly([(a, high), (b, high), (b - 1.4, low), (a + 1.4, low)], (58, 59, 60))
    view.poly([(a + 0.8, high - 0.8), (b - 0.8, high - 0.8), (b - 2.4, low + 0.8), (a + 2.4, low + 0.8)], (13, 13, 13))
    middle = (a + b) / 2
    for count, z in ((5, 16.6), (4, 13.0)):
        for k in range(count):
            view.disc(middle + (k - (count - 1) / 2) * 2.8, z, 0.5, (206, 204, 196))
    for word, y, z in (("CONTROL", middle, 28.3), ("PORT", middle, 25.0), ("ON", sum(L.SWITCH["y"]) / 2, 28.3),
                       ("POWER", L.SOCKET["y"] - 1.6, 28.8)):
        view.words(word, 2.8, y, z, PALE)
    round_socket(view, L.SOCKET["y"], L.SOCKET["z"], L.SOCKET["r"], 7)


def round_socket(view, x, z, r, pins):
    """A round DIN socket, r across its rim's half: its ring, its face, its key at the top, its pins' holes."""
    for share, colour in ((1.0, (50, 50, 51)), (0.76, (13, 13, 13)), (0.66, (43, 44, 45))):
        view.disc(x, z, r * share, colour)
    view.fill(x - r * 0.14, x + r * 0.14, z + r * 0.42, z + r * 0.7, (13, 13, 13))
    for k in range(pins):
        a = math.radians(-90 - 135 + 270 * k / (pins - 1))
        view.disc(x + r * 0.4 * math.cos(a), z + r * 0.4 * math.sin(a), r * 0.09, (8, 8, 8))


def back():
    """The computer's back, seen from behind: its seam and its two round sockets; the openings are cut."""
    w = L.WIDTH / 2
    view = View("back", -w, w, 0.0, L.HEIGHT + 2.8, C["case"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    view.fill(-w, w, L.SEAM - 0.5, L.SEAM + 0.5, tone(0.66, C["case"]))
    for (x, half, foot, high), pins in zip(L.SOCKETS, (5, 6)):
        view.fill(x - half, x + half, foot + half, high, C["port"])
        view.disc(x, foot + half, half, C["port"])
        round_socket(view, x, foot + half, half * 0.8, pins)
    return view


# ---- The television --------------------------------------------------------------------------------------------------

def tv_front():
    """Its face: the two dials' black plates, the volume knob's ring and the speaker's slots."""
    tv, face = L.TV, C["tv_front"]                              # greener than its sides: the launcher's light reddens it
    half, (z0, z1) = tv["width"] / 2, tv["z"]
    view = View("tv", -half, half, z0, z1, face)
    pw, ph = tv["plate"]
    for x, z in tv["dials"]:
        view.fill(x - pw / 2, x + pw / 2, z - ph / 2, z + ph / 2, (18, 23, 21), r=1.5)
        for k in range(12):                                     # the channels round the dial
            a = math.radians(30 * k)
            view.disc(x + 25.5 * math.cos(a), z + 22.6 * math.sin(a), 0.9, (150, 150, 148))
    x, z, r, _ = tv["volume"]
    view.disc(x, z, r + 1.8, tone(0.8, face))
    x, z, r = tv["speaker"]
    for k in range(-9, 10):
        across = math.sqrt(max(0.0, r * r - (k * 4.2) ** 2))
        view.fill(x - across, x + across, z + k * 4.2 - 0.8, z + k * 4.2 + 0.8, tone(0.8, face))
    return view


# ---- The cartridge ---------------------------------------------------------------------------------------------------

def cartridge():
    """The cartridge from above, its front (into the port) at the bottom: its label, in the manner of the real ones', for
    the made-up game."""
    cart = L.CART
    w, (half, y0, y1) = cart["width"] / 2, cart["label"]
    view = View("cart", -w, w, 0.0, cart["depth"], C["cart"])
    view.fill(-half, half, y0, y1, C["label"])
    brown, tan = C["brown"], C["tan"]
    x0, x1, z0, z1 = -half + 5.0, half - 5.0, y0 + 5.0, y1 - 14.0
    view.words("VIC 20 GAME CARTRIDGE", 5.4, x0 + 1.0, y1 - 7.4, brown, anchor="lm")
    view.fill(x0, x1, z0, z1, brown, r=2.4)
    view.fill(x0 + 1.1, x1 - 1.1, z0 + 1.1, z1 - 1.1, C["label"], r=1.6)
    view.poly([(x0 + 1.1, z1 - 1.1), (22.0, z1 - 1.1), (17.0, z1 - 7.4), (x0 + 1.1, z1 - 7.4)], tan)
    view.poly([(-14.0, z0 + 1.1), (x1 - 1.1, z0 + 1.1), (x1 - 1.1, z0 + 7.4), (-9.0, z0 + 7.4)], tan)
    for dx, z in ((0.0, z0 + 17.4), (8.0, z0 + 7.6)):           # the two arrows
        a = x0 + 4.0 + dx
        view.poly([(a, z + 2.4), (a + 3.4, z - 2.4), (a + 22.0, z - 2.4), (a + 20.0, z - 6.4), (a + 30.0, z),
                   (a + 20.0, z + 6.4), (a + 22.0, z + 2.4)], brown)
    view.words("ODYSSEY", 12.6, 20.0, (z0 + z1) / 2 + 0.6, brown, font="ariblk.ttf")
    return view


def finger():
    """The edge of its board: green, its contacts gold."""
    f = L.CART["finger"]
    view = View("finger", -f["half"], f["half"], 0.0, f["out"], C["board"])
    for k in range(f["contacts"]):
        x = (k - (f["contacts"] - 1) / 2) * f["pitch"]
        view.fill(x - 1.2, x + 1.2, 0.0, f["out"], C["gold"])
    return view


def print_atlas(out):
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), end("right", 1), end("left", -1), back(), tv_front(), cartridge(), finger()):
        view.place(atlas)
    fronts(atlas)
    front = C["front"]                                          # the case's front, a little greener as the television's is
    strip = View("seams", 0.0, 18.0, 0.0, L.HEIGHT + 2.8, front)
    strip.fill(0.0, 18.0, L.SEAM - 0.5, L.SEAM + 0.5, tone(0.66, front))
    strip.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 17, y - 17, x + 17, y + 17], fill=C[name])
    path = os.path.join(out, "vic20_print.png")
    atlas.save(path, optimize=True)
    print(path)


# ---- For other cards -------------------------------------------------------------------------------------------------

def cbm_logo(reg, x, y, s, fill, cut):
    """Commodore's mark, s across, its middle at (x, y): the C, and its two flags."""
    layer = reg.layer()
    d = ImageDraw.Draw(layer)
    r0, r1 = 0.5 * s, 0.29 * s
    d.ellipse(reg.box(x - r0, y - r0, x + r0, y + r0), fill=fill + (255,))
    d.ellipse(reg.box(x - r1, y - r1, x + r1, y + r1), fill=cut + (255,))
    d.rectangle(reg.box(x, y - 0.23 * s, x + r0 + 1, y + 0.23 * s), fill=cut + (255,))
    reg.over(layer)
    for top, bottom in ((-0.21 * s, -0.03 * s), (0.03 * s, 0.21 * s)):
        reg.poly([(x + 0.06 * s, y + top), (x + 0.5 * s, y + top), (x + 0.5 * s - (bottom - top), y + bottom),
                  (x + 0.06 * s, y + bottom)], fill)


FONT = ImageFont.truetype(FONTS + "consolab.ttf", 10)


def chars(img, col, row, text, ink, scale=1):
    """Text in the VIC's character cells, 8 x 8 pixels each (times scale)."""
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    f = FONT if scale == 1 else ImageFont.truetype(FONTS + "consolab.ttf", 10 * scale)
    for k, ch in enumerate(text):
        d.text(((col + k * scale) * 8 + 4 * scale, row * 8 + 4 * scale), ch, font=f, fill=ink, anchor="mm")


def main(out):
    os.makedirs(out, exist_ok=True)
    print_atlas(out)
    path = os.path.join(out, "vic20_screen.png")
    boot_glass().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
