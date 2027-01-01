"""The console theme's PC Arcade Systems card (godot/themes/console/models/systems/pcarcade.glb): Sega's Lindbergh Universal cabinet, running a music game.

pcarcade_layout.py has the cabinet's measurements and the clip's timing, pcarcade_print.py draws the printing, and candy.py, big_blue.py and arcade_kit.py with
its two companions build what the arcade cabinets share. The cabinet is a flat widescreen monitor in an aluminium frame, an amber lamp over its picture and a
plate with four speakers across its foot; the lit board leaning over it; the post that holds it up behind a low black box with a bright strip down each side; and
the control panel for one player, with its aluminium front edge, its lit instructions and, standing on it, the ribbed unit with the card reader and the coin's
slot.

The screen is the material `video`: while the card is focused the launcher plays videos/pcarcade.mp4 there, drawn by pcarcade_video.py, starting it again each
time the clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, then the model spec's fit) holding the set, and in it the stick, the three
buttons, START and the coin. The `focused` clip (12 s, looping): a coin goes into the slot, START is pressed, and the stick and the buttons play each note as it
reaches its ring on the screen; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/pcarcade_print.py artifacts/made-up-games artifacts/console-paintings artifacts/pcarcade
    blender -b --factory-startup --python tools/console-models/pcarcade.py -- artifacts/pcarcade godot/themes/console/models/systems/pcarcade.glb
    python tools/console-models/pcarcade_video.py artifacts/made-up-games artifacts/console-paintings godot/themes/console/videos/pcarcade.mp4
"""

import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcarcade_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from arcade_kit_build import bevelled, diced, dropped, smoothed, trimmed  # noqa: E402
from big_blue import up_slope  # noqa: E402
from candy import Candy  # noqa: E402
from mega_drive_cartridge import boolean, box, material, prism_x  # noqa: E402
from model3_layout import lean, up  # noqa: E402
from relief import lathe  # noqa: E402

TURN = (-34.0, 12.0)      # degrees about the vertical (the cabinet's right side comes towards the viewer) and the horizontal (seen a little from above)
P = Candy(L)


def faces(slope):
    """Which faces look out of a slope."""
    a = math.radians(lean(slope))
    return lambda c, n, kind: -n.y * math.cos(a) + n.z * math.sin(a) > 0.9


def slab(name, slope, x, s, out, thick, mat):
    """A flat piece in a slope's frame: x and s its edges, out how far out of it its front is."""
    return solid(name, [[(a, *up(slope, b, o)) for a, b in ((x[0], s[0]), (x[1], s[0]), (x[1], s[1]), (x[0], s[1]))] for o in (out - thick, out)], mat)


def turned(slope, x, s, out=0.0):
    """Where a part goes that was built standing up, so that it stands out of a slope at (x, s)."""
    return Matrix.Translation((x, *up(slope, s, out))) @ Matrix.Rotation(math.radians(90.0 - lean(slope)), 4, "X")


def monitor(m):
    """The monitor: its aluminium uprights, the black front with the screen let into it, the speakers' plate, and the black backing and cover behind."""
    parts = []
    s0, s1 = L.FRAME["s"]
    x0, deep = L.FRAME["inside"], L.FRAME["deep"]
    for side in (-1, 1):                                                       # a drawn section: a rounded outer edge and a shallow step along it
        section = [(x0, -deep), (x0, -1.0), (x0 + 3.0, 1.5), (x0 + 15.0, 2.0), (x0 + 17.0, 0.0), (x0 + 30.0, -1.0), (x0 + 38.0, -5.0), (L.SIDE, -14.0), (L.SIDE, -deep)]
        rings = [[(side * x, *up(L.MONITOR, s, o)) for x, o in section] for s in (s0 + (s1 - s0) * k / 5 for k in range(6))]
        part = P.plain(solid("upright", rings, m["metal"]), m["metal"], "rail")
        parts.append(smoothed(P.plain(part, m["metal"], "edge", lambda c, n, kind: abs(n.x) > 0.9), 35.0))
    hood = bevelled(slab("hood", L.MONITOR, (-L.SIDE, L.SIDE), L.HOOD["s"], L.HOOD["out"], 60.0, m["case"]), 2.5)
    parts.append(P.plain(hood, m["case"], "body"))
    glass = P.plain(diced(slab("glass", L.MONITOR, (-x0 - 1.0, x0 + 1.0), L.GLASS["s"], L.GLASS["out"], 30.0, m["case"]), 90.0, "xz"), m["case"], "body")
    paint(glass, m["lit"], P.view("glass", up_slope(L.MONITOR)), faces(L.MONITOR))                                       # as rough as what's lit, or the launcher's sky would turn it blue
    boolean(glass, slab("opening", L.MONITOR, (-L.OPENING["x"], L.OPENING["x"]), L.OPENING["s"], 20.0, 80.0, material("cut", "#FFFFFF", 0.9)))
    parts.append(trimmed(P.plain(glass, m["lit"], "well", lambda c, n, kind: kind == "cut")))
    bar = bevelled(slab("bar", L.MONITOR, (-L.SIDE, L.SIDE), L.BAR["s"], L.BAR["out"], L.BAR["deep"], m["metal"]), 2.0)
    P.plain(diced(bar, 90.0, "x"), m["metal"], "edge")
    paint(bar, m["metal"], P.view("bar", up_slope(L.MONITOR)), faces(L.MONITOR))
    parts.append(bar)
    backing = bevelled(slab("backing", L.MONITOR, (2.0 - L.SIDE, L.SIDE - 2.0), L.BACKING["s"], L.BACKING["out"], L.BACKING["deep"], m["case"]), 6.0)
    parts.append(P.plain(backing, m["case"], "flank"))
    cover = P.plain(diced(bevelled(prism_x("cover", L.COVER, -L.COVER_HALF, L.COVER_HALF, m["case"]), 14.0), 120.0, "xz"), m["case"], "body")
    P.plain(cover, m["case"], "flank", lambda c, n, kind: abs(n.x) > 0.8)
    paint(cover, m["case"], P.view("back", lambda co: (-co.x, co.z)), lambda c, n, kind: n.y > 0.9)
    parts.append(smoothed(cover, 30.0))
    return parts


