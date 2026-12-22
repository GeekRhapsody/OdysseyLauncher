"""The console theme's GameCube system model (godot/themes/console/models/systems/gc.glb): an indigo GameCube and its
controller, plugged into the first port.

Built in Blender from gamecube_layout.py's measurements, whose docstring says what the console's shapes are and how they
were measured. The cube is walls round its plan (the lower shell, the seam, the upper shell and its rounded edge) under a
flat top with the lid's opening and the buttons' holes left out of it; the side vents, the front panel and the back's
frame are sheets (relief.py) with their holes in them: the panel curved, its ports bored and its slots' flaps let in, the
back's connectors down in their recess. The handle is a section swept round half a ring. The lid is one piece on its pin,
with its skirt and its underside, over the drive. The controller is gamecube_pad.py's. The printing is two textures
(gamecube_print.py's), projected from above, from in front and from behind. The launcher draws no shadows, so what the
gaps and hollows hold is baked into the vertex colours (relief.shade).

A node tree: a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right side towards the viewer, the
top tipped up; then the model spec's fit: standing on y = 0, centred, the largest side 1 m) holding the set; the set
holding the lid (its origin on its pin), the disc (waiting under the open lid, shrunk to nothing), POWER, OPEN, the lens
lit (sunk while it's off), and the controller's stick, C stick, A and B.

The `focused` clip (8 s, looping) plays a game: OPEN goes in and the lid springs up, as far as the real one does; the
disc slides in under it onto the spindle and the lid shuts; POWER goes in and the lens lights orange; the stick circles,
the C stick flicks, A and B are pressed. Then OPEN again: the lid springs up, the disc slides out and goes, the lid
shuts, and POWER goes off.

Three materials (case, media, gloss) and two 1024² textures, within the system model budget. Run from the repo root:

    python tools/console-models/gamecube_print.py artifacts/gc
    blender -b --factory-startup --python tools/console-models/gamecube.py -- artifacts/gc godot/themes/console/models/systems/gc.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamecube_layout as L  # noqa: E402
import gamecube_pad  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth, wobble  # noqa: E402
from mega_drive_cartridge import bevel, box, join, material, new_object, prism_x  # noqa: E402
from relief import Sheet, inside, lathe, shade, strip  # noqa: E402
from saturn import arc, disc, inset, smooth_outline  # noqa: E402

TILT_YAW = -31.0     # degrees about the vertical: the right side comes towards the viewer
TILT_PITCH = 41.0    # degrees about the horizontal: the top tips up towards the viewer
ROUGHNESS = dict(case=0.5, media=0.5, gloss=0.2)
SINK = 1.4                # how far the lens's light sinks while it's off

PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
MEDIA = Atlas(L.ATLAS, L.MEDIA)
TOP = PRINT.uv("top", L.WIDTH, L.DEPTH)
SPLIT = L.LID["half"] + L.LID["gap"]                        # where the cube's top edge stops at the back, either side
PANEL_X, PANEL_TOP = L.PANEL["half"] + 0.5, L.PANEL["z"][1] + 0.4      # the front panel's opening
VENT_BAND = (L.VENTS["y"][0] - 1.0, L.VENTS["y"][1] + 1.0, L.VENTS["z"][0] - 1.0, L.VENTS["z"][1] + 1.0)


def top_uv(co):
    return TOP(co.x + L.WIDTH / 2, L.DEPTH - co.y)


def view_uv(region, view, across=lambda co: co.x):
    """The UVs of a face drawn into one of `print`'s regions, view its left, right, bottom and top."""
    x0, x1, z0, z1 = view
    face = PRINT.uv(region, x1 - x0, z1 - z0)
    return lambda co: face(across(co) - x0, z1 - co.z)


FRONT = view_uv("panel", L.PANEL_VIEW)
BEHIND = view_uv("back", (-L.BACK_VIEW[1], -L.BACK_VIEW[0], *L.BACK_VIEW[2:]), lambda co: -co.x)


def printed(part, mat, uv=top_uv):
    paint(part, mat, uv, lambda c, n, kind: True)
    return part


def between(a, b, count):
    """count points from a to b, both ends included."""
    return [tuple(p + (q - p) * k / (count - 1) for p, q in zip(a, b)) for k in range(count)]


