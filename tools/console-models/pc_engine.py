"""The console theme's PC Engine system model (godot/themes/console/models/systems/pcengine.glb): the white PC Engine of
1987, a HuCard and its pad, plugged in in front of it.

Built in Blender from the real one's measurements (pc_engine_layout.py: six photographs solved together). What faces up is two
curved sheets (relief.Sheet, nes_kit.CutSheet): the ledge, the deck and the hump that swells out of it, the grilles cut through
its edges; and the channel's floor with the scoop in it. The halves' walls go round it, leaning, with the gap between them; the
front is flat, its top edge the deck's own outline, rounded over (front()). POWER's recess and the expansion port are cut in; the
sockets at the sides lie on the walls. The pad is pc_engine_pad.py's, its cable run to a round plug in the front's socket.

White plastic burns out under the launcher's lights, so it is a light grey, shaded by the way it faces (pc_engine_layout.plastic)
and by its hollows (relief.shade), baked into its vertex colours. It has no light of any kind: the real one has none.

A node tree (card.finish()): the root holding the set; the set holding the HuCard (home in the slot, shrunk to nothing), POWER, the
lock's tab, and the pad's D-pad, II, I and RUN.

The `focused` clip (8 s, looping) plays a game: the HuCard slides along the channel into the slot; POWER slides on, its tab coming
out of the channel's wall over the card, which locks it in, as on the real one; RUN is pressed; the D-pad rocks and II and I are
pressed in bursts; then POWER slides off, the tab draws back, and the HuCard comes out and goes.

Two materials (case, parts) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/pc_engine_print.py artifacts/pcengine
    blender -b --factory-startup --python tools/console-models/pc_engine.py -- artifacts/pcengine godot/themes/console/models/systems/pcengine.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_engine_layout as L  # noqa: E402
import pc_engine_pad as pad  # noqa: E402
import pc_engine_pad_layout as P  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, rounded  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import soft, wall  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.62, parts=0.55)
ATLASES = dict(case=Atlas(L.ATLAS, L.REGIONS, L.SWATCHES), parts=Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES))
WHITE = {"case", "under", "shell", "hem", "slot"}       # the tones light and shade are baked into in full
ON = 0.05                                               # how far what lies on a face stands out of it


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLASES[mat.name], tone)


def from_above(obj, mat):
    """Maps what faces up onto the console's print from above."""
    x0, x1, y0, y1 = L.TOP_VIEW
    uv = ATLASES["case"].uv("top", x1 - x0, y1 - y0)
    paint(obj, mat, lambda co: uv(min(x1, max(x0, co.x)) - x0, y1 - min(y1, max(y0, co.y))), lambda c, n, name: True)
    return obj


# ---- The case ----------------------------------------------------------------------------------------------------------------

def ledge_line():
    z, side, back = L.WALL[-1]
    return L.plan(side, L.front_y(z) + L.ROUND, back)


def deck_line(d, steps=5):
    """A line round the deck, d in from its foot, open at the front."""
    r = max(1.5, L.FOOT["r"] - d)
    x, y = L.FOOT["x"] - d, L.FOOT["back"] - d
    right = [(x, y0) for y0 in (-1.0, 45.0, 85.0)] + [(x - r + r * math.cos(math.radians(90 * k / steps)), y - r + r * math.sin(math.radians(90 * k / steps)))
                                                     for k in range(steps + 1)]
    return right + [(-a, b) for a, b in reversed(right)]


def section():
    """The front's top edge, from its left end to the channel: (x, z)."""
    xs = [-L.FOOT["x"] + d for d, _ in L.SIDE] + [-50.0, -42.0, -L.HUMP["r"], -36.0, -33.5, -31.0, -L.CHANNEL["half"] - 0.9]
    return [(x, L.top_z(x, 10.0)) for x in xs]


def edge_y(z):
    return round(L.front_y(z) + L.ROUND, 3)                 # as CutSheet rounds its lines, so what meets there meets exactly


