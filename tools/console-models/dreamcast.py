"""The console theme's Dreamcast system model (godot/themes/console/models/systems/dreamcast.glb): the European
Dreamcast and its controller with a VMU in its slot. With dreamcastnajp, the North American and Japanese one, the same
but for its orange swirls (dreamcastnajp.glb, from dreamcastnajp_print.png and dreamcastnajp_media.png).

Built in Blender from dreamcast_layout.py's measurements, whose docstring says what the console's shapes are and how
they were measured. The body is walls round its plan (the lower shell, the seam, the upper shell and its rounded edge)
under a top that is one curved sheet (relief.py), POWER's and OPEN's dishes and the clear tip pressed into it, the lid's
opening left out of it; the lid is another sheet of the same surface, with the creases, the lens and its own underside,
over the well. The ports' panel is a sheet standing on the front, each port's dish pressed into it. The controller is
dreamcast_pad.py's, its cable running back under its left grip to port A. The printing is two textures
(dreamcast_print.py's), projected from above onto the tops and from in front onto the front. The launcher draws no
shadows, so what the hollows would hold is baked into the vertex colours (relief.shade).

A node tree: a root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer, the
top tipped up; then the model spec's fit: standing on y = 0, centred, the largest side 1 m) holding the set; the set
holding the lid (on its hinge), the GD-ROM (waiting over the well, shrunk to nothing), POWER and OPEN, the power light
(the tip glowing orange, sunk while off), the VMU's screens (blank and lit, swapped by depth), and the controller's
stick, A and X.

The `focused` clip (8 s, looping): OPEN, the lid swings up, the GD-ROM comes down onto the spindle and the lid shuts;
POWER, the light comes on and the VMU shows the game's ship; the stick turns while A and X fire; then POWER again, OPEN,
the GD-ROM rises out and goes, and the lid shuts.

Three materials (case, media, disc) and two 1024² textures, within the system model budget. Run from the repo root:

    python tools/console-models/dreamcast_print.py artifacts/dreamcast
    blender -b --factory-startup --python tools/console-models/dreamcast.py -- artifacts/dreamcast godot/themes/console/models/systems/dreamcast.glb
    python tools/console-models/dreamcast_print.py artifacts/dreamcast dreamcastnajp
    blender -b --factory-startup --python tools/console-models/dreamcast.py -- artifacts/dreamcast godot/themes/console/models/systems/dreamcastnajp.glb dreamcastnajp
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dreamcast_layout as L  # noqa: E402
import dreamcast_pad  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, curve, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, key, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, box, export, join, material, new_object, triangles  # noqa: E402
from relief import Sheet, inside, lathe, shade, strip  # noqa: E402
from saturn import disc, inset  # noqa: E402

TILT_YAW = -24.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 37.0    # degrees about the horizontal: the top tips up towards the viewer
ROUGHNESS = dict(case=0.6, media=0.6, disc=0.2)
SINK = 1.6                # how far an unshown light or screen sinks

PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
TOP = PRINT.uv("top", L.WIDTH, L.DEPTH)
FRONT = PRINT.uv("front", L.WIDTH, 60.0)
CX, CY = L.LID["at"]
RIM = L.LID["r"] + L.LID["gap"]                             # the opening's radius
SPLIT = L.WEDGE[0][0] + 0.9                                 # where the body's top edge stops at the back, either side


def top_uv(co):
    return TOP(co.x + L.WIDTH / 2, L.DEPTH - co.y)


def front_uv(co):
    return FRONT(co.x + L.WIDTH / 2, 70.0 - co.z)


def round_(cx, cy, r, count, a0=0.0, a1=360.0):
    """Points round an arc from a0 to a1 degrees; a whole circle without its last point twice."""
    steps = count if abs(a1 - a0) >= 360.0 else count - 1
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / steps)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / steps))) for k in range(count)]


def between(a, b, count):
    """count points from a to b, both ends included."""
    return [tuple(p + (q - p) * k / (count - 1) for p, q in zip(a, b)) for k in range(count)]


# ---- The body --------------------------------------------------------------------------------------------------------

def plan():
    """The console's plan, anticlockwise from above from the back's left split, and how many points come before the
    back's right split: up to there it is the body's own top edge, after it the back under the wedge."""
    half, r, back = L.WIDTH / 2, L.CORNER, L.DEPTH
    front = L.front_y(half - r)
    points = [(-SPLIT, back)] + round_(-half + r, back - r, r, 5, 90.0, 180.0)
    points += between((-half, back - 14.0), (-half, front + r + 6.0), 18)
    points += round_(-half + r, front + r, r, 5, 180.0, 270.0)
    bow = [-84.0 + 6.0 * k for k in range(29)]
    bow = sorted(set(x for x in bow if abs(abs(x) - 62.0) > 2.5) | {-62.0, 62.0})
    points += [(x, L.front_y(x)) for x in bow]
    points += round_(half - r, front + r, r, 5, 270.0, 360.0)
    points += between((half, front + r + 6.0), (half, back - 14.0), 18)
    points += round_(half - r, back - r, r, 5, 0.0, 90.0) + [(SPLIT, back)]
    edge = len(points)
    return points + between((SPLIT, back), (-SPLIT, back), 6)[1:-1], edge


def edge_rows(around, edge):
    """The upper shell's rows from its foot to where the top begins, along the body's own top edge."""
    rows = [[(x, y, z) for x, y in inset(around, d)[:edge]] for d, z in ((0.2, L.SEAM + 0.3), (0.0, L.SEAM + 1.0),
                                                                        (0.4 * L.LEAN, L.PANEL["z"][1] - 1.0),
                                                                        (0.4 * L.LEAN, L.PANEL["z"][1] + 0.7))]
    for k in range(6):
        a = math.radians(18.0 * k)
        ring = inset(around, L.LEAN + L.ROUND * (1 - math.cos(a)))[:edge]
        rows.append([(x, y, L.top_z(x, y) - L.ROUND * (1 - math.sin(a))) for x, y in ring])
    return rows


def dip(x, y):
    """How far the clear tip's trough is below the top at a point."""
    mouth = CY - RIM
    wide = L.TIP["half"] * (y - L.TIP["point"]) / (mouth - L.TIP["point"])
    if y > mouth + 1.0 or wide <= 0 or abs(x) >= wide:
        return 0.0
    return 2.4 * wide / L.TIP["half"] * math.sqrt(1 - (x / wide) ** 2)


