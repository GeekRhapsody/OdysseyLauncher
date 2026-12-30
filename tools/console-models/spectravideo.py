"""The console theme's Spectravideo system model (godot/themes/console/models/systems/spectravideo.glb): Spectravideo's SV-318, its red
joystick beside its keys, with a small white television behind it showing its start-up screen.

Built in Blender from the real machine's measurements (spectravideo_layout.py has them, and the photographs they come from). The case is two
shells: the upper one's deck rises to a kink and goes on flat, its walls leaning in, over the lower one's tub, narrower and cut away in
front; the line between them follows the deck. The raised part behind has the cartridge slot's lower strip in it, and in that the sunk frame
round the slot's sprung door. The keys are flat caps with a dark gap round each. The panel's grooves, the vents and the sockets are printed:
cut ones would break up in the grid. spectravideo_devices.py makes the joystick, the cartridge and the television on its stand. relief.shade() bakes how
much of the sky each corner sees. The printing is one texture drawn by spectravideo_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/spectravideo.mp4, drawn by spectravideo_video.py), starting it again each time the
clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the start-up screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the joystick's end towards the viewer, the
top tipped up; then the model spec's fit) holding the set; the set holding the cartridge (waiting in the slot, shrunk to nothing), the
slot's door, the power switch, the POWER ON light, the stick and the space bar.

The `focused` clip (10 s, looping; its timing is spectravideo_layout.py's, which the video follows frame for frame): the computer is
switched off, as its manual asks, a cartridge goes down through the door, its label to the front, and it's switched on again. The cartridge
starts by itself (Comet Courier, which is made up); the space bar begins it and fires, and the stick flies the ship. Then it's switched off,
the cartridge comes out, and the start-up screen returns.

Three materials (print, gloss, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/spectravideo_print.py artifacts/spectravideo
    python tools/console-models/spectravideo_video.py godot/themes/console/videos/spectravideo.mp4
    blender -b --factory-startup --python tools/console-models/spectravideo.py -- artifacts/spectravideo godot/themes/console/models/systems/spectravideo.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spectravideo_layout as L  # noqa: E402
from amiga import held, rounded, solid  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from pc98 import evened  # noqa: E402
from relief import lathe, shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402
from spectravideo_devices import cartridge, from_above, pad, printed, stick, television, tint  # noqa: E402

TILT_YAW = -20.0     # degrees about the vertical: the joystick's end comes towards the viewer
TILT_PITCH = 34.0    # degrees about the horizontal: the top tips up towards the viewer


# ---- The case --------------------------------------------------------------------------------------------------------

def outline(half, y0, y1, front, behind):
    """A plan with rounded corners, front and behind their radii, with a point at the kink on each side: anticlockwise from the right."""
    points = [(half, L.KINK)]
    for qx, qy, a0, r in ((1, 1, 0, behind), (-1, 1, 90, behind), (-1, -1, 180, front), (1, -1, 270, front)):
        if a0 == 180:
            points.append((-half, L.KINK))
        ox, oy = qx * (half - r), (y1 if qy > 0 else y0) - qy * r
        points += [(ox + r * math.cos(math.radians(a0 + 22.5 * k)), oy + r * math.sin(math.radians(a0 + 22.5 * k))) for k in range(5)]
    return points


def kinked(name, rings, mat):
    """A solid through rings of outline()'s points, its two ends folded at the kink."""
    obj, n = solid(name, rings, mat), len(rings[0])
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    for start in (0, (len(rings) - 1) * n):
        a, b = bm.verts[start], bm.verts[start + 11]
        face = next(f for f in a.link_faces if b in f.verts)
        bmesh.utils.face_split(face, a, b)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def upper(mat):
    """The upper shell, with the lower one's rim: the deck, its eased edge and its leaning walls."""
    def level(inset, high, r=9.0):
        half = L.HALF - inset
        return [(x, y, high(y)) for x, y in outline(half, inset, L.DEPTH - inset, r, max(1.0, 3.0 - inset / 2))]
    seam, deck = L.seam, L.deck
    rings = [level(1.4, lambda y: seam(y) - L.LIP), level(0.2, lambda y: seam(y) - L.LIP + 0.8), level(0.0, seam),
             level(1.1, lambda y: deck(y) - 2.6), level(1.8, lambda y: deck(y) - 0.8), level(3.6, deck)]
    body = kinked("upper", rings, mat)
    grid(body, 12.0, "xy")
    tint(body, mat, "side")
    printed(body, mat, "right", 0.0, 80.0, L.DEPTH, 80.0, lambda co: (co.y, co.z), lambda c, n: n.x > 0.7)
    printed(body, mat, "back", -L.HALF, 80.0, 2 * L.HALF, 80.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7)
    printed(body, mat, "front", -L.HALF, 48.0, 2 * L.HALF, 22.0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.4 and n.z < 0.35 and c.y < 12.0)
    tint(body, mat, "under", lambda c, n: n.z < -0.3)
    return from_above(body, mat, lambda c, n: n.z > 0.7)


