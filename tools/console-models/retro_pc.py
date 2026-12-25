"""The console theme's DOS, Windows 3.x and Windows 9x system models (godot/themes/console/models/systems/dos.glb,
windows3x.glb, windows9x.glb): a PC of each one's era, its CRT monitor and its keyboard (and for Windows its mouse on
its pad), its screen a video.

Each card's set is its own layout's (dos_layout.py, windows3x_layout.py, windows9x_layout.py), measured from photographs
of real ones; what the sets share is retro_pc_layout.py's. The parts are built by:
- retro_pc_case.py and retro_pc_fronts.py: the case, its front's moulding, its bays and the drives in them;
- retro_pc_monitor.py: the monitor;
- retro_pc_desk.py: the keyboard, the mouse, its cord and its pad, the floppy and the CD;
- retro_pc_kit.py: the shapes they're all made of.
This script puts a set together, bakes how much of the sky each corner sees into its vertex colours (relief.shade(), as
the launcher draws no shadows) and keys its clip.

The printing is four textures drawn by retro_pc_print.py: `print` (the keyboard from above, the media), `front` (the
case's front), `monitor` (the monitor's) and the glass's still, with the swatches the plain parts take their colours
from.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the
launcher plays the theme's video for it there (godot/themes/console/videos/<set>.mp4, drawn by retro_pc_video.py),
starting it again each time the clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own
texture, the video's first frame.

A node tree (card.finish()): the root (the turn to the set's three-quarter view; then the model spec's fit) holding the
set and its moving parts: the media (waiting in their seats, shrunk to nothing), the eject button, the lights the clip
turns on (shrunk to nothing while they're off), the keys it presses, the mouse with its cord. The `focused` clip's
timing is the set's layout's, which its video follows frame for frame.

Four materials (print, front, monitor, video) and four textures, within the system model budget. Run from the repo root
(`<set>`: dos, windows3x or windows9x):

    python tools/console-models/retro_pc_print.py <set> artifacts/made-up-games artifacts/retro-pc
    python tools/console-models/retro_pc_video.py <set> artifacts/made-up-games godot/themes/console/videos/<set>.mp4
    blender -b --factory-startup --python tools/console-models/retro_pc.py -- artifacts/retro-pc <set> godot/themes/console/models/systems/<set>.glb
"""

import importlib
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retro_pc_layout as K  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_case import Case  # noqa: E402
from retro_pc_desk import Desk  # noqa: E402
from retro_pc_fronts import FRONTS  # noqa: E402
from retro_pc_kit import cylinder, print_front  # noqa: E402
from retro_pc_monitor import Monitor  # noqa: E402

ROUGHNESS = dict(print=0.6, front=0.6, monitor=0.6, video=0.25)


