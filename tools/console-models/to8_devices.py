"""What stands with the TO8D on its card (to8.py builds the card): Thomson's colour monitor, the MC 9J-936, and a floppy (to8_layout.py has
their measurements). Blender's Python.

The monitor's body behind its front is measured from photographs of its left side and back; its right side is taken to match.
"""

from mathutils import Matrix, Vector

import to8_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import bevel, boolean, box
from monitor_stand import stand
from retro_pc_kit import barrel, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
M = L.MONITOR


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, x0, y1, w, h, where, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; where(co) gives where a
    corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = where(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


# ---- The monitor -----------------------------------------------------------------------------------------------------

def window(y, grow=0.0):
    """The tube's window, its sides bowed, at y back."""
    x0, x1, z0, z1 = M["glass"]
    return [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * grow, z1 - z0 + 2 * grow, M["corner"], M["bow"])]


def shell(mat):
    """The hood in front, the low shoulders behind it, and the taller middle: three solids, each closed."""
    half, high, r = M["half"], M["high"], M["r"]

    def ring(y, w, foot, top, inset=0.0, corner=r):
        return [(x, y, z) for x, z in rounded(0.0, (foot + top) / 2, 2 * (w - inset), top - foot - 2 * inset, corner - inset * 0.6, 4)]

    def bowed(y, inset=0.0):
        return [(x, y, z) for x, z in barrel(0.0, high / 2, 2 * (half - inset), high - 2 * inset, r - inset * 0.6, M["swell"], 4, 4)]
    y, w, foot, top = M["hood"]
    front = solid("hood", [bowed(0.0, 2.6), bowed(0.8, 0.8), bowed(3.4)], mat)
    hood = solid("hood", [ring(3.3, half + 0.4, -1.0, high + 1.0), ring(y, w, foot, top), ring(y + 6.0, w, foot + 3.0, top - 2.0, 4.0)], mat)
    s, t = M["slope"], M["tail"]
    back, inset = M["end"]
    low = solid("shoulders", [ring(y - 4.0, w, foot + 6.0, top - 4.0, 3.0, 12.0), ring(*s, corner=12.0), ring(*t, corner=12.0), ring(back, t[1], t[2], t[3], inset, 16.0)], mat)
    c = M["middle"]
    (y0, y1, y2, y3), (w0, w1, w2), (z0, z1, z2) = c["y"], c["half"], c["top"]
    box_ = lambda y_, w_, top_, inset=0.0, foot_=c["foot"]: ring(y_, w_, foot_, top_, inset, 8.0)  # noqa: E731
    tall = solid("middle", [box_(y0, w0, z0, 0.0, 120.0), box_(y1, w1, z1, 0.0, 120.0), box_(y2, w2, z2), box_(y3, w2, z2 - 2.0, 8.0)], mat)
    return front, hood, low, tall


def monitor(mat, video):
    """The monitor on its stand: their parts, and its glass."""
    front, hood, low, tall = shell(mat)
    for part in (front, hood, low, tall):
        tint(part, mat, "shellside")
        tint(part, mat, "shell", lambda c, n: n.z > 0.5)
    f, half, high = M["frame"], M["half"], M["high"]
    out = lambda y, i: [(x, y, z) for x, z in barrel(0.0, high / 2, 2 * (half - f["inset"] - i), high - 2 * (f["inset"] + i), f["r"] - i * 0.6, M["swell"], 4, 4)]  # noqa: E731
    frame = solid("frame", [out(-f["out"], 2.6), out(0.9 - f["out"], 0.8), out(3.6 - f["out"], 0.0), out(1.0, 0.0)], mat)
    recess = M["recess"]
    boolean(frame, solid("funnel", [window(-f["out"] - 1.0, 5.0), window(-f["out"] + 0.3, 5.0), window(recess, 0.0), window(recess + 4.0, 0.0)], mat))
    tint(frame, mat, "shellside")
    tint(frame, mat, "shell", lambda c, n: n.z > 0.5)
    for part in (front, frame):
        printed(part, mat, "monitor", -half, high, 2 * half, high, lambda co: (co.x, co.z), lambda c, n: n.y < -0.5)
    x0, x1, z0, z1 = M["glass"]
    inside = lambda c, n: x0 - 13 < c.x < x1 + 13 and z0 - 13 < c.z < z1 + 13 and c.y > 0.1 - f["out"]  # noqa: E731
    tint(frame, mat, "funnel", inside)
    y0, y1, z = M["ribs"]
    grid(tall, z, "z")                                          # so that the ribs end at the shoulders
    printed(tall, mat, "ribs", y0, z + 74.0, y1 - y0, 74.0, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.8 and c.y > 100.0 and c.z > z)
    knobs = []
    for y in M["knobs"]:
        knob = solid("knob", [[(M["knob_x"] + q * x, y + q * v, h) for x, v in CIRCLE] for h, q in ((212.0, M["knob_r"]), (229.0, M["knob_r"]), (230.0, M["knob_r"] - 0.8))], mat)
        knobs.append(tint(knob, mat, "knob"))
    glass = curved("glass", x1 - x0 + 6.0, z1 - z0 + 6.0, M["bulge"], lambda u, v: (u, 1 - v), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector(((x0 + x1) / 2, recess + 1.6, (z0 + z1) / 2))))
    parts = [smoothed(part, 38.0) for part in [front, hood, low, tall, frame] + knobs]
    for part in parts + [glass]:
        part.data.transform(Matrix.Translation((L.AT[0], L.AT[1], L.AT[2] + L.STAND_HIGH)))
    front, back = -f["out"], M["middle"]["y"][-1]
    shelf = stand(2 * half, back - front, L.STAND_HIGH, (L.AT[0], L.AT[1] + front), mat)
    return parts + [smoothed(tint(shelf, mat, "shelf"), 38.0)], glass


CIRCLE = [(x, z) for x, z in rounded(0.0, 0.0, 2.0, 2.0, 0.999, 3)]


# ---- The floppy ------------------------------------------------------------------------------------------------------

def floppy(mat):
    """The floppy, its middle at its origin, its shutter's edge towards -x (into the drive), its label up."""
    length, w, t = L.DISK["length"], L.DISK["width"], L.DISK["thickness"]
    part = box("floppy", -length / 2, length / 2, -w / 2, w / 2, -t / 2, t / 2, mat)
    bevel(part, 0.8, segments=2)
    tint(part, mat, "disk")
    printed(part, mat, "disk", -length / 2, w / 2, length, w, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    return smoothed(part)
