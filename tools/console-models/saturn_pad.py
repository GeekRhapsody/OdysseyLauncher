"""The Saturn card's controllers, for saturn.py: the large one Europe's first Saturn came with (MK-80301: its glossy
plate, the dished D-pad with its four pips in its own dish, the six buttons in a round hollow, the grey L and R let into
its back), and with saturnjp Japan's smaller one (HSS-0101: a cross on its D-pad's disc, L and R standing out of its
back). The measurements are saturn_layout.PAD's, the printing saturn_pad_print.py's part of the `media` texture,
projected from above. Blender's Python.
"""

import math

import bmesh
from mathutils import Matrix, Vector

import plugs
import saturn_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, curve, smoothed
from mega_drive_cartridge import join, new_object
from relief import Sheet, distance, inside, lathe, shade, strip
from saturn import inset

P = L.PAD
MEDIA = Atlas(L.ATLAS, L.MEDIA)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def pad_uv(co):
    x0, x1, y0, y1 = L.PAD_VIEW
    return MEDIA.uv("pad", x1 - x0, y1 - y0)(co.x - x0, y1 - co.y)


def printed(part, mat, at=(0.0, 0.0)):
    """A part in what is printed under it, `at` its place in the controller's frame."""
    paint(part, mat, lambda co: pad_uv(Vector((co.x + at[0], co.y + at[1], 0.0))), lambda c, n, kind: True)
    return part


def plain(part, mat, tone):
    spot = pad_uv(Vector((*L.PAD_SPOTS[tone], 0.0)))
    paint(part, mat, lambda co: spot, lambda c, n, kind: True)
    return part


def circle(at, r, count=40):
    return [(at[0] + r * math.cos(2 * math.pi * k / count), at[1] + r * math.sin(2 * math.pi * k / count))
            for k in range(count)]


# ---- The body --------------------------------------------------------------------------------------------------------

def outline():
    """The controller's outline, anticlockwise from above, a point every 5 mm or less."""
    return L.rounded_off(L.mirrored(P["outline"]), 0, 5.0)


def face_z(x, y):
    """The face's height before its edge is rounded and its dishes are pressed in."""
    return L.curve_at(P["ridge"], y) - P["fall"] * x * x


def normal(x, y):
    """Which way the face looks at a point."""
    dx, dy = (face_z(x + 4, y) - face_z(x - 4, y)) / 8.0, (face_z(x, y + 4) - face_z(x, y - 4)) / 8.0
    return Vector((-dx, -dy, 1.0)).normalized()


def dish(at, x, y, deep):
    """The height of a dish's floor: flat, deep under the face at its middle."""
    n = normal(*at)
    return face_z(*at) - deep - (n.x * (x - at[0]) + n.y * (y - at[1])) / n.z


def seat_z(x, y):
    """The height of what a button stands on."""
    if P["hollow"] and math.dist((x, y), P["hollow"][0]) < P["hollow"][1]:
        return min(face_z(x, y), dish(P["hollow"][0], x, y, 1.6))
    return face_z(x, y)


def seam_z(x, y):
    """The seam between its two halves, under the face's edge; the grips' tips are thinner."""
    return face_z(x, y) - P["thick"] + 4.0 * min(1.0, max(0.0, (-30.0 - y) / 12.0))


def dishes(top):
    """The lines pressed into the face: the D-pad's dish, START's recess and, on Europe's, the buttons' hollow and the
    glossy plate's edge; each (outline, its height)."""
    at, _, wide = P["dpad"]
    (sx, sy), (sw, sh), _ = P["start"]
    recess = rounded(sx, sy, sw, sh, sh / 2 - 0.4, 5)
    lines = [(circle(at, wide), top), (circle(at, wide * 0.74), lambda x, y: dish(at, x, y, 3.4)),
             (recess, top), (inset(recess, 1.0), lambda x, y: top(x, y) - 1.4)]
    if P["hollow"]:
        middle, r = P["hollow"]
        lines += [(circle(middle, r), top),
                  (circle(middle, r - 1.8), lambda x, y: min(top(x, y), dish(middle, x, y, 1.6))),
                  (L.rounded_off(L.mirrored(P["plate"]), 3), top)]
    return lines


