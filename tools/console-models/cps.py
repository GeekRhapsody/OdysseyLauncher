"""The console theme's card for the whole CPS family (godot/themes/console/models/systems/cps.glb): Capcom's Mini Cute cabinet running the board.

cps_layout.py has the cabinet's measurements and the clip's timing, cps_print.py draws the printing, and arcade_kit.py and its two companions have
what the arcade cabinets share. A white door, round at its corners, is the whole front, its head with the speakers over the smoked window; behind it is
the box, pink, its back cut away at both corners and its top falling in two slopes, with CAPCOM down each side. The window is left open onto the black
plate and the tube behind it: the real one is dark clear plastic.

The tube is the material `video`: while the card is focused the launcher plays videos/cps.mp4 there, drawn by cps_video.py, starting it again each time
the clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the 1P stick, its
first three buttons, 1P START and the coin. The `focused` clip (12 s, looping): a coin drops into the slot, START is pressed, and the ninja on the
screen follows the stick and the buttons; then the title is back.

Five materials (case, metal, gloss, dull, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/cps_print.py artifacts/made-up-games artifacts/console-paintings artifacts/cps
    blender -b --factory-startup --python tools/console-models/cps.py -- artifacts/cps godot/themes/console/models/systems/cps.glb
    python tools/console-models/cps_video.py artifacts/made-up-games artifacts/console-paintings godot/themes/console/videos/cps.mp4
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import Parts, bevelled, diced, dropped, mesh, smoothed, trimmed  # noqa: E402
from big_blue import up_slope  # noqa: E402
from card import finish  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import boolean, box, join, material, prism_x  # noqa: E402
from model3_layout import lean, up  # noqa: E402
from relief import lathe, shade  # noqa: E402

TILT_YAW = -35.0      # degrees about the vertical: the cabinet's right side, with its letters, comes towards the viewer
TILT_PITCH = 14.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.5, metal=0.45, gloss=0.35, dull=0.9, video=0.6)
P = Parts(L)
FACING = Matrix.Rotation(math.radians(90.0), 4, "X")         # a part that stood up, turned to face the player


def mirrored(half):
    """A plan's ring from its right half, which starts on the middle line."""
    return half + [(-x, y) for x, y in reversed(half[1:])]


def ring(half, z):
    return [(x, y, z) for x, y in mirrored(half)]


# ---- The set -----------------------------------------------------------------------------------------------------------------

def door(m):
    """The white door: its lower half and its head, each round at its corners, and the two posts beside the window that join them."""
    parts = []
    for name, rows in (("front", [(L.FOOT, 3.0), (L.FOOT + 3.0, 0.0), (L.WINDOW - 3.0, 0.0), (L.WINDOW, 3.0)]), ("head", [(L.HEAD, 3.0), (L.HEAD + 3.0, 0.0), (L.HIGH - 4.0, 0.0), (L.HIGH, 4.0)])):
        part = diced(solid(name, [ring(L.door_half(inset), z) for z, inset in rows], m["case"]), 70.0, "xz")
        P.plain(part, m["case"], "white")
        P.plain(part, m["case"], "flank", lambda c, n, kind: abs(n.x) > 0.8)              # the launcher's light falls full on the sides
        P.plain(part, m["dull"], "well", lambda c, n, kind: abs(n.z) > 0.9 and L.FOOT + 1.0 < c.z < L.HIGH - 1.0)      # what the window looks onto
        parts.append(smoothed(part, 50.0))
    for side in (-1, 1):
        post = box("post", *sorted((side * (L.SIDE - 30.0), side * L.SIDE)), L.PILLAR, L.SEAM, L.WINDOW - 1.0, L.HEAD + 1.0, m["case"])
        P.plain(diced(post, 90.0, "z"), m["case"], "flank")
        P.plain(post, m["dull"], "well", lambda c, n, kind: n.x * side < -0.5)
        P.plain(post, m["case"], "dark", lambda c, n, kind: n.y < -0.5)                    # the window's own end
        parts.append(post)
    parts += [P.rod("lock", (L.SIDE, y, z), 9.0, 6.0, m["metal"], "steel", Matrix.Rotation(math.radians(90.0), 4, "Y"), 14) for y, z in L.LOCKS]
    return parts


def inside(m):
    """What shows through the window: the black plate the tube looks out of."""
    (y0, z0), (y1, z1) = L.BEZEL
    wide = L.SIDE - 29.0
    plate = solid("bezel", [[(x, *up(L.BEZEL, s, out)) for x, s in ((-wide, 0.0), (wide, 0.0), (wide, math.dist(*L.BEZEL)), (-wide, math.dist(*L.BEZEL)))] for out in (-6.0, 0.0)], m["dull"])
    P.plain(plate, m["dull"], "well")
    paint(plate, m["dull"], P.view("bezel", up_slope(L.BEZEL)), lambda c, n, kind: n.y < -0.5)
    return [plate]


