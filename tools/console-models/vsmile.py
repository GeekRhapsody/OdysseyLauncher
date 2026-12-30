"""The console theme's V.Smile system model (godot/themes/console/models/systems/vsmile.glb): VTech's first V.Smile TV Learning System and its
joystick.

Built in Blender from the real one's measurements (vsmile_layout.py: its photographs' cameras solved with its shape). The body is rings of its
wavy plan, tucked in at its foot and rounded over at its top (layout.inset), cut for the pocket, the finger's dish behind it and the two sockets;
the blue panel is a sheet laid on its front, folding back under the pocket; the smoked lid is a sheet over the back of its top (relief.Sheet),
folding down behind; the feet are domes on egg-shaped soles. The joystick's pad is a silver plate with a blue shoulder falling to its outline and
an orange shell under it, its base a rippled dome with a neck to the pad. The shade in the hollows is baked into the vertex colours
(relief.shade). Its lights are the real one's: ON's, green, and the four coloured buttons'.

A node tree (card.finish()): the root holding the set; the set holding the Smartridge (home in its slot, shrunk to nothing), the slot's flap, ON,
OFF, ON's lit dome (shrunk to nothing), and the joystick's stick, ENTER, its four coloured buttons and their lit domes (shrunk to nothing).

The `focused` clip (9 s, looping) plays a game: the Smartridge (a made-up game) appears over the pocket, turns once to show its label and drops in
through the flap; ON is pressed and lights; ENTER, then the stick is played while the coloured buttons light and are pressed in turn, ENTER again;
OFF puts the light out, and the Smartridge rises out and goes.

Three materials (case, lid, cord) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/vsmile_print.py artifacts/made-up-games artifacts/vsmile
    blender -b --factory-startup --python tools/console-models/vsmile.py -- artifacts/vsmile godot/themes/console/models/systems/vsmile.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plugs  # noqa: E402
import vsmile_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from colecovision import diced, paced, spread, tap, tube  # noqa: E402
from mega_drive_cartridge import boolean, box, join, material  # noqa: E402
from relief import Sheet, inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.42, lid=0.16, cord=0.5)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
P = L.PAD
ON = 0.12                                                  # how far a lit dome stands over the dark one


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


def cut(obj, cutter, tone, mat):
    """Cuts a hole; the faces it leaves take a tone."""
    mark = bpy.data.materials.get("cut") or material("cut", "#FF00FF", 0.5)
    cutter.data.materials.clear()
    cutter.data.materials.append(mark)
    boolean(obj, cutter)
    paint(obj, mat, ATLAS.swatch(tone), lambda c, n, name: name == "cut")
    obj.data.materials.pop(index=obj.data.materials.find("cut"))
    return obj


def moved(obj, at, turn=None):
    obj.data.transform(Matrix.Translation(at) @ (turn or Matrix.Identity(4)))
    return obj


def from_front(co):
    return co.x, co.z


def from_above(co):
    return co.x, co.y


# ---- The console -----------------------------------------------------------------------------------------------------------------------

def on_front(x):
    """The place on the widest outline's front at x, with its outward normal."""
    loop = L.outline()
    out = L.normals(loop)
    front = sorted((p[0], p[1], n[0], n[1]) for p, n in zip(loop, out) if n[1] < -0.05 and p[1] < 60.0)
    for a, b in zip(front, front[1:]):
        if a[0] <= x <= b[0]:
            t = (x - a[0]) / (b[0] - a[0])
            return [u + (v - u) * t for u, v in zip(a[1:], b[1:])]
    raise ValueError(x)


def fold(x, out=0.0):
    """The section under the pocket at x: from the wall back over the fold to where the panel ends, out standing out of it."""
    y0, y1, low, high = L.front_y(x), L.fold_y(x), L.POCKET["fold"], L.POCKET["edge"]
    return [(y0 + (y1 - y0) * (1 - math.cos(a)) - out * math.cos(a), low + (high - low) * math.sin(a) + out * math.sin(a))
            for a in [math.radians(84.0) * k / 6 for k in range(7)]]


