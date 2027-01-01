"""Draws the printing of the CPS-3 card, and its screen at rest, for cps3.py. cps3_layout.py has the sizes, the regions and the colours.

cps3_print.png: the control panel's overlay with its instruction strip, the card on top, the lit sign, the sides' stripes, the monitor's black front, the
doors, the speakers, the maker's oval, the back, and the swatches plain parts take their colour from. cps3_still.png: the game's title, the video's first
frame.

The instructions and the card on top were a game's own, so they are the made-up Ironpetal's, laid out as Warzard's are on the flyer. CAPCOM's letters and
QSound's mark are public domain (Wikimedia Commons); the cabinet's own name is drawn from strokes measured on its sign. Run it with the system Python
(Pillow, NumPy, SciPy, ImageMagick), after tools/made-up-games has made its library and paintings.py the cps3_petal_* paintings:

    python tools/console-models/cps3_print.py artifacts/made-up-games artifacts/console-paintings artifacts/cps3
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps3_layout as L  # noqa: E402
from arcade_kit_print import Face, swatches  # noqa: E402
from big_blue_print import capcom, drawn, logo  # noqa: E402
from cps3_screens import GLASS, HIGH, LEVEL, REST, RISING, SPIN, STAND, Screens  # noqa: E402

C = L.COLOURS
WHITE, INK, BLUE, PINK, ROSE, GOLD = (248, 248, 246), (20, 20, 26), (30, 74, 204), (238, 168, 200), (196, 40, 88), (232, 196, 70)
GUNMETAL, PURPLE, LINE = (92, 96, 116), (88, 62, 132), (176, 176, 174)

# The cabinet's name as its sign writes it, in strokes: (x, up) in mm from the sign's middle and foot
NAME = [[(-60, 56), (-65.5, 35)], [(-52.5, 56), (-58.3, 35)], [(-51, 48), (-46, 54), (-41.5, 52), (-47, 35)], [(-41, 47), (-35.5, 54), (-31.5, 52), (-36.7, 35)], [(-22.7, 56), (-30.5, 26)],
        [(-21.5, 52), (-15, 55.5), (-8.5, 53), (-9.5, 43), (-16, 36), (-26, 37)], [(-1.7, 56), (-7.3, 35)], [(-1, 48), (4, 54), (10, 55)],
        [(15, 46), (31, 47), (30, 54), (23, 56), (15, 51), (11.5, 41), (16, 35.5), (28, 37)], [(51.5, 54), (43, 56), (37.5, 51.5), (46.5, 44.5), (45, 37), (33, 35.5)],
        [(69.5, 54), (61, 56), (55.5, 51.5), (64.5, 44.5), (63, 37), (51, 35.5)]]
# And its capitals on the stripes: each in a box 1 across and 1 high
CAPITALS = dict(I=[[(0.5, 0), (0.5, 1)]], M=[[(0, 0), (0, 1), (0.5, 0.35), (1, 1), (1, 0)]], P=[[(0, 0), (0, 1), (0.85, 1), (1, 0.8), (0.85, 0.48), (0, 0.48)]],
                R=[[(0, 0), (0, 1), (0.85, 1), (1, 0.8), (0.85, 0.52), (0, 0.52)], [(0.5, 0.52), (1, 0)]], E=[[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, 0.5), (0.8, 0.5)]],
                S=[[(1, 1), (0.1, 1), (0, 0.72), (0.15, 0.55), (0.9, 0.45), (1, 0.2), (0.9, 0), (0, 0)]])


def strokes(reg, lines, place, width, colour):
    """Lettering as strokes, its ends and bends round: place(x, v) puts a stroke's point on the face."""
    for line in lines:
        points = [place(*p) for p in line]
        reg.seam(points, colour, width)
        for x, v in points:
            reg.dot(x, v, width / 2, colour)


