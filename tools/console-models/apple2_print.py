"""The Apple II card's printing, for the console theme's Apple II model (tools/console-models/apple2.py). apple2_layout.py has
the measurements and where each part is in the atlas.

Writes two images into a folder:
- apple2_print.png: the computer seen from above (the badge, the lid's joints, the channel in front of it, the panels let into
  it, each key's top with its legend, the power light in its window), its side with the vents, its back with its sockets; the
  drives' fronts, their side and their top; the monitor's strip of signs, its back; the floppy's two sides; swatches. The
  rainbow apple and the words apple, //e and disk II are the real ones (apple2_lettering.svg); the keys' legends are Arial, set
  out as on the UK keys.
- apple2_screen.png: the glass at VIDEO_PX with the banner on it: the still of the model's `video` material, and the first and
  last frame of its video (apple2_screens.py draws it).

`apple` is the apple the IIGS's card draws (apple2gs_print.py). Run this with the system Python (Pillow, numpy, scipy):

    python tools/console-models/apple2_print.py <out folder>
"""

import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apple2_layout as L  # noqa: E402
import apple2_screens as S  # noqa: E402
from atari7800_print import margin  # noqa: E402
from psp_print import ship  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
CASE, FRONT, INK, WHITE = C["case"], C["front"], C["ink"], C["white"]
RAINBOW = [(97, 187, 70), (253, 184, 39), (245, 130, 31), (224, 58, 62), (150, 61, 151), (0, 157, 220)]     # `apple`'s

SLANT = tuple((a + b) // 2 for a, b in zip(CASE, FRONT))                 # a face that leans half towards the viewer


def tone(k, colour):
    return tuple(min(255, round(v * k)) for v in colour)


def apple(reg, cx, cy, h, fill=None, outline=None, width=0.3, rainbow=False):
    """Apple's apple, h tall, its middle at (cx, cy): the body with its bite and the leaf; striped like the rainbow
    logo, filled, or outlined."""
    mask = Image.new("L", reg.img.size, 0)
    d = ImageDraw.Draw(mask)
    w = h * 0.94
    d.ellipse(reg.box(cx - w / 2, cy - h * 0.3, cx + w * 0.04, cy + h / 2), fill=255)
    d.ellipse(reg.box(cx - w * 0.04, cy - h * 0.3, cx + w / 2, cy + h / 2), fill=255)
    d.ellipse(reg.box(cx - w * 0.13, cy + h * 0.41, cx + w * 0.13, cy + h * 0.56), fill=0)    # the dip at its foot
    d.ellipse(reg.box(cx + w * 0.3, cy - h * 0.1, cx + w * 0.68, cy + h * 0.28), fill=0)      # the bite
    d.ellipse(reg.box(cx - w * 0.2, cy - h * 0.38, cx + w * 0.12, cy - h * 0.2), fill=0)      # the dip at its top
    d.polygon([reg.p(cx + w * 0.02, cy - h * 0.34), reg.p(cx + w * 0.28, cy - h * 0.62),
               reg.p(cx + w * 0.06, cy - h * 0.5)], fill=255)                                  # the leaf
    if rainbow:
        bands = Image.new("RGBA", reg.img.size, (0, 0, 0, 0))
        db = ImageDraw.Draw(bands)
        top, bottom = cy - h * 0.62, cy + h / 2
        for k, colour in enumerate(RAINBOW):
            y0 = top + (bottom - top) * (0.0 if k == 0 else 0.33 + (k - 1) * 0.134)
            y1 = top + (bottom - top) * (0.33 + k * 0.134)
            db.rectangle(reg.box(cx - w, y0, cx + w, y1), fill=colour + (255,))
        reg.img.paste(bands, (0, 0), mask)
    elif fill is not None:
        reg.img.paste(fill, (0, 0), mask)
    if outline is not None:
        edge = mask.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0)
        edge = edge.filter(ImageFilter.MaxFilter(max(1, round(width * reg.sx)) | 1))
        reg.img.paste(outline, (0, 0), edge)


# ---- The faces, drawn in the machines' millimetres -------------------------------------------------------------------

