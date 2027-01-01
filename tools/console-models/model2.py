"""The console theme's Model 2 card (godot/themes/console/models/systems/model2.glb): Sega's twin sit-down driving cabinet, which Daytona USA came in.

model2_layout.py has the cabinet's measurements and the clip's timing, model2_print.py draws the printing, and arcade_kit.py and its two companions
have what the arcade cabinets share. The two halves are the same but for the seats' numbers and which side their outer legs are on: a housing of two
moulded orange sides with the black well, the tube and the dashboard between them, standing on bent steel tube at the back of a long black base, with
the seat on its front; between them is the coin box, and over both the lit sign. What another driving cabinet could use (pipe, seat, steering_wheel,
turned) takes its sizes as arguments or from the layout.

The two tubes are the one material `video`: while the card is focused the launcher plays videos/model2.mp4 there, drawn by model2_video.py, which has
the two screens side by side, starting it again each time the clip loops (A6 Card videos); otherwise they show their own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's left, as in Sega's own photograph, then the model spec's fit) holding the
set, and in it each seat's steering wheel, gear lever, START and coin, and seat 1's red and blue view buttons. The `focused` clip (12 s, looping): a
coin for each seat, both STARTs, and the race, in which each car on the screens follows its own wheel; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/model2_print.py artifacts/made-up-games artifacts/model2
    blender -b --factory-startup --python tools/console-models/model2.py -- artifacts/model2 godot/themes/console/models/systems/model2.glb
    blender -b --factory-startup --python tools/console-models/model2_game.py -- artifacts/model2/play
    python tools/console-models/model2_video.py artifacts/made-up-games artifacts/model2/play godot/themes/console/videos/model2.mp4
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model2_layout as L  # noqa: E402
from amiga import curved, paint, rounded, solid  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import Parts, alight, bevelled, diced, dropped, smoothed, trimmed  # noqa: E402
from card import finish  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import box, join, material, prism_x  # noqa: E402
from relief import lathe, shade  # noqa: E402

TILT_YAW = 26.0       # degrees about the vertical: the cabinet's left side comes towards the viewer
TILT_PITCH = 18.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.5, metal=0.42, gloss=0.35, lit=0.9, video=0.6)      # the lit parts catch no reflection of the launcher's sky
P = Parts(L)


# ---- Shapes a driving cabinet has ------------------------------------------------------------------------------------------

def pipe(name, path, x, r, mat, n=8):
    """A tube of radius r bent along a path of (y, z) points, at x."""
    steps = [(Vector(b) - Vector(a)).normalized() for a, b in zip(path, path[1:])]
    rings = []
    for (y, z), before, after in zip(path, steps[:1] + steps, steps + steps[-1:]):
        along = (before + after).normalized()
        out = r / along.dot(before)                            # a mitred corner keeps the tube's width
        turn = [2 * math.pi * i / n for i in range(n)]
        rings.append([(x + r * math.cos(a), y - out * math.sin(a) * along.y, z + out * math.sin(a) * along.x) for a in turn])
    return smoothed(solid(name, rings, mat), 50.0)


def seat(m, x, number):
    """A seat on its plinth at x: the moulded shell with its print, the foam backrest between its bolsters, and the cushion."""
    def shell_ring(row):
        z, rear, front, wide, wider = row
        half = [(wide - 26.0, rear), (wide - 8.0, rear + 5.0), (wide, rear + 20.0), (wider, front)]
        return [(x + side * a, y, z) for side, a, y in [(1, *q) for q in half] + [(-1, *q) for q in reversed(half)]]
    shell = solid("shell", [shell_ring(row) for row in L.SHELL], m["case"])
    if min(shell.data.polygons, key=lambda p: p.center.y).normal.y > 0:            # Blender takes its undercut for its inside
        shell.data.flip_normals()
    smoothed(diced(shell, 90.0, "xz"), 42.0)
    P.plain(shell, m["case"], "orange")
    paint(shell, m["case"], P.view(f"seat{number}", lambda co: (co.x - x, co.z)), lambda c, n, kind: n.y < -0.35)

    def foam_ring(z, back, middle, bolster, wide):
        half = [(0.0, middle), (0.46 * wide, middle + 0.05 * (bolster - middle)), (0.70 * wide, middle + 0.72 * (bolster - middle)), (0.86 * wide, bolster),
                (0.97 * wide, bolster - 0.12 * (bolster - back)), (wide, bolster - 0.34 * (bolster - back)), (wide, back + 0.2 * (bolster - back)), (0.94 * wide, back)]
        return [(x + a, y, z) for a, y in half] + [(x - a, y, z) for a, y in reversed(half[1:])]
    backrest = smoothed(solid("backrest", [foam_ring(*row) for row in L.BACKREST], m["case"]), 50.0)

    def cushion_ring(y, foot, middle, bolster):
        wide = L.CUSHION_HALF * (1.0 if y < 740.0 else 0.94)
        half = [(0.0, middle), (0.5 * wide, middle + 0.06 * (bolster - middle)), (0.72 * wide, middle + 0.8 * (bolster - middle)), (0.88 * wide, bolster),
                (wide, bolster - 0.25 * (bolster - foot)), (wide, foot + 0.2 * (bolster - foot)), (0.94 * wide, foot)]
        return [(x + a, y, z) for a, z in half] + [(x - a, y, z) for a, z in reversed(half[1:])]
    cushion = smoothed(solid("cushion", [cushion_ring(*row) for row in L.CUSHION], m["case"]), 50.0)
    for part in (backrest, cushion):
        P.plain(part, m["case"], "foam")
        P.plain(part, m["case"], "seatmid", lambda c, n, kind: abs(c.x - x) < 0.5 * L.CUSHION_HALF and (n.y > 0.3 or n.z > 0.5))
    x0, x1, y0, y1, top = L.PLINTH
    plinth = bevelled(box("plinth", x + x0, x + x1, y0, y1, L.BASE["z"][1] - 1.0, top, m["case"]), 5.0)
    return [shell, backrest, cushion, P.plain(diced(plinth, 90.0, "xy"), m["case"], "black")]


def steering_wheel(m):
    """A three-spoked wheel facing the player, its middle at the origin: the padded rim, the steel plate of its boss and the spokes out to the rim."""
    w = L.WHEEL
    r, tube = w["r"], w["tube"]
    count, around = 36, 8
    rows = [[((r + tube * math.cos(b)) * math.cos(a), tube * math.sin(b), (r + tube * math.cos(b)) * math.sin(a)) for b in (2 * math.pi * k / around for k in range(around))]
            for a in (2 * math.pi * i / count for i in range(count))]
    rim = ring_of("rim", rows, m["case"])
    P.plain(rim, m["case"], "rubber")
    parts = [smoothed(rim, 60.0)]
    for angle in w["spokes"]:
        spoke = prism_x("spoke", [(-6.0, 40.0), (5.0, 40.0), (5.0, r - 4.0), (-4.0, r - 4.0)], -21.0, 21.0, m["case"])
        P.plain(bevelled(spoke, 2.0), m["case"], "rubber")
        spoke.data.transform(Matrix.Rotation(math.radians(90.0 - angle), 4, "Y"))
        parts.append(spoke)
    outline = [(-62.0, 30.0), (62.0, 30.0), (60.0, -6.0), (26.0, -36.0), (23.0, -58.0), (-23.0, -58.0), (-26.0, -36.0), (-60.0, -6.0)]
    plate = solid("boss", [[(a, y, b) for a, b in outline] for y in (4.0, -11.0)], m["metal"])
    P.plain(plate, m["metal"], "steel")
    paint(plate, m["metal"], P.view("boss", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    horn = lathe("horn", [(w["boss"], 0.0), (w["boss"], 5.0), (w["boss"] - 5.0, 9.0), (0.0, 9.0)], m["metal"], 20)
    horn.data.transform(Matrix.Translation((0.0, -10.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    parts += [plate, smoothed(P.plain(horn, m["metal"], "chrome"))]
    whole = join(parts, "wheel")
    whole.data.transform(Matrix.Rotation(math.radians(-w["lean"]), 4, "X"))
    return whole


def ring_of(name, rows, mat):
    """A closed band through rows of points, the last joined to the first."""
    count, around = len(rows), len(rows[0])
    data = bpy.data.meshes.new(name)
    data.from_pydata([p for row in rows for p in row], [], [[i * around + k, i * around + (k + 1) % around, (i + 1) % count * around + (k + 1) % around, (i + 1) % count * around + k]
                                                             for i in range(count) for k in range(around)])
    data.materials.append(mat)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    data.validate()
    middle = sum((Vector(rows[0][k]) for k in range(around)), Vector()) / around
    if data.polygons[0].normal.dot(data.polygons[0].center - middle) < 0:
        data.flip_normals()
    return obj


def turned(degrees, lean):
    """The pose of a steering wheel leaning back by lean, turned clockwise to its player about its own axis."""
    axis = Matrix.Rotation(math.radians(-lean), 3, "X") @ Vector((0.0, 1.0, 0.0))
    turn = Quaternion(axis, math.radians(degrees)).to_euler("ZYX")
    return Pose(spin=math.degrees(turn.z), roll=math.degrees(turn.y), pitch=math.degrees(turn.x))


# ---- The housing and the sign ----------------------------------------------------------------------------------------------

def tucked(obj):
    """Turns the cabinet's outer sides, and what they close off, in towards the back."""
    y0, y1, by = L.TUCK
    for v in obj.data.vertices:
        if v.co.y > y0 and abs(v.co.x) > L.UNITS[1] + L.INNER - 1.0:
            v.co.x -= math.copysign(by * (v.co.y - y0) / (y1 - y0), v.co.x)
    obj.data.update()
    return obj


