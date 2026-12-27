"""The PlayStation 4 card's DualShock 4, for ps4.py: its two halves moulded to the rim measured from photographs, the d-pad's and
the buttons' flat discs, the touchpad, the sticks on their pods, SHARE, OPTIONS and the PS button, the shoulder buttons and
triggers, and the light bar on its far edge. The measurements are ps4_layout's; its face is in ps4_print.py's ps4_parts.png.
Blender's Python.
"""

import math

import bpy
from mathutils import Matrix, Vector

import ps4_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import join
from relief import Sheet, distance, inside, lathe, shade, strip
from saturn import inset, smooth_outline

P = L.PAD
ATLAS = Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
X0, X1, Y0, Y1 = L.PAD_VIEW
FACE = ATLAS.uv("face", X1 - X0, Y1 - Y0)
# Round it from above, anticlockwise: (x, y, z, how wide its rounding is).
RIM = smooth_outline([p for p in reversed(L.RIM)] + [(-x, y, z, wide) for x, y, z, wide in L.RIM[1:-1]], per=2)


def everywhere(c, n, kind):
    return True


def tinted(part, m, tone, mat="pad"):
    return coloured(part, m[mat], ATLAS, tone)


def circle(x, y, r, n=32):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


class Mould:
    """A controller's two halves: smooth across the middle and down the grips, rounded to its rim. rim: round it from above,
    anticlockwise, (x, y, z, how wide its rounding is); blend(middle, grip, x, y): a half's height inside it."""

    def __init__(self, rim, blend):
        self.rim, self.blend = rim, blend
        self.outline = [(x, y) for x, y, _, _ in rim]
        self.edges = list(zip(self.outline, self.outline[1:] + self.outline[:1]))

    def surface(self, middle, grip):
        """The height of a half: its own across the middle and down the grips, rounded to the rim."""
        def height(x, y):
            total = low = wide = 0.0
            for a, b, z, w in self.rim:
                k = 1.0 / ((a - x) ** 2 + (b - y) ** 2 + 0.5) ** 2
                total, low, wide = total + k, low + k * z, wide + k * w
            low, wide = low / total, wide / total
            d = distance(self.edges, x, y) if inside(self.outline, x, y) else 0.0
            flat = self.blend(middle, grip, x, y)
            return flat if d >= wide else low + (flat - low) * math.sqrt(max(0.0, 1 - (1 - d / wide) ** 2))
        return height

    def half(self, mat, name, height, holes, lines, step, rows, flip):
        """One of its halves: a moulded sheet from the rim, with closer rows where it turns down to it."""
        def keep(x, y):
            return inside(self.outline, x, y) and not any(inside(hole, x, y) for hole in holes)
        sheet = Sheet()
        sheet.line(self.outline, [z for _, _, z, _ in self.rim], closed=True)
        for ring in holes + lines:
            sheet.line(ring, height, closed=True)
        for d in rows:
            edges = sheet.segments()
            for x, y in inset(self.outline, d):
                if keep(x, y) and distance(self.edges, x, y) > 0.9 * d and distance(edges, x, y) > 0.5 and all(math.dist((x, y), p) > 0.45 * d + 0.4 for p in sheet.points):
                    sheet.points.append(Vector((x, y)))
                    sheet.heights.append(height(x, y))
        sheet.fill(lambda x, y: keep(x, y) and distance(self.edges, x, y) > rows[-1] * 1.15, height, step)
        part = sheet.build(name, keep, mat, flip=flip)
        mesh, e, way = part.data, 0.6, -1.0 if flip else 1.0    # its curve's own normals: its triangles' would break up the light
        normals = []
        for x, y, z in (v.co for v in mesh.vertices):
            dx, dy = (height(x + e, y) - height(x - e, y)) / (2 * e), (height(x, y + e) - height(x, y - e)) / (2 * e)
            normals.append(Vector((-dx * way, -dy * way, way)).normalized())
        for k, (x, y, _, _) in enumerate(self.rim):             # along the rim both halves face straight out
            a, b = self.outline[k - 1], self.outline[(k + 1) % len(self.rim)]
            out = Vector((b[1] - a[1], a[0] - b[0], 0.0)).normalized()
            nearest = min(range(len(mesh.vertices)), key=lambda i: (mesh.vertices[i].co.x - x) ** 2 + (mesh.vertices[i].co.y - y) ** 2)
            normals[nearest] = out
        for p in mesh.polygons:
            p.use_smooth = True
        mesh.normals_split_custom_set([normals[loop.vertex_index] for loop in mesh.loops])
        return part


