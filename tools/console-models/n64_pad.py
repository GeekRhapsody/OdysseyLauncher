"""The Nintendo 64 card's controller, for n64.py and n64dd.py: the face, one sheet from the raised block at the back
down over the middle prong; the two side prongs falling away from under its edge; the memory pak's housing it rests on,
the shoulders, Z; the D-pad, the stick in its bowl, the buttons. The measurements are n64_layout.PAD's; the printing is
n64_print.py's `media` texture, projected from above. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import n64_layout as L
from amiga import paint, solid
from card import curve, smoothed
from mega_drive_cartridge import box, join
from relief import Sheet, crisp, distance, inside, lathe, shade, strip
from saturn import inset

P = L.PAD
EDGE = 3.4                                                # the face's edge's rounding
SHADES = dict(case=(-70.0, 70.0), dark=(13.4, 0.0), pad=(-49.6 + 7.9 * 0.6, 36.3), cap=(7.9, 0.0))   # plain spots on `pad`


def pad_uv():
    x0, x1, y0, y1 = L.PAD_VIEW
    rx, ry, rw, rh = L.MEDIA["pad"]
    return lambda co: ((rx + (co.x - x0) / (x1 - x0) * rw) / L.ATLAS, 1 - (ry + (y1 - co.y) / (y1 - y0) * rh) / L.ATLAS)


UV = pad_uv()


def printed(part, mat, at=(0.0, 0.0), k=1.0):
    """A part in what is printed under it, `at` its place in the controller's frame; k below 1 keeps its sides off the
    line printed round it."""
    paint(part, mat, lambda co: UV(Vector((k * co.x + at[0], k * co.y + at[1], 0.0))), lambda c, n, kind: True)
    return part


def plain(part, mat, tone="case"):
    """A part all in one of the texture's tones."""
    u, v = UV(Vector((*SHADES[tone], 0.0)))
    paint(part, mat, lambda co: (u, v), lambda c, n, kind: True)
    return part


# ---- The body --------------------------------------------------------------------------------------------------------

def mirrored(right):
    """A closed outline, anticlockwise from above, from its right half, listed from the top's middle down."""
    return [(-x, y) for x, y in right[:-1]] + [(x, y) for x, y in right[:0:-1]]


def outline():
    """The face's edge, a point every 3.5 mm or so."""
    right = [p[:2] for p in curve([(x, y, 0.0) for x, y in P["plate"]], n=8)]
    kept = [right[0]]
    for p in right[1:-1]:
        if math.dist(p, kept[-1]) > 3.0 and math.dist(p, right[-1]) > 2.0:
            kept.append(p)
    return mirrored(kept + [right[-1]])


def base_z(x, y):
    """The face's height: crowned over the body, falling along the middle prong."""
    crown = P["face"] - (P["face"] - P["edge"]) * min(1.0, math.hypot(x, max(0.0, y - 28.0)) / 78.0) ** 1.6
    if y > 5.0:
        return crown
    along = L.curve_at(P["prong"][::-1], y)
    return along + (crown - P["prong"][0][1]) * L.ease((y + 12.0) / 17.0)


def head_half(y):
    """Half the raised block's width at y, at its top."""
    (x0, y0), _, (x1, y1), _ = P["head"]
    return x1 + (x0 - x1) * (y - y1) / (y0 - y1)


def chamfer_half(y):
    """Half its width at the foot of its chamfers."""
    _, (x0, y0), (x1, y1), _ = P["head"]
    return x1 + (x0 - x1) * (min(y, y0) - y1) / (y0 - y1) + 0.4


def head_z(y):
    """The raised block's height: level with the face where it dies away, highest at the name."""
    _, _, (_, y1), top = P["head"]
    t = L.ease((y - y1 + 8.0) / 26.0)
    return base_z(0.0, y1) * (1 - t) + top * t - 1.8 * max(0.0, (y - 68.0) / 15.6) ** 2


