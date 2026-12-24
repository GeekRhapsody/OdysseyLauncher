"""The console theme's Atari Jaguar and Jaguar CD system models (godot/themes/console/models/systems/atarijaguar.glb and
atarijaguarcd.glb): the Jaguar with its controller plugged in in front of it, and the same with the Jaguar CD on it.

Built in Blender from jaguar_layout.py's measurements, whose docstring says what the shapes are and how they were measured. The
Jaguar is one curved sheet (shell(): relief.Sheet over jaguar_layout.SHELL) from its round front to the slats at its back, with the
nose's panel let into it (nose()), the channel sunk through it with the dish and the slot in its floor (channel()), and the deck
behind (deck()). The controller is jaguar_pad.py's, the Jaguar CD jaguar_cd.py's; the printing is jaguar_print.py's, a set of
textures for each card.

It's black on a dark grid and stays black: it shows by the light on its curves, the shade in its channel and its red script. The
launcher draws no reflections and no shadows, so both are baked in, as the PlayStation 2's are: the light a studio's lamps would
leave on it, seen as the card shows it, in its vertex colours (mega_drive.lit(), with jaguar_layout.LAMPS) and its printing.

A node tree (card.finish()): the root (the turn to a three-quarter view, jaguar_layout.VIEW; then the model spec's fit) holding the
set; the set holding the power button, its lit light, the controller's d-pad, A, B, C, 4 and 6, and the Jaguar's claws, or the
Jaguar CD's lid, disc and OPEN button. What isn't lit is shrunk to nothing.

The `focused` clip (10 s, looping). The Jaguar's: the power button is pressed and its light comes on, three claws rake the dish in
red, 6 and 4 are pressed on the keypad and the game is played, the claws rake it once more, and it is switched off. The Jaguar CD's:
power, and the disc already in it spins up, its colours running through the lid's window while the game is played; then OPEN is
pressed, the lid springs up over the disc still turning, and is shut again. The claws are the card's idea, not the console's.

Materials: satin, matte (the hollows), media and gloss, and on the Jaguar CD cd and disc, with a 1024² texture for print, media and cd, within the system
model budget. Run from the repo root, for each of the two:

    python tools/console-models/jaguar_print.py artifacts/jaguar atarijaguar
    blender -b --factory-startup --python tools/console-models/jaguar.py -- artifacts/jaguar atarijaguar godot/themes/console/models/systems/atarijaguar.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jaguar_cd  # noqa: E402
import jaguar_layout as L  # noqa: E402
import jaguar_pad  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth, wobble  # noqa: E402
from mega_drive import finished, lit, prism_z  # noqa: E402
from mega_drive_cartridge import box, join  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(satin=0.55, matte=1.0, media=0.5, gloss=0.3, cd=0.55, disc=0.25)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def everywhere(c, n, kind):
    return True


def tint(obj, m, tone="body"):
    return coloured(obj, m["matte" if tone in L.HOLLOWS else "satin"], PRINT, tone)


def printed(obj, m, region, view, keep=everywhere):
    """Prints a part from a region that shows view (from, to, from, to: across it and up) from above."""
    x0, x1, y0, y1 = view
    uv = PRINT.uv(region, x1 - x0, y1 - y0)
    paint(obj, m["satin"], lambda co: uv(co.x - x0, y1 - co.y), keep)
    return obj


def flat(m, corners, way, tone="body"):
    return tint(quads("face", [(corners, way)], m["satin"]), m, tone)


def raised(points, z):
    return [(x, y, z(x, y) if callable(z) else z) for x, y in points]


def moved_in(points, d):
    """An open line moved d to its left (inwards, for one running anticlockwise)."""
    out = []
    for k, (x, y) in enumerate(points):
        (x0, y0), (x1, y1) = points[max(0, k - 1)], points[min(len(points) - 1, k + 1)]
        size = math.hypot(x1 - x0, y1 - y0)
        out.append((x - (y1 - y0) / size * d, y + (x1 - x0) / size * d))
    return out


def sides(points):
    """A line down the right side and its mirror image, each running anticlockwise."""
    return points, [(-x, y) for x, y in reversed(points)]


# ---- The shell ----------------------------------------------------------------------------------------------------------------

def shell(m):
    """The top, from the groove round the nose to where it stops for the slats, the channel's U left out of it; its rounded edge."""
    right, left = sides(moved_in(L.OUTLINE, 1.3))
    channel, groove = L.rim(L.RIM["r"], L.CUT[-1][1]), L.mirrored(L.GROOVE)
    cut = [(112.4 - 1.3, L.CUT[0][1])] + L.CUT[1:]
    ring = groove[-1:] + right + cut[1:] + list(reversed(channel))[1:-1] + [(-x, y) for x, y in reversed(cut[1:])] + left + groove[:-1]
    sheet = CutSheet()
    x0, x1, y0, y1 = L.SCRIPT_VIEW
    sheet.cut([(ring, True)], L.SHELL)
    keep = lambda x, y: inside(ring, x, y)  # noqa: E731
    sheet.fill(keep, L.SHELL, 6.0)
    top = printed(sheet.build("shell", keep, m["satin"]), m, "top", L.TOP_VIEW)
    sx, sy = PRINT.uv("script", x1 - x0, y1 - y0), 0.01
    mesh = top.data
    for p in mesh.polygons:                                 # the faces wholly in the script's own, larger, print
        corners = [mesh.vertices[v].co for v in p.vertices]
        if all(x0 + sy < c.x < x1 - sy and y0 + sy < c.y < y1 - sy for c in corners):
            for i in p.loop_indices:
                c = mesh.vertices[mesh.loops[i].vertex_index].co
                mesh.uv_layers[0].data[i].uv = sx(c.x - x0, y1 - c.y)
    return [finished(top, 40.0)] + edge(m)