class View(Region):
    """A region of the model's faces, drawn in millimetres: x from x0, and y up from y0, its foot."""

    def __init__(self, name, x0, x1, y0, y1, ground):
        super().__init__(L.REGIONS[name], x1 - x0, y1 - y0, ground)
        self.at = lambda x, y: (x - x0, y1 - y)

    def shape(self, points, fill):
        self.poly([self.at(*p) for p in points], fill)

    def fill(self, x0, x1, y0, y1, colour, r=0.0):
        (ax, ay), (bx, by) = self.at(x0, y1), self.at(x1, y0)
        self.rect_(ax, ay, bx, by, colour, r=r)

    def dot(self, x, y, r, colour):
        self.circle(*self.at(x, y), r, colour)

    def stroke(self, points, width, colour):
        """A line, its ends and its corners round."""
        self.line([self.at(*p) for p in points], colour, width)
        for p in points:
            self.dot(*p, width / 2, colour)

    def words(self, text, size, x, y, colour, anchor="ls", face="arial.ttf", bold=0.0):
        """bold: how much thicker than its face its strokes are, each side, so that a legend holds in the grid."""
        font = ImageFont.truetype(FONTS + face, max(1, round(size * self.sx)))
        self.draw.text(self.p(*self.at(x, y)), text, font=font, fill=colour, anchor=anchor, stroke_width=round(bold * self.sx),
                       stroke_fill=colour)

    def fitted(self, text, ends, foot, tall, colour, face):
        """A word between its ends across, its capitals tall."""
        size, font = tall / 0.72, None
        while font is None or font.getlength(text) > (ends[1] - ends[0]) * self.sx:
            size *= 0.98
            font = ImageFont.truetype(FONTS + face, max(1, round(size * self.sx)))
        self.draw.text(self.p(*self.at(ends[0], foot)), text, font=font, fill=colour, anchor="ls")

    def mask(self, name, ends, foot, top):
        """Where one of the real words (or the apple) is, between its ends across, from its foot to its top."""
        loops = L.outlines(name)
        wide, down = (max(p[k] for loop in loops for p in loop) for k in (0, 1))
        mask = Image.new("L", self.img.size, 0)
        for loop in loops:
            one = Image.new("L", self.img.size, 0)
            points = [(ends[0] + x / wide * (ends[1] - ends[0]), top - y / down * (top - foot)) for x, y in loop]
            ImageDraw.Draw(one).polygon([self.p(*self.at(*p)) for p in points], fill=255)
            mask = ImageChops.difference(mask, one)
        return mask

    def lettering(self, name, ends, foot, top, colour):
        self.img.paste(colour + (255,), (0, 0), self.mask(name, ends, foot, top))

    def rainbow(self, ends, foot, top):
        """The rainbow apple, its six bands level."""
        bands = Image.new("RGBA", self.img.size, rgb(L.RAINBOW[0]) + (255,))
        paper = ImageDraw.Draw(bands)
        for band, colour in zip(L.BANDS, L.RAINBOW[1:]):
            y = self.p(*self.at(0.0, top - band / 10 * (top - foot)))[1]
            paper.rectangle([0, y, bands.width, bands.height], fill=rgb(colour) + (255,))
        self.img.paste(bands, (0, 0), self.mask("rainbow", ends, foot, top))

    def sunk(self, x0, x1, y0, y1, r, wide, ground, dark=0.86, light=1.07):
        """A shallow panel let into a face: its far and left edges in shade, its near and right ones catching the light."""
        self.fill(x0, x1, y0, y1, tone(light, ground), r=r)
        self.fill(x0, x1 - wide, y0 + wide, y1, tone(dark, ground), r=r)
        self.fill(x0 + wide, x1 - wide, y0 + wide, y1 - wide, ground, r=max(0.1, r - wide))

    def grain(self, x0, x1, y0, y1, colour, count, size):
        """The pebbled finish of a drive's front: small flecks, the same on every run."""
        rnd = random.Random(2)
        for _ in range(count):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            self.dot(x, y, size * rnd.uniform(0.5, 1.0), tone(rnd.choice((0.86, 1.14, 1.24)), colour))

    def place(self, atlas):
        self.paste(atlas)
        margin(atlas, self.rect)


