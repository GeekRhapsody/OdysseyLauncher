"""The Xbox card's Controller S, for xbox.py: its body with the grips running down from the faceplate, the sticks in their glossy
bowls, the d-pad on its collar, the jewel, A, B, X and Y on their plate, black and white, BACK and START, the triggers under it,
and its cable, with its breakaway block, to its plug in the console's first port. The measurements are xbox_layout.PAD's; its
face, with the light on it, is xbox_print.py's xbox_pad.png. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import plugs
import xbox_layout as L
from amiga import paint, solid
from card import Atlas, coloured, curve
from mega_drive import finished, lit
from mega_drive_cartridge import join
from nes_kit import CutSheet
from relief import Sheet, distance, inside, lathe, strip
from saturn import inset, smooth_outline

P = L.PAD
ATLAS = Atlas(L.ATLAS, L.PAD_REGIONS, L.PAD_SWATCHES)
X0, X1, Y0, Y1 = L.PAD_VIEW
FACE_UV = ATLAS.uv("face", X1 - X0, Y1 - Y0)
OUTLINE = smooth_outline([(x, y) for x, y in reversed(L.PAD_RIGHT)] + [(-x, y) for x, y in L.PAD_RIGHT[1:-1]], per=3)
EDGES = list(zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]))
CABLE = 2.3


def everywhere(c, n, kind):
    return True


def plain(part, m, tone="body", mat="pad"):
    return coloured(part, m[mat], ATLAS, tone)


def top_z(x, y):
    """The face's height, its edge rounded."""
    r = L.pad_edge(y)
    d = min(r, distance(EDGES, x, y)) if inside(OUTLINE, x, y) else 0.0
    return L.pad_top(x, y) - r + math.sqrt(max(0.0, r * r - (r - d) ** 2))


def body(m):
    """The face, printed, its edge turning down, the seam and the underside, which draws in under the grips."""
    holes = [[(x + r * math.cos(math.pi * k / 16), y + r * math.sin(math.pi * k / 16)) for k in range(32)]       # the bowls', the d-pad's
             for (x, y), r in ((P["left"], P["stick"][0] - 0.6), (P["right"], P["stick"][0] - 0.6), (P["dpad"], P["pad_r"][0] - 1.4))]

    def keep(x, y):
        return inside(OUTLINE, x, y) and not any(inside(hole, x, y) for hole in holes)
    sheet = Sheet()
    sheet.line(OUTLINE, top_z, closed=True)
    for hole in holes:
        sheet.line(hole, top_z, closed=True)
    for d in (0.6, 1.8, 3.8, 6.4, 10.0, 14.0):                    # rows near the edge, where it turns down
        lines = sheet.segments()
        for x, y in inset(OUTLINE, d):
            if keep(x, y) and distance(EDGES, x, y) > 0.9 * d and distance(lines, x, y) > 0.5:
                if all(math.dist((x, y), p) > 0.45 * d + 0.4 for p in sheet.points):
                    sheet.points.append(Vector((x, y)))
                    sheet.heights.append(top_z(x, y))
    sheet.fill(lambda x, y: keep(x, y) and distance(EDGES, x, y) > 17.0, top_z, 8.0)
    top = sheet.build("pad", keep, m["pad"])
    paint(top, m["pad"], lambda co: FACE_UV(co.x - X0, Y1 - co.y), everywhere)
    for p in top.data.polygons:
        p.use_smooth = True
    e = 0.7                                                 # its curve's own normals: its triangles' would break up the light
    slopes = [((top_z(x - e, y) - top_z(x + e, y)) / (2 * e), (top_z(x, y - e) - top_z(x, y + e)) / (2 * e)) for x, y, _ in (v.co for v in top.data.vertices)]
    normals = [Vector((*slopes[loop.vertex_index], 1.0)).normalized() for loop in top.data.loops]
    top.data.normals_split_custom_set([Vector((0.0, 0.0, 1.0)) if n.z < 0.2 else n for n in normals])

    def low(x, y):                                          # the underside follows the grips down
        return max(0.0, 0.30 * (L.pad_top(x, y) - 20.0)) if y > -34.0 else max(0.0, L.pad_top(x, -34.0) - 34.0) * 0.3

    def row(d, share):
        return [(x, y, low(*at) + (top_z(*at) - low(*at)) * share) for (x, y), at in zip(inset(OUTLINE, d) if d else OUTLINE, OUTLINE)]
    mid = 0.52
    upper = strip("side", [row(0.0, mid + 0.02), row(0.0, 1.0)], m["pad"], closed=True)
    seam = strip("seam", [row(0.0, mid - 0.02), row(0.6, mid - 0.02), row(0.6, mid + 0.02), row(0.0, mid + 0.02)], m["pad"], closed=True)
    under = strip("under", [row(4.0, 0.0), row(2.2, 0.08), row(0.7, 0.26), row(0.0, mid - 0.02)], m["pad"], closed=True)
    foot, ring = CutSheet(), inset(OUTLINE, 4.0)
    foot.cut([(ring, True)], low)
    base = foot.build("foot", lambda x, y: inside(ring, x, y), m["pad"], flip=True)
    return top, [plain(p, m, tone) for p, tone in ((upper, "body"), (seam, "dark"), (under, "body"), (base, "body"))]