def edge(m):
    """The shell's rounded edge and its two halves' sides, with the joint between them, down to the sloping foot."""
    parts = []
    high, low = L.SEAM
    for line in sides(L.OUTLINE):
        z = [L.SHELL(x, y) for x, y in moved_in(line, 1.3)]
        row = lambda d, drop, line=line, z=z: [(x, y, h - drop) for (x, y), h in zip(moved_in(line, d), z)]  # noqa: E731
        level = lambda d, h, line=line: raised(moved_in(line, d), h)  # noqa: E731
        parts.append(finished(tint(strip("edge", [level(0.0, high), row(0.0, 2.3), row(0.35, 1.0), row(1.3, 0.0)], m["satin"]), m), 60.0))
        parts.append(tint(strip("joint", [level(0.1, low), level(0.7, low), level(0.7, high), level(0.0, high)], m["satin"]), m, "gap"))
        parts.append(finished(tint(strip("band", [level(0.5, L.BAND), level(0.1, L.BAND + 0.5), level(0.1, low)], m["satin"]), m), 50.0))
        foot = L.FOOT if line[0][0] > 0 else [(-x, y) for x, y in reversed(L.FOOT)]
        parts.append(tint(strip("under", [raised(foot, 0.0), level(1.6, L.BAND - 0.6), level(0.5, L.BAND)], m["satin"]), m, "deep"))
    return parts


# ---- The nose --------------------------------------------------------------------------------------------------------------------

def nose(m):
    """The panel, printed, over the ports; the groove round it; its front."""
    arc, front = L.mirrored(L.ARC), L.mirrored(L.FRONT)
    ring = front + list(reversed(arc))[1:-1]
    sheet = CutSheet()
    sheet.cut([(ring, True)], L.NOSE)
    keep = lambda x, y: inside(ring, x, y)  # noqa: E731
    sheet.fill(keep, L.NOSE, 6.5)
    panel = finished(printed(sheet.build("nose", keep, m["satin"]), m, "nose", L.NOSE_VIEW), 50.0)
    lip = strip("lip", [raised(moved_in(front, 0.6), L.LIP), raised(front, L.LIP + 0.6), raised(front, lambda x, y: L.NOSE(x, y) - 0.9), raised(moved_in(front, 0.35), lambda x, y: L.NOSE(x, y) - 0.05)],
                m["satin"])
    groove = L.mirrored(L.GROOVE)
    deep = [L.PORTS["top"] + (L.SHELL(x, y) - 3.4 - L.PORTS["top"]) * smooth(phase(y, 14.0, 27.0)) for x, y in groove]      # open to its foot at its ends
    lower = lambda line: [(x, y, z) for (x, y), z in zip(line, deep)]  # noqa: E731
    rim = strip("rim", [list(reversed(lower(arc))), list(reversed(raised(arc, L.NOSE)))], m["satin"])
    bed = strip("bed", [lower(groove), raised(groove, L.SHELL)], m["satin"])
    trough = strip("trough", [lower(arc), lower(groove)], m["satin"])
    if sum(p.normal.z for p in trough.data.polygons) < 0:
        trough.data.flip_normals()
    return [panel, finished(tint(lip, m), 40.0), tint(rim, m), tint(bed, m), tint(trough, m, "gap")] + ports(m, front)


