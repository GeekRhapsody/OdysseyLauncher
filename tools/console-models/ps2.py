"""The console theme's PlayStation 2 system model (godot/themes/console/models/systems/ps2.glb): the black launch model and its
DualShock 2, a memory card going in.

Built in Blender from ps2_layout.py's measurements, whose docstring says what the shapes are and how they were measured. The six
fins stand out of the walls along the front and round the right side, with open gaps between them (fins()); the second to the
fifth are cut across the front for the memory cards' shutters, the ports, the disc tray's door and the two buttons. SONY and the
PlayStation mark stand in front of them, their real outlines. The base is set back under them with the blue panel and the fan's
grille; the back has its fan's louvres and its switch. The controller is ps2_pad.py's. The printing is two textures, drawn by
ps2_print.py.

It's black on a dark grid and stays black: it shows by the light on its fins' edges, the dark between them and its logo. The
launcher draws no reflections and no shadows, so both are baked in: the light a studio's lamps would leave on it, seen as the
card shows it, in its vertex colours (mega_drive.lit(), with ps2_layout.LAMPS) and its printing, the shade by relief.shade.

A node tree (card.finish()): the root (the turn to a three-quarter view, ps2_layout.YAW and PITCH; then the model spec's fit)
holding the set; the set holding the memory card, the first slot's shutter, POWER, which holds its lit face, the controller's
ANALOG light, its sticks, d-pad and four buttons. The memory card and what isn't lit are shrunk to nothing.

The `focused` clip (10 s, looping): the memory card comes to the first slot, its shutter swings in and the card goes in; POWER is
pressed and its light turns from red to green, ANALOG's lights red, and the game is played on the controller; POWER again, the
lights go back, and the card comes out.

Three materials (satin; media, gloss) and two 1024² textures, within the system model budget. Run from the repo root:

    python tools/console-models/ps2_print.py artifacts/ps2
    blender -b --factory-startup --python tools/console-models/ps2.py -- artifacts/ps2 godot/themes/console/models/systems/ps2.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps2_layout as L  # noqa: E402
import ps2_pad  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive import finished, lit  # noqa: E402
from mega_drive_cartridge import box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import Sheet, inside, shade, strip  # noqa: E402

ROUGHNESS = dict(satin=0.55, media=0.5, gloss=0.3)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
MEDIA = Atlas(L.ATLAS, L.MEDIA, L.MEDIA_SWATCHES)


def everywhere(c, n, kind):
    return True


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def face(m, name, corners, way, tone="body"):
    return tint(quads(name, [(corners, way)], m["satin"]), m["satin"], tone)


def printed(obj, mat, atlas, region, view, across=lambda co: co.x, keep=everywhere):
    """Prints a face from a region that shows view (from, to, from, to: across it and up)."""
    a0, a1, z0, z1 = view
    uv = atlas.uv(region, a1 - a0, z1 - z0)
    paint(obj, mat, lambda co: uv(across(co) - a0, z1 - co.z), keep)
    return obj


# ---- The fins ----------------------------------------------------------------------------------------------------------

def stations(span, d, end=L.DEPTH):
    """The points of a fin's edge along one of its spans, d in from it: its front, and the ends' ways round the corners."""
    first, last = L.around(d, end=end)
    a, b = span
    return (first if a == -L.HALF else [(a, d)]) + (last if b == L.HALF else [(b, d)])


def fin(m, top, span, cut=0.0):
    """One span of a fin: its underside, its front with its two edges bevelled, its top, and its ends."""
    low, e = top - L.FIN, L.EDGE
    rows = [(L.ROOT + 0.2, low), (e, low), (0.0, low + e), (0.0, top - e), (e, top)] + ([] if cut else [(L.ROOT + 0.2, top)])
    points = [[(x, y, z) for x, y in stations(span, d, L.DEPTH - (d if cut and z > top - e else 0.0))] for d, z in rows]
    part = tint(strip("fin", points, m["satin"]), m["satin"], "body")
    caps = [([row[k] for row in points] + ([(points[-1][k][0], L.ROOT, top), (points[-1][k][0], L.ROOT, low)] if cut else []), way)
            for k, way, bare in ((0, (-1, 0, 0), span[0] == -L.HALF), (-1, (1, 0, 0), span[1] == L.HALF)) if not bare]
    if span[1] == L.HALF:
        caps.append(([row[-1] for row in points[:5]] + [(L.HALF - L.ROOT, L.DEPTH, top), (L.HALF - L.ROOT, L.DEPTH, low)], (0, 1, 0)))
    parts = [finished(part, 30.0)]
    if caps:
        parts.append(tint(quads("cap", caps, m["satin"]), m["satin"], "body"))
    return parts


def fins(m):
    parts = fin(m, L.FINS[0], (-L.HALF, L.HALF), cut=1.0)
    for top, spans in list(zip(L.FINS, L.CUTS))[1:]:
        for span in spans:
            parts += fin(m, top, span)
    for top in L.FINS[2:4]:                                 # the disc tray's door
        parts += fin(m, top, L.TRAY)
    return parts


def lid(m):
    """The top, and the plain edges it has behind and on the left."""
    e = L.EDGE
    x, y, z = L.HALF, L.DEPTH, L.TOP
    front, side = L.around(e, end=y - e)
    ring = [(-x + e, y - e)] + front + side
    sheet = CutSheet()
    sheet.cut([(ring, True)], lambda a, b: z)
    sheet.fill(lambda a, b: inside(ring, a, b), lambda a, b: z, 30.0)
    top = sheet.build("lid", lambda a, b: inside(ring, a, b), m["satin"])
    uv = PRINT.uv("top", 2 * L.HALF, L.DEPTH)
    paint(top, m["satin"], lambda co: uv(co.x + L.HALF, L.DEPTH - co.y), everywhere)
    low = z - L.FIN
    edge = strip("edge", [[(x, y, z - e), (-x, y, z - e), (-x, L.NOTCH, z - e)], [(x - e, y - e, z), (-x + e, y - e, z), (-x + e, L.NOTCH, z)]], m["satin"])
    under = quads("under", [([(-x, L.NOTCH, low), (-x, 0.4, low), (-x + 6.0, 0.4, low), (-x + 6.0, L.NOTCH, low)], (0, 0, -1))], m["satin"])
    return [top, tint(edge, m["satin"], "body"), tint(under, m["satin"], "root")]


def walls(m):
    """What the fins stand out of: the front, with the memory cards' slots cut in it, and round its two ends."""
    first, last = L.around(L.ROOT)
    low, high = L.SPLIT, L.FINS[0] - L.FIN
    parts = []
    for path in (first, last):
        parts.append(tint(strip("root", [[(x, y, z) for x, y in path] for z in (low, high)], m["satin"]), m["satin"], "root"))
    a, b = first[-1][0], last[0][0]
    outline = [(a, low), (b, low), (b, high), (a, high)]
    S = L.SLOT
    holes = [[(x - S["half"], S["z"][0]), (x + S["half"], S["z"][0]), (x + S["half"], S["z"][1]), (x - S["half"], S["z"][1])] for x in L.SLOTS]
    sheet = CutSheet()
    sheet.cut([(outline, True)] + [(hole, True) for hole in holes], lambda x, z: 0.0)
    keep = lambda x, z: inside(outline, x, z) and not any(inside(hole, x, z) for hole in holes)  # noqa: E731
    sheet.fill(keep, lambda x, z: 0.0, 9.0)
    parts.append(tint(sheet.build("root", keep, m["satin"], lambda x, z, h: (x, L.ROOT, z)), m["satin"], "root"))
    for hole, deep in zip(holes, (S["deep"], S["blind"])):
        parts += well(hole, lambda x, z, h: (x, L.ROOT - h, z), deep, m["satin"], "gap", "dark", tint=tint)
    x = -L.HALF                                             # the left side's step behind the fins
    parts.append(face(m, "step", [(x, L.NOTCH, low), (x + L.ROOT, L.NOTCH, low), (x + L.ROOT, L.NOTCH, high), (x, L.NOTCH, high)], (0, -1, 0), "gap"))
    return parts


