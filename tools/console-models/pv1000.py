"""The console theme's PV-1000 system model (godot/themes/console/models/systems/pv1000.glb): Casio's PV-1000 and its TJ-1 joystick, plugged in.

Built in Blender from the real machine's measurements (pv1000_layout.py, which says where they come from). The console is a skin of outlines up its
sides and round its top edges (shell), its flat top, and the deck with the cove that falls from it all round, one profile swept along the deck's edge
(deck). The walls with something let into them are flat sheets set in the skin: the sockets' recess in the front, the power switch's in the right end,
the channel switch's in the left, the aerial's notch and the mains socket in the back. The slot has its ledge, its walls and a flap that swings down.
The joystick's base is its side's profile swept round the end and along both sides; its stick is an oval grip, ribbed on the side towards the buttons,
its top slanting, turning into the round dome at its foot. The grooves are printed (pv1000_print.py says why).

A node tree (card.finish()): the root holding the set; the set holding the game pack (over the slot, shrunk to nothing at rest), the slot's flap, the
power switch's rocker, the lamp, START, ATTACK-B's bar and the stick with the red button, ATTACK-A, on it.

The `focused` clip (8 s, looping): the game pack (a made-up game) appears over the slot, turns once and drops in, pushing the flap down; the rocker
goes over and the lamp lights; START, then the stick is played with its button and the bar; the rocker goes back, and the pack rises out and goes.

Two materials and one texture. Run from the repo root:

    python tools/console-models/pv1000_print.py artifacts/made-up-games artifacts/pv1000
    blender -b --factory-startup --python tools/console-models/pv1000.py -- artifacts/pv1000 godot/themes/console/models/systems/pv1000.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plugs  # noqa: E402
import pv1000_layout as L  # noqa: E402
from amiga import paint, solid, tap  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, wall  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.55, rubber=0.7)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
JOY = Matrix.Translation((*L.seen(*L.JOY_AT), 0.0)) @ Matrix.Rotation(math.radians(L.JOY_TURN), 4, "Z")
DECK_R, DECK_Y = L.DECK["r"], L.DECK["y"]


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def printed(obj, mat, name, place=lambda co: (co.x, co.y), faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def sheet(outline, holes, mat, height=lambda x, y: 0.0, lines=(), step=0.0, place=lambda x, y, z: (x, y, z)):
    """A sheet over an outline with holes in it, height(x, y) high, place standing it. lines: more edges; step: how far apart to put points between."""
    piece = CutSheet()
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    piece.cut([(outline, True)] + [(h, True) for h in holes] + [(line, False) for line in lines], height)
    if step:
        piece.fill(keep, height, step)
    return piece.build("sheet", keep, mat, place)


# ---- The console -----------------------------------------------------------------------------------------------------------------

WINGS = [L.HALF - L.ROUND["side"] - 6.0, DECK_R + L.COVE[-1][0]]                # the back's corners in the top's edge: the slab's, then the cove's
BACK_X = [WINGS[0], *(DECK_R + d for d, _ in reversed(L.COVE))]
BACK_X += [-x for x in reversed(BACK_X)]
SIDE_Y = (60.0, 78.0, 140.0, 165.0)
FRONT_X = (-44.0, 44.0)
LOW = [z for z, _ in L.SIDE[:4]]                             # the heights the walls bend at, up to the seam
TURNS = (0.0, 30.0, 60.0, 90.0)                              # round the top edges
UNDER = 0.8                                                  # the walls' last line is that far under the round, so its shading stays above it
EDGE_Y = L.between(L.BACK, L.LEVEL) - L.ROUND["back"]        # where the back's round starts on the top


def outline(z, turn=None, under=0.0):
    """The console's outline, anticlockwise from the front's left: at a height, or that far round the top edges (degrees), each point at its
    height, or under it."""
    lift, into = (1.0, 0.0) if turn is None else (1 - math.sin(math.radians(turn)), 1 - math.cos(math.radians(turn)))
    r, high = L.ROUND, L.LEVEL if turn is not None else z
    half, front, back = (L.between(line, high) for line in (L.SIDE, L.FRONT, L.BACK))
    half, front, back = half - r["side"] * into, front + r["front"] * into, back - r["back"] * into
    out = []

    def add(x, y, drop):
        out.append((x, y, z if turn is None else L.height(x, max(y, 0.0)) - drop * lift - under))

    def corner(cx, cy, a0, one, two):
        for k in range(4):
            a = math.radians(a0 + 30 * k)
            add(cx + L.CORNER * math.cos(a), cy + L.CORNER * math.sin(a), one + (two - one) * k / 3)
    for x in FRONT_X:
        add(x, front, r["front"])
    corner(half - L.CORNER, front + L.CORNER, -90, r["front"], r["side"])
    for y in SIDE_Y:
        add(half, y, r["side"])
    corner(half - L.CORNER, back - L.CORNER, 0, r["side"], r["back"])
    for x in BACK_X:
        add(x, back, r["back"])
    corner(L.CORNER - half, back - L.CORNER, 90, r["back"], r["side"])
    for y in reversed(SIDE_Y):
        add(-half, y, r["side"])
    corner(L.CORNER - half, front + L.CORNER, 180, r["side"], r["front"])
    return out


def shell(m):
    """The walls and the rounded top edges, without the four stretches let() fills, and the underside."""
    case = m["case"]
    rows = [outline(z) for z in LOW] + [outline(0.0, 0.0, UNDER)] + [outline(0.0, turn) for turn in TURNS]
    place, count, flat_ = rows[0], len(rows[0]), len(LOW)

    def keep(row, k):
        (x0, y0, _), (x1, y1, _) = place[k], place[(k + 1) % count]
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        along_front, along_side = y < 10.0 and abs(x) < 44.0, abs(x) > 120.0 and 78.0 < y < 140.0
        along_back = y > 180.0 and abs(x) < WINGS[0]
        return row >= flat_ or not (along_front or along_side or along_back)
    skin = strip("shell", rows, case, closed=True, keep=keep)
    printed(skin, case, "wall", lambda co: (2.0, co.z))
    printed(skin, case, "side", lambda co: (co.y, co.z), lambda c, n, kind: abs(c.x) > 125.0 and abs(n.x) > 0.5)
    printed(skin, case, "top", faces=lambda c, n, kind: n.z > 0.72)
    under = tint(quads("under", [([(x, y, 0.0) for x, y, _ in place], (0, 0, -1))], case), case, "under")
    return [skin, under]


def let(m, plan, line, stand, holes):
    """A stretch of wall with holes in it, filling the shell's gap. plan: its outline, (along, up); stand(u, z, deep) places a point; holes: each
    (outline, how deep, its walls' tone, its floor's)."""
    case = m["case"]
    lines = [[(min(p[0] for p in plan), z), (max(p[0] for p in plan), z)] for z in LOW[1:]]
    parts = [sheet(plan, [h[0] for h in holes], case, lines=lines, place=lambda u, z, h: stand(u, z, 0.0))]
    printed(parts[0], case, *line)
    for hole, deep, walls, floor in holes:
        parts += well(hole, lambda u, v, h: stand(u, v, -h), deep, case, walls, None, tint=tint)
        parts.append(tint(floored(hole, case, lambda u, v, h, deep=deep: stand(u, v, deep)), case, floor))
    return parts


def floored(plan, mat, place, d=1.6):
    """A hollow's floor, with a line a little inside its edge, so that the shade baked at its walls' feet stays there."""
    line = inset(plan, d)
    return sheet(plan, [], mat, lines=[line + line[:1]], place=place)


def circle(cx, cy, r, n=20):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def walls(m):
    """The front, the ends and the back, with what is let into them."""
    case = m["case"]
    high = L.LEVEL - L.ROUND["front"] - UNDER
    s = L.SOCKETS
    upright = lambda co: (2.0, co.z)  # noqa: E731
    sockets = soft(*s["x"], *s["z"], s["r"])
    front = let(m, rect(*FRONT_X, 0.0, high), ("wall", upright), lambda u, z, deep: (u, L.between(L.FRONT, z) + deep, z), [(sockets, s["deep"], "inside", "inside")])
    printed(front[2], case, "front", lambda co: (co.x, co.z), lambda c, n, kind: n.y < -0.9 and c.y > 2.0)
    high = L.LEVEL - L.ROUND["side"] - UNDER
    w = L.SWITCH
    oval = soft(*w["y"], *w["z"], w["r"], 6)
    ends = ("side", lambda co: (co.y, co.z))
    right = let(m, rect(SIDE_Y[1], SIDE_Y[2], 0.0, high), ends, lambda u, z, deep: (L.between(L.SIDE, z) - deep, u, z), [(oval, w["deep"], "inside", "inside")])
    c = L.CHANNEL
    left = let(m, rect(-SIDE_Y[2], -SIDE_Y[1], 0.0, high), ends, lambda u, z, deep: (deep - L.between(L.SIDE, z), -u, z),
               [(rect(-c["y"][1], -c["y"][0], *c["z"]), c["deep"], "inside", "dark")])
    edge = [(-x, L.height(x, DECK_Y + 40.0) - L.ROUND["back"] - UNDER) for x in BACK_X]         # the back's top, from its left as it's looked at
    a = L.AERIAL
    plan = [(-WINGS[0], 0.0), (-a["x"][1], 0.0), (-a["x"][1], a["high"]), (-a["x"][0], a["high"]), (-a["x"][0], 0.0), (WINGS[0], 0.0)] + edge[::-1]
    stand = lambda u, z, deep: (-u, L.between(L.BACK, z) - deep, z)  # noqa: E731
    back = let(m, plan, ("wall", upright), stand, [(circle(-L.MAINS["at"][0], L.MAINS["at"][1], L.MAINS["r"]), 8.0, "dark", "dark")])
    block = box("housing", L.HALF - w["deep"] - 1.5, L.HALF - 0.6, *w["block"], case)
    bevel(block, 0.5, segments=1)
    return [*front, *right, *left, *back, *aerial(m), tint(block, case, "housing")]


def aerial(m):
    """The notch in the back for the aerial lead, open below, and the socket in it."""
    case, a, upright = m["case"], L.AERIAL, lambda co: (2.0, co.z)
    (x0, x1), deep = a["x"], L.BACK[-1][1] - a["deep"]
    notch = [([(x0 + 3.0, deep, 0.0), (x1 - 8.0, deep, 0.0), (x1 - 8.0, deep, a["high"]), (x0 + 3.0, deep, a["high"])], (0, 1, 0))]
    for x, inner in ((x0, x0 + 3.0), (x1, x1 - 8.0)):
        for (z0, y0), (z1, y1) in zip(L.BACK[:4], [*L.BACK[1:4], (a["high"], L.between(L.BACK, a["high"]))]):
            notch.append(([(x, y0, z0), (x, y1, z1), (inner, deep, z1), (inner, deep, z0)], (1 if x == x0 else -1, 0.2, 0)))
    notch.append(([(x0, L.between(L.BACK, a["high"]), a["high"]), (x1, L.between(L.BACK, a["high"]), a["high"]), (x1 - 8.0, deep, a["high"]), (x0 + 3.0, deep, a["high"])], (0, 0, -1)))
    notch = printed(quads("notch", notch, case), case, "wall", upright)
    jack = lathe("jack", [(a["r"], 0.0), (a["r"], 0.3), (5.6, 0.3), (5.6, 0.1), (4.2, 0.1), (4.2, 3.4), (3.5, 3.6), (3.5, 0.2), (0.0, 0.2)], case, 20)
    jack.data.transform(Matrix.Translation((a["at"][0], deep, a["at"][1])) @ Matrix.Rotation(math.radians(-90), 4, "X"))
    tint(jack, case, "metal")
    reach = lambda c: math.hypot(c.x - a["at"][0], c.z - a["at"][1])  # noqa: E731
    paint(jack, case, ATLAS.swatch("dark"), lambda c, n, kind: reach(c) < 3.4 or 4.3 < reach(c) < 5.6)
    paint(jack, case, ATLAS.swatch("case"), lambda c, n, kind: reach(c) > 5.6)
    return [notch, jack]


def path(d, ys=()):
    """The deck's edge moved out by d, from its right end at the back, round the front, to its left end: ys are extra places along its straight sides."""
    r, sides = DECK_R + d, [EDGE_Y, *ys, DECK_Y]
    arc = [(r * math.cos(math.radians(a)), DECK_Y + r * math.sin(math.radians(a))) for a in [-180.0 * k / 44 for k in range(1, 44)]]
    return [(r, y) for y in sides] + arc + [(-r, y) for y in reversed(sides)]


