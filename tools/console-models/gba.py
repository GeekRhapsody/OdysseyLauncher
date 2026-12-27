"""The console theme's Game Boy Advance system model (godot/themes/console/models/systems/gba.glb): Nintendo's indigo
Game Boy Advance, AGB-001, standing up.

Built in Blender from gba_layout.py's measurements (its docstring has the photographs they're from): the case's walls are
rows round the face's outline, from half way round its rounded edge back over the seam to the back's (walls()); the face
is a flat sheet (relief.py) with the wells of the controls and the light let into it; the back a
sheet that swells to 24.5 mm in the middle and drops at the top to the mouth of the cartridge's bay, a real hole. The
lens stands a little off the face. The white ends are two bands swept round the corners, their depths changing along them:
the bumper with its tongue at the foot, and the L and R buttons, thin at the tip, their back edges swelling out for a
finger. The lamp's light and the shade in the hollows are baked into the vertex colours (gba_layout.plastic(),
relief.shade()), so the case's rounded edge, the grips and the white ends show their shape on the card. The printing is
gba_print.py's: the face, the back, the cartridge's two sides and the buttons' tops in one atlas, projected square on.

The lens is the `video` material (A6 Card videos): while the card is focused the launcher plays the theme's video for
it there (godot/themes/console/videos/gba.mp4, drawn by gba_video.py), which shows the whole lens, its printing and the
screen, frame for frame with the clip, starting it again each time the clip loops; otherwise, and where there's no
decoder, the lens shows its own texture, the screen switched off.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (waiting in its seat in the bay,
shrunk to nothing), the D-pad, A, B, START and SELECT, the L and R buttons (each turning about its inner end), the power
switch's slider and the POWER light (shrunk to nothing until it's on).

The `focused` clip (10 s, looping; its timing is gba_layout.py's, which the video follows) plays a game: a cartridge (a
made-up game, Kaleidrop) appears over the handheld showing its label, turns round, drops into the bay and settles; the
switch slides to ON and the light comes on; on the screen the start-up, then Kaleidrop's title, START, and a round of
play, its gems moved with the D-pad, turned with A and B and slammed down with R in step with the presses; the switch
slides to OFF, the light and the picture go, and the cartridge rises out and shrinks away.

Two materials (case, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/gba_print.py artifacts/made-up-games artifacts/gba
    python tools/console-models/gba_video.py artifacts/made-up-games godot/themes/console/videos/gba.mp4
    blender -b --factory-startup --python tools/console-models/gba.py -- artifacts/gba godot/themes/console/models/systems/gba.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gba_layout as L  # noqa: E402
import handheld as H  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from emblems import plate  # noqa: E402
from game_boy_shell import welded  # noqa: E402
from mega_drive_cartridge import bevel, join  # noqa: E402
from nes_kit import quads, well  # noqa: E402
from props import lathe  # noqa: E402
from relief import Sheet, inside, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.55, video=0.25)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
FACE = H.face_uv(ATLAS, "face", L.FACE_BOX)
BACK = H.back_uv(ATLAS, "back", L.FACE_BOX)
TURNED = (Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")).to_3x3()


# ---- The case ----------------------------------------------------------------------------------------------------------

def outward(points, closed=True):
    """Each point's way out of a line running anticlockwise round what it encloses."""
    n, out = len(points), []
    for i in range(n):
        (ax, az), (bx, bz) = (points[(i - 1) % n], points[(i + 1) % n]) if closed else (points[max(0, i - 1)], points[min(n - 1, i + 1)])
        length = math.hypot(bx - ax, bz - az)
        out.append(((bz - az) / length, (ax - bx) / length))
    return out


OUTLINE = L.outline()
WAYS = outward(OUTLINE)


