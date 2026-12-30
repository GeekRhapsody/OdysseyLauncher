"""The TRS-80 Color Computer card's other parts (coco.py builds the card): the TRS-80 Color Video receiver, the joystick and the Program
Pak, each in its own frame (coco_layout.py's TV, JOY and PAK have their measurements). Blender's Python.

The television's front is silver in a black line, its screen in a surround that slopes in to the tube; a black cap runs along its top
edge and it stands on a black foot. Its control panel, badge, keypad and loudspeaker's slots are printed. It is cut short behind: from
in front that's hardly seen, and the card's fit takes its depth. The joystick is a black box in two halves, a metal stick in a dish of
rings on it, a red button in its front.
"""

import math

from mathutils import Matrix, Vector

import coco_layout as L
from amiga import curved, paint, rounded, solid
from amstrad_cpc_computer import split
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import bevel, boolean, box, prism_x
from monitor_stand import stand
from relief import lathe
from retro_pc_kit import barrel, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
T, J, P = L.TV, L.JOY, L.PAK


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


# ---- The television --------------------------------------------------------------------------------------------------

def ring(x0, x1, z0, z1, r, y):
    """A ring round the set at y back, its corners rounded."""
    return [(x, y, z) for x, z in rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, r, 3)]


def tube(y, grow=0.0):
    """The tube's outline, its sides a little bowed, at y back."""
    x0, x1, z0, z1 = T["glass"]
    return [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * grow, z1 - z0 + 2 * grow, T["corner"], T["swell"])]


def cabinet(mat):
    """The set's box: its printed front, the surround cut into it, sloping in to the tube."""
    half, foot, face = T["half"], T["foot"], T["face"]
    body = solid("cabinet", [ring(-half + 1.5, half - 1.5, foot + 1.5, face, 4.0, 0.0), ring(-half, half, foot, face, 5.0, 2.5),
                             ring(-half, half, foot, face, 5.0, T["cabinet"])], mat)
    x0, x1, z0, z1 = T["surround"]
    # The surround's outline has the tube's points, so that the two make one sloping wall.
    outer = [(x, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, T["surround_r"], 0.0)]
    deep = T["recess"]
    boolean(body, solid("surround", [[(x, -4.0, z) for x, z in outer], [(x, 0.8, z) for x, z in outer], tube(deep), tube(deep + 3.0)], mat))
    grid(body, 46.0, "xz")
    tint(body, mat, "tvside")
    printed(body, mat, "tv", -half, T["high"], 2 * half, T["high"], lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and c.y < 2.0)
    a, b, low, high = L.TV_PANEL
    for at, axis in ((a, 0), (b, 0), (low, 2), (high, 2)):
        split(body, at, axis)
    printed(body, mat, "tvpanel", a, high, b - a, high - low, lambda co: (co.x, co.z),
            lambda c, n: n.y < -0.9 and c.y < 2.0 and a < c.x < b and low < c.z < high)
    inside = lambda c: x0 - 0.5 < c.x < x1 + 0.5 and z0 - 0.5 < c.z < z1 + 0.5 and 0.05 < c.y < deep + 3.5  # noqa: E731
    tint(body, mat, "slope", lambda c, n: inside(c))
    return tint(body, mat, "black", lambda c, n: inside(c) and c.y > deep + 0.1)


def television(mat, video):
    """The set, its front's middle at TV_AT, on its stand: their parts, and its glass."""
    half, high, face = T["half"], T["high"], T["face"]
    a, z0, z1, end = T["tail"]
    tail = tint(solid("tail", [ring(-half + 4.0, half - 4.0, T["foot"] + 4.0, face, 8.0, T["cabinet"] - 1.0), ring(-a, a, z0, z1, 14.0, end)],
                      mat), mat, "tvside")
    bevel(tail, 4.0, segments=2, angle=50)
    cap = prism_x("cap", [(1.5, face - 0.5), (3.0, high - 7.0), (8.0, high - 1.5), (14.0, high), (40.0, high), (40.0, face - 0.5)], -half, half, mat)
    lid = prism_x("lid", [(40.1, face - 0.5), (40.1, high), (T["cabinet"], high), (T["cabinet"], face - 0.5)], -half, half, mat)
    grid(lid, 60.0, "xy")
    x, y0, y1 = T["stand"]
    foot = solid("foot", [[(-x + 12.0, y0 + 8.0, 0.0), (x - 12.0, y0 + 8.0, 0.0), (x - 12.0, y1, 0.0), (-x + 12.0, y1, 0.0)],
                          [(-x, y0, T["foot"] + 0.5), (x, y0, T["foot"] + 0.5), (x, y1, T["foot"] + 0.5), (-x, y1, T["foot"] + 0.5)]], mat)
    parts = [cabinet(mat), tail, tint(cap, mat, "tvcap"), tint(lid, mat, "tvside"),
             tint(foot, mat, "tvstand")]
    x0, x1, z0, z1 = T["glass"]
    glass = curved("glass", x1 - x0 + 14.0, z1 - z0 + 14.0, T["bulge"], lambda u, v: (u, 1 - v), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector(((x0 + x1) / 2, T["recess"], (z0 + z1) / 2))))
    for obj in parts + [glass]:
        obj.data.transform(Matrix.Translation((*L.TV_AT, L.STAND_HIGH)))
    shelf = stand(2 * half, end, L.STAND_HIGH, L.TV_AT, mat)
    return parts + [tint(shelf, mat, "shelf")], glass


