"""Renders the race on Model 2's two screens: the made-up driving game Turbo Tarmac, in 3D, for model2_screens.py to draw its figures over.

The yellow coupe of the game's painting is seat 1's and a blue one seat 2's, on the motorway round the painting's city as its lights come on, under a
blue evening sky: down the straight, round a long banked bend to the left where both pass the slower cars, then to the right, where seat 1 goes by
seat 2, and on to the signs over the checkpoint. Each car is where model2_layout's along, LANES and steer put it, so it answers its own wheel on the
card, and seat 1's camera draws away and comes back with its view buttons. Everything is flat-shaded polygons of a few colours with small, unsmoothed
textures on the towers, as the board drew. It writes two frames for each of the clip's frames of play (<seat>-<frame>.png, 496 x 384) and marks.json
(the places and the clock) to a folder. Run it from the repo root:

    blender -b --factory-startup --python tools/console-models/model2_game.py -- artifacts/model2/play [first last]

Metres: along the road (s), across it (u, to the right) and up; the road starts north, along +y.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model2_layout as L  # noqa: E402
from arcade_kit import keyed  # noqa: E402
from arcade_kit_build import flat, loft, mesh, stage  # noqa: E402

HALF = 8.0                     # half the road's width
S0, S1 = -60, 1000             # what's built of it
GANTRIES = (64.0, L.along(0, L.CHECKPOINT))             # the signs over the road; the second is the checkpoint's
RIVALS = [(30.0, 5.5, 56.0, 2), (50.0, 5.2, 55.0, 3)]          # where a slower car starts, its lane, its speed and its colours
CHASE, WIDE = (6.4, 2.15, 1.05), (11.5, 4.7, 1.0)              # a camera behind its car: how far, how high, and how high it looks


def lin(rgb):
    return tuple((c / 255 / 12.92) if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb)


# ---- The road --------------------------------------------------------------------------------------------------------------

def centre():
    """The road's middle and heading at each metre from S0 to S1."""
    x = y = heading_ = 0.0
    points = []
    for s in range(S0, S1 + 1):
        points.append((x, y, heading_))
        heading_ += L.bend(s) / L.RADIUS
        x, y = x + math.sin(heading_), y + math.cos(heading_)
    return points


ROAD = centre()


def roll(s):
    """How steeply the road is banked, in radians: its right side up is positive."""
    b = L.bend(s)
    return math.radians(-b * (L.BANK if b < 0 else 5.0))


def heading(s):
    k = min(max(s - S0, 0.0), len(ROAD) - 1.001)
    i = int(k)
    return ROAD[i][2] + (ROAD[i + 1][2] - ROAD[i][2]) * (k - i)


def surface(s, u, up=0.0):
    """The point u to the right of the road's middle, and up off it."""
    k = min(max(s - S0, 0.0), len(ROAD) - 1.001)
    i = int(k)
    (x0, y0, _), (x1, y1, _) = ROAD[i], ROAD[i + 1]
    x, y, h, a = x0 + (x1 - x0) * (k - i), y0 + (y1 - y0) * (k - i), heading(s), roll(s)
    edge = min(max(u, -HALF - 2.0), HALF + 2.0)
    rise = (edge + HALF) * math.tan(a) if a >= 0 else (edge - HALF) * math.tan(a)          # the bend's inner edge stays on the ground
    return Vector((x + math.cos(h) * u, y - math.sin(h) * u, rise + up))


def frame_at(s, u, turn=0.0):
    """A car's place on the road: right, forward, up and its point, as a matrix, turned by turn radians clockwise."""
    a, b = surface(s - 0.6, u), surface(s + 0.6, u)
    right = (surface(s, u + 0.5) - surface(s, u - 0.5)).normalized()
    ahead = (b - a).normalized()
    up = right.cross(ahead).normalized()
    ahead = (ahead * math.cos(turn) + right * math.sin(turn)).normalized()
    right = ahead.cross(up)
    return Matrix.Translation(surface(s, u)) @ Matrix((right, ahead, up)).transposed().to_4x4()


def strip(name, spans, mats, which):
    """Quads on the road from spans of (s0, s1, u0, u1, up), which(k) choosing each one's material."""
    verts, faces, picks = [], [], []
    for k, (s0, s1, u0, u1, up) in enumerate(spans):
        n = len(verts)
        verts += [surface(s0, u0, up), surface(s0, u1, up), surface(s1, u1, up), surface(s1, u0, up)]
        faces.append([n, n + 1, n + 2, n + 3])
        picks.append(which(k))
    return mesh(name, verts, faces, mats, picks)


