"""The console theme's PC Engine CD system model (godot/themes/console/models/systems/pcenginecd.glb): a PC Engine Duo, the PC
Engine with the Super CD-ROM² built in, and its pad, plugged in in front of it.

Built in Blender from the real one's measurements (pcenginecd_layout.py: seven photographs solved together). The deck is one curved
sheet (nes_kit.CutSheet) with a rippled outline, level at the back and rolling down to the front, its edge rounded over into the
rippled sides and the flat front; the grooves, OPEN's and LOCK's holes and the panels' recess are cut through it. In the recess stand
the left panel and the CD's lid: shells whose tops rise in one curve from the deck (panel_z), their edges rounded over (shell()).
The lid has its window, its skirt and an inside, and under it is the CD's bay: the disc's well, the hub, the lens in its slot. The pad
is pc_engine_pad.py's, its cable run to the Duo's own square plug.

Dark plastic loses its shape on a dark grid, so the way each face turns to the light (pcenginecd_layout.plastic) and the shade in the
hollows (relief.shade) are baked into the vertex colours. The one light is BUSY's, red as its LED is on the Duo's board: the real one has no
power light.

A node tree (card.finish()): the root holding the set; the set holding the lid (its origin on its hinge), the CD (home on the hub,
shrunk to nothing), OPEN, POWER's knob, the lit BUSY light (shrunk to nothing), and the pad's D-pad, II, I and RUN.

The `focused` clip (8 s, looping) plays a CD: OPEN is pressed and the lid springs up; the CD slides in under it onto the hub and the
lid is pushed shut; POWER slides on, RUN is pressed and BUSY flickers while the game loads; the D-pad rocks and II and I are pressed in
bursts; then POWER slides off, OPEN, the CD comes out and goes, and the lid shuts.

Two materials (case, parts) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/pcenginecd_print.py artifacts/pcenginecd
    blender -b --factory-startup --python tools/console-models/pcenginecd.py -- artifacts/pcenginecd godot/themes/console/models/systems/pcenginecd.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_engine_pad as pad  # noqa: E402
import pc_engine_pad_layout as P  # noqa: E402
import pcenginecd_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import rect, soft  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.58, parts=0.5)
ATLASES = dict(case=Atlas(L.ATLAS, L.REGIONS, L.SWATCHES), parts=Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES))
PLASTIC = {"case", "under", "shell", "hem", "plug", "cable", "bay", "inner"}        # the tones light and shade are baked into in full
ON = 0.06                                                   # how far what lies on a face stands out of it
EDGE = 0.9                                                  # the deck's edge, rounded over
CORNER = L.HALF - L.ripple(0.0) - 1.2                       # where the front's round corners start


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLASES[mat.name], tone)


def view(m, name, place):
    """The UVs of a region of the prints: place(co) gives a corner's (across, up) in its view."""
    kind = "case" if name in L.REGIONS else "parts"
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLASES[kind].uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    return m[kind], at


def printed(obj, m, name, place, faces):
    mat, at = view(m, name, place)
    paint(obj, mat, at, faces)
    return obj


def within(name, c):
    x0, x1, y0, y1 = L.VIEWS[name]
    return x0 < c.x < x1 and y0 < c.y < y1


def patch(name):
    x0, x1, y0, y1 = L.VIEWS[name]
    return rect(x0, x1, y0, y1)


def plan(co):
    return co.x, co.y


# ---- The body --------------------------------------------------------------------------------------------------------------------

def side_line(stop):
    """The right side from above, from the front's end of its corner round to the back at x = stop: (point, the way out of it)."""
    r = L.RIPPLE
    x = L.HALF - L.ripple(0.0)
    corner = [(x - 1.2 + 1.2 * math.sin(math.radians(a)), 1.2 - 1.2 * math.cos(math.radians(a))) for a in (0, 45)]
    count = int((L.DEPTH - 1.6 - 1.2) / (r["pitch"] / r["steps"]))
    waves = [(L.HALF - L.ripple(y), y) for y in (1.2 + (L.DEPTH - 2.4) * k / count for k in range(count + 1))]
    end = L.HALF - L.ripple(L.DEPTH)
    line = corner + waves + [(end - 0.35, L.DEPTH - 0.35), (end - 1.2, L.DEPTH), (stop, L.DEPTH)]
    out = []
    for k, p in enumerate(line):
        a, b = Vector(line[max(0, k - 1)]), Vector(line[min(len(line) - 1, k + 1)])
        d = (b - a).normalized()
        out.append((Vector(p), {0: Vector((0.0, -1.0)), len(line) - 1: Vector((0.0, 1.0))}.get(k, Vector((d.y, -d.x)))))
    return out


