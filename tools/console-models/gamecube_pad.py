"""The GameCube card's controller, for gamecube.py: the plate with its two lobes standing over the bridge between them, its
housings for the D-pad and the C stick; the two grips, deep and narrow, running down from under the lobes; the bulge under
its back, L and R, Z; the stick on its raised gate, the C stick, the D-pad, A with B, X and Y round it, START. The
measurements are gamecube_layout.PAD's; the printing is gamecube_print.py's `media` texture, projected from above.
Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import gamecube_layout as L
import plugs
from amiga import paint, solid
from card import smoothed
from mega_drive_cartridge import join
from relief import Sheet, crisp, distance, inside, lathe, shade, strip
from saturn import inset, smooth_outline

P = L.PAD
EDGE = 2.0                                                # the plate's edge's rounding


def printed(part, m, at=(0.0, 0.0), k=1.0):
    """A part in what is printed under it, `at` its place in the controller's frame; k below 1 keeps its sides off the ring
    printed round it."""
    paint(part, m["media"], lambda co: m["pad_uv"](Vector((k * co.x + at[0], k * co.y + at[1], 0.0))),
          lambda c, n, kind: True)
    return part


def sided(part, m, plain):
    """The upright sides of a part in the tone printed at a plain spot of its top, not what is printed under its edge."""
    u, v = m["pad_uv"](Vector((*plain, 0.0)))
    paint(part, m["media"], lambda co: (u, v), lambda c, n, kind: n.z < 0.6)
    return part


# ---- The plate -------------------------------------------------------------------------------------------------------

def plate_outline():
    """The plate's outline, anticlockwise from above."""
    right = L.PAD_PLATE[::-1]
    whole = right + [(-x, y) for x, y in right[-2:0:-1]]
    return smooth_outline(whole, per=3)


def bridge_z(y):
    """The bridge's height between the lobes."""
    front, back = P["bridge"]
    return front + (back - front) * min(1.0, max(0.0, (y - 8.0) / 42.0))


def lobe_line(s, out=0.0):
    """A lobe's edge over the bridge, on side s, `out` further towards the middle."""
    fine = [L.PAD_LOBE[0]]
    for a, b in zip(L.PAD_LOBE, L.PAD_LOBE[1:]):
        fine += [tuple(p + (q - p) * k / 3 for p, q in zip(a, b)) for k in range(1, 4)]
    line = []
    for k, p in enumerate(fine):
        a, b = Vector(fine[max(k - 1, 0)]), Vector(fine[min(k + 1, len(fine) - 1)])
        way = (b - a).normalized()
        line.append((s * (p[0] + way.y * out), p[1] - way.x * out))
    return line


def on_bridge(x, y):
    """Whether a point of the plate is on the bridge, not a lobe."""
    side = L.PAD_LOBE
    whole = [(0.0, 60.0), (side[0][0], 60.0), *side, (side[-1][0], 0.0), (0.0, 0.0)]
    return inside([(-0.01, 60.0)] + whole[1:-1] + [(-0.01, 0.0)], abs(x), y)


