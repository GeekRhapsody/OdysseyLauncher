"""What stands with the MO5 on its card (moto.py builds the card): its light pen on its curly lead, a Thomson television and a MEMO5 cartridge
(moto_layout.py has their measurements). Blender's Python.

The television's front is measured from its one photograph; its body behind that is drawn low and shortened. monitor_stand.py makes its stand.
The cartridge is as wide, as long and as thick as the memory extension's lower half, whose photographs show it; the games' own are flat in front,
going by a scan of one.
"""

import math

from mathutils import Matrix, Vector

import moto_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured, curve, smoothed
from colecovision import paced, tube
from mega_drive_cartridge import bevel, boolean, box
from monitor_stand import stand
from retro_pc_kit import barrel

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
T = L.TV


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


# ---- The television --------------------------------------------------------------------------------------------------

def window(y, grow=0.0):
    """The tube's window, its sides bowed, at y back."""
    x0, x1, z0, z1 = T["glass"]
    return [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * grow, z1 - z0 + 2 * grow, T["corner"] + grow, T["bow"], 3, 4)]


def television(mat, video):
    """The television at its place in the set, on its stand: their parts, and its glass."""
    half, (z0, z1), deep = T["half"], T["frame"], T["deep"]

    def ring(y, w, foot, top, r, inset=0.0):
        return [(x, y, z) for x, z in rounded(0.0, (foot + top) / 2, 2 * (w - inset), top - foot - 2 * inset, r - inset * 0.6, 3)]
    frame = solid("frame", [ring(0.0, half, z0, z1, T["r"], 3.0), ring(4.0, half, z0, z1, T["r"]), ring(deep, half, z0, z1, T["r"])], mat)
    recess = T["recess"]
    boolean(frame, solid("funnel", [window(-1.0, 6.0), window(0.4, 6.0), window(recess, 0.0), window(recess + 6.0, 0.0)], mat))
    (w, foot, top), (tw, tfoot, ttop), (y0, y1, y2) = T["body"], T["tail"], T["steps"]
    body = solid("body", [ring(y0 - 4.0, w, foot, top, 20.0), ring(y1, w - 6.0, foot, top - 4.0, 20.0), ring(y2, tw, tfoot, ttop, 20.0)], mat)
    bw, b0, b1, by = T["base"]
    base = solid("base", [ring(by, bw, b0, b1 + 10.0, 26.0, 2.0), ring(by + 3.0, bw, b0, b1 + 10.0, 26.0), ring(y1 - 30.0, bw, b0, b1 + 10.0, 26.0)], mat)
    parts = [frame, body, base]
    for part in parts:
        tint(part, mat, "tv")
        tint(part, mat, "tvtop", lambda c, n: n.z > 0.5)
    for part in (frame, base):
        printed(part, mat, "tv", -half, z1, 2 * half, z1, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9)
    x0, x1, g0, g1 = T["glass"]
    tint(frame, mat, "funnel", lambda c, n: x0 - 10 < c.x < x1 + 10 and g0 - 10 < c.z < g1 + 10 and (c.y > 0.3 or abs(n.y) < 0.9))
    glass = curved("glass", x1 - x0 + 16.0, g1 - g0 + 16.0, T["bulge"], lambda u, v: (u, 1 - v), video, 12, 9)
    glass.data.transform(Matrix.Translation(Vector(((x0 + x1) / 2, recess + 3.0, (g0 + g1) / 2))))
    parts = [smoothed(part, 38.0) for part in parts]
    for part in parts + [glass]:
        part.data.transform(Matrix.Translation((*L.TV_AT, L.STAND_HIGH)) @ Matrix.Scale(L.TV_MM, 4))
    shelf = stand(2 * half * L.TV_MM, y2 * L.TV_MM, L.STAND_HIGH, L.TV_AT, mat)
    return parts + [smoothed(tint(shelf, mat, "shelf"), 35.0)], glass


# ---- The light pen ---------------------------------------------------------------------------------------------------