def ports(m, front):
    """The wall under the nose with its two ports, the blocks at its ends, the foot in front of it."""
    P, parts = L.PORTS, []
    (end, near), (out, far) = P["block"][0], P["block"][-1]
    xs = [-end + 2 * end * k / 16 for k in range(17)]
    wall = [(x, L.port_wall(x)) for x in xs]
    parts.append(tint(strip("wall", [raised(wall, z) for z in (5.0, L.LIP + 0.4)], m["satin"]), m, "under"))
    parts.append(tint(strip("foot", [[(x, y + 5.4, 0.0) for x, y in wall], raised(wall, 5.0)], m["satin"]), m, "deep"))
    parts.append(tint(prism_z("roof", front + [(66.0, 26.0), (-66.0, 26.0)], L.LIP - 0.1, L.LIP + 0.1, m["satin"]), m, "gap"))
    low, high = P["z"]
    for side in (-1, 1):
        x, half = side * P["x"], P["half"]
        y = L.port_wall(x) - 0.35
        tilt = 2 * L.PORTS["wall"][1] * x                    # the wall's slope here
        face = lambda a, z, d=0.0, x=x, y=y, tilt=tilt: (x + a, y + tilt * a - d, z)  # noqa: E731
        parts.append(flat(m, [face(-half, low), face(half, low), face(half, high), face(-half, high)], (0, -1, 0), "dark"))
        shape = [(-8.0, high - 1.4), (8.0, high - 1.4), (7.0, low + 2.4), (-7.0, low + 2.4)]
        parts.append(flat(m, [face(a, z, 0.2) for a, z in shape], (0, -1, 0), "metal"))
        parts.append(flat(m, [face(a * 0.88, z + (0.5 if z < 13 else -0.5), 0.4) for a, z in shape], (0, -1, 0), "gap"))
        block = [(side * x, y) for x, y in P["block"]] + [(side * out, 24.0), (side * end, 24.0)]
        parts.append(tint(prism_z("block", block, L.BAND, P["top"], m["satin"]), m))
        base = [(side * end, 18.4, 0.0), (side * 69.5, 25.6, 0.0), (side * (out + 1.0), far, L.BAND), (side * end, near, L.BAND)]
        parts.append(flat(m, base, (0, -1, -0.5), "deep"))
        back = L.port_wall(end)
        parts.append(flat(m, [(side * end, y, z) for y, z in ((back, P["top"]), (near, P["top"]), (near, L.BAND), (18.4, 0.0), (back, 5.0))], (-side, 0, 0), "gap"))
    return parts


def ellipse(d, steps=36):
    w, h = L.BUTTON["size"]
    return [((w / 2 - d) * math.cos(2 * math.pi * k / steps), (h / 2 - d) * math.sin(2 * math.pi * k / steps)) for k in range(steps)]


def power(m):
    """The red button about its middle: an oval, domed."""
    B = L.BUTTON
    tall = B["high"] - B["low"]
    rows = [raised(ellipse(d), z) for d, z in ((0.0, -1.4), (0.0, tall - 2.4), (0.6, tall - 1.5), (2.0, tall - 0.8), (4.0, tall - 0.2), (5.3, tall))]
    x, y = B["at"]
    return finished(coloured(solid("power", rows, m["gloss"]), m["gloss"], PRINT, "red"), 50.0), Vector((x, y, B["low"]))


