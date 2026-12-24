"""The console theme's NES system model (godot/themes/console/models/systems/nes.glb): the front-loading Nintendo
Entertainment System and its controller.

Built in Blender from nes_layout.py's measurements, whose docstring says what the console's shapes are and how they were
measured. The upper shell is one skin: a sheet drawn flat in (x, s), s the way along its profile up the front, over the top
and down the back, so the door's opening, which runs over the front's edge, and the band's slot are plain cuts in it; its
ends close it, their edges rounded. The base is four sheets (front, back, ends) between rounded corners, with the ports,
the buttons, the sockets' recesses, the strap's channels, the vents and the screw holes cut into them. The band is a skin
of its own with grooves across it, the louvres between its two ends. Behind the door are the sill, the tray and the dark
chamber. The controller is nes_pad.py's, its cable to its plug (plugs.py's) in port 1. The printing is one texture
(nes_print.py's). The launcher draws no shadows, so what the gaps and hollows hold is baked into the vertex colours
(relief.shade).

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH; then the model spec's
fit) holding the set; the set holding the door (on its pin), the tray (on the pin at its back) and, riding it, the
cartridge (shrunk to nothing in its place at rest), POWER and RESET, the red light (lit and unlit, swapped by depth), and
the controller's cross, START, B and A.

The `focused` clip (8 s, looping), the NES's way: the door flips up on its pin until its top plate stands up and its face
lies level over the sill, its lettering up; the cartridge slides in under it onto the tray, label up, and is pressed down
with it; the door shuts; POWER latches in and the light comes on; START, then the cross rocks while B and A fire; RESET;
POWER again and the light goes out; the door flips up, the tray comes up, the cartridge slides out and goes, and the door
shuts.

Two materials (case, gloss) and one 1024² texture, within the system model budget. Run from the repo root:

    python tools/console-models/nes_print.py artifacts/nes
    blender -b --factory-startup --python tools/console-models/nes.py -- artifacts/nes godot/themes/console/models/systems/nes.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nes_layout as L  # noqa: E402
import nes_pad  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import curve, finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, box, join, material, new_object  # noqa: E402
from nes_kit import ATLAS, CutSheet, coloured_as, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

TILT_YAW = -15.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 32.0    # degrees about the horizontal: the top tips up towards the viewer
ROUGHNESS = dict(case=0.6, gloss=0.32)
SINK = 1.0           # how far the light not shown sinks
SMOOTH = 20.0        # degrees: an edge sharper than this stays sharp

FRONT, BACK, UP, RIGHT, LEFT = (0, -1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), (-1, 0, 0)


# ---- The upper shell's skin: a place along its profile, s, and a height off it ---------------------------------------

Z0, Z1, LEAN, R = L.UPPER["bottom"], L.UPPER["top"], L.UPPER["lean"], L.UPPER["corner"]
WALL = math.hypot(LEAN, Z1 - Z0)
TILT = math.atan2(LEAN, Z1 - Z0)                            # how far the front leans back
BEND = math.pi / 2 - TILT                                  # how far the skin turns over an edge
CUT = R * math.tan(BEND / 2)                               # from the corner two faces would meet at to the rounding
S1 = WALL - CUT                                            # where the front's rounding starts and ends
S2 = S1 + R * BEND
S3 = S2 + L.DEPTH - 2 * LEAN - 2 * CUT                     # and the back's
S4 = S3 + R * BEND
S5 = S4 + S1
ARC = 6                                                    # segments to a rounding


def skin(s, h=0.0):
    """(y, z) at s along the profile, h out of it."""
    if s > (S2 + S3) / 2:                                  # the back is the front, mirrored
        y, z = skin(S5 - s, h)
        return L.DEPTH - y, z
    c, k = math.cos(TILT), math.sin(TILT)
    if s <= S1:
        return s * k - h * c, Z0 + s * c + h * k
    oy, oz = S1 * k + R * c, Z0 + S1 * c - R * k           # the rounding's middle
    if s <= S2:
        a = TILT + (s - S1) / R
        r = max(R + h, 0.0)                                 # deeper than the rounding: at its middle
        return oy - r * math.cos(a), oz + r * math.sin(a)
    return oy + s - S2, Z1 + h


def s_up(z):
    """The s of a height on the front; S5 less it is the back's."""
    return (z - Z0) / math.cos(TILT)


def s_over(y):
    """The s of a place on the top."""
    return S2 + y - (S1 * math.sin(TILT) + R * math.cos(TILT))


BENDS = [S1 + (S2 - S1) * k / ARC for k in range(ARC + 1)]
BENDS += [S5 - s for s in reversed(BENDS)]


def samples(s0, s1, step=9.0, extra=()):
    """Places along the profile from s0 to s1: its bends', and enough between them for the shade."""
    marks = sorted({round(s, 4) for s in [s0, s1, *BENDS, *extra] if s0 <= s <= s1})
    out = []
    for a, b in zip(marks, marks[1:]):
        n = max(1, round((b - a) / step))
        out += [a + (b - a) * k / n for k in range(n)]
    return out + [marks[-1]]


def half_x(z):
    """Half the shell's width at a height."""
    return L.WIDTH / 2 - LEAN * (z - Z0) / (Z1 - Z0)


def dense(outline, at):
    """An outline with a corner more wherever it crosses one of the heights `at`, so that what stands on it follows the
    face's bends."""
    out = []
    for (u0, v0), (u1, v1) in zip(outline, outline[1:] + outline[:1]):
        out.append((u0, v0))
        cross = [v for v in at if min(v0, v1) + 1e-3 < v < max(v0, v1) - 1e-3]
        out += [(u0 + (u1 - u0) * (v - v0) / (v1 - v0), v) for v in sorted(cross, reverse=v1 < v0)]
    return out


