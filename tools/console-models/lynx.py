"""The console theme's Atari Lynx system model (godot/themes/console/models/systems/atarilynx.glb): a Lynx II, standing up.

Built in Blender from the real one's measurements (lynx_layout.py: six photographs' cameras solved together). The case is
one curve swept along the grips' arcs: the bowed face, the fine crease, the roll round to the seam and the handles behind
the ends, closed by the top and bottom walls. Between the grips stands the black panel, a little proud of them, folded
over the top and bottom edges. In it the window: a rim, a clear pane over a pit, and the LCD at its foot. The D-pad and the
two pairs of A and B stand in wells cut to their shapes, dished, their corners sloping away; the six keys are in theirs;
the speaker's grooves are cut into the right grip. The bottom edge is the battery door with its ridges, the top edge has
the wheels and the sockets, and the back its hump with ATARI, the game card's recess and slot, the clips, the labels and
the handles' rubber strips.

A node tree (card.finish()): the root holding the console, which turns over; the console holding the game card (waiting in
its slot, shrunk to nothing), ON, OFF, PAUSE and OPTION 2, the top pair's A, the bottom pair's A and B, and the D-pad.

The `focused` clip (11 s, looping; its timing is lynx_layout.py's, which the video follows) plays a game and uses the
Lynx's own trick: the card hovers over the console, its label to the viewer, and drops in behind (the label faces the
front, as the real one's does); ON, the power light and the title; A, and the race; PAUSE with OPTION 2 (FLIP) turns the
picture over and the console hops round after it, so it is played with the D-pad at the right, on the other A; FLIP again,
and it hops back. Then OFF, and the card rises out and goes.

Four materials (case, gloss, video, glass) and four textures, within the system model budget. Run from the repo root:

    python tools/console-models/lynx_print.py artifacts/made-up-games artifacts/lynx
    python tools/console-models/lynx_video.py artifacts/made-up-games godot/themes/console/videos/atarilynx.mp4
    blender -b --factory-startup --python tools/console-models/lynx.py -- artifacts/lynx godot/themes/console/models/systems/atarilynx.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handheld as H  # noqa: E402
import lynx_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import join, new_object  # noqa: E402
from nes_kit import CutSheet  # noqa: E402
from relief import Sheet, distance, inside, lathe, shade  # noqa: E402
from saturn import inset  # noqa: E402

TILT_YAW, TILT_PITCH = 24.0, 16.0              # degrees: its left end towards the viewer, then seen a little from above
ROUGHNESS = dict(case=0.55, gloss=0.3, video=0.35, glass=0.12)
CASE = Atlas(L.ATLAS, L.CASE_REGIONS, L.CASE_SWATCHES)
PANEL = Atlas(L.ATLAS, L.REGIONS, L.PANEL_SWATCHES)
PANEL_UV = H.face_uv(PANEL, "panel", L.PANEL_SPAN)
UPRIGHT = Matrix.Rotation(math.radians(90.0), 4, "X")      # a plan (x, z, height) stood up: its heights towards the viewer
BEHIND = Matrix.Rotation(math.pi, 4, "Z") @ UPRIGHT        # and turned round: a plan (-x, z, height) seen from behind
STEPS = [k / 13 for k in range(-13, 14)]       # up a grip: from its bottom wall to its top one
FOLDING = [math.radians(a) for a in (0, 18, 36, 54, 72, 90)]
ROUNDING = [math.radians(a) for a in (0, 30, 60, 90)]
HOVER = 62.0                                   # how far over its seat the card appears: its foot just clear of the top

everywhere = lambda c, n, kind: True  # noqa: E731


# ---- Pieces ------------------------------------------------------------------------------------------------------------

def segments(points, closed=False):
    return list(zip(points, points[1:] + points[:1] if closed else points[1:]))


def skin(rows, mat, out, closed=False):
    """A surface through rows of points, facing the way out(centre) points."""
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in row] for row in rows]
    count = len(rows[0])
    for a, b in zip(verts, verts[1:]):
        for i in range(count if closed else count - 1):
            j = (i + 1) % count
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.normal_update()
    if sum(f.normal.dot(Vector(out(f.calc_center_median()))) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return new_object("skin", bm, mat)


def welded(objs, name, gap=0.004):
    """Parts joined into one, the points where they meet merged."""
    part = join(objs, name)
    bm = bmesh.new()
    bm.from_mesh(part.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=gap)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
    bm.to_mesh(part.data)
    bm.free()
    return part


def stood(obj, turn=UPRIGHT):
    obj.data.transform(turn)
    return obj


def tone(obj, mat, name):
    return coloured(obj, mat, PANEL if name in L.PANEL_SWATCHES else CASE, name)


def on(points, depth, more=0.0):
    """A plan's points as 3D ones: on a surface (depth a function of (x, z)) or at a depth."""
    return [(x, (depth(x, z) if callable(depth) else depth) + more, z) for x, z in points]


def hole(outline, surface, floor, mat, colour):
    """A well: its wall from the surface down to its floor, and the floor. floor: a depth or a function of (x, z)."""
    middle = Vector([sum(p[i] for p in outline) / len(outline) for i in (0, 1)])
    wall = skin([on(outline, surface), on(outline, floor)], mat, lambda c: (middle.x - c.x, 0.0, middle.y - c.z), closed=True)
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new(p) for p in on(outline, floor)])
    bm.normal_update()
    if face.normal.y > 0:
        face.normal_flip()
    return tone(join([wall, new_object("floor", bm, mat)], "hole"), mat, colour)


def turned(points, x, z, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(x + a * c - b * s, z + a * s + b * c) for a, b in points]


def rounded_box(w, h, r, n=3):
    out, x, y = [], w / 2 - r, h / 2 - r
    for cx, cy, start in ((x, -y, -90), (x, y, 0), (-x, y, 90), (-x, -y, 180)):
        turns = [math.radians(start + 90 * k / n) for k in range(n + 1)]
        out += [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in turns]
    return out


def cross(half, arm, r, inner, n=3):
    """A plus sign's outline, anticlockwise: its ends' corners rounded by r, its inner ones by inner."""
    out = []
    for quarter in range(4):
        a = math.radians(90 * quarter)
        points = []
        for k in range(n + 1):
            t = math.radians(-90 + 90 * k / n)
            points.append((half - r + r * math.cos(t), -arm + r + r * math.sin(t)))
        for k in range(n + 1):
            t = math.radians(90 * k / n)
            points.append((half - r + r * math.cos(t), arm - r + r * math.sin(t)))
        for k in range(n + 1):
            t = math.radians(-90 - 90 * k / n)
            points.append((arm + inner + inner * math.cos(t), arm + inner + inner * math.sin(t)))
        out += [(x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)) for x, z in points]
    return [p for p, q in zip(out, out[1:] + out[:1]) if math.dist(p, q) > 0.1]


# ---- The grips -----------------------------------------------------------------------------------------------------------

def edge_z(x, y):
    """Where a face at depth y meets the walls' rounded edge."""
    return L.wall(x, y) - L.between(L.ROUND, y)


