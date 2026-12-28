"""The console theme's Amstrad GX4000 system model (godot/themes/console/models/systems/gx4000.glb): Amstrad's console of 1990, one of its controllers
plugged into its left port, lying in front of it.

Built in Blender from the real one's measurements (gx4000_layout.py: its photographs' cameras solved with its shape). The shell is sheets: its top, one
arch from end to end with the deck round the slot a little higher; the two rails with their round ends, their louvres cut into them, the right one cut
level round the switch and its front end PAUSE; the hollow and the bar at each end; the thick edge that swings out over the front and overhangs the back.
Under it are the straight faces with their ports, and the belly. What is thinner than a pixel in the grid (the lines across the top, the channels along
its back) is printed, so that the mipmaps soften it.

White plastic burns out to one flat shape under the launcher's lights, so the way each face turns to the light (gx4000_layout.lit) and the shade in the
hollows (relief.shade) are baked into the vertex colours.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (home in its slot, shrunk to nothing), the slot's two flaps, the
power switch, PAUSE, and the controller's D-pad and buttons.

The `focused` clip (8 s, looping) plays a cartridge (a made-up game): it drops into the slot, pushing the flaps down; the switch slides across; the game
is played on the D-pad, 1 and 2, PAUSE stops it and starts it again; then the switch goes back and the cartridge rises out, the flaps closing after it.
The power light's window stays dark: no photograph found shows it lit.

Two materials (case, gloss) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/gx4000_print.py artifacts/made-up-games <images>
    blender --background --python tools/console-models/gx4000.py -- <images> godot/themes/console/models/systems/gx4000.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gx4000_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, spread, wall  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from props import tube  # noqa: E402
from relief import inside, lathe, shade  # noqa: E402

ROUGHNESS = dict(case=0.5, gloss=0.32)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.06                                                   # how far what lies on a face stands out of it
EDGE = 2.2                                                  # how far in from the shell's edge its top starts to turn over
ALONG = (115.0, 108.0, 100.0, 92.0, 84.0, 76.0, 68.0, 60.0, 52.0, 44.0, 36.0, 28.0, 19.0, 10.0)        # where the shell's front edge has its corners,
UNDER = (116.0, 108.0, 100.0, 92.0, 84.0, 74.0, 50.0)       # and the lower half's: the faces between them have the same
LIP_ROWS = ((EDGE, 1.0), (1.1, 0.90), (0.3, 0.68), (0.0, 0.42), (0.35, 0.14), (1.3, 0.0))      # round that edge: in from it, and up from its foot


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def printed(obj, mat, name, place, faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def from_above(obj, mat):
    return printed(obj, mat, "top", lambda co: (co.x, co.y))


def sheet(outline, holes, lines, height, mat, place=lambda u, v, h: (u, v, h)):
    """A sheet over an outline with holes in it, its edges along lines; height(u, v) its height, place(u, v, height) stands it."""
    piece = CutSheet()
    piece.cut([(outline, True)] + [(h, True) for h in holes] + [(line, False) for line in lines], height)
    return piece.build("sheet", lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes), mat, place)


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def hem(points, mat):
    """A strip a little under the top along a line two of its parts meet at, so that no gap shows between them: its two sides, end to end."""
    n = len(points) // 2
    return tint(wall("hem", [[(x, y, L.arch(x) - 0.35) for x, y in side] for side in (points[:n], points[n:])], mat, (0, 0, 1)), mat, "case")


def mirrored(line):
    return [(-x, y) for x, y in reversed(line)]


# ---- The shell -------------------------------------------------------------------------------------------------------------------

def edges():
    """The shell's edge from above where it overhangs, right to left: the front run, from one hollow round the front to the other, and the back run."""
    c, (y0, y1) = L.CORNER, L.HOLLOW["y"]
    front = [(L.HALF, y0), (L.HALF, (y0 + c) / 2)] + arc(L.HALF - c, c, c, 0.0, -90.0, 5)
    front += [(x, L.between(L.FRONT, x)) for x in ALONG]
    back = [(L.HALF, y1), (L.HALF, (y1 + L.BACK - c) / 2)] + arc(L.HALF - c, L.BACK - c, c, 0.0, 90.0, 5)
    back += [(x, L.BACK) for x in (112.0, 102.0, 92.0, 80.0, 66.0, 50.0, 25.0)]
    return [run + [(0.0, L.between(L.FRONT, 0.0) if run is front else L.BACK)] + [(-x, y) for x, y in reversed(run)] for run in (front, back)]


def drawn(run, d):
    """An edge moved in by d."""
    out = []
    for k, p in enumerate(run):
        a, b = Vector(run[max(0, k - 1)]), Vector(run[min(len(run) - 1, k + 1)])
        way = (b - a).normalized()
        n = Vector((-way.y, way.x))
        if n.dot(Vector((0.0, 70.0)) - Vector(p)) < 0:
            n = -n
        if k in (0, len(run) - 1):
            n = Vector((-math.copysign(1.0, p[0]), 0.0))
        out.append(tuple(Vector(p) + n * d))
    return out


