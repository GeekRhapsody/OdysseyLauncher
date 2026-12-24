"""The Wii card's printing (wii_print.png, wii_media.png), for the console theme's model (wii.py, wii_remote.py).

Two images, laid out as wii_layout.SIDES and REGIONS say. `print`: the right side (the glossy panel's edge, ATI's badge,
Nintendo's moulded name, the doors' edges), the left side (its panel, the shade round its feet) and the top (the doors).
`media`: the front and the cut beside it, unrolled (the buttons' marks and names, the gaps round them, the Wii logo); the back
(its seams); the remote's face, its buttons' marks included; and swatches. The Wii logo is wii_logo.svg and Nintendo's name
nintendo_logo.svg (Wikimedia Commons, public domain as text logos); ATI's badge is traced from a photograph of the console.
Run it with the system Python (Pillow, ImageMagick):

    python tools/console-models/wii_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wii_layout as L  # noqa: E402
from n64_print import coverage, name  # noqa: E402
from retro_pc_print import shade  # noqa: E402
from windows_pc_print import Region  # noqa: E402

CASE, REMOTE, INK = (203, 204, 206), (208, 209, 211), (122, 124, 129)
MARK = (112, 114, 119)
TONES = dict(case=CASE, gap=(78, 79, 82), wall=(176, 177, 179), dark=(17, 17, 19), black=(30, 30, 33), line=(134, 135, 139),
             stand=(132, 135, 141), stand_in=(62, 64, 68), foot=(24, 24, 26), rubber=(190, 191, 193), metal=(140, 141, 145),
             red=(196, 58, 30), remote=REMOTE, seam=(150, 151, 155), button=(214, 215, 217), clear=(148, 150, 156),
             glow=(64, 156, 255), glow_in=(24, 92, 214), halo=(150, 200, 250), led=(58, 150, 255), green=(74, 232, 88),
             standby=(224, 44, 28), lens=(14, 12, 18), vent=(12, 12, 13))
FONT = "seguisb.ttf"
LOGO_WIDTH = 0.905               # how much of wii_logo.svg's width is the logo, left of its TM

# ATI's badge: its letters' outlines, shares of its box across and down.
ATI = [[(0.10, 0.80), (0.10, 0.70), (0.38, 0.24), (0.44, 0.21), (0.50, 0.23), (0.50, 0.30), (0.49, 0.76), (0.46, 0.80), (0.41, 0.77),
        (0.41, 0.49), (0.34, 0.55), (0.35, 0.68), (0.30, 0.66), (0.28, 0.62), (0.20, 0.75), (0.14, 0.81)],
       [(0.52, 0.25), (0.55, 0.21), (0.79, 0.21), (0.82, 0.25), (0.82, 0.33), (0.76, 0.38), (0.71, 0.39), (0.70, 0.77), (0.67, 0.80),
        (0.62, 0.77), (0.62, 0.39), (0.54, 0.35)],
       [(0.86, 0.30), (0.90, 0.22), (0.96, 0.26), (0.95, 0.77), (0.91, 0.80), (0.86, 0.77)]]


def stamped(reg, ink, corner, far, colour):
    """Draws a mask in colour, filling the box from corner to far (across, down)."""
    (x0, y0), (x1, y1) = reg.p(*corner), reg.p(*far)
    sized = ink.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS)
    reg.img.paste(Image.new("RGBA", sized.size, colour + (255,)), (round(x0), round(y0)), sized)


def wii_logo():
    ink = coverage("wii_logo.svg", None, 900)
    ink = ink.crop((0, 0, round(ink.width * LOGO_WIDTH), ink.height))
    return ink.crop(ink.getbbox())


def soft_line(reg, points, tone, width, blur=0.0):
    """A line, blurred when it is a shade rather than an edge."""
    layer = reg.layer()
    ImageDraw.Draw(layer).line([reg.p(*p) for p in points], fill=tone + (255,), width=reg.width(width), joint="curve")
    reg.over(layer.filter(ImageFilter.GaussianBlur(blur * reg.sx)) if blur else layer)


def groove(reg, points, tone=TONES["line"], width=0.45, light=(0.45, 0.45)):
    """A seam: its dark line, and the light its far edge catches, light away from it."""
    soft_line(reg, [(x + light[0], y + light[1]) for x, y in points], shade(CASE, 0.35), 0.4, 0.12)
    soft_line(reg, points, tone, width)


def power(reg, x, y, r, ink):
    """The power mark: a ring open at its top, a stroke in the gap."""
    box = reg.box(x - r, y - r, x + r, y + r)
    reg.draw.arc(box, -48, 228, fill=ink, width=reg.width(r * 0.36))
    reg.draw.rounded_rectangle(reg.box(x - r * 0.17, y - r * 1.35, x + r * 0.17, y - r * 0.05), radius=r * 0.17 * reg.sx, fill=ink)


def right():
    """The right side: y from the front, down from the top."""
    h = L.HEIGHT
    reg = Region(L.SIDES["right"], L.DEPTH, h, CASE)
    at = lambda points: [(y, h - z) for y, z in points]  # noqa: E731
    panel = [(L.SEAM, L.DOORS["line"])] + L.FOOT_LINE
    reg.poly(at(panel), shade(CASE, -0.015))
    sheen(reg, at(panel))
    groove(reg, at(L.FOOT_LINE), shade(CASE, -0.2), 0.4, (0.35, -0.35))
    groove(reg, at([(L.SEAM, 0.0), (L.SEAM, h)]), light=(0.5, 0.0))
    line = L.DOORS["line"]
    soft_line(reg, at([(L.SEAM, line), (L.STRIP, line)]), TONES["gap"], 0.75)
    for a, b in L.DOORS["notches"]:
        reg.rect_(a, h - line - 1.1, b, h - line + 0.1, shade(CASE, -0.28))
    groove(reg, at([(L.DOORS["split"], line), (L.DOORS["split"], h)]), width=0.35, light=(0.4, 0.0))
    groove(reg, at([(L.STRIP, line), (L.STRIP, h)]), width=0.35, light=(0.4, 0.0))
    x0, y0, x1, y1 = 23.2, h - 148.7, 32.8, h - 142.2                    # ATI's badge
    reg.rect_(x0, y0, x1, y1, None, 0.4, shade(CASE, -0.3), 0.3)
    for shape in ATI:
        reg.poly([(x0 + u * (x1 - x0), y0 + v * (y1 - y0)) for u, v in shape], shade(CASE, -0.3))
    badge = Region((0, 0, 280, 80), 35.0, 10.0, CASE)                    # moulded in the panel, so fainter than a printed one
    name(badge, (17.5, 5.0), (29.4, 7.2), CASE)
    left, up, right_, down = (round(v) for v in reg.box(182.0 - 17.5, h - 147.4, 182.0 + 17.5, h - 137.4))
    sunk = badge.img.resize((right_ - left, down - up), Image.LANCZOS)
    reg.img.paste(Image.blend(reg.img.crop((left, up, right_, down)), sunk, 0.6), (left, up))
    return reg


def sheen(reg, panel):
    """The panel is glossier than the case: the room's light lies across it in a broad, soft band."""
    light = Image.new("L", reg.img.size, 0)
    d = ImageDraw.Draw(light)
    for x0, x1, strength in ((60.0, 118.0, 62), (132.0, 146.0, 40)):
        band = ((x0 + 46.0, 0.0), (x1 + 46.0, 0.0), (x1 - 46.0, L.HEIGHT), (x0 - 46.0, L.HEIGHT))
        d.polygon([reg.p(x, y) for x, y in band], fill=strength)
    light = light.filter(ImageFilter.GaussianBlur(5.0 * reg.sx))
    inside = Image.new("L", light.size, 0)
    ImageDraw.Draw(inside).polygon([reg.p(*p) for p in panel], fill=255)
    reg.img.paste(Image.new("RGBA", light.size, (255, 255, 255, 255)), (0, 0), ImageChops.multiply(light, inside))


