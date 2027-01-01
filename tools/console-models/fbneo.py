"""The console theme's FinalBurn Neo card (godot/themes/console/models/systems/fbneo.glb): SNK's red Neo Geo MVS upright, the "Big Red", with four games in it, the
cabinet most people know the emulator's best loved games by.

fbneo_layout.py has the cabinet's measurements and the clip's timing, fbneo_print.py draws the printing, classic_upright.py and big_blue.py have what uprights with sides
of board share and arcade_kit.py and its two companions what every arcade cabinet does. Two red sides in a black T-moulding stand with everything else let in between
them: the lit sign with its four title cards, the speakers' board under it, the glass with its black border, the control panel over its rounded front and the plate for the
headphones and the memory card, the red front with its coin door, and the black shell over the top and down the back.

The tube is the material `video`: while the card is focused the launcher plays videos/fbneo.mp4 there, drawn by fbneo_video.py, starting it again each time the clip
loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the 1P stick, three of its buttons,
1P START and the coin. The `focused` clip (12 s, looping): a coin goes into the slot, START is pressed, and the man on the screen spins, dunks, takes the ball back and
throws with the stick and the buttons; then the board's own picture comes up, and the title.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/fbneo_print.py artifacts/made-up-games artifacts/console-paintings artifacts/fbneo
    blender -b --factory-startup --python tools/console-models/fbneo.py -- artifacts/fbneo godot/themes/console/models/systems/fbneo.glb
    python tools/console-models/fbneo_video.py artifacts/made-up-games artifacts/console-paintings godot/themes/console/videos/fbneo.mp4
"""

import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fbneo_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import alight, diced, dropped, smoothed  # noqa: E402
from card import finish  # noqa: E402
from classic_upright import Upright  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import box, join, material  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -27.0      # degrees about the vertical: the cabinet's right side comes towards the viewer
TILT_PITCH = 13.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.5, metal=0.45, gloss=0.35, lit=0.9, video=0.9)      # the lit parts catch no reflection of the launcher's sky
MOVING = dict(shoot=0, take=1, spin=2)         # the 1P buttons the clip presses, by their numbers: A, B and C
B = Upright(L)


def body(m):
    """The sides, the black shell between them over the top and down the back, the strip under the sign, and the steel corners at the front's feet."""
    shell = B.between(m, "shell", L.SHELL, "dark", 90.0)
    paint(shell, m["case"], B.view("back", lambda co: (-co.x, co.z)), lambda c, n, kind: n.y > 0.9 and c.z > 893.0)
    boards = B.sides(m)
    for part in boards:                                        # their tops, level with the black lid: a strip of red there would break up in the grid
        B.plain(part, m["case"], "mould", lambda c, n, kind: abs(n.x) < 0.9 and n.y < 0.3 and c.z > 1700.0)
    parts = boards + [shell, B.between(m, "foot", L.FOOT, "dark")]
    (y0, y1), z = L.GUARD["y"], L.GUARD["z"]
    for side in (-1, 1):
        parts.append(B.plain(box("guard", *sorted((side * (L.INNER - 1.0), side * (L.OUTER + 1.5))), y0, y1, 0.0, z, m["metal"]), m["metal"], "steel"))
    return parts


def front(m):
    """The red front between the sides and the coin door on it."""
    y = L.BOX["front"]
    face = diced(box("front", -L.INNER, L.INNER, y, y + 8.0, 4.0, L.BOX["high"], m["case"]), 75.0, "xz")
    B.plain(face, m["case"], "dark")
    paint(face, m["case"], B.view("front", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    return [face] + B.door(m, "front")


def controls(m):
    """What of the controls stays put: every washer, rim and cap but those the clip moves, 2P's stick and the plate under them."""
    flat = []
    for who in ("p1", "p2"):
        flat.append(B.rod("washer", (*L.STICKS[who], 0.0), L.STICKS["washer"], 3.0, m["gloss"], "rubber", n=24))
        for k, ((x, v), colour) in enumerate(zip(L.BUTTONS[who], L.COLOURED[who])):
            flat.append(B.rim(m, x, v, L.BUTTONS["rim"], colour + "rim"))
            if who == "p2" or k not in MOVING.values():
                flat.append(B.cap(m, x, v, L.BUTTONS["cap"], colour))
    for k, (x, v) in enumerate(L.BUTTONS["start"]):
        flat.append(B.rim(m, x, v, L.BUTTONS["rim"], "ivoryrim"))
        if k:
            flat.append(B.cap(m, x, v, L.BUTTONS["cap"], "ivory"))
    whole = join(flat, "controls")
    whole.data.transform(B.leant())
    lever = B.bat(m, "black")
    lever.data.transform(Matrix.Translation(B.leant(*L.STICKS["p2"], -L.STICKS["pivot"]).translation))
    return [whole, lever, B.sheet(m, "plate", L.PLATE, L.PLATE_HALF, region="plate", colour="red", thick=3.0, step=400.0)]


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and buttons the man on the screen answers."""
    across, towards = L.stick(f)
    taps = dict(shoot=[L.DUNK, L.SHOT], take=[L.STEAL], spin=[L.SPIN], start=[L.START])
    poses = {name: Pose(**B.press(4.0 * pressed(f, [(k, k + 4) for k in at]))) for name, at in taps.items()}
    return dict(poses, stick=Pose(roll=13.0 * across, pitch=12.0 * towards), coin=dropped(f, L.COIN_SHOWN, L.COIN_IN, -64.0, 0.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"fbneo_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    solids = body(m) + front(m) + [B.sheet(m, "under", L.UNDER, L.INNER, region="under"), B.glass(m, None, L.opening(), 44.0, "lit"), B.level(m, L.PANEL)] + controls(m)
    lights = [B.sheet(m, "sign", L.SIGN, L.INNER, "lit", "sign"), smoothed(B.tube_on(m, L.SURROUND))]
    shade(solids, solids + lights, reach=240.0, strength=0.5, rays=56, ground=0.0)
    parts = B.players(m, MOVING)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    whole = join(solids + lights, "fbneo")
    for name in ("lit", "video"):
        alight(whole, name, TILT_PITCH)
    finish("fbneo", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "FinalBurn Neo", shaded=True)


if __name__ == "__main__":
    main()
