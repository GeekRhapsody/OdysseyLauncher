"""The console theme's MAME card (godot/themes/console/models/systems/mame.glb): Nintendo's Donkey Kong upright of 1981, as unlike the Arcade card's yellow
cabinet as the golden age has, its art and its game a made-up one's, Museum Mayhem.

mame_layout.py has the cabinet's measurements and the clip's timing, mame_print.py draws the printing, classic_upright.py has what the golden age's uprights
share and arcade_kit.py and its two companions what every arcade cabinet does. Two sky blue sides in a white T-moulding stand on a black plinth with
everything else let in between them: the lit sign, the glass with its striped border and the opening in it, the screen lying back deep inside, the control
panel with its stick and three buttons over the blue apron with the speaker in it, and the front with its coin door.

The tube is the material `video`: while the card is focused the launcher plays videos/mame.mp4 there, drawn by mame_video.py, starting it again each time the
clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the stick, JUMP, the two
START buttons and the coin. The `focused` clip (12 s, looping): a coin goes into the slot, 1 PLAYER is pressed, and the watchman on the screen runs, climbs
and jumps with the stick and the button; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/mame_print.py artifacts/made-up-games artifacts/console-paintings artifacts/mame
    blender -b --factory-startup --python tools/console-models/mame.py -- artifacts/mame godot/themes/console/models/systems/mame.glb
    python tools/console-models/mame_video.py godot/themes/console/videos/mame.mp4
"""

import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mame_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import alight, diced, dropped  # noqa: E402
from card import finish  # noqa: E402
from classic_upright import Upright  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import box, join, material  # noqa: E402
from model3_layout import up  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -25.0      # degrees about the vertical: the cabinet's right side comes towards the viewer, but not so far that the screen hides in its hollow
TILT_PITCH = 15.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.55, metal=0.45, gloss=0.4, lit=0.9, video=0.9)      # the lit parts catch no reflection of the launcher's sky
BUTTONS = dict(start="blue", jump="orange")
B = Upright(L)


def body(m):
    """The sides and what's let in between them, from the top down: the lid, the sign's rails, the black board round the tube, the back, the front, the plinth."""
    (foot, zf), (top, zt) = L.SIGN
    low, high = L.SURROUND
    parts = B.sides(m) + crests(m) + [
        B.between(m, "lid", [(top + 2.0, zt - 2.0), (top + 12.0, 1692.0), (L.BACK, 1692.0), (L.BACK, 1680.0), (top + 16.0, 1680.0), (top + 12.0, zt - 2.0)], "dark"),
        B.between(m, "over", [(top - 5.0, zt - 5.0), (top + 4.0, zt - 5.0), (top + 12.0, 1692.0), (top + 1.0, 1690.0)], "dark"),
        B.between(m, "under", [(high[0] - 4.0, high[1] - 3.0), (high[0] + 6.0, high[1] - 3.0), (foot + 8.0, zf + 5.0), (foot - 5.0, zf + 5.0)], "dark"),
        B.sheet(m, "mask", (up(L.TUBE, -52.0, -2.0), up(L.TUBE, 480.0, -2.0)), L.INNER, colour="inside"),
        B.between(m, "back", [(L.BACK - 8.0, 92.0), (L.BACK, 92.0), (L.BACK, 1690.0), (L.BACK - 8.0, 1690.0)], "dark")]
    front, rise, sill = (L.BOX[k] for k in ("front", "high", "foot"))
    face = diced(box("front", -L.INNER, L.INNER, front, front + 8.0, sill, rise, m["case"]), 75.0, "xz")
    B.plain(face, m["case"], "front")
    paint(face, m["case"], B.view("front", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    x, (y0, y1), z = L.PLINTH["x"], L.PLINTH["y"], L.PLINTH["z"]
    return parts + [face, B.plain(box("plinth", -x, x, y0, y1, 0.0, z, m["case"]), m["case"], "dark")] + B.door(m, "front")


def crests(m):
    """The dark top edge of each side, flush with the lid: a strip of blue there would break up in the grid."""
    return [B.plain(box("crest", *sorted((side * L.INNER, side * (L.OUTER - 1.5))), L.SIGN[1][0] + 40.0, L.BACK, 1690.0, 1701.0, m["case"]), m["case"], "dark") for side in (-1, 1)]


def apron(m):
    """The blue board under the control panel's front, which stands out over the coin door, with the T-moulding along its top."""
    front, (z0, z1), mould = L.APRON["front"], L.APRON["z"], L.APRON["mould"]
    board = B.between(m, "apron", [(front, z0), (L.BOX["front"] + 4.0, z0), (L.BOX["front"] + 4.0, z1), (front, z1)], "inside")
    paint(board, m["case"], B.view("apron", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    return [board, B.between(m, "strip", [(front - 3.0, z1), (front + 12.0, z1), (front + 12.0, mould - 1.0), (front - 1.0, mould - 1.0)], "mould")]


def panel(m):
    p = L.PANEL
    top = [(y, L.PANEL_Z + y * math.tan(L.SLOPE)) for y in (p["front"] + 3.0, p["back"])]
    return B.level(m, [(p["front"] + 3.0, p["foot"])] + top + [(p["back"], p["foot"])])


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and JUMP, which the watchman on the screen answers."""
    across, towards = L.stick(f)
    taps = dict(start=[(L.START, L.START + 3)], jump=[(at, at + 5) for at, _ in L.JUMPS])
    return dict({name: Pose(**B.press(4.0 * pressed(f, spans))) for name, spans in taps.items()}, stick=Pose(roll=14.0 * across, pitch=14.0 * towards),
                coin=dropped(f, L.COIN_SHOWN, L.COIN_IN, -64.0, 0.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"mame_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    solids = body(m) + apron(m) + [B.glass(m, "surround", L.opening()), B.sheet(m, "card", L.CARD, L.INNER, region="card"), panel(m), B.fixed(m, BUTTONS)]
    lights = [B.sheet(m, "sign", L.SIGN, L.INNER, "lit", "sign"), B.tube_on(m, L.TUBE)]
    shade(solids, solids + lights, reach=240.0, strength=0.45, rays=56, ground=0.0)
    parts = B.moving(m, "black", BUTTONS)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    whole = join(solids + lights, "mame")
    for name in ("lit", "video"):
        alight(whole, name, TILT_PITCH)
    finish("mame", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "MAME", shaded=True)


if __name__ == "__main__":
    main()
