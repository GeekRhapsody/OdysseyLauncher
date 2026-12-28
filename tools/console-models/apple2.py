"""The console theme's Apple II system model (godot/themes/console/models/systems/apple2.glb): an Apple IIe, two Disk II
drives on its lid and a Monitor II on them, showing the banner an Enhanced IIe starts with.

Built in Blender from the real machines' measurements (apple2_layout.py has them, and the photographs they come from):
apple2_computer.py builds the computer and its keys, apple2_devices.py the drives, the monitor and the floppy.
relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by apple2_print.py, with the
glass's still.

The glass is the material `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/apple2.mp4, drawn by apple2_video.py), starting it again each time the clip loops (A6 Card
videos); otherwise, and where there's no decoder, it shows its own texture: the banner.

A node tree (card.finish()): a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the
viewer, the top tipped up; then the model spec's fit) holding the set; the set holding drive 1's flap, its lit IN USE light
and the floppy (both shrunk to nothing at rest), and the keys the clip presses.

The `focused` clip (16 s, looping; its timing is apple2_layout.py's, which the video follows) boots a game: drive 1's flap
lifts, the floppy appears showing its label, levels at the slot and slides in, and the flap comes down over it; Control, Open
Apple and Reset start it, IN USE lit while the title arrives a sector at a time; the space bar starts the game, the arrow
keys steer and the space bar fires; Control, Open Apple and Reset bring the banner back, and the floppy comes out.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/apple2_print.py artifacts/apple2
    blender -b --factory-startup --python tools/console-models/apple2.py -- artifacts/apple2 godot/themes/console/models/systems/apple2.glb
    python tools/console-models/apple2_video.py godot/themes/console/videos/apple2.mp4
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apple2_computer as computer  # noqa: E402
import apple2_devices as devices  # noqa: E402
import apple2_layout as L  # noqa: E402
from amiga import held, tap  # noqa: E402
from card import finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -17.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 31.0    # degrees about the horizontal: the top tips up towards the viewer

OUT = L.DISK["size"] + 34.0             # how far in front of its seat the floppy waits: wholly out of the drive
LIFT, TIP = 34.0, 38.0                  # it appears above the slot, tipped to show the viewer its label
REBOOT = ("control", "open_apple", "reset")
PRESSED = REBOOT + ("space", "left", "right")


def disk_pose(f):
    """The floppy: appears in front of drive 1 showing its label, levels at the slot and slides in; later slides back out, lifts and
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


def flap_pose(f):
    """Drive 1's flap: as its bottom edge comes up in front, its top slides back into the drive, until it lies level."""
    up = smooth(phase(f, *L.FLAP_UP)) - smooth(phase(f, *L.FLAP_SHUT)) + smooth(phase(f, *L.FLAP_AGAIN)) - smooth(phase(f, *L.FLAP_LAST))
    turn = 90.0 * up
    away = math.sin(math.radians(turn))
    return Pose(y=L.FLAP_IN * away, z=-L.FLAP_DOWN * min(1.0, 3.0 * up), pitch=-turn)


def timeline(f):
    """The clip at frame f: the flap, the floppy, IN USE while the disk is read, and the keys."""
    f %= L.LENGTH
    reading = any(f0 <= f < f1 for f0, f1 in L.READS)
    down = {name: held(f, L.STEER[name]) for name in L.STEER}
    down["space"] = max(tap(f, at) for at in (L.START,) + L.FIRE)
    for k, name in enumerate(REBOOT):                          # one after another, and let go together
        down[name] = held(f, [(at - 8 + 4 * k, at + 6) for at in (L.BOOT, L.RESET_AGAIN)])
    return {"flap": flap_pose(f), "floppy": disk_pose(f), "in_use": Pose() if reading else Pose(scale=HIDDEN),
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
                  {name: bpy.data.images.load(os.path.join(images, f"apple2_{image}.png"))
                   for name, image in (("print", "print"), ("video", "screen"))})
    mat = m["print"]

    static, moving = computer.keys(mat, PRESSED)
    screen, glass = devices.monitor(mat, m["video"])
    lid = L.HEIGHT + L.DRIVE["feet"]
    one, two = ((x, y, lid) for x, y in L.DRIVE["at"])
    case, wells = computer.case(mat)
    whole = case + static + placed(devices.drive(1, mat), one) + placed(devices.drive(2, mat), two)
    whole += placed(screen + [glass], (*L.MONITOR["at"], lid + L.DRIVE["size"][2]))[:-1]
    flap, hinge = devices.flap(1, mat)
    shut, where = devices.flap(2, mat)
    whole += placed([shut], Vector(two) + Vector(where))
    x, z, r = L.DRIVE["lamp"]
    floppy, light = devices.floppy(mat), devices.lamp("red", 1.12 * r, mat)
    flap.location = Vector(one) + Vector(hinge)
    solids = whole + list(moving.values()) + [flap]
    shade(solids, solids + wells, reach=70.0, strength=0.8, ground=0.0)
    shade(wells, solids + wells, reach=70.0, strength=0.4)     # darker, the gaps between the keys break into dots in the grid
    shade([glass, floppy, light], [], strength=0.0)

    parts = {name: (part, Vector()) for name, part in moving.items()}
    parts.update(flap=(flap, flap.location.copy()), floppy=(floppy, Vector(L.SEAT)),
                 in_use=(light, Vector(one) + Vector((x, L.DRIVE["panel"]["y"] - 0.05, z))))
    finish("apple2", join(whole + wells + [glass], "apple2"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Apple II", shaded=True)


if __name__ == "__main__":
    main()
