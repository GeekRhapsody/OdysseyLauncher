"""The monitor behind the console theme's TI-99/4A (ti99.py): Texas Instruments' own 10-inch colour monitor, from a photograph
(ti99_layout.py's MONITOR has its measurements and where they come from). Blender's Python.

A champagne front whose grey walls slope in to the tube, its control strip under it with the switch, the light and the
knob, and a dark brown case behind, shortened, on monitor_stand.py's plain stand. The tube's curved glass wears the
card's `video` material. The strip's lines and words are printed; the knob and the switch stand out. Its light is left
dark: none of the photographs shows it lit.
"""

from mathutils import Matrix, Vector

import ti99_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured
from mega_drive_cartridge import bevel, boolean, box
from monitor_stand import stand
from retro_pc_kit import cylinder, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
M = L.MONITOR


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def ring(half, z0, z1, r, y):
    """A ring round the set at y back, its corners rounded."""
    return [(a, y, b) for a, b in rounded(0.0, (z0 + z1) / 2, 2 * half, z1 - z0, r, 3)]


def face(mat):
    """The front with its opening's sloping walls."""
    half, high, r = M["half"], M["height"], M["r"]
    body = solid("monitor", [ring(half - 1.6, 1.6, high - 1.6, r - 1.0, 0.0), ring(half, 0.0, high, r, 1.6),
                             ring(half, 0.0, high, r, M["face"])], mat)
    (x, z0, z1), (gx, g0, g1), deep = M["opening"], M["glass"], M["recess"]
    boolean(body, solid("opening", [ring(x, z0, z1, 3.0, -4.0), ring(x, z0, z1, 3.0, 1.5), ring(gx + 2.0, g0 - 2.0, g1 + 2.0, 9.0, deep),
                                    ring(gx + 2.0, g0 - 2.0, g1 + 2.0, 9.0, deep + 4.0)], mat))
    grid(body, 28.0, "xz")
    tint(body, mat, "frame_side")
    front = ATLAS.uv("monitor", 2 * half, high)
    paint(body, mat, lambda co: front(co.x + half, high - co.z), lambda c, n, kind: n.y < -0.98 and c.y < 0.1)
    tint(body, mat, "wall", lambda c, n: abs(c.x) < x + 0.2 and z0 - 0.2 < c.z < z1 + 0.2 and 0.05 < c.y < deep + 4.5)
    return body


def beside_glass(c, n):
    """The walls' last few millimetres, which show past the glass's edge: so narrow that any darker they'd be a row of dots in the grid."""
    x, y = (c.x - M["at"][0]) / M["scale"], (c.y - M["at"][1]) / M["scale"]
    return M["recess"] - 0.5 < y < M["recess"] + 4.5 and abs(x) < M["glass"][0] + 3.0


def monitor(mat, video):
    """The set at its place in the card, on its stand: their parts, and its glass."""
    parts = [face(mat)]
    x, z, r = M["knob"]
    parts.append(tint(cylinder("knob", x, z, r, -11.0, 1.0, mat, 18, tip=r * 0.86), mat, "knob"))
    x, z = M["toggle"]
    toggle = box("toggle", x - 1.6, x + 1.6, -9.0, 1.0, z - 1.6, z + 1.6, mat)
    bevel(toggle, 0.8, segments=1)
    parts.append(tint(toggle, mat, "knob"))
    (half, z0, z1, deep), (small, low, high, end) = M["case"], M["tail"]
    case = solid("case", [ring(half, z0, z1, 5.0, M["face"] - 1.0), ring(half, z0, z1, 5.0, deep), ring(small, low, high, 10.0, end)], mat)
    parts.append(tint(case, mat, "mon_case"))
    for x in (-105.0, 105.0):
        for y in (20.0, deep - 20.0):
            parts.append(tint(box("foot", x - 9.0, x + 9.0, y - 7.0, y + 7.0, -M["foot"], z0 + 1.0, mat), mat, "dark"))

    gx, g0, g1 = M["glass"]
    glass = curved("glass", 2 * gx + 5.0, g1 - g0 + 5.0, M["bulge"], lambda a, b: (a, 1 - b), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector((0.0, M["recess"] + 2.0, (g0 + g1) / 2))))
    place = Matrix.Translation((*M["at"], L.STAND_HIGH)) @ Matrix.Scale(M["scale"], 4) @ Matrix.Translation((0.0, 0.0, M["foot"]))
    for obj in parts + [glass]:
        obj.data.transform(place)
    shelf = stand(2 * M["half"] * M["scale"], end * M["scale"], L.STAND_HIGH, M["at"], mat)
    return parts + [tint(shelf, mat, "shelf")], glass
