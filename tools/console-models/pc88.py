"""The console theme's PC-88 system model (godot/themes/console/models/systems/pc88.glb): an NEC PC-8801mkII SR model 30 (1985) with NEC's
PC-KD852 colour display on it and its keyboard in front.

Built in Blender from the real machines' measurements (pc88_layout.py has them, and the photographs they come from). The unit is its
steel lid and base, its plastic front in one piece (its hood, its grey band, its lower bezel), the foot set back under it, and the feet
on its right side it stands up on; each drive's front has its slot, the mouth round it and the hollows for the lever and the fingers cut
out, its lever standing on it. pc88_devices.py builds the keyboard, its coiled cord and the disk, and places the PC-98 card's display.
relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by pc88_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/pc88.mp4, drawn by pc88_video.py), starting it again each time the clip loops
(A6 Card videos); otherwise, and where there's no decoder, it shows its own texture: the made-up game being played.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer, the top
tipped up; then the model spec's fit) holding the set; the set holding the disk (shrunk to nothing), drive 1's lever and its light, the
N88V2-MODE lamp, POWER, and the keys the clip presses.

The `focused` clip (11.6 s, looping; its timing is pc88_layout.py's, which the video follows frame for frame): the game's played with the space
bar; drive 1's lever turns up, the disk comes out and POWER goes off; the disk slides in again, the lever turns down to shut it, POWER
goes on, N88-BASIC starts, the drive's light flickers as it loads the game, the space bar starts it from its title, and it's played on
the arrows.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/pc88_print.py artifacts/made-up-games artifacts/pc88
    python tools/console-models/pc88_video.py artifacts/made-up-games godot/themes/console/videos/pc88.mp4
    blender -b --factory-startup --python tools/console-models/pc88.py -- artifacts/pc88 godot/themes/console/models/systems/pc88.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc88_devices as D  # noqa: E402
import pc88_layout as L  # noqa: E402
from amiga import rounded, solid  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from pc88_devices import printed, tint  # noqa: E402
from pc98 import evened, lamp, lit_from_above, tapped  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402

TILT_YAW = -17.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 28.0    # degrees about the horizontal: the top tips up towards the viewer
DEEP = 28.0          # how far back the drives' fronts are solid


# ---- The unit --------------------------------------------------------------------------------------------------------

def sided(obj, mat):
    """Prints the unit's two sides."""
    printed(obj, mat, "right", L.SIDE_BOX, lambda co: (co.y, co.z), lambda c, n: n.x > 0.95)
    return printed(obj, mat, "left", L.SIDE_BOX, lambda co: (L.SIDE_BOX[1] - co.y, co.z), lambda c, n: n.x < -0.95)


