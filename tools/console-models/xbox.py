"""The console theme's Xbox system model (godot/themes/console/models/systems/xbox.glb): the original Xbox and its
Controller S.

Built in Blender from xbox_layout.py's measurements, whose docstring says what the shapes are and how they were measured. The lid
is one crowned sheet cut to the X, its edge rounded, its walls running down as the front's, the back's and the notches' (one
outline, wall()); the jewel stands in its dish. The blocks in the two notches, the wedges with their ribs, which run over the top
and down the sides, the ports, the two buttons, the back's louvres and the base are parts on it. The controller is xbox_pad.py's.
The printing is two textures, drawn by xbox_print.py.

It's black on a dark grid and stays black: its X shows in its edges, its gaps and its gloss, as in a studio photograph. The
launcher draws no reflections, so the light a studio's lamps would leave on it, seen as the card shows it, is in its vertex
colours (mega_drive.lit(), with xbox_layout.LAMPS) and its printing, with the shade in its hollows (relief.shade).

A node tree (card.finish()): the root (the turn to a three-quarter view, xbox_layout.YAW and PITCH; then the model spec's fit)
holding the set; the set holding power and eject, eject's lit ring, the jewel's light (rings of it that appear one after another) and the
light it throws on its dish, and the controller's sticks, d-pad, A, B, X and Y. What isn't lit is shrunk to nothing.

The `focused` clip (10 s, looping): power goes in, eject's ring lights green, and the light spreads over the jewel from its
middle; the game is played on the controller, the jewel's light swelling with each press; power again, and the light draws back.

Four materials (satin, gloss; pad, pad_gloss) and two 1024² textures, within the system model budget. Run from the repo root:

    python tools/console-models/xbox_print.py artifacts/xbox
    blender -b --factory-startup --python tools/console-models/xbox.py -- artifacts/xbox godot/themes/console/models/systems/xbox.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xbox_layout as L  # noqa: E402
import xbox_pad  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials  # noqa: E402
from clip import HIDDEN, Pose, phase, smooth  # noqa: E402
from mega_drive import finished, lit, stadium  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

ROUGHNESS = dict(satin=0.5, gloss=0.24, pad=0.45, pad_gloss=0.2)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
X0, X1, Z0, Z1 = L.FRONT_VIEW
FRONT_UV, BACK_UV = (ATLAS.uv(name, X1 - X0, Z1 - Z0) for name in ("front", "back"))
OUTLINE = L.lid()
PORTED = (37.0, 119.0)                                     # the part of a wing's front its two ports are cut in, |x|
STEEP = 4.0                                                # how much more the crown's light turns than the crown does


def everywhere(c, n, kind):
    return True


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def front_print(obj, m, keep=lambda c, n, kind: n.y < -0.9):
    paint(obj, m["satin"], lambda co: FRONT_UV(co.x - X0, Z1 - co.z), keep)
    return obj


def back_print(obj, m, keep=lambda c, n, kind: n.y > 0.9):
    paint(obj, m["satin"], lambda co: BACK_UV(X1 - co.x, Z1 - co.z), keep)
    return obj


def circle(r, count):
    return [(r * math.cos(2 * math.pi * k / count), r * math.sin(2 * math.pi * k / count)) for k in range(count)]


# ---- The lid ----------------------------------------------------------------------------------------------------------

def crowned(obj):
    """Turns the lid's normals as a steeper crown's, so that the light runs across it as it does over satin plastic."""
    _, across, back = L.CROWN
    normals = []
    for loop in obj.data.loops:
        x, y, _ = obj.data.vertices[loop.vertex_index].co
        normals.append(Vector((2 * across * STEEP * x, 2 * back * STEEP * y, 1.0)).normalized())
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.normals_split_custom_set(normals)
    return obj


def lid(m):
    """The lid's top, its rounded edge, and the jewel's dish."""
    inner, hole = inset(OUTLINE, L.EDGE), circle(L.DISH[0][0], 72)

    def keep(x, y):
        return inside(inner, x, y) and not inside(hole, x, y)
    sheet = CutSheet()
    sheet.cut([(inner, True), (hole, True)], L.crown)
    sheet.fill(keep, L.crown, 13.0, clear=0.5)
    top = tint(sheet.build("lid", keep, m["satin"]), m["satin"], "body")
    rows = [[(x, y, L.crown(x, y) - down) for x, y in (inset(OUTLINE, d) if d else OUTLINE)] for d, down in
            ((0.0, L.EDGE), (L.EDGE * 0.29, L.EDGE * 0.29), (L.EDGE, 0.0))]
    edge = tint(strip("edge", rows, m["satin"], closed=True), m["satin"], "body")
    dish = [[(x, y, L.crown(x, y) if z is None else z) for x, y in circle(r, 72)] for r, z in L.DISH] + [[(x, y, 88.4) for x, y in circle(r, 72)] for r in (34.4, 33.0)]
    slope = tint(strip("dish", dish[:-2], m["satin"], closed=True), m["satin"], "body")
    gap = tint(strip("gap", dish[-3:], m["satin"], closed=True), m["satin"], "dark")
    return crowned(top), [finished(edge, 60.0), finished(slope, 50.0), finished(gap)]


def jewel(m):
    """The jewel: a low dome, printed, on its green rim."""
    J = L.JEWEL
    side = tint(lathe("jewel", J["side"], m["gloss"], 72), m["gloss"], "jewel_edge")
    return [finished(side, 60.0), jewel_top(m, "jewel", 0.0)]


def dome(r):
    """The jewel's height at a radius."""
    line = [L.JEWEL["side"][-1]] + L.JEWEL["top"]
    for (ra, za), (rb, zb) in zip(line, line[1:]):
        if r >= rb:
            return za + (zb - za) * (ra - r) / (ra - rb)
    return line[-1][1]


