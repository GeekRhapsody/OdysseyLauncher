"""The Wii U card's printing (wiiu_print.png, wiiu_parts.png) and its screen at rest (wiiu_still.png), for the console theme's model
(wiiu.py, wiiu_pad.py).

Two images, laid out as wiiu_layout.REGIONS and PARTS say, each face in millimetres as the model's planar UVs map it. `print`: the
console's front, back, top and right side, Nintendo's name on its top, the plate on the GamePad's back, and swatches. `parts`: the
GamePad's face, its keys, the disc's label (a made-up game, Whirligig Karts), and swatches. The still is wiiu_screens.py's first
frame, the Wii U Menu. Wii U is wiiu_logo.svg and Nintendo's name nintendo_logo.svg (Wikimedia Commons, public domain). Make the
made-up games' library and the paintings first (tools/made-up-games/README.md; paintings.py), then run it with the system Python
(Pillow, ImageMagick):

    python tools/console-models/wiiu_print.py artifacts/made-up-games <out folder>
"""

import functools
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wiiu_layout as L  # noqa: E402
import wiiu_screens  # noqa: E402
from n64_print import coverage, name  # noqa: E402
from ps4_print import filled  # noqa: E402
from windows_pc_print import Region, mix  # noqa: E402
from xbox_print import stamped, swatches  # noqa: E402

BLACK, SHEEN = (13, 13, 16), (84, 87, 98)
FRONT = (32, 33, 38)
INK, FAINT = (176, 179, 186), (104, 107, 115)
SEAM = (3, 3, 4)
LABEL = "GOTHICB.TTF"                             # Century Gothic: the round capitals of its lettering
TONES = dict(gloss=L.GLOSS, seam=SEAM, dark=(5, 5, 6), under=(20, 20, 23), slot=(8, 8, 9), sync=(206, 24, 58), bowl=(30, 30, 35), blue=(70, 140, 255), white=(250, 250, 255), rubber=(26, 26, 29),
             eject=(27, 27, 31), feet=(66, 68, 75))
PART_TONES = dict(gloss=L.GLOSS, back=(92, 94, 101), key=(122, 125, 134), cap=(104, 107, 115), cap_top=(126, 129, 138), dark=(5, 5, 6), stand=(96, 98, 105), seam=(6, 6, 7),
                  metal=(205, 208, 214), side=(40, 41, 46))


@functools.cache
def logo():
    """Wii U's ink, without the trade mark's TM after it."""
    ink = coverage("wiiu_logo.svg", None, 500).point(lambda v: min(255, round(v * 1.12)))
    return ink.crop((0, 0, round(ink.width * 88.3 / 94.2), ink.height))


# ---- The console -----------------------------------------------------------------------------------------------------------------

def front_light(i, j):
    """The front: a soft light along the edge beside the slot, as the photograph of one standing shows, fading down as it stands."""
    return mix(FRONT, SHEEN, 0.95 * L.swell(1 - j / 0.32) * (1 - 0.35 * i) + 0.32 * L.swell(1 - 1.3 * i) + 0.12)


