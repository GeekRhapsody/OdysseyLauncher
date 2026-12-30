"""The console theme's TI-99/4A system model (godot/themes/console/models/systems/ti99.glb): a Texas Instruments TI-99/4A in
front of TI's own colour monitor on a plain stand, its title screen on the glass, a joystick at its side.

Built in Blender from the real machine's measurements (ti99_layout.py has them, and the photographs they come from). The
aluminium is a shell with its edges turned down, level at the back and sloping to the front from a crease; the black case
under it follows its underside and shows at the front and all down the sides. Cut into both: the black panel round the
keys, the stepped well they stand in, the bay at the right with its floor falling to the front, and the slot at its back.
The keys are tapering blocks, the characters on their fronts printed. The power light and the switch are in the front edge.
The gap between the aluminium's two sheets, the vents, the sockets and the case's joint are printed: cut, lines so thin
break into dots in the grid. relief.shade() bakes how much of the sky each corner sees. The printing is one texture drawn by
ti99_print.py, with the glass's still. The monitor is ti99_monitor.py's.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher
plays the theme's video for it there (godot/themes/console/videos/ti99.mp4, drawn by ti99_video.py), starting it again each
time the clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the title screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the
viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the command module (waiting in the
slot, shrunk to nothing), the switch, the lit power light, the keys the clip presses, and the joystick's shaft and bar.

The `focused` clip (11.2 s, looping; its timing is ti99_layout.py's, which the video follows frame for frame): the switch goes
off, the light and the picture with it; a command module (a made-up game, Odyssey) appears over the bay, comes down on to
its floor and slides back into the slot; the switch goes on and the title screen comes up; the space bar brings the list; 2
starts the game, which the joystick plays. Then off again, the module slides out, lifts and goes, and on.

Three materials (metal, plastic, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/ti99_print.py artifacts/ti99
    python tools/console-models/ti99_video.py godot/themes/console/videos/ti99.mp4
    blender -b --factory-startup --python tools/console-models/ti99.py -- artifacts/ti99 godot/themes/console/models/systems/ti99.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plugs  # noqa: E402
import ti99_layout as L  # noqa: E402
from amiga import paint, rounded, solid, tap  # noqa: E402
from card import curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, new_object  # noqa: E402
from pc98 import evened  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid, tube  # noqa: E402
from ti99_monitor import ATLAS, beside_glass, monitor, tint  # noqa: E402

TILT_YAW = -19.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 30.0    # degrees about the horizontal: the top tips up towards the viewer

SIDE = 60.0                                                 # the height its ends' and its back's regions are drawn to
PRESSED = ("2", " ")
RISE = math.atan(L.MODULE["rise"])
ALONG = Vector((0.0, math.cos(RISE), math.sin(RISE)))       # into the slot


def printed(obj, mat, region, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h; place(co) gives where a corner stands in
    it, from its top left. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a)), min(h, max(0.0, b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


def print_top(obj, mat, keep):
    return printed(obj, mat, "top", L.WIDTH, L.DEPTH, lambda co: (co.x + L.WIDTH / 2, L.DEPTH - co.y), keep)


# ---- The computer ----------------------------------------------------------------------------------------------------

def plan(inset):
    """The case's outline from above, inset all round, its corners round and a point each side on the crease."""
    w, r = L.WIDTH / 2 - inset, max(1.0, L.CORNER - inset)
    y0, y1 = inset, L.DEPTH - inset
    corner = lambda x, y, a: [(x + r * math.cos(math.radians(a + t)), y + r * math.sin(math.radians(a + t)))    # noqa: E731
                              for t in (0, 30, 60, 90)]
    return ([(w, L.CREASE)] + corner(w - r, y1 - r, 0) + corner(r - w, y1 - r, 90) + [(-w, L.CREASE)]
            + corner(r - w, y0 + r, 180) + corner(w - r, y0 + r, 270))