def light(m, tone, over):
    """The power light's lens in the nose."""
    (x, y), r = L.LED["at"], L.LED["r"]
    dome = lathe("led", [(r, -1.0), (r, over), (r * 0.7, over + 0.5), (0.0, over + 0.7)], m["gloss"], 16)
    return coloured(dome, m["gloss"], PRINT, tone), Vector((x, y, L.NOSE(x, y)))


# ---- The channel -------------------------------------------------------------------------------------------------------------------

def channel(m):
    """The U's wall, its floor with the dish and the slot, and the step at its back."""
    top, foot = L.rim(L.RIM["r"], L.CUT[-1][1]), L.rim(L.RIM["foot"], L.CUT[-1][1])
    down = moved_in(top, 0.5)
    wall = strip("wall", [raised(foot, L.floor), [(x, y, L.SHELL(*t) - 0.7) for (x, y), t in zip(down, top)], raised(top, L.SHELL)], m["satin"])
    wall.data.flip_normals()
    parts = [finished(tint(wall, m), 50.0)]
    S, r, y1 = L.SLOT, L.RIM["foot"], L.CUT[-1][1]
    for s in (-1, 1):                                       # its ends: it leans, and the slats' faces behind it don't
        z0, z1 = L.floor(r, y1), L.SHELL(L.RIM["r"], y1)
        parts.append(flat(m, [(s * r, y1, z0), (s * 64.3, y1, z0), (s * 64.3, y1, z1), (s * (L.RIM["r"] - 0.5), y1, z1 - 0.7)], (0, 1, 0)))
    crease = L.mirrored(L.CREASE)
    ring = widened(L.rim(r, L.CREASE[-1][1])) + list(reversed(crease))[1:-1]
    dish = [(L.DISH["r"] * math.cos(2 * math.pi * k / 56), L.DISH["at"] + L.DISH["r"] * math.sin(2 * math.pi * k / 56)) for k in range(56)]
    hole = [(-S["half"], S["lip"]), (S["half"], S["lip"])] + [(x, y) for x, y in reversed(L.mirrored(list(S["back"])))]
    sheet = CutSheet()
    sheet.cut([(ring, True), (dish, True), (hole, True)], L.floor)
    keep = lambda x, y: inside(ring, x, y) and not inside(hole, x, y)  # noqa: E731
    sheet.fill(keep, L.floor, 7.0)
    parts.append(finished(tint(sheet.build("floor", keep, m["satin"]), m), 3.0))
    step = [(x * 1.004, y + 1.7) for x, y in crease]
    rows = [raised(crease, L.floor), [(x, y, L.deck(x, y)) for x, y in step]]
    back = strip("step", rows, m["satin"])
    if sum(p.normal.y for p in back.data.polygons) < 0:
        back.data.flip_normals()
    return parts + [tint(back, m)] + slot(m, hole)


def widened(line):
    """The floor's outline, out to the slats' faces where the shell's wall ends."""
    out, end = L.SLATS["first"][0], L.CUT[-1][1] - 0.5
    first, last = line[0], line[-1]
    body = [p for p in line if p[1] < end]
    return [(-out, first[1]), (-out, end), (body[0][0], end)] + body + [(body[-1][0], end), (out, end), (out, last[1])]


def slot(m, hole):
    """The cartridge's slot: its front lip rolling down into it, its ends and its bowed back, its connector."""
    S = L.SLOT
    half, deep, level = S["half"], S["floor"], L.floor(0.0, S["lip"])
    reach, drop = S["front"] - S["lip"], 16.0
    roll = [(S["lip"] + reach * math.sin(a), level - drop * (1 - math.cos(a))) for a in (math.pi / 2 * k / 7 for k in range(8))] + [(S["front"], deep)]
    lip = strip("roll", [[(x, y, z) for x in (half, -half)] for y, z in reversed(roll)], m["satin"])
    if sum(p.normal.z for p in lip.data.polygons) < 0:
        lip.data.flip_normals()
    back = [p for p in hole if p[1] > S["lip"] + 1]
    wall = strip("back", [raised(back, deep), raised(back, L.floor)], m["satin"])
    if sum(p.normal.y for p in wall.data.polygons) > 0:
        wall.data.flip_normals()
    parts = [finished(tint(lip, m), 50.0), tint(wall, m, "under")]
    y1 = S["back"][-1][1]
    for side in (-1, 1):
        parts.append(flat(m, [(side * half, y1, deep), (side * half, y1, L.floor(half, y1))] + [(side * half, y, z) for y, z in roll], (-side, 0, 0), "under"))
    parts.append(flat(m, [(-half, S["front"], deep), (half, S["front"], deep), (half, 218.0, deep), (-half, 218.0, deep)], (0, 0, 1), "dark"))
    parts.append(tint(box("connector", -46.0, 46.0, 192.0, 203.0, deep, deep + 6.0, m["satin"]), m, "gap"))
    return parts