def jewel_top(m, region, over, reach=None):
    """The jewel's printed top, or a ring of it, reach (from, to), over it by `over`."""
    J = L.JEWEL
    r = J["r"]
    low, high = reach or (0.0, J["side"][-1][0])
    radii = [high] + [q for q, _ in J["top"] if low < q < high] + [low]
    top = lathe("jewel_top", [(q, dome(q) + over) for q in radii], m["gloss"], 72)
    uv = ATLAS.uv(region, 2 * r, 2 * r)
    paint(top, m["gloss"], lambda co: uv(co.x + r, r - co.y), everywhere)
    return finished(top, 60.0)


# ---- The walls --------------------------------------------------------------------------------------------------------

def run(first, last):
    """The indices of the outline from the point nearest to first round to the one nearest to last, anticlockwise."""
    near = [min(range(len(OUTLINE)), key=lambda k: math.dist(OUTLINE[k], p)) for p in (first, last)]
    count = (near[1] - near[0]) % len(OUTLINE) + 1
    return [(near[0] + k) % len(OUTLINE) for k in range(count)]


def wall(m, picks, heights, tone="body", keep=lambda row, column: True):
    """The lid's wall along part of its outline: heights, from the foot: (how far in, the height, or None for under the edge)."""
    rows = []
    for d, z in heights:
        ring = inset(OUTLINE, d) if d else OUTLINE
        rows.append([(*ring[k], L.crown(*OUTLINE[k]) - L.EDGE if z is None else z(*OUTLINE[k]) if callable(z) else z) for k in picks])
    return tint(strip("wall", rows, m["satin"], keep=keep), m["satin"], tone)


