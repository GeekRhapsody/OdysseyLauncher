"""The Super Nintendo's printing, for the console theme's model (tools/console-models/snes.py).

Draws its atlas, its regions as snes_layout.py places them, each in millimetres as the model's planar UVs map it: the
top seen from above (the deck and its groove, the front cover's and the back strip's grooves, the slot's recess and its
two dust flaps with the reminder across them, POWER's well with ON and OFF beside it, EJECT, RESET, the coloured dots,
the name and the power light's slot); the controller ports' plate seen from in front (the 1 and the 2 in their rings,
the sockets' connectors); POWER's slider's top; the connectors' panel in the back's bay, seen from behind; the
cartridge's label (a made-up game, Odyssey, under the console's name); the Satellaview's front panel and its memory
pack's face; and the swatches small parts take their colour from. Run it with the system Python (Pillow):

    python tools/console-models/snes_print.py <kind> <out folder>

It writes <kind>_print.png there (snes, sfc, satellaview).
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snes_layout as L  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

INK = (52, 54, 60)
GROOVE = 0.55                     # the grooves round the covers, in millimetres
DOTS = [((0, 92, 190), 0, -1, 1.0), ((214, 38, 44), 1, 0, 0.8), ((244, 198, 0), 0, 1, 1.0), ((0, 160, 72), -1, 0, 0.8)]


def top_point(x, y):
    """A point of the top (x from the middle, y back from the front) in the top region's millimetres."""
    return x + L.WIDTH / 2, L.DEPTH - y


def top_rect(reg, x, y, fill, r=0.0, outline=None, width=0.0):
    """A rectangle of the top, its x and y ranges in the model's millimetres."""
    (a, b), (c, e) = top_point(x[0], y[1]), top_point(x[1], y[0])
    reg.rect_(a, b, c, e, fill, r=r, outline=outline, width=width)


def nintendo(reg, x, y, size, colour, background):
    """Nintendo's name in its rounded box, size tall, its left edge's middle at (x, y)."""
    font = ImageFont.truetype(FONTS + "arialbd.ttf", max(1, round(size * 0.62 * reg.sx)))
    width = font.getlength("Nintendo") / reg.sx + size * 0.7
    reg.rect_(x, y - size / 2, x + width, y + size / 2, colour, r=size / 2)
    reg.rect_(x + 0.35, y - size / 2 + 0.35, x + width - 0.35, y + size / 2 - 0.35, background, r=size / 2 - 0.35)
    reg.draw.text(reg.p(x + width / 2, y), "Nintendo", font=font, fill=colour, anchor="mm")


def dots(reg, x, y, r, rim):
    """The four coloured dots on their light disc, as the controller's buttons lie."""
    reg.circle(x, y, r + 0.4, rim)
    reg.circle(x, y, r, (214, 214, 218))
    for colour, dx, dy, round_ in DOTS:
        rx, ry = r * 0.3, r * 0.3 * round_ if dy else r * 0.22
        reg.draw.ellipse(reg.box(x + dx * r * 0.42 - rx, y + dy * r * 0.36 - ry, x + dx * r * 0.42 + rx,
                                 y + dy * r * 0.36 + ry), fill=colour)


def top(k):
    case, deck = rgb(k["case"]), rgb(k["deck"])
    groove = shade(deck, -0.35)
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, case)
    # The covers set in the top shell, each with its groove: the front cover (the top shell round its sides and front),
    # the back strip's ends, and the deck over both.
    fc = L.FRONT_COVER
    top_rect(reg, (-fc["x"], fc["x"]), fc["y"], case, r=fc["r"], outline=shade(case, -0.3), width=GROOVE)
    for x in (-fc["x"], fc["x"]):
        reg.line([top_point(x, L.DECK["y"][1]), top_point(x, L.DEPTH)], shade(case, -0.3), GROOVE)
    d = L.DECK
    top_rect(reg, (-d["x"], d["x"]), d["y"], deck, r=d["r"], outline=groove, width=GROOVE)
    slot(reg, k, deck)
    buttons(reg, k, deck)
    dots(reg, *top_point(L.DOTS[0], L.DOTS[1]), L.DOTS[2], shade(deck, -0.25))
    front_cover(reg, k, case)
    return reg


