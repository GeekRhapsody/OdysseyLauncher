"""The console theme's Atari 2600 system model (godot/themes/console/models/systems/atari2600.glb): the four-switch woody and
its CX40 joystick, plugged in.

Built in Blender from the real one's measurements (atari_2600_layout.py: five photographs solved together). The tray, its sides
flaring out over a raised foot, holds the ribbed deck, level with its rim, and the wood, folded over its top edge; the housing
behind them is a solid given by its faces' planes (wii.Block), hipped at its ends, its slope cut open for the switch panel, a
shallow metal tray standing proud, the orange line its rim. In the panel are the switches in their dished wells and the
cartridge slot, the connector down in it; in the housing's back the two controller ports, the difficulty and channel switches
and the power jack. The joystick is cx40.py's, its cord going round to the left port.

It's black on a dark grid and stays black: the light a studio's lamps would leave on it, as the card is turned, is baked into its
vertex colours (mega_drive.lit()), with the shade in its hollows. It has no light of its own, as the real one hasn't.

A node tree (card.finish()): the root holding the set; the set holding the cartridge, the four switches' levers but TV TYPE's,
which never moves, and the joystick's stick, its boot's middle ring and its button. The cartridge waits shrunk to nothing, so at
rest the card is the console switched off.

The `focused` clip (8 s, looping): the cartridge (Odyssey, a made-up game) shows its picture label, turns over and drops into the
slot, the label to the back and its end label to the player, as the real ones go; POWER goes on, GAME SELECT and GAME RESET are
pushed down and spring back; the stick waggles and the button fires; then POWER goes off and the cartridge rises out and goes.

Three materials (satin, matte, wood) and two 1024x1024 textures, within the system model budget. Run from the repo root:

    python tools/console-models/atari_2600_print.py artifacts/a2600
    blender -b --factory-startup --python tools/console-models/atari_2600.py -- artifacts/a2600 godot/themes/console/models/systems/atari2600.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atari_2600_layout as L  # noqa: E402
import cx40  # noqa: E402
import cx40_layout as S  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive import everywhere, lit  # noqa: E402
from mega_drive_cartridge import box, join  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402
from wii import Block  # noqa: E402

ROUGHNESS = dict(satin=0.55, matte=0.9, wood=0.6)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
FOIL = Atlas(L.ATLAS, L.WOOD_REGIONS)
ON = 0.06                                    # how far what lies on a face stands out of it


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def spread(a, b, step):
    """From a to b in even steps of about step."""
    n = max(1, round(abs(b - a) / step))
    return [a + (b - a) * k / n for k in range(n + 1)]


def wall(name, lines, mat, out):
    """A surface through lines of points, turned so that it faces out (a direction, or a function of a place giving one)."""
    way = out if callable(out) else (lambda p: Vector(out))
    obj = strip(name, lines, mat)
    if sum(p.normal.dot(way(p.center)) * p.area for p in obj.data.polygons) < 0:
        bpy.data.objects.remove(obj)
        obj = strip(name, [line[::-1] for line in lines], mat)
    return obj


def flat(name, outline, holes, mat, place, step=14.0, marks=()):
    """A flat sheet over a plan, holes cut in it; place(u, v, h) stands it; marks: outlines whose sides it has edges along."""
    sheet = CutSheet()
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    sheet.cut([(outline, True)] + [(h, True) for h in holes] + [(m, True) for m in marks], lambda u, v: 0.0)
    sheet.fill(keep, lambda u, v: 0.0, step, clear=0.45)
    return sheet.build(name, keep, mat, place)


# ---- The tray ---------------------------------------------------------------------------------------------------------------

def back_y(z):
    """The tray's back at a height."""
    (rim, foot), (_, top), (_, low) = L.TRAY["back"], L.TRAY["section"][0], L.TRAY["section"][-1]
    return foot + (rim - foot) * (z - low) / (top - low)


