"""The console theme's Game.com system model (godot/themes/console/models/systems/gamecom.glb): Tiger's first Game.com, standing up, its
two cartridge slots towards the viewer.

Built in Blender from gamecom_layout.py's measurements, whose docstring says how they were taken. The front shell is one sheet
(relief.py): the flat of the face, the sloping edge round it, and holes for the display's shallow slope, the D-pad's well, the
dishes the keys stand in and the gutter of the three small ones, which runs out over the edge. The nose and the tail of a pen are
moulded on its charcoal band, and the stylus lies between them in its groove. Behind it is the black back shell, its right end
open for the cartridges, its edge notched for the thumb. The printing is one texture (gamecom_print.py). The light the plastic
holds is baked into its vertex colours: relief.shade's, then the way it faces, as the Supervision's (supervision.py).

The display is the `video` material: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/gamecom.mp4, drawn by gamecom_video.py), starting it again each time the clip loops (A6 Card
videos). The real one has no light, and neither has this.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (waiting in slot 1, shrunk to nothing),
ON/OFF, the D-pad, A, B, C, D and the stylus.

The `focused` clip (10 s, looping): the cartridge shows its label, turns round and slides into slot 1; ON/OFF; the stylus lifts
out of its groove, taps CARTRIDGE on the menu and goes back; the game's title, and the game played on the D-pad and the keys;
ON/OFF again, and the cartridge slides out and goes.

Three materials (case, key, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/gamecom_print.py artifacts/made-up-games artifacts/gamecom
    blender -b --factory-startup --python tools/console-models/gamecom.py -- artifacts/gamecom godot/themes/console/models/systems/gamecom.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamecom_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from ds_lite import tap  # noqa: E402
from handheld import circle, cross, stadium  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import Sheet, inside, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402
from supervision import neutral  # noqa: E402
from supervision_layout import plastic  # noqa: E402

LEVEL = 1.08                                     # how bright the light is baked: metallic paint shows a little more of it than supervision_layout's plastic
ROUGHNESS = dict(case=0.5, key=0.5, video=0.5)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
TURN = Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")


def every(c, n, kind):
    return True


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def view(name, across=lambda co: co.x, up=lambda co: co.z):
    """UVs for what is printed with the region `name`: across(co) and up(co) in the millimetres of its view."""
    x0, x1, z0, z1 = L.VIEWS[name]
    uv = PRINT.uv(name, x1 - x0, z1 - z0)
    return lambda co: uv(across(co) - x0, z1 - up(co))


FACE = view("face")
REAR = view("back", across=lambda co: -co.x)


def ring(outline, y, d=0.0):
    """An outline at a depth, moved d inwards. Rings go from the outside in, and from the back to the front."""
    return [(x, y, z) for x, z in (inset(outline, d) if d else outline)]


# ---- The front shell -------------------------------------------------------------------------------------------------

def slope(x, z):
    """How far behind the face's flat its sloping edge is at (x, z), off the right end of the flat."""
    a, b = L.half("crease", z), L.half("lip", z)
    return L.EDGE * max(0.0, (x - a) / (b - a))


def gutter():
    """The small keys' gutter, anticlockwise, with the corners where it runs over the end of the flat, and where those are."""
    path, r = [Vector(p) for p in L.GUTTER["path"]], L.GUTTER["r"]
    ways = [(b - a).normalized() for a, b in zip(path[:1] + path[:-1], path[1:2] + path[1:])]
    side = [Vector((-w.y, w.x)) * r for w in ways]
    bend = lambda k, a0: [path[k] + Vector((math.cos(a), math.sin(a))) * r for a in (math.atan2(side[k].y, side[k].x) + math.radians(a0 - 30.0 * i) for i in range(1, 6))]  # noqa: E731
    ends = bend(-1, 0.0)[::-1], bend(0, 180.0)[::-1]
    line = [p - s for p, s in zip(path, side)] + ends[0] + [p + s for p, s in zip(path, side)][::-1] + ends[1]
    out, crossed = [], []
    for a, b in zip(line, line[1:] + line[:1]):
        out.append(tuple(a))
        over = [p.x - L.half("crease", p.y) for p in (a, b)]
        if (over[0] > 0) != (over[1] > 0):
            crossed.append(tuple(a.lerp(b, over[0] / (over[0] - over[1]))))
            out.append(crossed[-1])
    return out, sorted(crossed, key=lambda p: p[1])


