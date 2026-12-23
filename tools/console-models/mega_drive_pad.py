"""The Mega Drive card's three-button control pad, for mega_drive.py: its face rising from a high inside edge and thin grips,
the glossy ring round the D-pad and its well, the glossy plate the three buttons are in, START in its hollow, the seam and
the underside's two lobes with the hollow between them, and its cable to its plug in CONTROL 1. The measurements are
mega_drive_layout.PAD's; its face, with the light on it, is mega_drive_print.py's megadrive_pad.png. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import mega_drive_layout as L
import plugs
from amiga import paint, solid
from card import Atlas, coloured, curve
from mega_drive import finished, lit, ring_of, slope_normal
from mega_drive_cartridge import join
from relief import Sheet, distance, inside, lathe, strip
from saturn import inset

P = L.PAD


class PadAtlas(Atlas):
    """The pad's print, which isn't square."""

    def __init__(self):
        super().__init__(L.PAD_ATLAS[0], L.PAD_REGIONS, L.PAD_SWATCHES)
        self.tall = L.PAD_ATLAS[1]

    def swatch(self, name):
        x, y = self.swatches[name]
        return lambda co: (x / self.size, 1 - y / self.tall)

    def face(self, co):
        x0, x1, y0, y1 = L.PAD_VIEW
        rx, ry, rw, rh = self.regions["face"]
        return (rx + (co.x - x0) / (x1 - x0) * rw) / self.size, 1 - (ry + (y1 - co.y) / (y1 - y0) * rh) / self.tall


ATLAS = PadAtlas()


def smooth_loop(points, n=3):
    """A closed smooth curve through points."""
    looped = [(*p, 0.0) for p in points]
    path = curve(looped[-2:] + looped + looped[:2], n)
    return [(x, y) for x, y, _ in path[2 * n:2 * n + n * len(points)]]


OUTLINE = smooth_loop(L.pad_outline(), 2)
EDGES = list(zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]))


def circle(at, r, count=40):
    return [(at[0] + r * math.cos(2 * math.pi * k / count), at[1] + r * math.sin(2 * math.pi * k / count)) for k in range(count)]


HEIGHTS = {}


def top_z(x, y):
    """The face's height: averaged round a point the further it is from the edge, so no ridge runs down the grips."""
    at = (round(x, 3), round(y, 3))
    if at not in HEIGHTS:
        d = distance(EDGES, x, y) if inside(OUTLINE, x, y) else 0.0
        r, total = min(6.0, 0.7 * d), L.pad_height(x, y, d)
        for k in range(8 if r > 0.5 else 0):
            for share in (0.5, 1.0):
                px, py = x + r * share * math.cos(math.pi * k / 4), y + r * share * math.sin(math.pi * k / 4)
                total += L.pad_height(px, py, distance(EDGES, px, py))
        HEIGHTS[at] = total / (17 if r > 0.5 else 1)
    return HEIGHTS[at]


def ring_level(x, y):
    """The plane of the D-pad's ring, which leans a little with the face."""
    d = P["dpad"]
    return d["z"] + (x - d["at"][0]) * d["lean"]


def start_loop(grow=0.0):
    """START's outline: a bar with round ends, turned."""
    (cx, cy), long_, wide, turn = P["start"]
    r, half = wide / 2 + grow, long_ / 2 - wide / 2
    a0 = math.radians(turn)
    out = []
    for end, first in ((half, -90), (-half, 90)):
        for k in range(7):
            a = math.radians(first + 30 * k)
            x, y = end + r * math.cos(a), r * math.sin(a)
            out.append((cx + x * math.cos(a0) - y * math.sin(a0), cy + x * math.sin(a0) + y * math.cos(a0)))
    return out


