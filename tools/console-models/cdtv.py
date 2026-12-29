"""The console theme's Commodore CDTV system model (godot/themes/console/models/systems/cdtv.glb): the CDTV, its remote controller in front of it.

Built in Blender from the real one's measurements (cdtv_layout.py: owners' photographs, their cameras solved from the front's own openings). The
plastic front is one face with its openings cut into it, over the groove its small keys sit in; the caddy's mouth is a funnel with a finger's
notch, a felt flap behind it; the steel cover is a plain box, its slots printed, on four turned feet. The remote is one bowed slab, its two ends a
step higher than the keys' panel between them.

The way each face turns to the light (cdi_layout.lit) and the shade in the hollows (relief.shade) are baked into the vertex colours, so black
plastic shows its shape on a dark grid.

A node tree (card.finish()): the root holding the set; the set holding the caddy, the flap, eject, the yellow light, the clock's colon, a step of
the volume, and the remote's four arrows, A, B and the two volume keys.

The `focused` clip (8 s, looping) plays a disc: a caddy (Odyssey, a made-up game) pushes the flap in and goes into the mouth, the yellow light
flickers as it's read, the arrows, A and B are pressed, the volume goes up a step and down again on the remote and on the display; then eject is
pressed and the caddy comes out. The clock stays on, its colon blinking.

Two materials (case, gloss) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/cdtv_print.py <images>
    blender --background --python tools/console-models/cdtv.py -- <images> godot/themes/console/models/systems/cdtv.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdtv_layout as L  # noqa: E402
from amiga import paint, solid, tap  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from cdi_layout import cast, lit  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, wall  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade  # noqa: E402

ROUGHNESS = dict(case=0.85, gloss=0.12)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.06                                                   # how far what lies on a face stands out of it
FRONTWARD, BACKWARD, UP, DOWN = (0, -1, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)
SIDEWAYS = 0.20                                             # what the ends hold beside cdi_layout's light: nearly head on, they'd go into the grid's ground
SHADED = 0.50                                               # the least light on the front's faces that look down: darker, they broke into dashes in the grid
GLOW = {"metal", "ring", "white", "orange"}                 # the tones shaded only in part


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


def upright(co):
    return co.x, co.z


def fronted(obj, mat):
    """The faces take the front's print, each from its own half."""
    printed(obj, mat, "left", upright, lambda c, n, kind: c.x < 0.0)
    return printed(obj, mat, "right", upright, lambda c, n, kind: c.x >= 0.0)


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def moved(obj, matrix):
    obj.data.transform(matrix)
    return obj


# ---- The case --------------------------------------------------------------------------------------------------------------------

def cover(m):
    """The steel cover with its slots and screws, the back, the underside and the feet."""
    mat, h = m["case"], L.HALF
    deep = [L.SEAM, 40.0, 56.0, 76.0, 100.0, 126.0, 156.0, 190.0, 226.0, 262.0, 296.0, L.DEEP - 1.0]
    parts = [tint(wall("top", [[(-h + 1.0, y, L.TOP), (h - 1.0, y, L.TOP)] for y in deep], mat, UP), mat, "cover")]
    for way in (-1, 1):
        edge = [[(way * (h - 1.0), y, L.TOP), (way * h, y, L.TOP - 1.0)] for y in (L.SEAM, L.DEEP - 1.0)]
        parts.append(tint(wall("edge", edge, mat, (way, 0, 1)), mat, "cover"))
        parts.append(tint(wall("side", [[(way * h, y, z) for z in (L.LOW, L.TOP - 1.0)] for y in (L.SEAM, L.DEEP - 1.0)], mat, (way, 0, 0)), mat, "side"))
        for y, z in L.SCREWS:
            for r, out, tone in ((10.5, ON, "gap"), (9.7, 2 * ON, "side"), (5.4, 3 * ON, "screw")):
                ring = [(way * (h + out), y + r * math.cos(2 * math.pi * k / 20), z + r * math.sin(2 * math.pi * k / 20)) for k in range(20)]
                parts.append(flat([(ring, (way, 0, 0))], mat, tone))
        y0, y1, z0, z1 = L.VIEWS["sides"]
        slots = quads("slots", [([(way * (h + ON), y, z) for y, z in rect(y0, y1, z0, z1)], (way, 0, 0))], mat)
        parts.append(printed(slots, mat, "sides", lambda co: (co.y, co.z)))
    ring = lambda y, d: [(x, y, z) for x, z in rect(-h + d, h - d, L.LOW + d, L.TOP - d)]  # noqa: E731
    parts.append(tint(wall("lip", [ring(L.DEEP - 1.0, 0.0), ring(L.DEEP, 1.0)], mat, lambda p: Vector((p.x / h, 0.2, (p.z - 55.0) / 40.0)), closed=True), mat, "cover"))
    parts.append(printed(quads("back", [(ring(L.DEEP, 1.0), BACKWARD)], mat), mat, "back", lambda co: (-co.x, co.z)))
    x0, x1, y0, y1 = L.VIEWS["vents"]
    parts.append(printed(quads("vents", [([(x, y, L.TOP + ON) for x, y in rect(x0, x1, y0, y1)], UP)], mat), mat, "vents", lambda co: (co.x, co.y)))
    parts.append(flat([([(x, y, L.LOW) for x, y in rect(-h, h, L.FOOT["back"], L.DEEP)], DOWN)], mat, "under"))
    r = L.FEET["r"]
    for x in (-L.FEET["x"], L.FEET["x"]):
        for y in L.FEET["y"]:
            foot = lathe("foot", [(0.0, 0.0), (r - 1.0, 0.0), (r, 1.0), (r, L.LOW)], mat, 40)
            parts.append(moved(tint(smoothed(foot, 40.0), mat, "metal"), Matrix.Translation((x, y, 0.0))))
    return parts


