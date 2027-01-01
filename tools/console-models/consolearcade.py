"""The console theme's Console Arcade Systems card (godot/themes/console/models/systems/consolearcade.glb): Nintendo's PlayChoice-10, the arcade cabinet that
plays a console's own games, with a made-up one on its lower screen and its menu on the upper.

consolearcade_layout.py has the cabinet's measurements and the clip's timing, consolearcade_print.py draws the printing, classic_upright.py has what the
golden age's uprights share and arcade_kit.py and its two companions what every arcade cabinet does. Two black sides in a white T-moulding, each with its silver
and red sticker, stand on a plinth with everything else let in between them: the lit sign, the two screens lying back in the dark with a shelf between them, the
ridge with the five small buttons that choose a game, the red control panel for two over the apron with its speakers, and the front with its two doors. The
light gun some had on a cable isn't on it.

The two tubes are the one material `video`: while the card is focused the launcher plays videos/consolearcade.mp4 there, drawn by consolearcade_video.py,
which has the two screens side by side, starting it again each time the clip loops (A6 Card videos); otherwise they show their own texture, the menu and the
game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, whose sticker the launcher's light falls on, then the model spec's fit) holding
the set, and in it player 1's stick, B and A, the four small buttons the clip presses, and the coin. The `focused` clip (12 s, looping): a coin goes into the slot, CHANNEL
SELECT moves down the menu, ENTER and START begin the game, and Sam bounces along with the stick and the buttons; then RESET brings the menu back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/consolearcade_print.py artifacts/console-paintings artifacts/consolearcade
    blender -b --factory-startup --python tools/console-models/consolearcade.py -- artifacts/consolearcade godot/themes/console/models/systems/consolearcade.glb
    python tools/console-models/consolearcade_video.py artifacts/console-paintings godot/themes/console/videos/consolearcade.mp4
"""

import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import consolearcade_layout as L  # noqa: E402
from amiga import curved, paint, solid  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import alight, bevelled, diced, dropped, smoothed  # noqa: E402
from big_blue_shape import rounded  # noqa: E402
from card import finish  # noqa: E402
from classic_upright import Upright  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import box, join, material  # noqa: E402
from model3_layout import up  # noqa: E402
from relief import lathe, shade  # noqa: E402

TILT_YAW = -25.0      # degrees about the vertical: the cabinet's right side comes towards the viewer, but not so far that the screens hide in their hollow
TILT_PITCH = 13.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.55, metal=0.45, gloss=0.4, lit=0.9, video=0.9)      # the lit parts catch no reflection of the launcher's sky
BUTTONS = dict(b="red", a="black")
KEYS = ("channel", "enter", "start", "reset")  # the small buttons the clip presses
B = Upright(L)


