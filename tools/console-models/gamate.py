"""The console theme's Gamate system model (godot/themes/console/models/systems/gamate.glb): Bit Corporation's dark grey Gamate of 1990,
standing up, a made-up game on its LCD.

Built in Blender from gamate_layout.py's measurements, whose docstring says how they were taken. The grips are one outline carried round an
edge from their face to the walls and round another to the back, where they stand out behind the middle; the screen's section is a second,
standing out of the face and over the top, with the black glass and the LCD's well let into it. Behind it the card's bay is open at the top
and the back. The D-pad is a dished disc with a cross on it. The printing is one texture (gamate_print.py): the joint, the speaker's holes, the
sockets, wheels and doors too, which would break into dashes in the grid if they were cut. The light the plastic holds is baked into its
vertex colours, as the Supervision's.

The LCD is the `video` material: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/gamate.mp4, drawn by gamate_video.py), starting it again each time the clip loops (A6 Card videos). It has no
light of its own, and the console has no lamp.

A node tree (card.finish()): the root (the turn to a three-quarter view, then the model spec's fit) holding the set; the set holding the D-pad,
A, B, START, the ON/OFF knob and the game card.

The `focused` clip (10 s, looping): the card shows its label before the face, goes up over the top, turning round, and
drops into the back; the knob slides to ON; the console's
start-up; START; the game is played on the D-pad, A and B; the knob slides back and the card comes out.

Four materials (case, gloss, key, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/gamate_print.py artifacts/made-up-games artifacts/gamate
    blender -b --factory-startup --python tools/console-models/gamate.py -- artifacts/gamate godot/themes/console/models/systems/gamate.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamate_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from ds_lite import tap  # noqa: E402
from handheld import circle, stadium  # noqa: E402
from mega_drive_cartridge import bevel, box, join, new_object  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import Sheet, inside, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402
from supervision import neutral  # noqa: E402
from supervision_layout import plastic  # noqa: E402

ROUGHNESS = dict(case=0.58, gloss=0.35, key=0.45, video=0.5)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
TURN = (Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")).to_3x3()
HOVER, FRONT = 92.0, (-50.0, 58.0)              # how far over its seat the card drops from, and where it shows its label: before the face, y and z


def view_uv(name, across, up):
    """UVs for a face printed with the region `name`: across(co) and up(co) in the millimetres of its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = PRINT.uv(name, x1 - x0, y1 - y0)
    return lambda co: uv(across(co) - x0, y1 - up(co))


FACE = view_uv("face", lambda co: co.x, lambda co: co.z)
REAR = view_uv("back", lambda co: -co.x, lambda co: co.z)
TOP = view_uv("top", lambda co: co.x, lambda co: co.y)


def every(c, n, kind):
    return True


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def flat(name, points, mat, uv, way):
    part = quads(name, [(points, (0, way, 0))], mat)
    paint(part, mat, uv, every)
    return part


# ---- The grips -------------------------------------------------------------------------------------------------------------------

def over_bay(a, b):
    """Whether a stretch of the outline is the bay's, which is open there."""
    return a[1] > 80.0 and max(abs(a[0]), abs(b[0])) <= L.BAY["x"] + 0.01


def walls(outline, mat):
    """The walls round the grips, unrolled into their region."""
    s, whole = L.perimeter(outline)
    uv = PRINT.uv("wall", whole, L.WALL_Y[1] - L.WALL_Y[0])
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new("UVMap")
    rings = [([bm.verts.new((x, y, z)) for x, z in (inset(outline, d) if d else outline)], y) for d, y in ((0.0, L.FRONT[1]), (0.0, L.JOINT), L.BACK[:2])]
    for (a, ya), (b, yb) in zip(rings, rings[1:]):
        for i, p in enumerate(outline):
            j = (i + 1) % len(outline)
            if over_bay(p, outline[j]):
                continue
            end = s[i] + math.dist(p, outline[j])
            face = bm.faces.new([a[i], b[i], b[j], a[j]])
            for loop, (k, y) in zip(face.loops, ((s[i], ya), (s[i], yb), (end, yb), (end, ya))):
                loop[layer].uv = uv(k, y - L.WALL_Y[0])
    return new_object("walls", bm, mat)


