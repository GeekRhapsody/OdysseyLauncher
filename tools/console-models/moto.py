"""The console theme's Thomson MO/TO Series system model (godot/themes/console/models/systems/moto.glb): the MO5 of 1984 with its light pen, in
front of one of Thomson's portable televisions on a plain stand.

Built in Blender from the real machine's measurements (moto_layout.py has them, and the photographs they come from). The upper shell is a low
wedge with a flat back, bevelled along its two sides, its slots cut through to them; the lower one has a nose under its front edge and a bevel
round its foot. The small flat keys each stand in a hole of their own, drawn round them. The cartridges' door is two smoked flaps, and the
sockets, the line between the shells and the back are printed: cut ones would break up in the grid. moto_devices.py makes the pen and its lead,
the television and the cartridge. relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by moto_print.py,
with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the theme's
video for it there (godot/themes/console/videos/moto.mp4, drawn by moto_video.py), starting it again each time the clip loops (A6 Card videos);
otherwise, and where there's no decoder, it shows its own texture, BASIC's first screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH; then the model spec's fit) holding the set;
the set holding the cartridge (waiting in its slot, shrunk to nothing), the two flaps, INITIAL PROG. and the two keys the clip presses.

The `focused` clip (12.2 s, looping; its timing is moto_layout.py's, which the video follows frame for frame): a MEMO5 cartridge drops into its
slot, pushing the flaps open, and takes over from BASIC; its game (Chat perche, which is made up) is started and played with the space bar and
the right arrow; the cartridge is drawn out, and INITIAL PROG. brings BASIC back.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/moto_print.py artifacts/moto
    python tools/console-models/moto_video.py godot/themes/console/videos/moto.mp4
    blender -b --factory-startup --python tools/console-models/moto.py -- artifacts/moto godot/themes/console/models/systems/moto.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moto_layout as L  # noqa: E402
from amiga import held, rounded, solid, tap  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join  # noqa: E402
from moto_devices import cartridge, lead, pen, printed, television, tint  # noqa: E402
from pc98 import evened  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402

TILT_YAW = -24.0     # degrees about the vertical: its right end, with the pen, comes towards the viewer
TILT_PITCH = 35.0    # degrees about the horizontal: the top tips up towards the viewer
SLOPE = math.radians(L.TILT)
DECK = Matrix.Translation((0.0, *L.TOP[1])) @ Matrix.Rotation(SLOPE, 4, "X")
PRESSED = ("space", "right")


def from_above(obj, mat, keep):
    return printed(obj, mat, "top", -L.HALF, L.DEPTH, 2 * L.HALF, L.DEPTH, lambda co: (co.x, co.y), keep)


# ---- The case --------------------------------------------------------------------------------------------------------

def upper(mat):
    """The upper shell with its slots."""
    foot = list(reversed(L.SEAM))
    ring = lambda x, line: [(x, y, z) for y, z in line + foot]  # noqa: E731
    shell = solid("upper", [ring(-L.HALF, L.BEVEL), ring(-L.EDGE, L.TOP), ring(L.EDGE, L.TOP), ring(L.HALF, L.BEVEL)], mat)
    v = L.VENTS
    for k in range(v["count"]):
        y = v["first"] + v["pitch"] * k
        for x0, x1 in ((-L.HALF - 2.0, v["left"]), (v["right"], L.HALF + 2.0)):
            boolean(shell, box("slot", x0, x1, y, y + v["wide"], v["floor"], 60.0, mat))
    tint(shell, mat, "front")
    tint(shell, mat, "side", lambda c, n: abs(n.x) > 0.5)
    from_above(shell, mat, lambda c, n: n.z > 0.75)
    tint(shell, mat, "slot", lambda c, n: c.z > v["floor"] and abs(n.y) > 0.9 and v["first"] - 0.1 < c.y < 178.1)
    return shell


def lower(mat):
    """The lower shell: its nose, its leaning back, and the bevel round its foot."""
    (nose, high), (front, foot), (back, _) = L.LOWER
    side = L.SEAM[::-1] + [(nose, high), (nose + 0.8, high), (back - 1.1, high)]
    under = L.SEAM[::-1] + [(nose, high), (front, foot), (back, foot)]
    ring = lambda x, line: [(x, y, z) for y, z in line]  # noqa: E731
    shell = solid("lower", [ring(-L.HALF, side), ring(-L.UNDER, under), ring(L.UNDER, under), ring(L.HALF, side)], mat)
    tint(shell, mat, "lower")
    printed(shell, mat, "under", -L.HALF, L.DEPTH, 2 * L.HALF, L.DEPTH, lambda co: (co.x, co.y), lambda c, n: n.z < -0.9)
    feet = [solid("foot", [[(x + r * math.cos(a), y + r * math.sin(a), z) for a in [2 * math.pi * k / 12 for k in range(12)]]
                           for z, r in ((0.0, L.FOOT - 0.5), (3.0, L.FOOT))], mat) for x, y in L.FEET]
    return shell, [tint(foot_, mat, "black") for foot_ in feet]


def sided(obj, mat):
    """The case's own printing: its right end, its back and its front; its left end is plain."""
    printed(obj, mat, "right", 0.0, 49.0, L.DEPTH, 49.0, lambda co: (co.y, co.z), lambda c, n: n.x > 0.95)
    printed(obj, mat, "back", -L.HALF, 49.0, 2 * L.HALF, 49.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > 181.0)
    return printed(obj, mat, "front", -L.HALF, 26.0, 2 * L.HALF, 26.0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.5 and c.y < 14.0)


