"""The IBM PC card's printing, for the console theme's IBM PC model (pc.py). pc_layout.py has the measurements.

Two images:

- pc_print.png: the unit's front (the badge, the vents), a drive's front, the unit's back, the power switch, the keyboard from above
  with its legends, the display's controls and surround, its top, side and back, its two knobs, a disk (a made-up game,
  tools/made-up-games) and swatches for the plain colours. The vents and joints are printed: cut, lines so thin break into dots in
  the grid.
- pc_screen.png: the glass: DOS's prompt under a disk's directory, the still of the model's `video` material and the first frame of
  its video (pc_screens.py draws it).

The badges' lettering is pc_lettering.svg, from a public domain drawing of the badge; the keys' legends are Arial, set where an
overhead photograph has them. Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system
Python (Pillow, numpy, scipy):

    python tools/console-models/pc_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_layout as L  # noqa: E402
import pc_screens as S  # noqa: E402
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

    def words(self, text, size, a, b, colour, anchor="m", face="arial.ttf", squash=1.0):
        """Words, their capitals size millimetres high, squash their width over the type's own."""
        font = ImageFont.truetype(FONTS + face, max(6, round(size * self.sy / 0.72)))
        x0, y0, x1, y1 = font.getbbox(text)
        cap0, cap1 = font.getbbox("H")[1::2]
        mask = Image.new("L", (x1 - x0 + 8, max(y1, cap1) + 8), 0)
        ImageDraw.Draw(mask).text((4 - x0, 4), text, font=font, fill=255)
        mask = mask.resize((max(1, round(mask.width * squash * self.sx / self.sy)), mask.height), Image.LANCZOS)
        x, y = self.p(*self.at(a, b))
        x -= {"l": 4, "m": mask.width / 2, "r": mask.width - 4}[anchor]
        self.img.paste(colour + (255,), (round(x), round(y - 4 - (cap0 + cap1) / 2)), mask)

    def loops(self, name, a0, top, wide, colour):
        """Lettering from pc_lettering.svg, whose unit is a badge's width."""
        mask = loops_mask(self.img.size, lambda x, y: self.p(*self.at(a0 + x * wide, top - y * wide)), L.lettering(name))
        self.img.paste(colour + (255,), (0, 0), mask)

    def badge(self, a0, a1, b0, b1, third=None):
        """An IBM badge: brushed metal with a thin dark edge, IBM's bars and the words under them."""
        wide, steel = a1 - a0, C["steel"]
        self.fill(a0 - 0.4, a1 + 0.4, b0 - 0.4, b1 + 0.4, tone(0.62, steel))
        steps = 24
        for k in range(steps):
            u = k / steps
            self.fill(a0 + wide * u, a0 + wide * (u + 1 / steps), b0, b1, tone(1.1 - 0.16 * u, steel))
        inner, left, top = wide * 0.98, a0 + wide * 0.01, b1 - wide * 0.01
        self.loops("ibm", left, top, inner, C["ink"])
        rise = 0.0 if third is None else 0.17 * wide
        for name in ("personal", "computer"):
            self.loops(name, left, top + rise, inner, C["ink"])
        if third:
            self.words(third, wide * 0.085, a0 + wide * 0.06, b0 + wide * 0.09, C["ink"], "l", "BOD_I.TTF", 1.15)


# ---- The unit --------------------------------------------------------------------------------------------------------

def front():
    view = View("front", L.FRONT_BOX, "case")
    view.badge(*L.BADGE)
    v = L.VENTS
    (x0, x1), (z0, z1), half = v["x"], v["z"], v["wide"] / 2
    for k in range(v["count"]):
        x = x0 + (x1 - x0) * k / (v["count"] - 1)
        view.fill(x - half - 0.4, x + half + 0.5, z0 - 0.6, z1 + 0.3, view.tone(1.08), r=half)
        view.fill(x - half, x + half, z0, z1, (38, 37, 34), r=half)
    return view


def drive():
    """A drive's front: its slot, the name pressed into it. a from the drive's left side."""
    view = View("drive", L.DRIVE_BOX, "drive")
    d = L.DRIVE
    a0, a1, z0, z1 = d["slot"]
    view.fill(a0, a1, z0 - 1.5, z1 + 1.0, C["drive_dark"])
    a0, a1, z0, z1 = d["logo"]
    view.fill(a0 - 1.5, a1 + 1.5, z0 - 1.5, z1 + 1.5, view.tone(0.8))
    view.loops("ibm", a0 - 0.5, z1 + 1.5, 21.0, view.tone(1.45))
    a0, a1 = d["scoop"]
    foot, top = d["scoop_z"]
    view.frame(a0 - 0.4, a1 + 0.4, foot, top + 0.6, view.tone(0.5), 0.8)
    view.path([(a0, foot - 0.5), (a1, foot - 0.5)], view.tone(1.7), 0.7)
    return view


