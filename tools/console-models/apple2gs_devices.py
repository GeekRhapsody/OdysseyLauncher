"""The Apple IIGS card's AppleColor RGB monitor, Apple 3.5 Drive and its disk, keyboard and mouse (apple2gs.py puts them together).
Blender's Python. apple2gs_layout.py has the measurements.

The monitor is one loft from its face back: the deep front frame, the waist, the housing, whose top slopes down to its rounded
back; the screen's frame is cut into it, sloping in to the tube's edge. The drive has its slot and its eject button's place cut
into it. The keyboard's case follows its deck's curve, a groove running round it; its keys stand in a well, each row's leaning its
own way. The mouse's top rises to a ridge under the palm. Snow White's grooves and the joints are printed.
"""

import math

import bmesh
from mathutils import Vector

import apple2gs_layout as L
from amiga import paint, rounded, solid
from apple2gs_computer import loft, moved, outline, plastic, printed, raised, tint, upright, way
from card import curve, smoothed
from macintosh import coiled
from mega_drive_cartridge import bevel, boolean, box
from relief import strip
from retro_pc_kit import grid, tube


# ---- The monitor -----------------------------------------------------------------------------------------------------

def tube_edge(k=1.0):
    """The tube's edge, (x, z): an oblong with bowed sides, k of its size."""
    g = L.MONITOR["glass"]
    (a, b), (bow_u, bow_v), points = g["half"], g["bow"], []
    corners = rounded(0.0, 0.0, 2 * a, 2 * b, g["r"], 5)
    for p, q in zip(corners, corners[1:] + corners[:1]):
        count = 7 if math.dist(p, q) > 20.0 else 1
        points += [(p[0] + (q[0] - p[0]) * i / count, p[1] + (q[1] - p[1]) * i / count) for i in range(count)]
    return [(k * u * (1 - bow_u * (v / b) ** 2), g["z"] + k * v * (1 - bow_v * (u / a) ** 2)) for u, v in points]


def frame_edge(grow=0.0):
    """The screen's frame at the monitor's face, a corner to each of the tube's edge's."""
    o, g, points = L.MONITOR["opening"], L.MONITOR["glass"], []
    (a, b), (z0, z1) = g["half"], o["z"]
    half, tall, middle = o["half"] + grow, (z1 - z0) / 2 + grow, (z0 + z1) / 2
    for u, z in tube_edge():
        x, y = u / a, (z - g["z"]) / b
        k = 1.0 / max(1e-6, abs(x), abs(y))                             # out to the oblong's side
        points.append((half * max(-1.0, min(1.0, x * k)), middle + tall * max(-1.0, min(1.0, y * k))))
    return points


def glass_at(x, z):
    """How far behind the monitor's face the glass is: its edge all at one depth, its middle bulging towards the viewer."""
    g = L.MONITOR["glass"]
    (a, b) = g["half"]
    return g["deep"] - g["bulge"] * max(0.0, 1 - (x / a) ** 2) * max(0.0, 1 - ((z - g["z"]) / b) ** 2)


def housing(mat):
    """The monitor's case, from its face back."""
    m, b = L.MONITOR, L.MONITOR["back"]
    half, high, r = m["half"], m["height"], m["r"]

    def frame(y, inset):
        return [(x, y, z) for x, z in rounded(0.0, high / 2, 2 * (half - inset), high - 2 * inset, r - inset, 4)]
    seam, (y0, y1) = m["seam"], m["waist"]
    rings = [frame(0.0, 2.2), frame(0.7, 0.7), frame(2.2, 0.0), frame(seam - 0.7, 0.0), frame(seam + 0.7, 0.0), frame(m["front"], 0.0), frame(y0, 2.6)]
    rings += [upright(b["half"], b["height"], b["r"], y) for y in (y1, 190.0, 250.0, b["edge"])]
    rings += [upright(L.back_half(y), b["height"] - b["fall"] * (y - b["edge"]), 3.0, y) for y in (326.0, 338.0, 350.0, 360.0, 368.0, 374.0, 377.0)]
    part = solid("monitor", rings, mat)
    sunk = [[(x, glass_at(x, z) + d, z) for x, z in tube_edge()] for d in (3.0, 0.0)]
    boolean(part, solid("frame", sunk + [[(x, y, z) for x, z in edge] for edge, y in ((frame_edge(), 0.0), (frame_edge(0.4), -1.0))], mat))
    grid(part, 26.0)
    return part