def deck(m):
    """The cove, the flat of the slab round it, the deck's top, and the slot."""
    case, s = m["case"], L.SLOT
    cove = wall("cove", [[(x, y, z) for x, y in path(d, (155.0,))] for d, z in L.COVE], case, (0.0, 0.0, 1.0))
    rim = outline(0.0, 90.0)
    near = [(x, y) for x, y, _ in rim if not (y > 180.0 and abs(x) < WINGS[0] - 0.01)]
    cut = next(k for k, (x, y) in enumerate(near) if y > 180.0 and abs(x - WINGS[0]) < 0.01) + 1
    flat_ = sheet(near[:cut] + path(L.COVE[-1][0], (155.0,)) + near[cut:], [], case, lambda x, y: L.LEVEL, step=26.0)
    slot = soft(-s["x"], s["x"], *s["y"], s["r"], 4)
    face = sheet(path(0.0, (155.0,)), [slot], case, lambda x, y: L.TOP, step=26.0)
    parts = [printed(part, case, "top") for part in (cove, flat_, face)]
    low, sunk, edge = L.TOP - s["step"], L.TOP - s["flap"] - s["thick"], s["ledge"]
    ledge = [(x, y) for x, y in slot if y < edge]
    ledge = sorted(ledge, key=lambda p: math.atan2(p[1] - edge - 1.0, p[0]))
    ledge = [(-s["x"], edge), *ledge, (s["x"], edge)]
    parts.append(printed(floored(ledge, case, lambda x, y, z: (x, y, low), 1.0), case, "top"))
    parts[-1].name = "slot_ledge"
    mouth = [(s["x"], edge), *sorted((p for p in slot if p[1] > edge), key=lambda p: math.atan2(p[1] - edge + 1.0, p[0])), (-s["x"], edge)]
    shaft = [(s["x"], edge), (s["x"], s["y"][1]), (-s["x"], s["y"][1]), (-s["x"], edge)]       # square under the flap, which hangs in it
    for line, top, floor, tone in ((slot, L.TOP, low, "inside"), (mouth, low, sunk, "case"), (shaft, sunk, s["floor"], "slot")):
        ring = list(reversed(line))
        parts.append(tint(strip("hole" if tone == "slot" else "slot_lip", [[(x, y, floor) for x, y in ring], [(x, y, top) for x, y in ring]], case, closed=True), case, tone))
    parts.append(tint(quads("floor", [([(x, y, s["floor"]) for x, y in shaft], (0, 0, 1))], case), case, "slot"))
    return parts


