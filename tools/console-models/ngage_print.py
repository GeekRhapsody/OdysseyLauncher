"""The N-Gage card's printing and its screen, for the console theme's N-Gage model (ngage.py). ngage_layout.py has the
measurements and where each part is in the atlas.

Writes two images into a folder:
- ngage_print.png: the face seen square on (the grey shell, the silver panel's pyramids, the black lens with NOKIA and
  N-GAGE and the LCD's dark surround, every key's top in its dark gap, 5's and 7's bronze marks), the back seen from
  behind (its raised line, its pips, NOKIA), the sides unrolled in two strips (the black band along the top with the
  earpiece's and the microphone's hollows, the ends' black panels with the power key and the sockets, the bottom's plate
  and its two sockets), the D-pad's disc and swatches.
- ngage_screen.png: the LCD switched off: the texture of the model's `video` material, shown while its video doesn't
  play, and the video's first and last frames.

The lettering and the keys' shapes are the real ones, traced from Evan-Amos's public domain photograph
(ngage_lettering.svg), and the panel's pattern is that photograph's own (ngage_panel.png).

The screen's drawing is shared with ngage_video.py: the start-up (boot()) and the menu (menu()).

Run it with the system Python (Pillow, numpy, scipy):

    python tools/console-models/ngage_print.py artifacts/ngage
"""

import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngage_layout as L  # noqa: E402
from gba_print import FONTS, Canvas, mix, moulded, rgb  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}


def loops_mask(size, place, loops):
    """What closed loops enclose, a loop inside another a hole in it."""
    mask = Image.new("1", size, 0)
    for loop in loops:
        one = Image.new("1", size, 0)
        ImageDraw.Draw(one).polygon([place(x, z) for x, z in loop], fill=1)
        mask = ImageChops.logical_xor(mask, one)
    return mask.convert("L")


def stamp(cv, name, colour):
    cv.img.paste(colour + (255,), (0, 0), loops_mask(cv.img.size, cv.p, L.shapes(name)))


def soft_line(cv, points, colour, width, alpha, blur=0.0):
    """A line laid over the canvas, alpha strong, its edges blurred by blur millimetres."""
    mask = Image.new("L", cv.img.size, 0)
    cv.line(points, 255, width, ImageDraw.Draw(mask))
    on = np.asarray(mask, np.float32) * alpha
    if blur:
        on = gaussian_filter(on, blur * cv.sx)
    cv.img.paste(colour + (255,), (0, 0), Image.fromarray(on.astype(np.uint8)))


# ---- The face ----------------------------------------------------------------------------------------------------------

def panel(cv):
    """The silver panel: the photograph's pattern in its own two tones, inside its line and up over the top edge."""
    grey = Image.open(os.path.join(L.HERE, "ngage_panel.png")).convert("L")
    (x0, y0), (x1, y1) = cv.p(-41.0, 69.0), cv.p(41.0, 3.0)
    tone = np.asarray(grey.resize((round(x1 - x0), round(y1 - y0)), Image.BICUBIC), np.float32) / 255.0
    over = cv.p(0.0, 67.1)[1] - y0                         # over the top edge the photograph stops: its last rows again,
    rows = np.arange(-round(y0), tone.shape[0])            # upside down, paler as the edge turns up to the light
    tone = tone[np.where(rows < over, 2 * over - rows, rows).astype(int).clip(0, tone.shape[0] - 1)]
    tone += (0.86 - tone) * np.clip((over - rows) / (2.4 * cv.sz), 0.0, 0.8)[:, None]
    dark, light = (np.array(C[name], np.float32) for name in ("panel_dark", "panel_light"))
    drawn = Image.fromarray(np.clip(dark + (light - dark) * tone[..., None], 0, 255).astype(np.uint8))
    sheet = Image.new("RGB", cv.img.size)
    sheet.paste(drawn, (round(x0), 0))
    line = L.shapes("panel")[0]
    mask = Image.new("L", cv.img.size, 0)
    cv.poly(line + [(31.0, 72.0), (-31.0, 72.0)], 255, ImageDraw.Draw(mask))
    cv.img.paste(sheet, (0, 0), mask)
    cv.line([(-31.0, 72.0)] + line + [(31.0, 72.0)], C["moat"], 0.36)


