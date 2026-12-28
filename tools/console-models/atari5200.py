"""The console theme's Atari 5200 system model (godot/themes/console/models/systems/atari5200.glb): the four-port Atari 5200 SuperSystem and
its controller, plugged in in front of it.

Built in Blender from the real one's measurements (atari5200_layout.py: its photographs' cameras solved with its shape). The console is a
slab tipped on a vented strip in front and a narrower block behind: its front panel bent down from a row of vents, the POWER plate, the
brushed aluminium band folded over its ends, the slot between two blocks of vents, the storage lid; four ports sunk in its front face; its
sides' deeper skirts under the seam. The controller is lofted along its length: the sunk keypad with its twelve keys in their wells, the
aluminium strip, the stick in its rubber boot in a raised collar, START, PAUSE and RESET in their frame, two fire buttons on each side.

Black plastic loses its shape on a dark grid, so the way each face turns to the light (atari5200_layout.lit) and the shade in the
hollows (relief.shade) are baked into the vertex colours. The vents are drawn in the texture, whose mipmaps even them out in the grid. The
only light is the real one's: the red LED under the round window in the front panel.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (home in its slot, shrunk to nothing), POWER, the lit
window (shrunk to nothing), the controller's stick, START and its near lower fire button.

The `focused` clip (8 s, looping) plays a cartridge: it drops into the slot, POWER goes in and the light comes on, START begins the game;
the stick is swung about and the fire button pressed. Then POWER again, the light goes out, and the cartridge rises out and goes.

Two materials (case, metal) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/atari5200_print.py <images>
    blender --background --python tools/console-models/atari5200.py -- <images> godot/themes/console/models/systems/atari5200.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atari5200_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, spread, wall  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.5, metal=0.42)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
GLOW = {"silver", "pin", "orange", "fire", "yellow", "green", "red"}   # the tones light is baked into only in part
ON = 0.06                                                   # how far what lies on a face stands out of it
# The slab's frame, tipped about the strip's foot, onto the table.
SETTLE = Matrix.Rotation(math.radians(L.TILT), 4, "X") @ Matrix.Translation((0.0, -L.PIVOT[0], -L.PIVOT[1]))
UP = (SETTLE.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()    # out of the slab's top


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def printed(obj, mat, name, place, faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def holed(outline, holes, mat, place, lines=()):
    """A flat sheet over an outline with holes in it: place(u, v) stands it. lines: more edges, so the baked shade stays by the holes."""
    piece = CutSheet()
    piece.cut([(outline, True)] + [(h, True) for h in holes] + [(line, False) for line in lines], lambda u, v: 0.0)
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    return piece.build("sheet", keep, mat, lambda u, v, h: place(u, v))


def funnel(hole, steps, mat, place, floor="dark"):
    """A hollow under a hole: steps of (outline, depth, the tone of the wall down to it), then its floor."""
    parts, above, high = [], hole, 0.0
    middle = Vector(place(*(sum(p[k] for p in hole) / len(hole) for k in (0, 1)), -steps[-1][1] / 2))
    for outline, deep, tone in steps:
        rows = [[place(u, v, -d) for u, v in ring] for ring, d in ((above, high), (outline, deep))]
        parts.append(tint(wall("hollow", rows, mat, lambda p: middle - p, closed=True), mat, tone))
        above, high = outline, deep
    out = Vector(place(0.0, 0.0, 1.0)) - Vector(place(0.0, 0.0, 0.0))
    parts.append(flat([([place(u, v, -high) for u, v in above], out)], mat, floor))
    return parts


# ---- The console, in its own frame -----------------------------------------------------------------------------------------------

def top_at(y):
    return L.panel(y)


def level(u, v, h=0.0):
    return u, v, h


def deck(m):
    """The flat top, front to back: the front panel and its vents, the POWER plate, the band, the slot's panel and the lid."""
    mat, metal, x, slot, key = m["case"], m["metal"], L.FLAT, L.SLOT, L.POWER
    across, vents = spread(-x, x, 38.0), L.VIEWS["vents"][2]
    slope = lambda ys: [[(u, y, top_at(y)) for u in across] for y in ys]  # noqa: E731
    parts = [tint(wall("panel", slope(spread(0.0, vents, 30.0)), mat, (0, 0, 1)), mat, "case")]
    row = wall("vents", slope([vents, L.HINGE, L.PLATE[0]]), mat, (0, 0, 1))
    parts.append(printed(row, mat, "vents", lambda co: (co.x, co.y)))

    hole = rect(*key["x"], *key["y"])
    plate = holed(rect(-x, x, *L.PLATE), [hole], mat, level, [([(u, L.PLATE[0]), (u, L.PLATE[1])]) for u in (0.0, 100.0, 140.0)])
    parts.append(tint(plate, mat, "case"))
    parts += funnel(hole, [([tuple(p) for p in inset(hole, 2.0)], key["deep"], "gloss")], mat, level, "gloss")

    (y0, y1), (a, b, c, d) = L.BAND, L.LETTERS
    for u0, u1 in ((-x, a), (a, b), (b, x)):
        for v0, v1 in ((y0, c), (c, d), (d, y1)):
            cell = quads("band", [([level(u, v, 0.25) for u, v in rect(u0, u1, v0, v1)], (0, 0, 1))], metal)
            parts.append(printed(cell, metal, "letters" if (u0, v0) == (a, c) else "band", lambda co: (co.x, co.y)))
    parts.append(flat([([(way * x, y, h) for y, h in ((y0, 0.25), (y1, 0.25), (y1, 0.0), (y0, 0.0))], (way, 0, 0)) for way in (-1, 1)]
                      + [([(-x, y, 0.0), (x, y, 0.0), (x, y, 0.25), (-x, y, 0.25)], (0, side, 0)) for y, side in ((y0, -1), (y1, 1))], metal, "silver"))

    hole = soft(-slot["x"], slot["x"], *slot["y"], slot["r"], 3)
    half, back, front = slot["well"]
    around = holed(rect(-x, x, L.PANEL[0], L.LID), [hole], mat, level, [([(u, L.PANEL[0]), (u, L.LID)]) for u in (-90.0, -74.0, 74.0, 90.0)])
    parts.append(printed(around, mat, "deck", lambda co: (co.x, co.y)))
    lip = [tuple(p) for p in inset(hole, 1.6)]
    parts += funnel(hole, [(lip, slot["lip"], "case"), (soft(-half, half, back, front, 0.6, 3), slot["deep"], "side")], mat, level)
    parts.append(tint(wall("lid", [[(u, y, z) for u in across] for y, z in ((L.LID, 0.0), (290.0, -0.3), L.BACK[0])], mat, (0, 0, 1)), mat, "case"))
    return parts


