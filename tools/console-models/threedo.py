"""The console theme's 3DO system model (godot/themes/console/models/systems/3do.glb): a Panasonic FZ-1, the R.E.A.L. 3DO Interactive
Multiplayer of 1993, and its controller, plugged in in front of it.

Built in Blender from the real one's measurements (threedo_layout.py: its photographs' cameras solved with its shape). The case is one
outline, straight walls between four fluted pods (outline()), its top's edge rounded over; the pods run down to round feet, the walls
between them stop short and step in below. The plate on the top is a curved sheet with Panasonic sunk into it, its letters cut from the
real logo's outlines. In the front are the tray's door in its hole, the strip with the marks, the light guides along the strip's top edge
and the port under it. The controller is threedo_pad.py's, its lead run to the FZ-1's own plug.

Dark plastic loses its shape on a dark grid, so the way each face turns to the light (threedo_layout.plastic) and the shade in the hollows
(relief.shade) are baked into the vertex colours. The lights are the real one's: READY red and ACCESS green, as their LEDs are on its
board, each lighting its guide from end to end.

A node tree (card.finish()): the root holding the set; the set holding the tray (its door and the plate with the disc's well, inside the
body until it slides out) which holds the CD (home in its well, shrunk to nothing), POWER, OPEN/CLOSE, the two lit guides (shrunk to
nothing), and the controller's D-pad, A, B and C.

The `focused` clip (8 s, looping) plays a game: POWER goes in and READY lights; OPEN/CLOSE goes in and the tray slides out, the CD drops into
its well, and OPEN/CLOSE again takes it in; ACCESS flickers while the game loads; the D-pad rocks and A, B and C are pressed. Then the tray
slides out, the CD lifts off and goes, the tray goes back, and POWER goes off.

Three materials (case, gloss, disc) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/threedo_print.py artifacts/3do
    blender -b --factory-startup --python tools/console-models/threedo.py -- artifacts/3do godot/themes/console/models/systems/3do.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plugs  # noqa: E402
import threedo_layout as L  # noqa: E402
import threedo_pad as pad  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import rect, soft, spread  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.58, gloss=0.5, disc=0.25)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
PLASTIC = {"case", "under", "strip", "door", "pad", "ring", "plug", "cable", "name", "tray", "guide"}     # the tones light is baked into in full
ON = 0.06                                                   # how far what lies on a face stands out of it


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def printed(obj, mat, name, place, faces):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def patch(name):
    return rect(*L.VIEWS[name])


def upright(co):
    return co.x, co.z


# ---- The case --------------------------------------------------------------------------------------------------------------------

def pod_arc(d=0.0):
    """The front right pod's flutes from the front wall round to the side, d in from the outline: points anticlockwise."""
    (cx, cy), r = L.PODS[1], L.POD["r"]

    def ends(radius, inset):
        """The angles where the pod meets the front wall and the side."""
        return (180 + math.degrees(math.asin((cy - L.FRONT - inset) / radius)), 360 + math.degrees(math.acos((L.SIDE - inset - cx) / radius)))
    angles = L.arc(*ends(r, 0.0))
    (first, last), radii = ends(r - d, d), [L.flute(a) - d for a in angles]
    angles[0], angles[-1], radii[0], radii[-1] = first, last, r - d, r - d
    return [(cx + rr * math.cos(math.radians(a)), cy + rr * math.sin(math.radians(a))) for a, rr in zip(angles, radii)]


def corners(d=0.0):
    """The four pods' arcs, anticlockwise from the front right one."""
    one = pod_arc(d)
    back = [(x, L.DEPTH - y) for x, y in reversed(one)]
    return [one, back, [(-x, y) for x, y in reversed(back)], [(-x, y) for x, y in reversed(one)]]


def outline(d=0.0):
    """The case's outline from above, anticlockwise, d in from its walls."""
    out = []
    arcs = corners(d)
    for k, arc in enumerate(arcs):
        a, b = Vector(arc[-1]), Vector(arcs[(k + 1) % 4][0])
        out += arc + [tuple(a + (b - a) * j / 8) for j in range(1, 8)]
    return out