def switch():
    """The power switch's plate, on the unit's right side: a is y, back from the front."""
    view = View("switch", L.SWITCH_BOX, "black")
    view.frame(359.0, 410.0, 36.5, 82.5, view.tone(2.2), 0.6)
    view.fill(364.0, 394.0, 41.5, 77.5, C["drive_dark"], r=1.0)
    white = (212, 212, 206)
    view.fill(401.0, 402.4, 61.5, 69.5, white)
    view.dot(401.7, 49.5, 4.0, white)
    view.dot(401.7, 49.5, 2.7, C["black"])
    return view


def back():
    """The unit's black back plate, from behind."""
    view = View("back", L.BACK_BOX, "back")
    a = lambda px: (px - 365.0) / 1263.0 * 500.0  # noqa: E731  (the photograph's pixels)
    z = lambda py: 135.3 - (py - 803.0) / 333.0 * 123.3  # noqa: E731
    box = lambda x0, y0, x1, y1, colour, r=0.0: view.fill(a(x0), a(x1), z(y1), z(y0), colour, r)  # noqa: E731
    silver, pale = (150, 148, 138), (176, 172, 150)
    view.badge(a(386), a(386) + 25.0, z(858) - 25.0, z(858))
    box(532, 878, 664, 978, pale)
    box(480, 1010, 736, 1090, silver, 9.0)
    for x0, x1 in ((524, 606), (642, 716)):
        box(x0, 1018, x1, 1082, C["drive_dark"], 1.5)
    view.dot(a(862), z(964), 36.0, C["drive_dark"])
    for k in range(-5, 6):
        half = math.sqrt(33.0 ** 2 - (6.0 * k) ** 2)
        view.path([(a(862) - half, z(964) + 6.0 * k), (a(862) + half, z(964) + 6.0 * k)], silver, 2.6)
    view.dot(a(1136), z(972), 11.0, view.tone(1.8))
    for x0 in (1230, 1294, 1358, 1424, 1488):
        box(x0, 866, x0 + 40, 1084, view.tone(1.9))
    box(1570, 860, 1600, 1080, (190, 190, 184))
    for x, y in ((380, 820), (1612, 820), (380, 1116), (1612, 1116), (770, 828), (770, 1112)):
        view.dot(a(x), z(y), 2.6, silver)
    return view


# ---- The keyboard ----------------------------------------------------------------------------------------------------

ARROWS = {"↑": 90, "↓": 270, "←": 180, "→": 0}


def arrow(view, a, b, degrees, size, ink, bar=False):
    s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
    turn = lambda u, v: (a + size * (u * c - v * s), b + size * (u * s + v * c))  # noqa: E731
    view.path([turn(-1.0, 0.0), turn(0.6, 0.0)], ink, 0.42)
    view.shape([turn(1.0, 0.0), turn(0.25, 0.36), turn(0.25, -0.36)], ink)
    if bar:
        view.path([turn(1.1, 0.45), turn(1.1, -0.45)], ink, 0.42)


def symbol(view, name, words, middle, top):
    """The arrows on Tab, Shift, Backspace and Enter; whether the key has one. top: its top's back edge."""
    ink = C["ink"]
    if name == "tab":
        arrow(view, middle, top - 3.6, 180, 2.8, ink, bar=True)
        arrow(view, middle, top - 8.6, 0, 2.8, ink, bar=True)
    elif words == ("⇧",):
        outline = [(-1.1, -2.6), (-1.1, 0.2), (-2.7, 0.2), (0.0, 3.0), (2.7, 0.2), (1.1, 0.2), (1.1, -2.6), (-1.1, -2.6)]
        view.path([(middle + u, top - 5.6 + v) for u, v in outline], ink, 0.45)
    elif name == "back":
        arrow(view, middle, top - 5.0, 180, 3.0, ink)
    elif name == "enter":
        view.path([(middle + 2.8, top - 3.0), (middle + 2.8, top - 5.6), (middle - 1.0, top - 5.6)], ink, 0.42)
        view.shape([(middle - 3.0, top - 5.6), (middle - 0.8, top - 4.4), (middle - 0.8, top - 6.8)], ink)
    else:
        return False
    return True


