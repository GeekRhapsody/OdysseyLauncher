"""The console theme's Xbox 360 system model (godot/themes/console/models/systems/xbox360.glb): the first Xbox 360 in white, its
hard drive on it, and its wireless controller.

Built in Blender from xbox360_layout.py's measurements, whose docstring says what its shapes are and how they were measured. The
case is one skin (skin()): its front and back are sheets with the slot, the sockets and the dishes cut in them, its top and
underside are lofted between them, and all of them take the normals of the surface they follow, so the waist shades evenly. Its
ends are thin rims round their grilles; the drive is a sheet over the left end's own outline, its chrome band and edge under it.
The controller is xbox360_pad.py's. The printing is two textures (xbox360_print.py's). The launcher draws no shadows, so what the
gaps and hollows hold is baked into the vertex colours (relief.shade).

All of it is built lying flat, as it was measured, then stood on its right end (stood()) if xbox360_layout.STANDING.

A node tree (card.finish()): the root (the turn to a three-quarter view; then the model spec's fit) holding the set; the set
holding the tray (and on it the disc), eject, power and its lit mark, the Ring of Light's four quadrants lit, and the
controller's sticks, d-pad, A, B, X, Y and its own ring's first quadrant lit. What is not there at rest is shrunk to nothing.

The `focused` clip (just over 10 s, looping). Its lights are the real ones', as Microsoft's support article 907624 gives them:
green; at power on, the power light comes on and the ring goes round three times; then the upper left quadrant stays lit, on the
console and on the controller, for controller 1; the power light flashes while the tray moves; at power off, the light goes out
and the ring goes round three times. Between them, eject brings the tray out, a disc (a made-up game, Odyssey) goes on it and in,
and the game is played on the controller.

Four materials (case, gloss, parts, shine) and two 1024² textures, within the system model budget. Run from the repo root:

    python tools/console-models/xbox360_print.py artifacts/xbox360
    blender -b --factory-startup --python tools/console-models/xbox360.py -- artifacts/xbox360 godot/themes/console/models/systems/xbox360.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xbox360_layout as L  # noqa: E402
import xbox360_pad  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import boolean, box, join, material  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

PRINT, PARTS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES), Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
TOP, FRONT = PRINT.uv("top", L.WIDTH, L.DEPTH), PRINT.uv("front", L.WIDTH, L.HEIGHT)
BACK, GRILLE = PARTS.uv("back", L.WIDTH, L.HEIGHT), PARTS.uv("grille", L.DEPTH, L.HEIGHT)
ROUGHNESS = dict(case=0.55, gloss=0.3, parts=0.5, shine=0.25)

ENDS = L.HALF - L.RIM["round"]
COLUMNS = [ENDS * (2 * k / 28 - 1) for k in range(29)]
CORNER = [0.76, 0.81, 0.85, 0.88, 0.91, 0.935, 0.955, 0.97, 0.985, 0.995, 1.0]          # the rounding's rows, by share of the height
FLAT = [62.0, 95.0, 129.5, 164.0, 197.0]                                               # the top's, by y
UPRIGHT = [-0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6]


def everywhere(c, n, kind):
    return True


def case(part, m, tone="case", mat="case"):
    return coloured(part, m[mat], PRINT, tone)


def part_tone(part, m, tone, mat="parts"):
    return coloured(part, m[mat], PARTS, tone)


def capsule(cx, cz, w, h, n=8):
    """A slot's outline, anticlockwise: w across, h up, its ends round."""
    r = min(w, h) / 2
    if w >= h:
        ends = ((cx + w / 2 - r, cz, -90.0), (cx - w / 2 + r, cz, 90.0))
    else:
        ends = ((cx, cz + h / 2 - r, 0.0), (cx, cz - h / 2 + r, 180.0))
    return [(x + r * math.cos(math.radians(a + 180.0 * k / n)), z + r * math.sin(math.radians(a + 180.0 * k / n))) for x, z, a in ends for k in range(n + 1)]


