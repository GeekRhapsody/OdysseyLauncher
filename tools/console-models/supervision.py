"""The console theme's Watara Supervision system model (godot/themes/console/models/systems/supervision.glb): Watara's two-piece
Supervision standing on its foot, its screen bent forward on its bellows neck, a made-up game on its LCD.

Built in Blender from supervision_layout.py's measurements, whose docstring says how they were taken. Each unit is its outline carried round
an edge from its face to its walls and round another to its back; the screen unit's face has its bezel and the LCD's well let into it, and its
back the cartridge's open bay. The +pad is a sheet: a cross of four round ridges on a flat diamond. The neck is five rubber ribs, each its own
node, which share the bend out between them. The printing is one texture (supervision_print.py): the seams and the grooves too, which would
break into dashes in the grid if they were cut. The light the plastic holds is baked into its vertex colours (relief.shade's shade, and
supervision_layout.plastic by the way it faces).

The LCD and the battery light are the `video` material: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/supervision.mp4, drawn by supervision_video.py), starting it again each time the clip loops (A6 Card videos).

A node tree (card.finish()): the root (the turn to a three-quarter view, then the model spec's fit) holding the controls; the controls
holding the +pad, A, B, START, the five ribs and the screen unit (its origin on the hinge); the screen unit holding the cartridge.

The `focused` clip (10 s, looping): the cartridge shows its label, turns round and drops into the bay; the battery light and the LCD come on;
START; the game is played on the +pad, A and B while the neck is straightened, to its other position, and bent again; the screen goes off and
the cartridge comes out.

Five materials (case, gloss, key, rubber, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/supervision_print.py artifacts/supervision
    blender -b --factory-startup --python tools/console-models/supervision.py -- artifacts/supervision godot/themes/console/models/systems/supervision.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import supervision_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from ds_lite import tap  # noqa: E402
from mega_drive_cartridge import join, new_object  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import Sheet, inside, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

ROUGHNESS = dict(case=0.55, gloss=0.55, key=0.72, rubber=0.9, video=0.5)
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
TURN = Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")
PIVOT = Vector((0.0, *L.HINGE))
TO_HINGE = Matrix.Translation((0.0, -L.UNIT_HINGE[0], -L.UNIT_HINGE[1]))
HOVER = 62.0                                    # how far over its seat the cartridge hovers


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


def view_uv(name, across, up):
    """UVs for a face printed with the region `name`: across(co) and up(co) in the millimetres of its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = PRINT.uv(name, x1 - x0, y1 - y0)
    return lambda co: uv(across(co) - x0, y1 - up(co))


def every(c, n, kind):
    return True


# ---- The two cases ---------------------------------------------------------------------------------------------------------------

def walls(kind, outline, rows, mat, keep):
    """The walls round a case, unrolled into their region: rows of (inset, y), the face's side first."""
    s, whole = L.perimeter(outline)
    uv = PRINT.uv(kind + "_wall", whole, L.WALL_Y[1] - L.WALL_Y[0])
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new("UVMap")
    rings = [([bm.verts.new((x, y, z)) for x, z in (inset(outline, d) if d else outline)], y) for d, y in rows]
    for (a, ya), (b, yb) in zip(rings, rings[1:]):
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            if keep(i, (ya + yb) / 2):
                face = bm.faces.new([a[i], b[i], b[j], a[j]])
                for loop, (k, y) in zip(face.loops, ((s[i], ya), (s[i], yb), (s[i] + math.dist(outline[i], outline[j]), yb), (s[i] + math.dist(outline[i], outline[j]), ya))):
                    loop[layer].uv = uv(k, y - L.WALL_Y[0])
    return new_object("walls", bm, mat)


def shell(kind, outline, m, keep=lambda i, y: True, rows=()):
    """A case but for the flat of its face: the edge round the face, the walls, and the edge round the back. Also the flat's outline."""
    front, back = L.edge(kind), L.back_edge(kind)
    ring = lambda d, y: [(x, y, z) for x, z in (inset(outline, d) if d > 1e-6 else outline)]  # noqa: E731
    flat = front[0][0] + 0.6                                                     # a flat rim, so the edge's shading stops there
    edge = strip("edge", [ring(d, y) for d, y in front[::-1]] + [ring(flat, 0.0)], m["case"], closed=True)
    paint(edge, m["case"], view_uv(kind, lambda co: co.x, lambda co: co.z), every)
    (d1, y1), y0 = back[0], front[-1][1]
    inner = sorted({y0, y1, *rows})
    side = walls(kind, outline, [(d1 * (y - y0) / (y1 - y0), y) for y in inner], m["case"], keep)
    rear = strip("rear", [ring(back[-1][0] + 0.8, back[-1][1])] + [ring(d, y) for d, y in back[::-1]], m["case"], closed=True, keep=lambda r, i: keep(i, y1 + 1.0))
    paint(rear, m["case"], view_uv(kind + "_back", lambda co: -co.x, lambda co: co.z), every)
    return [smoothed(p, 40.0) for p in (edge, side, rear)], inset(outline, flat), inset(outline, back[-1][0] + 0.8)