def door(mat, shells):
    """The hole for the cartridges, cut through both shells, and its two flaps, each hinged at its origin."""
    (x0, x1), (y0, y1), e = L.DOOR["x"], L.DOOR["y"], L.DOOR["edge"]
    x0, x1, y0, y1 = x0 + e, x1 - e, y0 + e, y1 - e
    for shell in shells:
        boolean(shell, box("hole", x0, x1, y0, y1, 24.0, 60.0, mat))
        tint(shell, mat, "black", lambda c, n: x0 - 0.1 < c.x < x1 + 0.1 and y0 - 0.1 < c.y < y1 + 0.1 and 20.0 < c.z < L.TOP[3][1] - 0.2)
    middle, flaps = (y0 + y1) / 2, {}
    for name, hinge in (("flap_front", y0 + L.DOOR["gap"]), ("flap_back", y1 - L.DOOR["gap"])):
        a, b = (hinge, L.DOOR["hinge"]), (middle, L.DOOR["middle"])
        flap = solid(name, [[(x, y, z) for y, z in ((a[0], a[1]), (b[0], b[1]), (b[0], b[1] - 1.0), (a[0], a[1] - 1.0))] for x in (x0 + 0.2, x1 - 0.2)], mat)
        tint(flap, mat, "flap")
        from_above(flap, mat, lambda c, n: n.z > 0.7)
        at = Vector(((x0 + x1) / 2, a[0], a[1]))
        flap.data.transform(Matrix.Translation(-at))
        flaps[name] = (flap, at)
    return flaps


def button(mat):
    """INITIAL PROG., its foot at its origin."""
    (x0, x1), (y0, y1) = L.BUTTON["x"], L.BUTTON["y"]
    part = box("initial", x0, x1, y0, y1, 46.0, L.BUTTON["top"], mat)
    bevel(part, 0.5, segments=1)
    tint(part, mat, "button")
    tint(part, mat, "buttonside", lambda c, n: n.z < 0.6)
    at = Vector(((x0 + x1) / 2, (y0 + y1) / 2, L.TOP[2][1]))
    part.data.transform(Matrix.Translation(-at))
    return smoothed(part, 30.0), at


# ---- The keys --------------------------------------------------------------------------------------------------------

def key_solid(key, mat):
    """A key in the deck's frame: a flat top with a soft edge on straight sides."""
    k = L.KEY

    def ring(h, inset):
        return [(x, y, h) for x, y in rounded((key.x0 + key.x1) / 2, key.b, key.x1 - key.x0 - 2 * inset, k["size"] - 2 * inset, k["r"] - inset * 0.5, 2)]
    part = solid("key", [ring(k["foot"], -0.15), ring(k["high"] - 0.3, 0.0), ring(k["high"], 0.3)], mat)
    tint(part, mat, "keyside")
    tint(part, mat, "keyfront", lambda c, n: n.y < -0.6)
    part.data.transform(DECK)
    return smoothed(from_above(part, mat, lambda c, n: n.z > 0.8), 30.0)


def keyboard(mat):
    """The keys: those that stay still, and the ones the clip presses, by their nodes' names."""
    still, moving = [], {}
    for key in L.keyboard():
        part = key_solid(key, mat)
        if key.name in PRESSED:
            part.name = "key_" + key.name
            moving[part.name] = part
        else:
            still.append(part)
    return still, moving


# ---- The focused clip ------------------------------------------------------------------------------------------------

