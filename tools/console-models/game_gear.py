"""The console theme's Sega Game Gear system model (godot/themes/console/models/systems/gamegear.glb): the black Game
Gear, standing up.

Built in Blender from the real one's measurements (game_gear_layout.py: the plan from flattened photographs, the face's
depth at each point from matching them). Its face is moulded, not flat: the two grips' plates fall away outwards, the case
swells out in front of the lens below them, the left thumb's crescent and the right thumb's hollow are the steps between
the two (game_gear_shape.py). Between the grips the glossy island runs up over the top edge in its groove, round the
lens: one sheet of black acrylic whose window looks down a grey bevel onto the LCD. The D-pad is one dished disc with its
cross standing on it, 1 and 2 are tall and dished, START is a blue drop against the groove. Round the middle runs the belt
with the seam; the top edge has POWER, DC 9V, the EXT connector, PHONE, VOLUME and the two latch holes, the right end
BRIGHT, the bottom edge its two slots. The back's middle is sunk between the battery doors, and the cartridge's bay is cut
into its top, down to where the cartridge plugs in.

It's black on a dark grid, so its print has the light on its shape in it, as a studio photograph would show it
(game_gear_shape.py): black, but for the edges and slopes that face the lamp. Its sheets have the normals of the surface
they follow, so the launcher's own lights run smoothly over them too. The lettering is thin solid shapes, so that it stays
sharp at any size.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (a made-up game, waiting in the
bay, shrunk to nothing), the POWER switch, the D-pad, START, 1 and 2.

The `focused` clip (9.5 s, looping; its timing is game_gear_layout.py's, which the video follows) plays a game: the
cartridge grows in over the bay with its label to the viewer, turns round and drops in, and settles; POWER slides
on, and the lens's video takes over: the power light and the backlight come on, a made-up publisher's splash, the
game's title; START, and the game: the D-pad held right while the ninja runs, 2 for each knife, 1 for each leap. Then
POWER slides off, the screen goes dark, and the cartridge rises out of the bay and goes.

Three materials (case, gloss, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/game_gear_print.py artifacts/made-up-games artifacts/gamegear
    python tools/console-models/game_gear_video.py artifacts/made-up-games godot/themes/console/videos/gamegear.mp4
    blender -b --factory-startup --python tools/console-models/game_gear.py -- artifacts/gamegear godot/themes/console/models/systems/gamegear.glb
"""

import math
import os
import sys

# ---- Outlines other cards use (switch.py imports these three) ------------------------------------------------------


def rounded_polygon(corners, radii, inset=0.0, segments=10):
    """
    A convex polygon's outline (anticlockwise corners as seen from the front, (x, height) in mm) with each corner
    rounded by its radius, moved in by inset (the radii shrink with it). Every call gives the same number of points
    for the same corners, so outlines at several insets can be joined into rings.
    """
    n = len(corners)
    lines = []
    for i in range(n):
        (ax, av), (bx, bv) = corners[i], corners[(i + 1) % n]
        dx, dv = bx - ax, bv - av
        length = math.hypot(dx, dv)
        nx, nv = -dv / length, dx / length  # the inward normal of an anticlockwise edge
        lines.append(((ax + nx * inset, av + nv * inset), (dx / length, dv / length)))

    def meet(l1, l2):
        (p, d), (q, e) = l1, l2
        det = d[0] * -e[1] - d[1] * -e[0]
        t = ((q[0] - p[0]) * -e[1] - (q[1] - p[1]) * -e[0]) / det
        return p[0] + d[0] * t, p[1] + d[1] * t

    moved = [meet(lines[i - 1], lines[i]) for i in range(n)]
    points = []
    for i in range(n):
        cx, cv = moved[i]
        ax, av = moved[i - 1]
        bx, bv = moved[(i + 1) % n]
        ux, uv = ax - cx, av - cv
        wx, wv = bx - cx, bv - cv
        lu, lw = math.hypot(ux, uv), math.hypot(wx, wv)
        ux, uv, wx, wv = ux / lu, uv / lu, wx / lw, wv / lw
        half = math.acos(max(-1.0, min(1.0, ux * wx + uv * wv))) / 2
        r = max(radii[i] - inset, 0.05)
        t = r / math.tan(half)
        sx, sv = ux + wx, uv + wv
        ls = math.hypot(sx, sv)
        ox, ov = cx + sx / ls * r / math.sin(half), cv + sv / ls * r / math.sin(half)
        a1 = math.atan2(cv + uv * t - ov, cx + ux * t - ox)
        a2 = math.atan2(cv + wv * t - ov, cx + wx * t - ox)
        while a2 < a1:
            a2 += 2 * math.pi
        for k in range(segments + 1):
            a = a1 + (a2 - a1) * k / segments
            points.append((ox + r * math.cos(a), ov + r * math.sin(a)))
    return points


def rectangle(cx, cv, w, h, r, inset=0.0, segments=6):
    corners = [(cx + w / 2, cv - h / 2), (cx + w / 2, cv + h / 2), (cx - w / 2, cv + h / 2), (cx - w / 2, cv - h / 2)]
    return rounded_polygon(corners, [r] * 4, inset, segments)


