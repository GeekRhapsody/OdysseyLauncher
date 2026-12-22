"""The console theme's Nintendo 64 system model (godot/themes/console/models/systems/n64.glb): the console and its
controller, plugged into its first port.

Built in Blender from n64_layout.py's measurements, whose docstring says what the console's shapes are and how they were
measured. The case is walls round its plan (the lower shell, the seam, the upper shell and its rounded edge) under a top
that is one curved sheet (relief.py): the dome with its lip and the cliff down to the vents, the creases and the valley
between them, the vents' slits, the cartridge slot and POWER's and RESET's dishes pressed into it. The two pods stand
round its front corners; the ports' rings and the window stand on its front; the back is a sheet of its own, with the
power supply's bay and the A/V socket's. The controller is n64_pad.py's. The printing is two textures (n64_print.py's),
projected from above onto the tops and from in front onto the window. The launcher draws no shadows, so what the hollows
would hold is baked into the vertex colours (relief.shade).

A node tree: a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer, the
top tipped up; then the model spec's fit: standing on y = 0, centred, the largest side 1 m) holding the set; the set
holding the cartridge (waiting in the slot, shrunk to nothing), the slot's two dust flaps (each on its hinge), POWER's
knob, RESET, the power light (shrunk to nothing), and the controller's stick, A, B and START.

The `focused` clip (8 s, looping) plays a game: the cartridge drops into the slot, the flaps swinging down out of its
way; POWER slides on and the light comes on; the stick swings round and A, B and START are pressed; RESET goes in.
Then POWER slides off, and the cartridge comes out and goes, the flaps swinging shut.

Three materials (case, media, glass) and two 1024² textures, within the system model budget. Run from the repo root:

    python tools/console-models/n64_print.py artifacts/n64
    blender -b --factory-startup --python tools/console-models/n64.py -- artifacts/n64 godot/themes/console/models/systems/n64.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n64_layout as L  # noqa: E402
import n64_pad  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, box, join, material, new_object  # noqa: E402
from relief import Sheet, crisp, distance, inside, lathe, shade, strip  # noqa: E402
from saturn import inset, smooth_outline  # noqa: E402

TILT_YAW = -22.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 43.0    # degrees about the horizontal: the top tips up towards the viewer
ROUGHNESS = dict(case=0.55, media=0.5, glass=0.2)

PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
MEDIA = Atlas(L.ATLAS, L.MEDIA)
TOP = PRINT.uv("top", L.WIDTH, L.DEPTH)


def top_uv(co):
    return TOP(co.x + L.WIDTH / 2, L.DEPTH - co.y)


def between(a, b, count):
    """count points from a to b, both ends included."""
    return [tuple(p + (q - p) * k / (count - 1) for p, q in zip(a, b)) for k in range(count)]


def arc(cx, cy, r, a0, a1, count):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / (count - 1))),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / (count - 1)))) for k in range(count)]


def materials(images):
    """The card's materials: the case's and the controller's textures, and the window's gloss."""
    atlases = {n: bpy.data.images.load(os.path.join(images, f"n64_{n}.png")) for n in ("print", "media")}
    return {name: material(name, L.COLOURS["print"], r, atlases["print" if name == "case" else "media"])
            for name, r in ROUGHNESS.items()}


# ---- The walls -------------------------------------------------------------------------------------------------------

def plan(up):
    """The walls' plan, anticlockwise from above from the back's left end of its flat; up: 0 at the seam to 1 at the
    top's edge. The same points either way, so the two make a wall."""
    front, back, right = 24.0, 17.0, L.side_x
    half0, half1 = right(38.0, up), right(174.0, up)
    fx = half0 - front
    fy = L.front_y(fx, up)
    flat = half1 - back
    left_back = arc(-flat, L.back_y(flat) - back, back, 90.0, 180.0, 10)
    left = between((-half1, 174.0), (-half0, fy + front), 16)
    left_front = arc(-fx, fy + front, front, 180.0, 270.0, 9)
    xs = [-fx + 2 * fx * k / 40 for k in range(1, 40)]
    points = left_back + left[1:-1] + left_front + [(x, L.front_y(x, up)) for x in xs]
    points += [(-x, y) for x, y in left_front[::-1] + left[1:-1][::-1] + left_back[::-1]]
    cross = [-L.CREASE_X + 2 * L.CREASE_X * k / 14 for k in range(15)]
    return points + [(x, L.back_y(x)) for x in cross[::-1]]


def surface(x, y):
    """The top's height at a point: the panel's between the creases, else the outer sheet's."""
    return L.panel_z(x, y) if y > 112.0 and abs(x) < L.crease_x(y) + 0.01 else L.top_z(x, y)


def ring(points, z):
    return [(x, y, z) for x, y in points]