def circle(cx, cz, r, n=40):
    return [(cx + r * math.cos(2 * math.pi * k / n), cz + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ---- The case's skin -------------------------------------------------------------------------------------------------

def slope(surface, x, z, e=0.15):
    return (surface(x + e, z) - surface(x - e, z)) / (2 * e), (surface(x, z + e) - surface(x, z - e)) / (2 * e)


def true_normals(obj, surface, way):
    """Gives a face the normals of the surface it follows, y = surface(x, z), facing way (-1 the front, 1 the back): its
    triangles are uneven, and their own would break up the light. A face is asked for at its middle's side of a dish's rim."""
    mesh, normals = obj.data, []
    for p in mesh.polygons:
        p.use_smooth = True
        cx, _, cz = p.center
        for i in p.loop_indices:
            co = mesh.vertices[mesh.loops[i].vertex_index].co
            x, z = co.x + (cx - co.x) * 0.06, co.z + (cz - co.z) * 0.06
            dx, dz = slope(surface, x, z, 0.02)
            normals.append(Vector((dx, -1.0, dz)).normalized() * -way)
    mesh.normals_split_custom_set(normals)
    return obj


def section_z(x, v):
    return L.MIDDLE + L.half_height(x) * v


def face_outline():
    """The front's own sheet from in front, anticlockwise."""
    low, high = ([(x, section_z(x, s * L.SPLIT)) for x in COLUMNS] for s in (-1, 1))
    right, left = ([(s * ENDS, section_z(ENDS, v)) for v in UPRIGHT] for s in (1, -1))
    return low + right + high[::-1] + left[::-1]


def sheet(name, mat, surface, holes, creases, step, way):
    outline = face_outline()

    def keep(x, z):
        return inside(outline, x, z) and not any(inside(h, x, z) for h in holes)
    face = CutSheet()
    face.cut([(outline, True)] + [(h, True) for h in holes] + [(c, True) for c in creases], surface)
    face.fill(keep, surface, step, clear=0.5)
    return true_normals(face.build(name, keep, mat, lambda x, z, y: (x, y, z), flip=way > 0), surface, way)


def loft(m, over):
    """The top (over 1) or the underside (-1), from the front's sheet round to the back's."""
    points, normals = [], []
    ways = [(v, L.front_y, -1) for v in CORNER] + [(y, None, 0) for y in FLAT] + [(v, L.rear_y, 1) for v in reversed(CORNER)]
    for k, (v, surface, way) in enumerate(ways):
        row, facing = [], []
        for x in COLUMNS:
            e = 0.2
            rise = (L.half_height(x + e) - L.half_height(x - e)) / (2 * e)
            flat = Vector((-rise, 0.0, over)) if over > 0 else Vector((-rise, 0.0, -1.0))
            z = section_z(x, over * (v if surface else 1.0))
            if surface and v < 0.99:
                dx, dz = slope(surface, x, z, 0.05)
                n = Vector((dx, -1.0, dz)) * -way
            else:
                n = flat
            row.append((x, surface(x, z) if surface else v, z))
            facing.append(n.normalized())
        points.append(row)
        normals.append(facing)
    if over < 0:
        points, normals = points[::-1], normals[::-1]
    part = strip("sleeve", points, m["case"])
    by_vertex, mesh = [n for line in normals for n in line], part.data      # strip() makes its points row by row
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.normals_split_custom_set([by_vertex[loop.vertex_index] for loop in mesh.loops])
    if over > 0:
        paint(part, m["case"], lambda co: TOP(co.x + L.HALF, L.DEPTH - co.y), everywhere)
        return part
    return case(part, m, "under")


def end_outline():
    """An end's section, (y, z), anticlockwise from the right."""
    x = ENDS
    front = [(L.front_y(x, section_z(x, v)), section_z(x, v)) for v in CORNER]
    rear = [(L.rear_y(x, section_z(x, v)), section_z(x, v)) for v in CORNER]
    down = lambda points: [(y, L.HEIGHT - z) for y, z in points]  # noqa: E731
    top = front + [(y, section_z(x, 1.0)) for y in FLAT] + rear[::-1]
    return down(top) + [(L.rear_y(x, section_z(x, v)), section_z(x, v)) for v in UPRIGHT] + top[::-1] \
        + [(L.front_y(x, section_z(x, v)), section_z(x, v)) for v in reversed(UPRIGHT)]


def on_end(rows, side):
    """Rows of an end's outline, each a list of (y, z) and how far along x, for a strip facing outwards."""
    out = [[(side * x, y, z) for y, z in points] for points, x in rows]
    return out if side > 0 else [row[::-1] for row in out]


def end(m, side):
    """An end: its rim, and its grille set in it."""
    outline, R = end_outline(), L.RIM
    lip = inset(outline, R["wall"])
    rows = [(outline, ENDS), (inset(outline, R["round"] * 0.3), L.HALF - R["round"] * 0.3), (inset(outline, R["round"]), L.HALF), (lip, L.HALF),
            (lip, L.HALF - R["deep"])]
    rim = smoothed(strip("rim", on_end(rows[:4], side), m["case"], closed=True), 50.0)
    wall = strip("rim", on_end(rows[3:], side), m["case"], closed=True)
    plate = CutSheet()
    plate.cut([(lip, True)], lambda y, z: 0.0)
    plate.fill(lambda y, z: inside(lip, y, z), lambda y, z: 0.0, 16.0)
    x = side * (L.HALF - R["deep"])
    plate = plate.build("grille", lambda y, z: inside(lip, y, z), m["parts"], lambda y, z, h: (x, y, z), flip=side < 0)
    paint(plate, m["parts"], lambda co: GRILLE(co.y, L.HEIGHT - co.z), everywhere)
    return [case(rim, m, "rim"), case(wall, m, "socket"), plate]


def feet(m):
    """The right end's four feet, which it stands on."""
    parts, (w, h) = [], L.FEET["size"]
    x0, x1 = L.HALF - L.RIM["deep"] - 0.2, L.HALF + L.FEET["out"]
    for y, z in L.FEET["at"]:
        rows = [([(a, b) for a, b in capsule(y, z, w - 2 * d, h - 2 * d, 5)], x) for d, x in ((0.0, x0), (0.0, x1 - 0.6), (0.6, x1))]
        side = strip("foot", on_end(rows, 1), m["parts"], closed=True)
        cap = quads("foot", [([(x1, a, b) for a, b in rows[-1][0]], (1, 0, 0))], m["parts"])
        parts.append(part_tone(smoothed(join([side, cap], "foot"), 45.0), m, "rubber"))
    return parts


# ---- The front and the back --------------------------------------------------------------------------------------------

def on_front(x, z, out=0.0):
    return Vector((x, L.face_y(x, z) - out, z))


def slot_outline(grow=0.0):
    (x0, x1), S = L.SLOT["x"], L.SLOT
    return capsule((x0 + x1) / 2, S["z"], x1 - x0 + 2 * grow, S["h"] + 2 * grow, 10)


def eject_arc(d=0.0):
    """The joint between eject and the tray, from its top to its foot, d towards the tray."""
    E, S = L.EJECT, L.SLOT
    r, half = E["r"] + d, S["h"] / 2 - S["gap"]
    a = math.asin(half / r)
    return [(E["middle"] + r * math.cos(a * (1 - k / 5)), S["z"] + r * math.sin(a * (1 - k / 5))) for k in range(11)]


def bar_outlines():
    """The slot's bar in two, anticlockwise: eject, and the tray's front."""
    whole = slot_outline(-L.SLOT["gap"])
    left = [p for p in whole if p[0] < L.EJECT["middle"]]
    right = [p for p in whole if p[0] > 0.0]
    near, far = eject_arc(), eject_arc(0.8)
    return left + near[::-1], right + far


def plate(name, m, outline, sink, deep, uv, tone, step=9.0):
    """A plate that follows the front's face, sink below it, its sides running deep into it."""
    ring = [on_front(x, z, -sink) for x, z in outline]
    shape = CutSheet()
    surface = lambda x, z: L.face_y(x, z) + sink  # noqa: E731
    shape.cut([(outline, True)], surface)
    shape.fill(lambda x, z: inside(outline, x, z), surface, step)
    top = shape.build(name, lambda x, z: inside(outline, x, z), m["shine"], lambda x, z, y: (x, y, z))
    true_normals(top, surface, -1)
    paint(top, m["shine"], uv, everywhere)
    sides = strip(name, [[p + Vector((0.0, d, 0.0)) for p in reversed(ring)] for d in (0.0, deep)], m["shine"], closed=True)
    return join([top, part_tone(smoothed(sides, 40.0), m, tone, "shine")], name)


def sector(m, name, r0, r1, a0, a1, middle, sink, tone, count=10):
    """A piece of a ring on the front's face, seen from in front: angles from its right, anticlockwise."""
    cx, cz = middle
    rows = [[on_front(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / count)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * k / count)), -sink)
             for k in range(count + 1)] for r in (r1, r0)]
    return part_tone(strip(name, rows, m["shine"]), m, tone, "shine")


