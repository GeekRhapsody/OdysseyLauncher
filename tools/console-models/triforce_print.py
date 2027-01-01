"""Draws the printing of the Triforce card, for triforce.py: one texture (triforce_print.png) and the screen at rest (triforce_still.png, the video's
first frame). Run it with the system Python (Pillow):

    python tools/console-models/triforce_print.py artifacts/console-paintings artifacts/triforce

The cabinet's own artwork is F-Zero AX's, a real game's, so the card has a made-up one's in its places, sizes and colours: the name down the fin's
yellow band and the struts' orange chequers, a number and a stripe on the blue, flames on its dark patches and the black panels, and a machine's
name on the shell. The game is Novalane, a race of hovering machines made up for this card. SEGA's mark is sega_logo.svg, public domain.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import triforce_layout as L  # noqa: E402
from arcade_kit_print import Face, sega, sunset, swatches  # noqa: E402
from model2_print import words  # noqa: E402
from triforce_screens import Screens, logo  # noqa: E402
from windows_pc_print import gradient  # noqa: E402

C = L.COLOURS
INK, WHITE = (14, 14, 20), (240, 242, 246)
ORANGE, NAVY, ICE = (226, 92, 30), (18, 26, 62), (128, 186, 232)


# ---- Pieces ------------------------------------------------------------------------------------------------------------------

def licks(face, place, count, long, step, colour, width, lean=0.0):
    """The outline of hot-rod flames: count tongues side by side, step apart, each running out to a point and back, with a round hollow between it and
    the next. place(a, b) puts a point a along the tongues and b across them on the face."""
    path = []
    for k in range(count):
        reach = long * (1.0, 0.72, 0.9, 0.64, 0.82)[k % 5]
        root, sway = step * k, step * 0.5

        def edge(t, side, reach=reach, root=root, sway=sway):
            half = step * 0.34 * (1 - t) ** 0.75 * (1 + 0.5 * math.sin(math.pi * t))
            return (reach * t, root + side * half + sway * (math.sin(4.4 * t) * t) + lean * reach * t)
        path += [edge(i / 16, -1) for i in range(17)] + [edge(1 - i / 16, 1) for i in range(1, 17)]
        if k < count - 1:
            path += [(-step * 0.30 * math.sin(math.pi * i / 6), root + step * (0.34 + 0.32 * i / 6)) for i in range(1, 6)]
    face.seam([place(a, b) for a, b in path], colour, width)


def chequers(face, x0, x1, v0, v1, size, dark, light):
    for j in range(int((v1 - v0) / size) + 1):
        for i in range(int((x1 - x0) / size) + 1):
            a, b = x0 + size * i, v0 + size * j
            face.box_(a, min(x1, a + size), b, min(v1, b + size), dark if (i + j) % 2 else light)


def turned_name(name, clockwise):
    return name.transpose(Image.ROTATE_270 if clockwise else Image.ROTATE_90)


def backed(name, colour, grow):
    """A picture on an edge of its own shape, grow pixels wide, in a colour."""
    pad = grow + 4
    cover = Image.new("L", (name.width + 2 * pad, name.height + 2 * pad), 0)
    cover.paste(name.getchannel("A").point(lambda a: 255 if a > 110 else 0), (pad, pad))
    for _ in range(grow // 4):
        cover = cover.filter(ImageFilter.MaxFilter(9))
    out = Image.new("RGBA", cover.size, colour + (0,))
    out.putalpha(cover.filter(ImageFilter.GaussianBlur(1.2)))
    out.alpha_composite(name, (pad, pad))
    return out


def tinted(face, stops):
    """The whole region graded from top to foot."""
    face.img.paste(gradient(face.img.size, stops))


# ---- The fin, the struts and the panels --------------------------------------------------------------------------------------

def draw_band(name):
    """The fin's band: yellow over orange and red, a splash of blue and green, a white burst at the seam, and the game's name running down it."""
    face = Face(L, "band", (244, 176, 30))
    w, h = face.img.size
    art = sunset(h, w, [(0.0, (236, 130, 24)), (0.35, (250, 196, 30)), (0.65, (252, 220, 70)), (1.0, (244, 160, 28))], 7, 3.0).transpose(Image.ROTATE_90)
    face.img.paste(art.resize((w, h)))
    low = gradient((w, h), [(0.0, (250, 214, 60)), (0.46, (250, 200, 50)), (0.58, (250, 150, 30)), (0.8, (226, 60, 24)), (1.0, (198, 30, 22))])
    face.img.paste(low, (0, 0), gradient((w, h), [(0.0, (0, 0, 0)), (0.44, (0, 0, 0)), (0.56, (210, 210, 210)), (1.0, (235, 235, 235))]).convert("L"))
    for v, x, r, colour in ((1010.0, -70.0, 120.0, (40, 130, 190)), (1060.0, 40.0, 90.0, (60, 150, 90)), (900.0, 30.0, 80.0, (40, 110, 180)), (830.0, 0.0, 110.0, (255, 246, 214))):
        for k in range(5):
            s = r * (1 - 0.16 * k)
            face.soft([(x + s * math.cos(a), v + 1.5 * s * math.sin(a)) for a in (math.pi * i / 10 for i in range(20))], colour, 26.0, 0.24)
    for k in range(9):
        x = -104.0 + 26.0 * k
        face.soft([(x - 2.0, 40.0), (x + 3.0, 40.0), (x + 7.0, 620.0), (x + 2.0, 620.0)], (255, 220, 90) if k % 2 else (150, 20, 20), 5.0, 0.4)
    face.stamp(turned_name(backed(name, (30, 36, 60), 8), True), 0.0, 1238.0, 138.0)
    face.stamp(sega((90, 140, 200), (250, 240, 200)), 4.0, 1660.0, 76.0)
    for v in (40.0, 330.0, 640.0, 770.0, 1000.0, 1240.0, 1480.0, 1700.0):
        for x in (-104.0, 104.0):
            face.dot(x, v, 5.0, (70, 66, 62))
    face.box_(-118.0, 118.0, 704.0, 711.0, (126, 84, 30))
    return face


def draw_fin(which):
    """A side of the fin: blue, a dark patch with flames at its foot and its top, and across the swollen middle the number on its own dark patch and the stripe."""
    face = Face(L, which, C["blue"])
    s = 1 if which == "fin_right" else -1
    at = (lambda y, z: (s * y, z))
    dark, edge = (30, 44, 96), (120, 150, 206)
    tinted(face, [(0.0, (14, 98, 174)), (0.3, (12, 100, 178)), (0.55, (9, 84, 158)), (1.0, (7, 64, 126))])
    face.area([at(-366.0, 1516.0), at(-172.0, 1446.0), at(-172.0, 1318.0), at(-366.0, 1310.0)], dark)
    face.area([at(-206.0, 1760.0), at(20.0, 1752.0), at(122.0, 1900.0), at(150.0, 2012.0), at(80.0, 1975.0), at(-60.0, 1866.0)], dark)
    licks(face, lambda a, b: at(-352.0 + a, 1338.0 + b), 5, 166.0, 36.0, edge, 5.0)
    licks(face, lambda a, b: at(-150.0 + b + 0.5 * a, 1776.0 + a), 5, 190.0, 46.0, edge, 5.0)
    face.area([at(-262.0, 1672.0), at(-20.0, 1672.0), at(18.0, 1560.0), at(-20.0, 1502.0), at(-226.0, 1514.0), at(-270.0, 1590.0)], (22, 54, 104))
    number = words("21", "ariblk.ttf", 300, [(0.0, (70, 150, 214)), (1.0, (26, 84, 150))], [(12, (224, 232, 240)), (8, (30, 40, 70))], 0.26)
    face.stamp(number, *at(-124.0, 1590.0), 218.0)
    for dz, colour, wide in ((0.0, (214, 78, 26), 20.0), (5.0, (246, 150, 70), 6.0)):
        face.seam([at(-320.0, 1628.0 + dz), at(40.0, 1598.0 + dz)], colour, wide)
    return face


def draw_strut(which, name):
    """A strut's face: orange and yellow chequers with the game's name running along it, in a silver margin, fading to bare silver at the kink."""
    face = Face(L, which, C["silver"])
    x0 = face.x0
    chequers(face, x0 + 15.0, x0 + 185.0, 40.0, 1050.0, 34.0, (230, 126, 30), (250, 206, 92))
    fade = face.layer()
    d = ImageDraw.Draw(fade)
    w, h = fade.size
    for k in range(60):
        v0 = 20.0 + 4.4 * k
        d.rectangle([0, face.px(0.0, v0 + 4.4)[1], w, face.px(0.0, v0)[1]], fill=C["silver"] + (round(255 * (1 - k / 60) ** 1.3),))
    face.over(fade)
    face.box_(x0, x0 + 15.0, 0.0, 1060.0, (208, 210, 214))
    face.box_(x0 + 185.0, x0 + 200.0, 0.0, 1060.0, (208, 210, 214))
    face.stamp(turned_name(backed(name, (26, 30, 52), 12), which == "strut_right"), x0 + 100.0, 560.0, 124.0)
    return face


def draw_panel():
    """The black panel beside the seat: its upper part blue, with pale flames, going to black below."""
    face = Face(L, "panel", C["black"])
    tinted(face, [(0.0, (22, 92, 158)), (0.28, (16, 64, 118)), (0.62, (24, 30, 46)), (0.8, C["black"]), (1.0, C["black"])])
    licks(face, lambda a, b: (440.0 - a * 0.94 - b * 0.34, 622.0 + b * 0.94 - a * 0.1), 7, 330.0, 74.0, ICE, 6.5)
    return face


def draw_plate(name):
    """The name plate on the back: the game's name on black with purple speed lines."""
    face = Face(L, "plate", (16, 16, 26))
    for k in range(7):
        v = 22.0 + 18.0 * k
        face.seam([(-396.0, v), (396.0, v)], (48, 34, 110) if k % 2 else (36, 30, 78), 5.0)
    face.stamp(backed(name, (236, 238, 242), 10), 0.0, 76.0, 716.0)
    return face


