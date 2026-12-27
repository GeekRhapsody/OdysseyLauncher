"""The console theme's SuperGrafx system model (godot/themes/console/models/systems/supergrafx.glb): NEC's PC Engine SuperGrafx, a
HuCard and its pad, plugged in in front of it.

Built in Blender from the real one's measurements (supergrafx_layout.py: four photographs solved together): the spine, its deck
sloping up to the back and running down behind in a hollow curve, one side view drawn across its width, the HuCard's channel, the finger's scoop
and the bolts' wells cut in it, the ribs and the logo's plate standing on it; the wings either side, their floor raised on a bevel, the
pipes and their caps on it; a block at the back of each, hollowed down behind; the step the tail stands on, with the expansion
connector; the rods along the sides, the S EXP door and the pad's socket in front. The pad is pc_engine_pad.py's, in the
SuperGrafx's colours, its cable run to the socket (its plug plugs.duo's, NEC's square block), the HuCard pc_engine.py's.

It's dark grey, so the way each face turns to the light is baked in (supergrafx_layout.plastic) over relief.shade's hollows. It has no light
of any kind: the real one has none.

A node tree (card.finish()): the root holding the set; the set holding the HuCard (home in the slot, shrunk to nothing), POWER, the
lock's tab and the pad's D-pad, II, I and RUN.

The `focused` clip (8 s, looping) plays a game: the HuCard (a made-up game) appears over the channel, turns once to show its face,
settles on the channel's floor and slides down it into the slot; POWER slides on, pushing the green tab out over the card's corner,
which locks it in, as on the real one; RUN, then the D-pad rocks and II and I are pressed in bursts; then POWER slides off, the tab draws back, and
the card slides out, rises and goes.

Two materials (case, parts) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/supergrafx_print.py artifacts/made-up-games artifacts/supergrafx
    blender -b --factory-startup --python tools/console-models/supergrafx.py -- artifacts/supergrafx godot/themes/console/models/systems/supergrafx.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_engine  # noqa: E402
import pc_engine_pad as pad  # noqa: E402
import pc_engine_pad_layout  # noqa: E402
import plugs  # noqa: E402
import supergrafx_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import lathe, shade  # noqa: E402

ROUGHNESS = dict(case=0.55, parts=0.55)
ATLASES = dict(case=Atlas(L.ATLAS, L.REGIONS, L.SWATCHES), parts=Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES))
PLASTIC = {"case", "under", "dimple", "shell", "hem", "slot"}   # the tones light and shade are baked into in full
THIN = ("rib", "strip", "plate", "rod", "pipe", "rivet")
ON = 0.06                                                  # how far what lies on a face stands out of it
LEAN = Matrix.Rotation(math.atan(L.SLOPE), 4, "X")         # what stands square to the deck


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLASES[mat.name], tone)


def diced(obj, xs=(), ys=(), zs=()):
    """Cuts a mesh's faces along planes, for corners enough to hold the shade."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for axis, places in enumerate((xs, ys, zs)):
        way = Vector([float(k == axis) for k in range(3)])
        for at in places:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=way * at, plane_no=way, dist=1e-4)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def every(a, b, step):
    n = max(1, round((b - a) / step))
    return [a + (b - a) * k / n for k in range(n + 1)]


def printed(name, mat, corner, along, up):
    """A region's piece, the size its view gives: its bottom left corner, and the ways it runs."""
    x0, x1, y0, y1 = L.VIEWS[name]
    w, h = x1 - x0, y1 - y0
    c, a, u = Vector(corner), Vector(along), Vector(up)
    obj = quads(name, [([c, c + a * w, c + a * w + u * h, c + u * h], a.cross(u))], mat)
    uv = ATLASES[mat.name].uv(name, w, h)
    paint(obj, mat, lambda co: uv((co - c).dot(a), h - (co - c).dot(u)), lambda c_, n, kind: True)
    return obj


def cut(obj, cutter, tone, mat, cutters):
    """Cuts a hole; what it leaves takes a tone. cutters: the material that tells its faces from the others."""
    cutter.data.materials.clear()
    cutter.data.materials.append(cutters)
    boolean(obj, cutter)
    paint(obj, mat, ATLASES[mat.name].swatch(tone), lambda c, n, name: name == cutters.name)


def plan(half, y0, y1, r, steps=4):
    """A rounded rectangle from above, anticlockwise from its front right corner."""
    turn = lambda cx, cy, a0: [(cx + r * math.cos(math.radians(a0 + 90 * k / steps)), cy + r * math.sin(math.radians(a0 + 90 * k / steps)))  # noqa: E731
                               for k in range(steps + 1)]
    return turn(half - r, y0 + r, 270) + turn(half - r, y1 - r, 0) + turn(r - half, y1 - r, 90) + turn(r - half, y0 + r, 180)


