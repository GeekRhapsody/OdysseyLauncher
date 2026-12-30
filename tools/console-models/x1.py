"""The console theme's Sharp X1 system model (godot/themes/console/models/systems/x1.glb): Sharp's first X1, the CZ-800C of 1982 in Rose Red,
with its keyboard in front of it and its CZ-800D display television on top.

Built in Blender from the real machine's measurements (x1_layout.py has them, and the photographs they come from). The computer is a box that
narrows a little to its foot under a lid, whose front strip slopes; its cassette deck, a door hinged at its foot with a smoked window and the
tape counter, opens on the deck behind it. x1_devices.py makes the keyboard, its cord, the display and the cassette. The vents, the lines and
the sockets are printed: cut ones would break up in the grid. relief.shade() bakes how much of the sky each corner sees. The printing is one
texture drawn by x1_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the theme's
video for it there (godot/themes/console/videos/x1.mp4, drawn by x1_video.py), starting it again each time the clip loops (A6 Card videos);
otherwise, and where there's no decoder, it shows its own texture, the game.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH; then the model spec's fit) holding the set;
the set holding the deck's door (with the cassette in it, and what shows of one through its window), the EJECT and power buttons, the red
POWER sign, and the keys the clip presses.

The `focused` clip (11.6 s, looping; its timing is x1_layout.py's, which the video follows frame for frame): a game (Skylance, which is made
up) is played on the keypad's arrows and the space bar; EJECT goes down, the door opens, the cassette comes out and goes back in, and the door
shuts; the computer is switched off and on, C answers the start-up program's question, and the game loads from the cassette and starts.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/x1_print.py artifacts/x1
    python tools/console-models/x1_video.py godot/themes/console/videos/x1.mp4
    blender -b --factory-startup --python tools/console-models/x1.py -- artifacts/x1 godot/themes/console/models/systems/x1.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x1_layout as L  # noqa: E402
from amiga import held, solid, tap  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from pc98 import evened  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402
from x1_devices import board, cassette, cord, display, flat_keys, keys, printed, tint  # noqa: E402

TILT_YAW = -17.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 26.0    # degrees about the horizontal: the top tips up towards the viewer
PRESSED = {"C": "key_c", "space": "key_space", "pad up": "pad_up", "pad down": "pad_down", "pad left": "pad_left", "pad right": "pad_right"}
PIVOT = Vector((0.0, 0.0, L.DOOR["z"][0] + 0.1))        # the door's hinge


# ---- The computer ----------------------------------------------------------------------------------------------------

def from_front(obj, mat, keep, at=Vector()):
    """Printed with the computer's front; at: where obj's origin is in the set."""
    return printed(obj, mat, "front", -L.HALF, 106.0, 2 * L.HALF, 95.0, lambda co: (co.x + at.x, co.z + at.z), keep)


def roof(y):
    """The lid's top: a sloping strip in front of the crease, nearly level behind it."""
    f = L.FRONT
    rise = L.HIGH - 0.9 - f["top"]
    return f["top"] + rise * y / f["crease"] if y < f["crease"] else L.HIGH - 0.9 * (L.DEPTH - y) / (L.DEPTH - f["crease"])


