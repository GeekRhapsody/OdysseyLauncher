"""The console theme's PlayStation system model (godot/themes/console/models/systems/psx.glb): the grey SCPH-1002 and the controller
it came with, a disc going in.

Built in Blender from psx_layout.py's measurements, whose docstring says what the shapes are and how they were measured. Each pod is
a wall through the outline psx_layout.pod_plan() gives at each height (its ends splaying towards the seam, its edges rounded, the
lid's well cut into it), its top a sheet with the buttons' wells in it. Between them the strip and the front with its two openings,
each with the memory card's shutter over the controller's port; the well's floor with the drive's mechanism; the ports' panel in the
back. The fins stand off both ends on their shelf, and the bottom shell and the base are under it all. The printing is psx_print.py's.
The launcher draws no shadows, so what the hollows hold is baked into the vertex colours (relief.shade). The controller is psx_pad.py's,
its cable to its plug (plugs.py's) in port 1.

A node tree (card.finish()): a root (POSE: the turn to a three-quarter view; then the model spec's fit) holding the set; the set
holding the lid, one piece with the plate behind it, on its hinge; POWER, OPEN, the power light lit, the disc (Odyssey, a made-up
game: its label, and the PlayStation's black data side) and the controller's d-pad, START and four buttons. The disc waits on the
turntable shrunk to nothing and the light is shrunk to nothing, so at rest the card is the console with its lid shut.

The `focused` clip (10 s, looping) plays a game: OPEN goes down and the lid springs up; the disc comes in over the front, flipping
over to flash its black side, and settles on the turntable; the lid shuts with a bounce, POWER goes down and its light comes on, green,
the only one the console has; START, then the d-pad rocks while the buttons fire. Later POWER again and the light goes off; OPEN,
the lid springs up, the disc rises spinning and goes, and the lid shuts.

Four materials (print, disc; the controller's pad and gloss) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/psx_print.py artifacts/psx
    blender -b --factory-startup --python tools/console-models/psx.py -- artifacts/psx godot/themes/console/models/systems/psx.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psx_layout as L  # noqa: E402
import psx_pad  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import box, join, material, new_object  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

POSE = (0.0, 52.0)           # degrees about the vertical, then about the horizontal: square on, its top tipped up towards the viewer
ROUGHNESS = dict(print=0.5, disc=0.5)
OPEN = 64.0                  # degrees the lid opens
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
TOP_UV = PRINT.uv("top", L.WIDTH, L.DEPTH)


def everywhere(c, n, kind):
    return True


def top_uv(co):
    """The top seen from above."""
    return TOP_UV(co[0] + L.WIDTH / 2, L.FRONT_Y + L.DEPTH - co[1])


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def tinted(obj, m, tone="case"):
    return tint(obj, m["print"], tone)


def circle(cx, cy, r, segments=40):
    return [(cx + r * math.cos(2 * math.pi * k / segments), cy + r * math.sin(2 * math.pi * k / segments)) for k in range(segments)]


def front_at(u, v, h, y=L.STRIP["y"]):
    """A point of the front, h out of it: (across, up)."""
    return u, y - h, v


def back_at(y):
    """The same for a face looking back at y: across it is from the console's right."""
    return lambda u, v, h: (-u, y + h, v)


def printed_behind(obj, m, region, view):
    """Prints a part of the back, seen from behind."""
    x0, x1, z0, z1 = view
    uv = PRINT.uv(region, x1 - x0, z1 - z0)
    paint(obj, m["print"], lambda co: uv(x1 - co.x, z1 - co.z), lambda c, n, kind: n.y > 0.9)
    return obj


# ---- The pods ----------------------------------------------------------------------------------------------------------

def mirrored(points, side):
    return points if side > 0 else [(-p[0], *p[1:]) for p in reversed(points)]


def level(z):
    """A pod's plan at a height: its ends splay from its top down to the seam."""
    t = (z - L.SEAM) / (L.TOP - L.SEAM)
    return tuple(a + (b - a) * t for a, b in zip(L.POD["seam"], L.POD["top"]))


def pod_rows(side):
    """A pod's wall: its outline at each height, its edges rounding over to its top (more along its end than in front and behind),
    the lid's well sloping out to it."""
    rows = [mirrored([(x, y, z) for x, y in L.pod_plan(level(z))], side) for z in (L.SEAM + 0.5, 22.0, 35.0)]
    edge, end, w = L.ROUND["edge"], L.ROUND["side"], L.WELL
    first, plain = 6 + 5, L.pod_plan(level(L.TOP))
    for a in (0, 25, 50, 70, 90):
        out, up = 1 - math.cos(math.radians(a)), 1 - math.sin(math.radians(a))
        row = []
        for k, (x, y) in enumerate(L.pod_plan(level(L.TOP), (edge * out, end * out), w["r"] + w["lip"] * (1 - up))):
            turn = (k - first) / 5 if k < first + 6 else (first + 6 + 14 + 5 - k) / 5 + 0.0       # round the front corner, along the end, round the back
            share = min(1.0, max(0.0, turn))
            drop = w["drop"] if 50 <= k <= 78 and math.hypot(plain[k][0], plain[k][1] - L.LID["y"]) < w["r"] + 0.1 else edge + (end - edge) * share
            row.append((x, y, L.TOP - drop * up))
        rows.append(mirrored(row, side))
    return rows


