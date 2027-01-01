"""Draws the printing of the Arcade card, and its screen at rest, for arcade_midway.py. arcade_midway_layout.py has the sizes, the regions and the colours.

arcade_print.png: the sides' art, the sign, the front with its coin door, the surround of the screen, the control panel's overlay and the swatches plain parts
take their colour from. arcade_still.png: the game's title, the video's first frame.

Pac-Man's artwork is its makers', so a made-up game's takes its places in its manner and its inks (sky blue, red, black and the cabinet's own yellow): Hive
Hustle's hornet and bee where the monster and the hero were, one above the other on a black sweep with pieces of the maze about them, its name in an arc over
them, and the two again on the sign, the front and the panel. Run it with the system Python (Pillow, NumPy, SciPy), after paintings.py has made
the arcade_hive_* paintings:

    python tools/console-models/arcade_midway_print.py artifacts/console-paintings artifacts/arcade
"""

import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcade_midway_layout as L  # noqa: E402
from arcade_kit_print import Face, swatches  # noqa: E402
from arcade_midway_screens import GLASS, Screens  # noqa: E402
from classic_upright_print import INK, arc, arched, board, cast, glow, lifted, worn  # noqa: E402

C = L.COLOURS
YELLOW, BLUE, RED, WHITE = C["body"], (32, 150, 214), (226, 60, 48), (246, 246, 242)
DOTS = (246, 222, 90)
FACE = "BAUHS93.TTF"
PAINTED = (253, 216, 4)                        # the paintings' yellow ground


def side(art):
    """A side: the hornet and the bee on the black sweep between two pieces of the maze, and the name in an arc over them."""
    reg = Face(L, "side", YELLOW)
    board(reg, YELLOW, 0.07)
    middle = (490.0, 1200.0)
    arched(reg, "HIVE HUSTLE", FACE, 92.0, middle, 254.0, fill=YELLOW, left=BLUE, right=RED)
    for r, a0, a1, wide in ((320, -84, 84, 3.5), (330, -58, -8, 3.0), (330, 8, 66, 3.0), (340, -32, 24, 2.5)):
        arc(reg, middle, r, a0, a1, INK, wide)
    wide = 730.0
    reg.stamp(art, L.ART_MIDDLE, 262.0 + wide * art.height / art.width / 2, wide)
    return reg


def sign(people):
    """The sign, lit from behind: the name across it in an arc, with the chase under its middle, speeding."""
    reg = Face(L, "sign", (255, 248, 226))
    for k, (x0, x1, v) in enumerate(((-284, -150, 196), (-270, -120, 189), (-250, -168, 203), (132, 250, 196), (160, 284, 188), (190, 270, 203))):
        reg.seam([(x0, v - 7 * (1 if x0 < 0 else -1)), (x1, v + 4 * (1 if x0 < 0 else -1))], INK, 1.6 if k % 3 else 2.4)
    for k in range(7):
        v = 62 - 7.5 * k
        for side in (-1, 1):
            reg.seam([(side * (66 + 9 * (k % 3)), v), (side * (250 - 22 * (k % 4)), v - 15)], INK, 1.5 + 0.9 * (k % 2))
    arched(reg, "HIVE HUSTLE", FACE, 74.0, (0.0, -1010.0), 1136.0, grow=0.12, fill=(252, 216, 24), left=BLUE, right=RED)
    bee, hornet = people[0], people[1]
    reg.stamp(hornet, 44, 42, 92)
    reg.stamp(bee, -36, 40, 52)
    reg.soft([(96, 4), (230, 4), (230, 26), (96, 26)], (255, 248, 226), 4.0)
    reg.text("by", "ariali.ttf", 11.0, *reg.at(112, 14), INK)
    reg.text("ARCWAVE", "arialbi.ttf", 15.0, *reg.at(160, 14), INK)
    glow(reg, (255, 236, 190))
    return reg


