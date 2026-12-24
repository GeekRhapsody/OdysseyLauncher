"""The console theme's Virtual Boy system model (godot/themes/console/models/systems/virtualboy.glb): the Virtual Boy on its stand, a
cartridge in it and its controller plugged in in front of it.

Built in Blender from virtualboy_layout.py's measurements, whose docstring says what the shapes are and how they were measured. The
red shell is one skin round the unit (shell(): a wall through SHELL's stations, from its lower edge up over the ridge and the leaning
face to its crest, and a relief.Sheet across its top), with the raised deck, the focus slider in its discs, the two wings and the IPD
dial on it (top()). Under it are the black base with the V in its front and the keel (base()), at its sides the speaker panels
(sides()), and at its back the hood, the panel with the two windows and the eye shade (back()). The stand is stand()'s, the controller
virtualboy_pad.py's; the printing is virtualboy_print.py's.

A node tree (card.finish()): the root (the turn to a three-quarter view, virtualboy_layout.VIEW; then the model spec's fit) holding the
set (the stand and the controller); the set holding the unit, its origin where it turns, the cable's links and the controller's d-pads and
buttons; the unit holding what each window shows, shrunk to nothing but while it's lit.

The `focused` clip (10 s, looping): the unit turns round on its stand and tilts back to look at the viewer, its cable following it, its name lights in its
eyes, then the title of a made-up game, Odyssey; START is pressed and the game plays while the left d-pad rocks and A and B fire; then it
goes dark and turns back. The real one doesn't turn on its stand: that is the card's idea, as its eyes are at its back.

The cable is a chain of links, as nothing in the launcher bends a model's part without giving it a mesh of its own: chain() gives
its curve from the plug to the controller for each frame.

Materials: satin, matte (cloth and hollows), red and screen, with one 1024² texture, within the system model budget. Run from the
repo root:

    python tools/console-models/virtualboy_print.py artifacts/virtualboy
    blender -b --factory-startup --python tools/console-models/virtualboy.py -- artifacts/virtualboy godot/themes/console/models/systems/virtualboy.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import virtualboy_layout as L  # noqa: E402
import virtualboy_pad  # noqa: E402
from amiga import curved, paint, rounded, solid  # noqa: E402
from card import curve, finish, materials  # noqa: E402
from clip import HIDDEN, Pose, phase, smooth  # noqa: E402
from mega_drive import finished, lit, prism_z  # noqa: E402
from mega_drive_cartridge import apply_modifiers, bevel, boolean, box, join  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402
from virtualboy_pad import ATLAS, plain  # noqa: E402

ROUGHNESS = dict(satin=0.55, matte=1.0, red=0.42, screen=0.6)


def ring_of(half):
    """The right half of a closed line, from the middle of the front to the middle of the back, and its mirror image: anticlockwise
    from above. Points are (x, y, ...); the two on x = 0 are not doubled."""
    return list(half) + [(-p[0], *p[1:]) for p in reversed(half[1:-1])]


def inward(line):
    """The way in from each point of a closed line running anticlockwise."""
    out = []
    for k in range(len(line)):
        (x0, y0), (x1, y1) = line[k - 1][:2], line[(k + 1) % len(line)][:2]
        size = math.hypot(x1 - x0, y1 - y0)
        out.append((-(y1 - y0) / size, (x1 - x0) / size))
    return out


def roof(x, y):
    """The red shell's top."""
    return L.TOP[0] + L.TOP[1] * y


def red(part, m, tone="red"):
    return plain(part, m, tone, "red")


def matte(part, m, tone):
    return plain(part, m, tone, "matte")


# ---- The red shell -------------------------------------------------------------------------------------------------------------

def shell_rows():
    """The shell's rows, each round the whole of it, from its lower edge to its top's edge."""
    foot, crest = ring_of([b for b, *_ in L.SHELL]), ring_of([c for _, c, *_ in L.SHELL])
    heights = [rest for _, _, *rest in L.SHELL]
    whole = heights + heights[-2:0:-1]
    ways, over = inward(foot), inward(crest)
    rows = [[] for _ in range(12)]
    for (bx, by), (cx, cy), (nx, ny), (ox, oy), (low, ridge, lean, r) in zip(foot, crest, ways, over, whole):
        ledge = L.LEDGE if lean > 0 else 0.0
        band = lambda z, d=0.0, bx=bx, by=by, nx=nx, ny=ny, low=low, lean=lean: (bx + nx * (lean * (z - low) + d), by + ny * (lean * (z - low) + d), z)  # noqa: E731
        base, top = band(ridge + 0.2, ledge), roof(cx, cy)
        face = lambda z, base=base, cx=cx, cy=cy, top=top: tuple(a + (b - a) * (z - base[2]) / (top - base[2]) for a, b in zip(base, (cx, cy, top)))  # noqa: E731
        lower, upper = (max(z, base[2] + gap) for z, gap in zip(L.PRINT_ROWS, (1.5, 3.0)))
        points = [band(low), band(ridge - 2.6), band(ridge - 0.9), band(ridge - 0.1, ledge * 0.35), base, face(lower), face(upper), face(top - r)]
        corner = Vector((cx, cy, top))
        side = (Vector(points[-1]) - corner)
        flat = Vector((ox * r, oy * r, 0.0))
        for t in (0.3, 0.55, 0.8):                         # the crest, rounded from the face to the top
            points.append(tuple(corner + side * (1 - t) ** 2 + flat * t ** 2))
        x, y = cx + ox * r, cy + oy * r
        for row, p in zip(rows, points + [(x, y, roof(x, y))]):
            row.append(p)
    return rows


