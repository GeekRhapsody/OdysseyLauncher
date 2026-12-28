"""The console theme's Game & Watch system model (godot/themes/console/models/systems/gameandwatch.glb): a Game & Watch Multi Screen,
open, a made-up game on its two screens.

Built in Blender from gameandwatch_layout.py's measurements, whose docstring says what the shapes are and how they were measured. Each half's
cream face is one sheet sunk in its brown rim, its wells let into it: the screens', behind a bevel, the keys', the screws', and in the lid
the trays the keys go into when it shuts. The lower half's wall stands in under its front lip, bevelled to its underside; the lid's back is a
wide bevel round a brushed metal plate. The hinge's barrels, the ribbon and the latch join them. The printing is one texture
(gameandwatch_print.py). Cream plastic burns out under the launcher's lights, so everything is shaded by the way it faces
(gameandwatch_layout.plastic) over relief.shade's shade.

The two screens are one `video` material: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/gameandwatch.mp4, drawn by gameandwatch_video.py), the upper screen's picture above the lower's, starting it
again each time the clip loops (A6 Card videos); otherwise they show its first frame, the clock.

A node tree (card.finish()): the root (the turn to a three-quarter view, gameandwatch_layout.YAW and PITCH; then the model spec's fit)
holding the lower half; the lower half holding the +Control Pad, GAME A, JUMP and the lid (its origin on the hinge).

The `focused` clip (10 s, looping): GAME A is pressed and the game ticks along on both screens, the +Control Pad rocking the explorer's way
and JUMP pressed at each leap (gameandwatch_layout.TICKS, which the video keeps to too); then the handheld shuts with a snap and springs open
again, back to the clock.

Four materials (gloss, matt, metal, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/gameandwatch_print.py artifacts/gameandwatch
    blender -b --factory-startup --python tools/console-models/gameandwatch.py -- artifacts/gameandwatch godot/themes/console/models/systems/gameandwatch.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gameandwatch_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit, opened, pane, round_barrel  # noqa: E402
from clip import Pose, back_out, ease_in, phase  # noqa: E402
from ds_lite import circle, cross, rectangle, tap  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

ROUGHNESS = dict(gloss=0.42, matt=0.62, metal=0.45, video=0.3)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
VIDEO, UPPER, LOWER = L.VIDEO
HINGE = dict(L.HINGE, y=L.AXIS[0], z=L.AXIS[1])
LIFT = opened(HINGE, L.OPEN)
TILT = (Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")).to_3x3()
THIN = 0.72                                     # the least shade on the edges about a pixel wide in the grid


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def view_uv(name, across, up):
    """UVs for a face printed with the region `name`: across(co) and up(co) in the millimetres of its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    rx, ry, rw, rh = L.REGIONS[name]

    def uv(co):
        a, b = (across(co) - x0) / (x1 - x0), (y1 - up(co)) / (y1 - y0)
        if name in L.ON_SIDE:                                                # turned a quarter clockwise: its top at the right
            a, b = 1 - b, a
        return (rx + a * rw) / L.ATLAS, 1 - (ry + b * rh) / L.ATLAS
    return uv


def oblong(at, size, n=7):
    """A stadium's outline, anticlockwise."""
    (x, y), (w, h) = at, size
    r, half = h / 2, (w - h) / 2
    return [(x + sx * half + r * math.cos(math.radians(a0 + 180 * k / n)), y + r * math.sin(math.radians(a0 + 180 * k / n)))
            for sx, a0 in ((1, -90), (-1, 90)) for k in range(n + 1)]


def around(side, front, back, r, z, n=4):
    """A ring round a half, anticlockwise from its right front corner, its corners r round; z(y) or a height."""
    level = z if callable(z) else lambda y: z
    out = []
    for cx, cy, a0 in ((side - r, front + r, -90), (side - r, back - r, 0), (-side + r, back - r, 90), (-side + r, front + r, 180)):
        out += [(cx + r * math.cos(math.radians(a0 + 90 * k / n)), cy + r * math.sin(math.radians(a0 + 90 * k / n))) for k in range(n + 1)]
    return [(x, y, level(y)) for x, y in out]


def slope(front, back):
    """A height that runs from one value at the front to another at the back."""
    return lambda y: front + (back - front) * min(1.0, max(0.0, (y - L.FRONT) / (L.BACK - L.FRONT)))