def body(m):
    """The sides and what's let in between them, from the top down: the lid, the sign's rails, the boards round the tubes and the shelf, the back, the front with
    its doors, the plinth."""
    (foot, zf), (top, zt) = L.SIGN
    parts = B.sides(m) + [
        B.between(m, "lid", [(top + 2.0, zt), (top + 6.0, 1842.0), (L.BACK, 1842.0), (L.BACK, 1828.0), (top + 20.0, 1828.0)], "dark"),
        B.between(m, "under", [(foot - 2.0, zf - 14.0), (foot + 14.0, zf - 14.0), (foot + 14.0, zf + 2.0), (foot - 2.0, zf + 2.0)], "dark"),
        B.between(m, "shelf", [(L.SHELF["y"][0], L.SHELF["z"][0]), (L.SHELF["y"][1], L.SHELF["z"][0]), (L.SHELF["y"][1], L.SHELF["z"][1]), (L.SHELF["y"][0], L.SHELF["z"][1])], "dark"),
        B.between(m, "back", [(L.BACK - 8.0, 120.0), (L.BACK, 120.0), (L.BACK, 1840.0), (L.BACK - 8.0, 1840.0)], "dark")]
    parts += [B.sheet(m, "board", slope, L.INNER, "lit", colour="inside") for slope in L.BOARDS.values()]
    front, rise, sill = (L.BOX[k] for k in ("front", "high", "foot"))
    face = diced(box("front", -L.INNER, L.INNER, front, front + 8.0, sill, rise, m["case"]), 75.0, "xz")
    B.plain(face, m["case"], "body")
    paint(face, m["case"], B.view("front", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    x, (y0, y1), z = L.PLINTH["x"], L.PLINTH["y"], L.PLINTH["z"]
    return parts + [face, B.plain(diced(box("plinth", -x, x, y0, y1, 0.0, z, m["case"]), 90.0, "xy"), m["case"], "dark")] + doors(m)


def doors(m):
    """The coin door and the cash door under it, each standing a little out of the front, with its lock."""
    parts, front, r = [], L.BOX["front"], L.DOOR["r"]
    for (x0, x1), (z0, z1) in L.DOORS:
        outline = rounded([(x0, z0, r), (x1, z0, r), (x1, z1, r), (x0, z1, r)])
        door = bevelled(solid("door", [[(x, y, z) for x, z in outline] for y in (front + 4.0, front - L.DOOR["out"])], m["case"]), 2.5)
        B.plain(door, m["case"], "dark")
        paint(door, m["case"], B.view("front", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
        parts.append(smoothed(door, 30.0))
    face = Matrix.Rotation(math.radians(90.0), 4, "X")
    return parts + [B.rod("lock", (x, front - L.DOOR["out"], z), 9.0, 7.0, m["metal"], "steel", face) for x, z in L.LOCKS]


def controls(m):
    """The apron with its speakers, the red panel, the ridge behind it with its instructions, and what's on them that stays put: player 2's stick and buttons,
    and GAME SELECT."""
    front, (z0, z1), p = L.APRON["front"], L.APRON["z"], L.PANEL
    board = B.between(m, "apron", [(front, z0), (L.BOX["front"] + 4.0, z0), (L.BOX["front"] + 4.0, z1), (front, z1)], "dark")
    paint(board, m["case"], B.view("apron", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    top = [(y, L.PANEL_Z + y * math.tan(L.SLOPE)) for y in (p["front"], p["back"])]
    level = B.level(m, [(p["front"], p["foot"])] + top + [(p["back"], p["foot"])])
    ridge = B.between(m, "ridge", L.RIDGE, "dark")
    for region, slope in (("notes", L.NOTES), ("keys", L.KEYS)):
        (y0, h0), (y1, h1) = slope
        long = math.dist(*slope)
        paint(ridge, m["case"], B.view(region, lambda co, y0=y0, h0=h0, y1=y1, h1=h1, long=long: (co.x, ((co.y - y0) * (y1 - y0) + (co.z - h0) * (h1 - h0)) / long)),
              lambda c, n, kind, y0=y0, y1=y1: y0 < c.y < y1 and n.y < -0.3 and n.z > 0.1)
    flat = [B.fixed(m, BUTTONS), B.rod("washer", (*L.STICKS["p2"], 0.0), L.STICKS["washer"], 3.0, m["gloss"], "rubber", n=24)]
    flat[1].data.transform(B.leant())
    lever = B.stick(m, "black")
    lever.data.transform(Matrix.Translation(B.leant(*L.STICKS["p2"], -L.STICKS["pivot"]).translation) @ Matrix.Rotation(L.SLOPE, 4, "X"))
    for name, colour in BUTTONS.items():
        cap = B.cap(m, *L.BUTTONS[name][1], L.BUTTONS["cap"], colour)
        cap.data.transform(B.leant())
        flat.append(cap)
    still = small_key(m)
    still.data.transform(Matrix.Translation(key_place("game")))
    return [board, level, ridge, lever, still] + flat


def small_key(m):
    """One of the ridge's small red buttons, its foot at the origin, standing out of its slope."""
    (y0, z0), (y1, z1) = L.KEYS
    key = lathe("key", [(L.KEY_R, -2.0), (L.KEY_R, 5.0), (L.KEY_R - 2.0, 7.0), (0.0, 7.5)], m["gloss"], 14)
    key.data.transform(Matrix.Rotation(math.atan2(z1 - z0, y1 - y0), 4, "X"))
    return smoothed(B.plain(key, m["gloss"], "red"))


def key_place(name):
    return (L.KEY_AT[name], *up(L.KEYS, math.dist(*L.KEYS) * 0.42, 0.0))


def picture(m, which):
    """One of the two tubes: it shows its half of the video's frame, but for the half pixel round its edge, which the launcher would repeat."""
    (wide, high), half = L.SCREEN_PX, 0 if which == "upper" else 1
    glass = curved("tube", *L.SCREEN["tube"], L.SCREEN["bulge"], lambda a, b: ((0.5 + a * (wide - 1)) / (2 * wide) + 0.5 * half, 1 - (0.5 + b * (high - 1)) / high), m["video"], 12, 8)
    y, z, lean = L.TUBES[which]
    glass.data.transform(Matrix.Translation((0.0, y, z)) @ Matrix.Rotation(math.radians(-lean), 4, "X"))
    return smoothed(glass)


def moving(m):
    """Player 1's stick and buttons, the small buttons the clip presses, and the coin, each with the place it moves from."""
    stick = B.stick(m, "black")
    stick.data.transform(Matrix.Rotation(L.SLOPE, 4, "X"))
    parts = {"stick": (stick, B.leant(*L.STICKS["p1"], -L.STICKS["pivot"]).translation)}
    for name, colour in BUTTONS.items():
        cap = B.cap(m, 0.0, 0.0, L.BUTTONS["cap"], colour)
        cap.data.transform(Matrix.Rotation(L.SLOPE, 4, "X"))
        parts[name] = (cap, B.leant(*L.BUTTONS[name][0]).translation)
    for name in KEYS:
        parts[name] = (small_key(m), key_place(name))
    x, z = L.COIN["slot"]
    parts["coin"] = (B.coin(m), (x, L.BOX["front"] - L.DOOR["out"] + L.COIN["money"] / 2 + 3.0, z))
    for name, (part, _) in parts.items():
        part.name = name
    return parts


def timeline(f):
    """The clip at frame f: the coin, the small buttons, and the stick, B and A, which Sam on the lower screen answers."""
    (y0, z0), (y1, z1) = L.KEYS
    long = math.dist(*L.KEYS)
    taps = dict(channel=L.CHANNELS, enter=(L.ENTER,), start=(L.START,), reset=(L.RESET,))
    poses = {}
    for name, frames in taps.items():
        deep = 4.0 * pressed(f, [(at, at + 3) for at in frames])
        poses[name] = Pose(y=deep * (z1 - z0) / long, z=-deep * (y1 - y0) / long)
    poses["a"] = Pose(**B.press(4.0 * pressed(f, [(at, at + 9) for at in L.HIGH])))
    poses["b"] = Pose(**B.press(4.0 * pressed(f, [(at - 8, at - 1) for at in L.STOMPS])))
    return dict(poses, stick=Pose(roll=14.0 * L.stick(f)), coin=dropped(f, L.COIN_SHOWN, L.COIN_IN, -64.0, 0.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"consolearcade_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    solids = body(m) + controls(m)
    lights = [B.sheet(m, "sign", L.SIGN, L.INNER, "lit", "sign"), picture(m, "upper"), picture(m, "lower")]
    shade(solids, solids + lights, reach=240.0, strength=0.5, rays=56, ground=0.0)
    parts = moving(m)
    shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
    whole = join(solids + lights, "consolearcade")
    for name in ("lit", "video"):
        alight(whole, name, TILT_PITCH)
    finish("consolearcade", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "Console Arcade Systems", shaded=True)


if __name__ == "__main__":
    main()
