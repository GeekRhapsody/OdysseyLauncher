"""What goes with the computer on the X1's card (x1.py builds the card): its keyboard on its coiled cord, the display television, and a cassette
(x1_layout.py has their measurements). Blender's Python.

The display's back, behind its hood, is a plain tapering box: no photograph found shows it.
"""

import math

import bmesh
from mathutils import Matrix, Vector

import x1_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured, curve, smoothed
from commodore_64 import dished
from macintosh import coiled
from mega_drive_cartridge import bevel, boolean, box, join
from retro_pc_kit import barrel, cylinder, grid, tube

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
B, D = L.BOARD, L.DISPLAY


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


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def from_above(obj, mat, keep):
    y0, y1 = B["y"]
    return printed(obj, mat, "board", -B["half"], y1, 2 * B["half"], y1 - y0, lambda co: (co.x, co.y), keep)


def plan(inset, z):
    """The keyboard's rounded plan, inset, each point's height z(y)."""
    y0, y1 = B["y"]
    return [(x, y, z(y)) for x, y in rounded(0.0, (y0 + y1) / 2, 2 * (B["half"] - inset), y1 - y0 - 2 * inset, B["r"] - inset * 0.7, 3)]


def deepened(points, z):
    return [(x, y, z(y)) for x, y in points]


def board(mat):
    """The keyboard's case: the upper shell with its well, the groove, and the lower shell leaning in to its foot."""
    split = lambda y: L.level(B["groove"], y)  # noqa: E731
    straight = lambda y: L.level(((B["y"][0], L.PROFILE[0][1]), (B["y"][1], L.PROFILE[-1][1])), y)  # noqa: E731
    upper = solid("upper", [plan(0.3, lambda y: split(y) + 0.9), plan(0.0, lambda y: straight(y) - 2.8), plan(0.8, lambda y: straight(y) - 0.9), plan(2.4, straight)], mat)
    bm = bmesh.new()
    bm.from_mesh(upper.data)
    for y, _ in L.PROFILE[1:-1]:                                # the top's bends
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=0.01, plane_co=(0.0, y, 0.0), plane_no=(0.0, 1.0, 0.0))
    for v in bm.verts:
        if v.co.z > split(v.co.y) + 1.2:
            v.co.z += L.deck(v.co.y) - straight(v.co.y)
    bm.to_mesh(upper.data)
    bm.free()
    boolean(upper, solid("well", [deepened(L.WELL, lambda y: L.deck(y) - L.WELL_DEEP), deepened(L.WELL, lambda y: 90.0)], mat))
    grid(upper, 66.0, "x")
    tint(upper, mat, "side")
    tint(upper, mat, "case", lambda c, n: n.y < -0.2)
    from_above(upper, mat, lambda c, n: n.z > 0.6)
    tint(upper, mat, "well", lambda c, n: abs(n.z) < 0.3 and abs(c.x) < 192.6 and 44.0 < c.y < 184.0)
    filler = tint(solid("groove", [plan(1.4, lambda y: split(y) - 1.2), plan(1.4, lambda y: split(y) + 1.2)], mat), mat, "groove")
    foot = lambda y: L.level(B["foot"], y)  # noqa: E731
    lower = solid("lower", [plan(4.2, foot), plan(1.6, lambda y: foot(y) + 2.6), plan(0.4, lambda y: split(y) - 0.9)], mat)
    tint(lower, mat, "side")
    tint(lower, mat, "under", lambda c, n: n.z < -0.7)
    feet = [tint(box("foot", x - 14.0, x + 14.0, 12.0, 24.0, 0.0, 6.0, mat), mat, "foot") for x in (-165.0, 165.0)]
    return [smoothed(part, 32.0) for part in (upper, lower)] + [filler] + feet


def flat_keys(mat):
    """The thirteen flat keys behind the others, lying a little over the case."""
    out = []
    for kind, high in (("key", 1.6), ("silver", 2.4)):
        for x0, x1, y0, y1 in L.FLAT[kind]:
            foot = L.deck((y0 + y1) / 2) - 2.0
            part = solid("flat", [[(x, y, z) for x, y in ((x0 + i, y0 + i), (x1 - i, y0 + i), (x1 - i, y1 - i), (x0 + i, y1 - i))] for i, z in ((0.3, foot), (0.3, foot + high + 1.3), (1.0, foot + high + 2.0))], mat)
            tint(part, mat, "keyside" if kind == "key" else "silver")
            out.append(from_above(part, mat, lambda c, n: n.z > 0.9))
    return out


