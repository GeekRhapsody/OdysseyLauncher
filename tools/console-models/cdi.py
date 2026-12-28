"""The console theme's CD-i system model (godot/themes/console/models/systems/cdimono1.glb): a Philips CD-i 220, its gamepad plugged in at its
front.

Built in Blender from the real one's measurements (cdi_layout.py: its photographs' cameras solved from its keys, vents and corners). The steel
cover is a plain box, its vents printed; the plastic front is one profile, a shallow curve, in four parts: the
door the tray comes out behind, the keys, the display's smoked window over the flap (down, on its sockets), and ON/OFF, PAUSE and STOP. The
gamepad is its arched shell with the raised part on it, the round thumbpad in its dished ring and three buttons in their slot.

The way each face turns to the light (`lit`) and the shade in the hollows (relief.shade) are baked into the vertex colours, so black plastic
shows its shape on a dark grid.

A node tree (card.finish()): the root holding the set; the set holding the door, the tray (holding the disc), the display's four lit pieces,
ON/OFF and OPEN, and the gamepad's thumbpad and buttons.

The `focused` clip (8 s, looping) plays a disc: ON/OFF lights the display (CD-I), OPEN drops the door and slides the tray out over it (dashes),
the disc is laid in it, and it goes back in; COMPACT DISC INTERACTIVE lights and the play mark flashes while the gamepad is played. Then the
tray brings the disc out again and the player is put off.

Two materials (case, gloss) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/cdi_print.py <images>
    blender --background --python tools/console-models/cdi.py -- <images> godot/themes/console/models/systems/cdimono1.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdi_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, wall  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.85, gloss=0.10)                   # the case duller than it is: the launcher's warm light from below would brown it
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.06                                                   # how far what lies on a face stands out of it
GLOW = {"lit", "silver", "red", "yellow", "white", "metal"}         # the tones shaded only in part
THIN, PLAIN = 0.5, {None, "front", "band", "cover", "key", "pad", "pad_button", "cord"}        # the least shade on these: their narrowest faces would break into dots
FRONTWARD, BACKWARD, UP, DOWN = (0, -1, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def printed(obj, mat, name, place, faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def upright(co):
    return co.x, co.z


def ending(x, line, way, mat, tone):
    """An end of the front: its section, a line of (y, z), at x."""
    return flat([([(x, y, z) for y, z in line], (way, 0, 0))], mat, tone)


# ---- The case --------------------------------------------------------------------------------------------------------------------

def cover(m):
    """The steel cover, its vents and its screws, and the back."""
    mat, h, r = m["case"], L.HALF, 1.4
    round_ = lambda d: [(-h + d, L.LOW), (-h + d, L.TOP - r), (-h + d + 0.4 * r, L.TOP - 0.4 * r - 0.6 * d), (-h + d + r, L.TOP - d), (-h + 3.6, L.TOP - d),  # noqa: E731
                        (h - 3.6, L.TOP - d), (h - d - r, L.TOP - d), (h - d - 0.4 * r, L.TOP - 0.4 * r - 0.6 * d), (h - d, L.TOP - r), (h - d, L.LOW)]
    rows = [[(x, y, z) for x, z in round_(d)] for y, d in ((L.SEAM, 0.0), (L.DEEP - 2.6, 0.0), (L.DEEP - 1.0, 0.0), (L.DEEP, 1.0))]
    away = lambda p: Vector((p.x / 40.0, 0.0, 1.0 if p.z > 80.0 else 0.0))  # noqa: E731
    parts = [tint(smoothed(wall("cover", rows, mat, away), 40.0), mat, "cover")]
    rear = quads("back", [([(x, L.DEEP, z) for x, z in round_(1.0)], BACKWARD)], mat)
    parts.append(printed(rear, mat, "back", lambda co: (-co.x, co.z)))
    x0, x1, y0, y1 = L.VIEWS["vents"]
    parts.append(printed(quads("vents", [([(x, y, L.TOP + ON) for x, y in rect(x0, x1, y0, y1)], UP)], mat), mat, "vents", lambda co: (co.x, co.y)))
    parts.append(flat([([(x, y, L.LOW) for x, y in rect(-h, h, L.SEAM, L.DEEP)], DOWN)], mat, "under"))
    for y, z in L.SCREWS:
        for way in (-1, 1):
            for r1, out, tone in ((4.6, ON, "front"), (2.3, 2 * ON, "steel")):
                ring = [(way * (h + out), y + r1 * math.cos(2 * math.pi * k / 16), z + r1 * math.sin(2 * math.pi * k / 16)) for k in range(16)]
                parts.append(flat([(ring, (way, 0, 0))], mat, tone))
    return parts


def sockets(m):
    """What stands out of the back: the phono sockets and the aerial's two."""
    mat, parts = m["case"], []
    for x, z, r, long, ends in ((52.0, 18.0, 4.3, 9.0, "inside"), (34.6, 18.0, 4.3, 9.0, "red"), (19.6, 18.0, 4.3, 9.0, "white"), (5.6, 18.0, 4.3, 9.0, "yellow"),
                                (-125.6, 47.6, 4.8, 13.0, "metal"), (-125.6, 19.6, 4.8, 13.0, "metal")):
        barrel = tint(smoothed(lathe("socket", [(r + 1.4, 0.0), (r + 1.4, 1.2), (r, 1.2), (r, long), (r - 0.9, long)], mat, 16), 40.0), mat, "metal")
        core = tint(smoothed(lathe("core", [(r - 0.9, long), (1.7, long), (1.5, long - 0.1), (0.0, long - 0.1)], mat, 16), 40.0), mat, ends)
        paint(core, mat, ATLAS.swatch("inside"), lambda c, n, kind: math.hypot(c.x, c.y) < 1.5)
        for part in (barrel, core):
            part.data.transform(Matrix.Translation((x, L.DEEP, z)) @ Matrix.Rotation(math.radians(-90), 4, "X"))
            parts.append(part)
    return parts


