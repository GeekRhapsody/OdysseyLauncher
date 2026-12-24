"""The console theme's Neo Geo CD system model (godot/themes/console/models/systems/neogeocd.glb): the top-loading Neo Geo CD with its
controller plugged in in front of it.

Built in Blender from neogeocd_layout.py's measurements, whose docstring says what the shapes are and how they were measured. The
console's top is one curved sheet (top(): relief.Sheet over neogeocd_layout.surface()): the box, its front edge dipping between the
ports, the mound along it and the slope from the lid's recess down to that dip. The lid is let into the mound (lid()), its lip standing
out over the recess; the sides are ribbed at the back (plan()); a vent of five slats is let into the top behind the lid (vent()). The
controller is neogeocd_pad.py's; the printing is neogeocd_print.py's.

It's black on a dark grid and stays black, as the Neo Geo's card is: the light on it and the shade in its hollows are baked in
(mega_drive.lit(), with neogeocd_layout.LAMPS).

A node tree (card.finish()): the root (the turn to a three-quarter view, neogeocd_layout.VIEW; then the model spec's fit) holding the
set; the set holding POWER, the access light, lit (shrunk to nothing when it isn't), and the controller's stick and four buttons.

The `focused` clip (10 s, looping) is the console's own long loading: POWER is pressed and the access light flickers as it reads the disc
in it; the game is played, the stick rolling and A, B, C and D pressed; it stops and loads again, the light flickering, and is played
some more; and POWER goes off. Only what the real one does: the access light is its only light.

Materials: satin, matte (the hollows), pad, keys and light (the access light), with two 1024² textures, within the system model budget. Run from
the repo root:

    python tools/console-models/neogeocd_print.py artifacts/neogeocd
    blender -b --factory-startup --python tools/console-models/neogeocd.py -- artifacts/neogeocd godot/themes/console/models/systems/neogeocd.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neogeocd_layout as L  # noqa: E402
import neogeocd_pad  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, finish, materials  # noqa: E402
from clip import HIDDEN, Pose, phase, smooth  # noqa: E402
from jaguar_layout import through  # noqa: E402
from mega_drive import finished, lit  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from neogeo import everywhere, facing, ports, raised, ring_about, tap  # noqa: E402
from neogeo_stick import true_normals  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(satin=0.55, matte=1.0, pad=0.6, keys=0.4, light=0.4)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def tint(obj, m, tone="body"):
    return coloured(obj, m["matte" if tone in L.HOLLOWS else "satin"], PRINT, tone)


def flat(m, corners, way, tone="body"):
    return tint(quads("face", [(corners, way)], m["satin"]), m, tone)


def across(half, count):
    return [-half + 2 * half * k / count for k in range(count + 1)]


# ---- The box ------------------------------------------------------------------------------------------------------------------

def with_normals(points):
    """An outline's points, anticlockwise, each with its outward normal."""
    out = []
    for k, (x, y) in enumerate(points):
        (x0, y0), (x1, y1) = points[k - 1], points[(k + 1) % len(points)]
        size = math.hypot(x1 - x0, y1 - y0)
        out.append((x, y, (y1 - y0) / size, -(x1 - x0) / size))
    return out


FLAT = (0.0, 14.0, 26.0, 32.0, 38.0, 44.0, 50.0, 56.0, 62.0, 70.0, 82.0)      # points across the front between its corners


def outline(front, half, corner, back, side):
    """A plan, anticlockwise from the front's middle: front's corner points, half across at the sides, side's points up them (each an
    (x, y)), round corners at the back."""
    turn = [(half - corner + corner * math.cos(a), back - corner + corner * math.sin(a)) for a in (math.pi / 2 * k / 5 for k in range(6))]
    right = [(x, front[0][1]) for x in FLAT[1:]] + front + side + turn
    return [(0.0, front[0][1])] + right + [(0.0, back)] + [(-x, y) for x, y in reversed(right)]