def tray(m):
    """The tray: its outside, its front round the wood, its rim, the gap inside it, and the foot it stands on."""
    t, w = L.TRAY, L.WOOD
    half = t["section"]
    section = half + [(-x, z) for x, z in reversed(half)]
    top, low, lip, soft = half[0][1], half[-1][1], t["lip"], 0.7
    away = lambda p: Vector((p.x, 0.0, p.z - 60.0))  # noqa: E731
    ring = [section[0]] + [(x - math.copysign(soft, x) * 0.8, z + (soft if z < 40 else 0.0)) for x, z in section[1:-1]] + [section[-1]]
    outside = [[(a, 0.0, b) for a, b in ring]] + [[(x, min(y, back_y(z)), z) for x, z in section] for y in [soft] + spread(40.0, 200.0, 40.0) + [999.0]]
    parts = [tint(smoothed(wall("tray", outside, m["satin"], away)), m["satin"], "body")]
    back = [[(x * k / 12, back_y(z), z) for k in range(-12, 13)] for x, z in reversed(half)]
    parts.append(tint(wall("tray", back, m["satin"], (0, 1, 0)), m["satin"], "body"))
    foot, up = L.wood_half(w["foot"][1]) + 0.7, L.wood_half(top) + 0.3
    front = [(x, z) for x, z in ring] + [(-up, top), (-foot, lip), (foot, lip), (up, top)]
    parts.append(tint(flat("front", front[::-1], [], m["satin"], lambda u, v, h: (u, 0.0, v)), m["satin"], "body"))
    parts.append(tint(quads("lip", [([(-foot, 0.0, lip), (foot, 0.0, lip), (foot, 3.0, lip), (-foot, 3.0, lip)], (0, 0, 1))], m["satin"]), m["satin"], "body"))
    sx, sy = t["stub"]
    edge, inner, end = half[0][0], half[0][0] - t["rim"], t["back"][0]
    plan = [(edge, 0.0), (edge, end), (-edge, end), (-edge, 0.0), (-sx, 0.0), (-sx, sy), (-inner, sy), (-inner, end - t["wall"]), (inner, end - t["wall"]),
            (inner, sy), (sx, sy), (sx, 0.0)]
    parts.append(tint(flat("rim", plan, [], m["satin"], lambda u, v, h: (u, v, top)), m["satin"], "body"))
    deep, far, sides = t["floor"], end - t["wall"], []
    for s in (-1, 1):
        slant = foot + (sx - foot) * (deep - lip) / (top - lip)
        sides += [([(s * inner, sy, deep), (s * inner, far, deep), (s * inner, far, top), (s * inner, sy, top)], (-s, 0, 0)),
                  ([(s * slant, sy, deep), (s * inner, sy, deep), (s * inner, sy, top), (s * sx, sy, top)], (0, 1, 0)),
                  ([(s * foot, 0.0, lip), (s * foot, sy, lip), (s * sx, sy, top), (s * sx, 0.0, top)], (-s, 0, 0))]
    sides.append(([(-inner, far, deep), (inner, far, deep), (inner, far, top), (-inner, far, top)], (0, -1, 0)))
    parts.append(tint(quads("inside", sides, m["satin"]), m["satin"], "body"))
    (y0, z0), (y1, z1) = w["foot"], w["top"]
    gaps = [([(s * x, a, deep), (s * inner, a, deep), (s * inner, b, deep), (s * x, b, deep)], (0, 0, 1)) for s in (-1, 1)
            for x, a, b in ((160.8, 0.2, y1), (158.0, y1, far + 1.0))]
    gaps += [([(s * (foot + 0.5), y0 + 0.3, z0 - 0.4), (s * (up + 0.5), y1 + 0.3, top), (s * (up - 2.0), y1 + 0.3, top), (s * (foot - 2.0), y0 + 0.3, z0 - 0.4)], (0, way, 0))
             for s in (-1, 1) for way in (-1, 1)]          # behind the lines between the wood and the tray, seen from in front and behind
    parts.append(tint(quads("gap", gaps, m["matte"]), m["matte"], "deep"))
    return parts + underneath(m)


def underneath(m):
    """The raised foot, its four pads, and the notch the television lead comes out of."""
    ((x1, y1, y2), z1), ((x0, y0, y3), z0), pad = L.FOOT["top"], L.FOOT["low"], L.FOOT["pad"]
    upper, lower = rect(-x1, x1, y1, y2), rect(-x0, x0, y0, y3)
    ways = ((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))
    faces = [([(*lower[k], z0), (*lower[(k + 1) % 4], z0), (*upper[(k + 1) % 4], z1), (*upper[k], z1)], ways[k]) for k in range(4)]
    faces.append(([(*p, z0) for p in lower], (0, 0, -1)))
    parts = [tint(quads("foot", faces, m["satin"]), m["satin"], "body")]
    parts += [tint(box("pad", *sorted((s * x0, s * (x0 - pad))), a, a + pad, 0.0, z0 + 0.1, m["satin"]), m["satin"], "body") for s in (-1, 1) for a in (y0, y3 - pad)]
    (a, b), high = L.NOTCH
    base = L.TRAY["section"][-1][1]
    hole = [(x, back_y(z) + ON, z) for x, z in ((a, base + 0.4), (b, base + 0.4), (b, base + high - 1.5), (b - 1.6, base + high), (a + 1.6, base + high), (a, base + high - 1.5))]
    return parts + [tint(quads("notch", [(hole, (0, 1, 0))], m["matte"]), m["matte"], "deep")]


# ---- The wood and the deck ------------------------------------------------------------------------------------------------------