def dish(a, b):
    """The outline of the dish a pair of keys stands in."""
    (ax, az), (bx, bz) = a, b
    long = math.dist(a, b) + 2 * L.PILL["r"]
    return stadium((ax + bx) / 2, (az + bz) / 2, long, 2 * L.PILL["r"], math.degrees(math.atan2(bz - az, bx - ax)), 8)


def groove():
    """The stylus's groove, seen from the front: no wider than the stylus, whose dark outline is printed, as a real gap broke into dots in the grid."""
    side = L.STYLUS[1:-1]
    return [(x, L.AXIS - r) for x, r in side] + [(x, L.AXIS + r) for x, r in reversed(side)]


def front(m):
    flat, lip = L.outline("crease"), L.outline("lip")
    channel, (low, high) = gutter()
    box = [(L.BEZEL["x"][a], L.BEZEL["z"][b]) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
    holes = [box, circle(*L.DPAD["at"], L.DPAD["well"][0], 40), circle(*L.POWER["at"], L.POWER["well"], 20), groove(), channel] + [dish(*p) for p in L.PILLS]
    sheet = Sheet()
    sheet.line(lip, lambda x, z: L.EDGE, closed=True)
    # The flat's edge breaks off where the gutter crosses it.
    k = next(i for i, p in enumerate(flat) if p[0] > 0 and p[1] > high[1])
    j = next(i for i, p in enumerate(flat) if p[0] > 0 and p[1] > low[1])
    sheet.line([high] + flat[k:] + flat[:j] + [low], lambda x, z: 0.0)
    for hole in holes:
        sheet.line(hole, slope if hole is channel else lambda x, z: 0.0, closed=True)
    keep = lambda x, z: inside(lip, x, z) and not any(inside(hole, x, z) for hole in holes)  # noqa: E731
    sheet.fill(lambda x, z: keep(x, z) and inside(flat, x, z), lambda x, z: 0.0, 9.0, 0.5)
    face = sheet.build("face", keep, m["case"], place=lambda x, z, y: (x, y, z))
    parts = [face, bezel(m, box), *wells(m), *dishes(m, channel)]
    for part in parts:
        paint(part, m["case"], FACE, every)
        smoothed(part, 60.0 if part.name.startswith(("dish", "gutter")) else 24.0)
    return parts + [trough(m), *pen_ends(m)]


def capped(name, rows, mat):
    """Rings joined up, and the last one closed: a key, or a dish and its floor."""
    return join([strip(name, rows, mat, closed=True), quads("cap", [(rows[-1], (0, -1, 0))], mat)], name)


def bezel(m, box):
    (x0, x1), (z0, z1), down = L.GLASS["x"], L.GLASS["z"], L.GLASS["down"]
    pane = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    return strip("bezel", [ring(box, 0.0), ring(pane, down), ring(pane, down + 0.1, 0.4)], m["case"], closed=True)


def wells(m):
    """The D-pad's round well and ON/OFF's dish: a sloping rim, then straight down."""
    out = []
    for part, n, rows in ((L.DPAD, 40, ((L.DPAD["well"][0], 0.0), (L.DPAD["well"][1], 1.5), (L.DPAD["well"][1], 7.0))),
                          (L.POWER, 20, ((L.POWER["well"], 0.0), (L.POWER["r"] + 0.75, 1.5), (L.POWER["r"] + 0.45, 3.4)))):
        out.append(capped("well", [ring(circle(*part["at"], r, n), y) for r, y in rows], m["case"]))
    return out


def dishes(m, channel):
    """The dishes A B and C D stand in, and the small keys' gutter: soft walls down to a flat floor."""
    deep, down = L.PILL["down"], L.GUTTER["down"]
    out = [capped("dish", [ring(dish(*pair), y, d) for d, y in ((0.0, 0.0), (0.45, deep * 0.45), (1.1, deep * 0.8), (2.0, deep))], m["case"]) for pair in L.PILLS]
    rows = []
    for d, y in ((0.0, 0.0), (0.35, down * 0.5), (0.95, down * 0.9), (1.7, down)):
        rows.append([(x, slope(*rim) + y, z) for (x, z), rim in zip(inset(channel, d) if d else channel, channel)])
    return out + [capped("gutter", rows, m["case"])]


# ---- The pen: its nose and tail on the band, its groove, and the stylus between them ---------------------------------

def round_rows(stations, side, n=12, lean=lambda k, s: 0.0):
    """Half circles along x about the pen's axis, over the front (side -1) or in the back (1); lean(k, s) moves row k's points along x."""
    turn = [math.pi * i / n for i in range(n + 1)]
    return [[(x + lean(k, math.sin(a)), side * r * math.sin(a), L.AXIS + r * math.cos(a)) for a in turn] for k, (x, r) in enumerate(stations)]


def trough(m):
    rows = round_rows(L.STYLUS[1:-1], 1)
    ends = quads("ends", [(rows[0], (1, 0, 0)), (rows[-1], (-1, 0, 0))], m["case"])
    return tint(join([strip("trough", rows, m["case"]), ends], "trough"), m["case"], "groove")


def pen_end(m, stations, wall, lean):
    """The nose, or the tail: a rounded end, hollow at its mouth, which its stations end with."""
    x, r = stations[-1]
    way = 1 if stations[0][0] < x else -1
    inner = [(x, r - wall), (x - way * 3.0, r - wall)]
    rows = round_rows(stations + inner, -1, lean=lambda k, s: -way * lean * s if k >= len(stations) - 1 else 0.0)
    rows = rows if way > 0 else rows[::-1]
    body = strip("pen", rows, m["case"])
    paint(body, m["case"], FACE, every)
    dark = quads("dark", [(rows[-1] if way > 0 else rows[0], (way, 0, 0))], m["case"])
    mouth = (x - lean - 3.2, x - 0.1) if way > 0 else (x + 0.1, x + lean + 3.2)
    paint(body, m["case"], PRINT.swatch("dark"), lambda c, n, kind: mouth[0] < c.x < mouth[1] and (c - Vector((c.x, 0.0, L.AXIS))).dot(n) < 0)
    return [smoothed(body, 40.0), tint(dark, m["case"], "dark")]


def pen_ends(m):
    return pen_end(m, L.NOSE, 0.85, L.LEAN) + pen_end(m, L.TAIL, 0.6, 1.0)


def stylus(m):
    """The stylus, its writing end at its origin: a turned body with the thumb's rest scooped out of its front."""
    (a, b), low, ramp = L.REST["x"], L.REST["floor"], L.REST["ramp"]

    def top(x):
        if not a < x < b:
            return 9.0
        return low + (5.0 - low) * max(0.0, 1 - min(x - a, b - x) / ramp) ** 2
    dense = sorted({x for x, _ in L.STYLUS} | {a + 0.05, b - 0.05} | {a + ramp * k / 4 for k in range(1, 5)} | {b - ramp * k / 4 for k in range(1, 5)})
    n = 28
    rows = []
    for x in dense:
        r = L.between(L.STYLUS, x)
        rows.append([(x, -min(r * math.cos(2 * math.pi * k / n), top(x)), L.AXIS + r * math.sin(2 * math.pi * k / n)) for k in range(n)])
    part = solid("stylus", rows, m["key"])
    tint(part, m["key"], "stylus")
    paint(part, m["key"], FACE, lambda c, n, kind: n.y < -0.3)
    part.data.transform(Matrix.Translation((-L.STYLUS[-1][0], 0.0, -L.AXIS)))
    return smoothed(part, 30.0)


# ---- The back shell --------------------------------------------------------------------------------------------------

def open_end(i):
    """Which slot the stretch of the case from its corner i opens into, or None."""
    k = i - 6                                                                    # the right side's corners start here
    return 0 if 0 <= k < 4 else 1 if 5 <= k < 9 else None


def back_shell(m):
    rim, lip = L.outline("rim"), L.outline("lip")
    rows = [ring(rim, y, d) for d, y in reversed(L.BACK)] + [ring(rim, L.SLOT_Y[0]), ring(rim, L.EDGE + 0.45), ring(lip, L.EDGE)]
    cut = len(L.BACK)
    walls = strip("walls", rows, m["case"], closed=True, keep=lambda r, i: r >= cut or open_end(i) is None)
    tint(walls, m["case"], "shell")
    paint(walls, m["case"], REAR, lambda c, n, kind: n.y > 0.2)
    flat, plate = notched(inset(rim, L.BACK[-1][0]))
    rear = quads("rear", [([(x, L.DEPTH, z) for x, z in flat], (0, 1, 0))], m["case"])
    paint(rear, m["case"], REAR, every)
    return [smoothed(walls, 32.0), rear, *slots(m, rim, plate), *feet(m)]


def notched(flat):
    """The back's flat with the thumb's two notches in its right edge, and that edge along each slot."""
    out, edges, r = [], ([], []), L.NOTCH["r"]
    for i, (x, z) in enumerate(flat):
        near = next((c for c in L.NOTCH["z"] if abs(c - z) < 1.0), None) if i > 5 and x > 0 else None
        points = [(x, z)] if near is None else [(x - r * 0.9 * math.sin(math.pi * k / 8), near - r * math.cos(math.pi * k / 8)) for k in range(9)]
        out += points
        for k, (z0, z1) in enumerate(L.SLOTS):
            edges[k].extend(p for p in points if x > 0 and z0 - 1.2 < z < z1 + 1.2 and 5 < i < 16)
    return out, edges


def slots(m, rim, plate):
    """The insides of the two slots, and the back plate's edge along them."""
    faces, (front_y, back_y), end = [], L.SLOT_Y, L.HALF - L.SLOT_DEEP
    for k, (z0, z1) in enumerate(L.SLOTS):
        mouth = [p for i, p in enumerate(rim) if 5 < i < 16 and z0 - 0.01 < p[1] < z1 + 0.01]
        edge = plate[k]
        faces.append(([(end, front_y, z0)] + [(x, front_y, z) for x, z in mouth] + [(end, front_y, z1)], (0, 1, 0)))
        faces.append(([(end, back_y, z0)] + [(x, back_y, z) for x, z in edge] + [(end, back_y, z1)], (0, -1, 0)))
        faces.append(([(end, front_y, z0), (end, back_y, z0), (end, back_y, z1), (end, front_y, z1)], (1, 0, 0)))
        for (x, z), up in ((mouth[0], 1), (mouth[-1], -1)):
            side = [(x, front_y, z)] + [(x - d, y, z) for d, y in L.BACK] + [(x - L.BACK[-1][0], back_y, z), (end, back_y, z), (end, front_y, z)]
            faces.append((side, (0, 0, up)))
        faces += [([(x0, back_y, za), (x0, L.DEPTH, za), (x1, L.DEPTH, zb), (x1, back_y, zb)], (1, 0, 0) if abs(zb - za) > 0.01 else (0, 0, 1)) for (x0, za), (x1, zb) in zip(edge, edge[1:])]
    return [tint(quads("slots", faces, m["case"]), m["case"], "pit")]


def feet(m):
    r, up = L.FOOT["r"], L.FOOT["up"]
    out = []
    for x, z in L.FEET:
        rows = [[(x - r * k * math.cos(2 * math.pi * i / 14), L.DEPTH + y, z + r * k * math.sin(2 * math.pi * i / 14)) for i in range(14)] for k, y in ((1.0, 0.0), (0.85, up * 0.55), (0.5, up * 0.9), (0.1, up))]
        out.append(smoothed(tint(strip("foot", rows, m["case"], closed=True), m["case"], "shell"), 60.0))
    return out


# ---- The keys -------------------------------------------------------------------------------------------------------

def printed(part, mat, tone):
    """A key's own colour, and the face's printing where it faces the front."""
    tint(part, mat, tone)
    paint(part, mat, FACE, lambda c, n, kind: n.y < -0.6)
    return part


def placed(part, at):
    """A part built where it stands, moved to its own origin at (x, z)."""
    part.data.transform(Matrix.Translation((-at[0], 0.0, -at[1])))
    return part


def key(m, name):
    r, up, at = L.KEY["r"], L.KEY["up"], L.KEYS[name]
    part = capped("button_" + name, [ring(circle(*at, q, 28), y) for q, y in ((r, 1.5), (r, 0.55 - up), (r - 0.22, 0.2 - up), (r - 0.75, -up))], m["key"])
    return smoothed(placed(printed(part, m["key"], "key"), at), 40.0)


def power(m):
    r, down, at = L.POWER["r"], L.POWER["down"], L.POWER["at"]
    part = capped("power", [ring(circle(*at, q, 20), y) for q, y in ((r, 2.3), (r, down + 0.5), (r - 0.25, down + 0.1), (r - 1.1, down - 0.3), (0.6, down - 0.4))], m["key"])
    return smoothed(placed(tint(part, m["key"], "teal"), at), 50.0)


def small_keys(m):
    out = []
    for name, (x, z, slant) in L.TEALS.items():
        line, top = stadium(x, z, L.TEAL["length"], L.TEAL["width"], slant), -L.TEAL["up"]
        part = capped(name, [ring(line, y, d) for d, y in ((0.0, 1.5), (0.0, top + 0.6), (0.3, top + 0.2), (0.85, top))], m["key"])
        out.append(smoothed(tint(part, m["key"], "teal"), 50.0))
    return out


def dpad(m):
    """The round D-pad: its skirt, its flat, and the cross and the dome raised on it."""
    d, at = L.DPAD, L.DPAD["at"]
    up, (wide, mid, flat) = d["up"], d["disc"]
    disc = capped("disc", [ring(circle(*at, r, 40), y) for r, y in ((wide, 5.4), (wide, 0.4), (mid, 0.8 - up), (flat, -up))], m["key"])
    c, s = math.cos(math.radians(d["turn"])), math.sin(math.radians(d["turn"]))
    line = [(at[0] + x * c - z * s, at[1] + x * s + z * c) for x, z in cross(0.0, 0.0, d["half"], d["arm"])]
    raised = capped("cross", [ring(line, y, i) for i, y in ((0.0, 0.1 - up), (0.55, -0.55 - up))], m["key"])
    dome = capped("dome", [ring(circle(*at, d["dome"] * k, 20), -up - y) for k, y in ((1.0, 0.5), (0.92, 0.8), (0.7, 1.15), (0.4, 1.4), (0.12, 1.5))], m["key"])
    return smoothed(placed(printed(join([disc, raised, dome], "dpad"), m["key"], "disc"), at), 40.0)


# ---- The cartridge --------------------------------------------------------------------------------------------------

def cartridge(m):
    """Its middle at its origin, its label on its back and its outer end to the right, as it lies in its slot."""
    c = L.CART
    (y0, y1), (rail, step), mid = c["thick"], c["rail"], sum(c["thick"]) / 2
    x, z = c["long"] / 2, c["wide"] / 2

    def block(half, ya, yb, end):
        line = [(end, -half + 1.2), (end, half - 1.2), (end - 1.2, half), (-x + 0.6, half), (-x, half - 0.6), (-x, -half + 0.6), (-x + 0.6, -half), (end - 1.2, -half)]
        return solid("block", [ring(line, y - mid, d) for d, y in ((0.6, ya), (0.0, ya + 0.6), (0.0, yb - 0.6), (0.6, yb))], m["case"])
    part = join([block(z - rail, y0, step + 0.7, x - 0.4), block(z, step, y1, x)], "cartridge")
    label = PRINT.uv("label", c["wide"], c["long"])
    end = PRINT.uv("end", *L.CART_END)
    tint(part, m["case"], "cart")
    paint(part, m["case"], lambda co: label(co.z + z, x - co.x), lambda c_, n, kind: n.y > 0.9)
    paint(part, m["case"], lambda co: end(co.z + z, co.y + L.CART_END[1] / 2), lambda c_, n, kind: n.x > 0.9 and c_.x > x - 0.1)
    return smoothed(part, 30.0)


def pane(m):
    (x0, x1), (z0, z1), y = L.GLASS["x"], L.GLASS["z"], L.GLASS["down"] - 0.02
    part = quads("pane", [([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, -1, 0))], m["video"])
    paint(part, m["video"], lambda co: ((co.x - x0) / (x1 - x0), (co.z - z0) / (z1 - z0)), every)
    return part


# ---- The focused clip ----------------------------------------------------------------------------------------------

OUT = 56.0                                       # how far right of its seat the cartridge waits: wholly out of its slot
HELD = dict(spin=37.0, roll=-129.0)              # how the stylus is held: its point up, to the left and into the display


def cartridge_pose(f):
    if f < L.APPEARS or f >= L.GONE:
        return Pose(scale=HIDDEN)
    if f < L.TURNS:
        return Pose(x=OUT, spin=180.0, roll=90.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, L.APPEARS, L.APPEARS + 8)))
    if f < L.FLIPPED:
        t = smooth(phase(f, L.TURNS, L.FLIPPED))
        return Pose(x=OUT, spin=180.0 + 180.0 * t, roll=90.0 * (1 - t))
    if f < L.RISES:
        return Pose(x=OUT * (1 - ease_in(phase(f, L.FLIPPED, L.SEATED))), spin=360.0)
    return Pose(x=OUT * ease_out(phase(f, L.RISES, L.RISES + 10)), spin=360.0, scale=max(HIDDEN, 1 - ease_in(phase(f, L.GONE - 8, L.GONE))))


