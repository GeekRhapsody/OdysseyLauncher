"""The Watara Supervision's texture (supervision.py builds the model): the two faces, the two backs, the walls round both cases, the cartridge's
label and plain swatches, all measured in supervision_layout.py, and the `video` material's still, its LCD switched off.

SUPERVISION is Wikimedia Commons' Watara_Supervision_logo.svg (supervision_logo.svg, public domain as a text logo); every other word is traced
from Evan-Amos's public domain photographs (supervision_lettering.svg). The made-up game's label is psp_print.py's space and ship. Run it with
the system Python (Pillow and ImageMagick):

    python tools/console-models/supervision_print.py artifacts/supervision
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import supervision_layout as L  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from ds_lite_print import View  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}


def mixed(a, b, t):
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def view(name, colour="case"):
    return View(L.REGIONS[name], L.VIEWS[name], C[colour])


def filled(v, parts, colour):
    """Outlines (x, up) filled together, a hole inside another left open."""
    ink = Image.new("1", v.reg.img.size, 0)
    for part in parts:
        one = Image.new("1", ink.size, 0)
        ImageDraw.Draw(one).polygon([v.reg.p(*v.at(x, y)) for x, y in part], fill=1)
        ink = Image.frombytes("1", ink.size, bytes(a ^ b for a, b in zip(ink.tobytes(), one.tobytes())))
    v.reg.img.paste(colour + (255,), (0, 0), ink.convert("L"))


def word(v, name, colour, dx=0.0, dz=0.0):
    filled(v, [[(x + dx, y + dz) for x, y in part] for part in L.lettering(name)], colour)


def groove(v, line, width=1.1):
    """A moulded groove: its shaded side, and its lit lip inside it."""
    v.line(line, C["groove"], width)
    v.line([(x * 0.985, y * 0.985 if y < 0 else y) for x, y in line], C["glint"], width * 0.4)


# ---- The faces -------------------------------------------------------------------------------------------------------------------

def rim(v):
    line, h = L.rim_line(), L.CONTROLS["half"] + 1.0
    groove(v, line)
    for way in (-1, 1):
        v.line([(way * L.RIM["x"], L.RIM["z"][1]), (way * h, L.RIM["z"][1])], C["groove"], 1.1)


def supervision(v):
    """The logo: its O's triangle turquoise, the rest dark, over its own width."""
    (x0, x1), (z0, z1) = L.NAME["x"], L.NAME["z"]
    ink = mask("supervision_logo.svg", 900)
    wide, high = round((x1 - x0) * v.reg.sx), round((z1 - z0) * v.reg.sy)
    ink = ink.resize((wide, high), Image.LANCZOS).point(lambda c: 255 if c > 110 else 0)
    at = tuple(round(c) for c in v.reg.p(*v.at(x0, z1)))
    v.reg.img.paste(C["ink"] + (255,), at, ink)
    half, mid = 2.55, x0 + (x1 - x0) * 0.814                                   # the triangle
    v.reg.poly([v.at(mid, z0 + 4.0), v.at(mid + half, z0 - 0.12), v.at(mid - half, z0 - 0.12)], C["case"])
    v.reg.poly([v.at(mid, z0 + 3.9), v.at(mid + 2.2, z0), v.at(mid - 2.2, z0)], C["turquoise"])


def controls():
    v = view("controls")
    rim(v)
    gap = mixed(C["case"], C["dark"], 0.62)                                    # round each key, a narrow dark gap
    x, z = L.DPAD["at"]
    s = L.DPAD["half"] + 0.45
    r = L.DPAD["r"]
    k = s - r * math.sqrt(2)
    corners = [arc for cx, cz, a in ((k, 0, 0), (0, k, 90), (-k, 0, 180), (0, -k, 270)) for arc in L.arc(x + cx, z + cz, r, a - 45, a + 45, 8)]
    v.reg.poly([v.at(*p) for p in corners], C["dark"])
    for name in ("a", "b"):
        v.dot(*L.AB[name], L.AB["r"] + 0.35, gap)
    w, h = L.PILLS["size"]
    for name in ("select", "start"):
        px, pz = L.PILLS[name]
        v.box(px - w / 2 - 0.3, px + w / 2 + 0.3, pz - h / 2 - 0.3, pz + h / 2 + 0.3, gap, r=h / 2 + 0.3)
    for name, dx, dz in (("select", -0.85, -0.3), ("start", -0.95, -0.3), ("pause", 1.7, 0.2), ("a", -0.8, 0.0), ("b", -0.8, 0.0), ("tm", -0.3, 0.0)):
        word(v, name, C["ink"], dx, dz)
    supervision(v)
    for (x0, x1), z in L.SLOTS:
        v.box(x0, x1, z - L.SLOT / 2, z + L.SLOT / 2, C["groove"], r=L.SLOT / 2)
        v.box(x0 + 0.5, x1 - 0.2, z - L.SLOT / 2, z + 0.12, C["well"], r=0.3)
    return v