def front(m):
    """The faceplate: its sheet, the slot, the window, the ring's trough."""
    P, I = L.POWER, L.IR
    slot, window = slot_outline(), capsule(*I["at"], *I["size"])
    ring = circle(*P["at"], P["ring"][1], 48)
    # eject's dish meets the slot; its rim is an edge outside it
    creases = [circle(*P["at"], P["dish"][0], 56), circle(L.EJECT["middle"], L.SLOT["z"], L.EJECT["dish"][0], 36)]
    face = sheet("faceplate", m["case"], L.face_y, [slot, window, ring], creases, 7.5, -1)
    paint(face, m["case"], lambda co: FRONT(co.x + L.HALF, L.HEIGHT - co.z), everywhere)
    parts = [face]
    deep = [on_front(x, z) for x, z in slot]
    parts.append(case(strip("slot", [[p.copy() for p in reversed(deep)], [p + Vector((0.0, 1.0, 0.0)) for p in reversed(deep)]][::-1], m["case"], closed=True), m, "gap"))
    parts.append(case(strip("slot", [[p + Vector((0.0, 1.0, 0.0)) for p in reversed(deep)], [Vector((p.x, L.SLOT["deep"], p.z)) for p in reversed(deep)]][::-1],
                            m["case"], closed=True), m, "dark"))
    parts.append(case(quads("slot", [([(x, L.SLOT["deep"], z) for x, z in slot], (0, -1, 0))], m["case"]), m, "dark"))
    rim = [on_front(x, z) for x, z in reversed(window)]
    parts.append(case(strip("window", [[p + Vector((0.0, I["deep"], 0.0)) for p in rim], rim], m["case"], closed=True), m, "socket"))
    glass = strip("window", [[on_front(x, L.IR["at"][1] + s * 4.7, -I["deep"]) for x in [I["at"][0] - 11.0 + 2.2 * k for k in range(11)]] for s in (-1, 1)], m["gloss"])
    parts.append(case(smoothed(glass), m, "window", "gloss"))
    (r0, r1), sink = P["ring"], P["sink"]
    around = [on_front(x, z) for x, z in reversed(ring)]
    parts.append(case(strip("ring", [[p + Vector((0.0, sink + 0.4, 0.0)) for p in around], around], m["case"], closed=True), m, "socket"))
    parts.append(part_tone(sector(m, "ring", P["button"] + 0.03, r1, 0.0, 360.0, P["at"], sink, "ringed", 48), m, "ringed", "shine"))
    return parts


