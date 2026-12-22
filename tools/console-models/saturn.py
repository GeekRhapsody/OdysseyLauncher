"""The console theme's Sega Saturn system model (godot/themes/console/models/systems/saturn.glb): the European Saturn of
1995 (the first model, black) and the large controller it came with, plugged into its first port. With saturnjp, Saturn
(JP)'s card (saturnjp.glb, from saturnjp_print.png and saturnjp_media.png): the white Saturn of Japan, the HST-3220, and
its smaller white pad.

Built in Blender from saturn_layout.py's measurements, whose docstring says what the console's shapes are and how they
were measured. The upper shell is walls round its plan (walls: their lower edge the seam's, dropping between the front
feet to the ports) turning over into the top, one crowned sheet (relief.py) with the lid's opening, the hollow round the
cartridge slot and the slot in it. The smoked strip is a sheet of its own (strip_), lying on the top and over its front
edge, the buttons' holes and thumb dishes pressed into it. The four feet, the sides between them, the ports' recess and
the back are the lower shell. The lid is another sheet, a dome with the hollow and its window across it, over the
shallow well. The controller is saturn_pad.py's. The printing is two textures (saturn_print.py's), projected from above
onto the tops and from in front and behind onto the rest. The launcher draws no shadows, so what the hollows would hold
is baked into the vertex colours (relief.shade).

A node tree: a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH, then the model spec's fit: standing on
y = 0, centred, the largest side 1 m) holding the set; the set holding the lid (its origin the point it swings about),
the CD (on the hub, shrunk to nothing), POWER, OPEN and RESET, a light (ACCESS's; the HST-3220's only one, POWER's; lit
and unlit, one sunk while the other shows), and the controller's D-pad, A, B, C and START.

The `focused` clip (8 s, looping): OPEN, the lid swings up on its arms, the CD slides in under it onto the hub and the
lid shuts; POWER, the ACCESS light flickers while the CD is read; START, and the D-pad rocks while A, B and C fire; then
OPEN again, the CD slides out and goes, and the lid shuts. The HST-3220's light comes on green with POWER, and goes off
when POWER is pressed again at the end.

Five materials (case, gloss, media, shine, disc) and two 1024² textures, within the system model budget. Run from the
repo root:

    python tools/console-models/saturn_print.py artifacts/saturn
    blender -b --factory-startup --python tools/console-models/saturn.py -- artifacts/saturn godot/themes/console/models/systems/saturn.glb

and for Saturn (JP):

    python tools/console-models/saturn_print.py artifacts/saturn saturnjp
    blender -b --factory-startup --python tools/console-models/saturn.py -- artifacts/saturn godot/themes/console/models/systems/saturnjp.glb saturnjp

`disc`, `inset` and `smooth_outline` are other cards' too.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saturn_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, box, join, material, prism_x  # noqa: E402
from relief import Sheet, crisp, distance, inside, lathe, shade, strip  # noqa: E402

TILT_YAW = -17.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 41.5    # degrees about the horizontal: the top tips up towards the viewer
ROUGHNESS = dict(case=0.5, gloss=0.16, media=0.5, shine=0.18, disc=0.2)
SINK = 1.6                # how far a light that isn't shown sinks below the strip


# ---- Outlines (other cards' too) -------------------------------------------------------------------------------------

def disc(name, x, y, r, z0, z1, mat, segments=32, squash=1.0):
    ring = [(x + r * math.cos(2 * math.pi * k / segments), y + squash * r * math.sin(2 * math.pi * k / segments))
            for k in range(segments)]
    return solid(name, [[(px, py, z) for px, py in ring] for z in (z0, z1)], mat)


def smooth_outline(points, per=5):
    """A closed outline through points, smoothed by a Catmull-Rom spline (per points to each span)."""
    out, n = [], len(points)
    for i in range(n):
        p0, p1, p2, p3 = (Vector(points[(i + k) % n]) for k in (-1, 0, 1, 2))
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                    + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    return out


def inset(outline, d):
    """A closed outline moved d inwards (its corners mitred), whichever way round it runs."""
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]))
    if area < 0:                                           # clockwise: its left, where the normals point, is outside
        d = -d
    out, n = [], len(outline)
    for i in range(n):
        p0, p1, p2 = (Vector(outline[(i + k) % n]) for k in (-1, 0, 1))
        e0, e1 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n0, n1 = Vector((-e0.y, e0.x)), Vector((-e1.y, e1.x))
        bis = (n0 + n1).normalized()
        out.append(tuple(p1 + bis * (d / max(0.3, bis.dot(n0)))))
    return out


PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
MEDIA = Atlas(L.ATLAS, L.MEDIA)
TOP = PRINT.uv("top", L.WIDTH, L.DEPTH)


def top_uv(co):
    return TOP(co.x + L.WIDTH / 2, L.DEPTH - co.y)


def view_uv(region, view, across=lambda co: co.x, up=lambda co: co.z):
    """The UVs of a face drawn into one of `media`'s regions, view its left, right, bottom and top."""
    x0, x1, z0, z1 = view
    face = MEDIA.uv(region, x1 - x0, z1 - z0)
    return lambda co: face(across(co) - x0, z1 - up(co))


def printed(part, mat, uv=top_uv):
    paint(part, mat, uv, lambda c, n, kind: True)
    return part


def arc(cx, cy, r, a0, a1, count):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / (count - 1))),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / (count - 1)))) for k in range(count)]


# ---- The upper shell -------------------------------------------------------------------------------------------------

FRONT_X = [0.0, 10.5, 21.0, 31.5, 42.0, 53.0, 54.5, 60.0, 67.0, 76.0, 85.0, 94.0, 103.0]   # the walls' columns
REAR_X = [104.0, 94.5, 93.3, 80.0, 69.4, 66.6, 50.0, 33.0, 16.5, 0.0]
SIDE_Y = [22.0, 34.0, 45.5, 46.5, 64.0, 82.0, 98.4, 99.6, 118.0, 140.0, 162.0, 181.5, 182.5, 196.0, 207.0]


