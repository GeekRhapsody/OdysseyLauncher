"""The Super Nintendo's and Super Famicom's printing, for the console theme's models (snes.py, snes_pad.py, and sgb.py and
sufami.py, whose console is snes.py's).

Two images, laid out as snes_layout.REGIONS and PARTS say, each region in millimetres as the model's planar UVs map it.
<kind>_print.png, the console's: the top seen from above (the deck and its groove, the front cover's and the back strip's
grooves, the slot's recess and its dust cover, POWER's well with ON and OFF beside it, EJECT, RESET, the coloured mark,
the name and the power light's slot); the controller ports' plate seen from in front (the 1 and the 2 in their rings, the
connectors' pins); POWER's slider's top; the connectors' panel in the back's bay, seen from behind; the cartridge's label (a
made-up game, Odyssey, under the console's name); the Satellaview's front panel and its memory pack's face; and swatches.
<kind>_pad.png, the controller's: its face, its cross, the panel in its back, its plug's top, and swatches.

The lettering is the real one: SUPER NINTENDO ENTERTAINMENT SYSTEM is snes_logo.svg, Satellaview satellaview_logo.svg and
Nintendo's name in its frame nintendo_logo.svg (Wikimedia Commons, public domain as text logos); the Super Famicom's name,
the legends, the four-petalled mark and the controllers' letters are snes_lettering.svg, traced from public domain
photographs. The small words no photograph shows well enough to trace (ON, OFF, the back's, PAL VERSION) are set in the same
letters (written). Run it with the system Python (Pillow) and ImageMagick (the logos):

    python tools/console-models/snes_print.py <kind> <out folder>
"""

import functools
import math
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import snes_layout as L  # noqa: E402
from n64_print import coverage  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402
from xbox360_print import drawn, stamped  # noqa: E402

GROOVE = 0.5                      # the grooves round the covers, in millimetres
WHITE = (226, 226, 228)           # the legends' white
PETALS = ((112, 196, 78), (40, 96, 196), (240, 204, 52), (206, 44, 36))      # left, top, bottom, right
PAD = (202, 202, 204)
PAD_TONES = dict(pad=PAD, well=(120, 120, 122), dark=(24, 24, 26), rubber=(84, 84, 86), seam=(96, 96, 98), shoulder=(190, 190, 192),
                 cable=(40, 40, 42), plug=(66, 66, 68), x=(48, 92, 184), y=(48, 150, 92), a=(200, 52, 48), b=(236, 190, 44))

# Each kind's own: the inks of its name and of its controller's, and the reminder on the slot's cover.
OWN = {"snes": dict(ink=(50, 56, 60), pad_ink=(86, 88, 94), european=True), "sfc": dict(ink=(66, 70, 78), pad_ink=(124, 124, 126), european=False)}
OWN["satellaview"] = OWN["sfc"]


# ---- Lettering -------------------------------------------------------------------------------------------------------

@functools.cache
def traced(name):
    """One of snes_lettering.svg's words: its loops, in millimetres (y away from the player)."""
    with open(os.path.join(HERE, "snes_lettering.svg"), encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in loop.split())]
            for loop in path.replace("M", "").split("z") if loop.strip()]


def bounds(loops):
    xs, ys = [x for loop in loops for x, _ in loop], [y for loop in loops for _, y in loop]
    return min(xs), max(xs), min(ys), max(ys)


def fitted(loops, x0, x1, y0, y1):
    """Loops scaled into a box, y still away from the player."""
    a, b, c, d = bounds(loops)
    return [[(x0 + (x - a) / (b - a) * (x1 - x0), y0 + (y - c) / (d - c) * (y1 - y0)) for x, y in loop] for loop in loops]


def ink(reg, loops, at, colour, move=(0.0, 0.0), whole=False):
    """Draws loops, a loop inside another its hole (or, whole, all of them filled): at(x, y) places a point in the region,
    move shifts it there."""
    points = [[reg.p(a + move[0], b + move[1]) for a, b in (at(*p) for p in loop)] for loop in loops]
    x0, y0 = (int(min(p[i] for loop in points for p in loop)) - 1 for i in (0, 1))
    size = tuple(int(max(p[i] for loop in points for p in loop)) + 2 - o for i, o in ((0, x0), (1, y0)))
    drawn_ = Image.new("1", size, 0)
    for loop in points:
        one = Image.new("1", size, 0)
        ImageDraw.Draw(one).polygon([(x - x0, y - y0) for x, y in loop], fill=1)
        drawn_ = ImageChops.logical_or(drawn_, one) if whole else ImageChops.logical_xor(drawn_, one)
    reg.img.paste(Image.new("RGBA", size, colour + (255,)), (x0, y0), drawn_.convert("L"))


