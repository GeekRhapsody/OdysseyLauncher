"""The console theme's Nintendo Switch system model (godot/themes/console/models/systems/switch.glb): the first one, with the neon blue and
the neon red Joy-Con, playing a game.

Built in Blender from switch_layout.py's measurements, whose docstring says how they were taken, lying on its back and then stood up: the
tablet, its glass let into its face, a channel down each side for a Joy-Con's rail; and the two Joy-Con, their edges rounded over and their
outer corners a quarter circle, with wells round the sticks and the buttons, L and R proud of the top corners, ZL and ZR behind them, and
the rail with its two buttons on the inner side. The printing is one texture, drawn by switch_print.py; the light is baked in, by the way
each part faces and by what stands near it.

The display is a `video` material: while the card is focused, the launcher plays the theme's video there
(godot/themes/console/videos/switch.mp4, drawn by switch_video.py), starting it again each time the clip loops (A6 Card videos); otherwise
it shows its own texture, the display switched off.

A node tree (card.finish()): the root (the turn to a three-quarter view, switch_layout.YAW and PITCH; then the model spec's fit) holding
the console; the console holding POWER, the left stick and the right Joy-Con, which holds its A.

The `focused` clip (10 s, looping): POWER wakes it, A starts the game, the left stick runs and A jumps; the right Joy-Con slides up its
rail and the game waits; it slides back down and clicks home, and the game goes on; POWER switches it off.

Four materials (satin, rubber, glass, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/switch_print.py artifacts/switch-work
    blender -b --factory-startup --python tools/console-models/switch.py -- artifacts/switch-work godot/themes/console/models/systems/switch.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import switch_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit, pane, stood  # noqa: E402
from clip import Pose, phase, smooth, wobble  # noqa: E402
from ds_lite import circle, moved, rectangle, tap  # noqa: E402
from mega_drive_cartridge import box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

ROUGHNESS = dict(satin=0.5, rubber=0.62, glass=0.24, video=0.35)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
STAND = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                   # off its back: up is up, its face to the viewer
TILT = (Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")).to_3x3()
FACE = L.DEPTH


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def on_face(x, y, h):
    return x, y, FACE + h


def turns(steps):
    return [math.pi / 2 * k / steps for k in range(steps + 1)]


def about(at, outline):
    """An outline drawn round x = 0 and y = 0, moved to a place."""
    return [(x + at[0], y + at[1]) for x, y in outline]


def flipped(part):
    """A part of the right Joy-Con made the left one's."""
    part.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
    part.data.flip_normals()
    return part


# ---- The tablet ----------------------------------------------------------------------------------------------------------------------

def slab(half, d):
    """The tablet's outline, its long edges d in, anticlockwise from its front right corner; its lips cut away at the channels' mouths."""
    (across, down), head = L.CHANNEL["mouth"], L.HEIGHT - d
    x = min(half - 0.02, L.TABLET - across)
    return [(half, d), (half, head - down), (x, head), (-x, head), (-half, head - down), (-half, d)]


def tablet(m):
    front, back, c, full = L.EDGES["front"], L.EDGES["back"], L.CHANNEL, L.TABLET
    rows = [(full, back * (1 - math.sin(a)), back * (1 - math.cos(a))) for a in turns(5)]
    rows += [(full, 0.0, c["z"][0]), (c["floor"], 0.0, c["z"][0]), (c["floor"], 0.0, c["z"][1]), (full, 0.0, c["z"][1])]
    rows += [(full, front * (1 - math.cos(a)), FACE - front * (1 - math.sin(a))) for a in turns(4)]
    walls = tint(strip("walls", [[(x, y, z) for x, y in slab(half, d)] for half, d, z in rows], m["satin"], closed=True), m["satin"], "body")
    x0, x1, _, z1 = L.EDGE_VIEW
    top, foot = PRINT.uv("top", x1 - x0, z1), PRINT.uv("foot", x1 - x0, z1)
    paint(walls, m["satin"], lambda co: top(co.x - x0, z1 - co.z), lambda s, n, kind: n.z < 0.9 and n.y > 0.75)
    paint(walls, m["satin"], lambda co: foot(co.x - x0, z1 - co.z), lambda s, n, kind: n.y < -0.75)
    rail = PRINT.uv("channel", L.HEIGHT, z1)
    paint(walls, m["satin"], lambda co: rail(co.y, z1 - co.z), lambda s, n, kind: abs(s.x) < c["floor"] + 0.01 and abs(n.x) > 0.9)
    rear = quads("rear", [([(x, y, 0.0) for x, y in slab(full, back)], (0, 0, -1))], m["satin"])
    uv = PRINT.uv("back", x1 - x0, L.HEIGHT)
    paint(rear, m["satin"], lambda co: uv(x1 - co.x, L.HEIGHT - co.y), lambda s, n, kind: True)
    feet = [tint(box("foot", *sorted((way * c["floor"], way * (full - 0.02))), 0.02, c["foot"], *c["z"], m["satin"]), m["satin"], "body") for way in (1, -1)]
    return [smoothed(walls, 40.0), rear] + feet + face(m) + edge_parts(m)


