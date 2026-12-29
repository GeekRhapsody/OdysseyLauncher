"""The console theme's PC-98 system model (godot/themes/console/models/systems/pc98.glb): an NEC PC-9801VM (1985) with NEC's PC-KD852 colour
display on it and its keyboard in front.

Built in Blender from the real machines' measurements (pc98_layout.py has them, and the photographs they come from). The unit is its
steel lid, its plastic front, the raised plate in it, and its foot set back under it; each drive's front has its slot and its hollows cut
out and its lever standing on it. pc98_devices.py builds the display, the keyboard, its cord and the disk. relief.shade() bakes how much of
the sky each corner sees. The printing is one texture drawn by pc98_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/pc98.mp4, drawn by pc98_video.py), starting it again each time the clip loops
(A6 Card videos); otherwise, and where there's no decoder, it shows its own texture: the made-up game being played.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer, the top
tipped up; then the model spec's fit) holding the set; the set holding the disk (shrunk to nothing), drive 1's lever and its light, the power
lamp, POWER, and the keys the clip presses.

The `focused` clip (11.2 s, looping; its timing is pc98_layout.py's, which the video follows frame for frame): the game's played on the arrows
and RETURN; drive 1's lever turns up, the disk comes out and POWER goes off; the disk slides in again, the lever turns down to shut it, POWER
goes on, the drive's light flickers, the space bar starts the game from its title, and it's played again.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/pc98_print.py artifacts/made-up-games artifacts/pc98
    python tools/console-models/pc98_video.py artifacts/made-up-games godot/themes/console/videos/pc98.mp4
    blender -b --factory-startup --python tools/console-models/pc98.py -- artifacts/pc98 godot/themes/console/models/systems/pc98.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc98_devices as D  # noqa: E402
import pc98_layout as L  # noqa: E402
from amiga import rounded, solid  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from pc98_devices import printed, tint  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402

TILT_YAW = -17.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 27.0    # degrees about the horizontal: the top tips up towards the viewer
DEEP = 34.0          # how far back the drives' fronts are solid


# ---- The unit --------------------------------------------------------------------------------------------------------

def front_print(obj, mat, keep):
    """The faces keep accepts, printed with the unit's front."""
    return printed(obj, mat, "front", L.FRONT_BOX, lambda co: (co.x, co.z), keep)


def lid(mat):
    """The steel lid, its long edges rounded."""
    u = L.UNIT
    (x0, x1), z0, z1 = u["x"], u["foot"], u["high"]
    outline = rounded((x0 + x1) / 2, (z0 + z1 - 0.5) / 2, x1 - x0 - 1.0, z1 - z0 - 0.5, u["corner"], 3)
    part = solid("lid", [[(x, y, z) for x, z in outline] for y in (u["seam"] - 1.0, u["back"])], mat)
    grid(part, 60.0, "xy")
    tint(part, mat, "lid")
    tint(part, mat, "lid_top", lambda c, n: n.z > 0.5)
    printed(part, mat, "side", L.SIDE_BOX, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.95)
    printed(part, mat, "back", L.BACK_BOX, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.9)
    return smoothed(part, 32.0)


def front(mat):
    """The plastic front: its upper part, drawn in towards its face; the plate raised on it, the drives' bays cut through; its foot."""
    u, b = L.UNIT, L.BEZEL
    (x0, x1), z1 = u["x"], u["high"]
    middle = (x0 + x1) / 2

    def ring(y, inset, r):
        foot = b["foot"]                                   # no rounding under it: no light comes from below, and it would go to dashes
        return [(x, y, z) for x, z in rounded(middle, (foot + z1 - inset) / 2, x1 - x0 - 2 * inset, z1 - inset - foot, r, 4)]
    upper = solid("bezel", [ring(b["face"], b["inset"] + 1.8, 5.0), ring(b["face"] + 1.6, b["inset"], 6.0), ring(u["seam"], 0.0, 5.0)], mat)
    px0, px1, pz0, pz1, r = L.PLATE
    edge = lambda y, inset: [(x, y, z) for x, z in rounded((px0 + px1) / 2, (pz0 + pz1 - inset) / 2, px1 - px0 - 2 * inset, pz1 - pz0 - inset, r, 3)]  # noqa: E731
    plate = solid("plate", [edge(0.0, 0.9), edge(0.9, 0.0), edge(b["face"] + 1.0, 0.0)], mat)
    foot = box("skirt", x0 + 3.0, x1 - 3.0, L.SKIRT, u["seam"] + 1.0, u["foot"], b["foot"] + 2.0, mat)
    bevel(foot, 1.5, segments=1)
    for part in (upper, plate):
        for z in L.DRIVE_FEET:
            boolean(part, box("bay", L.DRIVE_X[0], L.DRIVE_X[1], -9.0, 40.0, z, z + L.DRIVE["high"], mat))
    grid(upper, 60.0, "x")
    grid(plate, 24.0, "xz")                                # so that the baked shade stays where it falls
    for part in (upper, plate, foot):
        tint(part, mat, "case_side")
        tint(part, mat, "case_top", lambda c, n: n.z > 0.6)
        front_print(part, mat, lambda c, n: n.y < -0.8)
    return [smoothed(part, 32.0) for part in (upper, plate, foot)]


