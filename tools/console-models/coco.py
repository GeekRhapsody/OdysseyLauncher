"""The console theme's TRS-80 Color Computer system model (godot/themes/console/models/systems/coco.glb): the first, silver-grey Color
Computer of 1980 with its Radio Shack television on a plain stand behind it and a joystick in front, Extended Color BASIC's start on the
screen.

Built in Blender from the real machine's measurements (coco_layout.py has them, and the photographs they come from). The computer's
case is one outline drawn across its width, drawn in towards its ends for their round edges; its sides lean in to the top. The black
panel is let into its slope, the part the keys stand in a little lower, and the Program Pak's slot is cut into its right end. The keys
are low caps, each from a wider foot. The badge and the RAM plate stand proud; the vents over its top edges, the line between the
case's halves and the sockets are printed: cut ones would break up in the grid. coco_devices.py makes the television (on
monitor_stand.py's stand), the joystick and the Pak. relief.shade() bakes how much of the sky each corner sees. The printing is one
texture drawn by coco_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/coco.mp4, drawn by coco_video.py), starting it again each time the clip loops
(A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the start-up screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer, the
top tipped up; then the model spec's fit) holding the set; the set holding the Program Pak (waiting in its slot, shrunk to nothing), the
joystick's stick and its button.

The `focused` clip (10 s, looping; its timing is coco_layout.py's, which the video follows frame for frame) plays a Program Pak as the
Color Computer's manual says to: the computer is switched off (its switch is behind it: only the screen shows it), the Pak goes into the
slot in the right side with its label up, and its game (Hive Hustle, which is made up) starts by itself when it's switched on again. The
red button begins it and the stick steers. Then it's switched off, the Pak comes out, and BASIC is back.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/coco_print.py artifacts/coco
    python tools/console-models/coco_video.py godot/themes/console/videos/coco.mp4
    blender -b --factory-startup --python tools/console-models/coco.py -- artifacts/coco godot/themes/console/models/systems/coco.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coco_layout as L  # noqa: E402
from amiga import rounded, solid  # noqa: E402
from card import curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from coco_devices import joystick, printed, program_pak, television, tint  # noqa: E402
from commodore_64 import dished, tap  # noqa: E402
from mega_drive_cartridge import boolean, box, join  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid, tube  # noqa: E402

TILT_YAW = -20.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 35.0    # degrees about the horizontal: the top tips up towards the viewer
ON_SLOPE = Matrix.Rotation(math.radians(L.TILT), 4, "X")


def from_above(obj, mat, keep):
    return printed(obj, mat, "top", -L.HALF, L.DEPTH, 2 * L.HALF, L.DEPTH, lambda co: (co.x, co.y), keep)


# ---- The computer ----------------------------------------------------------------------------------------------------

def inset(outline, d):
    """An outline drawn in by d all round (it runs clockwise, seen from the right)."""
    out, n = [], len(outline)
    for k, (y, z) in enumerate(outline):
        (y0, z0), (y1, z1) = outline[k - 1], outline[(k + 1) % n]
        a, b = Vector((y - y0, z - z0)).normalized(), Vector((y1 - y, z1 - z)).normalized()
        normal = Vector((a.y + b.y, -a.x - b.x)).normalized()
        reach = d / max(0.6, normal.dot(Vector((a.y, -a.x))))
        out.append((y + normal.x * reach, z + normal.y * reach))
    return out


def shell(mat):
    """The case's two halves as one: its outline across its width, drawn in towards its ends; the panel and the slot cut in; printed."""
    steps = [(L.HALF - L.EDGE * (1 - math.sin(a)), L.EDGE * (1 - math.cos(a))) for a in (math.radians(v) for v in (90, 65, 40, 20, 0))]
    across = [(-x, d) for x, d in steps] + [(x, d) for x, d in reversed(steps)]
    body = solid("shell", [[(x, y, z) for y, z in inset(L.OUTLINE, d)] for x, d in across], mat)
    for v in body.data.vertices:
        if v.co.z > L.SEAM and abs(v.co.x) > L.HALF - L.EDGE - 1.0:
            v.co.x -= math.copysign(L.LEAN * (v.co.z - L.SEAM) / (L.HEIGHT - L.SEAM), v.co.x)

    def cutter(name, plan, r, *levels):
        """A hole down into the slope: a rounded plan at heights off it, each drawn in by so much."""
        x0, x1, y0, y1 = plan
        return solid(name, [[L.place(x, y, h) for x, y in rounded((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 - 2 * i, y1 - y0 - 2 * i, r - i, 5)]
                            for h, i in levels], mat)
    boolean(body, cutter("panel", L.PANEL, L.PANEL_R, (L.PANEL_H, 3.0), (0.0, 0.0), (9.0, 0.0)))
    boolean(body, cutter("inner", L.INNER, L.INNER_R, (L.INNER_H, 1.0), (L.PANEL_H + 0.1, 0.0), (4.0, 0.0)))
    (y0, y1), (z0, z1) = L.SLOT["y"], L.SLOT["z"]
    boolean(body, box("slot", L.HALF - L.SLOT["deep"], L.HALF + 5.0, y0, y1, z0, z1, mat))
    grid(body, 24.0)
    tint(body, mat, "case")
    end = lambda region, sign: printed(body, mat, region, 0.0, 84.0, L.DEPTH, 84.0,  # noqa: E731
                                       lambda co: (co.y if sign > 0 else L.DEPTH - co.y, co.z), lambda c, n: sign * n.x > 0.5)
    end("right", 1)
    end("left", -1)
    printed(body, mat, "front", -L.HALF, L.FRONT_TALL, 2 * L.HALF, L.FRONT_TALL, lambda co: (co.x, co.z), lambda c, n: n.y < -0.5 and c.y < 14.0)
    printed(body, mat, "back", -L.HALF, 84.0, 2 * L.HALF, 84.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > 332.0)
    from_above(body, mat, lambda c, n: n.z > (0.1 if 157.0 < c.y < 185.0 else 0.5) and c.z > 36.0)
    a, b, low, high = L.PANEL                                   # the walls of the steps down to the keys: as dark as what's round them
    sunk = lambda c: a - 0.2 < c.x < b + 0.2 and low - 0.6 < c.y < high + 0.6 and c.z < L.FOOT + L.SLOPE * c.y - 0.15  # noqa: E731
    tint(body, mat, "panelwall", lambda c, n: sunk(c) and n.z < 0.95)
    tint(body, mat, "seam", lambda c, n: sunk(c) and n.x < -0.5)       # these get no light, and would dot in the grid
    return tint(body, mat, "dark", lambda c, n: y0 - 0.1 < c.y < y1 + 0.1 and z0 - 0.1 < c.z < z1 + 0.1 and 100.0 < c.x < L.HALF - 1.2)


def fittings(mat):
    """The tray and the feet under it, the badge on the slope and the plate on the raised back."""
    x, (y0, y1), (z0, z1) = L.BASE["x"], L.BASE["y"], L.BASE["z"]
    parts = [tint(grid(box("tray", -x, x, y0, y1, z0, z1, mat), 40.0, "xy"), mat, "side")]
    parts += [tint(box("foot", a - 9.0, a + 9.0, b - 9.0, b + 9.0, 0.0, z0 + 1.0, mat), mat, "foot") for a, b in L.FEET]
    a, b, c, d = L.BADGE
    corners = lambda i: ((a + i, c + i), (b - i, c + i), (b - i, d - i), (a + i, d - i))  # noqa: E731
    rings = [[L.place(p, q, h) for p, q in corners(i)] for h, i in ((-3.0, 0.0), (0.7, 0.0), (1.4, 0.8))]
    badge = solid("badge", rings, mat)
    a, b, c, d = L.PLATE
    rings = [[(p, q, L.HEIGHT + h) for p, q in corners(i)] for h, i in ((-1.0, 0.0), (0.4, 0.0), (1.6, 2.4))]
    for part in (badge, solid("plate", rings, mat)):
        tint(part, mat, "chrome")
        parts.append(from_above(part, mat, lambda c_, n: n.z > 0.95))
    return parts


def key_solid(key, mat):
    """A key: its sides leaning in to a flat top, its edges and corners eased; its top printed, square to the slope."""
    lean, foot = L.KEY["lean"], L.KEY["foot"]

    def ring(h, i, r):
        return [(x, y, h) for x, y in rounded(0.0, 0.0, 2 * (key.half - i), 2 * (key.deep - i), r, 2)]
    rings = [ring(foot, 0.0, 0.9), ring(-0.7, lean * 0.9, 1.1), ring(0.0, lean + 0.6, 1.0)]
    cap = dished(solid("key", rings, mat), 0.0 if key.name == "space" else 0.25)
    cap.data.transform(Matrix.Translation(L.place(key.x, key.y)) @ ON_SLOPE)
    tint(cap, mat, key.colour + "side")
    from_above(cap, mat, lambda c, n: n.z > 0.75)
    return smoothed(cap, 40.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

PUSH = dict(R=(1, 0), L=(-1, 0), U=(0, 1), D=(0, -1))


def pak_pose(f):
    """The Pak against its seat: out to the right with its label up, then in."""
    (a, b, c, d), (o0, o1, o2, o3) = L.PAK_IN, L.PAK_OUT
    if f < a or f >= o3:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    size = back_out(phase(f, a, b), 1.4) if f < b else 1 - ease_in(phase(f, o2, o3))
    away = (1 - smooth(phase(f, c, d))) if f < o0 else smooth(phase(f, o0, o1))
    return Pose(x=L.PAK["out"] * away, scale=max(HIDDEN, size))


def lean(f):
    """How far over the stick is, to the right and away from the player: its last few frames' pushes evened."""
    ways = [PUSH.get(L.pushed(f + k), (0, 0)) for k in (-3, -2, -1, 0)]
    return tuple(sum(way[i] for way in ways) / len(ways) for i in (0, 1))


def timeline(f):
    right, away = lean(f)
    return {"pak": pak_pose(f), "stick": Pose(roll=L.JOY["tilt"] * right, pitch=-L.JOY["tilt"] * away),
            "button": Pose(y=2.2 * tap(f, L.START - 3, 2))}


# ---- Main ------------------------------------------------------------------------------------------------------------

def lead(mat):
    """The joystick's lead: from its back, along the computer's front, round its left end to LEFT JOYSTK behind it, and its plug there."""
    (x, y), port, z = L.JOY_AT, L.SOCKETS["din"][3], L.SOCKETS["z"]
    left, back = -L.HALF - 5.0, L.DEPTH
    path = [(x - 12.0, y + L.JOY["deep"] - 1.0, 12.0), (x - 14.0, y + L.JOY["deep"] + 6.0, 9.0), (x - 26.0, -8.0, 4.0), (x - 60.0, -7.0, 3.4),
            (left + 4.0, -4.0, 3.4), (left - 1.0, 14.0, 3.4), (left, 60.0, 3.4), (left, 200.0, 3.4), (left, back - 16.0, 3.4), (left + 10.0, back + 12.0, 4.0),
            (port - 20.0, back + 20.0, 14.0), (port, back + 18.0, z), (port, back + 8.0, z)]
    cable = tube("lead", [Vector(p) for p in curve([Vector(q) for q in path], 4)], 3.2, mat, 7)
    plug = tube("plug", [Vector((port, back - 1.0, z)), Vector((port, back + 10.0, z))], 6.6, mat, 10)
    return [smoothed(tint(cable, mat, "cable"), 50.0), smoothed(tint(plug, mat, "dark"), 40.0)]


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.7),
                  dict(print=load("coco_print.png"), video=load("coco_screen.png")))
    mat = m["print"]

    set_, glass = television(mat, m["video"])
    whole = [smoothed(shell(mat), 28.0)] + [smoothed(part, 30.0) for part in fittings(mat) + set_] + lead(mat)
    whole += [key_solid(key, mat) for key in L.keyboard()]
    body, stick, button = joystick(mat)
    stand = Matrix.Translation(Vector((*L.JOY_AT, 0.0)))
    for part in body + [button]:
        part.data.transform(stand)
    pivot = stand @ Vector((0.0, 0.0, L.JOY["pivot"]))
    stick.location = pivot
    pak = smoothed(program_pak(mat), 35.0)
    seat = Vector((L.HALF + L.PAK["grip"], sum(L.SLOT["y"]) / 2, sum(L.SLOT["z"]) / 2))
    pak.location = seat
    parts = dict(pak=(pak, seat), stick=(stick, pivot), button=(button, Vector()))

    solids = whole + body + [stick, button]
    shade(solids, solids, reach=60.0, strength=0.8, ground=0.0)
    shade([glass, pak], [], strength=0.0)
    finish("coco", join(whole + body + [glass], "coco"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Color Computer", shaded=True)


if __name__ == "__main__":
    main()