def rim(level):
    """The walls' plan at a level of the turn into the top, anticlockwise from above from the front's middle: a list of
    (x, y, how far below the top). The same points at every level, so the levels make a wall."""
    (df, zf), (ds, zs), (dr, zr) = (side[level] for side in (L.FRONT, L.SIDE, L.REAR))
    half, (r0, r1) = L.HALF - ds, L.CORNERS
    cx, lo0 = half - r0, L.front_y(L.HALF - r0) + r0
    lo, hi, hi0 = L.front_y(cx) + df + r0, L.BACK - dr - r1, L.BACK - r1
    out = []
    for x in FRONT_X:
        out.append((x, L.front_y(x) + df, zf))
    out += [(x, y, zf + (zs - zf) * k / 6) for k, (x, y) in enumerate(arc(cx, lo, r0, 270.0, 360.0, 7))]
    out += [(half, lo + (hi - lo) * (y - lo0) / (hi0 - lo0), zs) for y in SIDE_Y]
    out += [(x, y, zs + (zr - zs) * k / 6) for k, (x, y) in enumerate(arc(half - r1, hi, r1, 0.0, 90.0, 7))]
    out += [(x, L.BACK - dr, zr) for x in REAR_X]
    return out + [(-x, y, z) for x, y, z in out[-2:0:-1]]


def wall_rows():
    """The upper shell's rows of points, from the seam's upper edge to where the top begins."""
    crest = rim(0)
    rows = []
    for level in range(5, -1, -1):
        sunk = L.slot_drop(219.0) * (1.0, 1.0, 0.7, 0.3, 0.0, 0.0)[level]      # the hollow round the slot runs out here
        rows.append([(x, y, L.top_z(cx, cy) - z - (sunk if cy > 219.0 and abs(cx) < 67.0 else 0.0))
                     for (x, y, z), (cx, cy, _) in zip(rim(level), crest)])
    foot = []
    for x, y, _ in rim(6):
        z = under_z(x, y)
        foot.append((x, y + (2.2 * (z - 24.5) / 33.0 if y < 5.0 else 0.0), z))      # it leans back as it rises
    low = [(x, y + (qy - y) * 0.2, z + (qz - z) * 0.2) for (x, y, z), (_, qy, qz) in zip(foot, rows[0])]
    return [foot, low] + rows


def under_z(x, y):
    """The upper shell's lower edge: over the seam on the feet, the ribs and the back, and over the ports' recess."""
    if y < 20.0 and abs(x) <= L.PORTS["panel"][0]:
        return L.PORTS["panel"][1]
    lip = L.seam_z(x, y)
    return lip + (0.5 if lip == L.FEET["ribs"] else 2.4 if lip == 43.6 else L.FEET["over"])


def at_ports(a, b):
    """Whether a wall's column is over the ports' recess, between the front feet."""
    return max(a[1], b[1]) < 10.0 and max(abs(a[0]), abs(b[0])) < 54.6


def walls(m):
    """The upper shell's sides, open under the strip's buttons, and the seam under them."""
    mat, rows = m["case"], wall_rows()
    foot = rows[0]

    def behind_strip(r, i):
        a, b = foot[i], foot[(i + 1) % len(foot)]
        return max(a[1], b[1]) < 10.0 and max(abs(a[0]), abs(b[0])) < (86.0 if r >= 5 else 77.0 if r == 4 else 0.0)
    upper = strip("upper", rows, mat, closed=True, keep=lambda r, i: not behind_strip(r, i))
    plan = [(x, y) for x, y, _ in rim(6)]

    def low(points):
        """A ring at the seam's lower lip; the lower shell's back stands in from the upper's."""
        return [(x, L.LOWER_BACK if y > 224.0 and abs(x) < 121.0 else y) for x, y in points]
    lip, inner = low(plan), low(inset(plan, 2.4))
    seam = strip("seam", [[(x, y, L.seam_z(*p)) for (x, y), p in zip(lip, plan)],
                          [(x, y, L.seam_z(*p)) for (x, y), p in zip(inner, plan)],
                          [(x, y, z) for (x, y), (_, _, z) in zip(inner, foot)], foot], mat, closed=True,
                 keep=lambda r, i: not at_ports(foot[i], foot[(i + 1) % len(foot)]))
    coloured(upper, mat, PRINT, "case")
    paint(upper, mat, top_uv, lambda c, n, kind: n.z > 0.35 and (abs(c.x) > 94.0 or c.y > 30.0))   # SEGA, and the lines
    marks = [front_mark(m)] if L.FRONT_SEGA else []
    if L.KIND == "saturn":
        marks = [wall_line(mat, rows, x, y) for x, y in ((130.0, L.CROSS), (-130.0, L.CROSS), (L.PANELS, 230.0),
                                                          (-L.PANELS, 230.0))]
    return upper, coloured(seam, mat, PRINT, "gap"), marks, rows


def wall_line(mat, rows, x, y):
    """A panel line carried on down a wall, over the column nearest (x, y)."""
    foot = rows[0]
    middle = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(foot, foot[1:] + foot[:1])]
    i = min(range(len(foot)), key=lambda k: math.dist(middle[k], (x, y)))
    out = Vector((math.copysign(1.0, x), 0.0, 0.3)) if y < 200.0 else Vector((0.0, 1.0, 0.3))
    pairs = []
    for row in rows[:-2]:
        a, b = Vector(row[i]), Vector(row[(i + 1) % len(row)])
        pairs.append([a + (b - a) * t + out * 0.12 for t in (0.15, 0.85)])
    return coloured(strip("wall_line", pairs, mat), mat, PRINT, "line")


def front_mark(m):
    """SEGA on the HST-3220's front, over its ports."""
    (cx, cz), (w, h) = L.FRONT_SEGA["at"], L.FRONT_SEGA["size"]

    def y(x, z):
        return L.front_y(x) + 2.2 * (z - 24.5) / 33.0 - 0.12
    xs, zs = [cx + w * (k / 6 - 0.5) for k in range(7)], (cz - h / 2, cz + h / 2)
    mark = strip("front_mark", [[(x, y(x, z), z) for x in xs] for z in zs], m["media"])
    return printed(mark, m["media"], view_uv("sega", (cx - w / 2, cx + w / 2, *zs)))


