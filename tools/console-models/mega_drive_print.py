"""The Mega Drive's printing and its cartridge label, for the console theme's models (mega_drive.py, mega_drive_pad.py,
mega_drive_cartridge.py). mega_drive_layout.py has the measurements and where each part is in the two atlases.

Writes five images into a folder:
- megadrive_print.png: what is printed on the console: the control panel (its legends, read off the flattened photograph),
  the cream POWER strip, the two controller sockets in their recess, the back's sockets, SEGA's mark, the made-up game's
  label for the cartridge the focused clip puts in, and swatches. The panel's and the mark's ground is the console's own
  black with the light in it (mega_drive_layout.sheen), so it meets the parts round it without an edge.
- megadrive_pad.png: the control pad's face from above, and swatches.
- megadrive_odyssey.png: the card's cartridge label at full size, in the layout of mega_drive_label.png with a made-up game,
  Odyssey (space, the ship, the ringed planet, its title) over a band of its own (the grid, the grey border with its bump,
  SEGA and MEGA DRIVE in plain lettering).
- megadrive_label.png and megadrive_band.png: mega_drive_label.png as plain RGB, and its bottom band (the grid and the MEGA
  DRIVE logo under the grey border), for the cartridge template, whose art shows above it. What's above the border's curve
  is painted the border's grey, so filtering never brings the label's art in at the edge.

Run it with the system Python (Pillow) and ImageMagick (SEGA's mark):

    python tools/console-models/mega_drive_print.py <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mega_drive_layout as L  # noqa: E402
from dreamcast_print import mask, stamp  # noqa: E402
from windows_pc_print import Region  # noqa: E402

FONTS = "C:/Windows/Fonts/"
LEGEND = (222, 223, 224)

# The label's grey border, in the label's pixels (600 x 500): straight at its sides, with a bump under the SEGA badge.
LABEL_SIZE = (600, 500)
BAND_TOP = 356


def border_top(x):
    """The row where the label's grey border starts, at column x (as mega_drive_cartridge.py has it)."""
    return 393.5 - 27.5 * math.exp(-((x - 300) / 62) ** 2)


def is_grey(rgb):
    """The label's grey border (about #8E8785), not the beige art or the black grid."""
    r, g, b = rgb
    return 120 < r < 185 and abs(r - g) < 12 and abs(g - b) < 14


def rgb(hex_colour):
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))


def linear(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def srgb(v):
    return round(255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))


def black_at(y, height, yaw, pitch):
    """The console's black where its top, height(y) high, is at y, with the light in it: the vertex colours' own (lit())."""
    lean = (height(y + 1.0) - height(y - 1.0)) / 2.0
    share = L.sheen("body", L.seen(L.unit((0.0, -lean, 1.0)), yaw, pitch))
    return tuple(srgb(linear(c) * share) for c in rgb(L.COLOURS["body"]))


def grounded(name, w, h, top_y, height, yaw, pitch):
    """A region of the top, its ground the console's black with the light in it."""
    reg = Region(L.REGIONS[name], w, h, (0, 0, 0))
    steps = 60
    for k in range(steps):
        reg.rect_(0, h * k / steps, w, h * (k + 1) / steps + 0.1, black_at(top_y - h * (k + 0.5) / steps, height, yaw, pitch))
    return reg


def caps(reg, s, cap, x, y, ink=LEGEND, font="arial.ttf", stretch=1.0, turn=0.0):
    """Text whose capitals are cap high, its middle at (x, y), stretched across and turned (degrees anticlockwise)."""
    face = ImageFont.truetype(FONTS + font, max(1, round(cap / 0.716 * reg.sy)))
    left, top, right, bottom = face.getbbox(s, anchor="ls")
    pad = 4
    layer = Image.new("L", (right - left + 2 * pad, face.size + 2 * pad), 0)
    base = pad + round(cap * reg.sy) + (face.size - round(cap * reg.sy)) // 2
    ImageDraw.Draw(layer).text((pad - left, base), s, font=face, fill=255, anchor="ls")
    middle = base - cap * reg.sy / 2
    layer = layer.crop((0, round(middle - layer.height / 2), layer.width, round(middle + layer.height / 2)))
    layer = layer.resize((round(layer.width * stretch * reg.sx / reg.sy), layer.height), Image.LANCZOS)
    if turn:
        layer = layer.rotate(turn, resample=Image.BICUBIC, expand=True)
    px, py = reg.p(x, y)
    reg.img.paste(Image.new("RGBA", layer.size, tuple(ink) + (255,)), (round(px - layer.width / 2), round(py - layer.height / 2)), layer)