def face_z(x, y):
    """The face's height, the raised block and its chamfers included."""
    if y <= P["head"][2][1]:
        return base_z(x, y)
    inner, outer = head_half(y), chamfer_half(y)
    t = min(1.0, max(0.0, (outer - abs(x)) / max(0.3, outer - inner)))
    return base_z(x, y) * (1 - t) + max(base_z(x, y), head_z(y) - 0.0006 * x * x) * t


def seam_z(y):
    """The seam between the two halves: level round the body, falling along the middle prong."""
    return 27.0 + 7.0 * L.ease((y - 45.0) / 25.0) if y > 0 else L.curve_at([(-69.6, 7.0), (-55.0, 13.5), (-36.0, 20.0),
                                                                          (-15.0, 25.0), (0.0, 27.0)], y)


def under_z(y):
    """The underside."""
    return 17.0 if y > 0 else L.curve_at([(-69.6, 3.0), (-60.0, 0.4), (-45.0, 0.0), (-25.0, 5.0), (0.0, 15.0)], y)


def body(mat):
    """The face and its sides down to the underside."""
    around = outline()
    edges = list(zip(around, around[1:] + around[:1]))

    def top(x, y):
        d = min(EDGE, distance(edges, x, y))
        return face_z(x, y) - EDGE + math.sqrt(max(0.0, EDGE ** 2 - (EDGE - d) ** 2))
    sheet = Sheet()
    sheet.line(around, top, closed=True)
    _, (_, fy), (_, vy), _ = P["head"]
    creases = []
    for side in (-1, 1):                                    # the raised block's two creases, either side
        for half in (head_half, chamfer_half):
            line = [(side * half(y), y) for y in (vy + 1.0 + (fy - vy - 2.2) * k / 7 for k in range(8))]
            sheet.line(line, top)
            creases += list(zip(line, line[1:]))
        sheet.line([(x + side * 1.6, y) for x, y in line[:-1]], top)     # keeps the shade at their foot to itself
    for d in (0.4, 1.3, 2.7):                               # rows near the edge, so its rounding is smooth
        for x, y in inset(around, d):
            if inside(around, x, y) and distance(edges, x, y) > 0.9 * d and distance(sheet.segments(), x, y) > 0.25:
                sheet.points.append(Vector((x, y)))
                sheet.heights.append(top(x, y))
    ring = P["stick"]["ring"]                               # open under the stick's bowl
    hole = [(ring * math.cos(2 * math.pi * k / 48), ring * math.sin(2 * math.pi * k / 48)) for k in range(48)]
    sheet.line(hole, top, closed=True)
    sheet.line([(x * (1 + 2.0 / ring), y * (1 + 2.0 / ring)) for x, y in hole], top, closed=True)
    sheet.fill(lambda x, y: inside(around, x, y) and distance(edges, x, y) > 4.4 and math.hypot(x, y) > ring + 3.0, top,
               5.0, clear=0.5)
    face = printed(sheet.build("pad_face", lambda x, y: inside(around, x, y) and not inside(hole, x, y), mat), mat)

    crisp(smoothed(face, 40.0), creases)

    def row(d, height):
        return [(x, y, height(*around[i])) for i, (x, y) in enumerate(inset(around, d) if d else around)]
    rows = [row(2.4, lambda x, y: under_z(y)), row(1.6, lambda x, y: under_z(y) + 0.8),
            row(0.5, lambda x, y: under_z(y) + 3.5), row(0.0, lambda x, y: seam_z(y)), row(0.0, top)]
    side = plain(strip("pad_side", rows, mat, closed=True), mat)
    seam = plain(strip("pad_seam", [row(-0.07, lambda x, y: seam_z(y) - 0.4), row(-0.07, lambda x, y: seam_z(y) + 0.4)],
                       mat, closed=True), mat, "dark")
    foot, below = [(x, y) for x, y, _ in rows[0]], Sheet()
    below.line(foot, [z for _, _, z in rows[0]], closed=True)
    under = plain(below.build("pad_under", lambda x, y: inside(foot, x, y), mat, flip=True), mat)
    return [face, side, under, seam]