MOULD = Mould(RIM, L.blend)
TOP, UNDER = MOULD.surface(L.MIDDLE, L.GRIP), MOULD.surface(L.UNDER_MIDDLE, L.UNDER_GRIP)


def shell(m):
    pods = [circle(way * P["stick"][0], P["stick"][1], 12.0, 24) for way in (-1, 1)]      # under the pods, for their bowls
    discs = [[p for p in circle(way * P["disc"], 0.0, P["disc_r"] + 0.3, 40)] for way in (-1, 1)]
    top = MOULD.half(m["pad"], "face", TOP, pods, discs, 7.0, (0.5, 1.6, 3.4, 6.0, 9.6, 14.0), False)
    paint(top, m["pad"], lambda co: FACE(co.x - X0, Y1 - co.y), everywhere)
    under = MOULD.half(m["pad"], "under", UNDER, [], [], 11.0, (0.8, 2.8, 6.4, 12.0), True)
    return [top, tinted(under, m, "body")]


def on_face(x, y, up=0.0):
    return Vector((x, y, TOP(x, y) + up))


def moved(part, where):
    part.data.transform(Matrix.Translation(where))
    return part


def raised(m, outline, low, high, tone, name="raised", mat="pad", soft=0.5):
    """A button's block: its outline from low to high, its top edge rounded."""
    ring = lambda d, z: [(x, y, z) for x, y in (inset(outline, d) if d else outline)]  # noqa: E731
    return smoothed(tinted(solid(name, [ring(0.0, low), ring(0.0, high - soft), ring(soft * 0.35, high - soft * 0.3), ring(soft, high)], m[mat]), m, tone, mat), 50.0)


def touchpad(m):
    """The touchpad, a shade proud of the face it follows, over its far edge."""
    half_, low, high = P["touch"]
    r, up = P["touch_r"], 0.9
    corner = [(half_ - r + r * math.cos(a), low + r - r * math.sin(a)) for a in [math.radians(v) for v in (0, 30, 60, 90)]]
    plan = [(half_, high - 1.6)] + corner + [(-x, y) for x, y in reversed(corner)] + [(-half_, high - 1.6)]
    at = lambda d, z: [(x, y, L.along(L.MIDDLE, y) + z) for x, y in (inset(plan, d) if d else plan)]  # noqa: E731
    part = solid("touchpad", [at(0.0, -1.5), at(0.0, up - 0.35), at(0.35, up)], m["pad"])
    tinted(part, m, "dark")
    paint(part, m["pad"], lambda co: FACE(co.x - X0, Y1 - co.y), lambda c, n, kind: n.z > 0.5)
    return smoothed(part, 30.0)