def walls(m):
    """The case's sides, from its underside to where the top begins, open at the back where back() goes; its last row."""
    mat, low, high = m["case"], plan(0.0), plan(1.0)
    s0, s1 = L.SEAM

    def back_panel(i):
        (x0, y0), (x1, _) = low[i], low[(i + 1) % len(low)]
        return y0 > 185.0 and max(abs(x0), abs(x1)) < 97.0
    under = strip("lower", [ring(inset(low, 14.0), L.BOTTOM), ring(inset(low, 3.0), L.BOTTOM),
                            ring(inset(low, 2.1), L.BOTTOM + 1.0), ring(inset(low, 0.2), s0)], mat, closed=True,
                  keep=lambda r, i: not (r == 2 and back_panel(i)))
    seam = strip("seam", [ring(inset(low, 0.2), s0), ring(inset(low, 1.0), s0), ring(inset(low, 1.0), s1),
                          ring(low, s1)], mat, closed=True, keep=lambda r, i: not back_panel(i))
    rows = [ring(low, s1), ring(wall_at(0.75), L.WAIST)]
    for k in range(6):
        a = math.radians(18.0 * k)
        around = inset(high, L.ROUND * (1 - math.cos(a)))
        rows.append([(x, y, surface(*q) - L.ROUND * (1 - math.sin(a))) for (x, y), q in zip(around, high)])
    upper = strip("upper", rows, mat, closed=True, keep=lambda r, i: not (r == 0 and back_panel(i)))
    floor = Sheet()
    foot = inset(low, 14.0)
    floor.line(foot, [L.BOTTOM] * len(foot), closed=True)
    base = floor.build("base", lambda x, y: inside(foot, x, y), mat, flip=True)
    for part, tone in ((under, "lower"), (base, "lower"), (seam, "line"), (upper, "case")):
        coloured(part, mat, PRINT, tone)
    return [under, base, seam, upper], rows[-1]


# ---- The top ---------------------------------------------------------------------------------------------------------

def foot_y(x):
    return L.curve_at(L.FOOT, abs(x))