def on_back(u, v, h):
    return Vector((-u, L.rear_y(-u, v) + h, v))


def rear(m):
    """The back: its sheet, and the sockets sunk in it."""
    holes, parts = [], []
    tint = lambda obj, mat, tone: coloured(obj, mat, PRINT, tone)  # noqa: E731
    for name, (x0, x1, z0, z1) in L.SOCKETS.items():
        outline = [(-x1, z0), (-x0, z0), (-x0, z1), (-x1, z1)]
        if name == "power":                                 # its far corner is cut off
            outline[2:3] = [(-x0, z1 - 3.4), (-x0 - 3.4, z1)]
        elif name == "av":                                  # its two lower corners are
            outline[:2] = [(-x1, z0 + 2.5), (-x1 + 1.5, z0), (-x0 - 1.5, z0), (-x0, z0 + 2.5)]
        holes.append(outline)
        parts += well(outline, on_back, 7.0, m["case"], "gap", "dark", tint=tint)
    x0, x1, z0, z1 = L.SOCKETS["av"]                        # what is in them: a metal tongue, the network socket's shell
    parts.append(case(box("tongue", x0 + 9.0, x1 - 9.0, L.DEPTH - 14.0, L.rear_y(-80.0, 20.0) - 1.6, z0 + 2.2, z0 + 3.8, m["case"]), m, "metal"))
    x0, x1, z0, z1 = L.SOCKETS["lan"]
    for a, b, c, d in ((x0, x1, z1 - 2.4, z1), (x0, x0 + 1.6, z0 + 2.0, z1), (x1 - 1.6, x1, z0 + 2.0, z1)):
        parts.append(case(box("lan", a, b, L.DEPTH - 14.0, L.rear_y(-120.0, 28.0) - 2.4, c, d, m["case"]), m, "metal"))
    face = sheet("back", m["parts"], L.rear_y, [[(-u, v) for u, v in reversed(hole)] for hole in holes], [], 13.0, 1)
    paint(face, m["parts"], lambda co: BACK(L.HALF - co.x, L.HEIGHT - co.z), everywhere)
    return [face] + parts


