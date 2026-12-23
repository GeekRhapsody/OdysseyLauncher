"""The Sega Game Gear card's printing, lens and screens, for the console theme's Game Gear model (game_gear.py) and its
video (game_gear_video.py). game_gear_layout.py has the measurements and where each part is in the atlas.

Writes two images into a folder:
- game_gear_print.png, laid out as game_gear_layout.REGIONS says, each region in millimetres as the model's UVs map it:
  the light on the front (game_gear_shape.py), on the back (CARTRIDGE and OPEN moulded in it), on the D-pad and on 1 and
  2; the top edge (POWER, DC 9V, EXT., PHONE, VOLUME moulded), the rating label and the serial plate, the EXT connector,
  the cartridge's label side (a made-up game from tools/made-up-games: its key art and logo under a GAME GEAR band, the
  grip's ridges, SEGA moulded in its frame) and swatches.
- game_gear_lens.png: the lens with the Game Gear switched off, the texture of the model's `video` material and the
  first and last frames of its video.

The lens and the screens are drawn here for game_gear_video.py too: the lens's black acrylic and its printing (the
coloured ovals, GAME GEAR, the power light and POWER, SEGA, PORTABLE VIDEO GAME SYSTEM: the console's own shapes, from
game_gear_lettering.svg and sega_logo.svg), the LCD's grey frame, and the LCD at the Game Gear's 160 x 144 in its 4096
colours (four bits a channel): a made-up publisher's splash, the made-up game's title and its play, a ninja drawn here
running, leaping and throwing knives over the game's painting, scrolled a whole pixel at a time as the console scrolls.
Every game on them is made up.

Make the made-up games' library first (tools/made-up-games/README.md), then run it with the system Python (Pillow,
numpy, scipy) and ImageMagick (SEGA's mark):

    python tools/console-models/game_gear_print.py artifacts/made-up-games artifacts/gamegear
"""

import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_gear_layout as L  # noqa: E402
import game_gear_shape as S  # noqa: E402
from arcade_print import Game  # noqa: E402
from dreamcast_print import mask  # noqa: E402

FONTS = "C:/Windows/Fonts/"
SS = 4                                  # supersampling while drawing


def rgb(hex_colour):
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def shade(colour, t):
    """colour darkened (t < 0) or lightened (t > 0)."""
    return mix(colour, (0, 0, 0) if t < 0 else (255, 255, 255), abs(t))


def back_out(t, s=2.2):
    """Overshoots, then settles at 1 (clip.py's, which needs Blender)."""
    t -= 1
    return 1 + t * t * ((s + 1) * t + s)


C = {name: rgb(value) for name, value in L.COLOURS.items()}
WHITE = (236, 236, 232)
OVALS = [(x, rgb(colour)) for x, colour in L.OVALS]


class Sheet:
    """A face drawn in millimetres as the model's UVs project it: x across from x0 to x1 (mirrored, x1 at the left, for
    a face seen from behind), z down from z1 at the top to z0; supersampled, then resampled to its size in pixels. Its
    two scales may differ (the lens's video): text and circles are drawn to keep their shapes on the model."""

    def __init__(self, size, span, fill, mirror=False, ss=SS):
        self.size = size
        self.x0, self.x1, self.z0, self.z1 = span
        self.mirror = mirror
        self.img = Image.new("RGBA", (size[0] * ss, size[1] * ss), tuple(fill) + (255,))
        self.draw = ImageDraw.Draw(self.img)
        self.sx = size[0] * ss / (self.x1 - self.x0)
        self.sz = size[1] * ss / (self.z1 - self.z0)

    def p(self, x, z):
        return ((self.x1 - x) if self.mirror else (x - self.x0)) * self.sx, (self.z1 - z) * self.sz

    def poly(self, points, fill):
        self.draw.polygon([self.p(x, z) for x, z in points], fill=fill)

    def ellipse(self, x, z, rx, rz, fill, degrees=0.0, n=48):
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        self.poly([(x + rx * math.cos(a) * c - rz * math.sin(a) * s, z + rx * math.cos(a) * s + rz * math.sin(a) * c)
                   for a in (2 * math.pi * k / n for k in range(n))], fill)

    def circle(self, x, z, r, fill):
        self.ellipse(x, z, r, r, fill)

    def rect(self, x0, z0, x1, z1, fill, r=0.0):
        (a, b), (c, d) = self.p(x0, z1), self.p(x1, z0)
        box = [min(a, c), min(b, d), max(a, c), max(b, d)]
        if r:
            self.draw.rounded_rectangle(box, radius=r * self.sx, fill=fill)
        else:
            self.draw.rectangle(box, fill=fill)

    def line(self, points, fill, width):
        self.draw.line([self.p(x, z) for x, z in points], fill=fill, width=max(1, round(width * self.sz)),
                       joint="curve")

    def text(self, s, font, cap, x, z, fill, anchor="m", stretch=1.0):
        """Text whose capitals are cap millimetres tall on the model, its middle (or, anchor "l", its left end) at
        (x, z); stretch widens it."""
        probe = ImageFont.truetype(FONTS + font, 400)
        top, bottom = probe.getbbox("H")[1], probe.getbbox("H")[3]
        face = ImageFont.truetype(FONTS + font, max(4, round(400 * cap * self.sz / (bottom - top))))
        box = face.getbbox(s)
        pad = round(cap * self.sz)
        mask = Image.new("L", (box[2] - box[0] + 2 * pad, box[3] - box[1] + 2 * pad), 0)
        ImageDraw.Draw(mask).text((pad - box[0], pad - box[1]), s, font=face, fill=255)
        mask = mask.resize((max(1, round(mask.width * stretch * self.sx / self.sz)), mask.height), Image.LANCZOS)
        layer = Image.new("RGBA", mask.size, tuple(fill) + (0,))
        layer.putalpha(mask)
        layer = layer.crop(layer.getbbox())
        px, pz = self.p(x, z)
        left = px if anchor == "l" else px - layer.width / 2
        self.img.alpha_composite(layer, (round(left), round(pz - layer.height / 2)))

    def shape(self, loops, fill, dx=0.0, dz=0.0, k=1.0):
        """Outlines filled even-odd, so that a letter's holes stay open, scaled by k about the origin, then moved."""
        ink = Image.new("L", self.img.size, 0)
        for loop in loops:
            layer = Image.new("L", self.img.size, 0)
            ImageDraw.Draw(layer).polygon([self.p(x * k + dx, z * k + dz) for x, z in loop], fill=255)
            ink = ImageChops.difference(ink, layer)
        self.img.paste(Image.new("RGBA", self.img.size, tuple(fill) + (255,)), (0, 0), ink)

    def sega(self, x0, x1, z0, fill):
        """SEGA's mark from x0 to x1 as it's read, its foot at z0."""
        mark = mask("sega_logo.svg", 600)
        ImageDraw.Draw(mark).rectangle([mark.width * 0.94, 0, mark.width, mark.height * 0.2], fill=0)     # its (R)
        mark = mark.crop(mark.getbbox())
        w, h = round(abs(x1 - x0) * self.sx), round(abs(x1 - x0) * mark.height / mark.width * self.sz)
        px, pz = self.p(x1 if self.mirror else x0, z0)
        self.img.paste(Image.new("RGBA", (w, h), tuple(fill) + (255,)), (round(px), round(pz) - h), mark.resize((w, h), Image.LANCZOS))

    def image(self):
        return self.img.convert("RGB").resize(self.size, Image.LANCZOS)