# ---- The slats and the deck behind ----------------------------------------------------------------------------------------------------

def bar(m, sections):
    """A long part through sections (a list of rings), its long edges bevelled by them."""
    return finished(tint(solid("bar", sections, m["satin"]), m), 30.0)


def slats(m, side):
    """Ten slats from where the shell stops to the back, and the bed between them; the two that run on down the side."""
    parts, S = [], L.SLATS
    backs = []
    for k in range(S["count"] - 2):
        a, b, end, top = L.slat(k)
        middle = (a + b) / 2
        start = L.cut_at(middle)
        front, low = L.SHELL(middle, start) - 0.5, top - S["deep"] - 0.6
        side_view = [(start - 2.0, low, 0), (end, low, 0), (end, top - 0.9, 1), (end - 0.7, top, 1), (start - 2.0, front, 1)]
        parts.append(bar(m, [[(side * x, y, z - d * edge) for y, z, edge in side_view] for d, x in ((0.6, a), (0.0, a + 0.6), (0.0, b - 0.6), (0.6, b))]))
        backs.append((middle, end, top - S["deep"]))
    backs = [(L.SLATS["first"][0], *backs[0][1:])] + backs + [(L.RUNNER["x"][1], L.RUNNER["y"][1], L.RUNNER["top"][1] - S["deep"])]
    bed, wall, stop = [], [], []
    for x, end, z in backs:
        start = L.cut_at(min(x, 112.4))
        bed.append(((side * x, start - 1.0, z), (side * x, end - 0.4, z)))
        wall.append(((side * x, end - 0.4, L.deck(x, end) - 2.0), (side * x, end - 0.4, z)))
        stop.append(((side * x, start, z - 0.5), (side * x, start, L.SHELL(min(x, 111.1), start))))
    for name, pairs, tone, axis in (("bed", bed, "dark", 2), ("wall", wall, "body", 1), ("stop", stop, "body", 1)):
        part = strip(name, [[p[0] for p in pairs], [p[1] for p in pairs]], m["satin"])
        if sum(p.normal[axis] for p in part.data.polygons) < 0:
            part.data.flip_normals()
        parts.append(tint(part, m, tone))
    x, y0, y2 = L.SLATS["first"][0], L.CUT[-1][1] - 0.5, L.slat(0)[2]
    foot = L.CREASE[-1][1]
    cheek = [(y2, L.deck(x, y2) - 0.5), (y2, L.slat(0)[3] - 6.0), (y0, L.SHELL(x, y0) - 1.0), (y0, L.floor(x, y0) - 0.5), (foot, L.floor(x, foot) - 0.5), (foot + 1.7, L.deck(x, foot + 1.7) - 0.5)]
    parts.append(tint(quads("cheek", [([(side * (x + 0.02), y, z) for y, z in cheek], (-side, 0, 0))], m["satin"]), m))
    return parts + runners(m, side)


def runners(m, side):
    """The two outer slats, which run on down the side: a rail, and the skirt that hides the base."""
    R, S, parts = L.RUNNER, L.SKIRT, []
    (a, b), low = R["x"], R["low"]
    ring = lambda y, z: [(side * a, y, low), (side * b, y, low), (side * b, y, z - 0.6), (side * (b - 0.6), y, z), (side * (a + 0.5), y, z), (side * a, y, z - 0.5)]  # noqa: E731
    parts.append(bar(m, [ring(R["y"][0], R["top"][0]), ring(R["y"][1], R["top"][1])]))
    a, b = S["x"]
    ring = lambda y, k: [(side * a, y, S["low"][k]), (side * b, y, S["low"][k]), (side * (b - 0.4), y, S["outer"][k]), (side * (a + 0.5), y, S["inner"][k]), (side * a, y, S["inner"][k] - 0.4)]  # noqa: E731
    parts.append(bar(m, [ring(S["y"][0], 0), ring(S["y"][1], 1)]))
    return parts


