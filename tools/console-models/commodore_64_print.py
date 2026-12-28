"""The Commodore 64 card's printing and screens, for the console theme's Commodore 64 model (commodore_64.py); its video
(commodore_64_video.py) draws its frames with the screens here. commodore_64_layout.py has the measurements and where
each part is in the atlas.

Writes two images into a folder:
- c64_print.png: the computer seen from above (the grooves and their slits, the badge, the POWER plate, the line round
  the keyboard, the wells, each key's top with its legend), each key's front with its legend, its two ends, its back and
  a strip with its seam; the 1541's front, top, sides and back; the floppy's two sides (a made-up game's label on its
  top); the 1702's front under its head, its top, its sides and the plate on its back; swatches. The words and legends
  are the real ones (commodore_64_lettering.svg); the 1702's small ones are Arial.
- c64_screen.png: the glass showing the C64's start-up screen, the `video` material's texture: the video's first frame.

The screens are the C64's: its 16 colours, its 40 x 25 characters of 8 x 8 pixels (a character set drawn here in the
C64's manner, two pixels wide upright and one across), the paper in its border, at twice the size on the 1702's glass.
The loading picture is the game's key art in multicolour's wide pixels, at most four colours to a character cell; the
game itself is drawn here, a submarine in a sea that scrolls. The game, Deep Fathom, is made up (tools/made-up-games).
Make its library first (its README), then run with the system Python (Pillow):

    python tools/console-models/commodore_64_print.py artifacts/made-up-games <out folder>
"""

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
RAINBOW = [rgb(value) for value in L.RAINBOW]
INK = C["ink"]


def tone(k, colour):
    return tuple(min(255, round(v * k)) for v in colour)


