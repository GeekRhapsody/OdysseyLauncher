"""The console theme's Odyssey² system model (godot/themes/console/models/systems/odyssey2.glb): a Magnavox Odyssey² and its two joysticks,
plugged in at its back.

Built in Blender from the real one's measurements (odyssey2_layout.py: its photographs' cameras solved from its keyboard's keys). The case is
walls between loops round it: the silver-painted top, its front sloping gently and its back 25 degrees steeper, with the keyboard's panel and
the slot's sunk into them; the black shell flaring out under it to the seam, its back a curve with the vents; the lower shell drawn in to the
flat underside. The membrane keyboard is printed on its panel, as the real one is. POWER is a red key; the console has no light. A joystick is
its lid over its case, a ribbed plate, a stick in an eight-pointed star, and the red ACTION button.

The way each face turns to the light (`lit`) and the shade in the hollows (relief.shade) are baked into the vertex colours, so the silver has
its sheen and the black its shape on a dark grid.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (home in its slot, shrunk to nothing), POWER, and the first
joystick's stick and ACTION.

The `focused` clip (8 s, looping) plays a cartridge: it drops into the slot, POWER goes in; the stick is swung about and ACTION pressed. Then
POWER again, and the cartridge rises out and goes.

Three materials (paint, panel, case) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/odyssey2_print.py <images>
    blender --background --python tools/console-models/odyssey2.py -- <images> godot/themes/console/models/systems/odyssey2.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import odyssey2_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, spread, wall  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(paint=0.42, panel=0.4, case=0.85)         # the case duller than it is: the launcher's warm light from below would brown its fronts
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
THIN = 0.72                                                 # the least shade on plain plastic: its narrowest faces would break into dots in the grid
BRIGHT = {"red", "power", "action", "print", "pin", "steel", "key"}    # the tones lit only in part
ON = 0.06                                                   # how far what lies on a face stands out of it
# The console's frame, tipped about its underside's front line, onto the table.
SETTLE = Matrix.Rotation(math.radians(L.TILT), 4, "X") @ Matrix.Translation((0.0, -L.PIVOT[0], -L.PIVOT[1]))
STAND = SETTLE.to_3x3().to_4x4()


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def printed(obj, mat, name, place, faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def holed(outline, holes, mat, place, lines=()):
    """A flat sheet over an outline with holes in it: place(u, v) stands it. lines: more closed lines, so the baked shade stays by the holes."""
    piece = CutSheet()
    piece.cut([(outline, True)] + [(h, True) for h in holes] + [(line, True) for line in lines], lambda u, v: 0.0)
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    return piece.build("sheet", keep, mat, lambda u, v, h: place(u, v))


def funnel(rings, mat, place, tone):
    """The walls of a hollow: rings of (outline, depth), each outline of one count of points."""
    middle = Vector(place(*(sum(p[k] for p in rings[-1][0]) / len(rings[-1][0]) for k in (0, 1)), 0.0))
    rows = [[place(u, v, -deep) for u, v in ring] for ring, deep in rings]
    return tint(smoothed(wall("hollow", rows, mat, lambda p: middle - p, closed=True), 50.0), mat, tone)


# ---- The console, in its keyboard's frame ----------------------------------------------------------------------------------------

STOPS = (0.12, 0.3, 0.5, 0.7, 0.88)                         # the points along a loop's front and back
SOFT = 2.6                                                  # half the width of the bend where the slope begins


def loop(spec, height, out=0.0, up=0.0):
    """A line round the case (anticlockwise from above, from its front left corner): its spec moved out by `out`; height(y) its height, moved by up.
    Every loop has the same count of points, the sides' at the same share of the way to the crease and on from it."""
    y0, y1, (f, c, b), (rf, rb) = spec["front"] - out, spec["back"] + out, (h + out for h in spec["half"]), spec["r"]
    half = lambda y: f + (c - f) * (y - y0) / (L.CREASE - y0) if y < L.CREASE else c + (b - c) * (y - L.CREASE) / (y1 - L.CREASE)  # noqa: E731
    turn = lambda cx, cy, r, a: [(cx + r * math.cos(math.radians(a + 22.5 * k)), cy + r * math.sin(math.radians(a + 22.5 * k))) for k in range(5)]  # noqa: E731
    x0, x1 = half(y0 + rf), half(y1 - rb)
    side = [y0 + rf + (L.CREASE - SOFT - y0 - rf) * t for t in (0.25, 0.5, 0.75, 1.0)] + [L.CREASE + SOFT] + [L.CREASE + SOFT + (y1 - rb - L.CREASE - SOFT) * t for t in (0.33, 0.67)]
    line = [(-(x0 - rf) + 2 * (x0 - rf) * t, y0) for t in STOPS] + turn(x0 - rf, y0 + rf, rf, -90) + [(half(y), y) for y in side]
    line += turn(x1 - rb, y1 - rb, rb, 0) + [((x1 - rb) * (1 - 2 * t), y1) for t in STOPS] + turn(-(x1 - rb), y1 - rb, rb, 90)
    line += [(-half(y), y) for y in side[::-1]] + turn(-(x0 - rf), y0 + rf, rf, 180)
    return [(x, y, height(y) + up) for x, y in line]