def wings(m):
    """The front's two halves, its grooves cut in it, and the back's, over the louvres' recess between them."""
    foot, deep = lambda x, y: L.foot(min(abs(x), L.ARM["corner"])), L.GROOVES["deep"]  # noqa: E731
    parts = []
    bottom = [(1.2, foot), (0.35, lambda x, y: foot(x, y) + 0.35), (0.0, lambda x, y: foot(x, y) + 1.2)]
    tip = (155.4, -L.ARM["tip"] + 4.6 * 1.026)
    for side in (-1, 1):
        ends = [(side * 29.0, -120.7), (side * tip[0], tip[1])]
        picks = run(*ends) if side > 0 else run(*ends[::-1])
        stack = list(bottom)
        for a, b in L.GROOVES["wing"]:
            stack += [(0.0, a), (deep, a), (deep, b), (0.0, b)]

        def plain(r, k, picks=picks):                       # but for the grooves, and where the ports are
            xs = [abs(OUTLINE[picks[i]][0]) for i in (k, k + 1)]
            return r not in (3, 4, 5, 7, 8, 9) and not (r == 2 and min(xs) > PORTED[0] - 0.1 and max(xs) < PORTED[1] + 0.1)
        body = wall(m, picks, stack + [(0.0, None)], keep=plain)
        dark = wall(m, picks, stack + [(0.0, None)], "gap", keep=lambda r, k: r in (3, 4, 5, 7, 8, 9))
        parts += [front_print(finished(body), m), finished(dark), ported(m, side)]
        ends = [(side * tip[0], -tip[1]), (side * 29.0, 120.7)]
        picks = run(*ends) if side > 0 else run(*ends[::-1])
        half, top = L.RECESS["half"], L.RECESS["top"]

        def closed(r, k, picks=picks):                      # the recess is open under its top, between its ends
            return r >= 3 or min(abs(OUTLINE[picks[k]][0]), abs(OUTLINE[picks[k + 1]][0])) > half - 0.1
        parts.append(back_print(finished(wall(m, picks, bottom + [(0.0, top), (0.0, None)], keep=closed)), m))
        y = L.face(half)
        x = side * half
        low = foot(half, 0.0)
        reveal = [([(x, y, low), (x, y, top), (x, y - 14.0, top), (x, y - 14.0, low)], (-side, 0, 0))]
        xs = [side * v for v in (31.0, 48.0, 62.0, 77.0, 92.0, 106.0, 119.0)]
        reveal += [([(a, L.face(a), top), (b, L.face(b), top), (b, L.face(b) - 14.0, top), (a, L.face(a) - 14.0, top)], (0, 0, -1)) for a, b in zip(xs, xs[1:])]
        parts.append(tint(quads("reveal", reveal, m["satin"]), m["satin"], "gap"))
    for side in (-1, 1):                                    # the lid's edge over the wedges
        ends = [(side * tip[0], tip[1]), (side * tip[0], -tip[1])]
        picks = run(*ends) if side > 0 else run(*ends[::-1])
        parts.append(finished(wall(m, picks, [(0.0, lambda x, y: L.crown(x, y) - 7.0), (0.0, None)], "wedge")))
    for way in (-1, 1):                                     # and over the blocks
        ends = [(-29.0, way * 120.7), (29.0, way * 120.7)]
        picks = run(*ends) if way < 0 else run(*ends[::-1])
        parts.append(finished(wall(m, picks, [(0.0, lambda x, y: L.crown(x, y) - 7.0), (0.0, None)], "body")))
    return parts


# ---- The blocks in the notches ---------------------------------------------------------------------------------------

def blocks(m):
    """The middle's front, set back between the wings, its grooves and its sunk top; the small one behind."""
    parts = []
    for spec, way in ((L.BLOCK, -1), (L.REAR, 1)):
        half, foot, top, e = spec["half"], spec["foot"], spec["top"], 0.7
        xs = [-half, -half + e] + [half * k / 3 for k in range(-2, 3)] + [half - e, half]
        out = lambda x, spec=spec: spec["y"] - spec["bow"] * x * x  # noqa: E731
        if way > 0:
            xs = xs[::-1]

        def row(d, z):
            return [(x, way * (out(x) - d - (e if abs(x) > half - 0.01 else 0.0)), z) for x in xs]
        rows, dark = [row(0.0, foot)], ()
        if way < 0:
            dark = (1, 2, 3, 5, 6, 7)
            for a, b in L.GROOVES["block"]:
                rows += [row(0.0, a), row(L.GROOVES["deep"], a), row(L.GROOVES["deep"], b), row(0.0, b)]
        rows += [row(0.0, top - e), row(e * 0.3, top - e * 0.3), row(e, top)]
        printed = front_print if way < 0 else back_print
        body = strip("block", rows, m["satin"], keep=lambda r, k: r not in dark)
        parts.append(printed(finished(tint(body, m["satin"], "body"), 40.0), m))
        if dark:
            parts.append(finished(tint(strip("groove", rows, m["satin"], keep=lambda r, k: r in dark), m["satin"], "gap")))
        rim, back = rows[-1], way * 88.0
        roof = quads("roof", [([a, b, (b[0], back, spec["back"]), (a[0], back, spec["back"])], (0, 0, 1)) for a, b in zip(rim, rim[1:])], m["satin"])
        parts.append(finished(tint(roof, m["satin"], "body")))
        sides = [([(x, way * (out(half) - e), foot), (x, way * (out(half) - e), top), (x, back, top), (x, back, foot)], (x, 0, 0)) for x in (-half, half)]
        under = [([(a[0], a[1], foot), (b[0], b[1], foot), (b[0], back, foot), (a[0], back, foot)], (0, 0, -1)) for a, b in zip(rows[0], rows[0][1:])]
        parts.append(tint(quads("block_side", sides + under, m["satin"]), m["satin"], "gap"))
    return parts


