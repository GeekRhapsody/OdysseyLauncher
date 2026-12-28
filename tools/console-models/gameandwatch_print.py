"""The Game & Watch's printing, for the console theme's model (tools/console-models/gameandwatch.py).

gameandwatch_print.png is laid out as gameandwatch_layout.REGIONS says, each region in the millimetres of its view: the lower half's face (the
two metal sheets, brown and white with a bare metal line between, GAME & WATCH's badge, the collars round the keys, their names, Nintendo's
plate), the upper half's (the title, ODYSSEY in place of the real game's), the metal plate on the lid's back (GAME & WATCH, Nintendo and
MULTI SCREEN as on the real one, over a made-up picture), the underside, the +Control Pad's arrows, a screw's head, the ribbon between the
halves, and swatches. gameandwatch_still.png is the video's first frame (gameandwatch_video.py), the clock.

GAME & WATCH is Wikimedia Commons' Game_and_watch_logo.svg (gameandwatch_logo.svg) and Nintendo's name nintendo_logo.svg, both public domain as
text logos; the larger keys' names are traced from a public domain photograph (gameandwatch_lettering.svg). Run it with the system Python (Pillow,
numpy, ImageMagick):

    python tools/console-models/gameandwatch_print.py <out folder>
"""

import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gameandwatch_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from dreamcast_print import mask  # noqa: E402
from ds_lite_print import View  # noqa: E402
from gameandwatch_video import Screens  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CREAM, WHITE, BROWN = (236, 231, 219), (229, 226, 226), (92, 54, 37)
METAL, CHAMPAGNE = (186, 166, 138), (206, 180, 143)             # the bare metal of the badge and the lines; the lid's plate, warmer
BLACK, INK = (30, 28, 27), (38, 32, 30)
GROOVE, EDGE = (176, 171, 160), (250, 247, 238)                 # a moulded line's shaded side, and its lit one
TONES = dict(brown=BROWN, cream=CREAM, well=(196, 190, 178), dark=(22, 21, 20), key=(34, 32, 30), rubber=(42, 40, 39), metal=METAL, steel=(150, 152, 156),
             white=WHITE, bore=(40, 22, 14))


def view(name, colour):
    x, y, w, h = L.REGIONS[name]
    return View((x, y, h, w) if name in L.ON_SIDE else (x, y, w, h), L.VIEWS[name], colour)


def stamped(v, ink, x, y, wide, colour, high=None):
    """A mask in a view, its middle at (x, y), wide millimetres across."""
    reg = v.reg
    w, h = round(wide * reg.sx), round((high or wide * ink.height / ink.width) * reg.sy)
    px, py = reg.p(*v.at(x, y))
    reg.img.paste(Image.new("RGBA", (w, h), colour + (255,)), (round(px - w / 2), round(py - h / 2)), ink.resize((w, h), Image.LANCZOS))


def traced(name):
    """A word of gameandwatch_lettering.svg as a mask, cropped to its ink."""
    source = open(os.path.join(HERE, "gameandwatch_lettering.svg"), encoding="utf-8").read()
    path = re.search(rf'id="{name}"[^>]* d="([^"]+)"', source).group(1)
    loops = [np.array([[float(n) for n in p.split(",")] for p in part.strip("M ").split()]) for part in path.split("z") if part.strip()]
    low, high = np.min([p.min(0) for p in loops], 0), np.max([p.max(0) for p in loops], 0)
    k = 2000 / (high[0] - low[0])
    ink = np.zeros((round((high[1] - low[1]) * k) + 1, 2001), bool)
    for loop in loops:                                          # inside an odd number of loops
        one = Image.new("1", ink.shape[::-1])
        ImageDraw.Draw(one).polygon([tuple(p) for p in (loop - low) * k], fill=1)
        ink ^= np.asarray(one)
    return Image.fromarray((ink * 255).astype(np.uint8))


