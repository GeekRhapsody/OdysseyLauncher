"""The SAM Coupé card's other parts (samcoupe.py builds the card): the monitor and the disk, each in its own frame (samcoupe_layout.py's TV
and DISK have their measurements). Blender's Python.

The monitor is a cream box on a narrower foot: a deep frame round the screen, whose surround slopes in to the tube, and a housing that
narrows behind it. It is cut short behind: from in front that's hardly seen. It stands on monitor_stand.py's plain stand.
"""

from mathutils import Matrix, Vector

import samcoupe_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured
from mega_drive_cartridge import bevel, boolean, box
from monitor_stand import stand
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


def ring(x0, x1, z0, z1, r, y):
    """A ring round the monitor at y back, its corners rounded."""
    return [(x, y, z) for x, z in rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, r, 4)]


def tube(y):
    """The tube's outline, its sides a little bowed, at y back."""
    x0, x1, z0, z1 = T["glass"]
    return [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, T["corner"], T["swell"])]


def frame(mat):
    """The deep frame round the screen: its printed front, and the surround cut into it, sloping in to the tube."""
    half, low, high, r = T["half"], T["foot"], T["high"], T["r"]
    body = solid("frame", [ring(-half + 2.0, half - 2.0, low + 2.0, high - 2.0, r - 2.0, 0.0),
                           ring(-half + 0.6, half - 0.6, low + 0.6, high - 0.6, r, 0.8), ring(-half, half, low, high, r, 2.6),
                           ring(-half, half, low, high, r, T["frame"])], mat)
    x0, x1, z0, z1 = T["surround"]
    # The surround's outline has the tube's points, so that the two make one sloping wall.
    outer = [(x, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 6.0, 0.0)]
    deep = T["recess"]
    boolean(body, solid("surround", [[(x, -4.0, z) for x, z in outer], [(x, 0.8, z) for x, z in outer], tube(deep), tube(deep + 3.0)], mat))
    grid(body, 50.0, "xz")
    tint(body, mat, "tvside")
    printed(body, mat, "tv", -half, high, 2 * half, high, lambda co: (co.x, co.z), lambda c, n: n.y < -0.4 and c.y < 2.7)
    inside = lambda c: x0 - 0.5 < c.x < x1 + 0.5 and z0 - 0.5 < c.z < z1 + 0.5 and 0.05 < c.y < deep + 3.5  # noqa: E731
    tint(body, mat, "slope", lambda c, n: inside(c))
    return tint(body, mat, "black", lambda c, n: inside(c) and c.y > deep + 0.1)


def monitor(mat, video):
    """The monitor on its stand: their parts, and its glass."""
    half, high, low, deep = T["half"], T["high"], T["foot"], T["frame"]
    a, z0, z1, end = T["tail"]
    tail = solid("tail", [ring(-half + 5.0, half - 5.0, low + 5.0, high - 5.0, 10.0, deep - 1.0),
                          ring(-half + 9.0, half - 9.0, low + 7.0, high - 9.0, 12.0, deep + 60.0), ring(-a, a, z0, z1, 14.0, end)], mat)
    bevel(tail, 3.0, segments=2, angle=50)
    x, y0, y1 = T["stand"]
    foot = solid("stand", [[(-x, y0, 0.0), (x, y0, 0.0), (x, y1, 0.0), (-x, y1, 0.0)],
                           [(-x + 8.0, y0 + 8.0, low + 1.0), (x - 8.0, y0 + 8.0, low + 1.0), (x - 8.0, y1, low + 1.0),
                            (-x + 8.0, y1, low + 1.0)]], mat)
    parts = [frame(mat), tint(grid(tail, 60.0, "xz"), mat, "tvside"), tint(foot, mat, "stand")]
    x0, x1, z0, z1 = T["glass"]
    glass = curved("glass", x1 - x0 + 12.0, z1 - z0 + 12.0, T["bulge"], lambda u, v: (u, 1 - v), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector(((x0 + x1) / 2, T["recess"] + 1.0, (z0 + z1) / 2))))
    for obj in parts + [glass]:
        obj.data.transform(Matrix.Translation((*L.TV_AT, L.STAND_HIGH)))
    shelf = stand(2 * half, end, L.STAND_HIGH, L.TV_AT, mat)
    return parts + [tint(shelf, mat, "shelf")], glass


def disk(mat):
    """The disk, label up, the middle of its near edge at its origin: the shutter goes in first."""
    w, long, thick = L.DISK["size"]
    part = box("disk", -w / 2, w / 2, 0.0, long, -thick / 2, thick / 2, mat)
    bevel(part, 0.8, segments=1)
    tint(part, mat, "disk")
    tint(part, mat, "shutter", lambda c, n: n.y > 0.7)
    return printed(part, mat, "disk", -w / 2, long, w, long, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