def shell(m):
    """The skin: its wall, VIRTUAL BOY printed on the front's left, and its top; the joints down its front and across its top."""
    rows = shell_rows()
    wall = red(strip("shell", rows, m["red"], closed=True), m)
    (x0, x1), (z0, z1) = L.LOGO["view"], L.PRINT_ROWS
    a0, a1, b0, b1 = L.LOGO["bleed"]
    uv = ATLAS.uv("logo", a1 - a0, b1 - b0)
    paint(wall, m["red"], lambda co: uv(co.x - a0, b1 - co.z), lambda c, n, kind: n.y < -0.5 and x0 < c.x < x1 and z0 < c.z < z1)
    edge = [(x, y) for x, y, _ in rows[-1]]
    sheet = CutSheet()
    sheet.cut([(edge, True)], roof)
    top = red(sheet.build("top", lambda x, y: inside(edge, x, y), m["red"]), m)
    whole = join([wall, top], "shell")
    welded(whole)
    return [finished(whole, 50.0)] + seams(m, rows)


def welded(obj):
    """Welds the corners that two parts share, so the light runs across the joint."""
    weld = obj.modifiers.new("weld", "WELD")
    weld.merge_threshold = 0.01
    apply_modifiers(obj)


def seams(m, rows):
    """The joints in the shell: a thin dark line down each side of the front and back across the top."""
    k = next(i for i, p in enumerate(L.SHELL) if p[1][0] == L.SEAMS["x"])
    parts, half = [], 0.32
    for side in (1, -1):
        at = k if side > 0 else len(rows[0]) - k
        line = [Vector(row[at]) for row in rows[4:]]
        line.append(Vector((line[-1].x, L.SEAMS["back"], roof(0.0, L.SEAMS["back"]))))
        lift = [Vector((side * 0.08, -0.10, 0.04))] * 4 + [Vector((0.0, -0.08, 0.07))] * 4 + [Vector((0.0, 0.0, 0.10))]
        across = Vector((half, 0.12 * side, 0.0))
        parts.append(red(strip("seam", [[p + n - across for p, n in zip(line, lift)], [p + n + across for p, n in zip(line, lift)]], m["red"]), m, "seam"))
        if sum(p.normal.z - p.normal.y for p in parts[-1].data.polygons) < 0:
            parts[-1].data.flip_normals()
    return parts


# ---- The top -------------------------------------------------------------------------------------------------------------------

def tube_x(name, x0, x1, at, r, mat, rounding=0.0, steps=20):
    """The upper half of a bar lying along x."""
    y, z = at
    ends = [(x0, r - rounding), (x0 + rounding, r), (x1 - rounding, r), (x1, r - rounding)] if rounding else [(x0, r), (x1, r)]
    return solid(name, [[(x, y + q * math.cos(math.pi * k / steps), z + q * math.sin(math.pi * k / steps)) for k in range(steps + 1)] + [(x, y - q, z - 6.0), (x, y + q, z - 6.0)] for x, q in ends], mat)


def top(m):
    """The raised deck, the discs with the focus slider between them, the wings running out from them, the IPD dial, the two tabs."""
    D, parts = L.DECK, []
    height = lambda y, d=0.0: D["height"][0] + D["height"][1] * (y - 24.5) - d  # noqa: E731
    foot, rim = (deck_line(D[k]) for k in ("foot", "rim"))
    rows = [[(x, y, roof(x, y) - 1.0 if y < 100 else D["low"]) for x, y in foot], [(x, y, height(y, 1.0)) for x, y in mixed(foot, rim, 0.88)], [(x, y, height(y)) for x, y in mixed(rim, scaled(rim, 0.97), 1.0)]]
    parts.append(finished(red(solid("deck", rows, m["red"]), m), 40.0))
    F, S = L.FLANGE, L.SLIDER
    for side in (-1, 1):
        a, b = sorted(side * x for x in F["x"])
        parts.append(finished(red(tube_x("disc", a, b, F["at"], F["r"], m["red"], 0.8), m), 40.0))
        parts.append(finished(red(wing(side, m), m), 60.0))
    parts.append(finished(red(tube_x("bar", -F["x"][0] - 0.5, F["x"][0] + 0.5, F["at"], S["bar"], m["red"]), m), 40.0))
    grey = lambda o: plain(o, m, "grey", "red")  # noqa: E731
    parts.append(finished(grey(tube_x("slider", *S["x"], F["at"], S["r"], m["red"], 0.4)), 40.0))
    a, b, r = S["ridge"]
    parts.append(finished(grey(tube_x("ridge", a, b, F["at"], r, m["red"], 0.7)), 40.0))
    (cx, cy), base = L.DIAL["at"], L.DIAL["base"]
    base = sorted(base, key=lambda p: math.atan2(p[1], p[0]))
    z = height(cy)
    plan = lambda d, over: [(cx + x * (1 - d / 14), cy + y * (1 - d / 10), z + over) for x, y in base]  # noqa: E731
    parts.append(finished(grey(solid("dial", [plan(0.0, -1.0), plan(0.0, 0.5), plan(1.8, L.DIAL["high"])], m["red"])), 30.0))
    (w, h), (w1, h1) = L.DIAL["bar"]
    bar = solid("grip", [rect_at(cx, cy + 1.5, a, b, z + over) for a, b, over in ((w, h, 1.4), (w1 + 0.4, h1 + 0.4, L.DIAL["top"] - 0.7), (w1 - 0.6, h1 - 0.6, L.DIAL["top"]))], m["red"])
    bevel(bar, 0.5, 1)
    parts.append(finished(grey(bar), 30.0))
    T = L.TABS
    for side in (-1, 1):
        rows = [[(side * x, y, height(y) + over) for x, y in ((a, T["y"][0] + d), (b, T["y"][0] + d), (b, T["y"][1] - d), (a, T["y"][1] - d))] for (a, b), over, d in ((T["x"], -0.5, 0.0), (T["top"], T["high"], 1.0))]
        parts.append(red(solid("tab", rows, m["red"]), m))
    return parts