def wall(name, u, high, thick, mats, which, step=8):
    """A barrier along the road at u."""
    verts, faces, picks = [], [], []
    for k, s in enumerate(range(S0, S1 - step, step)):
        n = len(verts)
        for a in (s, s + step):
            verts += [surface(a, u), surface(a, u, high), surface(a, u + thick, high), surface(a, u + thick, -3.0)]
        faces += [[n, n + 4, n + 5, n + 1], [n + 1, n + 5, n + 6, n + 2], [n + 2, n + 6, n + 7, n + 3]]
        picks += [which(k)] * 3
    return mesh(name, verts, faces, mats, picks)


def build_road(m):
    strip("asphalt", [(s, s + 8, u0, u0 + HALF, 0.0) for s in range(S0, S1 - 8, 8) for u0 in (-HALF, 0.0)], [m["road"], m["road2"]], lambda k: (k // 2 + k % 2) % 2)
    strip("lanes", [(s, s + 5, u - 0.13, u + 0.13, 0.03) for s in range(S0, S1 - 8, 14) for u in (-2.7, 2.7)], [m["white"]], lambda k: 0)
    strip("edges", [(s, s + 8, u - 0.16, u + 0.16, 0.03) for s in range(S0, S1 - 8, 8) for u in (-7.3, 7.3)], [m["white"]], lambda k: 0)
    strip("kerbs", [(s, s + 3, *u, 0.05) for s in range(S0, S1 - 8, 3) for u in ((-9.0, -HALF), (HALF, 9.0))], [m["red"], m["white"]], lambda k: k // 2 % 2)
    wall("outer", 9.4, 1.15, 0.5, [m["blue"], m["white"], m["yellow"], m["white"]], lambda k: k // 2 % 4)
    wall("inner", -9.9, 0.85, 0.5, [m["steel"], m["steel2"]], lambda k: k % 2)
    verts = [surface(s, u, -0.35 if abs(u) > 11 else -0.1) for s in range(S0, S1, 20) for u in (-150.0, -10.0)]
    n = len(verts) // 2
    mesh("park", verts, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n - 1)], [m["grass"], m["grass2"]], [i % 2 for i in range(n - 1)])
    size = 3000.0
    mesh("ground", [(-size, -size, -2.0), (size, -size, -2.0), (size, size, -2.0), (-size, size, -2.0)], [[0, 1, 2, 3]], [m["ground"]])


# ---- The city --------------------------------------------------------------------------------------------------------------

def picture(name, pixels):
    """An image from rows of RGB (0 to 255, the top row first)."""
    h, w, _ = pixels.shape
    img = bpy.data.images.new(name, w, h)
    full = np.ones((h, w, 4), np.float32)
    full[..., :3] = pixels[::-1] / 255.0
    img.pixels.foreach_set(full.ravel())
    img.pack()
    return img


def textured(name, img, base, glow, smooth=False):
    """A material showing a picture: lit as well if base, and burning by glow."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, b = m.node_tree.nodes, m.node_tree.nodes["Principled BSDF"]
    tex = nodes.new("ShaderNodeTexImage")
    tex.image, tex.interpolation = img, "Linear" if smooth else "Closest"
    b.inputs["Roughness"].default_value = 0.8
    b.inputs["Emission Strength"].default_value = glow
    m.node_tree.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
    if base:
        m.node_tree.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    return m


def windows(rng, ground, lights):
    """A tower's wall: 16 x 32 windows, some lit."""
    rows = np.zeros((128, 64, 3)) + ground
    for j in range(32):
        for i in range(16):
            lit = rng.random() < 0.52
            rows[j * 4 + 1:j * 4 + 3, i * 4 + 1:i * 4 + 4] = lights[rng.integers(len(lights))] if lit else np.array(ground) * 0.66
    return rows


def build_city(m, rng):
    """Towers along both sides, nearer on the right, their windows lit in the painting's colours."""
    looks = [((70, 84, 168), [(255, 214, 110), (255, 236, 170), (120, 220, 255)]), ((94, 70, 160), [(255, 120, 200), (255, 214, 110), (190, 150, 255)]),
             ((50, 104, 170), [(130, 236, 255), (255, 240, 190), (90, 170, 255)]), ((118, 92, 128), [(255, 190, 90), (255, 226, 150), (255, 150, 90)])]
    mats = [textured(f"tower{k}", picture(f"tower{k}", windows(rng, *look)), True, 0.42) for k, look in enumerate(looks)]
    mats.append(m["roof"])
    for side, near, step in ((1, 30.0, 27), (-1, 92.0, 38)):
        for s in range(S0 + 10, S1 - 10, step):
            wide, deep = rng.uniform(15, 27), rng.uniform(15, 27)
            high = rng.uniform(26, 78) * (1.0 if side > 0 else 1.25)
            at = surface(s + rng.uniform(-6, 6), side * (near + deep / 2 + rng.uniform(0, 42)))
            turn = -heading(s)
            corners = [(-wide / 2, -deep / 2), (wide / 2, -deep / 2), (wide / 2, deep / 2), (-wide / 2, deep / 2)]
            spin = [(x * math.cos(turn) - y * math.sin(turn) + at.x, x * math.sin(turn) + y * math.cos(turn) + at.y) for x, y in corners]
            verts = [(x, y, z) for z in (-2.0, high) for x, y in spin]
            faces = [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)] + [[4, 5, 6, 7]]
            look = int(rng.integers(4))
            tower = mesh("tower", verts, faces, mats, [look] * 4 + [4])
            uv = tower.data.uv_layers.new(name="UVMap")
            for poly in tower.data.polygons[:4]:
                across = (wide if poly.index % 2 == 0 else deep) / 52.0
                for k, (a, b) in zip(poly.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    uv.data[k].uv = (a * across, b * high / 104.0)


def clouds(rng, w, h):
    """Noise of a few sizes, joining up at its sides."""
    total = np.zeros((h, w))
    for k, (rows, cols) in enumerate(((6, 9), (12, 20), (24, 44), (48, 90))):
        grid = rng.random((rows + 1, cols))
        grid = np.concatenate([grid, grid[:, :1]], 1)
        y, x = np.linspace(0, rows - 0.001, h), np.linspace(0, cols - 0.001, w)
        j, i, fy, fx = y.astype(int), x.astype(int), (y % 1)[:, None], (x % 1)[None]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        upper = grid[j][:, i] * (1 - fx) + grid[j][:, i + 1] * fx
        lower = grid[j + 1][:, i] * (1 - fx) + grid[j + 1][:, i + 1] * fx
        total += (upper * (1 - fy) + lower * fy) / 2 ** k
    return total


def build_sky(rng):
    """A dome with the sky on it: blue, paler and then gold towards the ground, thin clouds, and the city's far towers against it."""
    w, h = 2048, 384
    up = np.linspace(1, 0, h)[:, None]
    stops = [(0.0, (255, 196, 128)), (0.07, (250, 206, 160)), (0.17, (160, 206, 246)), (0.42, (78, 152, 240)), (1.0, (24, 78, 196))]
    sky = np.stack([np.interp(up, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], -1) * np.ones((1, w, 1))
    cloud = np.clip((clouds(rng, w, h) - 1.02) * 3.2, 0, 0.85)[..., None] * np.clip(up * 7 - 0.5, 0, 1)[..., None]
    sky = sky * (1 - cloud) + np.array((255, 244, 236)) * cloud
    x = 0
    while x < w:
        wide, high = int(rng.integers(12, 34)), int(rng.integers(12, 52))
        sky[h - high:, x:x + wide] = np.array((92, 104, 178)) + rng.integers(-14, 14)
        for _ in range(wide * high // 26):
            a, b = x + int(rng.integers(1, max(2, wide - 2))), h - int(rng.integers(2, max(3, high - 2)))
            sky[b:b + 2, a:min(a + 2, w)] = (255, 222, 140)
        x += wide + int(rng.integers(0, 8))
    count, rows, radius = 64, 10, 2600.0
    verts = [(radius * math.cos(e) * math.sin(a), radius * math.cos(e) * math.cos(a), radius * math.sin(e))
             for e in (math.radians(-1.2 + 52.0 * j / rows) for j in range(rows + 1)) for a in (2 * math.pi * i / count for i in range(count + 1))]
    faces = [[j * (count + 1) + i, (j + 1) * (count + 1) + i, (j + 1) * (count + 1) + i + 1, j * (count + 1) + i + 1] for j in range(rows) for i in range(count)]
    dome = mesh("sky", verts, faces, [textured("sky", picture("sky", sky), False, 1.0, True)])
    uv = dome.data.uv_layers.new(name="UVMap")
    for loop in dome.data.loops:
        j, i = divmod(loop.vertex_index, count + 1)
        uv.data[loop.index].uv = (i / count, 0.002 + 0.996 * j / rows)
    dome.visible_shadow = False
    return dome


def block(name, x0, x1, y0, y1, z0, z1, mat, parent=None):
    verts = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return mesh(name, verts, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], [mat], parent=parent)


def joined(parts, name):
    """Parts that stand still as one object, which draws quicker."""
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    parts[0].name = name


def palm(m, rng, at, high):
    """A palm standing at a point: its leaning trunk and eight bent leaves."""
    base, lean = Vector((at.x, at.y, at.z - 2.0)), Vector((rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), 0.0))
    top = base + lean + Vector((0, 0, high + 2.0))
    around = [Vector((math.cos(a), math.sin(a), 0)) for a in (2 * math.pi * i / 5 for i in range(5))]
    trunk = mesh("trunk", *loft([[base + d * 0.26 for d in around], [top + d * 0.17 for d in around]]), [m["trunk"]])
    verts, faces = [], []
    for i in range(8):
        a = 2 * math.pi * i / 8 + rng.uniform(-0.2, 0.2)
        d, across = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)) * 0.42
        n = len(verts)
        mid, tip = top + d * 1.7 + Vector((0, 0, 0.55)), top + d * 3.3 - Vector((0, 0, 0.9))
        verts += [top, mid - across, mid + across, tip]
        faces += [[n, n + 1, n + 2], [n + 1, n + 3, n + 2]]
    return [trunk, mesh("leaves", verts, faces, [m["leaf"], m["leaf2"]], [i % 2 for i in range(len(faces))])]