def rim_line(side):
    """The deck's outline along one side: where its edge has rounded over onto it."""
    stop = L.RECESS["x"][side > 0]
    return [(round(side * q.x, 3), round(q.y, 3)) for q in (p - n * EDGE for p, n in side_line(abs(stop)))]


def sides(m):
    """The rippled sides and the back's two ends, their top edge rounded over onto the deck."""
    parts = []
    for side in (-1, 1):
        rim, line = rim_line(side), side_line(abs(L.RECESS["x"][side > 0]))
        rows = []
        for z, drop, d in ((L.BOTTOM, None, 0.5), (L.BOTTOM + 0.6, None, 0.0), (22.0, None, 0.0), (None, EDGE, 0.0), (None, 0.3 * EDGE, 0.3 * EDGE)):
            rows.append([(side * (p.x - n.x * d), p.y - n.y * d, z if drop is None else L.deck_z(q[1]) - drop) for (p, n), q in zip(line, rim)])
        rows.append([(x, y, L.deck_z(y)) for x, y in rim])
        wall = strip("side", rows if side > 0 else [row[::-1] for row in rows], m["case"])
        parts.append(tint(smoothed(wall, 50.0), m["case"], "case"))
    return parts


def recess_line():
    """The panels' recess from its back right corner round its front to its back left: the deck's edge there."""
    (x0, x1), y, r, back = L.RECESS["x"], L.RECESS["y"], L.RECESS["r"], L.DEPTH - EDGE
    turn = lambda cx, a0: [(cx + r * math.cos(math.radians(a0 - 30 * k)), y + r + r * math.sin(math.radians(a0 - 30 * k))) for k in range(4)]  # noqa: E731
    return [(x1, back), (x1, 120.0)] + turn(x1 - r, 0) + [(60.0, y), (0.0, y), (-60.0, y)] + turn(x0 + r, -90) + [(x0, 120.0), (x0, back)]


def deck(m):
    """What faces up round the panels, its holes, and what is in them."""
    front = [(x, EDGE) for x in (-120.0, -80.0, -40.0, 0.0, 40.0, 80.0, 120.0)]
    outer = front + rim_line(1) + recess_line()[1:-1] + rim_line(-1)[::-1]
    g, (ox, oy), k = L.GROOVES, L.OPEN["at"], L.LOCK
    grooves = [soft(a, b, g["y"], L.DEPTH - 1.6, 0.9, 2) for a, b in g["x"]]
    button = [(ox + L.OPEN["well"] * math.cos(2 * math.pi * j / 32), oy + L.OPEN["well"] * math.sin(2 * math.pi * j / 32)) for j in range(32)]
    slot = soft(*k["x"], *k["y"], 1.69, 4)
    holes = grooves + [button, slot]
    height = lambda x, y: L.deck_z(y)  # noqa: E731
    keep = lambda x, y: inside(outer, x, y) and not any(inside(h, x, y) for h in holes)  # noqa: E731
    bends = [([(-140.5, y), (140.5, y)], False) for y in (5.0, 10.0, 16.0, 22.0, 35.0, 43.0)]
    y = L.RECESS["y"]
    seams = [([(0.0, EDGE), (0.0, y)], False), ([(-141.5, y), (L.RECESS["x"][0] + 3.0, y)], False), ([(L.RECESS["x"][1] - 3.0, y), (141.5, y)], False)]
    u0, u1, x0, x1 = L.VIEWS["avout"]                      # it reads from the back to the front
    sheet = CutSheet()
    sheet.cut([(outer, True)] + [(h, True) for h in holes] + bends + seams + [(rect(x0, x1, -u1, -u0), True)], height)
    sheet.fill(keep, height, 11.0, clear=0.45)
    top = tint(smoothed(sheet.build("deck", keep, m["case"]), 40.0), m["case"], "case")
    printed(top, m, "strip_l", plan, lambda c, n, kind: c.y < y and c.x < 0.0)
    printed(top, m, "strip_r", plan, lambda c, n, kind: c.y < y and c.x > 0.0)
    printed(top, m, "avout", lambda co: (-co.y, co.x), lambda c, n, kind: x0 < c.x < x1 and u0 < -c.y < u1)
    on = lambda u, v, h: (u, v, L.deck_z(v) + h)  # noqa: E731
    parts = [top]
    for hole in grooves:
        parts += well(hole, on, g["deep"], m["case"], "groove", "groove", tint=tint)
    parts += well(button, on, L.OPEN["deep"], m["case"], "groove", "groove", tint=tint)
    parts += well(slot, on, k["deep"], m["case"], "groove", "groove", tint=tint)
    line, low = recess_line(), L.RECESS["floor"]
    wall = strip("recess", [[(a, b, low) for a, b in line], [(a, b, L.deck_z(b)) for a, b in line]], m["case"])
    (a, b), back = L.RECESS["x"], L.DEPTH - 0.6
    floor = quads("floor", [([(p, q, low) for p, q in rect(a, b, y, back)], (0, 0, 1))], m["case"])
    ends = quads("ends", [([(p, back, z) for p, z in rect(u, v, L.BOTTOM, low)], (0, 1, 0)) for u, v in ((a, a + 3.0), (b - 3.0, b))], m["case"])
    return parts + [tint(wall, m["case"], "groove"), tint(floor, m["case"], "groove"), tint(ends, m["case"], "case")]


