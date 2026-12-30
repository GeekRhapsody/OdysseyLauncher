"""The console theme's SAM Coupé system model (godot/themes/console/models/systems/samcoupe.glb): Miles Gordon Technology's white wedge on
its four blue feet, one SAM Drive in its front, with a cream monitor behind it showing its start-up stripes.

Built in Blender from the real machine's measurements (samcoupe_layout.py has them, and the photographs they come from). The case is a
flat slab with its edges eased and the keyboard's wedge standing on it, its walls leaning in; the keyboard's opening has the real one's
bevel, and the drive's mouth its two sloping lips and the deeper middle, the blue shutter behind them. Each row of keys has its own height
and lean, as moulded for a typist's fingers. The feet are domed posts half let into the end walls. The lines between the front's covers
and the vents along the back are printed: cut ones would break up in the grid. samcoupe_devices.py makes the monitor on its stand and the disk.
relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by samcoupe_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/samcoupe.mp4, drawn by samcoupe_video.py), starting it again each time the clip
loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the start-up screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end and its feet towards the
viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the disk (waiting in the drive, shrunk to
nothing), the drive's button and the keys the clip presses.

The `focused` clip (10 s, looping; its timing is samcoupe_layout.py's, which the video follows frame for frame): a disk goes into the
drive, F9 loads it, as on the real machine, and its game (Tinpot Tower, which is made up) starts with the space bar and is played on the
cursor keys. Then the button lets the disk out. The drive's light stays dark: nothing says what colour it was.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/samcoupe_print.py artifacts/samcoupe
    python tools/console-models/samcoupe_video.py godot/themes/console/videos/samcoupe.mp4
    blender -b --factory-startup --python tools/console-models/samcoupe.py -- artifacts/samcoupe godot/themes/console/models/systems/samcoupe.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import samcoupe_layout as L  # noqa: E402
from amiga import held, rounded, solid  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from relief import lathe, shade  # noqa: E402
from retro_pc_kit import cylinder, grid  # noqa: E402
from samcoupe_devices import disk, monitor, printed, tint  # noqa: E402

TILT_YAW = -20.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 34.0    # degrees about the horizontal: the top tips up towards the viewer
SLOPE = math.radians(L.TILT)


def from_above(obj, mat, keep):
    return printed(obj, mat, "top", -L.HALF, L.DEPTH, 2 * L.HALF, L.DEPTH, lambda co: (co.x, co.y), keep)


# ---- The case --------------------------------------------------------------------------------------------------------

def mouth(name, spec, mat):
    """The part of the drive's mouth between two ends: its floor a lip sloping up to the shutter."""
    (x0, x1), (z0, z1), deep = spec["x"], spec["z"], spec["deep"]
    return prism_x(name, [(-4.0, z0 - 1.6), (0.0, z0), (deep, spec["foot"]), (deep, z1), (-4.0, z1)], x0, x1, mat)


def slab(mat):
    """The case's flat body: its walls lean in, its edges are eased; the drive's mouth and the back's panel are cut in."""
    def level(z, inset, r=3.0):
        return [(x, y, z) for x, y in rounded(0.0, L.DEPTH / 2, 2 * (L.HALF - inset), L.DEPTH - 2 * inset, r, 3)]
    lean, top = L.LEAN, L.TOP
    body = solid("slab", [level(L.FOOT, 0.0), level(top - 2.2, lean), level(top - 0.7, lean + 0.6), level(top, lean + 2.2)], mat)
    for spec in (L.SLOT, L.NOTCH):
        boolean(body, mouth("mouth", spec, mat))
    x, y, (z0, z1) = L.RECESS["x"], L.RECESS["y"], L.RECESS["z"]
    boolean(body, box("recess", -x, x, y, L.DEPTH + 5.0, z0, z1, mat))
    grid(body, 26.0, "xy")
    tint(body, mat, "side")
    front = lambda c, n: n.y < -0.5 and c.y < 3.0  # noqa: E731
    printed(body, mat, "front", -L.HALF, L.TOP, 2 * L.HALF, L.TOP - L.FOOT, lambda co: (co.x, co.z), front)
    printed(body, mat, "back", -L.HALF, 70.0, 2 * L.HALF, 70.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > y - 0.5)
    from_above(body, mat, lambda c, n: n.z > 0.5 and c.z > top - 1.6)
    (x0, x1), deep = L.SLOT["x"], L.SLOT["deep"]
    inside = lambda c: x0 - 0.1 < c.x < x1 + 0.1 and 0.02 < c.y < L.NOTCH["deep"] + 0.1 and L.NOTCH["z"][0] < c.z < 31.0  # noqa: E731
    tint(body, mat, "ramp", lambda c, n: inside(c) and not (n.y < -0.95 and c.y < 2.0))     # its front wall leans in past the mouth's edge
    tint(body, mat, "drive", lambda c, n: inside(c) and n.y < -0.9 and c.y > deep - 0.1)
    return tint(body, mat, "front", lambda c, n: inside(c) and n.z < -0.5)