def moulded(reg, loops, at, base, lift=0.16, whole=False):
    """Letters standing out of the plastic: the light on their upper edges, the shade under their lower ones."""
    ink(reg, loops, at, shade(base, -0.22), (0.4 * lift, lift), whole)
    ink(reg, loops, at, shade(base, 0.35), (-0.4 * lift, -lift), whole)
    ink(reg, loops, at, shade(base, 0.03), whole=whole)


@functools.cache
def letters():
    """The letters of the traced legends, each its loops: a word's loops that overlap across are one letter."""
    found = {}
    for name, word in (("cassette", "USECASSETTEWITHSUPERFaMICOMMARKON "), ("pad-select", "SELECT"), ("reset", "RESET"),
                       ("power", "POWER")):
        groups = []
        for loop in sorted(traced(name), key=lambda one: min(x for x, _ in one)):
            x0, x1 = min(x for x, _ in loop), max(x for x, _ in loop)
            if groups and x0 < groups[-1][0] - 0.05:
                groups[-1] = (max(groups[-1][0], x1), groups[-1][1] + [loop])
            else:
                groups.append((x1, [loop]))
        if len(groups) != len(word):
            raise ValueError(f"{name}: {len(groups)} letters, not {len(word)}")
        found.update({c: loops for c, (_, loops) in zip(word, groups)})
    found["Y"] = traced("y")                                 # LY of ONLY touch, so they are left out
    return found


def bar(points, wide):
    """A stroke through points as loops, its ends square: for the letters no traced word has."""
    loops = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        k = wide / 2 / math.hypot(x1 - x0, y1 - y0)
        dx, dy = (x1 - x0) * k, (y1 - y0) * k
        loops.append([(x0 - dx - dy, y0 - dy + dx), (x1 + dx - dy, y1 + dy + dx), (x1 + dx + dy, y1 + dy - dx), (x0 - dx + dy, y0 - dy - dx)])
    return loops


STROKES = {"D": [(0.1, 0.1), (0.1, 0.9), (0.95, 0.9), (1.25, 0.65), (1.25, 0.35), (0.95, 0.1), (0.1, 0.1)], "V": [(0.05, 0.95), (0.65, 0.1), (1.25, 0.95)],
           "1": [(0.1, 0.9), (0.45, 0.9), (0.45, 0.05)], "2": [(0.05, 0.9), (0.95, 0.9), (0.95, 0.5), (0.05, 0.5), (0.05, 0.1), (0.95, 0.1)],
           "-": [(0.1, 0.5), (0.5, 0.5)]}


def written(text, high, gap=0.22):
    """A word in the console's letters, high tall, from x = 0: each letter's loops, and whether to draw them whole (a letter
    of strokes, which overlap). And how wide it is."""
    out, x = [], 0.0
    for c in text:
        if c == " ":
            x += 0.6 * high
            continue
        if c in STROKES:
            loops = bar([(a * high, b * high) for a, b in STROKES[c]], 0.21 * high)
        else:
            a, _, low, top = bounds(letters()[c])
            loops = [[((px - a) * high / (top - low), (py - low) * high / (top - low)) for px, py in loop] for loop in letters()[c]]
        loops = [[(px + x, py) for px, py in loop] for loop in loops]
        out.append((loops, c in STROKES))
        x = bounds(loops)[1] + gap * high
    return out, x - gap * high


def write(reg, text, high, middle, colour=None, base=None):
    """A written word about its middle (across, down): in colour, or moulded in base."""
    parts, wide = written(text, high)
    at = lambda x, y: (middle[0] - wide / 2 + x, middle[1] + high / 2 - y)  # noqa: E731
    for loops, whole in parts:
        if colour:
            ink(reg, loops, at, colour, whole=whole)
        else:
            moulded(reg, loops, at, base, 0.12, whole)