def walls(m):
    """The case's sides, from its back's rounded edge to half way round its face's: rows round the outline, with the seam
    and the line round the battery's box cut into them. Also the back's last row and the face's, (x, y, z) each."""
    e = L.EDGE

    def corner(z):
        return e["top"] if z > 76.0 else e["back"]
    flat = [L.back_depth(x - nx * corner(z), z - nz * corner(z)) for (x, z), (nx, nz) in zip(OUTLINE, WAYS)]

    def row(y, into=0.0, box_only=False):
        out = []
        for (x, z), (nx, nz), deep in zip(OUTLINE, WAYS, flat):
            d = into if not box_only or (z < 5.0 and abs(x) < L.BOX_LINES[0]) else 0.0
            out.append((x - nx * d, min(y, deep - corner(z)), z - nz * d))
        return out

    def turned(k, n):
        a, out = math.pi / 2 * k / n, []
        for (x, z), (nx, nz), deep in zip(OUTLINE, WAYS, flat):
            r = corner(z)
            d = r * (1 - math.cos(a))
            out.append((x - nx * d, deep - r + r * math.sin(a), z - nz * d))
        return out

    def rounded(k, n):
        a = math.pi / 2 * k / n
        d, y = e["into"] * (1 - math.cos(a)), e["deep"] * (1 - math.sin(a))
        return [(x - nx * d, y, z - nz * d) for (x, z), (nx, nz) in zip(OUTLINE, WAYS)]
    rows = [turned(k, 3) for k in (3, 2, 1)] + [row(99.0), row(15.6), row(15.4, 0.4, True), row(15.1, 0.4, True), row(14.9), row(11.0)]
    rows += [row(L.SEAM + 0.3), row(L.SEAM + 0.15, 0.5), row(L.SEAM - 0.15, 0.5), row(L.SEAM - 0.3)]
    front = [rounded(k, 6) for k in range(7)]
    part = welded(strip("walls", rows + front[:4], m["case"], closed=True))
    coloured(part, m["case"], ATLAS, "case")
    paint(part, m["case"], ATLAS.swatch("deep"), lambda c, n, kind: abs(c.y - L.SEAM) < 0.16 or (abs(c.y - 15.25) < 0.16 and c.z < 5.0
                                                                                                  and abs(c.x) < L.BOX_LINES[0]))
    return part, rows[0], front[3:]


def controls():
    """The wells in the face: name, outline, depth, their floors' swatch."""
    d = L.DPAD
    out = [("dpad", H.cross(*d["at"], d["arm"] + d["gap"], d["half"] + d["gap"]), 2.6, "gap")]
    out += [(k, H.circle(*L.BUTTONS[k], L.BUTTONS["r"] + L.BUTTONS["gap"], 28), 2.6, "gap") for k in ("a", "b")]
    out += [(k, H.circle(*L.SMALL[k], L.SMALL["r"] + L.SMALL["gap"], 20), 2.2, "gap") for k in ("start", "select")]
    out.append(("light", H.circle(*L.LED["at"], L.LED["r"], 16), 0.35, "led_off"))
    return out


def grown(outline, by):
    return [(x + nx * by, z + nz * by) for (x, z), (nx, nz) in zip(outline, outward(outline))]


def face(m, rows):
    """The face: the rest of its rounded edge and its flat, the controls' wells let into it. rows: the walls' last row and
    those after it."""
    holes = controls()
    sheet = Sheet()
    for r in rows:
        sheet.line([(x, z) for x, _, z in r], [-y for _, y, _ in r], closed=True)
    for _, hole, _, _ in holes:
        sheet.line(hole, lambda x, z: 0.0, closed=True)
        sheet.line(grown(hole, 0.9), lambda x, z: 0.0, closed=True)
    outer, gone = [(x, z) for x, _, z in rows[0]], [hole for _, hole, _, _ in holes]
    flat = [(x, z) for x, _, z in rows[-1]]
    under = grown(L.lens_outline(), -1.0)                  # nothing of it is seen under the lens
    for by in (-1.0, 0.4, 1.4):
        sheet.line(grown(L.lens_outline(), by), lambda x, z: 0.0, closed=True)
    gone.append(under)

    def into(x, z):
        return inside(outer, x, z) and not any(inside(hole, x, z) for hole in gone)
    sheet.fill(lambda x, z: inside(flat, x, z) and into(x, z), lambda x, z: 0.0, 5.0)
    top = sheet.build("face", into, m["case"], place=lambda x, z, h: (x, -h, z))
    paint(top, m["case"], FACE, lambda c, n, kind: True)
    parts = [smoothed(top)]
    for _, hole, deep, floor in holes:
        parts += well(hole, lambda x, z, h: (x, -h, z), deep, m["case"], "deep", floor,
                      tint=lambda obj, mat, tone: coloured(obj, mat, ATLAS, tone))
    return parts


