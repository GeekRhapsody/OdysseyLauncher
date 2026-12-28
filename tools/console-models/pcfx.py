"""The console theme's PC-FX system model (godot/themes/console/models/systems/pcfx.glb): NEC's PC-FX of 1994, the tower, its pad plugged in and
lying in front of it.

Built in Blender from the real one's measurements (pcfx_layout.py: its photographs' cameras solved with its shape). The front, its two pillars
joined by the cap's front piece, round the bowed strip of three modules with the power button (the badge's tile) and the ports' window; the sides,
each one curved sheet round the groove and the panel of vents; the cap's lid and its back piece, the channel along them; the back with its sockets;
under the lid, the deck with the turntable. The gamepad is its traced outline, its edges rounded over, thinner between the grips.

White plastic is one flat shape under the launcher's lights alone, so the way each face turns to the light (pcfx_layout.lit) and the shade in the
hollows (relief.shade) are baked into the vertex colours. What is about a pixel wide in the grid (the vents, the ribs, the joints) is printed, so
that the mipmaps even it out.

A node tree (card.finish()): the root holding the set; the set holding the lid with its arms (its origin on its hinge), the tongue that opens it,
the disc (home on the turntable, shrunk to nothing), the power button, the two lights lit (shrunk to nothing), and the pad's round pad and its keys.

The `focused` clip (8 s, looping) plays a CD (a made-up game): the tongue is pressed and the lid swings up on its arms, the disc slides in under it
and drops onto the turntable and the lid is shut; the power button is pressed, POWER lights and BUSY flickers while the game loads; the pad is
played; then the power goes off, the lid opens again and the disc leaves.

Two materials (case, gloss) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/pcfx_print.py artifacts/pcfx
    blender -b --factory-startup --python tools/console-models/pcfx.py -- artifacts/pcfx godot/themes/console/models/systems/pcfx.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcfx_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, spread, wall  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from relief import distance, inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.55, gloss=0.2)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def printed(obj, mat, name, place=lambda co: (co.x, co.y), faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def sheet(outline, holes, mat, place, lines=(), step=0.0):
    """A sheet over an outline with holes in it: place(u, v) stands it. lines: more edges, where it bends or its baked shade should stay; step: how
    far apart to put points between them."""
    piece = CutSheet()
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    piece.cut([(outline, True)] + [(h, True) for h in holes] + [(line, False) for line in lines], lambda u, v: 0.0)
    if step:
        piece.fill(keep, lambda u, v: 0.0, step)
    return piece.build("sheet", keep, mat, lambda u, v, h: place(u, v))


def facing(obj, way):
    """Turned so that most of it faces way."""
    if sum((p.normal.dot(Vector(way))) * p.area for p in obj.data.polygons) < 0:
        obj.data.flip_normals()
    return obj


def ring(at, r, n, start=0.0):
    return [(at[0] + r * math.cos(start + 2 * math.pi * k / n), at[1] + r * math.sin(start + 2 * math.pi * k / n)) for k in range(n)]


def turned(points, way):
    """A half's points for the other one: x turned round where way is -1."""
    return [(way * p[0], *p[1:]) for p in points]


# ---- The front ---------------------------------------------------------------------------------------------------------------------

BOWED = (12.0, 20.0, 27.0, 33.5, 44.0, 51.0, 58.6)          # where the front's curve has its points
CORNER = 4.0                                                # the round of the front's upright corners


def corner(y0, way=1, n=4, d=0.0):
    """An upright corner in plan, d in from its faces: from the front (way 1) or the back (-1), whose face is at y0 there, round to the side."""
    r = CORNER
    x, y = L.HALF - r, y0 + way * r
    return [(x + (r - d) * math.sin(a), y - way * (r - d) * math.cos(a)) for a in spread(math.radians(8.0), math.pi / 2, math.radians(82.0 / n))]


def front_line(d=0.0, start=L.CHANNEL["half"]):
    """The front from the channel's edge round to the side, in plan, d in from it."""
    y0 = L.front(L.HALF - CORNER)
    return [(start + d, L.front(start) + d), *[(x, L.front(x) + d) for x in BOWED if x > start + 1.0], *corner(y0, 1, 4, d)]


def pillars(m):
    """The two pillars, from their inner edges round to the seams in the sides, with Compact Disc's mark on the right one."""
    mat, parts, p = m["case"], [], L.PILLAR
    end = [(L.HALF, L.SEAMS[0])]
    outer = [(p["inner"], 16.0), (p["inner"], p["back"]), *front_line(0.0, p["edge"]), *end]
    low = [(p["inner"], 16.0), (p["inner"], p["back"]), *front_line(1.0, p["edge"] - 1.0), (L.HALF - 1.0, L.SEAMS[0])]
    low = low[:3] + low[3 - len(outer):]                    # as many points as the outline has
    x0, x1, z0, z1 = L.VIEWS["mark"]
    for way in (-1, 1):
        rows = [[(x, y, z) for x, y in turned(line, way)] for line, z in ((low, 0.0), (outer, 1.6), (outer, z0), (outer, z1), (outer, 60.0), (outer, 130.0), (outer, L.CAP + 0.3))]
        middle = Vector((way * 48.0, 30.0, 0.0))
        pillar = tint(smoothed(wall("pillar", rows, mat, lambda q, c=middle: Vector((q.x - c.x, q.y - c.y, 0.0))), 32.0), mat, "case")
        paint(pillar, mat, ATLAS.swatch("shaded"), lambda c, n, kind: 0.4 - L.PILLAR["edge"] < c.x < 0.0)      # the left one's bevel faces the light
        parts.append(printed(pillar, mat, "mark", lambda co: (co.x, co.z), lambda c, n, kind: x0 < c.x < x1 and z0 < c.z < z1 and n.y < -0.5))
        parts.append(flat([([(x, y, 0.0) for x, y in turned(low, way)] + [(way * 40.0, 16.0, 0.0)], (0, 0, -1))], mat, "under"))
    return parts


