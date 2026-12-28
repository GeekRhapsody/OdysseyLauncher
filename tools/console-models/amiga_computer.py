"""The Amiga card's computer (amiga.py builds the card): the Amiga 500, its keys, its drive's eject button, its lights and
the floppy, in its own frame (amiga_layout.py has the measurements). Blender's Python.

The case is four solids, as the real one's mouldings read: the shell, its side outline across its whole width (the round
nose, the deck, the steeper strip above it, the wall down to the ledge, and the hollow under the deck); the raised back,
its walls a little in from the shell's; the comb of 76 teeth behind it; and the base, narrower towards the table. The wells
are cut into the deck, the drive's slot, the hollow for the fingers and the scoop under them into the right end, and the
back's opening behind its ports. The 94 keys stand in their wells, each row's tops leaning its own way, dished, with the
real legends. The vents, the comb's gaps, the seams, the lettering and the ports are printed (amiga_print.py).
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import amiga_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import bevel, boolean, box, new_object, prism_x
from retro_pc_kit import grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
HALF = L.WIDTH / 2

# The deck's frame: x across, s up the slope, h off it.
DECK = Matrix.Translation((0.0, 0.0, L.DECK)) @ Matrix.Rotation(L.SLOPE, 4, "X")
PRESS = DECK.to_3x3() @ Vector((0.0, 0.0, -L.PRESS))       # a key's travel, in the model's frame


def tint(obj, mat, name):
    return coloured(obj, mat, ATLAS, name)


def printed(obj, mat, region, x0, y1, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; place(co)
    gives where a corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


def seen_from_above(obj, mat, keep):
    return printed(obj, mat, "top", -HALF, L.DEPTH, L.WIDTH, L.DEPTH, lambda co: (co.x, co.y), keep)


# ---- The case --------------------------------------------------------------------------------------------------------

def shell(mat):
    """The shell, its wells, its scoop and the opening behind its ports cut."""
    body = prism_x("a500", L.SHELL, -HALF, HALF, mat)
    bevel(body, 3.0, segments=3)
    for outline in L.wells():
        boolean(body, solid("well", [[DECK @ Vector((x, s, h)) for x, s in outline] for h in (-L.WELL, 16.0)], mat))
    (y0, y1), (low, high), inner = L.SCOOP["y"], L.SCOOP["z"], HALF - L.SCOOP["deep"]
    section = [(inner, L.SCOOP["lip"]), (HALF + 1.0, low - 0.8), (HALF + 1.0, high), (inner, high)]
    boolean(body, solid("scoop", [[(x, y, z) for x, z in section] for y in (y0, y1)], mat))
    boolean(body, box("opening", 14.0 - HALF, HALF - 14.0, 316.0, 330.0, 5.0, 25.4, mat))
    return grid(body, 24.0)


def back(mat):
    """The raised back, the drive's slot and the hollow for the fingers cut into its right wall."""
    b = L.BACK
    body = prism_x("back", b["profile"], -b["half"], b["half"], mat)
    bevel(body, 1.0, segments=2)
    y0, y1, z0, z1 = L.SLOT
    f0, f1 = L.FINGERS["y"]
    boolean(body, box("fingers", b["half"] - L.FINGERS["deep"], b["half"] + 5.0, f0, f1, 30.0, 70.0, mat))
    boolean(body, box("slot", 122.0, b["half"] + 5.0, y0, y1, z0, z1, mat))
    return grid(body, 26.0)


def fins(mat):
    """The comb behind the raised back: one block, the gaps between its teeth printed (cut, they are a chequer in the grid)."""
    f = L.FINS
    body = prism_x("fins", f["profile"], -f["half"], f["half"], mat)
    bevel(body, 0.8, segments=1)
    return grid(body, 40.0, "x")


