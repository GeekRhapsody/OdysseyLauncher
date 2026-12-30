"""The console theme's Mega Duck system model (godot/themes/console/models/systems/megaduck.glb): Welback's white Mega Duck WG-108,
standing up.

Built in Blender from megaduck_layout.py's measurements, whose docstring says how they were taken. The face is one sheet (relief.py) with
holes for the lens, the D-pad, B and A, the trough SELECT and START lie in, the speaker's hollows and the long one along the top; the
walls are the case's outline carried round its front edge, over the seam and round its back edge, with the cartridge's bay cut out of the
top of the back. The lens is its own sheet, and its window goes down to the display. In each side is a wheel in its slate surround;
the power knob is a ball that slides along the top. The sockets, the seam's ends, the battery door and the screws are printed
(megaduck_print.py). The light the plastic holds is baked into its vertex colours, as the Game.com's and the Supervision's.

The display is the `video` material: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/megaduck.mp4, drawn by megaduck_video.py), starting it again each time the clip loops (A6 Card videos). It
has no light. The BATTERY light stays dark, as in owners' photographs of a running one.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (waiting in the bay, shrunk to nothing), the knob,
the D-pad, B, A and START.

The `focused` clip (10 s, looping): the cartridge (a made-up game) shows its label, turns round and drops into the bay; the knob slides to
ON; the Mega Duck name comes up, which is the cartridge's own doing, as the console has no start-up of its own; the game's title, START,
and the game played with B, A and the D-pad; then OFF, and the cartridge rises out and goes.

Four materials (case, lens, key, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/megaduck_print.py artifacts/made-up-games artifacts/megaduck
    blender -b --factory-startup --python tools/console-models/megaduck.py -- artifacts/megaduck godot/themes/console/models/systems/megaduck.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import megaduck_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from ds_lite import tap  # noqa: E402
from handheld import circle, stadium  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import Sheet, inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402
from supervision import neutral  # noqa: E402
from supervision_layout import plastic  # noqa: E402

LEVEL = 1.0                                      # how bright the light is baked
ROUGHNESS = dict(case=0.5, lens=0.35, key=0.4, video=0.5)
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


def ring(outline, y, d=0.0):
    """An outline at a depth, moved d inwards. Rings go from the outside in, and from the back to the front."""
    return [(x, y, z) for x, z in (inset(outline, d) if d else outline)]


def capped(name, rows, mat):
    """Rings joined up, and the last one closed: a key, or a hollow and its floor."""
    return join([strip(name, rows, mat, closed=True), quads("cap", [(rows[-1], (0, -1, 0))], mat)], name)


# ---- The case --------------------------------------------------------------------------------------------------------

def quarter(r, n=5):
    """A quarter round: (how far in, how far from the wall's end), from the wall to the flat."""
    return [(r * (1 - math.cos(a)), r * math.sin(a)) for a in (math.pi / 2 * k / n for k in range(n + 1))]


def in_bay(x, z):
    return abs(x) < L.BAY["half"] - 0.01 and z > L.BAY["bottom"]


def walls(m):
    front, back, (s0, s1) = L.FRONT, L.BACK, L.SEAM
    line = L.OUTLINE
    rows = [[(x, L.depth(z) - back["r"] + up, z) for x, z in inset(line, back["draft"] + d)] for d, up in reversed(quarter(back["r"]))]
    first = len(rows)                                                            # from here on the bay's end has a wall: the floor's edge and all before it
    rows += [ring(line, L.BAY["floor"], 0.08), ring(line, s1), ring(line, (s0 + s1) / 2, 0.16), ring(line, s0)]
    rows += [ring(line, front["r"] - up, front["draft"] + d) for d, up in quarter(front["r"])]
    n = len(line)
    part = strip("walls", rows, m["case"], closed=True, keep=lambda r, i: r >= first or not in_bay((line[i][0] + line[(i + 1) % n][0]) / 2, line[i][1]))
    tint(part, m["case"], "shell")
    paint(part, m["case"], FACE, lambda c, n, kind: n.y < -0.35)
    paint(part, m["case"], view("back", across=lambda co: -co.x), lambda c, n, kind: n.y > 0.75)
    for name, way in (("right", 1), ("left", -1)):
        paint(part, m["case"], view(name, across=lambda co: co.y), lambda c, n, kind, way=way: n.x * way > 0.6)
    for name, way in (("top", 1), ("bottom", -1)):
        paint(part, m["case"], view(name, up=lambda co: co.y), lambda c, n, kind, way=way: n.z * way > 0.6)
    return [smoothed(part, 38.0), rear(m, rows[0]), bay(m)]


def rear(m, edge):
    """The back's flat, with the bay's three sides cut out of its top."""
    b = L.BAY
    out = []
    for k, (x, y, z) in enumerate(edge):
        x1, _, z1 = edge[(k + 1) % len(edge)]
        out.append((x, y, z))
        if z > 140.0 and z1 > 140.0:
            for wall in (b["half"], -b["half"]):
                if x > wall > x1:
                    top = z + (z1 - z) * (x - wall) / (x - x1)
                    corner = [(wall, L.depth(h), h) for h in (top, b["bottom"])]
                    out += corner if wall > 0 else corner[::-1]
    out = [p for p in out if not in_bay(p[0], p[2]) or p[2] <= b["bottom"]]
    part = quads("rear", [(out, (0, 1, 0))], m["case"])
    return paint_all(part, m["case"], view("back", across=lambda co: -co.x))


def paint_all(part, mat, uv):
    paint(part, mat, uv, every)
    return part


def bay(m):
    """Its floor, its sides and the opening at its bottom, where the cartridge goes on down."""
    b, line = L.BAY, [p for p in L.OUTLINE if in_bay(*p) or abs(abs(p[0]) - L.BAY["half"]) < 0.01 and p[1] > 140]
    x, y, low, lip = b["half"], b["floor"], b["bottom"], b["lip"]
    ends = [(line[0][0], line[0][1] - 0.08)] + [(u, v - 0.08) for u, v in line[1:]]
    floor = quads("floor", [([(-x, y, low), (x, y, low)] + [(u, y, v) for u, v in ends], (0, 1, 0))], m["case"])
    high = ends[0][1]
    edge = [(L.depth(high) - L.BACK["r"] + up, high + 0.08 - L.BACK["draft"] - d) for d, up in quarter(L.BACK["r"])]
    sides = quads("sides", [([(way * x, y, low), (way * x, y, high)] + [(way * x, v, h) for v, h in edge] + [(way * x, L.depth(low), low)], (-way, 0, 0)) for way in (1, -1)], m["case"])
    for part in (floor, sides):
        tint(part, m["case"], "shell")
    end = quads("lip", [([(-x, lip, low), (x, lip, low), (x, L.depth(low), low), (-x, L.depth(low), low)], (0, 0, 1))], m["case"])
    hole = quads("hole", [([(-x, y, low), (x, y, low), (x, lip, low), (-x, lip, low)], (0, 0, 1))], m["case"])
    return join([floor, sides, tint(end, m["case"], "shell"), tint(hole, m["case"], "dark")], "bay")


# ---- The face ---------------------------------------------------------------------------------------------------------

def well_line():
    """The D-pad's hole: round, with a bay for each of its four fingers."""
    d, (cx, cz) = L.DPAD, L.DPAD["at"]
    r, far, wide = d["disc"] + d["gap"], d["nub"][1] - d["r"], d["r"] + d["gap"]
    out = []
    for k in range(120):
        a = 2 * math.pi * k / 120
        q = (a + math.pi / 4) % (math.pi / 2) - math.pi / 4
        s, c = abs(math.sin(q)), math.cos(q)
        if far * s < wide:                                                    # the ray meets the finger's round end, or its side
            end = far * c + math.sqrt(wide * wide - (far * s) ** 2)
            reach = end if end * c >= far else wide / s
        else:
            reach = 0.0
        reach = max(r, reach)
        out.append((cx + reach * math.cos(a), cz + reach * math.sin(a)))
    return out


def trough_line():
    """The bent trough SELECT and START lie in, anticlockwise."""
    path, r = [Vector(p) for p in L.TROUGH["path"]], L.TROUGH["r"]
    first, last = (path[1] - path[0]).normalized(), (path[2] - path[1]).normalized()
    a0, a1 = math.atan2(first.y, first.x), math.atan2(last.y, last.x)
    mid = (first + last).normalized()
    side = Vector((-mid.y, mid.x)) * r
    turn = lambda p, a: tuple(p + Vector((math.cos(a), math.sin(a))) * r)  # noqa: E731
    return ([tuple(path[1] - side)] + [turn(path[2], a1 - math.pi / 2 + math.pi * k / 10) for k in range(11)] + [tuple(path[1] + side)]
            + [turn(path[0], a0 + math.pi / 2 + math.pi * k / 10) for k in range(11)])


def hollows():
    """The speaker's five and the long one over the lens: (outline, how deep)."""
    out = [(stadium(x, z, length, width, L.SPEAKER_SLANT, 8), 0.7) for x, z, length, width in L.SPEAKER]
    (x0, x1), z, r = L.RIDGE["x"], L.RIDGE["z"], L.RIDGE["r"]
    return out + [(stadium((x0 + x1) / 2, z, x1 - x0 + 2 * r, 2 * r, 0.0, 8), 0.4)]


def face(m):
    flat = inset(L.OUTLINE, L.FRONT["draft"] + L.FRONT["r"])
    lens = inset(L.LENS, -1.1)
    keys = [circle(x, z, L.BUTTON["r"] + L.BUTTON["gap"], 32) for x, z in L.BUTTONS.values()]
    trough, pad, dips = trough_line(), well_line(), hollows()
    holes = [lens, trough, pad] + keys + [line for line, _ in dips]
    sheet = Sheet()
    for line in [flat] + holes:
        sheet.line(line, lambda x, z: 0.0, closed=True)
    for line in [pad] + keys:                                                   # keeps the shade they cast close to them
        for d in (-0.8, -1.9):
            sheet.line(inset(line, d), lambda x, z: 0.0, closed=True)
    keep = lambda x, z: inside(flat, x, z) and not any(inside(hole, x, z) for hole in holes)  # noqa: E731
    sheet.fill(keep, lambda x, z: 0.0, 6.0, 0.5)
    parts = [sheet.build("face", keep, m["case"], place=lambda x, z, y: (x, y, z))]
    parts.append(strip("halo", [ring(lens, 0.0), ring(L.LENS, 0.12, -0.75), ring(L.LENS, 0.4, -0.3), ring(L.LENS, 0.42)], m["case"], closed=True))
    parts += [capped("hollow", [ring(line, y, d) for d, y in ((0.0, 0.0), (0.3, 0.1), (0.75, down * 0.75), (1.1, down))], m["case"])
              for line, down in dips + [(trough, L.TROUGH["down"])]]
    for part in parts:
        smoothed(paint_all(part, m["case"], FACE), 50.0)
    parts += [tint(strip("well", [ring(line, 0.0), ring(line, 0.35, 0.12), ring(line, 3.0, 0.14)], m["case"], closed=True), m["case"], "groove") for line in [pad] + keys]
    return parts


def lens(m):
    (x0, x1), (z0, z1), down = L.WINDOW["x"], L.WINDOW["z"], L.WINDOW["down"]
    box, y = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.05
    sheet = Sheet()
    sheet.line(inset(L.LENS, 0.35), lambda x, z: y, closed=True)
    sheet.line(box, lambda x, z: y, closed=True)
    keep = lambda x, z: inside(L.LENS, x, z) and not inside(box, x, z)  # noqa: E731
    glass = sheet.build("lens", keep, m["lens"], place=lambda x, z, h: (x, h, z))
    rim = strip("rim", [ring(L.LENS, 0.42), ring(L.LENS, 0.2), ring(L.LENS, y, 0.35)], m["lens"], closed=True)
    frame = strip("frame", [ring(box, y), ring(box, down)], m["lens"], closed=True)
    pane = quads("pane", [([(x0, down, z0), (x1, down, z0), (x1, down, z1), (x0, down, z1)], (0, -1, 0))], m["video"])
    paint(pane, m["video"], lambda co: ((co.x - x0) / (x1 - x0), (co.z - z0) / (z1 - z0)), every)
    return [paint_all(join([glass, smoothed(rim, 60.0)], "lens"), m["lens"], FACE), tint(frame, m["lens"], "lens"), pane]


# ---- The wheels in its sides ------------------------------------------------------------------------------------------

def slot_line(count):
    """The slot in a wheel's surround, from its middle, at the same angles as the surround's own rings."""
    w, h = (v / 2 for v in L.WHEEL["slot"])
    out = []
    for k in range(count):
        a = 2 * math.pi * k / count
        reach = (abs(math.cos(a) / w) ** 6 + abs(math.sin(a) / h) ** 6) ** (-1 / 6)
        out.append((reach * math.cos(a), reach * math.sin(a)))
    return out


def wheel(m, way):
    """A wheel in its slate surround, in the right side (way 1) or the left (-1)."""
    w, n = L.WHEEL, 44
    (y0, z0), (ry, rz) = w["at"], w["foot"]
    slot = slot_line(n)

    def row(points, out):
        return [(way * (out(z) if callable(out) else L.WAIST + out), y0 + y, z0 + z) for y, z in points]
    rows = [row([(ry * math.cos(2 * math.pi * k / n), rz * math.sin(2 * math.pi * k / n)) for k in range(n)], lambda z: L.half(z0 + z) - 0.8)]
    for k, out in w["rows"]:
        t = max(0.0, (0.75 - k) / 0.75)                                        # from the ellipse towards the slot's own shape
        rows.append(row([((ry * k * math.cos(2 * math.pi * i / n)) * (1 - t) + 1.35 * slot[i][0] * t, (rz * k * math.sin(2 * math.pi * i / n)) * (1 - t) + 1.15 * slot[i][1] * t)
                         for i in range(n)], lambda z, out=out, k=k: max(L.WAIST + out, L.half(z0 + z) + 0.3) if k > 0.9 else L.WAIST + out))
    rows += [row(slot, w["lip"]), row([(y * 0.94, z * 0.97) for y, z in slot], w["lip"] - 0.7)]
    ring_ = tint(strip("surround", rows[::way], m["key"], closed=True), m["key"], "ring")
    inner = [row([(y * 0.94, z * 0.97) for y, z in slot], w["lip"] - 0.7), row([(y * 0.92, z * 0.96) for y, z in slot], w["floor"])]
    # The floor starts at a corner of the slot: quads() takes its way from the first three points, and the long sides' are in line.
    dark = join([strip("slot", inner[::way], m["key"], closed=True), quads("floor", [(inner[1][8:] + inner[1][:8], (way, 0, 0))], m["key"])], "slot")
    return [smoothed(ring_, 50.0), tint(dark, m["key"], "dark"), gear(m, way)]


def gear(m, way):
    """The wheel itself: the part of its knurled edge that shows in the slot."""
    g, (_, z0) = L.WHEEL["gear"], L.WHEEL["at"]
    r, (ya, yb) = g["r"], g["thick"]
    middle = L.WAIST + g["out"] - r
    points = []
    for k in range(-13, 14):
        a = math.radians(2.4 * k)
        q = r - (0.0 if k % 2 else 0.25)
        points.append((way * (middle + q * math.cos(a)), z0 + q * math.sin(a)))
    rows = [[(x, y, z) for x, z in points] for y in (ya, yb)]
    edge = strip("gear", rows[::-way], m["key"])
    discs = quads("discs", [([(way * middle, y, z0)] + [(x, y, z) for x, z in points], (0, face, 0)) for y, face in ((ya, -1), (yb, 1))], m["key"])
    return tint(join([edge, discs], "gear"), m["key"], "pit")


# ---- The keys ---------------------------------------------------------------------------------------------------------

def placed(part, at):
    """A part built where it stands, moved to its own origin at (x, z)."""
    part.data.transform(Matrix.Translation((-at[0], 0.0, -at[1])))
    return part


def button(m, name):
    b, at = L.BUTTON, L.BUTTONS[name]
    r, up = b["r"], b["up"]
    rows = [ring(circle(*at, q, 32), y) for q, y in ((r, 2.5), (r, -0.45), (r - 0.2, -0.95), (r * 0.86, -up * 0.62), (r * 0.66, -up * 0.83), (r * 0.4, -up * 0.95), (r * 0.12, -up))]
    return smoothed(placed(tint(capped("button_" + name, rows, m["key"]), m["key"], "turquoise"), at), 50.0)


def dpad(m):
    """The hollowed disc and the four fingers standing out of it."""
    d, at = L.DPAD, L.DPAD["at"]
    r, (near, far) = d["disc"], d["nub"]
    disc = capped("disc", [ring(circle(*at, q, 40), y) for q, y in ((r, 2.5), (r, 0.1), (r - 0.35, -0.2), (r * 0.8, 0.1), (r * 0.55, 0.5), (r * 0.25, 0.75))], m["key"])
    parts = [disc]
    for k in range(4):
        a = math.pi / 2 * k
        x, z = at[0] + (near + far) / 2 * math.cos(a), at[1] + (near + far) / 2 * math.sin(a)
        line = stadium(x, z, far - near, 2 * d["r"], 90.0 * k, 7)
        rows = [ring(line, y, i) for i, y in ((0.0, 2.2), (0.0, -d["up"] * 0.35), (0.25, -d["up"] * 0.62), (0.8, -d["up"] * 0.85), (1.6, -d["up"] * 0.97), (2.4, -d["up"]))]
        parts.append(capped("finger", rows, m["key"]))
    return smoothed(placed(tint(join(parts, "dpad"), m["key"], "turquoise"), at), 50.0)


def pill(m, name):
    p, (x, z, slant) = L.PILL, L.PILLS[name]
    line = stadium(x, z, p["length"], p["width"], slant, 6)
    rows = [ring(line, y, d) for d, y in ((0.0, 2.0), (0.0, 0.2), (0.3, -p["up"] * 0.4), (0.8, -p["up"] * 0.85), (1.2, -p["up"]))]
    return smoothed(placed(tint(capped(name, rows, m["key"]), m["key"], "slate"), (x, z)), 50.0)


def knob(m):
    r = L.KNOB["r"]
    profile = [(r * math.cos(a), r * math.sin(a)) for a in (math.radians(-20 + 110 * k / 9) for k in range(9))] + [(0.0, r)]
    return smoothed(tint(lathe("knob", profile, m["key"], 24), m["key"], "ring"), 60.0)


# ---- The cartridge ------------------------------------------------------------------------------------------------------

def cartridge(m):
    """Its middle at its origin, its label on its back."""
    c = L.CART
    x, y, z = c["wide"] / 2, c["thick"] / 2, c["tall"] / 2
    line = [(-x + 1.2, -z), (x - 1.2, -z), (x, -z + 1.2), (x, z - 1.2), (x - 1.2, z), (-x + 1.2, z), (-x, z - 1.2), (-x, -z + 1.2)]
    body = tint(solid("cartridge", [ring(line, v, d) for d, v in ((0.6, y), (0.0, y - 0.6), (0.0, -y + 0.6), (0.6, -y))], m["case"]), m["case"], "cart")
    label = PRINT.uv("label", c["wide"], c["tall"])
    paint(body, m["case"], lambda co: label(x - co.x, z - co.z), lambda c_, n, kind: n.y > 0.9)
    wide, long, thick = c["tongue"]
    board = [(-wide / 2, -z - long), (wide / 2, -z - long), (wide / 2, -z + 1.0), (-wide / 2, -z + 1.0)]
    tongue = tint(solid("board", [ring(board, thick / 2), ring(board, -thick / 2)], m["case"]), m["case"], "pit")
    pins = [([(u - 0.8, way * (thick / 2 + 0.05), h) for u, h in ((k * 2.54, -z - long + 0.6), (k * 2.54 + 1.6, -z - long + 0.6), (k * 2.54 + 1.6, -z), (k * 2.54, -z))], (0, way, 0))
            for k in (i - 8.5 for i in range(18)) for way in (1, -1)]
    return smoothed(join([body, tongue, tint(quads("pins", pins, m["case"]), m["case"], "gold")], "cartridge"), 30.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

ABOVE = 64.0                                     # how far over its seat the cartridge waits: clear of the top


def cartridge_pose(f):
    if f < L.APPEARS or f >= L.GONE:
        return Pose(scale=HIDDEN)
    if f < L.TURNS:
        return Pose(z=ABOVE, spin=180.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, L.APPEARS, L.APPEARS + 9)))
    if f < L.FLIPPED:
        return Pose(z=ABOVE, spin=180.0 + 180.0 * smooth(phase(f, L.TURNS, L.FLIPPED)))
    if f < L.RISES:
        return Pose(z=ABOVE * (1 - ease_in(phase(f, L.FLIPPED, L.SEATED))), spin=360.0)
    return Pose(z=ABOVE * ease_out(phase(f, L.RISES, L.RISES + 13)), spin=360.0, scale=max(HIDDEN, 1 - ease_in(phase(f, L.GONE - 8, L.GONE))))