def crest(out, up):
    return loop(L.CREST, L.crest_z, out, up)


def between(low, high, t, bulge=0.0):
    """A loop part of the way from one to another, its back bulging up."""
    rise = lambda y: smooth(min(1.0, max(0.0, (y - 226.0) / 36.0)))  # noqa: E731
    return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t + bulge * t * (1 - t) * rise(a[1])) for a, b in zip(low, high)]


def heights(points):
    return lambda y: L.along(points, y)


def away(c):
    """Out of the case's side from a place on it."""
    return Vector((c.x / 170.0, (c.y - 150.0) / 160.0, 0.35))


def top(m):
    """The silver: the two planes round their panels, their bend, the rounded edge and the band down to the seam."""
    mat, flat_top = m["paint"], crest(-2.2, 0.0)
    level, up = (lambda u, v: (u, v, L.FLAT)), (lambda u, v: (u, v, L.crest_z(v)))
    k = L.KEYBOARD
    well = soft(*k["x"], *k["y"], k["r"], 5)
    front = [(x, y) for x, y, _ in flat_top if y < L.CREASE]
    back = [(x, y) for x, y, _ in flat_top if y > L.CREASE]
    grown = lambda line, d: [tuple(p) for p in inset(line, -d)]  # noqa: E731
    parts = [holed(front, [well], mat, level, [grown(well, 4.0)])]
    hollow = [L.slope(*p)[:2] for p in panel_line(L.PANEL["well"])]
    parts.append(holed(back, [hollow], mat, up, [grown(hollow, 3.0)]))
    (x0, y0), (x1, y1) = (max(front, key=lambda p: (p[1], p[0])), min(back, key=lambda p: (p[1], -p[0])))
    parts.append(wall("bend", [[(x, y, L.crest_z(y)) for x in (-w, w)] for w, y in ((x0, y0), (x1, y1))], mat, (0, 0, 1)))
    edge = [flat_top, crest(-0.9, -0.35), crest(-0.1, -1.4), between(crest(0.0, -2.4), loop(L.SEAM, heights(L.SEAM_Z)), 0.0), loop(L.SEAM, heights(L.SEAM_Z))]
    parts.append(smoothed(wall("edge", edge, mat, away, closed=True), 40.0))
    return [tint(p, mat, "silver") for p in parts]


def panel_line(corners, d=0.0):
    """The outline of the slot's well or its floor, up the slope: its right side leans in."""
    (a0, a1), (b0, b1), low, high, r = corners
    line = []
    for (x, t), start in (((a0, low), 180), ((a1, low), 270), ((b1, high), 0), ((b0, high), 90)):
        cx, ct = x + (r if x < 0 else -r), t + (r if t < 30 else -r)
        line += [(cx + r * math.cos(math.radians(start + 22.5 * k)), ct + r * math.sin(math.radians(start + 22.5 * k))) for k in range(5)]
    return line