def back(m, row):
    """The back: a sheet over the plan from the walls' first row, its ridge and the battery box's sides edges in it, open
    at the bay's mouth."""
    bay, half = L.BAY["x"], L.SLOT["x"]
    sheet = Sheet()
    outer = [(x, z) for x, _, z in row]
    sheet.line(outer, [y for _, y, _ in row], closed=True)
    across = sorted({s * x for s in (1, -1) for x in (0.0, 9.5, 19.0, half, bay, 34.0, 37.5, 41.0, 44.5, 48.0, 51.5, 55.0, 58.0, 61.0)})
    for t in (0.0, 0.5, 1.0):
        xs = [x for x in across if abs(x) > bay] if t == 0.5 else across
        for part in ([x for x in xs if x < 0], [x for x in xs if x > 0]) if t == 0.5 else (xs,):
            line = [(x, L.ridge(x)[0] + t * (L.ridge(x)[1] - L.ridge(x)[0])) for x in part]
            sheet.line(line, [L.TOP_DEPTH if t == 1.0 else L.back_depth(x, z) for x, z in line])
    for x in L.BOX_LINES:
        for side in (1, -1):
            foot = L.bottom_z(x) + 3.0
            line = [(side * x, foot + (42.0 - foot) * k / 9) for k in range(10)]
            sheet.line(line, L.back_depth)
    sheet.fill(lambda x, z: inside(outer, x, z) and not (abs(x) < bay and z > L.BAY["z"] - 1.0) and not
               (abs(x) < 30.0 and 6.0 < z < 70.0 and (round(x) + round(z)) % 2), L.back_depth, 3.7, clear=0.45)

    def keep(x, z):
        low, high = L.ridge(x)
        return inside(outer, x, z) and not (abs(x) < half and low < z < high)
    part = sheet.build("back", keep, m["case"], place=lambda x, z, h: (x, h, z), flip=True)
    paint(part, m["case"], BACK, lambda c, n, kind: n.y > 0.25)
    paint(part, m["case"], ATLAS.swatch("case"), lambda c, n, kind: n.y <= 0.25)
    return [smoothed(part, 40.0)] + mouth(m)


def mouth(m):
    """The bay's mouth: the lips round its hole, the hole's walls down to its floor."""
    half, (y0, y1), floor, z = L.SLOT["x"], L.SLOT["y"], L.SLOT["z"], L.BAY["z"]
    near, far = L.TOP_DEPTH, L.back_depth(0.0, z - 0.1)
    low = z - 0.08
    lips = quads("lips", [([(-half, near, z), (half, near, z), (half, y0, z), (-half, y0, z)], (0, 0, 1)),
                          ([(-half, y1, low), (half, y1, low), (half, far, low), (-half, far, low)], (0, 0, 1))], m["case"])
    hole = [(-half, y0), (-half, y1), (half, y1), (half, y0)]
    ways = [(1, 0, 0), (0, -1, 0), (-1, 0, 0), (0, 1, 0)]
    sides = [([(*a, z), (*b, z), (*b, floor), (*a, floor)], way) for a, b, way in zip(hole, hole[1:] + hole[:1], ways)]
    inner = quads("bay", sides + [([(x, y, floor) for x, y in hole], (0, 0, 1))], m["case"])
    return [coloured(lips, m["case"], ATLAS, "case"), coloured(inner, m["case"], ATLAS, "slot")]


def lens(m):
    """The lens, standing LENS_OUT off the face: its front the video's surface, mapped across the lens's box."""
    part = plate("lens", L.lens_outline(), -L.LENS_OUT, 0.6, m["case"])
    bevel(part, 0.25, segments=1, angle=40.0)
    coloured(part, m["case"], ATLAS, "lens")
    x0, x1, z0, z1 = L.LENS_BOX
    paint(part, m["video"], lambda co: ((co.x - x0) / (x1 - x0), (co.z - z0) / (z1 - z0)),
          lambda c, n, kind: n.y < -0.99)
    return part