def front():
    """The front, across from its left and down from its top: the light on it, its seams, its lettering."""
    reg = filled(L.REGIONS["front"], 2 * L.HALF, L.HEIGHT, front_light)
    at = lambda x, z: (x + L.HALF, L.HEIGHT - z)  # noqa: E731
    (x0, x1), (z0, z1), s = L.FLAP["x"], L.FLAP["z"], L.FLAP["slant"]
    plan = [(x0 + s, z0), (x1 - s * 0.4, z0), (x1 - s, z1 - 2.6), (x1 - s - 2.6, z1), (x0 + 1.6, z1), (x0, z1 - 1.6)]
    reg.line([at(*p) for p in plan + plan[:1]], SEAM, 0.55)
    reg.line([at(x0 + s, z0 - 0.35), at(x1 - s * 0.4, z0 - 0.35)], SEAM, 0.8)
    reg.line([at(x0 + 2.0, z1 - 0.55), at(x1 - s - 2.8, z1 - 0.55)], FAINT, 0.22)
    left = L.EJECT["at"][0]
    for word, x, z in (("DISC", left, L.TEXT["disc"]), ("EJECT", left, L.TEXT["eject"]), ("POWER", left, L.TEXT["power"]), ("SYNC", L.SYNC["at"][0], L.TEXT["sync"])):
        reg.text(word, LABEL, 1.95, *at(x, z), INK)
    for spot in ("disc", "power"):
        reg.circle(*at(*L.LIGHTS[spot]), L.LIGHTS["r"], (3, 3, 4), outline=(46, 47, 53), width=0.2)
    x, r = L.POWER["at"][0], L.POWER["r"]
    X, Y = at(x, L.POWER["at"][1])
    reg.circle(X, Y, r, mix(FRONT, SHEEN, 0.10), outline=SEAM, width=0.4)
    reg.draw.arc(reg.box(X - 2.0, Y - 2.0, X + 2.0, Y + 2.0), -62, 242, fill=INK, width=reg.width(0.6))
    reg.line([(X, Y - 2.4), (X, Y - 0.1)], INK, 0.6)
    a, b, c, d = L.LOGO
    stamped(reg, logo(), at((a + b) / 2, (c + d) / 2), (b - a, d - c), INK)
    return reg


def grille(reg, box, rows, columns, ink=SEAM, edge=(52, 53, 60), gap=(2.2, 1.5)):
    """Slots in rows and columns filling a box (x0, y0, x1, y1, down), each with its lower lip lit."""
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + gap[0]) / columns, (y1 - y0 + gap[1]) / rows
    for i in range(columns):
        for j in range(rows):
            x, y = x0 + i * w, y0 + j * h
            reg.rect_(x, y, x + w - gap[0], y + h - gap[1] + 0.3, edge, 0.5)
            reg.rect_(x, y, x + w - gap[0], y + h - gap[1], ink, 0.5)


def back():
    """The back seen from behind: the fan's grille, the ports, the seam round the cover."""
    reg = filled(L.REGIONS["back"], 2 * L.HALF, L.HEIGHT, lambda i, j: mix(FRONT, SHEEN, 0.34 * L.swell(1 - j * 1.6)))
    down = lambda z: L.HEIGHT - z  # noqa: E731
    reg.rect_(84.8, down(43.9), 133.0, down(1.6), None, 1.6, outline=SEAM, width=0.45)
    V = L.VENT
    grille(reg, (V["x"][0], down(V["z"][1]), V["x"][1], down(V["z"][0])), V["rows"], V["columns"])
    tones = dict(ac=(226, 190, 28), av=(20, 20, 23), sensor=(196, 66, 26), hdmi=(120, 122, 128), usb=(150, 152, 158))
    for port, (x0, x1, z0, z1) in L.PORTS.items():
        reg.rect_(x0 - 0.7, down(z1) - 0.7, x1 + 0.7, down(z0) + 0.7, SEAM, 0.4)
        reg.rect_(x0, down(z1), x1, down(z0), tones[port], 0.6)
        if port != "usb":
            reg.rect_(x0 + 2.0, down(z1) + 1.6, x1 - 2.0, down(z0) - 1.6, (8, 8, 9), 0.6)
    x0, x1, z0, z1 = L.PORTS["usb"]
    for k in (0, 1):
        y = down(z1) + 1.0 + k * 7.6
        reg.rect_(x0 + 1.0, y, x1 - 1.0, y + 5.6, (8, 8, 9))
        reg.rect_(x0 + 2.0, y + 2.9, x1 - 2.0, y + 4.9, (52, 70, 120))
    reg.line([(135.2, 0.0), (135.2, down(1.0)), (172.0, down(1.0))], SEAM, 0.3)
    return reg


def top_light(i, j):
    """The flat of its top, i along it from its front, j across from its left: a soft window of light, as its gloss shows a room."""
    edge = L.along(L.BANDS, 90.0)
    window = 1.35 * L.swell(1 - abs(i - 0.30 - 0.55 * j) / 0.42) - 0.3
    fade = L.swell(j / 0.10) * L.swell((1 - j) / 0.10)
    return mix((0, 0, 0), L.GLOSS, edge * (1.0 + 0.55 * window * fade))


