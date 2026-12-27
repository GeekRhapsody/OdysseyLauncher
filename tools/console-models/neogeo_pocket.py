"""The console theme's Neo Geo Pocket Color and Neo Geo Pocket system models
(godot/themes/console/models/systems/ngpc.glb and ngp.glb).

Built in Blender from measurements (neogeo_pocket_layout.py): SNK's Neo Geo Pocket Color in Platinum Blue and the monochrome
Neo Geo Pocket in carbon black. Each stands up facing the viewer, its left end nearer. The case is three pieces: the walls
(strip(): the front half, the seam, a second band, the step in to the back half), the face (relief.py's Sheet: its rounded
edge, the roll of its foot, the Color's step down each side, the sloping rim round the stick, the holes for the controls) and
the back (another Sheet: the cartridge's recess, the scoop for the fingers, the Color's two towers). The lens stands on the
face, the screen in it.

A node tree: the root (the pose and the fit) holding the case, and the case the cartridge (waiting in its recess, shrunk to
nothing), POWER, the lit power light, the stick, A and B.

The `focused` clip (8 s, looping): a cartridge appears over the console showing its label, turns round and drops into its
recess; POWER is pressed and the red light comes on; the screen starts up and shows a made-up game's title, Bubble Barrage;
A starts it, and a round is played, the stick turning the cannon and A firing it; the last shot brings down the bubbles, and
the console hops; POWER again, and the cartridge rises out and goes. The screen is the card's `video` material: the launcher
plays videos/<id>.mp4 on it (neogeo_pocket_video.py), in step with the clip.

Two materials (`case`, the whole of it in the print; `video`, the screen) and two textures, the light and the shade its
hollows hold baked into the vertex colours. Run from the repo root:

    python tools/console-models/neogeo_pocket_print.py artifacts/made-up-games artifacts/neogeo_pocket
    python tools/console-models/neogeo_pocket_video.py artifacts/made-up-games ngpc godot/themes/console/videos/ngpc.mp4
    blender -b --factory-startup --python tools/console-models/neogeo_pocket.py -- artifacts/neogeo_pocket ngpc godot/themes/console/models/systems/ngpc.glb

and the last two again with ngp.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handheld as H  # noqa: E402
import neogeo_pocket_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, hop, phase, smooth  # noqa: E402
from emblems import plate  # noqa: E402
from game_boy_shell import welded  # noqa: E402
from mega_drive_cartridge import bevel, join  # noqa: E402
from nes_kit import quads, well  # noqa: E402
from props import lathe  # noqa: E402
from relief import Sheet, inside, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.5, video=0.25)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
FACE = H.face_uv(ATLAS, "face", L.FACE_BOX)
BACK = H.back_uv(ATLAS, "back", L.FACE_BOX)
EDGE = ATLAS.uv("edge", L.EDGE_BOX[1] - L.EDGE_BOX[0], L.EDGE_BOX[3])
TURNED = (Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")).to_3x3()


# ---- The case -------------------------------------------------------------------------------------------------------------

def outward(points):
    """Each point's way out of a line running anticlockwise round what it encloses."""
    n, out = len(points), []
    for i in range(n):
        (ax, az), (bx, bz) = points[i - 1], points[(i + 1) % n]
        length = math.hypot(bx - ax, bz - az)
        out.append(((bz - az) / length, (ax - bx) / length))
    return out


def grown(line, by):
    return [(x + nx * by, z + nz * by) for (x, z), (nx, nz) in zip(line, outward(line))]