def grips(m):
    outline = L.grips()
    place = lambda d, y: [(x, L.back_y(p[0], y), z) for p, (x, z) in zip(outline, inset(outline, d) if d > 1e-6 else outline)]  # noqa: E731
    kept = lambda r, i: not over_bay(outline[i], outline[(i + 1) % len(outline)])  # noqa: E731
    rim = L.FRONT[0] + 0.6                                                        # a flat rim, so the edge's shading stops there
    edge = strip("edge", [place(d, y) for d, y in L.edge()] + [place(rim, 0.0)], m["case"], closed=True, keep=kept)
    paint(edge, m["case"], FACE, every)
    end = L.BACK[2] + 0.8
    rear = strip("rear", [place(end, L.DEPTH)] + [place(d, y) for d, y in L.back_edge()[::-1]], m["case"], closed=True, keep=kept)
    paint(rear, m["case"], REAR, every)
    parts = [smoothed(p, 40.0) for p in (edge, walls(outline, m["case"]), rear)]
    return parts + face(m, inset(outline, rim)) + back(m, place(end, L.DEPTH))


def face(m, flat_outline):
    """The grips' flat, with the D-pad's dish and SELECT's and START's let into it."""
    d, (long, wide), (key_long, key_wide), turn = L.DPAD, L.PILLS["well"], L.PILLS["size"], L.PILLS["slant"]
    sheet = Sheet()
    dish = circle(*d["at"], d["well"], 40)
    hollows = [stadium(*L.PILLS[name], long, wide, turn) for name in ("select", "start")]
    for line in [flat_outline, dish] + hollows:
        sheet.line(line, lambda x, z: 0.0, closed=True)
    open_ = lambda x, z: inside(flat_outline, x, z) and not any(inside(h, x, z) for h in [dish] + hollows)  # noqa: E731
    parts = [sheet.build("face", open_, m["case"], place=lambda x, z, y: (x, y, z))]
    paint(parts[0], m["case"], FACE, every)
    rows = [[(x, y, z) for x, z in circle(*d["at"], r, 40)] for r, y in ((d["well"] - 1.7, 3.0), (d["wall"], 1.5), (d["well"] - 0.5, 0.3), (d["well"], 0.0))]
    slopes = [[(x, y, z) for x, z in stadium(0.0, 0.0, long + (key_long + 0.7 - long) * t, wide + (key_wide + 0.7 - wide) * t, turn)] for t, y in ((1.0, 2.2), (1.0, 0.75), (0.5, 0.5), (0.0, 0.0))]
    for name, rings in [("dish", rows)] + [("hollow", [[(x + L.PILLS[k][0], y, z + L.PILLS[k][1]) for x, y, z in ring] for ring in slopes]) for k in ("select", "start")]:
        part = strip(name, rings[::-1], m["case"], closed=True)                   # from the rim down: seen from inside
        paint(part, m["case"], FACE, every)
        smoothed(part, 50.0)
        floor = quads("floor", [(rings[0], (0, -1, 0))], m["case"])
        parts += [part, tint(floor, m["case"], "dark")]
    return parts


def back(m, ring):
    """The flat of the back: the grips', the slopes down from them, and the middle's up to the bay's foot."""
    half = len(L.HALF)
    a, b = next(i for i, p in enumerate(L.HALF) if p[0] == L.STEP[0]), next(i for i, p in enumerate(L.HALF) if p[0] == L.STEP[1])
    d, c = (max(i for i, p in enumerate(L.HALF) if p[0] == x) for x in L.STEP)
    right = ring[:half]
    parts = []
    for way in (1, -1):
        side = [(way * x, y, z) for x, y, z in right]
        parts.append(flat("back", side[b:c + 1], m["case"], REAR, 1))
        slope = quads("slope", [([side[a], side[b], side[c], side[d]], (-way, 1, 0))], m["case"])
        paint(slope, m["case"], REAR, every)
        parts += [slope, leg(m, way, at_height(right[a], right[d], L.BAY["z"]), right[d], right[d + 1])]
    low, foot = at_height(right[a], right[d], L.BAY["z"]), right[:a + 1]
    y = L.MID_DEPTH
    middle = [(-x, y, z) for x, _, z in foot[:0:-1]] + [(x, y, z) for x, _, z in foot] + [(low, y, L.BAY["z"]), (-low, y, L.BAY["z"])]
    return parts + [flat("back", middle, m["case"], REAR, 1)]


def at_height(p, q, z):
    return p[0] + (q[0] - p[0]) * (z - p[2]) / (q[2] - p[2])


# ---- The screen's section, and the bay behind it --------------------------------------------------------------------------------