def body_z(x, y):
    return L.top_z(x, y) - dip(x, y)


def opening():
    """The lid's opening in the plan, from the back's right split down the groove, round the front and back up the
    other groove; its two ends are on the top's own edge."""
    x1, y1 = L.WEDGE[1]
    meet = math.degrees(math.atan2(y1 - CY, x1 + 1.5 - CX))
    start = (SPLIT, L.DEPTH - L.LEAN - L.ROUND)
    side = math.degrees(math.asin(L.TIP["half"] / RIM))     # the tip's corners, exactly on the rim
    corners = [-90.0 + side, -90.0 - side]
    turns = [meet - (180.0 + 2 * meet) * k / 60 for k in range(61)]
    turns = sorted([a for a in turns if min(abs(a - c) for c in corners) > 1.0] + corners, reverse=True)
    arc = [(CX + RIM * math.cos(math.radians(a)), CY + RIM * math.sin(math.radians(a))) for a in turns]
    groove = between(start, arc[0], 7)[:-1]
    return groove + arc + [(-x, y) for x, y in reversed(groove)]


def button_z(name, x, y):
    """The height of POWER's or OPEN's face: level across, or nearly, not following the slope it is set in."""
    bx, by = L.BUTTONS[name]
    out = 1 if bx > 0 else -1
    return L.BUTTONS["top"] - 0.07 * (x - bx) * out + 0.07 * (y - by)


def dish(name):
    """A button's dish: its rim on the top, its middle and its hole's edge, each (points, heights)."""
    (bx, by), r = L.BUTTONS[name], L.BUTTONS["r"] + 0.8
    ox, oy = math.copysign(L.DISH["out"], bx), L.DISH["back"]
    rim, middle, hole = [], [], []
    for k in range(32):
        c, s = math.cos(2 * math.pi * k / 32), math.sin(2 * math.pi * k / 32)
        along = c * ox + s * oy                            # the dish's circle met from the button's middle
        reach = along + math.sqrt(max(0.0, along ** 2 - ox * ox - oy * oy + L.DISH["r"] ** 2))
        reach = max(reach, r + 0.7)
        for ring, d in ((rim, reach), (middle, r + (reach - r) * 0.45), (hole, r)):
            ring.append((bx + c * d, by + s * d))
    edge = [min(L.top_z(x, y), button_z(name, x, y) - 1.5) for x, y in hole]
    mid = [z + (L.top_z(*p) - z) * 0.28 for z, p in zip(edge, middle)]
    return (rim, [L.top_z(*p) for p in rim]), (middle, mid), (hole, edge)


