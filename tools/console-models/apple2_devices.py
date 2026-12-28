"""The Apple II card's other machines (apple2.py builds the card): a Disk II drive with its flap and its light, the Monitor
II, and the floppy, each in its own frame (apple2_layout.py has the measurements). Blender's Python.

A drive is a plain box with its black front let into it: a band stands out across the front with the slot in it, its lower
lip slanting in, and the flap fills the opening in the middle, over the hollow for a finger. The flap is a part of its own,
its top front edge at its origin. The monitor's front holds the screen's surround, which stands out of a dark opening on its
own mount, its walls sloping in to the picture tube's swelling outline, where the curved glass stands; a notch in its top
corner shows the power light; the case behind it slants down to its back, where a box stands out. The words, vents, joints
and sockets are printed (apple2_print.py).
"""

import math

import bmesh
from mathutils import Matrix

import apple2_layout as L
from amiga import curved, rounded, solid
from apple2_computer import ATLAS, printed, tint
from card import smoothed
from mega_drive_cartridge import bevel, boolean, box, prism_x
from relief import lathe
from retro_pc_kit import barrel, grid, loft, slab

D, M = L.DRIVE, L.MONITOR
W, DEEP, TALL = D["size"]


# ---- The Disk II -----------------------------------------------------------------------------------------------------

def black_front(shell, n, mat):
    """Lets the black front into a drive's shell, with its band, its slot and its opening; drive n's words."""
    p, b, s, g, (lip, low, back) = D["panel"], D["band"], D["slot"], D["gap"], D["lip"]
    (z0, z1), (x0, x1) = p["z"], g["x"]
    boolean(shell, slab("front", rounded(0.0, (z0 + z1) / 2, 2 * p["half"], z1 - z0, p["r"], 3), -5.0, p["y"], mat))
    band = box("band", -p["half"], p["half"], b["out"], 5.0, *b["z"], mat)
    bevel(band, 0.5, segments=1)
    slope = (s["z"][0] - low) / (back - b["out"])
    cuts = [box("slot", -s["half"], s["half"], -6.0, s["deep"] if n == 1 else 14.0, *s["z"], mat),
            prism_x("lip", [(-4.0, s["z"][0] - slope * (back + 4.0)), (back, s["z"][0]), (-4.0, s["z"][0] + 0.3)], -lip, lip, mat),
            prism_x("gap", [(-6.0, D["ramp"][0][1])] + list(D["ramp"]) + [(g["deep"], D["ramp"][-1][1]), (g["deep"], g["z"][1]),
                                                                         (-6.0, g["z"][1])], x0, x1, mat)]
    for part in (shell, band):
        for cut in cuts:
            copy = cut.copy()
            copy.data = cut.data.copy()
            shell.users_collection[0].objects.link(copy)
            boolean(part, copy)
    return band


def black_tone(c, m):
    """The swatch of a face of a drive's black front, by its middle and its normal; none for the case's."""
    half, (z0, z1) = D["panel"]["half"], D["panel"]["z"]
    if abs(c.x) > half + 0.05 or not z0 - 0.05 < c.z < z1 + 0.05 or c.y > DEEP - 1.0:
        return None
    if c.y > 20.5 or (c.y > 5.05 and c.z > D["slot"]["z"][0] - 0.2):
        return "inside"
    return "ledge" if m.z > 0.3 else "rough"


def drive(n, mat):
    """Drive n (1 the left): its solids but for its flap."""
    shell = box(f"drive{n}", -W / 2, W / 2, 0.0, DEEP, 0.0, TALL, mat)
    bevel(shell, 2.6, segments=3)
    band = black_front(shell, n, mat)
    for part in (shell, band):
        grid(part, 30.0)
        tint(part, mat, "case")
        for name in ("rough", "inside", "ledge"):
            tint(part, mat, name, lambda c, m, name=name: black_tone(c, m) == name)
        printed(part, mat, f"drive{n}", -W / 2, TALL, W, TALL, lambda co: (co.x, co.z), lambda c, m: m.y < -0.35 and c.y < 20.5 and m.z < 0.3)
    printed(shell, mat, "drive_side", 0.0, TALL, DEEP, TALL, lambda co: (co.y, co.z), lambda c, m: abs(m.x) > 0.7 and abs(c.x) > W / 2 - 2.0)
    printed(shell, mat, "drive_top", -W / 2, DEEP, W, DEEP, lambda co: (co.x, co.y), lambda c, m: m.z > 0.7 and c.z > TALL - 2.0)
    x, z, r = D["lamp"]
    feet = [tint(box("foot", sx * 58.0 - 8.0, sx * 58.0 + 8.0, y - 8.0, y + 8.0, -D["feet"], 1.0, mat), mat, "black")
            for sx in (-1, 1) for y in (24.0, 196.0)]
    return [smoothed(part, 32.0) for part in (shell, band, lamp("unlit", r, mat, (x, D["panel"]["y"], z)))] + feet