def name(reg, x, v, size, fill=None):
    """The cabinet's name with its middle at (x, v), size the share of the sign's: silver falling to blue, or in one colour, its first letter's dot a
    stick's green ball."""
    def place(px, pv):
        return x + (px - 2) * size, v + (pv - 45) * size
    edge, ball = (WHITE, (64, 186, 92)) if fill is None else (INK, fill)
    strokes(reg, NAME, place, 9.6 * size, edge)
    reg.dot(*place(-55.7, 65), 9.0 * size, edge)
    cover = Face(L, "sign", (0, 0, 0))
    cover.img, cover.sx, cover.sy, cover.x0, cover.v1 = Image.new("RGBA", reg.img.size, (0, 0, 0, 255)), reg.sx, reg.sy, reg.x0, reg.v1
    cover.draw = ImageDraw.Draw(cover.img)
    strokes(cover, NAME, place, 5.2 * size, (255, 255, 255, 255))
    top, foot = (reg.px(0, place(0, pv)[1])[1] for pv in (57, 35))
    t = np.clip((np.arange(reg.img.height) - top) / (foot - top), 0, 1)[:, None, None]
    ramp = np.array(fill or (176, 180, 200), float) * (1 - t) + np.array(fill or (36, 66, 180), float) * t
    colour = Image.fromarray(np.broadcast_to(ramp, (reg.img.height, reg.img.width, 3)).astype("uint8"))
    reg.img.paste(colour, (0, 0), cover.img.convert("L"))
    reg.draw = ImageDraw.Draw(reg.img)
    reg.dot(*place(-55.7, 65), 7.2 * size, ball)


def marble(reg, points, seed=4):
    """The pink stone that runs along the panel's front and behind the sign's name."""
    w, h = reg.img.size
    rng = np.random.default_rng(seed)
    noise = np.zeros((h, w))
    for k, mm in enumerate((16.0, 8.0, 4.0)):
        grid = Image.fromarray((rng.random((round(h / reg.sy / mm) + 2, round(w / reg.sx / mm) + 2)) * 255).astype("uint8"))
        noise += np.asarray(grid.resize((w, h), Image.BICUBIC), float) / 255 / 1.6 ** k
    vein = np.clip(1 - np.abs(noise - noise.mean()) / 0.16, 0, 1)[..., None] * 0.55
    rgb = np.array(PINK, float) * (1 - vein) + np.array((214, 128, 172), float) * vein
    reg.img.paste(Image.fromarray(rgb.astype("uint8")), (0, 0), reg.cut(points))
    reg.draw = ImageDraw.Draw(reg.img)


def ironpetal(made_up):
    return logo(made_up, "ironptl")


def figure(reg, sprite, x, foot, high):
    """A fighter from the game's own sprites, its feet at (x, foot), high millimetres tall."""
    img = sprite[0]
    wide = high * img.width / img.height
    reg.stamp(img.resize((img.width * 8, img.height * 8), Image.NEAREST), x, foot + high / 2, wide)


