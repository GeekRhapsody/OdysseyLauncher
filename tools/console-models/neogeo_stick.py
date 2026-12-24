"""The Neo Geo AES card's arcade stick, for neogeo.py: its top rising to a ridge in the middle of the back, the ball-topped lever in its
bowl, the four buttons down their curved trough, SELECT and START, and the cable to its plug in the console's first port. The
measurements are neogeo_layout.STICK's and those after it; its top, with the light on it, is neogeo_print.py's neogeo_stick.png.
Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import neogeo_layout as L
import plugs
from amiga import paint, rounded, solid
from card import Atlas, coloured, curve
from mega_drive import finished, lit
from mega_drive_cartridge import join
from nes_kit import CutSheet, quads
from relief import inside, lathe, strip
from saturn import smooth_outline

ATLAS = Atlas(L.ATLAS, L.STICK_REGIONS, L.STICK_SWATCHES)
S = L.STICK
CABLE = 3.1
KNOTS = 9                                                    # points down each side and across the front and back


def plain(part, m, tone="body", mat="stick"):
    return coloured(part, m[mat], ATLAS, tone)


def plan(half, y0, y1, r):
    """A rounded oblong, anticlockwise from its front's left end, each point with its outward normal; every size has the same points."""
    out = []
    corners = ((half - r, y0 + r, -90.0), (half - r, y1 - r, 0.0), (-half + r, y1 - r, 90.0), (-half + r, y0 + r, 180.0))
    for (cx, cy, a0), (nx, ny, _) in zip(corners, corners[1:] + corners[:1]):
        turn = [math.radians(a0 + 90.0 * k / 5) for k in range(6)]
        out += [(cx + r * math.cos(a), cy + r * math.sin(a), math.cos(a), math.sin(a)) for a in turn]
        x, y, ax, ay = out[-1]
        end = (nx + r * ax, ny + r * ay)
        out += [(x + (end[0] - x) * k / KNOTS, y + (end[1] - y) * k / KNOTS, ax, ay) for k in range(1, KNOTS)]
    return out


def at_edge(point, angle):
    """A point of the body's top edge, angle round it: 0 on the side, 90 on the top."""
    x, y, nx, ny = point
    front, back = S["edge"]
    r = front + (back - front) * max(0.0, ny)
    t = math.radians(angle)
    d = r * (1 - math.cos(t))
    top = L.stick_top(x - nx * r, y - ny * r)
    return x - nx * d, y - ny * d, top - r * (1 - math.sin(t))


def low(y):
    """The upper half's lower edge, along its sides."""
    a, b = S["band"]
    return a + (b - a) * y / S["depth"]


def trough():
    """The buttons' trough in plan, anticlockwise, and its outline d further in."""
    ring = [tuple(p) for p in smooth_outline(L.TROUGH, per=2)]
    if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(ring, ring[1:] + ring[:1])) < 0:
        ring.reverse()

    def inwards(d):
        out = []
        for k, (x, y) in enumerate(ring):
            (x0, y0), (x1, y1) = ring[k - 1], ring[(k + 1) % len(ring)]
            size = math.hypot(x1 - x0, y1 - y0)
            out.append((x - (y1 - y0) / size * d, y + (x1 - x0) / size * d))
        return out
    return ring, inwards


def true_normals(part, height, inside_by=0.12):
    """Gives a sheet the normals of the surface it follows, height(x, y): its triangles are uneven, and their own would break up the
    light. Each corner's is taken a little inside its own triangle (inside_by of the way to its middle), so the surface's creases stay."""
    mesh = part.data
    for p in mesh.polygons:
        p.use_smooth = True
    normals = []
    for p in mesh.polygons:
        for v in p.vertices:
            x, y, _ = mesh.vertices[v].co.lerp(p.center, inside_by)
            normals.append(L.normal(height, x, y, 0.25))
    mesh.normals_split_custom_set(normals)
    return part


def circle(at, r, steps):
    return [(at[0] + r * math.cos(2 * math.pi * k / steps), at[1] + r * math.sin(2 * math.pi * k / steps)) for k in range(steps)]


