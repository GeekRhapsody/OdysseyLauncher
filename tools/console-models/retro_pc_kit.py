"""The shapes the retro PC cards' parts are made of (retro_pc_monitor.py, retro_pc_case.py, retro_pc_desk.py): solids
from outlines, cylinders, cables, and grids, which give a large face the corners its baked shade needs. Blender's
Python.

A set's parts are moulded with booleans and bevels, whose flat faces have corners only at their edges: relief.shade()
would then spread a corner's dark across the whole face. grid() cuts a part along planes a step apart, so the shade
falls where it should: under the monitor, round a drive, beside a key.
"""

import math

import bmesh
from mathutils import Vector

from amiga import paint, rounded, solid
from mega_drive_cartridge import new_object


def grid(obj, step, axes="xyz"):
    """Cuts every face of obj along planes step apart across each axis, in its own frame."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for axis in ("xyz".index(a) for a in axes):
        lo, hi = min(v.co[axis] for v in bm.verts), max(v.co[axis] for v in bm.verts)
        count = round((hi - lo) / step)
        normal = Vector([1.0 if i == axis else 0.0 for i in range(3)])
        for k in range(1, count):
            at = normal * (lo + (hi - lo) * k / count)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=0.01, plane_co=at,
                                   plane_no=normal)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def slab(name, outline, y0, y1, mat):
    """A solid from an (x, z) outline, from y0 (its front) back to y1."""
    return solid(name, [[(x, y, z) for x, z in outline] for y in (y0, y1)], mat)


def loft(name, sections, mat):
    """A solid through sections front to back: each (y, outline), the outlines (x, z) with as many points each."""
    return solid(name, [[(x, y, z) for x, z in outline] for y, outline in sections], mat)


def bowed(cx, z0, w, h, r, drop, segments=4, across=12):
    """A front's outline, w x h over z0, its corners rounded, its bottom edge bowed: drop lower in its middle."""
    top = [p for p in rounded(cx, z0 + h / 2, w, h, r, segments) if p[1] > z0 + h / 2]
    ends = [(cx - w / 2, z0 + r), (cx - w / 2 + r * 0.3, z0 + r * 0.3)]
    foot = [(cx - w / 2 + r + (w - 2 * r) * k / across, z0 - drop * math.sin(math.pi * k / across))
            for k in range(across + 1)]
    return top + ends + foot + [(2 * cx - x, z) for x, z in reversed(ends)]


def barrel(cx, cz, w, h, r, swell, segments=4, along=6):
    """A picture tube's window: a rounded rectangle whose sides swell by `swell` in their middles."""
    corners = rounded(cx, cz, w, h, r, segments)
    n = segments + 1
    out = []
    for side in range(4):
        out += corners[side * n:(side + 1) * n]
        (x0, z0), (x1, z1) = corners[(side + 1) * n - 1], corners[(side + 1) * n % (4 * n)]
        nx, nz = (0.0, 1.0) if side == 0 else (-1.0, 0.0) if side == 1 else (0.0, -1.0) if side == 2 else (1.0, 0.0)
        for k in range(1, along):
            t = k / along
            out.append((x0 + (x1 - x0) * t + nx * swell * 4 * t * (1 - t),
                        z0 + (z1 - z0) * t + nz * swell * 4 * t * (1 - t)))
    return out


def cylinder(name, x, z, r, y0, y1, mat, n=20, tip=None):
    """A cylinder along y, from its front y0 to y1, its axis at (x, z); tip: its front's radius, if it narrows."""
    rings = [(y0, r)] if tip is None else [(y0, tip), (y0 + (r - tip) * 0.8, r)]
    return solid(name, [[(x + q * math.cos(2 * math.pi * k / n), y, z + q * math.sin(2 * math.pi * k / n))
                         for k in range(n)] for y, q in rings + [(y1, r)]], mat)


def turned(name, x, y, profile, mat, n=32, squash=1.0):
    """A solid of revolution about the vertical through (x, y), from (radius, z) points, bottom first; squash: its
    depth over its width."""
    return solid(name, [[(x + r * math.cos(2 * math.pi * k / n), y + squash * r * math.sin(2 * math.pi * k / n), z)
                         for k in range(n)] for r, z in profile], mat)


def tube(name, points, r, mat, sides=8):
    """A cable along points (Vectors), r thick, its ends capped."""
    bm = bmesh.new()
    rings = []
    normal = Vector((0.0, 0.0, 1.0))
    n = len(points) - 1
    for k, p in enumerate(points):
        tangent = (points[min(k + 1, n)] - points[max(k - 1, 0)]).normalized()
        normal = normal - tangent * normal.dot(tangent)
        normal = normal.normalized() if normal.length > 1e-6 else tangent.orthogonal().normalized()
        binormal = tangent.cross(normal)
        rings.append([bm.verts.new(p + (normal * math.cos(2 * math.pi * j / sides)
                                        + binormal * math.sin(2 * math.pi * j / sides)) * r) for j in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for j in range(sides):
            bm.faces.new([a[j], a[(j + 1) % sides], b[(j + 1) % sides], b[j]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_object(name, bm, mat)


def front_uv(uv, x0, z1):
    """UVs for a face seen from the front, its region drawn from (x0, z1), its top left."""
    return lambda co: uv(co.x - x0, z1 - co.z)


def print_front(obj, mat, uv, x0, z1, nearest=None):
    """Prints a part's faces that look at the viewer with a front's region; nearest: only those in front of this y."""
    paint(obj, mat, front_uv(uv, x0, z1),
          lambda c, n, name: n.y < -0.9 and (nearest is None or c.y < nearest))
    return obj
