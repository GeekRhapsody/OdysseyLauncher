"""The Amstrad CPC card's monitor (amstrad_cpc.py builds the card): the CTM644, in its own frame (amstrad_cpc_layout.py has the
measurements). Blender's Python.

Its front is one moulding, spreading back to its joint with the case; its opening's flat walls run in to a ledge round the picture
tube, whose outline swells, where the curved glass stands. Behind it the case, falling a little to the back, then the hump over the
tube. It stands on four feet under a low base, set in. The badge, the controls and the carrying handle let into its top are
printed (amstrad_cpc_print.py). No photograph shows its back, so that is plain.
"""

import math

import bmesh
from mathutils import Matrix, Vector

import amstrad_cpc_layout as L
from amiga import curved, rounded
from amstrad_cpc_computer import ATLAS, printed, tint
from card import curve, smoothed
from mega_drive_cartridge import bevel, boolean, box, join
from retro_pc_kit import barrel, grid, loft, tube as cable, turned

M = L.MONITOR


def section(half, low, high, r=4.0):
    return rounded(0.0, (low + high) / 2, 2 * half, high - low, r, 3)


def front(mat):
    """The front moulding, going on into the case, with its opening: the walls, then the tube's surround."""
    (low, high), o, ledge, t = M["z"], M["opening"], M["ledge"], M["tube"]
    y, half, foot, top = M["joint"]
    inside = section(half - 4.0, foot + 4.0, top - 4.0)
    body = loft("front", [(0.0, section(M["half"] - 1.6, low, high - 1.6, 3.0)), (1.6, section(M["half"], low, high)),
                          (y, section(half, foot, top)), (y + 0.4, inside), (t["y"] + 12.0, inside)], mat)
    (a, b) = o["z"]
    outer = barrel(0.0, (a + b) / 2, 2 * o["half"], b - a, o["r"], 0.0)
    inner = barrel(0.0, ledge["z"], *ledge["size"], ledge["r"], ledge["swell"])
    around = barrel(0.0, t["z"], *t["size"], t["r"], t["swell"])
    boolean(body, loft("walls", [(-5.0, outer), (0.0, outer), (ledge["y"], inner), (t["y"], around), (80.0, around)], mat))
    tint(grid(body, 40.0, "xz"), mat, "monitor")
    within = lambda c: abs(c.x) < o["half"] - 0.05 and a + 0.05 < c.z < b - 0.05  # noqa: E731
    tint(body, mat, "ledge", lambda c, n: within(c) and 0.05 < c.y)
    tint(body, mat, "surround", lambda c, n: within(c) and ledge["y"] < c.y)
    tint(body, mat, "front", lambda c, n: n.y < -0.9)
    return printed(body, mat, "chin", lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and c.z < a - 0.5)


def glass(mat, video):
    """The glass, and the tube's dark face behind its edges."""
    g, y = M["glass"], M["tube"]["y"]
    face = curved("glass", *g["size"], g["bulge"], lambda u, v: (u, 1 - v), video, 20, 14)
    face.data.transform(Matrix.Translation((0.0, y + 1.2, g["z"])))
    behind = curved("tube", g["size"][0] + 8.0, g["size"][1] + 8.0, 0.0, lambda u, v: ATLAS.swatch("tube")(None), mat, 6, 4)
    behind.data.transform(Matrix.Translation((0.0, y + 2.0, g["z"])))
    return behind, face


def shell(name, sections, mat):
    """A part of the case through sections (y, half width, foot, top); open at its front, which the part before it hides."""
    body = loft(name, [(y, section(half, low, high, 5.0)) for y, half, low, high in sections], mat)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm, geom=[min(bm.faces, key=lambda f: f.calc_center_median().y)], context="FACES_ONLY")
    bm.to_mesh(body.data)
    bm.free()
    return tint(grid(body, 40.0), mat, "monitor")


def standing(mat):
    """The base it stands on, set in, and its feet."""
    f = M["foot"]
    base = grid(box("foot", -f["half"], f["half"], *f["y"], *f["z"], mat), 60.0, "xy")
    feet = [turned("foot", x, y, [(9.0, 0.0), (10.0, f["z"][0] + 1.0)], mat, 12) for x, y in M["feet"]]
    return tint(join([base] + feet, "foot"), mat, "base")


def leads(mat):
    """The two leads out of its foot: into the computer's MONITOR and 5V DC sockets. In the computer's frame."""
    parts = []
    for lead in L.LEADS:
        x, y, z = lead["start"]
        start = Vector((L.AT[0] + x, L.AT[1] + y, z))
        sx, sz = L.SOCKETS[lead["end"]]
        end = Vector((sx, L.plug(sz), sz))
        middle = start.lerp(end, 0.5)
        path = [start, Vector((start.x, start.y, 9.0)), Vector((middle.x, middle.y + 4.0, 4.0)), end + Vector((12.0, 26.0, -14.0)),
                end + Vector((0.0, 14.0, 0.0)), end]
        parts.append(cable("lead", [Vector(p) for p in curve([tuple(p) for p in path], 4)], lead["r"], mat, 8))
        parts.append(turned("plug", 0.0, 0.0, [(lead["plug"], 0.0), (lead["plug"], 13.0), (lead["r"] + 0.6, 17.0)], mat, 10))
        parts[-1].data.transform(Matrix.Translation(end + Vector((0.0, -1.0, 0.0))) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
    return smoothed(tint(join(parts, "leads"), mat, "lead"), 50.0)


def monitor(mat, video):
    """The monitor's solids, its front first, and its glass."""
    behind, face = glass(mat, video)
    body = shell("body", [(y, half, M["joint"][2], top) for y, half, top in M["case"]], mat)
    # The joint with the front goes round the case, so its sides take the edge of its top's printing, which has it.
    printed(body, mat, "lid", lambda co: (L.WINDOWS["lid"][1], co.y), lambda c, n: abs(n.x) > 0.7 and c.y < 162.0)
    printed(body, mat, "lid", lambda co: (co.x, co.y), lambda c, n: n.z > 0.7 and c.y < 162.0)
    hump = shell("hump", M["hump"], mat)
    parts = [front(mat), behind, body, hump, standing(mat)]
    bevel(body, 1.2, segments=1, angle=60)
    return [smoothed(part, 32.0) for part in parts], face
