"""What the Famicom Disk System's parts (fds.py, famicom.py, famicom_pad.py, ram_adapter.py) are built with: its two atlases, walls
turned the way they should face, flat sheets with holes, printed pieces and cords. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import fds_layout as L
from amiga import paint, rounded
from card import Atlas, coloured, curve, smoothed
from nes_kit import CutSheet, quads
from relief import inside, strip

ATLASES = {name: Atlas(L.ATLAS, L.REGIONS, L.SWATCHES) for name in ("shell", "gloss")}
ATLASES["black"] = Atlas(L.ATLAS, L.DARK_REGIONS, L.DARK_SWATCHES)
ON = 0.06                                                  # how far what lies on a face stands out of it


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLASES[mat.name], tone)


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def soft(x0, x1, y0, y1, r, n=3):
    """A rectangle's outline, its corners rounded."""
    return rounded((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, r, n)


def spread(a, b, step):
    n = max(1, round(abs(b - a) / step))
    return [a + (b - a) * k / n for k in range(n + 1)]


def inset(outline, d):
    """A closed outline (anticlockwise) moved in by d, its corners mitred."""
    out = []
    for k, p in enumerate(outline):
        p, a, b = Vector(p), Vector(outline[k - 1]), Vector(outline[(k + 1) % len(outline)])
        u, v = (p - a).normalized(), (b - p).normalized()
        n, m = Vector((-u.y, u.x)), Vector((-v.y, v.x))
        out.append(tuple(p + (n + m) * (d / max(0.3, 1 + n.dot(m)))))
    return out


def wall(name, lines, mat, out, closed=False):
    """A surface through lines of points, turned so that it faces out: a direction, or a function of a place giving one."""
    way = out if callable(out) else (lambda p: Vector(out))
    obj = strip(name, lines, mat, closed=closed)
    if sum(p.normal.dot(way(p.center)) * p.area for p in obj.data.polygons) < 0:
        obj.data.flip_normals()
    return obj


def flat(name, outline, holes, mat, place, step=16.0):
    """A sheet over an outline, holes cut in it: place(u, v) stands it, (u, v) turning anticlockwise as it's looked at."""
    sheet = CutSheet()
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    sheet.cut([(line, True) for line in [outline] + holes], lambda u, v: 0.0)
    sheet.fill(keep, lambda u, v: 0.0, step, clear=0.45)
    return sheet.build(name, keep, mat, lambda u, v, h: place(u, v))


def rim(name, outlines, mat, place):
    """A wall through closed outlines of a face, each (outline, how far out of it), the outermost first."""
    return strip(name, [[place(u, v, h) for u, v in reversed(line)] for line, h in reversed(outlines)], mat, closed=True)


def printed(name, mat, place, way):
    """A region's piece, the size its view gives, standing at place(across, up); way: where it faces."""
    x0, x1, y0, y1 = L.VIEWS[name]
    corners = rect(x0, x1, y0, y1)
    obj = quads("print", [([place(*p) for p in corners], way)], mat)
    uv = ATLASES[mat.name].uv(name, x1 - x0, y1 - y0)
    where = {tuple(round(c, 3) for c in place(*p)): uv(p[0] - x0, y1 - p[1]) for p in corners}
    paint(obj, mat, lambda co: where[tuple(round(c, 3) for c in co)], lambda c, n, kind: True)
    return obj


def cord(mat, points, r, tone="cord", sides=8, steps=5):
    """A cord through points."""
    line, rings, normal = [Vector(p) for p in curve(points, steps)], [], Vector((0.0, 0.31, 0.95))
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * r) for a in [2 * math.pi * j / sides for j in range(sides)]])
    return tint(smoothed(strip("cord", rings, mat, closed=True), 60.0), mat, tone)


def moved(objects, by):
    for obj in objects:
        obj.data.transform(Matrix.Translation(by))
    return objects
