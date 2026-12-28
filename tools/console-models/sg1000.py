"""The console theme's SG-1000 system model (godot/themes/console/models/systems/sg-1000.glb): Sega's SG-1000 of 1983 and its hard-wired
SJ-200 joystick, lying in front of it on its cord.

Built in Blender from the real one's measurements (sg1000_layout.py: its photographs' cameras solved with its shape). The white shell is
sheets: the top, level in front, sloped under the label and nearly level behind; the flared skirt round its front and sides, lofted from
the top's edge to its own, which stops short of the back; the step and the ledge behind, and the block the grey plate stands on. The
slot with its two flaps, HOLD, the power window and the back's sockets are modelled; the label and the grilles' louvres are printed, so that
the mipmaps even their thin lines out.

White plastic burns out to one flat shape under the launcher's lights, so the way each face turns to the light (sg1000_layout.lit) and the
shade in the hollows (relief.shade) are baked into the vertex colours.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (home in its slot, shrunk to nothing), the slot's two
flaps, the lit power window (shrunk to nothing), HOLD, the stick and the joystick's two fire buttons.

The `focused` clip (8 s, looping) plays a cartridge (a made-up game): it drops into the slot, pushing the flaps down, and the power light
comes on; the stick is swung about and the fire buttons pressed, HOLD pauses the game and starts it again; then the light goes out and the
cartridge rises out and goes, the flaps closing after it.

Two materials (case, metal) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/sg1000_print.py artifacts/made-up-games <images>
    blender --background --python tools/console-models/sg1000.py -- <images> godot/themes/console/models/systems/sg-1000.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plugs  # noqa: E402
import sg1000_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, spread, wall  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from props import tube  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.5, metal=0.38)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.06                                                   # how far what lies on a face stands out of it
ROUND = 0.08                                                # how far down the shoulder behind the notches its rounded edge runs
FALL = math.atan2(L.TOP[2][1] - L.TOP[4][1], L.TOP[4][0] - L.TOP[2][0])      # how far the back of the top leans back
LEAN = Matrix.Rotation(-FALL, 4, "X")                       # square to it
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


def holed(outline, holes, mat, place, lines=()):
    """A sheet over an outline with holes in it: place(u, v) stands it. lines: more edges, where it bends or its baked shade should stay."""
    piece = CutSheet()
    piece.cut([(outline, True)] + [(h, True) for h in holes] + [(line, False) for line in lines], lambda u, v: 0.0)
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    return piece.build("sheet", keep, mat, lambda u, v, h: place(u, v))


def on_top(u, v, h=0.0):
    """A point of the top, h over it."""
    return u, v, L.top(v) + h


# ---- The white shell -------------------------------------------------------------------------------------------------------------

def columns():
    """Round the skirt from the middle of its front to the notch, on the right: the top's edge, the skirt's, and the way in from the edge."""
    s, r, c = L.LIP, L.LIP["r"], L.CORNER
    front = L.CREASE[0][1]
    out = [((min(x, front - c), L.FRONT), (x, s["front"]), (0.0, 1.0)) for x in spread(0.0, s["half"] - r, 30.0)]
    for k in range(1, 7):
        a = math.radians(-90.0 + 15.0 * k)
        out.append(((front - c + c * math.cos(a), L.FRONT + c + c * math.sin(a)), (s["half"] - r + r * math.cos(a), s["front"] + r + r * math.sin(a)),
                    (-math.cos(a), -math.sin(a))))
    out += [((L.between(L.CREASE, y), y), (s["half"], y), (-1.0, 0.0)) for y in (14.5, 30.0, 46.0, 61.8, 78.0, L.NOTCH)]
    return out


def rows(way, places):
    """The skirt's lines at each column, from just inside the top's edge down to the turn under it."""
    lines = [[] for _ in range(7)]
    for (cx, cy), (ox, oy), (ix, iy) in places:
        crease, edge = Vector((cx, cy, L.top(cy))), Vector((ox, oy, L.lip(oy)))
        at = (cx + ix * L.SOFT, cy + iy * L.SOFT)
        deep = edge.z - L.LIP["deep"]
        points = [Vector((*at, L.top(at[1]))), crease.lerp(edge, 0.05), crease.lerp(edge, 0.45), crease.lerp(edge, 0.9), edge,
                  Vector((ox + ix * 3.4, oy + iy * 3.4, deep)), Vector((ox + ix * 16.0, oy + iy * 16.0, deep))]
        for line, p in zip(lines, points):
            line.append((way * p.x, p.y, p.z))
    return lines


def skirt(m):
    """The flared skirt, its ends at the notches, and the sides behind them: the same slope down to the walls, and the walls."""
    mat, parts, places = m["case"], [], columns()
    ends = [(L.between(L.CREASE, y), y, L.between(L.STEP, y)) for y in (L.STEP[0][0], *(p[0] for p in L.STEP[1:3]))]
    for way in (-1, 1):
        lines = rows(way, places)
        middle = Vector((0.0, 70.0, 20.0))
        for a, b, tone in ((0, 5, "case"), (4, 6, "case"), (5, 7, "under")):      # its turn under stays sharp
            parts.append(tint(smoothed(wall({0: "skirt", 4: "lip", 5: "under"}[a], lines[a:b], mat, lambda p: p - middle), 32.0), mat, tone))
        last = [line[-1] for line in lines]
        t = (L.WALL - abs(last[1][0])) / (abs(last[4][0]) - abs(last[1][0]))
        meet = tuple(Vector(last[1]).lerp(Vector(last[4]), t))
        parts.append(flat([([(way * L.WALL, L.NOTCH, last[5][2]), meet, *last[3:6]], (0, 1, 0))], mat, "case"))
        soft_in = lambda x, y, z: (way * (x - L.SOFT), y, z)  # noqa: E731
        edge = [last[0]] + [soft_in(*p) for p in ends]
        down = [last[1]] + [tuple(Vector((way * x, y, z)).lerp(Vector((way * L.WALL, y, L.EAVES)), ROUND)) for x, y, z in ends]
        eaves = [meet] + [(way * L.WALL, y, L.EAVES) for _, y, _ in ends]
        parts.append(tint(smoothed(wall("shoulder", [edge, down, eaves], mat, (way, 0, 1)), 32.0), mat, "case"))
        foot = [(way * L.WALL, y, L.BASE["top"]) for _, y, _ in eaves]
        parts.append(tint(wall("side", [eaves, foot], mat, (way, 0, 0)), mat, "case"))
    return parts


def deck(m):
    """The top, front to back, with its holes: HOLD's, the grilles', which are printed, and the grey plate's."""
    mat, s, g, h, p = m["case"], L.SOFT, L.GRILLE, L.HOLD, L.PLATE
    half = [(cx + ix * s, cy + iy * s) for (cx, cy), _, (ix, iy) in columns()]
    (h0, h1, end, _), (y2, _) = L.HOUSE["top"], L.STEP[0]
    half += [(L.CREASE[3][1] - s, y2), (h0, y2), (h1, end)]
    outline = half[1:] + [(-x, y) for x, y in reversed(half[1:])]
    grilles = [rect(*sorted((way * g["x"][0], way * g["x"][1])), *g["y"]) for way in (-1, 1)]
    holes = [rect(*h["x"], *h["y"]), soft(-p["x"], p["x"], *p["y"], p["r"], 3)] + grilles
    bends = [(L.TOP[1][0] - 1.6, 128.9), (L.TOP[1][0] + 1.6, 128.2), (L.TOP[2][0] - 1.6, 109.9), (L.TOP[2][0] + 1.6, 109.1)]
    lines = [[(-x, y), (x, y)] for y, x in bends]
    lines += [[(x, -9.0), (x, L.TOP[1][0] - 1.6)] for x in (-90.0, -45.0, 0.0, 45.0)] + [[(way * x, L.TOP[2][0] + 1.6), (way * x, y2)] for way in (-1, 1) for x in (h0, 107.0)]
    parts = [tint(smoothed(holed(outline, holes, mat, on_top, lines), 5.0), mat, "case")]
    middle = sum(g["x"]) / 2
    for way, grille in zip((-1, 1), grilles):
        sheet = quads("grille", [([on_top(*q) for q in grille], (0, 0, 1))], mat)
        parts.append(printed(sheet, mat, "grille", lambda co, way=way: (co.x - way * middle, co.y)))
    return parts


