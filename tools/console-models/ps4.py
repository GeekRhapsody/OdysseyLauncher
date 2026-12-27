"""The console theme's PlayStation 4 system model (godot/themes/console/models/systems/ps4.glb): the first PlayStation 4 and its
DualShock 4, a disc going in.

Built in Blender from ps4_layout.py's measurements, whose docstring says what the shapes are and how they were measured. Two decks
lie in one leaning parallelogram, parted all round by the slit; each is two blocks with the groove between them. The slit's inner
walls have the disc slot and the USB ports let into them, the backs their vents and sockets. The controller is ps4_pad.py's. The
printing is two textures, drawn by ps4_print.py.

It's black on a dark grid and stays black: the light on its flat faces is in their printing, on the round controller in its
vertex colours (ps4_layout.glow), and the slit's and the openings' shade is baked by relief.shade, as the launcher draws no
reflections and no shadows.

A node tree (card.finish()): the root (the turn to a three-quarter view, ps4_layout.YAW and PITCH; then the model spec's fit)
holding the set; the set holding the disc, the console's light bar in blue (three strengths) and in white (two), and the controller's
sticks, d-pad, four buttons and light bar. The disc and what isn't lit are shrunk to nothing.

The `focused` clip (9 s, looping): the disc comes to the slot and slides in, turning; the light bar pulses blue as the console
starts, then stays white, as Sony's support page on it says, and the controller's lights blue, player 1's; the game is played; the white
pulses and goes off as the console does, and the disc comes back out.

Five materials (matte, gloss; pad, shine, disc) and two 1024² textures, within the system model budget. Run from the repo root:

    python tools/console-models/ps4_print.py artifacts/ps4
    blender -b --factory-startup --python tools/console-models/ps4.py -- artifacts/ps4 godot/themes/console/models/systems/ps4.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps4_layout as L  # noqa: E402
import ps4_pad  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive import finished  # noqa: E402
from mega_drive_cartridge import bevel, box, join, prism_x  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(matte=0.75, gloss=0.16, pad=0.55, shine=0.3, disc=0.25)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
PARTS = Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
Z0, Z1 = L.SLIT
G0, G1 = L.GROOVE["x"]
LEAN = math.hypot(1.0, L.SLANT)
FRONT, BACK = Vector((0.0, -1.0, L.SLANT)) / LEAN, Vector((0.0, 1.0, -L.SLANT)) / LEAN      # the ways they face


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def mapped(obj, mat, region, w, h, across, keep):
    """A region's print over the faces keep accepts; across: a corner to millimetres from the region's left and top."""
    uv = PRINT.uv(region, w, h)
    paint(obj, mat, lambda co: uv(*across(co)), lambda c, n, kind: keep(n))
    return obj


def trimmed(obj, gone):
    """An object without the large faces whose normals gone accepts."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() > 60.0 and gone(f.normal)], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    return obj


# ---- The decks -------------------------------------------------------------------------------------------------------------

