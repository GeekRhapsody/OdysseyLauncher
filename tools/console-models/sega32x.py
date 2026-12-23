"""The console theme's Sega 32X system model (godot/themes/console/models/systems/sega32x.glb): the European Mega Drive 32X plugged
into the first European Mega Drive.

Built in Blender from the real one's measurements (sega32x_layout.py). Its case is one skin through rings of points that answer to
each other all the way round: the underside, the seam, the matt skirt bulging up to the wave, the ledge there, the hood rising
behind it, the glossy shield all but flat, and the satin dish down to its floor. Holes are then cut in it: the slot, pointed at its
ends, six vents over each shoulder, the hollow for the sockets' plate at the back. Under it are the collar, its edge cut to the
Mega Drive's dome, and the plug that goes down into the slot. The badge is a plate on the shield. The two dust flaps meet along the
slot's middle in a trough. The Mega Drive is mega_drive.py's own build(), its door held open by the plug.

Black on a dark grid, it shows by its edges and its gloss: the light a studio's lamps would leave on it, seen as this card is
turned, is in its vertex colours (mega_drive.lit()), with the shade in its hollows and under the 32X.

A node tree (card.finish()): the root holding the Mega Drive; that holding its slot's door on its hinge and the 32X; the 32X
holding its two flaps, each on its hinge, and the cartridge (the 32X's own shell; waiting over its slot, shrunk to nothing).

The `focused` clip (8 s, looping): the 32X eases loose and hops out of the slot, the door springing shut under it, turns once round
in the air and drops back in, its plug pushing the door open; then the cartridge drops into the 32X, throwing its flaps open, and
seats with a push; later it rises out, the flaps springing shut behind it, and goes.

Four materials (satin, gloss: the Mega Drive's; case, shield: the 32X's) and two textures, within the system model budget. Run from
the repo root:

    python tools/console-models/sega32x_print.py artifacts/sega32x
    blender -b --factory-startup --python tools/console-models/sega32x.py -- artifacts/sega32x godot/themes/console/models/systems/sega32x.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mega_drive as console  # noqa: E402
import mega_drive_layout as MD  # noqa: E402
import sega32x_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive import finished, lit, prism_y, prism_z, true_normals, welded  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, new_object  # noqa: E402
from relief import Sheet, inside, strip  # noqa: E402

ROUGHNESS = dict(case=0.5, shield=0.2)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
PLACE = Vector(L.PLACE)

everywhere = lambda c, n, kind: True  # noqa: E731


def plain(part, m, tone):
    """A part of the case in one of its swatches."""
    return coloured(part, m["case"], ATLAS, tone)


# ---- The case's rings --------------------------------------------------------------------------------------------------

def bezier(a, b, c, d, t):
    s = 1 - t
    return a * s ** 3 + b * (3 * t * s * s) + c * (3 * t * t * s) + d * t ** 3


def skirt(seam, wave, t):
    """From the seam to the wave: straight up off the seam, rolled over, then a long flat slope."""
    rise = wave.z - seam.z
    out = Vector((seam.x - wave.x, seam.y - wave.y, 0.0))
    return bezier(seam, seam + Vector((0, 0, 0.42 * rise)), wave + out * 0.42 - Vector((0, 0, 0.20 * rise)), wave, t)


def hood(foot, gloss, dish, t):
    """From the wave's ledge to the shield's edge: steep off the ledge, rolled over to run on into the shield."""
    out = Vector((foot.x - gloss.x, foot.y - gloss.y, 0.0))
    slope = (dish.z - gloss.z) / max(1.0, math.hypot(dish.x - gloss.x, dish.y - gloss.y))
    top = gloss + out * 0.36 - Vector((0, 0, 0.36 * out.length * (slope + 0.14)))
    return bezier(foot, foot + Vector((0, 0, 0.40 * (gloss.z - foot.z))) - out * 0.10, top, gloss, t)


def towards(a, b, d):
    """a moved d towards b across the plan."""
    way = Vector((b.x - a.x, b.y - a.y, 0.0))
    return a + way.normalized() * min(d, way.length * 0.5)


def dish_at(edge, floor, t):
    """From the dish's edge down to its floor: a lip all but level, then a slope that eases into the floor."""
    p = edge.lerp(floor, t)
    lip = 0.45
    drop = smooth(phase(t, lip, 1.0))
    p.z = edge.z + (floor.z - edge.z) * drop + 0.35 * math.sin(math.pi * min(1.0, t / lip)) * (1 - drop)
    return p


