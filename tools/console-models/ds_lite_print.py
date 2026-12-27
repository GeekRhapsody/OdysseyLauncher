"""The Nintendo DS Lite's printing, for the console theme's model (tools/console-models/ds_lite.py).

Three images, their regions as ds_lite_layout.py places them, each in millimetres as the model's planar UVs map it.
ds_lite_print.png: the two halves' faces (the lines round the screens' frames, the groove round the lower face, START and SELECT, the
speakers' holes, the squares over the screws) and swatches. ds_lite_parts.png: the shell's front (VOL., Slot-2's cover, the headphones'
socket), right side (POWER) and back (Slot-1, the mains socket), its underside, the lid with the two screens raised on it, MIC., the
keys' letters, the D-pad's grooves, and swatches. ds_lite_still.png: the video's first frame, both screens off. The logo underneath is
Wikimedia Commons' Nintendo_DS_Lite_logo.svg (nintendo_ds_lite_logo.svg, public domain as a text logo); the small print there is left
as bars. Run it with the system Python (Pillow, numpy, ImageMagick):

    python tools/console-models/ds_lite_print.py artifacts/made-up-games <out folder>
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ds_lite_layout as L  # noqa: E402
from ds_lite_screens import Screens  # noqa: E402
from dreamcast_print import mask, stamp  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

MATT, GLOSS = (238, 236, 225), (241, 239, 229)                # a little warm: the launcher's lights are blue
FRAME = (220, 220, 214)                                     # the frames round the screens, a shade off the rest
LINE, SOFT = (138, 139, 141), (204, 204, 200)               # a groove; a join that hardly shows
INK, HOLE = (150, 151, 154), (52, 54, 60)
BOLD = "segoeuib.ttf"
TONES = dict(face=MATT, well=(150, 152, 160), deep=(84, 86, 94), ledge=(150, 153, 162), key=MATT, seam=LINE)
PART_TONES = dict(gloss=GLOSS, matt=(243, 241, 231), seam=(140, 143, 152), dark=(48, 50, 56), bar=(64, 68, 66), green=(92, 240, 62), tip=(212, 212, 208), knob=(230, 229, 221), pen=(250, 240, 212))                          # the stylus, warmer still: held up, it faces the bluest light


class View:
    """A region with its height up it, in the millimetres of its view."""

    def __init__(self, rect, view, colour):
        self.x0, self.x1, self.y0, self.y1 = view
        self.reg = Region(rect, self.x1 - self.x0, self.y1 - self.y0, colour + (255,))

    def at(self, x, y):
        return x - self.x0, self.y1 - y

    def box(self, x0, x1, y0, y1, fill=None, r=0.0, line=None, width=0.0):
        (a, b), (c, d) = self.at(x0, y1), self.at(x1, y0)
        self.reg.rect_(a, b, c, d, fill, r=r, outline=line, width=width)

    def line(self, points, colour, width):
        self.reg.line([self.at(*p) for p in points], colour, width)

    def dot(self, x, y, r, colour):
        self.reg.circle(*self.at(x, y), r, colour)

    def word(self, text, size, x, y, colour=INK, wide=None, anchor="mm"):
        """A word's middle (or its left end, with wide: its width) at (x, y)."""
        if wide is None:
            self.reg.text(text, BOLD, size, *self.at(x, y), colour, anchor)
            return
        ink = Image.new("L", (1600, 400), 0)
        font = ImageFont.truetype("C:/Windows/Fonts/" + BOLD, 200)
        ImageDraw.Draw(ink).text((40, 60), text, font=font, fill=255)
        ink = ink.crop(ink.getbbox())
        reg = self.reg
        ink = ink.resize((round(wide * reg.sx), round(size * reg.sy)), Image.LANCZOS)
        px, py = reg.p(*self.at(x, y))
        reg.img.paste(Image.new("RGBA", ink.size, colour + (255,)), (round(px), round(py - ink.height / 2)), ink)