# ---- What is on the front ------------------------------------------------------------------------------------------------

def shutter(m):
    """A memory card slot's shutter about its hinge, along its top."""
    S = L.SHUTTER
    half, (low, high), y = S["half"], S["z"], S["front"]
    part = box("shutter", -half, half, y, y + S["thick"], low, high, m["media"])
    coloured(part, m["media"], MEDIA, "body")
    printed(part, m["media"], MEDIA, "shutter", (-half, half, low, high), keep=lambda c, n, kind: n.y < -0.9)
    part.data.transform(Matrix.Translation((0.0, -y, -high)))
    return part, Vector((0.0, y, high))


def ports(m):
    """Each port's three lobes with their contacts, the lip under each slot, the arrow over each port; the second slot's
    shutter, which stays shut."""
    P, parts = L.PORT, []
    z0, z1 = P["z"]
    for x in L.SLOTS:
        for a, b in P["lobes"]:
            shape = rounded(x + (a + b) / 2, (z0 + z1) / 2, b - a, z1 - z0, 1.7, 4)
            inner = rounded(x + (a + b) / 2, (z0 + z1) / 2, b - a - 0.7, z1 - z0 - 0.7, 1.4, 4)
            parts.append(finished(tint(solid("lobe", [[(u, L.ROOT + 0.2, v) for u, v in shape], [(u, P["front"] + 0.35, v) for u, v in shape], [(u, P["front"], v) for u, v in inner]],
                                             m["satin"]), m["satin"], "body")))
            for k in (-1, 0, 1):
                u = x + (a + b) / 2 + k * 3.6
                hole = [(u + 0.75 * math.cos(t), P["front"] - 0.03, (z0 + z1) / 2 - 0.1 + 0.75 * math.sin(t)) for t in [math.pi * j / 4 for j in range(8)]]
                parts.append(face(m, "contact", hole, (0, -1, 0), "dark"))
        half, low = L.SHUTTER["half"], 54.8
        parts.append(tint(box("lip", x - half, x + half, 1.4, L.ROOT + 0.4, low, low + 0.5, m["satin"]), m["satin"], "body"))
        wide, high, point = L.ARROW
        parts.append(face(m, "arrow", [(x - wide, -0.03, high), (x + wide, -0.03, high), (x, -0.03, point)], (0, -1, 0), "gap"))
    a, b, low, high = L.WORDS["view"]
    word = quads("words", [([(a, -0.03, low), (b, -0.03, low), (b, -0.03, high), (a, -0.03, high)], (0, -1, 0))], m["media"])
    parts.append(printed(word, m["media"], MEDIA, "words", L.WORDS["view"]))
    shut, where = shutter(m)
    shut.data.transform(Matrix.Translation(where + Vector((L.SLOTS[1], 0.0, 0.0))))
    return parts + [shut]


