"""The Super A'Can's controller and its cable, for the console theme's Super A'Can model (supracan.py), from supracan_layout.py's measurements.

Its top is one sheet: a deck that rises a little towards the cable, a mound under the glossy plate with the logo, its edges rounded; past the
mound a lower lip runs round to the cable. The D-pad, the four buttons, SELECT and START stand on it; the lavender shoulder buttons are in the
wall, under the wings. Blender's Python.
"""

import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plugs  # noqa: E402
import supracan_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import curve, smoothed  # noqa: E402
from fds_kit import inset  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import distance, inside, lathe, strip  # noqa: E402
from supracan_kit import ATLAS, printed, raised, sheet, tint  # noqa: E402

P = L.PAD
EDGE = L.PAD_OUTLINE
RIM = list(zip(EDGE, EDGE[1:] + EDGE[:1]))
LIP = [*((-x, y) for x, y in L.PAD_LIP), *L.PAD_LIP[-2::-1]]     # from the left wing round to the right one


def seam(d):
    return lambda y: P["seam"][0] + P["seam"][1] * y + d


WALL = ((lambda y: 0.0, 3.0), (lambda y: 0.8, 1.1), (lambda y: 2.2, 0.0), (seam(-0.35), -0.2), (seam(0.35), -0.2))     # the walls' rows: a height, and how far in


def seamed(obj, mat):
    """The walls in the controller's grey, the line where its two halves meet darker."""
    tint(obj, mat, "pad")
    paint(obj, mat, ATLAS.swatch("pad_seam"), lambda c, n, kind: abs(c.z - seam(0.0)(c.y)) < 0.2)
    return obj


def rounding(x, y, lines, r):
    """How far a rounded edge has fallen at a point, from its distance to the edge."""
    d = min(r, distance(lines, x, y))
    return r - math.sqrt(max(0.0, r * r - (r - d) ** 2))


def high(x, y):
    return L.deck(x, y) - rounding(x, y, RIM, P["round"])


def frame():
    """Where the controller lies, in the console's frame."""
    return Matrix.Translation((*L.seen(*L.PAD_AT), 0.0)) @ Matrix.Rotation(math.radians(L.PAD_TURN - L.YAW), 4, "Z")


def body(m):
    """The deck, its walls and the underside."""
    case = m["case"]
    loops = [[*line, line[0]] for line in (inset(EDGE, d) for d in (0.5, 1.5, 3.0, 4.6))]
    plate = L.traced(L.PLATE)
    arcs = [[(x, L.mound_foot(x) + d) for x in range(-36, 37, 4)] for d in (0.0, 1.4, 2.8, 4.2, 5.6, 7.0)]
    top = sheet(EDGE, [], case, high, lines=[*loops, [*plate, plate[0]], *arcs], step=7.0, clear=0.6)
    printed(top, case, "pad")
    top.data.materials.append(m["gloss"])
    for p in top.data.polygons:
        if inside(plate, p.center.x, p.center.y):
            p.material_index = 1
    rows = []
    for z, d in WALL:
        rows.append([(x, y, z(y)) for x, y in inset(EDGE, d)])
    rows.append([(x, y, L.deck(x, y) - P["round"]) for x, y in EDGE])
    walls = seamed(strip("walls", rows, case, closed=True), case)
    return [smoothed(top, 32.0), smoothed(walls, 32.0), underside(inset(EDGE, 3.0), case)]


def underside(edge, mat):
    under = sheet(edge, [], mat, lambda x, y: 0.0)
    under.data.flip_normals()
    return tint(under, mat, "under")


