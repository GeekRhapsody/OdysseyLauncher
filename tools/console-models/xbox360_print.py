"""The Xbox 360 card's printing (xbox360_print.png, xbox360_parts.png), for the console theme's model (xbox360.py, xbox360_pad.py).

Two images, laid out as xbox360_layout.REGIONS and PARTS say, each face in millimetres as the model's planar UVs map it. `print`:
the console's top (the vents, the faceplate's joint, XBOX 360 moulded in it) and its front (the memory units' and USB doors, the
sync button, the power mark), and swatches. `parts`: the back, a grille, the controller's face, its Guide button and A, B, X and
Y, the disc, the drive's latch, the tray's bar and eject, and swatches. The white is the Wii card's light grey, so the
launcher's lights don't burn it out.

XBOX 360 is xbox360_logo.svg and the Guide button's X is cut from xbox360_sphere.svg (both Wikimedia Commons, public domain as
text logos). The disc's painting is Codex's (paintings.py: xbox360_disc). Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/xbox360_print.py <out folder>
"""

import io
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xbox360_layout as L  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

PAINTING = os.path.join(HERE, "..", "..", "artifacts", "console-paintings", "xbox360_disc.png")
CASE = (203, 204, 206)                                     # the Wii card's
PAD = (208, 209, 211)
GREY, HOLE, LINE = (99, 106, 104), (40, 44, 43), (138, 140, 142)
GREEN = (118, 178, 34)
LIGHTS = dict(lit=(128, 255, 52))
TONES = dict(case=CASE, rim=(209, 210, 212), dark=(16, 17, 18), under=(188, 189, 191), gap=(74, 76, 78), socket=(172, 173, 175), metal=(150, 152, 156),
             window=(24, 20, 24))
PART_TONES = dict(LIGHTS, white=PAD, grey=GREY, chrome=(184, 187, 195), glint=(226, 229, 234), mirror=(34, 35, 41), nose=(104, 111, 110), cap=(92, 99, 99), dark=(16, 17, 18), band=(108, 115, 115),
                  grille=(86, 93, 91), rubber=(58, 62, 61), disc=(188, 192, 198), tray=(60, 62, 66), shiny=(88, 95, 95), ringed=(44, 47, 47),
                  bumper=(214, 215, 217), edge=(126, 133, 132))
BUTTONS = dict(a=(98, 172, 40), b=(214, 44, 30), x=(52, 98, 218), y=(246, 176, 16))


