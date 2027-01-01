"""The console theme's Type X card (godot/themes/console/models/systems/type-x.glb): Taito's Vewlix F cabinet, the red one, running the board.

typex_layout.py has the cabinet's measurements and the clip's timing, typex_print.py draws the printing, and candy.py, big_blue.py and arcade_kit.py with
its two companions build what the arcade cabinets share. The cabinet is two white columns with steel joints, bent at the waist and meeting in an arch over the
clear red title panel; between them the black front with its flat 32-inch screen and four speakers; a black body behind, the box with the doors, two steel feet,
and the control panel for one player between its white end pieces, with its lit instructions.

The screen is the material `video`: while the card is focused the launcher plays videos/type-x.mp4 there, drawn by typex_video.py, starting it again each
time the clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the stick, three of its
buttons, START and the coin. The `focused` clip (12 s, looping): a coin drops into the slot, START is pressed, and the fighter on the screen follows the stick
and the buttons; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/typex_print.py artifacts/made-up-games artifacts/console-paintings artifacts/typex
    blender -b --factory-startup --python tools/console-models/typex.py -- artifacts/typex godot/themes/console/models/systems/type-x.glb
    python tools/console-models/typex_video.py artifacts/made-up-games artifacts/console-paintings godot/themes/console/videos/type-x.mp4
"""

import math
import os
import sys

from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import typex_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from arcade_kit_build import bevelled, diced, smoothed, trimmed  # noqa: E402
from big_blue import up_slope  # noqa: E402
from candy import FACING, Candy  # noqa: E402
from mega_drive_cartridge import boolean, box, material, prism_x  # noqa: E402
from model3_layout import along, lean, up  # noqa: E402
from relief import lathe  # noqa: E402

TURN = (-36.0, 12.0)      # degrees about the vertical (the cabinet's right side comes towards the viewer) and the horizontal (seen a little from above)
P = Candy(L)


def heights(low, high, step=130.0):
    """The heights to cut a column at, so that the baked shade can change along it."""
    n = max(1, math.ceil((high - low) / step))
    return [low + (high - low) * k / n for k in range(n + 1)]


def cut(z, side):
    """A column's level cut at the height z, on a side: its inner side, its front, its corner and its back."""
    nose, corner, behind = (along(edge, z) for edge in (L.NOSE, L.CORNER, L.BEHIND))
    return [(side * x, y, z) for x, y in ((L.INSIDE, nose + 42.0), (L.INSIDE, nose + 13.0), (L.EDGE, nose), (L.SIDE, corner), (L.SIDE, behind), (L.INSIDE, behind))]


def columns(m):
    """The white columns with the stripes printed down their sides, and the steel joints between their pieces."""
    parts = []
    for side, name in ((1, "right"), (-1, "left")):
        for low, high in ((L.FOOT, L.WAIST), (L.LOW_JOINT, L.HIGH_JOINT)):
            part = P.plain(solid("column", [cut(z, side) for z in heights(low, high)], m["case"]), m["case"], "white")
            paint(part, m["case"], P.view(f"side_{name}", lambda co, side=side: (side * co.y, co.z)), lambda c, n, kind, side=side: n.x * side > 0.9)
            parts.append(smoothed(part, 20.0))
        for low, high in ((L.WAIST, L.LOW_JOINT), (L.HIGH_JOINT, L.ARCH)):
            part = P.plain(solid("joint", [cut(z, side) for z in (low, high)], m["metal"]), m["metal"], "steel")
            parts.append(smoothed(P.plain(part, m["metal"], "steelside", lambda c, n, kind, side=side: n.x * side > 0.9), 20.0))
    return parts


def arch(m):
    """The white arch over the title panel, the columns' own cut carried round two corners."""
    middle = L.HIGH - L.ROUND
    path = [(L.SIDE - L.ROUND, middle, math.radians(a)) for a in range(0, 91, 9)]                      # from the right joint up and round, as (centre, angle)
    stations = [(None, L.ARCH), (None, (L.ARCH + middle) / 2)] + path
    thick, face = L.SIDE - L.INSIDE, L.SIDE - L.EDGE

    def ring(station, side):
        def at(out):                                                            # a point so far in from the arch's outer edge
            if station[0] is None:
                return L.SIDE - out, station[1]
            cx, cz, a = station
            r = L.ROUND - out
            return cx + r * math.cos(a), cz + r * math.sin(a)
        points = []
        for out, edge, more in ((thick, L.NOSE, 42.0), (thick, L.NOSE, 13.0), (face, L.NOSE, 0.0), (0.0, L.CORNER, 0.0), (0.0, L.BEHIND, 0.0), (thick, L.BEHIND, 0.0)):
            x, z = at(out)
            points.append((side * x, along(edge, z) + more, z))
        return points
    rings = [ring(s, 1) for s in stations] + [ring(s, -1) for s in reversed(stations)]
    part = P.plain(solid("arch", rings, m["case"]), m["case"], "white")
    P.plain(part, m["case"], "side", lambda c, n, kind: abs(n.x) > 0.8 and abs(c.x) > L.SIDE - 20.0)
    return smoothed(part, 24.0)