def wood(m):
    """The wood-grain foil on its bar: up its front, over its edge and back; the Fuji and ATARI on a piece of their own."""
    path = L.wood_path()

    def place(x, t, h=0.0):
        for (t0, y0, z0), (t1, y1, z1) in zip(path, path[1:]):
            if t <= t1 + 1e-6:
                k = (t - t0) / (t1 - t0)
                return x, y0 + (y1 - y0) * k, z0 + (z1 - z0) * k
        return x, path[-1][1], path[-1][2]
    ends = [(L.wood_half(z), t) for t, _, z in path]
    outline = ends + [(-x, t) for x, t in reversed(ends)]
    x0, x1, t0, t1 = L.VIEWS["atari"]
    print_ = rect(x0, x1, t0, t1)
    sheet = CutSheet()
    keep = lambda x, t: inside(outline, x, t)  # noqa: E731
    sheet.cut([(outline, True), (print_, True)] + [([(-x, t), (x, t)], False) for x, t in ends[1:-1]], lambda x, t: t)
    sheet.fill(keep, lambda x, t: t, 13.0, clear=0.4)
    front = smoothed(sheet.build("wood", keep, m["wood"], lambda x, y, t: place(x, y)))
    long, back = path[-1][0], {}
    for v in front.data.vertices:                          # how far along the foil each corner is, from its place
        co = v.co
        flat_top = co.z > path[-1][2] - 1e-4
        back[v.index] = path[-2][0] + co.y - path[-2][1] if flat_top else min(path, key=lambda p: abs(p[2] - co.z))[0] if co.z > path[1][2] + 1e-4 else \
            (co.z - path[0][2]) / (path[1][2] - path[0][2]) * path[1][0]
    along = {tuple(round(c, 4) for c in front.data.vertices[i].co): t for i, t in back.items()}
    where = lambda co: along[tuple(round(c, 4) for c in co)]  # noqa: E731
    foil, name = FOIL.uv("wood", 2 * L.WOOD_VIEW, long), ATLAS.uv("atari", x1 - x0, t1 - t0)
    paint(front, m["wood"], lambda co: foil(co.x + L.WOOD_VIEW, long - where(co)), everywhere)
    paint(front, m["satin"], lambda co: name(co.x - x0, t1 - where(co)), lambda c, n, kind: x0 < c.x < x1 and t0 < (c.z - path[0][2]) * 1.004 < t1 and c.z < path[1][2])
    (_, y1, top), low, wide = path[-1], L.RIB["section"][0][1], L.WOOD["half"][0]
    sides = [([(s * L.wood_half(z), y, z) for _, y, z in path] + [(s * wide, y1, low), (s * L.wood_half(31.6), y1, 31.6)], (s, 0, 0)) for s in (-1, 1)]
    sides.append(([(-wide, y1, low), (wide, y1, low), (wide, y1, top), (-wide, y1, top)], (0, 1, 0)))
    return [front], [tint(quads("wood_end", sides, m["satin"]), m["satin"], "wood_end")]


def deck(m):
    """The twelve ribs and the grooves between them, one long corrugated sheet, and its ends."""
    r = L.RIB
    reach = lambda z: r["half"] + r["flare"] * (59.6 - z)  # noqa: E731
    lines, ends = [[(L.WOOD["back"], r["section"][0][1])]], []
    for k in range(r["count"]):
        y0, sink = r["first"] + r["pitch"] * k, -r["sink"] * k
        lines.append([(y0 + y, z + sink) for y, z in r["section"]])
    lines.append([(L.HOUSING["front"][0], r["section"][0][1] - 1.0)])
    profile = [p for line in lines for p in line]
    across = [-1.0, -0.94, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 0.94, 1.0]
    top = wall("deck", [[(k * reach(z), y, z) for k in across] for y, z in profile], m["satin"], (0, 0, 1))
    deep = L.TRAY["floor"]
    for s in (-1, 1):
        for (y0, z0), (y1, z1) in zip(profile, profile[1:]):
            if y1 - y0 > 0.05:
                ends.append(([(s * reach(deep), y0, deep), (s * reach(deep), y1, deep), (s * reach(z1), y1, z1), (s * reach(z0), y0, z0)], (s, 0, 0)))
    return [tint(smoothed(top, 40.0), m["satin"], "body"), tint(quads("deck_end", ends, m["satin"]), m["satin"], "body")]


# ---- The housing --------------------------------------------------------------------------------------------------------------------

def housing():
    """The housing as a solid, and the slope's frame: at(x, s, h) a place on it."""
    h = L.HOUSING
    (y0, z0), (y1, z1), (y2, z2), (y3, z3) = h["front"], h["top"], h["back"], h["foot"]
    planes = dict(front=((0, z0 - z1, y1 - y0), (0, y0, z0)), top=((0, 0, 1), (0, y1, z1)), back=((0, z2 - z3, y3 - y2), (0, y3, z3)),
                  left=((-1, 0, h["hip"]), (-h["half"], 0, z1)), right=((1, 0, h["hip"]), (h["half"], 0, z1)), low=((0, 0, -1), (0, 0, z3 - 0.7)))
    body = Block(planes, h["round"])
    zero = body.uv("front", Vector((0.0, y0, z0)))[1]
    return body, lambda x, s, out=0.0: body.at("front", x, s + zero, out)