def ellipse(cx, cv, rx, rv, degrees=0.0, segments=40):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    points = []
    for k in range(segments):
        a = 2 * math.pi * k / segments
        x, v = rx * math.cos(a), rv * math.sin(a)
        points.append((cx + x * c - v * s, cv + x * s + v * c))
    return points


# ---- The Game Gear ---------------------------------------------------------------------------------------------------

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_gear_layout as L  # noqa: E402
import game_gear_shape as S  # noqa: E402
import handheld as H  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from emblems import plate  # noqa: E402
from mega_drive_cartridge import arc, bevel, boolean, box, join, new_object, prism_x  # noqa: E402
from relief import Sheet, distance, inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

TILT_YAW = -26.0     # degrees about the vertical: its right end (POWER, START, 1 and 2) comes towards the viewer
TILT_PITCH = 15.0    # degrees about the horizontal: seen a little from above, its top edge and the bay in view
ROUGHNESS = dict(case=0.45, gloss=0.25, video=0.22)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
FACE = H.face_uv(ATLAS, "face", (-L.WIDTH / 2, L.WIDTH / 2, 0.0, L.HEIGHT))
BACK = H.back_uv(ATLAS, "back", (-L.WIDTH / 2, L.WIDTH / 2, 0.0, L.HEIGHT))
CART_SIDE = H.back_uv(ATLAS, "cart", (-L.CART["width"] / 2, L.CART["width"] / 2, 0.0, L.CART["height"]))
HOVER = 70.0         # how far over its seat the cartridge appears: its foot just clear of the top edge
SMOOTH = 38.0        # degrees: an edge sharper than this stays sharp
UPRIGHT = Matrix.Rotation(math.radians(90.0), 4, "X")      # a plan (x, z, height) stood up: its heights towards the viewer
BEHIND = Matrix.Rotation(math.pi, 4, "Z") @ UPRIGHT        # and turned round: a plan (-x, z, height) seen from behind

everywhere = lambda c, n, kind: True  # noqa: E731


def segments(points, closed=False):
    return list(zip(points, points[1:] + points[:1] if closed else points[1:]))


def height(depth, face=-1.0):
    """A plan's heights from a depth function of game_gear_shape's."""
    return lambda x, z: face * float(depth(x, z))


# ---- The front half ---------------------------------------------------------------------------------------------------

def moved_out(path, d):
    """An open path moved d to its right (outwards, for the groove's, which runs anticlockwise under the island)."""
    out = []
    for i, (x, z) in enumerate(path):
        (x0, z0), (x1, z1) = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        n = math.hypot(x1 - x0, z1 - z0)
        out.append((x + (z1 - z0) / n * d, z - (x1 - x0) / n * d))
    out[0], out[-1] = (path[0][0] - d, path[0][1]), (path[-1][0] + d, path[-1][1])
    return out


def rim_points(sheet, keep, height, reach):
    """Points along the rounded edge, close together where it turns down."""
    lines, fine = sheet.segments(), L.outline()
    for d in (0.3, 0.9, 1.8, 3.0, 4.4, 6.2, 8.4):
        for x, z in inset(fine, d) if d < reach else []:
            if keep(x, z) and distance(lines, x, z) > 0.3 * d + 0.15:
                sheet.points.append(Vector((x, z)))
                sheet.heights.append(height(x, z))


def evenly(line, step):
    """Points along a line, step apart."""
    out, left = [line[0]], step
    for (x0, z0), (x1, z1) in segments(line):
        n = math.dist((x0, z0), (x1, z1))
        while left <= n:
            out.append((x0 + (x1 - x0) * left / n, z0 + (z1 - z0) * left / n))
            left += step
        left -= n
    return out


def rows_along(sheet, keep, up, lines):
    """Rows of points beside creases, so that the slopes they start are even: lines, each with how far its rows are to its
    right. Returns whether a place is clear of them, for the points that fill the rest."""
    edges, cells = sheet.segments(), {}

    def clear(x, z, gap):
        near = [cells.get((round(x) + i, round(z) + j), ()) for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)]
        return all(math.dist((x, z), p) >= gap for cell in near for p in cell)
    for line, offsets in lines:
        for d in offsets:
            for x, z in evenly(moved_out(line, d), 1.7):
                if keep(x, z) and distance(edges, x, z) > 0.55 and clear(x, z, 0.8):
                    cells.setdefault((round(x), round(z)), []).append((x, z))
                    sheet.points.append(Vector((x, z)))
                    sheet.heights.append(up(x, z))
    return lambda x, z: clear(x, z, 1.7)


def true_normals(obj, depth, face=-1.0):
    """Gives a sheet, still in its plan, the normals of the surface it follows (a front, or a back, 1, whose plan's x runs
    the other way): its triangles are long and uneven where the edge turns down, and their own would break up the light."""
    x, z = (np.array([v.co[i] for v in obj.data.vertices]) for i in (0, 1))
    x = -face * x
    nx, ny, nz = S.normals(depth, x, z, face)
    smoothed(obj, 180.0)
    obj.data.normals_split_custom_set_from_vertices([Vector(n).normalized() for n in zip(-face * nx, nz, face * ny)])
    return obj