# ---- The front's ports and buttons ------------------------------------------------------------------------------------

def port(x):
    """One controller port, standing in the front as the real one is sunk: its rim's shadow, its ledge, its socket."""
    P = L.PORTS
    (w, h), (hw, hh), (kw, kh) = P["size"], P["hole"], P["key"]

    def ring(outline, out):                                 # out: from the front, which bows
        return [(x + a, -L.face(x + a) - out, P["z"] + b) for a, b in outline]
    outer, ledge = stadium(0.0, 0.0, w, h, 8), stadium(0.0, 0.0, w - 2 * P["slope"], h - 2 * P["slope"], 8)
    hole = stadium(0.0, 0.6, hw, hh, 8)
    return outer, ledge, hole, (kw, kh), ring


def ports(m):
    """The four ports. Each is drawn as rings one inside the other: the hollow's wall lit from below, the ledge, the dark socket."""
    parts = []
    for x in L.PORTS["x"]:
        outer, ledge, hole, (kw, kh), ring = port(x)
        deep = L.PORTS["deep"]
        flat = lambda name, a, b, tone: tint(strip(name, [ring(a, -deep), ring(b, -deep)], m["satin"], closed=True), m["satin"], tone)  # noqa: E731
        slope = tint(strip("slope", [ring(outer, 0.0), ring(ledge, -deep)], m["satin"], closed=True), m["satin"], "ring")
        parts += [finished(slope), flat("ledge", ledge, hole, "base")]
        parts.append(tint(strip("socket", [ring(hole, -deep), ring(hole, -deep - 8.0)], m["satin"], closed=True), m["satin"], "gap"))
        parts.append(tint(quads("floor", [(ring(hole, -deep - 7.5), (0, -1, 0))], m["satin"]), m["satin"], "dark"))
        for side in (-1, 1):                                # the keys at its two ends
            a, b = side * (hw_of(hole) - 2.4), side * kw / 2
            shape = [(a, 0.6 - kh / 2), (b, 0.6 - kh / 2), (b, 0.6 + kh / 2), (a, 0.6 + kh / 2)]
            parts.append(tint(quads("key", [(ring(shape, -deep + 0.06), (0, -1, 0))], m["satin"]), m["satin"], "dark"))
        tongue = [(-6.4, -0.4), (6.4, -0.4), (6.4, 1.8), (5.0, 2.9), (-5.0, 2.9), (-6.4, 1.8)]
        parts.append(tint(quads("tongue", [(ring(tongue, -deep - 2.0), (0, -1, 0))], m["satin"]), m["satin"], "ring"))
    return parts


def hw_of(outline):
    return max(x for x, _ in outline)


def ported(m, side):
    """The part of a wing's front the ports are in, between two of the outline's points, below the grooves."""
    x0, x1 = sorted(side * x for x in PORTED)
    xs = sorted({x0, x1, *(p[0] for p in OUTLINE if x0 < p[0] < x1 and p[1] < -100.0)})
    top = L.GROOVES["wing"][0][0]
    outline = [(x, L.foot(x) + 1.2) for x in xs] + [(x, top) for x in reversed(xs)]
    holes = [[(x + a, L.PORTS["z"] + b) for a, b in stadium(0.0, 0.0, *L.PORTS["size"], 8)] for x in L.PORTS["x"] if x0 < x < x1]
    sheet = CutSheet()
    sheet.cut([(outline, True)] + [(hole, True) for hole in holes], lambda x, z: 0.0)

    def keep(x, z):
        return inside(outline, x, z) and not any(inside(hole, x, z) for hole in holes)
    sheet.fill(keep, lambda x, z: 0.0, 9.0)
    return front_print(finished(tint(sheet.build("ported", keep, m["satin"], lambda x, z, h: (x, -L.face(x), z)), m["satin"], "body")), m)