def panels(m):
    """The two sunk panels: their silver walls and printed floors, and the slot through the second."""
    paint_, mat, case = m["paint"], m["panel"], m["case"]
    level = lambda u, v, h=0.0: (u, v, L.FLAT + h)  # noqa: E731
    k = L.KEYBOARD
    line = soft(*k["x"], *k["y"], k["r"], 5)
    ring = lambda d: [tuple(p) for p in inset(line, d)]  # noqa: E731
    parts = [funnel([(line, 0.0), (ring(0.7), 0.5), (ring(1.1), 1.6), (ring(k["inset"]), L.FLAT)], paint_, level, "silver")]
    floor = holed(ring(k["inset"]), [], mat, lambda u, v: (u, v, 0.0), [ring(k["inset"] + 5.0)])
    parts.append(printed(floor, mat, "keys", lambda co: (co.x, co.y)))

    p, s = L.PANEL, L.SLOT
    outer, inner = panel_line(p["well"]), panel_line(p["floor"])
    mid = lambda t: [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(outer, inner)]  # noqa: E731
    parts.append(funnel([(outer, 0.0), (mid(0.32), 0.5), (mid(0.5), 1.5), (inner, p["deep"])], paint_, L.slope, "silver"))
    hole = soft(*s["x"], *s["t"], s["r"], 4)
    deep = lambda x, t, h=0.0: L.slope(x, t, h - p["deep"])  # noqa: E731
    face = holed(inner, [hole], mat, deep, [[tuple(q) for q in inset(hole, -2.5)]])
    parts.append(printed(face, mat, "slot", up_slope))
    lip = [tuple(q) for q in inset(hole, 0.8)]
    parts.append(funnel([(hole, 0.0), (lip, 1.2)], case, deep, "gap"))
    upright = STAND.to_3x3().transposed() @ Vector((0.0, 0.0, 1.0))
    shaft = lambda x, t, h: Vector(deep(x, t, -1.2)) + upright * h  # noqa: E731
    parts.append(funnel([(lip, 0.0), (lip, s["deep"])], case, shaft, "dark"))
    parts.append(flat([([shaft(x, t, -s["deep"]) for x, t in lip], (0, 0, 1))], case, "dark"))
    return parts


def up_slope(co):
    """Where a point stands on the slope: across, and up it."""
    return co.x, (co.y - L.CREASE) * L.UP[0] + (co.z - L.FLAT) * L.UP[1]


def body(m):
    """The black shells: the upper one, its back's curve, the dark joint, the lower one and the underside."""
    mat = m["case"]
    head, rim = loop(L.SEAM, heights(L.SEAM_Z), 0.9, -1.0), loop(L.SHELL, heights(L.SHELL_Z))
    parts = [tint(wall("ledge", [loop(L.SEAM, heights(L.SEAM_Z)), head], mat, (0, 0, 1), closed=True), mat, "black")]
    rows = [head] + [between(head, rim, t, L.BULGE) for t in (0.12, 0.26, L.VENTS["rows"][0], L.VENTS["rows"][1])] + [rim]
    parts.append(tint(smoothed(wall("upper", rows, mat, away, closed=True), 40.0), mat, "black"))
    under, foot = loop(L.SHELL, heights(L.SHELL_Z), -0.9, -0.7), loop(L.FOOT, heights(L.FOOT_Z))
    parts.append(tint(wall("joint", [rim, under], mat, (0, 0, -1), closed=True), mat, "gap"))
    parts.append(tint(smoothed(wall("lower", [under, between(under, foot, 0.7, -14.0), foot], mat, away, closed=True), 50.0), mat, "under"))
    right = sorted((p for p in foot if p[0] > 0.0), key=lambda p: (p[1], p[0]) if p[1] < L.CREASE else (p[1], -p[0]))
    parts.append(tint(wall("base", [[(-x, y, z), (x, y, z)] for x, y, z in right], mat, (0, 0, -1)), mat, "under"))

    (t0, t1), (z0, z1) = L.VENTS["rows"], L.VIEWS["vents"][2:]
    low, high = (max(between(head, rim, t, L.BULGE), key=lambda p: p[1]) for t in (t1, t0))
    out = Vector((0.0, high[2] - low[2], low[1] - high[1])).normalized() * ON
    share = lambda z: (z - low[2]) / (high[2] - low[2])  # noqa: E731
    line = lambda x, z: Vector((x, low[1] + (high[1] - low[1]) * share(z), z)) + out  # noqa: E731
    x0, x1 = L.VIEWS["vents"][:2]
    z0, z1 = max(z0, low[2]), min(z1, high[2])
    sheet = quads("vents", [([line(a, z0), line(b, z0), line(b, z1), line(a, z1)], (0, 1, 0.5)) for a, b in zip(spread(x0, x1, 52.0), spread(x0, x1, 52.0)[1:])], mat)
    parts.append(printed(sheet, mat, "vents", lambda co: (co.x, co.z)))
    parts.append(bay(m))
    return parts