def walls(m, line, mat):
    """The sides, from the back's rounded edge to the face's. Also the back's last row and the outline's depths on the face."""
    ways, step, seam = outward(line), m["step"], m["seam"]
    half, high, narrow = m["size"][0] / 2, m["size"][1], (m["inset"]["sides"], m["inset"]["top"])

    def moved(point, way, side, top):
        """A point of the outline moved in, `side` at the ends and the foot, `top` along the top: its upper corners, tighter than
        that, are squeezed across and down instead, so they don't fold."""
        (x, z), (nx, nz) = point, way
        if z < 0.8 * high:
            return x - nx * side, z - nz * side
        return math.copysign(abs(x) - side * L.smooth((abs(x) - half + 9.0) / 9.0), x), z - top * L.smooth((z - high + 9.0) / 9.0)
    deep = [L.back_depth(m, *moved(p, w, narrow[0] + 1.0, narrow[1] + 1.0)) for p, w in zip(line, ways)]
    corner = [min(m["corner"], max(0.2, (y - step) * 0.45)) for y in deep]
    front = [L.face_depth(m, line, x, z, 0.0) for x, z in line]

    def row(y, side, top):
        return [(x, max(f, min(y, back - r)), z)
                for (x, z), back, r, f in zip((moved(p, w, side, top) for p, w in zip(line, ways)), deep, corner, front)]

    def turned(k, n):
        a, out = math.pi / 2 * k / n, []
        for p, w, back, r in zip(line, ways, deep, corner):
            by = r * (1 - math.cos(a))
            x, z = moved(p, w, narrow[0] + by, narrow[1] + by)
            out.append((x, back - r + r * math.sin(a), z))
        return out
    rows = [turned(k, 3) for k in (3, 2, 1, 0)]
    rows += [row(step + 0.1, *narrow), row(step, narrow[0] * 0.55, narrow[1] * 0.55), row(step - 0.5, 0.0, 0.0),
             row(seam + 0.25, 0.0, 0.0), row(seam - 0.2, 0.0, 0.0)]     # the seam: a dark line, as a groove's lip would sparkle
    rows.append([(x, f, z) for (x, z), f in zip(line, front)])
    part = welded(strip("walls", rows, mat, closed=True))

    def along(co):                                         # round the walls: along the edge, and back from the face
        return EDGE(co.x - L.EDGE_BOX[0], co.y)
    paint(part, mat, along, lambda c, n, kind: abs(n.z) >= 0.7)
    paint(part, mat, lambda co: EDGE(co.z - L.EDGE_BOX[0], co.y), lambda c, n, kind: abs(n.z) < 0.7)
    paint(part, mat, ATLAS.swatch("deep"), lambda c, n, kind: abs(c.y - seam - 0.025) < 0.1)
    return smoothed(part, 40.0), rows[0], front


def controls(m):
    """The holes in the face: name, outline, depth, their walls' and floors' swatches."""
    b, o, s, p = m["button"], m["option"], m["stick"], m["power"]
    out = [("stick", H.circle(*s["at"], s["hole"], 40), L.WELL["stick"], "case", "gap")]
    out += [(k, H.circle(*m[k], b["well"], 28), L.WELL["button"], "deep", "gap") for k in ("a", "b")]
    out.append(("option", H.circle(*o["at"], o["well"], 20), L.WELL["option"], "case", "deep"))
    out.append(("power", H.stadium(*p["at"], *p["well"]), L.WELL["power"], "case", "deep"))
    out.append(("light", H.circle(*m["light"]["at"], m["light"]["well"], 16), L.WELL["light"], "case", "led_off"))
    return out