def shell(name, half, y0, y1, r, rows, m, tone="case"):
    """A body through rows (z, how far in at the sides, how far in in front): its walls and its flat top and bottom."""
    rings = []
    for z, side, front in rows:
        behind = side if z < 37.7 else side * 2.4            # the wings' floor stops short of the blocks' hollow backs
        rings.append([(x, y, z) for x, y in plan(half - side, y0 + front, y1 - behind, max(0.8, r - side * 0.4))])
    body = tint(solid(name, rings, m["case"]), m["case"], tone)
    for z in L.SEAM:                                         # what shows of its top or bottom in the gap between the halves
        paint(body, m["case"], ATLASES["case"].swatch("groove"), lambda c, n, name, at=z: abs(n.z) > 0.9 and abs(c.z - at) < 0.01)
    return body


# ---- The wings ---------------------------------------------------------------------------------------------------------------

def wings(m):
    """Both wings, one body across the console: the foot, the halves, the gap between them, the floor's bevel."""
    w = L.WING
    both = lambda rows: [(z, d, d) for z, d in rows]  # noqa: E731
    foot = shell("foot", w["half"], *w["y"], w["r"], both(L.UNDER), m, "under")
    low = shell("low", w["half"], *w["y"], w["r"], both(L.WING_LOW), m)
    gap = shell("gap", w["half"], *w["y"], w["r"], both([(L.SEAM[0] - 0.3, 0.8), (L.SEAM[1] + 0.3, 0.8)]), m, "groove")
    top = shell("top", w["half"], *w["y"], w["r"], L.WING_TOP, m)
    p = L.PANEL
    for part in (low, gap, top):
        cut(part, box("panel", *p["x"], w["y"][0] - 3.0, w["y"][0] + 8.0, *p["z"], m["cut"]), "case", m["case"], m["cut"])
    cut(top, box("middle", -50.0, 50.0, 30.0, 200.0, 24.0, 60.0, m["cut"]), "case", m["case"], m["cut"])      # clear of the HuCard's channel
    for side in (-1, 1):
        for y0, y1 in L.VENTS["y"]:
            x0, x1 = sorted(side * x for x in L.VENTS["x"])
            cut(top, box("vent", x0, x1, y0, y1, L.INSIDE - L.VENTS["deep"], L.INSIDE + 3.0, m["cut"]), "slot", m["case"], m["cut"])
    xs = [s * x for s in (-1, 1) for x in (66.0, 82.0, 99.0, 115.0, 134.0)]
    ys = sorted([y + s * d for y in L.PIPES["y"] for s in (-1, 1) for d in (L.PIPES["half"] + 0.6, L.PIPES["half"] + 5.0)] + [130.0, 21.0, 32.0])
    diced(top, xs, ys, (28.0,))
    diced(low, xs, ys[::4])
    return [foot, smoothed(low, 50.0), gap, smoothed(top, 32.0)] + front(m)


def front(m):
    """What is in the right wing's front: the S EXP door, the ledge's words, the pad's socket."""
    d, y, p = L.DOOR, L.WING["y"][0], L.PANEL
    g = d["gap"]
    face = tint(box("panel", *p["x"], y + p["deep"], y + 9.0, *p["z"], m["case"]), m["case"], "case")     # all one piece, no gap across it
    cut(face, box("door", *d["x"], y - 3.0, y + 3.6, *d["z"], m["cut"]), "groove", m["case"], m["cut"])
    leaf = box("leaf", d["x"][0] + g, d["x"][1] - g, y + p["deep"] + 0.1, y + 3.4, d["z"][0] + g, d["z"][1] - g, m["case"])
    bevel(leaf, 0.4, segments=1)
    tint(leaf, m["case"], "case")
    x0, _, z0, z1 = L.VIEWS["door"]
    uv = ATLASES["case"].uv("door", d["x"][1] - x0, z1 - z0)
    paint(leaf, m["case"], lambda co: uv(co.x - x0, z1 - co.z), lambda c, n, name: n.y < -0.99)
    s = L.SOCKET
    a, b, c = s["r"]
    port = solid("port", [[(s["x"] + (b + 0.1) * math.cos(math.radians(k)), at, s["z"] + (b + 0.1) * math.sin(math.radians(k))) for k in range(0, 360, 15)] for at in (y - 3.0, y + 4.0)], m["cut"])
    cut(face, port, "dark", m["case"], m["cut"])
    diced(face, (p["x"][0] + 1.2, 90.0, 110.5, p["x"][1] - 1.2), (), (p["z"][0] + 1.2, 22.0, p["z"][1] - 1.2))
    ring = lathe("socket", [(c + 0.2, -0.8), (c, 0.0), (b, 0.1), (b - 0.3, -1.2), (a + 0.4, -1.2), (a, -0.4), (a - 0.5, -0.4), (a - 0.5, -2.0), (0.0, -2.0)], m["case"], 28)
    tint(ring, m["case"], "case")
    paint(ring, m["case"], ATLASES["case"].swatch("dark"), lambda q, n, name: math.hypot(q.x, q.y) < b)
    paint(ring, m["case"], ATLASES["case"].swatch("metal"), lambda q, n, name: a - 0.6 < math.hypot(q.x, q.y) < a + 0.3 and q.z > -1.1)
    ring.data.transform(Matrix.Translation((s["x"], y + p["deep"] - 0.1, s["z"])) @ Matrix.Rotation(math.radians(90), 4, "X"))
    x0, _, y0, _ = L.VIEWS["ledge"]
    ledge = printed("ledge", m["case"], (x0, y0, 37.72), (1, 0, 0), Vector((0.0, 1.0, 0.09)).normalized())
    return [face, smoothed(leaf, 40.0), smoothed(ring, 40.0), ledge]