def behind(m):
    """Behind the top: the step and the ledge each side of the block the plate stands on, the block's sides and back, the back wall."""
    mat, parts = m["case"], []
    (y0, z0), (y1, z1), (y2, z2), (y3, z3) = L.STEP
    (h0, h1, hy, hz), (f0, f1, fy) = L.HOUSE["top"], L.HOUSE["foot"]
    fz = L.between(L.STEP, fy)
    x0, x1, xf, x2 = (L.between(L.CREASE, y) - L.SOFT for y in (y0, y1, fy, y2))
    for way in (-1, 1):
        w = lambda x, y, z, way=way: (way * x, y, z)  # noqa: E731
        steps = [[w(h0, y0, z0), w(x0, y0, z0)], [w(f0, y1, z1), w(x1, y1, z1)], [w(f1, fy, fz), w(xf, fy, fz)], [w(f1, y2, z2), w(x2, y2, z2)]]
        for a, b, way_out in ((0, 1, (0, 1, 0.4)), (1, 3, (0, 0, 1))):
            parts.append(tint(wall("step", steps[a:b + 1], mat, way_out), mat, "case"))
        parts.append(tint(wall("house", [[w(h0, y0, z0), w(h1, hy, hz)], [w(f0, y1, z1), w(f1, fy, fz)]], mat, (way, 0, 0.3)), mat, "case"))
    parts.append(flat([([(-h1, hy, hz), (h1, hy, hz), (f1, fy, fz), (-f1, fy, fz)], (0, 1, 0.4)), ([(-f1, fy, fz), (f1, fy, fz), (f1, y2, z2), (-f1, y2, z2)], (0, 0, 1))],
                      mat, "case"))
    e = L.WALL
    cx, cz = Vector((x2 + L.SOFT, z2)).lerp(Vector((e, L.EAVES)), ROUND)
    back = [(-e, y3, z3), (e, y3, z3), (e, y2, L.EAVES), (cx, y2, cz), (x2, y2, z2), (-x2, y2, z2), (-cx, y2, cz), (-e, y2, L.EAVES)]
    parts.append(flat([(back, (0, 1, 0))], mat, "case"))
    return parts


