"""The retro PC cards' printing and their screens' stills, for the console theme's DOS, Windows 3.x and Windows 9x
models (retro_pc.py). Each card's set is its own layout's (dos_layout.py, windows3x_layout.py, windows9x_layout.py), the
parts they share retro_pc_layout.py's; its screens are its own module's (dos_screens.py, ...), which its video draws
with too.

What stands out of a face or is sunk in it is the model's; this draws only what is printed or made of another colour.
Writes four images for a set into a folder:
- <set>_print.png: the keyboard seen from above (its case, every key's top in its colour with its legends, the lights'
  panel and the badge), the media (the floppy's two sides: its label with the made-up game, its shutter and hub; the
  CD's label), the mouse's badge, its pad, and the swatches.
- <set>_front.png: the case's front (its drives' colours and lettering, the controls' legends, the turbo display), its
  badge, its back (the power supply's fan and sockets, the ports and the expansion cards), the CD tray's top and the
  swatches.
- <set>_monitor.png: the monitor's front (its badge and its controls' signs) and the swatches.
- <set>_screen.png: the glass, GLASS_PX: the video's first frame, its still.

The brand (Odyssey) and the games are made up. Run it with the system Python (Pillow, numpy):

    python tools/console-models/retro_pc_print.py <set> <made-up games folder> <out folder>
"""

import importlib
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retro_pc_layout as K  # noqa: E402
from windows_pc_print import Region, mix  # noqa: E402


def rgb(hex_colour):
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))


def shade(colour, t):
    """colour (an (r, g, b) tuple) darkened (t < 0) or lightened (t > 0)."""
    return mix(colour, (0, 0, 0) if t < 0 else (255, 255, 255), abs(t))


# -- The case's front ------------------------------------------------------------------------------------------------

INK = (44, 42, 40)
BLUE = (36, 62, 128)


SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc",
            "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def seven_segment(reg, digit, x, y, w, h, colour):
    """A seven-segment digit in the box (x, y, w, h), its segments slanted a little."""
    t = w * 0.16
    slant = w * 0.12

    def p(px, py):
        return (x + px + slant * (1 - (py - y) / h), py)
    segs = {"a": ((t, y), (w - t, y)), "g": ((t, y + h / 2), (w - t, y + h / 2)), "d": ((t, y + h), (w - t, y + h))}
    for name, ((x0, y0), (x1, y1)) in segs.items():
        if name in SEGMENTS[digit]:
            reg.poly([p(x0 + t * 0.6, y0 - t / 2), p(x1 - t * 0.6, y0 - t / 2), p(x1, y0), p(x1 - t * 0.6, y0 + t / 2),
                      p(x0 + t * 0.6, y0 + t / 2), p(x0, y0)], colour)
    vert = {"f": (t / 2, y, y + h / 2), "b": (w - t / 2, y, y + h / 2), "e": (t / 2, y + h / 2, y + h),
            "c": (w - t / 2, y + h / 2, y + h)}
    for name, (cx, y0, y1) in vert.items():
        if name in SEGMENTS[digit]:
            reg.poly([p(cx, y0 + t * 0.6), p(cx + t / 2, y0 + t * 1.1), p(cx + t / 2, y1 - t * 1.1),
                      p(cx, y1 - t * 0.6),
                      p(cx - t / 2, y1 - t * 1.1), p(cx - t / 2, y0 + t * 1.1)], colour)


def mark(reg, cx, cy, r, ink, ground):
    """The made-up maker's mark: a cube in a ring."""
    reg.circle(cx, cy, r, ink)
    reg.circle(cx, cy, r * 0.84, ground)
    q = r * 0.58
    corner = [(cx + q * math.sin(math.radians(60 * k)), cy - q * math.cos(math.radians(60 * k))) for k in range(6)]
    reg.poly(corner, ink)
    for k in (1, 3, 5):
        reg.line([(cx, cy), corner[k]], ground, r * 0.13)


def badge(atlas, spec):
    """The case's badge: a brushed plate, the maker's mark over its name."""
    _a, _b, w, h = spec.BADGE
    reg = Region(spec.FRONT_REGIONS["badge"], w, h, (150, 152, 154))
    for k in range(int(h * 5)):
        reg.line([(0.0, k * 0.2), (w, k * 0.2)], (146 + (k * 7) % 11,) * 3, 0.2)
    mark(reg, w / 2, h * 0.4, h * 0.27, BLUE, (152, 154, 156))
    reg.text("ODYSSEY", "arialbd.ttf", h * 0.17, w / 2, h * 0.83, BLUE)
    reg.paste(atlas)


def display(reg, x, y, w, h, text):
    """The turbo speed in red seven-segment digits behind a dark window."""
    reg.rect_(x, y, x + w, y + h, (22, 8, 8))
    glow = reg.layer()
    inner = Region((0, 0, 1, 1), 1, 1, (0, 0, 0, 0))   # draws onto glow through reg's scale
    inner.img, inner.draw, inner.sx, inner.sy = glow, ImageDraw.Draw(glow), reg.sx, reg.sy
    dw = (w - 9.0) / len(text)
    for k, d in enumerate(text):
        seven_segment(inner, "8", x + 4.5 + k * dw + dw * 0.14, y + h * 0.17, dw * 0.66, h * 0.66, (52, 16, 14, 255))
    lit = reg.layer()
    inner.img, inner.draw = lit, ImageDraw.Draw(lit)
    for k, d in enumerate(text):
        seven_segment(inner, d, x + 4.5 + k * dw + dw * 0.14, y + h * 0.17, dw * 0.66, h * 0.66, (255, 52, 34, 255))
    reg.over(glow)
    reg.over(lit.filter(ImageFilter.GaussianBlur(0.9 * reg.sx)))
    reg.over(lit)


