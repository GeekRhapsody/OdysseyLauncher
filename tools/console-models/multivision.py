"""The console theme's Othello Multivision system model (godot/themes/console/models/systems/multivision.glb): Tsukuda Original's Othello
Multivision FG-1000, the SG-1000 made under licence with Othello, its keys and a stick built in.

Built in Blender from the real console's measurements (multivision_layout.py says where they're from). The cream shell is its top (level behind, with
the slot and the grooves, then the slope with the panel let into it), its rounded edges and its walls; the navy base stands under it, higher round
the back. On the panel stand the three plates, and on them the maroon keys and the stick on its skirt. Everything that faces up takes its colour
from one drawing of the console seen from above (multivision_print.py), so that the keys' legends, the gaps round them and the grooves' floors are
smoothed by its mipmaps in the grid.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (waiting in the slot, shrunk to nothing), the flap (hinged at
its back edge), the stick, S-1, S-2 and PAUSE.

The `focused` clip (8 s, looping) plays a game: the cartridge (a made-up game, its label in the manner of Tsukuda's) appears over the slot, turns
once and drops in, pushing the flap down; the stick is swung about and S-1 and S-2, the fire buttons, are pressed, PAUSE twice; then the cartridge
rises out and goes and the flap springs shut. The console has no light.

Three materials (case, smoked, stick) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/multivision_print.py artifacts/made-up-games <images>
    blender --background --python tools/console-models/multivision.py -- <images> godot/themes/console/models/systems/multivision.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multivision_layout as L  # noqa: E402
from amiga import paint, tap  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, spread, wall  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade  # noqa: E402

ROUGHNESS = dict(case=0.5, smoked=0.22, stick=0.8)      # the stick's keeps the launcher's red light from drawing a line down it
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.06                                                   # how far what lies on a face stands out of it
SLOPE = math.atan((L.plate(90.0) - L.plate(30.0)) / 60.0)   # how far the plates lean forwards
LEAN = Matrix.Rotation(SLOPE, 4, "X")
UP = (LEAN.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def printed(obj, mat, name, place, faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def seen_above(obj, mat, faces=lambda c, n, kind: True):
    """The faces take their colour from the drawing of the console seen from above."""
    return printed(obj, mat, "top", lambda co: (co.x, co.y), faces)


def holed(outline, holes, mat, place, lines=()):
    """A sheet over an outline with holes in it: place(u, v) stands it. lines: more edges, where it bends or its baked shade should stay."""
    piece = CutSheet()
    piece.cut([(outline, True)] + [(h, True) for h in holes] + [(line, False) for line in lines], lambda u, v: 0.0)
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    return piece.build("sheet", keep, mat, lambda u, v, h: place(u, v))


# ---- The shell ---------------------------------------------------------------------------------------------------------------------

def groove(k):
    """A groove's two sides."""
    x = L.GROOVE["first"] + k * L.GROOVE["pitch"]
    return x, x + L.GROOVE["wide"]


def edge():
    """Round the shell from the middle of its front to the middle of its back, on the right: the top edge's point, the foot's, the way in, how far
    the edge is rounded."""
    front, back = L.CORNER
    half, foot = (lambda y: L.between(L.HALF, y)), (lambda y: L.between(L.FOOT, y))
    f, s, b = L.SOFT
    out = [((x, 0.0), (x, 0.0), (0.0, 1.0), f) for x in spread(0.0, half(0.0) - front, 42.0)]
    for k in range(1, 6):
        a = math.radians(-90.0 + 18.0 * k)
        c, n = math.cos(a), math.sin(a)
        out.append(((half(0.0) - front + front * c, front + front * n), (foot(0.0) - front + front * c, front + front * n), (-c, -n), f + (s - f) * k / 5))
    stops = (14.0, 40.0, 70.0, L.CREASE - L.BEND, L.CREASE + L.BEND, L.SEAM[1][0], L.SEAM[2][0], 135.0, L.BACK - back)
    out += [((half(y), y), (foot(y), y), (-1.0, 0.0), s) for y in sorted(stops)]
    for k in range(1, 6):
        a = math.radians(18.0 * k)
        c, n = math.cos(a), math.sin(a)
        out.append(((half(L.BACK) - back + back * c, L.BACK - back + back * n), (foot(L.BACK) - back + back * c, L.BACK_FOOT - back + back * n), (-c, -n), s + (b - s) * k / 5))
    return out