def build_roadside(m, rng):
    """Lamps and palms along the road, and the signs over it."""
    parts = []
    for s in range(S0 + 12, S1 - 12, 34):
        for side in (-1, 1):
            at = frame_at(s, side * 10.6)
            lamp = [block("pole", -0.11, 0.11, -0.11, 0.11, -3.0, 8.2, m["pole"]), block("arm", min(0.0, -side * 2.6), max(0.0, -side * 2.6), -0.08, 0.08, 8.1, 8.26, m["pole"]),
                    block("head", -side * 2.6 - 0.6, -side * 2.6 + 0.6, -0.28, 0.28, 7.9, 8.15, m["lamp"])]
            for part in lamp:
                part.matrix_world = Matrix.Translation(at.translation) @ Matrix.Rotation(-heading(s), 4, "Z")
            parts += lamp
    for s in range(S0 + 20, S1 - 20, 19):
        for side, out in ((-1, 13.5), (1, 14.5)):
            parts += palm(m, rng, surface(s + rng.uniform(-3, 3), side * (out + rng.uniform(0, 4))), rng.uniform(6.0, 9.0))
    for s in GANTRIES:
        frame = [block("post", x - 0.25, x + 0.25, -0.25, 0.25, -2.0, 7.6, m["steel"]) for x in (-10.8, 10.8)]
        frame += [block("beam", -10.8, 10.8, -0.2, 0.2, z, z + 0.25, m["steel"]) for z in (6.0, 7.35)]
        for x0, x1 in ((-9.4, -5.4), (-4.6, -1.2), (-0.4, 2.8), (3.6, 9.4)):
            frame += [block("sign", x0, x1, -0.45, -0.25, 5.5, 7.9, m["sign"]), block("board", x0 - 0.12, x1 + 0.12, -0.26, -0.2, 5.38, 8.02, m["white"])]
        for part in frame:
            part.matrix_world = Matrix.Translation(surface(s, 0.0)) @ Matrix.Rotation(-heading(s), 4, "Z")
        parts += frame
    joined(parts, "roadside")


