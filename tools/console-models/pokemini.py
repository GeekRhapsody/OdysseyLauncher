"""The console theme's Pokémon mini system model (godot/themes/console/models/systems/pokemini.glb): Nintendo's Pokémon
mini in Wooper Blue, standing up, its right side with the C button towards the viewer.

Built in Blender from the real one's measurements (pokemini_layout.py: a plan and a back from photographs on a ruled mat,
depths from three-quarter ones). The front half is clear plastic and is drawn so (alphaMode BLEND, docs/ARCHITECTURE.md
A7, "See-through materials"): behind it stand the grey rubber sheet, the end of the white board, the screw posts, the blue
discs the D-pad, A and B stand on, and the blue back half's rim. On it: the black lens in its groove, its window sunk to
the LCD; the D-pad, A, B and POWER; C, a lobe over the right shoulder that runs down to a point; and the dark infrared
window in the top. The back half is solid blue, its sides rounding over to the back, with the cartridge's bay open at the
top, the hollow for a thumb, UNLOCK, the rating label, the battery's door, its big screw and its bulge, the four screws'
holes and the strap's.

The LCD is the `video` material (A6 Card videos): while the card is focused the launcher plays the theme's video for it
there (godot/themes/console/videos/pokemini.mp4, drawn by pokemini_video.py), frame for frame with the clip; its own
texture is the LCD switched off. It has no light: neither had the real one, nor any other lamp.

A node tree (card.finish()): the root holding the console; the console holding the cartridge (waiting in its bay, shrunk
to nothing), the D-pad, A, B, C and POWER.

The `focused` clip (12 s, looping; its timing is pokemini_layout.py's, which the video follows): a cartridge appears over
the console showing its label, turns round and slides into the back; POWER, A, and a made-up game, Odyssey, is played on
the D-pad and A; the console is shaken, as its shock sensor was made for, which sets off the game's bomb, and it rumbles; C
jumps the ship away; POWER again, and the cartridge leaves.

Four materials (case, gloss, shell, video) and three textures, within the system model budget. Run from the repo root:

    python tools/console-models/pokemini_print.py artifacts/pokemini
    python tools/console-models/pokemini_video.py godot/themes/console/videos/pokemini.mp4
    blender -b --factory-startup --python tools/console-models/pokemini.py -- artifacts/pokemini godot/themes/console/models/systems/pokemini.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handheld as H  # noqa: E402
import pokemini_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth, wobble  # noqa: E402
from emblems import plate  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join  # noqa: E402
from relief import Sheet, inside, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402
from wonderswan import drop, keep_front, outwards, shell_material, tap, weld  # noqa: E402

TILT_YAW = -20.0     # degrees about the vertical: its right side, with C, comes towards the viewer
TILT_PITCH = 3.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.45, gloss=0.32, shell=0.3, video=0.35)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
SHELL = Atlas(L.SHELL, L.SHELL_REGIONS)
FRONT, INSIDE = H.face_uv(SHELL, "front", L.FACE_BOX), H.face_uv(ATLAS, "inside", L.FACE_BOX)
BACK = H.back_uv(ATLAS, "back", L.FACE_BOX)

everywhere = lambda c, n, kind: True  # noqa: E731


# ---- The two halves ---------------------------------------------------------------------------------------------------

class Outline:
    """The plan's outline drawn smooth, with each point's outward normal and how much of an edge's rounding fits there:
    less where the outline turns tightly, or the rounding would cross itself."""

    def __init__(self, points, reach=5):
        self.points = p = points
        n = len(p)
        self.normals, radius = [], []
        for i in range(n):
            (ax, az), (bx, bz) = p[i - 1], p[(i + 1) % n]
            d = math.hypot(bx - ax, bz - az)
            self.normals.append(((bz - az) / d, -(bx - ax) / d))
            a, b, c = p[i - reach], p[i], p[(i + reach) % n]
            area = abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2
            radius.append(math.dist(a, b) * math.dist(b, c) * math.dist(c, a) / max(1e-6, 4 * area))
        near = [min(radius[(i + k) % n] for k in range(-reach, reach + 1)) for i in range(n)]
        self.radius = [sum(near[(i + k) % n] for k in range(-reach, reach + 1)) / (2 * reach + 1) for i in range(n)]

    def moved_in(self, width, t):
        """Every point moved in by t of its edge's width."""
        return [(x - nx * t * min(width, 0.72 * r), z - nz * t * min(width, 0.72 * r))
                for (x, z), (nx, nz), r in zip(self.points, self.normals, self.radius)]

    def on_right(self, z):
        """The outline's point and normal at height z on its right side."""
        side = sorted((pz, x, nx, nz) for (x, pz), (nx, nz) in zip(self.points, self.normals) if x > 14.0 and pz > 20.0)
        for (z0, *a), (z1, *b) in zip(side, side[1:]):
            if z0 <= z <= z1:
                t = (z - z0) / max(1e-6, z1 - z0)
                x, nx, nz = (u + (v - u) * t for u, v in zip(a, b))
                return x, nx, nz
        raise ValueError(f"no outline at {z}")