def block(m, x0, x1, upper):
    """One of the four blocks the decks are: glossy or matte, printed on each side but its back, which back() makes."""
    z0, z1 = (Z1, L.HEIGHT) if upper else (0.0, Z0)
    glossy = upper and x0 < G0
    mat = m["gloss" if glossy else "matte"]
    profile = [(L.front_y(z0), z0), (L.back_y(z0), z0), (L.back_y(z1), z1), (L.front_y(z1), z1)]
    part = prism_x("block", profile, x0, x1, mat)
    bevel(part, L.EDGE, segments=2, angle=30.0)
    trimmed(part, lambda n: n.y > 0.6)
    tint(part, mat, "gloss_edge" if glossy else "matte_edge")
    low, high = z0 * LEAN, z1 * LEAN
    if upper:
        mapped(part, mat, "front_gloss" if glossy else "front_matte", x1 - x0, high - low, lambda co: (co.x - x0, high - co.z * LEAN), lambda n: n.dot(FRONT) > 0.98)
        y0, y1 = L.front_y(z1), L.back_y(z1)
        mapped(part, mat, "top_gloss" if glossy else "top_matte", x1 - x0, y1 - y0, lambda co: (co.x - x0, y1 - co.y), lambda n: n.z > 0.98)
    else:
        paint(part, mat, PRINT.swatch("low"), lambda c, n, kind: n.dot(FRONT) > 0.98)
        paint(part, mat, PRINT.swatch("ledge"), lambda c, n, kind: n.z > 0.98)
    paint(part, mat, PRINT.swatch("under"), lambda c, n, kind: n.z < -0.98)
    for way in (-1, 1):
        outer = (x0 if way < 0 else x1) * way == L.HALF
        if not outer:
            paint(part, mat, PRINT.swatch("wall"), lambda c, n, kind, way=way: n.x * way > 0.98)
        elif glossy:
            paint(part, mat, PRINT.swatch("gloss"), lambda c, n, kind, way=way: n.x * way > 0.98)
        else:
            mapped(part, mat, "side", 306.0, L.HEIGHT, lambda co: (co.y, L.HEIGHT - co.z), lambda n, way=way: n.x * way > 0.98)
    return finished(part, 40.0)


def mark(m):
    """The PlayStation mark's patch on the glossy top, a tenth of a millimetre over it."""
    (cx, cy), (w, h) = L.MARK["at"], L.MARK_VIEW
    y1 = min(cy + h / 2, L.back_y(L.HEIGHT) - L.EDGE - 0.1)
    z = L.HEIGHT + 0.1
    part = quads("mark", [([(cx - w / 2, cy - h / 2, z), (cx + w / 2, cy - h / 2, z), (cx + w / 2, y1, z), (cx - w / 2, y1, z)], (0, 0, 1))], m["gloss"])
    return mapped(part, m["gloss"], "mark", w, h, lambda co: (co.x - cx + w / 2, cy + h / 2 - co.y), lambda n: True)


def spine(m):
    """What the groove has at its floor: the light bar's channel over the top and down the front, black below."""
    e = L.GROOVE["deep"]
    d = e * LEAN                                            # its floor's front and back, set in square to them
    parts = []
    for z0, z1, top in ((Z1 + 0.6, L.HEIGHT - e, "bar"), (0.8, Z0 - 1.6, "dark")):
        profile = [(L.front_y(z0) + d, z0), (L.back_y(z0) - d, z0), (L.back_y(z1) - d, z1), (L.front_y(z1) + d, z1)]
        part = tint(prism_x("spine", profile, G0 - 0.4, G1 + 0.4, m["gloss"]), m["gloss"], "dark")
        mapped(part, m["gloss"], "groove", G1 - G0, L.RISE, lambda co: (co.x - G0, L.RISE - co.z * LEAN), lambda n: n.dot(FRONT) > 0.9)
        paint(part, m["gloss"], PRINT.swatch(top), lambda c, n, kind: n.z > 0.9)
        parts.append(part)
    return parts


# ---- The slit --------------------------------------------------------------------------------------------------------------

