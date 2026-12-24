"""The Xbox card's printing (xbox_print.png, xbox_pad.png), for the console theme's model (xbox.py, xbox_pad.py).

Two images, laid out as xbox_layout.REGIONS and PAD_REGIONS say, each face in millimetres as the model's planar UVs map it.
`print`: the front (the tray's door with its badge, the four ports' numbers, the marks moulded in it), the back (the recess behind
the louvres, the sockets), a side's vents, the jewel, dark and lit, and swatches. `pad`: the controller from above (the
lines moulded in it, the plate under A, B, X and Y), its jewel, those four buttons, and swatches. The parts are black: the light
on them, as the card is turned, is xbox_layout.lit()'s, the same as in the model's vertex colours. XBOX and the X are
xbox_logo.svg and xbox_x.svg, Microsoft's mark microsoft_logo.svg and the disc's compact_disc_logo.svg (all Wikimedia Commons,
public domain as text logos). Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/xbox_print.py <out folder>
"""

import io
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xbox_layout as L  # noqa: E402
from n64_print import coverage  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

WHITE, GREEN, GREEN_LIT = (226, 228, 230), (104, 178, 36), (196, 255, 92)
TONES = dict(body=L.SATIN, gloss=L.SATIN, dark=(5, 5, 6), wedge=(20, 20, 23), gap=(9, 9, 10), silver=(196, 199, 201), ring=(34, 35, 38),
             ring_lit=(150, 255, 70), green=(80, 142, 26), green_lit=(150, 235, 60), halo=(92, 170, 34), metal=(150, 152, 156), rubber=(26, 26, 28),
             label=(176, 178, 182), plug=(40, 46, 34), base=(27, 27, 30), jewel_edge=(48, 92, 16))
BUTTONS = dict(a=(120, 190, 62), b=(226, 92, 36), x=(96, 118, 232), y=(248, 196, 24))
PAD_LIGHT = 0.66                                          # the controller is darker than the console, which it lies in front of
PAD_TONES = dict(BUTTONS, body=tuple(L.srgb(L.linear(c / 255.0) * PAD_LIGHT) for c in L.SATIN), gloss=L.SATIN, dark=(6, 6, 7), white=(222, 222, 220), cable=(24, 25, 26), plug=TONES["plug"],
                 metal=TONES["metal"])


def stamped(reg, ink, middle, size, colour, strength=1.0):
    """Draws a mask in colour, w x h about a middle (across, down)."""
    (x, y), (w, h) = middle, size
    x0, y0, x1, y1 = reg.box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    sized = ink.resize((max(1, round(x1 - x0)), max(1, round(y1 - y0))), Image.LANCZOS).point(lambda v: round(v * strength))
    reg.img.paste(Image.new("RGBA", sized.size, colour + (255,)), (round(x0), round(y0)), sized)


def moulded(reg, ink, middle, size, base):
    """A mark in relief in the black plastic: its lower edge catches the light, its upper one is dark."""
    x, y = middle
    stamped(reg, ink, (x, y + 0.16), size, shade(base, 0.5))
    stamped(reg, ink, (x, y - 0.12), size, shade(base, -0.45))
    stamped(reg, ink, middle, size, shade(base, 0.10))


def xbox():
    return coverage("xbox_logo.svg", None, 420)


# ---- The console's front ------------------------------------------------------------------------------------------------

def slope(x):
    """The way the front faces at x (out from the console)."""
    return (2 * L.FACE[1] * x, -1.0) if abs(x) > L.ARM["mouth"] else (2 * L.BLOCK["bow"] * x, -1.0)