def slits():
    """The vents' slits in the plan, each clipped by the cliff's foot: its outline, anticlockwise."""
    out, v = [], L.VENTS
    for k in range(v["count"]):
        x = (k - v["count"] // 2) * v["pitch"]
        x0, x1 = (max(-49.7, min(49.7, x + s * v["half"])) for s in (-1, 1))
        y0, y1 = foot_y(x0) + 0.7, foot_y(x1) + 0.7
        back = v["back"] - 0.4
        if max(back - y0, back - y1) > 1.0:
            out.append(between((x0, back), (x0, min(y0, back - 0.6)), 4)
                       + between((x1, min(y1, back - 0.6)), (x1, back), 4))
    return out


def mouth():
    """The cartridge slot's rim at the surface and its opening below it, each anticlockwise from above: straight at the
    back, its front corners round."""
    s, right = L.SLOT, []
    for x, y in ((58.6, s["back"]), (61.2, s["back"] - 1.4), (62.0, 146.0), (60.6, 138.0), (57.4, 131.0), (52.0, 127.2),
                 (47.0, s["front"])):
        right.append((x, y))
    right = right[:2] + smooth_open(right[2:], 3)
    rim = [(-x, y) for x, y in right] + right[::-1]
    lower = [(58.2, s["inner"]), (58.6, 144.8), (58.6, 142.0), (57.8, 136.4), (55.4, 131.2), (51.2, 127.9),
             (47.0, s["front"] + 0.4)]
    lower = lower[:2] + smooth_open(lower[2:], 3)
    return rim, [(-x, y) for x, y in lower] + lower[::-1]


def well(spec):
    """POWER's or RESET's dish: its rim on the surface, its side half way down and its hole's edge, each (points, heights)."""
    (cx, cy), (w, d), (dw, y0, y1) = spec["at"], spec["hole"], spec["dish"]
    rim = rounded(cx, (y0 + y1) / 2, dw, y1 - y0, dw / 2 - 0.05, 9)
    hole = rounded(cx, cy, w, d, w / 2 - 0.05, 9)
    deep = [L.top_z(x, y) - 1.0 - 2.4 * L.ease((y - cy + 4.0) / (d / 2)) for x, y in hole]
    middle = [((ax + bx) / 2, (ay + by) / 2) for (ax, ay), (bx, by) in zip(rim, hole)]
    half = [L.top_z(x, y) * 0.62 + (z + L.top_z(x, y) - L.top_z(*h)) * 0.38 for (x, y), z, h in zip(middle, deep, hole)]
    return (rim, [L.top_z(x, y) for x, y in rim]), (middle, half), (hole, deep)


def lid_lines(sheet):
    """The gap round the memory expansion's lid, and the notch its catch is in."""
    x, (y0, y1), r = L.LID["x"], L.LID["y"], L.LID["r"]
    for d, drop in ((0.0, 0.0), (0.45, 0.9), (0.9, 0.0)):
        sheet.line(rounded(0.0, (y0 + y1) / 2, 2 * (x - d), y1 - y0 - 2 * d, r - d, 5),
                   lambda a, b, drop=drop: L.top_z(a, b) - drop, closed=True)
    lx, l0, l1 = L.LID["latch"]
    for d, drop in ((0.0, 0.0), (0.5, 1.7)):
        sheet.line(rounded(0.0, (l0 + l1 - 1.4) / 2, 2 * (lx - d), l1 - 1.4 - l0 - 2 * d, 1.2, 2),
                   lambda a, b, drop=drop: L.top_z(a, b) - drop, closed=True)


def cliff(sheet, crease):
    """The dome's lip, the cliff under it and its foot, and the creases on to the back's edge."""
    sheet.line(crease, lambda x, y: L.top_z(x, y) - (0.5 if y < 100.0 else 0.0))
    front = [L.curve_at(L.FOOT, 50.2 * k / 14) for k in range(15)]
    foot = [(50.2 * k / 14, y) for k, y in enumerate(front)]
    lip = smooth_path(L.LIP[:7], 15)
    for t, fall in ((0.3, 0.12), (0.62, 0.5), (1.0, 1.0)):
        line = []
        for (ax, ay), (bx, by) in zip(lip, foot):
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            z0, z1 = L.top_z(ax, ay) - 0.5, L.panel_z(bx, by)
            line.append((x, y, z0 + (z1 - z0) * fall))
        line = [(-x, y, z) for x, y, z in line[:0:-1]] + line
        sheet.line([(x, y) for x, y, _ in line], [z for _, _, z in line])


def smooth_path(points, count):
    """count points along a path, spread by the first point's x (the lip's and the foot's points then match)."""
    steps = [k / (count - 1) for k in range(count)]
    lengths = [0.0]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    xs, ys = ([(s, p[i]) for s, p in zip(lengths, points)] for i in (0, 1))
    return [(L.curve_at(xs, t * lengths[-1]), L.curve_at(ys, t * lengths[-1])) for t in steps]


def crease_line(edge):
    """The lip and the creases as one line, from the back's left corner of the panel round to its right one."""
    right = smooth_path(L.LIP[:7], 15) + [p for p in L.LIP[7:]]
    ends = [min(edge, key=lambda p, s=s: math.dist(p[:2], (s * L.CREASE_X, L.back_y(L.CREASE_X))))[:2] for s in (-1, 1)]
    return [ends[0]] + [(-x, y) for x, y in right[:0:-1]] + right + [ends[1]]


def tie(sheet, around, start, count):
    """Ends the crease line, count points from start, on the edge's own points."""
    ends = (start, start + count - 1)
    place = {k: around.index(tuple(sheet.points[k])) for k in ends}
    sheet.edges = [(place.get(a, a), place.get(b, b)) for a, b in sheet.edges]
    drop_points(sheet, set(ends))


def openings(sheet):
    """What is pressed into the top (the vents, the slot, the two dishes): their lines; and each hole's edge, as (points,
    heights, its bottom, its walls' tone, its floor's), and the rims nothing else is to be put inside."""
    holes = []
    for slit in slits():
        holes.append((slit, [L.panel_z(x, y) for x, y in slit], 50.0, "vent", "vent"))
    rim, opening = mouth()
    sunk = [L.SLOT["z"] if y > 128.5 else L.panel_z(x, y) - 1.0 for x, y in opening]
    for points, heights, *_ in holes:
        sheet.line(points, heights, closed=True)
    sheet.line(rim, L.panel_z, closed=True)
    sheet.line(opening, sunk, closed=True)
    holes.append((opening, sunk, L.SLOT["bottom"], "inside", "black"))
    rims = [rim]
    for spec in (L.POWER, L.RESET):
        lines = well(spec)
        for points, heights in lines:
            sheet.line(points, heights, closed=True)
        rims.append(lines[0][0])
        holes.append((*lines[-1], min(lines[-1][1]) - 3.0, "line", "line"))
    return holes, rims


def top(m, edge):
    """The top: the curved sheet inside its rounded edge, with everything pressed into it; the holes' walls."""
    mat, around = m["case"], [(x, y) for x, y, _ in edge]
    crease = crease_line(edge)
    sheet = Sheet()
    sheet.line(around, [z for _, _, z in edge], closed=True)
    start = len(sheet.points)
    cliff(sheet, crease)
    tie(sheet, around, start, len(crease))
    lid_lines(sheet)
    holes, rims = openings(sheet)
    vents = [(-52.0, 112.0)] + [p for p in crease[1:-1] if p[1] < 110.0] + [(52.0, 112.0)]
    sheet.fill(lambda x, y: inside(around, x, y) and not any(inside(r, x, y) for r in rims + [vents]), surface, 5.0)
    part = sheet.build("top", lambda x, y: inside(around, x, y) and not any(inside(h[0], x, y) for h in holes), mat)
    paint(part, mat, top_uv, lambda c, n, kind: True)
    parts = [part]
    for hole in holes:
        parts += pit(mat, *hole)
    return parts, crease


def drop_points(sheet, gone):
    """Takes points out of a sheet, its edges renumbered."""
    kept = [k for k in range(len(sheet.points)) if k not in gone]
    number = {old: new for new, old in enumerate(kept)}
    sheet.points, sheet.heights = [sheet.points[k] for k in kept], [sheet.heights[k] for k in kept]
    sheet.edges = [(number[a], number[b]) for a, b in sheet.edges]


def pit(mat, outline, heights, bottom, wall_tone, floor_tone):
    """Down a hole: its walls, seen from inside, and its floor."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1])) < 0:
        outline, heights = outline[::-1], heights[::-1]
    rows = [[(x, y, bottom) for x, y in reversed(outline)],
            [(x, y, z) for (x, y), z in reversed(list(zip(outline, heights)))]]
    wall = strip("pit", rows, mat, closed=True)
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((x, y, bottom)) for x, y in outline])
    floor = new_object("pit_floor", bm, mat)
    return [coloured(wall, mat, PRINT, wall_tone), coloured(floor, mat, PRINT, floor_tone)]


# ---- What stands on the case -----------------------------------------------------------------------------------------

def pod_outline(side):
    """A pod's outline, anticlockwise from above, and the part of it that is its outer edge."""
    edge = smooth_open(L.POD["edge"], 3)
    whole = edge + L.POD["inner"]
    return (whole, edge) if side > 0 else ([(-x, y) for x, y in whole[::-1]], [(-x, y) for x, y in edge[::-1]])


def smooth_open(points, per):
    """An open path through points, smoothed."""
    return [p[:2] for p in curve([(x, y, 0.0) for x, y in points], n=per)]


def wall_at(up):
    """The walls' plan part of the way from the seam to the top's edge."""
    return [tuple(a + (b - a) * up for a, b in zip(p, q)) for p, q in zip(plan(0.0), plan(1.0))]


def runs(points, gap):
    """Points as unbroken lines, split where two are more than gap apart."""
    out = [[]]
    for p in points:
        if out[-1] and math.dist(out[-1][-1], p) > gap:
            out.append([])
        out[-1].append(p)
    return [run for run in out if len(run) > 1]


def pod(mat, side, top_z=None, floor=None, bottom_in=2.0):
    """A pod: its walls with the seam's groove, its top sweeping up to the wall. For the 64DD's: top_z, a flat top."""
    around, edge = pod_outline(side)
    lines = list(zip(edge, edge[1:]))
    flat = L.POD["top"] if top_z is None else top_z
    floor = L.POD["groove"][1] if floor is None else floor
    s0, s1 = L.SEAM
    if top_z is not None:
        s0 = floor + (top_z - floor) * 0.45
        s1 = s0 + 0.8

    def height(x, y):
        return flat + (L.POD["rise"] * L.ease((distance(lines, x, y) - 0.8) / 10.0) if top_z is None else 0.0)
    rows = [ring(inset(around, bottom_in + 0.8), floor), ring(inset(around, bottom_in), floor + 0.8),
            ring(inset(around, 0.2), s0), ring(inset(around, 0.9), s0), ring(inset(around, 0.9), s1), ring(around, s1),
            ring(around, flat - 1.8), ring(inset(around, 0.25), flat - 0.9), ring(inset(around, 0.8), flat - 0.25),
            ring(inset(around, 1.7), flat)]
    wall = strip("pod", rows, mat, closed=True)
    coloured(wall, mat, PRINT, "case")
    paint(wall, mat, PRINT.swatch("line"), lambda c, n, kind: s0 - 0.01 < c.z < s1 + 0.01)
    paint(wall, mat, PRINT.swatch("lower"), lambda c, n, kind: c.z < s0 - 0.01)
    rim = [(x, y) for x, y, _ in rows[-1]]
    sheet = Sheet()
    sheet.line(rim, [flat] * len(rim), closed=True)
    case = wall_at(0.4)                                    # the case's wall, where it stands on the pod
    clear = inset(rim, 0.7)
    for out in (0.9, 3.2):                                 # what is under the case is black: this keeps that to itself
        line = [p for p in inset(case, -out) if inside(clear, *p) and p[1] < 110.0]
        for run in runs(line, 12.0):
            sheet.line(run, height)
    sheet.fill(lambda x, y: inside(rim, x, y) and not inside(case, x, y), height, 4.0)
    cap = coloured(sheet.build("pod_top", lambda x, y: inside(rim, x, y), mat), mat, PRINT, "case")
    under = Sheet()
    foot = [(x, y) for x, y, _ in rows[0]]
    under.line(foot, [floor] * len(foot), closed=True)
    below = coloured(under.build("pod_under", lambda x, y: inside(foot, x, y), mat, flip=True), mat, PRINT, "lower")
    return [wall, cap, below]


def feet(mat):
    """The pods' round black feet, and the two domes under the back's corners."""
    x, y, r = L.POD["foot"]
    g0, g1 = L.POD["groove"]
    out = []
    for s in (-1, 1):
        foot = lathe("foot", [(0.4, 0.4), (r - 9.0, 0.4), (r - 8.4, 0.0), (r - 1.0, 0.0), (r - 0.2, 0.9), (r, g0 - 0.6), (r - 0.4, g0), (r - 1.6, g0),
                              (r - 1.6, g1 + 0.6)], mat, 40)
        foot.data.transform(Matrix.Translation((s * x, y, 0.0)))
        (dx, dy), dr = L.DOMES["at"], L.DOMES["r"]
        dome = lathe("dome", [(0.4, 0.0), (4.0, 0.0), (dr * 0.55, 0.9), (dr * 0.85, 4.0), (dr, L.BOTTOM + 0.2)], mat, 24)
        dome.data.transform(Matrix.Translation((s * dx, dy, 0.0)))
        out += [coloured(foot, mat, PRINT, "foot"), coloured(dome, mat, PRINT, "lower")]
    return out


def on_front(x, z, out):
    """A point standing out from the front wall."""
    return (x, L.front_y(x, L.ease((z - L.SEAM[1]) / 30.0)) - out, z)


def socket(half, high, low, count=23):
    """A port's outline about its middle, (x, z): round at the top, flat at the bottom, its lower corners rounded."""
    a0 = math.degrees(math.asin(low / half)) if low < half else 90.0
    side = half * math.cos(math.radians(a0))
    turns = [math.radians(-a0 * 0.7 + (180.0 + 1.4 * a0) * k / (count - 1)) for k in range(count)]
    over = [(half * math.cos(a), (high if a > 0 else half) * math.sin(a)) for a in turns]
    return over + [(-side + 0.9, -low), (side - 0.9, -low)]


def port(mat, x, number):
    """A controller port: its ring, the socket sunk in it with the three holes, and its number in dots."""
    r, z, out = L.PORTS["r"], L.PORTS["z"], L.PORTS["proud"]

    def place(a, b, depth):
        return on_front(x + a, z + b, 0.0)[0], L.front_y(x, 0.0) - depth, z + b

    def flat(points, depth):
        return [place(a, b, depth) for a, b in points]
    circle = [(r * math.cos(2 * math.pi * k / 32), r * math.sin(2 * math.pi * k / 32)) for k in range(32)]

    def grown(d):
        return [(a * (r + d) / r, b * (r + d) / r) for a, b in circle]
    gap = strip("port_gap", [flat(grown(0.7), 0.25), flat(grown(-0.4), 0.25)][::-1], mat,
                closed=True)
    side = strip("port_side", [flat(grown(-0.05), -0.5), flat(circle, out - 0.7), flat(grown(-0.25), out - 0.2),
                               flat(grown(-0.8), out)][::-1], mat, closed=True)
    hole, core = socket(8.6, 7.6, 5.0), socket(6.7, 5.6, 3.5)
    face, inner = [p for p in grown(-0.8)], inset(hole, -0.7)
    sheet = Sheet()
    sheet.line(face, [out] * len(face), closed=True)
    sheet.line(inner, [out] * len(inner), closed=True)
    sheet.line(hole, [out - 0.7] * len(hole), closed=True)
    front = sheet.build("port_face", lambda a, b: inside(face, a, b) and not inside(hole, a, b), mat, place)
    floor = Sheet()
    floor.line(hole, [0.3] * len(hole), closed=True)
    pan = floor.build("port_pan", lambda a, b: inside(hole, a, b), mat, place)
    wall = strip("port_wall", [flat(hole, 0.3), flat(hole, out - 0.7)], mat, closed=True)
    plug = strip("port_core", [flat(core, 0.3), flat(core, out - 0.9), flat(inset(core, 0.3), out - 0.6)][::-1], mat,
                 closed=True)
    tip = Sheet()
    end = inset(core, 0.3)
    tip.line(end, [out - 0.6] * len(end), closed=True)
    cap = tip.build("port_tip", lambda a, b: inside(end, a, b), mat, place)
    spots = [((a, -0.6), 1.35, out - 0.5) for a in (-4.1, 0.0, 4.1)]
    spots += [((2.7 * (k - (number - 1) / 2), -8.1), 0.62, out + 0.08) for k in range(number)]
    marks = []
    for (a, b), size, depth in spots:
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(place(a + size * math.cos(t), b + size * math.sin(t), depth))
                      for t in (2 * math.pi * k / 12 for k in range(12))])
        marks.append(coloured(new_object("port_mark", bm, mat), mat, PRINT, "hole" if size > 1.0 else "line"))
    for part, tone in ((gap, "black"), (side, "ring"), (front, "ring"), (pan, "black"), (wall, "black"), (plug, "ring"),
                       (cap, "ring")):
        coloured(part, mat, PRINT, tone)
    return [gap, side, front, pan, wall, plug, cap] + marks