def drawn(svg, height):
    """What an SVG draws, as a mask, height pixels high."""
    png = subprocess.run(["magick", "-background", "none", "-density", "900", os.path.join(HERE, svg), "-trim", "+repage", "-resize",
                          f"x{height}", "png:-"], check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA").getchannel("A")


def word():
    return drawn("xbox360_logo.svg", 420)


def sphere_x():
    """The X of the Xbox sphere: what the logo leaves white in its ball."""
    png = subprocess.run(["magick", "-background", "white", "-density", "900", os.path.join(HERE, "xbox360_sphere.svg"), "-alpha", "remove", "-trim", "+repage",
                          "-resize", "x600", "png:-"], check=True, capture_output=True).stdout
    logo = np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(float)
    ink = 1 - logo.min(2) / 255                             # the ball's green: none in its X, none beside it
    wide = int(np.flatnonzero(ink[:, 300:].max(0) < 0.05)[0]) + 300
    ink = np.clip(ink[:, :wide] / ink.max(), 0, 1)
    y, x = np.mgrid[0:ink.shape[0], 0:wide]
    inside = np.hypot(x - wide / 2, y - ink.shape[0] / 2) < ink.shape[0] / 2 * 0.985
    return Image.fromarray(np.uint8(255 * np.where(inside, 1 - ink, 0)))


def stamped(reg, ink, middle, size, colour, strength=1.0):
    """Draws a mask in colour, w x h about a middle (across, down)."""
    (x, y), (w, h) = middle, size
    x0, y0, x1, y1 = reg.box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    sized = ink.resize((max(1, round(x1 - x0)), max(1, round(y1 - y0))), Image.LANCZOS).point(lambda v: round(v * strength))
    reg.img.paste(Image.new("RGBA", sized.size, colour + (255,)), (round(x0), round(y0)), sized)


def up():
    """Which way is up on the console's faces, across and down their pictures: it stands on its right end, or lies flat."""
    return (-1.0, 0.0) if L.STANDING else (0.0, -1.0)


def moulded(reg, ink, middle, size, base, d=0.32, depth=0.24):
    """A mark sunk in the plastic: dark under its upper edge, the light on its lower one."""
    (x, y), (ux, uy) = middle, up()
    stamped(reg, ink, (x - ux * d, y - uy * d), size, shade(base, depth * 1.6))
    stamped(reg, ink, (x + ux * d * 0.6, y + uy * d * 0.6), size, shade(base, -depth * 1.5))
    stamped(reg, ink, middle, size, shade(base, -0.07))


def outline_mask(reg, draw):
    layer = Image.new("L", reg.img.size, 0)
    draw(ImageDraw.Draw(layer))
    return layer


def groove(reg, draw, base, width=0.5, depth=1.0):
    """A door's edge: its dark line and, below it, the light it catches. draw(d, box offset, width) draws the line."""
    ux, uy = up()
    for d, tone, w in ((-0.45, shade(base, 0.5 * depth), width * 0.9), (0.0, shade(base, -0.36 * depth), width)):
        layer = outline_mask(reg, lambda pen, d=d, w=w: draw(pen, ux * d, uy * d, w))
        reg.img.paste(Image.new("RGBA", reg.img.size, tone + (255,)), (0, 0), layer)


def door(reg, middle, size, r, base, width=0.5):
    (x, y), (w, h) = middle, size

    def draw(pen, dx, dy, wide):
        pen.rounded_rectangle(reg.box(x + dx - w / 2, y + dy - h / 2, x + dx + w / 2, y + dy + h / 2), radius=r * reg.sx, outline=255, width=reg.width(wide))
    groove(reg, draw, base, width)


def hole(reg, x, y, r, base, inside):
    """A round hole through the plastic, seen from a little above: its far wall lit, the dark under its upper edge."""
    ux, uy = up()
    reg.circle(x, y, r, shade(base, -0.14))
    reg.circle(x - ux * 0.1 * r, y - uy * 0.1 * r, r * 0.96, shade(base, 0.12))
    reg.circle(x + ux * 0.12 * r, y + uy * 0.12 * r, r * 0.84, inside)


# ---- The console -----------------------------------------------------------------------------------------------------------

def top():
    """The top from above: its front at the bottom."""
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, CASE)
    at = lambda x, y: (x + L.HALF, L.DEPTH - y)  # noqa: E731
    V = L.VENTS
    (y0, y1), pitch = V["y"], (V["y"][1] - V["y"][0]) / (V["count"] - 1)
    for side in (-1, 1):
        for row, x in enumerate(V["x"]):
            for k in range(V["count"] - row % 2):
                hole(reg, *at(side * x, y0 + pitch * (k + 0.5 * (row % 2))), V["r"], CASE, (92, 95, 96))
    y = L.DEPTH - L.SEAM
    reg.line([(0.0, y - 0.55), (L.WIDTH, y - 0.55)], shade(CASE, 0.3), 0.5)
    reg.line([(0.0, y), (L.WIDTH, y)], (104, 106, 107), 0.75)
    (a, b), high = L.WORD["y"], L.WORD["h"]                  # it reads away from the front, its top to the left
    moulded(reg, word().transpose(Image.ROTATE_90), at(0.0, (a + b) / 2), (high, b - a), CASE, 0.34, 0.2)
    return reg


