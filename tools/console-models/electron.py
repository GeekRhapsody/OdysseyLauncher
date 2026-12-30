"""The console theme's Acorn Electron system model (godot/themes/console/models/systems/electron.glb): an Acorn Electron with a
Plus 1 on its back, a portable television on a plain stand behind them, its start-up screen on the glass.

Built in Blender from the real machine's measurements (electron_layout.py has them, and the photographs they come from). The
computer is its side outline across its width, its edges rounded and its base leaning in from the seam, the well cut into its
top; each key stands in it on its own sides, bulging as the real ones do, to its printed top, tipped as each row's is. The Plus 1
is a second case on its back, its first slot cut into its top under a flap of its own; the second slot's flap, the joints, the
seam and the sockets are printed. The television is the ZX Spectrum's card's (zx_spectrum_tv.py's), at its real size on
monitor_stand.py's stand. relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by
electron_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays
the theme's video for it there (godot/themes/console/videos/electron.mp4, drawn by electron_video.py), starting it again each
time the clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the start-up screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the
viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the cartridge (waiting in its slot, shrunk
to nothing), the slot's flap and the keys the clip presses.

The `focused` clip (11 s, looping; its timing is electron_layout.py's, which the video follows frame for frame) plays a cartridge
as the Plus 1's user guide says to: it goes in with its label towards the keyboard, its right end first, past the flap; Control
and Break, and its game (made up: Odyssey) starts by itself; the space bar, then Z and X steer the ship and RETURN fires. The
cartridge comes out, and Break brings BASIC back.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/electron_print.py artifacts/electron
    python tools/console-models/electron_video.py godot/themes/console/videos/electron.mp4
    blender -b --factory-startup --python tools/console-models/electron.py -- artifacts/electron godot/themes/console/models/systems/electron.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import electron_layout as L  # noqa: E402
import zx_spectrum_layout as ZX  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from commodore_64 import dished, tap  # noqa: E402
from commodore_64_devices import cylinder_up  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from monitor_stand import stand  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402
from zx_spectrum_tv import television  # noqa: E402

TILT_YAW = -12.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 28.0    # degrees about the horizontal: the top tips up towards the viewer

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
W = L.WIDTH / 2
PRESS = Vector((0.0, math.sin(math.atan(L.SLOPE)), -math.cos(math.atan(L.SLOPE)))) * 3.0        # a key's travel
PRESSED = {"ctrl": "key_ctrl", "break": "key_break", "space": "key_space", "z": "key_z", "x": "key_x", "return": "key_return"}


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


# ---- The computer and the Plus 1 -------------------------------------------------------------------------------------

def leaning(obj):
    """The base's sides leaning in from the seam down to the table (its front and back do already)."""
    low = L.SEAM[0]
    for v in obj.data.vertices:
        if v.co.z < low and abs(v.co.x) > W - 12.0:
            v.co.x -= math.copysign(L.TAPER * (1 - v.co.z / low), v.co.x)
    return obj


def case_print(obj, mat):
    """A case's printing: from above, its two ends, and its front, which the computer's hidden back wears too."""
    deep = L.PLUS1["y"][1]
    tint(obj, mat, "case")
    printed(obj, mat, "front", 0.0, W, L.TALL, 2 * W, lambda co: (co.z, co.x), lambda c, n: abs(n.z) < 0.6 and c.z < 40.0)
    printed(obj, mat, "right", 0.0, L.TALL, deep, L.TALL, lambda co: (co.y, co.z), lambda c, n: n.x > 0.9 and c.x > W - 6.0)
    printed(obj, mat, "left", 0.0, L.TALL, deep, L.TALL, lambda co: (deep - co.y, co.z),
            lambda c, n: n.x < -0.9 and c.x < 6.0 - W)
    printed(obj, mat, "top", -W, deep, 2 * W, deep, lambda co: (co.x, co.y), lambda c, n: n.z > 0.5 and c.z > 30.0)
    return obj


def cased(name, outline, mat):
    """A case: its outline across the width, its edges rounded, cut finely enough for its shade."""
    body = prism_x(name, outline, -W, W, mat)
    bevel(body, L.ROUND, segments=3, angle=30)
    return leaning(grid(body, 24.0))


def computer(mat):
    """The computer, its well cut into its top, on its feet."""
    body = cased("electron", L.profile(), mat)
    under = [(x, y, L.deck_z(y) - L.WELL_DEEP) for x, y in L.WELL]
    boolean(body, solid("well", [under, [(x, y, 70.0) for x, y in L.WELL]], mat))
    case_print(body, mat)
    tint(body, mat, "well", lambda c, n: abs(c.x) < 145.0 and 17.0 < c.y < 111.6 and 26.0 < c.z < L.deck_z(c.y) - 0.4)
    feet = [tint(cylinder_up("foot", x, y, 6.0, -L.FOOT, 1.0, mat), mat, "foot") for x in (-150.0, 150.0) for y in (22.0, 138.0)]
    return [body] + feet