def body(m):
    """The black body behind the columns, bent as they are and round at its top, its back printed."""
    middle, r = L.HIGH - L.ROUND, L.ROUND - 7.0
    zs = [50.0] + heights(192.0, L.WAIST, 150.0) + heights(L.WAIST, 1217.0, 150.0)[1:] + [1400.0, middle] + [middle + r * math.sin(math.radians(a)) for a in (15, 30, 45, 60, 75, 90)]
    rings = []
    for z in zs:
        half = L.BODY_HALF if z <= middle else L.SIDE - L.ROUND + math.sqrt(max(0.0, r * r - (z - middle) ** 2))
        back = along(L.BACK, z)
        front = min(along(L.NOSE, max(z, L.FOOT)) + (60.0 if z > L.WAIST else 40.0), back - 24.0)
        rings.append([(-half, front, z), (half, front, z), (half, back, z), (-half, back, z)])
    part = diced(solid("body", rings, m["case"]), 110.0, "x")
    P.plain(part, m["case"], "body")
    P.plain(part, m["case"], "flank", lambda c, n, kind: abs(n.x) > 0.8)
    paint(part, m["case"], P.view("back", lambda co: (-co.x, co.z)), lambda c, n, kind: n.y > 0.5)
    return smoothed(part, 30.0)


def front(m):
    """The black front in its slope, with the screen let into it. It's as rough as what's lit, or the launcher's sky would turn it blue."""
    a = math.radians(lean(L.MONITOR))
    (s0, s1), out = L.FACE["s"], L.FACE["out"]
    face = solid("face", [[(x, *up(L.MONITOR, s, o)) for x, s in ((-L.INSIDE, s0), (L.INSIDE, s0), (L.INSIDE, s1), (-L.INSIDE, s1))] for o in (out - 30.0, out)], m["case"])
    P.plain(diced(face, 90.0, "xz"), m["case"], "body")
    paint(face, m["lit"], P.view("front", up_slope(L.MONITOR)), lambda c, n, kind: -n.y * math.cos(a) + n.z * math.sin(a) > 0.9)
    (x, (s0, s1)) = L.OPENING["x"], L.OPENING["s"]
    rings = [[(p, *up(L.MONITOR, s, o)) for p, s in ((-x, s0), (x, s0), (x, s1), (-x, s1))] for o in (20.0, -60.0)]
    boolean(face, solid("opening", rings, material("cut", "#FFFFFF", 0.9)))
    return trimmed(P.plain(face, m["lit"], "well", lambda c, n, kind: kind == "cut"))