def shutter(mat):
    """The drive's blue shutter across the slot, a dark line under its middle, and its button apart."""
    a, b = L.NOTCH["x"]
    deep, high = L.NOTCH["deep"], L.NOTCH["z"][1]
    foot = L.NOTCH["foot"] + 2.6
    flap = tint(box("flap", a + 0.3, b - 0.3, deep - 1.7, deep + 0.4, foot, high, mat), mat, "drive")
    line = tint(box("line", a + 0.3, b - 0.3, deep - 0.4, deep + 0.2, foot - 3.2, foot + 0.2, mat), mat, "drivedark")
    c, d, low, up = L.BUTTON
    button = box("button", c, d, -1.4, 3.0, low, up, mat)
    bevel(button, 0.7, segments=1)
    return [flap, line], tint(button, mat, "drive")


def wedge(mat):
    """The keyboard's housing: its deck rising to the back, its walls leaning in, its edges eased, the keys' opening let into it."""
    w, n = L.WEDGE, 3
    deck = lambda y: L.TOP + (y - L.LIP) * math.tan(SLOPE)  # noqa: E731

    def plan(half, back, r):
        middle, long = (L.LIP + back) / 2, back - L.LIP
        return rounded(0.0, middle, 2 * half, long, r, n)
    spread = [(x * (1 + (w["foot_half"] / w["half"] - 1) * max(0.0, (y - L.LIP) / (w["back"] - L.LIP))), y)
              for x, y in plan(w["half"], w["foot_back"], 3.0)]
    rings = [[(x, y, L.TOP - 4.0) for x, y in spread]]
    for inset, drop in ((0.0, 2.2), (0.6, 0.7), (2.2, 0.0)):
        rings.append([(x, y, deck(y) - drop) for x, y in plan(w["half"] - inset, w["back"] - inset, 3.0)])
    body = solid("wedge", rings, mat)
    (b0, b1), i, half = L.WELL["b"], L.WELL["bevel"], L.WELL["x"]

    def ring(d, h):
        return [L.place(x, b, h) for x, b in ((-half + d, b0 + d), (half - d, b0 + d), (half - d, b1 - d), (-half + d, b1 - d))]
    boolean(body, solid("well", [ring(i, -L.WELL["deep"]), ring(i, -2.4), ring(0.0, 0.0), ring(0.0, 14.0)], mat))
    grid(body, 12.0, "xy")
    tint(body, mat, "side")
    up = Vector((0.0, -math.sin(SLOPE), math.cos(SLOPE)))
    from_above(body, mat, lambda c, n_: n_.dot(up) > 0.8)

    def sunk(c):
        return abs(c.x) < half and L.place(0.0, b0)[1] < c.y < L.place(0.0, b1)[1] and (c - Vector(L.place(0.0, 0.0, -2.5))).dot(up) < 0.05
    return tint(body, mat, "well", lambda c, n_: sunk(c) and c.z > L.TOP and n_.dot(up) > 0.8)


def fittings(mat):
    """The four feet; the back's connector and buttons."""
    r, high = L.RUBBER["r"], L.RUBBER["high"]
    dome = [(r + 1.0, 0.0), (r, 2.6), (r - 0.3, high - r)] + [((r - 0.3) * math.cos(math.radians(a)), high - r + r * math.sin(math.radians(a)))
                                                              for a in (22, 45, 66)] + [(0.0, high)]
    parts = []
    for x in (-L.RUBBER["x"], L.RUBBER["x"]):
        for y in L.RUBBER["y"]:
            foot = lathe("foot", dome, mat, 24)
            foot.data.transform(Matrix.Translation((x, y, 0.0)))
            parts.append(tint(foot, mat, "rubber"))
    (x0, x1), (y0, y1), (z0, z1) = (L.CONNECTOR[k] for k in "xyz")
    parts.append(tint(box("connector", x0, x1, y0, y1, z0, z1, mat), mat, "pins"))
    for z in (17.6, 20.4, 23.2):                                # its rows of holes
        parts.append(tint(box("holes", x0 + 7.0, x1 - 7.0, y1 - 0.5, y1 + 0.1, z - 0.5, z + 0.5, mat), mat, "socket"))
    for x, colour, z in ((L.RESET, "reset", 22.0), (L.BREAK, "socket", 23.0)):
        parts.append(tint(cylinder("press", x, z, 4.6, 243.0, 252.0, mat, 16), mat, colour))
    return parts


# ---- The keys --------------------------------------------------------------------------------------------------------

