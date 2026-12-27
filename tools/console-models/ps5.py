"""The console theme's PlayStation 5 system model (godot/themes/console/models/systems/ps5.glb): the first PlayStation 5 with
its disc drive, standing on its stand, and its DualSense leaning on its side.

Built in Blender from ps5_layout.py's measurements, whose docstring says how they were taken. Each white panel is a shell through
its outer face's curve in plan at every height (ps5_layout.panel): twisted, its corners rounded, its inner face a wall's thickness
in; the disc slot is a trough sunk in the right one's drive face. The black core's glossy front runs up and over the top, a strip
of lights along each edge; beside it the louvres, set in, reach the panels; the back is ribbed, with its ports. ps5_pad.py builds
the DualSense. No cable: it is wireless. The white's light is baked into its vertex colours (ps5_layout.plastic, over relief.shade's
occlusion), the gloss's reflections and the louvres are printed.

A node tree (card.finish): the root holding the set; the set holding the disc (resting out of sight in the drive), the lights in
their two colours, each at two strengths with its glow on the panels, and the DualSense's sticks, d-pad, buttons and lights.

The `focused` clip (9 s, looping): the disc slides into the slot upright; the lights pulse blue as the console starts and stay
white; the DualSense's come on, and the game's played; then the white pulses, the lights go out and the disc comes back.

Six materials and two 1024² textures. Run from the repo root:

    python tools/console-models/ps5_print.py artifacts/ps5
    blender -b --factory-startup --python tools/console-models/ps5.py -- artifacts/ps5 godot/themes/console/models/systems/ps5.glb
"""

import bisect
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps5_layout as L  # noqa: E402
import ps5_pad  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(shell=0.6, gloss=0.16, matte=0.7, pad=0.6, shine=0.3, disc=0.25)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
PARTS = Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
C, S = L.CORE, L.SLOT


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


# ---- The panels --------------------------------------------------------------------------------------------------------------

class Line:
    """A line of (x, y) points measured along its length."""

    def __init__(self, points):
        self.points, self.at = points, [0.0]
        for p, q in zip(points, points[1:]):
            self.at.append(self.at[-1] + math.dist(p, q))
        self.length = self.at[-1]

    def point(self, s):
        k = min(max(bisect.bisect_right(self.at, s) - 1, 0), len(self.points) - 2)
        t = (s - self.at[k]) / (self.at[k + 1] - self.at[k])
        return tuple(a + (b - a) * t for a, b in zip(self.points[k], self.points[k + 1]))

    def inward(self, s):
        """The way into the panel from there: towards the console's middle."""
        (x0, y0), (x1, y1) = self.point(max(0.0, s - 0.5)), self.point(min(self.length, s + 0.5))
        long = math.hypot(x1 - x0, y1 - y0)
        return -(y1 - y0) / long, (x1 - x0) / long


def heights():
    """The rows a panel is made of: close at its rounded corners, one each side of the slot's ends."""
    low, high = S["z"]
    ends = [0.0, 0.5, 1.6, 3.2, 5.0, 7.2]
    middle = [low - 0.02, low, *[low + (high - low) * k / 8 for k in range(1, 8)], high, high + 0.02]
    rest = [high + (L.HEIGHT - 7.2 - high) * k / 13 for k in range(1, 13)]
    return ends + [16.0] + middle + rest + [L.HEIGHT - z for z in reversed(ends)]


def rounded_in(z, r):
    """How far a panel's edge is set in at height z by its rounded corners."""
    d = min(z, L.HEIGHT - z)
    return 0.0 if d >= r else r - math.sqrt(max(0.0, r * r - (r - d) ** 2))


