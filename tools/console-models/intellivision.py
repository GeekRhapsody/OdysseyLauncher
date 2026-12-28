"""The console theme's Intellivision system model (godot/themes/console/models/systems/intellivision.glb): Mattel's Intellivision, one hand
controller in its dock and the other out in front of it on its coiled cord.

Built in Blender from the real one's measurements (intellivision_layout.py: its photographs' cameras solved with its shape). The case is one
solid through its outlines, bowed at the front and back, on its narrower dark base; the gold plates' beds, the docks, the switches' well and
the cartridge slot are cut into it. The gold plates and the vents are one picture seen from above, the wood grain panels another. A
controller is a rounded slab, its keypad's glossy surround and its disc's collar standing out of its face, the disc on its own.

The way each face turns to the light (colecovision_layout.plastic) and the shade in the hollows (relief.shade) are baked into the vertex
colours, so the dark brown keeps its shape on a dark grid. It has no light of any kind: the real one has none.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (home in the slot, shrunk to nothing), the OFF-ON
switch, RESET, and the free controller's disc and one of its side buttons.

The `focused` clip (8 s, looping) plays a cartridge: it slides into the slot in the right side and the switch goes to ON; the disc tips round
under a thumb and the side button fires, again and again; RESET; then the switch goes to OFF and the cartridge slides out and goes.

Two materials (case, metal) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/intellivision_print.py artifacts/intellivision
    blender -b --factory-startup --python tools/console-models/intellivision.py -- artifacts/intellivision godot/themes/console/models/systems/intellivision.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import intellivision_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from colecovision import diced, level, paced, spread, tap, tube  # noqa: E402
from mega_drive_cartridge import boolean, box, join, material  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.5, metal=0.4)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.08                                                   # how far what lies on a face stands out of it
THIN = dict(case=0.56, controller=0.5, cord=0.6, core=0.6, base=0.3, wood=0.86)  # what is about a pixel wide in the grid, where anything too dark breaks up into dots: the least of its colour each shows


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def printed(obj, mat, name, place, faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def above(co):
    return co.x, co.y


def cut(obj, cutter, tone, mat):
    """Cuts a hole; the faces it leaves take a tone."""
    mark = bpy.data.materials.get("cut") or material("cut", "#FF00FF", 0.5)
    cutter.data.materials.clear()
    cutter.data.materials.append(mark)
    boolean(obj, cutter)
    paint(obj, mat, ATLAS.swatch(tone), lambda c, n, name: name == "cut")
    obj.data.materials.pop(index=obj.data.materials.find("cut"))
    return obj


def middle(x0, x1, y0, y1):
    return (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0


# ---- The console ---------------------------------------------------------------------------------------------------------------------

def bowed(half, deep, bow, r, steps=10):
    """The case from above, anticlockwise from its front left corner: its front and back bow out, its corners are rounded."""
    edge = lambda x: deep + bow * (1 - (x / half) ** 2)  # noqa: E731
    flat = half - r
    front = [(-flat + 2 * flat * k / steps, -edge(-flat + 2 * flat * k / steps)) for k in range(steps + 1)]
    turn = [(half - r + r * math.sin(math.radians(a)), -edge(flat) + r - r * math.cos(math.radians(a))) for a in (30, 60, 90)]
    right = front + turn + [(x, -y) for x, y in reversed(turn)]
    back = [(-x, -y) for x, y in front]
    return right + back + [(-x, -y) for x, y in turn] + [(-x, y) for x, y in reversed(turn)]


def rim(name):
    """The bed of a gold plate: the case's rounded slope down to it, as a cutter."""
    cx, cy, w, h = middle(*L.PLATES[name])
    return solid("bed", [level(rounded(cx, cy, w + 2 * out, h + 2 * out, 2.6 + out, 3), z) for out, z in L.RIM] + [level(rounded(cx, cy, w + 9.6, h + 9.6, 7.4, 3), L.TOP + 3.0)], None)


