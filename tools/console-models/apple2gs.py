"""The console theme's Apple IIGS system model (godot/themes/console/models/systems/apple2gs.glb): an Apple IIGS, its AppleColor RGB
monitor on it, its Apple 3.5 Drive beside it, its keyboard and mouse in front.

Built in Blender from the real machines' measurements (apple2gs_layout.py has them, and the photographs they come from).
apple2gs_computer.py builds the computer, apple2gs_devices.py the rest; apple2gs_print.py draws the one texture they share. The
computer, the drive, the keyboard and the mouse are true to each other; the monitor is at three quarters of its size, so that the
computer stays the larger. relief.shade() bakes how much of the sky each corner sees.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays
the theme's video for it there (godot/themes/console/videos/apple2gs.mp4, drawn by apple2gs_video.py), starting it again each time
the clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, Check startup device!.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right side towards the viewer,
the top tipped up; then the model spec's fit) holding the set; the set holding the disk (waiting in the drive, shrunk to nothing),
the drive's light, lit, its eject button, and the keys the clip presses.

The `focused` clip (12 s, looping; its timing is apple2gs_layout.py's, which the video follows frame for frame): a 3.5-inch disk (a
made-up game's, Odyssey) slides into the drive; Control, Command and Reset, the key with the triangle, start the machine again;
Welcome to the IIGS, then Odyssey's title; RETURN starts it, and the arrow keys and the space bar play it; the eject button lets
the disk out, and with the machine started again there's no disk to be found.

Two materials (the printed plastic, and the glass) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/apple2gs_print.py artifacts/apple2gs
    python tools/console-models/apple2gs_video.py godot/themes/console/videos/apple2gs.mp4
    blender -b --factory-startup --python tools/console-models/apple2gs.py -- artifacts/apple2gs godot/themes/console/models/systems/apple2gs.glb
"""

import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apple2gs_devices as D  # noqa: E402
import apple2gs_layout as L  # noqa: E402
from amiga import held  # noqa: E402
from apple2gs_computer import computer, moved  # noqa: E402
from card import finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from macintosh import lit_from_above  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from pc98 import evened  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -18.0     # degrees about the vertical: the right side comes towards the viewer
TILT_PITCH = 27.0    # degrees about the horizontal: the top tips up towards the viewer
TRAVEL = 2.8         # how far a key goes down


# ---- The focused clip ------------------------------------------------------------------------------------------------

def disk_out(f):
    """How far out of its seat the disk is, and its size."""
    a, b, c, d = L.DISK_IN
    _, out, wait, gone = L.EJECT
    far, popped = L.DISK["wait"], L.DISK["popped"]
    if f < a or f >= gone:
        return 0.0, HIDDEN
    if f < b:
        return far, max(HIDDEN, back_out(phase(f, a, b), 1.4))
    if f < d:
        return far * (1 - smooth(phase(f, c, d))), 1.0
    if f < out:
        return 0.0, 1.0
    if f < wait:
        return popped * back_out(phase(f, out, out + 6), 1.2), 1.0
    t = phase(f, wait, gone)
    return popped + (far - popped) * smooth(t), max(HIDDEN, 1 - ease_in(phase(f, wait + 6, gone)))


def presses():
    """When each key the clip uses goes down and comes up."""
    together = [(at - 8, at + 6) for at in L.RESTARTS]
    spans = {name: together for name in L.RESTART}
    spans["reset"] = [(at - 2, at + 2) for at in L.RESTARTS]
    spans["return"] = [(L.RETURN - 3, L.RETURN + 1)]
    return dict(spans, **{name: [(a - 2, b - 1) for a, b in L.TAPS[name]] for name in L.PLAYED})


def timeline(ways):
    spans = presses()

    def poses(f):
        out, scale = disk_out(f)
        at = {name: ways[name] * (TRAVEL * held(f, spans[name])) for name in ways}
        moving = {name: Pose(x=d.x, y=d.y, z=d.z) for name, d in at.items()}
        return dict(moving, disk=Pose(y=-out, scale=scale), drive_light=Pose() if L.lit(f) else Pose(scale=HIDDEN),
                    eject=Pose(y=1.6 * held(f, [(L.EJECT[0], L.EJECT[1])])))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.4),
                  dict(print=load("apple2gs_print.png"), video=load("apple2gs_screen.png")))
    mat = m["print"]

    unit, box = computer(mat), D.drive(mat)
    *tube, screen = D.monitor(mat, m["video"])
    body, reset = D.back_strip(mat)
    caps = D.keys(mat)
    caps["reset"] = (reset, Vector((0.0, 0.0, -1.0)))
    keyboard = moved(D.slab(mat) + [body] + [cap for cap, _ in caps.values()], *L.KEYBOARD["at"])
    mouse, cords = D.mouse(mat), D.leads(mat)
    (button, hole), button_at = D.eject(mat)
    disk, disk_at = D.disk(mat)
    light, light_at = D.in_use(mat)
    eject = join([button, hole], "eject")
    for part, where in ((disk, disk_at), (light, light_at), (eject, button_at)):
        part.location = where

    big = unit + tube + box + mouse
    shade(big, big + keyboard, reach=70.0, strength=0.72, ground=0.0)
    shade(keyboard, keyboard, reach=26.0, strength=0.42, ground=0.0)
    shade(cords, big + keyboard, reach=30.0, strength=0.6, ground=0.0)
    front, low = L.KEYBOARD["at"][1], L.KEYBOARD["lip"]
    evened(keyboard[0], 0.94, lambda c, n: abs(n.z) < 0.5 and low < L.deck(c.y - front) - c.z < low + L.KEYBOARD["gap"])
    for part in unit[:2]:
        lit_from_above(part, 0.87, L.FEET + L.HEIGHT)
    shade([screen, disk, light, eject], [], strength=0.0)

    ways = {name: caps[name][1] for name in L.RESTART + ("reset", "return") + L.PLAYED}
    parts = dict({name: (caps[name][0], Vector()) for name in ways}, disk=(disk, disk_at), drive_light=(light, light_at), eject=(eject, button_at))
    still = [part for part in keyboard if part not in [caps[name][0] for name in ways]]
    finish("apple2gs", join(big + still + cords + [screen], "apple2gs"), parts, timeline(ways), L.LENGTH, TILT_YAW, TILT_PITCH, out,
           "Apple IIGS", shaded=True)


if __name__ == "__main__":
    main()