# ---- What stands in it -----------------------------------------------------------------------------------------------------------

def label(m):
    """The label, just off the slope. The print has a margin of the case's own white round it, over the bend before it, so that the mipmaps and
    not the sheet's edge draw its thin blue frame."""
    mat, (front, _, x0), (back, _, x1) = m["metal"], L.LABEL["front"], L.LABEL["back"]
    long = L.LABEL_LONG / (back - front)
    lines = []
    for y, aside in ((front - L.AROUND["front"], 2.6), (L.TOP[1][0], 2.6), (front, 2.6), (back, L.AROUND["back"]), (back + L.AROUND["back"], L.AROUND["back"])):
        half = x0 + (x1 - x0) * (max(y, front) - front) / (back - front) + aside
        lines.append([(x, y, L.top(y) + 0.3) for x in (-half, 0.0, half)])
    sheet = wall("label", lines, mat, (0, 0, 1))
    return [printed(sheet, mat, "label", lambda co: (co.x, long * (co.y - front)))]


def plate(m):
    """The grey plate and the slot in it, down to its flaps, and the dark under them."""
    mat, p, s = m["case"], L.PLATE, L.SLOT
    edge = soft(-p["x"], p["x"], *p["y"], p["r"], 3)
    face = [tuple(q) for q in inset(edge, 0.6)]
    hole = soft(-s["x"], s["x"], *s["y"], 1.6, 3)
    parts = [tint(wall("seam", [[on_top(*q) for q in edge], [on_top(*q, -0.3) for q in face]], mat, (0, 0, 1), closed=True), mat, "plate_edge")]
    lines = [[(x, p["y"][0] + 0.6), (x, p["y"][1] - 0.6)] for x in (-46.0, 46.0)]
    parts.append(tint(holed(face, [hole], mat, lambda u, v: on_top(u, v, -0.3), lines), mat, "plate"))
    half, y0, y1 = s["floor"]
    rings = [(hole, -0.3), ([tuple(q) for q in inset(hole, 0.7)], -1.1), (soft(-half, half, y0, y1, 1.0, 3), -s["deep"])]
    middle = Vector((0.0, (y0 + y1) / 2, L.top(y0)))
    parts.append(tint(smoothed(wall("slot", [[on_top(*q, h) for q in ring] for ring, h in rings], mat, lambda q: middle - q, closed=True), 30.0), mat, "slot"))
    lean = (s["shaft"] - s["deep"]) * math.tan(FALL)        # the shaft leans with the plate, as the cartridge does
    shaft = [[on_top(*q, -s["deep"]) for q in rings[2][0]], [(x, y - lean, L.top(y) - s["shaft"]) for x, y in rings[2][0]]]
    parts.append(tint(wall("shaft", shaft, mat, lambda q: Vector((0.0, middle.y, q.z)) - q, closed=True), mat, "dark"))
    parts.append(flat([(shaft[1], (0, 0, 1))], mat, "dark"))
    return parts