def grip(mat, s):
    """A side prong: from under the face's edge down to its tip, its sections boxy at the body and rounder on the way, and
    the seam along it."""
    keys = P["grip"][::-1]
    span = keys[-1][0] - keys[0][0]
    ys = [keys[-1][0] - span * k / 24 for k in range(25)]

    def section(y, angles, grow=0.0):
        x0, x1, z0, z1 = (L.curve_at([(k[0], k[i]) for k in keys], y) for i in range(1, 5))
        cx, cz, a, b = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2 + grow, (z1 - z0) / 2 + grow
        power = 0.75 - 0.27 * L.ease((y + 14.0) / 26.0)
        return [(s * (cx + a * math.copysign(abs(math.cos(t)) ** power, math.cos(t))), y,
                 cz + b * math.copysign(abs(math.sin(t)) ** power, math.sin(t))) for t in angles]
    ring = [2 * math.pi * k / 28 for k in range(28)]
    parts = [plain(solid("grip", [section(y, ring) for y in ys], mat), mat)]
    for t in (0.0, math.pi):
        path = [section(y, [t], 0.06)[0] for y in ys[2:-1]]
        low, high = ([(x, y, z + d) for x, y, z in path] for d in (-0.38, 0.38))
        line = plain(strip("grip_seam", [low, high], mat), mat, "dark")
        if (s > 0) == (math.cos(t) > 0):
            line.data.flip_normals()
        parts.append(line)
    return parts


def housing(mat):
    """The memory pak's housing under the back, open in an arch, the shoulders either side of it, and Z."""
    half, y0, y1, low = P["block"]
    arch = [(17.0 * math.cos(math.radians(a)), low + 26.0 * math.sin(math.radians(a))) for a in range(180, -1, -15)]
    shape = [(-half + 1.5, low), *arch, (half - 1.5, low), (half + 0.6, 24.0), (-half - 0.6, 24.0)]
    parts = [plain(solid("housing", [[(x, y, z) for x, z in shape] for y in (y0, y1 - 1.5)], mat), mat)]
    z0, z1 = P["shoulder_z"]
    for s in (-1, 1):
        around = [(s * x, y) for x, y in P["shoulder"]]
        sections = ((1.2, z0), (0.0, z0 + 1.4), (0.0, z1 - 1.2), (0.8, z1))
        parts.append(plain(solid("shoulder", [ring_at(inset(around, d), z) for d, z in sections], mat), mat, "dark"))
    parts.append(plain(box("z_button", -6.5, 6.5, 16.0, 40.0, 4.0, 18.0, mat), mat, "dark"))
    return parts


def ring_at(points, z):
    return [(x, y, z) for x, y in points]


# ---- The controls ----------------------------------------------------------------------------------------------------

def button(name, r, mat, at, height=2.7):
    """A round button, its origin on the face, slightly domed."""
    part = lathe(name, [(r, -3.0), (r, height - 0.9), (r - 0.35, height - 0.25), (r - 1.1, height), (r * 0.5, height + 0.25),
                        (0.0, height + 0.35)], mat, 28)
    return printed(part, mat, at, 0.95)


def bowl(mat):
    """The stick's bowl: a dark ring rising a little to an eight-sided hole, and the hole."""
    ring, hole = P["stick"]["ring"], P["stick"]["hole"]
    z = base_z(0.0, 0.0)

    def rim(r, height, sides=48):
        """A ring of 48 points; with 8 sides, on the octagon's edges."""
        out = []
        for k in range(48):
            a = 2 * math.pi * k / 48
            part = math.pi / sides
            reach = r if sides == 48 else r * math.cos(part) / math.cos((a + part) % (2 * part) - part)
            out.append((reach * math.cos(a), reach * math.sin(a), height(reach * math.cos(a), reach * math.sin(a))))
        return out

    def on_face(up):
        return lambda x, y: base_z(x, y) + up
    cone = strip("bowl", [rim(ring + 0.4, on_face(-1.6)), rim(ring, on_face(-0.5)), rim(ring - 0.6, on_face(0.4)),
                          rim((ring + hole) / 2, on_face(1.7)), rim(hole + 0.5, lambda x, y: z + 2.4, 8),
                          rim(hole, lambda x, y: z + 2.1, 8)], mat, closed=True)
    wall = strip("bowl_hole", [rim(1.0, lambda x, y: z - 7.5, 8), rim(hole - 2.2, lambda x, y: z - 7.0, 8),
                               rim(hole, lambda x, y: z + 2.1, 8)][::-1], mat, closed=True)
    return [plain(cone, mat, "dark"), plain(wall, mat, "dark")]


