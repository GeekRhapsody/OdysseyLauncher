"""The console theme's Sega Mega Drive system model (godot/themes/console/models/systems/megadrive.glb): the first European
Mega Drive and its control pad. build(), the console alone, is the 32X's and Mega-CD's cards' too (sega32x.py, mega_cd.py).

Built in Blender from the real one's measurements (mega_drive_layout.py: seven photographs solved together). Its top is one
sheet: the rounded nose, the shelf rising in a shallow curve, the shoulder up to the plateau and the big round down its
back, with the control panel's wedge and the platform's wall standing on it. In the platform are the glossy ring, a shallow
cone with the cream POWER strip let into it, and the disc, a dome: the slot is a trough across it, its floor a door hinged
along its front, and the glossy window with 16-BIT standing on it in gold is sunk in its front. The ends are chamfered, the
plan's corners cut, the vent's ribs run over the left end's edge. The sockets, the seam and the underside are there too.

It's black on a dark grid and stays black: its shape shows in its edges and its gloss, as in a studio photograph. The
launcher draws no reflections, so the light a studio's lamps would leave on it, seen as the card shows it, is in its
vertex colours (sheen()), with the shade in its hollows. Its lettering is thin solid shapes; what is printed on the panel,
the strip and round the sockets is one texture, drawn by mega_drive_print.py.

The card (main()) adds the three-button control pad in front of it (mega_drive_pad.py), its cable from its top to its plug
in CONTROL 1, and the cartridge: mega_drive_cartridge.py's, a made-up game, Odyssey, on its label.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (waiting over the slot, shrunk to
nothing), the slot's door on its hinge, the power switch, RESET, the POWER light (lit and unlit, swapped by depth), and the
pad's D-pad, A, B and C.

The `focused` clip (8 s, looping): the cartridge drops into the slot, pushing the door down, and seats with a push; the
power switch slides to ON and the light comes on; the D-pad rocks while A, B and C fire; RESET; the switch slides back to
OFF, the light goes out, and the cartridge rises out, the door springing shut behind it, and goes.

Four materials (satin, gloss; pad, pad_gloss) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/mega_drive_print.py artifacts/megadrive
    blender -b --factory-startup --python tools/console-models/mega_drive.py -- artifacts/megadrive godot/themes/console/models/systems/megadrive.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mega_drive_cartridge as cartridge  # noqa: E402
import mega_drive_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, new_object, prism_x  # noqa: E402
from relief import Sheet, distance, inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

ROUGHNESS = dict(satin=0.5, gloss=0.22, pad=0.42, pad_gloss=0.2)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ROUND_STEPS = 96                             # the platform's circles' segments
SMOOTH = 33.0                                # degrees: an edge sharper than this stays sharp

everywhere = lambda c, n, kind: True  # noqa: E731


# ---- Shapes other cards use (many import prism_y and prism_z: don't change what they do) -------------------------------

def prism_z(name, outline, z0, z1, mat):
    """A solid from an (x, y) outline, extruded along z."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in outline]
    b = [bm.verts.new((x, y, z1)) for x, y in outline]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new([a[i], b[i], b[j], a[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_object(name, bm, mat)


def prism_y(name, outline, y0, y1, mat):
    """A solid from an (x, z) outline, extruded along y."""
    obj = prism_z(name, outline, y0, y1, mat)
    obj.data.transform(Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))  # swaps y and z
    obj.data.flip_normals()
    return obj


def stadium(cx, cy, length, width, segments=10):
    """A rounded slot's outline: a rectangle with semicircular ends."""
    r = width / 2
    points = []
    for end, a0 in ((cx + length / 2 - r, -90), (cx - length / 2 + r, 90)):
        for k in range(segments + 1):
            a = math.radians(a0 + 180 * k / segments)
            points.append((end + r * math.cos(a), cy + r * math.sin(a)))
    return points


# ---- The top's outline and heights ------------------------------------------------------------------------------------
# The top is drawn flat in (x, s), s the way along its profile from the seam in front to the seam behind, so that the nose
# and the round, which stand up at their ends, are as easy as the shelf.


def profile():
    """The profile's points: (s, y, z), y rising all the way."""
    path = [L.NOSE[0], L.NOSE[1]]
    path += [(y, L.along(L.NOSE[1:], y)) for y in (-105.95, L.TURNS[0], -105.4, -104.7, -103.9, -103.0, -102.1, -101.2, -100.1, -99.0,
                                                   -97.6, -96.0, -93.0, -90.0, -84.0, -78.0, -72.0, -60.0, -52.0)]
    path += [p for p in L.PROFILE if p[0] >= L.SHOULDER[0]]
    out, s = [], 0.0
    for i, (y, z) in enumerate(path):
        s += math.dist(path[i - 1], (y, z)) if i else 0.0
        out.append((s, y, z))
    return out


PATH = profile()
END = PATH[-1][0]


def at_y(y):
    """The s at which the profile reaches y."""
    return L.straight([(p[1], p[0]) for p in PATH], y)


def at_s(s):
    return L.straight([(p[0], p[1]) for p in PATH], s), L.straight([(p[0], p[2]) for p in PATH], s)


def up_front(z):
    """The s of a height on the front's wall; up_back, on the back's."""
    return L.straight([(p[2], p[0]) for p in PATH[:12]], z)


def up_back(z):
    return L.straight([(p[2], p[0]) for p in reversed(PATH[-6:])], z)


def around(r, count=ROUND_STEPS, extra=()):
    """A circle about the platform's middle, anticlockwise from the right, with extra angles let in."""
    angles = sorted([2 * math.pi * k / count for k in range(count)] + list(extra))
    return [(L.CENTRE[0] + r * math.cos(a), L.CENTRE[1] + r * math.sin(a)) for a in angles]


def foot_radius(angle):
    """How far out the platform's wall reaches the top at an angle (from the right, anticlockwise)."""
    dx, dy = math.cos(angle), math.sin(angle)
    low, high = L.LIP, L.LIP + 14.0
    for _ in range(40):
        r = (low + high) / 2
        y = L.CENTRE[1] + r * dy
        over = y < L.BACK - 0.5 and L.wall_z(r, math.pi / 2 - angle) > L.base_z(y)
        low, high = (r, high) if over else (low, r)
    return low


def foot_at(y, side):
    """Where the platform's foot is at y, on a side (-1 left, 1 right): its angle."""
    low, high = (-math.pi / 2, math.pi / 2)
    for _ in range(40):
        a = (low + high) / 2
        r = foot_radius(a if side > 0 else math.pi - a)
        low, high = (a, high) if L.CENTRE[1] + r * math.sin(a) < y else (low, a)
    return low if side > 0 else math.pi - low


ROWS_FRONT = [p[1] for p in PATH if p[2] > L.PORTS["z"][1] + 0.4 and p[1] < -97.5]
ROWS_BACK = [p[1] for p in PATH if L.ROUND[0] - 0.1 < p[1] < L.BACK - 0.15]


BEHIND = L.CENTRE[1] + foot_radius(math.pi / 2) - 0.02        # how far back the platform's wall reaches


def platform_foot():
    """The wall's foot, anticlockwise in (x, y), with a point wherever a line of the top ends on it."""
    exact = [foot_at(y, side) % (2 * math.pi) for y in L.SHOULDER for side in (-1, 1)]
    exact += [foot_at(y, side) % (2 * math.pi) for y in ROWS_BACK if y < BEHIND for side in (-1, 1)]
    angles = [a for a in (2 * math.pi * k / ROUND_STEPS for k in range(ROUND_STEPS)) if all(abs(a - e) > 0.022 for e in exact)]
    return [(L.CENTRE[0] + foot_radius(a) * math.cos(a), L.CENTRE[1] + foot_radius(a) * math.sin(a)) for a in sorted(angles + exact)]


FOOT = platform_foot()


def on_foot(y, side):
    """The foot's own point at y, on a side."""
    a = foot_at(y, side) % (2 * math.pi)
    return L.CENTRE[0] + foot_radius(a) * math.cos(a), L.CENTRE[1] + foot_radius(a) * math.sin(a)


PANEL_X, PANEL_Y = L.PANEL["x"], L.PANEL["y"]
PANEL_TOP = [(PANEL_X[0], PANEL_Y[0]), (PANEL_X[1], PANEL_Y[0]), (PANEL_X[1], PANEL_Y[1]), (PANEL_X[0], PANEL_Y[1])]
PANEL_ROWS = [PANEL_Y[0], -92.0, -87.0, -82.0, -76.0, -66.0, -55.0, L.SHOULDER[0], PANEL_Y[1]]


def panel_lean(y):
    return max(0.12, L.PANEL["side"] * (L.panel_z(y) - L.base_z(y)))


def panel_foot():
    """The control panel's foot on the shelf and the shoulder, anticlockwise."""
    right = [(PANEL_X[1] + panel_lean(y), y) for y in PANEL_ROWS]
    left = [(PANEL_X[0] - panel_lean(y), y) for y in reversed(PANEL_ROWS)]
    back = PANEL_Y[1] + 0.55
    return [(PANEL_X[0], PANEL_Y[0] - 0.9), (PANEL_X[1], PANEL_Y[0] - 0.9)] + right + [(PANEL_X[1], back), (PANEL_X[0], back)] + left


PANEL_FOOT = panel_foot()


def height(x, y):
    """The top's height at a point, with what stands on it."""
    r = math.hypot(x - L.CENTRE[0], y - L.CENTRE[1])
    if r < 98.0 and inside(FOOT, x, y):
        return L.wall_z(r, math.atan2(x - L.CENTRE[0], y - L.CENTRE[1]))
    if inside(PANEL_FOOT, x, y):
        out = max(PANEL_X[0] - x, x - PANEL_X[1], 0.0)
        return max(L.base_z(y), L.panel_z(y) - out / L.PANEL["side"])
    return L.base_z(y)


# ---- The body's top half -----------------------------------------------------------------------------------------------

EDGE_IN, EDGE_OUT = 0.9, 0.9                 # the top edge's rounding: how far it starts in from the edge, and ends past it


def side_rows():
    """The top's edge along the profile: (s, y, z, half the width)."""
    ys = [p[1] for p in PATH] + [*L.VENT["y"], -5.0, 30.0, 84.0, 98.0]
    rows = []
    for s in sorted({round(at_y(y), 6) for y in ys}):
        y, z = at_s(s)
        rows.append((s, y, z, L.straight(L.TOP_EDGE, y)))
    return rows


SIDE_ROWS = side_rows()
FIRST, LAST = (min(range(len(SIDE_ROWS)), key=lambda k: abs(SIDE_ROWS[k][1] - y)) for y in L.TURNS)     # the chamfer's ends


def sheet_x(k):
    """Where the top's sheet ends at a row: short of the chamfer's edge, which is rounded."""
    return SIDE_ROWS[k][3] - (EDGE_IN if FIRST < k < LAST else 0.0)


def top_outline():
    """The top's outline in (x, s), anticlockwise: in front the ports' recess, behind the sockets', at the left the vent."""
    p0, p1 = L.PORTS["x"]
    r0, r1 = L.REAR["x"]
    s_port, s_rear = up_front(L.PORTS["z"][1]), up_back(L.REAR["z"][1])
    front = [(p0, 0.0), (p0, s_port), (p1, s_port), (p1, 0.0)]
    right = [(sheet_x(k), row[0]) for k, row in enumerate(SIDE_ROWS)]
    back = [(r1, END), (r1, s_rear), (r0, s_rear), (r0, END)]
    left = []
    vent = [at_y(y) for y in L.VENT["y"]]
    for k in range(len(SIDE_ROWS) - 1, -1, -1):
        s = SIDE_ROWS[k][0]
        if abs(s - vent[1]) < 1e-4:
            left += [(-sheet_x(k), s), (L.VENT["x"] - 3.0, s), (L.VENT["x"] - 0.9, s - 0.9), (L.VENT["x"], s - 3.0)]
        elif abs(s - vent[0]) < 1e-4:
            left += [(L.VENT["x"], s + 3.0), (L.VENT["x"] - 0.9, s + 0.9), (L.VENT["x"] - 3.0, s), (-sheet_x(k), s)]
        elif not vent[0] < s < vent[1]:
            left.append((-sheet_x(k), s))
    return front + right + back + left


def split_row(sheet, y, crossing):
    """A line across the top at y, broken where something stands on it: crossing, pairs of x it stops and starts at."""
    s = at_y(y)
    k = min(range(len(SIDE_ROWS)), key=lambda i: abs(SIDE_ROWS[i][0] - s))
    ends = [-sheet_x(k)] + [x for pair in crossing for x in pair] + [sheet_x(k)]
    for a, b in zip(ends[::2], ends[1::2]):
        steps = max(1, round((b - a) / 34.0))
        sheet.line([(a + (b - a) * i / steps, s) for i in range(steps + 1)], lambda x, _: L.base_z(y) if y > L.NOSE[1][0] else at_s(s)[1])


def top(m):
    """The body's top, but for the control panel's face and what stands inside the platform's foot."""
    edge = top_outline()
    foot = [(x, at_y(y)) for x, y in FOOT]
    panel = [(x, at_y(y)) for x, y in PANEL_FOOT]
    rim = []
    for a, b in zip(PANEL_TOP, PANEL_TOP[1:] + PANEL_TOP[:1]):
        if a[0] == b[0]:                                   # its sides, a point at each row
            ys = PANEL_ROWS if b[1] > a[1] else list(reversed(PANEL_ROWS))
            rim += [(a[0], y) for y in ys]
    up = lambda x, s: at_s(s)[1] if at_s(s)[0] < -105.5 or at_s(s)[0] > 105.9 else height(x, at_s(s)[0])  # noqa: E731
    sheet = Sheet()
    sheet.line(edge, lambda x, s: at_s(s)[1], closed=True)
    sheet.line(foot, lambda x, s: at_s(s)[1], closed=True)
    sheet.line(panel, lambda x, s: at_s(s)[1], closed=True)
    sheet.line([(x, at_y(y)) for x, y in rim], [L.panel_z(y) for _, y in rim], closed=True)
    for y in ROWS_FRONT:
        split_row(sheet, y, [])
    for y in ROWS_BACK:
        split_row(sheet, y, [(on_foot(y, -1)[0], on_foot(y, 1)[0])] if y < BEHIND else [])
    low, high = L.SHOULDER
    lean = [p for p in PANEL_FOOT if abs(p[1] - low) < 1e-6]
    split_row(sheet, low, [(min(p[0] for p in lean), max(p[0] for p in lean)), (on_foot(low, -1)[0], on_foot(low, 1)[0])])
    split_row(sheet, high, [(on_foot(high, -1)[0], on_foot(high, 1)[0])])
    lines = sheet.segments()
    beside = []
    for out, gap in ((1.6, 1.0), (4.2, 2.0), (8.6, 3.6)):     # rows round the platform's foot, so the shade there is smooth
        beside += [((x, y), gap) for x, y in inset(FOOT, -out)[::2 if out > 2 else 1] if L.NOSE[8][0] < y < L.SHOULDER[0] - 1.0]
    for (x, y), gap in beside:
        if not inside(PANEL_FOOT, x, y) and distance(lines, x, at_y(y)) > gap * 0.9:
            sheet.points.append(Vector((x, at_y(y))))
            sheet.heights.append(height(x, y))
    keep = lambda x, s: inside(edge, x, s) and not inside(foot, x, s)  # noqa: E731
    plain = lambda x, s: keep(x, s) and not inside(panel, x, s)  # noqa: E731
    shelf = (at_y(-97.0), at_y(low))
    near = lambda x, y: math.hypot(x - L.CENTRE[0], y - L.CENTRE[1]) < foot_radius(math.atan2(y - L.CENTRE[1], x - L.CENTRE[0])) + 12.0  # noqa: E731
    sheet.fill(lambda x, s: plain(x, s) and shelf[0] < s < shelf[1] and not near(x, at_s(s)[0]), up, 9.0)
    sheet.fill(lambda x, s: plain(x, s) and at_y(high) < s < at_y(L.ROUND[0]), up, 22.0)
    place = lambda x, s, z: (x, at_s(s)[0], z)  # noqa: E731
    in_rim = [(x, at_y(y)) for x, y in rim]
    body = sheet.build("top", lambda x, s: keep(x, s) and not inside(in_rim, x, s), m["satin"], place)
    return coloured(body, m["satin"], ATLAS, "body")


# ---- The control panel -------------------------------------------------------------------------------------------------

def panel_uv(co):
    x0, x1 = PANEL_X
    y0, y1 = PANEL_Y
    return ATLAS.uv("panel", x1 - x0, y1 - y0)(co.x - x0, y1 - co.y)


def ring_of(points, z):
    return [(x, y, z(x, y) if callable(z) else z) for x, y in points]


def panel_face(m):
    """The panel's face, printed, and its three wells: each a bevel down to its floor's edge, then a dark shaft."""
    sheet = Sheet()
    up = lambda x, y: L.panel_z(y)  # noqa: E731
    rows = list(PANEL_ROWS)
    rim = [(PANEL_X[1], y) for y in rows] + [(PANEL_X[0], y) for y in reversed(rows)]
    sheet.line(rim, up, closed=True)
    parts, holes = [], []
    for name, w in L.WELLS.items():
        (x0, x1), (y0, y1), (a, b, c, d) = w["x"], w["y"], w["inside"]
        outer = rounded((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 1.0, 2)
        inner = rounded((x0 + a + x1 - b) / 2, (y0 + c + y1 - d) / 2, x1 - x0 - a - b, y1 - y0 - c - d, 0.6, 2)
        holes.append(outer)
        sheet.line(outer, up, closed=True)
        lip = lambda x, y: L.panel_z(y) - 1.9  # noqa: E731
        rim_down = strip("bevel", [ring_of(outer, up), ring_of(inner, lip)], m["satin"], closed=True)
        shaft = strip("shaft", [ring_of(inner, lip), ring_of(inner, lambda x, y: L.panel_z(y) - 7.0)], m["satin"], closed=True)
        floor = strip("floor", [ring_of([(x0, y0), (x1, y0)], lambda x, y: L.panel_z(y) - 6.5),
                                ring_of([(x0, y1), (x1, y1)], lambda x, y: L.panel_z(y) - 6.5)], m["satin"])
        parts += [coloured(rim_down, m["satin"], ATLAS, "body"), coloured(shaft, m["satin"], ATLAS, "dark"),
                  coloured(floor, m["satin"], ATLAS, "dark")]
    keep = lambda x, y: inside(rim, x, y) and not any(inside(h, x, y) for h in holes)  # noqa: E731
    sheet.fill(keep, up, 11.0)
    face = sheet.build("panel", keep, m["satin"])
    paint(face, m["satin"], panel_uv, everywhere)
    return [face] + parts


def on_panel(obj, y):
    """Stands a part, built about its middle with its foot at z = 0, on the panel at y, square to it."""
    lean = math.atan2(L.panel_z(y + 5.0) - L.panel_z(y - 5.0), 10.0)
    obj.data.transform(Matrix.Translation((0.0, y, L.panel_z(y))) @ Matrix.Rotation(lean, 4, "X"))
    return obj, lean


def controls(m):
    """What stands in the wells: the volume slider, a fin; the power switch and RESET, each with its place and which way the
    panel leans there."""
    v = L.VOLUME
    middle, h = (v["rear"] + v["front"]) / 2, v["height"]
    fin = [(v["front"], -3.0), (v["front"], -0.4), (-87.6, 1.7), (-85.4, 3.8), (-82.6, 5.6), (-79.6, 6.8), (v["ridge"] - 0.6, h),
           (v["ridge"] + 0.5, h - 0.3), (-74.6, 4.4), (-72.2, 2.2), (-70.0, 0.9), (v["rear"], 0.3), (v["rear"], -3.0)]
    slider = prism_x("volume", [(y - middle, z) for y, z in fin], *v["x"], m["satin"])
    coloured(slider, m["satin"], ATLAS, "body")
    stripe = box("stripe", v["x"][0] + 0.1, v["x"][1] - 0.1, v["rear"] - 0.2 - middle, v["rear"] + 0.15 - middle, -0.5, 0.75, m["satin"])
    slider = on_panel(join([slider, coloured(stripe, m["satin"], ATLAS, "red")], "volume"), middle)[0]

    p = L.POWER
    middle, w, h = (p["y"][0] + p["y"][1]) / 2, p["half"], p["height"]
    deep = (p["y"][1] - p["y"][0]) / 2
    side = [(1.5, h), (2.0, h - 0.35), (2.7, 3.6), (4.0, 2.1), (6.0, 0.9), (w, 0.2), (w, -2.6)]
    knob = prism_y("power", [(-x, z) for x, z in reversed(side)] + side, -deep, deep, m["satin"])
    coloured(knob, m["satin"], ATLAS, "body")
    line = coloured(box("line", -0.45, 0.45, -deep - 0.05, deep, h - 0.6, h + 0.07, m["satin"]), m["satin"], ATLAS, "red")
    knob, lean = on_panel(join([knob, line], "power"), middle)
    knob.data.transform(Matrix.Translation((p["x"], 0.0, 0.0)))
    moving = {"power": (knob, Vector((p["x"], middle, L.panel_z(middle))), lean)}

    b = L.RESET
    middle = (b["y"][0] + b["y"][1]) / 2
    button = box("reset", *b["x"], b["y"][0] - middle, b["y"][1] - middle, -2.4, b["up"], m["satin"])
    bevel(button, 0.7, segments=2)
    button, lean = on_panel(coloured(button, m["satin"], ATLAS, "white"), middle)
    moving["reset"] = (button, Vector((sum(b["x"]) / 2, middle, L.panel_z(middle))), lean)
    return slider, moving


# ---- The platform ------------------------------------------------------------------------------------------------------

def chord(x, r):
    """The y in front where a circle about the platform's middle crosses x."""
    return L.CENTRE[1] - math.sqrt(r * r - (x - L.CENTRE[0]) ** 2)


def platform_wall(m):
    """The platform's matt lip, its rounded edge and its wall, down to its foot on the top."""
    turns = [(math.atan2(y - L.CENTRE[1], x - L.CENTRE[0]), math.hypot(x - L.CENTRE[0], y - L.CENTRE[1])) for x, y in FOOT]
    rows = []
    for radius in [r for r, _ in L.WALL] + [None]:
        row = []
        for a, foot in turns:
            r = foot if radius is None else min(radius, foot)
            row.append((L.CENTRE[0] + r * math.cos(a), L.CENTRE[1] + r * math.sin(a), L.wall_z(r, math.pi / 2 - a)))
        rows.append(row)
    return coloured(strip("wall", rows[::-1], m["satin"], closed=True), m["satin"], ATLAS, "body")


def window_edge(x, top_y, r):
    """The window's outline from its left foot on the disc's edge, up, across and down to its right foot."""
    (x0, x1), n = x, 4
    left = [(x0 + r - r * math.cos(math.pi / 2 * k / n), top_y - r + r * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
    right = [(x0 + x1 - px, py) for px, py in reversed(left)]
    return [(x0, chord(x0, L.DISC)), (x0, (chord(x0, L.DISC) + top_y) / 2)] + left + right + [
        (x1, (chord(x1, L.DISC) + top_y) / 2), (x1, chord(x1, L.DISC))]


def plate_z(x, y):
    """The glossy plate in the window: deep at its top, level with the disc's edge at its foot."""
    w = L.WINDOW
    t = min(1.0, max(0.0, (w["inner_top"] - y) / (w["inner_top"] + 50.0)))
    return L.dome_z(x, y) - w["deep"] * (1 - t) - 0.3 * t


def slot_outline():
    """The slot's rim, with points along its straight sides, where the dome rises and falls."""
    (x0, x1), (y0, y1) = L.SLOT["x"], L.SLOT["y"]
    ends = stadium((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 10)
    out = []
    for a, b in zip(ends, ends[1:] + ends[:1]):
        steps = 12 if abs(a[0] - b[0]) > 50.0 else 1
        out += [(a[0] + (b[0] - a[0]) * k / steps, a[1]) if steps > 1 else a for k in range(steps)]
    return out


def disc(m):
    """The dome, its window and slot cut out."""
    w = L.WINDOW
    window, slot = window_edge(w["x"], w["top"], w["r"]), slot_outline()
    a0, a1 = (math.atan2(y - L.CENTRE[1], x - L.CENTRE[0]) for x, y in (window[-1], window[0]))
    steps = ROUND_STEPS * 3 // 4 + 6
    turn = (a1 - a0) % (2 * math.pi)
    arc = [(L.CENTRE[0] + L.DISC * math.cos(a0 + turn * k / steps), L.CENTRE[1] + L.DISC * math.sin(a0 + turn * k / steps))
           for k in range(1, steps)]
    edge = window + arc                                    # clockwise round the window, then on round the disc
    sheet = Sheet()
    sheet.line(edge, L.dome_z, closed=True)
    sheet.line(slot, L.dome_z, closed=True)
    keep = lambda x, y: inside(edge, x, y) and not inside(slot, x, y)  # noqa: E731
    sheet.fill(keep, L.dome_z, 9.5)
    dome = coloured(sheet.build("disc", keep, m["satin"]), m["satin"], ATLAS, "body")

    inner = window_edge(w["inner"], w["inner_top"], w["r"] - 1.0)
    frame = strip("frame", [ring_of(inner, plate_z), ring_of(window, L.dome_z)], m["satin"])
    region = inner + [p for p in reversed(around(L.DISC)) if inner[0][0] + 0.8 < p[0] < inner[-1][0] - 0.8 and p[1] < -40.0]
    sheet = Sheet()
    sheet.line(region, plate_z, closed=True)
    sheet.fill(lambda x, y: inside(region, x, y), plate_z, 8.0)
    plate = sheet.build("plate", lambda x, y: inside(region, x, y), m["gloss"])
    return [dome, coloured(frame, m["satin"], ATLAS, "body"), coloured(plate, m["gloss"], ATLAS, "gloss")]


def ring(m):
    """The glossy ring with the cream strip in it, and the grooves either side of it."""
    r0, r1 = L.RING
    cuts = {r: [math.atan2(chord(x, r) - L.CENTRE[1], x - L.CENTRE[0]) % (2 * math.pi) for x in L.STRIP] for r in (r0, 77.0, r1)}
    sheet = Sheet()
    for r in (r0, 77.0, r1):
        sheet.line(around(r, extra=cuts[r]), L.ring_z, closed=True)
    for x in L.STRIP:
        sheet.line([(x, chord(x, r)) for r in (r1, 77.0, r0)], L.ring_z)
    round_ = lambda x, y: r0 - 0.2 < math.hypot(x - L.CENTRE[0], y - L.CENTRE[1])  # noqa: E731
    strip_ = lambda x, y: L.STRIP[0] < x < L.STRIP[1] and y < 0  # noqa: E731
    glossy = sheet.build("ring", lambda x, y: round_(x, y) and not strip_(x, y), m["gloss"])
    cream = sheet.build("strip", lambda x, y: round_(x, y) and strip_(x, y), m["satin"])
    x0, x1, y0, y1 = L.STRIP_VIEW
    uv = ATLAS.uv("strip", x1 - x0, y1 - y0)
    paint(cream, m["satin"], lambda co: uv(co.x - x0, y1 - co.y), everywhere)
    grooves = []
    for (ra, za), (rb, zb) in (((L.DISC, L.DOME[1]), (r0, L.RING_Z[0])), ((r1, L.RING_Z[1]), (L.LIP, L.WALL[0][1]))):
        rows = [ring_of(around(r), z) for r, z in ((ra, za), (ra, za - 1.3), (rb, zb - 1.3), (rb, zb))]
        grooves.append(coloured(strip("groove", rows[::-1], m["satin"], closed=True), m["satin"], ATLAS, "dark"))
    return [coloured(glossy, m["gloss"], ATLAS, "gloss"), cream] + grooves


def slot(m):
    """The slot: its trough, the shaft under its door, and the door, its origin on its hinge."""
    rim, floor, d = slot_outline(), L.SLOT["floor"], L.DOOR
    rows = []
    front, rear = L.SLOT["y"]

    def steep(moved, at, into):
        """Along its sides the trough is steep, for the cartridge and the door; only its ends slope."""
        if at[1] < front + 2.5:
            return moved[0], at[1] + min(into, 0.9)
        return (moved[0], at[1] - min(into, 0.45)) if at[1] > rear - 2.5 else moved
    for into, t in ((0.0, 1.0), (0.35, 0.82), (0.9, 0.5), (1.7, 0.22), (3.0, 0.05), (4.4, 0.0)):
        ring_ = [steep(p, at, into) for p, at in zip(inset(rim, into) if into else rim, rim)]
        rows.append([(x, y, floor + (L.dome_z(*o) - floor) * t) for (x, y), o in zip(ring_, rim)])
    trough = strip("slot", rows, m["satin"], closed=True)
    (x0, x1), (y0, y1) = d["x"], d["y"]
    wide, back = d["notch"]

    def door_plan(grow):
        a, b, c, e, f = x0 - grow, x1 + grow, y0 - grow, back + grow, y1 + grow
        return [(a, c), (b, c), (b, e), (b - wide, e), (b - wide, f), (a + wide, f), (a + wide, e), (a, e)]
    room = [(x, y - (1.9 if y < y0 else 0.0)) for x, y in door_plan(0.4)]      # in front, for the door to hang in
    shaft = strip("shaft", [ring_of(door_plan(0.4), d["z"] + 0.1), ring_of(door_plan(0.4), d["z"] - 0.4), ring_of(room, d["z"] - 0.4),
                            ring_of(room, 5.0)], m["satin"], closed=True)
    # What the trough's floor is round the door: its two ends, and the corners the door lacks.
    sx0, sx1 = L.SLOT["x"]
    floor_ = [(sx0 + 4.0, x0 - 0.5, y0 + 0.8, y1 - 0.8), (x1 + 0.5, sx1 - 4.0, y0 + 0.8, y1 - 0.8),
              (x0 - 0.6, x0 + wide - 0.5, back + 0.5, y1 - 0.2), (x1 - wide + 0.5, x1 + 0.6, back + 0.5, y1 - 0.2)]
    ends = [box("floor", a, b, c, e, floor - 0.4, floor + 0.02, m["satin"]) for a, b, c, e in floor_]
    door = prism_z("door", [(x, y - y0) for x, y in door_plan(0.0)], -d["thick"], 0.0, m["satin"])
    bevel(door, 0.35, segments=1)
    marks = [box("mark", x - 0.25, x + 0.25, 2.0, 9.0, -0.2, 0.05, m["satin"]) for x in (x0 + 13.0, x1 - 13.0)]
    door = join([coloured(door, m["satin"], ATLAS, "body")] + [coloured(k, m["satin"], ATLAS, "dark") for k in marks], "door")
    hinge = Vector((0.0, y0, d["z"]))
    door.data.transform(Matrix.Translation(hinge))
    return [coloured(trough, m["satin"], ATLAS, "body"), coloured(shaft, m["satin"], ATLAS, "dark")] + [
        coloured(e, m["satin"], ATLAS, "body") for e in ends], (door, hinge, 0.0)


def words(m, name, up, over, mat, tone):
    """A word of the lettering standing out of a surface: its face, over it by `over`, and its edges."""
    loops = L.lettering(name)
    sheet = Sheet()
    for loop in loops:
        sheet.line(loop, lambda x, y: up(x, y) + over, closed=True)
    keep = lambda x, y: sum(inside(loop, x, y) for loop in loops) % 2 == 1  # noqa: E731
    parts = [sheet.build(name, keep, mat)]
    if over > 0.3:
        for loop in loops:
            area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1]))
            hole = sum(inside(other, *loop[0]) for other in loops if other is not loop) % 2 == 1
            path = loop if (area > 0) != hole else loop[::-1]
            parts.append(strip("edge", [ring_of(path, lambda x, y: up(x, y) - 0.1), ring_of(path, lambda x, y: up(x, y) + over)],
                               mat, closed=True))
    return coloured(join(parts, name), mat, ATLAS, tone)


# ---- The ends, the bottom half and the sockets --------------------------------------------------------------------------

def below(y, upper):
    """Under a place on the chamfer's upper edge: its lower edge's point, and the seam's. At the ends of the side both run on
    across the plan's cut corner."""
    (ya, _), (yb, _) = L.LOW_EDGE[0], L.LOW_EDGE[-1]
    foot, (y0, y1) = L.WIDTH / 2, L.TURNS
    for turn, start, corner, edge, plan_ in ((y0, -96.0, (L.SIDE, *L.LOW_EDGE[0]), SIDE_ROWS[FIRST], L.CORNER_FRONT),
                                             (y1, 98.0, (L.SIDE, *L.LOW_EDGE[-1]), SIDE_ROWS[LAST], L.CORNER_BACK)):
        if (y - start) * (turn - start) > 0:
            t = (y - start) / (turn - start)
            (px, ps), (py, pc) = plan_
            return Vector(corner).lerp(Vector((edge[3], edge[1], edge[2])), t), Vector((ps + (px - ps) * t, pc + (py - pc) * t, L.SEAM[1]))
    low = L.straight([(-96.0, ya), (-60.0, -60.0), (84.0, 84.0), (98.0, yb)], y)
    seam = L.straight([(-96.0, L.CORNER_FRONT[1][1]), (-60.0, -60.0), (84.0, 84.0), (98.0, L.CORNER_BACK[1][1])], y)
    return Vector((L.SIDE, low, L.straight(L.LOW_EDGE, low))), Vector((foot, seam, L.SEAM[1]))


def end(m, side):
    """One end (-1 left, 1 right): its chamfer, its edges rounded, its side and the two cut corners. The left's has the vent let
    into it."""
    rows, ys, vent_ = [[] for _ in range(8)], [], L.VENT["y"]
    for k in range(FIRST, LAST + 1):
        _, y, z, w = SIDE_ROWS[k]
        inner = 0.0 if k in (FIRST, LAST) else 1.0
        upper = Vector((w, y, z))
        lower, foot = below(y, upper)
        down = (lower - upper).normalized() if inner else Vector((0.0, 0.0, -1.0))
        room = min(1.0, (lower - upper).length / 4.0) * inner      # less rounding where the chamfer runs out
        a, b = Vector((sheet_x(k), y, z)), upper + down * EDGE_OUT * room
        c, e = lower - down * 0.8 * room, lower - Vector((0.0, 0.0, 0.8 * room))
        t = (lower.z - min(L.VENT["foot"], lower.z - 1.0)) / (lower.z - foot.z)
        for row, p in zip(rows, (a, a * 0.25 + upper * 0.5 + b * 0.25, b, c, c * 0.25 + lower * 0.5 + e * 0.25, e, lower.lerp(foot, t), foot)):
            row.append((side * p.x, p.y, p.z))
        ys.append(y)
    open_ = lambda r, i: side < 0 and r < 6 and vent_[0] - 1e-3 <= ys[i] and ys[i + 1] <= vent_[1] + 1e-3  # noqa: E731
    face = strip("end", rows[::-1], m["satin"], keep=lambda r, i: not open_(6 - r, i))
    if side < 0:
        face.data.flip_normals()
    return coloured(face, m["satin"], ATLAS, "body")


def vent(m):
    """The vent: its recess over the left end's edge, and its ribs."""
    v = L.VENT
    x0, (y0, y1), deep = v["x"], v["y"], L.TOP - v["floor"]
    slant = deep * 0.42
    outer = [(x0, L.TOP), (-L.EDGE[0], L.TOP), (-L.SIDE, L.EDGE[2]), (-L.SIDE - 0.4, v["foot"])]
    inner = [(x0, v["floor"]), (-L.EDGE[0] + slant, v["floor"]), (-L.SIDE + deep, L.EDGE[2] - slant), (-L.SIDE + deep, v["foot"])]
    floor = strip("vent", [[(x, y0, z) for x, z in inner], [(x, y1, z) for x, z in inner]], m["satin"])
    if sum(p.normal.z for p in floor.data.polygons) < 0:
        floor.data.flip_normals()
    parts = [floor]
    for y, facing in ((y0, 1.0), (y1, -1.0)):
        wall = strip("wall", [[(x, y, z) for x, z in inner], [(x, y, z) for x, z in outer]], m["satin"])
        if wall.data.polygons[0].normal.y * facing < 0:
            wall.data.flip_normals()
        parts.append(wall)
    parts += [box("wall", x0 - 0.02, x0 + 0.3, y0, y1, v["floor"], L.TOP - 0.05, m["satin"]),
              box("wall", outer[-1][0] + 0.1, inner[-1][0], y0, y1, v["foot"] - 0.3, v["foot"] + 0.02, m["satin"])]
    for part in parts:
        coloured(part, m["satin"], ATLAS, "dark")
    top_, side_ = L.TOP, L.SIDE
    rib = [(v["rib_x"], v["floor"] - 0.2), (v["rib_x"], top_ - 0.3), (v["rib_x"] - 0.3, top_), (-L.EDGE[0] + 0.4, top_),
           (-L.EDGE[0] - 0.4, top_ - 0.4), (-side_ + 0.4, L.EDGE[2] + 0.4), (-side_, L.EDGE[2] - 0.4), (-side_ - 0.2, v["rib_foot"]),
           (inner[2][0] + 0.2, v["rib_foot"]), (inner[2][0] + 0.2, inner[2][1]), (inner[1][0] + 0.2, v["floor"] - 0.2)]
    for k in range(v["ribs"]):
        y = v["first"] - k * v["pitch"]
        parts.append(coloured(prism_y("rib", rib, y - v["width"] / 2, y + v["width"] / 2, m["satin"]), m["satin"], ATLAS, "body"))
    return parts


def wall_at(z, front):
    """The y of the front's or the back's wall at a height: the top half's leans in."""
    if z <= L.SEAM[1]:
        return L.FRONT if front else L.BACK
    return at_s(up_front(z) if front else up_back(z))[0]


def recess(m, name, x, z, deep, region):
    """A shallow recess in the front (deep > 0) or the back, across the seam: its walls and its printed floor, which leans with
    the wall it's in."""
    (x0, x1), (z0, z1) = x, z
    corners = rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 1.2 if deep > 1 else 0.3, 2)
    corners = [q for a, b in zip(corners, corners[1:] + corners[:1]) for q in
               ([a, (a[0], L.SEAM[1])] if (a[1] - L.SEAM[1]) * (b[1] - L.SEAM[1]) < 0 else [a])]
    wall = strip("wall", [[(a, wall_at(b, deep > 0) + d, b) for a, b in corners] for d in (0.0, deep)], m["satin"], closed=True)
    if deep < 0:
        wall.data.flip_normals()
    floor = strip(name, [[(a, wall_at(b, deep > 0) + deep, b) for a in (x0, x1)] for b in (z0, L.SEAM[1], z1)], m["satin"])
    if floor.data.polygons[0].normal.y * deep > 0:
        floor.data.flip_normals()
    uv = ATLAS.uv(region, x1 - x0, z1 - z0)
    paint(floor, m["satin"], (lambda co: uv(co.x - x0, z1 - co.z)) if deep > 0 else (lambda co: uv(x1 - co.x, z1 - co.z)), everywhere)
    return [coloured(wall, m["satin"], ATLAS, "body"), floor]


def plan(d=0.0):
    """The bottom half's plan, anticlockwise, moved in by d."""
    (fx, fs), (fy, fc) = L.CORNER_FRONT
    (bx, _), (by, bc) = L.CORNER_BACK
    points = [(-fx, fy), (fx, fy), (fs, fc), (fs, bc), (bx, by), (-bx, by), (-fs, bc), (-fs, fc)]
    return inset(points, d) if d else points


def open_up(obj, unwanted):
    """Deletes the faces unwanted(middle, normal) accepts."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if unwanted(f.calc_center_median(), f.normal)], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()


def bottom(m):
    """The bottom half with the seam over it, the sockets' recesses, the headphones' socket, and what's underneath."""
    shell = solid("bottom", [[(x, y, z) for x, y in plan(d)] for z, d in ((L.UNDER, 5.0), (5.0, 2.2), (8.2, 0.35), (L.SEAM[0], 0.0))],
                  m["satin"])
    p, r = L.PORTS, L.REAR
    boolean(shell, box("ports", *p["x"], L.FRONT - 5.0, L.FRONT + p["deep"], p["z"][0], 30.0, m["satin"]))
    boolean(shell, box("rear", *r["x"], L.BACK - r["deep"], L.BACK + 5.0, r["z"][0], 30.0, m["satin"]))
    open_up(shell, lambda c, n: n.z > 0.9 and c.z > L.SEAM[0] - 0.1)      # no lid: the cartridge comes down through it
    coloured(shell, m["satin"], ATLAS, "body")
    around_ = plan()                                       # the seam's groove, but for where the sockets' recesses cross it
    around_ = around_[:1] + [(x, L.FRONT) for x in p["x"]] + around_[1:5] + [(x, L.BACK) for x in reversed(r["x"])] + around_[5:]
    gaps = [k for k, a in enumerate(around_) if a in ((p["x"][0], L.FRONT), (r["x"][1], L.BACK))]
    seam = strip("seam", [[(x, y, z) for x, y in inset(around_, d)] for d, z in ((0.05, L.SEAM[0]), (1.0, L.SEAM[0]), (1.0, L.SEAM[1]),
                                                                                (0.05, L.SEAM[1]))],
                 m["satin"], closed=True, keep=lambda _, k: k not in gaps)
    parts = [shell, coloured(seam, m["satin"], ATLAS, "dark")]
    parts += recess(m, "ports", p["x"], p["z"], p["deep"], "ports")
    parts += recess(m, "rear", r["x"], r["z"], -r["deep"], "rear")
    (jx, jz), jr = L.JACK["at"], L.JACK["r"]
    for radius, low, high, tone in ((jr, -0.6, 0.35, "steel"), (L.JACK["hole"], 0.2, 0.4, "dark")):
        ring_ = lathe("jack", [(radius, low), (radius, high), (0.0, high)], m["satin"], 18)
        ring_.data.transform(Matrix.Translation((jx, L.FRONT, jz)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
        parts.append(coloured(ring_, m["satin"], ATLAS, tone))
    door = [box("line", L.WIDTH / 2 - 0.6, L.WIDTH / 2 + 0.03, y - 0.25, y + 0.25, 8.0, L.SEAM[0], m["satin"]) for y in (-37.3, 78.5)]
    parts += [coloured(d, m["satin"], ATLAS, "dark") for d in door]
    return parts + underneath(m)


def underneath(m):
    """The feet, the screws, the two vents and the labels, from Solomon203's photograph and one of a European one."""
    parts, z = [], L.UNDER
    for x, y in ((107.0, 89.0), (4.0, 89.0), (-117.0, 89.0), (121.0, -79.0), (4.0, -79.0), (-117.0, -79.0)):
        dot = prism_z("screw", [(x + 3.2 * math.cos(2 * math.pi * k / 10), y + 3.2 * math.sin(2 * math.pi * k / 10)) for k in range(10)],
                      z - 0.05, z + 0.5, m["satin"])
        parts.append(coloured(dot, m["satin"], ATLAS, "dark"))
    for y0, y1 in ((40.0, 59.0), (-56.0, -37.0)):
        parts += [coloured(box("vent", x - 1.0, x + 1.0, y0, y1, z - 0.05, z + 0.5, m["satin"]), m["satin"], ATLAS, "dark")
                  for x in range(-108, -28, 5)]
    parts += [coloured(box("label", x0, x1, -11.0, 24.0, z - 0.1, z + 0.5, m["satin"]), m["satin"], ATLAS, "cart")
              for x0, x1 in ((27.5, 106.0), (-24.5, 22.0))]
    parts += [coloured(prism_z("foot", stadium(x, y, 26.0, 7.0, 5), 0.0, z + 0.5, m["satin"]), m["satin"], ATLAS, "dark")
              for x in (-92.0, 92.0) for y in (-78.0, 78.0)]
    return parts


def light(m):
    """The POWER light in the strip, lit and unlit (swapped by depth)."""
    (x, y), r = L.LIGHT["at"], L.LIGHT["r"]
    z = L.ring_z(x, y)
    place = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.atan2(L.RING_Z[0] - L.RING_Z[1], L.RING[1] - L.RING[0]), 4, "X")
    out = {}
    for name, tone in (("light", "lit"), ("light_off", "unlit")):
        lens = coloured(lathe(name, [(r, -0.8), (r, 0.12), (r * 0.6, 0.3), (0.0, 0.36)], m["gloss"], 14), m["gloss"], ATLAS, tone)
        lens.data.transform(place)
        out[name] = (lens, Vector((x, y, z)), 0.0)
    bezel = lathe("bezel", [(r + 0.55, -0.5), (r + 0.55, 0.06), (0.0, 0.06)], m["satin"], 18)
    bezel.data.transform(place)
    return out, coloured(bezel, m["satin"], ATLAS, "dark")


def build(m):
    """The console: its parts that never move, and those that do, {name: (object, where it moves from, the panel's lean
    there)}, each where it stands. The light is baked by lit()."""
    slider, moving = controls(m)
    trough, moving["door"] = slot(m)
    lights, bezel = light(m)
    moving.update(lights)
    still = [top(m), platform_wall(m), slider, bezel] + panel_face(m) + disc(m) + ring(m) + trough + [end(m, -1), end(m, 1)] + vent(m) + bottom(m)
    still.append(words(m, "16-bit", plate_z, L.LETTERS_UP, m["gloss"], "gold"))
    still.append(words(m, "mega-drive", lambda x, y: L.base_z(y), 0.06, m["satin"], "white"))
    still.append(sega(m))
    return still, moving


def sega(m):
    """SEGA's mark on the shelf: the printed face let into it, its ground the shelf's own colour."""
    x0, x1, y0, y1 = L.MARK
    steps = 4
    rows = [[(x, y0 + (y1 - y0) * k / steps, L.base_z(y0 + (y1 - y0) * k / steps) + 0.05) for x in (x0, x1)] for k in range(steps + 1)]
    face = strip("sega", rows, m["satin"])
    uv = ATLAS.uv("mark", x1 - x0, y1 - y0)
    paint(face, m["satin"], lambda co: uv(co.x - x0, y1 - co.y), everywhere)
    return face


# ---- The light in it ---------------------------------------------------------------------------------------------------
def tone_of(swatches, size, uv):
    for name, (x, y) in swatches.items():
        if abs(uv[0] - x / size[0]) < 1e-4 and abs(uv[1] - (1 - y / size[1])) < 1e-4:
            return name
    return None


def lit(objects, blockers, yaw=L.YAW, pitch=L.PITCH, swatches=L.SWATCHES, size=(L.ATLAS, L.ATLAS), reach=14.0, strength=0.65, rays=96,
        boxes=L.BOXES, lamps=L.LAMPS):
    """Bakes the shade in objects' hollows (relief.shade) and the light on their black parts into their vertex colours. yaw
    and pitch: how the card turns them to the viewer; boxes and lamps: sheen()'s."""
    shade(objects, blockers, reach=reach, strength=strength, rays=rays, ground=0.0)
    for obj in objects:
        mesh = obj.data
        layer, uvs = mesh.color_attributes["Shade"], mesh.uv_layers[0].data
        normals = [Vector(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            tone = tone_of(swatches, size, uvs[p.loop_indices[0]].uv)
            if tone not in L.BLACK:
                continue
            for i in p.loop_indices:
                v = layer.data[i].color[0] * L.sheen(tone, L.seen(normals[i], yaw, pitch), boxes, lamps)
                layer.data[i].color = (v, v, v, 1.0)


def finished(obj, angle=SMOOTH):
    """Smooths an object, its large faces keeping their own normals beside its small ones, its sharp edges kept."""
    smoothed(obj, angle)
    weighted = obj.modifiers.new("normals", "WEIGHTED_NORMAL")
    weighted.keep_sharp = True
    weighted.weight = 100
    cartridge.apply_modifiers(obj)
    return obj


def slope_normal(surface, x, y):
    """Which way a surface, its height surface(x, y), faces."""
    e = 0.2
    return Vector(((surface(x - e, y) - surface(x + e, y)) / (2 * e), (surface(x, y - e) - surface(x, y + e)) / (2 * e), 1.0)).normalized()


def true_normals(obj):
    """Gives the console's curved faces the normals of the surfaces they follow: their triangles are uneven, and their own
    would break up the light. A corner is on a surface if it is at its height and its face looks the same way, near enough."""
    mesh = obj.data
    flat_top = lambda x, y: L.base_z(min(L.BACK, max(-106.1, y)))  # noqa: E731

    def surfaces(r, x, y):
        if r < L.DISC + 0.05:
            return (L.dome_z, plate_z)
        if r < L.RING[1] + 0.05:
            return (L.ring_z,)
        wall = lambda a, b: L.wall_z(math.hypot(a - L.CENTRE[0], b - L.CENTRE[1]), math.atan2(a - L.CENTRE[0], b - L.CENTRE[1]))  # noqa: E731
        return (wall, flat_top) if r < 98.0 else (flat_top,)
    normals = [Vector(n.vector) for n in mesh.corner_normals]
    for p in mesh.polygons:
        for i in p.loop_indices:
            x, y, z = mesh.vertices[mesh.loops[i].vertex_index].co
            if z < 28.0 or abs(y) > 105.9:
                continue
            middle = p.center
            for surface in surfaces(math.hypot(middle.x - L.CENTRE[0], middle.y - L.CENTRE[1]), x, y):
                if abs(surface(x, y) - z) < 0.06:
                    n = slope_normal(surface, x, y)
                    if n.dot(p.normal) > 0.9:
                        normals[i] = n
                        break
    mesh.normals_split_custom_set(normals)
    return obj


def welded(objects, name):
    """Joins parts and merges the points where they meet."""
    whole = join(objects, name)
    bm = bmesh.new()
    bm.from_mesh(whole.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
    bm.to_mesh(whole.data)
    bm.free()
    return whole


# ---- The cartridge -----------------------------------------------------------------------------------------------------

def cart(m):
    """The cartridge, standing on its connector at its origin, its label to the front."""
    plain = materials(dict(cart_case="#FFFFFF", cart_label="#FFFFFF", cart_pcb="#FFFFFF"), dict(cart_case=0.45, cart_label=0.4, cart_pcb=0.35))
    part = cartridge.build({"case": plain["cart_case"], "label": plain["cart_label"], "pcb": plain["cart_pcb"]}, whole_label=True)
    x0, y0, w, h = L.REGIONS["label"]
    uvs = part.data.uv_layers[0].data
    label = [p for p in part.data.polygons if part.data.materials[p.material_index].name == "cart_label"]
    own = {i: tuple(uvs[i].uv) for p in label for i in p.loop_indices}
    kinds = [mat.name for mat in part.data.materials]
    part.data.materials.append(m["satin"])
    for p in part.data.polygons:
        kind = kinds[p.material_index]
        for i in p.loop_indices:
            if kind == "cart_label":
                u, v = own[i]
                uvs[i].uv = ((x0 + u * w) / L.ATLAS, 1 - (y0 + (1 - v) * h) / L.ATLAS)
            else:
                uvs[i].uv = ATLAS.swatch("cart" if kind == "cart_case" else "pcb")(None)
        p.material_index = len(kinds)
    while len(part.data.materials) > 1:
        part.data.materials.pop(index=0)
    return part


# ---- The focused clip --------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def cart_height(f):
    """How far over its seat the cartridge is."""
    above = L.CART["above"]
    if f < 16 or f >= 200:
        return above
    if f < 32:
        return above * (1 - ease_in(phase(f, 16, 32)))
    if f < 184:
        return -1.6 * math.sin(math.pi * phase(f, 32, 38))
    return above * ease_out(phase(f, 184, 197))


def door_swing(f):
    """How far the cartridge holds the door open, in degrees: its foot pushes it down as it comes in, and the door follows
    it back up."""
    d = L.DOOR
    foot = L.CART["seat"] + cart_height(f) if 8 <= f < 200 else 999.0
    under = d["z"] - foot                                  # how deep the foot is under the closed door
    if under <= 0.0:
        return 0.0
    reach = L.CART["y"] - 6.0 - d["y"][0]                  # from the hinge to the foot's front edge, which does the pushing
    if under >= reach * math.tan(math.radians(d["open"])):
        return d["open"]
    return math.degrees(math.atan2(under, reach))


def timeline(f):
    size = back_out(phase(f, 8, 16)) if f < 100 else 1 - ease_in(phase(f, 195, 200))
    cartridge_ = Pose(z=cart_height(f), scale=HIDDEN if f < 8 or f >= 200 else max(HIDDEN, size))
    on = smooth(phase(f, 42, 47)) * (1 - smooth(phase(f, 170, 175)))
    glow = 46 <= f < 173
    t = phase(f, 66, 160)
    k = math.sin(math.pi * t)
    sink = Pose(z=-1.6)
    press = 1.7 * tap(f, 162)                              # RESET goes in square to the panel
    lean = RESET_LEAN[0]
    return {"cartridge": cartridge_, "power": Pose(x=L.POWER["on"] * on),
            "reset": Pose(y=press * math.sin(lean), z=-press * math.cos(lean)), "door": Pose(pitch=-door_swing(f)),
            "light": Pose() if glow else sink, "light_off": sink if glow else Pose(),
            "dpad": Pose(pitch=7.0 * k * math.sin(2 * math.pi * 3.0 * t), roll=7.0 * k * math.cos(2 * math.pi * 2.0 * t)),
            "a": Pose(z=-1.8 * max(tap(f, f0) for f0 in (74, 98, 122, 146))),
            "b": Pose(z=-1.8 * max(tap(f, f0) for f0 in (84, 110, 134))),
            "c": Pose(z=-1.8 * max(tap(f, f0) for f0 in (92, 118, 140, 154)))}


RESET_LEAN = [0.0]                           # the panel's lean under RESET, set by main()


# ---- Main --------------------------------------------------------------------------------------------------------------

def console_materials(images):
    printed = bpy.data.images.load(os.path.join(images, "megadrive_print.png"))
    return materials(dict.fromkeys(("satin", "gloss"), "#FFFFFF"), {k: ROUGHNESS[k] for k in ("satin", "gloss")},
                     dict(satin=printed, gloss=printed))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = console_materials(images)
    still, moving = build(m)
    RESET_LEAN[0] = moving["reset"][2]
    whole = true_normals(finished(welded(still, "megadrive")))
    for obj, _, _ in moving.values():
        finished(obj)
    lit([whole] + [o for o, _, _ in moving.values()], [whole, moving["door"][0], moving["power"][0], moving["reset"][0]])
    if "nopad" not in args:
        import mega_drive_pad                              # here, not at the top: it imports this module
        pad_image = bpy.data.images.load(os.path.join(images, "megadrive_pad.png"))
        m.update(materials(dict.fromkeys(("pad", "pad_gloss"), "#FFFFFF"), {k: ROUGHNESS[k] for k in ("pad", "pad_gloss")},
                           dict(pad=pad_image, pad_gloss=pad_image)))
        pad, buttons = mega_drive_pad.build(m)
        whole = join([whole, pad], "megadrive")
        moving.update(buttons)
    parts = {}
    for name, (obj, where, _) in moving.items():
        obj.data.transform(Matrix.Translation(-where))
        parts[name] = (obj, where)
    cart_ = cart(m)
    shade([cart_], [cart_], reach=6.0, strength=0.4, rays=24)
    parts["cartridge"] = (cart_, Vector(((L.SLOT["x"][0] + L.SLOT["x"][1]) / 2, L.CART["y"], L.CART["seat"])))
    finish("megadrive", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Mega Drive", shaded=True)


if __name__ == "__main__":
    main()