def push(m, name):
    """POWER or eject about its middle, its face printed."""
    w, h = L.BUTTONS["size"]
    front = L.BUTTONS["front"]
    ring = lambda d, y: [(a, y, b) for a, b in rounded(0.0, 0.0, w - 2 * d, h - 2 * d, 0.6, 2)]  # noqa: E731
    part = solid(name, [ring(0.0, L.ROOT + 1.5), ring(0.0, front + 0.4), ring(0.4, front)], m["media"])
    coloured(part, m["media"], MEDIA, "body")
    printed(part, m["media"], MEDIA, name, (-w / 2, w / 2, -h / 2, h / 2), keep=lambda c, n, kind: n.y < -0.95)
    x, z = L.BUTTONS[name]
    return finished(part, 30.0), Vector((x, 0.0, z))


def lit_face(m):
    """POWER's face with its light green, over its own."""
    w, h = (v - 0.7 for v in L.BUTTONS["size"])
    y = L.BUTTONS["front"] - 0.06
    part = quads("lit", [([(-w / 2, y, -h / 2), (w / 2, y, -h / 2), (w / 2, y, h / 2), (-w / 2, y, h / 2)], (0, -1, 0))], m["media"])
    return printed(part, m["media"], MEDIA, "power_lit", (-(w + 0.7) / 2, (w + 0.7) / 2, -(h + 0.7) / 2, (h + 0.7) / 2))


def raised(m, name, place, front, back, tone):
    """A part of the lettering standing out of the front: place((x, y)) puts it in (x, z)."""
    loops = [[place(p) for p in loop] for loop in L.lettering(name)]
    keep = lambda x, z: sum(inside(loop, x, z) for loop in loops) % 2 == 1  # noqa: E731
    sheet = Sheet()
    for loop in loops:
        sheet.line(loop, lambda x, z: 0.0, closed=True)
    parts = [sheet.build(name, keep, m["satin"], lambda x, z, h: (x, front, z))]
    for loop in loops:
        parts.append(strip("edge", [[(x, y, z) for x, z in loop] for y in (back, front)], m["satin"], closed=True))
        centre = parts[-1].data.polygons[0]                 # outwards, whichever way round its outline runs
        x, _, z = centre.center + centre.normal * 0.05
        if keep(x, z):
            parts[-1].data.flip_normals()
    return tint(join(parts, name), m["satin"], tone)