def shoulder_ends(sheet, top):
    """The lines where L and R meet the rest of the face, either side."""
    for s in (-1, 1):
        for a, b in (P["shoulder"][:2], P["shoulder"][-2:]):
            n = Vector(b) - Vector(a)
            sheet.line([(s * (a[0] + n.x * t), a[1] + n.y * t) for t in (0.08, 0.5, 0.92)], top)


def face(m, around):
    """The face, its edge rounded, with its dishes; and its height at a point before they are pressed in."""
    edges, e = list(zip(around, around[1:] + around[:1])), P["edge"]

    def top(x, y):
        d = min(e, distance(edges, x, y))
        return face_z(x, y) - e + math.sqrt(max(0.0, e * e - (e - d) ** 2))
    sheet = Sheet()
    sheet.line(around, top, closed=True)
    for ring, height in dishes(top):
        sheet.line(ring, height, closed=True)
    if P["shoulder"]:
        shoulder_ends(sheet, top)
    lines = sheet.segments()[len(around):]
    for x, y in (p for d in (0.25 * e, 0.6 * e, 1.05 * e) for p in inset(around, d)
                 if inside(around, *p) and distance(edges, *p) > 0.9 * d):
        if distance(lines, x, y) > 0.5:                    # rows near the edge, so its rounding is smooth
            sheet.points.append(Vector((x, y)))
            sheet.heights.append(top(x, y))
    rounds = [circle(P["dpad"][0], P["dpad"][2])] + ([circle(*P["hollow"])] if P["hollow"] else [])
    sheet.fill(lambda x, y: inside(around, x, y) and distance(edges, x, y) > e * 1.4
               and not any(inside(c, x, y) for c in rounds), top, 6.5, clear=0.4)
    part = printed(sheet.build("pad_face", lambda x, y: inside(around, x, y), m["media"]), m["media"])
    shiny = [L.rounded_off(L.mirrored(P["plate"]), 3) if P["hollow"] else L.mirrored(P["plate"])]
    if P["shoulder"]:
        shiny += [[(s * x, y) for x, y in P["shoulder"]] for s in (-1, 1)]
    paint(part, m["shine"], pad_uv, lambda c, n, kind: any(inside(s, c.x, c.y) for s in shiny))
    return smoothed(part, 32.0), top


def shell(m, around, top):
    """Its sides, from the face's edge past the seam to its underside, and the grips' bulges under it."""
    mat = m["media"]

    def row(d, height):
        return [(x, y, height(*around[i])) for i, (x, y) in enumerate(inset(around, d) if d else around)]
    rows = [row(3.6, lambda x, y: seam_z(x, y) - 7.0), row(1.0, lambda x, y: seam_z(x, y) - 4.6), row(0.0, seam_z),
            row(0.0, top)]
    side = plain(strip("pad_side", rows, mat, closed=True), mat, "case")
    line = [row(-0.07, lambda x, y: seam_z(x, y) - 0.35), row(-0.07, lambda x, y: seam_z(x, y) + 0.35)]
    seam = plain(strip("pad_seam", line, mat, closed=True), mat, "black")
    if P["shoulder"]:
        spot = pad_uv(Vector((*L.PAD_SPOTS["shoulder"], 0.0)))
        paint(side, m["shine"], lambda co: spot,
              lambda c, n, kind: 24.6 < abs(c.x) < 59.4 and c.y > 32.0 and c.z > seam_z(c.x, c.y))
    foot, below = [(x, y) for x, y, _ in rows[0]], Sheet()

    def under_z(x, y):
        away = min(1.0, math.hypot((abs(x) - 47.0) / 24.0, (y + 2.0) / 34.0))
        return seam_z(x, y) - 7.0 - 7.0 * math.sqrt(1 - away ** 2)
    below.line(foot, [z for _, _, z in rows[0]], closed=True)
    below.fill(lambda x, y: inside(foot, x, y), under_z, 11.0)
    under = plain(below.build("pad_under", lambda x, y: inside(foot, x, y), mat, flip=True), mat, "case")
    return [smoothed(p, 40.0) for p in (side, seam, under)]