def rear(x, down):
    """A point of the lower shell's back, down from its joint."""
    a, b = Vector((0.0, L.SHELL["back"] - 0.9, L.SHELL_Z[-1][1] - 0.7)), Vector((0.0, L.FOOT["back"], L.FOOT_Z[-1][1]))
    p = a + (b - a).normalized() * down
    return Vector((x, p.y, p.z))


def bay(m):
    """The sockets' bay in the lower shell's back, printed on a sheet lying over it."""
    mat, (x0, x1, y0, y1) = m["case"], L.VIEWS["bay"]
    out = Vector((0.0, 0.84, -0.55)) * 3.2
    sheet = quads("bay", [([rear(x, d) + out for x, d in ((x0, 8.0), (x1, 8.0), (x1, 8.0 + y1 - y0), (x0, 8.0 + y1 - y0))], (0, 1, -0.5))], mat)
    size = (rear(0.0, 1.0) - rear(0.0, 0.0)).z
    top_z = (rear(0.0, 8.0) + out).z
    return printed(sheet, mat, "bay", lambda co: (co.x, y1 - (co.z - top_z) / size))


def power_key(m):
    """POWER, a red key tapering to its dished top, its origin at its foot's middle."""
    mat, p = m["case"], L.POWER
    (w0, d0), (w1, d1), h = p["foot"], p["top"], p["high"]
    low, high = soft(-w0 / 2, w0 / 2, -d0 / 2, d0 / 2, 1.2, 2), soft(-w1 / 2, w1 / 2, -d1 / 2, d1 / 2, 1.4, 2)
    place = lambda line, z: [(x, y, z) for x, y in line]  # noqa: E731
    small = [tuple(q) for q in inset(high, 0.8)]
    rows = [place(low, -0.2), place(high, h - 0.6), place(small, h)]
    sides = wall("power", rows, mat, lambda c: Vector((c.x, c.y, 2.0)), closed=True)
    part = tint(smoothed(join([sides, quads("cap", [(place(small, h), (0, 0, 1))], mat)], "power"), 38.0), mat, "power")
    part.data.transform(STAND @ Matrix.Rotation(math.radians(L.RISE), 4, "X"))
    return part, SETTLE @ Vector(L.slope(*p["at"], -L.PANEL["deep"]))


# ---- A joystick, in its own frame ------------------------------------------------------------------------------------------------

def pad_at(n):
    pad = L.PADS[n]
    return Matrix.Translation((*L.seen(*pad["at"]), 0.0)) @ Matrix.Rotation(math.radians(pad["turn"] - L.YAW), 4, "Z")


def star():
    big, small, points = L.STICK["star"]
    line = []
    for k in range(points):
        for d, r in ((-0.30, small), (-0.13, big), (0.13, big), (0.30, small)):
            a = 2 * math.pi * (k + d) / points
            line.append((r * math.cos(a), r * math.sin(a)))
    return line


def plate_line(d, r):
    """The plate's outline moved out by d, its corners rounded but for the one cut out for ACTION."""
    (w, h, _), (_, a1, b0, _) = L.STICK["plate"], L.STICK["action"]
    corners = [(way_x * (w + d - r) + r * math.cos(math.radians(a + 30 * k)), way_y * (h + d - r) + r * math.sin(math.radians(a + 30 * k)))
               for way_x, way_y, a in ((-1, -1, 180), (1, -1, 270), (1, 1, 0)) for k in range(4)]
    return corners + [(a1, h + d), (a1, b0), (-w - d, b0)]


