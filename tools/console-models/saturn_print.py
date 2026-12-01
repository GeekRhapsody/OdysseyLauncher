"""The Sega Saturn card's printing (saturn_print.png), for the console theme's model (saturn.py).

One image, laid out as saturn_layout.REGIONS says: the console from above (the lid's planet and SEGA SATURN and its two
sweeps, the groove round the lid, POWER, OPEN, ACCESS and RESET, SEGA at the front left, CARTRIDGE INPUT on the slot's
flap), its front (the ports' band, CONTROL 1 and 2), the pad from above (SEGA SATURN, START, the buttons' letters, the
D-pad's cross), the CD's label (a made-up game, Odyssey), and swatches.

With saturnjp, Saturn (JP)'s white HST-3220 (saturnjp_print.png): its top's moulded lines (the side panels, the curves
down to POWER and RESET, the front band's edge, the flap's well), the lid's seam, the Japanese logo (the striped planet,
SEGA, the magenta crescent that is SATURN's S, ATURN, in Bodoni MT Bold for its serif), its sweep with the smoked
window, its three grips, the grey POWER and RESET with their names, the magenta OPEN, and the grey flap; SEGA on its
front over the ports; and the white pad's SEGA plate, its dark grey D-pad, its A B C (green, yellow, blue), X Y Z (grey)
and START (magenta). Measured from a photograph from straight above (ExcultureJapan's listing) and Evan-Amos's
photographs on Wikimedia Commons (the console set, the pad). Run it with the system Python (Pillow):

    python tools/console-models/saturn_print.py <out folder> [saturn|saturnjp]
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saturn_layout as L  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

CASE = rgb(L.COLOURS["case"])
GREY = (150, 150, 156)
LIGHT = (214, 214, 218)

# Saturn (JP)'s colours, from the photographs.
WHITE = rgb(L.MK2["COLOURS"]["case"])
GROOVE = (186, 188, 186)          # the top's moulded lines
SEAM = (112, 116, 120)            # the lid's gap
BUTTON = (164, 168, 173)          # POWER, RESET, X, Y and Z
MAGENTA = (208, 42, 120)          # OPEN, and the logo's S
ACCENT = (184, 40, 102)           # the pad's START, L and R
FLAP = (150, 156, 163)
INK = (34, 36, 40)                # the logo's letters
DPAD = (88, 92, 97)
ABC = [(24, 150, 104), (240, 198, 44), (38, 92, 200)]   # A green, B yellow, C blue


def shade(colour, k):
    return tuple(max(0, min(255, round(c * (1 + k)))) for c in colour)


def planet(reg, x, y, r, ink):
    """The Saturn's planet: a disc of stripes in a tilted ring."""
    for k in range(7):                                       # the disc's stripes
        dy = -r + (k + 0.5) * 2 * r / 7
        half = math.sqrt(max(0.0, r * r - dy * dy))
        reg.rect_(x - half, y + dy - r / 9, x + half, y + dy + r / 9, ink)
    reg.draw.ellipse(reg.box(x - 1.9 * r, y - 0.55 * r, x + 1.9 * r, y + 0.55 * r), outline=ink,
                     width=reg.width(r * 0.16))


def wordmark(reg, x, y, size, ink):
    """SEGA SATURN, its middle at (x, y)."""
    reg.text("SEGA SATURN", "ariblk.ttf", size, x, y, ink)