def top(m):
    """What faces up round the plate, its edge rounded over onto the walls and the pods."""
    mat, e = m["case"], L.EDGE
    rows = [[(x, y, L.DECK - z) for x, y in outline(d)] for d, z in ((0.0, e), (0.3 * e, 0.3 * e), (e, 0.0))]
    edge = tint(smoothed(strip("edge", rows, mat, closed=True), 60.0), mat, "case")
    outer, hole = outline(e), L.plate_line(L.PLATE["flare"] - 0.4)
    keep = lambda x, y: inside(outer, x, y) and not inside(hole, x, y)  # noqa: E731
    sheet = CutSheet()
    sheet.cut([(outer, True), (hole, True)], lambda x, y: L.DECK)
    sheet.fill(keep, lambda x, y: L.DECK, 11.0, clear=0.45)
    return [edge, tint(sheet.build("deck", keep, mat), mat, "case")]


def pods(m):
    """The pods' fluted walls down to their feet, with the line where the case's halves meet, and the feet."""
    mat, foot, low = m["case"], L.POD["foot"], L.LOW["top"]
    rows = [(foot, 0.0), (low, 0.0), (L.SEAM - 0.35, 0.0), (L.SEAM - 0.2, 0.5), (L.SEAM + 0.2, 0.5), (L.SEAM + 0.35, 0.0), (L.DECK - L.EDGE, 0.0)]
    whole, inner = corners(), corners(0.5)
    parts = []
    for (cx, cy), line, sunk in zip([L.PODS[k] for k in (1, 3, 2, 0)], whole, inner):
        wall = strip("pod", [[(x, y, z) for x, y in (sunk if d else line)] for z, d in rows], mat)
        tint(smoothed(wall, 24.0), mat, "case")
        paint(wall, mat, ATLAS.swatch("seam"), lambda c, n, kind: abs(c.z - L.SEAM) < 0.34)
        first, last = (math.degrees(math.atan2(y - cy, x - cx)) for x, y in (line[-1], line[0]))
        turn = L.arc(first, last if last > first else last + 360.0, 3)
        radii = [L.POD["r"], *(L.flute(a) for a in turn[1:-1]), L.POD["r"]]
        ring = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a, r in zip(turn, radii)]
        behind = tint(smoothed(strip("pod_in", [[(x, y, z) for x, y in ring] for z in (foot, low + 1.0)], mat), 24.0), mat, "case")
        base = lathe("foot", [*reversed(L.FOOT), (L.FOOT[0][0] - 3.0, foot + 0.01)], mat, 48)
        base.data.transform(Matrix.Translation((cx, cy, 0.0)))
        parts += [wall, behind, tint(smoothed(base, 40.0), mat, "under")]
    return parts


def plate(m):
    """The raised plate: its wall, its curved top with R.E.A.L. printed on it, and Panasonic sunk into it."""
    mat, name = m["case"], L.NAME
    rows = [[(x, y, L.DECK if down is None else L.plate_z(x, y) - down) for x, y in L.plate_line(d)]
            for d, down in ((L.PLATE["flare"], None), (0.35, 1.3), (0.0, 0.5), (-0.35, 0.12), (-1.0, 0.0))]
    wall = tint(smoothed(strip("plate", rows, mat, closed=True), 60.0), mat, "case")
    letters = [[(round(x, 3), round(y, 3)) for x, y in loop] for loop in L.outlines("panasonic", name["width"] / 100, name["at"])]
    outer = [(x, y) for x, y, _ in rows[-1]]
    cut = lambda x, y: sum(inside(loop, x, y) for loop in letters) % 2 == 1  # noqa: E731
    keep = lambda x, y: inside(outer, x, y) and not cut(x, y)  # noqa: E731
    sheet = CutSheet()
    sheet.cut([(outer, True), (patch("real"), True)] + [(loop, True) for loop in letters], L.plate_z)
    sheet.fill(keep, L.plate_z, 15.0, clear=0.5)
    face = tint(smoothed(sheet.build("plate_top", keep, mat), 40.0), mat, "case")
    x0, x1, y0, y1 = L.VIEWS["real"]
    printed(face, mat, "real", lambda co: (co.x, co.y), lambda c, n, kind: x0 < c.x < x1 and y0 < c.y < y1)
    parts = [wall, face]
    sunk = lambda x, y: L.plate_z(x, y) - name["deep"]  # noqa: E731
    floor = CutSheet()
    floor.cut([(loop, True) for loop in letters], sunk)
    parts.append(tint(floor.build("name", cut, mat), mat, "name"))
    for loop in letters:
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1]))
        hole = sum(inside(other, *loop[0]) for other in letters if other is not loop) % 2 == 1
        line = loop if (area > 0) == hole else loop[::-1]    # a letter's wall faces into it: its outline runs clockwise, a counter's anticlockwise
        walls = strip("letter", [[(x, y, sunk(x, y)) for x, y in line], [(x, y, L.plate_z(x, y)) for x, y in line]], mat, closed=True)
        parts.append(tint(walls, mat, "name"))
    return parts