def front(m):
    """The front: flat, its top edge rounded over onto the deck, POWER's window and the pad's socket in it."""
    top = L.deck_z(EDGE)
    xs = [-CORNER, -120.0, -80.0, -40.0, 0.0, 40.0, 80.0, 120.0, CORNER]
    rows = [[(x, d, top - drop) for x in xs] for d, drop in ((0.0, EDGE), (0.3 * EDGE, 0.3 * EDGE), (EDGE, 0.0))]
    lip = smoothed(strip("front_edge", rows, m["case"]), 60.0)
    foot = strip("front_foot", [[(x, 0.5, L.BOTTOM) for x in xs], [(x, 0.0, L.BOTTOM + 0.6) for x in xs]], m["case"])
    x0, x1, z0, z1 = L.POWER["hole"]
    window = soft(x0, x1, z0, z1, 0.5, 1)
    port = [(L.PORT["x"] + L.PORT["r"] * math.cos(2 * math.pi * k / 24), L.PORT["z"] + L.PORT["r"] * math.sin(2 * math.pi * k / 24)) for k in range(24)]
    outline = rect(-CORNER, CORNER, L.BOTTOM + 0.6, top - EDGE)
    sheet = CutSheet()
    keep = lambda u, v: inside(outline, u, v) and not inside(window, u, v) and not inside(port, u, v)  # noqa: E731
    he = L.VIEWS["he"]
    sheet.cut([(line, True) for line in (outline, window, port, rect(he[0], he[1], L.BOTTOM + 0.6, he[3]))]
              + [([(0.0, L.BOTTOM + 0.6), (0.0, top - EDGE)], False)] + [([(x, top - EDGE), (x, top - EDGE - 1.0)], False) for x in xs[1:-1]], lambda u, v: 0.0)
    sheet.fill(keep, lambda u, v: 0.0, 10.0, clear=0.4)
    face = tint(sheet.build("front", keep, m["case"], lambda u, v, h: (u, 0.0, v)), m["case"], "case")
    up = lambda co: (co.x, co.z)  # noqa: E731
    printed(face, m, "front", up, lambda c, n, kind: c.x < 0.0)
    printed(face, m, "he", up, lambda c, n, kind: he[0] < c.x < he[1] and c.z < he[3])
    tint(lip, m["case"], "case")
    printed(lip, m, "strip_l", plan, lambda c, n, kind: c.x < 0.0)
    into = lambda u, v, h: (u, -h, v)  # noqa: E731
    parts = [face, lip, tint(smoothed(foot, 60.0), m["case"], "case")]
    parts += well(window, into, L.POWER["deep"], m["case"], "groove", None, tint=tint)
    parts += well(port, into, 8.0, m["case"], "groove", "groove", tint=tint)
    slide = quads("slide", [([(u, L.POWER["deep"], v) for u, v in rect(x0, x1, z0, z1)], (0, -1, 0))], m["parts"])
    return parts + [tint(slide, m["parts"], "teal_deep")]