def pipes(m):
    """The six pipes lying on the wings' floor, and the round cap at the end of each."""
    p, c, z0 = L.PIPES, L.CAPS, L.INSIDE - 0.4
    h, top = p["half"], p["top"]
    parts = []
    for side in (-1, 1):
        for y in p["y"]:
            section = [(y - h, z0), (y - h, top - 0.5), (y - h + 0.5, top - 0.1), (y - 2.0, top), (y + 2.0, top - 0.05), (y + h - 2.2, top - 0.4), (y + h, top - 1.6), (y + h, z0)]
            x0, x1 = sorted(side * x for x in p["x"])
            pipe = prism_x("pipe", section, x0, x1, m["case"])
            diced(pipe, [side * x for x in (66.0, 74.0, 90.0, 106.0, 114.0)])
            parts.append(tint(smoothed(pipe, 38.0), m["case"], "case"))
            r, d, t = c["r"], c["disc"], c["top"]
            cap = lathe("cap", [(r, 37.4), (r, t - 1.5), (r - 0.35, t - 0.8), (r - 1.1, t - 0.35), (d + 0.55, t), (d + 0.45, t - 0.9), (d, t - 0.9),
                                (d - 0.1, t), (d * 0.55, t + 0.3), (0.0, t + 0.4)], m["case"], 26)
            tint(cap, m["case"], "case")
            paint(cap, m["case"], ATLASES["case"].swatch("groove"), lambda q, n, name: d - 0.2 < math.hypot(q.x, q.y) < d + 0.5 and q.z > t - 1.2)
            dots = [quads("dimple", [([(1.4 * math.cos(math.radians(a)), s * c["dimple"] + 1.4 * math.sin(math.radians(a)), t + 0.05) for a in range(0, 360, 36)], (0, 0, 1))], m["case"])
                    for s in (-1, 1)]
            for part, tone in [(cap, None)] + [(dot, "dimple") for dot in dots]:
                part.data.transform(Matrix.Translation((side * c["x"], y, 0.0)))
                parts.append(tint(part, m["case"], tone) if tone else smoothed(part, 50.0))
    return parts