def face(m):
    """The front: the rim, the glass let into it, and the display behind the glass."""
    g, lcd = L.GLASS, L.LCD
    rim, glass, window = slab(L.TABLET, L.EDGES["front"]), rectangle(g["half"], *g["y"], g["r"], 5), rectangle(lcd["half"], *lcd["y"], lcd["r"], 2)
    x0, x1, y0, y1 = L.FACE_VIEW
    uv, parts = PRINT.uv("face", x1 - x0, y1 - y0), []
    for name, outer, hole, mat in (("rim", rim, glass, "satin"), ("glass", glass, window, "glass")):
        sheet = CutSheet()
        sheet.cut([(outer, True), (hole, True)], lambda x, y: FACE)
        into = lambda x, y: inside(outer, x, y) and not inside(hole, x, y)  # noqa: B023, E731
        sheet.fill(into, lambda x, y: FACE, 9.0)
        part = sheet.build(name, into, m[mat])
        paint(part, m[mat], lambda co: uv(co.x - x0, y1 - co.y), lambda s, n, kind: True)
        parts.append(part)
    return parts + [pane("pane", lcd, lcd["y"], FACE, (0, 0, *L.VIDEO_PX), L.VIDEO_PX, m["video"], 2)]


def standing(outline_at, up, z, m, name, tone="body"):
    """A key on the tablet's top edge, up off it, its edge bevelled: outline_at(d) is its (x, z) outline d in from its widest."""
    rings = [[(x, L.HEIGHT + h, z + q) for x, q in outline_at(d)] for d, h in ((0.0, -0.4), (0.0, up - 0.25), (0.25, up))]
    return smoothed(tint(solid(name, rings, m["satin"]), m["satin"], tone), 30.0)


def pill(half, tall, r):
    return lambda d: [(-x, y) for x, y in reversed(rectangle(half - d, d - tall, tall - d, max(0.2, r - d), 5))]


def edge_parts(m):
    """What stands proud of the top edge: the volume rocker and the game card's door."""
    v, c = L.VOLUME, L.CARD
    out = []
    for spec, r in ((v, 2.2), (c, 1.6)):
        (a, b), (z0, z1) = spec["x"], spec["z"]
        part = standing(pill((b - a) / 2, (z1 - z0) / 2, r), spec["up"], (z0 + z1) / 2, m, "key")
        out.append(moved(part, Matrix.Translation(((a + b) / 2, 0.0, 0.0))))
    return out


# ---- A Joy-Con, the right one; flipped() makes the left ---------------------------------------------------------------------------------

def plan(d):
    """Its outline d in from its widest, anticlockwise from its inner foot; its inner edge is all but square."""
    r, x, e = L.CORNER, L.HALF - L.CORNER, min(d * 0.3, 0.5)
    q = max(0.3, 1.4 - d * 0.2)
    a = L.INNER + e
    return ([(a, d + q), (a + q * 0.3, d + q * 0.3), (a + q, d)] + L.arc(x, r, r - d, -90, 0, 12)
            + [(px, L.HEIGHT - y) for px, y in reversed(L.arc(x, r, r - d, -90, 0, 12))] + [(a + q, L.HEIGHT - d), (a + q * 0.3, L.HEIGHT - d - q * 0.3), (a, L.HEIGHT - d - q)])


