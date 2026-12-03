"""The console theme's Super Nintendo, Super Famicom and Satellaview system models
(godot/themes/console/models/systems/snes.glb, sfc.glb and satellaview.glb).

Built in Blender from a Super Famicom's measurements (snes_layout.py, taken from a 3D scan of one): the PAL Super
Nintendo is the same case with its own printing. The case is its two shells, each lofted ring by ring round its outline
through the sections snes_layout.py gives, so every corner is whole: no booleans, its vertices welded where rings meet
and its faces dropped where they fold flat. The lower shell is the base set in under its step (chamfered away under the
front) bulging out to the seam, the bay of connectors sunk into its back. The upper shell bulges from the seam to a
narrow ledge, from which the rim rises and rounds over to the top, flat at the back and curving down to the front; the
vents are slots through its back's bulge and ledge, and the cartridge slot a hole through its top down to a floor. On
them: the controller ports' plate on the front, its sockets sunk into it; POWER's frame round its slider; EJECT; RESET in
its frame; and the slot's two dust flaps. The printing (the deck and the grooves round the covers set flush in the top,
the legends, the coloured dots, the name, the ports' connectors, the back's connectors, the cartridge's label) is one
texture, drawn by snes_print.py and projected onto the faces facing up, the ports and the bay. The Satellaview's Super
Famicom stands on the receiver (RECEIVER in snes_layout.py), lofted round the same outline, its panel sunk into its
front with its name and its lights; its cartridge carries the memory pack in its top.

A node tree (card.finish()): a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: its right end towards
the viewer, its top tipped up, as the Mega Drive's; then the model spec's fit) holding the console; the console holding
the dust flaps (each hinged along the slot's edge), POWER's slider, EJECT, the power light lit and the cartridge
(Odyssey, a made-up game). The cartridge waits in the slot shrunk to nothing and the light is shrunk to nothing, so at
rest the card is the console with its slot shut.

The `focused` clip (8 s, looping) plays a game: the cartridge pops up above the slot, turns once to show its label and
drops in, the flaps swinging down out of its way; POWER slides on and the light comes on. Later POWER goes off, EJECT
goes down, the cartridge jumps up and goes, and the flaps swing shut. On the Satellaview the receiver's ACCESS light
flickers while it's on, as it does taking a broadcast.

Four materials (case, print, dark, cart) and one texture, within the system model budget. Run from the repo root:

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
from amiga import paint, rounded, solid  # noqa: E402
from card import finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, box, join, material, new_object  # noqa: E402

TILT_YAW = -25.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 30.0    # degrees about the horizontal: the top tips up towards the viewer
ROUGHNESS = dict(case=0.5, print=0.5, dark=0.7, cart=0.5)
MATERIALS = tuple(ROUGHNESS)       # every Mesh's material slots, in this order
FLAP_OPEN = 88.0     # degrees each dust flap swings down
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


def end(ring, i):
    """The face across the end of a ring whose points i - 1, i and i + 1 lie on one edge (the front's or the back's
    middle, and its corners' ends): those and the next either side."""
    n = len(ring)
    return [ring[(i + k) % n] for k in (-2, -1, 0, 1, 2)]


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
    """Round the case's outline at the seam, anticlockwise seen from above from the front's middle: the front corner,
    the side's points at side_ys, the back corner, the back edge's steps (each two stations, one either side of it, for
    the vents and the bay) and its middle; the right half mirrored onto the left, so station n - i is station i's
    mirror."""
    o = L.OUTLINE
    fx, fy, fr = o["front_corner"]
    bx, by, br = o["back_corner"]
    n = L.CORNER_STEPS
    right = [Station((0.0, o["front"]), (0.0, -1.0), "front")]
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
    """The lower shell: its rings round the outline, the bay's in the back (its back wall the connectors' panel), the
    seam's lip and groove dark; its bottom, and its top under the upper shell."""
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
    loft(b, sections, mat_of)
    b.face([s[0] for s in reversed(sections)], "case")
    b.face([s[-1] for s in sections], "dark")
    return b.object(m)


def upper_shell(m):
    """The upper shell: its rings round the outline, the vents dark; its bottom (the seam's groove's roof, dark), and
    its top: rungs across, the band round the slot filled round its hole, the slot's walls and floor."""
    sts = stations(L.SIDE_Y, vent_steps())
    sections = points(sts, upper_rings)
    vent = [st.probe is not None and in_vent(st.probe) for st in sts]
    first, last = L.UPPER_RINGS.index("vent_out"), L.UPPER_RINGS.index("ledge")

    def mat_of(k, i, j):
        return ("dark", None) if first <= k <= last and (vent[i] or vent[j]) else ("case", None)

    b = Mesh("upper_shell")
    loft(b, sections, mat_of)
    b.face([s[0] for s in reversed(sections)], "dark")
    top_cap(b, sts, [s[-1] for s in sections])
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
    b.face(end(ring, 0), "print", top_uv)
    ladder(b, ring, 2, before, "print", top_uv)
    hole = slot_outline(L.SLOT_TOP)
    b.fill([ring[before], ring[after], ring[n - after], ring[n - before]], [hole], (0.0, 0.0, 1.0), "print", top_uv)
    ladder(b, ring, after, back, "print", top_uv)
    b.face(ring[back:n - back + 1], "print", top_uv)
    floor = [(x, y, L.SLOT_TOP - L.SLOT["depth"]) for x, y, _ in hole]
    loft(b, [[p, q] for p, q in zip(hole, floor)], lambda k, i, j: ("dark", None))
    b.face(floor, "dark")


def slot_outline(z):
    s = L.SLOT
    (y0, y1), half = s["y"], s["x"]
    return [(x, y, z) for x, y in rounded(0.0, (y0 + y1) / 2, 2 * half, y1 - y0, s["r"], 4)]


def ports(m):
    """The controller ports' plate: a stadium standing out of the front over the seam, its edge rounded; its face
    printed (the 1 and the 2 in their rings), its two sockets sunk into it, their walls dark and their floors the
    connectors."""
    p = L.PORTS
    (z0, z1), half, front, edge = p["z"], p["x"], p["front"], p["bevel"]
    face_uv = atlas_uv(L.REGIONS["ports"], 2 * half, z1 - z0)
    uv = lambda co: face_uv(co[0] + half, z1 - co[2])
    rings = [stadium(half, z0, z1, inset, y) for inset, y in ((0.0, p["back"]), (0.0, front + edge),
                                                              (0.3 * edge, front + 0.3 * edge), (edge, front))]
    b = Mesh("ports")
    loft(b, [list(col) for col in zip(*rings)], lambda k, i, j: ("case", None))
    b.face(list(reversed(rings[0])), "case")
    half_s, zc, half_h, radii, depth = p["socket"]
    sockets = [socket(x, half_s, zc, half_h, radii, front) for x in p["sockets"]]
    b.fill(rings[-1], sockets, (0.0, -1.0, 0.0), "print", uv)
    for hole in sockets:
        floor = [(x, y + depth, z) for x, y, z in hole]
        loft(b, [[q, r] for q, r in zip(hole, floor)], lambda k, i, j: ("dark", None))
        b.face(floor, "print", uv)
    return b.object(m)


def stadium(half, z0, z1, inset, y, segments=10):
    """A stadium's outline in the front's plane at y (x across, z up), inset, anticlockwise seen from the front."""
    r = (z1 - z0) / 2
    c, zc = half - r, (z0 + z1) / 2
    ends = [(c, -90.0, 90.0), (-c, 90.0, 270.0)]
    return [(x + (r - inset) * math.cos(math.radians(a0 + (a1 - a0) * k / segments)), y,
             zc + (r - inset) * math.sin(math.radians(a0 + (a1 - a0) * k / segments)))
            for x, a0, a1 in ends for k in range(segments + 1)]


def socket(cx, half, zc, half_h, radii, y, segments=8):
    """A controller socket's opening in the plate's face at y: its left end squared off, its right end round,
    anticlockwise seen from the front."""
    left, right = radii
    arcs = [(cx + half - right, zc, right, -90.0, 90.0), (cx - half + left, zc + half_h - left, left, 90.0, 180.0),
            (cx - half + left, zc - half_h + left, left, 180.0, 270.0)]
    return [(x + r * math.cos(math.radians(a0 + (a1 - a0) * k / segments)), y,
             z + r * math.sin(math.radians(a0 + (a1 - a0) * k / segments)))
            for x, z, r, a0, a1 in arcs for k in range(segments + 1)]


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
    """EJECT: a broad button, its top an arch over the slope, its edges rounded; printed on its top."""
    e = L.EJECT
    arch = lambda y: top_z(y) + interp(e["arch"], y)
    rings = [(0.0, lambda y: top_z(y) - BURIED), (0.0, lambda y: arch(y) - 1.0), (0.35, lambda y: arch(y) - 0.3),
             (1.0, arch)]
    return block("eject", e["x"], e["y"], e["r"], rings, m, ("print", swatch("eject")), ("print", top_uv),
                 [y for y, _ in e["arch"]])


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
    paint(ridge, m["print"], swatch("button"), lambda c, n, name: True)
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


def flaps(m):
    """The slot's two dust flaps over its hole, meeting along its middle, each its origin on its hinge along the hole's
    long edge, its top printed."""
    s = L.SLOT
    (y0, y1), half, r, (below, thick) = s["y"], s["x"] - 0.4, s["r"] - 0.4, s["flap"]
    middle = (y0 + y1) / 2
    top = L.SLOT_TOP - below
    parts = {}
    for name, hinge_y, free_y in (("flap_front", y0 + 0.4, middle - 0.15), ("flap_back", y1 - 0.4, middle + 0.15)):
        outline = flap_outline(half, hinge_y, free_y, r)
        flap = solid(name, [[(x, y, z) for x, y in outline] for z in (top - thick, top)], m["print"])
        paint(flap, m["print"], top_uv, lambda c, n, _name: n.z > 0.9)
        paint(flap, m["print"], swatch("flap"), lambda c, n, _name: n.z <= 0.9)
        hinge = Vector((0.0, hinge_y, top - thick / 2))
        flap.data.transform(Matrix.Translation(-hinge))
        parts[name] = (smoothed(flap), hinge)
    return parts


def flap_outline(half, hinge_y, free_y, r, segments=4):
    """A dust flap's outline: rounded at its hinge's corners (the hole's), square along its free edge."""
    sign = 1.0 if hinge_y < free_y else -1.0
    out = [(half, free_y), (-half, free_y)]
    for cx, a0 in ((-half + r, 180.0), (half - r, 270.0)):
        for k in range(segments + 1):
            a = math.radians(a0 + 90.0 * k / segments)
            out.append((cx + r * math.cos(a), hinge_y + sign * (r + r * math.sin(a))))
    return out


def cartridge(m, pack=False):
    """The cartridge, standing on its connector's edge with its middle at its origin, its label facing the front; the
    Satellaview's carries the memory pack standing in its top."""
    c = L.CART
    w, h, t, r = c["width"], c["height"], c["thickness"], c["corner"]
    outline = [(w / 2, 0.0)] + [(w / 2 - r + r * math.cos(math.radians(a)), h - r + r * math.sin(math.radians(a)))
                                for a in range(0, 91, 15)]
    outline += [(-w / 2 + r - r * math.cos(math.radians(a)), h - r + r * math.sin(math.radians(a)))
                for a in range(90, -1, -15)] + [(-w / 2, 0.0)]
    shell = solid("cartridge", [[(x, y, z) for x, z in outline] for y in (-t / 2, t / 2)], m["cart"])
    bevel(shell, 1.5, segments=2)
    lw, lh, from_top = c["label"]
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new("UVMap")
    z1 = h - from_top
    corners = [(-lw / 2, z1 - lh), (lw / 2, z1 - lh), (lw / 2, z1), (-lw / 2, z1)]       # wound to face -y
    face = bm.faces.new([bm.verts.new((x, -t / 2 - 0.2, z)) for x, z in corners])
    uv = atlas_uv(L.REGIONS["label"], lw, lh)
    for loop, (x, z) in zip(face.loops, corners):
        loop[layer].uv = uv(x + lw / 2, z1 - z)
    label = new_object("label", bm, m["print"])
    parts = [shell, label]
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
    edge = [n - 1, 0, 1]                              # the front edge's stations: the corners' ends and the middle
    b = Mesh("receiver")
    loft(b, sections, lambda k, i, j: ("case", None), skip={(face_ring, n - 1), (face_ring, 0)})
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
    if f < 12 or f >= 210:
        cart = Pose(scale=HIDDEN)
    elif f < 22:
        cart = Pose(z=above + 12.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 12, 22)))
    elif f < 40:
        t = smooth(phase(f, 22, 40))
        cart = Pose(z=above + 12.0 * (1 - t), spin=360.0 * t)
    elif f < 176:
        t = ease_in(phase(f, 40, 54))
        settle = 2.0 * math.exp(-(f - 54) / 3.0) * abs(math.sin(math.pi * (f - 54) / 5.0)) if f >= 54 else 0.0
        cart = Pose(z=above * (1 - t) + settle)
    elif f < 194:
        cart = Pose(z=30.0 * back_out(phase(f, 178, 186), 1.8))
    else:
        t = ease_in(phase(f, 194, 210))
        cart = Pose(z=30.0 + 70.0 * t, spin=-180.0 * t, scale=max(HIDDEN, 1 - ease_in(phase(f, 202, 210))))

    # The flaps swing down as the cartridge comes, and shut once it's gone.
    swing = FLAP_OPEN * smooth(phase(f, 38, 44)) * (1 - smooth(phase(f, 198, 206)))
    poses = {"cartridge": cart, "flap_front": Pose(pitch=-swing), "flap_back": Pose(pitch=swing)}
    poses["power"] = power_pose(smooth(phase(f, 60, 64)) * (1 - smooth(phase(f, 168, 172))))
    poses["power_light"] = Pose() if 64 <= f < 170 else Pose(scale=HIDDEN)
    poses["eject"] = Pose(z=-2.2 * tap(f, 176))
    taking = 72 <= f < 160 and (f // 4) % 3 != 2                # the receiver's ACCESS light, taking a broadcast
    poses["access_light"] = Pose() if taking else Pose(scale=HIDDEN)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, kind, out = os.path.abspath(args[0]), args[1], os.path.abspath(args[2])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed = bpy.data.images.load(os.path.join(images, f"{kind}_print.png"))
    k = L.KINDS[kind]
    colours = dict(case=k["case"], print="#FFFFFF", dark=L.COLOURS["dark"], cart=L.COLOURS["cart"])
    m = {n: material(n, colours[n], r, printed if n == "print" else None) for n, r in ROUGHNESS.items()}

    console = body(m)
    lit, lit_at = light(m)
    seat = Vector((0.0, sum(L.SLOT["y"]) / 2, L.SLOT_TOP - L.CART["inserted"] + L.CART["height"] / 2))
    parts = {"power": (knob(m), Vector()), "eject": (eject(m), Vector()), "power_light": (lit, lit_at),
             "cartridge": (cartridge(m, pack=kind == "satellaview"), seat)}
    parts.update(flaps(m))
    if kind == "satellaview":                        # the Super Famicom stands on the receiver, its step on the rim
        lift = Vector((0.0, 0.0, L.RECEIVER["height"] - L.SIDE_LOWER[L.LOWER_RINGS.index("step_in")][1]))
        console.data.transform(Matrix.Translation(lift))
        parts = {name: (obj, where + lift) for name, (obj, where) in parts.items()}
        under, access, access_at = receiver(m)
        console = smoothed(join([console, under], "satellaview"))
        parts["access_light"] = (access, access_at)
    finish(kind, console, parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, f"Super Nintendo ({kind})")


if __name__ == "__main__":
    main()