def lit_wall(view, region, way):
    """A wall in its own light, column by column: way (1 the front, -1 the back) mirrors it."""
    x0, x1, z0, z1 = view
    reg = Region(region, x1 - x0, z1 - z0, (0, 0, 0))
    wide = reg.img.width
    for column in range(0, wide, 8):
        x = way * (x0 + (x1 - x0) * (column + 4) / wide)
        nx, ny = slope(x)
        size = math.hypot(nx, ny)
        top, low = (L.lit((nx / size, way * ny / size, 0.0), share) for share in (0.92, 0.62))
        for row in range(0, reg.img.height, 8):
            t = row / reg.img.height
            colour = tuple(round(a + (b - a) * t) for a, b in zip(top, low))
            reg.draw.rectangle([column, row, column + 7, row + 7], fill=colour)
    reg.img = reg.img.filter(ImageFilter.GaussianBlur(9))
    reg.draw = ImageDraw.Draw(reg.img)
    return reg


def dimple(reg, x, y, r, base):
    """A shallow round hollow: dark under its top edge, the light on its foot."""
    layer = reg.layer()
    d = ImageDraw.Draw(layer)
    d.ellipse(reg.box(x - r, y - r, x + r, y + r), fill=shade(base, -0.2) + (255,))
    d.ellipse(reg.box(x - r * 0.92, y - r * 1.10, x + r * 0.92, y + r * 0.72), fill=shade(base, 0.05) + (255,))
    reg.over(layer.filter(ImageFilter.GaussianBlur(0.12 * reg.sx)))


def front():
    x0, x1, z0, z1 = L.FRONT_VIEW
    reg = lit_wall(L.FRONT_VIEW, L.REGIONS["front"], 1)
    at = lambda x, z: (x - x0, z1 - z)  # noqa: E731
    base = L.lit((0.0, -1.0, 0.0))
    for end, (low, high) in ((L.TRAY[0], L.GROOVES["wing"]), (L.TRAY[1], L.GROOVES["block"])):       # the ends of the tray's door
        reg.rect_(*at(end - 0.65, high[1]), *at(end + 0.65, low[0]), (4, 4, 5))
        reg.rect_(*at(end + 0.65, high[0]), *at(end + 0.95, low[1]), shade(base, 0.25))
    x, z, w, h = L.BADGE
    stamped(reg, xbox(), at(x, z - 0.3), (w, h), (8, 8, 9))
    stamped(reg, xbox(), at(x, z), (w, h), WHITE)
    for k, x in enumerate(L.PORTS["x"]):
        cx, cy = at(x, L.PORTS["number"])
        dimple(reg, cx, cy, 3.9, base)
        for dy, tone in ((0.2, 0.3), (-0.15, -0.45), (0.0, 0.08)):
            reg.text(str(k + 1), "arial.ttf", 6.4, cx, cy - 0.5 + dy, shade(base, tone))
    x, z, w, h = L.MARKS["microsoft"]
    moulded(reg, coverage("microsoft_logo.svg", None, 200), at(x, z), (w, h), base)
    x, z, w, h = L.MARKS["disc"]
    moulded(reg, coverage("compact_disc_logo.svg", None, 200), at(x, z), (w, h), base)
    x, z, w, h = L.MARKS["dolby"]
    moulded(reg, dolby(), at(x, z), (w, h), base)
    return reg


def dolby():
    """The Dolby Digital mark, off the photograph: two facing Ds, DOLBY in its box, DIGITAL under them."""
    mark = Region((0, 0, 220, 75), 220.0, 75.0, (0, 0, 0))
    ink = (255, 255, 255)
    mark.rect_(0, 0, 76, 48, ink)
    for side in (0, 1):
        x = 4 + 38 * side
        mark.rect_(x, 4, x + 30, 44, (0, 0, 0))
        mark.draw.pieslice(mark.box(x - 22 + 24 * side, 4, x + 26 + 24 * side, 44), 90 + 180 * side, 270 + 180 * side, fill=ink) if side else \
            mark.draw.pieslice(mark.box(x - 22, 4, x + 26, 44), -90, 90, fill=ink)
    mark.rect_(82, 0, 220, 48, None, outline=ink, width=4)
    mark.text("DOLBY", "arialbd.ttf", 32, 151, 24, ink)
    for k, letter in enumerate("DIGITAL"):
        mark.text(letter, "arialbd.ttf", 23, 9 + 33.6 * k, 64, ink)
    return mark.img.convert("L")