def grained(img, colour, amount, seed):
    """The plastic's fine grain, on the pixels near a colour."""
    a = np.asarray(img.convert("RGB")).astype(float)
    near = np.abs(a - np.array(colour)).max(-1) < 6
    grain = np.random.default_rng(seed).normal(0.0, amount, near.shape)
    return Image.fromarray(np.clip(a + (grain * near)[..., None], 0, 255).astype(np.uint8))


# ---- The faces -------------------------------------------------------------------------------------------------------------------

def outline(v, x0, x1, y0, y1, r):
    """A moulded line round a sheet or a panel: shaded, its far side catching the light."""
    v.box(x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, line=EDGE, width=0.2, r=r + 0.12)
    v.box(x0, x1, y0, y1, line=GROOVE, width=0.16, r=r)


def printed_sheet(v, side):
    """One of the lower half's two metal sheets: white, its outside and top brown, the bare metal showing between them. side: -1 the left."""
    (x0, x1), (y0, y1), b = L.SHEETS["left" if side < 0 else "right"], L.SHEETS["y"], L.BROWN
    outline(v, x0, x1, y0, y1, L.SHEETS["r"])
    v.box(x0, x1, y0, y1, WHITE, r=L.SHEETS["r"])
    outside, (inner, outer) = 54.2, b["kink"]
    shape = [(outside, y1), (b["inner"], y1), (b["inner"], inner), (b["edge"], outer), (b["edge"], y0), (outside, y0)]
    smooth = [shape[0], shape[1]] + rounded_corner(shape[1], shape[2], shape[3], b["r"]) + rounded_corner(shape[2], shape[3], shape[4], b["r"]) + shape[4:]
    points = [v.at(side * x, y) for x, y in smooth]
    v.reg.poly(points, BROWN)
    v.reg.line(points[1:-1], METAL, 0.34)


def rounded_corner(a, b, c, r, steps=6):
    """The corner at b between a and c, cut r back along each side and rounded."""
    a, b, c = (np.array(p, float) for p in (a, b, c))
    p, q = (b + (o - b) / np.linalg.norm(o - b) * r for o in (a, c))
    return [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q) for t in np.linspace(0, 1, steps)]


def pill(v, x, y, w, h, colour, line=None, width=0.0):
    v.box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, colour, r=h / 2 - 0.01, line=line, width=width)


def lower():
    v = view("lower", CREAM)
    for side in (-1, 1):
        printed_sheet(v, side)
    r = L.RIDGE
    v.box(-r["x"], r["x"], r["y"][0], r["y"][1], (240, 236, 225))
    for y, colour in ((r["y"][1], EDGE), (r["y"][1] - 0.18, GROOVE), (r["y"][0], (206, 201, 189))):
        v.line([(-r["x"], y), (r["x"], y)], colour, 0.18)

    (x0, x1), (y0, y1) = L.BADGE["x"], L.BADGE["y"]
    v.box(x0, x1, y0, y1, METAL, r=L.BADGE["r"])
    logo = mask("gameandwatch_logo.svg", 1400)
    stamped(v, badge_words(logo), (x0 + x1) / 2, (y0 + y1) / 2, 11.1, INK)

    d = L.DPAD
    for grow, colour in ((0.25, METAL), (0.1, GROOVE), (0.0, CREAM)):       # the collar of the case that comes up through the sheet
        cross(v, d["at"], d["arm"] + d["collar"] + grow, d["half"] + d["collar"] + grow, colour)
    j = L.JUMP
    for grow, colour in ((0.2, METAL), (0.08, GROOVE), (0.0, CREAM)):
        v.dot(*j["at"], j["collar"] + grow, colour)
    for y in L.SMALL["y"].values():
        pill(v, L.SMALL["x"], y, L.SMALL["collar"][0] + 0.2, L.SMALL["collar"][1] + 0.2, (150, 140, 128))
        pill(v, L.SMALL["x"], y, *L.SMALL["collar"], CREAM)
    for x, y in L.HOLES.values():
        v.dot(x, y, L.HOLE + 0.18, METAL)
    for name, (x, y, wide) in L.WORDS.items():
        if name in ("alarm", "acl"):                            # a millimetre high: too small to trace
            v.word(name.upper(), 0.95, x - wide / 2, y, (214, 196, 170), wide=wide)
        else:
            stamped(v, traced(name), x, y, wide, INK if name in ("controller", "jump") else (214, 196, 170))

    p = L.PLATE
    y, h = sum(p["y"]) / 2, p["y"][1] - p["y"][0]
    pill(v, 0.0, y, 2 * p["half"] + 0.36, h + 0.36, GROOVE)
    pill(v, 0.0, y, 2 * p["half"], h, METAL)
    pill(v, 0.0, y, 2 * (p["half"] - p["rim"]), h - 2 * p["rim"] + 0.1, BROWN)
    name = mask("nintendo_logo.svg", 900)
    stamped(v, nintendo(name), 0.0, y, 13.4, (240, 232, 218))
    v.reg.text("®", "arialbd.ttf", 1.7, *v.at(7.7, y + 0.75), (240, 232, 218))
    v.reg.img = grained(v.reg.img, CREAM, 3.0, 1).convert("RGBA")
    return v.reg


