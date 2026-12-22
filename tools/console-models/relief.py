"""Moulded surfaces for the console cards: a case's top as one curved sheet with its edges, dishes and creases where they
are on the real thing, and the shade its hollows hold. Blender's Python.

`Sheet` builds a surface from a plan (the lines that must be edges: outlines, creases, a dish's rim) and a height at each
point, filling between the lines with an even spread of points, so a curved case is smooth where it is smooth and sharp
only on its lines; `crisp` keeps a shallow crease sharp. `strip` joins rows of points into a wall. `shade` bakes how much
of the sky each corner sees into the meshes' vertex colours, which the launcher multiplies into the base colour
(docs/ARCHITECTURE.md A7, "Materials"): it draws no shadows, so without it a white console's gaps and dishes vanish.
"""

import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

from mega_drive_cartridge import new_object


def inside(outline, x, y):
    """Whether a point is inside a closed outline."""
    hit = False
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            hit = not hit
    return hit


def distance(lines, x, y):
    """The distance from a point to the nearest of some segments, each ((x0, y0), (x1, y1))."""
    best = 1e9
    for (x0, y0), (x1, y1) in lines:
        dx, dy = x1 - x0, y1 - y0
        length = dx * dx + dy * dy
        t = 0.0 if length == 0 else min(1.0, max(0.0, ((x - x0) * dx + (y - y0) * dy) / length))
        best = min(best, (x0 + dx * t - x) ** 2 + (y0 + dy * t - y) ** 2)
    return math.sqrt(best)


class Sheet:
    """A surface over a plan: lines that must be edges, points between them, and the height of each."""

    def __init__(self):
        self.points, self.heights, self.edges = [], [], []

    def line(self, points, height, closed=False):
        """An edge through points, its height height(x, y) or a list of heights."""
        start = len(self.points)
        for k, (x, y) in enumerate(points):
            self.points.append(Vector((x, y)))
            self.heights.append(height(x, y) if callable(height) else height[k])
        count = len(points)
        self.edges += [(start + k, start + (k + 1) % count) for k in range(count if closed else count - 1)]

    def segments(self):
        return [(tuple(self.points[a]), tuple(self.points[b])) for a, b in self.edges]

    def fill(self, keep, height, step, clear=0.6):
        """Points step apart wherever keep(x, y), none nearer a line than clear steps."""
        lines = self.segments()
        xs, ys = [p.x for p in self.points], [p.y for p in self.points]
        y, odd = min(ys) + step / 2, False
        while y < max(ys):
            x = min(xs) + (step / 2 if odd else 0.0)
            while x < max(xs):
                if keep(x, y) and distance(lines, x, y) > step * clear:
                    self.points.append(Vector((x, y)))
                    self.heights.append(height(x, y))
                x += step
            y, odd = y + step * 0.866, not odd

    def build(self, name, keep, mat, place=lambda x, y, z: (x, y, z), flip=False):
        """The mesh: every triangle whose middle keep(x, y) accepts, each point placed by place(x, y, height)."""
        points, _, faces, origins, _, _ = delaunay_2d_cdt(self.points, self.edges, [], 0, 1e-5)
        crossed = [tuple(round(c, 2) for c in p) for p, o in zip(points, origins) if not o]
        if crossed:
            raise ValueError(f"{name}: lines cross at {crossed}")
        bm = bmesh.new()
        verts = [bm.verts.new(place(p.x, p.y, self.heights[o[0]])) for p, o in zip(points, origins)]
        for face in faces:
            x, y = (sum(points[i][axis] for i in face) / len(face) for axis in (0, 1))
            if keep(x, y):
                bm.faces.new([verts[i] for i in (reversed(face) if flip else face)])
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        return new_object(name, bm, mat)


def crisp(obj, lines, above=0.0):
    """Keeps a mesh sharp along lines ((x0, y0), (x1, y1)) in its plan, where its two sides meet at too small an angle for
    smoothing by angle to; above: the height its edges there are over."""
    mesh = obj.data
    on = [v.co.z > above and distance(lines, v.co.x, v.co.y) < 0.02 for v in mesh.vertices]
    for edge in mesh.edges:
        if all(on[v] for v in edge.vertices):
            edge.use_edge_sharp = True
    return obj