# ---- The keys --------------------------------------------------------------------------------------------------------

ARROWS = dict(left=(-1, 0), right=(1, 0), up=(0, 1), down=(0, -1))


def arrow(view, name, x, y):
    """A cursor key's arrow, its middle at (x, y): a line with a solid head."""
    dx, dy = ARROWS[name]
    view.stroke([(x - 2.2 * dx, y - 2.2 * dy), (x + 0.6 * dx, y + 0.6 * dy)], 0.55, INK)
    view.shape([(x + 2.6 * dx, y + 2.6 * dy), (x + 0.4 * dx + 1.3 * dy, y + 0.4 * dy + 1.3 * dx),
                (x + 0.4 * dx - 1.3 * dy, y + 0.4 * dy - 1.3 * dx)], INK)


def hollow_arrow(view, x, y, way, ground):
    """Shift's arrow, or Caps Lock's (way -1), in outline, its middle at (x, y)."""
    for d, colour in ((0.0, INK), (0.55, ground)):
        view.shape([(x, y + way * (2.3 - 1.3 * d)), (x + 2.3 - 2.2 * d, y + way * (0.1 + d)), (x - 2.3 + 2.2 * d, y + way * (0.1 + d))], colour)
        view.shape([(x - 1.1 + d, y + way * 0.8), (x + 1.1 - d, y + way * 0.8), (x + 1.1 - d, y + way * (-1.9 + d)),
                    (x - 1.1 + d, y + way * (-1.9 + d))], colour)


def key_apple(view, x, y, filled, ground):
    """The apple keys' apple, its middle at (x, y): solid, or in outline."""
    view.lettering("rainbow", (x - 1.9, x + 1.9), y - 2.2, y + 2.2, INK)
    if not filled:
        mask = view.mask("rainbow", (x - 1.9, x + 1.9), y - 2.2, y + 2.2)
        thin = mask.filter(ImageFilter.MinFilter(2 * round(0.42 * view.sx) + 1))
        view.img.paste(ground + (255,), (0, 0), thin)


def legend(view, key, x, y0, y1, ground):
    """A key's legend, on its top from its left edge x, between its front y0 and its back y1."""
    text, top = key.legend, y1 - 2.6
    if text in ARROWS:
        arrow(view, text, x + 4.2, top - 0.6)
    elif text in ("open", "solid"):
        key_apple(view, x + 4.0, top - 0.8, text == "solid", ground)
    elif text in ("shift", "caps"):
        hollow_arrow(view, x + 4.6, top - 1.0, 1 if text == "shift" else -1, ground)
    elif text == "tab":
        view.stroke([(x + 2.4, top - 0.6), (x + 5.8, top - 0.6)], 0.5, INK)
        view.shape([(x + 7.0, top - 0.6), (x + 5.0, top + 0.6), (x + 5.0, top - 1.8)], INK)
        view.stroke([(x + 7.5, top + 0.9), (x + 7.5, top - 2.1)], 0.5, INK)
    elif "\n" in text:
        upper, lower = text.split("\n")
        view.words(upper[0], 4.0, x + 2.6, top - 1.6, INK, bold=0.1)
        view.words(lower, 4.0, x + 2.6, y0 + 1.7, INK, bold=0.1)
        if len(upper) > 1:                             # 3 has the pound and, smaller beside it, the hash
            view.words(upper[1], 3.2, x + 7.6, top - 1.4, INK, bold=0.05)
    elif len(text) == 1:
        view.words(text, 4.3, x + 2.4, top - 1.9, INK, bold=0.12)
    else:
        view.words(text, 3.3, x + 2.2, top - 1.2, INK, bold=0.08)


def key_top(view, x0, x1, y0, y1, colour):
    """A key's top seen from above: its sides' colour, its face, a paler line round it where its edges catch the light, and the
    hollow's shade down its left."""
    view.fill(x0 - 0.8, x1 + 0.8, y0 - 0.8, y1 + 0.8, tone(1.1, colour), r=1.6)
    view.fill(x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, colour, r=1.4)


