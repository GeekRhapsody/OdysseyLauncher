"""The console theme's Game Master system model (godot/themes/console/models/systems/gmaster.glb): Hartung's slate grey Game Master of 1990,
standing up, a made-up game on its 64 x 64 dot LCD.

Built in Blender from gmaster_layout.py's measurements, whose docstring says how they were taken. The case is one outline carried round an
edge from its face to the walls and round another to the back, where the battery lobes stand out behind the middle; the face is a sheet, a
little convex, its two lower wings sunk below their creases. The glossy black band stands out of it and over the top edge, with the silver panel
and the LCD's well in it. The cartridge's bay is open at the top and the back. The printing is one texture (gmaster_print.py): the joint, the
speaker's holes, the sockets, wheels and doors too, which would break into dashes in the grid if they were cut. The light the plastic holds is
baked into its vertex colours, as the Supervision's.

The LCD is the `video` material: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/gmaster.mp4, drawn by gmaster_video.py), starting it again each time the clip loops (A6 Card videos). It has no
light of its own, and the console has no lamp.

A node tree (card.finish()): the root (the turn to a three-quarter view, then the model spec's fit) holding the set; the set holding the D-pad,
A, B, START, the power switch's knob and the cartridge.

The `focused` clip (10 s, looping): the cartridge shows its label before the face, goes up over the top, turning round, and drops into the
back; the knob slides to ON; the game's title slides in, as its games' do; START; the game is played on the D-pad, A and B; the knob slides
back and the cartridge comes out.

Four materials (case, gloss, key, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/gmaster_print.py artifacts/made-up-games artifacts/gmaster
    blender -b --factory-startup --python tools/console-models/gmaster.py -- artifacts/gmaster godot/themes/console/models/systems/gmaster.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gmaster_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from ds_lite import tap  # noqa: E402
from handheld import circle, cross  # noqa: E402
from mega_drive_cartridge import bevel, box, join, new_object  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import Sheet, inside, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402
from supervision import neutral  # noqa: E402
from supervision_layout import plastic  # noqa: E402

ROUGHNESS = dict(case=0.55, gloss=0.38, key=0.42, video=0.5)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
TURN = (Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")).to_3x3()
HOVER, FRONT = 62.0, (-50.0, -22.0)             # how far over its seat the cartridge drops from, and where it shows its label: before the face, y and z
OUTLINE, MARKS = L.outline()
COUNT = len(OUTLINE)


def view_uv(name, across, up):
    """UVs for a face printed with the region `name`: across(co) and up(co) in the millimetres of its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = PRINT.uv(name, x1 - x0, y1 - y0)
    return lambda co: uv(across(co) - x0, y1 - up(co))


FACE = view_uv("face", lambda co: co.x, lambda co: co.z)
REAR = view_uv("back", lambda co: -co.x, lambda co: co.z)
FOOT = view_uv("foot", lambda co: co.x, lambda co: -co.y)
TOP = view_uv("top", lambda co: co.x, lambda co: co.y)


def every(c, n, kind):
    return True


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def flat(name, points, mat, uv, way):
    part = quads(name, [(points, (0, way, 0))], mat)
    paint(part, mat, uv, every)
    return part


def within(name):
    """Whether a wall's place is in a region's view: the foot's sockets, the power switch."""
    x0, x1, y0, y1 = L.VIEWS[name]
    return lambda c, n, kind: x0 < c.x < x1 and (n.z < -0.9 if name == "foot" else n.z > 0.9)


# ---- The case --------------------------------------------------------------------------------------------------------------------

def over_bay(i):
    """Whether a stretch of the outline is the bay's, which is open there."""
    (x0, z0), (x1, z1) = OUTLINE[i], OUTLINE[(i + 1) % COUNT]
    return z0 > 80.0 and z1 > 80.0 and max(abs(x0), abs(x1)) <= L.BAY["x"] + 0.01


def ring_at(d):
    """The outline moved in by d."""
    if d < 1e-6:
        return list(OUTLINE)
    (cx, cz), far = L.SHOULDER["at"], L.BACK[2] + 1.0
    ring = inset(OUTLINE, d)
    for i, (x, z) in enumerate(OUTLINE):
        if abs(x) > L.SHOULDER["x"] and z > L.SHOULDER["z"]:
            t = 0.93 * d / far
            ring[i] = (x + (math.copysign(cx, x) - x) * t, z + (cz - z) * t)
    return ring