def badge_words(logo):
    """GAME & WATCH out of its rounded frame: the ink left once the frame's own is taken away."""
    a = np.asarray(logo).copy()
    h, w = a.shape
    full = a[:, : round(w * 713 / 752)]                         # the frame, without the TM beside it
    m = round(h * 0.035)
    inner = full[m:-m, m:-m]
    rows, cols = np.where(inner.max(1) > 60)[0], np.where(inner.max(0) > 60)[0]
    return Image.fromarray(inner[rows[0]: rows[-1] + 1, cols[0]: cols[-1] + 1])


def nintendo(logo):
    """Nintendo's name out of its racetrack, which it is left clear in."""
    a = 255 - np.asarray(logo)
    h, w = a.shape
    inner = a[round(h * 0.17): round(h * 0.83), round(w * 0.075): round(w * 0.925)]
    rows, cols = np.where(inner.max(1) > 60)[0], np.where(inner.max(0) > 60)[0]
    return Image.fromarray(inner[rows[0]: rows[-1] + 1, cols[0]: cols[-1] + 1])


def cross(v, at, arm, half, colour):
    x, y = at
    v.box(x - arm, x + arm, y - half, y + half, colour, r=0.7)
    v.box(x - half, x + half, y - arm, y + arm, colour, r=0.7)


def upper():
    v = view("upper", CREAM)
    (x0, x1), (v0, v1) = L.GROOVE["x"], L.GROOVE["v"]
    for side in (-1, 1):
        a, b = sorted((side * x0, side * x1))
        outline(v, a, b, v0, v1, 0.6)
    t = L.TITLE
    y, h = sum(t["v"]) / 2, t["v"][1] - t["v"][0]
    pill(v, 0.0, y, 2 * t["half"], h, METAL)
    pill(v, 0.0, y, 2 * t["half"] - 0.6, h - 0.6, BROWN)
    v.word("ODYSSEY", 2.5, -8.6, y, (238, 230, 214), wide=17.2)
    v.reg.img = grained(v.reg.img, CREAM, 3.0, 2).convert("RGBA")
    return v.reg


# ---- The lid's back and the underside --------------------------------------------------------------------------------------------