def monitor(mat, glow):
    """The monitor on the computer: its case, its controls, what it stands on, and its glass."""
    m, b = L.MONITOR, L.MONITOR["back"]
    part = plastic(housing(mat), mat)
    deep, (z0, z1), y1 = m["glass"]["deep"], m["opening"]["z"], m["waist"][1]
    in_frame = lambda c: abs(c.x) < m["opening"]["half"] and z0 < c.z < z1 and 0.05 < c.y < deep + 3.1  # noqa: E731
    for tone, towards in (("under", lambda n: n.z < -0.3), ("lit", lambda n: n.x > 0.3), ("shady", lambda n: n.x < -0.3)):
        tint(part, mat, tone, lambda c, n, towards=towards: in_frame(c) and towards(n))
    tint(part, mat, "mask", lambda c, n: in_frame(c) and c.y > glass_at(c.x, c.z) + 0.3)
    tint(part, mat, "front", lambda c, n: c.y < 2.3 and n.z < -0.5 and not in_frame(c))        # its lower edge, a line in the grid
    tint(part, mat, "joint", lambda c, n: abs(c.y - m["seam"]) < 0.71)
    printed(part, mat, "mfoot", lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and c.z < z0 and c.y < 1.0)
    printed(part, mat, "mside", lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.9 and y1 < c.y < b["edge"])
    printed(part, mat, "mtop", lambda co: (co.x, co.y), lambda c, n: n.z > 0.8 and c.y > y1 and c.z > 100.0)
    printed(part, mat, "mback", lambda co: (-co.x, co.z), lambda c, n: c.y > b["edge"] and n.z < 0.5)
    parts = [smoothed(part, 30.0)]
    for y0, y2, low, high in (m["switch"],) + m["wheels"]:
        hole = tint(box("hole", b["half"] - 1.0, b["half"] + 0.15, y0 - 1.2, y2 + 1.2, low - 0.8, high + 0.8, mat), mat, "recess")
        parts += [hole, plastic(box("control", b["half"] - 1.0, b["half"] + 1.4, y0, y2, low, high, mat), mat)]
    stand = box("stand", -125.0, 125.0, 24.0, 300.0, -m["foot"], 0.5, mat)
    parts += [tint(stand, mat, "recess"), glass(glow)]
    return moved(parts, *m["at"], L.FEET + L.HEIGHT + m["foot"] * m["scale"], m["scale"])


def glass(mat):
    """The tube's face, bulging out towards the viewer, its picture drawn as it's seen from in front."""
    g, (w, h) = L.MONITOR["glass"], L.GLASS_MM
    rings = [[(x, glass_at(x, z), z) for x, z in tube_edge(k)] for k in (0.0, 0.2, 0.38, 0.55, 0.7, 0.82, 0.92, 1.0)]
    part = strip("glass", rings, mat, closed=True)
    bm = bmesh.new()
    bm.from_mesh(part.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)             # its middle
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(part.data)
    bm.free()
    if part.data.polygons[0].normal.y > 0:
        part.data.flip_normals()
    paint(part, mat, lambda co: (0.5 + co.x / w, 0.5 + (co.z - g["z"]) / h), lambda c, n, kind: True)
    return smoothed(part, 60.0)


# ---- The 3.5 drive and its disk --------------------------------------------------------------------------------------