def left():
    """The left side: y from the back, down from the top."""
    d, h = L.DEPTH, L.HEIGHT
    reg = Region(L.SIDES["left"], d - L.CUT, h, CASE)
    at = lambda points: [(d - y, h - z) for y, z in points]  # noqa: E731
    soft_line(reg, at([(L.SEAM, 154.7), (L.STRIP, 154.7)]), TONES["gap"], 0.9)
    groove(reg, at([(L.STRIP, 0.0), (L.STRIP, 152.6), (L.SEAM, 152.6), (L.SEAM, 0.0)]), width=0.6)
    for y0, y1, z0, z1 in L.FEET["at"]:
        reg.rect_(d - y1 - 0.4, h - z1 - 0.4, d - y0 + 0.4, h - z0 + 0.6, shade(CASE, -0.3), 0.8)
    return reg


def top():
    """The top: y from the front to the right, x down from the left."""
    reg = Region(L.SIDES["top"], L.DEPTH, L.WIDTH, CASE)
    for y in (L.SEAM, L.DOORS["split"], L.STRIP):
        groove(reg, [(y, 0.0), (y, L.WIDTH)], width=0.5, light=(0.5, 0.0))
    return reg


def front():
    """The front and the cut beside it, unrolled: u from the cut's far edge, down from the top."""
    wide = L.HALF - L.BEND + L.CUT * math.sqrt(2)
    h, u0 = L.HEIGHT, L.HALF - wide
    reg = Region(L.REGIONS["front"], wide, h, CASE)
    for part, (a, b, z0, z1, _) in L.BUTTONS.items():
        r = 0.7 if part != "door" else 1.2
        reg.rect_(a - u0 - 0.35, h - z1 - 0.45, b - u0 + 0.35, h - z0 + 0.3, TONES["gap"] if part != "door" else TONES["line"], r)
        reg.rect_(a - u0, h - z1, b - u0, h - z0, shade(CASE, 0.06), r)
        if part != "door":                                    # the shade it throws under itself
            soft_line(reg, [(a - u0, h - z0 + 0.7), (b - u0, h - z0 + 0.7)], shade(CASE, -0.14), 0.7, 0.35)
    reg.rect_(L.BUTTONS["door"][1] - u0 - 1.05, h - 85.0, L.BUTTONS["door"][1] - u0 - 0.35, h - 72.0, shade(CASE, -0.35), 0.2)
    x, z, r = L.LIGHT
    reg.circle(x - u0, h - z, r + 0.1, TONES["dark"])
    power(reg, -7.4 - u0, h - 139.4, 1.45, MARK)
    ex, ez = -8.6 - u0, h - 16.5
    reg.poly([(ex - 1.35, ez + 0.35), (ex + 1.35, ez + 0.35), (ex, ez - 1.35)], MARK)
    reg.rect_(ex - 1.35, ez + 0.7, ex + 1.35, ez + 1.2, MARK)
    for word, z in (("POWER", 134.9), ("RESET", 121.6), ("EJECT", 21.9)):
        reg.text(word, FONT, 2.75, -7.75 - u0, h - z, INK)
    stamped(reg, wii_logo(), (-1.9 - u0, h - 9.8), (9.8 - u0, h - 4.2), MARK)
    return reg