def deck_line(half):
    """The deck's outline, anticlockwise: its right side from its front to the middle of its back, and its left."""
    return list(half) + [(-x, y) for x, y in reversed(half[:-1])]


def mixed(a, b, t):
    return [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for (x0, y0), (x1, y1) in zip(a, b)]


def scaled(line, k):
    return [(x * k, 62.0 + (y - 62.0) * k) for x, y in line]


def rect_at(x, y, w, h, z):
    return [(x + w, y + h, z), (x - w, y + h, z), (x - w, y - h, z), (x + w, y - h, z)]


def wing(side, m):
    """One of the two half-round humps that run out from the slider's discs, narrowing to a round end."""
    rings = []
    for x, y, half, high in L.WINGS:
        arch = [(y + half * math.cos(a), L.WING_SKIRT + high * math.sin(a)) for a in (math.pi * k / 14 for k in range(15))]
        ring = [(y + half, -1.0)] + arch + [(y - half, -1.0)]
        rings.append([(side * x, b, roof(x, b) + min(h, h * high / 2.4 if high < 2.4 else h)) for b, h in ring])
    return solid("wing", rings, m["red"])


# ---- The black base -------------------------------------------------------------------------------------------------------------

def underside(x, y):
    """The base's underside, with the V under the front running out behind it."""
    V, level = L.VEE, L.BASE[0] + L.BASE[1] * y
    rise = max(0.0, V["top"] - V["slope"] * math.sqrt(x * x + 4.0) - level + 0.9)
    return level + rise * (1 - smooth(phase(y, *V["back"])))


def base(m):
    """The black rim under the red, the underside, and the keel with the cartridge in its slot."""
    count = 20
    half = [(*b, low) for b, _, low, *_ in L.SHELL[:count]] + [(*p, z) for p, z in L.REAR_RIM]
    line = ring_of(half)
    ways = inward(line)
    at = lambda d, z: [(x + nx * d, y + ny * d, z(x, y, h)) for (x, y, h), (nx, ny) in zip(line, ways)]  # noqa: E731
    floor = lambda x, y, h: underside(x, y)  # noqa: E731
    rows = [at(3.2, floor), at(1.0, lambda x, y, h: min(h - 0.8, underside(x, y) + 0.9)), at(0.1, lambda x, y, h: min(h - 0.6, underside(x, y) + 3.0)),
            at(0.1, lambda x, y, h: h - 0.5), at(1.0, lambda x, y, h: h - 0.2), at(2.8, lambda x, y, h: h + (3.0 if h > 20.4 else 0.0))]      # up behind the red
    parts = [finished(plain(strip("rim", rows, m["satin"], closed=True), m), 50.0)]
    edge = [(x, y) for x, y, _ in rows[0]]
    sheet = CutSheet()
    keep = lambda x, y: inside(edge, x, y)  # noqa: E731
    sheet.cut([(edge, True)], underside)
    sheet.fill(keep, underside, 9.0)
    parts.append(finished(plain(sheet.build("underside", keep, m["satin"], flip=True), m), 40.0))
    lid = [(x, y) for x, y, _ in rows[-1]]                   # what closes the rim's top behind the shell
    parts.append(matte(prism_z("shelf", [p for p in lid if p[1] > 60.0], 19.8, 20.3, m["matte"]), m, "gap"))
    return parts + keel(m) + port(m)


def keel(m):
    K, C, parts = L.KEEL, L.CARTRIDGE, []
    up = lambda y: L.BASE[0] + L.BASE[1] * y + 1.0  # noqa: E731
    (y0, y1), (z0, z1), w = K["y"], K["z"], K["half"]
    block = solid("keel", [[(-w - 4, y0 - 2, up(y0)), (w + 4, y0 - 2, up(y0)), (w + 4, y1 + 3, up(y1)), (-w - 4, y1 + 3, up(y1))], [(-w, y0, z0), (w, y0, z0), (w, y1, z1), (-w, y1, z1)]], m["satin"])
    bevel(block, 2.4, 2)
    parts.append(finished(plain(block, m), 35.0))
    a, b, front = K["foot"]
    for side in (-1, 1):
        foot = solid("foot", [[(side * x, y, z) for x, y, z in ((a, front - 9.0, up(4)), (b + 4, front - 9.0, up(4)), (b + 4, 36.0, up(36)), (a, 36.0, up(36)))],
                              [(side * x, y, z) for x, y, z in ((a + 0.6, front, K["low"]), (b, front, K["low"]), (b, 36.0, z0), (a + 0.6, 36.0, z0))]], m["satin"])
        bevel(foot, 3.0, 3)
        parts.append(finished(plain(foot, m), 35.0))
        x0, x1, x2 = L.PLATES["x"]
        (p0, p1), low = L.PLATES["y"], L.PLATES["low"]
        plate = solid("plate", [[(side * x, y, up(y)) for x, y in ((x0, p0 - 5), (x2, p0 - 5), (x2, p1 + 4), (x0, p1 + 4))], [(side * x, y, low) for x, y in ((x0, p0), (x1, p0), (x1, p1), (x0, p1))]], m["satin"])
        bevel(plate, 1.0, 2)
        parts.append(finished(plain(plate, m), 35.0))
    front, back, low = K["wall"]
    parts.append(plain(box("wall", -a - 1, a + 1, front, back, low, up(4), m["satin"]), m))
    parts.append(matte(box("slot", -a - 1, a + 1, back, y0 + 1, low + 6.0, up(4), m["matte"]), m, "gap"))
    cart = box("cartridge", -C["half"], C["half"], *C["y"], *C["z"], m["red"])
    bevel(cart, 1.4, 2)
    parts.append(finished(plain(cart, m, "cart", "red"), 35.0))
    C = L.CLIP
    clip = box("clip", -C["half"], C["half"], *C["y"], *C["z"], m["satin"])
    bevel(clip, 2.0, 2)
    return parts + [finished(plain(clip, m), 35.0)]


