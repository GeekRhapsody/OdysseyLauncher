"""The Neo Geo Pocket cards' textures (neogeo_pocket.py), as neogeo_pocket_layout.py places them: each one's print (its face
from the front, its back, its walls, the tops of the stick and the buttons, the cartridge's label, swatches) and its screen's
still, switched off.

The lettering is the real one: NEOGEO POCKET from neogeo_pocket_logo.svg and SNK from snk_logo.svg (public domain text logos,
Wikimedia Commons); COLOR and the two small lines over the Color's screen from neogeo_pocket_color_words.png, their ink taken
from Evan-Amos's photograph of it (public domain); POWER, OPTION, A and B are clean strokes drawn over the same photographs
(gba_print.py's). The Pocket's carbon pattern is drawn, its spacing the photograph's.

Run it with the system Python (Pillow, numpy, scipy):

    python tools/console-models/neogeo_pocket_print.py artifacts/made-up-games artifacts/neogeo_pocket

It writes <kind>_print.png and <kind>_screen.png there, for ngpc and ngp. The made-up game's bubbles and its world are drawn here
too, for the label and for neogeo_pocket_video.py.
"""

import io
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neogeo_pocket_layout as L  # noqa: E402
from gba_print import Canvas, circle, mix, moulded, rgb, rounded_rect, stadium, stamp, strokes  # noqa: E402
from n64_print import coverage  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
GAME = "bubbarr"                   # Bubble Barrage (made up, tools/made-up-games)


def colours(m):
    return {name: rgb(value) for name, value in m["colours"].items()}


def pocket_logo(width, ink, orange):
    """NEOGEO POCKET width pixels wide, its letters in ink, its P and the three dashes over it in orange."""
    png = subprocess.run(["magick", "-background", "none", "-density", "600", os.path.join(HERE, "neogeo_pocket_logo.svg"),
                          "-resize", f"{width}x", "png:-"], check=True, capture_output=True).stdout
    drawn = Image.open(io.BytesIO(png)).convert("RGBA")
    r, g, b, a = (np.asarray(c, np.int16) for c in drawn.split())
    letters = (b > r + 20) & (g < 40)                      # navy; the P is red, its dashes red, green and blue
    out = np.where(letters[..., None], np.array(ink), np.array(orange)).astype(np.uint8)
    logo = Image.fromarray(out).convert("RGBA")
    logo.putalpha(Image.fromarray(a.astype(np.uint8)))
    return logo


# ---- The plastic --------------------------------------------------------------------------------------------------------

def dotted(cv, m):
    """The Pocket's carbon pattern over a canvas."""
    if m["rail"]:
        return
    (px, pz), r = L.CARBON["pitch"], L.CARBON["r"]
    x0, x1, z0, z1 = cv.box
    layer = cv.layer()
    pen = ImageDraw.Draw(layer)
    for j in range(math.floor(2 * z0 / pz) - 1, math.ceil(2 * z1 / pz) + 2):
        for i in range(math.floor(x0 / px) - 1, math.ceil(x1 / px) + 2):
            cv.ellipse(px * (i + 0.5 * (j % 2)), pz * j / 2, r, r, (0, 0, 0, round(255 * L.CARBON["dark"])), draw=pen)
    cv.over(layer)


def fallen(cv, base, top=1.06, drop=0.16):
    """The light over a flat side, falling off from its top left: nothing else shows that it has a size."""
    h, w = cv.img.size[1], cv.img.size[0]
    fall = np.linspace(0.0, 1.0, w)[None, :] * 0.5 + np.linspace(0.0, 1.0, h)[:, None] * 0.5
    a = np.array(base, np.float32)[None, None, :] * (top - drop * fall)[..., None]
    cv.img.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (0, 0))


def sheen(cv, m, power, tint):
    """The metallic paint's sheen along the line where the face starts to roll away, and the line down each of the Color's sides."""
    layer = cv.layer()
    pen = ImageDraw.Draw(layer)
    for k in range(40):
        t = k / 39
        z = L.CREASE + 0.8 - 8.0 * t
        cv.line([(cv.box[0], z), (cv.box[1], z)], tint + (round(255 * power * min(1.0, t * 6) * (1 - t) ** 1.5),), 0.24, pen)
    cv.over(layer.filter(ImageFilter.GaussianBlur(0.12 * cv.sx)))
    if m["rail"]:
        layer = cv.layer()
        pen = ImageDraw.Draw(layer)
        for side in (-1, 1):
            for off, tone in ((-0.35, WHITE + (70,)), (0.3, BLACK + (80,))):
                x = side * (L.RAIL["x"][0] + 0.25 + off)
                cv.line([(x, L.RAIL["z"][1] - 0.5), (x, m["size"][1])], tone, 0.35, pen)
        cv.over(layer.filter(ImageFilter.GaussianBlur(0.12 * cv.sx)))