def top(m, rows, gap):
    """The body's top: the curved sheet between its rounded edge and the lid's opening, the buttons' dishes and the
    clear tip in it."""
    mat, rim = m["case"], [(x, y) for x, y, _ in rows[-1]]
    around = rim + gap[1:-1]
    sheet = Sheet()
    sheet.line(around, [z for _, _, z in rows[-1]] + [body_z(x, y) for x, y in gap[1:-1]], closed=True)
    holes, rims = [], []
    for name in ("power", "open"):
        rings = dish(name)
        for points, heights in rings:
            sheet.line(points, heights, closed=True)
        rims.append(rings[0][0])
        holes.append(rings[2])
    mouth = CY - RIM * math.cos(math.asin(L.TIP["half"] / RIM))
    for s in (-1, 1):
        sheet.line(between((s * L.TIP["half"], mouth), (0.0, L.TIP["point"]), 7), L.top_z)
    for k in range(1, 6):                                   # the trough's points
        y = L.TIP["point"] + (mouth - L.TIP["point"]) * k / 6
        for t in (-0.5, 0.0, 0.5):
            x = t * L.TIP["half"] * k / 6
            sheet.points.append(Vector((x, y)))
            sheet.heights.append(body_z(x, y))
    sheet.fill(lambda x, y: inside(around, x, y) and dip(x, y) == 0 and not any(inside(r, x, y) for r in rims),
               L.top_z, 5.5)
    part = sheet.build("top", lambda x, y: inside(around, x, y) and not any(inside(h[0], x, y) for h in holes), mat)
    paint(part, mat, top_uv, lambda c, n, kind: True)
    parts = [part]
    for points, heights in holes:                          # down each button's hole
        low = min(heights) - 3.0
        wall = strip("hole", [[(x, y, low) for x, y in reversed(points)],
                              [(x, y, z) for (x, y), z in reversed(list(zip(points, heights)))]], mat, closed=True)
        floor = strip("hole_floor", [[(x, y, low) for x, y in points],
                                     [(x, y, low) for x, y in inset(points, 4.0)]], mat, closed=True)
        parts += [coloured(wall, mat, PRINT, "gap"), coloured(floor, mat, PRINT, "gap")]
    return parts


def walls(m, around, edge):
    """The body's sides: the lower shell, the seam's groove, the upper shell and its rounded edge; the back under the
    wedge; the foot it stands on. The front is open behind the ports' panel."""
    mat, count = m["case"], len(around)

    def panel(i):
        (x0, y0), (x1, _) = around[i], around[(i + 1) % count]
        return y0 < 10.0 and max(abs(x0), abs(x1)) <= 62.01

    def ring(d, z):
        return [(x, y, z) for x, y in (inset(around, d) if d else around)]
    low = strip("lower", [ring(14.0, L.LOWER), ring(3.2, L.LOWER), ring(0.9, L.LOWER + 0.9), ring(0.2, L.LOWER + 2.8),
                          ring(0.0, L.SEAM - 0.2)], mat, closed=True, keep=lambda r, i: not panel(i))
    seam = strip("seam", [ring(0.0, L.SEAM - 0.2), ring(1.1, L.SEAM - 0.2), ring(1.1, L.SEAM + 0.3),
                          ring(0.2, L.SEAM + 0.3)], mat, closed=True, keep=lambda r, i: not panel(i))
    rows = edge_rows(around, edge)
    upper = strip("upper", rows, mat, keep=lambda r, i: not (r < 2 and panel(i)))
    paint(upper, mat, front_uv, lambda c, n, kind: n.y < -0.5 and n.z < 0.3 and c.z > L.SEAM)
    back = inset(around, 0.6)[edge - 1:] + inset(around, 0.6)[:1]
    behind = strip("behind", [[(x, y, L.SEAM + 0.3) for x, y in back], [(x, y, L.BACK["top"]) for x, y in back]], mat)
    ledge = strip("back_ledge", [[(x, y, L.BACK["top"]) for x, y in back],
                                 [(x, y - 12.0, L.BACK["top"]) for x, y in back]], mat)
    (w0, f0, b0), (w1, f1, b1) = L.FOOT["top"], L.FOOT["bottom"]
    foot = solid("foot", [[(x, y, z) for x, y in rounded(0.0, (f + b) / 2, 2 * w, b - f, 9.0, 4)]
                          for w, f, b, z in ((w1 - 1.5, f1 + 1.5, b1 - 1.5, 0.0), (w1, f1, b1, 1.5),
                                             (w0, f0, b0, L.LOWER + 0.5))], mat)
    for part, tone in ((low, "lower"), (seam, "line"), (behind, "case"), (ledge, "gap"), (foot, "lower")):
        coloured(part, mat, PRINT, tone)
    paint(upper, mat, PRINT.swatch("case"), lambda c, n, kind: not (n.y < -0.5 and n.z < 0.3 and c.z > L.SEAM))
    return [low, seam, upper, behind, ledge, foot], rows