def rounding(points):
    """The front's edge rounded over, a row at a time: from the face, up points (x, z), to where the top starts. Its ends are the
    ledge's corners, where the walls' own rows are."""
    rows = []
    for (z_end, side, _), back, out in zip(L.WALL[-3:], (0.0, 0.32 * L.ROUND, L.ROUND), (L.ROUND, 0.32 * L.ROUND, 0.0)):
        end, row = L.HALF - side - L.CORNERS[0], []
        for k, (x, z) in enumerate(points[1:-1], 1):
            p, a, b = Vector((x, z)), Vector(points[k - 1]), Vector(points[k + 1])
            u, v = (p - a).normalized(), (b - p).normalized()
            n, m = Vector((u.y, -u.x)), Vector((v.y, -v.x))    # down into the case, for a line running to the right
            q = p + (n + m) * (out / max(0.35, 1 + n.dot(m)))
            row.append((q.x, L.front_y(q.y) + back, q.y))
        row = [(-end, L.front_y(z_end) + back, z_end)] + row + [(end, L.front_y(z_end) + back, z_end)]
        rows.append([(round(x, 3), round(y, 3), z) for x, y, z in row])
    return rows


def profile():
    """The front's whole top edge: the left deck, down the channel's wall, its floor, the scoop, and up again."""
    left, (c, s) = section(), (L.CHANNEL, L.SCOOP)
    lip = left[-1][1]
    half = left + [(-c["half"] - 0.28, lip - 0.28), (-c["half"], lip - 0.9), (-c["half"], c["floor"]), (-s["r"] - 0.3, c["floor"])]
    half += [(-s["r"] + s["side"] * (1 - math.cos(math.radians(a))), c["floor"] - s["deep"] * math.sin(math.radians(a))) for a in (25, 45, 62, 76, 90)]
    return half + [(-x, z) for x, z in reversed(half)]


def front(m):
    """The front over the seam: flat, leaning back, its top edge rounded over; POWER's recess through it and the lower half's."""
    line = profile()
    edge = L.HALF - L.WALL[-1][1] - L.CORNERS[0]                 # where the ledge's round corner starts
    line = [(-edge, L.LEDGE)] + line + [(edge, L.LEDGE)]
    rows = rounding(line)
    lip = strip("front_edge", rows, m["case"])
    face = [(x, z) for x, _, z in rows[0]]
    foot = L.HALF - L.CORNERS[0]
    z_mid, side = L.WALL[1][:2]
    outline = [(-foot, L.SEAM[1]), (foot, L.SEAM[1]), (foot - side, z_mid)] + face[::-1] + [(side - foot, z_mid)]
    x0, x1, z0, z1 = L.POWER["window"]
    hole, r = bent(soft(x0, x1, z0, z1, 1.3)), L.PORT["r"][1] - 0.1
    ring = [(L.PORT["x"] + r * math.cos(math.radians(a)), L.PORT["z"] + r * math.sin(math.radians(a))) for a in range(0, 360, 15)]
    upper = plate("front", outline, [hole, ring], m["case"], lambda x, z: (x, L.front_y(z), z), 5.0)
    v = L.FRONT_VIEW
    uv = ATLASES["case"].uv("front", v[1] - v[0], v[3] - v[2])
    paint(upper, m["case"], lambda co: uv(co.x - v[0], v[3] - co.z), lambda c, n, name: True)
    low = plate("front_low", [(-foot, L.UNDER[-2][0]), (foot, L.UNDER[-2][0]), (foot, L.SEAM[0]), (-foot, L.SEAM[0])], [hole, ring], m["case"],
                lambda x, z: (x, L.front_y(z), z), 7.0)
    under = strip("front_foot", [[(x * (L.HALF - d - L.CORNERS[0]), d, z) for x in (-1.0, -0.6, -0.2, 0.2, 0.6, 1.0)] for z, d in L.UNDER[:-1]], m["case"])
    deep = L.POWER["deep"]
    recess = well(hole, lambda u, w, h: (u, L.front_y(w) if h == 0.0 else deep, w), deep, m["case"], "slot", "green_deep", tint=tint)
    parts = [from_above(smoothed(lip, 60.0), m["case"]), upper, tint(low, m["case"], "case"),
             tint(smoothed(under, 60.0), m["case"], "case")] + recess
    for a, b in ((-foot, x0), (x1, L.PORT["x"] - r + 0.2), (L.PORT["x"] + r - 0.2, foot)):
        parts += gap([(a, 0.0), ((a + b) / 2, 0.0), (b, 0.0)], m)
    return parts