def flap(m):
    """The slot's flap, its origin on its hinge, a little in from the slot's back wall, so that it hangs clear of it."""
    s = L.SLOT
    z = L.TOP - s["flap"]
    x, y0, y1, r = s["x"] - 0.12, s["ledge"] + 0.1, s["y"][1] - 0.3, s["r"]
    plan = [(-x, y0), (x, y0), (x, y1 - r), (x - 0.85 * r, y1 - 0.2 * r), (x - r, y1), (r - x, y1), (0.85 * r - x, y1 - 0.2 * r), (-x, y1 - r)]
    plate = strip("edge", [[(x, y, h) for x, y in plan] for h in (z - s["thick"], z)], m["case"], closed=True)
    below = quads("below", [([(x, y, z - s["thick"]) for x, y in plan], (0, 0, -1))], m["case"])
    plate = join([plate, below, floored(plan, m["case"], lambda x, y, h: (x, y, z), 4.0)], "flap")
    hinge = Vector((0.0, s["hinge"], z))
    plate.data.transform(Matrix.Translation(-hinge))
    return tint(plate, m["case"], "case"), hinge


def rocker(m):
    """The power switch's rocker, two leaning faces about its pivot, a white dot on its far one."""
    w, case = L.SWITCH, m["case"]
    y0, y1, z0, z1 = w["rocker"]
    half = (y1 - y0) / 2
    plan = [(-3.0, -half), (1.4, -half), (0.4, 0.0), (1.4, half), (-3.0, half)]
    part = solid("rocker", [[(x, y, z) for x, y in plan] for z in (-(z1 - z0) / 2, (z1 - z0) / 2)], case)
    dot = quads("dot", [([(0.46 + y / half, y, z) for y, z in circle(half - 2.6, 0.0, 1.1, 12)], (1, 0, 0))], case)
    part = join([tint(part, case, "rocker"), tint(dot, case, "white")], "rocker")
    return part, Vector((L.HALF - 0.6, (y0 + y1) / 2, (z0 + z1) / 2))