# ---- The front --------------------------------------------------------------------------------------------------------------------

def face(m, x0, x1, low=0.0, high=100.0, mat="case", out=0.0):
    """A piece of the front from x0 to x1 and between two heights, taking its print."""
    inner = [z for _, z in L.PROFILE if low < z < high]
    heights = ([high] if high < 100.0 else []) + inner + ([low] if low > 0.0 else [])
    rows = [[(x, L.depth(z) - out, z) for x in (x0, x1)] for z in heights]
    return printed(smoothed(wall("face", rows, m[mat], FRONTWARD), 50.0), m[mat], "front", upright)


def front(m):
    """What stands still of it: the strip along its top, its ends and foot, the keys' panels, the window."""
    mat, h, (foot_y, foot_z), back = m["case"], L.HALF, L.PROFILE[-1], L.FOOT["back"]
    (_, k0), (w0, w1), (r0, _) = L.PARTS["door"], L.PARTS["window"], L.PARTS["right"]
    b = L.BAND
    low = b["z"] - b["thick"]
    top = quads("band", [([(-h, L.SEAM, L.TOP), (-h, b["y"], b["z"]), (h, b["y"], b["z"]), (h, L.SEAM, L.TOP)], UP),
                         ([(-h, b["y"], b["z"]), (h, b["y"], b["z"]), (h, b["y"], low), (-h, b["y"], low)], FRONTWARD),
                         ([(-h, b["y"], low), (h, b["y"], low), (h, 14.0, low), (-h, 14.0, low)], DOWN)], mat)
    bevel(top, 0.5, segments=2, angle=60)
    parts = [tint(smoothed(top, 50.0), mat, "band"), face(m, k0, w0), face(m, r0, h), face(m, w0, w1, *L.GLASS["z"], mat="gloss")]
    line = [*L.PROFILE]
    parts.append(ending(h, [*line, (back, foot_z), (back, 0.0), (L.SEAM, 0.0), (L.SEAM, L.TOP), (b["y"], b["z"])], 1, mat, "front"))
    parts.append(ending(-h, [(13.2, b["z"]), (13.2, foot_z), (back, foot_z), (back, 0.0), (L.SEAM, 0.0), (L.SEAM, L.TOP)], -1, mat, "front"))
    parts.append(ending(k0, [*line, (14.0, foot_z), (14.0, line[0][1])], -1, mat, "recess"))
    parts.append(flat([([(x, y, foot_z) for x, y in rect(k0, w0, foot_y, back)], DOWN), ([(x, y, foot_z) for x, y in rect(r0, h, foot_y, back)], DOWN),
                       ([(x, y, foot_z) for x, y in rect(-h, k0, 13.2, back)], DOWN), ([(x, y, foot_z) for x, y in rect(w0, w1, L.PORTS["y"], back)], DOWN),
                       ([(-h, back, 0.0), (h, back, 0.0), (h, back, foot_z), (-h, back, foot_z)], FRONTWARD),
                       ([(x, y, 0.0) for x, y in rect(-h, h, back, L.SEAM)], DOWN)], mat, "under"))
    parts.append(flat([([(k0, 10.7, 86.0), (h, 10.7, 86.0), (h, 10.7, low + 0.3), (k0, 10.7, low + 0.3)], FRONTWARD)], mat, "cord"))        # closes the hairline under the strip
    return parts + recess(m, k0) + behind_flap(m, w0, w1)


