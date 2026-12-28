"""The MSX card's monitor (msx.py builds the card): Philips's VS 0080, in its own frame (msx_layout.py has the measurements).
Blender's Python.

Its frame, and let into it behind a groove the screen's surround, whose opening slopes in to the picture tube's swelling outline,
where the curved glass stands; the strip of controls standing out under it; the case narrowing behind it and sloping down
to its back. It stands on a low foot, set in. The words, the door, the light and the back's vents and sockets are
printed (msx_print.py).
"""

import bmesh
from mathutils import Matrix

import msx_layout as L
from amiga import curved, rounded
from card import smoothed
from mega_drive_cartridge import bevel, boolean, box
from msx_computer import ATLAS, printed, tint
from retro_pc_kit import barrel, grid, loft, slab

M = L.MONITOR


def front(mat):
    """The frame's front with its groove, the surround and its opening."""
    half, (low, high), o, t, s = M["half"], M["z"], M["opening"], M["tube"], M["seam"]
    body = slab("front", rounded(0.0, (low + high) / 2, 2 * half, high - low, 3.0, 3), 0.0, M["case"][0][0] + 5.0, mat)
    bevel(body, 2.0, segments=2, angle=60)
    boolean(body, box("behind", -200.0, 200.0, M["case"][0][0], 80.0, 0.0, 340.0, mat))        # no round edge at the seam
    (a, b), w = s["z"], s["width"]
    groove = slab("groove", rounded(0.0, (a + b) / 2, 2 * s["half"], b - a, 2.0, 2), -5.0, s["deep"], mat)
    boolean(groove, slab("inner", rounded(0.0, (a + b) / 2, 2 * (s["half"] - w), b - a - 2 * w, 1.5, 2), -9.0, 9.0, mat))
    boolean(body, groove)
    (a, b), at = o["z"], t["z"]
    outer = barrel(0.0, (a + b) / 2, 2 * o["half"], b - a, o["r"], 0.0)
    inner = barrel(0.0, at, *t["size"], t["r"], t["swell"])
    boolean(body, loft("walls", [(-5.0, outer), (0.0, outer), (t["deep"], inner), (80.0, inner)], mat))
    tint(grid(body, 44.0, "xz"), mat, "frame")
    (za, zb), across = s["z"], s["half"]
    within = lambda c, d: abs(c.x) < across - d and za + d < c.z < zb - d  # noqa: E731
    tint(body, mat, "surround", lambda c, n: within(c, 0.5 * w) and c.y < t["deep"] + 0.1)
    return tint(body, mat, "groove",
                lambda c, n: 0.01 < c.y < s["deep"] + 0.1 and within(c, -0.05) and not within(c, w + 0.05))


def tube(mat, video):
    """The glass, and the tube's dark face behind its edges."""
    g, deep = M["glass"], M["tube"]["deep"]
    glass = curved("glass", *g["size"], g["bulge"], lambda u, v: (u, 1 - v), video, 20, 14)
    glass.data.transform(Matrix.Translation((0.0, deep + 1.6, g["z"])))
    behind = curved("tube", g["size"][0] + 8.0, g["size"][1] + 8.0, 0.0, lambda u, v: ATLAS.swatch("black")(None), mat, 12, 8)
    behind.data.transform(Matrix.Translation((0.0, deep + 2.4, g["z"])))
    return behind, glass


def shell(name, sections, mat):
    """A part of the case through sections (y, half width, foot, top); open at its front, which the part before it hides."""
    body = loft(name, [(y, rounded(0.0, (low + high) / 2, 2 * half, high - low, 3.0, 3)) for y, half, low, high in sections], mat)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm, geom=[min(bm.faces, key=lambda f: f.calc_center_median().y)], context="FACES_ONLY")
    bm.to_mesh(body.data)
    bm.free()
    return tint(grid(body, 44.0), mat, "frame")


def monitor(mat, video):
    """The monitor's solids, its front first, and its glass."""
    behind, glass = tube(mat, video)
    low, tall = M["z"][0], M["case"][0][2]
    sections = [(y, half, low + foot, top) for (y, half, top), foot in zip(M["case"], (1.0, 3.0, 14.0))]
    body = shell("body", sections, mat)
    printed(body, mat, "rear", -M["half"], tall, 2 * M["half"], tall, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.3)
    c, f = M["chin"], M["foot"]
    chin = box("chin", -M["half"], M["half"], -c["out"], 30.0, *c["z"], mat)
    bevel(chin, 1.6, segments=2)
    tint(grid(chin, 44.0, "x"), mat, "chin")
    printed(chin, mat, "chin", -M["half"], c["z"][1], 2 * M["half"], c["z"][1] - c["z"][0], lambda co: (co.x, co.z),
            lambda c, n: n.y < -0.9)
    foot = tint(grid(box("foot", -f["half"], f["half"], *f["y"], 0.0, 24.0, mat), 44.0), mat, "chin")
    return [smoothed(part, 32.0) for part in (front(mat), behind, body, chin, foot)], glass