def draw_seat():
    """The seat's back: a dark chequered stripe between two red ones, and a badge."""
    face = Face(L, "seat", (176, 34, 30))
    chequers(face, -58.0, 58.0, 740.0, 1545.0, 29.0, (20, 34, 78), (34, 58, 118))
    for x in (-62.0, 62.0):
        face.seam([(x, 740.0), (x, 1545.0)], (20, 22, 34), 7.0)
    face.box_(-78.0, 78.0, 1196.0, 1320.0, (20, 24, 40), 14.0)
    face.area([(-48.0, 1216.0), (-20.0, 1300.0), (6.0, 1300.0), (-22.0, 1216.0)], (120, 128, 150))
    face.area([(2.0, 1216.0), (30.0, 1300.0), (56.0, 1300.0), (28.0, 1216.0)], (196, 60, 40))
    return face


# ---- The shell, the sign and the card ------------------------------------------------------------------------------------------

def draw_side(which):
    """The shell's side: its rear half dark with pale flames, the machine's name, and the orange stripe that runs on from the fin's."""
    face = Face(L, which, C["blue"])
    s = 1 if which == "side_right" else -1
    at = (lambda y, z: (s * y, z))
    tinted(face, [(0.0, (18, 104, 182)), (0.5, (12, 90, 166)), (1.0, (8, 68, 134))])
    face.area([at(1560.0, 1806.0), at(1700.0, 1830.0), at(1880.0, 1786.0), at(2050.0, 1640.0), at(2180.0, 1480.0), at(2276.0, 1270.0), at(1900.0, 1262.0), at(1584.0, 1286.0)], (22, 34, 78))
    licks(face, lambda a, b: at(1600.0 + a, 1630.0 + b), 3, 330.0, 66.0, ICE, 6.5)
    licks(face, lambda a, b: at(1612.0 + a, 1300.0 + b), 2, 420.0, 62.0, ICE, 6.5)
    tag = words("COBALT KITE", "ariblk.ttf", 150, [(0.0, (250, 150, 60)), (1.0, (206, 46, 24))], [(5, (24, 24, 50))], 0.26)
    face.stamp(tag, *at(1850.0, 1560.0), 420.0)
    for dz, colour, wide in ((0.0, (214, 78, 26), 22.0), (6.0, (246, 150, 70), 7.0)):
        face.seam([at(1546.0, 1496.0 + dz), at(2244.0, 1330.0 + dz)], colour, wide)
    return face


