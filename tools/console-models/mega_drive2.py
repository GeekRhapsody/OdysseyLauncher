"""The Mega Drive II (the Genesis 2, and Japan's Mega Drive 2), for the Mega-CD's cards (mega_cd.py), built in Blender from its
measurements (mega_drive2_layout.py). build() gives its parts that never move and those that do, each where it stands.

Its top is rings that go round it, rolling from the wall up to the deck, and inside them one sheet: the deck, the crease, the step
and the face. Let into the sheet are the oval (its groove, the glossy ring, the dome, the slot's hollow and door), the badge's plate,
the trough with its glossy bar and buttons, and the vent, whose ribs stand in a hollow over the back's edge. KINDS has what differs by
region: the colours of the door and buttons, the door's shape, and Japan's sliding POWER switch.
"""

import math

import bmesh
from mathutils import Matrix, Vector

import mega_drive2_layout as L
from amiga import paint
from card import coloured
from mega_drive import ring_of, stadium
from mega_drive_cartridge import box, join, new_object
from relief import Sheet, distance, inside, strip
from saturn import inset

KINDS = {                                    # the door, POWER and RESET: swatches
    "megacd": dict(door="body", power="red", reset="red"),
    "segacd": dict(door="body", power="gloss", reset="gloss"),
    "megacdjp": dict(door="maroon", power="pale", reset="blue"),
}
ANGLES = (0.0, 14.0, 28.0, 38.0, 48.0, 57.0, 66.0, 74.0, 82.0, 90.0)     # the top edge's round, in degrees up from the wall
SIDES = (-66.0, -50.0, -34.0, -18.0, 0.0, 30.0, 60.0)

everywhere = lambda c, n, kind: True  # noqa: E731


def plan():
    """The outline anticlockwise from the front's left corner: each point's place, and the inward normals it moves along with how
    big the round is there."""
    r, (cx, cy) = L.ROLL, L.CUT
    slant = Vector((cy - L.FRONT, cx - L.HALF)).normalized()          # square to the right cut corner, outwards
    front, right, back = ((0.0, 1.0), r["front"]), ((-1.0, 0.0), r["side"]), ((0.0, -1.0), r["back"])
    left, cut_r, cut_l = ((1.0, 0.0), r["side"]), ((-slant.x, -slant.y), r["side"]), ((slant.x, -slant.y), r["side"])
    p, v = L.PORTS["half"], L.VENT["half"]
    out = [((-cx, L.FRONT), (cut_l, front))]
    out += [((x, L.FRONT), (front,)) for x in (-p, -10.0, 10.0, p)]
    out += [((cx, L.FRONT), (front, cut_r)), ((L.HALF, cy), (cut_r, right))]
    out += [((L.HALF, y), (right,)) for y in SIDES]
    corner = []
    for k in range(7):
        a = math.pi / 2 * k / 6
        n, t = (-math.cos(a), -math.sin(a)), k / 6
        corner.append(((L.HALF - L.CORNER + L.CORNER * math.cos(a), L.BACK - L.CORNER + L.CORNER * math.sin(a)),
                       ((n, r["side"] + (r["back"] - r["side"]) * t),)))
    out += corner + [((x, L.BACK), (back,)) for x in (v, -v)]
    out += [((-x, y), tuple(((-n[0], n[1]), d) for n, d in ways)) for (x, y), ways in reversed(corner)]
    out += [((-L.HALF, y), (left,)) for y in reversed(SIDES)] + [((-L.HALF, cy), (left, cut_l))]
    return out


PLAN = plan()


def moved(point, share):
    """A point of the plan moved in by a share of each round's size: where its edges, both moved, meet."""
    (x, y), ways = point
    if len(ways) == 1:
        (nx, ny), r = ways[0]
        return x + nx * r * share, y + ny * r * share
    ((ax, ay), ra), ((bx, by), rb) = ways
    det = ax * by - ay * bx
    da, db = ra * share, rb * share
    return x + (da * by - db * ay) / det, y + (ax * db - bx * da) / det