class Set:
    """The set being built: its layout, its atlases, its materials and its parts' builders."""

    def __init__(self, name, images):
        self.s = s = importlib.import_module(name + "_layout")
        self.name = name
        self.atlas = {kind: Atlas(K.ATLAS, regions, s.SWATCHES) for kind, regions in
                      (("print", s.PRINT_REGIONS), ("front", s.FRONT_REGIONS), ("monitor", s.MONITOR_REGIONS))}
        self.m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, {
            kind: bpy.data.images.load(os.path.join(images, f"{name}_{'screen' if kind == 'video' else kind}.png"))
            for kind in ROUGHNESS})
        self.front_uv = self.atlas["front"].uv("front", s.CASE["w"], s.CASE["h"])
        self.case = Case(s, self.tint("front"), self.atlas["front"].swatch, self.m["front"], self.front_uv,
                         self.atlas["front"].uv("back", s.CASE["w"], s.CASE["h"]))
        self.desk = Desk(s, self.tint("print"), self.m["print"], self.atlas["print"])
        front = s.MONITOR["front"]
        self.monitor = Monitor(s.MONITOR, self.tint("monitor"), self.m["monitor"], self.atlas["monitor"].uv(
            "monitor", front["w"], front["h"] + K.MONITOR_FOOT),
            self.atlas["monitor"].uv("label", *K.LABEL), self.m["video"])

    def tint(self, kind):
        return lambda obj, colour: coloured(obj, self.m[kind], self.atlas[kind], colour)

    def tray(self):
        """The CD-ROM drive's tray, its front's middle at its origin (it slides out along -y): its front panel, printed
        as the drive's face shows it, and the tray behind it, its top printed (front `tray_top`). Returns it, where it
        rests and the height of the tray's top over that."""
        t = self.s.TRAY
        a0, a1, b0, b1 = t["front"]
        face, tint, mat = self.s.FACE_Y - 1.0, self.tint("front"), self.m["front"]
        (x0, z1), (x1, z0) = self.case.at(a0 + 0.3, b0 + 0.3), self.case.at(a1 - 0.3, b1 - 0.3)
        panel = box("tray_front", x0, x1, face, face + 4.0, z0, z1, mat)
        bevel(panel, 0.7, segments=2)
        print_front(tint(panel, "drive"), mat, self.front_uv, self.case.x0, self.case.top)
        top = z0 + 1.6 + t["thickness"]
        slab = tint(box("tray", x0 + 3.0, x1 - 3.0, face + 3.0, face + t["depth"], z0 + 1.6, top, mat), "tray")
        uv = self.atlas["front"].uv("tray_top", x1 - x0 - 6.0, t["depth"] - 3.0)
        paint(slab, mat, lambda co: uv(co.x - x0 - 3.0, face + t["depth"] - co.y), lambda c, n, kind: n.z > 0.9)
        part = join([panel, slab], "tray")
        middle = Vector(((x0 + x1) / 2, face, (z0 + z1) / 2))
        part.data.transform(Matrix.Translation(-middle))
        return part, middle, top - middle.z

    def bead(self, name, size, colour, round_):
        """A light lit: a bead standing a little out of its socket, its middle at its origin."""
        w, h = size
        mat = self.m["front"]
        if round_:
            part = cylinder(name, 0.0, 0.0, w / 2, -1.2, 0.6, mat, 16, tip=w * 0.36)
            part.data.transform(Matrix.Diagonal((1.0, 1.0, h / w, 1.0)))
            if hasattr(self.s, "SLANT"):
                part.data.transform(Matrix.Rotation(-math.radians(self.s.SLANT), 4, "Y"))
        else:
            part = box(name, -w / 2, w / 2, -0.6, 0.6, -h / 2, h / 2, mat)
        return self.tint("front")(part, colour)

    def moving(self, keys):
        """The parts the clip moves: {name: (object, where it rests[, what it rides])}."""
        s, parts = self.s, {}
        if hasattr(s, "MOUSE"):
            rodent = join(self.desk.mouse() + [self.desk.mouse_cord()], "mouse")
            rodent.rotation_euler = (0.0, 0.0, math.radians(s.MOUSE["turn"]))
            parts["mouse"] = (rodent, Vector((*s.MOUSE["at"], K.PAD["thickness"])))
        for key, cap in keys.items():
            parts["key_" + key] = (cap, Vector())
        if hasattr(s, "disk"):
            x, z = self.case.at((s.SLOT[0] + s.SLOT[1]) / 2, (s.SLOT[2] + s.SLOT[3]) / 2)
            parts["disk"] = (join(self.desk.floppy(), "disk"), Vector((x, K.FLOPPY["size"][1] / 2 + 2.0, z)))
            a, b = s.DRIVE_A
            parts["eject"] = (self.case.block("eject", a + 78.5, b + 14.4, 13.0, 6.0, s.DRIVE_Y - 1.4, s.DRIVE_Y + 4.0,
                                              "drive", 0.8), Vector())
        if hasattr(s, "TRAY"):
            tray, rest, top = self.tray()
            parts["tray"] = (tray, rest)
            parts["cd"] = (self.desk.cd(), Vector((0.0, s.TRAY["well"], top + K.CD["thickness"] / 2 + 0.3)), "tray")
            a0, a1, b0, b1 = s.EJECT
            y = s.FACE_Y - 0.4
            parts["eject"] = (self.case.block("eject", a0, b0, a1 - a0, b1 - b0, y - 1.4, y + 3.0, "drive", 0.8),
                              Vector())
        for light, (a, b, out, size, colour, round_) in s.LIGHT_PARTS.items():
            x, z = self.case.at(a, b)
            parts[light] = (self.bead(light, size, colour, round_), Vector((x, -out, z)))
        return parts