def drive(mat):
    d = L.DRIVE
    high = d["height"]

    def ring(inset, z):
        return raised(outline(d["half"] - inset, inset, d["depth"] - inset, d["r"], (70.0, 140.0)), lambda y: z)
    part = loft("drive", [ring(0.9, 0.0), ring(0.0, 0.9), ring(0.0, high - 2.2), ring(0.6, high - 0.6), ring(2.0, high)], mat)
    x0, x1, z0, z1 = d["slot"]
    boolean(part, box("slot", x0, x1, -5.0, 100.0, z0, z1, mat))
    a0, _, b0, b1 = d["button"]
    boolean(part, box("place", a0 - 0.2, d["half"] + 5.0, -5.0, 5.2, b0 - 0.2, b1 + 0.2, mat))
    grid(part, 26.0)
    plastic(part, mat)
    printed(part, mat, "dfront", lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and c.y < 0.5)
    printed(part, mat, "dtop", lambda co: (co.x, co.y), lambda c, n: n.z > 0.9 and c.z > high - 0.1)
    printed(part, mat, "dside", lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.9 and abs(c.x) > d["half"] - 0.1)
    tint(part, mat, "black", lambda c, n: x0 - 0.1 < c.x < x1 + 0.1 and z0 - 0.1 < c.z < z1 + 0.1 and c.y > 0.05)
    tint(part, mat, "well", lambda c, n: c.x > a0 - 0.3 and b0 - 0.3 < c.z < b1 + 0.3 and 0.05 < c.y < 5.3)
    x, y = d["at"]
    feet = [tint(box("foot", sx * 46.0 - 6.0, sx * 46.0 + 6.0, fy - 6.0, fy + 6.0, -d["feet"], 0.5, mat), mat, "foot")
            for sx in (-1, 1) for fy in (18.0, 188.0)]
    return moved([smoothed(part, 30.0)] + feet, x, y, d["feet"])


def eject(mat):
    """The drive's eject button and its hole for a paper clip, its own middle at its origin; and its place."""
    a0, a1, b0, b1 = L.DRIVE["button"]
    x, z = (a0 + a1) / 2, (b0 + b1) / 2
    button = box("eject", a0 - x, a1 - x, -0.4, 3.0, b0 - z, b1 - z, mat)
    bevel(button, 0.5, segments=1)
    plastic(button, mat)
    hole = L.DRIVE["hole"] - x
    return [smoothed(button, 30.0), tint(box("hole", hole - 0.8, hole + 0.8, -0.5, 0.5, -0.8, 0.8, mat), mat, "black")], on_drive(x, 0.0, z)


def in_use(mat):
    """The drive's light, lit, over the dark one printed on its front; and its place."""
    a0, a1, b0, b1 = L.DRIVE["light"]
    half, tall = (a1 - a0) / 2, (b1 - b0) / 2
    lit = tint(box("drive_light", -half, half, -0.35, 0.35, -tall - 0.3, tall + 0.3, mat), mat, "red")
    return lit, on_drive((a0 + a1) / 2, -0.1, (b0 + b1) / 2)


def on_drive(x, y, z):
    d = L.DRIVE
    return Vector((d["at"][0] + x, d["at"][1] + y, d["feet"] + z))