def stood(obj, turn=UPRIGHT):
    obj.data.transform(turn)
    return obj


def ring(points, depth):
    """A plan's points as a row of 3D points: depth a height or a function of (x, z)."""
    return [(x, depth(x, z) if callable(depth) else depth, z) for x, z in points]


def pit(name, hole, surface, floor, mat):
    """A hole's wall, from the surface down to its floor, and the floor."""
    wall = strip(name, [ring(hole, surface), ring(hole, floor)], mat, closed=True)
    base = plate(name, hole, floor, floor + 0.1, mat)
    keep_front(base)
    return join([wall, base], name)


def drop(obj, unwanted):
    """Deletes the faces unwanted(centre, normal) accepts."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if unwanted(f.calc_center_median(), f.normal)], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def keep_front(obj):
    return drop(obj, lambda c, n: n.y > -0.9)


def speaker_holes():
    s = L.SPEAKER
    holes, dimples = [], []
    for z, count, ends in s["rows"]:
        holes += [(s["x"] + (k - (count - 1) / 2) * s["pitch"], z) for k in range(count)]
        dimples += [(s["x"] + side * (count + 1) / 2 * s["pitch"], z) for side in (-1, 1)] if ends else []
    return holes, dimples


def grips(m):
    """The matt front half: the sheet round the island, its groove's edge, its wells and the speaker's holes."""
    outer = moved_out(S.GROOVE, 0.25)
    region = S.OUTLINE[S.LEFT + 1:] + S.OUTLINE[:S.RIGHT] + outer[::-1]
    d = L.DPAD
    round_holes = [H.circle(*d["at"], d["well"], 44)] + [H.circle(*L.BUTTONS[k], L.BUTTON["well"], 28) for k in ("one", "two")]
    holes = round_holes + [inset(L.smooth_loop(L.START, 2), -0.35)]
    speaker, dimples = speaker_holes()
    small = [H.circle(x, z, L.SPEAKER["r"], 8) for x, z in speaker]
    cups = [H.circle(x, z, L.SPEAKER["r"], 8) for x, z in dimples]

    def keep(x, z):
        return inside(region, x, z) and not any(inside(h, x, z) for h in holes + small)

    up = height(S.front_depth)
    sheet = Sheet()
    sheet.line(region, up, closed=True)
    for h in holes + small + cups:
        sheet.line(h, up, closed=True)
    for x, z in dimples:
        sheet.points.append(Vector((x, z)))
        sheet.heights.append(up(x, z) - 0.6)
    outside = lambda line: [p for p in line if not any(distance(segments(h, closed=True), *p) < 0.5 or inside(h, *p)  # noqa: E731
                                                       for h in holes)]
    for line in (S.HOLLOW + S.HOLLOW[:1], S.CRESCENT):
        for a, b in segments(line):
            if len(outside([a, b, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)])) == 3 and keep(*a) and keep(*b):
                sheet.line([a, b], up)
    rim_points(sheet, keep, up, L.ROUND["bottom"])
    hollow = S.HOLLOW + S.HOLLOW[:1]
    beside = rows_along(sheet, keep, up, [(hollow, (-0.8, -1.7, -2.8, -4.2, -5.8, 0.9)),
                                          (S.CRESCENT, (-0.8, -1.7, -2.7, -3.8, -5.0, 0.9, 2.0)),
                                          (S.open_loop(S.GROOVE[::4], 4), (1.2, 2.3, 3.5, 5.0, 6.8, 8.8))])
    sheet.fill(lambda x, z: keep(x, z) and S.edge_of(x, z, L.ROUND)[0] > 9.6 and beside(x, z), up, 3.4)
    face = stood(true_normals(sheet.build("grips", keep, m["case"]), S.front_depth))
    dark = ATLAS.swatch("dark")
    floors = [pit("well", h, S.front_depth, 3.4, m["case"]) for h in holes]
    for h in small:
        floors.append(strip("hole", [ring(h, S.front_depth), ring(h, 0.6)], m["case"], closed=True))
    x, r = L.SPEAKER["x"], L.SPEAKER["pitch"] * 3.2
    floors.append(keep_front(box("speaker", x - r, x + r, 0.6, 0.7, 15.0, 34.0, m["case"])))
    for part in floors:
        paint(part, m["case"], dark, everywhere)
    paint(face, m["case"], FACE, everywhere)
    return face, floors


def island(m):
    """The glossy island: the groove round it, its face up over the top edge, the gap round the lens."""
    outer, inner = moved_out(S.GROOVE, 0.25), moved_out(S.GROOVE, -0.25)
    region = inner + S.OUTLINE[S.RIGHT + 1:S.LEFT]
    lens = L.lens()
    hole = inset(lens, -0.3)
    up = height(S.island_depth)
    keep = lambda x, z: inside(region, x, z) and not inside(hole, x, z)  # noqa: E731
    sheet = Sheet()
    sheet.line(region, up, closed=True)
    sheet.line(hole, up, closed=True)
    rim_points(sheet, keep, up, L.ROUND["top"])
    sheet.fill(lambda x, z: keep(x, z) and S.edge_of(x, z, L.ROUND)[0] > 9.6, up, 6.0)
    face = stood(true_normals(sheet.build("island", keep, m["gloss"]), S.island_depth))
    paint(face, m["gloss"], FACE, everywhere)
    deep = lambda x, z: S.island_depth(x, z) + 1.2  # noqa: E731
    groove = strip("groove", [ring(outer, S.front_depth), ring(outer, deep), ring(inner, deep), ring(inner, S.island_depth)], m["case"])
    gap = strip("gap", [ring(hole, L.ISLAND_FACE), ring(hole, 0.9), ring(lens, 0.9), ring(lens, 0.0)], m["case"], closed=True)
    for part in (groove, gap):
        paint(part, m["case"], ATLAS.swatch("dark"), everywhere)
    return face, [groove, gap]


def lens_uv(co):
    """The lens's video across its frame (LENS), upright."""
    x0, x1, z0, z1 = L.LENS
    return (co.x - x0) / (x1 - x0), (co.z - z0) / (z1 - z0)


