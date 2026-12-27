"""The console theme's Nintendo DS system model (godot/themes/console/models/systems/nds.glb): a white DS Lite, open, played with its
stylus and its buttons.

Built in Blender from ds_lite_layout.py's measurements, whose docstring says what the shapes are and how they were measured. The
lower half is a glossy shell round a matt face, one sheet that rises to the touch screen's frame, with the D-pad and the buttons
standing in their wells; the upper half is a sheet sunk in its rim, on the hinge's barrel (clamshell.py), opened to its last stop. The
printing is two textures, drawn by ds_lite_print.py. White plastic burns out under the launcher's lights, so it is a light grey, shaded by
the way it faces (ds_lite_layout.plastic) over relief.shade's shade.

The two screens are one `video` material: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/nds.mp4, drawn by ds_lite_video.py), the upper screen's picture above the lower's, starting it again each
time the clip loops (A6 Card videos); otherwise they show its own texture, the screens switched off.

A node tree (card.finish()): the root (the turn to a three-quarter view, ds_lite_layout.YAW and PITCH; then the model spec's fit)
holding the console; the console holding the stylus, the POWER switch, the D-pad, A, and the power light lit, which is shrunk to nothing.

The `focused` clip (10 s, looping): POWER is slid, its light comes on and the menu shows; the stylus slides out of its slot in the right
side, picks the game and touches START; the D-pad walks Budling, the stylus draws him a vine up into the upper screen, A hops him to
its flower and its seed; the stylus goes back in and POWER switches it off.

Four materials (gloss, matt, keys, video) and three textures, within the system model budget. Run from the repo root:

    python tools/console-models/ds_lite_print.py artifacts/made-up-games artifacts/nds
    python tools/console-models/ds_lite_video.py artifacts/made-up-games godot/themes/console/videos/nds.mp4
    blender -b --factory-startup --python tools/console-models/ds_lite.py -- artifacts/nds godot/themes/console/models/systems/nds.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ds_lite_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import cap, opened, pane, round_barrel, stood  # noqa: E402
from clip import HIDDEN, Pose, phase, smooth  # noqa: E402
from mega_drive_cartridge import box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

ROUGHNESS = dict(gloss=0.3, matt=0.62, keys=0.4, video=0.35)
PRINT, PARTS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES), Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
LIFT = opened(L.HINGE, L.OPEN)
VIDEO, UPPER, LOWER = L.VIDEO
TILT = (Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")).to_3x3()


def face_tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def part_tint(obj, mat, tone):
    return coloured(obj, mat, PARTS, tone)


def arc(cx, cy, r, a0, steps):
    return [(cx + r * math.cos(math.radians(a0 + 90 * k / steps)), cy + r * math.sin(math.radians(a0 + 90 * k / steps))) for k in range(steps + 1)]


def rectangle(half, low, high, r, n=4):
    """A rounded rectangle about x = 0, anticlockwise from its right side's top."""
    return [p for sx, y, a in ((1, high - r, 0), (-1, high - r, 90), (-1, low + r, 180), (1, low + r, 270)) for p in arc(sx * (half - r), y, r, a, n)]