def well(m, gap, rows):
    """Under the lid: the opening's wall, a dark ledge in the lid's gap, the well's floor with the drive's mechanism,
    the deck behind it and the spindle."""
    mat = m["case"]
    end = [(row[-1][0], row[-1][1], row[-1][2]) for row in rows[4:-1]]
    ends = [end, [(-x, y, z) for x, y, z in reversed(end)]]
    line = [(x, y, body_z(x, y)) for x, y in gap]
    line = ends[0] + line + ends[1]
    wall = strip("rim", [[(x, y, z - 3.0) for x, y, z in line], line], mat)
    flat = [(x, y) for x, y, _ in line]
    inner = []                                             # the ledge's inner edge: under the lid's own rim
    for i, (x, y) in enumerate(flat):
        a, b = Vector(flat[max(i - 1, 0)]), Vector(flat[min(i + 1, len(flat) - 1)])
        way = (b - a).normalized()
        inner.append((x + way.y * 2.6, y - way.x * 2.6))
    ledge = strip("ledge", [[(x, y, z - 3.0) for (x, y), (_, _, z) in zip(inner, line)],
                            [(x, y, z - 3.0) for x, y, z in line]], mat)
    drop = strip("drop", [[(x, y, L.WELL["floor"]) for x, y in inner],
                          [(x, y, z - 3.0) for (x, y), (_, _, z) in zip(inner, line)]], mat)
    r = L.LID["r"]
    floor = disc("floor", CX, CY, r, L.WELL["floor"] - 1.0, L.WELL["floor"], mat, 48)
    y0 = L.WELL["deck_y"]
    deck = solid("deck", [[(x, y, z) for x, y in ((-62.0, y0), (62.0, y0), (L.wedge_x(180.0) - 2.0, 187.0),
                                                  (-L.wedge_x(180.0) + 2.0, 187.0))]
                          for z in (L.WELL["floor"], L.WELL["deck"])], mat)
    spindle = lathe("spindle", [(16.0, 0.0), (16.0, 1.4), (14.0, 1.6), (8.0, 1.6), (7.0, 2.0), (7.0, 5.4), (6.0, 6.4),
                                (0.0, 6.6)], mat, 24)
    spindle.data.transform(Matrix.Translation((CX, CY, L.WELL["floor"])))
    for part, tone in ((wall, "wall"), (ledge, "gap"), (drop, "inside"), (floor, "inside"), (deck, "inside"),
                       (spindle, "black")):
        coloured(part, mat, PRINT, tone)
    view = PRINT.uv("well", 2 * r, 2 * r)
    paint(floor, mat, lambda co: view(co.x - CX + r, CY + r - co.y), lambda c, n, kind: n.z > 0.9)
    return [wall, ledge, drop, floor, deck, spindle]


def studs(m):
    """The five studs either side of the lid, each a small ramp facing it."""
    out = []
    for x, y in L.STUDS:
        for s in (-1, 1):
            way = Vector((s * x - CX, y - CY)).normalized()
            across, z = Vector((-way.y, way.x)), L.top_z(x, y)

            def at(u, v, h):
                p = Vector((s * x, y)) + way * u + across * v
                return (p.x, p.y, L.top_z(p.x, p.y) + h if h < 0 else z + h)
            stud = solid("stud", [[at(-1.7, -1.7, -0.5), at(1.7, -1.7, -0.5), at(1.7, 1.7, -0.5), at(-1.7, 1.7, -0.5)],
                                  [at(-1.2, -1.3, 0.9), at(1.2, -1.3, 0.8), at(1.2, 1.3, 0.8), at(-1.2, 1.3, 0.9)]],
                         m["case"])
            out.append(coloured(stud, m["case"], PRINT, "case"))
    return out


def side(m):
    """On the right side: the vents, and the modem's block behind them."""
    half, mat = L.WIDTH / 2, m["case"]
    (z0, z1), w = L.VENTS["z"], L.VENTS["half"]
    out = []
    for y in L.VENTS["y"]:
        for grow, tone, off in ((0.5, "wall", 0.12), (0.0, "vent", 0.2)):
            slot = rounded(y, (z0 + z1) / 2, 2 * (w + grow), z1 - z0 + 2 * grow, w + grow - 0.01, 4)
            bm = bmesh.new()
            bm.faces.new([bm.verts.new((half - 0.4 * L.LEAN * max(0.0, (z - 30.0) / 17.0) + off, a, z)) for a, z in slot])
            out.append(coloured(new_object("vent", bm, mat), mat, PRINT, tone))
    (y0, y1), (z0, z1) = L.MODEM["y"], L.MODEM["z"]
    edge = box("modem_gap", half - 4.0, half + 0.1, y0 - 0.4, y1, z0 + 3.0, z1 + 0.4, mat)
    block = box("modem", half - 26.0, half + 0.35, y0, y1, z0, z1, mat)
    bevel(block, 0.6, segments=2)
    under = solid("modem_under", [[(half - d - 40.0, y0 + d, z), (half - d, y0 + d, z), (half - d, y1 - d * 0.5, z),
                                   (half - d - 40.0, y1 - d * 0.5, z)] for d, z in ((9.0, L.MODEM["under"]),
                                                                                   (0.6, z0 + 0.7))], mat)
    return out + [coloured(edge, mat, PRINT, "line"), coloured(block, mat, PRINT, "case"),
                  coloured(under, mat, PRINT, "lower")]


def back(m):
    """What the back has: the mains inlet, A/V out, the serial port, the modem's socket, and vents."""
    x0, x1, z, count = L.BACK["vents"]
    holes = L.BACK["ports"] + [(x0 + (x1 - x0) * k / (count - 1), z, 1.8, 6.5) for k in range(count)]
    return [coloured(box("back_hole", x - w / 2, x + w / 2, L.DEPTH - 2.0, L.DEPTH + 0.15, z - h / 2, z + h / 2,
                         m["case"]), m["case"], PRINT, "black" if w > 5.0 else "vent") for x, z, w, h in holes]


