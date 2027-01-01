"""The console theme's Arcade card (godot/themes/console/models/systems/arcade.glb): Midway's Pac-Man upright of 1980, the cabinet people picture first, its
art and its game a made-up one's, Hive Hustle.

arcade_midway_layout.py has the cabinet's measurements and the clip's timing, arcade_midway_print.py draws the printing, classic_upright.py has what the
golden age's uprights share and arcade_kit.py and its two companions what every arcade cabinet does. Two curved sides stand with everything else let in
between them: the lit sign, the black board under it, the glass lying back over the screen, the control panel with its one stick, and the yellow front with
its coin door.

The tube is the material `video`: while the card is focused the launcher plays videos/arcade.mp4 there, drawn by arcade_midway_video.py, starting it again
each time the clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the stick, 1P START,
2P START and the coin. The `focused` clip (12 s, looping): a coin goes into the slot, START is pressed, and the bee on the screen follows the stick
through the honeycomb; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/arcade_midway_print.py artifacts/console-paintings artifacts/arcade
    blender -b --factory-startup --python tools/console-models/arcade_midway.py -- artifacts/arcade godot/themes/console/models/systems/arcade.glb
    python tools/console-models/arcade_midway_video.py godot/themes/console/videos/arcade.mp4
"""

import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcade_midway_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import alight, diced, dropped  # noqa: E402
from card import finish  # noqa: E402
from classic_upright import Upright  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import box, join, material, prism_x  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -29.0      # degrees about the vertical: the cabinet's right side comes towards the viewer
TILT_PITCH = 20.0     # degrees about the horizontal: seen from above, as a player does, for the screen that lies back
ROUGHNESS = dict(case=0.55, metal=0.45, gloss=0.4, lit=0.9, video=0.9)      # the lit parts catch no reflection of the launcher's sky
BUTTONS = dict(start="white")
B = Upright(L)


def body(m):
    """The sides and what's let in between them, from the top down: the lid, the sign's two rails, the black board under it, the back and the front."""
    (foot, zf), (top, zt) = L.SIGN
    (_, _), (y1, z1) = L.SURROUND
    crown = [(y, z - L.LID) for y, z, _ in L.SIDE[:L.MOULDED:-1]]
    lid = [(top + 4.0, zt + 2.0), (top + 4.0, crown[0][1])] + crown + [(crown[-1][0], crown[-1][1] - 12.0)]
    parts = B.sides(m, "body", 790.0) + crests(m) + [
        B.between(m, "lid", lid, "dark"),
        B.between(m, "over", [(top - 5.0, zt - 7.0), (top + 6.0, zt - 7.0), (top + 6.0, zt + 7.0), (top - 5.0, zt + 7.0)], "dark"),
        B.between(m, "under", [(foot - 6.0, zf - 12.0), (foot + 6.0, zf - 12.0), (foot + 6.0, zf + 7.0), (foot - 6.0, zf + 7.0)], "dark"),
        B.sheet(m, "board", ((y1, z1 - 2.0), (foot + 2.0, zf - 8.0)), L.INNER, colour="dark"),
        B.between(m, "back", [(L.BACK - 8.0, 4.0), (L.BACK, 4.0), (L.BACK, 1656.0), (L.BACK - 8.0, 1656.0)], "dark")]
    front, high = L.BOX["front"], L.BOX["high"]
    face = diced(box("front", -L.INNER, L.INNER, front, front + 8.0, 3.0, high, m["case"]), 75.0, "xz")
    B.plain(face, m["case"], "body")
    paint(face, m["case"], B.view("front", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    return parts + [face] + B.door(m, "front")


def crests(m):
    """The yellow of each side's inner face that stands over the lid."""
    crown = [(y, z - 1.0) for y, z, _ in L.SIDE[:L.MOULDED:-1]]
    band = crown + [(y, z - L.LID - 6.0) for y, z in reversed(crown)]
    return [B.plain(prism_x("crest", band, *sorted((side * (L.INNER - 1.0), side * (L.INNER + 4.0))), m["case"]), m["case"], "body") for side in (-1, 1)]


def panel(m):
    """The control panel, its front dropping over the top of the yellow board under it."""
    p = L.PANEL
    top = [(y, L.PANEL_Z + y * math.tan(L.SLOPE)) for y in (p["front"] + 4.0, p["back"])]
    return B.level(m, [(p["front"] + 2.0, p["foot"]), (p["front"], top[0][1] - 10.0)] + top + [(p["back"], 900.0), (p["back"], p["foot"])])


def timeline(f):
    """The clip at frame f: the coin, START, and the stick the bee on the screen answers."""
    across, towards = L.stick(f)
    return dict(stick=Pose(roll=14.0 * across, pitch=14.0 * towards), start=Pose(**B.press(3.5 * pressed(f, [(L.START, L.START + 3)]))),
                coin=dropped(f, L.COIN_SHOWN, L.COIN_IN, -64.0, 0.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"arcade_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    solids = body(m) + [B.glass(m, "surround"), panel(m), B.fixed(m, BUTTONS)]
    lights = [B.sheet(m, "sign", L.SIGN, L.INNER, "lit", "sign"), B.tube_on(m, L.SURROUND)]
    shade(solids, solids + lights, reach=240.0, strength=0.42, rays=56, ground=0.0)
    parts = B.moving(m, "red", BUTTONS)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    whole = join(solids + lights, "arcade")
    for name in ("lit", "video"):
        alight(whole, name, TILT_PITCH)
    finish("arcade", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "Arcade", shaded=True)


if __name__ == "__main__":
    main()