def rods(m):
    """The three rods along each side, their ends rounded; the right side's upper two broken at the aerial's round socket."""
    q = L.RODS
    parts, a = [], L.AERIAL
    for side in (-1, 1):
        for k, z in enumerate(q["z"]):
            runs = [q["y"]]
            if side > 0 and k < 2:
                near = 9.6 if k else 6.6
                runs = [(q["y"][0], a["y"] - near), (a["y"] + near, q["y"][1])]
            for y0, y1 in runs:
                h, (x0, x1) = q["half"], q["x"]
                section = lambda s, e: [(x0, z - h * s), (x1 - 1.6 - e, z - h * s), (x1 - 0.5 - e, z - h * 0.6 * s), (x1 - e, z), (x1 - 0.5 - e, z + h * 0.6 * s), (x1 - 1.6 - e, z + h * s),  # noqa: E731
                                        (x0, z + h * s)]
                rings = [(y0, 0.55, 1.4), (y0 + 0.5, 0.85, 0.5), (y0 + 1.4, 1.0, 0.0)] + [(y, 1.0, 0.0) for y in every(y0 + 1.4, y1 - 1.4, 30.0)[1:-1]] + [
                    (y1 - 1.4, 1.0, 0.0), (y1 - 0.5, 0.85, 0.5), (y1, 0.55, 1.4)]
                rod = solid("rod", [[(side * x, y, w) for x, w in section(s, e)] for y, s, e in rings], m["case"])
                parts.append(tint(smoothed(rod, 45.0), m["case"], "case"))
    r0, r1 = a["r"]
    face = L.WING["half"]
    ring = lathe("aerial", [(r1, -1.0), (r1, a["out"] - face - 0.5), (r1 - 0.5, a["out"] - face), (r0 + 0.3, a["out"] - face), (r0, a["out"] - face - 0.4), (r0, 0.2), (0.0, 0.2)], m["case"], 32)
    tint(ring, m["case"], "case")
    paint(ring, m["case"], ATLASES["case"].swatch("dark"), lambda c, n, name: math.hypot(c.x, c.y) < r0 + 0.1)
    ring.data.transform(Matrix.Translation((face, a["y"], a["z"])) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    return parts + [smoothed(ring, 40.0)]


# ---- The blocks ----------------------------------------------------------------------------------------------------------------

def on_block(x, y, h=0.0):
    return (x, y, L.block_z(y) + h)


def blocks(m):
    """The block at the back of each wing with its plate and rivets, and the link that ties it to the spine."""
    parts = []
    b = L.BLOCK
    for side in (-1, 1):
        body = prism_x("block", b["profile"], *sorted((side * b["x"][0], side * b["x"][1])), m["case"])
        for v in body.data.vertices:                         # its outer side leans in over the wing
            if abs(v.co.x) > 100.0:
                v.co.x -= side * (b["lean"] * max(0.0, v.co.z - 38.0) / 30.0 - ON)
        bevel(body, 1.3, segments=2, angle=50)
        link = prism_x("link", L.LINK["profile"], *sorted((side * L.LINK["x"][0], side * L.LINK["x"][1])), m["case"])
        plate = notched(side, m)
        if side < 0:
            x0, x1, y0, y1 = L.POWER["window"]
            for part in (body, plate):
                hole = solid("window", [[on_block(x, y, h) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))] for h in (-L.POWER["deep"], 6.0)], m["cut"])
                cut(part, hole, "green_deep", m["case"], m["cut"])
            paint(body, m["case"], ATLASES["case"].swatch("well"), lambda c, n, name: x0 - 0.1 < c.x < x1 + 0.1 and y0 - 0.1 < c.y < y1 + 0.1 and n.z < 0.5 and c.z > 55.0)
            paint(plate, m["case"], ATLASES["case"].swatch("well"), lambda c, n, name: x0 - 0.1 < c.x < x1 + 0.1 and y0 - 0.1 < c.y < y1 + 0.1 and n.z < 0.5)
        diced(body, [side * x for x in (82.0, 95.0, 108.0, 121.0, 134.0)], (), (50.0, 56.0))
        parts += [tint_rest(smoothed(body, 32.0), m), tint(smoothed(link, 32.0), m["case"], "case"), plate]
        for x in L.RIVETS["x"]:
            for y in L.RIVETS["y"]:
                r = L.RIVETS["r"]
                rivet = lathe("rivet", [(r, -0.4), (r, 0.5), (r * 0.7, 1.1), (0.0, 1.35)], m["case"], 10)
                rivet.data.transform(Matrix.Translation(on_block(side * x, y)))
                parts.append(tint(smoothed(rivet, 60.0), m["case"], "case"))
    return parts


def tint_rest(obj, m):
    """The case's tone for whatever has none yet."""
    layer = obj.data.uv_layers.active.data if obj.data.uv_layers else None
    if layer is None:
        return tint(obj, m["case"], "case")
    paint_at = ATLASES["case"].swatch("case")
    for p in obj.data.polygons:
        if tone_at(obj.data, p) is None:
            for i in p.loop_indices:
                layer[i].uv = paint_at(None)
    return obj


def notched(side, m):
    """A block's plate: raised a little, cut away round its corners for the rivets."""
    (x0, x1), (y0, y1), (cx, cy) = L.PLATE["x"], L.PLATE["y"], L.PLATE["corner"]
    r = 3.4                                                 # the notch's own round corner

    def corner(x, y, sx, sy):
        """Round the notch at a corner, from its side towards the plate's end to the other."""
        ox, oy = x + sx * (cx - r), y + sy * (cy - r)
        arc = [(ox + sx * r * math.sin(math.radians(a)), oy + sy * r * math.cos(math.radians(a))) for a in (0, 30, 60, 90)]
        return [(x, y + sy * cy)] + arc + [(x + sx * cx, y)]
    line = corner(x0, y0, 1, 1) + corner(x1, y0, -1, 1)[::-1] + corner(x1, y1, -1, -1) + corner(x0, y1, 1, -1)[::-1]
    line = [(side * x, y) for x, y in line]
    middle = (sum(x for x, _ in line) / len(line), sum(y for _, y in line) / len(line))
    rings = [[on_block(x + (middle[0] - x) * d / 40, y + (middle[1] - y) * d / 16, h) for x, y in line] for h, d in ((-0.6, 0.0), (L.PLATE["up"] - 0.2, 0.0), (L.PLATE["up"], 0.2))]
    plate = tint(solid("plate", rings, m["case"]), m["case"], "case")
    name = "left" if side < 0 else "right"
    a0, a1, b0, b1 = L.VIEWS[name]
    uv = ATLASES["case"].uv(name, a1 - a0, b1 - b0)
    paint(plate, m["case"], lambda co: uv(co.x - a0, b1 - co.y), lambda c, n, kind: n.z > 0.9 and c.z > 55.0)
    return plate


