"""The console theme's Atomiswave card (godot/themes/console/models/systems/atomiswave.glb): Sammy's Atomiswave SD cabinet running the board.

atomiswave_layout.py has the cabinet's measurements and the clip's timing, atomiswave_print.py draws the printing, candy.py builds what this cabinet and the
Astro City share, and arcade_kit.py and its two companions what the arcade cabinets do. The body is a stack of plans from the floor up: a flat front with its
doors, the white front that bows out round the black glass, the speakers, the hood with the lit sign in it, and the back, which folds in, out and in again
on its way down. On it are the control panel for one player with Sammy's card reader, the sides' art and the bracket for a card on top.

The tube is the material `video`: while the card is focused the launcher plays videos/atomiswave.mp4 there, drawn by atomiswave_video.py, starting it again
each time the clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the stick, its first
three buttons, START and the coin. The `focused` clip (12 s, looping): a coin drops into the slot, START is pressed, and the commando on the screen follows
the stick and the buttons; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/atomiswave_print.py artifacts/made-up-games artifacts/console-paintings artifacts/atomiswave
    blender -b --factory-startup --python tools/console-models/atomiswave.py -- artifacts/atomiswave godot/themes/console/models/systems/atomiswave.glb
    python tools/console-models/atomiswave_video.py artifacts/made-up-games artifacts/console-paintings godot/themes/console/videos/atomiswave.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atomiswave_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from arcade_kit_build import bevelled, smoothed  # noqa: E402
from big_blue import up_slope  # noqa: E402
from candy import FACING, Candy  # noqa: E402
from mega_drive_cartridge import box, prism_x  # noqa: E402

TURN = (-35.0, 13.0)      # degrees about the vertical (the cabinet's right side comes towards the viewer) and the horizontal (seen a little from above)
P = Candy(L)


def body(m):
    """The body, and what's printed on it: the front from the panel to the hood, the doors, the sides and the back."""
    shell = P.body(m)
    front = P.view("front", up_slope(L.MONITOR))
    paint(shell, m["case"], front, lambda c, n, kind: n.y < -0.4 and 600.0 < c.z < 1289.0 and abs(c.x) < 322.0 and kind == "case")
    paint(shell, m["gloss"], front, lambda c, n, kind: n.y < -0.4 and L.MONITOR[0][1] < c.z < L.MONITOR[1][1] and abs(c.x) < 322.0 and kind == "case")
    paint(shell, m["case"], P.view("doors", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9 and c.z < 600.0 and kind == "case")
    paint(shell, m["case"], P.view("back", lambda co: (-co.x, co.z)), lambda c, n, kind: n.y > 0.5)
    for side, name in ((1, "right"), (-1, "left")):
        paint(shell, m["case"], P.view(f"side_{name}", lambda co, side=side: (side * co.y, co.z)), lambda c, n, kind, side=side: c.x * side > L.SIDE - 1.0 and n.x * side > 0.99 and c.y > L.SEAM[0][0] - 1.0)
    return smoothed(shell, 32.0)


def reader(m):
    """Sammy's card reader: a wedge of cast zinc, its card's slot towards the stick."""
    (x0, x1), (v0, v1), (h0, h1) = L.READER["x"], L.READER["v"], L.READER["high"]
    part = solid("reader", [[(x0, v, -2.0), (x1, v, -2.0), (x1, v, h1), (x0, v, h0)] for v in (v0, v1)], m["metal"])
    P.plain(bevelled(part, 2.0), m["metal"], "zincside")
    paint(part, m["metal"], P.view("reader", lambda co: (co.x, co.y)), lambda c, n, kind: n.z > 0.8)
    return P.laid(part)


def sign(m):
    """The lit sign, bowed as the hood it's let into is, and a little out of it."""
    (y, z0), (_, z1) = L.MARQUEE
    xs = [304.0 * (k / 6 - 1) for k in range(13)]
    rings = [[(x, y - L.bulge(x, 1364.0) - out, z) for z, row in ((z0, xs), (z1, xs[::-1])) for x in row] for out in (-6.0, 2.5)]
    part = P.plain(solid("sign", rings, m["lit"]), m["lit"], "white")
    paint(part, m["lit"], P.view("sign", lambda co: (co.x, co.z - z0)), lambda c, n, kind: n.y < -0.5)
    return smoothed(part, 30.0)


def set_(m):
    """The set: its solids, its lit parts, and what makes the parts that move."""
    solids = [body(m), P.plain(prism_x("apron", L.APRON, -L.APRON_HALF, L.APRON_HALF, m["case"]), m["case"], "flank")] + P.panel(m)
    solids += P.controls(m, dict(p1="green"), "orange", 3, players=("p1",))
    solids += [P.laid(P.rod("plug", (*L.PLUG, 0.0), 15.5, 2.5, m["gloss"], "plug", n=20)), reader(m)]
    solids.append(P.plain(box("bracket", *L.BRACKET, m["case"]), m["case"], "white"))
    solids += [P.rod("lock", (x, L.FACE[0][0], z), 9.0, 6.0, m["metal"], "steel", FACING) for x, z in L.LOCKS]
    solids += [P.wheel(m, side * x, y) for x, y in L.FEET for side in (-1, 1)]
    return solids, [sign(m), P.tube_at(m)], lambda m: P.players(m, "green", "orange", ("shoot", "leap", "bomb"))


def timeline(f):
    """The clip at frame f: the coin, START, and the stick and buttons the commando on the screen answers."""
    return P.poses(f, dict(start=[L.START], shoot=L.SHOTS, leap=L.LEAPS, bomb=L.BOMBS))


if __name__ == "__main__":
    P.card("atomiswave", "Atomiswave", TURN, set_, timeline)
