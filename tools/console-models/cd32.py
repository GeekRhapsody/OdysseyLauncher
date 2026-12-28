"""The console theme's Amiga CD32 system model (godot/themes/console/models/systems/amigacd32.glb): Commodore's Amiga CD32 of 1993, its
gamepad plugged in and lying in front of it.

Built in Blender from the real one's measurements (cd32_layout.py: its photographs' cameras solved with its shape). The shell is sheets: the
lid (the left half of the top, slope and all, with the round dome and its smoked window), hollow under its skin; the same shape again under
it, with the raised rim the disc sits in, the metal plate and the hub; the right half, with its vents and the dish across its
slope that holds RESET, the lights, the volume and the headphone socket; the narrower base with its sockets. The gamepad is its traced
outline, its edges rounded over, thinner between the grips.

Dark plastic shows no shape under the launcher's lights alone, so the way each face turns to the light (cd32_layout.lit) and the shade in the
hollows (relief.shade) are baked into the vertex colours. What is about a pixel wide in the grid (the vents' grooves, the gap beside the lid,
the ridges on RESET and the volume) is printed, so that the mipmaps even it out; the grooves are cut only at the side, where they show.

A node tree (card.finish()): the root holding the set; the set holding the lid (its origin on its hinge), the disc (home on its hub, shrunk
to nothing), the two lights lit (shrunk to nothing), and the pad's round pad and its four keys.

The `focused` clip (8 s, looping) plays a CD (a made-up game): the lid swings up, the disc slides in under it and drops onto its hub and the
lid shuts; the power light comes on and the CD light flickers while the game loads; the pad is played; then the lights go out, the lid swings
up again and the disc leaves.

Two materials (case, gloss) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/cd32_print.py artifacts/amigacd32
    blender -b --factory-startup --python tools/console-models/cd32.py -- artifacts/amigacd32 godot/themes/console/models/systems/amigacd32.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cd32_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, spread, wall  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from props import tube  # noqa: E402
from relief import distance, inside, lathe, shade  # noqa: E402

ROUGHNESS = dict(case=0.55, gloss=0.16)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.06                                                   # how far what lies on a face stands out of it
SLOPE = Vector((0.0, L.top(-200.0) - L.top(-201.0), 1.0))   # the slope's rise a millimetre back
SLOPE = Vector((0.0, -SLOPE.y, 1.0)).normalized()           # square to it


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def printed(obj, mat, name, place=lambda co: (co.x, co.y), faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def sheet(outline, holes, mat, place, lines=(), step=0.0, height=None):
    """A sheet over an outline with holes in it: place(u, v) stands it. lines: more edges, where it bends or its baked shade should stay; step: how
    far apart to put points between them."""
    piece = CutSheet()
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    piece.cut([(outline, True)] + [(h, True) for h in holes] + [(line, False) for line in lines], lambda u, v: 0.0)
    if step:
        piece.fill(keep, lambda u, v: 0.0, step)
    return piece.build("sheet", keep, mat, lambda u, v, h: place(u, v))


def ring(at, r, n, start=0.0):
    return [(at[0] + r * math.cos(start + 2 * math.pi * k / n), at[1] + r * math.sin(start + 2 * math.pi * k / n)) for k in range(n)]


def on_top(u, v, h=0.0):
    """A point of the top, h over it."""
    return u, v, L.top(v) + h


# ---- The lid ---------------------------------------------------------------------------------------------------------------------

LEFT, RIGHT = -L.HALF, L.GAP[0]


def around(x0, x1, front, back, r=2.2, extra=()):
    """The top's outline between two sides, anticlockwise from its front left, a point on each side at the crease and at extra."""
    line = soft(x0, x1, front, back, r, 3)
    out = []
    for p, q in zip(line, line[1:] + line[:1]):
        out.append(p)
        if abs(p[0] - q[0]) < 1e-6:                         # a side
            out += [(p[0], y) for y in sorted([L.CREASE, *extra], reverse=q[1] < p[1])]
    return out


def shifted(outline, d, down):
    return [on_top(x, y, -down) for x, y in (inset(outline, d) if d else outline)]


def lid(m):
    """The lid, its origin on its hinge: its top with the dome, the strip along the hinge, its edge, and its hollow inside."""
    mat, (cx, cy) = m["case"], L.DOME["at"]
    line = around(LEFT, RIGHT, L.FRONT[0], 0.0)
    middle = Vector(((LEFT + RIGHT) / 2, -100.0, 40.0))
    out = lambda p: p - middle  # noqa: E731
    foot = ring((cx, cy), L.DOME["foot"], 72)
    flat_line = inset(line, L.SOFT)
    creases = [[(LEFT + L.SOFT, L.CREASE), (RIGHT - L.SOFT, L.CREASE)], *[[(x, L.CREASE), (x, L.FRONT[0] + L.SOFT)] for x in (-100.0, -50.0)]]
    parts = [printed(smoothed(sheet(flat_line, [foot], mat, on_top, creases, 26.0), 8.0), mat, "lid")]
    thick = L.LID["thick"]
    edge = [shifted(line, L.SOFT, 0.0), shifted(line, 0.3, 0.35), shifted(line, 0.0, L.SOFT), shifted(line, 0.0, thick)]
    parts.append(tint(smoothed(wall("edge", edge, mat, out, closed=True), 50.0), mat, "case"))
    inner = [shifted(line, 0.0, thick), shifted(line, L.LID["lip"], thick)]
    parts.append(tint(wall("lip", inner, mat, (0, 0, -1), closed=True), mat, "under"))
    skin = L.LID["skin"]
    parts.append(tint(wall("hollow", [shifted(line, L.LID["lip"], thick), shifted(line, L.LID["lip"], skin)], mat, lambda p: middle - p, closed=True), mat, "inside"))
    roof = ring((cx, cy), L.DOME["edge"] - 4.0, 48)
    under = sheet(inset(line, L.LID["lip"]), [roof], mat, lambda u, v: on_top(u, v, -skin), [[(LEFT + L.LID["lip"], L.CREASE), (RIGHT - L.LID["lip"], L.CREASE)]])
    under.data.flip_normals()
    parts.append(tint(under, mat, "inside"))
    parts += dome(m, foot) + underside(m, roof)
    (x0, x1), y, h = L.HUMP["x"], L.HUMP["y"], L.HUMP["out"]
    z = L.TOP
    hump = [([(x0 + 1.0, 0.0, z + h), (x1 - 1.0, 0.0, z + h), (x1 - 1.0, y + 1.4, z + h), (x0 + 1.0, y + 1.4, z + h)], (0, 0, 1)),
            ([(x0 + 1.0, y + 1.4, z + h), (x1 - 1.0, y + 1.4, z + h), (x1, y, z), (x0, y, z)], (0, -1, 1)), ([(x0, 0.0, z - 1.0), (x1, 0.0, z - 1.0), (x1 - 1.0, 0.0, z + h), (x0 + 1.0, 0.0, z + h)], (0, 1, 0)),
            ([(x0, 0.0, z - 1.0), (x0 + 1.0, 0.0, z + h), (x0 + 1.0, y + 1.4, z + h), (x0, y, z)], (-1, 0, 1)), ([(x1, 0.0, z - 1.0), (x1 - 1.0, 0.0, z + h), (x1 - 1.0, y + 1.4, z + h), (x1, y, z)], (1, 0, 1))]
    parts.append(flat(hump, mat, "case"))
    return parts


