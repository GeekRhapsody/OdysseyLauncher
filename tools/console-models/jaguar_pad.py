"""The Jaguar cards' controller, for jaguar.py: its body with the face folded across its middle, the d-pad in its hollow, the red A, B
and C, PAUSE and OPTION, the keypad's twelve keys on their plate, the ledge and the ridges by the cable, and the cable to its plug in
the console's first port. The measurements are jaguar_layout.PAD's; its face, with the light on it, is jaguar_print.py's
jaguar_media.png. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import jaguar_layout as L
import plugs
from amiga import paint, rounded, solid
from card import Atlas, coloured, curve
from mega_drive import finished, lit
from mega_drive_cartridge import join
from nes_kit import CutSheet, quads
from relief import inside, lathe, strip

P = L.PAD
MEDIA = Atlas(L.ATLAS, L.MEDIA, L.MEDIA_SWATCHES)
X0, X1, Y0, Y1 = L.PAD_VIEW
FACE_UV = MEDIA.uv("face", X1 - X0, Y1 - Y0)
CABLE = 2.3
FRONT = [(66.0, 2.1), (61.0, 2.3), (56.0, 2.5), (51.0, 2.6), (46.0, 2.8), (40.0, 2.9), (35.0, 3.0)]      # its front edge, from a corner in
PLATE_DEEP, HOLLOW_DEEP = 1.0, 4.9


def plain(part, m, tone="body", mat="media"):
    return coloured(part, m[mat], MEDIA, tone)


def faced(part, m):
    paint(part, m["media"], lambda co: FACE_UV(co.x - X0, Y1 - co.y), lambda c, n, kind: True)
    return part


def slope(y):
    """The turn that lays a part flat on the face at y."""
    return Matrix.Rotation(math.atan(P["front"]) if y < P["fold"] else -math.atan(P["back"]), 4, "X")


def seated(x, y, over=0.0):
    """Where a part stands on the face."""
    return Matrix.Translation((x, y, L.pad_face(x, y) + over)) @ slope(y)


def outline():
    """The body's plan, anticlockwise from its front right corner."""
    return list(reversed(L.PAD_LINE)) + [(-side * x, y) for side in (1, -1) for x, y in (FRONT if side > 0 else reversed(FRONT))]


def body(m):
    """The top, its plate and the d-pad's hollow left out of it, and the sides under it."""
    ring = outline()
    half, low, high = P["plate"]
    plate = [(-half, 3.2), (half, 3.2), (half, high), (-half, high)]
    x, y, r = *P["ring"][:2], P["hollow"]
    hollow = [(x + r * math.cos(2 * math.pi * k / 32), y + r * math.sin(2 * math.pi * k / 32)) for k in range(32)]
    fold = [(-66.0, P["fold"]), (66.0, P["fold"])]
    sheet = CutSheet()
    sheet.cut([(ring, True), (plate, True), (hollow, True), (fold, False)], L.pad_top)
    keep = lambda a, b: inside(ring, a, b) and not inside(plate, a, b) and not inside(hollow, a, b)  # noqa: E731
    sheet.fill(keep, L.pad_top, 4.6)
    parts = [finished(faced(sheet.build("pad", keep, m["media"]), m), 24.0)]
    tops = [L.pad_top(a, b) for a, b in ring]
    middle = Vector((0.0, 60.0))
    inwards = lambda d: [tuple(Vector(p) + (middle - Vector(p)).normalized() * d) for p in ring]  # noqa: E731
    rows = [[(a, b, z) for (a, b), z in zip(line, heights)] for line, heights in ((inwards(4.0), [0.0] * len(ring)), (ring, [2.6] * len(ring)), (ring, tops))]
    parts.append(finished(plain(strip("side", rows, m["media"], closed=True), m), 40.0))
    parts.append(plain(quads("under", [([(a, b, 0.0) for a, b in inwards(4.0)], (0, 0, -1))], m["media"]), m, "gap"))
    bed = quads("plate", [([(a, b, L.pad_face(a, b) - PLATE_DEEP) for a, b in plate], (0, 0, 1))], m["media"])
    parts.append(faced(bed, m))
    walls = [((plate[k], plate[(k + 1) % 4]), way) for k, way in ((1, (-1, 0, 0)), (2, (0, -1, 0)), (3, (1, 0, 0)))]
    parts.append(plain(quads("wall", [([(*a, L.pad_face(*a) - PLATE_DEEP), (*b, L.pad_face(*b) - PLATE_DEEP), (*b, L.pad_face(*b)), (*a, L.pad_face(*a))], way) for (a, b), way in walls], m["media"]),
                       m, "gap"))
    drum = [[(a, b, L.pad_face(a, b) - d) for a, b in reversed(hollow)] for d in (HOLLOW_DEEP, 0.0)]
    parts.append(plain(strip("hollow", drum, m["media"], closed=True), m, "gap"))
    parts.append(plain(quads("floor", [(drum[0], (0, 0, 1))], m["media"]), m, "dark"))
    return parts