def padlock(reg, cx, cy, open_):
    reg.rect_(cx - 1.8, cy, cx + 1.8, cy + 2.6, None, outline=INK, width=0.4)
    x = cx + (2.4 if open_ else 0.0)
    reg.draw.arc(reg.box(x - 1.2, cy - 1.9, x + 1.2, cy + 1.6), 180, 360, fill=INK, width=reg.width(0.4))


def bulb(reg, cx, cy):
    reg.circle(cx, cy, 1.3, None, outline=INK, width=0.35)
    reg.line([(cx - 0.6, cy + 2.0), (cx + 0.6, cy + 2.0)], INK, 0.4)
    for k in range(5):
        a = math.radians(180 + 45 * k)
        reg.line([(cx + 1.9 * math.cos(a), cy + 1.9 * math.sin(a)), (cx + 2.7 * math.cos(a), cy + 2.7 * math.sin(a))],
                 INK, 0.35)


def disk_sign(reg, cx, cy):
    reg.draw.ellipse(reg.box(cx - 1.5, cy - 2.3, cx + 1.5, cy - 0.9), outline=INK, width=reg.width(0.35))
    reg.draw.arc(reg.box(cx - 1.5, cy + 0.9, cx + 1.5, cy + 2.3), 0, 180, fill=INK, width=reg.width(0.35))
    for x in (cx - 1.4, cx + 1.4):
        reg.line([(x, cy - 1.6), (x, cy + 1.6)], INK, 0.35)


def arrow_sign(reg, cx, cy):
    reg.draw.line([reg.p(*q) for q in ((cx - 0.8, cy + 2.2), (cx - 0.8, cy), (cx - 1.9, cy), (cx, cy - 2.4),
                                       (cx + 1.9, cy), (cx + 0.8, cy), (cx + 0.8, cy + 2.2), (cx - 0.8, cy + 2.2))],
                  fill=INK, width=reg.width(0.35))


def cd_lettering(reg, a, b, speed, ink):
    """A CD-ROM drive's: its speed on the tray, the headphones and the volume under it."""
    reg.text(speed, "arialbi.ttf", 5.2, a + 16.0, b + 12.0, ink, anchor="lm")
    for k, line in enumerate(("COMPACT", "DISC")):
        reg.text(line, "arialnb.ttf", 2.7, a + 118.0, b + 10.6 + k * 2.8, shade(ink, 0.35))
    reg.draw.arc(reg.box(a + 14.4, b + 25.6, a + 17.6, b + 28.8), 180, 360, fill=ink, width=reg.width(0.4))
    reg.poly([(a + 28.0, b + 27.8), (a + 40.0, b + 27.8), (a + 40.0, b + 26.2)], shade(ink, 0.3))


def dos_front(reg, spec):
    ink = INK
    reg.text("RESET", "arialnb.ttf", 3.6, spec.BUTTONS[0][1], spec.CONTROLS[1] + 4.0, ink)
    reg.text("TURBO", "arialnb.ttf", 3.6, spec.BUTTONS[1][1], spec.CONTROLS[1] + 4.0, ink)
    a, b = spec.KEYLOCK
    padlock(reg, a - 5.0, spec.CONTROLS[1] + 3.0, False)
    padlock(reg, a + 4.0, spec.CONTROLS[1] + 3.0, True)
    for x in (a + 11.6, a + 35.6, a + 59.0):                  # the controls' panel is four plates side by side
        reg.line([(x, spec.CONTROLS[1]), (x, spec.CONTROLS[1] + spec.CONTROLS[3])], shade(rgb(spec.COLOURS["bezel"]),
                                                                                         -0.5), 0.5)
    for name, word in (("power", "POWER"), ("turbo", "TURBO"), ("hdd", "H.DISK")):
        la, lb = spec.LEDS[name]
        reg.text(word, "arialnb.ttf", 3.6, la + 4.0, lb, ink, anchor="lm")
    display(reg, spec.DISPLAY[0] + 2.0, spec.DISPLAY[1] + 2.0, spec.DISPLAY[2] - 4.0, spec.DISPLAY[3] - 4.0,
            spec.DISPLAY[4])
    reg.text("MHz", "arialnb.ttf", 3.4, spec.DISPLAY[0] + spec.DISPLAY[2] / 2, spec.DISPLAY[1] + spec.DISPLAY[3] + 4.0,
             ink)
    reg.text("386DX", "ariblk.ttf", 7.0, spec.DOOR[0] + spec.DOOR[2] / 2, 114.0, BLUE)


def windows3x_front(reg, spec):
    a, b = spec.KEYLOCK
    padlock(reg, a - 6.0, b - 13.5, False)
    padlock(reg, a + 5.0, b - 13.5, True)
    reg.text("RESET", "arialn.ttf", 4.2, spec.BUTTONS[0][1], b - 12.5, INK)
    reg.text("TURBO", "arialn.ttf", 4.2, spec.BUTTONS[1][1], b - 12.5, INK)
    for name, sign in (("power", bulb), ("hdd", disk_sign), ("turbo", arrow_sign)):
        sign(reg, spec.LEDS[name][0], spec.LEDS[name][1] - 7.0)
    cd_lettering(reg, 182.0, 8.0, "2X", INK)
    reg.text("486 DX2/66", "arialbi.ttf", 6.0, 210.0, 122.8, BLUE)