def cut_at(obj, y):
    """A seam round a part at y, for tucked to bend it along."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.0, y, 0.0), plane_no=(0.0, 1.0, 0.0), dist=0.01)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def housing(m, x):
    """A half's two orange sides, the black well between them, the instruction card over the tube and the tube's own frame."""
    parts = []
    for side in (-1, 1):
        a, b = sorted((x + side * L.INNER, x + side * L.OUTER))
        pad = bevelled(prism_x("pad", L.SIDE, a, b, m["case"]), 9.0, 2, 50.0)
        tucked(diced(cut_at(pad, L.TUCK[0]), 110.0, "yz"))
        P.plain(pad, m["case"], "orange")
        P.plain(pad, m["case"], "black", lambda c, n, kind, side=side: n.x * side < -0.7)
        name = "right" if side > 0 else "left"
        paint(pad, m["case"], P.view(name, lambda co, side=side: (side * co.y, co.z)), lambda c, n, kind, side=side: n.x * side > 0.7)
        parts.append(smoothed(pad, 30.0))
    well = tucked(diced(cut_at(prism_x("well", L.WELL, x - L.INNER, x + L.INNER, m["case"]), L.TUCK[0]), 110.0))
    P.plain(well, m["case"], "well")
    P.plain(well, m["case"], "black", lambda c, n, kind: n.y > 0.3 or n.z > 0.5)
    (z0, z1), y = L.HEADER["z"], L.HEADER["y"]
    card = box("header", x - L.HEADER["x"], x + L.HEADER["x"], y - 3.0, y + 20.0, z0, z1, m["case"])
    P.plain(card, m["case"], "black")
    paint(card, m["case"], P.view("header", lambda co: (co.x - x, co.z - z0)), lambda c, n, kind: n.y < -0.9)
    (wide, high), edge, back = L.TUBE["size"], L.TUBE["frame"], L.WELL[7][0]
    steps = ((back + 1.0, edge), (back - 22.0, edge), (back - 16.0, 2.0), (back - 2.0, 1.0))
    rings = [[(x + a, y, L.TUBE["z"] + b) for a, b in rounded(0.0, 0.0, wide + 2 * out, high + 2 * out, 26.0, 3)] for y, out in steps]
    frame = smoothed(P.plain(solid("frame", rings, m["case"]), m["case"], "frame"))
    return parts + [well, card, frame]


def tubes(m):
    """The two picture tubes: each shows its half of the video's frame, but for the half pixel round its edge, which the launcher would repeat."""
    (tube, high), out = L.TUBE_PX, []
    for k, x in enumerate(L.UNITS):
        def uv(a, b, k=k):
            return ((0.5 + a * (tube - 1)) / (2 * tube) + 0.5 * k, 1 - (0.5 + b * (high - 1)) / high)
        glass = curved("tube", *L.TUBE["size"], L.TUBE["bulge"], uv, m["video"], 12, 8)
        glass.data.transform(Matrix.Translation((x, L.TUBE["y"], L.TUBE["z"])))
        out.append(glass)
    return out


