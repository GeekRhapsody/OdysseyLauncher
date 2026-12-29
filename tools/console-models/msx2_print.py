"""The MSX2 card's printing, for the console theme's MSX2 model (tools/console-models/msx2.py). msx2_layout.py has the measurements
and where each part is in the atlas.

Writes two images into a folder:
- msx2_print.png: the NMS 8250's keyboard from above (each key's top with its legend, the name's strip, the palm rest's grooves),
  its unit's front, right side, back and top; the 3.5-inch disk's two sides (a made-up game, Odyssey); the monitor's strip of
  controls and its back, which msx_print.py draws; swatches. PHILIPS and MSX are the real ones (msx_lettering.svg); the shield is
  drawn after the photographs; New Media Systems is Bodoni, close to its own letters; the rest is Arial.
- msx2_screen.png: the glass at VIDEO_PX showing the game's title: the still of the model's `video` material, and the first and
  last frame of its video (msx2_screens.py draws it).

Run it with the system Python (Pillow, numpy):

    python tools/console-models/msx2_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import msx2_layout as L  # noqa: E402
import msx2_screens as S  # noqa: E402
import msx_print as M  # noqa: E402
from atari_st_print import tone  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
WHITE = C["white"]


class View(M.View):
    """A region of the model's faces, drawn in millimetres: x from x0, and y up from y0, its foot."""

    def __init__(self, name, x0, x1, y0, y1, ground):
        Region.__init__(self, L.REGIONS[name], x1 - x0, y1 - y0, ground)
        self.at = lambda x, y: (x - x0, y1 - y)


# ---- The words the unit and the keyboard share -----------------------------------------------------------------------

def crest(view, cx, foot, wide, tall, colour):
    """Philips's shield: its top straight with the name under it, and in the circle below the waves and the stars."""
    r, top = wide / 2, foot + tall
    view.stroke([(cx - r, top), (cx + r, top), (cx + r, foot + r)] + M.arc(cx, foot + r, r, r, 0, -180, 14) + [(cx - r, top)], 0.32, colour)
    view.lettering("philips", (cx - r + 0.7, cx + r - 0.7), top - 2.2, top - 0.7, colour)
    view.stroke(M.arc(cx, foot + r, r - 0.6, r - 0.6, 0, 360, 24), 0.24, colour)
    for k in (-0.5, 0.5):
        view.stroke([(cx + r * 0.84 * t / 6, foot + r + k + 0.45 * math.sin(t / 6 * math.pi)) for t in range(-6, 7)], 0.26, colour)
    for x, y in ((-0.38, 0.42), (0.34, -0.44)):
        view.stroke([(cx + r * x - 0.55, foot + r * (1 + y)), (cx + r * x + 0.55, foot + r * (1 + y))], 0.22, colour)
        view.stroke([(cx + r * x, foot + r * (1 + y) - 0.55), (cx + r * x, foot + r * (1 + y) + 0.55)], 0.22, colour)


def new_media(view, x0, x1, foot, tall):
    """New Media Systems, and the piece of a jigsaw over its end."""
    orange = C["orange"]
    view.fitted("New Media Systems", tall, x0, x1, foot, orange, "BOD_CB.TTF")
    a, b, c, d = x1 - 8.2, x1, foot + tall + 1.0, foot + tall + 7.4
    view.fill(a, b, c, d, orange)
    view.dot((a + b) / 2, d - 0.4, 1.35, view.ground)
    view.dot(a - 0.9, (c + d) / 2 - 0.2, 1.5, orange)
    view.fill(a - 1.0, a + 0.4, (c + d) / 2 - 1.0, (c + d) / 2 + 0.6, orange)


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def cursor_arrow(view, name, x, y):
    """A cursor key's arrow: a triangle in outline."""
    turn = dict(up=0, left=90, down=180, right=270)[name]
    a, b = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    points = [(x + p * a - q * b, y + p * b + q * a) for p, q in ((-3.3, -1.9), (3.3, -1.9), (0.0, 2.3), (-3.3, -1.9))]
    view.stroke(points, 0.75, WHITE)


def return_legend(view, x, y):
    view.fitted("RETURN", 2.7, x - 6.4, x + 6.4, y, WHITE)
    view.stroke([(x + 4.6, y - 1.8), (x + 4.6, y - 4.6), (x - 3.4, y - 4.6)], 0.6, WHITE)
    view.shape([(x - 2.6, y - 3.3), (x - 2.6, y - 5.9), (x - 5.6, y - 4.6)], WHITE)