def docks(body, mat):
    """The two docks, open at the case's ends, the notches beside the controller lying in one, and the well in the empty one."""
    d, b = L.DOCK, L.BUTTONS["b"]
    for way in (-1, 1):
        inner, wall, tone = d["x"], 189.0, "floor" if way < 0 else "gap"
        for x0, x1, z in ((inner, wall, d["ledge"]), (wall - 1.0, 215.0, d["side"])):
            cut(body, box("dock", *sorted((way * x0, way * x1)), -d["y"], d["y"], z, L.TOP + 4.0, mat), tone, mat)
    cut(body, box("notch", L.PAD["at"] + b[1][0] - 2.0, L.PAD["at"] - b[1][0] + 5.0, -d["y"] - 1.6, d["y"] + 1.6, d["ledge"] + 3.0, L.TOP + 4.0, mat), "gap", mat)
    x0, x1, half = d["well"]
    cut(body, box("well", -x1, -x0, -half, half, d["floor"], d["ledge"] + 1.0, mat), "floor", mat)


def slot(part, mat):
    s = L.SLOT
    return cut(part, box("slot", 198.0 - s["deep"], 210.0, -s["y"], s["y"], *s["z"], mat), "dark", mat)


def case(m):
    """The case: its outlines, everything cut into it, its top seen from above."""
    mat = m["case"]
    body = tint(solid("case", [level(bowed(half, deep, L.BOW, L.CORNER), z) for z, half, deep in L.SHELL], mat), mat, "case")
    for name in L.PLATES:
        cut(body, rim(name), "case", mat)
    docks(body, mat)
    slot(body, mat)
    diced(body, spread(-160.0, 160.0, 32.0), (-41.0, 41.0))
    printed(body, mat, "top", above, lambda c, n, name: n.z > 0.99 and c.z > L.TOP - 0.1)
    return smoothed(body, 32.0)


def plates(m):
    """The gold plates in their beds, the switches' well open in the front one."""
    parts = []
    x0, x1, y0, y1 = L.WELL
    for name in L.PLATES:
        cx, cy, w, h = middle(*L.PLATES[name])
        plate = solid("plate", [level(rounded(cx, cy, w + 0.8, h + 0.8, 3.0, 3), z) for z in (L.GOLD - 0.8, L.GOLD)], m["metal"])
        if name == "front":
            hole = solid("hole", [level(rounded(*middle(x0, x1, y0, y1), 4.0, 4), z) for z in (L.GOLD - 3.0, L.GOLD + 3.0)], m["case"])
            cut(plate, hole, "gap", m["case"])
        diced(plate, spread(-150.0, 60.0, 30.0) + [x0 - 4.0, x1 + 2.0], [y0 - 3.0, y1 + 3.0] if name == "front" else ())
        parts.append(printed(plate, m["metal"], "top", above, lambda c, n, kind: n.z > 0.9))
    return parts


def well(m, body):
    """The switches' well under the front plate."""
    x0, x1, y0, y1 = L.WELL
    hole = solid("hole", [level(rounded(*middle(x0, x1, y0, y1), 4.0, 4), z) for z in (L.WELL_FLOOR, L.TOP)], m["case"])
    cut(body, hole, "floor", m["case"])


def wood(m):
    """The wood grain panels on the front and the back, bowed as the case is."""
    parts, (w1, z1), (w0, z0), r = [], L.WOOD["top"], L.WOOD["foot"], 3.0
    outline = lambda t: [(t * w0, z0), (t * (w0 - 0.4), z0 + 4.0), (t * (w1 + 0.9), z1 - r), (t * (w1 - r if abs(t) == 1 else w1), z1)]  # noqa: E731
    for way in (-1, 1):
        columns = []
        for t in spread(-1.0, 1.0, 0.125):
            rows = outline(t)
            columns.append([(x, way * (113.2 - 1.0 * max(0.0, (z - 46.0) / 8.0) + L.BOW * (1 - (x / 198.0) ** 2) + ON), z) for x, z in rows])
        faces = [([a[k], b[k], b[k + 1], a[k + 1]], (0, way, 0)) for a, b in zip(columns, columns[1:]) for k in range(3)]
        parts.append(printed(quads("wood", faces, m["case"]), m["case"], "wood", lambda co, way=way: (-way * co.x, co.z)))
    return parts


def base(m):
    mat = m["case"]
    part = solid("base", [level(bowed(half, deep, 2.0 + (L.BOW - 2.0) * smooth(phase(z, 10.0, 24.0)), L.CORNER), z) for z, half, deep in L.BASE], mat)
    slot(tint(part, mat, "base"), mat)
    diced(part, spread(-160.0, 160.0, 64.0))
    return smoothed(part, 40.0)


