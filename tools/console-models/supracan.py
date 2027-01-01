"""The console theme's Super A'Can system model (godot/themes/console/models/systems/supracan.glb): Funtech's Super A'Can, its controller plugged
in in front of it (supracan_pad.py).

Built in Blender from supracan_layout.py's measurements. The body is a skin through its outlines, one height above another, under a sheet for its
top, which falls to the front past a crease; the raised panel has POWER, EJECT and RESET in their wells; the housing behind it is an arch, cut
across by the valley the flap is in. The block in the front has the hollow with the two ports; the blocks at the sides, the expansion's cover (on
the right) and plain plastic. The back has its row of vents, cut through the top edge, and the sockets in their notch.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (shrunk to nothing until it's needed), the flap (hinged at its
back edge), POWER's slide, EJECT, RESET, and the controller's D-pad, Y, X, B, A and START.

The `focused` clip (8 s, looping) plays a game: the cartridge (a made-up game) appears over the slot, turns once to show its label and drops in,
pushing the flap down; POWER slides on; START, then the D-pad and the four buttons are played; RESET, POWER off, then EJECT pushes the cartridge
up and it rises out and goes, the flap springing shut. The power light stays dark: no photograph found shows it lit, and its LED is clear.

Two materials (case, gloss) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/supracan_print.py artifacts/made-up-games artifacts/supracan
    blender -b --factory-startup --python tools/console-models/supracan.py -- artifacts/supracan godot/themes/console/models/systems/supracan.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import supracan_layout as L  # noqa: E402
import supracan_pad  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, spread, wall  # noqa: E402
from mega_drive_cartridge import box, join  # noqa: E402
from relief import lathe, shade, strip  # noqa: E402
from supracan_kit import ATLAS, flat, hole, printed, raised, sheet, tint, walled  # noqa: E402

ROUGHNESS = dict(case=0.6, gloss=0.3)
G, H = L.GROOVE, L.HOUSING


def top(x, y):
    return L.top(y)


# ---- The body --------------------------------------------------------------------------------------------------------------------

FRONT_X = [-G, *spread(-58.0, 58.0, 11.6), G]
SIDE_Y = (41.0, L.CREASE, 49.0, 80.0, L.SIDES["y"][0], 160.0, L.SIDES["y"][1])
BENDS = (128.0, 144.0, 157.0, 170.0, 185.0, 199.0)          # where the body's top and the housing's sides have points in common, along their curve
LOW = ((0.0, 3.6), (1.0, 1.3), (4.0, 0.2))                  # the underside's rounded edge: how high over L.FOOT, and how far in
BACK_X = (L.VENTS["x"], 40.0, L.NOTCH["x"][1], -20.0, -L.VENTS["x"], L.NOTCH["x"][0])


def outline(z, d=0.0):
    """The body's outline at a height, moved in by d: anticlockwise from the front's left, the same count at every height."""
    half, nose, r = L.between(L.SIDE, z) - d, L.between(L.NOSE, z) + d, L.CORNER - d
    back = L.BACK - d
    front = lambda x: nose + L.bow(x)  # noqa: E731
    arc = lambda cx, cy, a0: [(cx + r * math.cos(math.radians(a0 + a)), cy + r * math.sin(math.radians(a0 + a))) for a in (0, 22.5, 45, 67.5, 90)]  # noqa: E731
    low = front(half - r) + r
    sides = [y for y in SIDE_Y]
    return ([(x, front(x)) for x in FRONT_X] + arc(half - r, low, -90) + [(half, y) for y in sides] + arc(half - r, back - r, 0)
            + [(x, back) for x in BACK_X] + arc(r - half, back - r, 90) + [(-half, y) for y in reversed(sides)] + arc(r - half, low, 180))


def body(m):
    """The skin from the top's rounded edge to the underside, without what the block, the vents and the sockets' notch take out of it."""
    r, rows = L.SOFT, []
    for a in (90.0, 60.0, 30.0, 0.0):                       # the rounded edge, the underside's first
        s, c = math.sin(math.radians(90 - a)), math.cos(math.radians(90 - a))
        rows.append([(x, y, L.top(y) - r * (1 - s)) for x, y in outline(53.0, r * (1 - c))])
    low = [[(x, y, z + L.FOOT[y > 205.0]) for x, y in outline(z, d)] for z, d in LOW]
    rows = low + [[(x, y, z) for x, y in outline(z)] for z in (L.SEAM, L.NOTCH["high"], L.VENTS["foot"])] + rows
    place = rows[0]
    count = len(place)

    def keep(row, k):
        (x0, y0), (x1, y1) = place[k][:2], place[(k + 1) % count][:2]
        if y0 < 20.0 and y1 < 20.0 and abs(x0 + x1) / 2 < G:
            return row >= 5                                 # behind the block
        if y0 > 220.0 and y1 > 220.0:
            x = (x0 + x1) / 2
            if abs(x) < L.VENTS["x"] and row >= 5:
                return False
            return not (L.NOTCH["x"][0] < x < L.NOTCH["x"][1] and row < 4)
        return True
    skin = walled(strip("skin", rows, m["case"], closed=True, keep=keep), m["case"])
    lowest = [(x, y) for x, y, _ in rows[0]]
    under = sheet(lowest, [], m["case"], lambda x, y: L.FOOT[y > 205.0], lines=[[(-97, 205.0), (97, 205.0)], [(-97, 205.1), (97, 205.1)]])
    under.data.flip_normals()
    plate = tint(box("plate", -78.0, 78.0, 6.0, 222.0, L.FOOT[1], 12.0, m["case"]), m["case"], "under")
    return [skin, tint(under, m["case"], "under"), plate]


def cover(m):
    """The top of the body: round the panel and the housing, short of the vents."""
    edge = outline(53.0, L.SOFT)
    v = L.VENTS
    back = L.BACK - L.SOFT
    edge = [q for q in edge if not (abs(q[0]) < v["x"] - 0.1 and q[1] > back - 0.1)]
    k = next(i for i, q in enumerate(edge) if abs(q[0] - v["x"]) < 0.01 and q[1] > back - 0.1)
    edge[k + 1:k + 1] = [(v["x"], v["y"]), (-v["x"], v["y"])]
    panel = rect(-G, G, L.PANEL["y"][0], H["y"][0])
    house = rect(-H["x"], H["x"], *H["y"])
    lines = [[(-99.0, y), (99.0, y)] for y in (22.0, L.CREASE - 4.0, L.CREASE - 1.5, L.CREASE + 1.5, L.CREASE + 4.0)]
    lines += [[(-99.0, y), (99.0, y)] for y in BENDS]
    lines += [[(-G - 2.5, 56.0), (G + 2.5, 56.0)], [(-99.0, 219.0), (99.0, 219.0)]]
    part = sheet(edge, [panel, house], m["case"], top, lines=lines, step=13.0)
    return printed(part, m["case"], "top")


def vents(m):
    """The row of vents, cut through the back's top edge: the plastic between them, and dark in them."""
    v, out = L.VENTS, []
    r, y0, foot = L.SOFT, v["y"], v["foot"]
    edge = [(y0, L.top(y0))]
    for a in (0.0, 30.0, 60.0, 90.0):
        y = L.BACK - r * (1 - math.sin(math.radians(a)))
        edge.append((y, L.top(y) - r * (1 - math.cos(math.radians(a)))))
    edge.append((L.BACK, foot))
    first = -v["pitch"] * (v["count"] - 1) / 2
    slots = [(first + v["pitch"] * k - v["wide"] / 2, first + v["pitch"] * k + v["wide"] / 2) for k in range(v["count"])]
    ends = [-v["x"], *(x for slot in slots for x in slot), v["x"]]
    for a, b in zip(ends[0::2], ends[1::2]):
        out.append(walled(wall("tooth", [[(x, y, z) for x in (a, b)] for y, z in edge], m["case"], (0.0, 1.0, 1.0)), m["case"]))
        for x, way in ((a, -1.0), (b, 1.0)):
            if abs(x) < v["x"] - 0.1:
                out.append(flat([([(x, y, z) for y, z in edge] + [(x, y0, foot)], (way, 0.0, 0.0))], m["case"], "inside"))
    for a, b in slots:
        out.append(flat([([(a, y0, foot), (b, y0, foot), (b, y0, L.top(y0)), (a, y0, L.top(y0))], (0.0, 1.0, 0.0))], m["case"], "dark"))
        out.append(flat([(rect3(a, b, y0, L.BACK, foot), (0.0, 0.0, 1.0))], m["case"], "ramp"))
    return out