def board(m):
    """The lit board on top: its picture, its clear rim, its bolts, and the stays that hold it from behind."""
    r, half, high = L.CORNER, L.BOARD_HALF, L.BOARD_HIGH
    outline = [(cx + r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a))) for cx, cz, a0 in ((half - r, r, -90), (half - r, high - r, 0), (r - half, high - r, 90), (r - half, r, 180)) for a in range(a0, a0 + 91, 30)]
    sheet = P.plain(solid("board", [[(x, *up(L.BOARD, s, o)) for x, s in outline] for o in (-7.0, 0.0)], m["lit"]), m["lit"], "rim")
    P.plain(sheet, m["case"], "body", lambda c, n, kind: n.y > 0.8)
    paint(sheet, m["lit"], P.view("board", up_slope(L.BOARD)), faces(L.BOARD))
    stays = [P.plain(prism_x("stay", L.STAYS, *sorted((side * 250.0, side * 266.0)), m["case"]), m["case"], "flank") for side in (-1, 1)]
    bolts = []
    for x, s in L.BOLTS:
        bolt = lathe("bolt", [(6.5, -1.0), (6.5, 2.0), (4.5, 4.0), (0.0, 4.6)], m["metal"], 12)
        bolt.data.transform(turned(L.BOARD, x, s))
        bolts.append(smoothed(P.plain(bolt, m["metal"], "chrome")))
    return sheet, stays + bolts


def lamp(m):
    """The amber lamp's window over the picture."""
    part = P.plain(slab("lamp", L.MONITOR, (-L.LAMP["x"], L.LAMP["x"]), L.LAMP["s"], L.LAMP["out"], 8.0, m["lit"]), m["lit"], "well")
    paint(part, m["lit"], P.view("lamp", up_slope(L.MONITOR)), faces(L.MONITOR))
    return part


def unit(m):
    """The ribbed unit with the card reader and the coin's slot, and the post behind it that holds the monitor up."""
    shell = P.plain(diced(prism_x("unit", L.UNIT_SIDE, -L.UNIT_HALF, L.UNIT_HALF, m["case"]), 90.0, "x"), m["case"], "body")
    P.plain(shell, m["case"], "flank", lambda c, n, kind: abs(n.x) > 0.9)
    paint(shell, m["metal"], P.view("unit", up_slope(L.UNIT)), faces(L.UNIT))
    parts = [shell]
    x0, x1, s0, s1 = L.COIN["plate"]
    high = L.COIN["high"]
    parts.append(P.plain(bevelled(slab("plate", L.UNIT, (x0, x1), (s0, s1), high, high + 3.0, m["case"]), 1.6), m["case"], "slot"))
    (x, s), (wide, far) = L.COIN["at"], L.COIN["slot"]
    parts.append(P.plain(slab("gap", L.UNIT, (x - wide / 2, x + wide / 2), (s - far / 2, s + far / 2), high + 0.5, high, m["case"]), m["case"], "well"))
    knob = lathe("return", [(7.5, -1.0), (7.5, 5.0), (5.5, 7.0), (0.0, 7.4)], m["metal"], 16)
    knob.data.transform(turned(L.UNIT, *L.BUTTON))
    parts.append(smoothed(P.plain(knob, m["metal"], "chrome")))
    parts.append(P.plain(diced(box("post", -L.POST["x"], L.POST["x"], *L.POST["y"], *L.POST["z"], m["case"]), 90.0, "xz"), m["case"], "body"))
    x0, x1, y0, y1 = L.RAIL
    parts += [P.plain(box("rail", *sorted((side * x0, side * x1)), y0, y1, 600.0, 760.0, m["metal"]), m["metal"], "trim") for side in (-1, 1)]
    return parts