def deck(m):
    """What is behind the slats and the channel: the deck sloping to the back and to both sides, its rounded edge, the back with its
    sockets, printed, and the sides."""
    R, half, y1 = L.REAR, L.REAR["half"], L.BACK
    step = L.mirrored([(x * 1.004, y + 1.7) for x, y in L.CREASE])
    ends = [(L.SLATS["first"][0], 231.4)] + [((a + b) / 2, end - 0.5) for a, b, end, _ in (L.slat(k) for k in range(9))] + [(half, 215.6)]
    edge_x = [half] + [half * (1 - 2 * k / 32) for k in range(1, 32)] + [-half]
    line = lambda d, drop: [(x, L.back_at(x) - d, L.deck(x, L.back_at(x)) - drop) for x in edge_x]  # noqa: E731
    ring = [(x, y) for x, y, _ in reversed(line(0.8, 0.0))] + list(reversed(ends)) + [(64.0, step[-1][1])] + list(reversed(step))[1:-1] + [(-64.0, step[-1][1])] + [(-x, y) for x, y in ends]
    sheet = CutSheet()
    sheet.cut([(ring, True)], L.deck)
    keep = lambda x, y: inside(ring, x, y)  # noqa: E731
    sheet.fill(keep, L.deck, 7.5)
    parts = [finished(tint(sheet.build("deck", keep, m["satin"]), m), 35.0)]
    under = [(x, L.back_at(x), L.band(x)) for x in edge_x]
    parts.append(finished(tint(strip("round", [under, line(0.0, 2.0), line(0.25, 0.7), line(0.8, 0.0)], m["satin"]), m), 60.0))
    y0 = y1 - 0.8
    parts.append(tint(quads("shelf", [([a, (a[0], y0, a[2]), (b[0], y0, b[2]), b], (0, 0, -1)) for a, b in zip(under, under[1:])], m["matte"]), m, "gap"))
    foot, x2, y2 = R["corner"]
    wall = [(x, L.band(x)) for x in (x2, 84.0, 62.0, -62.0, -84.0, -x2)] + [(-x2, 0.0), (x2, 0.0)]
    plate = quads("back", [([(x, y0, z) for x, z in wall], (0, 1, 0))], m["satin"])
    a0, a1, z0, z1 = L.BACK_VIEW
    uv = PRINT.uv("back", a1 - a0, z1 - z0)
    paint(plate, m["satin"], lambda co: uv(a1 - co.x, z1 - co.z), everywhere)
    parts.append(plate)
    for s in (-1, 1):
        top = [(s * half, y, L.deck(half, y)) for y in (R["front"], y1 - 0.8)]
        parts.append(flat(m, [(s * half, R["front"], 22.4), (s * half, y1, 22.4)] + list(reversed(top)), (s, 0, 0)))
        a, b = s * (half - 0.8), s * x2
        parts.append(flat(m, [(a, 208.0, foot), (a, y2, foot), (a, y2, 22.4), (a, 208.0, 22.4)], (s, 0, 0)))
        parts.append(flat(m, [(a, y2, foot), (b, y0, 0.0), (b, y0, L.band(x2)), (a, y2, 22.4)], (s, 1, 0)))
        parts.append(flat(m, [(a, 208.0, foot), (a, y2, foot), (b, y0, 0.0), (b, 208.0, 0.0)], (s, 0, -1), "deep"))
        parts.append(flat(m, [(s * x2, 168.0, 0.0), (s * x2, 212.0, 0.0), (s * 112.0, 212.0, 20.0), (s * 112.0, 168.0, 20.0)], (s, 0, 0), "deep"))
        parts.append(flat(m, [(s * x2, 212.0, 0.0), (s * 100.0, 212.0, 22.0), (s * 116.0, 211.0, 28.0), (s * 116.0, 211.0, 8.0)], (0, 1, 0), "under"))
    return parts