class View(Region):
    """A region of the model's faces, drawn in millimetres: (x, y) from its left and its top edge, less x0 and y0; with
    up, y counts upwards from its foot."""

    def __init__(self, name, x0, x1, y0, y1, ground, up=True):
        super().__init__(L.REGIONS[name] if isinstance(name, str) else name, x1 - x0, y1 - y0, ground)
        self.at = lambda x, y: (x - x0, (y1 - y) if up else (y - y0))

    def poly(self, points, fill):
        super().poly([self.at(*p) for p in points], fill)

    def fill(self, x0, x1, y0, y1, colour, r=0.0):
        (ax, ay), (bx, by) = self.at(x0, y0), self.at(x1, y1)
        self.rect_(min(ax, bx), min(ay, by), max(ax, bx), max(ay, by), colour, r=r)

    def pill(self, x0, x1, y, h, colour):
        self.fill(x0, x1, y - h / 2, y + h / 2, colour, r=h / 2)

    def disc(self, x, y, r, colour):
        self.circle(*self.at(x, y), r, colour)

    def words(self, text, size, x, y, colour, font="arialbd.ttf", anchor="mm"):
        self.text(text, font, size, *self.at(x, y), colour, anchor=anchor)

    def ink(self, name, colour, place):
        """One of the traced words, a counter taking away from its letter: place(x, down) stands its points here."""
        loops = [[self.p(*self.at(*place(*q))) for q in loop] for loop in L.outlines(name)]
        xs, ys = [p[0] for loop in loops for p in loop], [p[1] for loop in loops for p in loop]
        x0, y0 = math.floor(min(xs)) - 2, math.floor(min(ys)) - 2
        size = (math.ceil(max(xs)) + 3 - x0, math.ceil(max(ys)) + 3 - y0)
        mask = Image.new("L", size, 0)
        for loop in loops:
            one = Image.new("L", size, 0)
            ImageDraw.Draw(one).polygon([(x - x0, y - y0) for x, y in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.img.paste(colour + (255,), (x0, y0), mask)

    def rainbow(self, x0, x1, y0, y1, thick=0.68):
        """Its five stripes between two heights, red at the top."""
        step = (y1 - y0) / (4 + thick)
        for k, colour in enumerate(RAINBOW):
            self.fill(x0, x1, y1 - k * step - step * thick, y1 - k * step, colour)

    def place(self, atlas):
        self.paste(atlas)
        margin(atlas, self.rect)


# ---- The computer ----------------------------------------------------------------------------------------------------

def key_colour(key):
    return C["fkey"] if key.row != 5 and key.x > 141.0 else C["key"]


def key_top(view, key):
    """A key's top seen from above, with its legend: where the model's planar UVs find them."""
    (sf, hf), (sb, hb) = key.top
    length, middle = math.hypot(sb - sf, hb - hf), key.x + key.w * L.U / 2

    def place(x, down):
        t = down / length
        return middle + x, L.deck_point(sb + (sf - sb) * t, hb + (hf - hb) * t)[0]
    half, colour = key.w * L.U / 2, key_colour(key)
    view.poly([place(-half, -2.6), place(half, -2.6), place(half, length + 2.6), place(-half, length + 2.6)], colour)
    if L.outlines("t_" + key.name):                            # a little smaller, clear of the round edges
        k = 0.84 if key.row == 3 else 0.88
        view.ink("t_" + key.name, INK, lambda x, down: place(0.92 * x, 0.15 + k * down))


def top():
    """The computer from above."""
    case, w = C["case"], L.WIDTH / 2
    view = View("top", -w, w, 0.0, L.DEPTH, case)
    for k, y in enumerate(L.RIBS):
        view.fill(-w, w, y - L.RIB / 2, y + L.RIB / 2, tone(0.7, case))
        view.fill(-w, w, y - L.RIB / 2 - 0.45, y - L.RIB / 2, tone(1.08, case))
        if 0 < k < 5:
            for x0, x1 in L.SLITS:
                view.fill(x0, x1, y - L.RIB * 0.36, y + L.RIB * 0.36, C["dark"])
    y0, y1 = (L.deck_point(s, 0.0)[0] for s in L.PLATE["s"])
    x, r = L.PLATE["x"], L.PLATE["r"]
    view.fill(-x, x, y0, y1, tone(0.8, case), r=r)
    view.fill(-x + 0.8, x - 0.8, y0 + 0.8, y1 - 0.8, case, r=r - 0.8)
    for outline in L.WELLS:
        view.poly([(x, L.deck_point(s, 0.0)[0]) for x, s in outline], C["well"])
    b, p = L.BADGE, L.POWER
    for plate in (b, p):
        x0, x1 = plate["x"]
        view.pill(x0 - 1.5, x1 + 1.5, plate["y"], plate["h"] + 3.0, tone(1.04, case))
        view.pill(x0 - 0.3, x1 + 0.3, plate["y"], plate["h"] + 0.6, tone(0.72, case))
        view.pill(x0, x1, plate["y"], plate["h"], C["badge"])
    middle = sum(b["x"]) / 2
    for word in ("commodore", "sixty_four"):
        view.ink(word, INK, lambda x, down: (middle + x, b["y"] - down))
    view.rainbow(*b["rainbow"], b["y"] - 4.9, b["y"] + 4.6)
    view.ink("power", INK, lambda x, down: (p["word"] + x, p["y"] + 0.4 - down))
    for key in L.keyboard():
        key_top(view, key)
    return view


def fronts(atlas):
    """Each key's front with its legend, its cell a unit's width by FRONT_TALL down from its top's front edge."""
    keys = {key.name: key for key in L.keyboard()}
    for name, rect in L.front_cells().items():
        half = keys[name].w * L.U / 2
        cell = View(rect, -half, half, 0.0, L.FRONT_TALL, key_colour(keys[name]), up=False)
        cell.ink("f_" + name, INK, lambda x, down: (x, down))
        cell.paste(atlas)


def end(name, sign):
    """One of the computer's ends: its grooves' ends and its seam; the right one's sockets, on the plate in its recess."""
    case = C["case"]
    view = View(name, 0.0, L.DEPTH, 0.0, L.HEIGHT + 2.8, case)
    if sign < 0:                                                # seen from its left the front is at the right
        view.at = lambda y, z, at=view.at: at(L.DEPTH - y, z)
    view.fill(0.0, L.DEPTH, L.SEAM - 0.5, L.SEAM + 0.5, tone(0.62, case))
    for y in L.RIBS:
        view.fill(y - L.RIB / 2, y + L.RIB / 2, 67.8, L.HEIGHT + 2.8, tone(0.66, case))
    if sign < 0:
        return view
    (y0, y1), (z0, z1) = L.RECESS["y"], L.RECESS["z"]
    view.fill(y0, y1, z0, z1, C["port"], r=L.RECESS["r"])
    pale = (196, 194, 186)
    for name_, words in (("control1", "CONTROL\nPORT 1"), ("control2", "CONTROL\nPORT 2")):
        a, b = L.PORTS[name_]
        view.poly([(a - 1.6, 21.8), (b + 1.6, 21.8), (b - 0.6, 9.2), (a + 0.6, 9.2)], (62, 62, 60))
        view.poly([(a, 20.6), (b, 20.6), (b - 2.0, 10.4), (a + 2.0, 10.4)], (14, 14, 14))
        for row, count, z in ((0, 5, 17.2), (1, 4, 13.6)):
            for k in range(count):
                view.disc((a + b) / 2 + (k - (count - 1) / 2) * 3.0, z, 0.5, (206, 198, 170))
        for k, word in enumerate(words.split("\n")):
            view.words(word, 2.7, (a + b) / 2, 28.9 - 3.6 * k, pale)
    a, b = L.PORTS["switch"]
    view.words("ON", 2.7, (a + b) / 2, 25.4, pale)
    a, b = L.PORTS["socket"]
    middle, r = (a + b) / 2, (b - a) / 2
    view.disc(middle, 16.4, r + 1.0, (54, 54, 52))
    view.disc(middle, 16.4, r - 0.6, (14, 14, 14))
    view.disc(middle, 16.4, r - 2.4, (38, 38, 38))
    for k in range(7):
        a = math.radians(-40 + 260 * k / 6)
        view.disc(middle + 3.8 * math.cos(a), 16.4 + 3.8 * math.sin(a), 0.7, (8, 8, 8))
    view.words("POWER", 2.7, middle, 29.6, pale)
    return view


def back():
    """The computer's back, seen from behind: its seam and what its openings show."""
    w = L.WIDTH / 2
    view = View("back", -w, w, 0.0, L.HEIGHT + 2.8, C["case"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    view.fill(-w, w, L.SEAM - 0.5, L.SEAM + 0.5, tone(0.62, C["case"]))
    view.fill(58.5, 67.0, 18.0, 27.5, C["dark"])
    for x in (0.0, -27.5):                                      # the serial and the video socket
        view.disc(x, 20.0, 8.4, C["dark"])
        view.fill(x - 8.4, x + 8.4, 20.0, 27.5, C["dark"])
        view.disc(x, 20.4, 6.6, (52, 52, 52))
        view.disc(x, 20.4, 5.4, (18, 18, 18))
        for k in range(6):
            a = math.radians(60 * k)
            view.disc(x + 3.3 * math.cos(a), 20.4 + 3.3 * math.sin(a), 0.6, (70, 70, 68))
    view.disc(40.5, 22.4, 5.0, C["dark"])
    view.disc(40.5, 22.4, 3.6, (170, 166, 156))                 # the aerial's
    view.disc(40.5, 22.4, 1.6, (40, 30, 26))
    return view


# ---- The 1541 and the floppy -----------------------------------------------------------------------------------------

def commodore_mark(view, x, y, s, fill, cut):
    """Commodore's mark, s across, its middle at (x, y): the C, open to the right, and its two flags."""
    view.disc(x, y, 0.5 * s, fill)
    view.disc(x, y, 0.27 * s, cut)
    view.fill(x + 0.04 * s, x + 0.54 * s, y - 0.5 * s, y + 0.5 * s, cut)
    for way in (1, -1):
        view.poly([(x + 0.1 * s, y + way * 0.03 * s), (x + 0.36 * s, y + way * 0.03 * s), (x + 0.54 * s, y + way * 0.22 * s),
                   (x + 0.1 * s, y + way * 0.22 * s)], fill)


def drive_front():
    drive, band = L.DRIVE, L.BAND
    view = View("drive_front", 0.0, drive["width"], 0.0, drive["height"] + 1.0, C["drive"])
    view.fill(0.0, drive["width"], drive["seam"] - 0.5, drive["seam"] + 0.5, tone(0.62, C["drive"]))
    (x0, x1), (z0, z1) = band["x"], band["z"]
    view.fill(x0, x1, z0, z1, C["band"], r=band["r"])
    # The badge's own word, its middle 39 mm along the band and drawn larger.
    view.ink("commodore", INK, lambda x, down: (39.6 + (x + 25.0) * 1.03, 68.4 - down * 1.03))
    view.rainbow(*band["rainbow"], *band["stripes"])
    view.ink("n1541", INK, lambda x, down: (167.0 + x, 68.6 - down))
    bezel = L.BEZEL
    view.fill(*bezel["x"], *bezel["z"], C["bezel"])
    return view


def drive_top():
    drive, g, emblem = L.DRIVE, L.GROOVES, L.EMBLEM
    case = C["drive"]
    view = View("drive_top", 0.0, drive["width"], 0.0, drive["depth"], case)
    y0, y1 = g["y"]
    for k in range(g["count"]):
        y = y0 + (y1 - y0) * k / (g["count"] - 1)
        view.fill(0.0, drive["width"], y - 0.95, y + 0.95, tone(0.74, case))
    (x, y), s = emblem["at"], emblem["size"]
    view.fill(x - s / 2, x + s / 2, y - s / 2, y + s / 2, tone(0.84, case), r=4.0)
    view.fill(x - s / 2 + 0.9, x + s / 2 - 0.9, y - s / 2 + 0.9, y + s / 2 - 0.4, tone(0.97, case), r=3.4)
    commodore_mark(view, x, y, s * 0.68, tone(0.86, case), tone(0.97, case))
    return view


def drive_side():
    """Its right side, the front at the left: the left one is its mirror."""
    drive, g = L.DRIVE, L.GROOVES
    case = C["drive"]
    view = View("drive_side", 0.0, drive["depth"], 0.0, drive["height"] + 1.0, case)
    view.fill(0.0, drive["depth"], drive["seam"] - 0.6, drive["seam"] + 0.6, tone(0.68, case))
    y0, y1 = g["y"]
    for k in range(g["count"]):
        y = y0 + (y1 - y0) * k / (g["count"] - 1)
        view.fill(y - 0.95, y + 0.95, drive["height"] - g["down"], drive["height"] + 1.0, tone(0.72, case))
    return view


def drive_back():
    """Its back, seen from behind: the power switch and its socket, the fuse, the two serial sockets, the labels."""
    drive = L.DRIVE
    w = drive["width"]
    view = View("drive_back", 0.0, w, 0.0, drive["height"] + 1.0, C["drive"])
    view.fill(0.0, w, drive["seam"] - 0.6, drive["seam"] + 0.6, tone(0.68, C["drive"]))
    view.fill(27.0, 38.0, 24.0, 54.0, C["dark"], r=1.0)
    view.fill(52.0, 98.0, 42.0, 82.0, (170, 168, 158))
    view.fill(56.0, 82.0, 16.0, 36.0, C["dark"], r=3.0)
    for x, z, r in ((116.0, 66.0, 8.0), (136.0, 66.0, 8.0), (110.0, 32.0, 10.0)):
        view.disc(x, z, r, C["dark"])
        view.disc(x, z, r * 0.7, (44, 44, 44))
    for x0, x1, z0, z1 in ((8.0, 48.0, 62.0, 84.0), (138.0, 186.0, 32.0, 52.0), (138.0, 186.0, 8.0, 27.0)):
        view.fill(x0, x1, z0, z1, (170, 168, 158))
    return view


def floppy(made_up, under=False):
    """The floppy from above, its leading edge (into the drive) at the top: its black jacket, the hub's ring, the
    head's window and the index hole; on its top, the label along its trailing edge and the write-protect notch."""
    s = L.DISK["size"]
    reg = Region(L.REGIONS["floppy_under" if under else "floppy"], s, s, C["disk"])
    sheen = reg.layer()
    ImageDraw.Draw(sheen).polygon([reg.p(0, s * 0.15), reg.p(s * 0.35, 0), reg.p(s * 0.55, 0), reg.p(0, s * 0.42)],
                                  fill=(255, 255, 255, 12))
    reg.over(sheen)
    cx, cy = s / 2, s / 2
    media = (70, 48, 36)
    reg.circle(cx, cy, 19.0, (214, 210, 200))                  # the hub's ring and its hole
    reg.circle(cx, cy, 14.3, media)
    reg.circle(cx, cy, 13.4, (20, 16, 14))
    hx = cx + (-1 if under else 1) * 19.0
    reg.circle(hx, cy - 12.0, 2.6, media)                      # the index hole
    reg.rect_(cx - 6.5, 6.0, cx + 6.5, cy - 24.0, media, r=6.5)   # the head's window, towards the leading edge
    nx = s - 0.01 if not under else 0.01
    reg.rect_(nx - 3.0, s - 46.0, nx + 3.0, s - 39.0, (44, 40, 36))   # the write-protect notch
    if under:
        return reg
    lw, lh, ly = 104.0, 30.0, s - 35.0                         # the label along the trailing edge
    lx = (s - lw) / 2
    reg.rect_(lx, ly, lx + lw, ly + lh, C["sleeve"], r=1.2)
    stem, system, _ = L.MADE_UP
    cover = Image.open(os.path.join(made_up, "library", "media", system, "covers", stem + ".jpg")).convert("RGB")
    art = ImageOps.fit(cover.crop((round(cover.width * 0.16), 0, cover.width, cover.height)), (300, 230),
                       Image.LANCZOS, centering=(0.5, 0.45))   # past the box's banner at its left
    x0, y0, x1, y1 = reg.box(lx + 1.5, ly + 1.5, lx + 34.0, ly + lh - 1.5)
    reg.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    reg.rect_(lx + 36.0, ly + 2.0, lx + lw - 2.0, ly + 5.0, (20, 92, 150))
    reg.text("DEEP FATHOM", "ariblk.ttf", 6.4, lx + 36.0, ly + 12.2, (18, 40, 70), anchor="lm")
    reg.text("COMMODORE 64  -  DISK 1", "arialbd.ttf", 2.7, lx + 36.0, ly + 19.6, (60, 60, 64), anchor="lm")
    reg.text("Brightmoor  1992", "ariali.ttf", 2.7, lx + 36.0, ly + 24.6, (60, 60, 64), anchor="lm")
    return reg


# ---- The 1702 --------------------------------------------------------------------------------------------------------

def monitor_front():
    """Its front under its head: the strip with the badge, the name and the button, the door and the sockets."""
    m, case = L.MONITOR, C["monitor"]
    view = View("monitor_front", 0.0, m["width"], 0.0, 66.0, case)
    dark = (52, 47, 43)
    b = m["badge"]
    (x0, x1), (z0, z1) = b["x"], b["z"]
    view.fill(x0, x1, z0, z1, (74, 67, 58))
    view.ink("commodore", INK, lambda x, down: (x0 + 35.0 + (x + 25.0) * 0.99, 53.8 - down * 0.99))
    view.rainbow(*b["rainbow"], 46.9, 60.4)
    view.fill(*b["window"], z0, z1, (16, 14, 13))
    x = sum(b["window"]) / 2
    view.fill(x - 2.1, x + 2.1, 54.6, 56.4, C["green"])        # its light, lit
    view.words("POWER", 2.0, x, 49.4, (196, 190, 176))
    (x0, x1), (z0, z1) = m["plate"]["x"], m["plate"]["z"]
    view.fill(x0, x1, z0, z1, tone(0.78, case))
    view.fill(x0 + 0.7, x1, z0, z1 - 0.7, tone(1.04, case))
    for k, words in enumerate(("VIDEO MONITOR", "MODEL  1702")):
        view.words(words, 3.6, x0 + 4.8, 55.4 - 4.6 * k, dark, anchor="lm")
    view.words("POWER", 2.6, 352.5, 42.4, dark, font="arial.ttf")
    d1 = m["door"]["x"][1]
    view.fill(d1, d1 + 0.9, 11.0, 37.8, tone(0.72, case))
    view.fill(0.0, m["width"], 37.4, 38.5, tone(0.72, case))
    for (x, z), words, ring in zip(m["jacks"], ("VIDEO", "AUDIO"), ((222, 190, 60), (226, 226, 220))):
        view.disc(x, z, 7.6, tone(0.7, case))
        view.disc(x, z, 7.0, (22, 20, 18))
        view.disc(x, z, 4.4, ring)
        view.disc(x, z, 2.4, (26, 24, 22))
        view.words(words, 2.7, x, 16.0, dark, font="arial.ttf")
    return view


def monitor_top():
    """Its top from above: the head's joint and the grooves along its raised lid."""
    m, case = L.MONITOR, C["monitor"]
    view = View("monitor_top", 0.0, m["width"], 0.0, 230.0, case)
    view.fill(0.0, m["width"], m["joint"] - 0.5, m["joint"] + 0.5, tone(0.8, case))
    lid = m["lid"]
    (x0, x1), (y0, y1) = lid["x"], lid["y"]
    for k in range(lid["ribs"]):
        y = y0 + 12.0 + (y1 - y0 - 20.0) * k / (lid["ribs"] - 1)
        view.fill(x0 + 13.0, x1 - 13.0, y - 1.5, y + 1.5, tone(0.76, case))
    return view


def monitor_side():
    """Its right side, the front at the left: its grooves and the hand hold with its slits; the left is its mirror."""
    m, case = L.MONITOR, C["monitor"]
    y0, y1 = m["joint"], m["back"]
    view = View("monitor_side", y0, y1, 0.0, m["height"], case)
    s = m["side"]
    (z0, z1), count = s["ribs"], s["count"]
    for k in range(count + 1):
        z = z0 + (z1 - z0) * k / count
        view.fill(y0, y1, z - 0.7, z + 0.7, tone(0.74, case))
    a, b, low, high = s["hold"]
    view.fill(a, b, low, high, tone(0.8, case))
    view.poly([(b - 6.0, low), (b, low), (b, high), (b - 28.0, high)], tone(0.62, case))
    for row in range(6):
        z = low + 4.0 + row * 5.2
        for k in range(4):
            y = a + 2.0 + 13.0 * k
            view.fill(y, y + 11.0, z, z + 2.0, C["dark"])
    return view


def monitor_back():
    """The black plate on its back, its words left out."""
    view = View("monitor_back", 0.0, 160.0, 0.0, 120.0, (16, 16, 16))
    view.rect_(2.0, 2.0, 158.0, 118.0, None, outline=(120, 118, 112), width=0.6, r=3.0)
    view.words("commodore", 10.0, 80.0, 100.0, (206, 204, 198))
    view.words("MODEL NO. 1702", 7.0, 80.0, 86.0, (206, 204, 198))
    return view


def print_atlas(made_up, out):
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for view in (top(), end("right", 1), end("left", -1), back(), drive_front(), drive_top(), drive_side(), drive_back(),
                 monitor_front(), monitor_top(), monitor_side(), monitor_back()):
        view.place(atlas)
    fronts(atlas)
    for reg in (floppy(made_up), floppy(made_up, under=True)):
        reg.paste(atlas)
        margin(atlas, reg.rect)
    strip = View("seams", 0.0, 18.0, 0.0, L.HEIGHT + 2.8, C["case"])   # up the case: its front's seam
    strip.fill(0.0, 18.0, L.SEAM - 0.5, L.SEAM + 0.5, tone(0.62, C["case"]))
    strip.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 17, y - 17, x + 17, y + 17], fill=C[name])
    path = os.path.join(out, "c64_print.png")
    atlas.save(path, optimize=True)
    print(path)


# ---- The screens -----------------------------------------------------------------------------------------------------
# The C64's 16 colours (VICE's, after Pepto's measurements of the VIC-II).

PALETTE = ["#000000", "#FFFFFF", "#68372B", "#70A4B2", "#6F3D86", "#588D43", "#352879", "#B8C76F",
           "#6F4F25", "#433900", "#9A6759", "#444444", "#6C6C6C", "#9AD284", "#6C5EB5", "#959595"]
(BLACK, WHITE_, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW, ORANGE, BROWN, PINK, DARK_GREY, GREY, LIGHT_GREEN,
 LIGHT_BLUE, LIGHT_GREY) = range(16)
FLAT = [c for h in PALETTE for c in rgb(h)] + [0] * (768 - 48)

# A character set in the C64's manner, 8 x 8: upright strokes two pixels wide, the rest one.
GLYPHS = {
    "A": ["...##...", "..####..", ".##..##.", ".######.", ".##..##.", ".##..##.", ".##..##."],
    "B": [".#####..", ".##..##.", ".##..##.", ".#####..", ".##..##.", ".##..##.", ".#####.."],
    "C": ["..####..", ".##..##.", ".##.....", ".##.....", ".##.....", ".##..##.", "..####.."],
    "D": [".####...", ".##.##..", ".##..##.", ".##..##.", ".##..##.", ".##.##..", ".####..."],
    "E": [".######.", ".##.....", ".##.....", ".####...", ".##.....", ".##.....", ".######."],
    "F": [".######.", ".##.....", ".##.....", ".####...", ".##.....", ".##.....", ".##....."],
    "G": ["..####..", ".##..##.", ".##.....", ".##.###.", ".##..##.", ".##..##.", "..####.."],
    "H": [".##..##.", ".##..##.", ".##..##.", ".######.", ".##..##.", ".##..##.", ".##..##."],
    "I": ["..####..", "...##...", "...##...", "...##...", "...##...", "...##...", "..####.."],
    "J": ["...####.", "....##..", "....##..", "....##..", "....##..", ".##.##..", "..###..."],
    "K": [".##..##.", ".##.##..", ".####...", ".###....", ".####...", ".##.##..", ".##..##."],
    "L": [".##.....", ".##.....", ".##.....", ".##.....", ".##.....", ".##.....", ".######."],
    "M": [".##...##", ".###.###", ".#######", ".##.#.##", ".##...##", ".##...##", ".##...##"],
    "N": [".##..##.", ".###.##.", ".######.", ".######.", ".##.###.", ".##..##.", ".##..##."],
    "O": ["..####..", ".##..##.", ".##..##.", ".##..##.", ".##..##.", ".##..##.", "..####.."],
    "P": [".#####..", ".##..##.", ".##..##.", ".#####..", ".##.....", ".##.....", ".##....."],
    "Q": ["..####..", ".##..##.", ".##..##.", ".##..##.", ".##..##.", "..####..", "....###."],
    "R": [".#####..", ".##..##.", ".##..##.", ".#####..", ".####...", ".##.##..", ".##..##."],
    "S": ["..####..", ".##..##.", ".##.....", "..####..", ".....##.", ".##..##.", "..####.."],
    "T": [".######.", "...##...", "...##...", "...##...", "...##...", "...##...", "...##..."],
    "U": [".##..##.", ".##..##.", ".##..##.", ".##..##.", ".##..##.", ".##..##.", "..####.."],
    "V": [".##..##.", ".##..##.", ".##..##.", ".##..##.", ".##..##.", "..####..", "...##..."],
    "W": [".##...##", ".##...##", ".##...##", ".##.#.##", ".#######", ".###.###", ".##...##"],
    "X": [".##..##.", ".##..##.", "..####..", "...##...", "..####..", ".##..##.", ".##..##."],
    "Y": [".##..##.", ".##..##.", ".##..##.", "..####..", "...##...", "...##...", "...##..."],
    "Z": [".######.", ".....##.", "....##..", "...##...", "..##....", ".##.....", ".######."],
    "0": ["..####..", ".##..##.", ".##.###.", ".###.##.", ".##..##.", ".##..##.", "..####.."],
    "1": ["...##...", "...##...", "..###...", "...##...", "...##...", "...##...", ".######."],
    "2": ["..####..", ".##..##.", ".....##.", "....##..", "..##....", ".##.....", ".######."],
    "3": ["..####..", ".##..##.", ".....##.", "...###..", ".....##.", ".##..##.", "..####.."],
    "4": [".....##.", "....###.", "...####.", ".##..##.", ".#######", ".....##.", ".....##."],
    "5": [".######.", ".##.....", ".#####..", ".....##.", ".....##.", ".##..##.", "..####.."],
    "6": ["..####..", ".##..##.", ".##.....", ".#####..", ".##..##.", ".##..##.", "..####.."],
    "7": [".######.", ".##..##.", "....##..", "...##...", "...##...", "...##...", "...##..."],
    "8": ["..####..", ".##..##.", ".##..##.", "..####..", ".##..##.", ".##..##.", "..####.."],
    "9": ["..####..", ".##..##.", ".##..##.", "..#####.", ".....##.", ".##..##.", "..####.."],
    "*": ["........", ".##..##.", "..####..", "########", "..####..", ".##..##.", "........"],
    '"': [".##..##.", ".##..##.", ".##..##.", "........", "........", "........", "........"],
    ".": ["........", "........", "........", "........", "........", "...##...", "...##..."],
    ",": ["........", "........", "........", "........", "........", "...##...", "...##...", "..##...."],
    ":": ["........", "........", "...##...", "........", "........", "...##...", "........"],
    "-": ["........", "........", "........", ".######.", "........", "........", "........"],
    "!": ["...##...", "...##...", "...##...", "...##...", "........", "........", "...##..."],
    "(": ["....##..", "...##...", "..##....", "..##....", "..##....", "...##...", "....##.."],
    ")": ["..##....", "...##...", "....##..", "....##..", "....##..", "...##...", "..##...."],
}
_MASKS = {}


def glyph(ch):
    """A character's 8 x 8 mask."""
    if ch not in _MASKS:
        mask = Image.new("L", (8, 8), 0)
        for y, row in enumerate(GLYPHS.get(ch, [])):
            for x, bit in enumerate(row):
                if bit == "#":
                    mask.putpixel((x, y), 255)
        _MASKS[ch] = mask
    return _MASKS[ch]


def paper(colour, size=(320, 200)):
    img = Image.new("P", size, colour)
    img.putpalette(FLAT)
    return img


def chars(img, col, row, text, ink, background=None):
    """Text in character cells, from (col, row): ink, on background if given."""
    for k, ch in enumerate(text):
        x, y = (col + k) * 8, row * 8
        if background is not None:
            img.paste(background, (x, y, x + 8, y + 8))
        img.paste(ink, (x, y, x + 8, y + 8), glyph(ch))


BOOT = ["", "    **** COMMODORE 64 BASIC V2 ****", "", " 64K RAM SYSTEM  38911 BASIC BYTES FREE", "", "READY."]


def text_screen(lines, cursor=None):
    """The C64's text screen: lines from the top in light blue on blue, the cursor (a solid block) at (col, row) if
    given; with its light blue border."""
    img = paper(BLUE)
    for row, line in enumerate(lines):
        chars(img, 0, row, line, LIGHT_BLUE)
    if cursor is not None:
        col, row = cursor
        img.paste(LIGHT_BLUE, (col * 8, row * 8, col * 8 + 8, row * 8 + 8))
    return img, LIGHT_BLUE


def frame(picture, border):
    """The C64's whole picture: the paper in its border, a colour or one for each of its 272 lines."""
    img = paper(BLACK, L.FRAME_PX)
    if isinstance(border, int):
        img.paste(border, (0, 0) + L.FRAME_PX)
    else:
        d = ImageDraw.Draw(img)
        for y, colour in enumerate(border):
            d.line([(0, y), (L.FRAME_PX[0] - 1, y)], fill=colour)
    if picture is not None:
        img.paste(picture, L.PAPER_AT)
    return img


# ---- The loading picture and the title -------------------------------------------------------------------------------

def nearest(colour, indices):
    r, g, b = colour
    return min(indices, key=lambda i: (rgb(PALETTE[i])[0] - r) ** 2 * 3 + (rgb(PALETTE[i])[1] - g) ** 2 * 4
               + (rgb(PALETTE[i])[2] - b) ** 2 * 2)


def multicolour(img, background=BLACK):
    """A picture in multicolour bitmap mode: 160 x 200 wide pixels from img (cropped to the screen's shape), each
    character cell of 4 x 8 in the background colour and at most three others; doubled to 320 x 200."""
    small = ImageOps.fit(img.convert("RGB"), (320, 200), Image.LANCZOS).resize((160, 200), Image.LANCZOS)
    small = ImageEnhance.Color(ImageEnhance.Contrast(small).enhance(1.15)).enhance(1.25)   # as an artist's would
    pal = Image.new("P", (1, 1))
    flat = FLAT[:48]
    pal.putpalette(flat + flat[:3] * 240)                  # the rest black, which the quantiser may pick: index 0
    dithered = small.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG)
    src = small.load()
    out = paper(background, (160, 200))
    px, dx = out.load(), dithered.load()
    for y in range(200):
        for x in range(160):
            if dx[x, y] > 15:
                dx[x, y] = BLACK
    for cy in range(25):
        for cx in range(40):
            cells = [(x, y) for y in range(cy * 8, cy * 8 + 8) for x in range(cx * 4, cx * 4 + 4)]
            counts = {}
            for x, y in cells:
                i = dx[x, y]
                if i != background:
                    counts[i] = counts.get(i, 0) + 1
            allowed = [background] + sorted(counts, key=counts.get, reverse=True)[:3]
            for x, y in cells:
                i = dx[x, y]
                px[x, y] = i if i in allowed else nearest(src[x, y], allowed)
    return out.resize((320, 200), Image.NEAREST)


def picture(made_up):
    """The game's loading picture: its key art round the submarine and the anglerfish, its logo over the top."""
    from arcade_print import Game
    stem, system, _ = L.MADE_UP
    game = Game(stem, made_up, system)
    art = game.keyart.convert("RGB")
    w = art.width
    crop = art.crop((0, 470, w, 470 + round(w / 1.6))).convert("RGBA")
    k = crop.width * 0.78 / game.logo.width
    logo = game.logo.resize((round(game.logo.width * k), round(game.logo.height * k)), Image.LANCZOS)
    crop.alpha_composite(logo, ((crop.width - logo.width) // 2, round(crop.height * 0.04)))
    return multicolour(crop.convert("RGB"))


def loading(full, cells):
    """The picture as the loader puts it in: cells (of 1000) character cells of its bitmap, left to right and top to
    bottom, each whole (the bitmap keeps a cell's eight bytes together); black where it hasn't reached."""
    img = paper(BLACK)
    for i in range(min(1000, cells)):
        x, y = (i % 40) * 8, (i // 40) * 8
        img.paste(full.crop((x, y, x + 8, y + 8)), (x, y))
    return img


def stripes(f):
    """The border while the loader reads: bands of colour that change every frame, as the turbo loaders' did."""
    rng = random.Random(f * 31 + 7)
    out, y = [], 0
    while y < L.FRAME_PX[1]:
        h = rng.choice((2, 3, 4, 6, 8, 12))
        out += [rng.choice((LIGHT_BLUE, BLUE, CYAN, WHITE_, PURPLE, DARK_GREY))] * h
        y += h
    return out[:L.FRAME_PX[1]]


def title(full, f):
    """The picture loaded, with PRESS F1 TO START blinking in a black band at its foot."""
    img = full.copy()
    img.paste(BLACK, (0, 184, 320, 200))
    if (f // 8) % 3 != 2:
        chars(img, 11, 23, "PRESS F1 TO START", WHITE_)
    return img


# ---- The game --------------------------------------------------------------------------------------------------------
# Drawn in hires pixels (320 x 200) with multicolour's wide pixels (2 x 1), its sprites double size as the C64 can draw
# them. t is the frame since the game started.

SUB = ["......kk..........",
       ".....kyyk.........",
       "...kkkyykkkkk.....",
       "..kyyyyyyyyyyykk..",
       ".kyyywwyyyyyyyyyk.",
       "kyyyywcyyyyyyyyyyk",
       "kyyyyccyyyyyyyyyyk",
       ".kyyyyyyyyyyyyyyk.",
       "..kooookkkkkooook.",
       "...k..........k..."]
FISH = ["...rrrr..r",
        ".rrrrrrrrr",
        "rwrrrrrrr.",
        ".rrrrrrrrr",
        "...rrrr..r"]
FISH_FLAP = ["...rrrr...",
             ".rrrrrrr.r",
             "rwrrrrrrrr",
             ".rrrrrrr.r",
             "...rrrr..."]
SPRITE_COLOURS = {"k": BLACK, "y": YELLOW, "w": WHITE_, "c": CYAN, "o": ORANGE, "r": PINK}
SCALE = 2                                    # the sprites' expansion: each pixel 2 x 2 of its own
SUB_X, SUB_NOSE = 30, 18 * 2 * SCALE         # the sub's left edge, and its nose from there (hires pixels)
TORPEDO_SPEED, FISH_SPEED, FLIGHT = 8, 3, 9  # pixels a frame; frames a torpedo flies to its hit


def sprite(img, rows, x, y, colours=SPRITE_COLOURS, scale=SCALE):
    """A sprite of wide pixels, its top left at (x, y), each pixel scale times larger each way."""
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != ".":
                xx, yy = x + i * 2 * scale, y + j * scale
                if -2 * scale < xx < 320 and 0 <= yy < 200:
                    img.paste(colours[c], (max(0, xx), yy, min(320, xx + 2 * scale), min(200, yy + scale)))


def sub_y(t):
    return 92 + round(6 * math.sin(t / 9.0))


def sub_x(t):
    """The sub glides in from the left as the game starts."""
    return round(-80 + (SUB_X + 80) * (1 - (1 - min(1.0, t / 16.0)) ** 2))


def shots():
    """Each torpedo: (fired, its height); its hit is FLIGHT frames after it leaves the tube, two after the press."""
    return [(fire - L.GAME, sub_y(fire - L.GAME) + 10) for fire in L.FIRE]


def fish_at(t):
    """The fish swimming in from the right: (x, y, its hit's frame or None)."""
    out = []
    hit_x = SUB_X + SUB_NOSE + TORPEDO_SPEED * FLIGHT
    for fired, y in shots():
        hit = fired + 2 + FLIGHT
        out.append((hit_x + FISH_SPEED * (hit - t), y - 5, hit))
    for x0, y, phase in ((360, 58, 0.0), (470, 146, 1.7), (560, 70, 3.1)):   # others, out of the line of fire
        out.append((x0 - FISH_SPEED * t, y + round(4 * math.sin(t / 6.0 + phase)), None))
    return out


def seabed(img, scroll):
    """The sea floor: rocks, with seaweed and coral, scrolling past two pixels a frame."""
    d = ImageDraw.Draw(img)
    for x in range(0, 320, 2):
        u = x + scroll
        h = int(178 + 7 * math.sin(u / 29.0) + 4 * math.sin(u / 11.0 + 1.3) + 2 * math.sin(u / 5.0))
        d.rectangle([x, h, x + 1, 199], fill=BROWN)
        d.rectangle([x, h, x + 1, h + 1], fill=ORANGE)
        if (u // 2) % 7 == 0:
            d.rectangle([x, h + 6, x + 1, h + 7], fill=DARK_GREY)
    for k in range(-1, 9):                                     # seaweed every 46 pixels, swaying
        base = k * 46 - scroll % 46
        top = 146 + (k * 13 + scroll // 46 * 13) % 20
        for y in range(top, 188, 2):
            sway = round(3 * math.sin(y / 7.0 + scroll / 9.0)) // 2 * 2
            d.rectangle([base + sway, y, base + sway + 3, y + 1], fill=GREEN if y % 6 else LIGHT_GREEN)
    for k in range(-1, 5):                                     # coral
        cx = k * 83 + 30 - scroll % 83
        for dx, dy in ((0, 0), (2, -2), (-2, -2), (4, -4), (-4, -3), (2, -6), (-2, -7), (6, -7), (-6, -6)):
            d.rectangle([cx + dx, 179 + dy, cx + dx + 1, 180 + dy], fill=PINK if dy % 4 else RED)


def ruins(img, scroll):
    """Ruins far off, columns with their capitals and a broken arch between, a pixel a frame."""
    d = ImageDraw.Draw(img)
    for k in range(-1, 6):
        x = k * 72 - scroll % 72
        n = k + scroll // 72
        h = 44 + n % 3 * 16
        base = 176
        if n % 4 != 3:
            d.rectangle([x, base - h, x + 9, base], fill=DARK_GREY)              # the shaft, lit at its left
            d.rectangle([x, base - h, x + 1, base], fill=GREY)
            d.rectangle([x - 3, base - h - 5, x + 12, base - h], fill=DARK_GREY)   # its capital
            d.rectangle([x - 3, base - h - 5, x + 12, base - h - 4], fill=GREY)
        else:                                                   # a broken one
            d.rectangle([x, base - 18, x + 9, base], fill=DARK_GREY)
            d.polygon([(x, base - 18), (x + 9, base - 24), (x + 9, base - 18)], fill=DARK_GREY)
        if n % 3 == 0:                                          # an arch to the next
            top = base - h - 5
            d.rectangle([x + 12, top, x + 60, top + 8], fill=DARK_GREY)
            d.ellipse([x + 16, top + 4, x + 56, top + 30], fill=BLUE)
            d.rectangle([x + 16, top + 17, x + 56, top + 30], fill=BLUE)


def explosion(img, x, y, k):
    """A torpedo's hit, k frames on (0 to 11)."""
    d = ImageDraw.Draw(img)
    colours = (WHITE_, YELLOW, YELLOW, ORANGE, ORANGE, RED, RED, DARK_GREY, DARK_GREY, DARK_GREY, BLUE, BLUE)
    r = 4 + k * 3
    rng = random.Random(x * 7 + y)
    for a in range(14):
        ang = a * math.pi / 7 + rng.random() * 0.4
        px, py = round(x + r * math.cos(ang)) // 2 * 2, round(y + r * 0.7 * math.sin(ang))
        d.rectangle([px, py, px + 3, py + 1], fill=colours[k])
    if k < 6:
        d.ellipse([x - 10 + k, y - 7 + k // 2, x + 10 - k, y + 7 - k // 2], fill=colours[k])


def game(t):
    """The game t frames after it started."""
    img = paper(BLUE)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 319, 15], fill=BLACK)
    for y in range(16, 46):                                    # the light near the surface, dithered into the deep
        for x in range(0, 320, 2):
            if y < 30 or (x // 2 + y) % 2 == 0 and y < 38 or (x // 2 + y) % 4 == 0:
                d.rectangle([x, y, x + 1, y], fill=LIGHT_BLUE)
    for x in range(0, 320, 2):                                 # the waves
        y = 17 + round(1.5 * math.sin((x + t * 3) / 14.0))
        d.rectangle([x, 16, x + 1, y], fill=CYAN)
        d.rectangle([x, y, x + 1, y], fill=WHITE_)
    for k in range(3):                                         # shafts of light
        x0 = (k * 120 + t) % 400 - 60
        for y in range(46, 132, 2):
            x = x0 + (y - 46) // 2
            if (y // 2) % 2 == 0:
                d.rectangle([x // 2 * 2, y, x // 2 * 2 + 5, y], fill=LIGHT_BLUE)
    ruins(img, t)
    for k in range(9):                                         # a shoal far off
        x = (120 + k * 9 + (k % 3) * 5 - t) % 360 - 20
        y = 60 + (k % 4) * 5 + round(2 * math.sin(t / 5.0 + k))
        d.rectangle([x // 2 * 2, y, x // 2 * 2 + 3, y], fill=CYAN)
    seabed(img, t * 2)
    rng = random.Random(64)
    for k in range(14):                                        # bubbles rising
        bx = rng.randrange(0, 320)
        by = 190 - (t * (1 + k % 3) + rng.randrange(0, 160)) % 170
        bx = (bx - t * 2) % 320 // 2 * 2
        d.rectangle([bx, by, bx + 1, by], fill=CYAN if k % 2 else WHITE_)
    score = 0
    for fired, y in shots():                                   # the torpedoes and their hits
        hit = fired + 2 + FLIGHT
        if fired + 2 <= t < hit:
            x = SUB_X + SUB_NOSE + TORPEDO_SPEED * (t - fired - 2)
            d.rectangle([x, y, x + 13, y + 2], fill=LIGHT_GREY)
            d.rectangle([x + 14, y, x + 15, y + 2], fill=YELLOW)
            d.rectangle([x - 8, y, x - 2, y + 2], fill=WHITE_ if (t // 2) % 2 else CYAN)
        if t >= hit:
            score += 100
    for x, y, hit in fish_at(t):
        if hit is not None and t >= hit:
            if t < hit + 12:
                explosion(img, x + 10, y + 5, t - hit)
            continue
        if -40 < x < 320:
            sprite(img, FISH if (t // 4) % 2 else FISH_FLAP, x // 2 * 2, y)
    sx, sy = sub_x(t), sub_y(t)
    sprite(img, SUB, sx, sy)
    prop = WHITE_ if (t // 2) % 2 else CYAN                    # the propeller turning, bubbles behind it
    d.rectangle([sx - 6, sy + 8, sx - 3, sy + 13], fill=prop)
    if t % 4 < 2:
        d.rectangle([sx - 12, sy + 6, sx - 11, sy + 7], fill=WHITE_)
    chars(img, 1, 0, f"SCORE {score:06d}", WHITE_)
    chars(img, 26, 0, "HI 050000", YELLOW)
    for k in range(3):                                         # lives
        x = 4 + k * 28
        d.rectangle([x, 10, x + 9, 13], fill=YELLOW)
        d.rectangle([x + 3, 8, x + 5, 9], fill=YELLOW)
    return img


# ---- The glass -------------------------------------------------------------------------------------------------------

_GLASS = {}


def _glass_masks():
    """The raster's rounded corners, the vignette and the sheen: the same in every frame, so made once."""
    if not _GLASS:
        cw, ch = L.SCREEN_PX
        x0, y0 = L.RASTER_AT
        rw, rh = cw - 2 * x0, ch - 2 * y0
        mask = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(mask).rounded_rectangle([x0, y0, x0 + rw - 1, y0 + rh - 1], radius=rw * 0.035, fill=255)
        _GLASS["raster"] = mask.filter(ImageFilter.GaussianBlur(1.5))
        vignette = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(vignette).rounded_rectangle([x0 + rw * 0.05, y0 + rh * 0.06, x0 + rw * 0.95, y0 + rh * 0.94],
                                                   radius=rw * 0.14, fill=255)
        _GLASS["vignette"] = vignette.filter(ImageFilter.GaussianBlur(rw * 0.07))
        sheen = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(sheen).ellipse([-cw * 0.3, -ch * 0.6, cw * 0.75, ch * 0.42], fill=26)
        _GLASS["sheen"] = sheen.filter(ImageFilter.GaussianBlur(cw * 0.08))
        _GLASS["tube"] = Image.new("RGB", (cw, ch), (18, 20, 22))
        _GLASS["black"] = Image.new("RGB", (cw, ch), (0, 0, 0))
        _GLASS["white"] = Image.new("RGB", (cw, ch), (255, 255, 255))
    return _GLASS


def glass(picture, brightness=1.0):
    """The 1702's glass (SCREEN_PX): the C64's picture (FRAME_PX, or None for no signal) doubled into its raster, a
    CRT's soft dots, the vignette and the sheen."""
    g = _glass_masks()
    image = g["tube"].copy()
    if picture is not None:
        raster = picture.convert("RGB").resize((L.FRAME_PX[0] * 2, L.FRAME_PX[1] * 2), Image.NEAREST)
        raster = raster.filter(ImageFilter.GaussianBlur(0.7))
        if brightness < 1.0:
            raster = Image.blend(Image.new("RGB", raster.size, (18, 20, 22)), raster, brightness)
        layer = g["tube"].copy()
        layer.paste(raster, L.RASTER_AT)
        image = Image.composite(layer, image, g["raster"])
    image = Image.composite(image, Image.blend(image, g["black"], 0.35), g["vignette"])
    return Image.composite(g["white"], image, g["sheen"])


def boot_glass():
    """The start-up screen on the glass: the video's first and last frames, and the still shown when none plays."""
    picture, border = text_screen(BOOT, (0, 6))
    return glass(frame(picture, border))


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    print_atlas(made_up, out)
    path = os.path.join(out, "c64_screen.png")
    boot_glass().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]))