# ---- The console -------------------------------------------------------------------------------------------------------

def panel(yaw, pitch):
    """The control panel: the volume's scale, ON and OFF, POWER, RESET, VOLUME under its headphones."""
    (x0, x1), (y0, y1) = L.PANEL["x"], L.PANEL["y"]
    reg = grounded("panel", x1 - x0, y1 - y0, y1, L.panel_z, yaw, pitch)
    at = lambda x, y: (x - x0, y1 - y)  # noqa: E731
    for k in range(11):
        y = -49.6 - 1.83 * k
        reg.line([at(-109.8, y), at(-108.4, y)], LEGEND, 0.3)
    for s, x, y in (("10", -111.9, -49.6), ("5", -111.3, -59.0), ("0", -111.2, -67.9)):
        caps(reg, s, 2.0, *at(x, y), stretch=1.1)
    caps(reg, "VOLUME", 2.25, *at(-97.7, -93.7), stretch=1.05)
    hx, hy = at(-107.8, -93.4)                             # the headphones over it
    reg.draw.arc(reg.box(hx - 2.6, hy - 2.7, hx + 2.6, hy + 3.4), 180, 360, fill=LEGEND, width=reg.width(0.55))
    for side in (-1, 1):
        reg.rect_(hx + side * 2.2 - 0.65, hy + 0.2, hx + side * 2.2 + 0.65, hy + 2.3, LEGEND, r=0.5)
    caps(reg, "ON", 2.2, *at(-81.0, -59.7))
    caps(reg, "OFF", 2.2, *at(-60.3, -59.6))
    for x in (-72.1, -68.1):
        reg.line([at(x, -57.8), at(x, -60.5)], LEGEND, 0.65)
    for s, y, lines in (("POWER", -65.2, ((-82.8, -76.2), (-63.6, -56.9))), ("RESET", -93.2, ((-82.2, -74.8), (-63.9, -56.3)))):
        caps(reg, s, 2.3, *at(-69.6 if s == "POWER" else -69.2, y), stretch=1.05)
        for a, b in lines:
            reg.line([at(a, y), at(b, y)], LEGEND, 0.35)
    return reg


def power_strip():
    """The strip on the ring: POWER, the light's place, a dash and ON, following the ring."""
    x0, x1, y0, y1 = L.STRIP_VIEW
    reg = Region(L.REGIONS["strip"], x1 - x0, y1 - y0, rgb(L.COLOURS["cream"]))
    ink, r = (58, 56, 52), 76.0
    spot = lambda x: (x - x0, y1 - (L.CENTRE[1] - math.sqrt(r * r - (x - L.CENTRE[0]) ** 2)))  # noqa: E731
    lean = lambda x: math.degrees(math.asin((x - L.CENTRE[0]) / r))  # noqa: E731
    for s, middle, pitch in (("POWER", 18.7, 2.3), ("ON", 43.0, 2.3)):
        for k, ch in enumerate(s):
            x = middle + (k - (len(s) - 1) / 2) * pitch
            caps(reg, ch, 2.0, *spot(x), ink, turn=lean(x))
    reg.line([spot(33.8), spot(36.5), spot(39.2)], ink, 0.22)
    return reg