def marks(m):
    """SONY down the right end, over the fins and the gaps between them, and the PlayStation mark on the disc tray's door."""
    S, k = L.SONY, L.SONY["length"] / 569.2
    (x, z), M = S["at"], L.MARK
    parts = [raised(m, "sony", lambda p: (x + (50.0 - p[1]) * k, z + (284.6 - p[0]) * k), S["front"], S["back"], "white")]
    (u, v), h = M["at"], M["height"] / 100
    place = lambda p: (u + (p[0] - 65.9) * h, v + (50.0 - p[1]) * h)  # noqa: E731
    return parts + [raised(m, name, place, M["front"] + (0.0 if name == "red" else 0.25), M["back"], name) for name in ("red", "yellow", "blue", "green")]


# ---- The base, the sides and the back --------------------------------------------------------------------------------------

def base(m):
    """The base, its front printed, set back in front and on the right; the upper body's underside round it; the feet."""
    left, right, front, back, low, high = -L.HALF, L.BASE["right"], L.BASE["front"], L.DEPTH, 0.0, L.SPLIT
    e = 0.6
    wall = quads("base", [([(left, front, low), (right - e, front, low), (right - e, front, high), (left, front, high)], (0, -1, 0))], m["satin"])
    parts = [printed(wall, m["satin"], PRINT, "base", L.FRONT_VIEW)]
    edge = strip("corner", [[(right - e, front, z), (right, front + e, z), (right, back, z)] for z in (low, high)], m["satin"])
    parts.append(tint(edge, m["satin"], "body"))
    parts.append(face(m, "foot", [(left, front, low), (right, front, low), (right, back, low), (left, back, low)], (0, 0, -1), "under"))
    x, y = L.HALF - L.ROOT, L.ROOT
    under = [([(-x, y, high), (x, y, high), (x, front, high), (-x, front, high)], (0, 0, -1)), ([(right, front, high), (x, front, high), (x, back, high), (right, back, high)], (0, 0, -1))]
    parts.append(tint(quads("under", under, m["satin"]), m["satin"], "under"))
    F = L.FEET
    for fx in (-128.0, 100.0):
        for fy in (34.0, 160.0):
            parts.append(tint(solid("pad", [[(fx + 7.0 * math.cos(a), fy + 7.0 * math.sin(a), z) for a in [2 * math.pi * k / 16 for k in range(16)]] for z in (-F["under"], 0.1)], m["satin"]),
                              m["satin"], "rubber"))
    w, h = F["size"]
    for fy in F["y"]:                                       # the left side's, which it stands on
        for fz in F["z"]:
            ring = lambda d, out: [(left - out, a, b) for a, b in rounded(fy, fz, w - 2 * d, h - 2 * d, 1.6, 3)]  # noqa: E731, B023
            parts.append(finished(tint(solid("foot", [ring(0.0, -0.1), ring(0.2, F["out"] - 0.8), ring(1.0, F["out"])], m["satin"]), m["satin"], "rubber")))
    return parts


def left_side(m):
    """The flat left side, of the upper body and the base, and the joint between them."""
    x, y0, y1, e = -L.HALF, L.NOTCH, L.DEPTH, 0.35
    low, high, seam = 0.0, L.TOP - L.EDGE, L.SPLIT - 0.6
    out = (-1, 0, 0)
    parts = [face(m, "side", [(x, y0, seam + e), (x, y1, seam + e), (x, y1, high), (x, y0, high)], out),
             face(m, "side", [(x, L.BASE["front"], low), (x, y1, low), (x, y1, seam - e), (x, L.BASE["front"], seam - e)], out)]
    parts.append(face(m, "seam", [(x + 0.3, y0, seam - e - 1.5), (x + 0.3, y1, seam - e - 1.5), (x + 0.3, y1, seam + e + 1.5), (x + 0.3, y0, seam + e + 1.5)], out, "dark"))
    return parts