# ---- The joystick ----------------------------------------------------------------------------------------------------

def joystick(mat):
    """The joystick about its middle, on the table: its box, its stick apart, about its pivot, and its button apart."""
    half, deep, high, seam = J["half"], J["deep"], J["high"], J["seam"]

    def level(z, inset, r=3.0):
        return [(x, y, z) for x, y in rounded(0.0, 0.0, 2 * (half - inset), 2 * (deep - inset), r, 2)]
    body = solid("joystick", [level(0.0, 2.2), level(seam, 0.0), level(high - 2.0, 1.4), level(high, 3.2)], mat)
    boolean(body, lathe("dish", [(9.5, high - 7.0), (9.5, high - 2.0), (12.0, high + 1.0), (0.0, high + 1.0)], mat, 20))
    grid(body, 18.0, "xy")
    tint(body, mat, "joyside")
    printed(body, mat, "joy", -half, deep, 2 * half, 2 * deep, lambda co: (co.x, co.y), lambda c, n: n.z > 0.5 and c.z > high - 3.0)
    tint(body, mat, "joyline", lambda c, n: math.hypot(c.x, c.y) < 12.0 and seam < c.z < high - 0.3)
    line = tint(solid("seam", [level(seam - 0.7, -0.15), level(seam + 0.7, -0.15)], mat), mat, "joyline")
    stick = lathe("stick", [(5.6, -5.0), (6.6, 0.0), (5.4, 3.0), (3.6, 6.0), (3.4, 14.0), (4.4, 19.0), (4.4, 34.0), (3.4, 36.4), (0.0, 37.0)], mat, 14)
    tint(stick, mat, "metal")
    tint(stick, mat, "joyline", lambda c, n: c.z < 4.0)
    x, a, z = J["button"]
    knob = box("button", x - a, x + a, -deep - 2.6, -deep + 4.0, z - a, z + a, mat)
    bevel(knob, 1.0, segments=1)
    return [smoothed(body, 35.0), line], smoothed(stick, 50.0), tint(knob, mat, "button")


# ---- The Program Pak -------------------------------------------------------------------------------------------------

def program_pak(mat):
    """The Pak, its outer end's middle at its origin, its label up: narrower where it goes in, its mouth open there."""
    long, wide, thick = P["size"]
    neck, grip = P["neck"] / 2, P["grip"]
    plan = [(-long, -neck), (-grip, -neck), (-grip, -wide / 2), (0.0, -wide / 2), (0.0, wide / 2), (-grip, wide / 2), (-grip, neck), (-long, neck)]
    part = solid("pak", [[(x, y, z) for x, y in plan] for z in (-thick / 2, thick / 2)], mat)
    bevel(part, 1.4, segments=2, angle=50)
    boolean(part, box("mouth", -long - 1.0, -long + 14.0, -neck + 6.0, neck - 6.0, 3.0 - thick / 2, thick / 2 - 3.0, mat))
    tint(part, mat, "pak")
    printed(part, mat, "pak", -wide / 2, 0.0, wide, long, lambda co: (co.y, -co.x - long), lambda c, n: n.z > 0.9 and c.z > thick / 2 - 0.1)
    return printed(part, mat, "spine", -wide / 2, thick / 2, wide, thick, lambda co: (co.y, co.z), lambda c, n: n.x > 0.9 and c.x > -1.0)