def recess(m, right):
    """Behind the door: the wall there, the tray's opening in it and the dark inside."""
    mat, r = m["case"], L.RECESS
    (z0, z1), (a0, a1, b0, b1), y = r["z"], r["opening"], r["y"]
    sheet = CutSheet()
    plan, hole = rect(-L.HALF, right, z0 - 0.6, z1 + 1.0), rect(a0, a1, b0, b1)
    sheet.cut([(plan, True), (hole, True)], lambda u, v: 0.0)
    keep = lambda u, v: inside(plan, u, v) and not inside(hole, u, v)  # noqa: E731
    parts = [tint(sheet.build("recess", keep, mat, lambda u, v, d: (u, y, v)), mat, "recess")]
    return parts + well(hole, lambda u, v, d: (u, y - d, v), r["deep"], mat, "inside", "inside", tint=tint)


def flap_section(points):
    """Points of the flap, shut, turned down about its pivot."""
    py, pz = L.FLAP["pivot"]
    return [(py - (z - pz), pz + (y - py)) for y, z in points]


def behind_flap(m, x0, x1):
    """The hollow under the window: the plate of sockets, the flap lying open, its two hinges, the volume's wheel."""
    mat, p, f, gap = m["case"], L.PORTS, L.FLAP, L.GROOVE
    (z0, z1), y, glass = p["z"], p["y"], L.GLASS["z"][0]
    plate = quads("ports", [([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], FRONTWARD)], mat)
    parts = [printed(plate, mat, "ports", upright)]
    sides = [(L.depth(z), z) for _, z in L.PROFILE if z < glass]
    for x, way in ((x0, 1), (x1, -1)):
        parts.append(ending(x, [(y, glass), (L.depth(glass), glass), *sides, (y, L.PROFILE[-1][1])], way, mat, "recess"))
    parts.append(flat([([(x, v, glass) for x, v in rect(x0, x1, L.depth(glass), y)], DOWN)], mat, "inside"))
    outer = [(L.depth(f["top"]), f["top"])] + [(v, z) for v, z in L.PROFILE if z < f["top"]]
    t, top, foot = f["thick"], f["top"], L.PROFILE[-1][1]
    shell = [*outer, (t, foot), (t, foot + 4.0), (4.6, foot + 4.0), (4.6, top - 2.0), (t, top - 2.0), (t, top)]
    a, b = x0 + gap, x1 - gap
    lines = [[(x, *q) for x in (a, b)] for q in flap_section(outer)]
    parts.append(printed(smoothed(wall("flap", lines, mat, DOWN), 50.0), mat, "front", lambda co: (co.x, L.FLAP["pivot"][1] - (co.y - L.FLAP["pivot"][0]))))
    inner = flap_section(shell[len(outer) - 1:] + shell[:1])
    for q0, q1, way in zip(inner, inner[1:], (BACKWARD, UP, FRONTWARD, UP, BACKWARD, UP, FRONTWARD)):
        parts.append(flat([([(a, *q0), (b, *q0), (b, *q1), (a, *q1)], way)], mat, "front"))
    for x, way in ((a, -1), (b, 1)):
        parts.append(ending(x, flap_section(shell), way, mat, "front"))
    for x in (28.0, 146.0):
        parts.append(tint(box("hinge", x, x + 9.6, 3.0, y, 9.0, 20.6, mat), mat, "gap"))
    vx, vz, r = p["volume"]
    wheel = lathe("volume", [(r - 0.6, 0.0), (r - 0.6, 6.0), (r - 1.2, 6.6), (0.0, 6.2)], mat, 20)
    wheel.data.transform(Matrix.Translation((vx, y, vz)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    return parts + [tint(smoothed(wheel, 40.0), mat, "knob")]


# ---- What moves in the console ----------------------------------------------------------------------------------------------------

def door(m):
    """The door over the tray, its origin at its pivot; and where that is."""
    mat, (x0, x1), t = m["case"], L.PARTS["door"], L.DOOR["thick"]
    x1 -= 0.3
    foot, top = L.PROFILE[-1][1], L.PROFILE[0][1]
    section = [*L.PROFILE, (t, foot), (t, top)]
    parts = [face(m, x0, x1), ending(x0, section, -1, mat, "front"), ending(x1, section, 1, mat, "recess")]
    parts.append(flat([([(x0, t, foot), (x1, t, foot), (x1, t, top), (x0, t, top)], BACKWARD)], mat, "recess"))
    parts.append(flat([([(x, y, top) for x, y in rect(x0, x1, L.PROFILE[0][0], t)], UP)], mat, "front"))
    parts.append(flat([([(x, y, foot) for x, y in rect(x0, x1, L.PROFILE[-1][0], t)], DOWN)], mat, "under"))
    part, at = join(parts, "door"), Vector(((x0 + x1) / 2, *L.DOOR["pivot"]))
    part.data.transform(Matrix.Translation(-at))
    return part, at


def tray(m):
    """The tray, its origin at its front's middle; where that is, and where the disc lies in it."""
    mat, t, (x0, x1) = m["case"], L.TRAY, L.TRAY["x"]
    (y0, y1), (z0, z1), (cx, cy) = t["front"], t["z"], L.DISC["at"]
    plate = box("plate", x0, x1, y0, y1, z0, z1, mat)
    bevel(plate, 1.0, segments=2, angle=40)
    plan = rect(x0 + 1.0, x1 - 1.0, y1, y0 + t["deep"])
    ring = [(round(cx + t["well"] * math.cos(2 * math.pi * k / 56), 3), round(cy + t["well"] * math.sin(2 * math.pi * k / 56), 3)) for k in range(56)]
    keep = lambda u, v: inside(plan, u, v) and not inside(ring, u, v)  # noqa: E731
    sheet = CutSheet()
    sheet.cut([(plan, True), (ring, True)], lambda u, v: t["bed"])
    parts = [tint(smoothed(plate, 40.0), mat, "tray"), tint(sheet.build("bed", keep, mat), mat, "bed")]
    around = lambda p: Vector((p.x - cx, p.y - cy, 0.0))  # noqa: E731
    parts.append(tint(wall("rim", [[(u, v, z) for u, v in plan] for z in (z0 + 2.0, t["bed"])], mat, around, closed=True), mat, "tray"))
    parts.append(flat([([(u, v, z0 + 2.0) for u, v in plan], DOWN)], mat, "under"))
    parts += well(ring, lambda u, v, h: (u, v, t["bed"] + h), t["sunk"], mat, "bed", "bed", tint=tint)
    slot = [(u, v, t["bed"] - t["sunk"] + ON) for u, v in soft(cx - 19.0, cx + 19.0, cy - 30.0, cy + 58.0, 18.9, 8)]
    parts.append(flat([(slot, UP)], mat, "inside"))         # what the drive's hub and lens come up through
    part, at = join(parts, "tray"), Vector(((x0 + x1) / 2, y0, (z0 + z1) / 2))
    part.data.transform(Matrix.Translation(-at))
    return part, at, Vector((cx, cy, t["bed"] - t["sunk"] + L.DISC["thickness"] / 2 + 0.2)) - at


def disc(m):
    """The CD, its middle at its origin, its label up."""
    r, hole, t, mat = L.DISC["r"], L.DISC["hole"], L.DISC["thickness"] / 2, m["gloss"]
    part = tint(smoothed(lathe("disc", [(hole, t), (hole, -t), (r, -t), (r, t), (hole, t)], mat, 56), 40.0), mat, "silver")
    return printed(part, mat, "disc", lambda co: (co.x, co.y), lambda c, n, kind: n.z > 0.9)


def key(m, name):
    """A key: a round-ended bar standing out of its opening; its origin at its middle on the front, and where it goes."""
    mat, (x0, x1, z0, z1), g = m["case"], L.KEYS[name], L.KEY_GAP
    w, h, middle = (x1 - x0) / 2 - g, (z1 - z0) / 2 - g, ((x0 + x1) / 2, (z0 + z1) / 2)
    rings = [[(x, -out, z) for x, z in soft(-w + d, w - d, -h + d, h - d, h - d - 0.02, 5)] for out, d in ((-1.0, 0.0), (L.KEY_OUT * 0.5, 0.0), (L.KEY_OUT * 0.85, 0.5), (L.KEY_OUT, 1.5))]
    part = tint(smoothed(solid(name, rings, mat), 50.0), mat, "key")
    return part, Vector((middle[0], L.depth(middle[1]), middle[1]))


def light(m, name):
    """A piece of the window with something lit in it, lying on its place."""
    x0, x1, z0, z1 = L.SHOWN[name]
    at = Vector(((x0 + x1) / 2, L.depth((z0 + z1) / 2), (z0 + z1) / 2))
    piece = printed(face(m, x0, x1, z0, z1, "gloss", ON), m["gloss"], name, upright)
    piece.data.transform(Matrix.Translation(-at))
    return piece, at


# ---- The gamepad ------------------------------------------------------------------------------------------------------------------

def outline(half, n=3):
    """A pad's outline from its right half: a smooth closed line, anticlockwise from above."""
    ring = [*half[::-1], *((-x, y) for x, y in half[1:-1])]
    points, s = curve([(*p, 0.0) for p in ring[-3:] + ring + ring[:3]], n), L.PAD_SCALE
    return [(x * s, y * s) for x, y, _ in points[3 * n:(3 + len(ring)) * n]]


def stand():
    return Matrix.Translation((*L.PAD_AT, 0.0)) @ Matrix.Rotation(math.radians(L.PAD_TURN), 4, "Z")


def tier(line, rings, mat):
    """A tier of the pad: walls through (height, how far in), up to its top's edge; that edge."""
    rows = [[(x, y, z) for x, y in (inset(line, d) if d else line)] for z, d in rings]
    out = lambda p: Vector((p.x * 0.4, p.y + 12.0 if abs(p.x) < 45.0 else p.y, 0.2)) if p.z > 0.5 else Vector((0.0, 0.0, -1.0))  # noqa: E731
    return smoothed(wall("tier", rows, mat, out, closed=True), 60.0), [tuple(q[:2]) for q in rows[-1]]


def cap(line, z, mat, way=UP):
    """A flat face over an outline that isn't convex."""
    line = [(round(x, 3), round(y, 3)) for x, y in line]
    sheet = CutSheet()
    sheet.cut([(line, True)], lambda u, v: z)
    return sheet.build("cap", lambda u, v: inside(line, u, v), mat, flip=way is DOWN)


def pad_shell(m):
    """The pad's two tiers, the ring's dish and the buttons' slot."""
    mat, z, s = m["case"], L.PAD_Z, L.PAD_SCALE
    shell, edge = tier(outline(L.SHELL), ((0.0, 5.0), (3.0, 1.8), (z["seam"], 0.0), (z["shoulder"], 0.2), (z["shell"] - 0.8, 1.3), (z["shell"], 3.4)), mat)
    parts = [tint(part, mat, "pad") for part in (shell, cap(edge, z["shell"], mat), cap(inset(outline(L.SHELL), 5.0), 0.0, mat, DOWN))]
    raised, edge = tier(outline(L.RAISED), ((z["seam"] + 3.0, 0.0), (z["raised"] - 2.4, 0.2), (z["raised"] - 0.7, 1.2), (z["raised"], 3.2)), mat)
    parts.append(tint(raised, mat, "pad"))
    edge = [(round(x, 3), round(y, 3)) for x, y in edge]
    cx, r, top = -L.PAD_MIDDLE * s, L.RING, z["raised"]
    circle = [(round(cx + r["r"] * s * math.cos(2 * math.pi * k / 40), 3), round(r["r"] * s * math.sin(2 * math.pi * k / 40), 3)) for k in range(40)]
    sheet = CutSheet()
    sheet.cut([(edge, True), (circle, True)], lambda u, v: top)
    keep = lambda u, v: inside(edge, u, v) and not inside(circle, u, v)  # noqa: E731
    place = lambda co: (co.x, co.y)  # noqa: E731
    parts.append(printed(sheet.build("pad_top", keep, mat), mat, "pad", place))
    dish = lathe("dish", [(r["disc"] * s - 0.5, top - r["deep"]), (r["slope"] * s, top - r["deep"] * 0.7), (r["r"] * s, top)], m["gloss"], 40)
    dish.data.transform(Matrix.Translation((cx, 0.0, 0.0)))
    for p in dish.data.polygons:
        if p.normal.z < 0:
            dish.data.flip_normals()
            break
    parts.append(printed(smoothed(dish, 20.0), m["gloss"], "pad", place))
    return parts


def pad_moving(m):
    """{name: (object, its place in the pad's frame)}: the thumbpad and the three buttons."""
    mat, s, r, top = m["case"], L.PAD_SCALE, L.RING, L.PAD_Z["raised"]
    e = r["disc"] * s
    base = tint(smoothed(lathe("dpad", [(e, -r["deep"] - 0.4), (e, r["high"] - 1.3), (e - 0.5, r["high"] - 0.7), (e - 1.4, r["high"] - 0.5), (3.0, r["high"] - 0.7), (0.0, r["high"] - 1.0)], mat, 36), 40.0), mat, "pad")
    arm, b = 3.6 * s, e - 1.3
    chord = math.sqrt(b * b - arm * arm)
    plan = [(arm, -chord), (arm, -arm), (chord, -arm), (chord, arm), (arm, arm), (arm, chord), (-arm, chord), (-arm, arm), (-chord, arm), (-chord, -arm), (-arm, -arm), (-arm, -chord)]
    cross = solid("cross", [[(x, y, z) for x, y in plan] for z in (0.6, r["high"] + 0.3)], mat)
    bevel(cross, 0.5, segments=1, angle=50)
    dimple = tint(lathe("dimple", [(2.6, r["high"] + 0.34), (0.0, r["high"] + 0.34)], mat, 18), mat, "pad_seat")
    out = {"dpad": (join([base, tint(smoothed(cross, 40.0), mat, "pad_button"), dimple], "dpad"), Vector((-L.PAD_MIDDLE * s, 0.0, top)))}
    e, h = L.BUTTONS["r"] * s, L.BUTTONS["high"]
    for name, at in zip(("one", "two", "three"), L.BUTTONS["at"]):
        button = lathe(name, [(e, -0.6), (e, h - 0.9), (e - 0.4, h - 0.2), (e - 1.1, h), (e - 2.4, h - 0.2), (0.0, h - 0.6)], mat, 24)
        out[name] = (tint(smoothed(button, 45.0), mat, "pad_button"), Vector((at[0] * s, at[1] * s, top)))
    return out


def cord(points, mat, sides=9):
    """The gamepad's cord through points."""
    line, rings, normal = [Vector(p) for p in curve(points, 6)], [], Vector((0.0, 0.31, 0.95))
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * L.CORD_R) for a in [2 * math.pi * j / sides for j in range(sides)]])
    return tint(smoothed(strip("cord", rings, mat, closed=True), 70.0), mat, "cord")


