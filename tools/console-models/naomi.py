"""The console theme's NAOMI, NAOMI 2 and NAOMI GD-ROM cards (godot/themes/console/models/systems/naomi.glb, naomi2.glb, naomigd.glb): Sega's
NAOMI Universal Cabinet running each.

naomi_layout.py has the cabinet's measurements and the clip's timing, naomi_print.py draws the printing. Two leaning rails (each with its white
leg inside it) hold the monitor's housing, the control panel and its brackets; behind them are the monitor's dark cover and, on the floor, the
white box with the board and the coins; the billboard stands on top, over the lamp. The three cards differ in the billboard, the instruction card
and the start-up on the screen, as the real cabinets did.

The tube is the material `video`: while the card is focused the launcher plays the theme's video for it there (videos/<kind>.mp4, drawn by
naomi_video.py), starting it again each time the clip loops (A6 Card videos); otherwise it shows its own texture, the board's start-up.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, where the coins go in, then the model spec's fit) holding the
set, and in it the 1P stick, its first two buttons, 1P START and the coin. The `focused` clip (12 s, looping): the title comes up, a coin drops
into the coin guide, START is pressed, and the game plays to the stick and the buttons; then the start-up is back.

Five materials (case, rail, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/naomi_print.py naomi artifacts/made-up-games artifacts/naomi
    blender -b --factory-startup --python tools/console-models/naomi.py -- artifacts/naomi naomi godot/themes/console/models/systems/naomi.glb
    blender -b --factory-startup --python tools/console-models/naomi_game.py -- artifacts/made-up-games artifacts/naomi/play
    python tools/console-models/naomi_video.py naomi artifacts/made-up-games artifacts/naomi/play godot/themes/console/videos/naomi.mp4

and the same, but for the game's frames, with naomi2 and naomigd.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naomi_layout as L  # noqa: E402
from amiga import curved, paint, solid  # noqa: E402
from card import finish  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, material, prism_x  # noqa: E402
from relief import lathe, shade  # noqa: E402

TILT_YAW = -27.0      # degrees about the vertical: the cabinet's right side comes towards the viewer
TILT_PITCH = 15.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.6, rail=0.45, gloss=0.35, lit=0.9, video=0.6)     # the lit parts catch no reflection of the launcher's sky
SLOPE_TURN = Matrix.Rotation(math.radians(-L.slope_angle()), 4, "X")


# ---- Painting --------------------------------------------------------------------------------------------------------------

def trimmed(obj):
    """Takes off the materials a part no longer wears: a cut's own, once it has been painted over."""
    used = {poly.material_index for poly in obj.data.polygons}
    for k in reversed(range(len(obj.data.materials))):
        if k not in used:
            obj.data.materials.pop(index=k)
    return obj


def view(region, place):
    """UVs for a face drawn in a region: place(corner) gives its (across, up) in the region's millimetres."""
    rx, ry, rw, rh = L.REGIONS[region]
    x0, x1, v0, v1 = L.VIEWS[region]

    def uv(co):
        a, v = place(co)
        a, v = min(x1, max(x0, a)), min(v1, max(v0, v))
        return ((rx + (a - x0) / (x1 - x0) * rw) / L.ATLAS, 1 - (ry + (v1 - v) / (v1 - v0) * rh) / L.ATLAS)
    return uv


def plain(obj, mat, name, keep=lambda c, n, kind: True):
    x, y = L.swatch(name)
    paint(obj, mat, lambda co: (x / L.ATLAS, 1 - y / L.ATLAS), keep)
    return obj


def smoothed(obj, angle=38.0):
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.set_sharp_from_angle(angle=math.radians(angle))
    return obj


def bevelled(obj, width, segments=1, angle=40.0):
    bevel(obj, width, segments=segments, angle=angle)
    return obj