def slot(reg, k, deck):
    """The slot's recess round its two dust flaps, the reminder across the back one, the marks at their ends."""
    s = L.SLOT
    (y0, y1), half = s["y"], s["x"]
    top_rect(reg, (-half - 1.6, half + 1.6), (y0 - 1.6, y1 + 1.6), shade(deck, -0.18), r=s["r"] + 1.6)
    flap = rgb(L.COLOURS["flap"])
    top_rect(reg, (-half, half), (y0, y1), flap, r=s["r"])
    middle = (y0 + y1) / 2
    top_rect(reg, (-half, half), (middle - 0.25, middle + 0.25), shade(flap, -0.45))
    x, y = top_point(0.0, middle + 5.5)
    reg.text(k["slot_text"], "arialbd.ttf", 2.1, x, y, shade(flap, 0.45))
    cx, cy = top_point(0.0, middle + 1.6)
    reg.line([(cx - 2.2, cy - 1.0), (cx, cy + 0.6), (cx + 2.2, cy - 1.0)], shade(flap, 0.35), 0.35)
    for x, y in ((-half + 6.0, y0 + 3.0), (half - 6.0, y1 - 3.0)):
        a, b = top_point(x, y)
        reg.line([(a - 1.0, b + 3.6), (a + 1.0, b - 3.6)], shade(flap, -0.4), 0.7)


def buttons(reg, k, deck):
    """POWER's well (its slider's own top is drawn apart) with ON and OFF, EJECT's top, RESET's button."""
    p = L.POWER
    (x0, x1), (y0, y1), r = p["frame"]
    rim = p["rim"]
    top_rect(reg, (x0 + rim, x1 - rim), (y0 + rim, y1 - rim), (58, 58, 62), r=r - rim)
    for label, y in (("ON", 84.0), ("OFF", 78.5)):
        a, b = top_point(x0 - 5.6, y)
        reg.text(label, "arial.ttf", 2.2, a, b, shade(deck, -0.3), anchor="rm")
        reg.circle(*top_point(x0 - 3.4, y), 0.6, outline=shade(deck, -0.3), width=0.25)
    e = L.EJECT
    eject = rgb(L.COLOURS["eject"])
    top_rect(reg, e["x"], e["y"], eject, r=e["r"])
    reg.text("EJECT", "arial.ttf", 3.2, *top_point(0.0, 66.0), shade(eject, 0.2))
    rs = L.RESET
    (x0, x1), (y0, y1), r = rs["frame"]
    gap = rs["rim"] + 0.4
    button = rgb(L.COLOURS["button"])
    top_rect(reg, (x0 + gap, x1 - gap), (y0 + gap, y1 - gap), button, r=r - gap)
    reg.text("RESET", "arialbd.ttf", 3.0, *top_point((x0 + x1) / 2, y0 + gap + 4.0), (236, 236, 238))


def front_cover(reg, k, case):
    """The name, and the power light's slot with POWER over it."""
    x, y = top_point(-62.0, 30.0)
    if k["boxed"]:
        nintendo(reg, x, y - 4.0, 5.0, INK, case)
    for line, size, dy in k["name"]:
        reg.text(line, "arialbi.ttf", size, x, y + dy, INK, anchor="lm")
    lx, ly, length, width = L.LED
    a, b = top_point(lx, ly)
    reg.text("POWER", "arial.ttf", 1.8, a, b - 4.2, shade(case, -0.3))
    reg.rect_(a - length / 2, b - width / 2, a + length / 2, b + width / 2, (70, 40, 40), r=width / 2)


