"""Renders the play on the NAOMI cards' screens: the made-up flight game Contrail Aces, in 3D, for naomi_screens.py to draw the score over.

A white and blue jet flies over a sea with islands, as in the game's painting, whose clouds stand behind it. The jet banks and climbs as the
card's 1P stick moves (naomi_layout.stick), its gun fires while button 1 is held and a missile leaves it as button 2 goes down, and each
missile brings down one of the red jets ahead. It writes a frame for each of the clip's frames of play (<frame>.png, 640 x 480) and marks.json
(where the sight is, the score, the hits and the missiles fired) to a folder. Flat-shaded models of few triangles, as boards of 1999 drew them.
Run it from the repo root, in about a minute and a half:

    blender -b --factory-startup --python tools/console-models/naomi_game.py -- artifacts/made-up-games artifacts/naomi/play [first last]
"""

import json
import math
import os
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naomi_layout as L  # noqa: E402

SPEED = 3.4                                    # how far the jet flies in a frame: what's below and ahead comes this much nearer
SEA = -62.0
FLIGHT = 17                                    # frames from a missile's launch to its hit


def flat(name, colour, strength=0.0, alpha=1.0):
    """A material: lit, or with strength, glowing."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*((0.0, 0.0, 0.0) if strength > 0.9 else colour), 1.0)      # what burns takes no light
    b.inputs["Roughness"].default_value = 0.55
    if strength:
        b.inputs["Emission Color"].default_value = (*colour, 1.0)
        b.inputs["Emission Strength"].default_value = strength
    b.inputs["Alpha"].default_value = alpha
    return m


def mesh(name, verts, faces, mats, which=None, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    for m in mats:
        data.materials.append(m)
    if which:
        for poly, k in zip(data.polygons, which):
            poly.material_index = k
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def loft(rings):
    """Vertices and faces through rings of points, its ends closed."""
    n = len(rings[0])
    verts = [p for ring in rings for p in ring]
    faces = [[r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i] for r in range(len(rings) - 1) for i in range(n)]
    return verts, faces + [list(reversed(range(n))), [(len(rings) - 1) * n + i for i in range(n)]]


def jet(name, body, trim, glass, metal, flame):
    """A twin-tailed jet of no real type, pointing along +y, 10 long."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)

    def ring(y, w, low, high):
        return [(w * math.cos(a), y, (high if math.sin(a) > 0 else low) * abs(math.sin(a))) for a in (math.radians(45 * k + 22.5) for k in range(8))]
    sections = [ring(5.6, 0.06, -0.06, 0.06), ring(4.2, 0.42, -0.32, 0.36), ring(2.6, 0.62, -0.5, 0.62), ring(0.0, 1.15, -0.6, 0.66), ring(-4.0, 1.25, -0.5, 0.5)]
    verts, faces = loft(sections)
    mesh("body", verts, faces, [body, trim], [1] * 8 + [0] * 26, root)
    canopy, faces = loft([ring(3.3, 0.1, 0.0, 0.1), ring(2.5, 0.36, 0.0, 0.55), ring(1.5, 0.38, 0.0, 0.6), ring(0.4, 0.1, 0.0, 0.1)])
    mesh("canopy", [(x, y, z + 0.5) for x, y, z in canopy], faces, [glass], None, root)
    for s in (-1, 1):
        wing = [(s * 1.0, 1.4, 0.02), (s * 5.3, -2.3, 0.02), (s * 5.3, -3.5, 0.02), (s * 1.0, -2.9, 0.02)]
        tip = [(s * 4.7, -1.8, 0.05), (s * 5.35, -2.3, 0.05), (s * 5.35, -3.5, 0.05), (s * 4.7, -3.4, 0.05)]
        tail = [(s * 1.0, -3.2, 0.0), (s * 2.7, -4.9, 0.0), (s * 2.7, -5.6, 0.0), (s * 1.0, -5.0, 0.0)]
        fin = [(s * 0.95, -1.9, 0.4), (s * 1.5, -3.9, 2.5), (s * 1.5, -4.8, 2.5), (s * 1.0, -4.6, 0.4)]
        fin_tip = [(s * 1.42, -3.55, 2.1), (s * 1.52, -3.9, 2.55), (s * 1.52, -4.8, 2.55), (s * 1.42, -4.75, 2.1)]
        for part, points, colour, thick in (("wing", wing, body, 0.14), ("tip", tip, trim, 0.16), ("tail", tail, body, 0.1), ("fin", fin, body, 0.12), ("fin_tip", fin_tip, trim, 0.16)):
            up = Vector((thick, 0, 0)) if "fin" in part else Vector((0, 0, thick))
            low = [tuple(Vector(p) - up / 2) for p in points]
            verts, faces = loft([low, [tuple(Vector(p) + up) for p in low]])
            mesh(part, verts, faces, [colour], None, root)
        nozzle, faces = loft([[(s * 0.62 + r * math.cos(k * math.pi / 5), y, r * math.sin(k * math.pi / 5)) for k in range(10)] for y, r in ((-3.9, 0.56), (-5.0, 0.44))])
        mesh("nozzle", nozzle, faces, [metal], None, root)
        fire, faces = loft([[(s * 0.62 + r * math.cos(k * math.pi / 4), y, r * math.sin(k * math.pi / 4)) for k in range(8)] for y, r in ((-4.98, 0.38), (-5.9, 0.34), (-8.2, 0.03))])
        mesh(name + "_fire", fire, faces, [flame], None, root)
    return root


