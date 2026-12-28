"""The Atari ST card's monitor (atari_st.py builds the card): the SC1224, in its own frame (atari_st_layout.py has the
measurements). Blender's Python.

Its front is one moulding, its corners round, its opening sloping in to the picture tube's swelling outline, where the
curved glass stands; behind it the hood, a little smaller, then the case stepping in and narrowing to its back. It stands
on a low foot, set in. The badge, the light and the back's vents and sockets are printed (atari_st_print.py).
"""

import bmesh
from mathutils import Matrix

import atari_st_layout as L
from amiga import curved, rounded
from atari_st_computer import ATLAS, printed, tint
from card import smoothed
from mega_drive_cartridge import bevel, boolean, box
from retro_pc_kit import barrel, grid, loft, slab

M = L.MONITOR


def front(mat):
    """The front moulding: a rounded slab, the opening cut through it."""
    half, tall, o, t = M["half"], M["tall"], M["opening"], M["tube"]
    body = slab("front", rounded(0.0, tall / 2, 2 * half, tall, M["r"], 5), 0.0, M["front"] + 9.0, mat)
    bevel(body, 3.2, segments=3, angle=60)
    boolean(body, box("behind", -200.0, 200.0, M["front"], M["front"] + 40.0, -10.0, 300.0, mat))     # no round edge at the seam
    low, high = o["z"]
    outer = barrel(0.0, (low + high) / 2, 2 * o["half"], high - low, o["r"], 0.0)
    inner = barrel(0.0, t["z"], *t["size"], t["r"], t["swell"])
    boolean(body, loft("walls", [(-5.0, outer), (0.0, outer), (t["deep"], inner), (60.0, inner)], mat))
    tint(grid(body, 40.0, "xz"), mat, "monitor")
    printed(body, mat, "chin", -half, low, 2 * half, low, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and c.z < low - 0.5)
    tint(body, mat, "wall", lambda c, n: abs(c.x) < o["half"] - 0.05 and low + 0.05 < c.z < high - 0.05 and 0.05 < c.y < t["deep"])
    return body


def tube(mat, video):
    """The glass, and the tube's dark face behind its edges."""
    g, deep = M["glass"], M["tube"]["deep"]
    glass = curved("glass", *g["size"], g["bulge"], lambda u, v: (u, 1 - v), video, 20, 14)
    glass.data.transform(Matrix.Translation((0.0, deep + 1.6, g["z"])))
    behind = curved("tube", g["size"][0] + 10.0, g["size"][1] + 10.0, 0.0, lambda u, v: ATLAS.swatch("black")(None), mat, 12, 8)
    behind.data.transform(Matrix.Translation((0.0, deep + 2.4, g["z"])))
    return behind, glass


def shell(name, y0, y1, ends, r, mat):
    """A part of the case from y0 back to y1, between its two ends' (half width, foot, top); open at its front, which the part
    before it hides."""
    body = loft(name, [(y, rounded(0.0, (low + high) / 2, 2 * half, high - low, r, 4))
                       for y, (half, low, high) in zip((y0, y1), ends)], mat)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm, geom=[min(bm.faces, key=lambda f: f.calc_center_median().y)], context="FACES_ONLY")
    bm.to_mesh(body.data)
    bm.free()
    bevel(body, 3.0, segments=2, angle=60)
    return tint(grid(body, 40.0), mat, "monitor")


def monitor(mat, video):
    """The monitor's solids, its front first, and its glass."""
    half, tall = M["half"], M["tall"]
    behind, glass = tube(mat, video)
    hood = shell("hood", M["front"], M["hood"], M["hooded"], M["r"] - 1.0, mat)
    body = shell("body", M["hood"], M["deep"], M["case"], 12.0, mat)
    printed(body, mat, "rear", -half, tall, 2 * half, tall, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.5)
    f = M["feet"]
    foot = tint(grid(box("foot", -f["half"], f["half"], *f["y"], -L.LIFT, 12.0, mat), 40.0), mat, "mouse")
    return [smoothed(part, 32.0) for part in (front(mat), behind, hood, body, foot)], glass