# ---- The cars --------------------------------------------------------------------------------------------------------------

def build_car(m, body, stripe):
    """The game's coupe, a low wedge with a wing: its lit tail between black louvres, on four wheels, the front two steered. Forward is +y."""
    car = bpy.data.objects.new("car", None)
    bpy.context.scene.collection.objects.link(car)
    sections = [(-2.22, 0.90, 0.34, 0.60, 0.86), (-2.12, 0.96, 0.26, 0.62, 0.92), (-1.30, 0.99, 0.22, 0.62, 0.95), (-0.10, 0.98, 0.20, 0.58, 0.84), (1.10, 0.96, 0.20, 0.52, 0.72),
                (2.05, 0.92, 0.22, 0.44, 0.55), (2.30, 0.84, 0.26, 0.38, 0.46)]
    rings = [[(-w, y, low), (-w, y, mid), (-w * 0.90, y, top), (-w * 0.28, y, top + 0.02), (w * 0.28, y, top + 0.02), (w * 0.90, y, top), (w, y, mid), (w, y, low)]
             for y, w, low, mid, top in sections]
    verts, faces = loft(rings)
    sides = len(faces) - 2
    mesh("shell", verts, [list(reversed(f)) for f in faces], [body, stripe, m["black"]], [1 if i % 8 == 3 else 2 if i % 8 == 7 else 0 for i in range(sides)] + [0, 0], car)
    low = [(-0.84, -1.62, 0.93), (0.84, -1.62, 0.93), (0.86, 1.06, 0.72), (-0.86, 1.06, 0.72)]
    high = [(-0.60, -0.78, 1.20), (0.60, -0.78, 1.20), (0.58, 0.22, 1.18), (-0.58, 0.22, 1.18)]
    mesh("cabin", low + high, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], [m["glass"]], parent=car)
    mesh("roof", high, [[0, 1, 2, 3]], [body], parent=car)
    for side in (-1, 1):
        mesh("pillar", [(side * a, y, z + 0.005) for a, y, z in ((0.85, -1.62, 0.935), (0.66, -1.63, 0.935), (0.50, -0.79, 1.205), (0.61, -0.79, 1.205))],
             [[0, 1, 2, 3] if side < 0 else [3, 2, 1, 0]], [body], parent=car)
        block("mirror", side * 1.05 - 0.09, side * 1.05 + 0.09, 0.62, 0.74, 0.80, 0.93, body, car)
        block("stay", side * 0.70 - 0.04, side * 0.70 + 0.04, -2.12, -1.90, 0.88, 1.10, body, car)
        block("light", *sorted((side * 0.80, side * 0.42)), -2.27, -2.20, 0.60, 0.76, m["tail"], car)
        for k in range(2):
            x = side * (0.40 + 0.18 * k)
            block("pipe", x - 0.065, x + 0.065, -2.36, -2.2, 0.27, 0.38, m["steel"], car)
    block("wing", -0.96, 0.96, -2.26, -1.88, 1.08, 1.14, body, car)
    block("louvres", -0.86, 0.86, -2.245, -2.2, 0.55, 0.80, m["black"], car)
    block("bumper", -0.94, 0.94, -2.30, -2.16, 0.24, 0.42, m["black"], car)
    block("plate", -0.24, 0.24, -2.315, -2.29, 0.42, 0.55, m["white"], car)
    wheels = []
    for x in (-0.86, 0.86):
        for y in (-1.36, 1.38):
            around = [(0.33 * math.cos(a), 0.33 * math.sin(a)) for a in (2 * math.pi * i / 12 for i in range(12))]
            tyre = mesh("tyre", *loft([[(side * 0.15, a, b) for a, b in around] for side in (-1, 1)]), [m["black"]], parent=car)
            tyre.location = (x, y, 0.33)
            if y > 0:
                wheels.append(tyre)
    mesh("shade", [(-1.02, -2.3, 0.04), (1.02, -2.3, 0.04), (0.98, 2.35, 0.04), (-0.98, 2.35, 0.04)], [[0, 1, 2, 3]], [m["black"]], parent=car)
    return car, wheels


