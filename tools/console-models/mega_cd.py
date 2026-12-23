"""The console theme's Mega-CD system models: the later, side-by-side sets, each region's own (KINDS). megacd (megacd.glb) is the
European Mega-CD II with the Mega Drive II on it; segacd (segacd.glb) the North American Sega CD 2 with the Genesis 2; megacdjp
(megacdjp.glb) the Japanese Mega-CD 2 with the Mega Drive 2.

Built in Blender from the real ones' measurements (mega_cd_layout.py). The unit is two cases: the base, rows of points round its
outline from the underside's facet up over its rim, and the tower on its right, columns round its wall, each a round or, across the
front, the wide facet with the ACCESS light and the OPEN lever. In the tower's top is the lid's hole with the well under it. The lid is
the top's own surface with a skirt, the line across its back, the glossy finger rest and its hollow, the clamp and the arms
underneath. The console on the base is mega_drive2.py's.

Black on a dark grid, it shows by its edges and its gloss: the light a studio's lamps would leave on it, seen as the card is turned, is
in its vertex colours (mega_drive.lit()), and in the print where it's printed.

A node tree (card.finish()): the root holding the set; the set holding the lid, on the point it turns about, the disc (waiting in front
of the open lid, shrunk to nothing), the OPEN lever, POWER, and the POWER and ACCESS lights, lit and unlit, swapped by depth.

The `focused` clip (10 s, looping): the lever slides and the lid springs open; the disc, a made-up game, Odyssey, slides in from the
front, tipped under the lid, and drops onto the spindle; the lid shuts; POWER is pressed and its light comes on, and ACCESS flickers
while the disc is read; POWER again, the lid opens, the disc comes out and goes, and the lid shuts.

Three materials (satin, gloss, disc) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/mega_cd_print.py artifacts/megacd
    blender -b --factory-startup --python tools/console-models/mega_cd.py -- artifacts/megacd godot/themes/console/models/systems/megacd.glb megacd
    blender -b --factory-startup --python tools/console-models/mega_cd.py -- artifacts/megacd godot/themes/console/models/systems/segacd.glb segacd
    blender -b --factory-startup --python tools/console-models/mega_cd.py -- artifacts/megacd godot/themes/console/models/systems/megacdjp.glb megacdjp
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mega_cd_layout as L  # noqa: E402
import mega_drive2 as console  # noqa: E402
import mega_drive2_layout as MD  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth, wobble  # noqa: E402
from mega_drive import finished, lit, ring_of, slope_normal, stadium, welded  # noqa: E402
from mega_drive2 import patch, rib  # noqa: E402
from mega_drive_cartridge import box, join, prism_x  # noqa: E402
from relief import Sheet, inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

ROUGHNESS = dict(satin=0.5, gloss=0.2, disc=0.18)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
KINDS = {                                    # the disc's label, the OPEN lever's colour, and what is printed on the lid
    "megacd": dict(disc="megacd_disc.png", lever="red", prints=(("marks", "marks"), ("compact", "compact"), ("band", "band"))),
    "segacd": dict(disc="segacd_disc.png", lever="gloss", prints=(("segacd", "segacd"), ("compact", "compact"))),
    "megacdjp": dict(disc="megacd_disc.png", lever="blue",
                     prints=(("jp2", "jp2"), ("jpsega", "jpsega"), ("compact", "jpcompact"), ("band", "band"))),
}
HINGE = Vector((196.0, *L.HINGE))          # the lid's origin

everywhere = lambda c, n, kind: True  # noqa: E731


def upwards(obj):
    """Turns a mostly level strip's faces up."""
    if sum(p.normal.z * p.area for p in obj.data.polygons) < 0:
        obj.data.flip_normals()
    return obj


def outwards(obj, at):
    """Turns a wall's faces away from a point."""
    if sum((p.center - Vector(at)).to_2d().dot(p.normal.to_2d()) * p.area for p in obj.data.polygons) < 0:
        obj.data.flip_normals()
    return obj


# ---- The base ----------------------------------------------------------------------------------------------------------