def port(m):
    """The controller's plug in its port, and the block on its cable under it: they ride with the unit."""
    P, (x, y) = L.PLUG, L.PORT["at"]
    (w, d), (high, low) = P["size"], P["body"]
    slab = lambda a, b, z, r: [(p, q, z) for p, q in rounded(x, y, a, b, r, 3)]  # noqa: E731
    plug = solid("plug", [slab(w, d, z, 2.0) for z in (low, high)], m["satin"])
    bevel(plug, 0.8, 2)
    (bw, bd), end = P["boot"]
    boot = solid("boot", [slab(bw - 1.0, bd - 1.0, end, 3.0), slab(bw, bd, end + 1.0, 3.4), slab(bw, bd, low + 1.0, 3.4)], m["satin"])
    (cw, cd), (top_, foot) = P["choke"]
    choke = solid("choke", [slab(cw - 3.0, cd - 3.0, foot, 4.0), slab(cw, cd, foot + 1.6, 4.6), slab(cw, cd, foot + 9.0, 4.6), slab(cw - 1.2, cd - 1.2, foot + 9.2, 4.4), slab(cw, cd, foot + 9.4, 4.6),
                           slab(cw, cd, top_ - 1.6, 4.6), slab(cw - 3.0, cd - 3.0, top_, 4.0)], m["satin"])
    neck = strip("cable", [[(x + L.CABLE["r"] * math.cos(a), y + L.CABLE["r"] * math.sin(a), z) for a in (2 * math.pi * k / 10 for k in range(10))] for z in (top_ - 1.0, end + 1.0)], m["satin"], closed=True)
    ribs = [plain(box("rib", x - w / 2 - 0.4, x + w / 2 + 0.4, y - d / 2 - 0.4, y + d / 2 + 0.4, z, z + 0.7, m["satin"]), m) for z in (1.0, 3.2, 5.4)]
    return [finished(plain(o, m), 40.0) for o in (plug, boot, choke, neck)] + ribs


# ---- The sides and the back ------------------------------------------------------------------------------------------------------

def sides(m):
    """At each side the black speaker panel over the end of the red, its vents and its badge, and the block behind it."""
    P, E, B, parts = L.PANEL, L.EAR, L.BADGE, []
    (z0, x0), (z1, x1) = P["outer"]
    outer = lambda z: x0 + (x1 - x0) * (z - z0) / (z1 - z0)  # noqa: E731
    for side in (-1, 1):
        panel = solid("panel", [[(side * P["inner"], y, z) for y, z in P["plan"]], [(side * outer(z), y, z) for y, z in P["plan"]]], m["satin"])
        bevel(panel, 1.3, 2, 30.0)
        cutters = []
        for z in L.VENTS["z"]:
            back = back_at(z)
            cutters.append(box("vent", *sorted((side * L.VENTS["x"], side * 126.0)), back - 2.6, back + 6.0, z - L.VENTS["high"] / 2, z + L.VENTS["high"] / 2, m["matte"]))
        boolean(panel, join(cutters, "vents"))
        paint(panel, m["satin"], ATLAS.swatch("body"), lambda c, n, kind: kind == "satin")
        paint(panel, m["matte"], ATLAS.swatch("dark"), lambda c, n, kind: kind == "matte")
        parts.append(finished(panel, 35.0))
        (cy, cz), (w, h), (w1, h1) = B["at"], B["size"], B["face"]
        oval = lambda a, b, x, cy=cy, cz=cz, side=side: [(side * x, y, z) for y, z in rounded(cy, cz, a, b, b / 2 - 0.05, 5)]  # noqa: E731
        inner, step, face = B["x"]
        badge = solid("badge", [oval(w, h, inner), oval(w, h, step - 1.4), oval(w - 1.6, h - 1.6, step - 0.6), oval(w - 4.0, h - 3.6, step), oval(w1 + 0.8, h1 + 0.8, face - 0.7), oval(w1, h1, face)], m["satin"])
        plain(badge, m)
        uv = ATLAS.uv("oval", w1, h1)
        paint(badge, m["satin"], lambda co, side=side, cy=cy, cz=cz, uv=uv, w1=w1, h1=h1: uv(side * (co.y - cy) + w1 / 2, cz + h1 / 2 - co.z), lambda c, n, kind, side=side: side * n.x > 0.9 and abs(c.x) > face - 0.1)
        parts.append(finished(badge, 40.0))
        a, b = E["x"]
        for tone, (low, high), wide in (("body", (E["back"][0][0], E["split"]), 118.0), ("red", (E["split"], E["top"]), b)):
            heights = sorted({low, high} | {z for z, _ in E["back"] if low < z < high})
            block = solid("ear", [[(side * x, y, z) for x, y in ((a, 88.0), (wide, 88.0), (wide, back_at(z) - 0.3), (a, back_at(z) - 0.3))] for z in heights], m["satin"])
            bevel(block, 1.6, 2, 50.0)
            parts.append(finished(plain(block, m, tone, "red" if tone == "red" else "satin"), 35.0))
    return parts


