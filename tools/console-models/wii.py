"""The console theme's Wii system model (godot/themes/console/models/systems/wii.glb): the white Wii of 2006 in its stand, its
remote leaning on its side.

Built in Blender from wii_layout.py's measurements, whose docstring says what the console's shapes are and how they were
measured. The case and the stand are each a solid given by its faces' planes (block()): every face a sheet of its own, cut for
the slot, the sockets and the vents, its edges and corners rounded between them. The slot's recess, the lip in it that glows,
the buttons that bend round the front's cut edge, the rubber feet on the left side and what is in the sockets are parts on
them. The stand is a trough, open behind. All are built in the console's own frame, then tipped back as the stand holds them.
The remote is wii_remote.py's. The printing is two textures (wii_print.py's). The launcher draws no shadows, so what the gaps
and hollows hold is baked into the vertex colours (relief.shade).

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH; then the model spec's fit)
holding the set; the set holding the slot's glow (three blues, one over the other, and the light it throws on its recess),
the power light lit green (over the red of standby), and the remote, which holds its own POWER, cross, A, 1, B and four
lights. What is not lit is shrunk to nothing.

The `focused` clip (10 s, looping) is the remote's: it comes up off the console's side to the viewer, presses POWER, and the
console wakes: its light turns green and the slot glows blue, breathing; the remote's four lights blink while it is looked
for, then the first stays lit and it rumbles; it plays tennis (a forehand, a backhand and a smash, a rumble at each hit), A
and the cross choose, POWER puts the console back to standby, and it goes back to lean where it was.

Five materials (case, sides, gloss, stand, remote) and two 1024² textures, within the system model budget. Run from the repo root:

    python tools/console-models/wii_print.py artifacts/wii
    blender -b --factory-startup --python tools/console-models/wii.py -- artifacts/wii godot/themes/console/models/systems/wii.glb
"""

import itertools
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wii_layout as L  # noqa: E402
import wii_remote  # noqa: E402
from amiga import paint, rounded  # noqa: E402
from card import Atlas, finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, phase, smooth, wobble  # noqa: E402
from mega_drive_cartridge import box, join, material  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402
from wii_remote import MEDIA, tint  # noqa: E402

TILT_YAW = -40.0     # degrees about the vertical: the right side comes towards the viewer
TILT_PITCH = 9.0     # degrees about the horizontal: the top tips up towards the viewer
ROUGHNESS = dict(case=0.55, sides=0.55, gloss=0.3, stand=0.42, remote=0.35)
ARC = 3                                                    # segments to a rounded edge
STEP = 11.0                                                # a face's points, apart, for the shade

SIDES = Atlas(L.ATLAS, L.SIDES)
RIGHT_UV, LEFT_UV = SIDES.uv("right", L.DEPTH, L.HEIGHT), SIDES.uv("left", L.DEPTH - L.CUT, L.HEIGHT)
TOP_UV = SIDES.uv("top", L.DEPTH, L.WIDTH)
FRONT_WIDE = L.HALF - L.BEND + L.CUT * math.sqrt(2)
FRONT_UV, BACK_UV = MEDIA.uv("front", FRONT_WIDE, L.HEIGHT), MEDIA.uv("back", L.WIDTH, L.HEIGHT)
TIP = Matrix.Translation((0.0, 0.0, L.TABLE)) @ Matrix.Rotation(-math.radians(L.LEAN), 4, "X")      # the stand's lean


# ---- A solid from its planes -----------------------------------------------------------------------------------------