# ---- The drive ----------------------------------------------------------------------------------------------------------

def mirrored(band, m):
    """The drive's chrome band: what it reflects, as in the photographs, in hard-edged stretches along it."""
    part_tone(band, m, "chrome", "shine")
    before = 0.0
    for y, tone in L.DRIVE["mirror"]:
        paint(band, m["shine"], PARTS.swatch(tone), lambda c, n, kind, y0=before, y1=y: y0 <= c.y < y1)
        before = y
    return band


def drive(m):
    """The hard drive on the left end: its face, one sheet over the end's own outline from the flange over the nose; its grey
    edge and the chrome band under it; the latch in its recess; the release button on the joint."""
    D, K = L.DRIVE, L.LATCH
    whole = inset(end_outline(), L.RIM["wall"] + 0.1)
    behind = [p for p in whole if p[0] > D["joint"]]
    low, high = min(z for _, z in whole), max(z for _, z in whole)
    start = next(i for i, (p, q) in enumerate(zip(behind, behind[1:] + behind[:1])) if p[1] > L.MIDDLE and q[1] < L.MIDDLE and q[0] < 100.0 and p[0] < 100.0)
    ordered = behind[start + 1:] + behind[:start + 1]       # from the joint's foot, along the underside, up the back, to its top
    extra = [70.0 + 4.0 * k for k in range(9)]
    under = sorted([(y, low) for y in extra] + [p for p in ordered if p[1] < 2.6 and p[0] < 190.0])
    over = sorted([(y, high) for y in extra] + [p for p in ordered if p[1] > L.HEIGHT - 2.6 and p[0] < 190.0], reverse=True)
    middle = [p for p in ordered if not (p[0] < 190.0 and (p[1] < 2.6 or p[1] > L.HEIGHT - 2.6))]
    outline = [(D["joint"], low)] + under + middle + over + [(D["joint"], high)]
    level = L.drive_out
    ring = inset(outline, D["round"])
    recess, latch = capsule(*K["at"], *K["recess"], 9), capsule(*K["at"], *K["size"], 9)

    def across(k):
        """The nose's lines: a share k of the way up it, all across."""
        zs = [low + D["round"] + (high - low - 2 * D["round"]) * j / 10 for j in range(11)]
        t = lambda z: min(1.0, abs(z - L.MIDDLE) / 40.0) ** 2  # noqa: E731
        return [((1 - k) * (D["foot"][0] + D["foot"][1] * t(z)) + k * (D["brow"][0] + D["brow"][1] * t(z)), z) for z in zs]
    face = CutSheet()
    face.cut([(ring, True), (recess, True)] + [(across(k), False) for k in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)], level)
    keep = lambda y, z: inside(ring, y, z) and not inside(recess, y, z)  # noqa: E731
    face.fill(keep, level, 15.0, clear=0.4)
    top = face.build("drive", keep, m["parts"], lambda y, z, h: (-L.HALF - h, y, z), flip=True)
    parts = [part_tone(smoothed(top, 50.0), m, "nose")]
    c0, c1 = D["chrome"]
    out = [level(*p) for p in outline]

    def wall(rows):
        """rows: (how far in, the height at each corner)."""
        points = [[(-L.HALF - h, y, z) for (y, z), h in zip(inset(outline, d) if d else outline, heights)] for d, heights in rows]
        return strip("edge", [row[::-1] for row in points], m["parts"], closed=True)
    chrome_low, chrome_high = [min(c0, h) for h in out], [min(c1, max(0.35, h - 3.4)) for h in out]
    foot = wall([(0.0, [-1.4] * len(out)), (0.0, chrome_low)])
    band = wall([(0.0, chrome_low), (D["inset"], chrome_low), (D["inset"], chrome_high), (0.0, chrome_high)])
    lip = wall([(0.0, chrome_high), (0.0, [max(0.3, h - D["round"]) for h in out]), (D["round"] * 0.3, [h - D["round"] * 0.3 for h in out]), (D["round"], [level(*p) for p in ring])])
    parts += [part_tone(smoothed(foot, 40.0), m, "nose"), mirrored(smoothed(band, 40.0), m), part_tone(smoothed(lip, 60.0), m, "edge")]
    o = D["out"]
    hollow = [[(-L.HALF - h, y, z) for y, z in inset(recess, d)] for d, h in ((0.0, o), (1.0, o - 0.8), (4.6, o - K["deep"]))]
    parts.append(part_tone(smoothed(strip("recess", [r[::-1] for r in hollow][::-1], m["parts"], closed=True), 60.0), m, "grey"))
    parts.append(part_tone(quads("recess", [(hollow[-1], (-1, 0, 0))], m["parts"]), m, "cap"))
    up = o + K["up"]
    rows = [[(-L.HALF - h, y, z) for y, z in (inset(latch, d) if d else latch)] for d, h in ((0.0, o - K["deep"]), (0.0, up - 0.9), (0.4, up - 0.2), (1.2, up))]
    parts.append(part_tone(smoothed(strip("latch", [r[::-1] for r in rows], m["shine"], closed=True), 60.0), m, "chrome", "shine"))
    lid = quads("latch", [(rows[-1], (-1, 0, 0))], m["shine"])
    uv, (w, h) = PARTS.uv("latch", *K["size"]), K["size"]
    paint(lid, m["shine"], lambda co: uv(co.y - K["at"][0] + w / 2, K["at"][1] + h / 2 - co.z), everywhere)
    parts.append(lid)
    (y, z), (w, h) = L.RELEASE["at"], L.RELEASE["size"]
    rows = [[(-L.HALF - out_, y + (w / 2 - d) * math.cos(a), z + (h / 2 - d) * math.sin(a)) for a in [-2 * math.pi * k / 24 for k in range(24)]]
            for d, out_ in ((0.0, -1.6), (0.0, 0.7), (0.5, 1.1))]
    button = join([strip("release", rows, m["parts"], closed=True), quads("release", [(rows[-1], (-1, 0, 0))], m["parts"])], "release")
    parts.append(part_tone(smoothed(button, 50.0), m, "grey"))
    return parts