def back_outline(outline):
    """The blue half's: the clear one's, but narrower behind C."""
    behind = lambda z: L.BEHIND_C[2] * smooth(phase(z, *L.BEHIND_C[:2]))  # noqa: E731
    return Outline([(x - max(0.0, nx) * behind(z), z) for (x, z), (nx, _) in zip(outline.points, outline.normals)])


def front_inset(y):
    """How far in the front half's surface is at depth y, of its edge's whole width."""
    width, drop_ = L.EDGE["front"]
    return 0.0 if y >= drop_ else width * (1 - math.sqrt(max(0.0, 1 - (1 - y / drop_) ** 2)))


def front_shell(outline, mat):
    """The clear half: its side from the seam, the edge rounding in to the face, and the face with its hole for the lens,
    edged round the controls so that the shade they hold can be baked."""
    width, deep = L.EDGE["front"]
    rings = [[(x, L.SEAM, z) for x, z in outline.points]]
    for k in range(7):
        a = math.pi / 2 * k / 7
        rings.append([(x, deep * (1 - math.sin(a)), z) for x, z in outline.moved_in(width, 1 - math.cos(a))])
    flat = outline.moved_in(width, 1.0)
    rings.append([(x, 0.0, z) for x, z in flat])
    side = strip("side", rings, mat, closed=True)
    (ox, oz), (rx, rz) = L.OVAL["at"], L.OVAL["r"]
    hole = [(ox + (rx - 0.3) * math.cos(2 * math.pi * k / 64), oz + (rz - 0.3) * math.sin(2 * math.pi * k / 64))
            for k in range(64)]
    level = lambda x, z: 0.0  # noqa: E731
    sheet = Sheet()
    sheet.line(flat, level, closed=True)
    sheet.line(hole, level, closed=True)
    for key in "ab":
        sheet.line(H.circle(*L.BUTTONS[key], L.BUTTONS["r"] + 0.5, 20), level, closed=True)
    keep = lambda x, z: inside(flat, x, z) and not inside(hole, x, z)  # noqa: E731
    sheet.fill(keep, level, 3.4)
    part = join([side, sheet.build("face", keep, mat, place=lambda x, z, y: (x, y, z))], "front")
    weld(part)
    paint(part, mat, FRONT, everywhere)
    return part


def back_depth(x, z):
    """How far back the case reaches: its flat back, and the battery's bulge, which dies away upwards and at both ends."""
    foot, top, end = L.BULGE["z"]
    rise = smooth(phase(z, foot, top)) * (1 - smooth(phase(z, top, end)))
    return L.BACK + (L.DEPTH - L.BACK) * rise * (1 - smooth(phase(abs(x + 3.0), 17.0, 25.0)))