def sides(m):
    """The rounded edges and the walls down to the base, each side from the middle of the front to the back's corner."""
    mat, parts = m["case"], []
    middle = Vector((0.0, 80.0, 20.0))
    for way in (-1, 1):
        rings = [[] for _ in range(5)]
        for (x, y), (fx, fy), (ix, iy), r in edge():
            level = lambda d: L.top(y + iy * d)  # noqa: E731
            foot = L.between(L.SEAM, fy)
            high = level(0.0) - r
            points = [(x + ix * r, y + iy * r, level(r)), (x + ix * r * 0.55, y + iy * r * 0.55, level(r * 0.55) - r * 0.11), (x + ix * r * 0.16, y + iy * r * 0.16, level(r * 0.16) - r * 0.45),
                      (x, y, high), (fx, fy, foot)]
            for ring, p in zip(rings, points):
                ring.append((way * p[0], p[1], p[2]))
        parts.append(tint(smoothed(wall("side", rings, mat, lambda p: p - middle), 34.0), mat, "case"))
    return parts


def deck(m):
    """The top, front to back, with its holes: the slot's, the panel's and the grooves', which run out through its back edge."""
    mat, r, g, s, p = m["case"], L.SOFT[2], L.GROOVE, L.SLOT, L.PANEL
    half = [(x + ix * d, y + iy * d) for (x, y), _, (ix, iy), d in edge()]
    back = L.BACK - r
    notches = [q for k in reversed(range(g["count"])) for a, b in (groove(k),) for q in ((b, back), (b, g["front"]), (a, g["front"]), (a, back))]
    outline = half + notches + [(-x, y) for x, y in reversed(half[1:])]
    holes = [rect(-s["x"], s["x"], *s["y"]), recess()]
    lines = [[(-129.0, y), (129.0, y)] for y in (L.CREASE - L.BEND, L.CREASE + L.BEND)]
    lines += [[(-127.5, 14.0), (-p["x"] - 1.0, 14.0)], [(p["x"] + 1.0, 14.0), (127.5, 14.0)], [(-50.0, 112.0), (50.0, 112.0)], [(-120.0, 153.0), (55.0, 153.0)], [(53.0, 108.0), (53.0, 154.0)]]
    parts = [seen_above(smoothed(holed(outline, holes, mat, lambda u, v: (u, v, L.top(v)), lines), 5.0), mat)]
    parts.append(wall("well", [[(x, y, L.top(y)) for x, y in holes[0]], [(x, y, L.top(y) - 9.0) for x, y in holes[0]]], mat, lambda q: Vector((0.0, 133.0, q.z)) - q, closed=True))
    tint(parts[-1], mat, "well")
    deep = [[(x, y, L.top(y) - d) for x, y in holes[0]] for d in (9.0, s["deep"])]
    parts.append(tint(wall("shaft", deep, mat, lambda q: Vector((0.0, 133.0, q.z)) - q, closed=True), mat, "dark"))
    parts.append(flat([(deep[1], (0, 0, 1))], mat, "dark"))
    return parts


def recess():
    """The panel's outline in the slope: square in front, where it has run out, rounded at the crease."""
    p = L.PANEL
    (y0, y1), x, r = p["y"], p["x"], p["r"]
    turn = lambda way, a: (way * (x - r + r * math.cos(a)), y1 - L.BEND - r + r * math.sin(a))  # noqa: E731
    steps = [math.radians(90.0 * k / 5) for k in range(6)]
    return [(-x, y0), (x, y0)] + [turn(1, a) for a in steps] + [turn(-1, a) for a in reversed(steps)]