def socket(reg, x, z):
    """A nine-pin socket's opening seen from in front: a dark D, wider at its top, its lit rim and its pins."""
    d = lambda grow: [(x + a * (1 + grow / 9), z + b * (1 + grow / 5)) for a, b in (  # noqa: E731
        (-8.6, -5.0), (8.6, -5.0), (9.6, -3.9), (8.3, 4.0), (7.0, 5.0), (-7.0, 5.0), (-8.3, 4.0), (-9.6, -3.9))]
    reg.poly(d(0.5), (52, 53, 56))
    reg.poly(d(0.0), (7, 7, 8))
    reg.poly([(x - 6.9, z - 3.4), (x + 6.9, z - 3.4), (x + 6.0, z + 2.8), (x - 6.0, z + 2.8)], (15, 15, 17))
    for row, count, z_ in ((0, 5, -1.8), (1, 4, 1.2)):
        for k in range(count):
            reg.circle(x + (k - (count - 1) / 2) * 2.75, z + z_, 0.42, (206, 204, 196))


def ports():
    """The controllers' two sockets in their recess."""
    (x0, x1), (z0, z1) = L.PORTS["x"], L.PORTS["z"]
    reg = Region(L.REGIONS["ports"], x1 - x0, z1 - z0, (30, 31, 33))
    for x in L.PORTS["sockets"]:
        socket(reg, x - x0, z1 - L.PORTS["at"])
    return reg


def rear():
    """The back's panel, seen from behind: RF OUT, the A/V socket and the adaptor's."""
    (x0, x1), (z0, z1) = L.REAR["x"], L.REAR["z"]
    reg = Region(L.REGIONS["rear"], x1 - x0, z1 - z0, (32, 33, 35))
    at = lambda a, z: (a + x1, z1 - z)  # noqa: E731  (a: across from the middle, seen from behind)
    moulded = (62, 63, 67)
    for a, z, r in ((73.5, 17.0, 6.6), (92.5, 18.6, 8.6), (116.0, 17.0, 5.0)):
        reg.circle(*at(a, z), r + 0.5, (66, 67, 71))
        reg.circle(*at(a, z), r, (8, 8, 9))
    reg.circle(*at(73.5, 18.0), 4.0, (150, 150, 152))
    reg.circle(*at(73.5, 18.0), 2.9, (152, 40, 36))
    reg.circle(*at(73.5, 18.0), 1.4, (20, 14, 14))
    reg.circle(*at(92.5, 18.6), 6.9, (34, 35, 38))
    for k in range(8):
        a = math.radians(-20 + 220 / 7 * k)
        x, y = at(92.5, 18.6)
        reg.circle(x + 4.3 * math.cos(a), y - 4.3 * math.sin(a), 0.8, (3, 3, 4))
    reg.circle(*at(116.0, 17.0), 1.5, (170, 168, 160))
    for s, a, z in (("RF OUT", 73.5, 27.2), ("A/V OUT", 104.0, 28.4), ("ADAPTOR", 114.0, 25.2)):
        caps(reg, s, 2.0, *at(a, z), moulded, stretch=1.1)
    return reg


def console_print(out, label, yaw=L.YAW, pitch=L.PITCH):
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), (36, 37, 39))     # near the printed parts' own, so none has a light edge
    x0, x1, y0, y1 = L.MARK
    mark = grounded("mark", x1 - x0, y1 - y0, y1, L.base_z, yaw, pitch)
    word = mask("sega_logo.svg", 600)                      # without its registered mark, which this console doesn't have
    word.paste(0, (round(word.width * 0.934), 0, word.width, round(word.height * 0.19)))
    word = word.crop(word.getbbox())
    stamp(mark, word, (x1 - x0) / 2, (y1 - y0) / 2, y1 - y0 - 0.1, (233, 232, 226))
    for reg in (panel(yaw, pitch), power_strip(), ports(), rear(), mark):
        reg.paste(image)
    x, y, w, h = L.REGIONS["label"]
    image.paste(Image.open(label).resize((w, h), Image.LANCZOS), (x, y))
    swatches(ImageDraw.Draw(image), L.SWATCHES, L.COLOURS)
    image.save(out, optimize=True)


