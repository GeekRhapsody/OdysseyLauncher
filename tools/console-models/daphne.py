"""The console theme's Daphne card (godot/themes/console/models/systems/daphne.glb): Cinematronics's Dragon's Lair upright of 1983, the cabinet everyone knows laserdisc
games by, its art and its game a made-up one's, Cinderspire.

daphne_layout.py has the cabinet's measurements and the clip's timing, daphne_print.py draws the printing, daphne_cels.py cuts out the game's figures, classic_upright.py has
what uprights with one player's controls share and arcade_kit.py and its two companions what every arcade cabinet does. Two black sides, one straight slope from the control
panel to the top, stand with everything else let in between them: the lit sign, which stands out in three faces on its shelf, the panel with the scores and the two speakers'
grilles, the black glass over the screen, lying far back, the control panel, whose back turns up, and the front with its coin door.

The tube is the material `video`: while the card is focused the launcher plays videos/daphne.mp4 there, drawn by daphne_video.py, starting it again each time the clip loops
(A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the stick, the two SWORD and the two START
buttons, the coin and the red figures that come up on the score panel, each shrunk to nothing until its moment. The `focused` clip (12 s, looping): a coin goes into the slot and
the credits show it, 1 PLAYER START is pressed, and the lamplighter on the screen leaps with the stick, strikes with SWORD and dives with the stick, and the score goes up each
time; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/daphne_print.py artifacts/console-paintings artifacts/daphne
    blender -b --factory-startup --python tools/console-models/daphne.py -- artifacts/daphne godot/themes/console/models/systems/daphne.glb
    python tools/console-models/daphne_video.py artifacts/console-paintings godot/themes/console/videos/daphne.mp4
"""

import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import daphne_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import alight, bevelled, diced, dropped, smoothed  # noqa: E402
from card import finish  # noqa: E402
from classic_upright import Upright  # noqa: E402
from clip import HIDDEN, Pose  # noqa: E402
from mega_drive_cartridge import box, join, material  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -18.0      # degrees about the vertical: the cabinet's right side comes towards the viewer, but not so far that it hides the screen between the sides
TILT_PITCH = 15.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.55, metal=0.45, gloss=0.4, lit=0.9, video=0.9)      # the lit parts catch no reflection of the launcher's sky
BUTTONS = dict(sword="red", start="ivory")
B = Upright(L)


def scored(obj, cuts):
    """Cuts a part's faces along planes, each (axis, place), so that a region can begin and end there."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for axis, place in cuts:
        normal = Vector([float(axis == k) for k in "xyz"])
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=normal * place, plane_no=normal, dist=0.01)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def sides(m):
    """The two sides in their black vinyl, and on each the sticker, the same way round on both, as its words must read."""
    parts = B.board(m, "side", L.SIDE, L.MOULDED, (L.INNER, L.OUTER), "side")
    for side, part, (middle, z0) in zip((-1, 1), parts, (L.ART["left"], L.ART["right"])):
        y0, y1, z1 = middle - L.ART["half"], middle + L.ART["half"], z0 + L.ART["high"]
        scored(part, [("y", y0), ("y", y1), ("z", z0), ("z", z1)])
        paint(part, m["case"], B.view("art", lambda co: (side * (co.y - middle), co.z - z0)),
              lambda c, n, kind: n.x * side > 0.9 and y0 < c.y < y1 and z0 < c.z < z1)
        B.plain(part, m["case"], "inside", lambda c, n, kind: n.x * side < -0.9)
    return parts


def body(m):
    """What closes the cabinet: the lid, the back, and the front with its coin door."""
    back = B.between(m, "back", L.BACK, "dark", 90.0)
    paint(back, m["case"], B.view("back", lambda co: (-co.x, co.z)), lambda c, n, kind: n.y > 0.9)
    y = L.BOX["front"]
    face = diced(box("front", -L.INNER, L.INNER, y, y + 8.0, 4.0, L.BOX["high"], m["case"]), 75.0, "xz")
    B.plain(face, m["case"], "dark")
    paint(face, m["case"], B.view("front", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    door = B.door(m, "front")
    B.plain(door[0], m["gloss"], "frame", lambda c, n, kind: n.y > -0.9)       # its edge in its own grey: a black line there would break into dots in the grid
    return [B.between(m, "lid", L.LID, "lip", 90.0), back, face] + door


def shelf(m, name, path, back, low, high):
    """A board whose front edge follows the sign's three faces: path, its places (x, y) from left to right."""
    plan = path + [(path[-1][0], back), (path[0][0], back)]
    part = bevelled(solid(name, [[(x, y, z) for x, y in plan] for z in (low, high)], m["case"]), 2.5)
    return smoothed(B.plain(part, m["case"], "lip"), 30.0)


def sign_frame(m):
    """The black shelf under the sign and the cap over it, and the board that runs back from the shelf to the scores."""
    (foot, top), (end_foot, end_top), half = L.SIGN["mid"], L.SIGN["end"], L.SIGN["half"]
    under, over = L.SIGN["lip"]

    def path(mid, end, out):
        return [(-L.INNER, end - out), (-half, mid - out), (half, mid - out), (L.INNER, end - out)]
    return [shelf(m, "shelf", path(foot[0], end_foot[0], 5.0), 330.0, end_foot[1] - under, end_foot[1] + 4.0), shelf(m, "cap", path(top[0], end_top[0], 5.0), 372.0, end_top[1] + 4.0, end_top[1] + 4.0 + over),
            B.sheet(m, "soffit", ((531.0, 1543.0), (322.0, 1628.0)), L.INNER, colour="inside")]


