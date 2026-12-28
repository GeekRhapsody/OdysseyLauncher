"""The Amiga card's monitor (amiga.py builds the card): the Commodore 1084S, in its own frame (amiga_layout.py has the
measurements). Blender's Python.

Its front frame is one moulding that leans back over an upright chin; the bezel is let into it, the gap round it printed,
its opening sloping in to the picture tube's swelling outline, where the curved glass stands. Behind the seam the case
narrows towards its top, steps down and slopes to the back, where the tube's cover stands out. The door over the controls,
the power button and its red light, the names, the grilles in its sides and its back's sockets are printed (amiga_print.py).
"""

import bmesh
from mathutils import Matrix

import amiga_layout as L
from amiga import curved, paint, solid
from amiga_computer import ATLAS, printed, tint
from card import smoothed
from mega_drive_cartridge import bevel, boolean, box, prism_x
from retro_pc_kit import barrel, grid, loft

M = L.MONITOR
# The front's frame: x across, v up it (as z), and y in from it.
FRONT = Matrix.Translation((0.0, *L.FRONT)) @ Matrix.Rotation(-L.LEAN, 4, "X")


def leaning(obj):
    obj.data.transform(FRONT)
    return obj


def frame(mat):
    """The front moulding: the chin, the leaning face with the bezel's place cut into it, and a hole behind for the tube."""
    low, high = M["chin"]
    seam = M["joint"]
    outline = [(0.0, low), (0.0, high), L.FRONT, M["top"], (seam + 9.0, 322.8), (seam + 9.0, 11.7)]
    body = prism_x("frame", outline, -M["half"], M["half"], mat)
    bevel(body, 2.6, segments=2)
    boolean(body, box("behind", -200.0, 200.0, seam, seam + 40.0, -10.0, 400.0, mat))     # no round edge at the seam
    b = M["bezel"]
    boolean(body, leaning(box("place", -b["half"], b["half"], -5.0, b["deep"], *b["v"], mat)))
    v0, v1 = M["opening"]["v"]
    boolean(body, leaning(box("hole", -158.0, 158.0, 0.0, 58.0, v0 - 8.0, v1 + 8.0, mat)))
    tint(grid(body, 40.0), mat, "monitor")
    chin = lambda c, n: n.y < -0.5 and c.y < 2.0 and c.z < high + 1.0  # noqa: E731
    printed(body, mat, "chin", -M["half"], 55.0, 2 * M["half"], 55.0, lambda co: (co.x, co.z), chin)
    inside = lambda c: abs(c.x) < b["half"] + 0.05 and 0.3 < (FRONT.inverted() @ c).y < 59.0 and c.y < seam - 1.0  # noqa: E731
    paint(body, mat, ATLAS.swatch("gap"),
          lambda c, n, name: inside(c) and b["v"][0] - 0.05 < (FRONT.inverted() @ c).z < b["v"][1] + 0.05)
    return body


def bezel(mat, video):
    """The bezel, its opening's walls sloping in to the tube's outline; the tube's dark face; and the glass before it."""
    b, o, t = M["bezel"], M["opening"], M["tube"]
    half, (v0, v1) = b["half"], b["v"]
    plate = box("bezel", -half, half, b["face"], 44.0, v0, v1, mat)
    outer = barrel(0.0, sum(o["v"]) / 2, 2 * o["half"], o["v"][1] - o["v"][0], o["r"], 0.0)
    inner = barrel(0.0, t["v"], *t["size"], t["r"], t["swell"])
    boolean(plate, loft("walls", [(-5.0, outer), (b["face"], outer), (t["deep"], inner), (50.0, inner)], mat))
    tint(grid(plate, 40.0, "xz"), mat, "bezel")
    printed(plate, mat, "bezel", -half, v1, 2 * half, v1 - v0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and c.y < 2.0)
    g = M["glass"]
    glass = curved("glass", *g["size"], g["bulge"], lambda u, v: (u, 1 - v), video, 20, 14)
    glass.data.transform(Matrix.Translation((0.0, t["deep"] + 1.6, g["v"])))
    behind = curved("tube", 320.0, 234.0, 0.0, lambda u, v: ATLAS.swatch("black")(None), mat, 12, 8)
    behind.data.transform(Matrix.Translation((0.0, t["deep"] + 2.4, t["v"])))
    return leaning(plate), leaning(behind), leaning(glass)


def open_front(case):
    """Takes away the case's front, inside the front moulding, so that its edge at the seam stays sharp."""
    bm = bmesh.new()
    bm.from_mesh(case.data)
    bmesh.ops.delete(bm, geom=[min(bm.faces, key=lambda f: f.calc_center_median().y)], context="FACES_ONLY")
    bm.to_mesh(case.data)
    bm.free()


def rear(mat):
    """The case behind the seam, narrowing to its top, the step down and the slope; the tube's cover; the foot."""
    case = loft("case", [(y, [(-top, z1), (top, z1), (foot, z0), (-foot, z0)]) for y, foot, top, z0, z1 in M["case"]], mat)
    open_front(case)
    bevel(case, 3.0, segments=2, angle=50)
    cover = loft("cover", [(y, [(-w, z1), (w, z1), (w, z0), (-w, z0)]) for y, w, z0, z1 in M["hump"]], mat)
    bevel(cover, 2.0, segments=1, angle=50)
    y0, y1, w = M["foot"]
    foot = solid("foot", [[(-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z)] for x, z in ((w - 6.0, 0.0), (w, 24.0))], mat)
    tall, wide = M["top"][1] + 2.0, M["case"][-1][0]
    for part in (case, cover, foot):
        tint(grid(part, 40.0), mat, "monitor")
        printed(part, mat, "rear", -M["half"], tall, 2 * M["half"], tall, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.5)
    printed(case, mat, "side", 0.0, tall, wide, tall, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.7)
    return [case, cover, foot]


def monitor(mat, video):
    """The monitor's solids, its frame and its bezel first, and its glass."""
    plate, behind, glass = bezel(mat, video)
    return [smoothed(part, 32.0) for part in [frame(mat), plate, behind] + rear(mat)], glass