# ---- The ports' panel ------------------------------------------------------------------------------------------------

def tub(x, half, z0, z1, corner):
    """A port's outline in the front (x, z): nearly square at the top, round at the bottom."""
    sink = min(half, (z1 - z0) * 0.62)
    low = [(x + half * math.cos(a), z0 + sink + sink * math.sin(a)) for a in [math.pi * (1 + k / 12) for k in range(13)]]
    high = [(x + s * (half - corner) + corner * math.cos(a), z1 - corner + corner * math.sin(a))
            for s, start in ((1, 0.0), (-1, math.pi / 2)) for a in [start + math.pi / 2 * k / 4 for k in range(5)]]
    return low + high


def ports(m):
    """The grey panel, proud of the bowed front, its ports' dishes pressed into it, and the ports in them."""
    mat, half, (z0, z1) = m["case"], L.PANEL["half"], L.PANEL["z"]

    def place(x, z, depth):
        return (x, L.front_y(x) - L.PANEL["proud"] + depth, z)
    around = []
    for x, z in rounded(0.0, (z0 + z1) / 2, 2 * half, z1 - z0, 2.0, 3):
        if around and abs(around[-1][0] - x) > 20.0:        # along the bow
            around += between(around[-1], (x, z), 14)[1:-1]
        around.append((x, z))
    around += between(around[-1], around[0], 5)[1:-1]
    sheet = Sheet()
    sheet.line(around, [0.7] * len(around), closed=True)
    sheet.line(inset(around, 0.7), lambda x, z: 0.0, closed=True)
    (p0, p1), (d0, d1), deep = L.PORTS["z"], L.PORTS["dish"], L.PORTS["dish_depth"]
    holes, parts = [], []
    for x in L.PORTS["x"]:
        hole = tub(x, L.PORTS["half"], p0, p1, 2.0)
        sheet.line(tub(x, L.PORTS["dish_half"], d0, d1, 3.6), lambda a, b: 0.0, closed=True)
        sheet.line(tub(x, L.PORTS["dish_half"] - 0.6, d0 + 0.8, d1 - 0.5, 3.4), lambda a, b: 0.7, closed=True)
        sheet.line(tub(x, L.PORTS["half"] + 0.9, p0 - 1.0, p1 + 0.6, 2.6), lambda a, b: deep, closed=True)
        sheet.line(hole, lambda a, b: deep, closed=True)
        holes.append(hole)
        end = deep + L.PORTS["depth"]
        inner = strip("port", [[place(a, b, end) for a, b in hole], [place(a, b, deep) for a, b in hole]], mat,
                      closed=True)
        inner.data.flip_normals()                          # seen from inside
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(place(a, b, end)) for a, b in hole])
        floor = new_object("port_floor", bm, mat)
        y = place(x, 0.0, deep)[1]
        plug = box("port_plug", x - 4.4, x + 4.4, y + 1.2, y + 9.0, p0 + 2.4, p0 + 7.2, mat)
        bevel(plug, 0.7, segments=1)
        pins = [box("pin", x + k * 2.2 - 0.45, x + k * 2.2 + 0.45, y + 2.0, y + 9.0, p0 + 7.2, p0 + 8.0, mat)
                for k in (-1, 0, 1)]
        parts += [coloured(inner, mat, PRINT, "black"), coloured(floor, mat, PRINT, "black"),
                  coloured(plug, mat, PRINT, "rubber")] + [coloured(p, mat, PRINT, "gold") for p in pins]
    sheet.fill(lambda x, z: z0 + 1 < z < z1 - 1 and abs(x) < half - 1, lambda x, z: 0.0, 9.0)
    face = sheet.build("panel", lambda x, z: inside(around, x, z) and not any(inside(h, x, z) for h in holes), mat,
                       place)
    paint(face, mat, front_uv, lambda c, n, kind: True)
    rim = strip("panel_side", [[place(x, z, 5.0) for x, z in around], [place(x, z, 0.7) for x, z in around]], mat,
                closed=True)
    return parts + [face, coloured(rim, mat, PRINT, "wall")]


# ---- The lid and the moving parts ------------------------------------------------------------------------------------

def lid_outline():
    """The lid's outline, anticlockwise from the crease on its right: round the wedge, then round the front. Each
    (x, y, whether it is on the flat of the wedge)."""
    x1, y1 = L.WEDGE[1]
    r, meet = L.LID["r"], math.atan2(y1 - CY, x1 - CX)
    rim = (CX + r * math.cos(meet), CY + r * math.sin(meet))
    back = (L.WEDGE[0][0], L.DEPTH - 0.4)
    right = [(x, y, True) for x, y in between(rim, back, 9)]
    behind = [(x, y, True) for x, y in between(back, (-back[0], back[1]), 14)[1:-1]]
    left = [(-x, y, True) for x, y, _ in reversed(right)]
    a0, a1 = 180.0 - math.degrees(meet) + 0.4, 360.0 + math.degrees(meet) - 0.4
    return right + behind + left + [(x, y, False) for x, y in round_(CX, CY, r, 72, a0, a1)]