def diced(obj, step, axes="xyz"):
    """Cuts a part's big faces every step millimetres, so that the shade baked into its corners can change across them."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for k, axis in enumerate("xyz"):
        if axis not in axes:
            continue
        low, high = (f(v.co[k] for v in bm.verts) for f in (min, max))
        count = int((high - low) // step)
        normal = Vector([float(i == k) for i in range(3)])
        for i in range(1, count + 1):
            at = normal * (low + (high - low) * i / (count + 1))
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at, plane_no=normal, dist=0.01)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def along(s, h=0.0):
    """The point (y, z) s up the monitor's slope and h out of it."""
    y, z = L.slope_point(s)
    a = math.radians(L.slope_angle())
    return (y - h * math.cos(a), z + h * math.sin(a))


def up_slope(co):
    (y0, z0), _ = L.SLOPE
    a = math.radians(L.slope_angle())
    return (co.x, (co.y - y0) * math.sin(a) + (co.z - z0) * math.cos(a))


def rod(name, at, r, high, mat, colour, turn=None, n=16):
    """A short round part, its foot at a place, standing up, or turned to face the player."""
    part = lathe(name, [(r, -1.0), (r, high * 0.8), (r * 0.86, high), (0.0, high)], mat, n)
    if turn:
        part.data.transform(turn)
    part.data.transform(Matrix.Translation(at))
    return smoothed(plain(part, mat, colour))


# ---- The set ---------------------------------------------------------------------------------------------------------------

def monitor(m):
    """The monitor's housing, its front following the slope, with the opening for the tube; the speakers under it; its dark cover behind."""
    h, s = L.HOUSING, L.SCREEN
    outline = [along(h["foot"] + (638.0 - h["foot"]) * k / 12) for k in range(13)] + h["top"] + h["back"]
    body = bevelled(prism_x("housing", outline, -h["x"], h["x"], m["case"]), 9.0, segments=2, angle=50.0)
    top = [(s["x"] * (1 - 2 * k / 12), s["s"][1] + s["arch"] * (1 - (1 - 2 * k / 12) ** 2)) for k in range(13)]
    hole = [(-s["x"], s["s"][0]), (s["x"], s["s"][0])] + top
    cut = material("cut", "#FFFFFF", 0.9)
    boolean(body, solid("opening", [[(x, *along(v, d)) for x, v in hole] for d in (-s["depth"] - 30.0, 40.0)], cut))
    diced(body, 70.0, "xz")
    plain(body, m["case"], "white", lambda c, n, kind: kind == "case")
    front = view("monitor", up_slope)
    paint(body, m["case"], front, lambda c, n, kind: kind == "case" and n.y < -0.6 and c.z < L.LAMP["z"][0] - 4)
    trimmed(plain(body, m["case"], "well", lambda c, n, kind: kind == "cut"))

    sp = L.SPEAKERS
    low, high = along(sp["s"][0], -sp["back"]), along(sp["s"][1] + 6.0, -sp["back"])
    speakers = diced(prism_x("speakers", [low, high, (high[0] + 30.0, high[1]), (low[0] + 30.0, low[1])], -h["x"] + 4.0, h["x"] - 4.0, m["case"]), 60.0, "x")
    plain(speakers, m["case"], "white")
    paint(speakers, m["case"], front, lambda c, n, kind: n.y < -0.6)

    collar = plain(bevelled(prism_x("collar", L.COLLAR["outline"], -L.COLLAR["x"], L.COLLAR["x"], m["case"]), 8.0), m["case"], "collar")
    near, far, t = L.TUB["near"], L.TUB["far"], L.TUB
    (ya, za), (yb, zb) = near
    n = math.hypot(yb - ya, zb - za)
    side = [near[0]] + far + [near[1]]
    half = [t["front"] - (t["front"] - t["back"]) * min(1.0, max(0.0, ((y - ya) * (za - zb) - (z - za) * (ya - yb)) / n / 248.0)) for y, z in side]
    tub = bevelled(solid("tub", [[(k * w, y, z) for w, (y, z) in zip(half, side)] for k in (-1, 1)], m["case"]), 16.0, segments=2)
    diced(plain(tub, m["case"], "tub"), 90.0)
    paint(tub, m["case"], view("side", lambda co: (co.y, co.z)), lambda c, n, kind: abs(n.x) > 0.9)
    return [body, speakers, collar, tub]