def sheet_of(name, mat, outline, holes, place, bends=(), step=8.0, marks=()):
    """A face: its outline with holes cut in it, bent along the lines v = bends, marks more lines in it."""
    us, vs = [u for u, _ in outline], [v for _, v in outline]
    lines = [(outline, True)] + [(h, True) for h in holes] + [(m, True) for m in marks]
    lines += [([(min(us) - 1.0, v), (max(us) + 1.0, v)], False) for v in bends if min(vs) + 0.01 < v < max(vs) - 0.01]

    def keep(u, v):
        return inside(outline, u, v) and not any(inside(h, u, v) for h in holes)
    sheet = CutSheet()
    sheet.cut(lines, lambda u, v: 0.0)
    sheet.fill(keep, lambda u, v: 0.0, step, clear=0.45)
    return sheet.build(name, keep, mat, lambda u, v, h: place(u, v, h))


def door_opening(back):
    """The door's opening in the skin (x, s), anticlockwise, back to a y: its lower corner rounded, the notch for the pin."""
    x0, x1 = L.DOOR["x"]
    low, top, (y, out) = s_up(L.DOOR["z"]), s_over(back), L.DOOR["knob"]
    corner = [(x0 + 1.4 * (1 - math.cos(math.radians(a))), low + 1.4 * (1 - math.sin(math.radians(a)))) for a in (0, 30, 60, 90)]
    return corner + [(x1, low), (x1, top), (x0 - out, top), (x0 - out, s_over(y)), (x0, s_over(y))]


def shell_end(m, steps, side):
    """One end of the shell (side -1 the left): its rounded edge from the skin, and its flat face."""
    mat, r, rows = m["case"], L.UPPER["end"], []
    for k in range(ARC):
        a = math.pi / 2 * k / (ARC - 1)
        ring = [skin(s, -r * (1 - math.cos(a))) for s in steps]
        rows.append([(side * (half_x(z) - r + r * math.sin(a)), y, z) for y, z in ring])
    edge = strip("end_edge", rows if side < 0 else rows[::-1], mat)
    around = [(side * y, z) for _, y, z in rows[-1]]         # up the front, over and down the back: clockwise on the right
    around = around if side < 0 else around[::-1]

    def place(u, v, h):
        return side * (half_x(v) + h), side * u, v
    return [edge, sheet_of("end", mat, around, [], place, step=12.0)]


def upper(m):
    """The light shell: its two skins either side of the band's slot, its ends, and the walls where it is cut."""
    mat, r, parts = m["case"], L.UPPER["end"], []
    steps = samples(0.0, S5)

    def place(x, s, h):
        return (x, *skin(s, h))

    def edge(s):
        return half_x(skin(s)[1]) - r
    left, right = L.BAND["slot"]
    opening = dense(door_opening(L.DOOR["back"]), steps)
    for name, outline, holes in (
            ("skin_left", [(left, s) for s in steps] + [(-edge(s), s) for s in reversed(steps)], [opening]),
            ("skin_right", [(edge(s), s) for s in steps] + [(right, s) for s in reversed(steps)], [])):
        parts.append(sheet_of(name, mat, outline, holes, place, BENDS))
    parts += well(opening, place, 2.6, mat, "case", None)
    deep = L.BAND["deep"]
    for x, way in ((left, 1), (right, -1)):                 # the slot's walls
        rows = [[(x, *skin(s, h)) for s in steps] for h in ((0.0, -deep) if way < 0 else (-deep, 0.0))]
        parts.append(strip("slot_wall", rows, mat))
    parts += shell_end(m, steps, -1) + shell_end(m, steps, 1)
    for part in parts:
        coloured_as(part, mat, "case")
    under = rounded(0.0, L.DEPTH / 2, L.WIDTH, L.DEPTH, r, ARC - 1)
    lip = strip("lip", [[(x, y, Z0) for x, y in under], [(x, y, Z0) for x, y in inset(under, L.SEAM["deep"] + 0.6)]], mat, closed=True)
    lip.data.flip_normals()
    core = inset(under, L.SEAM["deep"])
    seam = strip("seam", [[(x, y, z) for x, y in core] for z in (L.BASE["top"] - 0.4, Z0 + 0.4)], mat, closed=True)
    return parts + [coloured_as(lip, mat, "case"), coloured_as(seam, mat, "seam")]


# ---- The band and the louvres ----------------------------------------------------------------------------------------

def bar(name, rows, x0, x1, mat, tone, deep, columns=5, round_=0.5):
    """A long piece standing out of a slot: rows of (height off it -> (y, z)) with their height; its long edges rounded."""
    flat = [x0 + round_ + (x1 - x0 - 2 * round_) * k / (columns - 1) for k in range(columns)]
    across = [(x0, -deep), (x0, -round_), (x0 + round_ * 0.3, -round_ * 0.3)] + [(x, 0.0) for x in flat]
    across += [(x1 - round_ * 0.3, -round_ * 0.3), (x1, -round_), (x1, -deep)]
    grid = [[(x, *at(h + d if d > -deep else -deep)) for x, d in across] for at, h in rows]
    return coloured_as(strip(name, grid, mat), mat, tone)