def lens(cv):
    outline = L.lens_outline()
    top = L.LENS_HALF[0][0]
    soft_line(cv, outline + outline[:1], C["panel_light"], 0.7, 0.5, 0.12)          # the slope down to it catches the light
    cv.poly(outline, C["lens"])
    cv.poly([(-top, 66.5), (top, 66.5), (top, 72.0), (-top, 72.0)], C["lens"])
    x0, x1, z0, z1 = L.SURROUND
    cv.poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], C["surround"])
    for name, colour in (("nokia", "white"), ("n", "red"), ("gage", "white")):
        stamp(cv, name, C[colour])


def keys(cv):
    """Every key: its dark gap, its top a little lighter at its upper edge, its legend."""
    outlines = {name: L.shapes("key_" + name)[0] for name in L.KEYS}
    for ring in outlines.values():
        cv.line(ring + ring[:2], C["moat"], 2 * L.MOAT)
        for x, z in ring:
            cv.ellipse(x, z, L.MOAT, L.MOAT, C["moat"])
    for ring in outlines.values():
        cv.poly(ring, C["key"])
    moulded(cv, [(lambda d: [cv.poly(ring, 255, d) for ring in outlines.values()], 0.55, 0.0)], soft=0.28, power=0.16)
    for name, ((x, z), r) in L.DOME_RINGS.items():
        mask = Image.new("L", cv.img.size, 0)
        cv.ellipse(x, z, r, r, None, 255, 0.12, ImageDraw.Draw(mask))
        inside = Image.new("L", cv.img.size, 0)
        cv.poly(outlines[name], 255, ImageDraw.Draw(inside))
        cv.img.paste(mix(C["key"], (0, 0, 0), 0.35) + (255,), (0, 0), ImageChops.multiply(mask, inside))
    for name in L.KEYS:
        stamp(cv, "ink_" + name, C[name] if name in ("call", "end") else C["bronze" if name in L.DOMES else "ink"])


def face(atlas):
    cv = Canvas(L.REGIONS["face"], L.FACE_BOX, C["frame"])
    shield = L.shapes("shield")[0]
    soft_line(cv, shield, mix(C["frame"], (0, 0, 0), 0.55), 0.3, 0.8, 0.05)
    soft_line(cv, [(x + 0.25, z - 0.25) for x, z in shield], mix(C["frame"], (255, 255, 255), 0.3), 0.25, 0.5, 0.08)
    panel(cv)
    lens(cv)
    keys(cv)
    x, z = L.DPAD["at"]
    cv.ellipse(x, z, L.DPAD["moat"], L.DPAD["moat"], C["moat"])
    pips = [lambda d, p=p: cv.ellipse(*p, 0.55, 0.55, 255, draw=d) for p in L.DOTS]
    moulded(cv, [(pip, 0.5, 0.0) for pip in pips], soft=0.16, power=0.6)
    cv.paste(atlas)


def dpad(atlas):
    """The D-pad's disc: spun metal, whose sheen runs out from its middle in soft beams; its marks in bronze."""
    x, z = L.DPAD["at"]
    r = L.DPAD["r"]
    cv = Canvas(L.REGIONS["dpad"], (x - r, x + r, z - r, z + r), C["disc"])
    w, h = cv.img.size
    b, a = np.mgrid[0:h, 0:w]
    a, b = (a + 0.5) / w * 2 - 1, 1 - (b + 0.5) / h * 2
    angle, out = np.arctan2(b, a), np.minimum(1.0, np.hypot(a, b))
    sheen = np.interp(np.degrees(angle) % 360, range(0, 361, 20), L.DPAD_SHEEN + L.DPAD_SHEEN[:1])
    tone = 1.0 + (sheen - 1.0) * np.minimum(1.0, out / 0.45) - 0.10 * np.clip((out - 0.9) / 0.1, 0, 1) * (0.5 - 0.5 * b)
    drawn = np.clip(np.array(C["disc"], np.float32) * tone[..., None], 0, 255).astype(np.uint8)
    cv.img.paste(Image.fromarray(drawn), (0, 0))
    stamp(cv, "ink_dpad", C["bronze"])
    cv.paste(atlas)


# ---- The back, from behind (across: -x) --------------------------------------------------------------------------------