def pad(m):
    """The joystick but its stick and button: the lid with its skirts, the case under it, the plate and the star's well."""
    mat, s = m["case"], L.STICK
    (tw, td, tz), (sw, sd, sz), (cw, cd), (fw, fd) = s["top"], s["skirt"], s["case"], s["foot"]

    def ring(w, d, r, z):
        """A rounded rectangle's outline, with points beside its corners along its front and its back, where the skirts end."""
        line = soft(-w, w, -d, d, r, 3)
        ends = lambda y, way: [(way * x, y, z) for x in (-tw + 5.0, -tw + 5.4, tw - 5.4, tw - 5.0)]  # noqa: E731
        k = next(k for k, p in enumerate(line) if p[1] == min(q[1] for q in line) and line[(k + 1) % len(line)][1] == p[1])
        line = [(x, y, z) for x, y in line[k + 1:] + line[:k + 1]]
        j = next(j for j, p in enumerate(line) if p[1] == max(q[1] for q in line))
        return line[:j + 1] + ends(d, -1) + line[j + 1:] + ends(-d, 1)
    out = lambda c: Vector((c.x / 45.0, c.y / 58.0, 0.1))  # noqa: E731
    hem = [(x, y, sz) if abs(x) > tw - 5.2 else (x, math.copysign(td + 0.9, y), s["lip"]) for x, y, _ in ring(sw, sd, s["r"], 0.0)]
    lid = [ring(tw - 1.6, td - 1.6, s["r"], tz), ring(tw - 0.3, td - 0.3, s["r"], tz - 0.7), ring(tw + 0.4, td + 0.3, s["r"], tz - 2.4), hem]
    parts = [tint(smoothed(wall("lid", lid, mat, out, closed=True), 40.0), mat, "pad")]
    inside_ = [(x, y, z + 0.6) for (x, y, _), (_, _, z) in zip(ring(cw - 1.2, cd - 2.0, s["r"], 0.0), hem)]
    parts.append(tint(wall("lip", [hem, inside_], mat, (0, 0, -1), closed=True), mat, "low"))
    steps = ((cw, cd, s["lip"] + 1.0), (cw - 0.8, cd - 1.6, sz), (fw, fd, 0.6), (fw - 1.0, fd - 1.0, 0.0))
    under = [[(x, y, z) for x, y in soft(-w, w, -d, d, s["r"], 3)] for w, d, z in steps]
    parts.append(tint(smoothed(wall("case", under, mat, out, closed=True), 40.0), mat, "low"))
    parts.append(flat([(under[-1], (0, 0, -1))], mat, "low"))
    high, points = s["plate"][2], star()
    foot, head = plate_line(2.2, 3.0), plate_line(0.0, 2.0)
    parts.append(tint(holed([(x, y) for x, y, _ in lid[0]], [foot], mat, lambda u, v: (u, v, tz)), mat, "pad"))
    parts.append(tint(wall("bevel", [[(x, y, tz) for x, y in foot], [(x, y, tz + high) for x, y in head]], mat, out, closed=True), mat, "low"))
    level = lambda u, v, h=0.0: (u, v, tz + high + h)  # noqa: E731
    parts.append(printed(holed(head, [points], mat, level, [soft(-20.0, 20.0, -19.0, 19.0, 4.0, 3)]), mat, "plate", lambda co: (co.x, co.y)))
    middle = lambda p: Vector((0, 0, p.z)) - p  # noqa: E731
    parts.append(tint(wall("well", [[level(*p) for p in points], [level(*p, -s["deep"]) for p in points]], mat, middle, closed=True), mat, "well"))
    parts.append(flat([([level(*p, -s["deep"]) for p in points], (0, 0, 1))], mat, "well"))
    parts.append(tint(smoothed(lathe("boot", [(8.0, tz + high - s["deep"]), (6.0, tz + high - 7.0), (3.6, tz + high - 6.4), (0.0, tz + high - 6.4)], mat, 20), 40.0), mat, "gap"))
    return parts


def stick(m):
    """The stick, its origin in its boot: a steel shaft and its tapered knob, dished on top."""
    mat, s = m["case"], L.STICK
    parts = [tint(smoothed(lathe("shaft", [(s["shaft"], 0.0), (s["shaft"], s["knob"][0][1] + 0.4)], mat, 14), 40.0), mat, "steel"),
             tint(smoothed(lathe("knob", [*s["knob"], (4.6, s["knob"][-1][1] - 0.3), (0.0, s["knob"][-1][1] - 0.5)], mat, 24), 34.0), mat, "knob")]
    return join(parts, "stick"), Vector((0.0, 0.0, s["top"][2] + s["plate"][2] - 6.0))


def action(m):
    """ACTION, the plate's corner: its ribbed top level with the plate and its bevel down the plate's edges; its origin at its middle."""
    mat, (a0, a1, b0, b1), z = m["case"], L.STICK["action"], L.STICK["plate"][2]
    at, high = Vector(((a0 + a1) / 2, (b0 + b1) / 2, L.STICK["top"][2])), z + 0.5
    head = [(a0 + 0.3, b0 + 0.4), (a1 - 0.4, b0 + 0.4), (a1 - 0.4, b1 - 0.3), (a0 + 0.3, b1 - 0.3)]
    foot = [(a0 - 2.2, b0 + 0.4), (a1 - 0.4, b0 + 0.4), (a1 - 0.4, b1 + 2.2), (a0 - 2.2, b1 + 2.2)]
    rows = [[(x - at.x, y - at.y, h) for x, y in line] for line, h in ((foot, 0.1), (head, high))]
    sides = tint(wall("action", rows, mat, lambda c: Vector((c.x, c.y, 0.2)), closed=True), mat, "action")
    cap = quads("cap", [(rows[1], (0, 0, 1))], mat)
    printed(cap, mat, "plate", lambda co: (co.x + at.x, co.y + at.y))
    return join([sides, cap], "action"), at