def burst(size, centre, seed):
    """Light bursting from a point in blue and purple, as a picture."""
    w, h = size
    y, x = np.mgrid[0:h, 0:w]
    a = np.arctan2(y - centre[1] * h, x - centre[0] * w)
    r = np.hypot((x - centre[0] * w) / w, (y - centre[1] * h) / w)
    rng = np.random.default_rng(seed)
    rays = sum(np.cos(a * n + p) for n, p in zip((9, 17, 31, 53), rng.uniform(0, 6.28, 4))) / 4
    glow = np.exp(-r * 7.5)[..., None]
    streak = (np.clip(rays, 0, 1) * np.exp(-r * 2.2))[..., None]
    sky = np.array((18, 22, 84)) * (1 - r[..., None] * 0.6) + np.array((120, 40, 170)) * np.clip(0.55 - r, 0, 1)[..., None]
    out = sky + streak * np.array((120, 150, 255)) + glow * np.array((220, 236, 255))
    return Image.fromarray(out.clip(0, 255).astype("uint8"))


def draw_sign(name):
    face = Face(L, "sign", (20, 20, 70))
    face.img.paste(burst(face.img.size, (0.56, 0.56), 5))
    face.stamp(backed(name, (16, 16, 48), 14), 0.0, 126.0, 606.0)
    face.stamp(sega((96, 156, 226), (236, 240, 250)), -250.0, 246.0, 78.0)
    return face


