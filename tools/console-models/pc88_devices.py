"""The PC-88 card's keyboard, cord, display and disk (pc88.py builds the card), each at its place; pc88_layout.py has the measurements.
Blender's Python.
"""

import math

import bmesh
from mathutils import Matrix, Vector

import pc88_layout as L
import pc98_devices
from amiga import paint, rounded, solid
from card import Atlas, coloured, curve, smoothed
from macintosh import coiled
from mega_drive_cartridge import boolean, box, join
from retro_pc_kit import grid, tube

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, bounds, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region that shows bounds (across from, to, up from, to); place(co)
    gives where a corner stands in it."""
    a0, a1, b0, b1 = bounds
    uv = ATLAS.uv(region, a1 - a0, b1 - b0)

    def at(co):
        a, b = place(co)
        return uv(min(a1 - 0.3, max(a0 + 0.3, a)) - a0, b1 - min(b1 - 0.3, max(b0 + 0.3, b)))
    paint(obj, mat, at, lambda c, n, kind: keep(c, n))
    return obj


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def key_solid(mat, key):
    """A key, tapering from the well to its top; RETURN is one key over two rows, its lower part narrower."""
    name, _, x0, x1, row, last, dark = key
    a0, a1, b0, b1 = L.cap(key)
    y0, y1 = L.ROW[last] - L.U / 2 + 0.5, L.ROW[row] + L.U / 2 - 0.5
    foot, top = [(x0 + 0.5, y0), (x1 - 0.5, y0), (x1 - 0.5, y1), (x0 + 0.5, y1)], [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    if row != last:
        step, split = L.RETURN_STEP, (L.ROW[row] + L.ROW[last]) / 2
        foot = [(x0 + step + 0.5, y0)] + foot[1:] + [(x0 + 0.5, split + 0.5), (x0 + step + 0.5, split + 0.5)]
        top = [(a0 + step, b0)] + top[1:] + [(a0, split + 2.6), (a0 + step, split + 2.6)]
    part = solid("key", [[(x, y, 0.4 - L.WELL_DEEP) for x, y in foot], [(x, y, L.KEY_TOP) for x, y in top]], mat)
    colour = "dark" if dark else "light"
    tint(part, mat, colour + "_side")
    tint(part, mat, colour + "_front", lambda c, n: n.y < -0.5)
    return printed(part, mat, "keys", L.KEYS_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.8)


def body(mat):
    """The keyboard's case: its rounded lip, its flat, the strip behind the crease falling away to the back; its wells cut; its legs."""
    k = L.KEYBOARD
    middle, deep = (k["front"] + k["back"]) / 2, k["back"] - k["front"]
    ring = lambda inset, h: [(x, y, h(y)) for x, y in rounded(0.0, middle, 2 * (k["half"] - inset), deep - 2 * inset, k["corner"] - inset * 0.6, 4)]  # noqa: E731
    foot, fall = k["under"]
    case = solid("keyboard", [ring(3.0, lambda y: foot + fall * y), ring(0.0, lambda y: -8.0), ring(0.0, lambda y: -4.6), ring(1.0, lambda y: -2.2), ring(3.4, lambda y: -0.9),
                              ring(3.8, lambda y: 0.0)], mat)
    grid(case, 58.0, "xy")
    bm = bmesh.new()
    bm.from_mesh(case.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=0.01, plane_co=(0.0, k["crease"], 0.0), plane_no=(0.0, 1.0, 0.0))
    for v in bm.verts:
        if v.co.z > -8.5 and v.co.y > k["crease"]:
            v.co.z -= k["drop"] * (v.co.y - k["crease"])
    bm.to_mesh(case.data)
    bm.free()
    for x0, x1, y0, y1 in L.WELLS:
        boolean(case, box("well", x0, x1, y0, y1, -L.WELL_DEEP, 12.0, mat))
    in_well = lambda c: any(x0 - 0.1 < c.x < x1 + 0.1 and y0 - 0.1 < c.y < y1 + 0.1 for x0, x1, y0, y1 in L.WELLS)  # noqa: E731
    tint(case, mat, "board_side")
    tint(case, mat, "board_front", lambda c, n: n.y < -0.3)
    tint(case, mat, "lip", lambda c, n: n.y < -0.3 and n.z < -0.1)             # no light comes from below: its lower edge would go to dashes
    printed(case, mat, "keys", L.KEYS_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.75)
    tint(case, mat, "well", lambda c, n: in_well(c) and -L.WELL_DEEP - 0.3 < c.z < -0.1)
    legs = [tint(box("leg", x - 12.0, x + 12.0, 158.0, 164.0, -48.0, foot + fall * 160.0 + 2.0, mat), mat, "board_side") for x in (-178.0, 178.0)]
    return [smoothed(case, 32.0)] + legs


