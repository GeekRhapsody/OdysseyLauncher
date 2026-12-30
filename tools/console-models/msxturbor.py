"""The console theme's MSX turbo R system model (godot/themes/console/models/systems/msxturbor.glb): Panasonic's FS-A1GT, with Panasonic's
TH-14G2 behind it on a plain stand, showing a game.

Built in Blender from the real machine's measured shape (msxturbor_layout.py has the measurements and where they come from;
msxturbor_computer.py builds the parts). The printing is one texture drawn by msxturbor_print.py, on two materials: the case's, and the
black band's, glossier. The glass is the `video` material, which plays msxturbor_video.py's film of the screen. The shade its hollows hold
is baked into its vertex colours (relief.py).

A node tree (card.finish()): the root holding the set; the set holding the disk (in the drive), the eject button, RESET, the autofire's
slider, the three lights the clip uses and the keys it presses.

The `focused` clip (14.7 s, looping) plays a game: the space bar starts it, the cursor keys fly it, the space bar fires; the autofire's
slider goes up to fast and the space bar, held, fires on and on. Then the slider goes back, the eject button is pressed, the disk comes
out of the right end and goes; it's slid in again, RESET is pressed, R800's light goes out while the machine starts, FDD IN USE flickers as
the title is read, and the title comes up as the clip began.

Three materials (print, gloss, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/msxturbor_print.py artifacts/msxturbor
    blender -b --factory-startup --python tools/console-models/msxturbor.py -- artifacts/msxturbor godot/themes/console/models/systems/msxturbor.glb
    python tools/console-models/msxturbor_video.py godot/themes/console/videos/msxturbor.mp4
"""

import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import msxturbor_computer as computer  # noqa: E402
import msxturbor_layout as L  # noqa: E402
from amiga import held, tap  # noqa: E402
from card import finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -17.0     # degrees about the vertical: the right end (the drive) comes towards the viewer
TILT_PITCH = 33.0    # degrees about the horizontal: the top tips up towards the viewer
CLEAR_OF_IT = 106.0  # how far right of its seat the disk is wholly out of the drive
POPPED = 26.0        # how far the drive pushes it out
PRESSED = ("up", "down", "left", "right", "SPACE")


def disk_pose(f):
    """The disk at frame f: in the drive; pushed out, pulled clear, lifted away; then the other way about."""
    pop, popped, pull, clear, gone = L.DISK_OUT
    seen, hung, slide, seated = L.DISK_IN
    if f < pull:
        return Pose(x=POPPED * back_out(phase(f, pop, popped), 1.2))
    if f < seen:
        away = phase(f, clear, gone)
        if away >= 1:
            return Pose(scale=HIDDEN)
        return Pose(x=POPPED + (CLEAR_OF_IT - POPPED) * smooth(phase(f, pull, clear)), z=26.0 * ease_in(away), scale=max(HIDDEN, 1 - ease_in(away)))
    if f < slide:
        return Pose(x=CLEAR_OF_IT, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, seen, hung), 1.4))
    return Pose(x=CLEAR_OF_IT * (1 - smooth(phase(f, slide, seated))))


def timeline(f):
    """The clip at frame f: the disk, the buttons, the slider, the lights and the keys."""
    f %= L.LENGTH
    along = lambda way, k: Pose(x=way.x * k, y=way.y * k, z=way.z * k)  # noqa: E731
    lit = lambda shown: Pose() if shown else Pose(scale=HIDDEN)  # noqa: E731
    down = {name: held(f, L.STEER[name]) for name in L.STEER}
    down["SPACE"] = max([tap(f, at) for at in (L.START,) + L.FIRE if at < L.HOLD[0]] + [held(f, (L.HOLD,))])
    reading = any(a <= f < b for a, b in L.READING) and (f // 3) % 5 != 3
    fast = smooth(phase(f, *L.RATE_UP)) * (1 - smooth(phase(f, *L.RATE_DOWN)))
    return {"disk": disk_pose(f), "eject": Pose(x=-1.4 * tap(f, L.EJECT_AT, 4)), "reset": along(computer.FACE_IN, 1.2 * tap(f, L.RESET_AT, 3)),
            "rate": Pose(x=L.RATE["travel"] * fast), "power_light": lit(True), "r800_light": lit(not L.DARK <= f < L.PICTURE), "fdd_light": lit(reading),
            **{name: along(computer.PRESS, k) for name, k in down.items()}}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    atlas = load("msxturbor_print.png")
    m = materials(dict(print="#FFFFFF", gloss="#FFFFFF", video="#FFFFFF"), dict(print=0.6, gloss=0.3, video=0.6),
                  dict(print=atlas, gloss=atlas, video=load("msxturbor_screen.png")))
    mat = m["print"]

    static, moving = computer.keys(mat, PRESSED)
    machine = computer.computer(mat, m["gloss"]) + static
    apart = dict(moving, eject=computer.eject(mat), reset=computer.reset(mat), rate=computer.slider(mat))
    for part in machine + list(apart.values()):
        part.data.transform(computer.FEET)
    screen, glass = computer.display(mat, m["video"])
    lift = Vector((0.0, 0.0, L.FEET))
    lights = {name + "_light": (lit, at + lift) for name, (lit, at) in ((name, computer.light(name, mat)) for name in ("power", "r800", "fdd"))}
    floppy = computer.disk(mat)
    solids = machine + screen + list(apart.values())
    shade(solids, solids, reach=70.0, strength=0.75, ground=0.0)
    shade([glass, floppy] + [part for part, _ in lights.values()], [], strength=0.0)

    parts = {name: (part, Vector()) for name, part in apart.items()}
    parts.update(disk=(floppy, Vector(L.SEAT) + lift), **lights)
    finish("msxturbor", join(machine + screen + [glass], "msxturbor"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "MSX turbo R", shaded=True)


if __name__ == "__main__":
    main()