def corners(way):
    """The front corner's edges at one end: the top's, the face's foot, and the side's top and foot past the corner's chamfer."""
    (y0, z0), (y1, z1) = L.FACE
    return (way * L.FLAT, y0, z0), (way * L.FLAT, y1, z1), (way * L.END, L.LIP[0], top_at(L.LIP[0]) - L.DROP), (way * L.END, *L.LIP)


def sides(m):
    """The ends: the chamfer along the top, the corners, the sides over and under the seam, the notch under the lid."""
    mat, metal, x, e = m["case"], m["metal"], L.FLAT, L.END
    last, (s0, s1) = L.SEAM[1][0], L.SEAM
    parts = []
    for way in (-1, 1):
        out = (way, 0, 0)
        edge = lambda y: ((way * x, y, top_at(y)), (way * e, max(y, L.LIP[0]), top_at(max(y, L.LIP[0])) - L.DROP))  # noqa: E731
        for a, b, tone in ((0.0, L.HINGE, "gloss"), (L.HINGE, L.BAND[0], "gloss"), (L.BAND[1], L.PANEL[1], "gloss"), (L.PANEL[1], last, "gloss")):
            parts.append(flat([([*edge(a), *edge(b)[::-1]], (way, 0, 1))], mat, tone))
        fold = quads("fold", [([*edge(L.BAND[0]), *edge(L.BAND[1])[::-1]], (way, 0, 1))], metal)
        parts.append(printed(fold, metal, "band", lambda co: (co.x + math.copysign(1.5, co.x) if abs(co.x) > x + 1 else co.x, co.y)))
        head, foot, side_top, side_foot = corners(way)
        parts.append(flat([([(way * x, 0.0, top_at(0.0)), head, side_top], (way, -1, 1)), ([head, foot, side_foot, side_top], (way, -1, 0))], mat, "front"))
        upper = [side_top, (way * e, L.HINGE, -L.DROP), (way * e, last, -L.DROP), (way * e, *s1), (way * e, *s0)]
        lower = [(way * e, y, z - 0.5) for y, z in (s0, s1)] + [(way * e, *p) for p in L.SKIRT[::-1]] + [side_foot]
        parts.append(flat([(upper, out), (lower, out)], mat, "side"))
        parts.append(flat([([(way * e, *s0), (way * e, *s1), lower[1], lower[0]], out)], mat, "seam"))
        hem = lambda y0, y1, h0, h1: ([(way * (e + ON), y, z) for y, z in ((y0, h0), (y1, h1), (y1, h1 - 2.4), (y0, h0 - 2.4))], out)  # noqa: E731
        parts.append(flat([hem(L.LIP[0], L.HINGE, top_at(L.LIP[0]) - L.DROP, -L.DROP), hem(L.LID, last, -L.DROP, -L.DROP)], mat, "gloss"))
        parts.append(flat([([(way * (e + ON), *p) for p in L.NOTCH], out)], mat, "dark"))
    return parts