def top():
    """Its top, lying on its left side in the texture: along it from its front, across from its left."""
    x0, x1 = L.TOP
    reg = filled(L.REGIONS["top"], L.DEPTH, x1 - x0, top_light)
    for a, b in L.TOP_VENTS["x"]:
        y0, y1 = L.TOP_VENTS["y"]
        grille(reg, (y0 - 0.6, a - x0 - 0.5, y1 + 0.6, b - x0 + 0.5), 1, L.TOP_VENTS["count"], ink=(6, 6, 7), edge=(6, 6, 7), gap=(0.5, 0.0))
    return reg


def right():
    """Its right side, along it from its front and down from its top, before the light the model lays on it."""
    base, line = L.GLOSS, (10, 10, 12)
    reg = Region(L.REGIONS["right"], L.DEPTH, L.HEIGHT, base)
    down = lambda z: L.HEIGHT - z  # noqa: E731
    (y0, y1), (z0, z1) = L.SIDE_PANEL["y"], L.SIDE_PANEL["z"]
    for z in L.SIDE_LINES[:1]:
        reg.line([(L.SEAM["front"], down(z)), (y0, down(z))], line, 0.45)
        reg.line([(y1, down(z)), (L.DEPTH, down(z))], line, 0.45)
    reg.line([(L.SEAM["front"], down(L.SIDE_LINES[1])), (35.0, down(L.SIDE_LINES[1])), (37.0, down(2.0))], line, 0.45)
    reg.rect_(y0, down(z1), y1, down(z0), None, 3.0, outline=line, width=0.6)
    for V in L.SIDE_VENTS:
        grille(reg, (V["y"][0], down(V["z"][1]), V["y"][1], down(V["z"][0])), V["rows"], V["columns"], ink=(12, 12, 14), edge=(200, 203, 212))
    return reg


def badge():
    """Nintendo's name in its frame, sunk in the top."""
    w, h = L.BADGE["size"]
    base = mix((0, 0, 0), L.GLOSS, L.along(L.BANDS, 90.0) * 0.95)
    reg = Region(L.REGIONS["badge"], w + 1.4, h + 1.4, base)
    name(reg, ((w + 1.4) / 2, (h + 1.4) / 2), (w, h), base)
    return reg


def cover():
    """The plate over the GamePad's battery, seen from behind: its seam, its label's two white strips and its words."""
    half, (y0, y1) = L.COVER["half"], L.COVER["y"]
    base = (34, 35, 39)
    reg = Region(L.REGIONS["cover"], 2 * half, y1 - y0, base)
    reg.rect_(0.3, 0.3, 2 * half - 0.3, y1 - y0 - 0.3, None, 1.2, outline=SEAM, width=0.5)
    reg.rect_(34.0, 3.4, 77.0, 9.4, (222, 224, 226), 1.2)
    reg.rect_(34.0, 56.0, 78.6, 62.2, (222, 224, 226), 1.2)
    for k in range(34):
        reg.rect_(40.0 + k * 0.98, 57.2, 40.0 + k * 0.98 + 0.3 + 0.12 * (k * 7 % 4), 59.4, (24, 24, 26))
    for k, wide in enumerate((34, 26, 38, 37, 12, 30, 24, 38, 31, 20)):
        reg.rect_(37.0, 15.0 + k * 2.1, 37.0 + wide, 15.0 + k * 2.1 + 0.7, (128, 130, 136))
    for k in range(3):
        reg.circle(45.0 + 6.4 * k, 43.0, 2.4, None, outline=(188, 190, 196), width=0.6)
    return reg


# ---- The GamePad -----------------------------------------------------------------------------------------------------------------

def face_light(i, j):
    """Its face: glossy black, a soft light across its top left."""
    return mix(BLACK, SHEEN, 0.50 * L.swell(1.05 - 0.75 * i - 0.85 * j) + 0.10 * (1 - j))


def ring(reg, x, y, r, ink=SEAM):
    reg.circle(x, y, r, ink)