class Block:
    """A convex solid, its edges rounded by r: planes is {name: (its outward direction, a point on it)}. Each face has axes: u
    to its right as it is looked at, v up it; at(name, u, v, h) is a place h out of it."""

    def __init__(self, planes, r):
        self.r, self.normals = r, {n: Vector(way).normalized() for n, (way, _) in planes.items()}
        self.reach = {n: self.normals[n].dot(Vector(p)) for n, (_, p) in planes.items()}
        self.axes = {}
        for n, normal in self.normals.items():
            u = Vector((0.0, 0.0, 1.0)).cross(normal)
            u = u.normalized() if u.length > 0.3 else Vector((1.0, 0.0, 0.0))
            self.axes[n] = (u, normal.cross(u))
        self.corners = {}                                  # the corners of the solid r smaller, by their three faces
        for trio in itertools.combinations(planes, 3):
            m = Matrix([self.normals[n] for n in trio])
            if abs(m.determinant()) > 1e-6:
                p = m.inverted() @ Vector([self.reach[n] - r for n in trio])
                if all(self.normals[n].dot(p) <= self.reach[n] - r + 1e-4 for n in planes):
                    self.corners[trio] = p

    def at(self, name, u, v, h=0.0):
        (a, b), n = self.axes[name], self.normals[name]
        return a * u + b * v + n * (self.reach[name] + h)

    def uv(self, name, p):
        a, b = self.axes[name]
        return a.dot(p), b.dot(p)

    def outline(self, name, step=STEP):
        """A face's flat part, anticlockwise, a corner every step along its sides."""
        points = [self.uv(name, p) for trio, p in self.corners.items() if name in trio]
        cu, cv = (sum(p[i] for p in points) / len(points) for i in (0, 1))
        points.sort(key=lambda p: math.atan2(p[1] - cv, p[0] - cu))
        return split(points, step)

    def sheet(self, name, mat, outline=None, holes=(), step=STEP, marks=()):
        """A face's flat part, holes cut in it; marks: lines (u, v) its shade changes along."""
        outline = outline or self.outline(name)

        def keep(u, v):
            return inside(outline, u, v) and not any(inside(h, u, v) for h in holes)
        sheet = CutSheet()
        sheet.cut([(outline, True)] + [(h, True) for h in holes] + [(line, False) for line in marks], lambda u, v: 0.0)
        sheet.fill(keep, lambda u, v: 0.0, step, clear=0.45)
        return smoothed(sheet.build(name, keep, mat, lambda u, v, h: self.at(name, u, v)))

    def edges(self, mat, skip=()):
        """Every edge's rounding but those between the pairs in skip, and every corner's."""
        parts, pairs = [], {}
        for trio, p in self.corners.items():
            for pair in itertools.combinations(trio, 2):
                pairs.setdefault(pair, []).append(p)
            normals = [self.normals[n] for n in trio]
            middle = sum(normals, Vector()).normalized()
            rim = [n0.slerp(n1, k / ARC) for n0, n1 in zip(normals, normals[1:] + normals[:1]) for k in range(ARC)]
            faces = [([p + middle * self.r, p + a * self.r, p + b * self.r], middle) for a, b in zip(rim, rim[1:] + rim[:1])]
            parts.append(smoothed(quads("corner", faces, mat), 80.0))
        for pair, ends in pairs.items():
            if len(ends) == 2 and pair not in skip:
                parts.append(self.edge(pair, *ends, mat))
        return parts

    def edge(self, pair, p, q, mat):
        """The rounding between two faces, from p to q (on the smaller solid)."""
        n0, n1 = (self.normals[n] for n in pair)
        if (q - p).dot(n0.cross(n1)) < 0:
            p, q = q, p
        count = max(1, round((q - p).length / STEP))
        rows = [[p.lerp(q, k / count) + n0.slerp(n1, a / ARC) * self.r for k in range(count + 1)] for a in range(ARC + 1)]
        return smoothed(strip("edge", rows[::-1], mat), 80.0)


def split(points, step):
    """A closed outline with a corner at least every step along its sides."""
    out = []
    for a, b in zip(points, points[1:] + points[:1]):
        count = max(1, round((Vector(b) - Vector(a)).length / step))
        out += [tuple(Vector(a).lerp(Vector(b), k / count)) for k in range(count)]
    return out


# ---- The console ------------------------------------------------------------------------------------------------------

def case_block():
    half, d, h, cut = L.HALF, L.DEPTH, L.HEIGHT, L.CUT
    (along, up) = L.HEEL
    return Block(dict(front=((0, -1, 0), (0, 0, 0)), cut=((-1, -1, 0), (-half, cut, 0)), left=((-1, 0, 0), (-half, 0, 0)),
                      back=((0, 1, 0), (0, d, 0)), right=((1, 0, 0), (half, 0, 0)), top=((0, 0, 1), (0, 0, h)),
                      foot=((0, 0, -1), (0, 0, 0)), heel=((0, up, -along), (0, d, up))), L.EDGE)


def front_u(co):
    """How far along the front, then along the cut, a place is: x on the front."""
    return co.x if co.x >= L.BEND else L.BEND - math.hypot(L.BEND - co.x, co.y)


def bent(u, z, h):
    """The place h out of the front at (u, z), round the cut's edge."""
    if u > L.BEND + 1e-4:
        return u, -h, z
    turn = math.radians(22.5)
    if u > L.BEND - 1e-4:                                    # on the edge: halfway between the two
        return L.BEND - h * math.tan(turn), -h, z
    k = math.sqrt(0.5)
    along = L.BEND - u
    return L.BEND - (along + h) * k, (along - h) * k, z


