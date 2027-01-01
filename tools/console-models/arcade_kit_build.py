"""The arcade cabinets' building kit, for Blender (arcade_kit.py says what the kit is and what it reads from a card's layout): painting a part with
a region of the print drawn in its face's own millimetres, the controls, the picture tube and the coin, lit panels, and the pieces of a screen's 3D
play (naomi_game.py, model3_game.py), which are flat-shaded meshes of few triangles, as the boards of the time drew them.
"""

import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from amiga import curved, paint
from arcade_kit import phase, swatch
from clip import HIDDEN, Pose, back_out, ease_in
from mega_drive_cartridge import bevel, join
from relief import lathe


# ---- A part's faces and shade ----------------------------------------------------------------------------------------------

def trimmed(obj):
    """Takes off the materials a part no longer wears: a cut's own, once it has been painted over."""
    used = {poly.material_index for poly in obj.data.polygons}
    for k in reversed(range(len(obj.data.materials))):
        if k not in used:
            obj.data.materials.pop(index=k)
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


def alight(obj, name, lean):
    """Turns the corner normals of what's lit, as the tube's are, so that the launcher's light falls fully on it whichever way it leans."""
    mesh = obj.data
    a = math.radians(lean)
    towards = Vector((0.0, -math.cos(a), math.sin(a)))
    normals = [Vector(n.vector) for n in mesh.corner_normals]
    index = [mat.name for mat in mesh.materials].index(name)
    for poly in mesh.polygons:
        if poly.material_index == index:
            for k in poly.loop_indices:
                normals[k] = towards
    mesh.normals_split_custom_set(normals)


def dropped(f, shown, into, back, up):
    """The coin at frame f: it comes up in front of its slot (back and up of it, in mm) over the frames shown, then goes in over the frames into."""
    if not shown[0] <= f <= into[1]:
        return Pose(scale=HIDDEN)
    left = 1 - ease_in(phase(f, *into))
    return Pose(y=back * left, z=up * left, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, *shown)))


# ---- The parts, from a card's own layout -----------------------------------------------------------------------------------

class Parts:
    """The parts two cabinets or more have, in the sizes and colours of the card's layout L. m is the card's materials by name."""

    def __init__(self, layout):
        self.L = layout

    def view(self, region, place):
        """UVs for a face drawn in a region: place(corner) gives its (across, up) in the region's millimetres."""
        rx, ry, rw, rh = self.L.REGIONS[region]
        x0, x1, v0, v1 = self.L.VIEWS[region]

        def uv(co):
            a, v = place(co)
            a, v = min(x1, max(x0, a)), min(v1, max(v0, v))
            return ((rx + (a - x0) / (x1 - x0) * rw) / self.L.ATLAS, 1 - (ry + (v1 - v) / (v1 - v0) * rh) / self.L.ATLAS)
        return uv

    def plain(self, obj, mat, name, keep=lambda c, n, kind: True):
        x, y = swatch(self.L, name)
        paint(obj, mat, lambda co: (x / self.L.ATLAS, 1 - y / self.L.ATLAS), keep)
        return obj

    def rod(self, name, at, r, high, mat, colour, turn=None, n=16):
        """A short round part, its foot at a place, standing up, or turned to face the player."""
        part = lathe(name, [(r, -1.0), (r, high * 0.8), (r * 0.86, high), (0.0, high)], mat, n)
        if turn:
            part.data.transform(turn)
        part.data.transform(Matrix.Translation(at))
        return smoothed(self.plain(part, mat, colour))

    def rim(self, m, x, y, r, colour):
        ring = lathe("rim", [(r, -1.0), (r, 2.2), (r - 1.6, 3.6), (r * 0.74, 3.6), (r * 0.72, 1.0), (0.0, 1.0)], m["gloss"], 20)
        ring.data.transform(Matrix.Translation((x, y, self.L.TOP)))
        return smoothed(self.plain(ring, m["gloss"], colour))

    def cap(self, m, x, y, r, colour):
        """A button's plunger, standing in its rim at (x, y)."""
        high = self.L.BUTTONS["high"]
        top = lathe("cap", [(r, 0.0), (r, high - 1.6), (r - 1.6, high), (0.0, high - 0.6)], m["gloss"], 20)
        top.data.transform(Matrix.Translation((x, y, self.L.TOP)))
        return smoothed(self.plain(top, m["gloss"], colour))

    def stick(self, m, colour):
        """A joystick's shaft and ball, its pivot at its origin."""
        s = self.L.STICKS
        foot = s["pivot"]
        shaft = self.plain(lathe("shaft", [(s["shaft"], foot - 4.0), (s["shaft"], foot + s["high"]), (0.0, foot + s["high"])], m["gloss"], 12), m["gloss"], "rubber")
        rows = [(max(0.0, s["ball"] * math.cos(math.radians(a))), foot + s["high"] + s["ball"] * math.sin(math.radians(a))) for a in range(-75, 91, 15)]
        rows[-1] = (0.0, rows[-1][1])
        ball = self.plain(lathe("ball", rows, m["gloss"], 20), m["gloss"], colour)
        return join([smoothed(shaft), smoothed(ball, 60.0)], "stick")

    def tube(self, m, place):
        """The picture tube, the video's frame across it but for its outermost half pixel: the launcher repeats a texture, so a frame that ran to
        the edge would show its far side there."""
        s = self.L.SCREEN
        wide, high = self.L.SCREEN_PX
        glass = curved("tube", *s["tube"], s["bulge"], lambda a, b: ((0.5 + a * (wide - 1)) / wide, 1 - (0.5 + b * (high - 1)) / high), m["video"], 14, 10)
        glass.data.transform(place)
        return glass

    def coin(self, m):
        """A coin standing on edge, as a slot takes it, its middle at its origin."""
        r = self.L.COIN["money"] / 2
        front = lathe("coin", [(r - 0.01, -0.9), (r, -0.7), (r, 0.7), (r - 0.5, 0.9), (0.0, 0.9)], m["rail"], 24)
        back = lathe("coin_back", [(r - 0.01, 0.0), (0.0, 0.0)], m["rail"], 24)
        back.data.transform(Matrix.Translation((0.0, 0.0, -0.9)) @ Matrix.Rotation(math.pi, 4, "X"))
        whole = self.plain(join([front, back], "coin"), m["rail"], "money")
        whole.data.transform(Matrix.Rotation(math.radians(90.0), 4, "Y"))
        return smoothed(whole)


# ---- The play on a screen ------------------------------------------------------------------------------------------------


def stage(size, sky, glow, sun, turn, lens):
    """An empty scene for the play: the sky's colour and how much it lights, the sun's strength and turn, and the camera, size pixels."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 12
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = size
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (*sky, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = glow
    light = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    light.data.energy = sun
    light.rotation_euler = Euler([math.radians(a) for a in turn])
    scene.collection.objects.link(light)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.lens, camera.data.clip_end = lens, 6000.0
    scene.collection.objects.link(camera)
    scene.camera = camera
    return scene, camera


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


def ball(name, mat, n=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=n, radius=1.0)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def hide(obj, hidden):
    for o in [obj] + list(obj.children):
        o.hide_render = hidden