def back(m):
    """The back: the lid's chamfer and its fall to the seam, the lower half under it with the two finger holds, and the back corners."""
    mat, x, e, last = m["case"], L.FLAT, L.END, L.SEAM[1][0]
    lines, parts = L.BACK, []
    for (a, b), tone in zip(zip(lines, lines[1:]), ("case", "side", "seam", "side")):
        parts.append(flat([([(-x, *a), (x, *a), (x, *b), (-x, *b)], (0, 1, 0.3))], mat, tone))
    for way in (-1, 1):
        rim = [(way * e, last, -L.DROP), (way * e, *L.SEAM[1]), (way * e, last, L.SEAM[1][1] - 0.5), (way * e, *L.SKIRT[-1])]
        parts.append(flat([([(way * x, *lines[0]), (way * x, *lines[1]), rim[0]], (way, 1, 1)), ([(way * x, *lines[1]), (way * x, *lines[2]), rim[1], rim[0]], (way, 1, 0)),
                           ([(way * x, *lines[3]), (way * x, *lines[4]), rim[3], rim[2]], (way, 1, 0))], mat, "side"))
        parts.append(flat([([(way * x, *lines[2]), (way * x, *lines[3]), rim[2], rim[1]], (way, 1, 0))], mat, "seam"))
        parts.append(flat([([(way * u, 339.4 + (z + 37.2) * 0.35, z) for u, z in rect(*L.GRIPS["x"], *L.GRIPS["z"])], (0, 1, 0))], mat, "dark"))
    return parts


def under(m):
    """Under the slab: its lip, its skirts' level, the wall behind them, the vented strip in front and the block behind."""
    mat, x, e = m["case"], L.FLAT, L.END
    (y0, z0, a), (y1, z1, b) = L.STRIP["top"], L.STRIP["foot"]
    lines = [L.LIP, *L.SKIRT]
    parts = [flat([([(-x, *L.FACE[1]), (x, *L.FACE[1]), (e, *L.LIP), (-e, *L.LIP)], (0, -1, -1))], mat, "front")]
    for (p, q), way in zip(zip(lines, lines[1:]), ((0, 0, -1), (0, 0, -1), (0, 1, 0), (0, 0, -1))):
        parts.append(flat([([(-e, *p), (e, *p), (e, *q), (-e, *q)], way)], mat, "side" if way[1] else "gloss"))
    parts.append(flat([([(-e, *L.SKIRT[-1]), (e, *L.SKIRT[-1]), (x, *L.BACK[-1]), (-x, *L.BACK[-1])], (0, 0, -1))], mat, "gloss"))
    face = quads("strip", [([(-a, y0, z0), (a, y0, z0), (b, y1, z1), (-b, y1, z1)], (0, -1, 0))], mat)
    long = L.VIEWS["base"][3]
    parts.append(printed(face, mat, "base", lambda co: (co.x, long * (co.z - z1) / (z0 - z1))))
    (y2, z2) = L.SKIRT[0]
    parts.append(flat([([(way * a, y0, z0), (way * b, y1, z1), (way * b, y2, z2 - 0.4), (way * a, y2 - 8.0, z2 + 3.0)], (way, 0, 0)) for way in (-1, 1)]
                      + [([(-b, y1, z1), (b, y1, z1), (b, y2, z2 - 0.4), (-b, y2, z2 - 0.4)], (0, 0, -1))], mat, "gloss"))
    (w0, ya, za), (w1, yb, zb), yf = L.BLOCK["top"], L.BLOCK["foot"], L.BLOCK["front"]
    zf = zb + (yb - yf) * math.tan(math.radians(L.TILT))
    parts.append(flat([([(-w0, ya, za), (w0, ya, za), (w1, yb, zb), (-w1, yb, zb)], (0, 1, 0)), ([(-w1, yb, zb), (w1, yb, zb), (w1, yf, zf), (-w1, yf, zf)], (0, 0, -1)),
                       ([(-w1, yf, zf), (w1, yf, zf), (w1, yf, zf + 14.0), (-w1, yf, zf + 14.0)], (0, -1, 0))]
                      + [([(way * w0, ya, za), (way * w1, yb, zb), (way * w1, yf, zf), (way * w1, yf, zf + 14.0), (way * w0, 258.0, za)], (way, 0, 0)) for way in (-1, 1)], mat, "side"))
    return parts


def stand(u, z, h=0.0):
    """A point of the front face: across, up, and out of it."""
    (y0, z0), (y1, z1) = L.FACE
    return u, y0 + (y1 - y0) * (z - z0) / (z1 - z0) - h, z


