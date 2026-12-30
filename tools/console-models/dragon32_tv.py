"""The portable television behind the console theme's Dragon 32 and Tano Dragon (dragon32.py): the shape of the one in Dragon Data's
photograph on the Dragon 32's box and in Tano's on its leaflet, without its name (dragon32_layout.py's TV has its measurements).
Blender's Python.

A white case with rounded corners, a black bezel sunk into its face that slopes in to the tube, a dark strip along its top for
its handle and its controls, and the loudspeaker's slots under the screen (printed, as the strip is). It is cut short behind: from
in front that's hardly seen, and the card's fit takes its depth. The tube's curved glass wears the card's `video` material.
"""

from mathutils import Matrix, Vector

import dragon32_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured
from mega_drive_cartridge import bevel, boolean, box
from monitor_stand import stand
from retro_pc_kit import barrel, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
T = L.TV


def tint(obj, mat, name, keep):
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def ring(half, z0, z1, r, y):
    """A ring round the set at y back, its corners rounded."""
    return [(x, y, z) for x, z in rounded(0.0, (z0 + z1) / 2, 2 * half, z1 - z0, r, 4)]


def tube(y, grow=0.0):
    """The tube's outline, its sides a little bowed, at y back."""
    x0, x1, z0, z1 = T["glass"]
    return [(x, y, z) for x, z in barrel(0.0, (z0 + z1) / 2, x1 - x0 + 2 * grow, z1 - z0 + 2 * grow, T["corner"], T["swell"])]


def cabinet(mat):
    """The case, the bezel and the tube's opening cut into its face, printed."""
    half, low, high, r = T["width"] / 2, T["foot"], T["height"], T["r"]
    body = solid("cabinet", [ring(half - 5.0, low + 5.0, high - 5.0, r - 4.0, 0.0),
                             ring(half - 1.4, low + 1.4, high - 1.4, r - 1.0, 2.0),
                             ring(half, low, high, r, 6.0), ring(half, low, high, r, T["cabinet"])], mat)
    x0, x1, z0, z1 = T["bezel"]
    sunk, deep = T["sunk"], T["recess"]
    boolean(body, solid("bezel", [[(x, y, z) for x, z in rounded(0.0, (z0 + z1) / 2, x1 - x0, z1 - z0, 6.0, 3)]
                                  for y in (-5.0, sunk)], mat))
    boolean(body, solid("opening", [tube(-5.0, 12.0), tube(sunk, 12.0), tube(deep), tube(deep + 3.0)], mat))
    grid(body, 46.0, "xz")
    coloured(body, mat, ATLAS, "set")
    front, over = ATLAS.uv("tv", T["width"], T["height"]), ATLAS.uv("tvtop", T["width"], T["width"] * 110 / 628)
    paint(body, mat, lambda co: front(co.x + half, T["height"] - co.z), lambda c, n, kind: n.y < -0.5 and c.y < sunk + 0.1)
    paint(body, mat, lambda co: over(co.x + half, min(66.0, max(0.5, T["width"] * 110 / 628 - co.y))),
          lambda c, n, kind: n.z > 0.9 and c.z > high - 1.0 and 6.0 < c.y)
    inside = lambda c: x0 - 0.5 < c.x < x1 + 0.5 and z0 - 0.5 < c.z < z1 + 0.5 and 0.05 < c.y < deep + 3.5  # noqa: E731
    return tint(body, mat, "bezel", lambda c, n: inside(c))


def television(mat, video):
    """The set at TV_SCALE, its front's middle at TV_AT, on its stand: their parts, and its glass."""
    half, z0, z1, end = T["tail"]
    tail = coloured(solid("tail", [ring(T["width"] / 2 - 4.0, T["foot"] + 4.0, T["height"] - 4.0, 13.0, T["cabinet"] - 1.0),
                                   ring(half, z0, z1, 16.0, end)], mat), mat, ATLAS, "set")
    bevel(tail, 4.0, segments=2, angle=50)
    parts = [cabinet(mat), tail]
    for side in (-1, 1):
        foot = box("tv_foot", side * 130.0 - 18.0, side * 130.0 + 18.0, 14.0, 50.0, 0.0, T["foot"] + 3.0, mat)
        parts.append(coloured(foot, mat, ATLAS, "set"))
    x0, x1, z0, z1 = T["glass"]
    glass = curved("glass", x1 - x0 + 14.0, z1 - z0 + 14.0, T["bulge"], lambda a, b: (a, 1 - b), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector((0.0, T["recess"], (z0 + z1) / 2))))
    place = Matrix.Translation((*L.TV_AT, L.STAND_HIGH)) @ Matrix.Scale(L.TV_SCALE, 4)
    for obj in parts + [glass]:
        obj.data.transform(place)
    shelf = stand(T["width"] * L.TV_SCALE, end * L.TV_SCALE, L.STAND_HIGH, L.TV_AT, mat)
    return parts + [coloured(shelf, mat, ATLAS, "shelf")], glass