def front_ring(d):
    """The outline moved in round the face, its creases' corners along the creases."""
    ring = ring_at(d)
    for name, pair in MARKS.items():
        wall, face_ = L.CREASE_FOOT[name]
        for i in pair:
            ring[i] = (ring[i][0] + (face_ - wall) * d / L.FRONT[0], ring[i][1])
    return ring


def heights():
    """The face at each corner of its rim: the creases' two corners on their own sides."""
    ring = front_ring(L.FRONT[0])
    ys = [L.face_y(*p) for p in ring]
    for raised, low in MARKS.values():
        ys[raised] = -L.bulge(ring[raised][0])
        ys[low] = ys[raised] + L.sunk(ring[low][0])
    return ys


def walls(m):
    """The walls round the case, the joint printed round them, the sockets on the foot and the power switch on the top."""
    s, whole = L.perimeter(OUTLINE)
    uv = PRINT.uv("wall", whole, L.WALL_Y[1] - L.WALL_Y[0])
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new("UVMap")
    deep = L.BAY["y"]
    rows = [(0.0, L.FRONT[1]), (0.0, L.JOINT), (L.BACK[0] * (deep - L.JOINT) / (L.BACK[1] - L.JOINT), deep), L.BACK[:2]]
    rings = [([bm.verts.new((x, y, z)) for x, z in ring_at(d)], y) for d, y in rows]
    for (a, ya), (b, yb) in zip(rings, rings[1:]):
        for i in range(COUNT):
            j = (i + 1) % COUNT
            if over_bay(i) and yb > deep:
                continue
            end = s[i] + math.dist(OUTLINE[i], OUTLINE[j])
            face_ = bm.faces.new([a[i], b[i], b[j], a[j]])
            for loop, (k, y) in zip(face_.loops, ((s[i], ya), (s[i], yb), (end, yb), (end, ya))):
                loop[layer].uv = uv(k, y - L.WALL_Y[0])
    part = new_object("walls", bm, m["case"])
    paint(part, m["case"], FOOT, within("foot"))
    paint(part, m["case"], TOP, within("top"))
    return smoothed(part, 40.0)


def case(m):
    ys, wall = heights(), L.FRONT[1]
    rows = [[(x, y + (wall - y) * t, z) for (x, z), y in zip(front_ring(d), ys)] for d, t in L.edge()]
    rim = front_ring(L.FRONT[0] + 0.5)                                            # a flat rim, so the edge's shading stops there
    edge = strip("edge", rows + [[(x, y, z) for (x, z), y in zip(rim, ys)]], m["case"], closed=True)
    paint(edge, m["case"], FACE, every)
    place = lambda d, y: [(x, L.back_y(p[0], y), z) for p, (x, z) in zip(OUTLINE, ring_at(d))]  # noqa: E731
    end = L.BACK[2] + 0.5
    rear = strip("rear", [place(end, L.DEPTH)] + [place(d, y) for d, y in L.back_edge()[::-1]], m["case"], closed=True, keep=lambda r, i: not over_bay(i))
    paint(rear, m["case"], REAR, every)
    return [smoothed(edge, 40.0), walls(m), smoothed(rear, 40.0), face(m, rim, ys)] + back(m, place(end, L.DEPTH))