def lamp(m):
    """The lamp's window, lit."""
    (x0, x1), (y0, y1) = L.LAMP["x"], L.LAMP["y"]
    part = quads("power_lamp", [(rect_(x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, 0.0), (0, 0, 1))], m["case"])
    at = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0.0))
    part.data.transform(Matrix.Translation(-at))
    return tint(part, m["case"], "lit"), at + Vector((0.0, 0.0, L.LEVEL + 0.25))


def rect_(x0, x1, y0, y1, z):
    return [(x, y, z) for x, y in rect(x0, x1, y0, y1)]


def pack(m):
    """The game pack, standing, its label to the front, the middle of its foot at its origin."""
    w, h, t = L.CART["size"]
    part = box("pack", -w / 2, w / 2, -t / 2, t / 2, 0.0, h, m["case"])
    bevel(part, 0.8, segments=2)
    tint(part, m["case"], "cart")
    printed(part, m["case"], "face", lambda co: (co.x, co.z), lambda c, n, kind: n.y < -0.9)
    return printed(part, m["case"], "cap", faces=lambda c, n, kind: n.z > 0.9)


# ---- The joystick ----------------------------------------------------------------------------------------------------------------

def round_end(r):
    """The base's outline at half its width: from the cable's end up the right side, round the stick's end and back."""
    arc = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in [-180.0 * k / 28 for k in range(29)]]
    return [(r, L.JOY["end"]), (r, 45.0), *arc, (-r, 45.0), (-r, L.JOY["end"])]