def drive(mat, foot):
    """A drive's front: its slot, the scoop at the slot's left, and the hollows over and under it that the fingers and the lever go into."""
    d, (x0, x1) = L.DRIVE, L.DRIVE_X
    face = box("drive", x0, x1, 0.0, DEEP, foot, foot + d["high"], mat)
    at = lambda a: x0 + a  # noqa: E731
    s0, s1 = foot + d["slot"][0], foot + d["slot"][1]
    boolean(face, box("slot", at(3.0), x1 - 3.0, -5.0, DEEP - 4.0, s0, s1, mat))
    a, b = d["scoop"]
    boolean(face, prism_x("scoop", [(-1.0, s0 - 6.0), (6.0, s0 + 0.2), (6.0, s1 - 0.2), (-1.0, s1 + 1.8)], at(a), at(b), mat))
    a, b = d["pocket"]
    boolean(face, prism_x("lower", [(-2.0, foot + d["lower"][0]), (4.0, foot + d["lower"][0] + 1.6), (7.0, s0 + 0.2), (-2.0, s0 + 0.2)], at(a), at(b), mat))
    boolean(face, box("upper", at(a), at(d["upper_to"]), -2.0, 5.0, s1 - 0.2, foot + d["upper"][1], mat))
    a, b = d["right"]
    boolean(face, prism_x("right", [(-1.0, s0 - 6.0), (6.0, s0 + 0.2), (6.0, s1 - 0.2), (-1.0, s1 + 1.8)], at(a), at(b), mat))
    tint(face, mat, "drive")
    front_print(face, mat, lambda c, n: n.y < -0.3 and c.y < 8.0)
    tint(face, mat, "case_top", lambda c, n: n.z > 0.9)
    tint(face, mat, "drive_dark", lambda c, n: c.y > 8.0 or s0 + 0.3 < c.z < s1 - 0.3)
    return face


def lever(mat):
    """A drive's lever, open: its hub's middle at its origin, its arm to the right."""
    v = L.LEVER
    r, tip = v["r"], v["long"]
    outline = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(80, 281, 20)]
    outline += [(tip * 0.45, -4.6), (tip - 2.0, -2.7), (tip, -1.0), (tip, 4.6), (tip - 1.6, 6.4), (tip * 0.4, 7.1)]
    middle = (sum(x for x, _ in outline) / len(outline), sum(z for _, z in outline) / len(outline))
    ring = lambda y, k: [(middle[0] + (x - middle[0]) * k, y, middle[1] + (z - middle[1]) * k) for x, z in outline]  # noqa: E731
    part = tint(solid("lever", [ring(-v["out"] - v["back"], 0.88), ring(-v["out"] - v["back"] + 1.4, 1.0), ring(-v["back"], 1.0)], mat), mat, "lever")
    stem = tint(solid("stem", [[(5.0 * math.cos(math.radians(a)), y, 5.0 * math.sin(math.radians(a))) for a in range(0, 360, 30)] for y in (-v["back"] - 1.0, 5.5)], mat),
                mat, "drive")
    return join([smoothed(part, 40.0), smoothed(stem, 40.0)], "lever")


def lever_at(foot):
    a, b = L.LEVER["at"]
    return Vector((L.DRIVE_X[0] + a, 0.0, foot + b))


def lamp(mat, x, z, w, h, y, name):
    """A lit light over its lens, its middle at its origin."""
    return tint(box("lamp", -w / 2, w / 2, -0.5, 0.4, -h / 2, h / 2, mat), mat, name), Vector((x, y, z))


def power(mat):
    x0, x1, z0, z1 = L.POWER
    middle = Vector(((x0 + x1) / 2, L.SKIRT, (z0 + z1) / 2))
    part = box("power", x0 - middle.x, x1 - middle.x, -3.4, 2.0, z0 - middle.z, z1 - middle.z, mat)
    bevel(part, 0.8, segments=1)
    return tint(part, mat, "power"), middle


def feet(mat):
    u = L.UNIT
    return [tint(box("foot", x - 11.0, x + 11.0, y - 11.0, y + 11.0, u["foot"] - L.FEET, u["foot"] + 0.5, mat), mat, "foot") for x in (-165.0, 165.0) for y in (52.0, 305.0)]


# ---- The focused clip ------------------------------------------------------------------------------------------------

def lever_shut(f):
    """How far down drive 1's lever is: 1 shut (its rest here: the game runs from the disk), 0 open."""
    return 1 - smooth(phase(f, *L.OPENS)) + smooth(phase(f, *L.SHUTS))


