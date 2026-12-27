"""The console theme's PlayStation 3 system model (godot/themes/console/models/systems/ps3.glb): the first PlayStation 3, standing up,
and its SIXAXIS, a Blu-ray going in.

Built in Blender from ps3_layout.py's measurements, whose docstring says what the shapes are and how they were measured. The
console is built lying flat, as it was measured, from five blocks extruded across its width: the lid, the chrome piece (the strip
along the lid's front edge and the drive's face under it), the flap over its left half, the body with the black shelf in front of
the drive, and the base. The slot is let into the drive's face. It is then stood on its left end (stood()): that draws it about a
quarter larger than lying flat, its name reads across, and its curve still shows along the top. The controller is ps3_pad.py's.
The printing is two textures, drawn by ps3_print.py.

It's black on a dark grid and stays black: the light on the console is in its printing, on the round controller in its vertex
colours (ps3_layout.glow), as the launcher draws no reflections and no shadows.

A node tree (card.finish()): the root (the turn to a three-quarter view, ps3_layout.YAW and PITCH; then the model spec's fit) holding
the set; the set holding the disc, the power light in red and in green, the disc light, and the controller's sticks, d-pad and four
buttons. What isn't lit, and the disc in its seat, are shrunk to nothing.

The `focused` clip (9 s, looping): in standby its power light is red; a disc comes to the slot and slides in, which switches it on:
the power light turns green and the disc light blue; the game is played; the disc comes back out, the blue goes, the green flashes
as it switches off, and the red is back.

Six materials (gloss, satin, chrome; pad, shine, disc) and two 1024² textures, within the system model budget. Run from the repo root:

    python tools/console-models/ps3_print.py artifacts/ps3
    blender -b --factory-startup --python tools/console-models/ps3.py -- artifacts/ps3 godot/themes/console/models/systems/ps3.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps3_layout as L  # noqa: E402
import ps3_pad  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive import finished  # noqa: E402
from mega_drive_cartridge import bevel, box, join, prism_x  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(gloss=0.22, satin=0.6, chrome=0.3, shine=0.25, pad=0.55, disc=0.25)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
PARTS = Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
HALF, RIGHT = L.HALF, L.FLAP["right"]


def mapped(obj, mat, atlas, region, view, across, keep):
    """A region's print over the faces keep(centre, normal) accepts. view: (u, u, v, v) it covers; across(co): where a corner is."""
    u0, u1, v0, v1 = view
    uv = atlas.uv(region, u1 - u0, v1 - v0)

    def at(co):
        u, v = across(co)
        return uv(u - u0, v1 - v)
    paint(obj, mat, at, lambda c, n, kind: keep(c, n))
    return obj


def ends_and_back(part, mat):
    """The two ends' and the back's prints, on whichever faces look those ways."""
    mapped(part, mat, PRINT, "right", L.END_VIEW, lambda co: (co.y, co.z), lambda c, n: n.x > 0.98)
    (y0, y1, z0, z1) = L.END_VIEW
    mapped(part, mat, PRINT, "left", (-y1, -y0, z0, z1), lambda co: (-co.y, co.z), lambda c, n: n.x < -0.98)
    return mapped(part, mat, PRINT, "back", L.BACK_VIEW, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.98)