def side_x(z):
    """Half the upper shell's width at a height."""
    drop = L.top_z(118.0, 150.0) - z
    levels = [(below, across) for across, below in L.SIDE]
    k = next(k for k in range(1, len(levels)) if drop <= levels[k][0] or k == len(levels) - 1)
    (d0, a0), (d1, a1) = levels[k - 1], levels[k]
    return L.HALF - (a0 + (a1 - a0) * (drop - d0) / (d1 - d0))


def vents(m):
    """The slits in the upper shell's sides and back."""
    V, mat, out = L.VENTS, m["case"], []
    z0, z1 = L.REAR_VENTS["z"]
    for x in L.REAR_VENTS["x"]:
        w, rows = L.REAR_VENTS["half"], []
        for t in (0.0, 0.1, 0.5, 0.75, 0.9, 1.0):
            z, wide = z0 + (z1 - z0) * t, w * (0.5 if t in (0.0, 1.0) else 1.0)
            rows.append([(x + wide, rear_y(z) + 0.2, z), (x - wide, rear_y(z) + 0.2, z)])
        out.append(coloured(strip("rear_vent", rows, mat), mat, PRINT, "vent"))
    z0, z1 = V["z"]
    for g in range(V["groups"]):
        for k in range(V["slits"]):
            y = V["first"] + g * V["group"] + k * V["pitch"]
            for s in (-1, 1):
                rows = []
                for t in (0.0, 0.1, 0.5, 0.9, 1.0):
                    z, w = z0 + (z1 - z0) * t, V["half"] * (0.45 if t in (0.0, 1.0) else 1.0)
                    rows.append([(s * (side_x(z) + 0.12), y + s * e * w, z) for e in (-1, 1)])
                out.append(coloured(strip("vent", rows, mat), mat, PRINT, "vent"))
    return out


# ---- The top ---------------------------------------------------------------------------------------------------------

def opening():
    """The lid's opening and the bevel round it: the bevel's outer edge and the gap's, each (points, heights)."""
    outline = L.mirrored(L.LID["outline"])
    way = [Vector(q) - Vector(p) for p, q in zip(outline, inset(outline, -1.0))]
    outer, gap = [], []
    for p, n in zip(outline, way):
        back = smooth(phase(p[1], 146.0, 164.0))
        wide, deep = (a + (b - a) * back for a, b in (L.LID["bevel"], L.LID["deep"]))
        outer.append(tuple(Vector(p) + n * (L.LID["gap"] + wide)))
        q = tuple(Vector(p) + n * L.LID["gap"])
        gap.append((*q, L.top_z(*q) - deep))
    return (outer, [L.top_z(*p) for p in outer]), ([p[:2] for p in gap], [p[2] for p in gap])


def slot_hole():
    """The cartridge slot's outline, anticlockwise from its front left: its middle runs further back than its ends."""
    S = L.SLOT
    half, front, ends, back, mid = S["half"], S["front"], S["ends"], S["back"], S["middle"]
    right = arc(half - 3.0, front + 3.0, 3.0, 270.0, 360.0, 5) + [(half, ends), (mid, ends), (mid, back)]
    return right + [(-x, y) for x, y in right[::-1]]


def hollow():
    """The hollow round the slot: its crest from its left end round to its right, and its slope's foot."""
    crest = L.SLOT["crest"] + [(-x, y) for x, y in L.SLOT["crest"][-2::-1]]
    ends = (REAR_X[5], crest[0][1])
    return crest, [(-ends[0], ends[1])] + inset(crest, L.SLOT["slope"])[1:-1] + [ends]


def body_z(x, y, crest, sides):
    """The top's height, the hollow round the slot included."""
    z = L.top_z(x, y)
    if y < 180.0 or not inside(crest, x, y):
        return z
    return z - L.slot_drop(y) * min(1.0, distance(sides, x, y) / L.SLOT["slope"])


def strip_cut():
    """What of the top is left out under the strip, for the buttons' holes to go down."""
    back = [(x * 0.96, y - 3.0) for x, y in L.BAND["back"]]
    half = back[::-1] + [(-88.0, 34.0), (-88.0, 22.0), (-82.0, 5.0), (0.0, 5.0)]
    return L.mirrored(half)


def top(m, rows):
    """The top: the crowned sheet between the walls' last row, the lid's opening and the slot."""
    mat, around = m["case"], [(x, y) for x, y, _ in rows[-1]]
    (outer, high), (gap, low) = opening()
    crest, foot = hollow()
    hole = slot_hole()
    sides = list(zip(crest, crest[1:]))

    def z(x, y):
        return body_z(x, y, crest, sides)
    sheet = Sheet()
    sheet.line(around, [p[2] for p in rows[-1]], closed=True)
    sheet.line(outer, high, closed=True)
    sheet.line(gap, low, closed=True)
    for x, y in inset(outer, -1.6):                        # these keep the gap's shade to itself
        sheet.points.append(Vector((x, y)))
        sheet.heights.append(L.top_z(x, y))
    sheet.line(crest, L.top_z)
    sheet.line(foot, z)
    sheet.line(hole, z, closed=True)
    for s in (-1, 1):
        sheet.line([(s * L.PANELS, 18.0 + 25.0 * k) for k in range(9)], L.top_z)
    cut = strip_cut()
    sheet.line([p for p in cut if p[1] > 18.0][::-1], L.top_z)
    sheet.fill(lambda x, y: inside(around, x, y) and not inside(outer, x, y) and not inside(hole, x, y), z, 8.0)
    part = sheet.build("top", lambda x, y: inside(around, x, y) and not any(inside(h, x, y) for h in (gap, hole, cut)),
                       mat)
    return printed(part, mat), sides + list(zip(foot, foot[1:])), z