def shoulders(m):
    """Japan's pad's L and R: two pieces standing out of its back."""
    parts = []
    half = [p for p in P["outline"] if -56.0 < p[0] < -24.0 and p[1] > 34.0]
    for s in (-1, 1):
        run = [Vector((s * x, y)) for x, y in half]
        away = [(b - a).orthogonal().normalized() for a, b in zip(run, run[1:] + run[-1:])]
        away[-1] = away[-2]
        away = [n if n.y > 0 else -n for n in away]
        ring = [tuple(p + n * 2.6 * math.sin(math.pi * (k + 0.6) / (len(run) + 0.2)) ** 0.5)
                for k, (p, n) in enumerate(zip(run, away))] + [tuple(p - n * 3.0) for p, n in zip(run[::-1], away[::-1])]
        level = [face_z(x, y) for x, y in ring]
        part = solid("shoulder", [[(x, y, z - drop) for (x, y), z in zip(points, level)]
                                  for points, drop in ((ring, 13.0), (ring, 5.0), (inset(ring, 0.8), 4.2))], m["shine"])
        parts.append(smoothed(plain(part, m["shine"], "accent"), 40.0))
    return parts


# ---- The controls ----------------------------------------------------------------------------------------------------

def stood(x, y):
    """How a control stands: turned to the face's slope where it is."""
    return Vector((0.0, 0.0, 1.0)).rotation_difference(normal(x, y)).to_matrix().to_4x4()


def button(name, at, r, m, tone):
    """A round button, its top a little hollow, its letter printed on it."""
    part = lathe(name, [(r, -3.0), (r, 2.6), (r - 0.3, 3.3), (r - 1.0, 3.7), (r - 1.9, 3.5), (r * 0.4, 3.2), (0.0, 3.1)],
                 m["shine"] if L.KIND == "saturn" else m["media"], 26)
    mat = part.data.materials[0]
    plain(part, mat, tone)
    paint(part, mat, lambda co: pad_uv(Vector((co.x * 0.96 + at[0], co.y * 0.96 + at[1], 0.0))),
          lambda c, n, kind: n.z > 0.8)
    part.data.transform(stood(*at))
    return part


def dpad(m):
    """The D-pad: a disc in its dish, dished itself with four pips on it, or with a cross raised on it."""
    at, r, _ = P["dpad"]
    if P["pips"]:
        mat = m["shine"]
        plate = lathe("dpad", [(r, -2.0), (r, 0.6), (r - 0.6, 1.3), (r - 1.6, 1.2), (r * 0.6, -0.2), (r * 0.3, -0.7),
                               (0.0, -0.8)], mat, 36)
        parts = [plain(plate, mat, "plate")]
        for k in range(4):
            pip = lathe("pip", [(3.7, -1.2), (3.4, 1.8), (2.7, 3.0), (1.5, 3.7), (0.0, 3.9)], mat, 16)
            a = math.pi / 2 * k
            pip.data.transform(Matrix.Translation((P["pips"] * math.cos(a), P["pips"] * math.sin(a), 0.0)))
            parts.append(plain(pip, mat, "plate"))
    else:
        mat = m["media"]
        parts = [printed(lathe("dpad", [(r, -2.0), (r, 0.8), (r - 0.8, 1.5), (0.0, 1.7)], mat, 40), mat, at)]
        a, reach = 4.0, r - 2.0
        cross = [(reach, -a), (reach, a), (a, a), (a, reach), (-a, reach), (-a, a), (-reach, a), (-reach, -a), (-a, -a),
                 (-a, -reach), (a, -reach), (a, -a)]
        up = solid("cross", [[(x, y, z) for x, y in ring] for ring, z in ((cross, 0.6), (cross, 2.1),
                                                                         (inset(cross, 0.6), 2.5))], mat)
        parts.append(printed(up, mat, at))
    whole = join(parts, "dpad")
    whole.data.transform(stood(*at))
    return whole, Vector((*at, dish(at, *at, 1.6)))


