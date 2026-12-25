"""The PlayStation card's controller, the SCPH-1080 its first European console came with, for psx.py: its two discs with the d-pad and the
four buttons, the plate between them, lower than they are, its two grips lofted down from under the discs, its shoulders with their
buttons, and its cable, through its ferrite, to its plug in the console's first port. The measurements are psx_layout.PAD's; its
face is psx_print.py's psx_pad.png. How a grip's sections and a cable's are made is ps2_pad.py's; no part of its shape is.
Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import plugs
import psx_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, curve, smoothed
from clip import Pose, phase, smooth
from mega_drive_cartridge import join
from ps2_pad import grip_rings, tube_rings
from relief import lathe, shade, strip
from saturn import inset

P = L.PAD
ATLAS = Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
ROUGHNESS = dict(pad=0.55, gloss=0.3)
LEFT, RIGHT, NEAR, FAR = L.PAD_VIEW
FACE = ATLAS.uv("face", RIGHT - LEFT, FAR - NEAR)


def tinted(part, m, tone="body", mat="pad"):
    return coloured(part, m[mat], ATLAS, tone)


def faced(part, m):
    """A part's flat top, printed from the controller's face."""
    paint(part, m["pad"], lambda co: FACE(co.x - LEFT, FAR - co.y), lambda c, n, kind: n.z > 0.99)
    return part


def disc(m, side):
    """One of its two round faces, its rim rounded, its wall going down into the body."""
    r, e = P["disc_r"], P["rim"]
    edge = [(r - e * (1 - math.cos(math.radians(a))), -e * (1 - math.sin(math.radians(a)))) for a in (0, 30, 60, 90)]
    part = lathe("disc", [(r - 0.8, -24.0), (r, -7.0)] + edge + [(r * k, 0.0) for k in (0.72, 0.45, 0.2, 0.0)], m["pad"], 56)
    part.data.transform(Matrix.Translation((side * P["disc"], 0.0, 0.0)))
    return smoothed(faced(tinted(part, m), m), 40.0)


def plate(m):
    """What joins the two halves: the printed plate between the discs, its near edge rounded down to the seam, and its back."""
    far, near, top = P["plate"]
    e = 1.6
    round_ = [(near - e * math.sin(math.radians(a)), top - e * (1 - math.cos(math.radians(a)))) for a in (0, 30, 60, 90)]
    profile = [(far, -24.0), (far, top - 0.8), (far - 0.8, top), (far * 0.55, top), (0.0, top), (near * 0.6, top)] + round_ + [(near - 2.0, -14.4), (near - 2.0, -24.0), (near + 1.0, -26.0), (far - 1.0, -26.0)]
    part = solid("plate", [[(x, y, z) for y, z in profile] for x in (-28.0, -18.0, -9.0, 0.0, 9.0, 18.0, 28.0)], m["pad"])
    seam = strip("seam", [[(x, near - 2.12, z) for x in (-28.0, 28.0)] for z in (-14.7, -13.9)], m["pad"])
    return [smoothed(faced(tinted(part, m), m), 40.0), tinted(seam, m, "seam")]


def shoulder(m, side):
    """A shoulder: its housing, narrowing away from the face, and its two buttons standing out of the end of it."""
    S = P["shoulder"]
    (x0, x1), y, (top, low) = S["x"], S["y"], S["z"]
    plan = [(x0, 6.0), (x1, 6.0), (x1 - 0.4, y - 9.0), (x1 - 2.4, y - 3.4), (x1 - 6.0, y - 0.8), ((x0 + x1) / 2, y), (x0 + 6.0, y - 0.8), (x0 + 2.4, y - 3.4), (x0 + 0.4, y - 9.0)]
    ring = lambda by, z: [(side * px, py, z) for px, py in (inset(plan, by) if by else plan)]  # noqa: E731
    parts = [smoothed(tinted(solid("shoulder", [ring(1.4, low), ring(0.0, low + 1.6), ring(0.0, top - 1.8), ring(0.4, top - 0.7), ring(1.2, top)], m["pad"]), m), 50.0)]
    a, b, out = S["button"]
    for high, foot in (S["upper"], S["lower"]):
        ring = lambda by, yy, high=high, foot=foot: [(side * px, yy, pz) for px, pz in rounded((a + b) / 2, (high + foot) / 2, b - a - 2 * by, high - foot - 2 * by, 1.6, 3)]  # noqa: E731
        parts.append(smoothed(tinted(solid("shoulder_button", [ring(0.0, y - 6.0), ring(0.0, out - 1.0), ring(1.0, out)], m["gloss"]), m, "black", "gloss"), 40.0))
    return parts


def small(m):
    """SELECT and START, which stand out of the plate; START moves."""
    z = P["plate"][2]
    x, y, w, h = P["select"]
    ring = lambda by, up: [(a, b, z + up) for a, b in rounded(x, y, w - 2 * by, h - 2 * by, 0.8, 2)]  # noqa: E731
    select = solid("select", [ring(0.0, -1.0), ring(0.0, P["small_z"] - 0.6), ring(0.6, P["small_z"])], m["pad"])
    _, _, w, h = P["start"]
    ring = lambda by, up: [(-w / 2 + by, -h / 2 + 1.5 * by, up), (w / 2 - 1.7 * by, -0.35, up), (w / 2 - 1.7 * by, 0.35, up), (-w / 2 + by, h / 2 - 1.5 * by, up)]  # noqa: E731
    start = solid("start", [ring(0.0, -1.0), ring(0.0, P["small_z"] - 0.6), ring(0.6, P["small_z"])], m["pad"])
    return smoothed(tinted(select, m, "small"), 40.0), smoothed(tinted(start, m, "small"), 40.0)


def arms(m):
    """The d-pad about its middle: its four arms, which move as one."""
    z, parts = P["arm_z"], []
    for c, s in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        ring = lambda grow, high, c=c, s=s: [(u * s + v * c, -u * c + v * s, high) for u, v in L.arm(grow)]  # noqa: E731
        parts.append(smoothed(tinted(solid("arm", [ring(0.0, -1.0), ring(0.0, z - 1.1), ring(-0.35, z - 0.4), ring(-1.0, z)], m["gloss"]), m, "arm", "gloss"), 40.0))
    return join(parts, "dpad")


def button(m, name):
    r, z = P["button_r"], P["button_z"]
    part = lathe(name, [(r, -1.0), (r, z - 1.0), (r - 0.3, z - 0.35), (r - 1.0, z), (0.0, z)], m["gloss"], 28)
    uv = ATLAS.uv(name, 2 * r, 2 * r)
    paint(tinted(part, m, "black", "gloss"), m["gloss"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.99)
    return smoothed(part, 40.0)


def lead(m, place):
    """The cable: out of the far edge, over the table to its ferrite, and up into the plug in the first port."""
    black = lambda o: tinted(o, m, "cable")  # noqa: E731
    grey = lambda o: tinted(o, m)  # noqa: E731
    x, z = P["cable"]
    ahead = place.to_3x3() @ Vector((0.0, 1.0, 0.0))
    begin = place @ Vector((x, P["plate"][0] - 2.0, z))
    parts, into, _ = plugs.place(*plugs.psx(grey, lambda o: tinted(o, m, "dark")), m["pad"], Vector((L.PLUG["x"], L.PORT["floor"] + L.STRIP["y"], L.PLUG["z"])), Vector((0.0, -1.0, 0.0)))
    top = ATLAS.uv("plug", 42.0, 29.0)
    paint(parts[1], m["pad"], lambda co: top(co.x - L.PLUG["x"] + 21.0, L.STRIP["y"] - co.y), lambda c, n, kind: n.z > 0.98)
    F, floor = L.FERRITE, -L.BASE["feet"][4]
    along = Vector((*F["way"], 0.0)).normalized()
    middle, half, r = Vector((*F["at"], floor + F["r"])), F["length"] / 2, F["r"]
    near, far = middle - along * half, middle + along * half      # its narrow end, towards the controller, and the plug's
    table = floor + P["wire"] + 0.05
    first = [begin, begin + ahead * 8.0 + Vector((-1.0, 0.0, -5.0))] + [Vector((a, b, table)) for a, b in L.LEAD] + [near - along * 7.0 + Vector((-1.5, 0.0, 0.0)), near + along * 2.0]
    second = [far - along * 2.0, far + along * 5.0 + Vector((0.0, 0.0, 1.0)), into + Vector((-1.0, -7.0, -3.0)), into + Vector((0.0, 3.0, 0.0))]
    barrel = plugs.along("ferrite", [(-half, plugs.circle(r * 0.62, 20)), (-half + 0.8, plugs.circle(r * 0.72, 20)), (-half + 9.0, plugs.circle(r, 20)), (half - 3.0, plugs.circle(r, 20)),
                                     (half - 0.8, plugs.circle(r * 0.86, 20)), (half, plugs.circle(r * 0.7, 20))], None)
    parts += plugs.place([(grey, barrel)], 0.0, m["pad"], middle, along)[0]
    for path in (first, second):
        lying = [(a, b, max(c, table)) for a, b, c in curve([tuple(p) for p in path], 5)]
        parts.append(black(strip("cable", tube_rings(lying, P["wire"]), m["pad"], closed=True)))
    return [smoothed(part, 45.0) for part in parts]


def controller(m):
    """The controller lying in front of the console. Returns its fixed parts, its moving ones ({name: (part, place)}), and the
    way out of its face, which its buttons sink along."""
    fixed = plate(m)
    for side in (-1, 1):
        fixed += [disc(m, side), smoothed(tinted(solid("grip", grip_rings(P["grip"], side, P["square"]), m["pad"]), m), 70.0)] + shoulder(m, side)
    select, start = small(m)
    fixed.append(select)
    x, y = P["start"][:2]
    moving = dict(start=(start, (x, y, P["plate"][2])), dpad=(arms(m), (-P["disc"], 0.0, 0.0)))
    for name, (dx, dy) in dict(triangle=(0, 1), circle=(1, 0), cross=(0, -1), square=(-1, 0)).items():
        moving[name] = (button(m, name), (P["disc"] + P["button"] * dx, P["button"] * dy, 0.0))
    x, y = L.PAD_AT["at"]
    lie = Matrix.Rotation(math.radians(L.PAD_AT["turn"]), 4, "Z") @ Matrix.Rotation(math.radians(P["tip"]), 4, "X")
    low = min((lie @ v.co).z for part in fixed for v in part.data.vertices)
    place = Matrix.Translation((x, y, -L.BASE["feet"][4] - low)) @ lie
    for part in fixed:
        part.data.transform(place)
    out = {}
    for name, (part, where) in moving.items():
        part.data.transform(lie.to_3x3().to_4x4())
        out[name] = (part, place @ Vector(where))
    fixed += lead(m, place)
    shade(fixed, fixed, reach=16.0, strength=0.6, rays=56, ground=-L.BASE["feet"][4])
    shade([part for part, _ in out.values()], [], strength=0.0)
    return fixed, out, lie.to_3x3() @ Vector((0.0, 0.0, 1.0))


def press(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 6 + hold)))


def play(f, f0, f1, out):
    """The controller played from f0 to f1: START, then the d-pad rocking while the buttons fire. out: the way out of its face."""
    t = phase(f, f0 + 12, f1)
    k = min(1.0, 6.0 * t, 6.0 * (1 - t)) if 0 < t < 1 else 0.0
    poses = {"start": Pose(*(out * -0.9 * press(f, f0))), "dpad": Pose(pitch=3.5 * k * math.sin(6 * math.pi * t), roll=3.5 * k * math.cos(4 * math.pi * t))}
    for name, times in dict(cross=(16, 34, 52, 70, 96, 112), square=(26, 62, 104), circle=(44, 84), triangle=(76, 120)).items():
        poses[name] = Pose(*(out * -1.5 * max(press(f, f0 + at) for at in times)))
    return poses