def back_at(z):
    """How far back the sides reach, leaning."""
    line = L.EAR["back"]
    for (z0, y0), (z1, y1) in zip(line, line[1:]):
        if z <= z1:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return line[-1][1]


def back(m):
    """The red hood over the eye shade, the black panel with the two windows, the bar between them, the hollow for the nose, and the shade."""
    H, parts = L.HOOD, []
    y0, y1 = H["y"]
    arch = [(x, z) for x, z in H["line"]] + [(-x, z) for x, z in reversed(H["line"])]
    inner = [(x * (1 - H["thick"] / 86.0), z - H["thick"] * (0.3 if abs(x) > 80 else 1.0)) for x, z in arch]
    rows = [[(x, y, z) for x, z in line] for line, y in ((arch, y0), (arch, y1 - 0.8), (mixed(arch, inner, 0.4), y1), (inner, y1), (inner, y0))]
    parts.append(outwards(finished(red(strip("hood", rows, m["red"]), m), 40.0), Vector((0.0, 90.0, 40.0))))
    F = L.FRAME
    bed = [(x, 94.9, z) for (x, z), _ in L.SHADE] + [(-x, 94.9, z) for (x, z), _ in reversed(L.SHADE[1:])]
    parts.append(facing_back(matte(quads("bed", [(bed, (0, 1, 0))], m["matte"]), m, "fold")))      # what is behind the panel
    cheeks = [([(side * x, 94.6, z) for x, z in ((66.0, 17.0), (88.4, 17.0), (88.4, L.EAR["split"]), (66.0, L.EAR["split"]))], (0, 1, 0)) for side in (-1, 1)]
    parts.append(plain(quads("cheek", cheeks, m["satin"]), m))
    w, h, r, cz = F["outline"]
    (a, b), (c, d), corner = F["window"]
    ring = [(x, z) for x, z in rounded(0.0, cz, w, h, r, 8)]
    holes = [rounded(side * (a + b) / 2, (c + d) / 2, b - a, d - c, corner, 4) for side in (-1, 1)]
    sheet = CutSheet()
    sheet.cut([(ring, True)] + [(hole, True) for hole in holes], lambda x, z: 0.0)
    keep = lambda x, z: inside(ring, x, z) and not any(inside(hole, x, z) for hole in holes)  # noqa: E731
    parts.append(facing_back(plain(sheet.build("panel", keep, m["satin"], place=lambda x, z, _: (x, F["y"], z)), m)))
    parts.append(outwards(finished(plain(strip("edge", [[(x, F["y"], z) for x, z in ring], [(x, F["y"] - 7.0, z) for x, z in ring]], m["satin"], closed=True), m), 40.0), Vector((0.0, F["y"], cz))))
    for hole in holes:
        wall = plain(strip("window", [[(x, F["y"], z) for x, z in hole], [(x, F["y"] - F["deep"], z) for x, z in hole]], m["satin"], closed=True), m, "gloss")
        middle = Vector((sum(p[0] for p in hole) / len(hole), F["y"], (c + d) / 2))
        if sum((p.center - middle).dot(p.normal) for p in wall.data.polygons) > 0:
            wall.data.flip_normals()
        parts.append(wall)
        parts.append(facing_back(plain(quads("glass", [([(x, F["y"] - F["deep"], z) for x, z in hole], (0, 1, 0))], m["screen"]), m, "glass", "screen")))
    name = quads("name", [([(x, F["y"] + 0.08, z) for x, z in ((13.8, 65.0), (-13.8, 65.0), (-13.8, 72.4), (13.8, 72.4))], (0, 1, 0))], m["satin"])
    uv = ATLAS.uv("oval", 27.6, 7.4)
    paint(name, m["satin"], lambda co: uv(13.8 - co.x, 72.4 - co.z), lambda c, n, kind: True)
    parts.append(name)
    P = L.POST
    post = lathe("post", [(P["r"], 0.0), (P["r"], P["top"] - 27.4), (P["r"] - 0.6, P["top"] - 26.6), (0.0, P["top"] - 26.0)], m["satin"], 20)
    post.data.transform(Matrix.Translation((0.0, P["y"] - 1.4, 26.0)))
    parts.append(finished(plain(post, m), 50.0))
    slope = lambda z: 96.6 + 8.0 * phase(z, 10.0, 30.8)  # noqa: E731
    nose = solid("nose", [[(x, 88.0, z) for x, z in L.NOSE], [(x * 1.02, slope(z) - 1.2, z) for x, z in L.NOSE], [(x * 0.94, slope(z), z - 0.6 if z > 20 else z) for x, z in L.NOSE]], m["satin"])
    parts.append(finished(plain(nose, m), 40.0))
    return parts + shade_round(m)


def facing_back(part):
    if part.data.polygons[0].normal.y < 0:
        part.data.flip_normals()
    return part


def outwards(part, middle):
    """The part's faces turned away from a point, by the most of them."""
    if sum((p.center - middle).dot(p.normal) * p.area for p in part.data.polygons) < 0:
        part.data.flip_normals()
    return part