def underneath(m):
    """The base's flat foot and its four rubber feet."""
    front = [(-51.4, 18.4)] + [(x, L.port_wall(x) + 5.4) for x in (-40.0, -25.0, 0.0, 25.0, 40.0)] + [(51.4, 18.4)]
    x2 = L.REAR["corner"][1]
    plan = front + L.FOOT + [(x2, 243.0), (-x2, 243.0)] + [(-x, y) for x, y in reversed(L.FOOT)]
    parts = [flat(m, [(x, y, 0.0) for x, y in plan], (0, 0, -1), "deep")]
    half, inner, drop = L.REAR["lip"]                       # the expansion port's lip
    parts.append(tint(box("lip", -half, half, inner, L.BACK - 0.6, -drop, 0.4, m["satin"]), m))
    F = L.FEET
    x, near, far = F["at"]
    for a in (-x, x):
        for y in (near, far):
            foot = lathe("foot", [(F["r"] - 0.8, -F["under"]), (F["r"], -F["under"] + 0.8), (F["r"], 0.2)], m["satin"], 16)
            foot.data.transform(Matrix.Translation((a, y, 0.0)))
            parts.append(tint(foot, m, "rubber"))
            parts.append(flat(m, [(a + (F["r"] - 0.8) * math.cos(t), y + (F["r"] - 0.8) * math.sin(t), -F["under"]) for t in [2 * math.pi * k / 16 for k in range(16)]], (0, 0, -1), "rubber"))
    return parts


# ---- The claws ---------------------------------------------------------------------------------------------------------------------------

def claws(m):
    """The three slashes over the dish, each in steps that appear one after another, lying just over the floor."""
    C, parts = L.CLAWS, {}
    way = Vector((*C["way"], 0.0)).normalized()
    across = Vector((-way.y, way.x, 0.0))
    count = C["steps"]
    for row, (off, start, end, half) in enumerate(C["lines"]):
        wide = lambda t, half=half: half * min(1.0, 5.0 * t) ** 0.7 * (1 - t) ** 0.45  # noqa: E731
        for k in range(count):
            stations = [(k + j / 3) / count for j in range(4)]
            rows = []
            for s in (-1, 0, 1):
                line = []
                for t in stations:
                    p = Vector((0.0, L.DISH["at"], 0.0)) + across * (off + s * wide(t) + 1.6 * math.sin(3.0 * t)) + way * (start + (end - start) * t)
                    line.append((p.x, p.y, L.floor(p.x, p.y) + C["over"]))
                rows.append(line)
            part = strip("claw", rows, m["gloss"])
            if sum(p.normal.z for p in part.data.polygons) < 0:
                part.data.flip_normals()
            at = Vector(rows[1][1])
            coloured(part, m["gloss"], PRINT, "claw").data.transform(Matrix.Translation(-at))
            parts[f"claw{row}{k}"] = (part, at)
    return parts


# ---- The focused clips ---------------------------------------------------------------------------------------------------------------------

ON, OFF = 14, 276                                           # power pressed, twice
RAKES = ((30, 80), (226, 268))                              # the claws come and go
HITS = dict(key6=(88,), key4=(102,), a=(116, 140, 164, 196, 220), b=(124, 152, 180, 208), c=(132, 172, 214))
SPIN = (26, 258)                                            # the disc runs up from here, and down to here
OPENING = (222, 226, 236, 252, 264)                         # OPEN is pressed; the lid springs up, stays, comes down, is shut


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def pressed(f, hits):
    return max(tap(f, f0) for f0 in hits)


def playing(f, normals):
    """The power button, its light and the controller, on both cards."""
    t = phase(f, 108, 226)
    k = min(1.0, 5.0 * t, 5.0 * (1 - t)) if 0 < t < 1 else 0.0
    poses = {"power": Pose(z=-1.7 * max(tap(f, ON), tap(f, OFF))), "led": Pose() if ON + 4 <= f < OFF + 4 else Pose(scale=HIDDEN),
             "dpad": Pose(pitch=6.0 * k * math.sin(2 * math.pi * 4.0 * t), roll=6.0 * k * math.cos(2 * math.pi * 3.0 * t))}
    for name, hits in HITS.items():
        deep = 0.9 if name.startswith("key") else 1.7
        poses[name] = Pose(*(normals[name] * -deep * pressed(f, hits)))
    return poses