def outlined(cv, paint, case):
    """On the carbon plastic a moulded letter shows by its dark edge: its shape grown, dark, and its face clear of the dots."""
    mask = Image.new("L", cv.img.size, 0)
    paint(ImageDraw.Draw(mask))
    wide = mask.filter(ImageFilter.GaussianBlur(0.13 * cv.sx)).point(lambda v: min(255, v * 5))
    for ink, tone in ((wide, mix(case, BLACK, 0.72)), (mask, mix(case, WHITE, 0.10))):
        cv.img.paste(Image.new("RGBA", ink.size, tone + (255,)), (0, 0), ink)


def scooped(cv, m):
    """The crescent let into the Color's face round A and B: light on its slope, dying away towards the buttons."""
    (ax, az), (bx, bz) = m["a"], m["b"]
    x, z, r = 50.2, 48.6, 14.7                             # the circle its edge lies on, from the photograph
    layer = cv.layer()
    pen = ImageDraw.Draw(layer)
    for k in range(24):
        t = k / 23
        cv.ellipse(x + 3.4 * t, z - 4.2 * t, r - 1.0 * t, r - 1.0 * t, WHITE + (round(60 * (1 - t) ** 1.4),), draw=pen)
    keep = Image.new("L", cv.img.size, 0)                  # above the line through the buttons only
    angle = math.atan2(bz - az, bx - ax)
    c, s = math.cos(angle), math.sin(angle)
    line = [(ax - 9 * c + u * s, az - 9 * s - u * c) for u in (0.0, -40.0)] + [(bx + 3 * c + u * s, bz + 3 * s - u * c) for u in (-40.0, 0.0)]
    ImageDraw.Draw(keep).polygon([cv.p(*q) for q in line], fill=255)
    keep = keep.filter(ImageFilter.GaussianBlur(1.2 * cv.sx))
    clear = Image.new("RGBA", cv.img.size, (0, 0, 0, 0))
    cv.over(Image.composite(layer, clear, keep))
    edge = cv.layer()
    points = [(x + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a))) for a in range(82, 184, 3)]
    cv.line(points, BLACK + (60,), 0.28, ImageDraw.Draw(edge))
    cv.over(edge.filter(ImageFilter.GaussianBlur(0.1 * cv.sx)))


def controls(cv, m, case):
    """What surrounds the controls: the stick's sloping rim with its eight notches, lit from above; the speaker's holes; the
    raised line from POWER to its light."""
    (x, z), rim, hole = m["stick"]["at"], m["stick"]["rim"], m["stick"]["hole"]
    for k in range(72):
        a = math.radians(5 * k)
        lit = math.sin(a - 0.35)                           # as in the photographs: bright over the stick, dark under it
        tone = mix(case, WHITE, 0.26 * lit) if lit > 0 else mix(case, BLACK, -0.42 * lit)
        ring = [(x + r * math.cos(a + d), z + r * math.sin(a + d)) for r, d in ((hole - 0.3, -0.05), (rim, -0.05), (rim, 0.05), (hole - 0.3, 0.05))]
        cv.poly(ring, tone + (255,))
    for k in range(8):
        a = math.radians(45 * k)
        c, s = math.cos(a), math.sin(a)
        for half, tone in ((0.8, 0.62), (0.5, 0.38)):
            cv.poly([(x + r * c - u * s, z + r * s + u * c) for r, u in ((hole - 0.3, -half), (rim - 0.15, -half), (rim - 0.15, half), (hole - 0.3, half))],
                    mix(case, BLACK, tone) + (255,))
    sp = m["speaker"]
    for i in range(5):
        for j in range(4):
            hx, hz = sp["x"][0] + (sp["x"][1] - sp["x"][0]) * i / 4, sp["z"][0] + (sp["z"][1] - sp["z"][0]) * j / 3
            cv.ellipse(hx + 0.1, hz - 0.14, sp["r"] + 0.12, sp["r"] + 0.12, mix(case, WHITE, 0.24) + (255,))
            cv.ellipse(hx, hz, sp["r"], sp["r"], (14, 14, 18, 255))


