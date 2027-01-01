"""The Uzebox V1.2 kit's board and everything soldered to it, for uzebox.py, from uzebox_layout.py's measurements: in the
board's own frame, its top face at z = 0. What faces up is a little relief under a printed face (uzebox_print.py). Blender's
Python.
"""

import math

from mathutils import Matrix, Vector

import uzebox_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, smoothed
from relief import lathe, strip
from saturn import inset

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


# ---- The kit -------------------------------------------------------------------------------------------------------------

def tint(obj, m, tone, mat="case"):
    return coloured(obj, m[mat], ATLAS, tone)


def moved(obj, *at):
    obj.data.transform(Matrix.Translation(at))
    return obj


def printed(obj, m, region, x0, x1, y0, y1):
    """Its faces that look up take the region, drawn from above over x0..x1, y0..y1."""
    view = ATLAS.uv(region, x1 - x0, y1 - y0)
    paint(obj, m["case"], lambda co: view(co.x - x0, y1 - co.y), lambda c, n, kind: n.z > 0.9)
    return obj


def block(m, outline, z0, z1, tone, chamfer=0.25, name="block"):
    """What stands on the board: an outline (anticlockwise from above) from z0 up to z1, its top edge taken off."""
    top = inset(outline, chamfer)
    rows = [[(x, y, z0) for x, y in outline], [(x, y, z1 - chamfer) for x, y in outline], [(x, y, z1) for x, y in top]]
    obj = strip(name, rows, m["case"], closed=True)
    return tint(capped(obj, len(outline)), m, tone)


def capped(obj, count):
    """Closes the last ring of a strip."""
    mesh = obj.data
    last = len(mesh.vertices) - count
    points = [tuple(v.co) for v in mesh.vertices]
    faces = [tuple(p.vertices) for p in mesh.polygons] + [tuple(range(last, last + count))]
    mesh.clear_geometry()
    mesh.from_pydata(points, [], faces)
    return obj


