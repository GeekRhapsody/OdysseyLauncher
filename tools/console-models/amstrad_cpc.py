"""The console theme's Amstrad CPC system model (godot/themes/console/models/systems/amstradcpc.glb): a CPC 464 in front of its
CTM644 colour monitor, showing BASIC's boot screen.

Built in Blender from the real machines' measurements (amstrad_cpc_layout.py has them, and the photographs they come from):
amstrad_cpc_computer.py builds the computer, its keys, the datacorder's door and the cassette, amstrad_cpc_monitor.py the monitor
and its two leads. relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by
amstrad_cpc_print.py, with the glass's still.

The glass is the material `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/amstradcpc.mp4, drawn by amstrad_cpc_video.py), starting it again each time the clip loops (A6 Card
videos); otherwise, and where there's no decoder, it shows its own texture, the boot screen.

A node tree (card.finish()): a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the datacorder's end towards the
viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the datacorder's door (its origin on its
hinge, lying on the deck's slope), its PLAY and STOP/EJECT keys and the keyboard's keys the clip presses. The door holds the
cassette (waiting in it, shrunk to nothing), which holds its two hubs.

The `focused` clip (9 s, looping; its timing is amstrad_cpc_layout.py's, which the video follows) loads a game from tape:
STOP/EJECT lets the door up, a cassette appears in front of it showing its label, turns level and slides into it, and the door
shuts. RUN" and ENTER are typed; PLAY goes down and stays down, ENTER is pressed, and the hubs turn while the screen loads the
game. STOP/EJECT again: PLAY comes up, the door opens, the cassette slides out and is gone, the door shuts, and the computer
resets to its boot screen.

Three materials (print, gloss, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/amstrad_cpc_print.py artifacts/cpc
    blender -b --factory-startup --python tools/console-models/amstrad_cpc.py -- artifacts/cpc godot/themes/console/models/systems/amstradcpc.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import amstrad_cpc_computer as computer  # noqa: E402
import amstrad_cpc_layout as L  # noqa: E402
import amstrad_cpc_monitor as monitor  # noqa: E402
from amiga import held, tap  # noqa: E402
from card import finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -16.0     # degrees about the vertical: the right end (the datacorder) comes towards the viewer
TILT_PITCH = 33.0    # degrees about the horizontal: the top tips up towards the viewer
OUT = 94.0           # how far in front of its seat in the door the cassette appears, along the door,
FACING = 74.0        # and how far it's turned up there, for its label to face the viewer
TURNS = 4            # of the hubs, while the game loads
TYPED = ("r", "u", "n", "d2")                                # RUN", its quote with SHIFT
PRESSED = TYPED + ("lshift", "enter", "play", "eject")


def door_turn(f):
    """How far the door is open at frame f: let up twice, shut twice, each time with a small bounce."""
    first, second = L.EJECT
    shuts = (L.DOOR_SHUT, L.DOOR_AGAIN[1])
    up = (back_out(phase(f, first + 3, first + 15), 1.2) * (1 - ease_in(phase(f, shuts[0] - 14, shuts[0])))
          + back_out(phase(f, second + 4, second + 16), 1.2) * (1 - ease_in(phase(f, *L.DOOR_AGAIN))))
    bounce = sum(2.0 * math.exp(-(f - at) / 3.0) * abs(math.sin(math.pi * (f - at) / 4.0)) for at in shuts if f >= at)
    return L.OPEN * up + bounce


def cassette_pose(f):
    """The cassette in the door: it appears showing its label, turns level and slides in; later it slides out, turns up and is gone."""
    a, b, c, d, e = L.TAPE_IN
    o0, o1, o2, o3 = L.TAPE_OUT
    if f < a or f >= o3:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < c:
        return Pose(y=-OUT, z=2.0 * math.sin(math.pi * phase(f, b, c)), pitch=FACING, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b), 1.4))
    if f < d:
        return Pose(y=-OUT, pitch=FACING * (1 - smooth(phase(f, c, d))))
    if f < o0:
        return Pose(y=-OUT * (1 - smooth(phase(f, d, e))))
    if f < o1:
        return Pose(y=-OUT * smooth(phase(f, o0, o1)))
    gone = phase(f, o2, o3)
    return Pose(y=-OUT, z=6.0 * ease_out(gone), pitch=FACING * smooth(phase(f, o1, o2)), scale=max(HIDDEN, 1 - ease_in(gone)))


def timeline(f):
    """The clip at frame f: the door, the cassette and its hubs, the datacorder's keys and the keyboard's."""
    f %= L.LENGTH
    first, second = L.EJECT
    down = {name: tap(f, L.RUN[name]) for name in TYPED}
    down.update(lshift=held(f, [(L.RUN["d2"] - 3, L.RUN["d2"] + 5)]), enter=max(tap(f, L.RUN["enter"]), tap(f, L.ENTER)))
    down = {name: t * L.PRESS for name, t in down.items()}
    travel = L.PIANO_KEY["press"]
    down["play"] = travel * smooth(phase(f, L.PLAY, L.PLAY + 3)) * (1 - smooth(phase(f, second + 2, second + 6)))
    down["eject"] = travel * max(tap(f, first), tap(f, second))
    turn = Pose(spin=360.0 * TURNS * smooth(phase(f, L.ENTER + 4, second - 2)))
    return {"door": Pose(pitch=-door_turn(f)), "cassette": cassette_pose(f), "hub_l": turn, "hub_r": turn,
            **{name: Pose(y=-computer.UP.y * d, z=-computer.UP.z * d) for name, d in down.items()}}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    printing = load("cpc_print.png")
    m = materials(dict(print="#FFFFFF", gloss="#FFFFFF", video="#FFFFFF"), dict(print=0.55, gloss=0.2, video=0.5),
                  dict(print=printing, gloss=printing, video=load("cpc_screen.png")))
    mat = m["print"]

    static, moving = computer.keys(mat, PRESSED)
    screen, glass = monitor.monitor(mat, m["video"])
    for part in screen + [glass]:
        part.data.transform(Matrix.Translation((*L.AT, 0.0)))
    whole = computer.case(mat) + static + screen + [monitor.leads(mat)]
    lid, (tape, seat, hubs), light = computer.door(mat, m["gloss"]), computer.cassette(mat), computer.on_light(mat)
    lid.location, lid.rotation_mode = computer.DECK @ computer.HINGE, "QUATERNION"
    lid.rotation_quaternion = Quaternion((1, 0, 0), L.SLOPE)
    solids = whole + list(moving.values()) + [lid]
    shade(solids, solids, reach=70.0, strength=0.8, ground=0.0)
    shade([glass, tape, light] + [hub for hub, _ in hubs.values()], [], strength=0.0)

    parts = {name: (part, Vector()) for name, part in moving.items()}
    parts.update(door=(lid, lid.location.copy()), cassette=(tape, seat, "door"))
    parts.update({name: (hub, at, "cassette") for name, (hub, at) in hubs.items()})
    finish("amstradcpc", join(whole + [glass, light], "amstradcpc"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Amstrad CPC",
           shaded=True)


if __name__ == "__main__":
    main()