def corners(low, high, r, inset=0.0, n=4):
    """The switch panel's outline, anticlockwise: low and high, its corners' (x, s), its sides slanting between them; inset."""
    (x0, s0), (x1, s1) = low, high
    lean = (x0 - x1) / (s1 - s0)
    side = lambda s: x0 - lean * (s - s0) - inset * math.hypot(1.0, lean)  # noqa: E731
    a, b, r = s0 + inset, s1 - inset, max(0.3, r - inset)
    square, out = [(side(a), a), (side(b), b), (-side(b), b), (-side(a), a)], []
    for k, c in enumerate(square):
        p, q, c = Vector(square[k - 1]), Vector(square[(k + 1) % 4]), Vector(c)
        d, e = c + (p - c).normalized() * r, c + (q - c).normalized() * r
        out += [tuple(d * (1 - t) ** 2 + c * 2 * t * (1 - t) + e * t * t) for t in [i / n for i in range(n + 1)]]
    return out


def slot_outline(inset=0.0):
    w, h = (v - 2 * inset for v in L.SLOT["size"])
    return rounded(*L.SLOT["at"], w, h, max(0.5, L.SLOT["r"] - inset), 5)


def pill(x, s, w, h, n=7):
    return rounded(x, s, w, h, w / 2 - 0.01, n)


def rings(name, outlines, at, mat):
    """A wall through closed outlines on the slope, each (outline, how far out of it), outside first, going in."""
    return strip(name, [[at(x, s, h) for x, s in reversed(line)] for line, h in reversed(outlines)], mat, closed=True)


def panel(m, at):
    """The switch panel: its metal rim, orange along its edge, its printed floor, the cartridge slot's lip and the switches' wells."""
    p, sl, sw = L.PANEL, L.SLOT, L.SWITCH
    line = lambda inset: corners(p["low"], p["high"], p["r"], inset)  # noqa: E731
    out, rim, floor = p["out"], p["rim"], p["floor"]
    outer = rings("rim", [(line(-0.15), -0.4), (line(0.0), out - 0.25)], at, m["satin"])
    tint(outer, m["satin"], "gloss")
    paint(outer, m["satin"], ATLAS.swatch("alu"), lambda c, n, kind: n.y > 0.75)       # its back isn't painted
    parts = [outer, tint(rings("line", [(line(0.0), out - 0.25), (line(0.2), out), (line(rim), out), (line(rim + 0.2), out - 0.3)], at, m["satin"]), m["satin"], "orange"),
             tint(rings("rim", [(line(rim + 0.2), out - 0.3), (line(rim + 0.35), floor)], at, m["satin"]), m["satin"], "gloss")]
    wells = {name: pill(x, sw["s"], *sw["size"]) for name, x in L.SWITCHES.items()}
    views = {name: L.VIEWS[name] for name in ("vcs", "left", "right")}
    prints = {name: rect(x0, x1, y0 + L.LETTERS, y1 + L.LETTERS) for name, (x0, x1, y0, y1) in views.items()}
    ground = flat("floor", line(rim + 0.35), [slot_outline()] + list(wells.values()), m["satin"], lambda u, v, h: at(u, v, floor), marks=list(prints.values()))
    tint(ground, m["satin"], "floor")
    origin, up = at(0.0, 0.0), (at(0.0, 1.0) - at(0.0, 0.0))
    s_of = lambda co: (Vector(co) - origin).dot(up)  # noqa: E731
    for name, (x0, x1, y0, y1) in views.items():
        uv, low = ATLAS.uv(name, x1 - x0, y1 - y0), y0 + L.LETTERS
        paint(ground, m["satin"], lambda co, uv=uv, x0=x0, y1=y1: uv(co.x - x0, y1 + L.LETTERS - s_of(co)),
              lambda c, n, kind, x0=x0, x1=x1, low=low, high=y1 + L.LETTERS: x0 < c.x < x1 and low < s_of(c) < high)
    parts.append(ground)
    lip, high, deep = sl["lip"], sl["up"], sl["deep"]
    parts.append(tint(smoothed(rings("slot", [(slot_outline(), floor), (slot_outline(0.45), high), (slot_outline(lip - 0.4), high), (slot_outline(lip), high - 0.4)], at, m["satin"]), 50.0),
                      m["satin"], "gloss"))
    parts.append(tint(rings("slot", [(slot_outline(lip), high - 0.4), (slot_outline(lip + 0.3), -6.0)], at, m["satin"]), m["satin"], "gloss"))
    parts.append(tint(rings("slot", [(slot_outline(lip + 0.3), -6.0), (slot_outline(0.4), -6.0), (slot_outline(0.4), -deep)], at, m["matte"]), m["matte"], "deep"))
    parts.append(tint(flat("slot", slot_outline(0.4), [], m["matte"], lambda u, v, h: at(u, v, -deep), step=40.0), m["matte"], "deep"))
    (dw, dh, dd), (w, h), lip, high = sw["dish"], sw["size"], sw["lip"], sw["up"]
    for x in L.SWITCHES.values():
        shape = lambda inset, x=x: pill(x, sw["s"], w - 2 * inset, h - 2 * inset)  # noqa: E731
        bottom = pill(x, sw["s"], 2 * dw, 2 * dh)
        parts.append(tint(smoothed(rings("well", [(shape(0.0), floor), (shape(0.35), high), (shape(lip), high), (shape(lip + 0.35), high - 0.5)], at, m["satin"]), 50.0), m["satin"], "gloss"))
        parts.append(tint(smoothed(rings("well", [(shape(lip + 0.35), high - 0.5), (shape(lip + 0.7), -1.2), (bottom, -dd)], at, m["satin"]), 60.0), m["satin"], "gloss"))
        parts.append(tint(flat("well", bottom, [], m["matte"], lambda u, v, h: at(u, v, -dd), step=40.0), m["matte"], "deep"))
    return parts + connector(m, at)