def face(m):
    """The front face: its edge under the top, the ports' sunk panel, and in each port the plug's shell round its pins."""
    mat, x, p, s = m["case"], L.FLAT, L.PORTS, L.SHELL
    (y0, z0), (_, z1) = L.FACE
    parts = [flat([([(-x, 0.0, top_at(0.0)), (x, 0.0, top_at(0.0)), (x, y0, z0), (-x, y0, z0)], (0, -1, 1))], mat, "case")]
    a, b, low, high = p["panel"]
    hole = rect(a, b, low, high)
    parts.append(tint(holed(rect(-x, x, z1, z0), [hole], mat, stand, [[(u, z1), (u, z0)] for u in (-150.0, 0.0, 150.0)]), mat, "front"))
    foot = [(a, low + 1.6), (b, low + 1.6), (b, high), (a, high)]
    rows = [[stand(u, z, h) for u, z in line] for line, h in ((hole, 0.0), (foot, -p["sunk"]))]
    parts.append(tint(wall("sunk", rows, mat, (0, -1, 0.2), closed=True), mat, "joint"))
    ports = [rect(u - p["half"], u + p["half"], *p["z"]) for u in p["x"]]
    sunk = lambda u, z, h=0.0: stand(u, z, h - p["sunk"])  # noqa: E731
    parts.append(tint(holed(foot, ports, mat, sunk), mat, "front"))
    middle = sum(p["z"]) / 2
    for u, port in zip(p["x"], ports):
        parts += well(port, sunk, p["deep"], mat, "gloss", None, tint=tint)
        floor = quads("port", [([sunk(*q, -p["deep"]) for q in port], (0, -1, 0))], mat)
        parts.append(printed(floor, mat, "port", lambda co, u=u: (co.x - u, co.z)))
        rings = [[(u + a, middle + c) for a, c in plugs.d_outline(s["top"] + d, s["bottom"] + d, s["h"] + d, 2.0)] for d in (1.4, 0.0)]
        rows = [[sunk(*q, h - p["deep"]) for q in ring] for ring, h in ((rings[0], 0.0), (rings[0], s["out"]), (rings[1], s["out"]), (rings[1], 0.0))]
        parts.append(tint(smoothed(strip("shell", rows, mat, closed=True), 40.0), mat, "gloss"))
    return parts


def window(mat, name, h):
    """The round window's disc in the front panel, h off it, its middle at the origin."""
    n, r = 24, L.LIGHT["r"]
    turn = Matrix.Rotation(math.atan2(L.FALL, L.HINGE), 4, "X")
    ring = [tuple(turn @ Vector((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), h))) for k in range(n)]
    disc = quads("window", [(ring, (0, 0, 1))], mat)
    return printed(disc, mat, name, lambda co: (co.x, co.y)) if name == "glow" else tint(disc, mat, name)


def power_key(m):
    """POWER ON/OFF, its origin at its foot's middle."""
    mat, (x0, x1, y0, y1), deep = m["case"], L.POWER["key"], L.POWER["deep"]
    part = box("power", (x0 - x1) / 2, (x1 - x0) / 2, (y0 - y1) / 2, (y1 - y0) / 2, 0.0, deep, mat)
    bevel(part, 0.35, segments=1)
    tint(smoothed(part, 30.0), mat, "case")
    return printed(part, mat, "power", lambda co: (co.x, co.y), lambda c, n, kind: n.z > 0.95), Vector(((x0 + x1) / 2, (y0 + y1) / 2, -deep))


# ---- The controller, in its own frame --------------------------------------------------------------------------------------------

TURN = Matrix.Rotation(math.radians(L.PAD_TURN - L.YAW), 4, "Z")
PAD = Matrix.Translation((*L.seen(*L.PAD_AT), 0.0)) @ TURN @ Matrix.Rotation(math.radians(L.LEAN), 4, "X") @ Matrix.Translation((0.0, -L.UNDER[0][0], -L.UNDER[0][1]))