def back():
    """The back: u from the console's right side, down from the top; its seam steps in round the sockets."""
    h, half = L.HEIGHT, L.HALF
    reg = Region(L.REGIONS["back"], L.WIDTH, h, CASE)
    seam = [(16.9, h), (16.9, 136.4), (12.2, 136.4), (12.2, 120.7), (16.9, 120.7), (16.9, 58.6), (11.8, 58.6), (11.8, 0.0)]
    groove(reg, [(u + half, h - z) for u, z in seam], width=0.35, light=(0.35, 0.0))
    return reg


def remote():
    """The remote's face, its top up, its buttons' tops with it: each in a dark gap."""
    (w, h), R = L.REMOTE["size"], L.REMOTE
    reg = Region(L.REGIONS["remote"], w, h, REMOTE)
    at = lambda x, up: (x + w / 2, h - up)  # noqa: E731
    top, gap = TONES["button"], (74, 75, 79)
    for part in ("power", "home"):                             # these two lie in a dish
        x, up, r, _ = R[part]
        reg.circle(*at(x, up + 0.35), r + 0.85, shade(REMOTE, -0.16))
    for part in ("power", "home", "minus", "plus", "one", "two", "a"):
        x, up, r, _ = R[part]
        reg.circle(*at(x, up), r + 0.32, gap)
        reg.circle(*at(x, up), r, TONES["clear"] if part == "a" else top)
    x, y = at(*R["a"][:2])
    for k in range(10):                                        # A is clear: dark under its rim, light in its middle
        reg.circle(x, y + 0.12 * k, R["a"][2] * (0.92 - 0.06 * k), shade(TONES["clear"], 0.045 * k))
    reg.text("A", FONT, 4.6, x, y, (104, 106, 112))
    cx, up, reach, half, _ = R["cross"]
    x, y = at(cx, up)
    for grow, tone in ((0.35, gap), (0.0, top)):
        a, b = reach + grow, half + grow
        reg.rect_(x - a, y - b, x + a, y + b, tone, 0.5)
        reg.rect_(x - b, y - a, x + b, y + a, tone, 0.5)
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        reg.line([(x + dx * 4.6, y + dy * 4.6), (x + dx * 7.2, y + dy * 7.2)], INK, 0.55)
    power(reg, *at(R["power"][0], R["power"][1] - 0.15), 1.2, (208, 26, 26))
    home(reg, *at(*R["home"][:2]))
    for part, plus in (("minus", False), ("plus", True)):
        x, y = at(*R[part][:2])
        reg.line([(x - 1.1, y), (x + 1.1, y)], INK, 0.5)
        if plus:
            reg.line([(x, y - 1.1), (x, y + 1.1)], INK, 0.5)
    for part, digit in (("one", "1"), ("two", "2")):
        reg.text(digit, FONT, 4.0, *at(*R[part][:2]), INK)
    reg.text("POWER", FONT, 2.3, *at(-8.6, 135.9), INK)
    reg.text("HOME", FONT, 2.3, *at(0.0, 72.4), INK)
    across, along, low = R["speaker"]
    for column in (-1, 0, 1):
        for row in range(6):
            reg.circle(*at(column * across, low + row * along), 0.42 if row in (0, 5) else 0.62, (44, 45, 48))
    xs, up, side = R["lights"]
    for k, x in enumerate(xs):
        x, y = at(x, up)
        reg.rect_(x - side / 2, y - side / 2, x + side / 2, y + side / 2, (58, 60, 66))
        for dot in range(k + 1):                               # the dots over each light
            reg.circle(x + (dot - k / 2) * 0.95, y - 2.4, 0.26, shade(REMOTE, 0.5))
    stamped(reg, wii_logo(), at(-5.65, 10.3), at(5.65, 4.9), MARK)
    return reg


def home(reg, x, y):
    """HOME's blue house."""
    blue = (62, 158, 236)
    reg.poly([(x - 1.75, y - 0.1), (x, y - 1.65), (x + 1.75, y - 0.1)], blue)
    reg.rect_(x - 1.2, y - 0.3, x + 1.2, y + 1.35, blue)
    reg.rect_(x - 0.42, y + 0.3, x + 0.42, y + 1.0, TONES["button"])


def main(out):
    os.makedirs(out, exist_ok=True)
    for file, regions in (("wii_print.png", (right(), left(), top())), ("wii_media.png", (front(), remote(), back()))):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
        for reg in regions:
            reg.paste(image)
        if file == "wii_media.png":
            d = ImageDraw.Draw(image)
            for tone, (x, y) in L.SWATCHES.items():
                d.rectangle([x - 16, y - 16, x + 15, y + 15], fill=TONES[tone])
        path = os.path.join(out, file)
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
