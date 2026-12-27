"""The console theme's Nintendo 3DS system model (godot/themes/console/models/systems/n3ds.glb): the first one, in Aqua Blue, open, its
Circle Pad and buttons playing a game.

Built in Blender from n3ds_layout.py's measurements, whose docstring says what the shapes are and how they were measured. It is a stack
of three: a pale base, a darker middle set in from it, whose top is the lower face (one sheet, up two steps to the touch screen's
frame, down into the Circle Pad's dish, with wells for the keys), and the glossy lid, its black face sunk in its rim, on a faceted hinge,
opened to its last stop. The printing is two textures, drawn by n3ds_print.py; the case's light is baked in, by the way it faces.

The two screens are one `video` material, as the DS Lite's are (clamshell.pane): while the card is focused, the launcher plays the
theme's video for it there (godot/themes/console/videos/n3ds.mp4, drawn by n3ds_video.py), the upper screen's picture above the lower's,
starting it again each time the clip loops (A6 Card videos); otherwise they show its own texture, the screens switched off.

A node tree (card.finish()): the root (the turn to a three-quarter view, n3ds_layout.YAW and PITCH; then the model spec's fit) holding
the console; the console holding the Circle Pad, the D-pad, A, POWER, the 3D slider, and the power light and the green 3D mark lit,
which are shrunk to nothing.

The `focused` clip (10 s, looping): POWER is pressed, its blue light comes on and the menu shows; the D-pad picks the game and A opens it;
the 3D slider goes up and the 3D mark lights; the Circle Pad carves the rider down the mountain, A jumps him off two ramps; the slider
goes back and POWER switches it off.

Five materials (face, satin, gloss, black, video) and three textures, within the system model budget. Run from the repo root:

    python tools/console-models/n3ds_print.py artifacts/made-up-games artifacts/n3ds
    python tools/console-models/n3ds_video.py artifacts/made-up-games godot/themes/console/videos/n3ds.mp4
    blender -b --factory-startup --python tools/console-models/n3ds.py -- artifacts/n3ds godot/themes/console/models/systems/n3ds.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n3ds_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit, opened, pane, stood  # noqa: E402
from clip import HIDDEN, Pose, phase, smooth  # noqa: E402
from ds_lite import arc, circle, cross, moved, rectangle, tap  # noqa: E402
from ds_lite_layout import plastic  # noqa: E402
from mega_drive_cartridge import box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

ROUGHNESS = dict(face=0.42, satin=0.42, gloss=0.2, black=0.22, video=0.35)
PRINT, PARTS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES), Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
LIFT = opened(L.HINGE, L.OPEN)
VIDEO, UPPER, LOWER = L.VIDEO
TILT = (Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")).to_3x3()
BACK = L.REAR["z"]


def face_tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def part_tint(obj, mat, tone):
    return coloured(obj, mat, PARTS, tone)


# ---- The base and the middle ---------------------------------------------------------------------------------------------------------

REAR_Y = 72.4                                                       # where both layers end, under the metal strip


def plan(d, corner):
    """A layer's outline d in from the base's widest, anticlockwise from its front right corner."""
    x, f, b = L.HALF - d, max(0.3, corner), 3.0
    right = [(x, y) for y in (20.0, 42.0, L.MIDDLE["back"], L.MIDDLE["back"] + 0.02)]
    return (arc(x - f, d + f, f, 270, 6) + right + arc(x - b, REAR_Y - d - b, b, 0, 4) + arc(-x + b, REAR_Y - d - b, b, 90, 4)
            + [(-px, y) for px, y in reversed(right)] + arc(-x + f, d + f, f, 180, 6))


def sides(part, m, top):
    """The printing on a layer's front, sides and back."""
    x0, x1, z1 = L.FRONT_VIEW[0], L.FRONT_VIEW[1], L.FRONT_VIEW[3]
    for name, facing, wide, across in (("front", (0, -1), x1 - x0, lambda c: c.x - x0), ("back", (0, 1), x1 - x0, lambda c: x1 - c.x),
                                       ("right", (1, 0), L.SIDE_VIEW[1], lambda c: c.y), ("left", (-1, 0), L.SIDE_VIEW[1], lambda c: L.SIDE_VIEW[1] - c.y)):
        uv = PARTS.uv(name, wide, z1)
        paint(part, m["satin"], lambda co: uv(across(co), z1 - co.z), lambda c, n, kind: n.x * facing[0] + n.y * facing[1] > 0.99 and c.z < top)
    return part