def wells(right):
    """What is let into its face: each one's outline and how deep."""
    fours, stick = (L.UPPER, L.LOWER) if right else (L.LOWER, L.UPPER)
    out = [(circle(at, L.KEY["well"], 24), 1.6) for at in L.four(fours).values()] + [(circle((L.MIDDLE, stick), L.STICK["hole"], 40), -L.STICK["floor"])]
    if right:
        return out + [(circle(L.HOME["at"], L.HOME["r"] + 0.2, 28), 0.9)]
    return out + [(about(L.CAPTURE["at"], rectangle(L.CAPTURE["half"] + 0.2, -L.CAPTURE["half"] - 0.2, L.CAPTURE["half"] + 0.2, 0.7, 3)), 0.9)]


def shell(m, colour, right):
    (fi, fd), (bi, bd) = L.ROUND["front"], L.ROUND["back"]
    rows = [(bi * (1 - math.sin(a)), bd * (1 - math.cos(a))) for a in turns(6)]
    rows += [(fi * (1 - math.cos(a)), FACE - fd * (1 - math.sin(a))) for a in turns(6)]
    walls = tint(strip("shell", [[(x, y, z) for x, y in plan(d)] for d, z in rows], m["satin"], closed=True), m["satin"], colour)
    edge, cut = plan(fi), wells(right)
    into = lambda x, y: inside(edge, x, y) and not any(inside(hole, x, y) for hole, _ in cut)  # noqa: E731
    sheet = CutSheet()
    ring = [(circle(L.HOME["at"], L.HOME["ring"], 32), True)] if right else []
    sheet.cut([(edge, True)] + [(hole, True) for hole, _ in cut] + ring, lambda x, y: FACE)
    sheet.fill(into, lambda x, y: FACE, 4.2)
    top = tint(sheet.build("face", into, m["satin"]), m["satin"], colour)
    if right:
        (hx, hy), r = L.HOME["at"], L.HOME["ring"]
        paint(top, m["satin"], PRINT.swatch("ring"), lambda c, n, kind: math.hypot(c.x - hx, c.y - hy) < r)
    parts = [smoothed(walls, 40.0), top]
    for hole, deep in cut:
        parts += well(hole, on_face, deep, m["satin"], colour + "_well", "pit", tint=tint)
    return parts


def rear(m, right):
    """Its back, printed, and the button that frees it from the rail."""
    outline = plan(L.ROUND["back"][0])
    part = quads("rear", [([(x, y, 0.0) for x, y in outline[5:] + outline[:5]], (0, 0, -1))], m["satin"])
    x0, x1, _, y1 = L.JOYCON_VIEW
    uv = PRINT.uv("back_r" if right else "back_l", x1 - x0, y1)
    across = (lambda co: x1 - co.x) if right else (lambda co: co.x - x0)                      # seen from behind; the left one's is drawn as it lands once flipped
    paint(part, m["satin"], lambda co: uv(across(co), y1 - co.y), lambda c, n, kind: True)
    x, y, r = L.RELEASE
    button = tint(lathe("release", [(r, -0.4), (r, 0.9), (r - 0.5, 1.3), (0.0, 1.4)], m["satin"], 20), m["satin"], "key")
    return [part, smoothed(moved(button, Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.pi, 4, "X")), 40.0)]


def corner_path(offset, a0, a1, steps, lead=None):
    """A line round the top outer corner, offset out from it, from a0 degrees round to a1; then along the top to x = lead."""
    r, cx = L.CORNER, L.HALF - L.CORNER
    line = L.arc(cx, L.HEIGHT - r, r + offset, a0, a1, steps)
    return line + ([(x, L.HEIGHT + offset) for x in (lead + 1.4, lead)] if lead else [])