def head(m):
    """The cap's front piece: its front above the pillars, its rounded edges, its top with the dish, its ends to the lid and the channel."""
    mat, parts, last = m["case"], [], L.HEAD
    s = L.SOFT
    steps = [(0.0, L.CAP), (0.0, L.TOP - s), (s * 0.3, L.TOP - s * 0.3), (s, L.TOP)]
    rounded = [(s * (1 - math.cos(a)), L.TOP - s * (1 - math.sin(a))) for a in (0.0, math.pi / 6, math.pi / 3, math.pi / 2)]
    for way in (-1, 1):
        lines = []
        for d, z in [(0.0, steps[0][1])] + rounded:
            plan = [(L.CHANNEL["half"] + d * 0.5, last), (L.CHANNEL["half"] + d * 0.5, 8.0), *front_line(d, L.CHANNEL["half"] + 0.6), (L.HALF - d, last)]
            lines.append([(x, y, z) for x, y in turned(plan, way)])
        middle = Vector((way * 35.0, 22.0, 232.0))
        parts.append(tint(smoothed(wall("head", lines, mat, lambda q, c=middle: q - c), 34.0), mat, "case"))
        plan = [(abs(x), y) for x, y, _ in lines[-1]]
        dish = [(x, L.rim(x)) for x in (plan[0][0], 8.0, 13.0, 18.0, 23.0, 28.0, 33.0, 38.0, 43.0, 48.0, 53.0, L.SCOOP["reach"])]
        deeper = [[(x, y + (last - y) * t) for x, y in dish[:-1]] for t in (0.25, 0.55)]
        top = sheet(plan, [], mat, lambda u, v, w=way: (w * u, v, L.dished(u, v)), [dish, *deeper], 0.0)
        parts.append(tint(smoothed(facing(top, (0, 0, 1)), 38.0), mat, "case"))
        parts[-1].name = "dish"
        # its end towards the lid: down from the dish, seen when the lid is up
        ends = [(x, L.dished(x, last)) for x in [x for x, _ in dish] + [L.HALF - s]] + [(L.HALF - d, z) for d, z in reversed(rounded[:-1])]
        rows = [[(way * x, last, z) for x, z in ends], [(way * x, last, L.CAP) for x, _ in ends]]
        parts.append(tint(wall("end", rows, mat, (0, 1, 0)), mat, "shaded"))
        under = [(way * x, L.front(x), L.CAP) for x in (L.CHANNEL["half"], 12.0, 20.0, 27.0, 33.5)] + [(way * 33.5, 14.0, L.CAP), (way * L.CHANNEL["half"], 14.0, L.CAP)]
        parts.append(flat([(under, (0, 0, -1))], mat, "under"))
    return parts


def spine(m):
    """The channel through the front piece: the strip's top bent back along it, and the dark under the tongue."""
    mat, half, z = m["case"], L.CHANNEL["half"], L.CHANNEL["z"]
    y0 = 1.6
    rows = [[(x, y, h) for x in (-half - 0.8, half + 0.8)] for y, h in ((L.strip(0.0), L.CAP), (y0, L.CAP + 1.0), (y0, z - 1.2), (y0 + 1.2, z), (L.TONGUE["y"][0] - 0.4, z))]
    parts = [tint(smoothed(wall("spine", rows, mat, (0, -1, 1)), 30.0), mat, "case")]
    y1, y2 = L.TONGUE["y"][0] - 0.4, L.HEAD + 1.6
    parts.append(flat([([(-half - 0.8, y1, z - 3.0), (half + 0.8, y1, z - 3.0), (half + 0.8, y2, z - 3.0), (-half - 0.8, y2, z - 3.0)], (0, 0, 1)),
                       ([(-half - 0.8, y1, z - 3.0), (half + 0.8, y1, z - 3.0), (half + 0.8, y1, z), (-half - 0.8, y1, z)], (0, 1, 0))], m["gloss"], "slot"))
    return parts


def modules(m):
    """The strip up the front: bowed, its sides stepped back; the button's hole and the ports' window in it."""
    mat, s = m["case"], L.STRIP
    across = [0.0, 5.0, L.PORTS["x"], 15.6, s["half"]]
    ys = [(x, L.strip(x)) for x in across] + [(s["edge"], L.strip(s["half"]) + s["side"])]
    line = [(-x, y) for x, y in reversed(ys[1:])] + ys
    parts = []

    def place(x, z):
        a = abs(x)
        return x, L.strip(a) if a <= s["half"] else L.between(((s["half"], L.strip(s["half"])), (s["edge"], L.strip(s["half"]) + s["side"])), a), z
    heights = dict(power=(L.MODULES[1], L.CAP + 0.3), door=L.MODULES, ports=(s["foot"], L.MODULES[0]))
    p, b = L.PORTS, L.BUTTON
    window = rect(-p["x"], p["x"], *p["z"])
    hole = rect(-b["x"] - 0.4, b["x"] + 0.4, b["z"][0] - 0.4, b["z"][1] + 0.4)
    for name, (z0, z1) in heights.items():
        holes = {"ports": [window], "power": [hole]}.get(name, [])
        uprights = [[(x, z0), (x, z1)] for x, _ in line[1:-1]]
        levels = [[(-s["edge"], z), (s["edge"], z)] for z in {"power": (171.0, 181.2, 200.6), "ports": (19.7, 87.9), "door": (124.0,)}[name]]
        face = sheet(rect(-s["edge"], s["edge"], z0, z1), holes, mat, place, uprights + levels)
        parts.append(printed(smoothed(facing(face, (0, -1, 0)), 40.0), mat, name, lambda co: (co.x, co.z)))
        parts[-1].name = "strip"
    y = 16.0
    ends = [[(way * s["edge"], place(s["edge"], 0.0)[1], z) for z in (s["foot"], L.CAP)] + [(way * s["edge"], y, z) for z in (L.CAP, s["foot"])] for way in (-1, 1)]
    parts.append(flat([(corners, (way, 0, 0)) for way, corners in zip((-1, 1), ends)], mat, "shaded"))
    parts[-1].name = "bed"
    gaps = [([(way * s["edge"], y - 2.0, z) for z in (0.0, L.CAP)] + [(way * L.PILLAR["inner"], y - 2.0, z) for z in (L.CAP, 0.0)], (0, -1, 0)) for way in (-1, 1)]
    parts.append(flat(gaps, mat, "shaded"))
    parts[-1].name = "bed"
    foot = [(x, place(x, 0.0)[1], s["foot"]) for x, _ in line]
    parts.append(flat([(foot + [(s["edge"], y, s["foot"]), (-s["edge"], y, s["foot"])], (0, 0, -1))], mat, "under"))
    # the button's hole
    rows = [[place(*q) for q in hole], [(q[0], b["y"] + 4.0, q[1]) for q in hole]]
    parts.append(tint(wall("hole", rows, mat, lambda q: Vector((0.0, q.y, 190.9)) - q, closed=True), mat, "groove"))
    parts.append(flat([(rows[1], (0, -1, 0))], mat, "groove"))
    # the ports' window: sloped above and below, straight at its sides
    half, z0, z1 = p["plate"]
    inner = rect(-half, half, z0, z1)
    lip = rect(-p["x"] + 0.4, p["x"] - 0.4, z0 - 0.4, p["z"][1] - 5.6)
    rows = [[place(*q) for q in window], [(q[0], L.strip(0.0) + (3.2 if q[1] < 40 else 4.6), q[1]) for q in lip], [(q[0], p["y"], q[1]) for q in inner]]
    parts.append(tint(smoothed(wall("window", rows, mat, lambda q: Vector((0.0, -4.0, 50.0)) - q, closed=True), 25.0), mat, "shaded"))
    parts.append(printed(quads("plate", [([(q[0], p["y"], q[1]) for q in inner], (0, -1, 0))], mat), mat, "ports", lambda co: (co.x, co.z)))
    return parts


