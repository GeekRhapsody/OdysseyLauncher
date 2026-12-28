"""The console theme's MSX system model (godot/themes/console/models/systems/msx1.glb): a Philips VG-8020 in front of the
monitor Philips sold with it, its VS 0080, showing MSX BASIC.

Built in Blender from the real machines' measurements (msx_layout.py has them, and the photographs they come from):
msx_computer.py builds the computer, its keys, its lid and the cartridge, msx_monitor.py the monitor. relief.shade() bakes how
much of the sky each corner sees. The printing is one texture drawn by msx_print.py, with the glass's still.

The glass is the material `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/msx1.mp4, drawn by msx_video.py), starting it again each time the clip loops (A6 Card videos);
otherwise, and where there's no decoder, it shows its own texture: MSX BASIC.

A node tree (card.finish()): a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the switch's end towards the
viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the lid (its origin on its pin), the
cartridge (waiting in its slot, shrunk to nothing), the power switch's rocker, the lit POWER and CAPS lights, and the keys the
clip presses.

The `focused` clip (17 s, looping; its timing is msx_layout.py's, which the video follows) plays a cartridge: the switch goes off
and POWER with it, the lid lifts, the cartridge goes down into the front slot and the lid comes to rest against it; the switch
goes on; the space bar starts the game, the cursor keys steer the ship and the space bar fires. Then the switch goes off, the
cartridge is taken out, the lid shuts, and the switch goes on again, to BASIC, where CAPS goes on and off.

Three materials (print, gloss, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/msx_print.py artifacts/msx
    blender -b --factory-startup --python tools/console-models/msx.py -- artifacts/msx godot/themes/console/models/systems/msx1.glb
    python tools/console-models/msx_video.py godot/themes/console/videos/msx1.mp4
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import msx_computer as computer  # noqa: E402
import msx_layout as L  # noqa: E402
import msx_monitor as monitor  # noqa: E402
from amiga import held, tap  # noqa: E402
from card import finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth, wobble  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -18.0     # degrees about the vertical: the right end (the power switch) comes towards the viewer
TILT_PITCH = 32.0    # degrees about the horizontal: the top tips up towards the viewer
HANG = 78.0          # how far over its slot the cartridge appears
ROCK = 6.0           # how far the power switch rocks, each way
PRESSED = ("up", "down", "left", "right", "space", "caps")


def on(f):
    """How far on the power switch is at frame f."""
    going = lambda a, b: smooth(phase(f, a, a + 4)) if f < b else 0.0  # noqa: E731
    return 1 - smooth(phase(f, L.OFF, L.OFF + 4)) + going(L.ON, L.LENGTH) - going(L.GAME_OFF, L.LENGTH) + going(L.AGAIN, L.LENGTH + 1)


def lid_turn(f):
    """How far the lid is turned at frame f: lifted, then down against the cartridge, lifted off it, and shut."""
    if f < L.LID_ON[0]:
        return L.OPEN * back_out(phase(f, *L.LID_UP), 1.1)
    if f < L.LID_BACK[0]:
        return L.OPEN + (L.LEANING - L.OPEN) * smooth(phase(f, *L.LID_ON))
    if f < L.LID_DOWN[0]:
        return L.LEANING + (L.OPEN - L.LEANING) * smooth(phase(f, *L.LID_BACK))
    return L.OPEN * (1 - ease_in(phase(f, *L.LID_DOWN))) - abs(wobble(f, L.LID_DOWN[1], 2.0, period=8.0, decay=3.0))


def cartridge_pose(f):
    a, b, c, d = L.CART_IN
    o0, o1, o2 = L.CART_OUT
    if f < a or f >= o2:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < c:
        return Pose(z=HANG + 2.0 * math.sin(math.pi * phase(f, b, c)), scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b), 1.4))
    if f < o0:
        return Pose(z=HANG * (1 - smooth(phase(f, c, d))))
    gone = phase(f, o1, o2)
    return Pose(z=HANG * smooth(phase(f, o0, o1)) + 8.0 * ease_out(gone), scale=max(HIDDEN, 1 - ease_in(gone)))


def timeline(f):
    """The clip at frame f: the lid, the cartridge, the switch, the lights and the keys."""
    f %= L.LENGTH
    down = {name: held(f, L.STEER[name]) for name in L.STEER}
    down["space"] = max(tap(f, at) for at in (L.START,) + L.FIRE)
    down["caps"] = max(tap(f, at) for at in L.CAPS)
    lit = lambda shown: Pose() if shown else Pose(scale=HIDDEN)  # noqa: E731
    return {"lid": Pose(pitch=lid_turn(f)), "cartridge": cartridge_pose(f), "rocker": Pose(spin=ROCK * (2 * on(f) - 1)),
            "power_light": lit(on(f) > 0.5), "caps_light": lit(L.CAPS[0] + 3 <= f < L.CAPS[1] + 3),
            **{name: Pose(x=computer.PRESS.x * t, y=computer.PRESS.y * t, z=computer.PRESS.z * t) for name, t in down.items()}}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    printing = load("msx_print.png")
    m = materials(dict(print="#FFFFFF", gloss="#FFFFFF", video="#FFFFFF"), dict(print=0.6, gloss=0.25, video=0.6),
                  dict(print=printing, gloss=printing, video=load("msx_screen.png")))
    mat = m["print"]

    static, moving = computer.keys(mat, PRESSED)
    screen, glass = monitor.monitor(mat, m["video"])
    for part in screen + [glass]:
        part.data.transform(Matrix.Translation((*L.AT, 0.0)))
    whole = computer.case(mat) + static + screen
    cover, pin = computer.lid(m["gloss"])
    cart, (rocker, rocker_at) = computer.cartridge(mat), computer.rocker(mat)
    lights = {name + "_light": computer.light(name, colour, mat) for name, colour in (("power", "lit_red"), ("caps", "lit_green"))}
    cover.location, rocker.location = pin, rocker_at
    solids = whole + list(moving.values()) + [cover, rocker]
    shade(solids, solids, reach=70.0, strength=0.8, ground=0.0)
    shade([glass, cart] + [part for part, _ in lights.values()], [], strength=0.0)

    parts = {name: (part, Vector()) for name, part in moving.items()}
    parts.update(lid=(cover, pin), cartridge=(cart, Vector(L.SEAT)), rocker=(rocker, rocker_at), **lights)
    finish("msx", join(whole + [glass], "msx"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "MSX", shaded=True)


if __name__ == "__main__":
    main()
