"""The console theme's Thomson TO8 system model (godot/themes/console/models/systems/to8.glb): the TO8D, the TO8 with a 3.5-inch drive in its
right end, in front of Thomson's own colour monitor.

Built in Blender from the real machine's measurements (to8_layout.py has them, and the photographs they come from). The upper shell is a wedge
whose slope runs unbroken up its front and its left end; the keys are sunk in it, behind them a slightly raised strip has the lights, and over
the back half stands a flat cover with the vents, the blue and black strip and the cartridge lid. The lower shell is a rim that comes down
round the drive, over a narrower box with the sockets. Each key is a dished cap, or for the wide ones a low step with a cap on it. The vents,
the lid's gap, the sockets and the line between the shells are printed: cut ones would break up in the grid. to8_devices.py makes the monitor
on its stand and the floppy. relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by to8_print.py, with the
glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the theme's
video for it there (godot/themes/console/videos/to8.mp4, drawn by to8_video.py), starting it again each time the clip loops (A6 Card videos);
otherwise, and where there's no decoder, it shows its own texture, the start screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH; then the model spec's fit) holding the set;
the set holding the floppy (waiting in the drive, shrunk to nothing), the drive's eject button and light, the INIT button and the keys the
clip presses.

The `focused` clip (12.2 s, looping; its timing is to8_layout.py's, which the video follows frame for frame): a floppy slides into the drive,
B is pressed on the start screen, and the game (Montgolfière, which is made up) is flown with the arrow keys and started with the space bar.
Then the floppy pops out, and INIT brings the start screen back.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/to8_print.py artifacts/to8
    python tools/console-models/to8_video.py godot/themes/console/videos/to8.mp4
    blender -b --factory-startup --python tools/console-models/to8.py -- artifacts/to8 godot/themes/console/models/systems/to8.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import to8_layout as L  # noqa: E402
from amiga import held, rounded, solid, tap  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from commodore_64 import dished  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from pc98 import evened  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402
from to8_devices import floppy, monitor, printed, tint  # noqa: E402

TILT_YAW = -24.0     # degrees about the vertical: its right end, with the drive, comes towards the viewer
TILT_PITCH = 35.0    # degrees about the horizontal: the top tips up towards the viewer
SLOPE, LEAN = math.radians(L.TILT), math.radians(L.LEAN)
DECK = Matrix.Translation((0.0, L.DECK[0], L.DECK[1])) @ Matrix.Rotation(SLOPE, 4, "X")
PRESSED = ("B", "space", "up", "down", "right")


def from_above(obj, mat, keep):
    return printed(obj, mat, "top", -L.HALF, L.DEPTH, 2 * L.HALF, L.DEPTH, lambda co: (co.x, co.y), keep)


def sided(obj, mat):
    """The case's own printing: its right end, its back and its front; its left end is plain."""
    printed(obj, mat, "right", 0.0, 79.0, L.DEPTH, 79.0, lambda co: (co.y, co.z), lambda c, n: n.x > 0.7)
    printed(obj, mat, "back", -L.HALF, 76.0, 2 * L.HALF, 76.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > 255.0)
    return printed(obj, mat, "front", -L.HALF, 36.0, 2 * L.HALF, 36.0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.5 and c.y < 14.0)


# ---- The case --------------------------------------------------------------------------------------------------------

def plan(half, y0, y1, r, z):
    """A rounded plan, each point's height z(y): anticlockwise from its right side."""
    return [(x, y, z(y)) for x, y in rounded(0.0, (y0 + y1) / 2, 2 * half, y1 - y0, r, 3)]


