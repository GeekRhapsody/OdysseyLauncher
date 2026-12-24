"""The console theme's Neo Geo system model (godot/themes/console/models/systems/neogeo.glb): a Neo Geo AES with its arcade stick
plugged in in front of it.

Built in Blender from neogeo_layout.py's measurements, whose docstring says what the shapes are and how they were measured. The
console is one curved sheet (top(): relief.Sheet over neogeo_layout.surface(), the wedge with the hump swelling out of it), the slot
with its two doors and the finger's scoops sunk in the hump (slot()), RESET's bowl (reset()), the ledge along the back with the vents
and the notched slopes (ledge()), and the walls round it (walls()). The stick is neogeo_stick.py's; the printing is neogeo_print.py's.

It's black on a dark grid and stays black: it shows by the light on its hump and its edges, the shade in its slot and its gold
lettering. The launcher draws no reflections and no shadows, so both are baked in, as the Jaguar's are (mega_drive.lit(), with
neogeo_layout.LAMPS).

A node tree (card.finish()): the root (the turn to a three-quarter view, neogeo_layout.VIEW; then the model spec's fit) holding the
set; the set holding POWER, RESET, the stick's lever, its four buttons and START.

The `focused` clip (10 s, looping) plays the stick, as a fighting game is played: POWER on and START; the lever rolls from down to
forward with A, then to back with B; it's shaken while the four buttons go down their arc and up it again; it rolls right round, and C
and D go together; RESET, and POWER off. Only what the real one does: nothing on it lights.

Materials: satin, matte (the hollows), stick and gloss, with two 1024² textures, within the system model budget. Run
from the repo root:

    python tools/console-models/neogeo_print.py artifacts/neogeo
    blender -b --factory-startup --python tools/console-models/neogeo.py -- artifacts/neogeo godot/themes/console/models/systems/neogeo.glb
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neogeo_layout as L  # noqa: E402
import neogeo_stick  # noqa: E402
from amiga import paint, rounded  # noqa: E402
from card import Atlas, coloured, finish, materials  # noqa: E402
from clip import Pose, phase, smooth  # noqa: E402
from mega_drive import finished, lit  # noqa: E402
from mega_drive_cartridge import box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from plugs import d_outline  # noqa: E402
from relief import inside, lathe, strip  # noqa: E402

ROUGHNESS = dict(satin=0.55, matte=1.0, stick=0.6, gloss=0.3)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def everywhere(c, n, kind):
    return True


def tint(obj, m, tone="body"):
    return coloured(obj, m["matte" if tone in L.HOLLOWS else "satin"], PRINT, tone)


def as_swatch(m):
    """well()'s painter: it passes the material, which the tone decides here."""
    return lambda obj, mat, tone: tint(obj, m, tone)


def flat(m, corners, way, tone="body"):
    return tint(quads("face", [(corners, way)], m["satin"]), m, tone)


def raised(points, z):
    return [(x, y, z(x, y) if callable(z) else z) for x, y in points]


def facing(part, axis, sign=1):
    """Turns a part's faces to face along an axis (0, 1, 2), or against it."""
    if sum(p.normal[axis] * p.area for p in part.data.polygons) * sign < 0:
        part.data.flip_normals()
    return part


def ring_about(at, r, steps=36):
    return [(at[0] + r * math.cos(2 * math.pi * k / steps), at[1] + r * math.sin(2 * math.pi * k / steps)) for k in range(steps)]


# ---- The case ----------------------------------------------------------------------------------------------------------------

SIDE = (23.0, 42.0, 61.0, 80.0, 100.0, 123.0, 146.0, 165.0, 180.0, 190.0, 205.0, L.STEP[0], L.STEP[1])      # a side's points between its corners


def plan():
    """The case's outline at its seam, anticlockwise from its front left, each point with its outward normal."""
    (front, back), half, out = L.CORNER, L.HALF, []
    turn = lambda cx, cy, r, a0, steps=5: [(cx + r * math.cos(a), cy + r * math.sin(a), math.cos(a), math.sin(a))  # noqa: E731
                                           for a in (a0 + math.pi / 2 * k / steps for k in range(steps + 1))]
    out += turn(half - front, front, front, -math.pi / 2)
    out += [(half, y, 1.0, 0.0) for y in SIDE]
    out += turn(half - back, L.BACK - back, back, 0.0)
    out += turn(-half + back, L.BACK - back, back, math.pi / 2)
    out += [(-half, y, -1.0, 0.0) for y in reversed(SIDE)]
    return out + turn(-half + front, front, front, math.pi)


