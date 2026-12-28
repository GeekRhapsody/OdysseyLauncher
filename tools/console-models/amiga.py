"""The console theme's Amiga system model (godot/themes/console/models/systems/amiga.glb): an Amiga 500 in front of its
Commodore 1084S monitor, Kickstart 1.3 asking for a disk. Also the shape kit most other cards import from here (paint,
solid, rounded, curved, held and tap), which must go on doing exactly what it does.

Built in Blender from the real machines' measurements (amiga_layout.py has them, and the photographs they come from):
amiga_computer.py builds the computer, its keys and the floppy, amiga_monitor.py the monitor. relief.shade() bakes how much
of the sky each corner sees. The printing is one texture drawn by amiga_print.py, with the glass's still.

The glass is the material `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/amiga.mp4, drawn by amiga_video.py), starting it again each time the clip loops (A6 Card
videos); otherwise, and where there's no decoder, it shows its own texture: Kickstart 1.3's hand holding a disk.

A node tree (card.finish()): a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the drive's end towards
the viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the floppy (waiting in the
drive shrunk to nothing), the eject button, the lit drive light (shrunk to nothing while it's off) and the keys the clip
presses (MOVING_KEYS).

The `focused` clip (12 s, looping; its timing is amiga_layout.py's, which the video follows) loads a game and plays
it: the floppy appears beside the drive showing its label, levels at the slot and slides in; the drive light flickers
while it's read; SPACE starts the game, the cursor keys steer the ship and SPACE fires; then the eject button pushes
the floppy out, it's taken away, and Ctrl and both Amiga keys go down together (the Amiga's reset).

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/amiga_print.py artifacts/amiga
    blender -b --factory-startup --python tools/console-models/amiga.py -- artifacts/amiga godot/themes/console/models/systems/amiga.glb
    python tools/console-models/amiga_video.py godot/themes/console/videos/amiga.mp4
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import amiga_layout as L  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import new_object  # noqa: E402

TILT_YAW = -20.0     # degrees about the vertical: the right end (the drive) comes towards the viewer
TILT_PITCH = 34.0    # degrees about the horizontal: the top tips up towards the viewer
RESET_KEYS = ("ctrl", "lamiga", "ramiga")
MOVING_KEYS = RESET_KEYS + ("up", "down", "space")   # the reset's, and the game's


# ---- The kit the other cards import ----------------------------------------------------------------------------------

def paint(obj, mat, uv_of, keep):
    """Gives the faces keep(centre, normal, material name) accepts the material mat and the UVs uv_of(corner)."""
    mesh = obj.data
    names = [m.name for m in mesh.materials]
    if mat.name not in names:
        mesh.materials.append(mat)
        names.append(mat.name)
    index = names.index(mat.name)
    # One layer, the one exported as TEXCOORD_0: a boolean's cutter can bring a second, and joins match them by name.
    while len(mesh.uv_layers) > 1:
        mesh.uv_layers.remove(mesh.uv_layers[1])
    uv = mesh.uv_layers[0] if mesh.uv_layers else mesh.uv_layers.new(name="UVMap")
    uv.name = "UVMap"
    for p in mesh.polygons:
        if keep(p.center, p.normal, names[p.material_index]):
            p.material_index = index
            for li in p.loop_indices:
                uv.data[li].uv = uv_of(mesh.vertices[mesh.loops[li].vertex_index].co)


def solid(name, rings, mat):
    """A solid through rings of 3D points (each the same count, in the same order), capped at both ends."""
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    for a, b in zip(verts, verts[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.faces.new(verts[0])
    bm.faces.new(list(reversed(verts[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_object(name, bm, mat)


def rounded(cx, cz, w, h, r, segments=5):
    """A rounded rectangle's outline in (x, z), w x h centred on (cx, cz), anticlockwise from its right side."""
    points = []
    for qx, qz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, oz = cx + qx * (w / 2 - r), cz + qz * (h / 2 - r)
        for k in range(segments + 1):
            a = math.radians(a0 + 90 * k / segments)
            points.append((ox + r * math.cos(a), oz + r * math.sin(a)))
    return points


def curved(name, w, h, bulge, uv, mat, nu=16, nv=12, keep=None):
    """A screen facing the viewer (-y), w x h about its origin, its middle bulging bulge towards the viewer; uv(a, b)
    gives the UV of the point a across from its left and b down from its top (both 0 to 1). keep(i, j), if given,
    says which of its nu x nv cells to make (a part of the screen)."""
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new("UVMap")
    grid = [[bm.verts.new((w * (i / nu - 0.5), -bulge * (1 - (2 * i / nu - 1) ** 2) * (1 - (2 * j / nv - 1) ** 2),
                           h * (0.5 - j / nv))) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            if keep is not None and not keep(i, j):
                continue
            corners = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))       # wound to face -y
            face = bm.faces.new([grid[b][a] for a, b in corners])
            face.smooth = True
            for loop, (a, b) in zip(face.loops, corners):
                loop[layer].uv = uv(a / nu, b / nv)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    return new_object(name, bm, mat)