def face(m, line, front, mat):
    """The face: a sheet from the walls' last row in, its holes let into it."""
    holes, (sx, sz), rim = controls(m), m["stick"]["at"], m["stick"]["rim"]
    hole_r = m["stick"]["hole"]
    lens = L.lens_outline(m)

    def height(x, z):
        slope = L.RIM * max(0.0, min(1.0, (rim - math.hypot(x - sx, z - sz)) / (rim - hole_r)))
        return -L.face_depth(m, line, x, z) - slope
    sheet = Sheet()
    sheet.line(line, [-f for f in front], closed=True)
    for d in [m["round"] * t for t in (0.12, 0.35, 0.65, 1.0)]:
        ring = grown(line, -d)
        sheet.line(ring, [-L.face_depth(m, line, x, z, d) for x, z in ring], closed=True)
    for _, hole, _, _, _ in holes:
        sheet.line(hole, height, closed=True)
    sheet.line(H.circle(sx, sz, rim, 48), lambda x, z: 0.0, closed=True)
    sheet.line(H.circle(sx, sz, rim + 0.7, 48), lambda x, z: 0.0, closed=True)
    under = grown(lens, -min(1.0, m["lens"]["r"] * 0.6))      # nothing of it is seen under the lens
    for ring in (under, grown(lens, 0.35)):
        sheet.line(ring, height, closed=True)
    out = m["size"][0] / 2 - m["round"] - 0.6
    inner = L.RAIL["x"][0] if m["rail"] else out
    for side in (-1, 1):
        ends = sorted((side * (m["lens"]["box"][1] + 1.4), side * (inner - 0.5)))
        for z in (L.CREASE, L.CREASE - 0.9):
            sheet.line([(ends[0] + (ends[1] - ends[0]) * k / 6, z) for k in range(7)], height)
        if m["rail"]:
            z0, z1 = L.RAIL["z"][0] + 2.0, m["size"][1] - m["round"] - 1.6
            for x in L.RAIL["x"]:
                sheet.line([(side * x, z0 + (z1 - z0) * k / 12) for k in range(13)], height)
    gone = [hole for _, hole, _, _, _ in holes] + [under]
    inner_ring = grown(line, -m["round"])

    def into(x, z):
        return inside(line, x, z) and not any(inside(hole, x, z) for hole in gone)
    sheet.fill(lambda x, z: inside(inner_ring, x, z) and into(x, z), height, 3.6)
    top = sheet.build("face", into, mat, place=lambda x, z, h: (x, -h, z))
    paint(top, mat, FACE, lambda c, n, kind: True)
    parts = [smoothed(top, 22.0)]
    for name, hole, deep, wall, floor in holes:
        at = -L.RIM if name == "stick" else 0.0
        parts += well(hole, lambda x, z, h, at=at: (x, -(h + at), z), deep, mat, wall, floor,
                      tint=lambda obj, mat_, tone: coloured(obj, mat_, ATLAS, tone))
    return parts


def back(m, row, mat):
    """The back: a sheet from the walls' first row in, edges along its recess, its scoop and its towers."""
    t, s, (rz, _), full = m["towers"], m["scoop"], m["recess"].values(), m["size"][2]
    outer = [(x, z) for x, _, z in row]
    sheet = Sheet()
    sheet.line(outer, [y for _, y, _ in row], closed=True)
    high = m["size"][1] - m["inset"]["top"] - m["corner"] - 0.3        # the towers' tops; the recess runs on up

    def deep(x, z):
        return L.back_depth(m, x, z)
    levels = [z for z in (t["foot"], 14.0, 20.0, 28.0, 35.0, 43.0, 52.0) if t["foot"] <= z < rz - 2] + [rz, rz + 0.08, high]
    for side in (1, -1):
        for off in (0.0, t["slope"]):
            line = [(side * (t["left"] if side > 0 else L.along(t["right"], z)) + side * off, z) for z in levels]
            if off == 0.0:
                line.append((line[-1][0], m["size"][1] - 1.3))
            sheet.line(line, deep)
    left, right = t["left"], -L.along(t["right"], rz)
    for z in (rz, rz + 0.08):
        sheet.line([(right + (left - right) * k / 6, z) for k in range(7)], deep)
    for half, top, foot, low in ((s["half"][0], s["top"], s["half"][1], 6.4), (s["flat"], s["floor"], s["flat"], 3.8)):
        wide = foot + (half - foot) * low / s["top"]
        path = [(-wide, low), (-half, top), (0.0, top), (half, top), (wide, low)]
        sheet.line(path, deep)
    ring = grown(outer, -1.0)
    sheet.fill(lambda x, z: inside(ring, x, z), deep, 4.4)
    part = sheet.build("back", lambda x, z: inside(outer, x, z), mat, place=lambda x, z, h: (x, h, z), flip=True)
    paint(part, mat, BACK, lambda c, n, kind: n.y > 0.12)
    paint(part, mat, ATLAS.swatch("case"), lambda c, n, kind: n.y <= 0.12)
    paint(part, mat, ATLAS.swatch("slot"), lambda c, n, kind: abs(c.z - rz - 0.04) < 0.05 and n.z > 0.9)
    return smoothed(part, 30.0)