def plate(kind, name, outline, y, up, m, soft=0.9):
    """A plate raised on a back, its edge rounded."""
    rings = [[(x, y + h, z) for x, z in (inset(outline, d) if d else outline)] for d, h in ((0.0, -0.3), (0.0, up - soft * 0.7), (soft * 0.3, up - soft * 0.2), (soft, up), (soft + 0.8, up))]
    part = solid(name, rings, m["case"])
    paint(part, m["case"], view_uv(kind, lambda co: -co.x, lambda co: co.z), every)
    return smoothed(part, 35.0)


def rounded_rectangle(x0, x1, z0, z1, r, n=4):
    return (L.arc(x1 - r, z1 - r, r, 0, 90, n) + L.arc(x0 + r, z1 - r, r, 90, 180, n) + L.arc(x0 + r, z0 + r, r, 180, 270, n) + L.arc(x1 - r, z0 + r, r, 270, 360, n))


def flat_face(name, outline, y, mat, uv, way):
    part = quads(name, [([(x, y, z) for x, z in outline], (0, way, 0))], mat)
    paint(part, mat, uv, every)
    return part


def controls(m):
    parts, face, back = shell("controls", L.controls_outline(), m)
    depth = L.CONTROLS["depth"]
    parts.append(flat_face("face", face, 0.0, m["case"], view_uv("controls", lambda co: co.x, lambda co: co.z), -1))
    parts.append(flat_face("back", back, depth, m["case"], view_uv("controls_back", lambda co: -co.x, lambda co: co.z), 1))
    parts.append(plate("controls_back", "door", L.door_outline(), depth, L.DOOR["up"], m))
    w, h = L.PILLS["size"]
    select = pill(m)
    select.data.transform(Matrix.Translation((L.PILLS["select"][0], 0.0, L.PILLS["select"][1])))
    return parts + [select]


def unit_face(m, flat):
    """The screen unit's flat: the case, the bezel's glass in it, and the LCD's well."""
    b, h = L.BEZEL, L.WINDOW["half"]
    glass = rounded_rectangle(*b["x"], *b["z"], b["r"])
    window = [(h, -h), (h, h), (-h, h), (-h, -h)]
    sheet = Sheet()
    for line in (flat, glass, window):
        sheet.line(line, lambda x, y: 0.0, closed=True)
    within = lambda x, z: inside(flat, x, z) and not inside(window, x, z)  # noqa: E731
    face = sheet.build("face", within, m["case"], place=lambda x, z, y: (x, y, z))
    uv = view_uv("unit", lambda co: co.x, lambda co: co.z)
    paint(face, m["case"], uv, every)
    paint(face, m["gloss"], uv, lambda c, n, kind: inside(glass, c.x, c.z))
    down = L.WINDOW["down"]
    well = quads("well", [([(x0, 0.0, z0), (x1, 0.0, z1), (x1, down, z1), (x0, down, z0)], (-(x0 + x1), 0, -(z0 + z1))) for (x0, z0), (x1, z1) in zip(window, window[1:] + window[:1])], m["gloss"])
    return [face, tint(well, m["gloss"], "bezel"), lcd(m, h, down), led(m)]


def lcd(m, half, down):
    """The LCD's pane, at the bottom of its well."""
    wide, tall = L.VIDEO
    pane = quads("pane", [([(-half, down, -half), (half, down, -half), (half, down, half), (-half, down, half)], (0, -1, 0))], m["video"])
    paint(pane, m["video"], lambda co: ((co.x + half) / (2 * half) * L.LCD_PX / wide, 1 - (half - co.z) / (2 * half) * L.LCD_PX / tall), every)
    return pane


