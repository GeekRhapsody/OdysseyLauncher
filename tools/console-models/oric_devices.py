"""The Oric card's other machines (oric.py builds the card): the cassette recorder, its lid, its keys and the cassette, and the
television, each in its own frame (oric_layout.RECORDER and TV have their measurements). Blender's Python.

The recorder is the shape of Philips's D 6600/30P, a cassette recorder sold for home computers, without its name: a silver plate on a
black body, the loudspeaker's mesh at its back, the lid over the cassette's well, hinged at its back, and six chrome keys along its
sloping front. The television is the shape of the ITT portable behind the Atmos in a magazine's photograph of 1984, without its name:
a silver top on a black case, the tube at the left of its face. It is cut short behind: from in front that's hardly seen, and the
card's fit takes its depth.
"""

from mathutils import Matrix, Vector

import oric_layout as L
from amiga import curved, paint, solid
from card import Atlas, coloured
from mega_drive_cartridge import bevel, boolean, box, prism_x
from retro_pc_kit import barrel, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
R, T = L.RECORDER, L.TV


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


# ---- The recorder ----------------------------------------------------------------------------------------------------

def from_above(obj, mat, keep):
    w, d, _ = R["size"]
    return printed(obj, mat, "recorder", 0.0, d, w, d, lambda co: (co.x, co.y), keep)


def recorder(mat):
    """The body, its silver plate with the well under the lid, and what's in the well."""
    w, d, h = R["size"]
    x0, x1, y0, y1 = R["plate"]
    low, floor = R["plate_z"], h - R["well"]
    body = prism_x("body", [(0.0, 3.0), (0.0, 14.0), (4.0, 20.0), (y0, low), (d, low), (d, 3.0), (d - 2.0, 1.5), (2.0, 1.5)], 0.0, w, mat)
    bevel(body, 1.2, segments=2, angle=40)
    keys = R["keys"]
    gap = box("gap", keys["at"][0][0] - 0.8, keys["at"][-1][1] + 0.8, -3.0, keys["y"][1] + 0.6, keys["z"][0] - 5.0, h, mat)
    boolean(body, gap)
    plate = box("plate", x0, x1, y0, y1, low - 0.6, h, mat)
    bevel(plate, 0.8, segments=2, angle=40)
    a, b, c, e = R["lid"]
    for part in (body, plate):
        boolean(part, box("well", a + 0.3, b - 0.3, c + 0.3, e - 0.3, floor, h + 5.0, mat))
    inside = lambda c_, n: a - 0.8 < c_.x < b + 0.8 and c - 0.8 < c_.y < e + 0.8 and c_.z < h - 0.3 and c_.z > floor - 1.0  # noqa: E731
    tint(body, mat, "black")
    tint(plate, mat, "silver")
    from_above(plate, mat, lambda c_, n: n.z > 0.7 and c_.z > h - 1.0)
    for part in (body, plate):
        tint(part, mat, "dark", inside)
    parts = [body, plate]
    for x, y in R["hubs"]:
        parts.append(tint(solid("hub", [[(x + r * i, y + r * j, z) for i, j in ((1, 0.4), (0.4, 1), (-0.4, 1), (-1, 0.4), (-1, -0.4),
                                                                                    (-0.4, -1), (0.4, -1), (1, -0.4))]
                                        for r, z in ((4.0, floor - 0.5), (4.0, floor + 1.0), (2.4, floor + 8.0))], mat), mat, "grille"))
    parts += [tint(box("foot", x - 6.0, x + 6.0, y - 4.0, y + 4.0, 0.0, 2.0, mat), mat, "dark") for x in (16.0, w - 16.0) for y in (18.0, d - 18.0)]
    return parts


def piano(mat):
    """The six keys, by name: each a chrome lever, falling away to its nose, its middle at its origin."""
    k, out = R["keys"], {}
    (y0, y1), (z0, z1), nose = k["y"], k["z"], k["nose"]
    for name, (x0, x1) in zip(k["names"], k["at"]):
        side = [(y0, z0), (y0, nose - 1.0), (y0 + 1.0, nose), (y1 - 5.6, z1 - 1.4), (y1 - 1.0, z1), (y1, z1 - 0.6), (y1, z0)]
        key = prism_x(name, side, x0, x1, mat)
        bevel(key, 0.4, segments=1, angle=30)
        tint(key, mat, "chromefront")
        tint(key, mat, "chrome", lambda c, n: n.z > 0.75 and c.y > y1 - 6.0)
        middle = Vector(((x0 + x1) / 2, (y0 + y1) / 2, z1))
        key.data.transform(Matrix.Translation(-middle))
        out[name] = (key, middle)
    return out