def band(m):
    """The black band's two ends, their grooves across, and the louvres between; under it the slot's floor."""
    mat, case, B = m["gloss"], m["case"], L.BAND
    (x0, x1), out, deep = B["x"], B["proud"], B["deep"]
    cap = s_over(B["cap"])
    grooves = [s_up(z) for z in B["grooves"]] + [s_over(B["across"])]
    parts = []
    for back in (False, True):
        rows = [(0.0, -deep), (0.0, out - 0.3), (0.3, out)]
        for s in samples(0.3, cap - 0.3, 9.0)[1:]:
            if all(abs(s - g) > 1.0 for g in grooves):
                rows.append((s, out))
        for g in grooves:
            rows += [(g - 0.6, out), (g - 0.35, out - 0.55), (g + 0.35, out - 0.55), (g + 0.6, out)]
        rows = rows[:2] + sorted(rows[2:]) + [(cap, out - 0.3), (cap, -deep)]
        if back:
            rows = [(S5 - s, h) for s, h in reversed(rows)]
        parts.append(bar("band", [(lambda h, s=s: skin(s, h), h) for s, h in rows], x0, x1, mat, "black", deep))
    floor = strip("slot_floor", [[(x, *skin(s, -deep)) for x in (B["slot"][0], B["slot"][1])] for s in samples(0.0, S5, 30.0)], case)
    parts.append(coloured_as(floor, case, "dark"))

    Q, faces, slots = L.RIBS, [], []
    (a, d), (b, c), top = B["x"], Q["slot"], Q["top"]
    ribs = [(B["cap"], Q["first"])] + [(Q["first"] + Q["pitch"] * k + Q["gap"], Q["first"] + Q["pitch"] * (k + 1))
                                       for k in range(Q["count"])]
    ribs[-1] = (ribs[-1][0], L.DEPTH - B["cap"])
    for k, (y0, y1) in enumerate(ribs):
        for p, q in ((a, b), (b, (b + c) / 2), ((b + c) / 2, c), (c, d)):
            faces.append(([(p, y0, top), (q, y0, top), (q, y1, top), (p, y1, top)], UP))
        faces += [([(x, y0, top), (x, y1, top), (x, y1, top - 3), (x, y0, top - 3)], way) for x, way in ((a, LEFT), (d, RIGHT))]
        if k == len(ribs) - 1:
            break
        y2 = y1 + Q["gap"]                                  # the gap: this rib's back, dark lower down; a slope up to the next
        faces.append(([(a, y1, top), (d, y1, top), (d, y1, top - 1.3), (a, y1, top - 1.3)], BACK))
        slots.append(([(b, y1, top - 1.3), (c, y1, top - 1.3), (c, y1, top - 3.4), (b, y1, top - 3.4)], BACK))
        faces += [([(p, y1, top - 1.3), (q, y1, top - 1.3), (q, y1, top - 3.4), (p, y1, top - 3.4)], BACK) for p, q in ((a, b), (c, d))]
        faces.append(([(a, y1, top - 3.0), (d, y1, top - 3.0), (d, y2, top - 1.4), (a, y2, top - 1.4)], UP))
        faces.append(([(a, y2, top), (d, y2, top), (d, y2, top - 1.4), (a, y2, top - 1.4)], FRONT))
    parts += [coloured_as(quads("ribs", faces, case), case, "rib"), coloured_as(quads("slots", slots, case), case, "slot")]
    return parts


# ---- The base --------------------------------------------------------------------------------------------------------

EDGE = L.BASE["edge"]
ROUNDS = [EDGE * (1 - math.sin(math.radians(a))) for a in (90, 60, 30, 0)]                 # its lower edge's heights
LEVELS = ROUNDS + [9.0, 17.0, 26.0, L.BASE["crease"], 39.0, L.BASE["top"]]


def tucked(z):
    """How far the lower edge's rounding takes the walls in at a height."""
    return EDGE - math.sqrt(max(0.0, EDGE ** 2 - (EDGE - z) ** 2)) if z < EDGE else 0.0


def base_x(z):
    return L.along(L.BASE["half"], z) - tucked(z)


def base_y(z, back=False):
    y = L.along(L.BASE["back" if back else "front"], z) + tucked(z)
    return L.DEPTH - y if back else y


# Each face's (u, v, height) to its place: u to its right as it is looked at.
FACES = dict(front=lambda u, v, h: (u, base_y(v) - h, v), back=lambda u, v, h: (-u, base_y(v, True) + h, v),
             right=lambda u, v, h: (base_x(v) + h, u, v), left=lambda u, v, h: (-base_x(v) - h, -u, v))


def notch(u0, u1, top, r=0.4):
    """A cut up from the base's foot, anticlockwise."""
    shape = [(u0, 0.0), (u1, 0.0), (u1, top - r), (u1 - r, top), (u0 + r, top), (u0, top - r)]
    return dense(shape, LEVELS)


def arch(u, half, top):
    """A screw hole's cut up from the base's foot."""
    curve_ = [(u + half * math.cos(math.radians(a)), top * math.sin(math.radians(a)) ** 0.75) for a in range(20, 161, 20)]
    return dense([(u - half, 0.0), (u + half, 0.0)] + curve_, LEVELS)


def on_foot(a, b):
    return not (a[1] < 1e-3 and b[1] < 1e-3)                # no wall along the base's foot


def ring_slot(x0, x1, z, top, wide=0.35):
    """The panel's outline round POWER and RESET: a thin groove down its sides and along its foot."""
    t = L.PANEL["taper"]
    return [(x0, top), (x0 + t, z), (x1 - t, z), (x1, top), (x1 - wide, top), (x1 - t - wide, z + wide), (x0 + t + wide, z + wide),
            (x0 + wide, top)]


def base_face(m, side, holes):
    """One of the base's four faces, between its rounded corners, holes cut in it."""
    r = L.BASE["corner"]
    if side in ("front", "back"):
        ends = [(r - base_x(v), base_x(v) - r) for v in LEVELS]
    else:
        ends = [(base_y(v) + r, base_y(v, True) - r) for v in LEVELS]
    if side == "left":
        ends = [(-b, -a) for a, b in ends]
    outline = [(a, v) for (a, _), v in zip(ends[::-1], LEVELS[::-1])] + [(b, v) for (_, b), v in zip(ends, LEVELS)]
    return coloured_as(sheet_of(side, m["case"], outline, holes, FACES[side], LEVELS[1:-1], 9.0), m["case"], "base")