def frame(view, half, low, high, r):
    """A screen's frame: a shade off the face, its line round it."""
    view.box(-half, half, low, high, FRAME, r=r, line=LINE, width=0.42)


def lower():
    view = View(L.REGIONS["lower"], L.LOWER_VIEW, MATT)
    f, lip = L.FRAME, L.EDGE["lip"]
    view.box(-L.HALF + lip - 0.1, L.HALF - lip + 0.1, lip - 0.1, 80.0, None, r=L.CORNER["front"] - lip, line=LINE, width=0.34)
    frame(view, f["half"], *f["y"], f["r"])
    for name in ("start", "select"):
        x, y, wide = L.WORDS[name]
        view.word(name.upper(), 1.75, x, y, wide=wide)
    return view.reg


def upper():
    view = View(L.REGIONS["upper"], L.UPPER_VIEW, MATT)
    d, f, s, p = L.LID, L.LID_FRAME, L.SPEAKERS, L.PADS
    wall, top = L.HALF - d["wall"], d["v"][1] - d["wall"]
    for way in (1, -1):
        view.line([(way * (wall + 0.1), 0.0), (way * (wall + 0.1), top)], LINE, 0.4)
        for v in p["v"]:
            view.box(way * p["x"] - p["size"] / 2, way * p["x"] + p["size"] / 2, v - p["size"] / 2, v + p["size"] / 2, None, r=0.7, line=SOFT, width=0.22)
        for a in (-1, 0, 1):
            for b in (-1, 1):
                view.dot(way * s["x"] + a * s["dx"], s["v"] + b * s["dv"], s["r"], HOLE)
    frame(view, f["half"], *f["v"], f["r"])
    return view.reg


def front():
    view = View(L.PARTS["front"], L.FRONT_VIEW, GLOSS)
    v, c, p = L.VOLUME, L.COVER, L.PHONES
    view.box(*v["x"], *v["z"], (70, 72, 80), r=0.3)
    for text, (x, z) in zip(("\u2013", "VOL.", "+"), v["words"]):
        view.word(text, 2.0, x, z)
    view.line([(c["x"][0], -3.0), (c["x"][0], c["top"]), (c["x"][1], c["top"]), (c["x"][1], -3.0)], LINE, 0.42)
    x, z, r = p["ring"]
    view.box(p["x"][0] - 0.4, p["x"][1] - 1.0, p["z"][0] - 0.4, p["z"][1] + 0.4, (176, 178, 186), r=0.5)
    view.dot(x, z, r + 0.4, (176, 178, 186))
    view.box(p["x"][0], x, *p["z"], HOLE, r=0.3)
    view.dot(x, z, r, HOLE)
    x, z = p["mark"]
    view.reg.draw.arc(view.reg.box(x - view.x0 - 0.85, view.y1 - z - 0.85, x - view.x0 + 0.85, view.y1 - z + 0.85), 150, 390, fill=INK + (255,), width=view.reg.width(0.3))
    for way in (1, -1):
        view.box(x + way * 0.75 - 0.25, x + way * 0.75 + 0.25, z - 0.85, z, INK, r=0.2)
    return view.reg


def right():
    view = View(L.PARTS["right"], L.RIGHT_VIEW, GLOSS)
    p, s = L.POWER, L.STYLUS
    view.box(*p["y"], *p["z"], (178, 180, 188), r=0.4)
    view.box(p["y"][0] + 0.3, p["y"][1] - 0.3, p["z"][0] + 0.3, p["z"][1] - 0.3, (112, 114, 122), r=0.3)
    view.word("POWER", 2.0, *p["word"])
    view.box(s["y"] - 3.0, s["y"] + 3.0, -4.0, s["z"] + 3.0, LINE, r=3.0)
    view.box(s["y"] - 2.65, s["y"] + 2.65, -4.0, s["z"] + 2.65, (74, 76, 84), r=2.65)
    return view.reg