def swept(at, y, q, back):
    """A point of a curve swept along a grip's arc (x at z = 0, depth), q of the way from the middle to the wall."""
    z = q * edge_z(100.0, y)
    return at - (L.back_arc(z) if back else L.arc(z)), y, z


def roll(t, s, q):
    """A point of the ends' roll: t of the way out from the crease to the end, s of the way back to the seam."""
    y = L.grip_depth(L.CREASE, 0.0)
    y += (L.SEAM - y) * s
    z = q * edge_z(100.0, y)
    inner, outer = L.CREASE - L.arc(z), L.END - L.back_arc(z)
    return inner + (outer - inner) * t, y, z


def round_the_end(q):
    """The grip's section from the crease, over the end, to the back's flat, q of the way up it."""
    line = [roll(t, s, q) for t, s in L.ROLL[:-1]]
    line += [roll(0.997, (L.SEAM - 0.45 - 9.2) / (L.SEAM - 9.2), q)]
    line += [swept(L.END - 0.02, L.SEAM + 0.45, q, True)]
    return line + [swept(v, y, q, True) for v, y in L.HANDLE[1:]]


SEAM_AT = len(L.ROLL) - 1                      # the place in that section where the seam starts


def front_edge():
    """The face's edge along the top wall, from the panel to the crease: (x, y, z)."""
    out = []
    for x in (54.8, 58.0, 62.0, 66.8, 71.0, 76.0, 81.0, 86.0, 91.0):
        z = 52.0
        for _ in range(20):
            z = edge_z(x, L.grip_depth(x, z))
        out.append((x, L.grip_depth(x, z), z))
    return out


def back_rim():
    """The back's edge along the top wall, from the handle's valley to the middle."""
    return [(x, L.FLAT, L.back_edge(x)) for x in (70.0, 66.8, 62.0, 58.0, 54.8)]


def closing(s, up, m):
    """A grip's top (up 1) or bottom wall and its rounded edge: the wall follows its section's outline, inset."""
    line = front_edge() + round_the_end(1.0) + back_rim()
    rows, count = [], len(line)
    for a in ROUNDING:
        row = []
        for i, (x, y, z) in enumerate(line):
            (x0, y0, _), (x1, y1, _) = line[max(0, i - 1)], line[min(count - 1, i + 1)]
            n = math.hypot(x1 - x0, y1 - y0)
            nx, ny = (y1 - y0) / n, -(x1 - x0) / n            # outwards: the section runs from the front round the end
            r = L.between(L.ROUND, y)
            d = r * (1 - math.cos(a))
            row.append((x - nx * d, y - ny * d, z + r * math.sin(a)))
        rows.append(row)
    outer = [(x, y) for x, y, _ in rows[-1]]
    sheet = CutSheet()
    keep = lambda x, y: inside(outer, x, y)  # noqa: E731
    start = max(outer[0][0], outer[-1][0]) + 0.05
    seam = [[(start, y), (outer[len(front_edge()) + SEAM_AT][0] - 0.5, y)] for y in (L.SEAM - 0.45, L.SEAM + 0.45)]
    ledge = [[(x, y + d) for x, y in L.LEDGE] for d in (-0.35, 0.35)]
    height = lambda x, y: L.wall(x, y)  # noqa: E731
    sheet.line(outer, [z for _, _, z in rows[-1]], closed=True)
    for line_ in ledge + seam:
        sheet.line([p for p in line_ if keep(*p)], height)
    sheet.fill(keep, height, 7.0)
    wall = sheet.build("wall", keep, m["case"], place=lambda x, y, z: (s * x, y, up * z), flip=s * up > 0)
    face_up(wall, (0.0, 0.0, up))
    edge = skin([[(s * x, y, up * z) for x, y, z in row] for row in rows], m["case"], lambda c: (0.0, c.y - 25.0, up * 20.0))
    for part in (edge, wall):
        tone(part, m["case"], "case")
        paint(part, m["case"], CASE.swatch("gap"), lambda c, n, kind: abs(c.y - L.SEAM) < 0.44)
    paint(wall, m["case"], CASE.swatch("ledge"), lambda c, n, kind: on_ledge(abs(c.x), c.y))
    return [edge, wall]


def cheek(line, hub, way, mat):
    """The side of an open edge: a dark fan from a line of points to hub, so that nothing shows through at the corners."""
    return tone(skin([line, [hub] * len(line)], mat, lambda c: (way, 0.0, 0.0)), mat, "gap")


def on_ledge(x, y):
    return distance(segments(L.LEDGE), x, y) < 0.34 and x < 95.0


def face_up(obj, way):
    """Turns a part's faces over if they look away from way."""
    if sum(p.normal.dot(Vector(way)) * p.area for p in obj.data.polygons) < 0:
        obj.data.flip_normals()
    return obj


def groove_outline(x, half):
    w = L.GROOVE["width"] / 2
    zs = [half * (2 * k / 14 - 1) for k in range(15)]
    side = lambda d: [(math.copysign(abs(x) - L.GROOVE["arc"] * z * z, x) + d, z) for z in zs]  # noqa: E731
    left, right = side(-w), side(w)
    foot = ((left[0][0] + right[0][0]) / 2, left[0][1] - w * 0.8)
    head = ((left[-1][0] + right[-1][0]) / 2, left[-1][1] + w * 0.8)
    return right + [head] + left[::-1] + [foot]


def buttons_at():
    """A and B of both pairs: {name: (x, z, turn)}."""
    out = {}
    for letter in "ab":
        x, z = L.AB[letter]
        out[letter + "_top"], out[letter + "_bottom"] = (x, z, L.AB["turn"]), (x, -z, -L.AB["turn"])
    return out


def grip_face(s, wells, grooves, m):
    """A grip's face, from the panel to the crease, with the holes for its wells and its grooves."""
    edge = front_edge()
    foot = edge[0][2]
    boundary = [(L.EDGE + 0.3 - L.arc(z), z) for z in (foot * k / 11 for k in range(-10, 11))]
    crease = [roll(0.0, 0.0, q) for q in STEPS]
    region = [(x, -z) for x, _, z in edge] + [(x, z) for x, _, z in crease] + [(x, z) for x, _, z in edge[::-1]]
    region = [(s * x, z) for x, z in region + boundary[::-1]]
    holes = [outline for outline, _ in wells] + [outline for _, outline in grooves]
    keep = lambda x, z: inside(region, x, z) and not any(inside(h, x, z) for h in holes)  # noqa: E731
    up = lambda x, z: -L.grip_depth(x, z)  # noqa: E731
    sheet = CutSheet()
    sheet.line(region, up, closed=True)
    for outline in holes:
        sheet.line(outline, up, closed=True)
    sheet.fill(keep, up, 4.2)
    return tone(stood(sheet.build("face", keep, m["case"])), m["case"], "case")