# ---- What moves -----------------------------------------------------------------------------------------------------------

def tray(m):
    """The tray: its chrome front, and the platform behind it with the disc's well."""
    T, (x0, x1), z = L.TRAY, L.SLOT["x"], L.SLOT["z"]
    high = L.SLOT["h"] - 2 * L.SLOT["gap"]
    uv = PARTS.uv("bar", x1 - x0, high)
    shape = bar_outlines()[1]
    part = plate("tray", m, shape, 0.35, 5.0, lambda co: uv(co.x - x0, z + high / 2 - co.z), "chrome")
    a, b = L.EJECT["middle"] + L.EJECT["r"] + 1.4, x1 - 2.6
    platform = box("platform", a, b, 11.0, T["deep"], z - T["thick"] / 2, z + T["thick"] / 2, m["parts"])
    back, r, deep = T["well"]
    cutter = solid("well", [[(p, q, h) for p, q in circle((a + b) / 2, 11.0 + back, r, 56)] for h in (z + T["thick"] / 2 - deep, z + 6.0)], m["parts"])
    boolean(platform, cutter)
    part_tone(smoothed(platform, 30.0), m, "tray")
    return join([part, platform], "tray"), Vector(((a + b) / 2, 11.0 + back, z + T["thick"] / 2 - deep))