RISE = 72.0                                                   # where the cartridge appears over its slot, its foot clear of the case


def cart_pose(f):
    """The cartridge: appears over the slot, its label to the viewer, turns to face the front, drops in and clicks home; later it's drawn out, and it's gone."""
    a, b, c, d = L.CART_IN
    o0, o1, o2, o3 = L.CART_OUT
    if f < a or f >= o3:
        return Pose(scale=HIDDEN)                             # in its slot, so the rest pose's bounds are the set's
    if f < b:
        return Pose(z=RISE, spin=-TILT_YAW, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b), 1.4))
    if f < c:
        return Pose(z=RISE, spin=-TILT_YAW * (1 - smooth(phase(f, b, c))))
    if f < o0:
        return Pose(z=RISE * (1 - smooth(phase(f, c, d))))
    if f < o2:
        return Pose(z=RISE * smooth(phase(f, o0, o1)))
    gone = phase(f, o2, o3)
    return Pose(z=RISE + 10.0 * ease_out(gone), scale=max(HIDDEN, 1 - ease_in(gone)))


def pushed(f, gap):
    """How far a flap is pushed down, in degrees, for the cartridge's foot to pass: by the ridge where the two meet, then by the foot's edge, gap from
    its hinge, until it hangs straight."""
    if f < L.CART_IN[2] or f >= L.CART_OUT[2]:
        return 0.0
    (y0, y1), hinge, rise = L.DOOR["y"], L.DOOR["hinge"], L.DOOR["middle"] - L.DOOR["hinge"]
    rest = math.degrees(math.atan2(rise, (y1 - y0) / 2 - L.DOOR["edge"] - L.DOOR["gap"]))
    over = L.CART["seat"][2] - L.CART["long"] + cart_pose(f).offset.z - 0.5 - hinge
    if over >= 0:
        return rest * (1 - min(1.0, over / rise))
    return min(rest + 90.0, rest + math.degrees(math.atan2(-over, gap)))


def pressed(down, high=1.7):
    """A key so far down, from 0 to 1: straight into the deck."""
    return Pose(y=high * down * math.sin(SLOPE), z=-high * down * math.cos(SLOPE))


def timeline(f):
    foot = L.CART["seat"][1] - L.CART["thick"] / 2, L.CART["seat"][1] + L.CART["thick"] / 2
    hinges = [L.DOOR["y"][0] + L.DOOR["edge"] + L.DOOR["gap"], L.DOOR["y"][1] - L.DOOR["edge"] - L.DOOR["gap"]]
    space = max([tap(f, L.START - 3, 1)] + [tap(f, jump - 3, 3) for jump in L.JUMPS])
    return {"cartridge": cart_pose(f), "flap_front": Pose(pitch=-pushed(f, foot[0] - hinges[0])), "flap_back": Pose(pitch=pushed(f, hinges[1] - foot[1])),
            "initial": Pose(z=-1.3 * tap(f, L.RESET - 3, 1)),
            "key_space": pressed(space), "key_right": pressed(held(f, L.RUN))}


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.7), dict(print=load("moto_print.png"), video=load("moto_screen.png")))
    mat = m["print"]

    still, moving = keyboard(mat)
    top, (base, feet) = upper(mat), lower(mat)
    for shell in (top, base):
        sided(shell, mat)
    grid(top, 30.0, "xy")
    grid(base, 30.0, "xy")
    flaps = door(mat, (top, base))
    for shell in (top, base):
        smoothed(shell, 25.0)
    set_, glass = television(mat, m["video"])
    whole = [top, base] + feet + still + pen(mat) + lead(mat) + set_
    parts = {name: (obj, Vector()) for name, obj in moving.items()}
    parts.update(flaps, initial=button(mat))
    seat = Vector(L.CART["seat"])
    late = dict(cartridge=(join(cartridge(mat), "cartridge"), seat))
    for obj, at in list(parts.values()) + list(late.values()):
        obj.location = at

    solids = whole + [spec[0] for spec in parts.values()]
    shade(solids, solids, reach=60.0, strength=0.8, ground=0.0)
    cart = late["cartridge"][0]
    shade([cart], [cart], reach=20.0, strength=0.3)
    shade([glass], [], strength=0.0)
    evened(top, 0.95, lambda c, n: n.y < -0.3 and c.y < 14.0)                 # an edge a pixel or two wide in the grid would come out as dashes
    parts.update(late)
    finish("moto", join(whole + [glass], "moto"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "MO5", shaded=True)


if __name__ == "__main__":
    main()