def grip(s, m):
    """One grip (s 1: the right): its face with its wells and grooves, its end and handle, its two walls."""
    if s > 0:
        wells = [(turned(rounded_box(*L.AB["size"], L.AB["r"]), x, z, turn), L.AB["deep"]) for x, z, turn in buttons_at().values()]
    else:
        d = L.DPAD
        wells = [(turned(cross(d["half"], d["arm"], d["r"], d["inner"]), *d["at"], 0.0), d["deep"])]
    grooves = [(g, groove_outline(g[0], g[1])) for g in L.GROOVES if g[0] * s > 0]
    face = grip_face(s, wells, grooves, m)
    rows = [[(s * x, y, z) for x, y, z in round_the_end(q)] for q in STEPS]
    end = tone(skin(rows, m["case"], lambda c: (s, c.y - 25.0, 0.0)), m["case"], "case")
    paint(end, m["case"], CASE.swatch("gap"), lambda c, n, kind: abs(c.y - L.SEAM) < 0.44)
    parts = [smoothed(welded([face, end] + closing(s, 1, m) + closing(s, -1, m), "grip"), 34.0), rubber(s, m)]
    x, y, z = front_edge()[0]
    for up in (-1, 1):
        line = [(y, z - 6.0), (y, z), (y + 0.8, z + 1.9), (y + 2.7, z + 2.7), (14.0, z + 3.2)]
        parts.append(cheek([(s * x, a, up * b) for a, b in line], (s * x, 14.0, up * (z - 6.0)), -s, m["case"]))
    for outline, deep in wells:
        parts.append(hole(outline, L.grip_depth, lambda a, b, d=deep: L.grip_depth(a, b) + d, m["case"], "dark"))
    for (x, _, holes), outline in grooves:
        parts.append(hole(outline, L.grip_depth, lambda a, b: L.grip_depth(a, b) + L.GROOVE["deep"], m["case"], "groove"))
        if holes:
            parts.append(speaker(x, *holes, m))
    return parts


def speaker(x, reach, pitch, m):
    """The holes in one of the speaker's grooves: dark dashes on its floor."""
    w, arc_ = L.GROOVE["width"] / 2 - 0.05, L.GROOVE["arc"]
    count = 6
    long = pitch * 0.56
    bm = bmesh.new()
    for k in range(count):
        middle = -reach + long / 2 + (2 * reach - long) * k / (count - 1)
        ends = []
        for z in (middle - long / 2, middle + long / 2):
            at = x - arc_ * z * z
            y = L.grip_depth(at, z) + L.GROOVE["deep"] - 0.05
            ends.append(((at - w, y, z), (at + w, y, z)))
        (a, b), (d, c) = ends
        bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])
    return tone(new_object("speaker", bm, m["case"]), m["case"], "dark")


def rubber(s, m):
    """The rubber strip on a handle: a pad with dents for the fingers, following the handle's curve."""
    r = L.RUBBER
    v0, v1 = r["v"]
    vs = [v0, v0 + 0.5] + [v0 + (v1 - v0) * k / 7 for k in range(1, 7)] + [v1 - 0.5, v1]
    z0, z1 = r["z"]
    zs = [z0, z0 + 0.7] + [z0 + (z1 - z0) * k / 26 for k in range(1, 26)] + [z1 - 0.7, z1]
    points = L.HANDLE[::-1]
    rows = []
    for j, z in enumerate(zs):
        row = []
        for i, v in enumerate(vs):
            rim = i in (0, len(vs) - 1) or j in (0, len(zs) - 1)
            across = math.sin(math.pi * (v - v0) / (v1 - v0))
            dent = 0.7 * across * (0.5 - 0.5 * math.cos(2 * math.pi * r["bumps"] * (z - z0) / (z1 - z0)))
            high = -0.5 if rim else r["high"] - dent + 0.25
            y = L.between(points, v)
            lean = (L.between(points, v + 0.3) - L.between(points, v - 0.3)) / 0.6
            n = math.hypot(1.0, lean)
            row.append((s * (v - lean / n * high - L.back_arc(z)), y + high / n, z))
        rows.append(row)
    return smoothed(tone(skin(rows, m["gloss"], lambda c: (0.0, 1.0, 0.0)), m["gloss"], "rubber"), 50.0)


# ---- The middle ----------------------------------------------------------------------------------------------------------

def key_well(name):
    x, z, turn = L.KEYS[name]
    return turned(rounded_box(*L.KEY["well"], L.KEY["r"]), x, z, turn)


def panel_edge():
    """The panel's face's edge along the top: (x, y, z), left to right."""
    z = L.wall(0.0, 0.0) + 0.1 - L.FOLD
    half = L.EDGE - L.arc(z)
    return [(half * k / 9, L.panel_depth(half * k / 9, z), z) for k in range(-9, 10)]


def panel_face(wells, m):
    """The panel's face round the window, the keys' wells and the power light, and its folds over the edges."""
    edge = panel_edge()
    top = edge[0][2]
    side = [(L.EDGE - L.arc(z), z) for z in (top * k / 12 for k in range(-11, 12))]
    region = [(x, -z) for x, _, z in edge] + side + [(x, z) for x, _, z in edge[::-1]] + [(-x, z) for x, z in side[::-1]]
    x, z, r = L.LAMP
    holes = [L.window(), H.circle(x, z, r, 14)] + wells
    keep = lambda a, b: inside(region, a, b) and not any(inside(h, a, b) for h in holes)  # noqa: E731
    up = lambda a, b: -L.panel_depth(a, b)  # noqa: E731
    sheet = Sheet()
    sheet.line(region, up, closed=True)
    for outline in holes:
        sheet.line(outline, up, closed=True)
    sheet.fill(keep, up, 4.5)
    pieces, cheeks = [stood(sheet.build("panel", keep, m["gloss"]))], []
    for s in (-1, 1):
        rows = [folded(edge, s, a) for a in FOLDING]
        for d in (0.35, -0.6):
            rows.append([(q[0], L.STRIP, s * (L.wall(p[0], L.STRIP) + d)) for p, q in zip(edge, rows[len(FOLDING) - 1])])
        pieces.append(skin(rows, m["gloss"], lambda c, s=s: (0.0, -0.3, s)))
        for i in (0, -1):
            hub = (rows[0][i][0], L.STRIP, rows[0][i][2])
            cheeks.append(cheek([row[i] for row in rows], hub, 1 if i else -1, m["case"]))
    whole = smoothed(welded(pieces, "panel"), 34.0)
    paint(whole, m["gloss"], PANEL.swatch("gloss"), everywhere)
    paint(whole, m["gloss"], PANEL_UV, lambda c, n, kind: abs(c.z) < 50.0 and n.y < -0.3)
    return [whole] + cheeks


def folded(edge, s, a):
    """The panel's edge (s 1: the top one) turned a of the way over its fold; its ends keep to the grips' arcs."""
    row = []
    for x, y, z in edge:
        up = z + L.FOLD * math.sin(a)
        row.append((x * (L.EDGE - L.arc(up)) / (L.EDGE - L.arc(z)), y + L.FOLD * (1 - math.cos(a)), s * up))
    return row


