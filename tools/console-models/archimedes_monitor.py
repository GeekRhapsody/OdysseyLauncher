"""The Acorn Archimedes card's monitor (archimedes.py builds the card): Acorn's RGB Colour Monitor, in its own frame
(archimedes_layout.py has the measurements), then drawn at L.SCALE of its size with its case cut shorter behind (L.CUT), so that the
computer leads. Blender's Python.

Its front is one moulding, its opening sloping in to the picture tube's swelling outline, where the curved glass stands; behind it the
case steps down and slopes to its back, and it stands on a low foot, set in. The line round the screen's frame, the bar's joints,
Acorn's badge, the light and the side vents are printed (archimedes_print.py); its back is plain, as no photograph found shows it.
"""

import bmesh
from mathutils import Matrix

import archimedes_layout as L
from amiga import curved, rounded
from archimedes_computer import ATLAS, printed, tint
from card import smoothed
from mega_drive_cartridge import bevel, boolean, box
from retro_pc_kit import barrel, grid, loft, slab

M = L.MONITOR


def front(mat):
    """The front moulding: a rounded slab, the opening cut through it, its front printed."""
    half, tall, o, t = M["half"], M["tall"], M["opening"], M["tube"]
    body = slab("front", rounded(0.0, tall / 2, 2 * half, tall, M["r"], 5), 0.0, M["front"] + 9.0, mat)
    bevel(body, 3.0, segments=3, angle=60)
    boolean(body, box("behind", -200.0, 200.0, M["front"], M["front"] + 40.0, -10.0, 330.0, mat))     # no round edge at the seam
    low, high = o["z"]
    outer = barrel(0.0, (low + high) / 2, 2 * o["half"], high - low, o["r"], 0.0)
    inner = barrel(0.0, t["z"], *t["size"], t["r"], t["swell"])
    boolean(body, loft("walls", [(-5.0, outer), (0.0, outer), (t["deep"], inner), (80.0, inner)], mat))
    tint(grid(body, 40.0, "xz"), mat, "monitor")
    printed(body, mat, "mon", -half, tall, 2 * half, tall, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and c.y < 0.5)
    tint(body, mat, "frame", lambda c, n: abs(c.x) < o["half"] - 0.05 and low + 0.05 < c.z < high - 0.05 and 0.05 < c.y < t["deep"])
    return body


def tube(mat, video):
    """The glass, and the tube's dark face behind its edges."""
    g, deep = M["glass"], M["tube"]["deep"]
    glass = curved("glass", *g["size"], g["bulge"], lambda u, v: (u, 1 - v), video, 20, 14)
    glass.data.transform(Matrix.Translation((0.0, deep + 2.0, g["z"])))
    behind = curved("tube", g["size"][0] + 10.0, g["size"][1] + 10.0, 0.0, lambda u, v: ATLAS.swatch("black")(None), mat, 12, 8)
    behind.data.transform(Matrix.Translation((0.0, deep + 3.0, g["z"])))
    return behind, glass


def cut_round(body):
    """Cuts the case's faces along its vents' edges, so that their print has faces of its own, and just behind its step, so that the shade there
    stays by it."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for axis, values in ((1, M["vents"]["y"] + (160.0, 168.0, 180.0)), (2, M["vents"]["z"])):
        for value in values:
            at, normal = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
            at[axis], normal[axis] = value, 1.0
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=0.01, plane_co=at, plane_no=normal)
    bm.to_mesh(body.data)
    bm.free()
    return body


def shell(mat):
    """The case behind the front: open at its front, which the front moulding hides."""
    body = loft("body", [(y, rounded(0.0, (low + high) / 2, 2 * half, high - low, 9.0, 4)) for y, half, low, high in M["case"]], mat)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm, geom=[min(bm.faces, key=lambda f: f.calc_center_median().y)], context="FACES_ONLY")
    bm.to_mesh(body.data)
    bm.free()
    tint(cut_round(grid(body, 40.0)), mat, "monitor")
    (y0, y1), (z0, z1) = M["vents"]["y"], M["vents"]["z"]
    for side in (-1, 1):
        printed(body, mat, "mvent", y0, z1, y1 - y0, z1 - z0, lambda co: (co.y, co.z),
                lambda c, n: n.x * side > 0.8 and y0 - 1.0 < c.y < y1 + 1.0 and z0 - 1.0 < c.z < z1 + 1.0)  # noqa: B023
    return body


def monitor(mat, video):
    """The monitor's solids, its front first, and its glass, where they stand on the card."""
    behind, glass = tube(mat, video)
    f = M["foot"]
    base = tint(grid(box("foot", -f["half"], f["half"], *f["y"], -f["tall"], 4.0, mat), 50.0), mat, "monitor")
    solids = [smoothed(part, 32.0) for part in (front(mat), behind, shell(mat), base)]
    shorter = M["front"]
    for part in solids + [glass]:
        for v in part.data.vertices:
            v.co.y = v.co.y if v.co.y < shorter else shorter + (v.co.y - shorter) * L.CUT
        part.data.transform(Matrix.Translation(L.AT) @ Matrix.Scale(L.SCALE, 4))
    return solids, glass