def gamepad(m):
    """The gamepad where it lies, its cord and its plug: what stands still, and what moves with where it goes."""
    mat, frame = m["case"], stand()
    still = pad_shell(m)
    for part in still:
        part.data.transform(frame)
    moving = {}
    for name, (part, at) in pad_moving(m).items():
        part.data.transform(frame.to_3x3().to_4x4())
        moving[name] = (part, frame @ at)
    body = lambda o: tint(o, mat, "cord")  # noqa: E731
    x, z, _ = L.PORTS["input"]
    port, start = Vector((x, L.PORTS["y"], z)), frame @ Vector((0.0, L.SHELL[0][1] * L.PAD_SCALE - 2.0, 12.0))
    parts, end, way = plugs.place(*plugs.duo(body, body), mat, port, FRONTWARD)
    lead, exit_, out = plugs.place(*plugs.grommet(body, 4.6), mat, start, frame.to_3x3() @ Vector((0.0, 1.0, 0.0)))
    path = [exit_ - out * 2.0, exit_ + out * 5.0, *L.CORD, end + way * 7.0 - Vector((0.0, 0.0, 1.5)), end - way * 1.0]
    return still + [smoothed(part, 40.0) for part in parts + lead] + [cord(path, mat)], moving


# ---- The light in it ---------------------------------------------------------------------------------------------------------------