def panel_gap(s, m):
    """The groove between the panel and a grip, on behind the panel's folds."""
    top = panel_edge()[0][2]
    inner = [(s * (L.EDGE - L.arc(z)), z) for z in (top * k / 12 for k in range(-12, 13))]
    outer = [(s * (L.EDGE + 0.3 - L.arc(z)), z) for z in (49.4 * k / 12 for k in range(-12, 13))]
    floor = [on([(x + d, z) for x, z in outer], 2.3) for d in (-s, s)]
    return [tone(skin([on(inner, L.panel_depth), on(inner, 2.4)], m["gloss"], lambda c: (s, 0.0, 0.0)), m["gloss"], "gloss"),
            tone(skin(floor, m["case"], lambda c: (0.0, -1.0, 0.0)), m["case"], "gap"),
            tone(skin([on(outer, 2.4), on(outer, L.grip_depth)], m["case"], lambda c: (-s, 0.0, 0.0)), m["case"], "gap")]


def panel(m):
    """The black panel: its face and folds, the keys' wells, ON's frame, the gaps beside it; and the power light."""
    wells = [key_well(name) for name in L.KEYS]
    parts = panel_face(wells, m) + panel_gap(-1, m) + panel_gap(1, m) + [collar(m)]
    parts += [hole(w, L.panel_depth, lambda a, b: L.panel_depth(a, b) + L.KEY["deep"], m["gloss"], "well") for w in wells]
    x, z, r = L.LAMP
    lamp = stood(lathe("lamp", [(r, -0.4), (r, 0.1), (r * 0.8, 0.45), (r * 0.4, 0.62), (0.0, 0.66)], m["video"], 14))
    lamp.data.transform(Matrix.Translation((x, L.panel_depth(x, z), z)))
    u, v, _ = L.LAMP_PX
    paint(lamp, m["video"], lambda co: (u / L.SCREEN_PX[0], 1 - v / L.SCREEN_PX[1]), everywhere)
    return parts, smoothed(lamp, 60.0)


def collar(m):
    """The raised frame round ON."""
    x, z, turn = L.KEYS["on"]
    w, h = L.KEY["well"]
    rows = []
    for grow, high in ((0.0, 0.0), (0.05, 0.75), (0.3, 0.9), (L.COLLAR - 0.3, 0.9), (L.COLLAR, 0.6), (L.COLLAR, -0.2)):
        ring = turned(rounded_box(w + 2 * grow, h + 2 * grow, L.KEY["r"] + grow), x, z, turn)
        rows.append(on(ring, L.panel_depth, -high))
    part = skin(rows, m["gloss"], lambda c: (0.0, -1.0, 0.0), closed=True)
    return smoothed(tone(part, m["gloss"], "gloss"), 40.0)


def window(m):
    """The window: its rim standing proud of the panel, the pit under it and the LCD; and the clear pane over them."""
    r = L.RIM
    deep = r["out"] + r["flat"]
    rows = [on(L.window(d), L.panel_depth, -h) for d, h in
            ((0.0, 0.0), (0.12, 0.45), (0.45, 0.8), (0.9, 0.96), (r["out"], r["rise"]), (deep, r["rise"]), (deep + 0.25, r["rise"] - 0.2))]
    rows.append(on(L.window(deep + 0.45), L.PIT))
    rim = skin(rows, m["gloss"], lambda c: (0.0, -1.0, 0.0), closed=True)
    w, h = L.LCD
    corners = lambda g: [(w + g, -h - g), (w + g, h + g), (-w - g, h + g), (-w - g, -h - g)]  # noqa: E731
    floor, outer, inner = Sheet(), L.window(deep + 0.45), corners(1.9)
    floor.line(outer, lambda x, z: -L.PIT, closed=True)
    floor.line(inner, lambda x, z: -L.PIT, closed=True)
    pit = stood(floor.build("pit", lambda x, z: inside(outer, x, z) and not inside(inner, x, z), m["case"]))
    bevel = skin([on(inner, L.PIT), on(corners(0.0), L.LCD_AT)], m["case"], lambda c: (0.0, -1.0, 0.0), closed=True)
    rim = smoothed(tone(rim, m["gloss"], "gloss"), 35.0)
    lcd = skin([on(corners(0.0)[:2], L.LCD_AT), on(corners(0.0)[:1:-1], L.LCD_AT)], m["video"], lambda c: (0.0, -1.0, 0.0))
    pw, ph = L.SCREEN_PX
    wide, tall = L.LCD_PX[0] * 4 / pw, L.LCD_PX[1] * 4 / ph
    paint(lcd, m["video"], lambda co: ((co.x + w) / (2 * w) * wide, 1 - (h - co.z) / (2 * h) * tall), everywhere)
    edge = L.window(deep + 0.2)
    pane = Sheet()
    glass = lambda x, z: r["rise"] - r["pane"] - L.panel_depth(x, z)  # noqa: E731
    pane.line(edge, glass, closed=True)
    pane.fill(lambda x, z: inside(edge, x, z), glass, 9.0)
    pane = stood(pane.build("pane", lambda x, z: inside(edge, x, z), m["glass"]))
    paint(pane, m["glass"], lambda co: (0.5 + co.x / 96.0, 0.5 + co.z / 72.0), everywhere)
    return [rim, tone(join([pit, bevel], "pit"), m["case"], "bezel")], lcd, smoothed(pane, 60.0)


def middle_wall(x0, x1, back, up, m):
    """A stretch of the top (up 1) or bottom edge's middle, from the black panel to the back's edge, or to the recess."""
    front = L.STRIP + 0.3
    line = [(L.STRIP, L.wall(0.0, L.STRIP) - 0.6)]
    line += [(y, L.wall(0.0, y)) for y in (front, 13.0, L.SEAM, 36.0) if y < back - 0.5]
    if back == L.FLAT:                                     # its rounded edge into the back
        z, r = L.back_edge(0.0), L.between(L.ROUND, back)
        line += [(back - r * (1 - math.cos(a)), z + r * math.sin(a)) for a in ROUNDING[::-1]]
    else:
        line.append((back, L.wall(0.0, back)))
    rows = [[(x, y, up * z) for x in (x0, x1)] for y, z in line]
    return tone(skin(rows, m["case"], lambda c: (0.0, c.y - 25.0, up * 20.0)), m["case"], "case")


def middle_gap(s, up, m):
    """What shows in the gap between the middle and a grip: a dark strip behind it, round from the front to the back."""
    line = [(2.4, 46.0)] + [(y, L.wall(54.0, y) - 0.7) for y in (2.4, 10.0, L.SEAM, 35.0, 42.0)]
    line += [(L.FLAT - 0.3, L.back_edge(54.0) + 0.6), (L.FLAT - 0.3, 43.0)]
    rows = [[(s * x, y, up * z) for x in (53.0, 57.5)] for y, z in line]
    return tone(skin(rows, m["case"], lambda c: (0.0, 0.0, up)), m["case"], "gap")