def upper(mat):
    """The upper shell with its keys' well, the strip and the ledge behind them, and the cover."""
    half, back = L.HALF, L.DEPTH
    under = lambda d: lambda y: min(L.plane(y), 67.6) - d  # noqa: E731
    deck = solid("deck", [plan(half, 0.0, back, 3.0, L.seam), plan(half, 0.5, back, 3.2, lambda y: min(L.plane(y) - 4.6, 62.5)), plan(half - 0.5, 3.2, back - 3.6, 3.4, under(1.1)),
                          plan(half - 1.6, 4.4, back - 6.4, 3.4, under(0.0))], mat)
    cutter = solid("well", [[(x, b, h) for x, b in L.WELL] for h in (-9.0, 9.0)], mat)
    cutter.data.transform(DECK)
    boolean(deck, cutter)
    grid(deck, 27.0, "xy")
    x0, x1 = L.FKEYS["x"]
    y0, y1 = L.FKEYS["y"]
    boolean(deck, box("fwell", x0 - 1.0, x1 + 0.2, y0 - 0.6, y1 + 8.0, 40.0, 70.0, mat))
    (x0, x1), (y0, y1), (z0, z1) = L.STRIP["x"], L.STRIP["y"], L.STRIP["z"]
    strip = prism_x("strip", [(y0, 46.2), (y0, z0 - 0.5), (y0 + 0.5, z0), (y1, z1), (y1, 46.2)], x0, x1 - 0.3, mat)
    (x0, x1), (y0, y1), z = L.LEDGE["x"], L.LEDGE["y"], L.LEDGE["z"]
    ledge = prism_x("ledge", [(y0, 40.0), (y0, z - 0.4), (y1, z), (y1, 40.0)], x0, x1, mat)
    x0, x1 = L.COVER_X
    top_ = L.COVER[3][0], L.COVER[4][0]
    pulled = lambda i: [(y, z - (i if top_[0] - 2.0 < y < top_[1] + 3.0 else 0.0)) for y, z in L.COVER]  # noqa: E731
    cover = solid("cover", [[(x, y, z) for y, z in pulled(i)] for x, i in ((x0, 0.9), (x0 + 0.7, 0.0), (x1 - 0.7, 0.0), (x1, 0.9))], mat)
    grid(cover, 36.0, "x")
    parts = [deck, strip, ledge, cover]
    for part in parts:
        tint(part, mat, "side")
        sided(part, mat)
        from_above(part, mat, lambda c, n: n.z > 0.7)
    tint(cover, mat, "riser", lambda c, n: n.y < -0.5 and c.y < 150.0)
    tint(strip, mat, "riser", lambda c, n: n.y < -0.5)
    local = DECK.inverted()
    tint(deck, mat, "well", lambda c, n: (local @ c).z < -0.3 and 10.0 < c.y < 144.0 and abs(c.x) < 193.5)
    return parts


def lower(mat):
    """The lower shell: the rim, its part round the drive, and the box under it."""
    half, back = L.HALF, L.DEPTH
    rim = solid("rim", [plan(half - 2.6, 4.4, back - 1.6, 2.0, L.lip), plan(half - 0.4, 1.2, back - 0.2, 3.0, lambda y: L.lip(y) + 2.4), plan(half, 0.0, back, 3.0, L.seam)], mat)
    around = prism_x("surround", L.SURROUND, L.BOX["half"] - 4.0, half + 0.1, mat)
    under = prism_x("box", L.BOX["side"], -L.BOX["half"], L.BOX["half"], mat)
    parts = [rim, around, under]
    for part in parts:
        tint(part, mat, "rim")
        sided(part, mat)
        tint(part, mat, "under", lambda c, n: n.z < -0.5 or (n.y < -0.3 and part is under))
    return parts