def body(m):
    """Its shell: a section at each step of its length, open along the top; the ends; the seam."""
    mat, s = m["case"], L.PAD
    parts = []
    foot = lambda k: min(s[k][0], L.UNDER[1][0])  # noqa: E731
    for way in (-1, 1):
        rows = [[(way * w, foot(k), L.pad_under(foot(k))) for k, (_, w, *_r) in enumerate(s)], [(way * w, y, z) for y, w, z, _, _ in s], [(way * t, y, z) for y, _, _, t, z in s]]
        parts.append(tint(smoothed(wall("side", rows[:2], mat, (way, 0, 0)), 20.0), mat, "side"))
        parts.append(tint(smoothed(wall("edge", rows[1:], mat, (way, 0, 0.6)), 20.0), mat, "case"))
        line = lambda y, w, up: (way * (w + ON), y, L.pad_under(y) + 0.32 * (L.pad_top(y) - L.pad_under(y)) + up)  # noqa: E731
        parts.append(flat([([line(a[0], a[1], 0.0), line(b[0], b[1], 0.0), line(b[0], b[1], 0.5), line(a[0], a[1], 0.5)], (way, 0, 0)) for a, b in zip(s[:-2], s[1:-1])], mat, "seam"))
    (y0, w0, za, t0, zb), (y1, _, _, t1, zc) = s[0], s[1]
    parts.append(flat([([(-w0, y0, L.UNDER[0][1]), (w0, y0, L.UNDER[0][1]), (w0, y0, za), (t0, y0, zb), (-t0, y0, zb), (-w0, y0, za)], (0, -1, 0))], mat, "side"))
    parts.append(flat([([(-t0, y0, zb), (t0, y0, zb), (t1, y1, zc), (-t1, y1, zc)], (0, -1, 1))], mat, "case"))
    (y2, w2, _, t2, zd), (y3, w3, ze, t3, zf) = s[-2], s[-1]
    yu, zu = L.UNDER[1]
    parts.append(flat([([(-t2, y2, zd), (t2, y2, zd), (t3, y3, zf), (-t3, y3, zf)], (0, 1, 1))], mat, "case"))
    parts.append(flat([([(-w3, yu, zu), (w3, yu, zu), (w3, y3, ze), (t3, y3, zf), (-t3, y3, zf), (-w3, y3, ze)], (0, 1, 0))], mat, "side"))
    parts.append(flat([([(-w0, *L.UNDER[0]), (w0, *L.UNDER[0]), (w2, L.PAD[3][0], L.pad_under(L.PAD[3][0])), (w2, yu, zu), (-w2, yu, zu), (-w2, L.PAD[3][0], L.pad_under(L.PAD[3][0]))], (0, 0, -1))], mat, "gloss"))
    return parts


def keypad(m):
    """The keypad, sunk between its rims, each key in its well; the slots for an overlay's tabs."""
    mat, k = m["case"], L.KEYPAD
    (y0, y1), half, (wx, wy), (kx, ky) = k["y"], k["half"], k["well"], k["key"]
    parts = []
    (_, _, _, t0, _), (yb, _, _, t1, zb), slope = L.PAD[1], L.PAD[2], k["slope"]
    for way in (-1, 1):
        rim = [([(way * half, y0, 0.0), (way * t0, y0, 0.0), (way * t1, yb, zb), (way * (half + slope), yb, zb)], (0, 0, 1)),
               ([(way * half, y0, 0.0), (way * half, y1, 0.0), (way * (half + slope), yb, zb)], (-way, 0, 0.4))]
        parts.append(flat(rim, mat, "case"))
    parts.append(flat([([(-half, y1, 0.0), (half, y1, 0.0), (half + slope, yb, zb), (-half - slope, yb, zb)], (0, -1, 0.5))], mat, "case"))
    places = [(x, y) for y in k["rows"] for x in k["cols"]]
    holes = [rect(x - wx, x + wx, y - wy, y + wy) for x, y in places]
    parts.append(tint(holed(rect(-half, half, y0, y1), holes, mat, level), mat, "case"))
    for n, ((x, y), hole) in enumerate(zip(places, holes)):
        parts += funnel(hole, [([tuple(p) for p in inset(hole, 0.7)], k["deep"], "dark")], mat, level, "gloss")
        cap = box("key", x - kx, x + kx, y - ky, y + ky, -k["deep"], k["top"], mat)
        bevel(cap, 0.45, segments=1)
        tint(smoothed(cap, 30.0), mat, "key")
        parts.append(printed(cap, mat, f"key_{n}", lambda co, x=x, y=y: (co.x - x, co.y - y), lambda c, w, kind: w.z > 0.95))
    (ya, yb, yc), (u, top) = L.THUMB["y"], (L.THUMB["half"], L.pad_top(L.THUMB["y"][0]) + ON)
    parts.append(flat([([(-u, yb, ON), (u, yb, ON), (u, yc, ON), (-u, yc, ON)], (0, 0, 1)), ([(-u, ya, top), (u, ya, top), (u, yb, ON), (-u, yb, ON)], (0, -1, 1))], mat, "gloss"))
    tab = L.TABS
    parts.append(flat([([level(u, v, ON) for u, v in rect(x - tab["half"], x + tab["half"], *tab["y"])], (0, 0, 1)) for x in tab["x"]], mat, "dark"))
    return parts


def on_deck(u, v, h=0.0):
    """A point of the deck round the stick: across, back and off it."""
    (_, _, _, _, za), (yb, _, _, _, zb) = L.PAD[3], L.PAD[5]
    a = math.atan2(za - zb, yb - L.PAD[3][0])
    return u, v + h * math.sin(a), za - (v - L.PAD[3][0]) * math.tan(a) + h * math.cos(a)