def shoulder(m):
    """R: a band round the top outer corner, proud of the case, dying away at both ends."""
    s, steps = L.SHOULDER, 14
    z0, z1 = s["z"]

    def line(offset, z):
        base, far = corner_path(0.0, s["end"], 90.0, steps, s["start"]), corner_path(1.0, s["end"], 90.0, steps, s["start"])
        return [(x + (u - x) * q, y + (v - y) * q, z) for k, ((x, y), (u, v)) in enumerate(zip(base, far)) for q in [offset * min(1.0, k * 0.55, 1.0 if k < len(base) - 1 else 0.5)]]
    rows = [line(-0.4, z0 - 0.2), line(s["out"] - 0.5, z0), line(s["out"], z0 + 0.5), line(s["out"], z1 - 1.0), line(s["out"] - 0.45, z1 - 0.2), line(s["out"] - 1.1, z1 + 0.25), line(-1.6, z1 + 0.45)]
    return smoothed(tint(strip("shoulder", rows, m["satin"]), m["satin"], "key"), 50.0)


def trigger(m, colour):
    """ZR behind it, sloping back out of the case, and the case's own swelling round it."""
    t, r, cx, cy = L.TRIGGER, L.CORNER, L.HALF - L.CORNER, L.HEIGHT - L.CORNER

    def crescent(out, deep, a0, a1, z):
        return [(x, y, z) for x, y in L.arc(cx, cy, r + out, a1, a0, 12) + L.arc(cx, cy, r - deep, a0, a1, 12)]
    a0, a1 = t["angles"]
    key = solid("trigger", [crescent(o, d, a0 - q, a1 + q, z) for o, d, q, z in (
        (-3.4, t["deep"] - 1.0, 7, t["back"]), (-2.2, t["deep"], 4, t["back"] + 0.5), (-0.2, t["deep"], 1, -1.6), (0.7, t["deep"], 0, 2.0), (0.9, t["deep"], 0, t["z"]))], m["satin"])
    swell = solid("swell", [crescent(-4.0, t["deep"] + o, a0 + 2, a1 - 2, z) for o, z in ((0.6, -3.2), (1.6, -2.6), (4.2, -0.6), (6.2, 0.6))], m["satin"])
    return [smoothed(tint(key, m["satin"], "gloss"), 40.0), smoothed(tint(swell, m["satin"], colour), 50.0)]


def rail(m, colour, right):
    """The rail on its inner side, its two buttons and the sync button; the right one's infrared window."""
    s, (z0, z1), x1 = L.RAIL, L.RAIL["z"], L.INNER + 0.3
    x0, z = L.INNER - s["out"], (z0 + z1) / 2
    bar = tint(box("rail", x0, x1, *s["y"], z0, z1, m["satin"]), m["satin"], "rail")
    uv = PRINT.uv("rail_r" if right else "rail_l", L.HEIGHT, L.DEPTH)
    paint(bar, m["satin"], lambda co: uv(co.y, L.DEPTH - co.z), lambda c, n, kind: n.x < -0.9)
    parts = [bar]
    (long, tall), up = L.SIDE_KEY["half"], L.SIDE_KEY["up"]
    for y in L.SIDE_KEYS:
        rings = [[(x0 - h, y + a, z + b) for a, b in reversed(rectangle(long - d, d - tall, tall - d, 1.2 - d, 4))] for d, h in ((0.0, -0.1), (0.0, up - 0.1), (0.1, up))]
        parts.append(smoothed(tint(solid("side_key", rings, m["satin"]), m["satin"], colour), 30.0))
    if right:
        c = L.CAMERA
        window = [(x, z) for x, z in rectangle((c["x"][1] - c["x"][0]) / 2, *c["z"], 1.2, 4)]
        middle = sum(c["x"]) / 2
        parts.append(tint(quads("camera", [([(x + middle, -0.06, q) for x, q in window[3:] + window[:3]], (0, -1, 0))], m["glass"]), m["glass"], "glass"))
    return parts


