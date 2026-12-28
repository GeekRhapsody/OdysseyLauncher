"""The Atari ST card's computer (atari_st.py builds the card): the 520STFM, its keys, its drive's eject button, its drive
light, its mouse and the floppy, in the computer's own frame (atari_st_layout.py has the measurements). Blender's Python.

The case is the real one's mouldings, each its side outline across its whole width: the deck's shell with its round nose,
the base under it, the band with the function keys, its cheeks reaching down over the base, and the raised back; the dark
filler shows in the grooves between them. The wells are cut into the deck, the drive's slot and its notch into the right
end, the alcove over the MIDI sockets into the left. The 85 keys stand in their wells, each row's tops leaning its own way
and hollowed from side to side, with the real UK legends. The vents, the ten function keys, the badge, the seams and the
sockets are printed (atari_st_print.py).
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import atari_st_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, curve, smoothed
from mega_drive_cartridge import bevel, boolean, box, join, new_object, prism_x
from retro_pc_kit import grid, loft, tube

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
HALF = L.WIDTH / 2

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


# ---- The case --------------------------------------------------------------------------------------------------------

def moulding(name, part, mat, edge):
    """One of the case's mouldings: its side outline across its width, its ends' edges rounded."""
    body = prism_x(name, part["outline"], -part["half"], part["half"], mat)
    bevel(body, edge, segments=3)
    return body


def deck(mat):
    """The deck's shell, its wells cut."""
    body = moulding("shell", L.SHELL, mat, 2.4)
    for outline in L.wells():
        boolean(body, solid("well", [[DECK @ Vector((x, s, h)) for x, s in outline] for h in (-L.WELL, 16.0)], mat))
    return grid(body, 24.0)


def openings(body, mat):
    """Cuts the drive's bezel, its notch and its mouth into a moulding's right end, and the alcove into its left."""
    edge = L.RAISED["half"]
    for (y0, y1, z0, z1), deep in ((L.SLOT, 3.0), (L.NOTCH, 9.0), (L.MOUTH, 110.0)):
        boolean(body, box("cut", edge - deep, edge + 5.0, y0, y1, z0, z1, mat))
    y0, y1, _, z1 = L.ALCOVE
    boolean(body, box("alcove", -edge - 5.0, 12.0 - edge, y0, y1, -5.0, z1, mat))
    return body


def raised(mat):
    return grid(openings(moulding("raised", L.RAISED, mat, 2.6), mat), 26.0)


def base(mat):
    return grid(openings(prism_x("base", L.BASE["outline"], -L.BASE["half"], L.BASE["half"], mat), mat), 40.0)


def case(mat):
    """The whole case, tinted and printed."""
    filler = box("filler", -L.FILLER["half"], L.FILLER["half"], *L.FILLER["y"], 20.0, L.FILLER["top"], mat)
    shell, band, back = deck(mat), grid(moulding("band", L.BANDED, mat, 2.6), 24.0), raised(mat)
    foot = base(mat)
    parts = [shell, foot, band, back, grid(filler, 40.0, "x")]
    tall = 59.0
    for part in parts:
        tint(part, mat, "case")
        printed(part, mat, "back", -HALF, tall, L.WIDTH, tall, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.6 and c.y > 284.0)
        printed(part, mat, "front", -HALF, 17.0, L.WIDTH, 17.0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.7 and c.y < 3.0)
        printed(part, mat, "right", 0.0, tall, L.DEPTH, tall, lambda co: (co.y, co.z), lambda c, n: n.x > 0.7 and c.x > HALF - 5.0)
        printed(part, mat, "left", 0.0, tall, L.DEPTH, tall, lambda co: (L.DEPTH - co.y, co.z),
                lambda c, n: n.x < -0.7 and c.x < 14.0 - HALF)
    for part in (shell, band, back):
        seen_from_above(part, mat, lambda c, n: n.z > 0.5 and c.z > 15.0)
    tint(shell, mat, "well", lambda c, n: abs(c.x) < HALF - 7.0 and 10.0 < c.y < 112.0 and -L.WELL - 0.5 < height(c) < -0.3)
    tint(filler, mat, "mouse")
    edge = L.RAISED["half"]
    inside = lambda c, slot, deep: (edge - deep - 0.1 < c.x < edge - 0.2 and slot[0] - 0.1 < c.y < slot[1] + 0.1  # noqa: E731
                                    and slot[2] - 0.1 < c.z < slot[3] + 0.1)
    for part in (back, foot):
        tint(part, mat, "vent", lambda c, n: inside(c, L.SLOT, 3.0) or inside(c, L.NOTCH, 9.0))
        tint(part, mat, "black", lambda c, n: inside(c, L.MOUTH, 110.0) and c.x < edge - 3.05)
    return parts