# ---- The clip --------------------------------------------------------------------------------------------------------

def timeline_for(s, travel):
    """The set's clip: its layout's poses for its media and buttons, its lights on or off, its keys pressed."""
    def timeline(f):
        poses = {}
        if hasattr(s, "disk"):
            p = s.disk(f)
            poses["disk"] = Pose(x=p.get("x", 0.0), y=p.get("y", 0.0), z=p.get("z", 0.0), pitch=p.get("pitch", 0.0),
                                 scale=max(HIDDEN, p.get("scale", 1.0)))
        if hasattr(s, "eject"):
            poses["eject"] = Pose(y=-s.eject(f))
        if hasattr(s, "tray"):
            poses["tray"] = Pose(y=-s.tray(f))
        if hasattr(s, "cd"):
            p = s.cd(f)
            poses["cd"] = Pose(y=p.get("y", 0.0), z=p.get("z", 0.0), pitch=p.get("pitch", 0.0),
                               scale=max(HIDDEN, p.get("scale", 1.0)))
        for name in getattr(s, "LIGHTS", {}):
            poses[name] = Pose() if s.lit(name, f) else Pose(scale=HIDDEN)
        for name, presses in getattr(s, "PRESSES", {}).items():
            down = travel * K.pressed(f, presses)
            poses["key_" + name] = Pose(x=down.x, y=down.y, z=down.z)
        if hasattr(s, "mouse_offset"):                   # the mouse where the screen's pointer is, dipping as it clicks
            x, y = s.mouse_offset(f)
            click = K.pressed(f, s.CLICKS)
            poses["mouse"] = Pose(x=x, y=y, z=-1.0 * click, squash=0.04 * click)
        return poses
    return timeline


# ---- Main ------------------------------------------------------------------------------------------------------------

UNSHADED = ("disk", "cd", "a_light", "hdd_light", "cd_light")    # what the clip brings in or lights
FLUSH = ("badge", "rim", "led", "frame", "sticker", "claw", "mark", "oval", "round", "display", "lock", "pin",
         "label")
# What lies on a face: it would darken the hidden corners under it, and the shade would spread from there.


def bake(big, small, parts):
    """The shade: far-reaching on the case, the monitor and the desk's flats, so the monitor sits on the case and the
    case on the desk; close on the keyboard, whose keys stand near each other."""
    for obj, where, *holder in parts.values():
        obj.location = where + (parts[holder[0]][1] if holder else Vector())
    stands = [parts[name][0] for name in parts if name not in UNSHADED]
    glass = [o for o in big if o.name.startswith("glass")]
    everything = [o for o in big + small + stands if o.name.split(".")[0] not in FLUSH]
    shade([o for o in big if o not in glass], everything, reach=60.0, strength=0.72, rays=56, ground=0.0)
    keys = [o for o in stands if o.name.startswith("key_")]
    shade(small + keys, small + keys, reach=11.0, strength=0.62, rays=40)
    shade([o for o in stands if o not in keys], everything, reach=26.0, strength=0.6, rays=48,
          ground=K.PAD["thickness"])
    shade(glass, everything, reach=30.0, strength=0.45, rays=40)
    shade([parts[name][0] for name in parts if name in UNSHADED], [], strength=0.0)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, name, out = os.path.abspath(args[0]), args[1], os.path.abspath(args[2])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    built = Set(name, images)
    s = built.s
    bpy.context.scene.render.fps = s.FPS
    big = FRONTS[name](built.case, built.atlas["front"].uv) + built.case.cover() + built.monitor.build()
    small, keys, travel = built.desk.keyboard()
    big += built.desk.cables() + ([built.desk.pad()] if hasattr(s, "MOUSE") else [])
    parts = built.moving(keys)
    for obj in big + small + [p[0] for p in parts.values()]:
        smoothed(obj, 35.0)
    bake(big, small, parts)
    whole = join(big + small, name)
    finish(name, whole, parts, timeline_for(s, travel), s.LENGTH, s.YAW, s.PITCH, out, s.NAME, shaded=True)


if __name__ == "__main__":
    main()