def dome(m, foot):
    """The round dome on the lid: its rim, its cap with the step across it, and the smoked window in the front of it."""
    mat, (cx, cy), r = m["case"], L.DOME["at"], L.DOME["edge"]
    place = lambda u, v, h=0.0: (u, v, L.cap(u, v) + h)  # noqa: E731
    n = len(foot)
    high = L.DOME["high"]
    rings = [[on_top(*p, -0.1) for p in foot], [(*p, high - 1.0) for p in ring((cx, cy), r + 0.5, n)], [(*p, high - 0.2) for p in ring((cx, cy), r, n)],
             [place(*p) for p in ring((cx, cy), r - 0.9, n)]]
    centre = Vector((cx, cy, 40.0))
    parts = [tint(smoothed(wall("rim", rings, mat, lambda p: p - centre, closed=True), 38.0), mat, "case")]
    pane = window()
    rim = ring((cx, cy), r - 0.9, n)
    parts.append(printed(smoothed(sheet(rim, [pane], mat, place, (), 7.0), 40.0), mat, "lid"))
    parts.append(tint(wall("sill", [[place(*p) for p in pane], [place(*p, -0.7) for p in pane]], mat, lambda p: Vector((cx, -135.0, 74.0)) - p, closed=True), mat, "gap"))
    glass = m["gloss"]
    parts.append(tint(smoothed(sheet(pane, [], glass, lambda u, v: place(u, v, -0.5), (), 11.0), 40.0), glass, "smoke"))
    return parts


def window():
    """The window's outline, anticlockwise: round in front, straight behind, its two corners rounded."""
    (cx, cy), r, back, c = L.DOME["at"], L.WINDOW["r"], L.WINDOW["back"], L.WINDOW["corner"]
    y = back - c - cy                                       # the corners' middles: c in from the back edge and from the round
    x = math.sqrt((r - c) ** 2 - y * y)
    a = math.atan2(y, x)
    front = [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in spread(-math.pi - a, a, math.radians(7.0))]
    right_ = [(cx + x + c * math.cos(t), cy + y + c * math.sin(t)) for t in spread(a, math.pi / 2, math.radians(30.0))]
    straight = [(u, back) for u in spread(right_[-1][0], 2 * cx - right_[-1][0], 7.0)]
    return front + right_[1:-1] + straight + [(2 * cx - u, v) for u, v in reversed(right_[1:-1])]


def underside(m, roof):
    """The dome from inside, and the clamp that holds the disc down."""
    mat, (cx, cy) = m["case"], L.DOME["at"]
    place = lambda u, v: (u, v, L.cap(u, v) - 4.0)  # noqa: E731
    low = [on_top(*p, -L.LID["skin"]) for p in roof]
    n = len(roof)
    rings = [low, [(*p, L.DOME["high"] - 3.4) for p in ring((cx, cy), L.DOME["edge"] - 5.0, n)]] + [[place(*p) for p in ring((cx, cy), r, n)] for r in (56.0, 30.0)]
    parts = [tint(smoothed(wall("bowl", rings, mat, lambda p: Vector((cx, cy, 30.0)) - p, closed=True), 40.0), mat, "inside")]
    cap = flat([([(*p, L.cap(cx + 30.0, cy) - 4.0) for p in ring((cx, cy), 30.0, n)], (0, 0, -1))], mat, "inside")
    parts.append(cap)
    c, top = L.CLAMP, L.cap(cx + 30.0, cy) - 4.0
    for name, profile, tone, kind in (("plate", ((c["ring"], top), (c["ring"], top - 3.2), (c["r"] + 1.8, top - 4.0)), "metal", "gloss"),
                                      ("clamp", ((c["r"], top - 3.0), (c["r"], c["low"] + 0.8), (c["r"] - 0.8, c["low"]), (4.0, c["low"]), (3.6, c["low"] + 1.6), (0.0, c["low"] + 1.6)), "dark", "gloss")):
        turned = [[(cx + r * math.cos(a), cy + r * math.sin(a), z) for a in [2 * math.pi * k / 28 for k in range(28)]] for r, z in profile if r > 0]
        aim = (lambda p: Vector((p.x - cx, p.y - cy, -8.0)))
        parts.append(tint(smoothed(wall(name, turned, m[kind], aim, closed=True), 35.0), m[kind], tone))
        if profile[-1][0] == 0.0:
            parts.append(flat([([(x, y, profile[-1][1]) for x, y, _ in turned[-1]], (0, 0, -1))], m[kind], "smoke"))
    return parts


# ---- Under the lid -----------------------------------------------------------------------------------------------------------------