def head(m):
    """Behind the keypad: the aluminium strip, the deck, the collar round the stick, and the frame of START, PAUSE and RESET."""
    mat, metal, p, w, b = m["case"], m["metal"], L.PLATE_PAD, L.WELL, L.BUTTONS
    (y0, y1), t, out = p["y"], p["half"], p["out"]
    (_, w0, s0, _, z0), (_, w1, s1, _, z1) = L.PAD[2], L.PAD[3]
    faces = [([(-t, y0, z0 + out), (t, y0, z0 + out), (t, y1, z1 + out), (-t, y1, z1 + out)], (0, 0, 1))]
    faces += [([(way * t, y0, z0 + out), (way * t, y1, z1 + out), (way * (w1 + out), y1, s1), (way * (w0 + out), y0, s0)], (way, 0, 1)) for way in (-1, 1)]
    parts = [printed(quads("strip", faces, metal), metal, "strip", lambda co: (co.x, co.y))]
    parts.append(flat([([(-t, y, z), (t, y, z), (t, y, z + out), (-t, y, z + out)], (0, side, 0)) for y, z, side in ((y0, z0, -1), (y1, z1, 1))], metal, "silver"))
    ring = lambda r: [(r * math.cos(2 * math.pi * k / 32), w["y"] + r * math.sin(2 * math.pi * k / 32)) for k in range(32)]  # noqa: E731
    outer, inner = ring(w["outer"]), ring(w["inner"])
    (ya, yb, yc), (h0, h1) = b["y"], b["half"]
    parts.append(tint(holed(rect(-t, t, y1, ya), [outer], mat, on_deck), mat, "case"))
    parts.append(tint(strip("collar", [[on_deck(*q) for q in outer], [on_deck(*q, w["rise"]) for q in inner]], mat, closed=True), mat, "case"))
    parts += funnel(inner, [(inner, w["rise"] + w["deep"], "gloss")], mat, lambda u, v, h=0.0: on_deck(u, v, h + w["rise"]))
    foot, top = rect(-h0, h0, ya, L.PAD[5][0]), rect(-h1, h1, yb, yc)
    rows = [[on_deck(*q, h) for q in line] for line, h in ((foot, 0.0), (top, b["rise"]))]
    parts.append(tint(wall("frame", rows, mat, (0, 0, 1), closed=True), mat, "case"))
    raised = lambda u, v, h=0.0: on_deck(u, v, h + b["rise"])  # noqa: E731
    (wx, wy) = b["well"]
    holes = [rect(x - wx, x + wx, b["at"] - wy, b["at"] + wy) for x in b["x"]]
    parts.append(tint(holed(top, holes, mat, raised), mat, "case"))
    for hole in holes:
        parts += funnel(hole, [([tuple(q) for q in inset(hole, 0.5)], b["deep"], "gloss")], mat, raised, "gloss")
    return parts


DECK = Matrix.Rotation(-math.atan2(L.PAD[3][4] - L.PAD[5][4], L.PAD[5][0] - L.PAD[3][0]), 4, "X")   # square to the deck


def button(m, k):
    """START, PAUSE or RESET, its origin at its foot's middle, square to the deck; and where it goes."""
    b, mat = L.BUTTONS, m["case"]
    (kx, ky), high = b["key"], b["deep"] - b["top"]
    part = box("button", -kx, kx, -ky, ky, 0.0, high, mat)
    bevel(part, 0.3, segments=1)
    tint(smoothed(part, 30.0), mat, "gloss")
    printed(part, mat, b["names"][k], lambda co: (co.x, co.y), lambda c, n, kind: n.z > 0.95)
    part.data.transform(DECK)
    return part, Vector(on_deck(b["x"][k], b["at"], b["rise"] - b["deep"]))


def fire(m, way, k):
    """A fire button on a side (way 1 its right), upper (k 0) or lower: a chamfered block standing out of it, and where it goes."""
    f, mat = L.FIRE, m["case"]
    (y0, y1), (z0, z1), drop = f["y"], f["z"][k], f["fall"] * (f["y"][1] - f["y"][0])
    line = [(y0, z0), (y1, z0 + drop), (y1, z1 + drop), (y0, z1)]
    small, half = [tuple(p) for p in inset(line, 0.9)], L.PAD[4][1]
    at = Vector((way * half, (y0 + y1) / 2, (z0 + z1 + drop) / 2))
    rings = [[(way * (half + x), y, z) for y, z in shape] for shape, x in ((line, -0.5), (line, f["out"] - 0.9), (small, f["out"]))]
    part = tint(smoothed(solid("fire", rings if way > 0 else [r[::-1] for r in rings], mat), 20.0), mat, "fire")
    part.data.transform(Matrix.Translation(-at))
    return part, at