def ports(k):
    """The ports' plate, seen from in front: the 1 and the 2 in their rings by its ends, and in each socket the
    connector's face: its pins in two groups, the gap round it dark."""
    p = L.PORTS
    (z0, z1), half = p["z"], p["x"]
    case = rgb(k["case"])
    reg = Region(L.REGIONS["ports"], 2 * half, z1 - z0, shade(case, -0.03))
    half_s, zc, half_h, (left, right), _ = p["socket"]
    b = z1 - zc
    for n, sx in enumerate(p["sockets"]):
        a = sx + half
        reg.rect_(a - half_s, b - half_h, a + half_s, b + half_h, (60, 60, 64), r=left)
        reg.rect_(a + half_s - 2 * right, b - half_h, a + half_s, b + half_h, (60, 60, 64), r=right)
        reg.rect_(a - half_s + 1.2, b - half_h + 1.4, a + half_s - 2.4, b + half_h - 1.4, rgb(L.COLOURS["socket"]), r=1.0)
        for j in range(7):
            reg.circle(a - half_s + 4.4 + j * 4.15 + (1.0 if j > 3 else 0.0), b, 1.15, (52, 52, 56))
        reg.rect_(a - half_s + 20.5, b - half_h + 1.4, a - half_s + 21.1, b + half_h - 1.4, (96, 96, 100))
        for sign in (-1, 1):
            nx = (half + sign * p["numbers"])
            if (sign < 0) == (n == 0):
                reg.circle(nx, b, 4.2, outline=shade(case, -0.2), width=0.35)
                reg.text(str(n + 1), "arialbd.ttf", 4.6, nx, b, shade(case, -0.2))
    return reg


def slider(k):
    """POWER's slider's top: its plate, POWER in white along its front."""
    (x0, x1), (y0, y1), _ = L.POWER["slider"]
    reg = Region(L.REGIONS["slider"], x1 - x0, y1 - y0, rgb(L.COLOURS["button"]))
    reg.text("POWER", "arialbd.ttf", 3.2, (x1 - x0) / 2, (y1 - y0) - 3.0, (236, 236, 238))
    return reg


def bay(k):
    """The connectors' panel in the back's bay, seen from behind (the bay's right end, x = 8, on the left): MULTI OUT,
    RF OUT, the CH1-CH2 switch and DC IN, each named under it."""
    (x0, x1), h = L.BAY["x"], L.BAY["z"]
    case = rgb(k["case"])
    reg = Region(L.REGIONS["bay"], x1 - x0, h, shade(case, -0.12))
    hole, ink = (34, 34, 38), shade(case, -0.45)
    reg.rect_(4.0, 11.0, 24.0, 17.5, hole, r=1.2)
    reg.rect_(5.2, 12.2, 22.8, 16.3, (90, 90, 96), r=0.8)
    reg.circle(36.0, 14.0, 3.6, (150, 140, 110))
    reg.circle(36.0, 14.0, 1.6, hole)
    reg.rect_(46.0, 11.5, 53.0, 16.5, hole, r=0.8)
    reg.rect_(48.5, 12.0, 51.0, 16.0, (150, 150, 156))
    reg.circle(68.0, 14.0, 4.0, hole)
    reg.circle(68.0, 14.0, 1.2, (150, 140, 110))
    for name, x in (("MULTI OUT", 14.0), ("RF OUT", 36.0), ("CH1  CH2", 49.5), ("DC IN", 68.0)):
        reg.text(name, "arial.ttf", 2.2, x, 21.5, ink)
    return reg


def label(k):
    """The cartridge's label, wider than tall: the console's name across its top band, Odyssey's art under it."""
    lw, lh, _ = L.CART["label"]
    reg = Region(L.REGIONS["label"], lw, lh, (230, 230, 232))
    art = space((1400, 420))
    d = ImageDraw.Draw(art)
    ship(d, 1040, 250, 2.6, "#FFFFFF", "#FFB23C")
    d.text((520, 210), "ODYSSEY", font=ImageFont.truetype(FONTS + "ariblk.ttf", 150), fill="#FFE45C", anchor="mm",
           stroke_width=7, stroke_fill="#5A1A08")
    x0, y0, x1, y1 = reg.box(2.0, 8.5, lw - 2.0, lh - 2.0)
    reg.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    reg.rect_(0.0, 0.0, lw, 7.5, (64, 64, 70))
    dots(reg, 5.5, 3.75, 2.9, (64, 64, 70))
    reg.text(k["label"], "arialbi.ttf", 3.6, 11.0, 3.75, (240, 240, 242), anchor="lm")
    return reg