# ---- The spine -------------------------------------------------------------------------------------------------------------------

def square(name, outline, h0, h1, at, mat):
    """A solid standing square to the deck at a point on it, from h0 to h1 off it."""
    obj = solid(name, [[(x, y, h) for x, y in outline] for h in (h0, h1)], mat)
    obj.data.transform(Matrix.Translation(at) @ LEAN)
    return obj


def ring(r, count, turn=0.0):
    return [(r * math.cos(2 * math.pi * k / count + turn), r * math.sin(2 * math.pi * k / count + turn)) for k in range(count)]


def bolt_places():
    return [(s * L.BOLTS["x"], y, L.deck_z(y)) for s in (-1, 1) for y in L.BOLTS["y"]]


def channel_cutter(m):
    """What the HuCard's channel takes out of the deck: its floor sloping up to the back, its sides leaning out, its front down to the slot."""
    c, (a, b) = L.CHANNEL, L.CHANNEL["half"]
    y0, y1 = c["slot"], 215.0
    up = 30.0                                               # how far over the floor it runs, on the same leans
    lean = (b - a) / 17.0
    lip = (c["lip"] - c["slot"]) / (L.deck_z(c["lip"]) - L.floor_z(y0))
    low = [(-a, y0, L.floor_z(y0)), (a, y0, L.floor_z(y0)), (a, y1, L.floor_z(y1)), (-a, y1, L.floor_z(y1))]
    w = a + lean * up
    high = [(-w, y0 + lip * up, L.floor_z(y0) + up), (w, y0 + lip * up, L.floor_z(y0) + up), (w, y1, L.floor_z(y1) + up), (-w, y1, L.floor_z(y1) + up)]
    return solid("channel", [low, high], m["cut"])


def scoop_cutter(m):
    """The finger's hollow in the channel's floor, open behind: down from its front to a bend, then up more gently than the floor."""
    s = L.SCOOP
    (y0, y1, y2), k = s["y"], 0.5                           # k: how far up between the floor and the hollow its walls bend
    deep = lambda y: s["deep"] * (min(1.0, (y - y0) / (y1 - y0)) if y < y1 else 1.0) + 0.02  # noqa: E731
    rows = []
    for y in [y0, y0 + 6.0, y0 + 12.0, y1, y1 + 8.0, y1 + 20.0, y2]:
        z, d = L.floor_z(y), deep(y)
        narrow = s["half"] + (s["rim"] - s["half"]) * (1 - min(1.0, d / s["deep"]))
        half = [(narrow - 1.6, z - d), (narrow, z - d + min(1.4, d * 0.4)), (narrow + (s["rim"] - narrow) * k, z - d * (1 - k)), (s["rim"], z), (s["rim"] + 0.6, z + 6.0)]
        rows.append([(-x, y, h) for x, h in reversed(half)] + [(x, y, h) for x, h in half])
    return solid("scoop", rows, m["cut"])


def spine(m):
    """The spine and its tail: one side view drawn across, the channel, its scoop and slot and the bolts' wells cut in it."""
    s = L.SPINE
    body = prism_x("spine", s["profile"], -s["half"], s["half"], m["case"])
    for v in body.data.vertices:
        v.co.x -= math.copysign(s["lean"] * min(1.0, max(0.0, (v.co.z - L.SEAM[1]) / 22.0)), v.co.x)
    bevel(body, s["r"], segments=3, angle=50)
    tint(body, m["case"], "case")
    cut(body, channel_cutter(m), "case", m["case"], m["cut"])
    cut(body, scoop_cutter(m), "case", m["case"], m["cut"])
    b, c = L.BOLTS, L.CHANNEL
    wells = [square("well", ring(b["well"], 28), -b["deep"], 8.0, at, m["cut"]) for at in bolt_places()]
    for well in wells:
        cut(body, well, "well", m["case"], m["cut"])
    a, floor = c["half"][0] + 0.2, L.floor_z
    slot = solid("slot", [[(-a, y, floor(y)), (a, y, floor(y)), (a, y, floor(y) + c["gap"]), (-a, y, floor(y) + c["gap"])] for y in (c["end"], c["slot"] + 0.6)], m["cut"])
    cut(body, slot, "inside", m["case"], m["cut"])
    channel_floor(body, m)
    r = b["well"] + 1.6                                      # corners close round the wells and the ribs' ends keep their shade there
    diced(body, [k * x for k in (-1, 1) for x in (10.0, 23.0, b["x"] - r, b["x"] + r)],
          [9.5, 15.0, 70.0, 92.0, 108.0, 154.5, 162.0] + [y + k * r for y in b["y"] for k in (-1, 1)], (32.0,))
    diced(body, (), (218.0, 234.0))
    low = shell("spine_low", s["half"], 0.0, 120.0, 2.4, [(s["low"], 0.9, 0.9), (s["low"] + 0.9, 0.0, 0.0), (L.SEAM[0], 0.0, 0.0)], m)
    gap = shell("spine_gap", s["half"], 0.0, 120.0, 2.4, [(L.SEAM[0] - 0.3, 0.8, 0.8), (L.SEAM[1] + 0.3, 0.8, 0.8)], m, "groove")
    diced(low, (-40.0, -20.0, 0.0, 20.0, 40.0))
    return [smoothed(body, 32.0), smoothed(low, 40.0), gap]


