"""The portable television behind the console theme's ZX Spectrum (zx_spectrum.py): a real one's shape, a Sylvania's,
without its name (zx_spectrum_layout.py's TV has its measurements and where they come from). Blender's Python.

The grey frame, leaning in from its full size to its face; the wood-grain cabinet behind it and the dark tail; the mask
sunk into the face, its opening sloping in to the tube's outline, and the tube's curved glass, which wears the card's
`video` material. The strip of controls is printed, with the volume knob and the ledge along the foot standing out of it.
"""

import math

from mathutils import Matrix, Vector

import zx_spectrum_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas
from mega_drive_cartridge import bevel, boolean, box
from retro_pc_kit import grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
T = L.TV


def tint(obj, mat, name, keep=lambda c, n, kind: True):
    paint(obj, mat, ATLAS.swatch(name), keep)
    return obj


def frame(half, z0, z1, r, y):
    """A ring round the set at y back, its corners rounded."""
    return [(x, y, z) for x, z in rounded(0.0, (z0 + z1) / 2, 2 * half, z1 - z0, r, 3)]


def tube(half_w, half_h, z, y, power):
    """A ring in the shape of a tube's face, its sides bowed and its corners round, or near a rectangle's (a high
    power): the same number of points either way, corner to corner."""
    out = []
    for k in range(48):
        a = 2 * math.pi * (k + 0.5) / 48
        c, s = math.cos(a), math.sin(a)
        out.append((half_w * math.copysign(abs(c) ** (2 / power), c), y, z + half_h * math.copysign(abs(s) ** (2 / power), s)))
    return out


def cabinet(mat):
    """The frame and the cabinet as one, the mask and the opening cut into its face."""
    w, h = T["width"] / 2, T["height"]
    body = solid("cabinet", [frame(T["face"], 5.0, T["top"], 9.0, 0.0), frame(w, 5.0, h, 14.0, T["chamfer"]),
                             frame(w, 5.0, h, 14.0, T["cabinet"])], mat)
    half, z0, z1 = T["mask"]
    boolean(body, box("mask", -half, half, -5.0, T["sunk"], z0, z1, mat))
    across, o0, o1 = T["opening"]
    middle, high = (o0 + o1) / 2, (o1 - o0) / 2
    gw, gh = T["glass"]
    boolean(body, solid("opening", [tube(across, high, middle, -8.0, 40), tube(across, high, middle, T["sunk"], 40),
                                    tube(gw / 2 - 1.5, gh / 2 - 1.5, middle, T["recess"], 9),
                                    tube(gw / 2 - 1.5, gh / 2 - 1.5, middle, T["recess"] + 3.0, 9)], mat))
    grid(body, 48.0)
    front = ATLAS.uv("tv", T["width"], h)
    wood = ATLAS.uv("wood", T["cabinet"] - T["chamfer"], T["width"])

    def veneer(co):
        """The wood wraps round the cabinet: up its sides and across its top."""
        return wood(co.y - T["chamfer"], co.z + 20.0 if abs(co.x) > w - 5.0 else co.x + w)
    tint(body, mat, "frame")
    paint(body, mat, veneer, lambda c, n, kind: c.y > T["chamfer"] and abs(n.y) < 0.5)
    tint(body, mat, "tail", lambda c, n, kind: c.y > T["cabinet"] - 0.5 or (c.y > T["chamfer"] and n.z < -0.5))
    inside = lambda c: abs(c.x) < half + 0.5 and z0 - 0.5 < c.z < z1 + 0.5  # noqa: E731
    tint(body, mat, "mask", lambda c, n, kind: inside(c) and 0.01 < c.y < T["recess"] + 4.0)
    paint(body, mat, lambda co: front(co.x + w, h - co.z), lambda c, n, kind: n.y < -0.98 and c.y < T["sunk"] + 0.1)
    return body


def television(mat, video):
    """The set, its front's middle at TV["at"] on the table, at TV["scale"] of its size: its parts, and its glass."""
    half, out, high = T["lip"]
    ledge = tint(box("ledge", -half, half, -out, 6.0, 0.0, high, mat), mat, "frame")
    bevel(ledge, 3.0, segments=2)
    grid(ledge, 48.0, "x")
    tail = tint(solid("tail", [frame(T["width"] / 2 - 5.0, 12.0, T["height"] - 8.0, 14.0, T["cabinet"] - 1.0),
                               frame(168.0, 22.0, 226.0, 16.0, T["tail"])], mat), mat, "tail")
    bevel(tail, 5.0, segments=2, angle=50)
    x, z, r, stands = T["knob"]
    ring = [(x + r * math.cos(2 * math.pi * k / 20), z + r * math.sin(2 * math.pi * k / 20)) for k in range(20)]
    knob = tint(solid("knob", [[(a, y, b) for a, b in ring] for y in (1.0, -stands)], mat), mat, "knob")
    bevel(knob, 1.2, segments=2)

    gw, gh = T["glass"]
    glass = curved("glass", gw, gh, T["bulge"], lambda a, b: (a, 1 - b), video, 16, 12)
    glass.data.transform(Matrix.Translation(Vector((0.0, T["recess"], (T["opening"][1] + T["opening"][2]) / 2))))
    place = Matrix.Translation(Vector((*T["at"], 0.0))) @ Matrix.Scale(T["scale"], 4)
    parts = [cabinet(mat), ledge, tail, knob]
    for obj in parts + [glass]:
        obj.data.transform(place)
    return parts, glass
