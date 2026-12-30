"""The console theme's Commodore Plus/4 system model (godot/themes/console/models/systems/plus4.glb): a Plus/4 in front of
a Commodore monitor on a plain stand, a 1531 Datassette beside it, its start-up screen on the glass.

Built in Blender from the real machine's measurements (plus4_layout.py has them, and the photographs they come from). The top half
is a flat border round a raised part, whose deck slopes up to the chamfer the function keys lie on and to the block behind it; its
48 cooling fins stand out of the block and run down its back. The lower half stands out in front as a lip and shows as a band
round the sides, sloping in to the narrower base. The keys stand in an opening cut to their rows' outline, each tapering from its
skirt to a dished top; the cursor keys are arrows standing off the deck. The badge, the groove between the halves, the line round
the keys and the sockets are printed. plus4_devices.py makes the Datassette and the monitor, monitor_stand.py the stand.
relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by plus4_print.py, with the glass's
still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/plus4.mp4, drawn by plus4_video.py), starting it again each time the clip
loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the start-up screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer,
the top tipped up; then the model spec's fit) holding the set; the set holding the lid, and in it the cassette (seated, shrunk to
nothing), the Datassette's keys and the computer's keys that the clip presses.

The `focused` clip (12 s, looping; its timing is plus4_layout.py's, which the video follows frame for frame) loads a game from tape as
the user's manual says to: EJECT, the lid swings up, the cassette slides into it and the lid shuts; LOAD and RETURN; PLAY goes down
and the screen blanks while the tape is read; the program is found, the Commodore key loads it, and RUN starts it. The game, Odyssey,
is made up, and is played on the cursor keys. Then the reset button (on its right side: only the screen shows it) brings BASIC back,
STOP lets PLAY up, and the cassette comes out.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/plus4_print.py artifacts/plus4
    python tools/console-models/plus4_video.py godot/themes/console/videos/plus4.mp4
    blender -b --factory-startup --python tools/console-models/plus4.py -- artifacts/plus4 godot/themes/console/models/systems/plus4.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monitor_stand  # noqa: E402
import plugs  # noqa: E402
import plus4_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from commodore_64 import dished, tap  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, new_object, prism_x  # noqa: E402
from pc98 import evened  # noqa: E402
from plus4_devices import cassette, datassette, lid, monitor, piano, printed, tint  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid, tube  # noqa: E402

TILT_YAW = -12.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 36.0    # degrees about the horizontal: the top tips up towards the viewer

W, U = L.W, L.U
PRESSED = {"l", "o", "a", "d", "return", "cbm", "r", "u", "n"}
ARROWS = dict(up=0, left=1, down=2, right=3)     # a quarter turn each, anticlockwise from the back


def from_above(obj, mat, keep):
    return printed(obj, mat, "top", -W, L.DEPTH, 2 * W, L.DEPTH, lambda co: (co.x, co.y), keep)


# ---- The computer ----------------------------------------------------------------------------------------------------

def top_half(mat):
    """The top half: the border, the raised part, the keys' opening and the hollow between the fins; printed."""
    body = prism_x("shell", L.SHELL, -W + 0.4, W - 0.4, mat)
    bevel(body, 2.6, segments=3, angle=30)
    boolean(body, hill(mat), "UNION")
    under = [(x, y, L.deck_z(y) - L.WELL_DEEP) for x, y in L.WELL]
    boolean(body, solid("well", [under, [(x, y, 90.0) for x, y in L.WELL]], mat))
    f, end = L.FINS, L.REAR - 4.6
    floor = [(161.0, L.block_z(161.0) + 0.6), (163.0, L.block_z(163.0) - f["floor"]), (end, L.block_z(end) - f["floor"]), (end + 9.0, 60.0),
             (end + 9.0, 80.0), (161.0, 80.0)]
    span = f["pitch"] * (f["count"] - 1) + f["thick"]
    boolean(body, prism_x("hollow", floor, f["first"], f["first"] + span, mat))
    grid(body, 24.0, "xy")
    tint(tint(body, mat, "case"), mat, "front", lambda c, n: n.y < -0.7)
    ends(body, mat)
    from_above(body, mat, lambda c, n: n.z > 0.45)
    tint(body, mat, "hollow", lambda c, n: 161.0 < c.y and abs(c.x) < 144.5 and c.z < L.block_z(c.y) - 0.6 and n.z > 0.3)
    return tint(body, mat, "well", lambda c, n: abs(c.x) < 153.4 and 20.9 < c.y < 122.8 and c.z < L.deck_z(c.y) - 0.3 and c.z > 18.0)