def dished(reg, x, y, r, low, high):
    """The shade a dish holds, dark under its upper edge and light on its lower side."""
    ux, uy = up()
    w, h = reg.img.size
    across, down = np.meshgrid((np.arange(w) + 0.5) / reg.sx - x, (np.arange(h) + 0.5) / reg.sy - y)
    away = np.hypot(across, down)
    k = (across * ux + down * uy) / r
    tone = np.where(k > 0, low * k, -high * k)
    base = np.asarray(reg.img.convert("RGB")).astype(float)
    out = np.where((away < r)[..., None], np.clip(base * (1 + tone[..., None]), 0, 255), base)
    reg.img = Image.fromarray(np.uint8(out)).convert("RGBA")
    reg.draw = ImageDraw.Draw(reg.img)


def front():
    """The faceplate from in front."""
    reg = Region(L.REGIONS["front"], L.WIDTH, L.HEIGHT, CASE)
    at = lambda x, z: (x + L.HALF, L.HEIGHT - z)  # noqa: E731
    P, S = L.POWER, L.SLOT
    dished(reg, *at(*P["at"]), P["dish"][0], -0.10, 0.09)
    dished(reg, *at(L.EJECT["middle"], S["z"]), L.EJECT["dish"][0], -0.07, 0.06)
    reg.circle(*at(*P["at"]), P["dish"][0], None, shade(CASE, 0.35), 0.35)
    for name, letter in (("a", "A"), ("b", "B")):
        where, (w, h) = at(*L.MEMORY[name]), L.MEMORY["size"]
        door(reg, where, (w, h), h / 2, CASE)
        for (dx, dy), tone in ((up(), -0.2), ((0.0, 0.0), 0.1)):
            reg.text(f"Memory Unit {letter}", "segoeui.ttf", 3.9, where[0] + dx * 0.16, where[1] + dy * 0.16, shade(CASE, tone))
    r = L.SYNC["r"]
    door(reg, at(*L.SYNC["at"]), (2 * r, 2 * r), r, CASE, 0.7)
    x, y = at(L.SYNC["at"][0] + r + 3.0, L.SYNC["at"][1])
    for k in range(3):                                      # its waves
        reg.draw.arc(reg.box(x + 0.9 * k - 2.2, y - 1.7, x + 0.9 * k + 0.4, y + 1.7), -50, 50, fill=shade(CASE, -0.16), width=reg.width(0.3))
    w, h = L.USB["size"]
    door(reg, at(*L.USB["at"]), (w, h), w / 2, CASE)
    for x, z in L.DOTS:
        hole(reg, *at(x, z), 1.2, CASE, shade(CASE, -0.12))
    x, y = at(*P["at"])                                     # the power mark, its bar towards the console's top as it stands
    (r0, r1), (b0, b1, half) = L.MARK["r"], L.MARK["bar"]
    reg.draw.arc(reg.box(x - r1, y - r1, x + r1, y + r1), 220, 140, fill=(112, 116, 116), width=reg.width(r1 - r0))
    reg.rect_(x - b1, y - half, x - b0, y + half, (112, 116, 116), half)
    return reg