# ---- The two faces ---------------------------------------------------------------------------------------------------------------

def windowed(name, outline, window, holes, height, uv, m, extra=(), step=3.0):
    """A cream face with a screen's bevelled window and holes cut in it: its sheet, the bevel, and the dark walls down to the LCD."""
    s, (low, high) = L.SCREEN, window
    rim = rectangle(s["half"] + s["bevel"], low - s["bevel"], high + s["bevel"], s["r"] + 0.6, 4)
    glass = rectangle(s["half"], low, high, s["r"], 4)
    sheet = CutSheet()
    sheet.cut([(outline, True), (rim, True)] + [(hole, True) for hole in holes] + list(extra), height)
    into = lambda x, y: inside(outline, x, y) and not inside(rim, x, y) and not any(inside(hole, x, y) for hole in holes)  # noqa: E731
    sheet.fill(into, height, step)
    face = sheet.build(name, into, m["matt"])
    paint(face, m["matt"], uv, lambda c, n, kind: True)
    level = height(0.0, low)
    bevel = strip("bevel", [[(x, y, level - s["down"]) for x, y in glass[::-1]], [(x, y, level) for x, y in rim[::-1]]], m["matt"], closed=True)
    walls = strip("walls", [[(x, y, level - s["down"] - s["under"]) for x, y in glass[::-1]], [(x, y, level - s["down"]) for x, y in glass[::-1]]], m["gloss"], closed=True)
    return [smoothed(face, 40.0), smoothed(tint(bevel, m["matt"], "cream"), 40.0), tint(walls, m["gloss"], "dark")], level - s["down"] - s["under"]


def screen(m, window, level, rect):
    """An LCD's pane at the bottom of its window."""
    return pane("pane", dict(half=L.SCREEN["half"], r=L.SCREEN["r"]), window, level, rect, VIDEO, m["video"], n=4)


def lower_holes():
    """What is let into the lower face: each hole's outline, how deep, and its wall's and floor's tones."""
    d, half = L.DPAD, [v / 2 + 0.1 for v in L.SMALL["size"]]
    out = [(cross(d["at"], d["arm"] + d["well"], d["half"] + d["well"], 0.4), 2.8, "dark"), (circle(L.JUMP["at"], L.JUMP["r"] + 0.25, 28), 3.0, "dark")]
    out += [(oblong((L.SMALL["x"], y), (2 * half[0], 2 * half[1])), 2.4, "dark") for y in L.SMALL["y"].values()]
    return out + [(circle(at, L.HOLE, 14), 1.0, "white") for at in L.HOLES.values()]


def lower_face(m):
    f, mid = L.FACE, L.MIDDLE
    x, (y0, y1), r = f["x"], f["y"], f["r"]
    corner = lambda cx, cy, a0: [(cx + r * math.cos(math.radians(a0 + 22.5 * k)), cy + r * math.sin(math.radians(a0 + 22.5 * k))) for k in range(5)]  # noqa: E731
    edge = (corner(x - r, y0 + r, -90) + corner(x - r, y1 - r, 0) + [(mid["x"], y1), (mid["x"], mid["y"]), (-mid["x"], mid["y"]), (-mid["x"], y1)]
            + corner(-x + r, y1 - r, 90) + corner(-x + r, y0 + r, 180))
    holes = lower_holes()
    uv = view_uv("lower", lambda co: co.x, lambda co: co.y)
    parts, level = windowed("face", edge, L.LOWER_LCD, [hole for hole, _, _ in holes], lambda x, y: 0.0, uv, m)
    paint(parts[0], m["metal"], uv, lambda c, n, kind: any(a < c.x < b for a, b in (L.SHEETS["left"], L.SHEETS["right"])) and L.SHEETS["y"][0] < c.y < L.SHEETS["y"][1])
    for hole, deep, tone in holes:
        parts += well(hole, lambda x, y, h: (x, y, h), deep, m["matt"], tone, tone, tint=tint)
    deep, behind = -2.0, mid["y"]
    back = quads("behind", [([(-mid["x"], behind, 0.0), (mid["x"], behind, 0.0), (mid["x"], behind, deep), (-mid["x"], behind, deep)], (0, 1, 0)),
                            ([(-mid["x"], y1, deep), (mid["x"], y1, deep), (mid["x"], behind, deep), (-mid["x"], behind, deep)], (0, 0, -1))]
                 + [([(w * mid["x"], y1, 0.0), (w * mid["x"], behind, 0.0), (w * mid["x"], behind, deep), (w * mid["x"], y1, deep)], (w, 0, 0)) for w in (1, -1)], m["matt"])
    return parts + [tint(back, m["matt"], "cream"), screen(m, L.LOWER_LCD, level, LOWER)]