def hill(mat):
    """The raised part as one solid, from under the border: two rings of its outline and its folded top."""
    r = L.RAISED
    up = lambda p, z: (p[0], p[1], z(p[1]))  # noqa: E731
    foot = [up(r["foot"], L.border_z), up((-159.1, r["chamfer"][1]), L.border_z), up((-159.1, r["ridge"][1]), L.border_z),
            up(r["heel"], L.border_z)]
    top = [up(r["deck"], L.deck_z), up(r["chamfer"], L.deck_z), up(r["ridge"], L.block_z), up(r["back"], L.block_z)]
    bm = bmesh.new()
    rows = []
    for side in (1, -1):
        rows.append([[bm.verts.new((side * x, y, z - drop)) for x, y, z in line] for line, drop in ((foot, 9.0), (foot, 0.3), (top, 0.0))])
    a, b = rows
    for line, other in ((a, b), (b, a)):
        for low, high in ((0, 1), (1, 2)):
            for k in range(3):
                bm.faces.new([line[low][k], line[low][k + 1], line[high][k + 1], line[high][k]])
    for low, high in ((0, 1), (1, 2)):
        for k in (0, 3):
            bm.faces.new([a[low][k], b[low][k], b[high][k], a[high][k]])
    for k in range(3):
        bm.faces.new([a[2][k], b[2][k], b[2][k + 1], a[2][k + 1]])
        bm.faces.new([a[0][k], b[0][k], b[0][k + 1], a[0][k + 1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    part = new_object("hill", bm, mat)
    bevel(part, 0.9, segments=2, angle=20)
    return part


def ends(obj, mat):
    """The ends and the back of the case, their sockets and the groove round them."""
    printed(obj, mat, "right", 0.0, 66.0, L.DEPTH, 66.0, lambda co: (co.y, co.z), lambda c, n: n.x > 0.8 and c.x > 149.0)
    printed(obj, mat, "left", 0.0, 66.0, L.DEPTH, 66.0, lambda co: (L.DEPTH - co.y, co.z), lambda c, n: n.x < -0.8 and c.x < -149.0)
    printed(obj, mat, "back", -W, 66.0, 2 * W, 66.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.8 and c.y > 190.0)


def lower_half(mat):
    """The lower half: the lip in front and the band round the sides, the slope in under it, the base and its feet."""
    band = prism_x("band", L.BAND, -W, W, mat)
    bevel(band, 1.6, segments=3, angle=40)
    grid(band, 30.0, "x")
    tint(tint(band, mat, "case"), mat, "front", lambda c, n: n.y < -0.5)
    from_above(band, mat, lambda c, n: n.z > 0.7 and c.y < 8.0)
    slope = solid("under", [[(side * x, y, z) for y, z in L.UNDER[:2]] + [(side * inner, y, z) for y, z in L.UNDER[2:]]
                            for side, x, inner in ((-1, L.UNDER_X, L.BASE_X), (1, L.UNDER_X, L.BASE_X))], mat)
    base = prism_x("base", L.BASE, -L.BASE_X, L.BASE_X, mat)
    bevel(base, 0.8, segments=1)
    for part in (slope, base):
        tint(part, mat, "case")
    for part in (band, base):
        ends(part, mat)
    feet = [tint(box("foot", side * x - 9.0, side * x + 9.0, y - 5.0, y + 5.0, 0.0, 2.4, mat), mat, "dark") for y, x in L.FEET
            for side in (-1, 1)]
    return [band, slope, base] + feet


def fins(mat):
    """The cooling fins, along the block and down the back."""
    f, out = L.FINS, []
    for k in range(f["count"]):
        x = f["first"] + f["pitch"] * k
        fin = prism_x("fin", f["side"], x, x + f["thick"], mat)
        out.append(tint(tint(fin, mat, "case"), mat, "fin", lambda c, n: abs(n.x) < 0.5))
    return out


def chamfer_point(x, along, out):
    """A point on the function keys' chamfer: so far up it from its foot, and off it."""
    (_, y0), (_, y1) = L.RAISED["chamfer"], L.RAISED["ridge"]
    z0, z1 = L.deck_z(y0), L.block_z(y1)
    long = math.hypot(y1 - y0, z1 - z0)
    c, s = (y1 - y0) / long, (z1 - z0) / long
    return x, y0 + along * c - out * s, z0 + along * s + out * c


def function_keys(mat):
    f, out = L.FKEYS, []
    (a0, a1), (b0, b1), h = f["foot"], f["top"], f["out"]
    for k in range(len(f["names"])):
        x0 = f["first"] + f["pitch"] * k
        x1 = x0 + f["width"]
        gap = tint(solid("slot", [[chamfer_point(x, a, o) for x, a in ((x0 - 0.8, a0 - 0.8), (x1 + 1.4, a0 - 0.8), (x1 + 1.4, a1 + 0.6),
                                                                      (x0 - 0.8, a1 + 0.6))] for o in (-0.6, 0.12)], mat), mat, "dark")
        rings = [[chamfer_point(x, a, o) for x, a in ((x0 + i, low), (x1 - i, low), (x1 - i, high), (x0 + i, high))]
                 for o, i, low, high in ((-0.5, 0.0, a0, a1), (h - 0.4, 0.2, b0 - 0.5, b1 + 0.1), (h, 0.6, b0, b1 - 0.2))]
        bar = tint(solid("fkey", rings, mat), mat, "fkey")
        foot, up = Vector(chamfer_point(x0, 0.0, 0.0)), Vector(chamfer_point(0.0, 1.0, 0.0)) - Vector(chamfer_point(0.0, 0.0, 0.0))
        tall = a1 - a0
        printed(bar, mat, "fkeys", 0.0, tall * len(f["names"]), f["width"], tall * len(f["names"]),
                lambda co, k=k, foot=foot: (co.x - foot.x, tall * (len(f["names"]) - 1 - k) + (co - foot).dot(up) - a0),
                lambda c, n: n.x < 0.5 and n.x > -0.5 and n.z > 0.3)
        out += [gap, bar]
    return out


def power_light(mat):
    """The power light, lit, in its little recess."""
    x, y, w, d = L.LIGHT
    z = L.deck_z(y)
    rim = tint(box("rim", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - 1.0, z + 0.25, mat), mat, "unlit")
    lens = tint(box("lens", x - w / 2 + 0.5, x + w / 2 - 0.5, y - d / 2 + 0.5, y + d / 2 - 0.5, z - 1.0, z + 0.4, mat), mat, "lit")
    return [rim, lens]


# ---- The keys --------------------------------------------------------------------------------------------------------

def key_solid(key, mat, cell):
    """A key: its skirt in the opening, its sides leaning in to its top, whose corners are round and whose middle is dished; its
    top and its front printed with its legends."""
    (yf, zf), (yb, zb) = key.front, key.back
    foot = L.deck_z(key.foot) - L.KEY_FOOT
    x0, x1 = key.x + 0.45, key.x + key.w * U - 0.45
    lean = 2.6
    bar = key.name == "space"
    skirt = 17.6 if bar else L.SKIRT

    def ring(t, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the skirt to the top."""
        a, b = x0 + (1.6 if bar else lean) * t + inset, x1 - (1.6 if bar else lean) * t - inset
        front, back = key.foot + (yf - key.foot) * t + inset, key.foot + skirt + (yb - key.foot - skirt) * t - inset
        height = lambda y: foot + (zf + (zb - zf) * (y - yf) / (yb - yf) - foot) * t + 0.12 * (y - key.foot) * (1 - t) + up  # noqa: E731
        return [(x, y, height(y)) for x, y in rounded((a + b) / 2, (front + back) / 2, b - a, back - front, 1.0 + 1.6 * t, 2)]
    rings = [ring(0.0), ring(0.55, -0.35), ring(0.95), ring(1.0, 0.7, 0.12)]
    cap = tint(dished(solid("key_" + key.name, rings, mat), 0.0 if bar else 0.6), mat, "keyside")
    tint(cap, mat, "keyfront", lambda c, n: n.y < -0.6 and n.z < 0.86)
    if cell:
        long = math.hypot(yf - key.foot, zf - foot)
        middle = key.x + key.w * U / 2
        uv = lambda co: ((cell[0] + (0.5 + (co.x - middle) / U) * cell[2]) / L.ATLAS,  # noqa: E731
                         1 - (cell[1] + min(1.0, max(0.02, zf - co.z) / (zf - foot) * long / L.FRONT_TALL) * cell[3]) / L.ATLAS)
        paint(cap, mat, uv, lambda c, n, name: n.y < -0.6 and n.z < 0.86)
    from_above(cap, mat, lambda c, n: n.z > 0.86)
    return smoothed(cap, 40.0)


def arrow(turn, mat):
    """One of the cursor keys: an arrow standing off the deck, pointing `turn` quarter turns from the back."""
    (cx, cy), a = L.ARROWS["at"], turn * math.pi / 2
    plan = [(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)) for x, y in L.ARROWS["shape"]]
    part = solid("arrow", [[(x, y, L.deck_z(y) + h) for x, y in reversed(plan)] for h in (-3.0, L.ARROWS["high"])], mat)
    tint(part, mat, "pianofront")
    return tint(part, mat, "arrow", lambda c, n: n.z > 0.8)


def keys(mat):
    """The keys: the ones the clip presses apart."""
    cells, static, moving = L.front_cells(), [], {}
    for key in L.keyboard():
        cap = key_solid(key, mat, cells.get(key.name))
        if key.name in PRESSED:
            moving["key_" + key.name] = cap
        else:
            static.append(cap)
    for name, turn in ARROWS.items():
        moving["arrow_" + name] = arrow(turn, mat)
    return static, moving


# ---- The focused clip ------------------------------------------------------------------------------------------------

def opening(f):
    """How far open the Datassette's lid is, from 0 to 1."""
    (a, b), (c, d) = L.LID_OPEN
    (e, g), (h, k) = L.LID_SHUT
    if f < c:
        return back_out(phase(f, a, b), 1.2) if f < e else 1 - ease_in(phase(f, e, g))
    return back_out(phase(f, c, d), 1.2) if f < h else 1 - ease_in(phase(f, h, k))


def tape_pose(f):
    """The cassette in the lid's frame, its seat at the origin: level while it's out, so that its label shows."""
    (a, b, c, d), (o0, o1, o2) = L.TAPE_IN, L.TAPE_OUT
    if f < a or f >= o2:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    size = back_out(phase(f, a, b), 1.3) if f < b else 1 - ease_in(phase(f, o1, o2))
    away = 1 - smooth(phase(f, c, d)) if f < o0 else smooth(phase(f, o0, o1))
    tilt = L.DECK["open"] * smooth(phase(away, 0.78, 1.0))      # tipped in line with the lid before it reaches it
    return Pose(y=-L.CASSETTE["above"] * away, pitch=tilt, scale=max(HIDDEN, size))


def presses():
    """The frames each of the computer's keys goes down at."""
    out = {}
    for name, f in list(zip("load", L.LOAD)) + list(zip("run", L.RUN)) + [("cbm", L.CBM)] + [("return", f) for f in L.RETURN]:
        out.setdefault("key_" + name, []).append(f)
    return out


PRESSES = presses()


def steering(f, spans):
    return max(smooth(phase(f, a - 3, a)) * (1 - smooth(phase(f, b, b + 4))) for a, b in spans)


def timeline(f):
    down = smooth(phase(f, *L.PLAY)) * (1 - smooth(phase(f, L.STOP, L.STOP + 3)))
    poses = {"lid": Pose(pitch=-L.DECK["open"] * opening(f)), "cassette": tape_pose(f), "play": Pose(z=-4.2 * down),
             "eject": Pose(z=-3.6 * max(tap(f, at - 3) for at in L.EJECT)), "stop": Pose(z=-3.6 * tap(f, L.STOP - 3))}
    for name, frames in PRESSES.items():
        poses[name] = Pose(z=-L.PRESS * max(tap(f, at - 3, 1) for at in frames))
    for name, spans in dict(up=L.UP, down=L.DOWN, left=L.LEFT, right=L.RIGHT).items():
        poses["arrow_" + name] = Pose(z=-1.5 * steering(f, spans))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def stand(parts, name):
    """Parts of one of the machines moved to its place in the set."""
    for part in parts:
        part.data.transform(Matrix.Translation(L.AT[name]))
    return parts


def lead(mat):
    """The Datassette's lead, from its plug in the computer's CASSETTE socket, under the stand's shelf and in front of its leg, to its back."""
    black = lambda o: tint(o, mat, "dark")  # noqa: E731
    dx, dy, _ = L.AT["deck"]
    plug, end, back = plugs.place(*plugs.din(black, black, 4.6), mat, (83.8, L.REAR - 1.8, 17.4), (0.0, 1.0, 0.0))
    x, behind = dx + 26.0, dy + L.DECK["size"][1] + 6.5
    path = [end, end + back * 6.0, Vector((96.0, end.y + 7.0, 5.0)), Vector((122.0, behind + 14.0, 3.0)), Vector((152.0, behind + 3.0, 3.0)),
            Vector((x - 22.0, behind, 3.0)), Vector((x - 6.0, behind, 5.0)), Vector((x, behind - 3.0, 10.0)), Vector((x, dy + 147.0, 12.0))]
    return plug + [tint(tube("lead", [Vector(p) for p in curve(path, 5)], 2.1, mat, 6), mat, "dark")]


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.55, video=0.7),
                  dict(print=load("plus4_print.png"), video=load("plus4_screen.png")))
    mat = m["print"]

    static, moving = keys(mat)
    comb = [smoothed(part, 35.0) for part in fins(mat)]
    whole = [smoothed(top_half(mat), 25.0)] + [smoothed(part, 35.0) for part in lower_half(mat) + function_keys(mat)
                                              + power_light(mat) + lead(mat)] + static
    whole += stand([smoothed(part, 35.0) for part in datassette(mat)], "deck")
    set_, glass = monitor(mat, m["video"])
    whole += stand([smoothed(part, 35.0) for part in set_], "monitor")
    stand([glass], "monitor")
    shelf = monitor_stand.stand(2 * L.MONITOR["half"], L.MONITOR["tail"][3], L.STAND_HIGH, L.AT["monitor"][:2], mat)
    whole.append(smoothed(tint(shelf, mat, "shelf"), 35.0))

    parts = {name: (smoothed(obj, 35.0), Vector()) for name, obj in moving.items()}
    place = Vector(L.AT["deck"])
    levers = piano(mat)
    for name, (obj, at) in levers.items():
        if name in ("PLAY", "STOP", "EJECT"):
            obj.location = place + at
            parts[name.lower()] = (smoothed(obj, 35.0), place + at)
        else:
            obj.data.transform(Matrix.Translation(place + at))
            whole.append(smoothed(obj, 35.0))
    plate, hinge = lid(mat)
    flap = smoothed(join(plate, "lid"), 35.0)
    flap.location = place + hinge
    parts["lid"] = (flap, place + hinge)
    tape = smoothed(cassette(mat), 35.0)
    window = L.DECK["window"]
    middle = (min(y for _, y in window) + max(y for _, y in window)) / 2
    seat = Vector((0.0, middle - hinge.y, -L.CASSETTE["size"][2] / 2 - 0.4))

    # The fins cast no shade on the hollow between them: darker, it would break up into dots in the grid.
    solids = whole + [obj for name, (obj, _) in parts.items()]
    shade(solids + comb, solids, reach=60.0, strength=0.8, ground=0.0)
    shade([glass, tape], [], strength=0.0)
    # Two pixels from fin to fin in the grid, and less than one from key to key on the Datassette: darker gaps would be dots there.
    for obj in comb + [obj for obj, _ in levers.values()]:
        evened(obj, 0.9, lambda c, n: abs(n.x) > 0.5)
    parts["cassette"] = (tape, seat, "lid")                     # it rides in the lid
    finish("plus4", join(whole + comb + [glass], "plus4"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Commodore Plus/4", shaded=True)


if __name__ == "__main__":
    main()