def side_points():
    """Up the side: straight, then the ribs, closer together in the hollows between them."""
    R, out = L.RIBS, [(L.HALF, y) for y in (60.0, 90.0, 120.0, 137.0)]
    last = R["first"] + R["pitch"] * R["count"]
    ys = [140.6]
    for k in range(R["count"]):
        ys += [R["first"] + R["pitch"] * (k + t) for t in (0.0, 0.05, 0.14, 0.3, 0.5, 0.7, 0.86, 0.95)]
    return out + [(L.HALF - L.rib(y), y) for y in ys + [last, last + 2.0]]


PLAN = with_normals(outline(L.FRONT, L.HALF - L.RIBS["inset"], L.CORNER, L.BACK, side_points()))
FOOT = with_normals(outline(L.BASE["front"], L.BASE["half"], L.BASE["corner"], L.BASE["back"],
                            [(L.BASE["half"], y) for _, y in side_points()]))


def upright(y):
    """How much of the front a point is: 1 on it, 0 from a little way up the sides."""
    return 1 - smooth(phase(y, 6.0, 30.0))


def leaning(point, z, d=0.0):
    """A point of the case's side at a height, d further in; the ribs' normals point along y in places, so it leans in by the plan's
    own middle there."""
    x, y, nx, ny = point
    lean = L.LEAN * (z - L.SEAM[0]) * (0.45 if abs(ny) > 0.8 and (y < 40 or y > 255) else 1.0)
    way = (math.copysign(1.0, x), 0.0) if 40.0 < y < 258.0 else (nx, ny)
    return x - way[0] * (lean + d), y - way[1] * (lean + d), z


def at_edge(point, angle):
    """A point of the case's top edge, angle round it: 0 on the wall, 90 on the top."""
    _, y, _, _ = point
    r = L.EDGE[1] + (L.EDGE[0] - L.EDGE[1]) * upright(y)
    t = math.radians(angle)
    guess = leaning(point, 60.0, r)
    high = L.surface(guess[0], guess[1])
    x, y, _ = leaning(point, high - r * (1 - math.sin(t)), r * (1 - math.cos(t)))
    return x, y, high - r * (1 - math.sin(t))


def chin(x, y):
    """How much of the lower half's step in there is: none in the front's middle."""
    a, b = L.CHIN
    return smooth(phase(abs(x), a, b)) if y < 40.0 else 1.0


def walls(m):
    """The round along the top's edge; the case's sides under it, its front and back printed; its lower half and its base."""
    seam = lambda p: L.along(L.SEAM, p[1])  # noqa: E731
    foot = lambda p: L.along(L.LIP_FOOT, p[1])  # noqa: E731
    edge = strip("edge", [[at_edge(p, a) for p in PLAN] for a in (0, 22, 45, 68, 90)], m["satin"], closed=True)
    side = strip("side", [[leaning(p, seam(p)) for p in PLAN], [at_edge(p, 0) for p in PLAN]], m["satin"], closed=True)
    lower = strip("lower", [[leaning(p, foot(p), 3.6 * chin(*p[:2])) for p in PLAN], [leaning(p, foot(p) + 0.9, 1.1 * chin(*p[:2])) for p in PLAN],
                            [leaning(p, foot(p) + 3.0) for p in PLAN], [leaning(p, seam(p)) for p in PLAN]], m["satin"], closed=True)
    base = strip("base", [[(x - nx * 3.0 * chin(x, y), y - ny * 3.0 * chin(x, y), L.TABLE) for x, y, nx, ny in FOOT],
                          [(x - nx * 0.5 * chin(x, y), y - ny * 0.5 * chin(x, y), L.TABLE + 1.2) for x, y, nx, ny in FOOT], [(x, y, L.TABLE + 3.4) for x, y, _, _ in FOOT],
                          [(x, y, L.along(L.LIP_FOOT, y) + 1.0) for x, y, _, _ in FOOT]], m["satin"], closed=True)
    x0, x1, z0, z1 = L.FRONT_VIEW
    front = PRINT.uv("front", x1 - x0, z1 - z0)
    b0, b1, c0, c1 = L.BACK_VIEW
    back = PRINT.uv("back", b1 - b0, c1 - c0)
    parts = [finished(tint(part, m), angle) for part, angle in ((side, 35.0), (lower, 50.0), (base, 50.0))]
    for part in parts:
        paint(part, m["satin"], lambda co: front(co.x - x0, z1 - co.z), lambda c, n, kind: n.y < -0.97 and c.y < 4.0)
        paint(part, m["satin"], lambda co: back(b1 - co.x, c1 - co.z), lambda c, n, kind: n.y > 0.97 and c.y > 262.0)
    gap = [[leaning(p, seam(p) + h, -0.03) for p in PLAN] for h in (-0.35, 0.35)]
    count = len(PLAN)
    mid = lambda r, i: not (PLAN[i][1] < 1.5 and PLAN[(i + 1) % count][1] < 1.5) and not (PLAN[i][1] > 271.5 and PLAN[(i + 1) % count][1] > 271.5)  # noqa: E731
    parts.append(tint(strip("seam", gap, m["satin"], closed=True, keep=mid), m, "gap"))
    under = strip("step", [[(x * 0.99, y, L.along(L.LIP_FOOT, y)) for x, y, _, _ in FOOT], [leaning(p, foot(p), 3.6 * chin(*p[:2])) for p in PLAN]], m["satin"], closed=True)
    parts.append(tint(facing(under, 2, -1), m, "under"))
    parts.append(flat(m, [(x - nx * 3.0 * chin(x, y), y - ny * 3.0 * chin(x, y), L.TABLE) for x, y, nx, ny in FOOT], (0, 0, -1), "deep"))
    return finished(tint(edge, m), 60.0), parts