def disc(m):
    r, t = L.DISC["diameter"] / 2, L.DISC["thickness"]
    hub = circle(0.0, 0.0, L.DISC["hole"] / 2, 48)
    rim = circle(0.0, 0.0, r, 48)
    uv = PARTS.uv("disc", 2 * r, 2 * r)
    faces = [strip("disc", [[(x, y, h) for x, y in a], [(x, y, h) for x, y in b]], m["shine"], closed=True) for a, b, h in ((rim, hub, t), (hub, rim, 0.0))]
    edges = [strip("disc", [[(x, y, h) for x, y in line] for h in heights], m["shine"], closed=True) for line, heights in ((rim, (0.0, t)), (hub, (t, 0.0)))]
    part = part_tone(join(faces + edges, "disc"), m, "disc", "shine")
    paint(part, m["shine"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.9)
    return part


def mark(m):
    """The power light: the power mark lit, over the printed one."""
    (r0, r1), (b0, b1, half) = L.MARK["r"], L.MARK["bar"]
    cx, cz = L.POWER["at"]
    arc = sector(m, "power_light", r0, r1, -140.0, 140.0, (cx, cz), -0.12, "lit", 18)
    y = L.face_y(cx, cz) - 0.12
    bar = quads("power_light", [([(cx - b1, y, cz - half), (cx - b0, y, cz - half), (cx - b0, y, cz + half), (cx - b1, y, cz + half)], (0, -1, 0))], m["shine"])
    return join([arc, part_tone(bar, m, "lit", "shine")], "power_light")


def moving(m):
    """{name: (part, where it moves from)}, lying flat."""
    P = L.POWER
    parts = {}
    parts["tray"], seat = tray(m)
    parts["disc"] = disc(m)
    upright = Matrix.Rotation(math.radians(90.0 if L.STANDING else 0.0), 4, "Z")               # its label's top to the console's
    parts["disc"].data.transform(Matrix.Translation(seat + Vector((0.0, 0.0, 0.05))) @ upright)
    uv, middle, z = PARTS.uv("eject", 20.0, 20.0), L.EJECT["middle"], L.SLOT["z"]
    parts["eject"] = plate("eject", m, bar_outlines()[0], 0.35, 5.0, lambda co: uv(co.x - middle + 10.0, z + 10.0 - co.z), "chrome")
    power = plate("power", m, circle(*P["at"], P["button"], 48), 0.05, 2.4, lambda co: FRONT(co.x + L.HALF, L.HEIGHT - co.z), "bumper", 5.0)
    paint(power, m["case"], lambda co: FRONT(co.x + L.HALF, L.HEIGHT - co.z), lambda c, n, kind: n.y < -0.7)
    parts["power"], parts["power_light"] = power, mark(m)
    # The quadrants as the viewer sees them, 1 the upper left, 2 the upper right, 3 the lower left, 4 the lower right: they
    # keep to the viewer's up and down, whichever way the console stands.
    first = 180.0 if L.STANDING else 90.0
    for name, a in ((1, first), (2, first - 90.0), (3, first + 90.0), (4, first + 180.0)):
        parts[f"ring_{name}"] = sector(m, f"ring_{name}", P["ring"][0] - 0.15, P["ring"][1] - 0.12, a + 3.0, a + 87.0, P["at"], P["sink"] - 0.3, "lit")
    seats = {name: part.data.vertices[0].co.copy() for name, part in parts.items()}
    seats.update(disc=seat, power=on_front(*P["at"]), power_light=on_front(*P["at"]), tray=on_front(-56.0, z), eject=on_front(middle, z))
    seats.update({f"ring_{k}": on_front(*P["at"]) for k in range(1, 5)})
    return {name: (part, seats[name]) for name, part in parts.items()}


# ---- The focused clip ------------------------------------------------------------------------------------------------------

ON, EJECTS, OFF = 10, 72, 258                               # when power, eject and power again are pressed
ROUND = [1, 2, 4, 3]                                        # the ring's quadrants, clockwise
OUT, DROPS, BACK_IN = (76, 94), (92, 100, 116), (120, 138)
HITS = dict(a=(156, 170, 192, 212, 236), b=(163, 204, 228), x=(178, 220), y=(185, 244))


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def shown(on):
    return Pose() if on else Pose(scale=HIDDEN)


def ring_at(f):
    """The ring's lit quadrant at a frame, None for none: three times round, a third of a second and more each, then the first."""
    for start in (ON + 4, OFF + 4):
        step = (f - start) // 4
        if 0 <= step < 12:
            return ROUND[step % 4]
    return 1 if ON + 52 <= f < OFF + 4 else None


def travel(f):
    """How far out the tray is, of all its way."""
    return ease_out(phase(f, *OUT)) * (1 - smooth(phase(f, *BACK_IN)))


class Turned(Pose):
    """A pose given by its place against its rest and by its whole turn against it."""

    def __init__(self, offset=(0.0, 0.0, 0.0), turn=None, scale=1.0):
        super().__init__(*offset, scale=scale)
        self.turn = turn or Quaternion()

    def rotation(self):
        return self.turn


def disc_pose(f, up):
    """The disc against its seat: it comes down the way `up` points, turning, and is gone once the tray is in."""
    shows, falls, lands = DROPS
    if not shows <= f <= BACK_IN[1]:
        return Pose(scale=HIDDEN)
    high = 74.0 * (1 - smooth(phase(f, falls, lands)))
    return Turned(up * high, Quaternion(up, math.radians(-200.0 * (1 - ease_out(phase(f, shows, lands + 3))))), max(HIDDEN, smooth(phase(f, shows, shows + 7))))


def timeline(f, turn, pad):
    """Every part's pose. turn: the console's own axes in the set; pad: the controller's."""
    lit, going = ring_at(f), 0.0 < travel(f) and (f < OUT[1] or f > BACK_IN[0])
    up = turn @ Vector((0.0, 0.0, 1.0))
    poses = {"power": Pose(y=1.0 * max(tap(f, ON), tap(f, OFF))), "eject": Pose(y=1.0 * tap(f, EJECTS)),
             "tray": Pose(y=-L.TRAY["travel"] * travel(f)), "disc": disc_pose(f, up),
             "power_light": shown(ON + 3 <= f < OFF + 3 and not (going and f % 6 < 3))}
    poses.update({f"ring_{k}": shown(lit == k) for k in range(1, 5)})
    poses["pad_light"] = shown(ON + 52 <= f < OFF + 4)
    t = phase(f, 146, 254)
    k = min(1.0, 6.0 * t, 6.0 * (1 - t)) if 0 < t < 1 else 0.0

    def rocked(across, along):
        """Tipped about the controller's own axes, in degrees."""
        q = Quaternion((1, 0, 0), math.radians(across * k)) @ Quaternion((0, 1, 0), math.radians(along * k))
        return Turned(turn=(pad @ q.to_matrix() @ pad.inverted()).to_quaternion())
    tilt, wave = L.PAD["stick"]["tilt"], lambda n, by=0.0: math.sin(2 * math.pi * n * t + by)  # noqa: E731
    poses["left"] = rocked(tilt * wave(3.0), tilt * wave(2.0, 1.4))
    poses["right"] = rocked(tilt * 0.8 * wave(1.5, 0.8), tilt * wave(2.5))
    poses["dpad"] = rocked(4.0 * wave(2.0), 4.0 * wave(3.0, 0.7))
    normal = pad @ Vector((0.0, 0.0, 1.0))
    for name, hits in HITS.items():
        poses[name] = Pose(*(normal * -L.PAD["press"] * max(tap(f, f0) for f0 in hits)))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------------

def stood():
    """How the console, lying flat, is placed in the card: on its right end, its left up; or flat."""
    if not L.STANDING:
        return Matrix.Identity(4)
    turn = Matrix(((0, 0, 1), (0, 1, 0), (-1, 0, 0))).to_4x4()
    return Matrix.Translation((0.0, 0.0, L.HALF + L.FEET["out"])) @ turn


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (L.YAW, L.PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    prints = {name: bpy.data.images.load(os.path.join(images, f"xbox360_{name}.png")) for name in ("print", "parts")}
    m = {name: material(name, "#FFFFFF", r, prints["print" if name in ("case", "gloss") else "parts"]) for name, r in ROUGHNESS.items()}

    still = [loft(m, 1), loft(m, -1)] + front(m) + rear(m) + end(m, 1) + end(m, -1) + feet(m) + drive(m)
    held = moving(m)
    stand = stood()
    for part in still + [part for part, _ in held.values()]:
        part.data.transform(stand)
    lights = [name for name in held if name.startswith("ring") or name.endswith("light")]
    solids = [part for name, (part, _) in held.items() if name not in lights and name != "disc"]
    shade(still + solids, still + solids, reach=22.0, strength=0.62, rays=64, ground=0.0)
    whole = join(still, "xbox360")

    pad, pad_parts, pad_turn = xbox360_pad.build(m)
    shade([held[name][0] for name in lights + ["disc"]] + [pad_parts["pad_light"][0]], [whole], strength=0.0)
    whole = join([whole, pad], "xbox360")
    parts = {}
    for name, (part, where) in held.items():
        where = stand @ where
        part.data.transform(Matrix.Translation(-where))
        parts[name] = (part, where)
    place = parts["disc"][1] - parts["tray"][1]
    parts["disc"] = (parts["disc"][0], place, "tray")
    parts.update(pad_parts)
    for name, spec in parts.items():
        spec[0].name = spec[0].data.name = name
    finish("xbox360", whole, parts, lambda f: timeline(f, stand.to_3x3(), pad_turn), L.LENGTH, yaw, pitch, out, "Xbox 360", shaded=True)


if __name__ == "__main__":
    main()