def circle(at, r, n):
    return [(at[0] + r * math.cos(2 * math.pi * k / n), at[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def cross(at, arm, half, r=0.5):
    """A D-pad's outline, anticlockwise, its arms' corners cut."""
    out = []
    for turn in range(4):
        c, s = (1, 0, -1, 0)[turn], (0, 1, 0, -1)[turn]
        for x, y in ((arm, -half + r), (arm, half - r), (arm - r, half), (half, half)):
            out.append((at[0] + x * c - y * s, at[1] + x * s + y * c))
        nx, ny = half, arm - r                                       # the next arm's first corner
        out.append((at[0] + nx * c - ny * s, at[1] + nx * s + ny * c))
    return out


# ---- The lower half ----------------------------------------------------------------------------------------------------------------

BACK = L.DEPTH - 0.6


def plan(d):
    """The lower half's outline d in from its widest, anticlockwise from its front right corner."""
    f, b, x = L.CORNER["front"], L.CORNER["back"], L.HALF - d
    right = [(x, y) for y in (20.0, 42.0, L.FACE_BACK, L.FACE_BACK + 0.02)]
    return (arc(x - (f - d), f, f - d, 270, 5) + right + arc(x - (b - d), BACK - b, b - d, 0, 5) + [(L.HINGE["seam"], BACK - d), (-L.HINGE["seam"], BACK - d)]
            + arc(-x + (b - d), BACK - b, b - d, 90, 5) + [(-px, y) for px, y in reversed(right)] + arc(-x + (f - d), f, f - d, 180, 5))


def shell(m):
    """The glossy shell: its walls, rounded underneath, its lip round the face; behind the face it stops under the hinge."""
    e, behind = L.EDGE, L.SHOULDER["seam"]
    rows = [(e["bottom"] * (1 - math.sin(a)), L.BOTTOM + e["bottom"] * (1 - math.cos(a))) for a in [math.radians(v) for v in (0, 20, 40, 60, 90)]]
    rows += [(0.0, L.FACE - e["top"]), (e["top"] * 0.3, L.FACE - e["top"] * 0.3), (e["top"], L.FACE), (e["lip"], L.FACE)]
    ring = [[(x, y, min(z, behind) if y > L.FACE_BACK + 0.01 else z) for x, y in plan(d)] for d, z in rows]
    walls = part_tint(strip("shell", ring, m["gloss"], closed=True), m["gloss"], "gloss")
    for view, facing, across in ((L.FRONT_VIEW, (0, -1), lambda c: c.x + L.HALF), (L.RIGHT_VIEW, (1, 0), lambda c: c.y), (L.FRONT_VIEW, (0, 1), lambda c: L.HALF - c.x)):
        name = {(0, -1): "front", (1, 0): "right", (0, 1): "back"}[facing]
        uv = PARTS.uv(name, view[1] - view[0], view[3] - view[2])
        paint(walls, m["gloss"], lambda co: uv(across(co), view[3] - co.z), lambda c, n, kind: n.x * facing[0] + n.y * facing[1] > 0.3 and abs(n.x if facing[1] else n.y) < 0.02)
    under = quads("under", [([(x, y, L.BOTTOM) for x, y in plan(e["bottom"])], (0, 0, -1))], m["gloss"])
    uv = PARTS.uv("under", 2 * L.HALF, L.DEPTH)
    paint(under, m["gloss"], lambda co: uv(L.HALF - co.x, L.DEPTH - co.y), lambda c, n, kind: True)
    return [smoothed(walls, 50.0), under]


def holes():
    """What is let into the face: each one's outline, how deep, and its wall's and floor's tones."""
    d, k, s = L.DPAD, L.KEY, L.SMALL_KEY
    out = [(cross(d["at"], d["arm"] + d["well"], d["half"] + d["well"]), 2.6, "well")]
    out += [(circle(at, k["well"], 28), 2.9, "well") for at in L.KEYS.values()]
    return out + [(circle(at, s["well"], 18), 1.0, "well") for at in L.SMALL.values()]


def face(m):
    """The matt face, rising to the touch screen's frame, its wells, and the pane let into it."""
    edge = [(x, y) for x, y in plan(L.EDGE["lip"]) if y <= L.FACE_BACK + 0.01]
    f, foot, s = L.FRAME, L.FRAME["foot"], L.SCREEN
    window = rectangle(s["half"], *s["y"], s["r"], 3)
    ring = lambda g: rectangle(f["half"] + 0.5 + foot["side"] * g, f["y"][0] - 0.5 - foot["front"] * g, f["y"][1] + 0.5 + foot["back"] * g, f["r"] + 2.2 * g, 5)  # noqa: E731
    cut = holes()
    sheet = CutSheet()
    sheet.cut([(edge, True), (window, True)] + [(hole, True) for hole, _, _ in cut] + [(ring(g), True) for g in (0.0, 0.25, 0.5, 0.75, 1.0)], L.face_z)
    into = lambda x, y: inside(edge, x, y) and not inside(window, x, y) and not any(inside(hole, x, y) for hole, _, _ in cut)  # noqa: E731
    sheet.fill(lambda x, y: into(x, y) and not inside(ring(1.0), x, y), L.face_z, 4.2)
    top = sheet.build("face", into, m["matt"])
    x0, x1, y0, y1 = L.LOWER_VIEW
    uv = PRINT.uv("lower", x1 - x0, y1 - y0)
    paint(top, m["matt"], lambda co: uv(co.x - x0, y1 - co.y), lambda c, n, kind: True)
    parts = [smoothed(top, 60.0)]
    for hole, deep, tone in cut:
        parts += well(hole, lambda x, y, h: (x, y, L.FACE + h), deep, m["matt"], tone, "deep", tint=face_tint)
    height = L.FACE + L.FRAME_UP
    parts += well(window, lambda x, y, h: (x, y, height + h), s["down"], m["matt"], "ledge", None, tint=face_tint)
    parts.append(pane("pane", s, s["y"], height - s["down"], LOWER, VIDEO, m["video"]))
    return parts


def trough(m):
    """What shows behind the face, round the barrel and the caps: the face's end, and the shell's top under the hinge."""
    x, low, y = L.HINGE["seam"], L.SHOULDER["seam"], L.FACE_BACK
    out = lambda a, b, tone: face_tint(quads("trough", [([(a, y, low), (b, y, low), (b, y, L.FACE), (a, y, L.FACE)], (0, 1, 0))], m["matt"]), m["matt"], tone)  # noqa: E731
    floor = [(px, py, low - 0.01) for px, py in plan(0.05) if py > y + 0.01]
    return [out(-x, x, "deep"), out(x, L.HALF - 0.05, "face"), out(0.05 - L.HALF, -x, "face"),
            face_tint(quads("trough", [(floor[2:] + floor[:2], (0, 0, 1))], m["matt"]), m["matt"], "deep")]


def on_wall(m, points, width, tone="seam", off=0.08):
    """A line drawn on the shell's walls through (distance along its plan's right side from y = 0, z) points; both sides get it."""
    line = [(x, y) for x, y in plan(-off) if x > 45.0 and y >= L.CORNER["front"]] + [(L.HINGE["seam"], BACK + off)]
    line = [p for k, p in enumerate(line) if k == 0 or p != line[k - 1]]
    lengths = [0.0]
    for a, b in zip(line, line[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))

    def at(s):
        s = min(max(s - line[0][1], 0.0), lengths[-1])
        k = next(i for i in range(1, len(lengths)) if s <= lengths[i] + 1e-9)
        t = (s - lengths[k - 1]) / (lengths[k] - lengths[k - 1])
        return tuple(p + (q - p) * t for p, q in zip(line[k - 1], line[k]))
    out = []
    for (s0, z0), (s1, z1) in zip(points, points[1:]):
        steps = max(1, round(abs(s1 - s0) / 1.4))
        for side in (1, -1):
            rows = []
            for way in (-0.5, 0.5):
                row = []
                for k in range(steps + 1):
                    s, z = s0 + (s1 - s0) * k / steps, z0 + (z1 - z0) * k / steps
                    x, y = at(s + (way * width if s0 == s1 else 0.0))
                    row.append((side * x, y, z + (way * width if s0 != s1 else 0.0)))
                rows.append(row)
            flat = (s0 != s1) == (side > 0)
            out.append(part_tint(strip("line", rows if flat else rows[::-1], m["gloss"]), m["gloss"], tone))
    return out


def shoulders(m):
    """L and R's edges round the back corners, and the seam over them."""
    s, far = L.SHOULDER, 87.0
    top = s["y"] + 0.35
    return on_wall(m, [(s["y"], 1.4), (s["y"], L.FACE - 0.4)], 0.42) + on_wall(m, [(top, s["z"]), (far, s["z"])], 0.3) + on_wall(m, [(far, 1.4), (far, s["z"])], 0.3) + on_wall(m, [(top, s["seam"] - 0.05), (far, s["seam"] - 0.05)], 0.22)


def hinge(m):
    """The lower half's caps, their seams, and the two lights' bars on the right one."""
    h, foot, parts = L.HINGE, L.SHOULDER["seam"], []
    for side in (1, -1):
        parts.append(smoothed(face_tint(cap("cap", h, side, foot, m["matt"]), m["matt"], "key"), 50.0))
        x0, x1 = sorted((side * (h["seam"] - 0.45), side * (h["seam"] + 0.05)))
        parts.append(face_tint(moved(round_barrel("seam", h["r"] - 0.35, x0, x1, 0, 360, m["matt"]), Matrix.Translation((0.0, h["y"], h["z"]))), m["matt"], "deep"))
        rim = [(side * (h["seam"] - 0.001), y, z) for y, z in [(h["y"] - h["r"], foot)] + [(h["y"] - h["r"] * math.cos(math.pi * k / 14), h["z"] + h["r"] * math.sin(math.pi * k / 14)) for k in range(15)] + [(h["y"] + h["r"], foot)]]
        parts.append(face_tint(quads("end", [(rim, (-side, 0, 0))], m["matt"]), m["matt"], "seam"))
    return parts + [light(m, "charge", "bar", 0.03), light(m, "power", "bar", 0.03)]


def moved(part, by):
    part.data.transform(by)
    return part


def light(m, name, tone, off):
    """One of the lights' bars, a strip round the right cap."""
    h, (a0, a1) = L.HINGE, L.LIGHT_BARS["arc"]
    part = round_barrel("bar", h["r"] + off, *L.LIGHT_BARS[name], a0, a1, m["gloss"], 8)
    return smoothed(part_tint(moved(part, Matrix.Translation((0.0, h["y"], h["z"]))), m["gloss"], tone), 60.0)


def volume(m):
    x0, x1 = L.VOLUME["knob"]
    z0, z1 = L.VOLUME["z"]
    return [part_tint(box("volume", x0, x1, -0.5, 0.3, z0 + 0.35, z1 - 0.35, m["gloss"]), m["gloss"], "knob")]


def fixed_keys(m):
    """The keys the clip leaves alone, where they stand."""
    parts = []
    for name in ("b", "x", "y"):
        parts.append(key(m, name))
        parts[-1].data.transform(Matrix.Translation((*L.KEYS[name], L.FACE)))
    s = L.SMALL_KEY
    for at in L.SMALL.values():
        part = lathe("small", [(s["r"], -0.9), (s["r"], s["up"] - 0.4), (s["r"] - 0.4, s["up"]), (0.0, s["up"] + 0.05)], m["keys"], 18)
        parts.append(smoothed(part_tint(moved(part, Matrix.Translation((*at, L.FACE))), m["keys"], "matt"), 40.0))
    return parts


# ---- The upper half, in its own frame -------------------------------------------------------------------------------------------------

def lid_plan(d):
    """Its outline d in from its widest, anticlockwise from the bottom right: narrower between the caps, where it runs on to the barrel."""
    (v0, v1), r, x, seam = L.LID["v"], max(0.4, L.LID["corner"] - d), L.HALF - d, L.HINGE["seam"] - 0.6
    right = [(seam - d, L.LID["tab"]), (seam - d, v0 + d), (x - 1.2, v0 + d), (x, v0 + d + 1.2)] + [(x, v) for v in (20.0, 36.0, 52.0)] + arc(x - r, v1 - d - r, r, 0, 6)
    return right + [(-px, v) for px, v in reversed(right)]


def lid_w(x, v):
    """How far its face stands off the hinge's axis: sunk in its rim, which slopes up to it along the top."""
    d, high = L.LID, L.LID["rim"] - L.LID["face"]
    wall = L.HALF - d["wall"]
    side = min(1.0, max(0.0, (abs(x) - wall + 0.45) / 0.45))
    t = min(1.0, max(0.0, (v - (d["v"][1] - d["wall"] - d["cove"])) / d["cove"]))
    return d["face"] + high * max(side, t * t * (3 - 2 * t))


def lid(m):
    d, s = L.LID, L.LID_SCREEN
    edge, top = lid_plan(0.5), d["v"][1] - d["wall"]
    window = rectangle(s["half"], *s["v"], s["r"], 3)
    wall = L.HALF - d["wall"]
    sheet = CutSheet()
    lines = [(edge, True), (window, True)]
    lines += [([(way * x, edge[0][1] - 1.0), (way * x, d["v"][1] + 1.0)], False) for way in (1, -1) for x in (wall, wall - 0.45)]
    lines += [([(-L.HALF, top - d["cove"] * k / 4), (L.HALF, top - d["cove"] * k / 4)], False) for k in range(5)]
    sheet.cut(lines, lid_w)
    into = lambda x, v: inside(edge, x, v) and not inside(window, x, v)  # noqa: E731
    sheet.fill(lambda x, v: into(x, v) and v < top - d["cove"] and abs(x) < wall - 1.0, lid_w, 5.0)
    front = sheet.build("lid", into, m["matt"])
    x0, x1, v0, v1 = L.UPPER_VIEW
    uv = PRINT.uv("upper", x1 - x0, v1 - v0)
    paint(front, m["matt"], lambda co: uv(co.x - x0, v1 - co.y), lambda c, n, kind: True)
    parts = [smoothed(front, 40.0)]
    parts += well(window, lambda x, v, h: (x, v, d["face"] + h), s["down"], m["matt"], "ledge", None, tint=face_tint)
    parts.append(pane("pane", s, s["v"], d["face"] - s["down"], UPPER, VIDEO, m["video"]))
    return parts + lid_back(m) + ribs(m) + barrel(m)


def lid_back(m):
    """Its glossy shell: the rim's outer edge, its sides, and its back, rounded."""
    d = L.LID
    turned = [math.radians(a) for a in (0, 15, 30, 45, 60, 75, 90)]
    rows = [(d["round"] * (1 - math.sin(a)), d["back"] + d["round"] * (1 - math.cos(a))) for a in turned] + [(0.0, d["rim"] - 0.5), (0.15, d["rim"] - 0.15), (0.5, d["rim"])]
    at = lambda q, w: [(x, v, min(w, lid_w(x, v)) if w > 0 else w) for x, v in lid_plan(q)]  # noqa: E731
    walls = part_tint(strip("lid_shell", [at(q, w) for q, w in rows], m["gloss"], closed=True), m["gloss"], "gloss")
    ring = lid_plan(d["round"])
    back = quads("lid_back", [([(x, v, d["back"]) for x, v in ring[6:] + ring[:6]], (0, 0, -1))], m["gloss"])       # from a round corner
    uv = PARTS.uv("lid", 2 * L.HALF, d["v"][1])
    paint(back, m["gloss"], lambda co: uv(L.HALF - co.x, d["v"][1] - co.y), lambda c, n, kind: True)
    return [smoothed(walls, 50.0), back]


def ribs(m):
    """The two ribs inside its rim's sides."""
    (v0, v1), d = L.LATCH["v"], L.LID
    wall = L.HALF - d["wall"] - 0.2
    return [face_tint(box("rib", *sorted((way * wall, way * (wall - L.LATCH["out"]))), v0, v1, d["face"] - 0.2, d["rim"] - 0.35, m["matt"]), m["matt"], "face") for way in (1, -1)]


def barrel(m):
    """Its part of the hinge, the microphone's slit and word in it."""
    r, seam = L.HINGE["r"], L.HINGE["seam"] - 0.4
    out = [smoothed(face_tint(round_barrel("barrel", r, -seam, seam, 0, 360, m["matt"], 40), m["matt"], "key"), 50.0)]
    out.append(face_tint(quads("ends", [([(way * seam, v, w) for v, w in circle((0.0, 0.0), r, 40)], (way, 0, 0)) for way in (1, -1)], m["matt"]), m["matt"], "seam"))
    out.append(part_tint(round_barrel("mic", r + 0.03, *L.MIC["x"], *L.MIC["arc"], m["gloss"], 5), m["gloss"], "dark"))
    word = round_barrel("word", r + 0.03, *L.MIC["word"], *L.MIC["up"], m["keys"], 4)
    (x0, x1), (a0, a1), uv = L.MIC["word"], L.MIC["up"], PARTS.uv("mic", 1.0, 1.0)
    paint(word, m["keys"], lambda co: uv((co.x - x0) / (x1 - x0), (math.degrees(math.atan2(co.z, co.y)) - a0) / (a1 - a0)), lambda c, n, kind: True)
    return out + [smoothed(word, 60.0)]


# ---- What moves ------------------------------------------------------------------------------------------------------------------------

def key(m, name):
    """A, B, X or Y about its middle, its letter on it."""
    r, up = L.KEY["r"], L.KEY["up"]
    part = lathe("key", [(r, -1.5), (r, up - 0.75), (r - 0.2, up - 0.35), (r - 0.65, up - 0.08), (r - 1.4, up), (0.0, up + 0.1)], m["keys"], 28)
    part_tint(part, m["keys"], "matt")
    uv = PARTS.uv("key_" + name, 2 * r, 2 * r)
    paint(part, m["keys"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.8)
    return smoothed(part, 50.0)


def dpad(m):
    d, up = L.DPAD, L.DPAD["up"]
    plan_ = cross((0.0, 0.0), d["arm"], d["half"])
    rings = [[(x, y, z) for x, y in (inset(plan_, q) if q else plan_)] for q, z in ((0.0, -1.5), (0.0, up - 0.45), (0.14, up - 0.14), (0.45, up))]
    part = part_tint(solid("dpad", rings, m["keys"]), m["keys"], "matt")
    uv = PARTS.uv("dpad", 2 * d["arm"], 2 * d["arm"])
    paint(part, m["keys"], lambda co: uv(co.x + d["arm"], d["arm"] - co.y), lambda c, n, kind: n.z > 0.9)
    return smoothed(part, 30.0)


def power(m):
    """POWER's knob about its middle, a step across it."""
    (y0, y1), (z0, z1) = L.POWER["knob"], L.POWER["z"]
    long, tall = (y1 - y0) / 2, (z1 - z0) / 2 - 0.4
    parts = [box("power", -0.4, 0.45, -long, long, -tall, tall, m["gloss"]), box("power", 0.4, 0.95, -1.9, 1.6, -tall + 0.3, tall - 0.3, m["gloss"])]
    return part_tint(join(parts, "power"), m["gloss"], "knob")


def side(z):
    """How far in the shell's side has turned at height z."""
    e = L.EDGE["bottom"]
    return e - math.sqrt(max(0.0, e * e - max(0.0, L.BOTTOM + e - z) ** 2))


def stylus(m):
    """The stylus about its tip, lying along x as it does in its slot: its point, its barrel, and its head, flat underneath."""
    s = L.STYLUS
    (tip, long), r, length, neck = s["tip"], s["r"], s["length"], s["length"] - s["head"]
    profile = [(0.0, tip * 0.45), (0.35, tip), (long, tip * 1.1), (long + 0.02, 1.25), (s["cone"], r), (neck + 1.0, r)]
    turned = [(math.cos(2 * math.pi * k / 18), math.sin(2 * math.pi * k / 18)) for k in range(18)]
    shaft = solid("stylus", [[(x, q * c, q * d) for c, d in turned] for x, q in profile], m["gloss"])
    part_tint(shaft, m["gloss"], "pen")
    paint(shaft, m["gloss"], PARTS.swatch("tip"), lambda c, n, kind: c.x < long)
    low, wide = L.BOTTOM + 0.1 - s["z"], 2.62
    arch = [(wide, low)] + [(wide * math.cos(math.pi * k / 10), wide * math.sin(math.pi * k / 10)) for k in range(11)] + [(-wide, low)]
    end = lambda z: length - side(z + s["z"])  # noqa: E731                             # its end follows the shell's side
    sides = strip("head", [[(x if x < length else end(z), y * q, max(low, z * q)) for y, z in arch] for x, q in ((neck, 0.94), (neck + 0.4, 1.0), (length, 1.0))], m["gloss"], closed=True)
    collar = quads("collar", [([(neck, y * 0.94, max(low, z * 0.94)) for y, z in arch], (-1, 0, 0))], m["gloss"])
    levels = [low * (1 - k / 5) for k in range(5)] + [wide * math.sin(math.pi * k / 10) for k in range(6)]
    face_ = strip("end", [[(end(z), way * math.sqrt(max(0.0, wide * wide - max(0.0, z) ** 2)), z) for way in (-1, 1)] for z in levels], m["gloss"])
    return join([smoothed(shaft, 40.0)] + [smoothed(part_tint(part, m["gloss"], "pen"), 40.0) for part in (sides, collar, face_)], "stylus")


# ---- The focused clip --------------------------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    return smooth(phase(f, f0 - 2, f0)) * (1 - smooth(phase(f, f0 + hold, f0 + hold + 3)))


HELD = dict(spin=-45.0, pitch=-42.0)              # how the stylus is held: its head up, to the right and towards the viewer


def stylus_at(f):
    """The stylus's tip, from its place in its slot, and how far it has turned to be held."""
    rest = Vector((L.STYLUS["end"] - L.STYLUS["length"], L.STYLUS["y"], L.STYLUS["z"]))
    glass = L.FACE + L.FRAME_UP - L.SCREEN["down"] + 0.15
    over = lambda p, up: Vector((*L.on_glass(*p), glass + up)) - rest  # noqa: E731
    (o0, o1), (i0, i1), clear = L.STYLUS_OUT, L.STYLUS_IN, Vector((L.STYLUS["length"] + 7.0, 0.0, 0.0))
    if f <= o0 or f >= i1:
        return Vector(), 0.0
    if f < o1:
        return clear * smooth(phase(f, o0, o1)), 0.0
    if f >= i0:
        return clear * (1 - smooth(phase(f, i0, i1))), 0.0
    stops = [(o1, clear, 0.0)] + [(g, over(p, up), 1.0) for g, p, up in L.stylus_stops()] + [(i0, clear, 0.0)]
    k = next(i for i in range(1, len(stops)) if f <= stops[i][0])
    (f0, a, t0), (f1, b, t1) = stops[k - 1], stops[k]
    t = smooth(phase(f, f0, f1))
    lift = 26.0 * math.sin(math.pi * t) if t0 != t1 else 0.0          # over the console's edge on its way there and back
    return a.lerp(b, t) + Vector((0.0, 0.0, lift)), t0 + (t1 - t0) * t


def timeline(f):
    drawing = L.DRAW[0] <= f <= L.DRAW[1]
    where, held = stylus_at(f)
    if drawing:
        rest = Vector((L.STYLUS["end"] - L.STYLUS["length"], L.STYLUS["y"], L.STYLUS["z"]))
        where = Vector((*L.on_glass(*L.vine((f - L.DRAW[0]) / (L.DRAW[1] - L.DRAW[0]))), L.FACE + L.FRAME_UP - L.SCREEN["down"] + 0.15)) - rest
    walk = max(smooth(phase(f, a - 2, a + 1)) * (1 - smooth(phase(f, b, b + 3))) for a, b in L.WALKS)
    return {"stylus": Pose(*where, spin=HELD["spin"] * held, pitch=HELD["pitch"] * held), "power": Pose(y=L.POWER["travel"] * max(tap(f, L.ON - 3), tap(f, L.OFF - 3))),
            "dpad": Pose(roll=4.5 * walk), "a": Pose(z=-L.KEY["press"] * max(tap(f, f0) for f0 in L.HOPS)), "light": Pose() if L.ON <= f < L.OFF else Pose(scale=HIDDEN)}


# ---- Main ------------------------------------------------------------------------------------------------------------------------------

def lit(objects, turn=TILT, level=1.0):
    """Bakes the way each part faces on the card (ds_lite_layout.plastic) over its shade; the panes stay as they are. turn: from its frame."""
    for obj in objects:
        mesh = obj.data
        layer = mesh.color_attributes["Shade"]
        bright = {k for k, mat in enumerate(mesh.materials) if mat.name == "video"}
        for p in mesh.polygons:
            for i in p.loop_indices:
                v = 1.0 if p.material_index in bright else layer.data[i].color[0] * min(1.0, level * L.plastic(turn @ Vector(mesh.corner_normals[i].vector)))
                layer.data[i].color = (v, v, v, 1.0)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, f"ds_lite_{name}.png"))  # noqa: E731
    prints, parts_print, still = load("print"), load("parts"), load("still")
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(matt=prints, gloss=parts_print, keys=parts_print, video=still))

    fixed = shell(m) + face(m) + trough(m) + shoulders(m) + hinge(m) + volume(m) + fixed_keys(m) + stood(lid(m), LIFT)
    s, (y0, y1), (z0, z1) = L.STYLUS, L.POWER["knob"], L.POWER["z"]
    glow = light(m, "power", "green", 0.07)
    middle = Vector((sum(L.LIGHT_BARS["power"]) / 2, L.HINGE["y"], L.HINGE["z"] + L.HINGE["r"]))
    glow.data.transform(Matrix.Translation(-middle))
    parts = dict(stylus=(stylus(m), Vector((s["end"] - s["length"], s["y"], s["z"]))), power=(power(m), Vector((L.HALF, (y0 + y1) / 2, (z0 + z1) / 2))),
                 dpad=(dpad(m), Vector((*L.DPAD["at"], L.FACE))), a=(key(m, "a"), Vector((*L.KEYS["a"], L.FACE))), light=(glow, middle))
    for name, (part, at) in parts.items():
        part.name = part.data.name = name
        part.location = at
    moving = [part for name, (part, _) in parts.items() if name != "light"]
    shade(fixed + [p for p in moving if p.name != "stylus"], fixed + moving, reach=16.0, strength=0.6, rays=56, ground=L.BOTTOM)
    shade([parts["stylus"][0], glow], [], strength=0.0)
    lit(fixed + [p for p in moving if p.name != "stylus"])
    lit([parts["stylus"][0]], TILT @ Pose(**HELD).rotation().to_matrix(), 1.2)                 # as it is held, where it's seen
    finish("nds", join(fixed, "nds"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Nintendo DS", shaded=True)


if __name__ == "__main__":
    main()