def button(m):
    """The power button: the badge's tile, its origin at its middle."""
    mat, b = m["case"], L.BUTTON
    z = (b["z"][0] + b["z"][1]) / 2
    line = soft(-b["x"], b["x"], b["z"][0] - z, b["z"][1] - z, 0.9, 2)
    rows = [[(x, y, v) for x, v in inset(line, d)] for d, y in ((0.0, 3.0), (0.0, 0.5), (0.5, 0.0))]
    side = tint(smoothed(wall("rim", rows, mat, lambda q: Vector((q.x, 0.0, q.z)), closed=True), 30.0), mat, "case")
    face = printed(quads("face", [(rows[-1], (0, -1, 0))], mat), mat, "power", lambda co: (co.x, co.z + z))
    return join([side, face], "power_button"), Vector((0.0, b["y"], z))


def light(m, name, tone):
    """A light lit, its origin at its middle."""
    mat, z = m["gloss"], L.LIGHTS[name]
    h = L.LIGHTS["size"] / 2
    return tint(quads(name, [([(-h, 0.0, -h), (h, 0.0, -h), (h, 0.0, h), (-h, 0.0, h)], (0, -1, 0))], mat), mat, tone), Vector((0.0, L.strip(0.0) - 0.08, z))


def tongue(m):
    """The tongue in the channel that opens the lid, its origin on its front edge, where it turns."""
    mat, t = m["case"], L.TONGUE
    (x0, x1), (y0, y1), (z0, z1) = t["x"], t["y"], t["z"]
    y, z, low = y1 - y0, z1 - z0, -2.6
    faces = [([(x0, 0.0, 0.0), (x1, 0.0, 0.0), (x1, y, z), (x0, y, z)], (0, 0, 1)), ([(x0, y, low), (x1, y, low), (x1, y, z), (x0, y, z)], (0, 1, 0)),
             *[([(x, 0.0, low), (x, 0.0, 0.0), (x, y, z), (x, y, low)], (x, 0, 0)) for x in (x0, x1)]]
    return flat(faces, mat, "case"), Vector((0.0, y0, z0))


def base(m):
    """What's under the strip: a bowed foot, set back."""
    mat, b = m["case"], L.BASE
    xs = [-b["half"], -18.0, -9.0, 0.0, 9.0, 18.0, b["half"]]
    rows = [[(x, b["y"] + b["bow"] * x * x + d, z) for x in xs] for d, z in ((0.8, 0.0), (0.0, 1.0), (0.0, b["high"]))]
    floor = [(x, y, 0.0) for x, y, _ in rows[0]] + [(b["half"], 16.0, 0.0), (-b["half"], 16.0, 0.0)]
    return [tint(smoothed(wall("foot", rows, mat, (0, -1, 0)), 40.0), mat, "shaded"), flat([(floor, (0, 0, -1))], mat, "under")]


# ---- The sides ---------------------------------------------------------------------------------------------------------------------

def frame_lines():
    """Where a side's sheet bends: upright at FIELD's places, along the slope over the panel, and where the two meet."""
    low, high = L.SLOPE
    rise = (L.HALF - L.field(L.HOLE["half"])) / (high - low)
    lines, meet = [], [(t, low + (x - L.field(L.HOLE["half"])) / rise) for t, x in L.FIELD if t >= L.HOLE["half"]]
    for way in (-1, 1):
        lines += [[(L.MIDDLE + way * t, 0.0), (L.MIDDLE + way * t, z)] for t, z in meet[1:]]
        lines += [[(L.MIDDLE + way * t, 0.0), (L.MIDDLE + way * t, L.HOLE["z"][0])] for t, _ in L.FIELD if t < L.HOLE["half"]]
        lines.append([(L.MIDDLE + way * t, z) for t, z in meet])
    half = meet[-1][0]
    ends = [L.MIDDLE - half, L.MIDDLE + half]
    return lines + [[(ends[0], high), (ends[1], high)], [(L.SEAMS[0] - 6.0, L.RIBS[0]), (L.DEPTH - 6.0, L.RIBS[0])]]


def panel(way, mat):
    """A side's panel, its edge bevelled down into the groove (its three steps are printed)."""
    p = L.PANEL
    (low, high), wide, (y0, y1), (z0, z1) = p["x"], p["edge"], (L.MIDDLE - p["half"], L.MIDDLE + p["half"]), p["z"]
    outer, inner = rect(y0, y1, z0, z1), rect(y0 + wide, y1 - wide, z0 + wide, z1 - wide)

    def place(y, z):
        d = min(wide, y - y0, y1 - y, z - z0, z1 - z)
        return way * (low + (high - low) * max(0.0, d) / wide), y, z
    level = rect(y0 + wide + 1.2, y1 - wide - 1.2, z0 + wide + 1.2, z1 - wide - 1.2)        # from here in, its shading is flat
    cuts = [[a, b] for a, b in zip(outer, inner)] + [line + line[:1] for line in (inner, level)]
    cuts += [[(y0, z), (y1, z)] for z in (55.0, 100.0, 140.0)] + [[(y, z0), (y, z1)] for y in (90.0, 135.0, 180.0)]
    return sheet(outer, [], mat, place, cuts)