def face(m, rim, ys):
    """The face: a sheet, its wings sunk below their creases."""
    sheet, sunk = Sheet(), []
    sheet.line(rim, ys, closed=True)
    for name, line in L.CREASES.items():
        raised, low = MARKS[name]
        count = len(line)
        # Two lines a little apart, meeting where the crease fades out: the raised side's, and the sunk side's.
        sides = {}
        for side, end in ((1, raised), (-1, low)):
            pts = []
            for k, (x, z) in enumerate(line):
                (x0, z0), (x1, z1) = line[max(0, k - 1)], line[min(count - 1, k + 1)]
                long, way = math.hypot(x1 - x0, z1 - z0), 1 if name == "right" else -1
                across = 0.5 * min(1, k) * side
                pts.append((x - way * (z0 - z1) / long * across, z + way * (x0 - x1) / long * across))
            sides[side] = pts + [rim[end]]
        sheet.line(sides[1], lambda x, z: -L.bulge(x))
        sheet.line(sides[-1], lambda x, z: -L.bulge(x) + L.sunk(x))
        far = 90.0 if name == "right" else -90.0
        sunk.append(sides[-1] + [(rim[low][0], -5.0), (far, -5.0), (far, line[0][1])])
    height = lambda x, z: -L.bulge(x) + (L.sunk(x) if any(inside(s, x, z) for s in sunk) else 0.0)  # noqa: E731
    sheet.fill(lambda x, z: inside(rim, x, z), height, 9.0, 0.45)
    part = sheet.build("face", lambda x, z: inside(rim, x, z), m["case"], place=lambda x, z, y: (x, y, z))
    paint(part, m["case"], FACE, every)
    return smoothed(part, 12.0)                                                  # the creases stay sharp even where they start, shallow


def back(m, ring):
    """The flat of the back: the battery lobes', the slopes down from them, and the middle's up either side of the cartridge's bay."""
    at = lambda x, top: next(i for i, p in enumerate(OUTLINE) if abs(p[0] - x) < 1e-6 and (p[1] > 50.0) == top)  # noqa: E731
    a, b = L.STEP
    y, parts = L.MID_DEPTH, []
    for way in (1, -1):
        low, high = (at(way * b, False), at(way * b, True)) if way > 0 else (at(way * b, True), at(way * b, False))
        parts.append(flat("lobe", ring[low:high + 1], m["case"], REAR, 1))
        slope = quads("slope", [([ring[at(way * a, False)], ring[at(way * b, False)], ring[at(way * b, True)], ring[at(way * a, True)]], (-way, 1, 0))], m["case"])
        paint(slope, m["case"], REAR, every)
        top = ring[at(way * L.BAY["x"], True)]
        leg = [(way * a, y, L.LIP[0][1]), ring[at(way * a, True)], top] + [(way * x, y, z) for x, z in L.LIP[::-1]]
        parts += [slope, flat("leg", leg, m["case"], REAR, 1)]
    k, n = at(a, False), at(-a, False)
    foot = ring[n:] + ring[:k + 1]
    parts.append(flat("middle", foot + [(a, y, L.LIP[0][1]), (-a, y, L.LIP[0][1])], m["case"], REAR, 1))
    return parts + bay(m)


def bay(m):
    """The cartridge's bay: its floor, its sides, and the edge of the mouth over them."""
    b, y = L.BAY, L.MID_DEPTH
    top = [(x, z) for (x, z) in OUTLINE if z > 80.0 and abs(x) <= b["x"] + 0.01]
    shrink = L.BACK[0] * (b["y"] - L.JOINT) / (L.BACK[1] - L.JOINT)
    wide = L.LIP[-1][1]                                                           # a steel plate up to where the mouth widens, the case above it
    plate = quads("plate", [([(-b["x"], b["y"], b["z"]), (b["x"], b["y"], b["z"]), (b["x"], b["y"], wide), (-b["x"], b["y"], wide)], (0, 1, 0))], m["case"])
    floor = quads("bay", [([(-b["x"], b["y"], wide), (b["x"], b["y"], wide)] + [(x, b["y"], z - shrink) for x, z in top], (0, 1, 0))], m["case"])
    sides, crown = [], next(z for x, z in L.HALF if x == b["x"] and z > 80.0)
    for way in (1, -1):
        x = way * b["x"]
        sides.append(([(x, b["y"], b["z"]), (x, y, b["z"]), (x, y, crown - L.BACK[0]), (x, b["y"], crown - shrink)], (-way, 0, 0)))
    parts = [tint(plate, m["case"], "plate"), tint(floor, m["case"], "case"), tint(quads("bay_sides", sides, m["case"]), m["case"], "case")]
    mouth = [(x, z) for x, z in L.LIP[::-1]] + [(-x, z) for x, z in L.LIP]
    under = y - 1.6
    edge = [([(x0, y, z0), (x1, y, z1), (x1, under, z1), (x0, under, z0)], (-(x0 + x1) / 2, 0, 66.0 - (z0 + z1) / 2)) for (x0, z0), (x1, z1) in zip(mouth, mouth[1:])]
    foot = ([(-b["x"], b["y"], b["z"]), (b["x"], b["y"], b["z"]), (b["x"], under, b["z"]), (-b["x"], under, b["z"])], (0, 0, 1))
    return parts + [tint(quads("mouth", edge, m["case"]), m["case"], "case"), tint(quads("slot", [foot], m["case"]), m["case"], "dark")]