def drive(mat):
    """The drive in its window: its front with the slot and the finger's recess, and its eject button, whose middle is at its origin."""
    d = L.DRIVE
    at = lambda u, v, x: (x, *L.drive_point(u, v))  # noqa: E731
    slab = lambda name, u0, u1, v0, v1, x0, x1: solid(name, [[at(u, v, x) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))] for x in (x0, x1)], mat)  # noqa: E731
    front = slab("bezel", -1.0, 105.0, -1.5, 34.0, 204.0, d["face"])
    for name, deep in (("slot", 5.0), ("recess", 6.5)):
        u0, u1, v0, v1 = d[name]
        boolean(front, slab(name, u0, u1 + (0.5 if name == "slot" else 0.0), v0, v1, d["face"] - deep, d["face"] + 4.0))
    tint(front, mat, "bezel")
    lean = Matrix.Rotation(-LEAN, 4, "X") @ Matrix.Translation((0.0, -L.WINDOW[0][0], -L.WINDOW[0][1]))
    printed(front, mat, "drive", 0.0, 35.0, 105.0, 35.0, lambda co: (lean @ co).yz, lambda c, n: n.x > 0.7 and c.x > d["face"] - 0.5)
    tint(front, mat, "hollow", lambda c, n: 205.0 < c.x < d["face"] - 0.5)
    u0, u1, v0, v1 = d["eject"]
    button = slab("eject", u0, u1, v0, v1, d["face"] - 3.0, d["face"] + 1.0)
    bevel(button, 0.5, segments=1)
    tint(button, mat, "eject")
    middle = Vector(at((u0 + u1) / 2, (v0 + v1) / 2, d["face"]))
    button.data.transform(Matrix.Translation(-middle))
    return smoothed(front, 30.0), (smoothed(button, 30.0), middle)


def init_button(mat):
    """The INIT button, its foot in the box's end at its origin."""
    (y, z), r = L.INIT["at"], L.INIT["r"]
    turns = [2 * math.pi * k / 18 for k in range(18)]
    part = solid("init", [[(x, q * math.cos(a), q * math.sin(a)) for a in turns] for x, q in ((-2.0, r), (L.INIT["out"] - 0.6, r), (L.INIT["out"], r - 0.7))], mat)
    return smoothed(tint(part, mat, "black"), 35.0), Vector((L.BOX["half"], y, z))


# ---- The keys --------------------------------------------------------------------------------------------------------

def cap(name, mat, foot, top_, high, low, colour, dish=0.7):
    """A key's cap on the deck: from foot (x0, x1, b0, b1) at the height low to its smaller top at high, dished."""
    def ring(t, inset=0.0):
        a, b, c, d = (p + (q - p) * t for p, q in zip(foot, top_))
        return [(x, y, low + (high - low) * t) for x, y in rounded((a + b) / 2, (c + d) / 2, b - a - 2 * inset, d - c - 2 * inset, 1.0 + 1.1 * t, 1)]
    part = solid(name, [ring(0.0), ring(1 - 0.8 / (high - low), -0.25), ring(1.0, 0.4)], mat)
    part = dished(part, dish) if dish else part
    tint(part, mat, colour + "side")
    return tint(part, mat, colour + "front", lambda c, n: n.y < -0.6)


def key_solid(key, mat):
    """A key, in the deck's frame: a cap, or a low step with a cap on it."""
    k, b, high = L.KEY, L.ROWS_B[key.row], L.TOPS_H[key.row]
    gap, half = k["gap"], L.U / 2
    if key.name == "space":
        foot = (key.x0 + gap, key.x1 - gap, b - 8.6, b + half - gap)
        return [cap("key", mat, foot, (key.x0 + 1.8, key.x1 - 1.8, b - 6.2, b + 6.8), high, k["foot"], "key", 0.0)]
    foot = (key.x0 + gap, key.x1 - gap, b - half + gap, b + half - gap)
    front, back = b - k["deep"] / 2 + k["up"], b + k["deep"] / 2 + k["up"]
    if key.cap is None:
        side = (L.U - k["top"]) / 2
        return [cap("key", mat, foot, (key.x0 + side, key.x1 - side, front, back), high, k["foot"], key.colour)]
    x0, x1 = key.cap, key.cap + k["top"]
    step = [[(x, y, h) for x, y in rounded((foot[0] + foot[1]) / 2, b, foot[1] - foot[0] - 2 * i, L.U - 2 * gap - 2 * i, 1.0, 1)] for h, i in ((k["foot"], 0.0), (k["step"], 0.5))]
    return [tint(solid("step", step, mat), mat, "step"),
            cap("key", mat, (x0 - 2.4, x1 + 2.4, front - 2.6, back + 1.4), (x0, x1, front, back), high, k["step"] - 0.3, key.colour)]