def sides(m):
    """Both sides: the frame, the groove round the panel, the panel with its stepped edge."""
    mat, h = m["case"], L.HOLE
    y0, y1 = L.SEAMS[0], L.back(L.HALF - CORNER) - CORNER
    outline = rect(y0, y1, 0.0, L.CAP - 0.2)
    hole = rect(L.MIDDLE - h["half"], L.MIDDLE + h["half"], *h["z"])
    parts = []
    for way in (-1, 1):
        out = (way, 0, 0)
        place = lambda y, z, w=way: (w * L.side(y, z), y, z)  # noqa: E731
        body = facing(sheet(outline, [hole], mat, place, frame_lines()), out)
        parts.append(printed(smoothed(body, 12.0), mat, "side", lambda co: (co.y, co.z)))
        edge = [*[(y, h["z"][0]) for y in [hole[0][0], *sorted(L.MIDDLE + s * t for t, _ in L.FIELD if t < h["half"] for s in (-1, 1)), hole[1][0]]], hole[2], hole[3]]
        rows = [[place(*q) for q in edge], [(way * h["x"], *q) for q in edge]]
        parts.append(tint(wall("groove", rows, mat, lambda q, w=way: Vector((w * 58.0, L.MIDDLE, 95.0)) - q, closed=True), mat, "groove"))
        parts.append(flat([([(way * h["x"], *q) for q in hole], out)], mat, "shaded"))
        parts[-1].name = "bed"
        parts.append(printed(smoothed(facing(panel(way, mat), out), 60.0), mat, "side", lambda co: (co.y, co.z)))
        parts[-1].name = "bed"
        top = [(way * L.HALF, y0, L.CAP - 0.2), (way * L.HALF, y1, L.CAP - 0.2), (way * 61.0, y1, L.CAP - 0.2), (way * 61.0, y0, L.CAP - 0.2)]
        parts.append(flat([(top, (0, 0, 1))], mat, "shaded"))
    ys = [y0, *sorted(L.MIDDLE + way * t for t, _ in L.FIELD for way in (-1, 1) if y0 < L.MIDDLE + way * t < y1), y1]
    floor = [([(-L.side(a, 0.0), a, 0.0), (L.side(a, 0.0), a, 0.0), (L.side(b, 0.0), b, 0.0), (-L.side(b, 0.0), b, 0.0)], (0, 0, -1)) for a, b in zip(ys, ys[1:])]
    return parts + [flat(floor, mat, "under")]


# ---- The back ----------------------------------------------------------------------------------------------------------------------

