"""The console theme's CPS-3 card (godot/themes/console/models/systems/cps3.glb): Capcom's Impress cabinet running the board, as on the cabinet's flyer.

cps3_layout.py has the cabinet's measurements and the clip's timing, cps3_print.py draws the printing, arcade_kit.py and its two companions have what
the arcade cabinets share, and big_blue.py the controls' leaning frame. The body is a stack of plans from the floor up: a flat front with its doors, then
the monitor's black front lying back between two round rails, and the cover bulging behind; on it are the head with its two speakers and the lit sign
between them, the card on top, which leans out over the player, the control panel and the sides' stripes.

The tube is the material `video`: while the card is focused the launcher plays videos/cps3.mp4 there, drawn by cps3_video.py, starting it again each
time the clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the 1P stick, its
first three buttons, 1P START and the coin. The `focused` clip (12 s, looping): a coin drops into the slot, START is pressed, and the swordswoman on
the screen follows the stick and the buttons; then the title is back.

Six materials (case, metal, gloss, dull, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/cps3_print.py artifacts/made-up-games artifacts/console-paintings artifacts/cps3
    blender -b --factory-startup --python tools/console-models/cps3.py -- artifacts/cps3 godot/themes/console/models/systems/cps3.glb
    python tools/console-models/cps3_video.py artifacts/made-up-games artifacts/console-paintings godot/themes/console/videos/cps3.mp4
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps3_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import alight, bevelled, diced, dropped, mesh, smoothed, trimmed  # noqa: E402
from big_blue import Cabinet, up_slope  # noqa: E402
from card import finish  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import boolean, box, join, material, prism_x  # noqa: E402
from model3_layout import along, lean, up  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -33.0      # degrees about the vertical: the cabinet's right side comes towards the viewer
TILT_PITCH = 14.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.5, metal=0.45, gloss=0.35, dull=0.9, lit=0.9, video=0.6)     # the lit sign catches no reflection of the launcher's sky
P = Cabinet(L)
FACING = Matrix.Rotation(math.radians(90.0), 4, "X")         # a part that stood up, turned to face the player


# ---- The set ---------------------------------------------------------------------------------------------------------------

def body(m):
    """The cabinet's body, and the hole in the monitor's front, whose sides run in to the tube."""
    shell = solid("body", [[(x, y, z) for x, y in half + [(-x, y) for x, y in reversed(half)]] for z, half in ((z, L.half_plan(z)) for z in L.STATIONS)], m["case"])
    hole, tube = L.OPENING, L.SCREEN["tube"]
    rings = []
    for out in (30.0, -50.0):
        t = -out / hole["deep"]
        x = hole["x"] + (tube[0] / 2 + 1.0 - hole["x"]) * t
        low, high = (edge + (L.SCREEN["s"] + side * (tube[1] / 2 + 1.0) - edge) * t for edge, side in zip(hole["s"], (-1, 1)))
        rings.append([(a, *up(L.MONITOR, s, out)) for a, s in ((-x, low), (x, low), (x, high), (-x, high))])
    boolean(shell, solid("opening", rings, material("cut", "#FFFFFF", 0.9)))
    diced(shell, 70.0, "x")
    P.plain(shell, m["case"], "white", lambda c, n, kind: kind == "case")
    P.plain(shell, m["case"], "flank", lambda c, n, kind: kind == "case" and abs(n.x) > 0.8)        # the launcher's light falls full on the sides
    trimmed(P.plain(shell, m["dull"], "ledge", lambda c, n, kind: kind == "cut"))

    def face(z0, z1):
        return lambda c, n, kind: n.y < -0.5 and z0 < c.z < z1 and abs(c.x) < L.half_plan(c.z)[0][0] - 2.0 and kind == "case"
    paint(shell, m["gloss"], P.view("monitor", up_slope(L.MONITOR)), face(L.MONITOR[0][1], L.MONITOR[1][1]))
    paint(shell, m["case"], P.view("doors", lambda co: (co.x, co.z)), face(0.0, 640.0))
    paint(shell, m["case"], P.view("back", lambda co: (-co.x, co.z)), lambda c, n, kind: n.y > 0.5)
    b = L.BASE
    return [smoothed(shell, 32.0), P.plain(box("base", -b["x"], b["x"], *b["y"], *b["z"], m["case"]), m["case"], "black")]


def head(m):
    """The head between the shoulders: the speakers, the block the sign is on, and the maker's oval under it."""
    h = L.HEAD
    shell = bevelled(diced(prism_x("head", h["side"], -h["x"], h["x"], m["case"]), 75.0, "x"), 4.0, 2)
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.0, 0.0, L.MONITOR[1][1]), plane_no=(0.0, 0.0, -1.0), dist=0.01, clear_outer=True)
    bm.to_mesh(shell.data)
    bm.free()
    smoothed(shell, 32.0)
    P.plain(shell, m["case"], "white")
    P.plain(shell, m["case"], "flank", lambda c, n, kind: abs(n.x) > 0.8)
    parts = [shell, smoothed(P.plain(bevelled(prism_x("nose", L.NOSE["side"], -L.NOSE["x"], L.NOSE["x"], m["case"]), 2.5), m["case"], "white"), 32.0)]
    s = L.SPEAKERS
    (x0, x1), (s0, s1) = s["x"], s["s"]
    corner = [(x0 + 20.0 - 20.0 * math.sin(a), s1 - 20.0 + 20.0 * math.cos(a)) for a in (math.radians(22.5 * k) for k in range(5))]
    for side in (-1, 1):
        rings = [[(side * x, *up(s["slope"], v, out)) for x, v in [(x0, s0), (x1, s0), (x1, s1)] + corner] for out in (-3.0, s["out"])]
        grille = P.plain(solid("speaker", rings, m["gloss"]), m["gloss"], "black")
        paint(grille, m["gloss"], P.view("speaker", lambda co: (abs(co.x), up_slope(s["slope"])(co)[1])), lambda c, n, kind: n.y < -0.5)
        parts.append(grille)
    x, z, a, b = L.MARK
    oval = [(x + a * math.cos(k), along(h["side"], z + b * math.sin(k)) - 1.2, z + b * math.sin(k)) for k in (math.radians(-15 * i) for i in range(24))]
    parts.append(facing(mesh("mark", oval, [list(range(24))], [m["gloss"]]), "y", -1))
    paint(parts[-1], m["gloss"], P.view("mark", lambda co: ((co.x - x) * 34.0 / a, (co.z - z) * 16.0 / b)), lambda c, n, kind: True)
    return parts