def button(name, m):
    """What stands out of the front and bends round its cut: a plate with its edges rounded, printed as the front is."""
    mat, (u0, u1, z0, z1, out) = m["case"], L.BUTTONS[name]
    e, r = min(0.35, out * 0.8), 0.7 if name != "door" else 1.2
    corner = [math.radians(a) for a in (0, 30, 60, 90)]
    shape = [(u0, z0), (L.BEND, z0)] + [(u1 - r + r * math.sin(a), z0 + r - r * math.cos(a)) for a in corner]
    shape += [(u1 - r + r * math.cos(a), z1 - r + r * math.sin(a)) for a in corner] + [(L.BEND, z1), (u0, z1)]

    def ring(by):
        return [(L.BEND if abs(u - L.BEND) < 1e-6 else p, z) for (u, _), (p, z) in zip(shape, inset(shape, by))]
    rows = [[bent(u, z, h) for u, z in (ring(by) if by else shape)] for by, h in ((0.0, -0.2), (0.0, out - e), (e * 0.3, out - e * 0.3),
                                                                               (e, out))]
    side = tint(strip(name, rows, mat, closed=True), mat, "case")
    top, sheet = ring(e), CutSheet()
    sheet.cut([(top, True), ([(L.BEND, z0 - 1.0), (L.BEND, z1 + 1.0)], False)], lambda u, z: 0.0)
    cap = sheet.build(name, lambda u, z: inside(top, u, z), mat, lambda u, z, h: bent(u, z, out))
    return [smoothed(side, 50.0), front_print(cap, m)]


def front_print(obj, m):
    paint(obj, m["case"], lambda co: FRONT_UV(front_u(co) - L.HALF + FRONT_WIDE, L.HEIGHT - co.z), lambda c, n, kind: True)
    return smoothed(obj, 30.0)


def slot(m):
    """The disc slot: its bevelled recess, the lip, the dark behind."""
    mat, S = m["case"], L.SLOT
    rings = [(L.slot_outline(S["bevel"]), 0.0), (L.slot_outline(S["bevel"] - 0.5), 0.12), (L.slot_outline(S["lip_in"]), S["deep"]),
             (L.slot_outline(), S["deep"] + S["lip"]), (L.slot_outline(), S["dark"])]
    rows = [[(x, y, z) for x, z in reversed(ring)] for ring, y in rings]
    bevel = tint(smoothed(strip("recess", rows[2::-1], mat, closed=True), 50.0), mat, "case")
    lip = tint(smoothed(strip("lip", rows[3:1:-1], mat, closed=True), 50.0), mat, "gap")
    dark = tint(strip("dark", rows[4:2:-1], mat, closed=True), mat, "dark")
    floor = quads("floor", [([(x, S["dark"], z) for x, z in L.slot_outline()], (0, -1, 0))], mat)
    return [bevel, lip, dark, tint(floor, mat, "dark")]


def glow(m, name, tone, rings):
    """The slot's light: a skin over its lip (or its recess), just clear of it."""
    middle = Vector((L.SLOT["x"], 0.0, L.HEIGHT / 2))
    rows = [[Vector((x, y, z)) - middle for x, z in reversed(ring)] for ring, y in rings]
    part = tint(smoothed(strip(name, rows[::-1], m["case"], closed=True), 50.0), m["case"], tone)
    return part, middle