def trimmed(obj, gone):
    """An object without the faces gone(centre, normal) accepts: those inside the case, and those made another way."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if gone(f.calc_center_median(), f.normal)], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    return obj


# ---- The blocks ------------------------------------------------------------------------------------------------------------

def lid(m):
    y0, y1 = L.LID[0] - 0.4, L.LID[1]                       # a little into the strip and the body, so nothing shows between them
    profile = L.arc_points(L.TOP, y0, y1, 36) + [(y1, L.SEAM[1][1] - 1.0), (y0, L.SEAM[0][1] - 1.0)]
    part = prism_x("lid", profile, -HALF, HALF, m["gloss"])
    bevel(part, L.EDGE, segments=3, angle=30.0)
    trimmed(part, lambda c, n: n.y < -0.9 or n.z < -0.9)
    coloured(part, m["gloss"], PRINT, "lid_edge")
    mapped(part, m["gloss"], PRINT, "top", (-HALF, HALF, y0, y1), lambda co: (co.x, co.y), lambda c, n: n.z > 0.85 and abs(n.x) < 0.02)
    return finished(ends_and_back(part, m["satin"]), 40.0)


def word(m):
    """PLAYSTATION 3's patch, a tenth of a millimetre over the lid it follows."""
    x0, x1, y0, y1 = L.WORD_VIEW
    (cy, cz, r) = L.TOP
    arc = L.arc_points((cy, cz, r + 0.1), y0, y1, 28)
    part = strip("word", [[(x, y, z) for y, z in reversed(arc)] for x in (x0, x1)], m["gloss"])
    if part.data.polygons[0].normal.z < 0:
        part.data.flip_normals()
    return smoothed(mapped(part, m["gloss"], PRINT, "word", (-y1, -y0, x0, x1), lambda co: (-co.y, co.x), lambda c, n: True), 40.0)


def chrome(m):
    """The strip along the lid's front edge and, on the right half, the drive's face under it: that without its front, which
    drive() makes."""
    (fy, fz), (cy, cz), y1 = L.FOOT, L.CREASE, L.LID[0] - 0.2
    brow, deep = (y1, L.arc_z(L.TOP, y1)), L.FLAP["strip"]
    facing = Vector((0.0, fz - cz, cy - fy)).normalized()
    parts = []
    for x0, x1, profile in ((-HALF, RIGHT, [(cy, cz - deep), (cy, cz), brow, (y1, brow[1] - deep)]), (RIGHT, HALF, [(fy, fz - 1.0), (cy, cz), brow, (y1, L.SEAM[0][1])])):
        part = prism_x("chrome", profile, x0, x1, m["chrome"])
        bevel(part, 0.7, segments=2, angle=20.0)
        trimmed(part, lambda c, n: n.dot(facing) > 0.98 and c.z < cz - 2.0 or abs(c.x - RIGHT) < 0.05 or n.y > 0.9 or n.z < -0.9)
        coloured(part, m["chrome"], PARTS, "chrome")
        paint(part, m["chrome"], PARTS.swatch("chrome_edge"), lambda c, n, kind: 0.05 < -n.y < 0.9 and abs(n.x) < 0.9)
        parts.append(finished(part, 40.0))
    return parts


def body(m):
    """The lower half of the lens: the shelf, the front edge, the arc underneath, the back up to the seam."""
    (sy, sz), rear = L.SEAM[0], L.REAR
    under = L.arc_points(L.LOW, L.NOSE[2][0], rear[0][0], 30)
    profile = [L.NOSE[0], L.NOSE[1], *under, *rear[1:], (sy, sz), L.FOOT]
    part = prism_x("body", profile, -HALF, HALF, m["satin"])
    bevel(part, 0.8, segments=2, angle=30.0)
    trimmed(part, lambda c, n: n.z > 0.9 and c.y > L.SEAM[0][0])
    coloured(part, m["satin"], PRINT, "body")
    paint(part, m["satin"], PRINT.swatch("under"), lambda c, n, kind: n.z < -0.6)
    paint(part, m["satin"], PRINT.swatch("body_edge"), lambda c, n, kind: c.y < 1.0 and c.z > L.NOSE[0][1] - 1.0 and 0.1 < n.z < 0.97)
    mapped(part, m["shine"], PARTS, "shelf", (RIGHT, HALF, L.NOSE[0][0], L.FOOT[0]), lambda co: (co.x, co.y), lambda c, n: n.z > 0.97 and c.y < L.FOOT[0])
    return finished(ends_and_back(part, m["satin"]), 40.0)