def lip(m):
    """The lower lip between the wings, round to the cable."""
    case, outer = m["case"], LIP
    lines = list(zip(outer, outer[1:]))
    line = [*outer, (30.0, 30.0), (-30.0, 30.0)]
    height = lambda x, y: P["lip"] - 0.12 * (y - 38.0) - rounding(x, y, lines, 4.0)  # noqa: E731
    inner = [[(x * (1 - d / 60.0), y - d) for x, y in outer] for d in (0.5, 1.5, 3.0, 4.2)]
    top = sheet(line[::-1], [], case, height, lines=inner, step=9.0)
    printed(top, case, "pad")
    way = [(x / 60.0, 0.8) for x, _ in outer]
    rows = [[(x - a * d, y - b * d, z(y)) for (x, y), (a, b) in zip(outer, way)] for z, d in WALL]
    rows.append([(x, y, height(x, y)) for x, y in outer])
    wall = strip("lip", rows, case)
    if sum(p.normal.y * p.area for p in wall.data.polygons) < 0:
        wall.data.flip_normals()
    foot = [(x, y) for x, y, _ in rows[0]]
    return [smoothed(top, 32.0), smoothed(seamed(wall, case), 32.0), underside([(30.0, 30.0), *foot[::-1], (-30.0, 30.0)], case)]


def shoulders(m):
    """The two lavender buttons in the wall under the wings."""
    s, out = L.SHOULDER, []
    w, h = s["size"]
    for side in (-1, 1):
        a = math.radians(s["facing"] if side > 0 else 180.0 - s["facing"])
        way, along = Vector((math.cos(a), math.sin(a), 0.0)), Vector((-math.sin(a), math.cos(a), 0.0))
        at = Vector((side * s["at"][0], s["at"][1], s["z"]))
        rings = [[at + along * u + Vector((0, 0, v)) + way * d for u, v in rounded(0.0, 0.0, w - 2 * i, h - 2 * i, h / 2 - i - 0.01, 5)]
                 for d, i in ((-2.0, 0.0), (s["out"] - 0.6, 0.0), (s["out"] - 0.15, 0.25), (s["out"], 0.9))]
        out.append(smoothed(tint(solid("shoulder", rings, m["case"]), m["case"], "lavender"), 40.0))
    return out


def dpad(m):
    """The D-pad: the disc under it and the cross, an arrow pressed into each arm, a dimple in the middle."""
    case, arm, half = m["case"], L.DPAD["arm"], L.DPAD["half"]
    disc = lathe("disc", [(L.DPAD["disc"], -2.0), (L.DPAD["disc"], 0.7), (L.DPAD["disc"] - 0.6, 1.2), (0.0, 1.4)], case, 28)
    cross = [(half, -arm), (half, -half), (arm, -half), (arm, half), (half, half), (half, arm), (-half, arm), (-half, half), (-arm, half), (-arm, -half), (-half, -half), (-half, -arm)]
    rise = lambda x, y: 2.9 + 0.5 * (max(abs(x), abs(y)) / arm) ** 2 - 0.8 * max(0.0, 1 - (x * x + y * y) / 9.0)  # noqa: E731
    middle = [(3.0 * math.cos(math.pi * k / 7), 3.0 * math.sin(math.pi * k / 7)) for k in range(15)]
    top = raised(cross, -2.0, rise, 0.7, case, lines=[middle], step=4.0)
    arrows = []
    for k in range(4):
        turn = Matrix.Rotation(math.pi / 2 * k, 3, "Z")
        tip = [turn @ Vector(q) for q in ((8.0 + 2.1, 0.0, 0.0), (8.0 - 0.9, 2.1, 0.0), (8.0 - 0.9, -2.1, 0.0))]
        arrows.append(([(q.x, q.y, rise(q.x, q.y) + 0.06) for q in tip], (0, 0, 1)))
    whole = [tint(part, case, "lavender") for part in (disc, *top)]
    dark = tint(quads("arrows", arrows, case), case, "lavender_dark")
    return smoothed(join([*whole, dark], "dpad"), 40.0)


def key(m, name):
    r, h = L.KEY["r"], L.KEY["high"]
    part = lathe(name, [(r, -2.0), (r, h - 1.1), (r - 0.35, h - 0.4), (r - 1.2, h), (r * 0.5, h - 0.12), (0.0, h - 0.2)], m["case"], 28)
    return smoothed(tint(part, m["case"], dict(y="red", x="green", b="yellow", a="blue")[name]), 40.0)


