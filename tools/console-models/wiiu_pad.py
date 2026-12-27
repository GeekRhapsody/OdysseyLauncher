"""The Wii U card's GamePad in its play stand, for wiiu.py: its glossy front rounded to the rim measured from photographs, its matt back
with the ledge along its top and its two grips, the sticks in their bowls, the d-pad and the buttons, L, R, ZL and ZR, its screen (the
`video` material), and the bent plate it stands in. The measurements are wiiu_layout's; its printing is in wiiu_print.py's
wiiu_parts.png. Blender's Python.
"""

import math

import bmesh
from mathutils import Matrix, Vector

import wiiu_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import join, new_object
from nes_kit import CutSheet, quads
from ps4_pad import Mould
from relief import inside, lathe
from saturn import inset, smooth_outline

ATLAS, PRINT = Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES), Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
X0, X1, Y0, Y1 = L.FACE_VIEW
FACE = ATLAS.uv("face", X1 - X0, Y1 - Y0)
OUTLINE = smooth_outline([p for p in reversed(L.RIM)] + [(-x, y) for x, y in L.RIM[1:-1]], per=3)      # anticlockwise from in front
PLACE = (Matrix.Translation((*L.PAD_LIES["at"], 0.0)) @ Matrix.Rotation(math.radians(L.PAD_LIES["turn"]), 4, "Z") @ Matrix.Rotation(math.radians(-L.PAD_LIES["lean"]), 4, "X")
         @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))          # its frame's z, out of its face, is the card's -y


def every(c, n, kind):
    return True


def lay_light(obj, tone):
    """Sets how much of its colour each corner shows, tone(normal, position), as the vertex colours the launcher multiplies in."""
    mesh = obj.data
    layer = mesh.color_attributes.new(name="Shade", type="FLOAT_COLOR", domain="CORNER")
    for loop, normal in zip(mesh.loops, mesh.corner_normals):
        v = tone(Vector(normal.vector), mesh.vertices[loop.vertex_index].co)
        layer.data[loop.index].color = (v, v, v, 1.0)
    mesh.color_attributes.active_color = layer
    return obj


def lit(obj, scale=1.0, turn=PLACE.to_3x3()):
    """The studio's light on a round part (wiiu_layout.glow), each corner by the way it faces on the card; turn: from its frame."""
    return lay_light(obj, lambda n, co: min(1.0, scale * L.glow(turn @ n)))


def plain(obj):
    return lay_light(obj, lambda n, co: 1.0)