def middle_walls(m):
    """The middle of the top and bottom edges, with their ridges; the sockets and the wheels in the top one."""
    half, slot, end = L.MIDDLE + 0.35, L.SLOT["half"], L.RIDGES["half"]
    parts = [middle_wall(-half, half, L.FLAT, -1, m), middle_wall(-half, -slot, L.FLAT, 1, m),
             middle_wall(-slot, slot, L.SLOT["floor"], 1, m), middle_wall(slot, half, L.FLAT, 1, m)]
    parts += [middle_gap(s, up, m) for s in (-1, 1) for up in (-1, 1)]
    parts += [ridge(-end, end, y, -1, m) for y in L.RIDGES["bottom"]]
    for y in L.RIDGES["top"]:
        spans = [(-end, end)] if y < 36 else [(-end, -slot - 0.6), (slot + 0.6, end)]
        parts += [ridge(x0, x1, y, 1, m) for x0, x1 in spans]
    for x, y, d, up in ((L.DOOR[2] + 0.1, L.DOOR[0], 0.15, -1), (half, L.SEAM, 0.2, 1)):     # the door's edge, the seam
        line = flat_on_wall([(-x, y - d), (x, y - d), (x, y + d), (-x, y + d)], up, 0.04, m)
        parts.append(tone(line, m["case"], "gap"))
    return parts + sockets(m)


def flat_on_wall(corners, up, proud, m):
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y, up * (L.wall(0.0, y) + proud))) for x, y in corners])
    bm.normal_update()
    if face.normal.z * up < 0:
        face.normal_flip()
    return new_object("flat", bm, m["case"])


def ridge(x0, x1, y, up, m):
    """One of the ridges along the edges: half round, its ends flat."""
    w, h = L.RIDGES["size"]
    section = [(y + w / 2 * math.cos(math.radians(a)), h * math.sin(math.radians(a))) for a in (-8, 35, 90, 145, 188)]
    ends = [[(x, a, up * (L.wall(0.0, a) + b)) for a, b in section] for x in (x0, x1)]
    body = skin(ends, m["case"], lambda c: (0.0, 0.0, up))
    bm = bmesh.new()
    for x, row in zip((-1, 1), ends):
        face = bm.faces.new([bm.verts.new(p) for p in row])
        face.normal_update()
        if face.normal.x * x < 0:
            face.normal_flip()
    return smoothed(tone(join([body, new_object("ends", bm, m["case"])], "ridge"), m["case"], "raised"), 60.0)


def sockets(m):
    """The top edge's: the wheels in their slots, the sockets, and the words moulded under them."""
    mat, parts = m["case"], []
    y0, y1 = L.WHEEL_Y
    for x, half in L.WHEELS:
        slot = flat_on_wall([(x - half, y0), (x + half, y0), (x + half, y1), (x - half, y1)], 1, 0.06, m)
        parts.append(tone(slot, mat, "dark"))
        rows, n, wide = [], 40, half - 0.9                 # the wheel's rim, toothed, bulging out of its slot
        for y in (y0 + 0.5, y1 - 0.2):
            across = [wide * (2 * k / n - 1) for k in range(n + 1)]
            rows.append([(x + u, y, L.wall(0.0, y) + 0.08 + 0.55 * (1 - (u / wide) ** 2) - 0.25 * (k // 2 % 2))
                         for k, u in enumerate(across)])
        rim = skin(rows, mat, lambda c: (0.0, 0.0, 1.0))
        side = skin([rows[0], [(p[0], p[1], p[2] - 0.9) for p in rows[0]]], mat, lambda c: (0.0, -1.0, 0.0))
        back = skin([rows[1], [(p[0], p[1], p[2] - 0.9) for p in rows[1]]], mat, lambda c: (0.0, 1.0, 0.0))
        parts.append(tone(join([rim, side, back], "wheel"), mat, "groove"))
    for x, y, r, metal in L.SOCKETS:
        z = L.wall(0.0, L.SEAM)
        ring = lambda q, h: [(a, b, z + h) for a, b in H.circle(x, y, q, 20)]  # noqa: E731
        up = lambda c: (0.0, 0.0, 1.0)  # noqa: E731
        parts.append(tone(skin([ring(r, 0.05), ring(0.01, 0.05)], mat, up, closed=True), mat, "dark"))
        if metal:
            rows = [ring(r - d, h) for d, h in ((0.55, 0.05), (0.6, 0.5), (1.35, 0.5), (1.45, 0.05))]
            parts.append(tone(skin(rows, mat, up, closed=True), mat, "metal"))
    x0, x1, y0, y1 = L.TOP_SPAN
    y1 = 33.9
    words = flat_on_wall([(x0, y0 + 1.4), (x1, y0 + 1.4), (x1, y1), (x0, y1)], 1, 0.05, m)
    uv = CASE.uv("top", x1 - x0, L.TOP_SPAN[3] - y0)
    paint(words, mat, lambda co: uv(x1 - co.x, co.y - y0), everywhere)       # read from above, the front at its top
    words.name = "plain"
    return parts + [words]


# ---- The back -------------------------------------------------------------------------------------------------------------

def back_sheet(holes, m):
    """The back's face between the handles: its flat and the hump, round the card's recess and the holes."""
    valley = [swept(L.VALLEY, L.HANDLE[-1][1], q, True) for q in STEPS]
    half, foot = L.SLOT["half"], L.SLOT["foot"]
    top = [(x, z) for x, _, z in back_rim()] + [(x, L.back_edge(x)) for x in (L.MIDDLE, 47.0, 40.0, half)]
    right = [(x, z) for x, _, z in valley]
    region = right + top + [(half, foot), (-half, foot)] + [(-x, z) for x, z in top[::-1]]
    region += [(-x, z) for x, z in right[::-1]] + [(-x, -z) for x, z in top] + [(x, -z) for x, z in top[::-1]]
    keep = lambda x, z: inside(region, -x, z) and not any(inside(h, -x, z) for h in holes)  # noqa: E731
    up = lambda x, z: L.back_depth(-x, z)  # noqa: E731
    sheet = CutSheet()
    lines = [(outline, True) for outline in [region] + holes] + [(line, False) for line in hump_lines()]
    sheet.cut([([(-x, z) for x, z in line], closed) for line, closed in lines], up)
    sheet.fill(keep, up, 7.0)
    return smoothed(tone(stood(sheet.build("back", keep, m["case"]), BEHIND), m["case"], "case"), 25.0)


def hump_lines():
    """The hump's creases: down its sides, and across its ends as they slope to the back's edge."""
    h, out = L.HUMP, []
    for s in (-1, 1):
        out += [[(s * x, -L.hump_end(x)), (s * x, L.hump_end(x))] for x in (h["flat"], h["foot"])]
        for way, inner in ((-1, 0.0), (1, L.SLOT["half"] + 0.4)):
            for step in (0.0, 0.33, 0.67):
                out.append([(s * x, way * (L.hump_end(x) + (L.back_edge(x) - L.hump_end(x)) * step))
                            for x in (inner, h["flat"], 47.0, L.MIDDLE, h["foot"])])
    return out


def clip(s, outline, m):
    """A hole for a belt clip: its floor sloping in from the back's flat, and the dark slit at its foot."""
    c = L.CLIP

    def slope(x, z):
        t = (abs(x) - c["inner"]) / (c["outer"] - c["inner"])
        top = L.back_depth(s * c["inner"], z)
        return top - 7.0 * (1 - t) - (top - L.FLAT) * t
    bm = bmesh.new()
    slit = [(0.4, -29.5), (3.6, -30.0), (3.6, -15.0), (0.4, -14.0)]
    quad = bm.faces.new([bm.verts.new((s * (c["inner"] + d), slope(c["inner"] + d, z) + 0.06, z)) for d, z in slit])
    quad.normal_update()
    if quad.normal.y < 0:
        quad.normal_flip()
    return [back_hole(outline, slope, m["case"], "case"), tone(new_object("slit", bm, m["case"]), m["case"], "dark")]


def back(m):
    """The back between the handles: the hump, the recess the game card drops into, the clips' holes, the labels."""
    c, b, mat = L.CLIP, L.LABEL, m["case"]
    corners = [(c["inner"], c["inside"][1]), (c["outer"], c["tip"][1]), (c["outer"], c["tip"][0]), (c["inner"], c["inside"][0])]
    (x0, x1), (z0, z1) = b["x"], b["z"]
    clips = {s: [(s * x, z) for x, z in corners] for s in (-1, 1)}
    labels = {s: [(s * x, z) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))] for s in (-1, 1)}
    parts = [back_sheet([*clips.values(), *labels.values()], m)]
    for s, name in ((-1, "serial"), (1, "label")):
        parts += clip(s, clips[s], m)
        part = back_hole(labels[s], lambda x, z: L.FLAT - b["deep"], mat, "case")
        span = (*sorted((s * x0, s * x1)), z0, z1)
        paint(part, mat, H.back_uv(CASE, name, span), lambda c_, n, kind: n.y > 0.9)
        part.name = "plain"
        parts.append(part)
    return parts + recess(m) + badge(m)