def tube(m):
    """The picture tube, the video's frame across it but for its outermost half pixel: the launcher repeats a texture, so a frame that ran to
    the edge would show its far side there."""
    s = L.SCREEN
    wide, high = L.SCREEN_PX
    glass = curved("tube", *s["tube"], s["bulge"], lambda a, b: ((0.5 + a * (wide - 1)) / wide, 1 - (0.5 + b * (high - 1)) / high), m["video"], 14, 10)
    glass.data.transform(Matrix.Translation((0.0, *along(sum(s["s"]) / 2, -s["depth"]))) @ SLOPE_TURN)
    return glass


def lit(m):
    """The lamp, and the billboard over it: both light up."""
    lamp = solid("lamp", [[(x, y + k * L.LAMP["lean"], L.LAMP["z"][k]) for x, y in L.LAMP["plan"]] for k in (0, 1)], m["lit"])
    paint(lamp, m["lit"], view("lamp", lambda co: (co.x, co.z)), lambda c, n, kind: True)
    b = L.BILLBOARD
    foot, top, high = b["outer"]
    (y0, z0), a = b["foot"], math.radians(b["lean"])

    def sheet(inset, back):
        w0, w1, h = foot - inset, top - inset, high - inset
        points = [(-w0, inset), (w0, inset), (w0 - (w0 - w1) * 0.5 + 6.0, h * 0.5), (w1 + 4.0, h - 22.0), (w1 - 5.0, h - 6.0), (w1 - 24.0, h)]
        points += [(-x, v) for x, v in reversed(points[2:])]
        return [(x, y0 + v * math.sin(a) + back * math.cos(a), z0 + v * math.cos(a) - back * math.sin(a)) for x, v in points]
    board = solid("billboard", [sheet(7.0, 0.0), sheet(0.0, 8.0), sheet(0.0, b["depth"] - 6.0), sheet(6.0, b["depth"])], m["case"])
    plain(board, m["case"], "white")
    front = view("billboard", lambda co: (co.x, (co.y - y0) * math.sin(a) + (co.z - z0) * math.cos(a)))
    paint(board, m["lit"], front, lambda c, n, kind: n.y < -0.9)
    return [lamp, board]


def rails(m):
    """The two silver rails with their lettering, and the white legs inside them."""
    parts = []
    n = math.hypot(1.0, L.LEAN)
    foot_y, foot_z = L.RAIL_OUTLINE[0]

    def place(co):                                             # along the rail from its foot, and back from its front edge
        return ((co.y - foot_y) * L.LEAN + (co.z - foot_z)) / n, ((co.y - foot_y) - (co.z - foot_z) * L.LEAN) / n
    for side in (-1, 1):
        x0, x1 = sorted(side * x for x in L.RAIL["x"])
        rail = diced(prism_x("rail", L.RAIL_OUTLINE, x0, x1, m["rail"]), 110.0, "z")
        plain(rail, m["rail"], "rail")
        face = (lambda co: (place(co)[0], 117.0 - place(co)[1])) if side > 0 else place
        paint(rail, m["rail"], view("rail" if side > 0 else "rail_left", face), lambda c, n, kind: side * n.x > 0.9)
        plain(rail, m["rail"], "cap", lambda c, n, kind: abs(n.x) < 0.9 and place(c)[0] < L.RAIL["cap"] - 20.0)
        x0, x1 = sorted(side * x for x in L.LEG["x"])
        leg = diced(prism_x("leg", L.LEG["outline"], x0, x1, m["case"]), 70.0, "z")
        x0, x1 = sorted(side * x for x in L.CHEEK["x"])
        (low, high), front, deep = L.CHEEK["z"], L.CHEEK["front"], L.CHEEK["deep"]
        edge = [(L.rail_front(z) + back, z) for z, back in ((low, front), (low, deep), (high, deep), (high, front))]
        cheek = plain(diced(prism_x("cheek", edge, x0, x1, m["case"]), 110.0, "z"), m["case"], "white")
        parts += [rail, plain(leg, m["case"], "white"), cheek]
    return parts


