"""The console theme's Coleco ADAM system model (godot/themes/console/models/systems/adam.glb): the memory console with its digital data
drive, the keyboard in front of it with a hand controller in its holder, and a television on it showing the word processor it starts in.

Built in Blender from the real machine's measurements (adam_layout.py has them, and the photographs they come from). The console is one
rounded case on a narrower foot, taupe in front and white behind; its two windows, the cartridge slot and the switches' wells are cut
into it, and the drive's door is a part of its own with the cage that takes the data pack behind it. The keyboard is a wedge in two
halves with a shallow tray, each row of keys with its own height and lean. The vents, the seams and the sockets are printed: cut ones
would break up in the grid. adam_devices.py makes the controller, its holder and cord, the television and the data pack. relief.shade()
bakes how much of the sky each corner sees. The printing is one texture drawn by adam_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/adam.mp4, drawn by adam_video.py), starting it again each time the clip loops
(A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the word processor.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH, then the model spec's fit) holding the
set; the set holding the drive's door (which holds the data pack, in its place, shrunk to nothing), EJECT, the COMPUTER RESET switch and
the controller's knob, key 1 and fire button.

The `focused` clip (10 s, looping; its timing is adam_layout.py's, which the video follows frame for frame): EJECT lets the door fall
open, a data pack goes in and the door is shut; COMPUTER RESET starts its game (Pylon Patrol, which is made up), played on the
controller. Then the pack comes out, and the switch brings the word processor back. The keyboard's light is red, as it is lit in Coleco's
own picture; the drive's, which no photograph shows, is left out.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/adam_print.py artifacts/adam
    python tools/console-models/adam_video.py godot/themes/console/videos/adam.mp4
    blender -b --factory-startup --python tools/console-models/adam.py -- artifacts/adam godot/themes/console/models/systems/adam.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adam_layout as L  # noqa: E402
from adam_devices import controller, cord, data_pack, holder, lying, printed, television, tint  # noqa: E402
from amiga import rounded, solid, tap  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from colecovision import diced, spread  # noqa: E402
from mega_drive_cartridge import boolean, box, join  # noqa: E402
from relief import shade  # noqa: E402

TILT_YAW = -14.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 33.0    # degrees about the horizontal: the top tips up towards the viewer
SLOPE = math.radians(L.TILT)


# ---- The memory console ----------------------------------------------------------------------------------------------

def height(y):
    """The console's top at y back."""
    return L.TOP[0] + (L.TOP[1] - L.TOP[0]) * y / L.DEPTH


def window(x0, x1, y, mat):
    """A window's sloping frame, cut into what faces the viewer at y."""
    (z0, z1), (wide, deep) = L.WINDOW_Z, L.FRAME

    def ring(d, back):
        return [(x, y + back, z) for x, z in ((x0 - d, z0 - d), (x1 + d, z0 - d), (x1 + d, z1 + d), (x0 - d, z1 + d))]
    return solid("window", [ring(wide * 2, -deep), ring(0.0, deep)], mat)


def glazed(obj, x0, x1, mat):
    """The window's frame a little lighter than the front round it, its glass printed."""
    low, high = L.WINDOW_Z
    inside = lambda c: x0 - 3.0 < c.x < x1 + 3.0 and low - 3.0 < c.z < high + 3.0  # noqa: E731
    tint(obj, mat, "band", lambda c, n: inside(c) and 0.05 < c.y < L.FRAME[1] - 0.05)
    return facing(obj, mat, lambda c, n: inside(c) and n.y < -0.9 and c.y > L.FRAME[1] - 0.1)


def facing(obj, mat, keep):
    return printed(obj, mat, "front", -L.HALF, 103.0, L.HALF + 50.0, 104.0 - L.LOW, lambda co: (co.x, co.z), keep)


def shell(mat):
    """The console's body, its edges eased, and what is let into it: the drive's bay, the other window, the slot and the switches' wells."""
    def level(inset, z, r=11.0):
        return [(x, y, z(y) if callable(z) else z) for x, y in rounded(0.0, L.DEPTH / 2, 2 * (L.HALF - inset), L.DEPTH - 2 * inset, r, 4)]
    body = solid("console", [level(2.6, L.LOW), level(1.0, L.LOW + 2.4), level(0.0, L.SEAM), level(1.2, lambda y: height(y) - 13.0),
                             level(2.4, lambda y: height(y) - 6.0), level(4.6, lambda y: height(y) - 2.2), level(8.2, lambda y: height(y) - 0.4),
                             level(12.0, height)], mat)
    boolean(body, box("bay", *L.DOORS[:2], -6.0, L.BAY, *L.DOOR_Z, mat))
    boolean(body, window(*L.WINDOWS[1], 0.0, mat))
    boolean(body, box("slot", *L.SLOT["x"], *L.SLOT["y"], L.TOP[0] - L.SLOT["deep"], 130.0, mat))
    for reset in L.RESETS:
        boolean(body, box("reset", *reset["x"], *reset["y"], L.TOP[0] - L.SLIDER["deep"], 130.0, mat))
    return diced(body, spread(-L.HALF, L.HALF, 24.0), [6.0, L.BAND, *spread(L.BAND, L.DEPTH, 24.0)], [L.SEAM])


