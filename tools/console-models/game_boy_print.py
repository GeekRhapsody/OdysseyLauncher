"""The Game Boy's and Game Boy Color's printing and lenses, for the console theme's cards (game_boy.py), from
game_boy_layout.py's measurements.

Writes into a folder, for each of `gb` and `gbc`:
- <kind>_print.png: the case's printing, each region seen square on (game_boy_layout's print_regions): the face (its
  legends and what is moulded in it; not the lens, which is the screen), the back, the ends, the top and the bottom; the
  D-pad's top (and the Color's B and A with their letters); and the plain colours' swatches.
  What is really deep (the wells, the grooves, the ribs) is game_boy_shell.py's.
- <kind>_cart.png: the cartridge's two sides: its label (a made-up game from tools/made-up-games's library: its key
  art and its logo) and its other side.
- <kind>_screen.png: the lens switched off, at its video's size: the texture of the card's `video` material, and the
  first and last frame of its video.

The lettering is the real one: the Game Boy's (and POWER) from game_boy_lettering.svg, traced from Evan-Amos's public
domain photographs; GAME BOY COLOR and Nintendo in its racetrack from Commons' public domain drawings
(game_boy_color_logo.svg, nintendo_logo.svg). The small moulded words are strokes drawn over the same photographs (STROKES).

The lens's drawing and the composing of a frame of its video (the LCD's picture at two video pixels a dot, the light,
the window's shade, the lens's sheen) are shared with game_boy_video.py, which draws the cards' videos with them. Run it with the system
Python (Pillow):

    python tools/console-models/game_boy_print.py artifacts/made-up-games artifacts/gameboys

FONTS, SCALE, Face and rgb are psp_print.py's and wonderswan_print.py's too, so they stay as they are.
"""

import io
import math
import os
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_boy_layout as L  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

SCALE = 16  # pixels per millimetre while drawing; each region is resampled to its size in the atlas
FONTS = "C:/Windows/Fonts/"


def rgb(hex_colour, scale=1.0):
    """A #RRGGBB colour as an (r, g, b, 255) tuple, each channel times scale (darker below 1)."""
    return tuple(max(0, min(255, round(int(hex_colour[i:i + 2], 16) * scale))) for i in (1, 3, 5)) + (255,)


def rounded_polygon(corners, radii, segments=12):
    """A convex polygon's outline (anticlockwise corners, in mm) with each corner rounded by its radius (as
    game_gear_print.py drew it, for Face.rounded)."""
    points = []
    n = len(corners)
    for i in range(n):
        cx, cv = corners[i]
        ax, av = corners[i - 1]
        bx, bv = corners[(i + 1) % n]
        ux, uv = ax - cx, av - cv
        wx, wv = bx - cx, bv - cv
        lu, lw = math.hypot(ux, uv), math.hypot(wx, wv)
        ux, uv, wx, wv = ux / lu, uv / lu, wx / lw, wv / lw
        half = math.acos(max(-1.0, min(1.0, ux * wx + uv * wv))) / 2
        r = radii[i]
        t = r / math.tan(half)
        bx_, bv_ = ux + wx, uv + wv
        lb = math.hypot(bx_, bv_)
        ox, ov = cx + bx_ / lb * r / math.sin(half), cv + bv_ / lb * r / math.sin(half)
        p1 = (cx + ux * t - ox, cv + uv * t - ov)
        p2 = (cx + wx * t - ox, cv + wv * t - ov)
        a1, a2 = math.atan2(p1[1], p1[0]), math.atan2(p2[1], p2[0])
        while a2 < a1:
            a2 += 2 * math.pi
        for k in range(segments + 1):
            a = a1 + (a2 - a1) * k / segments
            points.append((ox + r * math.cos(a), ov + r * math.sin(a)))
    return points