def scoop(d=0.0, back=0.0):
    """The finger's hollow under the lid's edge, looked at from in front: from its top left down, along and up, d in from its edge and back from the
    front, where the deck over it is higher."""
    (x0, x1), low, r = L.SCOOP["x"], L.SCOOP["low"], L.SCOOP["r"]
    high = L.top(L.FRONT[0] + back) - L.DECK
    line = [(x0 + d, high)] + [(x0 + r - (r - d) * math.cos(a), low + r - (r - d) * math.sin(a)) for a in spread(0.0, math.pi / 2, math.radians(22.5))]
    return line + [(x0 + x1 - x, z) for x, z in reversed(line)]


def hollow_rows():
    """The finger's hollow from the front face in to its back, each line of it over the deck's height there."""
    return [[(x, L.face(z) + back, z) for x, z in scoop(d, back)] for d, back in ((0.0, 0.0), (0.9, 0.7), (1.7, 2.4), (2.0, L.SCOOP["deep"]))]


def deck(m):
    """What's under the lid: the top again, lower, with the rim round the disc, the metal plate over the laser and the hub."""
    mat, (x0, x1) = m["case"], L.SCOOP["x"]
    place = lambda u, v, h=0.0: on_top(u, v, h - L.DECK)  # noqa: E731
    low, high = L.FRONT[1] - L.DECK, L.TOP - L.DECK
    y0 = L.face(low)                                        # its edges are the front's and the left side's
    left = [(x, y) for x, y, _ in (row[0] for row in hollow_rows())]
    outline = [(-L.side(low), y0), *left, *((x0 + x1 - x, y) for x, y in reversed(left)), (L.GAP[1], y0), (L.GAP[1], 0.0), (-L.side(high), 0.0), (-L.side(high), L.CREASE)]
    (cx, cy) = L.DOME["at"]
    view = L.VIEWS["well"]
    hollow = rect(view[0], view[1], view[2] + 0.2, view[3])
    parts = [tint(smoothed(sheet(outline, [hollow], mat, place, [[(-L.side(high), L.CREASE), (L.GAP[1], L.CREASE)]]), 8.0), mat, "inside")]
    parts.append(printed(sheet(hollow, [], mat, place, [], 24.0), mat, "well"))
    r = L.RING
    a0 = math.asin((r["chord"] - cy) / r["crest"])
    z = L.TOP - L.DECK
    for t0, t1 in ((a0 + 2 * math.pi - math.acos((L.SLED["x"][1] + 1.5 - cx) / r["crest"]) - a0, a0 + 2 * math.pi), (math.pi - a0, 2 * math.pi - math.acos((L.SLED["x"][0] - 1.5 - cx) / r["crest"]))):
        turn = spread(t0, t1, math.radians(6.0))
        rows = [[(cx + q * math.cos(t), cy + q * math.sin(t), h) for t in turn] for q, h in ((r["foot"], z), (r["crest"] + 0.6, r["high"] - 0.5), (r["crest"] - 0.4, r["high"]), (r["inner"], r["high"] - 0.8), (r["inner"] - 0.4, z))]
        parts.append(tint(smoothed(wall("ring", rows, mat, (0, 0, 1)), 40.0), mat, "inside"))
        parts.append(flat([([row[k] for row in rows], (0, 1, 0)) for k in (0, -1)], mat, "inside"))
    parts.append(printed(sled(m), mat, "well", faces=lambda c, n, kind: n.z > 0.9))
    hub = [(L.HUB["table"], z), (L.HUB["table"], L.HUB["high"] - 0.6), (L.HUB["table"] - 0.8, L.HUB["high"]), (9.6, L.HUB["high"]), (8.8, L.HUB["high"] - 0.8), (L.HUB["ball"], L.HUB["high"] - 0.8),
           (L.HUB["ball"] - 0.4, L.HUB["high"] + 1.4), (4.6, L.HUB["high"] + 3.2), (0.0, L.HUB["high"] + 3.8)]
    top = tint(smoothed(lathe("hub", hub, m["gloss"], 28), 40.0), m["gloss"], "metal")
    top.data.transform(Matrix.Translation((cx, cy, 0.0)))
    return parts + [top]


def sled(m):
    (x0, x1), (y0, y1), z = L.SLED["x"], L.SLED["y"], L.TOP - L.DECK
    return tint(box("sled", x0, x1, y0, y1, z - 0.5, z + L.SLED["out"], m["case"]), m["case"], "metal")


# ---- The shell's front, sides and base ---------------------------------------------------------------------------------------------

def front(m):
    """The front face under the lid with the finger's hollow, and the right half's; the gap beside the lid."""
    mat = m["case"]
    place = lambda x, z: (x, L.face(z), z)  # noqa: E731
    high, low = L.FRONT[1] - L.DECK, L.SHELL
    hollow = scoop()
    parts = [tint(sheet([(-L.side(low), low), (L.GAP[1], low), (L.GAP[1], high), *reversed(hollow), (-L.side(high), high)], [], mat, place), mat, "case")]
    rows = hollow_rows()
    parts.append(tint(smoothed(wall("scoop", rows, mat, lambda p: Vector((-71.0, -215.0, 48.0)) - p), 45.0), mat, "case"))
    parts.append(flat([(rows[-1], (0, -1, 0))], mat, "case"))
    x0, z1 = L.GAP[1], L.FRONT[1] - L.SOFT
    seam = [([place(x, high + 0.02 - d) if d else place(x, high + 0.02) for x, d in ((a, 1.1), (b, 1.1), (b, 0.0), (a, 0.0))], (0, -1, 0)) for a, b in ((-L.side(high), L.SCOOP["x"][0]), (L.SCOOP["x"][1], L.GAP[0]))]
    parts.append(tint(moved_out(quads("seam", seam, mat)), mat, "seam"))
    parts.append(tint(sheet([(x0, low), (L.side(low), low), (L.side(z1), z1), (x0, z1)], [], mat, place), mat, "case"))
    return parts


def moved_out(obj):
    obj.data.transform(Matrix.Translation((0.0, -ON, 0.0)))
    return obj