def at_edge(point, angle):
    """A point of the case's top edge, angle round it: 0 at its foot, on the wall, 90 on the top."""
    x, y, nx, ny = point
    a, b = L.STEP
    r = L.EDGE + (L.LEDGE_EDGE - L.EDGE) * min(1.0, max(0.0, (y - a) / (b - a)))
    high = L.edge_height(y - ny * (r + L.LEAN * (L.top(4.0) - L.SEAM)))
    t = math.radians(angle)
    z = high - r * (1 - math.sin(t))
    d = L.LEAN * (z - L.SEAM) + r * (1 - math.cos(t))
    return x - nx * d, y - ny * d, z


def walls(m):
    """The round along the top's edge; the case's sides under it, leaning in, its front and back printed; the lower case it stands on."""
    points = plan()
    foot = [(x, y, L.SEAM) for x, y, _, _ in points]
    side = strip("side", [foot, [at_edge(p, 0) for p in points]], m["satin"], closed=True)
    paint(side, m["satin"], PRINT.swatch("body"), everywhere)
    x0, x1, z0, z1 = L.FRONT_VIEW
    front = PRINT.uv("front", x1 - x0, z1 - z0)
    paint(side, m["satin"], lambda co: front(co.x - x0, z1 - co.z), lambda c, n, kind: n.y < -0.98)
    x0, x1, b0, b1 = L.BACK_VIEW
    back = PRINT.uv("back", x1 - x0, b1 - b0)
    paint(side, m["satin"], lambda co: back(x1 - co.x, b1 - co.z), lambda c, n, kind: n.y > 0.98)
    edge = strip("edge", [[at_edge(p, a) for p in points] for a in (0, 22, 45, 68, 90)], m["satin"], closed=True)
    lower = lambda d, z: [(x - nx * d, y - ny * d, z) for x, y, nx, ny in points]  # noqa: E731
    inset, r = L.INSET, L.FOOT
    base = strip("base", [lower(inset + r, L.TABLE), lower(inset + 0.9, L.TABLE + 0.9), lower(inset, L.TABLE + r), lower(inset, L.SEAM)], m["satin"], closed=True)
    lip = facing(strip("lip", [lower(inset, L.SEAM), foot], m["satin"], closed=True), 2, -1)
    half, low = L.PANEL                                      # the front's middle, which comes down past the seam
    panel = quads("panel", [([(-half, 0.0, low), (half, 0.0, low), (half, 0.0, L.SEAM), (-half, 0.0, L.SEAM)], (0, -1, 0))], m["satin"])
    x0, _, _, z1 = L.FRONT_VIEW
    paint(panel, m["satin"], lambda co: front(co.x - x0, z1 - co.z), everywhere)
    chin = [flat(m, [(-half, 0.0, low), (half, 0.0, low), (half, inset, low), (-half, inset, low)], (0, 0, -1), "gap")]
    chin += [flat(m, [(s * half, 0.0, low), (s * half, inset, low), (s * half, inset, L.SEAM), (s * half, 0.0, L.SEAM)], (s, 0, 0), "gap") for s in (-1, 1)]
    a, b, low, high = L.REAR["panel"]                        # and the sockets' panel at the back, the same
    rear = quads("rear", [([(a, L.BACK, low), (b, L.BACK, low), (b, L.BACK, L.SEAM), (a, L.BACK, L.SEAM)], (0, 1, 0))], m["satin"])
    x1, b1 = L.BACK_VIEW[1], L.BACK_VIEW[3]
    paint(rear, m["satin"], lambda co: back(x1 - co.x, b1 - co.z), everywhere)
    under = flat(m, lower(inset + r, L.TABLE), (0, 0, -1), "deep")
    return finished(tint(edge, m), 60.0), [finished(side, 40.0), finished(tint(base, m), 60.0), tint(lip, m, "gap"), panel, *chin, rear, under]


def corners(name):
    """One of the ledge's two edges, right to left."""
    right = L.LEDGE[name]
    return list(right) + [(-x, y) for x, y in reversed(right)]