# ---- The face ---------------------------------------------------------------------------------------------------------------

def lens(cv, m, c, case):
    """The lens: its frame, the Color's window in it, its printing, the switched-off screen."""
    line = L.lens_outline(m)
    x0, x1, z0, z1 = m["lens"]["box"]
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    for grow, tone in ((0.75, mix(case, WHITE, 0.16)), (0.45, mix(case, BLACK, 0.7))):
        kx, kz = 1 + 2 * grow / (x1 - x0), 1 + 2 * grow / (z1 - z0)
        cv.poly([((x - cx) * kx + cx, (z - cz) * kz + cz) for x, z in line], tone + (255,))
    cv.poly(line, c["glass"] + (255,))
    window = m["lens"]["window"]
    if window:
        a, b, low, high = window
        cv.poly(rounded_rect(a, low, b, high, 1.3), c["window"] + (255,))
        words = Image.open(os.path.join(HERE, "neogeo_pocket_color_words.png"))
        k = cv.sx / 16.0                                   # it has 16 pixels a millimetre, from (-29, 75.6)
        words = words.resize((round(words.width * k), round(words.height * k)), Image.LANCZOS)
        px, py = (round(v) for v in cv.p(-29.0, 75.6))
        split = round((12.75 + 29.0) * cv.sx)
        for box, ink in (((0, 0, split, words.height), c["grey"]), ((split, 0, words.width, words.height), c["orange"])):
            part = words.crop(box)
            cv.img.paste(Image.new("RGBA", part.size, ink + (255,)), (px + box[0], py), part)
        cv.poly(rounded_rect(-9.4, low - 1.4, 9.6, low + 1.0, 0.5), c["window"] + (255,))
    x, z, width = m["logo"]
    logo = pocket_logo(round(width * cv.sx), c["print"], c["orange"])
    px, py = cv.p(x - width / 2, z)
    cv.img.alpha_composite(logo, (round(px), round(py - logo.height / 2)))
    lx, lz, lw, lh = m["lcd"]
    cv.poly([(lx - lw / 2 - 0.3, lz - lh / 2 - 0.3), (lx + lw / 2 + 0.3, lz - lh / 2 - 0.3), (lx + lw / 2 + 0.3, lz + lh / 2 + 0.3),
             (lx - lw / 2 - 0.3, lz + lh / 2 + 0.3)], (8, 8, 9, 255))


def face(atlas, m, c):
    case = c["case"]
    cv = Canvas(L.REGIONS["face"], L.FACE_BOX, case)
    fallen(cv, case)
    dotted(cv, m)
    sheen(cv, m, *((0.22, WHITE) if m["rail"] else (0.22, (150, 185, 255))))
    if m["scoop_mark"]:
        scooped(cv, m)
    controls(cv, m, case)
    w, (px, pz), (lx, lz) = m["words"], m["power"]["at"], m["light"]["at"]
    raised = 0.05 if m["rail"] else 0.1                   # on the dark plastic the letters' faces show a little lighter
    bar = [(px + 4.6, pz - 0.42), (lx - 1.6, pz - 0.42), (lx - 1.6, pz + 0.42), (px + 4.6, pz + 0.42)]
    mark = coverage("snk_logo.svg", None, 400)
    sx, sz, sw = m["snk"]
    shapes = [(strokes(cv, "POWER", w["power"][:2], w["power"][2], 1.95, 0.42), 1.0, raised),
              (strokes(cv, "OPTION", w["option"][:2], w["option"][2], 1.95, 0.42), 1.0, raised),
              (strokes(cv, "A", w["a"], 2.5, 2.9, 0.5), 1.0, raised), (strokes(cv, "B", w["b"], 2.1, 2.9, 0.5), 1.0, raised),
              (lambda draw: draw.polygon([cv.p(*q) for q in bar], fill=255), 0.8, raised),
              (stamp(cv, mark, (sx, sz), sw * mark.height / mark.width), 1.3, raised * 0.6)]
    if not m["rail"]:
        for paint, _, _ in shapes:
            outlined(cv, paint, case)
        for i, x in enumerate(m["dots"]["x"]):
            for z in m["dots"]["z"]:
                cv.ellipse(x, z + m["dots"]["rise"] * i, 1.0, 1.0, mix(case, BLACK, 0.7) + (255,))
                cv.ellipse(x - 0.1, z + m["dots"]["rise"] * i + 0.15, 0.6, 0.6, mix(case, WHITE, 0.2) + (255,))
    moulded(cv, shapes, soft=0.12, power=0.11 if m["rail"] else 0.2)
    lens(cv, m, c, case)
    cv.paste(atlas)