def tap(f, f0, hold=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def held(f, spans):
    """A key held through (from, to) spans: down in three frames, back up in three."""
    return max((smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f1, f1 + 3))) for f0, f1 in spans), default=0.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

OUT = L.WIDTH / 2 + 40.0 + L.DISK["length"] / 2 - L.SEAT[0]    # where the floppy appears: 40 mm out from the drive,
LIFT, TIP = 44.0, 30.0                                          # above the slot, tipped to show the viewer its label
MOUTH = L.WIDTH / 2 + 2.0 + L.DISK["length"] / 2 - L.SEAT[0]    # its leading edge just outside the slot
POP = 30.0                                                      # how far the drive pushes it out


def disk_pose(f):
    """The floppy: appears beside the drive showing its label, levels at the slot and slides in, pushed home; later
    the drive pushes it out, and it's drawn out, lifted and gone."""
    a, b, c, d, e = L.DISK_IN
    o0, o1, o2, o3, o4 = L.DISK_OUT
    if f < a or f >= o4:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < b:
        return Pose(x=OUT, z=LIFT, pitch=TIP, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b), 1.4))
    if f < c:
        return Pose(x=OUT, z=LIFT + 2.0 * math.sin(math.pi * phase(f, b, c)), pitch=TIP)
    if f < d:
        t = smooth(phase(f, c, d))
        return Pose(x=OUT + (MOUTH - OUT) * t, z=LIFT * (1 - t), pitch=TIP * (1 - t))
    if f < e:
        return Pose(x=MOUTH * (1 - smooth(phase(f, d, e))))
    if f < o0:
        return Pose(x=-1.5 * math.sin(math.pi * phase(f, e, e + 4)))    # pushed home, and settles
    if f < o1:
        return Pose(x=POP * back_out(phase(f, o0, o1), 1.6))
    if f < o2:
        return Pose(x=POP + (OUT - POP) * smooth(phase(f, o1, o2)))
    if f < o3:
        t = smooth(phase(f, o2, o3))
        return Pose(x=OUT, z=LIFT * t, pitch=TIP * t)
    t = phase(f, o3, o4)
    return Pose(x=OUT, z=LIFT + 12.0 * ease_out(t), pitch=TIP, scale=max(HIDDEN, 1 - ease_in(t)))


def timeline(f, press):
    """The clip at frame f: the floppy, the drive light while the disk is read (a short blink every few frames), the
    eject button, and the keys: SPACE starts the game and fires, the cursor keys steer the ship (the video follows
    them), and Ctrl and each Amiga key go down in turn and are let go together, the reset. press: a key's travel."""
    reading = L.READ[0] <= f < L.READ[1] and (f // 5) % 5 != 3
    poses = {"floppy": disk_pose(f), "drive_light": Pose() if reading else Pose(scale=HIDDEN),
             "eject": Pose(x=-1.5 * tap(f, L.EJECT))}
    down = {name: held(f, [(L.RESET[0] + 3 * k, L.RESET[1])]) for k, name in enumerate(RESET_KEYS)}
    down.update(up=held(f, L.UP), down=held(f, L.DOWN), space=max(tap(f, f0) for f0 in (L.START,) + L.FIRE))
    for name, d in down.items():
        poses[name] = Pose(x=press.x * d, y=press.y * d, z=press.z * d)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    # Imported here: these modules import the kit above, and importing the kit must not load them.
    import amiga_computer as computer
    import amiga_monitor as monitor
    from card import finish, materials
    from mega_drive_cartridge import join
    from relief import shade

    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.4),
                  {name: bpy.data.images.load(os.path.join(images, f"amiga_{image}.png"))
                   for name, image in (("print", "print"), ("video", "screen"))})
    mat = m["print"]

    static, moving = computer.keys(mat, MOVING_KEYS)
    screen, glass = monitor.monitor(mat, m["video"])
    for part in screen + [glass]:
        part.data.transform(Matrix.Translation((*L.AT, 0.0)))
    whole = computer.case(mat) + static + screen
    eject, floppy, (light, light_at) = computer.eject_button(mat), computer.floppy(mat), computer.drive_light(mat)
    solids = whole + list(moving.values()) + [eject]
    frame, plate = screen[:2]
    shade([part for part in solids if part is not plate], solids, reach=70.0, strength=0.8, ground=-12.0)
    shade([plate], [part for part in solids if part is not frame], reach=70.0, strength=0.8)    # its edges touch the frame
    shade([glass, floppy, light], [], strength=0.0)

    parts = {name: (key, Vector()) for name, key in moving.items()}
    parts.update(eject=(eject, Vector()), floppy=(floppy, Vector(L.SEAT)), drive_light=(light, light_at))
    finish("amiga", join(whole + [glass], "amiga"), parts, lambda f: timeline(f, computer.PRESS), L.LENGTH, TILT_YAW, TILT_PITCH,
           out, "Amiga", shaded=True)


if __name__ == "__main__":
    main()
