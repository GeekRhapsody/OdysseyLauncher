"""The Jaguar CD, for jaguar.py: the round body on its drum in the Jaguar's channel, its domed lid with the crescent window, the disc
under it, and the box behind with its own cartridge slot, standing out over the Jaguar's back. The measurements are
jaguar_layout.py's (CD, LID, BOX and the rest); the lid, the disc and the back are printed from jaguar_print.py's jaguar_cd.png.
Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import jaguar_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured
from mega_drive import finished, lit
from mega_drive_cartridge import box, join
from nes_kit import CutSheet, quads
from relief import inside, lathe, strip
from saturn import smooth_outline

ATLAS = Atlas(L.ATLAS, L.CD_REGIONS, L.CD_SWATCHES)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
OPEN_ANGLE = -34.0
B = L.BOX


def tint(obj, m, tone="body"):
    if tone in L.HOLLOWS:
        return coloured(obj, m["matte"], PRINT, tone)
    return coloured(obj, m["cd"], ATLAS, tone)


def flat(m, corners, way, tone="body"):
    return tint(quads("face", [(corners, way)], m["cd"]), m, tone)


def raised(points, z):
    return [(x, y, z(x, y) if callable(z) else z) for x, y in points]


def facing(part, axis, sign=1):
    """Turns a part's faces to face along an axis (0, 1, 2), or against it."""
    if sum(p.normal[axis] * p.area for p in part.data.polygons) * sign < 0:
        part.data.flip_normals()
    return part


def circle(r, z, steps=48):
    return [(r * math.cos(2 * math.pi * k / steps), L.LID["at"] + r * math.sin(2 * math.pi * k / steps), z) for k in range(steps)]


def across(count=16):
    return [B["half"] * (1 - 2 * k / count) for k in range(count + 1)]


def bow(x, ends, k):
    """A line of the box at x: k picks its bow (the edge, the wall, the crown's back, the rear)."""
    return L.bowed(x, ends, B["bows"][k])


# ---- The round body ----------------------------------------------------------------------------------------------------------

def scoop(x, y):
    """How far the thumb's hollow lowers the round body's edge."""
    S, C = L.SCOOP, L.CD
    away = (math.degrees(math.atan2(y - C["at"], x)) - S["angle"] + 180.0) % 360.0 - 180.0
    t = min(1.0, abs(away) / S["wide"])
    return S["deep"] * (1 - t * t) ** 1.5


def round_body(m):
    """The drum, the round body in its two halves with the joint between them, its sloping top round the lid, and the well."""
    C, D = L.CD, L.LID
    line = lambda d, steps=60: L.d_shape(C["r"] - d, C["at"], C["back"], steps)  # noqa: E731
    low, high = C["seam"]
    top = lambda d, z: [(x, y, z - (scoop(x, y) if y < C["at"] else 0.0)) for x, y in line(d)]  # noqa: E731
    lip = D["r"] + D["gap"]
    inner = [(x * lip / C["r"], D["at"] + (y - C["at"]) * lip / C["r"]) if y <= C["at"] + 0.01 else (math.copysign(lip, x), y) for x, y in line(0.0)]
    inside_edge = [(x, y, 88.6 - 0.8 * (scoop(x, y) if y < C["at"] else 0.0)) for x, y in inner]
    parts = [finished(tint(strip("low", [raised(line(12.0), C["under"]), raised(line(0.6), C["low"]), raised(line(0.0), C["low"] + 0.8), raised(line(0.0), low)], m["cd"]), m), 50.0),
             tint(strip("joint", [raised(line(d), z) for d, z in ((0.0, low), (0.7, low), (0.7, high), (0.0, high))], m["cd"]), m, "gap"),
             finished(tint(strip("high", [raised(line(0.0), high), top(0.1, C["top"] - 1.4), top(0.6, C["top"] - 0.4), top(1.8, C["top"] + 0.1), inside_edge], m["cd"]), m), 50.0)]
    well = strip("well", [raised(inner, L.WELL["floor"]), inside_edge], m["cd"])
    well.data.flip_normals()
    parts += [tint(well, m, "under"), flat(m, raised(inner, L.WELL["floor"]), (0, 0, 1), "under")]
    back = [(-lip, L.WELL["floor"]), (lip, L.WELL["floor"]), (lip, B["vents"]), (-lip, B["vents"])]
    parts.append(flat(m, [(x, C["back"], z) for x, z in back], (0, -1, 0), "under"))
    (r0, z0), (r1, z1) = C["drum"]
    drum = [raised(L.d_shape(r, C["at"], C["back"]), z) for r, z in ((r0, z0), (r1, z1))]
    parts.append(finished(tint(strip("drum", drum, m["cd"]), m, "under"), 50.0))
    for s in (-1, 1):                                       # the round body's back corners, beside the box
        a, b, y = s * (B["half"] - 0.5), s * C["r"], C["back"]
        corners = [(a, y, C["under"]), (b, y, C["low"]), (b, y, C["top"] - 1.0), (s * (C["r"] - 1.8), y, C["top"] + 0.1), (s * lip, y, 88.6), (s * lip, y, B["vents"]), (a, y, B["vents"])]
        parts.append(flat(m, corners, (0, 1, 0)))
    hub = lathe("hub", [(L.WELL["hub"], 0.0), (L.WELL["hub"], 1.4), (9.0, 1.4), (7.0, 2.0), (6.4, 4.4), (0.0, 4.4)], m["cd"], 24)
    hub.data.transform(Matrix.Translation((0.0, D["at"], L.WELL["floor"])))
    parts.append(tint(hub, m, "hub"))
    return parts