def back_shell(outline, mat):
    """The blue half: from the seam round to the back, the cartridge's bay, the thumb's hollow, UNLOCK's slot and the
    holes cut into it."""
    width, deep = L.EDGE["back"]
    rings = [[(x, L.SEAM, z) for x, z in outline.points], [(x, L.WALL, z) for x, z in outline.points]]
    for k in range(1, 8):
        a = math.pi / 2 * k / 7
        rings.append([(x, L.WALL + deep * math.sin(a), z) for x, z in outline.moved_in(width, 1 - math.cos(a))])
    flat = [(x, z) for x, _, z in rings[-1]]
    side = strip("side", list(reversed(rings)), mat, closed=True)
    sheet = Sheet()
    sheet.line(flat, lambda x, z: L.BACK, closed=True)
    keep = lambda x, z: inside(flat, x, z)  # noqa: E731
    sheet.fill(keep, back_depth, 2.6)
    back = sheet.build("face", keep, mat, place=lambda x, z, y: (x, y, z), flip=True)
    lid = plate("lid", list(outline.points), L.SEAM, L.SEAM + 0.001, mat)
    keep_front(lid)
    part = join([side, back, lid], "back")
    weld(part)
    outwards(part)
    cut_back(part, mat)
    paint(part, mat, BACK, everywhere)
    dark = ATLAS.swatch("dark")
    lug = inset(L.LUG, -0.1)
    in_hole = lambda c: inside(lug, c.x, c.z) or any(math.hypot(c.x - x, c.z - z) < r - 0.01 for x, z, r in L.HOLES)  # noqa: E731
    paint(part, mat, dark, lambda c, n, kind: c.y > L.SEAM + 0.1 and in_hole(c) and (abs(n.y) < 0.2 or c.y < L.BACK - 5.4))
    return part


def cut_back(part, mat):
    (x0, x1), foot = L.BAY["x"], L.BAY["foot"]
    boolean(part, box("bay", x0, x1, L.BAY["floor"], L.DEPTH + 5.0, foot, L.HEIGHT + 5.0, mat))
    boolean(part, box("slot", x0 + 0.5, x1 - 0.5, L.BAY["floor"], L.BAY["slot"], L.BAY["deep"], foot + 1.0, mat))
    (cx, cz), (rx, rz), deep = L.SCOOP["at"], L.SCOOP["r"], L.SCOOP["deep"]
    rows = [[(cx + rx * math.cos(b) * math.cos(a), L.BACK + 0.6 + (deep + 0.6) * math.sin(b),
              cz + rz * math.cos(b) * math.sin(a)) for a in (2 * math.pi * k / 40 for k in range(40))]
            for b in (math.radians(d) for d in (0.0, -20.0, -40.0, -60.0, -78.0))]
    boolean(part, solid("scoop", rows, mat))
    (lx, lz), (length, width) = L.LATCH["at"], L.LATCH["size"]
    boolean(part, plate("latch", H.stadium(lx, lz, length, width, n=8), L.BACK - 1.6, L.DEPTH + 5.0, mat))
    for x, z, r in L.HOLES:
        boolean(part, plate("hole", H.circle(x, z, r, 20), L.BACK - 6.0, L.DEPTH + 5.0, mat))
    boolean(part, plate("lug", L.LUG[::-1], L.BACK - 5.5, L.DEPTH + 5.0, mat))
    x, z = L.SCREW["at"]
    boolean(part, plate("screw", H.circle(x, z, L.SCREW["r"] + 0.45, 32), L.BACK - 1.2, L.DEPTH + 5.0, mat))


# ---- What shows through the clear half --------------------------------------------------------------------------------

def tube(name, x, z, r, y0, y1, mat, swatch, n=18, wall=None):
    """A round post from y0 back to y1; wall: open in the middle, its wall this thick."""
    holes = (H.circle(x, z, r - wall, n),) if wall else ()
    return coloured(plate(name, H.circle(x, z, r, n), y0, y1, mat, holes), mat, ATLAS, swatch)