def lamp(name, r, mat, at=(0.0, 0.0, 0.0)):
    """IN USE's light: a dome facing the viewer, in a swatch's colour."""
    dome = lathe("lamp", [(r, 0.0), (0.8 * r, 0.45 * r), (0.42 * r, 0.7 * r), (0.0, 0.78 * r)], mat, 14)
    dome.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(90), 4, "X"))
    return tint(dome, mat, name)


def flap(n, mat):
    """A drive's flap, shut, its top front edge at its origin; and where that is in its drive."""
    f, y = D["flap"], D["panel"]["y"]
    (z0, z1), out, edge = f["z"], D["band"]["out"] - y, D["band"]["z"][1]
    part = prism_x("flap", [(out, z0 - z1), (f["thick"], z0 - z1), (f["thick"], 0.0), (0.0, 0.0), (0.0, edge - z1 + 0.6), (out, edge - z1)],
                   f["x"][0], f["x"][1], mat)
    bevel(part, 0.4, segments=1)
    tint(grid(part, 14.0, "xz"), mat, "rough")
    tint(part, mat, "ledge", lambda c, m: m.z > 0.3)
    printed(part, mat, f"drive{n}", -W / 2, TALL, W, TALL, lambda co: (co.x, co.z + z1), lambda c, m: m.y < -0.35 and m.z < 0.3)
    return smoothed(part, 30.0), (0.0, y, z1)


# ---- The Monitor II --------------------------------------------------------------------------------------------------

def frame(mat):
    """The monitor's front moulding: the opening for the screen, and the notch with the power light."""
    half, tall, w, n = M["half"], M["tall"], M["window"], M["notch"]
    body = slab("frame", rounded(0.0, tall / 2, 2 * half, tall, M["r"], 4), 0.0, M["front"] + 9.0, mat)
    bevel(body, 2.4, segments=3, angle=60)
    boolean(body, box("behind", -200.0, 200.0, M["front"], M["front"] + 40.0, -10.0, 300.0, mat))     # no round edge at the seam
    boolean(body, box("window", *w["x"], -5.0, 60.0, *w["z"], mat))
    boolean(body, box("notch", *n["x"], -5.0, n["deep"], n["z"], 300.0, mat))
    tint(grid(body, 32.0, "xz"), mat, "case")
    tint(body, mat, "front", lambda c, m: m.y < -0.6)
    printed(body, mat, "strip", M["strip"] - 4.0, tall, half - M["strip"] + 4.0, tall, lambda co: (co.x, co.z),
            lambda c, m: m.y < -0.9 and c.x > M["strip"] - 4.0 and c.y < 0.1)
    (x0, x1), (z0, z1) = w["x"], w["z"]
    tint(body, mat, "gap", lambda c, m: x0 - 0.1 < c.x < x1 + 0.1 and z0 - 0.1 < c.z < z1 + 0.1 and c.y > 0.1)
    return body


def surround(mat):
    """The screen's surround: its slanting rim standing out of the opening, its walls sloping in to the tube."""
    w, s, o, t = M["window"], M["surround"], M["opening"], M["tube"]
    middle, size = lambda e: (e[0] + e[1]) / 2, lambda e: e[1] - e[0]  # noqa: E731

    def ring(y, d):
        return [(x, y, z) for x, z in rounded(middle(w["x"]), middle(w["z"]), size(w["x"]) - 2 * d, size(w["z"]) - 2 * d, 3.0, 2)]
    body = solid("surround", [ring(26.0, s["gap"]), ring(2.0, s["gap"]), ring(-s["out"], s["gap"] + s["slant"])], mat)
    outer = barrel(middle(o["x"]), middle(o["z"]), size(o["x"]), size(o["z"]), 4.0, 0.0)
    inner = barrel(t["x"], t["z"], *t["size"], t["r"], t["swell"])
    boolean(body, loft("walls", [(-12.0, outer), (-s["out"], outer), (t["deep"], inner), (60.0, inner)], mat))
    tint(grid(body, 32.0, "xz"), mat, "wall")
    tint(body, mat, "surround", lambda c, m: m.y < -0.5 and m.z < 0.3)
    (x0, x1), (z0, z1) = o["x"], o["z"]
    tint(body, mat, "wall", lambda c, m: c.y > 2.05 - s["out"] and x0 - 0.1 < c.x < x1 + 0.1 and z0 - 0.1 < c.z < z1 + 0.1)
    return body