def pod(m, side):
    rows = pod_rows(side)
    count = len(rows[0])
    flat = range(36, 42) if side > 0 else range(count - 1 - 42, count - 1 - 36)        # the middle of its back
    wall = strip("pod", rows, m["print"], closed=True, keep=lambda r, i: not (r < 2 and i in flat))
    parts = [smoothed(tinted(wall, m), 50.0), back_wall(m, side, rows, flat)]
    ring = [(x, y) for x, y, _ in rows[-1]]
    holes = [circle(x, y, r + lip, 48) for x, y, r, lip, _ in L.BUTTONS.values() if x * side > 0]
    sheet = CutSheet()
    sheet.cut([(ring, True)] + [(hole, True) for hole in holes], lambda x, y: L.TOP)
    keep = lambda x, y: inside(ring, x, y) and not any(inside(hole, x, y) for hole in holes)  # noqa: E731
    sheet.fill(keep, lambda x, y: L.TOP, 9.0)
    top = sheet.build("pod_top", keep, m["print"])
    paint(top, m["print"], top_uv, everywhere)
    return parts + [top]


def back_wall(m, side, rows, flat):
    """The middle of a pod's back, PARALLEL I/O or AC IN sunk in it."""
    first, last = flat[0], flat[-1] + 1
    region, view, port = ("parallel", L.PARALLEL_VIEW, L.PARALLEL) if side > 0 else ("power_in", L.POWER_VIEW, L.AC_IN)
    # In (-x, z), so that it is seen from behind.
    edge = [(-rows[0][k][0], rows[0][k][2]) for k in range(first, last + 1)] + [(-rows[1][last][0], rows[1][last][2])]
    edge += [(-rows[2][k][0], rows[2][k][2]) for k in range(last, first - 1, -1)] + [(-rows[1][first][0], rows[1][first][2])]
    out = lambda z: rows[0][first][1] + (rows[2][first][1] - rows[0][first][1]) * (z - rows[0][first][2]) / (rows[2][first][2] - rows[0][first][2])  # noqa: E731
    (x0, x1), (z0, z1) = port["x"], port["z"]
    z0 = max(z0, L.SEAM + 0.9)
    hole = rounded(-(x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, port["r"], 3)
    sheet = CutSheet()
    sheet.cut([(edge, True), (hole, True)], lambda u, v: 0.0)
    keep = lambda u, v: inside(edge, u, v) and not inside(hole, u, v)  # noqa: E731
    sheet.fill(keep, lambda u, v: 0.0, 9.0)
    face = sheet.build("pod_back", keep, m["print"], lambda u, v, h: (-u, out(v), v))
    if sum(p.normal.y for p in face.data.polygons) < 0:
        face.data.flip_normals()
    parts = [tinted(face, m)]
    floor = out((z0 + z1) / 2) - port["deep"]
    parts += well(hole, lambda u, v, h: (-u, out(v) + h, v), port["deep"], m["print"], "case", "case", bed=lambda u, v: (-u, floor, v), tint=tint)
    printed_behind(parts[-1], m, region, view)
    (a, b), high = port["name"], view[3]
    name = quads("name", [([(b, out(z1 + 0.6) + 0.04, z1 + 0.6), (a, out(z1 + 0.6) + 0.04, z1 + 0.6), (a, out(high) + 0.04, high), (b, out(high) + 0.04, high)], (0, 1, 0))], m["print"])
    return join(parts + [printed_behind(name, m, region, view)], "pod_back")


def button_wells(m):
    """Round each button, a slope down to the dark gap round its cap."""
    parts, g = [], L.BUTTON
    for x, y, r, lip, drop in L.BUTTONS.values():
        rows = lambda pairs, x=x, y=y: [[(px, py, z) for px, py in reversed(circle(x, y, rr, 48))] for rr, z in pairs]  # noqa: E731
        slope = strip("slope", rows(((r + g["gap"], L.TOP - drop), (r + lip, L.TOP))), m["print"], closed=True)
        gap = strip("gap", rows(((r - 1.0, L.TOP - 4.0), (r + g["gap"], L.TOP - 4.0), (r + g["gap"], L.TOP - drop))), m["print"], closed=True)
        parts += [smoothed(tinted(slope, m, "frame")), tinted(gap, m, "black")]
    return parts


def light_path(out):
    """The power light's window from the top over the front edge, out proud of it: (y, z) points."""
    e, a = L.ROUND["edge"], L.LED
    turn = [math.radians(t) for t in (90, 60, 30, 0)]
    path = [(a["back"], L.TOP + out)] + [(e - (e + out) * math.cos(t), L.TOP - e + (e + out) * math.sin(t)) for t in turn]
    return path + [(-0.1 - out, a["down"])]


def light_window(m):
    """The power light's window, unlit, in its sloping frame."""
    x, half, f = L.LED["x"], L.LED["width"] / 2, L.LED["frame"]
    parts = []
    rows = [[(x + s * half, y, z) for s in (-1, 1)] for y, z in light_path(0.1)]
    parts.append(tinted(strip("window", rows[::-1], m["print"]), m, "black"))
    y, z = light_path(0.0)[-1]
    foot = [(x - half, y - 0.05, z), (x + half, y - 0.05, z), (x + half + f * 0.5, y - 0.05, z - 1.3), (x - half - f * 0.5, y - 0.05, z - 1.3)]
    parts.append(tinted(quads("window_foot", [(foot, (0, -1, 0))], m["print"]), m, "shelf"))
    return parts


# ---- The middle --------------------------------------------------------------------------------------------------------

def strip_and_front(m):
    """The strip in front of the lid, its edge rounded down to the front, and the front with its openings and the seam."""
    S, w = L.STRIP, L.WELL
    x, y, z, e = S["x"], S["y"], S["z"], S["round"]
    r = w["r"] + 0.2
    junction = math.atan2(-math.sqrt(r * r - x * x), x)
    arc = [(r * math.cos(a), L.LID["y"] + r * math.sin(a)) for a in [junction + (-math.pi - 2 * junction) * k / 26 for k in range(27)]]
    across = sorted([-x + 2 * x * k / 14 for k in range(15)] + [-58.4, 58.4])
    ring = [(u, y + e) for u in across] + arc
    sheet = CutSheet()
    beside = [(s * 58.4, L.LID["y"] - math.sqrt(r * r - 58.4 ** 2)) for s in (-1, 1)]       # keeps the shade beside the pods to their foot
    sheet.cut([(ring, True)] + [([(u, y + e), (u, v)], False) for u, v in beside], lambda a, b: z)
    keep = lambda a, b: inside(ring, a, b)  # noqa: E731
    sheet.fill(keep, lambda a, b: z, 8.0)
    top = sheet.build("strip", keep, m["print"])
    paint(top, m["print"], top_uv, everywhere)
    turn = [math.radians(a) for a in (0, 30, 60, 90)]
    edge = strip("strip_edge", [[(u, y + e * (1 - math.cos(a)), z - e * (1 - math.sin(a))) for u in across] for a in turn], m["print"])
    wall = strip("strip_wall", [[(a, b, h) for a, b in arc] for h in (w["floor"], z)], m["print"])
    parts = [top, smoothed(tinted(edge, m), 60.0), smoothed(tinted(wall, m), 40.0)]

    P = L.PORT
    (z0, z1), low = P["z"], L.BASE["middle"][1]
    outline = [(u, low) for u in across] + [(x, 20.0), (x, 34.0)] + [(u, z - e) for u in reversed(across)] + [(-x, 34.0), (-x, 20.0)]
    holes = [rounded(side * P["x"], (z0 + z1) / 2, 2 * P["half"], z1 - z0, P["r"], 4) for side in (-1, 1)]
    sheet = CutSheet()
    beside = [([(s * 58.4, low), (s * 58.4, 16.0), (s * 58.4, 32.0), (s * 58.4, z - e)], False) for s in (-1, 1)]
    sheet.cut([(outline, True)] + [(hole, True) for hole in holes] + beside, lambda a, b: 0.0)
    keep = lambda a, b: inside(outline, a, b) and not any(inside(hole, a, b) for hole in holes)  # noqa: E731
    sheet.fill(keep, lambda a, b: 0.0, 7.0)
    parts.append(tinted(sheet.build("front", keep, m["print"], front_at), m))
    seam, foot = L.BASE["middle"]
    gaps = [(-x, -P["x"] - P["half"]), (-P["x"] + P["half"], P["x"] - P["half"]), (P["x"] + P["half"], x)]
    parts.append(tinted(quads("seam", [([front_at(a, seam - 0.3, 0.1), front_at(b, seam - 0.3, 0.1), front_at(b, seam + 0.3, 0.1), front_at(a, seam + 0.3, 0.1)], (0, -1, 0)) for a, b in gaps], m["print"]), m, "black"))
    parts.append(tinted(quads("under", [([(-x, y, foot), (x, y, foot), (x, 14.0, foot - 0.2), (-x, 14.0, foot - 0.2)], (0, 0, -1))], m["print"]), m))
    for side in (-1, 1):
        parts += opening(m, side)
    for side, name in ((-1, "one"), (1, "two")):
        (a, b), at = L.NUMBER, side * P["x"]
        face = quads("number", [([front_at(at + u * a / 2, L.NUMBERS + v * b / 2, 0.04) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (0, -1, 0))], m["print"])
        uv = PRINT.uv(name, a, b)
        paint(face, m["print"], lambda co, uv=uv, at=at, a=a, b=b: uv(co.x - at + a / 2, L.NUMBERS + b / 2 - co.z), everywhere)
        parts.append(face)
    return parts


def opening(m, side):
    """One of the front's openings: its frame with the seam round it, the memory card's shutter, and the port."""
    P, x = L.PORT, side * L.PORT["x"]
    z0, z1 = P["z"]
    shape = lambda by: rounded(x, (z0 + z1) / 2, 2 * (P["half"] - by), z1 - z0 - 2 * by, max(0.6, P["r"] - by), 4)  # noqa: E731
    rows = lambda pairs: [[front_at(a, b, h) for a, b in shape(by)] for by, h in pairs]  # noqa: E731
    parts = [tinted(strip("frame_seam", rows(((-0.15, 0.08), (0.3, 0.08))), m["print"], closed=True), m, "black"),
             smoothed(tinted(strip("frame", rows(((0.2, 0.0), (0.6, 0.2), (1.0, 0.2), (P["rim"], -P["floor"]))), m["print"], closed=True), m, "frame"), 40.0)]
    half, low, high, deep = P["shutter"]
    slot = [(x - half, low), (x + half, low), (x + half, high), (x - half, high)]
    wide, foot, head, r, hollow = P["hollow"]
    turn = [math.radians(18 * k) for k in range(6)]
    port = [(x + wide - r + r * math.sin(a), foot + r - r * math.cos(a)) for a in turn] + [(x + wide, head - 0.8), (x + wide - 0.8, head), (x - wide + 0.8, head), (x - wide, head - 0.8)]
    port += [(x - wide + r - r * math.cos(a), foot + r - r * math.sin(a)) for a in turn]
    rim = shape(P["rim"])
    sheet = CutSheet()
    sheet.cut([(rim, True), (slot, True), (port, True)], lambda a, b: 0.0)
    place = lambda a, b, h: front_at(a, b, h - P["floor"])  # noqa: E731
    keep = lambda a, b: inside(rim, a, b) and not inside(slot, a, b) and not inside(port, a, b)  # noqa: E731
    parts.append(tinted(sheet.build("frame_floor", keep, m["print"], place), m))
    parts += well(slot, place, deep, m["print"], "gap", "shutter", tint=tint)
    uv = PRINT.uv("shutter", 2 * half, high - low)
    paint(parts[-1], m["print"], lambda co: uv(co.x - x + half, high - co.z), everywhere)
    parts += well(port, place, hollow, m["print"], "black", "black", tint=tint)
    z2, z3, into = P["block"]
    for k, (a, b) in enumerate(P["blocks"]):
        body = rounded(x + (a + b) / 2, (z2 + z3) / 2, b - a, z3 - z2, 1.2, 3)
        ring = lambda by, y: [(px + (x + (a + b) / 2 - px) * by, y, pz + ((z2 + z3) / 2 - pz) * by) for px, pz in body]  # noqa: E731, B023
        parts.append(smoothed(tinted(solid("block", [ring(0.0, L.STRIP["y"] + 9.0), ring(0.0, L.STRIP["y"] + into + 0.4), ring(0.06, L.STRIP["y"] + into)], m["print"]), m, "metal"), 40.0))
        for j in (-1, 0, 1):
            pin = [(px, L.STRIP["y"] + into - 0.03, pz) for px, pz in circle(x + P["pins"] * (3 * (k - 1) + j), (z2 + z3) / 2, P["pin"], 8)]
            parts.append(tinted(quads("pin", [(pin, (0, -1, 0))], m["print"]), m, "black"))
    return parts


def under_the_lid(m):
    """The well's floor, the drive's mechanism sunk in it with the turntable and the lens on its sled, and the hollow behind it that
    the lid's plate swings down into."""
    w, (front, back) = L.WELL, L.CAVITY["y"]
    z, y, r = w["floor"], L.LID["y"], w["r"] + 0.3
    inner = L.POD["top"][1] + 0.2
    end = front
    start = math.atan2(math.sqrt(r * r - inner * inner), -inner)
    sweep = math.pi + 2 * math.atan2(math.sqrt(r * r - inner * inner), inner)
    ring = [(inner, end), (-inner, end)] + [(r * math.cos(start + sweep * k / 60), y + r * math.sin(start + sweep * k / 60)) for k in range(61)]
    hole = [(px, y + py) for px, py in reversed(L.MECHANISM["outline"])]
    sheet = CutSheet()
    sheet.cut([(ring, True), (hole, True)], lambda a, b: z)
    keep = lambda a, b: inside(ring, a, b) and not inside(hole, a, b)  # noqa: E731
    sheet.fill(keep, lambda a, b: z, 12.0)
    parts = [tinted(sheet.build("well_floor", keep, m["print"]), m)]
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(hole, hole[1:] + hole[:1]))
    parts += well(hole if area > 0 else hole[::-1], lambda a, b, h: (a, b, z + h), L.MECHANISM["depth"], m["print"], "dark", "dark", tint=tint)
    low, sill = L.CAVITY["z"], L.CAVITY["sill"]
    faces = [([(-inner, end, z), (inner, end, z), (inner, end, low), (-inner, end, low)], (0, 1, 0)), ([(-inner, end, low), (inner, end, low), (inner, back, low), (-inner, back, low)], (0, 0, 1)),
             ([(-inner, back, low), (inner, back, low), (inner, back, sill), (-inner, back, sill)], (0, -1, 0))]
    faces += [([(s * (inner - 0.3), end, low), (s * (inner - 0.3), back, low), (s * (inner - 0.3), back, sill), (s * (inner - 0.3), end, sill)], (-s, 0, 0)) for s in (-1, 1)]
    parts.append(tinted(quads("cavity", faces, m["print"]), m, "gap"))
    parts.append(tinted(quads("sill", [([(-inner, back, sill), (inner, back, sill), (inner, L.PANEL["y"], sill), (-inner, L.PANEL["y"], sill)], (0, 0, 1))], m["print"]), m))
    return parts + drive(m)


def drive(m):
    s, lens, y = L.SPINDLE, L.LENS, L.LID["y"]
    bottom = L.WELL["floor"] - L.MECHANISM["depth"]
    at = lambda part, x=0.0, yy=0.0: (part.data.transform(Matrix.Translation((x, y + yy, 0.0))), part)[1]  # noqa: E731
    hub = at(lathe("turntable", [(s["r"], bottom - 0.1), (s["r"], s["top"] - 0.4), (s["r"] - 0.4, s["top"]), (0.0, s["top"])], m["print"], 36))
    tip = at(lathe("centre", [(s["cap"], s["top"] - 0.1), (s["cap"], s["top"] + s["cap_height"] - 0.4), (s["cap"] - 0.6, s["top"] + s["cap_height"]), (0.0, s["top"] + s["cap_height"])], m["print"], 20))
    (ax, ay), (sw, sl) = lens["at"], lens["sled"]
    angle = math.atan2(ay, ax)
    sled = box("sled", -sl / 2, sl / 2, -sw / 2, sw / 2, bottom - 0.1, bottom + 2.0, m["print"])
    reach = Vector((math.cos(angle), math.sin(angle), 0.0)) * lens["reach"]
    sled.data.transform(Matrix.Translation(Vector((0.0, y, 0.0)) + reach) @ Matrix.Rotation(angle, 4, "Z"))
    glass = at(lathe("lens", [(lens["r"], bottom + 1.9), (lens["r"], bottom + 2.6), (0.0, bottom + 3.0)], m["print"], 16), ax, ay)
    return [smoothed(tinted(hub, m, "dark")), smoothed(tinted(tip, m, "metal")), tinted(sled, m, "sled"), tinted(glass, m, "lens")]


def panel(m):
    """The back under the plate: the ports' names, and the ports in their recess, the three jacks standing out of it."""
    P, x, low = L.PANEL, L.POD["top"][1] + 0.2, L.BASE["middle"][1]
    (z0, z1), y, sill = P["z"], P["y"], L.CAVITY["sill"]
    outline = [(-x + 2 * x * k / 12, low) for k in range(13)] + [(x - 2 * x * k / 12, sill) for k in range(13)]
    hole = rounded(0.0, (z0 + z1) / 2, 2 * P["x"], z1 - z0, P["r"], 3)
    sheet = CutSheet()
    sheet.cut([(outline, True), (hole, True)], lambda a, b: 0.0)
    keep = lambda a, b: inside(outline, a, b) and not inside(hole, a, b)  # noqa: E731
    sheet.fill(keep, lambda a, b: 0.0, 8.0)
    face = sheet.build("panel", keep, m["print"], back_at(y))
    if sum(p.normal.y for p in face.data.polygons) < 0:
        face.data.flip_normals()
    parts = [printed_behind(face, m, "panel", L.PANEL_VIEW)] + well(hole, back_at(y), P["deep"], m["print"], "case", "case", tint=tint)
    printed_behind(parts[-1], m, "panel", L.PANEL_VIEW)
    j = L.JACKS
    along_y = Matrix.Rotation(math.radians(-90.0), 4, "X")       # a cylinder up z turned to point out of the back
    for colour, at in j["at"].items():
        casing = lathe("jack", [(j["r"], 0.0), (j["r"], j["length"] - 0.5), (j["r"] - 0.5, j["length"]), (j["r"] - 1.0, j["length"])], m["print"], 20)
        core = lathe("jack_core", [(j["r"] - 1.0, j["length"]), (1.6, j["length"])], m["print"], 20)
        hole_ = lathe("jack_hole", [(1.6, j["length"]), (0.0, j["length"])], m["print"], 20)
        for part, tone in ((casing, "metal"), (core, colour), (hole_, "black")):
            part.data.transform(Matrix.Translation((at, y - P["deep"], j["z"])) @ along_y)
            parts.append(smoothed(tinted(part, m, tone)))
    return parts


# ---- The ends and the bottom -------------------------------------------------------------------------------------------

def fins(m):
    """The vents: fins standing off both ends, thinner at their edges, their tops sloping in, on their shelf."""
    F, bm = L.FINS, bmesh.new()
    high, foot = F["outer"]
    outer, inner = F["top"]
    shelf, lip = F["shelf"]
    wall = 128.6
    profile = [(wall, shelf), (foot, shelf), (high, outer), (high - 0.9, outer + 0.9), (wall, inner)]
    thick, thin = F["thick"]
    for side in (-1, 1):
        for k in range(F["count"]):
            y = F["y"] + k * F["pitch"]
            faces = []
            for way in (-1, 1):
                faces.append([bm.verts.new((side * x, y + way * (thick if x == wall else thin) / 2, z)) for x, z in profile])
            bm.faces.new(faces[0])
            bm.faces.new(faces[1][::-1])
            for i in range(1, len(profile) - 1):
                bm.faces.new([faces[0][i], faces[0][i + 1], faces[1][i + 1], faces[1][i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts = [tinted(new_object("fins", bm, m["print"]), m)]
    start, stop = F["y"] - 2.6, F["y"] + F["pitch"] * (F["count"] - 1) + 2.6
    for side in (-1, 1):
        section = [(129.0, shelf), (foot, shelf), (foot + 0.35, shelf - 0.5), (foot + 0.35, lip + 0.6), (foot - 0.6, lip - 0.4), (131.0, lip - 2.2), (129.0, lip - 2.2)]
        bar = solid("shelf", [[(side * x, y, z) for x, z in section] for y in [start + (stop - start) * k / 10 for k in range(11)]], m["print"])
        parts.append(smoothed(tinted(bar, m), 30.0))
    return parts


def bottom(m):
    """The bottom shell under each pod, the seam's groove over it, its foot rounded under; the base; the feet."""
    B, parts = L.BASE, []
    seam, lip, r = L.POD["seam"], B["lip"], B["round"]
    row = lambda by, z, side: mirrored([(x, y, z) for x, y in L.pod_plan(seam, (by, by))], side)  # noqa: E731
    for side in (-1, 1):
        groove = strip("groove", [row(0.0, L.SEAM, side), row(0.7, L.SEAM, side), row(0.7, L.SEAM + 0.5, side), row(0.0, L.SEAM + 0.5, side)], m["print"], closed=True)
        turn = [(r * (1 - math.sin(math.radians(a))), lip + r * (1 - math.cos(math.radians(a)))) for a in (0, 30, 60, 90)]
        shell = strip("bottom_shell", [row(by, z, side) for by, z in turn] + [row(0.0, L.SEAM, side)], m["print"], closed=True)
        parts += [tinted(groove, m, "black"), smoothed(tinted(shell, m), 40.0)]
    front, ends, behind = B["inset"]
    near, far, half = seam[3], seam[4], seam[2]
    parts.append(tinted(quads("underside", [([(-half + 2.6, near + 2.6, lip + 0.02), (half - 2.6, near + 2.6, lip + 0.02), (half - 2.6, far - 2.6, lip + 0.02), (-half + 2.6, far - 2.6, lip + 0.02)], (0, 0, -1))], m["print"]), m))
    ring = lambda x, y0, y1, z: [(a, b, z) for a, b in rounded(0.0, (y0 + y1) / 2, 2 * x, y1 - y0, 4.0, 3)]  # noqa: E731
    parts.append(tinted(solid("base", [ring(half - ends - 2.0, near + front, far - behind - 0.6, 0.0), ring(half - ends, near + front - 2.0, far - behind, 0.8), ring(half - 3.8, near + 5.0, far - 2.0, lip + 0.1)], m["print"]), m))
    x, y0, y1, size, high = B["feet"]
    for sx in (-x, x):
        for y in (y0, y1):
            shape = lambda k, z: [(a, b, z) for a, b in rounded(sx, y, 2 * size * k, 2 * size * k, 2.4 * k, 3)]  # noqa: E731, B023
            parts.append(tinted(solid("foot", [shape(0.92, -high), shape(1.0, -high + 1.0), shape(1.0, 0.2)], m["print"]), m, "shutter"))
    return parts


# ---- What moves --------------------------------------------------------------------------------------------------------

def button(m, name):
    """A button's cap standing in its well, its top domed a little."""
    x, y, r = L.BUTTONS[name][:3]
    g = L.BUTTON
    edge = L.TOP - g["edge"]
    cap = lathe(name, [(r, L.TOP - g["depth"] + 0.5), (r, edge - 0.5), (r - 0.4, edge), (r * 0.75, L.TOP - 0.1 + g["crown"] * 0.4), (r * 0.4, L.TOP - 0.1 + g["crown"] * 0.9), (0.0, L.TOP - 0.1 + g["crown"])], m["print"], 48)
    cap.data.transform(Matrix.Translation((x, y, 0.0)))
    paint(cap, m["print"], top_uv, everywhere)
    return smoothed(cap)


def lid(m):
    """The lid about its hinge: the disc with its round rim, hollow, the clamp in its middle; and the plate behind it, one piece
    with it, its back edge turned down."""
    D, y = L.LID, L.LID["y"]
    shell = lathe("lid", list(D["rim"]), m["print"], 96)
    paint(shell, m["print"], lambda co: top_uv((co.x, co.y + y)), everywhere)
    thick = D["r"] - D["wall"]
    hollow = lathe("hollow", [(D["r"], D["low"]), (thick, D["low"]), (thick, D["hollow"] - 1.0), (thick - 1.0, D["hollow"]), (46.0, D["hollow"]), (18.0, D["hollow"]), (0.0, D["hollow"])], m["print"], 96)
    hollow.data.flip_normals()
    c = L.CLAMP
    ring = lathe("clamp", [(c["r"], D["hollow"]), (c["r"], D["hollow"] - c["height"]), (c["r"] - 1.2, D["hollow"] - c["height"]), (c["r"] - 1.2, D["hollow"])], m["print"], 36)
    ring.data.flip_normals()
    parts = [smoothed(shell, 40.0), smoothed(tinted(hollow, m), 40.0), smoothed(tinted(ring, m), 40.0)]
    for part in parts:
        part.data.transform(Matrix.Translation((0.0, y, 0.0)))

    P = L.PLATE
    x, back, z, (end, foot), e = P["x"], P["back"], P["z"], P["foot"], P["round"]
    r = D["r"] - 0.6
    a0 = math.atan2(math.sqrt(r * r - x * x), x)
    arc = [(r * math.cos(a), y + r * math.sin(a)) for a in [math.pi - a0 - (math.pi - 2 * a0) * k / 20 for k in range(21)]]
    plan = arc + [(x, back - e)] + [(x - 2 * x * k / 8, back - e) for k in range(1, 8)] + [(-x, back - e)]
    sheet = CutSheet()
    sheet.cut([(plan, True)], lambda a, b: z)
    keep = lambda a, b: inside(plan, a, b)  # noqa: E731
    sheet.fill(keep, lambda a, b: z, 8.0)
    top = sheet.build("plate", keep, m["print"])
    paint(top, m["print"], top_uv, everywhere)
    parts.append(top)
    across = [x - 2 * x * k / 8 for k in range(9)]
    turn = [math.radians(a) for a in (0, 30, 60, 90)]
    rows = [[(u, end - e * 0.4, foot) for u in across], [(u, end, foot + 0.6) for u in across]]
    rows += [[(u, back - e * (1 - math.cos(a)), z - e * (1 - math.sin(a))) for u in across] for a in turn]
    parts.append(smoothed(tinted(strip("plate_back", rows, m["print"]), m), 40.0))
    t, near = 1.8, plan[20][1]
    faces = [([(-x, near + 2.0, z - t), (x, near + 2.0, z - t), (x, back - t, z - t), (-x, back - t, z - t)], (0, 0, -1)),
             ([(-x, back - t, z - t), (x, back - t, z - t), (x, end - t, foot), (-x, end - t, foot)], (0, -1, 0)), ([(-x, end - t, foot), (x, end - t, foot), (x, end - e * 0.4, foot), (-x, end - e * 0.4, foot)], (0, 0, -1))]
    for s in (-1, 1):
        faces.append(([(s * x, near, z), (s * x, back - e, z), (s * x, back, z - e), (s * x, end, foot + 0.6), (s * x, end - t, foot), (s * x, back - t, z - t), (s * x, near, z - t)], (s, 0, 0)))
    parts.append(tinted(quads("plate_under", faces, m["print"]), m))
    cover = join(parts, "lid")
    hinge = Vector((0.0, *L.HINGE))
    cover.data.transform(Matrix.Translation(-hinge))
    return cover, hinge


def disc(m):
    """The disc, its middle at its origin, its label up."""
    d = L.DISC
    size, r, t = 2 * d["r"], d["r"], d["thickness"] / 2
    shell = lathe("disc", [(d["hole"], -t), (r, -t), (r, t), (d["hole"], t), (d["hole"], -t)], m["disc"], 48)
    label, data = PRINT.uv("label", size, size), PRINT.uv("data", size, size)
    tint(shell, m["disc"], "metal")
    paint(shell, m["disc"], lambda co: label(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.9)
    paint(shell, m["disc"], lambda co: data(co.x + r, r + co.y), lambda c, n, kind: n.z < -0.9)
    return shell


def light(m):
    """The power light, lit, over its window."""
    x, half = L.LED["x"], L.LED["width"] / 2 - 0.25
    where = Vector((x, 1.0, L.TOP - 1.0))
    path = light_path(0.22)
    path = [(path[0][0] - 0.5, path[0][1])] + path[1:-1] + [(path[-1][0], path[-1][1] + 0.3)]
    lit = tinted(strip("power_light", [[(x + s * half, y, z) for s in (-1, 1)] for y, z in path][::-1], m["print"]), m, "led")
    lit.data.transform(Matrix.Translation(-where))
    return lit, where


# ---- The focused clip ------------------------------------------------------------------------------------------------

OPENS, SHUTS, ON, OFF = (12, 246), (82, 292), 92, 232      # OPEN pressed, twice; the lid shut, twice; POWER pressed, twice


def tap(f, f0):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 5, f0 + 9)))


def lid_angle(f, f0, f1):
    """Open between f0 (springing up) and f1 (shutting, with a bounce)."""
    opening = back_out(phase(f, f0, f0 + 12), 1.2) * (1 - ease_in(phase(f, f1 - 12, f1)))
    bounce = 3.0 * math.exp(-(f - f1) / 3.0) * abs(math.sin(math.pi * (f - f1) / 4.0)) if f >= f1 else 0.0
    return -(OPEN * opening + bounce)


def disc_pose(f):
    """The disc: comes in over the front, flipping over once, and settles on the turntable; later rises spinning and goes, out over
    the front again, clear of the open lid."""
    high, ahead = 92.0, -62.0
    if f < 22 or f >= 278:
        return Pose(scale=HIDDEN)
    if f < 30:
        return Pose(y=ahead, z=high, spin=20.0 * (f - 22), scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 22, 30)))
    if f < 66:
        t = phase(f, 30, 66)
        return Pose(y=ahead * (1 - smooth(phase(f, 34, 60))), z=high * (1 - ease_in(t)) if t < 1 else 0.0, spin=160.0 + 920.0 * ease_out(t), pitch=-360.0 * smooth(phase(f, 30, 52)))
    if f < 258:
        return Pose(z=1.4 * math.exp(-(f - 66) / 3.0) * abs(math.sin(math.pi * (f - 66) / 5.0)))
    t = phase(f, 258, 278)
    return Pose(y=-46.0 * ease_in(t), z=76.0 * ease_out(t), spin=720.0 * ease_in(t), scale=max(HIDDEN, 1 - ease_in(phase(f, 269, 278))))