def insides(outline, mat):
    """The printed front of what's inside, the posts and rings standing on it, and the blue feet of the buttons."""
    core = solid("core", [[(x, y, z) for x, z in inset(outline.points, L.WALL_CLEAR + 0.8)] for y in (4.6, 8.4)], mat)
    coloured(core, mat, ATLAS, "core")
    paint(core, mat, INSIDE, lambda c, n, kind: n.y < -0.9)
    parts = [core]
    parts += [tube("post", x, z, r, 2.6, 4.7, mat, "rim", wall=0.5) for x, z, r in L.POSTS]
    parts += [tube("ring", *spec["at"], spec["ring"], 1.8, 4.7, mat, "rim", 24, wall=0.4) for spec in (L.POWER, L.RESET)]
    parts.append(tube("disc", *L.DPAD["at"], L.DPAD["disc"], 1.0, 3.4, mat, "blue", 40))
    for key in "ab":
        x, z = L.BUTTONS[key]
        parts.append(tube("foot", x, z, L.BUTTONS["r"] + 0.35, 1.2, 3.4, mat, "blue", 24))
        for degrees in L.TABS[key]:
            a = math.radians(degrees)
            lug = H.stadium(x + 4.4 * math.cos(a), z + 4.4 * math.sin(a), 4.0, 2.0, degrees, n=3)
            parts.append(coloured(plate("lug", lug, 1.8, 3.4, mat), mat, ATLAS, "blue"))
    return parts


# ---- What's on the front ------------------------------------------------------------------------------------------------

def lens(gloss, video):
    """The black lens, its window sunk to the LCD, which is the video's surface."""
    (ox, oz), (rx, rz) = L.OVAL["at"], L.OVAL["r"]
    oval = [(ox + rx * math.cos(2 * math.pi * k / 72), oz + rz * math.sin(2 * math.pi * k / 72)) for k in range(72)]
    hole = L.window_outline()
    part = plate("lens", oval, -L.OVAL["proud"], 4.7, gloss, (hole,))
    bevel(part, 0.22, segments=1, angle=60.0)
    coloured(part, gloss, ATLAS, "black")
    uv = H.face_uv(ATLAS, "oval", L.OVAL_BOX)
    paint(part, gloss, uv, lambda c, n, kind: n.y < -0.9)
    (x0, x1), (z0, z1) = L.WINDOW["x"], L.WINDOW["z"]
    glass = plate("glass", L.window_outline(0.1), L.WINDOW["sunk"], 4.0, video)
    keep_front(glass)
    paint(glass, video, lambda co: ((co.x - x0) / (x1 - x0), (co.z - z0) / (z1 - z0)), everywhere)
    return [part, glass]


def infrared(outline, mat, swatch, grow, lift):
    """The infrared window lying on the top's rounded edge: a half ellipse from the seam forwards."""
    top = sorted((x, z) for (x, z), (_, nz) in zip(outline.points, outline.normals) if nz > 0.9)
    half, deep = L.IR["half"] + grow, L.IR["depth"] + grow

    def height(x):
        for (x0, z0), (x1, z1) in zip(top, top[1:]):
            if x0 <= x <= x1:
                return z0 + (z1 - z0) * (x - x0) / max(1e-6, x1 - x0)
        raise ValueError(f"no top at {x}")

    rows = []
    for k in range(9):
        row = []
        for i in range(25):
            x = -half * math.cos(math.pi * i / 24)
            y = L.SEAM - deep * (1 - min(1.0, abs(x) / half) ** 2.6) ** 0.5 * k / 8
            row.append((x, y - lift * 0.5, height(x) - front_inset(y) + lift))
        rows.append(row)
    part = strip("infrared", rows, mat)
    if sum(p.normal.z for p in part.data.polygons) < 0:
        part.data.flip_normals()
    return coloured(part, mat, ATLAS, swatch)


def button(key, gloss):
    """A or B: a round cap standing out of the face, its edge rounded and its top a little domed."""
    r, h = L.BUTTONS["r"], L.BUTTONS["height"]
    rings = [[(x, y, z) for x, z in H.circle(0.0, 0.0, r * k, 32)] for k, y in
             ((1.0, 1.4), (1.0, 0.75 - h), (0.955, 0.32 - h), (0.85, 0.08 - h), (0.5, -0.1 - h), (0.02, -0.14 - h))]
    part = solid(key, rings, gloss)
    drop(part, lambda c, n: n.y > 0.9)
    coloured(part, gloss, ATLAS, "key")
    paint(part, gloss, H.face_uv(ATLAS, key, (-r, r, -r, r)), lambda c, n, kind: n.y < -0.75)
    return smoothed(part, 50.0), Vector((L.BUTTONS[key][0], 0.0, L.BUTTONS[key][1]))