# ---- The back ---------------------------------------------------------------------------------------------------------------

def back(atlas, m, c):
    """The back seen from behind: u is -x, so its left is the console's right."""
    case, b = c["case"], m["back"]
    cv = Canvas(L.REGIONS["back"], L.FACE_BOX, case)
    fallen(cv, case)
    dotted(cv, m)

    def rect(x0, x1, z0, z1, r):
        return rounded_rect(-x1, z0, -x0, z1, r)

    def groove(points, width=0.45):
        cv.line([(x + 0.15, z - 0.3) for x, z in points + points[:1]], mix(case, WHITE, 0.2) + (255,), width)
        cv.line(points + points[:1], mix(case, BLACK, 0.7) + (255,), width)
    groove(rect(*b["door"], 1.0))
    groove(rect(*b["panel"], 1.2), 0.25)
    x, z, r = b["coin"]
    groove(circle(-x, z, r))
    cv.poly(stadium(-x, z, 10.5, 1.5), mix(case, BLACK, 0.7) + (255,))
    for x, z in b["screws"]:
        cv.ellipse(-x, z, 2.6, 2.6, mix(case, BLACK, 0.45) + (255,))
        cv.ellipse(-x, z - 0.15, 1.9, 1.9, (12, 12, 15, 255))
    # The label: silver paper with SNK and bars for its small print, one corner cut on the Color's; the serial's strip, blank.
    x0, x1, z0, z1 = b["label"]
    paper = rect(x0, x1, z0, z1, 0.8)
    if b["cut"]:
        dx, dz = b["cut"]
        paper = [(-x1, z0), (-x0 - dx, z0), (-x0, z0 + dz), (-x0, z1), (-x1, z1)]
    cv.poly(paper, (183, 185, 192, 255))
    mark = coverage("snk_logo.svg", None, 300)
    width = 10.0
    ink = mark.resize((round(width * cv.sx), round(width * cv.sx * mark.height / mark.width)), Image.LANCZOS)
    px, py = cv.p(-x1 + 2.0, z1 - 2.0)
    cv.img.paste(Image.new("RGBA", ink.size, (22, 22, 26, 255)), (round(px), round(py)), ink)
    for k in range(2):
        cv.poly(rounded_rect(-x1 + 14.0, z1 - 3.2 - 1.8 * k, -x1 + 31.0, z1 - 2.3 - 1.8 * k, 0.2), (92, 93, 100, 255))
    row, n = z1 - 8.6, 0
    while row > z0 + 2.0:
        end = -x0 - 2.5 - (max(0.0, b["cut"][1] - (row - z0)) * b["cut"][0] / b["cut"][1] + 1.0 if b["cut"] else 0.0)
        cv.poly(rounded_rect(-x1 + 2.0, row - 0.35, end - (6.0 if n % 3 == 2 else 0.0), row + 0.35, 0.2), (122, 123, 131, 255))
        row, n = row - 1.85, n + 1
    cv.poly(rect(*b["serial"], 0.4), (196, 197, 202, 255))
    cv.paste(atlas)


def edge(atlas, m, c):
    """The walls' own strip, for the carbon pattern to run on round the edges."""
    cv = Canvas(L.REGIONS["edge"], L.EDGE_BOX, c["case"])
    dotted(cv, m)
    cv.paste(atlas)


# ---- The controls' tops -------------------------------------------------------------------------------------------------------