def sockets(m, body):
    """What is let into the back: the vents and the sockets, each a hole with what is in it. Returns the holes, and the parts."""
    mat, B, holes, parts = m["case"], L.BACK, [], []

    def place(u, v, h):
        return body.at("back", u, v, h)

    def hole(outline, deep, wall, floor):
        holes.append(outline)
        parts.extend(well(outline, place, deep, mat, wall, floor, tint=tint))
    u0, v1, across, down, w, h = B["vents"]
    for row, column in itertools.product(range(5), range(5)):
        u, v = u0 + across * column, v1 - down * row
        hole([(u, v - h), (u + w, v - h), (u + w, v), (u, v)], 3.0, "wall", "vent")
    u0, u1, z0, z1 = B["usb"]
    hole([(u0, z0), (u1, z0), (u1, z1), (u0, z1)], 5.0, "gap", "dark")
    for k in (0, 1):                                         # two sockets, side by side: a metal frame round a dark tongue
        a = u0 + 1.0 + 7.4 * k
        for p, q, low, high, tone, out in ((a, a + 0.7, z0 + 0.9, z1 - 0.9, "metal", -0.8),
                                           (a + 5.6, a + 6.6, z0 + 0.9, z1 - 0.9, "metal", -0.8),
                                           (a, a + 6.6, z0 + 0.9, z0 + 1.7, "metal", -0.8), (a, a + 6.6, z1 - 1.7, z1 - 0.9, "metal", -0.8),
                                           (a + 1.6, a + 3.4, z0 + 2.4, z1 - 2.4, "black", -1.6)):
            parts.append(raised(m, place, p, q, low, high, out, tone))
    for name, tone, deep, tongue in (("sensor", "red", 3.0, (2.2, "dark")), ("av", "black", 4.0, (4.6, "dark")),
                                     ("mains", "black", 3.0, None)):
        u0, u1, z0, z1, cut = B[name]
        hole(L.clipped(u0, u1, z0, z1, cut), deep, tone, tone)
        if tongue:
            a = (u0 + u1) / 2 + 0.6
            parts.append(raised(m, place, a - tongue[0] / 2, a + tongue[0] / 2, z0 + 2.0, z1 - 2.6, -deep + 1.2, tongue[1]))
    u0, u1, z0, z1, _ = B["mains"]
    for k in (0, 1):                                         # its two pins, in their dark wells
        at = place((u0 + u1) / 2 - 1.8 + 5.0 * k, (z0 + z1) / 2, -2.95)
        turn = Matrix.Translation(at) @ Matrix.Rotation(math.radians(-90), 4, "X")
        pin = join([tint(lathe("pin", [(1.95, 0.0), (0.0, 0.05)], mat, 16), mat, "vent"),
                    tint(lathe("pin", [(0.6, 0.0), (0.6, 1.6), (0.0, 1.8)], mat, 8), mat, "metal")], "pin")
        pin.data.transform(turn)
        parts.append(pin)
    return holes, parts


def raised(m, place, u0, u1, v0, v1, out, tone):
    """A block in a hole, its face out from the face the hole is in."""
    a, b = place(u0, v0, out - 3.0), place(u1, v1, out)
    return tint(box("block", *(f(a[i], b[i]) for i in range(3) for f in (min, max)), m["case"]), m["case"], tone)


def feet(m, body):
    """The rubber feet it lies on, out of its left side."""
    mat, out, parts = m["case"], L.FEET["out"], []
    for y0, y1, z0, z1 in L.FEET["at"]:
        rings = [[body.at("left", u, v, h) for u, v in rounded(-(y0 + y1) / 2, (z0 + z1) / 2, y1 - y0 - 2 * by, z1 - z0 - 2 * by, 1.2, 3)]
                 for by, h in ((0.0, -0.2), (0.0, out - 0.9), (0.3, out - 0.3), (0.9, out))]
        side = strip("foot", rings, mat, closed=True)
        parts.append(tint(smoothed(join([side, quads("foot", [(rings[-1], (-1, 0, 0))], mat)], "foot"), 50.0), mat, "rubber"))
    return parts


def rims(body, name):
    """Lines across a side just over the stand's rim, where the shade it holds fades."""
    slope, (y0, _), low = math.tan(math.radians(L.LEAN)), L.STAND["y"], L.STAND["rim"]
    way = 1 if name == "right" else -1
    return [split([(way * y, low + over + slope * (y - y0)) for y in (-5.0, L.DEPTH + 5.0)], STEP)[:-1] for over in (-4.0, 0.4, 3.0, 8.0)]


def under(name):
    """The front's part a button covers (u, z), a little smaller."""
    _, u1, z0, z1, _ = L.BUTTONS[name]
    return [(L.BEND - 1.0, z0 + 0.1), (u1 - 0.1, z0 + 0.1), (u1 - 0.1, z1 - 0.1), (L.BEND - 1.0, z1 - 0.1)]


def beside(name, body):
    """The cut's part a button covers, in the cut's own (u, v)."""
    u0, _, z0, z1, _ = L.BUTTONS[name]
    edge = body.uv("cut", Vector((L.BEND, 0.0, 0.0)))[0]
    return [(edge - (L.BEND - u0) + 0.1, z0 + 0.1), (edge + 1.0, z0 + 0.1), (edge + 1.0, z1 - 0.1), (edge - (L.BEND - u0) + 0.1, z1 - 0.1)]


