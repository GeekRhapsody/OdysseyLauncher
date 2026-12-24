"""What nes.py and nes_pad.py build with: the NES's atlas, and sheets whose lines may cross, wells and flat quads, which
wii.py and wii_remote.py use too. Blender's Python.
"""

import bmesh
from mathutils import Vector
from mathutils.geometry import intersect_line_line_2d

import nes_layout as L
from card import Atlas, coloured
from mega_drive_cartridge import new_object
from relief import Sheet, strip

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def coloured_as(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


class CutSheet(Sheet):
    """A Sheet whose lines may cross, touch and overlap: cut() adds several at once, each split where another meets it."""

    def cut(self, lines, height):
        """lines: (points, closed) each; height(x, y) gives every point's."""
        spans = []
        for points, closed in lines:
            ends = points[1:] + points[:1] if closed else points[1:]
            spans += [(Vector(a), Vector(b)) for a, b in zip(points, ends) if (Vector(a) - Vector(b)).length > 1e-4]
        index, edges = {}, set()

        def corner(p):
            key = (round(p.x, 3), round(p.y, 3))
            if key not in index:
                index[key] = len(self.points)
                self.points.append(Vector(key))
                self.heights.append(height(*key))
            return index[key]
        for i, (a, b) in enumerate(spans):
            on = {0.0: a, 1.0: b}
            way, length = b - a, (b - a).length
            for j, (c, d) in enumerate(spans):
                if i == j or max(c.x, d.x) < min(a.x, b.x) - 0.01 or min(c.x, d.x) > max(a.x, b.x) + 0.01 \
                        or max(c.y, d.y) < min(a.y, b.y) - 0.01 or min(c.y, d.y) > max(a.y, b.y) + 0.01:
                    continue
                meet = intersect_line_line_2d(a, b, c, d)
                for p in [c, d] + ([meet] if meet else []):
                    t = (p - a).dot(way) / length ** 2
                    if 0.0 < t < 1.0 and (a + way * t - p).length < 2e-3:
                        on[t] = p
            chain = [corner(on[t]) for t in sorted(on)]
            edges |= {(min(p, q), max(p, q)) for p, q in zip(chain, chain[1:]) if p != q}
        self.edges += sorted(edges)


def quads(name, faces, mat):
    """Flat faces, each (corners, a direction it should face)."""
    bm = bmesh.new()
    for corners, way in faces:
        a, b, c = (Vector(p) for p in corners[:3])
        ring = corners if (b - a).cross(c - a).dot(Vector(way)) > 0 else list(reversed(corners))
        bm.faces.new([bm.verts.new(p) for p in ring])
    return new_object(name, bm, mat)


def well(outline, place, deep, mat, wall, floor, keep=lambda a, b: True, bed=None, tint=coloured_as):
    """A hole in a face: its wall and its floor, deep below the face (or where bed(u, v) puts it). outline: anticlockwise in
    the face's (u, v); place(u, v, height) stands it in space; keep(a, b) leaves out the wall between two corners;
    tint(obj, mat, tone) colours a part."""
    ring = list(reversed(outline))
    bed = bed or (lambda u, v: place(u, v, -deep))
    count = len(ring)
    sides = strip("well", [[bed(*p) for p in ring], [place(*p, 0.0) for p in ring]], mat, closed=True,
                  keep=lambda r, i: keep(ring[i], ring[(i + 1) % count]))
    parts = [tint(sides, mat, wall)]
    if floor:
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(bed(*p)) for p in outline])
        parts.append(tint(new_object("floor", bm, mat), mat, floor))
    return parts