def base(m):
    """The joystick's base: its sides, its panel with the ring and the buttons' holes, its end and its underside."""
    case, j, b = m["case"], L.JOY, L.BUTTONS
    high = j["high"]
    sides = wall("sides", [[(x, y, z) for x, y in round_end(r)] for r, z in L.JOY_SIDE], case, lambda p: Vector((p.x, min(0.0, p.y), 1.0)))
    printed(sides, case, "joy_side", lambda co: (co.y, co.z))
    printed(sides, case, "joy", faces=lambda c, n, kind: n.z > 0.5)
    ring, holes = circle(0.0, 0.0, j["ring"], 40), [circle(s * b["x"], b["y"], b["r"] + 0.25, 24) for s in (-1, 1)]
    panel = printed(sheet(round_end(L.JOY_SIDE[0][0]), [ring, *holes], case, lambda x, y: high, step=14.0), case, "joy")
    parts = [sides, panel, tint(quads("under", [([(x, y, 0.0) for x, y in round_end(L.JOY_SIDE[-1][0])], (0, 0, -1))], case), case, "under")]
    for hole, deep, tone in ((ring, 7.0, "ring"), *((h, 1.4, "case") for h in holes)):
        parts += well(hole, lambda u, v, h: (u, v, high + h), deep, case, tone, "dark", tint=tint)
    plan = [(-r, z) for r, z in L.JOY_SIDE] + [(r, z) for r, z in reversed(L.JOY_SIDE)]
    parts.append(printed(quads("end", [([(x, j["end"], z) for x, z in plan], (0, 1, 0))], case), case, "end", lambda co: (-co.x, co.z)))
    s = L.SLIDE
    slide = box("slide", *s["x"], j["end"] - 1.0, j["end"] + s["out"], s["z"][0] + 0.2, s["z"][1] - 0.2, case)
    return parts + [tint(slide, case, "slide"), key(m, 1)[0]]