def behind(m):
    """The back: its corners, its bowed face with the sockets' window, the foot set back under it; the sockets."""
    mat, s = m["case"], L.SOCKETS
    x0, x1, z0, z1 = s["window"]
    window = rect(x0, x1, z0, z1)
    half = L.HALF - CORNER
    xs = [-half, -50.0, -33.4, 0.0, 33.4, 50.0, half]
    place = lambda x, z: (x, L.back(x), z)  # noqa: E731
    outline = [(-half, 0.0), (-33.4, 0.0), (-33.4, L.BACK_FOOT), (33.4, L.BACK_FOOT), (33.4, 0.0), (half, 0.0), (half, L.CAP - 0.2), (-half, L.CAP - 0.2)]
    face = facing(sheet(outline, [window], mat, place, [[(x, 0.0), (x, L.CAP)] for x in xs[1:-1]] + [[(-half, 68.0), (half, 68.0)], [(-half, 180.0), (half, 180.0)]]), (0, 1, 0))
    turn = lambda co: (-co.x, co.z)  # noqa: E731
    parts = [printed(smoothed(face, 30.0), mat, "back", turn)]
    for way in (-1, 1):
        line = turned(corner(L.back(half), -1), way)
        rows = [[(x, y, z) for x, y in [(way * half, L.back(half)), *line]] for z in (0.0, L.CAP - 0.2)]
        parts.append(tint(smoothed(wall("post", rows, mat, lambda q, w=way: Vector((w, 1.0, 0.0))), 40.0), mat, "case"))
        parts.append(flat([([(x, y, 0.0) for x, y in [(way * half, L.back(half)), *line, (way * 60.0, L.back(half) - CORNER)]], (0, 0, -1))], mat, "under"))
    rows = [[place(*q) for q in window], [(q[0], s["y"], q[1]) for q in window]]
    parts.append(tint(wall("recess", rows, mat, lambda q: Vector((0.0, 262.0, 42.0)) - q, closed=True), mat, "shaded"))
    parts.append(printed(quads("sockets", [(rows[1], (0, 1, 0))], mat), mat, "back", turn))
    y = L.back(0.0)
    foot = rect(-33.4, 33.4, 0.0, L.BACK_FOOT)
    parts.append(printed(quads("under", [([(q[0], y - 4.0, q[1]) for q in foot], (0, 1, 0))], mat), mat, "back", turn))
    parts.append(flat([([(-33.4, y - 4.0, L.BACK_FOOT), (33.4, y - 4.0, L.BACK_FOOT), (33.4, L.back(33.4), L.BACK_FOOT), (0.0, y, L.BACK_FOOT), (-33.4, L.back(33.4), L.BACK_FOOT)], (0, 0, -1)),
                       ([(-62.0, 262.0, 0.0), (62.0, 262.0, 0.0), (62.0, y - 3.9, 0.0), (-62.0, y - 3.9, 0.0)], (0, 0, -1)), *[([(way * 33.4, 262.0, 0.0), (way * 33.4, L.back(33.4), 0.0), (way * 33.4, L.back(33.4), L.BACK_FOOT), (way * 33.4, 262.0, L.BACK_FOOT)], (-way, 0, 0)) for way in (-1, 1)],
                       *[([(way * 33.4, y - 4.1, 0.0), (way * 62.4, y - 4.1, 0.0), (way * 62.4, L.back(62.4), 0.0), (way * 50.0, L.back(50.0), 0.0), (way * 33.4, L.back(33.4), 0.0)], (0, 0, -1)) for way in (-1, 1)]], mat, "under"))
    for name in ("red", "white", "yellow"):
        x, z = s[name]
        for profile, tone, kind in (([(5.0, 0.0), (5.0, s["out"]), (4.0, s["out"] + 0.6), (3.6, s["out"] - 1.0)], "metal", "gloss"), ([(3.6, s["out"] - 1.0), (1.7, s["out"] - 0.8), (1.5, s["out"] - 2.4), (0.0, s["out"] - 2.4)], "phono_" + name, "case")):
            part = tint(smoothed(lathe(name, profile, m[kind], 16), 40.0), m[kind], tone)
            part.data.transform(Matrix.Translation((x, s["y"], z)) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
            parts.append(part)
    return parts


# ---- The cap's lid and its back piece ------------------------------------------------------------------------------------------------

def filled(m, y0, y1, inner):
    """The joint across the cap between y0 and y1, from inner out to the sides: filled a little under its edges, as an open one breaks into dots in
    the grid."""
    x, z, faces = L.HALF - 1.0, L.TOP - 0.9, []
    for way in (-1, 1):
        faces += [([(way * inner, y0, z), (way * x, y0, z), (way * x, y1, z), (way * inner, y1, z)], (0, 0, 1)),
                  ([(way * x, y0, L.CAP), (way * x, y1, L.CAP), (way * x, y1, z), (way * x, y0, z)], (way, 0, 0))]
    return flat(faces, m["case"], "joint")


def capped(plan, z0, way, mat, middle):
    """A half of a piece of the cap from its plan (anticlockwise from its inner front corner, x from the channel): its walls and its rounded top edge.
    Returns them and the plan of its flat top."""
    s, lines = L.SOFT, []
    for d, z in [(0.0, z0)] + [(s * (1 - math.cos(a)), L.TOP - s * (1 - math.sin(a))) for a in (0.0, math.pi / 6, math.pi / 3, math.pi / 2)]:
        lines.append([(way * x, y, z) for x, y in plan(d)])
    skin = tint(smoothed(wall("skin", lines, mat, lambda q: q - middle), 34.0), mat, "case")
    lines[0] = [(x, y, L.CHANNEL["z"] - 0.4) for x, y, _ in lines[0]]                                  # the channel's side goes no deeper than its floor
    side = tint(smoothed(wall("bed", [[line[-1], line[0]] for line in lines], mat, lambda q: q - middle), 34.0), mat, "joint")
    return [skin, side], plan(L.SOFT)


def lid(m):
    """The lid, its origin on its hinge: two halves with the channel between them, hollow, its ribs and the ring that holds the disc, its arms."""
    mat, (y0, y1), c = m["case"], L.LID["y"], L.CHANNEL
    parts, edge = [], L.HALF - 0.1
    plan = lambda d: [(c["half"] + d * 0.5, y0 + d * 0.4), (edge - d, y0 + d * 0.4), (edge - d, y1 - d * 0.4), (c["half"] + d * 0.5, y1 - d * 0.4)]  # noqa: E731
    z0, roof, w = L.CAP + 0.2, L.LID["roof"], L.LID["wall"]
    for way in (-1, 1):
        skin, top = capped(plan, z0, way, mat, Vector((way * 35.0, 105.0, 232.0)))
        parts += skin
        inner = [[(way * x, y) for x, y in top]]
        cuts = [[(4.0, y), (70.0, y)] for y in (70.0, 105.0, 140.0)]
        parts.append(tint(facing(sheet([(abs(x), y) for x, y in inner[0]], [], mat, lambda u, v, s=way: (s * u, v, L.TOP), cuts), (0, 0, 1)), mat, "case"))
    # the channel's floor, with the slot behind the tongue
    z, a, b = c["z"], L.SLOT[1], y1
    parts.append(flat([([(-4.6, a, z), (4.6, a, z), (4.6, b, z), (-4.6, b, z)], (0, 0, 1)), *[([(x, y0, z), (x + 1.2, y0, z), (x + 1.2, a, z), (x, a, z)], (0, 0, 1)) for x in (-4.6, 3.4)],
                       ([(-4.6, b, z0), (4.6, b, z0), (4.6, b, z), (-4.6, b, z)], (0, 1, 0))], mat, "case"))
    parts.append(flat([([(-3.4, y0, z - 1.0), (3.4, y0, z - 1.0), (3.4, a, z - 1.0), (-3.4, a, z - 1.0)], (0, 0, 1)), ([(-3.4, a, z - 1.0), (3.4, a, z - 1.0), (3.4, a, z), (-3.4, a, z)], (0, -1, 0)),
                       ([(-4.6, y0, z0), (4.6, y0, z0), (4.6, y0, z - 0.2), (-4.6, y0, z - 0.2)], (0, -1, 0))], m["gloss"], "slot"))
    # inside: its rim, its walls, its roof
    outer, hollow = rect(-edge, edge, y0, y1), rect(-edge + w, edge - w, y0 + w, y1 - w)
    middle = Vector((0.0, 105.0, 232.0))
    parts.append(tint(wall("lip", [[(*q, z0) for q in outer], [(*q, z0) for q in hollow]], mat, (0, 0, -1), closed=True), mat, "shaded"))
    parts.append(tint(wall("inside", [[(*q, z0) for q in hollow], [(*q, roof) for q in hollow]], mat, lambda q: middle - q, closed=True), mat, "inside"))
    parts.append(flat([([(*q, roof) for q in hollow], (0, 0, -1))], mat, "inside"))
    parts[-1].name = "inside"
    foot = L.RIBBING["foot"] - 0.2                          # the catch the tongue works, dark, between the ribs
    parts.append(flat([(rect3(-8.5, 8.5, y0 + w, 82.0, foot), (0, 0, -1))], m["gloss"], "slot"))
    return parts + ribs(m) + arms(m)


def rect3(x0, x1, y0, y1, z):
    return [(*q, z) for q in rect(x0, x1, y0, y1)]


def ribs(m):
    """The ribs under the lid: three rings about the disc and the spokes across them, the middle ring lower, to hold it down."""
    mat, r, at = m["case"], L.RIBBING, (0.0, L.TABLE["y"])
    roof, faces, half = L.LID["roof"], [], 0.7
    parts = []
    for k, radius in enumerate(r["rings"]):
        foot = r["clamp"] if k == 0 else r["foot"]
        n = 24 if k == 0 else 32
        rows = [[(*q, z) for q in ring(at, radius + d, n)] for d, z in ((half, roof), (half, foot), (-half, foot), (-half, roof))]
        parts.append(tint(smoothed(wall("inside", rows, mat, lambda q, R=radius: (q - Vector((*at, 0.0))) * ((q - Vector((*at, q.z))).length - R) + Vector((0.0, 0.0, -0.4)), closed=True), 40.0), mat, "inside"))
    x1, (y0, y1) = L.HALF - L.LID["wall"], L.LID["y"]
    for k in range(r["spokes"]):
        t = 2 * math.pi * (k + 0.5) / r["spokes"]
        u = Vector((math.cos(t), math.sin(t), 0.0))
        reach = min(x1 / max(abs(u.x), 1e-6), ((y1 - 2.2 - at[1]) if u.y > 0 else (at[1] - y0 - 2.2)) / max(abs(u.y), 1e-6))
        a, b = Vector((*at, 0.0)) + u * (r["rings"][0] + half), Vector((*at, 0.0)) + u * reach
        side = Vector((-u.y, u.x, 0.0)) * 0.6
        up, low = Vector((0.0, 0.0, roof)), Vector((0.0, 0.0, r["foot"]))
        for s in (1.0, -1.0):
            faces.append(([a + side * s + low, b + side * s + low, b + side * s + up, a + side * s + up], side * s))
        faces.append(([a + side + low, b + side + low, b - side + low, a - side + low], (0, 0, -1)))
    parts.append(flat(faces, mat, "inside"))
    parts[-1].name = "inside"
    return parts


def arms(m):
    """The two arms the lid swings on: rings about its hinge, going down through the deck."""
    mat, (y, z), (r0, r1) = m["case"], L.LID["hinge"], L.ARMS["r"]
    turns = spread(math.radians(L.ARMS["turn"][0]), math.radians(L.ARMS["turn"][1]), math.radians(9.0))
    at = lambda r, a: (y - r * math.cos(a), z - r * math.sin(a))  # noqa: E731
    line = [at(r1, a) for a in turns] + [at(r0, a) for a in reversed(turns)]
    parts = []
    for way in (-1, 1):
        xs = [way * x for x in L.ARMS["x"]]
        middle = Vector((sum(xs) / 2, 0.0, 0.0))
        n = len(turns)
        faces = [([(x, *p) for p in (line[k], line[k + 1], line[2 * n - 2 - k], line[2 * n - 1 - k])], (x - middle.x, 0, 0)) for x in xs for k in range(n - 1)]
        parts.append(flat(faces, mat, "shaded"))
        rows = [[(x, *p) for p in line] for x in xs]
        ringed = wall("arm", rows, mat, lambda q: Vector((0.0, q.y - y, q.z - z)) * ((Vector((q.y - y, q.z - z)).length > (r0 + r1) / 2) * 2 - 1), closed=True)
        parts.append(tint(smoothed(ringed, 30.0), mat, "case"))
    return parts


def rear(m):
    """The cap's back piece: two halves with their vents, the channel between them, its front end that the lid leaves."""
    mat, y0, c = m["case"], L.REAR, L.CHANNEL
    parts, z0 = [filled(m, L.LID["y"][1] - 0.3, y0 + 1.0, c["half"]), filled(m, L.HEAD - 1.0, L.LID["y"][0] + 0.3, L.SCOOP["reach"])], L.CAP
    half = L.HALF - CORNER

    def plan(d):
        line = [(x, L.back(x) - d) for x in (12.0, 24.0, 36.0, 48.0)]
        return [(c["half"] + d * 0.5, y0 + d * 0.4), (L.HALF - d, y0 + d * 0.4), *reversed(corner(L.back(half), -1, 4, d)), *reversed(line), (c["half"] + d * 0.5, L.back(4.0) - d)]
    for way in (-1, 1):
        skin, top = capped(plan, z0, way, mat, Vector((way * 35.0, 220.0, 232.0)))
        parts += skin
        face = facing(sheet(top, [], mat, lambda u, v, s=way: (s * u, v, L.TOP), [[(0.0, y), (70.0, y)] for y in (200.0, 235.0)]), (0, 0, 1))
        parts.append(printed(face, mat, "rear"))
    z, y1 = c["z"], L.back(0.0) - 1.6
    rows = [[(x, y, h) for x in (-4.8, 4.8)] for y, h in ((y0, z0), (y0, z), (y1 - 1.0, z), (y1, z - 1.0), (y1, z0))]
    parts.append(tint(smoothed(wall("floor", rows, mat, lambda q: q - Vector((0.0, 220.0, 226.0))), 50.0), mat, "case"))
    parts.append(flat([([(-L.HALF, y0 + 0.2, z0 - 0.3), (L.HALF, y0 + 0.2, z0 - 0.3), (L.HALF, y0 + 40.0, z0 - 0.3), (-L.HALF, y0 + 40.0, z0 - 0.3)], (0, 0, -1))], mat, "under"))
    return parts


# ---- Under the lid -----------------------------------------------------------------------------------------------------------------

def deck(m):
    """The drive's deck, the turntable and its hub."""
    mat, d, t, h = m["case"], L.DECK, L.TABLE, L.HUB
    line = rect(-d["half"], d["half"], *d["y"])
    cuts = [[(-70.0, y), (70.0, y)] for y in (70.0, 105.0, 140.0)] + [[(x, 30.0), (x, 180.0)] for x in (-30.0, 0.0, 30.0)]
    parts = [printed(facing(sheet(line, [], mat, lambda x, y: (x, y, d["z"]), cuts), (0, 0, 1)), mat, "deck")]
    parts.append(tint(wall("step", [[(*q, d["z"]) for q in line], [(*q, L.CAP - 0.4) for q in line]], mat, lambda q: q - Vector((0.0, 105.0, q.z)), closed=True), mat, "shaded"))
    for name, profile in (("table", [(t["r"], d["z"]), (t["r"], t["high"] - 0.3), (t["r"] - 0.4, t["high"]), (h["r"] + 0.6, t["high"]), (h["r"], t["high"] + 0.4), (h["r"], h["high"] - 0.6), (h["r"] - 0.8, h["high"]), (4.0, h["high"]), (3.2, h["ball"] - 0.6), (0.0, h["ball"])]),):
        part = tint(smoothed(lathe(name, profile, m["gloss"], 28), 32.0), m["gloss"], "dark")
        part.data.transform(Matrix.Translation((0.0, t["y"], 0.0)))
        parts.append(part)
    return parts


def disc(m):
    """The CD, the middle of its foot at its origin: its label up, its edge and its shiny side plain."""
    r, hole, t, mat = L.DISC["r"], L.DISC["hole"], L.DISC["thick"], m["gloss"]
    outer, inner = ring((0.0, 0.0), r, 48), ring((0.0, 0.0), hole, 24)
    top = printed(facing(sheet(outer, [inner], mat, lambda u, v: (u, v, t)), (0, 0, 1)), mat, "disc")
    under = facing(sheet(outer, [inner], mat, lambda u, v: (u, v, 0.0)), (0, 0, -1))
    edge = wall("rim", [[(*p, 0.0) for p in outer], [(*p, t) for p in outer]], mat, lambda p: Vector((p.x, p.y, 0.0)), closed=True)
    return join([top, tint(under, mat, "steel"), tint(edge, mat, "steel")], "disc"), Vector((0.0, L.TABLE["y"], L.TABLE["high"] + 0.5))


# ---- The gamepad, in its own frame -------------------------------------------------------------------------------------------------

PAD = Matrix.Translation((*L.seen(*L.PAD_AT), 0.0)) @ Matrix.Rotation(math.radians(L.PAD_TURN - L.YAW), 4, "Z")
EDGES = list(zip(L.PAD_OUTLINE, L.PAD_OUTLINE[1:] + L.PAD_OUTLINE[:1]))


def pad_top(x, y, h=0.0):
    """The pad's top: level, rounded over within PAD["round"] of its edge."""
    r = L.PAD["round"]
    d = min(r, distance(EDGES, x, y))
    return x, y, L.PAD["high"] - r * 0.8 * (1 - math.sqrt(max(0.0, 1 - ((r - d) / r) ** 2))) + h


def rounding():
    """Lines along the pad's edge, further and further in, for its rounding to be smooth on: those of the outline moved in, where they don't cross."""
    lines = []
    for d in (0.5, 1.8, 3.6, 6.0):
        run = []
        for q in inset(L.PAD_OUTLINE, d):
            if distance(EDGES, *q) > d - 0.12:
                run.append(tuple(q))
                continue
            lines.append(run)
            run = []
        lines.append(run)
    return [run for run in lines if len(run) > 1]


def foot(x, y):
    """The height of the pad's underside: the grips reach the table, the bar between them doesn't."""
    p = L.PAD
    t = smooth(phase(abs(x), p["joint"] - 8.0, p["joint"] + 4.0))
    return p["bar"] + (p["grip"] - p["bar"]) * t


def gamepad(m):
    """The pad's shell."""
    mat, line = m["case"], L.PAD_OUTLINE
    piece = CutSheet()
    well = ring(L.STICK["at"], L.STICK["well"], 32)
    piece.cut([(line, True), (well, True)] + [(run, False) for run in rounding()], lambda u, v: 0.0)
    keep = lambda u, v: inside(line, u, v) and not inside(well, u, v)  # noqa: E731
    parts = [printed(smoothed(facing(piece.build("pad", keep, mat, lambda u, v, h: pad_top(u, v)), (0, 0, 1)), 60.0), mat, "pad")]
    low = [tuple(q) for q in inset(line, 3.6)]
    rows = [[(*q, pad_top(*q)[2] - 0.2) for q in inset(line, 0.5)], [pad_top(*q) for q in line], [(*q, foot(*q) + 5.0) for q in line], [(*q, foot(*q)) for q in low]]
    middle = lambda q: Vector((q.x * 0.7, 4.0, 11.0))  # noqa: E731
    parts.append(tint(smoothed(wall("side", rows, mat, lambda q: q - middle(q), closed=True), 55.0), mat, "pad"))
    under = facing(sheet(low, [], mat, lambda u, v: (u, v, foot(u, v)), [[(way * u, -40.0), (way * u, 40.0)] for way in (-1, 1) for u in (19.0, 25.0, 31.0)]), (0, 0, -1))
    parts.append(tint(under, mat, "under"))
    h, (x, y) = L.PAD["high"], L.STICK["at"]
    parts.append(tint(wall("well", [[(*q, h) for q in well], [(*q, h - 2.6) for q in well]], mat, lambda q: Vector((x, y, h)) - q, closed=True), mat, "gap"))
    parts.append(flat([([(*q, h - 2.6) for q in well], (0, 0, 1))], mat, "gap"))
    return parts


def round_pad(m):
    """The round pad and the cross on it, its origin where it rocks."""
    mat, s = m["case"], L.STICK
    (a, e), r = s["arm"], s["reach"]
    parts = [tint(smoothed(lathe("disc", [(s["r"], -2.0), (s["r"], 0.4), (s["r"] - 0.8, 1.0), (0.0, 0.5)], mat, 32), 30.0), mat, "key")]
    arm = [(a, -a), (e, 1.4 - r), (e - 1.6, -r), (1.6 - e, -r), (-e, 1.4 - r)]                       # the one towards us, then the others
    cross = [(x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)) for t in (0.0, -math.pi / 2, -math.pi, -1.5 * math.pi) for x, y in arm]
    cross.reverse()                                         # anticlockwise, for inset
    rows = [[(*q, z) for q in (inset(cross, d) if d else cross)] for d, z in ((0.0, 0.4), (0.9, 2.5))]
    parts.append(tint(wall("cross", rows, mat, lambda q: Vector((q.x * 0.4, q.y * 0.4, 1.0)), closed=True), mat, "key"))
    parts.append(tint(facing(sheet([q[:2] for q in rows[1]], [], mat, lambda u, v: (u, v, 2.5)), (0, 0, 1)), mat, "key"))
    return join(parts, "round_pad"), Vector((*s["at"], L.PAD["high"]))