def window(m):
    """The black window, a little proud of the front, NINTENDO 64 and the cube N in it."""
    mat, glass = m["case"], m["glass"]
    shape = smooth_outline(L.WINDOW, per=3)

    def place(x, z, out):
        return on_front(x, z, out)
    sheet = Sheet()
    sheet.line(shape, [0.35] * len(shape), closed=True)
    sheet.fill(lambda x, z: inside(shape, x, z), lambda x, z: 0.55, 7.0)
    face = sheet.build("window", lambda x, z: inside(shape, x, z), glass, place)
    x0, x1, z0, z1 = L.WINDOW_VIEW
    view = MEDIA.uv("window", x1 - x0, z1 - z0)
    paint(face, glass, lambda co: view(co.x - x0, z1 - co.z), lambda c, n, kind: True)
    rim = strip("window_rim", [[place(x, z, -0.3) for x, z in inset(shape, -0.7)],
                               [place(x, z, 0.12) for x, z in inset(shape, -0.5)],
                               [place(x, z, 0.35) for x, z in shape]], mat, closed=True)
    rim.data.flip_normals()
    return [face, coloured(rim, mat, PRINT, "line")]


def ellipse(at, size, out, tone, mat, count=24):
    (x, z), (w, h) = at, size
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(on_front(x + w / 2 * math.cos(2 * math.pi * k / count),
                                        z + h / 2 * math.sin(2 * math.pi * k / count), out)) for k in range(count)])
    return coloured(new_object("light", bm, mat), mat, PRINT, tone)