def channel_floor(body, m):
    """The floor's print, from above."""
    x0, x1, y0, y1 = L.VIEWS["floor"]
    uv = ATLASES["case"].uv("floor", x1 - x0, y1 - y0)
    on = lambda c: abs(c.x) < L.CHANNEL["half"][0] + 0.1 and y0 - 0.1 < c.y < y1 and abs(c.z - L.floor_z(c.y)) < 0.15  # noqa: E731
    paint(body, m["case"], lambda co: uv(co.x - x0, y1 - min(y1, co.y)), lambda c, n, name: n.z > 0.9 and on(c))


def standing(m):
    """What stands on the deck: the ribs, the logo's plate, the bolts."""
    r, t, b = L.RIBS, L.STRIP, L.BOLTS
    parts = []

    def raised(name, x0, x1, y0, y1, up, wells=()):
        rise = lambda y, h: L.deck_z(y) + h  # noqa: E731
        c = 0.55                                            # their edges soft, their sides off the upright
        rows = [(-0.6, -0.8), (up - c, 0.0), (up, c)]
        bar = solid(name, [[(x0 + d, y0 + d, rise(y0 + d, h)), (x1 - d, y0 + d, rise(y0 + d, h)), (x1 - d, y1 - d, rise(y1 - d, h)), (x0 + d, y1 - d, rise(y1 - d, h))]
                           for h, d in rows], m["case"])
        tint(bar, m["case"], "case")
        for at in wells:
            cut(bar, square("well", ring(b["well"], 28), -6.0, 9.0, at, m["cut"]), "case", m["case"], m["cut"])
        return diced(bar, (), every(y0, y1, 24.0)[1:-1])
    for side in (-1, 1):
        for x in r["x"]:
            near = [at for at in bolt_places() if abs(at[0] - side * x) < b["well"] + r["width"] / 2]
            back = r["short"] if x == r["x"][0] else r["y"][1]
            parts.append(smoothed(raised("rib", side * x - r["width"] / 2, side * x + r["width"] / 2, r["y"][0], back, r["up"], near), 50.0))
    plate = raised("strip", -t["half"], t["half"], *t["y"], t["up"])
    x0, x1, y0, y1 = L.VIEWS["strip"]
    uv = ATLASES["case"].uv("strip", x1 - x0, y1 - y0)
    paint(plate, m["case"], lambda co: uv(co.x - x0, y1 - co.y), lambda c, n, name: n.z > 0.95 and c.z > L.deck_z(c.y) + 0.5)
    parts.append(plate)
    for at in bolt_places():
        head = square("bolt", ring(b["r"], 24), -b["deep"], b["out"], at, m["case"])
        bevel(head, 0.9, segments=2, angle=50)
        tint(head, m["case"], "case")
        cut(head, square("hex", ring(b["hex"], 6), b["out"] - 2.6, b["out"] + 3.0, at, m["cut"]), "well", m["case"], m["cut"])
        parts.append(smoothed(head, 35.0))
    return parts