def draw_card():
    """The instruction card: three columns of how to drive, in the real one's colours, its small print as lines."""
    face = Face(L, "card", (46, 50, 66))
    face.box_(-378.0, 378.0, 184.0, 210.0, (196, 168, 96))
    for x0, x1, head, tone in ((-366.0, -130.0, (70, 170, 160), (206, 90, 130)), (-118.0, 122.0, (214, 90, 60), (120, 130, 210)), (134.0, 366.0, (90, 120, 210), (200, 150, 60))):
        face.box_(x0, x1, 150.0, 172.0, head, 4.0)
        for k in range(5):
            v = 132.0 - 25.0 * k
            face.box_(x0, x0 + 34.0, v - 7.0, v + 7.0, tone, 3.0)
            face.seam([(x0 + 44.0, v), (x0 + 44.0 + (x1 - x0 - 50.0) * (0.95, 0.7, 0.86, 0.6, 0.8)[k], v)], (172, 176, 190), 7.0)
    face.circle(*face.at(-196.0, 74.0), 30.0, None, (226, 96, 60), 9.0)
    face.dot(-196.0, 74.0, 13.0, (70, 180, 230))
    face.area([(60.0, 20.0), (60.0, 84.0), (116.0, 20.0)], (226, 170, 60))
    face.text("RACE", "arialbi.ttf", 20.0, *face.at(-250.0, 197.0), (70, 44, 20))
    face.text("TIME ATTACK", "arialbi.ttf", 20.0, *face.at(250.0, 197.0), (70, 44, 20))
    face.text("NOVALANE", "arialbi.ttf", 20.0, *face.at(0.0, 197.0), (120, 30, 24))
    return face


# ---- The dashboard, the wheel and the doors --------------------------------------------------------------------------------------

def hexagon(x, v, r, turn=30.0):
    return [(x + r * math.cos(math.radians(turn + 60 * k)), v + r * math.sin(math.radians(turn + 60 * k))) for k in range(6)]