def ledge(m):
    """The raised ledge the cable leaves from, and the three ridges under it."""
    (wide, low), (narrow, far) = P["ledge"]
    plan = [(-wide + 3.0, low), (wide - 3.0, low), (wide, low + 2.6), (wide - 0.6, far - 4.0), (narrow, far - 1.0), (0.0, far + 0.8), (-narrow, far - 1.0), (-wide + 0.6, far - 4.0), (-wide, low + 2.6)]
    ring = lambda d, over: [(x * (1 - d / 34), y + (0.0 if y > low + 4 else d), L.pad_face(x, y) + over) for x, y in plan]  # noqa: E731
    parts = [finished(plain(solid("ledge", [[(x, y, 1.6) for x, y in plan], ring(0.0, 1.6), ring(0.9, 2.5)], m["media"]), m), 40.0)]
    for half, y in P["ridges"]:
        plan2 = [(-half + 5.0, y), (half - 5.0, y), (half, y + 3.6), (-half, y + 3.6)]
        ring = lambda over, plan2=plan2: [(a, b, L.pad_face(a, b) + over) for a, b in plan2]  # noqa: E731
        parts.append(plain(solid("ridge", [ring(-0.6), ring(1.1)], m["media"]), m))
    return parts


def stadium(w, h, d):
    return rounded(0.0, 0.0, w - 2 * d, h - 2 * d, (h - 2 * d) / 2 - 0.01, 4)


def pill(m, w, h, high):
    """A long black button about its foot."""
    rows = [[(a, b, z) for a, b in stadium(w, h, d)] for d, z in ((0.0, -1.2), (0.0, high - 0.6), (0.6, high))]
    return finished(plain(solid("pill", rows, m["media"]), m, "key"), 40.0)


def button(m, name):
    """A, B or C about its foot: a rounded lozenge, its flat top sunk a little."""
    _, corners = P[name]
    c, plan = [Vector(p) for p in corners], []
    for k, p in enumerate(c):                               # each corner rounded
        a, b = (c[k - 1] - p).normalized(), (c[(k + 1) % 4] - p).normalized()
        plan += [p + a * 3.4, p + (a + b) * 1.15, p + b * 3.4]
    if sum(p.x * q.y - p.y * q.x for p, q in zip(plan, plan[1:] + plan[:1])) < 0:
        plan.reverse()
    high = P["button"]
    rows = [[(p.x * k, p.y * k, z) for p in plan] for k, z in ((1.0, -1.6), (1.0, high - 1.7), (0.94, high - 0.8), (0.66, high), (0.5, high - 0.25))]
    return finished(plain(solid(name, rows, m["gloss"]), m, "red", "media"), 60.0)


def cross(m):
    """The d-pad about its foot: a round plate with the cross standing on it."""
    a, r = P["arm"], P["reach"]
    plate = lathe("dpad", [(r - 0.1, -1.4), (r - 0.1, 0.0), (r - 0.7, 0.5), (0.0, 0.5)], m["media"], 32)
    bow = math.sqrt(r * r - a * a)
    plan = [(a, a), (a, bow), (0.0, r), (-a, bow), (-a, a), (-bow, a), (-r, 0.0), (-bow, -a), (-a, -a), (-a, -bow), (0.0, -r), (a, -bow), (a, -a), (bow, -a), (r, 0.0), (bow, a)]
    rows = [[(x * k, y * k, z) for x, y in plan] for k, z in ((0.98, 0.0), (0.98, 2.9), (0.92, 3.5))]
    return join([plain(finished(plate, 40.0), m, "gloss"), plain(finished(solid("cross", rows, m["media"]), 30.0), m, "gloss")], "dpad")