def lens(m):
    """The lens: the black acrylic's face, its window's bevel down to the LCD, and the LCD, all the video."""
    f, deep = L.FRAME, L.FRAME_DEPTH
    edge, rim, lip = L.lens(), L.frame(), L.frame(f["lip"])
    sheet = Sheet()
    sheet.line(edge, lambda x, z: 0.0, closed=True)
    sheet.line(rim, lambda x, z: 0.0, closed=True)
    keep = lambda x, z: inside(edge, x, z) and not inside(rim, x, z)  # noqa: E731
    face = stood(sheet.build("lens", keep, m["video"]))
    x1, z0, z1 = f["foot"]
    foot = [(min(x1, max(-x1, x)), min(z1, max(z0, z))) for x, z in lip]
    bevelled = strip("bevel", [ring(rim, 0.0), ring(rim, deep["lip"]), ring(lip, deep["lip"]), ring(foot, deep["foot"])],
                     m["video"], closed=True)
    weld(bevelled)
    corners = lambda half, low, high: [(-half, low), (half, low), (half, high), (-half, high)]  # noqa: E731
    step = strip("step", [ring(corners(x1, z0, z1), deep["foot"]), ring(corners(*f["lcd"]), deep["lcd"])], m["video"], closed=True)
    lcd = keep_front(plate("lcd", corners(*f["lcd"]), deep["lcd"], deep["lcd"] + 0.1, m["video"]))
    part = join([face, bevelled, step, lcd], "lens")
    paint(part, m["video"], lens_uv, everywhere)
    return smoothed(part, 20.0)


