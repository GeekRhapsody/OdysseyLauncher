"""The console theme's ST-V card (godot/themes/console/models/systems/stv.glb): Sega's Astro City cabinet running the board.

stv_layout.py has the cabinet's measurements and the clip's timing, stv_print.py draws the printing, candy.py builds what this cabinet and the Atomiswave SD
share, and arcade_kit.py and its two companions what the arcade cabinets do. The body is a stack of plans from the floor up: a flat front with its doors, the
white front that bows out round the monitor's black one, the strip down each side with the cabinet's name, and the narrower body behind; on it sits the head,
another stack, with the black sign that bows out of it and the green strip deep under its hood, both lit. The control panel stands out in front on its
moulding.

The tube is the material `video`: while the card is focused the launcher plays videos/stv.mp4 there, drawn by stv_video.py, starting it again each time the
clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, as on the cover of Sega's flyer, then the model spec's fit) holding the set, and in it the
1P stick, its first two buttons, 1P START and the coin. The `focused` clip (12 s, looping): a coin drops into the slot, START is pressed, and the pairs of
jewels on the screen follow the stick and the buttons; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/stv_print.py artifacts/made-up-games artifacts/stv
    blender -b --factory-startup --python tools/console-models/stv.py -- artifacts/stv godot/themes/console/models/systems/stv.glb
    python tools/console-models/stv_video.py artifacts/made-up-games godot/themes/console/videos/stv.mp4
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stv_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from arcade_kit_build import diced, smoothed  # noqa: E402
from big_blue import up_slope  # noqa: E402
from candy import FACING, Candy  # noqa: E402
from mega_drive_cartridge import prism_x  # noqa: E402
from model3_layout import lean  # noqa: E402

TURN = (-34.0, 12.0)     # degrees about the vertical (the cabinet's right side comes towards the viewer) and the horizontal (seen a little from above)
P = Candy(L)


def on_front(co):
    """Where a corner of the monitor's front is on its print: across and up its slope, as if it didn't bow at its edges, and as it does round the hole."""
    (s0, s1), (x, s) = L.OPENING["s"], up_slope(L.MONITOR)(co)
    near = min(1.0, max(0.0, (s0 - 14.0 - s) / (s0 - 14.0), (s - s1 - 14.0) / (L.LONG - s1 - 14.0)))
    return x, s + L.bulge(co.x, co.z) * math.sin(math.radians(lean(L.MONITOR))) * near


def on_sign(co):
    """And where a corner of the sign is, which bows all the way up."""
    return co.x, up_slope(L.SIGN)(co)[1] + L.swell(co.x, co.z) * math.sin(math.radians(lean(L.SIGN)))


def body(m):
    """The body, and what's printed on it: the monitor's front, the doors, the strip down each side and the back."""
    shell = P.body(m)
    paint(shell, m["gloss"], P.view("front", on_front), lambda c, n, kind: n.y < -0.4 and L.MONITOR[0][1] < c.z < L.NECK and abs(c.x) < 322.0 and kind == "case")
    paint(shell, m["case"], P.view("doors", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9 and c.z < 560.0 and kind == "case")
    backed(shell, m)
    for side, name in ((1, "right"), (-1, "left")):
        paint(shell, m["case"], P.view(f"side_{name}", lambda co, side=side: (side * co.y, co.z)), lambda c, n, kind, side=side: c.x * side > L.SIDE - 1.0 and n.x * side > 0.99)
    return smoothed(shell, 32.0)


def backed(part, m):
    paint(part, m["case"], P.view("back", lambda co: (-co.x, co.z)), lambda c, n, kind: n.y > 0.5 and abs(c.x) < 330.0)


def head(m):
    """The head, with the lit sign and the lit strip within it."""
    shell = solid("head", [[(x, y, z) for x, y in half + [(-x, y) for x, y in reversed(half[1:])]] for z, half in ((z, L.head_plan(z)) for z in L.HEAD_STATIONS)], m["case"])
    diced(shell, 75.0, "x")
    P.plain(shell, m["case"], "white")
    P.plain(shell, m["case"], "flank", lambda c, n, kind: abs(n.x) > 0.55)
    backed(shell, m)
    for name, slope, place in (("sign", L.SIGN, on_sign), ("strip", L.LAMP, up_slope(L.LAMP))):
        low, high = slope[0][1], slope[1][1]
        paint(shell, m["lit"], P.view(name, place), lambda c, n, kind, low=low, high=high: n.y < -0.3 and low < c.z < high and abs(c.x) < L.along(L.INNER, c.z) - 0.5)
    return smoothed(shell, 32.0)


def set_(m):
    """The set: its solids, its lit parts, and what makes the parts that move."""
    solids = [body(m), head(m), P.plain(prism_x("apron", L.APRON, -L.APRON_HALF, L.APRON_HALF, m["case"]), m["case"], "white")] + P.panel(m, slot="steel")
    solids += [smoothed(P.plain(prism_x("gusset", L.GUSSET, *sorted(side * x for x in L.GUSSETS), m["case"]), m["case"], "white"), 32.0) for side in (-1, 1)]
    solids += P.controls(m, dict(p1="green", p2="pink"), "yellow", 2)
    solids.append(P.plain(diced(prism_x("kick", L.KICK, -L.KICK_HALF, L.KICK_HALF, m["metal"]), 80.0, "x"), m["metal"], "steel"))
    solids += [P.rod("lock", (x, L.FACE[0][0], z), 8.5, 6.0, m["metal"], "steel", FACING) for x, z in L.LOCKS]
    solids += [P.wheel(m, side * x, y) for x, y in L.WHEELS for side in (-1, 1)]
    return solids, [P.tube_at(m)], lambda m: P.players(m, "green", "yellow", ("turn", "back"))


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and buttons the falling jewels on the screen answer."""
    return P.poses(f, dict(start=[L.START], turn=L.taps(0), back=L.taps(1)))


if __name__ == "__main__":
    P.card("stv", "ST-V", TURN, set_, timeline)