def key_tops(view):
    """Every key's top, where it is seen from above: what stands h off the deck is that much nearer the front."""
    cos, sin = 1 / (1 + L.RISE ** 2) ** 0.5, L.RISE / (1 + L.RISE ** 2) ** 0.5
    place = lambda s, h: s * cos - h * sin  # noqa: E731
    for key in L.keyboard():
        (sf, hf), (sb, hb) = L.TOPS[key.row]
        x0, x1 = key.x + L.SIDE, key.x + key.w * L.U - L.SIDE
        y0, y1 = place(L.FEET[key.row] + sf, hf), place(L.FEET[key.row] + sb, hb)
        colour = C["space" if key.name == "space" else "key"]
        key_top(view, x0, x1, y0, y1, colour)
        if key.legend:
            legend(view, key, x0, y0, y1, colour)
    a, b, c = (L.MAIN + u * L.U for u in L.RETURN)
    y0, y1 = place(L.FEET[3] + L.TOPS[3][0][0], L.TOPS[3][0][1]), place(L.FEET[2] + L.TOPS[2][1][0], L.TOPS[2][1][1])
    step = place(L.FEET[2] + L.TOPS[2][0][0], L.TOPS[2][0][1])
    for d, colour in ((-0.8, tone(1.1, C["key"])), (0.5, C["key"])):
        view.fill(b + L.SIDE + d, c - L.SIDE - d, y0 + d, y1 - d, colour, r=1.4)
        view.fill(a + L.SIDE + d, c - L.SIDE - d, step + d, y1 - d, colour, r=1.4)
    x, y = a + L.SIDE + 6.6, y1 - 3.0
    view.stroke([(x, y + 1.0), (x, y - 0.8), (x - 2.4, y - 0.8)], 0.5, INK)
    view.shape([(x - 4.2, y - 0.8), (x - 2.2, y + 0.4), (x - 2.2, y - 2.0)], INK)
    (x0, x1), (s0, s1) = L.RESET["x"], L.RESET["s"]
    y0, y1 = place(s0 + 1.6, 3.2), place(s1 - 1.6, 3.2)
    key_top(view, x0 + 1.6, x1 - 1.6, y0, y1, C["key"])
    view.words("Reset", 3.6, (x0 + x1) / 2, (y0 + y1) / 2 + 0.6, INK, anchor="mm", bold=0.16)
    power_light(view, L.LIGHT.x + 0.4, L.LIGHT.x + L.U - 0.4, place(L.FEET[5] - 0.2, 4.2), place(L.FEET[5] + L.U - 1.6, 4.2))


def power_light(view, x0, x1, y0, y1):
    """The power light's window: the pale frame, the milky lens with the Enhanced machine's name on it, and the light behind it."""
    view.fill(x0, x1, y0, y1, tone(1.05, CASE), r=1.0)
    view.fill(x0 + 1.4, x1 - 1.4, y0 + 1.4, y1 - 1.4, tone(0.72, CASE), r=0.6)
    view.fill(x0 + 1.8, x1 - 1.8, y0 + 1.8, y1 - 1.8, C["lens"], r=0.4)
    view.fitted("Enhanced", (x0 + 2.6, x1 - 2.6), y1 - 5.6, 2.2, INK, "arialbi.ttf")
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - 1.4
    glow = view.layer()
    ImageDraw.Draw(glow).rounded_rectangle(view.box(*view.at(cx - 4.6, cy + 2.8), *view.at(cx + 4.6, cy - 2.8)), radius=2.0 * view.sx,
                                           fill=C["green"] + (190,))
    view.over(glow.filter(ImageFilter.GaussianBlur(1.0 * view.sx)))
    view.fill(cx - 3.4, cx + 3.4, cy - 1.7, cy + 1.7, C["green"], r=0.8)


# ---- The computer ----------------------------------------------------------------------------------------------------