def body(m):
    """The top with the ridge and the bowl in it, the round along its edge, the upper half's sides and the lower half."""
    points = plan(S["half"], 0.0, S["depth"], S["corner"])
    ring = [at_edge(p, 90)[:2] for p in points]
    hollow, inwards = trough()
    B = L.BOWL
    hole = circle(B["at"], B["hole"], 20)
    crest = [(x, L.ridge(x)[0]) for x in (-126.0, -99.0, -65.0, -48.0, -30.0, -15.0, 0.0, 15.0, 30.0, 48.0, 65.0, 99.0, 126.0)]
    x0, x1, y0, y1 = L.STICK_NAME_VIEW
    patch = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    sheet = CutSheet()
    sheet.cut([(ring, True), (hollow, True), (hole, True), (patch, True), (crest, False)] + [(circle(B["at"], r, 36), True) for r in (B["r"], 24.0, 13.0)], L.bowl)
    keep = lambda x, y: inside(ring, x, y) and not inside(hollow, x, y) and not inside(hole, x, y)  # noqa: E731
    sheet.fill(keep, L.bowl, 10.0)
    top = sheet.build("stick", keep, m["stick"])
    a0, a1, b0, b1 = L.STICK_VIEW
    uv, name = ATLAS.uv("top", a1 - a0, b1 - b0), ATLAS.uv("name", x1 - x0, y1 - y0)
    paint(top, m["stick"], lambda co: uv(co.x - a0, b1 - co.y), lambda c, n, kind: True)
    paint(top, m["stick"], lambda co: name(co.x - x0, y1 - co.y), lambda c, n, kind: x0 < c.x < x1 and y0 < c.y < y1)
    parts = [true_normals(top, L.bowl)]
    band = [(x, y, low(y)) for x, y, _, _ in points]
    edge = [[at_edge(p, a) for p in points] for a in (0, 30, 60, 90)]
    parts.append(finished(plain(strip("band", [band] + edge, m["stick"], closed=True), m), 50.0))
    half, near, far = S["foot"]
    foot = [(x, y, 0.0) for x, y, _, _ in plan(half, near, far, S["corner"])]
    under = [(x - nx * 1.3, y - ny * 1.3, low(y) + 0.02) for x, y, nx, ny in points]
    parts.append(finished(plain(strip("lower", [foot, under], m["stick"], closed=True), m), 50.0))
    parts.append(plain(strip("lip", [under, band], m["stick"], closed=True), m, "gap"))
    parts.append(plain(quads("under", [(foot, (0, 0, -1))], m["stick"]), m, "dark"))
    pit = [[(x, y, L.bowl(x, y) - d) for x, y in reversed(hole)] for d in (9.0, 0.0)]
    parts.append(plain(strip("hole", pit, m["stick"], closed=True), m, "dark"))
    parts.append(plain(quads("pit", [(pit[0], (0, 0, 1))], m["stick"]), m, "dark"))
    sink = lambda d, deep: [(x, y, L.stick_top(x, y) - deep) for x, y in reversed(inwards(d))]  # noqa: E731
    wall, deep = L.TROUGH_WALL, L.TROUGH_DEEP
    rows = [sink(wall, deep), sink(wall * 0.72, deep * 0.86), sink(wall * 0.3, deep * 0.36), sink(wall * 0.08, deep * 0.07), sink(0.0, 0.0)]
    parts.append(finished(plain(strip("trough", rows, m["stick"], closed=True), m), 60.0))
    bed, floor = CutSheet(), list(reversed(sink(wall, deep)))
    bed.cut([([p[:2] for p in floor], True)], lambda x, y: L.stick_top(x, y) - deep)
    parts.append(plain(bed.build("floor", lambda x, y: inside([p[:2] for p in floor], x, y), m["stick"]), m, "gap"))
    return parts


def seated(x, y):
    """Where a part stands on the top, square to it."""
    n = Vector(L.normal(L.stick_top, x, y))
    turn = Vector((0.0, 0.0, 1.0)).rotation_difference(n).to_matrix().to_4x4()
    return Matrix.Translation((x, y, L.stick_top(x, y))) @ turn


def button(m):
    """A button about its top's middle: a wide drum, its face a little full."""
    B = L.BUTTON
    r, up = B["r"], B["over"]
    return finished(plain(lathe("button", [(r, -L.TROUGH_DEEP - 1.0), (r, up - 1.3), (r - 0.35, up - 0.5), (r - 1.1, up), (r * 0.5, up + 0.35), (0.0, up + 0.45)], m["gloss"], 28), m, "button", "gloss"), 35.0)