def timeline(f, out):
    """Every part's pose. out: the way out of the controller's face, which its buttons sink along."""
    poses = psx_pad.play(f, ON + 14, OFF - 8, out)
    poses["open"] = Pose(z=-2.0 * max(tap(f, at) for at in OPENS))
    poses["power"] = Pose(z=-2.0 * max(tap(f, ON), tap(f, OFF)))
    k = 0 if f < OFF else 1
    poses["lid"] = Pose(pitch=lid_angle(f, OPENS[k] + 3, SHUTS[k]))
    poses["power_light"] = Pose() if ON + 4 <= f < OFF + 4 else Pose(scale=HIDDEN)
    poses["disc"] = disc_pose(f)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else POSE
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, pad_print = (bpy.data.images.load(os.path.join(images, f"psx_{name}.png")) for name in ("print", "pad"))
    m = {n: material(n, "#FFFFFF", r, printed) for n, r in ROUGHNESS.items()}
    m.update({n: material(n, "#FFFFFF", r, pad_print) for n, r in psx_pad.ROUGHNESS.items()})

    still = pod(m, -1) + pod(m, 1) + button_wells(m) + light_window(m) + strip_and_front(m) + under_the_lid(m) + panel(m) + fins(m) + bottom(m) + [button(m, "reset")]
    none = Vector()
    parts = dict(lid=lid(m), power=(button(m, "power"), none), open=(button(m, "open"), none), power_light=light(m), disc=(disc(m), Vector(L.SEAT)))
    lit = [parts[name][0] for name in ("lid", "power", "open")]
    for name in ("lid", "power", "open"):                      # where they rest, for the shade
        parts[name][0].location = parts[name][1]
    # The console's own shade with its lid shut would leave the drive in the dark, so the lid doesn't shade the well.
    shade(still, still + lit[1:], reach=18.0, strength=0.65, rays=56, ground=-L.BASE["feet"][4])
    shade(lit, still + lit, reach=18.0, strength=0.65, rays=56)
    shade([parts["power_light"][0], parts["disc"][0]], [], strength=0.0)
    pad, moving, way = psx_pad.controller(m)
    parts.update(moving)
    whole = join(still + pad, "psx")
    finish("psx", whole, parts, lambda f: timeline(f, way), L.LENGTH, yaw, pitch, out, "PlayStation", shaded=True)


if __name__ == "__main__":
    main()