# ---- The back and the sides ---------------------------------------------------------------------------------------------

def back():
    """The back, as it is looked at: its left is the console's right."""
    reg = lit_wall(L.FRONT_VIEW, L.REGIONS["back"], -1)
    at = lambda x, z: (L.FRONT_VIEW[1] - x, L.FRONT_VIEW[3] - z)  # noqa: E731
    base = L.lit((0.0, -1.0, 0.0))                          # the panel's own, whichever way the card is turned
    half, top, low = L.RECESS["half"], L.RECESS["top"], L.RECESS["panel"]
    reg.rect_(*at(half, top), *at(-half, 0.0), shade(base, -0.12))
    reg.rect_(*at(half, top), *at(-half, low), shade(base, -0.55))                    # the wall behind the louvres
    (a, b), (r0, r1) = L.FAN["x"], L.FAN["root"]
    reg.rect_(*at(r1, low), *at(r0, 3.0), shade(base, -0.6))
    heights = [t for t in L.LOUVRES["top"]] + [t for t in L.FAN["top"]]
    for z in heights:                                       # the fan's openings, under each louvre
        for left, right in ((76.4, 57.2), (55.2, 32.2), (29.8, 5.8)):
            reg.rect_(*at(left, z - 2.6), *at(right, max(3.6, z - 6.4)), (4, 4, 5))
    for x in (r1 + 0.4, r0 - 0.4, 116.6, -116.4):            # the panel's joints
        reg.line([at(x, low), at(x, 3.4)], shade(base, -0.6), 0.5)
    layer = reg.layer()
    ImageDraw.Draw(layer).rectangle(reg.box(*at(116.0, 8.0), *at(-116.0, 7.2)), fill=shade(base, 0.2) + (110,))
    reg.over(layer.filter(ImageFilter.GaussianBlur(0.3 * reg.sx)))
    inlet(reg, *at(*L.INLET["at"]))
    av(reg, at, base)
    lan(reg, at)
    symbols(reg, at, base)
    x0, x1, z0, z1 = L.LABEL
    reg.rect_(*at(x1, z1), *at(x0, z0), (12, 12, 13))
    reg.text("100 V - 127 V ~ 2.1A", "arialbd.ttf", 2.2, *at(135.2, 9.8), WHITE)
    reg.text("50/60 HZ", "arialbd.ttf", 2.2, *at(135.2, 7.0), WHITE)
    cx, cy = at(123.0, 8.5)
    for r in (2.3, 1.2):
        reg.rect_(cx - r, cy - r, cx + r, cy + r, None, outline=WHITE, width=0.4)
    return reg


def inlet(reg, x, y):
    """The mains inlet: a figure of eight in its ring (the ring is built)."""
    reg.rect_(x - 9.6, y - 6.0, x + 9.6, y + 6.0, (6, 6, 7), 6.0)
    for side in (-1, 1):
        reg.circle(x + side * 4.1, y - 0.2, 1.15, (206, 200, 170))


def av(reg, at, base):
    x0, x1, z0, z1 = L.AV
    reg.rect_(*at(x1, z1), *at(x0, z0), (8, 8, 9), 0.8, shade(base, 0.35), 0.4)
    reg.rect_(*at(x1 - 5.0, z1 - 2.0), *at(x0 + 5.0, z0 + 3.4), (24, 24, 26), 0.4)
    for k in range(12):
        reg.rect_(*at(x1 - 6.6 - 1.62 * k, z1 - 3.0), *at(x1 - 7.3 - 1.62 * k, z0 + 5.2), (112, 98, 44))