def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (cdi_layout.lit) over its shade, and takes the launcher's lights' own colours out (cdi_layout.cast)."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        gloss = [mat.name.startswith("gloss") for mat in mesh.materials]
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            part, least = gloss[p.material_index] or tone in GLOW, THIN if tone in PLAIN else 0.0
            for i in p.loop_indices:
                v = L.lit(normals[i])
                v = max(least * v, layer.data[i].color[0] * (0.6 + 0.4 * v if part else v))
                layer.data[i].color = (*(v * k for k in L.cast(normals[i])), 1.0)


# ---- The focused clip --------------------------------------------------------------------------------------------------------------

DROP = 46.0          # how far over its well the disc appears
PRESSES = dict(on_off=(4, 230), open=(18, 62, 180), one=(130, 146, 168), two=(138,), three=(154, 162))
ROCKS = [(118, 126, 0.0, 7.0), (134, 142, 7.0, 0.0), (158, 166, 0.0, -7.0)]   # f0, f1, pitch, roll


def tap(f, f0, hold=2):
    """A press at f0: down in two frames, held, back up in three."""
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def between(f, spans):
    """0 to 1 and back over each (starts opening, open, starts shutting, shut)."""
    return max(smooth(phase(f, a, b)) * (1 - smooth(phase(f, c, d))) for a, b, c, d in spans)