def round_z(point, angle):
    """The height of the top edge's round over a point of the plan."""
    (x, y), ways = point
    r = max(d for _, d in ways)
    if len(ways) == 1 and ways[0][0][1] == 0.0:                       # along the sides, the nose's round dies out backwards
        r += (L.ROLL["front"] - r) * min(1.0, max(0.0, (-50.0 - y) / 45.0))
    px, py = moved(point, 1.0 - math.cos(angle))
    top = L.face_z(px, py) if y == L.FRONT else L.deck_z(px, py)
    return max(L.SEAM[1], top - r * (1.0 - math.sin(angle)))


def edge(m, atlas):
    """The top half's wall and its round, with the ports' and the vent's gaps, and the seam under it."""
    rows = [[(x, y, L.SEAM[1]) for (x, y), _ in PLAN]]
    for a in ANGLES:
        a = math.radians(a)
        rows.append([(*moved(p, 1.0 - math.cos(a)), round_z(p, a)) for p in PLAN])
    ports = {k for k, ((x, y), _) in enumerate(PLAN) if y == L.FRONT and -L.PORTS["half"] <= x < L.PORTS["half"]}
    vent = next(k for k, ((x, y), _) in enumerate(PLAN) if y == L.BACK and x == L.VENT["half"])
    wall = strip("edge", rows, m["satin"], closed=True, keep=lambda r, k: not (k == vent and r > 0) and not (k in ports and r < 3))
    seam = [(x, y) for (x, y), _ in PLAN]
    groove = strip("seam", [[(x, y, z) for x, y in inset(seam, d)] for d, z in ((0.05, L.SEAM[0]), (0.9, L.SEAM[0]), (0.9, L.SEAM[1]),
                                                                                (0.05, L.SEAM[1]))],
                   m["satin"], closed=True, keep=lambda r, k: k not in ports)
    return [coloured(wall, m["satin"], atlas, "body"), coloured(groove, m["satin"], atlas, "dark")]


def bottom(m, atlas):
    """The bottom half: its wall, its rounded foot and the pan under it."""
    seam = [(x, y) for (x, y), _ in PLAN]
    rows = [[(x, y, z) for x, y in (inset(seam, d) if d else seam)] for d, z in ((12.0, 1.0), (8.0, 3.0), (2.8, 6.8), (0.9, 9.4), (0.0, 12.4),
                                                                                 (0.0, L.SEAM[0]))]
    ports = {k for k, ((x, y), _) in enumerate(PLAN) if y == L.FRONT and -L.PORTS["half"] <= x < L.PORTS["half"]}
    wall = strip("bottom", rows, m["satin"], closed=True, keep=lambda r, k: not (k in ports and r == 4))
    under = Sheet()
    under.line([p[:2] for p in rows[0]], lambda x, y: rows[0][0][2], closed=True)
    pan = under.build("pan", lambda x, y: inside([p[:2] for p in rows[0]], x, y), m["satin"], flip=True)
    return [coloured(p, m["satin"], atlas, "body") for p in (wall, pan)]


# ---- The top's sheet ---------------------------------------------------------------------------------------------------

def step_line():
    """The step's foot on the face, right half, from the badge's side to where it meets the crease."""
    wide, end = L.STEP
    out = []
    for x, y in L.CREASE:
        if 30.3 <= x < end:
            out.append((x, y - wide * min(1.0, (end - x) / 26.0)))
    return out + [(79.4, -32.0)]


def badge_edge():
    """The right half of the badge's outline, from its foot up; its top is the crease."""
    (fx, fy), r, top = L.BADGE["foot"], L.BADGE["r"], L.BADGE["top"]
    foot = step_line()[0]
    side = lambda y: fx + (top - fx) * (y - fy) / (foot[1] + L.STEP[0] - fy)  # noqa: E731
    bend = [(fx - r + r * math.sin(a), fy + r - r * math.cos(a)) for a in (math.pi / 2 * k / 4 for k in range(5))]
    return bend[:-1] + [(side(fy + r), fy + r), (side(foot[1]), foot[1])] + [p for p in reversed(L.CREASE) if 0.0 < p[0] <= top]


def ordered(points):
    """A closed outline's points anticlockwise from the lowest left, for one made of two mirrored halves."""
    middle = Vector((0.0, sum(y for _, y in points) / len(points)))
    return sorted(points, key=lambda p: math.atan2(p[1] - middle.y, p[0]))