def led(m):
    """The battery light: a clear dome in the bezel, wearing the video's strip."""
    (x, z), r = L.LED["at"], L.LED["r"]
    rings = [[(x + r * k * math.cos(2 * math.pi * i / 14), y, z + r * k * math.sin(2 * math.pi * i / 14)) for i in range(14)] for k, y in ((1.0, 0.1), (0.95, -0.25), (0.6, -0.5))]
    dome = solid("led", rings, m["video"])
    middle = (0.5, (L.VIDEO[1] - L.LCD_PX) / 2 / L.VIDEO[1])
    paint(dome, m["video"], lambda co: middle, every)
    return smoothed(dome, 60.0)


def bay(m, back):
    """The cartridge's bay: its floor and sides, running on under the raised plate to the connector, and the back round its mouth."""
    x, mouth, floor, depth = L.BAY["x"], L.BAY["z"], L.BAY["y"], L.UNIT["depth"]
    top, low, roof = L.UNIT["z"][1], L.SEAT["z"] - 1.0, depth - 1.0
    profile = [(y, top - d) for d, y in L.back_edge("unit")]
    y1, first = profile[0][0], L.UNIT["z"][1]
    slant = L.BACK["unit"][0] * (floor - L.FRONT["unit"][1]) / (y1 - L.FRONT["unit"][1])
    side = [(floor, low), (roof, low), (roof, mouth), (depth, mouth)] + profile[::-1] + [(floor, first - slant)]
    faces = [([(way * x, y, z) for y, z in side], (-way, 0, 0)) for way in (1, -1)]
    faces += [([(-x, floor, low), (x, floor, low), (x, floor, first - slant), (-x, floor, first - slant)], (0, 1, 0)),
              ([(-x, roof, low), (x, roof, low), (x, roof, mouth), (-x, roof, mouth)], (0, -1, 0)), ([(-x, floor, low), (x, floor, low), (x, roof, low), (-x, roof, low)], (0, 0, 1)),
              ([(-x, roof, mouth), (x, roof, mouth), (x, depth, mouth), (-x, depth, mouth)], (0, 0, 1))]
    inner = tint(quads("bay", faces, m["case"]), m["case"], "case")
    over = max(z for _, z in back)
    ring = [p for p in back if not (abs(p[0]) <= x + 1.0 and p[1] > over - 0.01)]
    k = next(i for i, (a, b) in enumerate(zip(ring, ring[1:])) if a[0] > 0 > b[0] and a[1] > 0)
    ring[k + 1:k + 1] = [(x, over), (x, mouth), (-x, mouth), (-x, over)]
    return [inner, flat_face("back", ring, depth, m["case"], view_uv("unit_back", lambda co: -co.x, lambda co: co.z), 1)]


def screen_unit(m):
    outline, (bx, by) = L.unit_outline(), (L.BAY["x"], L.BAY["y"])
    mouth = next(i for i, p in enumerate(outline) if p == (bx, L.UNIT["z"][1]))    # the stretch of the top the bay opens through
    parts, flat, back = shell("unit", outline, m, keep=lambda i, y: i != mouth or y < by, rows=(by,))
    parts += unit_face(m, flat) + bay(m, back)
    c = L.COVER
    cover = rounded_rectangle(-c["x"], c["x"], *c["z"], 2.0, 3)
    return parts + [plate("unit_back", "cover", cover, L.UNIT["depth"], c["up"], m)]


# ---- The neck --------------------------------------------------------------------------------------------------------------------

def rib(m):
    """One of the bellows' ribs about the hinge: a crest between two troughs, wide enough at its foot to meet the next when the neck bends."""
    y0, z0 = L.HINGE
    outline = L.neck_outline()
    rows = [(L.NECK["deep"] + 0.9, -2.6), (L.NECK["deep"], -1.5), (0.8, -0.75), (0.1, -0.35), (0.1, 0.35), (0.8, 0.75), (L.NECK["deep"], 1.5), (L.NECK["deep"] + 0.9, 2.6)]
    part = strip("rib", [[(x, y - y0, z) for x, y in inset(outline, d)] for d, z in rows], m["rubber"], closed=True)
    return tint(part, m["rubber"], "neck")