# ---- The band and the panel ------------------------------------------------------------------------------------------------------

def panel_outline(grow=0.0):
    (x0, x1), (z0, z1) = L.PANEL["x"], L.PANEL["z"]
    return rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * grow, z1 - z0 + 2 * grow, L.PANEL["r"] + grow, 5)


def band(m):
    outline = L.band_outline()
    foot = [L.VISOR_Y if z > L.LEVEL_TOP else 2.6 for _, z in outline]
    rows = [[(x, y, z) for (x, z), y in zip(outline, foot)]]
    rows += [[(x, L.band_y(p[0]) + down, z) for p, (x, z) in zip(outline, inset(outline, d) if d else outline)] for d, down in L.ROUND]
    side = strip("band", rows, m["gloss"], closed=True)
    (x0, x1), (z0, z1), down = L.WINDOW["x"], L.WINDOW["z"], L.WINDOW["down"]
    top, panel, window = [(x, z) for x, _, z in rows[-1]], panel_outline(), [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]
    sheet = Sheet()
    sheet.line(top, [y for _, y, _ in rows[-1]], closed=True)
    for line in (panel, window):
        sheet.line(line, lambda x, z: -L.PROUD, closed=True)
    sheet.fill(lambda x, z: abs(x) > 42.0 and inside(top, x, z), lambda x, z: L.band_y(x), 6.0, 0.4)
    front = sheet.build("front", lambda x, z: inside(top, x, z) and not inside(window, x, z), m["gloss"], place=lambda x, z, y: (x, y, z))
    tint(side, m["gloss"], "band")
    paint(front, m["gloss"], FACE, every)
    parts = [smoothed(join([side, front], "band"), 40.0)]
    y = -L.PROUD
    well = [([(a, y, b), (c, y, d), (c, y + down, d), (a, y + down, b)], ((x0 + x1) / 2 - (a + c) / 2, 0, (z0 + z1) / 2 - (b + d) / 2)) for (a, b), (c, d) in zip(window, window[1:] + window[:1])]
    sides = tint(quads("well", well, m["gloss"]), m["gloss"], "well")
    pane = quads("pane", [([(x0, y + down, z0), (x1, y + down, z0), (x1, y + down, z1), (x0, y + down, z1)], (0, -1, 0))], m["video"])
    half = [0.5 / size for size in L.VIDEO]                                       # half a pixel inside, so that no edge wraps round
    paint(pane, m["video"], lambda co: (half[0] + (1 - 2 * half[0]) * (co.x - x0) / (x1 - x0), half[1] + (1 - 2 * half[1]) * (co.z - z0) / (z1 - z0)), every)
    return parts + [sides, pane]


# ---- The keys --------------------------------------------------------------------------------------------------------------------

def turned(points, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(x * c - z * s, x * s + z * c) for x, z in points]