def pen(mat):
    """The light pen on the table, its tip to the back: an aluminium bar cut away along one side of its tip, which is black."""
    long, half, high, tip = L.PEN["long"], L.PEN["wide"] / 2, L.PEN["high"], L.PEN["tip"]

    def ring(y, x1, inset=0.0):
        return [(x, y, z) for x, z in rounded((x1 - half) / 2, high / 2, x1 + half - 2 * inset, high - 2 * inset, 2.0 - inset * 0.5, 2)]
    bar = solid("pen", [ring(2.4, half), ring(long - tip, half), ring(long - 1.0, half * -0.1), ring(long, half * -0.1, 0.8)], mat)
    cut = lambda c, n: n.x > 0.2 and c.y > long - tip  # noqa: E731
    tint(bar, mat, "pen")
    tint(bar, mat, "pendark", lambda c, n: n.x < -0.8 or n.x > 0.8)
    tint(bar, mat, "tip", cut)
    cap = tint(solid("cap", [ring(0.0, half, 0.5), ring(0.6, half, -0.2), ring(2.5, half, -0.2)], mat), mat, "tip")
    button = tint(tube("button", [Vector((-half * 0.55, long - 2.0, high / 2)), Vector((-half * 0.55, long + 2.2, high / 2))], 1.4, 6, mat), mat, "tip")
    parts = [bar, cap, button]
    for part in parts:
        smoothed(part, 38.0)
        part.data.transform(Matrix.Translation((*L.PEN["at"], 0.0)) @ Matrix.Rotation(math.radians(L.PEN["turn"]), 4, "Z"))
    return parts


def lead(mat):
    """The pen's lead: its plug in the first socket, the wire down to the table, and its curls round to the pen."""
    y, z = L.SOCKETS[0]
    x = L.HALF - 1.0
    (r0, r1, r2), (body, sleeve) = L.PLUG["r"], L.PLUG["long"]
    circle = lambda at, r: [(at, y + r * math.cos(a), z + r * math.sin(a)) for a in [2 * math.pi * k / 14 for k in range(14)]]  # noqa: E731
    plug = solid("plug", [circle(x, r0), circle(x + body - 0.8, r0), circle(x + body, r0 - 0.8), circle(x + body + 0.1, r1), circle(x + sleeve, r2)], mat)
    wire = tube("wire", [Vector(p) for p in curve([(x + sleeve - 1.0, y, z)] + L.LEAD[1:], 4)], L.LEAD_R, 6, mat)
    line = paced([Vector(p) for p in curve(L.CURLS, 10)], L.CURL_PITCH / 2)
    curls = tube("curls", line, L.CURL_R, 7, mat)
    for k in range(0, len(line), 2):                            # every other ring drawn in, so that it looks wound
        for v in curls.data.vertices[k * 7:(k + 1) * 7]:
            v.co = line[k] + (v.co - line[k]) * 0.66
    return [smoothed(tint(plug, mat, "black"), 38.0), tint(wire, mat, "cord"), tint(curls, mat, "cord")]


# ---- The cartridge ---------------------------------------------------------------------------------------------------

def cartridge(mat):
    """A MEMO5 cartridge standing on its end, its top's middle at its origin, its label to the front."""
    half, long, thick = L.CART["wide"] / 2, L.CART["long"], L.CART["thick"]
    seam = thick / 2 - L.CART["seam"]
    shell = box("cartridge", -half, half, -thick / 2, seam - 0.3, -long, 0.0, mat)
    rear = box("rear", -half, half, seam + 0.3, thick / 2, -long, 0.0, mat)
    core = box("core", -half + 0.7, half - 0.7, seam - 1.0, seam + 1.0, -long + 0.7, -0.7, mat)
    for part in (shell, rear):
        bevel(part, 1.6, segments=2)
        tint(part, mat, "cart")
        tint(part, mat, "cartside", lambda c, n: abs(n.x) > 0.8)
    tint(core, mat, "groove")
    printed(rear, mat, "ribs", 0.0, long * 0.5, L.CART["wide"], long * 0.5, lambda co: (half - co.x, co.z + long * 0.78), lambda c, n: n.y > 0.9)
    (x0, x1), (z0, z1) = L.LABEL["x"], L.LABEL["z"]
    label = box("label", x0, x1, -thick / 2 - 0.3, -thick / 2 + 0.6, z0, z1, mat)
    tint(label, mat, "labelblack")
    printed(label, mat, "label", x0, z1, x1 - x0, z1 - z0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9)
    return [smoothed(part, 35.0) for part in (shell, rear, core, label)]
