"""The Acorn Archimedes card's computer (archimedes.py builds the card): the BBC A3000, its keys, its drive's door, eject button and
light, its mouse and the floppy, in the computer's own frame (archimedes_layout.py has the measurements). Blender's Python.

The case is the real one's mouldings, each its side outline across its whole width: the tray round the keys with its round nose, the
wedge it stands on, and the raised back, whose shoulder slopes down to a step behind the function keys; the back's lower part narrows to
its foot. The keys' wells are cut into the tray, the drive's slot and the hollow under it into the right end. The 103 keys stand in their
wells, each row's tops leaning its own way and hollowed from side to side. The vents, the badges, the joints, the step round the keys'
panel, the switches and the sockets are printed (archimedes_print.py).
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import archimedes_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, curve, smoothed
from mega_drive_cartridge import bevel, boolean, box, join, new_object, prism_x
from retro_pc_kit import grid, loft, tube

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
HALF, EDGE = L.WIDTH / 2, L.BLOCK["half"]

# The deck's frame: x across, s up the slope, h off it.
DECK = Matrix.Translation((0.0, 0.0, L.DECK)) @ Matrix.Rotation(L.SLOPE, 4, "X")
PRESS = DECK.to_3x3() @ Vector((0.0, 0.0, -L.PRESS))       # a key's travel, in the model's frame


def tint(obj, mat, name, keep=None):
    """Gives a part a swatch's colour; keep(centre, normal), if given, says which of its faces."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, x0, y1, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; place(co) gives where a
    corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


def seen_from_above(obj, mat, keep):
    return printed(obj, mat, "top", -HALF, L.DEPTH, L.WIDTH, L.DEPTH, lambda co: (co.x, co.y), keep)


def height(p):
    """How far off the deck a point stands."""
    return (DECK.inverted() @ Vector(p)).z


# ---- The case --------------------------------------------------------------------------------------------------------

def moulding(name, part, mat, edge=0.0):
    """One of the case's mouldings: its side outline across its width, its ends' edges rounded."""
    body = prism_x(name, part["outline"], -part["half"], part["half"], mat)
    if edge:
        bevel(body, edge, segments=3)
    return body


def tray(mat):
    """The tray, the keys' wells cut into it."""
    body = moulding("tray", L.TRAY, mat, 2.2)
    for outline in L.wells():
        boolean(body, solid("well", [[DECK @ Vector((x, s, h)) for x, s in outline] for h in (-L.WELL, 16.0)], mat))
    return grid(body, 24.0)


def back(mat):
    """The raised back, the drive's slot and the hollow for a finger cut into its right end."""
    body = moulding("block", L.BLOCK, mat, 2.4)
    y0, y1, z0, z1 = L.SLOT
    boolean(body, box("slot", EDGE - 102.0, EDGE + 5.0, y0, y1, z0, z1, mat))
    a, b, low, high = L.HOLLOW
    boolean(body, solid("hollow", [[(EDGE + 1.0, y, low), (EDGE - 0.4, y, low), (EDGE - 6.0, y, high), (EDGE + 1.0, y, high)] for y in (a, b)], mat))
    return grid(body, 24.0)


def foot(mat):
    """The back's lower part, narrowing to its foot."""
    (top, low), (y0, y1, y2) = L.FOOT["half"], L.FOOT["y"]
    ring = lambda half, end, z: [(-half, y0, z), (half, y0, z), (half, end, z), (-half, end, z)]  # noqa: E731
    return grid(solid("foot", [ring(low, y2, 0.0), ring(top, y1, L.FOOT["top"])], mat), 40.0)


def feet(mat):
    return [rubber(x, y, mat) for x in (-205.0, 205.0) for y in (70.0, 306.0)]


def rubber(x, y, mat):
    ring = lambda r, z: [(x + r * math.cos(math.tau * k / 10), y + r * math.sin(math.tau * k / 10), z) for k in range(10)]  # noqa: E731
    return tint(solid("rubber", [ring(6.0, -L.LIFT), ring(7.0, 0.5)], mat), mat, "grey_side")