def dpad(m):
    """The D-pad, its middle at its origin: flat on top with square edges, a round dish in its middle."""
    d, (x, z) = L.DPAD, L.DPAD["at"]
    outline = turned(cross(0.0, 0.0, d["arm"], d["half"]), d["turn"])
    top, r = inset(outline, 0.55), d["dish"]
    up = lambda a, b: d["top"] + 0.8 * max(0.0, 1 - (a * a + b * b) / (r * r))  # noqa: E731
    sheet = Sheet()
    sheet.line(top, up, closed=True)
    sheet.line(circle(0.0, 0.0, r, 24), up, closed=True)
    sheet.fill(lambda a, b: math.hypot(a, b) < r - 0.5, up, 1.1, 0.4)
    face_ = sheet.build("dpad", lambda a, b: inside(top, a, b), m["key"], place=lambda a, b, y: (a, y, b))
    rows = [[(a, y, b) for a, b in (inset(outline, e) if e else outline)] for e, y in ((0.0, 2.5), (0.0, d["top"] + 0.55), (0.16, d["top"] + 0.16), (0.55, d["top"]))]
    part = join([face_, strip("side", rows, m["key"], closed=True)], "dpad")
    paint(part, m["key"], view_uv("face", lambda co: co.x + x, lambda co: co.z + z), lambda c, n, kind: n.y < -0.6)
    paint(part, m["key"], PRINT.swatch("button"), lambda c, n, kind: n.y >= -0.6)
    return smoothed(part, 30.0)


def dome(name, r, side, top, m, n=28, steps=6):
    """A round key, its foot at its origin: a straight side, then a dome."""
    rows = [(r, 1.5), (r, -side)] + [(r * math.cos(math.pi / 2 * k / steps), -side - (top - side) * math.sin(math.pi / 2 * k / steps)) for k in range(1, steps)] + [(r * 0.06, -top)]
    part = solid(name, [[(q * math.cos(2 * math.pi * k / n), y, q * math.sin(2 * math.pi * k / n)) for k in range(n)] for q, y in rows], m["key"])
    return smoothed(tint(part, m["key"], "button"), 50.0)


def pin(m):
    return dome("pin", L.PINS["r"], 1.6, L.PINS["top"], m, 18, 4)


def knob(m):
    """The power switch's knob, its foot at its origin: standing 1.7 mm out of the top."""
    half, (y0, y1) = L.POWER["knob"] / 2, L.POWER["y"]
    part = box("knob", -half, half, -(y1 - y0) / 2 + 0.3, (y1 - y0) / 2 - 0.3, -1.5, 1.7, m["key"])
    bevel(part, 0.4, segments=2)
    return smoothed(tint(part, m["key"], "knob"), 40.0)


def cartridge(m):
    """The cartridge, its foot's middle at its origin: its label, set in a hollow, on its back (+y), its board below."""
    w, t, h = L.CART["size"]
    half, z0, z1 = L.CART["label"]
    outline, down = rounded(0.0, h / 2, w, h, L.CART["r"], 3), 1.1
    shell = solid("shell", [[(x, y, z) for x, z in (inset(outline, d) if d else outline)] for d, y in ((0.5, 0.0), (0.0, 0.5), (0.0, t - 0.5), (0.5, t))], m["case"])
    bmesh_back(shell, t)
    label = view_uv("label", lambda co: -co.x, lambda co: co.z)
    sheet, rim, bed = Sheet(), inset(outline, 0.5), rounded(0.0, (z0 + z1) / 2, 2 * half, z1 - z0, 2.4, 4)
    lip = [(x + (1.5 if x > 0 else -1.5), z + (1.5 if z > (z0 + z1) / 2 else -1.5)) for x, z in bed]
    for line, y in ((rim, t), (lip, t), (bed, t - down)):
        sheet.line(line, lambda x, z, y=y: y, closed=True)
    front = sheet.build("label", lambda x, z: inside(rim, x, z), m["case"], place=lambda x, z, y: (x, y, z), flip=True)
    bw, bt, bh = L.CART["board"]
    board = box("board", -bw, bw, t / 2 - bt / 2, t / 2 + bt / 2, -bh, 0.5, m["case"])
    for part in (shell, board):
        tint(part, m["case"], "cart" if part is shell else "board")
    paint(front, m["case"], label, every)
    paint(board, m["case"], label, lambda c, n, kind: abs(n.y) > 0.9)
    return smoothed(join([shell, front, board], "cart"), 35.0)