def lead(m, n):
    """A joystick's lead: its relief, the cable round the console to its back, and the plug in the bay."""
    mat, place = m["case"], pad_at(n)
    tone = lambda name: lambda o: tint(o, mat, name)  # noqa: E731
    relief, end = plugs.ribbed("relief", -1.0, [(3.0, 4.0), (1.2, 4.0), (1.2, 3.1), (3.0, 3.7), (1.2, 3.7), (0.0, 2.2)], None)
    side = -12.0
    behind, start, out = plugs.place([(tone("cord"), relief)], end, mat, place @ Vector((side, L.STICK["case"][1] - 0.5, 13.0)), place.to_3x3() @ Vector((0.0, 1.0, 0.0)))
    shape = lambda w, h, r: plugs.d_outline(w, w - 5.0, h, r)  # noqa: E731
    shell = plugs.along("plug", [(0.0, shape(31.0, 12.0, 3.0)), (7.0, shape(31.0, 12.0, 3.0)), (12.0, shape(20.0, 9.0, 3.0))], None)
    neck, end = plugs.ribbed("neck", 11.0, [(4.0, 3.6), (4.0, 2.8), (0.0, 2.2)], None)
    port = SETTLE @ (rear(L.BAY["ports"][0 if n == 0 else 1], 17.0) + Vector((0.0, 0.84, -0.55)) * 3.4)
    plug, tip, ahead = plugs.place([(tone("black"), shell), (tone("cord"), neck)], end, mat, port, Vector((-0.35, 1.0, -0.2)).normalized())
    r = 2.2
    beside = [(start.x + out.x * 6, start.y + out.y * 6, 8.0)] + [(x, y, r + 0.1) for x, y in L.LEADS[n]] + [(tip.x - 14.0, tip.y + 6.0, r + 4.0)]
    path = [start, *beside, tip + ahead * 3.0, tip]
    line, normal, rings = [Vector(p) for p in curve(path, 6)], Vector((0.0, 0.31, 0.95)), []
    for k, p in enumerate(line):
        ahead_ = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead_ * normal.dot(ahead_)).normalized()
        across = ahead_.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * r) for a in [2 * math.pi * j / 7 for j in range(7)]])
    cable = tint(smoothed(strip("cable", rings, mat, closed=True), 70.0), mat, "cord")
    return [smoothed(part, 40.0) for part in behind + plug] + [cable]


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge, its foot's middle at its origin: a black case with its handle over it, its label on its front."""
    mat, (w, t, h), (hw, z0, z1), (lw, lh, up) = m["case"], L.CART["size"], L.CART["hole"], L.CART["label"]
    line, hole = soft(-w / 2, w / 2, 0.0, h, 4.0, 3), soft(-hw / 2, hw / 2, z0, z1, 1.0, 3)
    small, wide = [tuple(p) for p in inset(line, 1.6)], [tuple(p) for p in inset(hole, -1.6)]
    parts = []
    for y, way in ((-t / 2, -1), (t / 2, 1)):
        parts.append(holed(small, [wide], mat, lambda u, v, y=y: (u, y, v)))
        if sum(p.normal.y for p in parts[-1].data.polygons) * way < 0:
            parts[-1].data.flip_normals()
    rows = lambda a, b: [[(x, y, z) for x, z in ring] for ring, y in ((a, -t / 2), (b, 1.6 - t / 2), (b, t / 2 - 1.6), (a, t / 2))]  # noqa: E731
    parts.append(wall("side", rows(small, line), mat, lambda c: Vector((c.x, 0.0, c.z - h / 2)), closed=True))
    parts.append(wall("opening", rows(wide, hole), mat, lambda c: Vector((-c.x, 0.0, (z0 + z1) / 2 - c.z)), closed=True))
    parts = [tint(smoothed(p, 30.0), mat, "cart") for p in parts]
    sheet = quads("label", [([(x, -t / 2 - ON, z) for x, z in rect(-lw / 2, lw / 2, up, up + lh)], (0, -1, 0))], mat)
    parts.append(printed(sheet, mat, "label", lambda co: (co.x, co.z - up)))
    middle = Vector(L.slope(sum(L.SLOT["x"]) / 2, sum(L.SLOT["t"]) / 2, -L.PANEL["deep"]))
    return join(parts, "cartridge"), SETTLE @ middle - Vector((0.0, 0.0, h - L.CART["out"]))