def base(m):
    b = L.BASE
    turned = [math.radians(a) for a in (0, 22, 45, 67, 90)]
    rows = [(b["bottom"] * (1 - math.sin(a)), b["bottom"] * (1 - math.cos(a))) for a in turned] + [(0.0, L.SEAM - b["top"]), (b["top"], L.SEAM)]
    walls = strip("base", [[(x, y, z) for x, y in plan(b["inset"] + d, b["corner"] - d)] for d, z in rows], m["satin"], closed=True)
    ledge = strip("ledge", [[(x, y, L.SEAM) for x, y in plan(b["inset"] + d, b["corner"] - d)] for d in (b["top"], 1.2)], m["satin"], closed=True)
    under = quads("under", [([(x, y, 0.0) for x, y in plan(b["inset"] + b["bottom"], b["corner"] - b["bottom"])], (0, 0, -1))], m["satin"])
    uv = PARTS.uv("under", 2 * L.HALF, L.DEPTH)
    paint(under, m["satin"], lambda co: uv(L.HALF - co.x, L.DEPTH - co.y), lambda c, n, kind: True)
    return [smoothed(sides(part_tint(walls, m["satin"], "pale"), m, L.SEAM), 50.0), part_tint(ledge, m["satin"], "seam"), under]


def edge_of_face():
    return plan(L.MIDDLE["inset"] + L.MIDDLE["top"], L.MIDDLE["corner"] - L.MIDDLE["top"])


def middle(m):
    """Its walls, their top edge rounded over; behind the face they stop under the hinge."""
    s, low = L.MIDDLE, BACK[1] - 1.3
    rows = [(0.0, L.SEAM), (0.0, L.FACE - s["top"])] + [(s["top"] * (1 - math.cos(a)), L.FACE - s["top"] * (1 - math.sin(a))) for a in [math.radians(v) for v in (30, 60, 90)]]
    rows.append((s["top"] + 0.4, L.FACE - 0.06))                                                # under the face's edge, so no hairline shows
    ring = [[(x, y, min(z, low) if y > s["back"] + 0.01 else z) for x, y in plan(s["inset"] + d, s["corner"] - d)] for d, z in rows]
    return [smoothed(sides(part_tint(strip("middle", ring, m["satin"], closed=True), m["satin"], "mid"), m, L.FACE - s["top"] + 0.01), 60.0)]


def holes():
    """What is let into the lower face: each one's outline and how deep."""
    d, k, p = L.DPAD, L.KEY, L.POWER
    out = [(cross(d["at"], d["arm"] + d["well"], d["half"] + d["well"]), 2.4)] + [(circle(at, k["well"], 28), 2.4) for at in L.KEYS.values()]
    (x, y), half = p["at"], p["half"] + 0.3
    return out + [([(px + x, py) for px, py in rectangle(half, y - half, y + half, 0.7, 3)], 2.1)]


def face(m):
    """The lower face, its steps, its dish and its wells, and the pane let into it."""
    s, panel, frame, pad = L.SCREEN, L.PANEL, L.FRAME, L.PAD
    edge = [(x, y) for x, y in edge_of_face() if y <= L.MIDDLE["back"] + 0.01]
    window = rectangle(s["half"], *s["y"], s["r"], 3)
    ring = lambda p, g: rectangle(p["half"] - g, p["y"][0] + g, p["y"][1] - g, p["r"] - g, 4)  # noqa: E731
    cut = holes()
    sheet = CutSheet()
    sheet.cut([(edge, True), (window, True), (ring(panel, 0.0), True), (ring(panel, 0.6), True), (ring(frame, 0.0), True), (ring(frame, 0.6), True)]
              + [(hole, True) for hole, _ in cut] + [(circle(pad["at"], r, 44), True) for r in (pad["dish"], pad["floor"])], L.face_z)
    into = lambda x, y: inside(edge, x, y) and not inside(window, x, y) and not any(inside(hole, x, y) for hole, _ in cut)  # noqa: E731
    sheet.fill(into, L.face_z, 4.4)
    top = sheet.build("face", into, m["face"])
    x0, x1, y0, y1 = L.LOWER_VIEW
    uv = PRINT.uv("lower", x1 - x0, y1 - y0)
    paint(top, m["face"], lambda co: uv(co.x - x0, y1 - co.y), lambda c, n, kind: True)
    parts = [smoothed(top, 24.0)]
    for hole, deep in cut:
        parts += well(hole, lambda x, y, h: (x, y, L.FACE + h), deep, m["face"], "well", "deep", tint=face_tint)
    return parts + screen(m, window, s["y"], lambda x, y, h: (x, y, L.FACE + frame["up"] + h), s["down"], L.LCD["lower"], LOWER, m["face"], "ledge")