def open_button(m):
    """OPEN, in the round body's top, about its foot."""
    O = L.OPEN  # noqa: E741
    a = math.radians(O["angle"])
    w, h = O["size"]
    rows = [[(x, y, z) for x, y in rounded(0.0, 0.0, w - 2 * d, h - 2 * d, h / 2 - d - 0.01, 4)] for d, z in ((0.0, -2.0), (0.0, O["high"] - 0.5), (0.5, O["high"]))]
    part = finished(tint(solid("open", rows, m["cd"]), m, "gloss"), 40.0)
    part.data.transform(Matrix.Rotation(a + math.pi / 2, 4, "Z"))
    return part, Vector((O["r"] * math.cos(a), L.CD["at"] + O["r"] * math.sin(a), 87.7))


# ---- The lid and the disc --------------------------------------------------------------------------------------------------------

def lid_ring(d):
    """The lid's plan, d in from its edge: round in front, straight back, its back edge bowed."""
    D = L.LID
    r = D["r"] - d
    front = L.d_shape(r, D["at"], D["corner"], 48)
    side = [(-r, D["corner"] - 29.0 * k) for k in range(3)] + front[1:-1] + [(r, D["corner"] - 29.0 * k) for k in (2, 1, 0)]
    return side + [(x, L.bowed(x, D["corner"], D["bow"], D["r"])) for x in [r * (1 - 2 * k / 14) for k in range(1, 14)]]


def lid(m):
    """The lid about its hinge at its back: its domed top with the window cut in it, its edge, its deep back, its underside."""
    D, parts = L.LID, []
    ring, crease = lid_ring(0.0), L.d_shape(D["crease"], D["at"], D["corner"], 48)
    window = [tuple(p) for p in smooth_outline(L.WINDOW, per=2)]
    if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(window, window[1:] + window[:1])) < 0:
        window.reverse()
    sheet = CutSheet()
    sheet.cut([(ring, True), (window, True), (crease, False)], L.lid)
    keep = lambda x, y: inside(ring, x, y) and not inside(window, x, y)  # noqa: E731
    sheet.fill(keep, L.lid, 8.0)
    top = sheet.build("lid", keep, m["cd"])
    x0, x1, y0, y1 = L.LID_VIEW
    uv = ATLAS.uv("lid", x1 - x0, y1 - y0)
    paint(top, m["cd"], lambda co: uv(co.x - x0, y1 - co.y), lambda c, n, kind: True)
    parts.append(finished(top, 30.0))
    parts.append(tint(strip("edge", [raised(ring, D["low"]), raised(ring, L.lid)], m["cd"], closed=True), m))
    below = lambda x, y: L.lid(x, y) - 1.4  # noqa: E731
    under, rim = CutSheet(), lid_ring(1.6)                   # hollow, over the disc
    under.cut([(rim, True), (window, True)], below)
    kept = lambda x, y: inside(rim, x, y) and not inside(window, x, y)  # noqa: E731
    under.fill(kept, below, 14.0)
    parts.append(tint(facing(under.build("under", kept, m["cd"]), 2, -1), m, "under"))
    parts.append(tint(strip("inner", [raised(list(reversed(rim)), D["low"]), raised(list(reversed(rim)), below)], m["cd"], closed=True), m, "under"))
    parts.append(tint(strip("lip", [raised(ring, D["low"]), raised(rim, D["low"])], m["cd"], closed=True), m, "under"))
    if parts[-1].data.polygons[0].normal.z > 0:
        parts[-1].data.flip_normals()
    parts.append(tint(strip("window", [raised(list(reversed(window)), below), raised(list(reversed(window)), L.lid)], m["cd"], closed=True), m, "gap"))
    part = join(parts, "lid")
    hinge = Vector((0.0, D["corner"] + D["bow"] + 0.4, D["low"]))
    part.data.transform(Matrix.Translation(-hinge))
    return part, hinge


