"""The Coleco ADAM card's other parts (adam.py builds the card): the hand controller in the holder at the keyboard's right end with its
cord, the television on the console, and the data pack (adam_layout.py has their measurements). Blender's Python.

The controller is the ColecoVision's, built by colecovision.py's own functions in this card's colours and lifted into place. The holder is a
piece of the keyboard's section with a trough down it, open at the back, and a pocket over the controller's foot. The cord leaves the
controller, coils along the table past the console's front corner and plugs into its right side. The television's cabinet is wood; its
moulding, control panel and loudspeaker are printed, and it's cut short behind, where nothing sees it.
"""

import math

from mathutils import Matrix, Vector

import adam_layout as L
import colecovision as pad
import colecovision_layout as pad_layout
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured, smoothed
from clip import phase, smooth
from mega_drive_cartridge import bevel, boolean, box
from retro_pc_kit import barrel, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
T = L.TV


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, x0, y1, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; place(co)
    gives where a corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


# ---- The controller --------------------------------------------------------------------------------------------------

def holder(mat):
    """The holder on the keyboard's slope: two rails, the trough between them, and the pocket."""
    (x0, x1), (t0, t1), (u0, u1), thick = L.HOLDER["x"], L.HOLDER["trough"], L.KB_U, L.THICK

    def ring(inset, h, r=6.0):
        return [L.place(x, u, h(u) if callable(h) else h) for x, u in rounded((x0 + x1) / 2, (u0 + u1) / 2, x1 - x0 - 2 * inset, u1 - u0 - 2 * inset, r, 3)]
    foot = lambda u: -thick["top"] - thick["front"] - (thick["back"] - thick["front"]) * (u - u0) / (u1 - u0)  # noqa: E731
    base = solid("holder", [ring(3.0, foot), ring(0.0, -thick["top"]), ring(0.6, -2.6), ring(2.0, -0.7), ring(4.6, 0.0)], mat)
    deep = -L.HOLDER["deep"]
    boolean(base, solid("trough", [[L.place(x, u, h) for x, u in ((t0, -8.0), (t1, -8.0), (t1, u1 + 30.0), (t0, u1 + 30.0))] for h in (deep, 20.0)], mat))
    tint(base, mat, "side")
    p0, p1 = L.HOLDER["pocket"]
    pocket = solid("pocket", [[L.place(x, u, h) for u, h in L.POCKET] for x in (p0, p1)], mat)
    bevel(pocket, 2.4, segments=2, angle=50)
    return [smoothed(base, 40.0), smoothed(tint(pocket, mat, "side"), 50.0)]


def lying():
    """The controller's frame as it lies in the holder."""
    x, u, h, lean = L.PAD_AT
    return (Matrix.Translation(L.place(x, u, h)) @ Matrix.Rotation(math.radians(L.TILT + lean), 4, "X") @ Matrix.Scale(L.PAD_SCALE, 4))


def controller(mat):
    """The controller in its holder, its face printed: what stays still, and its knob, key 1 and one fire button, each with its place."""
    still, moving = pad.controller(dict(case=mat, metal=mat), lying(), True)
    x, u, h, _ = L.PAD_AT
    knob = lying() @ Vector((0.0, pad_layout.KNOB["b"], 0.0))
    paint(still[1], mat, ATLAS.swatch("pad"), lambda c, n, name: (c - knob).length > 8.5 * L.PAD_SCALE)      # its collar is white here
    return still, moving