def tube(mat, video):
    """The glass, and the tube's dark face behind its edges."""
    t, g = M["tube"], M["glass"]
    glass = curved("glass", *g["size"], g["bulge"], lambda u, v: (u, 1 - v), video, 20, 14)
    glass.data.transform(Matrix.Translation((t["x"], t["deep"] + 1.6, t["z"])))
    behind = curved("tube", g["size"][0] + 8.0, g["size"][1] + 8.0, 0.0, lambda u, v: ATLAS.swatch("black")(None), mat, 12, 8)
    behind.data.transform(Matrix.Translation((t["x"], t["deep"] + 2.4, t["z"])))
    return behind, glass


def rear(mat):
    """The case behind the front, slanting down to its back, and the box standing out of it."""
    (top, high), (knee, mid), (back, low) = M["case"]
    start, half, high = M["front"] - 2.0, M["half"] - 0.8, high - 0.1         # a little under the front, so that no crack shows
    body = prism_x("rear", [(start - 9.0, M["low"]), (back, low), (knee, mid), (top, high), (start - 9.0, high)], -half, half, mat)
    bevel(body, 4.0, segments=2, angle=70)                                # the edges across its back stay square: round ones break into dots
    boolean(body, box("before", -200.0, 200.0, 0.0, start, -10.0, 300.0, mat))                        # and so does the one at the joint
    bm = bmesh.new()                                                      # a cut just behind the joint keeps its shade there
    bm.from_mesh(body.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=0.01, plane_co=(0.0, M["front"] + 2.0, 0.0),
                           plane_no=(0.0, 1.0, 0.0))
    bm.to_mesh(body.data)
    bm.free()
    tint(grid(body, 34.0), mat, "case")
    printed(body, mat, "rear", -M["half"], M["tall"], 2 * M["half"], M["tall"], lambda co: (-co.x, co.z), lambda c, m: m.y > 0.3 and c.y > 60.0)
    h = M["housing"]
    (x0, x1), (z0, z1) = h["x"], h["z"]
    at = lambda a0, a1, b0, b1: rounded((a0 + a1) / 2, (b0 + b1) / 2, a1 - a0, b1 - b0, 2.0, 2)  # noqa: E731
    lump = loft("housing", [(158.0, at(x0 - 4.0, x1 + 4.0, z0 - 4.0, z1 + 26.0)), (h["y"], at(x0, x1, z0, z1))], mat)
    bevel(lump, 1.0, segments=1, angle=50)
    tint(grid(lump, 36.0), mat, "housing")
    printed(lump, mat, "housing", -x1, z1, x1 - x0, z1 - z0, lambda co: (-co.x, co.z), lambda c, m: m.y > 0.9)
    return [body, lump]


def monitor(mat, video):
    """The monitor's solids, and its glass."""
    behind, glass = tube(mat, video)
    k, n, (x0, x1, z0, z1) = M["knob"], M["notch"], M["light"]
    knob = box("knob", M["half"] - 2.0, M["half"] + k["out"], *k["y"], *k["z"], mat)
    bevel(knob, 0.8, segments=2)
    light = box("light", x0, x1, n["deep"] - 1.6, n["deep"] + 1.0, z0, z1, mat)
    parts = [frame(mat), surround(mat), behind] + rear(mat) + [tint(knob, mat, "wall"), tint(light, mat, "green")]
    return [smoothed(part, 32.0) for part in parts], glass


# ---- The floppy ------------------------------------------------------------------------------------------------------

def floppy(mat):
    """The floppy, its middle at its origin, lying flat, the edge that goes in first towards +y, its label up."""
    s, t = L.DISK["size"], L.DISK["thick"]
    jacket = box("floppy", -s / 2, s / 2, -s / 2, s / 2, -t / 2, t / 2, mat)
    bevel(jacket, 0.4, segments=1)
    tint(jacket, mat, "jacket")
    printed(jacket, mat, "disk_top", -s / 2, s / 2, s, s, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    printed(jacket, mat, "disk_bottom", -s / 2, s / 2, s, s, lambda co: (-co.x, co.y), lambda c, n: n.z < -0.9)
    return smoothed(jacket)
