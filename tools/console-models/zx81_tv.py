"""The portable television behind the console theme's ZX81 (zx81.py): the shape of a Ferguson portable, without its name
(zx81_layout.py's TV has its measurements and where they come from). Blender's Python.

A cream case with rounded corners, the panel round the tube sunk into its face, the black surround bowed as the tube is, the
volume knob and the tuner standing out at the right over the printed loudspeaker's ribs. The tube's curved glass wears the
card's `video` material.
"""

from mathutils import Matrix, Vector

import zx81_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured
from mega_drive_cartridge import bevel, boolean
from monitor_stand import stand
from retro_pc_kit import barrel, cylinder, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
T = L.TV


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def ring(half, z0, z1, r, y):
    """A ring round the set at y back, its corners rounded."""
    return [(x, y, z) for x, z in rounded(0.0, (z0 + z1) / 2, 2 * half, z1 - z0, r, 4)]


def bowed(spec, y, grow=0.0, corner=T["corner"]):
    """The tube's outline, (x0, x1, z0, z1), its sides bowed, at y back."""
    x0, x1, z0, z1 = spec
    return [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * grow, z1 - z0 + 2 * grow, corner, T["swell"])]


def cabinet(mat):
    """The case, the panel and the tube's opening cut into its face."""
    half, h, r = T["width"] / 2, T["height"], T["r"]
    body = solid("cabinet", [ring(half - 4.0, 4.0, h - 4.0, r - 3.0, 0.0), ring(half - 1.0, 1.0, h - 1.0, r - 0.8, 1.6),
                             ring(half, 0.0, h, r, 5.0), ring(half, 0.0, h, r, T["cabinet"])], mat)
    x0, x1, z0, z1 = T["panel"]
    sunk = T["sunk"]
    boolean(body, solid("panel", [[(x, y, z) for x, z in rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 7.0, 3)]
                                  for y in (-5.0, sunk)], mat))
    deep = T["recess"]
    boolean(body, solid("opening", [bowed(T["mask"], -5.0), bowed(T["mask"], sunk + 1.2),
                                    bowed(T["glass"], sunk + 1.3, 3.0), bowed(T["glass"], deep),
                                    bowed(T["glass"], deep + 3.0)], mat))
    grid(body, 45.0, "xz")
    tint(body, mat, "side")
    front = ATLAS.uv("tv", T["width"], h)
    paint(body, mat, lambda co: front(co.x + half, h - co.z), lambda c, n, kind: n.y < -0.3 and c.y < sunk + 0.5)
    m0, m1, n0, n1 = T["mask"]
    tint(body, mat, "mask", lambda c, n: c.y > sunk + 0.05 and c.y < deep + 3.5 and m0 - 8 < c.x < m1 + 8 and n0 - 8 < c.z < n1 + 8)
    return body


def controls(mat):
    """The volume knob, and the tuner in its ring."""
    x, z, r, out = T["volume"]
    parts = [tint(cylinder("volume", x, z, r * 0.8, -out, 1.0, mat, 18, tip=r * 0.7), mat, "chrome")]
    tint(parts[0], mat, "knob", lambda c, n: n.y < -0.9)
    x, z, r, out = T["dial"]
    parts.append(tint(cylinder("dial", x, z, r, -out, 1.0, mat, 24, tip=r - 1.0), mat, "metal"))
    r, out = T["tuner"]
    parts.append(tint(cylinder("tuner", x, z, r, -out, 0.0, mat, 24, tip=r * 0.85), mat, "chrome"))
    tint(parts[-1], mat, "knob", lambda c, n: n.y < -0.9)
    return parts


def television(mat, video):
    """The set at its place in the card, on its stand: its parts with the stand, and its glass."""
    half, z0, z1, end = T["tail"]
    tail = tint(solid("tail", [ring(T["width"] / 2 - 4.0, 4.0, T["height"] - 4.0, 9.0, T["cabinet"] - 1.0),
                               ring(half, z0, z1, 16.0, end)], mat), mat, "tail")
    bevel(tail, 4.0, segments=2, angle=50)
    parts = [cabinet(mat), tail] + controls(mat)
    x0, x1, z0, z1 = T["glass"]
    glass = curved("glass", x1 - x0 + 14.0, z1 - z0 + 14.0, T["bulge"], lambda a, b: (a, 1 - b), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector(((x0 + x1) / 2, T["recess"], (z0 + z1) / 2))))
    for obj in parts + [glass]:
        obj.data.transform(Matrix.Translation(L.TV_AT))
    shelf = stand(T["width"], end, L.STAND_HIGH, L.TV_AT[:2], mat)
    return parts + [tint(shelf, mat, "shelf")], glass