def screen(m, window, span, place, down, lcd, rect, mat, wall):
    """A screen's window, its black border and the picture's pane in it."""
    middle_, (half, tall) = sum(span) / 2, lcd
    height = place(0.0, 0.0, -down)[2]
    parts = well(window, place, down, mat, wall, "pit", tint=face_tint)
    return parts + [pane("pane", dict(half=half, r=0.25), (middle_ - tall, middle_ + tall), height + 0.06, rect, VIDEO, m["video"], 2)]


def trough(m):
    """What shows behind the face, under the hinge: the face's end and the middle's floor; and the metal strip across the back."""
    low, y, z = BACK[1] - 1.3, L.MIDDLE["back"], BACK
    end = face_tint(quads("trough", [([(-66.0, y, low), (66.0, y, low), (66.0, y, L.FACE), (-66.0, y, L.FACE)], (0, 1, 0))], m["face"]), m["face"], "deep")
    strip_ = part_tint(box("rear", -L.REAR["half"], L.REAR["half"], REAR_Y - 0.6, REAR_Y + 0.5, *z, m["satin"]), m["satin"], "metal")
    uv, x1, z1 = PARTS.uv("back", 2 * L.HALF, L.FRONT_VIEW[3]), L.HALF, L.FRONT_VIEW[3]
    paint(strip_, m["satin"], lambda co: uv(x1 - co.x, z1 - co.z), lambda c, n, kind: n.y > 0.9)
    return [end, face_tint(quads("trough", [([(-66.0, y, low - 0.01), (66.0, y, low - 0.01), (66.0, REAR_Y, low - 0.01), (-66.0, REAR_Y, low - 0.01)], (0, 0, 1))], m["face"]), m["face"], "deep"), strip_]


def shoulders(m):
    """L and R, round the back corners of the base."""
    s, out = L.SHOULDER, []
    (y0, y1), (z0, z1), x = s["y"], s["z"], L.HALF + 0.35
    outline = [(s["x"], REAR_Y - 0.5), (x - 4.0, REAR_Y - 0.5), (x - 1.0, y0)] + [(x, y0)] + arc(x - 3.4, y1 - 3.4, 3.4, 0, 5) + [(s["x"], y1)]
    for way in (1, -1):
        rings = [[(way * px, py, z) for px, py in (inset(outline, d) if d else outline)] for d, z in ((0.5, z0), (0.0, z0 + 0.5), (0.0, z1 - 0.5), (0.5, z1))]
        out.append(smoothed(part_tint(solid("shoulder", rings, m["satin"]), m["satin"], "pale"), 40.0))
    return out


def jack(m):
    """The headphones' socket, a ring across both layers."""
    r, hole, out = L.JACK["r"], L.JACK["hole"], L.BASE["inset"] - 0.12
    ring = lathe("jack", [(r, -1.6), (r, -0.1), (r - 0.15, 0.0), (r - 0.7, 0.0), (r - 0.8, -0.06), (hole, -0.06), (hole - 0.05, -0.1), (0.0, -0.1)], m["satin"], 26)
    part_tint(ring, m["satin"], "ring")
    paint(ring, m["satin"], PARTS.swatch("dark"), lambda c, n, kind: math.hypot(c.x, c.y) < hole + 0.02 or math.hypot(c.x, c.y) > r - 0.72)
    return smoothed(moved(ring, Matrix.Translation((0.0, out, L.JACK["z"])) @ Matrix.Rotation(math.pi / 2, 4, "X")), 30.0)


# ---- The hinge -------------------------------------------------------------------------------------------------------------------------

def front_facet(part, m, steep, tone="facet"):
    """The hinge's steep front, a shade darker, as every photograph shows it: it mirrors the case in front of it."""
    paint(part, m["face"], PRINT.swatch(tone), lambda c, n, kind: steep(n))
    return part