def joycon(m, colour, right):
    """A Joy-Con without what moves, on the console, its left one flipped before its printed parts are turned round."""
    parts = shell(m, colour, right) + rear(m, right) + [shoulder(m)] + trigger(m, colour) + rail(m, colour, right)
    parts += [moved(key(m, name), Matrix.Translation(on_face(x, y, 0.0))) for name, (x, y) in keys(right).items() if name != "a"]
    x, y = L.PLUS if right else L.MINUS
    long, thick = (L.PLUS_ARM if right else L.BAR["half"]), L.BAR["thick"]
    for a, b in ((long, thick), (thick, long)) if right else ((long, thick),):
        parts.append(moved(low_key(m, rectangle(a, -b, b, 0.35, 2), L.BAR["up"], "bar"), Matrix.Translation(on_face(x, y, 0.0))))
    if right:
        parts.append(moved(printed_key(m, circle((0.0, 0.0), L.HOME["r"], 28), 0.12, "home", L.HOME["r"]), Matrix.Translation(on_face(*L.HOME["at"], 0.0))))
        parts.append(moved(stick(m), Matrix.Translation(on_face(L.MIDDLE, L.LOWER, 0.0))))
        return parts
    h = L.CAPTURE["half"]
    parts.append(moved(printed_key(m, rectangle(h, -h, h, 0.6, 3), 0.25, "capture", h), Matrix.Translation(on_face(*L.CAPTURE["at"], 0.0))))
    return [flipped(part) for part in parts]


def keys(right):
    """The four buttons' names and places; the left Joy-Con's are drawn flipped, so its left is further out."""
    at = L.four(L.UPPER if right else L.LOWER)
    names = dict(up="x", left="y", right="a", down="b") if right else dict(up="up", left="right", right="left", down="down")
    return {name: at[way] for way, name in names.items()}


def key(m, name):
    """One of the four about its middle, a shallow dome, its letter or arrow on it."""
    k = L.KEY
    r, up, dome = k["r"], k["up"], k["dome"]
    part = lathe("key", [(r, -1.5), (r, up - dome - 0.45), (r - 0.14, up - dome - 0.18), (r - 0.5, up - dome), (r * 0.55, up - 0.08), (0.0, up)], m["satin"], 28)
    return smoothed(face_of(tint(part, m["satin"], "key"), m, name, r), 60.0)


def face_of(part, m, name, r):
    """A key's printing on its top; the left Joy-Con's own keys are printed as they land once flipped."""
    uv, way = PRINT.uv("key_" + name, 2 * r, 2 * r), -1 if name in ("up", "down", "left", "right", "capture") else 1
    paint(part, m["satin"], lambda co: uv(way * co.x + r, r - co.y), lambda c, n, kind: n.z > 0.8)
    return part


def low_key(m, outline, up, name):
    rings = [[(x, y, z) for x, y in (inset(outline, d) if d else outline)] for d, z in ((0.0, -0.5), (0.0, up - 0.2), (0.2, up))]
    return smoothed(tint(solid(name, rings, m["satin"]), m["satin"], "key"), 30.0)


def printed_key(m, outline, up, name, half):
    return face_of(low_key(m, outline, up, name), m, name, half)