def root_line(count):
    """Half the collar's foot on the underside, a point for each of a mould line's."""
    half, front, back, r = L.ROOT
    path = [Vector((0, front)), Vector((half - r, front))]
    path += [Vector((half - r + r * math.sin(a), front + r - r * math.cos(a))) for a in (math.pi / 2 * k / 8 for k in range(1, 9))]
    path += [Vector((half - r + r * math.cos(a), back - r + r * math.sin(a))) for a in (math.pi / 2 * k / 8 for k in range(9))]
    path.append(Vector((0, back)))
    run = [0.0]
    for p, q in zip(path, path[1:]):
        run.append(run[-1] + (q - p).length)
    out = []
    for k in range(count):
        want = run[-1] * k / (count - 1)
        i = max(j for j in range(len(path) - 1) if run[j] <= want + 1e-9)
        out.append(path[i].lerp(path[i + 1], min(1.0, (want - run[i]) / max(1e-9, run[i + 1] - run[i]))))
    return out


def column(seam, wave, gloss, dish, floor, root):
    """The case's points up one side at one place round it, from inside the collar to the dish's floor, and how each ends the
    ring under it: "case", "groove" (dark) or "shield"."""
    foot, inner = Vector((root.x, root.y, 0.0)), towards(root.to_3d(), Vector((0, 5, 0)), L.COLLAR["thick"])
    lip = L.collar_z(root.x, root.y)
    out = [(Vector((inner.x, inner.y, -0.1)), "groove"), (Vector((inner.x, inner.y, min(-0.3, lip + 0.5))), "groove"),
           (inner.lerp(foot, 0.4) + Vector((0, 0, lip)), "case"), (foot + Vector((0, 0, max(lip + 0.5, lip * 0.5))), "case"),
           (foot, "case")]
    room = min(1.0, 0.9 * math.hypot(seam.x - foot.x, seam.y - foot.y) / L.UNDER[0][0])
    way = Vector((foot.x - seam.x, foot.y - seam.y, 0.0)).normalized()
    for d, z in L.UNDER:
        out.append((Vector((seam.x + way.x * d * room, seam.y + way.y * d * room, z)), "case"))
    low, deep = seam - Vector((0, 0, 0.35)), towards(seam, foot, 0.7)
    out += [(low, "case"), (deep - Vector((0, 0, 0.35)), "groove"), (deep + Vector((0, 0, 0.35)), "groove"),
            (seam + Vector((0, 0, 0.35)), "groove")]
    start = seam + Vector((0, 0, 0.35))
    out += [(skirt(start, wave, t), "case") for t in (0.12, 0.24, 0.36, 0.48, 0.60, 0.72, 0.86, 1.0)]
    ledge = towards(wave, gloss, 0.9)
    behind = towards(wave, gloss, 1.5)
    out += [(ledge - Vector((0, 0, 0.35)), "case"), (behind - Vector((0, 0, 0.8)), "groove")]
    out += [(hood(behind - Vector((0, 0, 0.8)), gloss, dish, t), "case") for t in (0.13, 0.26, 0.39, 0.52, 0.65, 0.78, 0.89, 1.0)]
    out += [(towards(gloss, dish, 0.25) - Vector((0, 0, 0.5)), "groove"),
            (towards(gloss, dish, 0.7) - Vector((0, 0, 0.45)), "groove"),
            (towards(gloss, dish, 1.0) + Vector((0, 0, 0.12)), "shield")]
    near, far = towards(gloss, dish, 1.9) + Vector((0, 0, 0.55)), towards(dish, gloss, 0.8)
    out += [(near.lerp(far, t), "shield") for t in (0.0, 0.33, 0.67, 1.0)]
    out += [(towards(dish, gloss, 0.45) - Vector((0, 0, 0.45)), "groove"), (dish + Vector((0, 0, 0.05)), "groove")]
    out += [(dish_at(dish, floor, t), "case") for t in (0.10, 0.24, 0.40, 0.52, 0.64, 0.76, 0.88, 1.0)]
    return out