def case(mat):
    """The whole case, tinted and printed."""
    body, raised, comb = shell(mat), back(mat), fins(mat)
    base = solid("base", [[(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)] for z, w, y0, y1 in L.BASE], mat)
    tall = L.HEIGHT
    well = lambda c: abs(c.x) < HALF - 7.0 and height(c) < -0.3 and 20.0 < c.y < 143.0 and c.z > 11.0  # noqa: E731
    for part in (body, raised, comb, grid(base, 40.0, "xy")):
        tint(part, mat, "case")
        printed(part, mat, "back", -HALF, tall, L.WIDTH, tall, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.5 and c.y > 290.0)
        printed(part, mat, "right", 0.0, tall, L.DEPTH, tall, lambda co: (co.y, co.z),
                lambda c, n: n.x > 0.7 and c.x > HALF - 16.0)
        printed(part, mat, "left", 0.0, tall, L.DEPTH, tall, lambda co: (L.DEPTH - co.y, co.z),
                lambda c, n: n.x < -0.7 and c.x < 16.0 - HALF)
    for part in (body, raised, comb):
        seen_from_above(part, mat, lambda c, n: n.z > 0.5 and c.z > 12.0)
    paint(body, mat, ATLAS.swatch("well"), lambda c, n, name: well(c))
    y0, y1, z0, z1 = L.SLOT
    slot = lambda c: 121.0 < c.x < L.BACK["half"] - 0.3 and y0 - 0.1 < c.y < y1 + 0.1 and z0 - 0.1 < c.z < z1 + 0.1  # noqa: E731
    paint(raised, mat, ATLAS.swatch("black"), lambda c, n, name: slot(c) and not (n.x > 0.7 and c.x > 224.0))
    paint(body, mat, ATLAS.swatch("black"),                    # the slot's floor is the shell's top
          lambda c, n, name: n.z > 0.8 and 100.0 < c.x < 229.0 and y0 < c.y < y1 and 36.0 < c.z < 39.0)
    return [body, raised, comb, base]


def height(p):
    """How far off the deck a point stands."""
    return (DECK.inverted() @ Vector(p)).z


# ---- The keys --------------------------------------------------------------------------------------------------------

def plan(key):
    """A key's foot's outline seen along the deck's normal, (x0, x1, s0, s1), and its top's front and back, (s, h)."""
    foot, rear = L.FEET[key.row], L.FEET[key.row - key.rows + 1]
    (sf, hf), (sb, hb) = L.TOPS[key.row][0], L.TOPS[key.row - key.rows + 1][1]
    return (key.x + 0.55, key.x + key.w * L.U - 0.55, foot, rear + L.U - 1.1), (foot + sf, hf), (rear + sb, hb)