# ---- The top --------------------------------------------------------------------------------------------------------------------

def recess_line():
    """The top of the front slope, under the lid's lip, right to left."""
    half = L.LID["half"] + L.LID["gap"]
    return [(x, through(L.BROW[0], L.BROW[1], abs(x))) for x in reversed(across(half, 24))]


def seat():
    """The hole the lid sits in, and the slope behind it, anticlockwise from its front left."""
    half = L.LID["half"] + L.LID["gap"]
    return list(reversed(recess_line())) + [(half, 100.0), (half, 150.0), (half, L.LID["back"]), (half, L.TAIL), (-half, L.TAIL), (-half, L.LID["back"]), (-half, 150.0), (-half, 100.0)]


def top(m):
    """The top round the lid, the vent and POWER's hole left out of it."""
    rim = [at_edge(p, 90)[:2] for p in PLAN]
    hole, V, P = seat(), L.VENT, L.POWER
    vent_hole = [(-V["half"], V["y"][0]), (V["half"], V["y"][0]), (V["half"], V["y"][1]), (-V["half"], V["y"][1])]
    button = ring_about(P["at"], P["r"] + 0.7, 28)
    xs = across(L.WING - 1.0, 40)
    half = L.LID["half"] + L.LID["gap"] + 0.4
    foot = [(x, through(*L.FOOT, abs(x))) for x in xs]
    crease = [[(s * x, through(L.BROW[0], L.BROW[1], x)) for x in (half, 80.0, 86.0, 92.0, 98.0, 104.0, L.WING - 2.0)] for s in (-1, 1)]
    ends = [[(s * x, L.LID["back"]) for x in (half, 80.0, 86.0, 92.0, 98.0, 104.0, 109.0)] for s in (-1, 1)]
    tail = [(x, L.TAIL) for x in across(L.WING - 2.0, 24)]
    between = lambda a, b, t, xs: [(x, a(x) + (b(x) - a(x)) * t) for x in xs]  # noqa: E731
    start, up, end = lambda x: 6.0, lambda x: through(*L.FOOT, abs(x)), lambda x: through(L.BROW[0], L.BROW[1], abs(x))  # noqa: E731
    slope = [between(up, end, t, across(104.0, 38)) for t in (0.12, 0.26, 0.46, 0.7)] + [between(start, up, t, across(82.0, 30)) for t in (0.3, 0.64)]
    sides = [[(s * x, y) for y in (66.0, 95.0, 130.0, 165.0, 192.0)] for s in (-1, 1) for x in (85.0, 94.0, 103.0, L.WING)]
    sheet = CutSheet()
    sheet.cut([(rim, True), (hole, True), (vent_hole, True), (button, True), (foot, False), (tail, False)] + [(line, False) for line in crease + ends + slope + sides], L.surface)
    keep = lambda x, y: inside(rim, x, y) and not any(inside(h, x, y) for h in (hole, vent_hole, button))  # noqa: E731
    sheet.fill(keep, L.surface, 7.0)
    part = true_normals(tint(sheet.build("top", keep, m["satin"]), m), L.surface, 0.3)
    seams = [flat(m, [(s * 73.2, y0, L.body(73.2, y0) + 0.05), (s * 73.8, y0, L.body(73.8, y0) + 0.05), (s * 73.8, y1, L.body(73.8, y1) + 0.05), (s * 73.2, y1, L.body(73.2, y1) + 0.05)], (0, 0, 1), "gap")
             for s in (-1, 1) for y0, y1 in ((V["y"][1], 266.0),)]
    return [part] + seams