def legends(view, key):
    """A key's legends where the photograph has them: at the top's left, a letter larger than a word."""
    name, words, _, _, _, _, _, _, front = key
    a0, a1, b0, b1 = L.cap(key)
    ink, left, middle = C["ink"], a0 + 1.6, (a0 + a1) / 2
    if name == "enter":
        b1 += 8.0
    if symbol(view, name, words, middle, b1):
        return
    if front:
        view.words(front, 1.9, middle, b0 + 1.6, ink, face="arialbi.ttf")
    single = bool(words) and len(words[0]) == 1
    if single and len(words) == 2 and words[1] in ARROWS:
        view.words(words[0], 3.0, left, b1 - 3.2, ink, "l")
        arrow(view, middle, b1 - 8.6, ARROWS[words[1]], 1.8, ink)
    elif single and len(words) == 2 and len(words[1]) > 1:       # the keypad's
        view.words(words[0], 3.0, left, b1 - 3.2, ink, "l")
        view.words(words[1], 2.0, middle + 0.6, b1 - 8.6, ink, squash=0.95)
    elif single and len(words) == 2:
        view.words(words[0], 2.6, left, b1 - 3.2, ink, "l")
        view.words(words[1], 2.8, left, b1 - 8.8, ink, "l")
    elif single and words[0].isalnum():
        view.words(words[0], 3.1, left, b1 - 3.2, ink, "l")
    elif single:
        view.words(words[0], 2.8, middle, b1 - 5.0, ink)
    elif len(words) == 1:
        view.words(words[0], 2.0, left - 0.4, b1 - 3.4, ink, "l", squash=0.95)
    else:
        for k, word in enumerate(words):
            view.words(word, 2.0, middle, b1 - 3.4 - 3.4 * k, ink, squash=0.95)


def keyboard():
    """The keyboard from above, a across and b back from its front. The keys' tops are flat in it, their edges a little lighter."""
    view = View("keys", L.KEYS_BOX, "keyboard")
    functions, others, front, back = L.WELLS
    for x0, x1 in (functions, others):
        view.fill(x0 - 1.2, x1 + 1.2, front - 1.4, back + 1.0, view.tone(0.86), r=1.6)
        view.fill(x0, x1, front, back, C["well"])
    for key in L.keys():
        a0, a1, b0, b1 = L.cap(key)
        if key[0] == "enter":
            b0, b1 = b0 + 8.0, b1 + 8.0
        colour = C[key[6]]
        x0, x1 = key[2], key[3]
        y0, y1 = L.ROW_Y[key[5]] - L.U / 2, L.ROW_Y[key[4]] + L.U / 2
        view.fill(x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, tone(0.9, colour))
        view.fill(a0 - 0.5, a1 + 0.5, b0 - 0.5, b1 + 0.5, colour, r=1.2)
        for k in range(8):                                # the tops are hollow: their middles a little darker
            view.fill(a0 + 0.7 + 0.35 * k, a1 - 0.7 - 0.35 * k, b0 + 0.8 + 0.4 * k, b1 - 0.6 - 0.1 * k, tone(1.0 - 0.005 * k, colour), r=2.0)
        legends(view, key)
    view.badge(*L.KEYBOARD_BADGE[:2], L.KEYBOARD_BADGE[2], L.KEYBOARD_BADGE[3])
    return view


# ---- The display -----------------------------------------------------------------------------------------------------

def display():
    """Inside the display's opening: the surround that runs in to the tube, and the controls' panel."""
    view = View("display", L.DISPLAY_BOX, "surround")
    x0, x1, z0, z1, _ = L.OPENING
    cx, cz, w, h = L.TUBE["mouth"]
    gx, gz, gw, gh = L.TUBE["glass"]
    out = (cx - w / 2, cx + w / 2, cz - h / 2, cz + h / 2)
    glass = (gx - gw / 2 - 3.0, gx + gw / 2 + 3.0, gz - gh / 2 - 3.0, gz + gh / 2 + 3.0)
    view.fill(x0 - 2.0, x1 + 2.0, z0 - 2.0, z1 + 2.0, C["strip"])
    view.fill(*out, view.ground)
    (a0, a1, b0, b1), (c0, c1, d0, d1) = out, glass
    view.shape([(a0, b1), (a1, b1), (c1, d1), (c0, d1)], view.tone(0.78))        # it faces down, in the front's shadow
    view.shape([(a0, b0), (a1, b0), (c1, d0), (c0, d0)], view.tone(1.16))
    view.shape([(a0, b0), (a0, b1), (c0, d1), (c0, d0)], view.tone(0.92))
    view.shape([(a1, b0), (a1, b1), (c1, d1), (c1, d0)], view.tone(1.0))
    x = L.PANEL["x"]
    view.path([(x, z0), (x, z1)], tone(0.72, C["strip"]), 1.0)
    view.path([(x + 1.0, z0), (x + 1.0, z1)], tone(1.08, C["strip"]), 0.8)
    a0, a1, b0, b1 = L.DISPLAY_BADGE
    view.badge(a0, a1, b0, b1, third="Display")
    for z in L.KNOBS["z"]:
        for k in range(6):
            view.dot(L.KNOBS["x"], z - 3.0 + 0.4 * k, 11.0 - 0.4 * k, tone(0.94 - 0.03 * k, C["strip"]))
    return view