def case(mat):
    """The console's body, printed on every side, its hollows in their own tones."""
    body, w, d, tall = shell(mat), L.HALF, L.DEPTH, 104.0 - L.LOW
    tint(body, mat, "band")
    tint(body, mat, "front", lambda c, n: n.y < -0.6)
    printed(body, mat, "top", -w, d, 2 * w, d, lambda co: (co.x, co.y), lambda c, n: n.z > 0.55)
    facing(body, mat, lambda c, n: n.y < -0.6 and c.x < 50.0 and c.y < 14.0)
    printed(body, mat, "right", 0.0, 103.0, d, tall, lambda co: (co.y, co.z), lambda c, n: n.x > 0.6 and c.x > w - 14.0)
    printed(body, mat, "left", 0.0, 103.0, d, tall, lambda co: (d - co.y, co.z), lambda c, n: n.x < -0.6 and c.x < 14.0 - w)
    printed(body, mat, "back", -w, 103.0, 2 * w, tall, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.6 and c.y > d - 14.0)
    (x0, x1), (z0, z1) = L.DOORS[:2], L.DOOR_Z
    bay = lambda c: x0 - 0.1 < c.x < x1 + 0.1 and 0.1 < c.y < L.BAY + 0.1 and z0 - 0.1 < c.z < z1 + 0.1  # noqa: E731
    tint(body, mat, "inside", lambda c, n: bay(c) and (abs(n.y) < 0.5 or c.y > 20.0))
    tint(body, mat, "line", lambda c, n: bay(c) and c.y < 6.0 and abs(n.y) < 0.5)          # what shows round the shut door
    tint(body, mat, "slot", lambda c, n: 60.0 < c.x < 210.0 and 29.0 < c.y < 57.0 and 90.0 < c.z < height(c.y) - 0.3)
    return smoothed(glazed(body, *L.WINDOWS[1], mat), 32.0)


def foot(mat):
    """The narrower step the console stands on, the slits and the keyboard's socket printed on its front."""
    k = L.SKIRT
    y0, y1 = k["y"]
    step = solid("foot", [[(x, y, z) for x, y in ((-h, y0 + i), (h, y0 + i), (h, y1 - i), (-h, y1 - i))]
                          for h, i, z in ((k["foot"], 5.0, 0.0), (k["head"], 0.0, L.LOW + 1.0))], mat)
    diced(step, (45.0, 212.0), (), (16.0,))
    tint(step, mat, "skirt")
    return printed(step, mat, "vents", 45.0, 16.0, 167.0, 16.0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.6 and 45.0 < c.x < 212.0 and c.z < 16.0)


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def deck_print(obj, mat, keep):
    """The keyboard's print, square to its slope."""
    return printed(obj, mat, "deck", -191.0, 136.0, 382.0, 170.0, lambda co: L.on_deck(*co), keep)


UP = Vector((0.0, -math.sin(SLOPE), math.cos(SLOPE)))


def keyboard_case(mat):
    """The keyboard's two halves, the tray let into the top one, and the block it stands on."""
    half, (u0, u1), thick = L.KB_HALF, L.KB_U, L.THICK

    def ring(inset, h, r=7.0):
        return [L.place(x, u, h(u) if callable(h) else h) for x, u in rounded(0.0, (u0 + u1) / 2, 2 * (half - inset), u1 - u0 - 2 * inset, r, 3)]
    foot = lambda u: -thick["top"] - thick["front"] - (thick["back"] - thick["front"]) * (u - u0) / (u1 - u0)  # noqa: E731
    upper = solid("upper", [ring(0.0, -thick["top"]), ring(0.6, -2.6), ring(2.0, -0.7), ring(4.6, 0.0)], mat)
    t = L.TRAY
    (a, b), s = t["u"], t["slope"]
    tray = [[L.place(x, u, h) for x, u in ((-t["x"] + i, a + i), (t["x"] - i, a + i), (t["x"] - i, b - i), (-t["x"] + i, b - i))]
            for i, h in ((s, -t["deep"]), (0.0, 0.0), (0.0, 9.0))]
    boolean(upper, solid("tray", tray, mat))
    diced(upper, spread(L.KB_AT[0] - half, L.KB_AT[0] + half, 24.0), spread(L.place(0, u0)[1], L.place(0, u1)[1], 14.0))
    tint(upper, mat, "side")
    deck_print(upper, mat, lambda c, n: n.dot(UP) > 0.6)
    lower = tint(solid("lower", [ring(3.0, foot), ring(0.5, -thick["top"] + 0.01)], mat), mat, "low")
    x, y0, y1 = L.KB_AT[0], L.place(0, u0)[1] + 14.0, L.place(0, u1)[1] - 12.0
    block = tint(solid("block", [[(x + p * (half - 16.0), y, 0.0 if low else L.KB_AT[2] + (y - L.KB_AT[1]) * math.tan(SLOPE) - 14.0)
                                  for p, y in ((-1, y0), (1, y0), (1, y1), (-1, y1))] for low in (True, False)], mat), mat, "low")
    return [smoothed(upper, 40.0), smoothed(lower, 40.0), block]