def columns(way, z, line, corner):
    """Where along its line a panel's columns run, those at the slot's lips first after the front edge."""
    a, b = rounded_in(z, L.ROUND["front"]), line.length - rounded_in(z, L.ROUND["back"])
    if way < 0:
        return [a + (b - a) * (k / 15) ** 1.25 for k in range(16)]
    turn, soft = corner
    lip_z = min(z, S["z"][1])
    lipped, (lip_turn, lip_soft) = L.panel(1, lip_z)
    front, reach = lipped[0][0], (lip_turn + lip_soft)
    slope = (L.at_height(L.RIGHT, lip_z)[2] - front) / reach
    lips = [(x - front) / slope / lip_turn for x in S["lips"]]                   # held above the slot, as a share of the face
    lips = [turn * t for t in (lips[0], lips[0] * 0.9 + lips[1] * 0.1, lips[0] * 0.7 + lips[1] * 0.3, lips[0] * 0.15 + lips[1] * 0.85, lips[1])]
    face = [a] + [a + t * (turn - a) / turn for t in lips] + [turn, turn + soft * 0.45, turn + soft * 0.9, turn + soft * 1.4, turn + soft * 2.0]
    return face + [face[-1] + (b - face[-1]) * k / 9 for k in range(1, 10)]


def cells(part, across, rows, columns, tone, mat):
    """Colours some of a strip's quads, by their row and column."""
    if mat.name not in part.data.materials:
        part.data.materials.append(mat)
    uv, layer, index = PRINT.swatch(tone)(None), part.data.uv_layers.active.data, part.data.materials.find(mat.name)
    for r in rows:
        for c in columns:
            polygon = part.data.polygons[r * across + c]
            polygon.material_index = index
            for loop in polygon.loop_indices:
                layer[loop].uv = uv


def panel(m, way):
    """One white panel: its outer face, its inner one and the rim between them."""
    zs = heights()
    outer, inner = [], []
    for z in zs:
        points, corner = L.panel(way, z)
        line = Line(points)
        at = columns(way, z, line, corner)
        row = [line.point(s) for s in at]
        back = [tuple(p + L.THICK * q for p, q in zip(line.point(s), line.inward(s))) for s in at]
        lead = Vector((L.inner_edge(way, z), -0.4)) - Vector(line.point(0.0))    # its front edge is cut square to the front
        back[0] = tuple(Vector(row[0]) + lead)
        if way > 0 and S["z"][0] <= z <= S["z"][1]:
            (x, y), belly = S["slit"][0], S["belly"] * math.sin(math.pi * (z - S["z"][0]) / (S["z"][1] - S["z"][0]))
            row[2], row[3], row[4] = S["slope"], (x - belly, y + 0.6 * belly), S["slit"][1]
        outer.append([(way * x, y, z) for x, y in row])
        inner.append([(way * x, y, z) for x, y in back])
    order = (lambda rows: rows) if way > 0 else (lambda rows: [list(reversed(r)) for r in rows])
    face = tint(strip("panel", order(outer), m["shell"]), m["shell"], "panel")
    wall = tint(strip("panel", order([list(reversed(r)) for r in inner]), m["shell"]), m["shell"], "inside")
    ring = lambda rows: [r[0] for r in rows] + rows[-1][1:] + [r[-1] for r in reversed(rows[:-1])] + rows[0][-2:0:-1]  # noqa: E731
    edge = [ring(outer), ring(inner)]
    edge = [list(reversed(r)) for r in edge] if way > 0 else edge
    rim = tint(strip("panel", edge, m["shell"], closed=True), m["shell"], "rim")
    if way > 0:
        low, high = S["z"]
        rows = [k for k, z in enumerate(zs[:-1]) if low - 0.05 < z < high + 0.01]
        cells(face, len(outer[0]) - 1, rows, (1, 2, 3, 4), "trough", m["shell"])
        cells(face, len(outer[0]) - 1, rows[1:-1], (3,), "dark", m["gloss"])      # the glossy black shines least
        y, (z0, z1) = L.SONY["y"], L.SONY["z"]
        uv = PRINT.uv("sony", z1 - z0, 8.4)
        word = quads("sony", [([(L.panel_x(1, v, z) - L.THICK - 0.12, v, z) for v, z in ((y + 4.2, z0), (y - 4.2, z0), (y - 4.2, z1), (y + 4.2, z1))], (-1, 0, 0))], m["shell"])
        paint(word, m["shell"], lambda co: uv(co.z - z0, y + 4.2 - co.y), lambda c, n, kind: True)
        return [smoothed(p, 38.0) for p in (face, wall, rim)] + [word]
    w, y, z = L.LOGO["size"] * 1.25, L.LOGO["y"], L.LOGO["z"]
    uv = PRINT.uv("mark", w, w)
    corners = [(-L.panel_x(-1, v, h) - 0.12, v, h) for v, h in ((y + w / 2, z - w / 2), (y - w / 2, z - w / 2), (y - w / 2, z + w / 2), (y + w / 2, z + w / 2))]
    logo = quads("mark", [(corners, (-1, 0, 0))], m["shell"])
    paint(logo, m["shell"], lambda co: uv(y + w / 2 - co.y, z + w / 2 - co.z), lambda c, n, kind: True)
    return [smoothed(p, 38.0) for p in (face, wall, rim)] + [logo]