def panel(made_up, screens):
    """The overlay: blue over pink stone, a mark round each stick, the players' numbers, the coin's sticker, and the game's instructions in the strip."""
    reg = Face(L, "panel", C["white"])
    outline = [(-337, 77), (-333, 149), (333, 150), (337, 78), (337, 58), (330, 45), (318, 40), (220, 29), (110, 24.5), (0, 23), (-110, 24.5), (-220, 29), (-318, 40), (-330, 45), (-337, 58)]
    wave = [(-337, 77), (-240, 66), (-160, 59.5), (-80, 56.5), (0, 56), (80, 57), (160, 60.5), (250, 68.5), (337, 78)]
    reg.area(outline, BLUE)
    marble(reg, wave + outline[4:])
    reg.seam(wave, GUNMETAL, 2.0)
    for who in ("p1", "p2"):
        x, v = L.STICKS[who]
        reg.box_(x - 31, x + 31, v - 1, v + 1, GUNMETAL)
        reg.box_(x - 1, x + 1, v - 31, v + 31, GUNMETAL)
    for n, (x, v) in enumerate(L.BUTTONS["start"]):
        cover = reg.cut([(x + 26 * math.cos(math.radians(a)), v - 13 + 15 * math.sin(math.radians(a))) for a in range(0, 360, 10)])
        reg.img.paste(GUNMETAL + (255,), (0, 0), cover)
        reg.text(f"PLAYER {n + 1}", "arialbi.ttf", 9.0, *reg.at(x + 2, v - 20), (236, 220, 150))
    for k, letter in enumerate("POWERCONSOLE"):
        reg.text(letter, "arialbi.ttf", 7.0, *reg.at(-66 + 12 * k, 56.5), (244, 226, 160))
    name(reg, 0, 38, 0.52, (226, 226, 232))
    x0, x1, v0, v1 = L.BORDER
    reg.box_(x0 - 4, x1 + 4, v0 - 4, v1 + 4, LINE)
    reg.box_(x0 - 3, x1 + 3, v0 - 3, v1 + 3, (206, 206, 202))
    instructions(reg, made_up, screens)
    reg.box_(278, 329, 194, 225, PURPLE, r=3)
    reg.box_(280, 327, 205, 223, (64, 70, 190), r=2)
    reg.text("¥100", "ariblk.ttf", 14.0, *reg.at(303, 214), (255, 190, 214))
    reg.text("INSERT COIN", "arialbd.ttf", 6.0, *reg.at(303, 199.5), WHITE)
    return reg


def instructions(reg, made_up, screens):
    """The strip: the game's name, its stick and buttons, and what the three strokes look like."""
    x0, x1, v0, v1 = L.BORDER
    reg.box_(x0, x1, v0, v1, (250, 236, 240))
    reg.box_(x0, -128, v0, v1, (60, 10, 36))
    reg.stamp(ironpetal(made_up), (x0 - 128) / 2, 207, 122)
    for k, (text, pose, colour) in enumerate((("LEVEL CUT", LEVEL + 2, C["green"]), ("RISING CUT", RISING + 2, C["green"]), ("WHIRL CUT", SPIN + 2, C["green"]))):
        x = -100 + 74 * k
        reg.box_(x - 24, x + 48, v0 + 3, v1 - 3, (255, 250, 250), r=3)
        figure(reg, screens.sayo[pose], x + 20, v0 + 10, 56)
        reg.dot(x - 14, v1 - 13, 7.0, INK)
        reg.dot(x - 14, v1 - 13, 5.6, colour)
        reg.text(text, "arialbd.ttf", 7.0, *reg.at(x + 20, v1 - 12), ROSE)
    x = 124
    for dx, text in ((0, "GUARD  ←"), (0, "LEAP  ↑"), (0, "ALL THREE: PETAL STORM")):
        reg.text(text, "arialbd.ttf", 7.4, *reg.at(x + 44 + dx, v1 - 16 - 24 * ("GUARD  ←", "LEAP  ↑", "ALL THREE: PETAL STORM").index(text)), (70, 14, 44))