def disc(m):
    """The disc about its middle, its colours on its top."""
    D, z = L.DISC, L.WELL["disc"]
    r, hole, t = D["r"], D["hole"], D["thick"]
    n = 56
    ring = lambda a, h: [(a * math.cos(2 * math.pi * k / n), a * math.sin(2 * math.pi * k / n), h) for k in range(n)]  # noqa: E731
    part = strip("disc", [ring(r, 0.0), ring(r, t), ring(hole, t), ring(hole, 0.0)], m["disc"], closed=True)
    coloured(part, m["disc"], ATLAS, "silver")
    uv = ATLAS.uv("disc", 2 * r, 2 * r)
    paint(part, m["disc"], lambda co: uv(co.x + r, r - co.y), lambda c, nrm, kind: nrm.z > 0.9)
    return part, Vector((0.0, L.LID["at"], z))


# ---- The box behind -----------------------------------------------------------------------------------------------------------------

def box_top(m):
    """What is behind the lid: the vents, the deck with the slot in it, the crown over it."""
    parts, xs = [], across()
    half = B["half"]
    line = lambda ends, k, z: [(x, bow(x, ends, k), z) for x in xs]  # noqa: E731
    front = [(x, L.CD["back"], B["vents"]) for x in xs]
    parts.append(tint(facing(strip("vents", [front, line(B["foot"], 0, B["vents"])], m["cd"]), 2), m, "gap"))
    pitch = 2 * (half - 1.6) / B["bars"]
    for k in range(B["bars"]):
        x = -half + 1.6 + pitch * (k + 0.5)
        y = L.bowed(x, L.LID["corner"] + 0.5, L.LID["bow"], L.LID["r"]) + 0.6
        parts.append(tint(box("bar", x - 1.35, x + 1.35, y, bow(x, B["foot"], 0) + 1.0, B["vents"] - 0.2, B["vents"] + 1.5, m["cd"]), m))
    parts.append(tint(facing(strip("riser", [line(B["foot"], 0, B["vents"]), line(B["edge"], 0, B["deck"])], m["cd"]), 2), m))
    S = L.CD_SLOT
    wall = [(x, bow(x, B["wall"], 1)) for x in xs]
    ring = [(x, bow(x, B["edge"], 0)) for x in reversed(xs)] + wall
    hole = [(-S["half"], S["front"]), (S["half"], S["front"])] + [(x, bow(x, B["wall"], 1) - 0.4) for x in [S["half"] * (1 - 2 * k / 12) for k in range(13)]]
    sheet = CutSheet()
    sheet.cut([(ring, True), (hole, True)], lambda x, y: B["deck"])
    keep = lambda x, y: inside(ring, x, y) and not inside(hole, x, y)  # noqa: E731
    parts.append(tint(sheet.build("deck", keep, m["cd"]), m))
    pit = strip("slot", [raised(list(reversed(hole)), z) for z in (S["floor"], B["deck"])], m["cd"], closed=True)
    parts += [tint(pit, m, "under"), flat(m, raised(hole, S["floor"]), (0, 0, 1), "dark")]
    parts.append(tint(box("connector", -46.0, 46.0, 242.0, 252.0, S["floor"], S["floor"] + 6.0, m["cd"]), m, "gap"))
    z0, z1 = B["crown"]
    y, z = B["low"]
    face = facing(strip("face", [raised(wall, B["deck"]), raised(wall, z0 - 0.6)], m["cd"]), 1, -1)
    crown = [raised(wall, z0 - 0.6), [(a, b + 0.7, z0) for a, b in wall], line(B["back"] - 1.6, 2, z1), line(B["back"] + 0.6, 2, z1 - 0.7), line(y - 0.5, 3, z + 0.6), line(y, 3, z - 0.4), line(y, 3, L.CD["seam"][1])]
    return parts + [tint(face, m), finished(tint(facing(strip("crown", crown, m["cd"]), 2), m), 28.0)]


