"""The console theme's Super Nintendo, Super Famicom and Satellaview system models
(godot/themes/console/models/systems/snes.glb, sfc.glb and satellaview.glb).

Built in Blender from a Super Famicom's measurements (snes_layout.py, whose docstring says how they were taken): the PAL
Super Nintendo is the same case with its own printing. The case is its two shells, each lofted ring by ring round its
outline through the sections snes_layout.py gives, so every corner is whole: no booleans, its vertices welded where rings
meet and its faces dropped where they fold flat. The lower shell is the base set in under its step (chamfered away under
the front) bulging out to the seam, the bay of connectors sunk into its back. The upper shell bulges from the seam to a
narrow ledge, from which the rim rises and rounds over to the top, flat at the back and curving down to the front; the
vents are slots through its back's bulge and ledge, and the cartridge slot a hole through its top down to a floor. On
them: the controller ports' plate over an opening in the front, its two sockets with their connectors; POWER's frame round
its slider; EJECT; RESET in its frame; and the slot's dust cover. The printing is snes_print.py's, projected onto the
faces facing up, the ports and the bay. The launcher draws no shadows, so what the hollows hold is baked into the vertex
colours (relief.shade). The controller is snes_pad.py's, its cable to its plug (plugs.py's) in port 1. The Satellaview's
Super Famicom has none: it stands on the receiver (RECEIVER in snes_layout.py), lofted round the same outline, its panel
sunk into its front with its name and its lights; its cartridge carries the memory pack in its top.

A node tree (card.finish()): a root (POSES: the turn to a three-quarter view; then the model spec's fit) holding the set;
the set holding the dust cover (on its hinge under the slot's back edge), POWER's slider, EJECT, the power light lit, the
cartridge (Odyssey, a made-up game) and the controller's cross, SELECT, START, X, Y, A and B. The cartridge waits in the
slot shrunk to nothing and the light is shrunk to nothing, so at rest the card is the console with its slot shut.

The `focused` clip (9 s, looping) plays a game: the cartridge pops up above the slot, turns once to show its label and
drops in, the dust cover swinging down out of its way; POWER slides on and the light comes on, the only one the console
has; START, then the cross rocks while the buttons fire. Later POWER goes off, EJECT goes down, the cartridge jumps up and
goes, and the cover swings shut. On the Satellaview the receiver's ACCESS light flickers while it's on, as it does taking a
broadcast.

Six materials (case, print, dark, cart; the controller's pad and gloss) and two textures, the Satellaview's four and one,
within the system model budget. Run from the repo root:

    python tools/console-models/snes_print.py snes artifacts/snes
    blender -b --factory-startup --python tools/console-models/snes.py -- artifacts/snes snes godot/themes/console/models/systems/snes.glb

and the same with sfc (the Super Famicom: the same console, Japan's printing) and satellaview.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snes_layout as L  # noqa: E402
import plugs  # noqa: E402
import snes_pad  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, box, join, material, new_object  # noqa: E402
from relief import shade  # noqa: E402
from saturn import inset  # noqa: E402

POSES = {"snes": (6.0, 42.0), "sfc": (6.0, 42.0), "satellaview": (-25.0, 30.0)}     # degrees about the vertical (above 0, the
#                      left end comes towards the viewer), then about the horizontal: the top tips up towards the viewer
ROUGHNESS = dict(case=0.5, print=0.5, dark=0.7, cart=0.5)
MATERIALS = tuple(ROUGHNESS)       # every Mesh's material slots, in this order
FLAP_OPEN = 90.0     # degrees the dust cover swings down
EPS = 0.01           # how far either side of a step a station looks to see which side of it it's on
BURIED = 3.0         # how far below the top a part standing on it reaches


# ---- UVs and tables --------------------------------------------------------------------------------------------------

def atlas_uv(region, w, h):
    """A face drawn w x h into region: (a, b) across it (a to the right, b down from its top) to UVs."""
    rx, ry, rw, rh = region
    return lambda a, b: ((rx + a / w * rw) / L.ATLAS, 1 - (ry + b / h * rh) / L.ATLAS)


TOP = atlas_uv(L.REGIONS["top"], L.WIDTH, L.DEPTH)


def top_uv(co):
    """The top seen from above."""
    return TOP(co[0] + L.WIDTH / 2, L.DEPTH - co[1])


def swatch(name):
    x, y = L.SWATCHES[name]
    return lambda co: (x / L.ATLAS, 1 - y / L.ATLAS)


def interp(table, x):
    """A table of (x, value) read at x, straight between its rows and held beyond its ends."""
    if x <= table[0][0]:
        return table[0][1]
    for (x0, v0), (x1, v1) in zip(table, table[1:]):
        if x <= x1:
            return v0 + (v1 - v0) * (x - x0) / (x1 - x0)
    return table[-1][1]


def top_z(y):
    """The top's height at y."""
    return interp(L.TOP_Y, y)


# ---- Meshes ----------------------------------------------------------------------------------------------------------