def lid(mat):
    """The steel lid and base, their long edges rounded."""
    u = L.UNIT
    outline = rounded(0.0, (u["foot"] + u["high"]) / 2, 2 * u["half"], u["high"] - u["foot"], 2.6, 3)
    part = solid("lid", [[(x, y, z) for x, z in outline] for y in (u["seam"] - 1.0, u["back"])], mat)
    grid(part, 58.0, "xy")
    tint(part, mat, "steel")
    sided(part, mat)
    printed(part, mat, "lid", L.LID_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    printed(part, mat, "back", L.BACK_BOX, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.9)
    return smoothed(part, 32.0)


def moulded(name, levels, half, corner, mat):
    """A front in plastic through its levels (height, how far back its face is, how far in its sides are), its upright corners rounded,
    back to the lid's edge."""
    back, rings = L.UNIT["seam"], []
    for z, face, inset in levels:
        w = half - inset
        r = min(corner, back - face - 0.5)
        arc = [(w - r + r * math.cos(math.radians(a)), face + r - r * math.sin(math.radians(a))) for a in (0, 22.5, 45, 67.5, 90)]
        rings.append([(x, y, z) for x, y in [(w, back)] + arc + [(-x, y) for x, y in reversed(arc)] + [(-w, back)]])
    return solid(name, rings, mat)


def front(mat):
    """The plastic front: its hood, its grey band with the drives' bays cut, its lower bezel; and the foot set back under it."""
    u, s, d = L.UNIT, L.SKIRT, L.DRIVES
    face = moulded("front", L.FRONT, u["half"], L.CORNER, mat)
    for x in d["x"]:
        boolean(face, box("bay", x, x + d["wide"], -9.0, 29.0, d["foot"], d["foot"] + d["high"], mat))
    foot = moulded("skirt", [(u["foot"], s["face"] + 1.0, 1.0), (u["foot"] + 1.4, s["face"], 0.0), (s["high"], s["face"], 0.0)], s["half"], s["corner"], mat)
    grid(face, 50.0, "x")
    grid(foot, 50.0, "x")
    band = lambda c: L.BAND[0] < c.z < L.BAND[1]  # noqa: E731
    tint(face, mat, "ivory_side")
    tint(face, mat, "band_side", lambda c, n: band(c))
    tint(face, mat, "ivory_top", lambda c, n: n.z > 0.6)
    tint(foot, mat, "skirt")
    for part in (face, foot):
        sided(part, mat)
        printed(part, mat, "front", L.FRONT_BOX, lambda co: (co.x, co.z), lambda c, n: n.y < -0.8)
    return [smoothed(part, 32.0) for part in (face, foot)]


def side_feet(mat):
    """The feet on its right side, two pairs, for standing it up; their slots and screws are printed."""
    out, (u, f) = [], (L.UNIT, L.SIDE_FEET)
    for y0, y1 in f["y"]:
        for z0, z1 in f["z"]:
            part = box("side_foot", u["half"] - 5.0, u["half"] + f["out"], y0, y1, z0, z1, mat)
            bevel(part, 1.6, segments=1)
            tint(part, mat, "ivory_side")
            tint(part, mat, "ivory", lambda c, n: n.y < -0.6)
            tint(part, mat, "ivory_top", lambda c, n: n.z > 0.6)
            out.append(sided(part, mat))
    return out


def drive(mat, x0):
    """A drive's front: its slot, the mouth bevelled round it, the lever's hollow and the fingers', deeper over the slot."""
    d, foot, high = L.DRIVE, L.DRIVES["foot"], L.DRIVES["high"]
    face = box("drive", x0, x0 + L.DRIVES["wide"], 0.0, DEEP, foot, foot + high, mat)
    a0, a1, b0, b1 = d["slot"]
    s0, s1 = foot + b0, foot + b1
    boolean(face, box("slot", x0 + a0, x0 + a1, -5.0, DEEP - 4.0, s0, s1, mat))
    m0, m1, n0, n1 = d["mouth"]
    ring = lambda y, a, b, c, e: [(x0 + a, y, foot + c), (x0 + b, y, foot + c), (x0 + b, y, foot + e), (x0 + a, y, foot + e)]  # noqa: E731
    boolean(face, solid("mouth", [ring(-0.4, m0, m1, n0, n1), ring(6.0, a0, a1, b0 + 0.1, b1 - 0.1)], mat))
    for (a0, a1, low, top), deep, over in ((d["lever"], 7.0, 5.0), (d["fingers"], 9.0, 11.0)):
        boolean(face, prism_x("ramp", [(-2.0, foot + low - 0.6), (deep, s0 + 0.2), (-2.0, s0 + 0.2)], x0 + a0, x0 + a1, mat))
        boolean(face, box("over", x0 + a0, x0 + a1, -2.0, over, s1 - 0.2, foot + top, mat))
    tint(face, mat, "hollow")
    tint(face, mat, "mouth", lambda c, n: n.z > 0.3 and c.y < 8.0 and c.z > s0 - 3.0)     # what's seen of the slot from above
    printed(face, mat, "front", L.FRONT_BOX, lambda co: (co.x, co.z), lambda c, n: n.y < -0.3 and c.y < 8.0)
    tint(face, mat, "drive_dark", lambda c, n: c.y > 9.5 and s0 - 0.1 < c.z < s1 + 0.1)
    return face


def lever(mat):
    """A drive's lever, open: its hub's middle at its origin, its arm to the right."""
    v = L.LEVER
    r, tip, (low, high) = v["r"], v["long"], v["arm"]
    outline = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(70, 271, 20)]
    outline += [(5.0, low - 0.2), (tip - 0.8, low), (tip, low + 0.8), (tip, high - 0.8), (tip - 0.8, high), (10.4, high)]
    middle = (sum(x for x, _ in outline) / len(outline), sum(z for _, z in outline) / len(outline))
    ring = lambda y, k: [(middle[0] + (x - middle[0]) * k, y, middle[1] + (z - middle[1]) * k) for x, z in outline]  # noqa: E731
    part = tint(solid("lever", [ring(-v["out"] - v["back"], 0.9), ring(-v["out"] - v["back"] + 1.2, 1.0), ring(-v["back"], 1.0)], mat), mat, "lever")
    tint(part, mat, "lever_top", lambda c, n: n.z > 0.5 or n.x < -0.5)         # what's uppermost when it's open, and when it's shut
    stem = tint(solid("stem", [[(4.0 * math.cos(math.radians(a)), y, 4.0 * math.sin(math.radians(a))) for a in range(0, 360, 30)] for y in (-v["back"] - 1.0, 5.5)], mat),
                mat, "drive")
    return join([smoothed(part, 40.0), smoothed(stem, 40.0)], "lever")