def stick(m):
    """The stick, its origin in its collar: its rings of rubber, its fluted shaft and its dished end."""
    mat, s = m["case"], L.STICK
    parts = [tint(smoothed(lathe("boot", list(s["boot"]), mat, 28), 50.0), mat, "boot"), tint(smoothed(lathe("shaft", list(s["shaft"]), mat, 28), 34.0), mat, "knob"),
             tint(smoothed(lathe("cap", list(s["cap"]), mat, 12), 20.0), mat, "case"), tint(smoothed(lathe("end", list(s["end"]), mat, 28), 30.0), mat, "gloss")]
    (r0, z0), (r1, z1) = s["shaft"][1], s["shaft"][2]
    for k in range(s["grooves"]):
        turn = Matrix.Rotation(2 * math.pi * (k + 0.5) / s["grooves"], 4, "Z")
        rows = [[turn @ Vector((r0 + (r1 - r0) * t + 0.12, w, z0 + (z1 - z0) * t)) for t in (0.04, 0.97)] for w in (-0.45, 0.45)]
        parts.append(tint(wall("groove", rows, mat, turn.to_3x3() @ Vector((1, 0, 0))), mat, "cable"))
    part = join(parts, "stick")
    part.data.transform(DECK)
    return part, Vector(on_deck(0.0, L.WELL["y"]))


def lead(m):
    """The controller's lead: its relief behind it, the cable, and the plug in the first port, ridged across its top."""
    mat = m["case"]
    tone = lambda name: lambda o: tint(o, mat, name)  # noqa: E731
    ribs = [(3.0, 5.2), (1.4, 5.2), (1.4, 4.0), (3.0, 4.9), (1.4, 4.9), (1.4, 3.8), (3.0, 4.6), (1.4, 4.6), (1.4, 3.6), (4.0, 4.3), (0.0, 3.1)]
    relief, end = plugs.ribbed("relief", -1.0, ribs, None)
    behind, start, out = plugs.place([(tone("cable"), relief)], end, mat, PAD @ Vector((L.LEAD["x"], L.PAD[-1][0] - 2.0, L.LEAD["z"])), PAD.to_3x3() @ Vector((0.0, 1.0, 0.0)))
    square = lambda w, h, r: plugs.rect(w, h, r, 2)  # noqa: E731
    shell = plugs.along("plug", [(-1.4, square(34.0, 10.0, 1.5)), (0.2, square(34.0, 10.0, 1.5)), (0.3, square(38.0, 14.0, 1.8)), (15.0, square(38.0, 14.0, 1.8)),
                                 (31.0, square(22.0, 13.4, 1.8)), (33.0, square(19.5, 13.0, 2.0)), (46.0, square(18.0, 12.4, 2.0)), (47.0, square(14.0, 11.0, 2.0))], None)
    sleeve, end = plugs.ribbed("sleeve", 46.0, [(1.0, 6.6), (18.0, 5.6), (4.0, 4.6), (0.0, 3.1)], None)
    wide = lambda y: 36.0 if y < 15.0 else 36.0 - (y - 15.0)  # noqa: E731
    ridges = [plugs.along("ridge", [(y, [(x, z + 7.0) for x, z in plugs.rect(wide(y), 1.0, 0.3, 1)]) for y in (at, at + 1.3)], None) for at in (4.0, 7.5, 11.0, 14.5, 18.0, 21.5)]
    parts = [(tone("case"), shell), (tone("cable"), sleeve)] + [(tone("side"), r) for r in ridges]
    at = SETTLE @ Vector(stand(L.PORTS["x"][0], sum(L.PORTS["z"]) / 2, 0.4 - L.PORTS["sunk"]))
    plug, tip, ahead = plugs.place(parts, end, mat, at, SETTLE.to_3x3() @ Vector((0.0, -1.0, 0.0)))
    path = [start, start + out * 6.0, *[Vector((*L.seen(x, y), z)) for x, y, z in L.CABLE], tip + ahead * 5.0, tip]
    line, normal, rings = [Vector(p) for p in curve(path, 6)], Vector((0.0, 0.31, 0.95)), []
    for k, p in enumerate(line):
        along = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - along * normal.dot(along)).normalized()
        across = along.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * L.CABLE_R) for a in [2 * math.pi * j / 9 for j in range(9)]])
    cable = tint(smoothed(strip("cable", rings, mat, closed=True), 70.0), mat, "cable")
    return [smoothed(part, 40.0) for part in behind + plug] + [cable]


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge, its foot's middle at its origin, standing square to the slab: toothed down both sides, its label on its front."""
    mat, (w, t, h), (deep, count), (lw, lh, below) = m["case"], L.CART["size"], L.CART["teeth"], L.CART["label"]
    half, pitch, side = w / 2, (h - 12.0) / count, []
    for k in range(count):
        z = 4.0 + k * pitch
        side += [(half, z), (half, z + 0.55 * pitch), (half - deep, z + 0.62 * pitch), (half - deep, z + 0.93 * pitch)]
    side = [(half - deep, 0.0), (half - deep, 3.6)] + side + [(half, h - 5.6), (half - 5.0, h)]
    line = side + [(-x, z) for x, z in reversed(side)]
    scaled = [(x * (half - 2.0) / half, 2.0 + z * (h - 5.0) / h) for x, z in line]
    rings = [[(x, y, z) for x, z in shape] for shape, y in ((scaled, t / 2), (line, t / 2 - 3.0), (line, 3.0 - t / 2), (scaled, -t / 2))]
    shell = tint(smoothed(solid("cartridge", rings, mat), 20.0), mat, "cart")
    z1 = h - below - 4.0
    sheet = quads("label", [([(x, -t / 2 - ON, z) for x, z in rect(-lw / 2, lw / 2, z1 - lh, z1)], (0, -1, 0))], mat)
    printed(sheet, mat, "label", lambda co: (co.x, co.z - z1 + lh))
    part = join([shell, sheet], "cartridge")
    part.data.transform(SETTLE.to_3x3().to_4x4())
    return part, SETTLE @ Vector((0.0, L.CART["y"], -L.CART["sunk"]))


