"""The Famicom the Disk System stands under (fds.py): its white shell on the dark red tub it stands on, the docks cut in its sides, the
deck's controls and its back. In its own frame (fds_layout.py). Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import fds_layout as L
from amiga import solid
from card import smoothed
from fds_kit import ON, flat, inset, moved, printed, rect, rim, soft, tint, wall
from mega_drive_cartridge import bevel, box, join
from nes_kit import quads
from relief import crisp, lathe

DECK, EDGE, SOFT = L.SHELL["deck"], L.SHELL["edge"], L.SHELL["soft"]
FRONT, TIP = L.FRONT[1][1], L.BACK[2][1]


def half(z):
    return L.between(L.SIDE, z)


def stations():
    """The top's outline, anticlockwise: its front, its right side with the dock's steps, its back round the well, its left side."""
    r, (y0, y1), wide = L.SHELL["r"], L.DOCK["y"], half(DECK)
    corner = [math.radians(a) for a in (-90, -68, -45, -22, 0)]
    front = [(L.SIDE[1][1] - r + r * math.cos(a), FRONT + r + r * math.sin(a)) for a in corner]
    front = [(x * half(L.top(y)) / L.SIDE[1][1], y) for x, y in front] + [(half(L.top(y)), y) for y in (17.0, L.SHELL["crease"])]
    outer, inner, by = L.DOCK["steps"]
    dock = [(wide, y0), (outer, y0), (outer, y0 + by), (inner, y0 + by), (inner, y1 - by), (outer, y1 - by), (outer, y1), (wide, y1)]
    back = [(wide - r + r * math.cos(a), TIP - r + r * math.sin(a)) for a in [math.radians(k) for k in (0, 22, 45, 68, 90)]] + [(L.WELL["x"][0], TIP), (L.WELL["x"][0], L.WELL["y"])]
    right = front + dock + back
    return right, dict(front=len(front) + 1, dock=len(front) + len(dock) - 1, back=len(front) + len(dock) + len(back) - 1)


def at_height(p, z):
    """A point of the top's outline carried down the outside to height z: it leans out, and the front and the back too."""
    x, y = p
    r = L.SHELL["r"]
    x *= half(z) / half(L.top(y))
    y += (L.between(L.FRONT, z) - FRONT) * max(0.0, min(1.0, (FRONT + r - y) / r)) + (L.between(L.BACK, z) - TIP) * max(0.0, min(1.0, (y - TIP + r) / r))
    return x, y, z


def shell(m):
    """The white shell: the top with its softened edge, the outside, the docks and the well behind the slot."""
    right, n = stations()
    outline = right + [(-x, y) for x, y in reversed(right)]
    holes = [soft(*L.PANELS[name], 1.6) for name in L.PANELS]
    top, edge = inset(outline, SOFT), []
    sheet = flat("top", top, holes, m, lambda u, v: (u, v, L.top(v)), step=15.0)
    crease = [((-90.0, L.SHELL["crease"]), (90.0, L.SHELL["crease"]))]
    crisp(smoothed(sheet, 35.0), crease)
    for by, drop in ((SOFT + 0.3, 0.12), (SOFT, 0.0), (SOFT * 0.29, SOFT * 0.29)):         # its first row laps under the top
        edge.append([(x, y, L.top(y) - drop) for x, y in inset(outline, by)])
    down = lambda p: L.top(p[1]) - SOFT  # noqa: E731
    foot = [at_height(p, down(p)) if k < n["front"] or n["dock"] <= k < n["back"] else (*p, down(p)) for k, p in enumerate(right)]
    edge.append(foot + [(-x, y, z) for x, y, z in reversed(foot)])
    parts = [tint(o, m, "white") for o in (sheet, smoothed(wall("edge", edge, m, (0, 0, 1), closed=True), 60.0))]

    lip = L.DOCK["lip"][1]
    away = lambda p: Vector((p.x, p.y - 107.0, 0.0))  # noqa: E731
    mirror = lambda line: [(-x, y) for x, y in reversed(line)]  # noqa: E731
    front, rear = mirror(right[:n["front"]]) + right[:n["front"]], right[n["dock"]:n["back"]]
    for line in (front, rear, mirror(rear)):
        rows = [[at_height(p, z(p)) for p in line] for z in (lambda p: lip, lambda p: min(EDGE, down(p) - 0.05), down)]
        parts.append(tint(smoothed(wall("side", rows, m, away), 24.0), m, "white"))
    whole = front + right[n["dock"]:n["back"]] + mirror(rear)
    parts.append(tint(smoothed(wall("skirt", [[at_height(p, z) for p in whole] for z in (L.RIM, lip)], m, away, closed=True), 24.0), m, "white"))
    parts.append(tint(quads("under", [([at_height(p, L.RIM) for p in whole], (0, 0, -1))], m), m, "shade"))
    return parts + docks(m, right[n["front"] - 1:n["dock"] + 1], down) + jambs(m) + well(m, down)