def rect3(x0, x1, y0, y1, z):
    return [(x, y, z) for x, y in rect(x0, x1, y0, y1)]


# ---- The housing and the panel -----------------------------------------------------------------------------------------------------

ACROSS = [H["x"] * math.sin(math.radians(a)) for a in range(-90, 91, 10)]
VALLEY = L.valley_half()
WITHIN = [VALLEY * math.sin(math.radians(a)) for a in range(-90, 91, 10)]


def arched(x, y):
    return L.top(y) + L.arch(min(H["x"], max(-H["x"], x)))


def crest(x, foot, way, over=0.0):
    """The y of a wall's crest: it leans away from its foot as it rises from over, way (-1 or 1)."""
    return foot + way * H["lean"] * (L.arch(min(H["x"], max(-H["x"], x))) - over) / L.ARCH


def housing(m):
    """The arch, its four leaning walls with their rounded crests, the valley between them and the slot's walls."""
    (front, back), (near, far) = H["y"], L.VALLEY["y"]
    over, case = L.VALLEY["over"], m["case"]
    out = []
    lines = {}
    for name, xs, foot, way, lift, floor in (("front", ACROSS, front, 1, 0.0, lambda y: L.top(y) - 0.4), ("back", ACROSS, back, -1, 0.0, lambda y: L.top(y) - 0.1),
                                             ("near", WITHIN, near, -1, over, lambda y: L.top(y) + over), ("far", WITHIN, far, 1, over, lambda y: L.top(y) + over)):
        rows = [[(x, foot, floor(foot)) for x in xs]]
        for drop, into in ((1.8, 0.0), (0.85, 0.3), (0.25, 0.9), (0.0, 1.9)):       # the crest's round, smaller where the wall runs out
            row = []
            for x in xs:
                size = min(1.0, (L.arch(x) - lift) / 4.0) if abs(x) < xs[-1] - 1e-6 else 0.0
                y = crest(x, foot, way, lift) + way * into * size
                row.append((x, y, arched(x, y) - drop * size))
            rows.append(row)
        lines[name] = [(x, y) for x, y, _ in rows[-1]]
        out.append(printed(wall(name, rows, case, (0.0, -way, 0.25)), case, "top"))
    edge = lines["front"] + lines["back"][::-1]
    opening = lines["near"] + lines["far"][::-1]
    across = [[(x, H["y"][0] - 2.0), (x, H["y"][1] + 2.0)] for x in ACROSS[1:-1]]
    roof = sheet(edge, [opening], case, arched, lines=across + [[(-H["x"], y), (H["x"], y)] for y in BENDS])
    out.append(printed(roof, case, "top"))
    slot = soft(*L.SLOT["rect"], L.SLOT["r"], 4)
    x0, x1, y0, y1 = L.SLOT["rect"]
    slot = [(x, y) for x, y in slot if y < (y0 + y1) / 2] + [(x1, y1), (x0, y1)]
    start = min(range(len(slot)), key=lambda k: math.atan2(slot[k][1] - (y0 + y1) / 2, slot[k][0]))
    slot = slot[start:] + slot[:start]
    bed = lambda x, y: L.top(y) + over  # noqa: E731
    out.append(printed(sheet([(-VALLEY, near), (VALLEY, near), (VALLEY, far), (-VALLEY, far)], [slot], case, bed), case, "top"))
    for s in (-1, 1):                                       # the slivers of arch level with the valley, past its walls' ends
        out.append(flat([([(s * VALLEY, near, bed(0, near)), (s * VALLEY, far, bed(0, far)), (s * (VALLEY - 0.2), far, bed(0, far)),
                           (s * (VALLEY - 0.2), near, bed(0, near))], (0, 0, 1))], case, "case"))
    out.append(tint(hole(slot, bed, 50.0, case), case, "inside"))
    out.append(tint(hole(slot, lambda x, y: 50.0, L.SLOT["floor"], case), case, "slot"))
    out.append(flat([(rect3(x0, x1, y0, y1, L.SLOT["floor"]), (0, 0, 1))], case, "dark"))
    return out