def underside(m):
    """The base the body stands on, drawn in, and the block at the back that carries the panels, its sockets on it."""
    rows = []
    for z, d in L.BASE:
        rows.append([(x, y, z) for x, y in rounded(0.0, L.DEPTH / 2, 2 * (L.HALF - d), L.DEPTH - 2 * d, 4.0, 3)])
    base = tint(smoothed(solid("base", rows[::-1], m["case"]), 40.0), m["case"], "under")
    b, (y0, y1), (z0, z1) = L.BLOCK, L.BLOCK["y"], L.BLOCK["z"]
    ring = lambda d: [(b["x"] - d, y0)] + [(b["x"] - 2.0 + (2.0 - d) * math.cos(math.radians(a)), y1 - 2.0 + (2.0 - d) * math.sin(math.radians(a))) for a in (0, 30, 60, 90)]  # noqa: E731
    line = lambda d: ring(d) + [(x, y1 - d) for x in (90.0, 45.0, 0.0, -45.0, -90.0)] + [(-x, y) for x, y in reversed(ring(d))]  # noqa: E731
    wall = strip("block", [[(x, y, z) for x, y in line(d)] for z, d in ((z0, 1.0), (z0 + 1.0, 0.0), (22.0, 0.0), (z1, 0.0))], m["case"])
    shelf = [(x, max(y, L.BLOCK["shelf"])) for x, y in line(0.0)]
    top = quads("ledge", [([(x, y, z1 - 1.0) for x, y in shelf], (0, 0, 1)), ([(x, y, z0) for x, y in line(1.0)], (0, 0, -1))], m["case"])
    parts = [base, tint(smoothed(wall, 50.0), m["case"], "case"), tint(top, m["case"], "case")]
    dark = [(-121.6, -114.0, 14.8, 35.8), (111.0, 118.0, 14.8, 35.8), (-70.0, -60.0, 3.8, 6.6), (110.0, 119.7, 3.8, 6.6), (-126.5, 126.5, 7.4, 7.8), (-12.9, 126.5, 44.0, 44.6)]
    slots = quads("slots", [([(x, y1 + ON, z) for x, z in rect(*box_)], (0, 1, 0)) for box_ in dark], m["case"])
    label = quads("label", [([(-u, y1 + ON, v) for u, v in patch("dc")], (0, 1, 0))], m["parts"])
    printed(label, m, "dc", lambda co: (-co.x - 168.0, co.z), lambda c, n, kind: True)
    return parts + [tint(slots, m["case"], "dark"), label]


def left_side(m):
    """The left side's sockets: AV OUT in its collar; PHONES and VOLUME on a flat plate."""
    y, z, r = L.JACKS["av"]
    collar = lathe("av", [(r, -3.0), (r, 0.3), (r - 0.6, 0.7), (9.5, 0.7), (9.0, 0.1), (0.0, 0.1)], m["parts"], 28)
    collar.data.transform(Matrix.Translation((-L.HALF, y, z)) @ Matrix.Rotation(math.radians(-90), 4, "Y"))
    tint(smoothed(collar, 40.0), m["parts"], "shell")
    printed(collar, m, "av", lambda co: (y - co.y, co.z - z), lambda c, n, kind: math.hypot(c.y - y, c.z - z) < 8.9)
    y0, y1, z0, z1 = L.JACKS["panel"]
    plate = tint(box("phones", -L.HALF - 0.1, -L.HALF + 3.0, y0, y1, z0, z1, m["parts"]), m["parts"], "shell")
    printed(plate, m, "phones", lambda co: (-co.y, co.z), lambda c, n, kind: n.x < -0.9)
    return [collar, plate]


# ---- The panels ------------------------------------------------------------------------------------------------------------------

def panel_line(name):
    """A panel's outline from above, anticlockwise: (point, the way out of it, how much of the full rounding its edge has)."""
    (x0, x1), (y0, y1) = L.PANELS[name], L.PANELS["y"]
    lid = name == "lid"
    soft_edge = dict(left=0.3 if lid else 1.0, right=1.0 if lid else 0.3, front=0.45, back=0.7)
    deep = [y for y in (62.0, 69.0, 76.0, 84.0, 92.0, 101.0, 110.0, 119.0, 140.0, 168.0, 194.0, 199.0)]
    across = [x0 + (x1 - x0) * k / 5 for k in range(1, 5)]
    out = []

    def corner(cx, cy, r, a0, first, last):
        for k in range(4):
            a, t = math.radians(a0 + 30 * k), k / 3
            n = Vector((math.cos(a), math.sin(a)))
            out.append((Vector((cx, cy)) + n * r, n, soft_edge[first] * (1 - t) + soft_edge[last] * t))
    ra, rb = (0.8, 3.0) if lid else (3.0, 0.8)
    corner(x0 + ra, y0 + ra, ra, 180, "left", "front")
    out += [(Vector((x, y0)), Vector((0.0, -1.0)), soft_edge["front"]) for x in across]
    corner(x1 - rb, y0 + rb, rb, 270, "front", "right")
    out += [(Vector((x1, y)), Vector((1.0, 0.0)), soft_edge["right"]) for y in deep]
    corner(x1 - rb, y1 - rb, rb, 0, "right", "back")
    out += [(Vector((x, y1)), Vector((0.0, 1.0)), soft_edge["back"]) for x in reversed(across)]
    corner(x0 + ra, y1 - ra, ra, 90, "back", "left")
    return out + [(Vector((x0, y)), Vector((-1.0, 0.0)), soft_edge["left"]) for y in reversed(deep)]