def back(atlas):
    x0, x1, z0, z1 = L.FACE_BOX
    cv = Canvas(L.REGIONS["back"], (-x1, -x0, z0, z1), C["back"])
    size = cv.img.size
    ring = L.catmull_rom(L.PAD, 6, closed=False)
    inside = Image.new("L", size, 0)
    cv.poly(ring + [(-x, z) for x, z in reversed(ring)], 255, ImageDraw.Draw(inside))
    across = np.abs(np.linspace(-x1, -x0, size[0]))[None, :]
    fade = np.clip((across - 20.0) / 14.0, 0.0, 1.0)                    # the line dies away towards the middle
    sunk = np.exp(-distance_transform_edt(np.asarray(inside) > 0) / (2.5 * cv.sx))      # and the step inside it, slowly
    step = Image.fromarray((np.asarray(inside, np.float32) * fade * sunk).astype(np.uint8))
    pips = [(side * x, z, r) for (x, z), r in L.PIPS for side in (1, -1)]
    word = L.shapes("nokia")
    a0, a1 = min(x for loop in word for x, _ in loop), max(x for loop in word for x, _ in loop)
    b0, b1 = min(z for loop in word for _, z in loop), max(z for loop in word for _, z in loop)
    (u0, u1), (v0, v1) = L.BACK_NOKIA["x"], L.BACK_NOKIA["z"]
    big = [[(u0 + (x - a0) / (a1 - a0) * (u1 - u0), v0 + (z - b0) / (b1 - b0) * (v1 - v0)) for x, z in loop] for loop in word]

    def edges(d):
        for loop in big:
            cv.line(loop + loop[:2], 255, 0.36, d)

    moulded(cv, [(lambda d: d.bitmap((0, 0), step, fill=255), 0.55, 0.0),
                 (lambda d: [cv.ellipse(x, z, r, r, 255, draw=d) for x, z, r in pips], 0.5, 0.0), (edges, -0.36, 0.0)], soft=0.16, power=0.5)
    latch(cv)
    cv.paste(atlas)


def latch(cv):
    """The cover's catch: a black bar in a shallow hollow at the bottom's middle."""
    m = L.LATCH
    half, low, high = m["hollow"]
    cv.ellipse(0.0, (low + high) / 2, half, (high - low) / 2, mix(C["back"], (255, 255, 255), 0.14))
    bend = [m["sag"] * (t * t) for t in (k / 6 for k in range(-6, 7))]
    xs = [m["half"] * k / 6 for k in range(-6, 7)]
    (z0, z1), w = m["z"], 0.9
    bar = [(x, z0 + b) for x, b in zip(xs, bend)] + [(x, z1 + b) for x, b in reversed(list(zip(xs, bend)))]
    cv.poly(bar, C["hole"])
    cv.line(bar + bar[:2], C["hole"], w)
    cv.poly([(x * 0.98, z) for x, z in bar], C["band"])


# ---- The sides, unrolled (across: s, the distance round from the top's middle; down: y, back from the face) ---------------

class Side(Canvas):
    """A strip of the sides: x is s, z is -y."""

    def __init__(self, region, s0, s1):
        super().__init__(L.REGIONS[region], (s0, s1, -L.SIDE_Y[1], -L.SIDE_Y[0]), C["frame"])

    def block(self, s, y, colour, r=0.0):
        mask = Image.new("L", self.img.size, 0)
        a, b = self.p(s[0], -y[0]), self.p(s[1], -y[1])
        ImageDraw.Draw(mask).rounded_rectangle([a[0], a[1], b[0], b[1]], radius=r * self.sx, fill=255)
        self.img.paste(colour + (255,), (0, 0), mask)


def hollow(cv, s, y, half, hole, up):
    """An eye-shaped hollow with a hole in its middle: its far lip (up: the way it leans) catching the light."""
    mid, reach = (s[0] + s[1]) / 2, (s[1] - s[0]) / 2
    ts = [k / 16 for k in range(-16, 17)]
    lid = [(mid + reach * t, half * (1 - t * t)) for t in ts]
    eye = [(a, -y + b) for a, b in lid] + [(a, -y - b) for a, b in reversed(lid)]
    cv.poly(eye, mix(C["band"], (0, 0, 0), 0.55))
    cv.poly([(a, -y - up * b * 0.95) for a, b in lid] + [(a, -y - up * b * 0.25) for a, b in reversed(lid)], mix(C["band"], (255, 255, 255), 0.30))
    cv.ellipse(mid, -y + up * half * 0.25, hole, half * 0.55, C["hole"])