def panel(m):
    """The raised panel and its wells."""
    case, high = m["case"], L.PANEL["high"]
    y0, y1 = L.PANEL["y"]
    wells = [soft(*r, 1.2, 3) for r in (L.EJECT["rect"], L.RESET["rect"], L.POWER["well"])]
    edge = [(-G, y1), (-G, y0), *((x, y0) for x in spread(-G, G, 14.0)[1:-1]), (G, y0), (G, y1)]
    inner = [(-G + 0.7, y1), (-G + 0.7, y0 + 0.7), *((x, y0 + 0.7) for x in spread(-G, G, 14.0)[1:-1]), (G - 0.7, y0 + 0.7), (G - 0.7, y1)]
    rows = [[(x, y, L.top(y) - 0.3) for x, y in edge], [(x, y, high - 0.7) for x, y in edge], [(x, y, high) for x, y in inner]]
    sides = printed(strip("sides", rows, case), case, "top")
    sides.name = "panel_sides"                              # a pixel wide in the grid: lit() keeps it from breaking into dashes
    lines = [[(-71.0, y), (71.0, y)] for y in (64.0, 82.0, 103.0, 108.0)]
    face = printed(sheet(inner, wells, case, lambda x, y: high, lines=lines, step=12.0), case, "top")
    holes = [tint(hole(w, lambda x, y: high, L.WELL, case), case, "well_wall") for w in wells]
    floors = [flat([([(x, y, L.WELL) for x, y in w], (0, 0, 1))], case, "gap") for w in wells]
    return [sides, face, *holes, *floors]