class Mesh:
    """A mesh in the making: its vertices welded where points meet, a face dropped where it folds flat, each face its
    material and, where it's printed, its UVs."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.verts = {}

    def vert(self, p):
        key = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
        if key not in self.verts:
            self.verts[key] = self.bm.verts.new(key)
        return self.verts[key]

    def face(self, points, mat="case", uv=None):
        """A face through points, facing the way they turn anticlockwise; points that meet are one."""
        vs = []
        for p in points:
            v = self.vert(p)
            if not vs or v is not vs[-1]:
                vs.append(v)
        if len(vs) > 1 and vs[0] is vs[-1]:
            vs.pop()
        if len(vs) < 3 or len(set(vs)) < len(vs) or flat(vs):
            return None
        try:
            f = self.bm.faces.new(vs)
        except ValueError:          # the same face already made: two collapsed quads can meet in one triangle
            return None
        self.paint(f, mat, uv)
        return f

    def paint(self, f, mat, uv=None):
        f.material_index = MATERIALS.index(mat)
        for loop in f.loops:
            loop[self.uv].uv = uv(loop.vert.co) if uv else (0.0, 0.0)

    def fill(self, outer, holes, normal, mat, uv=None):
        """A flat face inside the loop outer round the holes (loops too), triangulated."""
        edges = []
        for loop in [outer] + holes:
            for p, q in zip(loop, loop[1:] + loop[:1]):
                a, b = self.vert(p), self.vert(q)
                edges.append(self.bm.edges.get((a, b)) or self.bm.edges.new((a, b)))
        made = bmesh.ops.triangle_fill(self.bm, use_beauty=True, use_dissolve=False, edges=edges, normal=normal)
        for f in made["geom"]:
            if isinstance(f, bmesh.types.BMFace):
                self.paint(f, mat, uv)

    def object(self, m):
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for name in MATERIALS:
            mesh.materials.append(m[name])
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return smoothed(obj)


def flat(vs):
    """Whether a face through vs has no area (its points in a line)."""
    n = Vector()
    for a, b in zip(vs, vs[1:] + vs[:1]):
        n += a.co.cross(b.co)
    return n.length < 1e-6


def loft(b, sections, mat_of, closed=False, skip=()):
    """The quads between each station's rings and the next station's: sections[i] is station i's rings (points), the
    stations going round anticlockwise seen from above and the rings up its section (or round it, closed). mat_of(k, i,
    j) gives the material and UVs of the quads from ring k to the next between stations i and j; skip, (k, i) pairs
    left for another face."""
    n, rings = len(sections), len(sections[0])
    for k in range(rings if closed else rings - 1):
        kk = (k + 1) % rings
        for i in range(n):
            j = (i + 1) % n
            if (k, i) not in skip:
                b.face([sections[i][k], sections[j][k], sections[j][kk], sections[i][kk]], *mat_of(k, i, j))


def ladder(b, ring, start, stop, mat, uv):
    """The rungs across a ring between its mirrored points (i and n - i), from start to stop: the surface is level
    across, so each quad lies on it."""
    n = len(ring)
    for i in range(start, stop):
        b.face([ring[i], ring[i + 1], ring[n - i - 1], ring[n - i]], mat, uv)


def end(ring, i, reach=2):
    """The face across the end of a ring whose points either side of i lie on one edge (the front's or the back's middle,
    and its corners' ends): those within reach of it, the last the next round the corners."""
    n = len(ring)
    return [ring[(i + k) % n] for k in range(-reach, reach + 1)]


# ---- Stations: the points round an outline the rings go through ------------------------------------------------------

class Station:
    """A point of an outline: its place, its outward normal, which section it takes (the front's, a side's, the
    back's, or a corner's blend of two, w of the way) and, on the back, which side of a step it is on (probe)."""

    def __init__(self, p, n, kind, w=0.0, probe=None):
        self.p, self.n, self.kind, self.w, self.probe = p, n, kind, w, probe

    def mirrored(self, about=0.0):
        probe = None if self.probe is None else 2 * about - self.probe
        return Station((2 * about - self.p[0], self.p[1]), (-self.n[0], self.n[1]), self.kind, self.w, probe)

    def at(self, d, z):
        """The point d in from it, at height z."""
        return self.p[0] - self.n[0] * d, self.p[1] - self.n[1] * d, z


def corner(cx, cy, r, degrees, kind, w):
    a = math.radians(degrees)
    return Station((cx + r * math.cos(a), cy + r * math.sin(a)), (math.cos(a), math.sin(a)), kind, w)


def half_width(y):
    return interp(L.OUTLINE["sides"], y)


def stations(side_ys, steps=()):
    """Round the case's outline at the seam, anticlockwise seen from above from the front's middle: the end of the opening
    behind the ports' plate, the front corner,
    the side's points at side_ys, the back corner, the back edge's steps (each two stations, one either side of it, for
    the vents and the bay) and its middle; the right half mirrored onto the left, so station n - i is station i's
    mirror."""
    o = L.OUTLINE
    fx, fy, fr = o["front_corner"]
    bx, by, br = o["back_corner"]
    n = L.CORNER_STEPS
    right = [Station((x, o["front"]), (0.0, -1.0), "front") for x in (0.0, L.PORTS["opening"])]
    right += [corner(fx, fy, fr, -90.0 + 90.0 * k / n, "front_corner", k / n) for k in range(n + 1)]
    right += [Station((half_width(y), y), (1.0, 0.0), "side") for y in side_ys]
    right += [corner(bx, by, br, 90.0 * k / n, "back_corner", k / n) for k in range(n + 1)]
    for x in sorted((s for s in steps if 0.0 < s < bx), reverse=True):
        right += [Station((x, o["back"]), (0.0, 1.0), "back", probe=x + EPS),
                  Station((x, o["back"]), (0.0, 1.0), "back", probe=x - EPS)]
    middle = Station((0.0, o["back"]), (0.0, 1.0), "back", probe=0.0)
    return right + [middle] + [s.mirrored() for s in reversed(right[1:])]


def rect_stations(x, y, r, side_ys=(), steps=4):
    """Round a rounded rectangle (x and y ranges, corner r) as stations() goes round the case: its corners' points, its
    sides' at side_ys; its right half mirrored onto its left about its middle."""
    (x0, x1), (y0, y1) = x, y
    cx = (x0 + x1) / 2
    right = [Station((cx, y0), (0.0, -1.0), "edge")]
    right += [corner(x1 - r, y0 + r, r, -90.0 + 90.0 * k / steps, "edge", 0.0) for k in range(steps + 1)]
    right += [Station((x1, s), (1.0, 0.0), "edge") for s in side_ys if y0 + r < s < y1 - r]
    right += [corner(x1 - r, y1 - r, r, 90.0 * k / steps, "edge", 0.0) for k in range(steps + 1)]
    middle = Station((cx, y1), (0.0, 1.0), "edge")
    return right + [middle] + [s.mirrored(cx) for s in reversed(right[1:])]


def in_vent(x):
    v = L.VENTS
    k = round(x / v["pitch"])
    return abs(k) <= v["count"] // 2 and abs(x - k * v["pitch"]) < v["width"] / 2


def behind_ports(sts, i):
    """Whether the quads from station i to the next are behind the controller ports' plate."""
    return i in (len(sts) - 1, 0)


def in_bay(x):
    return L.BAY["x"][0] < x < L.BAY["x"][1]


def vent_steps():
    v = L.VENTS
    return [v["pitch"] * k + s * v["width"] / 2 for k in range(v["count"] // 2 + 1) for s in (-1, 1)]


# ---- Sections --------------------------------------------------------------------------------------------------------

def blend(a, b, w):
    return [(da + (db - da) * w, za + (zb - za) * w) for (da, za), (db, zb) in zip(a, b)]


def sectioned(st, front, side, back):
    """A station's section: the front's, the side's at its y, the back's, or a corner's blend of two."""
    if st.kind == "front":
        return list(front)
    if st.kind == "back":
        return list(back)
    if st.kind == "side":
        return side(st.p[1])
    if st.kind == "front_corner":
        return blend(front, side(L.OUTLINE["front_corner"][1]), st.w)
    return blend(side(L.OUTLINE["back_corner"][1]), back, st.w)


def side_upper(y):
    """A side's upper shell at y: its bulge from the seam up to the ledge, the ledge, the rim rising and rounding over
    to the top: the ledge's and the rim's x held as the outline narrows, the ledge and the top following the top's curve
    down to the front."""
    hw, ledge, top = half_width(y), interp(L.LEDGE, y), top_z(y)
    d0, z0 = L.SIDE_VENT
    d1 = hw - L.RIM_X["ledge"]
    bulge = [(d0 + t * (d1 - d0), z0 + s * (ledge - z0)) for s, t in L.BULGE]
    rim = [(hw - L.RIM_X[k], top - L.ROUND[k]) for k in ("rim_wall", "round1", "round2")]
    return [L.SIDE_EDGE, L.SIDE_VENT, L.SIDE_VENT] + bulge + [(d1, ledge), (hw - L.RIM_X["rim"], ledge)] + rim + \
        [(hw - L.RIM_X["top"], top)]


def lower_point(st, k):
    """A station's point on the lower shell's ring k. Each ring is a rounded rectangle of its own, its front, sides and
    back in from the outline by the ring's depths there: the base's corners are its own (BASE_CORNERS), the front's
    chamfer setting its front edge far back, and the rings above take the outline's corners, brought in. A corner's
    station takes the point at its own angle on the ring's corner; in the bay the back is pushed in as far as its back."""
    (df, zf), (ds, zs), (db, zb) = L.FRONT_LOWER[k], L.SIDE_LOWER[k], L.BACK_LOWER[k]
    if st.probe is not None and in_bay(st.probe) and k <= L.LOWER_RINGS.index("bay_top"):
        db = L.BAY["depth"]
    o = L.OUTLINE
    yf, yb = o["front"] + df, o["back"] - db
    base = k < len(L.BASE_CORNERS)
    rf = L.BASE_CORNERS[k] if base else o["front_corner"][2] - (df + ds) / 2
    rb = L.BASE_CORNERS[k] if base else o["back_corner"][2] - (db + ds) / 2
    if st.kind == "front":
        return st.p[0], yf, zf
    if st.kind == "back":
        return st.p[0], yb, zb
    if st.kind == "side":
        return math.copysign(half_width(st.p[1]) - ds, st.p[0]), st.p[1], zs
    if st.kind == "front_corner":
        r, cy, degrees, z = rf, yf + rf, -90.0 + 90.0 * st.w, zf + (zs - zf) * st.w
    else:
        r, cy, degrees, z = rb, yb - rb, 90.0 * st.w, zs + (zb - zs) * st.w
    a = math.radians(degrees)
    x = half_width(cy) - ds - r + r * math.cos(a)
    return math.copysign(x, st.p[0]), cy + r * math.sin(a), z


def upper_rings(st):
    """A station's upper shell, seam to top; in a vent, pushed in as far as the rim's wall from the vent's foot up to the
    ledge."""
    rings = sectioned(st, L.FRONT_UPPER, side_upper, L.BACK_UPPER)
    if st.probe is not None and in_vent(st.probe):
        first, last = L.UPPER_RINGS.index("vent_in"), L.UPPER_RINGS.index("ledge")
        rings = [(L.VENTS["depth"], z) if first <= k <= last else (d, z) for k, (d, z) in enumerate(rings)]
    return rings


def points(sts, rings_of):
    return [[st.at(d, z) for d, z in rings_of(st)] for st in sts]


# ---- The console -----------------------------------------------------------------------------------------------------

def lower_shell(m):
    """The lower shell: its rings round the outline, open behind the ports' plate, the bay's in the back (its back wall
    the connectors' panel), the seam's lip and groove dark; and its bottom."""
    sts = stations(L.LOWER_SIDE_Y, [abs(x) for x in L.BAY["x"]])
    sections = [[lower_point(st, k) for k in range(len(L.LOWER_RINGS))] for st in sts]
    ceiling, lip = L.LOWER_RINGS.index("bay_top"), L.LOWER_RINGS.index("lip")
    bay = [st.probe is not None and in_bay(st.probe) for st in sts]
    (x0, x1), h = L.BAY["x"], L.BAY["z"]
    panel = atlas_uv(L.REGIONS["bay"], x1 - x0, h)
    wall = lambda co: panel(x1 - co[0], h - co[2])          # seen from behind: the bay's right end on the left

    def mat_of(k, i, j):
        if k >= lip:
            return "dark", None
        return ("print", wall) if k < ceiling and bay[i] and bay[j] else ("case", None)

    b = Mesh("lower_shell")
    first = L.LOWER_RINGS.index("bulge26")
    loft(b, sections, mat_of, skip={(k, i) for k in range(first, len(L.LOWER_RINGS)) for i in (len(sts) - 1, 0)})
    b.face([s[0] for s in reversed(sections)], "case")
    return b.object(m)


def upper_shell(m):
    """The upper shell: its rings round the outline, the vents' floors dark, open behind the ports' plate; the seam's groove's
    roof, dark; and its top: rungs across, the band round the slot filled round its hole, the slot's walls and floor."""
    sts = stations(L.SIDE_Y, vent_steps())
    sections = points(sts, upper_rings)
    vent = [st.probe is not None and in_vent(st.probe) for st in sts]
    first, last = L.UPPER_RINGS.index("vent_out"), L.UPPER_RINGS.index("ledge")

    def mat_of(k, i, j):
        return ("dark", None) if first <= k <= last and vent[i] and vent[j] else ("case", None)

    b = Mesh("upper_shell")
    open_to = L.UPPER_RINGS.index("bulge2")
    loft(b, sections, mat_of, skip={(k, i) for k in range(open_to) for i in (len(sts) - 1, 0)})
    under = [st.at(s[0] + 1.6, s[1]) for st, s in ((st, upper_rings(st)[0]) for st in sts)]
    for i in range(len(sts)):                               # its edge over the seam, seen from below
        j = (i + 1) % len(sts)
        if not behind_ports(sts, i):
            b.face([sections[j][0], sections[i][0], under[i], under[j]], "dark")
    top_cap(b, sts, [s[-1] for s in sections])
    rim, o = L.UPPER_RINGS.index("rim"), L.OUTLINE
    for x, edge, way, rings in ((L.FRONT_COVER["x"], o["front"], 1, L.FRONT_UPPER), (L.STRIP, o["back"], -1, L.BACK_UPPER)):
        line = [(edge + way * (d - 0.06), z + 0.05) for d, z in rings[rim:]]       # the covers' grooves, over the rim's edge
        for middle in (-x, x):
            for (y0, z0), (y1, z1) in zip(line, line[1:]):
                b.face([(middle - way * 0.2, y0, z0), (middle + way * 0.2, y0, z0), (middle + way * 0.2, y1, z1), (middle - way * 0.2, y1, z1)], "dark")
    return b.object(m)


def top_cap(b, sts, ring):
    """The top, inside the rim's top edge (ring): level across, so rungs between its mirrored points from the front to
    the slot and from the slot to the back corners, the band between filled round the slot's hole, the back corners and
    the back edge one face. Then the slot's walls down to its floor."""
    n = len(ring)
    right = range(1, n // 2)
    side = {sts[i].p[1]: i for i in right if sts[i].kind == "side"}
    (y0, y1) = L.SLOT["y"]                     # the band's rungs: the sides' last points before the slot and first after
    before, after = side[max(y for y in side if y < y0)], side[min(y for y in side if y > y1)]
    back = next(i for i in right if sts[i].kind == "back_corner")
    b.face(end(ring, 0, 3), "print", top_uv)
    ladder(b, ring, 3, before, "print", top_uv)
    hole = [(x, y, L.SLOT_TOP) for x, y in L.slot_outline()]
    b.fill([ring[before], ring[after], ring[n - after], ring[n - before]], [hole], (0.0, 0.0, 1.0), "print", top_uv)
    ladder(b, ring, after, back, "print", top_uv)
    b.face(ring[back:n - back + 1], "print", top_uv)
    s = L.SLOT
    edge = [(x, y, L.SLOT_TOP - s["flap"][0]) for x, y, _ in hole]       # the deck's edge, and the pocket behind it
    roof, floor = ([(x, y, z) for x, y in inset(L.slot_outline(), -s["pocket"])] for z in (edge[0][2], L.SLOT_TOP - s["depth"]))
    loft(b, [list(column) for column in zip(hole, edge, roof, floor)], lambda k, i, j: ("dark", None))
    b.face(floor, "dark")


def ports(m):
    """The controller ports' plate: a stadium standing out of the front over the seam, its edge rounded, its face printed
    (the 1 and the 2 in their rings); its two sockets sunk through it, sloping in at their edges, their walls and floors
    dark, and in each the connector's two blocks, their pins printed."""
    p = L.PORTS
    (z0, z1), half, front, edge = p["z"], p["x"], p["front"], p["bevel"]
    face_uv = atlas_uv(L.REGIONS["ports"], 2 * half, z1 - z0)
    uv = lambda co: face_uv(co[0] + half, z1 - co[2])
    rings = [stadium(half, z0, z1, by, y) for by, y in ((0.0, p["back"]), (0.0, front + edge), (0.3 * edge, front + 0.3 * edge),
                                                        (edge, front))]
    b = Mesh("ports")
    loft(b, [list(col) for col in zip(*rings)], lambda k, i, j: ("case", None))
    q = p["socket"]
    sockets = [socket(x, q["half"], q["z"], q["high"], q["r"], front, x < 0) for x in p["sockets"]]
    b.fill(rings[-1], sockets, (0.0, -1.0, 0.0), "print", uv)
    (into, back), deep = q["slope"], q["deep"]
    for x, hole in zip(p["sockets"], sockets):
        inner = socket(x, q["half"] - into, q["z"], q["high"] - into, q["r"] * 0.6, front + back, x < 0)
        floor = [(a, front + deep, c) for a, _, c in inner]
        loft(b, [list(column) for column in zip(hole, inner, floor)], lambda k, i, j: ("dark" if k else "case", None))
        b.face(floor, "dark")
    parts = [b.object(m)]
    for x in p["sockets"]:
        parts += connector(m, x, uv)
    return join(parts, "ports")


def connector(m, x, uv):
    """A socket's connector: the block of three pins at the socket's round end, rounded there, and the block of four."""
    q, way = L.PORTS["blocks"], 1 if x < 0 else -1
    front, z = L.PORTS["front"] + q["back"], L.PORTS["socket"]["z"]
    parts = []
    for n, ends in enumerate(q["ends"]):
        x0, x1 = sorted(x + way * e for e in ends)
        shape = socket((x0 + x1) / 2, (x1 - x0) / 2, z, q["high"], 0.7, 0.0, way > 0) if n == 0 else \
            [(a, 0.0, c) for a, c in rounded((x0 + x1) / 2, z, x1 - x0, 2 * q["high"], 0.7, 2)]
        block_ = solid("block", [[(a, y, c) for a, _, c in shape] for y in (front, L.PORTS["front"] + L.PORTS["socket"]["deep"])], m["print"])
        paint(block_, m["print"], lambda co: uv(co) if co[1] < front + 0.1 else swatch("socket")(co), lambda c, nn, name: True)
        parts.append(block_)
    return parts


def stadium(half, z0, z1, by, y, segments=10):
    """A stadium's outline in the front's plane at y (x across, z up), brought in, anticlockwise seen from the front."""
    r = (z1 - z0) / 2
    c, zc = half - r, (z0 + z1) / 2
    ends = [(c, -90.0, 90.0), (-c, 90.0, 270.0)]
    return [(x + (r - by) * math.cos(math.radians(a0 + (a1 - a0) * k / segments)), y,
             zc + (r - by) * math.sin(math.radians(a0 + (a1 - a0) * k / segments)))
            for x, a0, a1 in ends for k in range(segments + 1)]


def socket(cx, half, zc, high, r, y, round_left, segments=8):
    """A controller socket's outline in the front's plane at y: one end round, the other's corners r, anticlockwise seen from
    the front."""
    arcs = [(half - high, 0.0, high, -90.0, 90.0), (-half + r, high - r, r, 90.0, 180.0), (-half + r, -high + r, r, 180.0, 270.0)]
    points = [(x + rr * math.cos(math.radians(a0 + (a1 - a0) * k / n)), z + rr * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
              for x, z, rr, a0, a1 in arcs for n in (segments if rr == high else 3,) for k in range(n + 1)]
    if round_left:
        points = [(-x, z) for x, z in reversed(points)]
    return [(cx + x, y, zc + z) for x, z in points]


def rect_sections(sts, rings):
    """Each station's rings, each ring (inset, its height at y): a part standing on the sloping top."""
    sections = []
    for st in sts:
        col = []
        for inset, height in rings:
            px, py, _ = st.at(inset, 0.0)
            col.append((px, py, height(py)))
        sections.append(col)
    return sections


def block(name, x, y, r, rings, m, mat, top_print, side_ys=()):
    """A rounded rectangle (x and y ranges, corner r) standing on the top, lofted up through rings ((inset, height at
    y)) from below the top, its top rungs across; mat for its walls, top_print for its top (material, UVs)."""
    sections = rect_sections(rect_stations(x, y, r, side_ys), rings)
    b = Mesh(name)
    loft(b, sections, lambda k, i, j: mat)
    b.face([s[0] for s in reversed(sections)], *mat)
    ring = [s[-1] for s in sections]
    half = len(ring) // 2
    b.face(end(ring, 0), *top_print)
    ladder(b, ring, 2, half - 2, *top_print)
    b.face(end(ring, half), *top_print)
    return b.object(m)


def frame(name, outline, rim, height, m):
    """A button's frame: a rounded rectangle's ring (outline: its x and y ranges and corner), rim wide, standing height
    over the top, its edges rounded, reaching below the top."""
    x, y, r = outline
    edge = 0.35
    rings = [(0.0, -BURIED), (0.0, height - edge), (edge, height), (rim - edge, height), (rim, height - edge),
             (rim, -BURIED)]
    sections = rect_sections(rect_stations(x, y, r), [(inset, lambda yy, dz=dz: top_z(yy) + dz) for inset, dz in rings])
    b = Mesh(name)
    loft(b, sections, lambda k, i, j: ("case", None), closed=True)
    return b.object(m)


def eject(m):
    """EJECT: a broad button, its top an arch over the slope, its front upright, its ends sloping in; printed on its top."""
    e = L.EJECT
    arch = lambda y: top_z(y) + interp(e["arch"], y)
    sts = rect_stations(e["x"], e["y"], e["r"], [y for y, _ in e["arch"]])
    sections = []
    for st in sts:
        col = []
        for in_x, in_y, height in ((0.0, 0.0, lambda y: top_z(y) - BURIED), (0.0, 0.0, lambda y: top_z(y) + 0.3),
                                   (0.85, 0.15, lambda y: arch(y) - 0.6), (1.0, 0.6, arch)):
            x, y = st.p[0] - st.n[0] * in_x * e["ends"], st.p[1] - st.n[1] * in_y
            col.append((x, y, height(y)))
        sections.append(col)
    b = Mesh("eject")
    loft(b, sections, lambda k, i, j: ("print", swatch("eject")))
    b.face([s[0] for s in reversed(sections)], "print", swatch("eject"))
    ring = [s[-1] for s in sections]
    half = len(ring) // 2
    b.face(end(ring, 0), "print", top_uv)
    ladder(b, ring, 2, half - 2, "print", top_uv)
    b.face(end(ring, half), "print", top_uv)
    return b.object(m)


def reset(m):
    """RESET: its frame, and the button sunk in it, printed on its top."""
    k = L.RESET
    (x0, x1), (y0, y1), r = k["frame"]
    gap = k["rim"] + 0.4
    rings = [(0.0, lambda y: top_z(y) - BURIED), (0.0, lambda y: top_z(y) + k["button"] - 0.3),
             (0.3, lambda y: top_z(y) + k["button"])]
    button = block("reset", (x0 + gap, x1 - gap), (y0 + gap, y1 - gap), r - gap, rings, m, ("print", swatch("button")),
                   ("print", top_uv), [60.0, 66.0, 72.0, 78.0])
    return join([frame("reset_frame", k["frame"], k["rim"], k["height"], m), button], "reset")


def power_frame(m):
    p = L.POWER
    return frame("power_frame", p["frame"], p["rim"], p["height"], m)


def knob(m):
    """POWER's slider, off: a plate at the front of its frame, its top printed, a ridge across it to push it by."""
    p = L.POWER
    (x0, x1), (y0, y1), r = p["slider"]
    face = atlas_uv(L.REGIONS["slider"], x1 - x0, y1 - y0)
    rings = [(0.0, lambda y: top_z(y) - 2.0), (0.0, lambda y: top_z(y) + 0.3), (0.2, lambda y: top_z(y) + 0.5)]
    plate = block("power", (x0, x1), (y0, y1), r, rings, m, ("print", swatch("button")),
                  ("print", lambda co: face(co[0] - x0, y1 - co[1])), [62.0, 67.0, 72.0])
    a, crest, b, height = p["ridge"]
    hump = [(a, 0.0), (a + 2.0, 0.35 * height), (a + 4.0, 0.74 * height), (crest - 1.0, 0.93 * height),
            (crest, height), (crest + 1.2, 0.91 * height), (crest + 2.6, 0.56 * height), (b - 0.4, 0.17 * height),
            (b, 0.0), ((a + b) / 2, -0.4)]
    ridge = solid("ridge", [[(x, y, top_z(y) + 0.5 + h) for y, h in hump] for x in (x0 + 0.6, x1 - 0.6)], m["print"])
    for tone, low, high in (("button", a - 1.0, b + 1.0), ("grip", a - 1.0, a + 2.0), ("groove", a + 2.0, crest - 1.0), ("grip", crest - 1.0, crest + 1.2)):
        paint(ridge, m["print"], swatch(tone), lambda c, n, name: low < c.y < high and abs(n.x) < 0.5)
    paint(ridge, m["print"], swatch("groove"), lambda c, n, name: abs(n.x) >= 0.5)
    return smoothed(join([plate, ridge], "power"))


def light(m):
    """The power light lit: its slot's bar of red over the front cover's slope; and where it goes."""
    x, y, length, width = L.LED
    rings = [(0.0, lambda yy: top_z(yy) - 0.6), (0.0, lambda yy: top_z(yy) + 0.15)]
    lit = block("power_light", (x - length / 2, x + length / 2), (y - width / 2, y + width / 2), width / 2 - 0.01,
                rings, m, ("print", swatch("led")), ("print", swatch("led")))
    at = Vector((x, y, top_z(y)))
    lit.data.transform(Matrix.Translation(-at))
    return lit, at


def flap(m):
    """The slot's dust cover, in one piece, its top printed, a rib near each end; its origin on its hinge under its back edge."""
    s = L.SLOT
    outline, (below, thick) = inset(L.slot_outline(), 0.35), s["flap"]
    top = L.SLOT_TOP - below
    cover = solid("flap", [[(x, y, z) for x, y in outline] for z in (top - thick, top)], m["print"])
    ribs = []
    for x in (-s["ribs"], s["ribs"]):
        rib = solid("rib", [[(x + a, y, z) for a, y in rounded(0.0, 135.0, w, 14.6, w / 2 - 0.01, 2)] for w, z in ((2.0, top - 0.2), (1.2, top + 0.55))],
                    m["print"])
        ribs.append(rib)
    paint(cover, m["print"], swatch("flap"), lambda c, n, name: n.z <= 0.9)
    paint(cover, m["print"], top_uv, lambda c, n, name: n.z > 0.9)
    for rib in ribs:
        paint(rib, m["print"], swatch("flap"), lambda c, n, name: True)
    whole = join([cover] + ribs, "flap")
    y, low = s["hinge"]
    hinge = Vector((0.0, y, L.SLOT_TOP - low))
    whole.data.transform(Matrix.Translation(-hinge))
    return smoothed(whole), hinge


def slotted():
    """What goes in the slot, from above: the slot's outline, a little inside it, about its middle."""
    middle = sum(L.SLOT["y"]) / 2
    return [(x, y - middle) for x, y in inset(L.slot_outline(), L.CART["fit"])]


def standing(name, levels, mat):
    """A solid standing in the slot, through its outline at each level (its height, how far it is brought in there, and how
    far its sides are besides)."""
    around = slotted()
    half = max(x for x, _ in around)
    return solid(name, [[(math.copysign(min(abs(x), half - sides), x), y, z) for x, y in (inset(around, by) if by else around)]
                        for z, by, sides in levels], mat)


def cartridge(m, pack=False):
    """The cartridge, standing on its connector's edge with its middle at its origin, its label on its bowed front, its back
    flat, grooves down its sides; the Satellaview's carries the memory pack standing in its top."""
    c = L.CART
    h, around, (first, pitch, count) = c["height"], slotted(), c["grooves"]
    levels = [(0.0, 0.8, 0.0), (0.8, 0.0, 0.0)]
    for k in range(count):
        z = first + pitch * k
        levels += [(z, 0.0, 0.0), (z + 0.3, 0.0, 0.9), (z + 1.0, 0.0, 0.9), (z + 1.3, 0.0, 0.0)]
    shell = standing("cartridge", levels + [(h - 2.0, 0.0, 0.0), (h - 0.6, 0.6, 0.0), (h, 2.0, 0.0)], m["cart"])
    lw, lh, from_top = c["label"]
    z1, uv = h - from_top, atlas_uv(L.REGIONS["label"], lw, lh)
    front = sorted((p for p in around if p[1] < 0 and abs(p[0]) < lw / 2 - 1.0))
    edge = lambda x: interp([p for p in sorted(around) if p[1] < -2.0], x)
    xs = [-lw / 2] + [x for x, _ in front] + [lw / 2]
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new("UVMap")
    rows = [[bm.verts.new((x, edge(x) - 0.12, z)) for x in xs] for z in (z1 - lh, z1)]
    for i in range(len(xs) - 1):
        face = bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))        # wound to face -y
        for loop in face.loops:
            loop[layer].uv = uv(loop.vert.co.x + lw / 2, z1 - loop.vert.co.z)
    parts = [shell, new_object("label", bm, m["print"])]
    if pack:
        p = L.MEMORY_PACK
        stick = box("pack", -p["width"] / 2, p["width"] / 2, -p["thickness"] / 2, p["thickness"] / 2, h - 8.0,
                    h - 8.0 + p["height"], m["cart"])
        bevel(stick, 1.0, segments=1)
        face = atlas_uv(L.REGIONS["pack"], p["width"], p["height"])
        paint(stick, m["print"], lambda co: face(co.x + p["width"] / 2, h - 8.0 + p["height"] - co.z),
              lambda c_, n, name: n.y < -0.9)
        parts.append(stick)
    cart = join(parts, "cartridge")
    cart.data.transform(Matrix.Translation((0.0, 0.0, -h / 2)))
    return smoothed(cart)


def receiver(m):
    """The Satellaview under the console: lofted round the console's outline, its front flat where its panel is sunk
    into it, the panel printed; its ACCESS light lit, and where it goes."""
    rc = L.RECEIVER
    sts = stations(rc["side_y"])
    rings = lambda st: sectioned(st, rc["front"], lambda y: list(rc["side"]), rc["side"])
    sections = points(sts, rings)
    n = len(sts)
    face_ring = 4                                     # the front is flat from this ring to the next
    edge = [n - 2, n - 1, 0, 1, 2]                    # the front edge's stations, from one corner's end to the other's
    b = Mesh("receiver")
    loft(b, sections, lambda k, i, j: ("case", None), skip={(face_ring, i) for i in edge[:-1]})
    (x0, x1), (z0, z1), r, depth = rc["panel"]
    y = sections[0][face_ring][1]
    hole = [(x, y, z) for x, z in rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, r, 4)]
    outer = [sections[i][face_ring] for i in edge] + [sections[i][face_ring + 1] for i in reversed(edge)]
    b.fill(outer, [hole], (0.0, -1.0, 0.0), "case")
    floor = [(x, py + depth, z) for x, py, z in hole]
    loft(b, [[p, q] for p, q in zip(hole, floor)], lambda k, i, j: ("case", None))
    panel_uv = atlas_uv(L.REGIONS["receiver"], x1 - x0, z1 - z0)
    b.face(floor, "print", lambda co: panel_uv(co[0] - x0, z1 - co[2]))
    b.face([s[0] for s in reversed(sections)], "case")
    b.face([s[-1] for s in sections], "case")
    x, z = rc["lights"]["access"]
    lit = box("access_light", -1.0, 1.0, -0.3, 0.0, -3.5, 3.5, m["print"])
    paint(lit, m["print"], swatch("access"), lambda c, nn, name: True)
    return b.object(m), lit, Vector((x, y + depth - 0.05, z))


def body(m):
    """The console's parts that don't move: its shells, the ports' plate, POWER's frame and RESET."""
    return smoothed(join([lower_shell(m), upper_shell(m), ports(m), power_frame(m), reset(m)], "console"))


def shaded(still, moving):
    """Bakes the shade the console's hollows hold into the parts of a set that never move, those that do standing where they
    rest ((part, place) each) but shading nothing; their own colours stay white, so the exporter keeps them all."""
    shade(still, still, reach=18.0, strength=0.65, rays=56, ground=0.0)
    shade([part for part, _ in moving], [], strength=0.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

def tap(f, f0):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 5, f0 + 9)))