def panel(m):
    """The panel's floor and its edge, sloped a little, and the three plates standing on it."""
    mat, parts = m["case"], []
    rim = recess()
    foot = [(x * (1.0 - L.PANEL["edge"] / L.PANEL["x"]), y - (L.PANEL["edge"] if y > 60.0 else 0.0)) for x, y in rim]
    parts.append(seen_above(smoothed(wall("rim", [[(x, y, L.top(y)) for x, y in rim], [(x, y, L.panel(y)) for x, y in foot]], mat, (0, 0, 1), closed=True), 30.0), mat))
    outlines = {name: soft(*rect_, L.PLATE["r"], 3) for name, rect_ in L.PLATES.items()}
    lines = [[(-108.0, y), (108.0, y)] for y in (14.0, 24.3)] + [[(x, 7.0), (x, 99.5)] for x in (-108.0, -105.6, 105.9, 108.6)]
    floor = holed(foot, [], mat, lambda u, v: (u, v, L.panel(v)), lines + [line + line[:1] for line in outlines.values()])      # it runs on under the plates
    floor.name = "floor"
    parts.append(seen_above(floor, mat))
    e = L.PLATE["edge"]
    for name, outline in outlines.items():
        face = [tuple(q) for q in inset(outline, e)]
        middle = [tuple(q) for q in inset(outline, e * 0.3)]
        under = [tuple(q) for q in inset(outline, e + 0.5)]   # it runs on a little under the sheets it meets, so that no gap shows
        rings = [[(x, y, L.panel(y) + h) for x, y in line] for line, h in ((outline, -0.3), (middle, L.PLATE["high"] - e * 0.5), (face, L.PLATE["high"]), (under, L.PLATE["high"] - 0.04))]
        centre = Vector((sum(q[0] for q in outline) / len(outline), sum(q[1] for q in outline) / len(outline), 0.0))
        parts.append(seen_above(smoothed(wall("plate_edge", rings, mat, lambda q, c=centre: q - c, closed=True), 50.0), mat))
        if name == "stick":
            parts += dish(m, face)
        else:
            parts.append(seen_above(holed(face, [], mat, lambda u, v: (u, v, L.plate(v))), mat))
    return parts


