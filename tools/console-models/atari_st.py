"""The console theme's Atari ST system model (godot/themes/console/models/systems/atarist.glb): an Atari 520STFM, its mouse
beside it, in front of its SC1224 monitor, showing GEM's desktop.

Built in Blender from the real machines' measurements (atari_st_layout.py has them, and the photographs they come from):
atari_st_computer.py builds the computer, its keys, its mouse and the floppy, atari_st_monitor.py the monitor.
relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by atari_st_print.py, with
the glass's still.

The glass is the material `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/atarist.mp4, drawn by atari_st_video.py), starting it again each time the clip loops (A6 Card
videos); otherwise, and where there's no decoder, it shows its own texture: GEM's desktop.

A node tree (card.finish()): a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the drive's end towards
the viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the floppy (waiting in the
drive, shrunk to nothing), the eject button, the lit drive light (shrunk to nothing while it's off), Esc, and the mouse,
which holds its left button.

The `focused` clip (14 s, looping; its timing is atari_st_layout.py's, which the video follows) runs a game: the floppy
appears beside the drive showing its label, levels at the slot and slides in; the mouse moves as the screen's pointer does
and double-clicks the drive's icon, then ODYSSEY.PRG, the drive light flickering while each is read; a click starts the
game, the mouse steers the ship and its button fires; Esc goes back to the desktop, whose window is closed; then the eject
button pushes the floppy out and it's taken away.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/atari_st_print.py artifacts/atarist
    blender -b --factory-startup --python tools/console-models/atari_st.py -- artifacts/atarist godot/themes/console/models/systems/atarist.glb
    python tools/console-models/atari_st_video.py godot/themes/console/videos/atarist.mp4
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atari_st_computer as computer  # noqa: E402
import atari_st_layout as L  # noqa: E402
import atari_st_monitor as monitor  # noqa: E402
from amiga import tap  # noqa: E402
from card import finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -20.0     # degrees about the vertical: the right end (the drive) comes towards the viewer
TILT_PITCH = 33.5    # degrees about the horizontal: the top tips up towards the viewer

EDGE = L.RAISED["half"] + L.DISK["length"] / 2 - L.SEAT[0]   # the floppy's leading edge level with the case's end
OUT, MOUTH, POP = EDGE + 40.0, EDGE + 2.0, 30.0              # where it appears; just outside the slot; how far it's pushed out
LIFT, TIP = 44.0, 30.0                                       # it appears above the slot, tipped to show the viewer its label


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


def timeline(f):
    """The clip at frame f: the floppy, the eject button, the drive light while the disk is read (a short blink every few
    frames), the mouse moving as the pointer does, its left button, and Esc."""
    reading = any(f0 <= f < f1 for f0, f1 in L.READS) and (f // 5) % 5 != 3
    (x, y), (x0, y0) = L.pointer(f), L.pointer(0)
    esc = tap(f, L.QUIT)
    return {"floppy": disk_pose(f), "eject": Pose(x=-1.0 * tap(f, L.EJECT)),
            "drive_light": Pose() if reading else Pose(scale=HIDDEN),
            "mouse": Pose(x=L.SHUFFLE * (x - x0), y=-L.SHUFFLE * (y - y0)),
            "mouse_button": Pose(z=-1.8 * max(tap(f, click, 0) for click in L.CLICKS)),
            "esc": Pose(x=computer.PRESS.x * esc, y=computer.PRESS.y * esc, z=computer.PRESS.z * esc)}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.4),
                  {name: bpy.data.images.load(os.path.join(images, f"atari_st_{image}.png"))
                   for name, image in (("print", "print"), ("video", "screen"))})
    mat = m["print"]

    static, moving = computer.keys(mat, ("esc",))
    screen, glass = monitor.monitor(mat, m["video"])
    for part in screen + [glass]:
        part.data.transform(Matrix.Translation((*L.AT, L.LIFT)))
    whole = computer.case(mat) + static + screen
    mouse, button = computer.mouse(mat)
    eject, floppy, (light, light_at) = computer.eject_button(mat), computer.floppy(mat), computer.drive_light(mat)
    solids = whole + list(moving.values()) + [eject, mouse, button]
    shade(solids, solids, reach=70.0, strength=0.8, ground=-L.LIFT * 0.4)
    shade([glass, floppy, light], [], strength=0.0)

    parts = {"mouse": (mouse, Vector()), "mouse_button": (button, Vector(), "mouse"), "esc": (moving["esc"], Vector()),
             "eject": (eject, Vector()), "floppy": (floppy, Vector(L.SEAT)), "drive_light": (light, light_at)}
    finish("atarist", join(whole + [glass], "atarist"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Atari ST",
           shaded=True)


if __name__ == "__main__":
    main()