def enter(mat):
    """ENT, two rows deep and yellow."""
    gap, b0, b1 = L.KEY["gap"], L.ROWS_B[2] - L.U / 2, L.ROWS_B[3] + L.U / 2
    x0, x1 = L.ENTER_X, L.ENTER_X + L.U
    side = (L.U - L.KEY["top"]) / 2
    return cap("key", mat, (x0 + gap, x1 - gap, b0 + gap, b1 - gap), (x0 + side, x1 - side, b0 + 4.0, b1 - 2.0), 8.2, L.KEY["foot"], "yellow", 1.0)


def function_keys(mat):
    """The five flat function keys, and the labels' strip in front of them."""
    f, out = L.FKEYS, []
    (x0, x1), (y0, y1), (z0, z1) = f["x"], f["y"], f["z"]
    pitch = (x1 - x0) / f["count"]
    for k in range(f["count"]):
        a = x0 + pitch * k
        key = prism_x("fkey", [(y0, 44.0), (y0, z0 - 0.5), (y0 + 0.5, z0), (y1, z1), (y1, 44.0)], a + 0.4, a + pitch - 0.4, mat)
        tint(key, mat, "keyside")
        out.append(tint(key, mat, "keyfront", lambda c, n: n.y < -0.6))
    a, b = L.LABELS["x"]
    c, d = L.LABELS["b"]
    label = box("labels", a, b, c, d, -7.0, L.LABELS["h"], mat)
    label.data.transform(DECK)
    out.append(tint(label, mat, "label"))
    return [from_above(part, mat, lambda c, n: n.z > 0.85) for part in out]


def keyboard(mat):
    """The keys on the deck: those that stay still, and the ones the clip presses, by their nodes' names."""
    still, moving = [enter(mat)], {}
    for key in L.keyboard():
        parts = key_solid(key, mat)
        if key.name in PRESSED:
            moving["key_" + key.name] = parts
        else:
            still += parts
        if key.name == "CAPS":
            printed(parts[0], mat, "caps", L.LEFT_X, L.TOPS_H[1], L.U, 10.0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.6)
    for part in still + [p for parts in moving.values() for p in parts]:
        part.data.transform(DECK)
        smoothed(from_above(part, mat, lambda c, n: n.z > 0.85), 38.0)
    for name, parts in moving.items():
        moving[name] = join(parts, name) if len(parts) > 1 else parts[0]
        moving[name].name = name
    return still, moving


# ---- The focused clip ------------------------------------------------------------------------------------------------

EDGE = L.HALF + L.DISK["length"] / 2 - L.SEAT[0]             # the floppy's leading edge level with the case's end
MOUTH, OUT, POP = EDGE + 2.0, EDGE + 26.0, 24.0              # just outside the slot; where it appears; how far it's pushed out
LIFT, TIP = 30.0, 30.0                                       # it appears above the slot, tipped to show the viewer its label


def disk_pose(f):
    """The floppy: appears beside the drive showing its label, levels at the slot and slides in; later the drive pushes it out, and it's
    drawn out, lifted and gone."""
    a, b, c, d, e = L.DISK_IN
    o0, o1, o2, o3, o4 = L.DISK_OUT
    if f < a or f >= o4:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < b:
        return Pose(x=OUT, z=LIFT, pitch=TIP, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b), 1.4))
    if f < d:
        t = smooth(phase(f, c, d))
        return Pose(x=OUT + (MOUTH - OUT) * t, z=LIFT * (1 - t), pitch=TIP * (1 - t))
    if f < o0:
        return Pose(x=MOUTH * (1 - smooth(phase(f, d, e))))
    if f < o1:
        return Pose(x=POP * back_out(phase(f, o0, o1), 1.6))
    if f < o2:
        return Pose(x=POP + (OUT - POP) * smooth(phase(f, o1, o2)))
    t, gone = smooth(phase(f, o2, o3)), phase(f, o3, o4)
    return Pose(x=OUT, z=LIFT * t + 12.0 * ease_out(gone), pitch=TIP * t, scale=max(HIDDEN, 1 - ease_in(gone)))


def pressed(down, high=3.0):
    """A key so far down, from 0 to 1: straight into the deck."""
    return Pose(y=high * down * math.sin(SLOPE), z=-high * down * math.cos(SLOPE))