def bmesh_back(obj, y):
    """Opens a solid's end at y, for the sheet that closes it."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.y - y) < 1e-4 for v in f.verts)], context="FACES_ONLY")
    bm.to_mesh(obj.data)
    bm.free()


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

def cart_pose(f):
    (y, z), (rise, back_) = FRONT, L.TURNS
    if f < L.APPEARS or f >= L.GONE:
        return Pose(scale=HIDDEN)
    if f < rise:
        return Pose(y=y, z=z + 1.5 * math.sin(math.pi * phase(f, L.APPEARS + 8, rise)), spin=180.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, L.APPEARS, L.APPEARS + 8)))
    if f < L.DROPS:                                                               # up, turning round, then back over the top
        up = smooth(phase(f, rise, back_ + 2))
        return Pose(y=y * (1 - smooth(phase(f, back_, L.DROPS))), z=z + (HOVER - z) * up, spin=180.0 + 180.0 * smooth(phase(f, rise, L.DROPS - 2)))
    if f < L.SEATED:
        return Pose(z=HOVER * (1 - ease_in(phase(f, L.DROPS, L.SEATED))), spin=360.0)
    return Pose(z=HOVER * ease_out(phase(f, L.RISES, L.GONE - 4)), spin=360.0, scale=max(HIDDEN, 1 - ease_in(phase(f, L.GONE - 6, L.GONE))))


def timeline(f):
    across = sum(way * tap(f, f0, 6) for f0, way in L.STEPS)
    on = smooth(phase(f, L.SLIDES, L.ON - 1)) * (1 - smooth(phase(f, L.CUT, L.OFF)))
    turn = math.radians(L.DPAD["turn"])                                           # it rocks along its own arms, which lean
    poses = {"button_" + name: Pose(y=1.4 * max(tap(f, f0, 6) for f0 in presses)) for name, presses in L.SHOTS.items()}
    return dict(poses, dpad=Pose(spin=5.0 * across * math.cos(turn), pitch=-5.0 * across * math.sin(turn)), start=Pose(y=1.2 * tap(f, L.START)), knob=Pose(x=L.POWER["travel"] * on),
                cart=cart_pose(f))


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def shaded(fixed, game):
    """The shade and the light, baked where everything stands at rest; the cartridge on its own, lit for both its sides."""
    shade(fixed, fixed, reach=18.0, strength=0.6, rays=64)
    shade([game], [game], reach=12.0, strength=0.6, rays=48)
    lit(fixed, plastic, TURN, L.LEVEL)
    lit([game], lambda n: 0.5 + 0.5 * max(plastic(n), plastic((-n[0], -n[1], n[2]))), TURN)
    game.name = "cartridge"                                                       # as neutral() knows a part that turns round
    neutral(((fixed + [game], TURN),))
    evened(next(o for o in fixed if o.name == "face"))


def evened(sheet):
    """Lightens the left crease where it starts: under a pixel wide in the grid, it broke into dots there."""
    layer = sheet.data.color_attributes["Shade"]
    for p in sheet.data.polygons:
        if p.normal.y > -0.96 and p.center.x < L.DPAD["at"][0] + 8.0:
            for i in p.loop_indices:
                colour = layer.data[i].color[:3]
                layer.data[i].color = (*(c * 1.25 / max(colour) for c in colour), 1.0)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"gmaster_{name}.png")) for name in ("print", "still"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(case=printed, gloss=printed, key=printed, video=still))

    at = lambda p: Vector((p[0], L.face_y(*p), p[1]))  # noqa: E731
    select = pin(m)
    select.data.transform(Matrix.Translation(at(L.PINS["select"])))
    base = case(m) + band(m) + [select]
    parts = {"dpad": (dpad(m), Vector((L.DPAD["at"][0], 0.0, L.DPAD["at"][1]))), "start": (pin(m), at(L.PINS["start"])), "knob": (knob(m), Vector((L.POWER["off"], sum(L.POWER["y"]) / 2, 96.2)))}
    for name in ("a", "b"):
        parts["button_" + name] = (dome("button", L.AB["r"], L.AB["side"], L.AB["top"], m), at(L.AB[name]))
    for part, place in parts.values():
        part.location = place
    game = cartridge(m)
    shaded(base + [part for part, _ in parts.values()], game)
    parts["cart"] = (game, Vector((0.0, L.SEAT["y"], L.SEAT["z"])))
    for name, (part, _) in parts.items():
        part.name = part.data.name = name
    finish("gmaster", join(base, "gmaster"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Game Master", shaded=True)


if __name__ == "__main__":
    main()