def tray_w(x, v):
    """The lid's face off the axis: flat, its two trays sunk in it, deeper towards its top, where the +Control Pad and JUMP go."""
    t = L.TRAYS
    (x0, x1), (v0, v1), s = t["x"], t["v"], t["slope"]
    edge = min(abs(x) - x0, x1 - abs(x), v - v0, v1 - v)
    if edge <= 0.0:
        return L.UP
    k = min(1.0, max(0.0, (v - t["step"]) / s))
    floor = t["shallow"] + (t["deep"] - t["shallow"]) * k
    return L.UP - floor * min(1.0, edge / s)


def upper_face(m):
    x, (v0, v1), r = L.FACE["x"], L.LID_FACE, L.FACE["r"]
    corner = lambda cx, cy, a0: [(cx + r * math.cos(math.radians(a0 + 22.5 * k)), cy + r * math.sin(math.radians(a0 + 22.5 * k))) for k in range(5)]  # noqa: E731
    mid, low = L.MIDDLE["x"], L.LID_MIDDLE
    edge = [(-mid, v0), (-mid, low), (mid, low), (mid, v0)] + corner(x - r, v0 + r, -90) + corner(x - r, v1 - r, 0) + corner(-x + r, v1 - r, 90) + corner(-x + r, v0 + r, 180)
    t = L.TRAYS
    lines = []
    for way in (1, -1):
        for d in (0.0, t["slope"]):
            a, b = sorted((way * (t["x"][0] + d), way * (t["x"][1] - d)))
            lines.append(([(a, t["v"][0] + d), (b, t["v"][0] + d), (b, t["v"][1] - d), (a, t["v"][1] - d)], True))
        a, b = sorted((way * t["x"][0], way * t["x"][1]))
        lines += [([(a, y), (b, y)], False) for y in (t["step"], t["step"] + t["slope"])]
        lines += [([(way * t["x"][k], t["v"][j]), (way * (t["x"][k] + (t["slope"] if k == 0 else -t["slope"])), t["v"][j] + (t["slope"] if j == 0 else -t["slope"]))], False)
                  for k in (0, 1) for j in (0, 1)]
    screws = [circle(at, L.SCREW["well"], 18) for at in L.SCREWS]
    title = oblong((0.0, sum(L.TITLE["v"]) / 2), (2 * L.TITLE["half"], L.TITLE["v"][1] - L.TITLE["v"][0]), 9)
    uv = view_uv("upper", lambda co: co.x, lambda co: co.y)
    parts, level = windowed("lid_face", edge, L.UPPER_LCD, screws + [title], tray_w, uv, m, lines)
    for (sx, sv), hole in zip(L.SCREWS, screws):
        top = tray_w(sx, sv)
        parts += well(hole, lambda x, y, h, z=top: (x, y, z + h), L.SCREW["down"], m["matt"], "well", "well", tint=tint)
        head = lathe("screw", [(L.SCREW["r"], -0.2), (L.SCREW["r"], 0.25), (L.SCREW["r"] - 0.3, 0.45), (0.0, 0.5)], m["metal"], 14)
        paint(head, m["metal"], view_uv("screw", lambda co: co.x, lambda co: co.y), lambda c, n, kind: True)
        head.data.transform(Matrix.Translation((sx, sv, top - L.SCREW["down"])))
        parts.append(smoothed(head, 50.0))
    raised = solid("title", [[(x, y, L.UP + h) for x, y in ring] for ring, h in ((title, -0.1), (title, L.TITLE["up"] - 0.1), (inset(title, 0.12), L.TITLE["up"]))], m["metal"])
    paint(raised, m["metal"], uv, lambda c, n, kind: True)
    return parts + [raised, screen(m, L.UPPER_LCD, level, UPPER)]