def rival_along(rival, f):
    """Metres along the road for a slower car at frame f."""
    start, _, speed, _ = rival
    return start + speed * (f - L.PLAY[0]) / L.FPS


def place_cars(f, cars):
    """Puts every car where it is at frame f: the two seats' first, then the slower ones."""
    for seat in (0, 1):
        s, u, turned = L.along(seat, f), keyed(L.LANES[seat], f), L.steer(seat, f) / L.TURN
        car, wheels = cars[seat]
        slide = math.atan2(L.drift(seat, f), 60.0) + math.radians(4.5) * turned
        car.matrix_world = frame_at(s, u, slide) @ Matrix.Translation((0.0, 0.0, 0.012 * math.sin(f * 1.9 + seat))) @ Matrix.Rotation(math.radians(-1.6 * turned), 4, "Y")
        for wheel in wheels:
            wheel.rotation_euler.z = math.radians(-20.0) * turned
    for rival, (car, _) in zip(RIVALS, cars[2:]):
        car.matrix_world = frame_at(rival_along(rival, f), rival[1] + 0.25 * math.sin(f * 0.05 + rival[0]))


def aim(camera, dome, seat, f):
    """Puts the camera behind a seat's car, a little slow to follow it across the road and round the bends."""
    far = L.wide(f) if seat == 0 else 0.0
    back, high, look = (a + (b - a) * far for a, b in zip(CHASE, WIDE))
    s = L.along(seat, f)
    u = 0.75 * keyed(L.LANES[seat], f) + 0.25 * keyed(L.LANES[seat], f - 10)
    tilt = roll(s) * 0.55
    eye = surface(s - back, u, high)
    target = surface(s + 16.0, u * 0.96, look)
    ahead = (target - eye).normalized()
    right = ahead.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(ahead)
    right, up = right * math.cos(tilt) + up * math.sin(tilt), up * math.cos(tilt) - right * math.sin(tilt)
    camera.matrix_world = Matrix.Translation(eye) @ Matrix((right, up, -ahead)).transposed().to_4x4()
    dome.location = (eye.x, eye.y, 0.0)