def badge(view):
    """apple and //e, on their two brown plates."""
    y0, y1 = L.BADGE["y"]
    for x0, x1 in (L.BADGE["apple"], L.BADGE["model"]):
        view.fill(x0 - 0.5, x1 + 0.5, y0 - 0.5, y1 + 0.5, tone(0.8, CASE), r=L.BADGE["r"])
        view.fill(x0, x1, y0, y1, C["badge"], r=L.BADGE["r"])
    ends, (foot, top_) = L.WORDS["rainbow"]
    view.rainbow(ends, foot, top_)
    for name in ("apple", "iie"):
        ends, (foot, top_) = L.WORDS[name]
        view.lettering(name, ends, foot, top_, WHITE)


def lid_joints(view):
    """The lid's joints, down its two sides and across its front."""
    for side in (-1, 1):
        view.stroke([(side * x, y) for y, x in L.LID["x"]], 0.9, tone(0.42, CASE))
    x = L.LID["x"][0][1]
    view.stroke([(-x, L.LID["front"]), (x, L.LID["front"])], 0.7, tone(0.66, CASE))


def vents(view):
    """The slots' ends, where they run in over the top."""
    v, half = L.VENTS, L.HALF[1]
    for k in range(v["count"]):
        y = v["first"] + (v["last"] - v["first"]) * k / (v["count"] - 1)
        for side in (-1, 1):
            a, b, c = side * half, side * (half - v["reach"]), side * (half - v["reach"] + 6.5)
            view.fill(min(a, b), max(a, b), y - v["width"] / 2, y + v["width"] / 2, tone(0.5, CASE), r=v["width"] / 2.2)
            view.fill(min(b, c), max(b, c), y - v["width"] / 2 + 0.5, y + v["width"] / 2 - 0.5, C["well"], r=v["width"] / 2.6)


def above(name, y0, y1):
    """The computer's case from above, between y0 and y1."""
    view = View(name, -L.HALF[1], L.HALF[1], y0, y1, CASE)
    r, p = L.RECESS, L.PANEL
    view.sunk(*r["x"], *r["y"], r["r"], 1.3, CASE)
    for y, far, colour in ((0.0, L.CHAMFER[0], SLANT), (L.VALLEY[1], L.STEP, tone(0.94, SLANT)),
                           (L.VALLEY[0] - 5.0, L.VALLEY[0] - 2.6, tone(0.92, CASE))):         # the front's slant, the lid's foot, the deck's end
        view.fill(-L.HALF[1], L.HALF[1], y, far, colour)
    view.sunk(-p["half"], p["half"], *p["y"], p["r"], 2.0, CASE, dark=0.9)
    lid_joints(view)
    vents(view)
    return view


def front_top():
    """The computer's top in front of the drives: the badge and the keyboard."""
    view = above("top", 0.0, L.TOP_BACK)
    badge(view)
    x0, x1, s0, s1 = L.RESET["well"]
    view.fill(x0 - 0.8, x1 + 0.8, (s0 - 0.8) * 0.977, (s1 + 0.8) * 0.977, tone(0.78, CASE), r=1.0)
    key_tops(view)
    return view


def end():
    """The computer's ends, seen from its right (the left is its mirror image): the vents, running up over the slanting edge."""
    view = View("side", 0.0, L.DEPTH, 0.0, L.HEIGHT, CASE)
    v = L.VENTS
    for k in range(v["count"]):
        y, half = v["first"] + (v["last"] - v["first"]) * k / (v["count"] - 1), v["width"] / 2
        view.fill(y - half - 0.5, y + half + 0.5, v["foot"] - 0.5, L.HEIGHT + 6.0, tone(1.08, CASE), r=half)
        view.fill(y - half, y + half, v["foot"], L.HEIGHT + 6.0, tone(0.62, CASE), r=half)
        view.fill(y - half + 0.7, y + half - 0.7, v["foot"] + 1.6, L.HEIGHT - 4.0, C["vent"], r=half - 0.8)
    return view