def face():
    """The GamePad's face, across from its left and down from its top, as wiiu_layout.FACE_VIEW frames it."""
    x0, x1, y0, y1 = L.FACE_VIEW
    reg = filled(L.PARTS["face"], x1 - x0, y1 - y0, face_light)
    at = lambda x, y: (x - x0, y1 - y)  # noqa: E731
    bx, by = L.SCREEN["bezel"]
    reg.rect_(*at(-bx, by), *at(bx, -by), (17, 17, 20), 2.0, outline=SEAM, width=0.5)
    reg.rect_(*at(-bx + 0.8, by - 0.8), *at(bx - 0.8, -by + 0.8), None, 1.6, outline=(58, 60, 68), width=0.25)
    half, (s0, s1) = L.SENSOR["half"], L.SENSOR["y"]
    reg.rect_(*at(-half, s1), *at(half, s0), (15, 15, 19), (s1 - s0) / 2, outline=(4, 4, 5), width=0.4)
    middle = (s0 + s1) / 2
    reg.circle(*at(0.0, middle), L.SENSOR["lens"], (22, 22, 27), outline=(66, 68, 76), width=0.3)
    reg.circle(*at(0.0, middle), 1.9, (6, 6, 9), outline=(84, 88, 104), width=0.35)
    reg.circle(*at(-0.5, middle + 0.5), 0.5, (118, 126, 150))
    S = L.SMALL
    for word, x, y in (("START", S["plus"][0], -24.4), ("SELECT", S["minus"][0], -37.5), ("MIC", -14.7, -61.9), ("HOME", 0.0, -61.9), ("BATTERY", 40.6, -61.9), ("CONTROL", S["tv"][0], -61.9),
                       ("POWER", S["power"][0], -61.9)):
        reg.text(word, LABEL, 1.9, *at(x, y), INK)
    reg.circle(*at(-14.7, S["home"][1]), 0.5, (2, 2, 3))
    reg.circle(*at(40.6, S["tv"][1]), 0.75, (4, 4, 5), outline=(58, 60, 68), width=0.25)
    for way in (-1, 1):                                                  # the speakers
        reg.rect_(*at(way * 84.0 - 2.6, -52.6), *at(way * 84.0 + 2.6, -54.9), (2, 2, 3), 1.1, outline=(62, 64, 72), width=0.25)
    for n in ("plus", "minus", "power"):
        ring(reg, *at(*S[n]), L.SMALL_R[n] + 0.35)
    x, y = at(*S["tv"])
    reg.rect_(x - 3.4, y - 3.4, x + 3.4, y + 3.4, SEAM, 1.1)
    reg.circle(*at(*S["home"]), 5.5, (150, 153, 160))
    ring(reg, *at(*S["home"]), 4.8)
    for n in "xaby":
        ring(reg, *at(*L.KEYS[n]), L.KEY["r"] + 0.3)
    (x, y), half, long = at(*L.DPAD["at"]), L.DPAD["wide"] / 2 + L.DPAD["well"], L.DPAD["long"] / 2 + L.DPAD["well"]
    reg.rect_(x - long, y - half, x + long, y + half, SEAM, 0.9)
    reg.rect_(x - half, y - long, x + half, y + long, SEAM, 0.9)
    x, y = at(-93.9, -25.2)                                              # where a card or a figure is read
    reg.rect_(x - 5.3, y - 3.4, x + 5.3, y + 3.4, None, 1.0, outline=INK, width=0.5)
    reg.line([(x - 4.4, y - 4.4), (x + 5.4, y - 4.4), (x + 6.3, y - 3.4), (x + 6.3, y + 2.5)], INK, 0.3)
    a, b, c, d = L.FACE_LOGO
    stamped(reg, logo(), at((a + b) / 2, (c + d) / 2), (b - a, d - c), INK)
    return reg


def key_light(i, j):
    """A key's top: its upper edge lit."""
    return mix((34, 35, 40), (74, 76, 84), L.swell(1.0 - 1.5 * j + 0.3 * (0.5 - i)))


def button(n):
    r = L.KEY["r"]
    reg = filled(L.PARTS[n], 2 * r, 2 * r, key_light)
    reg.text(n.upper(), LABEL, 4.6, r, r, (226, 228, 233))
    return reg