def power_pose(on):
    """POWER's slider, on (1) or off (0): it slides back up the slope."""
    y, z = L.POWER["travel"]
    return Pose(y=y * on, z=z * on)


def timeline(f):
    above = L.CART["inserted"] + 55.0
    # The cartridge: pops up above the slot, turns once to show its label, drops in; later jumps out and goes.
    if f < 12 or f >= 246:
        cart = Pose(scale=HIDDEN)
    elif f < 22:
        cart = Pose(z=above + 12.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 12, 22)))
    elif f < 40:
        t = smooth(phase(f, 22, 40))
        cart = Pose(z=above + 12.0 * (1 - t), spin=360.0 * t)
    elif f < 206:
        t = ease_in(phase(f, 40, 54))
        settle = 2.0 * math.exp(-(f - 54) / 3.0) * abs(math.sin(math.pi * (f - 54) / 5.0)) if f >= 54 else 0.0
        cart = Pose(z=above * (1 - t) + settle)
    elif f < 224:
        cart = Pose(z=30.0 * back_out(phase(f, 208, 216), 1.8))
    else:
        cart = Pose(z=30.0 + 70.0 * ease_in(phase(f, 224, 240)), spin=-180.0 * ease_in(phase(f, 233, 246)),      # clear of the slot first
                    scale=max(HIDDEN, 1 - ease_in(phase(f, 236, 246))))

    # The dust cover swings down as the cartridge comes, and shuts once it's gone.
    swing = FLAP_OPEN * smooth(phase(f, 38, 44)) * (1 - smooth(phase(f, 236, 244)))
    poses = {"cartridge": cart, "flap": Pose(pitch=swing)}
    poses["power"] = power_pose(smooth(phase(f, 60, 64)) * (1 - smooth(phase(f, 198, 202))))
    poses["power_light"] = Pose() if 64 <= f < 200 else Pose(scale=HIDDEN)
    poses["eject"] = Pose(z=-1.6 * tap(f, 206))
    taking = 72 <= f < 190 and (f // 4) % 3 != 2                # the receiver's ACCESS light, taking a broadcast
    poses["access_light"] = Pose() if taking else Pose(scale=HIDDEN)
    poses.update(snes_pad.play(f, 74, 194))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def lead(m, start, way):
    """The controller's plug in port 1 and its cable, from where it leaves the controller (start, going way)."""
    q = L.PORTS
    at = (q["sockets"][0], q["front"], q["socket"]["z"])
    paints = [lambda o, tone=tone: snes_pad.tinted(o, m, tone) for tone in ("plug", "cable")]
    plug, end_at, back = plugs.place(*plugs.snes(*paints), m["pad"], at, (0, -1, 0))
    top = snes_pad.ATLAS.uv("plug", 44.0, 24.0)
    paint(plug[1], m["pad"], lambda co: top(co.x - at[0] + 22.0, q["front"] - co.y), lambda c, n, name: n.z > 0.9)
    wire = snes_pad.cable(m, [start, start + way * 6.0] + [Vector(p) for p in L.LEAD] + [end_at + back * 9.0, end_at - back * 2.0])
    return [smoothed(p, 40.0) for p in plug] + [wire]


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, kind, out = os.path.abspath(args[0]), args[1], os.path.abspath(args[2])
    yaw, pitch = (float(a) for a in args[3:5]) if len(args) > 4 else POSES[kind]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed = bpy.data.images.load(os.path.join(images, f"{kind}_print.png"))
    k = L.KINDS[kind]
    colours = dict(case=k["case"], print="#FFFFFF", dark=L.COLOURS["dark"], cart=L.COLOURS["cart"])
    m = {n: material(n, colours[n], r, printed if n == "print" else None) for n, r in ROUGHNESS.items()}

    still = [body(m)]
    lit, lit_at = light(m)
    seat = Vector((0.0, sum(L.SLOT["y"]) / 2, L.SLOT_TOP - L.CART["inserted"] + L.CART["height"] / 2))
    parts = {"power": (knob(m), Vector()), "eject": (eject(m), Vector()), "power_light": (lit, lit_at),
             "cartridge": (cartridge(m, pack=kind == "satellaview"), seat), "flap": flap(m)}
    if kind == "satellaview":                        # the Super Famicom stands on the receiver, its step on the rim
        lift = Vector((0.0, 0.0, L.RECEIVER["height"] - L.SIDE_LOWER[L.LOWER_RINGS.index("step_in")][1]))
        still[0].data.transform(Matrix.Translation(lift))
        parts = {name: (obj, where + lift) for name, (obj, where) in parts.items()}
        under, access, access_at = receiver(m)
        parts["access_light"] = (access, access_at)
        shade([smoothed(under)], [under] + still, reach=6.0, strength=0.15, rays=56)       # its panel is one face: a corner's shade is all of it
    shaded(still, list(parts.values()))
    if kind == "satellaview":
        still.append(under)
    if kind != "satellaview":                        # its own light is all the Satellaview's clip plays with
        gloss = bpy.data.images.load(os.path.join(images, f"{kind}_pad.png"))
        m.update({n: material(n, "#FFFFFF", r, gloss) for n, r in snes_pad.ROUGHNESS.items()})
        pad, moving, start, way = snes_pad.controller(m)
        wires = lead(m, start, way)
        shade(wires, wires + pad + still, reach=14.0, strength=0.5, rays=40, ground=0.0)
        still += pad + wires
        parts.update(moving)
    whole = join(still, kind)
    finish(kind, whole, parts, timeline, L.LENGTH, yaw, pitch, out, f"Super Nintendo ({kind})", shaded=True)


if __name__ == "__main__":
    main()