def island(rng, grass, rock, sand, size):
    """A low island: a fan of slopes round a few peaks."""
    n = 14
    verts, faces, which = [(rng.uniform(-0.2, 0.2) * size, rng.uniform(-0.2, 0.2) * size, 0.34 * size)], [], []
    for k, (r, z) in enumerate(((0.35, 0.2), (0.7, 0.07), (1.0, 0.0))):
        for i in range(n):
            a, j = 2 * math.pi * i / n, rng.uniform(0.72, 1.2)
            verts.append((1.5 * r * j * size * math.cos(a), r * j * size * math.sin(a), (z * rng.uniform(0.5, 1.5)) * size))
    for i in range(n):
        j = (i + 1) % n
        faces.append([0, 1 + i, 1 + j])
        which.append(1)
        for k in range(2):
            faces.append([1 + k * n + i, 1 + (k + 1) * n + i, 1 + (k + 1) * n + j, 1 + k * n + j])
            which.append((0, 2)[k])
    return mesh("island", verts, faces, [grass, rock, sand], which)


def sea():
    """The water: dark and light blue swell, and the sun's glitter, sliding towards the player as the jet flies."""
    m = flat("sea", (0.02, 0.10, 0.34))
    t = m.node_tree
    nodes, links, b = t.nodes, t.links, t.nodes["Principled BSDF"]
    at, move = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeVectorMath")
    links.new(at.outputs["Position"], move.inputs[0])
    swell, ramp = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeValToRGB")
    swell.inputs["Scale"].default_value = 0.055
    swell.inputs["Detail"].default_value = 3.0
    links.new(move.outputs[0], swell.inputs["Vector"])
    links.new(swell.outputs["Fac"], ramp.inputs["Fac"])
    for stop, colour in zip((ramp.color_ramp.elements[0], ramp.color_ramp.elements[1], ramp.color_ramp.elements.new(0.66)),
                            ((0.01, 0.07, 0.28, 1), (0.05, 0.24, 0.55, 1), (0.02, 0.13, 0.40, 1))):
        stop.color = colour
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[-1].position = 0.36, 0.7
    links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    links.new(ramp.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.45
    b.inputs["Roughness"].default_value = 0.42
    plane = mesh("sea", [(-2600, -100, SEA), (2600, -100, SEA), (2600, 2600, SEA), (-2600, 2600, SEA)], [[0, 1, 2, 3]], [m])
    return plane, move


def backdrop(made_up):
    """The sky of the game's own painting, far off and wide enough for the camera to roll in front of it."""
    m = bpy.data.materials.new("sky")
    m.use_nodes = True
    t = m.node_tree
    tex, out, glow = t.nodes.new("ShaderNodeTexImage"), t.nodes["Material Output"], t.nodes.new("ShaderNodeEmission")
    tex.image = bpy.data.images.load(os.path.join(made_up, "paintings", "contrail-aces", "screen-ps2.png"))
    t.links.new(tex.outputs["Color"], glow.inputs["Color"])
    t.links.new(glow.outputs[0], out.inputs["Surface"])
    for side in (-1, 1):                                     # the clouds on the painting's right, and their mirror image beside them
        obj = mesh("sky", [(side * 2600, 2590, -140), (0, 2590, -140), (0, 2590, 1250), (side * 2600, 2590, 1250)], [[0, 1, 2, 3]], [m])
        uv = obj.data.uv_layers.new(name="UVMap")
        for loop, place in zip(uv.data, ((0.68, 0.615), (0.985, 0.615), (0.985, 0.995), (0.68, 0.995))):    # above its horizon
            loop.uv = place


def ball(name, mat, n=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=n, radius=1.0)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


class Play:
    """The flight, frame by frame: everything's place follows from the frame alone."""

    def __init__(self, made_up):
        rng = random.Random(7)
        white, blue = flat("white", (0.82, 0.84, 0.88)), flat("blue", (0.03, 0.12, 0.62))
        red, dark = flat("red", (0.62, 0.03, 0.03)), flat("dark", (0.07, 0.07, 0.09))
        glass, metal = flat("glass", (0.03, 0.05, 0.09)), flat("metal", (0.22, 0.22, 0.24))
        flame, self.hot = flat("flame", (1.0, 0.36, 0.04), 1.1), flat("hot", (1.0, 0.30, 0.03), 1.25)
        smoke = flat("smoke", (0.80, 0.83, 0.90), 0.25, 0.7)
        burnt = flat("burnt", (0.34, 0.30, 0.29), 0.12, 0.62)
        tracer = flat("tracer", (1.0, 0.80, 0.12), 1.3)
        self.hero = jet("hero", white, blue, glass, metal, flame)
        self.foes = [jet(f"foe{k}", red, dark, glass, metal, flame) for k in range(3)]
        self.sea, self.slide = sea()
        backdrop(made_up)
        grass, rock, sand = flat("grass", (0.07, 0.20, 0.05)), flat("rock", (0.20, 0.17, 0.12)), flat("sand", (0.50, 0.42, 0.24))
        self.islands = []
        for k in range(16):
            size = rng.uniform(40, 95)
            obj = island(rng, grass, rock, sand, size)
            side = -1 if k % 2 else 1
            self.islands.append((obj, side * rng.uniform(60, 620), 150 + 92 * k))
        self.trails = [[ball("puff", smoke, 1) for _ in range(FLIGHT)] for _ in L.MISSILES]
        self.darts = [ball("dart", self.hot, 1) for _ in L.MISSILES]
        self.blasts = [[ball("blast", self.hot if k < 5 else burnt) for k in range(9)] for _ in L.MISSILES]
        self.shots = [mesh("shot", *loft([[(x * 0.13, y, z * 0.13) for x, z in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for y in (0, 7)]), [tracer]) for _ in range(6)]
        self.x = self.flown()

    @staticmethod
    def flown():
        """Where the jet is across and up at each frame: it slides the way the stick leans."""
        x = z = 0.0
        out = {}
        for f in range(L.PLAY[0], L.PLAY[1]):
            lean, pull = L.stick(f - 3)
            x += (lean * 9.0 - x) * 0.07
            z += (pull * 3.6 - z) * 0.08
            out[f] = (x, z)
        return out

    def foe(self, k, f):
        """Where a red jet is: it comes in from the side, weaves ahead, and is hit FLIGHT frames after its missile leaves."""
        hit = L.MISSILES[k] + FLIGHT
        first = L.PLAY[0] if k == 0 else L.MISSILES[k - 1] + FLIGHT + 4
        t = L.smooth(L.phase(f, first, first + 24))
        side = (-1, 1, -1)[k]
        x = side * (46 * (1 - t) - 4) + 6 * math.sin((f - first) / 13)
        return (x, 44 + 34 * (1 - t), 7.0 + 3.0 * math.sin((f - first) / 17)), first <= f < hit, side * (1 - t) * 50 + 24 * math.cos((f - first) / 13)

    def place(self, f):
        """Stands everything where it is at frame f; returns the marks for the display."""
        x, z = self.x[f]
        lean, pull = L.stick(f - 1)
        self.hero.location = (x, 0, z)
        self.hero.rotation_euler = Euler((math.radians(7 * pull), math.radians(44 * lean), math.radians(-7 * lean)))
        for fire in bpy.data.objects:
            if "_fire" in fire.name:
                fire.scale = (1, 1, 1)
                fire.scale.y = 1.0 + 0.1 * math.sin(f * 2.1)
        self.slide.inputs[1].default_value = (0.0, SPEED * f, 0.0)
        for obj, side, start in self.islands:
            obj.location = (side, (start - SPEED * (f - L.PLAY[0])) % 1472 + 30, SEA)
        target, score, hits = None, 12300 + 10 * (f - L.PLAY[0]), 0
        for k, launch in enumerate(L.MISSILES):
            at, alive, roll = self.foe(k, f)
            self.foes[k].location = at
            self.foes[k].rotation_euler = Euler((0, math.radians(roll), 0))
            hide(self.foes[k], not alive)
            self.missile(k, f, launch)
            if alive:
                target = target or (at, launch - 16 <= f)
            if f >= launch + FLIGHT:
                hits, score = hits + 1, score + 5000
        spans = [a for a, b in L.GUN if a <= f < b + 3]
        for n, shot in enumerate(self.shots):
            on = bool(spans)
            hide(shot, not on)
            if on:
                away = ((f - spans[0]) * 11 + n // 2 * 33) % 99
                shot.location = (x + (-1.6 if n % 2 else 1.6), 5 + away, z)
        return target, score, hits, sum(f >= m for m in L.MISSILES)

    def missile(self, k, f, launch):
        """The missile's flight and smoke, and what's left of the jet it hits."""
        t = L.phase(f, launch, launch + FLIGHT)
        hit = self.foe(k, launch + FLIGHT - 1)[0]
        sx, sz = self.x[launch]
        side = 2.6 if k % 2 else -2.6

        def path(u):
            return Vector((sx + side + (hit[0] - sx - side) * u * u, 2 + (hit[1] - 2) * u, sz - 0.8 + (hit[2] - sz + 0.8) * u * u))
        flying = launch <= f < launch + FLIGHT
        hide(self.darts[k], not flying)
        self.darts[k].location, self.darts[k].scale = path(t), (0.3, 1.3, 0.3)
        for n, puff in enumerate(self.trails[k]):
            age = f - (launch + n + 1)
            hide(puff, not 0 <= age < 20)
            puff.location = path((n + 0.5) / FLIGHT) + Vector((0, -0.5 * max(0, age), 0))
            wide = (0.24 + 0.045 * max(0, age)) * (1.0 + 0.25 * math.sin(n * 2.4))
            puff.scale = (wide, 2.3 + wide, wide)
        since = f - launch - FLIGHT
        rng = random.Random(k)
        for n, piece in enumerate(self.blasts[k]):
            out = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
            late = 0 if n < 5 else 3
            life = 15 if n < 5 else 24
            age = since - late
            hide(piece, not 0 <= age < life)
            grow = L.smooth(L.phase(age, 0, 7)) * (1 - L.smooth(L.phase(age, life - 9, life)))
            piece.scale = (max(0.01, (3.5 if n < 5 else 3.0) * grow * (0.7 + 0.1 * n)),) * 3
            piece.location = Vector(hit) + out * (1.4 + 0.3 * max(0, age)) + Vector((0, 0, -0.12 * max(0, age)))


def hide(obj, hidden):
    for o in [obj] + list(obj.children):
        o.hide_render = hidden


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    made_up, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    first, last = (int(a) for a in args[2:4]) if len(args) > 3 else L.PLAY
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 12
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = L.SCREEN_PX
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.9, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    light = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    light.data.energy = 3.4
    light.rotation_euler = Euler((math.radians(38), math.radians(-24), 0))
    scene.collection.objects.link(light)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.lens, camera.data.clip_end = 30.0, 6000.0
    scene.collection.objects.link(camera)
    scene.camera = camera

    play = Play(made_up)
    marks = {}
    for f in range(L.PLAY[0], L.PLAY[1]):
        target, score, hits, fired = play.place(f)
        x, z = play.x[f]
        camera.location = (x * 0.8, -21.5, 5.0 + z * 0.7)
        camera.rotation_euler = Euler((math.radians(83.5), math.radians(-11 * L.stick(f - 4)[0]), 0), "XYZ")
        bpy.context.view_layer.update()
        mark = None
        if target:
            p = world_to_camera_view(scene, camera, Vector(target[0]))
            if 0.05 < p.x < 0.95 and 0.05 < p.y < 0.95:
                mark = (round(p.x * L.SCREEN_PX[0], 1), round((1 - p.y) * L.SCREEN_PX[1], 1), round(1700 / target[0][1], 1))
        marks[f] = dict(target=mark, locked=bool(target and target[1]), score=score, hits=hits, fired=fired)
        if first <= f < last:
            scene.render.filepath = os.path.join(out, f"{f:04d}.png")
            bpy.ops.render.render(write_still=True)
    with open(os.path.join(out, "marks.json"), "w", encoding="utf-8") as file:
        json.dump(marks, file)
    print(f"Contrail Aces: frames {first} to {last - 1} in {out}")


if __name__ == "__main__":
    main()