def back_hole(outline, floor, mat, colour):
    middle = Vector([sum(p[i] for p in outline) / len(outline) for i in (0, 1)])
    wall = skin([on(outline, L.back_depth), on(outline, floor)], mat, lambda c: (middle.x - c.x, 0.0, middle.y - c.z), closed=True)
    bm = bmesh.new()
    corners = [bm.verts.new(p) for p in on(outline, floor)]
    for a, b, c in ((0, 1, 2), (0, 2, 3)):
        face = bm.faces.new([corners[k] for k in (a, b, c)])
        face.normal_update()
        if face.normal.y < 0:
            face.normal_flip()
    return tone(join([wall, new_object("floor", bm, mat)], "back_hole"), mat, colour)


def recess(m):
    """The game card's recess, open at the top, and the slot at its foot."""
    mat = m["case"]
    half, foot, floor = L.SLOT["half"], L.SLOT["foot"], L.SLOT["floor"]
    head, deep, under = L.wall(0.0, floor), L.CARD["seat"][2] - 1.0, L.HUMP["depth"] - 2.2
    top, r = edge_z(half, L.FLAT), L.between(L.ROUND, L.FLAT)
    zs = [foot, 25.0, 40.0, 45.0, 46.5, top]
    parts = [skin([[(-half, floor, z), (half, floor, z)] for z in (foot, head)], mat, lambda c: (0.0, 1.0, 0.0))]
    for s in (-1, 1):
        rows = [[(s * half, L.back_depth(half, z), z), (s * half, floor, z)] for z in zs]
        rows += [[(s * half, L.FLAT - r, top + r), (s * half, floor, head)]]
        parts.append(skin(rows, mat, lambda c, s=s: (-s, 0.0, 0.0)))
    parts.append(skin([[(-half, y, foot), (half, y, foot)] for y in (L.HUMP["depth"], under)], mat, lambda c: (0.0, 0.0, 1.0)))
    for part in parts:
        tone(part, mat, "case")
    dark = [skin([[(-half, floor, z), (half, floor, z)] for z in (deep, foot)], mat, lambda c: (0.0, 1.0, 0.0)),
            skin([[(-half, under, z), (half, under, z)] for z in (deep, foot)], mat, lambda c: (0.0, -1.0, 0.0)),
            skin([[(-half, y, deep), (half, y, deep)] for y in (floor, under)], mat, lambda c: (0.0, 0.0, 1.0))]
    dark += [skin([[(s * half, y, z) for y in (floor, under)] for z in (deep, foot)], mat, lambda c, s=s: (-s, 0.0, 0.0)) for s in (-1, 1)]
    return parts + [tone(part, mat, "dark") for part in dark]


def finer(loop):
    """One of the mark's three bars, narrowed about its own middle at each height, as they are finer on the back."""
    out = []
    for x, z in loop:
        across = [p[0] + (z - p[1]) / (q[1] - p[1]) * (q[0] - p[0]) for p, q in segments(loop, True) if (p[1] > z) != (q[1] > z)]
        middle = sum(across) / len(across) if across else x
        out.append((x + (middle - x) * 0.35, z))
    return out


def badge_word(loops, x0, x1, m):
    """Some of ATARI's shapes, moulded on the hump from x0 to x1."""
    b, points = L.BADGE, [p for q in loops for p in q]
    left, right = min(p[0] for p in points), max(p[0] for p in points)
    heights = [p[1] for q in L.lettering("atari") for p in q]
    feet, heads = min(heights), max(heights)
    z0, z1 = b["z"]
    place = lambda x, z: (-(x0 + (x1 - x0) * (x - left) / (right - left)), z0 + (z1 - z0) * (z - feet) / (heads - feet))  # noqa: E731
    shapes = [[place(*p) for p in q] for q in loops]
    sheet = Sheet()
    for q in shapes:
        sheet.line(q, lambda x, z: L.HUMP["depth"] + b["high"], closed=True)
    keep = lambda x, z: sum(inside(q, x, z) for q in shapes) % 2 == 1  # noqa: E731
    parts = [tone(stood(sheet.build("badge", keep, m["case"]), BEHIND), m["case"], "raised")]
    for q in shapes:
        side = [[(-x, L.HUMP["depth"] + h, z) for x, z in q] for h in (0.0, b["high"])]
        wall = skin(side, m["case"], lambda c: (0.0, 0.0, 0.0), closed=True)
        if sum(a[0] * d[1] - d[0] * a[1] for a, d in segments(q, True)) > 0:
            wall.data.flip_normals()
        parts.append(tone(wall, m["case"], "case"))
    return parts


def badge(m):
    """Atari's mark and name, moulded on the hump: the front's own letters, wider, as they are there."""
    loops = L.lettering("atari")
    mark = [q for q in loops if max(p[0] for p in q) < -2.9]
    name = [q for q in loops if q not in mark]
    return badge_word([finer(q) for q in mark], *L.BADGE["mark"], m) + badge_word(name, *L.BADGE["name"], m)


# ---- The controls ----------------------------------------------------------------------------------------------------------

def tilt(depth, x, z):
    """Turns a control's own plan (across, up, height) onto the face at (x, z)."""
    dx, dz = (depth(x + 1, z) - depth(x - 1, z)) / 2, (depth(x, z + 1) - depth(x, z - 1)) / 2
    normal = Vector((dx, -1.0, dz)).normalized()
    across = Vector((1.0, dx, 0.0)).normalized()
    above = normal.cross(across)
    return Matrix((across, above, normal)).transposed().to_4x4()