def sides(atlas):
    """The two strips: the top's, with both ends, and the bottom's."""
    whole = L.around(L.outline())[1]
    cv = Side("side_top", -L.SPLIT - 1.0, L.SPLIT + 1.0)
    cv.block((-L.SPLIT - 2, L.SPLIT + 2), (L.FOOT, 20.0), C["back"])
    cv.block((-32.0, 32.0), (-1.0, 4.0), mix(C["panel_dark"], C["panel_light"], 0.78))
    cv.block((-32.0, 32.0), (2.2, 4.0), mix(C["panel_dark"], C["panel_light"], 0.35))                    # turned away from the light
    cv.block((-L.LENS_HALF[0][0], L.LENS_HALF[0][0]), (-1.0, 4.0), C["lens"])
    front = L.BAND["front"]
    seam = [(-s, -y) for s, y in reversed(front)] + [(s, -y) for s, y in front]
    cv.poly([(s, y) for s, y in seam] + [(front[-1][0], -L.BAND["back"]), (-front[-1][0], -L.BAND["back"])], C["band"])
    (s0, s1), (y0, y1) = L.END["s"], L.END["y"]
    for side in (1, -1):
        ends = sorted((side * (s0 - 6.0), side * s1))
        cv.block(ends, (y0, y1), C["band"], L.END["r"])
        inner = sorted((side * (s0 + 1.5), side * (s1 - 1.8)))
        cv.block(inner, (y0 + 1.1, y1 - 1.1), mix(C["band"], (255, 255, 255), 0.07), 3.4)
        soft_line(cv, [(side * s0, -y0), (side * s0, -y1)], C["hole"], 0.4, 0.8, 0.1)
    for k, y in enumerate(L.EYES["y"]):
        hollow(cv, L.EYES["s"], y, L.EYES["half"], L.EYES["hole"], 1 if k == 0 else -1)
    p, (rs, ry) = L.POWER, L.POWER["r"]
    cv.ellipse(p["s"], -p["y"], rs + 0.3, ry + 0.3, C["hole"])
    cv.ellipse(p["s"], -p["y"], rs, ry, mix(C["band"], (255, 255, 255), 0.10))
    cv.ellipse(p["s"], -p["y"], rs * 0.6, ry * 0.6, None, mix(C["band"], (255, 255, 255), 0.32), 0.22)
    cv.line([(p["s"], -p["y"] - 0.75), (p["s"], -p["y"] + 0.75)], mix(C["band"], (255, 255, 255), 0.32), 0.3)
    port = L.PORT
    cv.block(port["s"], port["y"], C["hole"], 0.3)
    cv.block((port["s"][0] + 0.7, port["s"][1] - 0.5), (port["y"][0] + 0.5, port["y"][1] - 0.6), C["metal"], 0.2)
    for s, y, r in (port["charger"], port["hole"]):
        cv.ellipse(s, -y, r, r, C["hole"])
        cv.ellipse(s, -y, r * 0.35, r * 0.35, mix(C["hole"], C["metal"], 0.5 if r > 1 else 0.0))
    cv.paste(atlas)

    cv = Side("side_foot", L.SPLIT - 1.0, whole - L.SPLIT + 1.0)
    cv.block((0.0, whole), (L.FOOT, 20.0), C["back"])
    soft_line(cv, [(0.0, -L.FOOT), (whole, -L.FOOT)], mix(C["frame"], (0, 0, 0), 0.6), 0.28, 0.75, 0.05)
    at = lambda s: s % whole                                                           # noqa: E731
    p = L.PLATE
    a, b = at(p["s"][0]), at(p["s"][1])
    cv.block((a - 0.25, b + 0.25), (p["y"][0] - 0.25, p["y"][1] + 0.25), mix(C["frame"], (0, 0, 0), 0.55), 4.4)
    cv.block((a, b), p["y"], mix(C["frame"], (0, 0, 0), 0.12), 4.2)
    y = sum(p["y"]) / 2
    cv.line([(a, -y), (b, -y)], mix(C["frame"], (0, 0, 0), 0.5), 0.25)
    for s, rings in ((at(p["white"]), (("hole", 1.12), ("white", 1.0), ("frame", 0.45))), (at(p["jack"]), (("hole", 1.0), ("frame", 0.62), ("hole", 0.45)))):
        for name, k in rings:
            cv.ellipse(s, -y, p["r"] * k, p["r"] * k, C[name])
    cv.block((at(L.SLOT["s"][0]), at(L.SLOT["s"][1])), L.SLOT["y"], C["hole"], 2.0)
    cv.block((at(L.SLOT["s"][0]) + 0.6, at(L.SLOT["s"][1]) - 0.6), (L.SLOT["y"][0] + 1.4, L.SLOT["y"][1] - 0.5), C["band"], 1.5)
    cv.paste(atlas)