def flap(m, way):
    """One of the slot's flaps (way 1 the back one), its origin at its hinge."""
    mat, (half, y0, y1) = m["case"], L.SLOT["floor"]
    long = (y1 - y0) / 2 - 0.02
    parts = [tint(box("flap", 0.02 - half, half - 0.02, *sorted((-way * long, -way * 0.02)), -1.0, 0.0, mat), mat, "flap")]
    if way < 0:                                             # where they meet
        parts.append(flat([([(x, y, ON) for x, y in rect(-half, half, long - 0.6, long)], (0, 0, 1))], mat, "plate"))
    part = join(parts, "flap") if len(parts) > 1 else parts[0]
    part.data.transform(LEAN)
    return part, Vector(on_top(0.0, y1 if way > 0 else y0, 0.15 - L.SLOT["deep"]))


def hold(m):
    """HOLD, its origin at its foot's middle; and the hole it stands in."""
    mat, (x0, x1), (y0, y1) = m["case"], L.HOLD["x"], L.HOLD["y"]
    key = box("hold", x0 - (x0 + x1) / 2 + 0.5, (x1 - x0) / 2 - 0.5, (y0 - y1) / 2 + 0.5, (y1 - y0) / 2 - 0.5, 0.0, 4.0 + L.HOLD["out"], mat)
    bevel(key, 0.5, segments=1)
    hole = well(rect(*L.HOLD["x"], *L.HOLD["y"]), on_top, 4.0, mat, "line", "seam", tint=tint)
    return tint(smoothed(key, 30.0), mat, "red"), Vector(on_top((x0 + x1) / 2, (y0 + y1) / 2, -4.0)), hole


def window(mat, tone, h):
    """The power window, h off the top, its middle at the origin."""
    (w, d) = L.LIGHT["size"]
    return flat([([(x, y, h) for x, y in rect(-w / 2, w / 2, -d / 2, d / 2)], (0, 0, 1))], mat, tone)


def base(m):
    """The grey base: narrower in front, running up under the skirt; the expansion port in its back; its underside."""
    mat, b, e = m["case"], L.BASE, L.EXPANSION
    (y0, w0), (y1, w1), r = b["front"], b["back"], b["r"]
    line = [(-w0 + r, y0), (w0 - r, y0), (w0, y0 + r), (w1, y1 - r), (w1 - r, y1), (r - w1, y1), (-w1, y1 - r), (-w0, y0 + r)]
    high = lambda y: b["top"] + max(0.0, L.NOTCH - y) * 0.07  # noqa: E731
    rings = [[(x, y, h) for x, y in outline] for outline, h in (([tuple(p) for p in inset(line, 0.9)], 0.0), (line, 1.2))] + [[(x, y, high(y)) for x, y in line]]
    middle = Vector((0.0, (y0 + y1) / 2, 0.0))
    back = lambda r_, c: c != 4                             # the back is a sheet of its own, with a hole in it  # noqa: E731
    parts = [strip("base", [ring for ring in rings], mat, closed=True, keep=back)]
    parts = [tint(parts[0], mat, "base"), flat([(rings[0], (0, 0, -1))], mat, "seam")]
    place = lambda u, v, h=0.0: (-u, y1 + h, v)  # noqa: E731
    half, hole = w1 - r, rect(-e["x"][1], -e["x"][0], *e["z"])
    parts.append(tint(holed(rect(-half, half, 0.0, b["top"]), [hole], mat, place), mat, "base"))
    parts += well(hole, place, e["deep"], mat, "seam", "dark", tint=tint)
    a, c, low, top = e["board"]
    parts.append(tint(box("board", a, c, y1 - e["deep"], y1 - 1.5, low, top, mat), mat, "board"))
    hem = [(w1 + 0.1, L.NOTCH), (w1 + 0.1, y1 - r), (w1 - r, y1 + 0.1), (r - w1, y1 + 0.1), (-w1 - 0.1, y1 - r), (-w1 - 0.1, L.NOTCH)]
    parts.append(tint(wall("seam", [[(x, y, b["top"] + h) for x, y in hem] for h in (-0.6, 0.1)], mat, lambda p: p - middle), mat, "seam"))
    return parts