# ---- The brown case --------------------------------------------------------------------------------------------------------------

def rim(side, y0, y1, level, high, inner=0.25):
    """The rim's inside, from the cream face up over its top: rings (side, front, back, radius, height), the outermost first."""
    f = L.FACE
    return [(f["x"] + inner, y0 - inner, y1 + 0.02, f["r"], high), (f["x"], y0, y1, f["r"], level)]


def lower_case(m):
    foot, p, front, back, hang = L.FOOT, L.PLINTH, L.FRONT, L.BACK, 1.4
    wall = front + L.LIP["over"]
    behind = 0.02                                                            # at the back the rim is level with the face
    rings = [
        around(p["x"], *p["y"], 0.8, p["z"]), around(p["x"], *p["y"], 0.8, foot["z"]),
        around(L.HALF - foot["side"] - 0.5, wall + foot["front"][0], back - foot["back"][0], hang, foot["z"]),
        around(L.HALF - foot["side"], wall + 0.25, back - 0.3, hang, slope(foot["front"][1] - 0.35, foot["back"][1] - 0.35)),
        around(L.HALF - foot["side"], wall, back, hang, slope(foot["front"][1] + 0.35, foot["back"][1] + 0.35)),
        around(L.HALF - 0.12, wall, back, hang, L.LIP["z"]), around(L.HALF, front, back, hang, L.LIP["z"] + 0.05),
        around(L.HALF, front, back, hang, slope(L.RIM - 0.45, behind - 0.45)), around(L.HALF - 0.12, front + 0.12, back - 0.12, hang, slope(L.RIM - 0.12, behind - 0.12)),
        around(L.HALF - 0.45, front + 0.45, back - 0.3, hang - 0.3, slope(L.RIM, behind))]
    f = L.FACE
    rings += [around(f["x"] + 0.15, -0.15, f["y"][1] + 0.05, f["r"], slope(L.RIM, behind)), around(f["x"], 0.0, f["y"][1], f["r"], 0.0)]
    case = smoothed(tint(strip("case", rings, m["gloss"], closed=True), m["gloss"], "brown"), 32.0)
    under = quads("under", [([(x, y, p["z"]) for x, y, _ in rings[0]], (0, 0, -1))], m["gloss"])
    paint(under, m["gloss"], view_uv("under", lambda co: -co.x, lambda co: co.y), lambda c, n, kind: True)
    return [case, under]


def catch(m):
    """The notch in the front's rim that the latch goes into: a dark mouth on the lip, and the tongue it holds."""
    n, y = L.NOTCH, L.FRONT
    mouth = quads("mouth", [([(-n["x"], y - 0.04, L.RIM - 0.1), (n["x"], y - 0.04, L.RIM - 0.1), (n["x"], y - 0.04, L.LIP["z"]), (-n["x"], y - 0.04, L.LIP["z"])], (0, -1, 0)),
                            ([(-n["x"], y - 0.04, L.RIM + 0.03), (n["x"], y - 0.04, L.RIM + 0.03), (n["x"], y + n["deep"], L.RIM + 0.03), (-n["x"], y + n["deep"], L.RIM + 0.03)], (0, 0, 1))], m["gloss"])
    tongue = quads("tongue", [([(-n["tongue"], y - 0.06, L.RIM + 0.3), (n["tongue"], y - 0.06, L.RIM + 0.3), (n["tongue"], y + n["deep"], L.RIM + 0.3), (-n["tongue"], y + n["deep"], L.RIM + 0.3)], (0, 0, 1)),
                              ([(-n["tongue"], y - 0.06, L.RIM + 0.3), (n["tongue"], y - 0.06, L.RIM + 0.3), (n["tongue"], y - 0.06, L.RIM - 0.9), (-n["tongue"], y - 0.06, L.RIM - 0.9)], (0, -1, 0))]
                   + [([(w * n["tongue"], y - 0.06, L.RIM + 0.3), (w * n["tongue"], y + n["deep"], L.RIM + 0.3), (w * n["tongue"], y + n["deep"], L.RIM - 0.9), (w * n["tongue"], y - 0.06, L.RIM - 0.9)], (w, 0, 0)) for w in (1, -1)],
                   m["gloss"])
    return [tint(mouth, m["gloss"], "bore"), tint(tongue, m["gloss"], "brown")]