def dpad(gloss):
    half = L.DPAD["size"] / 2
    part = plate("dpad", H.cross(0.0, 0.0, half, L.DPAD["arm"] / 2), -L.DPAD["height"], 1.4, gloss)
    bevel(part, 0.62, segments=3, angle=60.0)
    coloured(part, gloss, ATLAS, "key")
    paint(part, gloss, H.face_uv(ATLAS, "dpad", (-half, half, -half, half)), lambda c, n, kind: n.y < -0.9)
    return smoothed(part, 50.0), Vector((L.DPAD["at"][0], 0.0, L.DPAD["at"][1]))


def power(mat):
    r, h = L.POWER["r"], L.POWER["height"]
    rings = [[(x, y, z) for x, z in H.circle(0.0, 0.0, r * k, 20)] for k, y in
             ((1.0, 2.0), (1.0, 0.5 - h), (0.8, 0.12 - h), (0.4, -h))]
    return smoothed(coloured(solid("power", rings, mat), mat, ATLAS, "nub"), 60.0), Vector((L.POWER["at"][0], 0.0, L.POWER["at"][1]))


def c_button(outline, gloss):
    """C: a lobe standing off the right shoulder, following the case's own curve, that runs down to a point."""
    across = ((0.0, -1.6), (0.02, 0.5), (0.1, 0.85), (0.25, 1.0), (0.42, 0.95), (0.65, 0.45), (0.88, -0.6), (0.98, -1.2), (1.0, -3.2))
    rows, steps = [], 4
    table = L.C["rows"]
    for k in range((len(table) - 1) * steps + 1):
        i, t = min(k // steps, len(table) - 2), k / steps - min(k // steps, len(table) - 2)
        z, front, rear = (a + (b - a) * t for a, b in zip(table[i], table[i + 1]))
        x, nx, nz = outline.on_right(z)
        rows.append([(x + nx * d, y, z + nz * d) for y, d in
                     ((front + (rear - front) * u, L.C["out"] * k_ - front_inset(front + (rear - front) * u))
                      for u, k_ in across)])
    part = solid("c", rows, gloss)
    coloured(part, gloss, ATLAS, "key")
    foot = table[-1][0]
    uv = ATLAS.uv("c", L.REGIONS["c"][2] / 10, L.REGIONS["c"][3] / 10)
    paint(part, gloss, lambda co: uv(co.y - 0.6, foot + L.REGIONS["c"][3] / 10 - co.z), lambda c, n, kind: n.x > 0.75 and c.y > 5.0)
    return smoothed(part, 40.0)


# ---- What's on the back -------------------------------------------------------------------------------------------------

def back_details(mat, gloss):
    """The rating label, the battery door's screw and UNLOCK's slide."""
    x0, x1, z0, z1 = L.PLATE
    label = plate("plate", [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], L.BACK - 0.3, L.BACK + 0.1, mat)
    coloured(label, mat, ATLAS, "dark")
    uv = ATLAS.uv("plate", x1 - x0, z1 - z0)
    paint(label, mat, lambda co: uv(x1 - co.x, z1 - co.z), lambda c, n, kind: n.y > 0.9)
    (sx, sz), r = L.SCREW["at"], L.SCREW["r"]
    screw = tube("screw", sx, sz, r, L.BACK - 1.2, L.BACK + 0.15, gloss, "silver", 32)
    paint(screw, gloss, H.back_uv(ATLAS, "screw", (sx - r, sx + r, sz - r, sz + r)), lambda c, n, kind: n.y > 0.9)
    (lx, lz), (kx, length) = L.LATCH["at"], L.LATCH["knob"]
    width = L.LATCH["size"][1] - 0.7
    slide = plate("slide", H.stadium(kx, lz, length, width, n=8), L.BACK - 1.7, L.BACK + 0.35, mat)
    bevel(slide, 0.35, segments=2, angle=60.0)
    rib = tube("rib", kx - length / 2 + 0.6, lz, width / 2 - 0.5, L.BACK - 1.7, L.BACK - 0.5, mat, "blue", 20)
    arrow = plate("arrow", [(kx - 2.0, lz), (kx + 0.9, lz - 1.5), (kx + 0.9, lz + 1.5)], L.BACK + 0.3, L.BACK + 0.5, mat)
    return [label, screw, coloured(slide, mat, ATLAS, "blue"), rib, coloured(arrow, mat, ATLAS, "dark")]


def cartridge(mat):
    """The cartridge standing on its bowed foot, its foot's middle at its origin, its label to the back (+y)."""
    c = L.CART
    h, neck, half, body = c["height"], c["height"] - c["cap"], c["width"] / 2, c["body"] / 2
    cap, thin = (t / 2 for t in c["thick"])
    foot = [(x, c["foot"] * (x / body) ** 2) for x in (-body + 2 * body * k / 16 for k in range(17))]
    lower = plate("cartridge", foot + [(body, neck + 0.5), (-body, neck + 0.5)], -thin, thin, mat)
    upper = plate("cap", [(-half, neck), (half, neck), (half, h - 1.2), (half - 1.2, h), (-half + 1.2, h), (-half, h - 1.2)],
                  -cap, cap, mat)
    bevel(upper, 0.9, segments=2, angle=50.0)
    part = coloured(join([lower, upper], "cartridge"), mat, ATLAS, "cap")
    label, plain = ATLAS.uv("label", 2 * half, h), ATLAS.uv("plain", 2 * half, h)
    paint(part, mat, lambda co: label(half - co.x, h - co.z), lambda c_, n, kind: n.y > 0.9)
    paint(part, mat, lambda co: plain(co.x + half, h - co.z), lambda c_, n, kind: n.y < -0.9)
    return smoothed(part, 40.0)


# ---- The focused clip ---------------------------------------------------------------------------------------------------

OVER = L.BAY["foot"] + 2.0 - L.SEAT[2]     # how far above its seat the cartridge's foot clears the slot
SHOWING = 6.0                              # and higher while it shows its label, to clear the name on it
BEHIND = 26.0                              # and how far behind it there's room for it to turn round
DIP = 6.5                                  # the console sinks this far meanwhile, or the card's top would run off a big one


def cart_pose(f):
    """The cartridge: behind the open bay, over it, showing its label, round, forwards and down into the slot; seated
    through the game; out the same way."""
    c0, c1, c2, c3 = L.CART_IN
    o0, o1, o2 = L.CART_OUT
    if f < c0 or f >= o2:
        return Pose(scale=HIDDEN)                          # in its bay, so that the card is fitted to the console alone
    if f < c1:
        return Pose(y=BEHIND, z=OVER + SHOWING, spin=180.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, c0, c1 - 1)))
    if f < c2:
        turned, forwards = smooth(phase(f, c1 + 7, c2 - 6)), smooth(phase(f, c2 - 7, c2))
        return Pose(y=BEHIND * (1 - forwards), z=OVER + SHOWING * (1 - turned), spin=180.0 * (1 - turned))
    if f < c3:
        return Pose(z=OVER * (1 - ease_in(phase(f, c2, c3))))
    if f < o0:
        return Pose()
    if f < o1:
        return Pose(z=OVER * ease_out(phase(f, o0, o1)))
    return Pose(y=BEHIND * smooth(phase(f, o1, o2)), z=OVER, scale=max(HIDDEN, 1 - ease_in(phase(f, o1, o2 - 1))))