def stick(m):
    """A stick about its middle, at the face's height: its flared foot, its neck and its cap, whose top is hollowed inside a ring."""
    s = L.STICK
    r, up, under = s["cap"], s["up"], s["under"]
    neck = lathe("neck", [(6.0, s["floor"] + 0.1), (5.9, -1.8), (5.2, -0.5), (4.2, 0.5), (3.4, 1.4), (3.1, 3.4), (4.6, under)], m["rubber"], 28)
    cap = lathe("cap", [(4.6, under), (6.6, under + 0.25), (r - 0.25, under + 0.9), (r, under + 1.4), (r, up - 0.9), (r - 0.25, up - 0.3), (r - 0.75, up), (r - 1.5, up), (r - 2.0, up - 0.35), (0.0, up - 0.75)], m["rubber"], 40)
    tint(neck, m["rubber"], "neck")
    tint(cap, m["rubber"], "rubber")
    uv = PRINT.uv("cap", 2 * r, 2 * r)
    paint(cap, m["rubber"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.5 and c.z > up - 1.0)
    return join([smoothed(neck, 50.0), smoothed(cap, 50.0)], "stick")


# ---- The focused clip --------------------------------------------------------------------------------------------------------------------

def timeline(f):
    raised = L.RISE * smooth(phase(f, *L.UP)) - (L.RISE + 0.8) * phase(f, *L.DOWN) ** 2 + 0.8 * smooth(phase(f, L.DOWN[1], L.DOWN[1] + 3))
    pushed = smooth(phase(f, L.PLAY - 2, L.PLAY + 4)) * (1 - smooth(phase(f, L.PAUSE - 2, L.PAUSE + 6))) + smooth(phase(f, L.RESUME - 6, L.RESUME)) * (1 - smooth(phase(f, L.OFF - 8, L.OFF - 2)))
    knock = wobble(f, L.DOWN[1], -0.5, 8.0, 5.0) if f >= L.DOWN[1] else 0.0
    return {"power": Pose(z=-L.POWER["press"] * max(tap(f, L.ON - 3), tap(f, L.OFF - 3))), "stick_l": Pose(x=1.5 * pushed, spin=17.0 * pushed),
            "joycon_r": Pose(z=raised), "a": Pose(y=L.KEY["press"] * max(tap(f, at - 2) for at in L.pressed())), "switch": Pose(z=knock)}


def faded(objects):
    """The light falling off down the console, over what lit() baked."""
    for obj in objects:
        mesh = obj.data
        layer, bright = mesh.color_attributes["Shade"], {k for k, mat in enumerate(mesh.materials) if mat.name == "video"}
        for p in mesh.polygons:
            for i in p.loop_indices:
                up = (obj.matrix_world @ mesh.vertices[mesh.loops[i].vertex_index].co).z / L.HEIGHT
                v = layer.data[i].color[0] * (1.0 if p.material_index in bright else 1.0 - L.FALL * (1.0 - min(1.0, max(0.0, up))))
                layer.data[i].color = (v, v, v, 1.0)


# ---- Main ------------------------------------------------------------------------------------------------------------------------------

def held(parts, name, at):
    """Parts joined into one that moves, stood up, its mesh about its place in the console; and that place."""
    part = stood([join(parts, name) if len(parts) > 1 else parts[0]], STAND)[0]
    where = STAND.to_3x3() @ Matrix.Translation(at).translation
    part.data.transform(Matrix.Translation(-where))
    part.name = part.data.name = name
    part.location = where
    return part, where


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    prints, still = (bpy.data.images.load(os.path.join(images, f"switch_{name}.png")) for name in ("print", "still"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(satin=prints, rubber=prints, glass=prints, video=still))

    body = join(tablet(m), "switch")
    left = join(joycon(m, "blue", False), "joycon_l")
    p, a_at = L.POWER, on_face(*keys(True)["a"], 0.0)
    button = moved(standing(pill(p["r"], p["r"], p["r"] - 0.05), p["up"], p["z"], m, "power"), Matrix.Translation((p["x"], 0.0, 0.0)))
    right, right_at = held(joycon(m, "red", True), "joycon_r", (L.MIDDLE, L.HEIGHT / 2, L.DEPTH / 2))
    parts = dict(power=held([button], "power", (p["x"], L.HEIGHT, p["z"])), stick_l=held([moved(stick(m), Matrix.Translation(on_face(-L.MIDDLE, L.UPPER, 0.0)))], "stick_l", (-L.MIDDLE, L.UPPER, FACE)),
                 joycon_r=(right, right_at), a=held([moved(key(m, "a"), Matrix.Translation(a_at))], "a", a_at))
    stood([body, left], STAND)

    moving = {name: part for name, (part, _) in parts.items()}
    near = dict(reach=9.0, strength=0.62, rays=56)
    shade([body, left, moving["power"], moving["stick_l"]], [body, left, moving["stick_l"]], **near)
    shade([right, moving["a"]], [right, moving["a"]], **near)                 # by itself, as its inner side shows when it's up
    lit([body, left] + list(moving.values()), L.plastic, TILT)
    faded([body, left] + list(moving.values()))
    parts["a"] = (moving["a"], parts["a"][1] - right_at, "joycon_r")
    finish("switch", join([body, left], "switch"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Switch", shaded=True, turns=True)


if __name__ == "__main__":
    main()