def key_solid(key, mat):
    """A key: a square foot, its sides sloping in to a top that leans as its row does, printed."""
    x0, x1, u0, u1, top = L.key_top(key)
    k, u = L.KEY, L.FIRST - L.U * key.row
    f0, f1, g0, g1 = key.x0 + k["gap"], key.x1 - k["gap"], u - L.U / 2 + k["gap"], u + L.U / 2 - k["gap"]
    if key.name == "RETURN":
        return finished_key(return_key(mat, (f0, f1, g0, g1), (x0, x1, u0, u1), top), key, mat)

    def ring(a0, a1, c0, c1, r, h):
        return [L.place(x, y, h(y)) for x, y in rounded((a0 + a1) / 2, (c0 + c1) / 2, a1 - a0, c1 - c0, r, 2)]
    rings = [ring(f0, f1, g0, g1, 1.0, lambda y: k["foot"]), ring(x0 - 0.5, x1 + 0.5, u0 - 0.6, u1 + 0.4, 1.7, lambda y: top(y) - 0.7),
             ring(x0 + 0.3, x1 - 0.3, u0 + 0.3, u1 - 0.3, 1.5, top)]
    return finished_key(solid("key", rings, mat), key, mat)


def return_key(mat, foot, top, high):
    """RETURN, two rows deep, its upper part one unit wide: an L."""
    k, middle = L.KEY, high((top[2] + top[3]) / 2)

    def ell(edges, i, h):
        a0, a1, c0, c1 = edges
        left, back = a1 - L.U + 2 * k["gap"] + 2 * i, c1 + L.U
        return [L.place(x, y, h) for x, y in ((a0, c0), (a1, c0), (a1, back), (left, back), (left, c1), (a0, c1))]
    x0, x1, u0, u1 = top
    return solid("key", [ell(foot, 0.0, k["foot"]), ell((x0 - 0.5, x1 + 0.5, u0 - 0.6, u1 + 0.4), k["side"] - 0.5, middle - 0.7),
                         ell((x0 + 0.3, x1 - 0.3, u0 + 0.3, u1 - 0.3), k["side"] + 0.3, middle)], mat)


def finished_key(cap, key, mat):
    tint(cap, mat, key.colour + "side")
    deck_print(cap, mat, lambda c, n: n.dot(UP) > 0.8)
    return smoothed(cap, 40.0)


# ---- What moves in the console ---------------------------------------------------------------------------------------

def door(mat):
    """The drive's door, its window in it, and the cage behind it, as it stands shut; it turns about its hinge."""
    (x0, x1, _), (z0, z1), (c0, c1), deep, high = L.DOORS, L.DOOR_Z, L.CAGE["x"], L.CAGE["deep"], L.CAGE["high"]
    panel = box("door", x0 + 0.2, x1 - 0.2, 0.0, 4.4, z0 + 0.4, z1 - 0.2, mat)
    boolean(panel, window(*L.WINDOWS[0], 0.0, mat))
    diced(panel, spread(x0, x1, 24.0), (), spread(z0, z1, 20.0))
    tint(panel, mat, "cage")
    facing(panel, mat, lambda c, n: n.y < -0.6 and c.y < 0.1)
    glazed(panel, *L.WINDOWS[0], mat)
    cage = [box("cage", a, b, 4.0, deep, z0 + 2.4, high, mat) for a, b in ((c0 - 1.6, c0), (c1, c1 + 1.6))]
    cage.append(box("cage", c0, c1, 4.0, deep, z0 + 1.0, z0 + 2.4, mat))
    part = join([panel] + [tint(side, mat, "cage") for side in cage], "door")
    hinge = Vector(((x0 + x1) / 2, *L.HINGE))
    part.data.transform(Matrix.Translation(-hinge))
    return part, hinge


def eject(mat):
    x0, x1, y0, y1 = L.EJECT
    part = box("eject", x0, x1, y0, y1, 96.0, height(9.0) + 0.7, mat)
    return tint(part, mat, "line")