def lip(m, run):
    """The shell's thick edge along a run, from the top's sheet over and under it."""
    top = [L.arch(x) for x, _ in drawn(run, EDGE)]
    foot = [L.between(L.LIP, abs(x)) for x, _ in run]
    rows = [[(x, y, L.arch(x) - 0.3) for x, y in drawn(run, EDGE + 1.4)]]           # a little under the top, so that no gap shows between them
    for d, share in LIP_ROWS:
        rows.append([(x, y, low + (high - low) * share) for (x, y), low, high in zip(drawn(run, d), foot, top)])
    centre = Vector((0.0, 70.0, 26.0))
    over = smoothed(wall("lip", rows, m["case"], lambda p: p - centre), 50.0)
    inner = [(x, min(max(y, 1.5), L.FACE - 1.5), z) for x, y, z in rows[-1]]        # on past the faces, which reach up a little beyond it
    under = wall("under", [rows[-1], inner], m["case"], (0, 0, -1))
    return [tint(part, m["case"], "case") for part in (over, under)]


def stadium(way, half, y0=None):
    """A rail's outline, anticlockwise: half its width; from y0 on, or with its round front end."""
    x, (a, b) = way * L.RAIL["x"], L.RAIL["y"]
    front = arc(x, a, half, 180.0, 360.0, 14) if y0 is None else [(x - half, y0), (x + half, y0)]
    return front + arc(x, b, half, 0.0, 180.0, 14)


def deck(m, runs):
    """The shell's top round all that stands in it."""
    mat, s, h, p = m["case"], L.SLOT, L.HOLLOW, L.PAUSE
    front, back = (drawn(run, EDGE) for run in runs)
    inner, (y0, y1) = h["line"][0][0], h["y"]
    outline = front[::-1] + [(inner, y0), (inner, y1)] + back + [(-inner, y1), (-inner, y0)]
    slot = slot_outline()
    paused = [(L.RAIL["x"] - L.RAIL["half"], 40.0), (L.RAIL["x"] - L.RAIL["half"], p["y"])] + arc(L.RAIL["x"], p["y"], p["r"], 180.0, 360.0, 18)
    paused += [(L.RAIL["x"] + L.RAIL["half"], p["y"])] + arc(L.RAIL["x"], L.RAIL["y"][1], L.RAIL["half"], 0.0, 180.0, 14)
    a, b = L.DECK["fade"]
    lines = [[(way * x, -30.0), (way * x, 165.0)] for x in (12.0, 24.0, 37.0, 54.0, 65.0, 76.0, 84.0, 90.0, 95.0, 100.0, 105.0, 110.0, 114.0, 118.0, 121.0) for way in (-1, 1)]
    lines += [[(-L.HALF, y), (L.HALF, y)] for y in (-12.0, 2.0, 10.0, 22.0, 31.6, 80.0, 95.0, 110.0, 125.6, 136.0, 148.0)] + [[(-b, y), (b, y)] for y in L.DECK["y"]]
    piece = sheet(outline, [stadium(-1, L.RAIL["half"]), paused, slot], lines, L.deck, mat)
    return from_above(smoothed(piece, 14.0), mat)


def slot_outline():
    s = L.SLOT
    (nx, ny), x, (y0, y1) = s["notch"], s["x"], s["y"]
    return [(-x, y0), (x, y0), (x, y1), (nx, y1), (nx, ny), (-nx, ny), (-nx, y1), (-x, y1)]


def hollow(x):
    """The height in the hollow, x from the middle: its side, then the bar, whose outer half is as round as the shell itself, a hair lower."""
    b, side = L.BAR, L.HOLLOW["line"]
    if x < side[-1][0]:
        return L.between(((side[0][0], L.arch(side[0][0])), *side[1:]), x)
    bar = b["z"] + math.sqrt(max(0.0, b["r"] ** 2 - (x - b["x"]) ** 2))
    return min(bar, L.arch(x) - 0.25) if x > b["x"] - 4.0 else bar


def ends(m, runs):
    """The hollow and the bar at each end, and the walls between them and the blocks in front and behind."""
    mat, (y0, y1), side, parts = m["case"], L.HOLLOW["y"], L.HOLLOW["line"], []
    first, turn, last = side[0][0], side[-1][0], L.HALF - EDGE
    slope = [(x, hollow(x)) for x in spread(first, turn - 0.01, 1.4)]
    bar = slope[-1:] + [(x, hollow(x)) for x in (turn, 109.3, 110.3, 111.6, 113.2, 115.0, 117.0, 119.0, 121.0, last)] + [(124.2, 16.9), (124.8, L.SEAM), (124.8, L.SEAM - 1.0)]
    for way in (-1, 1):
        for line, name in ((slope, "hollow"), (bar, "bar")):
            face = (lambda p: Vector((way, 0.0, 1.2))) if name == "hollow" else (lambda p: Vector((p.x - way * L.BAR["x"], 0.0, p.z - L.BAR["z"])))
            rows = [[(way * x, y, z) for x, z in line] for y in [y0, y0 + 4.0, y0 + 10.0, *spread(y0 + 20.0, y1 - 20.0, 14.0), y1 - 10.0, y1 - 4.0, y1]]
            parts.append(from_above(smoothed(wall(name, rows, mat, face), 40.0), mat))
        parts.append(tint(wall("hem", [[(way * x, y, L.arch(x) - 0.35) for y in (y0, y1)] for x in (first - 1.2, first + 0.3)], mat, (0, 0, 1)), mat, "case"))
        xs = [x for x, _ in slope[:-1] + bar[:-3]]
        for y, run, face in ((y0, runs[0], 1), (y1, runs[1], -1)):
            rows = [[(way * x, y, z) for x, z in line] for line in ([(x, hollow(x) - 0.02) for x in xs], [(x, L.arch(x)) for x in xs])]
            parts.append(tint(wall("end", rows, mat, (0, face, 0)), mat, "case"))
            parts.append(hem([(way * x, v) for v in (y - face * 1.2, y) for x in xs], mat))
            high, low = L.arch(last), L.SEAM
            cap = [(way * x, y, z) for x, z in [(last, low)] + [(L.HALF - d, low + (high - low) * share) for d, share in LIP_ROWS[::-1]]]
            parts.append(flat([(cap, (0, face, 0))], mat, "case"))
    return parts