def lan(reg, at):
    x0, x1, z0, z1 = L.LAN
    reg.rect_(*at(x1, z1), *at(x0, z0), (6, 6, 7))
    reg.rect_(*at(x1 - 1.0, z1 - 0.8), *at(x0 + 1.0, z0 + 1.0), (178, 180, 184))
    reg.rect_(*at(x1 - 3.0, z1 - 4.2), *at(x0 + 3.0, z0 + 3.4), (12, 12, 12))
    reg.rect_(*at(x1 - 6.0, z1 - 1.4), *at(x0 + 6.0, z0 + 5.0), (12, 12, 12))
    reg.rect_(*at(x1 - 1.9, z1 - 1.8), *at(x1 - 5.0, z1 - 4.0), (92, 130, 100))
    reg.rect_(*at(x0 + 5.0, z1 - 1.8), *at(x0 + 1.9, z1 - 4.0), (190, 128, 74))
    for k in range(8):
        reg.rect_(*at(x1 - 5.3 - 1.0 * k, z1 - 5.0), *at(x1 - 5.7 - 1.0 * k, z0 + 4.2), (176, 146, 70))


def symbols(reg, at, base):
    """What is moulded over the sockets: a wave, a screen with its arrows, three computers; and Audio Video."""
    ink = shade(base, -0.5)
    wave = [at(105.0 - 9.6 * t / 20, 33.0 + 1.3 * math.sin(2 * math.pi * t / 20)) for t in range(21)]
    reg.line(wave, ink, 0.4)
    x0, x1, z0, z1 = L.AV
    x, z = (x0 + x1) / 2, z1 + 4.4
    reg.rect_(*at(x + 3.4, z + 2.6), *at(x - 3.0, z - 2.4), None, 1.0, ink, 0.35)
    reg.line([at(x + 0.6, z), at(x - 6.0, z)], ink, 0.35)
    for word, dz in (("Audio Video", 4.6), ("Input/Output", 1.4)):
        reg.text(word, "arial.ttf", 2.5, *at(x0 - 11.4, z0 + dz), ink)
    x, z = (L.LAN[0] + L.LAN[1]) / 2, L.LAN[3] + 3.4
    for dx, dz in ((0.0, 2.0), (-2.0, -1.0), (2.0, -1.0)):
        reg.rect_(*at(x + dx + 1.1, z + dz + 0.9), *at(x + dx - 1.1, z + dz - 0.9), None, 0.0, ink, 0.3)


def side():
    """A side between its ribs: y from the front, the same for both; its two rows of slots."""
    y0, y1, z0, z1 = L.SIDE_VIEW
    base = L.lit((-1.0, 0.0, 0.0), 0.8)
    reg = Region(L.REGIONS["side"], y1 - y0, z1 - z0, base)
    (from_, to), n = L.VENTS["y"], L.RIBS["count"] // 2
    for k in range(-n, n):
        for low, high in L.VENTS["z"]:
            reg.rect_(k * L.RIBS["pitch"] + from_ - y0, z1 - high, k * L.RIBS["pitch"] + to - y0, z1 - low, (30, 31, 33))
    return reg


# ---- The jewel ----------------------------------------------------------------------------------------------------------