# ---- The front --------------------------------------------------------------------------------------------------------------------

def circle(x, z, r, n=20):
    return [(round(x + r * math.cos(2 * math.pi * k / n), 3), round(z + r * math.sin(2 * math.pi * k / n), 3)) for k in range(n)]


def face(m):
    """The front's face with its openings, its top edge and top, its ends, the groove and the part under it."""
    mat, h, top = m["case"], L.HALF, L.TOP - L.EDGE
    e0, e1, _, e3 = L.EJECT
    plan = [(-h, L.FACE), (e0, L.FACE), (e0, e3), (e1, e3), (e1, L.FACE), (h, L.FACE), (h, top), (-h, top)]
    jack = L.JACK
    holes = [rect(*L.POWER), circle(*jack["at"], jack["r"]), rect(*L.MOUTH), rect(*L.WINDOW), rect(*L.CLUSTER)]
    sheet, around = CutSheet(), [inset(hole, -2.0) for hole in holes]        # a line round each, or the shade at its edge runs across the face
    sheet.cut([(line, True) for line in [plan] + holes + around] + [([(0.0, L.FACE), (0.0, top)], False)], lambda u, v: 0.0)
    keep = lambda u, v: inside(plan, u, v) and not any(inside(hole, u, v) for hole in holes)  # noqa: E731
    parts = [fronted(sheet.build("face", keep, mat, lambda u, v, d: (u, -d, v)), mat)]
    stand = lambda u, v, d: (u, -d, v)  # noqa: E731
    parts += well(rect(*L.POWER), stand, 5.0, mat, "gap", "gap", tint=tint) + well(rect(*L.CLUSTER), stand, 3.0, mat, "gap", "gap", tint=tint)
    parts += well(rect(*L.WINDOW), stand, 0.7, mat, "gap", None, tint=tint)
    parts += well([(e0, L.FACE), (e1, L.FACE), (e1, e3), (e0, e3)], stand, 6.0, mat, "gap", "gap", tint=tint)
    x0, x1, z0, z1 = L.WINDOW
    glass = [([(x, 0.7, z) for x, z in rect(a, b, z0, z1)], FRONTWARD) for a, b in ((x0, 0.0), (0.0, x1))]
    parts.append(fronted(quads("glass", glass, m["gloss"]), m["gloss"]))

    halves = lambda y, z: [(x, y, z) for x in (-h, 0.0, h)]  # noqa: E731
    e = L.EDGE
    parts.append(fronted(smoothed(wall("edge", [halves(0.0, top), halves(0.3 * e, L.TOP - 0.3 * e), halves(e, L.TOP)], mat, (0, -1, 1)), 60.0), mat))
    parts.append(tint(wall("shelf", [halves(y, L.TOP) for y in (e, 9.0, 18.0, L.SEAM)], mat, UP), mat, "front"))
    foot, (g0, g1), deep = L.FOOT, L.GROOVE["z"], L.GROOVE["deep"]
    parts.append(tint(wall("groove", [halves(0.0, g1), halves(deep, g1), halves(deep, g0)], mat, FRONTWARD), mat, "groove"))
    parts.append(tint(wall("ledge", [halves(deep, g0), halves(foot["y"], g0)], mat, UP), mat, "front"))
    lower = wall("foot", [halves(foot["y"], g0), halves(foot["y"], foot["z"]), halves(foot["back"], L.LOW)], mat, FRONTWARD)
    parts.append(fronted(smoothed(lower, 30.0), mat))
    for way in (-1, 1):
        end = [(0.0, L.FACE), (0.0, top), (0.3 * e, L.TOP - 0.3 * e), (e, L.TOP), (L.SEAM, L.TOP), (L.SEAM, L.LOW), (foot["back"], L.LOW), (foot["y"], foot["z"]), (foot["y"], g0),
               (deep, g0), (deep, L.FACE)]
        plate = CutSheet()
        plate.cut([(end, True)], lambda u, v: 0.0)
        parts.append(tint(plate.build("end", lambda u, v: inside(end, u, v), mat, lambda u, v, d, way=way: (way * h, u, v), flip=way < 0), mat, "side"))
    return parts