def plus1(mat):
    """The Plus 1, its first slot open, and its flap, shut, its hinge along its back edge at its origin."""
    p = L.PLUS1
    (y0, y1), high, (x0, x1), (f0, f1) = p["y"], p["top"], p["x"], p["flaps"][0]
    body = cased("plus1", L.profile(y0, y1, high), mat)
    boolean(body, box("slot", x0, x1, f0, f1, high - p["deep"], high + 8.0, mat))
    case_print(body, mat)
    printed(body, mat, "back", -W, L.TALL, 2 * W, L.TALL, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.9 and c.y > y1 - 4.0)
    tint(body, mat, "dark", lambda c, n: x0 - 0.1 < c.x < x1 + 0.1 and f0 - 0.1 < c.y < f1 + 0.1 and c.z < high - 0.1)
    link = tint(box("link", -90.0, 90.0, L.DEPTH - 1.0, y0 + 1.0, 4.0, 15.0, mat), mat, "case")
    feet = [tint(cylinder_up("foot", x, y1 - 24.0, 6.0, -L.FOOT, 1.0, mat), mat, "foot") for x in (-150.0, 150.0)]
    over = 0.4                                # it laps the opening: a gap this thin breaks into dots in the grid
    lid = tint(box("flap", x0 - over, x1 + over, f0 - over, f1 + over, high - 1.4, high + 0.05, mat), mat, "flap")
    grid(lid, 24.0, "x")
    printed(lid, mat, "top", -W, y1, 2 * W, y1, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    hinge = Vector((0.0, f1, high - 0.7))
    lid.data.transform(Matrix.Translation(-hinge))
    return [body, link] + feet, lid, hinge


def key_solid(key, mat):
    """A key: its skirt in the well, its sides bulging a little on their way in to its top, whose corners are round and whose
    middle is dished; its top and its front printed."""
    ((yf, zf), (yb, zb)), half = key.top, key.w * L.U / 2 - 0.6
    y0, y1 = key.skirt, key.skirt + L.SKIRT_DEEP
    lean = 3.0 if key.name != "space" else 4.0
    low = lambda y: L.deck_z(y) - 3.4                            # noqa: E731  the skirt's foot

    def ring(t, bulge=0.0, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the skirt to the top."""
        a, front, back = half - lean * t + bulge - inset, y0 + (yf - y0) * t - bulge + inset, y1 + (yb - y1) * t + bulge - inset
        height = lambda y: low(y) + (zf + (zb - zf) * (y - yf) / (yb - yf) - low(y)) * t + up  # noqa: E731
        return [(key.x + x, y, height(y)) for x, y in rounded(0.0, (front + back) / 2, 2 * a, back - front, 0.8 + 1.2 * t, 2)]
    rings = [ring(0.0), ring(0.55, 0.45), ring(0.95), ring(1.0, inset=0.6, up=0.1)]
    cap = tint(dished(solid(key.name, rings, mat), 0.6 if key.w < 2 else 0.0), mat, "key")
    tint(cap, mat, "keyside", lambda c, n: abs(n.x) > 0.6 or n.y > 0.6)
    tint(cap, mat, "keyfront", lambda c, n: n.y < -0.6)
    if key.name != "space":
        x, y, w, h = L.front_cell(key)
        length = math.hypot(yf - y0, zf - low(y0))
        uv = lambda co: ((x + (co.x - key.x + key.w * L.U / 2) / (key.w * L.U) * w) / L.ATLAS,  # noqa: E731
                         1 - (y + min(0.98, max(0.02, (zf - co.z) / (zf - low(y0)) * length / L.FRONT_TALL)) * h) / L.ATLAS)
        paint(cap, mat, uv, lambda c, n, name: n.y < -0.6 and n.z < 0.8)
    deep = L.PLUS1["y"][1]
    printed(cap, mat, "top", -W, deep, 2 * W, deep, lambda co: (co.x, co.y), lambda c, n: n.z > 0.86)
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


def lamp(mat):
    """The caps lock's light in its hole, lit: the machine starts with the lock on."""
    p = L.LAMP
    z = L.deck_z(p["y"])
    return tint(cylinder_up("lamp", p["x"], p["y"], p["r"], z - 1.0, z + 0.35, mat, 14), mat, "lit")


# ---- The cartridge and the television --------------------------------------------------------------------------------

def cartridge(mat):
    """The cartridge, its foot's middle at its origin, its label towards the viewer (-y)."""
    c = L.CART
    w, t, h = c["width"] / 2, c["thick"] / 2, c["height"]
    part = box("cartridge", -w, w, -t, t, 0.0, h, mat)
    bevel(part, 1.4, segments=2)
    tint(part, mat, "case")
    printed(part, mat, "label", -w, h, 2 * w, h, lambda co: (co.x, co.z), lambda c_, n: n.y < -0.9)
    f0, f1 = L.PLUS1["flaps"][0]
    return part, Vector((c["x"], f0 + 0.5 + t, L.PLUS1["top"] - c["seat"]))


def placed_television(mat, video):
    """The ZX Spectrum's card's television at its real size, its front's middle at TV_AT, on its stand, its case behind its front cut
    short: from in front it's hardly seen, and the card's fit takes its depth."""
    parts, glass = television(mat, video)
    face = L.TV_AT[1] + ZX.TV["chamfer"]
    move = (Matrix.Translation(Vector((*L.TV_AT, L.STAND_HIGH))) @ Matrix.Scale(1 / ZX.TV["scale"], 4)
            @ Matrix.Translation(-Vector((*ZX.TV["at"], 0.0))))
    for obj in parts + [glass]:
        obj.data.transform(move)
        for v in obj.data.vertices:
            v.co.y = min(v.co.y, face + (v.co.y - face) * L.TV_SHORT)
    ledge = ZX.TV["lip"][1]                                      # the ledge along its foot stands out in front
    end = ZX.TV["chamfer"] + (ZX.TV["tail"] - ZX.TV["chamfer"]) * L.TV_SHORT
    shelf = stand(ZX.TV["width"], ledge + end, L.STAND_HIGH, (L.TV_AT[0], L.TV_AT[1] - ledge), mat)
    return [smoothed(part, 35.0) for part in parts + [tint(shelf, mat, "shelf")]], glass


# ---- The focused clip ------------------------------------------------------------------------------------------------

LIFT = 66.0                                      # how high over its seat the cartridge appears
SHORT = 3.5                                      # how high over it its left end stops before it's pressed home
TIP = 2.5                                        # how far its right end leads as it goes in, degrees


def cart_height(f):
    """How far the cartridge is over its seat: down to just short of home, then home; and out again."""
    _, _, c, d, e = L.CART_IN
    o0, o1, o2, o3 = L.CART_OUT
    if f < d:
        return LIFT + (SHORT - LIFT) * smooth(phase(f, c, d))
    if f < o0:
        return SHORT * (1 - smooth(phase(f, d, e)))
    return LIFT * smooth(phase(f, o0, o1)) + 8.0 * ease_out(phase(f, o2, o3))


def cart_pose(f):
    a, b, c, d, e = L.CART_IN
    if f < a or f >= L.CART_OUT[3]:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    size = back_out(phase(f, a, b), 1.4) if f < b else 1 - ease_in(phase(f, L.CART_OUT[2], L.CART_OUT[3]))
    tip = TIP * smooth(phase(f, c, (c + d) / 2)) * (1 - smooth(phase(f, d, e)))
    return Pose(z=cart_height(f), roll=tip, scale=max(HIDDEN, size))


def flap_pose(f):
    """The first slot's flap, pushed down by the cartridge's foot and springing up behind it."""
    if not L.CART_IN[0] <= f < L.CART_OUT[3]:
        return Pose()
    over = cart_height(f) - L.CART["seat"]                      # the cartridge's foot, over the slot
    return Pose(pitch=-88.0 * smooth(phase(over, 5.0, -8.0)))


def steering(f, spans):
    """How far down a key held HELD frames from each of spans is."""
    return max(smooth(phase(f, s - 2, s)) * (1 - smooth(phase(f, s + L.HELD, s + L.HELD + 3))) for s in spans)


def timeline(f):
    down = {"ctrl": smooth(phase(f, L.RESET - 6, L.RESET - 3)) * (1 - smooth(phase(f, L.RESET + 7, L.RESET + 10))),
            "break": max(tap(f, L.RESET), tap(f, L.RESET_2)), "space": tap(f, L.START),
            "z": steering(f, L.LEFT), "x": steering(f, L.RIGHT), "return": max(tap(f, start - 3, 1) for start in L.FIRE)}
    poses = {"cartridge": cart_pose(f), "flap": flap_pose(f)}
    for name, share in down.items():
        poses[PRESSED[name]] = Pose(x=PRESS.x * share, y=PRESS.y * share, z=PRESS.z * share)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.7),
                  dict(print=load("electron_print.png"), video=load("electron_screen.png")))
    mat = m["print"]

    static, moving = keys(mat)
    expansion, lid, hinge = plus1(mat)
    light = lamp(mat)
    machine = [smoothed(part, 35.0) for part in computer(mat) + expansion] + [light] + static
    lift = Vector((0.0, 0.0, L.FOOT))                           # it stands on its feet
    for part in machine + list(moving.values()):
        part.data.transform(Matrix.Translation(lift))
    parts = {name: (obj, Vector()) for name, obj in moving.items()}
    cart, seat = cartridge(mat)
    for name, obj, at in (("cartridge", cart, seat), ("flap", lid, hinge)):
        obj.location = at + lift
        parts[name] = (smoothed(obj, 35.0), obj.location.copy())
    set_, glass = placed_television(mat, m["video"])
    whole = machine + set_

    solids = [part for part in whole if part is not light] + list(moving.values())
    shade(solids, solids + [lid], reach=60.0, strength=0.8, ground=0.0)
    shade([glass, cart, light, lid], [], strength=0.0)            # the flap's shaded edge would show as dots in the grid
    finish("electron", join(whole + [glass], "electron"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Electron",
           shaded=True)


if __name__ == "__main__":
    main()