def petals(reg, box, at, colours):
    """The four-petalled mark in a box (x0, x1, y0, y1): each petal its colour, left, top, bottom, right."""
    loops = fitted(traced("mark"), *box)
    middle = lambda loop: [sum(p[i] for p in loop) / len(loop) for i in (0, 1)]  # noqa: E731
    left, *_, right = sorted(loops, key=lambda loop: middle(loop)[0])
    bottom, top = sorted((loop for loop in loops if loop is not left and loop is not right), key=lambda loop: middle(loop)[1])
    for loop, colour in zip((left, top, bottom, right), colours):
        ink(reg, [loop], at, colour)


def logo(reg, svg, box, colour):
    """A logo in a box of the region (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    shape = coverage(svg, "G", 900) if svg == "nintendo_logo.svg" else drawn(svg, 500)
    stamped(reg, shape.crop(shape.getbbox()), ((x0 + x1) / 2, (y0 + y1) / 2), (x1 - x0, y1 - y0), colour)


# ---- The console's top -------------------------------------------------------------------------------------------------

def top_point(x, y):
    """A point of the top (x from the middle, y back from the front) in the top region's millimetres."""
    return x + L.WIDTH / 2, L.DEPTH - y


def top_rect(reg, x, y, fill, r=0.0, outline=None, width=0.0):
    """A rectangle of the top, its x and y ranges in the model's millimetres."""
    (a, b), (c, e) = top_point(x[0], y[1]), top_point(x[1], y[0])
    reg.rect_(a, b, c, e, fill, r=r, outline=outline, width=width)


def top(k):
    case, deck = rgb(k["case"]), rgb(k["deck"])
    groove = shade(deck, -0.4)
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, case)
    # The covers set in the top shell, each with its groove: the front cover (the top shell round its sides and front),
    # the back strip's ends, and the deck over both.
    fc = L.FRONT_COVER
    top_rect(reg, (-fc["x"], fc["x"]), fc["y"], case, r=fc["r"], outline=shade(case, -0.42), width=GROOVE)
    for x in (-L.STRIP, L.STRIP):
        reg.line([top_point(x, L.DECK["y"][1]), top_point(x, L.DEPTH)], shade(case, -0.42), GROOVE)
    d = L.DECK
    top_rect(reg, (-d["x"], d["x"]), d["y"], deck, r=d["r"], outline=groove, width=0.6)
    slot(reg, k, deck)
    buttons(reg, deck)
    mark(reg, deck)
    front_cover(reg, k, case)
    return reg


def mark(reg, deck):
    """The coloured mark on its disc, which is the deck's grey, a little cooler, in a thin groove."""
    (x, y), r = L.MARK["at"], L.MARK["r"]
    reg.circle(*top_point(x, y), r, tuple(min(255, round(c * f)) for c, f in zip(shade(deck, 0.08), (0.99, 1.0, 1.02))), outline=shade(deck, -0.3), width=0.35)
    petals(reg, L.MARK["box"], top_point, PETALS)


def slot(reg, k, deck):
    """The shallow recess in the deck round the slot, and the slot's cover: its reminder, the arrow, its two ribs."""
    s = L.SLOT
    front, back = s["y"]
    soft = Image.new("L", reg.img.size, 0)
    (a, b), (c, e) = (reg.p(*top_point(*p)) for p in ((-72.0, 150.6), (72.0, 121.0)))
    ImageDraw.Draw(soft).rounded_rectangle((a, b, c, e), radius=7.0 * reg.sx, fill=255)
    soft = soft.filter(ImageFilter.GaussianBlur(0.5 * reg.sx))
    reg.img.paste(Image.new("RGBA", reg.img.size, shade(deck, -0.05) + (255,)), (0, 0), soft)
    flap = rgb(L.COLOURS["flap"])
    outline = L.slot_outline()
    ink(reg, [outline], top_point, flap)
    points = [top_point(*p) for p in outline]
    reg.line(points + points[:1], shade(flap, -0.6), 0.9)
    pale = shade(flap, 0.62)
    if k["european"]:
        for c, x in zip("PALVERSION", (-17.3, -13.4, -9.4, -3.5, 0.6, 4.9, 9.1, 13.4, 17.0, 21.5)):
            write(reg, c, 1.7, top_point(x, 138.4), pale)
    else:
        words = traced("cassette")
        x0, x1, y0, y1 = bounds(words)
        ink(reg, words, lambda x, y: top_point(x - (x0 + x1) / 2, y - (y0 + y1) / 2 + 138.9), pale)
    for x in (-s["ribs"], s["ribs"]):
        top_rect(reg, (x - 1.0, x + 1.5), (127.6, 142.5), shade(flap, -0.45), r=1.2)
    for tone, lift in ((shade(flap, 0.35), 0.25), (shade(flap, -0.4), 0.0)):
        reg.line([top_point(x, y - lift) for x, y in ((-6.6, 131.6), (-0.8, 127.0), (0.8, 127.0), (6.6, 131.6))], tone, 0.4)


