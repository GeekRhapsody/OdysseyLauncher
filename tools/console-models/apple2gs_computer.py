"""The Apple IIGS itself, for its card (apple2gs.py), and what the card's other parts share with it (apple2gs_devices.py): how they
take the atlas, and lofts through outlines seen from above. Blender's Python. apple2gs_layout.py has the measurements.

The case is two mouldings: the base, a wedge whose top edge rises to the back, its front end the shelf before the lid; and the lid
standing on that slope. Snow White's grooves, the joints between the two and the back's connectors are printed.
"""

import math

import bmesh
from mathutils import Matrix, Vector

import apple2gs_layout as L
from amiga import paint, rounded
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import box, new_object
from retro_pc_kit import grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


# ---- The atlas -------------------------------------------------------------------------------------------------------

def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def plastic(obj, mat, front="front", side="case", deck="deck"):
    """obj in the case's plastic, each face in the tone for the way it faces."""
    tint(obj, mat, side)
    tint(obj, mat, front, lambda c, n: n.y < -0.5)
    tint(obj, mat, deck, lambda c, n: n.z > 0.5)
    return tint(obj, mat, "under", lambda c, n: n.z < -0.5)


def printed(obj, mat, region, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region; place(co) gives where a corner stands in it."""
    a0, a1, b0, b1 = L.BOXES[region]
    uv = ATLAS.uv(region, a1 - a0, b1 - b0)

    def at(co):
        a, b = place(co)
        return uv(min(a1, max(a0, a)) - a0, b1 - min(b1, max(b0, b)))
    paint(obj, mat, at, lambda c, n, kind: keep(c, n))
    return obj


def moved(parts, x=0.0, y=0.0, z=0.0, scale=1.0):
    for part in parts:
        part.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Scale(scale, 4))
    return parts


# ---- Lofts -----------------------------------------------------------------------------------------------------------

def outline(half, y0, y1, r, stops=(), steps=3):
    """An oblong seen from above, its corners round, with a corner at each of `stops` down its sides: anticlockwise, its right half
    from front to back and then its left half, each point the mirror of one across it."""
    right = []
    for y, a0 in ((y0 + r, -90), (y1 - r, 0)):
        corner = [math.radians(a0 + 90 * k / steps) for k in range(steps + 1)]
        right += [(half - r + r * math.cos(a), y + r * math.sin(a)) for a in corner]
        if a0:
            right += [(half, stop) for stop in stops]
    return right + [(-x, y) for x, y in reversed(right)]


def loft(name, rings, mat):
    """A solid through outlines, (x, y, z) points, from its foot up; its ends are closed straight across, so that they may curve
    from front to back."""
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    for a, b in zip(verts, verts[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    for ring in (verts[0], verts[-1]):
        for i in range(n // 2 - 1):
            bm.faces.new([ring[i], ring[i + 1], ring[n - 2 - i], ring[n - 1 - i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_object(name, bm, mat)


def raised(points, height):
    """An outline's points at height(y)."""
    return [(x, y, height(y)) for x, y in points]


# ---- The computer ----------------------------------------------------------------------------------------------------

def base(mat):
    stops = (L.LIP["back"], 130.0, 240.0)

    def ring(inset, height, ahead=0.0):
        return raised(outline(L.WIDTH / 2 - inset, inset + ahead, L.DEPTH - inset, 3.0, stops), height)
    part = loft("base", [ring(1.4, lambda y: 0.0, 3.0), ring(0.5, lambda y: 1.2, 2.4), ring(0.3, L.groove, 0.4),
                         ring(0.0, L.groove), ring(0.0, lambda y: L.lip_top(y) - 1.5),
                         ring(0.5, lambda y: L.lip_top(y) - 0.5), ring(1.6, L.lip_top)], mat)
    grid(part, 24.0, "x")
    plastic(part, mat)
    printed(part, mat, "side", lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.9)
    printed(part, mat, "foot", lambda co: (co.x, co.z), lambda c, n: n.y < -0.8 and c.z < 24.0)
    return printed(part, mat, "lip", lambda co: (co.x, co.y), lambda c, n: n.z > 0.9 and c.y < 43.0)


def lid(mat):
    d = L.LID
    (low, high), stops = d["y"], (72.0, 160.0, 250.0)

    def ring(inset, y0, height):
        return raised(outline(d["half"] - inset, y0 + inset, d["back"] - inset, d["r"], stops), height)
    part = loft("lid", [ring(0.2, low, lambda y: L.lip_top(y) - 0.6), ring(0.0, high, lambda y: L.HEIGHT - 2.6),
                        ring(0.6, high, lambda y: L.HEIGHT - 0.8), ring(2.2, high, lambda y: L.HEIGHT)], mat)
    grid(part, 24.0)
    plastic(part, mat)
    printed(part, mat, "front", lambda co: (co.x, co.z), lambda c, n: n.y < -0.9)
    printed(part, mat, "top", lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    printed(part, mat, "side", lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.9)
    return printed(part, mat, "back", lambda co: (-co.x, co.z), lambda c, n: n.y > 0.9)


def computer(mat):
    """The computer, on its feet."""
    parts = moved([smoothed(base(mat), 30.0), smoothed(lid(mat), 30.0)], z=L.FEET)
    return parts + [tint(box("foot", x - 9.0, x + 9.0, y - 9.0, y + 9.0, 0.0, L.FEET + 0.5, mat), mat, "foot")
                    for x in (-118.0, 118.0) for y in (30.0, 322.0)]


def upright(half, height, r, y):
    """An oblong facing the viewer, standing on its foot: a ring for a solid that runs back."""
    return [(x, y, z) for x, z in rounded(0.0, height / 2, 2 * half, height, r, 4)]


def way(points):
    return [Vector(p) for p in points]