def rings():
    """The case's rings, bottom first, each all the way round from the front's middle (anticlockwise), and each one's kind."""
    lines = {name: [Vector(p) for p in L.mould_line(name)] for name in ("seam", "wave", "gloss", "dish", "floor")}
    count = len(lines["seam"])
    columns = [column(*(line[k] for line in lines.values()), root) for k, root in enumerate(root_line(count))]
    kinds = [kind for _, kind in columns[0]]
    out = []
    for r in range(len(kinds)):
        half = [c[r][0] for c in columns]
        half[0].x = half[-1].x = 0.0
        out.append([tuple(p) for p in half] + [(-p.x, p.y, p.z) for p in half[-2:0:-1]])
    return out, kinds


def shell(m):
    """The case, whole: a closed skin through its rings."""
    lines, kinds = rings()
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in ring] for ring in lines]
    count = len(lines[0])
    for r, (a, b) in enumerate(zip(verts, verts[1:])):
        for i in range(count):
            j = (i + 1) % count
            bm.faces.new([a[i], a[j], b[j], b[i]]).material_index = {"case": 0, "groove": 1, "shield": 2}[kinds[r + 1]]
    under = bm.faces.new(verts[0][::-1])
    bmesh.ops.triangulate(bm, faces=[under], ngon_method="EAR_CLIP")
    obj = new_object("sega32x", bm, m["case"])
    obj.data.materials.append(m["groove"])
    obj.data.materials.append(m["shield"])
    names = [mat.name for mat in obj.data.materials]
    paint(obj, m["shield"], ATLAS.swatch("gloss"), lambda c, n, kind: kind == names[2])
    paint(obj, m["case"], ATLAS.swatch("body"), lambda c, n, kind: kind == names[0])
    paint(obj, m["case"], ATLAS.swatch("dark"), lambda c, n, kind: kind == names[1])
    whole = welded([obj] + dish_floor(m, lines[-1]), "sega32x")
    while len(whole.data.materials) > 2:                   # the grooves' own was only to tell them apart
        whole.data.materials.pop(index=1)
    return whole


def dish_floor(m, ring):
    """The dish's floor round the slot, and the slot's shaft: closed at its foot, so the case stays one solid to cut into."""
    hole, edge = opening(), [p[:2] for p in ring]
    heights = {(round(x, 4), round(y, 4)): z for x, y, z in ring}
    level = lambda x, y: heights.get((round(x, 4), round(y, 4)), 49.9 + 1.2 * (y - 12.3) / 19.7)  # noqa: E731
    sheet = Sheet()
    sheet.line(edge, level, closed=True)
    sheet.line(hole, level, closed=True)
    floor = sheet.build("floor", lambda x, y: inside(edge, x, y) and not inside(hole, x, y), m["case"])
    middle, half = (hole[0][1] + L.OPENING[-1][1]) / 2, (L.OPENING[-1][1] - hole[0][1]) / 2
    # Under its edge it is wider, and square, for the flaps to hang in (all but square, so no two of its points meet).
    room = [(x * 1.06, middle + math.copysign(half + L.ROOM, y - middle) + (y - middle) * 0.02) for x, y in hole]
    steps = [(room, lambda x, y: L.SHAFT), (room, lambda x, y: 49.0), (hole, lambda x, y: 49.0), (hole, level)]
    walls = strip("shaft", [[(x, y, z(x, y)) for x, y in path] for path, z in steps], m["case"], closed=True)
    walls.data.flip_normals()
    foot = Sheet()
    foot.line(room, lambda x, y: L.SHAFT, closed=True)
    foot = foot.build("foot", lambda x, y: inside(room, x, y), m["case"])
    return [plain(floor, m, "body"), plain(walls, m, "dark"), plain(foot, m, "dark")]


# ---- What is cut into it -----------------------------------------------------------------------------------------------

def opening():
    return L.OPENING + [(-x, y) for x, y in L.OPENING[-2:0:-1]]