def tops(atlas, m, c):
    """The stick (the Color's a clear smoked cap over a square post, the Pocket's a black one with a raised disc), A and B's
    top (the Color's clear over a ring), OPTION's and POWER's."""
    key, clear = c["key"], m["rail"]
    b = L.STICK_BOX
    cv = Canvas(L.REGIONS["stick"], (-b, b, -b, b), mix(key, BLACK, 0.45))
    rings = ((8.6, 0.35, -1), (7.0, 0.0, 1), (6.4, 0.10, 1), (5.4, 0.16, 1), (4.4, 0.3, -1), (3.9, 0.08, 1))
    for r, k, sign in rings:
        cv.ellipse(0.0, 0.0, r, r, mix(key, WHITE if sign > 0 else BLACK, k) + (255,))
    glint = cv.layer()
    pen = ImageDraw.Draw(glint)
    for r, a0, a1, tone in ((6.55, 35, 150, 105), (5.0, 200, 330, 60)):
        cv.line([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(a0, a1, 5)], WHITE + (tone,), 0.5, pen)
    cv.over(glint.filter(ImageFilter.GaussianBlur(0.22 * cv.sx)))
    if clear:
        cv.poly(rounded_rect(-1.55, -1.55, 1.55, 1.55, 0.2), (112, 113, 120, 255))
    else:
        cv.ellipse(0.0, 0.0, 3.6, 3.6, mix(key, WHITE, 0.13) + (255,))
    cv.paste(atlas)

    b = L.BUTTON_BOX
    cv = Canvas(L.REGIONS["button"], (-b, b, -b, b), mix(key, BLACK, 0.3))
    for r, k in ((4.5, 0.04), (3.5, 0.17), (3.3, 0.11)) if clear else ((4.5, 0.03), (4.0, 0.08)):
        cv.ellipse(0.0, 0.0, r, r, mix(key, WHITE, k) + (255,))
    if clear:
        cv.ellipse(0.0, 0.0, 1.9, 1.9, mix(key, WHITE, 0.3) + (255,))
        cv.ellipse(0.0, 0.0, 0.85, 0.85, mix(key, WHITE, 0.45) + (255,))
    glint = cv.layer()                                     # its rounded edge shines, as in the photographs
    pen = ImageDraw.Draw(glint)
    for a0, a1, tone in ((60, 150, 120), (235, 325, 70)):
        cv.line([(3.95 * math.cos(math.radians(a)), 3.95 * math.sin(math.radians(a))) for a in range(a0, a1, 5)], WHITE + (tone,), 0.35, pen)
    cv.over(glint.filter(ImageFilter.GaussianBlur(0.14 * cv.sx)))
    cv.paste(atlas)
    for name, box in (("option", (-2.2, 2.2, -2.2, 2.2)), ("power", (-4.3, 4.3, -1.7, 1.7))):
        cv = Canvas(L.REGIONS[name], box, mix(key, WHITE, 0.1))
        cv.paste(atlas)


# ---- Bubble Barrage's world, for the label and the video -----------------------------------------------------------------------

# A bubble's colour, its grey on the Pocket, and the mark that tells it apart there.
BUBBLES = {"R": ("#F03848", 70, "bar"), "Y": ("#FFD028", 225, "dot"), "G": ("#38C860", 150, "ring"), "B": ("#3078F0", 40, "none"),
           "P": ("#B050E8", 110, "cross"), "O": ("#FF8828", 185, "bar")}


def sprite(kind, r, pocket):
    """A bubble r pixels in radius: shaded round, a highlight at its top left; on the Pocket in greys, with its mark."""
    s, colour, grey, mark = 4, *BUBBLES[kind]
    base = (grey,) * 3 if pocket else rgb(colour)
    n = 2 * r * s
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, n - 1, n - 1], fill=mix(base, BLACK, 0.45) + (255,))
    for k in range(6):
        t = k / 5
        q = (r - 1 - t * r * 0.45) * s
        cx, cy = r * s * (1 - 0.12 * t), r * s * (1 - 0.14 * t)
        d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=mix(base, WHITE, 0.30 * t) + (255,))
    ink = mix(base, BLACK if grey > 128 else WHITE, 0.6) + (255,)
    c, u = r * s, r * s * 0.34
    if pocket and mark == "bar":
        d.rectangle([c - u, c - u / 3, c + u, c + u / 3], fill=ink)
    elif pocket and mark == "cross":
        d.rectangle([c - u, c - u / 3, c + u, c + u / 3], fill=ink)
        d.rectangle([c - u / 3, c - u, c + u / 3, c + u], fill=ink)
    elif pocket and mark in ("dot", "ring"):
        d.ellipse([c - u, c - u, c + u, c + u], fill=ink if mark == "dot" else None, outline=ink, width=s)
    d.ellipse([r * s * 0.42, r * s * 0.36, r * s * 0.88, r * s * 0.74], fill=(255, 255, 255, 235))
    return img.resize((2 * r, 2 * r), Image.LANCZOS)


def place(img, picture, x, y):
    img.alpha_composite(picture, (max(0, round(x - picture.width / 2)), max(0, round(y - picture.height / 2))))