def swatch_blocks(atlas):
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 14, y - 14, x + 13, y + 13], fill=C[name])


def paste(atlas, region, img, grow=4):
    """A region into the atlas, its edge pixels carried grow pixels out round it, so sampling at its edges never
    picks up its neighbour's colour."""
    x, y, w, h = region
    padded = ImageOps.expand(img, grow)
    a = np.asarray(padded).copy()
    a[:grow, :] = a[grow, :]
    a[-grow:, :] = a[-grow - 1, :]
    a[:, :grow] = a[:, grow:grow + 1]
    a[:, -grow:] = a[:, -grow - 1:-grow]
    padded = Image.fromarray(a)
    x0, y0 = x - grow, y - grow
    crop = (max(0, -x0), max(0, -y0))
    atlas.paste(padded.crop((crop[0], crop[1], padded.width, padded.height)), (x0 + crop[0], y0 + crop[1]))


# ---- The back, the top edge, the D-pad, the labels -------------------------------------------------------------------

CASE = dict(black=0.075, start=0.60, full=0.97)             # the light on the matt case, on the glossy island and on the
GLOSS = dict(black=0.03, start=0.80, full=0.95)            # controls (game_gear_shape.studio())
CONTROLS = dict(black=0.035, start=0.66, full=0.92)
MOULDED = (52, 53, 57)                                     # lettering standing out of the plastic in its own colour


def grid(region, span, mirror=False):
    """The middles of a region's pixels, in millimetres."""
    w, h = L.REGIONS[region][2:]
    x0, x1, z0, z1 = span
    x, z = np.meshgrid(x0 + (np.arange(w) + 0.5) * (x1 - x0) / w, z1 - (np.arange(h) + 0.5) * (z1 - z0) / h)
    return (x[:, ::-1] if mirror else x), z


def lit(colour, level):
    """A colour under the light: level of it, in linear light."""
    linear = (np.array(C[colour]) / 255.0) ** 2.2
    return ((linear * level[..., None]) ** (1 / 2.2) * 255).round().clip(0, 255).astype(np.uint8)


def hollow(outline, x, z, reach, strength):
    """The shade a hole or a groove casts round its edge: 1 away from it, 1 - strength at it."""
    d = S.nearest(outline, x, z, closed=True)[0]
    return 1 - strength * (1 - S.ramp(d / reach))


def moulded(s, text, size, x, z):
    s.text(text, "arial.ttf", size, x, z, MOULDED)


def chevron(s, x, z, half, rise):
    s.line([(x - half, z), (x, z + rise), (x + half, z)], MOULDED, 0.4)


FACE = (-L.WIDTH / 2, L.WIDTH / 2, 0.0, L.HEIGHT)


def slopes(depth, x, z, face=-1.0):
    """A grid of depths' normals (game_gear_shape.normals(), from the grid's own steps)."""
    dx = np.gradient(depth, axis=1) / np.gradient(x, axis=1)
    dz = np.gradient(depth, axis=0) / np.gradient(z, axis=0)
    n = np.sqrt(1 + dx * dx + dz * dz)
    return -face * dx / n, face / n, -face * dz / n


def case_slopes(depth, x, z, face=-1.0):
    """slopes() of the case: its creases eased a little away from the outline, its rim turned outwards."""
    t = S.edge_of(x, z, L.ROUND)[0]
    px = 1 / abs(x[0, 1] - x[0, 0])
    eased = S.mix(depth, gaussian_filter(depth, 0.8 * px), S.ramp((t - 2.0) / 2.5))
    return S.turned_out(slopes(eased, x, z, face), x, z, face, 0.45)