def pocket(m):
    """What the pocket cuts away, as sections across it: over the panel's fold, up the orange lip to the flap, back to its wall."""
    p, sections = L.POCKET, []
    for k in range(29):
        x = p["x"] * (1 - k / 14)
        y, z = fold(x)[-1]
        lip = [(y + (p["lip"] - y) * (1 - math.cos(a)), z + (p["floor"] - z) * math.sin(a)) for a in [math.radians(18.0 * j) for j in range(1, 6)]]
        around = [(p["back"], p["floor"]), (p["back"], 112.0), (-12.0, 112.0), (-12.0, p["fold"])]
        sections.append([(x, y, z) for y, z in fold(x) + lip + around])
    return solid("pocket", sections, m["case"])


def ball(spec, m):
    """The lower part of a ball, closed, to cut a finger's dish with."""
    r, turns = spec["r"], [math.radians(5.0 * k) for k in range(1, 21)]
    obj = lathe("dish", [(r * math.sin(a), -r * math.cos(a)) for a in turns] + [(0.0, r * 0.3)], m["case"], 64)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return moved(obj, spec["at"])


def body(m):
    heights = [L.BOTTOM, 17.2, 20.0, 25.0, 33.0, L.SEAM - 0.8, L.SEAM + 0.8, 64.0]
    heights += [L.SHOULDER + L.ROUND * math.sin(math.radians(11.25 * k)) for k in range(9)]
    part = tint(solid("vsmile", [[(x, y, z) for x, y in L.outline(L.inset(z))] for z in heights], m["case"]), m["case"], "orange")
    paint(part, m["case"], ATLAS.swatch("line"), lambda c, n, kind: abs(c.z - L.SEAM) < 0.5)
    f, wide = L.FLAP, L.FLAP["x"] + 0.3
    cut(part, pocket(m), "orange", m["case"])
    cut(part, ball(L.SCOOP, m), "orange", m["case"])
    cut(part, box("well", -wide, wide, f["y"][0] - 0.3, L.POCKET["back"] - 0.01, f["well"], 70.0, m["case"]), "well", m["case"])
    cut(part, ball(L.DISH, m), "floor", m["case"])
    cut(part, solid("ports", [[(x, y, z) for x, z in ports_line(0.05)] for y in (-20.0, socket_y())], m["case"]), "port", m["case"])
    return diced(part, xs=spread(-90.0, 90.0, 30.0), ys=spread(30.0, 200.0, 28.0))      # corners enough on its flat top to hold the shade


def socket_y():
    """How far back the sockets' recess goes."""
    return L.front_y(L.PORTS["recess"][0]) + L.PORTS["depth"]


def ports_line(d=0.0, n=44):
    """The sockets' recess, (x, z) anticlockwise from the front, d wider."""
    shape, (x, z) = L.ports_shape(), L.PORTS["recess"][:2]
    return [(x + (r + d) * math.cos(a), z + (r + d) * math.sin(a)) for a in [2 * math.pi * k / n for k in range(n)] for r in (L.reach(shape, a),)]


def wall(x, z, out):
    """A place out proud of the front wall."""
    y, nx, ny = on_front(x)
    d = L.inset(z) - out
    return x - nx * d, y - ny * d, z


def panel_end(m, way):
    """The panel beside the pocket, way 1 its right end: a sheet over the front wall, its corners rounded, its edges turned in."""
    q, half = L.PANEL, L.POCKET["x"]
    line = [(half, q["low"]), *((half + (q["x"] - q["r"][0] - half) * k / 12, q["low"]) for k in range(1, 12))]
    for r, z, first in ((q["r"][0], q["low"] + q["r"][0], -90.0), (q["r"][1], q["high"] - q["r"][1], 0.0)):
        line += [(q["x"] - r + r * math.cos(a), z + r * math.sin(a)) for a in [math.radians(first + 90.0 * k / 6) for k in range(7)]]
    line[-7:-7] = [(q["x"], q["low"] + q["r"][0] + (q["high"] - q["r"][1] - q["low"] - q["r"][0]) * k / 9) for k in range(1, 9)]
    line += [(q["x"] - q["r"][1] - (q["x"] - q["r"][1] - half) * k / 12, q["high"]) for k in range(1, 13)]
    line += [(half, q["high"] - (q["high"] - q["low"]) * k / 10) for k in range(1, 10)]
    border = line if way > 0 else [(-x, z) for x, z in reversed(line)]
    hole = ports_line() if way < 0 else []
    sheet, flat = Sheet(), lambda x, z: q["out"]
    sheet.line(border, flat, closed=True)
    if hole:
        sheet.line(hole, flat, closed=True)
    keep = lambda x, z: inside(border, x, z) and not (hole and inside(hole, x, z))
    sheet.fill(keep, flat, 5.5)
    out = [sheet.build("panel", keep, m["case"], wall)]
    out.append(strip("panel", [[wall(x, z, -0.8) for x, z in border], [wall(x, z, q["out"]) for x, z in border]], m["case"], closed=True))
    if hole:
        rim = strip("panel", [[wall(x, z, q["out"]) for x, z in hole], [wall(x, z, -2.0) for x, z in hole]], m["case"], closed=True)
        out.append(rim)
    beside = [(way * half, z) for z in (q["high"], 72.0, 65.0, 58.0, 52.0)]     # its thickness, showing in the pocket's side
    rows = [[wall(x, z, d) for x, z in beside] for d in (q["out"], -1.6)]
    out.append(strip("panel", rows if way > 0 else rows[::-1], m["case"]))
    return [printed(part, m["case"], "front", from_front) for part in out]