# ---- The rails -------------------------------------------------------------------------------------------------------------------

STEPS = (-18.6, -15.5, -11.0, -6.0, 0.0, 6.0, 11.0, 15.5, 18.6)              # the lines along a rail, from its middle


def vent(way, k):
    """A louvre's outline."""
    x0, x1 = L.VENTS["left" if way < 0 else "right"]
    y, wide, x = L.VENTS["y"][k], L.VENTS["wide"], way * L.RAIL["x"]
    along = [x0] + [s for s in STEPS if x0 + 0.5 < s < x1 - 0.5] + [x1]
    return [(x + s, y - wide / 2) for s in along] + [(x + s, y + wide / 2) for s in reversed(along)]


def louvres(m, way, count):
    """The louvres at the back of a rail, count of them: their walls and floors."""
    parts = []
    place = lambda u, v, h=0.0: (u, v, L.rail(u, v) + h)  # noqa: E731
    for k in count:
        ring = vent(way, k)
        parts += well(ring, place, L.VENTS["deep"], m["case"], "case", None, tint=tint)
        n = len(ring) // 2
        rows = [[place(*q, -L.VENTS["deep"]) for q in ring[:n]], [place(*q, -L.VENTS["deep"]) for q in reversed(ring[n:])]]
        parts.append(tint(smoothed(wall("floor", rows, m["case"], (0, 0, 1)), 50.0), m["case"], "vent"))
    return parts


def along_rail(way, y0):
    """The lines a rail's sheet bends at: along it, and round inside its ends."""
    x, (a, b) = way * L.RAIL["x"], L.RAIL["y"]
    lines = [[(x + s, max(y0, a)), (x + s, b)] for s in STEPS] + [[(x - 21.0, y), (x + 21.0, y)] for y in (a, b) if y > y0]
    for r in STEPS[-4:]:
        lines += [arc(x, b, r, 0.0, 180.0, 14)] + ([arc(x, a, r, 180.0, 360.0, 14)] if y0 < a else [])
    return lines


def left_rail(m):
    """The left rail and the window of its power light."""
    mat = m["case"]
    holes = [vent(-1, k) for k in range(8)]
    lines = along_rail(-1, 13.0) + [[(-86.0, y), (-44.0, y)] for y in (58.0, 82.0, 101.7)]
    parts = [from_above(smoothed(sheet(stadium(-1, L.RAIL["half"]), holes, lines, L.rail, mat), 34.0), mat)] + louvres(m, -1, range(8))
    (x0, x1), (y0, y1) = L.LED["x"], L.LED["y"]
    xs = spread(x0, x1, 2.0)
    glass = wall("glass", [[(x, y, L.rail(x, y) + 2 * ON) for x in xs] for y in (y0, y1)], m["gloss"], (0, 0, 1))
    return parts + [tint(glass, m["gloss"], "glass"), hem([q for d in (1.2, -1.2) for q in (lambda line: line + line[:1])(stadium(-1, L.RAIL["half"] + d))], mat)]


def right_rail(m):
    """The right rail: its back; the level part round the switch, between two low walls; the strip in front of that; the switch's slot."""
    mat, x, half = m["case"], L.RAIL["x"], L.RAIL["half"]
    y0, y1, z = *L.FLAT["y"], L.FLAT["z"]
    count = range(3, 8)
    parts = [from_above(smoothed(sheet(stadium(1, half, y1), [vent(1, k) for k in count], along_rail(1, y1) + [[(44.0, 101.7), (86.0, 101.7)]], L.rail, mat), 34.0), mat)]
    parts += louvres(m, 1, count) + [hem([q for d in (1.2, -1.2) for q in stadium(1, half + d, L.PAUSE["y"] + 1.0)[1:] + [(x - half - d, L.PAUSE["y"] + 1.0)]], mat)]
    fine = [x - half + 0.1 * k for k in range(401)]
    level = [u for u in fine if L.rail(u, 50.0) > z]
    a, b = level[0], level[-1]
    (sx0, sx1), (sy0, sy1) = L.SWITCH["x"], L.SWITCH["y"]
    hole = rect(sx0, sx1, sy0, sy1)
    cut = lambda u, v: min(z, L.rail(u, v))  # noqa: E731
    bends = [[(u, y0), (u, y1)] for u in (a, b, *(x + s for s in STEPS if not a - 0.8 < x + s < b + 0.8))]
    parts.append(from_above(smoothed(sheet(rect(x - half, x + half, y0, y1), [hole], bends, cut, mat), 12.0), mat))
    parts += well(hole, lambda u, v, h=0.0: (u, v, z + h), L.SWITCH["deep"], mat, "case", "plate", tint=tint)
    strip_ = sheet(rect(x - half, x + half, L.PAUSE["y"], y0), [], [[(x + s, 30.0), (x + s, 40.0)] for s in STEPS], L.rail, mat)
    parts.append(from_above(smoothed(strip_, 34.0), mat))
    across = [a] + [x + s for s in STEPS if a + 0.6 < x + s < b - 0.6] + [b]
    for y, way in ((y1, -1), (y0, 1)):
        parts.append(tint(wall("step", [[(u, y, z) for u in across], [(u, y, max(z, L.rail(u, y))) for u in across]], mat, (0, way, 0)), mat, "case"))
        parts.append(tint(wall("hem", [[(x + s, v, cut(x + s, y) - 0.4) for s in STEPS] for v in (y - 1.0, y + 1.0)], mat, (0, 0, 1)), mat, "case"))
    end = [x + s for s in (-L.PAUSE["r"], -half, *STEPS, half, L.PAUSE["r"])]
    parts.append(tint(wall("step", [[(u, L.PAUSE["y"], L.rail(u, L.PAUSE["y"]) - 3.0) for u in end], [(u, L.PAUSE["y"], L.rail(u, L.PAUSE["y"])) for u in end]], mat, (0, -1, 0)), mat, "case"))
    ring = arc(x, L.PAUSE["y"], L.PAUSE["r"], 180.0, 360.0, 18)
    parts.append(tint(wall("gap", [[(u, v, L.deck(u, v)) for u, v in ring], [(u, v, L.deck(u, v) - 3.4) for u, v in ring]], mat, lambda p: Vector((x, L.PAUSE["y"], 0.0)) - Vector((p.x, p.y, 0.0))),
                      mat, "vent"))
    parts.append(tint(quads("gap", [([(u, v, L.deck(u, v) - 3.3) for u, v in ring], (0, 0, 1))], mat), mat, "vent"))
    return parts