def sheet_top(m, atlas):
    """The top inside the round: the deck, the step and the face, but for what is let into it."""
    rim = [moved(p, 1.0) for p in PLAN]
    vent = next(k for k, ((x, y), _) in enumerate(PLAN) if y == L.BACK and x == L.VENT["half"])
    half, vy = L.VENT["half"], L.VENT["y"]
    dip = [(half, vy + 2.6), (half - 0.8, vy + 0.8), (half - 2.6, vy)] + [(half - half * k / 4, vy) for k in range(1, 8)] + [
        (-half + 2.6, vy), (-half + 0.8, vy + 0.8), (-half, vy + 2.6)]
    outline = rim[:vent + 1] + dip + rim[vent + 1:]
    right = badge_edge()
    badge = ordered([(-x, y) for x, y in right] + right + [(0.0, L.CREASE[0][1])])
    trough = stadium(0.0, sum(L.TROUGH["y"]) / 2, 2 * L.TROUGH["half"], L.TROUGH["y"][1] - L.TROUGH["y"][0], 8)
    oval = L.oval(L.RIM)
    sheet = Sheet()
    front = {k for k, ((_, y), _) in enumerate(PLAN) if y == L.FRONT}
    heights = [L.face_z(*p) if k in front else L.deck_z(*p) for k, p in enumerate(rim)]
    sheet.line(outline, heights[:vent + 1] + [L.deck_z(*p) for p in dip] + heights[vent + 1:], closed=True)
    sheet.line(badge, lambda x, y: L.face_z(x, y) if y < -28.8 or abs(x) > 30.31 else L.deck_z(x, y), closed=True)
    sheet.line(trough, L.face_z, closed=True)
    sheet.line(oval, L.deck_z, closed=True)
    corner = (rim[next(k for k, ((x, y), _) in enumerate(PLAN) if x == L.CUT[0])])
    foot = step_line()
    for side in (-1, 1):
        half_ = [(side * x, y) for x, y in L.CREASE if x >= L.BADGE["top"]]
        half_[-1] = (side * corner[0], corner[1])
        sheet.line(half_, L.deck_z)
        sheet.line([(side * x, y) for x, y in foot], [L.face_z(x, y) for x, y in foot[:-1]] + [L.deck_z(*foot[-1])])
        for t in (0.28, 0.5, 0.72):                        # the step's S-curve
            rise = [(x, y + t * L.STEP[0] * min(1.0, (L.STEP[1] - x) / 26.0)) for x, y in foot if x < 73.0]
            rise[0] = (rise[0][0] + 0.5, rise[0][1])
            sheet.line([(side * x, y) for x, y in rise], L.step_z)
    in_step = lambda x, y: inside(STEP_LEFT if x < 0 else STEP_RIGHT, x, y)  # noqa: E731
    keep = lambda x, y: inside(outline, x, y) and not any(inside(h, x, y) for h in (badge, trough, oval))  # noqa: E731
    sheet.fill(lambda x, y: keep(x, y) and not in_step(x, y), L.top_z, 11.0)
    lines = sheet.segments()
    for d in (1.6, 4.6):                                   # rows round the oval, so the shade there is smooth
        for x, y in L.oval((L.RIM[0] + d, L.RIM[1] + d), 56):
            if keep(x, y) and not L.on_face(x, y) and distance(lines, x, y) > 1.3:
                sheet.points.append(Vector((x, y)))
                sheet.heights.append(L.deck_z(x, y))
    return coloured(sheet.build("top", keep, m["satin"]), m["satin"], atlas, "body"), badge, trough


def step_area(side):
    foot = step_line()
    top = [p for p in L.CREASE if L.BADGE["top"] <= p[0] <= 79.4]
    return [(side * x, y) for x, y in top + foot[-2::-1]]


STEP_LEFT, STEP_RIGHT = step_area(-1), step_area(1)