def top(m):
    """The top: the wedge and the hump in one sheet, the slot, its scoops and RESET's bowl left out."""
    points = plan()
    rim = [at_edge(p, 90)[:2] for p in points]
    split = 6 + SIDE.index(L.STEP[0])                        # the right side's last point before the ledge
    right, left = rim[:split + 1], rim[len(rim) - split - 1:]
    ring = left + right + corners("upper")
    slot, bowl = L.stadium(L.SLOT["r"], 14, L.SLOT["half"]), ring_about(L.RESET["at"], L.RESET["r"])
    x0, x1, y0, y1 = L.NAME_VIEW
    patch = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    sheet = CutSheet()
    lines = [(ring, True), (slot, True), (bowl, True), (patch, True)] + [(L.stadium(r, 18), True) for r in (45.0, 41.0, 35.0, 28.0, 21.5)]
    sheet.cut(lines, L.surface)
    keep = lambda x, y: inside(ring, x, y) and not inside(slot, x, y) and not inside(bowl, x, y)  # noqa: E731
    sheet.fill(keep, L.surface, 9.0)
    part = sheet.build("top", keep, m["satin"])
    a0, a1, b0, b1 = L.TOP_VIEW
    uv, name = PRINT.uv("top", a1 - a0, b1 - b0), PRINT.uv("name", x1 - x0, y1 - y0)
    paint(part, m["satin"], lambda co: uv(co.x - a0, b1 - co.y), everywhere)
    paint(part, m["satin"], lambda co: name(co.x - x0, y1 - co.y), lambda c, n, kind: x0 < c.x < x1 and y0 < c.y < y1)
    return neogeo_stick.true_normals(part, L.surface)


def ledge(m):
    """The ledge along the back with its vents, and the slope down to it, notched at its two ends."""
    L_, points = L.LEDGE, plan()
    z = L_["z"]
    rim = [at_edge(p, 90) for p in points]
    first = 6 + SIDE.index(L.STEP[1])
    back = rim[first:len(rim) - first]
    lower, upper = corners("lower"), corners("upper")
    ring = [p[:2] for p in back] + list(reversed(lower))
    holes = []
    V = L.VENTS
    for y, end in V["rows"]:
        for a, b in ((-end, -V["inner"]), (-V["middle"], V["middle"]), (V["inner"], end)):
            holes.append([(x + (a + b) / 2, h + y) for x, h in rounded(0.0, 0.0, b - a, 2 * V["half"], V["half"] - 0.02, 2)])
    sheet = CutSheet()
    sheet.cut([(ring, True)] + [(hole, True) for hole in holes], lambda x, y: z)
    keep = lambda x, y: inside(ring, x, y) and not any(inside(hole, x, y) for hole in holes)  # noqa: E731
    parts = [finished(tint(sheet.build("ledge", keep, m["satin"]), m), 30.0)]
    for hole in holes:
        parts += well(hole, lambda u, v, h: (u, v, z + h), V["deep"], m["satin"], "dark", "dark", tint=as_swatch(m))
    slope = strip("slope", [raised(lower, z), raised(upper, L.surface)], m["satin"])
    parts.append(finished(tint(facing(slope, 2), m), 25.0))
    for s in (-1, 1):
        parts += notches(m, s, rim[6 + SIDE.index(L.STEP[0])], rim[first])
    return parts


def notches(m, s, high, low):
    """The slope at one end, cut into teeth by its notches; from the case's edge (high, low) in to where it turns."""
    N, parts = L.NOTCHES, []
    (y0, z0), (y1, z1) = high[1:], (low[1], L.LEDGE["z"])
    spans, start = [], L.LEDGE["upper"][0][0]
    for k in range(N["count"]):
        a = N["first"] + N["pitch"] * k
        spans.append((start, a))
        start = a + N["wide"]
    spans.append((start, high[0]))
    for k, (a, b) in enumerate(spans):                       # a tooth
        end = low[0] if k == len(spans) - 1 else b
        parts.append(flat(m, [(s * a, y1, z1), (s * end, y1, z1), (s * b, y0, z0), (s * a, y0, z0)], (0, 1, 1)))
    foot = z1 - N["deep"]
    for (_, a), (b, _) in zip(spans, spans[1:]):             # a notch: its back, its floor, its two sides and its lip
        parts.append(flat(m, [(s * a, y0, foot), (s * b, y0, foot), (s * b, y0, z0), (s * a, y0, z0)], (0, 1, 0), "under"))
        parts.append(flat(m, [(s * a, y0, foot), (s * b, y0, foot), (s * b, y1, foot), (s * a, y1, foot)], (0, 0, 1), "dark"))
        parts.append(flat(m, [(s * a, y1, foot), (s * b, y1, foot), (s * b, y1, z1), (s * a, y1, z1)], (0, -1, 0), "dark"))
        for x, way in ((a, 1), (b, -1)):
            parts.append(flat(m, [(s * x, y0, foot), (s * x, y1, foot), (s * x, y1, z1), (s * x, y0, z0)], (s * way, 0, 0), "under"))
    return parts


# ---- The slot and RESET --------------------------------------------------------------------------------------------------------