def pause(m):
    """PAUSE, the front end of the right rail, its origin on the deck under its middle."""
    mat, p, x = m["case"], L.PAUSE, L.RAIL["x"]
    r, back = p["r"] - p["gap"], p["y"] - p["gap"]
    short = (r - p["gap"]) / r                              # its gap is the same in front as at its sides
    half = lambda k: [(u, back + (v - back) * short) for u, v in arc(x, back, r * k, 180.0, 360.0, 18)]  # noqa: E731
    outline = half(1.0)
    lines = [half(k) for k in (0.95, 0.8, 0.58, 0.32)] + [[(x + s, 10.0), (x + s, back)] for s in (-15.5, -8.0, 0.0, 8.0, 15.5)]
    high = lambda u, v: L.rail(u, L.RAIL["y"][0] + min(0.0, v - back) / short, r, 0.15)  # noqa: E731
    dome = printed(smoothed(sheet(outline, [], lines, high, mat), 34.0), mat, "pause", lambda co: (co.x - x, co.y - back))
    rim = tint(wall("rim", [[(u, v, high(u, v)) for u, v in outline], [(u, v, high(u, v) - 1.6) for u, v in outline]], mat, lambda q: Vector((q.x - x, q.y - back, 0.0))), mat, "vent")
    end = [x + r * k / 10 for k in range(-10, 11)]
    behind = tint(wall("behind", [[(u, back, high(u, back)) for u in end], [(u, back, high(u, back) - 2.0) for u in end]], mat, (0, 1, 0)), mat, "pause")
    part, at = join([dome, rim, behind], "pause"), Vector((x, back, L.arch(x)))
    part.data.transform(Matrix.Translation(-at))
    return part, at


def switch(m):
    """The power switch's ridge, off, its origin at its foot's middle. It fills its slot from front to back, so it slides across."""
    (x0, x1), (y0, y1), z = L.SWITCH["ridge"], L.SWITCH["y"], L.FLAT["z"] - L.SWITCH["deep"]
    w, d = (x1 - x0) / 2, (y1 - y0) / 2 - 0.35
    ridge = box("power", -w, w, -d, d, 0.02, L.SWITCH["top"] - z, m["gloss"])
    bevel(ridge, 0.4, segments=1)
    return tint(smoothed(ridge, 30.0), m["gloss"], "pink"), Vector(((x0 + x1) / 2, (y0 + y1) / 2, z))


# ---- The slot --------------------------------------------------------------------------------------------------------------------

def slot(m):
    """The slot's edge, and the dark box under the deck the flaps swing down into."""
    mat, s = m["case"], L.SLOT
    ring = slot_outline()
    place = lambda u, v, h=0.0: (u, v, L.deck(0.0, 54.0) + h)  # noqa: E731
    parts = well(ring, place, s["deep"], mat, "vent", None, tint=tint)
    big, z = rect(-s["x"] - 2.0, s["x"] + 2.0, s["y"][0] - 2.0, s["notch"][1] + 1.5), L.deck(0.0, 54.0) - s["deep"]
    centre = Vector((0.0, 54.0, 0.0))
    parts.append(tint(wall("shaft", [[(x, y, z) for x, y in big], [(x, y, z - s["shaft"]) for x, y in big]], mat, lambda p: centre - Vector((p.x, p.y, 0.0)), closed=True), mat, "dark"))
    parts.append(flat([([(x, y, z - s["shaft"]) for x, y in big], (0, 0, 1))], mat, "dark"))
    return parts