def control_panel(m):
    """The control panel: its moulding, the brackets under it, the coin plate and guide; the sticks' washers and the fixed stick and buttons."""
    shell = solid("panel", [[(x, y, z) for x, y in L.panel_outline(inset)] for z, inset in L.PANEL_RINGS], m["case"])
    diced(shell, 60.0, "xy")
    plain(shell, m["case"], "white")
    plain(shell, m["case"], "shade", lambda c, n, kind: c.z < L.PANEL_SPLIT)
    above = view("panel", lambda co: (co.x, co.y))
    paint(shell, m["case"], above, lambda c, n, kind: n.z > 0.95)
    parts = [shell]
    for x0, x1 in (L.BRACKET["left"], L.BRACKET["right"]):
        bracket = bevelled(prism_x("bracket", L.BRACKET["outline"], x0, x1, m["case"]), 7.0)
        if x0 > 0:
            h0, h1, z0, z1 = L.BRACKET["hole"]
            boolean(bracket, box("return", h0, h1, 120.0, 232.0, z0, z1, material("cut2", "#FFFFFF", 0.9)))
        plain(bracket, m["case"], "white", lambda c, n, kind: kind == "case")
        parts.append(trimmed(plain(bracket, m["case"], "well", lambda c, n, kind: kind == "cut2")))
    c = L.COIN
    plate = bevelled(solid("plate", [[(x, y, z) for x, y in c["plate"]] for z in (L.TOP - 2.0, L.TOP + c["high"])], m["case"]), 2.0)
    plain(plate, m["case"], "white")
    paint(plate, m["case"], above, lambda p, n, kind: n.z > 0.95)
    gx, gy = c["guide"]
    long, tall = c["r"]
    arch = [(gy - long * math.cos(math.pi * k / 12), L.TOP + c["high"] + tall * math.sin(math.pi * k / 12)) for k in range(13)]
    guide = bevelled(prism_x("guide", arch, gx - c["width"] / 2, gx + c["width"] / 2, m["gloss"]), 5.0, segments=2, angle=50.0)
    cut = box("slot", gx - c["slot"] / 2, gx + c["slot"] / 2, gy - long - 5.0, gy + 4.0, L.TOP + 14.0, L.TOP + 80.0, material("cut3", "#FFFFFF", 0.9))
    boolean(guide, cut)
    plain(guide, m["gloss"], "guide", lambda p, n, kind: kind == "gloss")
    trimmed(plain(guide, m["gloss"], "black", lambda p, n, kind: kind == "cut3"))
    up = L.TOP + c["high"]
    parts += [plate, smoothed(guide), rod("push", (*c["push"], up), 7.0, 5.0, m["rail"], "steel"), rod("lock", (*c["lock"], up), 9.0, 7.0, m["rail"], "steel")]
    for who in ("p1", "p2"):
        parts.append(rod("washer", (*L.STICKS[who], L.TOP), L.STICKS["washer"], 3.0, m["case"], "rubber", n=24))
        for x, y in L.BUTTONS[who]:
            parts.append(rim(m, x, y, L.BUTTONS["rim"], "redrim" if who == "p1" else "bluerim"))
        parts += [cap(m, x, y, L.BUTTONS["cap"], "red" if who == "p1" else "blue") for x, y in L.BUTTONS[who][2 if who == "p1" else 0:]]
    for x, y in L.BUTTONS["start"]:
        parts.append(rim(m, x, y, L.BUTTONS["start_rim"], "yellowrim"))
    parts.append(cap(m, *L.BUTTONS["start"][1], L.BUTTONS["start_cap"], "yellow"))
    lever = stick(m, "blue")
    lever.data.transform(Matrix.Translation((*L.STICKS["p2"], L.TOP - L.STICKS["pivot"])))
    return parts + [lever]