def cavity(depth, px):
    """The shade where a surface lies below what's round it: depth's grid against its own blur, px pixels a millimetre."""
    return 1 - np.clip((depth - gaussian_filter(depth, 5.0 * px)) * 0.16, 0.0, 0.45)


def face():
    """The light on the front: the matt grips, and the glossy island between them."""
    x, z = grid("face", FACE)
    px = L.REGIONS["face"][2] / L.WIDTH
    depth = S.front_depth(x, z)
    case = S.studio(case_slopes(depth, x, z), **CASE) * cavity(depth.clip(-5.0, 2.0), px)
    dx, dz = L.DPAD["at"]
    for hx, hz, r in ((dx, dz, L.DPAD["well"]), *((*at, L.BUTTON["well"]) for at in L.BUTTONS.values())):
        case *= 1 - 0.5 * (1 - S.ramp((np.hypot(x - hx, z - hz) - r) / 3.0))
    case *= hollow(L.smooth_loop(L.START), x, z, 1.6, 0.5) * hollow(S.GROOVE, x, z, 1.8, 0.4)
    gloss = S.studio(case_slopes(S.island_depth(x, z), x, z), **GLOSS) * hollow(L.lens(), x, z, 1.5, 0.35)
    inside = S.within(S.ISLAND, x, z)[..., None]
    return Image.fromarray(np.where(inside, lit("gloss", gloss), lit("shell", case)))


def button():
    """The light on 1 and 2, from in front."""
    r = L.BUTTON["r"]
    x, z = grid("button", (-r, r, -r, r))
    return Image.fromarray(lit("black", S.studio(slopes(S.button_depth(np.minimum(np.hypot(x, z), r)), x, z), **CONTROLS)))


def back():
    x, z = grid("back", FACE, mirror=True)
    level = S.studio(case_slopes(S.back_depth(x, z), x, z, face=1.0), 0.09, 0.1, 0.8)
    s = Sheet(L.REGIONS["back"][2:], FACE, C["shell"], mirror=True)
    s.img.paste(Image.fromarray(lit("shell", level)).resize(s.img.size, Image.BICUBIC))
    moulded(s, "CARTRIDGE", 1.9, 0.0, 74.2)
    chevron(s, 0.0, 70.2, 6.2, -2.9)
    for side in (-1, 1):
        moulded(s, "OPEN", 1.9, side * 76.0, 17.4)
        chevron(s, side * 76.0, 20.3, 4.0, 2.3)
    return s.image()


def top():
    """The top edge from above, its back at the region's top: y back from the lens plays z's part."""
    x0, _, w, h = L.REGIONS["top"]
    s = Sheet((w, h), (-L.WIDTH / 2, L.WIDTH / 2, L.TOP_FROM, L.TOP_FROM + h * L.WIDTH / w), (40, 41, 44))
    a, b, y0, _ = L.POWER["slot"]
    moulded(s, "POWER", 1.7, (a + b) / 2, y0 - 2.4)
    moulded(s, "DC9V", 1.6, L.DC["block"][0] - 4.0, 16.6)
    moulded(s, "EXT.", 1.6, -48.0, 17.2)
    moulded(s, "PHONE", 1.6, -66.0, 17.4)
    moulded(s, "VOLUME", 1.6, (L.VOLUME[0] + L.VOLUME[1]) / 2, 17.4)
    return s.image()


def dpad():
    """The D-pad's face: the light on it, the X cut at its middle, a tick on each quarter between the arms."""
    d = L.DPAD
    x, z = d["at"]
    span = (x - 12.5, x + 12.5, z - 12.5, z + 12.5)
    gx, gz = grid("dpad", span)
    level = S.studio(slopes(S.dpad_depth(gx, gz), gx, gz), **CONTROLS)
    s = Sheet(L.REGIONS["dpad"][2:], span, C["black"])
    s.img.paste(Image.fromarray(lit("black", level)).resize(s.img.size, Image.BICUBIC))
    k = d["arm"]
    for shift, colour in ((0.0, (4, 4, 5)), (-0.28, (74, 75, 82))):      # each cut dark, its lower edge catching light
        for dx in (1, -1):
            s.line([(x - dx * k, z - k + shift), (x + dx * k, z + k + shift)], colour, 0.28)
    for dx, dz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        s.line([(x + dx * 6.9, z + dz * 6.9), (x + dx * 7.7, z + dz * 7.7)], (96, 98, 106), 0.35)
    return s.image()


def label():
    """The rating label (seen from behind): the American console's."""
    x0, x1, z0, z1 = L.LABEL
    ink = (186, 188, 190)
    s = Sheet(L.REGIONS["label"][2:], L.LABEL, (24, 25, 27), mirror=True)
    left = x1 - 1.6                                         # as it's read, its left is the console's right
    s.sega(left - 13.0, left, z1 - 5.6, ink)
    for text, size, x, z in (("RATING: DC 9V  3W   6 AA BATTERIES (LR6)", 1.35, left - 15.0, z1 - 2.6),
                             ("AC ADAPTOR: USE 2103 AC ADAPTOR ONLY", 1.35, left - 15.0, z1 - 5.4),
                             ("GAME GEAR  MODEL 2110      SEGA ENTERPRISES, LTD.   MADE IN TAIWAN", 1.1, left, z1 - 8.2),
                             ("This device complies with Part 15 of the FCC Rules. Operation is subject", 1.05, left - 1.0, z1 - 11.2),
                             ("to the following two conditions: (1) This device may not cause harmful", 1.05, left - 1.0, z1 - 13.1),
                             ("interference, and (2) this device must accept any interference received,", 1.05, left - 1.0, z1 - 15.0),
                             ("including interference that may cause undesired operation.", 1.05, left - 1.0, z1 - 16.9)):
        s.text(text, "arial.ttf", size, x, z, ink, anchor="l")
    s.line([(x1 - 1.0, z1 - 9.6), (x0 + 1.0, z1 - 9.6), (x0 + 1.0, z0 + 1.0), (x1 - 1.0, z0 + 1.0), (x1 - 1.0, z1 - 9.6)], ink, 0.2)
    return s.image()