def weld(obj):
    """Merges the points where an object's pieces meet, and drops the faces that leaves with no area."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


# ---- The belt and the back --------------------------------------------------------------------------------------------

def back_half(m):
    """The belt and the back, closed by a lid at the belt's front edge (taken off once it's cut): the bay, the sockets,
    the slots, the stand's holes and the screws' are cut into it, dark inside."""
    front, rear = L.BELT
    belt = [(rear + 0.15, 0.0), (rear, 0.3), (rear - 0.25, 0.0), (L.SEAM + 0.45, 0.0), (L.SEAM + 0.25, 0.55),
            (L.SEAM - 0.25, 0.55), (L.SEAM - 0.45, 0.0), (front + 0.4, 0.0), (front + 0.2, 0.3), (front, 0.0)]
    side = strip("belt", [ring(inset(S.OUTLINE, d) if d else S.OUTLINE, y) for y, d in belt], m["case"], closed=True)
    plan = [(-x, z) for x, z in S.OUTLINE]
    up = height(S.back_depth, 1.0)
    keep = lambda x, z: inside(plan, x, z)  # noqa: E731
    sheet = Sheet()
    sheet.line(plan, lambda x, z: rear + 0.15, closed=True)
    lines = sheet.segments()
    for d in (0.3, 1.0, 2.2, 3.9, 6.2, 8.8):
        for x, z in inset(plan, d):
            if distance(lines, x, z) > 0.4 * d + 0.1:
                sheet.points.append(Vector((x, z)))
                sheet.heights.append(up(x, z))
    clear = lambda x, z: S.edge_of(-x, z, L.ROUND)[0] > 10.4  # noqa: E731
    slope = lambda x, z: 0 <= abs(abs(x) - S.valley(z) + 2.5) < 6.0  # noqa: E731
    sheet.fill(lambda x, z: keep(x, z) and clear(x, z) and slope(x, z), up, 3.0)
    sheet.fill(lambda x, z: keep(x, z) and clear(x, z) and not slope(x, z), up, 6.0)
    back = stood(sheet.build("back", keep, m["case"]), BEHIND)
    lid = keep_front(plate("lid", S.OUTLINE, front, front + 0.1, m["case"]))
    body = weld(join([side, back, lid], "back"))
    for cuts in back_cuts(m["dark"]):
        boolean(body, join(cuts, "cuts"))
    drop(body, lambda c, n: n.y < -0.9 and c.y < front + 0.02)
    smoothed(body, SMOOTH)
    paint(body, m["case"], ATLAS.swatch("side"), lambda c, n, kind: kind == "case")
    paint(body, m["case"], BACK, lambda c, n, kind: kind == "case" and c.y > rear + 0.1)
    x0, _, w, h = L.REGIONS["top"]
    top = ATLAS.uv("top", L.WIDTH, h * L.WIDTH / w)
    paint(body, m["case"], lambda co: top(co.x + L.WIDTH / 2, L.TOP_FROM + h * L.WIDTH / w - co.y),
          lambda c, n, kind: kind == "case" and n.z > 0.85 and c.z > 100.0 and c.y < rear + 3.0)
    paint(body, m["case"], ATLAS.swatch("dark"), lambda c, n, kind: kind == "dark")
    return body


def back_cuts(mat):
    """What's cut into the belt and the back, in two goes: a cutter's own parts mustn't overlap."""
    b, top = L.BAY, L.HEIGHT
    cuts = [plate("bay", rectangle(0.0, (b["foot"] + top + 20.0) / 2, 2 * b["half"], top + 20.0 - b["foot"], b["r"]),
                  b["floor"], L.BACK + 9.0, mat)]
    then = [box("socket", -b["half"], b["half"], b["floor"] - 3.0, L.PANEL - 0.7, b["deep"], b["mouth"], mat),
            plate("screw", H.circle(0.0, b["screw"], 2.7, 16), b["floor"] - 4.0, L.PANEL, mat)]
    x0, x1, y0, y1 = L.POWER["slot"]
    cuts.append(box("power", x0, x1, y0, y1, 105.5, 118.0, mat))
    x, y, r = L.DC["jack"]
    cuts.append(upright_tube("dc", x, y, r, 103.0, 118.0, mat))
    x, y, _, r = L.PHONE
    cuts.append(upright_tube("phone", x, y, r, 101.0, 118.0, mat))
    x0, x1, y0, y1 = L.VOLUME
    cuts.append(box("volume", x0, x1, y0, y1, 104.6, 118.0, mat))
    x0, x1, y0, y1 = L.LATCHES
    cuts += [box("latch", min(s * x0, s * x1), max(s * x0, s * x1), y0, y1, 108.0, 118.0, mat) for s in (-1, 1)]
    x0, x1, y0, y1 = L.SLOTS
    for s in (-1, 1):
        mid = s * (x0 + x1) / 2
        half, rib = (x1 - x0) / 2, 1.3
        cuts += [box("slot", mid - half, mid - rib, y0 + 0.5, y1, -6.0, 6.0, mat),
                 box("slot", mid + rib, mid + half, y0 + 0.5, y1, -6.0, 6.0, mat)]
        bar, stem = L.STANDS["bar"], L.STANDS["stem"]
        for (a, b_, low, high), goes in ((bar, cuts), ((*stem, bar[2] + 0.5), then)):
            goes.append(box("stand", min(s * a, s * b_), max(s * a, s * b_), L.PANEL - 4.0, L.BACK + 5.0, low, high, mat))
        for x, z in L.SCREWS:
            cuts.append(plate("screw", H.circle(s * x, z, 2.4, 14), 24.0, L.BACK + 5.0, mat))
    cuts.append(plate("nut", H.circle(*L.NUT, 1.9, 14), L.PANEL - 2.5, L.BACK + 5.0, mat))
    return cuts, then


def upright_tube(name, x, y, r, z0, z1, mat):
    return solid(name, [[(x + r * math.cos(2 * math.pi * k / 18), y + r * math.sin(2 * math.pi * k / 18), z) for k in range(18)]
                        for z in (z0, z1)], mat)