def case(mat):
    """The whole case, tinted and printed."""
    deck, raised = tray(mat), back(mat)
    parts = [deck, grid(moulding("wedge", L.WEDGE, mat), 40.0), raised, foot(mat)]
    tall = L.HEIGHT
    for part in parts:
        tint(part, mat, "case")
        printed(part, mat, "back", -EDGE, tall, 2 * EDGE, tall, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.6 and c.y > 312.0)
        printed(part, mat, "front", -HALF, 18.0, L.WIDTH, 18.0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.6 and c.y < 3.0)
        printed(part, mat, "right", 0.0, tall, L.DEPTH, tall, lambda co: (co.y, co.z), lambda c, n: n.x > 0.7 and c.x > 215.0)
        printed(part, mat, "left", 0.0, tall, L.DEPTH, tall, lambda co: (L.DEPTH - co.y, co.z), lambda c, n: n.x < -0.7 and c.x < -215.0)
    for part in (deck, raised):
        seen_from_above(part, mat, lambda c, n: n.z > 0.5 and c.z > 14.0)
    tint(deck, mat, "well", lambda c, n: abs(c.x) < 218.0 and 10.0 < c.y < 142.0 and -L.WELL - 0.5 < height(c) < -0.2)
    y0, y1, z0, z1 = L.SLOT
    tint(raised, mat, "slot", lambda c, n: EDGE - 103.0 < c.x < EDGE - 0.3 and y0 - 0.1 < c.y < y1 + 0.1 and z0 - 0.1 < c.z < z1 + 0.1)
    a, b, low, high = L.HOLLOW
    tint(raised, mat, "drive", lambda c, n: EDGE - 6.5 < c.x < EDGE - 0.05 and a - 0.1 < c.y < b + 0.1 and low - 0.1 < c.z < high - 0.1)
    return parts + feet(mat)


# ---- The keys --------------------------------------------------------------------------------------------------------