def console(m):
    """The console, in its own frame: its parts, and the thin ones on its front."""
    body, case = case_block(), m["case"]
    holes, inner = sockets(m, body)
    vents = [[(-y1, z0), (-y0, z0), (-y0, z1), (-y1, z1)] for (y0, y1) in [L.VENTS["y"]] for z0, z1 in L.VENTS["z"]]
    front = [L.slot_outline(L.SLOT["bevel"])] + [under(name) for name in L.BUTTONS]
    parts = [front_print(body.sheet("front", case, holes=front, step=6.0), m),
             front_print(body.sheet("cut", case, holes=[beside(name, body) for name in L.BUTTONS], step=6.0), m)]
    right = body.sheet("right", m["gloss"], marks=rims(body, "right"))
    paint(right, m["gloss"], lambda co: RIGHT_UV(co.y, L.HEIGHT - co.z), lambda c, n, kind: True)
    left = body.sheet("left", m["sides"], holes=vents, marks=rims(body, "left"))
    paint(left, m["sides"], lambda co: LEFT_UV(L.DEPTH - co.y, L.HEIGHT - co.z), lambda c, n, kind: True)
    top = body.sheet("top", m["sides"])
    paint(top, m["sides"], lambda co: TOP_UV(co.y, co.x + L.HALF), lambda c, n, kind: True)
    back = body.sheet("back", case, holes=holes, step=9.0)
    paint(back, case, lambda co: BACK_UV(L.HALF - co.x, L.HEIGHT - co.z), lambda c, n, kind: True)
    parts += [right, left, top, back] + [tint(p, case, "case") for p in body.edges(case)]
    parts += [tint(body.sheet(name, case, step=20.0), case, "case") for name in ("foot", "heel")]
    for hole in vents:
        parts += well(hole, lambda u, v, h: body.at("left", u, v, h), 2.0, case, "gap", "vent", tint=tint)
    plates = [part for name in L.BUTTONS for part in button(name, m)] + [lamp(m, "standby", 0.86)]
    return parts + inner + feet(m, body) + slot(m), plates


def lamp(m, tone, out):
    """The power light, a disc on POWER."""
    x, z, r = L.LIGHT
    ring = [(x + r * math.cos(2 * math.pi * k / 14), -out, z + r * math.sin(2 * math.pi * k / 14)) for k in range(14)]
    return tint(quads("light", [(ring, (0, -1, 0))], m["case"]), m["case"], tone)


# ---- The stand --------------------------------------------------------------------------------------------------------

def notched(outline, edge, hole):
    """An outline with a hole that opens through its edge at v = edge."""
    sides = zip(outline, outline[1:] + outline[:1])
    i = next(k for k, (a, b) in enumerate(sides) if abs(a[1] - edge) + abs(b[1] - edge) < 0.02)
    return split(outline[:i + 1] + hole + outline[i + 1:], STEP)


def stand_feet(body, mat, up):
    """The two black feet across the stand's foot, the front one clear of its cut corner. up: the table's."""
    S, parts = L.STAND, []
    (high, deep), half = S["feet"], S["half"]
    for y, z, way, short in ((S["y"][0], S["foot"], 1, S["cut"] - 1.0), (S["y"][1], 0.0, -1, 0.0)):
        middle = body.uv("foot", Vector((0.0, y, z)))[1] - (1.8 + deep / 2) * way
        rows = [[body.at("foot", u, w, h) for u, w in
                 rounded(short / 2, middle, 2 * half - 6.0 - short - 2 * by, deep - 2 * by, 1.5, 3)]
                for by, h in ((0.0, -0.3), (0.0, high - 0.5), (0.5, high))]
        side = strip("pad", rows, mat, closed=True)
        parts.append(tint(join([side, quads("pad", [(rows[-1], -up)], mat)], "pad"), mat, "foot"))
    return parts