def slot(m, z):
    """In the slot: its dark walls, the flap with its thumb groove, and its two lower ends."""
    mat, hole = m["case"], slot_hole()
    S, (half, g0, g1) = L.SLOT, L.SLOT["groove"]
    ring = [(x, y, z(x, y)) for x, y in hole]
    wall = strip("slot_wall", [[(x, y, h - 7.0) for x, y, h in ring[::-1]], ring[::-1]], mat, closed=True)
    flap = rounded(0.0, (S["front"] + S["back"]) / 2, 2 * S["middle"] - 1.0, S["back"] - S["front"] - 1.4, 0.6, 2)
    r = (g1 - g0) / 2
    pill = rounded(0.0, (g0 + g1) / 2, 2 * half, g1 - g0, r - 0.6, 5)
    sheet = Sheet()
    sheet.line(flap, lambda x, y: z(x, y) - 0.3, closed=True)
    sheet.line(pill, lambda x, y: z(x, y) - 0.3, closed=True)
    sheet.line(inset(pill, 1.5), lambda x, y: z(x, y) - 1.7, closed=True)
    face = printed(sheet.build("flap", lambda x, y: inside(flap, x, y), mat), mat)
    edge = strip("flap_edge", [[(x, y, z(x, y) - 7.0) for x, y in flap], [(x, y, z(x, y) - 0.3) for x, y in flap]], mat,
                 closed=True)
    tabs = []
    for s in (-1, 1):
        x0, x1 = sorted((s * (S["middle"] - 0.4), s * (S["half"] - 0.6)))
        tab = box("tab", x0, x1, S["front"] + 0.7, S["ends"] - 0.6, 60.0, z(s * 51.0, 204.0) - 1.6, mat)
        bevel(tab, 0.6, segments=1)
        tabs.append(coloured(tab, m["gloss"], PRINT, "tab"))
    return [coloured(wall, mat, PRINT, "black"), face, coloured(edge, mat, PRINT, "flap")] + tabs


# ---- The smoked strip ------------------------------------------------------------------------------------------------

def fold():
    """The turn from the top down the front, by the distance along it: how far in, and how far below the top."""
    s, inward, below = 0.0, [], []
    for k, (d, z) in enumerate(L.FRONT):
        s += math.dist((d, z), L.FRONT[k - 1]) if k else 0.0
        inward.append((s, d))
        below.append((s, z))
    return inward, below


INWARD, BELOW = fold()


def along(value, table, rising):
    """The distance along the fold where one of its tables has a value."""
    lo, hi = 0.0, table[-1][0]
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if (L.curve_at(table, mid) < value) == rising else (lo, mid)
    return lo


def edge_y(x):
    """Where the top's edge is, in the plan, at x."""
    return L.front_y(x) + L.FRONT[0][0]


def flat(x, y=None, z=None):
    """A point of the strip laid flat, from where it is on the top (y) or on the front (z)."""
    e = edge_y(x)
    if z is None and y >= e:
        return x, y
    if z is None:
        return x, e - along(y - L.front_y(x), INWARD, False)
    return x, e - along(L.top_z(x, e) - z, BELOW, True)


def folded(x, v, height=0.0):
    """Where a point of the flat strip is, height off the case."""
    e = edge_y(x)
    if v >= e:
        return x, v, L.top_z(x, v) + height

    def at(s):
        return L.front_y(x) + L.curve_at(INWARD, s), L.top_z(x, e) - L.curve_at(BELOW, s)
    (y0, z0), (y1, z1) = at(max(0.0, e - v - 0.2)), at(e - v + 0.2)
    y, z = at(e - v)
    n = Vector((0.0, z1 - z0, y0 - y1)).normalized()
    return x, y + n.y * height, z + n.z * height


def strip_outline():
    """The strip's edge laid flat, anticlockwise from its back's middle."""
    B = L.BAND
    return L.mirrored([flat(x, y) for x, y in B["back"][::-1] + B["side"]] + [flat(x, z=z) for x, z in B["front"]])


def seat(name):
    """A button's hole in the strip and the thumb's dish at its front: the dish's rim, its middle and the hole's edge,
    each (points, how far below the strip)."""
    B = L.BUTTONS
    (bx, by), (a, b, turn) = B[name], B["oval"]
    a, b, turn = a + 0.9, b + 0.8, math.radians(turn)
    rim_, middle, hole = [], [], []
    for k in range(44):
        t = 2 * math.pi * k / 44
        c, s = math.cos(t - turn), math.sin(t - turn)
        r = a * b / math.sqrt((b * c) ** 2 + (a * s) ** 2)
        reach = r + 0.5
        if B["dish"]:
            ox, oy, wide = B["dish"]
            way = math.cos(t) * ox + math.sin(t) * oy
            reach = max(reach, way + math.sqrt(max(0.0, way * way - ox * ox - oy * oy + wide * wide)))
        deep = 1.8 * min(1.0, (reach - r - 0.5) / 3.0)
        for ring, d, z in ((rim_, reach, 0.0), (middle, r + (reach - r) * 0.5, -0.65 * deep), (hole, r, -deep - 0.2)):
            ring.append((flat(bx + d * math.cos(t), by + d * math.sin(t)), z))
    return rim_, middle, hole


def strip_sheet(outline):
    """The strip laid flat: its edge, the buttons' seats, and points between, closest round the fold; and the holes in it,
    each (point, how far below the strip) round its edge."""
    sheet, holes, rims = Sheet(), [], []
    sheet.line(outline, [0.0] * len(outline), closed=True)
    bar = [(flat(x, y), -0.2) for x, y in inset(L.open_bar(), -0.8)]
    for rings in (seat("power"), seat("reset"), (bar,)):
        for ring in rings:
            sheet.line([p for p, _ in ring], [z for _, z in ring], closed=True)
        rims.append([p for p, _ in rings[0]])
        holes.append(rings[-1])
    lines = sheet.segments()

    def clear(x, v, room):
        return inside(outline, x, v) and not any(inside(r, x, v) for r in rims) and distance(lines, x, v) > room
    round_fold = [(4.6 * k, edge_y(4.6 * k) - s) for k in range(-20, 21)
                  for s in (0.0, 1.5, 3.0, 4.5, 6.0, 7.5, 9.0, 11.0, 13.5)]
    for x, v in round_fold:
        if clear(x, v, 0.7):
            sheet.points.append(Vector((x, v)))
            sheet.heights.append(0.0)
    sheet.fill(lambda x, v: clear(x, v, 1.5) and not -15.5 < v - edge_y(x) < 2.0, lambda x, v: 0.0, 4.6)
    return sheet, holes


