"""The FZ-JP1X, the Panasonic 3DO's controller, for threedo.py: a curved bar between two round bosses that stand above it, in its own
frame (threedo_layout.PAD: millimetres, its bosses' middles on y = 0, z up from the table). Blender's Python.

shell() is what never moves, parts() the D-pad and A, B and C with where each goes, stand() its frame on a card and cable() its lead,
out of its back. tint(obj, mat, tone) colours a part; uv(x, y) maps its face's print.
"""

import math

from mathutils import Matrix, Vector

import threedo_layout as L
from amiga import paint, rounded, solid
from card import curve, smoothed
from mega_drive_cartridge import bevel, box, join
from nes_kit import CutSheet, quads, well
from relief import inside, lathe, strip

P = L.PAD
FACE_UP = 0.55                                              # what faces up more than this takes the face's print


def circle(at, r, n=32):
    return [(at[0] + r * math.cos(2 * math.pi * k / n), at[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def within(x, y):
    """Whether (x, y) is on the bar or under a boss."""
    r = P["r"] - 0.8
    if any((x - side * P["boss"]) ** 2 + y * y <= r * r for side in (-1, 1)):
        return True
    (top, bend), (low, rise) = P["back"], P["front"]
    return abs(x) < P["boss"] and low - rise * x * x < y < top - (bend - math.sqrt(bend * bend - x * x))


def outline(n=112):
    """The bar's outline, anticlockwise: (point, the way out of it)."""
    points = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s, near, far = math.cos(a), math.sin(a), 0.0, 100.0
        while far - near > 0.01:
            t = (near + far) / 2
            near, far = (t, far) if within(t * c, t * s) else (near, t)
        points.append(Vector((near * c, near * s)))
    out = []
    for k in range(n):
        way = points[(k + 2) % n] - points[k - 2]
        out.append((points[k], Vector((way.y, -way.x)).normalized()))
    return out


def shell(mat, uv, tint):
    """The bar, its two bosses, and what is fixed to them."""
    line = outline()
    rows = [[(*(p - n * d), z) for p, n in line] for d, z in P["slab"]]
    bar = tint(smoothed(solid("bar", rows, mat), 50.0), mat, "pad")
    parts = [bar]
    cx, cy, ring, _ = P["ring"]
    for side in (-1, 1):
        middle = (side * P["boss"], 0.0)
        wall = lathe("boss", list(P["rims"]), mat, 56)
        wall.data.transform(Matrix.Translation((*middle, 0.0)))
        rim, top = [(round(x, 3), round(y, 3)) for x, y in circle(middle, P["rims"][-1][0], 56)], P["rims"][-1][1]
        holes = [circle((cx, cy), ring, 40)] if side < 0 else []
        sheet = CutSheet()
        sheet.cut([(rim, True)] + [(h, True) for h in holes], lambda x, y, z=top: z)
        keep = lambda x, y, rim=rim, holes=holes: inside(rim, x, y) and not any(inside(h, x, y) for h in holes)  # noqa: E731
        sheet.fill(keep, lambda x, y, z=top: z, 12.0)
        parts += [tint(smoothed(wall, 50.0), mat, "pad"), tint(sheet.build("boss_top", keep, mat), mat, "pad")]
        for hole in holes:
            parts += well(hole, lambda x, y, h, z=top: (x, y, z + h), 1.4, mat, "ring", "ring", tint=tint)
    for part in parts:
        paint(part, mat, lambda co: uv(co.x, co.y), lambda c, n, kind: n.z > FACE_UP and c.z > 14.0)
    w, h = P["pill"]
    for x, y in P["pills"]:
        pill = solid("pill", [[(x + a, y + b, z) for a, b in rounded(0.0, 0.0, w - d, h - d, (h - d) / 2 - 0.05, 4)]
                              for z, d in ((P["middle"] - 1.0, 0.0), (P["middle"] + 1.0, 0.0), (P["middle"] + 1.6, 0.9))], mat)
        parts.append(tint(smoothed(pill, 50.0), mat, "taupe"))
    return parts + edges(mat, tint)


def tone_uv(name):
    x, y = L.SWATCHES[name]
    return x / L.ATLAS, 1 - y / L.ATLAS


def edges(mat, tint):
    """Round the edge: L and R along the back, the socket for a second controller between them, the headphones' and the volume's in front."""
    line, parts = outline(224), []
    a, b = P["shoulders"]
    for side in (-1, 1):
        bar = [(p, n) for p, n in line if a < side * p.x < b and p.y > 0]
        rows = [[(*(p + n * d), z) for p, n in bar] for z, d in ((8.0, -1.0), (8.6, 0.9), (15.0, 0.9), (16.4, 0.1), (17.0, -4.6))]
        parts.append(tint(smoothed(strip("shoulder", rows, mat), 45.0), mat, "plug"))
        ends = [([row[k] for row in rows], (way, 0.0, 0.0)) for k, way in ((0, 1.0), (-1, -1.0))]
        parts.append(tint(quads("shoulder_ends", ends, mat), mat, "plug"))
    s, y = P["socket"], P["back"][0]
    parts.append(tint(box("socket", -s, s, y - 4.0, y + 0.3, 4.6, 14.6, mat), mat, "ring"))
    y = P["front"][0]
    jack = lathe("jack", [(3.2, 0.0), (3.2, 0.9), (2.2, 0.9), (2.0, 0.2), (0.0, 0.2)], mat, 18)
    jack.data.transform(Matrix.Translation((P["jack"], y + 0.3, 10.4)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    tint(smoothed(jack, 40.0), mat, "taupe_low")
    paint(jack, mat, lambda co: tone_uv("dark"), lambda c, n, kind: math.hypot(c.x - P["jack"], c.z - 10.4) < 2.1)
    wheel = lathe("wheel", [(7.5, -1.4), (7.9, -1.0), (7.9, 1.0), (7.5, 1.4), (0.0, 1.4)], mat, 24)
    wheel.data.transform(Matrix.Translation((P["wheel"], y + 5.6, 10.4)))
    return parts + [jack, tint(smoothed(wheel, 40.0), mat, "dark")]


def parts(mat, tint):
    """{name: (object, its place on the controller)}: dpad, a, b, c."""
    r, arm, top = P["dpad"]["r"], P["dpad"]["arm"] / 2, P["rims"][-1][1]
    cap = lathe("dpad", [(r, -1.8), (r, 0.7), (r - 0.5, 1.2), (3.4, 1.5), (0.0, 1.5)], mat, 40)
    tint(smoothed(cap, 40.0), mat, "taupe_low")
    b = r - 0.9
    plan = [(arm, -b), (arm, -arm), (b, -arm), (b, arm), (arm, arm), (arm, b), (-arm, b), (-arm, arm), (-b, arm), (-b, -arm), (-arm, -arm), (-arm, -b)]
    cross = solid("cross", [[(x, y, z) for x, y in plan] for z in (0.4, 3.0)], mat)
    bevel(cross, 0.9, segments=2, angle=50)
    dimple = tint(lathe("dimple", [(2.2, 3.03), (0.0, 3.03)], mat, 20), mat, "taupe_low")
    out = {"dpad": (join([cap, tint(smoothed(cross, 40.0), mat, "taupe"), dimple], "dpad"), Vector((*P["ring"][:2], top)))}
    for name, at in zip("abc", P["abc"]):
        r = P["abc_r"]
        button = lathe(name, [(r, -1.2), (r, 1.9), (r - 0.4, 2.6), (r - 1.2, 2.9), (r - 2.4, 2.6), (0.0, 2.1)], mat, 26)
        out[name] = (tint(smoothed(button, 45.0), mat, "taupe"), Vector((*at, top)))
    return out


def stand(at, turn):
    """The controller's frame on a card: its middle at (x, y), turned by degrees about the vertical."""
    return Matrix.Translation((*at, 0.0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


def cable(frame, path, mat, tint, sides=9):
    """The lead, out of the controller's back through path's points (the card's frame) to a plug's end."""
    x = P["lead"]
    start = Vector((x, P["back"][0] - 4.0, 9.0))
    line = [Vector(p) for p in curve([frame @ start, frame @ (start + Vector((-1.0, 9.0, -1.5)))] + [Vector(p) for p in path], 6)]
    rings, normal = [], Vector((0.0, 0.31, 0.95))
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * L.CABLE_R) for a in [2 * math.pi * j / sides for j in range(sides)]])
    return tint(smoothed(strip("cable", rings, mat, closed=True), 70.0), mat, "cable")