def lever_at(x0):
    a, b = L.LEVER["at"]
    return Vector((x0 + a, 0.0, L.DRIVES["foot"] + b))


def drive_light(mat):
    """Drive 1's light, lit: a round lens standing out of its front."""
    a, b, r = L.DRIVE["light"]
    circle = lambda y, k: [(k * r * math.cos(math.radians(t)), y, k * r * math.sin(math.radians(t))) for t in range(0, 360, 30)]  # noqa: E731
    return tint(solid("light", [circle(-1.0, 0.6), circle(-0.5, 1.0), circle(0.3, 1.0)], mat), mat, "red"), Vector((L.DRIVES["x"][1] + a, -0.1, L.DRIVES["foot"] + b))


def power(mat):
    x0, x1, z0, z1 = L.POWER
    middle = Vector(((x0 + x1) / 2, 1.2, (z0 + z1) / 2))
    part = box("power", x0 - middle.x, x1 - middle.x, -1.0, 3.0, z0 - middle.z, z1 - middle.z, mat)
    bevel(part, 0.5, segments=1)
    return tint(part, mat, "power"), middle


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


def timeline(f):
    out, up, size = disk_out(f)
    reading = any(a <= f < b and (f * 7) % 11 > 3 for a, b in L.READS)
    on = f < L.OFF or f >= L.ON
    poses = {"disk": Pose(y=-out, z=up, scale=size), "lever": Pose(roll=90.0 * lever_shut(f)), "drive_light": Pose(scale=1.0 if reading else HIDDEN),
             "mode_lamp": Pose(scale=1.0 if on else HIDDEN), "power": Pose(y=2.0 * max(tapped(f, L.OFF), tapped(f, L.ON)))}
    for name, spans in L.presses().items():
        down = max(smooth(phase(f, a - 2, a)) * (1 - smooth(phase(f, b, b + 2))) for a, b in spans)
        poses["key_" + name] = Pose(z=-3.4 * down)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.4),
                  dict(print=load("pc88_print.png"), video=load("pc88_screen.png")))
    mat = m["print"]

    top, fronts, drives = lid(mat), front(mat), [drive(mat, x0) for x0 in L.DRIVES["x"]]
    moving_lever, still_lever = lever(mat), lever(mat)
    still_lever.data.transform(Matrix.Translation(lever_at(L.DRIVES["x"][0])))
    screen, glass = D.display(mat, m["video"])
    board, keys, pressed = D.keyboard(mat)
    whole = [top] + fronts + drives + [still_lever] + side_feet(mat) + screen + board + [D.cord(mat)]
    x0, foot, (_, _, s0, s1) = L.DRIVES["x"][1], L.DRIVES["foot"], L.DRIVE["slot"]
    a0, a1, z, high = L.MODE_LAMP
    parts = {"disk": (D.disk(mat), Vector((x0 + L.DRIVES["wide"] / 2, L.DISK["inside"], foot + (s0 + s1) / 2))), "lever": (moving_lever, lever_at(x0)),
             "drive_light": drive_light(mat), "mode_lamp": lamp(mat, (a0 + a1) / 2, z, a1 - a0, high, -0.1, "green"), "power": power(mat), **pressed}
    for obj, where in parts.values():
        obj.location = where
    pushed = [part for part, _ in pressed.values()]
    solids = whole + keys + pushed + [moving_lever, parts["power"][0]]
    table = L.UNIT["foot"]
    shade([part for part in whole if part is not top] + [moving_lever, parts["power"][0]], solids, reach=70.0, strength=0.75, ground=table)
    shade([top], [part for part in solids if part is not fronts[0]], reach=70.0, strength=0.6, ground=table)     # the front's back edge would blacken its own
    shade(keys + pushed, solids, reach=24.0, strength=0.5, ground=table)       # gentler: dark gaps between keys break up in the grid
    evened(fronts[0], 0.92, lambda c, n: n.y < -0.3 and (c.z < 55.0 or c.z > 109.0))     # shaded, its thin joints would go to dashes in the grid
    lit_from_above(top, 0.84, L.UNIT["foot"], L.UNIT["high"])
    for part in screen[:2]:
        lit_from_above(part, 0.86, L.UNIT["high"], L.UNIT["high"] + L.P.DISPLAY["high"] * L.SHOWN)
    shade([glass, parts["disk"][0], parts["drive_light"][0], parts["mode_lamp"][0]], [], strength=0.0)
    finish("pc88", join(whole + keys + [glass], "pc88"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "PC-88", shaded=True)


if __name__ == "__main__":
    main()