def flap(m):
    """The flap over the card slots and the USB ports: the lid's own arc carried on to the front edge."""
    F = L.FLAP
    (cy, cz, r) = L.TOP
    arc = L.arc_points((cy, cz, r - 0.4), F["front"], L.CREASE[0] + 0.3, 8)
    under, back = L.CREASE[1] - F["strip"], L.LID[0] - 0.2   # it runs on under the strip, back to the lid
    part = prism_x("flap", arc + [(arc[-1][0], under), (back, under), (back, F["foot"]), (F["front"], F["foot"])], -HALF, F["right"], m["gloss"])
    bevel(part, 0.7, segments=2, angle=30.0)
    coloured(part, m["gloss"], PRINT, "flap")
    paint(part, m["gloss"], PRINT.swatch("lid_edge"), lambda c, n, kind: c.y < 3.0 and 0.1 < n.z < 0.9 and -n.y > 0.3)
    mapped(part, m["satin"], PRINT, "left", (-L.END_VIEW[1], -L.END_VIEW[0], *L.END_VIEW[2:]), lambda co: (-co.y, co.z), lambda c, n: n.x < -0.98)
    gap = box("gap", -HALF + 1.0, F["right"], F["front"] + 0.5, 30.0, L.NOSE[0][1], F["foot"], m["satin"])
    rim = [2 * math.pi * k / 10 for k in range(10)]
    dots = quads("dots", [([(x + 0.7 * math.cos(a), F["front"] - 0.04, F["dot_z"] + 0.7 * math.sin(a)) for a in rim], (0, -1, 0)) for x in F["dots"]], m["satin"])
    return [finished(part, 40.0), coloured(gap, m["satin"], PRINT, "gap"), coloured(dots, m["satin"], PRINT, "dark")]


def seals(m):
    """Dark strips just behind the seam round the ends and the back, and behind the lid's front edge at each end, where the blocks'
    rounded edges would let the background in."""
    (y0, z0), (y1, z1) = L.SEAM
    front, back, x, half = y0 - 10.0, L.LID[1] - 0.8, HALF - 1.5, 3.5
    z0 -= (z1 - z0) / (y1 - y0) * 10.0
    faces = [([(side * x, front, z0 - half), (side * x, back, z1 - half), (side * x, back, z1 + half), (side * x, front, z0 + half)], (side, 0, 0)) for side in (-1, 1)]
    faces += [([(side * x, y0 - 5.2, 55.0), (side * x, y0 + 3.3, 55.0), (side * x, y0 + 3.3, 78.6), (side * x, y0 - 5.2, 76.5)], (side, 0, 0)) for side in (-1, 1)]
    faces.append(([(-x, back, z1 - half), (x, back, z1 - half), (x, back, z1 + half), (-x, back, z1 + half)], (0, 1, 0)))
    return coloured(quads("seals", faces, m["satin"]), m["satin"], PRINT, "gap")


def base(m):
    """The box the lens lies on: its front edge leaning, with the grille in it; its underside raised at the back right."""
    B = L.BASE
    (lean, high), (step, start, up) = B["lean"], B["step"]
    top = [(y, z + 2.0) for y, z in L.arc_points(L.LOW, B["front"], B["back"], 10)]
    front, back = [(lean, 0.0), (B["front"], high)], [(B["back"], up), (start + 4.0, up), (start, 0.0)]
    parts = []
    for x0, x1, foot in ((B["left"], step, [(B["back"], 0.0)]), (step, B["right"], back)):
        part = coloured(prism_x("base", front + top + foot, x0, x1, m["satin"]), m["satin"], PRINT, "base")
        paint(part, m["satin"], PRINT.swatch("under"), lambda c, n, kind: n.z < -0.9)
        width, rise = B["right"] - B["left"], math.hypot(B["front"] - lean, high)
        mapped(part, m["satin"], PRINT, "grille", (0.0, width, 0.0, rise), lambda co: (co.x - B["left"], co.z * rise / high), lambda c, n: n.y < -0.3 and n.z < -0.3 or n.y < -0.3 and n.z > 0.3)
        parts.append(finished(ends_and_back(part, m["satin"]), 40.0))
    return parts