# ---- The front ---------------------------------------------------------------------------------------------------------------------

def face_y(x):
    """The block's front at x."""
    return L.bow(x) - 2.8


def block(m):
    """The block under the front: its bowed face round the hollow, its ledge against the body, its ends."""
    case, half, high, r = m["case"], L.BLOCK["x"], L.BLOCK["high"], L.BLOCK["soft"]
    mouth, (z0, z1) = L.HOLLOW["x"], L.HOLLOW["z"]
    xs = [-half + r, *spread(-mouth, mouth, 11.68), half - r]
    plan = lambda d: [(-half + d, 9.0), (-half + d, face_y(half) + r), *((x, face_y(x) + d) for x in xs), (half - d, face_y(half) + r), (half - d, 9.0)]  # noqa: E731
    levels = ((0.0, 0.4), (0.6, 0.0), (z0, 0.0), (L.SEAM + 1.0, 0.0), (z1, 0.0), (high - r, 0.0), (high - 0.5 * r, 0.14 * r), (high - 0.14 * r, 0.5 * r), (high, r))
    rows = [[(x, y, z) for x, y in plan(d)] for z, d in levels]

    def keep(row, k):
        return not (row in (2, 3) and abs(rows[0][k][0]) < mouth + 0.1 and abs(rows[0][k + 1][0]) < mouth + 0.1)
    shell = walled(strip("block", rows, case, keep=keep), case)
    ledge = plan(r)
    ledge = [(x, y) for x, y in ledge if y < 9.0]
    ledge = [(-half + r, 9.0), *ledge, (half - r, 9.0)]
    shelf = tint(sheet(ledge, [], case, lambda x, y: high, step=14.0), case, "case")
    under = flat([([(x, y, 0.0) for x, y in ledge] + [(half - r, 42.0, 0.0), (r - half, 42.0, 0.0)], (0, 0, -1))], case, "under")
    return [shell, shelf, under]