# ---- The walls between the pods --------------------------------------------------------------------------------------------------

def flat(name, mat, tone, columns, rows, place, way):
    """A flat wall in a grid, so the shade has corners to lie on: place(column, row) stands each corner, all facing way."""
    faces = [([place(a, c), place(b, c), place(b, d), place(a, d)], way) for a, b in zip(columns, columns[1:]) for c, d in zip(rows, rows[1:])]
    return tint(quads(name, faces, mat), mat, tone)


def front(m):
    """The front between its pods: the wall with the door's hole, the strip with the marks and its lights' guides, the port under it."""
    case, gloss = m["case"], m["gloss"]
    y, ahead = L.FRONT, (0.0, -1.0, 0.0)
    half, z1, (sx, (s0, s1)) = 89.0, L.DECK - L.EDGE, (L.STRIP["x"], L.STRIP["z"])
    hx, h0, h1 = L.DOOR["hole"]
    face = rect(-half, half, h0, z1)
    hole = [(-hx, h0), (hx, h0), (hx, h1 - 1.0), (hx - 1.0, h1), (1.0 - hx, h1), (-hx, h1 - 1.0)]
    keep = lambda u, v: inside(face, u, v) and not inside(hole, u, v)  # noqa: E731
    sheet = CutSheet()
    sheet.cut([(face, True), (hole, True)] + [([(x, h1), (x, z1)], False) for x in (-44.0, -22.0, 0.0, 22.0, 44.0)], lambda u, v: 0.0)
    wall = tint(sheet.build("front", keep, case, lambda u, v, h: (u, y, v)), case, "case")
    parts = [wall] + well(hole, lambda u, v, h: (u, y - h, v), L.DOOR["deep"], case, "dark", "dark", tint=tint)
    marks = flat("strip", gloss, "strip", spread(-sx, sx, 22.0), [s0, (s0 + s1) / 2, s1], lambda u, v: (u, y, v), ahead)
    parts.append(printed(marks, gloss, "front", upright, lambda c, n, kind: True))
    lean = y + L.STRIP["lean"]
    bar = lambda a, b: ([(a, y, s1), (b, y, s1), (b, lean, h0), (a, lean, h0)], (0, -1, 0.5))  # noqa: E731
    ready, access = L.LIGHTS["ready"], L.LIGHTS["access"]
    parts.append(tint(quads("lip", [([(-sx, y, h0), (sx, y, h0), (sx, lean, h0), (-sx, lean, h0)], (0, 0, -1))], case), case, "dark"))
    parts.append(tint(quads("ledge", [bar(ready[1], access[0])], gloss), gloss, "strip"))
    parts.append(tint(quads("guides", [bar(*ready), bar(*access)], gloss), gloss, "guide"))
    ends = [([(way * sx, y, s1), (way * sx, lean, h0), (way * sx, y, h0)], (-way, 0, 0)) for way in (-1, 1)]
    parts.append(tint(quads("cheeks", [([(way * a, y, z) for a, z in rect(sx, half, s0, h0)], ahead) for way in (-1, 1)] + ends, case), case, "case"))
    low, z0 = L.LOW["front"], L.LOW["bottom"]
    across = spread(-half, half, 22.0)
    parts.append(flat("under_strip", case, "under", across, [y, low], lambda u, v: (u, v, s0), (0, 0, -1)))
    (px, pz), port = L.PORT["at"], L.PORT
    d = [(px + a, pz + b) for a, b in plugs.d_outline(port["top"], port["bottom"], port["h"], 2.6)]
    face = rect(-83.0, 83.0, z0, s0)
    keep = lambda u, v: inside(face, u, v) and not inside(d, u, v)  # noqa: E731
    sheet = CutSheet()
    sheet.cut([(face, True), (d, True), (patch("word"), True)] + [([(x, z0), (x, s0)], False) for x in (-60.0, -30.0, 0.0)], lambda u, v: 0.0)
    wall = tint(sheet.build("front_low", keep, case, lambda u, v, h: (u, low, v)), case, "case")
    x0, x1, w0, w1 = L.VIEWS["word"]
    printed(wall, case, "word", upright, lambda c, n, kind: x0 < c.x < x1 and w0 < c.z < w1)
    return parts + [wall] + well(d, lambda u, v, h: (u, low - h, v), port["deep"], case, "dark", "dark", tint=tint)


