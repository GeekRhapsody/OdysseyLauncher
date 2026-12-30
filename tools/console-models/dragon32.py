"""The console theme's Dragon 32 and Tano Dragon system models (godot/themes/console/models/systems/dragon32.glb and
tanodragon.glb): a Dragon 32, or the Dragon 64 Tano sold in America, with a portable television on a plain stand behind it, its
start-up screen on the glass.

Built in Blender from the real machines' measurements (dragon32_layout.py has them, and the photographs they come from). Both have
the same case, in their own colour with their own badge and legends: its two halves are one side outline across its width, its sides
leaning in to the top, on the narrower base; the opening its 53 keys stand in is cut to their rows' outline into the slope, and the
cartridge's slot into its housing in the right side. Each key tapers from its skirt to a level top. The badge, the grooves across
the top, the seam, the vents and the sockets are printed: thinner than a pixel in the grid, cut ones would break up there.
dragon32_tv.py makes the television, on monitor_stand.py's stand. relief.shade() bakes how much of the sky each corner sees. The
printing is one texture drawn by dragon32_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/<kind>.mp4, drawn by dragon32_video.py), starting it again each time the
clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the start-up screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer,
the top tipped up; then the model spec's fit) holding the set; the set holding the cartridge (waiting in its slot, shrunk to
nothing) and the keys the clip presses.

The `focused` clip (10 s, looping; its timing is dragon32_layout.py's, which the videos follow frame for frame) plays a cartridge as
the Dragon 32's manual says to: the computer is switched off (its switch is behind it, or on the Tano's power supply: only the
screen shows it), the cartridge goes into the slot in the right side with its label up, and its game (made up: Odyssey, or the
Tano's Ghoulish Gus) starts by itself when it's switched on again; the space bar, then the up and down arrows steer and the space
bar fires. Then it's switched off, the cartridge comes out, and BASIC is back.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/dragon32_print.py dragon32 artifacts/made-up-games artifacts/dragon32
    python tools/console-models/dragon32_video.py dragon32 artifacts/made-up-games godot/themes/console/videos/dragon32.mp4
    blender -b --factory-startup --python tools/console-models/dragon32.py -- artifacts/dragon32 dragon32 godot/themes/console/models/systems/dragon32.glb

and the same with tanodragon.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dragon32_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from commodore_64 import dished, tap  # noqa: E402
from commodore_64_devices import cylinder_up  # noqa: E402
from dragon32_tv import television  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402

TILT_YAW = -13.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 32.0    # degrees about the horizontal: the top tips up towards the viewer

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
W = L.WIDTH / 2
PRESS = 3.0                                      # a key's travel, straight down
PRESSED = {"space": "key_space", "up": "key_up", "down": "key_down"}


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, x0, y1, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; place(co)
    gives where a corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


def from_above(obj, mat, keep):
    return printed(obj, mat, "top", -W, L.DEPTH, 2 * W, L.DEPTH, lambda co: (co.x, co.y), keep)


# ---- The computer ----------------------------------------------------------------------------------------------------

def seam_z(y):
    """The seam's height at y."""
    for (y0, z0), (y1, z1) in zip(L.SEAM, L.SEAM[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return L.SEAM[-1][1]


def ends(obj, mat):
    """The left end and the back of the case, or of the base under it: their sockets run over both."""
    printed(obj, mat, "left", 0.0, L.TALL, L.DEPTH, L.TALL, lambda co: (L.DEPTH - co.y, co.z),
            lambda c, n: n.x < -0.8 and c.x < -130.0)
    printed(obj, mat, "back", -W, L.BACK_TALL, 2 * W, L.BACK_TALL, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.8 and c.y > 360.0)


def shell(mat):
    """The case's two halves as one, its sides leaning in from the seam to the top, the keys' opening cut into it; printed."""
    body = prism_x("shell", L.SHELL, -W, W, mat)
    bevel(body, L.ROUND, segments=3, angle=22)
    grid(body, 24.0)
    for v in body.data.vertices:
        over = v.co.z - seam_z(v.co.y)
        if over > 0 and abs(v.co.x) > W - 8.0:
            v.co.x -= math.copysign(L.LEAN * over / (L.HEIGHT - L.SEAM[1][1]), v.co.x)
    under = [(x, y, L.slope_z(y) - L.WELL_DEEP) for x, y in L.WELL]
    boolean(body, solid("well", [under, [(x, y, 90.0) for x, y in L.WELL]], mat))

    tint(body, mat, "case")
    ends(body, mat)
    printed(body, mat, "right", 0.0, L.TALL, L.DEPTH, L.TALL, lambda co: (co.y, co.z), lambda c, n: n.x > 0.8 and c.x > W - 9.0)
    printed(body, mat, "front", -W, L.FRONT_TALL, 2 * W, L.FRONT_TALL, lambda co: (co.x, co.z),
            lambda c, n: n.y < -0.8 and c.y < 5.0)
    from_above(body, mat, lambda c, n: n.z > 0.45 and c.z > L.slope_z(min(c.y, L.STEP[0])) - 3.0)
    return tint(body, mat, "well", lambda c, n: abs(c.x) < 139.0 and 21.0 < c.y < 117.0 and 40.0 < c.z < L.slope_z(c.y) - 0.5)


def base(mat):
    """The narrower base under the case, its nose sloping up to the front, on its feet."""
    (top, foot), (y0, y1), (z0, z1), (nose, tail) = L.BASE["x"], L.BASE["y"], L.BASE["z"], L.BASE["nose"]
    under = [(side * foot, y, z0) for side, y in ((-1, nose), (1, nose), (1, tail), (-1, tail))]
    over = [(side * top, y, 20.0 if y < 100.0 else z1) for side, y in ((-1, y0), (1, y0), (1, y1), (-1, y1))]
    body = grid(tint(solid("base", [under, over], mat), mat, "case"), 40.0, "xy")
    ends(body, mat)
    feet = [tint(cylinder_up("foot", side * x, y, 9.0, 0.0, z0 + 1.0, mat, 14), mat, "foot") for y, x in L.FEET for side in (-1, 1)]
    return body, feet


def slot(mat, body):
    """The slot's housing standing out of the base, its opening running in through both; and the socket in it."""
    s, half = L.SLOT, L.BASE["x"][1]
    (y0, y1), (low0, low1), (z0, z1) = s["top"], s["foot"], s["z"]
    ring = lambda x: [(x, low0, z0), (x, low1, z0), (x, y1, z1), (x, y0, z1)]  # noqa: E731
    house = tint(solid("housing", [ring(half - 1.0), ring(s["x"])], mat), mat, "case")
    bevel(house, 1.2, segments=2, angle=30)
    (a, b), (low, high) = s["y"], s["open"]
    inner = s["x"] - s["deep"]
    for part in (house, body):
        boolean(part, box("open", inner, s["x"] + 5.0, a, b, low, high, mat))
        tint(part, mat, "dark", lambda c, n: a - 0.1 < c.y < b + 0.1 and low - 0.1 < c.z < high + 0.1 and 0.0 < c.x < half - 2.0)
    grid(house, 24.0, "y")
    a, b, low, high = s["socket"]
    middle = (low + high) / 2
    socket = tint(box("socket", inner - 1.0, inner + 9.0, a, b, low, high, mat), mat, "metal")
    pins = tint(box("pins", inner + 8.0, inner + 9.4, a + 4.0, b - 4.0, middle - 1.6, middle + 1.6, mat), mat, "gold")
    return [house, socket, pins]


# ---- The keys --------------------------------------------------------------------------------------------------------

def key_solid(key, mat):
    """A key: its skirt in the opening, its sides bulging a little on their way in to its level top, whose corners are round and
    whose middle is dished; its top printed."""
    half, foot = key.w * L.U / 2 - 0.7, L.slope_z(key.y) - 5.0
    bar = key.name == "space"
    y0, y1 = (key.y - 9.0, key.y + 7.4) if bar else (key.y - 11.0, key.y + 6.6)

    def ring(t, bulge=0.0, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the skirt to the top."""
        a = half - 3.0 * t + bulge - inset
        front, back = y0 + (key.y - key.deep / 2 - y0) * t - bulge + inset, y1 + (key.y + key.deep / 2 - y1) * t + bulge - inset
        height = foot + (key.z - foot) * t + up
        return [(key.x + x, y, height) for x, y in rounded(0.0, (front + back) / 2, 2 * a, back - front, 0.8 + 1.2 * t, 2)]
    rings = [ring(0.0), ring(0.55, 0.45), ring(0.95), ring(1.0, inset=0.6, up=0.1)]
    cap = tint(dished(solid(key.name, rings, mat), 0.0 if bar else 0.6), mat, "keyside")
    from_above(cap, mat, lambda c, n: n.z > 0.8)
    return smoothed(cap, 40.0)


def keys(mat):
    """The keys: the ones the clip presses apart."""
    static, moving = [], {}
    for key in L.keyboard():
        cap = key_solid(key, mat)
        if key.name in PRESSED:
            moving[PRESSED[key.name]] = cap
        else:
            static.append(cap)
    return static, moving


# ---- The cartridge ---------------------------------------------------------------------------------------------------

def cartridge(mat):
    """The cartridge, its outer end's middle at its origin, its label up, its mouth hollow where the socket goes."""
    long, wide, thick = L.CART["size"]
    across, deep = L.CART["mouth"]
    part = box("cartridge", -long, 0.0, -wide / 2, wide / 2, -thick / 2, thick / 2, mat)
    bevel(part, 1.6, segments=2)
    boolean(part, box("mouth", -long - 1.0, deep - long, -across / 2, across / 2, 3.0 - thick / 2, thick / 2 - 3.0, mat))
    tint(part, mat, "cart")
    printed(part, mat, "cart", -wide / 2, long, wide, long, lambda co: (-co.y, co.x + long),
            lambda c, n: n.z > 0.9 and c.z > thick / 2 - 0.1)
    s = L.SLOT
    return part, Vector((s["x"] + L.CART["proud"], sum(s["y"]) / 2, sum(s["open"]) / 2))


# ---- The focused clip ------------------------------------------------------------------------------------------------

def cart_pose(f):
    (a, b, c, d), (o0, o1, o2, o3) = L.CART_IN, L.CART_OUT
    if f < a or f >= o3:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    size = back_out(phase(f, a, b), 1.4) if f < b else 1 - ease_in(phase(f, o2, o3))
    away = (1 - smooth(phase(f, c, d))) if f < o0 else smooth(phase(f, o0, o1))
    return Pose(x=L.CART["out"] * away, scale=max(HIDDEN, size))


def steering(f, spans):
    """How far down a key held HELD frames from each of spans is."""
    return max(smooth(phase(f, s - 2, s)) * (1 - smooth(phase(f, s + L.HELD, s + L.HELD + 3))) for s in spans)


def timeline(f):
    down = {"space": max(tap(f, start - 3, 1) for start in (L.START,) + L.FIRE), "up": steering(f, L.UP),
            "down": steering(f, L.DOWN)}
    poses = {"cartridge": cart_pose(f)}
    for name, share in down.items():
        poses[PRESSED[name]] = Pose(z=-PRESS * share)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, kind, out = os.path.abspath(args[0]), args[1], os.path.abspath(args[2])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.7),
                  dict(print=load(f"{kind}_print.png"), video=load(f"{kind}_screen.png")))
    mat = m["print"]

    static, moving = keys(mat)
    under, feet = base(mat)
    housing = slot(mat, under)
    set_, glass = television(mat, m["video"])
    whole = [smoothed(shell(mat), 10.0)] + [smoothed(part, 35.0) for part in [under] + feet + housing + set_] + static
    cart, seat = cartridge(mat)
    cart.location = seat
    parts = {name: (obj, Vector()) for name, obj in moving.items()}
    parts["cartridge"] = (smoothed(cart, 35.0), seat)

    solids = whole + list(moving.values())
    shade(solids, solids, reach=60.0, strength=0.8, ground=0.0)
    shade([glass, cart], [], strength=0.0)
    finish(kind, join(whole + [glass], kind), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, L.KINDS[kind]["label"],
           shaded=True)


if __name__ == "__main__":
    main()