def lid(mat):
    """The cassette's lid: the plate round its window, its hinge's middle at its origin."""
    x0, x1, y0, y1 = R["lid"]
    top, t = R["size"][2] + 0.4, R["thick"]
    plate = box("lid", x0, x1, y0, y1, top - t, top, mat)
    bevel(plate, 0.4, segments=1)
    a, b, c, e = R["window"]
    boolean(plate, box("window", a, b, c, e, top - t - 2.0, top + 2.0, mat))
    tint(plate, mat, "gap")
    from_above(plate, mat, lambda c_, n: n.z > 0.9)
    rails = [box("rail", x - 1.0, x + 1.0, y0 + 4.0, y1 - 6.0, top - t - 11.0, top - t + 0.4, mat) for x in (x0 + 1.4, x1 - 1.4)]
    hinge = Vector(((x0 + x1) / 2, y1, top - t))
    for part in [plate] + rails:
        part.data.transform(Matrix.Translation(-hinge))
    return [plate] + [tint(rail, mat, "dark") for rail in rails], hinge


def cassette(mat):
    """The cassette, lying flat, its middle at its origin: its label up, and on its underside too, which shows as it slides in."""
    w, d, t = L.CASSETTE["size"]
    part = box("cassette", -w / 2, w / 2, -d / 2, d / 2, -t / 2, t / 2, mat)
    bevel(part, 1.2, segments=2)
    tint(part, mat, "cassette")
    printed(part, mat, "cassette", -w / 2, d / 2, w, d, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    return printed(part, mat, "cassette", -w / 2, d / 2, w, d, lambda co: (-co.x, co.y), lambda c, n: n.z < -0.9)


# ---- The television --------------------------------------------------------------------------------------------------

def layer(name, z0, z1, mat):
    """The case between two heights, drawn in a little towards its back."""
    half, deep = T["half"], T["depth"]
    part = solid(name, [[(x * (half - inset), y, z) for x, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))] for y, inset in ((0.0, 0.0), (deep, 12.0))], mat)
    return part


def television(mat, video):
    """The television: its parts, and its glass."""
    half, high, deep = T["half"], T["height"], T["recess"]
    body, cap = layer("tv_case", T["foot"], T["cap"], mat), layer("tv_cap", T["cap"], high, mat)
    x0, x1, z0, z1 = T["bezel"]
    a, b, c, e = T["tube"]
    s = T["swell"]
    outer = lambda y: [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, T["bezel_r"], 0.01, 4, 6)]  # noqa: E731
    tube = lambda y: [(x, y, z) for x, z in barrel((a + b) / 2, (c + e) / 2, b - a - 2 * s, e - c - 2 * s, T["corner"], s, 4, 6)]  # noqa: E731
    boolean(body, solid("opening", [outer(-5.0), outer(0.6), tube(deep), tube(deep + 14.0)], mat))
    grid(body, 60.0, "xz")
    tint(body, mat, "tvside")
    tint(cap, mat, "tvcase")
    for part in (body, cap):
        printed(part, mat, "tv", -half, high, 2 * half, high, lambda co: (co.x, co.z), lambda c_, n: n.y < -0.9 and c_.y < 0.5)
    tint(body, mat, "bezel", lambda c_, n: x0 - 0.1 < c_.x < x1 + 0.1 and z0 - 0.1 < c_.z < z1 + 0.1 and 0.05 < c_.y < 60.0 and not n.y > 0.5)
    w, low, top, end = T["tail"]
    tail = solid("tail", [[(x * (half - 20.0), T["depth"] - 1.0, z) for x, z in ((-1, 24.0), (1, 24.0), (1, high - 8.0), (-1, high - 8.0))],
                          [(x * w, end, z) for x, z in ((-1, low), (1, low), (1, top), (-1, top))]], mat)
    bevel(tail, 6.0, segments=2, angle=30)
    parts = [body, cap, tint(tail, mat, "tvside")]
    parts.append(tint(box("tv_foot", -half + 20.0, half - 20.0, 8.0, T["depth"], 0.0, T["foot"] + 2.0, mat), mat, "tvside"))
    glass = curved("glass", b - a + 5.0, e - c + 4.0, T["bulge"], lambda i, j: (i, 1 - j), video, 16, 12)
    glass.data.transform(Matrix.Translation(Vector(((a + b) / 2, deep + 3.0, (c + e) / 2))))
    return parts, glass