def side(m, way):
    """A side between its pods (way 1 the right one, -1 the left): its bar, its vents, the wall set back under it."""
    mat, x = m["case"], L.SIDE
    r, dx, low = L.POD["r"], x - L.POD_X, L.LOW
    reach = math.sqrt(r * r - dx * dx) - 1.0
    ys = spread(r + reach, L.DEPTH - r - reach, 13.0)
    (b0, b1), bar = L.RAIL["z"], L.RAIL["out"]
    profile = ((low["top"], 0.0), (L.SEAM - 0.35, 0.0), (L.SEAM - 0.2, -0.5), (L.SEAM + 0.2, -0.5), (L.SEAM + 0.35, 0.0), (b0, 0.0), (b0 + 0.3, bar),
               (b1 - 0.5, bar), (b1, 0.0), (L.DECK - L.EDGE, 0.0))
    line = ys if way > 0 else ys[::-1]
    wall = tint(smoothed(strip("side", [[(way * (x + d), y, z) for y in line] for z, d in profile], mat), 30.0), mat, "case")
    paint(wall, mat, ATLAS.swatch("seam"), lambda c, n, kind: abs(c.z - L.SEAM) < 0.34)
    inner = math.sqrt(r * r - (low["side"] - L.POD_X) ** 2) - 1.5
    under = spread(r + inner, L.DEPTH - r - inner, 22.0)
    parts = [wall, flat("side_step", mat, "under", under, [low["side"], x], lambda y, u: (way * u, y, low["top"]), (0, 0, -1)),
             flat("side_low", mat, "case", under, [low["bottom"], low["top"]], lambda y, z: (way * low["side"], y, z), (way, 0, 0))]
    v, w = L.VENTS, L.VENTS["width"] / 2
    slots = [(v["first"] + g * v["apart"] + k * v["step"], *v["z"], x) for g in range(v["groups"]) for k in range(v["group"])]
    if way < 0:
        slots += [(y + 4.2 * k, z0, z1, at) for (z0, z1, y), at in zip(L.LOW_VENTS, (x, low["side"])) for k in range(9)]
        w = 1.5
    else:
        (y0, y1, z0, z1), (n0, n1, m0, m1) = L.MOVIE["door"], L.MOVIE["notch"]
        slots += [((n0 + n1) / 2, m0, m1, x)]
        lines = [(y0, y0 + 0.5, z0, z1), (y1 - 0.5, y1, z0, z1), (y0, n0, z1 - 0.5, z1), (n1, y1, z1 - 0.5, z1)]
        parts.append(tint(quads("movie", [([(x + ON, y, z) for y, z in rect(*box_)], (1, 0, 0)) for box_ in lines], mat), mat, "dark"))
    shapes = [soft(y - (9.0 if z1 - z0 < 7.0 else w), y + (9.0 if z1 - z0 < 7.0 else w), z0, z1, 1.2, 1) for y, z0, z1, _ in slots]
    vents = quads("vents", [([(way * (at + ON), y, z) for y, z in shape], (way, 0, 0)) for shape, (_, _, _, at) in zip(shapes, slots)], mat)
    return parts + [tint(vents, mat, "dark")]