def strip_(m):
    """The strip over the top's front edge: smoked, with the buttons' holes; on the HST-3220 it is part of the case."""
    smoked = L.KIND == "saturn"
    mat, off = m["gloss" if smoked else "case"], 0.25 if smoked else 0.05
    outline = strip_outline()
    sheet, holes = strip_sheet(outline)
    edges = [[p for p, _ in hole] for hole in holes]
    face = sheet.build("strip", lambda x, v: inside(outline, x, v) and not any(inside(e, x, v) for e in edges), mat,
                       lambda x, v, h: folded(x, v, h + off))
    parts = [smoothed(printed(face, mat), 50.0)]
    for hole, edge in zip(holes, edges):                   # down each button's hole
        rows = [[folded(*p, z + off - d) for p, z in hole[::-1]] for d in (4.0, 0.0)]
        floor = sheet_face("hole_floor", edge, lambda x, v: folded(x, v, -3.4), mat)
        parts += [coloured(strip("hole", rows, mat, closed=True), mat, PRINT, "black"),
                  coloured(floor, mat, PRINT, "black")]
    return parts


# ---- The lower shell -------------------------------------------------------------------------------------------------

def foot(m, s, front):
    """One of the four feet: its sides from the seam down, leaning in, to its rounded bottom."""
    F, r = L.FEET, L.CORNERS[0]

    def ring(t, d):
        """Its outline at a part of the way up from its bottom to the seam, d in from its walls."""
        out = []
        half = L.HALF - L.lean(1.0 + 43.0 * t) - d
        if front:
            cx = half - r
            plan = [(x, L.front_y(x) + d) for x in (F["inner"] + d, 60.0, 70.0, 80.0, 90.0, 100.0, 110.0)]
            plan += arc(cx, L.front_y(cx) + r + d, r, 270.0, 360.0, 8)
            plan += [(half, 30.0), (half, F["front"] - d), (F["inner"] + d, F["front"] - d)]
        else:
            fin, thin = L.LOWER_BACK + 5.2 - d, half - 5.6 + d      # its outer wall runs on past the back
            plan = [(F["inner"] + 1.0 + d, F["back"] + d), (half, F["back"] + d), (half, 205.0)]
            plan += arc(half - 2.4, fin - 2.4, 2.4, 0.0, 90.0, 5) + [(thin, fin), (thin, L.LOWER_BACK - 1.0),
                                                                    (F["inner"] + 1.0 + d, L.LOWER_BACK - 1.0)]
        for x, y in plan:
            out.append((s * x, y, 1.0 + (L.seam_z(x, y) - 1.0) * t))
        return out
    part = solid("foot", [ring(0.0, 1.6), ring(0.015, 0.5), ring(0.05, 0.0), ring(0.2, 0.0), ring(0.5, 0.0),
                          ring(0.78, 0.0), ring(0.97, 0.0), ring(1.0, 0.4)], m["case"])
    return coloured(part, m["case"], PRINT, "lower")


def lower(m):
    """The feet, the pads they stand on, the ribbed sides between them and the underside."""
    mat = m["case"]
    parts = [foot(m, s, front) for s in (-1, 1) for front in (True, False)]
    for s in (-1, 1):
        for y in (26.0, 212.0):
            pad = box("pad", s * 88.0 - 11.0, s * 88.0 + 11.0, y - 5.0, y + 5.0, 0.0, 1.1, mat)
            parts.append(coloured(pad, mat, PRINT, "black"))
        ys = [L.FEET["front"] - 1.0 + 17.75 * k for k in range(9)][::s]
        rows = [[(s * (L.HALF - d), y, z) for y in ys] for z, d in L.SIDE_FOOT[::-1]]
        side = coloured(strip("side", rows, mat), mat, PRINT, "lower")
        paint(side, m["media"], view_uv("side", L.SIDE_VIEW, lambda co: co.y), lambda c, n, kind: c.z > 10.0)
        parts.append(side)
    half, y1 = L.HALF - L.SIDE_FOOT[-1][1], L.LOWER_BACK
    under = strip("under", [[(-half, y, L.BASE), (half, y, L.BASE)] for y in (y1, 1.6)], mat)
    return parts + [coloured(under, mat, PRINT, "lower")]


def port_outline(x, grow=0.0):
    """A port's outline in the front (x, z), anticlockwise from its bottom left: its top corners cut off."""
    P = L.PORTS
    half, (z0, z1), (cx, cz) = P["half"] + grow, P["z"], P["cut"]
    z0, z1 = z0 - grow, z1 + grow
    return [(x - half, z0), (x + half, z0), (x + half, z1 - cz), (x + half - cx, z1), (x - half + cx, z1),
            (x - half, z1 - cz)]