def stood(part, at, up=0.0):
    """Stands a part, built about its middle, on the face, square to it."""
    x, y = at
    e = 2.0
    normal = Vector(((L.pad_top(x - e, y) - L.pad_top(x + e, y)) / (2 * e), (L.pad_top(x, y - e) - L.pad_top(x, y + e)) / (2 * e), 1.0)).normalized()
    turn = Vector((0.0, 0.0, 1.0)).rotation_difference(normal).to_matrix().to_4x4()
    where = Vector((x, y, L.pad_top(x, y) + up))
    part.data.transform(Matrix.Translation(where) @ turn)
    return part, where


def printed(part, m, region, r):
    """A round part's top, printed from its region."""
    uv = ATLAS.uv(region, 2 * r, 2 * r)
    paint(part, m["pad_gloss"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.75)
    return part


def fixed(m):
    """What stands on the face and never moves: the bowls, the d-pad's collar, the jewel, black and white, the menu's two."""
    parts, (bowl, _, _) = [], P["stick"]
    for at in (P["left"], P["right"]):
        ring = lathe("bowl", [(bowl + 7.5, -11.0), (bowl + 3.0, -3.0), (bowl + 1.0, 0.6), (bowl, 1.5), (bowl - 1.4, 1.3), (bowl - 3.4, -1.8), (bowl - 5.0, -5.4), (0.0, -6.0)],
                     m["pad_gloss"], 30)
        plain(ring, m, "gloss", "pad_gloss")                 # its flare, where the face falls away from it, is the case's
        paint(ring, m["pad"], ATLAS.swatch("body"), lambda c, n, kind: math.hypot(c.x, c.y) > bowl)
        parts.append(stood(ring, at)[0])
    outer, inner = P["pad_r"]
    collar = lathe("collar", [(outer + 6.0, -11.0), (outer + 1.6, -3.0), (outer - 0.6, 1.6), (outer - 1.8, 2.4), (inner + 0.6, 2.2), (inner + 0.4, -4.0), (0.0, -4.0)], m["pad"], 32)
    parts.append(stood(plain(collar, m), P["dpad"])[0])
    r = P["jewel"][0]
    jewel = lathe("jewel", [(r, -1.0), (r, 0.5), (r - 0.9, 1.2), (r * 0.6, 1.9), (0.0, 2.2)], m["pad_gloss"], 36)
    parts.append(stood(printed(plain(jewel, m, "dark", "pad_gloss"), m, "jewel", r), (0.0, 0.0))[0])
    small = lambda r, tone: plain(lathe("small", [(r, -1.0), (r, 0.9), (r - 0.8, 1.8), (r * 0.4, 2.2), (0.0, 2.3)], m["pad_gloss"], 20), m, tone, "pad_gloss")  # noqa: E731
    parts += [stood(small(P["small_r"], "gloss" if name == "black" else "white"), at)[0] for name, at in P["small"].items()]
    return parts + [stood(small(P["menu_r"], "gloss"), at)[0] for at in P["menu"].values()]


def stick(m):
    """A stick about its foot: a glossy stem and the cap, dished in its rim."""
    _, cap, high = P["stick"]
    stem = lathe("stem", [(7.4, -4.6), (6.8, -1.0), (4.6, 2.6), (4.4, high - 3.0)], m["pad_gloss"], 20)
    top = lathe("cap", [(cap - 3.0, high - 3.4), (cap - 0.6, high - 2.4), (cap, high - 1.0), (cap - 0.5, high + 0.4), (cap - 2.0, high + 1.4),
                        (cap - 3.6, high + 1.2), (0.0, high + 0.7)], m["pad"], 28)
    return join([plain(top, m), plain(stem, m, "gloss", "pad_gloss")], "stick")


def dpad(m):
    """The d-pad about its middle: a dished disc, the cross standing out of it."""
    r = P["pad_r"][1]
    base = lathe("disc", [(r, -1.4), (r, 1.7), (r - 0.7, 2.3), (r * 0.5, 1.8), (0.0, 1.6)], m["pad_gloss"], 32)
    arm, reach = 3.9, r - 0.7
    cross = []
    for turn in range(4):                                   # each arm widens to its end
        c, s = (1, 0, -1, 0)[turn], (0, 1, 0, -1)[turn]
        cross += [(x * c - y * s, x * s + y * c) for x, y in ((reach, -arm - 1.0), (reach + 0.4, 0.0), (reach, arm + 1.0), (arm, arm))]
    ring = lambda d, z: [(x, y, z) for x, y in (inset(cross, d) if d else cross)]  # noqa: E731
    arms = solid("cross", [ring(0.0, 1.0), ring(0.0, 3.0), ring(0.6, 3.6)], m["pad"])
    return join([plain(arms, m), plain(base, m, "gloss", "pad_gloss")], "dpad")


def button(m, name):
    r = P["button_r"]
    part = lathe(name, [(r, -1.0), (r, 1.7), (r - 0.4, 2.4), (r - 1.4, 2.9), (0.0, 3.1)], m["pad_gloss"], 24)
    return printed(plain(part, m, name, "pad_gloss"), m, name, r)


def under(m):
    """The two triggers under its far edge."""
    parts = []
    for side in (-1, 1):
        shape = [(26.0, 3.0), (30.0, -3.0), (27.0, -7.5), (18.0, -6.0), (8.0, 1.0), (6.0, 6.0), (20.0, 9.0)]
        part = solid("trigger", [[(side * x, y, z) for y, z in shape] for x in (33.0, 47.0)], m["pad_gloss"])
        parts.append(plain(part, m, "gloss", "pad_gloss"))
    return parts


def lead(m, place):
    """The cable: out of the far edge, over the table through its breakaway block to the plug in the first port."""
    def black(o):
        return plain(o, m, "cable")

    def green(o):
        return plain(o, m, "plug")
    relief, foot = plugs.grommet(black, 5.4)
    ahead = place.to_3x3() @ Vector((0.0, 1.0, 0.0))
    relief, begin, way = plugs.place(relief, foot, m["pad"], place @ Vector((0.0, 25.5, 15.0)), ahead)
    port = Vector((L.PORTS["x"][0], -L.face(L.PORTS["x"][0]) + 0.6, L.PORTS["z"]))
    plug, end = plugs.xbox(green, green)
    plug, into, _ = plugs.place(plug, end, m["pad"], port, Vector((0.0, -1.0, 0.0)))
    table = CABLE + 0.2
    bend = [tuple(begin), tuple(begin + way * 7.0 + Vector((-3.0, 0.0, -4.0))), *((x, y, table) for x, y in L.PAD_LEAD),
            (into.x, into.y - 16.0, table + 8.0), (into.x, into.y - 7.0, into.z - 5.0), tuple(into)]
    path = curve(bend, 5)
    parts = relief + plug + [tube(m, path, CABLE)]
    (x, y), (xa, ya) = L.PAD_LEAD[1], L.PAD_LEAD[2]
    along = Vector((xa - x, ya - y, 0.0)).normalized()
    block = plugs.along("breakaway", [(-20.0, plugs.circle(3.4)), (-14.0, plugs.circle(3.8)), (-13.0, plugs.circle(5.6)), (13.0, plugs.circle(5.6)),
                                      (14.0, plugs.circle(3.8)), (20.0, plugs.circle(3.4))], None)
    parts += plugs.place([(black, block)], 0.0, m["pad"], Vector((x, y, 5.7)), along)[0]
    return parts


def tube(m, path, r):
    """The cable along a path."""
    points, rings, normal = [Vector(p) for p in path], [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(points):
        ahead = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * r) for a in [2 * math.pi * j / 8 for j in range(8)]])
    return plain(strip("cable", rings, m["pad"], closed=True), m, "cable")