# ---- The core -------------------------------------------------------------------------------------------------------------------

def arc(y, z, radii, start, end, n):
    turn = [math.radians(start + (end - start) * k / n) for k in range(n + 1)]
    return [(y + radii[0] * math.cos(a), z + radii[1] * math.sin(a)) for a in turn]


def path(deep=0.0):
    """Up the core's front from its foot and over its top to the seam at its back, set in by deep: [(y, z, half widths left and
    right)]."""
    f, r, (R, down), top = C["front"], C["foot_r"], C["top_r"], C["top"]
    line = arc(f + r, C["foot"] + r, (r - deep, r - deep), 270, 180, 4)
    line += [(f + deep, z) for z in (30, 48, 66, 84, 102, 120, 138, 156, 174, 192, 205, 222, 240, 258, 278)]
    line += arc(f + R, top - down, (R - deep, down - deep), 180, 90, 10)
    line += [(y, top - deep) for y in (100.0, 140.0, 180.0, 210.0)]
    line += arc(C["back"] - C["back_r"], top - C["back_r"], (C["back_r"] - deep, C["back_r"] - deep), 90, 0, 4)
    out = []
    for y, z in line:
        if y <= f + R:
            half = L.smooth_table(L.GLOSS, z)
            sides = (-half, half)
        else:
            t = (y - f - R) / (C["back"] - f - R)
            sides = tuple(a + (b - a) * t for a, b in zip(*L.OVER))
        out.append((y, z, *sides))
    return out


def beside(way, y, z):
    """Where the louvres beside the gloss end: inside the panel's wall, or short of the slot's trough."""
    out = L.panel_x(way, max(y, 0.0), min(max(z, 0.0), L.HEIGHT)) - 1.4
    return way * (min(out, 25.6) if way > 0 and z < S["z"][1] + 10 else out)


def core(m):
    """The glossy front and top, its edges, and the louvres set in beside it."""
    way, low = path(), path(C["deep"])
    foot, wide = L.BAND[1], L.BAND[0]
    rows = [[(x0 + (x1 - x0) * k / 4, y, z) for k in range(5)] for y, z, x0, x1 in way]
    gloss = tint(strip("gloss", rows, m["gloss"]), m["gloss"], "gloss_top")
    uv = PRINT.uv("band", *L.BAND)
    front = lambda c: c.y < C["front"] + C["top_r"][0] * 0.98  # noqa: E731
    paint(gloss, m["gloss"], lambda co: uv(co.x + wide / 2, foot - co.z), lambda c, n, kind: front(c))
    parts = [smoothed(gloss, 50.0)]
    louvre = PRINT.uv("louvre", 22.0, L.BAND[1])
    for side, k in ((-1, 2), (1, 3)):
        edge = [(p[k], p[0], p[1]) for p in way]
        root = [(p[k], q[0], q[1]) for p, q in zip(way, low)]
        far = [(beside(side, q[0], q[1]), q[0], q[1]) for q in low]
        turned = lambda *lines, side=side: [list(line) for line in (lines if side > 0 else lines[::-1])]  # noqa: E731
        wall = strip("gloss", [list(r) for r in zip(*turned(edge, root))], m["gloss"])
        parts.append(tint(wall, m["gloss"], "wall"))
        gap = tint(strip("louvre", [list(r) for r in zip(*turned(root, far))], m["matte"]), m["matte"], "dark")
        paint(gap, m["matte"], lambda co, side=side: louvre(min(22.0, max(0.0, abs(co.x) - L.smooth_table(L.GLOSS, co.z))), foot - co.z), lambda c, n, kind: front(c))
        parts.append(smoothed(gap, 50.0))
    return parts