def pill(m):
    """SELECT or START about its foot: long and round-backed."""
    (w, h), up = L.PILL["size"], L.PILL["over"]
    rows = [[(x, y, z) for x, y in rounded(0.0, 0.0, w - 2 * d, h - 2 * d, h / 2 - d - 0.01, 4)] for d, z in ((0.0, -1.5), (0.0, up - 1.6), (0.7, up - 0.6), (1.9, up))]
    return finished(plain(solid("pill", rows, m["gloss"]), m, "button", "gloss"), 60.0)


def lever(m):
    """The lever about where it turns, in the hole: its shaft and its ball."""
    V = L.LEVER
    r, z = V["ball"], V["reach"]
    shaft = plain(lathe("shaft", [(V["shaft"], -3.0), (V["shaft"], z - r * 0.9)], m["gloss"], 14), m, "shaft", "gloss")
    rings = [(r * math.cos(a), z + r * math.sin(a)) for a in (math.radians(v) for v in (-74, -58, -40, -22, -4, 14, 32, 50, 67, 80))]
    ball = plain(lathe("ball", rings + [(0.0, z + r)], m["gloss"], 26), m, "ball", "gloss")
    return join([finished(shaft, 60.0), finished(ball, 60.0)], "lever")


def lead(m, place):
    """The cable: out of the stick's back, over the table to the left, and into its plug in the console's first port."""
    black = lambda o: plain(o, m, "cable")  # noqa: E731
    x, z = L.OUTLET
    behind = place.to_3x3() @ Vector((0.0, 1.0, 0.0))
    relief, foot = plugs.grommet(black, 5.6)
    out = place @ Vector((x, S["depth"] - 8.5, z - 5.0))
    relief, begin, way = plugs.place(relief, foot, m["stick"], out, (behind * 0.72 + Vector((-0.70, 0.0, -0.12))).normalized())
    plug, end = plugs.neogeo(lambda o: plain(o, m), black)
    P = L.PORT
    plug, into, _ = plugs.place(plug, end, m["stick"], Vector((-P["x"], -0.95, P["z"])), Vector((0.0, -1.0, 0.0)))
    table = L.TABLE + CABLE + 0.1
    p, q = Vector(begin), Vector(into)
    path = [tuple(p), tuple(p + way * 4.0)] + [(a, b, table + c) for a, b, c in L.LEAD]
    path += [(q.x + 6.0, q.y - 11.0, table + 1.4), (q.x + 1.0, q.y - 5.0, q.z - 2.6), tuple(q)]
    return relief + plug + [black(tube(m["stick"], curve(path, 5), CABLE))]


def tube(mat, path, radius):
    """A cable through points."""
    points, rings, normal = [Vector(p) for p in path], [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(points):
        ahead = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * radius) for a in [2 * math.pi * j / 8 for j in range(8)]])
    return strip("cable", rings, mat, closed=True)


def build(m):
    """The stick where it lies: the set's part, its light baked, and its moving parts {name: (object, place)}, with the way out of its
    top under each button."""
    x, y, turn = L.STICK_AT
    place = Matrix.Translation((x, y, L.TABLE)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    still = body(m)
    moving = {name: (button(m), seated(*at)) for name, at in L.BUTTONS.items()}
    for name, (px, py, tilt) in L.PILLS.items():
        spec = (pill(m), seated(px, py) @ Matrix.Rotation(math.radians(tilt), 4, "Z"))
        if name == "start":
            moving[name] = spec
        else:
            spec[0].data.transform(spec[1])
            still.append(spec[0])
    whole = join(still, "stick")
    whole.data.transform(place)
    hx, hy = L.BOWL["at"]
    way = Vector(L.LEVER["way"])
    foot = Vector((hx, hy, L.bowl(hx, hy))) - way * 1.5
    moving["lever"] = (lever(m), Matrix.Translation(foot) @ Vector((0.0, 0.0, 1.0)).rotation_difference(way).to_matrix().to_4x4())
    parts, normals = {}, {}
    for name, (part, where) in moving.items():
        where = place @ where
        part.data.transform(where)
        parts[name] = (part, where.to_translation())
        normals[name] = (where.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    cable = finished(join(lead(m, place), "lead"), 50.0)
    movers = [part for part, _ in parts.values()]
    lit([whole, cable] + movers, [whole], *L.VIEW, L.STICK_SWATCHES, (L.ATLAS, L.ATLAS), reach=12.0, strength=0.6, rays=40, boxes=L.BOXES, lamps=L.STICK_LAMPS)
    for part, where in parts.values():
        part.data.transform(Matrix.Translation(-where))
    return join([whole, cable], "stick"), parts, normals
