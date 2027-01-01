"""Draws the printing of the CPS-1 card, and its screen at rest, for cps1.py. cps1_layout.py has the sizes, the regions and the colours.

cps1_print.png: the sign, the control panel's overlay, the screen's surround, the speakers, the coin box's front and the swatches plain parts take
their colour from. cps1_still.png: the game's title, the video's first frame.

Street Fighter II: Champion Edition's artwork is Capcom's, so a made-up game's takes its places in its own manner and colours: Stormfist's name in a
round badge on grey granite, its fighters' faces in turquoise frames round the glass, the yellow cards and the red plates. CAPCOM's letters are public
domain (big_blue_print.py). Run it with the system Python (Pillow, NumPy, ImageMagick), after tools/made-up-games has made its library and paintings.py
the cps1_storm_* paintings:

    python tools/console-models/cps1_print.py artifacts/made-up-games artifacts/console-paintings artifacts/cps1
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps1_layout as L  # noqa: E402
from arcade_kit_print import Face, font, swatches  # noqa: E402
from big_blue_print import INK, RED, YELLOW, coin_door, granite, leaning, logo, plate, side, sign_plate, words  # noqa: E402
from cps1_screens import GLASS, Screens  # noqa: E402

C = L.COLOURS
WHITE, SKY, GOLD = (246, 246, 244), (20, 132, 214), (226, 150, 22)
STONE = ((180, 178, 164), (84, 83, 78))        # the panel's and the surround's granite: its pale ground and its flecks
LIT_STONE = ((166, 184, 196), (96, 112, 124))    # the sign's, bluer
FACES = [0, 1, 4, 6, 5, 9, 10, 11]             # the faces round the glass, by their places in the painting: four down the left, four down the right


def golden(name):
    """The game's name in the yellow of the badge it stands on, its own shading kept."""
    rgba = np.asarray(name, float)
    light = rgba[..., :3] @ (0.35, 0.45, 0.20) / 255
    stops = [(0.0, (14, 12, 8)), (0.12, (20, 16, 8)), (0.38, (206, 120, 10)), (0.62, (246, 206, 20)), (1.0, (255, 250, 190))]
    at = [s[0] for s in stops]
    rgb = np.stack([np.interp(light, at, [s[1][c] for s in stops]) for c in range(3)], -1)
    solid = np.clip(rgba[..., 3:] * 1.9 - 200, 0, 255)                      # without its glow
    img = Image.fromarray(np.concatenate([rgb, solid], -1).astype("uint8"), "RGBA")
    return img.crop(img.getchannel("A").point(lambda a: 255 if a > 90 else 0).getbbox())


def round_words(reg, text, rx, ry, middle, spread, size, over):
    """A word along the sign's oval: middle and spread in degrees, anticlockwise from its right; over its top, or under its foot."""
    cx, cy = 0.0, 186.0
    f = font("ARLRDBD.TTF", size * reg.sy)
    total = sum(f.getlength(c) for c in text)
    at = 0.0
    for c in text:
        wide = f.getlength(c)
        t = (at + wide / 2) / total - 0.5
        a = math.radians(middle - spread * t if over else middle + spread * t)
        at += wide
        glyph = Image.new("RGBA", (round(f.size * 1.6),) * 2, WHITE + (0,))
        ImageDraw.Draw(glyph).text((glyph.width / 2, glyph.height / 2), c, font=f, fill=WHITE, anchor="mm")
        lean = math.degrees(math.atan2(math.cos(a) / rx, math.sin(a) / ry)) if over else -math.degrees(math.atan2(math.cos(a) / rx, -math.sin(a) / ry))
        glyph = glyph.rotate(-lean, Image.BICUBIC)
        reg.stamp(glyph, cx + rx * math.cos(a), cy + ry * math.sin(a), glyph.width / reg.sx)