def coin_door(reg):
    """The black coin door: the entry of each slot in bright metal with its price by it, and the returns under them."""
    (x0, x1), (z0, z1), r = L.DOOR["x"], L.DOOR["z"], L.DOOR["r"]
    reg.box_(x0 - 2, x1 + 2, z0 - 2, z1 + 2, (10, 10, 11), r=r + 2)
    reg.box_(x0, x1, z0, z1, (58, 58, 63), r=r)
    reg.box_(x0 + 4, x1 - 4, z0 + 4, z1 - 4, (25, 25, 28), r=r - 3)
    reg.box_(x0 + 24, x1 - 24, z1 - 40, z1 - 37, (52, 52, 57))
    reg.box_(x0 + 24, x0 + 27, z0 + 20, z1 - 40, (44, 44, 48))
    for k, (x, z) in enumerate(L.SLOTS):
        reg.box_(x - 25, x + 25, z - 16, z + 18, (10, 10, 11), r=2)
        reg.box_(x - 23, x + 23, z - 14, z + 16, (176, 178, 182), r=2)
        reg.box_(x - 21, x + 21, z + 2, z + 14, (212, 213, 216))
        reg.box_(x - 17, x + 17, z + 5, z + 10, (14, 14, 15))
        out = -1 if k == 0 else 1
        reg.box_(x + out * 50 - 20, x + out * 50 + 20, z - 20, z + 8, (12, 12, 13))
        reg.text("25¢", "arialbd.ttf", 19.0, *reg.at(x + out * 50, z - 6), (232, 44, 36))
        low = z0 + 66
        reg.box_(x - 46, x - 8, low - 16, low + 12, (46, 46, 51), r=2)
        reg.box_(x - 43, x - 11, low - 13, low + 9, (8, 8, 9), r=1)
    for x in (x0 + 34, x1 - 34):
        reg.dot(x, z1 - 15, 5.0, (150, 152, 156))


def front(art):
    """The yellow front: its coin door, and the side's art again in small under it."""
    reg = Face(L, "front", YELLOW)
    board(reg, YELLOW, 0.02)
    reg.soft([(-320, 830), (320, 830), (320, 796), (-320, 796)], (150, 120, 8), 16.0, 0.8)              # the shade under the control panel
    wide = 352.0
    reg.stamp(art, 0.0, 48.0 + wide * art.height / art.width / 2, wide)
    coin_door(reg)
    for x in (-199, 199):
        reg.dot(x, 640, 7.0, (20, 20, 22))
        reg.dot(x - 1, 641, 3.5, (120, 120, 124))
    return reg


def dotted(reg, x0, x1, v0, v1, colour=DOTS, step=7.0, size=1.7):
    """A frame of dots, the corners' larger."""
    nx, nv = max(1, round((x1 - x0) / step)), max(1, round((v1 - v0) / step))
    for k in range(nx + 1):
        for v in (v0, v1):
            reg.dot(x0 + (x1 - x0) * k / nx, v, size, colour)
    for k in range(nv + 1):
        for x in (x0, x1):
            reg.dot(x, v0 + (v1 - v0) * k / nv, size, colour)
    for x in (x0, x1):
        for v in (v0, v1):
            reg.dot(x, v, size * 1.8, colour)


def comb(reg, x, v, r, colour, width):
    """A cell of the honeycomb in two lines, one inside the other."""
    for size in (r, r * 0.70):
        reg.seam([(x + size * dx, v + size * dv) for dx, dv in ((0, 1), (0.866, 0.5), (0.866, -0.5), (0, -1), (-0.866, -0.5), (-0.866, 0.5), (0, 1))], colour, width)


def card(reg, x, v0, v1, lines):
    """An instruction card: pale, with grey lines where the small print can't be read."""
    reg.box_(x - 37, x + 37, v0, v1, (60, 136, 190))
    reg.box_(x - 35, x + 35, v0 + 2, v1 - 2, (214, 212, 204))
    reg.text(lines, "arialbd.ttf", 9.0, *reg.at(x, v1 - 12), INK)
    rows = int((v1 - v0 - 30) / 9)
    for k in range(rows):
        reg.box_(x - 28, x + (26 if k % 3 else 8), v1 - 27 - 9 * k, v1 - 24 - 9 * k, (122, 120, 114))