def disc_at(f):
    """The disc's pose: it appears over the well once the tray is out, drops in, rides in and out with it, lifts off and goes."""
    if f < 42 or f >= 214:
        return Pose(scale=HIDDEN)
    if f < 50:
        return Pose(z=DROP, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 42, 48)))
    if f < 59:
        return Pose(z=DROP * (1 - ease_in(phase(f, 50, 59))))
    if f < 201:
        return Pose()
    return Pose(z=DROP * ease_out(phase(f, 201, 208)), scale=max(HIDDEN, 1 - ease_in(phase(f, 207, 214))))


def timeline(f):
    shown = dict(name=8 <= f < 21 or 92 <= f < 183, dashes=21 <= f < 92 or 183 <= f < 232, mark=94 <= f < 183, play=100 <= f < 180 and f // 6 % 3 != 2)
    poses = {name: Pose() if on else Pose(scale=HIDDEN) for name, on in shown.items()}
    poses["door"] = Pose(pitch=L.DOOR["opens"] * between(f, ((21, 31, 80, 90), (183, 193, 221, 230))))
    poses["tray"] = Pose(y=-L.TRAY["travel"] * between(f, ((29, 42, 66, 79), (190, 201, 211, 222))))
    poses["disc"] = disc_at(f)
    for name, frames in PRESSES.items():
        d = max(tap(f, f0) for f0 in frames)
        poses[name] = Pose(y=1.1 * d) if name in L.KEYS else Pose(z=-1.4 * d)
    pitch = roll = 0.0
    for f0, f1, a, b in ROCKS:
        t = smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f1, f1 + 4)))
        pitch, roll = pitch + a * t, roll + b * t
    poses["dpad"] = Pose(pitch=pitch, roll=roll)
    return poses