def back(m):
    """The ribbed back between the seam and the foot, printed, and the core's underside."""
    y, z1, z0 = C["back"], C["top"] - C["back_r"], C["foot"]
    (a, b), (c, d) = L.SPINE
    wall = quads("back", [([(d, y, z0), (c, y, z0), (a, y, z1), (b, y, z1)], (0, 1, 0))], m["matte"])
    uv = PRINT.uv("back", 90.0, C["top"])
    paint(wall, m["matte"], lambda co: uv(45.0 - co.x, C["top"] - co.z), lambda c, n, kind: True)
    parts = [wall]
    half = L.GLOSS[0][1]
    under = [(-half, C["front"] + C["foot_r"], z0), (half, C["front"] + C["foot_r"], z0), (d, y, z0), (c, y, z0)]
    parts.append(tint(quads("under", [(under, (0, 0, -1))], m["matte"]), m["matte"], "dark"))
    for way, low, high in ((-1, c, a), (1, d, b)):                                                # in to the panels
        levels = [z0 + (z1 - z0) * k / 8 for k in range(9)]
        near = [(way * (L.panel_x(way, 190.0, z) - 1.4), 190.0, z) for z in levels]
        far = [(low + (high - low) * k / 8, y, z) for k, z in enumerate(levels)]
        parts.append(tint(strip("side", [list(r) for r in zip(*((near, far) if way > 0 else (far, near)))], m["matte"]), m["matte"], "wall"))
    return parts


def stand(m):
    x, y = L.STAND["at"]
    part = lathe("stand", list(L.STAND["profile"]), m["matte"], 56)
    tint(part, m["matte"], "stand")
    paint(part, m["matte"], PRINT.swatch("groove"), lambda c, n, kind: -19.9 < c.z < -17.6)
    part.data.transform(Matrix.Translation((x, y, 0.0)))
    return smoothed(part, 40.0)