def draw_dash():
    """The dashboard: START in its yellow hexagon and the view buttons on the left; on the right the red stop button and the memory card's slot over
    their orange warning strip."""
    face = Face(L, "dash", C["dash"])
    low = L.DASH["z"][0]
    for x0, x1 in ((-356.0, -72.0), (88.0, 356.0)):
        face.box_(x0, x1, 26.0, 88.0, (112, 114, 118), 3.0)
        face.area([(x0 + 26.0, 85.0), (x1 - 26.0, 85.0), (x1 - 10.0, 57.0), (x1 - 26.0, 29.0), (x0 + 26.0, 29.0), (x0 + 10.0, 57.0)], (34, 35, 40))
        for x in (x0 + 9.0, x1 - 9.0):
            for v in (34.0, 80.0):
                face.dot(x, v, 3.6, (52, 52, 56))
    sx, sv = L.START_AT[0], L.START_AT[1] - low
    face.area(hexagon(sx, sv, 31.0), (244, 208, 30))
    face.dot(sx, sv, 18.5, (24, 24, 28))
    face.text("START", "arialbi.ttf", 11.0, *face.at(sx, 82.0), (244, 208, 30))
    face.text("VIEW CHANGE", "arialbi.ttf", 10.0, *face.at(-166.0, 81.0), (70, 180, 214))
    for x, _ in L.VIEWS_AT:
        face.box_(x - 13.5, x + 13.5, sv - 17.5, sv + 17.5, (12, 12, 14), 2.0)
    px, pv = L.STOP_AT[0], L.STOP_AT[1] - low
    face.area(hexagon(px, pv, 33.0), (226, 74, 44))
    face.dot(px, pv, 18.0, (206, 206, 208))
    face.area(hexagon(300.0, pv, 30.0), (74, 60, 150))
    face.box_(280.0, 322.0, pv - 8.0, pv + 8.0, (16, 16, 20), 2.0)
    face.box_(285.0, 317.0, pv - 4.5, pv + 4.5, (196, 184, 140))
    face.box_(100.0, 356.0, 2.0, 21.0, (216, 66, 40))
    for v, end in ((15.5, 0.94), (7.5, 0.7)):
        face.seam([(150.0, v), (150.0 + 200.0 * end, v)], (246, 214, 200), 3.6)
    face.area([(112.0, 4.0), (124.0, 19.0), (136.0, 4.0)], (250, 220, 70))
    return face


def draw_strip():
    """The bright strip along the beam: blues that shift along it, with the machine's name."""
    face = Face(L, "strip", (24, 60, 130))
    w, h = face.img.size
    x = np.linspace(0, 1, w)[None, :, None]
    hue = 0.5 + 0.5 * np.sin(x * 23.0 + np.array((0.0, 1.2, 2.6)))
    face.img.paste(Image.fromarray(((np.array((26, 64, 140)) + hue * np.array((30, 60, 90))) * np.ones((h, 1, 1))).clip(0, 255).astype("uint8")))
    for v in (8.0, 68.0):
        face.seam([(0.0, v), (1126.0, v)], (150, 190, 226), 4.0)
    tag = words("COBALT KITE", "ariblk.ttf", 120, [(0.0, (226, 240, 250)), (1.0, (150, 190, 226))], [(3, (20, 40, 90))], 0.26)
    for x in (360.0, 840.0):
        face.stamp(tag, x, 38.0, 340.0)
    return face


def draw_door():
    """The coin box's rear: two slots on their steel plates with a lit credit window, the two returns under them, the locks and the cash door."""
    face = Face(L, "door", C["black"])
    steel, dark = (150, 152, 156), (15, 15, 18)
    x0, x1 = 300.0, 544.0
    face.box_(x0, x1, 452.0, 1060.0, (62, 62, 67), 12.0)
    face.box_(x0 + 5.0, x1 - 5.0, 457.0, 1055.0, (30, 30, 34), 10.0)
    for x, v in L.COIN["slots"]:
        face.box_(x - 31.0, x + 31.0, v - 32.0, v + 32.0, steel, 4.0)
        face.box_(x - 24.0, x + 24.0, v - 25.0, v + 25.0, (40, 40, 44), 3.0)
        face.box_(x - 4.5, x + 4.5, v - 23.0, v + 23.0, (190, 190, 192), 2.0)
        face.box_(x - 1.9, x + 1.9, v - 19.0, v + 19.0, (8, 8, 10))
        face.box_(x - 31.0, x + 31.0, v - 148.0, v - 92.0, steel, 4.0)
        face.box_(x - 24.0, x + 24.0, v - 141.0, v - 99.0, (52, 53, 58), 3.0)
    face.box_(330.0, 474.0, 972.0, 1036.0, (200, 202, 206), 4.0)
    for k, tone in enumerate(((60, 90, 170), (206, 60, 50), (120, 122, 126))):
        face.seam([(342.0, 1022.0 - 17.0 * k), (462.0 - 20.0 * k, 1022.0 - 17.0 * k)], tone, 6.0)
    face.seam([(x0 + 8.0, 730.0), (x1 - 8.0, 730.0)], dark, 9.0)
    for v in (940.0, 800.0, 600.0):
        face.dot(510.0, v, 13.0, steel)
        face.dot(510.0, v, 6.0, (64, 64, 68))
    return face