def back():
    """The back, as it is looked at: its left is the console's right."""
    reg = Region(L.PARTS["back"], L.WIDTH, L.HEIGHT, CASE)
    at = lambda x, z: (L.HALF - x, L.HEIGHT - z)  # noqa: E731
    for x0, x1, z0, z1 in L.PANELS:
        reg.rect_(*at(x1, z1), *at(x0, z0), shade(CASE, -0.05), 6.0)
        door(reg, at((x0 + x1) / 2, (z0 + z1) / 2), (x1 - x0, z1 - z0), 6.0, CASE, 0.45)
    H = L.HOLES
    (a, b), n = H["x"], H["count"]
    pitch = (a - b) / (n - 1)
    for k, z in enumerate(H["rows"][0] + H["rows"][1]):
        odd = k % 5 % 2
        for i in range(n - odd):
            hole(reg, *at(a - pitch * (i + 0.5 * odd), z), H["r"], CASE, (26, 28, 29))
    x, y = at(0.0, L.JOINT)
    reg.line([(0.0, y + 0.45), (L.WIDTH, y + 0.45)], shade(CASE, 0.4), 0.4)
    reg.line([(0.0, y), (L.WIDTH, y)], (118, 120, 121), 0.5)
    for name, (x0, x1, z0, z1) in L.SOCKETS.items():        # the bevel each socket is sunk in
        reg.rect_(*at(x1 + 4.0, z1 + (0.6 if name != "av" else 2.0)), *at(x0 - 4.0, z0 - 5.0), shade(CASE, -0.1), 3.4)
        reg.rect_(*at(x1 + 3.0, z0), *at(x0 - 3.0, z0 - 4.2), shade(CASE, -0.03), 2.2)
    label(reg, at)
    for x, z0, z1 in L.LOCKS:
        reg.rect_(*at(x + 1.7, z1), *at(x - 1.7, z0), (44, 46, 47), 1.7, shade(CASE, -0.25), 0.4)
    for mark, x, z in (("A/V", -78.0, 33.2), ("I/O", -134.4, 27.0)):
        reg.text(mark, "segoeui.ttf", 4.6, *at(x, z), shade(CASE, -0.14))
    return reg


def label(reg, at):
    """The rating panel: its title, its lines and its bar code, without a serial number."""
    ink = (140, 142, 146)
    reg.text("Xbox 360 CONSOLE", "segoeuil.ttf", 4.6, *at(-100.0, 69.2), ink)
    for k, line in enumerate(("MICROSOFT CORPORATION, REDMOND, WA 98052-6399 USA", "REFER TO THE USER'S MANUAL FOR THE CORRECT POWER SUPPLY MODEL",
                              "SEE PRINTED MANUAL FOR PATENT INFORMATION")):
        reg.text(line, "arial.ttf", 1.75, *at(-100.0, 65.4 - 2.4 * k), ink)
    x, k = -67.0, 0
    while x > -116.0:
        wide = (0.5, 0.9, 0.4, 1.3, 0.6)[k * 7 % 5]
        reg.rect_(*at(x, 52.4), *at(x - wide, 46.6), (96, 98, 102))
        x, k = x - wide - (0.6, 1.0, 0.5)[k * 5 % 3], k + 1
    reg.text("CE", "arialbd.ttf", 5.0, *at(-136.0, 68.0), ink)
    for x, z, w in ((-137.0, 49.0, 9.0), (-137.0, 45.6, 9.0), (-59.0, 58.0, 7.0), (-59.0, 48.0, 6.0), (-130.0, 57.4, 10.0), (-130.0, 54.8, 10.0)):
        reg.rect_(*at(x + w / 2, z + 0.7), *at(x - w / 2, z - 0.7), shade(CASE, -0.18))


def grille():
    """An end's grille from outside: y across, z down from the top. Round holes in a staggered grid, the metal behind them bright."""
    reg = Region(L.PARTS["grille"], L.DEPTH, L.HEIGHT, PART_TONES["grille"])
    (px, pz), r = L.GRILLE["pitch"], L.GRILLE["r"]
    ux, uy = up()
    for j in range(int(L.HEIGHT / pz) + 1):
        for i in range(int(L.DEPTH / px) + 1):
            x, y = 1.6 + i * px + (px / 2 if j % 2 else 0.0), 2.4 + j * pz
            reg.circle(x, y, r + 0.3, shade(PART_TONES["grille"], 0.22))
            reg.circle(x, y, r, HOLE)
            reg.circle(x + 0.35, y + 0.55, r * 0.55, (156, 164, 161))
    return reg


