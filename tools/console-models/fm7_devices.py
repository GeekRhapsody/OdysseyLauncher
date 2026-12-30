"""What Fujitsu show with the FM-7 on its card (fm7.py builds the card): the 12-inch colour display, the data recorder with its keys and lid,
and a cassette (fm7_layout.py has their measurements). Blender's Python.

The display is cut short behind its hood and stands on monitor_stand.py's plain stand, and the recorder's lid, well and hubs are a plain
portable's: no photograph found shows them.
"""

from mathutils import Matrix, Vector

import fm7_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import bevel, boolean, box, prism_x
from monitor_stand import stand
from relief import lathe
from retro_pc_kit import barrel, cylinder, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
D, R = L.DISPLAY, L.RECORDER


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


# ---- The display -----------------------------------------------------------------------------------------------------

def tube_outline(y, grow=0.0):
    """The glass's outline, its sides a little bowed, at y back."""
    x0, x1, z0, z1 = D["glass"]
    return [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * grow, z1 - z0 + 2 * grow, D["corner"], D["swell"])]


def display(mat, video):
    """The display at its place in the set, on its stand: their parts, and its glass."""
    half, foot, high = D["half"], D["foot"], D["high"]

    def ring(y, w, top, inset=0.0, low=foot):
        middle = (top + low) / 2
        return [(x, y, z) for x, z in rounded(0.0, middle, 2 * (w - inset), top - low - 2 * inset, D["r"] - inset, 3)]
    y1, w1, top1 = D["tail"]
    shell = solid("display", [ring(0.0, half, high, 3.0), ring(1.0, half, high, 1.0), ring(3.5, half, high), ring(D["hood"], D["back_half"], high + 3.0),
                              ring(D["hood"] + 4.0, D["back_half"] - 4.0, high - 2.0), ring(y1 + 30.0, w1, top1)], mat)
    x0, x1, z0, z1 = D["panel"]
    sunk, recess = D["sunk"], D["recess"]
    boolean(shell, solid("panel", [[(x, y, z) for x, z in rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, D["panel_r"], 3)] for y in (-5.0, sunk)], mat))
    boolean(shell, solid("funnel", [tube_outline(sunk - 1.0, 8.0), tube_outline(sunk + 0.4, 8.0), tube_outline(recess), tube_outline(recess + 4.0)], mat))
    grid(shell, 70.0, "xz")
    tint(shell, mat, "dispside")
    tint(shell, mat, "disp", lambda c, n: n.z > 0.5)
    w, h = 2 * half, high - foot
    printed(shell, mat, "display", -half, high, w, h, lambda co: (co.x, co.z), lambda c, n: n.y < -0.5 and c.y < sunk + 0.1)
    inside = lambda c, n: x0 - 0.1 < c.x < x1 + 0.1 and z0 - 0.1 < c.z < z1 + 0.1 and 0.05 < c.y < recess + 4.5  # noqa: E731
    tint(shell, mat, "bevel", lambda c, n: inside(c, n) and not (n.y < -0.5 and c.y < sunk + 0.1))
    parts = [shell]
    for x, z in D["knobs"]:
        parts.append(tint(cylinder("knob", x, z, D["knob_r"], -8.0, sunk + 1.0, mat, 18, D["knob_r"] - 1.2), mat, "knob"))
        parts.append(tint(box("mark", x - 0.6, x + 0.6, -8.3, -7.0, z + 1.5, z + D["knob_r"] - 1.6, mat), mat, "word"))
    gx0, gx1, gz0, gz1 = D["glass"]
    glass = curved("glass", gx1 - gx0 + 6.0, gz1 - gz0 + 6.0, D["bulge"], lambda u, v: (u, 1 - v), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector(((gx0 + gx1) / 2, recess, (gz0 + gz1) / 2))))
    for part in parts + [glass]:
        part.data.transform(Matrix.Translation(L.AT["display"]))
    parts.append(tint(stand(2 * half, y1 + 30.0, L.STAND_HIGH, L.AT["display"][:2], mat), mat, "shelf"))
    return [smoothed(part, 35.0) for part in parts], glass


# ---- The recorder ----------------------------------------------------------------------------------------------------

SLOPE = (R["back"] - R["front"]) / R["depth"]


def top(y):
    """The recorder's top, off the table."""
    return R["front"] + SLOPE * y


def on_top(obj, mat, keep):
    return printed(obj, mat, "recorder", -R["half"], R["depth"], 2 * R["half"], R["depth"], lambda co: (co.x, co.y), keep)


def behind_keys(c, n):
    """The back of the keys' gap, in the recorder's frame: the sliver that shows over the keys is far under a pixel in the grid."""
    return n.y < -0.9 and 0.0 < c.y - R["keys"]["y"][1] < 1.5