# ---- The white ends -----------------------------------------------------------------------------------------------------

def nearest_way(x, z):
    """The outline's point nearest to one, and its way out."""
    i = min(range(len(OUTLINE)), key=lambda k: math.dist(OUTLINE[k], (x, z)))
    return OUTLINE[i], WAYS[i]


def band(name, sections, side, mat):
    """A band through sections, each (inner point, outer point, front, back, corner radius): the two points on the face's
    plan, how far back it starts and ends, its outer corners rounded. side: 1 the right end's, -1 mirrored."""
    rings = []
    for (ax, az), (bx, bz), y0, y1, r in sections:
        length = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / length, (bz - az) / length
        r = min(r, 0.48 * (y1 - y0), 0.8 * length)
        across = [(0.0, y0)]
        across += [(length - r + r * math.sin(a), y0 + r - r * math.cos(a)) for a in (math.pi / 8 * k for k in range(5))]
        across += [(length - r + r * math.cos(a), y1 - r + r * math.sin(a)) for a in (math.pi / 8 * k for k in range(5))]
        across.append((0.0, min(y1, L.TOP_DEPTH - 2.0)))   # its back edge a lip, sloping into the case behind it
        rings.append([(side * (ax + u * ux), y, az + u * uz) for u, y in across])
    return solid(name, rings, mat)


def bumper():
    """The bumper's sections: a tongue at its foot, then the band up the end, a step back behind the button at its top."""
    b, out, run, last = L.BUMPER, [], 0.0, None
    path = [(p, w) for p, w in zip(OUTLINE, WAYS) if p[0] > b["foot"] - 0.01 and p[1] < b["behind"][0] + 0.6]
    (y0, y1), middle = b["y"], sum(b["y"]) / 2
    tops = [((x, z), w, b["out"]) for (x, z), w in path if z <= b["top"]]
    end, way = tops[-1][0], tops[-1][1]
    tops += [((end[0] - 0.02, end[1] + 0.05), way, b["behind"][1]), ((end[0] - 0.8, b["behind"][0]), way, b["behind"][1])]
    for (x, z), (nx, nz), far in tops:
        run += math.dist((x, z), last) if last else 0.12
        last = (x, z)
        t = min(1.0, run / b["tongue"])
        k = math.sqrt(1 - (1 - t) ** 2)
        far *= 0.35 + 0.65 * k
        out.append(((x - nx * 3.5, z - nz * 3.5), (x + nx * far, z + nz * far), middle - (middle - y0) * k,
                    middle + (y1 - middle) * k, b["round"]))
    return out


def shoulder():
    """The R button's sections, from its foot over the corner to its tip."""
    line = L.catmull_rom(L.SHOULDER, 3, closed=False)
    out = []
    for x, z in line:
        (px, pz), (nx, nz) = nearest_way(x, z)
        out.append(((px - nx * 2.0, pz - nz * 2.0), (x, z), L.along(L.SHOULDER_FRONT, x), L.along(L.SHOULDER_BACK, x), 1.7))
    return out


def ends(m):
    """The bumpers, and the L and R buttons, each about its inner end."""
    low, buttons = [], {}
    x0, x1, y0, y1 = L.SHOULDER_BOX
    for side, key in ((1, "r"), (-1, "l")):
        low.append(smoothed(coloured(band("bumper", bumper(), side, m["case"]), m["case"], ATLAS, "grey"), 50.0))
        part = band("shoulder", shoulder(), side, m["case"])
        coloured(part, m["case"], ATLAS, "grey")
        uv = ATLAS.uv("btn_" + key, x1 - x0, y1 - y0)
        left = x0 if side > 0 else -x1
        paint(part, m["case"], lambda co, uv=uv, left=left: uv(co.x - left, y1 - co.y), lambda c, n, kind: n.z > 0.45 and abs(c.x) < 63.0)
        hinge = Vector((side * L.SHOULDER[-1][0], L.SHOULDER_FRONT[0][1], L.SHOULDER[-1][1] - 1.0))
        part.data.transform(Matrix.Translation(-hinge))
        buttons["shoulder_" + key] = (smoothed(part, 50.0), hinge)
    return low, buttons