# ---- Main --------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    sheet = bpy.data.images.load(os.path.join(images, "cdi_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, {n: sheet for n in ROUGHNESS})

    still, pressed = gamepad(m)
    keys = {name: key(m, name) for name in L.KEYS}
    everything = cover(m) + sockets(m) + front(m) + still
    for name, (part, at) in keys.items():                   # those the clip never presses stand still
        if name not in PRESSES:
            part.data.transform(Matrix.Translation(at))
            everything.append(part)
    drawer, at, seat = tray(m)
    parts = {"door": door(m), "tray": (drawer, at), "disc": (disc(m), seat, "tray"), **{name: light(m, name) for name in L.SHOWN},
             **{name: spec for name, spec in keys.items() if name in PRESSES}, **pressed}
    for spec in parts.values():
        spec[0].location = spec[1] + (at if len(spec) > 2 else Vector())
    bare = ("disc", "tray", *L.SHOWN)
    resting = [spec[0] for name, spec in parts.items() if name not in bare]
    shade(everything + resting, everything + resting, reach=24.0, strength=0.6, rays=48, ground=0.0)
    shade([parts["tray"][0]], [parts["tray"][0]], reach=24.0, strength=0.5, rays=48)            # as it is when it's out
    shade([parts[name][0] for name in bare if name != "tray"], [], strength=0.0)
    lit(everything + [spec[0] for spec in parts.values()])
    finish("cdi", join(everything, "cdi"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "CD-i", shaded=True)


if __name__ == "__main__":
    main()
