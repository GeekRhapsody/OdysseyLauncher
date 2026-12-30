"""The console theme's VIC-20 system model (godot/themes/console/models/systems/vic20.glb): a Commodore VIC-20 in front of a
portable television on a plain stand, its start-up screen on the glass.

Built in Blender from the real machine's measurements (vic20_layout.py has them, and the photographs they come from). The
case is its side outline across its width, its ends leaning in from the seam; the wells are cut into its deck, the recess
into its right end (the control port, the power switch, the power socket) and the openings into its back, the expansion
port's with its connector inside. The keyboard is the Commodore 64's part, so its keys are commodore_64.key_solid()'s, on
this deck and with this machine's legends. The power light stands in its collar. The television is vic20_tv.py's, its
stand monitor_stand.py's. The seam, the grooves and the sockets are printed: cut, lines so thin break into dots in the grid.
relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by vic20_print.py, with the
glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the
launcher plays the theme's video for it there (godot/themes/console/videos/vic20.mp4, drawn by vic20_video.py), starting
it again each time the clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the
start-up screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards
the viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the cartridge (waiting in the
port, shrunk to nothing), the power switch, the lit power light and the keys the clip presses.

The `focused` clip (9 s, looping; its timing is vic20_layout.py's, which the video follows frame for frame) plays a cartridge
the way the VIC-20 wants it: the switch goes off, the light and the picture with it; a cartridge (a made-up game, Odyssey)
appears behind the computer tipped to show its label, levels, comes down behind the port and slides in, label up; the switch
goes on and the title comes up at once; f1 starts it, Z and X steer the ship and the space bar fires. Then off again, the
cartridge slides out, lifts and goes, and on: READY.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/vic20_print.py artifacts/vic20
    python tools/console-models/vic20_video.py godot/themes/console/videos/vic20.mp4
    blender -b --factory-startup --python tools/console-models/vic20.py -- artifacts/vic20 godot/themes/console/models/systems/vic20.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_layout as C64  # noqa: E402
import vic20_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from commodore_64 import DECK as C64_DECK, key_solid, tap  # noqa: E402
from commodore_64_devices import cylinder_up  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402
from vic20_tv import ATLAS, television, tint  # noqa: E402

TILT_YAW = -12.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 26.0    # degrees about the horizontal: the top tips up towards the viewer

# The deck's frame: x across, s up the slope, h off it.
DECK = Matrix.Translation((0.0, 0.0, L.DECK)) @ Matrix.Rotation(L.SLOPE, 4, "X")
PRESS = DECK.to_3x3() @ Vector((0.0, 0.0, -1.0))           # a key's travel, in the model's frame
PRESSED = ("f1", "z", "x", "space")
TALL = L.HEIGHT + 2.8                                       # the height its ends' and its back's regions are drawn to


def printed(obj, mat, region, x0, y1, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; place(co)
    gives where a corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


def print_top(obj, mat, keep):
    w = L.WIDTH / 2
    return printed(obj, mat, "top", -w, L.DEPTH, 2 * w, L.DEPTH, lambda co: (co.x, co.y), keep)


# ---- The computer ----------------------------------------------------------------------------------------------------

def half_width(z):
    """Half its width at a height: straight between LEAN's points."""
    for (z0, w0), (z1, w1) in zip(L.LEAN, L.LEAN[1:]):
        if z <= z1:
            return w0 + (w1 - w0) * (z - z0) / (z1 - z0)
    return L.LEAN[-1][1]


def end_cutter(mat):
    """The recess in its right end: a plate a little in, its rim sloping out to the case's side."""
    r, x = L.RECESS, L.WIDTH / 2
    (y0, y1), (z0, z1) = r["y"], r["z"]

    def outline(grow, at):
        w, h = y1 - y0 + 2 * grow, z1 - z0 + 2 * grow
        return [(at, y, z) for y, z in rounded((y0 + y1) / 2, (z0 + z1) / 2, w, h, r["r"] + grow, 4)]
    return solid("recess", [outline(0.0, x - r["depth"]), outline(r["rim"], x - 1.2), outline(r["rim"], x + 5.0)], mat)