def shade_round(m):
    """The cloth eye shade: an open band from the unit to its rim, waisted, folded over there and back down its inside."""
    line = [(-x, z, -rx, ry, rz) for (x, z), (rx, ry, rz) in reversed(L.SHADE[1:])] + [(x, z, *rim) for (x, z), rim in L.SHADE]
    middle = Vector((0.0, 0.0, 50.0))
    y0, rows = 99.0, []

    def at(p, t, out):
        x, z, rx, ry, rz = p
        q = Vector((x + (rx - x) * t, y0 + (ry - y0) * t, z + (rz - z) * t))
        way = Vector((q.x * 0.55, 0.0, q.z - middle.z)).normalized()
        return tuple(q + way * out)
    for t, out in L.SHADE_ROWS:
        rows.append([at(p, t, out) for p in line])
    thick = L.SHADE_THICK
    rows.append([at(p, 1.012, -thick * 0.5) for p in line])
    for t, out in ((1.0, -thick), (0.7, -thick), (0.35, -thick), (0.0, -thick - 1.0)):
        rows.append([at(p, t, out) for p in line])
    band = strip("shade", rows, m["matte"])
    if band.data.polygons[len(line) // 2].normal.z < 0:
        band.data.flip_normals()
    ends = []
    for k in (0, len(line) - 1):                             # its cut edges, either side of the nose
        outer, inner = [row[k] for row in rows[:8]], [row[k] for row in reversed(rows[8:])]
        ends.append(([*outer, *reversed(inner)], (1.0 if k == 0 else -1.0, 0.0, 0.3)))
    finished(matte(band, m, "cloth"), 60.0)
    paint(band, m["matte"], ATLAS.swatch("fold"), lambda c, n, kind: (Vector((c.x * 0.55, 0.0, c.z - middle.z)).dot(n)) < 0)
    return [band, matte(quads("cut", ends, m["matte"]), m, "cloth")]


def screens(m):
    """What each window shows, facing back from just in front of its glass, and where it goes in the unit."""
    F, out = L.FRAME, {}
    (a, b), (c, d), _ = F["window"]
    w, h = b - a - 0.6, d - c - 0.6
    for side, eye in ((-1, "left"), (1, "right")):
        for k, name in enumerate(L.SCREENS):
            rx, ry, rw, rh = L.REGIONS[name]
            shift = side * 0.012 if name.startswith(("title", "game")) else 0.0      # each eye's picture a little apart: its depth
            part = curved(f"{eye}_{name}", w, h, 0.0, lambda p, q, rx=rx, ry=ry, rw=rw, rh=rh, s=shift: ((rx + min(0.998, max(0.002, p + s)) * rw) / L.ATLAS, 1 - (ry + 1 + q * (rh - 2)) / L.ATLAS), m["screen"], 1, 1)
            part.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
            out[f"{eye}_{name}"] = (part, Vector((side * (a + b) / 2, F["y"] - F["deep"] + 0.4 + 0.25 * k, (c + d) / 2)))
    return out


# ---- The stand -------------------------------------------------------------------------------------------------------------------

def pipe(m, points, radii, sides=10, tone="gloss"):
    """A round bar through points, its radius at each."""
    points, rings, normal = [Vector(p) for p in points], [], Vector((0.31, 0.17, 0.93)).normalized()
    for k, p in enumerate(points):
        ahead = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * radii[k]) for a in (2 * math.pi * j / sides for j in range(sides))])
    return finished(plain(solid("pipe", rings, m["satin"]), m, tone), 50.0)


def leg(m, side):
    """A leg: the wire down to the table, round its bend and back up to the rear, the sleeve on each run with the web between, the ball."""
    G = L.LEG
    P = {k: Vector((side * v[0], v[1], v[2])) for k, v in G.items() if isinstance(v, tuple) and len(v) == 3 and k != "ball"}
    r, s = G["wire"], G["sleeve"]
    run = [P["top"], P["s2"] + (P["bend"] - P["s2"]) * 0.7] + [tuple(p) for p in curve([P["s2"] + (P["bend"] - P["s2"]) * 0.8, P["bend"], P["foot"], P["rise"], P["s3"]], 5)] + [P["s4"], P["tip"]]
    parts = [pipe(m, run, [r] * len(run))]
    for a, b in (("s1", "s2"), ("s3", "s4")):
        parts.append(pipe(m, [P[a], P[b]], [s, s], 12, "body"))
    ball, neck, long_ = G["ball"]
    way = (P["tip"] - P["s4"]).normalized()
    ends = [(-0.62 * long_, neck - 0.8), (-0.62 * long_ + 0.8, neck), (-0.1 * long_, ball - 0.4), (0.0, ball), (0.10 * long_, ball - 0.3), (0.2 * long_, ball - 1.6), (0.28 * long_, ball - 3.8), (0.31 * long_, 0.8)]
    parts.append(pipe(m, [P["tip"] + way * t for t, _ in ends], [q for _, q in ends], 14, "body"))
    a, b, c, d = P["s1"], P["s2"], P["s3"], P["s4"]          # the web, hollowed on its open side
    middle = (b + c) / 2
    hollow = [a + (b - a) * 0.08, a + (b - a) * 0.5 + (d - b) * 0.10, middle + ((a + d) / 2 - middle) * 0.36, d + (c - d) * 0.5 + (a - c) * 0.10, d + (c - d) * 0.08]
    outline = [Vector(p) for p in curve(hollow, 4)] + [c, b]
    normal = (b - a).cross(d - c).normalized() * (G["web"] / 2)
    parts.append(finished(plain(solid("web", [[tuple(p + normal * k) for p in outline] for k in (-1, 1)], m["satin"]), m), 30.0))
    return parts