def even(ribs, turn):
    """Lights the ribs as one straight wall, each corner facing straight out and a little darker towards the troughs: their own slopes, about a pixel
    each in the grid, broke up into bricks there."""
    y0 = L.HINGE[0]
    outline = [Vector((x, y - y0)) for x, y in L.neck_outline()]
    ways = [((b - a).normalized() + (a - z).normalized()) for z, a, b in zip(outline[-1:] + outline[:-1], outline, outline[1:] + outline[:1])]
    count = len(outline)
    for part in ribs:
        mesh = part.data
        for p in mesh.polygons:
            p.use_smooth = True
        out = [Vector((ways[v.index % count].y, -ways[v.index % count].x, 0.0)).normalized() for v in mesh.vertices]
        mesh.normals_split_custom_set([out[loop.vertex_index] for loop in mesh.loops])
        layer = mesh.color_attributes["Shade"]
        for loop, item in zip(mesh.loops, layer.data):
            n, off = turn @ out[loop.vertex_index], abs(mesh.vertices[loop.vertex_index].co.z)
            dim = 1.0 - 0.8 * min(1.0, off / 1.2)
            item.color = (*(dim * L.plastic(n) * k for k in L.cast(n)), 1.0)


def rib_pose(k, angle):
    """The rib's turn and place about the hinge: each takes its share of the bend, from the controls' end up."""
    share = (k + 0.5) / L.NECK["ribs"]
    a, z = math.radians(angle * share), (k - (L.NECK["ribs"] - 1) / 2) * L.NECK["pitch"]
    half = math.radians(angle * share / 2)                                       # the stack leans over by half of what it turns
    return Pose(pitch=math.degrees(a), y=-z * math.sin(half), z=z * math.cos(half))


# ---- The keys --------------------------------------------------------------------------------------------------------------------

def dpad(m):
    d = L.DPAD
    s, r = d["half"], d["r"]
    k = s - r * math.sqrt(2)
    outline = [p for cx, cz, a in ((k, 0, 0), (0, k, 90), (-k, 0, 180), (0, -k, 270)) for p in L.arc(cx, cz, r, a - 45, a + 45, 5)]
    ends = s - 2.6                                                               # where the ridges turn down to the tips

    def up(x, z):
        """The ridges: half round, a little higher towards the tips; the dome in the middle."""
        a, b = max(abs(x), abs(z)), min(abs(x), abs(z))
        bump = 0.0
        if b < d["ridge"]:
            rise = 1.15 + 0.75 * min(1.0, a / ends)
            over = max(0.0, (a - ends) / (s - ends))
            bump = rise * math.sqrt(max(0.0, 1 - (b / d["ridge"]) ** 2)) * math.sqrt(max(0.0, 1 - over ** 2))
        q = math.hypot(x, z)
        dome = 1.15 + 0.75 * math.sqrt(max(0.0, 1 - (q / d["dome"]) ** 2)) if q < d["dome"] else 0.0
        return -d["up"] - max(bump, dome)
    top, sheet = inset(outline, 0.9), Sheet()
    sheet.line(top, lambda x, z: -d["up"], closed=True)
    w = d["ridge"]
    far = s - 0.9 * math.sqrt(2) - w - 0.6                                         # short of the pad's edge
    for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):                           # each flat's inside corner
        sheet.line([(sx * w, sz * far), (sx * w, sz * w), (sx * far, sz * w)], lambda x, z: -d["up"])
    sheet.fill(lambda x, z: inside(top, x, z), up, 0.95, 0.5)
    face = sheet.build("dpad", lambda x, z: inside(top, x, z), m["key"], place=lambda x, z, y: (x, y, z))
    side = strip("side", [[(x, y, z) for x, z in (inset(outline, i) if i else outline)] for i, y in ((0.9, -d["up"]), (0.35, -d["up"] + 0.2), (0.0, -d["up"] + 0.8), (0.0, 1.0))], m["key"], closed=True)
    return smoothed(tint(join([face, side], "dpad"), m["key"], "key"), 50.0)


def button(m):
    r, up, n = L.AB["r"], L.AB["up"], 30
    rows = [(r, 1.5), (r, -up + 1.25), (r - 0.25, -up + 0.8), (r - 0.9, -up + 0.42), (r * 0.62, -up + 0.12), (r * 0.3, -up)]
    part = solid("button", [[(q * math.cos(2 * math.pi * k / n), y, q * math.sin(2 * math.pi * k / n)) for k in range(n)] for q, y in rows], m["gloss"])
    return smoothed(tint(part, m["gloss"], "turquoise"), 50.0)