def base_front(m):
    """The base's front: the ports' slot, the panel's groove, the light's window, the buttons' holes."""
    mat, place, top, (x0, x1) = m["case"], FACES["front"], L.BASE["top"], L.BAND["slot"]
    slot = dense([(x0, 0.0), (x1, 0.0), (x1, top), (x0, top)], LEVELS)
    line = dense(ring_slot(*L.PANEL["x"], L.PANEL["z"], top - 0.4), LEVELS)
    s = L.LIGHT["size"] / 2
    (lx, lz), (w, h) = L.LIGHT["at"], L.BUTTONS["hole"]
    window = dense([(lx - s, lz - s), (lx + s, lz - s), (lx + s, lz + s), (lx - s, lz + s)], LEVELS)
    holes = [dense(rounded(*L.BUTTONS[n], w, h, 1.0, 3), LEVELS) for n in ("power", "reset")]
    parts = [base_face(m, "front", [slot, line, window] + holes)]
    parts += well(slot, place, 4.0, mat, "base", "dark", on_foot)
    parts += well(line, place, 0.4, mat, "crease", "crease")
    parts += well(window, place, 2.6, mat, "dark", "dark")
    for hole in holes:
        parts += well(hole, place, 7.0, mat, "groove", "dark")
    return parts


def base_back(m):
    """The base's back: the sockets' recess and the strap's channel. Returns its parts, and what is in the recess."""
    B, place, mat = L.BACK, FACES["back"], m["case"]
    (x0, x1), high = B["x"], B["top"]
    recess = dense([(-x1 - 0.6, 0.0), (-x0 + 0.6, 0.0), (-x0, high - 1.0), (-x0 - 1.0, high), (-x1 + 1.0, high), (-x1, high - 1.0)],
                   LEVELS)
    c0, c1, c_top = L.CHANNELS["back"]
    channel = notch(-c1, -c0, c_top)

    def bed(u, v):                                          # its sides slope in to its floor
        middle = -(x0 + x1) / 2
        return (-(middle + (u - middle) * 0.94), B["floor"], max(v, B["foot"]))
    parts = [base_face(m, "back", [recess, channel])]
    parts += well(recess, place, 0.0, mat, "base", None, on_foot, bed)
    parts += well(channel, place, 40.0, mat, "groove", "dark", on_foot, lambda u, v: (-u, L.DEPTH - 40.0, v))
    return parts, sockets_back(m, [(-x, z) for x, _, z in (bed(*p) for p in recess)])


def base_end(m, side):
    """One of the base's ends: the strap's channel, the vents and the screw holes, each cut up from the foot."""
    mat, place, way = m["case"], FACES[side], 1 if side == "right" else -1
    screws = [L.SCREWS["front"]] + ([L.SCREWS["left"]] if side == "left" else [])
    cuts = [(notch(*L.CHANNELS["ends"]), 40.0)]
    cuts += [(notch(y, y + 2 * L.VENTS["half"], L.VENTS["top"], 0.2), 12.0) for y in L.VENTS[side]]
    cuts += [(arch(*screw), 7.0) for screw in screws]
    if way < 0:                                             # the left end's u runs the other way
        cuts = [([(-u, v) for u, v in reversed(shape)], deep) for shape, deep in cuts]
    parts, extra, others = [], [], []
    if side == "right":
        others, parts, extra = av_recess(m)
    parts.append(base_face(m, side, [shape for shape, _ in cuts] + others))
    for shape, deep in cuts:
        parts += well(shape, place, deep, mat, "groove", "dark", on_foot,
                      lambda u, v, deep=deep: (way * (base_x(3.0) - deep), way * u, v))
    return parts, extra


def av_recess(m):
    """In the right end, clear of the foot: the back's screw hole and the sockets' recess. Returns their outlines, their
    walls, and what is in the recess."""
    mat, place = m["case"], FACES["right"]
    y, half, (z0, z1) = L.SCREWS["back"]
    oval = dense([(y + half * math.cos(a), (z0 + z1) / 2 + (z1 - z0) / 2 * math.sin(a)) for a in [2 * math.pi * k / 24 for k in range(24)]],
                 LEVELS)
    (y0, y1), (z0, z1) = L.AV["y"], L.AV["z"]
    recess = dense([(y0, z0), (y1, z0), (y1 - 0.6, z1), (y0 + 1.2, z1)], LEVELS)
    hole = L.along(L.BASE["half"], 6.0) - 0.4
    parts = well(oval, place, 0.0, mat, "groove", "groove", bed=lambda u, v: (hole, u, v))
    parts += well(recess, place, 0.0, mat, "base", None, bed=lambda u, v: (L.AV["floor"], u, v))
    return [oval, recess], parts, sockets_side(m, recess)


def base(m):
    """The grey base: its four faces, the corners between them, the ledge on its top and its feet. Returns its parts, and
    the sockets in its recesses."""
    mat, r, top = m["case"], L.BASE["corner"], L.BASE["top"]
    back, right, left = base_back(m), base_end(m, "right"), base_end(m, "left")
    plain = []
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        rows = []
        for v in LEVELS:
            ox, oy = sx * (base_x(v) - r), base_y(v, sy > 0) - sy * r
            turn = [math.radians(90 * k / 5) for k in range(6)]
            arc = [(ox + sx * r * math.cos(a), oy + sy * r * math.sin(a), v) for a in turn]
            rows.append(arc if sx * sy > 0 else arc[::-1])
        plain.append(strip("corner", rows, mat))
    around = rounded(0.0, L.DEPTH / 2, L.WIDTH, L.DEPTH, r, 5)
    plain.append(strip("ledge", [[(x, y, top) for x, y in ring] for ring in (around, inset(around, L.SEAM["deep"] + 0.6))], mat, closed=True))
    feet, wide = [], L.FOOT["r"]
    for x, y in ((side * L.FOOT["x"], y) for side in (-1, 1) for y in L.FOOT["y"]):
        foot = lathe("foot", [(wide - 1.0, -L.FEET), (wide - 0.8, -1.2), (wide, -1.2), (wide, 1.0)], mat, 20)
        foot.data.transform(Matrix.Translation((x, y, 0.0)))
        feet.append(coloured_as(foot, mat, "groove"))
    parts = base_front(m) + back[0] + right[0] + left[0] + [coloured_as(p, mat, "base") for p in plain] + feet
    return parts, back[1] + right[1] + left[1]