def plate(name, outline, holes, mat, place, step):
    """A flat face, holes cut through it, with corners enough inside for its shade."""
    sheet = CutSheet()
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    sheet.cut([(line, True) for line in [outline] + holes], lambda u, v: 0.0)
    sheet.fill(keep, lambda u, v: 0.0, step, clear=0.4)
    return sheet.build(name, keep, mat, lambda u, v, h: place(u, v))


def bent(outline, heights=L.SEAM):
    """An outline (across, z) with corners where its upright sides cross the seam, where the face behind it bends."""
    out = []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        out.append(a)
        if abs(a[0] - b[0]) < 1e-6:
            out += [(a[0], z) for z in (heights if b[1] > a[1] else heights[::-1]) if min(a[1], b[1]) < z < max(a[1], b[1])]
    return out


def gap(line, m):
    """The gap between the halves, along a line of their edge, seen from the right of the way it runs."""
    z0, z1 = L.SEAM
    normal = []
    for k, p in enumerate(line):
        a, b = Vector(line[max(0, k - 1)]), Vector(line[min(len(line) - 1, k + 1)])
        d = (b - a).normalized()
        normal.append(Vector(p) + Vector((-d.y, d.x)) * 0.8)
    rows = [[(*p, z0) for p in line], [(*p, z0) for p in normal], [(*p, z1) for p in normal], [(*p, z1) for p in line]]
    return [tint(strip("gap", rows, m["case"]), m["case"], "groove")]


def walls(m):
    """The halves' sides and back, round from the front's right end to its left; the back's middle cut for the expansion port."""
    parts = []
    for name, rows in (("under", [(z, d, L.front_y(z), d) for z, d in L.UNDER]), ("wall", [(z, a, L.front_y(z) + L.rolled(z), b) for z, a, b in L.WALL])):
        lines = [[(x, y, z) for x, y in L.plan(a, f, b)] for z, a, f, b in rows]
        middle = [k for k, p in enumerate(lines[0]) if abs(p[0]) <= 42.01 and p[1] > 60.0]
        lo, hi = middle[0], middle[-1]
        skip = 4 if name == "under" else 0                 # the row of each half that the port is cut through
        obj = strip(name, lines, m["case"], keep=lambda r, k, s=skip, a=lo, b=hi: not (r == s and a <= k < b))
        obj = tint(smoothed(obj, 60.0), m["case"], "case")
        if name == "wall":                                 # the ledge's edge takes the print from above
            top_only(obj, m["case"])
        parts.append(obj)
    base = quads("base", [([(x, y, 0.0) for x, y in L.plan(L.UNDER[0][1], L.UNDER[0][1], L.UNDER[0][1])], (0, 0, -1))], m["case"])
    line = L.plan(0.0, 0.0, 0.0)
    middle = [k for k, p in enumerate(line) if abs(p[0]) <= 42.01 and p[1] > 60.0]
    e = L.EXPANSION["x"]
    parts += [tint(base, m["case"], "under")] + gap(line[:middle[0] + 1] + [(e, L.DEPTH)], m) + gap([(-e, L.DEPTH)] + line[middle[-1]:], m)
    return parts


def top_only(obj, mat):
    """Gives a wall's top, where it turns over onto the ledge, the print from above."""
    x0, x1, y0, y1 = L.TOP_VIEW
    uv = ATLASES["case"].uv("top", x1 - x0, y1 - y0)
    layer = obj.data.uv_layers.active.data
    for p in obj.data.polygons:
        if p.center.z > 30.0:
            for i in p.loop_indices:
                co = obj.data.vertices[obj.data.loops[i].vertex_index].co
                layer[i].uv = uv(co.x - x0, y1 - co.y)