def flat(name, points, mat):
    """One face through 3D points, facing the side they run anticlockwise from."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in points])
    return new_object(name, bm, mat)


def ring(cx, cy, r, count):
    return arc(cx, cy, r, 0.0, 360.0, count + 1)[:-1]


# ---- The lid's outline ------------------------------------------------------------------------------------------------

def soften(points, corners, r=1.0):
    """Points with those at the corners' places rounded off, r back along either side."""
    out = []
    for k, p in enumerate(points):
        if k not in corners:
            out.append(p)
            continue
        c, a, b = Vector(p), Vector(points[k - 1]), Vector(points[k + 1])
        a, b = c + (a - c).normalized() * r, c + (b - c).normalized() * r
        out += [tuple(a * (1 - t) ** 2 + c * 2 * t * (1 - t) + b * t * t) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
    return out


def notch(button, half, r, front=None):
    """The arc round a button's near side, from its side of the lid down to the front edge (front(x)), or for POWER from
    the lid's side back to it; seen on the right, whichever side it's on."""
    bx, by = abs(L.BUTTONS[button][0]), L.BUTTONS[button][1]
    a0 = math.degrees(math.acos((half - bx) / r))
    if front is None:
        return arc(bx, by, r, a0, 360.0 - a0, 23)
    a1 = next(a for a in (150.0 + 0.05 * k for k in range(1200))
              if by + r * math.sin(math.radians(a)) < front(bx + r * math.cos(math.radians(a))))
    return arc(bx, by, r, a0, a1, 13)


def lid_line(grow, back):
    """The lid's edge from the back's right end down its right side, across the front and up the left; grow 0 for the
    lid's own, or the gap for the opening's in the cube."""
    half, r = L.LID["half"] + grow, L.LID["notch"] - grow

    def front(x):
        return L.lid_front(x) - 0.8 * grow
    corner = notch("open", half, r, front)
    end = corner[-1][0]
    xs = sorted({x for x in (end * (1 - 2 * k / 26) for k in range(1, 26)) if abs(abs(x) - L.LENS["half"]) > 1.2}
                | {-L.LENS["half"], L.LENS["half"]}, reverse=True)
    power = [(-x, y) for x, y in reversed(notch("power", half, r))]
    path = between((half, back), corner[0], 9)[:-1]
    marks = [len(path), len(path) + len(corner) - 1]
    path += corner + [(x, front(x)) for x in xs]
    marks += [len(path), len(path) + len(corner) - 1]
    path += [(-x, y) for x, y in reversed(corner)]
    path += between(path[-1], power[0], 7)[1:-1]
    marks += [len(path), len(path) + len(power) - 1]
    path += power + between(power[-1], (-half, back), 4)[1:]
    return soften(path, marks)


# ---- The cube's shell ------------------------------------------------------------------------------------------------

def plan(d=0.0, r=L.CORNER):
    """The cube's plan d in from its sides, r its corners' radius, anticlockwise from above from the back's left split
    round to its right one: the cube's own top edge. From there back to the first is the back between the posts."""
    half, back = L.WIDTH / 2 - d, L.DEPTH - d
    y0, y1, _, _ = VENT_BAND
    side = [back - r - 0.8, y1 + 22.0, y1, y0, y0 - 22.0, d + r + 0.8]
    across = [half - r - 0.8, PANEL_X, 29.0, 0.0]
    points = [(-SPLIT, back)] + arc(-half + r, back - r, r, 90.0, 180.0, 5) + [(-half, y) for y in side]
    points += arc(-half + r, d + r, r, 180.0, 270.0, 5) + [(-x, d) for x in across] + [(x, d) for x in across[-2::-1]]
    points += arc(half - r, d + r, r, 270.0, 360.0, 5) + [(half, y) for y in reversed(side)]
    points += arc(half - r, back - r, r, 0.0, 90.0, 5) + [(SPLIT, back)]
    return points


def lean(z):
    return L.LEAN * max(0.0, z - L.SEAM) / (L.TOP - L.SEAM)


def shell(m):
    """The two shells' walls and the groove between them, open for the panel and the vents and behind the frame."""
    mat, around, wide = m["case"], plan(), L.WIDTH / 2
    count, (y0, y1, low, high) = len(around), VENT_BAND

    def level(d, z, r=L.CORNER):
        return [(x, y, z) for x, y in plan(d, r)]
    base = L.BASE
    lower = strip("lower", [level(1.7, base), level(0.5, base + 0.4), level(0.0, base + 1.5), level(0.0, L.SEAM - 0.6),
                            level(0.25, L.SEAM - 0.3)], mat, closed=True)
    groove = strip("groove", [level(0.25, L.SEAM - 0.3), level(1.3, L.SEAM - 0.3), level(1.3, L.SEAM + 0.3),
                              level(0.3, L.SEAM + 0.3)], mat, closed=True)
    heights = [L.SEAM + 0.9, low, PANEL_TOP, high, L.TOP - L.EDGE - 0.8, L.TOP - L.EDGE]
    rows = [level(0.3, L.SEAM + 0.3)] + [level(lean(z), z) for z in heights]
    for a in (22.5, 45.0, 67.5, 90.0):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        rows.append(level(L.LEAN + L.EDGE * (1 - c), L.TOP - L.EDGE * (1 - s), L.CORNER - L.EDGE * (1 - c)))

    def keep(r, i):
        (xa, ya), (xb, yb) = around[i], around[(i + 1) % count]
        z = (rows[r][0][2] + rows[r + 1][0][2]) / 2
        if i == count - 1:                                  # behind the frame, or the lid's back
            return False
        if max(ya, yb) < 1e-6 and max(abs(xa), abs(xb)) < wide - L.CORNER - 0.5 and r < 5:
            return r == 0 and max(abs(xa), abs(xb)) > PANEL_X           # the rest of the front is front_wall's
        return not (abs(xa) == abs(xb) == wide and y0 <= min(ya, yb) and max(ya, yb) <= y1 and low < z < high)
    upper = strip("upper", rows, mat, closed=True, keep=keep)
    under = flat("under", list(reversed(level(1.7, base))), mat)
    for part, tone in ((lower, "lower"), (groove, "line"), (upper, "case"), (under, "lower")):
        coloured(part, mat, PRINT, tone)
    return [lower, groove, upper, under, front_wall(mat, around, rows)], rows


def front_wall(mat, around, rows):
    """The upper shell's front round the panel's opening, with rows of points round it for the panel's shade."""
    along = [k for k, (x, y) in enumerate(around) if y < 1e-6 and abs(x) < L.WIDTH / 2 - L.CORNER - 0.5]
    left, right = along[0], along[-1]
    z0, z1 = rows[1][0][2], rows[5][0][2]
    outline = [(rows[1][left][0], z0), (-PANEL_X, z0), (-PANEL_X, PANEL_TOP), (PANEL_X, PANEL_TOP), (PANEL_X, z0)]
    outline += [(row[right][0], row[right][2]) for row in rows[1:6]]
    outline += [(rows[5][k][0], z1) for k in along[-2:0:-1]] + [(row[left][0], row[left][2]) for row in rows[5:1:-1]]
    sheet = Sheet()
    sheet.line(outline, lambda x, z: 0.0, closed=True)
    for d in (1.0, 2.5, 5.0, 8.5):
        a, b = PANEL_X + d, PANEL_TOP + d
        sheet.line(between((-a, z0 + 1.0), (-a, b), 9)[:-1] + between((-a, b), (a, b), 15) + between((a, b), (a, z0 + 1.0), 9)[1:],
                   lambda x, z: 0.0)
    sheet.fill(lambda x, z: inside(outline, x, z) and z > PANEL_TOP + 10.0, lambda x, z: 0.0, 9.0)
    wall = sheet.build("front", lambda x, z: inside(outline, x, z), mat, lambda x, z, d: (x, lean(z), z))
    return coloured(wall, mat, PRINT, "case")


def lens_line():
    """The lens's front edge, from its right end to its left."""
    half, front = L.LENS["half"], L.lid_front(L.LENS["half"]) - 0.8 * L.LID["gap"]
    sag = front - L.LENS["front"]
    r = (half * half + sag * sag) / (2 * sag)
    return [(x, L.LENS["front"] + r - math.sqrt(r * r - x * x)) for x in (half * (1 - k / 8) for k in range(17))]


def top(m, rows, gap):
    """The cube's top round the lid's opening, the buttons' holes and the lens in it."""
    mat, edge = m["case"], [(x, y) for x, y, _ in rows[-1]]
    around = edge + gap[1:-1]
    sheet = Sheet()
    sheet.line(around, lambda x, y: L.TOP, closed=True)
    holes = [ring(*L.BUTTONS[n], L.BUTTONS["hole"], 36) for n in ("power", "reset", "open")]
    for hole in holes:
        sheet.line(hole, lambda x, y: L.TOP, closed=True)
    lens = lens_line()
    ends = [min(range(len(gap)), key=lambda k, p=p: math.dist(gap[k], p)) for p in (lens[0], lens[-1])]
    lens = [gap[ends[0]]] + lens[1:-1] + [gap[ends[1]]]
    first = len(sheet.points)
    sheet.line(lens[1:-1], lambda x, y: L.TOP)
    start = len(edge) - 1                                   # the opening's points follow the edge's in the sheet
    sheet.edges += [(start + ends[0], first), (first + len(lens) - 3, start + ends[1])]
    sheet.fill(lambda x, y: inside(around, x, y) and not any(inside(h, x, y) for h in holes), lambda x, y: L.TOP, 7.0)
    part = sheet.build("top", lambda x, y: inside(around, x, y) and not any(inside(h, x, y) for h in holes), mat)
    printed(part, mat)
    within = lens + gap[ends[0] + 1:ends[1]][::-1]
    paint(part, mat, PRINT.swatch("lens"), lambda c, n, kind: inside(within, c.x, c.y))
    parts = [part]
    for hole in holes:
        wall = strip("hole", [[(x, y, z) for x, y in reversed(hole)] for z in (L.TOP - 4.0, L.TOP)], mat, closed=True)
        parts.append(coloured(wall, mat, PRINT, "gap"))
    return parts, within


# ---- Under the lid ---------------------------------------------------------------------------------------------------

def mirrored(right):
    """A closed outline, anticlockwise from above, from its right half listed from the front's middle to the back's."""
    return right + [(-x, y) for x, y in right[-2:0:-1]]


def floor_outline(out=0.0):
    """The floor's outline round the drive, `out` further out."""
    fine = smooth_outline(mirrored(L.FLOOR), per=2)
    return inset(fine, -out) if out else fine


def deck_outline():
    """The black drive's outline: round in front, square behind with a curved back, and its ear on the right."""
    (sx, sy), d = L.SPINDLE, L.DECK
    ex, ey, er = d["ear"]
    front = arc(sx, sy, d["r"], 180.0, 346.0, 34)
    ear = arc(sx + ex, ey, er, -28.0, 78.0, 12)
    r = (d["half"] ** 2 + (d["back"] - d["shoulder"]) ** 2) / (2 * (d["back"] - d["shoulder"]))
    behind = [(x, d["back"] - r + math.sqrt(r * r - x * x)) for x in (d["half"] * (1 - k / 5) for k in range(11))]
    side = sy + math.sqrt(d["r"] ** 2 - d["half"] ** 2)
    return front + ear + [(d["half"], ear[-1][1])] + behind + [(-d["half"], side)] + arc(sx, sy, d["r"], 136.0, 172.0, 7)


def well(m, gap, rows):
    """The opening's wall, the trench at its foot, the ridge round the floor, the drive and its spindle."""
    mat, w, back = m["case"], L.WELL, 146.0
    end = [row[-1] for row in rows[6:-1]]
    ends = [end, [(-x, y, z) for x, y, z in reversed(end)]]
    line = ends[0] + [(x, y, L.TOP) for x, y in gap] + ends[1]
    lip = strip("lip", [[(x, y, L.TOP - 3.0) for x, y, _ in line], line], mat)
    wall = strip("well_wall", [[(x, y, w["trench"]) for x, y, _ in line], [(x, y, L.TOP - 3.0) for x, y, _ in line]], mat)
    outer = [(SPLIT, back)] + [p for p in gap if p[1] < back] + [(-SPLIT, back)]
    floor, ridge, drive = floor_outline(), floor_outline(w["wide"]), deck_outline()
    parts = [(lip, "wall"), (wall, "inside"), (between_outlines("trench", outer, ridge, w["trench"], mat), "inside")]
    rise = [(ridge, w["trench"]), (ridge, w["ridge"] - 0.5), (floor_outline(w["wide"] - 0.4), w["ridge"]),
            (floor_outline(0.4), w["ridge"]), (floor, w["ridge"] - 0.5), (floor, w["floor"])]
    parts += [(strip("ridge", [[(x, y, z) for x, y in points] for points, z in rise], mat, closed=True), "inside"),
              (between_outlines("floor", floor, drive, w["floor"], mat), "inside"),
              (strip("deck_edge", [[(x, y, z) for x, y in drive] for z in (w["floor"], w["deck"])], mat, closed=True),
               "gap")]
    parts = [coloured(part, mat, PRINT, tone) for part, tone in parts]
    plate = Sheet()
    plate.line(drive, lambda x, y: w["deck"], closed=True)
    x0, x1, y0, y1 = L.DECK_VIEW
    uv = PRINT.uv("deck", x1 - x0, y1 - y0)
    plate = printed(plate.build("deck", lambda x, y: inside(drive, x, y), mat), mat, lambda co: uv(co.x - x0, y1 - co.y))
    return parts + [plate] + spindle(mat) + hinge(mat, back)


def between_outlines(name, outer, inner, z, mat):
    """A level floor at z between two outlines."""
    def on(x, y):
        return inside(outer, x, y) and not inside(inner, x, y)
    sheet = Sheet()
    for points in (outer, inner):
        sheet.line(points, lambda x, y: z, closed=True)
    sheet.fill(on, lambda x, y: z, 8.0)
    return sheet.build(name, on, mat)


def spindle(mat):
    """The hub the disc sits on, with its steel button."""
    h = L.WELL["spindle"] - L.WELL["deck"]
    hub = lathe("spindle", [(9.6, 0.0), (9.4, 1.0), (7.4, 1.6), (7.2, h - 1.8), (6.4, h - 0.9), (4.4, h - 0.7)], mat, 24)
    button = lathe("push", [(4.2, h - 1.4), (4.1, h - 0.1), (3.6, h), (0.0, h + 0.05)], mat, 24)
    for part, tone in ((hub, "black"), (button, "steel")):
        part.data.transform(Matrix.Translation((*L.SPINDLE, L.WELL["deck"])))
        coloured(part, mat, PRINT, tone)
    return [hub, button]


def hinge(mat, back):
    """Behind the well: the gutter down to the back's top edge, and the round covers over the lid's pin."""
    y, z = L.LID["hinge"]
    gutter = strip("gutter", [[(x, a, b) for x in (SPLIT, -SPLIT)] for a, b in
                              ((L.line_at([(p, q) for p, q in L.FACE], L.LEDGE["z"]) - 0.6, L.LEDGE["z"] - 0.2),
                               (155.0, 95.0), (back, 95.0), (back, L.WELL["trench"]))], mat)
    parts = [coloured(gutter, mat, PRINT, "gap")]
    x0, x1 = L.HINGES["x"]
    round_ = [(y, z - 4.0)] + [(y + L.HINGES["r"] * math.cos(math.radians(a)), z + L.HINGES["r"] * math.sin(math.radians(a)))
                               for a in range(-24, 121, 12)]
    for s in (-1, 1):
        cover = prism_x("hinge", round_, min(s * x0, s * x1), max(s * x0, s * x1), mat)
        parts.append(coloured(cover, mat, PRINT, "case"))
    return parts


# ---- The front panel -------------------------------------------------------------------------------------------------

def slot_outline(x, grow=0.0):
    """A memory card slot's outline: square above, its lower corners round."""
    z0, z1 = L.SLOTS["z"]
    half, r = L.SLOTS["half"] + grow, 2.4
    low = z0 - grow
    return (arc(x - half + r, low + r, r, 180.0, 270.0, 6) + arc(x + half - r, low + r, r, 270.0, 360.0, 6)
            + [(x + half, z1 + grow), (x - half, z1 + grow)])


def panel_place(x, z, depth):
    return (x, L.panel_y(z) + depth, z)


def panel(m):
    """The grey panel, its edges rounded, its ports' mouths and its slots' flaps in it."""
    mat, half, (z0, z1), r = m["case"], L.PANEL["half"], L.PANEL["z"], L.PANEL["round"]
    corners = rounded(0.0, (z0 + z1) / 2, 2 * half, z1 - z0, 2.2, 4)
    around = []
    for p in corners:                                       # points up the sides, along the curve
        if around and abs(around[-1][1] - p[1]) > 20.0:
            around += between(around[-1], p, 9)[1:-1]
        around.append(p)
    around += between(around[-1], around[0], 9)[1:-1]
    sheet = Sheet()
    for d, depth in ((0.0, r), (0.3 * r, 0.3 * r), (r, 0.0)):
        sheet.line(inset(around, d) if d else around, lambda x, z, depth=depth: depth, closed=True)
    mouths, gaps = [], []
    for x in L.PORTS["x"]:
        for reach, depth in ((L.PORTS["rim"], 0.0), (L.PORTS["r"] + 0.25, 0.3), (L.PORTS["r"], 0.9)):
            mouth = ring(x, L.PORTS["z"], reach, 36)
            sheet.line(mouth, lambda a, b, depth=depth: depth, closed=True)
        mouths.append(mouth)
    for x in L.SLOTS["x"]:
        lines = [slot_outline(x, g) for g in (0.0, -0.4, -0.45)]
        for points, depth in zip(lines, (0.0, 1.2, 0.12)):
            sheet.line(points, lambda a, b, depth=depth: depth, closed=True)
        gaps.append((lines[0], lines[2]))
    clear = [ring(x, L.PORTS["z"], L.PORTS["rim"], 24) for x in L.PORTS["x"]]
    sheet.fill(lambda x, z: abs(x) < half - 2.0 and z0 + 2.0 < z < z1 - 2.0 and not any(inside(c, x, z) for c in clear),
               lambda x, z: 0.12 if any(inside(door, x, z) for _, door in gaps) else 0.0, 6.0)
    face = sheet.build("panel", lambda x, z: inside(around, x, z) and not any(inside(h, x, z) for h in mouths), mat,
                       panel_place)
    printed(face, mat, FRONT)
    paint(face, mat, PRINT.swatch("panel_gap"), lambda c, n, kind: any(
        inside(edge, c.x, c.z) and not inside(door, c.x, c.z) for edge, door in gaps))
    rim = strip("panel_side", [[(x, 2.0, z) for x, z in around], [panel_place(x, z, r) for x, z in around]], mat,
                closed=True)
    tray = strip("panel_gap", [[(x, 2.0, z) for x, z in inset(around, -0.6)], [(x, 2.0, z) for x, z in around]], mat,
                 closed=True)
    return [face, coloured(rim, mat, PRINT, "panel"), coloured(tray, mat, PRINT, "line")] + ports(mat, mouths)


def ports(mat, mouths):
    """The ports' bores: grey down to a black ring, and the socket in it, flat on top, with its middle."""
    parts, deep = [], L.panel_y(L.PORTS["z"]) + L.PORTS["depth"]
    for x, mouth in zip(L.PORTS["x"], mouths):
        z, r = L.PORTS["z"], L.PORTS["hole"]
        hole = [(a, min(b, z + 0.72 * r)) for a, b in ring(x, z, r, 36)]
        bore = strip("bore", [[(a, deep, b) for a, b in reversed(mouth)],
                              [panel_place(a, b, 0.9) for a, b in reversed(mouth)]], mat, closed=True)
        collar = strip("collar", [[(a, deep, b) for a, b in mouth], [(a, deep, b) for a, b in hole]], mat, closed=True)
        tube = strip("tube", [[(a, deep + 7.0, b) for a, b in reversed(hole)], [(a, deep, b) for a, b in reversed(hole)]],
                     mat, closed=True)
        end = flat("socket", [(a, deep + 7.0, b) for a, b in hole], mat)
        plug = box("contacts", x - 2.6, x + 2.6, deep + 1.4, deep + 7.0, z - 3.0, z + 1.4, mat)
        for part, tone in ((bore, "bore"), (collar, "ring"), (tube, "black"), (end, "socket"), (plug, "ring")):
            parts.append(coloured(part, mat, PRINT, tone))
    return parts


# ---- The sides -------------------------------------------------------------------------------------------------------

def vents(m, s):
    """A side's grid of square vents, each a tube to the dark inside."""
    mat, v = m["case"], L.VENTS
    y0, y1, low, high = VENT_BAND
    wide = L.WIDTH / 2

    def place(y, z, depth=0.0):
        return (s * (wide - lean(z) - depth), y, z)
    sheet = Sheet()
    sheet.line([(y0, low), (y1, low), (y1, PANEL_TOP), (y1, high), (y0, high), (y0, PANEL_TOP)], lambda y, z: 0.0,
               closed=True)
    pitch = [(b - a - v["hole"]) / (v["count"] - 1) for a, b in (v["y"], v["z"])]
    holes, parts = [], []
    for i in range(v["count"]):
        for j in range(v["count"]):
            a, b = v["y"][0] + pitch[0] * i, v["z"][0] + pitch[1] * j
            hole = [(a, b), (a + v["hole"], b), (a + v["hole"], b + v["hole"]), (a, b + v["hole"])]
            holes.append(hole)
            sheet.line(hole, lambda y, z: 0.0, closed=True)
            rows = [[place(y, z, d) for y, z in hole] for d in (v["depth"], 0.0)]
            tube = strip("vent", rows, mat, closed=True)
            if s > 0:
                tube.data.flip_normals()
            parts.append(coloured(tube, mat, PRINT, "inside"))
    grid = sheet.build("grid", lambda y, z: not any(h[0][0] < y < h[1][0] and h[0][1] < z < h[2][1] for h in holes), mat,
                       place, flip=s < 0)
    dark = [place(y, z, v["depth"]) for y, z in ((y0, low), (y1, low), (y1, high), (y0, high))]
    return parts + [coloured(grid, mat, PRINT, "case"),
                    coloured(flat("dark", dark if s > 0 else dark[::-1], mat), mat, PRINT, "vent")]


def shelf(mat, s):
    """The crescent shelf under a side's vents."""
    (y0, y1), out, (wall, edge) = L.SHELF["y"], L.SHELF["out"], L.SHELF["top"]
    rows = [[], [], [], [], []]
    for k in range(25):
        t = 2 * k / 24 - 1
        y, reach = (y0 + y1) / 2 + t * (y1 - y0) / 2, out * (1 - t * t)
        x = L.WIDTH / 2 - 0.05
        spots = ((-0.3, L.SEAM + 0.2), (reach - 0.25, L.SHELF["low"]), (reach, L.SHELF["low"] + 0.5),
                 (reach, wall + (edge - wall) * (1 - t * t) - 0.35), (max(0.0, reach - 0.5), wall + (edge - wall) * (1 - t * t)))
        for row, (d, z) in zip(rows, spots):
            row.append((s * (x + d), y, z))
    rows.append([(s * (L.WIDTH / 2 - 0.5), y, wall) for _, y, _ in rows[0]])
    part = strip("shelf", rows, mat)
    if s < 0:
        part.data.flip_normals()
    return coloured(part, mat, PRINT, "case")


def ribbon(mat, s, points, width=0.7):
    """A dark line on a side of the lower shell through (y, z) points: a door's edge."""
    x, half = s * (L.WIDTH / 2 + 0.05), width / 2
    left, right = [], []
    for k, p in enumerate(points):
        a, b = Vector(points[max(k - 1, 0)]), Vector(points[min(k + 1, len(points) - 1)])
        way = (b - a).normalized()
        left.append((x, p[0] - way.y * half, p[1] + way.x * half))
        right.append((x, p[0] + way.y * half, p[1] - way.x * half))
    part = strip("door_line", [right, left], mat)
    if s < 0:
        part.data.flip_normals()
    return coloured(part, mat, PRINT, "line")


def sides(m):
    """Both sides' vents and shelves, the two port doors' edges on the right and the round one's on the left."""
    mat = m["case"]
    parts = [p for s in (-1, 1) for p in vents(m, s) + [shelf(mat, s)]]
    foot = L.BASE + 0.4
    for (a, b), (c, d), z in L.DOORS:
        parts.append(ribbon(mat, 1, [(c, foot), (a, z - 1.0), (a + 1.0, z), (b - 1.0, z), (b, z - 1.0), (d, foot)]))
    y, r = L.HATCH["y"], L.HATCH["r"]
    parts.append(ribbon(mat, -1, arc(y, L.BASE + 0.2, r, 180.0, 0.0, 19)))
    return parts


# ---- The back --------------------------------------------------------------------------------------------------------

def face_y(z):
    return L.line_at(L.FACE, z)


def back(m):
    """The frame standing out of the back, the door in it, its recess with the connectors, and the handle."""
    mat, half, step = m["case"], L.LEDGE["half"], L.LEDGE["z"]
    right = [(x, z) for z, x in L.FRAME]
    right = [right[0], *right[1:3]] + between(right[2], right[3], 5)[1:] + [right[4], (half + 0.8, right[4][1] + 0.2),
                                                                         (half, step)]
    around = right + [(0.0, step)] + [(-x, z) for x, z in reversed(right)]           # anticlockwise in (x, z)
    r, (z0, z1), floor = L.RECESS["half"], L.RECESS["z"], L.RECESS["floor"]
    hole = rounded(0.0, (z0 + z1) / 2, 2 * r, z1 - z0, 3.0, 4)
    low = [(x, z + (1.4 if z < 30.0 else 0.0)) for x, z in inset(hole, 1.5)]

    def place(x, z, depth):
        return (x, face_y(z) - depth, z)
    sheet = Sheet()
    for d, depth in ((0.0, 1.3), (0.4, 0.4), (1.3, 0.0)):
        sheet.line(inset(around, d) if d else around, lambda x, z, depth=depth: depth, closed=True)
    sheet.line(hole, lambda x, z: 0.5, closed=True)
    sheet.line(inset(hole, -0.8), lambda x, z: 0.0, closed=True)
    sheet.line([(-L.DOOR[1][0], L.SEAM + 0.5), (-r - 2.0, L.SEAM + 0.5)], lambda x, z: 0.0)
    sheet.line([(r + 2.0, L.SEAM + 0.5), (L.DOOR[1][0], L.SEAM + 0.5)], lambda x, z: 0.0)
    keep = inset(around, 2.4)
    sheet.fill(lambda x, z: inside(keep, x, z) and not inside(inset(hole, -2.0), x, z), lambda x, z: 0.0, 8.0)
    face = sheet.build("back", lambda x, z: inside(around, x, z) and not inside(hole, x, z), mat, place, flip=True)
    walls = strip("recess", [[(x, floor, z) for x, z in low], [place(x, z, 0.5) for x, z in hole]], mat, closed=True)
    bed = flat("recess_floor", [(x, floor, z) for x, z in reversed(low)], mat)
    for part in (face, bed):
        printed(part, mat, BEHIND)
    rim = strip("frame_side", [[place(x, z, 1.3) for x, z in around], [(x, 151.0, z) for x, z in around]], mat,
                closed=True)
    return [face, bed, coloured(walls, mat, PRINT, "case"), coloured(rim, mat, PRINT, "case")] + handle(mat)


def handle(mat):
    """The handle: its section swept round half a ring, out of the frame and back into it."""
    turn = L.HANDLE["turn"]
    angles = [turn + (180.0 - 2 * turn) * k / 32 for k in range(33)]
    rings = [[(r * math.cos(math.radians(a)), L.HANDLE["y"] + r * math.sin(math.radians(a)), z)
              for r, z in L.HANDLE["section"]] for a in angles]
    part = coloured(solid("handle", rings, mat), mat, PRINT, "handle")
    paint(part, mat, PRINT.swatch("handle_low"), lambda c, n, kind: n.z < -0.6)
    return [part]


def feet(mat):
    """The two rubber feet wrapped round the front's lower edge, and the two ridges under the back."""
    (x0, x1), (y0, y1), out = L.FEET["x"], L.FEET["y"], []
    a, b, c, d = L.FEET["back"]
    for s in (-1, 1):
        foot = box("foot", min(s * x0, s * x1), max(s * x0, s * x1), y0, y1, 0.0, L.FEET["top"], mat)
        bevel(foot, 0.9, segments=2)
        ridge = box("ridge", min(s * a, s * b), max(s * a, s * b), c, d, 0.0, L.BASE + 0.2, mat)
        out += [coloured(foot, mat, PRINT, "foot"), coloured(ridge, mat, PRINT, "lower")]
    return out


# ---- The lid and the moving parts ------------------------------------------------------------------------------------

def lid_z(x, y):
    """The lid's top: level, rounded over at its back."""
    d = max(0.0, y - (L.LID["back"] - L.EDGE))
    return L.TOP - L.EDGE + math.sqrt(max(0.0, L.EDGE ** 2 - d * d))


def lid_top(m, outline):
    """The lid's top face, with the window let into it."""
    mat, edge = m["case"], inset(outline, 0.4)
    sheet = Sheet()
    sheet.line(edge, lid_z, closed=True)
    for part in (0.45, 0.75, 1.0):                          # rows over its back's rounding
        y = L.LID["back"] - part * L.EDGE
        sheet.line(between((-L.LID["half"] + 1.4, y), (L.LID["half"] - 1.4, y), 9), lid_z)
    (cx, cy), r = L.WINDOW["at"], L.WINDOW["r"]
    rim, pane = ring(cx, cy, r + 0.35, 72), ring(cx, cy, r, 72)
    sheet.line(rim, lid_z, closed=True)
    sheet.line(pane, lambda x, y: L.TOP - 0.5, closed=True)
    sheet.fill(lambda x, y: inside(edge, x, y) and not inside(rim, x, y) and y < L.LID["back"] - 4.0, lid_z, 9.0)
    face = sheet.build("lid", lambda x, y: inside(edge, x, y) and not inside(pane, x, y), mat)
    printed(face, mat)
    paint(face, mat, PRINT.swatch("line"), lambda c, n, kind: inside(rim, c.x, c.y))
    uv = MEDIA.uv("window", 2 * r, 2 * r)
    glass = solid("window", [[(x, y, z) for x, y in points] for points, z in
                             ((pane, L.TOP - 0.6), (pane, L.TOP - 0.1), (ring(cx, cy, r - 0.3, 72), L.TOP + 0.05))],
                  m["gloss"])
    printed(glass, m["gloss"], lambda co: uv(co.x - cx + r, r + cy - co.y))
    return [face, glass]


def skirt(m):
    """Under the lid: the block that reaches down into the trench round the disc, a shallow dish in it for the disc, its
    holder, and its sticker."""
    mat, high, (out, wall, low) = m["case"], L.TOP - L.LID["thick"] - 1.4, L.WELL["skirt"]
    outer = [(x, min(y, 131.0 + 0.02 * abs(x))) for x, y in floor_outline(out)]
    inner = [(x, min(y, 129.0)) for x, y in floor_outline(out - wall)]
    dish = low + 6.4                                        # it clears the ridge and the disc
    rows = [[(x, y, z) for x, y in points] for points, z in ((inner, dish), (inner, low), (outer, low), (outer, high))]
    boss = lathe("holder", [(0.01, 0.0), (9.0, 0.0), (13.0, 1.6), (13.0, 2.2)], mat, 24)
    boss.data.transform(Matrix.Translation((*L.SPINDLE, dish - 1.8)))
    bed = Sheet()
    bed.line(inner, lambda x, y: dish, closed=True)
    bed.fill(lambda x, y: inside(inner, x, y), lambda x, y: dish, 12.0)
    parts = [strip("skirt", rows, mat, closed=True),
             bed.build("dish", lambda x, y: inside(inner, x, y), mat, flip=True), boss]
    parts = [coloured(part, mat, PRINT, "case") for part in parts]
    front = sorted((x, y) for x, y in outer if y < 40.0 and abs(x) < 34.0)
    xs = [-20.0 + 5.0 * k for k in range(9)]
    label = strip("sticker", [[(x, L.line_at(front, x) - 0.15, z) for x in xs] for z in (low + 1.2, high - 0.6)], mat)
    uv, tall = PRINT.uv("sticker", 40.0, 1.0), high - low - 1.8
    parts.append(printed(label, mat, lambda co: uv(co.x + 20.0, (high - 0.6 - co.z) / tall)))
    return parts


def lid(m):
    """The lid, one piece, its origin on its pin."""
    mat, outline = m["case"], lid_line(0.0, L.LID["back"])[::-1]              # anticlockwise from above

    def row(d, drop):
        return [(x, y, lid_z(*outline[k]) - drop) for k, (x, y) in enumerate(inset(outline, d) if d else outline)]
    thick = L.LID["thick"]
    edge = strip("lid_edge", [row(0.0, thick), row(0.0, 0.4), row(0.12, 0.12), row(0.4, 0.0)], mat, closed=True)
    under = flat("lid_under", list(reversed([(x, y, L.TOP - thick - 1.4) for x, y in outline])), mat)
    lip = strip("lid_lip", [[(x, y, L.TOP - thick - 1.4) for x, y in outline], row(0.0, thick)], mat, closed=True)
    half, low = L.LID["tab"]
    tab = box("tab", -half, half, L.LID["back"] - 1.6, L.LID["back"] - 0.1, low, L.TOP - 2.4, mat)
    for part, tone in ((edge, "case"), (under, "inside"), (lip, "case"), (tab, "case")):
        coloured(part, mat, PRINT, tone)
    return [smoothed(p) for p in lid_top(m, outline) + [edge, under, lip, tab] + skirt(m)]


def buttons(m):
    """The three buttons, each with where it goes, and the lens lit: the lens's shape, just over it."""
    mat, r = m["case"], L.BUTTONS["r"]
    shapes = dict(power=([(r, -4.0), (r, 0.1), (r - 0.3, 0.5), (r - 1.0, 0.7), (0.0, 0.8)], "grey"),
                  reset=([(r, -4.0), (r, -0.25), (r - 0.35, 0.05), (r - 0.9, 0.1), (0.0, 0.12)], "case"),
                  open=([(r, -4.0), (r, -0.25), (r - 0.35, 0.05), (r - 0.9, 0.1), (4.9, 0.1), (4.2, -0.05), (2.6, -0.6),
                         (0.0, -0.85)], "case"))
    return {n: (coloured(lathe(n, profile, mat, 40), mat, PRINT, tone), Vector((*L.BUTTONS[n], L.TOP)))
            for n, (profile, tone) in shapes.items()}


def light(m, within):
    """The lens lit, its origin at its middle."""
    at = Vector((0.0, L.LENS["front"] + 2.0, L.TOP))
    sheet, mat = Sheet(), m["case"]
    sheet.line(within, lambda x, y: L.TOP + 0.08, closed=True)
    part = coloured(sheet.build("light", lambda x, y: inside(within, x, y), mat), mat, PRINT, "lit")
    part.data.transform(Matrix.Translation(-at))
    return part, at


def game_disc(m):
    """The disc, its middle at its origin, its label up."""
    r, t = L.DISC["r"], L.DISC["thickness"]
    part = disc("disc", 0.0, 0.0, r, -t / 2, t / 2, m["gloss"], 56)
    label, data = MEDIA.uv("disc", 2 * r, 2 * r), MEDIA.uv("data", 2 * r, 2 * r)
    paint(part, m["gloss"], lambda co: label(co.x + r, r - co.y), lambda c, n, kind: n.z > -0.9)
    paint(part, m["gloss"], lambda co: data(co.x + r, r + co.y), lambda c, n, kind: n.z <= -0.9)
    return part


# ---- The controller's cable ------------------------------------------------------------------------------------------

def cable(m, points):
    """The controller's cable: a tube along a smooth path through points."""
    path, mat = [Vector(p) for p in curve(points, n=9)], m["case"]
    rows, normal = [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(path):
        tangent = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        normal = (normal - tangent * normal.dot(tangent)).normalized()
        side = tangent.cross(normal)
        rows.append([p + (normal * math.cos(a) + side * math.sin(a)) * 2.1 for a in [2 * math.pi * j / 12 for j in range(12)]])
    return coloured(solid("cable", rows, mat), mat, PRINT, "cable")


def lead(m, start, way):
    """The plug in the first port, and the cable to it from the controller's back."""
    x, z = L.PORTS["x"][0], L.PORTS["z"]
    paints = [lambda o, tone=tone: coloured(o, m["case"], PRINT, tone) for tone in ("case", "ring", "cable")]
    parts, end, out = plugs.place(*plugs.gamecube(*paints), m["case"], Vector((x, L.panel_y(z), z)), (0.0, -1.0, 0.0))
    path = [start, start + way * 12.0] + L.PAD["lead"] + [end + out * 12.0, end]
    return [smoothed(p) for p in parts + [cable(m, path)]]


# ---- The focused clip ------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    """A press at f0: down in two frames, held, back up in three."""
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


PRESSES = dict(open=(8, 184), power=(66, 228), a=(86, 100, 114, 150), b=(128,))


def lid_angle(f):
    open_ = L.LID["open"]
    start, shut = (10, 50) if f < 186 else (186, 216)
    if f < shut:
        return open_ * back_out(phase(f, start, start + 12), 1.2)
    return open_ * (1 - smooth(phase(f, shut, shut + 10))) + min(0.0, wobble(f, shut + 10, 1.2, period=8.0, decay=3.0))


def disc_pose(f):
    """The disc: shows in front of the open lid, tipped a little towards the viewer, slides in under it onto the spindle,
    spins; later slides back out and goes."""
    if f < 22 or f >= 214:
        return Pose(scale=HIDDEN)
    out = 1 - smooth(phase(f, 28, 46)) if f < 100 else ease_out(phase(f, 199, 210))
    scale = max(HIDDEN, back_out(phase(f, 22, 30))) if f < 100 else max(HIDDEN, 1 - ease_in(phase(f, 207, 214)))
    x, y, z = L.DISC["away"]
    spin = -30.0 * (min(f, 198) - 46) if f >= 46 else 0.0
    return Pose(x=x * out, y=y * out, z=z * out, pitch=L.DISC["tip"] * smooth(min(1.0, out * 1.8)), spin=spin, scale=scale)


def timeline(f):
    on = 68 <= f < 230
    poses = {"lid": Pose(pitch=lid_angle(f)), "disc": disc_pose(f), "light": Pose() if on else Pose(z=-SINK)}
    for name, frames in PRESSES.items():
        poses[name] = Pose(z=-(1.4 if name in ("open", "power") else 1.8) * max(tap(f, f0) for f0 in frames))
    t = phase(f, 80, 140)                                   # the stick circles twice; the C stick flicks right and back
    reach, angle = 18.0 * math.sin(math.pi * t), 4 * math.pi * t
    poses["stick"] = Pose(pitch=reach * math.cos(angle), roll=reach * math.sin(angle))
    poses["c"] = Pose(roll=math.sin(math.pi * phase(f, 158, 168)) * 18.0)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def paints(images):
    """The materials, and what gamecube_pad.py paints the controller with."""
    atlases = {n: bpy.data.images.load(os.path.join(images, f"gamecube_{n}.png")) for n in ("print", "media")}
    m = {name: material(name, L.COLOURS["print"], r, atlases["print" if name == "case" else "media"])
         for name, r in ROUGHNESS.items()}
    x0, x1, y0, y1 = L.PAD_VIEW
    uv = MEDIA.uv("pad", x1 - x0, y1 - y0)
    m["pad_uv"] = lambda co: uv(co.x - x0, y1 - co.y)
    m["tone"] = lambda part, tone: coloured(part, m["case"], PRINT, tone)
    return m


def console(m):
    """The console: the set's parts, their shade baked, and its moving ones, each (object, place)."""
    walls, rows = shell(m)
    gap = lid_line(L.LID["gap"], rows[-1][-1][1])
    faces, within = top(m, rows, gap)
    case = [smoothed(p) for p in walls + faces + panel(m) + sides(m) + back(m) + feet(m["case"])]
    inner = [smoothed(p) for p in well(m, gap, rows)]
    cover, keys = lid(m), buttons(m)
    reset, where = keys.pop("reset")
    reset.data.transform(Matrix.Translation(where))
    case.append(smoothed(reset))
    shade(case, case + inner + cover, ground=0.0, reach=26.0)
    shade(inner, case + inner, reach=18.0, strength=0.6)    # as it is with the lid open, the only time it shows
    shade(cover, cover, reach=14.0, strength=0.6)
    whole = join(cover, "lid")
    pin = Vector((0.0, *L.LID["hinge"]))
    whole.data.transform(Matrix.Translation(-pin))
    keys["light"] = light(m, within)
    keys["disc"] = (game_disc(m), Vector((*L.SPINDLE, L.WELL["deck"] + 2.6)))
    for part, _ in keys.values():
        smoothed(part)
        shade([part], [part], strength=0.0)
    keys["lid"] = (whole, pin)
    return case + inner, keys


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = paints(images)
    case, moving = console(m)
    pad, sticks, start, way = gamecube_pad.controller(m)
    small = lead(m, start, way)
    shade(small, small, strength=0.0)
    moving.update(sticks)
    whole = join(case + pad + small, "gc")
    finish("gc", whole, moving, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "GameCube", shaded=True)


if __name__ == "__main__":
    main()