def back():
    """The computer's back: the metal panel with its numbered openings, the sockets and the power supply."""
    view = View("back", -L.HALF[1], L.HALF[1], 0.0, L.HEIGHT, CASE)
    (x0, x1), (z0, z1) = L.BACK_PANEL["x"], L.BACK_PANEL["z"]
    plate = tone(1.25, C["base"])
    view.fill(x0 - 1.0, x1 + 1.0, z0, z1 + 20.0, tone(0.6, CASE))
    view.fill(x0, x1, z1 + 1.0, z1 + 21.0, CASE)
    view.fill(x0, x1, z0, z1, plate)
    for x, wide, low, high in ((-86.0, 15.0, 42.0, 84.0), (-63.0, 15.0, 42.0, 84.0), (-36.0, 15.0, 55.0, 84.0), (-36.0, 15.0, 20.0, 48.0),
                               (-14.0, 15.0, 34.0, 84.0), (9.0, 15.0, 55.0, 84.0), (9.0, 15.0, 20.0, 48.0), (34.0, 15.0, 34.0, 84.0),
                               (107.0, 52.0, 68.0, 84.0)):
        view.sunk(x - wide / 2, x + wide / 2, low, high, 1.6, 0.8, plate)
    for x, low, high in ((-132.0, 44.0, 82.0), (-108.0, 44.0, 82.0), (57.0, 36.0, 82.0)):
        view.fill(x - 5.0, x + 5.0, low, high, C["black"], r=1.0)
    view.fill(-141.0, -72.0, 17.0, 32.0, C["black"], r=2.0)
    for x, r in ((-132.0, 4.6), (-119.0, 3.4), (-110.0, 3.4)):
        view.dot(x, 24.4, r, C["metal"])
        view.dot(x, 24.4, r * 0.5, C["black"])
    view.fill(-102.0, -75.0, 19.0, 30.0, C["metal"], r=1.0)
    view.fill(-97.0, -80.0, 21.4, 27.6, C["white"], r=2.0)
    (a, b), (low, high) = L.POWER_PANEL["x"], L.POWER_PANEL["z"]
    view.fill(a, b, low, high, tone(0.96, CASE), r=1.0)
    view.fill(a + 6.0, a + 38.0, 15.0, 35.0, C["black"], r=4.0)
    view.fill(b - 20.0, b - 6.0, 18.0, 48.0, C["black"], r=1.0)
    return view


# ---- The drives ------------------------------------------------------------------------------------------------------

def drive_front(n):
    """A drive's front: its pebbled upper half and its smooth lower one, the band between them, and drive n's words."""
    (w, _, h), p, b, d = L.DRIVE["size"], L.DRIVE["panel"], L.DRIVE["band"], L.DRIVE_WORDS
    view, panel, rough = View(f"drive{n}", -w / 2, w / 2, 0.0, h, FRONT), C["panel"], C["rough"]
    half, (z0, z1), (low, high) = p["half"], p["z"], b["z"]
    view.fill(-half, half, z0, z1, panel, r=p["r"])
    view.fill(-half, half, high, z1 - 2.0, rough)
    view.grain(-half + 1.0, half - 1.0, low, z1 - 1.2, rough, 5200, 0.42)
    view.fill(d["patch"][0], d["patch"][1], d["patch"][2], z1 - 0.6, panel, r=2.0)
    view.fill(-half, half, high - 0.5, high + 0.5, tone(1.5, rough))
    view.fill(-half, half, low - 0.4, low + 0.3, tone(0.6, rough))
    (x0, x1), (g0, g1) = L.DRIVE["gap"]["x"], L.DRIVE["gap"]["z"]
    for x in (x0, x1):                                                    # the joint round the flap, and the hollow's bright rim
        view.fill(x - 0.35, x + 0.35, low, g1, C["inside"])
        view.fill(x - 0.3, x + 0.3, g0, low, tone(1.7, panel))
    view.fill(x0, x1, g1 - 0.35, g1 + 0.35, C["inside"])
    view.fill(x0, x1, g0 - 0.3, g0 + 0.3, tone(2.0, panel))
    view.lettering("disk_ii", *d["disk_ii"][:1], *d["disk_ii"][1], WHITE)
    view.rainbow(d["rainbow"][0], *d["rainbow"][1])
    x0, x1, foot, top_ = d["number"]
    view.fitted("DRIVE", (x0, x1), foot, top_ - foot, WHITE, "GOTHIC.TTF")
    x0, x1, foot, top_ = d["digit"]
    view.words(str(n), (top_ - foot) / 0.72, x1 + (1.4 if n == 2 else 0.0), foot, WHITE, anchor="rs", face="GOTHIC.TTF", bold=0.16)
    x0, x1, foot, top_ = d["use"]
    view.fitted("IN USE", (x0, x1), foot, top_ - foot, WHITE, "arial.ttf")
    x0, x1, foot, top_ = d["arrow"]
    view.shape([(x0, foot), (x0, top_), (x1, (foot + top_) / 2)], WHITE)
    x, z, r = L.DRIVE["lamp"]
    view.dot(x, z, L.DRIVE["hole"], C["inside"])
    for joint in (-53.4, 52.0):                                           # the case's foot is a part of its own
        view.fill(joint - 0.4, joint + 0.4, 0.0, z0, tone(0.55, FRONT))
    return view