def deck(m):
    """The ledge, the deck and its hump, the grilles cut through it, open at the channel."""
    line, c = profile(), L.CHANNEL
    w = c["half"] + 0.9
    left = [(x, edge_y(z)) for x, z in line if x <= -w + 1e-6]
    back, r = c["top"] + 0.9, 2.4
    corner = [(w - r + r * math.cos(math.radians(a)), back - r + r * math.sin(math.radians(a))) for a in (0, 30, 60, 90)]
    right = [(w, y) for y in (20.0, 38.0)] + corner + [(12.0, back)]
    mouth = right + [(0.0, back)] + [(-x, y) for x, y in reversed(right)]    # from the front on its right round to its left
    outer = ledge_line() + left + [(x, y) for x, y in reversed(mouth)] + [(-x, y) for x, y in reversed(left)]
    g = L.GRILLES
    holes = [soft(*sorted((s * g["x"][0], s * g["x"][1])), y, y + g["width"], 0.35, 1) for s in (-1, 1) for y in g["y"]]
    sheet = CutSheet()
    keep = lambda x, y: inside(outer, x, y) and not any(inside(h, x, y) for h in holes)  # noqa: E731
    sheet.cut([(outer, True)] + [(h, True) for h in holes] + [(deck_line(d), False) for d, _ in L.SIDE], L.top_z)
    sheet.fill(keep, L.top_z, 5.2, clear=0.5)
    top = from_above(smoothed(sheet.build("deck", keep, m["case"]), 40.0), m["case"])
    parts = [top]
    for h in holes:
        parts += grille(h, m)
    lines = []
    for inner, down in ((0.0, 0.0), (0.62, 0.28), (0.9, 0.9)):                        # the channel's lip, rounded over
        row = [(x * (w - inner) / w, y - (inner if y > 50.0 else 0.0), L.top_z(x, y) - down) for x, y in mouth]
        first = L.top_z(w, 10.0) - down
        lines.append([(w - inner, edge_y(first), first)] + [(round(x, 3), round(y, 3), z) for x, y, z in row] + [(inner - w, edge_y(first), first)])
    lip = strip("lip", [list(reversed(row)) for row in reversed(lines)], m["case"])
    parts.append(from_above(smoothed(lip, 60.0), m["case"]))
    parts += channel(lines[-1], m)
    return parts


def grille(outline, m):
    """A grille's slot: its sides, and its floor following the deck."""
    deep, line = L.GRILLES["deep"], []
    for a, b in zip(outline, outline[1:] + outline[:1]):   # corners where the deck's edge bends, so that the slot follows it
        line.append(a)
        if abs(b[0] - a[0]) > 1.0:
            bends = [side * (L.FOOT["x"] - d) for d, _ in L.SIDE for side in (-1, 1)]
            line += [(x, a[1]) for x in sorted(bends, reverse=b[0] < a[0]) if min(a[0], b[0]) + 0.05 < x < max(a[0], b[0]) - 0.05]
    ring = list(reversed(line))
    floor = lambda x, y: L.top_z(x, y) - deep if abs(x) < 59.0 else max(L.LEDGE - 0.4, L.top_z(x, y) - deep)  # noqa: E731
    sides = strip("slot", [[(x, y, floor(x, y)) for x, y in ring], [(x, y, L.top_z(x, y)) for x, y in ring]], m["case"], closed=True)
    sheet = CutSheet()
    sheet.cut([(line, True)], floor)
    bed = sheet.build("bed", lambda x, y: inside(line, x, y), m["case"])
    return [tint(sides, m["case"], "slot"), tint(bed, m["case"], "slot")]