def slit(m):
    """The slit's inner walls, and the lower deck's top round them, close enough to hold their shade."""
    ring = [(-x, y) for x, y in reversed(L.CORE)] + L.CORE      # anticlockwise from above but for its front
    x1, y = L.CORE[0]
    z0, z1 = Z0 - 0.2, Z1 + 0.2
    parts = []

    sheet = CutSheet()
    outline = [(-x1, z0), (x1, z0), (x1, z1), (-x1, z1)]
    S = L.DISC_SLOT
    holes = [[(S["x"][0], S["z"][0]), (S["x"][1], S["z"][0]), (S["x"][1], S["z"][1]), (S["x"][0], S["z"][1])]]
    holes += [[(a, L.USB["z"][0]), (b, L.USB["z"][0]), (b, L.USB["z"][1]), (a, L.USB["z"][1])] for a, b in L.USB["x"]]
    sheet.cut([(outline, True)] + [(hole, True) for hole in holes], lambda x, z: 0.0)
    wall = sheet.build("slit", lambda x, z: not any(inside(hole, x, z) for hole in holes), m["matte"], lambda x, z, h: (x, y, z))
    parts.append(mapped(wall, m["matte"], "slit_front", 2 * x1, Z1 - Z0, lambda co: (co.x + x1, Z1 - co.z), lambda n: True))
    into = lambda u, v, h: (u, y - h, v)  # noqa: E731
    parts += well(holes[0], into, S["deep"], m["matte"], "dark", "dark", tint=tint)
    for hole, (a, b) in zip(holes[1:], L.USB["x"]):
        parts += well(hole, into, L.USB["deep"], m["matte"], "metal", "dark", tint=tint)
        low, high = L.USB["z"]
        parts.append(tint(box("tongue", a + 1.2, b - 1.2, y + 1.0, y + L.USB["deep"], high - 2.6, high - 0.8, m["matte"]), m["matte"], "tongue"))

    for way in (-1, 1):
        side = L.CORE if way > 0 else [(-x, v) for x, v in reversed(L.CORE)]
        walls = strip("slit", [[(px, py, z) for px, py in side] for z in (z0, z1)], m["matte"])
        tint(walls, m["matte"], "wall")
        y0, y1 = L.CORE[2][1], L.CORE[3][1]
        mapped(walls, m["matte"], "slit_side", y1 - y0, Z1 - Z0, lambda co: (co.y - y0, Z1 - co.z), lambda n: abs(n.x) > 0.99)
        parts.append(walls)
    xb, yb = L.CORE[-1]
    parts.append(tint(quads("slit", [([(-xb, yb, z0), (xb, yb, z0), (xb, yb, z1), (-xb, yb, z1)], (0, 1, 0))], m["matte"]), m["matte"], "vent"))

    e = L.EDGE + 0.15
    near, far = L.front_y(Z0) + e, L.back_y(Z0) - e
    core = [(-x, v) for x, v in reversed(L.CORE)] + L.CORE
    for x0, x2 in ((-L.HALF + e, G0 - e), (G1 + e, L.HALF - e)):
        plan = [(x0, near), (x2, near), (x2, far), (x0, far)]
        ledge = CutSheet()
        ledge.cut([(plan, True), (core, True), ([(x0, near + 3.6), (x2, near + 3.6)], False), ([(x0, far - 2.6), (x2, far - 2.6)], False)], lambda x, v: 0.0)
        top = ledge.build("ledge", lambda x, v, p=plan: inside(p, x, v) and not inside(core, x, v), m["matte"], lambda x, v, h: (x, v, Z0 + 0.06))
        parts.append(tint(top, m["matte"], "ledge"))
    return parts


# ---- The back --------------------------------------------------------------------------------------------------------------