def sockets(m):
    """The back's sockets and switches, and the second player's port in the right wall."""
    mat = m["case"]
    y = L.STEP[3][0] + 0.5
    face = lambda x0, x1, z0, z1, h=0.3: ([(x, y + h, z) for x, z in rect(x0, x1, z0, z1)], (0, 1, 0))  # noqa: E731
    parts = [flat([face(*L.DC["x"], *L.DC["z"]), face(*L.SWITCH["x"], *L.SWITCH["z"]), face(*L.CHANNEL["x"], *L.CHANNEL["z"])], mat, "dark")]
    turn = lambda x, z, h=0.0: Matrix.Translation((x, y + h, z)) @ Matrix.Rotation(math.radians(-90.0), 4, "X")  # noqa: E731
    for profile, tone, x, z, n in ((((L.RF["r"], 0.0), (L.RF["r"], 0.35), (0.0, 0.35)), "dark", L.RF["x"], L.RF["z"], 24),
                                   (((L.RF["jack"], 0.3), (L.RF["jack"], 1.2), (2.7, 1.2), (2.4, 0.5), (0.0, 0.5)), "metal", L.RF["x"], L.RF["z"], 20),
                                   (((3.2, 0.3), (3.2, 0.7), (2.7, 0.7), (2.6, 0.4), (0.0, 0.4)), "pad_seam", sum(L.DC["x"]) / 2, sum(L.DC["z"]) / 2, 16)):
        part = tint(smoothed(lathe("socket", list(profile), mat, n), 30.0), mat, tone)
        part.data.transform(turn(x, z))
        parts.append(part)
    (x0, x1), (z0, z1) = L.SWITCH["x"], L.SWITCH["z"]
    x0, x1, mid = x0 + 2.6, x1 - 0.8, (x0 + x1) / 2
    rocker = [(x0, y + 4.2), (mid, y + 1.0), (x1, y + 2.6)]  # its end by the edge pressed out: off, as photographed
    faces = [([(a[0], a[1], z0 + 0.8), (b[0], b[1], z0 + 0.8), (b[0], b[1], z1 - 0.8), (a[0], a[1], z1 - 0.8)], (0, 1, 0)) for a, b in zip(rocker, rocker[1:])]
    faces += [([(x0, y, z), *[(*p, z) for p in rocker], (x1, y, z)], (0, 0, way)) for z, way in ((z0 + 0.8, -1), (z1 - 0.8, 1))]
    faces += [([(p[0], y, z0 + 0.8), (*p, z0 + 0.8), (*p, z1 - 0.8), (p[0], y, z1 - 0.8)], (way, 0, 0)) for p, way in ((rocker[0], -1), (rocker[2], 1))]
    parts.append(flat(faces, mat, "cart"))
    (y0, y1), (z0, z1) = L.PORT["y"], L.PORT["z"]
    plug = quads("port", [([(L.WALL + 0.2, a, b) for a, b in rect(y0, y1, z0, z1)], (1, 0, 0))], mat)
    parts.append(printed(plug, mat, "port", lambda co: (co.y, co.z)))
    return parts


# ---- The SJ-200, in its own frame ------------------------------------------------------------------------------------------------