def facing(sheet, axis, way):
    """A one-faced sheet, turned over if its face looks the wrong way along an axis."""
    if getattr(sheet.data.polygons[0].normal, axis) * way < 0:
        sheet.data.flip_normals()
    return sheet


def card(m):
    """The card on top, in its clear holder, leaning out over the player."""
    c = L.CARD
    (foot, top), high, r = c["half"], c["high"], 26.0
    right = [(foot, 0.0)] + [(top - r + r * math.cos(a), high - r + r * math.sin(a)) for a in (math.radians(22.5 * k) for k in range(5))]
    outline = right + [(-x, v) for x, v in reversed(right)]
    plate = solid("card", [[(x, y, v) for x, v in outline] for y in (0.0, c["thick"])], m["case"])
    P.plain(diced(plate, 90.0, "xz"), m["case"], "white")
    paint(plate, m["case"], P.view("card", lambda co: (co.x, co.z)), lambda f, n, kind: n.y < -0.5)
    plate.data.transform(Matrix.Translation((0.0, *c["foot"])) @ Matrix.Rotation(math.radians(-c["lean"]), 4, "X"))
    return plate


def stripes(m):
    """The stripe up each side with the cabinet's name on it: a thin sheet cut round it, as the real sticker is."""
    (y0, z0), (y1, z1) = L.STRIPE
    long = math.dist(*L.STRIPE)
    dy, dz = (y1 - y0) / long, (z1 - z0) / long
    parts = []
    for side, region in ((1, "stripe_right"), (-1, "stripe_left")):
        steps = [long * k / 24 for k in range(25)]
        rows = []
        for u in steps:
            wide = 1 if L.WORD[0] - 14 < u < L.WORD[1] + 14 else 0
            bow = 4 * L.BOW * (u / long) * (1 - u / long)
            rows.append([(u, bow - (19.0 if wide else 11.0)), (u, bow + (27.0 if wide else 11.0))])
        corners = [(side * (L.SIDE + 0.9), y0 + u * dy - v * dz, z0 + u * dz + v * dy) for row in rows for u, v in row]
        sheet = mesh("stripe", corners, [[2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1] for k in range(24)], [m["case"]])
        facing(sheet, "x", side)

        def at(co):
            u, v = (co.y - y0) * dy + (co.z - z0) * dz, -(co.y - y0) * dz + (co.z - z0) * dy
            return (u, v) if side > 0 else (long - u, v)
        paint(sheet, m["case"], P.view(region, at), lambda c, n, kind: True)
        parts.append(sheet)
    y, z, a, b = L.OVAL
    oval = facing(mesh("oval", [(L.SIDE + 0.9, y + a * math.cos(k), z + b * math.sin(k)) for k in (math.radians(15 * i) for i in range(24))], [list(range(24))], [m["gloss"]]), "x", 1)
    paint(oval, m["gloss"], P.view("mark", lambda co: (co.y - y, co.z - z)), lambda c, n, kind: True)
    return parts + [oval]