def drive_side():
    """A drive's side: its nine slots, running up over the edge."""
    _, deep, h = L.DRIVE["size"]
    view, v = View("drive_side", 0.0, deep, 0.0, h, CASE), L.DRIVE["vents"]
    for k in range(v["count"]):
        y, half = v["first"] + (v["last"] - v["first"]) * k / (v["count"] - 1), v["width"] / 2
        view.fill(y - half, y + half, v["foot"], h + 4.0, tone(0.55, CASE), r=half)
    return view


def drive_top():
    """A drive's top: its two shallow panels, and its slots' ends."""
    w, deep, _ = L.DRIVE["size"]
    view, v = View("drive_top", -w / 2, w / 2, 0.0, deep, CASE), L.DRIVE["vents"]
    for x0, x1, y0, y1 in L.DRIVE["panels"]:
        view.sunk(x0, x1, y0, y1, 5.0, 1.6, CASE)
    for k in range(v["count"]):
        y, half = v["first"] + (v["last"] - v["first"]) * k / (v["count"] - 1), v["width"] / 2
        for x0, x1 in ((-w / 2 - 4.0, v["reach"] - w / 2), (w / 2 - v["reach"], w / 2 + 4.0)):
            view.fill(x0, x1, y - half, y + half, tone(0.42, CASE), r=half)
    return view


# ---- The monitor -----------------------------------------------------------------------------------------------------

def strip():
    """The strip down the front's right side: its joint, the two raised signs, and the badge."""
    m = L.MONITOR
    view = View("strip", m["strip"] - 4.0, m["half"], 0.0, m["tall"], FRONT)
    view.fill(m["strip"] - 0.55, m["strip"] + 0.55, 0.0, m["tall"], tone(0.6, FRONT))
    for x, z in m["signs"]:
        for d, k in ((0.0, 0.86), (0.7, 1.03)):
            view.fill(x - 5.8 + d, x + 5.8 - d, z - 5.8 + d, z + 5.8 - d, tone(k, FRONT), r=0.6)
        for r, k in ((3.9, 0.84), (3.1, 1.03)):
            view.dot(x, z, r, tone(k, FRONT))
        view.fill(x - 0.4, x + 0.4, z - 2.2, z + 2.2, tone(0.84, FRONT))
    x0, x1, z0, z1 = m["badge"]
    view.fill(x0 - 0.6, x1 + 0.6, z0 - 0.6, z1 + 0.6, tone(0.7, FRONT), r=1.4)
    view.fill(x0, x1, z0, z1, C["white"], r=1.2)
    view.rainbow((x0 + 2.6, x1 - 2.6), z0 + 1.2, z1 - 1.4)
    return view