def step(m):
    """What the tail stands on: the expansion connector in its back under its fins, the mains socket in its left side."""
    s, e, j = L.STEP, L.EXPANSION, L.JACK
    both = lambda rows: [(z, d, d) for z, d in rows]  # noqa: E731
    low = shell("step_low", s["half"], *s["y"], 4.0, both(s["rows"]), m)
    gap = shell("step_gap", s["half"], *s["y"], 4.0, both([(L.SEAM[0] - 0.3, 0.8), (L.SEAM[1] + 0.3, 0.8)]), m, "groove")
    top = shell("step_top", s["half"], *s["y"], 4.0, both(s["top"]), m)
    y = s["y"][1]
    for part in (low, gap, top):
        cut(part, box("connector", -e["x"], e["x"], y - e["deep"], y + 4.0, *e["z"], m["cut"]), "dark", m["case"], m["cut"])
        cut(part, box("jack", -s["half"] - 4.0, -s["half"] + j["deep"], *j["y"], *j["z"], m["cut"]), "dark", m["case"], m["cut"])
    diced(top, (-60.0, -30.0, 0.0, 30.0, 60.0), (190.0, 215.0, 245.4))
    diced(low, (-60.0, -30.0, 0.0, 30.0, 60.0), (190.0, 215.0))
    parts = [smoothed(low, 45.0), gap, smoothed(top, 45.0)]
    parts.append(printed("back", m["case"], (e["x"], y - e["deep"] + ON, e["z"][0]), (-1, 0, 0), (0, 0, 1)))
    parts.append(printed("jack", m["case"], (-s["half"] + j["deep"] - ON, j["y"][1], j["z"][0]), (0, -1, 0), (0, 0, 1)))
    f = L.FINS
    for x in every(*f["x"], (f["x"][1] - f["x"][0]) / (f["count"] - 1)):
        fin = prism_x("fin", [(244.8, 37.8), (246.4, 38.5), (248.5, 38.0), (249.3, 36.8), (249.4, 28.8), (247.0, 28.8)], x - f["width"] / 2, x + f["width"] / 2, m["case"])
        parts.append(tint(fin, m["case"], "case"))
    x0, x1, y0, y1 = L.VIEWS["adapter"]
    (ya, za), (yb, zb) = L.SPINE["profile"][9:11]            # the tail's stretch the words are on
    corners = [Vector((x, y, za + (y - ya) * (zb - za) / (yb - ya) + 0.1)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    words = quads("adapter", [(corners, (0, 0, 1))], m["case"])
    uv = ATLASES["case"].uv("adapter", x1 - x0, y1 - y0)
    paint(words, m["case"], lambda co: uv(co.x - x0, y1 - co.y), lambda c, n, name: True)
    return parts + [words]


# ---- What moves --------------------------------------------------------------------------------------------------------------------

def power(m):
    """POWER's knob, at OFF: steep on one side, stepped down on the other. Its origin is in the window, where the slider runs."""
    x, y0, y1 = L.POWER["knob"]
    size, y = L.POWER["size"], (y0 + y1) / 2
    profile = [(0.0, 0.1), (0.3, 4.6), (1.4, 5.2), (2.4, 5.2), (2.7, 4.2), (3.8, 4.2), (4.1, 3.2), (5.2, 3.2), (5.5, 2.2), (6.6, 2.2), (6.9, 1.2), (size, 1.2), (size, 0.1)]
    knob = solid("power", [[(a, b, h) for a, h in profile] for b in (y0 - y, y1 - y)], m["case"])
    knob.data.transform(Matrix.Rotation(math.atan((67.4 - 62.4) / 33.6), 4, "X"))
    return tint(knob, m["case"], "green"), Vector((x, y, L.block_z(y) - L.POWER["deep"]))


def tab(m):
    """The lock's tab, drawn back into the channel's wall."""
    (x0, x1), (y0, y1), (z0, z1) = L.TAB["x"], L.TAB["y"], L.TAB["z"]
    y = (y0 + y1) / 2
    part = box("tab", -(x1 - x0), 0.0, (y0 - y1) / 2, (y1 - y0) / 2, z0, z1, m["case"])
    bevel(part, 0.4, segments=1)
    part.data.transform(Matrix.Rotation(math.radians(L.TILT), 4, "X"))
    return tint(part, m["case"], "green"), Vector((x0 - 0.1, y, L.floor_z(y)))


def hucard(m):
    """pc_engine.py's HuCard turned half round, its contacts' end forwards, and tipped to the channel's floor."""
    card = pc_engine.hucard(m["parts"], ATLASES["parts"])
    card.data.transform(Matrix.Rotation(math.radians(L.TILT), 4, "X") @ Matrix.Rotation(math.pi, 4, "Z"))
    return card


def controller(m):
    """The pad where it lies, its cable and its plug: what stands still, and what moves with where it goes."""
    frame, mat = pad.stand(L.PAD_AT, L.PAD_TURN), m["parts"]
    x0, x1, y0, y1 = pc_engine_pad_layout.VIEW
    still, moving = pad.shell(mat, ATLASES["parts"].uv("pad", x1 - x0, y1 - y0), tint), {}
    for part in still:
        part.data.transform(frame)
    for name, (part, at) in pad.parts(mat, tint, join).items():
        part.data.transform(frame.to_3x3().to_4x4())
        moving[name] = (part, frame @ at)
    dark = lambda obj: tint(obj, mat, "plug")  # noqa: E731
    port = Vector((L.SOCKET["x"], L.WING["y"][0] + L.PANEL["deep"], L.SOCKET["z"]))
    plug, end, out = plugs.place(*plugs.duo(dark, dark), mat, port, (0.0, -1.0, 0.0))
    path = [*L.CABLE, end + out * 5.0 + Vector((0.0, 0.0, -0.8)), end]
    return still + [smoothed(part, 40.0) for part in plug] + [pad.cable(frame, path, mat, tint)], moving


# ---- The light in it ---------------------------------------------------------------------------------------------------------------

def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region (or has none yet)."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    atlas = ATLASES.get(mesh.materials[polygon.material_index].name, ATLASES["case"])
    x, y = uv[0] * atlas.size, (1 - uv[1]) * atlas.size
    return next((name for name, at in atlas.swatches.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (supergrafx_layout.plastic) over its shade: all of it into the plastic, less into the rest."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            full = tone is None or tone in PLASTIC
            for i in p.loop_indices:
                v = L.plastic(normals[i])
                v = layer.data[i].color[0] * (v if full else 0.6 + 0.4 * v)
                if obj.name.startswith(THIN):                # their sides are a pixel wide in the grid: too dark, they break up
                    v = 0.55 + 0.45 * v
                layer.data[i].color = (v, v, v, 1.0)


# ---- The focused clip --------------------------------------------------------------------------------------------------------------

PRESSES = dict(run=(72,), ii=(92, 98, 104, 130, 156), i=(112, 118, 124, 144, 150, 164))
ROCKS = [(80, 90, 0.0, 6.0), (108, 118, 0.0, -6.0), (134, 144, 6.0, 0.0), (158, 168, 0.0, 6.0)]


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def up_slope(d, over=0.0, **pose):
    """The card d back up the channel's floor from its seat, and over it."""
    a = math.radians(L.TILT)
    return Pose(y=d * math.cos(a) - over * math.sin(a), z=d * math.sin(a) + over * math.cos(a), **pose)


def card_at(f):
    out, up = L.CARD["out"], L.CARD["up"]
    if f < 6 or f >= 214:                                   # in its seat, so the card's fit doesn't count where it waits
        return Pose(scale=HIDDEN)
    if f < 14:
        return up_slope(out, up, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 14)))
    if f < 30:
        return up_slope(out, up + 5.0 * math.sin(math.pi * phase(f, 14, 30)), spin=360.0 * smooth(phase(f, 14, 30)))
    if f < 40:
        return up_slope(out, 0.15 + (up - 0.15) * (1 - smooth(phase(f, 30, 40))))
    if f < 54:
        return up_slope(out * (1 - smooth(phase(f, 41, 54))), 0.15 * (1 - phase(f, 50, 54)))
    if f < 186:
        return Pose()
    if f < 198:
        return up_slope(out * smooth(phase(f, 186, 198)), 0.15 * phase(f, 186, 190))
    return up_slope(out, 0.15 + (up - 0.15) * ease_out(phase(f, 198, 208)), scale=max(HIDDEN, 1 - ease_in(phase(f, 206, 214))))


def timeline(f):
    on = smooth(phase(f, 58, 64)) * (1 - smooth(phase(f, 176, 182)))
    reach = L.TAB["x"][1] - L.TAB["x"][0]
    poses = {"hucard": card_at(f), "power": Pose(x=L.POWER["travel"] * on), "tab": Pose(x=reach * on)}
    for name, frames in PRESSES.items():
        poses[name] = Pose(z=-1.2 * max(tap(f, f0) for f0 in frames))
    pitch = roll = 0.0
    for f0, f1, a, b in ROCKS:
        t = smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f1, f1 + 4)))
        pitch, roll = pitch + a * t, roll + b * t
    poses["dpad"] = Pose(pitch=pitch, roll=roll)
    return poses