def vent_cutters(m):
    """The slits over an end's shoulder: each follows the hood, deep mm into it, its foot on the wave's ledge."""
    v, out = L.VENTS, []
    y0, y1 = v["y"]
    fx, fz = v["foot"]
    for k in range(v["count"]):
        tx, tz = v["top"][k % 2]
        lean = v["lean"] / (tz - fz)                       # they lean back as they rise
        way = Vector((fx - tx, fz - tz)).normalized()
        off = Vector((-way.y, way.x))                      # out of the hood
        bulge = Vector((fx + tx, fz + tz)) / 2 + off * 1.6
        deep = -off * v["deep"]
        line = [Vector((tx, tz)), bulge, Vector((fx, fz))]
        outside = [p + off * 6.0 for p in line]
        within = [line[0] + deep * 0.55, line[1] + deep, line[2] + deep]
        profile = [tuple(p) for p in outside + within[::-1]]
        y = y0 + (y1 - y0) * k / (v["count"] - 1)
        for side in (-1, 1):
            slit = prism_y("slit", [(side * x, z) for x, z in profile], y - v["width"] / 2, y + v["width"] / 2, m["case"])
            slit.data.transform(Matrix(((1, 0, 0, 0), (0, 1, lean, -lean * fz), (0, 0, 1, 0), (0, 0, 0, 1))))
            fix_normals(slit)
            out.append(slit)
    return out


