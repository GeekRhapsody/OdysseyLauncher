"""The console theme's Model 3 card (godot/themes/console/models/systems/model3.glb): Sega's Blast City cabinet running the board.

model3_layout.py has the cabinet's measurements and the clip's timing, model3_print.py draws the printing, and arcade_kit.py and its two
companions have what the arcade cabinets share. The body is a stack of plans from the floor up, its front recessed between the sides' rounded edges
(the doors, the monitor's black front, the billboard), its sides leaning in over the monitor; on it are the rounded cover behind, the control
panel, the speakers' grilles and the side art, which is thin sheets cut round like the real stickers.

The tube is the material `video`: while the card is focused the launcher plays videos/model3.mp4 there, drawn by model3_video.py, starting it again
each time the clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the 1P stick,
its first three buttons, 1P START and the coin. The `focused` clip (12 s, looping): a coin drops into the slot, START is pressed, and the fight
on the screen follows the stick and the buttons; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/model3_print.py artifacts/made-up-games artifacts/model3
    blender -b --factory-startup --python tools/console-models/model3.py -- artifacts/model3 godot/themes/console/models/systems/model3.glb
    blender -b --factory-startup --python tools/console-models/model3_game.py -- artifacts/made-up-games artifacts/model3/play
    python tools/console-models/model3_video.py artifacts/made-up-games artifacts/model3/play godot/themes/console/videos/model3.mp4
"""

import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model3_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import Parts, alight, bevelled, diced, dropped, mesh, smoothed, trimmed  # noqa: E402
from card import finish  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import boolean, box, join, material, prism_x  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -36.0      # degrees about the vertical: the cabinet's right side comes towards the viewer
TILT_PITCH = 13.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.55, metal=0.45, gloss=0.35, lit=0.9, video=0.6)     # the lit parts catch no reflection of the launcher's sky
P = Parts(L)


def up_slope(slope):
    """Where a corner is on a slope: across, and up it from its foot."""
    (y0, z0), _ = slope
    a = math.radians(L.lean(slope))
    return lambda co: (co.x, (co.y - y0) * math.sin(a) + (co.z - z0) * math.cos(a))


def mirrored(half):
    """A plan's ring from its right half, which runs from the front round to the back."""
    return half + [(-x, y) for x, y in reversed(half)]


# ---- The set ---------------------------------------------------------------------------------------------------------------

def body(m):
    """The cabinet's body, and the hole in the monitor's front, whose sides run in to the tube."""
    shell = solid("body", [[(x, y, z) for x, y in mirrored(L.half_plan(z))] for z in L.STATIONS], m["case"])
    hole, inner = L.OPENING, L.SCREEN["tube"]
    rings = []
    for out in (30.0, -60.0):
        t = -out / hole["deep"]
        x = hole["x"] + (inner[0] / 2 + 2.0 - hole["x"]) * t
        low, high = (edge + (L.SCREEN["s"] + side * (inner[1] / 2 + 2.0) - edge) * t for edge, side in zip(hole["s"], (-1, 1)))
        rings.append([(a, *L.up(L.MONITOR, s, out)) for a, s in ((-x, low), (x, low), (x, high), (-x, high))])
    boolean(shell, solid("opening", rings, material("cut", "#FFFFFF", 0.9)))
    diced(shell, 66.0, "x")
    P.plain(shell, m["case"], "white", lambda c, n, kind: kind == "case")
    P.plain(shell, m["case"], "side", lambda c, n, kind: kind == "case" and abs(n.x) > 0.8)        # the launcher's light falls full on the sides
    trimmed(P.plain(shell, m["case"], "well", lambda c, n, kind: kind == "cut"))

    def face(z0, z1):
        return lambda c, n, kind: n.y < -0.5 and z0 < c.z < z1 and abs(c.x) < L.face_half(c.z) - 2.0 and kind == "case"
    (_, z0), (_, z1) = L.MONITOR
    paint(shell, m["gloss"], P.view("monitor", up_slope(L.MONITOR)), lambda c, n, kind: face(z0, z1)(c, n, kind) and abs(n.z) > 0.1)
    paint(shell, m["case"], P.view("doors", lambda co: (co.x, co.z)), face(0.0, 600.0))
    paint(shell, m["case"], P.view("back", lambda co: (co.x, co.z)), lambda c, n, kind: n.y > 0.5 and c.z > L.BACK[2][1])
    return shell