def control_panel(m):
    """The control panel on its lean, the coin plate, and the controls the clip doesn't move."""
    shell = solid("panel", [[(x, y, z) for x, y in L.panel_outline(inset)] for z, inset in L.PANEL_RINGS], m["case"])
    P.plain(diced(shell, 60.0, "xy"), m["case"], "white")
    above = P.view("panel", lambda co: (co.x, co.y))
    paint(shell, m["case"], above, lambda c, n, kind: n.z > 0.95)
    x0, x1, y0, y1 = L.COIN["plate"]
    plate = P.plain(bevelled(box("plate", x0, x1, y0, y1, -2.0, L.COIN["high"], m["metal"]), 1.2), m["metal"], "black")
    (x, y), (wide, far) = L.COIN["at"], L.COIN["slot"]
    gap = P.plain(box("gap", x - wide / 2, x + wide / 2, y - far / 2, y + far / 2, 0.0, L.COIN["high"] + 0.4, m["metal"]), m["metal"], "steel")
    flat, b = [smoothed(shell, 40.0), plate, gap], L.BUTTONS
    for who, colour in (("p1", "green"), ("p2", "yellow")):
        flat.append(P.rod("washer", (*L.STICKS[who], 0.0), L.STICKS["washer"], 3.0, m["gloss"], "rubber", n=24))
        flat += [P.rim(m, x, y, b["rim"], colour + "rim") for x, y in b[who]]
        flat += [P.cap(m, x, y, b["cap"], colour) for x, y in b[who][3 if who == "p1" else 0:]]
    flat += [P.rim(m, x, y, b["start_rim"], "pinkrim") for x, y in b["start"] + [L.REJECT]]
    flat += [P.cap(m, x, y, b["start_cap"], "pink") for x, y in (b["start"][1], L.REJECT)]
    for part in flat:
        part.data.transform(P.leant())
    lever = P.stick(m, "yellow")
    lever.data.transform(P.leant(*L.STICKS["p2"], -L.STICKS["pivot"]))
    face = [P.rod("lock", (x, L.DOOR, z), 9.0, 6.0, m["metal"], "steel", FACING) for x, z in L.LOCKS]
    return flat + [lever] + face


# ---- The moving parts, and the clip ----------------------------------------------------------------------------------------

def moving(m):
    """The 1P stick, its first three buttons, 1P START and the coin: each with the place it moves from."""
    lean_back = Matrix.Rotation(L.SLOPE, 4, "X")
    lever = P.stick(m, "green")
    lever.data.transform(lean_back)
    parts = {"stick": (lever, P.leant(*L.STICKS["p1"], -L.STICKS["pivot"]).translation)}
    spots = dict(zip(("slash", "rise", "spin"), L.BUTTONS["p1"]), start=L.BUTTONS["start"][0])
    for name, spot in spots.items():
        button = P.cap(m, 0.0, 0.0, L.BUTTONS["start_cap" if name == "start" else "cap"], "pink" if name == "start" else "green")
        button.data.transform(lean_back)
        parts[name] = (button, P.leant(*spot).translation)
    parts["coin"] = (P.coin(m), P.leant(*L.COIN["at"], -L.COIN["money"] / 2 - 3.0).translation)
    for name, (part, _) in parts.items():
        part.name = name
    return parts


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and buttons the swordswoman on the screen answers."""
    across, towards = L.stick(f)
    taps = dict(start=[L.START], slash=L.SLASHES, rise=L.RISES, spin=L.SPINS)
    poses = {name: Pose(**P.press(4.0 * pressed(f, [(k, k + 3) for k in at]))) for name, at in taps.items()}
    return dict(poses, stick=Pose(roll=14.0 * across, pitch=11.0 * towards), coin=dropped(f, L.COIN_SHOWN, L.COIN_IN, 0.0, 74.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"cps3_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    solids = body(m) + head(m) + [card(m)] + control_panel(m)
    art = stripes(m)
    tube = Matrix.Translation((0.0, *up(L.MONITOR, L.SCREEN["s"], -L.SCREEN["depth"]))) @ Matrix.Rotation(math.radians(-lean(L.MONITOR)), 4, "X")
    lights = [P.sheet(m, "sign", L.SIGN, 95.0, "lit", "sign", "white", 2.5), P.tube(m, tube)]
    shade(solids + art, solids + lights, reach=260.0, strength=0.55, rays=56, ground=0.0)
    parts = moving(m)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    whole = join(solids + art + lights, "cps3")
    alight(whole, "lit", lean(L.MONITOR) + 12.0)
    finish("cps3", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "CPS-3", shaded=True)


if __name__ == "__main__":
    main()