def connector(m, at):
    """The connector's block down in the slot: its slit, its two catches and the holes beside them."""
    b = L.BLOCK
    x, (s0, s1), top = b["x"], b["s"], b["top"]
    middle, wide, high = (s0 + s1) / 2, 2 * x, s1 - s0
    shape = lambda inset: rounded(0.0, middle, wide - 2 * inset, high - 2 * inset, 1.6 - inset, 3)  # noqa: E731
    parts = [tint(smoothed(rings("block", [(shape(0.0), -L.SLOT["deep"]), (shape(0.0), top - 0.9), (shape(0.3), top - 0.25), (shape(0.9), top)], at, m["satin"]), 50.0), m["satin"], "gloss"),
             tint(flat("block", shape(0.9), [], m["satin"], lambda u, v, h: at(u, v, top), step=20.0), m["satin"], "gloss")]
    half, s, thick = b["slit"]
    out = tuple(at(0.0, 0.0, 1.0) - at(0.0, 0.0))
    marks = [rect(-half, half, s - thick / 2, s + thick / 2)] + [rect(*sorted((k * 29.2, k * 34.4)), s - 2.0, s + 1.0) for k in (-1, 1)]
    parts.append(tint(quads("slit", [([at(u, v, top + ON) for u, v in mark], out) for mark in marks], m["matte"]), m["matte"], "deep"))
    for k in (-1, 1):
        a, c = sorted((k * 20.6, k * 28.4))
        foot, head = rect(a, c, s - 2.4, s + 1.4), rect(a + 1.2, c - 1.2, s - 0.6, s + 1.0)
        parts.append(tint(solid("catch", [[at(u, v, top - 0.1) for u, v in foot], [at(u, v, top + 1.3) for u, v in head]], m["satin"]), m["satin"], "gloss"))
    return parts


def lever(name, m, at, lean):
    """A switch's lever leaning up the slope by lean degrees, and the place it turns about."""
    (s, h), (r, long) = L.SWITCH["pivot"], L.SWITCH["lever"]
    obj = lathe(name, [(r * 0.94, 10.6), (r * 0.94, 14.0), (r, long - 0.5), (r - 0.35, long - 0.1), (r - 0.9, long), (0.0, long)], m["satin"], 16)
    obj.data.transform(Matrix.Rotation(L.SLOPE - math.radians(lean), 4, "X"))
    return tint(smoothed(obj, 40.0), m["satin"], "steel"), at(L.SWITCHES[name], s, h)


def shell(m, body, at):
    """The housing's faces and rounded edges, the slope and the back cut open for what is in them."""
    p, back = L.PANEL, L.BACK
    hole = corners(p["low"], p["high"], p["r"], 0.4)
    v0 = body.uv("front", at(0.0, 0.0))[1]
    faces = [body.sheet("front", m["satin"], holes=[[(x, s + v0) for x, s in hole]], step=16.0)]
    faces += [body.sheet(name, m["satin"], step=16.0) for name in ("left", "right")]
    wells = {**{k: back[k] for k in ("channel", "right", "left", "jack")}, "hard": back["difficulty"][0], "easy": back["difficulty"][1]}
    shapes = {name: rear_outline(name, body, *spans) for name, spans in wells.items()}
    faces.append(body.sheet("back", m["satin"], holes=list(shapes.values()), step=16.0))
    x0, x1, s0, s1 = L.VIEWS["legends"]
    top_y = L.HOUSING["top"][0]
    lid = rect(x0, x1, top_y + s0, top_y + s1)
    frame = lambda points: [body.uv("top", Vector((x, y, L.HEIGHT))) for x, y in points]  # noqa: E731
    top = body.sheet("top", m["satin"], step=16.0, marks=[frame(lid + lid[:1])])
    faces.append(top)
    faces += body.edges(m["satin"], skip=(("front", "low"), ("back", "low"), ("left", "low"), ("right", "low")))
    faces.append(skirt(m))
    for obj in faces:
        tint(obj, m["satin"], "body")
    return faces, top, rear(m, body, shapes)