def disk(mat):
    """The 3.5-inch disk, its outer edge's middle at its origin, lying flat, its shutter's end going in; and its place, seated."""
    (w, long), t = L.DISK["size"], L.DISK["thick"]
    part = box("disk", -w / 2, w / 2, 0.0, long, -t / 2, t / 2, mat)
    bevel(part, 0.6, segments=1)
    tint(part, mat, "shell")
    printed(part, mat, "disk", lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    x0, x1, z0, z1 = L.DRIVE["slot"]
    return smoothed(part, 30.0), on_drive((x0 + x1) / 2, -L.DISK["seat"], (z0 + z1) / 2)


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def slab(mat):
    """The keyboard's case: its deck's curve, the groove round it, its well."""
    k, stops = L.KEYBOARD, [y for y, _ in L.DECK[1:-1]]
    foot = lambda y: 0.2 + 0.055 * y  # noqa: E731
    below = lambda d: lambda y: L.deck(y) - d  # noqa: E731

    def ring(inset, height):
        return raised(outline(k["half"] - inset, inset, k["depth"] - inset, max(0.8, k["r"] - inset), stops), height)
    lip, low = k["lip"], k["lip"] + k["gap"]
    part = loft("keyboard", [ring(4.0, foot), ring(1.8, lambda y: foot(y) + 2.4), ring(0.9, below(low)), ring(k["sunk"] + 0.6, below(low - 0.1)),
                             ring(k["sunk"] + 0.6, below(lip)), ring(0.0, below(lip - 0.1)), ring(0.0, below(1.7)), ring(0.6, below(0.5)),
                             ring(1.8, below(0.0)), ring(k["rim"], below(0.0)), ring(k["rim"], below(3.4))], mat)
    grid(part, 26.0, "x")
    plastic(part, mat)
    under = lambda c: L.deck(c.y) - c.z  # noqa: E731
    inside = lambda c: abs(c.x) < k["half"] - k["rim"] + 0.1 and k["rim"] - 0.1 < c.y < k["depth"] - k["rim"] + 0.1  # noqa: E731
    tint(part, mat, "recess", lambda c, n: lip - 0.05 < under(c) < low - 0.02 and not inside(c))
    tint(part, mat, "well", lambda c, n: inside(c) and 0.2 < under(c) < 3.6)
    x0, x1 = L.kx(L.BLANK[0]), L.kx(L.BLANK[1])
    rows = [y for y, _ in L.DECK if L.ROW_Y[5] < y < L.ROW_Y[0]]
    ys = [L.ROW_Y[5]] + rows + [L.ROW_Y[0]]
    blank = solid("blank", [[(x0, y, L.deck(y) - 3.4), (x1, y, L.deck(y) - 3.4), (x1, y, L.deck(y) + 0.5), (x0, y, L.deck(y) + 0.5)] for y in ys], mat)
    plastic(blank, mat)
    printed(blank, mat, "keys", lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    return [smoothed(part, 30.0), smoothed(blank, 20.0)]


def key_cap(mat, name, corners, y0, y1):
    """A key: its skirt, and its smaller top above it. corners: its foot's, (x, y, the ways in from each), anticlockwise; it leans as
    the deck does between y0 and y1."""
    k = L.KEY
    z0, z1 = L.deck(y0), L.deck(y1)
    long = math.hypot(y1 - y0, z1 - z0)
    along, up = Vector((0.0, (y1 - y0) / long, (z1 - z0) / long)), Vector((0.0, -(z1 - z0) / long, (y1 - y0) / long))

    def ring(high, part):
        """The outline `part` of the way in from the skirt's to the top's, its corners cut."""
        cut, points = 0.9, []
        inner = [(x + sx * k["side"] * part, y + (k["front"] if sy > 0 else -k["back"]) * part, sx, sy) for x, y, sx, sy in corners]
        for n, (x, y, sx, sy) in enumerate(inner):
            before, after = inner[n - 1], inner[(n + 1) % len(inner)]
            for x2, y2 in ((before[0], before[1]), (after[0], after[1])):
                d = math.hypot(x2 - x, y2 - y)
                points.append((x + (x2 - x) / d * cut, y + (y2 - y) / d * cut))
        return [Vector((x, y0, z0)) + along * ((y - y0) / (y1 - y0) * long) + up * high for x, y in points]
    part = solid(name, [ring(-3.0, 0.0), ring(k["skirt"], 0.0), ring(k["skirt"] + 0.5, 0.22), ring(k["high"], 1.0)], mat)
    tint(part, mat, "key_side")
    tint(part, mat, "key_shade", lambda c, n: n.x < -0.5)
    tint(part, mat, "key_front", lambda c, n: n.y < -0.5)
    printed(part, mat, "keys", lambda co: (co.x, y0 + (co - Vector((co.x, y0, z0))).dot(along) / long * (y1 - y0)),
            lambda c, n: n.dot(up) > 0.98)
    return smoothed(part, 30.0), -up


def oblong(x0, x1, y0, y1):
    return [(x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)]


def keys(mat):
    """The keys, each by its name: it, and the way it goes when it's pressed."""
    caps = {}
    for name, x, row, wide, _, *rows in L.KEYS:
        x0, x1, y0, y1 = L.key_box(x, row, wide, *rows)
        corners = oblong(x0, x1, y0, y1)
        if name == "return":                                            # its upper half goes on into the row behind
            left, _, _, far = L.key_box(L.RETURN_TOP, 2, 1.0)
            corners, y1 = [(x0, y0, 1, 1), (x1, y0, -1, 1), (x1, far, -1, -1), (left, far, 1, -1), (left, y1, 1, -1), (x0, y1, 1, -1)], far
        caps[name] = key_cap(mat, name, corners, y0, y1)
    return caps


def back_strip(mat):
    """The strip behind the keys, and Reset, which stands on it."""
    k = L.KEYBOARD
    s, (z0, z1) = k["strip"], k["strip"]["z"]

    def ring(inset, z):
        return raised(outline(s["half"] - inset, k["depth"] - 6.0, s["back"] - inset, s["r"]), lambda y: z)
    part = loft("strip", [ring(3.0, z0), ring(0.0, z0 + 4.0), ring(0.0, z1 - 2.0), ring(0.6, z1 - 0.6), ring(1.8, z1)], mat)
    plastic(part, mat)
    printed(part, mat, "strip", lambda co: (co.x, co.y), lambda c, n: n.z > 0.9 and c.z > z1 - 0.1)
    x0, x1, y0, y1, high = k["power"]
    reset = solid("reset", [[(x, y, z1 - 0.4) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))],
                            [(x, y, z1 + high) for x, y in ((x0 + 0.7, y0 + 0.7), (x1 - 0.7, y0 + 0.7), (x1 - 0.7, y1 - 0.7), (x0 + 0.7, y1 - 0.7))]], mat)
    bevel(reset, 0.6, segments=1)
    tint(reset, mat, "key_side")
    tint(reset, mat, "key_front", lambda c, n: n.y < -0.5)
    printed(reset, mat, "strip", lambda co: (co.x, co.y), lambda c, n: n.z > 0.5)
    return smoothed(part, 30.0), smoothed(reset, 30.0)