def back_details(m):
    """What stands on the back and in the edges' sockets: the labels, the battery doors' edges, the nut, the wheels."""
    mat, parts = m["case"], []
    for name, (x0, x1, z0, z1) in (("label", L.LABEL), ("serial", L.SERIAL)):
        part = box(name, x0, x1, L.PANEL - 0.2, L.PANEL + 0.1, z0, z1, mat)
        coloured(part, mat, ATLAS, "cart")
        paint(part, mat, H.back_uv(ATLAS, name, (x0, x1, z0, z1)), lambda c, n, kind: n.y > 0.9)
        parts.append(part)
    x0, x1, z0, z1, d = *L.DOOR["x"], *L.DOOR["z"], L.DOOR
    lines = []
    for s in (-1, 1):
        foot = [(s * x, z) for x, z in ((d["tab"][0], z0), (d["tab"][0], d["foot"]))]
        far = [(s * x, z) for x, z in ((d["tab"][1], z0), (d["tab"][1], d["foot"] + 0.9))]
        door = [(s * x, z) for x, z in ((d["tab"][0], z0), (x0 + 3.0, z0), (x0 + 0.9, z0 + 0.9), (x0, z0 + 3.0), (x0, z1 - 3.0),
                                       (x0 + 0.9, z1 - 0.9), (x0 + 3.0, z1), (x1 - 3.0, z1), (x1 - 0.9, z1 - 0.9), (x1, z1 - 3.0),
                                       (x1 - 0.2, 34.0), (x1 - 1.2, 25.0), (x1 - 3.6, 18.6), (x1 - 7.6, 14.6), (d["tab"][1], z0))]
        lines += [door, foot, far]
    parts += [ribbon(line, 0.45, mat) for line in lines]
    x, z = L.NUT
    parts.append(coloured(plate("nut", H.circle(x, z, 1.6, 14), L.PANEL - 1.6, L.PANEL - 1.0, mat, (H.circle(x, z, 0.8, 8),)), mat, ATLAS, "gold"))
    x, y, r, hole = L.PHONE
    parts.append(coloured(tube(x, y, r, hole, 108.0, S.top_edge(x) + 0.15, mat), mat, ATLAS, "metal"))
    x, y, r = L.DC["jack"]
    parts.append(coloured(upright_tube("pin", x, y, 0.7, 103.0, 109.0, mat), mat, ATLAS, "metal"))
    x0, x1, y0, y1 = L.EXT
    ext = box("ext", x0, x1, y0, y1, -2.0, 0.1, mat)
    slope = math.atan2(S.top_edge(x1) - S.top_edge(x0), x1 - x0)
    middle = Vector(((x0 + x1) / 2, 0.0, 0.0))
    ext.data.transform(Matrix.Translation(middle + Vector((0.0, 0.0, (S.top_edge(x0) + S.top_edge(x1)) / 2)))
                       @ Matrix.Rotation(-slope, 4, "Y") @ Matrix.Translation(-middle))
    coloured(ext, mat, ATLAS, "dark")
    uv = ATLAS.uv("ext", x1 - x0, y1 - y0)
    paint(ext, mat, lambda co: uv(co.x - x0, y1 - co.y), lambda c, n, kind: n.z > 0.9)
    parts.append(ext)
    x0, x1, y0, y1 = L.VOLUME
    parts.append(coloured(wheel((x0 + x1) / 2, (y0 + y1) / 2, 5.2, y1 - y0 - 0.8, 103.4, mat), mat, ATLAS, "wheel"))
    return parts


def tube(x, y, r, hole, z0, z1, mat, n=18):
    """A washer lying flat: a ring round a hole."""
    rows = [[(x + q * math.cos(2 * math.pi * k / n), y + q * math.sin(2 * math.pi * k / n), z) for k in range(n)]
            for q, z in ((r, z0), (r, z1), (hole, z1), (hole, z0))]
    return strip("ring", rows, mat, closed=True)


def wheel(x, y, r, width, z, mat, n=22):
    """A thumb wheel standing in its slot, its rim toothed."""
    rows = []
    for w in (-width / 2, width / 2):
        rows.append([((r - 0.35 * (k % 2)) * math.cos(math.pi * k / n), w, (r - 0.35 * (k % 2)) * math.sin(math.pi * k / n))
                     for k in range(2 * n)])
    part = solid("wheel", rows, mat)
    part.data.transform(Matrix.Translation((x, y, z)))
    return part