def buttons(reg, deck):
    """POWER's well (its slider's own top is drawn apart) with ON and OFF, EJECT's top, RESET's button."""
    p = L.POWER
    (x0, x1), (y0, y1), r = p["frame"]
    rim = p["rim"]
    top_rect(reg, (x0 - 0.5, x1 + 0.5), (y0 - 0.5, y1 + 0.5), shade(deck, -0.28), r=r + 0.5)
    top_rect(reg, (x0 + rim, x1 - rim), (y0 + rim, y1 - rim), (46, 46, 49), r=r - rim)
    for label, y in (("ON", 77.4), ("OFF", 73.0)):
        write(reg, label, 2.0, top_point(x0 - 9.6, y), base=deck)
        reg.circle(*top_point(x0 - 4.0, y), 0.7, outline=shade(deck, -0.14), width=0.25)
    e = L.EJECT
    eject = rgb(L.COLOURS["eject"])
    top_rect(reg, (e["x"][0] - 0.7, e["x"][1] + 0.7), (e["y"][0] - 0.7, e["y"][1] + 0.3), shade(deck, -0.5), r=e["r"])
    top_rect(reg, e["x"], e["y"], eject, r=e["r"])
    ink(reg, fitted(traced("eject"), -7.6, 7.6, 62.2, 64.8), top_point, shade(eject, 0.4))
    rs = L.RESET
    (x0, x1), (y0, y1), r = rs["frame"]
    gap = rs["rim"] + 0.4
    top_rect(reg, (x0 - 0.5, x1 + 0.5), (y0 - 0.5, y1 + 0.5), shade(deck, -0.28), r=r + 0.5)
    top_rect(reg, (x0 + gap - 0.6, x1 - gap + 0.6), (y0 + gap - 0.6, y1 - gap + 0.6), (30, 30, 32), r=r - gap + 0.6)
    top_rect(reg, (x0 + gap, x1 - gap), (y0 + gap, y1 - gap), rgb(L.COLOURS["button"]), r=r - gap)
    ink(reg, traced("reset"), top_point, WHITE)


def front_cover(reg, k, case):
    """The name, and the power light's slot with POWER over it."""
    if k["european"]:
        (a, b), (c, d) = top_point(-63.2, 38.3), top_point(-38.6, 32.7)
        logo(reg, "nintendo_logo.svg", (a, b, c, d), k["ink"])
        (a, b), (c, d) = top_point(-63.1, 30.0), top_point(-12.6, 17.4)
        logo(reg, "snes_logo.svg", (a, b, c, d), k["ink"])
    else:
        for name in ("nintendo", "super-famicom"):
            ink(reg, traced(name), lambda x, y: top_point(x + 0.55, y), k["ink"])
    x, y, length, width = L.LED
    a, b = top_point(x, y)
    write(reg, "POWER", 1.7, (a + 0.3, b - 7.6), base=case)
    reg.rect_(a - length / 2 - 0.7, b - width / 2 - 1.7, a + length / 2 + 0.7, b + width / 2 + 0.4, shade(case, -0.14), r=width / 2 + 0.7)
    reg.rect_(a - length / 2, b - width / 2, a + length / 2, b + width / 2, (112, 106, 106), r=width / 2)


# ---- The console's other faces -----------------------------------------------------------------------------------------

def ports(k):
    """The ports' plate, seen from in front: the 1 and the 2 moulded in their rings, and the faces of the connectors'
    blocks, their pins' holes."""
    p, B = L.PORTS, L.PORTS["blocks"]
    (z0, z1), half = p["z"], p["x"]
    case = shade(rgb(k["case"]), -0.03)
    reg = Region(L.REGIONS["ports"], 2 * half, z1 - z0, case)
    z = p["socket"]["z"]
    b = z1 - z
    for number, sx in zip("12", p["sockets"]):
        way = 1 if sx < 0 else -1
        for x0, x1 in B["ends"]:
            a0, a1 = sorted((sx + way * x0, sx + way * x1))
            reg.rect_(a0 + half, b - B["high"], a1 + half, b + B["high"], rgb(L.COLOURS["socket"]))
        for x in B["pins"]:
            reg.circle(sx + way * x + half, b, B["r"] + 0.15, shade(rgb(L.COLOURS["socket"]), 0.2))
            reg.circle(sx + way * x + half, b - 0.1, B["r"], (34, 34, 37))
        a, r = half - way * p["numbers"], p["ring"]
        reg.circle(a, b + 0.12, r, outline=shade(case, 0.3), width=0.3)
        reg.circle(a, b - 0.05, r, outline=shade(case, -0.2), width=0.3)
        write(reg, number, 4.0, (a, b), shade(case, -0.17))
    return reg