def serial():
    x0, x1, z0, z1 = L.SERIAL
    s = Sheet(L.REGIONS["serial"][2:], L.SERIAL, (24, 25, 27), mirror=True)
    s.rect(x0 + 1.2, z0 + 3.4, x1 - 1.2, z1 - 1.0, (214, 214, 210))
    s.text("012710942", "arial.ttf", 3.2, 0.0, (z0 + z1) / 2 + 1.2, (24, 24, 26), stretch=1.15)
    s.text("SEGA OF AMERICA, INC.", "arial.ttf", 1.2, 0.0, z0 + 1.7, (200, 200, 198))
    return s.image()


def ext():
    """The EXT connector from above: its metal shell round its contacts, the two corners towards the back cut off."""
    x0, x1, y0, y1 = L.EXT
    s = Sheet(L.REGIONS["ext"][2:], L.EXT, C["dark"])
    for grow, colour in ((0.3, C["metal"]), (0.75, (30, 30, 32))):
        a, b, c, d = x0 + grow, x1 - grow, y0 + grow, y1 - grow
        s.poly([(a, c), (b, c), (b, d - 1.2), (b - 1.2, d), (a + 1.2, d), (a, d - 1.2)], colour)
    s.rect(x0 + 2.8, y0 + 2.0, x1 - 2.8, y0 + 2.9, (92, 90, 86))
    for k in range(10):
        x = x0 + 3.4 + k * (x1 - x0 - 6.8) / 9
        s.line([(x, y0 + 1.9), (x, y0 + 2.6)], C["gold"], 0.35)
    return s.image()


# ---- The cartridge's label side --------------------------------------------------------------------------------------

def gg_mark(s, x, z, cap, ink=WHITE):
    """GAME GEAR in one line in the console's lettering, its three ovals before it, its left end (as it's read) at x."""
    dx = -1.0 if s.mirror else 1.0
    for k, (_, colour) in enumerate(OVALS):
        s.ellipse(x + dx * (cap * 0.42 + k * cap * 0.95), z, cap * 0.32, cap * 0.5, colour, degrees=-25.0 * dx)
    loops = L.lettering("gamegear")
    line = max(p[1] for loop in loops for p in loop) - 4.6              # GAME's letters stand over this, GEAR's under it
    at = x + dx * cap * 3.1
    for word in ([q for q in loops if min(p[1] for p in q) > line], [q for q in loops if min(p[1] for p in q) <= line]):
        left, right = min(p[0] for q in word for p in q), max(p[0] for q in word for p in q)
        foot, head = min(p[1] for q in word for p in q), max(p[1] for q in word for p in q)
        k = cap / (head - foot)
        s.shape([[(dx * (a - left), b - foot) for a, b in q] for q in word], ink, at, z - cap / 2, k)
        at += dx * ((right - left) * k + cap * 0.45)


def cart_label(game):
    c = L.CART
    w, h = c["width"], c["height"]
    s = Sheet(L.REGIONS["cart"][2:], (-w / 2, w / 2, 0.0, h), C["cart"], mirror=True)
    for k in range(3):                                     # the grip's ridges
        z = 58.6 - 1.5 * k
        s.line([(-19.0, z), (19.0, z)], shade(C["cart"], -0.6), 0.45)
        s.line([(-19.0, z - 0.45), (19.0, z - 0.45)], shade(C["cart"], 0.2), 0.25)
    x0, x1, z0, z1 = c["label"]
    r_top, r_bottom = c["label_r"]
    s.rect(x0, z0, x1, z1, (18, 18, 20), r=r_bottom)
    s.rect(x0, z1 - 2 * r_top, x1, z1, (18, 18, 20), r=r_top)
    band = z1 - 7.0
    art = game.keyart
    aw = art.width
    crop = art.crop((0, round(aw * 0.18), aw, round(aw * 0.18 + aw * (band - z0 - 0.6) / (x1 - x0 - 1.2))))
    (a, b), (cc, d) = s.p(x1 - 0.6, band - 0.3), s.p(x0 + 0.6, z0 + 0.6)
    box = [round(min(a, cc)), round(min(b, d)), round(max(a, cc)), round(max(b, d))]
    s.img.paste(ImageOps.fit(crop, (box[2] - box[0], box[3] - box[1]), Image.LANCZOS), (box[0], box[1]))
    logo = game.logo
    k = min((box[2] - box[0]) * 0.74 / logo.width, (box[3] - box[1]) * 0.42 / logo.height)
    logo = logo.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS)
    s.img.alpha_composite(logo, (round((box[0] + box[2] - logo.width) / 2), round(box[1] + (box[3] - box[1]) * 0.05)))
    s.rect(x0 + 0.6, band, x1 - 0.6, z1 - 0.6, (14, 14, 16), r=r_top - 0.6)
    gg_mark(s, x1 - 4.0, (band + z1) / 2 - 0.3, 3.0)       # seen from its label side, its left is the cartridge's +x
    s.text(game.publisher.upper(), "arialbd.ttf", 1.5, x0 + 9.0, (band + z1) / 2 - 0.3, (190, 190, 196))
    sx, sz, sw, sh = c["sega"]                            # SEGA, moulded in its frame
    light = shade(C["cart"], 0.2)
    s.rect(sx - sw / 2, sz - sh / 2, sx + sw / 2, sz + sh / 2, light, r=sh / 2)
    s.rect(sx - sw / 2 + 0.5, sz - sh / 2 + 0.5, sx + sw / 2 - 0.5, sz + sh / 2 - 0.5, shade(C["cart"], -0.25), r=sh / 2 - 0.5)
    s.sega(sx - 7.6, sx + 7.6, sz - 2.25, light)
    return s.image()


