"""The Super Nintendo's and Super Famicom's controller, for snes.py: its two halves with the seam between them, its face with
the cross in its hole, SELECT's and START's pills, X, Y, A and B in their grey disc, the shoulder buttons, and its back with
its five screws. The measurements are snes_layout.PAD's; the printing is snes_print.py's <kind>_pad.png, projected from
above. Blender's Python.
"""

import math

import bmesh
from mathutils import Matrix, Vector

import snes_layout as L
from amiga import paint, solid
from card import Atlas, coloured, curve, smoothed
from clip import Pose, phase, smooth
from mega_drive_cartridge import new_object
from nes_kit import CutSheet, well
from relief import inside, lathe, shade, strip
from saturn import inset

P = L.PAD
ATLAS = Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
ROUGHNESS = dict(pad=0.55, gloss=0.3)
LEFT, RIGHT, NEAR, FAR = L.PAD_VIEW
FACE = ATLAS.uv("face", RIGHT - LEFT, FAR - NEAR)
LYING = math.degrees(math.atan2(P["back"][-2][1] - P["back"][1][1], P["back"][-2][0] - P["back"][1][0]))   # its back's slope


def tinted(part, m, tone, mat="pad"):
    return coloured(part, m[mat], ATLAS, tone)


def along(table, y):
    """A height off a table of (y, height)."""
    if y <= table[0][0]:
        return table[0][1]
    for (y0, z0), (y1, z1) in zip(table, table[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return table[-1][1]


def face_z(y):
    return along(P["face"], y)


def back_z(y):
    return along(P["back"], y)


def outline():
    """Its plan, anticlockwise from its waist's left end: the straight edge near the player, a grip's circle, the back edge,
    the other grip."""
    (cx, r), low, f = P["circle"], P["waist"], P["fillet"]
    away = math.sqrt((r + f) ** 2 - (low - f) ** 2)           # the fillet's middle, across from the grip's
    turn = math.atan2(low - f, -away)                         # from the grip's middle to it: where the two meet
    fillet = [(cx - away + f * math.sin(a), low - f + f * math.cos(a)) for a in [(-math.pi / 2 - turn) * k / 5 for k in range(6)]]
    grip = [(cx + r * math.cos(a), r * math.sin(a)) for a in [turn + (2.5 * math.pi - turn - 2 * math.pi) * k / 32 for k in range(1, 33)]]
    back = [(cx * k, r) for k in (0.62, 0.31)]
    right = fillet + grip + back
    waist = [(0.0, low)]
    return waist + right + [(0.0, r)] + [(-x, y) for x, y in reversed(right)]


OUTLINE = outline()


def ring(by, height):
    """The outline brought in, each point at height(y)."""
    return [(x, y, height(y)) for x, y in (inset(OUTLINE, by) if by else OUTLINE)]


def disc(at, r, count=32):
    return [(at[0] + r * math.cos(2 * math.pi * k / count), at[1] + r * math.sin(2 * math.pi * k / count)) for k in range(count)]


def pill(at, r, steps=5):
    """SELECT's or START's outline: a stadium, turned."""
    half, turn = P["pills"]["half"], math.radians(P["pills"]["turn"])
    points = [(half * way + r * math.cos(a), r * math.sin(a)) for way, a0 in ((1, -90), (-1, 90))
              for a in [math.radians(a0 + 180 * k / steps) for k in range(steps + 1)]]
    return [(at[0] + x * math.cos(turn) - y * math.sin(turn), at[1] + x * math.sin(turn) + y * math.cos(turn)) for x, y in points]


def cross(reach, half, r):
    """The cross's outline about its middle, its arms' corners rounded."""
    k = r * 0.3
    arm = [(reach - r, -half), (reach - k, -half + k), (reach, -half + r), (reach, half - r), (reach - k, half - k), (reach - r, half), (half, half)]
    return [(x * c - y * s, x * s + y * c) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)) for x, y in arm]


def moved(points, at):
    return [(x + at[0], y + at[1]) for x, y in points]


