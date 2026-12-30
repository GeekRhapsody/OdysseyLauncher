"""The console theme's Fujitsu FM-7 system model (godot/themes/console/models/systems/fm7.glb): the computer in front, and behind it the colour
display, on a plain stand, and the data recorder that Fujitsu show with it.

Built in Blender from the real machine's measurements (fm7_layout.py has them, and the photographs they come from). The white upper shell is
in two, with a groove between: the keys' deck, which rises to the back, and the part under the cream cover of the expansion slots, whose round
brow stands over the last row of keys. The cream lower shell is a thin rim round the deck over a ribbed belly, and a deep box behind, cut away
at the back for the sockets. Each key is a dished cap, or for the wide ones a cap standing on a lower step. The louvres, the ribs, the sockets
and the grooves on the deck are printed: cut ones would break up in the grid. fm7_devices.py makes the display, the recorder and the cassette.
relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by fm7_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/fm7.mp4, drawn by fm7_video.py), starting it again each time the clip loops (A6 Card
videos); otherwise, and where there's no decoder, it shows its own texture, BASIC waiting.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH; then the model spec's fit) holding the set;
the set holding the cassette (waiting in the recorder, shrunk to nothing), its lid, its PLAY and last keys, the power switch and its light,
and the keys the clip presses.

The `focused` clip (12 s, looping; its timing is fm7_layout.py's, which the video follows frame for frame): the recorder's lid opens, a
cassette drops in and the lid shuts; PLAY goes down, LOAD and RUN are typed, and the game (Lantern Tower, which is made up) is played on the
keypad's 8, 4 and 6 and the space bar. Then STOP, the computer is switched off and on, and the cassette comes out.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/fm7_print.py artifacts/fm7
    python tools/console-models/fm7_video.py godot/themes/console/videos/fm7.mp4
    blender -b --factory-startup --python tools/console-models/fm7.py -- artifacts/fm7 godot/themes/console/models/systems/fm7.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fm7_layout as L  # noqa: E402
from amiga import held, rounded, solid, tap  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from commodore_64 import dished  # noqa: E402
from fm7_devices import behind_keys, cassette, display, lid, printed, recorder, recorder_keys, tint  # noqa: E402
from mega_drive_cartridge import boolean, join, prism_x  # noqa: E402
from pc98 import evened  # noqa: E402
from relief import lathe, shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402

TILT_YAW = -12.0     # degrees about the vertical: its right end comes towards the viewer, so that the recorder fits behind its left
TILT_PITCH = 40.0    # degrees about the horizontal: the top tips up towards the viewer
SLOPE = math.radians(L.TILT)
DECK = Matrix.Translation((0.0, 0.0, L.DECK_Z)) @ Matrix.Rotation(SLOPE, 4, "X")
PRESSED = {("L", False), ("O", False), ("A", False), ("D", False), ("R", False), ("U", False), ("N", False), ("space", False), ("8", True),
           ("4", True), ("6", True)}


def from_above(obj, mat, keep):
    return printed(obj, mat, "top", -L.HALF, L.DEPTH, 2 * L.HALF, L.DEPTH, lambda co: (co.x, co.y), keep)


# ---- The case --------------------------------------------------------------------------------------------------------

def plan(half, y0, y1, front, behind, z):
    """A rounded plan, front and behind its corners' radii, each point's height z(y): anticlockwise from its right side."""
    out = []
    for qx, qy, a0, r in ((1, 1, 0, behind), (-1, 1, 90, behind), (-1, -1, 180, front), (1, -1, 270, front)):
        ox, oy = qx * (half - r), (y1 if qy > 0 else y0) - qy * r
        out += [(ox + r * math.cos(math.radians(a0 + 22.5 * k)), oy + r * math.sin(math.radians(a0 + 22.5 * k))) for k in range(5)]
    return [(x, y, z(y) if callable(z) else z) for x, y in out]


def behind_top(y):
    """The top of the white shell under the cover."""
    return 69.6 + 0.14 * (y - 172.0)


def edged(obj, mat):
    """The case's own printing: its sides, its back and its front."""
    printed(obj, mat, "side", 0.0, 95.0, L.DEPTH, 95.0, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.7)
    printed(obj, mat, "back", -L.HALF, 95.0, 2 * L.HALF, 95.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > 250.0)
    return printed(obj, mat, "front", -L.HALF, 48.0, 2 * L.HALF, 48.0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.5 and n.z < 0.3 and c.y < 12.0)


