"""The Dreamcast card's printing (dreamcast_print.png and dreamcast_media.png), for the console theme's model
(dreamcast.py), laid out as dreamcast_layout.REGIONS and MEDIA say.

`print`: the console from above (the badge set in the lid, the creases' fading ends, the lens, the clear tip's metallic
gleam, POWER and OPEN moulded in their buttons), its front (SEGA over the ports' panel, A B C D, each port's rubber
surround, Compatible with Microsoft Windows CE), the well under the lid (the drive's black mechanism, its two felt
pads), and swatches. `media`: the controller from above (the grey plate and its badge, the groove round the disc, the
buttons' letters, START), the VMU's screens (off, and the made-up game's ship on it), the GD-ROM's label (a made-up
game, Odyssey).

The badge is the Dreamcast's own (dreamcast_logo.svg: Wikimedia Commons' Dreamcast_logo_PAL.svg, public domain as a text
logo), SEGA's mark too (sega_logo.svg: SEGA_logo.svg there, likewise); each is drawn from its shape, in our ink. The
swirl is the European Dreamcast's blue, or with dreamcastnajp the North American and Japanese orange. Run it with the
system Python (Pillow) and ImageMagick's `magick`:

    python tools/console-models/dreamcast_print.py <out folder> [dreamcast|dreamcastnajp]
"""

import io
import math
import os
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dreamcast_layout as L  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

CASE = rgb(L.COLOURS["case"])
SWIRL = {"dreamcast": (58, 118, 200), "dreamcastnajp": (238, 98, 40)}   # Europe's blue; North America's and Japan's
INK = (84, 86, 92)
PANEL = (184, 185, 183)
LENS = (146, 151, 156)
BUTTON = (180, 182, 184)
PLATE = (172, 173, 171)
LCD = (74, 132, 112)                                       # the VMU's screen under its smoked window
PIXEL = (16, 40, 38)


def shade(colour, k):
    return tuple(max(0, min(255, round(c * (1 + k)))) for c in colour)


def mask(svg, height):
    """An SVG's ink, cropped, height pixels high: dark on the white it is drawn on, so a white inline stays open."""
    png = subprocess.run(["magick", "-background", "white", "-density", "600", os.path.join(HERE, svg), "-trim",
                          "+repage", "-resize", f"x{height}", "png:-"], check=True, capture_output=True).stdout
    grey = Image.open(io.BytesIO(png)).convert("RGBA")
    grey = Image.alpha_composite(Image.new("RGBA", grey.size, "white"), grey).convert("L")
    return grey.point(lambda v: min(255, round((255 - v) * 1.9)))


def stamp(reg, coverage, x, y, height, ink):
    """Draws a mask in ink, its middle at (x, y), height units high."""
    h = round(height * reg.sy)
    w = round(coverage.width * h / coverage.height * (reg.sx / reg.sy))
    sized = coverage.resize((w, h), Image.LANCZOS)
    px, py = reg.p(x, y)
    reg.img.paste(Image.new("RGBA", (w, h), ink + (255,)), (round(px - w / 2), round(py - h / 2)), sized)


def badge(reg, at, size, plate, swirl_ink):
    """The badge set in the case: the bar holding Dreamcast with the swirl's round top on it, sunk a little, its edge
    dark at the top and light at the bottom. at: its middle; size: (w, h)."""
    (x, y), (w, h) = at, size
    bar, r = h * 0.355, h * 0.44
    raw = Image.new("L", reg.img.size, 0)
    d = ImageDraw.Draw(raw)
    d.ellipse(reg.box(x - r, y - h / 2, x + r, y - h / 2 + 2 * r), fill=255)
    d.rectangle(reg.box(x - r, y - h / 2 + r, x + r, y + h / 2 - bar / 2), fill=255)
    d.rounded_rectangle(reg.box(x - w / 2, y + h / 2 - bar, x + w / 2, y + h / 2), radius=bar * 0.25 * reg.sx, fill=255)
    raw = raw.filter(ImageFilter.GaussianBlur(h * 0.05 * reg.sx))      # rounds where the top meets the bar

    def shape(edge, fill, down=0.0):
        """The badge's shape in fill, grown as edge falls below 0.5."""
        area = raw.point(lambda v: max(0, min(255, round((v / 255 - edge) * 1800 + 128))))
        area = ImageChops.offset(area, 0, round(down * reg.sy))
        reg.img.paste(Image.new("RGBA", reg.img.size, fill + (255,)), (0, 0), area)
    shape(0.28, shade(plate, 0.10), h * 0.02)
    shape(0.28, shade(plate, -0.32))
    shape(0.5, shade(plate, 0.02))
    logo = mask("dreamcast_logo.svg", 1200)
    cut = round(logo.height * 0.745)                       # between the swirl and the name
    top, name = (logo.crop((0, a, logo.width, b)) for a, b in ((0, cut), (cut, logo.height)))
    top, name = (part.crop(part.getbbox()) for part in (top, name))
    stamp(reg, top, x + h * 0.03, y - h / 2 + h * 0.355, h * 0.60, swirl_ink)
    width = w * 0.82
    stamp(reg, name, x, y + h / 2 - bar * 0.5, width * name.height / name.width, INK)