# ---- The screen --------------------------------------------------------------------------------------------------------

def words(d, x, y, s, size, fill, name="arialbd.ttf", anchor="mm"):
    d.text((x, y), s, font=ImageFont.truetype(FONTS + name, size), fill=fill, anchor=anchor)


def boot(t):
    """The start-up, t frames in: NOKIA alone, coming up blue on white."""
    img = Image.new("RGB", L.SCREEN_PX, (255, 255, 255))
    loops = L.shapes("nokia")
    x0, x1 = min(x for q in loops for x, _ in q), max(x for q in loops for x, _ in q)
    z0, z1 = min(z for q in loops for _, z in q), max(z for q in loops for _, z in q)
    big, k = 4, 4 * 122 / (x1 - x0)
    size = (L.SCREEN_PX[0] * big, L.SCREEN_PX[1] * big)
    mask = loops_mask(size, lambda x, z: (size[0] / 2 + (x - (x0 + x1) / 2) * k, size[1] / 2 - (z - (z0 + z1) / 2) * k), loops)
    mask = mask.resize(L.SCREEN_PX, Image.LANCZOS).point(lambda v: round(v * L.smooth(t / 10)))
    img.paste((18, 60, 150), (0, 0), mask)
    return img


ICONS = ("Phone", "Contacts", "Calendar", "Messages", "Media", "Extras", "Tools", "Profiles", "Vermilion")
BLUE, NAVY, LILAC = (30, 40, 110), (16, 22, 66), (170, 170, 252)