def back():
    view = View(L.PARTS["back"], L.FRONT_VIEW, GLOSS)              # seen from behind: x runs to its left
    for name, r in (("SLOT1", 0.4), ("JACK", 0.7)):
        d = getattr(L, name)
        x0, x1 = -d["x"][1], -d["x"][0]
        view.box(x0 - 0.3, x1 + 0.3, d["z"][0] - 0.3, d["z"][1] + 0.3, LINE, r=r)
        view.box(x0, x1, *d["z"], HOLE, r=r)
    for x in L.STRAPS:
        view.box(-x - 1.4, -x + 1.4, 2.2, 4.8, (92, 94, 102), r=0.4)
    return view.reg


def under():
    """Its underside as it's read, the hinge at the top: the battery's cover on the right, the stylus on the left."""
    w, h = 2 * L.HALF, L.DEPTH
    view = View(L.PARTS["under"], (0.0, w, 0.0, h), GLOSS)
    small = shade(GLOSS, -0.13)
    stamp(view.reg, mask("nintendo_ds_lite_logo.svg", 220), 73.0, 25.0, 4.6, shade(GLOSS, -0.2))
    for k, wide in enumerate((44, 47, 42, 46, 40, 30)):
        view.box(51.0, 51.0 + wide, h - 32.8 - k * 2.4, h - 31.6 - k * 2.4, small)
    view.box(97.0, 129.0, 10.0, 56.0, None, r=1.6, line=SOFT, width=0.4)
    view.dot(112.0, 13.5, 1.5, SOFT)
    view.word("SLOT-1", 2.0, w / 2, 62.0, small)
    view.word("SLOT-2", 2.0, w / 2, 11.5, small)
    for y in (13.0, 61.0):
        view.dot(9.0, y, 2.4, SOFT)
    return view.reg


def lid():
    v1 = L.LID["v"][1]
    view = View(L.PARTS["lid"], (0.0, 2 * L.HALF, 0.0, v1), GLOSS)
    for low in (22.6, 36.0):                                       # the two screens, raised: a light line and a dark one round each
        for grow, tone in ((0.0, SOFT), (0.55, (250, 249, 242)), (1.1, SOFT)):
            view.box(L.HALF - 6.9 + grow, L.HALF + 6.9 - grow, low + grow, low + 12.2 - grow, None, r=2.4 - grow, line=tone, width=0.42)
    return view.reg


def letter(name):
    r = L.KEY["r"]
    view = View(L.PARTS["key_" + name], (-r, r, -r, r), PART_TONES["matt"])
    view.word(name.upper(), 4.4, 0.0, 0.1)
    return view.reg


def mic():
    view = View(L.PARTS["mic"], (0.0, 4.6, 0.0, 2.0), MATT)
    view.word("MIC.", 1.5, 0.3, 1.0, SOFT, wide=3.9)
    return view.reg


def dpad():
    d = L.DPAD
    far, long, wide = d["dash"]
    view = View(L.PARTS["dpad"], (-d["arm"], d["arm"], -d["arm"], d["arm"]), PART_TONES["matt"])
    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        view.box(x * far - (long if x else wide) / 2, x * far + (long if x else wide) / 2, y * far - (long if y else wide) / 2, y * far + (long if y else wide) / 2, INK, r=wide / 2 - 0.01)
    return view.reg


def sheet(regions, swatches, tones, ground):
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), ground)
    for region in regions:
        region.paste(image)
    draw = ImageDraw.Draw(image)
    for name, (x, y) in swatches.items():
        draw.rectangle([x - 14, y - 14, x + 13, y + 13], fill=tones[name])
    return image


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    sheets = dict(print=sheet([lower(), upper()], L.SWATCHES, TONES, MATT),
                  parts=sheet([front(), right(), back(), under(), lid(), mic(), dpad()] + [letter(n) for n in L.KEYS], L.PART_SWATCHES, PART_TONES, GLOSS), still=Screens(made_up).frame(0))
    for name, image in sheets.items():
        path = os.path.join(out, f"ds_lite_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