def ports(m):
    """The recess between the front feet, its two ports with their contacts, and the ledge under them."""
    mat, P = m["case"], L.PORTS
    (wide, high), y = P["panel"], L.front_y(0.0) + P["recess"]
    edge = [(-wide - 2.5, L.BASE), (wide + 2.5, L.BASE), (wide + 2.5, high + 0.2), (-wide - 2.5, high + 0.2)]
    sheet, holes, parts = Sheet(), [port_outline(x) for x in P["x"]], []
    for line in [edge] + holes:
        sheet.line(line, lambda a, b: 0.0, closed=True)
    face = sheet.build("panel", lambda a, b: inside(edge, a, b) and not any(inside(h, a, b) for h in holes), m["media"],
                       lambda a, b, h: (a, y, b))
    parts.append(printed(face, m["media"], view_uv("front", L.FRONT_VIEW)))
    xs = [-54.5, -53.0, -31.5, 0.0, 31.5, 53.0, 54.5]
    soffit = strip("soffit", [[(x, y, high) for x in xs], [(x, L.front_y(x), high) for x in xs]], mat)
    parts.append(coloured(soffit, mat, PRINT, "line"))
    for s in (-1, 1):                                      # what the seam's end shows
        a, b = sorted((s * 50.0, s * 60.0))
        parts.append(coloured(box("stop", a, b, y + 0.3, y + 4.0, L.BASE, 29.0, mat), mat, PRINT, "gap"))
    half, z0, z1 = P["tongue"]
    for x, hole in zip(P["x"], holes):
        inner = strip("port", [[(a, y + d, b) for a, b in hole] for d in (0.0, P["depth"])], mat, closed=True)
        back = sheet_face("port_back", hole, lambda a, b: (a, y + P["depth"], b), mat)
        parts += [coloured(inner, mat, PRINT, "black"), coloured(back, mat, PRINT, "black")]
        out, into = port_outline(x, -1.0), port_outline(x, -1.45)
        frame = strip("frame", [[(a, y + 1.4, b) for a, b in into], [(a, y + 1.4, b) for a, b in out]], mat, closed=True)
        parts.append(coloured(facing(frame, (0.0, -1.0, 0.0)), mat, PRINT, "steel"))
        tongue = box("tongue", x - half, x + half, y + 1.6, y + P["depth"], z0, z1, mat)
        bevel(tongue, 0.4, segments=1)
        parts.append(coloured(tongue, mat, PRINT, "skirt"))
        for k in range(P["pins"]):
            a = x + (k - (P["pins"] - 1) / 2) * 2.05
            parts.append(coloured(box("pin", a - 0.45, a + 0.45, y + 2.2, y + P["depth"], z1 + 0.9, z1 + 1.7, mat), mat,
                                  PRINT, "gold"))
    (y0, y1), (z0, z1, z2), half = L.LEDGE["y"], L.LEDGE["z"], L.LEDGE["half"]
    ledge = prism_x("ledge", [(3.0, z0), (y1, z0), (y0, z1), (y0 + 0.6, z2), (3.0, z2)], -half, half, mat)
    return parts + [coloured(ledge, mat, PRINT, "case")]


def sheet_face(name, outline, place, mat):
    """A flat face through a closed outline."""
    sheet = Sheet()
    sheet.line(outline, lambda a, b: 0.0, closed=True)
    return sheet.build(name, lambda a, b: inside(outline, a, b), mat, lambda a, b, h: place(a, b))


def facing(part, way):
    """A part turned so its faces look the way given."""
    if part.data.polygons[0].normal.dot(Vector(way)) < 0:
        part.data.flip_normals()
    return part


def rear(m):
    """The lower shell's back: the battery's door, the rating plate, the connectors, the cables' grooves."""
    mat, y, R = m["case"], L.LOWER_BACK, L.REAR_PARTS
    wall = strip("rear", [[(123.0 - 10.25 * k, y, z) for k in range(25)] for z in (L.BASE, 14.0, 26.0, 36.0, 43.8)],
                 m["media"])
    parts = [printed(wall, m["media"], view_uv("back", L.BACK_VIEW, lambda co: -co.x))]
    x0, x1, z0, z1 = R["inlet"]
    inlet = box("inlet", x0, x1, y - 1.0, y + 1.6, z0, z1, m["media"])
    bevel(inlet, 1.2, segments=2)
    parts.append(printed(inlet, m["media"], view_uv("back", L.BACK_VIEW, lambda co: -co.x)))
    a0, a1, b0, b1, z0, z1 = R["latch"]                    # over the battery's door: the notch, and the tab in it
    parts.append(coloured(box("notch", a0, a1, y, L.BACK + 0.2, z0, z1, mat), mat, PRINT, "line"))
    tab = box("latch", b0, b1, y, L.BACK + 0.9, z0 - 0.4, z0 + 2.6, mat)
    bevel(tab, 0.5, segments=1)
    parts.append(coloured(tab, mat, PRINT, "case"))
    for x0, x1 in R["grooves"]:                            # the cables' grooves, open below
        dark = strip("groove", [[(x1, y + 0.1, z), (x0, y + 0.1, z)] for z in (L.BASE, 43.6)], mat)
        parts.append(coloured(dark, mat, PRINT, "gap"))
    return parts


def rear_y(z):
    """The upper shell's back at a height."""
    drop = L.top_z(0.0, 219.0) - z
    levels = [(below, across) for across, below in L.REAR]
    k = next(k for k in range(1, len(levels)) if drop <= levels[k][0] or k == len(levels) - 1)
    (d0, a0), (d1, a1) = levels[k - 1], levels[k]
    return L.BACK - (a0 + (a1 - a0) * (drop - d0) / (d1 - d0))


# ---- The well and what moves -----------------------------------------------------------------------------------------

def well(m):
    """Under the lid: the opening's wall, the shallow floor with the laser's plate, and the hub."""
    mat, W = m["case"], L.WELL
    _, (gap, high) = opening()
    ring = [(x, y, z) for (x, y), z in zip(gap, high)][::-1]
    wall = strip("rim", [[(x, y, W["floor"]) for x, y, _ in ring], ring], mat, closed=True)
    paper = view_uv("well", L.WELL_VIEW, up=lambda co: co.y)
    floor = printed(sheet_face("floor", gap, lambda a, b: (a, b, W["floor"]), m["media"]), m["media"], paper)
    x0, x1, y0, y1 = W["plate"]
    plate = box("plate", x0, x1, y0, y1 - 4.0, W["floor"] - 1.0, W["floor"] + 1.2, m["media"])
    printed(plate, m["media"], paper)
    up = W["hub"] - W["floor"]
    hub = lathe("hub", [(17.8, 0.0), (17.8, 1.6), (17.0, 2.0), (15.4, 2.0), (15.0, 1.5), (9.4, 1.5), (9.2, 2.6),
                        (7.2, 2.9), (7.0, up - 0.8), (6.2, up), (3.0, up), (0.0, up - 0.8)], mat, 28)
    hub.data.transform(Matrix.Translation((*W["at"], W["floor"])))
    return [coloured(wall, mat, PRINT, "well"), coloured(hub, mat, PRINT, "black")], [floor, plate]