def fix_normals(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()


def case(m):
    """The case with its holes cut."""
    body = finished(shell(m))
    skin = body.data.copy()                                # what its curves face, before the holes break them up
    x0, x1 = L.REAR["x"]
    z0, z1 = L.REAR["z"]
    y, wide = L.REAR["y"], L.REAR["wide"]
    hollow = prism_z("hollow", [(x0, y), (x1, y), (x1 + wide, y + 7.0), (x0 - wide, y + 7.0)], z0 - 1.0, z1 + 0.4, m["case"])
    for cutter, tone in [(hollow, "body")] + [(slit, "dark") for slit in vent_cutters(m)]:
        plain(cutter, m, tone)
        boolean(body, cutter)
    return skinned(finished(body), skin)


def skinned(obj, skin):
    """Gives obj's corners the normals of the skin it was cut from, wherever its faces still lie on it."""
    verts, faces = [v.co.copy() for v in skin.vertices], [list(p.vertices) for p in skin.polygons]
    tree = BVHTree.FromPolygons(verts, faces)
    own = [Vector(n.vector) for n in skin.corner_normals]
    normals = [Vector(n.vector) for n in obj.data.corner_normals]
    for p in obj.data.polygons:
        hit, normal, index, gap = tree.find_nearest(p.center)
        if gap > 0.03 or normal.dot(p.normal) < 0.95:
            continue
        loops = skin.polygons[index].loop_indices
        for i in p.loop_indices:
            co = obj.data.vertices[obj.data.loops[i].vertex_index].co
            weights = [1.0 / max(1e-4, (co - verts[skin.loops[j].vertex_index]).length) ** 2 for j in loops]
            normals[i] = sum((own[j] * w for j, w in zip(loops, weights)), Vector()).normalized()
    obj.data.normals_split_custom_set(normals)
    return obj


# ---- The parts on it ---------------------------------------------------------------------------------------------------

def on_shield(tree, u, v):
    """The shield's point under a place on the badge's plane: that runs up the middle of the shield from its front edge."""
    front, rear_ = Vector(L.GLOSS[0]), Vector(L.DISH[0])
    up = (rear_ - front).normalized()
    out = Vector((1, 0, 0)).cross(up)
    v += 1.75 * (u / 39.5) ** 2                            # the photographs saw it over the shield's falling sides
    hit = tree.ray_cast(front + Vector((u, 0, 0)) + up * v + out * 8.0, -out)[0]
    return hit, out


def badge(m, body):
    """The badge: its plate, printed, standing a little off the shield, and its edge."""
    tree = BVHTree.FromPolygons([v.co for v in body.data.vertices], [list(p.vertices) for p in body.data.polygons])
    edge = L.outline()
    u0, u1, v0, v1 = L.BADGE_VIEW
    uv = ATLAS.uv("badge", u1 - u0, v1 - v0)
    sheet = Sheet()
    sheet.line(edge, lambda u, v: 0.0, closed=True)
    sheet.fill(lambda u, v: inside(edge, u, v), lambda u, v: 0.0, 7.0)

    def place(u, v, _):
        p, out = on_shield(tree, u, v)
        return p + out * 0.3
    plate = sheet.build("badge", lambda u, v: inside(edge, u, v), m["shield"], lambda u, v, z: (u, v, z))
    paint(plate, m["shield"], lambda co: uv(co.x - u0, v1 - co.y), everywhere)
    for vertex in plate.data.vertices:
        vertex.co = place(*vertex.co)
    around = edge[::-1]
    under = [on_shield(tree, u, v)[0] - Vector((0, 0, 0.1)) for u, v in around]
    side = strip("edge", [under, [place(u, v, 0) for u, v in around]], m["shield"], closed=True)
    return [plate, coloured(side, m["shield"], ATLAS, "silver")]


def rear(m):
    """The sockets' plate, printed, in the hollow at the back."""
    (x0, x1), (z0, z1), y = L.REAR["x"], L.REAR["z"], L.REAR["y"] + 0.06
    plate = strip("rear", [[(x1, y, z), (x0, y, z)] for z in (z0, z1)], m["case"])
    uv = ATLAS.uv("rear", x1 - x0, z1 - z0)
    paint(plate, m["case"], lambda co: uv(x1 - co.x, z1 - co.z), everywhere)
    return plate


def plug(m):
    """The plug: round at its front's corners, stepped at its back's, its two shields' windows and the connector's edge."""
    p = L.PLUG
    half, front, back, (step, step_y), r = p["half"], p["front"], p["back"], p["ends"], p["r"]
    turn = [(half - r + r * math.sin(a), front + r - r * math.cos(a)) for a in (math.pi / 2 * k / 6 for k in range(7))]
    right = turn + [(half, step_y), (step, step_y), (step, back)]
    body = prism_z("plug", right + [(-x, y) for x, y in reversed(right)], p["foot"], 0.2, m["case"])
    bevel(body, 0.7, segments=1)
    parts = [plain(body, m, "body")]
    (a, b), (z0, z1) = p["windows"]
    for side in (-1, 1):
        x0, x1 = sorted((side * a, side * b))
        for y0, y1 in ((front - 0.05, front + 0.3), (back - 0.3, back + 0.05)):
            parts.append(plain(box("window", x0, x1, y0, y1, z0, z1, m["case"]), m, "steel"))
    parts.append(plain(box("edge", -44.0, 44.0, -7.3, -5.7, p["foot"] - 1.2, p["foot"] + 0.5, m["case"]), m, "pcb"))
    return parts


def flap_edge(side):
    """A flap's outer edge (side -1 the front flap's, 1 the back one's), from its right end round to its left: half the opening, a
    little smaller, with a point wherever the trough's ends reach it."""
    whole = console.inset(opening(), L.FLAP["gap"])
    out = [(y - L.FLAP["middle"]) * side for _, y in whole]
    first = next(k for k in range(len(whole)) if out[k - 1] <= 0.0 < out[k])
    edge = [p for p, d in zip(whole[first:] + whole[:first], out[first:] + out[:first]) if d > 0.0]
    if side < 0:
        edge.reverse()
    top, foot = L.FLAP["trough"]
    for x in (top, foot, -foot, -top):
        k = next(k for k in range(len(edge) - 1) if edge[k][0] > x > edge[k + 1][0])
        (x0, y0), (x1, y1) = edge[k], edge[k + 1]
        edge.insert(k + 1, (x, y0 + (y1 - y0) * (x - x0) / (x1 - x0)))
    return edge


def flap(m, side):
    """A dust flap, where it lies shut: a trough across its middle that deepens to where the two meet, a bead along the edge
    there. And its hinge."""
    f, edge = L.FLAP, flap_edge(side)
    top, foot = f["trough"]
    outer = lambda x: MD.straight([(px, py) for px, py in reversed(edge) if abs(px) < 49.0], x)  # noqa: E731
    ends, lie = max(x for x, _ in opening()) - f["gap"] - 0.2, f["middle"] + side * 0.15
    outline = [(x, lie) for x in (-ends, -top, -foot, 0.0, foot, top, ends)] + edge

    def height(x, y):
        """Down in the trough, up on the bead beside it."""
        t = min(1.0, max(0.0, (outer(x) - y) / (outer(x) - lie)))
        inwards = min(1.0, max(0.0, (top - abs(x)) / (top - foot)))
        beads = 0.45 if inwards == 0.0 and abs(y - lie) < 0.3 else 0.0
        return f["z"] - f["deep"] * inwards * math.sin(math.pi / 2 * t) + beads
    sheet = Sheet()
    sheet.line(outline, height, closed=True)
    for x in (-top, -foot, foot, top):
        sheet.line([(x, lie + (outer(x) - lie) * t) for t in (0.0, 0.12, 0.35, 0.62, 0.84, 1.0)], height)
    for x in (-20.0, 0.0, 20.0):
        for t in (0.12, 0.35, 0.62, 0.84):
            y = lie + (outer(x) - lie) * t
            sheet.points.append(Vector((x, y)))
            sheet.heights.append(height(x, y))
    bead = lie + side * 1.0
    for a in (-1, 1):
        sheet.line([(a * (top + 0.4), bead), (a * (ends - 1.4), bead)], height)
    keep = lambda x, y: inside(outline, x, y)  # noqa: E731
    part = plain(sheet.build("flap", keep, m["case"]), m, "body")
    under = strip("under", [[(x, y, height(x, y) - drop) for x, y in outline] for drop in (1.4, 0.0)], m["case"], closed=True)
    if side > 0:
        under.data.flip_normals()
    y0, y1 = sorted((lie + side * 1.8, lie + side * 5.6))
    marks = [box("mark", x - 0.3, x + 0.3, y0, y1, f["z"] - 0.2, f["z"] + 0.22, m["case"]) for x in (-44.0, -48.5, 44.0, 48.5)]
    whole_ = join([part, plain(under, m, "body")] + [plain(k, m, "body") for k in marks], "flap")
    return whole_, Vector((0.0, outer(0.0), f["z"]))


# ---- The cartridge -----------------------------------------------------------------------------------------------------

def cartridge(m):
    """The 32X's cartridge, standing on its foot at its origin, its label to the front: a slab, its front raised between two ears
    that lean outwards to their foot, its label sunk in it."""
    c = L.CART
    half, h, r = c["half"], c["height"], c["corner"]
    turn = [math.pi / 2 * k / 5 for k in range(6)]
    outline = [(-half, 0.0), (half, 0.0)] + [(half - r + r * math.cos(a), h - r + r * math.sin(a)) for a in turn]
    outline += [(-x, z) for x, z in reversed(outline[2:])]
    slab = prism_y("cartridge", outline, *c["ears"], m["case"])
    bevel(slab, 1.3, segments=2)
    a, b = c["ear"]
    side = [(b, 0.0), (a, h - 5.0), (a - 1.0, h - 1.6), (a - 3.0, h - 0.3)]
    front = prism_y("front", side + [(-x, z) for x, z in reversed(side)], c["front"], c["back"], m["case"])
    bevel(front, 1.6, segments=2)
    x0, x1, z0, z1 = c["label"]
    boolean(front, box("recess", x0 - 0.5, x1 + 0.5, c["front"] - 2.0, c["front"] + 0.7, z0 - 0.5, z1 + 0.5, m["case"]))
    parts = [plain(p, m, "cart") for p in (slab, front)]
    face = strip("label", [[(x, c["front"] + 0.62, z) for x in (x0, x1)] for z in (z0, z1)], m["case"])
    uv = ATLAS.uv("label", x1 - x0, z1 - z0)
    paint(face, m["case"], lambda co: uv(co.x - x0, z1 - co.z), everywhere)
    edge = plain(box("edge", -44.0, 44.0, -0.8, 0.8, -1.2, 0.5, m["case"]), m, "pcb")
    return finished(join(parts + [face, edge], "cartridge"))


# ---- The focused clip --------------------------------------------------------------------------------------------------

UP, LOOSE = 62.0, 5.0                                    # how high the 32X hops: its plug clears the Mega Drive's dome
OUT, TOP, TURN, IN = 12, 31, (23, 39), 50      # leaving the slot, highest, turning while the plug is clear of the dome, back in


CLEAR = 201                                  # the frame the cartridge's foot is over the flaps again


def lifted(f):
    """How far the 32X is over its place: it eases loose, pops out, drops back in and settles with a little bounce."""
    if f < OUT:
        return LOOSE * smooth(phase(f, 4, OUT))
    if f < TOP:
        return LOOSE + (UP - LOOSE) * ease_out(phase(f, OUT, TOP))
    if f < IN:
        return UP * (1 - ease_in(phase(f, TOP, IN)))
    return 2.6 * math.sin(math.pi * phase(f, IN, IN + 7))


def cart_up(f):
    """How far over its seat the cartridge is."""
    above = L.CART["above"]
    if f < 61 or f >= 219:                                 # shrunk to nothing, where it doesn't count in the card's fit
        return 0.0
    if f < 72 or f >= 212:
        return above
    if f < 90:
        return above * (1 - ease_in(phase(f, 72, 90)))
    if f < 196:
        return -1.4 * math.sin(math.pi * phase(f, 90, 97))
    return above * ease_out(phase(f, 196, 212))


def md_door(f):
    """The Mega Drive's door: held open by the plug's front, which is behind its hinge, until its foot is over it."""
    foot = PLACE.z + L.PLUG["foot"] + lifted(f)
    reach = PLACE.y + L.PLUG["front"] - MD.DOOR["y"][0]
    deep = MD.DOOR["z"] + 0.7 - foot
    if deep >= MD.DOOR["y"][1] - MD.DOOR["y"][0]:
        return MD.DOOR["open"]
    return math.degrees(math.atan2(deep, reach)) if deep > 0.0 else 0.0


def flaps_open(f):
    """The 32X's flaps: the cartridge's foot, all but at their hinges, throws them open; they spring shut once it is out."""
    c, d = L.CART, L.FLAP
    deep = d["z"] + 0.6 - c["seat"] - cart_up(f) if 72 <= f < 212 else 0.0
    if deep > 0.0:
        return min(d["open"], math.degrees(math.atan2(deep, 0.5)))
    return d["open"] * (1 - smooth(phase(f, CLEAR, CLEAR + 6))) if f >= CLEAR else 0.0


def timeline(f):
    x32 = Pose(z=lifted(f), spin=360.0 * smooth(phase(f, *TURN)))
    size = back_out(phase(f, 62, 70)) if f < 140 else 1 - ease_in(phase(f, 211, 218))
    cart = Pose(z=cart_up(f), scale=HIDDEN if f < 62 or f >= 218 else max(HIDDEN, size))
    swing = flaps_open(f)
    return {"sega32x": x32, "cartridge": cart, "door": Pose(pitch=-md_door(f)), "flap_front": Pose(pitch=-swing),
            "flap_back": Pose(pitch=swing)}


# ---- Main --------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = console.console_materials(images)
    printed = bpy.data.images.load(os.path.join(images, "sega32x_print.png"))
    m.update(materials(dict.fromkeys(("case", "shield"), "#FFFFFF"), ROUGHNESS, dict(case=printed, shield=printed)))
    m.update(materials(dict(groove="#FFFFFF"), dict(groove=0.5)))

    still, moving = console.build(m)
    door, hinge, _ = moving.pop("door")
    for name in ("light", "power", "reset"):               # off, and still on this card
        part = moving.pop(name)[0]
        if name == "light":
            bpy.data.objects.remove(part)
        else:
            still.append(part)
    still.append(moving.pop("light_off")[0])
    md = true_normals(finished(welded(still, "megadrive")))
    finished(door)

    body = case(m)
    extras = [finished(p) for p in badge(m, body) + [rear(m)] + plug(m)]
    x32 = join([body] + extras, "sega32x")
    flaps = {name: flap(m, side) for name, side in (("flap_front", -1), ("flap_back", 1))}
    for part, _ in flaps.values():
        finished(part)
    for name, (part, _) in flaps.items():
        part.name = part.data.name = name
    ours = [x32] + [part for part, _ in flaps.values()]
    for part in ours:
        part.data.transform(Matrix.Translation(PLACE))
    lit([md, door], [md, door, x32], L.YAW, L.PITCH)
    lit(ours, [md] + ours, L.YAW, L.PITCH, L.SWATCHES, (L.ATLAS, L.ATLAS))
    cart = cartridge(m)
    lit([cart], [cart], L.YAW, L.PITCH, L.SWATCHES, (L.ATLAS, L.ATLAS), reach=6.0, strength=0.4, rays=24)

    door.data.transform(Matrix.Translation(-hinge))
    for part in ours:
        part.data.transform(Matrix.Translation(-PLACE))
    parts = {"door": (door, hinge), "sega32x": (x32, PLACE)}
    for name, (part, axis) in flaps.items():
        part.data.transform(Matrix.Translation(-axis))
        parts[name] = (part, axis, "sega32x")
    parts["cartridge"] = (cart, Vector((*L.CART["at"], L.CART["seat"])), "sega32x")
    finish("sega32x", md, parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Sega 32X", shaded=True)


if __name__ == "__main__":
    main()
