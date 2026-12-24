"""The NES card's controller, for nes.py: the slab with its seam, its black face let into the top, the cross in its framed
well, SELECT's and START's housing, B's and A's squares. The measurements are nes_layout.PAD's; the printing is
nes_print.py's `pad`, projected from above. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import nes_layout as L
import plugs
from amiga import paint, rounded, solid
from card import smoothed
from mega_drive_cartridge import join
from nes_kit import ATLAS, CutSheet, coloured_as, well
from relief import inside, shade, strip
from saturn import inset

P = L.PAD
SINK = 0.35                  # how far the black face lies below the case's top
STAND = 0.35                 # how far the frames and squares stand above the black face


def cross(reach, half, r=0.0):
    """A cross's outline about its middle, anticlockwise, its outer corners cut by r."""
    arm = [(reach, -half + r), (reach, half - r), (reach - r, half)] if r else [(reach, -half), (reach, half)]
    if r:
        arm = [(reach - r, -half)] + arm
    out = []
    for k in range(4):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[k]
        out += [(x * c - y * s, x * s + y * c) for x, y in arm + [(half, half)]]
    return out


def pill(w, h, steps=5):
    return rounded(0.0, 0.0, w, h, h / 2 - 0.01, steps)


def moved(points, at):
    return [(x + at[0], y + at[1]) for x, y in points]


def sides(m):
    """The case's sides, with the seam and the rounded top edge. Returns them and the top's rim."""
    (w, d, h), e, mat = P["size"], P["edge"], m["case"]
    around = rounded(0.0, 0.0, w, d, P["corner"], 4)

    def ring(by, z):
        return [(x, y, z) for x, y in (inset(around, by) if by else around)]
    rows = [ring(0.9, 0.0), ring(0.0, 0.9), ring(0.0, P["seam"] - 0.25), ring(0.35, P["seam"] - 0.1),
            ring(0.35, P["seam"] + 0.1), ring(0.0, P["seam"] + 0.25)]
    rows += [ring(e * (1 - math.cos(math.radians(a))), h - e * (1 - math.sin(math.radians(a)))) for a in (0, 22, 45, 68, 90)]
    return coloured_as(strip("pad_sides", rows, mat, closed=True), mat, "pad"), [(x, y) for x, y, _ in rows[-1]]