def ridge(x, y):
    """How far the round lid stands above the wedge at its back: a step round its rim that dies away inwards."""
    r = math.hypot(x - CX, y - CY)
    return 0.6 * smooth(min(1.0, max(0.0, (r - 64.0) / 14.0))) if r < L.LID["r"] - 0.1 else 0.0


def lens():
    """The lens's outline, anticlockwise: its top edge sagging, its bottom edge round with the rim."""
    (tx, ty), (bx, by), sag = L.LENS["top"], L.LENS["bottom"], L.LENS["sag"]
    high = [(tx * t, ty - sag * (1 - t * t)) for t in [1 - k / 4 for k in range(9)]]
    low = [(bx * t, by - 0.5 * (1 - t * t)) for t in [-1 + k / 3 for k in range(7)]]
    return high + low


def lid_height(x, y, level=None):
    """The lid's height at a point, on the flat (level True), on the slope to the rim, or on whichever it is."""
    level = L.in_wedge(x, y) if level is None else level
    return L.lid_z(x, y, level) + (ridge(x, y) if level else 0.0)


def crease(sheet, within):
    """The creases, either side: the flat's edge and the slope's beside it, with rows of points along each that keep
    the bend to itself."""
    (x1, y1), (x2, y2) = L.WEDGE[1], L.CREASE
    for s, (shift, level) in ((s, edge) for s in (-1, 1) for edge in ((0.0, True), (0.35, False))):
        line = between((s * (x1 - 1.6 + shift), y1 - 1.6 - shift * 0.4), (s * (x2 + shift * 0.4), y2), 7)
        sheet.line(line, lambda x, y, level=level: lid_height(x, y, level))
        for x, y in ((x + s * (-off if level else off), y) for x, y in line[:-1] for off in (1.3, 3.0)):
            if inside(within, x, y):
                sheet.points.append(Vector((x, y)))
                sheet.heights.append(lid_height(x, y, level))


def lid_face(m, flat, ring):
    """The lid's top: the round lid and the wedge behind it, the lens let into its front."""
    mat, within = m["case"], [p for p, _ in ring]
    sheet = Sheet()
    sheet.line(within, [z for _, z in ring], closed=True)
    crease(sheet, within)
    x1, y1 = L.WEDGE[1]
    turn = math.degrees(math.atan2(y1 - CY, x1 - CX)) + 1.2
    for r in (L.LID["r"] - 0.3, L.LID["r"] + 0.1):           # the round lid's step, across the wedge
        sheet.line(round_(CX, CY, r, 36, turn, 180.0 - turn), lambda x, y: L.lid_z(x, y, True) + ridge(x, y))
    glass = lens()
    pane = inset(glass, 0.45)
    sheet.line(glass, lid_height, closed=True)
    sheet.line(pane, lambda x, y: lid_height(x, y) - 0.9, closed=True)
    lines = sheet.segments()
    slope = [p for r, n in ((77.0, 60), (72.0, 56), (66.5, 50), (61.5, 46)) for p in round_(CX, CY, r, n)]
    for x, y in slope:                                      # rows down the slope to the rim
        if not L.in_wedge(x, y) and not inside(glass, x, y) and min(math.dist(a, (x, y)) for a, _ in lines) > 2.0:
            sheet.points.append(Vector((x, y)))
            sheet.heights.append(lid_height(x, y))
    sheet.fill(lambda x, y: inside(flat, x, y) and not inside(glass, x, y)
               and (L.in_wedge(x, y) or math.hypot(x - CX, y - CY) < 58.0), lid_height, 8.0)
    face = sheet.build("lid", lambda x, y: inside(within, x, y), mat)
    paint(face, mat, top_uv, lambda c, n, kind: True)
    paint(face, mat, PRINT.swatch("wall"), lambda c, n, kind: inside(glass, c.x, c.y) and not inside(pane, c.x, c.y))
    return face