def patch(name, view, height, over, mat, atlas, step=9.0, rows=()):
    """A printed patch lying on a surface: view, its left, right, front and back; over, how far off the surface; rows, more lines
    across it (y) for where the surface is rounder."""
    x0, x1, y0, y1 = view
    sheet = Sheet()
    across, along_ = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    edge_ = [(x0 + (x1 - x0) * k / across, y0) for k in range(across)] + [(x1, y0 + (y1 - y0) * k / along_) for k in range(along_)]
    edge_ += [(x1 - (x1 - x0) * k / across, y1) for k in range(across)] + [(x0, y1 - (y1 - y0) * k / along_) for k in range(along_)]
    up = lambda x, y: height(x, y) + over  # noqa: E731
    sheet.line(edge_, up, closed=True)
    for y in rows:
        sheet.line([(x0 + (x1 - x0) * k / across, y) for k in range(across + 1)], up)
    sheet.fill(lambda x, y: x0 < x < x1 and max(rows, default=y0) < y < y1, up, step)
    part = sheet.build(name, lambda x, y: x0 < x < x1 and y0 < y < y1, mat)
    uv = atlas.uv(name, x1 - x0, y1 - y0)
    paint(part, mat, lambda co: uv(co.x - x0, y1 - co.y), everywhere)
    return part


# ---- What is let into it -----------------------------------------------------------------------------------------------

def oval_parts(m, atlas):
    """The groove round the ring, the ring and the dome."""
    a, b = L.RIM
    satin, gloss = m["satin"], m["gloss"]
    at = lambda d, z: [(x, y, z(x, y)) for x, y in L.oval((a - d, b - d))]  # noqa: E731
    groove = strip("groove", [at(d, lambda x, y, z=z: L.deck_z(x, y) - z) for d, z in ((2.2, 2.4), (1.1, 2.4), (0.55, 1.2), (0.0, 0.0))],
                   satin, closed=True)
    groove.data.flip_normals()
    (oa, ob), (ia, ib) = L.RING, L.DOME
    rows = []
    for t, drop in ((0.0, 3.6), (0.012, 2.2), (0.05, 0.95), (0.11, 0.32), (0.19, 0.06), (0.4, 0.0), (0.7, 0.0), (1.0, 0.0)):
        half = (oa + (ia - oa) * t, ob + (ib - ob) * t)
        rows.append([(x, y, 48.9 + 2.1 * t - 1.15 * (x / oa) ** 2 - drop) for x, y in L.oval(half)])
    ring = strip("ring", rows, gloss, closed=True)
    line = strip("line", [rows[-1], [(x, y, L.dome_z(x, y) - 0.45) for x, y in L.oval((ia - 0.25, ib - 0.25))],
                          [(x, y, L.dome_z(x, y)) for x, y in L.oval((ia - 0.5, ib - 0.5))]], satin, closed=True)
    sheet, edge_ = Sheet(), L.oval((ia - 0.5, ib - 0.5))
    sheet.line(edge_, L.dome_z, closed=True)
    sheet.line(L.DISH, L.dome_z, closed=True)
    keep = lambda x, y: inside(edge_, x, y) and not inside(L.DISH, x, y)  # noqa: E731
    sheet.fill(keep, L.dome_z, 9.0)
    dome = sheet.build("dome", keep, satin)
    return [coloured(groove, satin, atlas, "dark"), coloured(ring, gloss, atlas, "gloss"), coloured(line, satin, atlas, "dark"),
            coloured(dome, satin, atlas, "body")]