def dip(f):
    """How far the console has sunk, 0 to 1, while the cartridge is over it."""
    into = smooth(phase(f, L.CART_IN[0] - 6, L.CART_IN[1] - 2)) * (1 - smooth(phase(f, L.CART_IN[3] - 3, L.CART_IN[3] + 5)))
    return into + smooth(phase(f, L.CART_OUT[0] - 4, L.CART_OUT[1])) * (1 - smooth(phase(f, L.CART_OUT[2], L.LENGTH - 6)))


def console_pose(f):
    """The console: a give as the cartridge lands, shaken from side to side about its middle, then the rumble."""
    s0, s1 = L.SHAKE
    if s0 <= f < L.BLAST:
        t = phase(f, s0, s1)
        a = 12.0 * math.sin(2 * math.pi * 3.0 * t) * smooth(phase(f, s0, s0 + 5)) * (1 - phase(f, L.BLAST - 5, L.BLAST))
        half, turn = L.HEIGHT / 2, math.radians(a)
        return Pose(x=half * math.sin(turn), z=half * (1 - math.cos(turn)), roll=-a)
    if L.BLAST <= f < L.RUMBLE:
        k = 1 - phase(f, L.BLAST, L.RUMBLE)
        return Pose(x=0.55 * k * (1 if f % 2 else -1), z=0.3 * k * (1 if (f // 2) % 2 else -1))
    return Pose(z=-DIP * dip(f), squash=wobble(f, L.CART_IN[3], 0.045, 8, 5))


def timeline(f):
    press = lambda depth, *frames: Pose(y=depth * max(tap(f, f0, 3) for f0 in frames))  # noqa: E731
    return {
        "pokemini": console_pose(f),
        "cartridge": cart_pose(f),
        "dpad": Pose(pitch=8.0 * (L.held(f, "down") - L.held(f, "up")), y=0.25 * max(L.held(f, "down"), L.held(f, "up"))),
        "a": press(1.2, L.START, *L.FIRE),
        "power": press(0.7, L.POWER_ON - 2, L.POWER_OFF - 2),
        "c": Pose(x=-1.0 * tap(f, L.WARP[0] - 2, 5)),
    }


# ---- Main ---------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, f"pokemini_{name}.png"))  # noqa: E731
    printed = load("print")
    mats = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS,
                     dict(case=printed, gloss=printed, shell=load("shell"), video=load("screen")))
    shell_material(mats["shell"])
    case, gloss, clear = mats["case"], mats["gloss"], mats["shell"]

    outline = Outline(L.smooth_loop(L.OUTLINE, 4))
    seat = Vector(L.SEAT)
    c = c_button(outline, gloss)
    moving = {"dpad": dpad(gloss), "a": button("a", gloss), "power": power(case), "c": (c, Vector((0.0, 0.0, 0.0)))}
    front, back = lens(gloss, mats["video"]), smoothed(back_shell(back_outline(outline), case), 40.0)
    solids = [smoothed(p, 40.0) for p in insides(outline, case) + front + back_details(case, gloss)]
    b, where = button("b", gloss)
    b.data.transform(Matrix.Translation(where))
    solids += [back, b, infrared(outline, case, "rim", 0.7, 0.05), infrared(outline, gloss, "black", 0.0, 0.12)]
    shell = smoothed(front_shell(outline, clear), 40.0)
    for obj, place in moving.values():
        obj.data.transform(Matrix.Translation(place))
    buttons = [obj for obj, _ in moving.values()]
    glass = [o for o in solids if o.name.startswith("glass")]          # it lights itself
    shade([o for o in solids + [shell] + buttons if o not in glass], solids + buttons, reach=7.0, strength=0.55, rays=40)
    shade(glass, glass, strength=0.0)

    whole = join(solids + [shell], "pokemini")
    middle = Vector((0.0, L.BACK / 2, 0.0))                            # it turns about the middle of its depth
    whole.data.transform(Matrix.Translation(-middle))
    parts = {}
    for name, (obj, place) in moving.items():
        obj.data.transform(Matrix.Translation(-place))
        parts[name] = (obj, place - middle)
    cart = cartridge(case)
    shade([cart], [cart], strength=0.0)
    parts["cartridge"] = (cart, seat - middle)
    finish("pokemini", whole, parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Pokémon mini", shaded=True, turns=True)


if __name__ == "__main__":
    main()
