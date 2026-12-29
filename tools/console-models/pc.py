"""The console theme's IBM PC system model (godot/themes/console/models/systems/pc.glb): the IBM Personal Computer (5150, 1981)
with its Monochrome Display (5151) on it and its Model F keyboard in front.

Built in Blender from the real machines' measurements (pc_layout.py has them, and the photographs they come from). The unit is its
steel cover and its bezel, a loft from the leaning face back to the joint, the drives' bay cut into it; each drive is its front with
the finger recess cut out, the mouldings round its slot and the flap that shuts it. pc_devices.py builds the display, the keyboard,
its cord and the disk. relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by pc_print.py,
with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/pc.mp4, drawn by pc_video.py), starting it again each time the clip loops
(A6 Card videos); otherwise, and where there's no decoder, it shows its own texture: DOS's prompt under a disk's directory.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer,
the top tipped up; then the model spec's fit) holding the set; the set holding the disk (shrunk to nothing), drive A's flap and its
light, and the keys the clip presses.

The `focused` clip (11 s, looping; its timing is pc_layout.py's, which the video follows frame for frame): drive A's flap swings up,
a disk slides in and the flap comes down; MANOR is typed at DOS's prompt, the drive's light flickers, and the game's played on the
keypad's arrows; Esc leaves it, DIR lists the disk again, the flap goes up and the disk comes out.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/pc_print.py artifacts/made-up-games artifacts/pc
    python tools/console-models/pc_video.py godot/themes/console/videos/pc.mp4
    blender -b --factory-startup --python tools/console-models/pc.py -- artifacts/pc godot/themes/console/models/systems/pc.glb
"""

import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_devices as D  # noqa: E402
import pc_layout as L  # noqa: E402
from amiga import rounded, solid  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import boolean, box, join, prism_x  # noqa: E402
from pc_devices import printed, tint  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402

TILT_YAW = -15.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 25.0    # degrees about the horizontal: the top tips up towards the viewer


# ---- The unit --------------------------------------------------------------------------------------------------------

def outline(inset, r):
    """The unit's front seen square on, drawn in by inset."""
    u = L.UNIT
    return rounded(u["wide"] / 2, (u["foot"] + u["high"]) / 2, u["wide"] - 2 * inset, u["high"] - u["foot"] - 2 * inset, r, 4)


def bay(mat, foot_y, back):
    """What the drives' bay takes out: the opening down to the drives' fronts, then the drives' own place."""
    x0, x1, z0, z1, y = L.BAY
    ring = lambda at, d=0.0: [(x, at, z) for x, z in rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 - d, z1 - z0 - d, 3.0, 3)]  # noqa: E731
    return solid("bay", [ring(foot_y), ring(y)], mat), box("drives", L.DRIVES[0], L.DRIVES[1] + L.DRIVE["wide"], y - 1.0, back, *L.DRIVE["z"], mat)


def unit(mat):
    u = L.UNIT
    lean = lambda t, inset, r: [(x, u["lean"] * (z - u["foot"]) + t, z) for x, z in outline(inset, r)]  # noqa: E731
    bezel = solid("bezel", [lean(0.0, 3.4, 5.0), lean(0.9, 1.1, 7.0), lean(3.2, 0.0, u["corner"]),
                            [(x, u["seam"], z) for x, z in outline(0.0, u["corner"])]], mat)
    cover = solid("cover", [[(x, y, z) for x, z in outline(0.5, 7.0)] for y in (u["seam"] - 2.0, u["seam"] + 1.0, u["deep"])], mat)
    depth = u["seam"] + 24.0
    for part in (bezel, cover):
        for cutter in bay(mat, -20.0, depth):
            boolean(part, cutter)
    for part in (bezel, cover):
        grid(part, 60.0, "xy")
    x0, x1, z0, z1, y = L.BAY
    inside = lambda c: x0 - 0.2 < c.x < x1 + 0.2 and z0 - 0.2 < c.z < z1 + 0.2  # noqa: E731
    tint(bezel, mat, "case")
    tint(bezel, mat, "case_side", lambda c, n: abs(n.x) > 0.7)
    tint(bezel, mat, "case_top", lambda c, n: n.z > 0.7)
    printed(bezel, mat, "front", L.FRONT_BOX, lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and not inside(c))
    tint(bezel, mat, "bay", lambda c, n: inside(c) and n.y > -0.5 and c.y < y)
    tint(cover, mat, "cover")
    tint(cover, mat, "cover_top", lambda c, n: n.z > 0.5)
    printed(cover, mat, "back", L.BACK_BOX, lambda co: (u["wide"] - co.x, co.z), lambda c, n: n.y > 0.9)
    for part in (bezel, cover):
        tint(part, mat, "drive_dark", lambda c, n: inside(c) and y - 0.1 < c.y < depth + 0.1)
    s0, s1, sz0, sz1 = L.SWITCH
    plate = tint(box("plate", u["wide"] - 2.0, u["wide"] + 0.7, s0, s1, sz0, sz1, mat), mat, "black")
    printed(plate, mat, "switch", L.SWITCH_BOX, lambda co: (co.y, co.z), lambda c, n: n.x > 0.9)
    rocker = tint(prism_y([(0.0, 48.5), (3.2, 48.5), (4.8, 66.5), (0.0, 66.5)], u["wide"], 371.0, 388.0, mat), mat, "red")
    feet = [tint(box("foot", x - 9.0, x + 9.0, y - 9.0, y + 9.0, 0.0, u["foot"] + 1.0, mat), mat, "black")
            for x in (62.0, 438.0) for y in (80.0, 340.0)]
    return smoothed(bezel, 32.0), smoothed(cover, 32.0), [plate, rocker] + feet