def panel(m):
    """The blue panel, laid on the front: two ends up to the shoulder, the middle folding back under the pocket."""
    half, n = L.POCKET["x"], 32

    def column(x):
        low, high = L.PANEL["low"], L.POCKET["fold"]
        up = [wall(x, low, -0.8)] + [wall(x, low + (high - low) * t, L.PANEL["out"]) for t in (0.0, 0.08, 0.2, 0.35, 0.5, 0.65, 0.8, 0.92, 1.0)]
        up += [(x, y, z) for y, z in fold(x, L.PANEL["out"])[1:]]
        y, z = up[-1][1:]
        return up + [(x, y + 0.6, z - 1.4)]
    rows = [column(half * (2 * k / n - 1)) for k in range(n + 1)]
    middle = printed(strip("panel", [list(r) for r in zip(*rows)], m["case"]), m["case"], "front", from_front)
    return join([middle, *panel_end(m, -1), *panel_end(m, 1)], "panel")


def bezel(m):
    """The silver surround of ON and OFF: two rings run together."""
    (sx, sz), (mx, mz) = L.SUN["at"], L.MOON["at"]
    cx, cz = (sx + mx) / 2, (sz + mz) / 2
    shape = L.merged([L.round_at(sx - cx, sz - cz, L.SUN["bezel"]), L.round_at(mx - cx, mz - cz, L.MOON["bezel"])], 9.0)
    n = 72
    line = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n), L.reach(shape, 2 * math.pi * k / n)) for k in range(n)]
    rings = [[(cx + c * (r - d), y, cz + s * (r - d)) for c, s, r in line] for y, d in ((17.0, 0.0), (10.9, 0.0), (10.1, 0.4), (9.7, 1.4), (9.7, 2.2))]
    part = tint(solid("bezel", [list(reversed(r)) for r in rings], m["case"]), m["case"], "silver")
    return smoothed(part, 50.0)


def dome(m, name, spec, high, more=0.0, region=None):
    """ON's or OFF's dome, its middle on the bezel's face at its origin."""
    r = spec["r"] + more
    part = lathe(name, [(r + 0.6, -0.4), (r + 0.3, 0.1 + more), (r, 0.6 + more)] + [(r * math.cos(math.radians(a)), 0.6 + more + high * math.sin(math.radians(a))) for a in (20, 40, 60, 78)] + [(0.0, 0.6 + more + high)], m["case"], 32)
    part.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    x, z = spec["at"]
    if region is None:
        printed(part, m["case"], "front", lambda co: (co.x + x, co.z + z))
    else:
        printed(part, m["case"], "lit", lambda co: (region + 11.6 * co.x / r, 12.0 + 11.6 * co.z / r))
    return smoothed(part, 60.0), Vector((x, 9.7, z))