# ---- The race --------------------------------------------------------------------------------------------------------------

def marks(f, first):
    """The places, the clock, and whether seat 1 has just taken the lead, which it does at frame first."""
    at = [L.along(seat, f) for seat in (0, 1)] + [rival_along(rival, f) for rival in RIVALS]
    place = [1 + sum(other > at[seat] for other in at) for seat in (0, 1)]
    left = 18.9 - (f - L.PLAY[0]) / L.FPS + (30.0 if f >= L.CHECKPOINT else 0.0)
    return dict(place=place, clock=int(left), passed=0 if first <= f < first + 26 else -1)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(args[0])
    first, last = (int(a) for a in args[1:3]) if len(args) > 2 else L.PLAY
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(1994)
    scene, camera = stage(L.SCREEN_PX, lin((150, 176, 236)), 0.95, 3.1, (52.0, 0.0, -38.0), 26.0)
    colours = dict(road=(104, 108, 122), road2=(94, 98, 112), white=(240, 240, 240), red=(226, 40, 40), blue=(30, 84, 200), yellow=(250, 206, 30), steel=(168, 176, 196),
                   steel2=(140, 148, 172), grass=(58, 150, 74), grass2=(48, 134, 66), ground=(64, 84, 120), roof=(56, 62, 110), pole=(112, 118, 140), trunk=(132, 98, 70),
                   leaf=(40, 150, 76), leaf2=(28, 120, 66), sign=(20, 140, 108), black=(24, 24, 30), glass=(34, 44, 76))
    m = {name: flat(name, lin(c)) for name, c in colours.items()}
    m["lamp"], m["tail"] = flat("lamp", lin((255, 190, 90)), 2.6), flat("tail", lin((255, 40, 40)), 1.6)
    build_road(m)
    build_city(m, rng)
    build_roadside(m, rng)
    dome = build_sky(rng)
    paints = [((252, 196, 20), (40, 40, 46)), ((36, 96, 226), (244, 244, 244)), ((222, 40, 44), (250, 220, 60)), ((240, 240, 240), (36, 150, 90))]
    paints = [[flat(f"paint{k}{i}", lin(c)) for i, c in enumerate(pair)] for k, pair in enumerate(paints)]
    cars = [build_car(m, *paints[k]) for k in (0, 1)] + [build_car(m, *paints[k]) for *_, k in RIVALS]
    lead = next((f for f in range(*L.PLAY) if L.along(0, f) > L.along(1, f)), L.PLAY[1])
    with open(os.path.join(out, "marks.json"), "w", encoding="utf-8") as file:
        json.dump({f: marks(f, lead) for f in range(*L.PLAY)}, file)
    for f in range(first, last):
        place_cars(f, cars)
        for seat in (0, 1):
            aim(camera, dome, seat, f)
            scene.render.filepath = os.path.join(out, f"{seat + 1}-{f:04d}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