def vent(m):
    """The vent's five slats, each rising to the back, a bright edge along its top, over a dark well."""
    V, parts = L.VENT, []
    half, (y0, y1) = V["half"], V["y"]
    pitch = (y1 - y0) / V["slats"]
    xs = across(half, 8)
    row = lambda y, d: [(x, y, L.body(x, y) - d) for x in xs]  # noqa: E731
    for k in range(V["slats"]):
        a, b = y0 + pitch * k, y0 + pitch * (k + 1)
        parts.append(tint(facing(strip("slat", [row(a + 0.4, V["deep"]), row(b - 0.6, 0.5)], m["satin"]), 2), m, "slat"))
        parts.append(tint(facing(strip("drop", [row(b, V["deep"]), row(b, 0.5)], m["satin"]), 1), m, "dark"))
        if k < V["slats"] - 1:
            parts.append(tint(facing(strip("edge", [row(b - 0.6, 0.5), row(b, 0.5)], m["satin"]), 2), m))
    parts.append(tint(facing(strip("rim", [row(y0, V["deep"]), row(y0, 0.0)], m["satin"]), 1), m, "under"))
    parts.append(tint(facing(strip("rim", [row(y1, V["deep"]), row(y1, 0.0)], m["satin"]), 1, -1), m, "under"))
    for s in (-1, 1):
        parts.append(flat(m, [(s * half, y, L.body(half, y) - d) for y, d in ((y0, V["deep"]), (y1, V["deep"]), (y1, 0.0), (y0, 0.0))], (-s, 0, 0), "under"))
    return parts


# ---- The lid ----------------------------------------------------------------------------------------------------------------------