def socket(m, at, turn, r, tone, ring="white", out=2.0):
    """A phono socket: a metal barrel, its coloured ring, its dark hole; its axis along +z before turn."""
    mat = m["case"]
    barrel = coloured_as(lathe("barrel", [(r, -4.0), (r, out - 0.3), (r - 0.3, out), (r * 0.74, out)], mat, 20), mat, ring)
    face = coloured_as(lathe("ring", [(r * 0.74, out), (r * 0.34, out - 0.05)], mat, 20), mat, tone)
    hole = coloured_as(lathe("hole", [(r * 0.34, out - 0.05), (r * 0.3, out - 0.6), (0.0, out - 0.6)], mat, 20), mat, "dark")
    part = join([barrel, face, hole], "socket")
    part.data.transform(Matrix.Translation(at) @ turn)
    return part


def sockets_back(m, floor_outline):
    """In the back's recess: its floor, cut for the mains inlet, the channel switch and the aerial's socket; its plate."""
    mat, B, high = m["case"], L.BACK, L.BACK["top"]
    place = lambda u, v, h: (-u, B["floor"] + h, v)  # noqa: E731
    outline = [(u, v) for u, v in floor_outline]
    top = high - 0.02
    holes = [[(-b, z), (-a, z), (-a, top), (-b, top)] for a, b, z in (B["mains"], B["switch"])]
    ax, az = B["aerial"]
    around = [(-ax + 5.0 * math.cos(math.radians(a)), az + 5.0 * math.sin(math.radians(a))) for a in range(180, 361, 20)]
    holes.append(around + [(-ax + 5.0, top), (-ax - 5.0, top)])
    x0, x1, z0, z1 = B["plate"]
    plate = [(-x1, z0), (-x0, z0), (-x0, z1), (-x1, z1)]
    floor = coloured_as(sheet_of("recess", mat, outline, holes, place, step=9.0, marks=[plate]), mat, "base")
    view = ATLAS.uv("back", x1 - x0, z1 - z0)
    paint(floor, mat, lambda co: view(x1 - co.x, z1 - co.z), lambda c, n, kind: x0 < c.x < x1 and z0 < c.z < z1)
    parts = [floor]
    for hole, tone in zip(holes, ("dark", "dark", "metal")):
        parts += well(hole, place, 5.0, mat, "seam", tone)
    back = Matrix.Rotation(math.radians(-90), 4, "X")
    parts.append(socket(m, (ax, B["floor"], az), back, 4.0, "white"))
    a, b, z = B["mains"]
    parts.append(socket(m, ((a + b) / 2, B["floor"] - 3.6, 26.0), back, 3.4, "dark", "seam", 1.0))
    a, b, z = B["switch"]
    parts.append(coloured_as(box("switch", (a + b) / 2 - 1.0, (a + b) / 2 + 3.0, B["floor"] - 5.0, B["floor"] - 1.6, z + 1.5, top, mat),
                             mat, "seam"))
    return parts