def dpad(mat):
    """The D-pad, standing in its dish."""
    (dx, dy), reach, arm = P["dpad"]
    a = arm / 2
    cross = [(reach, -a), (reach, a), (a, a), (a, reach), (-a, reach), (-a, a), (-reach, a), (-reach, -a), (-a, -a),
             (-a, -reach), (a, -reach), (a, -a)]
    cross = [(dx + x, dy + y) for x, y in cross]
    z = base_z(dx, dy)
    return printed(solid("dpad", [ring_at(cross, z - 2.5), ring_at(cross, z + 1.7), ring_at(inset(cross, 0.4), z + 2.4),
                                  ring_at(inset(cross, 1.2), z + 2.7)], mat), mat)


def controls(mat):
    """The set's controls (the bowl, the D-pad, the C buttons), and the moving ones by name, each (object, place)."""
    still = bowl(mat) + [dpad(mat)]
    for x, y in P["c"].values():
        part = button("c", P["c_r"], mat, (x, y), 3.2)
        part.data.transform(Matrix.Translation((x, y, base_z(x, y))))
        still.append(part)
    moving = {}
    for name in ("a", "b", "start"):
        (x, y), r = P[name]
        moving[name] = (button(name, r, mat, (x, y), 1.6 if name == "start" else 2.6), Vector((x, y, base_z(x, y))))
    cap, top = P["stick"]["cap"], P["stick"]["top"]
    z = base_z(0.0, 0.0) - 6.0                             # it leans from down in the hole
    h = top - z
    shaft = plain(lathe("stick", [(2.6, -1.0), (3.4, h - 6.0), (4.2, h - 4.4)], mat, 24), mat, "cap")
    knob = lathe("cap", [(4.0, h - 4.6), (cap - 1.0, h - 3.9), (cap, h - 2.7), (cap - 0.1, h - 1.5), (cap - 0.9, h - 0.5),
                         (cap - 2.2, h - 0.1), (3.0, h - 0.5), (0.0, h - 0.7)], mat, 32)
    printed(knob, mat, k=0.96)
    moving["stick"] = (join([shaft, knob], "stick"), Vector((0.0, 0.0, z)))
    return still, moving


def controller(m, at=P["at"]):
    """The controller lying at its place (at: x, y and its turn), on its housing and its prongs' tips: the set's parts,
    the moving ones (each an object turned as the controller is, and its place), and where its cable leaves it, with the
    way it goes."""
    mat = m["media"]
    face, *rest = body(mat) + housing(mat)
    shell = [face] + [smoothed(p, 40.0) for p in rest]
    grips = [smoothed(p, 40.0) for p in grip(mat, -1) + grip(mat, 1)]
    still, moving = controls(mat)
    still = [smoothed(p, 40.0) for p in still]
    shade(shell, shell, reach=16.0, strength=0.6)
    shade(grips, grips, strength=0.0)                      # their buried ends would smudge what shows
    shade(still, still, reach=8.0, strength=0.5)
    whole = join(shell + grips + still, "controller")
    x, y, turn = at
    lie = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(P["tilt"]), 4, "X")
    rise = -min((lie @ v.co).z for v in whole.data.vertices)
    place = Matrix.Translation((x, y, rise)) @ lie
    whole.data.transform(place)
    placed = {}
    for name, (part, at) in moving.items():
        part.data.transform(lie)
        placed[name] = (smoothed(part, 40.0), place @ at)
    leaves = place @ Vector((-1.0, P["block"][2] - 1.0, 34.0))
    return [whole], placed, leaves, lie.to_3x3() @ Vector((0.0, 1.0, 0.0))