def front(m):
    """What stands on the front: the ports, the window, the power light (off)."""
    out = window(m)
    for k, x in enumerate(L.PORTS["x"]):
        out += port(m["case"], x, k + 1)
    at, (w, h) = L.LIGHT["at"], L.LIGHT["size"]
    return out + [ellipse(at, (w + 0.9, h + 0.9), 0.12, "line", m["case"]), ellipse(at, (w, h), 0.2, "unlit", m["case"])]


def side_vents(mat):
    """The slits low on either side."""
    out, (z0, z1), half = [], L.SIDE_VENTS["z"], L.SIDE_VENTS["half"]
    for s in (-1, 1):
        for y in L.SIDE_VENTS["y"]:
            def at(a, z):
                return (s * (L.side_x(a) - 2.1 * (L.SEAM[0] - z) / (L.SEAM[0] - L.BOTTOM - 1.0)), a, z)
            bm = bmesh.new()
            corners = [at(y - s * half, z0), at(y + s * half, z0), at(y + s * half, z1), at(y - s * half, z1)]
            bm.faces.new([bm.verts.new((x + s * 0.12, a, z)) for x, a, z in corners])
            out.append(coloured(new_object("side_vent", bm, mat), mat, PRINT, "vent"))
    return out


def back(m, low):
    """The back between its corners: a sheet with the seam's groove, open for the power supply's bay and the A/V socket's,
    and what is in them."""
    mat, (s0, s1), z0 = m["case"], L.SEAM, L.BOTTOM + 1.0
    ends = sorted(p for p in low if p[1] > 185.0 and abs(p[0]) < 97.0)
    flat, top_ = ends[-1][0], L.WAIST
    half = flat + 1.2                                      # lapped over the corners, so no gap shows
    half_top = half + 0.75 * (max(x for x, y in plan(1.0) if y > L.back_y(x) - 0.01) - flat)

    def y_at(x):
        return L.curve_at(ends, x)

    def place(x, z, out):
        lean = 2.1 * max(0.0, s0 - z) / (s0 - z0)
        return (x, y_at(x) - lean + out, z)
    sheet = Sheet()
    frame = between((half, z0), (-half, z0), 16) + [(-half, s0), (-half, s1)] + between((-half_top, top_), (half_top, top_), 16)
    frame += [(half, s1), (half, s0)]
    sheet.line(frame, [0.0] * len(frame), closed=True)
    holes, parts = [], []
    for x0, x1, a, b, deep in (L.BACK["bay"], L.BACK["out"]):
        hole = [(x1, a), (x0, a), (x0, b), (x1, b)]
        sheet.line(hole, [0.0] * 4, closed=True)
        holes.append(hole)
        near, far = [place(x, z, 0.0) for x, z in hole], [place(x, z, -deep) for x, z in hole]
        parts.append(coloured(strip("bay", [near, far], mat, closed=True), mat, PRINT, "inside"))
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(p) for p in far])
        parts.append(coloured(new_object("bay_end", bm, mat), mat, PRINT, "inside"))
    sheet.fill(lambda x, z: abs(x) < half_top - 1 and z0 + 1 < z < top_ - 1 and not any(inside(h, x, z) for h in holes),
               lambda x, z: 0.0, 9.0)
    face = sheet.build("back", lambda x, z: not any(inside(h, x, z) for h in holes), mat, place, flip=True)
    parts.append(coloured(face, mat, PRINT, "case"))
    solid_x = [(-half, L.BACK["bay"][0]), (L.BACK["bay"][1], L.BACK["out"][0]), (L.BACK["out"][1], half)]
    for x0, x1 in solid_x:                                 # the seam, between the openings
        points = between((x0, 0.0), (x1, 0.0), 4)
        line = strip("back_seam", [[place(x, z, 0.06) for x, _ in points] for z in (s1, s0)], mat)
        parts.append(coloured(line, mat, PRINT, "line"))
    return parts + sockets(mat)