def round_button(m, spec, name):
    """Eject or power: a low silver button, its mark in it, its middle at its origin."""
    r, out = spec["r"], spec["out"]
    cap = lathe(name, [(r, -1.4), (r, out - 0.5), (r - 0.15, out - 0.15), (r - 0.6, out), (0.0, out)], m["satin"], 32)
    parts = [tint(cap, m["satin"], "silver")]
    over = out + 0.05
    if name == "eject":
        marks = [[(-2.9, -0.7), (2.9, -0.7), (0.0, 4.0)], [(-3.3, -3.8), (3.3, -3.8), (3.3, -2.3), (-3.3, -2.3)]]
    else:
        arc = [math.radians(a) for a in range(125, 416, 29)]
        ring = [[(q * math.cos(a), q * math.sin(a) - 0.2) for a in arc] for q in (2.4, 1.9)]
        marks = [[ring[0][k], ring[0][k + 1], ring[1][k + 1], ring[1][k]] for k in range(len(arc) - 1)] + [[(-0.28, -0.3), (0.28, -0.3), (0.28, 2.6), (-0.28, 2.6)]]
    parts.append(tint(quads("mark", [([(x, y, over) for x, y in shape], (0, 0, 1)) for shape in marks], m["satin"]), m["satin"], "metal"))
    return finished(join(parts, name))


def upright(obj, at, out=0.0):
    """Stands a part built facing up on the block's front, at (x, z)."""
    x, z = at
    where = Vector((x, -L.block(x) - out, z))
    obj.data.transform(Matrix.Translation(where) @ Matrix.Rotation(math.radians(90), 4, "X"))
    return obj, where


def buttons(m):
    """Eject in its ring of light, power in its dish: what stays, and the parts that move."""
    E, P = L.EJECT, L.POWER
    ring = tint(lathe("ring", [(E["ring"] + 0.35, 0.02), (E["ring"] + 0.35, 0.05), (0.0, 0.06)], m["satin"], 36), m["satin"], "dark")
    plate = tint(lathe("ring", [(E["ring"], 0.0), (E["ring"], 0.12), (E["ring"] - 0.3, 0.3), (E["r"] + 0.3, 0.3), (E["r"] + 0.25, 0.1)], m["gloss"], 36), m["gloss"], "ring")
    gap = tint(lathe("gap", [(E["r"] + 0.25, 0.1), (0.0, 0.11)], m["satin"], 36), m["satin"], "dark")
    dish = tint(lathe("dish", [(P["dish"], 0.02), (P["dish"], 0.05), (0.0, 0.06)], m["satin"], 30), m["satin"], "gap")
    still = [upright(p, spec["at"])[0] for p, spec in ((ring, E), (plate, E), (gap, E), (dish, P))]
    glow = tint(lathe("glow", [(E["ring"] - 0.1, 0.2), (E["ring"] - 0.35, 0.42), (E["r"] + 0.25, 0.42), (E["r"] + 0.2, 0.2)], m["gloss"], 36), m["gloss"], "ring_lit")
    moving = dict(eject=upright(round_button(m, E, "eject"), E["at"], 0.12), power=upright(round_button(m, P, "power"), P["at"], 0.12),
                  ring=upright(finished(glow), E["at"]))
    return still, moving


# ---- The sides --------------------------------------------------------------------------------------------------------

def side_foot(y):
    return L.SIDE["foot"] + L.SIDE["rise"] * min(1.0, (y / 82.0) ** 2)


def wedges(m):
    """The two side wedges: each its floor under the lid's level, its side with its slots, and its ribs over both."""
    S, parts = L.SIDE, []
    flare = [(x, -y) for x, y in S["flare"]] + [(S["x"], y) for y in (-54.7, -27.3, 0.0, 27.3, 54.7)] + S["flare"][::-1]
    e = 0.9
    for side in (-1, 1):
        edge = [(side * (x - e), y) for x, y in flare]
        floor = edge + [(side * 60.0, 0.0)]
        floor = floor if side > 0 else floor[::-1]
        up = lambda x, y: L.crown(x, y) - S["floor"]  # noqa: E731
        sheet = CutSheet()
        sheet.cut([(floor, True)], up)
        sheet.fill(lambda x, y, f=floor: inside(f, x, y), up, 14.0)
        parts.append(finished(tint(sheet.build("floor", lambda x, y, f=floor: inside(f, x, y), m["satin"]), m["satin"], "wedge")))
        walk = [(151.5, -95.2)] + flare + [(151.5, 95.2)]    # its ends run in behind the lid's arms
        walk = walk if side > 0 else walk[::-1]
        rows = [[(side * x, y, side_foot(y)) for x, y in walk], [(side * x, y, up(x, y) - e) for x, y in walk], [(side * (x - e), y, up(x, y)) for x, y in walk]]
        face = tint(strip("side", rows, m["satin"]), m["satin"], "body")
        y0, y1, z0, z1 = L.SIDE_VIEW
        uv = ATLAS.uv("side", y1 - y0, z1 - z0)
        paint(face, m["satin"], lambda co: uv(co.y - y0, z1 - co.z), lambda c, n, kind: abs(n.x) > 0.999)
        parts.append(finished(face, 25.0))
        parts += [rib(m, side, y) for y in ribs()]
    return parts