def key(name, m):
    """One of the six keys beside the window: a small black bar, domed."""
    x, z, turn = L.KEYS[name]
    w, h = L.KEY["size"]
    top = L.KEY["high"]
    rows = [[(a, b, high) for a, b in turned(rounded_box(w - 2 * d, h - 2 * d, max(0.3, 0.9 - d)), 0.0, 0.0, turn)]
            for d, high in ((-0.35, -L.KEY["skirt"]), (-0.3, 0.0), (0.0, top - 0.35), (0.35, top - 0.08), (1.1, top))]
    side = skin(rows, m["gloss"], lambda c: (c.x, c.y, 1.0), closed=True)
    bm = bmesh.new()
    lid = bm.faces.new([bm.verts.new(p) for p in rows[-1]])
    lid.normal_update()
    if lid.normal.z < 0:
        lid.normal_flip()
    part = welded([side, new_object("lid", bm, m["gloss"])], name)
    part.data.transform(tilt(L.panel_depth, x, z))
    return smoothed(tone(part, m["gloss"], "key"), 45.0), Vector((x, L.panel_depth(x, z), z))


def dished(name, outline, lobes, height, m, deep, step):
    """A control: its outline's skirt, and its top through its height at each point, with an edge along each of lobes."""
    sheet = CutSheet()
    sheet.line(outline, height, closed=True)
    sheet.line(lobes, height, closed=True)
    sheet.line(inset(lobes, 0.45), height, closed=True)
    sheet.fill(lambda x, y: inside(outline, x, y), height, step)
    top = sheet.build(name, lambda x, y: inside(outline, x, y), m["gloss"])
    rows = [[(x, y, -deep) for x, y in outline], [(x, y, height(x, y)) for x, y in outline]]
    skirt = skin(rows, m["gloss"], lambda c: (c.x, c.y, 0.0), closed=True)
    return welded([top, skirt], name)


def ab_button(name, m):
    """A or B: a round dished top whose sides slope away to a square's corners."""
    a = L.AB
    x, z, turn = buttons_at()[name]
    up = 1 if turn > 0 else -1
    ox, oz = a["off"][0], a["off"][1] * up
    square = turned(rounded_box(a["size"][0] - 2 * a["gap"], a["size"][1] - 2 * a["gap"], a["r"], 2), 0.0, 0.0, turn)
    disc = H.circle(ox, oz, a["disc"], 32)
    corner = math.hypot(*a["size"]) / 2 - a["disc"]

    def height(u, v):
        r = math.hypot(u - ox, v - oz)
        if r <= a["disc"] - 0.44:
            return a["rim"] - 0.12 - a["dish"] * (1 - (r / a["disc"]) ** 2)
        if r <= a["disc"] + 0.01:
            return a["rim"]
        return a["rim"] - 0.25 + (a["corner"] - a["rim"]) * min(1.0, (r - a["disc"]) / corner) ** 0.8
    part = dished(name, square, disc, height, m, a["skirt"], 2.6)
    part.data.transform(tilt(L.grip_depth, x, z))
    return smoothed(rimmed(part, disc, m, x, z), 40.0), Vector((x, L.grip_depth(x, z), z))


def rimmed(part, lobes, m, x, z):
    """A dished control's colours: black, and the fine rim round its dish, which catches the light."""
    back, line = tilt(L.grip_depth, x, z).inverted(), segments(lobes, True)

    def on_rim(c, n, kind):
        p = back @ c
        return inside(lobes, p.x, p.y) and distance(line, p.x, p.y) < 0.34
    tone(part, m["gloss"], "pad")
    paint(part, m["gloss"], PANEL.swatch("rim"), on_rim)
    return part


def dpad(m):
    """The D-pad: a cross whose dished top has rounded ends, its corners sloping away under them."""
    d = L.DPAD
    x, z = d["at"]
    outline = cross(d["half"] - d["gap"], d["arm"] - d["gap"], d["r"], d["inner"] + d["gap"])
    lobe, arm = d["lobe"], d["lobe_arm"]
    lobes = cross(lobe, arm, arm - 0.02, 1.9, 7)

    def height(u, v):
        r = math.hypot(u, v)
        rim = d["rim"] - d["dish"] * (1 - min(1.0, r / lobe) ** 2)
        gap = distance(segments(lobes, True), u, v)
        if inside(lobes, u, v) or gap < 0.02:
            return rim - (0.12 if gap > 0.4 else 0.0)
        return rim - 0.2 + (d["corner"] - rim) * min(1.0, gap / 3.2) ** 0.8
    part = dished("dpad", outline, lobes, height, m, d["skirt"], 2.7)
    part.data.transform(tilt(L.grip_depth, x, z))
    return smoothed(rimmed(part, lobes, m, x, z), 40.0), Vector((x, L.grip_depth(x, z), z))


def letters(m):
    """The A and B moulded beside the buttons: strokes standing just out of the face."""
    strokes = dict(a=[[(-0.75, -1.0), (-0.1, 1.0), (0.1, 1.0), (0.75, -1.0)], [(-0.5, -0.35), (0.5, -0.35)]],
                   b=[[(-0.6, -1.0), (-0.6, 1.0), (0.25, 1.0), (0.55, 0.75), (0.55, 0.3), (0.25, 0.05), (-0.6, 0.05)],
                      [(0.25, 0.05), (0.65, -0.25), (0.65, -0.7), (0.35, -1.0), (-0.6, -1.0)]])
    k, w, bm = L.LETTERS["height"] / 2, 0.2, bmesh.new()
    for letter, lines in strokes.items():
        x, z = L.LETTERS[letter]
        for up in (1, -1):
            turn = 15.0 if up > 0 else 180.0 - 15.0
            for line in lines:
                for a, b in segments(line):
                    n = math.dist(a, b)
                    dx, dz = (b[0] - a[0]) / n * w, (b[1] - a[1]) / n * w
                    quad = [(k * a[0] - dx - dz, k * a[1] - dz + dx), (k * a[0] - dx + dz, k * a[1] - dz - dx),
                            (k * b[0] + dx + dz, k * b[1] + dz - dx), (k * b[0] + dx - dz, k * b[1] + dz + dx)]
                    face = bm.faces.new([bm.verts.new(p) for p in on(turned(quad, x, up * z, turn), L.grip_depth, -0.12)])
                    face.normal_update()
                    if face.normal.y > 0:
                        face.normal_flip()
    return tone(new_object("letters", bm, m["case"]), m["case"], "ledge")