def ends(m):
    """The middle's two ends of the hinge, faceted and flared, and the notification light in the right one."""
    cy, cz = 67.6, 14.4
    out = []
    for way in (1, -1):
        rings = []
        for x, d in ((L.HINGE["seam"], 0.0),) + L.FLARE:
            ring = []
            for y, z in L.END:
                far = math.hypot(y - cy, z - cz)
                k = 1 - d / far
                ring.append((way * x, cy + (y - cy) * k, z if z < 9 else cz + (z - cz) * k))
            rings.append(ring)
        out.append(smoothed(front_facet(face_tint(solid("end", rings, m["face"]), m["face"], "face"), m, lambda n: n.y < -0.75, "foot"), 24.0))
        out.append(face_tint(box("seam", *sorted((way * (L.HINGE["seam"] - 0.35), way * (L.HINGE["seam"] + 0.02))), 65.0, 71.5, 12.0, 18.6, m["face"]), m["face"], "seam"))
    (y0, z0), (y1, z1), n = L.END[3], L.END[4], L.NOTICE
    at = lambda t: (y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + 0.05)  # noqa: E731
    a, b = at(0.05), at(0.95)
    out.append(face_tint(quads("notice", [([(n["x"] - n["r"], *a), (n["x"] + n["r"], *a), (n["x"] + n["r"], *b), (n["x"] - n["r"], *b)], (0, 0, 1))], m["face"]), m["face"], "deep"))
    return out


def barrel(m):
    """The lid's part of the hinge, in the lid's frame."""
    x = L.HINGE["seam"] - 0.35
    part = face_tint(solid("barrel", [[(px, v, w) for v, w in L.BARREL] for px in (-x, x)], m["face"]), m["face"], "face")
    return [smoothed(front_facet(part, m, lambda n: n.y < -0.6), 24.0)]


# ---- The lid, in its own frame ------------------------------------------------------------------------------------------------------------

def lid_plan(d, tab):
    """Its outline d in from its widest, anticlockwise from the bottom right: narrower between the hinge's ends, down to tab."""
    (v0, v1), r, x, seam = L.LID["v"], max(0.4, L.LID["corner"] - d), L.HALF - d, L.HINGE["seam"] - 0.6
    right = [(seam, tab), (seam, v0 + d), (x - 0.8, v0 + d), (x, v0 + d + 0.8)] + [(x, v) for v in (15.4, 28.7, 45.0)] + arc(x - r, v1 - d - r, r, 0, 7)
    return right + [(-px, v) for px, v in reversed(right)]


def lid(m):
    d, s = L.LID, L.LID_SCREEN
    edge, window = lid_plan(d["lip"], 4.2), rectangle(s["half"], *s["v"], s["r"], 3)
    r = d["corner"]
    dip = lambda g: arc(L.HALF - r, d["v"][1] - r, r - g, 0, 7) + arc(r - L.HALF, d["v"][1] - r, r - g, 90, 7)  # noqa: E731
    foot = edge[1][1] - 1.0
    sheet = CutSheet()
    sheet.cut([(edge, True), (window, True)] + [([(L.HALF - g, foot)] + dip(g) + [(g - L.HALF, foot)], False) for g in (d["wall"], d["wall"] - 0.35)], L.lid_w)
    into = lambda x, v: inside(edge, x, v) and not inside(window, x, v)  # noqa: E731
    sheet.fill(into, L.lid_w, 7.0)
    front = sheet.build("lid", into, m["black"])
    x0, x1, v0, v1 = L.UPPER_VIEW
    uv = PRINT.uv("upper", x1 - x0, v1 - v0)
    paint(front, m["black"], lambda co: uv(co.x - x0, v1 - co.y), lambda c, n, kind: True)
    parts = [smoothed(front, 30.0)] + screen(m, window, s["v"], lambda x, v, h: (x, v, d["face"] + h), s["down"], L.LCD["upper"], UPPER, m["black"], "black")
    b = L.BUMPERS
    for way in (1, -1):
        parts.append(face_tint(box("bumper", *sorted(way * x for x in b["x"]), *b["v"], d["face"] - 0.1, d["rim"] + 0.12, m["black"]), m["black"], "rubber"))
    k = L.SLIDER
    parts.append(face_tint(box("slot", L.HALF - d["lip"] - 0.2, L.HALF + 0.03, *k["v"], 0.9, d["rim"] + 0.03, m["black"]), m["black"], "pit"))
    return parts + shell(m) + barrel(m)