def sign(made_up):
    """The sign, lit from behind: the badge with the game's name in it, on granite, and the maker's plate under it."""
    reg = Face(L, "sign", LIT_STONE[0])
    granite(reg, 5, *LIT_STONE)
    cy = 186.0

    def oval(rx, ry, a0=0.0, a1=360.0, inner=None):
        steps = [math.radians(a0 + (a1 - a0) * k / 72) for k in range(73)]
        ring = [(rx * math.cos(a), cy + ry * math.sin(a)) for a in steps]
        return ring + ([(inner[0] * math.cos(a), cy + inner[1] * math.sin(a)) for a in reversed(steps)] if inner else [])
    reg.area(oval(251, 150), INK)
    reg.area(oval(247, 146, 8, 172), RED)
    reg.area(oval(247, 146, 188, 352), SKY)
    for side in (-1, 1):                                                     # the ribbon's ends, a burst in each
        reg.area([(side * x, v) for x, v in ((138, 222), (236, 214), (287, 230), (272, 190), (292, 138), (232, 148), (138, 150))], INK)
        reg.area([(side * x, v) for x, v in ((138, 218), (236, 210), (281, 224), (267, 190), (286, 143), (232, 152), (138, 154))], GOLD)
        burst = [((34 if k % 2 else 19) * math.cos(math.radians(k * 11.25)), (30 if k % 2 else 17) * math.sin(math.radians(k * 11.25))) for k in range(32)]
        reg.area([(side * 212 + x, 183 + v) for x, v in burst], WHITE)
        reg.area([(side * 212 + x, 183 + v) for x, v in ((4, 25), (-13, -2), (-1, -2), (-5, -25), (14, 5), (2, 5))], (214, 60, 120))
    reg.area(oval(157, 92), (160, 166, 168))
    reg.area(oval(150, 86), INK)
    round_words(reg, "THUNDER", 202, 117, 90, 92, 44, True)
    round_words(reg, "EDITION", 202, 117, 270, 88, 44, False)
    name = golden(logo(made_up, "stormfst"))
    reg.stamp(name, 0, cy + 6, 284)
    plate(reg, -50, 50, 5, 33)
    return reg


def panel():
    """The control panel: granite, a sunburst under each stick, the black plates round the buttons, the yellow card and the maker's plate."""
    reg = Face(L, "panel", STONE[0])
    granite(reg, 7, *STONE)
    for who in ("p1", "p2"):
        x, v = L.STICKS[who]
        reg.dot(x, v, L.STICKS["ring"], INK)
        reg.area([(x + (37 if k % 2 == 0 else 12) * math.cos(math.radians(22.5 * k)), v + (37 if k % 2 == 0 else 12) * math.sin(math.radians(22.5 * k))) for k in range(16)], YELLOW)
    for x0, x1, v0, v1 in L.LABELS:
        reg.box_(x0, x1, v0, v1, INK)
        for text, v in (("PUNCH", v1 + 9), ("KICK", v0 - 9)):
            reg.draw.text(reg.px((x0 + x1) / 2, v), text, font=font("ariblk.ttf", 12.0 * reg.sy), fill=INK, anchor="mm", stroke_width=round(1.4 * reg.sx), stroke_fill=STONE[0])
    for (x, v), text in zip(L.BUTTONS["start"], ("1 PLAYER", "2 PLAYERS")):
        reg.box_(x - 17, x + 17, v - 28, v - 17, INK)
        reg.text(text, "arialbd.ttf", 5.4, *reg.at(x, v - 22.5), WHITE)
    x0, x1, v0, v1 = L.CARD
    reg.box_(x0 - 4, x1 + 4, v0 - 4, v1 + 4, INK)
    reg.box_(x0, x1, v0, v1, YELLOW)
    words(reg, x0 + 7, x1 - 7, v1 - 6, 10.4, ["STORMFIST", "Once in a hundred years,", "twelve fighters cross the", "water to a temple island,", "where the storm chooses", "its champion.", "Now each can meet any", "other: sixty-six matches,",
                                              "and none of them alike.", "Learn every blow, and", "may the lightning be", "with you."])
    plate(reg, -50, 52, 4, 32)
    return reg