def panel(m):
    """The control panel: its black slab, printed, with its raised back edge, and the aluminium rail along its front between two black ends."""
    top = P.plain(diced(prism_x("panel", L.SLAB, -L.SIDE, L.SIDE, m["case"]), 80.0, "xy"), m["case"], "panel")
    P.plain(top, m["case"], "flank", lambda c, n, kind: abs(n.x) > 0.9)
    paint(top, m["case"], P.view("panel", lambda co: (co.x, co.y)), lambda c, n, kind: n.z > 0.95)
    nose = P.plain(diced(prism_x("nose", L.NOSE, -L.NOSE_HALF, L.NOSE_HALF, m["metal"]), 100.0, "x"), m["metal"], "rail")
    parts = [top, smoothed(nose, 40.0)]
    for side in (-1, 1):
        parts.append(smoothed(P.plain(prism_x("end", L.NOSE, *sorted((side * L.NOSE_HALF, side * L.SIDE)), m["case"]), m["case"], "flank"), 40.0))
    half, back, high = L.WALL
    parts.append(P.plain(bevelled(box("wall", -L.SIDE, L.SIDE, back - 22.0, back, -40.0, high, m["case"]), 5.0, segments=2), m["case"], "flank"))
    parts += [P.plain(bevelled(box("edge", *sorted((side * half, side * L.SIDE)), 283.0, back - 20.0, -10.0, 5.0, m["case"]), 4.0), m["case"], "flank") for side in (-1, 1)]
    return [P.laid(part) for part in parts]


def strip(m):
    """The instructions, lit from under."""
    x0, x1, v0, v1 = L.STRIP
    part = P.plain(box("strip", x0, x1, v0, v1, -3.0, 1.2, m["lit"]), m["lit"], "well")
    paint(part, m["lit"], P.view("strip", lambda co: (co.x, co.y)), lambda c, n, kind: n.z > 0.9)
    return P.laid(part)


def under(m):
    """The low box: its leaning face with the doors, its flanks with their bright strips, its legs and its castors."""
    rings = [[(x, y, z) for y, z in side] for x, side in ((-L.SIDE, L.FLANK), (-L.FULL_HALF, L.FULL), (L.FULL_HALF, L.FULL), (L.SIDE, L.FLANK))]
    shell = P.plain(diced(solid("box", rings, m["case"]), 100.0, "xz"), m["case"], "body")
    P.plain(shell, m["case"], "flank", lambda c, n, kind: abs(n.x) > 0.5)
    paint(shell, m["lit"], P.view("doors", up_slope(L.FRONT)), faces(L.FRONT))                   # rough, as the monitor's front is
    parts = [smoothed(shell, 20.0)]
    for side in (-1, 1):
        trim = bevelled(prism_x("trim", L.TRIM, *sorted((side * (L.SIDE - 3.0), side * (L.SIDE + 2.0))), m["metal"]), 1.5)
        parts.append(P.plain(trim, m["metal"], "trim"))
        for x, y in L.LEGS:
            leg = lathe("leg", [(22.0, 0.0), (22.0, 5.0), (15.0, 12.0), (8.0, 15.0), (8.0, 84.0), (0.0, 84.0)], m["metal"], 16)
            leg.data.transform(Matrix.Translation((side * x, y, 0.0)))
            parts.append(smoothed(P.plain(leg, m["metal"], "chrome")))
        for x, y in L.CASTORS:
            parts += [P.wheel(m, side * x, y, 30.0, 26.0), P.plain(box("fork", *sorted((side * (x - 15.0), side * (x + 15.0))), y - 14.0, y + 14.0, 40.0, 80.0, m["metal"]), m["metal"], "trim")]
    for x, s in L.LOCKS:
        lock = lathe("lock", [(9.5, -1.0), (9.5, 6.0), (7.5, 8.0), (0.0, 8.0)], m["metal"], 16)
        lock.data.transform(turned(L.FRONT, x, s))
        parts.append(smoothed(P.plain(lock, m["metal"], "chrome")))
    return parts


def set_(m):
    """The set: its solids, its lit parts, and what makes the parts that move."""
    sheet, held = board(m)
    solids = monitor(m) + held + unit(m) + panel(m) + under(m) + P.controls(m, dict(p1="black"), "yellow", 3, players=("p1",))
    return solids, [sheet, lamp(m), strip(m), P.tube_at(m)], players


def players(m):
    """The parts that move; the coin's place is in the unit's slot, not on the panel."""
    parts = P.players(m, "black", "yellow", ("pink", "blue", "gold"))
    x, s = L.COIN["at"]
    return dict(parts, coin=(parts["coin"][0], Vector((x, *up(L.UNIT, s, L.COIN["high"] - L.COIN["money"] / 2 - 3.0)))))


def timeline(f):
    """The clip at frame f: the coin into the unit's front, START, and the stick and buttons that play the song's notes."""
    a = math.radians(lean(L.UNIT))
    far = 62.0
    coin = dropped(f, L.COIN_SHOWN, L.COIN_IN, -far * math.cos(a), far * math.sin(a))
    return dict(P.poses(f, dict(start=[L.START], pink=L.taps("pink"), blue=L.taps("blue"), gold=L.taps("gold"))), coin=coin)


if __name__ == "__main__":
    P.card("pcarcade", "PC Arcade Systems", TURN, set_, timeline)
