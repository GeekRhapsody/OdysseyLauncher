"""The console theme's FM Towns system model (godot/themes/console/models/systems/fmtowns.glb): Fujitsu's FM TOWNS 2F (1989) in
Towns grey, its display behind it, its pad, plugged in, in front.

Built in Blender from the real machine's measurements (fmtowns_layout.py has them, and the photographs they come from). The tower is
its plan drawn up, its front rounded into its top, with the floppy drives' splayed bay and the CD drive's opening cut out of it; the
CD door is a part of its own, its black ring's clear window cut through, so that the disc shows behind it. The display is a loft from
its bezel back, bowed as its tube is; the pad is its plan drawn up. relief.shade() bakes how much of the sky each
corner sees, and the light falls off down the tower and the display. The printing is one texture drawn by fmtowns_print.py.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/fmtowns.mp4, drawn by fmtowns_video.py), starting it again each time the clip
loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the game being played.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the tower's front and its side with
FM TOWNS towards the viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the CD door, the CD (as it
is, and as it looks behind the door), the CD sign, the meter's lamps, the OPEN button and the pad's moving parts.

The `focused` clip (11 s, looping; its timing is fmtowns_layout.py's, which the video follows frame for frame): the game's played on
the pad, the CD turning behind the door's window and the meter moving; OPEN goes in, the door's top falls forward and the CD is taken
off the hub; a CD goes on, the door shuts, the CD sign lights while the machine starts, and the game's title is back.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/fmtowns_print.py artifacts/made-up-games artifacts/fmtowns
    python tools/console-models/fmtowns_video.py artifacts/made-up-games godot/themes/console/videos/fmtowns.mp4
    blender -b --factory-startup --python tools/console-models/fmtowns.py -- artifacts/fmtowns godot/themes/console/models/systems/fmtowns.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fmtowns_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import curved, held, paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, new_object  # noqa: E402
from relief import lathe, shade  # noqa: E402
from retro_pc_kit import grid, slab, tube  # noqa: E402

TILT_YAW = -17.0     # degrees about the vertical: the tower's side with FM TOWNS comes towards the viewer
TILT_PITCH = 15.0    # degrees about the horizontal: the top tips up towards the viewer
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
W, D, H = L.WIDE, L.DEEP, L.HIGH


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, bounds, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region that shows bounds (across from, to, up from, to); place(co)
    gives where a corner stands in it."""
    a0, a1, b0, b1 = bounds
    uv = ATLAS.uv(region, a1 - a0, b1 - b0)

    def at(co):
        a, b = place(co)
        return uv(min(a1 - 0.3, max(a0 + 0.3, a)) - a0, b1 - min(b1 - 0.3, max(b0 + 0.3, b)))
    paint(obj, mat, at, lambda c, n, kind: keep(c, n))
    return obj


def lies(outline, x, z):
    """Whether (x, z) is inside a closed outline."""
    inside = False
    for (x0, z0), (x1, z1) in zip(outline, outline[1:] + outline[:1]):
        if (z0 > z) != (z1 > z) and x < x0 + (x1 - x0) * (z - z0) / (z1 - z0):
            inside = not inside
    return inside


def round_edge(r, over):
    """How far a round edge of radius r has drawn in, `over` past where it starts."""
    return 0.0 if over <= 0 else r - math.sqrt(max(0.0, r * r - min(over, r) ** 2))


# ---- The tower ---------------------------------------------------------------------------------------------------------