def outline_right():
    """The right half's section, front to back along its top: (y, z)."""
    y0, y1 = L.DISH["y"]
    line = [(L.FRONT[0] + L.SOFT, L.top(L.FRONT[0] + L.SOFT))] + [(y, L.dish(y)) for y in spread(y0, y1, 2.4)] + [(L.CREASE, L.TOP)]
    v = L.VENTS
    for k in reversed(range(v["count"])):
        y = v["first"] - k * v["pitch"]
        line += [(y - v["wide"], L.TOP), (y - v["wide"], L.TOP - v["deep"]), (y, L.TOP - v["deep"]), (y, L.TOP)]
    return line + [(-L.SOFT, L.TOP)]


def sides(m):
    """The right side with the ends of the vents and the dish, the left side under the lid, the back; the shell's foot turned in to the base."""
    mat, low = m["case"], L.SHELL
    line = [(y, z) for y, z in outline_right() if y < L.CREASE + 0.01] + [(y, z - L.SOFT) for y, z in outline_right() if y > L.CREASE + 0.01]
    line = [(y, z - (0.0 if y > L.CREASE + 0.01 else L.SOFT)) for y, z in line]
    profile = [(L.SHELL_FRONT, low), (0.0, low), (0.0, L.TOP - L.SOFT), *reversed(line), (L.face(L.FRONT[1] - L.SOFT), L.FRONT[1] - L.SOFT)]
    parts = [tint(sheet(profile, [], mat, lambda y, z: (L.side(z), y, z), [[(L.SHELL_FRONT + 1.0, 46.0), (-1.0, 46.0)]]), mat, "case")]
    high = lambda y: L.top(y) - L.DECK  # noqa: E731
    left = [(0.0, low), (L.SHELL_FRONT, low), (L.face(high(L.FRONT[0])), high(L.FRONT[0])), (L.CREASE, high(0.0)), (0.0, high(0.0))]
    facing = sheet(list(reversed(left)), [], mat, lambda y, z: (-L.side(z), y, z))
    facing.data.flip_normals()
    parts.append(tint(facing, mat, "case"))
    half, b = L.BASE["half"], L.side(low)
    back = [(-b, low), (-half, low), (-half, 0.0), (half, 0.0), (half, low), (b, low), (L.side(L.TOP - L.DECK), L.TOP - L.DECK), (-L.GAP[1], L.TOP - L.DECK), (-L.GAP[1], L.TOP - L.SOFT), (-L.side(L.TOP - L.SOFT), L.TOP - L.SOFT)]
    parts.append(printed(sheet(back, [], mat, lambda u, z: (-u, 0.0, z)), mat, "back", lambda co: (-co.x, co.z)))
    f, half = L.BASE["front"] + L.BASE["r"], half - L.BASE["r"]      # in past the base's round corners
    shelf = [([(-b, L.SHELL_FRONT, low), (b, L.SHELL_FRONT, low), (b, f, low), (-b, f, low)], (0, 0, -1)), ([(-b, f, low), (-half, f, low), (-half, 0.0, low), (-b, 0.0, low)], (0, 0, -1)),
             ([(b, f, low), (half, f, low), (half, 0.0, low), (b, 0.0, low)], (0, 0, -1))]
    return parts + [flat(shelf, mat, "under")]


def base(m):
    """The base: narrower than the shell, its sockets in its left side."""
    mat, half, f, r = m["case"], L.BASE["half"], L.BASE["front"], L.BASE["r"]
    p0, p1 = L.VIEWS["ports"][:2]
    line = [(-half, p0), *[(half * way + (r * math.cos(a) - way * r), f + r + r * math.sin(a)) for way, turns in ((-1, (180, 210, 240, 270)), (1, (270, 300, 330, 360))) for a in map(math.radians, turns)], (half, 0.0)]
    middle = Vector((0.0, -100.0, 10.0))
    parts = [tint(smoothed(wall("base", [[(x, y, z) for x, y in line] for z in (0.0, L.SHELL)], mat, lambda p: p - middle), 40.0), mat, "case")]
    side = quads("ports", [([(-half, p1, 0.0), (-half, p0, 0.0), (-half, p0, L.SHELL), (-half, p1, L.SHELL)], (-1, 0, 0))], mat)
    parts.append(printed(side, mat, "ports", lambda co: (co.y, co.z)))
    parts.append(flat([([(x, y, 0.0) for x, y in line + [(-half, 0.0)]], (0, 0, -1))], mat, "under"))
    return parts


# ---- The right half's top ----------------------------------------------------------------------------------------------------------

def stadium(x0, x1, y0, y1, d=0.0, n=8):
    """A lozenge with round ends, d in from its edge."""
    r = (y1 - y0) / 2
    y = (y0 + y1) / 2
    r -= d
    a = [(x1 - (y1 - y0) / 2 + r * math.cos(t), y + r * math.sin(t)) for t in spread(-math.pi / 2, math.pi / 2, math.pi / n)]
    return a + [(x0 + x1 - x, 2 * y - v) for x, v in a]