def bar():
    """The tray's front: brushed chrome, the room's light fading along it, XBOX 360 moulded at its right."""
    x0, x1 = L.SLOT["x"]
    high = L.SLOT["h"] - 2 * L.SLOT["gap"]
    reg = Region(L.PARTS["bar"], x1 - x0, high, (170, 174, 180))
    w, h = reg.img.size
    t, down = np.linspace(0, 1, w)[None, :], np.linspace(0, 1, h)[:, None]
    tone = 188 - 52 * t ** 0.8 + 14 * np.exp(-((t - 0.3) / 0.13) ** 2) + 16 * (0.5 - down)
    reg.img = Image.fromarray(np.uint8(np.clip(np.stack([tone * 0.985, tone, tone * 1.02], -1), 0, 255))).convert("RGBA")
    reg.draw = ImageDraw.Draw(reg.img)
    a, b = L.TRAY_WORD["x"]
    middle, size, ink = ((a + b) / 2 - x0, high / 2), (b - a, L.TRAY_WORD["h"]), word()
    stamped(reg, ink, (middle[0] + 0.35, middle[1] + 0.3), size, (70, 73, 78))
    stamped(reg, ink, (middle[0] - 0.3, middle[1] - 0.25), size, (238, 240, 243))
    stamped(reg, ink, middle, size, (168, 172, 178))
    return reg


def eject():
    """Eject's face, 20 mm square about its arc's middle: chrome, its mark."""
    reg = Region(L.PARTS["eject"], 20.0, 20.0, (188, 192, 197))
    for d, tone in ((0.25, (96, 100, 105)), (0.0, (236, 238, 241))):       # the mark: pointing away from the tray
        reg.poly([(6.4 + d, 10.0 + d), (9.4 + d, 7.2 + d), (9.4 + d, 12.8 + d)], tone)
        reg.rect_(10.2 + d, 7.2 + d, 11.0 + d, 12.8 + d, tone)
    return reg


def latch():
    w, h = L.LATCH["size"]
    reg = Region(L.PARTS["latch"], w, h, (196, 199, 203))
    reg.rect_(0.0, 0.0, w, h, (196, 199, 203), h / 2, (232, 234, 237), 0.9)
    reg.text("HDD", "segoeui.ttf", 11.0, 20.0, h / 2, (186, 189, 194))
    return reg


# ---- The controller ----------------------------------------------------------------------------------------------------------

def face():
    """The controller's face from above."""
    x0, x1, y0, y1 = L.PAD_VIEW
    reg = Region(L.PARTS["face"], x1 - x0, y1 - y0, PAD)
    at = lambda x, y: (x - x0, y1 - y)  # noqa: E731
    P = L.PAD
    for side in (-1, 1):                                    # the bumpers' edges
        reg.line([at(side * L._pad(px, py)[0], L._pad(px, py)[1]) for px, py in ((1730, 2170), (1790, 2150), (1880, 2156), (1980, 2184), (2080, 2230))], shade(PAD, -0.3), 0.45)
    faint = shade(PAD, -0.12)
    (gx, gy), (_, far) = P["guide"], P["ring"]
    for side, name in ((-1, "back"), (1, "start")):
        x, y = P[name]
        w, h = P["small"]
        reg.rect_(*at(x - w - 0.5, y + h + 0.5), *at(x + w + 0.5, y - h - 0.5), shade(PAD, -0.17), h + 0.4)
        reg.rect_(*at(x - w, y + h), *at(x + w, y - h), shade(PAD, 0.1), h)
        reg.poly([at(x + side * 1.6, y), at(x - side * 1.1, y + 1.7), at(x - side * 1.1, y - 1.7)], shade(PAD, -0.1))
        reg.text(name.upper(), "arialbd.ttf", 2.5, *at(x, y + 6.4), faint)
    for k, (dx, dy) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        reg.text(str(k + 1), "arial.ttf", 2.6, *at(gx + dx * (far + 0.7) * 0.8, gy + dy * (far + 0.7) * 0.86), faint)
    reg.circle(*at(gx, gy), far + 0.35, shade(PAD, -0.28))
    for x, y in P["buttons"].values():
        reg.circle(*at(x, y), L.PAD["button"] + 0.75, shade(PAD, -0.3))
        reg.circle(*at(x, y), L.PAD["button"] + 0.4, (60, 62, 64))
    return reg