def disk_out(f):
    """How far out of the drive the disk is, how far it's lifted, and its size."""
    far = L.DISK["size"] + L.DISK["wait"]
    a, b, c = L.DISK_OUT
    d, e, g, h = L.DISK_IN
    if a - 4 <= f < c:                                   # it springs out a little as the lever opens, then it's drawn out
        out = 14.0 * back_out(phase(f, a - 4, a)) + (far - 14.0) * smooth(phase(f, a, b))
        return out, 24.0 * ease_in(phase(f, b, c)), max(HIDDEN, 1 - phase(f, b, c))
    if d <= f < h:
        return far * (1 - smooth(phase(f, g, h))), 0.0, max(HIDDEN, back_out(phase(f, d, e), 1.2))
    return 0.0, 0.0, HIDDEN


def tapped(f, f0):
    """A press at f0: down in two frames, held, back up in three."""
    return smooth(phase(f, f0 - 2, f0)) * (1 - smooth(phase(f, f0 + 2, f0 + 5)))


def timeline(f):
    out, lift, size = disk_out(f)
    reading = any(a <= f < b and (f * 7) % 11 > 3 for a, b in L.READS)
    on = f < L.OFF or f >= L.ON
    poses = {"disk": Pose(y=-out, z=lift, scale=size), "lever": Pose(roll=90.0 * lever_shut(f)), "drive_light": Pose(scale=1.0 if reading else HIDDEN),
             "power_lamp": Pose(scale=1.0 if on else HIDDEN), "power": Pose(y=2.4 * max(tapped(f, L.OFF), tapped(f, L.ON)))}
    for name, spans in L.presses().items():
        down = max(smooth(phase(f, a - 2, a)) * (1 - smooth(phase(f, b, b + 2))) for a, b in spans)
        poses["key_" + name] = Pose(z=-3.4 * down)
    return poses


def evened(obj, k, keep):
    """One baked shade, k, on the faces keep(centre, normal) accepts: shaded, an edge under a pixel wide breaks into dashes."""
    layer = obj.data.color_attributes.active_color
    for face in obj.data.polygons:
        if keep(face.center, face.normal):
            for i in face.loop_indices:
                layer.data[i].color = (k, k, k, 1.0)


def lit_from_above(obj, foot, z0, z1):
    """Lets the baked light fall off from z1 down to foot of it at z0: flat sides would otherwise come out one even tone."""
    layer = obj.data.color_attributes.active_color
    for corner, colour in zip(obj.data.loops, layer.data):
        z = obj.data.vertices[corner.vertex_index].co.z
        k = foot + (1 - foot) * smooth(min(1.0, max(0.0, (z - z0) / (z1 - z0))))
        colour.color = tuple(k * v for v in colour.color[:3]) + (1.0,)


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.4),
                  dict(print=load("pc98_print.png"), video=load("pc98_screen.png")))
    mat = m["print"]

    top, fronts, drives = lid(mat), front(mat), [drive(mat, foot) for foot in L.DRIVE_FEET]
    moving_lever, still_lever = lever(mat), lever(mat)
    still_lever.data.transform(Matrix.Translation(lever_at(L.DRIVE_FEET[1])))
    screen, glass = D.display(mat, m["video"])
    board, keys, pressed = D.keyboard(mat)
    whole = [top] + fronts + drives + [still_lever] + feet(mat) + screen + board + [D.cord(mat)]
    d, (x0, _), foot = L.DRIVE, L.DRIVE_X, L.DRIVE_FEET[0]
    a, b, w, h = d["light"]
    slot = foot + sum(d["slot"]) / 2
    x, z, lw, lh = L.LAMP
    parts = {"disk": (D.disk(mat), Vector((L.DISK["x"], L.DISK["inside"], slot))), "lever": (moving_lever, lever_at(foot)),
             "drive_light": lamp(mat, x0 + a, foot + b, w, h, -0.7, "red"), "power_lamp": lamp(mat, x, z, lw, lh, -0.1, "green"), "power": power(mat), **pressed}
    for obj, where in parts.values():
        obj.location = where
    pushed = [part for part, _ in pressed.values()]
    solids = whole + keys + pushed + [moving_lever, parts["power"][0]]
    table = L.UNIT["foot"] - L.FEET
    shade([part for part in whole if part is not top] + [moving_lever, parts["power"][0]], solids, reach=70.0, strength=0.75, ground=table)
    shade([top], [part for part in solids if part is not fronts[0]], reach=70.0, strength=0.6, ground=table)     # the front's back edge would blacken its own
    shade(keys + pushed, solids, reach=24.0, strength=0.5, ground=table)       # gentler: dark gaps between keys break up in the grid
    evened(fronts[0], 0.86, lambda c, n: n.y > -0.8 and c.y < 5.0)
    evened(fronts[1], 0.9, lambda c, n: n.y > -0.8)
    lit_from_above(top, 0.84, L.UNIT["foot"], L.UNIT["high"])
    for part in screen[:2]:
        lit_from_above(part, 0.86, L.UNIT["high"], L.UNIT["high"] + L.DISPLAY["high"] * L.SHOWN)
    shade([glass, parts["disk"][0], parts["drive_light"][0], parts["power_lamp"][0]], [], strength=0.0)
    finish("pc98", join(whole + keys + [glass], "pc98"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "PC-98", shaded=True)


if __name__ == "__main__":
    main()