def sweep_lines(sheet):
    """The lid's hollow: its two edges, the crease at the foot of its front, and rows of points up to its back."""
    front = L.SWEEP["front"]
    line = pane_edge()

    def across(x, t):
        y0, y1 = L.sweep_edges(x)
        return x, y0 + t * (y1 - y0)
    xs = [-64.0 + 4.0 * k for k in range(33)]

    def row(t):
        """The columns, with the window's edge's own among them."""
        own = line[[0.0, 0.16, 1.0].index(t) if t < 1.0 else -1][0]
        return sorted([x for x in xs if abs(x - own) > 1.2] + [own])
    edge = [front[0]] + [across(x, 0.0) for x in row(0.0)] + [front[-1]] + [across(x, 1.0) for x in row(1.0)[::-1]]
    sheet.line(edge, L.lid_z, closed=True)
    foot = [across(x, 0.16) for x in row(0.16)[1:-1]]
    sheet.line(foot, L.lid_z)
    sheet.line(line, L.lid_z)
    for x, y in (across(x, t) for x in xs[2:-2] for t in (0.4, 0.62, 0.82)):
        if distance(list(zip(line, line[1:])), x, y) > 1.3:
            sheet.points.append(Vector((x, y)))
            sheet.heights.append(L.lid_z(x, y))
    return edge, foot


def pane_edge():
    """The smoked window's left edge, a curve across the hollow from its front to its back."""
    parts = []
    for x, y in L.SWEEP["window"]:
        y0, y1 = L.sweep_edges(x)
        parts.append((min(1.0, max(0.0, (y - y0) / (y1 - y0))), x))
    parts[0], parts[-1] = (0.0, parts[0][1]), (1.0, parts[-1][1])
    out = []
    for t in (0.0, 0.16, 0.3, 0.45, 0.6, 0.75, 0.88, 1.0):
        x = L.curve_at(parts, t)
        y0, y1 = L.sweep_edges(x)
        out.append((x, y0 + t * (y1 - y0)))
    return out


def in_pane(line, x, y):
    """Whether a point of the hollow is in the window: right of its left edge."""
    return x > L.curve_at([(b, a) for a, b in line], y)


def lid(m):
    """The lid: its domed top with the hollow, its edge and skirt, its underside and its two curved arms; its origin
    the point it swings about."""
    mat, outline = m["case"], L.mirrored(L.LID["outline"])
    within = inset(outline, 0.9)

    def row(d, drop):
        return [(x, y, L.lid_z(x, y) - drop) for x, y in (inset(outline, d) if d else outline)]
    sheet = Sheet()
    sheet.line(within, L.lid_z, closed=True)
    edge, crease = sweep_lines(sheet)
    sheet.fill(lambda x, y: inside(within, x, y) and not inside(edge, x, y), L.lid_z, 8.0)
    face = printed(sheet.build("lid", lambda x, y: inside(within, x, y), mat), mat)
    line = pane_edge()
    paint(face, m["gloss"], PRINT.swatch("window"),
          lambda c, n, kind: inside(edge, c.x, c.y) and in_pane(line, c.x, c.y))
    crisp(smoothed(face, 30.0), list(zip(edge, edge[1:] + edge[:1])) + list(zip(crease, crease[1:])))
    rim_ = strip("lid_edge", [row(0.0, 1.3), row(0.25, 0.45), row(0.9, 0.0)], mat, closed=True)
    skirt = L.LID["skirt"]
    sides = strip("lid_skirt", [row(3.0, 3.0), row(3.0, skirt), row(0.4, skirt), row(0.0, 1.3)], mat, closed=True)
    below, under = Sheet(), row(3.0, 3.0)
    foot_ = [(x, y) for x, y, _ in under]
    below.line(foot_, [z for _, _, z in under], closed=True)
    below.fill(lambda x, y: inside(foot_, x, y), lambda x, y: L.lid_z(x, y) + L.sweep_drop(x, y) - 3.6, 20.0)
    inner = below.build("lid_under", lambda x, y: inside(foot_, x, y), mat, flip=True)
    clamp = lathe("clamp", [(0.0, -1.0), (12.0, -1.0), (15.0, -1.4), (16.5, 0.0), (16.5, 4.0)], mat, 24)
    clamp.data.transform(Matrix.Translation((*L.WELL["at"], 72.6)))
    parts = [face, coloured(rim_, mat, PRINT, "case"), coloured(sides, mat, PRINT, "skirt"),
             coloured(inner, mat, PRINT, "skirt"), coloured(facing(clamp, (0.0, 0.0, -1.0)), mat, PRINT, "black")]
    hy, hz = L.LID["hinge"]
    for s in (-1, 1):
        x = s * L.LID["arms"]
        rows = [[(x + e * 2.4, hy + r * math.cos(math.radians(a)), hz + r * math.sin(math.radians(a)))
                 for e, r in ((-1, 25.6), (1, 25.6), (1, 31.0), (-1, 31.0))] for a in range(180, 223, 6)]
        parts.append(coloured(solid("arm", rows, mat), mat, PRINT, "skirt"))
    whole = join([p if p is face else smoothed(p) for p in parts], "lid")
    hinge = Vector((0.0, hy, hz))
    whole.data.transform(Matrix.Translation(-hinge))
    return whole, hinge


def capped(name, rings, mat):
    """A button through rings of (outline, z), each taken from the button's middle."""
    return solid(name, [[(x, y, z) for x, y in ring] for ring, z in rings], mat)


def buttons(m):
    """POWER, OPEN and RESET, each its top's middle at its origin, with where it goes; and the lights."""
    mat, B, out = m["case"], L.BUTTONS, {}
    a, b, turn = B["oval"]
    lean = Matrix.Rotation(math.radians(turn), 2)
    oval = [tuple(lean @ Vector((a * math.cos(t), b * math.sin(t)))) for t in [2 * math.pi * k / 40 for k in range(40)]]
    shapes = {n: (oval, B[n], 0.9) for n in ("power", "reset")}
    middle = (0.0, (B["open"]["back"][1] + B["open"]["front"][1]) / 2)
    shapes["open"] = ([(x - middle[0], y - middle[1]) for x, y in L.open_bar()], middle, 1.0)
    for name, (shape, at, up) in shapes.items():
        rings = [(shape, -4.0), (shape, up - 0.7), (inset(shape, 0.25), up - 0.25), (inset(shape, 0.8), up)]
        part = coloured(capped(name, rings, mat), mat, PRINT, "button" if name != "open" else "accent")
        paint(part, mat, lambda co, at=at: top_uv(Vector((co.x + at[0], co.y + at[1], 0.0))),
              lambda c, n, kind: n.z > 0.8)
        slope = Matrix.Rotation(math.atan(L.top_z(at[0], at[1] + 3.0) - L.top_z(at[0], at[1] - 3.0)) / 6.0, 4, "X")
        part.data.transform(slope)
        out[name] = (smoothed(part, 40.0), Vector(folded(*flat(*at), 0.3)))
    name = "access" if L.KIND == "saturn" else "power"
    lit, unlit = ("lit", "smoke") if L.KIND == "saturn" else ("green", "green_off")
    x, y = L.LIGHTS[name]
    for part_name, tone in (("light", lit), ("light_off", unlit)):
        part = coloured(disc(part_name, 0.0, 0.0, 1.5, -0.3, 0.2, m["gloss"], 14), m["gloss"], PRINT, tone)
        out[part_name] = (part, Vector(folded(*flat(x, y), 0.3)))
    return out


