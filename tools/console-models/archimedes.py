"""The console theme's Acorn Archimedes system model (godot/themes/console/models/systems/archimedes.glb): a BBC A3000, its three-button
mouse beside it, in front of Acorn's RGB Colour Monitor, showing RISC OS's desktop.

Built in Blender from the real machines' measurements (archimedes_layout.py has them, and the photographs they come from):
archimedes_computer.py builds the computer, its keys, its mouse and the floppy, archimedes_monitor.py the monitor. relief.shade() bakes how
much of the sky each corner sees. The printing is one texture drawn by archimedes_print.py, with the glass's still.

The glass is the material `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/archimedes.mp4, drawn by archimedes_video.py), starting it again each time the clip loops (A6 Card videos);
otherwise, and where there's no decoder, it shows its own texture: RISC OS's desktop.

A node tree (card.finish()): a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the drive's end towards the viewer, the top
tipped up; then the model spec's fit) holding the set; the set holding the floppy (waiting in the drive, shrunk to nothing), the drive's
door, its eject button and its lit light (shrunk to nothing while it's off), Escape, the space bar and the cursor keys, and the mouse, which
holds its left button.

The `focused` clip (14 s, looping; its timing is archimedes_layout.py's, which the video follows) runs a game: the floppy appears beside the
drive showing its label, levels at the slot and slides in, pushing the door open; the mouse moves as the screen's pointer does, clicks the
drive's icon on the icon bar and double-clicks !Odyssey in the window that opens, the light flickering while the disc is read; the space bar
starts the game and the cursor keys steer the ship; Escape goes back to the desktop, whose window is closed; then the eject button pushes the
floppy out and it's taken away.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/archimedes_print.py artifacts/archimedes
    blender -b --factory-startup --python tools/console-models/archimedes.py -- artifacts/archimedes godot/themes/console/models/systems/archimedes.glb
    python tools/console-models/archimedes_video.py godot/themes/console/videos/archimedes.mp4
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archimedes_computer as computer  # noqa: E402
import archimedes_layout as L  # noqa: E402
import archimedes_monitor as monitor  # noqa: E402
from amiga import held, tap  # noqa: E402
from card import finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -24.0     # degrees about the vertical: the right end (the drive) comes towards the viewer
TILT_PITCH = 36.0    # degrees about the horizontal: the top tips up towards the viewer

EDGE = L.BLOCK["half"] + L.DISK["length"] / 2 - L.SEAT[0]    # the floppy's leading edge level with the case's end
OUT, MOUTH, POP = EDGE + 38.0, EDGE + 2.0, 30.0              # where it appears; just outside the slot; how far it's pushed out
LIFT, TIP = 40.0, 28.0                                       # it appears above the slot, tipped to show the viewer its label
AJAR = 86.0                                                  # how far the door swings, degrees


def disk_pose(f):
    """The floppy: appears beside the drive showing its label, levels at the slot and slides in, pushed home; later the drive
    pushes it out, and it's drawn out, lifted and gone."""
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
    t = smooth(phase(f, o2, o3))
    gone = phase(f, o3, o4)
    return Pose(x=OUT, z=LIFT * t + 12.0 * ease_out(gone), pitch=TIP * t, scale=max(HIDDEN, 1 - ease_in(gone)))


def door_pose(f):
    """The door over the slot: open while the floppy is in it, which pushes it, and shut behind it."""
    opened = max(phase(f, L.DISK_IN[3] - 1, L.DISK_IN[3] + 2) * (1 - phase(f, L.DISK_IN[4] - 1, L.DISK_IN[4] + 3)),
                 phase(f, L.DISK_OUT[0] - 1, L.DISK_OUT[0] + 1) * (1 - phase(f, L.DISK_OUT[2] - 2, L.DISK_OUT[2] + 1)))
    return Pose(roll=AJAR * opened)


def timeline(f):
    """The clip at frame f: the floppy, the drive's door, eject button and light (a short blink every few frames while the disc is read), the
    mouse moving as the pointer does, its left button, and the keys."""
    reading = any(f0 <= f < f1 for f0, f1 in L.READS) and (f // 5) % 5 != 3
    (x, y), (x0, y0) = L.pointer(f), L.pointer(0)
    down = dict({name: held(f, spans) for name, spans in L.TURNS.items()}, esc=tap(f, L.QUIT), space=tap(f, L.START))
    poses = {name: Pose(*(computer.PRESS * k)) for name, k in down.items()}
    poses.update({"floppy": disk_pose(f), "door": door_pose(f), "eject": Pose(x=-1.0 * tap(f, L.EJECT)),
                  "drive_light": Pose() if reading else Pose(scale=HIDDEN),
                  "mouse": Pose(x=L.SHUFFLE * (x - x0), y=-L.SHUFFLE * (y - y0)),
                  "mouse_button": Pose(z=-0.9 * max(tap(f, click, 0) for click in L.CLICKS))})
    return poses


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.4),
                  {name: bpy.data.images.load(os.path.join(images, f"archimedes_{image}.png"))
                   for name, image in (("print", "print"), ("video", "screen"))})
    mat = m["print"]

    static, moving = computer.keys(mat, ("esc", "space", "up", "down", "left", "right"))
    screen, glass = monitor.monitor(mat, m["video"])
    whole = computer.case(mat) + static + screen
    mouse, button = computer.mouse(mat)
    eject, floppy = computer.eject_button(mat), computer.floppy(mat)
    (door, door_at), (light, light_at) = computer.door(mat), computer.drive_light(mat)
    solids = whole + list(moving.values()) + [eject, mouse, button]
    shade(solids, solids, reach=70.0, strength=0.8, ground=-L.LIFT)
    shade([glass, floppy, light, door], [], strength=0.0)

    parts = {name: (part, Vector()) for name, part in moving.items()}
    parts.update({"mouse": (mouse, Vector()), "mouse_button": (button, Vector(), "mouse"), "eject": (eject, Vector()), "door": (door, door_at),
                  "floppy": (floppy, Vector(L.SEAT)), "drive_light": (light, light_at)})
    finish("archimedes", join(whole + [glass], "archimedes"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Acorn Archimedes",
           shaded=True)


if __name__ == "__main__":
    main()
