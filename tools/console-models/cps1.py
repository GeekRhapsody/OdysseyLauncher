"""The console theme's CPS-1 card (godot/themes/console/models/systems/cps1.glb): Capcom USA's first "Big Blue" cabinet running the board, as it sold
Street Fighter II: Champion Edition.

cps1_layout.py has the cabinet's measurements and the clip's timing, cps1_print.py draws the printing, big_blue.py has what the two Big Blues share
and arcade_kit.py and its two companions what every arcade cabinet does. Two sides cut from board stand with everything else let in between them: the
sign, the speakers, the screen's surround, the leaning control panel on its apron, and under it the box with the coin door standing out of the front.

The tube is the material `video`: while the card is focused the launcher plays videos/cps1.mp4 there, drawn by cps1_video.py, starting it again each
time the clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the 1P stick,
three of its buttons, 1P START and the coin. The `focused` clip (12 s, looping): a coin goes into the slot, START is pressed, and the fight on the
screen follows the stick and the buttons; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/cps1_print.py artifacts/made-up-games artifacts/console-paintings artifacts/cps1
    blender -b --factory-startup --python tools/console-models/cps1.py -- artifacts/cps1 godot/themes/console/models/systems/cps1.glb
    python tools/console-models/cps1_video.py artifacts/made-up-games artifacts/console-paintings godot/themes/console/videos/cps1.mp4
"""

import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps1_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import alight, diced, dropped, smoothed  # noqa: E402
from big_blue import Cabinet  # noqa: E402
from big_blue_shape import BOARD, INNER  # noqa: E402
from card import finish  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import box, join, material, prism_x  # noqa: E402
from model3_layout import lean  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -30.0      # degrees about the vertical: the cabinet's right side comes towards the viewer
TILT_PITCH = 14.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.55, metal=0.45, gloss=0.35, lit=0.9, video=0.6)     # the lit parts catch no reflection of the launcher's sky
MOVING = dict(jab=0, fierce=2, kick=5)         # the 1P buttons the clip presses, by their numbers
B = Cabinet(L)


def body(m):
    """The sides, and what's let in between them from the top down: the strip over the sign, the speakers, and the back."""
    parts = B.board(m, "side", L.SIDE, L.MOULDED, region="side")
    (y, z) = L.SIGN[1]
    strip = prism_x("strip", [(y - 2.0, z), (y + 26.0, z), (y + 26.0, L.CAP), (y - 8.0, L.CAP)], -INNER, INNER, m["case"])
    parts.append(B.plain(strip, m["case"], "dark"))
    parts.append(B.sheet(m, "speakers", L.SPEAKERS, INNER, region="speakers"))
    yb, zb = L.BACK, L.SIDE[-1][1]
    back = [(yb - 12.0, 20.0), (yb, 20.0), (yb, zb - 8.0), (y + 40.0, L.CAP - 6.0), (y + 40.0, L.CAP - 20.0), (yb - 12.0, zb - 24.0)]
    parts.append(B.plain(diced(prism_x("back", back, -INNER, INNER, m["case"]), 90.0, "xz"), m["case"], "dark"))
    return parts


def coin_box(m):
    """The box standing out under the control panel: its two sides in their T-moulding, its front, and the wall it stands out of."""
    half, edge, front, back, high = (L.BOX[k] for k in ("half", "edge", "front", "back", "high"))
    parts = B.board(m, "box", [(edge, high, 0.0), (edge, 0.0, 4.0), (back, 0.0, 0.0), (back, high, 0.0)], 2, x=(half - BOARD, half))
    face = diced(box("front", BOARD - half, half - BOARD, front, front + 8.0, 4.0, high, m["case"]), 75.0, "xz")
    B.plain(face, m["case"], "body")
    paint(face, m["case"], B.view("front", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    wall = diced(box("wall", -INNER, INNER, back - 8.0, back, 4.0, high, m["case"]), 75.0, "xz")
    return parts + [face, B.plain(wall, m["case"], "body")] + B.door(m, "front")


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and buttons the fighter on the screen answers."""
    across, towards = L.stick(f)
    taps = {name: [(k, k + 3) for k in at] for name, at in (("jab", L.JABS), ("kick", L.KICKS), ("fierce", L.BLASTS), ("start", [L.START]))}
    poses = {name: Pose(**B.press(4.0 * pressed(f, spans))) for name, spans in taps.items()}
    return dict(poses, stick=Pose(roll=13.0 * across, pitch=12.0 * towards), coin=dropped(f, L.COIN_SHOWN, L.COIN_IN, -64.0, 0.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"cps1_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    solids = body(m) + [B.surround(m, "surround")] + B.panel(m) + coin_box(m) + B.controls(m, MOVING.values())
    lights = [B.sheet(m, "sign", L.SIGN, INNER, "lit", "sign"), smoothed(B.tube_at(m))]
    shade(solids, solids + lights, reach=260.0, strength=0.55, rays=56, ground=0.0)
    parts = B.players(m, MOVING)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    whole = join(solids + lights, "cps1")
    alight(whole, "lit", lean(L.SURROUND) + 12.0)
    finish("cps1", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "CPS-1", shaded=True)


if __name__ == "__main__":
    main()