def plate(m):
    """The plate: its lobes level, the bridge lower between them, its edge rounded, its sides down to its underside."""
    mat, around = m["media"], plate_outline()
    edges = list(zip(around, around[1:] + around[:1]))

    def top(x, y):
        d = min(EDGE, distance(edges, x, y))
        face = bridge_z(y) if on_bridge(x, y) else P["lobe"]
        return face - EDGE + math.sqrt(max(0.0, EDGE ** 2 - (EDGE - d) ** 2))
    sheet, creases = Sheet(), []
    sheet.line(around, top, closed=True)
    for s in (-1, 1):
        for out, height in ((0.0, lambda x, y: P["lobe"]), (0.7, lambda x, y: P["lobe"] - 0.7),
                            (1.2, lambda x, y: bridge_z(y))):
            line = [p for p in lobe_line(s, out) if inside(around, *p) and distance(edges, *p) > 0.8]
            sheet.line(line, lambda x, y, height=height: min(height(x, y), top(x, y) + (P["lobe"] - bridge_z(y))))
            creases += list(zip(line, line[1:]))
        for out in (2.0, 3.6):                              # rows beside it, so its shade stays at its foot
            sheet.line([p for p in lobe_line(s, out) if inside(around, *p) and distance(edges, *p) > 2.4], top)
    for d in (0.35, 1.0, 2.0):                              # rows near the edge, so its rounding is smooth
        for x, y in inset(around, d):
            if inside(around, x, y) and distance(edges, x, y) > 0.9 * d and distance(creases, x, y) > 0.9:
                sheet.points.append(Vector((x, y)))
                sheet.heights.append(top(x, y))
    gates = [(P["stick"]["at"], P["stick"]["ring"]), (P["c"]["at"], P["c"]["gate"])]
    holes = [gate(at, r) if k else gate(at, r, 48) for k, (at, r) in enumerate(gates)]
    for hole in holes:
        sheet.line(hole, top, closed=True)
    sheet.fill(lambda x, y: inside(around, x, y) and distance(edges, x, y) > 3.0
               and all(math.dist((x, y), at) > r + 1.5 for at, r in gates), top, 5.5)
    face = sheet.build("pad_face", lambda x, y: inside(around, x, y) and not any(inside(h, x, y) for h in holes), mat)
    crisp(smoothed(printed(face, m), 40.0), creases, above=0.0)

    def under(y):
        low, high = P["under"]
        return low + (high - low) * min(1.0, max(0.0, y / 40.0))
    rows = [[(x, y, under(around[k][1]) + up) for k, (x, y) in enumerate(inset(around, d) if d else around)]
            for d, up in ((1.2, 0.0), (0.3, 0.4), (0.0, 1.2))] + [[(x, y, top(x, y)) for x, y in around]]
    side = m["tone"](strip("pad_side", rows, m["case"], closed=True), "case")
    foot, below = [(x, y) for x, y, _ in rows[0]], Sheet()
    below.line(foot, [z for _, _, z in rows[0]], closed=True)
    bottom = m["tone"](below.build("pad_under", lambda x, y: inside(foot, x, y), m["case"], flip=True), "case")
    seam = strip("pad_seam", [[(x, y, P["split"] + d) for x, y in inset(around, -0.06)] for d in (-0.22, 0.22)], m["case"],
                 closed=True)
    return [face, side, bottom, m["tone"](seam, "line")]


def gate(at, r, sides=8):
    """A gate's outline: 48 points round it, on an octagon's edges for 8 sides, one of its corners at the top."""
    out, part = [], math.pi / sides
    for k in range(48):
        a = 2 * math.pi * k / 48
        reach = r if sides == 48 else r * math.cos(part) / math.cos(a % (2 * part) - part)
        out.append((at[0] + reach * math.cos(a), at[1] + reach * math.sin(a)))
    return out


# ---- The grips and the body -----------------------------------------------------------------------------------------

def loop(cx, cz, a, b, angles, power):
    """A superellipse's points about (cx, cz), a and b its half sizes; a smaller power is squarer."""
    return [(cx + a * math.copysign(abs(math.cos(t)) ** power, math.cos(t)),
             cz + b * math.copysign(abs(math.sin(t)) ** power, math.sin(t))) for t in angles]


def grip(m, s):
    """A grip: its sections from its tip back to under its lobe, and the seam along its outside."""
    keys = P["grip"][::-1]
    columns = [[(k[0], k[i]) for k in keys] for i in range(1, 5)]
    y0, y1 = keys[0][0], keys[-1][0]
    ys = [y0 + (y1 - y0) * (k / 26) ** 1.7 for k in range(27)]

    def section(y, angles, grow=0.0):
        xo, xi, zt, zb = (L.curve_at(c, y) for c in columns)
        points = loop((xo + xi) / 2, (zt + zb) / 2, abs(xo - xi) / 2 + grow, (zt - zb) / 2 + grow, angles, 0.88)
        return [(s * x, y, z) for x, z in points]
    around = [2 * math.pi * k / 28 for k in range(28)]
    tip = [(s * (keys[0][1] + keys[0][2]) / 2 + (x - s * (keys[0][1] + keys[0][2]) / 2) * 0.5, y0 - 0.4,
            18.0 + (z - 18.0) * 0.5) for x, _, z in section(y0, around)]
    parts = [m["tone"](solid("grip", [tip] + [section(y, around) for y in ys], m["case"]), "case")]
    lines = [[], []]
    for y in ys[3:-3]:
        zt, zb = (L.curve_at(c, y) for c in columns[2:])
        up = min(0.98, max(-0.98, 2 * (L.line_at(P["seam"], y) - (zt + zb) / 2) / (zt - zb)))
        t = math.asin(math.copysign(abs(up) ** (1 / 0.88), up))
        x, _, z = section(y, [t], 0.12)[0]
        for line, d in zip(lines, (-0.2, 0.2)):
            line.append((x, y, z + d))
    seam = strip("grip_seam", lines, m["case"])
    if s < 0:
        seam.data.flip_normals()
    return parts + [m["tone"](seam, "line")]