def sockets(mat):
    """In the back's openings: the bay's ribs and its plug's pins, the A/V socket."""
    x0, x1, z0, _, deep = L.BACK["bay"]
    y1 = L.DEPTH - 6.0
    out = [box("rib", x - 0.5, x + 0.5, y1 - deep + 5.0, y1, z0 - 0.5, z0 + 5.0, mat)
           for x in (x0 + (x1 - x0) * k / 6 for k in range(1, 6))]
    out += [box("rib", x0, x1, y1 - y, y1 - y + 1.0, z0 - 0.5, z0 + 5.0, mat) for y in (12.0, 24.0)]
    for rib in out:
        coloured(rib, mat, PRINT, "lower")
    px0, px1, pz0, pz1 = L.BACK["plug"]
    back_ = L.back_y(px0) - deep
    out.append(coloured(box("plug_block", px0, px1, back_ - 1.0, back_ + 9.0, pz0, pz1, mat), mat, PRINT, "line"))
    for k in range(3):
        for z in (pz0 + 2.3, pz1 - 2.3):
            x = px0 + (px1 - px0) * (k + 0.5) / 3
            pin = box("pin", x - 1.5, x + 1.5, back_, back_ + 9.1, z - 1.5, z + 1.5, mat)
            out.append(coloured(pin, mat, PRINT, "black"))
    ax0, ax1, _, az1, adeep = L.BACK["out"]
    end = L.back_y(ax0) - adeep
    socket_ = box("av", ax0 + 9.0, ax1 - 5.0, end - 1.0, end + 3.0, az1 - 11.0, az1 - 2.0, mat)
    hole = box("av_hole", ax0 + 11.0, ax1 - 7.0, end, end + 3.1, az1 - 9.5, az1 - 3.5, mat)
    return out + [coloured(socket_, mat, PRINT, "line"), coloured(hole, mat, PRINT, "black")]


def latch(mat):
    """The lid's catch, in its notch."""
    lx, l0, l1 = L.LID["latch"]
    z = L.top_z(0.0, l0)
    tab = box("latch", -lx + 1.0, lx - 1.0, l0 + 1.4, l1 - 2.2, z - 2.5, z - 0.4, mat)
    bevel(tab, 0.5, segments=1)
    return [coloured(tab, mat, PRINT, "case")]


# ---- The moving parts ------------------------------------------------------------------------------------------------

def flaps(mat):
    """The slot's two dust flaps, each its origin on its hinge along the slot's front or back edge."""
    s, out = L.SLOT, {}
    _, opening = mouth()
    right = [(x - 0.4, y) for x, y in opening if x > 0]
    top_ = s["top"]
    side = L.curve_at(sorted((y, x) for x, y in right), s["seam"])
    ahead = sorted([(x, max(y, s["front"] + 0.7)) for x, y in right if y < s["seam"] - 0.5], key=lambda p: p[1])
    behind = sorted([(x, min(y, s["inner"] - 0.3)) for x, y in right if y > s["seam"] + 0.5], key=lambda p: p[1])
    for name, half, hinge_y, seam in (("flap_front", ahead + [(side, s["seam"] - 0.15)], s["front"], -1),
                                      ("flap_back", [(side, s["seam"] + 0.15)] + behind, s["inner"], 1)):
        outline = half + [(-x, y) for x, y in half[::-1]]
        flap = solid(name, [[(x, y, z) for x, y in outline] for z in (top_ - 1.4, top_ - 0.3)]
                     + [[(x, y, top_) for x, y in inset(outline, 0.4)]], mat)
        lines = [box("ridge", c - 0.35, c + 0.35, min(y for _, y in half) + 1.0, max(y for _, y in half) - 0.4, top_ - 0.4,
                     top_ + 0.25, mat) for c in (-s["cross"], s["cross"])]
        lines.append(box("ridge", -side + 1.0, side - 1.0, s["seam"] + seam * 0.9 - 0.3, s["seam"] + seam * 0.9 + 0.3,
                         top_ - 0.4, top_ + 0.25, mat))
        flap = coloured(join([flap] + lines, name), mat, PRINT, "flap")
        hinge = Vector((0.0, hinge_y, top_ - 0.6))
        flap.data.transform(Matrix.Translation(-hinge))
        out[name] = (flap, hinge)
    return out