def key(m, side):
    """START (side -1) or SELECT (1): a flat button, a little under the panel."""
    b = L.BUTTONS
    top, r = L.JOY["high"] - b["sunk"], b["r"]
    part = lathe("key", [(r, top - 3.0), (r, top - 0.4), (r - 0.4, top), (0.0, top)], m["case"], 24)
    at = Vector((side * b["x"], b["y"], 0.0))
    part.data.transform(Matrix.Translation(at))
    return tint(part, m["case"], "button"), at


def bar(m):
    """ATTACK-B: the white bar across the panel, its top's edges cut off."""
    (y0, y1), x, e = L.PLATE["y"], L.PLATE["x"], L.PLATE["soft"]
    low = L.JOY["high"]
    rows = [[(px, py, z) for px, py in rect(d - x, x - d, y0 + d, y1 - d)] for z, d in ((low - 1.0, 0.0), (low + L.PLATE["high"] - e, 0.0), (low + L.PLATE["high"], e))]
    return tint(solid("bar", rows, m["case"]), m["case"], "plate")


SECTION = 36                                                 # the grip's corners


def oval(angle, z, inset=0.0):
    """A point of the grip's oval at a height over the panel."""
    g = L.GRIP
    c, s = math.cos(angle), math.sin(angle)
    k = (abs(c) ** g["power"] + abs(s) ** g["power"]) ** (-1 / g["power"])
    return Vector(((g["x"] - inset) * k * c, 0.4 + g["lean"] * z + (g["y"] - inset) * k * s, z))


def ribbed(angle):
    """How much of the ribs a side of the grip has: all towards the buttons, none towards the player's palm."""
    return smooth(min(1.0, max(0.0, (math.sin(angle) - 0.08) / 0.4)))


def stick(m):
    """The dome in its ring, the grip and its slanted top, its origin on the panel under it."""
    g, case = L.GRIP, m["case"]
    angles = [2 * math.pi * k / SECTION for k in range(SECTION)]
    slant = math.tan(math.radians(g["slant"]))
    rows = []
    for z, r, turned in L.DOME:
        rows.append([Vector((r * math.cos(a), r * math.sin(a), z)).lerp(oval(a, z), turned) for a in angles])
    low, high, count = g["ribs"]
    pitch = (high - low) / count
    for k in range(count):
        for at, proud in ((0.0, 1.0), (0.66, 0.8), (0.72, 0.0), (0.95, 0.1)):
            rows.append([oval(a, low + pitch * (k + at), -g["rib"] * proud * ribbed(a)) for a in angles])
    rows.append([oval(a, high, -g["rib"] * ribbed(a)) for a in angles])
    rows.append([oval(a, high + 0.3) for a in angles])
    for drop, inset in ((1.6, 0.0), (0.45, 0.45), (0.0, 1.6)):
        line = []
        for a in angles:
            p = oval(a, g["top"], inset)
            line.append(oval(a, g["top"] + slant * (p.y - 0.4 - g["lean"] * g["top"]) - drop, inset))
        rows.append(line)
    part = tint(strip("stick", rows, case, closed=True), case, "case")
    between = lambda c: low < c.z < high and 0.68 < (c.z - low) / pitch % 1.0 < 0.98  # noqa: E731
    paint(part, case, ATLAS.swatch("rib"), lambda c, n, kind: between(c) and c.y > oval(0.0, c.z).y + 0.3 * g["y"])
    lid = tint(quads("lid", [(rows[-1], (0, 0, 1))], case), case, "case")
    across = lambda y: g["x"] * (1 - abs(y / g["y"]) ** g["power"]) ** (1 / g["power"])  # noqa: E731
    at = lambda z: [(across(u) + 0.08, oval(0.0, z).y + u, z + v) for u, v in circle(-1.6, 0.0, 2.5, 14)]  # noqa: E731
    holes = [tint(quads("screw", [(at(z), (1, 0, 0))], case), case, "dark") for z in L.SCREWS]
    return join([part, lid, *holes], "stick")