def build(m):
    """The controller where it lies: the set's part, its light baked, and its moving parts {name: (object, place)}."""
    face, sides = body(m)
    still = sides + fixed(m) + under(m)
    moving = {name: stood(stick(m), P[name]) for name in ("left", "right")}
    moving["dpad"] = stood(dpad(m), P["dpad"])
    moving.update({name: stood(button(m, name), at) for name, at in P["buttons"].items()})
    x, y, turn = L.PAD_AT
    lie = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(P["tip"]), 4, "X")
    whole = join([face, finished(join(still, "sides"), 48.0)], "controller")
    rise = -min((lie @ v.co).z for v in whole.data.vertices)
    place = Matrix.Translation((x, y, rise)) @ lie
    whole.data.transform(place)
    parts = {name: (part, place @ at) for name, (part, at) in moving.items()}
    for part, _ in parts.values():
        part.data.transform(place)
    cable = join(lead(m, place), "lead")
    finished(cable, 50.0)
    movers = [part for part, _ in parts.values()]
    for part in movers:
        finished(part, 40.0)
    lit([whole, cable] + movers, [whole] + movers, L.YAW, L.PITCH, L.PAD_SWATCHES, (L.ATLAS, L.ATLAS), reach=10.0, strength=0.5, rays=48,
        boxes=L.BOXES, lamps=L.LAMPS)
    return join([whole, cable], "controller"), parts