def height(p):
    """How far off the deck a point stands."""
    return (DECK.inverted() @ Vector(p)).z


# ---- The keys --------------------------------------------------------------------------------------------------------

def key_solid(key, mat):
    """A key: its foot in the well, its sides leaning in to its top, whose corners are round; hollowed from side to side, but for the
    long ones."""
    x0, x1 = key.x + 0.55, key.x + key.w * L.U - 0.55
    foot, rear = L.FEET[key.row], L.FEET[key.row - key.rows + 1]
    (sf, hf), (sb, hb) = L.TOPS[key.row][0], L.TOPS[key.row - key.rows + 1][1]
    s0, s1, sf, sb = foot, rear + L.U - 1.1, foot + sf, rear + sb
    low, lean = -L.SKIRT, L.SIDE - 0.55

    def ring(t, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the foot to the top, with a corner in the middle of its front and its back."""
        a, b = x0 + lean * t + inset, x1 - lean * t - inset
        front, back = s0 + (sf - s0) * t + inset, s1 + (sb - s1) * t - inset
        level = lambda s: low + (hf + (hb - hf) * (s - sf) / (sb - sf) - low) * t + up  # noqa: E731
        points = rounded((a + b) / 2, (front + back) / 2, b - a, back - front, 0.9 + 1.0 * t, 2)
        points = points[:3] + [((a + b) / 2, back)] + points[3:9] + [((a + b) / 2, front)] + points[9:]
        return [(x, s, level(s)) for x, s in points]
    rings = [ring(0.0), ring(0.4), ring(0.95), ring(1.0, 0.7, 0.1)]
    return hollowed(solid("key_" + key.name, rings, mat), {1: 0.9, 1.5: 0.7}.get(key.w, 0.5 if key.w < 2 else 0.0))


def hollowed(obj, deep):
    """The top's face let in along its middle, from its front to its back, and the foot's face, which nobody sees, taken away."""
    name, mesh, mat = obj.name, obj.data, obj.data.materials[0]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    caps = sorted((f for f in bm.faces if len(f.verts) > 4), key=lambda f: f.calc_center_median().z)
    middle = sum(v.co.x for v in caps[1].verts) / len(caps[1].verts)
    top = [v for v in caps[1].verts]
    poked = bmesh.ops.poke(bm, faces=[caps[1]])["verts"][0]
    for v in [poked] + [v for v in top if abs(v.co.x - middle) < 0.01]:
        v.co.z -= deep
    bmesh.ops.delete(bm, geom=[caps[0]], context="FACES_ONLY")
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return new_object(name, bm, mat)


def return_solid(mat):
    """Return: an L over two rows, its top one plane."""
    a, b, c = (L.MAIN + u * L.U for u in L.RETURN)
    s0, s1, s2 = L.FEET[3], L.FEET[2], L.FEET[2] + L.U - 1.1
    (sf, hf), (sb, hb) = L.TOPS[3][0], L.TOPS[2][1]
    front, rear, step, low = s0 + sf, s1 + sb, s0 + L.TOPS[3][1][0], -L.SKIRT
    level = lambda s: hf + (hb - hf) * (s - front) / (rear - front)  # noqa: E731

    def outline(t, inset=0.0, up=0.0):
        d = 0.55 + (L.SIDE - 0.55) * t + inset
        f, k, r = s0 + sf * t + inset, s1 - 1.1 + (step - s1 + 1.1) * t - inset, s2 + (rear - s2) * t - inset
        points = [(a + d, f), (c - d, f), (c - d, r), (b + d, r), (b + d, k), (a + d, k)]
        return [(x, s, low + (level(s) - low) * t + up) for x, s in points]
    return solid("key_return", [outline(0.0), outline(0.95), outline(1.0, 0.7, 0.1)], mat)


def keys(mat, pressed):
    """The keys in their wells: the ones the clip presses apart, by name."""
    static, moving = [], {}
    for name, cap in [(key.name, key_solid(key, mat)) for key in L.keyboard()] + [("return", return_solid(mat))]:
        tint(cap, mat, "key_side")
        cap.data.transform(DECK)
        seen_from_above(cap, mat, lambda c, n: n.z > 0.86)
        smoothed(cap, 38.0)
        if name in pressed:
            moving[name] = cap
        else:
            static.append(cap)
    return static, moving


# ---- The drive and its light -----------------------------------------------------------------------------------------

def eject_button(mat):
    edge, out = L.RAISED["half"], L.EJECT_BUTTON["out"]
    button = prism_x("eject", L.EJECT_BUTTON["outline"], edge - 2.0, edge + out, mat)
    bevel(button, 0.5, segments=2)
    return smoothed(tint(button, mat, "fkey"))


def drive_light(mat):
    """The drive light lit: a bar just over the printed slot, its middle at its origin; and its place."""
    x0, x1, y0, y1 = L.DRIVE_LIGHT
    middle = Vector(((x0 + x1) / 2, (y0 + y1) / 2, L.BAND + L.RISE * (y0 + y1) / 2))
    outline = [(x0, y0), (x1 - 1.4, y0), (x1, y1), (x0 + 1.4, y1)]
    ring = lambda up: [(x - middle.x, y - middle.y, L.RISE * (y - middle.y) + up) for x, y in outline]  # noqa: E731
    return tint(solid("drive_light", [ring(0.05), ring(0.35)], mat), mat, "amber"), middle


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

def arch(x0, x1, z0, top, left, right):
    """A cross-section of the mouse, from its foot z0 to its top, its two top corners rounded by left and right."""
    points = [(x1, z0)]
    for cx, r, a0 in ((x1 - right, right, 0), (x0 + left, left, 90)):
        turns = [math.radians(a0 + 22.5 * k) for k in range(5)]
        points += [(cx + r * math.cos(a), top - r + r * math.sin(a)) for a in turns]
    return points + [(x0, z0)]


def mouse(mat):
    """The mouse where it lies: its body with its right button and its cord; and its left button apart."""
    (w, d), (foot, crest, end), long = L.MOUSE["size"], L.MOUSE["heights"], L.MOUSE["buttons"]
    half, split, r, seam = w / 2, d / 2 - long, 7.0, 9.0
    level = lambda y: crest + (end - crest) * (y - split) / long  # noqa: E731
    tray = solid("tray", [[(-half + i, i + 1.0 - d / 2, z), (half - i, i + 1.0 - d / 2, z), (half - i, d / 2 - i, z),
                           (-half + i, d / 2 - i, z)] for z, i in ((0.0, 3.4), (seam, 0.8), (end - 6.0, 0.8))], mat)
    palm = loft("palm", [(-d / 2, arch(-half, half, seam, foot, r, r)), (split, arch(-half, half, seam, crest, r, r))], mat)
    button = lambda name, x0, x1, a, b: loft(name, [(split, arch(x0, x1, seam, level(split), a, b)),  # noqa: E731
                                                    (d / 2 - 2.0, arch(x0, x1, seam, level(d / 2 - 2.0), a, b)),
                                                    (d / 2, arch(x0 + 0.8, x1 - 0.8, seam, end - 2.0, a, b))], mat)
    right, left = button("right", 0.05, half, 0.4, r), button("mouse_button", -half, -0.05, r, 0.4)
    cord = tint(tube("cord", [Vector(p) for p in curve(L.CORD, 5)], 2.3, mat), mat, "cord")
    body = [tint(tray, mat, "mouse"), palm, right]
    bevel(palm, 1.0, segments=2, angle=50)
    for part in (palm, right, left):
        tint(grid(part, 14.0), mat, "mouse")
        printed(part, mat, "mouse", -half, d / 2, w, d, lambda co: (co.x, co.y), lambda c, n: n.z > 0.8)
    for part in (tray, palm):
        printed(part, mat, "heel", -half, foot, w, foot, lambda co: (co.x, co.z), lambda c, n: n.y < -0.7 and c.y < 2.0 - d / 2)
    whole = join([smoothed(part, 40.0) for part in body + [cord]], "mouse")
    for part in (whole, smoothed(left, 40.0)):
        part.data.transform(Matrix.Translation((*L.MOUSE["at"], 0.0)))
    return whole, left