def stand(m):
    """The barrel the unit turns on with its latch and its knob, the bent bracket, the joint with Nintendo's oval, and the two legs."""
    B, J, parts = L.BARREL, L.JOINT, []
    y, z = B["at"]
    round_x = lambda name, ends, tone="body", steps=24: finished(plain(solid(name, [[(x, y + r * math.cos(a), z + r * math.sin(a)) for a in (2 * math.pi * k / steps for k in range(steps))] for x, r in ends], m["satin"]), m, tone), 40.0)  # noqa: E731
    a, b = B["x"]
    parts.append(round_x("barrel", [(a, B["r"] - 1.0), (a + 1.0, B["r"]), (b - 1.0, B["r"]), (b, B["r"] - 1.0)]))
    half, (near, far), (low, high) = B["latch"]
    latch = box("latch", -half, half, near, far, low, high, m["satin"])
    bevel(latch, 1.4, 2)
    parts.append(finished(plain(latch, m), 35.0))
    for k in range(5):                                       # the ribs of its PUSH button
        parts.append(plain(box("rib", -7.6, 7.6, near - 0.7, near + 1.0, low + 3.6 + 2.3 * k, low + 4.7 + 2.3 * k, m["satin"]), m))
    (x0, x1, r), (k0, k1), (tall, wide) = B["knob"]
    parts.append(round_x("shaft", [(x0 - 1.0, r), (x1 + 1.0, r)], steps=14))
    knob = [(y + tall * math.sin(t) * f(t), z + tall * math.cos(t) * f(t)) for t in (2 * math.pi * k / 24 for k in range(24)) for f in (lambda t: wide / tall + (1 - wide / tall) * abs(math.cos(t)) ** 1.6,)]
    parts.append(finished(plain(solid("knob", [[(x, y + (p - y) * q, z + (h - z) * q) for p, h in knob] for x, q in ((k0, 0.86), (k0 + 1.0, 1.0), (k1 - 1.0, 1.0), (k1, 0.86))], m["satin"]), m), 40.0))
    (n0, n1), r = B["nut"]
    parts.append(round_x("nut", [(n0, 1.4), (n0 + 1.6, r - 0.4), (n0 + 4.0, r), (n1 + 0.5, r)], "gloss", 12))
    K = L.BRACKET
    w0, w1 = K["half"]
    line, t = K["line"], K["thick"]
    rings = [[(-w, p, h), (w, p, h), (w, p + t * 0.7, h + t * 0.7), (-w, p + t * 0.7, h + t * 0.7)] for k, (p, h) in enumerate(line) for w in (w0 + (w1 - w0) * k / (len(line) - 1),)]
    parts.append(finished(plain(solid("bracket", rings, m["satin"]), m, "gloss"), 40.0))
    reach, level = K["tab"]
    tab = [(w0, 11.0), (w0, reach - 12.0)] + [(w0 * math.cos(a), reach - 12.0 + 12.0 * math.sin(a)) for a in (math.pi * k / 10 for k in range(1, 10))] + [(-w0, reach - 12.0), (-w0, 11.0)]
    parts.append(finished(plain(prism_z("tab", tab, level - 1.0, level + 1.0, m["satin"]), m, "gloss"), 30.0))
    place = Matrix.Translation(J["at"]) @ Matrix.Rotation(-math.radians(J["lean"]), 4, "X")
    f, g = J["deep"]
    ring = lambda k, yy: [place @ Vector((x * k, yy, h * k)) for x, h in J["outline"]]  # noqa: E731
    parts.append(finished(plain(solid("joint", [ring(0.93, f), ring(1.0, f + 1.6), ring(1.0, g)], m["satin"]), m), 40.0))
    plate = quads("plate", [([place @ Vector((x, f - 0.08, h)) for x, h in ((-11.0, 0.6), (11.0, 0.6), (11.0, 6.6), (-11.0, 6.6))], (0, -1, 0))], m["satin"])
    back_ = place.inverted()
    uv = ATLAS.uv("oval", 22.0, 6.0)
    paint(plate, m["satin"], lambda co: uv((back_ @ co).x + 11.0, 6.6 - (back_ @ co).z), lambda c, n, kind: True)
    return parts + [plate] + leg(m, 1) + leg(m, -1)


# ---- The cable -------------------------------------------------------------------------------------------------------------------

def chain(turn, tilt, leaves, way):
    """The cable's joints with the unit turned by `turn` degrees and tilted by `tilt`: from the block under its plug, straight down, to where it leaves the
    controller, along way at rest and off to the right of the stand's joint with the unit round."""
    C, (x, y) = L.CABLE, L.PORT["at"]
    start = Vector(L.PIVOT) + Matrix.Rotation(math.radians(tilt), 3, "X") @ Matrix.Rotation(math.radians(turn), 3, "Z") @ (Vector((x, y, L.PLUG["choke"][1][1])) + Vector(L.STAND_AT) - Vector(L.PIVOT))
    t = turn / TURN
    hang = C["hang"][0] + (C["hang"][1] - C["hang"][0]) * math.sin(math.pi * t)
    lead = way * (C["lead"][0] * (1 - t)) + Vector(C["lead"][1]) * t
    return even([start, start - Vector((0.0, 0.0, hang)), leaves + lead, leaves], C["links"])


def even(points, count):
    """count + 1 points evenly along the Bezier curve with these four."""
    a, b, c, d = points
    line = [a * (1 - t) ** 3 + b * (3 * t * (1 - t) ** 2) + c * (3 * t * t * (1 - t)) + d * t ** 3 for t in (k / 120 for k in range(121))]
    along = [0.0]
    for p, q in zip(line, line[1:]):
        along.append(along[-1] + (q - p).length)
    out, k = [], 0
    for i in range(count + 1):
        want = along[-1] * i / count
        while k < 119 and along[k + 1] < want:
            k += 1
        out.append(line[k].lerp(line[k + 1], (want - along[k]) / max(1e-9, along[k + 1] - along[k])))
    return out