def mouth(m):
    """The funnel the caddy goes into, a finger's notch cut in its lower slope and a slighter one in its upper, and the dark behind it."""
    mat, (x0, x1, z0, z1), s = m["case"], L.MOUTH, L.SLOT
    (a0, a1), (b0, b1), y, (n0, n1, low) = s["x"], s["z"], s["y"], s["notch"]
    meet = y * (low - z0) / (b0 - z0)                       # how far in the notch's floor leaves the slope
    high = b1 + 2.7
    over = y * (z1 - high) / (z1 - b1)
    slope = quads("slope", [([(x0, 0, z0), (n0, 0, z0), (n0, y, b0), (a0, y, b0)], UP), ([(n0, 0, z0), (n1, 0, z0), (n1, meet, low), (n0, meet, low)], UP),
                            ([(n1, 0, z0), (x1, 0, z0), (a1, y, b0), (n1, y, b0)], UP)], mat)
    parts = [tint(slope, mat, "slope")]
    parts.append(flat([([(n0, meet, low), (n1, meet, low), (n1, s["flap"], low), (n0, s["flap"], low)], UP), ([(n0, meet, low), (n0, y, low), (n0, y, b0)], (1, 0, 0)),
                       ([(n1, meet, low), (n1, y, low), (n1, y, b0)], (-1, 0, 0))], mat, "front"))
    parts.append(flat([([(n0, over, high), (n1, over, high), (n1, s["flap"], high), (n0, s["flap"], high)], DOWN), ([(n0, over, high), (n0, y, high), (n0, y, b1)], (1, 0, 0)),
                       ([(n1, over, high), (n1, y, high), (n1, y, b1)], (-1, 0, 0))], mat, "inside"))
    parts.append(flat([([(x0, 0, z1), (n0, 0, z1), (n0, y, b1), (a0, y, b1)], DOWN), ([(n0, 0, z1), (n1, 0, z1), (n1, over, high), (n0, over, high)], DOWN),
                       ([(n1, 0, z1), (x1, 0, z1), (a1, y, b1), (n1, y, b1)], DOWN)], mat, "key"))
    parts.append(flat([([(x0, 0, z0), (x0, 0, z1), (a0, y, b1), (a0, y, b0)], (1, 0, 0)), ([(x1, 0, z0), (x1, 0, z1), (a1, y, b1), (a1, y, b0)], (-1, 0, 0))], mat, "front"))
    c0, c1, d0, d1, back = a0 - 1.5, a1 + 1.5, low - 1.0, high + 1.0, s["deep"]
    parts.append(flat([([(c0, y, d0), (c0, back, d0), (c0, back, d1), (c0, y, d1)], (1, 0, 0)), ([(c1, y, d0), (c1, back, d0), (c1, back, d1), (c1, y, d1)], (-1, 0, 0)),
                       ([(c0, y, d0), (c1, y, d0), (c1, back, d0), (c0, back, d0)], UP), ([(c0, y, d1), (c1, y, d1), (c1, back, d1), (c0, back, d1)], DOWN),
                       ([(c0, back, d0), (c1, back, d0), (c1, back, d1), (c0, back, d1)], FRONTWARD)], mat, "inside"))
    return parts