def slab(m):
    """The case: its sides, and the top with everything let into it."""
    mat, h, (wall, rim) = m["case"], P["size"][2], sides(m)
    x0, x1, y0, y1 = P["face"]
    face = rounded((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 1.0, 3)
    (at, frame, hole, _), (hx0, hx1, hy0, hy1) = P["cross"], P["housing"]
    housing = rounded((hx0 + hx1) / 2, (hy0 + hy1) / 2, hx1 - hx0, hy1 - hy0, 1.6, 3)
    dish, bed = (rounded((hx0 + hx1) / 2, (hy0 + hy1) / 2, hx1 - hx0 - by, hy1 - hy0 - by, r, 3) for by, r in ((3.0, 0.9), (3.6, 0.6)))
    side, r = P["square"]
    squares = [moved(rounded(0.0, 0.0, side, side, r, 3), c) for c in P["ba"].values()]
    raised = [moved(cross(*frame, 0.8), at), housing] + squares
    pills = [moved(pill(P["pill"][0] + 0.7, P["pill"][1] + 0.7), c) for c in P["pills"]]
    rounds = [moved([((P["r"] + 0.35) * math.cos(2 * math.pi * k / 32), (P["r"] + 0.35) * math.sin(2 * math.pi * k / 32))
                     for k in range(32)], c) for c in P["ba"].values()]
    holes = [moved(cross(*hole, 0.3), at)] + pills + rounds
    black, high = h - SINK, h - SINK + STAND

    sheet = CutSheet()
    lines = [(rim, h), (face, h), (inset(face, 0.12), black)]
    lines += [(o, black) for o in raised] + [(inset(o, 0.25), high) for o in raised]
    lines += [(dish, high), (bed, high - 0.5)]
    lines += [(o, high - 0.5) for o in pills] + [(o, high) for o in holes[:1] + rounds]
    for line, z in lines:
        sheet.line(line, lambda x, y, z=z: z, closed=True)
    sheet.fill(lambda x, y: inside(inset(face, 1.0), x, y) and not any(inside(o, x, y) for o in raised), lambda x, y: black,
               6.0)
    top = sheet.build("pad_top", lambda x, y: inside(rim, x, y) and not any(inside(o, x, y) for o in holes), mat)
    left, right, bottom, high_ = L.PAD_VIEW
    view = ATLAS.uv("pad", right - left, high_ - bottom)
    coloured_as(top, mat, "pad")
    paint(top, mat, lambda co: view(co.x - left, high_ - co.y), lambda c, n, kind: inside(face, c.x, c.y))
    parts = [wall, top]
    for o, z, deep in [(holes[0], high, 4.0)] + [(o, high - 0.5, 3.0) for o in pills] + [(o, high, 3.0) for o in rounds]:
        parts += well(o, lambda x, y, d, z=z: (x, y, z + d), deep, mat, "well", "dark")
    x, y = P["pills"][0]                                    # SELECT never moves
    parts.append(coloured_as(button(pill(*P["pill"]), high + 0.7, high - 2.0, mat, (x, y)), mat, "rubber"))
    return parts


def button(outline, top, bottom, mat, at=(0.0, 0.0), round_=0.5, dish=0.0):
    """A button standing in its hole: its outline, its rounded edge, its top (dished by dish in its middle)."""
    rows = [(0.0, bottom), (0.0, top - round_), (round_ * 0.3, top - round_ * 0.3), (round_, top)]
    if dish:
        rows += [(1.9, top - dish * 0.55), (3.4, top - dish)]
    return solid("button", [[(x + at[0], y + at[1], z) for x, y in inset(outline, by)] for by, z in rows], mat)


def controller(m):
    """The controller at its place. Returns its fixed parts, its moving ones ({name: (object, place)}), and where its
    cable leaves it and which way."""
    (w, d, h), high = P["size"], P["size"][2] - SINK + STAND
    x, y, turn = P["at"]
    spin = Matrix.Rotation(math.radians(turn), 4, "Z")
    place = Matrix.Translation((x, y, -L.FEET)) @ spin

    case, gloss = m["case"], m["gloss"]
    (cx, cy), _, _, own = P["cross"]
    arms = solid("cross", [[(px, py, z) for px, py in (inset(cross(*own, 0.4), by) if by else cross(*own, 0.4))]
                           for by, z in ((0.0, -2.0), (0.0, 1.5), (0.2, 1.85), (0.5, 2.0))], gloss)
    dimple = solid("dimple", [[(r * math.cos(2 * math.pi * k / 16), r * math.sin(2 * math.pi * k / 16), z) for k in range(16)]
                              for r, z in ((2.5, 1.9), (2.3, 2.12), (1.4, 2.02), (0.5, 1.98))], gloss)
    whole, reach = coloured_as(join([arms, dimple], "cross"), gloss, "rubber"), own[0]
    view = ATLAS.uv("cross", 2 * reach, 2 * reach)
    paint(whole, gloss, lambda co: view(co.x + reach, reach - co.y), lambda c, n, kind: n.z > 0.9)
    moving = {"cross": (whole, (cx, cy, high))}
    start = coloured_as(button(pill(*P["pill"]), 0.7, -1.2, case), case, "rubber")
    moving["start"] = (start, (*P["pills"][1], high))
    ring = [(P["r"] * math.cos(2 * math.pi * k / 32), P["r"] * math.sin(2 * math.pi * k / 32)) for k in range(32)]
    for name, at in P["ba"].items():
        moving[name] = (coloured_as(button(ring, 2.5, -1.2, gloss, round_=0.7, dish=0.35), gloss, "red"), (*at, high))
    fixed = [smoothed(p, 30.0) for p in slab(m)]
    shade(fixed, fixed, reach=12.0, strength=0.7)
    cable = lambda o: coloured_as(o, case, "cable")  # noqa: E731
    relief, start_at, way = plugs.place([(cable, plugs.ribbed("grommet", -2.0, [(3.0, 3.2), (0.6, 2.2), (0.0, 2.2)],
                                                              None)[0])], 1.6, case, (P["cable"], d / 2, P["seam"] + 2.0),
                                        (0.0, 1.0, 0.0))
    shade([smoothed(p) for p in relief], relief, strength=0.0)
    for part in fixed + relief:
        part.data.transform(place)
    out = {}
    for name, (part, at) in moving.items():
        part.data.transform(spin)
        out[name] = (smoothed(part, 40.0), place @ Vector(at))
    return fixed + relief, out, place @ start_at, spin @ Vector(way)