def slot(m):
    """The cartridge's slot: its walls, its two doors with the gap between them, their ribs, and a finger's scoop at each end."""
    S, parts = L.SLOT, []
    half, y0, y1, r = S["half"], S["front"], S["back"], S["r"]
    floor = lambda x, y: L.surface(0.0, y0) - S["deep"] + (L.surface(0.0, y1) - L.surface(0.0, y0)) * (y - y0) / (y1 - y0)  # noqa: E731
    xs = [-half, half]
    parts.append(tint(facing(strip("front", [raised([(x, y0) for x in xs], h) for h in (floor, L.surface)], m["satin"]), 1), m, "under"))
    parts.append(tint(facing(strip("back", [raised([(x, y1) for x in xs], h) for h in (floor, L.surface)], m["satin"]), 1, -1), m, "under"))
    parts.append(flat(m, raised([(-half, y0), (half, y0), (half, y1), (-half, y1)], floor), (0, 0, 1), "under"))
    over = lambda d: lambda x, y: floor(x, y) + d  # noqa: E731
    gap = S["doors"]
    parts.append(flat(m, raised([(-half, gap - 0.5), (half, gap - 0.5), (half, gap + 0.5), (-half, gap + 0.5)], over(0.06)), (0, 0, 1), "dark"))
    for x in S["ribs"]:
        parts.append(tint(box("rib", x - 0.6, x + 0.6, y1 - 1.0, y1, floor(0, y1), floor(0, y1) + 6.4, m["satin"]), m, "under"))
        parts.append(flat(m, raised([(x - 0.3, y0 + 0.4), (x + 0.3, y0 + 0.4), (x + 0.3, y1 - 1.0), (x - 0.3, y1 - 1.0)], over(0.05)), (0, 0, 1), "gap"))
    at = L.HUMP["at"]
    for s in (-1, 1):
        rim = [(s * (half + r * math.cos(a)), at + r * math.sin(a)) for a in (-math.pi / 2 + math.pi * k / 14 for k in range(15))]
        mouth = [(s * half, at + r * (1 - 2 * k / 10)) for k in range(1, 10)]
        ring = rim + mouth
        sheet = CutSheet()
        sheet.cut([(ring if s > 0 else list(reversed(ring)), True)], L.scoop)
        keep = lambda x, y, ring=ring: inside(ring, x, y)  # noqa: E731
        sheet.fill(keep, L.scoop, 4.2)
        parts.append(neogeo_stick.true_normals(tint(sheet.build("scoop", keep, m["satin"]), m), L.scoop))
        line = [rim[-1]] + mouth + [rim[0]]
        parts.append(tint(facing(strip("end", [raised(line, floor), raised(line, L.scoop)], m["satin"]), 0, -s), m, "under"))
    return parts


def reset(m):
    """RESET's bowl, its rim soft and its wall steep, and the button about the bowl's floor."""
    R = L.RESET
    rows = []
    for r, up in ((R["foot"], 0.0), (13.2, 0.10), (15.2, 0.38), (17.6, 0.68), (19.8, 0.88), (R["r"], 1.0)):
        rows.append([(x, y, R["floor"] + (L.surface(x, y) - R["floor"]) * up) for x, y in ring_about(R["at"], r)])
    bowl = strip("bowl", [list(reversed(row)) for row in rows], m["satin"], closed=True)
    floor = flat(m, list(rows[0]), (0, 0, 1), "dark")
    tall = R["top"] - R["floor"]
    r = R["button"]
    button = lathe("reset", [(r, -1.0), (r, tall - 1.0), (r - 0.4, tall - 0.3), (r - 1.2, tall), (r * 0.5, tall + 0.25), (0.0, tall + 0.3)], m["satin"], 28)
    return [finished(tint(bowl, m), 60.0), floor], (finished(tint(button, m, "button"), 35.0), Vector((*R["at"], R["floor"])))


# ---- The front -----------------------------------------------------------------------------------------------------------------

def ports(m, P, y, tinted):
    """A console's two ports (P: neogeo_layout.PORT or as it) in its front, at y: their rims standing out, their hollows and pins;
    tinted(obj, m, tone) colours a part."""
    parts = []
    outline = lambda d, out, x: [(x + a, y - out, P["z"] + b) for a, b in d_outline(2 * (P["top"] - d), 2 * (P["foot"] - d), 2 * (P["half"] - d), 2.4 - d)]  # noqa: E731
    face = lambda corners, tone: tinted(quads("face", [(corners, (0, -1, 0))], m["satin"]), m, tone)  # noqa: E731
    for x in (-P["x"], P["x"]):
        rim = strip("rim", [outline(d, out, x) for d, out in ((0.0, 0.0), (0.0, 0.7), (0.3, 0.9), (0.8, 0.9), (1.1, 0.6), (1.1, 0.0))], m["satin"], closed=True)
        if rim.data.polygons[0].normal.dot(rim.data.polygons[0].center - Vector((x, y, P["z"]))) < 0:
            rim.data.flip_normals()
        parts += [finished(tinted(rim, m, "body"), 40.0), face(outline(1.1, 0.1, x), "dark")]
        for a in (x - 7.8 + 2.6 * k for k in range(7)):
            parts.append(face([(a + dx, y - 0.15, P["z"] + z) for dx, z in ((-0.25, 2.0), (0.25, 2.0), (0.25, 2.6), (-0.25, 2.6))], "metal"))
    return parts