PAD = Matrix.Translation((*L.seen(*L.PAD_AT), 0.0)) @ Matrix.Rotation(math.radians(L.PAD_TURN - L.YAW), 4, "Z")


def pad_top(u, v, h=0.0):
    return u, v, L.PAD["high"] + h


def joystick(m):
    """The joystick's box in two halves, its label, the dish round its stick."""
    mat, p = m["case"], L.PAD
    outline = lambda d: soft(d - p["half"], p["half"] - d, d - p["length"], -d, max(0.8, p["r"] - d * 0.8), 4)  # noqa: E731
    r, high = p["round"], p["high"]
    middle = Vector((0.0, -p["length"] / 2, high / 2))
    side = lambda lines, tone: tint(smoothed(wall("pad", [[(x, y, z) for x, y in outline(d)] for d, z in lines], mat, lambda q: q - middle, closed=True), 32.0), mat, tone)  # noqa: E731
    parts = [side([(1.2, 0.0), (0.4, 1.2), (0.0, p["seam"] - 0.35)], "pad"), side([(0.0, p["seam"] - 0.35), (0.0, p["seam"] + 0.35)], "pad_seam"),
             side([(0.0, p["seam"] + 0.35), (0.3, high - r), (0.3 + r * 0.3, high - r * 0.3), (0.3 + r, high)], "pad"),
             flat([([(x, y, 0.0) for x, y in outline(1.2)], (0, 0, -1))], mat, "pad_seam")]
    ring = lambda radius: [(radius * math.cos(2 * math.pi * k / 36), L.DISH["y"] + radius * math.sin(2 * math.pi * k / 36)) for k in range(36)]  # noqa: E731
    dish = [(ring(radius), h) for radius, h in L.DISH["rings"]]
    lines = [[(-19.0, y), (19.0, y)] for y in (-15.0, -31.0, -71.0, -98.0)]
    parts.append(tint(holed(outline(0.3 + r), [dish[0][0]], mat, pad_top, lines), mat, "pad_top"))
    parts.append(tint(wall("dish", [[pad_top(*q, h) for q in line] for line, h in dish], mat, (0, 0, 1), closed=True), mat, "pad_top"))
    a, b, wide = L.DISH["ticks"]
    for k in range(8):
        turn = Matrix.Translation(pad_top(0.0, L.DISH["y"], L.DISH["rings"][1][1])) @ Matrix.Rotation(math.radians(45.0 * k), 4, "Z")
        parts.append(flat([([turn @ Vector((x, y, 0.35)) for x, y in rect(a, b, -wide, wide)], (0, 0, 1))], mat, "tick"))
    sheet = quads("name", [([pad_top(x, y, ON) for x, y in rect(*L.PAD_LABEL["x"], *L.PAD_LABEL["y"])], (0, 0, 1))], mat)
    parts.append(printed(sheet, mat, "pad", lambda co: (co.x, co.y)))
    return parts


def fire(m, way):
    """A fire button on a side (way 1 its right), folded round the corner by the cord, its origin on the side."""
    mat, f, half = m["case"], L.FIRE, L.PAD["half"]
    (y0, y1), (z0, z1), x = f["y"], f["z"], half + f["out"]
    line = [(half - 1.0, y0), (x - 0.7, y0), (x, y0 + 0.7), (x, y1 - 1.6), (x - 1.6, y1), (half - f["wrap"], y1), (half - f["wrap"], y1 - 1.6), (half - 1.0, y1 - 1.6)]
    rings = [[(way * (u if u <= half else u - d), v, z) for u, v in line] for z, d in ((z0, 0.6), (z0 + 0.8, 0.0), (z1 - 0.8, 0.0), (z1, 0.6))]
    at = Vector((way * half, (y0 + y1) / 2, (z0 + z1) / 2))
    centre = Vector((way * (half - 2.0), (y0 + y1) / 2, (z0 + z1) / 2))
    parts = [wall("fire", rings, mat, lambda q: q - centre, closed=True), quads("ends", [(rings[0], (0, 0, -1)), (rings[-1], (0, 0, 1))], mat)]
    part = tint(join(parts, "fire"), mat, "red")
    part.data.transform(Matrix.Translation(-at))
    return part, at