def tub(mat):
    """The lower shell under the rim, its front cut away, with the right side's sunk panel; and its four feet."""
    t = L.TUB
    (h0, h1), (f0, f1), (b0, b1), foot = t["half"], t["front"], t["back"], t["foot"]

    def level(k, high, grow=0.0):
        """k of the way from its foot to its top."""
        return [(x, y, high(y)) for x, y in outline(h0 + (h1 - h0) * k - grow, f0 + (f1 - f0) * k + grow, b0 + (b1 - b0) * k - grow, 6.0, 5.0)]
    body = kinked("tub", [level(0.0, lambda y: foot, 2.6), level(0.05, lambda y: foot + 1.8), level(1.0, lambda y: L.seam(y) - L.LIP + 0.4)], mat)
    a, b, low = L.SOCKETS["panel"]
    top = lambda y: L.seam(y) - 6.0  # noqa: E731
    boolean(body, prism_x("panel", [(a, low), (b, low), (b, top(b)), (L.KINK, top(b)), (a, top(a))], h0 - 0.6, h1 + 9.0, mat))
    tint(body, mat, "low")
    printed(body, mat, "right", 0.0, 80.0, L.DEPTH, 80.0, lambda co: (co.y, co.z), lambda c, n: n.x > 0.7)
    printed(body, mat, "back", -L.HALF, 80.0, 2 * L.HALF, 80.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7)
    tint(body, mat, "under", lambda c, n: n.y < -0.3 or n.z < -0.5)
    feet = []
    for x in (-L.FEET["x"], L.FEET["x"]):
        for y in L.FEET["y"]:
            rubber = tint(lathe("foot", [(L.FEET["r"] - 0.6, 0.0), (L.FEET["r"], foot + 1.0), (0.0, foot + 1.0)], mat, 16), mat, "rubber")
            rubber.data.transform(Matrix.Translation((x, y, 0.0)))
            feet.append(rubber)
    return [body] + feet