def block(name, box_, out, mat, deep=4.0, print_=True, tone=None, soft_=0.45):
    """A key standing out of its opening, taking the front's print or a tone."""
    x0, x1, z0, z1 = box_
    part = box(name, x0, x1, -out, deep, z0, z1, mat)
    bevel(part, soft_, segments=1, angle=40)
    return fronted(part, mat) if print_ else tint(part, mat, tone)


def keys(m):
    """What stands in the openings: POWER, the keys at the right and what parts them, the groove's four, the jack."""
    mat, out, g = m["case"], L.KEY_OUT, 0.7
    x0, x1, z0, z1 = L.POWER
    power = tint(box("power", x0 + g, x1 - g, -out["power"], 4.5, z0 + g, z1 - g, mat), mat, "dark_key")
    bevel(power, 1.0, segments=2, angle=40)
    parts = [smoothed(power, 50.0), block("play", L.PLAY, out["play"], mat), block("stop", L.STOP, out["play"], mat), block("between", L.BETWEEN, 0.0, mat), block("post", L.POST, 0.0, mat),
             block("volume", L.VOLUME, out["volume"], mat)]
    (low, high), deep = L.GROOVE["z"], L.GROOVE["deep"]
    for name, (a, b) in L.SMALL.items():
        parts.append(block(name, (a, b, low + 0.5, high - 0.7), -0.7, mat, deep, False, "key" if name in ("rew", "ff") else "dark_key", 0.3))
    (x, z), r, hole = L.JACK["at"], L.JACK["r"], L.JACK["hole"]
    ring = lathe("jack", [(r, -1.0), (r, 0.8), (r - 0.5, 1.2), (hole + 0.4, 1.2), (hole, 0.7), (hole, -3.0)], m["gloss"], 20)
    plug = lathe("hole", [(hole, -3.0), (0.0, -3.0)], mat, 20)
    stand = Matrix.Translation((x, 0.0, z)) @ Matrix.Rotation(math.radians(90), 4, "X")
    return parts + [moved(tint(smoothed(ring, 40.0), m["gloss"], "ring"), stand), moved(tint(plug, mat, "hole"), stand)]


# ---- What moves in the CDTV ------------------------------------------------------------------------------------------------------

def patch(m, name, y):
    """A piece of the window or the panel with something lit in it: its middle at its origin, and where it goes."""
    x0, x1, z0, z1 = L.VIEWS[name]
    at = Vector(((x0 + x1) / 2, y - ON, (z0 + z1) / 2))
    part = printed(quads(name, [([(x, y - ON, z) for x, z in rect(x0, x1, z0, z1)], FRONTWARD)], m["gloss"]), m["gloss"], name, upright)
    return moved(part, Matrix.Translation(-at)), at


def flap(m):
    """The felt flap behind the mouth, its origin at its top edge."""
    (x0, x1), (_, z1), low, y = L.SLOT["x"], L.SLOT["z"], L.SLOT["notch"][2], L.SLOT["flap"]
    part = tint(box("flap", x0 + 0.4 - (x0 + x1) / 2, x1 - 0.4 - (x0 + x1) / 2, 0.0, 0.8, low + 0.2 - z1, 0.0, m["case"]), m["case"], "felt")
    return part, Vector(((x0 + x1) / 2, y, z1))


def eject(m):
    x0, x1, z0, z1 = L.EJECT
    at = Vector(((x0 + x1) / 2, 0.0, (z0 + z1) / 2))
    part = block("eject", (x0 + 2.4, x1 - 1.4, z0 + 0.8, z1 - 0.7), L.KEY_OUT["eject"], m["case"], 4.0, False, "dark_key")
    return moved(part, Matrix.Translation(-at)), at