def print_atlas(game, out):
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["shell"])
    for name, draw in (("face", face), ("back", back), ("button", button), ("top", top), ("dpad", dpad), ("label", label), ("serial", serial), ("ext", ext),
                       ("cart", lambda: cart_label(game))):
        paste(atlas, L.REGIONS[name], draw())
    swatch_blocks(atlas)
    atlas.save(out, optimize=True)


# ---- The lens --------------------------------------------------------------------------------------------------------

def lens_sheet():
    return Sheet(L.LENS_PX, L.LENS, C["dark"], ss=4)


def lens_base():
    """The lens switched off: the black acrylic and its printing, the LCD's frame, the LCD itself grey."""
    s = lens_sheet()
    x, z, r = L.LED
    height, a, b, lean = L.OVAL
    for at, colour in OVALS:
        s.ellipse(at, height, a, b, colour, degrees=lean)
    s.shape(L.lettering("gamegear"), WHITE)
    s.circle(x, z, r, (52, 50, 48))
    s.circle(x, z, r - 0.35, (92, 84, 80))
    s.circle(x - 0.5, z + 0.5, 0.4, (176, 170, 166))
    s.shape(L.lettering("power"), (206, 206, 204))
    s.sega(*L.SEGA, WHITE)
    s.shape(L.lettering("portable"), C["teal"])
    frame(s)
    return s.image()


def frame(s):
    """The LCD's frame: a flat lip, then the bevel down to the LCD, its sides lit as from above."""
    grey, f = C["frame"], L.FRAME
    s.poly(L.frame(), shade(grey, 0.1))
    x1, z0, z1 = f["foot"]
    lip = [L.frame(f["lip"])[k] for k in range(len(L.frame()))]
    s.poly(lip, grey)
    top = [p for p in lip if p[1] > 90.0]
    foot = [p for p in lip if p[1] < 50.0]
    side = f["half"] - f["lip"]
    s.poly([p for p in top] + [(-x1, z1), (x1, z1)], shade(grey, -0.18))
    s.poly([(side, max(p[1] for p in foot)), (x1, z0), (x1, z1), (side, min(p[1] for p in top))], shade(grey, 0.06))
    s.poly([(-side, max(p[1] for p in foot)), (-x1, z0), (-x1, z1), (-side, min(p[1] for p in top))], shade(grey, -0.05))
    s.poly([p for p in sorted(foot)] + [(x1, z0), (-x1, z0)], shade(grey, 0.3))
    x1, z0, z1 = f["lcd"]
    s.rect(-x1 - 0.5, z0 - 0.4, x1 + 0.5, z1 + 0.4, shade(grey, -0.45))
    s.rect(-x1, z0, x1, z1, C["lcd_off"])


def window_box():
    """The LCD's window in the video's pixels (x0, y0, x1, y1)."""
    x1, z0, z1 = L.FRAME["lcd"]
    x0 = -x1
    lx0, lx1, lz0, lz1 = L.LENS
    w, h = L.LENS_PX
    return (round((x0 - lx0) / (lx1 - lx0) * w), round((lz1 - z1) / (lz1 - lz0) * h),
            round((x1 - lx0) / (lx1 - lx0) * w), round((lz1 - z0) / (lz1 - lz0) * h))


def led_glow():
    """The power light lit, and its glow on the acrylic round it: an RGBA layer the size of the video."""
    s = Sheet(L.LENS_PX, L.LENS, (0, 0, 0), ss=3)
    s.img = Image.new("RGBA", s.img.size, (255, 60, 40, 0))
    s.draw = ImageDraw.Draw(s.img)
    x, z, r = L.LED
    s.ellipse(x, z, r * 3.2, r * 3.2, (255, 60, 40, 70))
    s.img = s.img.filter(ImageFilter.GaussianBlur(r * 1.6 * s.sz))
    s.draw = ImageDraw.Draw(s.img)
    s.circle(x, z, r, (255, 64, 40, 255))
    s.circle(x - 0.3, z + 0.3, r * 0.45, (255, 200, 170, 255))
    return s.img.resize(L.LENS_PX, Image.LANCZOS)


def sheen():
    """A faint gleam across the acrylic, over everything under it."""
    w, h = L.LENS_PX
    layer = Image.new("L", (w, h), 0)
    ImageDraw.Draw(layer).polygon([(w * 0.08, 0), (w * 0.34, 0), (w * 0.2, h), (-w * 0.06, h)], fill=16)
    return layer.filter(ImageFilter.GaussianBlur(w * 0.03))