# ---- The light in it -------------------------------------------------------------------------------------------------------------

def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces over its shade: the paint's sheen, the black plastic's shape, and less into the bright parts and the print."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            tone, painted = tone_at(mesh, p), mesh.materials[p.material_index].name.startswith("paint")
            part = tone is None or tone in BRIGHT
            for i in p.loop_indices:
                n, v = normals[i], layer.data[i].color[0]
                if painted:
                    rgb = [c * v for c in L.sheen(n, mesh.vertices[mesh.loops[i].vertex_index].co.x)]
                else:
                    v = v if part or tone in ("dark", "well") else max(THIN, v)
                    rgb = [v * ((0.3 + 0.7 * c) * (0.75 + 0.25 * L.plastic(n)) if part else c * L.plastic(n)) for c in L.cast(n)]
                layer.data[i].color = (*rgb, 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

RISE = 104.0         # how far over its seat the cartridge appears


def tap(f, f0, hold=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def cartridge_at(f):
    """The cartridge's pose: it appears over the slot, drops in, stays while the game is played, rises out and goes."""
    if f < 8 or f >= 226:
        return Pose(scale=HIDDEN)
    if f < 18:
        return Pose(z=RISE, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 8, 16)))
    if f < 30:
        return Pose(z=RISE * (1 - ease_in(phase(f, 18, 30))))
    if f < 206:
        return Pose()
    return Pose(z=RISE * ease_out(phase(f, 206, 218)), scale=max(HIDDEN, 1 - ease_in(phase(f, 214, 226))))


def timeline(f):
    t = phase(f, 56, 190)
    k = 13.0 * math.sin(math.pi * t)
    down = STAND.to_3x3() @ Vector((0.0, L.UP[1], -L.UP[0])) * 2.2 * max(tap(f, 38), tap(f, 198))
    return {"cartridge": cartridge_at(f), "power": Pose(x=down.x, y=down.y, z=down.z),
            "stick": Pose(pitch=k * math.sin(2 * math.pi * 3.0 * t), roll=k * math.cos(2 * math.pi * 2.0 * t)),
            "action": Pose(z=-1.6 * max(tap(f, f0) for f0 in (76, 94, 112, 130, 148, 168)))}


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "odyssey2_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    case = top(m) + panels(m) + body(m) + [logo(m)]
    for part in case:
        part.data.transform(SETTLE)
    parts = {"cartridge": cartridge(m), "power": power_key(m)}
    still = []
    for n in range(2):
        pieces = pad(m)
        for name, (part, at) in (("stick", stick(m)), ("action", action(m))):
            if n == 0:
                part.data.transform(pad_at(n).to_3x3().to_4x4())
                parts[name] = (part, pad_at(n) @ at)
            else:
                part.data.transform(Matrix.Translation(at))
                pieces.append(part)
        for part in pieces:
            part.data.transform(pad_at(n))
        still += pieces + lead(m, n)
    everything = case + still
    for part, where in parts.values():
        part.location = where
    resting = [part for name, (part, _) in parts.items() if name != "cartridge"]
    shade(everything + resting, everything + resting, reach=24.0, strength=0.6, rays=56, ground=0.0)
    shade([parts["cartridge"][0]], [], strength=0.0)
    lit(everything + resting + [parts["cartridge"][0]])
    whole = join(everything, "odyssey2")
    finish("odyssey2", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "Odyssey2", shaded=True)


def logo(m):
    """ODYSSEY² MICROPROCESSOR, printed on a sheet lying on the silver."""
    mat, (x0, x1, t0, t1) = m["paint"], L.VIEWS["name"]
    sheet = quads("name", [([L.slope(x, t, ON) for x, t in rect(x0, x1, t0, t1)], (0, 0, 1))], mat)
    return printed(sheet, mat, "name", up_slope)


if __name__ == "__main__":
    main()