def ribbon(line, width, mat):
    """A thin dark line lying on the back, just proud of it."""
    left, right = moved_out(line, -width / 2), moved_out(line, width / 2)
    left[0], right[0] = (line[0][0] * 2 - right[0][0], line[0][1] * 2 - right[0][1]), right[0]
    lift = lambda x, z: float(S.back_depth(x, z)) + 0.07  # noqa: E731
    part = strip("ribbon", [ring(right, lift), ring(left, lift)], mat)
    bm = bmesh.new()
    bm.from_mesh(part.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=2, use_grid_fill=True)
    for v in bm.verts:
        v.co.y = lift(v.co.x, v.co.z)
    bm.normal_update()
    if bm.faces and sum(f.normal.y for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(part.data)
    bm.free()
    return coloured(part, mat, ATLAS, "dark")


def bright(m):
    """The BRIGHT wheel in the right end: its slot a dark plate let into the rounded edge, the wheel in it."""
    z0, z1, y0, y1 = L.BRIGHT
    x = 100.2
    slot = box("bright", x - 4.0, x + 0.15, y0, y1, z0, z1, m["case"])
    slot.data.transform(Matrix.Translation((x, 0, (z0 + z1) / 2)) @ Matrix.Rotation(-0.16, 4, "Y") @ Matrix.Translation((-x, 0, -(z0 + z1) / 2)))
    coloured(slot, m["case"], ATLAS, "dark")
    turn = wheel(x - 4.4, (y0 + y1) / 2, 4.9, y1 - y0 - 0.9, (z0 + z1) / 2, m["case"])
    return [slot, coloured(turn, m["case"], ATLAS, "wheel")]


# ---- The lettering, and the moving parts ------------------------------------------------------------------------------

def printed(name, m):
    """The console's own lettering on the grip, as thin solid shapes lying on it."""
    sheet = Sheet()
    loops = L.lettering(name)
    for loop in loops:
        sheet.line(loop, lambda x, z: 0.06 - S.front_depth(x, z), closed=True)
    keep = lambda x, z: sum(inside(loop, x, z) for loop in loops) % 2 == 1  # noqa: E731
    return coloured(stood(sheet.build(name, keep, m["case"])), m["case"], ATLAS, "legend")


def dpad(m):
    """The D-pad, its middle at its origin on the face: a dished disc, its cross standing over the quarters between."""
    d = L.DPAD
    cx, cz = d["at"]
    r, arm = d["r"] - 0.45, d["arm"]

    up = height(S.dpad_depth)
    sheet = Sheet()
    rim = H.circle(cx, cz, r, 56)
    sheet.line(rim, up, closed=True)
    for grow in (0.0, 0.8):
        k = arm + grow
        end = math.sqrt((r - 0.35) ** 2 - k * k)
        for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            turn = [(k, end), (k, (end + k) / 2), (k, k + 0.8), (k + 0.24, k + 0.24), (k + 0.8, k), ((end + k) / 2, k), (end, k)]
            sheet.line([(cx + sx * u, cz + sz * v) for u, v in turn], up)
    keep = lambda x, z: inside(rim, x, z)  # noqa: E731
    sheet.fill(keep, up, 2.6)
    top = stood(sheet.build("dpad", keep, m["gloss"]))
    wide = H.circle(cx, cz, d["r"], 56)
    skirt = strip("skirt", [ring(wide, 1.2), ring(wide, lambda x, z: 0.45 - up(x, z)), ring(rim, lambda x, z: -up(x, z))],
                  m["gloss"], closed=True)
    part = weld(join([top, skirt], "dpad"))
    coloured(part, m["gloss"], ATLAS, "dark")
    paint(part, m["gloss"], H.face_uv(ATLAS, "dpad", (cx - 12.5, cx + 12.5, cz - 12.5, cz + 12.5)), lambda c, n, kind: n.y < -0.5)
    return smoothed(part, 30.0), Vector((cx, 0.0, cz))


def button(name, at, m):
    """1 or 2: a tall round button, dished."""
    b = L.BUTTON
    r = b["r"]
    profile = [(q, -float(S.button_depth(q))) for q in (r, r - 0.25, r - 0.8, r * 0.7, r * 0.4, 0.0)]
    part = lathe(name, [(r, -1.4)] + profile, m["gloss"], 36)
    stood(part)
    coloured(part, m["gloss"], ATLAS, "dark")
    paint(part, m["gloss"], H.face_uv(ATLAS, "button", (-r, r, -r, r)), lambda c, n, kind: n.y < -0.3)
    part.data.transform(Matrix.Translation((at[0], 0.0, at[1])))
    return smoothed(part, 40.0), Vector((at[0], 0.0, at[1]))


def start(m):
    """START, the blue drop against the groove, a dot on its middle."""
    drop_ = L.smooth_loop(L.START, 2)
    top = L.START_TOP
    part = solid("start", [ring(inset(drop_, d) if d else drop_, y) for y, d in
                           ((1.4, 0.0), (top + 0.9, 0.0), (top + 0.35, 0.25), (top, 0.95))], m["gloss"])
    x, z, r = L.START_DOT
    dot = stood(lathe("dot", [(r, 0.0), (r * 0.8, 0.2), (0.0, 0.3)], m["gloss"], 10))
    dot.data.transform(Matrix.Translation((x, top, z)))
    x, z = L.START_AT
    return smoothed(coloured(join([part, dot], "start"), m["gloss"], ATLAS, "blue"), 50.0), Vector((x, 0.0, z))


def power(m):
    """The POWER switch's red knob, at OFF, ribbed, a bar across its middle."""
    w, t, h = L.POWER["knob"]
    x, y = L.POWER["off"], (L.POWER["slot"][2] + L.POWER["slot"][3]) / 2
    z = S.top_edge(x) + 0.2
    parts = [box("power", x - w / 2, x + w / 2, y - t / 2, y + t / 2, z - h, z - 0.35, m["case"])]
    parts += [box("rib", x + k * 0.95 - 0.28, x + k * 0.95 + 0.28, y - t / 2, y + t / 2, z - 0.6, z + (0.55 if k == 0 else 0.0), m["case"])
              for k in (-2, -1, 0, 1, 2)]
    return smoothed(coloured(join(parts, "power"), m["case"], ATLAS, "red")), Vector((x, y, z))


def cartridge(m):
    """The cartridge, its foot's middle at its origin, its label side +y: the body, the label's recess, and the grip, its
    top rolled over the body and its legs down either side of the label."""
    c = L.CART
    w, h, t, rib, over = c["width"], c["height"], c["thick"], c["rib"], c["over"]
    body = box("cartridge", -w / 2, w / 2, -t / 2, t / 2, 0.0, 57.0, m["case"])
    bevel(body, 0.6, segments=2)
    x0, x1, z0, z1 = c["label"]
    r_top, r_bottom = c["label_r"]
    edge = rounded_polygon([(x1, z0), (x1, z1), (x0, z1), (x0, z0)], [r_bottom, r_top, r_top, r_bottom], segments=6)
    boolean(body, plate("label", edge, t / 2 - 0.4, t / 2 + 3.0, m["case"]))
    face, half = t / 2 + rib, w / 2 + over
    roll = arc(face - 8.0, h - 8.0, 8.0, 0, 90, 6)
    grip = [prism_x("grip", [(-t / 2, 57.0), (t / 2 - 0.5, 55.2), (face - 0.8, 55.2), (face, 56.0)] + roll + [(-t / 2 + 0.8, h), (-t / 2, h - 0.8)],
                    -half, half, m["case"])]
    for s in (-1, 1):
        a, b = sorted((s * half, s * (half - c["leg"])))
        leg = prism_x("leg", [(-t / 2 + 2.4, c["legs_to"] + 1.0), (t / 2, c["legs_to"]), (face - 0.6, c["legs_to"] + 1.0),
                              (face, c["legs_to"] + 2.4), (face, 57.0), (-t / 2 + 2.4, 57.0)], a, b, m["case"])
        grip.append(leg)
    for part in grip:
        bevel(part, 0.45, segments=2)
    part = join([body] + grip, "cartridge")
    coloured(part, m["case"], ATLAS, "cart")
    paint(part, m["case"], CART_SIDE, lambda c_, n, kind: n.y > 0.8)
    return smoothed(part, 40.0), Vector(c["seat"])


# ---- The focused clip ------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def timeline(f):
    a, b, c, d = L.CART_IN
    out, gone, vanish = L.CART_OUT
    turn = b + 8                                           # it shows its label a moment, then turns round
    if f < a or f >= vanish:
        cart = Pose(scale=HIDDEN)
    elif f < b:
        cart = Pose(z=HOVER, spin=180.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b)))
    elif f < c:
        t = smooth(phase(f, turn, c))
        cart = Pose(z=HOVER + 4.0 * math.sin(math.pi * phase(f, b, c)), spin=180.0 * (1 - t))
    elif f < d:
        cart = Pose(z=HOVER * (1 - ease_in(phase(f, c, d))))
    elif f < out:
        cart = Pose(z=1.4 * math.exp(-(f - d) / 3.0) * abs(math.sin(math.pi * (f - d) / 5.0)))
    elif f < gone:
        cart = Pose(z=HOVER * ease_out(phase(f, out, gone)))
    else:
        cart = Pose(z=HOVER, scale=max(HIDDEN, 1 - ease_in(phase(f, gone, vanish))))
    on = smooth(phase(f, L.ON, L.ON + 4)) * (1 - smooth(phase(f, L.OFF, L.OFF + 4)))
    held = smooth(phase(f, L.RUN - 2, L.RUN + 1)) * (1 - smooth(phase(f, L.PLAY[1] - 4, L.PLAY[1] - 1)))
    return {"cartridge": cart, "power": Pose(x=L.POWER["travel"] * on),
            "start": Pose(y=1.3 * tap(f, L.START_PRESS, 3)),
            "button_1": Pose(y=1.5 * max(tap(f, f0) for f0 in L.JUMPS)),
            "button_2": Pose(y=1.5 * max(tap(f, f0) for f0 in L.THROWS)),
            "dpad": Pose(spin=6.0 * held, pitch=-1.5 * held * math.sin(f * 0.35))}


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed_ = bpy.data.images.load(os.path.join(images, "game_gear_print.png"))
    still = bpy.data.images.load(os.path.join(images, "game_gear_lens.png"))
    # The launcher plays the card's video on the material named video (A6 Card videos). dark: the cuts' insides until
    # they're painted; unused after that, so it isn't exported.
    m = materials(dict.fromkeys(("case", "gloss", "video", "dark"), "#FFFFFF"), dict(ROUGHNESS, dark=0.6),
                  dict(case=printed_, gloss=printed_, video=still))

    matt, wells = grips(m)
    glossy, grooves = island(m)
    rest = [back_half(m)] + wells + grooves + back_details(m) + bright(m)
    letters = [printed(name, m) for name in ("start", "buttons")]
    glass = lens(m)
    moving = {"power": power(m), "dpad": dpad(m), "start": start(m), "button_1": button("button_1", L.BUTTONS["one"], m),
              "button_2": button("button_2", L.BUTTONS["two"], m)}
    controls = [obj for obj, _ in moving.values()]
    shade(rest + controls, rest + controls + [matt, glossy, glass], reach=8.0, strength=0.6, rays=48)
    drawn = [matt, glossy, glass] + letters                # their light is in their print; the lens is its video
    shade(drawn, [glass], strength=0.0)

    whole = join(drawn + rest, "gamegear")
    parts = {}
    for name, (obj, where) in moving.items():
        obj.data.transform(Matrix.Translation(-where))
        parts[name] = (obj, where)
    cart, seat = cartridge(m)
    shade([cart], [cart], reach=6.0, strength=0.5, rays=32)
    parts["cartridge"] = (cart, seat)
    finish("gamegear", whole, parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Game Gear", shaded=True)


if __name__ == "__main__":
    main()