def stick(m):
    """The stick, its origin in the middle of its dish."""
    part = tint(smoothed(lathe("stick", list(L.STICK), m["case"], 22), 40.0), m["case"], "stick")
    return part, Vector(pad_top(0.0, L.DISH["y"]))


def cord(m):
    """The joystick's cord, from its end round to the console's left wall, a ribbed relief at each end."""
    mat = m["case"]
    ribs = [(1.6, 6.0), (0.5, 4.6)] + [step for k in range(6) for step in ((1.5, 4.7 - 0.12 * k), (1.0, 3.7 - 0.1 * k))] + [(0.6, 3.6), (0.0, 2.5)]
    paths = []
    parts = []
    for at, way in ((PAD @ Vector((0.0, -0.4, L.PAD["seam"])), PAD.to_3x3() @ Vector((0.0, 1.0, 0.0))), (Vector((-L.WALL + 0.4, L.CORD["y"], L.CORD["z"])), Vector((-1.0, 0.0, 0.0)))):
        relief, end = plugs.ribbed("relief", 0.0, ribs, None)
        placed, tip, out = plugs.place([(lambda o: tint(o, mat, "cord"), relief)], end, mat, at, way)
        parts += [smoothed(p, 30.0) for p in placed]
        paths.append((tip, out))
    (pad, pad_out), (wall_end, wall_out) = paths
    path = [wall_end, wall_end + wall_out * 5.0, *[Vector((*L.seen(x, y), z)) for x, y, z in L.CABLE], pad + pad_out * 8.0, pad]
    wire = tube("cord", curve(path, 6), L.CABLE_R, mat, 9)
    return parts + [tint(smoothed(wire, 60.0), mat, "cord")]


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge, its foot's middle at its origin, square to the plate: its label on its front, its name along its top, ribs down its sides."""
    mat, (w, t, h), (lw, lh, below), (tw, th) = m["case"], L.CART["size"], L.CART["label"], L.CART["top"]
    shell = box("cartridge", 0.9 - w / 2, w / 2 - 0.9, -t / 2, t / 2, 0.0, h, mat)
    bevel(shell, 1.0, segments=1)
    count, first, pitch = L.CART["ribs"]
    ribs = [box("rib", *sorted((way * (w / 2 - 1.2), way * w / 2)), 1.6 - t / 2, t / 2 - 1.6, h - first - k * pitch - 1.6, h - first - k * pitch, mat)
            for way in (-1, 1) for k in range(count)]
    body = tint(smoothed(join([shell] + ribs, "cartridge"), 30.0), mat, "cart")
    z1 = h - below
    front = quads("front", [([(x, -t / 2 - ON, z) for x, z in rect(-lw / 2, lw / 2, z1 - lh, z1)], (0, -1, 0))], mat)
    printed(front, mat, "cart", lambda co: (co.x, co.z - z1 + lh))
    edge = quads("edge", [([(x, y, h + ON) for x, y in rect(-tw / 2, tw / 2, -th / 2, th / 2)], (0, 0, 1))], mat)
    printed(edge, mat, "cart_top", lambda co: (co.x, co.y + th / 2))
    part = join([body, front, edge], "cartridge")
    part.data.transform(LEAN)
    return part, Vector(on_top(0.0, L.CART["y"])) - UP * L.CART["sunk"]


# ---- The light in it -------------------------------------------------------------------------------------------------------------

GLOW = {"red", "tick", "metal"}                             # the tones light is baked into only in part
THIN = dict(lip=0.85, under=0.5, base=0.5)                                    # the least of its colour a part shows, whose lines are a pixel or two wide in the grid


def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (sg1000_layout.lit) over its shade: all of it into the plastic, less into the prints and the red keys."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        least = THIN.get(obj.name.split(".")[0], 0.0)
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            for i in p.loop_indices:
                v = L.lit(normals[i])
                v = max(least * L.lit(normals[i]) / L.lit((0.0, 0.0, 1.0)), layer.data[i].color[0] * (0.7 + 0.3 * v if tone is None or tone in GLOW else v))
                layer.data[i].color = (*(v * k for k in L.cast(normals[i], tone in L.DARK or obj.name == "cartridge")), 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

RISE = 84.0          # how far over its seat the cartridge appears


def along(d, **pose):
    """A pose moved d along the plate's normal."""
    return Pose(x=UP.x * d, y=UP.y * d, z=UP.z * d, **pose)


def tap(f, f0, hold_=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold_, f0 + 7 + hold_)))