def loft(name, rings, mat):
    """An open surface through closed rings of points, facing away from their middle."""
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in ring] for ring in rings]
    for a, b in zip(verts, verts[1:]):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.normal_update()
    middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    if sum(f.normal.dot(f.calc_center_median() - middle) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return new_object(name, bm, mat)


def flipped(obj):
    obj.data.flip_normals()
    return obj


def ring(d, z):
    return [(x, y, z) for x, y in (inset(OUTLINE, d) if d else OUTLINE)]


def circle(x, y, r, n=36):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def moved(part, x, y, z=0.0):
    part.data.transform(Matrix.Translation((x, y, z)))
    return part


# ---- The shell -------------------------------------------------------------------------------------------------------------------

def front_shell(m):
    """Its glossy front: the flat face with the screen's opening and the sticks' bowls, rounded over to its rim."""
    steps = [math.radians(a) for a in range(0, 91, 10)]
    rows = [ring(L.ROUND * (1 - math.sin(a)), L.RIM_Z * (1 - math.cos(a))) for a in steps] + [ring(0.0, L.SHELL_Z)]
    edge = lit(smoothed(coloured(loft("edge", rows, m["gloss_pad"]), m["gloss_pad"], ATLAS, "gloss"), 60.0))
    groove = plain(coloured(loft("groove", [ring(0.0, L.SHELL_Z), ring(0.7, L.SHELL_Z), ring(0.7, L.SHELL_Z - 0.7)], m["matte"]), m["matte"], ATLAS, "seam"))
    w, h = (v + 0.7 for v in L.SCREEN["half"])
    opening = [(-w, -h), (w, -h), (w, h), (-w, h)]
    S = L.STICK
    bowls = [circle(way * S["at"][0], S["at"][1], S["bowl"]) for way in (-1, 1)]
    sheet = CutSheet()
    plan = [(x, y) for x, y, _ in rows[0]]
    sheet.cut([(plan, True), (opening, True)] + [(b, True) for b in bowls], lambda x, y: 0.0)
    face = sheet.build("face", lambda x, y: inside(plan, x, y) and not any(inside(hole, x, y) for hole in [opening] + bowls), m["gloss_pad"])
    paint(face, m["gloss_pad"], lambda co: FACE(co.x - X0, Y1 - co.y), every)
    parts = [edge, groove, plain(face)]
    deep = L.SCREEN["deep"]
    walls = [([(x, y, 0.0), (u, v, 0.0), (u, v, -deep), (x, y, -deep)], (-(x + u), -(y + v), 0.0)) for (x, y), (u, v) in zip(opening, opening[1:] + opening[:1])]
    parts.append(plain(coloured(quads("walls", walls, m["matte"]), m["matte"], ATLAS, "dark")))
    parts.append(plain(coloured(quads("bed", [([(*p, -deep) for p in opening], (0, 0, 1))], m["matte"]), m["matte"], ATLAS, "dark")))
    for way in (-1, 1):
        x, y = way * S["at"][0], S["at"][1]
        at = lambda r, z: [(*p, z) for p in circle(x, y, r)]  # noqa: E731, B023
        bowl = flipped(loft("bowl", [at(S["bowl"], 0.0), at(S["bowl"] - 0.7, -0.35), at(S["hole"] + 0.7, L.STICK["bowl_z"] + 0.5), at(S["hole"], S["bowl_z"])], m["gloss_pad"]))
        parts.append(lit(smoothed(coloured(bowl, m["gloss_pad"], ATLAS, "gloss"), 60.0), 0.9))
        parts.append(plain(coloured(quads("hole", [(at(S["hole"], S["bowl_z"] - 0.4), (0, 0, 1))], m["matte"]), m["matte"], ATLAS, "dark")))
        parts.append(plain(coloured(flipped(loft("hole", [at(S["hole"], S["bowl_z"]), at(S["hole"], S["bowl_z"] - 0.4)], m["matte"])), m["matte"], ATLAS, "dark")))
    return parts


def screen(m):
    """Its LCD, the video's whole frame across it."""
    w, h = L.SCREEN["half"]
    part = quads("screen", [([(-w, -h, 0.05 - L.SCREEN["deep"]), (w, -h, 0.05 - L.SCREEN["deep"]), (w, h, 0.05 - L.SCREEN["deep"]), (-w, h, 0.05 - L.SCREEN["deep"])], (0, 0, 1))], m["video"])
    paint(part, m["video"], lambda co: ((co.x + w) / (2 * w), (co.y + h) / (2 * h)), every)
    return plain(part)


def back_shell(m):
    """Its matt back, moulded to the rim, with the battery's cover on it."""
    line = [(x, y) for x, y in inset(OUTLINE, 0.25)][::2]
    mould = Mould([(x, y, L.SHELL_Z - 0.6, 7.0 if y > 40.0 else 12.0) for x, y in line], lambda a, b, x, y: L.back_z(x, y))
    height = mould.surface(None, None)
    creases = [[(-118.0, 21.5), (118.0, 21.5), (118.0, 26.0), (-118.0, 26.0)]]
    shell = mould.half(m["matte"], "back", height, [], creases, 6.4, (0.5, 1.4, 2.8, 4.8, 7.6, 11.0), True)
    parts = [lit(coloured(shell, m["matte"], ATLAS, "back"))]
    half, (y0, y1) = L.COVER["half"], L.COVER["y"]
    cover = quads("cover", [([(-half, y0, L.PLATE - 0.08), (half, y0, L.PLATE - 0.08), (half, y1, L.PLATE - 0.08), (-half, y1, L.PLATE - 0.08)], (0, 0, -1))], m["print"])
    uv = PRINT.uv("cover", 2 * half, y1 - y0)
    paint(cover, m["print"], lambda co: uv(half - co.x, y1 - co.y), every)
    return parts + [plain(cover)]


def shoulders(m):
    """L and R round its top corners, behind the glossy shell, ZL and ZR on the ledge's back."""
    parts, uv = [], ATLAS.uv("shoulder", 40.0, 18.0)
    for way in (-1, 1):
        way_round = [p for p in OUTLINE if p[0] * way > 60.0 and p[1] > 47.0]
        run = []
        for k, p in enumerate(way_round):
            a, b = Vector(way_round[max(0, k - 1)]), Vector(way_round[min(len(way_round) - 1, k + 1)])
            out = Vector(((b - a).y, -(b - a).x)).normalized()
            soft = 0.8 if k in (0, len(way_round) - 1) else 0.0
            run.append([(*(Vector(p) + out * d), z) for d, z in ((-6.0, -11.4 - soft), (0.7 - soft, -11.4 - soft), (1.4 - soft, -13.0), (0.8 - soft, -19.6 + soft), (-6.0, -21.0 + soft))])
        parts.append(lit(smoothed(coloured(solid("shoulder", run, m["matte"]), m["matte"], ATLAS, "key"), 40.0)))
        (x, y), (w, h) = L.TRIGGER["at"], L.TRIGGER["size"]
        x *= way
        plan = rounded(x, y, w, h, 3.4, 4)
        low, high = -24.0, lambda v: L.back_z(x, max(v, 28.0)) - 1.6 - 3.0 * L.swell((y + 1.0 - v) / 5.0)
        trigger = solid("trigger", [[(u, v, low) for u, v in plan], [(u, v, high(v) + 0.8) for u, v in plan], [(u, v, high(v)) for u, v in inset(plan, 0.9)]], m["matte"])
        parts.append(lit(smoothed(coloured(trigger, m["matte"], ATLAS, "key"), 40.0)))
        v0, v1 = y, y + h / 2 - 3.4                             # its face is flat between its corners' roundings
        z1, foot = high(v1) - 0.45, high(y - h / 2 + 3.4) - 0.45
        z0 = (z1 + foot) / 2
        mark = quads("mark", [([(x - 4, v0, z0), (x + 4, v0, z0), (x + 4, v1, z1), (x - 4, v1, z1)], (0, 0, -1))], m["matte"])
        column = 10.0 if way < 0 else 30.0                      # seen from behind, x runs the other way
        paint(mark, m["matte"], lambda co, c=column, x=x, v0=v0, v1=v1: uv(c + (x - co.x), 13.5 + ((v0 + v1) / 2 - co.y)), every)
        parts.append(plain(mark))
    return parts


# ---- What stands on its face ---------------------------------------------------------------------------------------------------------

def key(m, name, r, up, texture=None):
    """A round button about its foot's middle, its top printed."""
    part = smoothed(coloured(lathe(name, [(r, -2.0), (r, up - 0.8), (r - 0.25, up - 0.35), (r - 0.8, up - 0.08), (0.0, up + 0.12)], m["keys"], 30), m["keys"], ATLAS, "side"), 50.0)
    uv = ATLAS.uv(texture or name, 2 * r, 2 * r)
    paint(part, m["keys"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.6)
    return plain(part)


def dpad(m):
    long, wide, up = L.DPAD["long"] / 2, L.DPAD["wide"] / 2, L.DPAD["up"]
    plan = [(wide, -long), (wide, -wide), (long, -wide), (long, wide), (wide, wide), (wide, long), (-wide, long), (-wide, wide), (-long, wide), (-long, -wide), (-wide, -wide), (-wide, -long)]
    at = lambda d, z: [(x, y, z + 0.035 * max(abs(x), abs(y)) * (z > 0)) for x, y in (inset(plan, d) if d else plan)]  # noqa: E731
    part = solid("dpad", [at(0.0, -2.0), at(0.0, up - 0.7), at(0.5, up - 0.1)], m["keys"])
    coloured(part, m["keys"], ATLAS, "side")
    uv = ATLAS.uv("dpad", 2 * long, 2 * long)
    paint(part, m["keys"], lambda co: uv(co.x + long, long - co.y), lambda c, n, kind: n.z > 0.6)
    return plain(smoothed(part, 30.0))


def stick(m):
    """A stick about its pivot: its dome, its neck and its cap, dished."""
    S = L.STICK
    p, r, z = -S["pivot"], S["cap"], S["cap_z"] - S["pivot"]
    dome = lathe("dome", [(9.5, p - 3.6), (8.6, p - 1.6), (6.6, p - 0.1), (4.2, p + 0.7), (3.9, z - 3.2)], m["matte"], 32)
    cap = lathe("cap", [(3.9, z - 3.2), (r - 0.8, z - 3.0), (r - 0.1, z - 2.2), (r, z - 1.2), (r - 0.5, z - 0.4), (r - 1.4, z)], m["matte"], 36)
    dish = lathe("dish", [(r - 1.4, z), (r - 2.6, z - 0.15), (r - 3.3, z - 0.9), (0.0, z - 0.75)], m["matte"], 36)
    parts = [lit(smoothed(coloured(o, m["matte"], ATLAS, tone), 60.0), k) for o, tone, k in ((dome, "cap", 0.55), (cap, "cap", 1.25), (dish, "cap_top", 1.35))]
    return join(parts, "stick")


def square_key(m):
    """TV CONTROL."""
    r, up = L.SMALL_R["tv"], 1.2
    plan = rounded(0.0, 0.0, 2 * r, 2 * r, 0.9, 4)
    part = solid("tv", [[(x, y, -1.0) for x, y in plan], [(x, y, up - 0.3) for x, y in plan], [(x, y, up) for x, y in inset(plan, 0.3)]], m["keys"])
    coloured(part, m["keys"], ATLAS, "side")
    uv = ATLAS.uv("tv", 2 * r, 2 * r)
    paint(part, m["keys"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.6)
    return plain(smoothed(part, 30.0))


def stand(m):
    """The stand: one bent plate with round corners, its lip in front dipping under HOME, its tail on the table behind."""
    S, path = L.STAND, [Vector(p) for p in L.STAND["path"]]
    reach = [0.0]
    for p, q in zip(path, path[1:]):
        reach.append(reach[-1] + (q - p).length)
    (wide, deep), r, bends = S["notch"], S["corner"], reach[1:-1]
    rows = sorted({0.0, 1.5, 3.5, r[0]} | {v + d for v in bends for d in (-1.2, 1.2)} | {reach[-1] - r[1] * k for k in (1.0, 0.6, 0.3, 0.1, 0.0)})

    def at(v):
        """The plate's middle at a distance along it, and the way out of it."""
        k = min(len(path) - 2, sum(v > w for w in bends))
        way = (path[k + 1] - path[k]).normalized()
        return path[k] + way * (v - reach[k]), Vector((way.y, -way.x))

    def half(v):
        d, turn = (v, r[0]) if v < r[0] else (reach[-1] - v, r[1])
        return S["half"] - turn + math.sqrt(max(0.0, turn ** 2 - max(0.0, turn - d) ** 2))
    across = [-1.0, -0.7] + [k * wide / S["half"] for k in (-1.0, -0.75, -0.5, 0.5, 0.75, 1.0)] + [0.7, 1.0]
    rings = []
    for v in rows:
        sides = []
        for way in (1, -1):
            for t in across[::way]:
                x = t * half(v)
                dip = deep * L.swell((wide - abs(x)) / (wide * 0.5)) * max(0.0, 1 - v / r[0])
                middle, out = at(v + dip)
                y, z = middle + out * (way * S["thick"] / 2)
                sides.append((x, y, z))
        rings.append(sides)
    return lit(smoothed(coloured(solid("stand", rings, m["matte"]), m["matte"], ATLAS, "stand"), 40.0), 0.9)


def build(m):
    """The GamePad where it stands: its part of the set, its moving parts {name: (part, place)}, and the way its face looks."""
    still = front_shell(m) + [screen(m)] + back_shell(m) + shoulders(m) + [stand(m), moved(square_key(m), *L.SMALL["tv"])]
    for name in ("plus", "minus", "power"):
        still.append(moved(key(m, name, L.SMALL_R[name], 1.9 if name != "power" else 1.2), *L.SMALL[name]))
    for name in "xy":
        still.append(moved(key(m, name, L.KEY["r"], L.KEY["up"]), *L.KEYS[name]))
    sx, sy = L.STICK["at"]
    parts = {name: (stick(m), Vector((way * sx, sy, L.STICK["pivot"]))) for name, way in (("left", -1), ("right", 1))}
    parts["dpad"] = (dpad(m), Vector((*L.DPAD["at"], 0.0)))
    parts["home"] = (key(m, "home", L.SMALL_R["home"], 0.9), Vector((*L.SMALL["home"], 0.0)))
    for name in "ab":
        parts[name] = (key(m, name, L.KEY["r"], L.KEY["up"]), Vector((*L.KEYS[name], 0.0)))
    whole = join(still, "gamepad")
    low = min((PLACE @ v.co).z for v in whole.data.vertices)
    place = Matrix.Translation((0.0, 0.0, -low)) @ PLACE
    whole.data.transform(place)
    out = {}
    for name, (part, at) in parts.items():
        where = place @ at
        part.data.transform(Matrix.Translation(-where) @ place @ Matrix.Translation(at))
        out[name] = (part, where)
    return whole, out, place.to_3x3() @ Vector((0.0, 0.0, 1.0))