def hollow(m):
    """The hollow the ports are in: its sloping floor, its ends, its roof and its back wall."""
    case, mouth, (z0, z1), back = m["case"], L.HOLLOW["x"], L.HOLLOW["z"], L.HOLLOW["back"]
    half, low, head = L.HOLLOW["inner"]
    outer, inner = spread(-mouth, mouth, 11.68), spread(-half, half, 2 * half / 10)
    lip = lambda z: [(x, face_y(x), z) for x in outer]  # noqa: E731
    floor = [lip(z0), [(x * 0.985, face_y(x) + 0.7, z0 + 0.25) for x in outer], [(x, back, low) for x in inner]]
    roof = [lip(z1), [(x, back, head) for x in inner]]
    parts = [tint(wall("ramp", floor, case, (0, -0.5, 1)), case, "ramp"), tint(wall("roof", roof, case, (0, 0, -1)), case, "under")]
    for s in (-1, 1):
        parts.append(flat([([(s * mouth, face_y(mouth), z0), (s * mouth, face_y(mouth), z1), (s * half, back, head), (s * half, back, low)], (-s, -1, 0))], case, "case"))
    parts.append(printed(wall("rear", [[(x, back, z) for x in inner] for z in (low, 21.0, head)], case, (0, -1, 0)), case, "front", lambda co: (co.x, co.z)))
    return parts


def d_shape(w, low, h, d=0.0, r=2.2):
    """A 9-pin port's outline about its middle, wider at its top, anticlockwise as it's looked at from the front."""
    corners = [(-low / 2 + d, -h / 2 + d), (low / 2 - d, -h / 2 + d), (w / 2 - d, h / 2 - d), (-w / 2 + d, h / 2 - d)]
    out = []
    for k, c in enumerate(corners):
        c, p, q = Vector(c), Vector(corners[k - 1]), Vector(corners[(k + 1) % 4])
        a, b = c + (p - c).normalized() * (r - d * 0.6), c + (q - c).normalized() * (r - d * 0.6)
        out += [tuple(a * (1 - t) ** 2 + c * 2 * t * (1 - t) + b * t * t) for t in (0.0, 0.5, 1.0)]
    return out


def ports(m):
    """The ports: a black collar proud of the wall, the pins deep in it."""
    case, back, out = m["case"], L.HOLLOW["back"], []
    for s in (-1, 1):
        rows = [[(s * L.PORTS["x"] + u, y, L.PORTS["z"] + v) for u, v in d_shape(*L.PORTS["size"], d)]
                for y, d in ((back + 0.1, 0.0), (back - 1.2, 0.0), (back - 1.5, 0.3), (back - 1.5, 1.0), (back + 2.0, 1.2))]
        collar = strip("collar", rows[::-1], case, closed=True)
        out.append(tint(collar, case, "black"))
        pins = [(s * L.PORTS["x"] + u, back + 2.0, L.PORTS["z"] + v) for u, v in d_shape(*L.PORTS["size"], 1.2)]
        out.append(printed(flat([(pins, (0, -1, 0))], case, "dark"), case, "front", lambda co: (co.x, co.z)))
    return out


# ---- The sides and the back --------------------------------------------------------------------------------------------------------