def back(m):
    """The back, printed, its fan's opening cut in it with its louvres, and its switch."""
    y, x1 = L.DEPTH, L.HALF
    outline = [(-x1, 0.0), (L.BASE["right"], 0.0), (L.BASE["right"], L.SPLIT), (x1 - L.ROOT, L.SPLIT), (x1 - L.ROOT, L.TOP - L.FIN), (x1, L.TOP - L.FIN), (x1, L.TOP - L.EDGE), (-x1, L.TOP - L.EDGE)]
    F = L.FAN
    (a, b), (low, high) = F["x"], F["z"]
    hole = [(a, low), (b, low), (b, high), (a, high)]
    sheet = CutSheet()
    sheet.cut([(outline, True), (hole, True)], lambda x, z: 0.0)
    wall = sheet.build("back", lambda x, z: inside(outline, x, z) and not inside(hole, x, z), m["satin"], lambda x, z, h: (x, y, z), flip=True)
    parts = [printed(wall, m["satin"], PRINT, "back", L.BACK_VIEW, across=lambda co: -co.x)]
    sides = [([(a, y, low), (b, y, low), (b, y - F["deep"], low), (a, y - F["deep"], low)], (0, 0, 1)), ([(a, y, high), (b, y, high), (b, y - F["deep"], high), (a, y - F["deep"], high)], (0, 0, -1))]
    sides += [([(x, y, low), (x, y, high), (x, y - F["deep"], high), (x, y - F["deep"], low)], (way, 0, 0)) for x, way in ((a, 1), (b, -1))]
    parts += [tint(quads("reveal", sides, m["satin"]), m["satin"], "gap"), face(m, "inside", [(x, y - F["deep"], z) for x, z in hole], (0, 1, 0), "dark")]
    middle, r = ((a + b) / 2, (low + high) / 2), 27.0        # the fan behind them: its hub
    hub = [(middle[0] + 11.5 * math.cos(t), y - F["deep"] + 0.1, middle[1] + 11.5 * math.sin(t)) for t in [2 * math.pi * k / 24 for k in range(24)]]
    parts.append(face(m, "hub", hub, (0, 1, 0), "root"))
    for x in (middle[0] - r / 2 - 2.0, middle[0], middle[0] + r / 2 + 2.0):
        parts.append(tint(box("post", x - 0.9, x + 0.9, y - 3.6, y - 1.8, low, high, m["satin"]), m["satin"], "under"))
    for top in F["tops"]:
        parts.append(finished(tint(louvre(m, a + 0.4, b - 0.4, y, top), m["satin"], "body"), 30.0))
    a, b, low, high = L.SWITCH
    x0, x1, z0, z1 = a + 5.8, b - 5.4, low + 3.3, high - 3.1
    x = x1 - 6.2                                            # it rocks about here
    rocker = solid("switch", [[(u, v, z) for u, v in ((x0, y - 0.2), (x0, y + 2.4), (x, y + 0.3), (x1, y + 0.9), (x1, y - 0.2))] for z in (z0, z1)], m["satin"])
    return parts + [tint(rocker, m["satin"], "body")]


def louvre(m, a, b, y, top):
    """One of the fan's louvres across the back."""
    low, e = top - L.FAN["thick"], 0.4
    profile = [(y - 3.0, low), (y - e, low), (y, low + e), (y, top - e), (y - e, top), (y - 3.0, top)]
    return solid("louvre", [[(x, p, z) for p, z in profile] for x in (a, b)], m["satin"])


# ---- The memory card -------------------------------------------------------------------------------------------------------

def memory_card(m):
    """The memory card where it sits in the first slot, about the middle of its outer end."""
    C = L.CARD
    half, r, length = C["half"], C["round"], C["length"]
    low, high = (v - sum(C["z"]) / 2 for v in C["z"])
    turn = [math.radians(a) for a in (0.0, 22.5, 45.0, 67.5, 90.0)]

    def plan(d):
        near = [(-half + r - (r - d) * math.cos(a), r - (r - d) * math.sin(a)) for a in turn]
        return near + [(-x, y) for x, y in reversed(near)] + [(half - d, length - d), (-half + d, length - d)]
    part = solid("memory_card", [[(x, y, z) for x, y in plan(d)] for d, z in ((0.7, low), (0.0, low + 0.7), (0.0, high - 0.8), (0.25, high - 0.25), (0.8, high))], m["media"])
    coloured(part, m["media"], MEDIA, "body")
    uv = MEDIA.uv("card", 2 * half, length)
    paint(part, m["media"], lambda co: uv(co.x + half, length - co.y), lambda c, n, kind: n.z > 0.95)
    return finished(part, 30.0), Vector((L.SLOTS[0], -C["out"], sum(C["z"]) / 2))