def top():
    """The console from above: x across (-WIDTH/2 at the left), y down from the back to the front."""
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, CASE)

    def at(x, y):
        return x + L.WIDTH / 2, L.DEPTH - y

    lid = L.lid_outline(16)
    grown = [(x * 1.06, L.LID["front"] - 6.0 + (y - L.LID["front"]) * 1.03) for x, y in lid]
    reg.draw.line([reg.p(*at(x, y)) for x, y in grown + grown[:1]], fill=shade(CASE, -0.5), width=reg.width(1.2))
    reg.draw.line([reg.p(*at(x, y)) for x, y in lid + lid[:1]], fill=shade(CASE, -0.6), width=reg.width(0.8))
    cy = (L.LID["front"] + L.LID["back"]) / 2
    for k, (x0, x1, dy) in enumerate(((-58.0, 44.0, 12.0), (-10.0, 60.0, -2.0))):   # the lid's two sweeps
        reg.poly([at(x0, cy + dy), at(x1, cy + dy + 6.0), at(x1 + 4.0, cy + dy + 4.0), at(x0 + 6.0, cy + dy - 1.0)],
                 shade(CASE, 0.6 if k == 0 else 0.4))
    planet(reg, *at(0.0, cy + 46.0), 6.0, LIGHT)
    wordmark(reg, *at(0.0, cy - 20.0), 9.0, LIGHT)
    reg.text("SEGA", "ariblk.ttf", 9.0, *at(-108.0, 18.0), LIGHT)
    reg.text("POWER", "arialbd.ttf", 3.2, *at(-62.0, 18.0), GREY)
    reg.text("ACCESS", "arialbd.ttf", 3.2, *at(58.0, 14.0), GREY)
    (px, py, pw, pd) = L.BUTTONS["power"]
    reg.draw.ellipse(reg.box(*at(px - pw / 2, py + pd / 2), *at(px + pw / 2, py - pd / 2)), fill=shade(CASE, 0.3))
    (ox, oy, ow, od) = L.BUTTONS["open"]
    reg.rect_(*at(ox - ow / 2, oy + od / 2), *at(ox + ow / 2, oy - od / 2), shade(CASE, 0.3), r=3.0)
    reg.text("OPEN", "arialbd.ttf", 3.0, *at(ox, oy), GREY)
    (rx, ry, rr) = L.BUTTONS["reset"]
    reg.circle(*at(rx, ry), rr, shade(CASE, 0.3))
    reg.text("RESET", "arialbd.ttf", 2.6, *at(rx, ry), GREY)
    (sx0, sx1), (sy0, sy1) = L.SLOT["x"], L.SLOT["y"]
    reg.rect_(*at(sx0, sy1), *at(sx1, sy0), shade(CASE, -0.4), r=1.5)
    reg.rect_(*at(sx0 + 3.0, sy1 - 3.0), *at(sx1 - 3.0, sy0 + 3.0), shade(CASE, 0.15), r=1.0)
    reg.text("CARTRIDGE INPUT", "arialbd.ttf", 4.0, *at(0.0, (sy0 + sy1) / 2), GREY)
    return reg


def front():
    """The front from in front: x across, z down from the top."""
    reg = Region(L.REGIONS["front"], L.WIDTH, L.HEIGHT, CASE)

    def at(x, z):
        return x + L.WIDTH / 2, L.HEIGHT - z

    (bx0, bx1), _, (bz0, bz1) = L.BAND["x"], L.BAND["y"], L.BAND["z"]
    reg.rect_(*at(bx0, bz1), *at(bx1, bz0), shade(CASE, -0.3))
    (pw, ph), pz = L.PORTS["size"], L.PORTS["z"]
    for k, x in enumerate(L.PORTS["x"]):
        reg.rect_(*at(x - pw / 2, pz + ph / 2), *at(x + pw / 2, pz - ph / 2), (6, 6, 8), r=2.0)
        reg.rect_(*at(x - pw / 2 + 3.0, pz + 1.5), *at(x + pw / 2 - 3.0, pz - 1.5), (90, 90, 96))
        reg.text("CONTROL %d" % (k + 1), "arialbd.ttf", 2.4, *at(x, pz + ph / 2 + 3.2), GREY)
    return reg