# ---- Main --------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name + ".png"))  # noqa: E731
    m = materials({n: "#FFFFFF" for n in (*ROUGHNESS, "cut")}, dict(ROUGHNESS, cut=0.5), dict(case=load("supergrafx_print"), parts=load("supergrafx_parts")))

    case = wings(m) + pipes(m) + rods(m) + blocks(m) + spine(m) + standing(m) + step(m)
    still, moving = controller(m)
    slider, slider_at = power(m)
    lock, lock_at = tab(m)
    parts = {"hucard": (smoothed(hucard(m), 40.0), Vector(L.SEAT)), "power": (slider, slider_at), "tab": (lock, lock_at), **moving}
    everything = case + still
    for obj, at in parts.values():
        obj.location = at
    resting = [obj for name, (obj, _) in parts.items() if name not in ("hucard", "tab")]
    shade(everything + resting, everything + resting, reach=24.0, strength=0.6, rays=64, ground=0.0)
    shade([parts["hucard"][0], parts["tab"][0]], [], strength=0.0)
    lit(everything + [obj for obj, _ in parts.values()])
    whole = join(everything, "supergrafx")
    for slot in [k for k, mat in enumerate(whole.data.materials) if mat.name == "cut"][::-1]:
        whole.data.materials.pop(index=slot)
    finish("supergrafx", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "SuperGrafx", shaded=True)


if __name__ == "__main__":
    main()