def feet(m):
    """The rubber feet on its left end, which it stands on."""
    return [coloured(box("foot", -HALF - L.FOOT_HIGH, -HALF + 0.2, y - w / 2, y + w / 2, z - h / 2, z + h / 2, m["satin"]), m["satin"], PRINT, "rubber") for y, z, w, h in L.FEET]


# ---- The drive -------------------------------------------------------------------------------------------------------------

def on_face(x, b, high=0.0):
    """A point of the drive's face, x across and b up its slope, high off it."""
    y, z = L.on_drive(b)
    way = Vector((L.FOOT[1] - L.CREASE[1], L.CREASE[0] - L.FOOT[0])).normalized()
    return x, y + way.x * high, z + way.y * high


def drive(m):
    """The drive's chrome face, its recess and the slot in that, a dark box deep enough for the disc."""
    ring = lambda spot: [(spot["x"][0], spot["b"][0]), (spot["x"][1], spot["b"][0]), (spot["x"][1], spot["b"][1]), (spot["x"][0], spot["b"][1])]  # noqa: E731
    outer, inner, deep = ring(L.RECESS), ring(L.SLOT), L.RECESS["deep"]
    whole = [(RIGHT, -0.8), (HALF - 0.7, -0.8), (HALF - 0.7, L.SLOPE - 0.6), (RIGHT, L.SLOPE - 0.6)]
    parts = []
    for bounds, hole, high, tone in ((whole, outer, 0.0, None), (outer, inner, -deep, "recess")):
        sheet = CutSheet()
        sheet.cut([(bounds, True), (hole, True)], lambda x, b: 0.0)
        face = sheet.build("drive", lambda x, b, p=bounds, h=hole: inside(p, x, b) and not inside(h, x, b), m["chrome"], lambda x, b, z, d=high: on_face(x, b, d))
        if tone:
            coloured(face, m["chrome"], PARTS, tone)
        else:
            foot, rise = L.FOOT[1], (L.CREASE[1] - L.FOOT[1]) / L.SLOPE
            mapped(face, m["chrome"], PARTS, "drive", (RIGHT, HALF, 0.0, L.SLOPE), lambda co: (co.x, max(0.0, (co.z - foot) / rise)), lambda c, n: True)
        parts.append(face)
    tint = lambda obj, mat, tone: coloured(obj, mat, PARTS, tone)  # noqa: E731
    parts += well(outer, on_face, deep, m["chrome"], "chrome", None, tint=tint)
    into = lambda x, b, high: (lambda p: (p[0], p[1] - high, p[2]))(on_face(x, b, -deep))  # noqa: E731
    return parts + well(inner, into, L.SLOT["deep"], m["chrome"], "slot", "slot", tint=tint)


def light(m, x, tone, high):
    """One of the two bars on the front edge."""
    (z0, z1), w = L.LIGHTS["z"], L.LIGHTS["wide"] / 2
    part = quads("light", [([(x - w, -high, z0), (x + w, -high, z0), (x + w, -high, z1), (x - w, -high, z1)], (0, -1, 0))], m["chrome"])
    return coloured(part, m["chrome"], PARTS, tone)


def disc(m):
    r, t = L.DISC["diameter"] / 2, L.DISC["thickness"]
    part = lathe("disc", [(0.01, -t / 2), (r, -t / 2), (r, t / 2), (0.0, t / 2)], m["disc"], 56)
    coloured(part, m["disc"], PARTS, "metal")
    label = PARTS.uv("disc", 2 * r, 2 * r)
    paint(part, m["disc"], lambda co: label(r - co.y, r - co.x), lambda c, n, kind: n.z > 0.9)      # upright as it stands
    return smoothed(part, 30.0)


def stood():
    """From lying flat, as it was measured, to standing on its left end: its lid to the left, its front still to the front."""
    return Matrix(((0, 0, -1, 0), (0, 1, 0, 0), (1, 0, 0, HALF), (0, 0, 0, 1)))


# ---- The focused clip ------------------------------------------------------------------------------------------------------