def pad():
    """The pad from above: x across (-80 at the left), y down from its top edge (50)."""
    w, h = 160.0, 100.0
    reg = Region(L.REGIONS["pad"], w, h, CASE)

    def at(x, y):
        return x + w / 2, 50.0 - y

    (dx, dy), dr = L.PAD["dpad"]
    reg.circle(*at(dx, dy), dr, shade(CASE, 0.25))
    for ang in (0, 90, 180, 270):                            # the D-pad's cross and its arrows
        a = math.radians(ang)
        tip = (dx + math.cos(a) * dr * 0.78, dy + math.sin(a) * dr * 0.78)
        side = (-math.sin(a) * 2.4, math.cos(a) * 2.4)
        base = (dx + math.cos(a) * dr * 0.56, dy + math.sin(a) * dr * 0.56)
        reg.poly([at(*tip), at(base[0] + side[0], base[1] + side[1]), at(base[0] - side[0], base[1] - side[1])],
                 shade(CASE, 0.8))
    reg.rect_(*at(dx - dr * 0.5, dy + 1.6), *at(dx + dr * 0.5, dy - 1.6), shade(CASE, 0.5))
    reg.rect_(*at(dx - 1.6, dy + dr * 0.5), *at(dx + 1.6, dy - dr * 0.5), shade(CASE, 0.5))
    planet(reg, *at(0.0, 35.0), 2.6, LIGHT)
    wordmark(reg, *at(0.0, 28.0), 4.2, LIGHT)
    (sx, sy), (sw, sh) = L.PAD["start"]
    reg.draw.ellipse(reg.box(*at(sx - sw / 2, sy + sh / 2), *at(sx + sw / 2, sy - sh / 2)), fill=shade(CASE, 0.35))
    reg.text("START", "arialbd.ttf", 3.0, *at(sx, sy + sh / 2 + 3.0), GREY)
    for letters, points, r in (("ABC", L.PAD["abc"], L.PAD["abc_r"]), ("XYZ", L.PAD["xyz"], L.PAD["xyz_r"])):
        for c, (x, y) in zip(letters, points):
            reg.circle(*at(x, y), r, shade(CASE, 0.2))
            reg.text(c, "arialbd.ttf", r * 0.9, *at(x, y), shade(CASE, 1.4))
    return reg


def top_jp():
    """Saturn (JP)'s top from above, as top() but the HST-3220's (L.use("saturnjp") first)."""
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, WHITE)

    def at(x, y):
        return x + L.WIDTH / 2, L.DEPTH - y

    def line(points, fill=GROOVE, width=0.7):
        reg.line([at(x, y) for x, y in points], fill, width)

    for s in (-1, 1):
        line([(s * 130, 177), (s * 106, 177), (s * 104, 120), (s * 101, 62), (s * 96, 45), (s * 88, 31), (s * 80, 24)])
        line([(s * 130, 46), (s * 100, 46)])                                   # the side panel's front edge
        line([(s * 80, 32), (s * 72, 34.5), (s * 64, 31), (s * 60, 25)])       # over POWER and RESET
        line([(s * 60, 25), (s * 56, 18), (s * 48, 15), (s * 16, 14)])         # the front band's edge
        line([(s * 79, 228), (s * 72, 205), (s * 66, 187)])                    # the flap's well
    lid = L.lid_outline(24)
    line(lid + lid[:1], SEAM, 0.9)
    for x0 in (-6.0, 0.0, 6.0):                                                # the lid's grips
        line([(x0 - 1.8, 37.6), (x0 + 1.8, 42.4)], (170, 172, 170), 0.9)

    upper = [(-62, 102), (-45, 103.8), (-30, 105.4), (-15, 106.6), (0, 107.6), (15, 108.5), (28, 109.0), (42, 108.6),
             (55, 107.0), (64, 105.0), (70, 103.0)]
    lower = [(60, 101.4), (45, 99.8), (30, 98.8), (15, 98.2), (0, 98.0), (-15, 98.4), (-30, 99.3), (-45, 100.4)]
    reg.poly([at(x, y) for x, y in upper + lower], shade(WHITE, 0.6))         # the sweep, catching the light
    line(lower + [(-62, 102)], GROOVE, 0.5)
    window = [(2, 98.0), (8, 99.6), (14, 101.8), (20, 104.6), (25, 107.4)] + upper[6:] + lower[:4]
    reg.poly([at(x, y) for x, y in window], (58, 64, 72))                      # its smoked window
    line([(14, 103.0), (30, 106.6), (50, 106.0), (62, 104.0)], (96, 104, 114), 0.6)

    planet(reg, *at(-27.0, 139.5), 3.0, (120, 124, 130))                        # the logo
    reg.text("SEGA", "BOD_B.TTF", 7.0, *at(-1.5, 139.6), INK, anchor="rm")
    reg.text("ATURN", "BOD_B.TTF", 7.0, *at(3.6, 139.6), INK, anchor="lm")
    tilt = math.radians(14.0)
    crescent = ([(-2.2 * math.cos(a), 7.0 * math.sin(a)) for a in [math.radians(-90 + 6 * k) for k in range(31)]]
                + [(-0.6 * math.cos(a), 7.0 * math.sin(a)) for a in [math.radians(90 - 6 * k) for k in range(31)]])
    reg.poly([at(1.6 + x * math.cos(tilt) + y * math.sin(tilt), 140.0 - x * math.sin(tilt) + y * math.cos(tilt))
              for x, y in crescent], MAGENTA)

    (px, py, pw, _), (rx, ry, rr) = L.BUTTONS["power"], L.BUTTONS["reset"]
    for name, x, y, r in (("POWER", px, py, pw / 2), ("RESET", rx, ry, rr)):
        reg.circle(*at(x, y), r, shade(BUTTON, -0.12))
        reg.circle(*at(x, y), r - 0.8, BUTTON)
        reg.text(name, "arialbd.ttf", 2.4, *at(x, y), shade(BUTTON, 0.35))
    (ox, oy, ow, od) = L.BUTTONS["open"]
    reg.rect_(*at(ox - ow / 2, oy + od / 2), *at(ox + ow / 2, oy - od / 2), MAGENTA, r=2.5)
    reg.text("OPEN", "arialbd.ttf", 3.0, *at(ox, oy), shade(MAGENTA, -0.28))
    reg.circle(*at(*L.BUTTONS["access"]), 2.3, SEAM)                         # round the light

    (sx0, sx1), (sy0, sy1) = L.SLOT["x"], L.SLOT["y"]
    reg.rect_(*at(sx0, sy1), *at(sx1, sy0), shade(FLAP, -0.25), r=1.5)
    reg.rect_(*at(sx0 + 1.0, sy1 - 1.0), *at(sx1 - 1.0, sy0 + 1.0), FLAP, r=1.0)
    reg.rect_(*at(-36.0, 211.0), *at(38.0, 202.5), shade(FLAP, 0.12), r=1.0)
    reg.text("CARTRIDGE INPUT", "arialbd.ttf", 3.0, *at(1.0, 206.8), shade(FLAP, -0.3))
    return reg