def lens(m, mat, video):
    """The lens, standing a little off the face, and the screen filling the window in it."""
    line, (x, z, w, h) = L.lens_outline(m), m["lcd"]
    rect = [(x - w / 2, z - h / 2), (x + w / 2, z - h / 2), (x + w / 2, z + h / 2), (x - w / 2, z + h / 2)]
    sheet = Sheet()
    sheet.line(line, lambda a, b: L.LENS_OUT - 0.2, closed=True)
    sheet.line(grown(line, -0.25), lambda a, b: L.LENS_OUT, closed=True)
    sheet.line(rect, lambda a, b: L.LENS_OUT, closed=True)
    front = sheet.build("lens", lambda a, b: inside(line, a, b) and not inside(rect, a, b), mat, place=lambda a, b, y: (a, -y, b))
    paint(front, mat, FACE, lambda c, n, kind: True)
    side = strip("lens_side", [[(a, 1.2, b) for a, b in line], [(a, 0.2 - L.LENS_OUT, b) for a, b in line]], mat, closed=True)
    screen = quads("screen", [([(a, -L.LENS_OUT, b) for a, b in rect], (0, -1, 0))], video)
    paint(screen, video, lambda co: ((co.x - rect[0][0]) / w, (co.z - rect[0][1]) / h), lambda c, n, kind: True)
    return [front, coloured(side, mat, ATLAS, "glass"), screen]


def flat_ring(x, y, z, r, n=20):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n), z) for k in range(n)]


def sockets(m, line, mat):
    """What the edges carry, as flat patches: the link port in the top; the volume wheel, the headphones' and the power
    supply's sockets in the foot, and the Pocket's contrast wheel."""
    def patch(corners, way, tone):
        return coloured(quads("patch", [(corners, way)], mat), mat, ATLAS, tone)

    def box(x, half, y0, y1, z):
        return [(x - half, y0, z), (x + half, y0, z), (x + half, y1, z), (x - half, y1, z)]
    top = m["size"][1] + 0.1
    parts = [patch(box(40.0, 6.3, 2.6, 7.0, min(top, 73.65) if not m["rail"] else top - 0.05), (0, 0, 1), "metal"),
             patch(box(40.0, 5.8, 3.0, 6.6, top), (0, 0, 1), "slot")]
    foot, down = lambda x: min(z for px, z in line if abs(px - x) < 4.0) - 0.12, (0, 0, -1)
    for x in (-16.8, 19.7) if m["contrast"] else (-16.8,):
        parts.append(patch(box(x, 5.0, m["seam"] + 2.6, m["seam"] + 5.6, foot(x)), down, "slot"))
        parts.append(patch(box(x, 4.2, m["seam"] + 3.4, m["seam"] + 5.0, foot(x) - 0.1), down, "key"))
    for x, r in ((-2.7, 2.5), (7.6, 1.5)):
        parts.append(patch(flat_ring(x, m["seam"] + 4.0, foot(x), r), down, "slot"))
    return parts


# ---- The controls -----------------------------------------------------------------------------------------------------------

def turned_top(name, profile, mat, region, box, n=28):
    """A round control facing the viewer from (radius, height) points, its foot first, its top drawn from an atlas region."""
    part = lathe(name, profile, mat, n)
    part.data.transform(Matrix.Rotation(math.radians(90.0), 4, "X"))
    coloured(part, mat, ATLAS, "key")
    uv = ATLAS.uv(region, 2 * box, 2 * box)
    paint(part, mat, lambda co: uv(co.x + box, box - co.z), lambda c, n_, kind: n_.y < -0.3)
    return smoothed(part, 40.0)


