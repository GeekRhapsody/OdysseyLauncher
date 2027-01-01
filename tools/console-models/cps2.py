"""The console theme's CPS-2 card (godot/themes/console/models/systems/cps2.glb): Capcom USA's Q-Sound "Big Blue" cabinet running the board, as on the
American flyer of its first game, Super Street Fighter II: The New Challengers.

cps2_layout.py has the cabinet's measurements and the clip's timing, cps2_print.py draws the printing, big_blue.py has what the two Big Blues share
and arcade_kit.py and its two companions what every arcade cabinet does. Two sides cut from board stand with everything else let in between them: the
two speakers, the screen's surround, the control panel on its apron, which stands out past them, and the front with its coin door. The sign has a box
of its own on a post over the top, and each side a red band with CAPCOM on it.

The tube is the material `video`: while the card is focused the launcher plays videos/cps2.mp4 there, drawn by cps2_video.py, starting it again each
time the clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the 1P stick,
its top three buttons, 1P START and the coin. The `focused` clip (12 s, looping): a coin goes into the slot, START is pressed, and the brawl on the
screen follows the stick and the buttons; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/cps2_print.py artifacts/made-up-games artifacts/console-paintings artifacts/cps2
    blender -b --factory-startup --python tools/console-models/cps2.py -- artifacts/cps2 godot/themes/console/models/systems/cps2.glb
    python tools/console-models/cps2_video.py artifacts/made-up-games artifacts/console-paintings godot/themes/console/videos/cps2.mp4
"""

import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps2_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import alight, diced, dropped, mesh, smoothed  # noqa: E402
from big_blue import Cabinet  # noqa: E402
from big_blue_shape import INNER, OUTER  # noqa: E402
from card import finish  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import box, join, material, prism_x  # noqa: E402
from model3_layout import lean  # noqa: E402
from relief import lathe, shade  # noqa: E402

TILT_YAW = -30.0      # degrees about the vertical: the cabinet's right side comes towards the viewer
TILT_PITCH = 14.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.55, metal=0.45, gloss=0.35, lit=0.9, video=0.6)     # the lit parts catch no reflection of the launcher's sky
MOVING = dict(attack=0, jump=1, special=2)     # the 1P buttons the clip presses, by their numbers
B = Cabinet(L)


def body(m):
    """The sides and what's let in between them: the speakers, the top, the back, the front with its coin door, and the plinth it all stands on."""
    parts = B.board(m, "side", L.SIDE, L.MOULDED, region="side")
    parts.append(B.sheet(m, "speakers", L.SPEAKERS, INNER, region="speakers"))
    (top, zt), (back, zb) = L.SIDE[0][:2], L.SIDE[-1][:2]
    roof = [(top + 8.0, zt - 12.0), (top + 8.0, zt - 4.0), (back - 4.0, zb - 4.0), (back - 4.0, 50.0), (L.BACK, 50.0), (L.BACK, zb - 16.0)]
    parts.append(B.plain(diced(prism_x("roof", roof, -INNER, INNER, m["case"]), 90.0, "xz"), m["case"], "dark"))
    front, high, foot = (L.BOX[k] for k in ("front", "high", "foot"))
    face = diced(box("front", -INNER, INNER, front, front + 8.0, foot, high, m["case"]), 75.0, "xz")
    B.plain(face, m["case"], "body")
    paint(face, m["case"], B.view("front", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    x, (y0, y1), z = L.PLINTH["x"], L.PLINTH["y"], L.PLINTH["z"]
    return parts + [face, B.plain(box("plinth", -x, x, y0, y1, 0.0, z, m["case"]), m["case"], "dark")] + B.door(m, "front")


def posts(m):
    """The black moulding down the apron's two front corners."""
    x, y, foot = L.APRON["posts"], L.APRON["plan"][0][1], L.APRON["foot"]
    return [B.plain(box("post", *sorted((side * (x - 15.0), side * (x + 4.0))), y - 3.0, y + 8.0, foot, L.PANEL_Z - 18.0, m["gloss"]), m["gloss"], "mould") for side in (-1, 1)]


def lightbox(m):
    """The sign's box over the top on its post, black in front and behind, its sides the cabinet's blue."""
    parts = B.board(m, "box", L.LIGHTBOX, 2)
    (y0, z1, _), (_, z0, _), (y1, *_), _ = L.LIGHTBOX
    shell = [(y0 + 24.0, z0 + 2.0), (y1 - 4.0, z0 + 2.0), (y1 - 4.0, z1 - 2.0), (y0 + 24.0, z1 - 2.0)]
    parts.append(B.plain(diced(prism_x("shell", shell, -INNER, INNER, m["case"]), 90.0, "x"), m["case"], "dark"))
    (foot, zs), (top, ze) = L.SIGN
    for name, corners in (("under", [(y0 + 4.0, z0 + 3.0), (y0 + 26.0, z0 + 3.0), (foot + 4.0, zs), (foot - 3.0, zs)]),
                          ("over", [(top - 3.0, ze), (top + 4.0, ze), (y0 + 26.0, z1 - 3.0), (y0 + 4.0, z1 - 3.0)])):
        parts.append(B.plain(prism_x(name, corners, -INNER, INNER, m["case"]), m["case"], "dark"))
    p = L.POST
    (z0, z1), r, flange = p["z"], p["r"], p["flange"]
    post = lathe("post", [(r, z0), (r, z0 + 14.0), (flange, z0 + 15.0), (flange, z0 + 23.0), (r, z0 + 24.0), (r, z1)], m["case"], 28)
    post.data.transform(Matrix.Translation((0.0, p["y"], 0.0)))
    return parts + [smoothed(B.plain(post, m["case"], "dark"), 30.0)]


def decals(m):
    """The red band across each side."""
    parts = []
    first, last = L.VIEWS["decal"][:2]
    for side in (-1, 1):
        x = side * (OUTER + 0.8)
        sheet = mesh("decal", [(x, y, z) for y, z in L.DECAL], [[0, 1, 2, 3] if side > 0 else [3, 2, 1, 0]], [m["case"]])
        diced(sheet, 75.0, "y")
        paint(sheet, m["case"], B.view("decal", lambda co: (co.y if side > 0 else first + last - co.y, co.z)), lambda c, n, kind: True)
        parts.append(sheet)
    return parts


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and buttons the brawler on the screen answers."""
    across, towards = L.stick(f)
    taps = {name: [(k, k + 3) for k in at] for name, at in (("attack", L.ATTACKS), ("jump", L.JUMPS), ("special", L.SPECIALS), ("start", [L.START]))}
    poses = {name: Pose(**B.press(4.0 * pressed(f, spans))) for name, spans in taps.items()}
    return dict(poses, stick=Pose(roll=13.0 * across, pitch=12.0 * towards), coin=dropped(f, L.COIN_SHOWN, L.COIN_IN, -64.0, 0.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"cps2_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    art = decals(m)
    solids = body(m) + lightbox(m) + [B.surround(m, "surround")] + B.panel(m) + posts(m) + B.controls(m, MOVING.values())
    lights = [B.sheet(m, "sign", L.SIGN, INNER, "lit", "sign"), smoothed(B.tube_at(m))]
    shade(solids + art, solids + lights, reach=260.0, strength=0.55, rays=56, ground=0.0)
    parts = B.players(m, MOVING)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    whole = join(solids + art + lights, "cps2")
    alight(whole, "lit", lean(L.SURROUND) + 12.0)
    finish("cps2", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "CPS-2", shaded=True)


if __name__ == "__main__":
    main()