def front_jp():
    """Saturn (JP)'s front from in front: SEGA over the ports' band, the ports and their names."""
    reg = Region(L.REGIONS["front"], L.WIDTH, L.HEIGHT, WHITE)

    def at(x, z):
        return x + L.WIDTH / 2, L.HEIGHT - z

    (bx0, bx1), _, (bz0, bz1) = L.BAND["x"], L.BAND["y"], L.BAND["z"]
    reg.rect_(*at(bx0, bz1), *at(bx1, bz0), shade(WHITE, -0.1))
    (pw, ph), pz = L.PORTS["size"], L.PORTS["z"]
    for k, x in enumerate(L.PORTS["x"]):
        reg.rect_(*at(x - pw / 2, pz + ph / 2), *at(x + pw / 2, pz - ph / 2), (30, 30, 32), r=2.0)
        reg.rect_(*at(x - pw / 2 + 3.0, pz + 1.5), *at(x + pw / 2 - 3.0, pz - 1.5), (176, 150, 90))
        reg.text("CONTROL %d" % (k + 1), "arialbd.ttf", 2.4, *at(x, pz + ph / 2 + 3.2), GREY)
    reg.text("SEGA", "ariblk.ttf", 7.0, *at(sum(L.PORTS["x"]) / 2, 42.0), (138, 144, 151))
    return reg


