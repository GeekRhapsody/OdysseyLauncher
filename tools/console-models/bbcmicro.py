"""The console theme's BBC Micro system model (godot/themes/console/models/systems/bbcmicro.glb): a BBC Microcomputer Model B, a
Microvitec Cub on its lid and a Viglen twin disc drive beside it, showing the banner the machine starts with.

Built in Blender from the real machines' measurements (bbcmicro_layout.py has them, and the photographs they come from):
bbcmicro_computer.py builds the computer and its keys, bbcmicro_devices.py the drive, the monitor and the floppy.
relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by bbcmicro_print.py, with the
glass's still.

The glass is the material `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/bbcmicro.mp4, drawn by bbcmicro_video.py), starting it again each time the clip loops (A6 Card
videos); otherwise, and where there's no decoder, it shows its own texture: the banner.

A node tree (card.finish()): a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the
viewer, the top tipped up; then the model spec's fit) holding the set; the set holding drive 0's lever, its lit light and the
floppy (both shrunk to nothing at rest), and the keys the clip presses.

The `focused` clip (16 s, looping; its timing is bbcmicro_layout.py's, which the video follows) boots a game: the floppy appears
showing its label, levels at drive 0's slot and slides in, and the lever turns down over it; Shift and Break start the disc, the
drive's light on while the title comes up in teletext; the space bar starts the game, Z and X steer and Return fires; Control and
Break bring the banner back, the lever turns up and the floppy comes out.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/bbcmicro_print.py artifacts/bbcmicro
    blender -b --factory-startup --python tools/console-models/bbcmicro.py -- artifacts/bbcmicro godot/themes/console/models/systems/bbcmicro.glb
    python tools/console-models/bbcmicro_video.py godot/themes/console/videos/bbcmicro.mp4
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bbcmicro_computer as computer  # noqa: E402
import bbcmicro_devices as devices  # noqa: E402
import bbcmicro_layout as L  # noqa: E402
from amiga import held, tap  # noqa: E402
from card import finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -13.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 29.0    # degrees about the horizontal: the top tips up towards the viewer

OUT = L.DISK["size"] + 22.0             # how far in front of its seat the floppy waits: wholly out of the drive
LIFT, TIP = 30.0, 36.0                  # it appears above the slot, tipped to show the viewer its label
PRESSED = ("shift", "ctrl", "break", "space", "z", "x", "return")


def disk_pose(f):
    """The floppy: appears in front of drive 0 showing its label, levels at the slot and slides in; later slides back out, lifts and
    is gone."""
    a, b, c, d, e = L.DISK_IN
    o0, o1, o2, o3 = L.DISK_OUT
    if f < a or f >= o3:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < b:
        return Pose(y=-OUT, z=LIFT, pitch=TIP, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b), 1.4))
    if f < c:
        return Pose(y=-OUT, z=LIFT + 2.0 * math.sin(math.pi * phase(f, b, c)), pitch=TIP)
    if f < d:
        t = smooth(phase(f, c, d))
        return Pose(y=-OUT, z=LIFT * (1 - t), pitch=TIP * (1 - t))
    if f < o0:
        return Pose(y=-OUT * (1 - smooth(phase(f, d, e))))
    if f < o1:
        return Pose(y=-OUT * smooth(phase(f, o0, o1)))
    t, gone = smooth(phase(f, o1, o2)), phase(f, o2, o3)
    return Pose(y=-OUT, z=LIFT * t + 10.0 * ease_out(gone), pitch=TIP * t, scale=max(HIDDEN, 1 - ease_in(gone)))


def timeline(f):
    """The clip at frame f: the floppy, the lever, drive 0's light while the disc is read, and the keys."""
    f %= L.LENGTH
    reading = any(f0 <= f < f1 for f0, f1 in L.READS)
    down = {name: held(f, L.STEER[name]) for name in L.STEER}
    down["space"], down["return"] = tap(f, L.START), max(tap(f, at) for at in L.FIRE)
    for name, at in (("shift", L.BOOT), ("ctrl", L.RESET)):    # held while Break goes down and comes up
        down[name] = held(f, [(at - 8, at + 9)])
    down["break"] = max(tap(f, at) for at in (L.BOOT, L.RESET))
    return {"lever": Pose(roll=90.0 * (smooth(phase(f, *L.SHUT)) - smooth(phase(f, *L.OPEN)))), "floppy": disk_pose(f),
            "lamp": Pose() if reading else Pose(scale=HIDDEN),
            **{name: Pose(x=computer.PRESS.x * t, y=computer.PRESS.y * t, z=computer.PRESS.z * t) for name, t in down.items()}}


def placed(parts, at):
    for part in parts:
        part.data.transform(Matrix.Translation(at))
    return parts


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.65, video=0.9),
                  {name: bpy.data.images.load(os.path.join(images, f"bbcmicro_{image}.png"))
                   for name, image in (("print", "print"), ("video", "screen"))})
    mat = m["print"]

    static, moving = computer.keys(mat, PRESSED)
    screen, glass = devices.monitor(mat, m["video"])
    floor = -L.FEET
    drive_at = Vector((*L.DRIVE["at"], floor + L.DRIVE["feet"]))
    monitor_at = (*L.MONITOR["at"], L.lid(L.MONITOR["at"][1]) + L.MONITOR["feet"] - L.MONITOR["case"]["z"][0])
    panel = computer.plate(mat) + static
    whole = computer.case(mat) + placed(devices.drive(mat), drive_at) + placed(screen + [glass], monitor_at)[:-1]
    lever, floppy, (light, light_at) = devices.lever(mat), devices.floppy(mat), devices.lamp(mat)
    lever.location = drive_at + Vector(devices.hub(0))
    keys = list(moving.values())
    solids = whole + panel + keys + [lever]
    shade(whole + [lever], solids, reach=70.0, strength=0.8, ground=floor)
    shade(panel + keys, whole, reach=70.0, strength=0.5)       # the print has the gaps between the keys
    shade([glass, floppy, light], [], strength=0.0)

    parts = {name: (part, Vector()) for name, part in moving.items()}
    parts.update(lever=(lever, lever.location.copy()), floppy=(floppy, Vector(L.SEAT) + Vector((0.0, 0.0, drive_at.z))),
                 lamp=(light, drive_at + Vector(light_at)))
    finish("bbcmicro", join(whole + panel + [glass], "bbcmicro"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "BBC Micro", shaded=True)


if __name__ == "__main__":
    main()