def key_tops(view):
    flat = lambda s: L.on_table(s, L.KEY_TOP)[0]  # noqa: E731
    for key in L.KEYS:
        x0, x1, s0, s1 = key.top()
        y0, y1, x = flat(s0), flat(s1), (x0 + x1) / 2
        M.cap(view, (x0, x1, y0, y1), C[key.tone])
        if key.legend in ("up", "down", "left", "right"):
            cursor_arrow(view, key.legend, x, (y0 + y1) / 2)
        elif key.legend == "RETURN":
            return_legend(view, x, y1 - 9.0)
        elif key.legend:
            M.legend(view, key, x, y0, y1)


def keyboard():
    """The keyboard from above: the palm rest with its two grooves, the black deck, the keys, the name's strip."""
    ground = C["rest"]
    y1 = L.KB_DEEP + 1.0
    view = View("kb", -L.KB_HALF, L.KB_HALF, 0.0, y1, ground)
    view.ground = ground
    rest, plate = L.on_table(L.REST, 0.0)[0], L.on_table(L.PLATE[0], 0.0)[0]
    for k in range(40):                                     # the rest's silver paint: brighter where it turns up to the light
        y = rest * k / 40
        view.fill(-L.KB_HALF, L.KB_HALF, y, y + rest / 40 + 0.1, tone(0.93 + 0.16 * k / 39, ground))
    for s, k in ((36.4, 0.72), (33.6, 0.72)):
        view.fill(-L.KB_HALF, L.KB_HALF, s - 0.35, s + 0.35, tone(k, ground))
        view.fill(-L.KB_HALF, L.KB_HALF, s - 0.95, s - 0.35, tone(1.2, ground))
    view.fill(-L.KB_HALF, L.KB_HALF, rest + 0.2, plate - 0.2, C["deck"])
    key_tops(view)
    view.fill(-L.KB_HALF, L.KB_HALF, plate - 0.2, plate + 0.7, tone(1.45, ground))
    view.lettering("philips", (-188.8, -160.6), plate + 5.6, plate + 11.0, WHITE)
    crest(view, -50.2, plate + 3.0, 8.0, 10.4, WHITE)
    new_media(view, 152.6, 186.0, plate + 2.8, 3.4)
    return view


# ---- The unit --------------------------------------------------------------------------------------------------------

def drive(view):
    """The drive's face: a plate let into the panel, its openings' edges, its light's window."""
    (x0, x1), (z0, z1) = L.PANEL["x"], L.PANEL["z"]
    panel = C["panel"]
    view.fill(x0, x1, z0, z1, panel)
    view.fill(L.SPLIT - 0.35, L.SPLIT + 0.35, z0, z1, C["black"])
    view.fill(L.SPLIT + 0.35, L.SPLIT + 0.8, z0, z1, tone(1.5, panel))
    (a, b), (c, d) = L.SLOT["x"], L.SLOT["z"]
    view.fill(a - 0.9, b + 0.9, c - 1.3, d + 0.9, tone(1.35, panel))
    view.fill(a - 0.9, b + 0.9, d + 0.3, d + 0.9, tone(0.6, panel))
    (a, b), (c, d) = L.EJECT["x"], L.EJECT["z"]
    view.fill(a - 1.5, b + 1.5, c - 1.5, d + 1.5, C["black"])
    (a, b), (c, d) = L.DRIVE_LIGHT["x"], L.DRIVE_LIGHT["z"]
    view.fill(a - 0.4, b + 0.4, c - 0.4, d + 0.4, C["black"])
    view.fill(a, b, c, d, C["off_red"])


def strip(view):
    """The black strip: POWER with its light's window, RESET with its two marks."""
    (x0, x1), (z0, z1), black, small = L.STRIP["x"], L.STRIP["z"], C["panel"], (150, 152, 146)
    view.fill(x0, x1, z0, z1, black, r=(z1 - z0) / 2 - 0.1)
    for spec in (L.POWER, L.RESET):
        (a, b), (c, d) = spec["x"], spec["z"]
        view.fill(a - 1.4, b + 1.4, c - 1.2, d + 1.2, C["black"], r=(d - c) / 2 + 1.1)
    (a, b), (c, d) = L.POWER_LIGHT["x"], L.POWER_LIGHT["z"]
    view.fill(a, b, c, d, C["off_green"], r=0.4)
    view.fitted("POWER", 2.5, -138.4, -125.6, 19.8, small)
    view.fitted("RESET", 2.5, 134.6, 145.2, 19.8, small)
    for z, way in ((25.1, 1), (17.4, -1)):
        view.shape([(156.4, z), (159.6, z), (158.0, z + 1.5 * way)], small)