def shell(mat):
    """The case: its plan drawn up, its front rounded into its top, the drives' bay and the CD's opening cut out of it."""
    def plan(z):
        foot = round_edge(2.5, 2.5 - z)
        sides, brow = max(foot, round_edge(L.CORNER, z - H + L.CORNER)), max(foot, round_edge(L.BROW, z - H + L.BROW))
        w, d = W - 2 * sides, D - brow - sides
        return [(x, y, z) for x, y in rounded(W / 2, brow + d / 2, w, d, max(0.8, L.CORNER - 0.8 * sides), 4)]
    heights = [0.0, 0.9, 2.5] + [H - L.BROW + L.BROW * math.sin(math.radians(a)) for a in (0, 18, 34, 48, 60, 70, 79, 90)]
    part = solid("tower", [plan(z) for z in heights], mat)
    s = L.FLOPPIES
    mouth = lambda at, y, grow=0.0: [(x, y, z) for x, z in rounded((at[0] + at[1]) / 2, (at[2] + at[3]) / 2, at[1] - at[0] + grow,  # noqa: E731
                                                                   at[3] - at[2] + grow, 3.0, 3)]
    boolean(part, solid("bay", [mouth(s["rim"], -3.0, 2.4), mouth(s["rim"], 0.0), mouth(s["inside"], s["deep"])], mat))
    boolean(part, slab("opening", L.door_outline(), -3.0, L.DOOR["deep"], mat))
    lip = bmesh.new()
    lip.from_mesh(part.data)
    bmesh.ops.bisect_plane(lip, geom=lip.verts[:] + lip.edges[:] + lip.faces[:], dist=0.01, plane_co=(0.0, L.DOOR["thick"] + 0.5, 0.0), plane_no=(0.0, 1.0, 0.0))
    lip.to_mesh(part.data)
    lip.free()
    grid(part, 45.0, "yz")
    return part


def tower(mat):
    part = shell(mat)
    opening, (x0, x1, z0, z1), deep = L.door_outline(-0.1), L.FLOPPIES["rim"], L.FLOPPIES["deep"]
    in_bay = lambda c: x0 - 0.2 < c.x < x1 + 0.2 and z0 - 0.2 < c.z < z1 + 0.2 and 0.05 < c.y < deep + 0.2  # noqa: E731
    in_door = lambda c: 0.05 < c.y < L.DOOR["deep"] + 0.2 and lies(opening, c.x, c.z)  # noqa: E731
    tint(part, mat, "side")
    printed(part, mat, "side", L.SIDE_BOX, lambda co: (co.y, co.z), lambda c, n: n.x > 0.9 and c.x > W - 0.5)
    printed(part, mat, "left", L.SIDE_BOX, lambda co: (D - co.y, co.z), lambda c, n: n.x < -0.9 and c.x < 0.5)
    tint(part, mat, "leftward", lambda c, n: -0.9 < n.x < -0.3 and c.y < 20.0)     # the launcher's lights tint each way a face turns
    tint(part, mat, "brow", lambda c, n: n.y < 0.2 and n.z > 0.35 and c.z > H - L.BROW)
    printed(part, mat, "top", L.TOP_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.93 and c.z > H - 1.0)
    printed(part, mat, "back", L.FRONT_BOX, lambda co: (W - co.x, co.z), lambda c, n: n.y > 0.7 and c.y > D - 5.0)
    front = lambda co: (co.x, co.z)  # noqa: E731
    printed(part, mat, "front", L.FRONT_BOX, front, lambda c, n: n.y < -0.75 and c.y < 8.0 and not in_bay(c))
    tint(part, mat, "bay", lambda c, n: in_bay(c))
    tint(part, mat, "recess", lambda c, n: in_bay(c) and n.z > 0.3)
    printed(part, mat, "front", L.FRONT_BOX, front, lambda c, n: in_bay(c) and n.y < -0.9)
    tint(part, mat, "cavity", lambda c, n: in_door(c))
    tint(part, mat, "recess", lambda c, n: in_door(c) and c.y < L.DOOR["thick"] + 1.0)      # the opening's lip, the case's own colour
    parts = [smoothed(part, 32.0)]
    a0, a1 = L.FLOPPIES["x"]
    for z in L.FLOPPIES["z"]:
        face = box("drive", a0, a1, deep - L.FLOPPIES["out"], deep + 1.0, z, z + L.FLOPPIES["high"], mat)
        bevel(face, 0.5, segments=1)
        tint(face, mat, "drive")
        tint(face, mat, "drive_top", lambda c, n: n.z > 0.5)
        parts.append(printed(face, mat, "front", L.FRONT_BOX, front, lambda c, n: n.y < -0.9))
    return parts