def height(f):
    """How far over its seat the cartridge is: it drops in, stays while the game is played, and rises out."""
    if f < 30:
        return RISE * (1 - ease_in(phase(f, 18, 30)))
    return RISE * ease_out(phase(f, 206, 220))


def cartridge_at(f):
    if f < 8 or f >= 228:
        return Pose(scale=HIDDEN)
    grown = HIDDEN + (1 - HIDDEN) * back_out(phase(f, 8, 16)) if f < 16 else max(HIDDEN, 1 - ease_in(phase(f, 218, 228)))
    return along(height(f), scale=grown)


def opened(f):
    """The flaps' angle: just ahead of the cartridge's foot, out of its way."""
    deep = L.CART["sunk"] - L.SLOT["deep"] - height(f)      # how far its foot is under them
    room = L.CART["y"] - L.CART["size"][1] / 2 - L.SLOT["floor"][1]
    return min(84.0, math.degrees(math.atan2(max(0.0, deep + 6.0), room - 1.0))) if 8 <= f < 228 else 0.0


def moved(way, d):
    """A pose moved d the way way points in the joystick's frame."""
    v = PAD.to_3x3() @ Vector(way) * d
    return Pose(x=v.x, y=v.y, z=v.z)


def timeline(f):
    t, angle = phase(f, 52, 196), opened(f)
    k = 13.0 * math.sin(math.pi * t) * (1.0 - max(tap(f, 118, 14), 0.0))     # still while the game is paused
    return {"cartridge": cartridge_at(f), "flap_front": Pose(pitch=-angle), "flap_back": Pose(pitch=angle),
            "power_light": Pose() if 38 <= f < 202 else Pose(scale=HIDDEN),
            "hold": along(-1.7 * max(tap(f, 112), tap(f, 136))),
            "stick": Pose(pitch=k * math.sin(2 * math.pi * 4.0 * t), roll=k * math.cos(2 * math.pi * 3.0 * t)),
            "fire_left": moved((1.0, 0.0, 0.0), 1.2 * max(tap(f, f0) for f0 in (64, 80, 96, 152, 168, 184))),
            "fire_right": moved((-1.0, 0.0, 0.0), 1.2 * max(tap(f, f0) for f0 in (72, 88, 160, 176)))}


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "sg1000_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    key, key_at, key_hole = hold(m)
    glass, spot = window(m["case"], "window", ON), Vector(on_top(L.LIGHT["x"], L.LIGHT["y"]))
    glass.data.transform(Matrix.Translation(spot))
    everything = skirt(m) + deck(m) + behind(m) + label(m) + plate(m) + key_hole + base(m) + sockets(m) + [glass]
    still = joystick(m)
    for part in still:
        part.data.transform(PAD)
    everything += still + cord(m)

    parts = {"cartridge": cartridge(m), "flap_front": flap(m, -1), "flap_back": flap(m, 1), "power_light": (window(m["case"], "lit", 3 * ON), spot), "hold": (key, key_at)}
    for name, (part, at) in (("stick", stick(m)), ("fire_left", fire(m, -1)), ("fire_right", fire(m, 1))):
        part.data.transform(PAD.to_3x3().to_4x4())
        parts[name] = (part, PAD @ at)
    for part, where in parts.values():
        part.location = where
    bare = ("cartridge", "power_light")
    resting = [spec[0] for name, spec in parts.items() if name not in bare]
    blockers = [part for part in everything + resting if not part.name.startswith("label")]      # it lies on the slope: it would shade it
    shade(everything + resting, blockers, reach=26.0, strength=0.6, rays=56, ground=0.0)
    shade([parts[name][0] for name in bare], [], strength=0.0)
    lit(everything + resting + [parts["cartridge"][0]])
    finish("sg1000", join(everything, "sg1000"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "SG-1000", shaded=True)


if __name__ == "__main__":
    main()