def sides(m):
    """Its two halves' sides, the seam between them, their edges rounded."""
    e, b, seam = P["face_edge"], P["back_edge"], P["seam"]
    down = lambda d: lambda y: face_z(y) - d  # noqa: E731
    up = lambda d: lambda y: back_z(y) + d  # noqa: E731
    at = lambda z: lambda y: z  # noqa: E731
    under = [ring(b * (1 - math.sin(math.radians(a))), up(b * (1 - math.cos(math.radians(a))))) for a in (0, 25, 50, 90)]
    over = [ring(e * (1 - math.cos(math.radians(a))), down(e * (1 - math.sin(math.radians(a))))) for a in (0, 30, 60, 90)]
    case = strip("pad_back", under + [ring(0.0, at(seam - 0.3))], m["pad"], closed=True)
    line = strip("pad_seam", [ring(0.0, at(seam - 0.3)), ring(0.45, at(seam - 0.2)), ring(0.45, at(seam + 0.2)), ring(0.0, at(seam + 0.3))], m["pad"], closed=True)
    front = strip("pad_front", [ring(0.0, at(seam + 0.3))] + over, m["pad"], closed=True)
    return [smoothed(tinted(case, m, "pad"), 40.0), tinted(line, m, "seam"), smoothed(tinted(front, m, "pad"), 40.0)]


def sheet(name, m, rim, holes, height, step, flip=False):
    """The face or the back: a sheet inside rim with holes in it."""
    keep = lambda x, y: inside(rim, x, y) and not any(inside(h, x, y) for h in holes)  # noqa: E731
    s = CutSheet()
    s.cut([(rim, True)] + [(h, True) for h in holes], lambda x, y: height(y))
    s.fill(keep, lambda x, y: height(y), step)
    return smoothed(s.build(name, keep, m["pad"], flip=flip), 40.0)


def shell(m):
    """Its case: the sides, the face with its holes, the back with its screws' holes."""
    q = P["pills"]
    at = P["cross"]["at"]
    holes = [moved(cross(*P["cross"]["hole"], 1.3), at)] + [pill(q[n], q["hole"]) for n in ("select", "start")]
    holes += [disc(c, P["hole"]) for c in P["buttons"].values()]
    face = sheet("pad_face", m, inset(OUTLINE, P["face_edge"]), holes, face_z, 7.0)
    paint(face, m["pad"], lambda co: FACE(co.x - LEFT, FAR - co.y), lambda c, n, kind: True)
    parts = sides(m) + [face]
    tint = lambda o, mat, tone: tinted(o, m, tone)  # noqa: E731
    for hole in holes:
        parts += well(hole, lambda x, y, d: (x, y, face_z(y) + d), 5.5, m["pad"], "dark", "dark", tint=tint)
    screws = [disc(c, P["screw"], 16) for c in P["screws"]]
    x0, x1, y0, y1 = P["under"]
    back = sheet("pad_under", m, inset(OUTLINE, P["back_edge"]), screws, back_z, 8.0, flip=True)
    tinted(back, m, "pad")
    view = ATLAS.uv("under", x1 - x0, y1 - y0)
    panel = CutSheet()
    panel.cut([([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], True)] + [([(x0, y), (x1, y)], False) for y in (11.0, 16.3)], lambda x, y: back_z(y) - 0.03)
    label = panel.build("pad_panel", lambda x, y: True, m["pad"], flip=True)
    paint(label, m["pad"], lambda co: view(x1 - co.x, y1 - co.y), lambda c, n, kind: True)
    parts += [back, label]
    for hole in screws:                                      # seen from behind, so its outline runs the other way
        parts += well(list(reversed(hole)), lambda x, y, d: (x, y, back_z(y) - d), 5.0, m["pad"], "well", "dark", tint=tint)
    return parts


def shoulders(m):
    """L and R: a piece of the outline each, standing out of the back edge."""
    q, parts = P["shoulders"], []
    (x0, x1), (z0, z1), out = q["x"], q["z"], q["out"]
    edge = sorted((x, y) for x, y in OUTLINE if y > 0 and x0 < x < x1)
    (cx, r) = P["circle"]
    on = lambda x: r if x <= cx else math.sqrt(r * r - (x - cx) ** 2)  # noqa: E731
    line = [(x0, on(x0))] + edge + [(x1, on(x1))]
    for side in (1, -1):
        rows = []
        for z, by in ((z0, -0.5), (z0, out - 0.7), (z0 + 0.7, out), (z1 - 0.7, out), (z1, out - 0.7), (z1, -0.5)):
            row = []
            for i, (x, y) in enumerate(line):
                n = Vector((max(0.0, x - cx), y)).normalized()
                d = min(by, 0.4) if i in (0, len(line) - 1) else by
                row.append((side * (x + n.x * d), y + n.y * d, z))
            rows.append(row if side < 0 else row[::-1])
        parts.append(smoothed(tinted(strip("shoulder", rows, m["pad"]), m, "shoulder"), 40.0))
    return parts