def unit(mat):
    """The computer's case: its body, open for the deck, and the lid over it; its base."""
    f = L.FRONT
    foot = L.HALF - f["lean"]
    ring = lambda half, y0, y1, z: [(x, y, z(y) if callable(z) else z) for x, y in ((half, y0), (half, y1), (-half, y1), (-half, y0))]  # noqa: E731
    body = solid("unit", [ring(foot, 0.0, L.DEPTH - 1.0, f["foot"]), ring(L.HALF - 0.2, 0.0, L.DEPTH - 1.0, f["lid"])], mat)
    (x0, x1), (z0, z1) = L.DECK["x"], L.DECK["z"]
    boolean(body, box("deck", x0, x1, -5.0, L.DECK["deep"], z0, z1, mat))
    a, b, c, d = L.POWER["hole"]
    boolean(body, box("hole", a, b, -5.0, 5.0, c, d, mat))
    lid = solid("lid", [ring(L.HALF, -0.8, L.DEPTH, f["lid"]), ring(L.HALF, -0.8, L.DEPTH, lambda y: roof(max(0.0, y)) - 1.0),
                        ring(L.HALF - 0.7, 0.2, L.DEPTH - 0.7, lambda y: roof(max(0.0, y)))], mat)
    bm = bmesh.new()
    bm.from_mesh(lid.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=0.01, plane_co=(0.0, f["crease"], 0.0), plane_no=(0.0, 1.0, 0.0))
    for v in bm.verts:
        if abs(v.co.y - f["crease"]) < 0.01 and v.co.z > f["lid"] + 1.0:
            v.co.z = roof(f["crease"]) - (1.0 if abs(v.co.x) > L.HALF - 0.3 else 0.0)
    bm.to_mesh(lid.data)
    bm.free()
    grid(body, 48.0, "xz")
    grid(lid, 48.0, "xy")
    inside = lambda c: x0 - 0.1 < c.x < x1 + 0.1 and 0.02 < c.y < L.DECK["deep"] + 0.1 and z0 - 0.1 < c.z < z1 + 0.1  # noqa: E731
    for part in (body, lid):
        tint(part, mat, "side")
        tint(part, mat, "under", lambda c, n: n.z < -0.7 and c.z < f["lid"] - 1.0)
        printed(part, mat, "back", -L.HALF, 106.0, 2 * L.HALF, 95.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7)
        from_front(part, mat, lambda c, n: n.y < -0.5 and c.y < 1.0)
        printed(part, mat, "top", -L.HALF, L.DEPTH, 2 * L.HALF, L.DEPTH, lambda co: (co.x, co.y), lambda c, n: n.z > 0.7 and c.z > f["lid"] + 1.0)
    tint(body, mat, "inner", lambda c, n: inside(c))
    printed(body, mat, "inner", x0, z1, x1 - x0, z1 - z0, lambda co: (co.x, co.z), lambda c, n: inside(c) and n.y < -0.9)
    tint(body, mat, "hole", lambda n_, n: a - 0.1 < n_.x < b + 0.1 and c - 0.1 < n_.z < d + 0.1 and 0.02 < n_.y < 5.1)
    base = tint(box("base", -foot + 7.0, foot - 7.0, 8.0, L.DEPTH - 8.0, 5.0, f["foot"] + 0.5, mat), mat, "under")
    feet = [tint(box("foot", x - 13.0, x + 13.0, y - 9.0, y + 9.0, 0.0, 5.5, mat), mat, "foot") for x in (-160.0, 160.0) for y in (30.0, 300.0)]
    return [smoothed(body, 30.0), smoothed(lid, 30.0), base] + feet


def door(mat):
    """The deck's door, its hinge at its origin: its face with the brow and the ledge either side of the window, and the holder behind it."""
    d, h = L.DOOR, PIVOT
    (x0, x1), (z0, z1), (low, high) = d["x"], d["z"], d["ledge"]
    s, t = d["sunk"], d["thick"]
    face = prism_x("door", [(0.0, z0), (t, z0), (t, z1), (1.2, z1), (0.0, z1 - 1.0), (0.0, d["brow"]), (s, d["brow"]), (s, high), (0.0, low)], x0, x1, mat)
    grid(face, 48.0, "x")
    tint(face, mat, "side")
    from_front(face, mat, lambda c, n: n.y < -0.3 or (n.z > 0.3 and c.y < s and c.z < d["brow"]))
    tint(face, mat, "groove", lambda c, n: n.z < -0.5 and c.z > low)
    parts = [smoothed(face, 25.0)]
    back = t + 15.6
    for name, a, b, c, e, f, g in (("plate", -56.0, 58.0, t, t + 3.0, z0 + 3.0, z1 - 1.6), ("rail", -56.0, -51.0, t, back, 27.0, 84.0), ("rail", 53.0, 58.0, t, back, 27.0, 84.0),
                                   ("floor", -56.0, 58.0, t, back, 25.0, 30.9)):
        parts.append(tint(box(name, a, b, c, e, f, g, mat), mat, "pane"))
    for part in parts:
        part.data.transform(Matrix.Translation(-h))
    return join(parts, "door")


def window(mat):
    """What shows of the cassette through the door's window: a plate over it, hidden while there's none in the deck. Its middle at its origin."""
    a, b, c, e = L.WINDOW
    at = Vector(((a + b) / 2, L.DOOR["sunk"] - 0.25, (c + e) / 2))
    part = box("seen", a + 0.3, b - 0.3, at.y - 0.1, at.y + 0.1, c + 0.3, e - 0.3, mat)
    tint(part, mat, "pane")
    printed(part, mat, "seen", a, e, b - a, e - c, lambda co: (co.x, co.z), lambda c_, n: n.y < -0.9)
    part.data.transform(Matrix.Translation(-at))
    return part, at


def buttons(mat):
    """EJECT and the power switch, chrome, and the POWER sign lit in the black panel: each its middle at its origin, and where that is."""
    out = {}
    for name, (x0, x1, z0, z1), y0, y1 in (("eject", L.EJECT, -2.6, 2.0), ("switch", L.POWER["button"], -1.4, 4.0)):
        at = Vector(((x0 + x1) / 2, 0.0, (z0 + z1) / 2))
        part = box(name, x0 - at.x, x1 - at.x, y0, y1, z0 - at.z, z1 - at.z, mat)
        bevel(part, 0.8, segments=1)
        out[name] = (tint(part, mat, "chrome"), at)
    x0, x1 = L.SIGNS["x"][1]
    at = Vector(((x0 + x1) / 2, 0.0, L.SIGNS["rows"][0]))
    w, h = (x1 - x0) / 2, L.SIGNS["high"] / 2
    out["light"] = (tint(box("light", -w, w, -0.35, 0.2, -h, h, mat), mat, "lit"), at)
    return out