def key_top(name, spec, at_y, height, mat):
    """A key filling most of a well: a rounded skirt under a sheet, height(x, y) over the case about the key's middle."""
    cx = spec["at"][0]
    w, d = spec["knob"]
    base = L.top_z(cx, at_y)
    shape = rounded(0.0, 0.0, w, d, w / 2 - 0.05, 9)

    def z(x, y):
        return L.top_z(cx + x, at_y + y) - base + height(x, y)
    edge = inset(shape, 0.8)
    rows = [ring(shape, -5.0), [(x, y, z(x, y) - 0.8) for x, y in shape],
            [(x, y, z(x, y) - 0.2) for x, y in inset(shape, 0.25)], [(x, y, z(x, y)) for x, y in edge]]
    skirt = coloured(strip(name, rows, mat, closed=True), mat, PRINT, "knob")
    sheet = Sheet()
    sheet.line(edge, z, closed=True)
    sheet.fill(lambda x, y: inside(edge, x, y), z, 2.1)
    face = sheet.build(name + "_top", lambda x, y: inside(edge, x, y), mat)
    paint(face, mat, lambda co: top_uv(Vector((co.x + cx, co.y + at_y, 0.0))), lambda c, n, kind: True)
    return join([skirt, face], name), Vector((cx, at_y, base))


def power_shape(x, y):
    """POWER's knob over the case: nearly flat in front, a thumb ridge across its middle that rises like a wave, a
    hollow behind it."""
    across = 1 - (x / 9.4) ** 2
    y += 1.6 - 1.4 * (x / 8.0) ** 2                       # the ridge bows
    rise = 4.4 * L.ease((y + 5.0) / 6.4) if y < 1.4 else 4.4 - 4.6 * L.ease((y - 1.4) / 4.0)
    return 0.5 + rise * across


def reset_shape(x, y):
    """RESET over the case: crowned, falling away at its back."""
    return 0.9 + 0.9 * (1 - (x / 8.0) ** 2) - 2.2 * L.ease((y - 3.0) / 11.0)


def keys(mat):
    """POWER (resting at OFF, the front of its well), RESET, and the power light's glow."""
    at = on_front(*L.LIGHT["at"], 0.3)
    glow = ellipse(L.LIGHT["at"], L.LIGHT["size"], 0.3, "lit", mat)
    glow.data.transform(Matrix.Translation(-Vector(at)))
    return {"power": key_top("power", L.POWER, L.POWER["at"][1] - L.POWER["travel"] / 2, power_shape, mat),
            "reset": key_top("reset", L.RESET, L.RESET["at"][1], reset_shape, mat), "light": (glow, Vector(at))}


def cartridge(m):
    """The cartridge, its bottom's middle at its origin, its label (-y) to the front: its arched top, its two shoulders set
    back a little from its middle, the label."""
    (w, t, h), (lw, lh), rise = L.CART["size"], L.CART["label"], L.CART["arch"]

    def slab(name, x0, x1, thick):
        high = [(x0 + (x1 - x0) * k / 10, h + rise * (1 - (2 * (x0 + (x1 - x0) * k / 10) / w) ** 2)) for k in range(11)]
        outline = [(x0, 0.0), (x1, 0.0)] + high[::-1]
        part = solid(name, [[(x, y, z) for x, z in outline] for y in (-thick / 2, thick / 2)], m["case"])
        bevel(part, 1.4, segments=2)
        return part
    middle = lw / 2 + 5.0
    parts = [slab("cartridge", -middle, middle, t), slab("left", -w / 2, -middle + 0.5, t - 1.6),
             slab("right", middle - 0.5, w / 2, t - 1.6)]
    for part in parts:
        coloured(part, m["case"], PRINT, "cart")
    z0, z1 = h + 2.6 - lh, h + 2.6
    bm = bmesh.new()
    corners = [(-lw / 2, z0), (lw / 2, z0), (lw / 2, z1), (-lw / 2, z1)]
    bm.faces.new([bm.verts.new((x, -t / 2 - 0.12, z)) for x, z in corners])
    sticker = new_object("label", bm, m["media"])
    view = MEDIA.uv("label", lw, lh)
    paint(sticker, m["media"], lambda co: view(co.x + lw / 2, z1 - co.z), lambda c, n, kind: True)
    return join(parts + [sticker], "cartridge")


# ---- The whole console -----------------------------------------------------------------------------------------------

