"""The PlayStation 3 card's SIXAXIS, for ps3.py: its two discs, its grips lofted down from under them, the panel between them, the
pods and their domed sticks, the PS button, SELECT and START, the shoulder buttons and triggers, and the socket and port
lights on its far edge. It is wireless, so it has no cable. The measurements are ps3_layout.PAD's; its face is in ps3_print.py's
ps3_parts.png. Blender's Python.
"""

import math

import bpy
from mathutils import Matrix, Vector

import ps3_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, smoothed
from mega_drive import finished, prism_z
from mega_drive_cartridge import box, join
from ps2_layout import arm
from ps2_pad import grip_rings
from relief import lathe, shade, strip
from saturn import smooth_outline

P = L.PAD
PARTS = Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
X0, X1, Y0, Y1 = L.PAD_VIEW
FACE = PARTS.uv("face", X1 - X0, Y1 - Y0)


def tinted(part, m, tone="body", mat="pad"):
    return coloured(part, m[mat], PARTS, tone)


def faced(part, m):
    """A part's flat top, printed from the controller's face."""
    paint(part, m["pad"], lambda co: FACE(co.x - X0, Y1 - co.y), lambda c, n, kind: n.z > 0.99)
    return part


def moved(part, x, y, z=0.0):
    part.data.transform(Matrix.Translation((x, y, z)))
    return part


def disc(m, side):
    """A round face, printed, its edge rounded, its wall going down into the grip."""
    r = P["disc_r"]
    part = lathe("disc", [(r - 0.6, -20.0), (r, -1.8), (r - 0.35, -0.7), (r - 1.2, 0.0), (0.0, 0.0)], m["pad"], 56)
    return finished(faced(moved(tinted(part, m), side * P["disc"], 0.0), m), 40.0)


def panel(m):
    """What joins its two halves: the printed panel between the discs, its far and near edges, its underside."""
    far, near, top = P["plate"]
    half = 30.0
    profile = [(far + 1.2, -24.0), (far + 1.2, top - 3.6), (far - 0.6, top - 0.8), (far - 2.4, top), (near + 1.6, top), (near - 0.2, top - 1.4), (near - 2.6, top - 12.0), (near - 2.6, -24.0)]
    part = strip("panel", [[(x, y, z) for y, z in profile] for x in (-half, half)], m["pad"])
    if sum(p.normal.z * p.area for p in part.data.polygons) < 0:
        part.data.flip_normals()
    under = prism_z("under", [(-half, near), (half, near), (half, far), (-half, far)], -24.6, -23.6, m["pad"])
    return [faced(tinted(finished(part, 40.0), m), m), tinted(under, m)]


def pod(m, side):
    """A stick's round pod standing in front of the panel, and its bowl."""
    x, y = P["stick"]
    r, b = P["pod_r"], P["bowl_r"]
    shell = lathe("pod", [(r - 5.0, -30.6), (r - 1.4, -29.0), (r, -25.0), (r, -1.2), (r - 0.4, 0.0), (r - 1.3, 0.7), (b + 0.4, 0.7), (b, 0.2)], m["pad"], 40)
    bowl = lathe("bowl", [(b, 0.2), (b - 1.2, -4.0), (b - 4.0, -6.4), (0.0, -7.0)], m["pad"], 40)
    return [moved(finished(tinted(part, m, tone), 45.0), side * x, y) for part, tone in ((shell, "body"), (bowl, "dark"))]


def shoulder(m, side):
    """A shoulder's button and, under it, the trigger, which the SIXAXIS's curve out further."""
    S = P["shoulder"]
    (x0, x1), y = S["x"], S["y"]
    parts = []
    for (high, low), out, inset in ((S["z"], 0.0, 0.0), (S["low"], 3.4, 1.4)):
        a, b, c = x0 + inset, x1 - inset, y + out
        plan = smooth_outline([(a, 10.0), (b, 10.0), (b, c - 9.0), (b - 1.6, c - 4.4), (b - 5.4, c - 1.2), ((a + b) / 2 + 3.0, c), (a + 7.0, c - 0.4), (a + 2.4, c - 2.4), (a, c - 7.0)], per=3)
        middle = ((a + b) / 2, 12.0)
        ring = lambda k, z, plan=plan, middle=middle: [(side * (middle[0] + (px - middle[0]) * k), middle[1] + (py - middle[1]) * k, z) for px, py in plan]  # noqa: E731
        block = solid("shoulder", [ring(1.04 if out else 0.93, low), ring(1.03 if out else 1.0, low + 2.0), ring(1.0, high - 2.2), ring(0.97, high - 0.6), ring(0.92, high)], m["pad"])
        parts.append(tinted(finished(block, 50.0), m))
    return parts