def key_solid(key, mat):
    """A key: its foot in the well, its sides leaning in to its top, whose corners are round; hollowed from side to side, but for the
    long ones."""
    x0, x1 = key.x + 0.5, key.x + key.w * L.U - 0.5
    s0, rear = L.FEET[key.row], L.FEET[key.row - key.rows + 1]
    (sf, hf), (sb, hb) = L.TOPS[key.row][0], L.TOPS[key.row - key.rows + 1][1]
    s1, sf, sb = rear + L.U - 1.0, s0 + sf, rear + sb
    low, lean = -L.SKIRT, L.SIDE - 0.5

    def ring(t, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the foot to the top, with a corner in the middle of its front and its back."""
        a, b = x0 + lean * t + inset, x1 - lean * t - inset
        front, end = s0 + (sf - s0) * t + inset, s1 + (sb - s1) * t - inset
        level = lambda s: low + (hf + (hb - hf) * (s - sf) / (sb - sf) - low) * t + up  # noqa: E731
        points = rounded((a + b) / 2, (front + end) / 2, b - a, end - front, 0.8 + 1.0 * t, 2)
        points = points[:3] + [((a + b) / 2, end)] + points[3:9] + [((a + b) / 2, front)] + points[9:]
        return [(x, s, level(s)) for x, s in points]
    rings = [ring(0.0), ring(0.95), ring(1.0, 0.7, 0.1)]
    return hollowed(solid("key_" + key.name, rings, mat), {1: 0.9, 1.5: 0.7}.get(key.w, 0.5 if key.w < 2 else 0.0))


def hollowed(obj, deep):
    """The top's face let in along its middle, from its front to its back, and the foot's face, which nobody sees, taken away."""
    name, mesh, mat = obj.name, obj.data, obj.data.materials[0]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    caps = sorted((f for f in bm.faces if len(f.verts) > 4), key=lambda f: f.calc_center_median().z)
    middle = sum(v.co.x for v in caps[1].verts) / len(caps[1].verts)
    top = list(caps[1].verts)
    poked = bmesh.ops.poke(bm, faces=[caps[1]])["verts"][0]
    for v in [poked] + [v for v in top if abs(v.co.x - middle) < 0.01]:
        v.co.z -= deep
    bmesh.ops.delete(bm, geom=[caps[0]], context="FACES_ONLY")
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return new_object(name, bm, mat)


def keys(mat, pressed):
    """The keys in their wells: the ones the clip presses apart, by name."""
    static, moving = [], {}
    for key in L.keyboard():
        cap = tint(key_solid(key, mat), mat, key.tint + "_side")
        cap.data.transform(DECK)
        seen_from_above(cap, mat, lambda c, n: n.z > 0.86)
        smoothed(cap, 38.0)
        if key.name in pressed:
            moving[key.name] = cap
        else:
            static.append(cap)
    return static, moving


# ---- The drive -------------------------------------------------------------------------------------------------------

def eject_button(mat):
    y0, y1, z0, z1 = L.EJECT_BUTTON
    button = box("eject", EDGE - 2.0, EDGE + 1.4, y0, y1, z0, z1, mat)
    bevel(button, 0.5, segments=2)
    return smoothed(tint(button, mat, "drive"))


def door(mat):
    """The door over the slot's middle, hung from its top edge, which is at its origin; and its place."""
    (y0, y1), (_, _, z0, z1) = L.DOOR, L.SLOT
    half = (y1 - y0) / 2 - 0.2
    return tint(box("door", 0.0, 0.6, -half, half, z0 - z1 + 0.6, 0.0, mat), mat, "drive"), Vector((EDGE - 1.0, (y0 + y1) / 2, z1 - 0.3))


def drive_light(mat):
    """The drive's light lit: a bar just over the printed one, its middle at its origin; and its place."""
    y0, y1, z0, z1 = L.DRIVE_LIGHT
    w, h = (y1 - y0) / 2, (z1 - z0) / 2
    return tint(box("drive_light", 0.05, 0.4, -w, w, -h, h, mat), mat, "amber"), Vector((EDGE, (y0 + y1) / 2, (z0 + z1) / 2))


def floppy(mat):
    """The floppy, its middle at its origin, its shutter's edge towards -x (into the drive), its label up."""
    l, w, t = L.DISK["length"], L.DISK["width"], L.DISK["thickness"]
    part = box("floppy", -l / 2, l / 2, -w / 2, w / 2, -t / 2, t / 2, mat)
    bevel(part, 0.8, segments=2)
    tint(part, mat, "disk")
    printed(part, mat, "disk_top", 0.0, w, l, w, lambda co: (co.x + l / 2, co.y + w / 2), lambda c, n: n.z > 0.9)
    printed(part, mat, "disk_bottom", 0.0, w, l, w, lambda co: (co.x + l / 2, w / 2 - co.y), lambda c, n: n.z < -0.9)
    return smoothed(part)


# ---- The mouse -------------------------------------------------------------------------------------------------------

def arch(half, z0, top, r):
    """A cross-section of the mouse, from z0 to its top, its two top corners round."""
    turn = lambda cx, a0: [(cx + r * math.cos(math.radians(a0 + 22.5 * k)), top - r + r * math.sin(math.radians(a0 + 22.5 * k)))  # noqa: E731
                           for k in range(5)]
    return [(half, z0)] + turn(half - r, 0) + turn(r - half, 90) + [(-half, z0)]


def mouse(mat):
    """The mouse where it lies: its body with its middle and right buttons and its cable; and its left button (Select) apart."""
    (w, d), (heel, crest, end), seam, b = L.MOUSE["size"], L.MOUSE["heights"], L.MOUSE["seam"], L.MOUSE["buttons"]
    half, y0, y1 = w / 2, -d / 2, d / 2
    split = y1 - L.MOUSE["slope"]
    level = lambda y: crest + (end - crest) * (y - split) / (y1 - split)  # noqa: E731
    base = solid("tray", [[(-half + i, y0 + i, z), (half - i, y0 + i, z), (half - i, y1 - i, z), (-half + i, y1 - i, z)]
                          for z, i in ((0.0, 2.6), (seam, 0.8))], mat)
    body = loft("body", [(y0, arch(half - 1.6, seam, heel - 3.0, 4.0)), (y0 + 1.8, arch(half, seam, heel - 0.6, 5.0)), (split, arch(half, seam, crest, 5.0)),
                         (y1 - 2.0, arch(half, seam, level(y1 - 2.0), 4.0)), (y1, arch(half - 1.4, seam, end - 2.0, 3.0))], mat)
    for part in (base, body):
        tint(grid(part, 14.0), mat, "mouse")
        printed(part, mat, "mouse", -half, y1, w, d, lambda co: (co.x, co.y), lambda c, n: n.z > 0.7)
        printed(part, mat, "heel", -half, heel, w, heel, lambda co: (co.x, co.z), lambda c, n: n.y < -0.6 and c.y < y0 + 3.0)

    def button(name, x):
        near, far = y1 - b["y"][1], y1 - b["y"][0]
        ring = lambda i, up: [(x + sx * (b["w"] / 2 - i), y, level(y) + up)  # noqa: E731
                              for sx, y in ((-1, near + i), (1, near + i), (1, far - i), (-1, far - i))]
        return tint(solid(name, [ring(0.0, -3.0), ring(0.0, b["up"] - 0.4), ring(0.6, b["up"])], mat), mat, "button")
    select = button("mouse_button", -b["pitch"])
    cable = tint(tube("cord", [Vector(p) for p in curve(L.CORD, 5)], 1.7, mat), mat, "cord")
    relief = tint(tube("relief", [Vector(p) for p in curve(L.CORD[:3], 3)][:5], 3.0, mat), mat, "cord")
    whole = join([smoothed(part, 40.0) for part in (base, body, button("menu", 0.0), button("adjust", b["pitch"]), cable, relief)], "mouse")
    for part in (whole, smoothed(select)):
        part.data.transform(Matrix.Translation((*L.MOUSE["at"], -L.LIFT)))
    return whole, select