def slider(k):
    """POWER's slider's top: its plate, POWER in white along its front."""
    (x0, x1), (y0, y1), _ = L.POWER["slider"]
    reg = Region(L.REGIONS["slider"], x1 - x0, y1 - y0, rgb(L.COLOURS["button"]))
    ink(reg, traced("power"), lambda x, y: (x - x0, y1 - y), WHITE)
    return reg


def bay(k):
    """The connectors' panel in the back's bay, seen from behind (the bay's right end, x = 8, on the left): MULTI OUT,
    RF OUT, the CH1-CH2 switch and DC IN, each named under it."""
    (x0, x1), h = L.BAY["x"], L.BAY["z"]
    case = rgb(k["case"])
    base = shade(case, -0.12)
    reg = Region(L.REGIONS["bay"], x1 - x0, h, base)
    hole = (26, 26, 29)
    reg.rect_(8.0, 7.6, 30.7, 15.0, hole, r=0.4)
    reg.rect_(10.0, 9.6, 28.7, 13.2, (62, 62, 67), r=0.8)
    reg.circle(45.3, 12.0, 3.7, (150, 124, 84))
    reg.circle(45.3, 12.0, 2.0, hole)
    reg.rect_(55.0, 6.6, 62.0, 10.6, hole, r=0.6)
    reg.rect_(57.5, 7.0, 60.0, 10.2, (120, 120, 126))
    reg.circle(75.8, 9.6, 4.0, hole)
    reg.circle(75.8, 9.6, 1.2, (150, 124, 84))
    for name, x, y in (("MULTI OUT", 19.2, 19.3), ("RF OUT", 45.6, 19.3), ("CH1-CH2", 59.2, 14.7), ("DC IN", 75.3, 19.2)):
        write(reg, name, 2.1, (x, y), base=base)
    reg.line([(0.0, 21.6), (x1 - x0, 21.6)], shade(base, -0.3), 0.35)
    return reg


def label(k):
    """The cartridge's label, wider than tall: the console's name across its top band, Odyssey's art under it."""
    lw, lh, _ = L.CART["label"]
    reg = Region(L.REGIONS["label"], lw, lh, (222, 222, 224))
    art = space((1400, 420))
    d = ImageDraw.Draw(art)
    ship(d, 1040, 250, 2.6, "#FFFFFF", "#FFB23C")
    d.text((520, 210), "ODYSSEY", font=ImageFont.truetype(FONTS + "ariblk.ttf", 150), fill="#FFE45C", anchor="mm",
           stroke_width=7, stroke_fill="#5A1A08")
    x0, y0, x1, y1 = reg.box(2.0, 8.5, lw - 2.0, lh - 2.0)
    reg.img.paste(art.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS), (round(x0), round(y0)))
    reg.rect_(0.0, 0.0, lw, 7.5, (58, 58, 63))
    up = lambda x, y: (x, 7.5 - y)  # noqa: E731
    petals(reg, (2.4, 9.8, 1.0, 6.4), up, PETALS)
    if k["european"]:
        logo(reg, "snes_logo.svg", (12.4, 0.9, 36.4, 6.7), WHITE)
    else:
        ink(reg, fitted(traced("super-famicom"), 12.4, 49.0, 2.5, 5.0), up, WHITE)
    return reg


