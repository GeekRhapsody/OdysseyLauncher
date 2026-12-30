"""The console theme's CreatiVision system model (godot/themes/console/models/systems/crvision.glb): VTech's first CreatiVision, its two
controllers in its top, where their keypads make one keyboard.

Built in Blender from the real one's measurements (crvision_layout.py: its photographs' cameras solved with its shape). The body, the posts
and the end pieces are slices of one bent outline; the bay, the deck's sunk strip, the vents and the controls' wells are cut into the body,
the cartridge slot into the right end and what's behind it. A controller is a slab with its keypad's raised frame, open at the inner end, the
joystick's mound with its hole, and a notch with a fire button in each long side.

The way each face turns to the light (colecovision_layout.plastic) and the shade in the hollows (relief.shade) are baked into the vertex
colours, so the black plastic keeps its shape on a dark grid. The real one has no lights, and neither does this.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (home in the slot, shrunk to nothing), the OFF/ON slide,
the right controller, which holds its stick, and that controller's cord, coiled under it.

The `focused` clip (8 s, looping) plays a cartridge: it slides into the right end, the slide goes to ON, the right controller comes out of its
bay on its cord and tips to the player, its stick swung about; then it lies down again, the slide goes to OFF and the cartridge comes out and
goes.

Two materials (case, gloss) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/crvision_print.py artifacts/made-up-games artifacts/crvision
    blender -b --factory-startup --python tools/console-models/crvision.py -- artifacts/crvision godot/themes/console/models/systems/crvision.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crvision_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth, wobble  # noqa: E402
from colecovision import diced, level, spread, tube  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, material, prism_x  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.62, gloss=0.48)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.06                                                   # how far what lies on a face stands out of it
HALF = L.WIDTH / 2
THIN = dict(console=0.60, pad=0.62, pad_right=0.62, slide=0.7, stick=0.5, cord=0.6, core=0.6)   # the least of its colour each part shows: a gap about a pixel wide in the grid breaks up into dots if it's too dark
COOL = (0.87, 1.05, 1.0)                                    # the launcher's light from below reddens what faces the viewer: the front is drawn as much greener, so its black stays neutral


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


def cut(obj, cutter, tone, mat):
    """Cuts a hole; the faces it leaves take a tone."""
    mark = bpy.data.materials.get("cut") or material("cut", "#FF00FF", 0.5)
    cutter.data.materials.clear()
    cutter.data.materials.append(mark)
    boolean(obj, cutter)
    paint(obj, mat, ATLAS.swatch(tone), lambda c, n, name: name == "cut")
    obj.data.materials.pop(index=obj.data.materials.find("cut"))
    return obj


# ---- The case --------------------------------------------------------------------------------------------------------------------------

def deck(y, under=0.0):
    return L.bent(L.TOP, y) - under


def softened(line, radii, steps=4):
    """An outline with some corners rounded; radii: {a corner's index: its radius}."""
    out = []
    for k, p in enumerate(line):
        a, b, c = (Vector(line[(k + d) % len(line)]) for d in (-1, 0, 1))
        if k not in radii:
            out.append(tuple(b))
            continue
        u, v = (a - b).normalized(), (c - b).normalized()
        half = math.acos(max(-1.0, min(1.0, u.dot(v)))) / 2
        r = radii[k]
        middle = b + (u + v).normalized() * r / math.sin(half)
        start, end = b + u * r / math.tan(half) - middle, b + v * r / math.tan(half) - middle
        turn = start.angle_signed(end)
        for i in range(steps + 1):
            w = turn * i / steps
            out.append(tuple(middle + Vector((start.x * math.cos(-w) - start.y * math.sin(-w), start.x * math.sin(-w) + start.y * math.cos(-w)))))
    return out


def corners(inset):
    """The bent outline's own six corners (y, z), inset; anticlockwise seen from the right, from its lower front one."""
    (t0, tz0), (t1, tz1), (t2, tz2) = L.TOP
    (_, f0), (f1, fz1), (f2, fz2) = L.FOOT
    i = inset
    return [(t0 + i, f0 + i), (f1, fz1 + i), (f2 - i, fz2 + i), (t2 - i, tz2 - i), (t1, tz1 - i), (t0 + i, tz0 - i)]


def outline(inset=0.0, r=3.0, foot=1.2):
    """The case's bent outline, inset from the ends' own, the corners of its top and its foot rounded."""
    return softened(corners(inset), {0: foot, 2: foot, 3: r, 5: r})


def slices(name, line, xs, mat):
    """A solid through the same outline at several x; line(x) gives it there."""
    return solid(name, [[(x, y, z) for y, z in line(x)] for x in xs], mat)


def grained(obj, mat):
    """The body's leather grain on its open faces, a tile that repeats every so many millimetres: the faces are diced to it first."""
    size = L.VIEWS["grain"][1]
    diced(obj, [size * k for k in range(-1, 2)], [size * k for k in range(1, 3)])
    x0, _ = ATLAS.swatches["case"]
    mesh, uv = obj.data, ATLAS.uv("grain", size, size)
    for p in mesh.polygons:
        if abs(mesh.uv_layers[0].data[p.loop_indices[0]].uv.x - x0 / ATLAS.size) > 1e-5 or abs(p.normal.x) > 0.5:
            continue
        flat = abs(p.normal.z) > 0.5
        c = p.center
        ox, oy = math.floor(c.x / size) * size, math.floor((c.y if flat else c.z) / size) * size
        for i in p.loop_indices:
            co = mesh.vertices[mesh.loops[i].vertex_index].co
            mesh.uv_layers[0].data[i].uv = uv(min(size, max(0.0, co.x - ox)), min(size, max(0.0, size - ((co.y if flat else co.z) - oy))))
    return obj


def body(m):
    """The middle of the case: the bay, the deck's sunk strip, the vents and the controls' wells cut into it, its back printed."""
    mat, wide = m["case"], L.POST - 0.1
    line = [(y, z - (L.LOWER if z > 30.0 else -0.3)) for y, z in outline(0.3, 2.4)]
    part = tint(slices("console", lambda x: line, (-wide, wide), mat), mat, "case")
    front, (edge, ledge) = L.LIP, L.BAY
    top = lambda y: deck(y) + 20.0  # noqa: E731
    cut(part, prism_x("bay", [(front, L.DIVIDER[1]), (ledge, L.DIVIDER[2]), (ledge, L.LEDGE), (edge + 1.0, L.LEDGE), (edge, deck(edge)), (edge, top(edge)), (front, top(front))], -200.0, 200.0, mat), "bay", mat)
    for way in (-1, 1):                                    # the two bays, either side of the divider
        y0, y1 = L.BAY_FLOOR
        cut(part, prism_x("bay", [(y0, L.bent(L.FOOT, y0) + L.FLOOR), (y1, L.bent(L.FOOT, y1) + L.FLOOR), (y1, 36.0), (y0, 34.0)], *sorted((way * L.DIVIDER[0], way * 200.0)), mat), "bay", mat)
    s = L.STRIP
    y0, y1 = s["y"]
    under_ = L.LOWER + s["deep"]                           # its sides slope a little
    beds = [[(x, y, deck(y, under_) + up) for x, y in rounded(0.0, (y0 + y1) / 2, 2 * (s["x"] + out), y1 - y0 + 2 * out, 1.0, 2)] for out, up in ((0.0, 0.0), (0.9, 1.0), (0.9, 9.0))]
    cut(part, solid("strip", beds, mat), "seam", mat)
    printed(part, mat, "strip", lambda co: (co.x, co.y), lambda c, n, name: n.z > 0.9 and abs(c.x) < s["x"] and y0 < c.y < y1 and c.z < deck(c.y, L.LOWER + s["deep"] - 0.2))
    for x0, x1, a, b, deep in ((*L.SWITCH["well"], 5.0), (*L.RESET["well"], 5.0)):
        cut(part, solid("well", [level(rounded((x0 + x1) / 2, (a + b) / 2, x1 - x0, b - a, 1.8, 3), z) for z in (deck(a) - deep, 80.0)], mat), "deep", mat)
    v = L.VENTS
    for k in range(v["count"]):
        x = v["first"] + v["pitch"] * k
        cut(part, prism_x("vent", [(v["y"][0], deck(v["y"][0]) - v["deep"]), (v["y"][1], deck(v["y"][1]) - v["deep"]), (v["y"][1], 80.0), (v["y"][0], 80.0)], x - v["width"] / 2, x + v["width"] / 2, mat), "deep", mat)
    h = L.SLOT
    cut(part, slot_block("slot", L.POST - h["deep"], 200.0), "dark", mat)
    diced(part, (-141.5, -100.0, -50.0, 0.0, 50.0, 100.0, 141.5), (40.0, 65.0, 106.0, 128.7, 150.0, 185.0, 211.0))
    printed(part, mat, "back", lambda co: (-co.x, co.z), lambda c, n, name: n.y > 0.7 and c.y > 200.0)
    return smoothed(grained(part, mat), 30.0)


def slot_block(name, x0, x1, more=0.0):
    """The cartridge slot's hole, as a cutter from x0 to x1; more: how much bigger all round."""
    h = L.SLOT
    (y0, y1), (z0, z1) = h["hole"], h["up"]
    fall = lambda y: (y - y0) * h["fall"]  # noqa: E731
    return prism_x(name, [(y0 - more, z0 - more), (y1 + more, z0 - more - fall(y1)), (y1 + more, z1 + more - fall(y1)), (y0 - more, z1 + more)], x0, x1, None)


def joint(m, way):
    """The bottom of the joint between a post and an end piece, just under the case and near its colour."""
    part = tint(slices("console", lambda _: outline(0.45), sorted((way * (L.ENDS - 1.5), way * (L.ENDS + 1.5))), m["gloss"]), m["gloss"], "seam")
    return cut(part, slot_block("slot", 100.0, 200.0), "dark", m["gloss"])


def post(m, way):
    """The smooth post at each end of the body."""
    part = slices("console", lambda x: outline(0.0 if L.POST + 0.5 < abs(x) < L.ENDS - 0.9 else 0.3), sorted(way * x for x in (L.POST, L.POST + 0.6, L.ENDS - 1.0, L.ENDS - 0.4)), m["gloss"])
    tint(part, m["gloss"], "gloss")
    if way > 0:
        cut(part, slot_block("slot", 100.0, 200.0), "dark", m["gloss"])
    diced(part, (), spread(20.0, 220.0, 18.0))
    return smoothed(part, 20.0)


def end(m, way):
    """An end piece, the wood grain on it; the right one has the cartridge slot, its frame reaching down past it."""
    mat = m["gloss"]
    rings = ((L.ENDS, 0.3), (L.ENDS + 0.6, 0.0), (HALF - 1.0, 0.0), (HALF - 0.3, 0.3), (HALF, 1.0))
    part = tint(solid("console", [[(way * x, y, z) for y, z in outline(i, 3.4, 3.0)] for x, i in rings], mat), mat, "gloss")
    grain = outline(L.WOOD["inset"], L.WOOD["r"], L.WOOD["r"])
    face = quads("wood", [([(way * (HALF + ON), y, z) for y, z in grain], (way, 0, 0))], m["case"])
    printed(face, m["case"], "wood", lambda co: (co.y, co.z))
    parts = [part, face]
    if way > 0:
        for p in parts:
            cut(p, slot_block("slot", 100.0, 200.0, 1.0), "dark", mat)
        parts.append(slot_frame(m))
    for p in parts:
        diced(p, (), spread(20.0, 220.0, 20.0))
    return [smoothed(part, 20.0), *parts[1:]]


def slot_frame(m):
    """The slot's frame, a little proud of the wood, its foot wider and lower than the end piece."""
    h, mat = L.SLOT, m["gloss"]
    y0, y1, z1 = h["frame"]
    a, b = h["flange"]
    fall = lambda y: (y - y0) * h["fall"]  # noqa: E731
    low, foot = 0.9, 8.4
    line = [(a, low - fall(a)), (b, low - fall(b)), (b, foot - fall(b) - 1.6), (y1, foot - fall(y1) - 1.6), (y1, z1 - fall(y1)), (y0, z1), (y0, foot), (a, foot)]
    line = softened(line, {0: 1.2, 1: 1.2, 4: 2.2, 5: 2.2}, 3)
    out = HALF + h["out"]
    part = tint(solid("console", [[(x, y, z) for y, z in line] for x in (L.UNDER["x"][1] - 4.0, out)], mat), mat, "gloss")
    bevel(part, 0.5, segments=1, angle=60)
    cut(part, slot_block("slot", 100.0, 200.0), "dark", mat)
    return smoothed(part, 30.0)


def under(m):
    """The tray under the deck, its walls leaning in, and the feet."""
    mat, u = m["case"], L.UNDER
    (y0, y1), (xt, xb) = u["y"], u["x"]
    foot = lambda y: L.bent(u["z"], y)  # noqa: E731
    top = [(x, y, L.bent(L.FOOT, y) + 2.0) for x, y in rounded(0.0, (y0 + y1) / 2, 2 * xt, y1 - y0 + 2.0, 3.0, 3)]
    mid = [(x, y, foot(y) + 1.6) for x, y in rounded(0.0, (y0 + y1) / 2, 2 * xb, y1 - y0 - 2.0, 3.0, 3)]
    low = [(x, y, foot(y)) for x, y in rounded(0.0, (y0 + y1) / 2, 2 * xb - 3.0, y1 - y0 - 5.0, 3.0, 3)]
    tray = tint(solid("console", [low, mid, top], mat), mat, "case")
    cut(tray, slot_block("slot", L.POST - L.SLOT["deep"], 200.0), "dark", mat)
    parts = [smoothed(diced(tray, spread(-150.0, 150.0, 60.0)), 50.0)]
    for x, y in L.FEET["at"]:
        z = foot(y) if y > y0 else L.bent(L.FOOT, y) + 0.3
        r = L.FEET["r"]
        pad = tint(smoothed(lathe("console", [(r - 1.0, -L.FEET["tall"]), (r, 0.8 - L.FEET["tall"]), (r, 0.5)], mat, 20), 40.0), mat, "rubber")
        cap = tint(quads("console", [([((r - 1.0) * math.cos(a), (r - 1.0) * math.sin(a), -L.FEET["tall"]) for a in [2 * math.pi * k / 20 for k in range(20)]], (0, 0, -1))], mat), mat, "rubber")
        for p in (pad, cap):
            p.data.transform(Matrix.Translation((x, y, z)))
            parts.append(p)
    return parts


def on_strip(x, y, up=0.0):
    """A place on the sunk strip's floor and the turn of what stands there."""
    (y0, z0), (y1, z1) = L.TOP[1:]
    lean = math.atan2(z1 - z0, y1 - y0)
    return Matrix.Translation((x, y, deck(y, L.LOWER + L.STRIP["deep"]) + up)) @ Matrix.Rotation(lean, 4, "X")


def key(name, w, d, rows, mat):
    """A key about its middle: rows of (how far in, height)."""
    return solid(name, [level(rounded(0.0, 0.0, w - 2 * i, d - 2 * i, max(0.4, 1.3 - i * 0.5), 3), z) for i, z in rows], mat)


def controls(m):
    """RESET, the wells' rims, the badge's three stripes, the parts that stay still; and the slide with its place."""
    mat, still = m["gloss"], []
    for x0, x1, y0, y1 in (L.SWITCH["well"], L.RESET["well"]):
        cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
        ring = [level(rounded(0.0, 0.0, w + 2 * i, d + 2 * i, 1.8 + i, 3), z) for i, z in ((0.9, -0.2), (0.7, 0.5), (0.1, 0.5), (0.0, -4.0))]
        rim = tint(strip("console", ring, mat, closed=True), mat, "gloss")
        rim.data.transform(on_strip(cx, cy))
        still.append(smoothed(rim, 40.0))
    x0, x1, y0, y1 = L.RESET["key"]
    reset = tint(key("console", x1 - x0, y1 - y0, ((0.0, -3.0), (0.0, L.RESET["height"] - 0.8), (0.9, L.RESET["height"])), mat), mat, "case")
    reset.data.transform(on_strip((x0 + x1) / 2, (y0 + y1) / 2))
    still.append(smoothed(reset, 30.0))
    still += badge(m)
    s, (y0, y1) = L.SWITCH, L.SWITCH["well"][2:]
    a, b = s["slide"]
    cx, cy = sum(s["tab"]) / 2, (y0 + y1) / 2
    slide = tint(key("slide", b - a, y1 - y0 - 1.0, ((0.0, -2.2), (0.0, 0.5), (0.9, 1.3)), mat), mat, "case")
    slide.data.transform(Matrix.Translation(((a + b) / 2 - cx, 0.0, 0.0)))
    tab = tint(key("slide", s["tab"][1] - s["tab"][0], y1 - y0 - 1.6, ((0.0, 0.0), (0.0, 4.6), (0.6, 5.2)), mat), mat, "gloss")
    slide = smoothed(join([slide, tab], "slide"), 30.0)
    place = on_strip(cx, cy)
    slide.data.transform(place.to_3x3().to_4x4())
    return still, (slide, place.translation.copy())


def badge(m):
    """The badge: three glossy stripes with rounded outer corners, red, green and blue, domed as one."""
    b, parts = L.BADGE, []
    (x0, x1), (y0, y1) = b["x"], b["y"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, d = (x1 - x0) / 2, (y1 - y0) / 2
    edges = [x0, b["gaps"][0][0]], [b["gaps"][0][1], b["gaps"][1][0]], [b["gaps"][1][1], x1]

    def side(x, i):
        """How far the badge reaches along y at x, inset i: a barrel's outline with rounded corners."""
        t = min(1.0, abs(x - cx) / w)
        return (d - i) * (1.0 - 0.07 * t * t) - b["r"] * max(0.0, 1.0 - math.sqrt(max(0.0, 1.0 - max(0.0, (abs(x - cx) - w + b["r"]) / b["r"]) ** 2)))
    for (a, c), tone in zip(edges, ("red", "green", "blue")):
        xs = spread(a, c, 0.8)
        bulge = lambda x, y: b["height"] * (1.0 - 0.35 * ((x - cx) / w) ** 2 - 0.35 * ((y - cy) / d) ** 2)  # noqa: E731
        rows = []
        for share in (-1.0, -1.0, -0.86, 0.0, 0.86, 1.0, 1.0):
            foot = len(rows) in (0, 6)
            rows.append([(x - cx, share * side(x, 0.0), -0.1 if foot else bulge(x, cy + share * side(x, 0.0)) * (0.55 if abs(share) == 1.0 else 1.0)) for x in xs])
        part = strip("console", rows, m["gloss"])
        for x, way in ((a, -1), (c, 1)):                    # the cut sides between the stripes
            column = [r[0 if way < 0 else -1] for r in rows]
            part = join([part, quads("console", [(column, (way, 0, 0))], m["gloss"])], "console")
        part.data.transform(on_strip(cx, cy))
        parts.append(smoothed(tint(part, m["gloss"], tone), 50.0))
    return parts


# ---- The controllers, in their own frame -----------------------------------------------------------------------------------------------

def docked():
    """Where the controllers lie: their frame's place in the console's."""
    p = L.PAD
    return Matrix.Translation((0.0, *p["at"])) @ Matrix.Rotation(math.radians(p["lean"]), 4, "X")


def slab(m, way):
    """A controller's body: its edges rounded, the keypad's well, the joystick's hole and the fire buttons' notches cut into it."""
    p, mat = L.PAD, m["case"]
    (a0, a1), (b0, b1) = p["a"], p["b"]
    plan = lambda i, c: level(rounded(way * (a0 + a1) / 2, (b0 + b1) / 2, a1 - a0 - 2 * i, b1 - b0 - 2 * i, p["r"], 3), c)  # noqa: E731
    part = tint(solid("pad", [plan(0.5, p["foot"]), plan(0.0, p["foot"] + 0.6), plan(0.0, -4.9), plan(0.35, -4.7), plan(0.0, -4.5), plan(0.0, p["top"] - 1.1), plan(0.35, p["top"] - 0.35), plan(1.1, p["top"])], mat), mat, "pad")
    f0, g0, g1 = L.WINDOW["floor"]
    cut(part, box("well", *sorted((way * (a0 - 3.0), way * f0)), g0, g1, 0.0, 20.0, mat), "pad", mat)
    s = L.STICK
    cut(part, drum((way * s["at"][0], s["at"][1]), s["hole"], -9.0, 20.0), "ring", mat)
    n = L.NOTCH
    for b, out in ((b0, -1), (b1, 1)):
        cut(part, box("notch", *sorted((way * n["a"][0], way * n["a"][1])), *sorted((b - out * n["deep"], b + out * 5.0)), p["foot"] - 5.0, n["top"], mat), "pad", mat)
    diced(part, [way * a for a in (30.0, 60.0, 100.0, 140.0)], (20.0, 40.0, 60.0))
    parts = [smoothed(part, 30.0)]
    x0, x1, c0, c1 = n["button"]
    for b, out in ((b0, -1), (b1, 1)):
        near, far = b - out * n["deep"], b + out * n["out"]
        line = [(near, c0), (far - out * 0.4, c0), (far, c0 + 0.8), (far, c1 - 0.8), (far - out * 0.4, c1), (near, c1)]
        parts.append(tint(prism_x("pad", line, *sorted((way * x0, way * x1)), mat), mat, "rim"))
    return parts


def drum(at, r, z0, z1, segments=40):
    ring = [(at[0] + r * math.cos(2 * math.pi * k / segments), at[1] + r * math.sin(2 * math.pi * k / segments)) for k in range(segments)]
    return solid("drum", [level(ring, z) for z in (z0, z1)], None)


def frame(m, way):
    """The keypad's raised frame, open towards the console's middle, its inner side sloping down to the keys, which are printed on their plate."""
    w, mat = L.WINDOW, m["gloss"]
    (a0, a1), (b0, b1), (f0, g0, g1) = w["a"], w["b"], w["floor"]
    top, rise, r = L.PAD["top"], w["rise"], w["r"]

    def line(out, corner):
        """The frame's path from its front inner end round to its back one, out of the way by so much."""
        x, y0, y1, k = a1 - out, b0 + out, b1 - out, max(0.8, corner - out)
        arc = lambda cx, cy, t0: [(cx + k * math.cos(math.radians(t0 + 90 * i / 5)), cy + k * math.sin(math.radians(t0 + 90 * i / 5))) for i in range(6)]  # noqa: E731
        return [(a0, y0), (45.0, y0), *arc(x - k, y0 + k, -90), *arc(x - k, y1 - k, 0), (45.0, y1), (a0, y1)]
    inner = [(a0, g0), (45.0, g0), *[(f0, g0)] * 6, *[(f0, g1)] * 6, (45.0, g1), (a0, g1)]
    rows = [[(way * a, b, c) for a, b in path] for path, c in ((line(0.0, r), top - 0.1), (line(0.5, r), rise - 0.4), (line(1.0, r), rise), (line(1.7, r), rise), (inner, 0.05))]
    part = strip("pad", rows if way < 0 else [list(reversed(row)) for row in rows], mat)
    part.data.flip_normals()
    ends = [[row[k] for row in rows] + [(rows[0][k][0], rows[-1][k][1], 0.0)] for k in (0, -1)]
    part = join([part, quads("pad", [(e, (-way, 0, 0)) for e in ends], mat)], "pad")
    tint(part, mat, "rim")
    name = "left" if way < 0 else "right"
    inside = L.PAD["a"][0] + 3.0
    plate = quads("keys", [([(way * a, b, ON) for a, b in ((inside, g0), (f0, g0), (f0, g1), (inside, g1))], (0, 0, 1))], m["case"])
    printed(diced(plate, [way * a for a in (20.0, 50.0, 80.0)], (25.0, 45.0)), m["case"], name, lambda co: (co.x, co.y))
    return [smoothed(part, 75.0), plate]


def well(m, way):
    """The joystick's mound with its hole, and the plate that slides about in it with the stick."""
    s = L.STICK
    profile = [*s["mound"], (s["hole"], s["mound"][-1][1] - 0.3), (s["hole"], -8.9)]
    parts = [smoothed(tint(lathe("pad", profile, m["case"], 40), m["case"], "pad"), 40.0),
             tint(quads("pad", [([(s["hole"] * math.cos(a), s["hole"] * math.sin(a), -8.9) for a in [2 * math.pi * k / 40 for k in range(40)]], (0, 0, 1))], m["case"]), m["case"], "ring")]
    for part in parts:
        part.data.transform(Matrix.Translation((way * s["at"][0], s["at"][1], 0.0)))
    return parts


def stick(m):
    """The joystick about its pivot (in the hole, 3 mm under the keys' plane): its plate, its steel shaft, the knob and the weave in its top."""
    s, mat = L.STICK, m["gloss"]
    r, up = s["plate"]
    parts = [smoothed(tint(lathe("stick", [(r, up - 1.4), (r, up - 0.3), (r - 0.5, up), (4.0, up + 0.5), (0.0, up + 0.7)], m["case"], 32), m["case"], "plate"), 40.0),
             smoothed(tint(lathe("stick", [(s["shaft"][0], up), (s["shaft"][0], s["shaft"][1])], mat, 14), mat, "steel"), 60.0)]
    knob = tint(lathe("stick", s["knob"][1:], mat, 36), mat, "knob")
    paint(knob, mat, ATLAS.swatch("lit"), lambda c, n, name: 26.3 < c.z < 28.8 and math.hypot(c.x, c.y) > 11.7)
    foot = tint(quads("stick", [([(8.6 * math.cos(a), 8.6 * math.sin(a), s["knob"][0][1]) for a in [2 * math.pi * k / 36 for k in range(36)]], (0, 0, -1))], mat), mat, "knob")
    printed(knob, m["case"], "mesh", lambda co: (co.x, co.y), lambda c, n, name: n.z > 0.95 and c.z > 28.0 and math.hypot(c.x, c.y) < 11.5)
    dot = tint(lathe("stick", [(s["dot"][0], s["dot"][1] - 0.7), (s["dot"][0], s["dot"][1] - 0.2), (s["dot"][0] - 0.6, s["dot"][1]), (0.0, s["dot"][1])], mat, 24), mat, "knob")
    parts += [smoothed(knob, 35.0), foot, smoothed(dot, 40.0)]
    whole = join(parts, "stick")
    whole.data.transform(Matrix.Translation((0.0, 0.0, 3.0)))
    return whole


def controller(m, way):
    """A controller where it lies: the left one whole; the right one's body about its own middle, its stick apart."""
    place, s = docked(), L.STICK
    parts, knob = [*slab(m, way), *frame(m, way), *well(m, way)], stick(m)
    seat = Vector((way * s["at"][0], s["at"][1], -3.0))
    if way < 0:
        knob.data.transform(Matrix.Translation(seat))
        parts.append(knob)
        for p in parts:
            p.data.transform(place)
        return parts
    p = L.PAD
    middle = Vector((sum(p["a"]) / 2, sum(p["b"]) / 2, p["foot"] / 2))
    whole = join(parts, "pad_right")
    whole.data.transform(place.to_3x3().to_4x4() @ Matrix.Translation(-middle))
    knob.data.transform(place.to_3x3().to_4x4())
    return (whole, place @ middle), (knob, place.to_3x3() @ (seat - middle))


# ---- The right controller's cord ---------------------------------------------------------------------------------------------------------

def cord_ends():
    """Where the cord is plugged in and where it goes into the controller, at rest, in the console's frame."""
    c = L.CORD
    return Vector(c["plug"]), docked() @ Vector(c["exit"])


def cord(m):
    """The coil, from its plug (the origin) to the controller, along the way it lies at rest; a dark core closes its gaps."""
    c, mat = L.CORD, m["case"]
    start, end_ = cord_ends()
    way = end_ - start
    long, ahead = way.length, way.normalized()
    side = ahead.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up = side.cross(ahead)
    count = round((long - 12.0) / c["pitch"] * c["steps"])
    line = []
    for k in range(count + 1):
        r = c["coil"] * smooth(phase(k, 0, 12)) * (1 - smooth(phase(k, count - 12, count)))
        a = 2 * math.pi * k / c["steps"]
        line.append(ahead * (6.0 + (long - 12.0) * k / count) + (side * math.cos(a) + up * math.sin(a)) * r)
    wire = tint(tube("cord", [Vector((0.0, 0.0, 0.0)), *line, way], c["wire"], c["sides"], mat), mat, "cord")
    core = tint(tube("core", [ahead * 10.0, ahead * (long - 10.0)], c["core"], 8, mat), mat, "core")
    plug = tint(box("cord", -17.0, 17.0, -9.0, 4.0, -6.5, 6.5, mat), mat, "cord")
    bevel(plug, 2.0, segments=1, angle=40)
    plug.data.transform(Matrix.Translation(start))
    return join([wire, core], "cord"), start, plug


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge, lying flat: a black case, ribs for the fingers along its sides, its label up. Its inner end is the origin, so that shrunk
    to nothing it lies in the case, out of the card's fit."""
    c, mat = L.CART, m["case"]
    long, w, t = c["size"]
    ribs = [k for i in range(c["ribs"]) for k in (-6.0 - 4.2 * i, -8.2 - 4.2 * i)]
    part = tint(box("cartridge", -long, 0.0, -w / 2, w / 2, 0.0, t, mat), mat, "cart")
    bevel(part, 1.2, segments=2, angle=35)
    for x0, x1 in zip(ribs[::2], ribs[1::2]):
        for y in (-w / 2, w / 2):
            cut(part, box("rib", x1, x0, y - 1.0, y + 1.0, -1.0, t + 1.0, mat), "dark", mat)
    along, across = c["label"]
    far = -c["edge"]
    face = quads("label", [([(x, y, t + ON) for x, y in ((far - along, -across / 2), (far, -across / 2), (far, across / 2), (far - along, across / 2))], (0, 0, 1))], mat)
    printed(face, mat, "label", lambda co: (-co.y, co.x - far + along))
    whole = join([smoothed(part, 35.0), face], "cartridge")
    h = L.SLOT
    lean = Matrix.Rotation(-math.atan(h["fall"]), 4, "X")
    whole.data.transform(lean @ Matrix.Translation((long, 0.0, 0.0)))
    y = sum(h["hole"]) / 2
    return whole, Vector((HALF + c["out"] - long, y, L.CART_UP - (y - h["hole"][0]) * h["fall"]))


# ---- The light in it -------------------------------------------------------------------------------------------------------------------

def lit(objects):
    """Bakes the way each part faces (colecovision_layout.plastic) over its shade. THIN's parts keep off black; the keys, the wood, the
    label and the badge keep nearly all their colour."""
    plain = {ATLAS.swatches[name] for name in ("red", "green", "blue")}
    boxes = [L.REGIONS[name] for name in ("left", "right", "label", "wood")]
    for obj in objects:
        mesh, name = obj.data, obj.name.split(".")[0]
        least = THIN.get(name, 0.30)
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            u, v = mesh.uv_layers[0].data[p.loop_indices[0]].uv
            px, py = u * L.ATLAS, (1 - v) * L.ATLAS
            bright = (round(px), round(py)) in plain or any(x <= px <= x + w and y <= py <= y + h for x, y, w, h in boxes)
            for i in p.loop_indices:
                turn, open_ = L.plastic(normals[i]), layer.data[i].color[0]
                if name == "console" and abs(p.normal.x) > 0.8 and min(abs(abs(p.center.x) - x) for x in (L.POST, L.ENDS)) < 0.7:
                    open_, turn = 1.0, max(turn, 0.72)     # the joints' own sides
                tone = (0.35 + 0.65 * open_) * (0.86 + 0.14 * turn) if bright else max(open_ * turn, least)
                front = 0.0 if bright else min(1.0, max(0.0, -normals[i][1]) * 1.2)
                layer.data[i].color = (*(min(1.0, tone * (1 + (k - 1) * front)) for k in COOL), 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------------

AWAY = 74.0                  # how far right of its seat the cartridge appears


def cartridge_pose(f):
    if f < 6 or f >= 222:
        return Pose(scale=HIDDEN)
    if f < 16:
        return Pose(x=AWAY, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 15)))
    if f < 200:
        return Pose(x=AWAY * (1 - smooth(phase(f, 18, 34))))
    return Pose(x=AWAY * ease_out(phase(f, 200, 214)), scale=max(HIDDEN, 1 - ease_in(phase(f, 212, 222))))


def pad_pose(f):
    up = smooth(phase(f, 54, 74)) * (1 - smooth(phase(f, 164, 182)))
    first = smooth(phase(f, 54, 66)) * (1 - smooth(phase(f, 170, 182)))    # straight up out of its bay before it tips
    turn = smooth(phase(f, 60, 78)) * (1 - smooth(phase(f, 160, 174)))
    clear = -1.4 * min(1.0, 10 * first)                    # its foot past the deck's edge
    return Pose(x=7.0 * turn, y=clear - 8.6 * turn, z=30.0 * first + 26.0 * up + wobble(f, 78, 1.2, 14.0, 9.0) * up, pitch=26.0 * turn, roll=-5.0 * turn)


def timeline_for(rest):
    """The clip; rest: the right controller's place at rest, for its cord to follow it."""
    start, end_ = cord_ends()
    way = end_ - start

    def timeline(f):
        on = smooth(phase(f, 42, 47)) * (1 - smooth(phase(f, 188, 193)))
        pad = pad_pose(f)
        play = smooth(phase(f, 80, 88)) * (1 - smooth(phase(f, 150, 160)))
        round_ = 2 * math.pi * 2.5 * phase(f, 80, 160)
        tip = L.STICK["tip"] * play
        now = rest + pad.offset + pad.rotation() @ (end_ - rest) - start
        poses = {"cartridge": cartridge_pose(f), "slide": Pose(x=L.SWITCH["travel"] * on), "pad_right": pad,
                 "stick": Pose(pitch=tip * math.cos(round_), roll=tip * math.sin(1.4 * round_ + 0.5))}
        poses["cord"] = Follow(way, now)
        return poses
    return timeline


class Follow(Pose):
    """A coil turned and stretched so that its end at rest, was, comes to now."""

    def __init__(self, was, now):
        super().__init__(scale=now.length / was.length)
        self.turn = was.rotation_difference(now)

    def rotation(self):
        return self.turn


# ---- Main ------------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    atlas = bpy.data.images.load(os.path.join(images, "crvision_print.png"))
    m = materials(dict(case=L.COLOURS["case"], gloss=L.COLOURS["gloss"]), ROUGHNESS, {name: atlas for name in ROUGHNESS})

    fixed, slide = controls(m)
    still = [body(m), *under(m), *fixed, *controller(m, -1)]
    for way in (-1, 1):
        still += [post(m, way), joint(m, way), *end(m, way)]
    pad, knob = controller(m, 1)
    coil, plugged, plug = cord(m)
    still.append(plug)
    parts = {"cartridge": cartridge(m), "slide": slide, "pad_right": pad, "stick": (*knob, "pad_right"), "cord": (coil, plugged)}
    for name, (part, at, *_) in parts.items():
        part.location = at + (pad[1] if name == "stick" else Vector())
    seated = [parts[name][0] for name in ("slide", "pad_right", "stick")]
    shade(still + seated, still + seated, reach=26.0, strength=0.8, rays=64)
    bare = [parts[name][0] for name in ("cartridge", "cord")]
    shade(bare, bare, reach=12.0, strength=0.5, rays=48)
    lit(still + seated + bare)
    whole = join(still, "crvision")
    finish("crvision", whole, parts, timeline_for(pad[1]), L.LENGTH, L.YAW, L.PITCH, out, "CreatiVision", shaded=True)


if __name__ == "__main__":
    main()