def timeline(f):
    reading = any(a <= f < b for a, b in L.READS) and (f // 4) % 5 != 3
    poses = {"floppy": disk_pose(f), "eject": Pose(x=-1.2 * tap(f, L.EJECT - 3, 1)), "init": Pose(x=-2.4 * tap(f, L.RESET - 3, 1)),
             "drive_light": Pose(scale=1.0 if reading else HIDDEN), "key_B": pressed(tap(f, L.PRESS_B - 3, 1)), "key_space": pressed(tap(f, L.START - 3, 1))}
    for name, spans in (("up", L.UP), ("down", L.DOWN), ("right", L.RIGHT)):
        poses["key_" + name] = pressed(held(f, spans))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def light(name, mat, x, colour):
    """A light in the strip, lit: a thin plate. The drive's lies over the dark one that's printed there."""
    y, (w, h) = L.LIGHTS, L.LIGHT
    rise = (L.STRIP["z"][1] - L.STRIP["z"][0]) / (L.STRIP["y"][1] - L.STRIP["y"][0])
    z = L.STRIP["z"][0] + (y - L.STRIP["y"][0]) * rise
    corners = ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))
    return tint(solid(name, [[(a, b, b * rise + up) for a, b in corners] for up in (-0.4, 0.25)], mat), mat, colour), Vector((x, y, z))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.7), dict(print=load("to8_print.png"), video=load("to8_screen.png")))
    mat = m["print"]

    still, moving = keyboard(mat)
    tops, shells = upper(mat), lower(mat)
    hole = solid("window", [[(x, y, z) for y, z in L.WINDOW] for x in (212.0, 230.0)], mat)
    for part in (tops[0], tops[1], tops[3], shells[0], shells[1]):
        cut = hole.copy()
        cut.data = hole.data.copy()
        bpy.context.scene.collection.objects.link(cut)
        boolean(part, cut)
    bpy.data.objects.remove(hole)
    for part in tops + shells:
        tint(part, mat, "hollow", lambda c, n: 211.9 < c.x < L.HALF - 0.3 and 150.0 < c.y < 270.0 and c.z > 24.0 and abs(n.z) < 0.999 and in_window(c))
        smoothed(part, 32.0)
    front, eject = drive(mat)
    set_, glass = monitor(mat, m["video"])
    power, at = light("power", mat, L.LIGHT_X[0], "green")
    power.data.transform(Matrix.Translation(at))
    whole = tops + shells + [front, power] + still + function_keys(mat) + set_
    parts = {name: (obj, Vector()) for name, obj in moving.items()}
    parts.update(eject=eject, init=init_button(mat))
    seat = Vector(L.SEAT)
    disk = floppy(mat)
    disk.data.transform(Matrix.Rotation(LEAN, 4, "X"))
    late = dict(floppy=(disk, seat), drive_light=light("drive_light", mat, L.LIGHT_X[1], "red"))
    for obj, at in list(parts.values()) + list(late.values()):
        obj.location = at

    solids = whole + [spec[0] for spec in parts.values()]
    shade(solids, solids, reach=60.0, strength=0.8, ground=0.0)
    shade([glass] + [spec[0] for spec in late.values()], [], strength=0.0)
    evened(shells[0], 0.92, lambda c, n: n.y < -0.3 or abs(n.x) > 0.7)       # an edge a pixel or two wide in the grid would come out as dashes
    evened(shells[1], 0.7, lambda c, n: True)                                  # the thin rim under the black drive, the same
    evened(tops[0], 0.95, lambda c, n: n.y < -0.3 and c.y < 14.0)
    parts.update(late)
    finish("to8", join(whole + [glass], "to8"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "TO8", shaded=True)


def in_window(c):
    """Whether a face's middle is on the edge of the drive's window, or in it."""
    a = Matrix.Rotation(-LEAN, 4, "X") @ (c - Vector((0.0, *L.WINDOW[0])))
    return -1.0 < a.y < 105.0 and -1.0 < a.z < 34.0


if __name__ == "__main__":
    main()