def soft(reg, points, width, colour, blur, strength=255):
    """A soft line through points: the shade by a crease."""
    layer = Image.new("L", reg.img.size, 0)
    ImageDraw.Draw(layer).line([reg.p(x, y) for x, y in points], fill=strength, width=reg.width(width))
    layer = layer.filter(ImageFilter.GaussianBlur(blur * reg.sx))
    reg.img.paste(Image.new("RGBA", reg.img.size, colour + (255,)), (0, 0), layer)


def moulded(reg, text, size, x, y, base, font="arial.ttf"):
    """Letters raised in the plastic: lit above, shaded below."""
    d = size * 0.07
    reg.text(text, font, size, x, y - d, shade(base, 0.14))
    reg.text(text, font, size, x + d * 0.6, y + d, shade(base, -0.38))
    reg.text(text, font, size, x, y, shade(base, -0.16))


def gleam(reg, points, stops, y0, y1):
    """A polygon filled with bands of light and dark from y0 to y1, as polished metal shows them."""
    layer, area = Image.new("RGBA", reg.img.size), Image.new("L", reg.img.size, 0)
    ImageDraw.Draw(area).polygon([reg.p(x, y) for x, y in points], fill=255)
    d, (a, b) = ImageDraw.Draw(layer), (reg.p(0, y0)[1], reg.p(0, y1)[1])
    for row in range(layer.height):
        t = min(1.0, max(0.0, (row - a) / (b - a)))
        k = next(i for i in range(1, len(stops)) if t <= stops[i][0] or i == len(stops) - 1)
        (t0, c0), (t1, c1) = stops[k - 1], stops[k]
        s = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
        d.line([(0, row), (layer.width, row)], fill=tuple(round(p + (q - p) * s) for p, q in zip(c0, c1)) + (255,))
    reg.img.paste(layer, (0, 0), area)


