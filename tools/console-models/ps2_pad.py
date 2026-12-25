"""The PlayStation 2 card's DualShock 2, for ps2.py: its two discs with the d-pad and the four buttons, the panel between them, the
two pods with their sticks, the grips lofted down from under the discs, the shoulder buttons, and its cable, through its ferrite,
to its plug in the console's first port. The measurements are ps2_layout.PAD's; its face, with the light on it, is ps2_print.py's
ps2_media.png. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import plugs
import ps2_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, curve
from mega_drive import finished, lit, prism_z
from mega_drive_cartridge import join
from relief import lathe, strip
from saturn import smooth_outline

P = L.PAD
MEDIA = Atlas(L.ATLAS, L.MEDIA, L.MEDIA_SWATCHES)
X0, X1, Y0, Y1 = L.PAD_VIEW
FACE_UV = MEDIA.uv("face", X1 - X0, Y1 - Y0)
CABLE = 2.1


def plain(part, m, tone="body", mat="media"):
    return coloured(part, m[mat], MEDIA, tone)


def faced(part, m):
    """A part's flat top, printed from the controller's face."""
    paint(part, m["media"], lambda co: FACE_UV(co.x - X0, Y1 - co.y), lambda c, n, kind: n.z > 0.99)
    return part


def moved(part, x, y, z=0.0):
    part.data.transform(Matrix.Translation((x, y, z)))
    return part


def disc(m, x, y, r, top, foot):
    """A round face, printed, its edge rounded, its wall going down into the body."""
    part = lathe("disc", [(r - 0.6, foot), (r, top - 1.6), (r - 0.35, top - 0.7), (r - 1.2, top), (0.0, top)], m["media"], 56)
    return faced(moved(plain(part, m), x, y), m)


def grip_rings(table, side, square=0.86):
    """A grip's rounded sections from under its disc down to its tip, off a table of (x, y, half its width, its top, its bottom), a
    little squarer than round (square: 1 is round)."""
    G = [tuple(u + (v - u) * t for u, v in zip(a, b)) for a, b in zip(table, table[1:]) for t in (0.0, 0.5)] + [table[-1]]
    G = [G[0]] + [tuple((a + 2 * b + c) / 4 for a, b, c in zip(*three)) for three in zip(G, G[1:], G[2:])] + [G[-1]]
    rings = []
    for k, (x, y, half, top, low) in enumerate(G):
        (xa, ya), (xb, yb) = G[max(0, k - 1)][:2], G[min(len(G) - 1, k + 1)][:2]
        way = Vector((xb - xa, yb - ya, 0.0)).normalized()
        across, middle, tall = Vector((-way.y, way.x, 0.0)), (top + low) / 2, (top - low) / 2
        ring = []
        for j in range(36):
            a = 2 * math.pi * j / 36
            u, v = (math.copysign(abs(f(a)) ** square, f(a)) for f in (math.cos, math.sin))
            p = Vector((x, y, middle)) + across * half * u + Vector((0.0, 0.0, tall * v))
            ring.append((side * p.x, p.y, p.z))
        rings.append(ring)
    return rings


def grip(m, side):
    return plain(finished(solid("grip", grip_rings(P["grip"], side), m["media"]), 70.0), m)


def shoulder(m, side):
    """A shoulder's two buttons, one over the other."""
    S = P["shoulder"]
    (x0, x1), y = S["x"], S["y"]
    parts = []
    for (high, low), out, inset in ((S["z"], 0.0, 0.0), (S["low"], 2.6, 1.6)):
        a, b, c = x0 + inset, x1 - inset, y + out
        plan = [(a, 10.0), (b, 10.0), (b, c - 9.0), (b - 1.6, c - 4.4), (b - 5.4, c - 1.2), ((a + b) / 2 + 3.0, c), (a + 7.0, c - 0.4), (a + 2.4, c - 2.4), (a, c - 7.0)]
        plan = smooth_outline(plan, per=3)
        middle = ((a + b) / 2, 12.0)
        ring = lambda k, z, plan=plan, middle=middle: [(side * (middle[0] + (px - middle[0]) * k), middle[1] + (py - middle[1]) * k, z) for px, py in plan]  # noqa: E731
        parts.append(plain(finished(solid("shoulder", [ring(0.93, low), ring(1.0, low + 2.0), ring(1.0, high - 2.2), ring(0.97, high - 0.6), ring(0.92, high)], m["gloss"]), 50.0),
                           m, "gloss" if out else "body", "gloss" if out else "media"))
    return parts