def timeline(f):
    poses = {"button_" + name: Pose(y=1.3 * max(tap(f, f0, 4) for f0 in presses)) for name, presses in L.SHOTS.items()}
    slid = smooth(phase(f, L.ON - 5, L.ON)) * (1 - smooth(phase(f, L.OFF - 5, L.OFF)))
    return dict(poses, cartridge=cartridge_pose(f), knob=Pose(x=L.KNOB["travel"] * slid), dpad=Pose(spin=-4.0 * tap(f, L.LEFT, 5)), start=Pose(y=0.6 * tap(f, L.START, 3)))


# ---- Main --------------------------------------------------------------------------------------------------------------

def lighted(parts, cart):
    """The shade and the light, baked where everything stands at rest."""
    turn = TURN.to_3x3()
    shade(parts, parts, reach=14.0, strength=0.65, rays=64)
    shade([cart], [cart], reach=10.0, strength=0.5, rays=48)
    lit(parts, plastic, turn, LEVEL)
    lit([cart], lambda n: 0.5 + 0.5 * max(plastic(n), plastic((-n[0], -n[1], n[2]))), turn)
    neutral(((parts + [cart], turn),))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    print_, still = (bpy.data.images.load(os.path.join(images, f"megaduck_{name}.png")) for name in ("print", "still"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(case=print_, lens=print_, key=print_, video=still))

    select = pill(m, "select")
    select.data.transform(Matrix.Translation((L.PILLS["select"][0], 0.0, L.PILLS["select"][1])))
    fixed = walls(m) + face(m) + lens(m) + wheel(m, 1) + wheel(m, -1) + [select]
    moving = {"button_" + name: (button(m, name), Vector((x, 0.0, z))) for name, (x, z) in L.BUTTONS.items()}
    moving.update(dpad=(dpad(m), Vector((L.DPAD["at"][0], 0.0, L.DPAD["at"][1]))), start=(pill(m, "start"), Vector((L.PILLS["start"][0], 0.0, L.PILLS["start"][1]))),
                  knob=(knob(m), Vector(L.KNOB["at"])))
    for part, at in moving.values():
        part.location = at
    cart = cartridge(m)
    lighted(fixed + [part for part, _ in moving.values()], cart)
    parts = dict(moving, cartridge=(cart, Vector((0.0, *L.CART["seat"]))))
    for name, (part, _) in parts.items():
        part.name = part.data.name = name
    finish("megaduck", join(fixed, "megaduck"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Mega Duck", shaded=True)


if __name__ == "__main__":
    main()