def stand(m):
    """The trough: its faces, its rim cut open at the back, its inside, its black feet. In the console's frame."""
    mat, S = m["stand"], L.STAND
    half, (y0, y1), cut, inner = S["half"], S["y"], S["cut"], S["inner"]
    lean = math.radians(L.LEAN)
    up = Vector((0.0, -math.sin(lean), math.cos(lean)))      # the table's, in the console's frame
    body = Block(dict(front=((0, -1, 0), (0, y0, 0)), cut=((-1, -1, 0), (-half, y0 + cut, 0)), left=((-1, 0, 0), (-half, 0, 0)),
                      back=((0, 1, 0), (0, y1, 0)), right=((1, 0, 0), (half, 0, 0)), rim=(up, (0, y0, S["rim"])),
                      foot=(-up, (0, y0, S["foot"]))), S["edge"])
    parts = [body.sheet(name, mat) for name in ("front", "cut", "left", "right", "foot")]
    rim, behind = body.outline("rim", 999.0), body.outline("back", 999.0)
    at_front = body.uv("rim", Vector((0.0, S["front"], 0.0)))[1]
    far, high = max(v for _, v in rim), max(v for _, v in behind)
    corner = 6.0                                             # the hole follows the console's own cut corner
    trough = [(inner, at_front), (inner, far), (-inner, far), (-inner, at_front + corner), (corner - inner, at_front)]
    rim = notched(rim, far, [(inner, far), (inner, at_front), (corner - inner, at_front), (-inner, at_front + corner), (-inner, far)])
    behind = notched(behind, high, [(inner, high), (inner, S["notch"]), (-inner, S["notch"]), (-inner, high)])
    parts += [body.sheet("rim", mat, rim, step=6.0), body.sheet("back", mat, behind)]
    parts += body.edges(mat, skip=[("back", "rim")])
    for p in [p for trio, p in body.corners.items() if "back" in trio and "rim" in trio]:       # its back edge, on the walls only
        q = Vector((math.copysign(inner, p.x), p.y, p.z))
        parts.append(body.edge(("back", "rim"), p, q, mat))
    parts = [tint(p, mat, "stand") for p in parts]
    # Its inside, down to the dark the console stands in.
    ring = [body.at("rim", *p) for p in trough]
    ring[1].y = ring[2].y = y1
    low = [Vector((p.x, p.y, min(p.z, -1.6))) for p in ring]
    walls = strip("inside", [[low[k] for k in (2, 3, 4, 0, 1)], [ring[k] for k in (2, 3, 4, 0, 1)]], mat)
    floor = quads("floor", [([p + Vector((0.0, 0.0, 0.05)) for p in low], (0, 0, 1))], mat)
    z = S["notch"]
    y = y1 - 5.0
    sill = quads("sill", [([(-inner, y1, z), (inner, y1, z), (inner, y, z), (-inner, y, z)], (0, 0, 1)),
                          ([(-inner, y, z), (inner, y, z), (inner, y, -1.6), (-inner, y, -1.6)], (0, -1, 0))], mat)
    parts += [tint(walls, mat, "stand_in"), tint(floor, mat, "black"), tint(sill, mat, "stand_in")]
    return parts + stand_feet(body, mat, up)


# ---- The remote's places ----------------------------------------------------------------------------------------------

def resting(body):
    """Where the remote leans at rest: its turn, and its place: its foot on the table, its back against the case's side and
    clear of the stand."""
    R = L.REST
    turn = Matrix.Rotation(math.radians(90.0 - R["turn"]), 3, "Z")
    rolled = turn @ Matrix.Rotation(math.radians(-R["roll"]), 3, "Y") @ Matrix.Rotation(math.radians(-R["lean"]), 3, "X")
    points = [rolled @ v.co for v in body.data.vertices]
    z = -min(p.z for p in points)
    rim = (TIP @ Vector((0.0, L.STAND["y"][0], L.STAND["rim"]))).z + 0.3
    x = max((L.STAND["half"] if p.z + z < rim else L.HALF) + 0.15 - p.x for p in points)
    return rolled.to_quaternion(), Vector((x, R["y"], z))


# ---- The focused clip ------------------------------------------------------------------------------------------------

class Held(Pose):
    """A pose given by its place against its rest and by its whole turn against it."""

    def __init__(self, offset, turn):
        super().__init__(*offset)
        self.turn = turn

    def rotation(self):
        return self.turn