def small(n):
    """+, -, TV and POWER."""
    r = L.SMALL_R[n]
    reg = filled(L.PARTS[n], 2 * r, 2 * r, key_light)
    ink = (226, 228, 233)
    if n in ("plus", "minus"):
        reg.rect_(r - 1.35, r - 0.22, r + 1.35, r + 0.22, ink)
        if n == "plus":
            reg.rect_(r - 0.22, r - 1.35, r + 0.22, r + 1.35, ink)
    elif n == "tv":
        reg.text("TV", "arialbd.ttf", 3.0, r, r, (120, 190, 240))
    else:
        red = (214, 66, 74)
        reg.draw.arc(reg.box(r - 1.25, r - 1.25, r + 1.25, r + 1.25), -62, 242, fill=red, width=reg.width(0.36))
        reg.line([(r, r - 1.6), (r, r - 0.1)], red, 0.36)
    return reg


def home():
    r = L.SMALL_R["home"]
    reg = filled(L.PARTS["home"], 2 * r, 2 * r, key_light)
    reg.poly([(r, r - 2.5), (r + 2.8, r + 0.1), (r + 1.9, r + 0.1), (r + 1.9, r + 2.2), (r - 1.9, r + 2.2), (r - 1.9, r + 0.1), (r - 2.8, r + 0.1)], (226, 228, 233))
    reg.rect_(r - 0.55, r + 0.7, r + 0.55, r + 2.2, (70, 72, 78))
    return reg


def dpad():
    d = L.DPAD["long"]
    reg = filled(L.PARTS["dpad"], d, d, key_light)
    m = d / 2
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        reg.line([(m + dx * 5.0, m + dy * 5.0), (m + dx * 8.8, m + dy * 8.8)], (226, 228, 233), 0.6)
    return reg


def disc(art):
    """The disc's label: the game's painting and name, Wii U in its band."""
    d = L.DISC["diameter"]
    c = d / 2
    reg = Region(L.PARTS["disc"], d, d, (24, 24, 27))
    size = reg.img.width
    mask = Image.new("L", reg.img.size, 0)
    pen = ImageDraw.Draw(mask)
    pen.ellipse(reg.box(1.2, 1.2, d - 1.2, d - 1.2), fill=255)
    pen.ellipse(reg.box(c - 21.0, c - 21.0, c + 21.0, c + 21.0), fill=0)
    reg.img.paste(art.key.resize((round(size * 1.5), size), Image.LANCZOS).crop((size // 4, 0, size // 4 + size, size)).convert("RGBA"), (0, 0), mask)
    title = art.logo.resize((round(70 * reg.sx), round(70 * reg.sx * art.logo.height / art.logo.width)), Image.LANCZOS)
    reg.img.alpha_composite(title, (round((c - 35) * reg.sx), round(5.0 * reg.sy)))
    reg.circle(c, c, 21.0, (206, 208, 214))
    reg.circle(c, c, 7.6, (24, 24, 27))
    reg.rect_(c - 15.0, d - 21.5, c + 15.0, d - 11.0, (0, 150, 200), 2.0)
    stamped(reg, logo(), (c, d - 16.2), (21.0, 6.4), (250, 250, 252))
    return reg


def shoulder():
    """ZL and ZR, their letters as they are printed on them, on the tone their shade leaves them."""
    reg = Region(L.PARTS["shoulder"], 40.0, 18.0, (17, 18, 20))
    for word, x in (("ZL", 10.0), ("ZR", 30.0)):
        reg.text(word, LABEL, 3.4, x, 13.5, (206, 208, 214))
    return reg


def main(made_up, out):
    os.makedirs(out, exist_ok=True)
    screens = wiiu_screens.Screens(made_up)
    sheets = dict(print=((front(), back(), badge(), top(), right(), cover()), L.SWATCHES, TONES),
                  parts=((face(), *(button(n) for n in "xaby"), *(small(n) for n in ("plus", "minus", "tv", "power")), home(), dpad(), disc(screens.art), shoulder()), L.PART_SWATCHES, PART_TONES))
    for sheet, (regions, places, tones) in sheets.items():
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), (20, 20, 22))
        for reg in regions:
            reg.paste(image)
        swatches(image, places, tones)
        image.save(os.path.join(out, f"wiiu_{sheet}.png"), optimize=True)
    screens.frame(0).save(os.path.join(out, "wiiu_still.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