# ---- The mouse and the leads -----------------------------------------------------------------------------------------

def mouse(mat):
    m = L.MOUSE
    below = lambda d: lambda y: L.mouse_top(y) - d  # noqa: E731

    def ring(inset, height):
        return raised(outline(m["half"] - inset, inset, m["long"] - inset, m["r"], [y for y, _ in m["top"][1:-1]] + [66.0]), height)
    part = loft("mouse", [ring(1.4, lambda y: 0.4), ring(0.0, lambda y: 2.0), ring(0.0, below(m["seam"])), ring(0.0, below(2.6)),
                          ring(0.8, below(0.8)), ring(2.6, below(0.0))], mat)
    plastic(part, mat)
    printed(part, mat, "mouse", lambda co: (co.x, co.y), lambda c, n: n.z > 0.85)
    printed(part, mat, "mouse_side", lambda co: (co.y, co.z), lambda c, n: abs(n.z) < 0.4 and abs(n.x) > 0.3)
    tint(part, mat, "front", lambda c, n: n.y < -0.9 and c.z < L.mouse_top(0.0) - m["seam"])
    return moved([smoothed(part, 38.0)], *m["at"])


def plug(mat, at, way_out):
    """An Apple Desktop Bus plug's grip in one of the keyboard's ends, and where its lead leaves it. way_out: -1 left, 1 right."""
    x, y, z = at
    rings = [[(x + way_out * out, y + a, z + b) for a, b in rounded(0.0, 0.0, wide, tall, 2.0, 2)]
             for out, wide, tall in ((-1.0, 14.0, 10.5), (15.0, 14.0, 10.5), (16.5, 9.0, 7.0), (22.0, 6.0, 6.0))]
    return smoothed(tint(solid("plug", rings, mat), mat, "plug"), 40.0), Vector((x + way_out * 21.0, y, z))


def leads(mat):
    """The keyboard's lead, coiled, going back between the drive and the computer; and the mouse's, into the keyboard."""
    k = L.KEYBOARD
    (cx, front), (y, z, _), half = k["at"], k["port"], k["strip"]["half"]
    left, a = plug(mat, (cx - half, front + y, z), -1)
    right, b = plug(mat, (cx + half, front + y, z), 1)
    start = curve([a, a + Vector((-12.0, 3.0, -8.0)), (-214.0, 6.0, 6.5), (-196.0, 30.0, 6.0), (-172.0, 34.0, 6.0), (-157.0, 48.0, 6.0)], 6)
    coil = coiled([(-157.0, 48.0, 6.0), (-152.0, 80.0, 6.0), (-151.5, 200.0, 6.0)], 26, 3.8)
    parts = [left, right, tube("lead", way(start), 1.9, mat, 6), tube("coil", coil, 1.7, mat, 5)]
    m = L.MOUSE
    nose = Vector((m["at"][0], m["at"][1] + m["long"] - 1.0, 7.0))
    path = curve([nose, nose + Vector((0.0, 12.0, -1.0)), (188.0, 18.0, 2.2), (206.0, 52.0, 2.2), (190.0, 74.0, 2.2), (166.0, 56.0, 2.2),
                  (157.0, 20.0, 2.2), (146.0, -10.0, 9.0), b + Vector((8.0, 0.0, 0.0)), b], 7)
    parts.append(tube("mouse_lead", way(path), 1.9, mat, 6))
    for part in parts[2:]:
        smoothed(tint(part, mat, "cable"), 60.0)
    return parts