def base(m):
    """The tray: the underside, the facet up to the seam, the wall, the rim's round, and the floor inside it."""
    line = L.BASE
    move = lambda d: inset(line, d) if d else line  # noqa: E731
    deep, foot = L.BASE_FOOT
    rows, tones = [[(x, y, foot) for x, y in move(deep)]], []
    for d, z, tone in ((0.4, L.BASE_SEAM[0] - 0.5, "body"), (0.0, L.BASE_SEAM[0], "body"), (1.0, L.BASE_SEAM[0], "dark"),
                       (1.0, L.BASE_SEAM[1], "dark"), (0.0, L.BASE_SEAM[1], "body")):
        rows.append([(x, y, z) for x, y in move(d)])
        tones.append(tone)
    tops = [L.rim_z(x, y) for x, y in line]
    rounds = [6.5 if z > 0 else 3.0 for z in tops]
    for a in (0, 18, 36, 54, 72, 90):
        a = math.radians(a)
        rows.append([Vector((*p, 0.0)).lerp(Vector((*q, 0.0)), r * (1 - math.cos(a)) / 10.0) + Vector((0, 0, z - r * (1 - math.sin(a))))
                     for p, q, r, z in zip(line, inset(line, 10.0), rounds, tops)])
        tones.append("body")
    rows.append([(x, y, z - (0.3 if z > 0 else 0.0)) for (x, y), z in zip(inset(line, 13.0), tops)])
    rows.append([(x + (88.0 - x) * 0.1, y * 0.9, L.FLOOR) for x, y in inset(line, 13.0)])
    tones += ["body", "body"]
    parts = []
    for tone in ("body", "dark"):
        parts.append(coloured(strip("base", rows, m["satin"], closed=True, keep=lambda r, k, tone=tone: tones[r] == tone), m["satin"], ATLAS, tone))
    for row, flip in ((rows[0], True), (rows[-1], False)):
        edge = [tuple(p)[:2] for p in row]
        sheet = Sheet()
        sheet.line(edge, lambda x, y, z=row[0][2]: z, closed=True)
        parts.append(coloured(sheet.build("under", lambda x, y, edge=edge: inside(edge, x, y), m["satin"], flip=flip), m["satin"], ATLAS, "body"))
    for x in (-78.0, 238.0):
        for y in (-74.0, 78.0):
            pad = lathe("foot", [(9.0, L.TABLE), (9.0, foot + 0.3)], m["satin"], 14)
            bottom = lathe("foot", [(9.0, 0.0), (0.0, 0.0)], m["satin"], 14)
            bottom.data.transform(Matrix.Translation((0, 0, L.TABLE)) @ Matrix.Rotation(math.pi, 4, "X"))
            pad = join([pad, bottom], "foot")
            pad.data.transform(Matrix.Translation((x, y, 0.0)))
            parts.append(coloured(pad, m["satin"], ATLAS, "dark"))
    return parts + [sockets(m)]


def sockets(m):
    """The panel at the back with the sockets, printed."""
    (x0, x1), (z0, z1) = L.SOCKETS["x"], L.SOCKETS["z"]
    panel = coloured(box("sockets", x0, x1, 100.0, 111.75, z0, z1, m["satin"]), m["satin"], ATLAS, "body")
    uv = ATLAS.uv("sockets", x1 - x0, z1 - z0)
    paint(panel, m["satin"], lambda co: uv(x1 - co.x, z1 - co.z), lambda c, n, kind: n.y > 0.9)
    return panel


# ---- The tower ---------------------------------------------------------------------------------------------------------

def columns():
    """The tower's columns, all the way round: (wall, top edge, facet). Along the front there is one more between each two given."""
    given = [(Vector(a), Vector(b), f) for a, b, f in L.TOWER]
    out = []
    for k, (a, b, f) in enumerate(given):
        out.append((a, b, f))
        if 0 < k < len(given) - 4:
            near = [given[k + d] for d in (-1, 0, 1, 2)]
            between = lambda n: (9 * (near[1][n] + near[2][n]) - near[0][n] - near[3][n]) / 16  # noqa: E731
            out.append((between(0), between(1), min(1.0, max(0.0, between(2)))))
    r, (big, small) = L.TOWER_ROLL, L.TOWER_CORNERS
    back, right, left = L.TOWER_BACK, L.TOWER[-1][0][0], L.TOWER[0][0][0]
    for k in range(7):
        d = Vector((math.cos(math.pi / 2 * k / 6), math.sin(math.pi / 2 * k / 6)))
        middle = Vector((right - big, back - big))
        out.append((middle + d * big, Vector((right - r["side"] + 0.6 - 2.0 * (1 - d.x), back - r["back"] - 2.0 * (1 - d.y))), 0.0))
    out += [(Vector((x, back)), Vector((x, back - r["back"])), 0.0) for x in reversed(L.VENT["x"])]
    for k in range(7):
        d = Vector((-math.sin(math.pi / 2 * k / 6), math.cos(math.pi / 2 * k / 6)))
        middle = Vector((left + small, back - small))
        out.append((middle + d * small, Vector((left + r["left"] + 3.0 * (1 + d.x), back - r["back"] - 2.0 * (1 - d.y))), 0.0))
    return out + [(Vector((left, y)), Vector((left + r["left"], y)), 0.0) for y in (70.0, 40.0, 10.0, -20.0, -45.0)]


COLUMNS = columns()
SHARES = (0.0, 0.06, 0.16, 0.28, 0.42, 0.56, 0.7, 0.82, 0.92, 1.0)