def slot(m, atlas, kind):
    """The hollow round the slot, and the door shut in it, its two halves meeting in a bead."""
    japan = kind == "megacdjp"
    hole = L.HOLE_JP if japan else L.HOLE
    fold = L.FOLD["jp" if japan else "eu"]
    if japan:
        hole = [hole[0], (hole[0][0], fold), hole[1]] + [(x, hole[1][1]) for x in (-28.0, 0.0, 28.0)] + [
            hole[2], (hole[2][0], fold), hole[3]] + [(x, hole[0][1]) for x in (28.0, 0.0, -28.0)]
    satin = m["satin"]
    dish = Sheet()
    dish.line(L.DISH, L.dome_z, closed=True)
    dish.line(hole, L.door_z, closed=True)
    keep = lambda x, y: inside(L.DISH, x, y) and not inside(hole, x, y)  # noqa: E731
    parts = [coloured(dish.build("dish", keep, satin), satin, atlas, "body")]
    if japan:
        inner = [(x * 0.991, min(40.7, max(22.5, y))) for x, y in hole]
    else:
        inner = inset(hole, 0.5)
    down = lambda x, y: L.door_z(x, y) - 0.55  # noqa: E731
    gap = strip("gap", [ring_of(hole, L.door_z), ring_of(inner, down)], satin, closed=True)
    if sum(p.normal.z for p in gap.data.polygons) < 0:
        gap.data.flip_normals()
    parts.append(coloured(gap, satin, atlas, "dark"))
    door = Sheet()
    door.line(inner, down, closed=True)
    for y, up in ((fold - 0.55, 0.0), (fold, 0.75 if not japan else 0.5), (fold + 0.5, 0.0 if not japan else -0.8)):
        end = max(x0 + (x1 - x0) * (y - y0) / (y1 - y0) for (x0, y0), (x1, y1) in zip(inner, inner[1:] + inner[:1]) if (y0 > y) != (y1 > y))
        door.line([(x * (end - 0.4), y) for x in (-1.0, -0.55, 0.0, 0.55, 1.0)], lambda x, y, up=up: down(x, y) + up)
    for y in (24.0, 33.0, 36.5):
        door.line([(x, y) for x in (-46.0, -22.0, 0.0, 22.0, 46.0)], down)
    tone = KINDS[kind]["door"]
    parts.append(coloured(door.build("door", lambda x, y: inside(inner, x, y), satin), satin, atlas, tone))
    return parts


def badge_parts(m, atlas, badge):
    """The badge: a dark groove and the glossy plate in it, SEGA printed on it."""
    deep, satin = L.BADGE["deep"], m["satin"]
    plate_z = lambda x, y: L.face_z(x, min(y, -29.0)) + 0.15  # noqa: E731
    inner = inset(badge, 0.75)
    edge_z = lambda x, y: L.face_z(x, y) if y < -28.8 else L.deck_z(x, y)  # noqa: E731
    groove = strip("groove", [ring_of(badge, edge_z), ring_of(inset(badge, 0.2), lambda x, y: L.face_z(x, y) - deep),
                              ring_of(inset(badge, 0.55), lambda x, y: L.face_z(x, y) - deep), ring_of(inner, plate_z)], satin, closed=True)
    if sum(p.normal.z for p in groove.data.polygons) < 0:
        groove.data.flip_normals()
    sheet = Sheet()
    sheet.line(inner, plate_z, closed=True)
    plate = sheet.build("plate", lambda x, y: inside(inner, x, y), m["gloss"])
    return [coloured(groove, satin, atlas, "dark"), coloured(plate, m["gloss"], atlas, "gloss"),
            patch("sega", L.LOGOS["sega"], plate_z, 0.06, m["gloss"], atlas)]