def face(m):
    """The face, its holes cut out; the D-pad's ring standing level in it."""
    ring, plate = P["dpad"], smooth_loop(P["trigger"], 2)
    outer = circle(ring["at"], ring["ring"], 48)
    holes = [outer, start_loop(1.5)] + [circle(at, P["button"][1], 28) for at in P["abc"]]
    sheet = Sheet()
    sheet.line(OUTLINE, top_z, closed=True)
    sheet.line(plate, top_z, closed=True)
    for hole in holes:
        sheet.line(hole, top_z, closed=True)
    keep = lambda x, y: inside(OUTLINE, x, y) and not any(inside(h, x, y) for h in holes)  # noqa: E731
    lines = sheet.segments()
    for d in (0.7, 2.0, 4.2, 7.4):                         # rows near the edge, where it turns down
        for x, y in inset(OUTLINE, d):
            if keep(x, y) and distance(lines, x, y) > 0.45 * d + 0.2 and distance(EDGES, x, y) > 0.85 * d:
                sheet.points.append(Vector((x, y)))
                sheet.heights.append(top_z(x, y))
    sheet.fill(lambda x, y: keep(x, y) and distance(EDGES, x, y) > 10.0, top_z, 6.0)
    top = sheet.build("pad", keep, m["pad"])
    paint(top, m["pad"], ATLAS.face, lambda c, n, kind: True)
    paint(top, m["pad_gloss"], ATLAS.face, lambda c, n, kind: inside(plate, c.x, c.y))

    z = lambda down: lambda x, y: ring_level(x, y) - down  # noqa: E731
    rows = [outer, circle(ring["at"], ring["ring"] - 0.5, 48), circle(ring["at"], ring["well"], 48), circle(ring["at"], ring["hole"], 48)]
    level = strip("ring", [ring_of(rows[0], z(0.3)), ring_of(rows[1], z(0.0)), ring_of(rows[2], z(0.0)), ring_of(rows[3], z(3.0))],
                  m["pad_gloss"], closed=True)
    paint(level, m["pad_gloss"], ATLAS.face, lambda c, n, kind: True)
    skirt = plain(strip("skirt", [ring_of(rows[0], lambda x, y: min(z(0.3)(x, y), top_z(x, y))), ring_of(rows[0], z(0.3))], m["pad"], closed=True), m)
    parts = [top, level, skirt]
    dark = [strip("well", [ring_of(rows[3], z(3.0)), ring_of(rows[3], z(9.0))], m["pad"], closed=True)]
    dark += [strip("well", [ring_of(h, top_z), ring_of(h, lambda x, y: top_z(x, y) - 6.0)], m["pad"], closed=True) for h in holes[2:]]
    dark += [lathe("floor", [(r, 0.0), (0.0, 0.1)], m["pad"], 16) for r in (ring["hole"], *[P["button"][1]] * 3)]
    for floor, at, low in zip(dark[-4:], (ring["at"], *P["abc"]), (ring["z"] - 8.5, *[top_z(*at) - 5.0 for at in P["abc"]])):
        floor.data.transform(Matrix.Translation((*at, low)))
    bowl = [ring_of(start_loop(1.5), top_z), ring_of(start_loop(0.7), lambda x, y: top_z(x, y) - 1.1),
            ring_of(start_loop(-0.4), lambda x, y: top_z(x, y) - 1.4)]
    parts.append(plain(strip("hollow", bowl, m["pad"], closed=True), m))
    return parts + [coloured(d, m["pad"], ATLAS, "dark") for d in dark]


def plain(part, m, tone="body", mat="pad"):
    return coloured(part, m[mat], ATLAS, tone)