def box_behind(m):
    """The box in colour: its profile swept across, then its back corners cut away."""
    (y0, z0), (y1, z1), (y2, z2) = L.ROOF
    shell = prism_x("box", [(y0 - 20.0, L.CASTOR), (y2, L.CASTOR), (y2, z2), (y1, z1), (y0, z0 - 1.5), (y0 - 20.0, z0 - 1.5)], -L.SIDE + 1.0, L.SIDE - 1.0, m["case"])
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    for side in (-1, 1):
        across = Vector((side * (L.BACK - L.CREASE), L.SIDE - L.NARROW, 0.0)).normalized()
        cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(side * (L.SIDE - 1.0), L.CREASE, 0.0), plane_no=across, dist=0.01, clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(shell.data)
    bm.free()
    room = L.SIDE - 29.0
    boolean(shell, box("room", -room, room, y0 - 40.0, L.BEZEL[1][0] + 12.0, L.WINDOW, L.HEAD, material("cut", "#FFFFFF", 0.9)))      # behind the window
    diced(shell, 70.0, "yz")
    P.plain(shell, m["case"], "box", lambda c, n, kind: kind == "case")
    trimmed(P.plain(shell, m["dull"], "well", lambda c, n, kind: kind == "cut"))
    first, last = L.VIEWS["side"][:2]
    for side in (-1, 1):
        paint(shell, m["case"], P.view("side", lambda co: (co.y if side > 0 else first + last - co.y, co.z)), lambda c, n, kind: n.x * side > 0.95 and c.y > L.SEAM and abs(c.x) > L.SIDE - 5.0)
        run = Vector((side * (L.NARROW - L.SIDE), L.BACK - L.CREASE)).normalized()
        paint(shell, m["case"], P.view("cham", lambda co: ((co.x - side * L.SIDE) * run.x + (co.y - L.CREASE) * run.y, co.z)),
              lambda c, n, kind: 0.3 < n.x * side < 0.95 and abs(n.z) < 0.1)
    paint(shell, m["case"], P.view("rear", lambda co: (-co.x, co.z)), lambda c, n, kind: n.y > 0.95)
    return shell


def front_parts(m):
    """The sign and its speakers, the plate with the lock and the coin return, the foot plate and the maker's oval."""
    (x0, x1), (z0, z1) = L.SPEAKERS["plate"]
    r = (z1 - z0) / 2
    turn = [math.radians(a) for a in range(-90, 91, 15)]
    outline = [(x1 - r + r * math.cos(a), (z0 + z1) / 2 + r * math.sin(a)) for a in turn]
    outline += [(-x, z) for x, z in reversed(outline)]
    parts = [P.plain(mesh("sign", [(x, L.DOOR - 0.9, z) for x, z in outline], [list(range(len(outline)))], [m["case"]]), m["case"], "white")]
    paint(parts[0], m["case"], P.view("sign", lambda co: (co.x, co.z)), lambda c, n, kind: True)
    s = L.SPEAKERS
    for side in (-1, 1):
        rows = [(s["r"], -1.0), (s["r"], 2.0), (s["r"] - 4.0, 4.0), (s["r"] * 0.6, s["high"]), (0.0, s["high"] + 1.5)]
        dome = lathe("speaker", rows, m["gloss"], 32)
        dome.data.transform(Matrix.Translation((side * s["x"], L.DOOR, s["z"])) @ FACING)
        parts.append(smoothed(P.plain(dome, m["gloss"], "grille"), 50.0))
    half, (z0, z1) = L.RETURN["x"], L.RETURN["z"]
    outline = [(half * math.cos(a), z1 - half + half * math.sin(a)) for a in (math.radians(15 * k) for k in range(13))]
    outline += [(-x, z0 + z1 - z) for x, z in outline]
    plate = mesh("plate", [(x, L.DOOR - 0.9, z) for x, z in reversed(outline)], [list(range(len(outline)))], [m["case"]])
    if plate.data.polygons[0].normal.y > 0:
        plate.data.flip_normals()
    paint(plate, m["case"], P.view("plate", lambda co: (co.x, co.z)), lambda c, n, kind: True)
    parts.append(plate)
    t = L.TREAD
    (y0, y1), (za, zb) = t["y"], t["z"]
    tread = prism_x("tread", [(y0, t["low"]), (L.SEAM - 2.0, t["low"]), (L.SEAM - 2.0, L.FOOT + 1.0), (y1, L.FOOT + 1.0), (y1, zb), (y0, za)], -t["x"], t["x"], m["case"])
    diced(bevelled(tread, 2.0), 90.0, "x")
    P.plain(tread, m["case"], "white")
    paint(tread, m["case"], P.view("tread", lambda co: (co.x, co.y - y0 - 3.0)), lambda c, n, kind: n.z > 0.9 and c.y < y1)
    parts.append(smoothed(tread, 30.0))
    y, z, a, b = L.BADGE
    oval = [(L.SIDE + 0.4, y + a * math.cos(k), z + b * math.sin(k)) for k in (math.radians(15 * i) for i in range(24))]
    badge = mesh("badge", oval, [list(range(24))], [m["gloss"]])
    if badge.data.polygons[0].normal.x < 0:
        badge.data.flip_normals()
    paint(badge, m["gloss"], P.view("badge", lambda co: (co.y - y, co.z - z)), lambda c, n, kind: True)
    return parts + [badge]