def trough_parts(m, atlas, trough, kind):
    """The hollow in the face, the glossy bar along it and the lights' slits; and the buttons, each on its own."""
    satin, gloss, deep = m["satin"], m["gloss"], L.TROUGH["deep"]
    (y0, y1), half = L.BAR["y"], L.BAR["half"]
    bar = stadium(0.0, (y0 + y1) / 2, 2 * half, y1 - y0, 8)
    side = strip("trough", [ring_of(trough, L.face_z), ring_of(inset(trough, 0.5), lambda x, y: L.face_z(x, y) - 0.5),
                            ring_of(bar, lambda x, y: L.face_z(x, y) - deep + 0.55)], satin, closed=True)
    if sum(p.normal.z for p in side.data.polygons) < 0:
        side.data.flip_normals()
    parts = [coloured(side, satin, atlas, "body")]
    at, reach = L.BUTTON["at"], L.BUTTON["half"]
    b0, b1 = L.BUTTON["y"]
    wells = [stadium(s * at, (b0 + b1) / 2, 2 * reach + 1.7, b1 - b0 + 1.7, 7) for s in (-1, 1)]
    sheet = Sheet()
    floor = lambda x, y: L.bar_z(x, y) if abs(x) < half - 5.0 else L.face_z(x, y) - deep + 0.55  # noqa: E731
    sheet.line(bar, lambda x, y: L.face_z(x, y) - deep + 0.55, closed=True)
    for w in wells:
        sheet.line(w, floor, closed=True)
    for t in (0.08, 0.2, 0.35, 0.5, 0.65, 0.8, 0.92):
        y = y0 + (y1 - y0) * t
        ends = min(abs(p[0]) for w in wells for p in w if abs(p[1] - y) < 1.6) if b0 - 0.8 < y < b1 + 0.8 else half - 9.0
        sheet.line([(x * (ends - 1.0), y) for x in (-1.0, -0.33, 0.33, 1.0)], L.bar_z)
    keep = lambda x, y: inside(bar, x, y) and not any(inside(w, x, y) for w in wells)  # noqa: E731
    parts.append(coloured(sheet.build("bar", keep, gloss), gloss, atlas, "gloss"))
    lights = {}
    if kind != "megacdjp":
        s, slits = L.SLITS, []
        for tone in ("unlit", "lit"):
            slits = [patch_plain("slit", (x - s["wide"] / 2, x + s["wide"] / 2, *s["y"]), L.bar_z, 0.09, gloss, atlas, tone) for x in s["at"]]
            lights[tone] = join(slits, "power_" + tone)
    buttons = {}
    for name, sign in (("power", -1), ("reset", 1)):
        shape = stadium(0.0, 0.0, 2 * reach, b1 - b0, 8)
        middle = Vector((sign * at, (b0 + b1) / 2, L.face_z(0.0, (b0 + b1) / 2)))
        lean = math.atan2(L.face_z(0.0, b1) - L.face_z(0.0, b0), b1 - b0)
        if kind == "megacdjp" and name == "power":
            buttons[name] = (slider(m, atlas, reach, b1 - b0), middle + Vector((2.6, 0.0, 0.0)), lean)
            bed = Sheet()                                  # what it slides on, the same grey
            bed.line(shape, lambda x, y: -4.3, closed=True)
            parts.append(coloured(on(bed.build("bed", lambda x, y: inside(shape, x, y), gloss), middle, lean), gloss, atlas, "pale"))
            continue
        button = cap(gloss, shape, L.BUTTON["up"])
        buttons[name] = (coloured(button, gloss, atlas, KINDS[kind][name]), middle, lean)
        parts.append(coloured(well(satin, wells[sign > 0], floor), satin, atlas, "dark"))
    if kind == "megacdjp":
        parts.append(coloured(well(satin, wells[0], floor), satin, atlas, "dark"))
    return parts, buttons, lights


def on(obj, where, lean):
    obj.data.transform(Matrix.Translation(where) @ Matrix.Rotation(lean, 4, "X"))
    return obj


def well(mat, outline, top):
    """The hole a button stands in: its wall, and a floor under it."""
    wall = strip("well", [ring_of(outline, top), ring_of(outline, lambda x, y: L.face_z(x, y) - 5.5)], mat, closed=True)
    face, count = wall.data.polygons[0], len(outline)
    middle = Vector((sum(p[0] for p in outline) / count, sum(p[1] for p in outline) / count, 0.0))
    if face.normal.dot(face.center - middle) > 0:
        wall.data.flip_normals()
    floor = Sheet()
    floor.line(outline, lambda x, y: L.face_z(x, y) - 5.5, closed=True)
    return join([wall, floor.build("floor", lambda x, y: inside(outline, x, y), mat)], "well")


def cap(mat, shape, up):
    """A button's domed top and its side, about its middle."""
    rows = [ring_of(inset(shape, d) if d else shape, z) for d, z in ((0.0, -3.6), (0.0, up - 1.5), (0.35, up - 0.7), (1.1, up - 0.15),
                                                                     (2.3, up + 0.1))]
    side = strip("cap", rows, mat, closed=True)
    inner = [p[:2] for p in rows[-1]]
    top = Sheet()
    top.line(inner, lambda x, y: up + 0.1, closed=True)
    return join([side, top.build("top", lambda x, y: inside(inner, x, y), mat)], "button")