def column(wall, top, facet):
    """A column's points from its foot up over its edge: between the round's and the facet's."""
    foot = L.rim_z(*nearest(wall)) - 1.5
    zt = L.case_z(*top)
    r = min(L.TOWER_ROLL["back"], (wall - top).length)
    low = foot + 1.0 + (L.FACET_FOOT - foot - 1.0) * facet + (zt - r - foot - 1.0) * (1 - facet)
    out = [(*wall, foot), (*wall, foot + (low - foot) * 0.5)]
    a, b = Vector((*wall, 0.0)), Vector((*top, 0.0))
    for t in SHARES:
        q = math.pi / 2 * t
        arc = a.lerp(b, 1 - math.cos(q)) + Vector((0, 0, low + (zt - low) * math.sin(q)))
        flat = min(1.0, max(0.0, (t - 0.06) / 0.86))                       # straight, both its ends rounded a little
        line = a.lerp(b, flat) + Vector((0, 0, low + (zt - low) * flat))
        out.append(tuple(arc.lerp(line, facet)))
    return out


def nearest(p):
    """The base's outline beside a place on the tower's wall, whose rim it stands on; beside the console, the low tray."""
    return min(L.BASE, key=lambda q: (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2) if p[0] > 112.5 or p[1] > 100 or p[1] < -70 else (108.0, 0.0)


def tower(m):
    """The tower: its wall and edges, its top round the lid's hole, the vent, and the well."""
    satin = m["satin"]
    cols = [column(*c) for c in COLUMNS]
    vent = next(k for k, c in enumerate(COLUMNS) if (c[0] - Vector((L.VENT["x"][1], L.TOWER_BACK))).length < 0.01)
    rows = [[c[r] for c in cols] for r in range(len(cols[0]))]
    wall = strip("tower", rows, satin, closed=True, keep=lambda r, k: k != vent or r < 1)
    x0, x1 = L.VENT["x"]
    # under the vent, the wall and the round up to its foot
    r = L.TOWER_ROLL["back"]
    rise = [math.radians(90.0 + (L.VENT["foot"] - 90.0) * k / 3) for k in range(4)]
    xs = [x1 + (x0 - x1) * k / 6 for k in range(7)]
    low = strip("under", [[(x, L.TOWER_BACK, cols[vent][1][2]) for x in xs]] + [
        [(x, L.TOWER_BACK - r + r * math.sin(a), L.case_z(x, L.TOWER_BACK - r) - r + r * math.cos(a)) for x in xs] for a in rise], satin)
    parts = [coloured(p, satin, ATLAS, "body") for p in (wall, low)]
    outline = [tuple(c[1]) for c in COLUMNS]
    vy = L.VENT["y"]
    dip = [(x1, vy + 2.2), (x1 - 0.7, vy + 0.7), (x1 - 2.2, vy)] + [(x1 + (x0 - x1) * k / 6, vy) for k in range(1, 6)] + [
        (x0 + 2.2, vy), (x0 + 0.7, vy + 0.7), (x0, vy + 2.2)]
    outline = outline[:vent + 1] + dip + outline[vent + 1:]
    hole = inset(L.LID, -L.GAP)
    sheet = Sheet()
    sheet.line(outline, L.case_z, closed=True)
    sheet.line(hole, L.case_z, closed=True)
    keep = lambda x, y: inside(outline, x, y) and not inside(hole, x, y)  # noqa: E731
    sheet.fill(keep, L.case_z, 9.0)
    parts.append(coloured(sheet.build("top", keep, satin), satin, ATLAS, "body"))
    return parts + vents(m) + well(m, hole)


def vent_line(x, sink):
    """The vent's section at x, sunk by `sink`, from the top back over the edge's round to its foot."""
    v, r, back = L.VENT, L.TOWER_ROLL["back"], L.TOWER_BACK
    low = L.case_z(x, back - r) - r
    out = [(v["y"] + sink * 0.7, L.case_z(x, v["y"]) - sink)]
    turn = [math.radians(5.0 + (v["foot"] - 5.0) * k / 5) for k in range(6)]
    return out + [(back - r + (r - sink) * math.sin(a), low + (r - sink) * math.cos(a)) for a in turn]


def vents(m):
    v, satin, deep = L.VENT, m["satin"], MD.VENT["deep"]
    x0, x1 = v["x"]
    xs = [x0 + (x1 - x0) * k / 6 for k in range(7)]
    count = len(vent_line(x0, deep))
    floor = upwards(strip("vent", [[(x, *vent_line(x, deep)[k]) for x in xs] for k in range(count)], satin))
    lip = strip("lip", [[(x, v["y"], L.case_z(x, v["y"])) for x in xs], [(x, *vent_line(x, deep)[0]) for x in xs]], satin)
    if lip.data.polygons[0].normal.y < 0:
        lip.data.flip_normals()
    sill = upwards(strip("sill", [[(x, *vent_line(x, d)[-1]) for x in xs] for d in (deep, 0.0)], satin))
    parts = [floor, lip, sill]
    for x, side in ((x0, 1), (x1, -1)):
        cheek = strip("cheek", [[(x, *p) for p in vent_line(x, 0.0)], [(x, *p) for p in vent_line(x, deep)]], satin)
        if sum(p.normal.x for p in cheek.data.polygons) * side < 0:
            cheek.data.flip_normals()
        parts.append(cheek)
    parts = [coloured(p, satin, ATLAS, "dark") for p in parts]
    pitch = (x1 - x0) / v["ribs"]
    return parts + [coloured(rib(satin, x0 + pitch * (k + 0.5), v["width"] / 2, vent_line), satin, ATLAS, "body") for k in range(v["ribs"])]


ARMS = (136.0, 256.0)                        # where the lid's arms are, x
SLOT = (3.6, 63.0, 76.0, 84.0)               # the slots they go down into: half their width, their front and back, how far back they reach


def well(m, hole):
    """What is under the lid: the hole's wall down to a ledge, the round well, the spindle, the lens's sled and the notice."""
    satin, w = m["satin"], L.WELL
    cx, cy = w["at"]
    wall = strip("wall", [ring_of(hole, L.case_z), ring_of(hole, lambda x, y: w["ledge"])], satin, closed=True)
    outwards(wall, (196.0, 10.0, 0.0)).data.flip_normals()
    ring = [(cx + w["r"] * math.cos(2 * math.pi * k / 56), cy + w["r"] * math.sin(2 * math.pi * k / 56)) for k in range(56)]
    half, y0, y1, reach = SLOT
    slots = [[(x - half, y0), (x + half, y0), (x + half, y1), (x - half, y1)] for x in ARMS]
    ledge = Sheet()
    for line in [hole, ring] + slots:
        ledge.line(line, lambda x, y: w["ledge"], closed=True)
    shelf = ledge.build("ledge", lambda x, y: inside(hole, x, y) and not any(inside(h, x, y) for h in [ring] + slots), satin)
    side = strip("side", [ring_of(ring, w["ledge"]), ring_of(inset(ring, 0.8), w["floor"])], satin, closed=True)
    outwards(side, (cx, cy, 0.0)).data.flip_normals()
    ring = inset(ring, 0.8)
    floor = Sheet()
    floor.line(ring, lambda x, y: w["floor"], closed=True)
    floor.fill(lambda x, y: inside(ring, x, y), lambda x, y: w["floor"], 16.0)
    parts = [coloured(p, satin, ATLAS, "body") for p in (wall, shelf, side, floor.build("floor", lambda x, y: inside(ring, x, y), satin))]
    for x in ARMS:
        deep = [(x - half, y0), (x + half, y0), (x + half, reach), (x - half, reach)]
        pit = strip("pit", [ring_of(deep, w["ledge"]), ring_of(deep, 9.0)], satin, closed=True)
        outwards(pit, (x, (y0 + reach) / 2, 0.0)).data.flip_normals()
        parts += [coloured(pit, satin, ATLAS, "dark"), patch_flat("pit", deep, 9.0, satin, "dark")]
    return parts + drive(m, cx, cy)


def drive(m, cx, cy):
    satin, gloss, s, d = m["satin"], m["gloss"], L.SPINDLE, L.SLED
    floor = L.WELL["floor"]
    sled = box("sled", cx - d["half"], cx + d["half"], cy, d["back"], floor - 1.0, d["z"], satin)
    wide, a, b = d["slot"]
    slot_ = patch_flat("slot", stadium_y(cx, a + cy - 8.0, b, wide * 2), d["z"] + 0.05, satin, "dark")
    lens = lathe("lens", [(3.6, 0.0), (3.6, 0.6), (2.2, 1.2), (0.0, 1.5)], gloss, 14)
    lens.data.transform(Matrix.Translation((cx + d["lens"][0], cy + d["lens"][1], d["z"])))
    platter = lathe("platter", [(s["r"], floor), (s["r"], s["z"] - 0.4), (s["plate"], s["z"] - 0.4)], gloss, 28)
    plate = lathe("plate", [(s["plate"], s["z"] - 0.4), (s["plate"], s["z"]), (s["hub"], s["z"])], gloss, 28)
    top = s["z"]
    hub = lathe("hub", [(s["hub"], top), (s["hub"] - 0.4, top + 1.8), (s["hub"] - 2.4, top + 3.2), (1.6, top + 3.4), (0.0, top + 2.6)], gloss, 20)
    for part in (platter, plate, hub):
        part.data.transform(Matrix.Translation((cx, cy, 0.0)))
    notice = patch("label", L.LABEL, lambda x, y: floor, 0.12, satin, ATLAS, 40.0)
    return [coloured(sled, satin, ATLAS, "body"), slot_, coloured(lens, gloss, ATLAS, "lens"), coloured(platter, gloss, ATLAS, "dark"),
            coloured(plate, gloss, ATLAS, "steel"), coloured(hub, gloss, ATLAS, "dark"), notice]


def stadium_y(cx, y0, y1, wide):
    return [(cx - q, p) for p, q in stadium((y0 + y1) / 2, 0.0, y1 - y0, wide, 6)]


def patch_flat(name, outline, z, mat, tone):
    sheet = Sheet()
    sheet.line(outline, lambda x, y: z, closed=True)
    return coloured(sheet.build(name, lambda x, y: inside(outline, x, y), mat), mat, ATLAS, tone)


# ---- The lid -----------------------------------------------------------------------------------------------------------

def bowl(count=40, grow=1.0):
    b = L.BOWL
    a = math.radians(b["turn"])
    out = []
    for k in range(count):
        t = 2 * math.pi * k / count
        u, v = b["long"] * grow * math.cos(t), b["wide"] * grow * math.sin(t)
        out.append((b["at"][0] + u * math.cos(a) - v * math.sin(a), b["at"][1] + u * math.sin(a) + v * math.cos(a)))
    return out


def lid(m, kind):
    """The lid, where it lies shut: its top with the line across it and the finger rest, its rounded edge and skirt, and what is
    under it."""
    satin, gloss = m["satin"], m["gloss"]
    inner = inset(L.LID, 0.7)
    down = L.case_z
    sheet = Sheet()
    sheet.line(inner, down, closed=True)
    ends = [(L.BAND[0][0] + 1.4, L.BAND[0][1])] + L.BAND[1:-1] + [(L.BAND[-1][0] - 1.4, L.BAND[-1][1])]
    for shift, sink in ((-0.45, 0.0), (0.0, 0.32), (0.45, 0.0)):
        sheet.line([(x, y + shift) for x, y in ends], lambda x, y, sink=sink: down(x, y) - sink)
    sheet.line(L.SCOOP, down, closed=True)
    keep = lambda x, y: inside(inner, x, y) and not inside(L.SCOOP, x, y)  # noqa: E731
    sheet.fill(keep, down, 9.5)
    top = coloured(sheet.build("lid", keep, satin), satin, ATLAS, "body")
    edge = strip("edge", [ring_of(inset(L.LID, 2.2), lambda x, y: down(x, y) - L.SKIRT), ring_of(L.LID, lambda x, y: down(x, y) - L.SKIRT),
                          ring_of(L.LID, lambda x, y: down(x, y) - 0.7), ring_of(inset(L.LID, 0.2), lambda x, y: down(x, y) - 0.2),
                          ring_of(inner, down)], satin, closed=True)
    parts = [top, coloured(outwards(edge, (196.0, 10.0, 0.0)), satin, ATLAS, "body")]

    # The finger rest: a dark line round it, then the glossy lens with its hollow.
    lens = inset(L.SCOOP, 0.45)
    groove = upwards(strip("groove", [ring_of(L.SCOOP, down), ring_of(inset(L.SCOOP, 0.22), lambda x, y: down(x, y) - 0.4), ring_of(lens, L.bowl_z)],
                           satin, closed=True))
    parts.append(coloured(groove, satin, ATLAS, "dark"))
    rest, rim = Sheet(), bowl(56, 1.0)
    rest.line(lens, L.bowl_z, closed=True)
    rest.line(rim, L.bowl_z, closed=True)
    flat = lambda x, y: inside(lens, x, y) and not inside(rim, x, y)  # noqa: E731
    rest.fill(flat, L.bowl_z, 6.5)
    rows = [ring_of(bowl(56, grow), L.bowl_z) for grow in (1.0, 0.96, 0.9, 0.82, 0.73, 0.63, 0.52, 0.4, 0.26, 0.1, 0.004)]
    hollow = strip("hollow", rows, gloss, closed=True)     # rings, not the sheet's triangles, so that its reflections are smooth
    parts += [coloured(p, gloss, ATLAS, "gloss") for p in (rest.build("rest", flat, gloss), upwards(hollow))]
    for x, y in L.DOTS:
        dot = lathe("dot", [(0.75, -0.3), (0.55, 0.25), (0.0, 0.42)], gloss, 8)
        dot.data.transform(Matrix.Translation((x, y, L.bowl_z(x, y))))
        parts.append(coloured(dot, gloss, ATLAS, "gloss"))
    for region, view in KINDS[kind]["prints"]:
        parts.append(patch(region, L.LOGOS[view], down, 0.07, satin, ATLAS))
    if "band" in dict(KINDS[kind]["prints"]):
        parts += studs(m)
    return join(parts + underside(m), "lid")


def studs(m):
    """The two glossy dimples at the band's ends."""
    out = []
    for x in (139.6, 253.6):
        ring = [(x + 6.2 * math.cos(2 * math.pi * k / 24), 64.0 + 6.2 * math.sin(2 * math.pi * k / 24)) for k in range(24)]
        r2 = lambda a, b, x=x: ((a - x) ** 2 + (b - 64.0) ** 2) / 6.2 ** 2  # noqa: E731
        up = lambda a, b, r2=r2: L.case_z(a, b) + 0.14 - 1.0 * max(0.0, 1.0 - r2(a, b))  # noqa: E731
        sheet = Sheet()
        sheet.line(ring, up, closed=True)
        for grow in (0.8, 0.55, 0.25):
            sheet.line([(x + (a - x) * grow, 64.0 + (b - 64.0) * grow) for a, b in ring[::2]], up, closed=True)
        out.append(coloured(sheet.build("stud", lambda a, b, ring=ring: inside(ring, a, b), m["gloss"]), m["gloss"], ATLAS, "gloss"))
    return out


def underside(m):
    """The lid's inside: its floor, the clamp that holds the disc, and the two arms it turns on."""
    satin = m["satin"]
    edge = inset(L.LID, 2.2)
    inner = inset(L.LID, 2.9)
    side = strip("rim", [ring_of(inner, lambda x, y: L.case_z(x, y) - 3.4), ring_of(edge, lambda x, y: L.case_z(x, y) - L.SKIRT)], satin, closed=True)
    outwards(side, (196.0, 10.0, 0.0)).data.flip_normals()
    sheet = Sheet()
    sheet.line(inner, lambda x, y: L.case_z(x, y) - 3.4, closed=True)
    sheet.fill(lambda x, y: inside(inner, x, y), lambda x, y: L.case_z(x, y) - 3.4 - 2.2 * inside(L.SCOOP, x, y), 14.0)
    floor = sheet.build("inside", lambda x, y: inside(inner, x, y), satin, flip=True)
    cx, cy = L.WELL["at"]
    low = L.SPINDLE["z"] + L.DISC["thick"] + 3.9
    clamp = lathe("clamp", [(20.0, 38.0), (20.0, low + 1.6), (18.6, low), (9.0, low), (9.0, low + 2.0), (0.0, low + 2.0)], satin, 28)
    clamp.data.transform(Matrix.Translation((cx, cy, 0.0)))
    felt = lathe("felt", [(17.6, low - 0.06), (9.6, low - 0.06)], satin, 28)
    felt.data.transform(Matrix.Translation((cx, cy, 0.0)))
    if sum(p.normal.z for p in felt.data.polygons) > 0:
        felt.data.flip_normals()
    outwards(clamp, (cx, cy, 0.0))
    parts = [coloured(side, satin, ATLAS, "dark"), coloured(floor, satin, ATLAS, "dark"), coloured(clamp, satin, ATLAS, "dark"),
             coloured(felt, satin, ATLAS, "felt")]
    hy, hz = L.HINGE
    for x in ARMS:
        spots = [(hy + r * math.cos(a), hz + r * math.sin(a)) for a, r in
                 [(math.radians(d), 25.5) for d in (188, 202, 216, 230)] + [(math.radians(d), 21.8) for d in (230, 216, 202, 192)]]
        parts.append(coloured(prism_x("arm", spots, x - 2.2, x + 2.2, satin), satin, ATLAS, "body"))
    return parts


# ---- What moves, and the disc ------------------------------------------------------------------------------------------

def on_case(tree, x, y):
    """The tower's outside straight under a place, and which way it faces."""
    hit, normal, _, _ = tree.ray_cast(Vector((x, y, 80.0)), Vector((0.0, 0.0, -1.0)))
    return hit, normal


def lying(tree, sheet, name, keep, mat, over, tone):
    """A flat sheet of points (x, y) laid on the tower's outside, `over` off it."""
    part = sheet.build(name, keep, mat)
    for v in part.data.vertices:
        hit, normal = on_case(tree, v.co.x, v.co.y)
        v.co = hit + normal * over
    return coloured(part, mat, ATLAS, tone)


def opener(m, tree, kind):
    """OPEN: the dark hollow in the facet, drawn on it, and the lever standing in it, about its middle; and which way it slides."""
    o = L.OPENER
    sheet = Sheet()
    sheet.line(o["well"], lambda x, y: 0.0, closed=True)
    sheet.fill(lambda x, y: inside(o["well"], x, y), lambda x, y: 0.0, 2.6)
    hollow = lying(tree, sheet, "hollow", lambda x, y: inside(o["well"], x, y), m["satin"], 0.25, "dark")
    lip = []
    for grow, up in ((-1.0, 0.03), (0.0, 0.5), (0.4, 0.2)):
        spots = [on_case(tree, x, y) for x, y in inset(o["well"], grow)]
        lip.append([hit + facing * up for hit, facing in spots])
    lip = strip("lip", lip, m["satin"], closed=True)
    upwards(lip)
    at, normal = on_case(tree, *o["at"])
    a = math.radians(o["turn"])
    along_ = Vector((math.cos(a), math.sin(a), 0.0))
    along_ = (along_ - normal * along_.dot(normal)).normalized()
    across = normal.cross(along_)
    long, wide = o["size"]
    # A wedge: its ridge along the hollow, steep on the side a finger pushes.
    section = [(-wide / 2, 0.0), (-wide * 0.18, 3.2), (wide * 0.02, 3.7), (wide / 2, 0.6), (wide / 2, 0.0)]
    rows = []
    for t, k in ((-0.5, 0.35), (-0.42, 0.9), (0.3, 1.0), (0.46, 0.8), (0.5, 0.3)):
        rows.append([along_ * (long * t) + across * (u * (0.72 + 0.28 * k)) + normal * (h * k + 0.4) for u, h in section])
    lever = strip("lever", rows, m["gloss"])
    if sum(p.normal.dot(normal) * p.area for p in lever.data.polygons) < 0:
        lever.data.flip_normals()
    lever = coloured(lever, m["gloss"], ATLAS, KINDS[kind]["lever"])
    return [hollow, coloured(lip, m["satin"], ATLAS, "body")], (lever, at), across


def access(m, tree):
    """The ACCESS light: a dark slot in the facet and its lens, lit and unlit."""
    (x, y), (w, h) = L.ACCESS["at"], L.ACCESS["size"]
    at, normal = on_case(tree, x, y)
    right = Vector((1.0, 0.0, 0.0))
    up = normal.cross(right).normalized()
    place = lambda pts, over: [at + right * a + up * b + normal * over for a, b in pts]  # noqa: E731
    slot = strip("access", [place(stadium(0, 0, w + 1.0, h + 1.0, 5), 0.02), place(stadium(0, 0, w + 0.4, h + 0.4, 5), 0.3),
                            place(stadium(0, 0, w, h, 5), 0.12)],
                 m["satin"], closed=True)
    lenses = {}
    for name, tone in (("access", "lit"), ("access_off", "unlit")):
        rows = [[p - at for p in place(stadium(0, 0, w - d, h - d, 5), o)] for d, o in ((0.3, 0.16), (0.7, 0.45), (1.4, 0.62), (h - 0.05, 0.68))]
        lens = strip(name, rows, m["gloss"], closed=True)
        if sum(p.normal.dot(normal) for p in lens.data.polygons) < 0:
            lens.data.flip_normals()
        lenses[name] = (coloured(lens, m["gloss"], ATLAS, tone), at)
    if sum(p.normal.dot(normal) for p in slot.data.polygons) < 0:
        slot.data.flip_normals()
    return coloured(slot, m["satin"], ATLAS, "dark"), lenses, normal


def disc(m):
    """The disc about its middle, its label up."""
    d = L.DISC
    r, hole, t = d["r"], d["hole"], d["thick"] / 2
    turn = [2 * math.pi * k / 48 for k in range(48)]
    ring = lambda q, z: [(q * math.cos(a), q * math.sin(a), z) for a in turn]  # noqa: E731
    part = strip("disc", [ring(hole, -t), ring(r - 0.3, -t), ring(r, 0.0), ring(r - 0.3, t), ring(hole, t), ring(hole, -t)], m["disc"], closed=True)
    label = lambda co: (0.5 + co.x / (2 * r + 1.0), 0.5 + co.y / (2 * r + 1.0))  # noqa: E731
    paint(part, m["disc"], label, everywhere)
    paint(part, m["gloss"], ATLAS.swatch("steel"), lambda c, n, kind: n.z < 0.5)
    return part


# ---- The light ---------------------------------------------------------------------------------------------------------

def true_normals(obj, surfaces):
    """Gives a part's curved faces the normals of the surfaces they follow, surfaces(x, y) the heights there: their triangles are
    uneven, and their own would break up the light."""
    mesh = obj.data
    normals = [Vector(n.vector) for n in mesh.corner_normals]
    for p in mesh.polygons:
        if p.normal.z < 0.3:
            continue
        for i in p.loop_indices:
            x, y, z = mesh.vertices[mesh.loops[i].vertex_index].co
            for surface in surfaces(p.center.x, p.center.y):
                if abs(surface(x, y) - z) < 0.14:
                    n = slope_normal(surface, x, y)
                    if n.dot(p.normal) > 0.9:
                        normals[i] = n
                        break
    mesh.normals_split_custom_set(normals)
    return obj


def case_surfaces(x, y):
    if not inside(L.SCOOP, x, y):
        return (L.case_z,)
    return (L.bowl_z,) if inside(bowl(56), x, y) else (lambda a, b: L.case_z(a, b) - 0.25, L.case_z)


# ---- The focused clip --------------------------------------------------------------------------------------------------

SEAT = Vector((*L.WELL["at"], L.SPINDLE["z"] + L.DISC["thick"] / 2 + 0.05))
FAR = Vector((-4.0, -118.0, 78.0))           # where the disc appears, from its seat
OVER = Vector((0.0, -9.0, 0.0))              # over the well, still tipped (its height is clear_z's)
TIP = 31.0
WAYS = dict(lever=Vector(), access=Vector((0, 0, 1)), lean=0.0)      # set by main(): how the lever slides, the light's and POWER's


def lid_swing(f):
    """How far the lid is open: it springs up and settles, and is pushed shut."""
    def open_(start):
        return smooth(phase(f, start, start + 13)) * L.OPEN - wobble(f, start + 13, 2.4, 9.0, 6.0) if f > start else 0.0
    if f < 150:
        return open_(12) * (1 - ease_in(phase(f, 70, 80)))
    return open_(212) * (1 - ease_in(phase(f, 268, 279)))


def clear_z(tip):
    """How far over its seat the disc's middle must be, tipped, for its back edge to clear the well's floor and the spindle's hub."""
    return L.DISC["r"] * math.sin(math.radians(tip)) + 4.6


def disc_pose(t):
    """The disc's way in, t from 0 (far) to 1 (seated): in under the lid, tipped as the lid is, then level, then down."""
    if t < 0.56:
        k = smooth(t / 0.56)
        tip = TIP + 7.0 * math.sin(math.pi * k)
        return Pose(*FAR.lerp(OVER + Vector((0.0, 0.0, clear_z(TIP))), k), pitch=-tip)
    if t < 0.84:
        k = smooth((t - 0.56) / 0.28)
        x, y, _ = OVER * (1 - k)
        return Pose(x, y, clear_z(TIP * (1 - k)), pitch=-TIP * (1 - k))
    return Pose(z=clear_z(0.0) * (1 - ease_in((t - 0.84) / 0.16)))


def disc_at(f):
    if 26 <= f < 68:
        pose = disc_pose(phase(f, 34, 64))
        pose.scale = max(HIDDEN, back_out(phase(f, 26, 34), 1.4))
    elif 68 <= f < 230:
        pose = Pose()
    elif 230 <= f < 266:
        pose = disc_pose(1.0 - phase(f, 230, 257))
        pose.scale = max(HIDDEN, 1 - ease_in(phase(f, 257, 264)))
    else:
        pose = Pose(scale=HIDDEN)
    return pose


def press(f, start):
    return smooth(phase(f, start, start + 3)) * (1 - smooth(phase(f, start + 5, start + 9)))


def reading(f):
    """Whether ACCESS is lit: in bursts, as a disc is read."""
    return any(a <= f < b and (f * 7 // 5) % 5 != 3 for a, b in ((104, 128), (134, 146), (156, 178), (184, 192)))


def timeline(f):
    pull = max(press(f, 8), press(f, 208)) * L.OPENER["slide"]
    push = 1.5 * max(press(f, 88), press(f, 198))
    on = 91 <= f < 201
    sink = WAYS["access"] * -1.4
    lamp, off = (Pose(), Pose(*sink)) if reading(f) else (Pose(*sink), Pose())
    lean = WAYS["lean"]
    out = {"lid": Pose(pitch=-lid_swing(f)), "disc": disc_at(f), "lever": Pose(*(WAYS["lever"] * -pull)), "access": lamp, "access_off": off,
           "power_lit": Pose() if on else Pose(z=-1.2), "power_unlit": Pose(z=-1.2) if on else Pose()}
    if WAYS["slides"]:
        k = smooth(phase(f, 86, 92)) * (1 - smooth(phase(f, 196, 202)))
        out["power"] = Pose(x=-5.2 * k)
        del out["power_lit"], out["power_unlit"]
    else:
        out["power"] = Pose(y=push * math.sin(lean), z=-push * math.cos(lean))
    return out


# ---- Main --------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out, kind = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed = bpy.data.images.load(os.path.join(images, f"{kind}_print.png"))
    label = bpy.data.images.load(os.path.join(images, KINDS[kind]["disc"]))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(satin=printed, gloss=printed, disc=label))

    still, buttons, lights = console.build(m, ATLAS, kind)
    still.append(console.on(*buttons.pop("reset")))
    md = true_normals(finished(welded(still, "console")), console.surfaces)

    unit = true_normals(finished(welded(base(m) + tower(m), "unit")), case_surfaces)
    tree = BVHTree.FromPolygons([v.co for v in unit.data.vertices], [list(p.vertices) for p in unit.data.polygons])
    hollow, lever, way = opener(m, tree, kind)
    slot, lamps, facing = access(m, tree)
    whole = join([unit, md] + [finished(p) for p in hollow + [slot]], kind)
    WAYS.update(lever=way, access=facing, lean=buttons["power"][2], slides=kind == "megacdjp")

    cover = true_normals(finished(lid(m, kind)), case_surfaces)
    parts = {"lid": (cover, HINGE), "lever": lever, **lamps}
    knob, where, lean = buttons["power"]
    parts["power"] = (console.on(knob, Vector(), lean), where)
    parts.update({part.name: (part, Vector()) for part in lights.values()})
    for name, (part, at) in parts.items():
        part.name = part.data.name = name
        if name != "lid":
            finished(part)
            part.data.transform(Matrix.Translation(at))

    lift = Matrix.Translation((0.0, 0.0, -L.TABLE))
    pieces = [whole] + [p for p, _ in parts.values()]
    for part in pieces:
        part.data.transform(lift)
    lit(pieces, [whole, cover, parts["lever"][0], parts["power"][0]], L.YAW, L.PITCH, L.SWATCHES, (L.ATLAS, L.ATLAS), rays=64,
        boxes=L.BOXES, lamps=L.LAMPS)
    for name, (part, at) in parts.items():
        parts[name] = (part, at - Vector((0.0, 0.0, L.TABLE)))
        part.data.transform(Matrix.Translation(-parts[name][1]))
    cd = finished(disc(m))
    shade([cd], [cd], strength=0.0)
    parts["disc"] = (cd, SEAT - Vector((0.0, 0.0, L.TABLE)))
    finish(kind, whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, kind, shaded=True)


if __name__ == "__main__":
    main()