def receiver(k):
    """The Satellaview's front panel, seen from in front: its emblem and name on the left, ACCESS and POWER in their
    dimples on the right, POWER lit."""
    (x0, x1), (z0, z1), _, _ = L.RECEIVER["panel"]
    case = rgb(k["case"])
    reg = Region(L.REGIONS["receiver"], x1 - x0, z1 - z0, shade(case, 0.02))
    ez = (z1 - z0) / 2 - 1.0
    up = lambda x, y: (x, ez - y)  # noqa: E731
    reg.rect_(5.2, ez - 4.4, 12.8, ez + 4.4, (40, 40, 46), r=0.6)
    petals(reg, (5.9, 12.1, -2.2, 2.2), up, PETALS)
    ink(reg, fitted(traced("nintendo"), 15.0, 31.0, 1.4, 4.0), up, k["ink"])
    name = drawn("satellaview_logo.svg", 500)                # its emblem on the left, its Japanese name under it: the word alone
    name = name.crop((round(name.width * 0.14), 0, name.width, round(name.height * 0.6)))
    stamped(reg, name.crop(name.getbbox()), (33.0, ez + 2.4), (36.0, 5.0), k["ink"])
    for name, (x, z) in L.RECEIVER["lights"].items():
        a, b = x - x0, z1 - z
        reg.circle(a, b, 6.4, shade(case, 0.08))
        reg.circle(a + 0.6, b + 0.6, 6.0, shade(case, -0.06))
        reg.circle(a, b, 5.6, shade(case, 0.02))
        write(reg, name.upper(), 1.3, (a, b - 3.7), shade(case, -0.35))
        lit = name == "power"
        reg.rect_(a - 0.9, b - 1.0, a + 0.9, b + 5.0, (255, 90, 50) if lit else (60, 54, 52), r=0.9)
        reg.line([(a, b + 5.0), (a, z1 - z0)], shade(case, -0.25), 0.25)
    return reg


def memory_pack(k):
    """The memory pack's face: its grey shell and its small label."""
    w, h = L.MEMORY_PACK["width"], L.MEMORY_PACK["height"]
    reg = Region(L.REGIONS["pack"], w, h, (112, 112, 118))
    reg.rect_(8.0, 3.0, w - 8.0, h - 7.0, (226, 226, 228), r=1.0)
    y = (h - 4.0) / 2
    petals(reg, (10.6, 15.4, -1.8, 1.8), lambda a, b: (a, y - b), PETALS)
    reg.text("8M MEMORY PACK", "arialbd.ttf", 2.6, w / 2 + 3.0, y, k["ink"])
    return reg


# ---- The controller ----------------------------------------------------------------------------------------------------

def pad_point(x, y):
    return x - L.PAD_VIEW[0], L.PAD_VIEW[3] - y


def stadium(reg, p, q, r, fill):
    """A stadium between two places of the controller's face."""
    a, b = pad_point(*p), pad_point(*q)
    reg.line([a, b], fill, 2 * r)
    for c in (a, b):
        reg.circle(*c, r, fill)


def face(k):
    """The controller's face from above: the ring round the cross, the grey disc with its two pods, the letters, its name."""
    left, right, near, far = L.PAD_VIEW
    reg = Region(L.PARTS["face"], right - left, far - near, PAD)
    P = L.PAD
    (cx, cy), ring = P["cross"]["at"], P["cross"]["ring"]
    reg.circle(*pad_point(cx, cy), ring + 0.2, outline=shade(PAD, 0.4), width=0.3)
    reg.circle(*pad_point(cx, cy), ring, outline=shade(PAD, -0.16), width=0.3)
    dx, dy, r = P["disc"]
    disc, line = (150, 151, 155), (92, 93, 96)
    reg.circle(*pad_point(dx, dy), r + 0.15, line)
    reg.circle(*pad_point(dx, dy), r - 0.15, disc)
    for one, other in (("y", "x"), ("b", "a")):
        for grow, tone in ((0.3, line), (0.0, PAD)):
            stadium(reg, P["buttons"][one], P["buttons"][other], P["pod"] + grow, tone)
    q = P["pills"]
    c, s = math.cos(math.radians(q["turn"])) * q["half"], math.sin(math.radians(q["turn"])) * q["half"]
    for x, y in (q["select"], q["start"]):                    # the shallow dish round each
        stadium(reg, (x - c, y - s), (x + c, y + s), q["hole"] + 0.75, shade(PAD, -0.07))
    for name in "xyab":
        ink(reg, traced(name), pad_point, (208, 209, 212))
    colour = k["pad_ink"]
    if k["european"]:
        petals(reg, (-31.8, -22.6, 17.6, 24.2), pad_point, (colour,) * 4)
        (a, b), (c, d) = pad_point(-20.7, 25.4), pad_point(14.0, 16.7)
        logo(reg, "snes_logo.svg", (a, b, c, d), colour)
        ink(reg, fitted(traced("snes-select"), -17.6, -7.4, -14.7, -12.2), pad_point, colour)
        ink(reg, fitted(traced("snes-start"), -1.4, 7.3, -14.7, -12.2), pad_point, colour)
    else:
        petals(reg, bounds(traced("mark")), pad_point, (colour,) * 4)
        ink(reg, fitted(traced("nintendo"), -21.5, 2.1, 21.2, 24.6), pad_point, colour)
        ink(reg, fitted(traced("super-famicom"), -21.5, 13.8, 17.9, 20.2), pad_point, colour)
        for name in ("pad-select", "pad-start"):
            ink(reg, traced(name), pad_point, colour)
    return reg