def rear(m):
    """The cover behind, with its two handles and its openings printed."""
    cover = solid("rear", [[(x, y, z) for x, y in mirrored(L.rear_half(z))] for z in L.REAR_STATIONS], m["case"])
    diced(cover, 80.0, "xy")
    P.plain(cover, m["case"], "white")
    P.plain(cover, m["case"], "side", lambda c, n, kind: abs(n.x) > 0.6)
    paint(cover, m["case"], P.view("back", lambda co: (co.x, co.z)), lambda c, n, kind: n.y > 0.5)
    return cover


def side_x(y, z):
    """How far out a side's surface is at (y, z)."""
    half = L.half_plan(z)
    (nose, front), (wide, crease) = half[3], half[4]
    return nose + (wide - nose) * min(1.0, max(0.0, (y - front) / (crease - front)))


def side_art(m):
    """The stickers on the sides: the name with its flame, and the little flame in front of it."""
    parts = []
    for side, sign in (("right", 1), ("left", -1)):
        (y0, z0), (dy, dz), (ny, nz) = L.art_frame(side)

        def at(co):
            return ((co.y - y0) * dy + (co.z - z0) * dz, (co.y - y0) * ny + (co.z - z0) * nz)
        flame = L.turned(L.FLAME, side)
        for outline in (L.LETTERS_FOOT + ([(-4.0, 46.0)] if side == "right" else []) + flame + ([(766.0, 46.0)] if side == "left" else []), L.turned(L.SWOOSH, side)):
            points = [(y0 + u * dy + v * ny, z0 + u * dz + v * nz) for u, v in outline]
            corners = [(sign * (side_x(y, z) + 1.2), y, z) for y, z in points]
            sheet = mesh("sticker", corners, [list(range(len(corners)))], [m["case"]])
            if sheet.data.polygons[0].normal.x * sign < 0:
                sheet.data.flip_normals()
            paint(sheet, m["case"], P.view(f"art_{side}", at), lambda c, n, kind: True)
            parts.append(sheet)
    return parts


def front_parts(m):
    """The speakers' grilles on the front's slanting edges, the kick plate, the doors' locks and the feet."""
    parts = []
    for side in (-1, 1):
        rings = []
        for out in (-3.0, 1.5):
            ring = []
            for x, z in L.SPEAKER:
                (x0, y0), (x1, y1) = L.half_plan(z)[:2]
                n = math.hypot(x1 - x0, y1 - y0)
                ring.append((side * (x - out * (y0 - y1) / n), y0 + (y1 - y0) * (x - x0) / (x1 - x0) - out * (x1 - x0) / n, z))
            rings.append(ring)
        parts.append(P.plain(solid("speaker", rings, m["case"]), m["case"], "grille"))
    kick = prism_x("kick", L.KICK["outline"], -L.KICK["x"], L.KICK["x"], m["metal"])
    parts.append(P.plain(diced(kick, 80.0, "x"), m["metal"], "kick"))
    (x, z), wide, high = L.LABEL, L.VIEWS["label"][1], L.VIEWS["label"][3]
    foot, top = (L.along(L.FACE, a) for a in (z, z + high))
    label = solid("label", [[(x, foot - out, z), (x + wide, foot - out, z), (x + wide, top - out, z + high), (x, top - out, z + high)] for out in (-1.0, 1.0)], m["case"])
    P.plain(label, m["case"], "white")
    paint(label, m["case"], P.view("label", lambda co: (co.x - x, co.z - z)), lambda c, n, kind: n.y < -0.5)
    parts.append(label)
    face = Matrix.Rotation(math.radians(90.0), 4, "X")
    parts += [P.rod("lock", (x, L.DOOR, z), 8.5, 6.0, m["metal"], "steel", face) for x, z in L.LOCKS]
    parts += [P.rod("foot", (side * x, y, 0.5), 13.0, 22.0, m["case"], "rubber", n=12) for x, y in L.FEET for side in (-1, 1)]
    return parts