def stick(m, mat):
    """The stick: the Color's smoked cap, the Pocket's lower one with a disc on it; its skirt goes down into the hole."""
    if m["rail"]:
        profile = [(7.3, -4.8), (7.3, -1.6), (6.9, -0.4), (6.7, 1.6), (6.2, 2.5), (5.0, 2.9), (4.2, 2.7), (3.9, 2.2), (0.0, 2.1)]
    else:
        profile = [(7.5, -4.8), (7.5, -1.9), (6.9, -0.6), (6.6, 0.9), (5.6, 1.5), (4.0, 1.6), (3.7, 1.95), (0.0, 2.0)]
    return turned_top("stick", [p for p in profile if p[0] > 0] + [(0.02, profile[-1][1])], mat, "stick", L.STICK_BOX, 36)


def button(name, r, height, mat, region, box, n=28):
    d = 0.9 if r > 3 else 0.4
    profile = [(r, -1.2), (r, height - d)]
    profile += [(r - d + d * math.cos(math.pi / 2 * k / 4), height - d + d * math.sin(math.pi / 2 * k / 4)) for k in range(1, 5)]
    return turned_top(name, profile + [(0.02, height + 0.1)], mat, region, box, n)


def dots(m, mat):
    """The nine raised dots under A and B, each row rising a little to the right."""
    d, parts = m["dots"], []
    for i, x in enumerate(d["x"]):
        for z in d["z"]:
            z += d["rise"] * i
            depth = L.face_depth(m, L.outline(m), x, z)
            part = lathe("dot", [(0.72, -0.3), (0.6, 0.2), (0.3, 0.4), (0.02, 0.45)], mat, 10)
            part.data.transform(Matrix.Translation((x, depth, z)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
            paint(part, mat, FACE, lambda c, n, kind: True)
            parts.append(smoothed(part, 60.0))
    return parts


def power(m, mat):
    w, h = m["power"]["size"]
    part = plate("power", H.stadium(0.0, 0.0, w, h), -0.9, 0.6, mat)
    bevel(part, 0.45, segments=2, angle=50.0)
    return smoothed(coloured(part, mat, ATLAS, "key"), 40.0)


def cartridge(mat):
    """The cartridge, its foot's middle at its origin, its label on its back (+y)."""
    w, h, t = L.CART["width"], L.CART["height"], L.CART["thickness"]
    part = plate("cartridge", [(-w / 2, 0.0), (w / 2, 0.0), (w / 2, h - 1.5), (w / 2 - 1.5, h), (-w / 2 + 1.5, h), (-w / 2, h - 1.5)],
                 -t / 2, t / 2, mat)
    bevel(part, 0.6, segments=2, angle=40.0)
    coloured(part, mat, ATLAS, "cart")
    uv = ATLAS.uv("label", w, h)
    paint(part, mat, lambda co: uv(w / 2 - co.x, h - co.z), lambda c, n, kind: n.y > 0.9)
    return smoothed(part, 30.0)


# ---- The focused clip -----------------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def cart_pose(f, up):
    """It appears over the console showing its label, turns round and drops in; later it rises out and goes."""
    c0, c1, c2, c3, c4 = L.CART_IN
    o0, o1, o2 = L.CART_OUT
    if f < c0 or f >= o2:
        return Pose(scale=HIDDEN)
    if f < c1:
        return Pose(z=up, spin=180.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, c0, c1 - 1)))
    if f < c2:
        return Pose(z=up + 2.0 * math.sin(math.pi * phase(f, c1, c2)), spin=180.0)
    if f < c3:
        t = phase(f, c2, c3)
        return Pose(z=up + 7.0 * math.sin(math.pi * t), spin=180.0 + 180.0 * smooth(t))
    if f < o0:
        return Pose(z=up * (1 - ease_in(phase(f, c3, c4))), spin=360.0)
    return Pose(z=up * ease_out(phase(f, o0, o1 + 4)), spin=360.0, scale=max(HIDDEN, 1 - ease_in(phase(f, o1 + 3, o2 - 1))))