# ---- The controls ----------------------------------------------------------------------------------------------------

def dome(name, r, height, m, top=None):
    """A round button facing the viewer, its foot's middle at its origin; top: its face's atlas region."""
    d = min(0.9, r * 0.35)
    profile = [(0.0, -1.0), (r, -1.0), (r, height - d)]
    profile += [(r * math.cos(math.pi / 2 * k / 4), height - d + d * math.sin(math.pi / 2 * k / 4)) for k in range(1, 5)]
    part = lathe(name, profile, m["case"], 28)
    part.data.transform(Matrix.Rotation(math.radians(90.0), 4, "X"))
    coloured(part, m["case"], ATLAS, "grey")
    if top:
        uv = ATLAS.uv(top, 2 * r, 2 * r)
        paint(part, m["case"], lambda co: uv(co.x + r, r - co.z), lambda c, n, kind: n.y < -0.5)
    return smoothed(part, 50.0)


def dpad(m):
    d = L.DPAD
    part = plate("dpad", H.cross(0.0, 0.0, d["arm"], d["half"]), -d["height"], 1.0, m["case"])
    bevel(part, 0.8, segments=2, angle=50.0)
    coloured(part, m["case"], ATLAS, "grey")
    a = d["arm"]
    uv = ATLAS.uv("dpad", 2 * a, 2 * a)
    paint(part, m["case"], lambda co: uv(co.x + a, a - co.z), lambda c, n, kind: n.y < -0.9)
    return smoothed(part, 40.0)


def slope(x):
    """The bottom edge at x: its place, the way along it (left to right) and the way out."""
    dz = L.bottom_z(x + 2.0) - L.bottom_z(x - 2.0)
    length = math.hypot(4.0, dz)
    return Vector((x, 0.0, L.bottom_z(x))), Vector((4.0 / length, 0.0, dz / length)), Vector((dz / length, 0.0, -4.0 / length))


def patch(m, x, half, y, name, out=0.12, middle=0.0):
    """A dark opening in the bottom edge: half its length either side of `middle` along the edge from x, y0 to y1 deep."""
    at, way, down = slope(x)
    corners = [at + way * (middle + s * half) + down * out for s in (-1, 1)]
    part = quads("patch", [([(a.x, yy, a.z) for a, yy in ((corners[0], y[0]), (corners[0], y[1]), (corners[1], y[1]), (corners[1], y[0]))], down)], m["case"])
    return coloured(part, m["case"], ATLAS, name)


def power_switch(m):
    """The slider in its window under the bottom edge's left end, at OFF, its middle at its origin."""
    s = L.POWER_SWITCH
    (y0, y1), (middle, half) = s["y"], s["slider"]
    at, way, down = slope(s["x"])
    place = at + way * middle + Vector((0.0, (y0 + y1) / 2, 0.0))
    w = (y1 - y0) / 2 - 0.35
    ring = [(-half, -w), (half, -w), (half, w), (-half, w)]
    part = solid("power", [[tuple(way * a + down * h + Vector((0.0, b, 0.0))) for a, b in ring] for h in (-0.4, 0.9)], m["case"])
    bevel(part, 0.35, segments=2)
    return smoothed(coloured(part, m["case"], ATLAS, "lens")), place