def pill(m):
    w, d = L.PILLS["size"]
    h = L.PILLS["high"]
    rings = [[(x, y, z) for x, y in rounded(0.0, 0.0, w - 2 * i, d - 2 * i, d / 2 - i - 0.01, 5)] for z, i in ((-1.5, 0.0), (h - 0.5, 0.0), (h - 0.1, 0.25), (h, 0.8))]
    return smoothed(tint(solid("pill", rings, m["case"]), m["case"], "rubber"), 40.0)


def controller(m):
    """The controller where it lies: what stays still, and {name: (part, place)} of what moves."""
    still = body(m) + lip(m) + shoulders(m)
    select = pill(m)
    x, y = L.PILLS["select"]
    select.data.transform(Matrix.Translation((x, y, L.deck(x, y))))
    still.append(select)
    at = frame()
    for part in still:
        part.data.transform(at)
    moving = {"start": (pill(m), L.PILLS["start"]), "dpad": (dpad(m), L.DPAD["at"]), **{"pad_" + name: (key(m, name), L.KEYS[name]) for name in L.KEYS}}
    placed = {}
    for name, (part, (x, y)) in moving.items():
        part.data.transform(at.to_3x3().to_4x4())
        placed[name] = (part, at @ Vector((x, y, L.deck(x, y))))
    return still, placed


def cord(m):
    """The cable, from its relief in the lip to the plug in port 1."""
    case, at = m["case"], frame()
    plain = lambda tone: lambda o: tint(o, case, tone)  # noqa: E731
    relief, end = plugs.ribbed("relief", -2.0, [(3.0, 4.2), (1.0, 4.2), (1.0, 3.5), (1.6, 4.0), (1.0, 4.0), (1.0, 3.2), (1.6, 3.7), (1.0, 3.7), (1.0, 2.9), (1.6, 3.4), (1.0, 3.4),
                                                (1.0, 2.7), (1.6, 3.1), (1.0, 3.1), (1.0, 2.4), (2.0, 2.8), (0.0, 2.2)], None)
    way = (at.to_3x3() @ Vector((0.0, 1.0, -0.12))).normalized()
    foot, pad_end, pad_way = plugs.place([(plain("cord"), relief)], end, case, at @ Vector((0.0, L.PAD_LIP[-1][1], 11.0)), way)
    sections = [(0.0, plugs.rect(18.2, 10.4, 1.6)), (4.0, plugs.rect(18.2, 10.4, 1.6)), (4.6, plugs.rect(20.4, 12.0, 2.2)), (18.0, plugs.rect(20.4, 12.0, 2.2)),
                (25.0, plugs.rect(13.0, 10.4, 2.6)), (27.5, plugs.rect(10.0, 9.4, 2.6))]
    shell = plugs.along("plug", sections, None)
    neck, length = plugs.ribbed("neck", 27.0, [(1.6, 4.4), (0.8, 4.4), (0.8, 3.4), (1.6, 4.2), (0.8, 4.2), (0.8, 3.2), (1.6, 3.9), (0.8, 3.9), (0.8, 3.0), (2.0, 3.4), (0.0, 2.3)], None)
    port = Vector((-L.PORTS["x"], L.HOLLOW["back"] - 1.0, L.PORTS["z"]))
    plug, plug_end, plug_way = plugs.place([(plain("plug"), shell), (plain("plug"), neck)], length, case, port, (0.0, -1.0, -0.06))
    middle = [Vector((*L.seen(x, y), z)) for x, y, z in L.CORD]
    path = curve([plug_end - plug_way * 1.0, plug_end + plug_way * 3.0, *middle, pad_end + pad_way * 4.0, pad_end - pad_way * 1.0], 5)
    rings = []
    for k, p in enumerate(path):                            # its section turned about the vertical, which the cable never follows
        along = (Vector(path[min(k + 1, len(path) - 1)]) - Vector(path[max(k - 1, 0)])).normalized()
        across = along.cross(Vector((0.0, 0.0, 1.0))).normalized()
        up = across.cross(along)
        rings.append([Vector(p) + (across * math.cos(math.pi * j / 4) + up * math.sin(math.pi * j / 4)) * L.CORD_R for j in range(8)])
    wire = solid("cord", rings, case)
    return [smoothed(part, 50.0) for part in (*foot, *plug, tint(wire, case, "cord"))]