def stylus_pose(f):
    """Out of the groove, over the menu's CARTRIDGE, a tap, and back."""
    if f <= L.LIFTS or f >= L.BACK_IN:
        return Pose()
    (x, z), clear = L.on_glass(*L.ICON), Vector((0.0, -16.0, 0.0))
    touch = Vector((x - L.STYLUS[-1][0], L.GLASS["down"] + 0.2, z - L.AXIS))
    lift = smooth(phase(f, L.LIFTS, L.LIFTS + 5)) * (1 - smooth(phase(f, L.BACK_IN - 5, L.BACK_IN)))
    there = smooth(phase(f, L.LIFTS + 4, L.OVER)) * (1 - smooth(phase(f, L.LEAVES, L.BACK_IN - 4)))
    down = smooth(phase(f, L.TOUCH - 3, L.TOUCH)) * (1 - smooth(phase(f, L.TOUCH + 2, L.LEAVES)))
    over = touch + Vector((0.0, -9.0 * (1 - down), 0.0))
    at = (clear * lift).lerp(over, there) + Vector((0.0, -14.0 * math.sin(math.pi * there), 0.0))
    return Pose(*at, spin=HELD["spin"] * there, roll=HELD["roll"] * there)


def steered(f):
    """How far the D-pad is pushed, to the right."""
    return sum(way * smooth(phase(f, a - 3, a)) * (1 - smooth(phase(f, b, b + 3))) for a, b, way in L.STEPS)


