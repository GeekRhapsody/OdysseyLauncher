"""The console theme's Uzebox system model (godot/themes/console/models/systems/uzebox.glb): the Uzebox V1.2 kit's board,
its controller plugged in, set back at its left.

The Uzebox is open hardware with no case of its own, so its card is the board most Uzeboxes are: the kit's, built in Blender
from measurements off photographs of it (uzebox_layout.py), part by part (uzebox_parts.py), under its printing
(uzebox_print.py). The ports straddle its front edge, and the whole stands on their flanges and four rubber feet. The
controller is the kit's own, the Super Nintendo's shape (snes_pad.py, moved and turned by uzebox_layout.PAD_AT) in other
colours and unbranded, its cable to its plug in SNES P1. relief.shade bakes the sky each part sees into its vertex colours.

A node tree (card.finish()): the root holding the set; the set holding the SD card, POWER's and RESET's caps, the lamp lit
(shrunk to nothing until POWER), and the controller's cross, buttons and pills.

The `focused` clip (8 s, looping), plays a game from the SD card: the card slides out of its socket and back in; POWER, and
LED1 comes on; START, then the cross and the buttons are played; RESET; POWER again and the lamp goes out.

Three materials (case, pad, gloss) and two textures. Run from the repo root:

    python tools/console-models/uzebox_print.py artifacts/uzebox
    blender -b --factory-startup --python tools/console-models/uzebox.py -- artifacts/uzebox godot/themes/console/models/systems/uzebox.glb
"""

import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plugs  # noqa: E402
import snes_layout  # noqa: E402
import snes_pad  # noqa: E402
import uzebox_layout as L  # noqa: E402
import uzebox_parts as parts_of  # noqa: E402
from amiga import paint  # noqa: E402
from card import finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, phase, smooth  # noqa: E402
from mega_drive_cartridge import join, material  # noqa: E402
from relief import lathe, shade  # noqa: E402

TILT_YAW = -27.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 43.0    # degrees about the horizontal: the board tips up towards the viewer
ROUGHNESS = dict(case=0.55)


# ---- The controller's lead -----------------------------------------------------------------------------------------------

def plug(m):
    """The controller's plug in SNES P1. Returns its parts, where its cable leaves it and which way."""
    x0, x1 = L.PLUG["x"]
    high, r = L.PLUG["high"], L.PLUG["corner"]
    y0, y1 = L.PLUG["y"]
    at = Vector((L.PORTS["at"][0] + (x0 + x1) / 2, y0, L.PORTS["z"]))
    wide, deep = x1 - x0, y0 - y1
    nose = plugs.along("nose", [(-4.0, plugs.rect(34.6, 8.4, 3.6)), (0.3, plugs.rect(34.6, 8.4, 3.6))], None)
    shell = plugs.along("plug", [(0.0, plugs.rect(wide - 1.2, high - 1.2, r)), (0.6, plugs.rect(wide, high, r)), (deep - 2.6, plugs.rect(wide, high, r)),
                                 (deep - 0.8, plugs.rect(wide - 1.6, high - 1.6, r)), (deep, plugs.rect(wide - 5.0, high - 5.0, r))], None)
    b = L.PLUG["boot"]
    boot, end = plugs.ribbed("boot", deep - 0.5, [(1.8, b), (0.3, b), (0.5, b - 0.5), (0.3, b - 0.5), (1.6, b - 0.1), (0.3, b - 0.2), (0.5, b - 0.7),
                                                  (1.8, b - 0.3), (0.8, b - 1.2), (0.0, 2.6)], None)
    tone = lambda name: lambda o: snes_pad.tinted(o, m, name)  # noqa: E731
    out, end_at, way = plugs.place([(tone("plug"), nose), (tone("plug"), shell), (tone("plug"), boot)], end, m["pad"], at, (0, -1, 0))
    view = snes_pad.ATLAS.uv("plug", wide, deep)
    paint(out[1], m["pad"], lambda co: view(co.x - at.x + wide / 2, y0 - co.y), lambda c, n, kind: n.z > 0.9)
    return [smoothed(p, 40.0) for p in out], end_at, way