def unit():
    v = view("unit")
    (x0, x1), (z0, z1) = L.BEZEL["x"], L.BEZEL["z"]
    v.box(x0 - 0.35, x1 + 0.35, z0 - 0.35, z1 + 0.35, C["well"], r=L.BEZEL["r"] + 0.35)
    v.box(x0, x1, z0, z1, C["bezel"], r=L.BEZEL["r"])
    for a, b in L.RULES["x"]:
        v.box(a, b, L.RULES["z"] - L.RULES["width"] / 2, L.RULES["z"] + L.RULES["width"] / 2, C["teal"])
    word(v, "quality", C["teal"], -0.35)
    word(v, "watara", C["teal"])
    return v


# ---- The backs, seen from behind: across them runs from the right side to the left -----------------------------------------------

def screwed(v, places):
    for x, z in places:
        v.dot(-x, z, 1.9, C["groove"])
        v.dot(-x, z, 1.6, C["dark"])


def controls_back():
    v = view("controls_back")
    rim(v)
    screwed(v, L.SCREWS)
    v.reg.poly([v.at(-x, z) for x, z in L.door_outline()], C["case"])
    x0, x1, z0, z1 = L.DOOR["door"]
    v.line([(x0 - 0.6, z0), (x0, z1 - 1.0), (x0 + 1.0, z1), (x1 - 1.0, z1), (x1, z1 - 1.0), (x1 + 0.6, z0), (x0 - 0.6, z0)], C["groove"], 0.7)
    v.box(-6.4, 6.4, z1 - 0.2, z1 + 3.9, C["groove"], r=0.8)
    v.box(-5.8, 5.8, z1 - 0.2, z1 + 3.3, C["case"], r=0.6)
    v.box(-5.6, 5.6, z1 - 0.3, z1 + 1.0, C["dark"])
    v.box(-2.8, 2.8, z1 + 0.6, z1 + 2.4, C["glint"], r=0.3)
    return v


def unit_back():
    v = view("unit_back")
    screwed(v, L.UNIT_SCREWS)
    x0, x1, z0, z1 = L.STICKER
    v.box(x0 - 0.5, x1 + 1.4, z0 - 0.5, z1 + 0.5, C["groove"])
    v.box(x0, x1, z0, z1, (222, 226, 226))
    ink = (70, 72, 74)
    v.word("MODEL NO. 9205", 1.7, x0 + 9.5, z1 - 1.8, ink)
    v.word("RATING : DC 6V", 1.7, x0 + 9.0, z1 - 3.7, ink)
    v.line([(x0 + 2.2, z1 - 4.9), (x1 - 2.6, z1 - 4.9)], ink, 0.25)
    for k, wide in enumerate((33.0, 34.0, 8.0, 34.0, 31.0, 33.0, 15.0)):                 # the small print, too small to read
        v.box(x0 + 2.2, x0 + 2.2 + wide, z1 - 6.8 - 1.45 * k, z1 - 6.1 - 1.45 * k, (164, 168, 170))
    return v


# ---- The walls: x along the wall from the outline's first corner, up its depth, less than nothing at the face --------------------

def wall(name, outline):
    s, whole = L.perimeter(outline)
    v = View(L.REGIONS[name], (0.0, whole, -L.WALL_Y[1], -L.WALL_Y[0]), C["case"])
    y = L.SEAM[name.split("_")[0]]
    v.line([(0.0, -y), (whole, -y)], C["groove"], 0.75)
    return v, s, whole


def along(outline, s, whole, x=None, z=None, side=0):
    """How far along the wall a place is: on the top or the foot (side: 1 or -1) at x, or on the right or the left wall at z."""
    for (a, b), at in zip(zip(outline, outline[1:] + outline[:1]), s):
        (x0, z0), (x1, z1) = a, b
        if x is not None and abs(z1 - z0) < 1e-6 and (x1 < x0) == (side > 0) and min(x0, x1) <= x <= max(x0, x1):
            return at + abs(x - x0)
        if z is not None and abs(x1 - x0) < 1e-6 and (z1 > z0) == (side > 0) and min(z0, z1) <= z <= max(z0, z1):
            return at + abs(z - z0)
    raise ValueError("no such place on the wall")