def case(mat):
    """The case, everything cut out of it: its outline across its width, then its ends leaning in from the seam."""
    w = L.WIDTH / 2
    body = prism_x("vic20", L.profile(), -w, w, mat)
    bevel(body, 3.4, segments=3)
    grid(body, 24.0, "z")                                       # so the ends can lean
    for v in body.data.vertices:
        if abs(v.co.x) > w - 6.0:
            v.co.x *= half_width(v.co.z) / w
    for outline in L.WELLS:
        boolean(body, solid("well", [[DECK @ Vector((x, s, h)) for x, s in outline] for h in (-L.WELL, 16.0)], mat))
    boolean(body, end_cutter(mat))
    x0, x1, z0, z1 = L.SLOT
    boolean(body, box("slot", x0, x1, L.DEPTH - L.SLOT_DEEP, L.DEPTH + 5.0, z0, z1, mat))
    for x0, x1, z0, z1 in L.EDGES:
        boolean(body, box("edge", x0, x1, L.DEPTH - 14.0, L.DEPTH + 5.0, z0, z1, mat))
    return grid(body, 21.0)


def in_an_opening(c):
    """Whether a face's middle is on the walls of the openings in its back."""
    hole = lambda spec, deep: (spec[0] - 0.1 < c.x < spec[1] + 0.1 and spec[2] - 0.1 < c.z < spec[3] + 0.1  # noqa: E731
                               and L.DEPTH - deep - 0.1 < c.y < L.DEPTH - 1.6)
    return hole(L.SLOT, L.SLOT_DEEP) or any(hole(spec, 14.0) for spec in L.EDGES)


def computer(mat):
    """The case with its printing, the port's connector and the feet."""
    w = L.WIDTH / 2
    body = tint(case(mat), mat, "case")
    paint(body, mat, lambda co: ATLAS.uv("seams", 18.0, TALL)(9.0, TALL - co.z),
          lambda c, n, name: n.z <= 0.3 and c.z < L.HEIGHT)
    printed(body, mat, "back", -w, TALL, 2 * w, TALL, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > 190.0)
    print_top(body, mat, lambda c, n: n.z > 0.3 and c.z > 40.0)
    printed(body, mat, "right", 0.0, TALL, L.DEPTH, TALL, lambda co: (co.y, co.z), lambda c, n: n.x > 0.9 and c.x > w - 10.0)
    printed(body, mat, "left", 0.0, TALL, L.DEPTH, TALL, lambda co: (L.DEPTH - co.y, co.z),
            lambda c, n: n.x < -0.9 and c.x < 10.0 - w)
    in_a_well = lambda c: abs(c.x) < w - 10.0 and (DECK.inverted() @ Vector(c)).z < -0.4 and 24.0 < c.y < 124.0  # noqa: E731
    tint(body, mat, "well", lambda c, n: in_a_well(c) and c.z > 28.0)
    tint(body, mat, "dark", lambda c, n: in_an_opening(c))
    tint(body, mat, "board", lambda c, n: in_an_opening(c) and n.z > 0.9 and L.SLOT[0] < c.x < L.SLOT[1])     # its floor

    port = L.CONNECTOR
    block = tint(box("connector", *port["x"], *port["y"], *port["z"], mat), mat, "connector")
    middle, x = sum(port["z"]) / 2, port["x"]
    mouth = tint(box("mouth", x[0] + 7.0, x[1] - 7.0, port["y"][0] + 0.5, port["y"][1] + 0.3, middle - 2.0, middle + 2.0, mat),
                 mat, "dark")
    feet = [tint(cylinder_up("foot", x, y, 6.0, -L.FOOT, 1.2, mat), mat, "dark") for x in (-172.0, 172.0) for y in (30.0, 172.0)]
    return [body, block, mouth] + feet