def bulge(m):
    """The body between the grips: round below, squarer above, deepest under the middle of its back."""
    keys = [(-k[0], *k[1:]) for k in P["bulge"][:0:-1]] + P["bulge"]
    columns = [[(k[0], k[i]) for k in keys] for i in range(1, 5)]
    x1 = keys[-1][0]
    rings = []
    for k in range(37):
        x = -x1 + 2 * x1 * k / 36
        yb, yf, zt, zb = (L.curve_at(c, x) for c in columns)
        cy, cz, a, b = (yb + yf) / 2, (zt + zb) / 2, (yb - yf) / 2, (zt - zb) / 2
        ring = [(x, *loop(cy, cz, a, b, [t], 0.56 if math.sin(t) > 0 else 1.1)[0])
                for t in (2 * math.pi * j / 32 for j in range(32))]
        rings.append(ring)
    return [m["tone"](solid("bulge", rings, m["case"]), "case")]


def shoulders(m):
    """L and R, each hollowed for a finger, and Z along the right one's top."""
    z0, z1 = P["trigger_z"]
    parts = []
    for s in (-1, 1):
        shape = smooth_outline([(s * x, y) for x, y in P["trigger"]], per=2)
        front, back = min(p[1] for p in shape), max(p[1] for p in shape)
        rows = []
        for k in range(9):
            t = k / 8
            hollow = (3.6 if t > 0.5 else 2.0) * (2 * t - 1) ** 2 - 0.6     # its two lips, the upper one further out
            around = inset(shape, 0.9) if k in (0, 8) else shape
            rows.append([(x, y + hollow * (y - front) / (back - front), z0 + (z1 - z0) * t) for x, y in around])
        parts.append(m["tone"](solid("trigger", rows, m["case"]), "grey"))
    low, high = P["z_z"]
    shape = smooth_outline(P["z"], per=3)
    bar = solid("z", [[(x, y, z) for x, y in inset(shape, d)] if d else [(x, y, z) for x, y in shape]
                      for d, z in ((0.8, low), (0.0, low + 0.8), (0.0, high - 0.8), (0.8, high))], m["case"])
    return parts + [m["tone"](bar, "blue")]


# ---- The controls ----------------------------------------------------------------------------------------------------

def button(name, r, z, m, at, height):
    """A round button standing `height` over z, its middle at its origin, slightly domed."""
    part = lathe(name, [(r, -2.5), (r, height - 0.9), (r - 0.35, height - 0.3), (r - 1.0, height), (r * 0.55, height + 0.2),
                        (0.0, height + 0.3)], m["media"], 32)
    return printed(part, m, at, 0.96)


def kidney(m, turn):
    """X or Y, standing over the lobe."""
    (ax, ay), r, _, span = P["a"][0], *P["kidney"]
    shape, top, a = L.kidney(turn), P["kidney_top"], math.radians(turn + span + 6.0)
    part = solid("kidney", [[(x, y, z) for x, y in (inset(shape, d) if d else shape)] for d, z in
                            ((0.0, P["lobe"] - 1.0), (0.0, top - 1.1), (0.35, top - 0.4), (1.1, top))], m["media"])
    return sided(printed(part, m), m, (ax + r * math.cos(a), ay + r * math.sin(a)))


def dpad(m):
    (dx, dy), reach, arm = P["dpad"]
    a, z = arm / 2, P["lobe"]
    cross = [(reach, -a), (reach, a), (a, a), (a, reach), (-a, reach), (-a, a), (-reach, a), (-reach, -a), (-a, -a),
             (-a, -reach), (a, -reach), (a, -a)]
    cross = [(dx + x, dy + y) for x, y in cross]
    part = solid("dpad", [[(x, y, h) for x, y in (inset(cross, d) if d else cross)] for d, h in
                          ((0.0, z - 1.0), (0.0, z + 2.0), (0.4, z + 2.6), (1.0, z + 2.8))], m["media"])
    return sided(printed(part, m), m, (dx + 3.4, dy + 2.0))