def badge(view):
    """The MSX2 badge, the memory's and the drive's lines, the shield and New Media Systems."""
    grey = (186, 188, 184)
    view.fill(138.8, 150.0, 60.9, 65.6, grey)
    view.lettering("msx", (139.6, 149.3), 61.7, 64.9, view.ground)
    view.fitted("2", 3.5, 150.5, 153.0, 60.9, grey, "arialbi.ttf")
    for foot, words, end in ((57.3, "64 K ROM", 152.4), (54.0, "256 K RAM", 154.4), (50.7, "DOUBLE SIDED", 159.4), (47.4, "720 K DISK DRIVE", 162.6)):
        view.fitted(words, 2.3, 138.7, end, foot, grey, "ariali.ttf")
    crest(view, 168.7, 55.6, 7.4, 9.9, grey)
    new_media(view, 137.6, 171.4, 31.4, 3.1)


def face():
    """The unit's front."""
    ground = C["front"]
    view = View("front", -L.HALF, L.HALF, 0.0, L.TALL, ground)
    view.ground = ground
    for k in range(50):                                     # its silver paint, brighter towards the top
        z = L.TALL * k / 50
        view.fill(-L.HALF, L.HALF, z, z + L.TALL / 50 + 0.1, tone(0.9 + 0.18 * k / 49, ground))
    z0, z1 = L.SEAM
    view.fill(-L.HALF, L.HALF, z0, z1, tone(0.45, ground))
    view.fill(-L.HALF, L.HALF, z0 - 0.7, z0, tone(1.3, ground))
    (a, b), (c, d) = L.PANEL["x"], L.PANEL["z"]
    view.fill(a - 0.9, b + 0.5, c - 0.9, d + 0.2, tone(1.25, ground))
    (a, b), (c, d) = L.STRIP["x"], L.STRIP["z"]
    view.fill(a - 0.8, b + 0.8, c - 0.9, d + 0.3, tone(1.16, ground), r=(d - c) / 2)
    drive(view)
    strip(view)
    view.lettering("philips", (-173.0, -145.7), 60.1, 65.3, (200, 202, 197))
    grey = (178, 180, 176)
    view.fitted("NMS", 3.5, -101.0, -90.6, 61.8, grey, "ariali.ttf")
    view.fitted("8250", 3.5, -89.4, -78.4, 61.8, grey, "arialbi.ttf")
    badge(view)
    return view


def side():
    """The unit's right side, its front to the left: the joint, and the two cartridge slots' doors."""
    ground, door = C["cover"], C["door"]
    view = View("right", 0.0, L.DEEP, 0.0, L.TALL, ground)
    view.fill(0.0, L.JOINT, 0.0, L.TALL, C["case"])
    view.fill(L.JOINT - 0.8, L.JOINT + 0.8, 0.0, L.TALL, tone(0.5, ground))
    a, b = L.CARTRIDGES["y"]
    for c, d in L.CARTRIDGES["z"]:
        view.fill(a, b, c, d, C["black"], r=1.4)
        view.fill(a + 4.4, b - 4.0, c + 4.4, d - 3.4, door)
        view.fill(a + 4.4, b - 4.0, c + 4.4, c + 5.4, tone(1.7, door))
        view.fill(b - 22.6, b - 21.8, c + 4.4, d - 3.4, C["black"])
    return view


def cover():
    """The unit's top: the joint and the vents."""
    ground = C["cover"]
    view = View("top", -L.HALF, L.HALF, 0.0, L.DEEP, ground)
    view.fill(-L.HALF, L.HALF, 0.0, L.JOINT, C["case"])
    view.fill(-L.HALF, L.HALF, L.JOINT - 0.7, L.JOINT + 0.7, tone(0.86, ground))          # a darker line breaks into dots in the grid
    v = L.VENTS
    for x in v["x"]:
        for y in v["y"]:
            for k in range(v["slots"]):
                view.fill(x + v["pitch"] * k, x + v["pitch"] * k + v["wide"], y, y + v["long"], tone(0.35, ground))
    return view