def sign(m):
    """The sign over both halves: a steel box whose ends lean in, its front lit from behind in a bright frame."""
    front = L.SIGN["front"]
    hood = solid("sign", [[(-half, front, z), (half, front, z), (half, back, z), (-half, back, z)] for z, half, back in L.SIGN["rings"]], m["case"])
    P.plain(diced(hood, 110.0), m["case"], "sign")
    P.plain(hood, m["case"], "edge", lambda c, n, kind: n.y < -0.9)
    (z0, half, _), (z1, _, _), (z2, top, _) = L.SIGN["rings"]
    e = L.SIGN["edge"]
    outline = [(-half + e, z0 + e), (half - e, z0 + e), (half - e, z1 - 2.0), (top - e * 0.6, z2 - e), (-top + e * 0.6, z2 - e), (-half + e, z1 - 2.0)]
    face = solid("lit", [[(a, front - out, b) for a, b in outline] for out in (-1.0, 2.5)], m["lit"])
    paint(face, m["lit"], P.view("sign", lambda co: (co.x, co.z)), lambda c, n, kind: True)
    return hood, face


# ---- The dashboard ---------------------------------------------------------------------------------------------------------

def dashboard(m, x):
    """A half's dashboard, with the plate for the buttons, the two brackets that hold it, the steering column and the shifter's box."""
    d = L.DASH
    face = [(-366.0, d["foot"]), (366.0, d["foot"])] + list(reversed(d["top"]))
    rings = [[(x + a, y, b if b == d["foot"] else (b if near else 996.0)) for a, b in face] for y, near in ((d["y"], True), (d["back"], False))]
    shell = solid("dash", rings, m["case"])
    P.plain(shell, m["case"], "dash")
    front = P.view("dash", lambda co: (co.x - x, co.z))
    paint(shell, m["case"], front, lambda c, n, kind: n.y < -0.9)
    x0, x1, z0, z1 = L.PLATE
    plate = box("plate", x + x0, x + x1, d["y"] - 4.0, d["y"] + 2.0, z0, z1, m["metal"])
    P.plain(plate, m["metal"], "steel")
    paint(plate, m["metal"], front, lambda c, n, kind: n.y < -0.9)
    parts = [shell, plate]
    b = L.BRACKET
    for side in (-1, 1):
        a0, a1 = sorted(side * a for a in b["x"])
        parts.append(P.plain(bevelled(box("bracket", x + a0, x + a1, *b["y"], *b["z"], m["case"]), 4.0), m["case"], "bracket"))
    toward = Matrix.Rotation(math.radians(90.0), 4, "X")
    parts += [view_key(m, x + a, d["y"] - 4.0, colour) for a, colour in L.VIEWS_AT if x > 0 or colour not in ("red", "blue")]
    (wx, wy, wz), lean = L.WHEEL["at"], Matrix.Rotation(math.radians(-L.WHEEL["lean"]), 4, "X")
    column = lathe("column", [(40.0, -96.0), (34.0, -60.0), (26.0, -8.0), (0.0, -8.0)], m["case"], 16)
    column.data.transform(Matrix.Translation((x + wx, wy, wz)) @ lean @ toward)
    parts.append(smoothed(P.plain(column, m["case"], "rubber")))
    s = L.SHIFTER
    holder = bevelled(prism_x("shifter", s["side"], x + s["x"][0], x + s["x"][1], m["case"]), 5.0)
    P.plain(holder, m["case"], "knob")
    (y0, h0), (y1, h1) = s["side"][:2]
    long = math.hypot(y1 - y0, h1 - h0)
    paint(holder, m["case"], P.view("shifter", lambda co: (co.x - x, ((co.y - y0) * (y1 - y0) + (co.z - h0) * (h1 - h0)) / long)), lambda c, n, kind: n.z > 0.85 and n.y < -0.2)
    return parts + [holder]