def weld(obj):
    """Joins the case's walls to its top where they meet, so the rounded edge shades as one."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def console(m, stands=True):
    """The console's own set, smoothed and shaded: the case, what stands on it and what is in its openings; stands: on
    its feet, not on a 64DD, which hides them."""
    mat = m["case"]
    sides, edge = walls(m)
    tops, crease = top(m, edge)
    behind = [line for line in zip(crease, crease[1:]) if min(y for _, y in line) > 100.0]
    case = crisp(smoothed(weld(join(sides + tops, "case")), 38.0), behind, 50.0)
    pods = [smoothed(weld(join(pod(mat, s), "pod")), 38.0) for s in (-1, 1)]
    rest = [smoothed(p) for p in (feet(mat) if stands else []) + back(m, plan(0.0)) + side_vents(mat) + latch(mat)]
    fittings = [smoothed(p) for p in front(m)]
    shell = [case] + pods + rest
    shade(shell, shell, reach=26.0, ground=0.0)
    shade(fittings, shell + fittings, reach=5.0, strength=0.5)
    return shell + fittings


def moving(m):
    """The console's moving parts, by name, each with its place."""
    parts = dict(flaps(m["case"]), **keys(m["case"]))
    for part, _ in parts.values():
        smoothed(part, 38.0)
    keys_ = [parts[name][0] for name in ("power", "reset")]
    for key_ in keys_:                                     # the hollow behind POWER's ridge
        shade([key_], [key_], reach=7.0, strength=0.8)
    return parts


def cable(mat, points, r=2.4):
    """The controller's cable: a tube along a smooth path through points."""
    path = [Vector(p) for p in curve(points, n=7)]
    bm = bmesh.new()
    rings, normal = [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(path):
        tangent = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        normal = (normal - tangent * normal.dot(tangent)).normalized()
        binormal = tangent.cross(normal)
        rings.append([bm.verts.new(p + (normal * math.cos(a) + binormal * math.sin(a)) * r)
                      for a in [2 * math.pi * j / 8 for j in range(8)]])
    for a, b in zip(rings, rings[1:]):
        for j in range(8):
            bm.faces.new([a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return coloured(new_object("cable", bm, mat), mat, PRINT, "cable")


def lead(m, start, way, path=L.PAD["lead"], up=0.0):
    """The plug in the first port and the cable to it from the controller, along path; up: how high the console stands."""
    x, mat = L.PORTS["x"][0], m["case"]
    port_at = Vector((x, L.front_y(x) - L.PORTS["proud"], L.PORTS["z"] + up))
    tones = [lambda o, tone=tone: coloured(o, mat, PRINT, tone) for tone in ("plug", "nose", "cable")]
    plug, end, out = plugs.place(*plugs.n64(*tones), mat, port_at, (0.0, -1.0, 0.0))
    path = [start, start + way * 9.0] + [Vector(p) for p in path]
    path += [end + out * 12.0, end]
    parts = [smoothed(p) for p in plug] + [smoothed(cable(mat, path))]
    shade(parts, parts, strength=0.0)
    return parts


# ---- The focused clip ------------------------------------------------------------------------------------------------

def appear(f, f0, f1):
    return HIDDEN + (1 - HIDDEN) * back_out(phase(f, f0, f1)) if f >= f0 else HIDDEN


def tap(f, f0, hold=2):
    """A press at f0: down in two frames, held, back up in three."""
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


PRESSES = dict(a=(78, 96, 104, 140), b=(118, 124), start=(60, 168), reset=(176,))


def playing(f, presses, swing, flick):
    """The controller's parts at a frame: the stick swings round twice over `swing`, then flicks; the buttons go down."""
    t = phase(f, *swing)
    lean = 16.0 * math.sin(math.pi * t) + 12.0 * math.sin(math.pi * phase(f, *flick))
    angle = 2 * math.pi * 2 * t
    poses = {"stick": Pose(pitch=lean * math.cos(angle), roll=lean * math.sin(angle))}
    for name, frames in presses.items():
        poses[name] = Pose(z=-2.0 * max(tap(f, f0) for f0 in frames))
    return poses


def timeline(f):
    # The cartridge: appears over the slot, drops in with a bump; later rises out and goes.
    if f < 6 or f >= 226:
        cart = Pose(scale=HIDDEN)
    elif f < 16:
        cart = Pose(z=80.0, scale=appear(f, 6, 14))
    elif f < 28:
        cart = Pose(z=80.0 * (1 - ease_in(phase(f, 16, 28))))
    elif f < 206:
        cart = Pose(squash=0.05 * math.sin(math.pi * phase(f, 28, 34)))
    else:
        cart = Pose(z=80.0 * ease_out(phase(f, 206, 218)), scale=max(HIDDEN, 1 - ease_in(phase(f, 216, 226))))

    swing = 85.0 * smooth(phase(f, 18, 23)) * (1 - smooth(phase(f, 216, 224)))
    on = smooth(phase(f, 36, 42)) * (1 - smooth(phase(f, 196, 202)))
    return {"cartridge": cart, "flap_front": Pose(pitch=-swing), "flap_back": Pose(pitch=swing),
            "power": Pose(y=L.POWER["travel"] * on), "light": Pose() if on > 0.5 else Pose(scale=HIDDEN),
            **playing(f, PRESSES, (50, 130), (146, 160))}


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = materials(images)
    parts = moving(m)
    seat = Vector((0.0, (L.SLOT["front"] + L.SLOT["inner"]) / 2, L.SLOT["top"] - L.CART["inserted"] + 3.0))
    parts["cartridge"] = (smoothed(cartridge(m), 20.0), seat)
    pad, buttons, start, way = n64_pad.controller(m)
    parts.update(buttons)
    for part, _ in parts.values():
        if not part.data.color_attributes:
            shade([part], [part], strength=0.0)
    whole = join(console(m) + pad + lead(m, start, way), "n64")
    finish("n64", whole, parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "N64", shaded=True)


if __name__ == "__main__":
    main()