def caddy(m):
    """The caddy, its end nearest the player at its origin, the tab under that end's middle; and where it is when it's in."""
    mat, (w, long, t), (tab, drop) = m["gloss"], L.CADDY["size"], L.CADDY["tab"]
    r, h = 4.0, t / 2
    plan = soft(-w / 2, w / 2, 0.0, long, r, 4)
    shell = solid("caddy", [[(x, y, z) for x, y in (inset(plan, d) if d else plan)] for z, d in ((-h, 0.8), (-h + 0.8, 0.0), (h - 0.8, 0.0), (h, 0.8))], mat)
    tint(smoothed(shell, 40.0), mat, "caddy")
    printed(shell, mat, "caddy", lambda co: (co.x, co.y), lambda c, n, kind: n.z > 0.9)
    lip = tint(box("tab", -tab / 2, tab / 2, 0.0, 6.0, -h - drop, -h + 0.5, mat), mat, "caddy")
    slits = [flat([([(x, -ON, z) for x, z in rect(a - 0.5, a + 0.5, -h + 0.6, h - 0.6)], FRONTWARD)], mat, "gap") for a in (-46.0, 46.0)]
    (x0, x1) = L.SLOT["x"]
    return join([shell, lip] + slits, "caddy"), Vector(((x0 + x1) / 2, L.CADDY["end"], L.CADDY["z"]))


# ---- The remote --------------------------------------------------------------------------------------------------------------------

def stand():
    return Matrix.Translation((*L.REMOTE_AT, 0.0)) @ Matrix.Rotation(math.radians(L.REMOTE_TURN), 4, "Z")


def remote_top(x):
    """The face's height: the keys' panel, and its ends a step higher."""
    a, b = L.STEP
    return L.REMOTE_TOP + (L.REMOTE_END - L.REMOTE_TOP) * min(1.0, max(0.0, (abs(x) - a) / (b - a)))


def remote_shell(m):
    """The slab: its bowed wall in two mouldings, and its face, its corners rounded over."""
    mat, plan = m["case"], L.mirrored(L.OUTLINE)
    steps, ring = (-L.STEP[1], -L.STEP[0], L.STEP[0], L.STEP[1]), []
    for p, q in zip(plan, plan[1:] + plan[:1]):             # the panel's steps cross the outline: a corner each there
        ring.append(p)
        cuts = sorted((x - p[0]) / (q[0] - p[0]) for x in steps if min(p[0], q[0]) + 0.01 < x < max(p[0], q[0]) - 0.01)
        ring += [(round(p[0] + (q[0] - p[0]) * t, 3), round(p[1] + (q[1] - p[1]) * t, 3)) for t in cuts]
    levels = [(0.0, 1.6), (1.2, 0.4), (6.4, 0.0), (6.6, 0.7), (7.2, 0.7), (7.4, 0.0), (None, 0.2, -1.9), (None, 0.8, -0.6), (None, 2.0, 0.0)]
    rows = []
    for z, d, *under in levels:
        line = inset(ring, d) if d else ring
        rows.append([(x, y, remote_top(ring[k][0]) + under[0] if z is None else z) for k, (x, y) in enumerate(line)])
    out = lambda p: Vector((p.x * 0.35, p.y, 2.0 if p.z > 15.0 else -2.0 if p.z < 1.0 else 0.0))  # noqa: E731
    sides = tint(smoothed(wall("sides", rows, mat, out, closed=True), 50.0), mat, "remote")
    edge = [tuple(round(c, 3) for c in p[:2]) for p in rows[-1]]
    sheet = CutSheet()
    lines = [(edge, True)]
    for x in steps:
        ys = [p[1] for p in edge if abs(p[0] - x) < 1.4]
        lines.append(([(x, min(ys)), (x, max(ys))], False))
    sheet.cut(lines, lambda u, v: remote_top(u))
    top = sheet.build("top", lambda u, v: inside(edge, u, v), mat)
    parts = [sides, printed(top, mat, "remote", lambda co: (co.x, co.y))]
    base = CutSheet()
    foot = [tuple(round(c, 3) for c in p[:2]) for p in rows[0]]
    base.cut([(foot, True)], lambda u, v: 0.0)
    parts.append(tint(base.build("base", lambda u, v: inside(foot, u, v), mat, flip=True), mat, "under"))
    x0, x1, y0, y1 = L.SENDER
    eye = box("sender", x0, x1, y0, y1, 7.6, L.REMOTE_TOP + 0.5, m["gloss"])
    bevel(eye, 0.8, segments=2, angle=40)
    return parts + [tint(smoothed(eye, 50.0), m["gloss"], "sender")]