def pill(m):
    (w, h), up = L.PILLS["size"], L.PILLS["up"]
    outline = rounded_rectangle(-w / 2, w / 2, -h / 2, h / 2, h / 2 - 0.01, 5)
    part = solid("pill", [[(x, y, z) for x, z in (inset(outline, d) if d else outline)] for d, y in ((0.0, 1.0), (0.0, -up + 0.9), (0.3, -up + 0.3), (0.9, -up))], m["key"])
    return smoothed(tint(part, m["key"], "key"), 50.0)


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """Its foot's middle at its origin, its label on its back (+y): the body, the thicker head with its scoop, the contacts' board."""
    c = L.CART
    (y0, y1), (h0, h1), low, high, z = c["body"], c["top"], c["contacts"][1], c["height"], c["head_z"]
    half, wide = c["half"], c["head"]
    block = lambda name, x, ya, yb, za, zb, d: solid(name, [[(px, y, pz) for px, pz in rounded_rectangle(-x + i, x - i, za + i, zb - i, 0.8, 2)]  # noqa: E731
                                                            for i, y in ((d, ya), (0.0, ya + d), (0.0, yb - d), (d, yb))], m["case"])
    body = block("body", half, y0, y1, low, z + 1.0, 0.5)
    sx, s0, s1 = c["scoop"]
    head = [block("head", wide, h0, y1 - 0.2, z, high, 0.6)]
    # The head's back stands out over the body, but for the scoop in its middle.
    lip = [(wide, z + 0.6), (wide, high - 1.0), (wide - 1.0, high), (-wide + 1.0, high), (-wide, high - 1.0), (-wide, z + 0.6), (-wide + 0.6, z), (-sx - 1.6, z), (-sx, s0),
           (-sx + 2.4, s1 - 1.6), (-sx + 4.4, s1 - 1.0), (sx - 4.4, s1 - 1.0), (sx - 2.4, s1 - 1.6), (sx, s0), (sx + 1.6, z), (wide - 0.6, z)]
    raised = solid("lip", [[(x, y, zz) for x, zz in (inset(lip, d) if d else lip)] for d, y in ((0.0, y1 - 0.6), (0.0, h1 - 0.6), (0.5, h1))], m["case"])
    parts = head + [raised, body]
    for part in parts:
        paint(part, m["case"], view_uv("cart", lambda co: -co.x, lambda co: co.z), every)
        paint(part, m["case"], PRINT.swatch("case"), lambda c, n, kind: n.y < 0.9 or c.z > z)
        smoothed(part, 35.0)
    cw = c["contacts"][0]
    board = tint(solid("board", [[(x, y, zz) for x, zz in ((-cw, 0.0), (cw, 0.0), (cw, low + 1.0), (-cw, low + 1.0))] for y in (2.9, 4.5)], m["case"]), m["case"], "board")
    pins = quads("pins", [([(x, y, 0.4), (x + 1.7, y, 0.4), (x + 1.7, y, low), (x, y, low)], (0, way, 0)) for k in range(17) for x in (-23.9 + k * 2.88,) for y, way in ((4.53, 1), (2.87, -1))], m["case"])
    return join(parts + [board, tint(pins, m["case"], "pins")], "cartridge")


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

def bend(f):
    """The neck's angle: straightened while the game is played, then bent again."""
    return L.BENT - (L.BENT - L.FLAT) * smooth(phase(f, L.FLATTENS, L.IS_FLAT)) * (1 - smooth(phase(f, L.BENDS, L.IS_BENT)))


def cartridge_pose(f):
    if f < L.APPEARS or f >= L.GONE:
        return Pose(scale=HIDDEN)
    if f < L.TURNS:
        return Pose(z=HOVER + 1.5 * math.sin(math.pi * phase(f, L.APPEARS + 8, L.TURNS)), spin=180.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, L.APPEARS, L.APPEARS + 8)))
    if f < L.DROPS:
        t = phase(f, L.TURNS, L.DROPS)
        return Pose(z=HOVER + 5.0 * math.sin(math.pi * t), spin=180.0 + 180.0 * smooth(t))
    if f < L.SEATED:
        return Pose(z=HOVER * (1 - ease_in(phase(f, L.DROPS, L.SEATED))), spin=360.0)
    return Pose(z=HOVER * ease_out(phase(f, L.RISES, L.GONE - 6)), spin=360.0, scale=max(HIDDEN, 1 - ease_in(phase(f, L.GONE - 8, L.GONE))))