# ---- The focused clip ------------------------------------------------------------------------------------------------------

IN, ON, OFF, OUT = (16, 52), 66, 254, (264, 294)            # the card comes and goes in; POWER pressed, twice; it comes out
AWAY = 62.0                                                 # how far out of its place the card appears
HITS = dict(cross=(98, 120, 142, 178, 200, 222), circle=(110, 166, 210), square=(132, 188), triangle=(154, 232))


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def card_at(f):
    """How far out of its place the memory card is, and its size."""
    (a, b), (c, d) = IN, OUT
    out = AWAY * (1 - smooth(phase(f, a + 12, b)) + smooth(phase(f, c, d - 10)))
    return out, max(HIDDEN, min(1.0, back_out(phase(f, a, a + 9)) if f < 150 else 1 - ease_in(phase(f, d - 9, d))))


def timeline(f, normal):
    """Every part's pose. normal: the way out of the controller's face, which its buttons sink along."""
    out, size = card_at(f)
    gap = out - (L.CARD["length"] - L.CARD["out"])          # the card's inner end from the fins' front
    on = ON + 4 <= f < OFF + 4
    t = phase(f, 88, 244)
    k = min(1.0, 5.0 * t, 5.0 * (1 - t)) if 0 < t < 1 else 0.0
    wave = lambda turns, amount, shift=0.0: amount * k * math.sin(2 * math.pi * turns * t + shift)  # noqa: E731
    poses = {"memory_card": Pose(y=-out, scale=size), "shutter": Pose(pitch=88.0 * smooth(phase(-gap, -11.0, -1.5))),
             "power": Pose(y=1.0 * max(tap(f, ON), tap(f, OFF))), "power_lit": Pose() if on else Pose(scale=HIDDEN),
             "analog": Pose() if on else Pose(scale=HIDDEN),
             "left": Pose(pitch=wave(4.0, 12.0), roll=wave(3.0, 12.0, 1.4)), "right": Pose(pitch=wave(2.0, 11.0, 1.0), roll=wave(3.0, 13.0)),
             "dpad": Pose(pitch=wave(3.0, 3.5), roll=wave(2.0, 3.5, 0.8))}
    for name, hits in HITS.items():
        poses[name] = Pose(*(normal * -1.6 * max(tap(f, f0) for f0 in hits)))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------------

def light(m, still, moving):
    """The light on the console's parts and the shade in its gaps, its two textures' parts apart."""
    names = lambda o: {mat.name for mat in o.data.materials}  # noqa: E731
    parts = still + moving
    for mat, places in (("satin", L.SWATCHES), ("media", L.MEDIA_SWATCHES)):
        lit([o for o in parts if mat in names(o)], still, L.YAW, L.PITCH, places, (L.ATLAS, L.ATLAS), reach=9.0, strength=0.75, rays=48, boxes=L.BOXES, lamps=L.LAMPS)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (L.YAW, L.PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    prints = {name: bpy.data.images.load(os.path.join(images, f"ps2_{name}.png")) for name in ("print", "media")}
    m = materials(L.COLOURS, ROUGHNESS, dict(satin=prints["print"], media=prints["media"], gloss=prints["media"]))

    fixed, where = push(m, "eject")
    fixed.data.transform(Matrix.Translation(where))
    still = fins(m) + lid(m) + walls(m) + ports(m) + marks(m) + base(m) + left_side(m) + back(m) + [fixed]
    door, hinge = shutter(m)
    parts = dict(shutter=(door, hinge + Vector((L.SLOTS[0], 0.0, 0.0))), power=push(m, "power"), memory_card=memory_card(m))
    for part, where in parts.values():                      # each where it stands, for the light
        part.location = where
    light(m, still, [part for part, _ in parts.values()])
    whole = join(still, "ps2")

    glow = lit_face(m)
    shade([glow], [whole], strength=0.0)
    parts["power_lit"] = (glow, Vector((0.0, 0.0, 0.0)), "power")
    pad, held, normal = ps2_pad.build(m)
    for name, (part, where) in held.items():
        part.data.transform(Matrix.Translation(-where))
        parts[name] = (part, where)
    whole = join([whole, pad], "ps2")
    finish("ps2", whole, parts, lambda f: timeline(f, normal), L.LENGTH, yaw, pitch, out, "PlayStation 2", shaded=True)


if __name__ == "__main__":
    main()