def windows9x_front(reg, spec):
    a, b = spec.DRIVES[0][1:]
    cd_lettering(reg, a, b, "24X", INK)
    a, b, w, h = spec.STICKER
    reg.rect_(a, b, a + w, b + h, (28, 34, 104))
    reg.rect_(a + 1.0, b + 1.0, a + w - 1.0, b + h - 1.0, None, outline=(196, 170, 70), width=0.6)
    reg.text("300", "arialbd.ttf", 8.0, a + w / 2, b + h * 0.42, (240, 204, 80))
    reg.text("MHz", "arialbd.ttf", 4.6, a + w / 2, b + h * 0.76, (230, 230, 230))


# Each kind of drive's face: its colour, its size.
FACES = dict(cdrom=("drive", 148.0, 42.0), floppy525=("drive_dark", 146.0, 41.3), adapter35=("drive_dark", 146.0, 41.3),
             floppy35=("drive", 101.6, 25.4))


def case_front(atlas, spec, draw):
    """The front seen square on: its colour, the drives' in theirs, and what is printed on it."""
    reg = Region(spec.FRONT_REGIONS["front"], spec.CASE["w"], spec.CASE["h"], rgb(spec.COLOURS["bezel"]))
    drives = list(spec.DRIVES)
    if hasattr(spec, "DRIVE_A"):
        drives.append(("floppy35", *spec.DRIVE_A))
    for kind, a, b in drives:
        if kind in FACES:
            colour, w, h = FACES[kind]
            reg.rect_(a - 0.3, b - 0.3, a + w + 0.3, b + h + 0.3, rgb(spec.COLOURS[colour]))
            if kind == "floppy525":                           # which way the lever turns
                reg.draw.arc(reg.box(a + 86.0, b + 2.0, a + 122.0, b + 30.0), 20, 80, fill=shade(rgb(
                    spec.COLOURS[colour]), -0.45), width=reg.width(0.5))
    draw(reg, spec)
    reg.paste(atlas)


# -- The backs -----------------------------------------------------------------------------------------------------

STEEL = (168, 168, 160)


def fan_grille(reg, cx, cy, r):
    reg.circle(cx, cy, r, shade(STEEL, -0.5))
    for k in range(1, 6):
        reg.circle(cx, cy, r * k / 6, None, outline=shade(STEEL, 0.1), width=1.4)
    for a in range(0, 180, 45):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        reg.line([(cx - r * c, cy - r * s), (cx + r * c, cy + r * s)], shade(STEEL, 0.1), 1.4)
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        reg.circle(cx + dx * r * 0.92, cy + dy * r * 0.92, 2.2, shade(STEEL, -0.35))


def socket(reg, x, y, w, h):
    reg.rect_(x, y, x + w, y + h, (36, 36, 38), r=2.0)
    reg.rect_(x + 3, y + 3, x + w - 3, y + h - 3, (14, 14, 16), r=1.5)
    for k in (-1, 0, 1):
        reg.rect_(x + w / 2 + k * 5 - 0.8, y + h / 2 - 3, x + w / 2 + k * 5 + 0.8, y + h / 2 + 3, (150, 150, 150))


def dsub(reg, cx, cy, pins, colour=(40, 40, 42)):
    """A D-sub connector, pins wide."""
    w = pins * 2.8 + 6
    reg.rect_(cx - w / 2 - 3, cy - 6, cx + w / 2 + 3, cy + 6, shade(STEEL, 0.1), r=1.0)
    reg.poly([(cx - w / 2, cy - 4), (cx + w / 2, cy - 4), (cx + w / 2 - 2, cy + 4), (cx - w / 2 + 2, cy + 4)], colour)
    for k in range(pins):
        reg.circle(cx - (pins - 1) * 1.4 + k * 2.8, cy - 1.4, 0.6, (200, 190, 120))
    for k in range(pins - 1):
        reg.circle(cx - (pins - 2) * 1.4 + k * 2.8, cy + 1.4, 0.6, (200, 190, 120))


def din(reg, cx, cy, r, colour=(40, 40, 42)):
    reg.circle(cx, cy, r + 1.5, shade(STEEL, 0.1))
    reg.circle(cx, cy, r, colour)
    reg.circle(cx, cy, r * 0.62, (14, 14, 14))
    for a in (200, 240, 270, 300, 340):
        reg.circle(cx + r * 0.38 * math.cos(math.radians(a)), cy + r * 0.38 * math.sin(math.radians(a)), 0.5,
                   (200, 190, 120))


def slot_cover(reg, x, y, w, h, vertical):
    reg.rect_(x, y, x + w, y + h, shade(STEEL, 0.06), r=0.5)
    if vertical:
        reg.line([(x + w / 2, y + 6), (x + w / 2, y + h - 6)], shade(STEEL, -0.2), 0.6)
    else:
        reg.line([(x + 6, y + h / 2), (x + w - 6, y + h / 2)], shade(STEEL, -0.2), 0.6)
    reg.rect_(x + 0.5, y + 0.5, x + w - 0.5, y + h - 0.5, None, outline=shade(STEEL, -0.3), width=0.4)