def receiver(k):
    """The Satellaview's front panel, seen from in front: its emblem and name on the left, ACCESS and POWER in their
    dimples on the right, POWER lit."""
    (x0, x1), (z0, z1), _, _ = L.RECEIVER["panel"]
    case = rgb(k["case"])
    reg = Region(L.REGIONS["receiver"], x1 - x0, z1 - z0, shade(case, 0.04))
    ex, ez = 9.0, (z1 - z0) / 2 - 1.0
    reg.rect_(ex - 3.4, ez - 3.4, ex + 3.4, ez + 3.4, (40, 40, 46), r=0.6)
    dots(reg, ex, ez, 2.6, (40, 40, 46))
    reg.text("Nintendo", "arialbd.ttf", 3.6, ex + 6.0, ez - 2.6, INK, anchor="lm")
    reg.text("Satellaview", "arialbd.ttf", 6.0, ex + 6.0, ez + 3.0, INK, anchor="lm")
    for name, (x, z) in L.RECEIVER["lights"].items():
        a, b = x - x0, z1 - z
        reg.circle(a, b, 6.4, shade(case, 0.08))
        reg.circle(a + 0.6, b + 0.6, 6.0, shade(case, -0.06))
        reg.circle(a, b, 5.6, shade(case, 0.02))
        reg.text(name.upper(), "arial.ttf", 1.6, a, b - 4.2, shade(case, -0.35))
        lit = name == "power"
        reg.rect_(a - 0.9, b - 1.0, a + 0.9, b + 5.0, (255, 90, 50) if lit else (60, 54, 52), r=0.9)
        reg.line([(a, b + 5.0), (a, z1 - z0)], shade(case, -0.25), 0.25)
    return reg


def memory_pack(k):
    """The memory pack's face: its grey shell and its small label."""
    w, h = L.MEMORY_PACK["width"], L.MEMORY_PACK["height"]
    reg = Region(L.REGIONS["pack"], w, h, (120, 120, 126))
    reg.rect_(8.0, 3.0, w - 8.0, h - 7.0, (236, 236, 238), r=1.0)
    dots(reg, 13.0, (h - 4.0) / 2, 2.2, (120, 120, 126))
    reg.text("8M MEMORY PACK", "arialbd.ttf", 2.6, w / 2 + 3.0, (h - 4.0) / 2, INK)
    return reg


def main(kind, out):
    k = dict(L.KINDS[kind], **TEXTS[kind])
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), rgb(k["case"]))
    regions = (top(k), ports(k), slider(k), bay(k), label(k))
    regions += (receiver(k), memory_pack(k)) if kind == "satellaview" else ()
    for reg in regions:
        reg.paste(image)
    d = ImageDraw.Draw(image)
    for name, colour in (("led", (255, 52, 40)), ("dark", rgb(L.COLOURS["dark"])), ("flap", rgb(L.COLOURS["flap"])),
                         ("access", (90, 255, 110)), ("eject", rgb(L.COLOURS["eject"])),
                         ("button", rgb(L.COLOURS["button"])), ("socket", rgb(L.COLOURS["socket"])),
                         ("frame", rgb(k["case"]))):
        x, y = L.SWATCHES[name]
        d.rectangle([x - 12, y - 12, x + 11, y + 11], fill=colour)
    path = os.path.join(out, f"{kind}_print.png")
    image.save(path, optimize=True)
    print(path)


# Each kind's words: the name on the front cover (line, size, offset), the slot's reminder, the label's band, and whether
# Nintendo's name sits in its box.
TEXTS = {
    "snes": dict(name=[("SUPER NINTENDO", 7.0, 3.5), ("ENTERTAINMENT SYSTEM", 3.0, 8.8)], slot_text="PAL VERSION",
                 label="SUPER NINTENDO", boxed=True),
    "sfc": dict(name=[("Nintendo", 7.0, -4.0), ("SUPER Famicom", 6.0, 3.5)],
                slot_text="USE CASSETTE WITH SUPER Famicom MARK ONLY", label="SUPER Famicom", boxed=False),
    "satellaview": dict(name=[("Nintendo", 7.0, -4.0), ("SUPER Famicom", 6.0, 3.5)],
                        slot_text="USE CASSETTE WITH SUPER Famicom MARK ONLY", label="SUPER Famicom", boxed=False),
}

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