def docks(m, line, down):
    """The controllers' docks: the walls of the notch in each side, its floor and the lip along its foot."""
    floor, (inner, lip), (y0, y1), (step, deep, _) = L.DOCK["floor"], L.DOCK["lip"], L.DOCK["y"], L.DOCK["steps"]
    faces = []
    for s in (-1, 1):
        walls = line[1:-1]
        for a, b in zip(walls, walls[1:]):
            way = Vector((b[1] - a[1], a[0] - b[0], 0.0))
            faces.append(([(s * a[0], a[1], floor), (s * b[0], b[1], floor), (s * b[0], b[1], down(b)), (s * a[0], a[1], down(a))], (s * way.x, way.y, 0.0)))
        for y, way in ((y0, 1), (y1, -1)):
            faces.append(([(s * step, y, floor), (s * half(lip), y, floor), (s * half(lip), y, lip), (s * half(EDGE), y, EDGE), (s * half(DECK - SOFT), y, DECK - SOFT),
                           (s * step, y, DECK - SOFT)], (0, way, 0)))
        faces += [([(s * deep, y0, floor), (s * inner, y0, floor), (s * inner, y1, floor), (s * deep, y1, floor)], (0, 0, 1)),
                  ([(s * inner, y0, floor), (s * inner, y1, floor), (s * inner, y1, lip), (s * inner, y0, lip)], (-s, 0, 0)),
                  ([(s * inner, y0, lip), (s * inner, y1, lip), (s * half(lip), y1, lip), (s * half(lip), y0, lip)], (0, 0, 1))]
    return [tint(quads("dock", faces, m), m, "white")]


def jambs(m):
    """Where the shell closes in on a controller's face slab, below its bead: a block at each end of each dock."""
    x, top, clear = L.DOCK["jamb"]
    lip, (y0, y1), (s0, s1) = L.DOCK["lip"][1], L.DOCK["y"], L.PAD["body"][0]
    faces = []
    for s in (-1, 1):
        for a, b, way in ((y0, s0 - clear, 1), (y1, s1 + clear, -1)):
            foot, brow, high = s * half(lip), s * half(L.SHELL["edge"]), s * half(top)
            faces += [([(foot, a, lip), (foot, b, lip), (brow, b, EDGE), (brow, a, EDGE)], (s, 0, 0)), ([(brow, a, EDGE), (brow, b, EDGE), (high, b, top), (high, a, top)], (s, 0, 0)),
                      ([(s * x, b, lip), (foot, b, lip), (brow, b, EDGE), (high, b, top), (s * x, b, top)], (0, way, 0)), ([(s * x, a, lip), (s * x, b, lip), (s * x, b, top), (s * x, a, top)], (-s, 0, 0)),
                      ([(s * x, a, top), (s * x, b, top), (high, b, top), (high, a, top)], (0, 0, 1))]
    return [tint(quads("jamb", faces, m), m, "white")]


def well(m, down):
    """The hollow behind the cartridge slot, its vents, and the back below it."""
    w = L.WELL
    (x1, x0), y, z = w["x"], w["y"], w["z"]
    back = lambda v: L.between(L.BACK, v)  # noqa: E731
    high = DECK - SOFT
    lip = L.DOCK["lip"][1]
    out = lambda s, v: at_height((s * x1, TIP), v)  # noqa: E731
    faces = [([(-x0, y + 3, z), (x0, y + 3, z), (x0, back(z), z), (-x0, back(z), z)], (0, 0, 1)), ([(-x1, y, high), (x1, y, high), (x0, y + 3, z), (-x0, y + 3, z)], (0, 1, 0.5)),
             ([out(-1, lip), out(1, lip), out(1, EDGE), out(-1, EDGE)], (0, 1, 0)),
             ([out(-1, EDGE), out(1, EDGE), out(1, high), (x0, back(z), z), (-x0, back(z), z), out(-1, high)], (0, 1, 0))]
    faces += [([(s * x1, y, high), out(s, high), (s * x0, back(z), z), (s * x0, y + 3, z)], (-s, 0, 0.5)) for s in (-1, 1)]
    count, pitch, wide, start = w["slots"]
    slots = [([(pitch * (k - (count - 1) / 2) + a, b, z + ON) for a, b in rect(-wide / 2, wide / 2, start, back(z) - 0.6)], (0, 0, 1)) for k in range(count)]
    return [tint(quads("well", faces, m), m, "white"), tint(quads("vents", slots, m), m, "ink")]