# The remote in the hand, as the viewer sees it (millimetres and degrees): frame; the wrist (right, away, up from the card's
# middle); how far it swings to the right about the wrist, turns to the right, tips away.
HAND = [(34, (46.0, -84.0, -94.0), 6.0, 0.0, 0.0), (92, (46.0, -84.0, -94.0), 6.0, 0.0, 0.0),
        (110, (58.0, -88.0, -70.0), 62.0, -34.0, 16.0), (116, (58.0, -88.0, -69.0), 66.0, -36.0, 16.0),      # back,
        (123, (24.0, -128.0, -78.0), 4.0, 8.0, 26.0), (129, (4.0, -138.0, -66.0), -50.0, 42.0, 12.0),         # the forehand,
        (140, (0.0, -138.0, -66.0), -56.0, 42.0, 10.0), (147, (0.0, -138.0, -67.0), -58.0, 42.0, 10.0),
        (154, (22.0, -128.0, -80.0), -2.0, -6.0, 26.0), (160, (52.0, -96.0, -66.0), 54.0, -36.0, 12.0),       # the backhand,
        (176, (46.0, -90.0, -62.0), 14.0, 0.0, -16.0), (184, (46.0, -84.0, -54.0), 17.0, 0.0, -32.0),         # up,
        (191, (40.0, -104.0, -84.0), 0.0, 0.0, 48.0), (196, (40.0, -104.0, -92.0), -3.0, 0.0, 54.0),          # and the smash
        (212, (46.0, -84.0, -94.0), 6.0, 0.0, 0.0), (250, (46.0, -84.0, -94.0), 6.0, 0.0, 0.0)]
TAKEN, BACK_AT = (8, 34), (250, 278)                       # the frames it comes to the hand in, and goes back
ARM = 92.0                                                 # the wrist to the grip's middle
WAKES, SLEEPS = 44, 244                                    # the frames the console turns on and off at
FOUND, HITS = 80, (123, 154, 191)


def hand(f):
    """The hand's numbers at a frame: a smooth path through HAND's (cubic, its slopes from its neighbours)."""
    rows = [(k[0], (*k[1], *k[2:])) for k in HAND]
    f = min(max(f, rows[0][0]), rows[-1][0])
    i = max(k for k in range(len(rows) - 1) if rows[k][0] <= f)

    def slope(k, j):
        if k in (0, len(rows) - 1):
            return 0.0
        (f0, a), (f1, b), (f2, c) = rows[k - 1], rows[k], rows[k + 1]
        s0, s1 = (b[j] - a[j]) / (f1 - f0), (c[j] - b[j]) / (f2 - f1)
        return 0.0 if s0 * s1 <= 0 else 2 * s0 * s1 / (s0 + s1)              # never past a point it turns at
    (f0, a), (f1, b) = rows[i], rows[i + 1]
    span, t = f1 - f0, (f - f0) / (f1 - f0)
    return [a[j] * (1 + 2 * t) * (1 - t) ** 2 + slope(i, j) * span * t * (1 - t) ** 2
            + b[j] * t * t * (3 - 2 * t) + slope(i + 1, j) * span * t * t * (t - 1) for j in range(6)]


def held_at(f, view):
    """The remote's place and turn in the hand at a frame, in the set's frame. view: the viewer's axes in it."""
    right, away, up, swing, turn, tip = hand(f)
    rumble = sum(wobble(f, f0, 2.4, 2.6, 4.0) for f0 in (FOUND, FOUND + 6, *HITS))
    s = math.radians(swing + rumble)
    place = Vector((right + ARM * math.sin(s), away, up + ARM * math.cos(s)))
    q = Quaternion((0, 1, 0), s) @ Quaternion((0, 0, 1), math.radians(-turn)) @ Quaternion((1, 0, 0), math.radians(-tip))
    return view @ place + Vector((0.0, 107.0, 98.0)), view.to_quaternion() @ q


def wand(f, rest, view):
    """The remote's pose at a frame against its rest (its turn and its place)."""
    turn0, place0 = rest
    carried = smooth(phase(f, *TAKEN)) * (1 - smooth(phase(f, *BACK_AT)))
    if carried == 0.0:
        return Pose()
    place, turn = held_at(f, view)
    if turn.dot(turn0) < 0:
        turn = -turn
    clear = Vector((26.0, 0.0, 18.0)) * math.sin(math.pi * carried) ** 2     # out from the side first, and in last
    at = place0.lerp(place, carried) + clear
    return Held(at - place0, turn0.slerp(turn, carried) @ turn0.inverted())


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 6 + hold)))


def shown(on):
    return Pose() if on else Pose(scale=HIDDEN)


# The slot's light, from the bottom: its colour, and between which depths of breath it comes out of the wall.
GLOWS = dict(glow0=("glow_in", (-1.0, 0.0)), glow1=("led", (0.05, 0.6)), glow2=("glow", (0.4, 0.95)), halo=("halo", (0.1, 0.9)))


def lights(f):
    """The remote's four lights: all blinking while it is looked for, then the first."""
    blink = WAKES + 4 <= f < FOUND and (f - WAKES - 4) % 9 < 5
    return {f"r_light{k}": shown(blink or (k == 1 and FOUND <= f < SLEEPS)) for k in range(1, 5)}