def recorder(mat):
    """The recorder at its place in the set: its dark base, its light top shell with the keys' gap and the cassette's well, and the hubs."""
    half, d, base = R["half"], R["depth"], R["base"]

    def ring(inset, z):
        return [(x, y, z(y) if callable(z) else z) for x, y in rounded(0.0, d / 2, 2 * (half - inset), d - 2 * inset, 5.0, 2)]
    under = solid("under", [ring(5.0, 0.0), ring(1.2, 5.0), ring(0.4, base)], mat)
    shell = solid("shell", [ring(0.4, base), ring(0.0, base + 0.6), ring(0.8, lambda y: top(y) - 1.4), ring(2.6, top)], mat)
    k, (a, b, c, e) = R["keys"], R["well"]
    x0, x1 = k["x0"] - 0.6, k["x0"] + k["count"] * k["pitch"] + 0.6
    for part in (under, shell):
        boolean(part, box("gap", x0, x1, -9.0, k["y"][1] + 1.2, base - 15.0, 90.0, mat))
    floor = top(c) - R["sunk"]
    for part in (under, shell):
        boolean(part, box("well", a, b, c, e, floor, 90.0, mat))
    grid(shell, 60.0, "y")
    tint(under, mat, "recbase")
    tint(shell, mat, "recside")
    on_top(shell, mat, lambda c_, n: n.z > 0.7 and c_.z > base + 2.5)
    sunk = lambda c_, n: a - 0.2 < c_.x < b + 0.2 and c - 0.2 < c_.y < e + 0.2 and c_.z < top(c_.y) - 0.3  # noqa: E731
    front = lambda c_, n: x0 - 0.2 < c_.x < x1 + 0.2 and c_.y < k["y"][1] + 1.4 and (abs(n.x) > 0.9 or n.y < -0.9 and c_.y > 4.0)  # noqa: E731
    for part in (under, shell):
        tint(part, mat, "floor", lambda c_, n: sunk(c_, n) or front(c_, n) or (n.z > 0.9 and c_.z < base - 5.0 and c_.y < 60.0))
    tint(shell, mat, "reckey", behind_keys)
    parts = [under, shell]
    h0, h1, y = R["hubs"]
    for x in (h0, h1):
        hub = tint(lathe("hub", [(4.0, floor - 0.5), (4.0, floor + 1.0), (2.6, floor + 8.0), (0.0, floor + 8.6)], mat, 10), mat, "hub")
        hub.data.transform(Matrix.Translation((x, y, 0.0)))
        parts.append(hub)
    for part in parts:
        smoothed(part, 35.0).data.transform(Matrix.Translation(L.AT["recorder"]))
    return parts


def recorder_keys(mat):
    """The six keys, each its middle's foot at its origin, and where that is in the set."""
    k, out = R["keys"], []
    (y0, y1), foot = k["y"], R["base"] - 8.0
    for n in range(k["count"]):
        x = k["x0"] + k["pitch"] * (n + 0.5)
        side = [(y0, foot), (y0, top(y0) - 2.0), (y0 + 2.0, top(y0) + 0.4), (y1 - 14.0, top(y1) + 1.0), (y1, top(y1) + 1.4), (y1, foot)]
        key = prism_x("reckey", side, x - k["w"] / 2, x + k["w"] / 2, mat)
        bevel(key, 0.7, segments=1, angle=30)
        tint(key, mat, "reckey")
        on_top(key, mat, lambda c, n_: n_.z > 0.8)
        at = Vector((x, (y0 + y1) / 2, foot))
        key.data.transform(Matrix.Translation(-at))
        out.append((smoothed(key, 35.0), at + Vector(L.AT["recorder"])))
    return out


def lid(mat):
    """The lid, a frame round its dark window, its hinge's middle at its origin, lying on the shell; and where that is in the set."""
    x0, x1, y0, y1 = R["lid"]
    plate = box("lid", x0, x1, y0, y1, 0.1, R["thick"], mat)
    bevel(plate, 0.6, segments=1)
    tint(plate, mat, "lid")
    on_top(plate, mat, lambda c, n: n.z > 0.9)
    hinge = Vector((0.0, y1, top(y1)))
    for v in plate.data.vertices:
        v.co.z += (v.co.y - y1) * SLOPE
        v.co.y -= y1
    return smoothed(plate, 35.0), hinge + Vector(L.AT["recorder"])


def cassette(mat):
    """The cassette lying flat with its label up, its middle at its origin; and its seat over the hubs."""
    w, d, t = L.CASSETTE["size"]
    part = box("cassette", -w / 2, w / 2, -d / 2, d / 2, -t / 2, t / 2, mat)
    bevel(part, 1.2, segments=2)
    tint(part, mat, "cassette")
    printed(part, mat, "cassette", -w / 2, d / 2, w, d, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    h0, h1, y = R["hubs"]
    floor = top(R["well"][2]) - R["sunk"]
    # A cassette's hubs stand 29 mm from its back edge.
    return smoothed(part, 35.0), Vector(((h0 + h1) / 2, y + 29.0 - d / 2, floor + t / 2 + 0.3)) + Vector(L.AT["recorder"])