def remote_key(m, name):
    """A key of the panel, its middle at its origin; the mark on it."""
    x, y, w = L.KEYS[name]
    mat, d, high = m["case"], L.KEY["deep"], L.KEY["high"]
    part = box("key", -w / 2, w / 2, -d / 2, d / 2, -1.0, high, mat)
    bevel(part, 0.6, segments=1, angle=40)
    tint(part, mat, "orange" if name == "POWER" else "remote_key")
    arrow = lambda cx, s, way: [(cx - s * way, 0.75), (cx - s * way, -0.75), (cx + s * way, 0.0)]  # noqa: E731
    marks = {"REW": [arrow(-1.0, 0.9, -1), arrow(0.9, 0.9, -1)], "FF": [arrow(-0.9, 0.9, 1), arrow(1.0, 0.9, 1)], "STOP": [rect(-0.9, 0.9, -0.9, 0.9)],
             "PLAY/PAUSE": [arrow(-2.6, 1.4, 1), rect(2.0, 2.7, -0.9, 0.9), rect(3.2, 3.9, -0.9, 0.9)], "up": [[(-0.9, -0.7), (0.9, -0.7), (0.0, 0.8)]], "down": [[(-0.9, 0.7), (0.0, -0.8), (0.9, 0.7)]]}
    white = [tint(quads("mark", [([(u, v, high + ON) for u, v in points], UP)], mat), mat, "white") for points in marks.get(name, [])]
    return join([part] + white, name), Vector((x, y, L.REMOTE_TOP))


def arrow_key(m, turn):
    """One of the four keys of the pad: square outside, a point towards the middle; its mark moulded in it. Its origin is the pad's middle."""
    mat, p = m["case"], L.PAD
    r, e, tip, high = p["reach"], p["width"] / 2, p["tip"], p["high"]
    plan = [(r, -e), (r, e), (tip + e, e), (tip, 0.0), (tip + e, -e)]
    part = solid("arrow", [[(x, y, z) for x, y in plan] for z in (-1.0, high)], mat)
    bevel(part, 0.7, segments=2, angle=40)
    tint(smoothed(part, 40.0), mat, "button")
    mark = tint(quads("mark", [([(r - 5.0, -1.9, high + ON), (r - 1.8, 0.0, high + ON), (r - 5.0, 1.9, high + ON)], UP)], mat), mat, "remote")
    return moved(join([part, mark], "arrow"), Matrix.Rotation(math.radians(turn), 4, "Z")), Vector((*p["at"], L.REMOTE_END))


def button(m, name):
    r, high = L.BUTTONS["r"], L.BUTTONS["high"]
    part = lathe(name, [(r, -1.0), (r, high - 1.0), (r - 0.4, high - 0.3), (r - 1.2, high), (0.0, high + 0.15)], m["case"], 28)
    return tint(smoothed(part, 45.0), m["case"], "button"), Vector((*L.BUTTONS[name], L.REMOTE_END))


def remote(m):
    """The remote where it lies: what stands still, and what moves with where it goes."""
    mat, frame, moving = m["case"], stand(), {}
    still = remote_shell(m)
    for name in ("a", "b"):
        ring = quads("ring", [([(L.BUTTONS[name][0] + x, L.BUTTONS[name][1] + y, L.REMOTE_END + ON) for x, y in circle(0.0, 0.0, L.BUTTONS["ring"], 24)], UP)], mat)
        still.append(tint(ring, mat, "gap"))
        moving[name] = button(m, name)
    for name, turn in dict(right=0, up_arrow=90, left=180, down_arrow=270).items():
        moving[name] = arrow_key(m, turn)
    for name in L.KEYS:
        part, at = remote_key(m, name)
        if name in ("up", "down"):
            moving["louder_key" if name == "up" else "quieter_key"] = (part, at)
        else:
            still.append(moved(part, Matrix.Translation(at)))
    for part in still:
        moved(part, frame)
    return still, {name: (moved(part, frame.to_3x3().to_4x4()), frame @ at) for name, (part, at) in moving.items()}