def tub(m):
    """The dark red tub: the rim that shows under the shell, and the sloping sides down to its feet."""
    rows, r = [], L.TUB["r"]
    for z, x, y0, y1 in L.TUB["rows"]:
        rows.append([(a, b, z) for a, b in soft(-x, x, y0, y1, r)])
    sides = smoothed(wall("tub", rows, m, lambda p: Vector((p.x, p.y - 107.0, 0.0)), closed=True), 30.0)
    x, ys, r, foot = L.TUB["feet"]
    low = L.TUB["rows"][-1][0]
    feet = [lathe("foot", [(r * 0.9, foot), (r, foot + 0.4), (r, low + 0.1)], m, 16) for _ in range(4)]      # their soles are on the drive
    for obj, (a, b) in zip(feet, [(s * x, y) for s in (-1, 1) for y in ys]):
        obj.data.transform(Matrix.Translation((a, b, 0.0)))
    return [tint(o, m, "maroon") for o in [sides, quads("tub", [(rows[-1], (0, 0, -1))], m)]] + [tint(o, m, "ink") for o in feet]


# ---- The deck ----------------------------------------------------------------------------------------------------------------------

def deck(m):
    """What's in the deck: the three sunk panels, POWER's and EJECT's ways, RESET, the words moulded in it and the stickers."""
    low = DECK - L.SUNK
    holes = dict(power=L.POWER["hole"], reset=L.RESET["hole"], eject=L.CHANNEL["hole"])
    parts = []
    for name, panel in L.PANELS.items():
        outer, floor, hole = soft(*panel, 1.6), soft(*panel, 1.6), soft(*holes[name], 0.7, 2)
        floor = inset(floor, L.SUNK)
        parts.append(tint(rim("panel", [(outer, DECK), (floor, low)], m["shell"], lambda u, v, h: (u, v, h)), m["shell"], "white"))
        parts.append(tint(flat("panel", floor, [hole], m["shell"], lambda u, v: (u, v, low), step=30.0), m["shell"], "white"))
        deep, tone, bed = dict(power=(L.POWER["deep"], "shade", None), reset=(1.4, "shade", "maroon"), eject=(L.CHANNEL["deep"], "white", "white"))[name]
        parts.append(tint(rim("hole", [(hole, low), (hole, DECK - deep)], m["shell"], lambda u, v, h: (u, v, h)), m["shell"], tone))
        if bed:
            mat = m["shell"] if bed == "white" else m["gloss"]
            parts.append(tint(flat("bed", hole, [], mat, lambda u, v, z=DECK - deep: (u, v, z), step=40.0), mat, bed))
    x0, x1, y0, y1 = L.POWER["hole"]
    split = y0 + L.POWER["travel"] + 0.4                   # under the switch: orange in front, dark behind
    z = DECK - L.POWER["deep"]
    for tone, a, b in (("orange", y0, split), ("maroon", split, y1)):
        parts.append(tint(quads("bed", [([(u, v, z) for u, v in rect(x0, x1, a, b)], (0, 0, 1))], m["gloss"]), m["gloss"], tone))
    c = L.CHANNEL
    a, b, end = c["rail"]
    parts.append(tint(box("rail", a, b, 62.0, end, DECK - c["deep"] - 0.1, DECK - 0.7, m["shell"]), m["shell"], "white"))
    marks = [([(u, v, DECK - 0.7 + ON) for u, v in rect(*c["slit"], 62.0, end - 1.4)], (0, 0, 1)), ([(u, v, DECK - c["deep"] + ON) for u, v in rect(*c["slot"][:2], 60.0, c["slot"][2])], (0, 0, 1))]
    parts.append(tint(quads("slits", marks, m["shell"]), m["shell"], "ink"))
    parts += [printed(name, m["shell"], lambda u, v: (u, v, low + ON), (0, 0, 1)) for name in ("power", "reset", "eject")]
    for name, x in L.WARNINGS.items():
        parts.append(printed(name, m["shell"], lambda u, v, x=x: (x + u, v, DECK + ON), (0, 0, 1)))
    y0, z0 = L.SLOPE_AT
    c, s = math.cos(L.SLOPE), math.sin(L.SLOPE)
    parts.append(printed("band", m["gloss"], lambda u, b: (u, y0 + b * c - s * ON, z0 + b * s + c * ON), (0, -s, c)))
    return parts + [lever(m["gloss"]), reset(m["gloss"]), cover(m["gloss"])]


def lever(m):
    """EJECT's lever: a wedge standing on its slide, the front of its foot a step."""
    v = L.LEVER
    x0, x1, y0, y1 = v["foot"]
    front, low = v["lip"]
    a, b, c, d = v["top"]
    foot = bevel_(solid("lever", [[(x, y, z) for x, y in rect(x0, x1, y0, y1)] for z in (DECK - L.CHANNEL["deep"], low)], m), 0.5)
    body = bevel_(solid("lever", [[(x, y, low - 0.2) for x, y in rect(x0 + 0.2, x1 - 0.2, front, y1 - 0.2)], [(x, y, v["z"]) for x, y in rect(a, b, c, d)]], m), 0.9)
    for obj in (foot, body):
        tint(smoothed(obj, 50.0), m, "red")
    return join([foot, body], "lever")