def sides(m):
    """The block out of each side, and its foot under the body; the right one's outer face has the expansion's cover."""
    case, (y0, y1), high, out = m["case"], L.SIDES["y"], L.SIDES["high"], []
    for s in (-1, 1):
        def plan(z, d):
            x = L.between(L.SIDES["out"], z) - d
            line = [(90.0, y0 + d), (x - 2.0, y0 + d), (x - 0.6, y0 + d + 0.6), (x, y0 + d + 2.0), (x, 146.0), (x, 180.0), (x, y1 - d - 2.0), (x - 0.6, y1 - d - 0.6),
                    (x - 2.0, y1 - d), (90.0, y1 - d)]
            return [(s * u, v) for u, v in line]
        levels = ((0.0, 0.4), (0.6, 0.0), (L.SEAM, 0.0), (high - 2.8, 0.0), (high - 1.4, 0.38), (high - 0.38, 1.4), (high, 2.8))
        rows = [[(x, y, z) for x, y in plan(z, d)] for z, d in levels]
        part = walled(wall("side", rows, case, lambda p, s=s: Vector((s * (abs(p.x) - 80.0), (p.y - 162.0) * 0.4, 0.2))), case)
        if s > 0:
            printed(part, case, "side", lambda co: (co.y, co.z), lambda c, n, kind: n.x > 0.97)
        lid = flat([([(x, y, high) for x, y in plan(high, 2.8)], (0, 0, 1))], case, "case")
        foot = [(s * L.SIDES["foot"], y0 + 1.0), *plan(0.0, 0.4), (s * L.SIDES["foot"], y1 - 1.0)]
        base = flat([([(x, y, 0.0) for x, y in foot], (0, 0, -1)), ([(foot[0][0], y, z) for y, z in ((y0 + 1, 0), (y1 - 1, 0), (y1 - 1, 2), (y0 + 1, 2))], (-s, 0, 0)),
                     ([(x, y0 + 1, z) for x, z in ((foot[0][0], 0), (s * 90, 0), (s * 90, 9), (foot[0][0], 9))], (0, -1, 0)),
                     ([(x, y1 - 1, z) for x, z in ((foot[0][0], 0), (s * 90, 0), (s * 90, 3), (foot[0][0], 3))], (0, 1, 0))], case, "under")
        out += [part, lid, base]
    return out


def notch(m):
    """The sockets' notch in the back: its wall, its ends, its roof, and the sockets."""
    case, (x0, x1), y, high = m["case"], L.NOTCH["x"], L.NOTCH["y"], L.NOTCH["high"]
    back = L.BACK
    out = [printed(flat([([(x0, y, L.FOOT[1]), (x1, y, L.FOOT[1]), (x1, y, high), (x0, y, high)], (0, 1, 0))], case, "case"), case, "back", lambda co: (-co.x, co.z))]
    edge = [(y, L.FOOT[1]), *((back - d, z + L.FOOT[1]) for z, d in LOW), (back, high), (y, high)]
    out.append(flat([([(x0, v, z) for v, z in edge], (1, 0, 0)), ([(x1, v, z) for v, z in edge], (-1, 0, 0)), ([(x0, y, high), (x1, y, high), (x1, back, high), (x0, back, high)], (0, 0, -1))], case, "case"))
    for name in ("red", "white", "yellow"):
        rings = lathe("socket", [(4.3, 0.0), (4.3, 2.6), (3.4, 2.8), (3.4, 2.2), (1.7, 2.2), (1.7, 0.2), (0.0, 0.2)], case, 20)
        rings.data.transform(Matrix.Translation((L.SOCKETS[name], y, L.SOCKET_Z)) @ Matrix.Rotation(math.radians(-90), 4, "X"))
        tint(rings, case, "metal")
        cx = L.SOCKETS[name]
        near = lambda c: math.hypot(c.x - cx, c.z - L.SOCKET_Z)  # noqa: E731
        paint(rings, case, ATLAS.swatch("jack_" + name), lambda c, n, kind: n.y > 0.9 and 1.7 < near(c) < 3.4)
        paint(rings, case, ATLAS.swatch("dark"), lambda c, n, kind: near(c) < 1.72)
        out.append(rings)
    pin = lathe("pin", [(1.0, 0.0), (1.0, 2.4), (0.0, 2.9)], case, 10)
    pin.data.transform(Matrix.Translation((L.SOCKETS["power"], y, L.SOCKET_Z)) @ Matrix.Rotation(math.radians(-90), 4, "X"))
    return [*out, tint(pin, case, "metal")]


# ---- What moves ----------------------------------------------------------------------------------------------------------------------

