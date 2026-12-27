"""The face of the PC Engine's pad, drawn to pc_engine_pad_layout.py's measurements for a card's print script (Pillow).

face(rect, kind, colours) draws one: `pd001`, the PC Engine's own (the grey plate, the red arc round the D-pad, II and I on their
red tags and in their red frame, SELECT, RUN, NEC PI-PD001, HE on the cable's hump), or `pd6`, the pad after it (the SuperGrafx's
PI-PD6: a fan of bars round the D-pad, turbo switches over II and I, the model's name its own), or `pd8` (the PC Engine Duo's:
the same but for its bars, SELECT and RUN slanted, NEC alone). colours changes any of pc_engine_pad_layout.COLOURS, so another pad in
this shell is a line in the card's script. NEC is its own lettering of the time (pc_engine_lettering.svg, traced from a public domain
photograph).
"""

import math

from PIL import Image, ImageDraw, ImageFilter

import pc_engine_pad_layout as L
from dreamcast_print import mask, stamp
from retro_pc_print import rgb, shade
from windows_pc_print import Region

BOLD, SLANT, SERIF = "arialbd.ttf", "arialbi.ttf", "rockb.ttf"
HE = ((-5.5, -4.6, 1.0, 2.1), (-4.6, -2.5, -1.0, 4.0), (-2.5, 0.6, 1.0, 2.1), (0.6, 2.5, -1.0, 4.0), (2.5, 5.5, 2.9, 4.0), (2.5, 5.5, 1.0, 2.1),
      (2.5, 5.5, -1.0, 0.1))                                 # HE System's mark, 11 across: the H's second upright is the E's


PD8_BARS = (((-7.9, 20.8), (7.6, 20.8), (11.5, 20.0), (14.2, 17.8), (-7.9, 17.8)), ((8.9, 16.4), (16.2, 16.4), (19.2, 13.8), (12.6, 13.8)),
            ((13.4, 12.8), (19.7, 12.8), (22.1, 10.0), (16.2, 10.0)), ((16.2, 8.7), (22.6, 8.7), (24.1, 5.0), (17.8, 5.0)),
            ((17.8, 3.7), (24.5, 3.7), (24.6, -1.6), (18.2, -1.6)),
            ((18.2, -2.9), (24.1, -2.9), (22.4, -8.8), (20.1, -12.1), (13.6, -11.8), (16.8, -6.8)))     # round the Duo's D-pad, from its middle


class Face:
    def __init__(self, rect, colours):
        self.ink = {k: rgb(v) for k, v in dict(L.COLOURS, **colours).items()}
        x0, x1, y0, y1 = L.VIEW
        self.reg = Region(rect, x1 - x0, y1 - y0, self.ink["shell"])

    def at(self, x, y):
        return x - L.VIEW[0], L.VIEW[3] - y

    def poly(self, points, fill):
        self.reg.poly([self.at(*p) for p in points], fill)

    def disc(self, at, r, fill):
        self.reg.circle(*self.at(*at), r, fill)

    def block(self, x0, x1, y0, y1, fill, r=0.0):
        self.reg.rect_(*self.at(x0, y1), *self.at(x1, y0), fill, r=r)

    def text(self, words, font, size, at, fill, anchor="mm"):
        self.reg.text(words, font, size, *self.at(*at), fill, anchor=anchor)


