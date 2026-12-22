"""The console theme's 64DD system model (godot/themes/console/models/systems/n64dd.glb): the Nintendo 64 standing on
its 64DD, its controller in front.

Built in Blender. The console and the controller are n64.py's own, built by its functions, the console lifted onto the
drive; the drive (n64dd_layout.py has its measurements) is the console's plan grown taller, its two pods n64.py's too, up
to the groove over the console's feet, the panel sunk into its front between them with the disk's slot cut into it. The
printing is three textures: n64_print.py's two (the console and the controller) and n64dd_print.py's (the drive's front,
the disk's label), all drawn into the same folder.

A node tree: a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer, the
top tipped up; then the model spec's fit: standing on y = 0, centred, the largest side 1 m) holding the set; the set
holding the disk (waiting in front of its slot, shrunk to nothing), EJECT, the console's POWER knob and its light
(shrunk to nothing while it's off), and the controller's stick, A, B and START.

The `focused` clip (8 s, looping): the disk appears in front of the drive and slides into its slot; POWER slides on and
the light comes on; the stick swings round and A, B and START are pressed; then EJECT, the disk slides back out and
goes, and POWER goes off.

Five materials (the console's case, media and glass; the drive's dd and disk) and three textures, within the system model
budget. Run from the repo root:

    python tools/console-models/n64_print.py artifacts/n64dd
    python tools/console-models/n64dd_print.py artifacts/n64dd
    blender -b --factory-startup --python tools/console-models/n64dd.py -- artifacts/n64dd godot/themes/console/models/systems/n64dd.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n64  # noqa: E402
import n64_layout as N  # noqa: E402
import n64_pad  # noqa: E402
import n64dd_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, material  # noqa: E402
from relief import shade  # noqa: E402
from saturn import inset  # noqa: E402

TILT_YAW = -22.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 36.0    # degrees about the horizontal: the top tips up towards the viewer
PRESSES = dict(a=(84, 102, 110, 146), b=(124, 130), start=(66, 168))


PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def circle(cx, cy, r, n=24):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ---- The drive -------------------------------------------------------------------------------------------------------

def drive(m):
    """The 64DD: its case with the panel sunk into its front and the slot cut into the panel, its pods and feet."""
    mat, around = m["case"], n64.plan(0.0)
    rows = ((3.0, N.BOTTOM), (2.0, N.BOTTOM + 1.0), (0.2, N.SEAM[0]), (0.0, L.TOP - 1.4), (0.5, L.TOP - 0.3), (1.6, L.TOP))
    case = solid("n64dd", [n64.ring(inset(around, d), z) for d, z in rows], mat)
    (x0, x1), (z0, z1), depth = L.RECESS["x"], L.RECESS["z"], L.RECESS["depth"]
    (s0, s1), (t0, t1) = L.SLOT["x"], L.SLOT["z"]
    front = N.front_y(0.0)
    boolean(case, box("recess", x0, x1, front - 30.0, front + depth, z0, z1, m["dd"]))
    boolean(case, box("slot", s0, s1, front - 5.0, front + 120.0, t0, t1, m["dd"]))
    paint(case, mat, n64.PRINT.swatch("case"), lambda c, n, kind: kind == "case")
    paint(case, m["dd"], PRINT.swatch("panel"), lambda c, n, kind: kind == "dd")
    face = PRINT.uv("front", 2 * L.FRONT, L.TOP)
    paint(case, m["dd"], lambda co: face(co.x + L.FRONT, L.TOP - co.z),
          lambda c, n, kind: n.y < -0.9 and c.y < 40.0 and abs(c.x) < 82.0)
    paint(case, m["dd"], PRINT.swatch("dark"),
          lambda c, n, kind: s0 - 0.5 < c.x < s1 + 0.5 and t0 - 0.5 < c.z < t1 + 0.5 and c.y > front + depth + 0.5)
    parts = [case] + n64.feet(mat) + n64.side_vents(mat)
    for s in (-1, 1):
        parts.append(n64.weld(join(n64.pod(mat, s, L.PODS), "pod")))
    size = L.LIGHT["size"]
    parts += [n64.ellipse(L.LIGHT["at"], (size[0] + 0.8, size[1] + 0.8), 0.1, "line", mat),
              n64.ellipse(L.LIGHT["at"], size, 0.2, "unlit", mat)]
    return [smoothed(p) for p in parts]


def eject(m):
    (ex, ez), r = L.EJECT["at"], L.EJECT["r"]
    part = solid("eject", [[(x, y, z) for x, z in circle(0.0, 0.0, r, 20)] for y in (-2.4, 1.0)], m["dd"])
    bevel(part, 0.8, segments=1)
    coloured(part, m["dd"], PRINT, "button")
    return part, Vector((ex, N.front_y(0.0) + L.RECESS["depth"], ez))


def disk(m):
    """The disk, lying flat, its middle at its origin, its label up, going in along +y; and its seat in the drive."""
    w, d, t = L.DISK["size"]
    part = solid("disk", [[(x, y, z) for x, y in rounded(0.0, 0.0, w, d, 4.0, 3)] for z in (-t / 2, t / 2)], m["disk"])
    bevel(part, 1.0, segments=2)
    coloured(part, m["disk"], PRINT, "disk")
    label = PRINT.uv("disk", w, d)
    paint(part, m["disk"], lambda co: label(co.x + w / 2, d / 2 - co.y), lambda c, n, kind: n.z > 0.9)
    seat = Vector((sum(L.SLOT["x"]) / 2, N.front_y(0.0) + d / 2 + 8.0, sum(L.SLOT["z"]) / 2))
    return part, seat


# ---- The focused clip ------------------------------------------------------------------------------------------------

def timeline(f):
    out = L.DISK["out"]
    if f < 6 or f >= 222:
        cd = Pose(y=-out, scale=HIDDEN)
    elif f < 14:
        cd = Pose(y=-out, scale=max(HIDDEN, back_out(phase(f, 6, 13))))
    elif f < 20:
        cd = Pose(y=-out, z=2.0 * math.sin(2 * math.pi * phase(f, 14, 20)))
    elif f < 36:
        cd = Pose(y=-out * (1 - smooth(phase(f, 20, 36))))
    elif f < 194:
        cd = Pose(y=1.6 * math.sin(math.pi * phase(f, 36, 42)))
    elif f < 210:
        cd = Pose(y=-out * ease_out(phase(f, 194, 210)))
    else:
        cd = Pose(y=-out, z=10.0 * ease_out(phase(f, 210, 222)), scale=max(HIDDEN, 1 - ease_in(phase(f, 214, 222))))
    on = smooth(phase(f, 42, 48)) * (1 - smooth(phase(f, 200, 206)))
    poses = {"disk": cd, "eject": Pose(y=L.EJECT["press"] * n64.tap(f, 188, 4)), "power": Pose(y=N.POWER["travel"] * on),
             "light": Pose() if on > 0.5 else Pose(scale=HIDDEN)}
    poses.update(n64.playing(f, PRESSES, (56, 136), (150, 164)))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = n64.materials(images)
    drive_print = bpy.data.images.load(os.path.join(images, "n64dd_print.png"))
    m["dd"] = material("dd", "#FFFFFF", 0.55, drive_print)
    m["disk"] = material("disk", "#FFFFFF", 0.45, drive_print)

    up = Vector((0.0, 0.0, L.HEIGHT))
    keys = n64.moving(m)
    still = []
    for name in ("flap_front", "flap_back", "reset"):      # the flaps shut: part of the set here
        part, where = keys.pop(name)
        part.data.transform(Matrix.Translation(where))
        still.append(part)
    console = n64.console(m, stands=False) + still
    for part in console:
        part.data.transform(Matrix.Translation(up))
    case = drive(m)
    shade(case, case + console, reach=26.0, ground=0.0)
    pad, buttons, start, way = n64_pad.controller(m, L.PAD["at"])
    parts = {name: (part, where + up) for name, (part, where) in keys.items()}
    parts.update(buttons, eject=eject(m), disk=disk(m))
    for part, _ in parts.values():
        smoothed(part)
    plain = [part for part in still + [part for part, _ in parts.values()] if not part.data.color_attributes]
    shade(plain, plain, strength=0.0)
    whole = join(case + console + pad + n64.lead(m, start, way, L.PAD["lead"], L.HEIGHT), "n64dd")
    finish("n64dd", whole, parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "64DD", shaded=True)


if __name__ == "__main__":
    main()