def view_key(m, x, y, colour):
    """A square view button standing out of its plate at y, in its colour."""
    (wide, high), out = L.VIEW_KEY["size"], L.VIEW_KEY["high"]
    z = L.VIEW_KEY["z"]
    return P.plain(bevelled(box("view", x - wide / 2, x + wide / 2, y - out, y + 1.0, z - high / 2, z + high / 2, m["lit"]), 1.5), m["lit"], colour)


def start_key(m):
    """START, lit yellow, its foot at the origin, towards the player."""
    key = lathe("start", [(L.START_R, -1.0), (L.START_R, 7.0), (L.START_R - 3.0, 10.0), (0.0, 11.0)], m["lit"], 18)
    key.data.transform(Matrix.Rotation(math.radians(90.0), 4, "X"))
    return smoothed(P.plain(key, m["lit"], "lamp"))


def gear_lever(m):
    """The gear lever, its pivot at the origin: a bright shaft and its knob, leaning with the box it stands in."""
    s = L.SHIFTER
    shaft = P.plain(lathe("shaft", [(7.0, -10.0), (6.0, s["long"] - 30.0), (0.0, s["long"] - 30.0)], m["metal"], 10), m["metal"], "chrome")
    r, top = s["knob"], s["long"]
    knob = lathe("knob", [(r * 0.55, top - 46.0), (r * 0.85, top - 26.0), (r, top - 8.0), (r * 0.9, top + 4.0), (r * 0.5, top + 12.0), (0.0, top + 14.0)], m["gloss"], 16)
    return join([smoothed(shaft), smoothed(P.plain(knob, m["gloss"], "lever"), 60.0)], "lever")