def timeline_jaguar(f, normals):
    poses = playing(f, normals)
    for row in range(3):
        for k in range(L.CLAWS["steps"]):
            size = 0.0
            for start, end in RAKES:                        # each claw a little after the last, tearing across in six frames
                come, go = start + 3 * row + k, end - 10 + 2 * row + k
                size = max(size, min(phase(f, come, come + 1), 1 - phase(f, go, go + 1)))
            poses[f"claw{row}{k}"] = Pose(scale=max(HIDDEN, size))
    return poses


def timeline_cd(f, normals):
    press, spring, held, shut, home = OPENING
    if f < spring or f >= home + 14:
        angle = 0.0
    elif f < shut:
        angle = jaguar_cd.OPEN_ANGLE * back_out(phase(f, spring, held), 1.3)
    else:
        angle = jaguar_cd.OPEN_ANGLE * (1 - ease_in(phase(f, shut, home))) + wobble(f, home, 0.0)
    a, b = SPIN
    t = phase(f, a, b)
    turn = 360.0 * 5 * (t + 0.06 * math.sin(2 * math.pi * t) * -1.0 if 0 < t < 1 else t)      # whole turns, so it loops
    return {**playing(f, normals), "lid": Pose(pitch=angle), "disc": Pose(spin=-turn), "open": Pose(z=-1.1 * tap(f, press))}


# ---- Main ------------------------------------------------------------------------------------------------------------------------------------

def bake(parts, blockers, view):
    """The light on the console's parts and the shade in their hollows."""
    lit(parts, blockers, *view, L.SWATCHES, (L.ATLAS, L.ATLAS), reach=26.0, strength=0.72, rays=56, boxes=L.BOXES, lamps=L.LAMPS)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, kind, out = os.path.abspath(args[0]), args[1], os.path.abspath(args[2])
    view = tuple(float(a) for a in args[3:5]) if len(args) > 4 else L.VIEW[kind]
    with_cd = kind == "atarijaguarcd"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    names = ("print", "media") + (("cd",) if with_cd else ())
    prints = {name: bpy.data.images.load(os.path.join(images, f"jaguar_{name}.png")) for name in names}
    kinds = {"satin": "print", "matte": "print", "media": "media", "gloss": "print", **({"cd": "cd", "disc": "cd"} if with_cd else {})}
    m = materials(L.COLOURS, {k: v for k, v in ROUGHNESS.items() if k in kinds}, {k: prints[v] for k, v in kinds.items()})

    lens, at = light(m, "led", 0.0)
    lens.data.transform(Matrix.Translation(at))
    still = shell(m) + nose(m) + channel(m) + slats(m, 1) + slats(m, -1) + deck(m) + underneath(m) + [lens]
    parts = dict(power=power(m))
    if with_cd:
        body, moving = jaguar_cd.build(m)
        parts.update(moving)
        jaguar_cd.bake(body, moving, still, view)
        bake(still, still + body, view)
        shade([parts["power"][0]], [], strength=0.0)
        still += body
    else:
        parts["power"][0].location = parts["power"][1]
        bake(still + [parts["power"][0]], still, view)
        parts.update(claws(m))
        shade([part for name, (part, _) in parts.items() if name.startswith("claw")], still, strength=0.0)
    parts["led"] = light(m, "led_lit", 0.25)
    shade([parts["led"][0]], still, strength=0.0)
    pad, held, normals = jaguar_pad.build(m, view)
    parts.update(held)
    whole = join(still + [pad], kind)
    timeline = timeline_cd if with_cd else timeline_jaguar
    finish(kind, whole, parts, lambda f: timeline(f, normals), L.LENGTH, *view, out, "Jaguar CD" if with_cd else "Jaguar", shaded=True)


if __name__ == "__main__":
    main()