def facing(obj, x, z):
    """A solid of revolution about z, turned to look at the viewer from (x, z): its foot at y = 0, its top towards -y."""
    obj.data.transform(Matrix.Translation((x, 0.0, z)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    return obj


def hub(mat):
    """What the CD goes on, at the back of the opening: a turntable and its middle."""
    x, z = L.DISC
    back, seat = L.DOOR["deep"] + 0.5, L.CD_AT + L.CD_THICK
    plate = lathe("plate", [(17.0, -back), (17.0, -seat - 0.8), (16.2, -seat), (0.0, -seat)], mat, 28)
    middle = lathe("middle", [(7.2, -seat - 0.5), (7.2, -L.CD_AT + 0.2), (5.0, -L.CD_AT + 1.4), (0.0, -L.CD_AT + 1.4)], mat, 20)
    return [smoothed(facing(tint(plate, mat, "steel"), x, z), 40.0), smoothed(facing(tint(middle, mat, "spindle"), x, z), 40.0)]


HINGE = Vector((L.DISC[0], 2.4, L.DOOR["z"][0] + 1.2))


def door(mat):
    """The CD door, about its hinge: its front printed, its window cut through, the clamp on its back. It stands a hair out of the
    case and over its opening's edge: a dark gap round it, less than a pixel wide in the grid, breaks into dots; the joint is printed."""
    part = slab("door", L.door_outline(L.DOOR["gap"]), -0.15, L.DOOR["thick"], mat)
    x, z = L.DISC
    boolean(part, slab("window", [(x + a, z + b) for a, b in L.window_outline()], -2.0, L.DOOR["thick"] + 2.0, mat))
    grid(part, 30.0, "xz")
    tint(part, mat, "inner")
    near = lambda c: math.hypot(c.x - x, c.z - z) < L.WINDOW[1] + 0.3  # noqa: E731
    tint(part, mat, "ring", lambda c, n: abs(n.y) < 0.5 and near(c))
    printed(part, mat, "front", L.FRONT_BOX, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9)
    clamp = facing(tint(lathe("clamp", [(0.0, -6.5), (13.0, -6.5), (14.0, -5.6), (14.0, -4.0)], mat, 24), mat, "dark"), x, z)
    out = [smoothed(part, 32.0), clamp]
    for piece in out:
        piece.data.transform(Matrix.Translation(-HINGE))
    return join(out, "door")


def disc(mat, name, region):
    """A CD about its middle, its label towards the viewer, printed with a region."""
    n, half = 56, L.CD_THICK / 2
    bm = bmesh.new()
    ring = lambda r, y: [bm.verts.new((r * math.cos(2 * math.pi * k / n), y, r * math.sin(2 * math.pi * k / n))) for k in range(n)]  # noqa: E731
    loops = [ring(L.CD_HOLE, -half), ring(L.CD_R, -half), ring(L.CD_R, half), ring(L.CD_HOLE, half)]
    for a, b in zip(loops, loops[1:] + loops[:1]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    part = new_object(name, bm, mat)
    tint(part, mat, "disc" if region == "disc" else "ring")
    return printed(part, mat, region, L.CD_BOX, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9)


def lights(mat):
    """The CD sign, lit, and the meter's lamps in four groups, each a hair off the front: {node: (part, its middle)}."""
    x0, x1, z0, z1 = L.CD
    sign = box("sign", x0, x1, -0.3, 0.2, z0, z1, mat)
    tint(sign, mat, "lens")
    out = {"cd_sign": printed(sign, mat, "sign", L.CD, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9)}
    m0, m1, z0, z1 = L.METER
    lamp = (m1 - m0) / 10
    for k, (a, b, colour) in enumerate(((0, 3, "lit"), (3, 5, "lit"), (5, 7, "lit"), (7, 10, "red"))):
        bars = [box("lamp", m0 + lamp * i + 0.25, m0 + lamp * (i + 1) - 0.25, -0.3, 0.2, z0 + 0.2, z1 - 0.2, mat) for i in range(a, b)]
        out[f"meter_{k + 1}"] = tint(join(bars, "meter"), mat, colour)
    placed = {}
    for name, part in out.items():                       # about its own middle, so that it goes out where it is
        middle = sum((v.co for v in part.data.vertices), Vector()) / len(part.data.vertices)
        part.data.transform(Matrix.Translation(-middle))
        placed[name] = (part, middle)
    return placed


def open_button(mat):
    x, z, r = L.OPEN
    part = lathe("open", [(r, -1.0), (r, 1.4), (r - 1.0, 2.2), (r - 2.6, 1.7), (0.0, 1.5)], mat, 26)
    return smoothed(facing(tint(part, mat, "key"), 0.0, 0.0), 40.0), Vector((x, 0.0, z))


# ---- The display --------------------------------------------------------------------------------------------------------

def bowed(obj):
    """Bows a part of the display forward in its middle, less and less towards its back."""
    d = L.DISPLAY
    for v in obj.data.vertices:
        v.co.y -= d["bow"] * (1 - (v.co.x / d["half"]) ** 2) * (1 - smooth(phase(v.co.y, 20.0, 140.0)))
    return obj


def display(mat, video):
    """The display at its place and size: its case, its frame's slope, its foot; and its glass."""
    d = L.DISPLAY
    ring = lambda y, half, z0, z1, r: [(x, y, z) for x, z in rounded(0.0, (z0 + z1) / 2, 2 * half, z1 - z0, r, 4)]  # noqa: E731
    half, foot, high, deep = d["half"], d["foot"], d["high"], d["deep"]
    case = solid("display", [ring(0.0, half - 4.0, foot + 4.0, high - 4.0, 8.0), ring(4.0, half, foot, high, 11.0), ring(62.0, half, foot, high, 11.0),
                             ring(66.0, half - 2.5, foot + 2.0, high - 2.0, 11.0), ring(220.0, half - 12.0, foot + 6.0, high - 8.0, 12.0),
                             ring(deep - 6.0, half - 42.0, foot + 24.0, high - 44.0, 14.0), ring(deep, half - 48.0, foot + 30.0, high - 50.0, 10.0)], mat)
    f0, f1, f2, f3 = d["frame"]
    g0, g1, g2, g3 = d["glass"]
    hole = lambda y, grow: ring(y, (g1 - g0) / 2 + grow, g2 - grow, g3 + grow, 6.0)  # noqa: E731
    boolean(case, solid("frame", [ring(-4.0, f1 + 1.4, f2 - 1.4, f3 + 1.4, 7.0), ring(0.0, f1, f2, f3, 7.0), hole(d["sunk"], 2.0),
                                  hole(d["sunk"] + 8.0, 2.0)], mat))
    grid(case, 40.0, "xyz")
    tint(case, mat, "display")
    inside = lambda c: abs(c.x) < f1 + 0.5 and f2 - 0.5 < c.z < f3 + 0.5 and 0.05 < c.y < 24.0  # noqa: E731
    printed(case, mat, "display_side", L.DISPLAY_SIDE_BOX, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.8)
    tint(case, mat, "display_top", lambda c, n: n.z > 0.6)
    printed(case, mat, "display", L.DISPLAY_BOX, lambda co: (co.x, co.z), lambda c, n: n.y < -0.6 and c.y < 4.0)
    tint(case, mat, "recess", lambda c, n: inside(c))
    tint(case, mat, "bay", lambda c, n: inside(c) and n.z > 0.3)
    tint(case, mat, "glass", lambda c, n: inside(c) and c.y > d["sunk"] + 0.5)
    base = solid("foot", [ring_flat(z, w, y0, y1) for z, w, y0, y1 in ((0.0, 140.0, 44.0, 300.0), (12.0, 146.0, 40.0, 306.0), (foot + 1.0, 150.0, 34.0, 310.0))], mat)
    tint(base, mat, "foot")
    glass = curved("glass", g1 - g0 + 4.0, g3 - g2 + 4.0, d["bulge"], lambda a, b: (a, 1 - b), video, 14, 10)
    glass.data.transform(Matrix.Translation(((g0 + g1) / 2, d["sunk"] + 5.0, (g2 + g3) / 2)))
    x, y = d["at"]
    for part in (bowed(case), base, bowed(glass)):
        part.data.transform(Matrix.Translation((x, y, 0.0)) @ Matrix.Scale(d["k"], 4))
    return [smoothed(case, 32.0), base], glass


def ring_flat(z, half, y0, y1):
    return [(x, y, z) for x, y in rounded(0.0, (y0 + y1) / 2, 2 * half, y1 - y0, 14.0, 4)]


# ---- The pad and its cable ----------------------------------------------------------------------------------------

def pad(mat):
    """The pad at its place, and its moving parts, {node: (part, its middle, how it's turned)}."""
    p = L.PAD
    high, wide, deep = p["high"], p["wide"], p["deep"]
    ring = lambda z, d, r: [(x, y, z) for x, y in rounded(0.0, 0.0, wide - 2 * d, deep - 2 * d, r, 5)]  # noqa: E731
    body = solid("pad", [ring(0.5, 1.6, 7.0), ring(2.2, 0.0, 8.0), ring(high - 4.6, 0.0, 8.0), ring(high - 1.4, 2.6, 7.0), ring(high, 6.0, 5.0)], mat)
    tint(body, mat, "pad_side")
    top = lambda co: (co.x, co.y)  # noqa: E731
    printed(body, mat, "pad", L.PAD_BOX, top, lambda c, n: n.z > 0.5)
    still, x, y = [smoothed(body, 28.0)], *p["at"]
    turn = Matrix.Rotation(math.radians(p["turn"]), 4, "Z")
    for name in ("select", "run"):
        a, b = p[name]
        key = tint(lathe(name, [(3.6, high - 1.0), (3.6, high + 1.0), (2.6, high + 1.5), (0.0, high + 1.5)], mat, 14), mat, "pad_key")
        key.data.transform(Matrix.Translation((a, b, 0.0)))
        still.append(smoothed(key, 40.0))
    for part in still:
        part.data.transform(Matrix.Translation((x, y, 0.0)) @ turn)
    moving = {}
    for name in ("cross", "a", "b"):
        a, b = p[name]
        r, tall = (12.6, 3.0) if name == "cross" else (5.4, 3.2)
        part = lathe(name, [(r, -1.0), (r, tall - 1.0), (r - 1.2, tall), (r * 0.5, tall - 0.5), (0.0, tall - 0.7)], mat, 28 if name == "cross" else 18)
        tint(part, mat, "pad_key")
        if name == "cross":
            printed(part, mat, "pad", L.PAD_BOX, lambda co: (co.x + a, co.y + b), lambda c, n: n.z > 0.6)
        part.data.transform(turn)
        moving["pad_" + name] = (smoothed(part, 40.0), Vector((x, y, high)) + turn @ Vector((a, b, 0.0)))
    return still, moving, Vector((x, y, high * 0.5)) + turn @ Vector((0.0, deep / 2, 0.0))


def cable(mat, pad_end):
    """The pad's plug in its port, square with a ribbed boot, and its cable."""
    body, dull = (lambda obj: tint(obj, mat, "plug")), (lambda obj: tint(obj, mat, "cable"))
    a0, a1, b0, b1 = L.PORTS[0]
    sections = [(-3.0, plugs.rect(23.0, 12.0, 1.5)), (12.0, plugs.rect(23.0, 12.0, 1.5)), (16.0, plugs.rect(19.0, 10.6, 2.0)), (17.0, plugs.rect(12.0, 9.0, 3.0))]
    boot, end = plugs.ribbed("boot", 16.0, [(4.0, 4.2), (4.0, 3.6), (3.0, 3.0), (0.0, 2.4)], None)
    out, end, way = plugs.place([(body, plugs.along("plug", sections, None)), (body, boot)], end, mat, ((a0 + a1) / 2, 0.0, (b0 + b1) / 2 + 0.6), (0.0, -1.0, 0.0))
    relief, _, _ = plugs.place(*plugs.grommet(dull, 3.6), mat, pad_end, (0.0, 1.0, 0.0))
    path = [end, end + way * 5.0 + Vector((-1.0, 0.0, -3.0)), (76.0, -33.0, 2.4), (34.0, -20.0, 1.9), (-24.0, -8.0, 1.9), (-76.0, -7.0, 1.9),
            pad_end + Vector((8.0, 18.0, -3.6)), pad_end + Vector((0.0, 8.0, -0.4)), pad_end]
    out += relief + [dull(tube("pad_cable", [Vector(p) for p in curve(path, 6)], 1.9, mat, 6))]
    return [smoothed(part, 40.0) for part in out]


# ---- The focused clip --------------------------------------------------------------------------------------------------------

def door_angle(f):
    """How far down the CD door is, in degrees: it falls, bounces a little, and is pushed up shut."""
    a, b = L.OPENS
    c, d = L.SHUTS
    if f < a + 3 or f >= d:
        return 0.0
    if f < c:
        return L.DOOR["opens"] * back_out(phase(f, a + 3, b), 1.0)
    return L.DOOR["opens"] * (1 - ease_in(phase(f, c, d)))


def disc_out(f):
    """The CD's way from the hub (its x, y, z) and its size; None while it's behind the shut door."""
    t0, t1, t2 = L.TAKEN
    c0, c1, c2, c3 = L.COMES
    x, y, z = L.CD_WAIT
    if f < L.OPENS[0] + 4 or f >= L.SHUTS[1] - 1:
        return None
    if f < t0:
        k, size = 0.0, 1.0
    elif f < c0:
        k = smooth(phase(f, t0, t2))
        size = max(HIDDEN, 1 - ease_in(phase(f, t1 + 4, t2)))
    elif f < c2:
        k, size = 1.0, max(HIDDEN, back_out(phase(f, c0, c1), 1.2))
    else:
        k, size = 1 - smooth(phase(f, c2, c3)), 1.0
    off = min(1.0, k / 0.16)                             # straight off the hub first, then up and out over the door
    rest = max(0.0, (k - 0.16) / 0.84)
    return (x * rest, -9.0 * off + (y + 9.0) * rest, z * rest), size


def level(f):
    """How many of the meter's groups are lit: the game's music and noise."""
    if L.OVER <= f < L.TITLE + 4 or f >= L.LENGTH - 14 and f < L.LENGTH - 8:
        return 0
    beat = (0.62 + 0.38 * math.cos(2 * math.pi * f / 15)) * (0.8 + 0.2 * math.sin(2 * math.pi * f / 55))
    return 1 + round(1.9 * max(beat, held(f, L.PRESSES["a"]), 0.9 * held(f, L.PRESSES["b"])))


def timeline(f):
    away = disc_out(f)
    (x, y, z), size = away or ((0.0, 0.0, 0.0), HIDDEN)
    turning = -360.0 * L.SPIN * f / L.LENGTH * (0.0 if away else 1.0)
    lit = level(f)
    poses = {"door": Pose(pitch=door_angle(f)), "cd": Pose(x=x, y=y, z=z, scale=size),
             "cd_inside": Pose(roll=turning, scale=HIDDEN if away else 1.0),
             "cd_sign": Pose(scale=1.0 if L.READS[0] <= f < L.READS[1] and (f * 5) % 13 > 3 else HIDDEN),
             "open": Pose(y=1.6 * held(f, [(L.OPENS[0], L.OPENS[0] + 5)]))}
    for k in range(4):
        poses[f"meter_{k + 1}"] = Pose(scale=1.0 if lit > k else HIDDEN)
    right, left = held(f, L.PRESSES["right"]), held(f, L.PRESSES["left"])
    poses["pad_cross"] = Pose(roll=5.0 * (right - left), z=-0.4 * max(right, left))
    for name in ("a", "b"):
        poses["pad_" + name] = Pose(z=-1.8 * held(f, L.PRESSES[name]))
    return poses


def lit_from_above(obj, foot, z0, z1):
    """Lets the baked light fall off from z1 down to foot of it at z0: flat sides would otherwise come out one even tone."""
    layer = obj.data.color_attributes.active_color
    for corner, colour in zip(obj.data.loops, layer.data):
        z = obj.data.vertices[corner.vertex_index].co.z
        k = foot + (1 - foot) * smooth(min(1.0, max(0.0, (z - z0) / (z1 - z0))))
        colour.color = tuple(k * v for v in colour.color[:3]) + (1.0,)


# ---- Main ------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.55, video=0.4),
                  dict(print=load("fmtowns_print.png"), video=load("fmtowns_screen.png")))
    mat = m["print"]

    case = tower(mat)
    screen, glass = display(mat, m["video"])
    still, moving, pad_end = pad(mat)
    whole = case + hub(mat) + screen + still + cable(mat, pad_end)
    x, z = L.DISC
    seat = Vector((x, L.CD_AT + L.CD_THICK / 2, z))
    button, button_at = open_button(mat)
    lid, lamps = door(mat), lights(mat)
    parts = {"door": (lid, HINGE), "cd": (disc(mat, "cd", "disc"), seat), "cd_inside": (disc(mat, "cd_inside", "dim"), seat),
             "open": (button, button_at), **lamps, **moving}
    for obj, where in parts.values():
        obj.location = where
    shade(whole + [lid], whole, reach=70.0, strength=0.75, ground=0.0)
    lit_from_above(case[0], 0.72, 0.0, H)
    lit_from_above(screen[0], 0.8, 0.0, L.DISPLAY["high"] * L.DISPLAY["k"])
    shade([glass] + [part for part, _ in parts.values() if part is not lid], [], strength=0.0)
    finish("fmtowns", join(whole + [glass], "fmtowns"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "FM Towns", shaded=True)


if __name__ == "__main__":
    main()