def lid(m):
    """The lid, one piece: its top, its rim and skirt, its underside; its origin on its hinge."""
    mat, points = m["case"], lid_outline()
    flat = [(x, y) for x, y, _ in points]
    ring = [(p, lid_height(*p, level)) for p, (_, _, level) in zip(inset(flat, 0.8), points)]

    def row(d, drop):
        return [(x, y, z - drop) for (x, y), (_, z) in zip(inset(flat, d) if d else flat, ring)]
    edge = strip("lid_edge", [row(0.0, 1.4), row(0.2, 0.5), [(*p, z) for p, z in ring]], mat, closed=True)
    skirt = strip("lid_skirt", [row(3.0, 3.0), row(3.0, L.LID["skirt"]), row(0.4, L.LID["skirt"]), row(0.0, 1.4)], mat,
                  closed=True)
    below, under = Sheet(), row(3.0, 3.0)
    foot = [(x, y) for x, y, _ in under]
    below.line(foot, [z for _, _, z in under], closed=True)
    below.fill(lambda x, y: inside(foot, x, y), lambda x, y: L.flat_z(x, y) - 3.0, 24.0)
    under_face = below.build("lid_under", lambda x, y: inside(foot, x, y), mat, flip=True)
    for part, tone in ((edge, "case"), (skirt, "skirt"), (under_face, "inside")):
        coloured(part, mat, PRINT, tone)
    whole = join([lid_face(m, flat, ring), edge, skirt, under_face], "lid")
    hinge = Vector((0.0, *L.LID["hinge"]))
    whole.data.transform(Matrix.Translation(-hinge))
    return whole, hinge


def buttons(m):
    """POWER and OPEN, each with where it goes, and the power light: the clear tip glowing, just over the tip."""
    out, mat, r = {}, m["case"], L.BUTTONS["r"]
    for name in ("power", "open"):
        bx, by = L.BUTTONS[name]
        rows = []
        for ring, z in ((r, -6.0), (r, -0.7), (r - 0.3, -0.2), (r - 1.0, 0.0), (r * 0.62, 0.45), (r * 0.3, 0.65)):
            rows.append([(x, y, button_z(name, bx + x, by + y) - L.BUTTONS["top"] + z)
                         for x, y in round_(0.0, 0.0, ring, 32)])
        part = solid(name, rows, mat)
        coloured(part, mat, PRINT, "button")
        paint(part, mat, lambda co, x=bx, y=by: top_uv(Vector((co.x + x, co.y + y, 0.0))), lambda c, n, kind: n.z > 0.6)
        out[name] = (part, Vector((bx, by, L.BUTTONS["top"])))
    mouth, sheet = CY - RIM, Sheet()
    point, half = L.TIP["point"] + 0.8, L.TIP["half"] - 0.6
    shape = between((0.0, point), (half, mouth), 6) + [(0.0, mouth - 0.2)] + between((-half, mouth), (0.0, point), 6)[:-1]
    sheet.line(shape, lambda x, y: body_z(x, y) + 0.5, closed=True)
    sheet.fill(lambda x, y: inside(shape, x, y), lambda x, y: body_z(x, y) + 0.5, 2.0)
    light = coloured(sheet.build("light", lambda x, y: inside(shape, x, y), mat), mat, PRINT, "lit")
    at = Vector((0.0, L.TIP["point"], L.top_z(0.0, L.TIP["point"])))
    light.data.transform(Matrix.Translation(-at))
    out["light"] = (light, at)
    return out


def gd_rom(m):
    """The GD-ROM, its middle at its origin, its label up."""
    r, t = L.DISC["r"], L.DISC["thickness"]
    part = disc("gd_rom", 0.0, 0.0, r, -t / 2, t / 2, m["disc"], 64)
    label = m["disc_uv"]
    paint(part, m["disc"], lambda co: label(co.x + r, r - co.y), lambda c, n, kind: True)
    return part