def panel(m):
    """What joins the two halves: the printed panel between the discs, its far and near edges sloping down."""
    far, near, top = P["plate"]
    half = 30.0
    profile = [(far + 1.2, -24.0), (far + 1.2, top - 3.6), (far - 0.6, top - 0.8), (far - 2.4, top), (near + 1.6, top), (near - 0.2, top - 1.4), (near - 2.6, top - 12.0), (near - 2.6, -24.0)]
    rows = [[(x, y, z) for y, z in profile] for x in (-half, half)]
    part = strip("panel", rows, m["media"])
    if sum(p.normal.z * p.area for p in part.data.polygons) < 0:
        part.data.flip_normals()
    under = prism_z("under", [(-half, near), (half, near), (half, far), (-half, far)], -24.6, -23.6, m["media"])
    return [faced(plain(finished(part, 40.0), m), m), plain(under, m)]


def small(m):
    """SELECT, START, the ANALOG button and its light's lens, which don't move."""
    top, parts = P["plate"][2], []
    for name in ("select", "analog"):
        x, y, w, h = P[name]
        ring = lambda d, z, x=x, y=y, w=w, h=h: [(a, b, z) for a, b in rounded(x, y, w - 2 * d, h - 2 * d, 0.7, 2)]  # noqa: E731
        parts.append(plain(finished(solid(name, [ring(0.0, top - 0.5), ring(0.0, top + 1.0), ring(0.5, top + 1.5)], m["media"]), 40.0), m, "arm"))
    x, y, w, h = P["start"]
    ring = lambda d, z: [(x - w / 2 + d, y - h / 2 + 1.4 * d, z), (x + w / 2 - 1.6 * d, y, z), (x - w / 2 + d, y + h / 2 - 1.4 * d, z)]  # noqa: E731
    parts.append(plain(finished(solid("start", [ring(0.0, top - 0.5), ring(0.0, top + 1.0), ring(0.5, top + 1.5)], m["media"]), 40.0), m, "arm"))
    return parts + [lens(m, "led", 0.12)]


def lens(m, tone, over):
    x, y, w, h = P["led"]
    z = P["plate"][2]
    return plain(solid("lens", [[(a, b, c) for a, b in rounded(x, y, w, h, 0.5, 2)] for c in (z - 0.5, z + over)], m["gloss"]), m, tone, "gloss")


def pod(m, side):
    """A stick's round pod standing in front of the panel, and its bowl."""
    x, y = P["stick"]
    r, b = P["pod_r"], P["bowl_r"]
    shell = lathe("pod", [(r - 5.0, -30.6), (r - 1.4, -29.0), (r, -25.0), (r, -0.6), (r - 0.5, 0.5), (r - 1.5, 1.0), (b, 1.0), (b - 0.8, 0.3), (b - 2.2, -4.0), (0.0, -7.0)], m["media"], 40)
    paint(plain(shell, m), m["media"], MEDIA.swatch("gap"), lambda c, n, kind: math.hypot(c.x, c.y) < b - 1.0)
    seam = lathe("seam", [(r + 0.04, -21.4), (r + 0.04, -20.8)], m["media"], 40)
    return [moved(finished(part, 40.0), side * x, y) for part in (shell, plain(seam, m, "gap"))]


def stick(m):
    """A stick about its foot: its stem and its domed cap."""
    r, high = P["cap_r"], P["cap_z"]
    stem = lathe("stem", [(6.4, -4.6), (5.6, 0.0), (4.4, high - 5.0)], m["media"], 20)
    cap = lathe("cap", [(r - 5.0, high - 5.4), (r - 1.2, high - 4.4), (r, high - 2.8), (r - 0.3, high - 1.4), (r - 1.8, high - 0.3), (r * 0.5, high + 0.5), (0.0, high + 0.7)], m["media"], 32)
    return join([plain(cap, m, "grey"), plain(stem, m, "gap")], "stick")