def lid(m):
    """The smoked lid, a sheet over the back of the top, folding down behind; notched at its front for a finger."""
    q, r = L.LID, L.ROUND
    loop = sorted(p for p in L.outline() if p[1] > 150.0)

    def back(x):
        for a, b in zip(loop, loop[1:]):
            if a[0] <= x <= b[0]:
                return a[1] + (b[1] - a[1]) * (x - a[0]) / max(1e-6, b[0] - a[0])
        return loop[0][1]
    far = {}

    def flat(x):
        if x not in far:
            far[x] = back(x) - r
        return far[x]
    bent = r * math.radians(q["fall"])

    def place(x, s, h):
        """s along the top from its front, on over the back's round."""
        y = flat(x)
        if s <= y:
            return x, s, L.TOP + h
        a = (s - y) / r
        return x, y + (r + h) * math.sin(a), L.TOP - r + (r + h) * math.cos(a)

    half, deep = q["notch"]
    corner = [(q["x"] - q["r"] * (1 - math.cos(a)), q["front"] + q["r"] * (1 - math.sin(a))) for a in [math.pi / 2 * k / 6 for k in range(7)]]
    front = [(half * (1 - k / 8), q["front"] + deep * math.sin(math.pi * k / 16) ** 0.8) for k in range(17)]
    side = [(q["x"], q["front"] + q["r"] + (flat(q["x"]) + bent - q["front"] - q["r"]) * k / 12) for k in range(1, 12)]
    end = [(x, flat(x) + bent) for x in [q["x"] * (1 - k / 20) for k in range(41)]]
    rim = list(reversed(side)) + corner + front + [(-x, y) for x, y in reversed(corner)] + [(-x, y) for x, y in side]
    rim += list(reversed(end))
    sheet = Sheet()
    inner = [(x * (1 - 1 / 90.0), y + (150.0 - y) / 60.0) for x, y in rim]
    sheet.line(inner, lambda x, y: q["out"], closed=True)
    sheet.fill(lambda x, y: inside(inner, x, y), lambda x, y: q["out"], 7.0)
    face = sheet.build("lid", lambda x, y: inside(inner, x, y), m["lid"], place)
    wall = strip("rim", [[place(x, y, h) for x, y in line] for line, h in ((rim, -0.4), (rim, q["out"] - 0.5), (inner, q["out"]))], m["lid"], closed=True)
    for part in (face, wall):
        printed(part, m["lid"], "lid", lambda co: (co.x, co.y if co.z > L.TOP - 0.6 else 205.0 + (L.TOP - co.z)))
    return smoothed(join([face, wall], "lid"), 40.0)


def restart(m):
    x, y = L.RESTART["at"]
    r, h = L.RESTART["r"], L.RESTART["height"]
    part = tint(lathe("restart", [(r + 0.5, -0.4), (r + 0.4, 0.15), (r, 0.2), (r, h - 1.2), (r - 0.5, h - 0.5), (r - 1.6, h - 0.1), (0.0, h + 0.3)], m["case"], 36), m["case"], "restart")
    paint(part, m["case"], ATLAS.swatch("line"), lambda c, n, kind: c.z < 0.18)
    return smoothed(moved(part, (x, y, L.TOP)), 50.0)


def word(m):
    """RESTART, printed on the top over its button."""
    x0, x1, y0, y1 = L.VIEWS["top"]
    return printed(strip("word", [[(x0, y, L.TOP + ON), (x1, y, L.TOP + ON)] for y in (y0, y1)], m["case"]), m["case"], "top", from_above)


def feet(m):
    """Domes on egg-shaped soles, their big ends out at the corners."""
    q, out = L.FEET, []
    for x, y in q["at"]:
        turn = math.atan2(y - 117.0, x)
        rows = []
        for z, k in ((0.0, 0.86), (0.8, 0.95), (2.4, 1.0), (4.6, 0.985), (7.5, 0.93), (11.0, 0.82), (14.0, 0.7), (q["height"], 0.58)):
            row = []
            for j in range(30):
                a = 2 * math.pi * j / 30
                u, v = q["long"] * math.cos(a), q["wide"] * math.sin(a) * (1 + 0.13 * math.cos(a))
                row.append((x + k * (u * math.cos(turn) - v * math.sin(turn)), y + k * (u * math.sin(turn) + v * math.cos(turn)), z))
            rows.append(row)
        out.append(smoothed(tint(solid("foot", rows, m["case"]), m["case"], "blue"), 50.0))
    return out