def skirt(m):
    """The housing's foot, going on down inside the tray, and lapping up behind the lower edges of its faces."""
    h, deep, lap, behind = L.HOUSING, L.TRAY["floor"], 2.4, 0.05
    (y0, z0), (y1, z1), (y2, z2), (y3, z3) = h["front"], h["top"], h["back"], h["foot"]
    low = z0 - 0.7
    plan = lambda z: rect(*(k * (h["half"] + h["hip"] * (z1 - z) - behind) for k in (-1, 1)),  # noqa: E731
                                     y0 + (y1 - y0) * (z - z0) / (z1 - z0) + behind, y3 + (y2 - y3) * (z - z3) / (z2 - z3) - behind)
    levels = [([(x, min(y, L.TRAY["back"][0] - 1.0)) for x, y in plan(low)], deep), (plan(low), low), (plan(low + lap), low + lap)]
    ways = ((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))
    faces = [([(*a[k], za), (*a[(k + 1) % 4], za), (*b[(k + 1) % 4], zb), (*b[k], zb)], ways[k])
             for (a, za), (b, zb) in zip(levels, levels[1:]) for k in range(4) if not (k == 2 and za == deep)]
    return quads("skirt", faces, m["satin"])


def engrave(top, m):
    """The ports' names on the housing's top, once its light is in it: their print is its own colour."""
    x0, x1, s0, s1 = L.VIEWS["legends"]
    y0, uv = L.HOUSING["top"][0], ATLAS.uv("legends", x1 - x0, s1 - s0)
    paint(top, m["satin"], lambda co: uv(co.x - x0, y0 + s1 - co.y), lambda c, n, kind: x0 < c.x < x1 and y0 + s0 < c.y < y0 + s1 and c.z > L.HEIGHT - 0.01)


def on_back(x, up, out=0.0):
    """A place on the housing's back: x, up its slope from the tray's rim, out of it."""
    (y1, z1), (y0, z0) = L.HOUSING["back"], L.HOUSING["foot"]
    way = Vector((0.0, y1 - y0, z1 - z0)).normalized()
    return Vector((x, y0, z0)) + way * up + Vector((0.0, way.z, -way.y)) * out


def rear_outline(name, body, xs, ups):
    """An opening in the back, in its face's own (u, v), anticlockwise."""
    (x0, x1), (b0, b1) = xs, ups
    r = 3.0 if name in ("left", "right") else 0.7
    return [body.uv("back", on_back(-u, v)) for u, v in rounded(-(x0 + x1) / 2, (b0 + b1) / 2, x1 - x0, b1 - b0, r, 3)]


def rear(m, body, shapes):
    """What is in the back's openings: the ports' D plugs and their pins, the switches' knobs and the power jack."""
    parts, b = [], L.BACK
    for name, shape in shapes.items():
        deep = 5.0 if name in ("left", "right") else 4.0
        place = lambda u, v, h: body.at("back", u, v, h)  # noqa: E731
        parts.append(tint(strip("hole", [[place(u, v, -deep) for u, v in reversed(shape)], [place(u, v, 0.0) for u, v in reversed(shape)]], m["matte"], closed=True), m["matte"], "dark"))
        parts.append(tint(flat("hole", shape, [], m["matte"], lambda u, v, h, d=deep: place(u, v, -d), step=40.0), m["matte"], "deep"))
    way = tuple(on_back(0.0, 0.0, 1.0) - on_back(0.0, 0.0))
    for name in ("left", "right"):
        (x0, x1), (b0, b1) = b[name]
        cx, cy = (x0 + x1) / 2, (b0 + b1) / 2
        d = lambda grow, cx=cx, cy=cy: [(cx - x, cy + y) for x, y in ((-7.4 - grow, -4.0 - grow), (7.4 + grow, -4.0 - grow), (8.9 + grow, 4.0 + grow), (-8.9 - grow, 4.0 + grow))]  # noqa: E731
        edge = [([on_back(*p, -1.0) for p in (d(0.0)[k], d(0.0)[(k + 1) % 4], d(0.55)[(k + 1) % 4], d(0.55)[k])], way) for k in range(4)]
        parts.append(tint(quads("shell", edge, m["satin"]), m["satin"], "steel"))
        parts.append(tint(quads("plug", [([on_back(*p, -2.4) for p in d(0.0)], way)], m["satin"]), m["satin"], "port"))
        pins = [(cx + 2.77 * (k - 2), cy + 1.42) for k in range(5)] + [(cx + 2.77 * (k - 1.5), cy - 1.42) for k in range(4)]
        parts.append(tint(quads("pins", [([on_back(x + e, y + f, -1.2) for e, f in ((-0.45, -0.45), (0.45, -0.45), (0.45, 0.45), (-0.45, 0.45))], way) for x, y in pins], m["satin"]),
                          m["satin"], "steel"))
    for (x0, x1), (b0, b1), at_ in ((*b["channel"], 0.35), (*b["difficulty"][0], 0.35), (*b["difficulty"][1], 0.35)):
        x = x0 + (x1 - x0) * at_
        for k in range(4):                                 # its ribbed knob
            foot = rect(x - 2.6 + 1.3 * k, x - 1.7 + 1.3 * k, b0 + 1.4, b1 - 1.4)
            parts.append(tint(solid("knob", [[tuple(on_back(u, v, h)) for u, v in foot] for h in (-3.0, 0.6)], m["satin"]), m["satin"], "gloss"))
    (x0, x1), (b0, b1) = b["jack"]
    ring = lathe("jack", [(4.0, -3.5), (4.0, 0.2), (2.4, 0.2), (2.2, -2.0), (0.0, -2.0)], m["satin"], 20)
    turn = Vector((0.0, 0.0, 1.0)).rotation_difference(Vector(way)).to_matrix().to_4x4()
    ring.data.transform(Matrix.Translation(on_back((x0 + x1) / 2, (b0 + b1) / 2 - 0.4)) @ turn)
    tint(smoothed(ring), m["satin"], "brass")
    middle = on_back((x0 + x1) / 2, (b0 + b1) / 2 - 0.4)
    paint(ring, m["satin"], ATLAS.swatch("deep"), lambda c, n, kind: (Vector(c) - middle).dot(Vector(way)) < -0.5 and (Vector(c) - middle).length < 3.2)
    return parts + [ring]