def back(m):
    """The backs of the four blocks, seen from behind: their openings let into them."""
    C, parts = L.CELL, []
    at = lambda u, b, h: tuple(Vector((-u, L.back_y(L.on_slope(b)), L.on_slope(b))) + BACK * h)  # noqa: E731
    e = L.EDGE * 0.9
    for cells, foot, z0, z1 in ((L.UPPER, C["upper"], Z1, L.HEIGHT), (L.LOWER, C["lower"], 0.0, Z0)):
        for x0, x1 in ((-L.HALF, -G1), (-G0, L.HALF)):
            low, high = z0 * LEAN + e, z1 * LEAN - e
            plan = [(x0 + e, low), (x1 - e, low), (x1 - e, high), (x0 + e, high)]
            mine = [c for c in cells if x0 < c[0] < x1]
            holes = [[(u, v) for u, v in rounded(x + w / 2, foot + C["high"] / 2, w, C["high"], C["r"], 2)] for x, w, _ in mine]
            sheet = CutSheet()
            sheet.cut([(plan, True)] + [(hole, True) for hole in holes], lambda u, b: 0.0)
            mat = m["gloss" if z0 > 0 and x0 > 0 else "matte"]
            wall = sheet.build("back", lambda u, b, p=plan, hs=holes: inside(p, u, b) and not any(inside(h, u, b) for h in hs), mat, lambda u, b, h: at(u, b, 0.0))
            printed = lambda part, mat=mat: mapped(part, mat, "back", 2 * L.HALF, L.RISE, lambda co: (L.HALF - co.x, L.RISE - co.z * LEAN), lambda n: True)  # noqa: E731
            parts.append(printed(wall))
            for hole, (_, _, kind) in zip(holes, mine):
                deep = 1.0 if kind == "seal" else C["deep"]
                sides, floor = well(hole, at, deep, mat, "wall", "wall", tint=tint)
                uv = PRINT.uv("back", 2 * L.HALF, L.RISE)
                middle = at(0.0, 0.0, -deep)
                paint(floor, mat, lambda co, mid=middle: uv(L.HALF - co.x, L.RISE - (co - Vector(mid)).dot(Vector((0.0, L.SLANT, 1.0)) / LEAN)), lambda c, n, k: True)
                parts += [sides, floor]
    return parts


def feet(m):
    F, r = L.FEET, L.FEET["r"]
    return [tint(solid("foot", [[(x + r * math.cos(a), y + r * math.sin(a), z) for a in [2 * math.pi * k / 16 for k in range(16)]] for z in (-F["high"], 0.1)], m["matte"]), m["matte"], "rubber")
            for x, y in F["at"]]


# ---- What moves ------------------------------------------------------------------------------------------------------------

def bar(m, tone):
    """The light bar lit: along the groove's floor from front to back and down the upper front, its light on the groove's walls."""
    e, low = L.GROOVE["deep"], L.on_slope(L.BAR[0])
    d, z = (e - 0.12) * LEAN, L.HEIGHT - e + 0.12
    way = [(L.front_y(low) + d, low), (L.front_y(z) + d, z), (L.back_y(z) - d, z)]
    up = [Vector((0.0, *(p))) for p in ((-1.0, L.SLANT), (-0.6, 1.0), (0.0, 1.0))]
    rows = [[(x, y, h) for y, h in way] for x in (G0 + 0.05, G1 - 0.05)]
    parts = [strip("bar", rows[::-1], m["gloss"])]
    for x, order in ((G0 + 0.06, 1), (G1 - 0.06, -1)):
        foot = [(x, y, h) for y, h in way]
        brow = [tuple(Vector(p) + u.normalized() * 1.3) for p, u in zip(foot, up)]
        parts.append(strip("bar", [foot, brow][::order], m["gloss"]))
    return tint(join(parts, "bar"), m["gloss"], tone)