def back():
    """The unit's back, seen from behind: its sockets, and the plate with its type."""
    ground, metal = (30, 31, 33), C["metal"]
    view = View("back", -L.HALF, L.HALF, 0.0, L.TALL, ground)
    view.fill(-L.HALF, L.HALF, 66.0, L.TALL, C["cover"])
    for x0, x1 in ((-188.0, -172.0), (173.0, 188.0)):
        view.fill(x0, x1, 0.0, 66.0, tone(0.8, C["cover"]))
        for z in (12.0, 48.0):
            view.dot(x0 + 5.0 if x0 < 0 else x1 - 6.0, z, 2.4, metal)
    view.dot(-158.0, 43.0, 6.4, metal)
    view.dot(-158.0, 43.0, 4.6, (120, 122, 124))
    view.dot(-124.0, 22.0, 10.0, (14, 14, 16))
    for x in (-96.0, -62.0):
        view.fill(x - 9.6, x + 9.6, 12.4, 24.6, (52, 53, 56))
        view.fill(x - 7.4, x + 7.4, 14.4, 22.6, C["black"])
        for k in range(5):
            view.dot(x + 2.6 * (k - 2), 20.0, 0.6, metal)
    for x, colour in ((-66.4, (212, 196, 60)), (-44.0, (212, 196, 60)), (-28.4, (214, 214, 210))):
        view.dot(x, 45.0, 5.6, metal)
        view.dot(x, 45.0, 3.8, colour)
        view.dot(x, 45.0, 1.4, metal)
    view.fill(-1.0, 50.0, 37.4, 53.4, (56, 128, 178), r=2.4)
    view.fill(4.0, 45.0, 40.6, 50.2, (34, 92, 138))
    view.fill(-33.0, 11.0, 11.6, 28.0, metal)
    view.fill(-27.0, 5.0, 14.4, 25.0, C["black"])
    view.fill(30.0, 74.0, 14.0, 26.0, (18, 18, 20))
    for k in range(12):
        for z in (18.0, 22.0):
            view.fill(34.0 + 3.0 * k, 35.0 + 3.0 * k, z - 0.7, z + 0.7, (190, 170, 110))
    view.fill(103.0, 165.0, 15.0, 39.0, (176, 178, 180))
    view.lettering("philips", (124.0, 144.0), 28.0, 31.8, (30, 30, 32))
    view.words("TYPE  NMS8250/00", 3.0, 134.0, 34.4, (30, 30, 32), "ms")
    for words, x, z in (("TV UHF", -160.0, 54.6), ("REC/MAG", -124.0, 34.6), ("HAND CONTROL/MANETTES", -79.0, 28.4), ("LUMINANCE", -68.0, 54.6),
                        ("VIDEO", -44.0, 54.6), ("AUDIO", -28.0, 54.6), ("AUDIO / VIDEO OUT", 74.0, 54.6), ("PRINTER/IMPRIMANTE", -11.0, 30.6),
                        ("KEY BOARD/CLAVIER", 52.0, 29.4)):
        view.words(words, 3.0, x, z, WHITE, "ms")
    return view


# ---- The disk --------------------------------------------------------------------------------------------------------

def disk(name):
    """One of the disk's sides, its shutter's end up: the top with the game's label, or the bottom with its hub."""
    (w, long), body = L.DISK["size"], C["disk"]
    view = View(name, 0.0, w, 0.0, long, body)
    x0, x1 = (24.0, 70.0) if name == "disk_top" else (20.0, 66.0)
    view.fill(x0 - 1.0, x1 + 1.0, long - 32.0, long, tone(0.75, body))
    view.fill(x0, x1 - 14.0, long - 31.0, long, C["shutter"])
    view.fill(x0 + 18.0, x0 + 27.0, long - 27.0, long - 4.0, tone(0.5, body))
    if name == "disk_bottom":
        view.dot(w / 2, 46.0, 14.5, tone(0.7, body))
        view.dot(w / 2, 46.0, 12.6, C["metal"])
        view.fill(w / 2 - 2.0, w / 2 + 2.0, 44.0, 48.0, tone(0.4, body))
        view.fill(8.0, w - 8.0, 0.0, 12.0, (228, 226, 216))
        return view
    a, b, top = 9.0, w - 9.0, 56.0
    view.fill(a, b, 7.0, top, (232, 230, 220))
    art = S.painting().resize((700, 400), Image.LANCZOS)
    big = ImageFont.truetype(FONTS + "ariblk.ttf", 104)
    ImageDraw.Draw(art).text((350, 80), "ODYSSEY", font=big, fill=(255, 236, 170), anchor="mm", stroke_width=5, stroke_fill=(60, 16, 70))
    (px, py), (qx, qy) = view.p(*view.at(a + 1.5, top - 1.5)), view.p(*view.at(b - 1.5, 18.0))
    view.img.paste(art.resize((round(qx - px), round(qy - py)), Image.LANCZOS), (round(px), round(py)))
    view.words("3.5\"  2DD", 5.4, a + 3.0, 10.4, (40, 40, 60), "ls", 0.2)
    view.words("FOR MSX2", 5.4, b - 3.0, 10.4, (40, 40, 60), "rs", 0.2)
    return view


# ---- The atlas -------------------------------------------------------------------------------------------------------

def print_atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    of_monitor = {"chin": M.chin(), "rear": M.rear()}
    for name, view in of_monitor.items():
        view.rect = L.REGIONS[name]
    for view in (keyboard(), face(), side(), cover(), back(), disk("disk_top"), disk("disk_bottom"), *of_monitor.values()):
        view.place(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 18, y - 18, x + 17, y + 17], fill=C[name])
    return image


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, image in (("msx2_print.png", print_atlas()), ("msx2_screen.png", S.still())):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