# ---- What it stands on -----------------------------------------------------------------------------------------------------

def base(m, x):
    """A half's base with its red lines and its louvred end, the steel floor and pedals, and the casters."""
    b, out = L.BASE, math.copysign(1.0, x)
    parts = []
    block = diced(bevelled(box("base", x - b["x"], x + b["x"], *b["y"], *b["z"], m["case"]), 4.0), 120.0)
    P.plain(block, m["case"], "base")
    P.plain(block, m["case"], "basetop", lambda c, n, kind: n.z > 0.9)
    paint(block, m["case"], P.view("rear", lambda co: (co.x - x, co.z)), lambda c, n, kind: n.y < -0.9)
    parts.append(block)
    for side in (-1, 1):
        at = x + side * b["x"]
        parts.append(P.plain(diced(box("stripe", *sorted((at - side * 2.0, at + side * 1.5)), b["y"][0] + 4.0, b["y"][1] - 4.0, *L.STRIPE, m["case"]), 120.0, "y"), m["case"], "stripe"))
    x0, x1, y0, y1 = L.TREAD
    top = b["z"][1]
    parts.append(P.plain(box("tread", x + x0, x + x1, y0, y1, top - 2.0, top + 3.0, m["metal"]), m["metal"], "tread"))
    lean = Matrix.Rotation(math.radians(-24.0), 4, "X")
    plates = [(a - wide / 2, a + wide / 2, z0, z1, 1190.0, 12.0) for a, wide, z0, z1 in L.PEDALS] + [(*L.REST, 1214.0, 8.0), (*L.STOP, 1196.0, 6.0)]
    for a0, a1, z0, z1, y, thick in plates:
        plate = box("pedal", a0, a1, -thick / 2, thick / 2, (z0 - z1) / 2, (z1 - z0) / 2, m["metal"])
        P.plain(bevelled(plate, 2.0), m["metal"], "pedal")
        plate.data.transform(Matrix.Translation((x, y, (z0 + z1) / 2)) @ lean)
        parts.append(plate)
    parts += [P.rod("arm", (x + a, 1216.0, top), 6.0, z0 - top + 30.0, m["case"], "leg", n=8) for a, _, z0, _ in L.PEDALS]
    w = L.WALL
    spans = [(*w["x"], *w["z"]), (*w["post"], *w["z"]), (w["x"][1] - 10.0, w["post"][0] + 10.0, *w["bar"])]
    for a0, a1, z0, z1 in spans:
        parts.append(P.plain(box("wall", *sorted((x - out * a0, x - out * a1)), *w["y"], z0, z1, m["case"]), m["case"], "black"))
    parts.append(P.plain(pipe("leg", L.LEG["path"], x + out * L.LEG["x"], L.LEG["r"], m["case"]), m["case"], "leg"))
    for a, y in L.CASTERS:
        wheel = lathe("caster", [(31.0, -12.0), (33.0, -9.0), (33.0, 9.0), (31.0, 12.0), (0.0, 12.0)], m["case"], 12)
        wheel.data.transform(Matrix.Translation((x + a, y, 33.0)) @ Matrix.Rotation(math.radians(out * 90.0), 4, "Y"))
        parts += [smoothed(P.plain(wheel, m["case"], "tyre")), P.plain(box("fork", x + a - 17.0, x + a + 17.0, y - 16.0, y + 22.0, 52.0, 101.0, m["metal"]), m["metal"], "leg")]
    parts += [P.rod("jack", (x + a, y, 0.5), 17.0, 14.0, m["case"], "tyre", n=10) for a, y in L.JACKS]
    return parts + [P.rod("screw", (x + a, y, 8.0), 6.0, 96.0, m["metal"], "leg", n=8) for a, y in L.JACKS]