def right(m):
    """The right half's top: level, its vents printed, the slope with its dish and RESET's hole; its edges, the right one with the grooves' ends."""
    mat, x0, x1 = m["case"], L.GAP[1], L.HALF - L.SOFT
    line = outline_right()
    parts = [printed(quads("top", [([(x0, L.CREASE, L.TOP), (x1, L.CREASE, L.TOP), (x1, -L.SOFT, L.TOP), (x0, -L.SOFT, L.TOP)], (0, 0, 1))], mat), mat, "right")]
    parts += slope(m, x0, x1)
    n = lambda y, z, d: (L.HALF - L.SOFT + d[0], y, z - d[1])  # noqa: E731
    rows = [[(x1, y, z if y < L.CREASE - 0.01 else L.TOP) for y, z in line]] + [[n(y, z, d) for y, z in line] for d in ((0.0, 0.0), (L.SOFT * 0.7, L.SOFT * 0.3))] + [[(L.side(z - L.SOFT), y, z - L.SOFT) for y, z in line]]
    parts.append(tint(smoothed(wall("shoulder", rows, mat, (1, 0, 1)), 50.0), mat, "case"))
    long_side = rows[1:]
    for y, z, way in ((0.0, L.TOP, 1), (L.FRONT[0], L.FRONT[1], -1)):
        a = y - way * L.SOFT
        low = L.side(z - L.SOFT)
        rows = [[(x, a, L.top(a)) for x in (x0, x1)], [(x, y - way * L.SOFT * 0.3, z - L.SOFT * 0.3) for x in (x0, low - L.SOFT * 0.3)], [(x, y if way > 0 else L.face(z - L.SOFT), z - L.SOFT) for x in (x0, low)]]
        parts.append(tint(smoothed(wall("shoulder", rows, mat, (0, way, 1)), 50.0), mat, "case"))
        (_, a1, a2), (b0, b1, b2) = [row[0 if way < 0 else -1] for row in long_side], [row[1] for row in rows]
        parts.append(flat([([b0, a1, b1], (1, way, 1)), ([a1, a2, b2, b1], (1, way, 1))], mat, "case"))      # the corner between them
    deck_z = lambda y: L.top(y) - L.DECK  # noqa: E731
    y = L.FRONT[0] + L.SOFT
    wall_line = [(L.face(L.FRONT[1] - L.SOFT), L.FRONT[1] - L.SOFT), (y, L.top(y)), (L.CREASE, L.TOP), (-L.SOFT, L.TOP), (0.0, L.TOP - L.SOFT)]
    parts.append(flat([([(x0, a[0], deck_z(a[0]) - 0.5), (x0, b[0], deck_z(b[0]) - 0.5), (x0, b[0], b[1]), (x0, a[0], a[1])], (-1, 0, 0)) for a, b in zip(wall_line, wall_line[1:])], mat, "gap"))
    return parts


def slope(m, x0, x1):
    """The slope of the right half, bent into the dish from RESET's middle on, and RESET over the step where the dish starts (the gap round it
    is printed)."""
    mat, (y0, y1), middle = m["case"], L.DISH["y"], L.DISH["x"]
    front_edge = L.FRONT[0] + L.SOFT
    parts = [printed(quads("slope", [([on_top(*p) for p in rect(x0, middle, front_edge, L.CREASE)], (0, 0, 1))], mat), mat, "right")]
    ys = [front_edge] + spread(y0, y1, 1.6) + [L.CREASE]
    rows = [[(x, y, L.dish(y) if y0 < y < y1 else L.top(y)) for x in (middle, x1)] for y in ys]
    parts.append(printed(smoothed(wall("dish", rows, mat, (0, 0, 1)), 20.0), mat, "right"))
    deep = lambda x, y, h: (x, y, L.top(y) + h)  # noqa: E731
    (a, b), (c, d) = L.RESET["x"], L.RESET["y"]
    key = [[deep(*p, h) for p in stadium(a, b, c, d, e)] for e, h in ((0.2, -5.0), (0.2, L.RESET["out"] - 0.8), (1.0, L.RESET["out"]))]
    out = lambda p: Vector((p.x - (a + b) / 2, p.y - (c + d) / 2, 4.0))  # noqa: E731
    parts.append(tint(smoothed(wall("reset", key[:2], mat, out, closed=True), 40.0), mat, "gap"))
    parts.append(tint(smoothed(wall("brim", key[1:], mat, out, closed=True), 40.0), mat, "case"))
    parts.append(printed(quads("face", [(key[-1], (0, 0, 1))], mat), mat, "right"))
    return parts + controls(m)


def in_dish(u, v, h=0.0):
    return u, v, L.dish(v) + h


def lens(mat, y, tone, h):
    """A light's window, h off the dish, its middle at the origin."""
    x0, x1 = L.LENS["x"]
    w, d = (x1 - x0) / 2, L.LENS["wide"] / 2
    a, b = L.dish(y - d) - L.dish(y), L.dish(y + d) - L.dish(y)
    top = [(-w, -d, a + h), (w, -d, a + h), (w, d, b + h), (-w, d, b + h)]
    faces = [(top, (0, 0, 1))]
    if h > 0.4:
        foot = [(x, v, z - h) for x, v, z in top]
        faces += [([foot[k], foot[(k + 1) % 4], top[(k + 1) % 4], top[k]], way) for k, way in enumerate(((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0)))]
    return flat(faces, mat, tone), Vector(((x0 + x1) / 2, y, L.dish(y)))


def controls(m):
    """What stands in the dish: the lights' windows, the volume in its slot, the headphone socket."""
    mat, parts = m["case"], []
    for y in (L.LENS["power"], L.LENS["cd"]):
        part, at = lens(mat, y, "lens", 0.5)
        part.data.transform(Matrix.Translation(at))
        parts.append(part)
    x0, x1, y0, y1 = L.VOLUME["knob"]
    arch = [(y, L.top(y) - 2.6 + 4.9 * math.sin(math.pi * k / 10) ** 0.7) for k, y in enumerate(spread(y0, y1, 1.56))]
    ends = [([(x, y0 + 0.0, L.dish(y0))] + [(x, y, z) for y, z in arch] + [(x, y1, L.dish(y1))], (way, 0, 0)) for x, way in ((x0, -1), (x1, 1))]
    parts.append(flat(ends, mat, "case"))
    parts.append(printed(smoothed(wall("knob", [[(x, y0, L.dish(y0) - 1.0)] + [(x, y, z) for y, z in arch] + [(x, y1, L.dish(y1) - 1.0)] for x in (x0, x1)], mat, (0, -0.3, 1)), 30.0), mat, "right"))
    x, y = L.PHONES["at"]
    turn = Vector((0, 0, 1)).rotation_difference(SLOPE).to_matrix().to_4x4()
    for name, profile, tone, kind in (("socket", ((L.PHONES["hole"], -1.0), (L.PHONES["hole"], 0.75), (L.PHONES["hole"] - 0.5, 0.9), (0.0, 0.9)), "dark", "case"),
                                      ("jack", ((L.PHONES["ring"], 0.8), (L.PHONES["ring"], 1.5), (L.PHONES["ring"] - 0.3, 1.7), (L.PHONES["bore"], 1.7), (L.PHONES["bore"], 1.0), (0.0, 1.0)), "metal", "gloss")):
        part = tint(smoothed(lathe(name, list(profile), m[kind], 24), 30.0), m[kind], tone)
        if name == "jack":
            tint_middle(part, m[kind])
        part.data.transform(Matrix.Translation(in_dish(x, y)) @ turn)
        parts.append(part)
    return parts