def shell(name, rings, mat):
    """A solid from rings of the case's outline, each (inset, height(y)), foot to top; its ends level or bent at the crease."""
    bm = bmesh.new()
    rows = [[bm.verts.new((x, y, z(y))) for x, y in plan(inset)] for inset, z in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    half = n // 2                                               # the other point on the crease
    for row in (rows[0], rows[-1]):
        bm.faces.new(row[:half + 1])
        bm.faces.new(row[half:] + row[:1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_object(name, bm, mat)


def sunk(name, outline, floor, mat):
    """A cutter from an outline seen from above, its foot at floor(y)."""
    return solid(name, [[(x, y, floor(y)) for x, y in outline], [(x, y, 90.0) for x, y in outline]], mat)


def bay_floor(y):
    height, rise = L.BAY["floor"]
    return height + rise * y


def module_foot(y):
    """The height of the module's underside, in the slot, at y."""
    (y0, z0), m = L.MODULE["front"], L.MODULE
    return z0 - m["thick"] + m["rise"] * (y - y0)


def cutters(mat):
    """What is cut out of the case and the aluminium over it."""
    outline = lambda spec: rounded(sum(spec["x"]) / 2, sum(spec["y"]) / 2, spec["x"][1] - spec["x"][0],     # noqa: E731
                                   spec["y"][1] - spec["y"][0], spec["r"], 4)
    yield sunk("panel", outline(L.SURROUND), lambda y: L.deck(y) - L.SURROUND["depth"], mat)
    yield sunk("well", L.WELL, lambda y: L.deck(y) - L.WELL_DEEP, mat)
    yield sunk("bay", outline(L.BAY), bay_floor, mat)
    (x0, x1), (y0, y1) = L.BAY["x"], (L.BAY["step"], L.BAY["y"][1] - 0.5)
    yield sunk("landing", [(x0 + 0.4, y0), (x1 - 0.4, y0), (x1 - 0.4, y1), (x0 + 0.4, y1)], lambda y: module_foot(y) - 0.3, mat)
    yield box("slot", *L.SLOT["x"], y1 - 1.0, L.SLOT["back"], *L.SLOT["z"], mat)


def sunken(c):
    """Whether a face's middle is on a wall in one of the openings."""
    within = lambda spec, more: (spec["x"][0] - more < c.x < spec["x"][1] + more                                   # noqa: E731
                                 and spec["y"][0] - more < c.y < spec["y"][1] + more and c.z < L.deck(c.y) - 0.05)
    return within(L.SURROUND, 0.2) or within(L.BAY, 0.2)


def in_well(c):
    return sunken(c) and c.x < L.SURROUND["x"][1] + 0.2


def in_slot(c):
    return L.SLOT["x"][0] - 0.2 < c.x < L.SLOT["x"][1] + 0.2 and L.BAY["y"][1] - 0.2 < c.y < L.SLOT["back"] + 0.2 \
        and L.SLOT["z"][0] - 0.2 < c.z < L.SLOT["z"][1] + 0.2


def aluminium(mat, plastic):
    """The aluminium, its edge turned down over the case."""
    down = lambda d: lambda y: L.deck(y) - d                    # noqa: E731
    body = shell("ti99", [(0.0, down(L.LIP)), (0.0, down(2.6)), (0.5, down(1.2)), (1.4, down(0.35)), (2.8, down(0.0))], mat)
    for cutter in cutters(mat):
        boolean(body, cutter)
    grid(body, 42.0, "xy")
    print_top(body, mat, lambda c, n: True)
    inside(body, plastic)
    return body


def inside(body, plastic):
    """The openings' floors and walls, which are black plastic whichever solid they're cut from."""
    print_top(body, plastic, lambda c, n: sunken(c) and n.z > 0.5)
    tint(body, plastic, "wall_in", lambda c, n: sunken(c) and n.z <= 0.5)           # not black, or a line of it goes to dots
    tint(body, plastic, "well", lambda c, n: in_well(c) and n.z <= 0.5)
    print_top(body, plastic, lambda c, n: sunken(c) and n.z <= 0.5 and c.z > L.deck(c.y) - L.SURROUND["depth"] - 0.05)
    tint(body, plastic, "dark", lambda c, n: in_slot(c))


def case(mat):
    """The black case under it, its ends, its back and its front printed, and its feet."""
    top = lambda y: L.deck(y) - L.LIP + 0.6                     # noqa: E731
    flat = lambda z: lambda y: z                                # noqa: E731
    body = shell("case", [(3.6, flat(0.0)), (1.2, flat(1.0)), (0.3, flat(3.6)), (0.3, top)], mat)
    for cutter in cutters(mat):
        boolean(body, cutter)
    grid(body, 42.0, "xy")
    tint(body, mat, "black")
    w = L.WIDTH / 2
    outer = lambda c: abs(c.x) > w - 6.0 or c.y < 5.0 or c.y > L.DEPTH - 5.0                                         # noqa: E731
    printed(body, mat, "right", L.DEPTH, SIDE, lambda co: (co.y, SIDE - co.z), lambda c, n: n.x > 0.7 and c.x > w - 6.0)
    printed(body, mat, "left", L.DEPTH, SIDE, lambda co: (L.DEPTH - co.y, SIDE - co.z), lambda c, n: n.x < -0.7 and c.x < 6.0 - w)
    printed(body, mat, "back", L.WIDTH, SIDE, lambda co: (w - co.x, SIDE - co.z), lambda c, n: n.y > 0.7 and c.y > L.DEPTH - 5.0)
    printed(body, mat, "front", L.WIDTH, 24.0, lambda co: (co.x + w, 24.0 - co.z), lambda c, n: n.y < -0.3 and c.y < 5.0)
    print_top(body, mat, lambda c, n: not outer(c) and sunken(c) and n.z > 0.5)
    tint(body, mat, "wall_in", lambda c, n: sunken(c) and not outer(c) and n.z <= 0.5)
    tint(body, mat, "well", lambda c, n: in_well(c) and n.z <= 0.5)
    tint(body, mat, "dark", lambda c, n: in_slot(c))
    feet = [tint(box("foot", x - 12.0, x + 12.0, y - 6.0, y + 6.0, -L.FOOT, 1.0, mat), mat, "dark")
            for x in (-160.0, 160.0) for y in (24.0, 232.0)]
    return [body] + feet


def sill(mat):
    """The moulding across the bay's back, which the module goes in under."""
    (x0, x1), (z0, z1) = L.BAY["x"], L.SILL["z"]
    part = box("sill", x0 - 1.0, x1 + 1.0, L.SILL["y"], L.BAY["y"][1] + 1.0, z0, z1, mat)
    bevel(part, 0.8, segments=2)
    return print_top(tint(part, mat, "black"), mat, lambda c, n: n.z > 0.7)


def key_solid(key, mat):
    """A key: a block tapering to its top, which falls to the front; its corners round."""
    name, x, y, z, wide = key
    half, before, behind = L.KEY_FOOT
    grow = (wide - L.KEY_TOP[0]) / 2
    ring = lambda hx, y0, y1, r, height: [(a, b, height(b)) for a, b in rounded(x, (y0 + y1) / 2, 2 * hx, y1 - y0, r, 2)]  # noqa: E731
    hx, hy = wide / 2, L.KEY_TOP[1] / 2
    top = lambda b: z + L.KEY_TILT * (b - y)                    # noqa: E731
    floor = lambda b: L.deck(b) - L.WELL_DEEP - 0.5             # noqa: E731
    part = solid("key", [ring(half + grow, y - before, y + behind, 1.0, floor), ring(hx, y - hy, y + hy, 1.6, lambda b: top(b) - 0.8),
                         ring(hx - 0.8, y - hy + 0.8, y + hy - 0.8, 1.2, top)], mat)
    tint(part, mat, "key")
    print_top(part, mat, lambda c, n: n.z > 0.9)
    if name in L.FRONTS:
        rect = L.front_cells()[name]
        w, h = L.FRONT_CELL

        def uv(co):
            a, b = co.x - x + w / 2, top(y - hy) - co.z
            rx, ry, rw, rh = rect
            return (rx + min(1.0, max(0.0, a / w)) * rw) / L.ATLAS, 1 - (ry + min(1.0, max(0.0, b / h)) * rh) / L.ATLAS
        paint(part, mat, uv, lambda c, n, kind: n.y < -0.6)
    return smoothed(part, 40.0)


def keys(mat):
    """The keys: the ones the clip presses apart."""
    static, moving = [], {}
    for key in L.keys():
        cap = key_solid(key, mat)
        if key[0] in PRESSED:
            moving["key_two" if key[0] == "2" else "key_space"] = cap
        else:
            static.append(cap)
    return static, moving


def dome(name, r, mat, colour):
    """A light's round lens facing the viewer, its middle at its origin."""
    rings = [(r, 1.5), (r, 0.0), (r * 0.8, -0.6), (r * 0.4, -0.9)]
    part = solid(name, [[(q * math.cos(math.pi * k / 7), y, q * math.sin(math.pi * k / 7)) for k in range(14)] for q, y in rings], mat)
    return smoothed(tint(part, mat, colour), 60.0)


def power(mat):
    """The power light, dark, and lit, a hair larger; and the switch, where it's off."""
    at = Vector((L.LIGHT["x"], 0.2, L.LIGHT["z"]))
    off = dome("light_off", L.LIGHT["r"], mat, "unlit")
    off.data.transform(Matrix.Translation(at))
    (x0, x1), (z0, z1) = L.SLIDER["x"], L.SLIDER["z"]
    w, h = x1 - x0, z1 - z0
    slider = box("slider", -w / 2, w / 2, -L.SLIDER["out"], 1.6, -h / 2, h / 2, mat)
    bevel(slider, 0.5, segments=1)
    printed(tint(slider, mat, "black"), mat, "slider", w, h, lambda co: (co.x + w / 2, h / 2 - co.z), lambda c, n: n.y < -0.9)
    return off, (dome("power_light", L.LIGHT["r"] + 0.25, mat, "lit"), at), (slider, Vector(((x0 + x1) / 2, 0.0, (z0 + z1) / 2)))


def module(mat):
    """The command module, its origin at its front's top edge's middle: its top level, then falling to the front; its label;
    the lower half behind, which goes into the slot."""
    m, (y0, z0) = L.MODULE, L.MODULE["front"]
    (back, up), w = m["crown"], m["width"] / 2
    crown = [(0.0, -m["thick"]), (0.0, -0.9), (0.9, 0.0), (back, up), (m["length"], up), (m["length"], -m["thick"])]
    body = solid("module", [[(x, y, z) for y, z in crown] for x in (-w, w)], mat)
    half, length, lower = m["tail"][0] / 2, m["tail"][1], m["tail"][2]
    tail = box("tail", -half, half, m["length"] - 1.0, m["length"] + length, -m["thick"] + 0.8, up - lower, mat)
    for part in (body, tail):
        bevel(part, 0.7, segments=2)
        tint(part, mat, "module")
    printed(body, mat, "label", 2 * w, m["thick"], lambda co: (co.x + w, -co.z), lambda c, n: n.y < -0.9)
    whole = join([body, tail], "module")
    whole.data.transform(Matrix.Rotation(RISE, 4, "X"))
    return whole, Vector((m["x"], y0, z0))


# ---- The joystick ----------------------------------------------------------------------------------------------------

def joystick(mat):
    """The joystick beside the computer, and its cable, behind it to the port in its left side: the parts that stay, and
    the shaft and the bar with their places. x along it from its middle, the shaft's end negative."""
    j = L.JOYSTICK
    (fx, fy), (tx, ty), h, r = j["foot"], j["top"], j["height"], j["r"]
    spin = Matrix.Translation((*j["at"][:2], 0.0)) @ Matrix.Rotation(math.radians(j["at"][2]), 4, "Z")
    turn = spin.to_3x3().to_4x4()
    ring = lambda w, d, z, q: [(x, y, z) for x, y in rounded(0.0, 0.0, w, d, q, 4)]                                # noqa: E731
    body = solid("joystick", [ring(fx - 5.0, fy - 5.0, 1.0, r - 1.0), ring(fx, fy, 5.0, r), ring(tx + 1.0, ty + 1.0, h - 1.4, r),
                              ring(tx - 1.6, ty - 1.6, h, r - 1.0)], mat)
    tint(body, mat, "stick_side")
    printed(body, mat, "stick", tx, ty, lambda co: (co.x + tx / 2, ty / 2 - co.y), lambda c, n: n.z > 0.9)
    body.data.transform(spin)

    (r0, r1), tall = j["radius"], j["tall"]
    circle = lambda q, z: [(q * math.cos(2 * math.pi * k / 16), q * math.sin(2 * math.pi * k / 16), z) for k in range(16)]     # noqa: E731
    shaft = solid("shaft", [circle(j["collar"], -1.0), circle(j["collar"], 1.6), circle(r0, 5.0), circle(r1, tall - 0.8),
                            circle(r1 - 0.8, tall)], mat)
    long, across, at, out = j["bar"]
    bar = solid("bar", [ring(across, long, -1.0, 1.4), ring(across, long, out - 0.8, 1.4), ring(across - 1.4, long - 1.4, out, 0.9)], mat)
    places = {"shaft": spin @ Vector((j["shaft"], 0.0, h)), "bar": spin @ Vector((at, 0.0, h))}
    for part, colour in ((shaft, "stick"), (bar, "bar")):
        part.data.transform(turn)
        smoothed(tint(part, mat, colour), 40.0)

    black = lambda o: tint(o, mat, "cable")                     # noqa: E731
    port = Vector((-L.WIDTH / 2, L.PORT["y"], L.PORT["z"] + L.FOOT))
    plug, end, _ = plugs.place(*plugs.dsub(black, black, 13.0), mat, port, (-1.0, 0.0, 0.0))
    relief, start, _ = plugs.place(*plugs.grommet(black, 3.4), mat, spin @ Vector((tx / 2, 0.0, h * 0.5)), turn @ Vector((1.0, 0.0, 0.0)))
    x, y = L.WIDTH / 2, L.DEPTH
    path = [tuple(end), (end.x - 9.0, end.y + 8.0, 13.0), (end.x - 5.0, end.y + 60.0, 2.4), (-x + 6.0, y + 12.0, 2.4), (-90.0, y + 17.0, 2.4),
            (90.0, y + 17.0, 2.4), (x + 2.0, y + 8.0, 2.4), (x + 26.0, y - 60.0, 2.4), (start.x + 4.0, start.y + 24.0, 3.0), tuple(start)]
    cable = tint(tube("cable", [Vector(p) for p in curve(path, 6)], 2.2, mat, 7), mat, "cable")
    return [body, cable] + plug + relief, {"shaft": shaft, "bar": bar}, places


# ---- The focused clip ------------------------------------------------------------------------------------------------

def module_pose(f):
    a, b, c, d, e = L.MODULE_IN
    o0, o1, o2, o3, o4 = L.MODULE_OUT
    out, lift = -ALONG * L.MODULE["out"], L.MODULE["lift"]
    pose = lambda share, up, scale=1.0: Pose(y=out.y * share, z=out.z * share + up, scale=scale)                    # noqa: E731
    if f < a or f >= o4:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < b:
        return pose(1.0, lift, HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b), 1.4))
    if f < d:
        return pose(1.0, lift * (1 - smooth(phase(f, c, d))))
    if f < e:
        return pose(1 - smooth(phase(f, d, e)), 0.0)
    if f < o1:
        return pose(smooth(phase(f, o0, o1)), 0.0)
    if f < o3:
        return pose(1.0, lift * smooth(phase(f, o1, o2)))
    t = phase(f, o3, o4)
    return pose(1.0, lift + 10.0 * ease_out(t), max(HIDDEN, 1 - ease_in(t)))


def switched_on(f):
    """1 while the computer is on, 0 while it's off; the switch takes two frames each way."""
    for off, on in ((L.POWER_OFF, L.POWER_ON), (L.POWER_OFF_2, L.POWER_ON_2)):
        if off <= f < on + 2:
            return 1 - smooth(phase(f, off, off + 2)) * (1 - smooth(phase(f, on, on + 2)))
    return 1.0


def steering(f):
    """How far the shaft leans, up the screen positive."""
    return sum(way * smooth(phase(f, start - 2, start + 1)) * (1 - smooth(phase(f, start + held, start + held + 4)))
               for start, held, way in L.STICK)


def timeline(f):
    on = switched_on(f)
    poses = {"module": module_pose(f), "slider": Pose(x=L.SLIDER["on"] * on), "power_light": Pose() if on > 0.5 else Pose(scale=HIDDEN)}
    for name, at in (("key_space", L.ANY_KEY), ("key_two", L.TWO)):
        poses[name] = Pose(z=-2.4 * tap(f, at))
    poses["shaft"] = Pose(pitch=-L.JOYSTICK["tilt"] * steering(f))
    poses["bar"] = Pose(z=-1.4 * max(tap(f, start - 3, 1) for start in L.FIRE))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    atlas = load("ti99_print.png")
    m = materials(dict(metal="#FFFFFF", plastic="#FFFFFF", video="#FFFFFF"), dict(metal=0.4, plastic=0.55, video=0.7),
                  dict(metal=atlas, plastic=atlas, video=load("ti99_screen.png")))
    mat = m["plastic"]

    static, moving = keys(mat)
    lamp, lit, slider = power(mat)
    placed = {"power_light": lit, "slider": slider, "module": module(mat)}
    machine = [smoothed(part, 35.0) for part in [aluminium(m["metal"], mat)] + case(mat) + [sill(mat)]] + [lamp] + static
    lift = Vector((0.0, 0.0, L.FOOT))                           # it stands on its feet
    for part in machine + list(moving.values()):
        part.data.transform(Matrix.Translation(lift))
    parts = {name: (obj, Vector()) for name, obj in moving.items()}
    for name, (obj, at) in placed.items():
        obj.location = at + lift
        parts[name] = (smoothed(obj, 35.0), obj.location.copy())
    stay, live, places = joystick(mat)
    for name, obj in live.items():
        obj.location = places[name]
        parts[name] = (obj, places[name].copy())
    set_, glass = monitor(mat, m["video"])
    whole = machine + [smoothed(part, 35.0) for part in stay + set_]

    solids = whole + list(moving.values()) + list(live.values())
    shade(solids + [placed["slider"][0]], solids, reach=60.0, strength=0.8, ground=0.0)
    shade([glass, placed["module"][0], lit[0]], [], strength=0.0)
    evened(set_[0], 0.85, beside_glass)
    finish("ti99", join(whole + [glass], "ti99"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "TI-99/4A", shaded=True)


if __name__ == "__main__":
    main()