def raised(mat):
    """The raised part behind: its steep front, the slot's strip a little lower, and in it the frame that slopes in to the door's well."""
    s, p, f = L.STEP, L.POCKET, L.FUNNEL
    low, (z0, z1) = L.deck(200.0) - 18.0, s["high"]
    slope = (z1 - z0) / (s["back"] - s["front"])
    high = lambda y: z0 + slope * (y - s["front"])  # noqa: E731

    def level(half, y0, y1, r, z):
        return [(x, y, z(y) if callable(z) else z) for x, y in rounded(0.0, (y0 + y1) / 2, 2 * half, y1 - y0, r, 3)]
    foot = L.deck(200.0)
    lean = (s["front"] - s["foot"]) / (z0 - foot)
    rings = [level(s["half_foot"], s["foot"], L.DEPTH - 1.6, 2.5, low), level(s["half_foot"], s["foot"], L.DEPTH - 1.6, 2.5, foot)]
    for drop, inset in ((2.2, 0.0), (0.7, 0.5), (0.0, 2.0)):
        y0 = s["front"] - lean * drop + inset
        rings.append(level(s["half"] - inset, y0, s["back"] + 0.6 - inset, 2.5, lambda y, d=drop: high(y) - d))
    body = solid("raised", rings, mat)
    (x0, x1), drop, side = p["x"], p["drop"], p["lean"]
    # The strip runs right through from front to back; its cutter follows the raised part's own slopes, drop lower.
    strip = [[(x0 + side, y, high(y) - drop), (x1 - side, y, high(y) - drop), (x1 + side, y, high(y) + drop), (x0 - side, y, high(y) + drop)]
             for y in (s["foot"] - 20.0, s["back"] + 20.0)]
    boolean(body, solid("strip", strip, mat))
    level_at = high(165.0) - drop
    (fx0, fx1), (fy0, fy1), (dx0, dx1, dy0, dy1), deep = f["x"], f["y"], f["door"], f["deep"]
    ring = lambda a, b, c, d, z: [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]  # noqa: E731
    # Its slopes are cut on past the strip, twice as far, so that its edges are where they meet.
    frame = [ring(dx0, dx1, dy0, dy1, level_at - deep), ring(2 * fx0 - dx0, 2 * fx1 - dx1, 2 * fy0 - dy0, 2 * fy1 - dy1, level_at + deep)]
    boolean(body, solid("frame", frame, mat))
    boolean(body, box("well", dx0, dx1, dy0, dy1, level_at - f["well"], level_at - deep + 0.2, mat))
    grid(body, 12.0, "xy")
    tint(body, mat, "side")
    printed(body, mat, "back", -L.HALF, 80.0, 2 * L.HALF, 80.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > 205.0)
    from_above(body, mat, lambda c, n: n.z > 0.35)
    tint(body, mat, "step", lambda c, n: n.y < -0.35 and c.y < s["front"] + 1.5)
    tint(body, mat, "dim", lambda c, n: n.x < -0.3 and n.z > 0.2 and c.x < x1 + side)          # the strip's far wall, away from the lights
    inside = lambda c, m=0.05: dx0 - m < c.x < dx1 + m and dy0 - m < c.y < dy1 + m  # noqa: E731
    return tint(body, mat, "well", lambda c, n: inside(c) and c.z < level_at - deep + 0.1), level_at - deep


def door(mat, z):
    """The slot's sprung door, its hinge at its origin: a plate that fills the frame's foot."""
    x0, x1, y0, y1 = L.FUNNEL["door"]
    plate = box("door", x0 - 0.7, x1 + 0.7, y0 - 0.1 - y1, 0.9, -1.4, 0.0, mat)
    return tint(plate, mat, "door"), Vector((0.0, y1, z + 0.3))


# ---- The keys, the light and the switch ------------------------------------------------------------------------------

def cap(key, mat):
    """A key: a flat cap with sloping sides, printed on top."""
    (b0, b1), k = L.ROWS_B[key.row], L.KEY

    def ring(inset, h):
        return [L.place(x, b, h) for x, b in rounded((key.x0 + key.x1) / 2, (b0 + b1) / 2, key.x1 - key.x0 - 2 * inset, b1 - b0 - 2 * inset, k["r"], 1)]
    part = solid("key", [ring(0.0, -1.0), ring(k["inset"] - 0.25, k["high"] - 0.35), ring(k["inset"] + 0.25, k["high"])], mat)
    tint(part, mat, "keyside")
    return smoothed(from_above(part, mat, lambda c, n: n.z > 0.8), 30.0)


def power_light(mat):
    """The POWER ON light, lit, over its window."""
    at = Vector(L.place(133.2, 112.75, 0.05))
    lamp = tint(box("lamp", -2.7, 2.7, -1.25, 1.25, -0.5, 0.3, mat), mat, "red")
    lamp.data.transform(Matrix.Rotation(math.radians(L.DECK["tilt"]), 4, "X"))
    return lamp, at


def power_switch(mat):
    """The rocker in the right side's panel, on at its front end; its pivot at its origin."""
    y0, y1, z0, z1 = L.SOCKETS["switch"]
    half = (y1 - y0) / 2 - 0.8
    x = L.TUB["half"][0] - 0.6
    rocker = tint(box("switch", -3.0, 2.6, -half, half, z0 - (z0 + z1) / 2 + 0.6, (z1 - z0) / 2 - 0.6, mat), mat, "socket")
    bevel(rocker, 0.6, segments=1)
    return rocker, Vector((x, (y0 + y1) / 2, (z0 + z1) / 2))


# ---- The focused clip ------------------------------------------------------------------------------------------------