def bevel_(obj, width):
    bevel(obj, width, segments=2)
    return obj


def reset(m):
    x0, x1, y0, y1 = L.RESET["hole"]
    outline = lambda d: soft(x0 + d, x1 - d, y0 + d, y1 - d, 0.8, 2)  # noqa: E731
    z = DECK + L.RESET["up"]
    obj = solid("reset", [[(u, v, h) for u, v in outline(d)] for d, h in ((0.25, DECK - 1.6), (0.25, z - 0.4), (0.4, z - 0.1), (0.75, z))], m)
    return tint(smoothed(obj, 40.0), m, "red")


def power(m):
    """POWER's slide, its origin where it lies off: a plate with a ridge to push."""
    x0, x1, y0, _ = L.POWER["hole"]
    w, long, up = (x1 - x0) / 2 - 0.2, L.POWER["long"], L.POWER["up"]
    profile = [(0.2, -1.4), (0.2, -0.5), (3.2, -0.3), (4.7, up), (7.3, up), (8.3, -0.3), (long, -0.5), (long, -1.4)]
    lean = lambda z: 0.0 if z < 0 else 1.6                 # noqa: E731
    obj = solid("power", [[(s * (w - lean(z)), y - 0.2, z) for y, z in profile] for s in (-1, 1)], m)
    return tint(smoothed(bevel_(obj, 0.3), 40.0), m, "red"), Vector(((x0 + x1) / 2, y0 + 0.2, DECK))


def cover(m):
    """The expansion port's cover, on the front."""
    c = L.COVER
    outline = lambda d: soft(c["x"][0] + d, c["x"][1] - d, c["z"][0] + d, c["z"][1] - d, c["r"] - d, 4)  # noqa: E731
    obj = solid("cover", [[(u, y, v) for u, v in outline(d)] for d, y in ((0.0, 0.8), (0.0, -c["out"] + 0.7), (0.2, -c["out"] + 0.2), (0.7, -c["out"]))], m)
    return tint(smoothed(obj, 40.0), m, "red")


# ---- The back --------------------------------------------------------------------------------------------------------------------------

def back(m):
    """The back's label, the holes the controllers' cords go into, the power jack, the two switches and the television's socket."""
    y = lambda z: L.between(L.BACK, z)  # noqa: E731
    parts = [printed("plate", m["shell"], lambda u, v: (-u, y(v) + ON, v), (0, 1, 0))]
    low, high = L.LEADS["z"]
    holes = [([(s * L.LEADS["x"] + u, y(v) + ON, v) for u, v in rect(-L.LEADS["half"], L.LEADS["half"], low, high)], (0, 1, 0)) for s in (-1, 1)]
    parts.append(tint(quads("ways", holes, m["shell"]), m["shell"], "ink"))
    k = L.SOCKETS
    (x0, x1), (z0, z1) = k["jack"]
    parts.append(tint(smoothed(bevel_(box("jack", x0, x1, 212.0, 218.6, z0, z1, m["black"]), 0.8), 40.0), m["black"], "black"))
    ring = lathe("jack", [(3.2, 0.0), (0.0, 0.0)], m["black"], 16)
    ring.data.transform(Matrix.Translation(((x0 + x1) / 2, 218.6 + ON, (z0 + z1) / 2)) @ Matrix.Rotation(math.radians(-90), 4, "X"))
    parts.append(tint(ring, m["black"], "deep"))
    for a, b in k["switches"]:
        parts.append(tint(quads("switch", [([(u, y(v) + ON, v) for u, v in rect(a, b, 2.4, 6.2)], (0, 1, 0))], m["shell"]), m["shell"], "ink"))
        parts.append(tint(box("knob", a + 1.0, a + 3.2, 213.0, 217.6, 2.9, 5.8, m["black"]), m["black"], "black"))
    x, z = k["rf"]
    plug = lathe("rf", [(5.3, 0.0), (5.3, 7.6), (4.7, 8.2), (3.0, 8.2), (3.0, 3.0), (0.0, 3.0)], m["black"], 20)
    plug.data.transform(Matrix.Translation((x, y(z) - 0.6, z)) @ Matrix.Rotation(math.radians(-90), 4, "X"))
    parts.append(tint(smoothed(plug, 40.0), m["black"], "steel"))
    return parts


def build(m):
    """The console's still parts and POWER's slide with its place, all in the drive's frame."""
    slide, where = power(m["gloss"])
    return moved(shell(m["shell"]) + tub(m["gloss"]) + deck(m) + back(m), L.STAND), slide, where + Vector(L.STAND)