def shell(m, name, words, holes=()):
    """A panel: its walls and its top, the edge between them rounded over, the prints in words on it."""
    line, r = panel_line(name), L.PANELS["r"]
    rows = []
    for a in (0, 30, 60, 90):
        d, drop = r * (1 - math.cos(math.radians(a))), r * (1 - math.sin(math.radians(a)))
        row = [p - n * d * k for p, n, k in line]
        rows.append([(round(q.x, 3), round(q.y, 3), L.panel_z(round(q.y, 3)) - drop * k) for q, (_, _, k) in zip(row, line)])
    back = 195.0
    if name == "lid":                                       # a rim, and under it a skirt set in
        under = [L.panel_z(p.y) - L.LID["rim"] for p, _, _ in line]
        foot = [z - 0.05 if p.y > back else min(L.LID["foot"], z - 0.1) for (p, _, _), z in zip(line, under)]
        rows = [[(*(p - n), z) for (p, n, _), z in zip(line, foot)], [(*(p - n), z) for (p, n, _), z in zip(line, under)],
                [(*p, z) for (p, _, _), z in zip(line, under)]] + rows
    else:
        rows = [[(*p, L.BLOCK["z"][1] if p.y > back else L.RECESS["floor"]) for p, _, _ in line]] + rows
    wall = tint(smoothed(strip(name, rows, m["case"], closed=True), 50.0), m["case"], "case")
    outer = [(x, y) for x, y, _ in rows[-1]]
    (x0, x1), height = L.PANELS[name], lambda x, y: L.panel_z(y)
    keep = lambda x, y: inside(outer, x, y) and not any(inside(h, x, y) for h in holes)  # noqa: E731
    sheet = CutSheet()
    bends = [([(x0 + 3.5, y), (x1 - 3.5, y)], False) for y in (62.0, 69.0, 76.0, 84.0, 92.0, 101.0, 110.0, 119.0)]
    sheet.cut([(outer, True)] + [(h, True) for h in holes] + bends + [(patch(w), True) for w in words], height)
    sheet.fill(keep, height, 17.0, clear=0.4)
    top = tint(smoothed(sheet.build(name + "_top", keep, m["case"]), 50.0), m["case"], "case")
    for w in words:
        printed(top, m, w, plan, lambda c, n, kind, w=w: within(w, c))
    return [wall, top], rows[0]


def lid(m):
    """The CD's lid, its origin on its hinge: its shell, its window, its inside and the clamp that holds the disc."""
    window = soft(*L.WINDOW["x"], *L.WINDOW["y"], 2.55, 4)
    parts, foot = shell(m, "lid", ("nec", "cd", "push"), [window])
    parts += well(window, lambda u, v, h: (u, v, L.panel_z(v) + h), L.WINDOW["deep"], m["case"], "groove", None, tint=tint)
    glass = quads("glass", [([(x, y, L.panel_z(y) - L.WINDOW["deep"]) for x, y in window], (0, 0, 1))], m["parts"])
    line, d = panel_line("lid"), L.LID["wall"]
    ring = [(p - n * d, z[2]) for (p, n, _), z in zip(line, foot)]
    top = [(q.x, q.y, max(L.panel_z(q.y) - L.LID["under"], z + 0.1)) for q, z in ring]
    walls = strip("skirt", [top, [(q.x, q.y, z) for q, z in ring], foot], m["parts"], closed=True)
    outline = [(round(x, 3), round(y, 3)) for x, y, _ in top]
    sheet, roof = CutSheet(), {(x, y): z for (x, y), (_, _, z) in zip(outline, top)}
    height = lambda x, y: roof.get((round(x, 3), round(y, 3)), L.panel_z(y) - L.LID["under"])  # noqa: E731
    sheet.cut([(outline, True)], height)
    sheet.fill(lambda x, y: inside(outline, x, y), height, 16.0, clear=0.5)
    inner = sheet.build("inside", lambda x, y: inside(outline, x, y), m["parts"], flip=True)
    (cx, cy), z = L.BAY["disc"], L.panel_z(L.BAY["disc"][1]) - L.LID["under"]
    clamp = lathe("clamp", [(6.0, -5.0), (9.0, -5.0), (9.0, -3.0), (13.5, -3.0), (13.5, -4.0), (16.5, -4.0), (17.5, 0.2)], m["parts"], 28)
    clamp.data.transform(Matrix.Translation((cx, cy, z)))
    parts += [tint(glass, m["parts"], "black"), tint(smoothed(walls, 40.0), m["parts"], "inner"), tint(smoothed(inner, 40.0), m["parts"], "inner"),
              tint(smoothed(clamp, 40.0), m["parts"], "plug")]
    hinge = Vector((0.0, *L.LID["hinge"]))
    part = join(parts, "lid")
    part.data.transform(Matrix.Translation(-hinge))
    return part, hinge


