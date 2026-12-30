"""The portable television behind the console theme's VIC-20 (vic20.py): the shape of the one behind a VIC-20 in a photograph
of the mid-1980s, without its name (vic20_layout.py's TV has its measurements and where they come from). Blender's Python.

A white face with rounded corners, a dark frame let into it whose grey walls slope in to the tube, the two channel dials on
their black plates, the volume knob and the speaker's slots down its right, and a dark case behind, shortened. The tube's
curved glass wears the card's `video` material. The plates and the slots are printed; the dials and the knob stand out.
"""

from mathutils import Matrix, Vector

import vic20_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured
from mega_drive_cartridge import bevel, boolean, box
from monitor_stand import stand
from retro_pc_kit import cylinder, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
T = L.TV


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def ring(half, z0, z1, r, y, x=0.0):
    """A ring round the set at y back, its corners rounded."""
    return [(a, y, b) for a, b in rounded(x, (z0 + z1) / 2, 2 * half, z1 - z0, r, 3)]


def opening(spec, r, y, grow=0.0):
    """A rounded rectangle, (x0, x1, z0, z1), at y back."""
    x0, x1, z0, z1 = spec
    return ring((x1 - x0) / 2 + grow, z0 - grow, z1 + grow, r, y, (x0 + x1) / 2)


def face(mat):
    """The white front with the tube's frame cut into it."""
    half, (z0, z1), r = T["width"] / 2, T["z"], T["r"]
    body = solid("tv_face", [ring(half - 5.0, z0 + 5.0, z1 - 5.0, r - 4.0, 0.0),
                             ring(half - 1.2, z0 + 1.2, z1 - 1.2, r - 1.0, 2.0), ring(half, z0, z1, r, 6.0),
                             ring(half, z0, z1, r, T["face"])], mat)
    glass, deep, band = T["glass"], T["recess"], T["band"]
    boolean(body, solid("opening", [opening(T["bezel"], 3.0, -8.0), opening(T["bezel"], 3.0, 2.5),
                                    opening(T["bezel"], 3.0, 2.6, -band), opening(glass, T["corner"], deep, 1.0),
                                    opening(glass, T["corner"], deep + 3.0, 1.0)], mat))
    grid(body, 26.0, "xz")
    tint(body, mat, "face")
    front = ATLAS.uv("tv", T["width"], z1 - z0)
    paint(body, mat, lambda co: front(co.x + half, z1 - co.z), lambda c, n, kind: n.y < -0.98 and c.y < 0.1)
    x0, x1, low, high = T["bezel"]
    inside = lambda c: x0 - 0.5 < c.x < x1 + 0.5 and low - 0.5 < c.z < high + 0.5 and 0.01 < c.y < deep + 3.5  # noqa: E731
    tint(body, mat, "bezel", lambda c, n: inside(c))
    tint(body, mat, "wall", lambda c, n: inside(c) and c.y > 2.7)
    return body


def dial(mat, at):
    """A channel dial: its chrome ring and the black grip across its middle."""
    (x, z), (r, out), (grip, stands) = at, T["dial"], T["knob"]
    rim = tint(cylinder("dial", x, z, r, -out, 1.0, mat, 24, tip=r * 0.8), mat, "chrome")
    knob = tint(cylinder("grip", x, z, grip, -out - 1.5, 1.0, mat, 20), mat, "knob")
    bar = tint(box("bar", x - 3.6, x + 3.6, -stands, 0.0, z - grip * 0.96, z + grip * 0.96, mat), mat, "knob")
    bevel(bar, 1.2, segments=1)
    return [rim, knob, bar]


def television(mat, video):
    """The set at its place and its size in the card, on its stand: its parts with the stand, and its glass."""
    parts = [face(mat)]
    for at in T["dials"]:
        parts += dial(mat, at)
    x, z, r, out = T["volume"]
    parts.append(tint(cylinder("volume", x, z, r, -out, 1.0, mat, 16, tip=r * 0.8), mat, "chrome"))
    (half, z0, z1, deep), (small, low, high, end) = T["case"], T["tail"]
    case = solid("tv_case", [ring(half, z0, z1, 12.0, T["face"] - 1.0), ring(half, z0, z1, 12.0, deep),
                             ring(small, low, high, 16.0, end)], mat)
    bevel(case, 3.0, segments=2, angle=30)
    parts.append(tint(case, mat, "tv_case"))
    for x in (-150.0, 150.0):
        foot = box("tv_foot", x - 16.0, x + 16.0, 34.0, 60.0, 0.0, z0 + 4.0, mat)
        parts.append(tint(foot, mat, "tv_case"))

    x0, x1, z0, z1 = T["glass"]
    glass = curved("glass", x1 - x0 + 4.0, z1 - z0 + 4.0, T["bulge"], lambda a, b: (a, 1 - b), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector(((x0 + x1) / 2, T["recess"], (z0 + z1) / 2))))
    place = Matrix.Translation(L.TV_AT) @ Matrix.Scale(T["scale"], 4)
    for obj in parts + [glass]:
        obj.data.transform(place)
    shelf = stand(T["width"] * T["scale"], end * T["scale"], L.STAND_HIGH, L.TV_AT[:2], mat)
    return parts + [tint(shelf, mat, "shelf")], glass