# ---- The cartridge -------------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge, its middle at its origin, standing up: its open foot goes over the connector's block; its picture label is on
    its far side, upside down, and its end label reads from the near one."""
    c = L.CART
    (w, h, t), r = c["size"], c["r"]
    shape = lambda inset: rounded(0.0, 0.0, w - 2 * inset, t - 2 * inset, max(0.4, r - inset), 4)  # noqa: E731
    line = lambda inset, z: [(x, y, z) for x, y in shape(inset)]  # noqa: E731
    thin, foot, top = c["wall"], -h / 2, h / 2
    outside = strip("cartridge", [line(0.0, foot), line(0.0, top - 0.9), line(0.3, top - 0.25), line(0.9, top)], m["matte"], closed=True)
    lid = flat("lid", shape(0.9), [], m["matte"], lambda u, v, o: (u, v, top), step=30.0)
    rim = strip("rim", [line(thin, foot), line(0.0, foot)], m["matte"], closed=True)
    hollow = strip("hollow", [line(thin, foot + c["hollow"])[::-1], line(thin, foot)[::-1]], m["matte"], closed=True)
    end_ = flat("hollow", shape(thin)[::-1], [], m["matte"], lambda u, v, o: (u, v, foot + c["hollow"]), step=40.0)
    parts = [tint(smoothed(o, 40.0), m["matte"], tone) for o, tone in ((outside, "cart"), (lid, "cart"), (rim, "cart"), (hollow, "deep"), (end_, "deep"))]
    lw, lh, gap = c["label"]
    uv, y = FOIL.uv("label", lw, lh), t / 2 + ON
    face = quads("label", [([(-lw / 2, y, top - gap - lh), (lw / 2, y, top - gap - lh), (lw / 2, y, top - gap), (-lw / 2, y, top - gap)], (0, 1, 0))], m["wood"])
    paint(face, m["wood"], lambda co: uv(co.x + lw / 2, lh - (top - gap - co.z)), everywhere)
    ew, eh = c["end"]
    uv_end = FOIL.uv("end", ew, eh)
    end = quads("end", [([(-ew / 2, -eh / 2, top + ON), (ew / 2, -eh / 2, top + ON), (ew / 2, eh / 2, top + ON), (-ew / 2, eh / 2, top + ON)], (0, 0, 1))], m["wood"])
    paint(end, m["wood"], lambda co: uv_end(co.x + ew / 2, eh / 2 - co.y), everywhere)
    return join(parts + [face, end], "cartridge")


# ---- The joystick -----------------------------------------------------------------------------------------------------------------------

def joystick(m):
    """The CX40 where it stands, and its cord, round the console's left end to the left port."""
    x, y = L.JOYSTICK["at"]
    place = Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(L.JOYSTICK["turn"]), 4, "Z")
    tone = dict(shell="body", well="floor", rubber="gloss", bezel="bezel", button="red", dark="dark")
    colour = lambda obj, name: tint(obj, m["satin"], tone[name])  # noqa: E731
    x0, x1, y0, y1 = S.VIEW
    whole, moving = cx40.build(m["satin"], colour, ATLAS.uv("stick", x1 - x0, y1 - y0), place)
    low = S.CORD["r"] + 0.3

    def path(start, end):
        return [start + Vector((-7.0, 12.0, -6.0)), Vector((start.x - 34.0, -6.0, low)), Vector((-122.0, -8.0, low)), Vector((-146.0, -24.0, low)),
                Vector((-160.0, -26.0, low)), Vector((-169.0, -8.0, low)), Vector((-169.0, 40.0, low)), Vector((-168.0, 130.0, low)), Vector((-167.0, 215.0, low)),
                Vector((-160.0, 240.0, low + 3.0)), Vector((-144.0, 249.0, 24.0)), Vector((-122.0, 250.0, 60.0)), Vector((-101.0, 250.0, 92.0)), end + Vector((-9.0, 5.0, 2.5))]
    cord = cx40.lead(m["satin"], colour, place, on_back(*L.BACK["port"], -0.6), on_back(0.0, 0.0, 1.0) - on_back(0.0, 0.0), path)
    return whole, cord, moving