def fixed(m):
    """What stands on it and never moves: the pods, the touchpad, SHARE, OPTIONS, the PS button, the shoulders and the unlit
    light bar."""
    parts = [touchpad(m)]
    x, y = P["stick"]
    rows, hole = P["pod"], P["hole"]
    for way in (-1, 1):
        profile = [(rows[0][0] - 4.4, rows[0][1] - 4.0), (rows[0][0] - 1.2, rows[0][1] - 2.0), rows[0], rows[1], ((rows[1][0] * 2 + rows[2][0]) / 3, (rows[1][1] + rows[2][1] * 2) / 3),
                   rows[2], (rows[3][0] + 0.5, rows[3][1] - 0.1), rows[3], (hole, rows[3][1] - 0.5), (hole - 0.3, rows[3][1] - 7.0)]
        parts.append(moved(smoothed(tinted(lathe("pod", profile, m["pad"], 40), m, "body"), 32.0), Vector((way * x, y, 0.0))))
        ring = lathe("ring", [(rows[2][0] - 0.1, rows[2][1] + 0.08), (rows[3][0] + 0.5, rows[3][1])], m["pad"], 40)
        parts.append(moved(smoothed(tinted(ring, m, "ring"), 40.0), Vector((way * x, y, 0.0))))
        parts.append(moved(tinted(lathe("bowl", [(hole - 0.3, rows[3][1] - 7.0), (0.0, rows[3][1] - 7.1)], m["pad"], 24), m, "dark"), Vector((way * x, y, 0.0))))
    (sx, sy), (w, h) = P["share"], P["small"]
    for way in (-1, 1):
        pill = raised(m, rounded(0.0, 0.0, w, h, w / 2 - 0.05, 4), -1.6, 0.9, "key", "pill")
        slope = Matrix.Rotation(math.atan((TOP(sx, sy + 3) - TOP(sx, sy - 3)) / 6), 4, "X")
        pill.data.transform(slope)
        parts.append(moved(pill, on_face(way * sx, sy)))
    (px, py), r = P["ps"], P["ps_r"]
    ball = lathe("ps", [(r, -2.0), (r, 0.2), (r - 0.4, 0.6), (r * 0.6, 0.85), (0.0, 0.95)], m["shine"], 32)
    smoothed(tinted(ball, m, "dark", "shine"), 50.0)
    uv = ATLAS.uv("ps", 2 * r, 2 * r)
    paint(ball, m["shine"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.45)
    ball.data.transform(Matrix.Rotation(math.radians(9.0), 4, "X"))
    parts.append(moved(ball, on_face(px, py)))
    return parts + shoulders(m) + [light(m, "unlit", 0.25)]


def shoulders(m):
    """L1 and R1 across its far corners, and the triggers under them."""
    parts = []
    for way in (-1, 1):
        def bent(name, rings, tone):
            """rings: (x, the profile's reach, its rise) at stations across; profile: (y, z)."""
            part = solid(name, [[(way * x, y, z) for y, z in ring] for x, ring in rings], m["pad"])
            return smoothed(tinted(part, m, tone), 48.0)
        bumper = lambda k: [(20.0, -5.2), (24.6, -5.4 - 0.6 * k), (27.2 - k, -7.4 - k), (28.0 - 1.4 * k, -10.6), (27.6 - k, -15.6), (20.0, -15.6)]  # noqa: E731
        parts.append(bent("bumper", [(33.4, bumper(1.8)), (35.6, bumper(0.6)), (41.0, bumper(0.0)), (51.0, bumper(0.0)), (57.0, bumper(1.0)), (59.6, bumper(2.6))], "shoulder"))
        trigger = lambda k: [(14.0, -16.4), (27.4 - k, -16.4), (28.6 - k, -21.0), (29.4 - k, -28.0), (31.6 - 1.4 * k, -34.6 + k), (30.6 - 1.4 * k, -37.4 + 1.5 * k), (27.0 - k, -36.6 + 1.5 * k), (20.0, -29.0), (14.0, -26.0)]  # noqa: E731
        parts.append(bent("trigger", [(35.6, trigger(2.4)), (37.8, trigger(0.7)), (42.0, trigger(0.0)), (50.0, trigger(0.0)), (54.6, trigger(0.7)), (57.0, trigger(2.4))], "shoulder"))
    return parts


def light(m, tone, out):
    """The light bar across its far edge, a lens tapering to its ends, out proud of it."""
    half_, high, low = P["light"]
    xs = [half_ * k / 8 for k in range(-8, 9)]

    def row(t):
        points = []
        for x in xs:
            k = math.sqrt(max(0.0, 1 - (abs(x) / half_) ** 2.4))
            z = high - 0.6 * (1 - k) + (low - high) * t * (0.12 + 0.88 * k)
            points.append((x, 23.5 + out + 0.5 * (abs(x) / half_) ** 3, z))
        return points
    return tinted(strip("light", [list(reversed(row(t))) for t in (1.0, 0.5, 0.0)], m["pad"]), m, tone)


# ---- What moves --------------------------------------------------------------------------------------------------------------

def stick(m):
    """A stick about its foot: its neck and its cap, dished in its rim."""
    r, z = P["cap"], P["cap_z"]
    cap = lathe("cap", [(3.8, -5.0), (4.2, z - 5.2), (r - 1.6, z - 4.4), (r - 0.2, z - 3.2), (r, z - 1.9), (r - 0.4, z - 0.6), (r - 1.5, z), (r - 2.6, z - 0.25)], m["pad"], 32)
    dish = lathe("dish", [(r - 2.6, z - 0.25), (r - 3.5, z - 0.9), (r * 0.35, z - 0.7), (0.0, z - 0.65)], m["pad"], 32)
    return join([smoothed(tinted(cap, m, "cap"), 60.0), smoothed(tinted(dish, m, "cap_top"), 60.0)], "stick")


def dpad(m):
    """The d-pad about its middle: four keys that rise to their ends."""
    keys, up = [], P["key"]["up"]
    for turn in range(4):
        c, s = (1, 0, -1, 0)[turn], (0, 1, 0, -1)[turn]
        shape = L.key_shape()
        at = lambda d, z: [(u * c - v * s, u * s + v * c, z - (0.9 * (1 - u / P["key"]["far"]) if z > 1.0 else 0.0)) for u, v in (inset(shape, d) if d else shape)]  # noqa: E731, B023
        keys.append(smoothed(tinted(solid("key", [at(0.0, -1.0), at(0.0, up - 0.6), at(0.35, up - 0.15), at(1.0, up)], m["shine"]), m, "key", "shine"), 45.0))
    return join(keys, "dpad")


def button(m, name):
    r, up = P["button_r"], P["button_up"]
    part = lathe(name, [(r, -1.5), (r, up - 0.5), (r - 0.4, up - 0.1), (r - 1.0, up + 0.05), (0.0, up + 0.1)], m["shine"], 28)
    smoothed(tinted(part, m, "key", "shine"), 50.0)
    uv = ATLAS.uv(name, 2 * r, 2 * r)
    paint(part, m["shine"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.7)
    return part


def lit(objects, turn):
    """Bakes the light on its round parts (ps4_layout.glow) over their shade."""
    for obj in objects:
        mesh = obj.data
        layer = mesh.color_attributes["Shade"]
        for loop, normal in zip(mesh.loops, mesh.corner_normals):
            v = layer.data[loop.index].color[0] * L.glow(turn @ Vector(normal.vector))
            layer.data[loop.index].color = (v, v, v, 1.0)


def build(m):
    """The controller where it lies: its part of the set, its moving parts {name: (part, place)}, and the way its face looks."""
    still = shell(m) + fixed(m)
    d, b, (sx, sy) = P["disc"], P["button"], P["stick"]
    parts = {name: (stick(m), Vector((way * sx, sy, 0.0))) for name, way in (("left", -1), ("right", 1))}
    parts["dpad"] = (dpad(m), Vector((-d, 0.0, 0.0)))
    for name, (u, v) in dict(triangle=(0, b), circle=(b, 0), cross=(0, -b), square=(-b, 0)).items():
        parts[name] = (button(m, name), Vector((d + u, v, 0.0)))
    parts["pad_light"] = (light(m, "lit", 0.45), Vector((0.0, 0.0, 0.0)))
    for part, where in parts.values():
        moved(part, where)
    lies = L.PAD_LIES
    turn = Matrix.Rotation(math.radians(lies["turn"]), 3, "Z") @ Matrix.Rotation(math.radians(lies["lean"]), 3, "X")
    low = min((turn @ v.co).z for part in still for v in part.data.vertices)
    x, y = lies["at"]
    place = Matrix.Translation((x, y, -L.FEET["high"] - low)) @ turn.to_4x4()
    movers = [part for name, (part, _) in parts.items() if name != "pad_light"]
    bpy.context.view_layer.update()
    shade(still + movers, still + movers, reach=11.0, strength=0.62, rays=48)
    lit(still + movers, turn)
    shade([parts["pad_light"][0]], still, strength=0.0)
    whole = join(still, "controller")
    whole.data.transform(place)
    out = {}
    for name, (part, at) in parts.items():
        where = place @ at
        part.data.transform(Matrix.Translation(-where) @ place)
        out[name] = (part, where)
    return whole, out, turn @ Vector((0.0, 0.0, 1.0))