def cap(mat, foot, top, kind, dish=0.45):
    """A key from its foot's (x0, x1, b0, b1) to its top's, its corners round, in the plane of the keys' tops."""
    def ring(edges, h, inset, r):
        x0, x1, b0, b1 = edges
        return [(x, b, h) for x, b in rounded((x0 + x1) / 2, (b0 + b1) / 2, x1 - x0 - 2 * inset, b1 - b0 - 2 * inset, r, 1)]
    shoulder = [f + (t - f) * 0.9 for f, t in zip(foot, top)]
    part = solid("key", [ring(foot, L.CAP["foot"], 0.0, 0.8), ring(shoulder, -0.9, 0.0, 1.7), ring(top, 0.0, 0.7, 1.7)], mat)
    if dish:
        part = dished(part, dish)
    tint(part, mat, kind + "side")
    return tint(part, mat, kind + "front", lambda c, n: n.y < -0.5)


def edges(x0, x1, low, high):
    """A key's foot and its top, over rows low to high."""
    side, gap, half = (L.U - L.CAP["wide"]) / 2, L.CAP["gap"], L.CAP["deep"] / 2
    b0, b1 = L.ROW_B[low], L.ROW_B[high]
    return ((x0 + gap, x1 - gap, b0 - L.U / 2 + gap, b1 + L.U / 2 - gap), (x0 + side, x1 - side, b0 + L.CAP["back"] - half, b1 + L.CAP["back"] + half))


def keys(mat, pressed):
    """The keys: those that stay still, and {name: key} for those the clip presses, all where they stand on the keyboard."""
    still, moving = [], {}
    for key in L.KEYBOARD + L.PAD:
        part = cap(mat, *edges(key.x0, key.x1, key.row, key.row), key.kind, 0.2 if key.name == "space" else 0.45)
        if key.name in pressed:
            moving[key.name] = part
        else:
            still.append(part)
    x0, x1, x2 = L.RETURN["x"]
    low, high = L.RETURN["rows"]
    foot, top = edges(x1, x2, low, high)
    still += [cap(mat, *edges(x0, x2, low, low), "named", 0.0), cap(mat, foot, top, "named", 0.0), cap(mat, *edges(*L.PAD_RETURN["x"], *L.PAD_RETURN["rows"]), "named", 0.3)]
    plane = Matrix.Translation((0.0, 0.0, L.KEYS_Z)) @ Matrix.Rotation(L.LEAN, 4, "X")
    for part in still + list(moving.values()):
        part.data.transform(plane)
        smoothed(from_above(part, mat, lambda c, n: n.z > 0.85), 38.0)
    return still, moving


def cord(mat):
    """The keyboard's coiled cord, out of its back and along the table to the jack in the computer's front."""
    c, (jx, jz) = L.CORD, L.JACK["at"]
    back = L.AT["board"][1] + B["y"][1]
    a, b = c["coil"]
    y = back / 2
    lie = c["r"] + c["wire"]
    out = curve([(b - 30.0, back - 1.0, 14.0), (b - 16.0, y, 8.0), (b + 2.0, y, lie), (b, y, lie)], 5)
    wind = coiled([(b, y, lie), ((a + b) / 2, y, lie), (a, y, lie)], c["turns"], c["r"])
    up = curve([(a, y, lie), (a - 8.0, y, lie + 1.0), (jx - 3.0, y - 1.0, jz - 6.0), (jx, -8.0, jz)], 5)
    plug = cylinder("plug", jx, jz, 3.4, -12.0, 0.6, mat, 12)
    parts = [tube("lead", [Vector(p) for p in line], c["wire"], mat, 5) for line in (out, up)] + [tube("coil", wind, c["wire"], mat, 4), plug]
    return smoothed(tint(join(parts, "cord"), mat, "cord"), 60.0)


# ---- The display -----------------------------------------------------------------------------------------------------

def tube_outline(y, grow=0.0):
    """The glass's outline, its sides a little bowed, at y back."""
    x0, x1, z0, z1 = D["glass"]
    return [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * grow, z1 - z0 + 2 * grow, D["corner"], D["swell"])]


def rect(edges_, y, r=2.0):
    x0, x1, z0, z1 = edges_
    return [(x, y, z) for x, z in rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, r, 3)]