def sides(m):
    """Its sides past the seam to its underside: two lobes, and the hollow between them."""
    seam = P["seam"]

    def row(d, z):
        return ring_of(inset(OUTLINE, d) if d else OUTLINE, z)
    upper = strip("side", [row(0.0, seam + 0.3), [(x, y, top_z(x, y)) for x, y in OUTLINE]], m["pad"], closed=True)
    line = strip("seam", [row(0.0, seam - 0.3), row(0.7, seam - 0.3), row(0.7, seam + 0.3), row(0.0, seam + 0.3)], m["pad"], closed=True)
    rows = [row(3.4, 0.0), row(1.5, 1.1), row(0.4, 3.6), row(0.0, seam - 0.3)]
    lower = strip("under", rows, m["pad"], closed=True)
    foot = inset(OUTLINE, 3.4)
    hollow = smooth_loop([(-30.0, -25.0), (-31.0, -12.0), (-27.0, 4.0), (-16.0, 14.0), (0.0, 17.0), (16.0, 14.0), (27.0, 4.0),
                          (31.0, -12.0), (30.0, -25.0)], 1)[:9]
    up = lambda x, y: 6.0 * min(1.0, distance(rim, x, y) / 5.0) if inside(hollow, x, y) else 0.0  # noqa: E731
    rim = list(zip(hollow, hollow[1:]))
    sheet = Sheet()
    sheet.line(foot, lambda x, y: 0.0, closed=True)
    sheet.fill(lambda x, y: inside(foot, x, y), up, 9.0)
    under = sheet.build("underside", lambda x, y: inside(foot, x, y), m["pad"], flip=True)
    return [plain(upper, m), plain(line, m, "dark"), plain(lower, m), plain(under, m)]


def dpad(m):
    """The D-pad about its middle: a disc with the cross standing on it, a dimple in its middle."""
    d = P["dpad"]
    r, half, z = d["r"], d["arm"] / 2 + 0.2, d["z"]
    base = lathe("disc", [(r, -5.0), (r, -1.0), (r - 0.6, -0.5), (0.0, -0.3)], m["pad"], 32)
    tip = r - 0.9
    corner = half + 1.6
    cross = []
    for turn in range(4):                                  # each arm's end and the curve into the next arm
        c, s = (1, 0, -1, 0)[turn], (0, 1, 0, -1)[turn]
        for x, y in ((tip, -half), (tip, half), (corner + 1.2, half + 0.1), (corner - 0.3, half + 0.55), (half + 0.55, corner - 0.3),
                     (half + 0.1, corner + 1.2)):
            cross.append((x * c - y * s, x * s + y * c))
    arms = solid("cross", [ring_of(cross, -1.0), ring_of(cross, 1.5), ring_of(inset(cross, 0.6), 2.0)], m["pad"])
    dimple = lathe("dimple", [(2.4, 2.02), (1.4, 2.04), (0.0, 2.05)], m["pad"], 14)
    part = join([plain(base, m), plain(arms, m), plain(dimple, m, "dark")], "dpad")
    at = Vector((*d["at"], z))
    part.data.transform(Matrix.Translation(at))
    return part, at


def button(m, at):
    """A, B or C: a short cylinder, its top dished in a thin rim, square to the face there."""
    r = P["button"][0]
    part = plain(lathe("button", [(r, -3.0), (r, 0.9), (r - 0.45, 1.35), (r - 1.0, 1.3), (r * 0.5, 1.05), (0.0, 0.95)], m["pad_gloss"], 28), m,
                 "gloss", "pad_gloss")
    where = Vector((*at, top_z(*at)))
    part.data.transform(Matrix.Translation(where))
    return part, where


def start(m):
    loop = lambda d, z: ring_of(start_loop(d), lambda x, y: top_z(*P["start"][0]) + z)  # noqa: E731
    return plain(solid("start", [loop(0.0, -2.5), loop(0.0, 0.2), loop(-0.35, 0.7), loop(-1.1, 0.95)], m["pad"]), m, "white")


def tube(m, path, r):
    """The cable along a path."""
    points = [Vector(p) for p in path]
    rings, normal = [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(points):
        ahead = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * r) for a in [2 * math.pi * j / 8 for j in range(8)]])
    return plain(strip("cable", rings, m["pad"], closed=True), m, "cable")


def boot(base, r, rings, end):
    """A strain relief of thick rings: its foot's length and radius, how many rings, and the cable's radius."""
    path = [(base, r)]
    for k in range(rings):
        q = r * (0.98 - 0.22 * k / rings)
        path += [(0.0, q * 0.72), (0.8, q * 0.72), (0.0, q), (1.5, q)]
    return path + [(2.0, end + 0.4), (0.0, end)]