def sign(m):
    """The sign's three lit faces, one picture across them."""
    (foot, top), (end_foot, end_top), half = L.SIGN["mid"], L.SIGN["end"], L.SIGN["half"]
    long = L.VIEWS["sign"][3]

    def place(co):
        out = max(0.0, abs(co.x) - half) / (L.INNER - half)
        low, high = (a[1] + (b[1] - a[1]) * out for a, b in ((foot, end_foot), (top, end_top)))
        return (min(half, abs(co.x)) + out * L.WING) * (1 if co.x > 0 else -1), (co.z - low) / (high - low) * long
    parts = []
    for xs, ends in (((-L.INNER, -half), (1, 0)), ((-half, half), (0, 0)), ((half, L.INNER), (0, 1))):
        quad = [(x, *(end_foot if e else foot)) for x, e in zip(xs, ends)] + [(x, *(end_top if e else top)) for x, e in zip(reversed(xs), reversed(ends))]
        part = solid("sign", [[(x, y + 6.0, z) for x, y, z in quad], quad], m["lit"])
        parts.append(paint_face(B.plain(part, m["lit"], "lip"), m["lit"], B.view("sign", place)))
    return parts


def paint_face(part, mat, uv):
    """Paints the faces of a part that look forward."""
    paint(part, mat, uv, lambda c, n, kind: n.y < -0.3)
    return part


def panel(m):
    """The control panel: its front, its flat part and its back turned up, the overlay going on over all three."""
    edge = L.CURVE[0][1]
    outline = [(L.FRONT, L.FOOT)] + L.CURVE + [(L.CURVE[-1][0], L.FOOT)]
    part = B.between(m, "panel", outline, "dark", 75.0, "gloss")
    paint(part, m["gloss"], B.view("panel", lambda co: (co.x, L.along(co.y))), lambda c, n, kind: n.z > 0.3)
    paint(part, m["gloss"], B.view("panel", lambda co: (co.x, co.z - edge)), lambda c, n, kind: n.y < -0.9)
    return smoothed(part, 30.0)


def scores(m):
    """The black panel between the sign and the screen, its words, windows and grilles printed on it."""
    part = B.sheet(m, "scores", L.SCORES, L.INNER, "lit")
    paint(part, m["lit"], B.view("scores", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    return part


def figures(m):
    """The red figures of the score panel: those at rest, and those that come up, each its own part, a little in front of the one it covers."""
    def lit(key):
        window, _ = L.FIGURES[key]
        x0, x1, z0, z1 = L.WINDOWS[window]
        a0, a1, v0, v1 = L.strip(key)
        half, high = (x1 - x0) / 2, (z1 - z0) / 2
        ring = [(-half, 0.0, -high), (half, 0.0, -high), (half, 0.0, high), (-half, 0.0, high)]
        part = solid(key, [[(x, 0.3, z) for x, _, z in ring], ring], m["lit"])
        paint(part, m["lit"], B.view("leds", lambda co: (a0 + (co.x + half) / (2 * half) * (a1 - a0), v0 + (co.z + high) / (2 * high) * (v1 - v0))), lambda c, n, kind: True)
        front = L.SCORES[0][0] - 0.8 - 0.5 * list(L.FIGURES).index(key)
        return part, Vector(((x0 + x1) / 2, front, (z0 + z1) / 2))
    rest = []
    for key in L.AT_REST:
        part, where = lit(key)
        part.data.transform(Matrix.Translation(where))
        rest.append(part)
    return rest, {key: lit(key) for key in L.SHOWN}


def timeline(f):
    """The clip at frame f: the coin, START, the stick and SWORD, which the lamplighter on the screen answers, and the figures on the score panel."""
    across, towards = L.stick(f)
    taps = dict(start=L.START, sword=L.SWORD)
    poses = {name: Pose(**B.press(5.0 * pressed(f, [(at, at + 4)]))) for name, at in taps.items()}
    poses.update({name: Pose() for name in ("sword2", "start2")})
    poses.update({key: Pose(scale=1.0 if a <= f < b else HIDDEN) for key, (a, b) in L.SHOWN.items()})
    return dict(poses, stick=Pose(roll=14.0 * across, pitch=14.0 * towards), coin=dropped(f, L.COIN_SHOWN, L.COIN_IN, -64.0, 0.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"daphne_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    solids = sides(m) + body(m) + sign_frame(m) + [panel(m), B.fixed(m, BUTTONS), scores(m), B.glass(m, None, L.opening(), 20.0, "lit")]
    rest, changing = figures(m)
    lights = sign(m) + rest + [B.tube_on(m, L.SURROUND)]
    shade(solids, solids + lights, reach=240.0, strength=0.5, rays=56, ground=0.0)
    parts = dict(B.moving(m, "red", BUTTONS), **changing)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    whole = join(solids + lights, "daphne")
    for name in ("lit", "video"):
        alight(whole, name, TILT_PITCH)
    for key in changing:
        alight(parts[key][0], "lit", TILT_PITCH)
    finish("daphne", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "Daphne", shaded=True)


if __name__ == "__main__":
    main()