def square(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def wire(m, points, r, tone="silver", sides=4):
    """A bent wire through points: square in section, open at its ends."""
    path, rows = [Vector(p) for p in points], []
    for k, p in enumerate(path):
        way = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        across = way.cross(Vector((0.0, 0.0, 1.0)))
        across = across.normalized() if across.length > 0.1 else Vector((0.0, 1.0, 0.0)).cross(way).normalized()
        other = across.cross(way)
        rows.append([tuple(p + (across * math.cos(a) + other * math.sin(a)) * r) for a in [2 * math.pi * (j + 0.5) / sides for j in range(sides)]])
    return smoothed(tint(strip("wire", rows, m["case"], closed=True), m, tone), 60.0)


def lying(obj, x, y, z, along_y):
    """A part turned from standing along z to lying along x or y, its middle at (x, y, z), the side it was seen from up."""
    turn = Matrix.Rotation(math.radians(90.0), 4, "Y")
    if along_y:
        turn = Matrix.Rotation(math.radians(90.0), 4, "Z") @ turn
    obj.data.transform(Matrix.Translation((x, y, z)) @ turn)
    return obj


def around(obj, region, height, turn=0.0):
    """A turned part's side takes a region drawn once round it, its height down the region."""
    view = ATLAS.uv(region, 360.0, height)
    mesh = obj.data
    layer = mesh.uv_layers.active
    for p in mesh.polygons:
        if abs(p.normal.z) > 0.9:
            continue
        middle = math.degrees(math.atan2(p.center.y, p.center.x))
        for li in p.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            a = math.degrees(math.atan2(co.y, co.x))
            a = middle + (a - middle + 180.0) % 360.0 - 180.0
            u = ((middle + turn) % 360.0) + a - middle
            layer.data[li].uv = view(min(358.0, max(2.0, u)), height - co.z)
    return obj


# ---- The board and its ports ------------------------------------------------------------------------------------------------

def board(m):
    outline = [(x, y) for x, y in rounded(0.0, L.DEPTH / 2, L.WIDTH, L.DEPTH, L.CORNER, 4)]
    slab = tint(solid("board", [[(x, y, z) for x, y in outline] for z in (-L.THICK, 0.0)], m["case"]), m, "edge")
    paint(slab, m["case"], ATLAS.swatch("board"), lambda c, n, kind: n.z < -0.9)
    parts = [printed(slab, m, "board", -L.WIDTH / 2, L.WIDTH / 2, 0.0, L.DEPTH)]
    r, h = L.FEET["r"], L.FEET["height"]
    for x, y in L.FEET["at"]:
        foot = lathe("foot", [(r * math.cos(a), h * (1 - math.sin(a))) for a in (1.2, 0.8, 0.4, 0.0)], m["case"], 14)
        foot.data.transform(Matrix.Translation((x, y, -L.THICK - h)))
        foot = smoothed(tint(foot, m, "rubber"), 60.0)
        parts.append(foot)
        base = solid("foot_end", [[(x + k * math.cos(a), y + k * math.sin(a), z) for a in [2 * math.pi * j / 14 for j in range(14)]]
                                  for k, z in ((0.2, -L.THICK - h), (r * math.cos(1.2), -L.THICK - h * math.sin(1.2)))], m["case"])
        parts.append(tint(base, m, "rubber"))
    return parts


def port_ring(at, part, y, by=0.0):
    """A port's outline at y, seen from the front: two small corners at its left, its right end round, brought in by `by`."""
    (x0, x1), half, r = part["x"], part["half"] - by, max(0.1, part["corner"] - by)
    x0, x1 = at + x0 + by, at + x1 - by
    points = []
    for cz, a0 in ((half - r, 90), (r - half, 180)):
        points += [(x0 + r + r * math.cos(a), cz + r * math.sin(a)) for a in [math.radians(a0 + 90 * k / 4) for k in range(5)]]
    points += [(x1 - half + half * math.cos(a), half * math.sin(a)) for a in [math.radians(-90 + 180 * k / 12) for k in range(13)]]
    return [(x, y, L.PORTS["z"] + z) for x, z in points]


def port(m, at, empty):
    """A port: its body, the flange, and, when it's empty, its mouth and the two blocks the plug goes over."""
    P = L.PORTS
    body, flange, mouth = P["body"], P["flange"], P["mouth"]
    front = flange["y"][0]
    rings = [port_ring(at, body, body["y"][1], 0.5), port_ring(at, body, body["y"][1] - 0.5), port_ring(at, body, body["y"][0]),
             port_ring(at, flange, flange["y"][1], 0.3), port_ring(at, flange, flange["y"][1] - 0.3),
             port_ring(at, flange, front + 0.5), port_ring(at, flange, front, 0.5),
             port_ring(at, mouth, front), port_ring(at, mouth, front + mouth["deep"])]
    shell = tint(solid("port", rings, m["case"]), m, "plastic")

    def in_mouth(c, n, kind):
        across, up = c.x - at, abs(c.z - P["z"])
        return (front + 0.2 < c.y < front + mouth["deep"] + 0.1 and up < mouth["half"] + 0.01
                and mouth["x"][0] - 0.01 <= across <= mouth["x"][1] + 0.01)
    paint(shell, m["case"], ATLAS.swatch("hole"), in_mouth)
    parts = [smoothed(shell, 32.0)]
    top = P["z"] + body["half"]
    wide, high = P["rib"]
    for x in P["ribs"]:
        y0, y1 = body["y"]
        ring = [(at + x - wide / 2, top - 0.2), (at + x + wide / 2, top - 0.2),
                (at + x + wide / 2 - 0.35, top + high - 0.1), (at + x - wide / 2 + 0.35, top + high - 0.1)]
        parts.append(tint(solid("rib", [[(px, y, pz) for px, pz in ring] for y in (y0 + 0.01, y1 - 0.3)], m["case"]), m, "plastic"))
    x0, x1, half = P["back"]
    back = square(at + x0, at + x1, body["y"][1] - 0.2, -0.05)
    parts.append(tint(solid("back", [[(x, y, z) for x, y in back] for z in (P["z"] - half, P["z"] + half)], m["case"]), m, "black"))
    for x in L.PINS:
        pin = square(at + x - 0.42, at + x + 0.42, body["y"][1] + 1.4, 3.7)
        parts.append(block(m, pin, 0.0, 1.25, "solder", 0.3, "pin"))
        parts.append(block(m, [(at + x - 1.1, 1.6), (at + x + 1.1, 1.6), (at + x + 1.1, 4.5), (at + x - 1.1, 4.5)], 0.0, 0.75, "solder", 0.7, "joint"))
    return parts + (blocks(m, at) if empty else [])


def blocks(m, at):
    """The two blocks in a port's mouth, flush with its flange, a hole for each pin printed on their ends."""
    P, parts = L.PORTS, []
    half, front = P["block_half"], P["flange"]["y"][0]
    view = ATLAS.uv("port", P["blocks"][1][1] - P["blocks"][0][0], 2 * half)
    left = at + P["blocks"][0][0]
    for x0, x1, round_left in P["blocks"]:
        arc = [(half * math.cos(a), half * math.sin(a)) for a in [math.radians(-90 + 180 * k / 8) for k in range(9)]]
        ring = [(x1 - half + x, z) for x, z in arc] + [(x0, half), (x0, -half)]
        if round_left:
            ring = [(x0 + x1 - x, z) for x, z in reversed(ring)]
        part = solid("plug_block", [[(at + x, y, P["z"] + z) for x, z in ring] for y in (front + P["mouth"]["deep"], front - 0.05)], m["case"])
        tint(part, m, "black")
        paint(part, m["case"], lambda co: view(co.x - left, P["z"] + half - co.z), lambda c, n, kind: n.y < -0.9)
        parts.append(smoothed(part, 30.0))
    return parts


# ---- The parts in the middle ------------------------------------------------------------------------------------------------

def chip(m):
    """The microcontroller, its legs in its socket."""
    (x0, x1), (y0, y1), (low, middle, top) = L.MCU["x"], L.MCU["y"], L.MCU["z"]
    rings = [[(x, y, z) for x, y in inset(square(x0, x1, y0, y1), by)] for by, z in ((0.5, low), (0.0, middle), (0.0, middle + 0.2), (0.4, top))]
    parts = [printed(tint(solid("chip", rings, m["case"]), m, "black"), m, "chip", x0, x1, y0, y1)]
    sx0, sx1, sy0, sy1, high = L.MCU["socket"]
    parts.append(block(m, square(sx0, sx1, sy0, sy1), 0.0, high, "black", 0.2, "socket"))
    wide, shoulder = L.MCU["leg"]
    for k in range(20):
        x = L.MCU["first"] + 2.54 * k
        for row, edge in zip(L.MCU["rows"], (y0, y1)):
            out = -0.3 if row < edge else 0.3
            ring = [(edge, shoulder), (row + out, shoulder), (row + out, high - 0.6)]
            leg = strip("leg", [[(x - wide / 2, y, z) for y, z in ring], [(x + wide / 2, y, z) for y, z in ring]], m["case"])
            if out > 0:
                leg.data.flip_normals()
            parts.append(tint(leg, m, "silver"))
            for s in (-1, 1):
                end = [(x + s * wide / 2, y, z) for y, z in ((edge, shoulder), (row + out, shoulder), (row + out, high), (edge, high))]
                side = strip("leg_side", [[end[0], end[1]], [end[3], end[2]]], m["case"])
                if s * out > 0:
                    side.data.flip_normals()
                parts.append(tint(side, m, "silver"))
    return parts


def encoder(m):
    (x0, x1), (y0, y1), top = L.ENCODER["x"], L.ENCODER["y"], L.ENCODER["height"]
    parts = [printed(block(m, square(x0, x1, y0, y1), 0.2, top, "black", 0.2), m, "encoder", x0, x1, y0, y1)]
    reach, pitch = L.ENCODER["reach"], L.ENCODER["pitch"]
    for k in range(L.ENCODER["legs"]):
        y = (y0 + y1) / 2 + pitch * (k - 3.5)
        for a, b in ((x0 - reach, x0 + 0.1), (x1 - 0.1, x1 + reach)):
            parts.append(block(m, square(a, b, y - 0.23, y + 0.23), 0.0, 1.1, "silver", 0.15, "leg"))
    return parts


def capacitors(m):
    """The electrolytic ones: standing in black sleeves, leaning a little as they were soldered."""
    parts, high = [], L.CAP_HIGH
    for (x, y), (tx, ty), r, stripe in L.CAPS:
        can = lathe("cap", [(r - 0.4, 0.3), (r, 0.9), (r, 1.9), (r, high - 0.7), (r - 0.35, high - 0.1), (r - 0.55, high), (0.0, high - 0.12)], m["case"], 18)
        tint(can, m, "black")
        around(can, "sleeve", high, 180.0 - stripe)
        view = ATLAS.uv("capend", 2 * r, 2 * r)
        paint(can, m["case"], lambda co, r=r, view=view: view(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.9)
        lean = Matrix(((1, 0, (tx - x) / high, x), (0, 1, (ty - y) / high, y), (0, 0, 1, 0), (0, 0, 0, 1)))
        can.data.transform(lean)
        parts.append(smoothed(can, 50.0))
    return parts


def ceramics(m):
    parts = []
    for x, y, w, deep, high in L.CERAMICS:
        ring = [(x + px, y + py) for px, py in rounded(0.0, 0.0, w, deep, deep / 2 - 0.05, 2)]
        rows = [[(px, py, z) for px, py in (inset(ring, by) if by else ring)] for by, z in ((0.45, 0.8), (0.0, 1.5), (0.0, high - 0.8), (0.5, high))]
        parts.append(smoothed(tint(capped(strip("ceramic", rows, m["case"], closed=True), len(ring)), m, "ceramic"), 60.0))
    x, y, r, high = L.DROP
    drop = lathe("drop", [(0.5 * r, high - 4.9), (0.95 * r, high - 3.9), (r, high - 2.6), (0.8 * r, high - 1.0), (0.4 * r, high - 0.2), (0.0, high)], m["case"], 12)
    parts.append(moved(smoothed(tint(drop, m, "drop"), 60.0), x, y, 0.0))
    return parts + [wire(m, [(x + s * 0.7, y, 1.6), (x + s * 1.6, y - 0.6, 0.0)], 0.3) for s in (-1, 1)]


def half_round(name, profile, mat, sides=6):
    """The upper part of a turned thing along z from (radius, z) points, open below once lying: seen all round from above."""
    span = math.radians(230.0)
    rows = [[(r * math.cos(a), r * math.sin(a), z) for a in [math.pi - span / 2 + span * k / sides for k in range(sides + 1)]] for r, z in profile]
    return strip(name, rows, mat)


def resistors(m):
    """Each a blue body, wider at its two ends, its bands round it, and its wires bent down into the board."""
    parts, R = [], L.RESISTOR
    e, r, w = R["ends"], R["r"], R["waist"]
    profile = ((0.45, -e), (r * 0.9, -e + 0.25), (r, -e + 0.7), (r, -e + 1.4), (w, -e + 1.9), (w, e - 1.9), (r, e - 1.4), (r, e - 0.7), (r * 0.9, e - 0.25), (0.45, e))
    view = ATLAS.uv("bands", 2 * e, 4.0)

    def round_it(co):
        """How far round its side a point is from its top: -1 to 1."""
        sine = co.y / max(0.46, math.hypot(co.x, co.y))
        return max(-1.0, min(1.0, math.asin(max(-1.0, min(1.0, sine))) / 1.57))
    for x, y, along, apart, kind in L.RESISTORS:
        part = half_round("resistor", profile, m["case"])
        paint(part, m["case"], lambda co, kind=kind: view(co.z + e, kind + 0.5 + 0.47 * round_it(co)), lambda c, n, k: True)
        parts.append(smoothed(lying(part, x, y, R["z"], along), 60.0))
        for s in (-1, 1):
            path = [(s * (e - 0.1), R["z"]), (s * (apart / 2 - 0.35), R["z"]), (s * apart / 2, R["z"] - 0.4), (s * apart / 2, 0.0)]
            parts.append(wire(m, [(x, y + a, z) if along else (x + a, y, z) for a, z in path], 0.32))
    return parts


def diode(m):
    x, y, apart, half, r = L.DIODE
    body = smoothed(lying(tint(half_round("diode", ((0.4, -half), (r, -half + 0.1), (r, half - 0.1), (0.4, half)), m["case"]), m, "black"), x, y, 1.4, 0), 40.0)
    band = lying(tint(half_round("band", ((r + 0.03, 1.2), (r + 0.03, 1.8)), m["case"]), m, "silver"), x, y, 1.4, 0)
    wires = [wire(m, [(x + s * half, y, 1.4), (x + s * (apart / 2 - 0.3), y, 1.4), (x + s * apart / 2, y, 1.0), (x + s * apart / 2, y, 0.0)], 0.4) for s in (-1, 1)]
    return [body, band] + wires


def coil(m):
    """The coil in its heat-shrunk sleeve, drawn in at its waist."""
    part = tint(lathe("coil", L.COIL["profile"], m["case"], 20), m, "black")
    paint(part, m["case"], lambda co: ATLAS.uv("coil", 6.2, 6.2)(co.x + 3.1, 3.1 - co.y), lambda c, n, kind: n.z > 0.95)
    return [moved(smoothed(part, 50.0), *L.COIL["at"], 0.0)]


def regulator(m):
    R = L.REGULATOR
    (x0, x1), (y0, y1, top) = R["x"], R["body"]
    parts = [printed(block(m, square(x0, x1, y0, y1), 0.0, top, "black", 0.35), m, "regulator", x0, x1, y0, y1)]
    t0, t1, high = R["tab"]
    hx, hy, hr = R["hole"]
    tab = [(x0, t0), (x1, t0), (x1, t1 - 2.0), (x1 - 0.5, t1 - 1.6), (x1, t1 - 1.2), (x1, t1), (x0, t1), (x0, t1 - 1.2), (x0 + 0.5, t1 - 1.6),
           (x0, t1 - 2.0)]
    parts.append(block(m, tab, 0.0, high, "tab", 0.12, "tab"))
    parts.append(moved(tint(disc("tab_hole", hr, m), m, "hole"), hx, hy, high + 0.03))
    for x in R["legs"]:
        parts.append(wire(m, [(x, y0 + 0.2, 2.4), (x, y0 - 1.6, 2.4), (x, y0 - 2.6, 1.7), (x, y0 - 3.4, 0.0)], 0.62))
    (x, y), r, (z0, z1) = L.TRANSISTOR["at"], L.TRANSISTOR["r"], L.TRANSISTOR["z"]
    ring = [(x + r * math.cos(a), y + r * math.sin(a)) for a in [math.radians(-215 + 250 * k / 8) for k in range(9)]]
    return parts + [smoothed(block(m, ring, z0, z1, "black", 0.2, "transistor"), 40.0)]


def disc(name, r, m, count=16):
    flat = [(r * math.cos(2 * math.pi * k / count), r * math.sin(2 * math.pi * k / count), 0.0) for k in range(count)]
    return capped(strip(name, [flat, [(x, y, 0.001) for x, y, _ in flat]], m["case"], closed=True), count)


def small_parts(m):
    """The crystal, the two switches' boxes, the lamp unlit, the EXT header."""
    (x, y), (w, h) = L.CRYSTAL["at"], L.CRYSTAL["size"]
    fw, fh = L.CRYSTAL["foot"]
    top = L.CRYSTAL["height"]
    can = block(m, rounded(x, y, w, h, h / 2 - 0.02, 6), 0.3, top, "tab", 0.35, "crystal")
    parts = [block(m, rounded(x, y, fw, fh, fh / 2 - 0.02, 6), 0.0, 0.6, "silver", 0.1, "foot"), smoothed(printed(can, m, "crystal", x - w / 2, x + w / 2, y - h / 2, y + h / 2), 40.0)]
    s = L.BUTTONS["size"] / 2
    for name in ("reset", "power"):
        bx, by = L.BUTTONS[name]
        box = block(m, square(bx - s, bx + s, by - s, by + s), 0.0, L.BUTTONS["height"], "black", 0.15, "switch")
        parts.append(printed(box, m, "switch", bx - s, bx + s, by - s, by + s))
    parts.append(moved(lamp(m, "led"), *L.LED["at"], 0.0))
    (x0, x1), (y0, y1) = L.EXT["x"], L.EXT["y"]
    edge = (x0 - 1.27, x1 + 1.27, y0 - 1.27, y1 + 1.27)
    parts.append(printed(block(m, square(*edge), 0.0, L.EXT["base"], "black", 0.1, "ext"), m, "ext", *edge))
    return parts + [post(m, px, y0 + 2.54 * k, L.EXT["base"] - 0.2, L.EXT["pin"]) for k in range(8) for px in (x0, x1)]


def post(m, x, y, z0, z1):
    return block(m, square(x - 0.3, x + 0.3, y - 0.3, y + 0.3), z0, z1, "gold", 0.12, "post")


def lamp(m, tone, grow=0.0):
    """LED1 about its foot: a 3 mm lamp, its rim at the board."""
    r, rim, high = L.LED["r"] + grow, L.LED["rim"] + grow, L.LED["height"] + grow
    dome = [(r * math.cos(a), high - r + r * math.sin(a)) for a in [math.radians(18 * k) for k in range(1, 5)]]
    return smoothed(tint(lathe("led", [(rim, 0.4), (rim, 1.4), (r, 1.5), (r, high - r)] + dome + [(0.0, high)], m["case"], 14), m, tone), 50.0)


# ---- Along the back edge ------------------------------------------------------------------------------------------------------

def faced(obj, m, region, x0, x1, high):
    """Its faces that look back (+y) take the region, seen from behind: its left is x1."""
    view = ATLAS.uv(region, x1 - x0, high)
    paint(obj, m["case"], lambda co: view(x1 - co.x, high - co.z), lambda c, n, kind: n.y > 0.9)
    return obj


def power_jack(m):
    x0, x1 = L.DC["x"]
    f0, f1, top = L.DC["front"]
    b0, b1, low = L.DC["base"]
    r, z, near = L.DC["barrel"]
    cx = (x0 + x1) / 2
    parts = [faced(block(m, square(x0, x1, f0, f1), 0.0, top, "plastic", 0.3), m, "dcface", x0, x1, top),
             block(m, square(x0 + 0.5, x1 - 0.5, b0, b1), 0.0, low, "plastic", 0.2)]
    ring = [(cx + r * math.cos(a), z + r * math.sin(a)) for a in [math.radians(-20 + 220 * k / 10) for k in range(11)]]
    barrel = solid("barrel", [[(x, y, h) for x, h in ring] for y in (near, f0 + 0.1)], m["case"])
    parts.append(smoothed(tint(barrel, m, "plastic"), 40.0))
    half, high = L.DC["lug"]
    eye = [(cx + 2.0 * math.cos(a), high - 1.6 + 2.0 * math.sin(a)) for a in [math.radians(-40 + 260 * k / 8) for k in range(9)]]
    lug = [(cx - half, 0.0), (cx + half, 0.0), (cx + half, high - 3.2)] + eye + [(cx - half, high - 3.2)]
    parts.append(tint(solid("lug", [[(x, y, h) for x, h in lug] for y in (near - 0.5, near)], m["case"]), m, "silver"))
    hole = [(cx + 0.8 * math.cos(a), near - 0.53, high - 1.6 + 0.8 * math.sin(a)) for a in [2 * math.pi * k / 10 for k in range(10)]]
    parts.append(tint(capped(strip("lug_hole", [[(x, y + 0.001, h) for x, y, h in hole], hole], m["case"], closed=True), 10), m, "hole"))
    return parts


def s_video(m):
    """S-Video: a steel shield over its black body, whose face stands behind it."""
    (x0, x1), (y0, y1), top = L.SVIDEO["x"], L.SVIDEO["y"], L.SVIDEO["height"]
    shield = printed(block(m, square(x0, x1, y0, y1), 0.9, top, "tab", 0.3), m, "svideo", x0, x1, y0, y1)
    fx0, fx1, back, high = L.SVIDEO["face"]
    under = block(m, square(x0 + 0.4, x1 - 0.4, y0 + 0.4, y1), 0.0, 1.0, "black", 0.1)
    return [shield, under, faced(block(m, square(fx0, fx1, y1 - 0.3, back), 0.0, high, "black", 0.3), m, "svface", fx0, fx1, high)]


def rca(m, tone):
    """An RCA jack: its housing open along its top, where its middle pin shows, and its bright barrel out of the back."""
    R, x = L.RCA, L.RCA["at"][tone]
    (y0, y1), half, n, top = R["y"], R["half"], R["notch"], R["top"]
    step, deck = R["step"]
    parts = [block(m, square(x + a, x + b, y0, y1), 0.0, top, tone, 0.25) for a, b in ((-half, -n), (n, half))]
    parts += [block(m, square(x - n - 0.1, x + n + 0.1, step, y1 - 0.2), 0.0, deck, tone, 0.2),
              block(m, square(x - n - 0.1, x + n + 0.1, y0 + 1.2, step + 0.1), 0.0, R["low"], tone, 0.1),
              wire(m, [(x, y0 + 2.4, 0.0), (x, y0 + 2.4, 8.3)], 0.35)]
    r, z, end = R["barrel"]
    lip = R["lip"]
    barrel = lathe("barrel", [(r, 0.0), (r, end - y1 - 1.3), (lip, end - y1 - 0.9), (lip, end - y1 - 0.3), (lip - 0.4, end - y1), (0.0, end - y1)], m["case"], 24)
    tint(barrel, m, "silver")
    barrel.data.transform(Matrix.Rotation(math.radians(-90.0), 4, "X"))        # its axis from z to y, y to -z
    around_barrel(barrel)
    view = ATLAS.uv("rcaface", 2 * lip, 2 * lip)
    paint(barrel, m["case"], lambda co: view(lip - co.x, lip - co.z), lambda c, p, kind: p.y > 0.9)
    parts.append(moved(smoothed(barrel, 50.0), x, y1, z))
    for rr, t, by in ((R["ring"], tone, 0.02), (R["hole"], "hole", 0.04)):
        face = [(x + rr * math.cos(a), end + by, z + rr * math.sin(a)) for a in [-2 * math.pi * k / 18 for k in range(18)]]
        parts.append(tint(capped(strip("ring", [[(px, py - 0.001, pz) for px, py, pz in face], face], m["case"], closed=True), 18), m, t))
    return parts


def around_barrel(obj):
    """The strip of bright metal round a barrel lying along y: from its left side over its top."""
    view, mesh = ATLAS.uv("chrome", 360.0, 1.0), obj.data
    for p in mesh.polygons:
        if p.normal.y > 0.9:
            continue
        middle = math.degrees(math.atan2(p.center.z, -p.center.x)) % 360.0
        for li in p.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            a = math.degrees(math.atan2(co.z, -co.x))
            mesh.uv_layers.active.data[li].uv = view(min(359.0, max(1.0, middle + (a - middle + 180.0) % 360.0 - 180.0)), 0.5)
    return obj


def isp(m):
    """The blue ISP header: four walls, a notch in the front one, six pins."""
    (x0, x1), (y0, y1), top, w = L.ISP["x"], L.ISP["y"], L.ISP["height"], L.ISP["wall"]
    n0, n1, low = L.ISP["notch"]
    boxes = [(x0, x1, y1 - w, y1, top), (x0, x0 + w, y0 + w, y1 - w, top), (x1 - w, x1, y0 + w, y1 - w, top),
             (x0, n0, y0, y0 + w, top), (n1, x1, y0, y0 + w, top), (n0, n1, y0, y0 + w, low)]
    parts = [block(m, square(*b[:4]), 0.2, b[4], "blue", 0.12) for b in boxes]
    parts.append(block(m, square(x0 + w, x1 - w, y0 + w, y1 - w), 0.2, L.ISP["floor"], "blue_dark", 0.05))
    return parts + [post(m, x, y, L.ISP["floor"] - 0.1, L.ISP["pin"]) for x in L.ISP["pins"][0] for y in L.ISP["pins"][1]]


def sd_socket(m):
    """The SD card's socket: a steel shell open at the back, cut away in an arc over the card."""
    (x0, x1), (y0, y1), (z0, z1) = L.SD["x"], L.SD["y"], L.SD["z"]
    cx, a, b = L.SD["arc"]
    arc = [(cx + a * math.cos(t), y1 - b * math.sin(t)) for t in [math.pi * k / 14 for k in range(15)]]
    outline = [(x0, y0), (x1, y0), (x1, y1)] + arc + [(x0, y1)]
    shell = solid("shell", [[(x, y, z) for x, y in outline] for z in (z1 - 0.25, z1)], m["case"])
    parts = [printed(tint(shell, m, "tab"), m, "shell", x0, x1, y0, y1)]
    for box in ((x0, x0 + 0.3, y0, y1), (x1 - 0.3, x1, y0, y1), (x0, x1, y0, y0 + 0.3)):
        parts.append(block(m, square(*box), z0, z1 - 0.2, "tab", 0.02))
    parts.append(block(m, square(x0 + 0.4, x1 - 0.4, y0 - 0.5, y0), 0.0, 1.7, "black", 0.1))
    for x in (24.3, 26.8, 29.3, 31.1, 32.7, 34.3, 36.8, 39.2, 41.6, 43.4, 46.5):
        parts.append(block(m, square(x - 0.35, x + 0.35, y0 - 2.2, y0 - 0.4), 0.0, 0.5, "solder", 0.15))
    return parts


def sd_card(m):
    """The SD card about the middle of its outer edge, its label up."""
    w, h, t = L.SD["card"]
    ring = [(-w / 2, -h), (w / 2 - 2.6, -h), (w / 2, -h + 2.6), (w / 2, 0.0), (-w / 2, 0.0)]
    return printed(block(m, ring, 0.0, t, "card", 0.25, "card"), m, "card", -w / 2, w / 2, -h, 0.0)


def standing(m):
    """Everything on the board but what moves."""
    groups = (chip(m), encoder(m), capacitors(m), ceramics(m), resistors(m), diode(m), coil(m), regulator(m), small_parts(m), power_jack(m), s_video(m),
              rca(m, "yellow"), rca(m, "red"), isp(m), sd_socket(m), port(m, L.PORTS["at"][0], False), port(m, L.PORTS["at"][1], True))
    return [part for group in groups for part in group]