# ---- The light in it -------------------------------------------------------------------------------------------------------------

def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (atari5200_layout.lit) over its shade: all of it into the plastic, less into the rest."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            part = mesh.materials[p.material_index].name.startswith("metal") or tone in GLOW or (tone is None and obj.name == "cartridge")
            for i in p.loop_indices:
                v = L.lit(normals[i])
                v = layer.data[i].color[0] * (0.6 + 0.4 * v if part else v)
                layer.data[i].color = (v, v, v, 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

RISE = 96.0          # how far over its seat the cartridge appears


def along(d, **pose):
    """A pose moved d along the slab's normal."""
    return Pose(x=UP.x * d, y=UP.y * d, z=UP.z * d, **pose)


def tap(f, f0, hold=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def cartridge_at(f):
    """The cartridge's pose: it appears over the slot, drops in, stays while the game is played, rises out and goes."""
    if f < 8 or f >= 226:
        return Pose(scale=HIDDEN)
    if f < 18:
        return along(RISE, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 8, 16)))
    if f < 30:
        return along(RISE * (1 - ease_in(phase(f, 18, 30))))
    if f < 206:
        return Pose()
    return along(RISE * ease_out(phase(f, 206, 218)), scale=max(HIDDEN, 1 - ease_in(phase(f, 214, 226))))


def moved(way, d):
    """A pose moved d the way way points in the controller's frame."""
    v = PAD.to_3x3() @ Vector(way) * d
    return Pose(x=v.x, y=v.y, z=v.z)


def timeline(f):
    t = phase(f, 70, 190)
    k = 13.0 * math.sin(math.pi * t)
    return {"cartridge": cartridge_at(f), "power": along(-1.6 * max(tap(f, 38), tap(f, 198))), "power_light": Pose() if 42 <= f < 202 else Pose(scale=HIDDEN),
            "start": moved(DECK.to_3x3() @ Vector((0.0, 0.0, 1.0)), -0.9 * tap(f, 56)),
            "stick": Pose(pitch=k * math.sin(2 * math.pi * 3.0 * t), roll=k * math.cos(2 * math.pi * 2.0 * t)),
            "fire": moved((-1.0, 0.0, 0.0), 1.8 * max(tap(f, f0) for f0 in (88, 106, 124, 142, 160, 176)))}


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "atari5200_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    slab, still = deck(m) + sides(m) + back(m) + under(m) + face(m), body(m) + keypad(m) + head(m)
    glass, spot = window(m["case"], "window", ON), Vector((L.LIGHT["x"], L.LIGHT["y"], top_at(L.LIGHT["y"])))
    glass.data.transform(Matrix.Translation(spot))
    for part in slab + [glass]:
        part.data.transform(SETTLE)
    fixed = [button(m, 1), button(m, 2), fire(m, -1, 0), fire(m, -1, 1), fire(m, 1, 0)]
    for part, at in fixed:
        part.data.transform(Matrix.Translation(at))
    still += [part for part, _ in fixed]
    for part in still:
        part.data.transform(PAD)
    everything = slab + [glass] + still + lead(m)

    glowing = window(m["case"], "glow", 3 * ON)
    glowing.data.transform(SETTLE.to_3x3().to_4x4())
    key, at = power_key(m)
    key.data.transform(SETTLE.to_3x3().to_4x4())
    parts = {"cartridge": cartridge(m), "power": (key, SETTLE @ at), "power_light": (glowing, SETTLE @ spot)}
    for name, (part, at) in (("start", button(m, 0)), ("stick", stick(m)), ("fire", fire(m, 1, 1))):
        part.data.transform(PAD.to_3x3().to_4x4())
        parts[name] = (part, PAD @ at)
    for part, where in parts.values():
        part.location = where
    bare = ("cartridge", "power_light")
    resting = [spec[0] for name, spec in parts.items() if name not in bare]
    shade(everything + resting, everything + resting, reach=24.0, strength=0.6, rays=56, ground=0.0)
    shade([parts[name][0] for name in bare], [], strength=0.0)
    lit(everything + resting + [parts["cartridge"][0]])
    whole = join(everything, "atari5200")
    finish("atari5200", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "Atari 5200", shaded=True)


if __name__ == "__main__":
    main()