def key(m, name):
    (x, y), r, h = L.KEYS[name], L.KEY["r"], L.KEY["high"]
    mat = m["case"]
    n = 22
    rows = [[(*q, z) for q in ring((0.0, 0.0), radius, n)] for radius, z in ((r, -1.0), (r, h - 0.9), (r - 0.7, h))]
    side = tint(smoothed(wall("side", rows, mat, lambda q: Vector((q.x, q.y, 0.6)), closed=True), 40.0), mat, "key")
    top = printed(quads("top", [(rows[-1], (0, 0, 1))], mat), mat, "pad", lambda co: (co.x + x, co.y + y))
    return join([side, top], name), Vector((x, y, L.PAD["high"]))


def cord(m):
    """The pad's plug in the first port, and its cord to the pad."""
    mat, p = m["case"], L.PLUG
    (w, h), long, (nw, nh) = p["size"], p["long"], p["nose"]
    body = plugs.along("plug", [(-3.0, plugs.rect(nw, nh, 2.6)), (2.0, plugs.rect(nw, nh, 2.6)), (2.0, plugs.rect(w, h, 3.2)), (long - 6.0, plugs.rect(w, h, 3.2)), (long - 1.6, plugs.rect(w - 1.4, h - 2.6, 4.0)), (long, plugs.rect(w - 4.0, h - 6.6, 4.4))], None)
    relief, end = plugs.ribbed("relief", long - 0.6, [(2.2, 6.2), (0.6, 6.2), (1.0, 5.3), (0.6, 5.3), (3.0, 6.0), (0.7, 6.0), (0.0, 4.8), (0.0, 2.6)], None)
    placed, tip, way = plugs.place([(lambda o: tint(o, mat, "plug"), body), (lambda o: tint(o, mat, "plug"), relief)], end, mat, (0.0, L.PORTS["y"], L.PORTS["at"][0]), (0.0, -1.0, 0.0))
    exit_, back = PAD @ Vector((-1.0, 35.0, 12.0)), PAD.to_3x3() @ Vector((0.0, 1.0, 0.0))
    path = [tip - way * 1.0, tip + way * 4.0, *[Vector((*L.seen(x, v), z)) for x, v, z in L.CORD], exit_ + back * 9.0 + Vector((0.0, 0.0, -2.0)), exit_ - back * 1.0]
    line, rings, normal, n = [Vector(q) for q in curve(path, 5)], [], Vector((0.0, 0.31, 0.95)), 8
    for k, q in enumerate(line):                            # a ring at each point, turned as little as it can be from the last
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(q + (normal * math.cos(a) + across * math.sin(a)) * L.CORD_R) for a in [2 * math.pi * j / n for j in range(n)]])
    return [smoothed(q, 32.0) for q in placed] + [tint(smoothed(strip("cord", rings, mat, closed=True), 60.0), mat, "cord")]