def upper(mat):
    """The white shell: the keys' part with its wells, the part behind it, and the groove between them."""
    g0, g1 = L.SPLIT
    half = L.HALF - 0.4
    levels = ((0.0, None), (2.4, 6.4), (3.4, 2.4), (5.0, 0.7), (7.6, 0.0))      # how far in, and how far under the top
    keys = solid("deck", [plan(half - i, 1.6 + i * 0.75, g0 - min(i, 1.2), 6.5, 1.5, L.seam if d is None else lambda y, d=d: L.deck(y) - d)
                          for i, d in levels], mat)
    for well in L.WELLS:
        cutter = solid("well", [[(x, b, h) for x, b in well] for h in (-9.0, 9.0)], mat)
        cutter.data.transform(DECK)
        boolean(keys, cutter)
    rear = solid("behind", [plan(half - i, g1, 283.6 - i, 1.5, 5.0, L.seam if d is None else lambda y, d=d: behind_top(y) - d) for i, d in levels], mat)
    grid(rear, 30.0, "x")
    for part in (keys, rear):
        tint(part, mat, "side")
        edged(part, mat)
        from_above(part, mat, lambda c, n: n.z > 0.7)
    local = DECK.inverted()
    tint(keys, mat, "well", lambda c, n: (local @ c).z < -0.3 and abs(c.x) < 193.0 and 12.0 < (local @ c).y < 162.4)
    a, b = g0 - 1.0, g1 + 1.0
    filler = prism_x("groove", [(a, 41.0), (b, 41.0), (b, behind_top(b) - 1.6), (a, L.deck(a) - 2.0)], -half + 4.2, half - 4.2, mat)
    return [smoothed(part, 32.0) for part in (keys, rear)] + [tint(filler, mat, "split")]


def lower(mat):
    """The cream shell: the rim round the deck, the belly under it, and the deep box behind with its overhang."""
    half, seam = L.HALF - 0.9, L.seam
    rim = solid("rim", [plan(half - 3.0, 5.0, L.SPLIT[1] + 6.0, 5.0, 1.5, lambda y: seam(y) - L.LIP), plan(half - 0.6, 2.8, L.SPLIT[1] + 6.0, 6.0, 1.5, lambda y: seam(y) - L.LIP + 1.6),
                        plan(half, 2.2, L.SPLIT[1] + 6.0, 6.5, 1.5, seam)], mat)
    b = L.BELLY
    foot = lambda y: b["rise"] * (1 - (y - b["front"]) / (178.0 - b["front"]))  # noqa: E731
    belly = prism_x("belly", [(b["front"], foot(b["front"])), (178.0, foot(178.0)), (178.0, 41.0), (b["front"], seam(b["front"]) - 3.0)], -b["half"], b["half"], mat)
    (h0, h1), (f0, f1), (k0, k1), over = L.BODY["half"], L.BODY["front"], L.BODY["back"], L.BODY["over"]
    deep = solid("deep", [plan(h0 - 1.5, f0 + 1.5, k0 - 1.5, 3.0, 3.0, 0.0), plan(h0, f0, k0, 4.0, 4.0, 1.5), plan(h1 - 1.6, f1 + 1.2, k1, 4.0, 4.0, over + 0.5)], mat)
    overhang = solid("overhang", [plan(h1 - 1.6, f1 + 1.2, 281.6, 3.0, 4.0, over), plan(h1 - 0.4, f1 + 0.8, 284.4, 3.0, 6.0, over + 2.4),
                                  plan(half, f1 - 1.0, 283.8, 3.0, 6.0, seam)], mat)
    for part in (rim, belly, deep, overhang):
        tint(part, mat, "low")
        edged(part, mat)
        tint(part, mat, "under", lambda c, n: n.z < (-0.9 if part is rim else -0.5))
    tint(belly, mat, "under", lambda c, n: n.y < -0.3)
    return [smoothed(part, 32.0) for part in (rim, belly, deep, overhang)]