def title(m):
    """The clear red title panel behind the arch. It has no lamp: Taito's flyer sells a lit one apart."""
    (z0, z1), y = L.TITLE["z"], L.TITLE["y"]
    part = P.plain(box("title", -L.INSIDE - 2.0, L.INSIDE + 2.0, y, y + 8.0, z0, z1, m["case"]), m["case"], "well")
    paint(part, m["case"], P.view("title", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    return part


def panel(m):
    """The control panel: its black slab with the red overlay, its two white end pieces, the lids behind and the coin's slot."""
    slab = diced(prism_x("panel", [(v, out) for v, out in L.SLAB], -362.0, 362.0, m["case"]), 70.0, "xy")
    P.plain(slab, m["case"], "panel")
    paint(slab, m["case"], P.view("panel", lambda co: (co.x, co.y)), lambda c, n, kind: n.z > 0.95)
    parts = [P.laid(smoothed(slab, 30.0))]
    for x0, x1, v0, v1 in L.COVERS:
        high = L.COVER_HIGH
        lid = solid("lid", [[(x0, v0, -2.0), (x1, v0, -2.0), (x1, v1, -2.0), (x0, v1, -2.0)], [(x0 + 1.0, v0 + 9.0, high), (x1 - 1.0, v0 + 9.0, high), (x1 - 1.0, v1, high), (x0 + 1.0, v1, high)]], m["case"])
        parts.append(P.laid(P.plain(diced(bevelled(lid, 2.0), 70.0, "x"), m["case"], "lid")))
    x0, x1, v0, v1 = L.COIN["plate"]
    parts.append(P.laid(P.plain(bevelled(box("plate", x0, x1, v0, v1, -2.0, L.COIN["high"], m["metal"]), 1.6), m["metal"], "slot")))
    (x, v), (wide, far) = L.COIN["at"], L.COIN["slot"]
    parts.append(P.laid(P.plain(box("gap", x - wide / 2, x + wide / 2, v - far / 2, v + far / 2, 0.0, L.COIN["high"] + 0.4, m["metal"]), m["metal"], "black")))
    for side in (-1, 1):
        rings = [[(side * x, y + by * k, z + bz * k) for (y, z), (by, bz) in zip(L.CAP, L.CAP_BEVEL)] for x, k in L.CAP_X]
        end = P.plain(diced(solid("end", rings, m["case"]), 90.0, "y"), m["case"], "white")
        P.plain(end, m["case"], "side", lambda c, n, kind: abs(n.x) > 0.95)
        parts.append(smoothed(end, 14.0))
        pill = box("pill", *sorted((side * (L.SIDE - 1.0), side * (L.SIDE + 0.8))), 290.0, 350.0, 669.0, 684.0, m["case"])
        P.plain(pill, m["case"], "white")
        at = (lambda co: (co.y - 290.0, co.z - 669.0)) if side > 0 else (lambda co: (350.0 - co.y, co.z - 669.0))
        paint(pill, m["case"], P.view("pill", at), lambda c, n, kind, side=side: n.x * side > 0.9)
        parts.append(pill)
    return parts


def strip(m):
    """The instructions, lit from under."""
    x0, x1, v0, v1 = L.STRIP
    part = P.plain(box("strip", x0, x1, v0, v1, -3.0, 1.2, m["lit"]), m["lit"], "well")
    paint(part, m["lit"], P.view("strip", lambda co: (co.x, co.y)), lambda c, n, kind: n.z > 0.9)
    return P.laid(part)


def under(m):
    """The box with the doors, the shelf behind the panel, and the steel feet."""
    shell = solid("box", [[(x, y, z) for x, y in L.BOX] for z in heights(*L.BOX_Z, 150.0)], m["case"])
    P.plain(diced(shell, 90.0, "x"), m["case"], "body")
    paint(shell, m["case"], P.view("doors", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
    shelf = P.plain(box("shelf", -L.INSIDE, L.INSIDE, *L.SHELF["y"], *L.SHELF["z"], m["case"]), m["case"], "body")
    parts = [shell, shelf]
    (x0, x1), (y0, y1), (z0, z1) = L.BARS["x"], L.BARS["y"], L.BARS["z"]
    r = (x1 - x0) / 2
    for side in (-1, 1):
        outline = [(side * (x0 + r + r * math.cos(math.radians(a))), y0 + r * 0.6 * (1 - math.sin(math.radians(-a)))) for a in range(-180, 1, 20)]
        outline += [(side * x1, y1), (side * x0, y1)]
        bar = P.plain(bevelled(solid("bar", [[(x, y, z) for x, y in outline] for z in (z0, z1)], m["metal"]), 1.5), m["metal"], "bar")
        parts.append(smoothed(bar, 30.0))
        for x, y in L.FEET:
            foot = lathe("foot", [(25.0, 0.0), (25.0, 6.0), (17.0, 14.0), (9.0, 17.0), (9.0, 54.0), (0.0, 54.0)], m["metal"], 18)
            foot.data.transform(Matrix.Translation((side * x, y, 0.0)))
            parts.append(smoothed(P.plain(foot, m["metal"], "chrome")))
    parts += [P.rod("lock", (x, L.BOX[0][1], z), 9.5, 8.0, m["metal"], "chrome", FACING) for x, z in L.LOCKS]
    return parts


def set_(m):
    """The set: its solids, its lit parts, and what makes the parts that move."""
    solids = columns(m) + [arch(m), body(m), front(m), title(m)] + panel(m) + under(m)
    solids += P.controls(m, dict(p1="cream"), "cream", 3, players=("p1",))
    for x, v in L.PLUGS:
        solids += [P.laid(P.rim(m, x, v, L.BUTTONS["rim"], "creamrim")), P.laid(P.rod("plug", (x, v, 0.0), 15.6, 4.2, m["gloss"], "plug", n=20))]
    return solids, [strip(m), P.tube_at(m)], lambda m: P.players(m, "cream", "cream", ("jab", "heavy", "kick"))


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and buttons the fighter on the screen answers."""
    return P.poses(f, dict(start=[L.START], jab=L.JABS, heavy=L.HEAVIES, kick=L.KICKS))


if __name__ == "__main__":
    P.card("typex", "Type X", TURN, set_, timeline)
