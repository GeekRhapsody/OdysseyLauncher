"""The Xbox 360 card's wireless controller, for xbox360.py: its white body with the grey band under its hollow, the sticks on their
hills, the d-pad in its collar, the silver Guide button in its ring, A, B, X and Y, BACK and START, the triggers and the battery
pack under it. The measurements are xbox360_layout.PAD's and its outline's (PAD_RIGHT); its face is in xbox360_print.py's
xbox360_parts.png. Blender's Python.
"""

import math

import bpy
from mathutils import Matrix, Vector

import xbox360_layout as L
from amiga import paint, solid
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import bevel, box, join
from nes_kit import CutSheet
from relief import Sheet, distance, inside, lathe, shade, strip
from saturn import inset, smooth_outline

P = L.PAD
ATLAS = Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
X0, X1, Y0, Y1 = L.PAD_VIEW
FACE = ATLAS.uv("face", X1 - X0, Y1 - Y0)
# Round it from above, anticlockwise: (x, y, the height the face comes down to, how wide its rounding is).
RIM = smooth_outline([p for p in reversed(L.PAD_RIGHT)] + [(-x, y, low, wide) for x, y, low, wide in L.PAD_RIGHT[1:-1]], per=2)
OUTLINE = [(x, y) for x, y, _, _ in RIM]
EDGES = list(zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]))
# Its underside: the battery pack's plate between the grips, the grips' own backs.
UNDER = [(-80.0, -42.0), (-72.0, -46.5), (-58.0, -49.8), (-44.0, -48.2), (-36.0, -44.0), (-28.0, -39.0), (-20.0, -36.0), (0.0, -35.0), (30.0, -33.0)]


def everywhere(c, n, kind):
    return True


def tinted(part, m, tone, mat="parts"):
    return coloured(part, m[mat], ATLAS, tone)


