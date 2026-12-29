"""The console theme's MSX2 system model (godot/themes/console/models/systems/msx2.glb): a Philips NMS 8250, its keyboard in front of
it and Philips's monitor for its MSX computers, the VS 0080, on top, showing a game's title.

Built in Blender from the real machines' measurements (msx2_layout.py has them, and the photographs they come from):
msx2_computer.py builds the unit, the keyboard and the disk, and takes the monitor from msx_monitor.py. relief.shade() bakes how much
of the sky each corner sees. The printing is one texture drawn by msx2_print.py, with the glass's still.

The glass is the material `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/msx2.mp4, drawn by msx2_video.py), starting it again each time the clip loops (A6 Card videos);
otherwise, and where there's no decoder, it shows its own texture: the game's title.

A node tree (card.finish()): a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the drive's end towards the viewer,
the top tipped up; then the model spec's fit) holding the set; the set holding the disk (in the drive), the eject button, the power
switch, the lit POWER and drive lights, and the keys the clip presses.

The `focused` clip (16 s, looping; its timing is msx2_layout.py's, which the video follows) plays the disk in the drive: the space bar
starts the game, the cursor keys steer the ship and the space bar fires. Then the eject button goes in, the disk comes out and is
taken away, and the power switch goes in, and POWER goes out. The disk slides into the drive again, the switch goes in, POWER comes on,
and the drive's light flickers while the title is read from it.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/msx2_print.py artifacts/msx2
    blender -b --factory-startup --python tools/console-models/msx2.py -- artifacts/msx2 godot/themes/console/models/systems/msx2.glb
    python tools/console-models/msx2_video.py godot/themes/console/videos/msx2.mp4
"""

import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import msx2_computer as computer  # noqa: E402
import msx2_layout as L  # noqa: E402
from amiga import held, tap  # noqa: E402
from card import finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -18.0     # degrees about the vertical: the right end (the drive, the cartridge slots) comes towards the viewer
TILT_PITCH = 30.0    # degrees about the horizontal: the top tips up towards the viewer
CLEAR_OF_IT = 112.0  # how far in front of its seat the disk is wholly out of the drive
POPPED = 26.0        # how far the drive pushes it out
PRESSED = ("up", "down", "left", "right", "space")


def disk_pose(f):
    """The disk at frame f: in the drive; pushed out, pulled clear, lifted away; then the other way about."""
    pop, popped, pull, clear, gone = L.DISK_OUT
    seen, hung, slide, seated = L.DISK_IN
    if f < pull:
        return Pose(y=-POPPED * back_out(phase(f, pop, popped), 1.2))
    if f < seen:
        away = phase(f, clear, gone)
        if away >= 1:
            return Pose(scale=HIDDEN)
        return Pose(y=-POPPED - (CLEAR_OF_IT - POPPED) * smooth(phase(f, pull, clear)), z=26.0 * ease_in(away), scale=max(HIDDEN, 1 - ease_in(away)))
    if f < slide:
        return Pose(y=-CLEAR_OF_IT, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, seen, hung), 1.4))
    return Pose(y=-CLEAR_OF_IT * (1 - smooth(phase(f, slide, seated))))


def timeline(f):
    """The clip at frame f: the disk, the two buttons, the lights and the keys."""
    f %= L.LENGTH
    down = {name: held(f, L.STEER[name]) for name in L.STEER}
    down["space"] = max(tap(f, at) for at in (L.START,) + L.FIRE)
    lit = lambda shown: Pose() if shown else Pose(scale=HIDDEN)  # noqa: E731
    reading = any(a <= f < b for a, b in L.READING) and (f // 3) % 5 != 3
    return {"disk": disk_pose(f), "eject": Pose(y=1.2 * tap(f, L.EJECT_AT, 4)),
            "power": Pose(y=1.4 * max(tap(f, L.SWITCH_OFF), tap(f, L.SWITCH_ON))),
            "power_light": lit(not L.SWITCH_OFF + 3 <= f < L.SWITCH_ON + 3), "drive_light": lit(reading),
            **{name: Pose(x=computer.PRESS.x * t, y=computer.PRESS.y * t, z=computer.PRESS.z * t) for name, t in down.items()}}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.6),
                  dict(print=load("msx2_print.png"), video=load("msx2_screen.png")))
    mat = m["print"]

    static, moving = computer.keys(mat, PRESSED)
    keyboard = computer.shell(mat) + static
    screen, glass = computer.monitor(mat, m["video"])
    for part in screen + [glass]:
        part.data.transform(Matrix.Translation((*L.MONITOR_AT, L.FEET + L.TALL)))
    for part in keyboard + list(moving.values()):
        part.data.transform(Matrix.Translation((*L.KB_AT, 0.0)))
    whole = computer.unit(mat) + keyboard + screen + [computer.lead(mat)]
    panel, strip = L.PANEL["deep"], L.STRIP["deep"]
    eject, power = computer.button("eject", L.EJECT, panel, mat), computer.button("power", L.POWER, strip, mat)
    reset, at = computer.button("reset", L.RESET, strip, mat)
    reset.data.transform(Matrix.Translation(at))
    lights = dict(power_light=computer.light("power_light", L.POWER_LIGHT, strip, "lit_green", mat),
                  drive_light=computer.light("drive_light", L.DRIVE_LIGHT, panel, "lit_red", mat))
    floppy = computer.disk(mat)
    for part, where in (eject, power):
        part.location = where
    solids = whole + [reset, eject[0], power[0]] + list(moving.values())
    shade(solids, solids, reach=70.0, strength=0.75, ground=0.0)
    shade([glass, floppy] + [part for part, _ in lights.values()], [], strength=0.0)

    parts = {name: (part, Vector()) for name, part in moving.items()}
    parts.update(disk=(floppy, Vector(L.SEAT)), eject=eject, power=power, **lights)
    finish("msx2", join(whole + [reset, glass], "msx2"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "MSX2", shaded=True)


if __name__ == "__main__":
    main()