def key_solid(key, mat):
    """A key: a square foot, its sides sloping in to a top that leans as its row does, printed."""
    x0, x1, b0, b1, height = L.key_top(key)
    k, b = L.KEY, L.ROWS_B[key.row]
    f0, f1, g0, g1 = key.x0 + k["gap"], key.x1 - k["gap"], b - L.U / 2 + k["gap"], b + L.U / 2 - k["gap"]

    def ring(a0, a1, c0, c1, r, h):
        return [L.place(x, y, h(y)) for x, y in rounded((a0 + a1) / 2, (c0 + c1) / 2, a1 - a0, c1 - c0, r, 2)]
    if key.name == "RETURN":
        return return_key(mat, (f0, f1, g0, g1), (x0, x1, b0, b1), height)
    rings = [ring(f0, f1, g0, g1, 1.0, lambda y: k["foot"]), ring(x0 - 0.5, x1 + 0.5, b0 - 0.6, b1 + 0.4, 1.7, lambda y: height(y) - 0.7),
             ring(x0 + 0.3, x1 - 0.3, b0 + 0.3, b1 - 0.3, 1.5, height)]
    return finished_key(solid("key", rings, mat), key, mat)


def return_key(mat, foot, top, height):
    """RETURN, two rows deep, its upper part narrower: an L."""
    narrow, k = L.U * 1.25, L.KEY

    def ell(a0, a1, c0, c1, i, h):
        """The L between those edges, its upper part's left edge i in from its place."""
        left, high = a1 - narrow + 2 * k["gap"] + 2 * i, c1 + L.U
        return [L.place(x, y, h(y)) for x, y in ((a0, c0), (a1, c0), (a1, high), (left, high), (left, c1), (a0, c1))]
    (f0, f1, g0, g1), (x0, x1, b0, b1) = foot, top
    middle = height((b0 + b1) / 2)
    rings = [ell(f0, f1, g0, g1, 0.0, lambda y: k["foot"]), ell(x0 - 0.5, x1 + 0.5, b0 - 0.6, b1 + 0.4, k["side"] - 0.5, lambda y: middle - 0.7),
             ell(x0 + 0.3, x1 - 0.3, b0 + 0.3, b1 - 0.3, k["side"] + 0.3, lambda y: middle)]
    return finished_key(solid("key", rings, mat), L.Key("RETURN", 2, f0, f1, "grey"), mat)


def finished_key(cap, key, mat):
    tint(cap, mat, key.colour + "side")
    up = Vector((0.0, -math.sin(SLOPE), math.cos(SLOPE)))
    from_above(cap, mat, lambda c, n: n.dot(up) > 0.8)
    return smoothed(cap, 40.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

OUT, MOUTH = -128.0, -98.0       # where the disk waits before the drive, and where its shutter meets the slot
POP = -26.0                      # how far the drive lets it out


def disk_pose(f):
    """The disk against its seat: before the drive with its label up, level into the slot; later let out, drawn out and gone."""
    (a, b, c, d), (o0, o1, o2, o3, o4) = L.DISK_IN, L.DISK_OUT
    if f < a or f >= o4:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < c:
        return Pose(y=OUT, scale=max(HIDDEN, back_out(phase(f, a, b), 1.4)))
    if f < d:
        return Pose(y=OUT * (1 - smooth(phase(f, c, d))))
    if f < o0:
        return Pose()
    if f < o2:
        return Pose(y=POP * smooth(phase(f, o0, o1)))
    if f < o3:
        return Pose(y=POP + (OUT - POP) * smooth(phase(f, o2, o3)))
    return Pose(y=OUT, scale=max(HIDDEN, 1 - ease_in(phase(f, o3, o4))))


def timeline(f):
    down = L.place(0.0, 0.0, -2.8)
    press = Vector(down) - Vector(L.place(0.0, 0.0))
    poses = {f"key_{name}": Pose(*(press * held(f, spans))) for name, spans in L.PRESSES.items()}
    return dict(poses, disk=disk_pose(f), button=Pose(y=1.6 * held(f, ((L.OVER, L.OVER + 5),))))


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.7),
                  dict(print=load("samcoupe_print.png"), video=load("samcoupe_screen.png")))
    mat = m["print"]

    set_, glass = monitor(mat, m["video"])
    flaps, button = shutter(mat)
    whole = [smoothed(part, 32.0) for part in [slab(mat), wedge(mat)] + flaps + fittings(mat) + set_]
    moving, still = {}, []
    for key in L.keyboard():
        cap = key_solid(key, mat)
        if key.name in L.PRESSES:
            moving[f"key_{key.name}"] = (cap, Vector())
        else:
            still.append(cap)
    floppy = smoothed(disk(mat), 35.0)
    seat = Vector(L.DISK["seat"])
    floppy.location = seat
    parts = dict(moving, button=(button, Vector()), disk=(floppy, seat))

    solids = whole + still + [cap for cap, _ in moving.values()] + [button]
    shade(solids, solids, reach=60.0, strength=0.8, ground=0.0)
    shade([glass, floppy], [], strength=0.0)
    finish("samcoupe", join(whole + still + [glass], "samcoupe"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "SAM Coupé", shaded=True)


if __name__ == "__main__":
    main()