def cross():
    """The cross's top: an arrow sunk in each arm, the hollow in its middle."""
    wide = 2 * L.PAD["cross"]["own"][0]
    tone = PAD_TONES["rubber"]
    reg = Region(L.PARTS["cross"], wide, wide, tone)
    m = wide / 2
    for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        shape = [(9.9, 0.0), (5.4, 2.15), (5.4, -2.15)]
        points = [(m + x * c - y * s, m + x * s + y * c) for x, y in shape]
        reg.poly(points, shade(tone, 0.1))
        reg.line(points + points[:1], shade(tone, -0.3), 0.25)
    for r, t in ((2.7, -0.12), (2.3, -0.05), (1.7, 0.04), (1.0, 0.1)):
        reg.circle(m, m, r, shade(tone, t))
    return reg


def under():
    """The panel moulded in the controller's back, seen from behind: its groove and Nintendo's name."""
    x0, x1, y0, y1 = L.PAD["under"]
    reg = Region(L.PARTS["under"], x1 - x0, y1 - y0, PAD)
    reg.rect_(0.4, 0.5, x1 - x0 - 0.4, y1 - y0 - 0.3, None, r=0.9, outline=shade(PAD, 0.3), width=0.25)
    reg.rect_(0.3, 0.3, x1 - x0 - 0.5, y1 - y0 - 0.5, None, r=0.9, outline=shade(PAD, -0.2), width=0.25)
    for d, tone in ((0.1, -0.2), (-0.1, 0.3), (0.0, 0.03)):
        logo(reg, "nintendo_logo.svg", (6.8 + 0.4 * d, 1.8 + d, 20.0 + 0.4 * d, 4.8 + d), shade(PAD, tone))
    return reg


def plug():
    """The plug's top, seen from the player's side: Nintendo in its frame, the grip across it, the two holes."""
    tone = PAD_TONES["plug"]
    reg = Region(L.PARTS["plug"], 44.0, 24.0, tone)
    for d, t in ((0.12, -0.35), (-0.12, 0.3), (0.0, 0.05)):
        logo(reg, "nintendo_logo.svg", (11.0 + 0.4 * d, 3.6 + d, 33.0 + 0.4 * d, 8.8 + d), shade(tone, t))
    for x in (9.3, 34.7):
        reg.rect_(x - 1.2, 13.4, x + 1.2, 15.4, (20, 20, 22))
    return reg


# ---- Main --------------------------------------------------------------------------------------------------------------

def swatches(image, places, tones):
    d = ImageDraw.Draw(image)
    for name, (x, y) in places.items():
        d.rectangle([x - 12, y - 12, x + 11, y + 11], fill=tones[name])


def main(kind, out):
    k = dict(L.KINDS[kind], **OWN[kind])
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), rgb(k["case"]))
    regions = (top(k), ports(k), slider(k), bay(k), label(k))
    regions += (receiver(k), memory_pack(k)) if kind == "satellaview" else ()
    for reg in regions:
        reg.paste(image)
    tones = {name: rgb(L.COLOURS[name]) for name in ("dark", "flap", "eject", "button", "socket", "grip", "groove")}
    swatches(image, L.SWATCHES, dict(tones, led=(255, 52, 40), access=(90, 255, 110), frame=rgb(k["case"])))
    pad = Image.new("RGB", (L.ATLAS, L.ATLAS), PAD)
    for reg in (face(k), cross(), under(), plug()):
        reg.paste(pad)
    swatches(pad, L.PART_SWATCHES, PAD_TONES)
    for name, picture in (("print", image), ("pad", pad)):
        path = os.path.join(out, f"{kind}_{name}.png")
        picture.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