def swatches(draw, where, colours):
    for name, (x, y) in where.items():
        draw.rectangle([x - 15, y - 15, x + 14, y + 14], fill=rgb(colours[name]))


# ---- The control pad ---------------------------------------------------------------------------------------------------

def light(normals, tone, yaw, pitch, lamps=L.LAMPS):
    """mega_drive_layout.sheen over a picture of normals (rows, columns, 3), as the viewer sees them."""
    a, b = math.radians(yaw), math.radians(pitch)
    x, y, z = np.moveaxis(normals / np.linalg.norm(normals, axis=-1, keepdims=True), -1, 0)
    x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    n = np.stack([x, y * math.sin(b) + z * math.cos(b), z * math.sin(b) - y * math.cos(b)], -1)
    if tone == "body":
        return L.BLACK[tone] + sum(power * np.maximum(0.0, n @ np.array(L.unit(lamp))) ** sharp for lamp, power, sharp in lamps)
    bounce = 2 * n[..., 2:] * n - np.array([0.0, 0.0, 1.0])
    value = np.full(x.shape, L.BLACK[tone])
    for way, wide, power in L.BOXES:
        t = np.clip((bounce @ np.array(L.unit(way)) - wide) / 0.05, 0.0, 1.0)
        value += power * t * t * (3 - 2 * t)
    return value


def slopes(heights, step):
    dy, dx = np.gradient(heights, step)
    return np.stack([-dx, dy, np.ones_like(heights)], -1)     # rows run towards the player


class Face:
    """The pad's face from above, in its own millimetres, twice its size while it's drawn."""

    def __init__(self):
        x0, x1, y0, y1 = L.PAD_VIEW
        self.w, self.h = L.PAD_REGIONS["face"][2] * 2, L.PAD_REGIONS["face"][3] * 2
        self.scale, self.x0, self.y1 = self.w / (x1 - x0), x0, y1
        self.xs, self.ys = np.meshgrid(x0 + (np.arange(self.w) + 0.5) / self.scale, y1 - (np.arange(self.h) + 0.5) / self.scale)

    def at(self, x, y):
        return (x - self.x0) * self.scale, (self.y1 - y) * self.scale

    def inside(self, points):
        m = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(m).polygon([self.at(*p) for p in points], fill=255)
        return np.asarray(m) > 127

    def depth(self, points):
        """How far inside an outline each pixel is, in millimetres."""
        return distance_transform_edt(self.inside(points)) / self.scale