def slider(m, atlas, reach, wide):
    """Japan's POWER switch: a ball and a saddle, 23 mm long, sliding in the trough's end."""
    outline = stadium(0.0, 0.0, 2 * reach - 5.4, wide - 1.0, 8)
    half = reach - 2.7

    def up(x, y):
        """Its top: the saddle a thumb pushes in, rounded off along its sides and its ends."""
        ends = max(0.0, (abs(x) - half + 3.0) / 3.0)
        return 0.2 - 1.9 * math.exp(-((x - 0.5) / 4.2) ** 2) - 2.2 * (2 * y / wide) ** 4 - 1.6 * ends ** 2
    top = Sheet()
    top.line(outline, up, closed=True)
    top.fill(lambda x, y: inside(outline, x, y), up, 2.4)
    face = top.build("slider", lambda x, y: inside(outline, x, y), m["gloss"])
    side = strip("side", [ring_of(outline, -3.6), ring_of(outline, up)], m["gloss"], closed=True)
    return coloured(join([side, face], "slider"), m["gloss"], atlas, "pale")


def patch_plain(name, view, height, over, mat, atlas, tone):
    x0, x1, y0, y1 = view
    rows = [[(x, y0 + (y1 - y0) * k / 3, height(x, y0 + (y1 - y0) * k / 3) + over) for x in (x0, x1)] for k in range(4)]
    return coloured(strip(name, rows, mat), mat, atlas, tone)


# ---- The vent and the sockets ------------------------------------------------------------------------------------------

def vent_line(x, sink):
    """The vent's section at x, sunk by `sink`: from the deck back over the round and down the wall to its foot."""
    v, r = L.VENT, L.ROLL["back"]
    top = L.deck_z(x, 90.0)
    cy, cz = L.BACK - r, top - r
    out = [(v["y"] + sink * 0.7, top - sink)]
    out += [(cy + (r - sink) * math.sin(a), cz + (r - sink) * math.cos(a)) for a in (math.radians(d) for d in (4, 20, 36, 52, 70, 90))]
    return out + [(L.BACK - sink, min(cz, v["foot"]) - 0.4)]


def vent(m, atlas):
    v, satin = L.VENT, m["satin"]
    xs = [-v["half"] + 2 * v["half"] * k / 8 for k in range(9)]
    floor = strip("vent", [[(x, *vent_line(x, v["deep"])[k]) for x in xs] for k in range(8)], satin)
    lip = strip("lip", [[(x, v["y"], L.deck_z(x, v["y"])) for x in xs], [(x, *vent_line(x, v["deep"])[0]) for x in xs]], satin)
    sill = strip("sill", [[(x, *vent_line(x, v["deep"])[-1]) for x in xs], [(x, L.BACK, v["foot"]) for x in xs]], satin)
    parts = [floor, lip, sill]
    for side in (-1, 1):
        x = side * v["half"]
        cheek = strip("cheek", [[(x, *p) for p in vent_line(x, 0.0)], [(x, *p) for p in vent_line(x, v["deep"])]], satin)
        if cheek.data.polygons[2].normal.x * side > 0:
            cheek.data.flip_normals()
        parts.append(cheek)
    for part, facing in ((floor, 1), (sill, 1), (lip, 1)):
        if sum(p.normal.z + p.normal.y for p in part.data.polygons) * facing < 0:
            part.data.flip_normals()
    for part in parts:
        coloured(part, satin, atlas, "dark")
    pitch = 2 * v["half"] / v["ribs"]
    ribs = [rib(satin, -v["half"] + pitch * (k + 0.5), v["width"] / 2) for k in range(v["ribs"])]
    return parts + [coloured(r, satin, atlas, "body") for r in ribs]


def rib(mat, x, half, line=vent_line, front=0.9):
    """One rib: its outside, flush with the case, its two sides and its front end."""
    out, deep = line(x, 0.0), line(x, L.VENT["deep"])
    out[0] = (out[0][0] + front, out[0][1])
    bm = bmesh.new()
    verts = {s: [[bm.verts.new((x + s * half, *p)) for p in row] for row in (out, deep)] for s in (-1, 1)}
    for k in range(len(out) - 1):
        a, b, c, d = verts[-1][0][k], verts[1][0][k], verts[1][0][k + 1], verts[-1][0][k + 1]
        bm.faces.new([a, b, c, d])
        for s in (-1, 1):
            face = [verts[s][0][k], verts[s][0][k + 1], verts[s][1][k + 1], verts[s][1][k]]
            bm.faces.new(face if s > 0 else face[::-1])
    bm.faces.new([verts[-1][0][0], verts[-1][1][0], verts[1][1][0], verts[1][0][0]])
    return new_object("rib", bm, mat)