def bay(m):
    """What the lid covers: the ledges round the disc's well, the well, the hub and the lens in its slot."""
    b, mat = L.BAY, m["parts"]
    (x0, x1), (y0, y1), (cx, cy), r, step = b["x"], b["y"], b["disc"], b["r"], b["step"]
    circle = [(cx + r * math.cos(2 * math.pi * k / 48), cy + r * math.sin(2 * math.pi * k / 48)) for k in range(48)]
    parts = []
    for low, high, z in ((y0, step, b["front"]), (step, y1, b["back"])):
        outline = rect(x0, x1, low, high)
        sheet = CutSheet()
        keep = lambda x, y, o=outline: inside(o, x, y) and not inside(circle, x, y)  # noqa: E731
        sheet.cut([(outline, True), (circle, True)], lambda x, y, z=z: z)
        parts.append(tint(sheet.build("ledge", keep, mat), mat, "bay"))
        arc = [p for p in circle if p[1] >= step - 4.0] if low == step else [p for p in circle[12:] + circle[:12] if p[1] <= step + 4.0]
        parts.append(tint(smoothed(strip("round", [[(*p, z) for p in arc], [(*p, b["floor"]) for p in arc]], mat), 60.0), mat, "bay"))
    half = math.sqrt(r * r - (step - cy) ** 2)
    parts.append(tint(quads("step", [([(a, step, b["front"]), (c, step, b["front"]), (c, step, b["back"]), (a, step, b["back"])], (0, -1, 0))
                                     for a, c in ((x0, cx - half), (cx + half, x1))], mat), mat, "bay"))
    low, back, left, right = L.RECESS["floor"], L.BLOCK["shelf"], L.PANELS["left"][1], L.BLOCK["x"] - 0.7      # what closes the gaps round it
    parts.append(tint(quads("behind", [([(left, back, low), (right, back, low), (right, back, L.BLOCK["z"][1] - 1.0), (left, back, L.BLOCK["z"][1] - 1.0)], (0, -1, 0)),
                                       ([(right, L.BLOCK["y"][0], low), (right, back, low), (right, back, L.BLOCK["z"][1] - 1.0),
                                         (right, L.BLOCK["y"][0], L.BLOCK["z"][1] - 1.0)], (-1, 0, 0)),
                                       ([(left, L.DEPTH - 0.6, low), (right, L.DEPTH - 0.6, low), (right, back, low), (left, back, low)], (0, 0, 1))], mat), mat, "bay"))
    bed = quads("bed", [([(*p, b["floor"]) for p in circle], (0, 0, 1))], mat)
    parts.append(tint(bed, mat, "bay"))
    (z0, z1), spin = L.HUB["z"], L.HUB["spindle"]
    hub = lathe("hub", [(L.HUB["r"] + 1.2, b["floor"] + ON), (L.HUB["r"], b["floor"] + ON), (L.HUB["r"], z0), (spin + 0.1, z0), (spin, z1 - 1.0), (spin - 1.4, z1), (2.0, z1),
                        (1.8, z1 - 1.6), (0.0, z1 - 1.6)], mat, 28)
    tint(smoothed(hub, 35.0), mat, "hub")
    paint(hub, mat, ATLASES["parts"].swatch("metal"), lambda c, n, kind: math.hypot(c.x, c.y) < spin + 0.2)
    hub.data.transform(Matrix.Translation((cx, cy, 0.0)))
    (sx0, sx1), (sy0, sy1), (lx, ly), z = L.LENS["x"], L.LENS["y"], L.LENS["at"], b["floor"] + ON
    slot = quads("slot", [([(x, y, z if x < cx + r - 1.0 else b["front"] + ON) for x, y in rect(sx0, cx + r - 3.0, sy0, sy1)], (0, 0, 1))], mat)
    rail = quads("rail", [([(x, y, z + ON) for x, y in rect(lx + 9.0, cx + r - 3.0, sy0 + 1.2, sy0 + 2.4)], (0, 0, 1))], mat)
    lens = lathe("lens", [(L.LENS["r"] + 1.0, 0.0), (L.LENS["r"] + 1.0, 0.7), (L.LENS["r"], 0.7), (L.LENS["r"] - 0.6, 0.9), (0.0, 1.1)], mat, 18)
    tint(smoothed(lens, 40.0), mat, "metal")
    paint(lens, mat, ATLASES["parts"].swatch("glass"), lambda c, n, kind: math.hypot(c.x, c.y) < L.LENS["r"])
    lens.data.transform(Matrix.Translation((lx, ly, z)))
    return parts + [hub, tint(slot, mat, "black"), tint(rail, mat, "metal"), lens]