def reset(m):
    x0, x1, y0, y1 = L.RESET["box"]
    at = Vector(((x0 + x1) / 2, (y0 + y1) / 2, L.RESET["top"]))
    w, h, deep = x1 - x0, y1 - y0, L.RESET["top"] - L.WELL_FLOOR - 1.6
    part = solid("reset", [level(rounded(0.0, 0.0, w - 2 * i, h - 2 * i, 2.4 - i, 3), z) for i, z in ((0.0, -deep), (0.0, -0.8), (0.7, 0.0))], m["case"])
    return smoothed(tint(part, m["case"], "switch"), 30.0), at


def power(m):
    """The OFF-ON switch, OFF, the ridge across it for a fingertip."""
    p, (r0, r1) = L.POWER, L.POWER["ridge"]
    x0, x1, y0, y1 = p["box"]
    at = Vector((x0, 0.0, 0.0))
    line = [(x0, L.WELL_FLOOR + 0.2), (x1, L.WELL_FLOOR + 0.2), (x1, p["top"]), (r1 + 4.6, p["top"]), (r1 + 1.6, p["top"] - 1.4), (r1, p["high"] - 0.4), (r1 - 0.6, p["high"]), (r0 + 0.4, p["high"]),
            (r0, p["high"] - 0.4), (r0 - 1.4, p["top"] - 0.9), (r0 - 3.6, p["top"]), (x0, p["top"])]
    part = solid("power", [[(x - x0, y, z) for x, z in line] for y in (y0, y1)], m["case"])
    return smoothed(tint(part, m["case"], "switch"), 30.0), at


# ---- The controllers, in their own frame -----------------------------------------------------------------------------------------------

DOCKED = Matrix.Translation((L.PAD["at"], 0.0, L.TOP)) @ Matrix.Rotation(math.radians(90.0), 4, "Z")
FREE = Matrix.Translation((*L.seen(*L.PAD_AT), L.PAD["thick"])) @ Matrix.Rotation(math.radians(L.PAD_TURN - L.YAW), 4, "Z")


def slab(half, b0, b1, r=2.4):
    return rounded(*middle(-half, half, b0, b1), r, 2)


def surround(m):
    """The keypad's glossy surround, sloping down to the key plate, and the plate."""
    rows = [level(rounded(0.0, 0.0, 2 * a, 2 * b, r, 4), c) for a, b, r, c in L.BEZEL]
    (ha, hb), c = L.KEY_PLATE["half"], L.KEY_PLATE["c"]
    face = quads("key_plate", [(level(rounded(0.0, 0.0, 2 * ha, 2 * hb, L.KEY_PLATE["r"], 4), c), (0, 0, 1))], m["metal"])
    return [tint(smoothed(strip("surround", rows, m["case"], closed=True), 50.0), m["case"], "gloss"), printed(face, m["metal"], "pad", lambda co: (co.y, -co.x))]


def disc(m):
    """The metal disc, its origin at its foot in its collar."""
    r, h = L.DISC["r"], L.DISC["top"] - 1.0
    part = tint(smoothed(lathe("disc", [(r - 1.2, 0.9), (r, 1.3), (r, h - 0.5), (r - 0.5, h)], m["case"], 40), 30.0), m["case"], "dark")
    ring = [((r - 0.5) * math.cos(2 * math.pi * k / 40), (r - 0.5) * math.sin(2 * math.pi * k / 40), h) for k in range(40)]
    face = printed(quads("face", [(ring, (0, 0, 1))], m["metal"]), m["metal"], "disc", above)
    return join([part, face], "disc"), Vector((0.0, L.DISC["b"], 1.0))


def collar(m):
    """The raised collar the disc sits in, its floor."""
    mat = m["case"]
    part = tint(smoothed(lathe("collar", list(L.DISC["collar"]), mat, 40), 60.0), mat, "case")
    paint(part, mat, ATLAS.swatch("gloss"), lambda c, n, name: math.hypot(c.x, c.y) < 21.0)
    floor = [(19.0 * math.cos(2 * math.pi * k / 40), 19.0 * math.sin(2 * math.pi * k / 40), 0.1) for k in range(40)]
    parts = [part, tint(quads("floor", [(floor, (0, 0, 1))], mat), mat, "dark")]
    for p in parts:
        p.data.transform(Matrix.Translation((0.0, L.DISC["b"], 0.0)))
    return parts