def card(made_up, paintings, screens):
    """The card on top: white, a magenta glow along its foot, the game's sheet in its middle and QSound's plate on the holder's foot."""
    reg = Face(L, "card", WHITE)
    for k in range(40):
        t = k / 39
        reg.box_(-296, 296, 50 + 58 * t, 50 + 58 * t + 2.0, tuple(round(a + (b - a) * max(0.0, (t - 0.3) / 0.7) ** 0.8) for a, b in zip((186, 20, 78), WHITE)))
    reg.box_(-296, 296, 0, 50, C["white"])
    reg.box_(-296, 296, 48.6, 50.4, (150, 150, 152))
    for x in (-210, 210):
        reg.dot(x, 24, 4.0, (96, 98, 104))
    reg.box_(-57, 57, 8, 45, (186, 190, 206))
    for text, x in (("VIRTUAL", -35), ("AUDIO", 35)):
        reg.text(text, "arialbd.ttf", 9.0, *reg.at(x, 27), (70, 96, 176))
    reg.box_(-13, 13, 10, 43, INK)
    reg.stamp(drawn("qsound_logo.svg", 260), 0, 26.5, 23)
    x0, x1, v0, v1 = -134, 158, 109, 311                                       # the game's sheet
    reg.box_(x0, x1, v0, v1, (176, 24, 52))
    reg.box_(x0 + 6, x1 - 6, v0 + 6, v1 - 6, (252, 240, 236))
    art = Image.open(os.path.join(paintings, "cps3_petal_keyart.png")).convert("RGBA")
    mid = (x0 + x1) / 2
    art = art.crop((round(art.width * 0.26), 0, art.width, round(art.height * 0.78)))
    reg.stamp(art, mid, v1 - 6 - 0.5 * 190 * art.height / art.width, 190)
    reg.stamp(ironpetal(made_up), mid, v0 + 66, 150)
    for k, (sprite, who) in enumerate(((screens.sayo[REST], "SAYO"), (screens.ogre[STAND], "GENKURO"))):
        x = (x0 + 29, x1 - 29)[k]
        reg.box_(x - 21, x + 21, v0 + 62, v1 - 10, (250, 206, 220))
        figure(reg, sprite, x + 1, v0 + 77, 56 if k == 0 else 84)
        reg.text(who, "ariblk.ttf", 8.0, *reg.at(x, v0 + 69), (120, 16, 50))
    for k, pose in enumerate((LEVEL + 2, RISING + 2, SPIN + 2, HIGH)):
        x = x0 + 40 + 70.5 * k
        reg.box_(x - 32, x + 32, v0 + 9, v0 + 46, (255, 250, 250))
        if k < 3:
            figure(reg, screens.sayo[pose], x, v0 + 11, 32)
        else:
            figure(reg, screens.ogre[pose], x, v0 + 10.5, 35)
    return reg


def sign():
    """The lit sign: the cabinet's name on pink stone over a blue wave and a yellow band, in a blue frame."""
    reg = Face(L, "sign", BLUE)
    reg.box_(-88, 88, 7, 80, (64, 104, 220))
    marble(reg, [(-87, 24)] + [(x, 24 + 9 * (1 - (x / 90) ** 2)) for x in range(-80, 88, 8)] + [(87, 24), (87, 78.5), (-87, 78.5)], 9)
    reg.box_(-87, 87, 7, 19, (236, 206, 60))
    reg.text("HIGH QUALITY AND BREATHTAKING GRAPHICS", "arialbd.ttf", 6.0, *reg.at(0, 13), (60, 54, 60))
    reg.area([(-32, 21), (-15, 21), (-11, 25), (-22, 28), (-35, 25)], WHITE)
    name(reg, 2, 45, 1.0)
    return reg


def stripe(region):
    """A side's stripe: pink over purple, bowed, and the cabinet's name in capitals on it. On the left side it reads down from the back."""
    reg = Face(L, region, C["flank"])
    long = math.dist(*L.STRIPE)

    def place(u, v):
        return u, v + 4 * L.BOW * (u / long) * (1 - u / long)
    steps = [long * k / 60 for k in range(61)]
    for low, high, colour in ((-9.0, 1.0, PURPLE), (1.0, 9.0, (206, 96, 152))):
        reg.area([place(u, high) for u in steps] + [place(u, low) for u in reversed(steps)], colour)
    first, last = L.WORD if region == "stripe_right" else (long - L.WORD[1], long - L.WORD[0])
    for k, letter in enumerate("IMPRESS"):
        u = first + (last - first) * (k + 0.5) / 7
        for width, colour in ((11.0, (238, 236, 240)), (5.6, PURPLE)):
            strokes(reg, CAPITALS[letter], lambda a, b: place(u + (a - 0.5) * 24 + (b - 0.5) * 9, -11 + b * 30), width, colour)
    return reg


def monitor():
    """The monitor's black front: smooth, a soft light down its middle, and the rim of its opening."""
    reg = Face(L, "monitor", (26, 29, 33))
    reg.soft([(-350, 560), (350, 560), (350, 657), (-350, 657)], (48, 53, 59), 20.0)
    reg.soft([(-350, -26), (350, -26), (350, 24), (-350, 24)], (46, 51, 57), 10.0)
    (x, (s0, s1)) = L.OPENING["x"], L.OPENING["s"]
    reg.box_(-x - 4, x + 4, s0 - 4, s1 + 4, (14, 15, 18), r=10)
    return reg