def timeline(f):
    poses = {"button_" + name: Pose(y=1.2 * max(tap(f, f0) for f0 in presses)) for name, presses in L.SHOTS.items()}
    return dict(poses, dpad=Pose(spin=5.0 * steered(f)), power=Pose(y=0.8 * max(tap(f, L.ON), tap(f, L.OFF))), cartridge=cartridge_pose(f), stylus=stylus_pose(f))


# ---- Main ----------------------------------------------------------------------------------------------------------

def lighted(parts, cart):
    """The shade and the light, baked where everything stands at rest."""
    turn = TURN.to_3x3()
    shade(parts, parts, reach=16.0, strength=0.6, rays=64)
    shade([cart], [cart], reach=10.0, strength=0.5, rays=48)
    lit(parts, plastic, turn, LEVEL)
    lit([cart], lambda n: 0.5 + 0.5 * max(plastic(n), plastic((-n[0], -n[1], n[2]))), turn)
    neutral(((parts + [cart], turn),))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    print_, still = (bpy.data.images.load(os.path.join(images, f"gamecom_{name}.png")) for name in ("print", "still"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(case=print_, key=print_, video=still))

    fixed = front(m) + back_shell(m) + small_keys(m) + [pane(m)]
    moving = {"button_" + name: (key(m, name), at) for name, at in L.KEYS.items()}
    moving.update(power=(power(m), L.POWER["at"]), dpad=(dpad(m), L.DPAD["at"]), stylus=(stylus(m), (L.STYLUS[-1][0], L.AXIS)))
    for part, (x, z) in moving.values():
        part.location = (x, 0.0, z)
    cart = cartridge(m)
    lighted(fixed + [part for part, _ in moving.values()], cart)
    parts = {name: (part, Vector((x, 0.0, z))) for name, (part, (x, z)) in moving.items()}
    z0, z1 = L.SLOTS[L.SLOT]
    parts["cartridge"] = (cart, Vector((L.HALF - 0.9 - L.CART["long"] / 2, sum(L.CART["thick"]) / 2, (z0 + z1) / 2)))
    for name, spec in parts.items():
        spec[0].name = spec[0].data.name = name
    finish("gamecom", join(fixed, "gamecom"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Game.com", shaded=True)


if __name__ == "__main__":
    main()