def lid_case(m):
    """The lid's walls, the wide bevel to its back, the frame round the plate, and the plate, in its own frame."""
    d, f = L.LID, L.FACE
    (v0, v1), high, r = d["v"], L.UP + L.RIM, 1.4
    b = d["bevel"]
    rows = [(0.0, d["side"] + 0.35, r), (0.0, high - 0.45, r), (0.12, high - 0.12, r), (0.45, high, r - 0.3)]
    rings = [around(L.HALF - b - d["frame"] - 0.1, v0 + b + d["frame"] + 1.2, v1 - b - d["frame"] - 0.1, 0.5, d["back"] + d["sunk"]),
             around(L.HALF - b - d["frame"], v0 + b + d["frame"] + 1.1, v1 - b - d["frame"], 0.5, d["back"]),
             around(L.HALF - b, v0 + b + 1.1, v1 - b, 0.4, d["back"]), around(L.HALF - 0.2, v0 + 0.2, v1 - 0.2, r, d["side"] - 0.1)]
    rings += [around(L.HALF - q, v0 + q, v1 - q, rr, w) for q, w, rr in rows]
    rings += [around(f["x"] + 0.15, L.LID_FACE[0] - 0.05, L.LID_FACE[1] + 0.15, f["r"], lambda y: high if y > 10 else L.UP + 0.02), around(f["x"], *L.LID_FACE, f["r"], L.UP)]
    case = smoothed(tint(strip("lid_case", rings, m["gloss"], closed=True), m["gloss"], "brown"), 32.0)
    plate = quads("lid_plate", [([(x, y, w) for x, y, w in rings[0]], (0, 0, -1))], m["metal"])
    low, top = L.VIEWS["lid"][2:]
    paint(plate, m["metal"], view_uv("lid", lambda co: co.x, lambda co: low + top - co.y), lambda c, n, kind: True)
    mid, low = L.MIDDLE["x"], L.LID_MIDDLE
    ends = quads("lid_end", [([(-mid, low, L.UP), (mid, low, L.UP), (mid, low, L.UP - 4.0), (-mid, low, L.UP - 4.0)], (0, -1, 0))]
                 + [([(w * mid, low, L.UP), (w * mid, L.LID_FACE[0], L.UP), (w * mid, L.LID_FACE[0], L.UP - 4.0), (w * mid, low, L.UP - 4.0)], (w, 0, 0)) for w in (1, -1)], m["matt"])
    return [case, plate, tint(ends, m["matt"], "cream")]


def latch(m):
    """The latch at the lid's far end: a plate standing past its rim, hooked at its tip."""
    d = L.LATCH
    (v0, v1), (w0, w1), hook = d["v"], d["w"], d["hook"]
    side = [(v0, w0 - 1.6), (v0 + 0.6, w0 - 1.6), (v1, w0), (v1, w1 - 0.5), (v1 - 0.5, w1), (v0, w1), (v0 - 0.05, w1 - hook), (v0 + 0.7, w1 - hook - 0.5), (v0 + 0.7, L.UP + 0.4), (v0, L.UP + 0.4)]
    part = solid("latch", [[(x, v, w) for v, w in side] for x in (-d["x"], d["x"])], m["gloss"])
    return smoothed(tint(part, m["gloss"], "brown"), 30.0)


# ---- The hinge -------------------------------------------------------------------------------------------------------------------

def tube(name, x0, x1, r, mat, tone, ends=(True, True), steps=18):
    """A round bar along the hinge's axis, about it, its ends closed."""
    parts = [round_barrel(name, r, x0, x1, 0.0, 360.0, mat, steps)]
    ring = [(r * math.cos(2 * math.pi * k / steps), r * math.sin(2 * math.pi * k / steps)) for k in range(steps)]
    parts += [quads(name, [([(x, a, b) for a, b in ring], (way, 0, 0))], mat) for x, way, there in ((x0, -1, ends[0]), (x1, 1, ends[1])) if there]
    return smoothed(tint(join(parts, name), mat, tone), 50.0)