def card(m):
    """The game card, its foot's middle at its origin: a thin plate, its label side to the front, and the thick lip along
    its top, which curves out on that side."""
    c = L.CARD
    (w, h), t = c["size"], c["thick"] / 2
    tall, thick = c["lip"]
    out = thick - t
    section = [(t, 0.4), (t, h - 1.2), (t - 0.8, h), (-out + 2.4, h), (-out + 0.7, h - 0.8), (-out, h - 2.6), (-out + 0.1, h - 5.0),
               (-out + 0.9, h - 8.0), (-t - 0.6, h - tall + 2.0), (-t, h - tall), (-t, 0.4), (-t + 0.4, 0.0), (t - 0.4, 0.0)]
    r = c["r"]
    ends = [(-w / 2, 0.8), (-w / 2 + 0.4, 0.2), (-w / 2 + r, 0.0), (w / 2 - r, 0.0), (w / 2 - 0.4, 0.2), (w / 2, 0.8)]
    rows = [[(x, y * (1 - 0.3 * d), z + (d if z < 1 else -d * 0.6 if z > h - 1.5 else 0.0)) for y, z in section] for x, d in ends]
    body = skin(rows, m["case"], lambda c_: (0.0, c_.y, c_.z - h / 2 if abs(c_.z - h / 2) > h / 2 - 1 else 0.0), closed=True)
    bm = bmesh.new()
    for side, row in ((-1, rows[0]), (1, rows[-1])):
        face = bm.faces.new([bm.verts.new(p) for p in row])
        face.normal_update()
        if face.normal.x * side < 0:
            face.normal_flip()
    bmesh.ops.triangulate(bm, faces=bm.faces)
    part = tone(welded([body, new_object("ends", bm, m["case"])], "card"), m["case"], "card")
    label = H.face_uv(CASE, "card", (-w / 2, w / 2, 0.0, h))
    paint(part, m["case"], label, lambda c_, n, kind: n.y < -0.95 and c_.z < h - tall + 0.1)
    return smoothed(part, 35.0), Vector(c["seat"])


def studio(objects):
    """Darkens what turns away from the viewer, in the vertex colours: the face stays as it is, and the ends and the walls
    fall away as they do in a studio photograph. The same up as down, as the console turns over."""
    for obj in objects:
        layer = obj.data.color_attributes.active_color
        for corner, normal in zip(layer.data, obj.data.corner_normals):
            facing = abs(normal.vector.y)
            level = 0.5 + 0.5 * L.ramp((facing - 0.1) / 0.85)
            corner.color = tuple(c * level for c in corner.color[:3]) + (1.0,)


# ---- The focused clip -----------------------------------------------------------------------------------------------------

def tap(f, f0, hold=3):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def card_pose(f):
    a, b, c, d = L.CARD_IN
    out, gone, vanish = L.CARD_OUT
    if f < a or f >= vanish:
        return Pose(scale=HIDDEN)
    if f < b:
        return Pose(z=HOVER, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b)))
    if f < c:
        return Pose(z=HOVER + 2.5 * math.sin(math.pi * phase(f, b, c)))
    if f < d:
        return Pose(z=HOVER * (1 - ease_in(phase(f, c, d))))
    if f < out:
        return Pose()
    if f < gone:
        return Pose(z=HOVER * ease_out(phase(f, out, gone)))
    return Pose(z=HOVER, scale=max(HIDDEN, 1 - ease_in(phase(f, gone, vanish))))


def console_pose(f):
    """The console: it dips as the card goes home, and hops round after the picture at each FLIP."""
    home = L.CARD_IN[3]
    z, roll_ = -1.6 * math.exp(-(f - home) / 3.0) * math.sin(math.pi * min(1.0, (f - home) / 7.0)) if home <= f < home + 24 else 0.0, 0.0
    for flip in L.FLIPS:
        t = phase(f, flip + L.TURN[0], flip + L.TURN[1])
        roll_ += 180.0 * smooth(t)
        z += 14.0 * math.sin(math.pi * t) ** 2
    return Pose(z=z, roll=roll_)


def held(f, f0, f1):
    """A button down from f0 to f1."""
    return smooth(phase(f, f0, f0 + 4)) * (1 - smooth(phase(f, f1 - 4, f1)))


def timeline(f):
    first, second = L.FLIPS
    turned_over = first + L.TURN[1] <= f < second
    flip = max(tap(f, f0 - 3, 4) for f0 in L.FLIPS)
    settled = 1.0 - max(math.sin(math.pi * phase(f, f0, f0 + L.TURN[1])) for f0 in L.FLIPS)
    gas = held(f, L.RACE - 2, first - 4) + held(f, second + L.TURN[1] + 2, L.OFF - 4)
    return {"card": card_pose(f), "atarilynx": console_pose(f),
            "on": Pose(y=1.1 * tap(f, L.ON - 3)), "off": Pose(y=1.1 * tap(f, L.OFF - 3)),
            "pause": Pose(y=1.1 * flip), "option2": Pose(y=1.1 * flip),
            "a_top": Pose(y=1.5 * max(tap(f, L.START - 3), gas)),
            "a_bottom": Pose(y=1.5 * held(f, first + L.TURN[1] + 2, second - 4)),
            "b_bottom": Pose(y=1.5 * max(tap(f, first + 50), tap(f, first + 66))),
            "dpad": Pose(spin=5.5 * L.steer(f) * settled * (-1.0 if turned_over else 1.0))}


# ---- Main ------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS,
                  dict(case=load("lynx_case.png"), gloss=load("lynx_panel.png"), video=load("lynx_screen.png"),
                       glass=load("lynx_glass.png")))
    # The pane's opacity is its print's alpha; Blended is what the glTF exporter writes as alphaMode BLEND.
    nodes = m["glass"].node_tree.nodes
    m["glass"].node_tree.links.new(nodes["Image Texture"].outputs["Alpha"], nodes["Principled BSDF"].inputs["Alpha"])
    m["glass"].surface_render_method = "BLENDED"

    front, lamp = panel(m)
    rim, lcd, pane = window(m)
    still = front + rim + grip(1, m) + grip(-1, m) + middle_walls(m) + back(m) + [letters(m)]
    moving = {name: key(name, m) for name in L.KEYS}
    moving.update({name: ab_button(name, m) for name in buttons_at()})
    moving["dpad"] = dpad(m)
    for obj, where in moving.values():
        obj.data.transform(Matrix.Translation(where))
    controls = [obj for obj, _ in moving.values()]
    plain = [obj for obj in still if obj.name.startswith("plain")]      # large faces: their corners' shade would fill them
    shade([obj for obj in still if obj not in plain] + controls, still + controls, reach=9.0, strength=0.62, rays=48)
    shade(plain, plain, strength=0.0)
    studio(still + controls)
    shade([lcd, lamp, pane], [lcd], strength=0.0)
    for name in ("backlight", "option1", "b_top"):
        still.append(moving.pop(name)[0])

    whole = join(still + [lcd, lamp, pane], "atarilynx")   # the pane last: its faces blend over what's behind them
    parts = {}
    for name, (obj, where) in moving.items():
        obj.data.transform(Matrix.Translation(-where))
        parts[name] = (obj, where)
    game, seat = card(m)
    shade([game], [game], reach=6.0, strength=0.5, rays=32)
    parts["card"] = (game, seat)
    finish("atarilynx", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "Atari Lynx", shaded=True, turns=True)


if __name__ == "__main__":
    main()