def button(m, way, b0, b1):
    """A side button, its origin on the controller's side."""
    (c0, c1), out = L.BUTTONS["c"], L.BUTTONS["out"]
    rings = [[(way * a, b, c) for b, c in ((-(b1 - b0) / 2 + i, c0 + i * 0.4), ((b1 - b0) / 2 - i, c0 + i * 0.4), ((b1 - b0) / 2 - i, c1 - i * 0.4), (-(b1 - b0) / 2 + i, c1 - i * 0.4))]
             for a, i in ((-1.0, 0.0), (out - 0.6, 0.0), (out, 0.7))]
    return tint(solid("button", rings, m["case"]), m["case"], "button"), Vector((way * L.PAD["half"], (b0 + b1) / 2, 0.0))


def controller(m, frame, free):
    """A controller, standing in frame: what stays still, and (when free) what moves: {name: (part, place)}."""
    mat, (b0, b1) = m["case"], L.PAD["b"]
    body = tint(solid("controller", [level(slab(L.PAD["half"] - i, b0 + end, b1 - i * 0.6), c) for c, i, end in L.PAD_ROWS], mat), mat, "case")
    paint(body, mat, ATLAS.swatch("gap"), lambda c, n, name: -10.3 < c.z < -9.75)
    diced(body, (), spread(-60.0, 40.0, 20.0))
    still = [smoothed(body, 40.0), tint(box("tongue", -28.5, 28.0, b1 - 1.0, b1 + 1.7, -4.4, -1.2, mat), mat, "gloss"), *surround(m), *collar(m)]
    moving = {"disc": disc(m)}
    for way in (-1, 1):
        for k, (low, high) in enumerate(L.BUTTONS["b"]):
            moving[f"button_{way}_{k}"] = button(m, way, low, high)
    kept = {name: "fire" if name != "disc" else name for name in ("disc", "button_1_0")} if free else {}
    for name, (part, at) in moving.items():
        if name not in kept:
            part.data.transform(Matrix.Translation(at))
            still.append(part)
    for part in still:
        part.data.transform(frame)
    for name in kept:
        moving[name][0].data.transform(frame.to_3x3().to_4x4())
    return still, {new: (moving[name][0], frame @ moving[name][1]) for name, new in kept.items()}


def cord(m):
    """The free controller's cord: out of its end, coiled up the console's side and over into the dock's well. A dark core
    closes the coil's gaps, which would break up into dots in the grid."""
    c, mat, steps = L.CORD, m["case"], L.CORD["steps"]
    start, out = FREE @ Vector((22.0, L.PAD["b"][1] - 1.0, -7.0)), FREE.to_3x3() @ Vector((0.0, 1.0, 0.0))
    line = paced([start, start + out * 9.0, *[Vector(p) for p in L.CORD_PATH]], c["pitch"] / steps)
    normal, end, centre = Vector((0.0, 0.0, 1.0)), len(line), []
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, end - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        r = c["coil"] * smooth(phase(k, 58, 96)) * (1 - 0.5 * smooth(phase(k, end - 12, end)))
        a = 2 * math.pi * k / steps
        centre.append(p + (normal * math.cos(a) + ahead.cross(normal) * math.sin(a)) * r)
    wire = tint(tube("cord", centre[:52:4] + centre[52:], c["wire"], c["sides"], mat), mat, "cord")
    return [wire, tint(tube("core", line[90:end - 8:8], c["core"], 8, mat), mat, "core")]


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------------

INSIDE = 60.0        # the cartridge's origin, this far in from its outer end: inside the console, so that hidden it doesn't count in the fit


def cartridge(m):
    """The cartridge: a slab whose outer end slopes down to its label, four finger grooves at each side."""
    mat, (length, w, t), (run, foot), half = m["case"], L.CART["size"], L.CART["slope"], L.CART["size"][1] / 2
    line = [(-length, -t / 2), (0.0, -t / 2), (0.0, foot - t / 2), (-run, t / 2), (-length, t / 2)]
    parts = [tint(solid("cartridge", [[(x + INSIDE, y, z) for x, z in line] for y in (-half, half)], mat), mat, "cart")]
    deep, count, pitch = L.CART["grips"]
    first = INSIDE - run - 4.0
    grooves = [(level([(x, way * half), (x, way * (half - deep)), (x - 2.8, way * (half - deep)), (x - 2.8, way * half)], t / 2 + ON), (0, 0, 1))
               for x in (first - pitch * k for k in range(count)) for way in (-1, 1)]
    parts.append(tint(quads("grooves", grooves, mat), mat, "deep"))
    a, b = Vector((INSIDE, 0.0, foot - t / 2)), Vector((INSIDE - run, 0.0, t / 2))
    up, (lw, lh) = (b - a).normalized(), L.CART["label"]
    out, low = Vector((up.z, 0.0, -up.x)) * ON, a + up * (((b - a).length - lh) / 2)
    corner = lambda y, h: tuple(low + up * h + out + Vector((0.0, y, 0.0)))  # noqa: E731
    face = quads("label", [([corner(-lw / 2, 0.0), corner(lw / 2, 0.0), corner(lw / 2, lh), corner(-lw / 2, lh)], tuple(out))], m["metal"])
    printed(face, m["metal"], "label", lambda co: (co.y, (co - low).dot(up)))
    return join([*parts, face], "cartridge"), Vector((198.0 + L.CART["out"] - INSIDE, 0.0, sum(L.SLOT["z"]) / 2 - 1.5))