def cord(mat):
    """The controller's cord to its plug. A core fills the coil, whose gaps would break up into dots in the grid."""
    c, frame = L.CORD, lying()
    start, out = frame @ Vector((13.0, pad_layout.PAD["b"][1] - 1.0, -15.0)), frame.to_3x3() @ Vector((0.0, 1.0, 0.0))
    line = pad.paced([start, start + out * 8.0, *[Vector(p) for p in L.CORD_PATH]], c["pitch"] / c["steps"])
    normal, end, centre = Vector((1.0, 0.0, 0.0)), len(line) - c["lead"] * 4, []
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        r = c["coil"] * smooth(phase(k, c["lead"] * 2, c["lead"] * 3)) * (1 - smooth(phase(k, end, end + c["lead"])))
        a = 2 * math.pi * k / c["steps"]
        centre.append(p + (normal * math.cos(a) + ahead.cross(normal) * math.sin(a)) * r)
    wire = tint(pad.tube("cord", centre[:end + c["lead"]] + centre[end + c["lead"]::4], c["wire"], c["sides"], mat), mat, "cord")
    core = tint(pad.tube("core", line[c["lead"] * 3:end:6], c["coil"] - 0.4, 6, mat), mat, "core")
    (x0, x1), (y0, y1), (z0, z1) = (L.PLUG[k] for k in "xyz")
    plug = box("plug", x0, x1, y0, y1, z0, z1, mat)
    bevel(plug, 2.0, segments=2)
    return [wire, core, smoothed(tint(plug, mat, "plug"), 40.0)]


# ---- The television --------------------------------------------------------------------------------------------------

def tube(y, grow=0.0):
    """The tube's outline, its sides a little bowed, at y back."""
    x0, x1, z0, z1 = T["glass"]
    return [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * grow, z1 - z0 + 2 * grow, T["corner"], T["swell"])]


def television(mat, video):
    """The set at TV_AT and TV_SCALE of its size: its parts, and its glass."""
    half, high, (deep, end) = T["half"], T["high"], T["deep"]
    cabinet = box("cabinet", -half, half, 0.0, deep, 0.0, high, mat)
    bevel(cabinet, 3.0, segments=1)
    x0, x1, z0, z1 = T["inner"]
    outer = [(x, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 - 12.0, z1 - z0 - 12.0, 16.0, 0.0)]
    recess = T["recess"]
    boolean(cabinet, solid("surround", [[(x, -4.0, z) for x, z in outer], [(x, 0.6, z) for x, z in outer], tube(recess), tube(recess + 3.0)], mat))
    grid(cabinet, 90.0, "xz")
    tint(cabinet, mat, "wood")
    printed(cabinet, mat, "tv", -half, high, 2 * half, high, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and c.y < 2.0)
    tint(cabinet, mat, "surround", lambda c, n: x0 < c.x < x1 and z0 < c.z < z1 and 0.05 < c.y < recess + 3.5)
    a, low, up = T["tail"]
    tail = solid("tail", [[(x, y, z) for x, z in rounded(0.0, (p + q) / 2, 2 * w, q - p, 14.0, 2)]
                          for y, w, p, q in ((deep - 1.0, half - 14.0, 14.0, high - 14.0), (deep + 26.0, half - 40.0, 24.0, high - 40.0), (end, a, low, up))], mat)
    tint(tail, mat, "surround")
    gx0, gx1, gz0, gz1 = T["glass"]
    glass = curved("glass", gx1 - gx0 + 14.0, gz1 - gz0 + 14.0, T["bulge"], lambda u, v: (u, 1 - v), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector(((gx0 + gx1) / 2, recess, (gz0 + gz1) / 2))))
    parts = [smoothed(cabinet, 30.0), smoothed(tail, 40.0)]
    place = Matrix.Translation(Vector(L.TV_AT)) @ Matrix.Scale(L.TV_SCALE, 4)
    for obj in parts + [glass]:
        obj.data.transform(place)
    return parts, glass


# ---- The data pack ---------------------------------------------------------------------------------------------------

def data_pack(mat):
    """The data pack, standing on its open edge, the middle of its foot at its origin, its label to the front."""
    w, thick, high = L.PACK["size"]
    part = box("pack", -w / 2, w / 2, -thick / 2, thick / 2, 0.0, high, mat)
    bevel(part, 1.4, segments=1)
    tint(part, mat, "pack")
    return printed(part, mat, "pack", -w / 2, high, w, high, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9)