def tint_middle(part, mat):
    """The socket's bore is dark."""
    paint(part, mat, ATLAS.swatch("dark"), lambda c, n, kind: math.hypot(c.x, c.y) < L.PHONES["bore"] * 0.9 or (abs(n.z) < 0.5 and math.hypot(c.x, c.y) < L.PHONES["bore"] + 0.05))


# ---- The back's fittings -----------------------------------------------------------------------------------------------------------

def sockets(m):
    """What stands out of the back: the switch, the screw, the round sockets' rims and the phono plugs' barrels."""
    mat, shiny, parts = m["case"], m["gloss"], []
    (x0, x1), (z0, z1) = L.SWITCH["x"], L.SWITCH["z"]
    rocker = [(z0, 1.0), ((z0 + z1) / 2 + 1.5, 1.2), (z1, 3.4)]
    faces = [([(x1, a[1], a[0]), (x0, a[1], a[0]), (x0, b[1], b[0]), (x1, b[1], b[0])], (0, 1, 0)) for a, b in zip(rocker, rocker[1:])]
    faces += [([(x, 0.0, z0)] + [(x, y, z) for z, y in rocker] + [(x, 0.0, z1)], (way, 0, 0)) for x, way in ((x0, -1), (x1, 1))] + [([(x0, 0.0, z1), (x1, 0.0, z1), (x1, 3.4, z1), (x0, 3.4, z1)], (0, 0, 1))]
    parts.append(flat(faces, mat, "pad_dark"))
    out = lambda x, z, h=0.0: Matrix.Translation((x, h, z)) @ Matrix.Rotation(math.radians(-90.0), 4, "X")  # noqa: E731

    def turned(profile, tone, x, z, n=20, kind=shiny):
        part = tint(smoothed(lathe("socket", list(profile), kind, n), 35.0), kind, tone)
        part.data.transform(out(x, z))
        parts.append(part)
    for x, z, r in L.SOCKETS.values():
        turned(((r, 0.05), (r, 0.9), (r - 1.4, 0.9), (r - 1.4, 0.3)), "steel", x, z, 28)
        turned(((r - 1.4, 0.3), (0.0, 0.3)), "pad_dark", x, z, 28, mat)
    turned(((4.4, 0.1), (4.4, 1.2), (3.2, 1.2), (3.2, 0.5), (0.0, 0.5)), "metal", L.AERIAL["jack"], sum(L.AERIAL["z"]) / 2)
    for name, x in L.PHONO["at"].items():
        z = L.PHONO["high"]
        turned(((5.0, 0.1), (5.0, 7.0), (4.4, 7.6), (3.4, 7.6)), "metal", x, z)
        turned(((3.4, 7.6), (3.4, 8.2), (1.4, 8.2)), "phono_" + name, x, z)
        turned(((1.4, 8.1), (0.0, 8.1)), "dark", x, z, 12, mat)
    x, z = L.COVER["screw"]
    turned(((3.4, 0.1), (3.4, 1.0), (2.4, 1.6), (0.0, 1.7)), "metal", x, z, 16)
    lip = [([(-u0, 0.05, L.TOP - L.DECK + 0.1), (-u1, 0.05, L.TOP - L.DECK + 0.1), (-u1, 0.05, L.TOP - 2.6), (-u0, 0.05, L.TOP - 2.6)], (0, 1, 0)) for u0, u1 in zip(*knuckles())]
    parts.append(flat(lip, mat, "case"))
    return parts


def knuckles():
    """Where the hinge's knuckles stand up into the lid's edge: between its teeth. x turned round."""
    ends = [-b for a, b in L.TEETH[:-1]], [-a for a, b in L.TEETH[1:]]
    return ends


# ---- The gamepad, in its own frame -------------------------------------------------------------------------------------------------

PAD = Matrix.Translation((*L.seen(*L.PAD_AT), 0.0)) @ Matrix.Rotation(math.radians(L.PAD_TURN - L.YAW), 4, "Z")
EDGES = list(zip(L.PAD_OUTLINE, L.PAD_OUTLINE[1:] + L.PAD_OUTLINE[:1]))
RIM = [(round(a[0] + (b[0] - a[0]) * t, 3), round(a[1] + (b[1] - a[1]) * t, 3)) for a, b in EDGES for t in spread(0.0, 1.0, 4.0 / math.dist(a, b))[:-1]]


def pad_top(x, y, h=0.0):
    """The pad's top: level, rounded over within PAD["round"] of its edge."""
    r = L.PAD["round"]
    d = min(r, distance(EDGES, x, y))
    return x, y, L.PAD["high"] - r * 0.86 * (1 - math.sqrt(max(0.0, 1 - ((r - d) / r) ** 2))) + h


def rounding():
    """Lines along the pad's edge, further and further in, for its rounding to be smooth on: those of the outline moved in, where they don't cross."""
    lines = []
    for d in (0.4, 1.3, 2.7, 4.4, 6.3, 8.0):
        run = []
        for q in inset(RIM, d):
            if distance(EDGES, *q) > d - 0.12:
                run.append(tuple(q))
                continue
            lines.append(run)
            run = []
        lines.append(run)
    return [run for run in lines if len(run) > 1]


def foot(x, y):
    """The height of the pad's underside: the grips reach the table, the bar between them doesn't."""
    p = L.PAD
    t = smooth(phase(abs(x), p["joint"] - 9.0, p["joint"] - 3.0))
    return p["bar"] + (p["grip"] - p["bar"]) * t