# ---- The light in it ---------------------------------------------------------------------------------------------------------------

GLOW = {"metal", "lens", "steel", "phono_yellow", "phono_red", "phono_white"}       # the tones light is baked into only in part
BRIGHT = ("disc", "power_light", "busy_light")
THIN = dict(pillar=0.97, window=0.7, strip=0.9, spine=0.85, dish=0.8, skin=0.8, bed=0.92)                                    # the least shade on what lies nearly level with the faces round it


def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (pcfx_layout.lit) over its shade."""
    for obj in objects:
        mesh, least = obj.data, THIN.get(obj.name.split(".")[0], 0.0)
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        if obj.name.split(".")[0] == "inside":              # under the lid: seen only when it's up and faces us
            for corner, n in zip(layer.data, normals):
                v = max(0.6, corner.color[0])
                corner.color = (0.78 * v, v, 0.76 * v, 1.0) if n[2] < -0.9 else (v, v, 0.78 * v, 1.0)
            continue
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            for i in p.loop_indices:
                v = L.lit(normals[i])
                v = max(least, layer.data[i].color[0]) * (0.62 + 0.38 * v if tone in GLOW else v)
                layer.data[i].color = (*(min(1.0, v * k) for k in L.cast(normals[i])), 1.0)


# ---- The focused clip --------------------------------------------------------------------------------------------------------------

LIFT, RISE = 17.0, 96.0                                     # the last of the disc's way down, straight; and before it, along the open lid


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


PRESSES = dict(I=(110, 130, 158), II=(118, 142), III=(150,), IV=(166,), V=(136,), VI=(172,))
ROCKS = ((96, 106, 0.0, 5.0), (122, 132, 5.0, 0.0), (150, 160, 0.0, -5.0))
OPENS = ((8, 26, 52, 64), (188, 204, 222, 234))             # the lid: starts up, is up, starts down, is shut


def lid_angle(f):
    """How far the lid is open: it swings up and settles, and is pushed down."""
    for f0, f1, f2, f3 in OPENS:
        if f0 <= f < f3:
            return L.LID["open"] * back_out(phase(f, f0, f1), 0.4) * (1 - smooth(phase(f, f2, f3)))
    return 0.0


def slid(d, **pose):
    """The disc d back along its way in: straight up off the turntable, then along the open lid."""
    a, up = math.radians(L.LID["open"]), min(d, LIFT)
    along = max(0.0, d - LIFT)
    return Pose(y=-math.cos(a) * along, z=up + math.sin(a) * along, **pose)


def disc_at(f):
    far = LIFT + RISE
    if f < 24 or f >= 220:
        return Pose(scale=HIDDEN)
    if f < 50:
        return slid(far * (1 - smooth(phase(f, 30, 47))), scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 24, 31)))
    return slid(far * ease_in(phase(f, 205, 218)) if f >= 205 else 0.0, scale=max(HIDDEN, 1 - ease_in(phase(f, 213, 220))))


def timeline(f):
    on, reading = 74 <= f < 180, (78 <= f < 104 or 144 <= f < 152) and (f // 3) % 4 != 3
    press = max(tap(f, 70, 3), tap(f, 176, 3))
    poses = {"lid": Pose(pitch=-lid_angle(f)), "tongue": Pose(pitch=-4.5 * max(tap(f, f0 - 4, 3) for f0, *_ in OPENS)), "disc": disc_at(f),
             "power_button": Pose(y=L.BUTTON["press"] * press), "power_light": Pose() if on else Pose(scale=HIDDEN), "busy_light": Pose() if reading else Pose(scale=HIDDEN)}
    for name, frames in PRESSES.items():
        poses["key_" + name] = Pose(z=-L.KEY["press"] * max(tap(f, f0) for f0 in frames))
    pitch = roll = 0.0
    for f0, f1, a, b in ROCKS:
        t = smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f1, f1 + 4)))
        pitch, roll = pitch + a * t, roll + b * t
    poses["round_pad"] = Pose(pitch=pitch, roll=roll)
    return poses


# ---- Main --------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "pcfx_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    cover = lid(m)
    everything = pillars(m) + head(m) + spine(m) + modules(m) + base(m) + sides(m) + behind(m) + rear(m) + deck(m) + cord(m)
    still = gamepad(m)
    for part in still:
        part.data.transform(PAD)
    everything += still
    parts = {"tongue": tongue(m), "disc": disc(m), "power_button": button(m), "power_light": light(m, "power", "power_lit"), "busy_light": light(m, "busy", "busy_lit")}
    for name, (part, at) in dict(round_pad=round_pad(m), **{"key_" + name: key(m, name) for name in L.KEYS}).items():
        part.data.transform(PAD.to_3x3().to_4x4())
        parts[name] = (part, PAD @ at)
    for name, (part, where) in parts.items():
        part.name, part.location = name, where
    resting = [part for name, (part, _) in parts.items() if name not in BRIGHT]
    solid = everything + resting + cover
    shade(solid, solid, reach=24.0, strength=0.5, rays=56, ground=0.0)
    shade([parts[name][0] for name in BRIGHT], [], strength=0.0)
    lit(solid)
    y, z = L.LID["hinge"]
    hinged = join(cover, "lid")
    hinged.data.transform(Matrix.Translation((0.0, -y, -z)))
    parts = {"lid": (hinged, Vector((0.0, y, z))), **parts}
    finish("pcfx", join(everything, "pcfx"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "PC-FX", shaded=True)


if __name__ == "__main__":
    main()