def plate(f):
    """The grey plate: the D-pad's gap and the hump's cut out of it, round I at its corner; a dark line round it."""
    p, d, b, reg = L.PLATE, L.DPAD, L.BUTTONS, f.reg
    (x, y), (y0, y1), clear = d["at"], p["y"], L.HUMP["clear"]
    ink = Image.new("L", reg.img.size, 0)
    draw = ImageDraw.Draw(ink)
    box = lambda x0, x1, low, high: reg.box(*f.at(x0, high), *f.at(x1, low))  # noqa: E731
    shape = lambda points, fill: draw.polygon([reg.p(*f.at(*q)) for q in points], fill=fill)  # noqa: E731
    draw.rounded_rectangle(box(-p["x"], p["x"], y0, y1), radius=p["r"] * reg.sx, fill=255)
    (cx, cy), r = b["i"], b["bulge"]
    draw.rectangle(box(cx, p["x"] + 1.0, y0 - 1.0, cy), fill=0)
    draw.ellipse(box(cx - r, cx + r, cy - r, cy + r), fill=255)
    draw.ellipse(box(x - d["gap"], x + d["gap"], y - d["gap"], y + d["gap"]), fill=0)
    shape([(-p["x"] - 2.0, y + 12.6), (x, y), (x + 8.0, y0 - 2.0), (-p["x"] - 2.0, y0 - 2.0)], 0)
    shape(L.hump(clear, 48), 0)
    draw.rectangle(box(-L.HUMP["half"] - clear, L.HUMP["half"] + clear, y1 - 9.0, y1 + 9.0), fill=0)
    ink = ink.filter(ImageFilter.GaussianBlur(1.1 * reg.sx)).point(lambda v: 255 if v > 127 else 0)      # its corners round
    reg.img.paste(shade(f.ink["plate"], -0.4) + (255,), (0, 0), ink.filter(ImageFilter.MaxFilter(2 * round(0.3 * reg.sx) + 1)))
    reg.img.paste(f.ink["plate"] + (255,), (0, 0), ink)


def wells(f, ring):
    f.disc(L.DPAD["at"], L.DPAD["well"] + 0.1, f.ink["well"])
    for n in ("ii", "i"):
        f.disc(L.BUTTONS[n], L.BUTTONS["ring"], ring)
        f.disc(L.BUTTONS[n], L.BUTTONS["well"] + 0.1, f.ink["well"])
    for n in ("select", "run"):
        f.poly(L.pill(L.PILLS["ring"], L.PILLS[n], 14), ring)
        f.poly(L.pill(L.PILLS["well"], L.PILLS[n], 14), f.ink["well"])


def he(f, at, width, dark, light):
    """HE System's mark, moulded in the hump."""
    k = width / 11.0
    bars = [(k * a, k * b, k * c, k * d) for a, b, c, d in HE]
    for dx, dy, tone in ((0.22, -0.22, dark), (-0.14, 0.14, light), (0.0, 0.0, f.ink["shell"])):
        for x0, x1, y0, y1 in bars:
            f.block(at[0] + x0 + dx, at[0] + x1 + dx, at[1] + y0 + dy, at[1] + y1 + dy, tone)
    f.text("system", BOLD, 2.2 * k, (at[0] + 0.6 * k, at[1] - 2.2 * k), dark)


def hump(f):
    dark, light = shade(f.ink["shell"], -0.2), shade(f.ink["shell"], 0.12)
    f.poly([(x, y - 0.5) for x, y in L.hump(0.5, 48)], shade(f.ink["shell"], -0.09))     # its foot's shade
    f.poly(L.hump(-0.4, 48), f.ink["shell"])
    he(f, (1.0, 4.6), 11.0, dark, light)


def tag(f, name, word):
    """II's or I's red tag, pointed at its top."""
    x, ink = L.BUTTONS[name][0], f.ink
    f.poly([(x - 3.2, -2.3), (x + 3.2, -2.3), (x + 3.2, 4.2), (x + 0.4, 6.8), (x - 0.4, 6.8), (x - 3.2, 4.2)], ink["ink"])
    f.text(word, SERIF, 5.6, (x, 1.2), ink["plate"])