def fire(m):
    """ATTACK-A, the red button, standing square on the grip's slanted top."""
    r, h = L.FIRE["r"], L.FIRE["high"]
    part = lathe("fire", [(r, -2.5), (r, h - 1.1), (r - 0.35, h - 0.35), (r - 1.1, h), (0.0, h + 0.15)], m["case"], 28)
    part.data.transform(Matrix.Rotation(math.radians(L.GRIP["slant"]), 4, "X"))
    return tint(part, m["case"], "red"), Vector((0.0, 0.6 + L.GRIP["lean"] * L.GRIP["top"], L.GRIP["top"]))


def cord(m):
    """The cable, from its relief in the joystick's end to the plug in the left socket."""
    rubber = m["rubber"]
    plain = lambda tone: lambda o: tint(o, rubber, tone)  # noqa: E731
    relief, end = plugs.ribbed("relief", -2.0, [(3.4, 5.2), (0.6, 4.4), (4.0, 3.4), (0.0, 2.4)], None)
    way = (JOY.to_3x3() @ Vector((0.0, 1.0, -0.15))).normalized()
    foot, from_, from_way = plugs.place([(plain("cord"), relief)], end, rubber, JOY @ Vector((L.RELIEF[0], L.JOY["end"], L.RELIEF[1])), way)
    shell_, grip = plugs.ribbed("plug", -2.0, [(3.0, 5.2), (0.8, 6.4), (18.0, 6.5), (2.6, 6.2), (1.8, 5.0), (0.8, 5.0), (0.8, 3.9), (1.8, 4.8), (0.8, 4.8), (0.8, 3.7), (1.8, 4.5), (0.8, 4.5),
                                               (0.8, 3.5), (1.8, 4.2), (0.8, 4.2), (0.8, 3.2), (2.6, 3.7), (0.0, 2.4)], None)
    port = Vector((L.SOCKETS["at"][0], L.SOCKETS["deep"], L.SOCKETS["high"]))
    plug, to, to_way = plugs.place([(plain("plug"), shell_)], grip, rubber, port, (0.0, -1.0, -0.05))
    middle = [Vector((*L.seen(x, y), z)) for x, y, z in L.CORD]
    line = curve([from_ - from_way, from_ + from_way * 4.0, *middle, to + to_way * 5.0, to - to_way], 6)
    rings = []
    for k, p in enumerate(line):                             # its section turned about the vertical, which the cable never follows
        along = (Vector(line[min(k + 1, len(line) - 1)]) - Vector(line[max(k - 1, 0)])).normalized()
        across = along.cross(Vector((0.0, 0.0, 1.0))).normalized()
        up = across.cross(along)
        rings.append([Vector(p) + (across * math.cos(math.pi * i / 4) + up * math.sin(math.pi * i / 4)) * L.CORD_R for i in range(8)])
    return [smoothed(part, 50.0) for part in (*foot, *plug, tint(solid("cord", rings, rubber), rubber, "cord"))]


# ---- The focused clip --------------------------------------------------------------------------------------------------------------

ABOVE = 48.0                 # how far over its seat the pack appears: wholly over the deck