def jewel(region, lit):
    """The jewel from above: green under clear plastic, XBOX set in it in bright edges round grey; lit, it glows from
    its middle."""
    r = L.JEWEL["r"]
    reg = Region(L.REGIONS[region], 2 * r, 2 * r, (GREEN_LIT if lit else shade(GREEN, -0.35)))
    size = reg.img.size
    steps = 60
    for k in range(steps):                                  # brighter to its middle
        t = k / steps
        tone = tuple(round(a + (b - a) * t ** 0.7) for a, b in zip((112, 204, 30) if lit else (82, 148, 24), (206, 255, 118) if lit else (116, 192, 44)))
        reg.circle(r, r, r * (0.985 - 0.985 * t), tone)
    if not lit:                                             # the room's light in its clear top: a pale band low down, a bright rim behind
        glow = Image.new("L", size, 0)
        d = ImageDraw.Draw(glow)
        d.ellipse(reg.box(0.9, 0.9, 2 * r - 0.9, 2 * r - 0.9), fill=54)
        d.rectangle(reg.box(0.0, 0.0, 2 * r, r + 19.0), fill=0)
        rim = Image.new("L", size, 0)
        e = ImageDraw.Draw(rim)
        e.ellipse(reg.box(0.9, 0.9, 2 * r - 0.9, 2 * r - 0.9), fill=150)
        e.ellipse(reg.box(0.2, 2.6, 2 * r - 0.2, 2 * r + 9.0), fill=0)
        both = ImageChops.lighter(glow, rim).filter(ImageFilter.GaussianBlur(0.25 * reg.sx))
        reg.img.paste(Image.new("RGBA", size, (226, 255, 190, 255)), (0, 0), both)
        reg.draw = ImageDraw.Draw(reg.img)
    word, at = L.JEWEL["word"], (r, r - 0.2)
    ink = xbox()
    wide = ink.resize((round(word[0] * reg.sx), round(word[1] * reg.sy)), Image.LANCZOS)
    inner = wide.filter(ImageFilter.MinFilter(2 * round(0.21 * reg.sx) + 1))
    stamped(reg, wide, (at[0], at[1] + 0.35), word, shade(GREEN, -0.3) if not lit else (150, 225, 60))
    stamped(reg, wide, at, word, (250, 255, 246))
    stamped(reg, inner, at, word, (196, 202, 196) if not lit else (240, 252, 226))
    return reg


# ---- The controller -----------------------------------------------------------------------------------------------------

def pad_outline():
    return L.PAD_RIGHT + [(-x, y) for x, y in reversed(L.PAD_RIGHT[1:-1])]


def pad_face():
    """The controller from above, in its own light."""
    x0, x1, y0, y1 = L.PAD_VIEW
    reg = Region(L.PAD_REGIONS["face"], x1 - x0, y1 - y0, (30, 30, 32))
    at = lambda x, y: (x - x0, y1 - y)  # noqa: E731
    outline = pad_outline()
    edges = list(zip(outline, outline[1:] + outline[:1]))
    across, up = np.arange(x0 + 0.5, x1), np.arange(y1 - 0.5, y0, -1.0)

    def height(x, y):
        r = L.pad_edge(y)
        d = min(r, min(math.dist((x, y), nearest(a, b, (x, y))) for a, b in edges)) if inside(outline, x, y) else 0.0
        return L.pad_top(x, y) - r + math.sqrt(max(0.0, r * r - (r - d) ** 2))
    heights = gaussian_filter(np.array([[height(x, y) for x in across] for y in up]), 1.3)
    down, right = np.gradient(heights)
    tilt, turn = math.radians(L.PAD["tip"]), math.radians(L.PAD_AT[2])
    small = Image.new("RGB", (len(across), len(up)))
    for j, i in np.ndindex(heights.shape):
        nx, ny = -right[j, i], down[j, i]
        size = math.sqrt(nx * nx + ny * ny + 1)
        nx, ny, nz = nx / size, ny / size, 1 / size
        ny, nz = ny * math.cos(tilt) - nz * math.sin(tilt), ny * math.sin(tilt) + nz * math.cos(tilt)
        small.putpixel((i, j), L.lit((nx * math.cos(turn) - ny * math.sin(turn), nx * math.sin(turn) + ny * math.cos(turn), nz), PAD_LIGHT))
    reg.img = small.resize(reg.img.size, Image.BICUBIC).convert("RGBA")
    reg.draw = ImageDraw.Draw(reg.img)
    P = L.PAD
    line = (7, 7, 8)
    for side_ in (-1, 1):                                   # the collar's lines, from the jewel out to its far corners
        reg.line([at(side_ * x, y) for x, y in ((11.0, 13.5), (19.0, 17.6), (27.0, 22.6), (34.0, 28.3))], line, 0.6)
    reg.circle(*at(0.0, 0.0), P["jewel"][1], None, line, 0.6)
    for side_ in (-1, 1):                                   # and the faceplate's edge round the grips
        reg.line([at(side_ * x, y) for x, y in ((66.0, 4.0), (69.0, -12.0), (69.0, -24.0), (65.0, -36.0), (57.0, -46.0), (48.0, -53.0), (41.0, -58.0))], line, 0.8)
    buttons = P["buttons"]
    cx, cy = (sum(b[k] for b in buttons.values()) / 4 for k in (0, 1))
    reg.circle(*at(cx, cy), P["plate"] - 4.5, (15, 15, 17))
    for x, y in buttons.values():
        reg.circle(*at(x, y), P["button_r"] + 1.0, (9, 9, 10))
    for x, y in (*P["small"].values(),):
        reg.circle(*at(x, y), P["small_r"] + 1.1, (8, 8, 9), (70, 71, 74), 0.35)
    for x, y in P["menu"].values():
        reg.circle(*at(x, y), P["menu_r"] + 1.0, (8, 8, 9), (66, 67, 70), 0.3)
    for (x, y), r in ((P["left"], P["stick"][0]), (P["right"], P["stick"][0]), (P["dpad"], P["pad_r"][0])):
        reg.circle(*at(x, y), r + 0.7, (10, 10, 11))
    return reg