def stood(obj, middle=None):
    """obj where the keyboard stands; or, with the middle of a key, turned as the keyboard is about that, for a node there."""
    turn = Matrix.Rotation(L.KEYBOARD["tilt"], 4, "X")
    obj.data.transform(turn @ Matrix.Translation(-middle) if middle else Matrix.Translation(L.lift(0.0, 0.0, 0.0)) @ turn)
    return obj


def keyboard(mat):
    """The keyboard at its place: its body's parts, its still keys, and those the clip presses, {node: (key, its middle)}."""
    still, moving, pressed = [], {}, L.presses()
    for key in L.keys():
        part = key_solid(mat, key)
        if key[0] in pressed:
            middle = Vector(((key[2] + key[3]) / 2, L.ROW[key[4]], 0.0))
            moving["key_" + key[0]] = (stood(part, middle), Vector(L.lift(*middle)))
        else:
            still.append(stood(part))
    return [stood(part) for part in body(mat)], still, moving


def cord(mat):
    """The keyboard's cord: out of its back at the right, coiled along the table between it and the unit, into the socket in the unit's foot."""
    c, table = L.CORD, L.UNIT["foot"]
    x0, x1 = c["coil"]
    y, z = L.KEYBOARD["at"][1] + 16.0, table + c["r"] + c["wire"] / 2
    leaves = Vector(L.lift(c["x"], L.KEYBOARD["back"] - 2.0, -13.0))
    sx, sz = L.SKIRT_PARTS["socket"]
    out = curve([tuple(leaves), (c["x"] + 5.0, leaves.y + 9.0, leaves.z - 2.0), (c["x"] + 6.0, y, z + 8.0), (x0, y, z)], 5)
    back = curve([(x1, y, z), (x1 - 8.0, y + 6.0, z + 4.0), (x1 + 20.0, y + 13.0, z + 12.0), (sx - 60.0, y + 13.0, z + 9.0), (sx - 8.0, y + 10.0, sz), (sx, L.SKIRT["face"] - 6.0, sz)], 5)
    wind = coiled([(x0, y, z), ((x0 + x1) / 2, y, z), (x1, y, z)], c["turns"], c["r"])
    parts = [tube("lead", [Vector(p) for p in out], c["wire"] * 0.85, mat, 6), tube("lead", [Vector(p) for p in back], c["wire"] * 0.85, mat, 6), tube("coil", wind, c["wire"], mat, 5)]
    plug = solid("plug", [[(sx + r * math.cos(a), d, sz + r * math.sin(a)) for a in [math.radians(30 * k) for k in range(12)]] for d, r in ((5.0, 6.0), (17.0, 7.4))], mat)
    return smoothed(tint(join(parts + [plug], "cord"), mat, "cord"), 60.0)


# ---- The display and the disk ------------------------------------------------------------------------------------------

def display(mat, video):
    """The PC-98 card's PC-KD852, moved from that card's unit to this one, at this card's size: its parts, and its glass."""
    p = L.P
    parts, glass = pc98_devices.display(mat, video)
    foot = lambda unit, shown: unit["high"] + (4.6 - p.DISPLAY["foot"]) * shown - 0.2  # noqa: E731
    (x0, y0), (x1, y1) = p.DISPLAY["at"], L.DISPLAY_AT
    where = (Matrix.Translation((x1, y1, foot(L.UNIT, L.SHOWN))) @ Matrix.Scale(L.SHOWN / p.SHOWN, 4)
             @ Matrix.Translation((-x0, -y0, -foot(p.UNIT, p.SHOWN))))
    for part in parts + [glass]:
        part.data.transform(where)
    return parts, glass


def disk(mat):
    """The disk lying as the slot takes it, its outer edge's middle at its origin, its label up."""
    size, t = L.DISK["size"], L.DISK["thick"]
    part = tint(box("disk", -size / 2, size / 2, 0.0, size, -t / 2, t / 2, mat), mat, "disk")
    return printed(part, mat, "disk", L.DISK_BOX, lambda co: (co.x + size / 2, co.y), lambda c, n: n.z > 0.9)