def pack_pose(f):
    if f < 6 or f >= 222:
        return Pose(scale=HIDDEN)
    if f < 32:
        return Pose(z=ABOVE + 6.0 * math.sin(math.pi * phase(f, 16, 32)), spin=360.0 * smooth(phase(f, 16, 32)), scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 15)))
    if f < 44:
        return Pose(z=ABOVE * (1 - ease_in(phase(f, 32, 44))))
    if f < 198:
        return Pose(z=1.4 * math.exp(-(f - 44) / 3.0) * abs(math.sin(math.pi * (f - 44) / 5.0)))
    return Pose(z=ABOVE * ease_out(phase(f, 198, 212)), scale=max(HIDDEN, 1 - ease_in(phase(f, 212, 222))))


def timeline(f):
    down = smooth(phase(f, 33, 36.5)) * (1 - back_out(phase(f, 207, 212), 1.6))
    on = smooth(phase(f, 50, 53)) * (1 - smooth(phase(f, 188, 191)))
    t = phase(f, 66, 176)
    wave = math.sin(math.pi * t)
    return {"pack": pack_pose(f), "flap": Pose(pitch=90.0 * down), "rocker": Pose(spin=L.SWITCH["turn"] * (2 * on - 1)),
            "power_lamp": Pose() if 52 <= f < 190 else Pose(scale=HIDDEN), "start": Pose(z=-1.2 * tap(f, 58, 3)), "bar": Pose(z=-1.1 * max(tap(f, f0) for f0 in (102, 130, 154))),
            "stick": Pose(pitch=8.0 * math.sin(2 * math.pi * 4 * t) * wave, roll=8.0 * math.sin(2 * math.pi * 3 * t + 0.8) * wave),
            "fire": Pose(z=-2.4 * max(tap(f, f0) for f0 in (76, 88, 116, 142, 164)))}


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def lit(objects):
    """Bakes the way each part faces (pv1000_layout.lit) over its shade, and takes the launcher's lights' own colours out of it (cast). The slot's ledge
    and lip keep most of their light: a pixel wide in the grid, their shade broke into dots there."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for k, n in enumerate(normals):
            v = max(0.88 if obj.name.startswith("slot_") else 0.0, layer.data[k].color[0]) * L.lit(n)
            layer.data[k].color = (*(v * c for c in L.cast(n)), 1.0)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path_ = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "pv1000_print.png"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    joystick = [smoothed(part, 42.0) for part in base(m)]
    for part in joystick:
        part.data.transform(JOY)
    console = [smoothed(part, 42.0) for part in shell(m) + walls(m) + deck(m)]
    everything = console + joystick + cord(m)
    seat = Vector((0.0, L.CART["y"], L.TOP + L.CART["out"] - L.CART["size"][1]))
    (plate, hinge), (switch, pivot), (glow, window), (start, _), (button, on_top) = flap(m), rocker(m), lamp(m), key(m, -1), fire(m)
    held, white = stick(m), bar(m)
    for part in (held, button, start, white):
        part.data.transform(JOY.to_3x3().to_4x4())
    foot = JOY.translation
    parts = {"pack": (pack(m), seat), "flap": (plate, hinge), "rocker": (switch, pivot), "power_lamp": (glow, window), "start": (start, foot), "bar": (white, foot),
             "stick": (held, JOY @ Vector((0.0, 0.0, L.JOY["high"]))), "fire": (button, JOY.to_3x3() @ on_top, "stick")}
    for name, spec in parts.items():
        spec[0].name = spec[0].data.name = name
        spec[0].location = spec[1] + (parts[spec[2]][1] if len(spec) > 2 else Vector())
        smoothed(spec[0], 42.0)
    resting = [spec[0] for name, spec in parts.items() if name not in ("pack", "power_lamp")]
    shade(everything + resting, everything + resting, reach=26.0, strength=0.6, rays=56, ground=0.0)
    shade([parts["pack"][0], parts["power_lamp"][0]], [], strength=0.0)
    lit(everything + resting)
    finish("pv1000", join(everything, "pv1000"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path_, "PV-1000", shaded=True)


if __name__ == "__main__":
    main()