def links(m, joints, long_):
    """A link for each span of the cable, about its middle, so it laps over both its neighbours alike; turned as it lies there at rest."""
    r, parts = L.CABLE["r"], {}
    for k, (p, q) in enumerate(zip(joints, joints[1:])):
        ends = [(r * 0.7, long_ / 2 + 0.75 * r), (r, long_ / 2), (r, -long_ / 2), (r * 0.7, -long_ / 2 - 0.75 * r)]
        rows = [[(e * math.cos(a), e * math.sin(a), z) for a in (2 * math.pi * j / 10 for j in range(10))] for e, z in reversed(ends)]
        part = finished(plain(solid(f"link{k}", rows, m["satin"]), m, "body"), 50.0)
        part.rotation_mode = "QUATERNION"
        part.rotation_quaternion = lying(p, q)
        parts[f"link{k}"] = (part, (p + q) / 2)
    return parts


def lying(p, q):
    """The turn that lays a link, made along -z, from p to q."""
    return Vector((0.0, 0.0, -1.0)).rotation_difference((q - p).normalized())


class Turn(Pose):
    """A Pose whose turn is a given one."""

    def __init__(self, offset, turn):
        super().__init__(*offset)
        self.turn = turn

    def rotation(self):
        return self.turn


# ---- The focused clip --------------------------------------------------------------------------------------------------------------

AWAY, HOME = (14, 62), (236, 284)                            # the unit turns to the viewer, and back
BACK, LEVEL = (50, 68), (230, 246)                           # and tilts back on it, for its eyes to look up at them
TURN, TILT = 200.0, -13.0
SHOWN = dict(boot=((66, 96),), title=((96, 128),), game=((128, 228),))
HITS = dict(start=(118,), a=(140, 158, 176, 194, 212), b=(149, 185, 203))


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def shown(f):
    """Which picture the windows show, if any."""
    for name, spans in SHOWN.items():
        if any(a <= f < b for a, b in spans):
            return name if name != "game" else ("game_1" if (f // 7) % 2 == 0 else "game_2")
    return None


def turned(f, a, b, c, d):
    """How far a move is made: from frame a to b, and taken back from c to d."""
    return smooth(phase(f, a, b)) - smooth(phase(f, c, d))


def timeline(rest, leaves, way, out):
    def poses(f):
        turn, tilt = TURN * turned(f, *AWAY, *HOME), TILT * turned(f, *BACK, *LEVEL)
        moves = {"virtualboy": Pose(spin=turn, pitch=tilt)}
        for eye in ("left", "right"):
            for name in L.SCREENS:
                moves[f"{eye}_{name}"] = Pose() if name == shown(f) else Pose(scale=HIDDEN)
        joints = rest if turn == 0.0 else chain(turn, tilt, leaves, way)
        for k in range(L.CABLE["links"]):
            moves[f"link{k}"] = Turn((joints[k] + joints[k + 1] - rest[k] - rest[k + 1]) / 2, lying(joints[k], joints[k + 1]) @ lying(rest[k], rest[k + 1]).inverted())
        t = phase(f, 134, 226)
        k = min(1.0, 5.0 * t, 5.0 * (1 - t)) if 0 < t < 1 else 0.0
        rock = Quaternion(out.cross(Vector((0.0, 0.0, 1.0))).normalized(), math.radians(6.0 * k * math.sin(2 * math.pi * 4.0 * t))) @ Quaternion(Vector((0.0, 0.0, 1.0)), math.radians(6.0 * k * math.cos(2 * math.pi * 3.0 * t)))
        moves["dpad_left"] = Turn((0.0, 0.0, 0.0), rock)
        for name, hits in HITS.items():
            moves[name] = Pose(*(out * -1.6 * max(tap(f, f0) for f0 in hits)))
        return moves
    return poses


# ---- Main --------------------------------------------------------------------------------------------------------------------------

def bake(parts, blockers, view, **how):
    lit(parts, blockers, *view, L.SWATCHES, (L.ATLAS, L.ATLAS), boxes=L.BOXES, lamps=L.LAMPS, **how)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    view = tuple(float(a) for a in args[2:4]) if len(args) > 3 else L.VIEW
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "virtualboy_print.png"))
    m = materials(L.COLOURS, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    unit = shell(m) + top(m) + base(m) + sides(m) + back(m)
    bake(unit, unit, view, reach=16.0, strength=0.62, rays=48)
    whole_unit = join(unit, "virtualboy")
    pivot = Vector(L.PIVOT)
    whole_unit.data.transform(Matrix.Translation(Vector(L.STAND_AT) - pivot))
    frame = stand(m)
    bake(frame, frame, view, reach=9.0, strength=0.5, rays=32)
    pad, held, face_way, leaves, way = virtualboy_pad.build(m)
    movers = [part for part, _ in held.values()]
    bake([pad] + movers, [pad], view, reach=8.0, strength=0.5, rays=32)
    for part, where in held.values():
        part.data.transform(Matrix.Translation(-where))
    rest = chain(0.0, 0.0, leaves, way)
    cable = links(m, rest, (lambda j: max((q - p).length for p, q in zip(j, j[1:])))(chain(TURN, TILT, leaves, way)))
    bake([part for part, _ in cable.values()], [], view, strength=0.0)
    shows = screens(m)
    shade([part for part, _ in shows.values()], [], strength=0.0)

    whole = join(frame + [pad], "stand")
    parts = {"virtualboy": (whole_unit, pivot), **held, **cable}
    parts.update({name: (part, where + Vector(L.STAND_AT) - pivot, "virtualboy") for name, (part, where) in shows.items()})
    finish("virtualboy", whole, parts, timeline(rest, leaves, way, face_way), L.LENGTH, *view, out, "Virtual Boy", shaded=True)


if __name__ == "__main__":
    main()