def sockets(m, atlas):
    """The controllers' two sockets in their recess across the nose, and the back's panel, both printed."""
    p, satin = L.PORTS, m["satin"]
    x0, x1, (z0, z1), y = -p["half"], p["half"], p["z"], p["y"]
    a = math.radians(ANGLES[2])
    top = (L.FRONT + L.ROLL["front"] * (1 - math.cos(a)), L.FACE[0][1] - L.ROLL["front"] * (1 - math.sin(a)))
    face = strip("ports", [[(x, y, z) for x in (x0, x1)] for z in (z0, top[1])], satin)
    uv = atlas.uv("ports", x1 - x0, top[1] - z0)
    paint(face, satin, lambda co: uv(co.x - x0, top[1] - co.z), everywhere)
    parts = [face, coloured(strip("shelf", [[(x, L.FRONT, z0) for x in (x0, x1)], [(x, y, z0) for x in (x0, x1)]], satin), satin, atlas, "body"),
             coloured(strip("wall", [[(x, L.FRONT, z) for x in (x0, x1)] for z in (12.4, z0)], satin), satin, atlas, "body")]
    for side in (-1, 1):
        x = side * p["half"]
        nose = [(L.FRONT, z0), (L.FRONT, L.SEAM[1])] + [(L.FRONT + 17.0 * (1 - math.cos(math.radians(d))),
                                                         37.2 - 17.0 * (1 - math.sin(math.radians(d))))
                                                          for d in ANGLES[1:3]]
        cheek = strip("cheek", [[(x, *q) for q in nose], [(x, y, q[1]) for q in nose]], satin)
        if cheek.data.polygons[0].normal.x * side > 0:
            cheek.data.flip_normals()
        parts.append(coloured(cheek, satin, atlas, "body"))
    (rx0, rx1), (rz0, rz1) = L.REAR["x"], L.REAR["z"]
    plate = box("rear", rx0, rx1, L.BACK - 2.0, L.BACK + 0.12, rz0, rz1, satin)
    coloured(plate, satin, atlas, "body")
    uv_ = atlas.uv("rear", rx1 - rx0, rz1 - rz0)
    paint(plate, satin, lambda co: uv_(rx1 - co.x, rz1 - co.z), lambda c, n, kind: n.y > 0.9)
    return parts + [plate]


def surfaces(x, y):
    """The heights the top's curved faces follow at a point, for their normals."""
    r = (x / L.DOME[0]) ** 2 + ((y - L.OVAL) / L.DOME[1]) ** 2
    if r < 1.0:
        return (L.dome_z,)
    if inside(STEP_LEFT if x < 0 else STEP_RIGHT, x, y):
        return (L.step_z,)
    return (L.bar_z, L.nose_z, L.deck_z) if L.on_face(x, y) or y < -55.0 else (L.deck_z, L.face_z)


def build(m, atlas, kind):
    """The console: its still parts, joined into nothing yet; its buttons, {name: (object about its middle, place, lean)}; and its POWER
    light's slits, lit and unlit, where they stand."""
    top, badge, trough = sheet_top(m, atlas)
    hollow, buttons, lights = trough_parts(m, atlas, trough, kind)
    still = edge(m, atlas) + bottom(m, atlas) + [top] + oval_parts(m, atlas) + slot(m, atlas, kind) + badge_parts(m, atlas, badge) + hollow
    still += vent(m, atlas) + sockets(m, atlas)
    if kind == "segacd":
        still.append(patch("genesis", L.LOGOS["genesis"], L.dome_z, 0.06, m["satin"], atlas))
    else:
        view = L.WORDS["jp" if kind == "megacdjp" else "eu"]
        rows = [y for y in (-97.4, -95.9, -94.3, -92.4, -90.6, -89.2, -87.0) if view[2] < y - 0.5]
        still.append(patch("words" if kind == "megacdjp" else "words_eu", view, L.nose_z, 0.1, m["satin"], atlas, 21.0, rows))
    still.append(patch("input", L.LOGOS["input"], L.dome_z, 0.05, m["satin"], atlas))
    return still, buttons, lights