def keys(mat):
    """The keys in their wells: the ones the clip presses apart."""
    cells = C64.front_cells()
    static, moving = [], {}
    for key in L.keyboard():
        cap = key_solid(key, mat, cells.get(key.name))
        cap.data.transform(DECK @ C64_DECK.inverted())          # off the Commodore 64's deck, on to this one
        print_top(cap, mat, lambda c, n: n.z > 0.86)
        smoothed(cap, 40.0)
        if key.name in PRESSED:
            moving["key_" + key.name] = cap
        else:
            static.append(cap)
    return static, moving


def dome(name, r, tall, mat, colour):
    """A light's round-ended lens, standing on its origin."""
    rings = [(r, -1.0), (r, tall * 0.5), (r * 0.86, tall * 0.78), (r * 0.5, tall * 0.96)]
    part = solid(name, [[(q * math.cos(math.pi * k / 7), q * math.sin(math.pi * k / 7), z) for k in range(14)]
                        for q, z in rings], mat)
    return smoothed(tint(part, mat, colour), 60.0)


def power_light(mat):
    """The power light in its collar, dark, and lit, a hair larger."""
    p = L.POWER
    at = Vector((p["light"], p["y"], L.HEIGHT + 0.6))
    collar = tint(cylinder_up("collar", at.x, at.y, p["ring"], at.z - 1.6, at.z + 0.7, mat, 20), mat, "dark")
    bevel(collar, 0.5, segments=1, angle=50)
    off = dome("light_off", p["r"], 4.2, mat, "unlit")
    off.data.transform(Matrix.Translation(at))
    return [collar, off], dome("power_light", p["r"] + 0.12, 4.35, mat, "lit"), at


def rocker(mat):
    """The power switch's rocker, standing out of the recess's plate, its middle at its origin (it rocks about y)."""
    (y0, y1), (z0, z1), out = L.SWITCH["y"], L.SWITCH["z"], L.SWITCH["out"]
    part = box("rocker", -1.0, out, (y0 - y1) / 2, (y1 - y0) / 2, (z0 - z1) / 2, (z1 - z0) / 2, mat)
    bevel(part, 0.6, segments=1)
    return tint(part, mat, "dark"), Vector((L.WIDTH / 2 - L.RECESS["depth"], (y0 + y1) / 2, (z0 + z1) / 2))


def cartridge(mat):
    """The cartridge, its front's middle at its origin, at its foot: its shoulders sloping up to the label, the notch between
    its two feet, the edge of its board standing out."""
    c, f = L.CART, L.CART["finger"]
    w, d, h, slope = c["width"] / 2, c["depth"], c["height"], c["slope"]
    ring = lambda inset, z: [(x, y, z) for x, y in rounded(0.0, d / 2, 2 * (w - inset), d - 2 * inset, 1.6, 2)]  # noqa: E731
    body = solid("cartridge", [ring(0.6, 0.0), ring(0.0, 0.8), ring(0.0, c["shoulder"]), ring(slope, h)], mat)
    half, deep, high = c["notch"]
    boolean(body, box("notch", -half, half, -5.0, deep, -5.0, high, mat))
    tint(body, mat, "cart")
    printed(body, mat, "cart", -w, d, 2 * w, d, lambda co: (co.x, co.y), lambda c_, n: n.z > 0.9 and c_.z > h - 1.0)
    board = tint(box("board", -f["half"], f["half"], -f["out"], deep + 1.0, *f["z"], mat), mat, "board")
    printed(board, mat, "finger", -f["half"], 0.0, 2 * f["half"], f["out"], lambda co: (co.x, co.y), lambda c_, n: abs(n.z) > 0.9)
    return join([body, board], "cartridge"), Vector(L.CART_AT)


# ---- The focused clip ------------------------------------------------------------------------------------------------

CLEAR, LIFT, TIP = 38.0, 82.0, 42.0      # how far back the cartridge clears the port; where it appears above it, tipped up