def cable(m, points):
    """The cable: a tube along a smooth path through points."""
    path = [Vector(p) for p in curve(points, n=5)]
    rows, normal = [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(path):
        way = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        normal = (normal - way * normal.dot(way)).normalized()
        other = way.cross(normal)
        rows.append([tuple(p + (normal * math.cos(a) + other * math.sin(a)) * P["wire"]) for a in [2 * math.pi * j / 8 for j in range(8)]])
    tube = strip("cable", rows, m["pad"], closed=True)
    bm = bmesh.new()
    bm.from_mesh(tube.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return smoothed(tinted(new_object("cable", bm, m["pad"]), m, "cable"), 60.0)


def buttons(m):
    """The parts that move, each about its place on the face: {name: (part, place)}."""
    out = {}
    q = P["cross"]
    reach, half = q["own"]
    shape = cross(reach, half, 1.0)
    arms = solid("cross", [[(x, y, z) for x, y in (inset(shape, by) if by else shape)]
                           for by, z in ((0.0, -2.6), (0.0, q["up"] - 0.9), (0.25, q["up"] - 0.25), (0.8, q["up"]))], m["pad"])
    tinted(arms, m, "rubber")
    view = ATLAS.uv("cross", 2 * reach, 2 * reach)
    paint(arms, m["pad"], lambda co: view(co.x + reach, reach - co.y), lambda c, n, kind: n.z > 0.9)
    out["cross"] = (arms, q["at"])
    q = P["pills"]
    for name in ("select", "start"):
        own = pill((0.0, 0.0), q["own"])
        part = solid(name, [[(x, y, z) for x, y in (inset(own, by) if by else own)] for by, z in ((0.0, -2.6), (0.0, q["up"] - 0.4), (0.4, q["up"]))], m["pad"])
        out[name] = (tinted(part, m, "rubber"), q[name])
    r, up = P["button"], P["up"]
    for name, at in P["buttons"].items():
        part = lathe(name, [(r, -2.6), (r, up - 0.8), (r - 0.25, up - 0.3), (r - 0.8, up), (r * 0.5, up + 0.25), (0.0, up + 0.35)], m["gloss"], 32)
        out[name] = (tinted(part, m, name, "gloss"), at)
    return {name: (smoothed(part, 40.0), Vector((*at, face_z(at[1])))) for name, (part, at) in out.items()}


def controller(m):
    """The controller lying on its back in front of the console. Returns its fixed parts, its moving ones ({name: (part,
    place)}), and where its cable leaves it and which way."""
    fixed, moving = shell(m) + shoulders(m), buttons(m)
    shade(fixed, fixed, reach=10.0, strength=0.6, rays=56)
    shade([part for part, _ in moving.values()], [], strength=0.0)
    spin = Matrix.Rotation(math.radians(L.PAD_AT["turn"]), 4, "Z") @ Matrix.Rotation(math.radians(-LYING), 4, "X")
    low = min((spin @ v.co).z for part in fixed for v in part.data.vertices)
    place = Matrix.Translation((*L.PAD_AT["at"], 0.1 - low)) @ spin
    for part in fixed:
        part.data.transform(place)
    out = {}
    for name, (part, at) in moving.items():
        part.data.transform(spin.to_3x3().to_4x4())
        out[name] = (part, place @ at)
    x, z = P["cable"]
    way = spin.to_3x3() @ Vector((0.0, 1.0, 0.0))
    return fixed, out, place @ Vector((x, P["circle"][1] - 2.0, z)), way


def press(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 6 + hold)))


def play(f, f0, f1):
    """The controller played from f0 to f1: START, then the cross rocking while the buttons fire."""
    t = phase(f, f0 + 8, f1)
    k = math.sin(math.pi * t)
    poses = {"start": Pose(z=-0.5 * press(f, f0)), "cross": Pose(pitch=4.0 * k * math.sin(6 * math.pi * t), roll=4.0 * k * math.cos(4 * math.pi * t))}
    for name, times in dict(b=(14, 34, 62, 92), y=(24, 46, 78), a=(40, 70, 104), x=(54, 86)).items():
        poses[name] = Pose(z=-1.3 * max(press(f, f0 + at) for at in times))
    return poses