def slider(m):
    """POWER about its middle: a ribbed bar standing out of its slot."""
    S = L.SLIDER
    half, (low, high) = S["half"], S["z"]
    tall = (high - low) / 2
    parts = [tint(box("slider", -half, half, -0.9, 0.0, -tall, tall, m["satin"]), m)]
    for k in range(5):
        x = -4.8 + 2.4 * k
        parts.append(tint(box("rib", x - 0.6, x + 0.6, -1.7 if k != 2 else -2.1, -0.8, -tall + 0.4, tall - 0.4, m["satin"]), m))
    return join(parts, "slider"), Vector((S["x"], -0.02, (low + high) / 2))


# ---- The focused clip -----------------------------------------------------------------------------------------------------------

ON, OFF = 10, 282                                           # POWER slides, twice
PRESSES = dict(start=(28,), a=(62, 140, 190), b=(102, 149, 181), c=(158, 172, 236), d=(165, 236), reset=(262,))
ROLLS = ((46, 64, -90.0, 0.0), (86, 104, -90.0, -180.0), (210, 238, -90.0, 270.0))      # the lever: from, to, and the way it leans at each (0 right, 90 up)
LEAN = 15.0


def tap(f, f0, hold=3):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 8 + hold)))


def lever(f):
    """The lever, leaning round a quarter, or the whole way round; shaken while the four buttons go."""
    for f0, f1, a0, a1 in ROLLS:
        if f0 - 5 <= f <= f1 + 8:
            lean = LEAN * smooth(phase(f, f0 - 5, f0)) * (1 - smooth(phase(f, f1 + 2, f1 + 8)))
            a = math.radians(a0 + (a1 - a0) * smooth(phase(f, f0, f1)))
            return Pose(pitch=-lean * math.sin(a), roll=lean * math.cos(a))
    if 130 <= f <= 196:
        k = math.sin(math.pi * phase(f, 130, 196)) ** 0.5
        return Pose(roll=0.8 * LEAN * k * math.sin(2 * math.pi * (f - 130) / 16.5))
    return Pose()


def timeline(f, normals):
    on = smooth(phase(f, ON, ON + 6)) * (1 - smooth(phase(f, OFF, OFF + 6)))
    poses = {"power": Pose(x=L.SLIDER["travel"] * on), "lever": lever(f)}
    for name, hits in PRESSES.items():
        deep = max((tap(f, f0) for f0 in hits), default=0.0)
        poses[name] = Pose(z=-1.6 * deep) if name == "reset" else Pose(*(normals[name] * (-1.5 if name == "start" else -2.4) * deep))
    return poses


# ---- Main -----------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    prints = {name: bpy.data.images.load(os.path.join(images, f"neogeo_{name}.png")) for name in ("print", "stick")}
    m = materials(L.COLOURS, ROUGHNESS, dict(satin=prints["print"], matte=prints["print"], stick=prints["stick"], gloss=prints["stick"]))

    bowl, button = reset(m)
    edge, sides = walls(m)
    still = sides + [top(m)] + ledge(m) + slot(m) + bowl + ports(m, L.PORT, 0.0, tint)
    parts = dict(power=slider(m), reset=button)
    for part, where in parts.values():
        part.location = where
    for objects, lamps in ((still + [part for part, _ in parts.values()], L.LAMPS), ([edge], L.EDGE_LAMPS)):
        lit(objects, still + [edge], *L.VIEW, L.SWATCHES, (L.ATLAS, L.ATLAS), reach=26.0, strength=0.72, rays=56, boxes=L.BOXES, lamps=lamps)
    stick, held, normals = neogeo_stick.build(m)
    parts.update(held)
    for name, (part, _) in parts.items():
        part.name = name
    whole = join(still + [edge, stick], "neogeo")
    finish("neogeo", whole, parts, lambda f: timeline(f, normals), L.LENGTH, *L.VIEW, out, "Neo Geo", shaded=True)


if __name__ == "__main__":
    main()