def glowing(f):
    """The slot's light: its blues lie one over the other, and each widens into the wall to leave the one under it, so the light
    breathes. While the console sleeps they are inside the case, shrunk to nothing; they grow and come up to the wall unseen."""
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * (f - WAKES) / 40)
    lit = smooth(phase(f, WAKES, WAKES + 5)) * (1 - smooth(phase(f, SLEEPS, SLEEPS + 8)))
    inside_case = TIP.to_3x3() @ Vector((0.0, 20.0 * (1 - phase(f, WAKES - 4, WAKES - 1) + phase(f, SLEEPS + 9, SLEEPS + 12)), 0.0))
    if not WAKES - 6 <= f < SLEEPS + 14:
        return {name: Pose(*inside_case, scale=HIDDEN) for name in GLOWS}
    away = {name: 1 - lit * smooth(phase(breath, *when)) for name, (_, when) in GLOWS.items()}
    return {name: Pose(*inside_case, axes=(1 + 0.09 * k, 1.0, 1 + 0.004 * k)) for name, k in away.items()}


def timeline(f, rest, view):
    """Every part's pose. rest, view: wand()'s."""
    awake = WAKES <= f < SLEEPS
    poses = {"remote": wand(f, rest, view), "light": shown(awake)}
    poses.update(glowing(f))
    poses.update(lights(f))
    press = {"r_power": (0.5, (WAKES - 4, SLEEPS - 4)), "r_a": (1.0, (214, 232)), "r_one": (0.9, (222,))}
    for name, (deep, frames) in press.items():
        poses[name] = Pose(y=deep * max(tap(f, f0) for f0 in frames))
    t = phase(f, 206, 230)
    rock = math.sin(math.pi * t) * 7.0
    poses["r_cross"] = Pose(pitch=rock * math.sin(4 * math.pi * t), roll=0.0, spin=rock * math.cos(4 * math.pi * t))
    poses["r_b"] = Pose(pitch=-9.0 * max(tap(f, f0 - 4, 4) for f0 in HITS))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def glows(m):
    """The slot's light and the power light: {name: (part, place)}, in the console's frame."""
    S = L.SLOT
    parts = {}
    for k, (name, (tone, _)) in enumerate(GLOWS.items()):
        off = 0.06 * (k + 1)
        if name == "halo":
            rings = [(L.slot_outline(S["bevel"] - 0.7), 0.12), (L.slot_outline(S["lip_in"] - 0.08), S["deep"] - 0.08)]
        else:
            rings = [(L.slot_outline(S["lip_in"] - off), S["deep"]), (L.slot_outline(-off), S["deep"] + S["lip"])]
        parts[name] = glow(m, name, tone, rings)
    x, z, _ = L.LIGHT
    lit, middle = lamp(m, "green", 0.92), Vector((x, 0.0, z))
    lit.data.transform(Matrix.Translation(-middle))
    parts["light"] = (lit, middle)
    return parts


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    side, media = (bpy.data.images.load(os.path.join(images, f"wii_{n}.png")) for n in ("print", "media"))
    m = {name: material(name, L.COLOURS["case"], r, side if name in ("gloss", "sides") else media) for name, r in ROUGHNESS.items()}

    case, plates = console(m)
    case += stand(m)
    for part in case + plates:
        part.data.transform(TIP)
    shade(case + plates, case, reach=22.0, strength=0.7, ground=0.0)       # the plates' own shade is in the printing
    whole = join(case + plates, "wii")

    body, moving = wii_remote.remote(m)
    parts = {}
    for name, (part, at) in glows(m).items():
        part.data.transform(TIP.to_3x3().to_4x4())
        parts[name] = (part, TIP @ at)
    rest = resting(body)
    body.rotation_mode = "QUATERNION"
    body.rotation_quaternion = rest[0]
    parts["remote"] = (body, rest[1])
    parts.update({name: (part, at, "remote") for name, (part, at) in moving.items()})
    unshaded = [spec[0] for name, spec in parts.items() if name != "remote"]
    shade(unshaded, unshaded, strength=0.0)
    view = (Matrix.Rotation(math.radians(pitch), 3, "X") @ Matrix.Rotation(math.radians(yaw), 3, "Z")).inverted()
    finish("wii", whole, parts, lambda f: timeline(f, rest, view), L.LENGTH, yaw, pitch, out, "Wii", shaded=True)


if __name__ == "__main__":
    main()