def cable(m, points):
    """The controller's cable: a tube along a smooth path through points."""
    path = [Vector(p) for p in curve(points, n=7)]
    bm = bmesh.new()
    rings, normal = [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(path):
        tangent = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        normal = (normal - tangent * normal.dot(tangent)).normalized()
        binormal = tangent.cross(normal)
        rings.append([bm.verts.new(p + (normal * math.cos(a) + binormal * math.sin(a)) * 2.5)
                      for a in [2 * math.pi * j / 8 for j in range(8)]])
    for a, b in zip(rings, rings[1:]):
        for j in range(8):
            bm.faces.new([a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return coloured(new_object("cable", bm, m["case"]), m["case"], PRINT, "cable")


# ---- The focused clip ------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def opening_at(f):
    if f < 10:
        return 0.0
    if f < 42:
        return back_out(phase(f, 10, 20), 1.4)
    if f < 176:
        return 1.0 - ease_in(phase(f, 42, 50))
    if f < 204:
        return back_out(phase(f, 176, 186), 1.4)
    return 1.0 - ease_in(phase(f, 204, 212))


def timeline(f):
    above = L.DISC["above"]
    if f < 20 or f >= 200:
        gd = Pose(z=above, scale=HIDDEN)
    elif f < 27:
        gd = Pose(z=above, scale=max(HIDDEN, back_out(phase(f, 20, 27))))
    elif f < 186:
        gd = Pose(z=above * (1 - ease_in(phase(f, 27, 38))), spin=-360.0 * 8.0 * phase(f, 58, 166))
    else:
        gd = Pose(z=above * ease_out(phase(f, 186, 196)), scale=max(HIDDEN, 1 - ease_in(phase(f, 194, 200))))
    on = 56 <= f < 168
    playing = 60 <= f < 168
    t = phase(f, 70, 164)
    k = math.sin(math.pi * t)
    return {"lid": Pose(pitch=L.LID["open"] * opening_at(f)), "gd_rom": gd,
            "open": Pose(z=-1.8 * max(tap(f, 7), tap(f, 173))), "power": Pose(z=-1.8 * max(tap(f, 54), tap(f, 166))),
            "light": Pose() if on else Pose(z=-2 * SINK),
            "vmu_on": Pose() if playing else Pose(z=-SINK), "vmu_off": Pose(z=-SINK) if playing else Pose(),
            "stick": Pose(pitch=16.0 * k * math.sin(2 * math.pi * 3.0 * t),
                          roll=16.0 * k * math.cos(2 * math.pi * 2.0 * t)),
            "a": Pose(z=-2.0 * max(tap(f, f0) for f0 in (78, 102, 126, 150))),
            "x": Pose(z=-2.0 * max(tap(f, f0) for f0 in (90, 114, 138, 158)))}


# ---- Main ------------------------------------------------------------------------------------------------------------

def paints(images, kind):
    """The materials, and what dreamcast_pad.py paints the controller with."""
    atlases = {n: bpy.data.images.load(os.path.join(images, f"{kind}_{n}.png")) for n in ("print", "media")}
    m = {name: material(name, L.COLOURS["print"], r, atlases["print" if name == "case" else "media"])
         for name, r in ROUGHNESS.items()}
    media = Atlas(L.ATLAS, L.MEDIA)
    x0, x1, y0, y1 = L.PAD_VIEW
    pad = media.uv("pad", x1 - x0, y1 - y0)
    left, right, bottom, high = L.PAD["screen"]
    m.update(pad_uv=lambda co: pad(co.x - x0, y1 - co.y), pad_case=lambda co: pad(2.0, 2.0),
             disc_uv=media.uv("disc", 2 * L.DISC["r"], 2 * L.DISC["r"]),
             cable=lambda o: coloured(o, m["case"], PRINT, "cable"),
             **{n: media.uv(n, right - left, high - bottom) for n in ("vmu_off", "vmu_on")})
    return m


def lead(m, start, way):
    """The plug in port A and the cable to it, back under the controller's left grip."""
    port = Vector((L.PORTS["x"][0], L.front_y(L.PORTS["x"][0]) + L.PORTS["dish_depth"] - 1.0, sum(L.PORTS["z"]) / 2))
    plug, end, back = plugs.place(*plugs.dreamcast(lambda o: coloured(o, m["case"], PRINT, "case"), m["cable"]),
                                  m["case"], port, (0.0, -1.0, 0.0))
    path = [start, start + way * 14.0 + Vector((-3.0, 0.0, -4.0))] + L.PAD["lead"] + [end + back * 16.0, end]
    return [smoothed(p) for p in plug] + [smoothed(cable(m, path))]


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    kind = args[2] if len(args) > 2 else "dreamcast"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = L.FPS
    m = paints(images, kind)

    around, edge = plan()
    sides, rows = walls(m, around, edge)
    gap = opening()
    case = [smoothed(p) for p in sides + top(m, rows, gap) + well(m, gap, rows) + ports(m)]
    shade(case, case, ground=0.0)
    small = [smoothed(p) for p in studs(m) + side(m) + back(m)]
    pad, moving, start, way = dreamcast_pad.controller(m)
    small += lead(m, start, way)
    shade(small, small, strength=0.0)
    whole = join(case + small + pad, "dreamcast")

    root = bpy.data.objects.new("dreamcast_root", None)
    scene.collection.objects.link(root)
    whole.parent = root
    moving.update(buttons(m))
    moving["lid"] = lid(m)
    moving["gd_rom"] = (gd_rom(m), Vector((CX, CY, L.WELL["floor"] + 4.0)))
    nodes = {}
    for name, (part, where) in moving.items():
        smoothed(part).parent = whole
        part.location = where
        nodes[name] = part
    shade(list(nodes.values()), list(nodes.values()), strength=0.0)

    tilt = Matrix.Rotation(math.radians(TILT_PITCH), 4, "X") @ Matrix.Rotation(math.radians(TILT_YAW), 4, "Z")
    points = [tilt @ v.co for v in whole.data.vertices] + [tilt @ (nodes["lid"].location + v.co)
                                                          for v in nodes["lid"].data.vertices]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    size = hi - lo
    root.matrix_world = Matrix.Scale(1 / max(size), 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2,
                                                                             -lo.z)) @ tilt

    key("focused", nodes, timeline, L.LENGTH)
    meshes = [whole] + list(nodes.values())
    print(f"Dreamcast: {sum(triangles(o.data) for o in meshes)} triangles ({triangles(whole.data)} the set), "
          f"{len({mat.name for o in meshes for mat in o.data.materials})} materials, "
          f"size {size.x:.1f} x {size.y:.1f} x {size.z:.1f} mm tilted, before the fit")
    export([root] + meshes, out, animations=True, shaded=True)


if __name__ == "__main__":
    main()