def guide():
    """The Guide button: brushed silver, the green X on it."""
    r = L.PAD["ball"]
    reg = Region(L.PARTS["guide"], 2 * r, 2 * r, (170, 173, 176))
    w, h = reg.img.size
    x, y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h))
    turn, away = np.arctan2(y + 0.1, x), np.hypot(x, y)
    tone = 186 + 34 * np.cos(2 * (turn + 2.3)) * np.minimum(1, away * 1.6) - 26 * away ** 3
    reg.img = Image.fromarray(np.uint8(np.clip(np.stack([tone, tone, tone * 1.01], -1), 0, 255))).convert("RGBA")
    reg.draw = ImageDraw.Draw(reg.img)
    stamped(reg, sphere_x(), (r, r), (2 * r, 2 * r), GREEN)
    return reg


def button(name):
    """A, B, X or Y: its letter pale in its clear colour."""
    r, colour = L.PAD["button"], BUTTONS[name]
    reg = Region(L.PARTS[name], 2 * r, 2 * r, shade(colour, -0.35))
    reg.circle(r, r, r * 0.9, colour)
    layer = reg.layer()
    ImageDraw.Draw(layer).ellipse(reg.box(r * 0.3, r * 0.9, r * 1.7, r * 1.9), fill=shade(colour, 0.3) + (130,))
    reg.over(layer.filter(ImageFilter.GaussianBlur(0.35 * reg.sx)))
    reg.text(name.upper(), "arialbd.ttf", r * 1.3, r, r, shade(colour, 0.58))
    return reg


def disc():
    """The disc's label: a green band with XBOX 360, the painting, ODYSSEY."""
    d = L.DISC["diameter"]
    c = d / 2
    reg = Region(L.PARTS["disc"], d, d, PART_TONES["disc"])
    art = Image.open(PAINTING).convert("RGB")
    side = min(art.size)
    art = art.crop(((art.width - side) // 2, (art.height - side) // 2, (art.width + side) // 2, (art.height + side) // 2)).resize(reg.img.size, Image.LANCZOS)
    ImageDraw.Draw(art).rectangle(reg.box(0.0, 0.0, d, 21.0), fill=GREEN)
    ring = Image.new("L", reg.img.size, 0)
    pen = ImageDraw.Draw(ring)
    pen.ellipse(reg.box(1.6, 1.6, d - 1.6, d - 1.6), fill=255)
    pen.ellipse(reg.box(c - 20.0, c - 20.0, c + 20.0, c + 20.0), fill=0)
    reg.img.paste(art, (0, 0), ring)
    stamped(reg, word(), (c, 13.0), (42.0, 7.6), (250, 252, 246))
    for off, tone in ((0.7, (12, 14, 24)), (0.0, (255, 244, 222))):
        reg.text("ODYSSEY", "bahnschrift.ttf", 13.0, c + off, 96.0 + off, tone)
    reg.circle(c, c, 7.5, (40, 42, 46))
    return reg


def swatches(image, places, tones):
    d = ImageDraw.Draw(image)
    for name, (x, y) in places.items():
        d.rectangle([x - 18, y - 18, x + 17, y + 17], fill=tones[name])


def main(out):
    os.makedirs(out, exist_ok=True)
    for name, regions, ground, places, tones in (
            ("print", (top(), front()), CASE, L.SWATCHES, TONES),
            ("parts", (back(), grille(), face(), disc(), latch(), guide(), bar(), eject(), *(button(b) for b in "abxy")), PAD, L.PART_SWATCHES, PART_TONES)):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), ground)
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        path = os.path.join(out, f"xbox360_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