def behind(m):
    """The back between its pods, printed, and the underside."""
    mat, low = m["case"], L.LOW
    z1 = L.DECK - L.EDGE
    wall = flat("back", mat, "case", spread(-89.0, 89.0, 22.0), [low["bottom"], 28.0, L.SEAM, z1], lambda u, v: (u, L.DEPTH - L.FRONT, v), (0, 1, 0))
    printed(wall, mat, "back", lambda co: (-co.x, co.z), lambda c, n, kind: True)
    x, y0, y1 = low["side"], low["front"], L.DEPTH - L.FRONT
    base = flat("base", mat, "under", spread(-x, x, 60.0), spread(y0, y1, 60.0), lambda u, v: (u, v, low["bottom"]), (0, 0, -1))
    return [wall, base]


# ---- What moves ------------------------------------------------------------------------------------------------------------------

def tab(m, name):
    """POWER or OPEN/CLOSE: a bronze bar round its pod's front, its word moulded in it; its origin at its middle, and where it goes."""
    mat, (r0, r1), (z0, z1), half = m["case"], L.TABS["r"], L.TABS["z"], L.TABS["half"]
    cx, cy = L.PODS[("power", "open").index(name)]
    middle, rows = (z0 + z1) / 2, []
    ring = ((r0, z0), (r1 - 0.9, z0), (r1 - 0.2, z0 + 0.4), (r1, z0 + 1.2), (r1, z1 - 1.8), (r1 - 0.5, z1 - 0.6), (r1 - 1.6, z1), (r0, z1))
    steps = 16
    for k in range(steps + 1):
        a = 270.0 - half + 2 * half * k / steps
        end = {0: 1.0, 1: 0.18, steps - 1: 0.18, steps: 1.0}.get(k, 0.0)
        rows.append([(cx + (r - 1.6 * end * (r > r0 + 0.1)) * math.cos(math.radians(a)), cy + (r - 1.6 * end * (r > r0 + 0.1)) * math.sin(math.radians(a)),
                      middle + (z - middle) * (1 - 0.16 * end)) for r, z in ring])
    part = tint(smoothed(solid(name, rows, mat), 40.0), mat, "bronze")
    turn = lambda co: ((math.degrees(math.atan2(co.y - cy, co.x - cx)) + 90.0) * math.pi / 180 * r1, co.z - middle + 0.3)  # noqa: E731
    printed(part, mat, name, turn, lambda c, n, kind: math.hypot(n.x, n.y) > 0.95 and math.hypot(c.x - cx, c.y - cy) > r1 - 0.3 and abs(turn(c)[0]) < 14.0)
    at = Vector((cx, cy - r1, middle))
    part.data.transform(Matrix.Translation(-at))
    return part, at


def light(m, name):
    """A light guide lit from end to end, lying on its place in the strip's top edge."""
    a, b = L.LIGHTS[name]
    y, (z0, z1), lean = L.FRONT - 0.12, L.LIGHTS["z"], L.STRIP["lean"]
    at = Vector(((a + b) / 2, y, (z0 + z1) / 2))
    bar = quads(name, [([(a + 0.3, y, z0), (b - 0.3, y, z0), (b - 0.3, y + lean, z1), (a + 0.3, y + lean, z1)], (0, -1, 0.5))], m["gloss"])
    bar.data.transform(Matrix.Translation(-at))
    return tint(bar, m["gloss"], dict(ready="red", access="green")[name]), at