class Lens:
    """The lens's video frames: the lens switched off, with the LCD's picture, the backlight and the light over it."""

    def __init__(self):
        self.base = lens_base()
        self.window = window_box()
        self.glow = led_glow()
        self.gleam = sheen()
        self.white = Image.new("RGB", L.LENS_PX, (255, 255, 255))

    def frame(self, lcd=None, backlight=0.0, light=0.0):
        """lcd: the LCD's 160 x 144 picture as it shows (or None for black); backlight and light: 0 (off) to 1."""
        img = self.base.copy()
        if backlight > 0:
            x0, y0, x1, y1 = self.window
            black = mix(C["lcd_off"], (12, 14, 22), backlight)
            img.paste(black, (x0, y0, x1, y1))
            if lcd is not None:
                big = lcd.resize((L.LCD_PX[2], L.LCD_PX[3]), Image.NEAREST).filter(ImageFilter.GaussianBlur(0.4))
                if backlight < 1:
                    big = Image.blend(Image.new("RGB", big.size, black), big, backlight)
                img.paste(big, L.LCD_PX[:2])
        if light > 0:
            glow = self.glow.copy()
            glow.putalpha(glow.getchannel("A").point(lambda a: round(a * light)))
            img = img.convert("RGBA")
            img.alpha_composite(glow)
            img = img.convert("RGB")
        return Image.composite(self.white, img, self.gleam)


# ---- The Game Gear's screens -----------------------------------------------------------------------------------------
# Everything here is at the LCD's 160 x 144. Its pixels are a fifth wider than they're tall, so pictures are cut to
# 4:3 before they're squeezed into it, and shapes drawn in it are drawn a fifth narrower.

W, H = L.LCD
ASPECT = 1.2


def gg_colours(img):
    """Each channel to the nearest of the Game Gear's 16 levels."""
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    return Image.fromarray((np.round(a / 17) * 17).clip(0, 255).astype(np.uint8))