def edges(m):
    """What the edges carry: the link port and the two square holes in the top, the switch's window, the headphones' socket
    and the volume wheel in the bottom."""
    z, (x0, x1), (y0, y1) = L.HEIGHT + 0.1, L.EXT["x"], L.EXT["y"]

    def port(g, up):                                       # its corners cut, its foot narrower: the plug goes in one way
        return [(x, y, z + up) for x, y in ((x0 + 3.4 + g, y0 + g), (x1 - 3.4 - g, y0 + g), (x1 - 2.6 - g, y0 + 1.0 + g), (x1 - g, y0 + 2.6 + g),
                                            (x1 - g, y1 - g), (x0 + g, y1 - g), (x0 + g, y0 + 2.6 + g), (x0 + 2.6 + g, y0 + 1.0 + g))]
    parts = [coloured(quads("rim", [(port(0.0, 0.0), (0, 0, 1))], m["case"]), m["case"], ATLAS, "metal"),
             coloured(quads("port", [(port(0.45, 0.08), (0, 0, 1))], m["case"]), m["case"], ATLAS, "slot")]
    g = L.LUGS
    for x in (-g["x"], g["x"]):
        a, b, (c, d) = x - g["half"], x + g["half"], g["y"]
        parts.append(coloured(quads("lug", [([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], (0, 0, 1))], m["case"]), m["case"], ATLAS, "slot"))
    s, v, p = L.POWER_SWITCH, L.VOLUME, L.PHONES
    parts.append(patch(m, s["x"], s["half"], s["y"], "slot"))
    parts.append(patch(m, v["x"], v["half"], v["y"], "slot"))
    parts += [patch(m, v["x"], 0.28, (v["y"][0] + 0.8, v["y"][1]), "metal", 0.2, k * 0.95) for k in range(-4, 5)]
    at, way, down = slope(p["x"])
    for r, up, tone in ((p["r"], 0.12, "metal"), (p["r"] - 0.35, 0.2, "slot")):
        ring = [at + way * (r * math.cos(a)) + down * up + Vector((0.0, p["y"] - r * math.sin(a), 0.0))
                 for a in (2 * math.pi * k / 20 for k in range(20))]
        parts.append(coloured(quads("phones", [([tuple(q) for q in ring], down)], m["case"]), m["case"], ATLAS, tone))
    return parts


def light(m):
    part = plate("power_light", H.circle(0.0, 0.0, L.LED["r"] - 0.05, 16), -0.1, 0.2, m["case"])
    return coloured(part, m["case"], ATLAS, "lit"), Vector((L.LED["at"][0], 0.0, L.LED["at"][1]))