def backdrop(size, t=0.0):
    """Bubble Barrage's world: a bright sky, candy-coloured hills, a few bubbles drifting up."""
    w, h = size
    k = w / L.SCREEN_PX[0]
    top, low = np.array((70, 130, 240), np.float32), np.array((180, 232, 255), np.float32)
    a = np.linspace(0, 1, h)[:, None, None]
    img = Image.fromarray(np.broadcast_to(top + (low - top) * a, (h, w, 3)).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for cx, cy, r, colour in ((0.12, 1.22, 0.42, "#F890C0"), (0.88, 1.25, 0.46, "#FFC860"), (0.5, 1.42, 0.62, "#70D890")):
        d.ellipse([w * cx - r * w, h * cy - r * w, w * cx + r * w, h * cy + r * w], fill=rgb(colour) + (255,))
        q = r * 0.86
        d.ellipse([w * cx - q * w, h * cy - q * w, w * cx + q * w, h * cy + q * w], fill=mix(rgb(colour), WHITE, 0.18) + (255,))
    for i, kind in enumerate("RYGBPOYR"):
        r = max(2, round((5 + 3 * (i % 3)) * k))
        y = (h * (0.15 + 0.13 * i) - t * (0.5 + 0.12 * (i % 3)) * k) % (h + 4 * r) - 2 * r
        x = w * ((0.09 + 0.37 * i) % 1.0) + math.sin(t / 9 + i) * 3 * k
        bubble = sprite(kind, r, False)
        if y > r and r < x < w - r:
            place(img, bubble, x, y)
    return img


# ---- The cartridge's label ---------------------------------------------------------------------------------------------------

def label(atlas, made_up, c):
    """The cartridge's back: Bubble Barrage's logo over its bubbles, NEOGEO POCKET along its top."""
    cv = Canvas(L.REGIONS["label"], (-L.CART["width"] / 2, L.CART["width"] / 2, 0.0, L.CART["height"]), (47, 48, 54))
    x0, x1, z0, z1 = L.LABEL
    cv.poly(rounded_rect(x0 - 0.4, z0 - 0.4, x1 + 0.4, z1 + 0.4, 1.4), (20, 20, 24, 255))
    cv.poly(rounded_rect(x0, z0, x1, z1, 1.2), (28, 29, 34, 255))
    (px0, py0), (px1, py1) = cv.p(x0, z1 - 4.6), cv.p(x1, z0)
    w, h = round(px1 - px0), round(py1 - py0)
    art = backdrop((w, h)).convert("RGBA")
    title = Image.open(os.path.join(made_up, "library", "media", "arcade", "logos", GAME + ".png")).convert("RGBA")
    k = min(w * 0.86 / title.width, h * 0.8 / title.height)
    title = title.resize((round(title.width * k), round(title.height * k)), Image.LANCZOS)
    art.alpha_composite(title, ((w - title.width) // 2, (h - title.height) // 2))
    cv.img.paste(art, (round(px0), round(py0)))
    logo = pocket_logo(round(19.0 * cv.sx), (232, 232, 236), c["orange"])
    px, py = cv.p(x0 + 1.2, z1 - 0.35)
    cv.img.alpha_composite(logo, (round(px), round(py)))
    for k in range(3):                                     # the grip's ridges over the label
        cv.poly(rounded_rect(-15.0, 38.4 + 1.1 * k, 15.0, 38.9 + 1.1 * k, 0.2), (28, 29, 33, 255))
    cv.paste(atlas)


def swatches(atlas, c):
    d = ImageDraw.Draw(atlas)
    tones = dict(case=c["case"], deep=mix(c["case"], BLACK, 0.55), gap=mix(c["case"], BLACK, 0.85), key=c["key"], glass=c["glass"],
                 lit=(255, 48, 38), led_off=(46, 14, 15), cart=(47, 48, 54), slot=(15, 15, 18), metal=(150, 151, 156))
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 12, y - 12, x + 12, y + 12], fill=tones[name])


def main():
    made_up, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    for kind, m in L.MODELS.items():
        c = colours(m)
        atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), c["case"])
        face(atlas, m, c)
        back(atlas, m, c)
        edge(atlas, m, c)
        tops(atlas, m, c)
        label(atlas, made_up, c)
        swatches(atlas, c)
        atlas.save(os.path.join(out, f"{kind}_print.png"), optimize=True)
        Image.new("RGB", L.VIDEO_PX, c["lcd_off"]).save(os.path.join(out, f"{kind}_screen.png"), optimize=True)


if __name__ == "__main__":
    main()