def jacks(reg, cx, cy, colours, vertical):
    for k, c in enumerate(colours):
        x, y = (cx, cy + k * 9) if vertical else (cx + k * 9, cy)
        reg.circle(x, y, 3.2, c)
        reg.circle(x, y, 1.4, (14, 14, 14))


def desktop_back(atlas, rect, spec):
    w, h, sound = spec.CASE["w"], spec.CASE["h"], spec.NAME != "DOS"
    reg = Region(rect, w, h, STEEL)
    reg.rect_(1, 1, w - 1, h - 1, None, outline=shade(STEEL, -0.25), width=0.8)
    # The power supply, right: its fan, the mains in and out sockets, the voltage switch.
    px = w - 158
    reg.rect_(px, 8, w - 8, h - 8, shade(STEEL, -0.08), r=2.0)
    fan_grille(reg, px + 50, h / 2, 40)
    socket(reg, px + 102, 22, 26, 20)
    socket(reg, px + 102, 56, 26, 20)
    reg.rect_(px + 106, 92, px + 124, 102, (190, 40, 30), r=1.0)
    reg.text("115V", "arialbd.ttf", 3.0, px + 115, 108, (40, 40, 40))
    # The keyboard's DIN socket, then the expansion slots: some cards, the rest covered.
    din(reg, px - 22, h - 34, 7.0)
    slots = int((px - 46) // 30)
    for k in range(slots):
        x = 24 + k * 30
        slot_cover(reg, x, 14, 22, h - 28, vertical=True)
        cx = x + 11
        if k == 0:                                      # the graphics card
            reg.rect_(cx - 7, 30, cx + 7, 56, shade(STEEL, 0.1))
            dsub(reg, cx, 43, 5, colour=(30, 30, 90))
        elif k == 2:                                    # serial and parallel
            dsub(reg, cx, 36, 9, colour=(40, 40, 40))
            dsub(reg, cx, 70, 5)
        elif k == slots - 1 and sound:                          # the sound card
            jacks(reg, cx, 30, [(60, 160, 70), (220, 120, 160), (90, 140, 220), (30, 30, 30)], vertical=True)
            dsub(reg, cx, 80, 7, colour=(50, 50, 52))
    reg.text("ODYSSEY COMPUTER  MADE IN TAIWAN", "arial.ttf", 3.2, 140, h - 6, (60, 60, 60))
    reg.paste(atlas)


def tower_back(atlas, rect, spec):
    w, h = spec.CASE["w"], spec.CASE["h"]
    reg = Region(rect, w, h, STEEL)
    reg.rect_(1, 1, w - 1, h - 1, None, outline=shade(STEEL, -0.25), width=0.8)
    reg.rect_(8, 8, w - 8, 150, shade(STEEL, -0.08), r=2.0)          # the power supply
    fan_grille(reg, 62, 80, 42)
    socket(reg, 124, 26, 26, 20)
    socket(reg, 124, 62, 26, 20)
    reg.rect_(128, 100, 146, 110, (190, 40, 30), r=1.0)
    reg.text("230V", "arialbd.ttf", 3.0, 137, 116, (40, 40, 40))
    reg.rect_(20, 162, 170, 232, shade(STEEL, 0.08), r=1.0)           # the ATX ports
    din(reg, 36, 176, 5.5, colour=(120, 90, 180))
    din(reg, 36, 194, 5.5, colour=(80, 160, 90))
    for k in range(2):
        reg.rect_(52, 172 + k * 12, 64, 178 + k * 12, (20, 20, 20), r=0.5)
    dsub(reg, 118, 176, 13, colour=(170, 40, 110))
    dsub(reg, 94, 204, 5, colour=(40, 120, 140))
    dsub(reg, 142, 204, 5, colour=(40, 120, 140))
    jacks(reg, 52, 220, [(80, 160, 220), (100, 200, 80), (220, 120, 160)], vertical=False)
    for k in range(7):                                               # the expansion slots
        y = 250 + k * 20
        slot_cover(reg, 22, y, w - 52, 14, vertical=False)
        if k == 0:
            dsub(reg, 60, y + 7, 5, colour=(30, 30, 90))
        elif k == 2:
            jacks(reg, 50, y + 7, [(60, 160, 70), (220, 120, 160), (90, 140, 220)], vertical=False)
            dsub(reg, 110, y + 7, 7, colour=(220, 200, 60))
        elif k == 3:
            reg.rect_(50, y + 3, 66, y + 11, (40, 40, 40), r=1.0)              # a modem's phone sockets
            reg.rect_(72, y + 3, 88, y + 11, (40, 40, 40), r=1.0)
    for j in range(16):                                              # vent holes beside the slots
        reg.circle(w - 18, 250 + j * 8.6, 1.6, shade(STEEL, -0.5))
    reg.paste(atlas)


# -- The keyboard from above -----------------------------------------------------------------------------------------

def window_glyph(reg, cx, cy, s, ink):
    """A small four-paned window, the Windows keys' sign (a made-up one, not Microsoft's)."""
    g = s * 0.08
    for qx in (-1, 1):
        for qy in (-1, 1):
            x0, y0 = cx + (g if qx > 0 else -s / 2), cy + (g if qy > 0 else -s / 2)
            reg.poly([(x0, y0), (x0 + s / 2 - g, y0 - s * 0.05), (x0 + s / 2 - g, y0 + s / 2 - g - s * 0.05),
                      (x0, y0 + s / 2 - g)], ink)


def legend(reg, key, a0, b0, a1, b1):
    """A key's legend on its top (a0..a1 across, b0..b1 down), as the Model M's were printed: a letter at its top left,
    a pair of characters one over the other, a word small at its top left, an arrow in its middle."""
    text = key["legend"]
    lines = text.split("\n")
    w = a1 - a0
    if not text:
        return
    if text in ("WIN", "MENU"):
        if text == "WIN":
            window_glyph(reg, (a0 + a1) / 2, (b0 + b1) / 2, 6.0, INK)
        else:
            reg.rect_((a0 + a1) / 2 - 2.6, (b0 + b1) / 2 - 3.0, (a0 + a1) / 2 + 2.6, (b0 + b1) / 2 + 3.0, None,
                      outline=INK, width=0.5)
            for k in range(3):
                y = (b0 + b1) / 2 - 1.4 + k * 1.4
                reg.line([((a0 + a1) / 2 - 1.5, y), ((a0 + a1) / 2 + 1.5, y)], INK, 0.4)
        return
    if all(ch in "←↑→↓" for ch in text) and key["name"] != "backspace":
        reg.text(text, "seguisym.ttf", 5.4, (a0 + a1) / 2, (b0 + b1) / 2, INK)
        return
    if key["name"] == "backspace":
        reg.text("←", "seguisym.ttf", 5.0, a0 + 4.0, b0 + 4.2, INK)
        return
    if len(lines) == 2 and len(lines[0]) == 1 and (len(lines[1]) == 1 or lines[0].isdigit()):
        big = lines[0].isdigit() and len(lines[1]) > 1          # a keypad key: the digit large, its word small
        reg.text(lines[0], "arial.ttf", 4.0, a0 + 2.0, b0 + 1.6, INK, anchor="lt")
        reg.text(lines[1], "arial.ttf", 2.2 if big else 4.0, a0 + 2.0, b1 - (1.8 if big else 5.6), INK, anchor="lt")
        return
    if len(text) == 1 or (text.startswith("F") and text[1:].isdigit()) or text in ("+", "-", "*", "/"):
        reg.text(text, "arial.ttf", 4.2 if len(text) == 1 else 3.2, a0 + 2.0, b0 + 1.6, INK, anchor="lt")
        return
    size = 2.3 if w < 20 else 2.6
    for k, line in enumerate(lines):
        reg.text(line, "arial.ttf", size, a0 + 1.8, b0 + 1.8 + k * size * 1.25, INK, anchor="lt")


def keyboard_top(atlas, spec):
    """The keyboard seen from above, its back at the region's top: its case, the keys' tops, its lights and badge."""
    kb = K.KEYBOARDS[spec.KEYBOARD["kind"]]
    w, d = kb["width"], kb["depth"]
    C = {n: rgb(v) for n, v in spec.COLOURS.items()}
    reg = Region(spec.PRINT_REGIONS["kb_top"], w, d, C["kbcase"])
    tops = K.key_tops(kb)
    for key in K.keys(kb["windows"]):
        x0, y0, x1, y1 = tops[key["name"]]
        a0, a1, b0, b1 = x0 + w / 2, x1 + w / 2, d - y1, d - y0
        colour = C[key["colour"]]
        reg.rect_(a0 - 1.4, b0 - 1.4, a1 + 1.4, b1 + 1.4, colour, r=1.4)
        for k in range(4):                              # its dish: the light on the left of the hollow, not the right
            reg.rect_(a0 + k * 0.5, b0, a0 + k * 0.5 + 0.5, b1, shade(colour, -0.07 + k * 0.02))
            reg.rect_(a1 - k * 0.5 - 0.5, b0, a1 - k * 0.5, b1, shade(colour, 0.12 - k * 0.03))
        legend(reg, key, a0, b0, a1, b1)
    x, y, lw, lh = kb["lights"]                          # the lights: Num Lock on, as the machine starts
    a, b = x + w / 2, d - y - lh
    if spec.KEYBOARD["kind"] == "m":
        reg.rect_(a, b, a + lw, b + lh, (70, 70, 70), r=1.0)
        reg.rect_(a + 0.8, b + 0.8, a + lw - 0.8, b + lh - 0.8, (138, 143, 142), r=0.6)
        for k in (1, 2):
            reg.line([(a + lw * k / 3, b), (a + lw * k / 3, b + lh)], (70, 70, 70), 0.6)
    for k, (name, label) in enumerate(K.LIGHTS):
        cx = a + lw * (k + 0.5) / 3
        reg.rect_(cx - 2.4, b + lh - 4.2, cx + 2.4, b + lh - 2.0, (96, 240, 110) if name == "num" else (34, 58, 36),
                  r=0.4)
        for j, word in enumerate(label.split()):
            reg.text(word, "arial.ttf", 2.6 if lh > 15 else 2.0, cx, b + 2.6 + j * (3.0 if lh > 15 else 2.4), INK)
    x, y, bw, bh = kb["badge"]
    a, b = x + w / 2, d - y - bh
    if spec.KEYBOARD["kind"] == "m":                     # an oval label, its corners cut round
        reg.rect_(a, b, a + bw, b + bh, shade(C["kbcase"], -0.12), r=bh * 0.42, outline=shade(C["kbcase"], -0.4),
                  width=0.4)
        mark(reg, a + bw / 2, b + bh * 0.4, bh * 0.27, BLUE, shade(C["kbcase"], -0.12))
        reg.text("ODYSSEY", "arialbd.ttf", bh * 0.17, a + bw / 2, b + bh * 0.8, BLUE)
    else:
        mark(reg, a + 5.0, b + bh / 2, bh * 0.45, INK, C["kbcase"])
        reg.text("ODYSSEY", "arialbd.ttf", bh * 0.6, a + 11.0, b + bh / 2, INK, anchor="lm")
    reg.paste(atlas)


# -- The media -------------------------------------------------------------------------------------------------------

def floppy_sides(atlas, spec, made_up):
    """The 3.5-inch floppy's two sides, its shutter at the regions' top: its top (the shutter, the arrow, the label with
    the made-up game's logo) and its underside (the shutter, the hub)."""
    (w, length) = K.FLOPPY["size"]
    C = {n: rgb(v) for n, v in spec.COLOURS.items()}
    body, metal = C["disk"], C["shutter"]
    top = Region(spec.PRINT_REGIONS["floppy"], w, length, body)
    top.rect_(0.6, 0.6, w - 0.6, length - 0.6, shade(body, 0.06), r=2.0)
    top.rect_(w * 0.5 - 30.0, 0.0, w * 0.5 + 21.0, 31.3, shade(metal, -0.05))           # the shutter
    top.rect_(w * 0.5 - 30.0, 0.0, w * 0.5 + 21.0, 31.3, None, outline=shade(metal, -0.3), width=0.5)
    top.rect_(w * 0.5 - 17.0, 4.0, w * 0.5 - 4.0, 28.0, (40, 30, 26))                   # its window: the disk
    top.poly([(6.0, 8.0), (11.0, 14.0), (8.0, 14.0), (8.0, 22.0), (4.0, 22.0), (4.0, 14.0), (1.0, 14.0)],
             shade(body, 0.4))                                                         # insert this way
    label = spec.FLOPPY_LABEL
    top.rect_(5.0, 44.0, w - 5.0, length - 1.0, (244, 242, 234), r=1.0)
    top.rect_(5.0, 44.0, w - 5.0, 51.0, rgb(label["band"]), r=1.0)
    top.text(label["publisher"], "arialbd.ttf", 3.6, w / 2, 47.6, (255, 255, 255))
    logo = Image.open(os.path.join(made_up, "library", "media", label["system"], "logos", label["stem"] + ".png"))
    logo = logo.convert("RGBA")
    k = min((w - 16.0) / logo.width, 22.0 / logo.height)
    lw, lh = logo.width * k, logo.height * k
    layer = top.layer()
    scaled = logo.resize((max(1, round(lw * top.sx)), max(1, round(lh * top.sy))), Image.LANCZOS)
    layer.alpha_composite(scaled, (round((w / 2 - lw / 2) * top.sx), round((63.5 - lh / 2) * top.sy)))
    top.over(layer)
    for k, line in enumerate(label["lines"]):
        top.text(line, "arialbd.ttf" if k == 0 else "arial.ttf", 3.4 if k == 0 else 2.8, w / 2, 80.0 + k * 4.4,
                 (40, 40, 40))
    top.rect_(w - 9.0, length - 9.0, w - 4.0, length - 4.0, (14, 14, 16))               # the write-protect window
    top.paste(atlas)
    under = Region(spec.PRINT_REGIONS["floppy_under"], w, length, body)
    under.rect_(0.6, 0.6, w - 0.6, length - 0.6, shade(body, 0.06), r=2.0)
    under.rect_(w * 0.5 - 21.0, 0.0, w * 0.5 + 30.0, 31.3, shade(metal, -0.05))
    under.rect_(w * 0.5 + 4.0, 4.0, w * 0.5 + 17.0, 28.0, (40, 30, 26))
    under.circle(w / 2, 59.0, 12.5, shade(metal, -0.12))                               # the hub
    under.circle(w / 2, 59.0, 5.0, shade(metal, -0.4))
    under.rect_(w / 2 + 3.0, 52.0, w / 2 + 7.0, 56.0, (14, 14, 16))
    under.paste(atlas)


def cd_label(atlas, spec, made_up):
    """The CD's label side, printed all over as the 1990s' games' discs were: the game's key art, its logo, the line
    round its edge; the clear hub and the hole in the middle."""
    r = K.CD["radius"]
    label = spec.CD_LABEL
    reg = Region(spec.PRINT_REGIONS["cd"], 2 * r, 2 * r, rgb(spec.COLOURS["disc"]))
    art = Image.open(os.path.join(made_up, "paintings", label["art"], "keyart.png")).convert("RGB")
    k = 2 * r * reg.sx / min(art.width, art.height)
    art = art.resize((round(art.width * k), round(art.height * k)), Image.LANCZOS)
    art = art.crop(((art.width - round(2 * r * reg.sx)) // 2, (art.height - round(2 * r * reg.sy)) // 2,
                    (art.width - round(2 * r * reg.sx)) // 2 + round(2 * r * reg.sx),
                    (art.height - round(2 * r * reg.sy)) // 2 + round(2 * r * reg.sy))).convert("RGBA")
    mask = Image.new("L", art.size, 0)
    ImageDraw.Draw(mask).ellipse([1, 1, art.width - 2, art.height - 2], fill=255)
    layer = reg.layer()
    layer.paste(art, (0, 0), mask)
    reg.over(layer)
    logo = Image.open(os.path.join(made_up, "library", "media", label["system"], "logos", label["stem"] + ".png"))
    logo = logo.convert("RGBA")
    k = min(2 * r * 0.62 / logo.width, 26.0 / logo.height)
    layer = reg.layer()
    scaled = logo.resize((max(1, round(logo.width * k * reg.sx)), max(1, round(logo.height * k * reg.sy))),
                         Image.LANCZOS)
    layer.alpha_composite(scaled, (round((r - logo.width * k / 2) * reg.sx), round((r * 0.42 - logo.height * k / 2)
                                                                                    * reg.sy)))
    reg.over(layer)
    reg.rect_(r - 34.0, 2 * r - 26.0, r + 34.0, 2 * r - 18.0, (20, 20, 24), r=2.0)
    reg.text(label["line"], "arialbd.ttf", 3.6, r, 2 * r - 22.0, (240, 240, 240))
    reg.circle(r, r, 17.0, (214, 218, 224))                     # the clear hub
    reg.circle(r, r, 11.0, (190, 194, 200))
    reg.circle(r, r, K.CD["hole"], (16, 16, 18))
    reg.paste(atlas)


def tray_top(atlas, spec):
    """A CD-ROM drive's tray from above, its front at the region's foot: its two wells (12 and 8 cm), the window for the
    laser and the spindle at its back, and the holes beside it."""
    t = spec.TRAY
    a0, a1, _b0, _b1 = t["front"]
    w, d = a1 - a0 - 6.6, t["depth"] - 3.0
    colour, dark = rgb(spec.COLOURS["tray"]), rgb(spec.COLOURS["tray_in"])
    reg = Region(spec.FRONT_REGIONS["tray_top"], w, d, colour)
    well = d - t["well"] + 1.0
    reg.circle(w / 2, well, K.CD["radius"] + 1.6, shade(colour, -0.45))
    reg.circle(w / 2, well, K.CD["radius"] + 0.8, shade(colour, -0.08))
    reg.circle(w / 2, well, 41.4, shade(colour, -0.4))
    reg.circle(w / 2, well, 40.6, shade(colour, -0.16))
    reg.rect_(w / 2 - 19.0, 0.0, w / 2 + 19.0, well + 20.0, dark, r=12.0)
    reg.rect_(w / 2 - 19.0, 0.0, w / 2 + 19.0, 20.0, dark)
    reg.rect_(w / 2 - 10.0, well + 31.0, w / 2 + 10.0, well + 42.0, dark, r=2.0)
    for x in (w / 2 - 33.0, w / 2 + 33.0):
        reg.circle(x, well + 2.0, 3.4, dark)
    reg.paste(atlas)


# -- The mouse's badge and its pad -----------------------------------------------------------------------------------

def mouse_badge(atlas, spec):
    y0, y1, x0, x1 = K.MICE[spec.MOUSE["kind"]]["mark"]
    w, h = x1 - x0, y1 - y0
    body = rgb(spec.COLOURS["mouse"])
    reg = Region(spec.PRINT_REGIONS["mouse_top"], w, h, body)
    ink = shade(body, -0.68)
    if w > 2 * h:
        reg.text("Odyssey", "ariblk.ttf", h * 0.46, w / 2, h / 2, ink)
    else:
        mark(reg, w / 2, h * 0.34, h * 0.3, ink, body)
        reg.text("Odyssey", "arialbd.ttf", h * 0.24, w / 2, h * 0.84, ink)
    reg.paste(atlas)


def pad_top(atlas, spec):
    """The mouse pad: its colour, a few stripes across a corner and the brand."""
    (w, d) = K.PAD["size"]
    colour = rgb(spec.COLOURS["pad"])
    reg = Region(spec.PRINT_REGIONS["pad"], w, d, colour)
    for k in range(5):
        reg.poly([(w - 70.0 + k * 14.0, d), (w - 60.0 + k * 14.0, d), (w, d - 60.0 + k * 14.0 - 14.0),
                  (w, d - 70.0 + k * 14.0 - 14.0)], shade(colour, 0.12 + 0.04 * k))
    reg.text("ODYSSEY", "arialbd.ttf", 9.0, 40.0, d - 14.0, shade(colour, 0.45), anchor="lm")
    reg.rect_(1.0, 1.0, w - 1.0, d - 1.0, None, r=K.PAD["radius"], outline=shade(colour, -0.35), width=1.2)
    reg.paste(atlas)


# -- The monitor's front ---------------------------------------------------------------------------------------------

def control_sign(reg, k, x, y, ink):
    """The k-th control's sign: brightness, contrast, then the picture's size and place."""
    r = 1.9
    if k == 0:
        reg.circle(x, y, r * 0.55, None, outline=ink, width=0.35)
        for j in range(8):
            a = math.radians(45 * j)
            reg.line([(x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a)), (x + r * 1.25 * math.cos(a),
                                                                               y + r * 1.25 * math.sin(a))], ink, 0.3)
    elif k == 1:
        reg.circle(x, y, r, None, outline=ink, width=0.35)
        reg.draw.pieslice(reg.box(x - r, y - r, x + r, y + r), 90, 270, fill=ink)
    else:
        reg.rect_(x - 2.4, y - 1.8, x + 2.4, y + 1.8, None, outline=ink, width=0.35)
        way = ((1, 0), (0, 1), (1, 0), (0, 1), (1, 1))[(k - 2) % 5]
        reg.line([(x - 1.5 * way[0], y - 1.1 * way[1]), (x + 1.5 * way[0], y + 1.1 * way[1])], ink, 0.5)


def monitor_front(atlas, spec):
    """The monitor's front seen square on, its controls' strip under it: its badge and the controls' signs."""
    mon = spec.MONITOR
    colour = rgb(spec.COLOURS["monitor"])
    w, h = mon["front"]["w"], mon["front"]["h"]
    reg = Region(spec.MONITOR_REGIONS["monitor"], w, h + K.MONITOR_FOOT, colour)
    ink = shade(colour, -0.45)
    for k, (x, z) in enumerate(mon["icons"]):
        control_sign(reg, k, x + w / 2, h - z, ink)
    x, z, bw, bh, name = mon["brand"]
    a, b = x + w / 2, h - z - bh
    dark = shade(colour, -0.72)
    mark(reg, a + bh / 2, b + bh / 2, bh * 0.48, BLUE, colour)
    reg.text(name, "arialbd.ttf", bh * 0.55, a + bh * 1.2, b + bh / 2, dark, anchor="lm")
    for kind, bx, bz, bw_, _bh, _y, _out in mon["controls"]:  # the power switch's sign
        if kind == "round" and bw_ > 12.0:
            reg.circle(bx + w / 2, h - bz, 1.9, None, outline=ink, width=0.4)
            reg.line([(bx + w / 2, h - bz - 2.6), (bx + w / 2, h - bz)], ink, 0.4)
    reg.paste(atlas)


def rating_label(atlas, spec):
    """The silver label on the monitor's back, drawn where the front's glass is, which the front doesn't use."""
    w, h = K.LABEL
    reg = Region(spec.MONITOR_REGIONS["label"], w, h, (158, 161, 164))
    reg.rect_(1.0, 1.0, w - 1.0, h - 1.0, None, outline=(70, 72, 76), width=0.4)
    reg.text("ODYSSEY COMPUTER", "arialbd.ttf", 6.0, 5.0, 8.0, INK, anchor="lm")
    lines = ("COLOUR DISPLAY MONITOR", "110-240V~  60/50Hz  1.2A", "38kHz  CRT: 0.28", "MADE IN TAIWAN")
    for k, line in enumerate(lines):
        reg.text(line, "arialn.ttf", 4.0, 5.0, 17.0 + k * 6.0, INK, anchor="lm")
    reg.line([(4.0, 40.0), (w - 4.0, 40.0)], INK, 0.4)
    reg.text("WARNING: SHOCK HAZARD. DO NOT OPEN.", "arialnb.ttf", 4.2, 5.0, 46.0, INK, anchor="lm")
    for k in range(34):                                       # the serial number's bars
        reg.rect_(5.0 + k * 1.2, 50.0, 5.4 + k * 1.2 + (k * 7 % 3) * 0.2, 57.0, INK)
    reg.paste(atlas)


# -- The atlases -----------------------------------------------------------------------------------------------------

def swatch_strip(image, spec):
    d = ImageDraw.Draw(image)
    for name, (x, y) in spec.SWATCHES.items():
        d.rectangle([x - 12, y - 12, x + 11, y + 11], fill=rgb(spec.COLOURS[name]))


def atlas(spec, out, drawings):
    """An atlas with drawings on it, each a function of it, its swatches along its foot."""
    image = Image.new("RGB", (K.ATLAS, K.ATLAS), (110, 108, 104))
    for draw in drawings:
        draw(image)
    swatch_strip(image, spec)
    image.save(out, optimize=True)


FRONTS = dict(dos=dos_front, windows3x=windows3x_front, windows9x=windows9x_front)


def main(name, made_up, out):
    os.makedirs(out, exist_ok=True)
    spec = importlib.import_module(name + "_layout")
    screens = importlib.import_module(name + "_screens")
    desk = [lambda i: keyboard_top(i, spec)]
    if "floppy" in spec.PRINT_REGIONS:
        desk.append(lambda i: floppy_sides(i, spec, made_up))
    if "mouse_top" in spec.PRINT_REGIONS:
        desk += [lambda i: mouse_badge(i, spec), lambda i: pad_top(i, spec)]
    if "cd" in spec.PRINT_REGIONS:
        desk.append(lambda i: cd_label(i, spec, made_up))
    atlas(spec, os.path.join(out, f"{name}_print.png"), desk)
    back = tower_back if name == "windows9x" else desktop_back
    case = [lambda i: case_front(i, spec, FRONTS[name]), lambda i: badge(i, spec),
            lambda i: back(i, spec.FRONT_REGIONS["back"], spec)]
    if "tray_top" in spec.FRONT_REGIONS:
        case.append(lambda i: tray_top(i, spec))
    atlas(spec, os.path.join(out, f"{name}_front.png"), case)
    atlas(spec, os.path.join(out, f"{name}_monitor.png"), [lambda i: monitor_front(i, spec),
                                                                  lambda i: rating_label(i, spec)])
    path = os.path.join(out, f"{name}_screen.png")
    screens.still(made_up).save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]))