def smooth_loop(points, n=6):
    """A closed smooth curve through points."""
    out, k = [], len(points)
    for i in range(k):
        a, b, c, d = (np.array(points[(i + j) % k]) for j in (-1, 0, 1, 2))
        for t in np.arange(n) / n:
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def pad_print(out, yaw=L.YAW, pitch=L.PITCH):
    """The control pad's face with the light on it (its body's, the D-pad's ring's and the buttons' plate's), its lettering,
    and the swatches."""
    f, P = Face(), L.PAD
    d = f.depth(smooth_loop(L.pad_outline()))
    height = np.vectorize(L.pad_height)(f.xs[::4, ::4], f.ys[::4, ::4], d[::4, ::4])
    height = np.asarray(Image.fromarray(height.astype("f4")).resize((f.w, f.h), Image.BICUBIC))
    mask_ = (d > 0).astype("f4")                           # as mega_drive_pad.top_z: smoother the further from the edge
    soft = gaussian_filter(height * mask_, 40) / np.maximum(gaussian_filter(mask_, 40), 1e-3)
    height = height + (soft - height) * np.clip(d / 9.0, 0.0, 1.0)
    turn = yaw + P["at"][2]
    value = light(slopes(gaussian_filter(height, 8), 1 / f.scale), "body", turn, pitch) * np.clip(0.55 + d / 9.0, 0.55, 1.0)
    colour = np.array([linear(c) for c in rgb(L.PAD_COLOURS["body"])])
    picture = value[..., None] * colour
    glossy = np.array([linear(c) for c in rgb(L.PAD_COLOURS["gloss"])])

    # The ring round the D-pad: flat, its outer edge rounded, then its bevel down to the well.
    ring = P["dpad"]
    dx, dy = f.xs - ring["at"][0], f.ys - ring["at"][1]
    r = np.maximum(np.hypot(dx, dy), 0.01)
    lean = np.where(r > ring["ring"] - 1.2, (r - ring["ring"] + 1.2) * 0.7, np.where(r < ring["well"], -1.0, 0.0))
    normals = np.stack([dx / r * lean, dy / r * lean, np.ones_like(r)], -1)
    shine = light(normals, "gloss", turn, pitch)[..., None] * glossy
    on = (r < ring["ring"])[..., None]
    picture = np.where(on, shine, picture)
    line = np.abs(r - ring["ring"]) < 0.22
    # The plate round the buttons: it follows the face, dished towards its middle.
    plate = f.depth(smooth_loop(P["trigger"]))
    bowl = height - 1.6 * np.clip((plate - 1.2) / 4.0, 0.0, 1.0)
    shine = light(slopes(gaussian_filter(bowl, 5), 1 / f.scale), "gloss", turn, pitch)[..., None] * glossy
    picture = np.where((plate > 0)[..., None], shine, picture)
    line |= (plate > 0) & (plate < 0.35)
    picture = np.where(line[..., None], picture * 0.25, picture)
    grey = np.where(picture <= 0.0031308, picture * 12.92, 1.055 * np.maximum(picture, 1e-6) ** (1 / 2.4) - 0.055)
    image = Image.fromarray(np.uint8(np.clip(grey * 255, 0, 255) + 0.5)).convert("RGBA")

    reg = Region((0, 0, f.w, f.h), L.PAD_VIEW[1] - L.PAD_VIEW[0], L.PAD_VIEW[3] - L.PAD_VIEW[2], (0, 0, 0))
    reg.img, reg.draw, reg.sx, reg.sy = image, ImageDraw.Draw(image), f.scale, f.scale
    pad_words(reg, lambda x, y: (x - L.PAD_VIEW[0], L.PAD_VIEW[3] - y))
    x, y, w, h = L.PAD_REGIONS["face"]
    sheet = Image.new("RGB", L.PAD_ATLAS, (12, 12, 13))
    sheet.paste(image.convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
    draw = ImageDraw.Draw(sheet)
    for name, (sx, sy) in L.PAD_SWATCHES.items():
        draw.rectangle([sx - 15, sy - 15, sx + 14, sy + 14], fill=rgb(L.PAD_COLOURS[name]))
    sheet.save(out, optimize=True)


def pad_words(reg, at):
    """The pad's lettering: MEGA DRIVE CONTROL PAD along its top, SEGA, START, TRIGGER, A, B and C, and the ring's marks."""
    P = L.PAD
    words, r = "MEGA DRIVE CONTROL PAD", 170.0             # along an arc under the top edge
    face = ImageFont.truetype(FONTS + "arial.ttf", 100)
    widths = [face.getlength(c) for c in words]
    angle = -sum(widths) / 2
    for c, width in zip(words, widths):
        a = (angle + width / 2) * 39.6 / sum(widths) / r
        if c != " ":
            caps(reg, c, 2.1, *at(-0.4 + r * math.sin(a), 34.7 - r + r * math.cos(a)), turn=-math.degrees(a))
        angle += width
    word = mask("sega_logo.svg", 600)
    word.paste(0, (round(word.width * 0.934), 0, word.width, round(word.height * 0.19)))
    stamp(reg, word.crop(word.getbbox()), *at(1.8, 6.9), 5.7, (226, 226, 222))
    caps(reg, "START", 2.0, *at(29.6, 28.3), turn=22.0)
    caps(reg, "TRIGGER", 2.4, *at(52.4, -15.7), turn=24.0)
    for c, (x, y), turn in zip("ABC", ((22.0, 1.6), (38.8, 12.0), (56.0, 15.6)), (38.0, 22.0, 8.0)):
        caps(reg, c, 2.4, *at(x, y), font="arialbd.ttf", turn=turn, stretch=1.15)
    (cx, cy), out = P["dpad"]["at"], (P["dpad"]["ring"] + P["dpad"]["well"]) / 2
    for k in range(8):
        a = math.radians(45 * k)
        ux, uy = math.cos(a), math.sin(a)
        x, y = cx + ux * out, cy + uy * out
        if k % 2:
            reg.circle(*at(x, y), 0.62, LEGEND)
        else:
            reg.poly([at(x + ux * 1.6, y + uy * 1.6), at(x - ux * 1.5 - uy * 1.15, y - uy * 1.5 + ux * 1.15),
                      at(x - ux * 1.5 + uy * 1.15, y - uy * 1.5 - ux * 1.15)], LEGEND)


# ---- The cartridge's label ---------------------------------------------------------------------------------------------

def label_images(label_out, band_out):
    label = Image.open(os.path.join(HERE, "mega_drive_label.png")).convert("RGBA").convert("RGB")
    assert label.size == LABEL_SIZE, f"the label should be {LABEL_SIZE}, not {label.size}"
    label.save(label_out, optimize=True)

    grey = label.getpixel((50, 398))
    band = label.crop((0, BAND_TOP, LABEL_SIZE[0], LABEL_SIZE[1]))
    draw = ImageDraw.Draw(band)
    for x in range(band.width):
        # Down to the border as drawn (the first grey pixel), or the curve the model cuts along, whichever is lower.
        drawn = next((y for y in range(BAND_TOP, 420) if is_grey(label.getpixel((x, y)))), 0)
        bottom = max(drawn, border_top(x + 0.5) + 1.5)
        draw.line([(x, 0), (x, bottom - BAND_TOP)], fill=grey)
    band.save(band_out, optimize=True)


def odyssey_label(out):
    """The card's cartridge label, in the label's layout (600 x 500 pixels): Odyssey's art and title above, a band of
    its own below the grey border's curve."""
    from psp_print import ship, space
    w, h = LABEL_SIZE
    label = space((w, h)).convert("RGB")
    d = ImageDraw.Draw(label)
    ship(d, 160, 210, 6.0, "#FFFFFF", "#FFB23C")
    d.text((w / 2, 52), "ODYSSEY", font=ImageFont.truetype(FONTS + "ariblk.ttf", 62), fill=(255, 214, 70),
           anchor="mm")
    grey = (142, 135, 133)
    for x in range(w):                                     # the grey border, its curve the model's
        d.line([(x, border_top(x + 0.5)), (x, h)], fill=grey)
    d.rectangle([0, 404, w, h], fill=(14, 14, 16))
    for x in range(0, w, 24):                              # the band's grid
        d.line([(x, 404), (x, h)], fill=(70, 70, 76), width=2)
    for y in range(404, h, 24):
        d.line([(0, y), (w, y)], fill=(70, 70, 76), width=2)
    d.ellipse([254, 376, 346, 412], fill=(40, 60, 170), outline=(220, 220, 228), width=3)
    d.text((300, 394), "SEGA", font=ImageFont.truetype(FONTS + "ariblk.ttf", 22), fill=(240, 240, 244), anchor="mm")
    d.rounded_rectangle([86, 422, 514, 478], 26, fill=(180, 184, 192), outline=(240, 240, 244), width=3)
    d.text((300, 450), "MEGA DRIVE", font=ImageFont.truetype(FONTS + "ariblk.ttf", 44), fill=(30, 34, 60),
           anchor="mm")
    label.save(out, optimize=True)



if __name__ == "__main__":
    folder = os.path.abspath(sys.argv[1])
    os.makedirs(folder, exist_ok=True)
    label_images(os.path.join(folder, "megadrive_label.png"), os.path.join(folder, "megadrive_band.png"))
    odyssey_label(os.path.join(folder, "megadrive_odyssey.png"))
    console_print(os.path.join(folder, "megadrive_print.png"), os.path.join(folder, "megadrive_odyssey.png"))
    pad_print(os.path.join(folder, "megadrive_pad.png"))