IN, ON, SPUN, OUT, OFF = (8, 46), 52, 60, (208, 248), (238, 262)     # the disc; green, blue, the disc again, the green flashing
HITS = dict(cross=(98, 120, 142, 170), circle=(108, 152, 184), square=(132,), triangle=(162,))


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def disc_at(f):
    """How far out of its seat the disc is, how far it has turned, and its size."""
    (a, b), (c, d) = IN, OUT
    if f < a or f >= d:                                     # in its seat, so the card's fit doesn't count where it waits
        return 0.0, 0.0, HIDDEN
    going, coming = smooth(phase(f, a + 14, b)), smooth(phase(f, c, d - 14))
    size = back_out(phase(f, a, a + 8)) if f < 130 else 1 - ease_in(phase(f, d - 9, d))
    return L.DISC["out"] * (1 - going + coming), 60.0 * (going - coming), max(HIDDEN, min(1.0, size))


def lights_at(f):
    """The lights that are on: red in standby; green while it runs, flashing as it switches off; blue while it has a disc."""
    on = set()
    if ON <= f < OFF[1]:
        if f < OFF[0] or (f - OFF[0]) % 12 < 6:
            on.add("green")
    else:
        on.add("red")
    if SPUN <= f < OUT[0]:
        on.add("blue")
    return on


def timeline(f, normal):
    """Every part's pose. normal: the way out of the controller's face, which its buttons sink along."""
    out, turn, size = disc_at(f)
    t = phase(f, 90, 198)
    k = min(1.0, 5.0 * t, 5.0 * (1 - t)) if 0 < t < 1 else 0.0
    tilt = L.PAD["tilt"]
    wave = lambda turns, amount, shift=0.0: amount * k * math.sin(2 * math.pi * turns * t + shift)  # noqa: E731
    poses = {"disc": Pose(y=-out, pitch=turn, scale=size),
             "left": Pose(pitch=wave(3.0, tilt), roll=wave(2.0, tilt, 1.4)), "right": Pose(pitch=wave(2.0, tilt * 0.8, 1.0), roll=wave(3.0, tilt * 0.8)),
             "dpad": Pose(pitch=wave(2.0, 2.5), roll=wave(3.0, 2.5, 0.8))}
    for name in ("red", "green", "blue"):
        poses[name] = Pose() if name in lights_at(f) else Pose(scale=HIDDEN)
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
    prints = {name: bpy.data.images.load(os.path.join(images, f"ps3_{name}.png")) for name in ("print", "parts")}
    m = materials(L.COLOURS, ROUGHNESS, {name: prints["print" if name in ("gloss", "satin") else "parts"] for name in L.COLOURS})

    lamps = L.LIGHTS
    still = [lid(m), word(m), body(m), seals(m)] + chrome(m) + flap(m) + base(m) + feet(m) + drive(m) + [light(m, lamps[name], "unlit", 0.05) for name in ("disc", "power")]
    seat = Vector((sum(L.SLOT["x"]) / 2, L.on_drive(sum(L.SLOT["b"]) / 2)[0] + L.DISC["diameter"] / 2 + 3.0, L.on_drive(sum(L.SLOT["b"]) / 2)[1]))
    parts = dict(disc=(disc(m), seat))
    for name, x in (("red", lamps["power"]), ("green", lamps["power"]), ("blue", lamps["disc"])):
        parts[name] = (light(m, x, name, 0.12), Vector((0.0, 0.0, 0.0)))
    shade(still + [part for part, _ in parts.values()], [], strength=0.0)
    stand = stood()
    for part in still + [part for part, _ in parts.values()]:
        part.data.transform(stand.to_3x3().to_4x4() if part is parts["disc"][0] else stand)
    parts = {name: (part, stand @ where if name == "disc" else where) for name, (part, where) in parts.items()}
    pad, held, normal = ps3_pad.build(m)
    parts.update(held)
    whole = join(still + [pad], "ps3")
    for name, (part, _) in parts.items():
        part.name = part.data.name = name
    finish("ps3", whole, parts, lambda f: timeline(f, normal), L.LENGTH, yaw, pitch, out, "PlayStation 3", shaded=True)


if __name__ == "__main__":
    main()