def barrels(m, outer):
    """The barrels about the axis: the outer halves turn with the lower half, the inner ones with the lid, their pins with them."""
    h, parts = HINGE, []
    pin, r = h["pin"]
    for way in (1, -1):
        spans = [(h["split"], h["end"], h["r"], "brown")] if outer else [(h["inner"], h["split"], h["r"], "brown"), (pin, h["inner"], r, "bore")]
        parts += [tube("barrel", *sorted((way * a, way * b)), radius, m["gloss"], tone) for a, b, radius, tone in spans]
        if outer:
            bore = [(way * (h["end"] + 0.03), h["bore"] * math.cos(2 * math.pi * k / 14), h["bore"] * math.sin(2 * math.pi * k / 14)) for k in range(14)]
            parts.append(tint(quads("bore", [(bore, (way, 0, 0))], m["gloss"]), m["gloss"], "bore"))
    return parts


def ribbon(m, edge, way):
    """Half of the ribbon, from a half's edge (y, z) off the axis to the axis itself, both its sides."""
    x = L.RIBBON["x"]
    ends = [(edge[0] * (1 - t), edge[1] * (1 - t) - 0.5 * math.sin(math.pi * t) * 0.6) for t in (0.0, 0.34, 0.67, 1.0)]
    rows = [[(sx * x, y, z) for y, z in ends] for sx in (-1, 1)]
    uv = view_uv("ribbon", lambda co: co.x, lambda co: 2.0 + way * abs(co.y) * 0.8)
    parts = [strip("ribbon", order, m["matt"]) for order in (rows, rows[::-1])]
    for part in parts:
        paint(part, m["matt"], uv, lambda c, n, kind: True)
    return [smoothed(part, 60.0) for part in parts]


def about_axis(parts):
    """Parts built about the hinge's axis, in the lower half's frame."""
    for part in parts:
        part.data.transform(Matrix.Translation((0.0, HINGE["y"], HINGE["z"])))
    return parts


# ---- The keys --------------------------------------------------------------------------------------------------------------------

def dpad(m):
    d, up = L.DPAD, L.DPAD["up"]
    plan = cross((0.0, 0.0), d["arm"], d["half"], 0.35)
    rings = [[(x, y, z) for x, y in (inset(plan, q) if q else plan)] for q, z in ((0.0, -1.8), (0.0, up - 0.5), (0.16, up - 0.15), (0.5, up))]
    part = tint(solid("dpad", rings, m["gloss"]), m["gloss"], "key")
    paint(part, m["gloss"], view_uv("dpad", lambda co: co.x, lambda co: co.y), lambda c, n, kind: n.z > 0.9)
    return smoothed(part, 30.0)


def jump(m):
    r, up = L.JUMP["r"], L.JUMP["up"]
    part = lathe("jump", [(r, -1.8), (r, up - 0.6), (r - 0.2, up - 0.25), (r - 0.65, up - 0.05), (r - 1.4, up), (0.0, up + 0.05)], m["matt"], 28)
    return smoothed(tint(part, m["matt"], "rubber"), 50.0)