def knob(name):
    view = View(name, L.KNOB_BOX, "cap")
    white = (214, 214, 208)
    if name == "contrast":
        view.dot(0.0, 0.0, 4.9, white)
        view.dot(0.0, 0.0, 4.2, C["cap"])
        view.shape([(4.2 * math.sin(math.radians(v)), 4.2 * math.cos(math.radians(v))) for v in range(0, 181, 12)], white)
    else:
        view.dot(0.0, 0.0, 3.5, white)
        view.dot(0.0, 0.0, 2.9, C["cap"])
        for k in range(8):
            s, c = math.sin(math.pi * k / 4), math.cos(math.pi * k / 4)
            view.path([(4.2 * c, 4.2 * s), (5.7 * c, 5.7 * s)], white, 0.6)
    return view


def display_top():
    """The display from above: x across, y back: its vents, a field of short slots."""
    view = View("display_top", L.DISPLAY_TOP_BOX, "display_top")
    view.fill(86.0, 290.0, 120.0, 232.0, view.tone(0.94), r=2.0)
    for row in range(14):
        for k in range(25):
            a, b = 92.0 + 8.0 * k, 126.0 + 7.7 * row
            view.fill(a - 1.1, a + 1.1, b - 2.2, b + 2.2, view.tone(0.7), r=1.0)
    return view


def display_side():
    """The display's side: y back from its foot's front, z up: the joint behind the front."""
    view = View("display_side", L.DISPLAY_SIDE_BOX, "display_side")
    d = L.DISPLAY
    joint = lambda at: [(d["seam"] + at + d["lean"] * z, z) for z in (0.0, d["high"])]  # noqa: E731
    view.path(joint(0.0), view.tone(0.66), 1.3)
    view.path(joint(1.4), view.tone(1.05), 1.0)
    return view


def display_back():
    """The display from behind."""
    view = View("display_back", L.DISPLAY_BOX, "display_side")
    view.badge(29.0, 54.0, 197.0, 222.0)
    view.frame(150.0, 206.0, 96.0, 152.0, view.tone(0.85), 0.8)
    view.fill(152.0, 204.0, 124.0, 150.0, (178, 178, 172))
    return view


# ---- The disk --------------------------------------------------------------------------------------------------------

def disk(made_up):
    """The disk from above: b back from its outer edge, where its label is, which reads from behind the drive."""
    view = View("disk", L.DISK_BOX, "disk")
    middle = L.DISK["size"] / 2
    view.dot(middle, middle, 20.0, tone(1.7, C["disk"]))
    view.dot(middle, middle, 17.6, C["hub"])
    view.dot(middle, middle, 16.0, (196, 196, 192))
    view.dot(middle, middle, 14.4, C["hub"])
    view.fill(middle - 6.0, middle + 6.0, 94.0, 128.0, C["hub"], r=6.0)
    view.fill(14.0, 119.0, 5.0, 40.0, C["label"], r=2.0)
    game = screens_print.made_up(*L.GAME, made_up)
    logo = game.logo.convert("RGBA")
    logo = logo.crop(logo.getbbox())
    ink = Image.new("RGBA", logo.size, (60, 34, 30, 255))
    ink.putalpha(logo.getchannel("A"))
    k = min(92.0 * view.sx / logo.width, 28.0 * view.sy / logo.height)
    ink = ink.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS).rotate(180)
    x, y = view.p(*view.at(middle, 22.5))
    view.img.alpha_composite(ink, (round(x - ink.width / 2), round(y - ink.height / 2)))
    return view


def main():
    made_up, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    img = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (front(), drive(), switch(), back(), keyboard(), display(), knob("contrast"), knob("brightness"), display_top(), display_side(),
                 display_back(), disk(made_up)):
        view.paste(img)
    draw = ImageDraw.Draw(img)
    for name, (x, y) in L.SWATCHES.items():
        draw.rectangle([x - 24, y - 24, x + 23, y + 23], fill=C[name])
    img.save(os.path.join(out, "pc_print.png"))
    S.frame(0).save(os.path.join(out, "pc_screen.png"))
    print("pc_print.png, pc_screen.png")


if __name__ == "__main__":
    main()