# ---- What moves ------------------------------------------------------------------------------------------------------------------

def on_deck(part, x, y):
    """Turns a part built about its middle to the deck's slope at (x, y), and gives its place."""
    slope = (L.deck_z(y + 1.0) - L.deck_z(y - 1.0)) / 2
    part.data.transform(Matrix.Rotation(math.atan(slope), 4, "X"))
    return part, Vector((x, y, L.deck_z(y)))


def buttons(m):
    """{name: (object, place)}: OPEN, POWER's knob and the lit BUSY light; and LOCK's slider, which stays."""
    mat, r, out = m["parts"], L.OPEN["r"], L.OPEN["out"]
    opener = lathe("open", [(r, -2.8), (r, out - 1.0), (r - 0.35, out - 0.35), (r - 1.1, out), (r * 0.5, out + 0.25), (0.0, out + 0.35)], mat, 36)
    parts = {"open": on_deck(tint(smoothed(opener, 45.0), mat, "lavender"), *L.OPEN["at"])}
    x0, x1, z0, z1 = L.POWER["knob"]
    knob = box("power", x0, x1, -L.POWER["out"], L.POWER["deep"] - 0.1, z0, z1, mat)
    bevel(knob, 1.3, segments=3, angle=40)
    grip = box("grip", (x0 + x1) / 2 - 1.5, (x0 + x1) / 2 + 1.5, -L.POWER["out"] - 0.5, 0.0, z0 + 0.6, z1 - 2.4, mat)
    bevel(grip, 0.9, segments=2, angle=40)
    middle = Vector(((x0 + x1) / 2, 0.0, (z0 + z1) / 2))
    knob = tint(smoothed(join([knob, grip], "power"), 45.0), mat, "teal")
    knob.data.transform(Matrix.Translation(-middle))
    parts["power"] = (knob, middle)
    (bx0, bx1), (by0, by1) = L.BUSY["x"], L.BUSY["y"]
    half = (bx1 - bx0) / 2
    lit = quads("busy", [([(x, y, ON) for x, y in soft(-half, half, (by0 - by1) / 2, (by1 - by0) / 2, 0.95, 3)], (0, 0, 1))], mat)
    parts["busy"] = on_deck(tint(lit, mat, "lit"), (bx0 + bx1) / 2, (by0 + by1) / 2)
    (a, b), (y0, y1) = L.LOCK["slider"], L.LOCK["y"]
    slider = box("lock", a, b, y0 + 0.25, y1 - 0.25, L.deck_z(y0) - 1.4, L.deck_z(y1) + L.LOCK["out"], mat)
    bevel(slider, 1.0, segments=2, angle=40)
    return parts, [tint(smoothed(slider, 45.0), mat, "lavender")]


def disc(m):
    """The CD, its middle at its origin, lying flat, its label up."""
    half, hole, t = L.DISC["diameter"] / 2, L.DISC["hole"] / 2, L.DISC["thickness"] / 2
    part = tint(lathe("disc", [(hole, t), (hole, -t), (half, -t), (half, t), (hole, t)], m["parts"], 64), m["parts"], "silver")
    return printed(part, m, "disc", plan, lambda c, n, kind: n.z > 0.9)


def controller(m):
    """The pad where it lies, its cable and its plug: what stands still, and what moves with where it goes."""
    frame, mat = pad.stand(L.PAD_AT, L.PAD_TURN), m["parts"]
    x0, x1, y0, y1 = P.VIEW
    still = pad.shell(mat, ATLASES["parts"].uv("pad", x1 - x0, y1 - y0), tint)
    for part in still:
        part.data.transform(frame)
    moving = {}
    for name, (part, at) in pad.parts(mat, tint, join).items():
        part.data.transform(frame.to_3x3().to_4x4())
        moving[name] = (part, frame @ at)
    body = lambda o: tint(o, mat, "plug")  # noqa: E731
    plug, end, out = plugs.place(*plugs.duo(body, body), mat, Vector((L.PORT["x"], 0.0, L.PORT["z"])), (0.0, -1.0, 0.0))
    path = [*L.CABLE, end + out * 6.0 + Vector((0.0, 0.0, -1.0)), end]
    return still + [smoothed(part, 40.0) for part in plug] + [pad.cable(frame, path, mat, tint)], moving