def controller(m):
    """The kit's controller on the table, and its lead. Returns what stays still and what moves, in the card's frame."""
    snes_layout.PAD_AT.update(L.PAD_AT)
    fixed, moving, start, way = snes_pad.controller(m)
    down = Vector((0.0, 0.0, L.TABLE))
    for part in fixed:
        part.data.transform(Matrix.Translation(down))
    start = start + down
    shell, end_at, back = plug(m)
    lead = [(x, y, z + L.TABLE) for x, y, z in L.LEAD]
    cable = snes_pad.cable(m, [start, start + way * 6.0] + [Vector(p) for p in lead] + [end_at + back * 7.0, end_at - back * 1.0])
    shade(shell + [cable], shell + [cable] + fixed, reach=12.0, strength=0.5, rays=40, ground=L.TABLE)
    return fixed + shell + [cable], {name: (part, at + down) for name, (part, at) in moving.items()}


# ---- The board's moving parts ---------------------------------------------------------------------------------------------

def moving_parts(m):
    """{name: (part, place)}: the card, the two switches' caps, the lamp lit."""
    out = {"sd_card": (parts_of.sd_card(m), Vector((*L.SD["at"], L.SD["low"])))}
    r, high, top = L.BUTTONS["cap"], L.BUTTONS["height"], L.BUTTONS["top"]
    for name in ("reset", "power"):
        cap = lathe(name, [(r, -0.8), (r, top - high - 0.25), (r - 0.25, top - high), (0.0, top - high)], m["case"], 18)
        out[name] = (smoothed(parts_of.tint(cap, m, "button"), 40.0), Vector((*L.BUTTONS[name], high)))
    lit = parts_of.lamp(m, "led", 0.1)
    view = parts_of.ATLAS.uv("lamp", 1.0, L.LED["height"] + 0.1)
    paint(lit, m["case"], lambda co: view(0.5, L.LED["height"] + 0.1 - co.z), lambda c, n, kind: True)
    out["lamp"] = (lit, Vector((*L.LED["at"], 0.0)))
    return out


# ---- The focused clip ------------------------------------------------------------------------------------------------------

OUT = 27.0                   # how far the SD card slides out: clear of its socket's arc


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def timeline(f):
    out = OUT * (smooth(phase(f, 6, 20)) - smooth(phase(f, 26, 40)))
    poses = {"sd_card": Pose(y=out), "power": Pose(z=-0.5 * max(tap(f, 50), tap(f, 214))), "reset": Pose(z=-0.5 * tap(f, 198)),
             "lamp": Pose() if 53 <= f < 217 else Pose(scale=HIDDEN)}
    poses.update(snes_pad.play(f, 66, 190))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    sheets = {name: bpy.data.images.load(os.path.join(images, f"uzebox_{name}.png")) for name in ("print", "pad")}
    m = {name: material(name, "#FFFFFF", r, sheets["print"]) for name, r in ROUGHNESS.items()}
    m.update({name: material(name, "#FFFFFF", r, sheets["pad"]) for name, r in snes_pad.ROUGHNESS.items()})

    slab, standing = parts_of.board(m), parts_of.standing(m)
    shade(slab[1:] + standing, slab + standing, reach=7.0, strength=0.6, rays=40)
    shade(slab[:1], [], strength=0.0)                        # its shadows are in its printing
    still, pad_moving = controller(m)
    parts = moving_parts(m)
    shade([part for part, _ in parts.values()], [], strength=0.0)
    parts.update(pad_moving)
    whole = join(slab + standing + still, "uzebox")
    finish("uzebox", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "Uzebox", shaded=True)


if __name__ == "__main__":
    main()