# ---- The focused clip ------------------------------------------------------------------------------------------------

def opening(f):
    """How far open the door is, from 0 to 1."""
    return back_out(phase(f, *L.OPEN), 1.1) if f < L.SHUT[0] else 1 - ease_in(phase(f, *L.SHUT))


def tape_pose(f):
    """The cassette against its seat in the open door: up out of it, turned to show its label, and gone; then there again and back in."""
    (a, b, c, d), (g, h, k, m) = L.TAPE_OUT, L.TAPE_IN
    if d <= f < g:
        away, size = 1.0, HIDDEN
    elif f < g:
        away, size = smooth(phase(f, a, b)), 1 - ease_in(phase(f, c, d))
    else:
        away, size = 1 - smooth(phase(f, k, m)), back_out(phase(f, g, h), 1.3)
    turned = smooth(phase(away, 0.7, 1.0))
    return Pose(y=-14.0 * turned, z=L.CASSETTE["rise"] * away, pitch=-(L.DOOR["open"] + 20.0) * turned, scale=max(HIDDEN, size))


def pressed(down, high=3.2):
    """A key so far down, from 0 to 1: straight into its deck."""
    return Pose(y=high * down * math.sin(L.LEAN), z=-high * down * math.cos(L.LEAN))


def timeline(f):
    off, on = L.OFF, L.ON
    at_home = f < L.TAPE_OUT[0] + 5 or f >= L.TAPE_IN[3] - 5
    poses = {"door": Pose(pitch=L.DOOR["open"] * opening(f)), "cassette": tape_pose(f), "seen": Pose(scale=1.0 if at_home else HIDDEN),
             "eject": Pose(y=1.8 * tap(f, L.EJECTED - 2)), "switch": Pose(y=1.6 * max(tap(f, off - 3), tap(f, on - 3))), "light": Pose(scale=HIDDEN if off <= f < on else 1.0),
             "key_c": pressed(tap(f, L.ASKED - 3, 1)), "key_space": pressed(max(tap(f, at - 3, 1) for at in L.FIRE + (L.START,)))}
    for name, spans in (("up", L.UP), ("down", L.DOWN), ("left", L.LEFT_), ("right", L.RIGHT)):
        poses["pad_" + name] = pressed(held(f, spans))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def moved(obj, at):
    obj.data.transform(Matrix.Translation(at))
    return obj


def centred(obj):
    """obj with its middle at its origin, and where that was."""
    points = [v.co for v in obj.data.vertices]
    at = Vector([(min(p[i] for p in points) + max(p[i] for p in points)) / 2 for i in range(3)])
    return moved(obj, -at), at


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.7), dict(print=load("x1_print.png"), video=load("x1_screen.png")))
    mat = m["print"]

    place = Vector(L.AT["board"])
    still, moving = keys(mat, PRESSED)
    case = [moved(part, place) for part in board(mat) + flat_keys(mat) + still]
    computer = unit(mat)
    screen, glass = display(mat, m["video"])
    whole = case + computer + screen + [cord(mat)]
    parts = {}
    for name, node in PRESSED.items():
        key, at = centred(moving[name])
        parts[node] = (key, at + place)
    parts.update(buttons(mat))
    parts["door"] = (door(mat), PIVOT)
    tape, (seen, at) = cassette(mat), window(mat)
    for obj, where in parts.values():
        obj.location = where

    solids = whole + [spec[0] for spec in parts.values()]
    bpy.context.view_layer.update()                             # the shade takes them where they stand
    shade(solids, solids, reach=60.0, strength=0.8, ground=0.0)
    shade([glass, tape, seen, parts["light"][0]], [], strength=0.0)
    for part in case[1:3]:                                      # edges a pixel or two wide in the grid would come out as dark dashes
        evened(part, 0.88, lambda c, n: abs(n.z) < 0.7)
    evened(screen[0], 0.9, lambda c, n: n.z < -0.3 and c.y < L.AT["display"][1] + 4.0)
    evened(computer[1], 0.92, lambda c, n: n.y < -0.3 or n.z < -0.3)
    parts.update(cassette=(tape, Vector(L.CASSETTE["seat"]) - PIVOT, "door"), seen=(seen, at - PIVOT, "door"))
    finish("x1", join(whole + [glass], "x1"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "X1", shaded=True)


if __name__ == "__main__":
    main()