def prism_y(profile, x, y0, y1, mat):
    """A solid from an (out from x, z) profile, from y0 back to y1."""
    return solid("prism", [[(x + a, y, z) for a, z in profile] for y in (y0, y1)], mat)


def drive(mat, x0):
    """A drive's front, its finger recess cut out, and the mouldings above and below its slot."""
    d, y = L.DRIVE, L.BAY[4]
    s0, s1 = d["scoop"]
    foot, top = d["scoop_z"]
    face = box("drive", x0, x0 + d["wide"], y, y + 23.0, *d["z"], mat)
    boolean(face, prism_x("scoop", [(y - 5.0, foot), (y, foot), (y + 21.0, foot + 27.0), (y + 21.0, top), (y - 5.0, top)], x0 + s0, x0 + s1, mat))
    tint(face, mat, "drive")
    printed(face, mat, "drive", L.DRIVE_BOX, lambda co: (co.x - x0, co.z), lambda c, n: n.y < -0.9 and c.y < y + 0.1)
    tint(face, mat, "drive_dark", lambda c, n: s0 - 0.1 < c.x - x0 < s1 + 0.1 and foot < c.z < top + 0.1 and c.y > y + 0.1)
    tint(face, mat, "drive_edge", lambda c, n: 0.3 < n.z < 0.95 and foot < c.z < foot + 28.0)
    (z0, z1), (a0, a1, s_foot, s_top) = d["band"], d["slot"]
    parts = [face]
    for x, w in ((0.0, s0), (s1, d["wide"] - s1)):
        upper = prism_x("band", [(y + 0.5, s_top), (y - 3.6, s_top), (y - 4.0, s_top + 0.6), (y - 4.0, z1 - 0.8), (y - 3.4, z1), (y + 0.5, z1)],
                        x0 + x, x0 + x + w, mat)
        parts.append(tint(upper, mat, "flap"))
        lower = prism_x("ledge", [(y + 0.5, z0), (y - 3.6, z0), (y - 4.0, z0 + 0.6), (y - 4.0, z0 + 2.2), (y + 0.5, s_foot + 1.2)],
                        x0 + x, x0 + x + w, mat)
        parts.append(tint(tint(lower, mat, "flap"), mat, "drive_edge", lambda c, n: n.z > 0.5))
    for x, w in ((0.0, a0), (a1, d["wide"] - a1)):
        parts.append(tint(box("end", x0 + x, x0 + x + w, y - 4.0, y + 0.5, z0 + 0.3, z1 - 0.3, mat), mat, "flap"))
    x, z = d["light"]
    parts.append(tint(D.dome("lens", mat, x0 + x, y, z, 2.1, 1.2), mat, "dull"))
    return parts