def small(m):
    """SELECT, START and the PS button, which don't move; the USB socket and the four port lights on its far edge."""
    top, far, parts = P["plate"][2], P["plate"][0] + 1.2, []
    x, y, w, h = P["select"]
    ring = lambda d, z: [(a, b, z) for a, b in rounded(x, y, w - 2 * d, h - 2 * d, 0.8, 2)]  # noqa: E731
    parts.append(tinted(finished(solid("select", [ring(0.0, top - 0.5), ring(0.0, top + 1.0), ring(0.5, top + 1.5)], m["pad"]), 40.0), m, "key"))
    a, b, w, h = P["start"]
    wedge = lambda d, z: [(a - w / 2 + d, b - h / 2 + 1.4 * d, z), (a + w / 2 - 1.6 * d, b, z), (a - w / 2 + d, b + h / 2 - 1.4 * d, z)]  # noqa: E731
    parts.append(tinted(finished(solid("start", [wedge(0.0, top - 0.5), wedge(0.0, top + 1.0), wedge(0.5, top + 1.5)], m["pad"]), 40.0), m, "key"))
    r = P["ps_r"]
    ball = tinted(lathe("ps", [(r, -1.5), (r, 0.3), (r - 0.5, 0.7), (r * 0.6, 0.9), (0.0, 1.0)], m["shine"], 32), m, "shine", "shine")
    uv = PARTS.uv("ps", 2 * r, 2 * r)
    paint(ball, m["shine"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.8)
    parts.append(moved(finished(ball, 50.0), *P["ps"], top))
    parts.append(tinted(box("socket", -4.0, 4.0, far - 0.5, far + 0.1, -13.0, -9.0, m["pad"]), m, "dark"))
    first, step, z = P["ports"]
    return parts + [tinted(box("port", x - 0.8, x + 0.8, far - 0.5, far + 0.1, z - 0.8, z + 0.8, m["pad"]), m, "port") for x in (-first - step * k for k in range(4))]


# ---- What moves --------------------------------------------------------------------------------------------------------------

def stick(m):
    """A stick about its foot: the rubber dome that fills its bowl, and its domed cap."""
    r, high = P["cap_r"], P["cap_z"]
    stem = lathe("stem", [(11.4, -3.0), (11.2, -1.2), (9.8, 0.8), (7.4, 2.6), (5.6, high - 5.0)], m["pad"], 28)
    cap = lathe("cap", [(r - 5.0, high - 5.6), (r - 1.0, high - 4.4), (r, high - 2.8), (r - 0.3, high - 1.5), (r - 1.8, high - 0.2), (r * 0.72, high + 0.8), (r * 0.4, high + 1.5), (0.0, high + 1.8)], m["pad"], 32)
    return join([tinted(cap, m, "cap"), tinted(stem, m, "boot")], "stick")


def button(m, name):
    r, z = P["button_r"], P["button_z"]
    part = tinted(lathe(name, [(r, -1.0), (r, z - 0.9), (r - 0.3, z - 0.3), (r - 0.9, z), (0.0, z)], m["shine"], 28), m, "shine", "shine")
    uv = PARTS.uv(name, 2 * r, 2 * r)
    paint(part, m["shine"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.99)
    return part


def dpad(m):
    """The d-pad about its middle: its four arms, which move as one."""
    z, parts = P["arm_z"], []
    for c, s in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        ring = lambda grow, high, c=c, s=s: [(u * s + v * c, -u * c + v * s, high) for u, v in arm(grow)]  # noqa: E731
        parts.append(tinted(finished(solid("arm", [ring(0.0, -1.0), ring(0.0, z - 1.2), ring(-0.9, z)], m["pad"]), 30.0), m, "key"))
    return join(parts, "dpad")


def lit(objects):
    """Bakes the light on its round parts (ps3_layout.glow) over their shade."""
    for obj in objects:
        mesh = obj.data
        layer = mesh.color_attributes["Shade"]
        for loop, normal in zip(mesh.loops, mesh.corner_normals):
            v = layer.data[loop.index].color[0] * L.glow(normal.vector)
            layer.data[loop.index].color = (v, v, v, 1.0)


def build(m):
    """The controller where it lies: its part of the set, its moving parts {name: (part, place)}, and the way its face looks."""
    still = panel(m) + small(m)
    for side in (-1, 1):
        grip = tinted(finished(solid("grip", grip_rings(P["grip"], side), m["pad"]), 70.0), m)
        still += [disc(m, side), grip] + pod(m, side) + shoulder(m, side)
    whole = join(still, "controller")
    x, y = P["stick"]
    moving = dict(left=(stick(m), (-x, y, 0.0)), right=(stick(m), (x, y, 0.0)), dpad=(dpad(m), (-P["disc"], 0.0, 0.0)))
    for name, (dx, dy) in dict(triangle=(0, 1), circle=(1, 0), cross=(0, -1), square=(-1, 0)).items():
        moving[name] = (button(m, name), (P["disc"] + P["button"] * dx, P["button"] * dy, 0.0))
    lies = L.PAD_LIES
    turn = Matrix.Rotation(math.radians(lies["turn"]), 4, "Z") @ Matrix.Rotation(math.radians(lies["lean"]), 4, "X") @ Matrix.Scale(lies["scale"], 4)
    rise = -L.FOOT_HIGH - min((turn @ v.co).z for v in whole.data.vertices)
    place = Matrix.Translation((*lies["at"], rise)) @ turn
    whole.data.transform(place)
    parts = {}
    for name, (part, at) in moving.items():
        part.data.transform(place @ Matrix.Translation(at))
        parts[name] = (smoothed(part, 45.0), place @ Vector(at))
    bpy.context.view_layer.update()
    every = [whole] + [part for part, _ in parts.values()]
    shade(every, every, reach=11.0, strength=0.62, rays=48)
    lit(every)
    for part, where in parts.values():
        part.data.transform(Matrix.Translation(-where))
    return whole, parts, (place.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