def reduced(img, colours):
    """A picture in the Game Gear's colours, at most `colours` of them, no dithering (the palette that covers the
    picture's colours best, so its greys and the moon's shades survive beside the greens)."""
    img = gg_colours(img).quantize(colours, Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
    return gg_colours(img.convert("RGB"))


def painted_out(painting):
    """The game's painting with its own hero and knives painted out: each column carried down from the band above them
    (the bamboo and the sky run straight up and down), so the ninja drawn over it is the only one."""
    a = np.asarray(painting.convert("RGB")).copy()
    for (x0, x1), (y0, y1), (b0, b1) in (((200, 350), (148, 254), (96, 146)), ((340, 442), (176, 236), (120, 172))):
        for y in range(y0, y1):
            a[y, x0:x1] = a[b0 + (y - y0) % (b1 - b0), x0:x1]
    return Image.fromarray(a)


class Screens:
    """The made-up game's screens: its publisher's splash, its title, its play."""

    VIEW = (50.0, 420.0)        # the painting's rows the play shows (its ground, the moon, the canopy over the score)

    def __init__(self, made_up):
        stem, system = L.MADE_UP
        self.game = Game(stem, made_up, system)
        self.font = self.game.screens          # the made-up games' 5 x 7 bitmap font: font.text(...)
        field = painted_out(Image.open(self.game.painting))
        top, bottom = self.VIEW
        scale = H / (bottom - top)              # the LCD's rows a painting's pixel
        self.scale = scale
        width = round(field.width * scale / ASPECT)
        strip = field.crop((0, top, field.width, bottom)).resize((width, H), Image.LANCZOS)
        self.strip = reduced(strip, 30)
        art = self.game.keyart
        ah = round(art.width * 3 / 4)
        title = art.crop((0, round(art.height * 0.16), art.width, round(art.height * 0.16) + ah))
        self.title_art = reduced(title.resize((W, H), Image.LANCZOS).point(lambda v: round(v * 0.82)), 24)
        logo = self.game.logo
        lw = 138
        lh = round(lw * ASPECT * logo.height / logo.width)
        logo = logo.resize((lw, lh), Image.LANCZOS)
        alpha = logo.getchannel("A").point(lambda a: 255 if a > 120 else 0)
        self.logo = reduced(logo.convert("RGB"), 14)
        self.logo.putalpha(alpha)

    # The ground under the ninja, in the painting's rows, along its width.
    @staticmethod
    def ground(px):
        return 335.0 if px < 228 else 396.0 if px < 460 else 372.0

    def text(self, img, x, y, s, colour, shadow="#000000"):
        a = np.asarray(img).copy()
        self.font.text(a, x, y, s, colour, shadow=shadow)
        return Image.fromarray(a)

    def splash(self, t):
        """The made-up publisher's splash, t frames in: its letters drop in one by one, a glint crosses them, then
        PRESENTS."""
        img = Image.new("RGB", (W, H), (0, 0, 0))
        name = self.game.publisher.upper()
        big = 8                                  # drawn at 8 times, then reduced to whole pixels
        f = ImageFont.truetype(FONTS + "ariblk.ttf", 22 * big)
        widths = [f.getlength(name[:k]) / ASPECT for k in range(len(name) + 1)]
        x0 = (W * big - widths[-1]) / 2
        layer = Image.new("RGBA", (W * big, H * big), (255, 255, 255, 0))
        top, bottom = np.array([120.0, 230.0, 255.0]), np.array([30.0, 80.0, 220.0])
        for k, ch in enumerate(name):
            u = (t - 2 * k) / 6
            if u < 0:
                continue
            e = back_out(min(1.0, u), 1.6)
            y = round((50 - 44 * (1 - e)) * big)
            letter = Image.new("L", (round(f.getlength(ch)) + 4 * big, 30 * big), 0)
            ImageDraw.Draw(letter).text((2 * big, 0), ch, font=f, fill=255)
            letter = letter.resize((max(1, round(letter.width / ASPECT)), letter.height), Image.LANCZOS)
            grad = np.linspace(0.0, 1.0, letter.height)[:, None, None]
            colour = np.broadcast_to(top * (1 - grad) + bottom * grad, (letter.height, letter.width, 3))
            fill = Image.fromarray(np.dstack([colour.astype(np.uint8), np.asarray(letter)]), "RGBA")
            outline = Image.new("RGBA", letter.size, (255, 255, 255, 0))
            outline.putalpha(letter.filter(ImageFilter.MaxFilter(2 * big + 1)))
            spot = (round(x0 + widths[k] - 2 * big / ASPECT), y - 2 * big)
            layer.alpha_composite(outline, spot)
            layer.alpha_composite(fill, spot)
        if 18 <= t < 28:                         # the glint, across the letters only
            band = Image.new("L", layer.size, 0)
            gx = (t - 18) / 10 * (W * big * 1.4) - W * big * 0.2
            ImageDraw.Draw(band).polygon([(gx, 0), (gx + 9 * big, 0), (gx - 16 * big, H * big),
                                          (gx - 25 * big, H * big)], fill=255)
            glint = Image.new("RGBA", layer.size, (255, 255, 255, 0))
            glint.putalpha(ImageChops.multiply(band, layer.getchannel("A")))
            layer.alpha_composite(glint)
        small = layer.resize((W, H), Image.BOX)
        img.paste(gg_colours(small.convert("RGB")), (0, 0), small.getchannel("A").point(lambda a: 255 if a > 100 else 0))
        if t >= 22 and not 24 <= t < 26:
            img = self.text(img, (W - 8 * 7) // 2, 92, "PRESENTS", "#9AA4B8", shadow=None)
        return img

    def title(self, t, pressed=None):
        """The title, t frames in: the key art, embers rising over it, the logo, PRESS START BUTTON blinking (fast once
        START has been pressed, pressed frames before)."""
        img = self.title_art.copy()
        d = ImageDraw.Draw(img)
        rng = random.Random(1991)
        for _ in range(26):                      # embers, drifting up
            x0, y0, speed = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.6, 1.4)
            y = (y0 - speed * t) % H
            x = x0 + 2.5 * math.sin(t * 0.15 + y0)
            d.point((round(x) % W, round(y)), fill=(255, 170, 34) if rng.random() < 0.6 else (255, 238, 102))
        img.paste(self.logo, (round((W - self.logo.width) / 2), 4), self.logo)
        blink = (t % 4) < 2 if pressed is not None else (t % 20) < 13
        if blink:
            img = self.text(img, (W - 18 * 7) // 2, 104, "PRESS START BUTTON", "#FFFFFF")
        line = self.game.year + " " + self.game.publisher.upper()
        return self.text(img, (W - len(line) * 7) // 2, 128, line, "#BBBBBB")

    def ninja(self, pose, phase):
        """The ninja facing right, its feet's middle at the bottom middle of its picture: pose "stand", "run" (phase
        0 to 1 through a stride), "jump" (phase 0 to 1 through the leap) or "throw"; drawn at 8 times in shapes, then
        reduced to whole pixels in four colours."""
        k = 8
        w, h = 34, 44
        img = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        suit, lit, red, skin = (34, 34, 85), (102, 119, 204), (238, 34, 34), (238, 204, 153)

        def p(x, y):                                     # display units from the feet (y up), squeezed into LCD pixels
            return ((w / 2 + x / ASPECT) * k, (h - 1 - y) * k)

        def limb(a, b, width, colour):
            d.line([p(*a), p(*b)], fill=colour, width=round(width * k))
            for q in (a, b):
                x, y = p(*q)
                r = width * k / 2
                d.ellipse([x - r, y - r, x + r, y + r], fill=colour)

        def leg(hip, thigh, shin, colour):
            knee = (hip[0] + 9 * math.sin(math.radians(thigh)), hip[1] - 9 * math.cos(math.radians(thigh)))
            foot = (knee[0] + 9 * math.sin(math.radians(shin)), knee[1] - 9 * math.cos(math.radians(shin)))
            limb(hip, knee, 4.2, colour)
            limb(knee, foot, 3.6, colour)
            d.polygon([p(foot[0] - 1.5, foot[1] - 0.5), p(foot[0] + 3.6, foot[1] - 0.5), p(foot[0] + 3.0, foot[1] + 1.6),
                       p(foot[0] - 1.5, foot[1] + 1.6)], fill=colour)

        def arm(shoulder, upper, fore, colour):
            elbow = (shoulder[0] + 6.5 * math.sin(math.radians(upper)), shoulder[1] - 6.5 * math.cos(math.radians(upper)))
            hand = (elbow[0] + 6 * math.sin(math.radians(fore)), elbow[1] - 6 * math.cos(math.radians(fore)))
            limb(shoulder, elbow, 3.2, colour)
            limb(elbow, hand, 2.8, colour)
            return hand

        lift, lean = 0.0, 8.0
        if pose == "run":
            s = math.sin(2 * math.pi * phase)
            c = math.cos(2 * math.pi * phase)
            legs = [(32 * s, 32 * s - 50 * max(0.0, -c) - 12), (-32 * s, -32 * s - 50 * max(0.0, c) - 12)]
            arms = [(-38 * s + 10, -38 * s + 80), (38 * s + 10, 38 * s + 80)]
            lift = 1.2 * abs(c)
            lean = 14.0
        elif pose == "jump":
            tuck = math.sin(math.pi * min(1.0, phase * 1.4))
            legs = [(65 * tuck, -30 * tuck), (-30 * tuck, -100 * tuck)]   # a knee up in front, the far leg trailing
            arms = [(-60, 20), (120, 160)]
            lean = 10.0 + 10 * tuck
        elif pose == "throw":
            legs = [(28, 10), (-30, -40)]
            arms = [(95, 92), (-40, 20)]                                   # the near arm thrown forward
            lean = 16.0
        else:
            legs = [(8, 0), (-8, 0)]
            arms = [(-10, 30), (20, 60)]
        hip = (0.0, 19.0 + lift)
        tilt = math.radians(lean)
        neck = (hip[0] + 11 * math.sin(tilt), hip[1] + 11 * math.cos(tilt))
        head = (neck[0] + 3.4 * math.sin(tilt), neck[1] + 4.6)
        # The scarf, streaming back from the neck in a wave.
        wave = [(neck[0] - 1.5 - 1.9 * j, neck[1] - 0.4 + 0.6 * j / 3 + 1.6 * math.sin(phase * 2 * math.pi * 2 + j * 0.9))
                for j in range(9)]
        d.polygon([p(x, y + 1.3) for x, y in wave] + [p(x, y - 1.0) for x, y in reversed(wave)], fill=red)
        leg(hip, legs[1][0], legs[1][1], suit)              # the far leg and arm, then the body, then the near ones
        arm((neck[0] - 0.5, neck[1] - 1.0), arms[1][0], arms[1][1], suit)
        limb(hip, neck, 7.0, suit)
        limb((hip[0] + 1.8, hip[1] + 1.0), (neck[0] + 1.8, neck[1] - 1.0), 2.2, lit)
        d.line([p(hip[0] - 3.2, hip[1] + 0.6), p(hip[0] + 3.4, hip[1] + 0.6)], fill=red, width=round(1.8 * k))
        leg(hip, legs[0][0], legs[0][1], suit)
        hand = arm((neck[0] + 0.5, neck[1] - 1.2), arms[0][0], arms[0][1], suit)
        x, y = p(*head)
        r = 4.3 * k
        d.ellipse([x - r / ASPECT, y - r, x + r / ASPECT, y + r], fill=suit)
        d.rectangle([p(head[0] + 0.4, head[1] + 1.0)[0], p(head[0] + 0.4, head[1] + 1.0)[1],
                     p(head[0] + 4.2, head[1] - 0.6)[0], p(head[0] + 4.2, head[1] - 0.6)[1]], fill=skin)
        d.rectangle([p(head[0] + 2.0, head[1] + 0.6)[0], p(head[0] + 2.0, head[1] + 0.6)[1],
                     p(head[0] + 3.0, head[1] - 0.2)[0], p(head[0] + 3.0, head[1] - 0.2)[1]], fill=(0, 0, 0))
        small = img.resize((w, h), Image.BOX)
        alpha = small.getchannel("A").point(lambda a: 255 if a > 110 else 0)
        palette = Image.new("P", (1, 1))
        flat = [c for colour in (suit, lit, red, skin, (0, 0, 0)) for c in colour]
        palette.putpalette(flat + flat[:3] * (256 - 5))
        sprite = gg_colours(small.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE).convert("RGB"))
        sprite.putalpha(alpha)
        return sprite, (round(w / 2 + (hand[0]) / ASPECT), round(h - 1 - hand[1]))


def kunai():
    """A throwing knife, flying right: its blade, its ring and its red tassel."""
    img = Image.new("RGBA", (9, 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.line([(4, 1), (8, 1)], fill=(221, 221, 238))
    d.point((8, 1), fill=(255, 255, 255))
    d.line([(2, 1), (3, 1)], fill=(68, 68, 85))
    d.point((1, 0), fill=(221, 34, 34))
    d.point((0, 2), fill=(221, 34, 34))
    return img


def spark(t):
    """A knife striking home, t frames in (0 to 5): a star of light opening and fading."""
    img = Image.new("RGBA", (13, 11), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = 1 + t
    colour = (255, 255, 255) if t < 2 else (255, 238, 102) if t < 4 else (255, 136, 34)
    d.line([(6 - r, 5), (6 + r, 5)], fill=colour)
    d.line([(6, 5 - r), (6, 5 + r)], fill=colour)
    if t >= 1:
        q = max(1, r - 2)
        d.line([(6 - q, 5 - q), (6 + q, 5 + q)], fill=colour)
        d.line([(6 - q, 5 + q), (6 + q, 5 - q)], fill=colour)
    return img


def lens_still(out):
    Lens().frame().save(out, optimize=True)


if __name__ == "__main__":
    made_up, folder = (os.path.abspath(a) for a in sys.argv[1:3])
    os.makedirs(folder, exist_ok=True)
    stem, system = L.MADE_UP
    print_atlas(Game(stem, made_up, system), os.path.join(folder, "game_gear_print.png"))
    lens_still(os.path.join(folder, "game_gear_lens.png"))
    print("Game Gear: print and lens")