def lights(m, tone, panels):
    """The strips along both edges of the gloss lit, and their glow: on the louvres and across the panels' inner faces, whose own
    shade it fades into."""
    way, low, h1 = path(-0.12), path(C["deep"] - 0.15), C["top"]
    rows = [k for k, p in enumerate(way) if p[1] >= L.LIGHT["low"] - 5.0 and p[0] < 190.0]
    w, line, side_at = L.LIGHT["width"], L.LIGHT["line"], L.LIGHT["side"]
    glow = PRINT.uv(tone, 1.0, 1.0)
    dull, bright = [], []

    def lit_strip(name, side, columns, mat):
        """A strip through columns of points out from the core, each (how far across the glow's print it is, a point for each row)."""
        lines = [points for _, points in columns]
        part = strip(name, [list(r) for r in zip(*(lines if side > 0 else lines[::-1]))], m[mat])
        table = [(Vector(p), across) for across, points in columns for p in points]
        paint(part, m[mat], lambda co: glow(min(table, key=lambda e: (e[0] - co).length)[1], fade(co.z, co.y, h1)), lambda c, n, kind: True)
        return part

    for side, k in ((-1, 2), (1, 3)):
        edge = [(way[r][k] - side * w, *way[r][:2]) for r in rows]
        lip = [(way[r][k] + side * 0.12, *way[r][:2]) for r in rows]
        root = [(way[r][k] + side * 0.12, *low[r][:2]) for r in rows]
        far = [(beside(side, *low[r][:2]) - side * 1.55, *low[r][:2]) for r in rows]
        bright.append(lit_strip("line", side, [(0.01, edge), (0.03, lip)], "gloss"))
        bright.append(lit_strip("glow", side, [(line + 0.06, lip), (side_at - 0.03, root)], "gloss"))
        bright.append(lit_strip("glow", side, [(line + 0.06, root), (side_at - 0.03, far)], "matte"))
        columns = []
        for t in (0.0, 0.18, 0.4, 0.7, 1.0):                                           # across the panel's inner face
            points = []
            for r in rows:
                (y, z), up = low[r][:2], Vector((way[r][0] - low[r][0], way[r][1] - low[r][1])).normalized()
                reach = 34.0                                                            # to the panel's edge, or that far
                if up.x < -0.05:
                    reach = min(reach, (y - 0.8) / -up.x)
                if up.y > 0.05:
                    reach = min(reach, (L.HEIGHT - 1.0 - z) / up.y)
                v, h = y + up.x * reach * t, z + up.y * reach * t
                points.append((side * (L.panel_x(side, v, h) - L.THICK - 0.6), v, h))
            columns.append((side_at + 0.02 + (0.97 - side_at) * t, points))
        dull.append(smoothed(lit_strip("glow", side, columns, "shell"), 50.0))
    shade(dull, panels, reach=26.0, strength=0.55, rays=48)
    lit(dull)
    x, y, wide, high = L.REGIONS[tone]
    for part in dull:                                                                   # lit where the glow is, in the panel's shade beyond it
        colours, uvs = part.data.color_attributes["Shade"].data, part.data.uv_layers.active.data
        for loop in part.data.loops:
            u, v = uvs[loop.index].uv
            across, down = (u * L.ATLAS - x) / wide, ((1 - v) * L.ATLAS - y) / high
            k, own = L.fading(down) * L.spreading((across - side_at) / (1 - side_at)), colours[loop.index].color[0]
            colours[loop.index].color = (*[own + (1 - own) * k] * 3, 1.0)
    shade(bright, panels, strength=0.0)
    return join(dull + bright, "light")


def fade(z, y, top):
    """How far down the glow's print a point is: bright over the top's curve, gone at the strips' foot."""
    return min(0.99, max(0.01, (top - z) / (top - L.LIGHT["low"]) + max(0.0, (y - 120.0) / 80.0)))