def coin_box(m):
    """The coin box between the seats, its door printed."""
    c = L.COIN_BOX
    z0, z1 = c["z"]
    ring = rounded(0.0, (z0 + z1) / 2, 2 * c["x"], z1 - z0, c["corner"], 3)
    shell = solid("coins", [[(a, y, b) for a, b in ring] for y in (c["y"][0], c["y"][1])], m["case"])
    P.plain(shell, m["case"], "black")
    paint(shell, m["case"], P.view("coin", lambda co: (co.x, co.z)), lambda c_, n, kind: n.y < -0.9)
    return smoothed(shell, 35.0)


# ---- The moving parts, and the clip ----------------------------------------------------------------------------------------

def lever_base(x):
    """Where a half's gear lever turns: on the slope of its box."""
    across, y = L.SHIFTER["at"]
    (y0, h0), (y1, h1) = L.SHIFTER["side"][:2]
    return (x + across, y, h0 + (h1 - h0) * (y - y0) / (y1 - y0) - 4.0)


def moving(m):
    """Each seat's wheel, gear lever, START and coin, and seat 1's red and blue view buttons: each with the place it moves from."""
    parts = {}
    front = L.DASH["y"] - 4.0
    for k, x in enumerate(L.UNITS, 1):
        wx, wy, wz = L.WHEEL["at"]
        parts[f"wheel{k}"] = (steering_wheel(m), (x + wx, wy, wz))
        parts[f"lever{k}"] = (gear_lever(m), lever_base(x))
        parts[f"start{k}"] = (start_key(m), (x + L.START_AT[0], front, L.START_AT[1]))
        a, z = L.COIN["slots"][k - 1]
        parts[f"coin{k}"] = (P.coin(m), (a, L.COIN_BOX["y"][0] + L.COIN["money"] / 2 + 3.0, z))
    for a, colour in L.VIEWS_AT[:2]:
        key = view_key(m, 0.0, 0.0, colour)
        key.data.transform(Matrix.Translation((0.0, 0.0, -L.VIEW_KEY["z"])))
        parts[colour] = (key, (L.UNITS[0] + a, front, L.VIEW_KEY["z"]))
    for name, spec in parts.items():
        spec[0].name = name
    return parts


def timeline(f):
    """The clip at frame f: the coins, the STARTs, the view buttons, and the wheels and levers the cars on the screens answer."""
    poses = {colour: Pose(y=5.0 * L.view_pressed(colour, f)) for colour in ("red", "blue")}
    for k in (0, 1):
        across, away = L.lever(k, f)
        start = L.STARTS[k]
        poses.update({f"wheel{k + 1}": turned(L.steer(k, f), L.WHEEL["lean"]), f"lever{k + 1}": Pose(roll=9.0 * across, pitch=-14.0 * away),
                      f"start{k + 1}": Pose(y=5.0 * pressed(f, [(start, start + 3)])), f"coin{k + 1}": dropped(f, *L.COINS[k], -78.0, 0.0)})
    return poses


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"model2_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    hood, face = sign(m)
    solids = [hood, coin_box(m)]
    for k, x in enumerate(L.UNITS, 1):
        solids += housing(m, x) + dashboard(m, x) + base(m, x) + seat(m, x, k)
    lights = [face] + tubes(m)
    shade(solids, solids + lights, reach=300.0, strength=0.6, rays=48, ground=0.0)
    parts = moving(m)
    shade(lights + [spec[0] for spec in parts.values()], [], strength=0.0)
    whole = trimmed(join(solids + lights, "model2"))
    alight(whole, "lit", 12.0)
    finish("model2", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "Model 2", shaded=True)


if __name__ == "__main__":
    main()
