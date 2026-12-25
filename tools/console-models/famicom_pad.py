"""The Famicom's two controllers, docked on edge in its sides (fds.py): controller I on the left, II, with its microphone, on the
right. Each is lofted through the sections of fds_layout.PAD: the face's slab, the bead round its seam and the back's softer edge.
In the Famicom's frame. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import fds_layout as L
from amiga import paint, solid
from card import smoothed
from fds_kit import ATLASES, cord, printed, soft, tint
from nes_kit import quads
from relief import lathe, strip


def outline(by):
    (y0, y1), (z0, z1) = L.PAD["body"]
    return soft(y0 - by, y1 + by, z0 - by, z1 + by, L.PAD["r"] + by * 0.6, 4)


def cross(mat, place, y, side):
    """The D-pad: a cross standing out of its well, its arrows and the dish in its middle printed."""
    z, r, a, out = L.CROSS["z"], L.CROSS["reach"], L.CROSS["half"], L.CROSS["out"]
    shape = lambda d: [(p, q) for p, q in ((r - d, -a + d), (r - d, a - d), (a - d, a - d), (a - d, r - d), (-a + d, r - d), (-a + d, a - d), (-r + d, a - d), (-r + d, -a + d),  # noqa: E731
                                            (-a + d, -a + d), (-a + d, -r + d), (a - d, -r + d), (a - d, -a + d))]
    body = solid("cross", [[place(y + u, z + v, h) for u, v in shape(d)] for d, h in ((0.0, 0.0), (0.0, out - 0.5), (0.5, out))], mat)
    tint(smoothed(body, 30.0), mat, "ink")
    x0, x1, z0, z1 = L.VIEWS["cross"]
    uv, top = ATLASES[mat.name].uv("cross", x1 - x0, z1 - z0), place(0.0, 0.0, out).x
    paint(body, mat, lambda co: uv(side * (co.y - y) - x0, z1 - (co.z - z)), lambda c, n, kind: abs(c.x - top) < 0.01)
    return body


def build(m, number):
    """One controller and what its cord leaves from: a point and a direction."""
    side = -1 if number == "I" else 1
    gloss = m["gloss"]
    place = lambda y, z, h=0.0: Vector((side * (L.FACE + h), y, z))  # noqa: E731
    way = Vector((side, 0.0, 0.0))
    rings = [[(side * x, y, z) for y, z in outline(by)] for x, by in L.PAD["sections"]]
    if side > 0:
        rings.reverse()
    shell = strip("pad", rings, gloss, closed=True)
    if shell.data.polygons[0].normal.dot(shell.data.polygons[0].center - Vector((side * 70.0, 130.0, 34.6))) < 0:
        shell.data.flip_normals()
    parts = [tint(smoothed(shell, 50.0), gloss, "red"), tint(quads("back", [([(side * L.PAD["sections"][-1][0], y, z) for y, z in outline(L.PAD["sections"][-1][1])], -way)], gloss), gloss, "red")]
    behind, r = side * (L.PAD["sections"][-1][0] - 0.05), L.SCREWS["r"]
    holes = [([(behind, y + r * math.cos(a), z + r * math.sin(a)) for a in [2 * math.pi * k / 14 for k in range(14)]], -way) for y, z in L.SCREWS["at"]]
    parts.append(tint(quads("screws", holes, gloss), gloss, "maroon"))
    parts.append(face(gloss, number, place, way))
    parts.append(cross(gloss, place, L.CROSS_AT[number], side))
    turn = Matrix.Rotation(math.radians(90 * side), 4, "Y")
    b = L.BUTTONS
    for y in b[number]:
        cap = lathe("button", [(b["r"], 0.0), (b["r"], b["out"] - 0.9), (b["r"] - 0.35, b["out"] - 0.35), (b["r"] - 1.2, b["out"]), (0.0, b["out"] - 0.35)], gloss, 20)
        cap.data.transform(Matrix.Translation(place(y, b["z"])) @ turn)
        parts.append(tint(smoothed(cap, 40.0), gloss, "ink"))
    bar = lambda y, z, w, h, r, d, up: solid("bar", [[place(p, q, u) for p, q in soft(y - w / 2 + e, y + w / 2 - e, z - h / 2 + e, z + h / 2 - e, r - e * 0.5, 3)] for e, u in ((0.0, 0.0), (0.0, up - d), (d, up))], gloss)  # noqa: E731
    if number == "I":
        for y in L.PILLS["y"]:
            parts.append(tint(smoothed(bar(y, L.PILLS["z"], *L.PILLS["size"], 1.6, 0.4, L.PILLS["out"]), 40.0), gloss, "ink"))
    else:
        (y0, y1), (z0, z1) = L.MICROPHONE["y"], L.MICROPHONE["z"]
        grille = smoothed(bar((y0 + y1) / 2, (z0 + z1) / 2, y1 - y0, z1 - z0, 1.0, 0.4, L.MICROPHONE["out"]), 40.0)
        parts.append(tint(grille, gloss, "red"))
        parts.append(printed("grille", gloss, lambda y, z: place(y, z, L.MICROPHONE["out"] + 0.05), way))
        (y0, y1), (z0, z1) = L.VOLUME["y"], L.VOLUME["z"]
        parts.append(tint(smoothed(bar((y0 + y1) / 2, (z0 + z1) / 2, y1 - y0, z1 - z0, 0.5, 0.3, L.VOLUME["out"]), 40.0), gloss, "ink"))
    return parts, Vector((side * L.CORD["at"][0], L.PAD["body"][0][1], L.CORD["at"][1]))


def face(mat, number, place, way):
    """The face: the slab's flat, printed to its rounded edge."""
    ring = outline(L.PAD["sections"][0][1])
    obj = quads("face", [([place(y, z) for y, z in ring], way)], mat)
    y0, y1, z0, z1 = L.FACE_VIEW
    uv = ATLASES[mat.name].uv("pad1" if number == "I" else "pad2", y1 - y0, z1 - z0)
    across = (lambda y: y1 - y) if number == "I" else (lambda y: y - y0)         # read from outside: I with its back end to the left
    paint(obj, mat, lambda co: uv(across(co.y), z1 - co.z), lambda c, n, kind: True)
    return obj


def lead(m, start, side):
    """The cord from a controller's back end, down and round into the console's back (in the Famicom's frame)."""
    low, high = L.LEADS["z"]
    end = Vector((side * L.LEADS["x"], L.between(L.BACK, 10.0), (low + high) / 2 - 0.5))
    ring = lathe("grommet", [(6.1, -1.5), (6.1, 3.2), (5.5, 3.9), (2.0, 3.9), (0.0, 3.0)], m["black"], 20)
    ring.data.transform(Matrix.Translation(end) @ Matrix.Rotation(math.radians(-90), 4, "X"))
    path = [start + Vector((0.0, -2.0, 0.0)), start + Vector((side * 1.5, 9.0, -1.0)), start + Vector((side * 4.0, 27.0, -9.0)), Vector((side * 75.0, 229.0, 18.0)),
            Vector((side * 74.0, 232.0, -6.0)), Vector((side * 68.0, 232.0, -20.0)), Vector((side * 60.5, 231.0, -9.0)), end + Vector((0.0, 11.0, -2.0)), end + Vector((0.0, 3.0, 0.0)), end + Vector((0.0, -1.0, 0.0))]
    return [cord(m["black"], path, L.CORD["r"]), tint(smoothed(ring, 40.0), m["black"], "rubber")]