def disc(m):
    r, t = L.DISC["diameter"] / 2, L.DISC["thickness"]
    part = lathe("disc", [(0.01, -t / 2), (r, -t / 2), (r, t / 2), (0.0, t / 2)], m["disc"], 56)
    coloured(part, m["disc"], PARTS, "metal")
    label = PARTS.uv("disc", 2 * r, 2 * r)
    paint(part, m["disc"], lambda co: label(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.9)
    part.data.transform(Matrix.Rotation(math.radians(90.0), 4, "X") @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
    return smoothed(part, 30.0)


def lit(objects):
    """Bakes the way each white part faces (ps5_layout.plastic) over its shade."""
    for obj in objects:
        mesh = obj.data
        layer = mesh.color_attributes["Shade"]
        for loop, normal in zip(mesh.loops, mesh.corner_normals):
            v = layer.data[loop.index].color[0] * L.plastic(normal.vector, mesh.vertices[loop.vertex_index].co.z)
            layer.data[loop.index].color = (v, v, v, 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

IN, ON, WHITE_AT, OFF, DARK, OUT = (8, 46), 50, 98, 212, 232, (222, 262)      # the disc; blue, white, pulsing white, off; the disc
LIGHTS = ("blue_low", "blue", "white_low", "white")                              # the strips' colours, each a part
HITS = dict(cross=(112, 134, 156, 184), circle=(122, 166, 198), square=(146,), triangle=(176,))


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def disc_at(f):
    """How far out of its seat the disc is, how far it has turned, and its size."""
    (a, b), (c, d) = IN, OUT
    if f < a or f >= d:                                     # in its seat, so the card's fit doesn't count where it waits
        return 0.0, 0.0, HIDDEN
    going, coming = smooth(phase(f, a + 14, b)), smooth(phase(f, c, d - 14))
    size = back_out(phase(f, a, a + 8)) if f < 150 else 1 - ease_in(phase(f, d - 9, d))
    return L.DISC["out"] * (1 - going + coming), 220.0 * (going - coming), max(HIDDEN, min(1.0, size))


def light_at(f):
    """Which lights show: blue rising and falling as the console starts, white while it runs, white falling and rising as it goes
    off."""
    if ON <= f < WHITE_AT:
        level = 0.5 - 0.5 * math.cos(2 * math.pi * (f - ON) / 24.0)
        return "blue" if level > 0.66 else "blue_low" if level > 0.2 else None
    if WHITE_AT <= f < OFF:
        return "white"
    if OFF <= f < DARK:
        level = 0.5 + 0.5 * math.cos(2 * math.pi * (f - OFF) / 13.3)
        return "white" if level > 0.66 else "white_low" if level > 0.2 else None
    return None


def timeline(f, normal):
    """Every part's pose. normal: the way out of the controller's face, which its buttons sink along."""
    out, turn, size = disc_at(f)
    t = phase(f, 104, 210)
    k = min(1.0, 5.0 * t, 5.0 * (1 - t)) if 0 < t < 1 else 0.0
    tilt = L.PAD["tilt"]
    wave = lambda turns, amount, shift=0.0: amount * k * math.sin(2 * math.pi * turns * t + shift)  # noqa: E731
    poses = {"disc": Pose(y=-out, pitch=turn, scale=size), "pad_light": Pose() if WHITE_AT <= f < OFF else Pose(scale=HIDDEN),
             "left": Pose(pitch=wave(3.0, tilt), roll=wave(2.0, tilt, 1.4)), "right": Pose(pitch=wave(2.0, tilt * 0.8, 1.0), roll=wave(3.0, tilt * 0.8)),
             "dpad": Pose(pitch=wave(2.0, 2.5), roll=wave(3.0, 2.5, 0.8))}
    for name in LIGHTS:
        poses["light_" + name] = Pose() if light_at(f) == name else Pose(scale=HIDDEN)
    for name, hits in HITS.items():
        poses[name] = Pose(*(normal * -L.PAD["press"] * max(tap(f, f0) for f0 in hits)))
    return poses


# ---- Main --------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (L.YAW, L.PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    prints = {name: bpy.data.images.load(os.path.join(images, f"ps5_{name}.png")) for name in ("print", "parts")}
    of = dict(shell="print", gloss="print", matte="print", pad="parts", shine="parts", disc="parts")
    m = materials(L.COLOURS, ROUGHNESS, {name: prints[image] for name, image in of.items()})

    panels = panel(m, -1) + panel(m, 1)
    dark = core(m) + back(m) + [stand(m)]
    shade(panels, panels + dark, reach=26.0, strength=0.55, rays=64)
    lit(panels)
    shade(dark, panels + dark, reach=22.0, strength=0.6, rays=48)
    parts = {"disc": (disc(m), Vector((S["disc"], L.DISC["seat"], sum(S["z"]) / 2)))}
    for tone in LIGHTS:
        parts["light_" + tone] = (lights(m, tone, panels + dark), Vector((0.0, 0.0, 0.0)))
    shade([parts["disc"][0]], panels, strength=0.0)
    pad, held, normal = ps5_pad.build(m)
    parts.update(held)
    whole = join(panels + dark + [pad], "ps5")
    for name, (part, _) in parts.items():
        part.name = part.data.name = name
    finish("ps5", whole, parts, lambda f: timeline(f, normal), L.LENGTH, yaw, pitch, out, "PlayStation 5", shaded=True)


if __name__ == "__main__":
    main()