def along(table, y):
    for (y0, z0), (y1, z1) in zip(table, table[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * max(0.0, (y - y0) / (y1 - y0))
    return table[-1][1]


def edge_at(x, y):
    """The height the face comes down to and its rounding's width, near a place: the outline's own, the nearest most."""
    total = low = wide = 0.0
    for a, b, z, w in RIM:
        k = 1.0 / ((a - x) ** 2 + (b - y) ** 2 + 0.5) ** 2
        total, low, wide = total + k, low + k * z, wide + k * w
    return low / total, wide / total


def height(x, y):
    """The face's height, rounded down to its edge."""
    low, wide = edge_at(x, y)
    d = distance(EDGES, x, y) if inside(OUTLINE, x, y) else 0.0
    if d >= wide:
        return L.ridge(y)
    return low + (L.ridge(y) - low) * math.sqrt(max(0.0, 1 - (1 - d / wide) ** 2))


def hills():
    """What stands on the face, and the holes it needs there: (place, radius)."""
    hill = P["stick"]["hill"][1]
    return [(P["left"], hill), (P["right"], hill), (P["dpad"], P["cross"]["hill"][1])]


def top(m):
    holes = [[(x + r * math.cos(math.pi * k / 16), y + r * math.sin(math.pi * k / 16)) for k in range(32)] for (x, y), r in hills()]

    def keep(x, y):
        return inside(OUTLINE, x, y) and not any(inside(hole, x, y) for hole in holes)
    sheet = Sheet()
    sheet.line(OUTLINE, height, closed=True)
    for hole in holes:
        sheet.line(hole, height, closed=True)
    for d in (0.5, 1.6, 3.4, 6.0, 9.6, 14.0):               # rows near the edge, where it turns down
        lines = sheet.segments()
        for x, y in inset(OUTLINE, d):
            if keep(x, y) and distance(EDGES, x, y) > 0.9 * d and distance(lines, x, y) > 0.5 and all(math.dist((x, y), p) > 0.45 * d + 0.4 for p in sheet.points):
                sheet.points.append(Vector((x, y)))
                sheet.heights.append(height(x, y))
    sheet.fill(lambda x, y: keep(x, y) and distance(EDGES, x, y) > 16.0, height, 7.5)
    part = sheet.build("controller", keep, m["parts"])
    paint(part, m["parts"], lambda co: FACE(co.x - X0, Y1 - co.y), everywhere)
    mesh, e = part.data, 0.6                                # its curve's own normals: its triangles' would break up the light
    slopes = [((height(x - e, y) - height(x + e, y)) / (2 * e), (height(x, y - e) - height(x, y + e)) / (2 * e)) for x, y, _ in (v.co for v in mesh.vertices)]
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.normals_split_custom_set([Vector((*slopes[loop.vertex_index], 1.0)).normalized() for loop in mesh.loops])
    return part


def body(m):
    """Its sides below the face: white round the grips, the grey band in the hollow between them, and its underside."""
    count = len(RIM)

    def hollow(k):                                          # 1 in the hollow between the grips, 0 round their outsides
        x, y, _, _ = RIM[k]
        return max(0.0, min(1.0, (61.0 - abs(x)) / 8.0)) if y < -30.0 else 0.0
    out = [hollow(k) for k in range(count)]

    def row(white, grey, share):
        a, b = inset(OUTLINE, white) if white else OUTLINE, inset(OUTLINE, grey) if grey else OUTLINE
        points = []
        for k, (p, q) in enumerate(zip(a, b)):
            low, t = RIM[k][2], out[k]
            x, y = (p[i] * (1 - t) + q[i] * t for i in (0, 1))
            points.append((x, y, low + (along(UNDER, y) - low) * share))
        return points
    rows = [row(5.0, 3.0, 1.0), row(2.8, 0.6, 0.86), row(1.2, -1.8, 0.6), row(0.2, -2.8, 0.26), row(0.0, -0.4, 0.05), row(0.0, 0.0, 0.0)]
    grey = lambda k: (out[k] + out[(k + 1) % count]) / 2 > 0.5  # noqa: E731
    white = strip("side", rows, m["parts"], closed=True, keep=lambda r, k: not grey(k))
    band = strip("band", rows, m["parts"], closed=True, keep=lambda r, k: grey(k))
    ring = [(x, y) for x, y, _ in rows[0]]
    foot = CutSheet()
    foot.cut([(ring, True)], lambda x, y: along(UNDER, y))
    base = foot.build("foot", lambda x, y: inside(ring, x, y), m["parts"], flip=True)
    return [tinted(smoothed(white, 60.0), m, "white"), tinted(smoothed(band, 60.0), m, "band"), tinted(base, m, "white")]


def placed(part, at, up=0.0):
    x, y = at
    where = Vector((x, y, L.ridge(y) + up))
    part.data.transform(Matrix.Translation(where))
    return part, where


def printed(part, m, region, r):
    uv = ATLAS.uv(region, 2 * r, 2 * r)
    paint(part, m["shine"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.45)
    return part


def fixed(m):
    """What stands on it and never moves: the sticks' hills, the d-pad's collar, the Guide button in its ring."""
    parts, S, C = [], P["stick"], P["cross"]
    for at in (P["left"], P["right"]):
        (wide, _), hole, up = S["hill"], S["hole"], S["up"]
        hill = lathe("hill", [(wide + 2.2, -9.0), (wide + 0.6, -3.4), (wide - 1.4, -0.2), (hole + 3.2, 2.0), (hole + 1.4, up - 0.4), (hole + 0.6, up), (hole, up - 0.3), (hole - 0.2, up - 6.4)], m["parts"], 36)
        parts.append(placed(smoothed(tinted(hill, m, "white"), 60.0), at)[0])
        bowl = lathe("bowl", [(hole - 0.2, up - 6.4), (0.0, up - 6.6)], m["parts"], 24)
        parts.append(placed(tinted(bowl, m, "dark"), at)[0])
    (wide, _), hole, up = C["hill"], C["hole"], C["up"]
    collar = lathe("collar", [(wide + 1.0, -3.6), (wide - 0.6, -0.4), (wide - 1.8, up - 1.0), (wide - 2.8, up), (hole + 0.4, up - 0.1), (hole, up - 0.5), (hole, up - 5.0)], m["parts"], 40)
    parts.append(placed(smoothed(tinted(collar, m, "white"), 60.0), P["dpad"])[0])
    parts.append(placed(tinted(lathe("collar", [(hole, up - 5.0), (0.0, up - 5.1)], m["parts"], 24), m, "dark"), P["dpad"])[0])
    near, far = P["ring"]
    ring = lathe("ring", [(far, -0.6), (far, 0.5), (far - 0.25, 0.7), (near, 0.5), (near, -0.6)], m["shine"], 40)
    parts.append(placed(tinted(smoothed(ring, 40.0), m, "ringed", "shine"), P["guide"])[0])
    r = P["ball"]
    ball = lathe("ball", [(r, 0.3), (r * 0.9, 1.5), (r * 0.7, 2.4), (r * 0.4, 3.0), (0.0, 3.2)], m["shine"], 32)
    parts.append(placed(printed(smoothed(tinted(ball, m, "chrome", "shine"), 60.0), m, "guide", r), P["guide"])[0])
    return parts


def stick(m):
    """A stick about its foot: its glossy ball and the cap, dished in its rim."""
    S = P["stick"]
    r, high = S["cap"], S["top"]
    ball = lathe("ball", [(8.6, 0.8), (8.2, 3.2), (6.6, 5.6), (4.6, 7.0), (4.4, high - 3.6)], m["shine"], 24)
    cap = lathe("cap", [(4.4, high - 3.8), (r - 1.4, high - 3.6), (r - 0.2, high - 2.6), (r, high - 1.6), (r - 0.4, high - 0.5), (r - 1.6, high), (r - 3.0, high - 0.5), (r * 0.4, high - 1.0), (0.0, high - 1.1)], m["parts"], 32)
    return join([smoothed(tinted(cap, m, "cap"), 60.0), smoothed(tinted(ball, m, "shiny", "shine"), 60.0)], "stick")


def cross(m):
    """The d-pad about its middle: a round dish, the cross raised out of it to its rim."""
    C = P["cross"]
    r, up = C["r"], C["up"]
    dish = lathe("dish", [(r, up - 3.2), (r, up + 0.1), (r - 0.6, up + 0.7), (r - 2.4, up + 0.1), (r * 0.5, up - 0.5), (0.0, up - 0.6)], m["shine"], 36)
    shape = []
    for turn in range(4):                                   # the shoulders between the arms swell, as the patent draws them
        c, s = (1, 0, -1, 0)[turn], (0, 1, 0, -1)[turn]
        shape += [(x * c - y * s, x * s + y * c) for x, y in ((r - 0.9, -2.5), (r - 0.5, 0.0), (r - 0.9, 2.5), (7.4, 2.9), (5.6, 3.2), (4.5, 3.6), (3.85, 4.2), (3.4, 5.2))]
    at = lambda d, z: [(x, y, z) for x, y in (inset(shape, d) if d else shape)]  # noqa: E731
    arms = solid("cross", [at(0.0, up - 1.0), at(0.0, up + 1.0), at(0.5, up + 1.5)], m["shine"])
    return join([smoothed(tinted(arms, m, "cap", "shine"), 40.0), smoothed(tinted(dish, m, "shiny", "shine"), 60.0)], "dpad")


def button(m, name):
    r = P["button"]
    part = lathe(name, [(r, -1.0), (r, 1.3), (r * 0.9, 2.1), (r * 0.6, 2.7), (0.0, 3.0)], m["shine"], 28)
    return printed(smoothed(tinted(part, m, name if name in ATLAS.swatches else "dark", "shine"), 60.0), m, name, r)


def light(m):
    """Its ring's upper left quadrant, lit: controller 1."""
    near, far = P["ring"]
    turns = [math.radians(177.0 - 84.0 * k / 8) for k in range(9)]
    rows = [[(r * math.cos(a), r * math.sin(a), z) for a in turns] for r, z in ((near, 0.75), (far - 0.1, 0.85))]
    return tinted(strip("pad_light", rows, m["shine"]), m, "lit", "shine")


def beneath(m):
    """The battery pack between its grips, and its two triggers."""
    pack = box("pack", -19.5, 19.5, -34.0, 13.0, -44.0, -30.0, m["parts"])
    bevel(pack, 3.0, segments=2)
    parts = [smoothed(tinted(pack, m, "white"), 50.0)]
    for side in (-1, 1):
        shape = [(17.0, -14.0), (25.0, -14.0), (24.6, -26.0), (27.0, -37.0), (24.0, -40.0), (17.0, -39.0)]
        trigger = solid("trigger", [[(side * x, y, z) for y, z in shape] for x in (35.0, 45.0)], m["parts"])
        parts.append(tinted(trigger, m, "grey"))
    return parts


def build(m):
    """The controller where it stands or lies: the set's part, its shade baked, its moving parts {name: (part, place)}, and its
    own axes."""
    still = [top(m)] + body(m) + fixed(m) + beneath(m)
    parts = {name: placed(stick(m), P[name]) for name in ("left", "right")}
    parts["dpad"] = placed(cross(m), P["dpad"])
    parts.update({name: placed(button(m, name), at) for name, at in P["buttons"].items()})
    parts["pad_light"] = placed(light(m), P["guide"])
    lies = L.PAD_LIES if L.STANDING else L.PAD_FLAT
    turn = Matrix.Rotation(math.radians(lies["turn"]), 3, "Z") @ Matrix.Rotation(math.radians(lies["lean"]), 3, "X")
    low = min((turn @ v.co).z for part in still for v in part.data.vertices)
    x, y = lies["at"]
    place = Matrix.Translation((x, y, 0.2 - low)) @ turn.to_4x4()
    for part in still + [part for part, _ in parts.values()]:
        part.data.transform(place)
    movers = [part for name, (part, _) in parts.items() if name != "pad_light"]
    shade(still + movers, still + movers, reach=12.0, strength=0.6, rays=56, ground=0.0)
    whole = join(still, "controller")
    out = {}
    for name, (part, at) in parts.items():
        where = place @ at
        part.data.transform(Matrix.Translation(-where))
        out[name] = (part, where)
    bpy.context.view_layer.update()
    return whole, out, turn