def key_solid(key, mat):
    """A key: its foot in the well, its sides leaning in to its top, whose corners are round and whose middle is dished."""
    (x0, x1, s0, s1), (sf, hf), (sb, hb) = plan(key)
    side, low = 2.75, -L.SKIRT

    def ring(t, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the foot to the top."""
        a, b = x0 + side * t + inset, x1 - side * t - inset
        front, rear = s0 + (sf - s0) * t + inset, s1 + (sb - s1) * t - inset
        level = lambda s: low + (hf + (hb - hf) * (s - sf) / (sb - sf) - low) * t + up  # noqa: E731
        return [(x, s, level(s)) for x, s in rounded((a + b) / 2, (front + rear) / 2, b - a, rear - front, 0.9 + 1.3 * t, 2)]
    rings = [ring(0.0), ring(0.36), ring(0.95), ring(1.0, 0.8, 0.1)]
    return dished(solid("key_" + key.name, rings, mat), 0.55 if key.name != "space" else 0.0)


def return_solid(mat):
    """Return: an L over two rows, its top one plane."""
    a, b, c = (L.MAIN + u * L.U for u in L.RETURN)
    s0, s1, s2 = L.FEET[3], L.FEET[2], L.FEET[2] + L.U - 1.1
    (sf, hf), (sb, hb) = L.TOPS[3][0], L.TOPS[2][1]
    front, rear, low = s0 + sf, s1 + sb, -L.SKIRT
    level = lambda s: hf + (hb - hf) * (s - front) / (rear - front)  # noqa: E731

    def outline(t, inset=0.0, up=0.0):
        d = 2.75 * t + inset
        f, step, r = s0 + sf * t + inset, s1 - 2.6 * t - inset - 1.0, s2 + (rear - s2) * t - inset
        d += 0.55
        points = [(a + d, f), (c - d, f), (c - d, r), (b + d, r), (b + d, step), (a + d, step)]
        return [(x, s, low + (level(s) - low) * t + up) for x, s in points]
    return solid("key_return", [outline(0.0), outline(0.95), outline(1.0, 0.7, 0.1)], mat)


def dished(obj, deep):
    """The top's face made a shallow dish, and the foot's face, which nobody sees, taken away."""
    name, mesh, mat = obj.name, obj.data, obj.data.materials[0]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    caps = sorted((f for f in bm.faces if len(f.verts) > 4), key=lambda f: f.calc_center_median().z)
    middle = bmesh.ops.poke(bm, faces=[caps[1]])["verts"][0]
    middle.co.z -= deep
    bmesh.ops.delete(bm, geom=[caps[0]], context="FACES_ONLY")
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return new_object(name, bm, mat)


def keys(mat, pressed):
    """The keys in their wells: the ones the clip presses apart, by name."""
    cells = L.front_cells()
    static, moving = [], {}
    for key in L.keyboard():
        cap = key_solid(key, mat)
        tint(cap, mat, "dark_side" if key.dark else "light_side")
        if key.name in cells:
            print_front(cap, mat, key, cells[key.name])
        cap.data.transform(DECK)
        seen_from_above(cap, mat, lambda c, n: n.z > 0.86)
        smoothed(cap, 38.0)
        if key.name in pressed:
            moving[key.name] = cap
        else:
            static.append(cap)
    enter = tint(return_solid(mat), mat, "dark_side")
    enter.data.transform(DECK)
    seen_from_above(enter, mat, lambda c, n: n.z > 0.86)
    return static + [smoothed(enter, 38.0)], moving


def print_front(cap, mat, key, cell):
    """The legend on the front of one of the number pad's keys."""
    _, (sf, hf), _ = plan(key)
    x, y, w, h = cell
    wide, middle = L.U, key.x + key.w * L.U / 2
    paint(cap, mat, lambda co: ((x + min(1.0, max(0.0, (co.x - middle) / wide + 0.5)) * w) / L.ATLAS,
                                1 - (y + min(1.0, max(0.0, (hf - co.z) / L.FRONT_TALL)) * h) / L.ATLAS),
          lambda c, n, name: n.y < -0.6 and n.z < 0.8)


# ---- The drive and the lights ----------------------------------------------------------------------------------------

def eject_button(mat):
    y0, y1, z0, z1, out = L.EJECT_BUTTON
    button = box("eject", HALF - 2.0, HALF + out, y0, y1, z0, z1, mat)
    bevel(button, 0.8, segments=2)
    return smoothed(tint(button, mat, "case"))


def drive_light(mat):
    """The drive light lit: a bar just over the printed one, its middle at its origin; and its place."""
    (x0, x1), y, w = L.LIGHTS["x"], L.LIGHTS["drive"], L.LIGHTS["tall"]
    middle = Vector(((x0 + x1) / 2, y, L.DECK + y * math.tan(L.SLOPE)))
    lit = box("drive_light", x0 - middle.x, x1 - middle.x, -w / 2 - 0.1, w / 2 + 0.1, 0.05, 0.3, mat)
    lit.data.transform(Matrix.Rotation(L.SLOPE, 4, "X"))
    return tint(lit, mat, "green"), middle


def floppy(mat):
    """The floppy, its middle at its origin, its shutter's edge towards -x (into the drive), its label up."""
    l, w, t = L.DISK["length"], L.DISK["width"], L.DISK["thickness"]
    part = box("floppy", -l / 2, l / 2, -w / 2, w / 2, -t / 2, t / 2, mat)
    bevel(part, 0.8, segments=2)
    tint(part, mat, "disk")
    printed(part, mat, "disk_top", 0.0, w, l, w, lambda co: (co.x + l / 2, co.y + w / 2), lambda c, n: n.z > 0.9)
    printed(part, mat, "disk_bottom", 0.0, w, l, w, lambda co: (co.x + l / 2, w / 2 - co.y), lambda c, n: n.z < -0.9)
    return smoothed(part)