def sockets(m):
    out = []
    for x in L.PORTS["x"]:
        r = L.PORTS["socket"]
        ring = tint(lathe("socket", [(r + 0.9, -0.2), (r + 0.9, 1.6), (r, 1.6), (r - 0.4, 0.4), (0.0, 0.4)], m["case"], 28), m["case"], "metal")
        paint(ring, m["case"], ATLAS.swatch("dark"), lambda c, n, kind: c.z < 0.8 and math.hypot(c.x, c.y) < r)
        ring.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        out.append(smoothed(moved(ring, (x, socket_y(), L.PORTS["z"])), 40.0))
    return out


def flap(m):
    """The slot's flap, its front edge its hinge and origin."""
    f = L.FLAP
    part = tint(box("flap", -f["x"], f["x"], 0.0, f["y"][1] - f["y"][0], -f["thick"], 0.0, m["case"]), m["case"], "orange")
    lean = Matrix.Rotation(math.atan2(L.POCKET["floor"] - f["front"], f["y"][1] - f["y"][0]), 4, "X")
    part.data.transform(lean)
    return part, Vector((0.0, f["y"][0], f["front"]))


def smartridge(m):
    """The Smartridge, standing, its face to the front, its body's foot at its origin."""
    q = L.CART
    w, t, h = q["size"]
    half, r = w / 2, q["r"]

    def crest(x):
        """Its top edge: three crests, its ends rounding down."""
        y = h - q["dip"] * (0.5 - 0.5 * math.cos(2 * math.pi * x / 26.6))
        over = max(0.0, abs(x) - (half - r))
        return y - (r - math.sqrt(max(0.0, r * r - over * over)))
    xs = [half * math.sin(math.pi / 2 * (1 - k / 22)) for k in range(45)]

    def ring(d, y):
        top = [((half - d) * x / half, y, crest(x) - d) for x in xs]
        return [(-(half - d), y, d * 0.4), (half - d, y, d * 0.4)] + top
    part = tint(solid("smartridge", [ring(d, y) for y, d in ((-t / 2, 2.2), (-t / 2 + 0.35, 1.1), (-t / 2 + 1.2, 0.3), (-t / 2 + 2.4, 0.0), (t / 2 - 2.4, 0.0), (t / 2 - 1.2, 0.3), (t / 2 - 0.35, 1.1), (t / 2, 2.2))], m["case"]), m["case"], "cart")
    printed(part, m["case"], "cart", from_front, lambda c, n, kind: n.y < -0.9)
    a, b, c = q["tongue"]
    tongue = tint(box("tongue", -a / 2, a / 2, 1.0 - b / 2, 1.0 + b / 2, -c, 0.5, m["case"]), m["case"], "cart")
    return smoothed(join([part, tongue], "smartridge"), 40.0), Vector(q["at"])


# ---- The joystick ----------------------------------------------------------------------------------------------------------------------

def ringed(name, line, levels, m, tone):
    """A wall round a shape: line its furthest edge at even angles, levels (how far in, height)."""
    n = len(line)
    return tint(strip(name, [[((r - d) * math.cos(2 * math.pi * k / n), (r - d) * math.sin(2 * math.pi * k / n), z) for k, r in enumerate(line)] for d, z in levels], m["case"], closed=True), m["case"], tone)