# ---- The light in it -------------------------------------------------------------------------------------------------------------------

def lit(objects):
    """Bakes the way each part faces (colecovision_layout.plastic) over its shade: all of it into the plastic, little into the gold. THIN's
    parts keep off black."""
    for obj in objects:
        mesh = obj.data
        least = THIN.get(obj.name.split(".")[0], 0.0)
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            gold = mesh.materials[p.material_index].name == "metal"
            for i in p.loop_indices:
                v, open_ = L.plastic(normals[i]), layer.data[i].color[0]
                v = (0.4 + 0.6 * open_) * (0.86 + 0.14 * v) if gold else max(open_ * v, least)
                layer.data[i].color = (v, v, v, 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------------

AWAY = 74.0          # how far out of its seat the cartridge appears
TIP = 6.0            # how far the disc tips, in degrees
FIRES = (84, 96, 108, 128, 140, 156)


def cartridge_at(f):
    """How far the cartridge is out of its seat, and its size: it appears off the slot, slides in, stays while the game is played and slides out."""
    if f < 6 or f >= 224:
        return 0.0, HIDDEN
    if f < 16:
        return AWAY, HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 14))
    if f < 34:
        return AWAY * (1 - smooth(phase(f, 16, 34))), 1.0
    if f < 202:
        return 0.0, 1.0
    return AWAY * ease_out(phase(f, 202, 216)), max(HIDDEN, 1 - ease_in(phase(f, 213, 224)))


def timeline(f):
    out, size = cartridge_at(f)
    on = smooth(phase(f, 42, 48)) * (1 - smooth(phase(f, 192, 198)))
    play = smooth(phase(f, 62, 72)) * (1 - smooth(phase(f, 162, 172)))
    round_ = 2 * math.pi * 3.0 * smooth(phase(f, 62, 172))
    fire = max(tap(f, at) for at in FIRES)
    turn = math.radians(L.PAD_TURN - L.YAW)
    return {"cartridge": Pose(x=out, scale=size), "power": Pose(x=L.POWER["travel"] * on), "reset": Pose(z=-1.4 * tap(f, 178, 3)),
            "disc": Pose(pitch=TIP * play * math.cos(round_), roll=TIP * play * math.sin(round_)),
            "fire": Pose(x=-1.4 * fire * math.cos(turn), y=-1.4 * fire * math.sin(turn))}


# ---- Main ------------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    atlas = bpy.data.images.load(os.path.join(images, "intellivision_print.png"))
    m = materials(dict(case=L.COLOURS["case"], metal=L.COLOURS["gold"]), ROUGHNESS, {name: atlas for name in ROUGHNESS})

    body = case(m)
    well(m, body)
    docked, _ = controller(m, DOCKED, False)
    free, playing = controller(m, FREE, True)
    still = [body, base(m), *plates(m), *wood(m), *docked, *free, *cord(m)]
    parts = {"cartridge": cartridge(m), "power": power(m), "reset": reset(m), **playing}
    for part, at in parts.values():
        part.location = at
    seated = [part for name, (part, _) in parts.items() if name != "cartridge"]
    shade(still + seated, still + seated, reach=26.0, strength=0.8, rays=64, ground=0.0)
    shade([parts["cartridge"][0]], [parts["cartridge"][0]], strength=0.0)
    lit(still + [part for part, _ in parts.values()])
    whole = join(still, "intellivision")
    finish("intellivision", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Intellivision", shaded=True)


if __name__ == "__main__":
    main()