def control_panel(m):
    """The control panel: its tray on the steel box under it, the coin plate, and the fixed stick and buttons."""
    shell = solid("panel", [[(x, y, z) for x, y in L.panel_outline(inset)] for z, inset in L.PANEL_RINGS], m["case"])
    diced(shell, 60.0, "xy")
    P.plain(shell, m["case"], "white")
    P.plain(shell, m["case"], "box", lambda c, n, kind: c.z < L.PANEL_RINGS[1][0] + 0.3)
    above = P.view("panel", lambda co: (co.x, co.y))
    paint(shell, m["case"], above, lambda c, n, kind: n.z > 0.95)
    x0, x1, y0, y1 = L.COIN["plate"]
    plate = bevelled(box("plate", x0, x1, y0, y1, L.TOP - 2.0, L.TOP + L.COIN["high"], m["metal"]), 1.5)
    P.plain(plate, m["metal"], "steel")
    paint(plate, m["metal"], above, lambda c, n, kind: n.z > 0.95)
    parts = [smoothed(shell), plate]
    for who, colour in (("p1", "green"), ("p2", "pink")):
        parts.append(P.rod("washer", (*L.STICKS[who], L.TOP), L.STICKS["washer"], 3.0, m["case"], "rubber", n=24))
        parts += [P.rim(m, x, y, L.BUTTONS["rim"], colour + "rim") for x, y in L.BUTTONS[who]]
        parts += [P.cap(m, x, y, L.BUTTONS["cap"], colour) for x, y in L.BUTTONS[who][3 if who == "p1" else 0:]]
    parts += [P.rim(m, x, y, L.BUTTONS["start_rim"], "yellowrim") for x, y in L.BUTTONS["start"]]
    parts.append(P.cap(m, *L.BUTTONS["start"][1], L.BUTTONS["start_cap"], "yellow"))
    lever = P.stick(m, "pink")
    lever.data.transform(Matrix.Translation((*L.STICKS["p2"], L.TOP - L.STICKS["pivot"])))
    return parts + [lever]


def billboard(m):
    """The billboard over the monitor, with the cabinet's name under its card: a tube behind them lights both."""
    steps = [348.0 * k / 8 for k in range(9)]

    def sheet(out, inset):
        side = [(L.board_half(s) - 1.5 - inset, min(348.0 - inset, max(inset, s))) for s in steps]
        return [(x, *L.up(L.BOARD, s, out)) for x, s in side + [(-x, s) for x, s in reversed(side)]]
    board = solid("billboard", [sheet(-3.0, 0.0), sheet(5.0, 0.0), sheet(8.0, 4.0)], m["lit"])
    paint(board, m["lit"], P.view("billboard", up_slope(L.BOARD)), lambda c, n, kind: True)
    return board


# ---- The moving parts, and the clip ----------------------------------------------------------------------------------------

def moving(m):
    """The 1P stick, its first three buttons, 1P START and the coin: each with the place it moves from."""
    parts = {"stick": (P.stick(m, "green"), (*L.STICKS["p1"], L.TOP - L.STICKS["pivot"]))}
    spots = dict(zip(("punch", "kick", "guard"), L.BUTTONS["p1"]), start=L.BUTTONS["start"][0])
    for name, (x, y) in spots.items():
        button = P.cap(m, 0.0, 0.0, L.BUTTONS["start_cap" if name == "start" else "cap"], "yellow" if name == "start" else "green")
        button.data.transform(Matrix.Translation((0.0, 0.0, -L.TOP)))
        parts[name] = (button, (x, y, L.TOP))
    parts["coin"] = (P.coin(m), (*L.COIN["at"], L.TOP - L.COIN["money"] / 2 - 3.0))
    for name, (part, _) in parts.items():
        part.name = name
    return parts


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and buttons the fighter on the screen answers."""
    across, towards = L.stick(f)
    return dict(stick=Pose(roll=14.0 * across, pitch=11.0 * towards),
                coin=dropped(f, L.COIN_SHOWN, L.COIN_IN, 0.0, 74.0),
                start=Pose(z=-4.0 * pressed(f, [(L.START, L.START + 3)])),
                punch=Pose(z=-4.0 * pressed(f, [(k, k + 3) for k in L.PUNCHES])),
                kick=Pose(z=-4.0 * pressed(f, [(k, k + 3) for k in L.KICKS])),
                guard=Pose(z=-4.0 * pressed(f, [L.GUARD])))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"model3_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    solids = [smoothed(part, 30.0) for part in (body(m), rear(m))] + control_panel(m) + front_parts(m)
    tube = Matrix.Translation((0.0, *L.up(L.MONITOR, L.SCREEN["s"], -L.SCREEN["depth"]))) @ Matrix.Rotation(math.radians(-L.lean(L.MONITOR)), 4, "X")
    lights = [smoothed(billboard(m)), P.tube(m, tube)]
    art = side_art(m)
    shade(solids + art, solids + lights, reach=260.0, strength=0.55, rays=56, ground=0.0)
    parts = moving(m)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    whole = join(solids + art + lights, "model3")
    alight(whole, "lit", L.lean(L.MONITOR) + 12.0)
    finish("model3", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "Model 3", shaded=True)


if __name__ == "__main__":
    main()
