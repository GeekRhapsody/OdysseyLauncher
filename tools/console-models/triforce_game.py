"""Renders the race on Triforce's screen: Novalane, a made-up race of hovering machines, in 3D, for triforce_screens.py to draw its figures over.

The player's blue machine flies along a dark, glassy track with glowing edges, hung high over a sea of clouds between the white towers of a city in
the sky: down the straight, into a long banked climb to the right, over into a steep drop to the left, and up to the line that starts the final lap,
passing its rivals on the way. It's where triforce_layout's along, LANES and steer put it, so it answers the card's own wheel, and its flames and
the camera answer BOOST. It is drawn as a GameCube drew: smooth shapes, painted textures, soft light and glows, where Model 2's race is flat
polygons. It writes a frame for each of the clip's frames of play (<frame>.png, 640 x 480) to a folder. Run it from the repo root:

    blender -b --factory-startup --python tools/console-models/triforce_game.py -- artifacts/console-paintings artifacts/triforce/play [first last]

Metres: along the track (s), across it (u, to the right) and up off it.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import triforce_layout as L  # noqa: E402
from arcade_kit import keyed  # noqa: E402
from arcade_kit_build import flat, loft, mesh, stage  # noqa: E402
from model2_game import joined, lin, picture, textured  # noqa: E402

HALF = 13.0                    # half the track's width
STEP = 4                       # metres between the track's sections
LAST = 2300                    # what's built of it
GRAIN = 5                      # how long the pieces of everything lying on it are: all the same, so that nothing pokes through
CLOUDS = -150.0                # how far under the start the clouds are
GATES = (70.0, 620.0, 1180.0, L.along(L.FINAL))         # the rings over the track; the last stands on the line
PLATES = [(250.0, 4.0), (470.0, -4.0), (700.0, 5.0), (905.0, 4.0), (1060.0, 0.0), (1330.0, -2.0)]                      # the boost plates: where, and their middle
# The rivals: where each starts, its lane, its speed and its colours
RIVALS = [(34.0, 4.5, 128.0, 0), (52.0, 6.5, 130.0, 1), (100.0, 7.5, 137.0, 2), (150.0, -5.0, 139.0, 3), (240.0, 7.5, 142.0, 1), (330.0, -2.0, 146.0, 0), (420.0, 5.0, 149.0, 2)]


# ---- The track's path --------------------------------------------------------------------------------------------------------

def frames():
    """The track's sections, every STEP metres: its middle, and which way right, ahead and up are."""
    at, heading, out = Vector((0.0, 0.0, 0.0)), 0.0, []
    for s in range(0, LAST + 1, STEP):
        heading += keyed(L.TURNS, s) * STEP / L.RADIUS
        climb = math.atan(keyed(L.CLIMBS, s) * 0.42)
        ahead = Vector((math.sin(heading) * math.cos(climb), math.cos(heading) * math.cos(climb), math.sin(climb)))
        flat_right = Vector((math.cos(heading), -math.sin(heading), 0.0))
        roll = math.radians(keyed(L.ROLLS, s))
        up = flat_right.cross(ahead)
        right = flat_right * math.cos(roll) - up * math.sin(roll)
        out.append((at.copy(), right, ahead, right.cross(ahead)))
        at += ahead * STEP
    return out


TRACK = frames()


def frame_at(s):
    k = min(max(s / STEP, 0.0), len(TRACK) - 1.001)
    i = int(k)
    return [a.lerp(b, k - i) for a, b in zip(TRACK[i], TRACK[i + 1])]


def point(s, u, up=0.0):
    """A point of the track: u to the right of its middle, and up off it; its edges curl up a little."""
    at, right, _, above = frame_at(s)
    return at + right * u + above * (up + 0.0042 * u * u)


def strips(name, spans, mats, which, lift=0.0):
    """Quads lying along the track from spans of (s0, s1, u0, u1), which(k) choosing each one's material; long ones follow its bends."""
    verts, faces, picks = [], [], []
    for k, (s0, s1, u0, u1) in enumerate(spans):
        n = max(1, math.ceil((s1 - s0) / GRAIN))
        for i in range(n):
            a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
            at = len(verts)
            verts += [point(a, u0, lift), point(a, u1, lift), point(b, u1, lift), point(b, u0, lift)]
            faces.append([at, at + 1, at + 2, at + 3])
            picks.append(which(k))
    return mesh(name, verts, faces, mats, picks)