def timeline(f):
    angle = bend(f)
    poses = {f"rib_{k + 1}": rib_pose(k, angle) for k in range(L.NECK["ribs"])}
    pressed = [(tap(f, f0, 3), x, z) for f0, x, z in L.STEPS]
    across, along = (sum(p[0] * p[axis] for p in pressed) for axis in (1, 2))
    poses["dpad"] = Pose(roll=5.0 * across, pitch=-5.0 * along)
    for name, presses in L.SHOTS.items():
        poses["button_" + name] = Pose(y=1.4 * max(tap(f, f0) for f0 in presses))
    return dict(poses, start=Pose(y=1.0 * tap(f, L.START)), screen_unit=Pose(pitch=angle), cartridge=cartridge_pose(f))


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def shaded(parts, moving, unit, cart, ribs):
    """The shade and the light, baked where everything stands at rest."""
    bent = Matrix.Translation(PIVOT) @ Matrix.Rotation(math.radians(L.BENT), 4, "X")
    for part in unit:
        part.matrix_world = bent @ TO_HINGE
    cart.matrix_world = Matrix.Translation((0.0, 200.0, 0.0))
    for k, part in enumerate(ribs):
        pose = rib_pose(k, L.BENT)
        part.matrix_world = Matrix.Translation(PIVOT + pose.offset) @ Matrix.Rotation(math.radians(pose.pitch), 4, "X")
    fixed = parts + moving
    blockers = [o for o in fixed + unit + ribs if not o.name.startswith("led")]
    shade(fixed + unit + ribs, blockers, reach=22.0, strength=0.6, rays=64)
    shade([cart], [cart], reach=12.0, strength=0.6, rays=48)
    lit(fixed, L.plastic, TURN.to_3x3())
    lit(unit, L.plastic, (TURN @ bent).to_3x3())
    lit([cart], lambda n: 0.5 + 0.5 * max(L.plastic(n), L.plastic((-n[0], -n[1], n[2]))), (TURN @ bent).to_3x3())
    even(ribs, TURN.to_3x3())
    neutral(((fixed, TURN.to_3x3()), (unit + [cart], (TURN @ bent).to_3x3())))
    for part in unit + ribs + [cart]:
        part.matrix_world = Matrix.Identity(4)


def neutral(groups):
    """Takes the launcher's lights' colours back out of each part, by the way it faces on the card (the cartridge, which turns round, by the way
    it faces when it faces the viewer)."""
    for objects, turn in groups:
        for obj in objects:
            layer = obj.data.color_attributes["Shade"]
            screens = {k for k, mat in enumerate(obj.data.materials) if mat.name == "video"}
            for face in obj.data.polygons:
                for i in face.loop_indices if face.material_index not in screens else ():
                    n = turn @ Vector(obj.data.corner_normals[i].vector)
                    tint = L.cast((-n.x, -n.y, n.z) if obj.name.startswith("cartridge") and n.y > 0 else n)
                    layer.data[i].color = (*(v * k for v, k in zip(layer.data[i].color, tint)), 1.0)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"supervision_{name}.png")) for name in ("print", "still"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(case=printed, gloss=printed, key=printed, rubber=printed, video=still))

    base, unit, cart, ribs = controls(m), screen_unit(m), cartridge(m), [rib(m) for _ in range(L.NECK["ribs"])]
    keys = {"dpad": (dpad(m), L.DPAD["at"]), "button_a": (button(m), L.AB["a"]), "button_b": (button(m), L.AB["b"]), "start": (pill(m), L.PILLS["start"])}
    for part, (x, z) in keys.values():
        part.location = (x, 0.0, z)
    shaded(base, [part for part, _ in keys.values()], unit, cart, ribs)
    whole = join(unit, "screen_unit")
    whole.data.transform(TO_HINGE)
    seat = Vector((0.0, L.SEAT["y"], L.SEAT["z"])) - Vector((0.0, *L.UNIT_HINGE))
    parts = {name: (part, Vector((x, 0.0, z))) for name, (part, (x, z)) in keys.items()}
    parts.update({f"rib_{k + 1}": (part, PIVOT) for k, part in enumerate(ribs)})
    parts.update(screen_unit=(whole, PIVOT), cartridge=(cart, seat, "screen_unit"))
    for name, spec in parts.items():
        spec[0].name = spec[0].data.name = name
    finish("supervision", join(base, "supervision"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Watara Supervision", shaded=True)


if __name__ == "__main__":
    main()