def tray(m):
    """The tray, its origin at its door's middle: the door with its gold Panasonic, the plate behind it with the disc's well; and where the CD
    lies in it."""
    mat, gloss, d, t = m["case"], m["gloss"], L.DOOR, L.TRAY
    y, (z0, z1), x = L.FRONT - d["out"], d["z"], d["x"]
    door = box("door", -x, x, y, y + 5.0, z0, z1, gloss)
    bevel(door, 0.6, segments=2, angle=40)
    tint(smoothed(door, 40.0), gloss, "door")
    name = quads("name", [([(u, y - ON, v) for u, v in patch("door")], (0, -1, 0))], gloss)
    printed(name, gloss, "door", upright, lambda c, n, kind: True)
    (t0, t1), (back, r), sunk = t["z"], t["well"], t["sunk"]
    outer, y0, y1 = t["x"], y + 5.0, y + t["depth"]
    plan, middle = rect(-outer, outer, y0, y1), (0.0, y + back)
    ring = [(round(middle[0] + r * math.cos(2 * math.pi * k / 56), 3), round(middle[1] + r * math.sin(2 * math.pi * k / 56), 3)) for k in range(56)]
    keep = lambda u, v: inside(plan, u, v) and not inside(ring, u, v)  # noqa: E731
    sheet = CutSheet()
    sheet.cut([(plan, True), (ring, True)], lambda u, v: t1)
    bed = tint(sheet.build("bed", keep, mat), mat, "tray")
    rim = strip("rim", [[(u, v, z) for u, v in plan] for z in (t0, t1)], mat, closed=True)
    foot = quads("tray_foot", [([(u, v, t0) for u, v in plan], (0, 0, -1))], mat)
    parts = [door, name, bed, tint(rim, mat, "tray"), tint(foot, mat, "dark")]
    parts += well(ring, lambda u, v, h: (u, v, t1 + h), sunk, mat, "tray", "tray", tint=tint)
    spot = [(u, v, t1 - sunk + ON) for u, v in soft(-19.0, 19.0, y + 30.0, y + 119.0, 18.9, 8)]
    parts.append(tint(quads("slot", [(spot, (0, 0, 1))], mat), mat, "dark"))                  # what the drive's hub and lens come up through
    at = Vector((0.0, y, (z0 + z1) / 2))
    part = join(parts, "tray")
    part.data.transform(Matrix.Translation(-at))
    return part, at, Vector((0.0, middle[1], t1 - sunk + L.DISC["thickness"] / 2 + 0.2)) - at


def disc(m):
    """The CD, its middle at its origin, its label up."""
    r, hole, t, mat = L.DISC["r"], L.DISC["hole"], L.DISC["thickness"] / 2, m["disc"]
    part = smoothed(lathe("disc", [(hole, t), (hole, -t), (r, -t), (r, t), (hole, t)], mat, 60), 40.0)
    uv = Atlas(L.DISC_ATLAS, dict(label=(0, 0, L.DISC_ATLAS, L.DISC_ATLAS))).uv("label", 2 * r, 2 * r)
    paint(part, mat, lambda co: uv(r - 0.8, 0.4), lambda c, n, kind: True)
    paint(part, mat, lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.9)
    return part


def plug(body, cable):
    """The FZ-1's own plug: a flat block, seven ridges across its top, drawn in to a ribbed relief."""
    nose = plugs.along("nose", [(-5.0, plugs.d_outline(14.6, 11.4, 7.6, 1.8)), (0.5, plugs.d_outline(14.6, 11.4, 7.6, 1.8))], None)
    shell = plugs.along("plug", [(0.2, plugs.rect(16.6, 10.6, 1.6)), (1.0, plugs.rect(17.4, 11.4, 1.8)), (25.0, plugs.rect(17.4, 11.4, 1.8)),
                                 (27.0, plugs.rect(15.6, 10.0, 1.8))], None)
    ridges = [plugs.along("ridge", [(y, [(x, z + 5.8) for x, z in plugs.rect(13.6, 0.8, 0.3, 1)]) for y in (at, at + 1.2)], None) for at in (5.0, 7.6, 10.2, 12.8, 15.4, 18.0, 20.6)]
    relief, end = plugs.ribbed("relief", 26.5, [(1.8, 4.6), (0.8, 4.6), (0.8, 3.6), (1.8, 4.2), (0.8, 4.2), (0.8, 3.4), (2.4, 3.8), (0.0, 2.4)], None)
    return [(body, nose), (body, shell), *((body, ridge) for ridge in ridges), (cable, relief)], end


def controller(m):
    """The controller where it lies, its lead and its plug: what stands still, and what moves with where it goes."""
    mat, frame = m["case"], pad.stand(L.PAD_AT, L.PAD_TURN)
    x0, x1, y0, y1 = L.VIEWS["pad"]
    face = ATLAS.uv("pad", x1 - x0, y1 - y0)
    still = pad.shell(mat, lambda x, y: face(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y))), tint)
    for part in still:
        part.data.transform(frame)
    moving = {}
    for name, (part, at) in pad.parts(mat, tint).items():
        part.data.transform(frame.to_3x3().to_4x4())
        moving[name] = (part, frame @ at)
    body = lambda o: tint(o, mat, "plug")  # noqa: E731
    (px, pz), low = L.PORT["at"], L.LOW["front"]
    parts, end, out = plugs.place(*plug(body, body), mat, Vector((px, low, pz)), (0.0, -1.0, 0.0))
    path = [*L.CABLE, end + out * 7.0 + Vector((0.0, 0.0, -3.0)), end]
    return still + [smoothed(part, 40.0) for part in parts] + [pad.cable(frame, path, mat, tint)], moving