def slider(reset, mat):
    """A reset switch in its well: a thumb piece with a ridge across it."""
    (x0, x1), (y0, y1), z = reset["x"], L.SLIDER["y"], L.TOP[0] - L.SLIDER["deep"]
    piece = tint(box("slider", x0 + 0.6, x1 - 0.6, y0, y1, z - 1.0, z + 2.0, mat), mat, "band")
    ridge = tint(box("ridge", x0 + 0.6, x1 - 0.6, y0 + 1.0, y0 + 3.4, z + 1.0, z + 4.2, mat), mat, "cage")
    return join([piece, ridge], "slider")


# ---- The focused clip ------------------------------------------------------------------------------------------------

LIFT = 74.0                      # how far up the open door's slope the data pack waits


def door_at(f):
    """How far open the drive's door is (0 to 1): it falls, bouncing a little at the end, and is pushed shut."""
    return max(back_out(phase(f, a, b), 1.1) * (1 - smooth(phase(f, c, d))) for a, b, c, d in L.DOOR)


def pack_pose(f):
    """The data pack against its seat in the door."""
    (a, b, c, d), (o0, o1, o2, o3) = L.PACK_IN, L.PACK_OUT
    if f < a or f >= o3:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < c:
        return Pose(z=LIFT, scale=max(HIDDEN, back_out(phase(f, a, b), 1.4)))
    if f < o0:
        return Pose(z=LIFT * (1 - smooth(phase(f, c, d))))
    if f < o2:
        return Pose(z=LIFT * smooth(phase(f, o0, o1)))
    return Pose(z=LIFT, scale=max(HIDDEN, 1 - ease_in(phase(f, o2, o3))))


def stick(f):
    """The knob's lean: it follows the ship's turns."""
    if not L.GAME <= f < L.OVER:
        return 0.0
    return max(-1.0, min(1.0, (L.steer(f + 1) - L.steer(f - 1)) / 5.0))


def lightened(obj, keep, least):
    """The corners keep(place) accepts hold less shade: at least that much of their colour shows."""
    layer = obj.data.color_attributes.active_color
    for loop in obj.data.loops:
        if keep(obj.matrix_world @ obj.data.vertices[loop.vertex_index].co):
            colour = layer.data[loop.index].color
            layer.data[loop.index].color = (*[max(least, v) for v in colour[:3]], 1.0)


def timeline(f):
    side = lying().to_3x3() @ Vector((1.0, 0.0, 0.0))
    pushed = 1.5 * max(tap(f, f0, 1) for f0 in (L.START - 3, *[shot - 3 for shot in L.SHOTS]))
    down = L.place(0.0, 0.0, -1.0)
    press = (Vector(down) - Vector(L.place(0.0, 0.0))) * tap(f, L.LOADED + 12)
    return dict(door=Pose(pitch=L.OPEN * door_at(f)), pack=pack_pose(f), eject=Pose(z=-1.4 * max(tap(f, f0) for f0 in L.EJECTS)),
                reset=Pose(y=-L.SLIDER["travel"] * max(tap(f, f0) for f0 in L.RESET)), knob=Pose(roll=13.0 * stick(f)),
                fire=Pose(*(side * pushed)), key_1=Pose(*press))


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.7),
                  dict(print=load("adam_print.png"), video=load("adam_screen.png")))
    mat = m["print"]

    set_, glass = television(mat, m["video"])
    still, moving = controller(mat)
    whole = [case(mat), foot(mat)] + keyboard_case(mat) + [key_solid(key, mat) for key in L.keyboard()] + holder(mat) + still + cord(mat) + set_
    whole.append(slider(L.RESETS[1], mat))
    flap, hinge = door(mat)
    flap.location = hinge
    reset, button, tape = slider(L.RESETS[0], mat), eject(mat), data_pack(mat)
    for part, at in moving.values():
        part.location = at
    seat = Vector(L.PACK["seat"]) - hinge
    parts = dict(moving, door=(flap, hinge), eject=(button, Vector()), reset=(reset, Vector()), pack=(tape, seat, "door"))

    solids = whole + [flap, reset, button] + [part for part, _ in moving.values()]
    shade(solids, solids, reach=60.0, strength=0.8, ground=0.0)
    flat = lying().inverted()
    for part in (still[0], moving["key_1"][0]):                # the controller's keys, at the bottom of their windows
        lightened(part, lambda co: -4.5 < (flat @ co).z < -1.0 and abs((flat @ co).x) < 27.5 and -36.5 < (flat @ co).y < 36.5, 0.86)
    shade([glass, tape], [], strength=0.0)
    finish("adam", join(whole + [glass], "adam"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "ADAM", shaded=True)


if __name__ == "__main__":
    main()