def rim(m, x, y, r, colour):
    ring = lathe("rim", [(r, -1.0), (r, 2.2), (r - 1.6, 3.6), (r * 0.74, 3.6), (r * 0.72, 1.0), (0.0, 1.0)], m["gloss"], 20)
    ring.data.transform(Matrix.Translation((x, y, L.TOP)))
    return smoothed(plain(ring, m["gloss"], colour))


def cap(m, x, y, r, colour):
    """A button's plunger, standing in its rim at (x, y)."""
    high = L.BUTTONS["high"]
    top = lathe("cap", [(r, 0.0), (r, high - 1.6), (r - 1.6, high), (0.0, high - 0.6)], m["gloss"], 20)
    top.data.transform(Matrix.Translation((x, y, L.TOP)))
    return smoothed(plain(top, m["gloss"], colour))


def stick(m, colour):
    """A joystick's shaft and ball, its pivot at its origin."""
    s = L.STICKS
    foot = s["pivot"]
    shaft = plain(lathe("shaft", [(s["shaft"], foot - 4.0), (s["shaft"], foot + s["high"]), (0.0, foot + s["high"])], m["gloss"], 12), m["gloss"], "rubber")
    rows = [(max(0.0, s["ball"] * math.cos(math.radians(a))), foot + s["high"] + s["ball"] * math.sin(math.radians(a))) for a in range(-75, 91, 15)]
    rows[-1] = (0.0, rows[-1][1])
    ball = plain(lathe("ball", rows, m["gloss"], 20), m["gloss"], colour)
    return join([smoothed(shaft), smoothed(ball, 60.0)], "stick")