def gamepad(m):
    """The pad's shell and what doesn't move on it."""
    mat, p = m["case"], L.PAD
    x, y = L.STICK["at"]
    piece = CutSheet()
    well = ring((x, y), L.STICK["well"], 32)
    lines = [(RIM, True), (well, True)] + [(run, False) for run in rounding()]
    piece.cut(lines, lambda u, v: 0.0)
    keep = lambda u, v: inside(RIM, u, v) and not inside(well, u, v)  # noqa: E731
    piece.fill(lambda u, v: keep(u, v) and distance(EDGES, u, v) > p["round"] + 3.0, lambda u, v: 0.0, 13.0, 0.4)
    parts = [printed(smoothed(piece.build("pad", keep, mat, lambda u, v, h: pad_top(u, v)), 60.0), mat, "pad")]
    middle = lambda q: Vector((q.x * 0.55 if abs(q.x) < 60 else math.copysign(62.0, q.x), -12.0 if abs(q.x) < 60 else 0.0, 14.0))  # noqa: E731
    low = [tuple(q) for q in inset(RIM, 2.4)]
    rows = [[pad_top(*q) for q in RIM], [(*q, foot(*q) + 3.4) for q in RIM], [(*q, foot(*q)) for q in low]]
    parts.append(tint(smoothed(wall("side", rows, mat, lambda q: q - middle(q), closed=True), 55.0), mat, "pad"))
    under = sheet(low, [], mat, lambda u, v: (u, v, foot(u, v)), [[(way * u, -36.0), (way * u, 30.0)] for way in (-1, 1) for u in (p["joint"] - 9.0, p["joint"] - 3.0)])
    under.data.flip_normals()
    parts.append(tint(under, mat, "under"))
    h = p["high"]
    centre = Vector((x, y, h))
    parts.append(tint(wall("well", [[(*q, h) for q in well], [(*q, h - 3.0) for q in well]], mat, lambda q: centre - q, closed=True), mat, "gap"))
    parts.append(flat([([(*q, h - 3.0) for q in well], (0, 0, 1))], mat, "dark"))
    (px, py), (w, d) = L.PAUSE["at"], L.PAUSE["size"]
    rows = [[(*q, h - 1.0 if k == 0 else h + z) for q in stadium(-w / 2, w / 2, -d / 2, d / 2, e)] for k, (e, z) in enumerate(((0.0, 0.0), (0.0, 0.9), (0.7, 1.5)))]
    bar = join([tint(smoothed(wall("pause", rows, mat, lambda q: Vector((q.x * 0.2, q.y, q.z - h + 0.4)), closed=True), 40.0), mat, "pad_dark"), flat([(rows[-1], (0, 0, 1))], mat, "pad_dark")], "pause")
    bar.data.transform(Matrix.Translation((px, py, 0.0)) @ Matrix.Rotation(math.radians(L.PAUSE["turn"]), 4, "Z"))
    parts.append(bar)
    s = L.SHOULDERS
    for way in (-1, 1):
        key = box("shoulder", *sorted((way * s["x"][0], way * s["x"][1])), *s["y"], *s["z"], mat)
        bevel(key, 1.0, segments=2)
        parts.append(tint(smoothed(key, 35.0), mat, "pad_dark"))
    return parts


def round_pad(m):
    """The round pad with its four bumps, its origin where it rocks."""
    mat, r = m["case"], L.STICK["r"]
    parts = [tint(smoothed(lathe("disc", [(r, -2.2), (r, 0.5), (r - 0.8, 1.2), (0.0, 0.9)], mat, 32), 30.0), mat, "pad_dark")]
    b = L.STICK["bump"]
    for x, y in L.STICK["bumps"]:
        bump = tint(smoothed(lathe("bump", [(b, 0.9), (b * 0.85, 1.9), (b * 0.45, 2.6), (0.0, 2.8)], m["gloss"], 12), 60.0), m["gloss"], "bump")
        bump.data.transform(Matrix.Translation((x, y, 0.0)))
        parts.append(bump)
    return join(parts, "round_pad"), Vector((*L.STICK["at"], L.PAD["high"] - 0.6))


def key(m, name):
    x, y, r = L.KEYS[name]
    h = L.KEY_HIGH
    part = tint(smoothed(lathe(name, [(r, -1.5), (r, h - 1.2), (r - 0.35, h - 0.4), (r - 1.2, h), (0.0, h + 0.3)], m["case"], 26), 35.0), m["case"], name)
    return part, Vector((x, y, L.PAD["high"]))


def cord(m):
    """The pad's plug in the first port, and its cord round the console's end to the pad."""
    mat = m["case"]
    y, z = L.PORTS["y"][0], L.PORTS["z"]
    body = plugs.along("plug", [(-8.0, plugs.rect(17.0, 8.6, 1.4)), (0.4, plugs.rect(17.0, 8.6, 1.4)), (0.4, plugs.rect(34.0, 14.6, 2.2)), (25.0, plugs.rect(34.0, 14.6, 2.2)), (32.0, plugs.rect(27.0, 13.6, 3.0)),
                                (39.5, plugs.rect(17.0, 11.6, 3.4)), (41.0, plugs.rect(13.0, 10.0, 3.6))], None)
    relief, end = plugs.ribbed("relief", 40.5, [(1.6, 5.0)] + [step for k in range(4) for step in ((1.6, 5.0 - 0.25 * k), (0.9, 3.7 - 0.15 * k))] + [(0.6, 3.6), (0.0, 2.5)], None)
    placed, tip, way = plugs.place([(lambda o: tint(o, mat, "plug"), body), (lambda o: tint(o, mat, "plug"), relief)], end, mat, (-L.BASE["half"], y, z), (-1.0, 0.0, 0.0))
    exit_, back = PAD @ Vector((0.0, 8.0, 15.0)), PAD.to_3x3() @ Vector((0.0, 1.0, 0.0))
    path = [tip - way * 1.0, tip + way * 5.0, *[Vector((*L.seen(x, v), h)) for x, v, h in L.CORD], exit_ + back * 12.0 + Vector((0.0, 0.0, -5.0)), exit_ - back * 1.0]
    wire = tube("cord", curve(path, 6), L.CORD_R, mat, 8)
    return [smoothed(p, 32.0) for p in placed] + [tint(smoothed(wire, 60.0), mat, "cord")]