def lid(m):
    """The lid: its arched top, printed, its front face standing out over the recess, its back, and what shows in the gap round it."""
    D, parts = L.LID, []
    half, y0, y1 = D["half"], D["front"], D["back"]
    xs = across(half, 24)
    brow = lambda x: y0 + 1.4 * (abs(x) / half) ** 6         # its corners are rounded a little  # noqa: E731
    ring = [(x, brow(x)) for x in xs] + [(half, 100.0), (half, 150.0)] + [(x, y1) for x in reversed(xs)] + [(-half, 150.0), (-half, 100.0)]
    x0, x1, b0, b1 = L.NAME_VIEW
    patch = [(x0, b0), (x1, b0), (x1, b1), (x0, b1)]
    sheet = CutSheet()
    sheet.cut([(ring, True), (patch, True)], L.arch)
    keep = lambda x, y: inside(ring, x, y)  # noqa: E731
    sheet.fill(keep, L.arch, 11.0)
    part = sheet.build("lid", keep, m["satin"])
    a0, a1, c0, c1 = L.LID_VIEW
    uv, name = PRINT.uv("lid", a1 - a0, c1 - c0), PRINT.uv("name", x1 - x0, b1 - b0)
    paint(part, m["satin"], lambda co: uv(co.x - a0, c1 - co.y), everywhere)
    paint(part, m["satin"], lambda co: name(co.x - x0, b1 - co.y), lambda c, n, kind: x0 < c.x < x1 and b0 < c.y < b1)
    parts.append(true_normals(part, L.arch))
    upper = [(x, brow(x), L.arch(x, brow(x))) for x in xs]
    low = [(x, *L.lip(x)) for x in xs]
    middle = [tuple((a + b) / 2 + (0.9 if k == 1 else 0.9 if k == 2 else 0.0) * (-1 if k == 1 else 1) * math.cos(math.pi / 2 * p[0] / half) for k, (a, b) in enumerate(zip(p, q))) for p, q in zip(upper, low)]
    parts.append(finished(tint(facing(strip("face", [low, middle, upper], m["satin"]), 1, -1), m), 60.0))
    half_ = half + D["gap"]
    slope = [(x * half_ / half, through(L.BROW[0], L.BROW[1], abs(x)), through(L.BROW[0], L.BROW[2], abs(x))) for x in xs]
    deep = [(x, max(b[1] + 2.0, a[1] + 1.6), a[2] - 0.3) for x, a, b in zip(xs, low, slope)]
    parts.append(tint(facing(strip("recess", [slope, deep], m["satin"]), 1, -1), m, "cavity"))
    parts.append(tint(facing(strip("lip", [deep, low], m["satin"]), 2, -1), m, "dark"))
    y2, z2 = L.SEAT
    rear = [(x, y2 - 0.5, z2 + 0.5) for x in xs]
    parts.append(finished(tint(facing(strip("rear", [[(x, y1, L.arch(x, y1)) for x in xs], rear], m["satin"]), 1), m), 40.0))
    parts.append(tint(facing(strip("gap", [rear, [(x * half_ / half, y2, L.surface(half_, y2)) for x in xs]], m["satin"]), 1), m, "dark"))
    ys = [61.5, 100.0, 150.0, y1, y2]
    for s in (-1, 1):                                       # the gap down each side, and the lid's own edge in it
        inner = [(s * half, y, min(L.arch(half, y), z2 + 0.5 if y > y1 else 1e9)) for y in ys]
        outer = [(s * half_, y, L.surface(half_, y)) for y in ys]
        beds = [[(x, y, L.surface(half_, y) - 2.4) for _, y, _ in line] for x, line in ((s * half, inner), (s * half_, outer))]
        for pair, axis, sign in (((beds[0], inner), 0, s), (beds, 2, 1), ((beds[1], outer), 0, -s)):
            parts.append(tint(facing(strip("gap", pair, m["satin"]), axis, sign), m, "dark"))
    return parts + tail(m)


def tail(m):
    """The mound's back slope under the lid's back edge."""
    half = L.LID["half"] + L.LID["gap"]
    y0, z0 = L.SEAT
    xs = across(half, 24)
    corners = [flat(m, [(s * L.LID["half"], y0, z0 - 1.0), (s * half, y0, z0 - 1.0), (s * half, y0, L.surface(half, L.LID["back"])), (s * L.LID["half"], y0, L.surface(half, L.LID["back"]))], (0, 1, 0), "dark")
               for s in (-1, 1)]
    rows = [[(x, L.TAIL, L.body(x, L.TAIL)) for x in xs], [(x, y0, L.surface(half, y0) + 0.0 * x) for x in xs]]
    return [finished(tint(facing(strip("tail", rows, m["satin"]), 1), m), 40.0)] + corners


# ---- The buttons and the lights ----------------------------------------------------------------------------------------------------