# ---- The light in it ---------------------------------------------------------------------------------------------------------------

def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def bake(objects):
    """The way each part faces (cdi_layout.lit) over its shade, the cover's top fading to its back, the launcher's lights' own colours taken out."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        gloss = [mat.name.startswith("gloss") for mat in mesh.materials]
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            part = gloss[p.material_index] or tone in GLOW
            least = SHADED if p.normal.z < -0.4 and tone in (None, "key") else 0.0
            roof = obj.name == "cdtv" and p.normal.z > 0.9 and p.center.z > L.TOP - 0.2 and p.center.y > L.SEAM
            for i in p.loop_indices:
                v = lit(normals[i]) + SIDEWAYS * abs(normals[i][0]) ** 4
                v = layer.data[i].color[0] * (0.62 + 0.38 * v if part else max(least, v))
                v *= L.sheen(mesh.vertices[mesh.loops[i].vertex_index].co.y) if roof else 1.0
                layer.data[i].color = (*(min(1.0, v * k) for k in cast(normals[i])), 1.0)


# ---- The focused clip --------------------------------------------------------------------------------------------------------------

IN, OUT = (30, 46), (190, 206)                              # the caddy's way in, and out
PRESSES = dict(eject=(186,), a=(84, 104, 150), b=(94, 158), up_arrow=(74, 114), right=(80, 120), down_arrow=(142,), left=(136,), louder_key=(126,), quieter_key=(168,))


def drawn(f):
    """How far out of the mouth the caddy is, 0 to 1."""
    return 1 - smooth(phase(f, *IN)) if f < OUT[0] else smooth(phase(f, *OUT))


def caddy_at(f):
    """The caddy's pose: it appears before the mouth, goes in, waits, comes out, lifts and goes."""
    out, up = L.CADDY["travel"], 26.0
    if f < IN[0]:
        return Pose(y=-out, z=up * (1 - ease_in(phase(f, 22, IN[0]))), scale=max(HIDDEN, back_out(phase(f, 14, 21))) if f > 14 else HIDDEN)
    if f < OUT[1]:
        return Pose(y=-out * drawn(f))
    return Pose(y=-out, z=up * ease_out(phase(f, 210, 220)), scale=max(HIDDEN, 1 - ease_in(phase(f, 218, 226))))


def timeline(f):
    pressed = {name: max(tap(f, f0) for f0 in frames) for name, frames in PRESSES.items()}
    shown = dict(colon=f % 30 < 15, louder=128 <= f < 170, read=48 <= f < 182 and (f < 72 or 98 <= f < 112 or 144 <= f < 156) and f // 4 % 3 != 2)
    poses = {name: Pose() if on else Pose(scale=HIDDEN) for name, on in shown.items()}
    poses["caddy"] = caddy_at(f)
    poses["flap"] = Pose(pitch=88.0 * smooth(phase(1 - drawn(f), 0.10, 0.20)))
    poses["eject"] = Pose(y=1.6 * pressed.pop("eject"))
    poses |= {name: Pose(z=-1.4 * d) for name, d in pressed.items()}
    return poses


# ---- Main --------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    sheet = bpy.data.images.load(os.path.join(images, "cdtv_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, {n: sheet for n in ROUGHNESS})

    still, pressed = remote(m)
    everything = cover(m) + face(m) + mouth(m) + keys(m) + still
    parts = {"caddy": caddy(m), "flap": flap(m), "eject": eject(m), "colon": patch(m, "colon", 0.7), "louder": patch(m, "louder", 0.7), "read": patch(m, "read", 0.0), **pressed}
    for part, at in parts.values():
        part.location = at
    bare = ("caddy", "colon", "louder", "read")
    resting = [part for name, (part, _) in parts.items() if name not in bare]
    shade(everything + resting, everything + resting, reach=24.0, strength=0.6, rays=48, ground=0.0)
    shade([parts[name][0] for name in bare], [], strength=0.0)
    whole = join(everything, "cdtv")
    bake([whole] + [part for part, _ in parts.values()])
    finish("cdtv", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "CDTV", shaded=True)


if __name__ == "__main__":
    main()