def shell(m):
    """Its glossy shell: the lip round its face, its sides, darker towards the free edge, and its back."""
    d, tab = L.LID, -1.5
    rows = [(d["round"] * (1 - math.sin(a)), d["back"] + d["round"] * (1 - math.cos(a))) for a in [math.radians(v) for v in (0, 18, 36, 54, 72, 90)]]
    rows += [(0.0, d["rim"] - 0.8), (0.25, d["rim"] - 0.25), (0.8, d["rim"]), (d["lip"], d["rim"]), (d["lip"] + 0.4, d["rim"] - 0.06)]
    ring = [[(x, v, min(w, -1.0) if v < 0 else w) for x, v in lid_plan(q, tab)] for q, w in rows]
    walls = strip("shell", ring, m["gloss"], closed=True)
    uv, v1 = PARTS.uv("rise", 1.0, d["v"][1]), d["v"][1]
    paint(walls, m["gloss"], lambda co: uv(0.5, min(v1 - 0.6, max(0.6, v1 - co.y))), lambda c, n, kind: True)
    back = lid_plan(d["round"], tab)
    plate = quads("plate", [([(x, v, d["back"]) for x, v in back[7:] + back[:7]], (0, 0, -1))], m["gloss"])           # from a round corner
    uv2 = PARTS.uv("lid", 2 * L.HALF, v1 - tab)
    paint(plate, m["gloss"], lambda co: uv2(L.HALF - co.x, v1 - co.y), lambda c, n, kind: True)
    return [smoothed(walls, 50.0), plate]


# ---- What moves ------------------------------------------------------------------------------------------------------------------------

def pad(m):
    """The Circle Pad about its middle, at the face's height: its top hollowed."""
    r, up = L.PAD["r"], L.PAD["up"]
    part = lathe("pad", [(4.6, -0.8), (4.6, 0.1), (r - 0.3, 0.2), (r, 0.5), (r, up - 0.35), (r - 0.3, up), (r - 0.9, up), (r - 1.7, up - 0.22), (0.0, up - 0.3)], m["satin"], 40)
    part_tint(part, m["satin"], "pad")
    paint(part, m["satin"], PARTS.swatch("pad_side"), lambda c, n, kind: n.z < 0.3)
    return smoothed(part, 40.0)