def draw_hub():
    """The printed ring round BOOST: steel plates at its top and foot, and fans of orange and blue slits at its sides."""
    face = Face(L, "hub", (20, 20, 24))
    face.dot(0.0, 0.0, 70.0, (30, 31, 36))
    for side, tones in ((-1, ((240, 110, 30), (244, 196, 70))), (1, ((60, 190, 214), (70, 110, 220)))):
        for k in range(9):
            a = math.radians(-46.0 + 11.5 * k)
            c, s = side * math.cos(a), math.sin(a)
            face.seam([(44.0 * c, 44.0 * s), (62.0 * c, 62.0 * s)], tones[0] if 2 < k < 7 else tones[1], 5.4)
    for s in (-1, 1):
        face.area([(-40.0, s * 50.0), (40.0, s * 50.0), (30.0, s * 64.0), (-30.0, s * 64.0)], (168, 170, 174))
        face.area([(-27.0, s * 53.0), (27.0, s * 53.0), (22.0, s * 62.0), (-22.0, s * 62.0)], (22, 22, 26))
        for x in (-45.0, 45.0):
            face.dot(x, s * 46.0, 6.0, (176, 178, 182))
    face.dot(0.0, 0.0, 40.0, (12, 12, 15))
    return face


def draw_shield():
    """The plate behind the pedals: bare steel in the middle, and black and yellow hazard stripes round it."""
    face = Face(L, "shield", (236, 200, 26))
    for k in range(-4, 24):
        x = -420.0 + 52.0 * k
        face.area([(x, 660.0), (x + 26.0, 660.0), (x + 150.0, 930.0), (x + 124.0, 930.0)], (22, 22, 24))
    face.area([(-240.0, 660.0), (240.0, 660.0), (240.0, 740.0), (206.0, 826.0), (160.0, 868.0), (-160.0, 868.0), (-206.0, 826.0), (-240.0, 740.0)], C["steel"])
    return face


def draw_paper():
    """The notice on the licence cards' box: a card with a machine on it, red on white."""
    face = Face(L, "paper", (226, 230, 234))
    face.box_(406.0, 548.0, 176.0, 224.0, (60, 130, 200), 4.0)
    face.area([(424.0, 192.0), (478.0, 212.0), (534.0, 196.0), (500.0, 186.0), (474.0, 192.0)], (216, 40, 36))
    face.box_(420.0, 470.0, 92.0, 160.0, (70, 110, 200), 4.0)
    face.box_(426.0, 464.0, 116.0, 152.0, (236, 236, 240), 2.0)
    for v, end in ((150.0, 0.9), (134.0, 0.7), (118.0, 0.85), (102.0, 0.6)):
        face.seam([(482.0, v), (482.0 + 62.0 * end, v)], (200, 60, 50), 5.0)
    for k in range(6):
        face.box_(406.0 + 24.0 * k, 418.0 + 24.0 * k, 20.0, 74.0, (200, 50, 44) if k % 2 else (60, 100, 190), 2.0)
    return face


def main():
    paintings, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    name = logo()
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["black"])
    faces = [draw_band(name), draw_fin("fin_right"), draw_fin("fin_left"), draw_strut("strut_right", name), draw_strut("strut_left", name), draw_sign(name), draw_card(), draw_panel(),
             draw_side("side_right"), draw_side("side_left"), draw_plate(name), draw_dash(), draw_strip(), draw_door(), draw_seat(), draw_hub(), draw_shield(), draw_paper()]
    for face in faces:
        face.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "triforce_print.png"), optimize=True)
    Screens(paintings).video(0).save(os.path.join(out, "triforce_still.png"), optimize=True)
    print("triforce_print.png, triforce_still.png in", out)


if __name__ == "__main__":
    main()