def display(mat, video):
    """The display at its place in the set: its parts, and its glass."""
    half, foot, high, hood = D["half"], D["foot"], D["high"], D["hood"]
    whole = lambda i: (-half + i, half - i, foot + i, high - i)  # noqa: E731
    shell = solid("display", [rect(whole(1.0), 0.0), rect(whole(0.0), 1.2), rect(whole(0.0), hood - 1.2), rect(whole(1.2), hood)], mat)
    boolean(shell, solid("pane", [rect(D["pane"], y) for y in (-5.0, D["sunk"])], mat))
    boolean(shell, solid("mouth", [rect(D["mouth"], D["sunk"] - 1.0, 8.0), rect(D["mouth"], D["sunk"] + 0.4, 8.0)] + [rect(D["mouth"], D["sunk"] + 1.0, 8.0)], mat))
    boolean(shell, solid("funnel", [tube_outline(D["sunk"] - 0.4, 5.0), tube_outline(D["sunk"] + 1.6, 5.0), tube_outline(D["recess"], 1.0), tube_outline(D["recess"] + 4.0, 1.0)], mat))
    grid(shell, 60.0, "xyz")
    tint(shell, mat, "back")
    printed(shell, mat, "dside", 0.0, high, hood, high - foot, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.7 and abs(c.x) > half - 2.0)
    tint(shell, mat, "case", lambda c, n: n.z > 0.5 and c.z > high - 2.0)
    printed(shell, mat, "display", -half, high, 2 * half, high - foot, lambda co: (co.x, co.z), lambda c, n: n.y < -0.5 and c.y < D["sunk"] + 1.2)
    a, b, c0, c1 = D["pane"]
    tint(shell, mat, "inner", lambda c, n: a - 0.1 < c.x < b + 0.1 and c0 - 0.1 < c.z < c1 + 0.1 and 0.05 < c.y < 40.0 and not (n.y < -0.5 and c.y < D["sunk"] + 1.2))
    y1, w1, z0, z1 = D["tail"]
    tail = solid("tail", [rect((-half + 22.0, half - 22.0, foot + 14.0, high - 14.0), hood - 1.0, 12.0), rect((-w1, w1, z0, z1), y1, 14.0)], mat)
    parts = [shell, tint(tail, mat, "back")]
    for x, z in D["knobs"]:
        parts.append(tint(cylinder("knob", x, z, 7.4, -5.0, D["sunk"] + 0.5, mat, 16, 6.6), mat, "faint"))
        parts.append(tint(box("slot", x - 6.0, x + 6.0, -5.3, -4.6, z - 0.9, z + 0.9, mat), mat, "hole"))
    low, up = D["button_z"]
    for x0, x1 in zip(D["buttons"], D["buttons"][1:]):
        part = box("button", x0 + 0.5, x1 - 0.5, -2.6, 2.0, low, up, mat)
        bevel(part, 0.9, segments=1)
        parts.append(tint(part, mat, "silver"))
    part = box("power", D["power"][0], D["power"][1], -2.6, 2.0, low, up, mat)
    bevel(part, 0.9, segments=1)
    parts.append(tint(part, mat, "red"))
    for x, y in D["feet"]:
        stand = cylinder("foot", 0.0, 0.0, 11.0, 0.0, foot + 1.0, mat, 16)
        stand.data.transform(Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
        parts.append(tint(stand, mat, "side"))
    x0, x1, z0, z1 = D["glass"]
    glass = curved("glass", x1 - x0 + 6.0, z1 - z0 + 6.0, D["bulge"], lambda u, v: (u, 1 - v), video, 14, 11)
    glass.data.transform(Matrix.Translation(Vector(((x0 + x1) / 2, D["recess"], (z0 + z1) / 2))))
    parts = [smoothed(part, 35.0) for part in parts]
    for part in parts + [glass]:
        part.data.transform(Matrix.Translation(L.AT["display"]) @ Matrix.Scale(L.SHOWN, 4))
    return parts, glass


# ---- The cassette ----------------------------------------------------------------------------------------------------

def cassette(mat):
    """The cassette standing with its label to the front and its tape down, its middle at its origin."""
    w, h, t = L.CASSETTE["size"]
    part = box("cassette", -w / 2, w / 2, -t / 2, t / 2, -h / 2, h / 2, mat)
    bevel(part, 1.2, segments=2)
    tint(part, mat, "shell")
    printed(part, mat, "cassette", -w / 2, h / 2, w, h, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9)
    return smoothed(part, 35.0)