def inside(outline, x, y):
    """Whether a point is inside a closed outline."""
    hit = False
    for (xa, ya), (xb, yb) in zip(outline, outline[1:] + outline[:1]):
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya):
            hit = not hit
    return hit


def nearest(a, b, p):
    """The point of a segment nearest to p."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(1.0, max(0.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return a[0] + dx * t, a[1] + dy * t


def pad_jewel():
    """The controller's jewel: the X over XBOX in green on black glass."""
    r = L.PAD["jewel"][0]
    reg = Region(L.PAD_REGIONS["jewel"], 2 * r, 2 * r, (10, 10, 11))
    reg.circle(r, r, r, (10, 11, 11), (58, 60, 62), 0.45)
    layer = reg.layer()
    d = ImageDraw.Draw(layer)
    d.ellipse(reg.box(1.6, 1.6, 2 * r - 1.6, 2 * r - 1.6), fill=(120, 124, 126, 90))
    d.ellipse(reg.box(-2.0, -7.0, 2 * r + 2.0, 2 * r - 5.0), fill=(0, 0, 0, 0))
    reg.over(layer.filter(ImageFilter.GaussianBlur(0.3 * reg.sx)))
    (w, h), (ww, wh) = L.PAD["x"], L.PAD["word"]
    drawn = Image.open(io.BytesIO(subprocess.run(["magick", "-background", "none", "-density", "600", os.path.join(HERE, "xbox_x.svg"),
                                                  "-trim", "+repage", "-resize", "900x", "png:-"], check=True, capture_output=True).stdout)).convert("RGBA")
    x0, y0, x1, y1 = (round(v) for v in reg.box(r - w / 2, r - 3.4 - h / 2, r + w / 2, r - 3.4 + h / 2))
    sized = drawn.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    reg.img.paste(sized, (x0, y0), sized)
    stamped(reg, xbox(), (r, r + 6.6), (ww, wh), (142, 204, 60))
    return reg


def button(name):
    """A, B, X or Y: its letter pale in its clear colour."""
    r, colour = L.PAD["button_r"], BUTTONS[name]
    reg = Region(L.PAD_REGIONS[name], 2 * r, 2 * r, shade(colour, -0.2))
    reg.circle(r, r, r * 0.95, colour)
    reg.text(name.upper(), "arialbd.ttf", r * 1.25, r, r, shade(colour, 0.6))
    return reg


def swatches(image, places, tones):
    d = ImageDraw.Draw(image)
    for name, (x, y) in places.items():
        d.rectangle([x - 15, y - 15, x + 14, y + 14], fill=tones[name])


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, regions, places, tones in (("print", (front(), back(), side(), jewel("jewel", False), jewel("jewel_lit", True)), L.SWATCHES, TONES),
                                         ("pad", (pad_face(), pad_jewel(), *(button(b) for b in "abxy")), L.PAD_SWATCHES, PAD_TONES)):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), (20, 20, 22))
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        path = os.path.join(out, f"xbox_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