UP = 74.0                        # how far over its seat the cartridge waits, clear of the case
LEAN = 15.0                      # how far the stick is pushed over
ROCK = 7.0                       # how far the switch tips


def cart_pose(f):
    """The cartridge against its seat: over the slot with its label to the front, down into it; later drawn out and gone."""
    (a, b, c, d), (o0, o1, o2, o3) = L.CART_IN, L.CART_OUT
    if f < a or f >= o3:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < c:
        return Pose(z=UP, scale=max(HIDDEN, back_out(phase(f, a, b), 1.4)))
    if f < d:
        return Pose(z=UP * (1 - smooth(phase(f, c, d))))
    if f < o2:
        return Pose(z=UP * smooth(phase(f, o0, o1)))
    return Pose(z=UP, scale=max(HIDDEN, 1 - ease_in(phase(f, o2, o3))))


def door_pose(f, foot):
    """The door swung down by the cartridge as its foot comes through."""
    if not L.CART_IN[0] <= f < L.CART_OUT[3]:
        return Pose()
    return Pose(pitch=88.0 * smooth(phase(foot - cart_pose(f).offset.z, -1.0, 7.0)))


def lean(f, way):
    return held(f, tuple(p[:2] for p in L.PLAYED if p[2] == way))


def timeline(f, foot):
    on = not (L.OFF <= f < L.ON or L.OFF_AGAIN <= f < L.ON_AGAIN)
    tip = max(smooth(phase(f, L.OFF - 3, L.OFF)) * (1 - smooth(phase(f, L.ON - 3, L.ON))),
              smooth(phase(f, L.OFF_AGAIN - 3, L.OFF_AGAIN)) * (1 - smooth(phase(f, L.ON_AGAIN - 3, L.ON_AGAIN))))
    down = Vector(L.place(0.0, 0.0, -1.8)) - Vector(L.place(0.0, 0.0))
    space = held(f, tuple((at, at + 3) for at in (L.START,) + L.SHOTS))
    return {"cart": cart_pose(f), "door": door_pose(f, foot), "light": Pose(scale=1.0 if on else HIDDEN),
            "switch": Pose(spin=ROCK * (1 - 2 * tip)), "space": Pose(*(down * space)),
            "stick": Pose(roll=LEAN * (lean(f, "right") - lean(f, "left")), pitch=LEAN * (lean(f, "down") - lean(f, "up")))}


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    atlas = load("spectravideo_print.png")
    m = materials(dict(print="#FFFFFF", gloss="#FFFFFF", video="#FFFFFF"), dict(print=0.5, gloss=0.22, video=0.7),
                  dict(print=atlas, gloss=atlas, video=load("spectravideo_screen.png")))
    mat = m["print"]

    set_, glass = television(mat, m["video"])
    hump, sill = raised(mat)
    low, *feet = tub(mat)
    whole = [smoothed(part, 32.0) for part in [upper(mat), hump, low] + feet] + [pad(mat)] + set_
    space = None
    for key in L.keyboard():
        part = cap(key, mat)
        if key.name == "space":
            space = part
        else:
            whole.append(part)
    cart = cartridge(mat)
    parts = dict(stick=stick(m["gloss"]), door=door(mat, sill), switch=power_switch(mat), light=power_light(mat), space=(space, Vector()),
                 cart=(cart, Vector(L.CART["seat"])))
    for obj, at in parts.values():
        obj.location = at

    solids = whole + [parts[name][0] for name in ("stick", "door", "switch", "space")]
    shade(solids, solids, reach=60.0, strength=0.8, ground=0.0)
    shade([glass, cart, parts["light"][0]], [], strength=0.0)
    evened(parts["door"][0], 0.92, lambda c, n: True)           # it touches the frame, which would come out as dark as a hole
    evened(low, 0.8, lambda c, n: n.x > 0.9)
    foot = L.CART["seat"][2] - sill                             # the cartridge's foot, under the door, when it's in
    finish("spectravideo", join(whole + [glass], "spectravideo"), parts, lambda f: timeline(f, -foot), L.LENGTH, TILT_YAW, TILT_PITCH, out,
           "Spectravideo", shaded=True)


if __name__ == "__main__":
    main()