# ---- The disc ----------------------------------------------------------------------------------------------------------------------

def disc(m):
    """The CD, its foot's middle at its origin: its label up, its edge and its shiny side plain."""
    r, hole, t, mat = L.DISC["r"], L.DISC["hole"], L.DISC["thick"], m["gloss"]
    outer, inner = ring((0.0, 0.0), r, 48), ring((0.0, 0.0), hole, 24)
    top = printed(sheet(outer, [inner], mat, lambda u, v: (u, v, t)), mat, "disc")
    under = sheet(outer, [inner], mat, lambda u, v: (u, v, 0.0))
    under.data.flip_normals()
    edge = wall("rim", [[(*p, 0.0) for p in outer], [(*p, t) for p in outer]], mat, lambda p: Vector((p.x, p.y, 0.0)), closed=True)
    (cx, cy) = L.DOME["at"]
    return join([top, tint(under, mat, "metal"), tint(edge, mat, "metal")], "disc"), Vector((cx, cy, L.HUB["high"]))


# ---- The light in it ---------------------------------------------------------------------------------------------------------------

GLOW = {"green", "yellow", "red", "blue", "metal", "lens", "phono_yellow", "phono_red", "phono_white"}       # the tones light is baked into only in part
THIN = dict(rim=0.5, shoulder=0.5, edge=0.45)       # the least light on a part whose lines are a pixel or two wide in the grid


def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (cd32_layout.lit) over its shade, and takes the launcher's lights' own colours out (cd32_layout.cast)."""
    for obj in objects:
        mesh, least = obj.data, THIN.get(obj.name.split(".")[0], 0.0)
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            for i in p.loop_indices:
                v = L.lit(normals[i])
                v = max(least, layer.data[i].color[0] * (0.62 + 0.38 * v if tone in GLOW else v))
                layer.data[i].color = (*(v * k for k in L.cast(normals[i])), 1.0)


# ---- The focused clip --------------------------------------------------------------------------------------------------------------

RISE = 84.0                                                 # how far along the open lid the disc appears
SEAT = 5.2                                                  # the last of its way down, straight onto the hub's ball


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


PRESSES = dict(red=(110, 130, 158), blue=(118, 142), green=(150, 166), yellow=(136, 172))
ROCKS = ((96, 106, 0.0, 6.0), (122, 132, 6.0, 0.0), (150, 160, 0.0, -6.0))


def lid_angle(f):
    """How far the lid is open: it springs up and settles, and is pushed down."""
    for f0, f1, f2, f3 in ((6, 22, 50, 62), (184, 200, 218, 230)):
        if f0 <= f < f3:
            return L.LID["open"] * back_out(phase(f, f0, f1), 0.6) * (1 - smooth(phase(f, f2, f3)))
    return 0.0


def slid(d, **pose):
    """The disc d along the open lid from over the hub, its last SEAT straight up and down."""
    a, up = math.radians(L.LID["open"]), min(d, SEAT)
    along = max(0.0, d - SEAT)
    return Pose(y=-math.cos(a) * along, z=up + math.sin(a) * along, **pose)


def disc_at(f):
    if f < 22 or f >= 216:
        return Pose(scale=HIDDEN)
    if f < 46:
        return slid(RISE * (1 - ease_in(phase(f, 28, 42))), scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 22, 29)))
    return slid(RISE * ease_out(phase(f, 200, 212)), scale=max(HIDDEN, 1 - ease_in(phase(f, 209, 216))))


def timeline(f):
    on, reading = 66 <= f < 180, (70 <= f < 100 or 144 <= f < 152) and (f // 3) % 4 != 3
    poses = {"lid": Pose(pitch=-lid_angle(f) ), "disc": disc_at(f), "power_light": Pose() if on else Pose(scale=HIDDEN), "cd_light": Pose() if reading else Pose(scale=HIDDEN)}
    for name, frames in PRESSES.items():
        poses[name] = Pose(z=-1.8 * max(tap(f, f0) for f0 in frames))
    pitch = roll = 0.0
    for f0, f1, a, b in ROCKS:
        t = smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f1, f1 + 4)))
        pitch, roll = pitch + a * t, roll + b * t
    poses["round_pad"] = Pose(pitch=pitch, roll=roll)
    return poses


# ---- Main --------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "cd32_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    cover = lid(m)
    everything = deck(m) + front(m) + sides(m) + base(m) + right(m) + sockets(m) + cord(m)
    still = gamepad(m)
    for part in still:
        part.data.transform(PAD)
    everything += still
    parts = {"disc": disc(m), "power_light": lens(m["case"], L.LENS["power"], "light_green", 0.62), "cd_light": lens(m["case"], L.LENS["cd"], "light_yellow", 0.62)}
    for name, (part, at) in dict(round_pad=round_pad(m), **{name: key(m, name) for name in L.KEYS}).items():
        part.data.transform(PAD.to_3x3().to_4x4())
        parts[name] = (part, PAD @ at)
    for name, (part, where) in parts.items():
        part.name, part.location = name, where
    bare = ("disc", "power_light", "cd_light")
    resting = [spec[0] for name, spec in parts.items() if name not in bare]
    shade(everything + resting + cover, everything + resting + cover, reach=26.0, strength=0.55, rays=56, ground=0.0)
    shade([parts[name][0] for name in bare], [], strength=0.0)
    lit(everything + resting + cover)
    y, z = L.LID["hinge"]
    hinged = join(cover, "lid")
    hinged.data.transform(Matrix.Translation((0.0, -y, -z)))
    parts = {"lid": (hinged, Vector((0.0, y, z))), **parts}
    finish("amigacd32", join(everything, "amigacd32"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "Amiga CD32", shaded=True)


if __name__ == "__main__":
    main()