def ribs():
    count, pitch = L.RIBS["count"], L.RIBS["pitch"]
    return [(k - count // 2) * pitch for k in range(count)]


def rib(m, side, y):
    """A rib: from the lid's edge out along the wedge's floor, over its edge and down the side."""
    R, S = L.RIBS, L.SIDE
    start = max(R["inner"], L.ARM["apex"] + abs(y) + 1.4)
    out, turn = R["out"], 1.6

    def at(t0, t1, x):
        return t0 + (t1 - t0) * (x - R["inner"]) / (S["x"] - R["inner"])
    high = lambda x: L.crown(x, y) - S["floor"] + at(*R["over"], x)  # noqa: E731
    count = 3 if start < 100 else 2
    path = [(x, high(x)) for x in [start + (S["x"] - 1.0 - start) * k / count for k in range(count + 1)]]
    top = high(S["x"]) - 0.1
    path += [(out - turn, top), (out - turn * 0.3, top - turn * 0.3), (out, top - turn), (out, R["foot"] + 2.6 * (y / 82.0) ** 2)]
    rings = []
    for k, (x, z) in enumerate(path):
        w = at(*R["wide"], min(x, S["x"])) / 2
        root = (x, L.crown(x, y) - S["floor"] - 1.0) if k <= count else (S["x"] - 1.4, high(S["x"]) - 6.0 if k < len(path) - 1 else z)
        rings.append([(side * root[0], y - w - 0.15, root[1]), (side * x, y - w, z), (side * x, y + w, z), (side * root[0], y + w + 0.15, root[1])])
    rows = [[ring[i] for ring in rings] for i in range(4)]
    body = strip("rib", rows if side > 0 else rows[::-1], m["satin"])
    if sum(p.normal.z * p.area for p in body.data.polygons) < 0:
        body.data.flip_normals()
    ends = quads("end", [(rings[0], (-side, 0, 0)), (rings[-1], (0, 0, -1))], m["satin"])
    return finished(join([tint(body, m["satin"], "body"), tint(ends, m["satin"], "wedge")], "rib"), 25.0)


# ---- The base and the back ----------------------------------------------------------------------------------------------

def base(m):
    """What it stands on: smaller than the body, its feet under it; and the body's underside round it."""
    B, (low, high) = L.BASE, L.BASE["z"]
    xs = [-1.0, -0.66, -0.33, 0.0, 0.33, 0.66, 1.0]

    def ring(half, d, z):
        return [(half * t, -L.base_front(half * t) + d, z) for t in xs] + [(half * t, L.base_back(half * t) - d, z) for t in reversed(xs)]
    body = solid("base", [ring(B["half"][0] - 1.0, 1.0, low), ring(B["half"][0], 0.0, low + 1.0), ring(B["half"][1], -0.4, high)], m["satin"])
    tint(body, m["satin"], "base")
    back_print(body, m, lambda c, n, kind: n.y > 0.9)
    parts = [finished(body)]
    fx, fy = L.FEET["at"]
    length, wide = L.FEET["size"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            turn = Matrix.Translation((sx * fx, sy * fy, 0.0)) @ Matrix.Rotation(math.radians(L.FEET["turn"] * sx * sy), 4, "Z")
            pad = [turn @ Vector((x, y, 0.0)) for x, y in stadium(0.0, 0.0, length, wide, 5)]
            parts.append(tint(solid("foot", [[(p.x, p.y, z) for p in pad] for z in (0.0, low + 0.2)], m["satin"]), m["satin"], "rubber"))
    for x0, x1, y0, y1 in ((-78.0, 10.0, 52.0, 100.0), (24.0, 96.0, 52.0, 100.0)):       # its labels
        parts.append(tint(quads("label", [([(x0, y0, low - 0.06), (x1, y0, low - 0.06), (x1, y1, low - 0.06), (x0, y1, low - 0.06)], (0, 0, -1))], m["satin"]),
                          m["satin"], "label"))
    ring_ = [(x, y) for x, y in inset(OUTLINE, 1.2) if abs(x) > L.ARM["mouth"] - 2.0 and abs(y) > 95.0]
    right = sorted([p for p in ring_ if p[0] > 0], key=lambda p: math.atan2(p[1], p[0]))
    hull = right + [(-x, y) for x, y in reversed(right)]
    sheet = CutSheet()
    sheet.cut([(hull, True)], lambda x, y: L.foot(min(abs(x), 157.0)))
    under = sheet.build("under", lambda x, y: inside(hull, x, y), m["satin"], flip=True)
    return parts + [tint(under, m["satin"], "gap")]


def bar(m, xs, y_out, depth, z1, thick, root=None):
    """A louvre across the back: its front edge along xs, y_out(x) out, its ends running in to root."""
    points = [(x, y_out(x)) for x in xs]
    if root:
        points = [(root[0], y_out(root[0]) - depth * 0.7)] + points + [(root[1], y_out(root[1]) - depth * 0.7)]
    points = points[::-1]                                   # seen from behind, left to right
    lean = 0.5
    rows = [[(x, y - depth, z1 - thick - lean) for x, y in points], [(x, y, z1 - thick) for x, y in points], [(x, y, z1) for x, y in points],
            [(x, y - depth, z1 + lean) for x, y in points]]
    return finished(tint(strip("louvre", rows, m["satin"]), m["satin"], "body"))


def back(m):
    """The recess across the back with its louvres, the sockets' panel under it, the fan's louvres and the mains inlet's ring."""
    R, half = L.RECESS, L.RECESS["half"]
    xs = [half * k / 6 for k in range(-6, 7)]
    low, high = L.BASE["z"][1] - 0.2, R["panel"]
    ways = xs[::-1]
    panel = strip("panel", [[(x, L.base_back(x) + 0.35, z) for x in ways] for z in (low, high)], m["satin"])
    shelf = strip("shelf", [[(x, L.base_back(x) + 0.35, high) for x in ways], [(x, L.face(x) - R["deep"] - 1.0, high) for x in ways]], m["satin"])
    behind = strip("behind", [[(x, L.face(x) - R["deep"], z) for x in ways] for z in (high - 0.1, R["top"] + 0.1)], m["satin"])
    parts = [back_print(finished(tint(p, m["satin"], "gap")), m, lambda c, n, kind: n.y > 0.8) for p in (panel, behind)] + [tint(shelf, m["satin"], "gap")]
    across = [L.LOUVRES["half"] * k / 8 for k in range(-8, 9)]
    parts += [bar(m, across, lambda x: L.face(x) - 0.9, R["deep"], z, L.LOUVRES["thick"]) for z in L.LOUVRES["top"]]
    F = L.FAN
    fan = [F["x"][0] + (F["x"][1] - F["x"][0]) * k / 4 for k in range(5)]
    parts += [bar(m, fan, lambda x: L.face(x) - 0.6, 2.4, z, F["thick"], F["root"]) for z in F["top"]]
    (x, z), (w, h), rim = L.INLET["at"], L.INLET["size"], L.INLET["rim"]
    y = L.base_back(x) + 0.35
    outer, mid, inner = (stadium(x, z, w - 2 * d, h - 2 * d, 8) for d in (0.0, rim * 0.5, rim))
    ring = strip("inlet", [[(a, y + out, b) for a, b in shape] for shape, out in ((outer, -0.2), (outer, 1.4), (mid, 1.8), (inner, 1.4), (inner, 0.1))][::-1],
                 m["satin"], closed=True)
    if sum(p.normal.y * p.area for p in ring.data.polygons) < 0:
        ring.data.flip_normals()
    return parts + [finished(tint(ring, m["satin"], "body"))]


# ---- The focused clip ------------------------------------------------------------------------------------------------

ON, OFF = 26, 262                                          # when power is pressed
RINGS = [f"glow{k}" for k in range(len(L.JEWEL["rings"]))]
HITS = dict(a=(74, 98, 130, 166, 190, 222), b=(86, 142, 178, 210), x=(110, 154, 202), y=(120, 234))


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def spread(f):
    """How much of the jewel is lit, from its middle out."""
    return smooth(phase(f, ON + 6, ON + 28)) * (1 - smooth(phase(f, OFF + 4, OFF + 24)))


def beat(f):
    """The jewel's light swelling with each press on the controller."""
    return max(tap(f, f0, 3) for hits in HITS.values() for f0 in hits)


def timeline(f, normal):
    """Every part's pose. normal: the way out of the controller's face, which its buttons sink along."""
    lit_ = spread(f)
    halo = 0.45 * lit_ + 0.55 * beat(f) if lit_ >= 1.0 else 0.45 * lit_
    t = phase(f, 62, 240)
    k = min(1.0, 5.0 * t, 5.0 * (1 - t)) if 0 < t < 1 else 0.0
    poses = {"power": Pose(y=0.8 * max(tap(f, ON), tap(f, OFF))), "ring": Pose() if ON + 4 <= f < OFF + 4 else Pose(scale=HIDDEN),
             "halo": Pose(scale=HIDDEN) if lit_ == 0.0 else Pose(axes=(0.80 + 0.2 * halo, 0.80 + 0.2 * halo, 1.0), z=-3.4 * (1 - halo)),
             "left": Pose(pitch=13.0 * k * math.sin(2 * math.pi * 4.0 * t), roll=13.0 * k * math.cos(2 * math.pi * 3.0 * t)),
             "right": Pose(pitch=12.0 * k * math.sin(2 * math.pi * 2.0 * t + 1.0), roll=15.0 * k * math.sin(2 * math.pi * 3.0 * t)),
             "dpad": Pose(pitch=5.0 * k * math.sin(2 * math.pi * 2.0 * t), roll=5.0 * k * math.sin(2 * math.pi * 3.0 * t))}
    for step, name in enumerate(RINGS):
        poses[name] = Pose() if lit_ * len(RINGS) > step + 0.5 else Pose(scale=HIDDEN)
    for name, hits in HITS.items():
        sink = normal * -1.7 * max(tap(f, f0) for f0 in hits)
        poses[name] = Pose(*sink)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def glows(m):
    """The jewel's light, in rings from its middle out, each with its part of the print, and the light it throws on its dish."""
    rows = [[(x, y, z + 0.18) for x, y in circle(r - 0.15, 72)] for r, z in ((42.0, 94.0), (41.2, 93.6), (39.6, 92.7), (37.4, 91.6), (34.6, 90.8))]
    halo = finished(tint(strip("halo", rows, m["gloss"], closed=True), m["gloss"], "halo"), 60.0)
    where, reach = Vector((0.0, 0.0, 92.0)), (0.0, *L.JEWEL["rings"])
    out = {name: (jewel_top(m, "jewel_lit", 0.25, between), where) for name, between in zip(RINGS, zip(reach, reach[1:]))}
    return dict(out, halo=(halo, where))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (L.YAW, L.PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    prints = {name: bpy.data.images.load(os.path.join(images, f"xbox_{name}.png")) for name in ("print", "pad")}
    m = materials(L.COLOURS, ROUGHNESS, dict(satin=prints["print"], gloss=prints["print"], pad=prints["pad"], pad_gloss=prints["pad"]))

    top, edges = lid(m)
    fixed, moving = buttons(m)
    still = [top] + edges + jewel(m) + wings(m) + blocks(m) + ports(m) + fixed + wedges(m) + base(m) + back(m)
    pressed = [moving[name][0] for name in ("eject", "power")]
    lit(still + pressed, still, L.YAW, L.PITCH, L.SWATCHES, (L.ATLAS, L.ATLAS), reach=12.0, strength=0.7, rays=48, boxes=L.BOXES, lamps=L.LAMPS)
    whole = join(still, "xbox")

    moving.update(glows(m))
    shade([moving[name][0] for name in ("ring", "halo", *RINGS)], [whole], strength=0.0)
    pad, held = xbox_pad.build(m)
    moving.update(held)
    whole = join([whole, pad], "xbox")
    parts = {}
    for name, (obj, where) in moving.items():
        obj.data.transform(Matrix.Translation(-where))
        parts[name] = (obj, where)
    tip = math.radians(L.PAD["tip"])
    normal = Vector((0.0, -math.sin(tip), math.cos(tip)))
    finish("xbox", whole, parts, lambda f: timeline(f, normal), L.LENGTH, yaw, pitch, out, "Xbox", shaded=True)


if __name__ == "__main__":
    main()