def button(m, control):
    """EJECT or RESET: its top swelling across, a hollow in its middle."""
    x0, x1, y0, y1 = control["rect"]
    cx, cy, half, dish = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, control["dimple"]

    def height(x, y):
        hollow_ = max(0.0, 1 - ((x - cx) ** 2 + (y - cy) ** 2) / dish ** 2)
        return control["high"] + control["swell"] * (1 - ((x - cx) / half) ** 2) - 0.7 * hollow_
    gap = 0.5 if control["high"] < L.PANEL["high"] else 0.05    # EJECT, over the panel, fills its well: a gap as thin as the real one breaks into dots
    face = soft(x0 + gap, x1 - gap, y0 + gap, y1 - gap, 1.3, 3)
    dimple = [(cx + k * dish * math.cos(a), cy + k * dish * math.sin(a)) for k in (1.0, 0.55) for a in (math.pi * j / 9 for j in range(19))]
    parts = raised(face, L.WELL + 2.6, height, 0.8, m["case"], step=9.0 if control["swell"] else 0.0, lines=[dimple[:19], dimple[19:]])
    return printed(join(parts, "button"), m["case"], "top")


def slide(m):
    """POWER's slide, resting at OFF: a plate with a finger's ridge across it."""
    x0, x1, *_ = L.POWER["well"]
    a, b = x0 + 0.6, x1 - 0.6
    line = L.POWER["ridge"]
    low = L.WELL + 1.0
    rows = [[(x, y, z) for x in (a, b)] for y, z in ((line[0][0], low), *line, (line[-1][0], low))]
    ends = [([(x, line[0][0], low), *((x, y, z) for y, z in line), (x, line[-1][0], low)], (way, 0, 0)) for x, way in ((a, -1), (b, 1))]
    return join([tint(wall("slide", rows, m["case"], lambda p: Vector((0, (p.y - 80.0) * 0.3, 1))), m["case"], "case"), flat(ends, m["case"], "case")], "power")


def flap(m):
    """The flap in the slot, its origin on its hinge along its back edge."""
    x0, x1, y0, y1 = L.FLAP["rect"]
    edge = [(x, y) for x, y in soft(x0, x1, y0, y1, L.FLAP["r"], 4) if y < (y0 + y1) / 2]
    k = min(range(len(edge)), key=lambda i: math.atan2(edge[i][1] - (y0 + y1) / 2, edge[i][0]))
    edge = edge[k:] + edge[:k] + [(x1, y1), (x0, y1)]
    z = L.top(y1) + L.VALLEY["over"] - L.FLAP["down"]
    plate = printed(solid("flap", [[(x, y, h) for x, y in edge] for h in (z - L.FLAP["thick"], z)], m["case"]), m["case"], "top")
    hinge = Vector((0.0, y1, z))
    plate.data.transform(Matrix.Translation(-hinge))
    return plate, hinge


def cartridge(m):
    """The cartridge, standing, its face to the front, the middle of its foot at its origin: its top an arch, its foot narrower."""
    c = L.CART
    half, foot, rise, a = c["wide"] / 2, c["foot"], c["high"] - c["shoulder"], c["arch"]
    line = [(-foot[0], 0.0), (foot[0], 0.0), (foot[0], foot[1]), (half, foot[1]), (half, c["shoulder"]), (a, c["shoulder"])]
    line += [(x, c["shoulder"] + rise * (1 - (x / a) ** 2)) for x in spread(a, -a, 9.4)[1:-1]]
    line += [(-a, c["shoulder"]), (-half, c["shoulder"]), (-half, foot[1]), (-foot[0], foot[1])]
    t = c["thick"] / 2
    rings = [[(x, y, z) for x, z in (inset(line, d) if d else line)] for y, d in ((t, 0.9), (t - 0.9, 0.0), (0.9 - t, 0.0), (-t, 0.9))]
    part = tint(solid("cartridge", rings, m["case"]), m["case"], "cart")
    return printed(part, m["case"], "face", lambda co: (co.x, co.z), lambda p, n, kind: n.y < -0.9)