def surround(paintings):
    """The screen's surround: granite, four faces down each side, four pictures along its top, the red tags at its corners and the cards at its foot."""
    reg = Face(L, "surround", STONE[0])
    granite(reg, 9, *STONE)
    foot, top = L.OPENING["s"]
    faces = Image.open(os.path.join(paintings, "cps1_storm_faces.png")).convert("RGB")
    fw, fh = faces.width / 4, faces.height / 3

    def picture(img, x, s, wide, lean=0.0):
        framed = Image.new("RGBA", (360, 360), (14, 60, 70, 255))
        framed.paste(img.resize((324, 324), Image.LANCZOS), (18, 18))
        leaning(reg, framed, x, s, wide, lean)
    for k, place in enumerate(FACES):
        x, y = place % 4 * fw, place // 4 * fh
        face = faces.crop((round(x + 6), round(y + 6), round(x + fw - 6), round(y + fh - 6)))
        picture(face, -297 if k < 4 else 297, top - 62 - 92 * (k % 4) + (0 if k < 4 else 14), 66, (2, -2)[k % 2])
    for k, (sheet, cell, ground) in enumerate((("kira", 4, (246, 170, 110)), ("osho", 3, (236, 130, 130)), ("kira", 5, (244, 190, 120)), ("osho", 7, (236, 140, 120)))):
        picture(pose(paintings, sheet, cell, ground), (-206, -106, 116, 210)[k], top + 37, 62, (-3, 2, -2, 3)[k])
    leaning(reg, sign_plate(["NEW", "FIGHTERS!"], (88, 50), YELLOW, INK), 5, top + 37, 88, 0)
    for lines, x, s, wide, lean in ((["PLAYER", "AGAINST", "PLAYER!"], -302, top + 34, 74, 12), (["PICK A", "FIGHT!"], 300, top + 34, 74, -14), (["66", "POSSIBLE", "MATCHES!"], -302, foot - 30, 78, 12),
                                     (["THE", "ULTIMATE", "STORM!"], 300, foot - 26, 76, -14)):
        leaning(reg, sign_plate(lines, (wide, 52), RED, WHITE, "arialbi.ttf"), x, s, wide, lean)
    for x0, x1, head, lines in ((-252, -66, "HOW TO PLAY", ["Insert a coin and press 1 PLAYER or 2 PLAYERS.", "Choose one of twelve fighters with the joystick,", "then win two rounds out of three."]),
                                (70, 254, "YOUR CONTROLS", ["Joystick: move, crouch, jump, and back to guard.", "Top three buttons: punches. Lower three: kicks.", "Turn the joystick towards him, then punch."])):
        reg.box_(x0 - 2, x1 + 2, foot - 56, foot - 8, INK)
        reg.box_(x0, x1, foot - 54, foot - 10, YELLOW)
        reg.text(head, "arialbi.ttf", 9.0, *reg.at((x0 + x1) / 2, foot - 16), INK)
        words(reg, x0 + 6, x1 - 6, foot - 22, 7.4, lines + [""])
    plate(reg, -48, 52, foot - 50, foot - 15)
    x, edge = L.OPENING["x"], 4
    reg.box_(-x - edge, x + edge, foot - edge, top + edge, (30, 30, 32))
    return reg


def pose(paintings, sheet, cell, ground):
    """One of a fighter's poses cut from its sheet, its upper part on a flat colour, as a square picture."""
    img = Image.open(os.path.join(paintings, f"cps1_storm_{sheet}.png")).convert("RGB")
    size = img.width // 3
    part = img.crop((cell % 3 * size, cell // 3 * size, (cell % 3 + 1) * size, (cell // 3 + 1) * size))
    a = np.asarray(part, float)
    green = np.clip((a[..., 1] - np.maximum(a[..., 0], a[..., 2])) / 90.0, 0, 1)[..., None]
    a = a * (1 - green) + np.array(ground, float) * green
    ys, xs = np.where(green[..., 0] < 0.4)
    side = int(np.ptp(ys) * 0.62)
    x = int(np.median(xs[ys < ys.min() + side]))
    return Image.fromarray(a.astype("uint8")).crop((x - side // 2, ys.min() - 8, x + side - side // 2, ys.min() - 8 + side))


def speakers():
    """The black panel under the sign, a round of fine holes at each end."""
    reg = Face(L, "speakers", (19, 19, 22))
    reg.soft([(-340, 148), (340, 148), (340, 168), (-340, 168)], (44, 45, 50), 7.0)
    reg.box_(-344, 344, 0, 9, (58, 34, 26))                                  # the strip of bare wood along its foot
    for x in (-235, 235):
        reg.dot(x, 72, 49, (44, 45, 49))
        reg.dot(x, 72, 46, (30, 31, 34))
        for ring in range(1, 7):
            for k in range(ring * 7):
                a = 2 * math.pi * k / (ring * 7)
                reg.dot(x + 7.2 * ring * math.cos(a), 72 + 7.2 * ring * math.sin(a), 1.7, (8, 8, 9))
        reg.dot(x, 72, 5, (10, 10, 11))
    return reg


def front():
    """The coin box's front."""
    reg = Face(L, "front", C["body"])
    coin_door(reg, L)
    return reg


def main(made_up, paintings, out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["body"])
    for reg in (sign(made_up), panel(), surround(paintings), speakers(), front(), side(L)):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "cps1_print.png"), optimize=True)
    GLASS.framed(Screens(made_up, paintings).frame(0)).save(os.path.join(out, "cps1_still.png"), optimize=True)
    print(f"CPS-1: cps1_print.png, cps1_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