def floor_box(m):
    """The white box behind, with its two doors, the coin chute standing on it, and what the cabinet stands on."""
    b = L.BOX
    body = diced(bevelled(prism_x("box", b["outline"], -b["x"], b["x"], m["case"]), 5.0), 70.0)
    plain(body, m["case"], "white")
    paint(body, m["case"], view("front", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.95)
    paint(body, m["case"], view("lid", lambda co: (co.x, co.y)), lambda c, n, kind: n.z > 0.9)
    paint(body, m["case"], view("flank", lambda co: (co.y, co.z)), lambda c, n, kind: abs(n.x) > 0.95)
    parts = [body]
    for side in (-1, 1):
        parts.append(rod("foot", (side * L.FEET["front"][0], L.FEET["front"][1], 1.0), 17.0, 12.0, m["case"], "rubber"))
        parts.append(rod("stem", (side * L.FEET["front"][0], L.FEET["front"][1], 10.0), 7.0, 30.0, m["rail"], "steel"))
        wheel = lathe("caster", [(0.01, -11.0), (22.0, -11.0), (24.0, -8.0), (24.0, 8.0), (22.0, 11.0), (0.0, 11.0)], m["case"], 18)
        wheel.data.transform(Matrix.Translation((side * L.FEET["back"][0], L.FEET["back"][1], 24.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
        parts.append(smoothed(plain(wheel, m["case"], "rubber")))
    y0, z0 = L.BOX["outline"][4]
    c = L.CHUTE
    line = [(y0 + 2.0 + L.LEAN * (z - z0), z) for z in c["z"]]
    chute = prism_x("chute", line + [(y + c["depth"], z) for y, z in reversed(line)], *c["x"], m["case"])
    parts.append(plain(diced(chute, 60.0, "z"), m["case"], "white"))
    return parts


def locks(m):
    """The doors' locks."""
    return [rod("lock", (x, L.BOX["outline"][0][0], z), 9.0, 6.0, m["rail"], "steel", Matrix.Rotation(math.radians(90.0), 4, "X")) for x, z in L.LOCKS]


def alight(obj, name):
    """Turns the corner normals of what's lit, as the tube's are, so that the launcher's light falls fully on it whichever way it leans."""
    mesh = obj.data
    a = math.radians(L.slope_angle() + 12.0)
    towards = Vector((0.0, -math.cos(a), math.sin(a)))
    normals = [Vector(n.vector) for n in mesh.corner_normals]
    index = [mat.name for mat in mesh.materials].index(name)
    for poly in mesh.polygons:
        if poly.material_index == index:
            for k in poly.loop_indices:
                normals[k] = towards
    mesh.normals_split_custom_set(normals)


# ---- The moving parts, and the clip ----------------------------------------------------------------------------------------

def moving(m):
    """The 1P stick, its first two buttons, 1P START and the coin: each with the place it moves from."""
    parts = {"stick": (stick(m, "red"), (*L.STICKS["p1"], L.TOP - L.STICKS["pivot"]))}
    for name, (x, y), r, colour in (("gun", L.BUTTONS["p1"][0], L.BUTTONS["cap"], "red"), ("missile", L.BUTTONS["p1"][1], L.BUTTONS["cap"], "red"),
                                    ("start", L.BUTTONS["start"][0], L.BUTTONS["start_cap"], "yellow")):
        button = cap(m, 0.0, 0.0, r, colour)
        button.data.transform(Matrix.Translation((0.0, 0.0, -L.TOP)))
        parts[name] = (button, (x, y, L.TOP))
    r = L.COIN["money"] / 2
    coin = lathe("coin", [(r - 0.01, -0.9), (r, -0.7), (r, 0.7), (r - 0.5, 0.9), (0.0, 0.9)], m["rail"], 24)
    back = lathe("coin_back", [(r - 0.01, 0.0), (0.0, 0.0)], m["rail"], 24)
    back.data.transform(Matrix.Translation((0.0, 0.0, -0.9)) @ Matrix.Rotation(math.pi, 4, "X"))
    coin = plain(join([coin, back], "coin"), m["rail"], "money")
    coin.data.transform(Matrix.Rotation(math.radians(90.0), 4, "Y"))       # on edge, as the slot takes it
    parts["coin"] = (smoothed(coin), (L.COIN["guide"][0], L.COIN["guide"][1] - 4.0, L.TOP + L.COIN["high"] + 14.0))
    for name, (part, _) in parts.items():
        part.name = name
    return parts


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and buttons the game on the screen answers."""
    across, towards = L.stick(f)
    poses = dict(stick=Pose(roll=14.0 * across, pitch=11.0 * towards), coin=Pose(scale=HIDDEN))
    (a0, a1), (b0, b1) = L.COIN_SHOWN, L.COIN_IN
    if a0 <= f <= b1:
        up = 1 - ease_in(L.phase(f, b0, b1))
        poses["coin"] = Pose(y=-30.0 * up, z=78.0 * up, scale=HIDDEN + (1 - HIDDEN) * back_out(L.phase(f, a0, a1)))
    poses["start"] = Pose(z=-4.0 * L.pressed(f, [(L.START, L.START + 3)]))
    poses["gun"] = Pose(z=-4.0 * L.pressed(f, L.GUN))
    poses["missile"] = Pose(z=-4.0 * L.pressed(f, [(k, k + 3) for k in L.MISSILES]))
    return poses


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, kind, out = os.path.abspath(args[0]), args[1], os.path.abspath(args[2])
    yaw, pitch = (float(a) for a in args[3:5]) if len(args) > 4 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed = bpy.data.images.load(os.path.join(images, f"{kind}_print.png"))
    still = bpy.data.images.load(os.path.join(images, f"{kind}_still.png"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}

    solids = [smoothed(part) for part in monitor(m) + rails(m) + floor_box(m)] + control_panel(m)
    smoothed(solids[-1])
    lights = [smoothed(part) for part in lit(m)] + [tube(m)]
    slim = locks(m)
    shade(solids + slim, solids + lights, reach=260.0, strength=0.55, rays=56, ground=0.0)
    parts = moving(m)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    whole = join(solids + slim + lights, kind)
    alight(whole, "lit")
    finish(kind, whole, parts, timeline, L.LENGTH, yaw, pitch, out, L.KINDS[kind], shaded=True)


if __name__ == "__main__":
    main()