def box_body(m):
    """The box's sides and its bowed back, printed, sloping in to its foot."""
    parts, xs = [], across()
    half, (low, high) = B["half"], L.CD["seam"]
    (y1, z1), (y2, z2), y3 = B["rear"], B["keel"], B["low"][0]
    line = lambda ends, z: [(x, bow(x, ends, 3), z) for x in xs]  # noqa: E731
    back = facing(strip("rear", [line(y1, z1), line(y3, low)], m["cd"]), 1)
    _, a1, _, b1 = L.REAR_VIEW
    uv = ATLAS.uv("rear", 2 * a1, b1 - L.REAR_VIEW[2])
    paint(back, m["cd"], lambda co: uv(a1 - co.x, b1 - co.z), lambda c, n, kind: True)
    parts.append(back)
    parts.append(tint(facing(strip("joint", [line(y3 - d, z) for d, z in ((0.0, low), (0.7, low), (0.7, high), (0.0, high))], m["cd"]), 1), m, "gap"))
    keel = [(x, y2 + 4.0 * (1 - (x / half) ** 2), z2) for x in xs]
    slant = facing(strip("slant", [keel, line(y1, z1)], m["cd"]), 2, -1)
    label = ATLAS.uv("label", 2 * a1, 1.0)
    paint(slant, m["cd"], lambda co: label(a1 - co.x, (z1 - co.z) / (z1 - z2)), lambda c, n, kind: True)
    parts.append(slant)
    parts.append(tint(facing(strip("keel", [[(x, 236.0, z2) for x in xs], keel], m["cd"]), 2, -1), m, "under"))
    top = [(195.0, high), (y3, high), (y3, B["low"][1]), (B["back"], B["crown"][1]), (B["wall"] + 0.7, B["crown"][0]), (B["wall"], B["deck"]), (B["edge"], B["deck"]), (B["foot"], B["vents"]), (195.0, B["vents"])]
    foot = [(y2, z2), (y1, z1), (y3, low), (190.0, low), (190.0, 49.0), (240.0, 49.0), (240.0, z2)]
    for s in (-1, 1):
        parts.append(flat(m, [(s * half, y, z) for y, z in top], (s, 0, 0)))
        parts.append(flat(m, [(s * half, y, z) for y, z in foot], (s, 0, 0)))
        groove = [[(s * (half - d), y, z) for y in (190.0, y3 - d)] for d, z in ((0.0, low), (0.7, low), (0.7, high), (0.0, high))]
        parts.append(tint(facing(strip("joint", groove, m["cd"]), 0, s), m, "gap"))
    return parts


def build(m):
    """The Jaguar CD's parts that don't move, and its lid, disc and OPEN: {name: (object, place)}."""
    return round_body(m) + box_top(m) + box_body(m), dict(lid=lid(m), disc=disc(m), open=open_button(m))


def bake(body, moving, console, view):
    """The light on its parts and the shade in its hollows; the disc keeps its own colours."""
    parts = []
    for name, (part, where) in moving.items():
        part.location = where
        if name != "disc":
            parts.append(part)
    lit(body + parts, body + console + [moving["lid"][0]], *view, L.CD_SWATCHES, (L.ATLAS, L.ATLAS), reach=20.0, strength=0.66, rays=48, boxes=L.BOXES, lamps=L.LAMPS)
    lit([moving["disc"][0]], [], *view, L.CD_SWATCHES, (L.ATLAS, L.ATLAS), strength=0.0)