def cover(mat):
    """The cream cover, its ends leaning in, with the window over the power switch and the switch's dark plate."""
    foot, brow, back = L.COVER_HALF
    lean = lambda y, z: foot + (brow + (back - brow) * (y - 176.0) / 92.0 - foot) * min(1.0, max(0.0, (z - 70.0) / 24.0))  # noqa: E731
    body = solid("cover", [[(side * lean(y, z), y, z) for y, z in L.COVER] for side in (-1, 1)], mat)
    x0, x1, y0, y1 = L.SWITCH["window"]
    level = lambda y: 92.4 + (y - 225.0) * 4.5 / 42.0  # noqa: E731
    hole = [[(x, y, level(y) + z) for x, y in rounded((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, L.SWITCH["r"], 3)] for z in (-L.SWITCH["deep"], 6.0)]
    boolean(body, solid("window", hole, mat))
    grid(body, 30.0, "x")
    inside = lambda c, n: x0 - 0.1 < c.x < x1 + 0.1 and y0 - 0.1 < c.y < y1 + 0.1 and c.z < level(c.y) - 0.3  # noqa: E731
    tint(body, mat, "creamside")
    tint(body, mat, "creamfront", lambda c, n: n.y < -0.3 and c.y < 182.0)
    from_above(body, mat, lambda c, n: n.z > 0.35)
    tint(body, mat, "creamside", lambda c, n: inside(c, n) and n.z < 0.7)
    return smoothed(tint(body, mat, "creamfront", lambda c, n: inside(c, n) and n.y < -0.5), 40.0), level


# ---- The keys, the lights and the switch -----------------------------------------------------------------------------

def cap(name, mat, x0, x1, b0, b1, high, top_x, top_b, foot, colour, dish=0.6):
    """A cap: its foot's edges, and its top's a little in from top_x and top_b, dished."""
    def ring(t, inset=0.0):
        a, b = x0 + (top_x[0] - x0) * t + inset, x1 + (top_x[1] - x1) * t - inset
        c, d = b0 + (top_b[0] - b0) * t + inset, b1 + (top_b[1] - b1) * t - inset
        return [(x, y, foot + (high - foot) * t) for x, y in rounded((a + b) / 2, (c + d) / 2, b - a, d - c, 1.2 + 1.2 * t, 1)]
    t = 1 - 0.9 / (high - foot)
    part = solid(name, [ring(0.0), ring(t, -0.35), ring(1.0, 0.45)], mat)
    if dish:
        part = dished(part, dish)
    tint(part, mat, colour)
    return part


def key_solid(key, mat):
    """A key, in the deck's frame: a cap, or a step with a cap on it."""
    k, b, high = L.KEY, L.ROWS_B[key.row], L.TOPS_H[key.row]
    x0, x1, b0, b1 = key.x0 + k["gap"], key.x1 - k["gap"], b - L.U / 2 + k["gap"], b + L.U / 2 - k["gap"]
    side = (L.U - k["top"]) / 2
    top_b = (b - k["deep"] / 2 + 0.5, b + k["deep"] / 2 + 0.5)
    colour = "keyside" if key.light else "darkside"
    if key.raised is None:
        parts = [cap("key", mat, x0, x1, b0, b1, high, (key.x0 + side, key.x1 - side), top_b, k["foot"], colour, 0.25 if key.name == "space" else 0.6)]
    else:
        step, r = high * k["shoulder"], k["raised"] / 2
        parts = [cap("step", mat, x0, x1, b0, b1, step, (x0 + 1.5, x1 - 1.5), (b0 + 1.7, b1 - 1.4), k["foot"], colour, 0.0),
                 cap("key", mat, key.raised - r - 1.8, key.raised + r + 1.8, top_b[0] - 1.2, top_b[1] + 1.0, high, (key.raised - r, key.raised + r), top_b, step - 0.4, colour)]
    for part in parts:
        tint(part, mat, "keyfront" if key.light else "darkfront", lambda c, n: n.y < -0.6)
    if key.light and not key.pad:
        column, line = L.front_cell(key)
        x, w, h = key.x0 - column * L.U, 12 * L.U, 4 * 13.0
        printed(parts[-1], mat, "fronts", 0.0, 0.0, w, h, lambda co: (co.x - x, co.z - high - line * 13.0), lambda c, n: n.y < -0.85)
    return parts


def return_keys(mat):
    """The two keys that are two rows deep: RETURN, wider at its back, and the keypad's."""
    k, rows, out = L.KEY, L.ROWS_B, []
    gap, half = k["gap"], L.U / 2

    def step(points, high):
        """A step on an outline: points(inset) gives it."""
        return tint(solid("step", [[(x, b, h) for x, b in points(i)] for i, h in ((0.0, k["foot"]), (1.3, high - 0.7), (2.0, high))], mat), mat, "darkside")
    x0, x1, x2 = L.RETURN["x"]
    b0, b1, high = rows[2] - half + gap, rows[3] + half - gap, L.TOPS_H[3]
    middle, low = (rows[2] + rows[3]) / 2 + gap, high * k["shoulder"]
    ell = lambda i: [(x1 + gap + i, b0 + i), (x2 - gap - i, b0 + i), (x2 - gap - i, b1 - i), (x0 + gap + i, b1 - i), (x0 + gap + i, middle + i), (x1 + gap + i, middle + i)]  # noqa: E731
    a, c = L.RETURN["raised"]
    out += [step(ell, low), cap("key", mat, a - 1.8, c + 1.8, b0 + 1.6, b1 - 1.4, high, (a, c), (b0 + 3.4, b1 - 3.0), low - 0.4, "darkside")]
    x0, x1 = L.PAD_RETURN["x"]
    b0, b1, high = rows[0] - half + gap, rows[1] + half - gap, L.TOPS_H[0]
    low = high * k["shoulder"]
    box_ = lambda i: [(x0 + gap + i, b0 + i), (x1 - gap - i, b0 + i), (x1 - gap - i, b1 - i), (x0 + gap + i, b1 - i)]  # noqa: E731
    c, d = L.PAD_RETURN["raised"]
    side = (L.U - k["top"]) / 2
    out += [step(box_, low), cap("key", mat, x0 + 1.4, x1 - 1.4, c, d, high, (x0 + side, x1 - side), (c + 1.8, d - 1.4), low - 0.4, "darkside")]
    return [tint(part, mat, "darkfront", lambda c, n: n.y < -0.6) for part in out]


def dome(mat, colour, r=2.3):
    return tint(lathe("lamp", [(r, -0.6), (r * 0.94, 0.4), (r * 0.6, 1.1), (0.0, 1.4)], mat, 12), mat, colour)


def deck_lights(mat):
    """The deck's three lights, dark, each on its raised plate."""
    out = []
    for x, b, way in L.LEDS:
        lamp = dome(mat, "lens", 2.0)
        lamp.data.transform(Matrix.Translation(L.place(x, b, 0.2)) @ Matrix.Rotation(SLOPE, 4, "X"))
        out.append(lamp)
    return out


def power(mat, level):
    """The switch, its pivot at its origin, and its light, lit: over its dark window in the plate."""
    x0, x1, y0, y1 = L.SWITCH["rocker"]
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    w, d, z = (x1 - x0) / 2 - 0.7, (y1 - y0) / 2 - 0.7, level(y) - L.SWITCH["deep"]
    rocker = solid("rocker", [[(a, b, h) for a, h in ((-w, -3.0), (w, -3.0), (w, 0.6), (0.0, 1.7), (-w, 2.9))] for b in (-d, d)], mat)
    tint(rocker, mat, "rocker")
    at = Vector((x, y, z))
    printed(rocker, mat, "top", -L.HALF, L.DEPTH, 2 * L.HALF, L.DEPTH, lambda co: (co.x + x, co.y + y), lambda c, n: n.z > 0.7)
    lx, ly = L.SWITCH["light"]
    return (rocker, at), (dome(mat, "red"), Vector((lx, ly, level(ly) - L.SWITCH["deep"] + 0.4)))


# ---- The focused clip ------------------------------------------------------------------------------------------------

def opening(f):
    """How far open the recorder's lid is, from 0 to 1."""
    (a, b), (c, d) = L.LID_OPEN
    (e, g), (h, k) = L.LID_SHUT
    if f < c:
        return back_out(phase(f, a, b), 1.2) if f < e else 1 - ease_in(phase(f, e, g))
    return back_out(phase(f, c, d), 1.2) if f < h else 1 - ease_in(phase(f, h, k))


def tape_pose(f):
    """The cassette against its seat: level, out in front of the lid, then back under it and down; later the same way out."""
    (a, b, c, d), (o0, o1, o2) = L.TAPE_IN, L.TAPE_OUT
    if f < a or f >= o2:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    size = back_out(phase(f, a, b), 1.3) if f < b else 1 - ease_in(phase(f, o1, o2))
    away = 1 - smooth(phase(f, c, d)) if f < o0 else smooth(phase(f, o0, o1))
    slid, lifted = phase(away, 0.3, 1.0), smooth(phase(away, 0.0, 0.3))
    return Pose(y=-L.CASSETTE["above"] * slid, z=17.0 * lifted + 14.0 * slid, scale=max(HIDDEN, size))


def pressed(down, high=3.0):
    """A key of the computer so far down, from 0 to 1: straight into its deck."""
    return Pose(y=high * down * math.sin(SLOPE), z=-high * down * math.cos(SLOPE))


def timeline(f):
    drop = L.RECORDER["keys"]["down"]
    play = smooth(phase(f, *L.PLAY)) * (1 - smooth(phase(f, L.STOP, L.STOP + 3)))
    off = smooth(phase(f, L.OFF - 3, L.OFF)) * (1 - smooth(phase(f, L.ON - 3, L.ON)))
    poses = {"lid": Pose(pitch=-L.RECORDER["open"] * opening(f)), "cassette": tape_pose(f), "play": Pose(z=-drop * play),
             "stop": Pose(z=-drop * max(tap(f, at - 3) for at in L.EJECT + (L.STOP,))), "light": Pose(scale=HIDDEN if L.OFF <= f < L.ON else 1.0),
             "switch": Pose(roll=-10.0 * off), "key_return": pressed(max(tap(f, at - 3, 1) for at in L.RETURNS)),
             "key_space": pressed(max(tap(f, at - 3, 1) for at in (L.START, L.JUMP)))}
    for name, at in L.LOAD + L.RUN:
        poses["key_" + name] = pressed(tap(f, at - 3, 1))
    for name, spans in (("6", L.RIGHT), ("4", L.LEFT), ("8", L.UP)):
        poses["pad_" + name] = pressed(held(f, spans))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def keyboard(mat):
    """The keys on the deck: those that stay still, and the ones the clip presses, by their nodes' names."""
    still, moving = [], {}
    for key in L.keyboard():
        parts = key_solid(key, mat)
        if (key.name, key.pad) in PRESSED:
            moving[("pad_" if key.pad else "key_") + key.name] = parts
        else:
            still += parts
    enter = return_keys(mat)
    moving["key_return"], still = enter[:2], still + enter[2:]
    for part in still + [p for parts in moving.values() for p in parts]:
        part.data.transform(DECK)
        smoothed(from_above(part, mat, lambda c, n: n.z > 0.85), 38.0)
    return still, {name: parts[0] if len(parts) == 1 else join(parts, name) for name, parts in moving.items()}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.7), dict(print=load("fm7_print.png"), video=load("fm7_screen.png")))
    mat = m["print"]

    still, moving = keyboard(mat)
    hood, level = cover(mat)
    set_, glass = display(mat, m["video"])
    shells, tops = lower(mat), upper(mat)
    rim, overhang = shells[0], shells[-1]
    deck_ = recorder(mat)
    whole = tops + shells + [hood] + still + deck_lights(mat) + set_ + deck_
    switch, light = power(mat, level)
    parts = {name: (obj, Vector()) for name, obj in moving.items()}
    levers = recorder_keys(mat)
    for n, (key, at) in enumerate(levers):
        if n in (1, L.RECORDER["keys"]["count"] - 1):
            parts["play" if n == 1 else "stop"] = (key, at)
        else:
            key.data.transform(Matrix.Translation(at))
            whole.append(key)
    parts.update(switch=switch, lid=lid(mat))
    tape = cassette(mat)
    for obj, at in list(parts.values()) + [tape, light]:
        obj.location = at

    solids = whole + [spec[0] for spec in parts.values()]
    # The lid lies on the recorder and would blacken it.
    shade(solids, [part for part in solids if part is not parts["lid"][0]], reach=60.0, strength=0.8, ground=0.0)
    shade([glass, tape[0], light[0]], [], strength=0.0)
    for part in (rim, overhang):                                # an edge a pixel or two wide in the grid would come out as dark dashes
        evened(part, 0.92, lambda c, n: n.y < -0.3 or abs(n.x) > 0.7)
    evened(tops[0], 0.95, lambda c, n: n.y > 0.3)
    evened(tops[1], 0.9, lambda c, n: n.y < -0.3)
    evened(tops[2], 0.88, lambda c, n: True)
    evened(parts["lid"][0], 0.8, lambda c, n: n.y < -0.3)
    for key, _ in levers:                                       # the gaps between and behind the recorder's keys, narrower still
        evened(key, 0.85, lambda c, n: abs(n.x) > 0.5)
    evened(deck_[1], 1.0, lambda c, n: behind_keys(c - Vector(L.AT["recorder"]), n))
    parts.update(cassette=tape, light=light)
    finish("fm7", join(whole + [glass], "fm7"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "FM-7", shaded=True)


if __name__ == "__main__":
    main()