def flap(mat):
    """A drive's flap, down, about the pivot it swings on: a plate that shuts the recess and the lip that's pushed."""
    f, y = L.FLAP, L.BAY[4]
    back, height = f["pivot"]
    x0, x1 = f["x"]
    middle = (x0 + x1) / 2
    plate = box("plate", x0 - middle, x1 - middle, 0.6 - back, 2.6 - back, f["lip"][0] - height, f["top"] - height, mat)
    lip = prism_x("lip", [(0.8 - back, f["lip"][0] - height), (-f["out"] + 0.8 - back, f["lip"][0] - height), (-f["out"] - back, f["lip"][0] + 0.8 - height),
                          (-f["out"] - back, f["lip"][1] - 1.0 - height), (-f["out"] + 1.0 - back, f["lip"][1] - height),
                          (0.8 - back, f["lip"][1] - height)], x0 - middle, x1 - middle, mat)
    tint(plate, mat, "flap")
    tint(lip, mat, "flap")
    tint(lip, mat, "drive_edge", lambda c, n: n.z > 0.5)
    return join([plate, lip], "flap"), Vector((middle, y + back, height))


# ---- The focused clip ------------------------------------------------------------------------------------------------

def flap_up(f):
    """How far up drive A's flap is: 0 shut, 1 open."""
    (a, b), (c, d), (e, g), (h, i) = L.OPEN, L.SHUT, L.OPEN_AGAIN, L.SHUT_AGAIN
    return smooth(phase(f, a, b)) - smooth(phase(f, c, d)) + smooth(phase(f, e, g)) - smooth(phase(f, h, i))


def disk_out(f):
    """How far out of its place the disk is, and its size."""
    far = L.DISK["size"] + L.DISK["wait"]
    a, b, c, d = L.DISK_IN
    e, g, h = L.DISK_OUT
    if f < a or f >= h:                                  # waiting inside the drive: shrunk in front of it, it shows as a speck
        return 0.0, HIDDEN
    if f < c:
        return far, max(HIDDEN, back_out(phase(f, a, b), 1.2))
    if f < e:
        return far * (1 - smooth(phase(f, c, d))), 1.0
    return far * smooth(phase(f, e, g)), max(HIDDEN, 1 - phase(f, g, h))


def timeline(f):
    out, size = disk_out(f)
    reading = any(a <= f < b and (f * 7) % 11 > 3 for a, b in L.READS)
    poses = {"disk": Pose(y=-out, scale=size), "flap": Pose(pitch=-90.0 * flap_up(f)), "drive_light": Pose(scale=1.0 if reading else HIDDEN)}
    for name, spans in L.presses().items():
        down = max(smooth(phase(f, a - 2, a)) * (1 - smooth(phase(f, b, b + 2))) for a, b in spans)
        poses["key_" + name] = Pose(z=-3.4 * down)
    return poses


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
                  dict(print=load("pc_print.png"), video=load("pc_screen.png")))
    mat = m["print"]

    bezel, cover, fittings = unit(mat)
    drives = [part for x in L.DRIVES for part in drive(mat, x)]
    moving_flap, pivot = flap(mat)
    still_flap, _ = flap(mat)
    still_flap.data.transform(Matrix.Translation(pivot + Vector((L.DRIVES[1], 0.0, 0.0))))
    screen, glass = D.display(mat, m["video"])
    board, keys, pressed = D.keyboard(mat)
    whole = [bezel, cover] + fittings + drives + [still_flap] + screen + board + D.cord(mat)
    x, z = L.DRIVE["light"]
    lamp = tint(D.dome("lamp", mat, L.DRIVES[0] + x, L.BAY[4], z, 2.7, 2.0), mat, "lit")
    parts = {"disk": (D.disk(mat), Vector((L.DRIVES[0] + sum(L.DRIVE["scoop"]) / 2, L.BAY[4] + L.DISK["inside"], L.DISK["z"]))),
             "flap": (moving_flap, pivot + Vector((L.DRIVES[0], 0.0, 0.0))), "drive_light": (lamp, Vector((0.0, 0.0, 0.0))), **pressed}
    for obj, where in parts.values():
        obj.location = where
    pushed = [part for part, _ in pressed.values()]
    solids = whole + keys + pushed + [moving_flap]
    shade(whole + [moving_flap], solids, reach=70.0, strength=0.75, ground=0.0)
    shade(keys + pushed, solids, reach=24.0, strength=0.5, ground=0.0)       # gentler: dark gaps between keys break up in the grid
    lit_from_above(cover, 0.84, L.UNIT["foot"], L.UNIT["high"])
    lit_from_above(screen[0], 0.86, L.DISPLAY["at"][2], L.DISPLAY["at"][2] + L.DISPLAY["high"])
    shade([glass, parts["disk"][0], lamp], [], strength=0.0)
    finish("pc", join(whole + keys + [glass], "pc"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "IBM PC", shaded=True)


if __name__ == "__main__":
    main()