def pad_jp():
    """Saturn (JP)'s white pad from above, as pad() but SEGA on its plate and its buttons in their colours."""
    w, h = 160.0, 100.0
    reg = Region(L.REGIONS["pad"], w, h, WHITE)

    def at(x, y):
        return x + w / 2, 50.0 - y

    (dx, dy), dr = L.PAD["dpad"]
    reg.circle(*at(dx, dy), dr, DPAD)
    arm = shade(DPAD, 0.12)
    reg.rect_(*at(dx - dr * 0.8, dy + 4.2), *at(dx + dr * 0.8, dy - 4.2), arm, r=1.5)
    reg.rect_(*at(dx - 4.2, dy + dr * 0.8), *at(dx + 4.2, dy - dr * 0.8), arm, r=1.5)
    for ang in (0, 90, 180, 270):                            # the arrows at the cross's ends
        a = math.radians(ang)
        tip = (dx + math.cos(a) * dr * 0.74, dy + math.sin(a) * dr * 0.74)
        side = (-math.sin(a) * 1.4, math.cos(a) * 1.4)
        base = (dx + math.cos(a) * dr * 0.6, dy + math.sin(a) * dr * 0.6)
        reg.poly([at(*tip), at(base[0] + side[0], base[1] + side[1]), at(base[0] - side[0], base[1] - side[1])],
                 shade(DPAD, 0.35))
    reg.circle(*at(dx, dy), 2.2, shade(DPAD, -0.15))
    reg.rect_(*at(-17.0, 34.0), *at(17.0, 24.0), shade(WHITE, 0.5), r=2.0, outline=shade(WHITE, -0.12), width=0.5)
    reg.text("SEGA", "ariblk.ttf", 6.2, *at(0.0, 29.0), (62, 68, 80))
    (sx, sy), (sw, sh) = L.PAD["start"]
    reg.draw.ellipse(reg.box(*at(sx - sw / 2, sy + sh / 2), *at(sx + sw / 2, sy - sh / 2)), fill=ACCENT)
    reg.text("START", "arialbd.ttf", 2.6, *at(sx, sy + sh / 2 + 3.0), (150, 154, 160))
    for letters, points, r, colours in (("ABC", L.PAD["abc"], L.PAD["abc_r"], ABC),
                                        ("XYZ", L.PAD["xyz"], L.PAD["xyz_r"], [BUTTON] * 3)):
        for c, (x, y), fill in zip(letters, points, colours):
            reg.circle(*at(x, y), r, fill)
            reg.text(c, "arialbd.ttf", r * 0.9, *at(x, y), shade(fill, -0.25))
    return reg


def disc():
    """The CD's label side: the silver rim, the label (a made-up game, Odyssey), the clear hub."""
    r = L.DISC["r"]
    reg = Region(L.REGIONS["disc"], 2 * r, 2 * r, CASE)
    reg.circle(r, r, r, (196, 198, 204))
    art = space((480, 480)).convert("RGB")
    ship(ImageDraw.Draw(art), 140, 300, 3.0, "#FFFFFF", "#FFB23C")
    mask = Image.new("L", art.size, 0)
    ImageDraw.Draw(mask).ellipse([10, 10, 470, 470], fill=255)
    ImageDraw.Draw(mask).ellipse([168, 168, 312, 312], fill=0)
    x0, y0, x1, y1 = reg.box(4.0, 4.0, 2 * r - 4.0, 2 * r - 4.0)
    size = (round(x1 - x0), round(y1 - y0))
    reg.img.paste(art.resize(size, Image.LANCZOS), (round(x0), round(y0)), mask.resize(size, Image.LANCZOS))
    reg.text("ODYSSEY", "ariblk.ttf", 12.0, r, r - 30.0, (255, 214, 70))
    wordmark(reg, r, r + 36.0, 6.0, (236, 236, 240))
    reg.circle(r, r, 18.0, (200, 204, 210))
    reg.circle(r, r, L.DISC["hole"], CASE)
    return reg


def main(out, kind):
    L.use(kind)
    os.makedirs(out, exist_ok=True)
    if kind == "saturnjp":
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), WHITE)
        regions = (top_jp(), front_jp(), pad_jp(), disc())
        colours = dict(case=WHITE, dark=(40, 42, 44), button=BUTTON, lit=(80, 240, 110), off=(52, 55, 56),
                       disc=(196, 198, 204), pad=WHITE, cable=(82, 86, 90), accent=ACCENT, a=ABC[0], b=ABC[1],
                       c=ABC[2], dpad=DPAD, plug=(140, 144, 142))
    else:
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
        regions = (top(), front(), pad(), disc())
        colours = dict(case=CASE, dark=(4, 4, 6), button=shade(CASE, 0.3), lit=(255, 70, 40), off=(40, 14, 12),
                       disc=(196, 198, 204), pad=shade(CASE, 0.1), cable=(20, 20, 22))
    for reg in regions:
        reg.paste(image)
    d = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 12, y - 12, x + 11, y + 11], fill=colours[name])
    path = os.path.join(out, f"{kind}_print.png")
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "saturn")