def top(swirl_ink):
    """The console from above: x across (-WIDTH/2 at the left), y down from the back to the front."""
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, CASE)

    def at(x, y):
        return x + L.WIDTH / 2, L.DEPTH - y
    (cx, cy), r = L.LID["at"], L.LID["r"]
    (x1, y1), (x2, y2) = L.WEDGE[1], L.CREASE
    for s in (-1, 1):
        soft(reg, [at(s * (x1 - 2.0), y1 - 2.0), at(s * x2, y2)], 0.7, shade(CASE, -0.3), 0.3, 200)
        (tx, ty) = L.LENS["top"]
        soft(reg, [at(s * tx, ty), at(s * 18.4, 45.4)], 0.5, shade(CASE, -0.3), 0.3, 190)
    slope = Image.new("L", reg.img.size, 0)                 # the lid's slope to its rim turns from the light
    d = ImageDraw.Draw(slope)
    d.ellipse(reg.box(*at(cx - r, cy + r), *at(cx + r, cy - r)), fill=120)
    r0 = L.LID["inner"]
    d.ellipse(reg.box(*at(cx - r0, cy + r0), *at(cx + r0, cy - r0)), fill=0)
    d.polygon([reg.p(*at(x, y)) for x, y in ((-x2, y2), (-L.WEDGE[0][0], L.DEPTH), (L.WEDGE[0][0], L.DEPTH), (x2, y2))],
              fill=0)
    slope = slope.filter(ImageFilter.GaussianBlur(0.6 * reg.sx))
    reg.img.paste(Image.new("RGBA", reg.img.size, shade(CASE, -0.08) + (255,)), (0, 0), slope)
    for bx, by in L.BUTTONS["power"], L.BUTTONS["open"]:    # the buttons' dishes, deepest by the button
        ox = math.copysign(L.DISH["out"], bx)
        hollow = Image.new("L", reg.img.size, 0)
        ImageDraw.Draw(hollow).ellipse(reg.box(*at(bx + ox - L.DISH["r"], by + L.DISH["back"] + L.DISH["r"]),
                                               *at(bx + ox + L.DISH["r"], by + L.DISH["back"] - L.DISH["r"])), fill=110)
        reg.img.paste(Image.new("RGBA", reg.img.size, shade(CASE, -0.28) + (255,)), (0, 0),
                      hollow.filter(ImageFilter.GaussianBlur(0.5 * reg.sx)))
    turn = math.degrees(math.atan2(y1 - cy, x1 - cx)) + 1.0
    arc = [at(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
           for a in [turn + (180.0 - 2 * turn) * k / 60 for k in range(61)]]
    soft(reg, arc, 0.9, shade(CASE, -0.36), 0.15, 240)      # the round lid's rim across the wedge
    badge(reg, at(*L.BADGE["at"]), L.BADGE["size"], CASE, swirl_ink)
    (tx, ty), (bx, by) = L.LENS["top"], L.LENS["bottom"]
    pane = [at(-tx - 1, ty + 1), at(tx + 1, ty + 1), at(bx + 1, by - 1.5), at(-bx - 1, by - 1.5)]
    gleam(reg, pane, [(0.0, shade(LENS, -0.10)), (0.5, LENS), (1.0, shade(LENS, 0.14))], L.DEPTH - ty, L.DEPTH - by)
    mouth, half = cy - r - 1.0, L.TIP["half"]
    tip = [at(-half - 0.5, mouth + 1.5), at(half + 0.5, mouth + 1.5), at(half, mouth), at(0.0, L.TIP["point"]),
           at(-half, mouth)]
    gleam(reg, tip, [(0.0, (40, 40, 42)), (0.3, (150, 150, 148)), (0.5, (62, 61, 60)), (0.75, (168, 166, 162)),
                     (1.0, (84, 83, 80))], L.DEPTH - mouth - 1.0, L.DEPTH - L.TIP["point"])
    for name, (x, y) in (("POWER", L.BUTTONS["power"]), ("OPEN", L.BUTTONS["open"])):
        reg.circle(*at(x, y), L.BUTTONS["r"] + 0.2, BUTTON)
        moulded(reg, name, 4.6, *at(x, y), BUTTON)
    return reg


def front():
    """The front from in front: x across, z down from 70 to 10."""
    reg = Region(L.REGIONS["front"], L.WIDTH, 60.0, CASE)

    def at(x, z):
        return x + L.WIDTH / 2, 70.0 - z
    half, (z0, z1) = L.PANEL["half"], L.PANEL["z"]
    reg.rect_(*at(-half - 1.0, z1 + 1.0), *at(half + 1.0, z0 - 1.0), PANEL)
    sega = mask("sega_logo.svg", 600)
    ImageDraw.Draw(sega).rectangle([sega.width * 0.95, 0, sega.width, sega.height * 0.25], fill=0)     # its (R)
    stamp(reg, sega, *at(0.6, 56.6), 6.2, INK)
    (p0, p1), (_, d1) = L.PORTS["z"], L.PORTS["dish"]
    for c, x in zip("ABCD", L.PORTS["x"]):
        moulded(reg, c, 4.4, *at(x, (d1 + z1) / 2 - 0.3), PANEL)
        w = L.PORTS["half"] + 0.7
        reg.rect_(*at(x - w, p1 + 0.6), *at(x + w, p0 + 4.0), (44, 45, 48), r=2.0)
        reg.draw.ellipse(reg.box(*at(x - w, p0 + 11.4), *at(x + w, p0 - 0.8)), fill=(44, 45, 48))
    x, z = 78.6, 39.4
    reg.text("Compatible with", "arialnb.ttf", 2.5, *at(x - 11.6, z + 2.7), INK, anchor="lm")
    reg.line([at(x - 11.6, z + 1.2), at(x + 3.6, z + 1.2)], INK, 0.25)
    reg.circle(*at(x + 5.8, z + 1.9), 2.2, outline=INK, width=0.4)
    reg.line([at(x + 3.8, z + 2.1), at(x + 7.8, z + 1.7)], INK, 0.35)
    reg.line([at(x + 6.1, z + 3.9), at(x + 5.5, z - 0.1)], INK, 0.35)
    reg.text("Microsoft", "arial.ttf", 1.8, *at(x - 4.4, z + 0.2), INK, anchor="lm")
    reg.text("Windows CE", "ariblk.ttf", 3.0, *at(x + 11.6, z - 1.9), INK, anchor="rm")
    return reg


def well():
    """The well's floor from above: the drive's black mechanism behind the spindle, the two felt pads."""
    r, tone = L.LID["r"], (178, 184, 190)
    reg = Region(L.REGIONS["well"], 2 * r, 2 * r, tone)

    def at(x, y):
        return x + r, r - y
    reg.poly([at(x, y) for x, y in ((-40, 44), (40, 44), (45, 38), (45, 4), (16, -17), (-16, -17), (-45, 4), (-45, 38))],
             (32, 33, 36))
    reg.rect_(*at(-8.0, 40.0), *at(8.0, 18.0), (12, 12, 14), r=1.5)
    reg.circle(*at(-1.5, 22.0), 3.0, (92, 110, 128))
    reg.circle(*at(0.0, 0.0), 18.0, (22, 22, 24))
    for s in (-1, 1):
        reg.line([at(s * 30.0, -36.0), at(s * 46.0, -25.0)], (40, 40, 43), 5.0)
        for x, y in ((30.0, -36.0), (46.0, -25.0)):
            reg.circle(*at(s * x, y), 2.5, (40, 40, 43))
    return reg


def pad(swirl_ink):
    """The controller from above."""
    x0, x1, y0, y1 = L.PAD_VIEW
    reg = Region(L.MEDIA["pad"], x1 - x0, y1 - y0, CASE)
    P = L.PAD

    def at(x, y):
        return x - x0, y1 - y
    r = P["r"]
    groove = [at(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(-215, 36)]
    reg.line(groove, shade(CASE, -0.42), 0.8)
    for s in (-1, 1):                                      # the grips' ridges
        ridge = [at(s * (31.0 + 0.42 * t + 0.004 * t * t), -47.0 - t) for t in range(0, 26, 2)]
        soft(reg, ridge, 0.8, shade(CASE, -0.24), 0.5, 200)
    half, foot = P["plate"]
    line = shade(CASE, -0.62)
    for grow, fill in ((0.8, line), (0.0, PLATE)):          # the plate: straight sides, a round bottom
        reg.circle(*at(0.0, foot + half), half + grow, fill)
        reg.rect_(*at(-half - grow, y1), *at(half + grow, foot + half), fill)
    badge(reg, at(*P["badge"][0]), P["badge"][1], PLATE, swirl_ink)
    w0, w1, w2, w3 = P["window"]
    reg.rect_(*at(w0, w3), *at(w1, w2), shade(PLATE, -0.14), r=5.0)
    reg.rect_(*at(w0 + 2.0, w3 - 3.0), *at(w1 - 2.0, w2 + 1.9), shade(LCD, -0.5), r=1.5)
    (dx, dy), reach, arm = P["dpad"]
    for grow, fill in ((1.3, (70, 70, 74)), (-0.05, shade(BUTTON, -0.04))):
        a, b = reach + grow, arm / 2 + grow
        reg.rect_(*at(dx - a, dy + b), *at(dx + a, dy - b), fill, r=0.8)
        reg.rect_(*at(dx - b, dy + a), *at(dx + b, dy - a), fill, r=0.8)
    reg.circle(*at(dx, dy), 2.9, shade(BUTTON, -0.2))
    reg.circle(*at(dx, dy - 0.4), 2.5, shade(BUTTON, -0.08))
    (sx, sy), wide, cap = P["stick"]
    reg.circle(*at(sx, sy), wide + 0.5, shade(CASE, -0.04))
    reg.circle(*at(sx, sy), wide - 3.9, (96, 97, 100))
    reg.circle(*at(sx, sy), cap + 0.2, shade(BUTTON, -0.04))
    for ring in range(1, 5):                               # the cap's pips
        for k in range(6 * ring):
            a = 2 * math.pi * k / (6 * ring)
            reg.circle(*at(sx + ring * 1.7 * math.cos(a), sy + ring * 1.7 * math.sin(a)), 0.32, shade(BUTTON, -0.24))
    tones = dict(a=(222, 62, 60), b=(44, 108, 206), x=(244, 196, 22), y=(52, 172, 104))
    for name, (x, y) in P["buttons"].items():
        reg.circle(*at(x, y), P["button_r"] + 0.7, (90, 90, 94))
        reg.circle(*at(x, y), P["button_r"] + 0.1, tones[name])
        reg.text(name.upper(), "arial.ttf", 6.4, *at(x, y), shade(tones[name], -0.34))
    apex, wide, foot = P["start"]
    for grow, fill in ((1.0, (112, 112, 116)), (0.1, shade(BUTTON, -0.02))):
        reg.poly([at(0.0, apex + 1.6 * grow), at(wide + 1.2 * grow, foot - grow), at(-wide - 1.2 * grow, foot - grow)],
                 fill)
    moulded(reg, "START", 3.0, *at(0.0, foot - 3.4), CASE, "arialbd.ttf")
    return reg


def vmu(lit):
    """The VMU's screen: its 48 x 32 LCD, blank, or the made-up game's ship and planet."""
    reg = Region(L.MEDIA["vmu_on" if lit else "vmu_off"], 48.0, 42.0, LCD)
    if lit:
        img = Image.new("1", (48, 32), 1)
        d = ImageDraw.Draw(img)
        ship(d, 13, 17, 0.5, 0, 0)
        d.ellipse([30, 10, 41, 21], outline=0)
        d.line([(27, 18), (45, 13)], fill=0)
        for x, y in ((6, 4), (22, 6), (40, 27), (12, 27), (44, 4)):
            d.point((x, y), fill=0)
        layer = Image.new("RGB", (48, 32), shade(LCD, 0.45))
        layer.paste(Image.new("RGB", (48, 32), PIXEL), (0, 0), ImageChops.invert(img.convert("L")))
        reg.img.paste(layer.resize(reg.img.size, Image.NEAREST), (0, 0))
    return reg


def disc():
    """The GD-ROM's label side: the silver rim, the label (a made-up game, Odyssey), GD-ROM."""
    r = L.DISC["r"]
    reg = Region(L.MEDIA["disc"], 2 * r, 2 * r, (196, 198, 204))
    art = space((480, 480)).convert("RGB")
    ship(ImageDraw.Draw(art), 140, 300, 3.0, "#FFFFFF", "#FFB23C")
    hole = Image.new("L", art.size, 0)
    ImageDraw.Draw(hole).ellipse([10, 10, 470, 470], fill=255)
    ImageDraw.Draw(hole).ellipse([168, 168, 312, 312], fill=0)
    x0, y0, x1, y1 = reg.box(4.0, 4.0, 2 * r - 4.0, 2 * r - 4.0)
    size = (round(x1 - x0), round(y1 - y0))
    reg.img.paste(art.resize(size, Image.LANCZOS), (round(x0), round(y0)), hole.resize(size, Image.LANCZOS))
    reg.text("ODYSSEY", "ariblk.ttf", 12.0, r, r - 30.0, (255, 214, 70))
    reg.text("GD-ROM", "ariblk.ttf", 6.0, r, r + 36.0, (236, 236, 240))
    reg.circle(r, r, 18.0, (200, 204, 210))
    reg.circle(r, r, L.DISC["hole"], (60, 60, 64))
    return reg


def main(out, kind):
    os.makedirs(out, exist_ok=True)
    tones = dict(case=CASE, lower=shade(CASE, -0.03), gap=(58, 58, 57), wall=(140, 141, 139), skirt=(184, 184, 181),
                 inside=(178, 184, 190), black=(20, 20, 22), rubber=(58, 59, 63), gold=(196, 160, 84),
                 button=BUTTON, lit=(255, 150, 30), cable=(162, 164, 188), vent=(70, 71, 71), line=(104, 104, 102))
    images = {"print": (top(SWIRL[kind]), front(), well()),
              "media": (pad(SWIRL[kind]), vmu(False), vmu(True), disc())}
    for name, regions in images.items():
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
        for reg in regions:
            reg.paste(image)
        if name == "print":
            d = ImageDraw.Draw(image)
            for swatch, (x, y) in L.SWATCHES.items():
                d.rectangle([x - 15, y - 15, x + 15, y + 15], fill=tones[swatch])
        path = os.path.join(out, f"{kind}_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "dreamcast")