def gates(m):
    """The stick's gate, a ring rising to an eight-sided hole, and the C stick's, a hole in the plate; and what fills each:
    the sticks' own skirts."""
    s, c, z = P["stick"], P["c"], P["lobe"]
    at, up = s["at"], s["rise"]
    rings = [(gate(at, s["ring"], 48), z), (gate(at, s["ring"] - 0.8, 48), z + 0.9),
             (gate(at, (s["ring"] + s["gate"]) / 2, 48), z + 0.72 * up), (gate(at, s["gate"] + 0.6), z + up),
             (gate(at, s["gate"]), z + up - 0.2), (gate(at, s["gate"] - 1.0), z - 1.0)]
    cone = strip("gate", [[(x, y, h) for x, y in points] for points, h in rings], m["case"], closed=True)
    wall = strip("c_gate", [[(x, y, h) for x, y in points] for points, h in
                            ((gate(c["at"], c["gate"]), z), (gate(c["at"], c["gate"] - 1.0), z - 2.4))], m["case"], closed=True)
    parts = [m["tone"](cone, "case"), m["tone"](wall, "lower")]
    for spec, height, tone in ((s, 2.0, "grey"), (c, -0.2, "yellow")):
        r = spec["gate"]
        skirt = lathe("skirt", [(r, -2.6), (r * 0.86, -1.2), (r * 0.62, 0.0), (r * 0.36, 0.7), (0.0, 0.8)], m["case"], 32)
        skirt.data.transform(Matrix.Translation((*spec["at"], z + height)))
        parts.append(m["tone"](skirt, tone))
    return parts


def sticks(m):
    """The stick and the C stick, each its origin down in its gate, where it leans from, and where it goes."""
    s, c = P["stick"], P["c"]
    z = P["lobe"] - 4.0
    h, r = s["top"] - z, s["cap"]
    shaft = m["tone"](lathe("stick", [(3.4, 0.0), (3.6, h - 7.0), (4.8, h - 3.8)], m["case"], 24), "grey")
    cap = lathe("cap", [(4.4, h - 3.9), (r - 0.8, h - 3.4), (r, h - 2.2), (r - 0.2, h - 1.0), (r - 1.0, h - 0.2),
                        (r - 2.0, h), (r - 3.0, h - 0.4), (0.0, h - 0.9)], m["media"], 36)
    stick = join([printed(cap, m, s["at"], 0.98), shaft], "stick")
    h, r = c["top"] - z, c["cap"]
    nub = lathe("c", [(4.6, 0.0), (4.8, h - 5.2), (r - 0.3, h - 4.4), (r, h - 3.4), (r, h - 1.1), (r - 0.4, h - 0.4),
                      (r - 1.2, h), (0.0, h)], m["media"], 32)
    return {"stick": (stick, Vector((*s["at"], z))), "c": (printed(nub, m, c["at"]), Vector((*c["at"], z)))}


def controls(m):
    """The set's controls and the moving ones by name, each (object, place)."""
    still = gates(m) + [dpad(m)] + [kidney(m, turn) for turn in P["kidneys"].values()]
    (x, y), r, top = P["start"]
    start = button("start", r, bridge_z(y), m, (x, y), top - bridge_z(y))
    start.data.transform(Matrix.Translation((x, y, bridge_z(y))))
    moving = sticks(m)
    for name in ("a", "b"):
        at, r, top = P[name]
        moving[name] = (button(name, r, P["lobe"], m, at, top - P["lobe"]), Vector((*at, P["lobe"])))
    return still + [start], moving


def controller(m):
    """The controller lying at its place: the set's parts, the moving ones (each an object turned as the controller is, and
    its place), and where its cable leaves it, with the way it goes."""
    shell = plate(m) + bulge(m) + [p for s in (-1, 1) for p in grip(m, s)] + shoulders(m)
    shell = shell[:1] + [smoothed(p, 40.0) for p in shell[1:]]
    still, moving = controls(m)
    still = [smoothed(p, 40.0) for p in still]
    shade(shell[:4], shell[:3], reach=12.0, strength=0.6)    # the controls' own shade is printed
    shade(shell[4:], shell[:3], reach=10.0, strength=0.35)   # their buried ends don't shade each other
    shade(still, shell[:1] + still, reach=8.0, strength=0.5)
    whole = join(shell + still, "controller")
    x, y, turn = P["at"]
    place = Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    whole.data.transform(place)
    placed = {}
    for name, (part, at) in moving.items():
        part.data.transform(place.to_3x3().to_4x4())
        placed[name] = (smoothed(part, 40.0), place @ at)
        shade([part], [part], strength=0.0)
    relief, start, way = plugs.place(*plugs.grommet(lambda o: m["tone"](o, "cable"), 3.8), m["case"],
                                      place @ Vector(P["leaves"]), place.to_3x3() @ Vector((0.0, 1.0, 0.0)))
    relief = [smoothed(r) for r in relief]
    shade(relief, relief, strength=0.0)
    return [whole] + relief, placed, start, way