def compact_disc(m):
    """The CD, its middle at its origin, its label up."""
    r, t = L.DISC["r"], L.DISC["thickness"]
    face = MEDIA.uv("disc", 2 * r, 2 * r)
    part = disc("cd", 0.0, 0.0, r, -t / 2, t / 2, m["disc"], 64)
    return printed(part, m["disc"], lambda co: face(co.x + r, r - co.y))


# ---- The focused clip ------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def opening_at(f):
    """How far open the lid is."""
    if f < 10:
        return 0.0
    if f < 46:
        return back_out(phase(f, 10, 22), 1.2)
    if f < 176:
        return 1.0 - ease_in(phase(f, 46, 55))
    if f < 208:
        return back_out(phase(f, 176, 188), 1.2)
    return 1.0 - ease_in(phase(f, 208, 216))


def disc_pose(f):
    """The CD: it comes in from the front, tipped as the lid is, onto the hub, spins, and goes out the same way."""
    if f < 22 or f >= 206:
        return Pose(scale=HIDDEN)
    into = smooth(phase(f, 27, 42)) if f < 186 else 1.0 - smooth(phase(f, 187, 200))
    shown = back_out(phase(f, 22, 29)) if f < 186 else 1.0 - ease_in(phase(f, 198, 206))
    way = 1.0 - into
    out = max(0.0, way - 0.2) / 0.8                        # level over the hub first or last, so it clears it
    return Pose(y=-52.0 * out, z=8.0 * min(1.0, way / 0.2) + 52.0 * out * out, pitch=-32.0 * out,
                scale=max(HIDDEN, shown), spin=-360.0 * 8.0 * phase(f, 62, 172))


def timeline(f):
    if L.KIND == "saturnjp":      # its light is POWER's, lit from POWER until POWER again, once the lid has shut
        lit, power = 60 <= f < 226, max(tap(f, 58), tap(f, 222))
    else:                         # ACCESS flickers while the CD is read
        lit = 62 <= f < 100 and (f // 3) % 3 != 2 or 104 <= f < 168 and (f // 9) % 4 == 0
        power = tap(f, 58)
    t = phase(f, 106, 168)
    k = math.sin(math.pi * t)
    return {"lid": Pose(pitch=L.LID["open"] * opening_at(f)), "cd": disc_pose(f),
            "open": Pose(z=-1.4 * max(tap(f, 7), tap(f, 173))), "power": Pose(z=-1.4 * power), "reset": Pose(),
            "light": Pose() if lit else Pose(z=-SINK), "light_off": Pose(z=-SINK) if lit else Pose(),
            "start": Pose(z=-1.2 * tap(f, 102)),
            "dpad": Pose(pitch=7.0 * k * math.sin(2 * math.pi * 3.0 * t),
                         roll=7.0 * k * math.cos(2 * math.pi * 2.0 * t)),
            "a": Pose(z=-1.8 * max(tap(f, f0) for f0 in (112, 136, 158))),
            "b": Pose(z=-1.8 * max(tap(f, f0) for f0 in (120, 146))),
            "c": Pose(z=-1.8 * max(tap(f, f0) for f0 in (128, 152)))}


# ---- Main ------------------------------------------------------------------------------------------------------------

def materials(images, kind):
    """The materials: the case's and the strip's from `print`, the rest from `media`."""
    atlases = {n: bpy.data.images.load(os.path.join(images, f"{kind}_{n}.png")) for n in ("print", "media")}
    return {name: material(name, L.COLOURS["print"], r, atlases["print" if name in ("case", "gloss") else "media"])
            for name, r in ROUGHNESS.items()}


def console(m):
    """The set's part of the console, shaded."""
    upper, seam, marks, rows = walls(m)
    face, creases, z = top(m, rows)
    upper = join([upper, face], "upper")
    bm = bmesh.new()
    bm.from_mesh(upper.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02)      # one skin, so the top turns smoothly into the walls
    bm.to_mesh(upper.data)
    bm.free()
    shell = [crisp(smoothed(upper, 32.0), creases, above=60.0), smoothed(seam)]
    deep, floor = well(m)
    shell += [smoothed(p) for p in lower(m) + ports(m) + rear(m) + deep + slot(m, z)]
    floor = [smoothed(p) for p in floor]
    shade(floor, floor + shell, strength=0.35)             # lightly, or its labels would be lost
    shade(shell, shell, ground=0.0)                        # not under the strip: what it covers would smudge what shows
    over = strip_(m)
    shade(over, over, strength=0.6)
    marks = [smoothed(p) for p in marks + vents(m)]        # what lies on the walls, unshaded
    shade(marks, marks, strength=0.0)
    return shell + floor + over + marks


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    kind = args[2] if len(args) > 2 else "saturn"
    L.use(kind)
    import saturn_pad                                      # it reads the kind's measurements
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = materials(images, kind)
    parts = buttons(m)
    parts["lid"] = lid(m)
    parts["cd"] = (smoothed(compact_disc(m)), Vector((*L.WELL["at"], L.WELL["floor"] + 3.2)))
    pad, moving = saturn_pad.controller(m)
    parts.update(moving)
    for part, _ in parts.values():
        if not part.data.color_attributes:
            shade([part], [part], strength=0.0)
    whole = join(console(m) + pad, "saturn")
    finish("saturn", whole, parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, kind, shaded=True)


if __name__ == "__main__":
    main()