def pad(m):
    """The pad: the orange shell, the blue shoulder from the outline up to the plate, the plate with ENTER's ring."""
    n = 120
    out, plate = L.pad_lines(n)
    top, side = P["top"] - 1.0, P["side"]
    shell = ringed("shell", out, ((6.0, 0.0), (2.4, 0.6), (1.4, 3.0), (1.0, P["seam"])), m, "orange")
    rows = [[r - d for r in out] for d in (1.0, 0.2, 0.0)]
    heights = [[P["seam"]] * n, [P["seam"] + 0.8] * n, [side] * n]
    for t in (0.06, 0.18, 0.34, 0.54, 0.76, 1.0):
        rows.append([a + (b - a) * t for a, b in zip(out, plate)])
        heights.append([side + (top - side) * math.sqrt(1 - (1 - t) ** 2)] * n)
    rows.append([b - 0.5 for b in plate])
    heights.append([top + 0.7] * n)
    rows.append([46.6] * n)
    heights.append([top + 0.7] * n)
    points = [[(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k, (r, z) in enumerate(zip(row, level))] for row, level in zip(rows, heights)]
    face = printed(strip("face", points, m["case"], closed=True), m["case"], "pad", from_above)
    ring = printed(lathe("ring", [(46.7, top + 0.6), (46.2, top + 1.5), (45.0, top + 2.0), (39.6, top + 2.0), (38.0, top + 1.4), (37.4, top - 0.6), (0.0, top - 0.6)], m["case"], 56), m["case"], "pad", from_above)
    return [smoothed(shell, 50.0), smoothed(face, 45.0), smoothed(ring, 35.0)]


def enter(m):
    r, top = P["enter"], P["top"]
    part = lathe("enter", [(r, -2.2), (r, 0.2), (r - 0.6, 1.0)] + [(r * k, 1.0 + 3.4 * (1 - k * k)) for k in (0.9, 0.75, 0.55, 0.3)] + [(0.0, 4.4)], m["case"], 48)
    printed(part, m["case"], "pad", from_above)
    return smoothed(part, 50.0), Vector((0.0, 0.0, top))


def button(m, name, k, lit=False):
    """A coloured button's dome, its middle on the plate at its origin; lit, a brighter one over it."""
    x, y, _ = P["toes"][k]
    r, more = P["button"] + (ON if lit else 0.0), ON if lit else 0.0
    part = lathe(name, [(r, -1.5), (r, 0.8 + more)] + [(r * math.cos(math.radians(a)), 0.8 + more + 5.0 * math.sin(math.radians(a))) for a in (18, 36, 54, 72)] + [(0.0, 5.8 + more)], m["case"], 28)
    printed(part, m["case"], "lit" if lit else "pad", (lambda co: (36.0 + 24.0 * k + 11.0 * co.x / r, 12.0 + 11.0 * co.y / r)) if lit else (lambda co: (co.x + x, co.y + y)))
    return smoothed(part, 60.0), Vector((x, y, P["top"] - 0.3))


def base(m):
    """The joystick's base in its own frame, its hole the origin, the pad down x from it: a rippled dome, its neck running into the pad."""
    s, n = L.STICK, 72
    away = s["away"]
    line = [min(r, to_pad(2 * math.pi * k / n, away, P["r"] - 4.0)) for k, r in enumerate(L.polar(L.merged([L.round_at(0.0, 0.0, s["r"]), L.bar(away - 58.0, s["neck"])], 15.0), n))]
    shell = ringed("base", line, ((5.0, 0.0), (2.0, 0.4), (0.6, 2.4), (0.0, 6.0), (0.0, s["seam"] - 0.8), (0.0, s["seam"] + 0.8), (0.0, s["side"])), m, "orange")
    paint(shell, m["case"], ATLAS.swatch("line"), lambda c, nrm, kind: abs(c.z - s["seam"]) < 0.5)

    def height(r, d):
        dome_ = s["top"] - 9.0 * ((r - s["hole"]) / 40.0) ** 1.6 if r > s["hole"] else s["top"]
        ripple = s["ripple"] * math.cos(2 * math.pi * (r - s["hole"] - 3.0) / 9.6) * smooth(min(1.0, max(0.0, d - 5.0) / 10.0))
        t = min(1.0, d / 17.0)
        return s["side"] + (max(dome_, 28.0) + ripple - s["side"]) * math.sqrt(1 - (1 - t) ** 2)
    rows = []
    for t in (0.0, 0.012, 0.04, 0.09, 0.16, 0.24, 0.32, 0.39, 0.46, 0.53, 0.6, 0.67, 0.74, 0.81, 0.88, 0.95, 1.0):
        row = []
        for k, out in enumerate(line):
            a, r = 2 * math.pi * k / n, out + (s["hole"] - out) * t
            row.append((r * math.cos(a), r * math.sin(a), height(r, out - r)))
        rows.append(row)
    hole = s["hole"]
    rows.append([(hole * math.cos(2 * math.pi * k / n), hole * math.sin(2 * math.pi * k / n), s["top"] - 6.0) for k in range(n)])
    face = tint(strip("base", rows, m["case"], closed=True), m["case"], "orange")
    seat = tint(lathe("seat", [(hole, s["top"] - 5.0), (hole - 1.0, s["top"] - 3.4), (6.0, s["top"] - 1.2), (0.0, s["top"] - 0.6)], m["case"], 28), m["case"], "ball")
    return [smoothed(shell, 50.0), smoothed(face, 50.0), smoothed(seat, 50.0)]


def to_pad(a, away, r):
    """How far along an angle from the base's middle the pad's round is, r its radius."""
    b = away * math.cos(a)
    disc = r * r - (away * math.sin(a)) ** 2
    return b - math.sqrt(disc) if disc > 0 and b > 0 else 1e9


def stick(m):
    s = L.STICK
    a, b = s["ball"]
    r, up = s["shaft"], s["middle"] - s["top"]
    shaft = lathe("stick", [(r + 1.6, -3.0), (r + 1.2, 0.5), (r, 4.0), (r, up - b * 0.9)], m["case"], 22)
    ball = lathe("ball", [(a * math.sin(math.radians(t)), up - b * math.cos(math.radians(t))) for t in range(14, 180, 12)] + [(0.0, up + b)], m["case"], 32)
    return smoothed(tint(join([shaft, ball], "stick"), m["case"], "ball"), 60.0)


def cord(m, frame):
    """The joystick's cord: out of the pad's top between its middle buttons, to PLAYER 1."""
    x = L.PORTS["x"][0]
    paint_all = lambda o: tint(o, m["cord"], "cord")
    nose = plugs.along("nose", [(-7.0, plugs.circle(4.4)), (0.0, plugs.circle(4.4))], None)
    grip = plugs.along("plug", [(-1.0, plugs.rect(13.0, 13.0, 3.0)), (0.0, plugs.rect(14.0, 14.0, 3.0)), (17.0, plugs.rect(14.0, 13.0, 3.0)), (20.0, plugs.rect(10.0, 9.5, 3.0))], None)
    relief, end = plugs.ribbed("relief", 19.5, [(6.0, 4.4), (6.0, 3.6), (0.0, 2.3)], None)
    parts, leave, way = plugs.place([(paint_all, nose), (paint_all, grip), (paint_all, relief)], end, m["cord"], Vector((x, socket_y() - 2.0, L.PORTS["z"])), (0.0, -1.0, -0.12))
    start, out = frame @ Vector((0.0, 79.0, 24.0)), frame.to_3x3() @ Vector((0.0, 1.0, -0.1))
    foot, grom_end = plugs.grommet(paint_all, r=4.2)
    more, first, ahead = plugs.place(foot, grom_end, m["cord"], start, out)
    path = [first, first + ahead * 5.0, *(Vector(p) for p in L.CORD), leave + way * 4.0, leave]
    wire = tube("cord", paced(path, 4.0) + [leave], 2.1, 9, m["cord"])
    return [smoothed(part, 55.0) for part in parts + more] + [tint(wire, m["cord"], "cord")]


def lit(objects):
    """Bakes a little of the way each part faces over its shade: what looks up keeps its colour, what looks aside or down loses some, or the
    bright plastic burns out to one flat orange."""
    for obj in objects:
        layer = obj.data.color_attributes["Shade"]
        for corner, normal in zip(layer.data, obj.data.corner_normals):
            up = 0.5 + 0.5 * normal.vector.z
            corner.color = (*(corner.color[0] * (0.74 + 0.26 * up ** 1.3),) * 3, 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------------

ABOVE = 64.0                 # how far over its seat the Smartridge waits
TONES = [tone for _, _, tone in L.PAD["toes"]]
TURNS = ("red", "green", "yellow", "blue", "red", "yellow")          # the buttons that light, in turn


def smartridge_at(f):
    if f < 6 or f >= 252:
        return Pose(scale=HIDDEN)
    if f < 16:
        return Pose(z=ABOVE, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 15)))
    if f < 32:
        return Pose(z=ABOVE + 6.0 * math.sin(math.pi * phase(f, 16, 32)), spin=360.0 * smooth(phase(f, 16, 32)))
    if f < 44:
        return Pose(z=ABOVE * (1 - ease_in(phase(f, 32, 44))))
    if f < 226:
        return Pose(z=1.2 * math.exp(-(f - 44) / 3.0) * abs(math.sin(math.pi * (f - 44) / 5.0)))
    if f < 241:
        return Pose(z=ABOVE * ease_out(phase(f, 226, 241)))
    return Pose(z=ABOVE, scale=max(HIDDEN, 1 - ease_in(phase(f, 241, 251))))