def small_key(m, name):
    (w, h), up = L.SMALL["size"], L.SMALL["up"]
    plan = oblong((0.0, 0.0), (w, h))
    rings = [[(x, y, z) for x, y in (inset(plan, q) if q else plan)] for q, z in ((0.0, -1.5), (0.0, up - 0.4), (0.15, up - 0.12), (0.5, up))]
    return smoothed(tint(solid(name, rings, m["matt"]), m["matt"], "rubber"), 40.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

def presses(kinds):
    """The frames at which the explorer takes a step of these kinds."""
    places = [tick[0] for tick in L.TICKS]
    return [(L.START + k * L.TICK, now) for k, (before, now) in enumerate(zip([""] + places, places)) if k and now != before and now.split("_")[0] in kinds]


def timeline(f):
    steps = [(tap(f, f0, 1), L.PADS[place.split("_")[0]]) for f0, place in presses(L.PADS)]
    side, ahead = (sum(p * way[axis] for p, way in steps) for axis in (0, 1))
    if f < L.OPENS:
        shut = ease_in(phase(f, L.SHUT, L.SHUT_AT))
    else:
        shut = 1 - back_out(phase(f, L.OPENS, L.OPENED), 1.2)
    leaps = [f0 for f0, place in presses(("leap", "hop"))]
    return {"dpad": Pose(roll=5.0 * side, pitch=-5.0 * ahead), "game_a": Pose(z=-L.SMALL["press"] * tap(f, L.PRESS + 2, 3)),
            "jump": Pose(z=-L.JUMP["press"] * max(tap(f, f0, 3) for f0 in leaps)), "lid": Pose(pitch=(180.0 - L.OPEN) * shut)}


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def least(objects, level):
    """No corner darker than level."""
    for obj in objects:
        for item in obj.data.color_attributes["Shade"].data:
            v = max(level, item.color[0])
            item.color = (v, v, v, 1.0)


def evened(objects, on_lid):
    """The trays' and the windows' slopes, about a pixel wide in the grid, where the launcher's coloured lights break them into dashes: what looks
    down at the table on the lid is lit from below only, a dark red, and what looks left a dark violet, so they keep their colour but for some of
    that."""
    for obj in objects:
        layer = obj.data.color_attributes["Shade"]
        for item, normal in zip(layer.data, obj.data.corner_normals):
            if normal.vector.y < -0.3 and on_lid:
                item.color = (0.73, 1.0, 0.98, 1.0)
            elif normal.vector.x < -0.3:
                item.color = (0.85, 0.82, 0.50, 1.0)


def tinted(objects, turn):
    """Takes the launcher's lights' colours back out of every part, the screens too, by the way it faces on the card."""
    for obj in objects:
        mesh = obj.data
        layer = mesh.color_attributes["Shade"]
        for item, normal in zip(layer.data, mesh.corner_normals):
            item.color = (*(v * k for v, k in zip(item.color, L.cast(turn @ Vector(normal.vector)))), 1.0)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    prints, still = (bpy.data.images.load(os.path.join(images, f"gameandwatch_{name}.png")) for name in ("print", "still"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(gloss=prints, matt=prints, metal=prints, video=still))

    y, z = L.AXIS
    lower = lower_face(m) + lower_case(m) + catch(m) + about_axis(barrels(m, True) + ribbon(m, (L.MIDDLE["y"] - y, -0.04 - z), -1))
    for name in ("game_b", "time"):
        key = small_key(m, name)
        key.data.transform(Matrix.Translation((L.SMALL["x"], L.SMALL["y"][name], 0.0)))
        lower.append(key)
    lid = upper_face(m) + lid_case(m) + [latch(m)] + barrels(m, False) + ribbon(m, (L.LID_MIDDLE, L.UP - 0.04), 1)
    for part in lid:                                                         # where it stands, for the shade
        part.matrix_world = LIFT
    keys = dict(dpad=(dpad(m), Vector((*L.DPAD["at"], 0.0))), game_a=(small_key(m, "game_a"), Vector((L.SMALL["x"], L.SMALL["y"]["game_a"], 0.0))),
                jump=(jump(m), Vector((*L.JUMP["at"], 0.0))))
    for part, at in keys.values():
        part.location = at
    moving = [part for part, _ in keys.values()]
    fixed = lower + moving
    raised = ("title", "screw", "ribbon")                                      # too low to shade the face they lie on
    shade(fixed + lid, [o for o in fixed + lid if not o.name.startswith(raised)], reach=70.0, strength=0.75, rays=64)
    least([o for o in fixed + lid if o.name.startswith(("case", "lid_case", "bevel"))], THIN)
    least([o for o in fixed + lid if o.name.startswith(raised)], 0.94)
    back = [part for part in lid if part.name.startswith("lid_plate")]          # seen when it is shut, so lit for that
    for group, turn in ((fixed, TILT), ([part for part in lid if part not in back], TILT @ LIFT.to_3x3()), (back, TILT @ opened(HINGE, 180.0).to_3x3())):
        lit(group, L.plastic, turn)
        tinted(group, turn)
        evened([part for part in group if part.name.startswith(("lid_face", "bevel"))], group is not fixed)
    for part in lid:
        part.matrix_world = Matrix.Identity(4)
    whole = join(lid, "lid")
    whole.rotation_euler = (math.radians(L.OPEN), 0.0, 0.0)
    parts = dict(keys, lid=(whole, Vector((0.0, y, z))))
    for name, (part, _) in parts.items():
        part.name = part.data.name = name
    finish("gameandwatch", join(lower, "gameandwatch"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Game & Watch", shaded=True)


if __name__ == "__main__":
    main()