def round_stick(r, n=36):
    return [(L.STICK_AT[0] + r * math.cos(2 * math.pi * k / n), L.STICK_AT[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def dish(m, face):
    """The stick's plate, dished round it."""
    mat = m["case"]
    at = lambda q, h: (q[0], q[1], L.plate(q[1]) + h)  # noqa: E731
    parts = [seen_above(holed(face, [round_stick(L.DISH[0][0])], mat, lambda u, v: at((u, v), 0.0)), mat)]
    rings = [[at(q, h) for q in round_stick(r)] for r, h in L.DISH[:2]]
    parts.append(seen_above(smoothed(wall("dish", rings, mat, (0, 0, 1), closed=True), 40.0), mat))
    parts.append(seen_above(quads("dish", [(rings[1], (0, 0, 1))], mat), mat))
    return parts


def grooves(m):
    """The twelve grooves: their floors, their sides, and the ends they have in the back's rounded edge."""
    mat, g, r = m["case"], L.GROOVE, L.SOFT[2]
    floor, back = L.DECK - g["deep"], L.BACK - r
    beds, walls = [], []
    for k in range(g["count"]):
        a, b = groove(k)
        end = L.BACK + 0.3
        beds.append(([(a, g["front"], floor), (b, g["front"], floor), (b, end, floor), (a, end, floor)], (0, 0, 1)))
        walls.append(([(a, g["front"], floor), (b, g["front"], floor), (b, g["front"], L.DECK), (a, g["front"], L.DECK)], (0, 1, 0)))
        for x, way in ((a, 1), (b, -1)):
            walls.append(([(x, g["front"], floor), (x, end, floor), (x, L.BACK, L.DECK - r), (x, L.BACK - r * 0.16, L.DECK - r * 0.45), (x, L.BACK - r * 0.55, L.DECK - r * 0.11), (x, back, L.DECK),
                           (x, g["front"], L.DECK)], (way, 0, 0)))
    return [seen_above(quads("bed", beds, mat), mat), seen_above(quads("groove", walls, mat), mat)]


def behind(m):
    """The back: its rounded edge between the grooves, and its wall with the two bays let into it."""
    mat, r, g = m["case"], L.SOFT[2], L.GROOVE
    last = edge()[-1]
    half = last[0][0]                                       # where the corner leaves off
    stops = [-half] + [x for k in range(g["count"]) for x in groove(k)] + [half]
    parts, low = [], L.DECK - g["deep"]
    drop = lambda z: L.BACK + (L.BACK_FOOT - L.BACK) * (L.DECK - r - z) / (L.DECK - r - L.SEAM[-1][1])  # noqa: E731
    for a, b in zip(stops[::2], stops[1::2]):
        lines = [[(x, L.BACK - r * d, L.DECK - r * h) for x in (a, b)] for d, h in ((1.0, 0.0), (0.55, 0.11), (0.16, 0.45), (0.0, 1.0))] + [[(x, drop(low), low) for x in (a, b)]]
        parts.append(tint(smoothed(wall("back", lines, mat, (0, 1, 0.5)), 34.0), mat, "case"))
    seam, foot = L.SEAM[-1][1], last[1][0]
    line = [(-foot, seam)]
    for x0, x1, top in sorted(L.BAYS.values()):
        line += [(x0, seam), (x0, top), (x1, top), (x1, seam)]
    line += [(foot, seam), (half, low), (-half, low)]
    parts.append(tint(holed(line, [], mat, lambda u, v: (u, drop(v), v)), mat, "case"))
    parts[-1].data.flip_normals()
    for name, (x0, x1, top) in L.BAYS.items():
        y = L.BACK_FOOT - L.BAY_DEEP
        sheet = quads("bay", [([(x0, y, L.BOTTOM + 0.5), (x1, y, L.BOTTOM + 0.5), (x1, y, top), (x0, y, top)], (0, 1, 0))], mat)
        parts.append(printed(sheet, mat, name, lambda co: (co.x, co.z)))
        reveal = [([(x0, y, top), (x1, y, top), (x1, drop(top), top), (x0, drop(top), top)], (0, 0, -1))]
        for x, way in ((x0, 1), (x1, -1)):
            reveal.append(([(x, y, seam), (x, L.BACK_FOOT, seam), (x, drop(top), top), (x, y, top)], (way, 0, 0)))
        parts.append(flat(reveal, mat, "case"))
        parts.append(flat([([(x, y, L.BOTTOM + 0.5), (x, L.BACK_FOOT, L.BOTTOM + 0.5), (x, L.BACK_FOOT, seam), (x, y, seam)], (way, 0, 0)) for x, way in ((x0, 1), (x1, -1))], mat, "navy"))
    return parts


def base(m):
    """The navy base: its walls under the shell's, higher round the back, set in at the front; the bays' gaps in its back; its underside and feet."""
    mat, (f, s, b) = m["case"], L.BASE_IN
    parts, middle = [], Vector((0.0, 80.0, 8.0))
    unders = []
    for way in (-1, 1):
        rings = [[], [], [], []]
        for _, (x, y), (ix, iy), _ in edge():
            z = L.between(L.SEAM, y)
            # the way in follows the corner round, so how far it's set in does too
            d = Vector((ix * s, iy * (f if iy > 0 else b)))
            for ring, (t, h) in zip(rings, ((0.08, z), (0.7, L.BOTTOM + 1.3), (1.0, L.BOTTOM + 0.5), (1.7, L.BOTTOM))):
                ring.append((way * (x + d.x * t), y + d.y * t, h))
        parts.append(tint(smoothed(wall("base", rings, mat, lambda p: p - middle), 34.0), mat, "navy"))
        unders.append([(x, y) for x, y, _ in rings[3]])
    under = unders[1] + list(reversed(unders[0][1:]))
    parts.append(flat([([(x, y, L.BOTTOM) for x, y in under], (0, 0, -1))], mat, "under"))
    last = edge()[-1][1][0]
    stops = [-last] + [x for x0, x1, _ in sorted(L.BAYS.values()) for x in (x0, x1)] + [last]
    seam = L.SEAM[-1][1]
    for x0, x1 in zip(stops[::2], stops[1::2]):
        lines = [[(x, L.BACK_FOOT - b * t, h) for x in (x0, x1)] for t, h in ((0.08, seam), (0.7, L.BOTTOM + 1.3), (1.0, L.BOTTOM + 0.5), (1.7, L.BOTTOM))]
        parts.append(tint(smoothed(wall("base", lines, mat, (0, 1, 0)), 34.0), mat, "navy"))
    for x0, x1, _ in L.BAYS.values():
        y = L.BACK_FOOT - L.BAY_DEEP
        parts.append(flat([([(x0, y, L.BOTTOM + 0.5), (x1, y, L.BOTTOM + 0.5), (x1, L.BACK_FOOT - b, L.BOTTOM + 0.5), (x0, L.BACK_FOOT - b, L.BOTTOM + 0.5)], (0, 0, 1))], mat, "navy"))
    for x in (-105.0, 105.0):
        for y in (27.0, 131.0):
            foot = lathe("foot", [(0.0, 0.0), (4.8, 0.0), (5.4, 0.6), (5.4, L.BOTTOM + 0.1)], mat, 16)
            foot.data.transform(Matrix.Translation((x, y, 0.0)))
            parts.append(tint(smoothed(foot, 40.0), mat, "foot"))
    return parts


def sockets(m):
    """The port in the left side; the power switch's rocker and the aerial's socket in the back's bays."""
    mat = m["case"]
    y0, y1, z0, z1 = L.VIEWS["port"]
    out = lambda y: -L.between(L.FOOT, y) - 0.25  # noqa: E731
    plug = quads("port", [([(out(y), y, z) for y, z in ((y0 + 1.3, z0), (y1 - 1.3, z0), (y1, z1 - 1.0), (y1 - 1.0, z1), (y0 + 1.0, z1), (y0, z1 - 1.0))], (-1, 0, 0))], mat)
    parts = [printed(plug, mat, "port", lambda co: (co.y, co.z))]
    y = L.BACK_FOOT - L.BAY_DEEP
    rocker = [(63.4, y + 1.2), (73.0, y + 1.6), (82.0, y + 3.6)]
    faces = [([(a[0], a[1], 10.6), (b[0], b[1], 10.6), (b[0], b[1], 15.8), (a[0], a[1], 15.8)], (0, 1, 0)) for a, b in zip(rocker, rocker[1:])]
    faces += [([(63.4, y, z), *[(*p, z) for p in rocker], (82.0, y, z)], (0, 0, way)) for z, way in ((10.6, -1), (15.8, 1))]
    faces += [([(p[0], y, 10.6), (*p, 10.6), (*p, 15.8), (p[0], y, 15.8)], (way, 0, 0)) for p, way in ((rocker[0], -1), (rocker[2], 1))]
    parts.append(flat(faces, mat, "cart"))
    jack = tint(smoothed(lathe("jack", [(4.2, 0.0), (4.2, 5.0), (3.5, 5.0), (3.2, 1.0), (0.0, 1.0)], mat, 20), 30.0), mat, "metal")
    jack.data.transform(Matrix.Translation((-82.0, y, 13.1)) @ Matrix.Rotation(math.radians(-90.0), 4, "X"))
    return parts + [jack]


# ---- What stands in it -------------------------------------------------------------------------------------------------------------

MOVING = {"S-1": "s1", "S-2": "s2", "PAUSE": "pause"}


def key(m, x0, x1, y0, y1):
    """A key standing out of its plate, drawn in a little to its top; its origin at its foot's middle."""
    mat, k = m["case"], L.KEY
    at = Vector(((x0 + x1) / 2, (y0 + y1) / 2, L.plate((y0 + y1) / 2)))
    rings = []
    for d, h in ((0.0, -2.6), (0.0, 0.0), (k["draft"] * 0.6, k["high"] - 0.45), (k["draft"] + 0.25, k["high"])):
        outline = soft(x0 + k["gap"] + d, x1 - k["gap"] - d, y0 + k["gap"] + d, y1 - k["gap"] - d, 0.9, 2)
        rings.append([(x, y, L.plate(y) + h) for x, y in outline])
    sides_ = tint(wall("key", rings, mat, lambda p: Vector((p.x - at.x, p.y - at.y, 0.3)), closed=True), mat, "key_side")
    top = seen_above(quads("key", [(rings[-1], (0, 0, 1))], mat), mat)
    part = join([smoothed(sides_, 50.0), top], "key")
    part.data.transform(Matrix.Translation(-at))
    return part, at


def keys(m):
    fixed, moving = [], {}
    for legend, *place in L.KEYS:
        part, at = key(m, *place)
        if legend in MOVING:
            moving[MOVING[legend]] = (part, at)
        else:
            part.data.transform(Matrix.Translation(at))
            fixed.append(part)
    return fixed, moving


def stick(m):
    """The stick and the skirt round its foot, one moulding, square to its plate."""
    part = tint(smoothed(lathe("stick", list(L.STICK), m["stick"], 32), 40.0), m["stick"], "stick")
    part.data.transform(LEAN)
    return part, Vector((*L.STICK_AT, L.plate(L.STICK_AT[1])))


def flap(m):
    """The smoked flap, its origin on its hinge, under its back edge: sunk a little there, its front lip proud of the case."""
    mat, f = m["smoked"], L.FLAP
    x, (y0, y1) = f["x"], f["y"]
    rise, t = f["front"] - f["back"], f["thick"]
    long = y1 - y0
    lid = [(y, z + t) for y, z in ((0.0, 0.0), (-long + 1.0, rise * (1.0 - 1.0 / long)), (-long + 1.0, rise + f["lip"]), (-long, rise + f["lip"]), (-long, rise - t), (0.0, -t))]
    faces = []
    for a, b in zip(lid, lid[1:] + lid[:1]):
        way = (0, b[1] - a[1], a[0] - b[0])
        faces.append(([(-x, *a), (x, *a), (x, *b), (-x, *b)], way))
    for side in (-1, 1):
        faces.append(([(side * x, *p) for p in lid], (side, 0, 0)))
    part = quads("flap", faces, mat)
    printed(part, mat, "flap", lambda co: (co.x, co.y + long))
    return part, Vector((0.0, y1, L.DECK + f["back"] - t))


def cartridge(m):
    """The cartridge, standing, its foot's middle at its origin: its label on its front and over the fold at its top."""
    mat, (w, t, h), (lw, lh), fold = m["case"], L.CART["size"], L.CART["label"], L.CART["fold"]
    body = quads("cartridge", [([(-w / 2, y, z) for y, z in profile(t, h)], (-1, 0, 0)), ([(w / 2, y, z) for y, z in profile(t, h)], (1, 0, 0))]
                 + [([(-w / 2, *a), (w / 2, *a), (w / 2, *b), (-w / 2, *b)], (0, b[1] - a[1], a[0] - b[0])) for a, b in zip(profile(t, h), profile(t, h)[1:] + profile(t, h)[:1])], mat)
    tint(body, mat, "cart")
    ribs = [box("rib", *sorted((way * (w / 2 - 0.5), way * (w / 2 + 0.5))), 2.0 - t / 2, t / 2 - 2.0, h - 15.0 - 5.0 * k, h - 12.6 - 5.0 * k, mat) for way in (-1, 1) for k in range(9)]
    tint(join(ribs, "rib"), mat, "cart")
    z1 = h - 2.6
    front = quads("front", [([(x, -t / 2 - ON, z) for x, z in rect(-lw / 2, lw / 2, z1 - lh, z1)], (0, -1, 0))], mat)
    printed(front, mat, "cart", lambda co: (co.x, co.z - z1 + lh))
    line = [(-t / 2 - ON, z1, 0.0), (1.8 - t / 2, h + ON, 3.2), (fold - 2.0 - t / 2, h + ON, fold)]
    over = wall("fold", [[(x, y, z) for x in (-lw / 2, lw / 2)] for y, z, _ in line], mat, (0, -0.3, 1))
    printed(over, mat, "cart_top", lambda co: (co.x, next(s for y, z, s in line if abs(co.y - y) < 0.01)))
    return join([body, ribs[0], front, over], "cartridge"), Vector((0.0, L.CART["y"], L.DECK - L.CART["sunk"]))


def profile(t, h):
    """The cartridge from its side, its top edges sloped off."""
    return [(-t / 2, 0.0), (t / 2, 0.0), (t / 2, h - 2.6), (t / 2 - 1.8, h), (1.8 - t / 2, h), (-t / 2, h - 2.6)]


# ---- The light in it ---------------------------------------------------------------------------------------------------------------

# The least of its evened light (multivision_layout.evened) on what's a pixel or two wide in the grid, by the part's name.
THIN = dict(bed=0.95, groove=0.92, rim=0.86, plate_edge=0.94, floor=0.92, dish=0.9, base=1.5, bay=1.3)
# How much of the launcher's warm light each dark tone shows (multivision_layout.cast).
DARK = dict(navy=0.5, under=0.3, stick=0.9, gap=0.4, dark=0.4, cart=0.45, foot=0.4)


def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (multivision_layout.lit) over its shade."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        least = THIN.get(obj.name.split(".")[0], 0.0)
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            for i in p.loop_indices:
                v = max(least * L.evened(normals[i]), layer.data[i].color[0] * L.lit(normals[i]))
                layer.data[i].color = (*(min(1.0, v) * k for k in L.cast(normals[i], DARK["cart"] if obj.name == "cartridge" else DARK.get(tone, 0.0))), 1.0)


# ---- The focused clip --------------------------------------------------------------------------------------------------------------

RISE = L.CART["sunk"] + 6.0                                 # how far over its seat the cartridge appears: wholly above the top


def down(d):
    """A key pressed d into its plate."""
    return Pose(x=-UP.x * d, y=-UP.y * d, z=-UP.z * d)


def timeline(f):
    if f < 6 or f >= 222:
        cart = Pose(scale=HIDDEN)
    elif f < 16:
        cart = Pose(z=RISE, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 15)))
    elif f < 32:
        cart = Pose(z=RISE + 6.0 * math.sin(math.pi * phase(f, 16, 32)), spin=360.0 * smooth(phase(f, 16, 32)))
    elif f < 44:
        cart = Pose(z=RISE * (1 - ease_in(phase(f, 32, 44))))
    elif f < 198:
        cart = Pose()
    elif f < 212:
        cart = Pose(z=RISE * ease_out(phase(f, 198, 212)))
    else:
        cart = Pose(z=RISE, scale=max(HIDDEN, 1 - ease_in(phase(f, 212, 222))))
    t = phase(f, 60, 170)
    lean = 6.5 * math.sin(math.pi * t)
    return {"cartridge": cart, "flap": Pose(pitch=opened(f)),
            "stick": Pose(pitch=lean * math.sin(2 * math.pi * 4 * t), roll=lean * math.sin(2 * math.pi * 3 * t + 0.8)),
            "s1": down(1.8 * max(tap(f, f0) for f0 in (70, 92, 118, 146))), "s2": down(1.8 * max(tap(f, f0) for f0 in (82, 104, 132, 160))),
            "pause": down(1.8 * max(tap(f, 176), tap(f, 186)))}


def opened(f):
    """The flap's angle: down just ahead of the cartridge's foot, springing shut once it has left."""
    return L.FLAP["open"] * smooth(phase(f, 33, 37)) * (1 - ease_in(phase(f, 208, 212)))


# ---- Main --------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "multivision_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    fixed, moving = keys(m)
    everything = sides(m) + deck(m) + panel(m) + grooves(m) + behind(m) + base(m) + sockets(m) + fixed
    parts = {"cartridge": cartridge(m), "flap": flap(m), "stick": stick(m), **moving}
    for part, where in parts.values():
        part.location = where
    resting = [spec[0] for name, spec in parts.items() if name != "cartridge"]
    blockers = [part for part in everything + resting if not part.name.startswith("port")]      # it lies on the side: it would shade it
    shade(everything + resting, blockers, reach=24.0, strength=0.6, rays=56, ground=0.0)
    shade([parts["cartridge"][0]], [], strength=0.0)
    lit(everything + resting + [parts["cartridge"][0]])
    finish("multivision", join(everything, "multivision"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "Othello Multivision", shaded=True)


if __name__ == "__main__":
    main()