def flap_at(over):
    """The flap, pushed down by the Smartridge's tongue as it comes over its seat: it swings down and drops off the slot's edge."""
    down = smooth(min(1.0, max(0.0, (L.CART["tongue"][2] + 3.0 - over) / 9.0)))
    return Pose(y=1.5 * down, z=-2.4 * down, pitch=-80.0 * down)


def timeline(f):
    poses = {"smartridge": smartridge_at(f)}
    poses["flap"] = flap_at(poses["smartridge"].offset.z) if 32 <= f < 241 else Pose()
    on = tap(f, 52, 3)
    lit = 55 <= f < 214
    poses["on"] = Pose(y=1.3 * on)
    poses["on_lit"] = Pose(y=1.3 * on, scale=1.0 if lit else HIDDEN)
    poses["off"] = Pose(y=1.3 * tap(f, 211, 3))
    poses["enter"] = Pose(z=-1.8 * max(tap(f, 66, 3), tap(f, 194, 3)))
    t = phase(f, 78, 190)
    swell = math.sin(math.pi * t) ** 0.6 if 0 < t < 1 else 0.0
    poses["stick"] = Pose(pitch=9.0 * math.sin(2 * math.pi * 3 * t) * swell, roll=10.0 * math.sin(2 * math.pi * 2 * t + 0.8) * swell)
    down, lamps = dict.fromkeys(TONES, 0.0), dict.fromkeys(TONES, False)
    for k, tone in enumerate(TURNS):
        start = 80 + 18 * k
        lamps[tone] = lamps[tone] or start <= f < start + 15
        down[tone] = max(down[tone], tap(f, start + 6, 2))
    for tone in TONES:
        poses[tone] = Pose(z=-1.6 * down[tone])
        poses[tone + "_lit"] = Pose(z=-1.6 * down[tone], scale=1.0 if lamps[tone] else HIDDEN)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    atlas = bpy.data.images.load(os.path.join(images, "vsmile_print.png"))
    m = materials(dict(case="#FFFFFF", lid="#FFFFFF", cord="#FFFFFF"), ROUGHNESS, dict(case=atlas, lid=atlas, cord=atlas))

    (px, py), swing = L.SET["at"], math.radians(L.SET["swing"])
    frame = Matrix.Translation((px, py, 0.0)) @ Matrix.Rotation(math.radians(L.SET["turn"]), 4, "Z")
    side = frame @ Matrix.Translation((L.STICK["away"] * math.cos(swing), L.STICK["away"] * math.sin(swing), 0.0)) @ Matrix.Rotation(swing + math.pi, 4, "Z")
    still = [smoothed(body(m), 32.0), smoothed(panel(m), 45.0), bezel(m), lid(m), restart(m), word(m), *feet(m), *sockets(m), *cord(m, frame)]
    for part in pad(m):
        part.data.transform(frame)
        still.append(part)
    for part in base(m):
        part.data.transform(side)
        still.append(part)
    parts = {"smartridge": smartridge(m), "flap": flap(m), "on": dome(m, "on", L.SUN, 3.4), "off": dome(m, "off", L.MOON, 2.6), "on_lit": dome(m, "on_lit", L.SUN, 3.4, ON, 12.0)}
    turn = frame.to_3x3().to_4x4()
    free = {"enter": enter(m), "stick": (stick(m), frame.inverted() @ (side @ Vector((0.0, 0.0, L.STICK["top"]))))}
    for k, tone in enumerate(TONES):
        free[tone] = button(m, tone, k)
        free[tone + "_lit"] = button(m, tone + "_lit", k, True)
    for name, (part, at) in free.items():
        part.data.transform(turn)
        parts[name] = (part, frame @ at)
    for part, at in parts.values():
        part.location = at
    apart = [name for name in parts if name == "smartridge" or name.endswith("_lit")]
    seated = [part for name, (part, _) in parts.items() if name not in apart]
    shade(still + seated, still + seated, reach=34.0, strength=0.7, rays=64, ground=0.0)
    shade([parts[name][0] for name in apart], [], strength=0.0)
    lit(still + [part for name, (part, _) in parts.items() if not name.endswith("_lit")])
    finish("vsmile", join(still, "vsmile"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "V.Smile", shaded=True)


if __name__ == "__main__":
    main()