def surround(people):
    """The black surround of the screen, under its glass: the cast and pieces of the maze down each side in dotted frames, and the instructions."""
    reg = Face(L, "surround", (20, 20, 22))
    (wide, high), s = L.SCREEN["tube"], L.SCREEN["s"]
    bee, hornet = people[2], people[3]
    for side in (-1, 1):
        x = side * 224.0
        dotted(reg, x - 52, x + 52, 38, 462)
        reg.stamp(hornet if side < 0 else bee, x, 414, 74)
        reg.stamp(bee if side < 0 else hornet, x, 318, 74)
        comb(reg, x - 15, 250, 23, BLUE, 3.0)
        comb(reg, x + 15, 212, 23, BLUE, 3.0)
        card(reg, x, 56, 168, "HOW TO PLAY" if side < 0 else "POINTS")
    dotted(reg, -164, 164, 462, 506)
    for k in range(7):
        comb(reg, -120 + 40 * k, 484, 15, BLUE, 2.6)
    reg.box_(-wide / 2 - 9, wide / 2 + 9, s - high / 2 - 9, s + high / 2 + 9, (46, 46, 51), r=26)
    reg.box_(-wide / 2 - 5, wide / 2 + 5, s - high / 2 - 5, s + high / 2 + 5, (8, 8, 9), r=22)
    return reg


def panel(people):
    """The control panel's black overlay: the two rivals in a dotted frame, MOVE round the stick with an arrow for each way, and START GAME by its buttons."""
    reg = Face(L, "panel", (26, 26, 29))
    reg.box_(-298.5, 298.5, 14, 28, (58, 58, 63))                                                        # light along its front edge
    bee, hornet = people[2], people[3]
    dotted(reg, -272, -82, 36, 152)
    dotted(reg, 78, 274, 36, 152)
    reg.stamp(hornet, -222, 94, 92)
    reg.stamp(bee, -132, 94, 84)
    (x, v) = L.STICKS["p1"]
    for side in (-1, 1):
        for gap in (52, 59):
            reg.seam([(x + side * (gap - 26), v + gap), (x + side * gap, v + gap), (x + side * gap, v - gap + 4), (x + side * (gap - 26), v - gap + 4)], BLUE, 3.2)
    for dx, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        reg.area([(x + dx * 45, v + dv * 43), (x + dx * 27 + dv * 13, v + dv * 27 + dx * 13), (x + dx * 27 - dv * 13, v + dv * 27 - dx * 13)], RED)
    reg.text("MOVE", "arialbd.ttf", 12.0, *reg.at(x, v - 56), BLUE)
    for k, (bx, bv) in enumerate(L.BUTTONS["start"]):
        for j in range(k + 1):
            reg.stamp(bee, bx - 44 - 30 * j, bv, 32)
    reg.text("START GAME", "arialbd.ttf", 15.0, *reg.at(200, 90), RED)
    worn(reg)
    return reg


def main(paintings, out):
    os.makedirs(out, exist_ok=True)
    art = lifted(os.path.join(paintings, "arcade_hive_side.png"), PAINTED)
    art = art.crop(art.getbbox())
    people = cast(os.path.join(paintings, "arcade_hive_cast.png"))
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["body"])
    for reg in (side(art), sign(people), front(art), surround(people), panel(people)):
        reg.paste(image)
    swatches(L, image)
    image.save(os.path.join(out, "arcade_print.png"), optimize=True)
    GLASS.framed(Screens().frame(0)).save(os.path.join(out, "arcade_still.png"), optimize=True)
    print(f"Arcade: arcade_print.png, arcade_still.png in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
