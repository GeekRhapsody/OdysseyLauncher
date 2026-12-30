"""The Spectravideo card's other parts (spectravideo.py builds the card): the joystick's pad and stick, the cartridge, and the television
behind the computer (spectravideo_layout.py has their measurements). Blender's Python.

The stick is turned on a lathe: a stem, a collar and a ball whose lower half is a little smaller than its upper one, as in the photographs.
The television is a white portable with round shoulders, its tube and its dark controls sunk in one dark face; it's cut short behind, where
nothing sees it, and stands on monitor_stand.py's plain stand.
"""

import math

from mathutils import Matrix, Vector

import spectravideo_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import boolean
from monitor_stand import stand
from relief import lathe
from retro_pc_kit import barrel, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
SLOPE = math.radians(L.DECK["tilt"])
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


def from_above(obj, mat, keep):
    return printed(obj, mat, "top", -L.HALF, L.DEPTH, 2 * L.HALF, L.DEPTH, lambda co: (co.x, co.y), keep)


# ---- The joystick ----------------------------------------------------------------------------------------------------

def on_deck(obj, h=0.0):
    """obj, turned about its own z, standing on the deck where the joystick is."""
    x, b = L.STICK["at"]
    obj.data.transform(Matrix.Translation(L.place(x, b, h)) @ Matrix.Rotation(SLOPE, 4, "X"))
    return obj


def pad(mat):
    """The round pad in its dish, its arrows printed."""
    r, high = L.STICK["pad"], L.STICK["high"]
    disc = on_deck(lathe("pad", [(r, -1.4), (r, high - 1.0), (r - 0.4, high - 0.3), (r - 1.2, high), (0.0, high)], mat, 40))
    tint(disc, mat, "padside")
    return smoothed(from_above(disc, mat, lambda c, n: n.z > 0.8), 30.0)


def stick(mat):
    """The red stick, its pivot at its origin on the pad: built upright, so that the clip leans it."""
    r, up = L.STICK["ball"], L.STICK["middle"] - L.STICK["high"]
    profile = [(4.3, -1.0), (4.3, 13.0), (5.5, 14.2), (5.8, 16.6), (7.2, up - 9.0)]
    profile += [(11.5 * math.cos(math.radians(a)), up - 1.0 + 11.5 * math.sin(math.radians(a))) for a in (-36, -20, -8)]
    profile += [(r * math.cos(math.radians(a)), up + r * math.sin(math.radians(a))) for a in (-7, 8, 24, 40, 56, 72)] + [(0.0, up + r)]
    part = lathe("stick", profile, mat, 26)
    tint(part, mat, "ball")
    part.data.transform(Matrix.Rotation(SLOPE, 4, "X"))
    x, b = L.STICK["at"]
    return smoothed(part, 24.0), Vector(L.place(x, b, L.STICK["high"]))


# ---- The cartridge ---------------------------------------------------------------------------------------------------

def cartridge(mat):
    """The cartridge upright, its label to the front, the middle of its foot at its origin."""
    w, thick, high = L.CART["size"]

    def ring(y, inset):
        return [(x, y, max(0.0, z)) for x, z in rounded(0.0, high / 2 - 4.0, w - 2 * inset, high + 8.0 - 2 * inset, L.CART["r"], 3)]
    t = thick / 2
    part = tint(solid("cart", [ring(-t, 1.6), ring(-t + 0.5, 0.5), ring(-t + 1.5, 0.0), ring(t - 1.5, 0.0), ring(t, 1.4)], mat), mat, "cart")
    printed(part, mat, "cart", -w / 2, high, w, high, lambda co: (co.x, co.z), lambda c, n: n.y < -0.8)
    printed(part, mat, "carttop", -w / 2, t, w, thick, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    return smoothed(part, 35.0)


# ---- The television --------------------------------------------------------------------------------------------------

def shell(x0, x1, z0, z1, top, foot, y):
    """A rounded rectangle at y back, its two upper corners rounder than its two lower ones."""
    out = []
    for qx, qz, a0, r in ((1, 1, 0, top), (-1, 1, 90, top), (-1, -1, 180, foot), (1, -1, 270, foot)):
        ox, oz = (x1 if qx > 0 else x0) - qx * r, (z1 if qz > 0 else z0) - qz * r
        out += [(ox + r * math.cos(math.radians(a0 + 90 * k / 5)), y, oz + r * math.sin(math.radians(a0 + 90 * k / 5))) for k in range(6)]
    return out


def tube(y, grow=0.0):
    """The tube's outline, its sides a little bowed, at y back."""
    x0, x1, z0, z1 = T["glass"]
    return [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * grow, z1 - z0 + 2 * grow, T["corner"], T["swell"])]


def television(mat, video):
    """The set on its stand: their parts, and its glass."""
    half, high, (top, foot), body = T["half"], T["high"], T["r"], T["body"]
    ring = lambda inset, y: shell(-half + inset, half - inset, inset, high - inset, top - inset, foot - inset, y)  # noqa: E731
    cabinet = solid("cabinet", [ring(4.0, 0.0), ring(1.2, 1.2), ring(0.0, 4.0), ring(0.0, body), ring(4.0, body + 5.0)], mat)
    x0, x1, z0, z1 = T["face"]
    boolean(cabinet, solid("face", [shell(x0, x1, z0, z1, 12.0, 8.0, y) for y in (-4.0, 4.0)], mat))
    gx0, gx1, gz0, gz1 = T["glass"]
    recess = T["recess"]
    boolean(cabinet, solid("funnel", [tube(2.0, 10.0), tube(4.2, 10.0), tube(recess), tube(recess + 3.0)], mat))
    grid(cabinet, 60.0, "xz")
    tint(cabinet, mat, "tvside")
    tint(cabinet, mat, "tv", lambda c, n: n.y < -0.95 and c.y < 5.0)
    printed(cabinet, mat, "tv", x0, z1, x1 - x0, z1 - z0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and 3.5 < c.y < 4.5)
    tint(cabinet, mat, "surround", lambda c, n: x0 - 0.1 < c.x < x1 + 0.1 and z0 - 0.1 < c.z < z1 + 0.1 and 0.05 < c.y < recess + 3.5
         and not (n.y < -0.9 and c.y < 4.5))
    a, b, low, up = T["tail"]
    tail = tint(solid("tail", [[(x, y, z) for x, z in rounded(0.0, (low + up) / 2, 2 * w, up - low + 2 * g, 20.0, 2)]
                               for y, w, g in ((body + 2.0, a, 12.0), (L.TV_DEEP, b, 0.0))], mat), mat, "back")
    glass = curved("glass", gx1 - gx0 + 14.0, gz1 - gz0 + 14.0, T["bulge"], lambda u, v: (u, 1 - v), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector(((gx0 + gx1) / 2, recess, (gz0 + gz1) / 2))))
    parts = [smoothed(cabinet, 35.0), smoothed(tail, 40.0)]
    for obj in parts + [glass]:
        obj.data.transform(Matrix.Translation((*L.TV_AT, L.STAND_HIGH)))
    shelf = stand(2 * half, L.TV_DEEP, L.STAND_HIGH, L.TV_AT, mat)
    return parts + [smoothed(tint(shelf, mat, "shelf"), 35.0)], glass