# ---- The light in it -------------------------------------------------------------------------------------------------------------

def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (threedo_layout.plastic) over its shade: all of it into the plastic, less into the coloured parts."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            full = tone is None or tone in PLASTIC
            for i in p.loop_indices:
                v = L.plastic(normals[i])
                v = layer.data[i].color[0] * (v if full else 0.55 + 0.45 * v)
                layer.data[i].color = (v, v, v, 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

DROP = 46.0          # how far over its well the CD appears
PRESSES = dict(power=(4, 228), open=(14, 58, 184), a=(128, 144, 168), b=(152,), c=(160, 176))
ROCKS = [(120, 128, 0.0, 7.0), (134, 142, 7.0, 0.0), (180, 188, 0.0, -7.0)]   # f0, f1, pitch, roll


def tap(f, f0, hold=2):
    """A press at f0: down in two frames, held, back up in three."""
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def out(f):
    """How far the tray is out, 0 to 1."""
    if f < 60:
        return smooth(phase(f, 18, 34))
    if f < 186:
        return 1 - smooth(phase(f, 62, 78))
    if f < 218:
        return smooth(phase(f, 188, 204))
    return 1 - smooth(phase(f, 220, 234))


def disc_at(f):
    """The CD's pose: it appears over the well once the tray is out, drops in, rides in and out with it, lifts off and goes."""
    if f < 36 or f >= 220:
        return Pose(scale=HIDDEN)
    if f < 44:
        return Pose(z=DROP, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 36, 42)))
    if f < 54:
        return Pose(z=DROP * (1 - ease_in(phase(f, 44, 54))))
    if f < 206:
        return Pose()
    return Pose(z=DROP * ease_out(phase(f, 206, 214)), scale=max(HIDDEN, 1 - ease_in(phase(f, 212, 220))))


def timeline(f):
    reading = 80 <= f < 118 and (f // 3) % 4 != 3
    poses = {"tray": Pose(y=-L.TRAY["travel"] * out(f)), "disc": disc_at(f), "ready": Pose() if 8 <= f < 232 else Pose(scale=HIDDEN),
             "access": Pose() if reading else Pose(scale=HIDDEN)}
    for name, frames in PRESSES.items():
        d = max(tap(f, f0) for f0 in frames)
        poses[name] = Pose(y=1.5 * d) if name in ("power", "open") else Pose(z=-1.5 * d)
    pitch = roll = 0.0
    for f0, f1, a, b in ROCKS:
        t = smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f1, f1 + 4)))
        pitch, roll = pitch + a * t, roll + b * t
    poses["dpad"] = Pose(pitch=pitch, roll=roll)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name + ".png"))  # noqa: E731
    sheet = load("threedo_print")
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict(case=sheet, gloss=sheet, disc=load("threedo_disc")))

    still, pressed = controller(m)
    everything = top(m) + pods(m) + plate(m) + front(m) + side(m, 1) + side(m, -1) + behind(m) + still
    drawer, at, seat = tray(m)
    parts = {"tray": (drawer, at), "disc": (disc(m), seat, "tray"), **{name: tab(m, name) for name in ("power", "open")},
             **{name: light(m, name) for name in L.LIGHTS if name != "z"}, **pressed}
    for name, spec in parts.items():
        spec[0].location = spec[1] + (at if len(spec) > 2 else Vector())
    bare = ("disc", "ready", "access")
    resting = [spec[0] for name, spec in parts.items() if name not in bare]
    shade(everything + resting, everything + resting, reach=24.0, strength=0.62, rays=56, ground=0.0)
    shade([parts[name][0] for name in bare], [], strength=0.0)
    lit(everything + resting)
    whole = join(everything, "3do")
    finish("3do", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "3DO", shaded=True)


if __name__ == "__main__":
    main()