# ---- The focused clip ------------------------------------------------------------------------------------------------------------------

AXIS = Matrix.Rotation(L.SLOPE - math.radians(L.CART["lean"]), 4, "X").to_3x3() @ Vector((0.0, 0.0, 1.0))      # the cartridge's way in and out
SHOWN, ABOVE = 100.0, 88.0                                 # how far it is turned over to show its label; how far over its seat


def out_by(d, **kw):
    """The cartridge d out along its way in."""
    return Pose(x=AXIS.x * d, y=AXIS.y * d, z=AXIS.z * d, **kw)


def pushed(f, f0):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 6, f0 + 10)))


def cart_pose(f):
    if f < 8 or f >= 210:
        return out_by(ABOVE, pitch=SHOWN, scale=HIDDEN)
    if f < 48:
        turned = 1 - smooth(phase(f, 32, 46))
        return out_by(ABOVE, pitch=SHOWN * turned, scale=max(HIDDEN, back_out(phase(f, 8, 17))))
    if f < 172:
        settle = 1.6 * math.exp(-(f - 60) / 3.0) * abs(math.sin(math.pi * (f - 60) / 5.0)) if f >= 60 else 0.0
        return out_by(ABOVE * (1 - ease_in(phase(f, 48, 60))) + settle)
    return out_by(ABOVE * ease_out(phase(f, 172, 188)), pitch=SHOWN * smooth(phase(f, 186, 200)), scale=max(HIDDEN, 1 - ease_in(phase(f, 200, 209))))


def timeline(f):
    sw = L.SWITCH
    throw = sw["up_"] - sw["down"]
    on = smooth(phase(f, 66, 70)) * (1 - smooth(phase(f, 162, 166)))
    poses = {"cartridge": cart_pose(f), "power": Pose(pitch=-throw * on),              # up, from OFF to ON
             "game_select": Pose(pitch=throw * pushed(f, 78)), "game_reset": Pose(pitch=throw * pushed(f, 88))}       # down, springing back
    t = phase(f, 98, 154)
    k = math.sin(math.pi * t) * S.LEAN / 1.15
    poses.update(cx40.lean(k * math.sin(4 * math.pi * t + 1.0), 1.2 * k * math.sin(6 * math.pi * t), max(pushed(f, f0) for f0 in (102, 114, 126, 138))))
    return poses


# ---- Main ---------------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    pictures = {name: bpy.data.images.load(os.path.join(images, f"atari2600_{name}.png")) for name in ("print", "wood")}
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(satin=pictures["print"], matte=pictures["print"], wood=pictures["wood"]))

    body, at = housing()
    faces, top, behind = shell(m, body, at)
    foil, ends = wood(m)
    levers = {name: lever(name, m, at, L.SWITCH["down" if name in ("power", "tv_type") else "up_"]) for name in L.SWITCHES}
    still, tv_at = levers.pop("tv_type")
    still.data.transform(Matrix.Translation(tv_at))
    stick, cord, moving = joystick(m)
    ribs = deck(m)
    set_ = tray(m) + foil + ends + ribs + faces + behind + panel(m, at) + [still, stick] + cord
    parts = {**levers, **moving}
    posed = []
    for obj, where in parts.values():                      # each stands where it rests while the light is baked
        obj.location = where
        posed.append(obj)
    everything = set_ + posed
    for objects, lamps in ((ribs, L.RIB_LAMPS), ([o for o in everything if o not in ribs], L.LAMPS)):
        lit(objects, everything, L.YAW, L.PITCH, L.SWATCHES, (L.ATLAS, L.ATLAS), reach=16.0, strength=0.7, lamps=lamps)
    engrave(top, m)
    cart = cartridge(m)
    shade([cart], [cart], reach=6.0, strength=0.35, rays=32)
    cart.data.transform(Matrix.Rotation(L.SLOPE - math.radians(L.CART["lean"]), 4, "X"))
    parts["cartridge"] = (cart, at(*L.seat()))
    finish("atari2600", join(set_, "atari2600"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Atari 2600", shaded=True)


if __name__ == "__main__":
    main()