def disc(m):
    r, t = L.DISC["diameter"] / 2, L.DISC["thickness"]
    part = lathe("disc", [(0.01, -t / 2), (r, -t / 2), (r, t / 2), (0.0, t / 2)], m["disc"], 56)
    coloured(part, m["disc"], PARTS, "metal")
    label = PARTS.uv("disc", 2 * r, 2 * r)
    paint(part, m["disc"], lambda co: label(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.9)
    return smoothed(part, 30.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------

IN, ON, WHITE_AT, OFF, DARK, OUT = (8, 46), 50, 98, 212, 232, (222, 262)      # the disc; blue, white, pulsing white, off; the disc
BAR = ("blue_low", "blue", "blue_high", "white_low", "white")                # the light bar's colours, each a part
HITS = dict(cross=(112, 134, 156, 184), circle=(122, 166, 198), square=(146,), triangle=(176,))


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def disc_at(f):
    """How far out of its seat the disc is, how far it has turned, and its size."""
    (a, b), (c, d) = IN, OUT
    if f < a or f >= d:                                     # in its seat, so the card's fit doesn't count where it waits
        return 0.0, 0.0, HIDDEN
    going, coming = smooth(phase(f, a + 14, b)), smooth(phase(f, c, d - 14))
    size = back_out(phase(f, a, a + 8)) if f < 150 else 1 - ease_in(phase(f, d - 9, d))
    return L.DISC["out"] * (1 - going + coming), 220.0 * (going - coming), max(HIDDEN, min(1.0, size))


def bar_at(f):
    """Which of the light bar's colours shows: blue rising and falling as the console starts, white while it runs, white rising
    and falling as it goes off."""
    if ON <= f < WHITE_AT:
        level = 0.5 - 0.5 * math.cos(2 * math.pi * (f - ON) / 24.0)
        return "blue_low" if level < 0.34 else "blue" if level < 0.72 else "blue_high"
    if WHITE_AT <= f < OFF:
        return "white"
    if OFF <= f < DARK:
        level = 0.5 + 0.5 * math.cos(2 * math.pi * (f - OFF) / 13.3)
        return "white" if level > 0.6 else "white_low" if level > 0.2 else None
    return None


def timeline(f, normal):
    """Every part's pose. normal: the way out of the controller's face, which its buttons sink along."""
    out, turn, size = disc_at(f)
    t = phase(f, 104, 210)
    k = min(1.0, 5.0 * t, 5.0 * (1 - t)) if 0 < t < 1 else 0.0
    tilt = L.PAD["tilt"]
    wave = lambda turns, amount, shift=0.0: amount * k * math.sin(2 * math.pi * turns * t + shift)  # noqa: E731
    poses = {"disc": Pose(y=-out, spin=turn, scale=size), "pad_light": Pose() if WHITE_AT <= f < OFF else Pose(scale=HIDDEN),
             "left": Pose(pitch=wave(3.0, tilt), roll=wave(2.0, tilt, 1.4)), "right": Pose(pitch=wave(2.0, tilt * 0.8, 1.0), roll=wave(3.0, tilt * 0.8)),
             "dpad": Pose(pitch=wave(2.0, 2.5), roll=wave(3.0, 2.5, 0.8))}
    for name in BAR:
        poses["bar_" + name] = Pose() if bar_at(f) == name else Pose(scale=HIDDEN)
    for name, hits in HITS.items():
        poses[name] = Pose(*(normal * -L.PAD["press"] * max(tap(f, f0) for f0 in hits)))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (L.YAW, L.PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    prints = {name: bpy.data.images.load(os.path.join(images, f"ps4_{name}.png")) for name in ("print", "parts")}
    m = materials(L.COLOURS, ROUGHNESS, dict(matte=prints["print"], gloss=prints["print"], pad=prints["parts"], shine=prints["parts"], disc=prints["parts"]))

    blocks = [block(m, -L.HALF, G0, True), block(m, G1, L.HALF, True), block(m, -L.HALF, G0, False), block(m, G1, L.HALF, False)]
    plain = blocks + [mark(m)] + spine(m) + feet(m)
    hollow = slit(m) + back(m)
    shade(hollow, blocks + hollow, reach=12.0, strength=0.8, rays=64)
    shade(plain, plain, strength=0.0)
    zs = sum(L.DISC_SLOT["z"]) / 2
    seat = Vector((sum(L.DISC_SLOT["x"]) / 2, L.CORE_FRONT + L.DISC["diameter"] / 2 + 2.0, zs))
    parts = dict(disc=(disc(m), seat))
    for tone in BAR:
        parts["bar_" + tone] = (bar(m, tone), Vector((0.0, 0.0, 0.0)))
    shade([part for part, _ in parts.values()], blocks, strength=0.0)
    pad, held, normal = ps4_pad.build(m)
    parts.update(held)
    whole = join(plain + hollow + [pad], "ps4")
    for name, (part, _) in parts.items():
        part.name = part.data.name = name
    finish("ps4", whole, parts, lambda f: timeline(f, normal), L.LENGTH, yaw, pitch, out, "PlayStation 4", shaded=True)


if __name__ == "__main__":
    main()