class Face:
    """One region's canvas: x to the right and z up, in millimetres, over the region's box."""

    def __init__(self, mm, fill):
        self.x0, self.x1, self.z0, self.z1 = mm
        self.img = Image.new("RGBA", (round((self.x1 - self.x0) * SCALE), round((self.z1 - self.z0) * SCALE)), fill)
        self.draw = ImageDraw.Draw(self.img)

    def p(self, x, z):
        return ((x - self.x0) * SCALE, (self.z1 - z) * SCALE)

    def polygon(self, points, fill):
        self.draw.polygon([self.p(x, z) for x, z in points], fill=fill)

    def rounded(self, x0, x1, z0, z1, radii, fill):
        radii = radii if isinstance(radii, list) else [radii] * 4
        self.polygon(rounded_polygon([(x1, z0), (x1, z1), (x0, z1), (x0, z0)], radii, 16), fill)

    def circle(self, x, z, r, fill):
        cx, cy = self.p(x, z)
        self.draw.ellipse([cx - r * SCALE, cy - r * SCALE, cx + r * SCALE, cy + r * SCALE], fill=fill)

    def ring(self, x, z, r, width, fill):
        cx, cy = self.p(x, z)
        self.draw.ellipse([cx - r * SCALE, cy - r * SCALE, cx + r * SCALE, cy + r * SCALE], outline=fill,
                          width=max(1, round(width * SCALE)))

    def pill(self, x, z, length, width, degrees, fill):
        """A stadium length long and width wide, centred at (x, z), turned anticlockwise by degrees."""
        r = width / 2
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        points = []
        for end, a0 in ((length / 2 - r, -90), (-(length / 2 - r), 90)):
            for k in range(13):
                a = math.radians(a0 + 180 * k / 12)
                u, v = end + r * math.cos(a), r * math.sin(a)
                points.append((x + u * c - v * s, z + u * s + v * c))
        self.polygon(points, fill)

    def line(self, x0, z0, x1, z1, width, fill):
        self.pill((x0 + x1) / 2, (z0 + z1) / 2, math.hypot(x1 - x0, z1 - z0) + width, width,
                  math.degrees(math.atan2(z1 - z0, x1 - x0)), fill)

    def text(self, s, font, cap_mm, x, z, fill, anchor="left", shear=0.0, degrees=0.0, stretch=1.0):
        """Text whose capitals are cap_mm high, its left edge (or centre, or right edge) at x and its middle at z.
        Returns its width in millimetres."""
        probe = ImageFont.truetype(FONTS + font, 200)
        left, top, right, bottom = probe.getbbox("H")
        size = max(1, int(200 * cap_mm * SCALE / (bottom - top)))
        face = ImageFont.truetype(FONTS + font, size)
        left, top, right, bottom = face.getbbox(s)
        pad = size
        layer = Image.new("RGBA", (right - left + 2 * pad, bottom - top + 2 * pad), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((pad - left, pad - top), s, font=face, fill=fill)
        if stretch != 1.0:
            layer = layer.resize((int(layer.width * stretch), layer.height), Image.LANCZOS)
        if shear:
            layer = layer.transform(layer.size, Image.AFFINE, (1, shear, -shear * layer.height / 2, 0, 1, 0),
                                    resample=Image.BICUBIC)
        if degrees:
            layer = layer.rotate(degrees, resample=Image.BICUBIC, expand=True)
        layer = layer.crop(layer.getbbox())
        cx, cy = self.p(x, z)
        offset = {"left": 0, "centre": layer.width / 2, "right": layer.width}[anchor]
        self.img.alpha_composite(layer, (int(cx - offset), int(cy - layer.height / 2)))
        return layer.width / SCALE

    def paste(self, image, x0, x1, z0, z1, resample=Image.LANCZOS):
        """An image stretched over the box (x0..x1, z0..z1)."""
        a, b = self.p(x0, z1)
        c, d = self.p(x1, z0)
        layer = image.convert("RGBA").resize((round(c - a), round(d - b)), resample)
        self.img.alpha_composite(layer, (round(a), round(b)))

    def glow(self, x, z, r, colour):
        """A lit light: a bright dot with a soft halo."""
        base = rgb(colour)
        for k in range(10, 0, -1):
            rr = r * (1 + 0.06 * k)  # the halo stays inside the light's 5 mm face
            alpha = int(255 * (1 - k / 11) ** 2 * 0.6)
            self.circle(x, z, rr, base[:3] + (alpha,))
        self.circle(x, z, r, base)
        self.circle(x - r * 0.3, z + r * 0.3, r * 0.35, (255, 255, 255, 200))


# ---- Drawing helpers -------------------------------------------------------------------------------------------------

def mixed(a, b, t):
    """Two #RRGGBB colours mixed, t of the way from a to b, as an RGBA tuple."""
    ca, cb = rgb(a), rgb(b)
    return tuple(round(ca[i] + (cb[i] - ca[i]) * t) for i in range(3)) + (255,)


def text_width(s, font, cap_mm, stretch=1.0, shear=0.0):
    probe = Face((0.0, 1.0, 0.0, 1.0), (0, 0, 0, 0))
    return probe.text(s, font, cap_mm, 0.0, 0.5, (0, 0, 0, 255), stretch=stretch, shear=shear)


def fitted(face, s, font, cap_mm, x0, x1, z, fill, shear=0.0):
    """Text stretched across x0..x1, its middle at z."""
    stretch = (x1 - x0) / text_width(s, font, cap_mm, shear=shear)
    face.text(s, font, cap_mm, (x0 + x1) / 2, z, fill, anchor="centre", shear=shear, stretch=stretch)


def embossed(face, draw, colour, depth=0.12, light=1.1, dark=0.8, body=0.96):
    """A moulded shape: draw(dx, dz, fill) three times, its lit edge, its shadowed edge, then the shape."""
    draw(-depth, depth, rgb(colour, light))
    draw(depth, -depth, rgb(colour, dark))
    draw(0.0, 0.0, rgb(colour, body))


def stadium_points(x, z, length, width, degrees=0.0, n=12):
    r = width / 2
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    pts = []
    for end, a0 in ((length / 2 - r, -90), (-(length / 2 - r), 90)):
        for k in range(n + 1):
            a = math.radians(a0 + 180 * k / n)
            u, v = end + r * math.cos(a), r * math.sin(a)
            pts.append((x + u * c - v * s, z + u * s + v * c))
    return pts


def outline(face, points, width, fill):
    for a, b in zip(points, points[1:] + points[:1]):
        face.line(a[0], a[1], b[0], b[1], width, fill)


def triangle(face, x, z, size, degrees, fill):
    """A small arrowhead pointing degrees anticlockwise from the right."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    pts = [(size * 0.6, 0.0), (-size * 0.4, size * 0.5), (-size * 0.4, -size * 0.5)]
    face.polygon([(x + px * c - pz * s, z + px * s + pz * c) for px, pz in pts], fill)


def ribs(face, x0, x1, z0, z1, step, colour, light=1.08, dark=0.84, width=0.45):
    """Horizontal ribs: each a lit line over a shadowed one."""
    z = z1 - step / 2
    while z > z0:
        face.line(x0, z + width * 0.5, x1, z + width * 0.5, width, rgb(colour, light))
        face.line(x0, z - width * 0.5, x1, z - width * 0.5, width, rgb(colour, dark))
        z -= step


def region_image(face, size):
    return face.img.resize(size, Image.LANCZOS)


def paste_padded(atlas, image, box):
    """A region pasted with its edge pixels repeated 4 pixels round it, so filtering at its edge sees its own colours."""
    x, y, w, h = box
    region = image.resize((w, h), Image.LANCZOS) if image.size != (w, h) else image
    atlas.paste(region.resize((w + 8, h + 8), Image.NEAREST), (x - 4, y - 4))
    atlas.paste(region, (x, y))


def words(face, name, fill, dx=0.0, dz=0.0, bold=0):
    """Some of the consoles' own lettering (game_boy_layout.lettering), in its place on the face; bold: how many pixels
    of the drawing thicker, for one too thin for its texture."""
    mask = Image.new("L", face.img.size, 0)
    for part in L.lettering(name):
        drawn = Image.new("L", face.img.size, 0)
        ImageDraw.Draw(drawn).polygon([face.p(x + dx, z + dz) for x, z in part], fill=255)
        mask = ImageChops.difference(mask, drawn)                          # a letter's holes are outlines inside its own
    if bold:
        mask = mask.filter(ImageFilter.MaxFilter(2 * bold + 1))
    face.img.paste(Image.new("RGBA", face.img.size, fill), (0, 0), mask)


def bend(cx, cz, rx, rz, a0, a1, n=10):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + rz * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
            for k in range(n + 1)]


# The moulded words' letters, drawn over the photographs: thin geometric capitals 1 high, each its width and its strokes.
STROKES = {
    "O": (1.0, [bend(0.5, 0.5, 0.5, 0.5, 0, 360, 24)]), "F": (0.48, [[(0.48, 1), (0, 1), (0, 0)], [(0, 0.52), (0.44, 0.52)]]),
    "N": (0.72, [[(0, 0), (0, 1), (0.72, 0), (0.72, 1)]]), "H": (0.66, [[(0, 0), (0, 1)], [(0.66, 0), (0.66, 1)], [(0, 0.52), (0.66, 0.52)]]),
    "P": (0.52, [[(0, 0), (0, 1), (0.25, 1)] + bend(0.25, 0.73, 0.27, 0.27, 90, -90) + [(0, 0.46)]]),
    "R": (0.56, [[(0, 0), (0, 1), (0.25, 1)] + bend(0.25, 0.73, 0.27, 0.27, 90, -90) + [(0, 0.46)], [(0.25, 0.46), (0.56, 0)]]),
    "E": (0.5, [[(0.5, 1), (0, 1), (0, 0), (0.5, 0)], [(0, 0.52), (0.46, 0.52)]]), "L": (0.44, [[(0, 1), (0, 0), (0.44, 0)]]),
    "S": (0.52, [bend(0.26, 0.75, 0.24, 0.25, 30, 270) + bend(0.26, 0.25, 0.26, 0.25, 90, -150)]), "T": (0.56, [[(0, 1), (0.56, 1)], [(0.28, 1), (0.28, 0)]]),
    "C": (0.85, [bend(0.5, 0.5, 0.5, 0.5, 45, 315, 18)]), "A": (0.78, [[(0, 0), (0.39, 1), (0.78, 0)], [(0.14, 0.34), (0.64, 0.34)]]),
    "M": (0.9, [[(0, 0), (0.12, 1), (0.45, 0.2), (0.78, 1), (0.9, 0)]]), "V": (0.74, [[(0, 1), (0.37, 0), (0.74, 1)]]),
    "X": (0.66, [[(0, 0), (0.66, 1)], [(0, 1), (0.66, 0)]]), "W": (1.05, [[(0, 1), (0.27, 0), (0.52, 0.9), (0.78, 0), (1.05, 1)]]),
    ".": (0.12, [[(0.06, 0.02), (0.06, 0.04)]]), "\u2022": (0.3, [[(0.14, 0.5), (0.16, 0.5)]]), " ": (0.4, []),
}


def moulded(face, word, x, z, wide, cap, colour, degrees=0.0, weight=0.16):
    """A word moulded in the plastic, its middle at (x, z), wide across: its letters' lit edge, then their shadowed one."""
    ink = sum(STROKES[ch][0] for ch in word) * cap
    gap = (wide - ink) / max(1, len(word) - 1)
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    for (dx, dz), fill in (((0.09, -0.09), rgb(colour, 0.8)), ((-0.07, 0.07), rgb(colour, 1.13)), ((0.0, 0.0), rgb(colour, 1.02))):
        u = -wide / 2
        for ch in word:
            width, lines = STROKES[ch]
            for line in lines:
                at = [(u + a * cap, (b - 0.5) * cap) for a, b in line]
                pts = [(x + a * c - b * s + dx, z + a * s + b * c + dz) for a, b in at]
                for p, q in zip(pts, pts[1:]):
                    face.line(*p, *q, weight, fill)
            u += width * cap + gap


def sunk(face, x, z, length, width, colour):
    """A racetrack let a little into the plastic: its top edge in shade, its foot catching the light."""
    for (dx, dz), k in (((-0.1, 0.12), 0.84), ((0.1, -0.12), 1.12)):
        face.polygon(stadium_points(x + dx, z + dz, length, width), rgb(colour, k))
    face.polygon(stadium_points(x, z, length, width), rgb(colour, 0.985))


# ---- The Game Boy (DMG-01) -------------------------------------------------------------------------------------------

def face_gb(m):
    c = m["colours"]
    case, navy = c["case"], rgb(c["navy"])
    w, h, g = m["width"], m["height"], m["groove"]
    face = Face((-w / 2, w / 2, 0.0, h), rgb(case))

    # The groove under the top strip and the strip's cuts; OFF and ON in their racetrack, and the notches up to the switch.
    face.line(-w / 2, g["z"], w / 2, g["z"], 0.6, rgb(case, 0.84))
    for x in (-g["cuts"], g["cuts"]):
        face.line(x, g["z"], x, h, 0.6, rgb(case, 0.84))
    x, z, length, width = m["racetracks"]["power"]
    for k in range(3):
        for dx, tone in ((0.0, 0.8), (0.55, 1.1)):
            face.line(x - 5.6 + 2.3 * k + dx, z + 1.7, x - 4.8 + 2.3 * k + dx, h, 0.5, rgb(case, tone))
    sunk(face, x, z, length, width, case)
    moulded(face, "OFF\u2022ON", x, z, 10.2, 1.75, case)
    for dx, deg in ((-6.6, 180), (6.6, 0)):
        embossed(face, lambda ex, ez, fill, dx=dx, deg=deg: triangle(face, x + dx + ex, z + ez, 1.7, deg, fill), case, depth=0.1, body=1.02)

    # Nintendo GAME BOY(TM), and the names of the buttons, in navy.
    for name in ("nintendo", "gameboy", "tm", "a", "b", "select", "start"):
        words(face, name, navy)

    # The moulded arrows round the D-pad.
    x, z = m["dpad"]["at"]
    for deg, (ax, az) in ((90, (0, 12.9)), (270, (0, -12.9)), (180, (-12.9, 0)), (0, (12.9, 0))):
        embossed(face, lambda dx, dz, fill, deg=deg, ax=ax, az=az: triangle(face, x + ax + dx, z + az + dz, 1.5, deg, fill), case, depth=0.1,
                 body=1.02)

    # PHONES in its racetrack, and the notches down to the socket.
    x, z, length, width = m["racetracks"]["phones"]
    for k in range(3):
        for dx, tone in ((0.0, 0.8), (0.55, 1.1)):
            face.line(x + 0.6 + 2.0 * k + dx, z - 1.8, x + 1.4 + 2.0 * k + dx, 0.0, 0.5, rgb(case, tone))
    sunk(face, x, z, length, width, case)
    moulded(face, "PHONES", x + 1.7, z, 9.0, 1.55, case)
    for p, q in zip(bend(x - 5.0, z, 0.8, 0.8, -30, 210), bend(x - 5.0, z, 0.8, 0.8, -30, 210)[1:]):
        face.line(*p, *q, 0.22, rgb(case, 0.86))
    return face


def back_gb(m):
    """The back, seen from behind: drawn at bx = -x."""
    c = m["colours"]
    case = c["case"]
    w, h = m["width"], m["height"]
    face = Face((-w / 2, w / 2, 0.0, h), rgb(case))

    # The cartridge's bay: two rails on its floor, the lock's window by the switch.
    (x0, x1), z0 = m["bay"]["x"], m["bay"]["z0"]
    face.rounded(x0, x1, z0, h + 1.0, 0.6, rgb(case, 0.9))
    for x in (-15.0, 13.0):
        face.line(x, z0 + 1.0, x, h - 1.0, 0.4, rgb(case, 0.82))
    face.rounded(20.0, 29.6, 143.6, 145.4, 0.2, rgb(c["port"]))

    # The serial number's sticker and the moulded particulars on the label panel (its small print is bars); the screws.
    face.rounded(-13.6, 12.4, 104.0, 109.2, 0.2, rgb(c["sticker"]))
    face.text("G05014781", "consola.ttf", 2.7, -0.6, 106.6, rgb("#2B2A80"), anchor="centre", stretch=1.1)
    face.rounded(-22.6, 21.6, 80.8, 100.4, 0.3, rgb(case, 0.94))
    for k, (a, b) in enumerate(((-21.6, 6.0), (-21.6, 0.0), (-21.6, 6.0), (-21.6, 11.0), (-21.6, 11.0), (-21.6, 20.6), (-21.6, 20.6))):
        z = 98.4 - k * 2.65
        face.line(a, z - 0.3, b, z - 0.3, 0.8, rgb(case, 0.82))
        face.line(a, z, b, z, 0.8, rgb(case, 1.03))
    for x in (-39.0, 39.0):
        for z in (132.6, 81.4):
            face.circle(x, z, 2.3, rgb(case, 0.5))
            face.circle(x + 0.3, z - 0.3, 1.5, rgb("#6E6B67"))

    # The battery cover's seam across the ribs, and its latch.
    cx0, cx1, cz0, cz1 = m["cover"]["rect"]
    outline(face, [(cx0, cz0), (cx1, cz0), (cx1, cz1), (cx0, cz1)], 0.55, rgb(case, 0.42))
    face.rounded(-5.6, 5.6, cz1 - 0.4, cz1 + 2.6, 0.3, rgb(c["port"]))
    face.rounded(-2.6, 2.6, cz1 + 1.0, cz1 + 3.4, 0.3, rgb(case, 1.0))
    return face


def side_gb(m, side):
    """An end, seen from that side: drawn at (y, z) on the right (the face at the left), (d - y, z) on the left."""
    c = m["colours"]
    case = c["case"]
    h, d, g = m["height"], m["depth"], m["groove"]
    face = Face((0.0, d, 0.0, h), rgb(case))
    seam = m["seam"]

    def box(y0, y1, z0, z1, r, fill):
        a, b = (y0, y1) if side > 0 else (d - y1, d - y0)
        face.rounded(a, b, z0, z1, r, fill)

    def word(s, y, z, wide, cap):
        moulded(face, s, y if side > 0 else d - y, z, wide, cap, case, degrees=90.0 * side)
    box(0.0, seam, g["z"] - 0.25, g["z"] + 0.25, 0.1, rgb(case, 0.74))
    box(seam - 0.25, seam + 0.25, 0.0, h, 0.1, rgb(case, 0.6))
    wheel = next(wh for wh in m["wheels"] if wh["side"] == side)
    y0, y1 = wheel["y"]
    if side > 0:
        box(seam, 22.4, 91.0, 106.4, 0.8, rgb(case, 0.93))
        box(y0 - 0.4, y1 + 0.3, wheel["z"] - 5.8, wheel["z"] + 5.8, 0.3, rgb(c["port"]))
        word("VOL", seam - 2.4, wheel["z"] - 1.6, 4.4, 1.5)
        box(seam - 0.6, seam + 6.4, 112.8, 125.8, 0.8, rgb(case, 0.55))
        box(seam, seam + 5.8, 113.4, 125.2, 0.8, rgb(c["port"]))
        box(seam + 1.9, seam + 3.4, 115.4, 123.2, 0.2, rgb("#8C8A86"))
        word("EXT.CONNECTOR", seam - 2.4, 119.0, 17.5, 1.5)
    else:
        box(4.2, seam, 93.4, 111.8, 1.2, rgb(case, 0.9))
        box(y0 - 0.5, y1 + 0.5, wheel["z"] - 5.8, wheel["z"] + 5.8, 0.3, rgb(c["port"]))
        word("CONTRAST", 6.2, wheel["z"], 12.0, 1.5)
        face.circle(d - (seam + 4.2), 122.6, 2.7, rgb(case, 0.7))
        face.circle(d - (seam + 4.2), 122.6, 2.0, rgb(c["port"]))
        box(seam + 0.8, seam + 4.8, 91.0, 114.6, 0.6, rgb(case, 0.95))
    return face


def top_gb(m):
    """The top, seen from above: x across, y up the image (the face at the bottom)."""
    c = m["colours"]
    case = c["case"]
    w, d, s = m["width"], m["depth"], m["switch"]
    face = Face((-w / 2, w / 2, 0.0, d), rgb(case))
    face.line(-w / 2, d - (d - m["seam"]), w / 2, m["seam"], 0.5, rgb(case, 0.62))
    for x in (-m["groove"]["cuts"], m["groove"]["cuts"]):
        face.line(x, 0.0, x, m["seam"], 0.5, rgb(case, 0.74))
    for k in range(3):
        for dx, tone in ((0.0, 0.8), (0.55, 1.1)):
            face.line(-30.5 + 2.3 * k + dx, 0.0, -30.0 + 2.3 * k + dx, m["seam"], 0.5, rgb(case, tone))
    face.rounded(s["x"] - s["size"][0] / 2 - 0.5, s["x"] + s["travel"] + s["size"][0] / 2 + 0.5, s["y"][0] - 0.4, s["y"][1] + 0.4, 1.0,
                 rgb(c["port"]))
    return face


def bottom_gb(m):
    """The bottom, seen from below: x across, the face at the top of the image."""
    c = m["colours"]
    case = c["case"]
    w, d = m["width"], m["depth"]
    face = Face((-w / 2, w / 2, 0.0, d), rgb(case))
    face.line(-w / 2, d - m["seam"], w / 2, d - m["seam"], 0.5, rgb(case, 0.62))
    face.circle(-1.2, d - 9.6, 3.0, rgb(case, 0.8))
    face.circle(-1.2, d - 9.6, 2.3, rgb(c["port"]))
    return face


def dpad_top(m, colour, gb):
    """The D-pad's top, seen from the front: its middle's dimple, and on each arm the DMG's grips or the Color's arrow."""
    d = m["dpad"]
    a = d["arm"] / 2
    face = Face((-a, a, -a, a), rgb(colour))
    for deg in (0, 90, 180, 270):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        if gb:
            for k in range(4):
                r, half = a * 0.46 + k * 1.35, d["width"] * 0.3
                for off, tone in ((0.0, 0.62), (0.28, 1.5)):
                    face.line((r + off) * c - half * s, (r + off) * s + half * c, (r + off) * c + half * s, (r + off) * s - half * c, 0.26, rgb(colour, tone))
        else:
            for off, tone in ((0.16, 1.9), (0.0, 0.7)):
                triangle(face, a * 0.7 * c + off, a * 0.7 * s - off, 3.0, deg, rgb(colour, tone))
            triangle(face, a * 0.7 * c, a * 0.7 * s, 2.3, deg, rgb(colour, 0.95))
    r = d["dimple"]
    for k in range(12):                                    # hollowed: dark towards the light, lighter away from it
        q = k / 11
        face.circle(0.16 * q * r, -0.2 * q * r, r * (1 - 0.8 * q), rgb(colour, 0.42 + 1.25 * q))
    return face


# ---- The Game Boy Color ----------------------------------------------------------------------------------------------

def nintendo_mark(face, x, z, tall, colour):
    """Nintendo in its racetrack, moulded in the plastic."""
    from n64_print import coverage                          # here, as others' scripts import this one's kit
    ink = coverage("nintendo_logo.svg", "G", 900)
    ink = ink.resize((round(ink.width * tall * SCALE / ink.height), round(tall * SCALE)), Image.LANCZOS)
    left, top = face.p(x - ink.width / SCALE / 2, z + tall / 2)
    for (dx, dz), k in (((0.11, -0.11), 0.78), ((-0.08, 0.08), 1.14), ((0.0, 0.0), 1.02)):
        face.img.paste(Image.new("RGBA", ink.size, rgb(colour, k)), (round(left + dx * SCALE), round(top - dz * SCALE)), ink)


def face_gbc(m):
    c = m["colours"]
    case = c["case"]
    w, h = m["width"], m["height"]
    face = Face((-w / 2, w / 2, 0.0, h), rgb(case))
    # The face's flat middle, its edge a line where the plastic starts to fall away.
    f = m["face"]
    (side, middle), across, r = f["foot"], f["across"], f["r"]
    foot = [(across * (1 - k / 8), middle + (side - middle) * (1 - k / 8) ** 2) for k in range(17)]
    flat = [(across, h), (-across, h)] + bend(-across + r, side + r, r, r, 180, 262) + foot[::-1][2:-2] + bend(across - r, side + r, r, r, 278, 360)
    face.img.paste(rgb(case, 0.965), (0, 0) + face.img.size)
    face.polygon(flat, rgb(case, 1.02))
    moulded(face, "COMM.", -14.8, 130.4, 8.9, 1.7, case)
    embossed(face, lambda dx, dz, fill: triangle(face, -22.3 + dx, 130.3 + dz, 2.0, 90, fill), case, depth=0.1, body=1.02)
    nintendo_mark(face, -0.4, 59.3, 4.7, case)
    for name, x, wide in (("SELECT", -6.5, 9.9), ("START", 5.5, 8.6)):
        moulded(face, name, x, 17.6, wide, 2.1, case, weight=0.2)

    # The speaker: open holes and closed dimples in turn, on a lattice leaning a little.
    s = m["speaker"]
    sx, sz = s["at"]
    lean = math.radians(10.0)
    for row in range(-5, 6):
        for col in range(-5, 6):
            hx = sx + (col * math.cos(lean) - row * math.sin(lean)) * s["pitch"]
            hz = sz + (col * math.sin(lean) + row * math.cos(lean)) * s["pitch"]
            if math.hypot(hx - sx, hz - sz) > s["r"]:
                continue
            if (row + col) % 2 == 0:
                face.circle(hx + 0.08, hz - 0.08, s["hole"] + 0.14, rgb(case, 1.1))
                face.circle(hx, hz, s["hole"], rgb(c["slot"]))
            else:
                face.circle(hx + 0.12, hz - 0.12, s["hole"], rgb(case, 0.8))
                face.circle(hx - 0.06, hz + 0.06, s["hole"], rgb(case, 1.08))
    return face


def back_gbc(m):
    c = m["colours"]
    case = c["case"]
    w, h = m["width"], m["height"]
    face = Face((-w / 2, w / 2, 0.0, h), rgb(case))
    (x0, x1), z0 = m["bay"]["x"], m["bay"]["z0"]
    face.rounded(x0, x1, z0, h + 1.0, 0.6, rgb(case, 0.86))
    for x in (-34.4, 34.4):
        for z in (118.6, 78.0):
            face.circle(x, z, 2.2, rgb(case, 0.5))
            face.circle(x, z, 1.4, rgb("#8E7A4C"))
    face.rounded(-13.0, 13.0, 99.0, 105.0, 0.4, rgb(case, 0.93))               # the label's place

    # The battery cover's seam on the bulge, GAME BOY moulded on a plate on it, its latch at the foot.
    bx0, bx1, bz0, bz1 = m["bulge"]["rect"]
    face.rounded(bx0 + 2.6, bx1 - 2.6, bz0 + 7.0, bz1 - 3.0, 4.0, rgb(case, 0.62))
    face.rounded(bx0 + 3.1, bx1 - 3.1, bz0 + 7.5, bz1 - 3.5, 3.6, rgb(case, 1.0))
    embossed(face, lambda dx, dz, fill: face.rounded(-18.0 + dx, 18.0 + dx, 34.0 + dz, 45.0 + dz, 0.5, fill), case)
    logo = color_logo(round(3.4 * SCALE), "GAME BOY")
    left, top = face.p(-logo.width / SCALE / 2, 39.5 + 1.7)
    for (dx, dz), k in (((0.12, -0.12), 0.78), ((-0.08, 0.08), 1.14), ((0.0, 0.0), 1.0)):
        face.img.paste(Image.new("RGBA", logo.size, rgb(case, k)), (round(left + dx * SCALE), round(top - dz * SCALE)), logo.getchannel("A"))
    face.rounded(-6.6, 6.6, bz0 + 3.4, bz0 + 9.4, 1.0, rgb(case, 0.66))
    face.rounded(-6.0, 6.0, bz0 + 4.0, bz0 + 8.8, 0.8, rgb(case, 0.97))
    return face


def side_gbc(m, side):
    c = m["colours"]
    case = c["case"]
    h, d, seam = m["height"], m["depth"], m["seam"]
    face = Face((0.0, d, 0.0, h), rgb(case))

    def box(y0, y1, z0, z1, r, fill):
        a, b = (y0, y1) if side > 0 else (d - y1, d - y0)
        face.rounded(a, b, z0, z1, r, fill)
    box(seam - 0.22, seam + 0.22, 0.0, h, 0.1, rgb(case, 0.62))
    if side > 0:
        z0, z1 = m["switch"]["slot"]
        box(6.6, 13.2, z0 - 1.0, z1 + 1.0, 0.6, rgb(case, 0.86))
        box(m["switch"]["y"][0] - 0.3, m["switch"]["y"][1] + 0.3, z0, z1, 0.4, rgb(c["port"]))
        moulded(face, "OFF", 5.2, z0 + 2.4, 3.6, 1.3, case, degrees=90.0)
        moulded(face, "ON", 5.2, z1 - 2.4, 2.8, 1.3, case, degrees=90.0)
    else:
        wheel = m["wheels"][0]
        box(6.6, 13.2, wheel["z"] - 5.6, wheel["z"] + 5.6, 0.6, rgb(case, 0.86))
        box(wheel["y"][0] - 0.4, wheel["y"][1] + 0.4, wheel["z"] - 4.6, wheel["z"] + 4.6, 0.3, rgb(c["port"]))
        moulded(face, "VOL", d - 5.2, wheel["z"], 4.0, 1.3, case, degrees=-90.0)
    return face


def top_gbc(m):
    c = m["colours"]
    case = c["case"]
    w, d = m["width"], m["depth"]
    face = Face((-w / 2, w / 2, 0.0, d), rgb(case))
    face.line(-w / 2, m["seam"], w / 2, m["seam"], 0.45, rgb(case, 0.62))
    (x0, x1), (y0, y1) = m["window_ir"]["x"], m["window_ir"]["y"]
    face.rounded(x0, x1, y0, y1, 0.8, rgb("#1C0C0E"))      # the infrared port's window
    face.rounded(x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, 0.5, rgb("#34141A"))
    return face


def bottom_gbc(m):
    c = m["colours"]
    case = c["case"]
    w, d = m["width"], m["depth"]
    face = Face((-w / 2, w / 2, 0.0, d), rgb(case))
    face.line(-w / 2, d - m["seam"], w / 2, d - m["seam"], 0.45, rgb(case, 0.62))
    face.circle(-6.0, d - m["seam"], 2.4, rgb(case, 0.72))
    face.circle(-6.0, d - m["seam"], 1.7, rgb(c["port"]))
    face.rounded(6.0, 13.0, d - m["seam"] - 2.6, d - m["seam"] + 2.6, 0.8, rgb(c["port"]))
    return face


# B's and A's letters, pressed in: tall and narrow, drawn over Evan-Amos's photograph, 1 high.
PRESSED = {"a": [[(-0.26, -0.5), (-0.06, 0.5), (0.08, 0.5), (0.28, -0.5)], [(-0.19, -0.2), (0.21, -0.2)]],
           "b": [[(-0.24, 0.5), (0.02, 0.5)] + bend(0.02, 0.28, 0.2, 0.22, 90, -90) + [(-0.24, 0.06)],
                 [(0.02, 0.06)] + bend(0.04, -0.22, 0.22, 0.28, 90, -90) + [(-0.24, -0.5), (-0.24, 0.5)]]}


def letter_top(m, letter, colour):
    """A button's top with its letter pressed into it, seen from the front."""
    r = m["buttons"]["r"]
    face = Face((-r, r, -r, r), rgb(colour))
    tall = 5.0
    for (dx, dz), width, tone in (((0.14, -0.14), 0.62, 2.1), ((-0.05, 0.05), 0.62, 0.35), ((0.0, 0.0), 0.44, 0.75)):
        for line in PRESSED[letter]:
            for p, q in zip(line, line[1:]):
                face.line(p[0] * tall + dx - 0.3, p[1] * tall + dz, q[0] * tall + dx - 0.3, q[1] * tall + dz, width, rgb(colour, tone))
    return face


# ---- The print atlases -----------------------------------------------------------------------------------------------

SWATCH_COLOURS = {
    "gb": dict(case="case", lens="lens", wall="wall", gap="gap", dark="dpad", ab="ab", rubber="rubber", slot="slot", wheel="wheel", port="port",
               deep="case", cart="cart", cart_edge="cart", metal="port"),
    "gbc": dict(case="case", lens="lens", wall="wall", gap="gap", dark="dark", ab="dark", rubber="dark", slot="slot", wheel="wheel", port="port",
                deep="case", cart="cart", cart_edge="cart", metal="port"),
}
DEEP = 0.17          # a well's walls and floor against the case's colour


def print_atlas(kind):
    m = L.MODELS[kind]
    c = m["colours"]
    atlas = Image.new("RGB", (L.PRINT_ATLAS, L.PRINT_ATLAS), rgb(c["case"])[:3])
    regions = m["print_regions"]
    gb = kind == "gb"
    faces = {
        "face": face_gb(m) if gb else face_gbc(m),
        "back": back_gb(m) if gb else back_gbc(m),
        "right": (side_gb if gb else side_gbc)(m, 1),
        "left": (side_gb if gb else side_gbc)(m, -1),
        "top": top_gb(m) if gb else top_gbc(m),
        "bottom": bottom_gb(m) if gb else bottom_gbc(m),
        "dpad": dpad_top(m, c["dpad"] if gb else c["dark"], gb),
    }
    if not gb:
        faces["btn_a"] = letter_top(m, "a", c["dark"])
        faces["btn_b"] = letter_top(m, "b", c["dark"])
    for name, face in faces.items():
        paste_padded(atlas, face.img.convert("RGB"), regions[name])
    draw = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        colour = rgb(c[SWATCH_COLOURS[kind][name]], DEEP if name == "deep" else 1.0)[:3]
        if name == "cart_edge":
            colour = rgb(c["cart"], 0.85)[:3]
        if name == "metal":
            colour = (176, 174, 168)
        draw.rectangle([x - L.SWATCH // 2, y - L.SWATCH // 2, x + L.SWATCH // 2 - 1, y + L.SWATCH // 2 - 1], fill=colour)
    return atlas


# ---- The cartridge ---------------------------------------------------------------------------------------------------

def made_up(made_up_dir, kind):
    from made_up_game import Game
    stem, system = L.MODELS[kind]["made_up"]
    return Game(stem, made_up_dir, system)


def label_art(game, size):
    """The label's picture: the game's key art cut to the label's shape, its logo across the calm top."""
    w, h = size
    art = ImageOps.fit(game.keyart.convert("RGB"), size, Image.LANCZOS, centering=(0.5, 0.55)).convert("RGBA")
    logo = game.logo
    k = min(w * 0.9 / logo.width, h * 0.3 / logo.height)
    logo = logo.resize((max(1, round(logo.width * k)), max(1, round(logo.height * k))), Image.LANCZOS)
    shadow = Image.new("RGBA", logo.size, (0, 0, 0, 0))
    shadow.putalpha(logo.getchannel("A").point(lambda a: a * 0.6))
    art.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(max(1, w // 120))), ((w - logo.width) // 2 + 2,
                                                                                      round(h * 0.05) + 3))
    art.alpha_composite(logo, ((w - logo.width) // 2, round(h * 0.05)))
    return art


def cart_label_side(m, game, kind):
    """The label side, seen looking at it (the console's back): its corner cut at the top right."""
    c = m["colours"]
    col = c["cart"]
    w, h, _ = m["cart"]["size"]
    face = Face((-w / 2, w / 2, 0.0, h), rgb(col))
    light = 1.35 if kind == "gb" else 2.4
    # The grip: ridges either side of the moulded racetrack, Nintendo GAME BOY in it.
    for k in range(5):
        z = 49.5 + k * 2.4
        for x0, x1 in ((-w / 2 + 0.8, -21.5), (21.5, w / 2 - 0.8 - (4.5 if z > h - 6.0 else 0.0))):
            face.line(x0, z, x1, z, 0.55, rgb(col, 0.72))
            face.line(x0, z + 0.55, x1, z + 0.55, 0.4, rgb(col, light * 0.85))
    embossed(face, lambda dx, dz, fill: face.rounded(-20.0 + dx, 20.0 + dx, 51.0 + dz, 61.0 + dz, 4.8, fill), col,
             light=light * 0.8, dark=0.7, body=1.0)
    face.text("Nintendo", "arialbi.ttf", 1.9, -9.0, 56.0, rgb(col, light * 0.78), anchor="centre")
    fitted(face, "GAME BOY", "GOTHICI.TTF", 2.4, -2.4, 15.8, 56.1, rgb(col, light * 0.78))
    face.text("TM", "arialbd.ttf", 0.7, 16.8, 55.2, rgb(col, light * 0.78))

    # The label in its recess: a white strip with the game's code, the picture, a thin frame.
    face.rounded(-21.8, 21.8, 6.2, 46.8, 1.2, rgb(col, 0.66))
    face.rounded(-21.2, 21.2, 6.8, 46.2, 0.9, (246, 244, 238, 255))
    face.text(m["code"], "arialbd.ttf", 1.15, -18.9, 26.5, (40, 40, 44, 255), anchor="centre", degrees=90)
    art = label_art(game, (int(37.0 * SCALE), int(37.6 * SCALE)))
    face.paste(art, -16.6, 20.4, 7.6, 45.2)
    outline(face, [(-16.6, 7.6), (20.4, 7.6), (20.4, 45.2), (-16.6, 45.2)], 0.15, (30, 30, 34, 255))
    embossed(face, lambda dx, dz, fill: triangle(face, 0.0 + dx, 3.2 + dz, 3.0, 270, fill), col, light=light,
             dark=0.7)
    return face


def cart_front_side(m, kind):
    """The side towards the console's face, seen looking at it: its corner cut at the top left."""
    c = m["colours"]
    col = c["cart"]
    w, h, _ = m["cart"]["size"]
    face = Face((-w / 2, w / 2, 0.0, h), rgb(col))
    light = 1.35 if kind == "gb" else 2.4
    for x in (-15.5, 15.5):
        face.rounded(x - 1.8, x + 1.8, 9.0, h - 4.0, 0.3, rgb(col, 0.82))
    embossed(face, lambda dx, dz, fill: face.rounded(-11.0 + dx, 11.0 + dx, 56.0 + dz, 59.5 + dz, 0.3, fill), col,
             light=light * 0.8, dark=0.7, body=1.0)
    face.text("MADE IN JAPAN", "GOTHIC.TTF", 1.3, 0.0, 57.75, rgb(col, light * 0.75), anchor="centre")
    face.text("PAT. PEND.", "GOTHIC.TTF", 1.1, 0.0, 53.5, rgb(col, light * 0.75), anchor="centre")
    face.circle(0.0, 33.0, 1.6, rgb(col, 0.7))
    face.circle(-0.2, 33.2, 1.2, rgb(col, 1.15))
    face.circle(0.0, 15.0, 2.0, rgb(col, 0.45))
    face.circle(0.0, 15.0, 1.4, (178, 150, 82, 255))
    face.line(-0.8, 15.0, 0.8, 15.0, 0.25, (110, 90, 46, 255))
    face.line(-w / 2, 9.0, w / 2, 9.0, 0.35, rgb(col, light * 0.7))
    face.line(-w / 2, 8.6, w / 2, 8.6, 0.3, rgb(col, 0.7))
    return face


def cart_atlas(kind, game):
    m = L.MODELS[kind]
    col = m["colours"]["cart"]
    atlas = Image.new("RGB", L.CART_ATLAS, rgb(col)[:3])
    paste_padded(atlas, cart_label_side(m, game, kind).img.convert("RGB"), L.CART_REGIONS["label"])
    paste_padded(atlas, cart_front_side(m, kind).img.convert("RGB"), L.CART_REGIONS["front"])
    draw = ImageDraw.Draw(atlas)
    for name, (x, y) in L.CART_SWATCHES.items():
        colour = {"cart": rgb(col)[:3], "edge": rgb(col, 0.82)[:3], "pins": (186, 160, 92)}[name]
        draw.rectangle([x - 16, y - 16, x + 15, y + 15], fill=colour)
    return atlas


# ---- The lens: the screen's own drawing, shared with game_boy_video.py ------------------------------------------------

# The DMG's LCD: its four shades, lightest first, and how it looks switched off.
DMG_SHADES = ["#A6B268", "#7F8D4B", "#526138", "#2D3923"]
DMG_OFF = "#97A25E"


def lcd_box(kind):
    """The LCD's 2x block in the video's pixels, and in millimetres on the lens."""
    m = L.MODELS[kind]
    x0, x1, z0, z1 = m["lens"]["rect"]
    vw, vh = m["video"]
    px, py, pw, ph = m["lcd_px"]
    sx, sz = vw / (x1 - x0), vh / (z1 - z0)
    return (px, py, pw, ph), (x0 + px / sx, x0 + (px + pw) / sx, z1 - (py + ph) / sz, z1 - py / sz)


# The Color's logo as it is on its lens, by the colours of the drawing it's from (Commons, "Game Boy Color logo
# horizontal.svg", public domain).
LENS_INKS = {(46, 49, 146): "logo", (184, 10, 65): (222, 52, 82), (78, 75, 168): (134, 82, 190), (110, 177, 34): (128, 200, 48),
             (218, 172, 6): (238, 208, 40), (0, 147, 138): (62, 142, 208)}


def color_logo(height, only=None):
    """GAME BOY COLOR (or only its GAME BOY), height pixels high, cropped, in the lens's inks."""
    with open(os.path.join(HERE, "game_boy_color_logo.svg"), encoding="utf-8") as f:
        drawn = f.read().replace("fill:rgb(35,31,32)", "fill:none")          # no TM on the console
    grey = rgb(L.MODELS["gbc"]["colours"]["logo"])[:3]
    for ink, colour in LENS_INKS.items():
        colour = grey if colour == "logo" else "none" if only else colour
        drawn = drawn.replace("fill:rgb(%d,%d,%d)" % ink, "fill:none" if colour == "none" else "fill:rgb(%d,%d,%d)" % tuple(colour))
    png = subprocess.run(["magick", "-background", "none", "-density", "900", "svg:-", "-trim", "+repage", "png:-"], input=drawn.encode(),
                         check=True, capture_output=True).stdout
    logo = Image.open(io.BytesIO(png)).convert("RGBA")
    return logo.resize((round(logo.width * height / logo.height), height), Image.LANCZOS)


def lens_face(kind):
    """The lens switched off, in millimetres (a Face over its box): its colour, the window onto the LCD, the printing
    round it and the light off."""
    m = L.MODELS[kind]
    c = m["colours"]
    x0, x1, z0, z1 = m["lens"]["rect"]
    face = Face((x0, x1, z0, z1), rgb(c["lens"]))
    _, (lx0, lx1, lz0, lz1) = lcd_box(kind)
    wx0, wx1, wz0, wz1 = m["window"]
    lx, lz = m["led"]["at"]
    if kind == "gb":
        face.rounded(wx0, wx1, wz0, wz1, 0.5, rgb(DMG_OFF))
        # DOT MATRIX WITH STEREO SOUND between the stripes, magenta over navy.
        for z, colour in ((132.8, c["magenta"]), (131.35, c["stripe_navy"])):
            for a, b in ((-34.75, -14.75), (25.65, 34.25)):
                face.line(a, z, b, z, 0.5, rgb(colour))
        words(face, "dotmatrix", rgb("#DCDCE2"))
        words(face, "battery", rgb("#D2D2DA"))
        face.circle(lx, lz, m["led"]["r"] + 0.3, rgb(c["lens"], 0.8))
        face.circle(lx, lz, m["led"]["r"], rgb(c["led_off"]))
        face.circle(lx + 0.3, lz - 0.35, 0.4, mixed(c["led_off"], "#FFFFFF", 0.16))
        return face
    face.rounded(wx0, wx1, wz0, wz1, 0.5, rgb(c["frame"]))
    face.rounded(lx0, lx1, lz0, lz1, 0.1, rgb(c["lcd_off"]))
    face.circle(lx, lz, m["led"]["r"], rgb(c["led_off"]))
    ink = rgb("#93A5B2")
    for k in range(3):                                     # the light's three crescents
        cx = lx + 2.55 + 1.9 * k
        arc = bend(cx - 1.1, lz, 1.25, 1.35, -58, 58)
        inner = bend(cx - 1.75, lz, 1.55, 1.5, 48, -48)
        face.polygon(arc + inner, ink)
    words(face, "power", ink, dx=-0.95, dz=-0.3, bold=1)
    logo = color_logo(round(4.5 * SCALE))
    logo = logo.resize((round(38.6 * SCALE), logo.height), Image.LANCZOS)
    face.img.alpha_composite(logo, tuple(round(v) for v in face.p(-19.5, 73.8 + 2.25)))
    return face


def lens_base(kind):
    """The lens switched off at its video's size (RGB)."""
    m = L.MODELS[kind]
    return lens_face(kind).img.convert("RGB").resize(m["video"], Image.LANCZOS)


def led_glow(kind):
    """The power light lit, as an RGBA layer at the video's size: a bright dot and its halo on the lens."""
    m = L.MODELS[kind]
    c = m["colours"]
    x0, x1, z0, z1 = m["lens"]["rect"]
    face = Face((x0, x1, z0, z1), (0, 0, 0, 0))
    lx, lz = m["led"]["at"]
    r = m["led"]["r"]
    lit = rgb(c["led_lit"])
    for k in range(14, 0, -1):
        face.circle(lx, lz, r * (1 + 0.16 * k), lit[:3] + (int(150 * (1 - k / 15) ** 2.2),))
    face.circle(lx, lz, r, lit)
    face.circle(lx - r * 0.3, lz + r * 0.3, r * 0.4, (255, 236, 220, 230))
    return face.img.resize(m["video"], Image.LANCZOS)


def sheen(kind):
    """The lens's sheen: a soft diagonal band of light across its plastic (an L layer at the video's size)."""
    w, h = L.MODELS[kind]["video"]
    layer = Image.new("L", (w, h), 0)
    ImageDraw.Draw(layer).polygon([(-w * 0.1, h * 0.05), (w * 0.45, -h * 0.1), (w * 0.62, -h * 0.1), (w * 0.05, h * 0.6)],
                                  fill=26)
    return layer.filter(ImageFilter.GaussianBlur(w * 0.05))


def window_shade(kind):
    """The shade the window's edges throw on the LCD sunk behind it, most from the top and the left (an L layer at the
    video's size)."""
    m = L.MODELS[kind]
    x0, x1, z0, z1 = m["lens"]["rect"]
    w, h = m["video"]
    sx, sz = w / (x1 - x0), h / (z1 - z0)
    wx0, wx1, wz0, wz1 = m["window"]
    box = [(wx0 - x0) * sx, (z1 - wz1) * sz, (wx1 - x0) * sx, (z1 - wz0) * sz]
    inside, open_ = Image.new("L", (w, h), 0), Image.new("L", (w, h), 255)
    ImageDraw.Draw(inside).rectangle(box, fill=255)
    ImageDraw.Draw(open_).rectangle([box[0] + 3.5, box[1] + 5.5, box[2] - 0.5, box[3] - 0.5], fill=0)
    soft = open_.filter(ImageFilter.GaussianBlur(4.0)).point(lambda v: round(v * 0.62))
    return ImageChops.multiply(soft, inside)


class Lens:
    """A card's lens, ready to compose frames of its video: the lens off, the light's layer, the window's shade, the
    sheen."""

    def __init__(self, kind):
        self.kind = kind
        self.base = lens_base(kind)
        self.glow = led_glow(kind)
        self.sheen = sheen(kind)
        self.shade = window_shade(kind)
        self.black = Image.new("RGB", self.base.size, (14, 16, 10))
        self.white = Image.new("RGB", self.base.size, (255, 255, 255))
        (self.px, self.py, self.pw, self.ph), _ = lcd_box(kind)

    def frame(self, lcd=None, led=0.0):
        """A frame: the LCD's picture (160 x 144 RGB, or None for the LCD off) and the light (0 to 1)."""
        out = self.base.copy()
        if lcd is not None:
            big = lcd.resize((self.pw, self.ph), Image.NEAREST).filter(ImageFilter.GaussianBlur(0.45))
            out.paste(big, (self.px, self.py))
        out = Image.composite(self.black, out, self.shade)
        if led > 0:
            glow = self.glow.copy()
            glow.putalpha(glow.getchannel("A").point(lambda a: round(a * min(1.0, led))))
            out = out.convert("RGBA")
            out.alpha_composite(glow)
            out = out.convert("RGB")
        return Image.composite(self.white, out, self.sheen)


def still(kind):
    return Lens(kind).frame()


def main(made_up_dir, out):
    os.makedirs(out, exist_ok=True)
    for kind in L.MODELS:
        game = made_up(made_up_dir, kind)
        print_atlas(kind).save(os.path.join(out, f"{kind}_print.png"), optimize=True)
        cart_atlas(kind, game).save(os.path.join(out, f"{kind}_cart.png"), optimize=True)
        still(kind).save(os.path.join(out, f"{kind}_screen.png"), optimize=True)
        print(f"{L.MODELS[kind]['name']}: print, cartridge and screen")


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]))