def sweep(name, outline, mat):
    """A bar that runs along the track, outline its section as (u, up) points."""
    rings = [[point(s, u, up) for u, up in outline] for s in range(0, LAST - GRAIN, GRAIN)]
    obj = mesh(name, *loft(rings), [mat])
    obj.visible_shadow = False
    return obj


def build_track(m):
    columns = [-HALF + 2 * HALF * i / 8 for i in range(9)]
    rows = [(s, s + GRAIN, a, b) for s in range(0, LAST - 20, GRAIN) for a, b in zip(columns, columns[1:])]
    strips("road", rows, [m["road"], m["road2"]], lambda k: (k // 8 // 4) % 2).visible_shadow = False        # its own folds would throw teeth on it
    strips("panels", [(s, s + 10.0, side * 8.6 - 1.7, side * 8.6 + 1.7) for s in range(0, LAST - 30, 20) for side in (-1, 1)], [m["panel"]], lambda k: 0, 0.03)
    strips("middle", [(s, s + 10.0, -0.22, 0.22) for s in range(0, LAST - 30, 20)], [m["line"]], lambda k: 0, 0.04)
    for side in (-1, 1):
        u = side * HALF
        sweep("wall", [(u, -0.2), (u + side * 1.3, 0.5), (u + side * 1.5, 1.5), (u + side * 0.5, 1.5), (u - side * 0.1, 0.3)], m["white"])
        sweep("rail", [(u + side * 0.45, 1.55), (u + side * 1.35, 1.55), (u + side * 1.3, 2.05), (u + side * 0.5, 2.05)], m["pink"] if side < 0 else m["cyan"])
        strips("edge", [(s, s + 10.0, *sorted((u - side * 0.9, u - side * 0.35))) for s in range(0, LAST - 30, 10)], [m["pink"] if side < 0 else m["cyan"]], lambda k: 0, 0.04)
        strips("posts", [(s, s + 1.2, *sorted((u - side * 2.2, u - side * 1.0))) for s in range(0, LAST - 30, 20)], [m["line"]], lambda k: 0, 0.04)
    sweep("under", [(-HALF - 1.2, -1.5), (HALF + 1.2, -1.5), (HALF * 0.6, -3.6), (-HALF * 0.6, -3.6)], m["hull"])
    for s, u in PLATES:
        strips("plate", [(s, s + 10.0, u - 2.6, u + 2.6)], [m["plate"]], lambda k: 0, 0.06)
        for k in range(3):
            a = s + 1.0 + 3.4 * k
            verts = [point(a, u - 2.2, 0.1), point(a + 2.0, u, 0.1), point(a, u + 2.2, 0.1), point(a + 1.3, u + 2.2, 0.1), point(a + 3.3, u, 0.1), point(a + 1.3, u - 2.2, 0.1)]
            mesh("arrow", verts, [[0, 1, 4, 5], [1, 2, 3, 4]], [m["arrow"]])
    line = L.along(L.FINAL)
    strips("line", [(line + 2.0 * j, line + 2.0 * (j + 1), -12.0 + 2.0 * i, -10.0 + 2.0 * i) for j in range(3) for i in range(12)], [m["white"], m["dark"]], lambda k: (k // 12 + k % 12) % 2, 0.06)


def ring(radius, tube, sides=40, around=8):
    """A ring standing across the track, its foot open under it."""
    rows = []
    for i in range(sides + 1):
        a = math.radians(-118.0 + 236.0 * i / sides)
        mid = Vector((radius * math.sin(a), 0.0, radius * 0.82 * math.cos(a) + radius * 0.34))
        out = Vector((math.sin(a), 0.0, math.cos(a)))
        rows.append([mid + out * (tube * math.cos(b)) + Vector((0.0, tube * 1.6 * math.sin(b), 0.0)) for b in (2 * math.pi * k / around for k in range(around))])
    return rows


def build_gates(m):
    for s in GATES:
        at, right, ahead, up = frame_at(s)
        place = Matrix.Translation(at) @ Matrix((right, ahead, up)).transposed().to_4x4()
        for radius, tube, mat in ((18.5, 1.5, m["white"]), (16.6, 0.42, m["gold"])):
            hoop = mesh("gate", *loft(ring(radius, tube)), [mat])
            for poly in hoop.data.polygons:
                poly.use_smooth = True
            hoop.matrix_world = place


# ---- The city over the clouds --------------------------------------------------------------------------------------------------

def facade(rng, glass, frame):
    """A tower's wall: bands of glass between pale ribs, a few panes bright."""
    rows = np.zeros((128, 64, 3)) + frame
    for j in range(16):
        tone = np.array(glass) * (0.75 + 0.4 * rng.random())
        rows[j * 8 + 2:j * 8 + 8, :] = tone
        for i in range(8):
            if rng.random() < 0.16:
                rows[j * 8 + 2:j * 8 + 8, i * 8:i * 8 + 8] = np.array(glass) * 0.65 + np.array((255, 250, 226)) * 0.35
    rows[:, ::8] = frame
    return rows.clip(0, 255)


def tower(rng, mats, at, base, high, radius):
    """A slender round tower, swelling and narrowing, with a spire."""
    sides = 14
    levels = [(0.0, 1.0), (0.22, 0.86), (0.5, 0.94), (0.74, 0.72), (0.9, 0.5), (0.93, 0.66), (0.955, 0.16), (1.0, 0.03)]
    k = rng.uniform(0.85, 1.1)
    verts = [(at[0] + radius * w * (k if 0.3 < t < 0.8 else 1.0) * math.cos(2 * math.pi * i / sides), at[1] + radius * w * (k if 0.3 < t < 0.8 else 1.0) * math.sin(2 * math.pi * i / sides), base + high * t)
             for t, w in levels for i in range(sides + 1)]
    n = sides + 1
    faces = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(levels) - 1) for i in range(sides)]
    look = int(rng.integers(len(mats) - 1))
    obj = mesh("tower", verts, faces, mats, [look if j < 4 else len(mats) - 1 for j in range(len(levels) - 1) for i in range(sides)])
    uv = obj.data.uv_layers.new(name="UVMap")
    for loop in obj.data.loops:
        j, i = divmod(loop.vertex_index, n)
        uv.data[loop.index].uv = (i / sides * 4, levels[j][0] * high / 52.0)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def build_city(m, rng):
    looks = [((74, 168, 196), (236, 240, 244)), ((92, 140, 210), (226, 232, 240)), ((60, 186, 176), (244, 240, 230)), ((150, 150, 214), (232, 232, 244))]
    mats = [textured(f"facade{k}", picture(f"facade{k}", facade(rng, *look)), True, 0.24) for k, look in enumerate(looks)] + [m["white"]]
    parts = []
    for s in range(20, LAST - 60, 46):
        for side in (-1, 1):
            at, right, _, _ = frame_at(s)
            far = rng.uniform(58, 210)
            spot = at + Vector((right.x, right.y, 0.0)).normalized() * side * far
            if min((frame_at(t)[0].xy - spot.xy).length for t in range(0, LAST, 40)) < 44.0:
                continue
            high = rng.uniform(150, 330) + at.z - 30.0
            parts.append(tower(rng, mats, spot, CLOUDS - 30.0, high, rng.uniform(9, 22)))
    joined(parts, "city")


def build_sky(paintings):
    """The sky, painted, on a dome, and the sea of clouds under the track."""
    img = bpy.data.images.load(os.path.join(paintings, "triforce_nova_horizon.png"))
    count, rows, radius = 64, 12, 5000.0
    levels = [math.radians(-14.0 + 64.0 * j / rows) for j in range(rows + 1)]
    verts = [(radius * math.cos(e) * math.sin(a), radius * math.cos(e) * math.cos(a), radius * math.sin(e)) for e in levels for a in (2 * math.pi * i / count for i in range(count + 1))]
    faces = [[j * (count + 1) + i, (j + 1) * (count + 1) + i, (j + 1) * (count + 1) + i + 1, j * (count + 1) + i + 1] for j in range(rows) for i in range(count)]
    dome = mesh("sky", verts, faces, [textured("sky", img, False, 1.0, True)])
    uv = dome.data.uv_layers.new(name="UVMap")
    for loop in dome.data.loops:
        j, i = divmod(loop.vertex_index, count + 1)
        turn = i / count * 4
        across = turn % 2 if turn % 2 <= 1 else 2 - turn % 2            # the picture four times round, every second one its mirror image
        uv.data[loop.index].uv = (0.004 + 0.992 * across, 0.06 + 0.93 * j / rows)
    dome.visible_shadow = False
    return dome


# ---- The machines --------------------------------------------------------------------------------------------------------------

def soft(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.set_sharp_from_angle(angle=math.radians(40.0))
    return obj


def hull(name, sections, mats, pick, parent):
    """A body through sections of (y, half width, low, high): an eight-sided shape with a raised middle."""
    rings = [[(-w, y, (lo + hi) / 2), (-w * 0.72, y, hi * 0.82 + lo * 0.18), (-w * 0.28, y, hi), (w * 0.28, y, hi), (w * 0.72, y, hi * 0.82 + lo * 0.18), (w, y, (lo + hi) / 2), (w * 0.6, y, lo), (-w * 0.6, y, lo)]
             for y, w, lo, hi in sections]
    verts, faces = loft(rings)
    sides = len(faces) - 2
    return soft(mesh(name, verts, [list(reversed(f)) for f in faces], mats, [pick(i % 8) for i in range(sides)] + [0, 0], parent))


def build_machine(m, body, stripe, scale=1.0):
    """A hovering machine: a long pointed hull with a dark canopy, two pods out on wings, tail fins, and three engines with their flames."""
    ship = bpy.data.objects.new("ship", None)
    bpy.context.scene.collection.objects.link(ship)
    hull("body", [(3.6, 0.10, 0.45, 0.56), (2.4, 0.50, 0.36, 0.78), (0.8, 0.92, 0.28, 1.06), (-1.0, 1.10, 0.26, 1.22), (-2.3, 0.92, 0.30, 1.12), (-2.9, 0.66, 0.40, 0.98)], [body, stripe, m["dark"]],
         lambda i: 1 if i == 2 else 2 if i in (5, 6, 7) else 0, ship)
    hull("canopy", [(1.3, 0.14, 0.9, 1.06), (0.5, 0.42, 0.95, 1.42), (-0.5, 0.48, 1.0, 1.56), (-1.5, 0.20, 1.0, 1.30)], [m["glass"]], lambda i: 0, ship)
    flames = []
    for side in (-1, 1):
        pod = hull("pod", [(1.9, 0.10, 0.34, 0.44), (0.9, 0.36, 0.20, 0.66), (-1.2, 0.46, 0.16, 0.80), (-2.7, 0.42, 0.20, 0.76), (-3.1, 0.30, 0.28, 0.66)], [body, stripe, m["dark"]], lambda i: 1 if i == 2 else 2 if i in (6,) else 0, ship)
        pod.location.x = side * 1.95
        mesh("wing", [(side * 0.7, 0.9, 0.62), (side * 1.8, 0.2, 0.52), (side * 1.8, -2.0, 0.56), (side * 0.7, -2.3, 0.74), (side * 0.7, 0.9, 0.48), (side * 1.8, 0.2, 0.40), (side * 1.8, -2.0, 0.42), (side * 0.7, -2.3, 0.58)],
             [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [2, 6, 7, 3]], [body], parent=ship)
        mesh("fin", [(side * 1.95, -1.3, 0.7), (side * 1.95, -2.9, 0.7), (side * 2.35, -3.3, 1.75), (side * 2.28, -2.6, 1.75), (side * 2.07, -1.3, 0.7), (side * 2.07, -2.9, 0.7), (side * 2.45, -3.3, 1.72), (side * 2.38, -2.6, 1.72)],
             [[0, 1, 2, 3], [7, 6, 5, 4], [1, 5, 6, 2], [3, 2, 6, 7]], [stripe], parent=ship)
    for x, y, z, r in ((0.0, -2.88, 0.68, 0.40), (-1.95, -3.08, 0.47, 0.27), (1.95, -3.08, 0.47, 0.27)):
        around = [2 * math.pi * i / 12 for i in range(12)]
        mesh("nozzle", *loft([[(x + k * r * math.cos(a), y + d, z + k * r * math.sin(a)) for a in around] for k, d in ((1.25, 0.25), (1.2, -0.12), (0.96, -0.12), (0.9, 0.1))]), [m["steel"]], parent=ship)
        for k, mat in ((1.0, m["flame"]), (0.55, m["core"])):
            cone = mesh("flame", [(k * r * math.cos(a), 0.0, k * r * math.sin(a)) for a in around] + [(0.0, -1.0, 0.0)], [[i, (i + 1) % 12, 12] for i in range(12)] + [list(range(12))], [mat], parent=ship)
            cone.location = (x, y, z)
            flames.append((cone, r, k))
    ship.scale = (scale,) * 3
    return ship, flames


def burn(flames, hard, f, seed):
    """Sets how long a machine's flames are: hard is 0 to 1 and more."""
    for k, (cone, r, inner) in enumerate(flames):
        flicker = 1 + 0.12 * math.sin(f * 2.3 + k + seed)
        cone.scale = (1.0 + 0.25 * hard, (r * (4.2 if inner > 0.9 else 3.0)) * (1 + 2.4 * hard) * flicker, 1.0 + 0.25 * hard)


def place_ship(ship, s, u, slide, lean, f, seed):
    """Puts a machine on the track, turned by slide and leaning by lean (radians, to the right), hovering a little up and down."""
    _, right, ahead, up = frame_at(s)
    bob = 1.15 + 0.07 * math.sin(f * 0.31 + seed)
    ship.matrix_world = (Matrix.Translation(point(s, u, bob)) @ Matrix((right, ahead, up)).transposed().to_4x4()
                         @ Matrix.Rotation(-slide, 4, "Z") @ Matrix.Rotation(lean, 4, "Y") @ Matrix.Scale(ship.scale.x, 4))


def place_rivals(f, rivals):
    for (start, lane, speed, _), (ship, flames) in zip(RIVALS, rivals):
        place_ship(ship, start + speed * (f - L.PLAY[0]) / L.FPS, lane + 0.8 * math.sin(f * 0.06 + start), 0.0, 0.05 * math.sin(f * 0.06 + start), f, start)
        burn(flames, 0.1, f, start)


def aim(camera, dome, f):
    """Puts the camera behind the player's machine, a little slow to follow it across the track; a boost draws it back and widens its view."""
    boost = L.boosting(f)
    s, lane = L.along(f), keyed(L.LANES, f)
    slow = 0.7 * lane + 0.24 * keyed(L.LANES, f - 8)
    eye = point(max(0.0, s - 8.4 - 1.6 * boost), slow, 3.55)
    target = point(s + 15.0, slow * 0.94, 1.1)
    _, right, _, up = frame_at(max(0.0, s - 4.0))
    up = up.lerp(Vector((0.0, 0.0, 1.0)), 0.12).normalized()
    ahead = (target - eye).normalized()
    right = ahead.cross(up).normalized()
    up = right.cross(ahead)
    camera.matrix_world = Matrix.Translation(eye) @ Matrix((right, up, -ahead)).transposed().to_4x4()
    camera.data.lens = 23.0 - 4.5 * boost
    dome.location = (eye.x, eye.y, CLOUDS * 0.2)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    paintings, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    first, last = (int(a) for a in args[2:4]) if len(args) > 3 else L.PLAY
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(2003)
    scene, camera = stage(L.SCREEN_PX, lin((176, 206, 240)), 0.72, 3.2, (48.0, 0.0, 40.0), 23.0)
    camera.data.clip_end = 12000.0
    colours = dict(road=(24, 28, 50), road2=(32, 38, 64), panel=(44, 58, 104), line=(196, 214, 240), white=(232, 236, 242), hull=(120, 130, 156), dark=(22, 24, 36), glass=(20, 34, 70), steel=(120, 126, 140))
    m = {name: flat(name, lin(c)) for name, c in colours.items()}
    for name in ("road", "road2", "panel", "glass"):
        m[name].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.4                # the track is glassy
    for name, c, glow in (("pink", (255, 60, 170), 2.4), ("cyan", (60, 220, 255), 2.4), ("gold", (255, 206, 90), 1.8), ("plate", (255, 120, 20), 1.1), ("arrow", (255, 240, 150), 2.2), ("core", (255, 255, 255), 5.0)):
        m[name] = flat(name, lin(c), glow)
    m["flame"] = flat("flame", lin((70, 170, 255)), 3.0, 0.62)
    build_track(m)
    build_gates(m)
    build_city(m, rng)
    dome = build_sky(paintings)
    paints = [((206, 30, 40), (250, 240, 236)), ((250, 196, 26), (40, 40, 60)), ((60, 176, 90), (250, 226, 90)), ((150, 70, 200), (240, 240, 250)), ((24, 104, 220), (250, 130, 36))]
    paints = [[flat(f"paint{k}{i}", lin(c)) for i, c in enumerate(pair)] for k, pair in enumerate(paints)]
    for pair in paints:
        pair[0].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.25
    player, own = build_machine(m, *paints[4])
    rivals = [build_machine(m, *paints[k]) for *_, k in RIVALS]
    for f in range(first, last):
        turned = L.steer(f) / L.TURN
        place_ship(player, L.along(f), keyed(L.LANES, f), math.atan2(L.drift(f), 110.0) + math.radians(5.0) * turned, math.radians(11.0) * turned, f, 0.0)
        burn(own, L.boosting(f), f, 0.0)
        place_rivals(f, rivals)
        aim(camera, dome, f)
        scene.render.filepath = os.path.join(out, f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