def controls(m):
    """The buttons that never move, and the moving ones by name, each (object, place)."""
    still, moving = [], {"dpad": dpad(m)}
    tones = dict(a="a", b="b", c="c")
    for name, at in zip("abcxyz", P["abc"] + P["xyz"]):
        part = button(name, at, P["abc_r"] if name in "abc" else P["xyz_r"], m, tones.get(name, "button"))
        place = Vector((*at, seat_z(*at)))
        if name in "abc":
            moving[name] = (part, place)
        else:
            part.data.transform(Matrix.Translation(place))
            still.append(part)
    at, _, (w, h) = P["start"]
    shape = rounded(0.0, 0.0, w, h, h / 2 - 0.3, 6) if P["pips"] else [
        (w / 2 * math.cos(t), h / 2 * math.sin(t)) for t in [2 * math.pi * k / 28 for k in range(28)]]
    start = solid("start", [[(x, y, z) for x, y in ring]
                            for ring, z in ((shape, -2.0), (shape, 0.6), (inset(shape, 0.7), 1.2))], m["media"])
    moving["start"] = (plain(start, m["media"], "accent"), Vector((*at, face_z(*at))))
    return still, moving


def cable(m, points, r=2.5):
    """The cable: a tube along a smooth path through points."""
    path = [Vector(p) for p in curve(points, n=7)]
    bm, rings, side = bmesh.new(), [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(path):
        way = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        side = (side - way * side.dot(way)).normalized()
        other = way.cross(side)
        rings.append([bm.verts.new(p + (side * math.cos(a) + other * math.sin(a)) * r)
                      for a in [2 * math.pi * j / 8 for j in range(8)]])
    for a, b in zip(rings, rings[1:]):
        for j in range(8):
            bm.faces.new([a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return coloured(new_object("cable", bm, m["case"]), m["case"], PRINT, "cable")


def lead(m, start, way):
    """The plug in the first port, and the cable from the controller to it."""
    def tone(name):
        return lambda o: coloured(o, m["case"], PRINT, name)
    port = Vector((L.PORTS["x"][0], L.front_y(0.0) + 0.6, sum(L.PORTS["z"]) / 2))
    plug, end, back = plugs.place(*plugs.saturn(tone("plug"), tone("nose"), tone("cable")), m["case"], port,
                                  (0.0, -1.0, 0.0))
    path = [start, start + way * 10.0] + P["lead"] + [end + back * 14.0, end]
    return [smoothed(p) for p in plug] + [smoothed(cable(m, path))]


def controller(m):
    """The controller lying at its place, plugged in: the set's parts, and the moving ones (each an object turned as the
    controller is, and its place)."""
    around = outline()
    top_part, top = face(m, around)
    body = [top_part] + shell(m, around, top) + ([] if P["shoulder"] else shoulders(m))
    still, moving = controls(m)
    still = [smoothed(p, 40.0) for p in still]
    shade(body, body, reach=14.0, strength=0.55)
    shade(still, still, reach=8.0, strength=0.4)
    whole = join(body + still, "controller")
    x, y, turn = P["at"]
    lie = Matrix.Rotation(math.radians(turn), 4, "Z")
    place = Matrix.Translation((x, y, -min(v.co.z for v in whole.data.vertices))) @ lie
    whole.data.transform(place)
    placed = {}
    for name, (part, at) in moving.items():
        part.data.transform(lie)
        placed[name] = (smoothed(part, 40.0), place @ at)
    parts = lead(m, place @ Vector(P["leaves"]), lie.to_3x3() @ Vector((0.0, 1.0, 0.0)))
    shade(parts, parts, strength=0.0)
    return [whole] + parts, placed