# ---- The light in it -------------------------------------------------------------------------------------------------------------

def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    atlas = ATLASES[mesh.materials[polygon.material_index].name]
    x, y = uv[0] * atlas.size, (1 - uv[1]) * atlas.size
    return next((name for name, at in atlas.swatches.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (pcenginecd_layout.plastic) over its shade: all of it into the case's plastic, less into the
    coloured parts."""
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

FAR = 96.0           # how far out, along the open lid, the CD appears
LIFT = 0.07          # the share of its way that is over the hub
PRESSES = dict(run=(76,), ii=(132, 138, 144, 166), i=(152, 158, 174, 180))
ROCKS = [(126, 136, 0.0, 6.0), (148, 156, 0.0, -6.0), (162, 170, 6.0, 0.0), (176, 186, 0.0, 6.0)]


def tap(f, f0, hold=2):
    """A press at f0: down in two frames, held, back up in three."""
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def lid_angle(f):
    up = L.LID["open"]
    if f < 12 or 64 <= f < 204:
        return 0.0
    if f < 46:
        return up * back_out(phase(f, 12, 24), 1.0)
    if f < 64:
        return up * (1 - smooth(phase(f, 46, 56)))
    if f < 224:
        return up * back_out(phase(f, 204, 216), 1.0)
    return up * (1 - smooth(phase(f, 224, 236)))


def disc_at(f):
    """The CD's pose: it comes and goes along the open lid, clear of it, and straight up and down over the hub."""
    lean = math.radians(-L.LID["open"])
    way = lambda t: dict(y=-FAR * max(0.0, t - LIFT) * math.cos(lean), z=FAR * t * math.sin(lean))  # noqa: E731
    if f < 18 or f >= 224:
        return Pose(scale=HIDDEN)
    if f < 26:
        return Pose(**way(1.0), scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 18, 26)))
    if f < 42:
        return Pose(**way(1 - smooth(phase(f, 26, 42))), spin=60.0 * phase(f, 26, 42))
    if f < 210:
        return Pose(spin=60.0)
    return Pose(**way(ease_out(phase(f, 210, 222))), spin=60.0, scale=max(HIDDEN, 1 - ease_in(phase(f, 216, 224))))


def timeline(f):
    on = smooth(phase(f, 60, 66)) * (1 - smooth(phase(f, 192, 198)))
    busy = 84 <= f < 122 and (f * 3 // 4) % 3 != 0
    poses = {"lid": Pose(pitch=lid_angle(f)), "disc": disc_at(f), "open": Pose(z=-1.3 * max(tap(f, 8), tap(f, 200))),
             "power": Pose(x=L.POWER["travel"] * on), "busy": Pose() if busy else Pose(scale=HIDDEN)}
    for name, frames in PRESSES.items():
        poses[name] = Pose(z=-1.2 * max(tap(f, f0) for f0 in frames))
    pitch = roll = 0.0
    for f0, f1, a, b in ROCKS:
        t = smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f1, f1 + 4)))
        pitch, roll = pitch + a * t, roll + b * t
    poses["dpad"] = Pose(pitch=pitch, roll=roll)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name + ".png"))  # noqa: E731
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict(case=load("pcenginecd_print"), parts=load("pcenginecd_parts")))

    moving, lock = buttons(m)
    still, pressed = controller(m)
    left, _ = shell(m, "left", ("logo",))
    everything = sides(m) + deck(m) + front(m) + underside(m) + left_side(m) + left + bay(m) + lock + still
    parts = {"lid": lid(m), "disc": (disc(m), Vector(L.SEAT)), **moving, **pressed}
    for obj, at in parts.values():
        obj.location = at
    unshaded = ("disc", "busy")
    resting = [obj for name, (obj, _) in parts.items() if name not in unshaded]
    shade(everything + resting, everything + resting, reach=24.0, strength=0.62, rays=56, ground=0.0)
    shade([parts[name][0] for name in unshaded], [], strength=0.0)
    lit(everything + resting)
    whole = join(everything, "pcenginecd")
    finish("pcenginecd", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "PC Engine Duo", shaded=True)


if __name__ == "__main__":
    main()