def leg(m, way, low, corner, beside):
    """What stands beside the bay, from the joint to the back: its rows run from its outer side over the top and down the bay's wall. low,
    corner and beside: where its end meets the back: the slope at the bay's foot and at the top, and the top's edge by the bay."""
    x0, z0, rows, n = L.BAY["x"], L.BAY["z"], [], 4
    end_x = L.LEGS[-1][1]
    side_z = corner[2] + (beside[2] - corner[2]) * (end_x - corner[0]) / (beside[0] - corner[0])
    for y, out, top in L.LEGS[::-1]:
        r = 3.6
        crown = [(out - r + r * math.cos(math.pi / 2 * k / n), top - r + r * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
        path = [(out, side_z)] + crown + [(x0, top), (x0, z0)]
        rows.append([(way * x, y, z) for x, z in (path if way > 0 else path[::-1])])
    side = strip("leg", rows, m["case"])
    paint(side, m["case"], REAR, every)
    paint(side, m["case"], TOP, lambda c, n, kind: n.z > 0.75)
    end = [(x, z) for x, _, z in rows[0]]
    end = end if way > 0 else end[::-1]
    return join([smoothed(side, 40.0), flat("leg_end", [(x, L.MID_DEPTH, z) for x, z in end + [(way * low, z0), (way * corner[0], corner[2])]], m["case"], REAR, 1)], "leg")


def bay(m):
    x, foot, floor, roof = (L.BAY[k] for k in ("x", "z", "y", "roof"))
    back_, deep, (_, _, top), (_, _, rim) = L.MID_DEPTH, foot - 3.0, L.LEGS[1], L.LEGS[0]
    plate = flat("bay", [(-x, floor, deep), (x, floor, deep), (x, floor, top), (-x, floor, top)], m["case"], REAR, 1)
    lip = quads("lip", [([(-x, L.JOINT, rim), (x, L.JOINT, rim), (x, floor, top), (-x, floor, top)], (0, 0, 1))], m["case"])
    paint(lip, m["case"], TOP, every)
    shelf = tint(quads("shelf", [([(-x, roof, foot), (x, roof, foot), (x, back_, foot), (-x, back_, foot)], (0, 0, 1))], m["case"]), m["case"], "case")
    slot = [([(-x, floor, deep), (x, floor, deep), (x, roof, deep), (-x, roof, deep)], (0, 0, 1)), ([(-x, roof, deep), (x, roof, deep), (x, roof, foot), (-x, roof, foot)], (0, -1, 0))]
    slot += [([(way * x, floor, deep), (way * x, roof, deep), (way * x, roof, foot), (way * x, floor, foot)], (-way, 0, 0)) for way in (1, -1)]
    return [plate, lip, shelf, tint(quads("slot", slot, m["case"]), m["case"], "dark")]


def section(m):
    rows = [[(x, y, z) for x, z in L.section(half, top, low, sag, r)] for y, half, top, low, sag, r in L.SECTION]
    side = strip("section", rows, m["case"], closed=True)
    paint(side, m["case"], FACE, every)
    paint(side, m["case"], TOP, lambda c, n, kind: n.z > 0.75)
    y, edge, glass = -L.PROUD, [(x, z) for x, _, z in rows[-1]], L.lens()
    (x0, x1), (z0, z1), down = L.WINDOW["x"], L.WINDOW["z"], L.WINDOW["down"]
    window = [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]
    sheet = Sheet()
    for line in (edge, glass, window):
        sheet.line(line, lambda a, b: 0.0, closed=True)
    front = sheet.build("front", lambda a, b: inside(edge, a, b) and not inside(window, a, b), m["case"], place=lambda a, b, h: (a, y + h, b))
    paint(front, m["case"], FACE, every)
    paint(front, m["gloss"], FACE, lambda c, n, kind: inside(glass, c.x, c.z))
    well = [([(a, y, b), (c, y, d), (c, y + down, d), (a, y + down, b)], (-(a + c) / 2, 0, L.LENS["low"] + 38.0 - (b + d) / 2)) for (a, b), (c, d) in zip(window, window[1:] + window[:1])]
    sides = tint(quads("well", well, m["gloss"]), m["gloss"], "well")
    pane = quads("pane", [([(x0, y + down, z0), (x1, y + down, z0), (x1, y + down, z1), (x0, y + down, z1)], (0, -1, 0))], m["video"])
    paint(pane, m["video"], lambda co: ((co.x - x0) / (x1 - x0), (co.z - z0) / (z1 - z0)), every)
    return [smoothed(side, 40.0), front, sides, pane]


# ---- The keys --------------------------------------------------------------------------------------------------------------------

def cross_outline(arm, end, r, n=3):
    """The D-pad's cross: each arm's end square with round corners."""
    one = [(end - r + r * math.cos(a), way * (arm - r) + r * math.sin(a)) for way, a0 in ((-1, -math.pi / 2), (1, 0.0)) for a in (a0 + math.pi / 2 * i / n for i in range(n + 1))]
    return [(x * c - z * k, x * k + z * c) for c, k in ((1, 0), (0, 1), (-1, 0), (0, -1)) for x, z in one + [(arm, arm)]]


def dished(name, outline, up, step, drop, m):
    """A key's top: a sheet over its outline at up(x, z), and its side, its edge rounded, down to y = drop."""
    top, sheet = inset(outline, 0.45), Sheet()
    sheet.line(top, lambda x, z: -up(x, z), closed=True)
    sheet.fill(lambda x, z: inside(top, x, z), lambda x, z: -up(x, z), step, 0.5)
    face_ = sheet.build(name, lambda x, z: inside(top, x, z), m["key"], place=lambda x, z, y: (x, y, z))
    rows = [[(x, drop, z) for x, z in outline], [(x, 0.45 - up(x, z), z) for x, z in outline], [(x, 0.13 - up(x, z), z) for x, z in inset(outline, 0.13)], [(x, -up(x, z), z) for x, z in top]]
    return join([face_, strip("side", rows, m["key"], closed=True)], name)


def dpad(m):
    d, (x, z) = L.DPAD, L.DPAD["at"]
    r = d["r"]
    disc = dished("disc", circle(0.0, 0.0, r, 40), lambda a, b: 0.2, 3.0, 3.2, m)
    cross = dished("cross", cross_outline(d["arm"], d["end"], 1.3), lambda a, b: 0.75 + 1.35 * (a * a + b * b) / (r * r), 2.2, 0.2, m)
    part = join([disc, cross], "dpad")
    uv = view_uv("face", lambda co: co.x + x, lambda co: co.z + z)
    paint(part, m["key"], uv, every)
    return smoothed(part, 40.0)


def button(m):
    r, up, n = L.AB["r"], L.AB["up"], 28
    rows = [(r, 1.5), (r, -up + 0.75), (r - 0.18, -up + 0.4), (r - 0.65, -up + 0.15), (r * 0.5, -up)]
    part = solid("button", [[(q * math.cos(2 * math.pi * k / n), y, q * math.sin(2 * math.pi * k / n)) for k in range(n)] for q, y in rows], m["key"])
    return smoothed(tint(part, m["key"], "yellow"), 50.0)


def pill(m):
    (long, wide), up, turn = L.PILLS["size"], L.PILLS["up"], L.PILLS["slant"]
    part = solid("pill", [[(x, y, z) for x, z in stadium(0.0, 0.0, long - c, wide - c, turn)] for c, y in ((0.0, 2.2), (0.0, -up + 0.9), (0.35, -up + 0.35), (1.3, -up))], m["key"])
    return smoothed(tint(part, m["key"], "orange"), 50.0)


def knob(m):
    """The ON/OFF knob, its foot at its origin: ribbed, standing 1.6 mm out of the top."""
    (x0, x1), (y0, y1) = L.SWITCH["knob"], L.SWITCH["y"]
    half, deep = (x1 - x0) / 2, (y1 - y0) / 2 - 0.5
    part = box("knob", -half, half, -deep, deep, -1.5, 1.6, m["key"])
    bevel(part, 0.5, segments=2)
    return smoothed(tint(part, m["key"], "knob"), 40.0)


def card(m):
    """The game card, its foot's middle at its origin, its label on its back (+y)."""
    w, h, t = L.CARD["size"]
    outline = rounded(0.0, h / 2, w, h, L.CARD["r"], 3)
    part = solid("card", [[(x, y, z) for x, z in (inset(outline, d) if d else outline)] for d, y in ((0.35, 0.0), (0.0, 0.35), (0.0, t - 0.35), (0.35, t))], m["case"])
    tint(part, m["case"], "card")
    paint(part, m["case"], view_uv("label", lambda co: -co.x, lambda co: co.z), lambda c, n, kind: n.y > 0.9)
    paint(part, m["case"], view_uv("notes", lambda co: co.x, lambda co: co.z), lambda c, n, kind: n.y < -0.9)
    return smoothed(part, 35.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

def card_pose(f):
    (y, z), (rise, back_) = FRONT, L.TURNS
    if f < L.APPEARS or f >= L.GONE:
        return Pose(scale=HIDDEN)
    if f < rise:
        return Pose(y=y, z=z + 1.5 * math.sin(math.pi * phase(f, L.APPEARS + 8, rise)), spin=180.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, L.APPEARS, L.APPEARS + 8)))
    if f < L.DROPS:                                                               # up, turning round, then back over the top
        up = smooth(phase(f, rise, back_ + 2))
        return Pose(y=y * (1 - smooth(phase(f, back_, L.DROPS))), z=z + (HOVER - z) * up, spin=180.0 + 180.0 * smooth(phase(f, rise, L.DROPS - 2)))
    if f < L.SEATED:
        return Pose(z=HOVER * (1 - ease_in(phase(f, L.DROPS, L.SEATED))), spin=360.0)
    return Pose(z=HOVER * ease_out(phase(f, L.RISES, L.GONE - 4)), spin=360.0, scale=max(HIDDEN, 1 - ease_in(phase(f, L.GONE - 6, L.GONE))))


def timeline(f):
    pressed = [(tap(f, f0, 6), x, z) for f0, x, z in L.STEPS]
    across, up = (sum(p[0] * p[axis] for p in pressed) for axis in (1, 2))
    on = smooth(phase(f, L.SLIDES, L.ON - 1)) * (1 - smooth(phase(f, L.CUT, L.OFF)))
    poses = {"button_" + name: Pose(y=1.1 * max(tap(f, f0) for f0 in presses)) for name, presses in L.SHOTS.items()}
    return dict(poses, dpad=Pose(roll=4.5 * across, pitch=-4.5 * up), start=Pose(y=1.0 * tap(f, L.START)), knob=Pose(x=L.SWITCH["travel"] * on), card=card_pose(f))


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def shaded(fixed, game):
    """The shade and the light, baked where everything stands at rest; the card on its own, lit for both its sides."""
    shade(fixed, fixed, reach=20.0, strength=0.6, rays=64)
    shade([game], [game], reach=12.0, strength=0.6, rays=48)
    lit(fixed, plastic, TURN, L.LEVEL)
    lit([game], lambda n: 0.5 + 0.5 * max(plastic(n), plastic((-n[0], -n[1], n[2]))), TURN)
    game.name = "cartridge"                                                       # as neutral() knows a part that turns round
    neutral(((fixed + [game], TURN),))
    evened(next(o for o in fixed if o.name == "section"))


def evened(section_):
    """Lightens the section's narrow slopes down to the grips' face: about a pixel wide in the grid, they broke into dashes there."""
    mesh = section_.data
    layer = mesh.color_attributes["Shade"]
    for loop, item in zip(mesh.loops, layer.data):
        if -L.PROUD < mesh.vertices[loop.vertex_index].co.y < 4.0:
            much = max(1.0, L.SLOPES / max(item.color[:3]))
            item.color = (*(c * much for c in item.color[:3]), 1.0)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"gamate_{name}.png")) for name in ("print", "still"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(case=printed, gloss=printed, key=printed, video=still))

    select = pill(m)
    select.data.transform(Matrix.Translation((L.PILLS["select"][0], 0.0, L.PILLS["select"][1])))
    base = grips(m) + section(m) + bay(m) + [select]
    at = lambda p: Vector((p[0], 0.0, p[1]))  # noqa: E731
    switch = Vector((sum(L.SWITCH["knob"]) / 2, sum(L.SWITCH["y"]) / 2, 90.5))
    parts = {"dpad": (dpad(m), at(L.DPAD["at"])), "button_a": (button(m), at(L.AB["a"])), "button_b": (button(m), at(L.AB["b"])), "start": (pill(m), at(L.PILLS["start"])),
             "knob": (knob(m), switch)}
    for part, place in parts.values():
        part.location = place
    game = card(m)
    shaded(base + [part for part, _ in parts.values()], game)
    parts["card"] = (game, Vector((0.0, L.SEAT["y"], L.SEAT["z"])))
    for name, (part, _) in parts.items():
        part.name = part.data.name = name
    finish("gamate", join(base, "gamate"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Gamate", shaded=True)


if __name__ == "__main__":
    main()