def lead(m, place):
    """The cable from the pad's top to its plug in CONTROL 1: Sega's own, a long flat block narrowing to its neck."""
    black = lambda o: plain(o, m, "cable")  # noqa: E731
    r = 2.3
    out = place @ Vector((*P["cable"], P["seam"] + 1.0))
    relief, foot = plugs.ribbed("relief", -1.5, boot(3.0, 4.6, 6, r), None)
    relief, begin, way = plugs.place([(black, relief)], foot, m["pad"], out, place.to_3x3() @ Vector((0.0, 1.0, 0.0)))
    block = plugs.along("plug", [(0.0, plugs.rect(29.0, 12.6, 2.4)), (27.0, plugs.rect(29.0, 12.6, 2.4)),
                                 (33.0, plugs.rect(24.0, 12.0, 2.4)), (40.0, plugs.rect(14.0, 10.6, 2.6)), (46.0, plugs.rect(13.0, 10.0, 2.6))], None)
    grip = plugs.along("grip", [(4.0, plugs.rect(23.0, 13.2, 0.8)), (25.0, plugs.rect(23.0, 13.2, 0.8))], None)
    neck, foot = plugs.ribbed("neck", 45.0, boot(1.0, 4.4, 4, r), None)
    port = Vector((L.PORTS["sockets"][0], L.FRONT + L.PORTS["deep"], L.PORTS["at"]))
    plug, end, down = plugs.place([(black, block), (black, grip), (black, neck)], foot, m["pad"], port, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
    path = [begin, begin + way * 8.0 + Vector((1.5, 0.0, -1.5)), Vector((-6.0, -129.0, r)), Vector((13.0, -128.0, r)),
            Vector((26.0, -141.0, r)), Vector((33.0, -162.0, r)), Vector((41.0, -180.0, r)), Vector((50.0, -181.0, r + 1.0)),
            end + down * 7.0 + Vector((0.0, 0.0, -3.0)), end]
    return relief + plug + [tube(m, curve(path, 5), r)]


def smooth_face(obj, place):
    """Gives the face the normals of the surface it follows, its triangles being uneven round its holes."""
    mesh, back, seen = obj.data, place.inverted(), {}
    turn = place.to_3x3()
    normals = [Vector(n.vector) for n in mesh.corner_normals]
    for p in mesh.polygons:
        for i in p.loop_indices:
            v = mesh.loops[i].vertex_index
            at = back @ mesh.vertices[v].co
            if at.z < P["seam"] + 4.0 or distance(EDGES, at.x, at.y) < 0.5 or abs(top_z(at.x, at.y) - at.z) > 0.02:
                continue
            if v not in seen:
                seen[v] = turn @ slope_normal(top_z, at.x, at.y)
            if seen[v].dot(p.normal) > 0.9:
                normals[i] = seen[v]
    mesh.normals_split_custom_set(normals)


def build(m):
    """The pad where it lies, with its cable, as one object; and its D-pad, A, B and C apart, {name: (object, where it moves
    from, 0)}. The light is in them."""
    x, y, turn = P["at"]
    place = Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    body = join(face(m) + sides(m) + [start(m)], "pad")
    moving = {"dpad": dpad(m)}
    for name, at in zip("abc", P["abc"]):
        moving[name] = button(m, at)
    for obj in [body] + [o for o, _ in moving.values()]:
        obj.data.transform(place)
    body = join([body] + lead(m, place), "pad")
    everything = [body] + [o for o, _ in moving.values()]
    for obj in everything:
        finished(obj, 36.0)
    smooth_face(body, place)
    lit(everything, everything, swatches=L.PAD_SWATCHES, size=L.PAD_ATLAS, reach=9.0, strength=0.6)
    return body, {name: (obj, place @ at, 0.0) for name, (obj, at) in moving.items()}