def controls_wall():
    outline = L.controls_outline()
    v, s, whole = wall("controls_wall", outline)
    for side in (1, -1):
        at = along(outline, s, whole, z=L.RIM["z"][1], side=side)
        v.box(at - 0.6, at + 0.6, -27.0, -7.0, C["groove"])
        v.box(at + 0.25 * side - 0.2, at + 0.25 * side + 0.2, -27.0, -7.0, C["glint"])
    at, y = along(outline, s, whole, x=L.JACK["at"][0], side=-1), L.JACK["at"][1]
    v.dot(at, -y, L.JACK["r"], C["steel"])
    v.dot(at, -y, L.JACK["r"] * 0.58, C["dark"])
    word(v, "phones", C["ink"], at)
    return v


def unit_wall():
    outline = L.unit_outline()
    v, s, whole = wall("unit_wall", outline)
    for name, (side, z0, z1) in L.WHEELS.items():
        a, b = sorted(along(outline, s, whole, z=z, side=side) for z in (z0, z1))
        (y0, y1) = L.WHEEL_Y
        v.box(a, b, -y1, -y0, C["glint"])
        v.box(a + 0.8, b - 0.8, -y1 + 1.6, -y0, C["groove"])
        v.box(a + 1.6, b - 1.6, -y1 + 1.9, -y0, C["dark"])
        for k in range(9):
            v.line([(a + 2.6 + k * 1.15, -y0 - 0.2), (a + 2.6 + k * 1.15, -y1 + 2.6)], C["key"], 0.4)
    side = lambda z, way=1: along(outline, s, whole, z=z, side=way)  # noqa: E731
    word(v, "volume", C["ink"], side(-15.0) + 15.0)
    word(v, "comm", C["ink"], side(10.0) - 10.0)
    (z0, z1), (y0, y1) = L.COMM["z"], L.COMM["y"]
    a, b = side(z0), side(z1)
    v.box(a, b, -y1, -y0, C["well"], r=0.8)
    v.box(a + 2.0, b - 2.0, -y1 + 0.4, -y0, C["case"], r=0.8)
    v.box(a + 3.8, b - 3.8, -y1 + 1.8, -y0 - 1.6, None, r=1.6, line=C["groove"], width=0.5)
    a, b = sorted(side(z, -1) for z in L.DC["z"])
    y0, y1 = L.DC["y"]
    v.box(a, b, -y1, -y0, C["dark"], r=0.6)
    v.dot((a + b) / 2, -(y0 + y1) / 2, 2.2, C["key"])
    v.dot((a + b) / 2, -(y0 + y1) / 2, 0.6, C["steel"])
    at, y = along(outline, s, whole, x=L.SWITCH["x"], side=1), L.SWITCH["y"]
    v.box(at - 3.4, at + 3.4, -y - 1.6, -y + 1.6, C["dark"], r=0.3)
    return v


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------

def cart():
    v = view("cart")
    x0, x1, z0, z1 = L.CART["label"]
    art = space((640, 418)).convert("RGB")
    ship(ImageDraw.Draw(art), 220, 236, 3.0, "#FFFFFF", "#FFB23C")
    (a, b), (c, d) = v.reg.p(*v.at(x0, z1)), v.reg.p(*v.at(x1, z0))
    size = (round(c - a), round(d - b))
    corner = Image.new("L", size, 0)
    ImageDraw.Draw(corner).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=round(2.6 * v.reg.sx), fill=255)
    v.reg.img.paste(art.resize(size, Image.LANCZOS), (round(a), round(b)), corner)
    v.reg.text("ODYSSEY", "ariblk.ttf", 7.4, *v.at(0.0, z1 - 5.6), (255, 214, 70))
    v.reg.poly([v.at(-3.4, 9.0), v.at(3.4, 9.0), v.at(0.0, 6.3)], C["groove"])
    return v


# ---- The LCD, switched off -------------------------------------------------------------------------------------------------------

def screen(lcd, light):
    """The `video` material's picture: the LCD over the battery light's colour."""
    image = Image.new("RGB", L.VIDEO, light)
    image.paste(lcd, (0, 0))
    return image


def off():
    return screen(Image.new("RGB", (L.LCD_PX, L.LCD_PX), rgb(L.LCD_OFF)), rgb(L.LED_OFF))


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for v in (controls(), unit(), controls_back(), unit_back(), controls_wall(), unit_wall(), cart()):
        v.reg.paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 28, y - 28, x + 27, y + 27], fill=C[name])
    image.save(os.path.join(out, "supervision_print.png"), optimize=True)
    off().save(os.path.join(out, "supervision_still.png"), optimize=True)
    print(os.path.join(out, "supervision_print.png"))


if __name__ == "__main__":
    main(sys.argv[1])