# ---- The focused clip ----------------------------------------------------------------------------------------------------------------

ABOVE = 46.0                 # how far over its seat the cartridge appears: wholly over the housing


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def timeline(f):
    if f < 6 or f >= 222:
        cart = Pose(scale=HIDDEN)
    elif f < 16:
        cart = Pose(z=ABOVE, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 15)))
    elif f < 32:
        cart = Pose(z=ABOVE + 6.0 * math.sin(math.pi * phase(f, 16, 32)), spin=360.0 * smooth(phase(f, 16, 32)))
    elif f < 44:
        cart = Pose(z=ABOVE * (1 - ease_in(phase(f, 32, 44))))
    elif f < 198:
        cart = Pose(z=1.4 * math.exp(-(f - 44) / 3.0) * abs(math.sin(math.pi * (f - 44) / 5.0)))
    elif f < 212:
        cart = Pose(z=ABOVE * ease_out(phase(f, 198, 212)))
    else:
        cart = Pose(z=ABOVE, scale=max(HIDDEN, 1 - ease_in(phase(f, 212, 222))))
    down = smooth(phase(f, 33, 36.5)) * (1 - back_out(phase(f, 207, 212), 1.6))
    on = smooth(phase(f, 50, 54)) * (1 - smooth(phase(f, 186, 190)))
    poses = {"cartridge": cart, "flap": Pose(pitch=90.0 * down), "power": Pose(y=L.POWER["travel"] * on),
             "eject": Pose(z=-1.8 * tap(f, 194, 3)), "reset": Pose(z=-1.4 * tap(f, 176, 3)), "start": Pose(z=-1.0 * tap(f, 62, 3))}
    t = phase(f, 72, 170)
    wave = math.sin(math.pi * t)
    poses["dpad"] = Pose(pitch=7.0 * math.sin(2 * math.pi * 4 * t) * wave, roll=7.0 * math.sin(2 * math.pi * 3 * t + 0.8) * wave)
    for name, frames in (("pad_y", (80, 120, 150)), ("pad_b", (90, 106, 140, 162)), ("pad_a", (98, 128)), ("pad_x", (112, 156))):
        poses[name] = Pose(z=-1.6 * max(tap(f, f0) for f0 in frames))
    return poses


# ---- Main ----------------------------------------------------------------------------------------------------------------------------

def lit(objects):
    """Bakes the way each part faces (supracan_layout.lit) over its shade, and takes the launcher's lights' own colours out of the grey (cast)."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for k, n in enumerate(normals):
            v = max(1.0 if obj.name.startswith("panel_sides") else 0.0, layer.data[k].color[0] * L.lit(n))
            layer.data[k].color = (*(v * c for c in L.cast(n)), 1.0)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "supracan_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    console = body(m) + [cover(m)] + vents(m) + housing(m) + panel(m) + block(m) + hollow(m) + ports(m) + sides(m) + notch(m)
    controller, moving = supracan_pad.controller(m)
    everything = [smoothed(part, 38.0) for part in console] + controller + supracan_pad.cord(m)
    lid, hinge = flap(m)
    seat = Vector((0.0, sum(L.SLOT["rect"][2:]) / 2 - 1.2, L.CART["seat"]))
    parts = {"cartridge": (smoothed(cartridge(m)), seat), "flap": (smoothed(lid), hinge), "power": (smoothed(slide(m), 50.0), Vector()),
             "eject": (smoothed(button(m, L.EJECT)), Vector()), "reset": (smoothed(button(m, L.RESET)), Vector()), **moving}
    for name, (part, where) in parts.items():
        part.name, part.location = name, where
    resting = [spec[0] for name, spec in parts.items() if name != "cartridge"]
    shade(everything + resting, everything + resting, reach=24.0, strength=0.6, rays=56, ground=0.0)
    shade([parts["cartridge"][0]], [], strength=0.0)
    lit(everything + resting)
    finish("supracan", join(everything, "supracan"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "Super A'Can", shaded=True)


if __name__ == "__main__":
    main()