def cart_pose(f):
    a, b, c, d, e = L.CART_IN
    o0, o1, o2, o3, o4 = L.CART_OUT
    if f < a or f >= o4:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < b:
        return Pose(y=CLEAR, z=LIFT, pitch=TIP, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b), 1.4))
    if f < c:
        return Pose(y=CLEAR, z=LIFT + 2.0 * math.sin(math.pi * phase(f, b, c)), pitch=TIP)
    if f < d:
        t = smooth(phase(f, c, d))
        return Pose(y=CLEAR, z=LIFT * (1 - t), pitch=TIP * max(0.0, 1 - 1.8 * t))
    if f < e:
        return Pose(y=CLEAR * (1 - smooth(phase(f, d, e))))
    if f < o0:
        return Pose()
    if f < o1:
        return Pose(y=CLEAR * smooth(phase(f, o0, o1)))
    if f < o2:
        t = smooth(phase(f, o1, o2))
        return Pose(y=CLEAR, z=LIFT * t, pitch=TIP * max(0.0, 1.8 * t - 0.8))
    if f < o3:
        return Pose(y=CLEAR, z=LIFT, pitch=TIP)
    t = phase(f, o3, o4)
    return Pose(y=CLEAR, z=LIFT + 12.0 * ease_out(t), pitch=TIP, scale=max(HIDDEN, 1 - ease_in(t)))


def switched_on(f):
    """1 while the computer is on, 0 while it's off; the rocker takes two frames each way."""
    for off, on in ((L.POWER_OFF, L.POWER_ON), (L.POWER_OFF_2, L.POWER_ON_2)):
        if off <= f < on + 2:
            return 1 - smooth(phase(f, off, off + 2)) * (1 - smooth(phase(f, on, on + 2)))
    return 1.0


def steering(f, spans):
    """How far down a key held HELD frames from each of spans is."""
    return max(smooth(phase(f, s - 2, s)) * (1 - smooth(phase(f, s + L.HELD, s + L.HELD + 3))) for s in spans)


def timeline(f):
    on = switched_on(f)
    poses = {"cartridge": cart_pose(f), "rocker": Pose(roll=L.SWITCH["rock"] * (2 * on - 1)),
             "power_light": Pose() if on > 0.5 else Pose(scale=HIDDEN)}
    down = {"key_f1": tap(f, L.F1), "key_z": steering(f, L.LEFT), "key_x": steering(f, L.RIGHT),
            "key_space": max(tap(f, start - 2, 1) for start in L.FIRE)}
    for name, share in down.items():
        d = C64.PRESS * share
        poses[name] = Pose(x=PRESS.x * d, y=PRESS.y * d, z=PRESS.z * d)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.55, video=0.7),
                  dict(print=load("vic20_print.png"), video=load("vic20_screen.png")))
    mat = m["print"]

    static, moving = keys(mat)
    lamp, lit, lit_at = power_light(mat)
    placed = {"cartridge": cartridge(mat), "rocker": rocker(mat), "power_light": (lit, lit_at)}
    machine = [smoothed(part, 35.0) for part in computer(mat)] + lamp + static
    lift = Vector((0.0, 0.0, L.FOOT))                           # it stands on its feet
    for part in machine + list(moving.values()):
        part.data.transform(Matrix.Translation(lift))
    parts = {name: (obj, Vector()) for name, obj in moving.items()}
    for name, (obj, at) in placed.items():
        obj.location = at + lift
        parts[name] = (smoothed(obj, 35.0), obj.location.copy())
    set_, glass = television(mat, m["video"])
    whole = machine + [smoothed(part, 35.0) for part in set_]

    solids = whole + list(moving.values())
    shade(solids + [placed["rocker"][0]], solids, reach=70.0, strength=0.8, ground=0.0)
    shade([glass, placed["cartridge"][0], lit], [], strength=0.0)
    finish("vic20", join(whole + [glass], "vic20"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "VIC-20",
           shaded=True)


if __name__ == "__main__":
    main()