def flap(m, way):
    """One of the slot's flaps (way 1 the back one), its origin at its hinge, on the slot's edge."""
    mat, s = m["case"], L.SLOT
    (y0, y1), (nx, ny) = s["y"], s["notch"]
    edge = y0 if way < 0 else ny
    long = abs(s["split"] - edge) - 0.01
    near = 0.05 if way < 0 else ny - y1 + 0.05              # the back one is narrower by its hinge
    parts = [box("flap", 0.05 - s["x"], s["x"] - 0.05, *sorted((-way * long, -way * near)), -1.0, 0.0, mat)]
    if way > 0:
        parts.append(box("tab", 0.05 - nx, nx - 0.05, -near, -0.05, -1.0, 0.0, mat))
    parts = [tint(p, mat, "flap") for p in parts]
    if way < 0:                                             # the line between them: a dark gap would break up in the grid
        parts.append(flat([([(x, y, ON) for x, y in rect(0.05 - s["x"], s["x"] - 0.05, long - 0.8, long)], (0, 0, 1))], mat, "vent"))
    part = join(parts, "flap")
    return part, Vector((0.0, edge, L.deck(0.0, 54.0) - 0.15))


def cartridge(m):
    """The cartridge, its foot's middle at its origin: two halves, its label folded over its top."""
    mat, (w, t, h), (lw, low) = m["case"], L.CART["size"], L.CART["label"]
    halves = [box("half", -w / 2, w / 2, *sorted((way * 0.12, way * t / 2)), 0.0, h, mat) for way in (-1, 1)]
    for half in halves:
        bevel(half, 1.1, segments=2)
    core = box("core", 0.5 - w / 2, w / 2 - 0.5, -1.5, 1.5, 0.3, h - 0.5, mat)
    body = tint(smoothed(join(halves, "cartridge"), 35.0), mat, "cart")
    line = [(-t / 2 - ON, low), (-t / 2 - ON, h - 1.1), (-t / 2 + 0.28, h - 0.28), (-t / 2 + 1.1, h + ON), (t / 2 - 1.2, h + ON)]
    run = [0.0]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + math.dist(a, b))
    label = wall("label", [[(x, y, z) for x in (-lw / 2, lw / 2)] for y, z in line], m["gloss"], (0, -1, 1))
    up = {(round(y, 2), round(z, 2)): d for (y, z), d in zip(line, run)}
    printed(label, m["gloss"], "cart", lambda co: (co.x, up[(round(co.y, 2), round(co.z, 2))]))
    part = join([body, tint(core, mat, "vent"), smoothed(label, 50.0)], "cartridge")
    return part, Vector((0.0, L.CART["y"], L.deck(0.0, 54.0) + L.CART["out"] - h))


# ---- The faces, and what's under ---------------------------------------------------------------------------------------------------

def d_outline(x, z, w, h):
    """A D plug's opening, anticlockwise."""
    a, b, up = w / 2, w / 2 - 1.5, h / 2
    return [(x - b + 1.2, z - up), (x + b - 1.2, z - up), (x + b, z - up + 1.4), (x + a, z + up - 1.4), (x + a - 1.4, z + up), (x - a + 1.4, z + up), (x - a, z + up - 1.4), (x - b, z - up + 1.4)]