def pd001(f):
    ink, (x, y) = f.ink, L.DPAD["at"]
    r0, r1, a0, a1 = L.DPAD["arc"]
    turn = [math.radians(a0 + (a1 - a0) * k / 60) for k in range(61)]
    f.poly([(x + r1 * math.cos(a), y + r1 * math.sin(a)) for a in turn] + [(x + r0 * math.cos(a), y + r0 * math.sin(a)) for a in reversed(turn)], ink["ink"])
    (xa, ya), (xb, _), r = L.BUTTONS["ii"], L.BUTTONS["i"], L.BUTTONS["red"]
    f.block(xa - r, xb + r, ya - r, ya + r, ink["ink"], r=r)
    tag(f, "ii", "II")
    tag(f, "i", "I")
    wells(f, ink["ring"])
    f.text("SELECT", BOLD, 3.6, (-8.3, -18.7), ink["ink"])
    f.text("RUN", BOLD, 3.6, (8.4, -18.7), ink["ink"])


def fan(f):
    """The bars round the PI-PD6's D-pad."""
    x, y = L.DPAD["at"]
    for a0, a1, r0, r1 in ((-52, -28, 17.4, 23.6), (-24, -8, 17.4, 23.6), (-4, 11, 17.4, 23.0), (15, 29, 17.6, 22.6), (33, 49, 17.8, 22.0)):
        turn = [math.radians(a0 + (a1 - a0) * k / 8) for k in range(9)]
        f.poly([(x + r1 * math.cos(a), y + r1 * math.sin(a)) for a in turn] + [(x + r0 * math.cos(a), y + r0 * math.sin(a)) for a in reversed(turn)], f.ink["ink"])
    f.poly([(x - 8.0, y + 18.0), (x + 7.0, y + 18.0), (x + 11.5, y + 15.6), (x + 3.0, y + 16.6), (x - 8.0, y + 15.8)], f.ink["ink"])


def pd6(f, font=BOLD, bars=None):
    """The turbo pads' face; bars: the shapes round the D-pad, if not the PI-PD6's fan."""
    ink, (x, y) = f.ink, L.DPAD["at"]
    if bars is None:
        fan(f)
    for bar in bars or ():
        f.poly([(x + a, y + b) for a, b in bar], ink["ink"])
    for name, word in (("ii", "II"), ("i", "I")):
        bx = L.BUTTONS[name][0]
        f.block(bx - 6.2, bx + 6.2, -3.6, 3.2, ink["ink"], r=3.2)
        f.text(word, SERIF, 6.0, (bx, -0.2), ink["plate"])
        f.block(bx - 2.4, bx + 2.4, 5.6, 17.6, shade(ink["plate"], 0.35), r=2.4)      # the turbo switch
        f.block(bx - 1.9, bx + 1.9, 6.1, 17.1, ink["well"], r=1.9)
        f.disc((bx, 14.6), 2.0, ink["button"])
        side = -1 if name == "ii" else 1
        for k in range(3):
            a, b = sorted((bx + side * 3.4, bx + side * 7.0))
            f.block(a, b, 8.0 + 3.6 * k, 9.4 + 3.6 * k, ink["label"], r=0.6)
    for dx, dy in ((-3.2, 14.6), (0.0, 14.6), (3.2, 14.6), (-1.8, 11.4), (1.4, 11.4), (0.0, 8.2)):
        f.disc((42.75 + dx, dy), 0.95, ink["ink"])
    wells(f, ink["ring"])
    f.text("SELECT", font, 3.8, (-8.3, -18.7), ink["label"])
    f.text("RUN", font, 3.8, (8.4, -18.7), ink["label"])


def pd8(f):
    pd6(f, SLANT, PD8_BARS)


def face(rect, kind="pd001", colours=None, name="PI-PD001"):
    f = Face(rect, colours or {})
    f.ink.setdefault("label", f.ink["ink"])
    plate(f)
    hump(f)
    dict(pd001=pd001, pd6=pd6, pd8=pd8)[kind](f)
    stamp(f.reg, mask("pc_engine_lettering.svg", 400), *f.at(-50.2, 18.5), 3.95, f.ink["label"])
    f.text(name, SLANT, 2.9, (-43.0, 17.7), f.ink["label"], anchor="lm")
    return f.reg