def icon(d, name, x, y):
    """A menu icon, our own, about 26 pixels across, its middle at (x, y)."""
    if name == "Phone":
        d.rounded_rectangle([x - 6, y - 12, x + 6, y + 12], 3, fill=(70, 96, 190), outline=NAVY)
        d.rectangle([x - 4, y - 8, x + 4, y - 1], fill=(206, 226, 250))
        for k in range(6):
            d.rectangle([x - 4 + 3 * (k % 3), y + 2 + 4 * (k // 3), x - 3 + 3 * (k % 3), y + 3 + 4 * (k // 3)], fill=(230, 236, 250))
    elif name == "Contacts":
        d.rectangle([x - 11, y - 9, x + 11, y + 10], fill=(206, 160, 60), outline=(90, 60, 20))
        d.rectangle([x - 8, y - 7, x - 1, y + 7], fill="white")
        d.rectangle([x + 1, y - 7, x + 8, y + 7], fill="white")
        for k in range(4):
            d.line([(x - 7, y - 4 + 3 * k), (x - 2, y - 4 + 3 * k)], fill=(120, 130, 150))
            d.line([(x + 2, y - 4 + 3 * k), (x + 7, y - 4 + 3 * k)], fill=(120, 130, 150))
    elif name == "Calendar":
        d.rectangle([x - 10, y - 10, x + 10, y + 11], fill="white", outline=NAVY)
        d.rectangle([x - 10, y - 10, x + 10, y - 4], fill=(214, 50, 40), outline=NAVY)
        for k in range(12):
            d.rectangle([x - 7 + 4 * (k % 4), y - 1 + 4 * (k // 4), x - 5 + 4 * (k % 4), y + 1 + 4 * (k // 4)], fill=(150, 160, 190))
    elif name == "Messages":
        d.rectangle([x - 12, y - 6, x + 12, y + 9], fill=(250, 246, 214), outline=NAVY)
        d.line([(x - 12, y - 6), (x, y + 3), (x + 12, y - 6)], fill=NAVY)
    elif name in ("Media", "Extras", "Tools"):
        d.polygon([(x - 12, y - 8), (x - 3, y - 8), (x - 1, y - 5), (x + 12, y - 5), (x + 12, y + 10), (x - 12, y + 10)], fill=(248, 208, 80),
                  outline=(130, 96, 20))
        if name == "Media":
            d.polygon([(x - 3, y - 2), (x + 6, y + 3), (x - 3, y + 8)], fill=(200, 60, 40))
        elif name == "Extras":
            d.ellipse([x - 5, y - 3, x + 5, y + 7], fill=(60, 150, 80))
        else:
            d.line([(x - 5, y + 7), (x + 5, y - 2)], fill=(70, 90, 150), width=3)
    elif name == "Profiles":
        for k, colour in enumerate(((60, 90, 200), (250, 200, 60), (60, 90, 200), (250, 200, 60))):
            d.pieslice([x - 11, y - 11, x + 11, y + 11], 90 * k, 90 * k + 90, fill=colour, outline=NAVY)
    else:                                                  # the game: a red biplane
        d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=(96, 164, 226), outline=NAVY)
        d.rectangle([x - 10, y - 4, x + 10, y], fill=(206, 40, 28))
        d.polygon([(x - 2, y - 10), (x + 2, y - 10), (x + 3, y + 6), (x, y + 9), (x - 3, y + 6)], fill=(206, 40, 28))
        d.rectangle([x - 5, y + 5, x + 5, y + 7], fill=(206, 40, 28))
        d.rectangle([x - 1, y - 6, x + 1, y - 2], fill=(180, 216, 246))


def menu(at, pressed=False):
    """The phone's menu, three by three, the frame round the icon `at`: the layout of Nokia's Series 60 as a review of
    the N-Gage shows it, with icons of our own."""
    img = Image.new("RGB", L.SCREEN_PX, (255, 255, 255))
    d = ImageDraw.Draw(img)
    for y in range(28, 43):
        d.line([(0, y), (175, y)], fill=mix(BLUE, NAVY, (y - 28) / 14))
    for k in range(5):                                     # the signal's bars
        d.rectangle([3, 5 + 5 * k, 5 + 2 * (4 - k), 7 + 5 * k], fill=BLUE)
    d.ellipse([20, 4, 46, 30], fill=(236, 240, 252), outline=NAVY)
    for k in range(9):
        d.rectangle([26 + 6 * (k % 3), 10 + 6 * (k // 3), 28 + 6 * (k % 3), 12 + 6 * (k // 3)], fill=((210, 60, 44), (60, 90, 200), (60, 150, 80))[k % 3])
    words(d, 54, 16, "Menu", 18, (0, 0, 0), "ARIALNB.TTF", "lm")
    for k, name in enumerate(ICONS):
        x, y = 30 + 58 * (k % 3), 64 + 47 * (k // 3)
        if k == at:
            d.rectangle([x - 28, y - 17, x + 28, y + 26], fill=LILAC if pressed else (255, 255, 255), outline=(0, 0, 0))
        icon(d, name, x, y - 2)
        words(d, x, y + 19, name, 12, (0, 0, 0), "ARIALN.TTF")
    words(d, 4, 199, "Options", 14, (0, 0, 0), "arialbd.ttf", "lm")
    words(d, 172, 199, "Exit", 14, (0, 0, 0), "arialbd.ttf", "rm")
    return img


def frame(content, level):
    """The LCD as the video shows it: content (its pixels, or None) at level, 0 off to 1 lit, over the grey it is unlit."""
    size = (L.SCREEN_PX[0] * L.VIDEO_SCALE, L.SCREEN_PX[1] * L.VIDEO_SCALE)
    off = Image.new("RGB", size, C["lcd"])
    if content is None or level <= 0.0:
        return off
    return Image.blend(off, content.convert("RGB").resize(size, Image.NEAREST), min(1.0, level))


def main(out):
    os.makedirs(out, exist_ok=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["frame"])
    for draw in (face, dpad, back, sides):
        draw(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 16, y - 16, x + 15, y + 15], fill=C[name])
    atlas.save(os.path.join(out, "ngage_print.png"), optimize=True)
    frame(None, 0.0).resize((44, 52), Image.LANCZOS).save(os.path.join(out, "ngage_screen.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[-1])