def control_panel(m):
    """The steel box out in front, the plate on it, and the controls the clip doesn't move."""
    half, (y0, y1), (z0, z1), r = (L.PANEL[k] for k in ("half", "y", "z", "r"))

    def plan(inset):
        corner = [(half - r + (r - inset) * math.sin(a), y0 + r - (r - inset) * math.cos(a)) for a in (math.radians(30 * k) for k in range(4))]
        return [(0.0, y0 + inset)] + corner + [(half - inset, y1)]
    shell = solid("panel", [ring(plan(inset), z) for z, inset in ((z0, 1.0), (z0 + 1.0, 0.0), (z1 - 5.0, 0.0), (z1 - 1.5, 1.5), (z1, 5.0))], m["case"])
    P.plain(diced(shell, 70.0, "xy"), m["case"], "white")
    P.plain(shell, m["case"], "shade", lambda c, n, kind: n.z > 0.95 and c.y > L.PLATE[3])            # under the door's overhang, dark in every photograph
    parts = [smoothed(shell, 50.0)]
    x0, x1, a0, a1 = L.PLATE
    plate = bevelled(box("plate", x0, x1, a0, a1, L.TOP - 4.0, L.TOP, m["case"]), 1.0)
    P.plain(plate, m["case"], "white")
    paint(plate, m["case"], P.view("panel", lambda co: (co.x, co.y)), lambda c, n, kind: n.z > 0.95)
    parts.append(plate)
    b = L.BUTTONS
    for who, colour in (("p1", "blue"), ("p2", "red")):
        parts.append(P.rod("washer", (*L.STICKS[who], L.TOP), L.STICKS["washer"], 2.6, m["gloss"], "rubber", n=24))
        parts += [P.rim(m, x, y, b["rim"], colour + "rim") for x, y in b[who]]
        parts += [P.cap(m, x, y, b["cap"], colour) for x, y in b[who][3 if who == "p1" else 0:]]
    parts += [P.rim(m, x, y, b["start_rim"], "bluerim") for x, y in b["start"]]
    parts.append(P.cap(m, *b["start"][1], b["start_cap"], "red"))
    x0, x1, a0, a1 = L.COIN["plate"]
    slot = bevelled(box("slot", x0, x1, a0, a1, L.TOP - 1.0, L.TOP + 1.6, m["metal"]), 0.8)
    P.plain(slot, m["metal"], "steel")
    (x, y), (wide, long) = L.COIN["at"], L.COIN["slot"]
    gap = P.plain(box("gap", x - wide / 2, x + wide / 2, y - long / 2, y + long / 2, L.TOP + 1.0, L.TOP + 1.9, m["case"]), m["case"], "well")
    lever = P.stick(m, "red")
    lever.data.transform(Matrix.Translation((*L.STICKS["p2"], L.TOP - L.STICKS["pivot"])))
    return parts + [slot, gap, lever]


# ---- The moving parts, and the clip --------------------------------------------------------------------------------------------

def moving(m):
    """The 1P stick, its first three buttons, 1P START and the coin: each with the place it moves from."""
    parts = {"stick": (P.stick(m, "blue"), (*L.STICKS["p1"], L.TOP - L.STICKS["pivot"]))}
    spots = dict(zip(("throw", "cut", "jump"), L.BUTTONS["p1"]), start=L.BUTTONS["start"][0])
    for name, (x, y) in spots.items():
        button = P.cap(m, 0.0, 0.0, L.BUTTONS["start_cap" if name == "start" else "cap"], "blue")
        button.data.transform(Matrix.Translation((0.0, 0.0, -L.TOP)))
        parts[name] = (button, (x, y, L.TOP))
    parts["coin"] = (P.coin(m), (*L.COIN["at"], L.TOP - L.COIN["money"] / 2 - 3.0))
    for name, (part, _) in parts.items():
        part.name = name
    return parts


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and buttons the ninja on the screen answers."""
    across, towards = L.stick(f)
    taps = dict(start=[L.START], throw=L.THROWS, cut=L.CUTS, jump=L.JUMPS)
    poses = {name: Pose(z=-4.0 * pressed(f, [(k, k + 3) for k in at])) for name, at in taps.items()}
    return dict(poses, stick=Pose(roll=14.0 * across, pitch=11.0 * towards), coin=dropped(f, L.COIN_SHOWN, L.COIN_IN, 0.0, 68.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"cps_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    solids = door(m) + inside(m) + [box_behind(m)] + control_panel(m)
    art = front_parts(m)
    place = Matrix.Translation((0.0, *up(L.BEZEL, L.SCREEN["s"], -L.SCREEN["depth"]))) @ Matrix.Rotation(math.radians(-lean(L.BEZEL)), 4, "X")
    lights = [P.tube(m, place)]
    shade(solids + art, solids + lights, reach=260.0, strength=0.55, rays=56, ground=0.0)
    parts = moving(m)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    finish("cps", join(solids + art + lights, "cps"), parts, timeline, L.LENGTH, yaw, pitch, out, "CPS", shaded=True)


if __name__ == "__main__":
    main()