def brushed(size, colour):
    """Metal brushed along the lid, slow bands of light across it."""
    w, h = size
    rng = np.random.default_rng(7)
    t = np.linspace(0, 1, h)
    bands = 0.055 * np.sin(2 * math.pi * (2.3 * t + 0.1)) + 0.03 * np.sin(2 * math.pi * (5.1 * t + 0.4)) + 0.05 * (0.5 - t)
    lines = np.repeat(rng.normal(0.0, 0.018, (h // 3 + 1, 1)), 3, axis=0)[:h]
    level = 1.0 + bands[:, None] + lines + np.repeat(rng.normal(0.0, 0.01, (h, w // 40 + 1)), 40, axis=1)[:, :w]
    return Image.fromarray(np.clip(np.array(colour) * level[..., None], 0, 255).astype(np.uint8)).convert("RGBA")


def lid():
    """The plate on the lid's back, as seen shut, its hinge at the top: up the view is towards the hinge."""
    v = view("lid", CHAMPAGNE)
    v.reg.img = brushed(v.reg.img.size, CHAMPAGNE)
    v.reg.draw = ImageDraw.Draw(v.reg.img)
    logo = mask("gameandwatch_logo.svg", 1400)
    framed = Image.fromarray(np.asarray(logo)[:, : round(logo.width * 713 / 752)])
    stamped(v, framed, -41.2, 54.2, 13.4, INK)
    stamped(v, nintendo(mask("nintendo_logo.svg", 900)), -41.2, 46.6, 11.7, INK)
    for a, b in ((-52.4, 15.6), (47.7, 52.4)):
        v.line([(a, 13.1), (b, 13.1)], INK, 0.7)
    v.box(16.5, 46.7, 10.7, 15.6, line=INK, width=0.32, r=2.4)
    multi_screen(v, 31.6, 13.1, logo)
    picture(v)
    return v.reg


def multi_screen(v, x, y, logo):
    """MULTI SCREEN in GAME & WATCH's own slanted capitals: its M, and the rest in the nearest font."""
    v.word("ULTI SCREEN", 2.6, x - 8.6, y, INK, wide=21.2)
    a = np.asarray(badge_words(logo))
    h, w = a.shape
    letters = a[: round(h * 0.33)]                              # GAME; its M runs from the A's end to the E
    m = letters[:, round(w * 0.455): round(w * 0.822)]
    cols = np.where(m.max(0) > 60)[0]
    stamped(v, Image.fromarray(m[:, cols[0]: cols[-1] + 1]), x - 11.0, y, 4.1, INK, high=2.6)


def picture(v):
    """The made-up game's picture, in flat colours outlined in black as those plates' are: the explorer, a rocket and a ringed planet."""
    red, orange, blue, cream = (196, 60, 40), (222, 146, 66), (74, 120, 172), (240, 224, 178)

    def oval(x, y, rx, ry, fill, edge=0.55):
        (a, b), (c, d) = v.at(x - rx - edge, y + ry + edge), v.at(x + rx + edge, y - ry - edge)
        v.reg.draw.ellipse(v.reg.box(a, b, c, d), fill=INK)
        (a, b), (c, d) = v.at(x - rx, y + ry), v.at(x + rx, y - ry)
        v.reg.draw.ellipse(v.reg.box(a, b, c, d), fill=fill)

    def shape(points, fill, width=0.55):
        v.reg.poly([v.at(*p) for p in points], fill)
        v.line(points + points[:1], INK, width)

    def band(points):
        for colour, r in ((INK, 1.3), (blue, 0.75)):
            v.line(points, colour, 2 * r)
            for px, py in points:
                v.dot(px, py, r, colour)

    ring = [(20.5 + 14.0 * math.cos(math.radians(a)), 33.0 + 3.6 * math.sin(math.radians(a)) + 3.2 * math.cos(math.radians(a))) for a in range(0, 361, 6)]                                # the planet's
    band(ring[:31])
    oval(20.5, 33.0, 8.2, 8.2, orange)
    for dy, half in ((3.4, 6.8), (0.2, 7.9), (-3.4, 6.9)):
        v.line([(20.5 - half, 33.0 + dy), (20.5 + half, 33.0 + dy)], (238, 184, 104), 1.0)
    band(ring[30:])
    # the rocket, leaning, and its flame
    turn = math.radians(-20)
    spin = lambda x, y: (-22.0 + 0.85 * (x * math.cos(turn) + y * math.sin(turn)), 30.0 + 0.85 * (y * math.cos(turn) - x * math.sin(turn)))  # noqa: E731
    shape([spin(*p) for p in ((-2.2, -9.0), (-3.0, -13.0), (-1.0, -11.6), (0.0, -15.6), (1.0, -11.6), (3.0, -13.0), (2.2, -9.0))], orange)
    for way in (1, -1):
        shape([spin(way * x, y) for x, y in ((3.2, -2.0), (6.8, -6.4), (6.8, -10.4), (2.8, -7.4))], red)
    side = [(0.0, 13.0), (2.0, 9.6), (3.4, 5.0), (3.8, 0.0), (3.4, -5.0), (2.4, -9.0)]
    shape([spin(*p) for p in side + [(-x, y) for x, y in reversed(side)]], cream)
    shape([spin(*p) for p in ((0.0, 13.0), (2.0, 9.6), (2.9, 6.6), (-2.9, 6.6), (-2.0, 9.6))], red)
    oval(*spin(0.0, 2.0), 1.9, 1.9, blue)
    # the explorer, waving from the ground
    x, y = 1.0, 20.5
    for points in (((-1.6, 5.0), (-2.6, 0.6)), ((1.6, 5.0), (2.8, 0.6)), ((-2.0, 9.6), (-5.4, 7.0)), ((2.0, 9.8), (5.0, 14.6))):
        line = [(x + a, y + b) for a, b in points]
        v.line(line, INK, 3.3)
        v.line(line, cream, 2.2)
        for px, py in line[1:]:
            oval(px, py, 1.25, 1.25, red, 0.5)
    v.box(x - 3.4, x + 3.4, y + 4.0, y + 11.2, cream, r=1.6, line=INK, width=0.55)
    v.box(x - 1.6, x + 1.6, y + 6.4, y + 8.8, blue, r=0.4, line=INK, width=0.4)
    oval(x, y + 15.0, 4.7, 4.4, cream)
    oval(x + 0.7, y + 14.8, 3.1, 2.6, blue)
    v.line([(x - 0.8, y + 16.0), (x + 0.6, y + 16.4)], (214, 230, 240), 0.7)
    arched(v, "ODYSSEY", 0.0, 6.0, 49.0, cream)


def arched(v, text, x, y, r, colour):
    """The title in an arc over the picture: letters with a black block shadow, as the real plates' are."""
    font = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", round(7.0 * v.reg.sx))
    step = 9.4
    for k, ch in enumerate(text):
        a = (k - (len(text) - 1) / 2) * step
        tile = Image.new("RGBA", (round(16 * v.reg.sx),) * 2, (0, 0, 0, 0))
        d = ImageDraw.Draw(tile)
        c = tile.width / 2
        for s in range(9, -1, -1):                              # the block, then the letter
            off = s * 0.13 * v.reg.sx
            d.text((c + off, c + off), ch, font=font, fill=INK + (255,), anchor="mm", stroke_width=round(0.5 * v.reg.sx), stroke_fill=INK + (255,))
        d.text((c, c), ch, font=font, fill=colour + (255,), anchor="mm")
        tile = tile.rotate(-a, Image.BICUBIC)
        px, py = v.reg.p(*v.at(x + r * math.sin(math.radians(a)), y + r * math.cos(math.radians(a))))
        v.reg.img.alpha_composite(tile, (round(px - c), round(py - c)))


def under():
    """The underside, as seen with the front edge at the bottom: x runs from the console's right."""
    v = view("under", BROWN)
    line, light = (62, 36, 25), (122, 80, 60)
    v.box(-55.0, 55.0, 2.0, 60.0, line=line, width=0.3)
    x0, x1, y0, y1 = 40.4, 55.0, 28.4, 58.8                     # the battery's cover, at the left as it lies on the table
    v.box(x0, x1, y0, y1, line=line, width=0.35)
    for k in range(5):
        v.line([(42.2 + 1.0 * k, 43.4), (42.2 + 1.0 * k, 48.4)], line, 0.3)
    for x, y in ((33.8, 7.6), (0.0, 5.6), (-33.8, 7.6), (34.6, 57.2), (-33.4, 57.2)):
        v.dot(x, y, 2.5, (34, 20, 15))
        v.dot(x, y, 1.5, (120, 122, 126))
        v.line([(x - 0.9, y), (x + 0.9, y)], (54, 54, 58), 0.35)
        v.line([(x, y - 0.9), (x, y + 0.9)], (54, 54, 58), 0.35)
    v.box(-26.3, -23.3, 30.1, 33.1, (48, 27, 19), line=line, width=0.25)
    v.box(-17.4, 18.4, 39.4, 55.1, line=line, width=0.25)
    rows = ("MODEL NO. : JR-55", "RATING : DC3V 0.0002W", "BATTERY : LR44 (or SR44) X2", "© Nintendo 1983", "PAT. PEND.  MADE IN JAPAN")
    for k, row in enumerate(rows):
        v.reg.text(row, "arial.ttf", 1.9, *v.at(-16.0, 53.0 - 2.9 * k), light, anchor="lm")
    return v.reg


# ---- The small parts -------------------------------------------------------------------------------------------------------------

def dpad():
    """The +Control Pad's face: an arrow sunk in each arm, and the dish in its middle."""
    v = view("dpad", TONES["key"])
    for turn in range(4):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[turn]
        arrow = [(6.6, 0.0), (5.1, 1.35), (5.1, 0.7), (3.9, 0.7), (3.9, -0.7), (5.1, -0.7), (5.1, -1.35)]
        points = [(x * c - y * s, x * s + y * c) for x, y in arrow]
        v.line(points + points[:1], (84, 81, 78), 0.24)
    for r, colour in ((2.1, (30, 29, 28)), (1.85, (56, 54, 52)), (1.2, (38, 36, 35)), (0.45, (92, 89, 86))):
        v.dot(0.0, 0.0, r, colour)
    return v.reg


def screw():
    v = view("screw", TONES["steel"])
    v.dot(0.0, 0.0, 1.6, (176, 178, 182))
    v.dot(0.0, 0.0, 1.25, (142, 144, 149))
    for a, b in (((-1.0, 0.0), (1.0, 0.0)), ((0.0, -1.0), (0.0, 1.0))):
        v.line([a, b], (52, 53, 57), 0.42)
    return v.reg


def ribbon():
    """The flat cable between the halves: dark lines on pale film."""
    v = view("ribbon", (206, 210, 216))
    r = L.RIBBON
    x0, x1 = r["stripes"]
    pitch = (x1 - x0) / r["count"]
    for k in range(r["count"]):
        v.box(x0 + pitch * k + 0.35, x0 + pitch * k + 1.1, -0.5, 4.5, (58, 68, 84))
    return v.reg


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), BROWN)
    for name, reg in dict(lower=lower(), upper=upper(), lid=lid(), under=under(), dpad=dpad(), screw=screw(), ribbon=ribbon()).items():
        x, y, w, h = L.REGIONS[name]
        flat = reg.img.convert("RGB").resize((reg.rect[2], reg.rect[3]), Image.LANCZOS)
        image.paste(flat.transpose(Image.ROTATE_270) if name in L.ON_SIDE else flat, (x, y))
        margin(image, (x, y, w, h), 6)
    draw = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        draw.rectangle([x - 28, y - 28, x + 27, y + 27], fill=TONES[name])
    for name, picture_ in (("print", image), ("still", Screens().frame(0))):
        path = os.path.join(out, f"gameandwatch_{name}.png")
        picture_.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