def faces(m):
    """The front face, its ports sunk in it, and the back face, printed."""
    mat, parts = m["case"], []
    high = [(x, L.between(L.LIP, x) + (1.0 if x > 112.0 else 0.4)) for x in (121.0, *ALONG, 0.0)]
    low = [(x, L.between(L.BELLY, x) + 1.8) for x in (121.0, *UNDER, 0.0)]
    outline = low[::-1] + high
    outline = [(-x, z) for x, z in low[:-1]] + outline + [(-x, z) for x, z in reversed(high[:-1])]
    g = L.GUN
    holes = [d_outline(x, L.STICKS["z"], *L.STICKS["size"]) for x in L.STICKS["x"]] + [d_outline(L.ANALOGUE["x"], L.ANALOGUE["z"], *L.ANALOGUE["size"]), rect(*g["x"], *g["z"])]
    place = lambda u, v, h=0.0: (u, -h, v)  # noqa: E731
    look = lambda co: (co.x, co.z)  # noqa: E731
    bends = [[(-121.0, L.SEAM), (121.0, L.SEAM)], [(-100.0, 26.0), (100.0, 26.0)]]
    parts.append(printed(sheet(outline, holes, bends, lambda u, v: 0.0, mat, lambda u, v, h: place(u, v)), mat, "front", look))
    for hole, deep in zip(holes, (1.6, 1.6, 0.8, 1.5)):
        parts += well(hole, place, deep, mat, "seam", None, tint=tint)
        floor = quads("port", [([place(*q, -deep) for q in hole], (0, -1, 0))], mat)
        parts.append(printed(floor, mat, "ports", look))
    j = L.JACK
    ring = tint(smoothed(lathe("jack", [(j["r"], 0.0), (j["r"], 1.5), (j["r"] - 0.5, 1.9), (1.8, 1.9), (1.7, 0.4), (0.0, 0.4)], mat, 20), 30.0), mat, "metal")
    hole = tint(lathe("jack_hole", [(1.72, 0.45), (0.0, 0.45)], mat, 20), mat, "dark")
    for part in (ring, hole):
        part.data.transform(Matrix.Translation((j["x"], 0.0, j["z"])) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
        parts.append(part)
    piece = sheet(outline, [], bends, lambda u, v: 0.0, mat, lambda u, v, h: (-u, L.FACE, v))
    parts.append(printed(piece, mat, "back", lambda co: (-co.x, co.z)))
    return parts


def belly(m):
    """The lower half: its sides under the seam, rounding into the underside, its own edge overhanging the back face, and the feet."""
    mat, c = m["case"], L.CORNER
    right = [(L.HALF, 80.0), (L.HALF, 40.0)] + arc(L.HALF - c, c, c, 0.0, -90.0, 4) + [(x, 0.0) for x in UNDER]
    behind = [(L.HALF, 120.0)] + arc(L.HALF - c, L.BACK - c, c, 0.0, 90.0, 4) + [(x, L.BACK) for x in UNDER]
    ring = right + [(0.0, 0.0)] + mirrored(right)[:-1] + [(-L.HALF, 80.0)] + [(-x, y) for x, y in behind] + [(0.0, L.BACK)] + behind[::-1]
    ring = [q for k, q in enumerate(ring) if q != ring[k - 1]][::-1]
    moved = lambda d: [tuple(q) for q in inset(ring, d)]  # noqa: E731
    low = lambda x: L.between(L.BELLY, abs(x))  # noqa: E731
    high = [L.SEAM - 0.15 if y < L.BACK - 0.01 or abs(x) > 119.0 else low(x) + (L.SEAM - low(x)) * 0.5 for x, y in ring]     # behind, down to the shelf under the face
    lines = [[(x, y, z) for (x, y), z in zip(line, high)] for line in (moved(4.0), ring)] + [[(x, y, min(low(x) + 1.8, z - 0.1)) for (x, y), z in zip(ring, high)]]
    lines += [[(x, y, low(x) + up) for x, y in moved(d)] for d, up in ((1.2, 0.45), (3.0, 0.0))]
    centre = Vector((0.0, 80.0, 30.0))
    sides = wall("belly", lines, mat, lambda p: Vector((p.x, p.y, p.z)) - centre, closed=True)
    bm = bmesh.new()                                        # the front face, a sheet of its own, stands here
    bm.from_mesh(sides.data)
    gone = [f for f in bm.faces if all(v.co.y < 4.01 and abs(v.co.x) < L.HALF - c + 0.01 for v in f.verts)
            and (all(v.co.y < 0.01 for v in f.verts) or f.calc_center_median().z > L.SEAM - 0.5)]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(sides.data)
    bm.free()
    sides = tint(smoothed(sides, 40.0), mat, "case")
    foot = moved(3.0)
    under = sheet(foot, [], [[(way * x, -5.0), (way * x, 170.0)] for x in (0.0, 80.0, 95.0, 108.0, 116.0) for way in ((-1, 1) if x else (1,))], lambda u, v: low(u), mat)
    under.data.flip_normals()
    parts = [sides, tint(smoothed(under, 30.0), mat, "case")]
    f = L.FEET
    for x in (-f["x"], f["x"]):
        for y in f["y"]:
            pad = tint(lathe("foot", [(f["r"], 0.0), (f["r"], 1.6), (0.0, 1.6)], mat, 16), mat, "dark")
            pad.data.transform(Matrix.Translation((x, y, 0.0)))
            parts += [pad, flat([([(x + u, y + v, 0.0) for u, v in arc(0.0, 0.0, f["r"], 0.0, 337.5, 15)], (0, 0, -1))], mat, "dark")]
    return parts


def badge(mat, x0, x1, y0, y1, height):
    """AMSTRAD's badge on a top: a thin sheet just off it."""
    piece = wall("badge", [[(x, y, height(x, y) + 2 * ON) for x in (x0, (x0 + x1) / 2, x1)] for y in (y0, y1)], mat, (0, 0, 1))
    (_, w, _, h) = L.VIEWS["badge"]
    return printed(piece, mat, "badge", lambda co: ((co.x - x0) / (x1 - x0) * w, (co.y - y0) / (y1 - y0) * h))


# ---- The controller, in its own frame ----------------------------------------------------------------------------------------------

PAD = Matrix.Translation((*L.seen(*L.PAD_AT), 0.0)) @ Matrix.Rotation(math.radians(L.PAD_TURN - L.YAW), 4, "Z") @ Matrix.Scale(L.PAD_SIZE, 4)


def pad_line(d):
    """The controller's outline, d in from its edge, anticlockwise: its front corners rounder than its back ones."""
    (hx, hy), (rf, rb) = L.PAD["half"], L.PAD["r"]
    f, b = max(1.0, rf - d), max(1.0, rb - d * 0.7)
    x, y = hx - d, hy - d
    return arc(f - x, f - y, f, 180.0, 270.0, 8) + arc(x - f, f - y, f, 270.0, 360.0, 8) + arc(x - b, y - b, b, 0.0, 90.0, 4) + arc(b - x, y - b, b, 90.0, 180.0, 4)


def controller(m):
    """The controller's two halves, its printed face with the D-pad's and the buttons' hollows, the hood and the badge."""
    mat, p, top = m["case"], L.PAD, L.PAD["top"]
    middle = Vector((0.0, 0.0, 8.0))
    side = lambda lines, tone: tint(smoothed(wall("pad", [[(x, y, z) for x, y in pad_line(d)] for d, z in lines], mat, lambda q: q - middle, closed=True), 35.0), mat, tone)  # noqa: E731
    parts = [side(L.PAD_LOWER, "pad"), side((L.PAD_LOWER[-1], (3.2, 8.2), (3.2, 8.9), L.PAD_UPPER[0]), "pad_seam"), side(L.PAD_UPPER, "pad"),
             flat([([(x, y, 0.0) for x, y in pad_line(L.PAD_LOWER[0][0])], (0, 0, -1))], mat, "pad")]
    ring = lambda at, r, n: arc(*at, r, 0.0, 360.0 * (n - 1) / n, n - 1)  # noqa: E731
    d, b, h = L.DPAD, L.BUTTONS, L.HOOD
    holes = [ring(d["at"], d["dish"], 32)] + [ring(at, b["ring"] - 0.7, 20) for at in b["at"]]
    edge = pad_line(L.PAD_UPPER[-1][0])
    place = lambda u, v, z=0.0: (u, v, top + z)  # noqa: E731
    face = printed(sheet(edge, holes, [], lambda u, v: 0.0, mat, place), mat, "pad", lambda co: (co.x, co.y))
    parts.append(face)
    for hole in holes:
        parts += well(hole, place, 4.6, mat, "dish", "dish", tint=tint)
    def ring_at(d):
        """The hood's outline, d in from its foot, its front corners a little round."""
        out, line = [], [Vector(q) for q in (inset(h["foot"], d) if d else h["foot"])]
        for k, q in enumerate(line):
            a, c = line[k - 1], line[(k + 1) % 5]
            soft = [q + (a - q).normalized() * 2.0, q + ((a - q).normalized() + (c - q).normalized()) * 0.45, q + (c - q).normalized() * 2.0]
            out += soft if k in (2, 4) else [q]
        return [tuple(q) for q in out]
    back = h["foot"][0][1]
    hood = [[(x, y, z if d or y < back - 0.01 else 12.5) for x, y in ring_at(d)] for d, z in h["rows"]]
    centre = Vector((0.0, 14.0, 10.0))
    parts.append(tint(smoothed(wall("hood", hood, mat, lambda q: q - centre, closed=True), 38.0), mat, "pad"))
    parts.append(flat([(hood[-1], (0, 0, 1))], mat, "pad"))
    b_ = L.PAD_BADGE
    parts.append(badge(m["gloss"], *b_["x"], *b_["y"], lambda x, y: top))
    return parts


def dpad(m):
    """The D-pad, its origin at the middle of its dish: a disc with the cross raised on it."""
    mat, d, floor = m["case"], L.DPAD, -2.3
    top = d["top"]
    disc = tint(smoothed(lathe("dpad", [(d["r"], floor), (d["r"], top - 1.3), (d["r"] - 0.6, top - 0.8), (0.0, top - 0.5)], mat, 32), 30.0), mat, "dpad")
    a, r = d["arm"], d["r"] - 0.5
    e = math.sqrt(r * r - a * a)
    quarter = [(a, -e)] + [(a, -a), (e, -a)]
    cross = []
    for turn in range(4):
        cross += [[(x, y), (-y, x), (-x, -y), (y, -x)][turn] for x, y in quarter]
    cross = cross[2:] + cross[:2]                           # from a corner that turns outwards
    rows = [[(x * k, y * k, z) for x, y in cross] for z, k in ((top - 0.9, 1.0), (top - 0.15, 1.0), (top, 0.985))]
    arms = tint(wall("cross", rows, mat, lambda q: Vector((q.x, q.y, 0.0)), closed=True), mat, "dpad")
    face = printed(quads("face", [(rows[-1], (0, 0, 1))], mat), mat, "dpad", lambda co: (co.x, co.y))
    return join([disc, arms, face], "dpad"), Vector((*d["at"], L.PAD["top"]))


def button(m):
    b = L.BUTTONS
    r, top = b["r"], b["top"]
    return tint(smoothed(lathe("button", [(r, -2.3), (r, top - 0.8), (r - 0.25, top - 0.25), (r - 0.9, top), (r * 0.5, top + 0.1), (0.0, top + 0.12)], m["gloss"], 24), 50.0), m["gloss"], "red")


def lead(m):
    """The controller's cord: its relief, the wire on the table, its plug in the left port."""
    mat, cord = m["case"], lambda o: tint(o, m["case"], "cord")
    ribs = [(0.6, 4.9)] + [step for k in range(4) for step in ((2.1, 4.7 - 0.28 * k), (1.7, 3.7 - 0.22 * k))] + [(1.8, 3.5), (0.0, 2.4)]
    relief, end = plugs.ribbed("relief", 0.0, ribs, None)
    x, y, z = L.PAD_CORD
    parts, pad_end, pad_out = plugs.place([(cord, relief)], end, mat, PAD @ Vector((x, y - 0.6, z)), PAD.to_3x3() @ Vector((0.0, 1.0, 0.0)))
    r = plugs.rect
    body = plugs.along("plug", [(-1.4, r(16.6, 8.0, 1.6)), (0.6, r(16.6, 8.0, 1.6)), (0.6, r(23.6, 12.2, 2.0)), (1.2, r(24.6, 13.2, 2.4)), (25.0, r(24.6, 13.2, 2.4)), (33.0, r(13.0, 11.0, 3.0)),
                                (36.0, r(11.0, 10.0, 3.4))], None)
    ribs = [(1.4, 4.9)] + [step for k in range(4) for step in ((1.9, 4.6 - 0.3 * k), (1.3, 3.7 - 0.24 * k))] + [(1.2, 3.0), (0.0, 2.4)]
    relief, end = plugs.ribbed("relief", 35.0, ribs, None)
    plug, plug_end, out = plugs.place([(cord, body), (cord, relief)], end, mat, (L.STICKS["x"][0], 0.0, L.STICKS["z"]), (0.0, -1.0, 0.0))
    path = [plug_end, plug_end + out * 5.0 + Vector((0.0, 0.0, -2.5)), *[Vector((*L.seen(a, b), c)) for a, b, c in L.CABLE], pad_end + pad_out * 7.0 + Vector((0.0, 0.0, -1.5)), pad_end]
    wire = tube("cord", curve(path, 7), L.CABLE_R, mat, 9)
    return [smoothed(p, 40.0) for p in parts + plug] + [cord(smoothed(wire, 60.0))]


# ---- The light in it -------------------------------------------------------------------------------------------------------------

GLOW = {"pink", "red", "plate", "metal", "glass", "dark"}  # the tones light is baked into only in part
# The most shade there is, and the least light, where a dark line would break up in the grid.
LEAST = dict(floor=(0.88, 0.0), well=(0.8, 0.55), pad=(0.72, 0.0), gap=(0.9, 0.62), flap=(0.8, 0.5), dpad=(0.85, 0.55), pause=(0.9, 0.8), under=(0.85, 0.5), lip=(0.0, 0.5), belly=(0.85, 0.55))


def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (gx4000_layout.lit) over its shade: all of it into the plastic, less into the prints on badges and labels."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        shaded, dimmest = LEAST.get(obj.name.split(".")[0], (0.0, 0.0))
        for p in mesh.polygons:
            part = obj.name == "cartridge" or tone_at(mesh, p) in GLOW
            for i in p.loop_indices:
                v = max(dimmest, L.lit(normals[i]))
                v = max(shaded, layer.data[i].color[0]) * (0.7 + 0.3 * v if part else v)
                layer.data[i].color = (*(v * k for k in L.cast(normals[i], obj.name.startswith("port"))), 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

RISE = 62.0          # how far over its seat the cartridge appears


def tap(f, f0, hold=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def height(f):
    """How far over its seat the cartridge is: it drops in, stays while the game is played, and rises out."""
    return RISE * (1 - ease_in(phase(f, 18, 30))) if f < 30 else RISE * ease_out(phase(f, 206, 220))


def cartridge_at(f):
    if f < 8 or f >= 228:
        return Pose(scale=HIDDEN)
    return Pose(z=height(f), scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 8, 16)) if f < 16 else max(HIDDEN, 1 - ease_in(phase(f, 218, 228))))


def opened(f):
    """The flaps' angle: just ahead of the cartridge's foot, out of its way."""
    deep = L.CART["size"][2] - L.CART["out"] - height(f)    # how far its foot is under the deck
    return min(90.0, math.degrees(math.atan2(max(0.0, deep + 9.0), 0.7))) if 8 <= f < 228 else 0.0


def timeline(f):
    t, angle = phase(f, 52, 190), opened(f)
    k = 7.0 * math.sin(math.pi * t) * (1.0 - tap(f, 116, 18))                     # still while the game is paused
    way = Vector((math.sin(2 * math.pi * 3.0 * t), math.cos(2 * math.pi * 4.0 * t), 0.0)) * k
    on = smooth(phase(f, 38, 43)) * (1 - smooth(phase(f, 196, 201)))
    return {"cartridge": cartridge_at(f), "flap_front": Pose(pitch=-angle), "flap_back": Pose(pitch=angle), "power": Pose(x=L.SWITCH["travel"] * on),
            "pause": Pose(z=-1.3 * max(tap(f, 110), tap(f, 138))), "dpad": Pose(pitch=way.x, roll=way.y),
            "button_1": Pose(z=-2.0 * max(tap(f, f0) for f0 in (62, 78, 94, 152, 168, 184))), "button_2": Pose(z=-2.0 * max(tap(f, f0) for f0 in (70, 86, 160, 176)))}


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "gx4000_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    runs = edges()
    everything = [deck(m, runs)] + lip(m, runs[0]) + lip(m, runs[1]) + ends(m, runs) + left_rail(m) + right_rail(m) + slot(m) + faces(m) + belly(m)
    everything.append(badge(m["gloss"], *L.BADGE["x"], *L.BADGE["y"], L.deck))
    still = controller(m)
    for part in still:
        part.data.transform(PAD)
    everything += still + lead(m)

    parts = {"cartridge": cartridge(m), "flap_front": flap(m, -1), "flap_back": flap(m, 1), "power": switch(m), "pause": pause(m)}
    moving = [("dpad", *dpad(m))] + [(f"button_{k + 1}", button(m), Vector((*at, L.PAD["top"]))) for k, at in enumerate(L.BUTTONS["at"])]
    for name, part, at in moving:
        part.data.transform(PAD.to_3x3().to_4x4())
        parts[name] = (part, PAD @ at)
    for part, where in parts.values():
        part.location = where
    resting = [spec[0] for name, spec in parts.items() if name != "cartridge"]
    blockers = [part for part in everything + resting if not part.name.startswith("badge")]        # it lies on the top: it would shade it
    shade(everything + resting, blockers, reach=24.0, strength=0.62, rays=56, ground=0.0)
    shade([parts["cartridge"][0]], [], strength=0.0)
    lit(everything + resting + [parts["cartridge"][0]])
    finish("gx4000", join(everything, "gx4000"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "GX4000", shaded=True)


if __name__ == "__main__":
    main()