def power(m):
    """POWER's well, and the button, a pale disc, about its foot."""
    (x, y), r = L.POWER["at"], L.POWER["r"]
    z = L.body(x, y)
    ring = ring_about((x, y), r + 0.7, 28)
    well = tint(strip("well", [raised(list(reversed(ring)), z - 4.8), raised(list(reversed(ring)), L.surface)], m["satin"], closed=True), m, "dark")
    floor = flat(m, raised(ring, z - 4.8), (0, 0, 1), "dark")
    button = lathe("power", [(r, -3.0), (r, -0.1), (r - 0.5, 0.5), (r - 1.3, 0.7), (0.0, 0.9)], m["satin"], 32)
    n = L.normal(L.body, x, y)
    tint(button, m, "power")
    uv = PRINT.uv("power", 2 * r, 2 * r)
    paint(button, m["satin"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.95)
    button.data.transform(Vector((0.0, 0.0, 1.0)).rotation_difference(Vector(n)).to_matrix().to_4x4())
    return [well, floor], (finished(button, 35.0), Vector((x, y, z)))


def light(m, tone, over):
    """The access light's lens in the shelf."""
    (x, y), r = L.LED["at"], L.LED["r"]
    dome = lathe("led", [(r, -1.0), (r, over), (r * 0.7, over + 0.4), (0.0, over + 0.55)], m["light"], 14)
    return coloured(dome, m["light"], PRINT, tone), Vector((x, y, L.surface(x, y)))


# ---- The focused clip --------------------------------------------------------------------------------------------------------------

ON, OFF = 8, 284                                            # POWER is pressed, twice
LOADS = ((14, 62), (164, 200))                              # it reads the disc, the light flickering
PLAY = dict(a=(84, 118, 142, 222, 262), b=(92, 130, 230, 254), c=(104, 124, 238, 268), d=(110, 148, 246, 268))
ROLLS = ((72, 84, 0.0), (94, 106, -180.0), (128, 148, 270.0), (210, 222, 0.0), (240, 262, 270.0))      # the stick: from, to, and the way it ends leaning (0 right, 90 up), from down
LEAN = 13.0


def stick(f):
    """The stick, rolled a quarter round, or right round."""
    for f0, f1, end in ROLLS:
        if f0 - 4 <= f <= f1 + 6:
            lean = LEAN * smooth(phase(f, f0 - 4, f0)) * (1 - smooth(phase(f, f1, f1 + 6)))
            a = math.radians(-90.0 + (end + 90.0) * smooth(phase(f, f0, f1)))
            return Pose(pitch=-lean * math.sin(a), roll=lean * math.cos(a))
    return Pose()


def timeline(f, normals):
    on = ON + 4 <= f < OFF + 4
    reading = any(a <= f < b for a, b in LOADS)
    flicker = reading and math.sin(f * 1.9) + math.sin(f * 0.83) < 0.1
    poses = {"power": Pose(z=-1.2 * max(tap(f, ON), tap(f, OFF))), "led": Pose(scale=1.0 if on and not flicker else HIDDEN), "stick": stick(f)}
    for name, hits in PLAY.items():
        poses[name] = Pose(*(normals[name] * -1.5 * max(tap(f, f0, 2) for f0 in hits)))
    return poses


# ---- Main ---------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    prints = {name: bpy.data.images.load(os.path.join(images, f"neogeocd_{name}.png")) for name in ("print", "pad")}
    m = materials(L.COLOURS, ROUGHNESS, dict(satin=prints["print"], matte=prints["print"], pad=prints["pad"], keys=prints["pad"], light=prints["print"]))

    edge, still = walls(m)
    hollow, button = power(m)
    still += top(m) + vent(m) + lid(m) + hollow + ports(m, L.PORT, L.FRONT[0][1], tint)
    button[0].location = button[1]
    for objects, lamps in ((still + [button[0]], L.LAMPS), ([edge], L.EDGE_LAMPS)):
        lit(objects, still + [edge], *L.VIEW, L.SWATCHES, (L.ATLAS, L.ATLAS), reach=26.0, strength=0.72, rays=56, boxes=L.BOXES, lamps=lamps)
    lens, at = light(m, "led", 0.0)
    lens.data.transform(Matrix.Translation(at))
    lens.name = "lens"
    parts = dict(power=button, led=light(m, "led_lit", 0.25))
    shade([lens, parts["led"][0]], [], strength=0.0)
    pad, held, normals = neogeocd_pad.build(m)
    parts.update(held)
    for name, (part, _) in parts.items():
        part.name = name
    whole = join(still + [edge, lens, pad], "neogeocd")
    finish("neogeocd", whole, parts, lambda f: timeline(f, normals), L.LENGTH, *L.VIEW, out, "Neo Geo CD", shaded=True)


if __name__ == "__main__":
    main()