def rear():
    """The monitor's back: the hollow with the vents over the box, and the plate with the sockets under it."""
    m, grey = L.MONITOR, C["housing"]
    view = View("rear", -m["half"], m["half"], 0.0, m["tall"], CASE)
    view.shape([(-88.0, 255.0), (147.0, 255.0), (152.0, 196.0), (-95.0, 196.0)], tone(0.92, CASE))
    view.fill(-10.0, 76.0, 208.0, 244.0, tone(0.92, grey), r=1.0)
    for start in (-74.0, 78.0):
        for k in range(14):
            x = start + 4.4 * k
            view.fill(x, x + 1.9, 210.0, 243.0, C["well"])
    view.fill(-102.0, 152.0, 22.0, 70.0, grey, r=2.0)
    view.fill(-96.0, -44.0, 30.0, 54.0, C["black"], r=8.0)
    for x, r in ((-15.0, 5.4), (11.0, 5.4), (38.0, 5.0), (65.0, 8.0)):
        view.dot(x, 42.0, r, C["black"])
    return view


def housing():
    """The box on the monitor's back, with the apple's badge."""
    h = L.MONITOR["housing"]
    (x0, x1), (z0, z1) = h["x"], h["z"]
    view = View("housing", -x1, -x0, z0, z1, C["housing"])
    view.fill(0.0, 18.0, 122.0, 140.0, C["white"], r=1.4)
    view.rainbow((3.2, 14.8), 123.6, 138.4)
    return view


# ---- The floppy ------------------------------------------------------------------------------------------------------

def disk_side(rect, label):
    """One side of the floppy, the edge that goes in first at the top: its black jacket, the hub, the index hole, the slot for the
    drive's head and the notch; and on the label's side the label, along the near edge."""
    s = L.DISK["size"]
    reg, c, jacket = Region(rect, s, s, C["jacket"]), s / 2, C["jacket"]
    reg.rect_(1.2, 1.2, s - 1.2, s - 1.2, tone(1.15, jacket))
    reg.circle(c, c, 19.4, tone(2.2, jacket))
    reg.circle(c, c, 17.4, (112, 80, 54))
    reg.circle(c, c, 14.4, (150, 152, 156))
    reg.circle(c, c, 13.6, (10, 10, 12))
    side = 1 if label else -1
    reg.circle(c + side * 26.0, c - 7.0, 3.2, (112, 80, 54))
    reg.rect_(c - 6.4, 4.0, c + 6.4, c - 24.0, (112, 80, 54), r=6.4)
    edge = s if label else 0.0
    reg.rect_(min(edge, edge - side * 4.0), 26.0, max(edge, edge - side * 4.0), 33.0, (4, 4, 5))
    if not label:
        return reg
    art = Image.new("RGB", (1000, 300), (244, 241, 230))
    d = ImageDraw.Draw(art)
    for k, colour in enumerate(L.RAINBOW):
        d.rectangle([0, 262 + 7 * k, 1000, 268 + 7 * k], fill=rgb(colour))
    d.rectangle([0, 0, 1000, 170], fill=(24, 34, 84))
    ship(d, 130, 84, 4.4, (255, 255, 255), (255, 176, 48))
    big, small = (ImageFont.truetype(FONTS + name, size) for name, size in (("ariblk.ttf", 132), ("arialbd.ttf", 54)))
    d.text((590, 82), "ODYSSEY", font=big, fill=(255, 222, 92), anchor="mm")
    d.text((500, 216), "APPLE II  ·  SIDE 1", font=small, fill=(44, 44, 56), anchor="mm")
    x0, y0, x1, y1 = reg.box(9.0, s - 37.0, s - 9.0, s - 5.0)
    reg.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    return reg


# ---- The atlas -------------------------------------------------------------------------------------------------------

def print_atlas():
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
    for view in (front_top(), above("lid", L.TOP_BACK, L.DEPTH), end(), back(), drive_front(1), drive_front(2), drive_side(),
                 drive_top(), strip(), rear(), housing()):
        view.place(image)
    for name, label in (("disk_top", True), ("disk_bottom", False)):
        disk_side(L.REGIONS[name], label).paste(image)
        margin(image, L.REGIONS[name])
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 18, y - 18, x + 17, y + 17], fill=C[name])
    return image


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, image in (("apple2_print.png", print_atlas()), ("apple2_screen.png", S.glass_image(S.banner()))):
        path = os.path.join(out, name)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