def button(m, name):
    r, z = P["button_r"], P["button_z"]
    part = lathe(name, [(r, -1.0), (r, z - 0.9), (r - 0.3, z - 0.3), (r - 0.9, z), (0.0, z)], m["gloss"], 28)
    uv = MEDIA.uv(name, 2 * r, 2 * r)
    paint(plain(part, m, "gloss", "gloss"), m["gloss"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.99)
    return part


def arms(m):
    """The d-pad about its middle: its four arms, which move as one."""
    z, parts = P["arm_z"], []
    for c, s in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        ring = lambda grow, high, c=c, s=s: [(u * s + v * c, -u * c + v * s, high) for u, v in L.arm(grow)]  # noqa: E731
        parts.append(plain(finished(solid("arm", [ring(0.0, -1.0), ring(0.0, z - 1.2), ring(-0.9, z)], m["media"]), 30.0), m, "arm"))
    return join(parts, "dpad")


def lead(m, place):
    """The cable: out of the far edge, over the table to its ferrite, and up to the plug in the first port."""
    black = lambda o: plain(o, m, "cable")  # noqa: E731
    ahead = place.to_3x3() @ Vector((0.0, 1.0, 0.0))
    relief, foot = plugs.grommet(black, 4.4)
    relief, begin, way = plugs.place(relief, foot, m["media"], place @ Vector((0.0, P["plate"][0] + 1.0, -11.0)), ahead)
    plug, end = plugs.ps2(lambda o: plain(o, m), black)
    plug, into, _ = plugs.place(plug, end, m["media"], Vector((L.SLOTS[0], L.PORT["front"] - 1.2, L.PLUG["z"])), Vector((0.0, -1.0, 0.0)))
    F, floor = L.FERRITE, -L.FEET["under"]
    along = Vector((*F["way"], 0.0)).normalized()
    middle = Vector((*F["at"], floor + F["r"]))
    near, far = middle - along * F["length"] / 2, middle + along * F["length"] / 2
    table = floor + CABLE + 0.1
    first = [tuple(begin), tuple(begin + way * 9.0 + Vector((-1.0, 0.0, -1.5))), tuple(begin + way * 18.0 + Vector((-5.0, 0.0, -13.0))), *((x, y, table) for x, y in L.PAD_LEAD), tuple(near - along * 6.0 + Vector((0, 0, -3.0))), tuple(near + along * 2.0)]
    second = [tuple(far - along * 2.0), tuple(far + along * 5.0 + Vector((0, 0, 2.0))), (into.x - 1.0, into.y - 13.0, into.z - 20.0), (into.x, into.y - 8.0, into.z - 5.0), tuple(into)]
    r, half = F["r"], F["length"] / 2
    barrel = plugs.along("ferrite", [(-half, plugs.circle(r - 2.4)), (-half + 1.8, plugs.circle(r - 0.5)), (-half + 3.4, plugs.circle(r)), (half - 3.4, plugs.circle(r)),
                                     (half - 1.8, plugs.circle(r - 0.5)), (half, plugs.circle(r - 2.4))], None)
    return relief + plug + plugs.place([(lambda o: plain(o, m), barrel)], 0.0, m["media"], middle, along)[0] + [tube(m, curve(path, 5)) for path in (first, second)]


def tube_rings(path, r):
    """The rings of a cable of radius r along a path."""
    points, rings, normal = [Vector(p) for p in path], [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(points):
        ahead = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * r) for a in [2 * math.pi * j / 8 for j in range(8)]])
    return rings


def tube(m, path):
    return plain(strip("cable", tube_rings(path, CABLE), m["media"], closed=True), m, "cable")


def build(m):
    """The controller where it lies: the set's part, its light baked, and its moving parts {name: (object, place)}, with the way out
    of its face."""
    still = panel(m) + small(m)
    for side in (-1, 1):
        still += [finished(disc(m, side * P["disc"], 0.0, P["disc_r"], 0.0, -20.0), 40.0), grip(m, side)] + shoulder(m, side) + pod(m, side)
    x, y = P["stick"]
    moving = dict(left=(stick(m), (-x, y, 0.0)), right=(stick(m), (x, y, 0.0)), dpad=(arms(m), (-P["disc"], 0.0, 0.0)))
    for name, (dx, dy) in dict(triangle=(0, 1), circle=(1, 0), cross=(0, -1), square=(-1, 0)).items():
        moving[name] = (button(m, name), (P["disc"] + P["button"] * dx, P["button"] * dy, 0.0))
    moving["analog"] = (lens(m, "led_lit", 0.3), (0.0, 0.0, 0.0))
    whole = join(still, "controller")
    x, y, turn = L.PAD_AT
    lie = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(P["tip"]), 4, "X")
    rise = -L.FEET["under"] - min((lie @ v.co).z for v in whole.data.vertices)
    place = Matrix.Translation((x, y, rise)) @ lie
    whole.data.transform(place)
    parts = {}
    for name, (part, at) in moving.items():
        where = place @ Vector(at)
        part.data.transform(place @ Matrix.Translation(at))
        if name != "analog":
            finished(part, 40.0)
        parts[name] = (part, where)
    cable = finished(join(lead(m, place), "lead"), 50.0)
    movers = [part for part, _ in parts.values()]
    lit([whole, cable] + movers, [whole] + movers, L.YAW, L.PITCH, L.MEDIA_SWATCHES, (L.ATLAS, L.ATLAS), reach=11.0, strength=0.6, rays=40, boxes=L.BOXES, lamps=L.PAD_LAMPS)
    return join([whole, cable], "controller"), parts, place.to_3x3() @ Vector((0.0, 0.0, 1.0))