def channel(top, m):
    """The channel under its rounded lip: its sides, the hump's lip leaning in to the slot, the floor and its scoop, the slot's
    inside, and the lock's way across the floor and up the left wall."""
    c, s = L.CHANNEL, L.SCOOP
    half, floor = c["half"], c["floor"]

    turned = [k for k, (x, y, _) in enumerate(top) if y > 50.0]                        # the lip's round corners and its back
    sides = []
    for sign, run in ((1, top[:turned[0] + 1]), (-1, top[turned[-1]:][::-1])):
        rows = [[(sign * half, edge_y(z) if k == 0 else min(y, c["back"]), z) for z in (floor, c["lip"])] for k, (_, y, _) in enumerate(run)]
        sides.append(wall("side", [[r[0] for r in rows], [r[1] for r in rows], run], m["case"], (-sign, 0, 0)))
    crest = [top[k] for k in turned]
    low = [(x * half / abs(crest[0][0]) if abs(x) < half - 1.5 else math.copysign(half, x), c["back"], c["lip"]) for x, _, _ in crest]
    middle = [tuple((Vector(p) + Vector(q)) / 2) for p, q in zip(low, crest)]
    bridge = smoothed(wall("bridge", [low, middle, crest], m["case"], (0, -1, 0)), 60.0)
    parts = [tint(o, m["case"], "case") for o in sides + [bridge]]

    ends = [(x, edge_y(z)) for x, z in profile() if abs(x) <= half and z <= floor + 0.01]
    outline = ends + [(half, 30.0), (half, c["back"]), (0.0, c["back"]), (-half, c["back"]), (-half, 30.0)]
    sheet = CutSheet()
    keep = lambda x, y: inside(outline, x, y)  # noqa: E731
    turn = [(-math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 181, 12)]
    bowl = lambda r: [(-r, 3.0), (-r, 9.0)] + [(r * a, s["y"] + r * b) for a, b in turn] + [(r, 9.0), (r, 3.0)]  # noqa: E731
    sheet.cut([(outline, True)] + [(bowl(r), False) for r in (s["r"], s["r"] - 0.8, s["r"] - 2.2, s["r"] - 4.4)], L.floor_z)
    sheet.fill(keep, L.floor_z, 3.4, clear=0.5)
    parts.append(from_above(smoothed(sheet.build("floor", keep, m["case"]), 50.0), m["case"]))

    y0, y1, x = c["back"], c["back"] + 31.6, half
    z0, z1 = floor, c["lip"]
    inner = quads("slot", [([(-x, y0, z0), (x, y0, z0), (x, y1, z0), (-x, y1, z0)], (0, 0, 1)), ([(-x, y1, z0), (x, y1, z0), (x, y1, z1), (-x, y1, z1)], (0, -1, 0)),
                           ([(-x, y0, z0), (-x, y1, z0), (-x, y1, z1), (-x, y0, z1)], (1, 0, 0)), ([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], (-1, 0, 0)),
                           ([(-x, y0, z1), (x, y0, z1), (x, y1, z1), (-x, y1, z1)], (0, 0, -1))], m["case"])
    (a, b), k = L.LOCK["y"], L.LOCK
    way = quads("lock_way", [([(-half + 0.1, a, floor + ON), (k["x"], a, floor + ON), (k["x"], b, floor + ON), (-half + 0.1, b, floor + ON)], (0, 0, 1)),
                             ([(-half + ON, a, floor), (-half + ON, b, floor), (-half + ON, b, k["top"]), (-half + ON, a, k["top"])], (1, 0, 0))], m["case"])
    return parts + [tint(inner, m["case"], "inside"), tint(way, m["case"], "dark")]


def back(m):
    """The back's middle: the expansion port through both halves, its rim, and the ribs over it."""
    e, (s0, s1) = L.EXPANSION, L.SEAM
    x, (z0, z1), y = e["x"], e["z"], L.DEPTH
    at = lambda u, z: (-u, y - {True: 1.4 * (z - s1) / 16.2, False: 0.55 * (s0 - z) / 6.4}[z > s0], z)  # noqa: E731
    hole = bent(soft(-x, x, z0, z1, 1.2))
    parts = [tint(plate("back", [(-42.0, a), (42.0, a), (42.0, b), (-42.0, b)], [hole], m["case"], at, 14.0), m["case"], "case")
             for a, b in ((L.UNDER[-2][0], s0), (s1, L.WALL[1][0]))]
    bed = lambda u, w: (-u, y - e["deep"], w)  # noqa: E731
    parts += well(hole, lambda u, w, h: at(u, w), e["deep"], m["case"], "dark", None, bed=bed, tint=tint)
    floor = quads("port", [([(-x, y - e["deep"], z0), (x, y - e["deep"], z0), (x, y - e["deep"], z1), (-x, y - e["deep"], z1)], (0, 1, 0))], m["case"])
    uv = ATLASES["case"].uv("back", 2 * x, z1 - z0)
    paint(floor, m["case"], lambda co: uv(x - co.x, z1 - co.z), lambda c, n, name: True)
    out = lambda u, w, h: tuple(Vector(at(u, w)) + Vector((0.0, h, 0.0)))  # noqa: E731
    lines = [soft(-x - d, x + d, z0 - d, z1 + d, 1.2 + d) for d in (1.5, 1.0, 0.4, 0.0)]
    rim = strip("rim", [[out(u, w, h) for u, w in reversed(line)] for line, h in reversed(list(zip(lines, (0.0, 0.7, 0.7, 0.0))))], m["case"], closed=True)
    parts += [floor, tint(smoothed(rim, 50.0), m["case"], "case")]
    r, h = L.RIBS, L.RIBS["out"]
    path = [(L.FOOT["back"] + 0.2, L.LEDGE, 0.0, h), (y - 2.6, L.LEDGE, 0.0, h), (y - 1.8, 30.6, 0.45, 0.45), (y - 1.4, 29.8, h, 0.0), (y - 0.7, z1 + 1.3, h, 0.0)]
    for k in range(r["count"]):
        a = r["pitch"] * (k - (r["count"] - 1) / 2)
        w = r["width"] / 2
        rows = [[(a + dx, yy + (by if up else 0.0), z + (bz if up else 0.0)) for yy, z, by, bz in path] for dx, up in ((-w, 0), (-w * 0.6, 1), (w * 0.6, 1), (w, 0))]
        parts.append(tint(smoothed(wall("rib", rows, m["case"], (0.0, 0.6, 0.8)), 50.0), m["case"], "case"))
    return parts