def sockets_side(m, outline):
    """In the right end's recess: its floor, cut for the sound and picture sockets; its plate."""
    mat, A = m["case"], L.AV
    place = lambda u, v, h: (A["floor"] + h, u, v)  # noqa: E731
    top, parts, holes = A["z"][1] - 0.02, [], []
    for y in A["jacks"]:
        low = [(y + 5.9 * math.cos(math.radians(a)), A["jack_z"] + 6.0 * math.sin(math.radians(a))) for a in range(180, 361, 20)]
        holes.append(low + [(y + 5.9, top), (y - 5.9, top)])
    y0, y1, z0, z1 = A["plate"]
    plate = [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
    floor = coloured_as(sheet_of("recess", mat, outline, holes, place, step=9.0, marks=[plate]), mat, "base")
    view = ATLAS.uv("av", y1 - y0, z1 - z0)
    paint(floor, mat, lambda co: view(co.y - y0, z1 - co.z), lambda c, n, kind: y0 < c.y < y1 and z0 < c.z < z1)
    side = Matrix.Rotation(math.radians(90), 4, "Y")
    for hole, y, tone in zip(holes, A["jacks"], ("red", "yellow")):
        parts += well(hole, place, 3.0, mat, "seam", "metal")
        parts.append(socket(m, (A["floor"], y, A["jack_z"]), side, 4.1, tone, "metal", 3.6))
    return [floor] + parts


def port(m, x, hole):
    """What is in a port's hole: its walls, and the block with the seven pins' holes."""
    Q, case, place = L.PORTS, m["case"], FACES["front"]
    px, pz, dx, dz = Q["pins"]
    parts = well(hole, lambda a, b, d: place(a, b, d + 0.1), 9.0, case, "dark", "dark")
    block = L.port_outline(x, -1.85)
    parts.append(coloured_as(solid("block", [[place(a, b, d) for a, b in block] for d in (-9.0, -1.3)], m["gloss"]), m["gloss"], "black"))
    ring = [(Q["pin_r"] * math.cos(2 * math.pi * k / 14), Q["pin_r"] * math.sin(2 * math.pi * k / 14)) for k in range(14)]
    pins = [([place(x + px + dx * column + a, pz + dz * row + b, -1.25) for a, b in ring], FRONT)
            for column, row in [(0, k) for k in range(4)] + [(1, k) for k in range(3)]]
    return parts + [coloured_as(quads("pins", pins, case), case, "dark")]


def ports(m):
    """The black piece round the ports: the strip with 1 and 2, the plate with each port's frame, hole and pins, and the
    piece under it."""
    mat, Q, (x0, x1) = m["gloss"], L.PORTS, L.BAND["x"]
    place, out, low = FACES["front"], L.BAND["proud"] - 0.1, -0.4
    parts = []
    for z0, z1 in ((0.0, Q["sill"]), (Q["strip"], L.BASE["top"] + 0.3)):
        heights = [z for z in LEVELS if z0 + 0.5 < z < z1 - 0.5]
        rows = [(z0, -3.0), (z0, out - 0.3), (z0 + 0.3, out)] + [(z, out) for z in heights] + [(z1 - 0.3, out), (z1, out - 0.3), (z1, -3.0)]
        parts.append(bar("piece", [(lambda h, z=z: place(0.0, z, h)[1:], h) for z, h in rows], x0, x1, mat, "black", 3.0))
    view = ATLAS.uv("marks", x1 - x0, 4.2)
    paint(parts[1], mat, lambda co: view(co.x - x0, Q["strip"] + 4.2 - co.z), lambda c, n, kind: n.y < -0.95 and c.y < base_y(41.0) - 0.5)
    shape = [(x0, Q["sill"]), (x1, Q["sill"]), (x1, Q["strip"]), (x0, Q["strip"])]
    w, h = Q["frame"]
    frames = [rounded(x, Q["frame_z"], w, h, 2.6, 4) for x in Q["x"]]
    holes = [L.port_outline(x) for x in Q["x"]]
    raised = [inset(f, 0.45) for f in frames]
    sheet = CutSheet()

    def height(x, z):
        return 0.1 if any(inside(f, x, z) for f in [inset(f, 0.3) for f in frames]) else low
    sheet.cut([(shape, True)] + [(o, True) for o in frames + raised + holes], height)
    plate = sheet.build("ports", lambda x, z: inside(shape, x, z) and not any(inside(o, x, z) for o in holes), mat, place)
    parts.append(coloured_as(plate, mat, "black"))
    for x, hole in zip(Q["x"], holes):
        parts += port(m, x, hole)
    return parts


# ---- Behind the door -------------------------------------------------------------------------------------------------

def chamber(m):
    """The sill, the walls either side of it, and the dark chamber the cartridge goes into."""
    mat, C = m["case"], L.CHAMBER
    (x0, x1), (a, b) = L.DOOR["x"], C["x"]
    wall, end, low, high = C["wall"], C["back"], C["floor"], C["ceiling"]
    light, dark, clear, under = [], [], L.DOOR["pin"][0] + L.DOOR["roll"], C["under"]     # behind and under the plate's edge
    for (y0, z0), (y1, z1) in zip(L.SILL, L.SILL[1:]):
        light.append(([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], (0, -0.3, 1) if y1 > y0 else BACK))
    for x, way in ((x0, RIGHT), (x1, LEFT)):
        light.append(([(x, 1.5, 44.0), (x, wall, 44.0), (x, wall, high), (x, 3.0, high)], way))
    (y, out), back = L.DOOR["knob"], L.DOOR["back"]          # under the notch for the pin
    light.append(([(x0 - out, y, high), (x0, y, high), (x0, back, high), (x0 - out, back, high)], UP))
    for p, q in ((x0, a), (b, x1)):
        light.append(([(p, wall, 44.0), (q, wall, 44.0), (q, wall, under), (p, wall, under)], FRONT))
    dark.append(([(x0, 23.0, low), (x1, 23.0, low), (x1, wall, low), (x0, wall, low)], UP))
    dark.append(([(a, wall, low), (b, wall, low), (b, end, low), (a, end, low)], UP))
    dark.append(([(x0, clear, high), (x1, clear, high), (x1, end, high), (x0, end, high)], (0, 0, -1)))
    dark.append(([(a, end, low), (b, end, low), (b, end, high), (a, end, high)], FRONT))
    dark += [([(x, end, low), (x, end, high), (x, clear, high), (x, clear, under), (x, wall, under), (x, wall, low)], way)
             for x, way in ((a, RIGHT), (b, LEFT))]
    return [coloured_as(quads("sill", light, mat), mat, "case"), coloured_as(quads("chamber", dark, mat), mat, "inside")]


def tray(m):
    """The tray: its lip, the step up, the plate; its origin on the pin at its back."""
    mat, T = m["case"], L.TRAY
    (x0, x1), (a, b) = T["x"], (L.CHAMBER["x"][0] + 0.6, L.CHAMBER["x"][1] - 0.6)
    y0, y1, z = T["lip"]
    p0, p1, top = T["plate"]
    faces = [([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], UP), ([(x0, y0, z), (x1, y0, z), (x1, y0, z - 2.5), (x0, y0, z - 2.5)], FRONT),
             ([(a, y1, z), (b, y1, z), (b, p0, top), (a, p0, top)], FRONT), ([(a, p0, top), (b, p0, top), (b, p1, top), (a, p1, top)], UP)]
    part, pin = coloured_as(quads("tray", faces, mat), mat, "tray"), Vector((L.CART["seat"][0], *T["pin"]))
    part.data.transform(Matrix.Translation(-pin))
    return part, pin


def door(m):
    """The door, an L-shaped flap: a piece of the skin over its opening, its edges and its inside, the lip to lift it by, the
    plate's back edge rounded about the pin. Its origin on the pin."""
    mat, D = m["case"], L.DOOR
    place = lambda x, s, h: (x, *skin(s, h))  # noqa: E731
    bends = samples(s_up(D["z"]), s_over(D["pin"][0]), 9.0)
    outline = dense(inset(door_opening(D["pin"][0] + D["gap"]), D["gap"]), bends)
    face = inset(outline, 0.3)
    left, right, low, high = L.DOOR_VIEW
    words = [(left, s_up(low)), (right, s_up(low)), (right, s_up(high)), (left, s_up(high))]
    front = coloured_as(sheet_of("door", mat, face, [], place, BENDS, 8.0, [words]), mat, "case")
    view = ATLAS.uv("door", right - left, high - low)
    paint(front, mat, lambda co: view(co.x - left, high - co.z), lambda c, n, kind: left < c.x < right and low < c.z < high and c.y < 3.0)
    edge = strip("door_edge", [[place(x, s, -D["thick"]) for x, s in outline], [place(x, s, -0.3) for x, s in outline],
                               [place(x, s, 0.0) for x, s in face]], mat, closed=True)
    behind = sheet_of("door_inside", mat, outline, [], lambda x, s, h: place(x, s, -D["thick"]), BENDS, 14.0)
    behind.data.flip_normals()
    (x0, x1), (z0, z1), out = D["lip"]
    lip = solid("lip", [[(a, *skin(s_up(z), h)) for a, z in ((x0 + t, z0), (x1 - t, z0), (x1 - t * 2.4, z1 - t), (x0 + t * 2.4, z1 - t))]
                        for h, t in ((-0.5, 0.0), (out - 0.3, 0.1), (out, 0.4))], mat)
    pin, (a, b) = Vector((0.0, *D["pin"])), D["x"]
    around = [(math.cos(2 * math.pi * k / 24), math.sin(2 * math.pi * k / 24)) for k in range(24)]
    barrel = solid("barrel", [[(x, pin.y + D["roll"] * c, pin.z + D["roll"] * s) for c, s in around]
                              for x in (a - D["knob"][1] + D["gap"], b - D["gap"])], mat)
    ribs = [box("door_rib", a + 2.0, b - 3.0, y, y + 0.7, Z1 - D["thick"] - 0.7, Z1 - D["thick"] + 0.1, mat) for y in (24.0, 28.0)]
    part = join([front] + [coloured_as(p, mat, "case") for p in [edge, behind, lip, barrel] + ribs], "door")
    part.data.transform(Matrix.Translation(-pin))
    return part, pin


# ---- The other moving parts ------------------------------------------------------------------------------------------

def buttons(m):
    """POWER and RESET, each its middle at the front's face; the red light, lit and unlit."""
    (w, h), out, mat, parts = L.BUTTONS["size"], L.BUTTONS["out"], m["case"], {}
    for name in ("power", "reset"):
        x, z = L.BUTTONS[name]
        rows = [(0.0, 4.0), (0.0, -out + 0.7), (0.25, -out + 0.2), (0.7, -out)]
        part = solid(name, [[(a, y, b) for a, b in (rounded(0.0, 0.0, w - 2 * by, h - 2 * by, 0.8, 2))] for by, y in rows], mat)
        coloured_as(part, mat, "button")
        view = ATLAS.uv(name, w, h)
        paint(part, mat, lambda co: view(co.x + w / 2, h / 2 - co.z), lambda c, n, kind: n.y < -0.9)
        parts[name] = (part, (x, base_y(z), z))
    (lx, lz), s = L.LIGHT["at"], L.LIGHT["size"] / 2 - 0.3
    for name, tone in (("light", "lit"), ("light_off", "off")):
        glow = coloured_as(box(name, -s, s, -0.3, 0.3, -s, s, mat), mat, tone)
        parts[name] = (glow, (lx, base_y(lz) + (0.9 if name == "light_off" else 0.9 + SINK), lz))
    return parts


def cartridge(m):
    """The cartridge lying flat, its middle at its origin, label up, its outer end towards the player. Its label reads from
    behind it, as on the real thing."""
    mat, (w, length, t), (sy, sx) = m["case"], L.CART["size"], L.CART["shoulder"]
    half, end = w / 2, length / 2
    # Seen from above with the label the right way up: x to its left from the player's side, so both are turned round.
    around = [(half, -end), (half, -end + sy), (half - sx, -end + sy), (half - sx, end), (-half + sx, end), (-half + sx, -end + sy),
              (-half, -end + sy), (-half, -end)]
    body = solid("cartridge", [[(x, y, z) for x, y in around] for z in (-t / 2, t / 2)], mat)
    bevel(body, 0.7, segments=2)
    coloured_as(body, mat, "cart")
    g0, g1 = L.CART["grip"]
    top, faces = t / 2, []
    for k in range(19):                                     # the ribs down the grip
        y = -end + 21.0 + 5.05 * k
        faces.append(box("cart_rib", half - g1, half - g0, y, y + 2.5, top - 0.3, top + 0.5, mat))
    hollow = quads("thumb", [([(half - g1, -end + 0.6, top + 0.02), (half - g0, -end + 0.6, top + 0.02), (half - g0, -end + 17.4, top + 0.02),
                               (half - g1, -end + 17.4, top + 0.02)], UP)], mat)
    x0, x1, deep = L.CART["label"]
    label = quads("label", [([(half - x1, -end + 0.6, top + 0.05), (half - x0, -end + 0.6, top + 0.05), (half - x0, -end + deep, top + 0.05),
                              (half - x1, -end + deep, top + 0.05)], UP)], mat)
    arrow = quads("arrow", [([(half - 55.0, -end + 99.0, top + 0.03), (half - 65.5, -end + 99.0, top + 0.03),
                              (half - 60.2, -end + 108.0, top + 0.03)], UP)], mat)
    view = ATLAS.uv("label", x1 - x0, deep)
    coloured_as(label, mat, "cart")
    paint(label, mat, lambda co: view(half - x0 - co.x, co.y + end), lambda c, n, kind: True)
    ribs = [coloured_as(f, mat, "cart_rib") for f in faces]
    return join([body] + ribs + [coloured_as(hollow, mat, "groove"), label, coloured_as(arrow, mat, "groove")], "cartridge")


def cable(m, points):
    """The controller's cable: a tube along a smooth path through points."""
    path = [Vector(p) for p in curve(points, n=6)]
    rows, normal = [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(path):
        way = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        normal = (normal - way * normal.dot(way)).normalized()
        other = way.cross(normal)
        rows.append([p + (normal * math.cos(a) + other * math.sin(a)) * 2.2 for a in [2 * math.pi * j / 8 for j in range(8)]])
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in row] for row in rows]
    for a, b in zip(rings, rings[1:]):
        for j in range(8):
            bm.faces.new([a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return coloured_as(new_object("cable", bm, m["case"]), m["case"], "cable")


# ---- The focused clip ------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def opening(f):
    if f < 6:
        return 0.0
    if f < 46:
        return smooth(phase(f, 6, 16))
    if f < 176:
        return 1.0 - ease_in(phase(f, 46, 54))
    if f < 206:
        return smooth(phase(f, 176, 184))
    return 1.0 - ease_in(phase(f, 206, 214))


def timeline(f):
    out = L.CART["out"]
    down = ease_in(phase(f, 36, 42)) if f < 184 else 1 - ease_out(phase(f, 184, 190))
    if f < 14 or f >= 206:
        cart = Pose(scale=HIDDEN)
    elif f < 20:
        cart = Pose(y=-out, scale=max(HIDDEN, back_out(phase(f, 14, 20))))
    elif f < 36:
        cart = Pose(y=-out * (1 - smooth(phase(f, 20, 36))))
    elif f < 190:
        cart = Pose()
    else:
        cart = Pose(y=-out * smooth(phase(f, 190, 202)), scale=max(HIDDEN, 1 - ease_in(phase(f, 200, 206))))
    on = 60 <= f < 172
    held = smooth(phase(f, 56, 60)) * (1 - smooth(phase(f, 170, 174)))        # POWER latches in while on
    t = phase(f, 70, 162)
    k = math.sin(math.pi * t)
    travel = L.BUTTONS["travel"]
    return {"door": Pose(pitch=L.DOOR["open"] * opening(f)), "tray": Pose(pitch=L.TRAY["down"] * down), "cartridge": cart,
            "power": Pose(y=travel * held), "reset": Pose(y=travel * tap(f, 164)),
            "light": Pose(y=-SINK) if on else Pose(), "light_off": Pose(y=SINK) if on else Pose(),
            "start": Pose(z=-0.6 * tap(f, 64)),
            "cross": Pose(pitch=5.0 * k * math.sin(2 * math.pi * 3.0 * t), roll=5.0 * k * math.cos(2 * math.pi * 2.0 * t)),
            "b": Pose(z=-1.6 * max(tap(f, f0) for f0 in (78, 102, 126, 150))),
            "a": Pose(z=-1.6 * max(tap(f, f0) for f0 in (90, 114, 138, 156)))}


# ---- Main ------------------------------------------------------------------------------------------------------------

def welded(parts, name):
    """Parts joined, the corners they share made one, smooth but at the edges sharper than SMOOTH."""
    whole = join(parts, name)
    bm = bmesh.new()
    bm.from_mesh(whole.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-3)
    bm.to_mesh(whole.data)
    bm.free()
    return smoothed(whole, SMOOTH)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    atlas = bpy.data.images.load(os.path.join(images, "nes_print.png"))
    m = {name: material(name, L.COLOURS["print"], r, atlas) for name, r in ROUGHNESS.items()}

    walls, sockets = base(m)
    case = [welded(upper(m), "upper"), welded(walls, "base"), welded(sockets, "sockets"), welded(band(m), "band"), welded(ports(m), "ports"),
            welded(chamber(m), "chamber")]
    shade(case, case, reach=16.0, strength=0.7, ground=-L.FEET)
    pad, moving, start, way = nes_pad.controller(m)
    port = (L.PORTS["x"][0], base_y(L.PORTS["frame_z"]) - 0.1, L.PORTS["frame_z"])
    black = lambda o: coloured_as(o, m["case"], "cable")  # noqa: E731
    plug, end, back = plugs.place(*plugs.nes(black, black), m["case"], port, FRONT)
    end = end + Vector((0.0, 0.0, -4.4))
    lead = [smoothed(p, 25.0) for p in plug] + [smoothed(cable(m, [start, start + way * 7.0] + [Vector(p) for p in L.PAD["lead"]]
                                                               + [end + back * 9.0, end]))]
    shade(lead, lead, strength=0.0)
    whole = join(case + pad + lead, "nes")

    parts = {name: (part, where) for name, (part, where) in moving.items()}
    parts.update(buttons(m))
    parts["door"], parts["tray"] = door(m), tray(m)
    seat = Vector((L.CART["seat"][0], L.CART["seat"][1] + L.CART["size"][1] / 2, L.CART["seat"][2]))
    parts["cartridge"] = (cartridge(m), seat - parts["tray"][1], "tray")
    for name, spec in parts.items():
        if name not in moving:
            smoothed(spec[0], 25.0)
    shade([spec[0] for spec in parts.values()], [spec[0] for spec in parts.values()], strength=0.0)
    finish("nes", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "NES", shaded=True)


if __name__ == "__main__":
    main()