def cartridge(m):
    """The cartridge standing on its contacts, its bottom's middle at its origin, its label to the back (+y)."""
    c = L.CART
    w, h, t = c["width"], c["height"], c["thickness"]
    sw, sh = c["step"]
    x = w / 2 - sw
    outline = [(-x, 0.0), (x, 0.0), (x, h - sh), (w / 2, h - sh), (w / 2, h - 1.6), (w / 2 - 1.4, h - 0.2), (w / 4, h + 0.3),
               (-w / 4, h + 0.3), (-w / 2 + 1.4, h - 0.2), (-w / 2, h - 1.6), (-w / 2, h - sh), (-x, h - sh)]
    part = plate("cartridge", outline, -t / 2, t / 2, m["case"])
    bevel(part, 0.5, segments=2, angle=40.0)
    coloured(part, m["case"], ATLAS, "cart")
    label = ATLAS.uv("label", w, h)
    paint(part, m["case"], lambda co: label(w / 2 - co.x, h - co.z), lambda c_, n, kind: n.y > 0.9)
    plain = ATLAS.uv("plain", w, h)
    paint(part, m["case"], lambda co: plain(co.x + w / 2, h - co.z), lambda c_, n, kind: n.y < -0.9)
    return smoothed(part, 25.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    """A press at f0: in over two frames, held, out over three."""
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def pressed(f, button):
    return max([tap(f, f0, hold) for f0, name, hold in L.INPUTS if name == button] + [0.0])


def timeline(f):
    c0, c1, c2, c3 = L.CART_IN
    o0, o1, o2 = L.CART_OUT
    if f < c0 or f >= o2:
        cart = Pose(scale=HIDDEN)                      # waiting in its seat
    elif f < c1:
        cart = Pose(z=L.HOVER, spin=180.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, c0, c1 - 1)))
    elif f < c2:
        cart = Pose(z=L.HOVER + 3.0 * math.sin(math.pi * phase(f, c1, c2)), spin=180.0 * (1 - smooth(phase(f, c1, c2))))
    elif f < c3:
        cart = Pose(z=L.HOVER * (1 - ease_in(phase(f, c2, c3))))
    elif f < o0:
        cart = Pose(z=1.0 * math.exp(-(f - c3) / 3.0) * abs(math.sin(math.pi * (f - c3) / 5.0)))
    elif f < o1:
        cart = Pose(z=L.HOVER * ease_out(phase(f, o0, o1)))
    else:                                              # gone two frames before it's back in its seat, unseen
        cart = Pose(z=L.HOVER, scale=max(HIDDEN, 1 - ease_in(phase(f, o1, o2 - 2))))
    along = slope(L.POWER_SWITCH["x"])[1]
    on = smooth(phase(f, *L.POWER_ON)) * (1 - smooth(phase(f, *L.POWER_OFF)))
    lit = smooth(phase(f, L.POWER_ON[1], L.POWER_ON[1] + 3)) * (1 - smooth(phase(f, L.POWER_OFF[0] + 2, L.POWER_OFF[1])))
    return {
        "cartridge": cart,
        "power": Pose(x=L.POWER_SWITCH["travel"] * on * along.x, z=L.POWER_SWITCH["travel"] * on * along.z),
        "power_light": Pose(scale=max(HIDDEN, lit)),
        "dpad": Pose(spin=-7.0 * pressed(f, "left") + 7.0 * pressed(f, "right"),
                     pitch=7.0 * pressed(f, "down") - 7.0 * pressed(f, "up")),
        "button_a": Pose(y=1.3 * pressed(f, "a")),
        "button_b": Pose(y=1.3 * pressed(f, "b")),
        "start": Pose(y=1.0 * tap(f, L.START, 3)),
        "select": Pose(),
        "shoulder_r": Pose(roll=2.5 * pressed(f, "r")),
        "shoulder_l": Pose(roll=-2.5 * pressed(f, "l")),
    }


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    m = materials(dict(case="#FFFFFF", video="#FFFFFF"), ROUGHNESS,
                  dict(case=bpy.data.images.load(os.path.join(images, "gba_print.png")),
                       video=bpy.data.images.load(os.path.join(images, "gba_screen.png"))))

    sides, rear, front = walls(m)
    low, shoulders = ends(m)
    whole = join([smoothed(sides, 40.0)] + face(m, front) + back(m, rear) + [lens(m)] + low + edges(m), "gba")
    switch, switch_at = power_switch(m)
    lamp, lit_at = light(m)
    parts = {
        "cartridge": (cartridge(m), Vector(L.SEAT)),
        "dpad": (dpad(m), Vector((L.DPAD["at"][0], 0.0, L.DPAD["at"][1]))),
        "button_a": (dome("button_a", L.BUTTONS["r"], L.BUTTONS["height"], m, "btn_a"),
                     Vector((L.BUTTONS["a"][0], 0.0, L.BUTTONS["a"][1]))),
        "button_b": (dome("button_b", L.BUTTONS["r"], L.BUTTONS["height"], m, "btn_b"),
                     Vector((L.BUTTONS["b"][0], 0.0, L.BUTTONS["b"][1]))),
        "start": (dome("start", L.SMALL["r"], L.SMALL["height"], m), Vector((L.SMALL["start"][0], 0.0, L.SMALL["start"][1]))),
        "select": (dome("select", L.SMALL["r"], L.SMALL["height"], m),
                   Vector((L.SMALL["select"][0], 0.0, L.SMALL["select"][1]))),
        "power": (switch, switch_at),
        "power_light": (lamp, lit_at),
    }
    parts.update(shoulders)
    for part, where in parts.values():
        part.location = where
    plastic = [whole] + [part for name, (part, _) in parts.items() if name not in ("cartridge", "power_light")]
    shade(plastic, plastic, reach=7.0, strength=0.65, rays=64)
    lit([whole, parts["power"][0]], L.plastic, TURNED)
    lit([part for part in plastic[1:] if part is not parts["power"][0]], L.plastic, TURNED, L.WHITE_LEVEL)
    shade([parts["cartridge"][0], lamp], [], strength=0.0)
    finish("gba", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Game Boy Advance", shaded=True)


if __name__ == "__main__":
    main()