def sockets(m):
    """What is in the sides and the front: the mains socket, the aerial's with its switch, and the pad's ring."""
    lean = lambda z: 1.5 * max(0.0, z - L.SEAM[1]) / 16.2 if z > L.SEAM[1] else 0.55 * (L.SEAM[0] - min(z, L.SEAM[0])) / 6.4  # noqa: E731
    (y0, y1), (z0, z1) = L.JACK["y"], L.JACK["z"]
    x = -L.HALF - 0.12
    face = [(x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)]
    jack = quads("jack", [(face, (-1, 0, 0)), ([(x, y1, z1), (x, y0, z1), (x + 1.6, y0, z1), (x + 1.6, y1, z1)], (0, 0, 1)),
                          ([(x, y1, z0), (x, y0, z0), (x + 1.6, y0, z0), (x + 1.6, y1, z0)], (0, 0, -1)),
                          ([(x, y0, z0), (x, y0, z1), (x + 1.6, y0, z1), (x + 1.6, y0, z0)], (0, -1, 0)),
                          ([(x, y1, z0), (x, y1, z1), (x + 1.6, y1, z1), (x + 1.6, y1, z0)], (0, 1, 0))], m["case"])
    tint(jack, m["case"], "dark")
    uv = ATLASES["case"].uv("jack", y1 - y0, z1 - z0)
    paint(jack, m["case"], lambda co: uv(y1 - co.y, z1 - co.z), lambda c, n, name: n.x < -0.9)
    parts = [jack]

    ry, rz, r = L.RF["y"], L.RF["z"], L.RF["r"][1]
    a, b = L.RF["switch"][:2]
    uv = ATLASES["case"].uv("rf", 32.0, 25.6)
    lay = lambda y, z: (L.HALF - lean(z) + ON, y, z)  # noqa: E731
    circle = [(ry + r * math.cos(2 * math.pi * k / 24), rz + r * math.sin(2 * math.pi * k / 24)) for k in range(24)]
    patches = [plate("aerial", circle, [], m["case"], lay, 20.0), plate("switch", [(a, 13.9), (b, 13.9), (b, 20.6), (a, 20.6)], [], m["case"], lay, 20.0)]
    for patch in patches:
        paint(patch, m["case"], lambda co: uv(co.y - 70.0, 29.6 - co.z), lambda c_, n, name: True)
    pin = lathe("pin", [(L.RF["pin"], -2.0), (L.RF["pin"], 1.1), (L.RF["pin"] - 0.8, 1.3), (L.RF["pin"] - 1.0, 0.4), (0.0, 0.4)], m["case"], 18)
    pin.data.transform(Matrix.Translation((L.HALF, ry, rz)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    tint(pin, m["case"], "metal")
    paint(pin, m["case"], ATLASES["case"].swatch("pin"), lambda c_, n, name: math.hypot(c_.y - ry, c_.z - rz) < 2.6)
    parts += patches + [smoothed(pin, 40.0)]

    q, z = L.PORT["r"], L.PORT["z"]
    ring = lathe("ring", [(q[1] + 0.2, -1.2), (q[1], 0.55), (q[1] - 0.5, 0.95), (q[0] + 0.45, 0.95), (q[0], 0.55), (q[0], 0.12), (0.0, 0.12)], m["case"], 32)
    ring.data.transform(Matrix.Translation((L.PORT["x"], L.front_y(z), z)) @ Matrix.Rotation(math.radians(90 - math.degrees(math.atan(L.LEAN)) * 0.5), 4, "X"))
    tint(ring, m["case"], "case")
    paint(ring, m["case"], ATLASES["case"].swatch("inside"), lambda c_, n, name: math.hypot(c_.x - L.PORT["x"], c_.z - z) < q[0] - 0.2)
    return parts + [smoothed(ring, 50.0)]


# ---- What moves ----------------------------------------------------------------------------------------------------------------

def power(m):
    """POWER's slider, at OFF: a block, the rib a finger pushes out of it. Its origin is in the recess behind it."""
    x0, x1, z0, z1 = L.POWER["block"]
    a, b, c, d = L.POWER["rib"]
    out, far = L.POWER["out"]
    middle = Vector(((x0 + x1) / 2, L.POWER["deep"], (z0 + z1) / 2))
    parts = [box("power", x0, x1, L.front_y(z0) - out, L.POWER["deep"] + 0.4, z0, z1, m["case"]), box("rib", a, b, -far, 1.0, c, d, m["case"])]
    for part, r in zip(parts, (1.1, 0.9)):
        bevel(part, r, segments=2, angle=40)
        part.data.transform(Matrix.Translation(-middle))
    return tint(smoothed(join(parts, "power"), 50.0), m["case"], "green"), middle


def tab(m):
    """The lock's tab, drawn back into the channel's wall."""
    (a, b), half, floor = L.LOCK["y"], L.CHANNEL["half"], L.CHANNEL["floor"]
    z0, z1 = floor + L.CARD["thickness"] + 0.6, L.LOCK["top"] - 0.4
    middle = Vector((-half - 4.0, (a + b) / 2, (z0 + z1) / 2))
    part = box("tab", -5.4, 4.3, -(b - a) / 2 + 0.3, (b - a) / 2 - 0.3, -(z1 - z0) / 2, (z1 - z0) / 2, m["case"])
    return tint(part, m["case"], "green"), middle


def hucard(mat, atlas, tone="card"):
    """The HuCard, its middle at its origin, lying flat, its contacts' end towards +y (into the slot), its face up."""
    (w, length), t = L.CARD["size"], L.CARD["thickness"]
    ring = rounded(0.0, 0.0, w, length, 2.0, 3)
    rows = [(-t / 2, 0.25), (-t / 2 + 0.25, 0.0), (t / 2 - 0.25, 0.0), (t / 2, 0.25)]
    lines = [[(x * (1 - 2 * d / w), y * (1 - 2 * d / length), z) for x, y in ring] for z, d in rows]
    edge = strip("hucard", lines, mat, closed=True)
    coloured(edge, mat, atlas, tone)
    faces = quads("faces", [(lines[-1], (0, 0, 1)), (lines[0], (0, 0, -1))], mat)
    coloured(faces, mat, atlas, tone)
    uv = atlas.uv("card", w, length)
    paint(faces, mat, lambda co: uv(co.x + w / 2, length / 2 - co.y), lambda c, n, name: n.z > 0.9)
    return join([edge, faces], "hucard")


def controller(m):
    """The pad where it lies, its cable and its plug: what stands still, and what moves with where it goes."""
    frame, mat = pad.stand(L.PAD_AT, L.PAD_TURN), m["parts"]
    x0, x1, y0, y1 = P.VIEW
    still = pad.shell(mat, ATLASES["parts"].uv("pad", x1 - x0, y1 - y0), tint)
    for part in still:
        part.data.transform(frame)
    turn = frame.to_3x3().to_4x4()
    moving = {}
    for name, (part, at) in pad.parts(mat, tint, join).items():
        part.data.transform(turn)
        moving[name] = (part, frame @ at)
    way = (0.0, -math.cos(math.atan(L.LEAN) * 0.5), 0.0)
    port = Vector((L.PORT["x"], L.front_y(L.PORT["z"]) + 0.2, L.PORT["z"]))
    plug, end, out = plugs.place(*plugs.din(lambda o: tint(o, mat, "plug"), lambda o: tint(o, mat, "plug"), r=5.6), mat, port, way)
    path = [*L.CABLE, end + out * 5.0 + Vector((0.0, 0.0, -0.6)), end]
    return still + [smoothed(part, 40.0) for part in plug] + [pad.cable(frame, path, mat, tint)], moving


# ---- The light in it -----------------------------------------------------------------------------------------------------------

def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    atlas = ATLASES[mesh.materials[polygon.material_index].name]
    x, y = uv[0] * atlas.size, (1 - uv[1]) * atlas.size
    return next((name for name, at in atlas.swatches.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (pc_engine_layout.plastic) over its shade: all of it into the white plastic, less into the
    dark parts, which show little of it."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            full = tone is None or tone in WHITE
            for i in p.loop_indices:
                v = L.plastic(normals[i])
                v = layer.data[i].color[0] * (v if full else 0.55 + 0.45 * v)
                layer.data[i].color = (v, v, v, 1.0)


# ---- The focused clip ----------------------------------------------------------------------------------------------------------

OUT = 92.0           # how far in front of its seat the card waits: wholly out of the channel
PRESSES = dict(run=(54,), ii=(80, 86, 92, 122, 152), i=(102, 108, 114, 136, 142, 160))
ROCKS = [(66, 76, 0.0, 6.0), (98, 110, 0.0, -6.0), (128, 138, 6.0, 0.0), (152, 162, 0.0, 6.0)]


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def card_at(f):
    if f < 6 or f >= 214:                                   # in its seat, so the card's fit doesn't count where it waits
        return Pose(scale=HIDDEN)
    if f < 16:
        return Pose(y=-OUT, z=10.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 14)))
    if f < 22:
        return Pose(y=-OUT, z=10.0 * (1 - smooth(phase(f, 16, 22))))
    if f < 186:
        return Pose(y=-OUT * (1 - smooth(phase(f, 22, 38))))
    if f < 202:
        return Pose(y=-OUT * smooth(phase(f, 186, 202)))
    return Pose(y=-OUT, z=16.0 * ease_out(phase(f, 202, 209)), scale=max(HIDDEN, 1 - ease_in(phase(f, 206, 214))))


def timeline(f):
    on = smooth(phase(f, 42, 48)) * (1 - smooth(phase(f, 174, 180)))
    poses = {"hucard": card_at(f), "power": Pose(x=L.POWER["travel"] * on), "tab": Pose(x=L.POWER["travel"] * on)}
    for name, frames in PRESSES.items():
        poses[name] = Pose(z=-1.2 * max(tap(f, f0) for f0 in frames))
    pitch = roll = 0.0
    for f0, f1, a, b in ROCKS:
        t = smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f1, f1 + 4)))
        pitch, roll = pitch + a * t, roll + b * t
    poses["dpad"] = Pose(pitch=pitch, roll=roll)
    return poses


# ---- Main ----------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name + ".png"))  # noqa: E731
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict(case=load("pc_engine_print"), parts=load("pc_engine_parts")))

    case = walls(m) + deck(m) + front(m) + back(m) + sockets(m)
    still, moving = controller(m)
    slider, slider_at = power(m)
    lock, lock_at = tab(m)
    parts = {"hucard": (smoothed(hucard(m["parts"], ATLASES["parts"]), 40.0), Vector(L.SEAT)), "power": (slider, slider_at), "tab": (lock, lock_at), **moving}
    everything = case + still
    for obj, at in parts.values():
        obj.location = at
    resting = [obj for name, (obj, _) in parts.items() if name not in ("hucard", "tab")]
    shade(everything + resting, everything + resting, reach=26.0, strength=0.62, rays=64, ground=0.0)
    shade([parts["hucard"][0], parts["tab"][0]], [], strength=0.0)
    lit(everything + [obj for obj, _ in parts.values()])
    whole = join(everything, "pcengine")
    finish("pcengine", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "PC Engine", shaded=True)


if __name__ == "__main__":
    main()