def doors():
    """The front under the panel: its three doors, their hinges, and the coin return."""
    reg = Face(L, "doors", C["white"])
    for x0, x1, z0, z1, r in L.DOORS:
        reg.box_(x0 - 2.2, x1 + 2.2, z0 - 2.2, z1 + 2.2, LINE, r=r + 2)
        reg.box_(x0, x1, z0, z1, (226, 228, 229), r=r)
    for _, x1, z0, z1, _ in L.DOORS[1:]:
        reg.box_(x1 + 3, x1 + 8, z0 + 14, z1 - 14, (190, 191, 192))
    x0, x1, z0, z1 = L.RETURN
    reg.box_(x0, x1, z0, z1, (34, 35, 38), r=3)
    reg.box_(x0 + 7, x1 - 7, z0 + 10, z1 - 6, (12, 12, 14), r=2)
    return reg


def speaker():
    """A speaker behind its grille."""
    reg = Face(L, "speaker", C["black"])
    for r, colour in ((52, (32, 33, 37)), (48, (17, 18, 21)), (20, (34, 35, 39))):
        reg.dot(211, 60, r, colour)
    image = np.asarray(reg.img, float)
    h, w = image.shape[:2]
    y, x = np.mgrid[:h, :w]
    dots = 1 + 0.10 * np.sin(x * 2 * math.pi / 8) * np.sin(y * 2 * math.pi / 8)
    image[..., :3] *= dots[..., None]
    reg.img = Image.fromarray(image.clip(0, 255).astype("uint8"))
    reg.draw = ImageDraw.Draw(reg.img)
    return reg


def mark():
    reg = Face(L, "mark", INK)
    reg.stamp(capcom(GOLD, None, 200), 0, 0, 48)
    return reg


def back():
    """The back: a vent along its top, the panel with two handles, the louvred cover and the hand-hold over the lower half."""
    reg = Face(L, "back", C["white"])
    dark = (150, 149, 144)
    reg.box_(-265, 265, 1262, 1300, dark, r=4)
    reg.box_(-262, 262, 1266, 1290, (186, 184, 176), r=3)
    reg.box_(-312, 312, 1028, 1186, LINE, r=3)
    reg.box_(-309, 309, 1031, 1183, C["white"], r=3)
    for x in (-283, -155, 0, 155, 283):
        for z in (1044, 1168):
            reg.dot(x, z, 6, dark)
    for x in (-218, 218):
        reg.box_(x - 58, x + 58, 1078, 1132, dark, r=3)
        reg.box_(x - 54, x + 54, 1084, 1122, (196, 192, 178), r=3)
    reg.box_(-228, 228, 812, 1006, LINE)
    reg.box_(-225, 225, 815, 1003, (226, 226, 222))
    for k in range(6):
        for x0, x1 in ((-178, -62), (62, 178)):
            reg.box_(x0, x1, 838 + 24 * k, 845 + 24 * k, (186, 186, 182), r=2)
    reg.box_(-44, 44, 856, 976, (232, 160, 52))
    reg.box_(-38, 38, 862, 950, (244, 226, 190))
    reg.box_(-262, 262, 672, 790, dark)
    reg.box_(-258, 258, 680, 744, (190, 188, 178))
    return reg


def main(made_up, paintings, out):
    os.makedirs(out, exist_ok=True)
    screens = Screens(made_up, paintings)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["white"])
    for reg in (panel(made_up, screens), card(made_up, paintings, screens), sign(), stripe("stripe_right"), stripe("stripe_left"), monitor(), doors(), speaker(), mark(), back()):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "cps3_print.png"), optimize=True)
    GLASS.framed(screens.frame(0)).save(os.path.join(out, "cps3_still.png"), optimize=True)
    print(f"CPS-3: cps3_print.png, cps3_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