def lead(m, place):
    """The cable: out of the ledge, over the table, round and into its plug in the first port."""
    black = lambda o: plain(o, m, "cable")  # noqa: E731
    ahead = place.to_3x3() @ Vector((0.0, 1.0, 0.0))
    relief, foot = plugs.grommet(black, 4.4)
    relief, begin, way = plugs.place(relief, foot, m["media"], place @ Vector((0.0, 121.0, 6.4)), ahead)
    plug, end = plugs.jaguar(lambda o: plain(o, m), black)
    x, (low, high) = L.PORTS["x"], L.PORTS["z"]
    plug, into, _ = plugs.place(plug, end, m["media"], Vector((-x, L.port_wall(x) - 0.4, (low + high) / 2)), Vector((0.0, -1.0, 0.0)))
    table = -L.FEET["under"] + CABLE + 0.1
    p, q = Vector(begin), Vector(into)
    path = [tuple(p), tuple(p + way * 3.0)] + [(a, b, table + c) for a, b, c in L.PAD_LEAD]
    path += [(q.x + 7.0, q.y - 17.0, table + 2.0), (q.x + 1.4, q.y - 13.0, q.z - 5.0), (q.x, q.y - 5.0, q.z - 0.8), tuple(q)]
    return relief + plug + [tube(m, curve(path, 5))]


def tube(m, path):
    points, rings, normal = [Vector(p) for p in path], [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(points):
        ahead = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * CABLE) for a in [2 * math.pi * j / 8 for j in range(8)]])
    return plain(strip("cable", rings, m["media"], closed=True), m, "cable")


def buttons(m):
    """Every button and where it stands on the face: {name: (part, matrix)}; those that don't move, apart."""
    x, y, _ = P["ring"]
    moving = dict(dpad=(cross(m), seated(x, y, -1.4)))
    for name in ("a", "b", "c"):
        (x, y), _ = P[name]
        moving[name] = (button(m, name), seated(x, y))
    still, K = [], P["keys"]
    for k, digit in enumerate(L.KEYS):
        x, y = K["x"][k % 3], K["y"][k // 3]
        spec = (pill(m, *K["size"], 2.0), seated(x, y, -PLATE_DEEP))
        if digit in "46":
            moving["key" + digit] = spec
        else:
            still.append(spec)
    w, h, turn = P["pill"]
    for name in ("pause", "option"):
        still.append((pill(m, w, h, 1.7), seated(*P[name]) @ Matrix.Rotation(math.radians(turn), 4, "Z")))
    return still, moving


def build(m, view):
    """The controller where it lies: the set's part, its light baked, and its moving parts {name: (object, place)}, with
    the way out of its face under each."""
    x, y, turn, tip = L.PAD_AT
    place = Matrix.Translation((x, y, -L.FEET["under"])) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tip), 4, "X")
    fixed, moving = buttons(m)
    still = body(m) + ledge(m)
    for part, where in fixed:
        part.data.transform(where)
        still.append(part)
    whole = join(still, "controller")
    whole.data.transform(place)
    parts, normals = {}, {}
    for name, (part, where) in moving.items():
        where = place @ where
        part.data.transform(where)
        parts[name] = (part, where.to_translation())
        normals[name] = (where.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    cable = finished(join(lead(m, place), "lead"), 50.0)
    movers = [part for part, _ in parts.values()]
    lit([whole, cable] + movers, [whole], *view, L.MEDIA_SWATCHES, (L.ATLAS, L.ATLAS), reach=9.0, strength=0.55, rays=40, boxes=L.BOXES, lamps=L.PAD_LAMPS)
    for part, where in parts.values():
        part.data.transform(Matrix.Translation(-where))
    return join([whole, cable], "controller"), parts, normals