def leaning(f):
    """How far the stick is held to a side at frame f: -1 left, 1 right."""
    return sum(side * smooth(phase(f, f0 - 2, f0 + 1)) * (1 - smooth(phase(f, f1, f1 + 3))) for f0, f1, side in L.STICK)


def timeline(up):
    def poses(f):
        on = smooth(phase(f, L.POWER_ON + 3, L.POWER_ON + 5)) * (1 - smooth(phase(f, L.POWER_OFF + 3, L.POWER_OFF + 5)))
        lift = hop(f, L.BURST, L.BURST + 16, 14.0)
        squash = 0.05 * math.sin(math.pi * phase(f, L.BURST + 15, L.BURST + 21)) - 0.04 * math.sin(math.pi * phase(f, L.BURST, L.BURST + 6))
        return {"cartridge": cart_pose(f, up), "case": Pose(z=lift, squash=squash),
                "power": Pose(y=0.8 * max(tap(f, L.POWER_ON), tap(f, L.POWER_OFF))),
                "power_light": Pose(scale=max(HIDDEN, on)),
                "stick": Pose(roll=11.0 * leaning(f)),
                "a": Pose(y=1.1 * max(tap(f, f0) for f0 in [L.START] + L.FIRE)), "b": Pose()}
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, kind, out = os.path.abspath(args[0]), args[1], os.path.abspath(args[2])
    m = L.MODELS[kind]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    mats = materials(dict(case="#FFFFFF", video="#FFFFFF"), ROUGHNESS,
                     dict(case=bpy.data.images.load(os.path.join(images, f"{kind}_print.png")),
                          video=bpy.data.images.load(os.path.join(images, f"{kind}_screen.png"))))
    mat, line = mats["case"], L.outline(m)

    sides, rear, front = walls(m, line, mat)
    whole = join([sides] + face(m, line, front, mat) + [back(m, rear, mat)] + lens(m, mat, mats["video"])
                 + sockets(m, line, mat) + dots(m, mat), "case")
    (lx, lz), (px, pz), (sx, sz), (ox, oz) = m["light"]["at"], m["power"]["at"], m["stick"]["at"], m["option"]["at"]
    option = button("option", m["option"]["r"], 1.1, mat, "option", 2.2, 20)
    option.data.transform(Matrix.Translation((ox, 0.0, oz)))
    whole = join([whole, option], "case")
    lamp = turned_top("power_light", [(m["light"]["r"], -0.4), (m["light"]["r"] * 0.8, 0.0), (0.02, 0.15)], mat, "option", 2.2, 14)
    coloured(lamp, mat, ATLAS, "lit")
    b = m["button"]
    parts = {"cartridge": (cartridge(mat), Vector(L.seat(m))), "power": (power(m, mat), Vector((px, 0.0, pz))),
             "power_light": (lamp, Vector((lx, 0.2, lz))), "stick": (stick(m, mat), Vector((sx, 0.0, sz)))}
    for name in ("a", "b"):
        parts[name] = (button(name, b["r"], b["height"], mat, "button", L.BUTTON_BOX), Vector((m[name][0], 0.0, m[name][1])))
    for part, where in parts.values():
        part.location = where
    plastic = [whole] + [parts[name][0] for name in ("power", "stick", "a", "b")]
    shade(plastic, plastic, reach=7.0, strength=0.65, rays=64)
    lit(plastic, L.plastic, TURNED)
    shade([parts["cartridge"][0], lamp], [], strength=0.0)
    finish(kind, whole, parts, timeline(L.hover(m)), L.LENGTH, L.YAW, L.PITCH, out, m["name"], shaded=True, turns=True)


if __name__ == "__main__":
    main()