def key(m, name):
    """A, B, X or Y about its middle, its letter on it."""
    r, up = L.KEY["r"], L.KEY["up"]
    part = lathe("key", [(r, -1.4), (r, up - 0.7), (r - 0.2, up - 0.3), (r - 0.6, up - 0.08), (r - 1.2, up), (0.0, up + 0.06)], m["satin"], 28)
    part_tint(part, m["satin"], "key")
    uv = PARTS.uv("key_" + name, 2 * r, 2 * r)
    paint(part, m["satin"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.8)
    return smoothed(part, 50.0)


def risen(m, name, outline, up, half, region):
    """A key with flat top and bevelled edges, about its middle, its printing on it."""
    rings = [[(x, y, z) for x, y in (inset(outline, q) if q else outline)] for q, z in ((0.0, -1.3), (0.0, up - 0.45), (0.14, up - 0.14), (0.45, up))]
    part = part_tint(solid(name, rings, m["satin"]), m["satin"], "key")
    uv = PARTS.uv(region, 2 * half, 2 * half)
    paint(part, m["satin"], lambda co: uv(co.x + half, half - co.y), lambda c, n, kind: n.z > 0.9)
    return smoothed(part, 30.0)


def slider(m):
    """The 3D slider's knob about its middle, in the lid's frame: a ridge across it."""
    (x0, x1), long, rim = L.SLIDER["x"], L.SLIDER["knob"] / 2, L.LID["rim"]
    parts = [box("slider", x0, x1 + 0.25, -long, long, 1.0, rim + 0.25, m["gloss"]), box("slider", x0 - 0.15, x1 + 0.6, -0.45, 0.45, 1.0, rim + 0.6, m["gloss"])]
    return part_tint(join(parts, "slider"), m["gloss"], "chrome")


def three_d(m):
    """The 3D mark alight, about its middle, in the lid's frame."""
    x0, x1, _ = L.THREE_D
    half, tall, edge = (x1 - x0) / 2 + 0.3, 1.2, L.MARGIN
    part = quads("three_d", [([(-half, -tall, 0.0), (half, -tall, 0.0), (half, tall, 0.0), (-half, tall, 0.0)], (0, 0, 1))], m["gloss"])
    uv = PARTS.uv("three_d", 2 * (half + edge), 2 * (tall + edge))
    paint(part, m["gloss"], lambda co: uv(co.x + half + edge, tall + edge - co.y), lambda c, n, kind: True)
    return part


# ---- The focused clip --------------------------------------------------------------------------------------------------------------------

def timeline(f):
    up = smooth(phase(f, *L.DEPTH_ON)) * (1 - smooth(phase(f, *L.DEPTH_OFF)))
    turn, way = math.radians(L.OPEN), (L.SLIDER["on"] - L.SLIDER["off"]) * up
    pressed = max(tap(f, at) for at in (L.OPEN_GAME, L.START, L.HOPS[0][0], L.HOPS[1][0]))
    return {"pad": Pose(x=L.PAD["travel"] * L.carve(f)), "dpad": Pose(roll=4.0 * max(tap(f, at) for at in L.PICKS)), "a": Pose(z=-L.KEY["press"] * pressed),
            "power": Pose(z=-L.POWER["press"] * max(tap(f, L.ON - 2), tap(f, L.OFF - 2))), "slider": Pose(y=way * math.cos(turn), z=way * math.sin(turn)),
            "light": Pose() if L.ON <= f < L.OFF else Pose(scale=HIDDEN), "three_d": Pose() if L.DEPTH_ON[0] + 3 <= f < L.DEPTH_OFF[1] - 2 else Pose(scale=HIDDEN)}


# ---- Main ------------------------------------------------------------------------------------------------------------------------------

def moving_parts(m):
    """Each moving part and its place in the console; the lid's own turned with it."""
    w, (x0, x1, v) = L.LIGHTS, L.THREE_D
    turned = LIFT.to_3x3().to_4x4()
    (px, py), half = L.POWER["at"], L.POWER["half"]
    glow = part_tint(box("light", -w["half"][0], w["half"][0], -0.3, 0.1, -w["half"][1], w["half"][1], m["gloss"]), m["gloss"], "blue")
    parts = dict(pad=(pad(m), (*L.PAD["at"], L.FACE)), dpad=(risen(m, "dpad", cross((0.0, 0.0), L.DPAD["arm"], L.DPAD["half"], 0.35), L.DPAD["up"], L.DPAD["arm"], "dpad"), (*L.DPAD["at"], L.FACE)),
                 a=(key(m, "a"), (*L.KEYS["a"], L.FACE)), power=(risen(m, "power", rectangle(half, -half, half, 0.6, 3), L.POWER["up"], half, "power"), (px, py, L.FACE)),
                 slider=(moved(slider(m), turned), LIFT @ Vector((0.0, L.SLIDER["off"], 0.0))), light=(glow, (w["power"], L.MIDDLE["inset"], w["z"])),
                 three_d=(moved(three_d(m), turned), LIFT @ Vector(((x0 + x1) / 2, v, L.LID["face"] + 0.05))))
    for name, (part, at) in parts.items():
        part.name = part.data.name = name
        part.location = at
    return parts


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    prints, parts_print, still = (bpy.data.images.load(os.path.join(images, f"n3ds_{name}.png")) for name in ("print", "parts", "still"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(face=prints, black=prints, satin=parts_print, gloss=parts_print, video=still))

    fixed = base(m) + middle(m) + face(m) + trough(m) + shoulders(m) + [jack(m)] + ends(m) + stood(lid(m), LIFT)
    fixed += [moved(key(m, name), Matrix.Translation((*L.KEYS[name], L.FACE))) for name in ("b", "x", "y")]
    parts = moving_parts(m)
    glows = [parts[name][0] for name in ("light", "three_d")]
    moving = [part for part, _ in parts.values() if part not in glows]
    shade(fixed + moving, fixed + moving, reach=14.0, strength=0.6, rays=56, ground=0.0)
    shade(glows, [], strength=0.0)
    lit(fixed + moving, plastic, TILT, L.LEVEL)
    finish("n3ds", join(fixed, "n3ds"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Nintendo 3DS", shaded=True)


if __name__ == "__main__":
    main()