def strip(name, rows, mat, closed=False, keep=lambda row, column: True):
    """A wall through rows of points, one row above the other: seen from the right of the rows' direction (from outside,
    for rows running anticlockwise from above). keep(row, column) leaves out quads."""
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in row] for row in rows]
    count = len(rows[0])
    for r, (a, b) in enumerate(zip(verts, verts[1:])):
        for i in range(count if closed else count - 1):
            j = (i + 1) % count
            if keep(r, i):
                bm.faces.new([a[i], a[j], b[j], b[i]])
    return new_object(name, bm, mat)


def lathe(name, profile, mat, segments=28):
    """A solid of revolution about z from (radius, z) points, bottom first; a radius of 0 closes it."""
    rows = [[(r * math.cos(2 * math.pi * k / segments), r * math.sin(2 * math.pi * k / segments), z)
             for k in range(segments)] for r, z in profile if r > 0]
    obj = strip(name, rows, mat, closed=True)
    if profile[-1][0] == 0:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        ring = bm.verts[len(bm.verts) - segments:]
        top = bm.verts.new((0.0, 0.0, profile[-1][1]))
        for k in range(segments):
            bm.faces.new([ring[k], ring[(k + 1) % segments], top])
        bm.to_mesh(obj.data)
        bm.free()
    return obj


def sky(count):
    """Directions over the upper half, more of them near the top (cosine-weighted)."""
    out = []
    for k in range(count):
        u, a = (k + 0.5) / count, k * math.pi * (3 - math.sqrt(5))
        out.append(Vector((math.sqrt(u) * math.cos(a), math.sqrt(u) * math.sin(a), math.sqrt(1 - u))))
    return out


def shade(objects, blockers, reach=30.0, strength=0.75, rays=72, ground=None):
    """Bakes occlusion into objects' vertex colours: 1 in the open, down to 1 - strength in a hollow. blockers: what
    blocks the sky, objects themselves included if they should; ground: the height of a floor that does too. Only what
    is within reach counts, less the further it is. Objects are taken where they stand (matrix_world)."""
    if strength == 0.0:                                    # in the open: white, so a join keeps the others' shade
        rays = 0
    bpy.context.view_layer.update()
    verts, faces = [], []
    for o in blockers:
        start = len(verts)
        verts += [o.matrix_world @ v.co for v in o.data.vertices]
        faces += [[start + i for i in p.vertices] for p in o.data.polygons]
    tree, directions = BVHTree.FromPolygons(verts, faces), sky(rays)

    def openness(point, normal):
        if not directions:
            return 1.0
        turn = Vector((0.0, 0.0, 1.0)).rotation_difference(normal)
        start, blocked = point + normal * 0.15, 0.0
        for d in directions:
            ray = turn @ d
            hit = tree.ray_cast(start, ray, reach)[3]
            if ground is not None and ray.z < 0:
                floor = (ground - start.z) / ray.z
                hit = floor if hit is None or floor < hit else hit
            if hit is not None and hit < reach:
                blocked += 1 - max(0.0, hit) / reach
        return 1 - strength * blocked / rays

    for o in objects:
        mesh, seen = o.data, {}
        layer = mesh.color_attributes.new(name="Shade", type="FLOAT_COLOR", domain="CORNER")
        for corner, normal in zip(mesh.loops, mesh.corner_normals):
            n = Vector(normal.vector)
            at = (corner.vertex_index, round(n.x, 2), round(n.y, 2), round(n.z, 2))
            if at not in seen:
                seen[at] = openness(o.matrix_world @ mesh.vertices[corner.vertex_index].co, o.matrix_world.to_3x3() @ n)
            layer.data[corner.index].color = (seen[at],) * 3 + (1.0,)
        mesh.color_attributes.active_color = layer
