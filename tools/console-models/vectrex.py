"""The console theme's Vectrex system model (godot/themes/console/models/systems/vectrex.glb): Milton Bradley's Vectrex, its controller resting on
the edge of its bay.

Built in Blender from vectrex_layout.py's measurements, taken from photographs. The case is its parts as they were moulded, each a side view drawn
across and narrowed (drafted()): the two halves that meet at the seam round the middle, the hood and its tail over them, the tube's housing behind.
The recess, the mask's hole, the bay between the legs, the cartridge slot and the hand hold are cut into them, and every edge is rounded. The
picture's sheet is one surface: the mask's slopes from the frame down to the tube's opening, the lip round it and the tube's own round face. The
controller lies tipped, its front edge on the table and its back on the bay's edge, its coiled cord behind it in the bay, plugged into the first
player's port. The light a black case catches and the shade its hollows hold are baked into the vertex colours.

The sheet is the material `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/vectrex.mp4, drawn by vectrex_video.py, the game's overlay sliding in and out in it), starting it again each time the
clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture: the power-on screen, VECTREX drawn in lines.

The `focused` clip (8 s, looping; its timing is vectrex_layout.py's, which the video follows): a cartridge slides into the side; while the video
plays the game, the joystick rocks, button 1 fires and button 4 raises the shield; then the cartridge comes out again.

Three materials (case, metal, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/vectrex_print.py artifacts/vectrex
    blender -b --factory-startup --python tools/console-models/vectrex.py -- artifacts/vectrex godot/themes/console/models/systems/vectrex.glb
    python tools/console-models/vectrex_video.py godot/themes/console/videos/vectrex.mp4
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vectrex_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth, wobble  # noqa: E402
from fds_kit import soft  # noqa: E402
from mega_drive import prism_y, prism_z  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import lathe, shade, strip  # noqa: E402
from supergrafx import diced, every  # noqa: E402

ROUGHNESS = dict(case=0.55, metal=0.34, video=0.6)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
GLOW = {"white", "red", "blue", "label"}           # the tones light is baked into only in part


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def printed(obj, mat, name, place, faces):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


# ---- The case ------------------------------------------------------------------------------------------------------------------------

def side_view(corners, steps=5):
    """A side view's outline: each corner ((y, z), r) rounded by r."""
    out = []
    for k, (c, r) in enumerate(corners):
        if r == 0.0:
            out.append(c)
            continue
        v = Vector(c)
        a, b = (Vector(corners[(k + d) % len(corners)][0]) - v for d in (-1, 1))
        a.normalize(), b.normalize()
        half = math.acos(a.dot(b)) / 2
        middle = v + (a + b).normalized() * (r / math.sin(half))
        start, end = v + a * (r / math.tan(half)) - middle, v + b * (r / math.tan(half)) - middle
        turn = start.angle_signed(end)
        for n in range(steps + 1):
            t = -turn * n / steps                           # angle_signed is clockwise
            out.append((middle.x + start.x * math.cos(t) - start.y * math.sin(t), middle.y + start.x * math.sin(t) + start.y * math.cos(t)))
    return out


def drafted(name, corners, half, mat):
    """A side view drawn across the console, half(y, z) wide each way."""
    obj = prism_x(name, side_view(corners), -1.0, 1.0, mat)
    for v in obj.data.vertices:
        v.co.x *= half(v.co.y, v.co.z)
    return obj


def on_frame(u, v, deep=0.0):
    """A point of the picture's sheet: u across, v up the frame from the sheet's foot, deep behind the frame."""
    z = L.SCREEN["z"][0] + v
    return u, L.frame(z) + deep * math.cos(L.LEAN), z - deep * math.sin(L.LEAN)


def recess(m):
    """What the hood's recess takes out, from before the face to past the frame, where the picture's sheet closes it."""
    (x0, x1, z0, z1), (a0, a1, b0, b1) = L.RECESS["front"], L.RECESS["back"]
    r0, r1 = L.RECESS["r"]
    front = [(x, L.face(z), z) for x, z in rounded(0.0, (z0 + z1) / 2, x1 - x0, z1 - z0, r0, 4)]
    back = [(x, L.frame(z), z) for x, z in rounded(0.0, (b0 + b1) / 2, a1 - a0, b1 - b0, r1, 4)]
    along = lambda t: [tuple(Vector(p) + (Vector(q) - Vector(p)) * t) for p, q in zip(front, back)]                  # noqa: E731
    return solid("recess", [along(-0.4), front, along(1.45)], m)


def shells(m):
    """The two halves, the hood and its tail, and the housing."""
    front = drafted("front", L.FRONT, L.front_half, m)
    boolean(front, box("clear", -110.0, 110.0, -5.0, 105.0, 100.0, 330.0, m))
    b = L.BAY
    ring = [(-b["half"], -9.0), (b["half"], -9.0), *[(b["half"] - b["r"] * (1 - math.cos(a)), b["top"] - b["r"] * (1 - math.sin(a))) for a in (0.0, 0.52, 1.05, 1.57)]]
    ring += [(-x, z) for x, z in reversed(ring[2:])]
    boolean(front, prism_y("bay", ring, 0.0, b["back"], m))
    rear = drafted("rear", L.REAR, L.rear_half, m)
    h = L.HOLD
    boolean(rear, prism_y("hold", rounded(0.0, sum(h["z"]) / 2, 2 * h["half"], h["z"][1] - h["z"][0], h["r"], 6), 198.0 - h["deep"], 230.0, m))
    hood = drafted("hood", L.HOOD, L.hood_half, m)
    boolean(hood, recess(m))
    tail = drafted("tail", L.TAIL, L.tail_half, m)
    housing = drafted("housing", L.HOUSING, L.housing_half, m)
    x0, x1, top, y = L.ARCH
    boolean(housing, prism_y("arch", rounded((x0 + x1) / 2, top / 2 - 10.0, x1 - x0, top + 20.0, 8.0, 3), y, 300.0, m))
    return front, rear, hood, tail, housing


def case(m):
    """The case, printed, cut where it needs corners to hold its shade."""
    mat = m["case"]
    front, rear, hood, tail, housing = shells(mat)
    for part, r in ((front, 1.4), (rear, 1.4), (hood, L.SOFT), (tail, 1.2), (housing, 3.6)):
        bevel(part, r, segments=2, angle=38)
    b, h = L.BAY, L.HOLD
    x_in = 118.0 - L.SLOT["deep"]
    y0, y1, z0, z1 = L.SLOT["hole"]
    for half in (front, rear):                              # its edges stay sharp, so that the two halves meet in it without a groove
        boolean(half, box("slot", x_in, 140.0, y0, y1, z0, z1, mat))
    for part in (front, rear, hood, tail, housing):
        tint(part, mat, "case")
    in_bay = lambda c: abs(c.x) < b["half"] + 0.4 and c.y < b["back"] + 0.4 and c.z < b["top"] + 0.4                 # noqa: E731
    in_slot = lambda c: x_in - 0.5 < c.x < 114.5 and y0 - 0.5 < c.y < y1 + 0.5 and z0 - 0.5 < c.z < z1 + 0.5          # noqa: E731
    for part in (front, rear):
        paint(part, mat, ATLAS.swatch("low"), lambda c, n, kind: c.z < 95.0)
    paint(hood, mat, ATLAS.swatch("recess"), lambda c, n, kind: abs(c.x) < 105.6 and 105.4 < c.z < 324.6 and L.face(c.z) + 1.2 < c.y < 75.0)
    paint(front, mat, ATLAS.swatch("rail"), lambda c, n, kind: in_bay(c) and c.y > 27.0)
    printed(front, mat, "bay", lambda co: (co.x, co.z), lambda c, n, kind: n.y < -0.9 and abs(c.y - b["back"]) < 0.5)
    printed(front, mat, "strip", lambda co: (co.x, co.z), lambda c, n, kind: n.y < -0.98 and c.z > 336.0 and c.y < 26.0)
    paint(rear, mat, ATLAS.swatch("hold"), lambda c, n, kind: 197.4 - h["deep"] < c.y < 196.0 and abs(c.x) < h["half"] + 0.5 and h["z"][0] - 0.5 < c.z < h["z"][1] + 0.5)
    x0, x1, top, y = L.ARCH
    paint(housing, mat, ATLAS.swatch("dark"), lambda c, n, kind: x0 - 0.5 < c.x < x1 + 0.5 and c.z < top + 0.5 and y - 0.5 < c.y < 282.0 and n.z > -0.9)
    for part in (front, rear):
        paint(part, mat, ATLAS.swatch("rail"), lambda c, n, kind: in_slot(c))
        paint(part, mat, ATLAS.swatch("well"), lambda c, n, kind: in_slot(c) and n.y < -0.9)
        printed(part, mat, "slot", lambda co: (co.y, co.z), lambda c, n, kind: in_slot(c) and n.x > 0.9 and abs(c.x - x_in) < 0.5)
    printed(rear, mat, "back", lambda co: (-co.x, co.z), lambda c, n, kind: n.y > 0.9 and c.y > 197.0 and c.z < h["z"][0])
    printed(housing, mat, "back", lambda co: (-co.x, co.z), lambda c, n, kind: c.y > 200.0 and (n.y > 0.4 or n.y > 0.2 and n.z > 0.5))
    diced(front, xs=(-111.0, -60.0, 0.0, 60.0, 111.0), ys=(30.0, 40.0, 55.0, 80.0, 105.0, 118.0, 126.0), zs=(12.0, 25.0, 45.0, 65.0, 80.0, 88.0, 94.0, 333.0, 337.0))
    diced(rear, xs=(-104.0, -100.0, 0.0, 100.0, 104.0), ys=(134.0, 145.0, 163.0, 168.0, 180.0, 192.0), zs=(30.0, 60.0, 86.0, 92.0, 200.0, 300.0, 342.0))
    diced(hood, xs=(-90.0, -78.0, -50.0, 0.0, 50.0, 78.0, 90.0), ys=(10.0, 22.0, 32.0, 44.0, 80.0, 124.0), zs=(108.0, 120.0, 160.0, 206.0, 260.0, 295.0, 312.0))
    diced(tail, ys=(135.0, 150.0), zs=(120.0, 206.0, 300.0))
    diced(housing, xs=(-60.0, 0.0, 60.0), ys=(201.0, 206.0, 215.0, 240.0), zs=(40.0, 160.0, 280.0, 300.0, 308.0))
    joints, y, gap = [], L.SEAM, L.SLOT["outer"]            # the line the halves meet in, at the foot of the groove their round edges leave
    for z0, z1, half in ((9.7, gap[2] + 0.5, L.front_half), (gap[3] - 0.5, L.HEIGHT - 0.7, L.front_half), (L.HOOD[1][0][1] + 0.7, L.HOOD[2][0][1] - 0.7, L.hood_half)):
        rows = [[(way * (half(y, z) - 0.7), q, z) for q, z in ((y - 1.2, z0), (y + 1.2, z0), (y + 1.2, z1), (y - 1.2, z1))] for way in (-1, 1)]
        joints.append(tint(solid("joint", rows, mat), mat, "joint"))
    return [front, rear, hood, tail, housing] + joints


def slot_frame(m):
    """The frame round the cartridge slot, standing out of the side and bent over the seam as it is."""
    mat, s = m["case"], L.SLOT
    y0, y1, z0, z1 = s["outer"]
    a0, a1, b0, b1 = s["hole"]
    seam = L.SEAM

    def ring(q0, q1, w0, w1, r, stand):
        line = [p for p in rounded((q0 + q1) / 2, (w0 + w1) / 2, q1 - q0, w1 - w0, r, 3)]
        line = line[:4] + [(seam, w1)] + line[4:12] + [(seam, w0)] + line[12:]
        half = lambda y, z: (L.front_half if y <= seam else L.rear_half)(y, z)                          # noqa: E731
        return [(half(y, z) + stand, y, z) for y, z in line]
    p, r = s["proud"], s["r"]
    rows = [ring(y0, y1, z0, z1, r, -0.5), ring(y0, y1, z0, z1, r, p - 0.7), ring(y0 + 0.7, y1 - 0.7, z0 + 0.7, z1 - 0.7, r - 0.5, p),
            ring(a0 - 0.6, a1 + 0.6, b0 - 0.6, b1 + 0.6, 1.6, p), ring(a0, a1, b0, b1, 1.2, p - 0.6), ring(a0, a1, b0, b1, 1.2, -3.0)]
    frame = strip("rim", rows, mat, closed=True)
    if sum(q.normal.x * q.area for q in frame.data.polygons) < 0:
        frame.data.flip_normals()
    return smoothed(tint(frame, mat, "case"), 40.0)


def fittings(m):
    """In the bay: the ledge the controller's back rests on, its rails, RESET and the volume knob; and the feet."""
    mat, parts, b = m["case"], [], L.BAY
    back = b["back"]
    ledge = box("ledge", -97.0, 97.0, 57.0, back + 0.5, 10.5, 15.0, mat)
    bevel(ledge, 0.8, segments=1)
    parts.append(tint(ledge, mat, "rail"))
    for way in (-1, 1):
        rail = box("rail", way * 95.5 - 2.4, way * 95.5 + 2.4, 48.0, back + 0.5, 22.0, 87.0, mat)
        block = box("block", way * 91.5 - 7.5, way * 91.5 + 7.5, 50.0, back + 0.5, 11.0, 18.4, mat)
        for part in (rail, block):
            bevel(part, 0.8, segments=1)
            parts.append(tint(part, mat, "rail"))
    for name, spec in (("reset", L.RESET), ("volume", L.VOLUME)):
        (x, z), r, h = spec["at"], spec["r"], spec["high"]
        knob = prism_y(name, [(x + r * math.cos(2 * math.pi * k / 24), z + r * math.sin(2 * math.pi * k / 24)) for k in range(24)], back - h, back + 0.5, mat)
        bevel(knob, 0.9, segments=2)
        parts.append(smoothed(tint(knob, mat, "gloss"), 35.0))
    f = L.FEET
    for x, y in (f["front"], f["rear"]):
        for way in (-1, 1):
            foot = lathe("foot", [(0.01, 0.0), (f["r"] - 1.2, 0.0), (f["r"] - 0.2, 1.0), (f["r"], 8.0), (f["r"], f["high"] + 6.0)], mat, 20)
            foot.data.transform(Matrix.Translation((way * x, y, 0.0)))
            parts.append(smoothed(tint(foot, mat, "rubber"), 35.0))
    return parts


# ---- The picture ---------------------------------------------------------------------------------------------------------------------

def weld(obj):
    """One surface out of the pieces that touch, all of it facing the viewer."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.y * f.calc_area() for f in bm.faces) > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()


def picture(m):
    """The sheet the video plays on: the frame's rim, the mask's slopes, its lip and the tube, each corner taking the picture's place straight in front of it."""
    line, half, high = L.opening(), L.SCREEN["half"], L.SHEET[1]
    middle = Vector((0.0, L.CENTRE))

    def outline(grow):
        """The sheet's edge moved out by grow, a point on the way from the tube's middle through each of the opening's, and one in each corner."""
        a, up, low = half + grow, high + grow - L.CENTRE, L.CENTRE + grow
        out = []
        for p in line:
            d = Vector(p) - middle
            out.append(middle + d * min(a / max(1e-6, abs(d.x)), (up if d.y > 0 else low) / max(1e-6, abs(d.y))))
        for want in ((a, high + grow), (-a, high + grow), (-a, -grow), (a, -grow)):
            near = min(range(len(out)), key=lambda k: (out[k] - Vector(want)).length)
            out[near] = Vector(want)
        return out

    def ring(grow, deep):
        return [on_frame(*q, deep(q)) for q in (middle + (Vector(p) - middle) * grow for p in line)]
    tube = lambda q: L.tube_deep(*q)                        # noqa: E731
    lip = lambda q: L.tube_deep(*q) - L.LIP                 # noqa: E731
    rows = [[on_frame(*q) for q in outline(g)] for g in (1.2, -L.SCREEN["rim"])] + [ring(1.0, lip), ring(0.996, tube)] + [ring(g, tube) for g in (0.93, 0.8, 0.62, 0.42, 0.22, 0.07)]
    sheet = join([strip("sheet", rows, m["video"], closed=True), quads("cap", [(ring(0.07, tube), (0.0, -1.0, 0.0))], m["video"])], "sheet")
    weld(sheet)
    paint(sheet, m["video"], lambda co: (0.5 + co.x / (2 * half), (co.z - L.SCREEN["z"][0]) / high), lambda c, n, kind: True)
    return smoothed(sheet, 32.0)


# ---- The controller ------------------------------------------------------------------------------------------------------------------

TIP = Matrix.Rotation(math.radians(L.PAD["tip"]), 4, "X")
PAD = Matrix.Translation((L.PAD["x"], L.PAD["front"], 0.0)) @ TIP @ Matrix.Translation((0.0, L.PAD["deep"] / 2, 0.0))
UP = (TIP.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()  # out of its plate


def gamepad(m):
    """The controller's shell with its plate and the cord's notch, the joystick's dish and the buttons' collars, in its own frame."""
    mat, p = m["case"], L.PAD
    w, d, h, r = p["half"], p["deep"] / 2, p["high"], p["r"]
    x0, x1, y0, y1 = L.PLATE
    sides = [(1.0, 1.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.2), (0.9, 0.5, 0.4, 20.0), (1.5, 1.5, 0.8, 23.2), (3.0, 4.6, 2.0, 25.8), (5.0, 9.0, 4.0, 27.2), (6.6, 12.6, 6.2, h)]
    rows = [[(x, y, z) for x, y in soft(-w + a, w - a, -d + b, d - c, r)] for a, b, c, z in sides]      # in from the sides, the front, the back
    rows += [[(x, y, z) for x, y in soft(x0 - g, x1 + g, y0 - g, y1 + g, r + g)] for g, z in ((0.3, h - 0.1), (0.0, L.PLATE_Z))]
    shell = solid("pad", rows, mat)
    n = L.NOTCH
    half, y = n["half"], n["y"]
    ring = [(n["x"] + half * math.cos(a), y + half * (1 + math.sin(a))) for a in [math.pi * (1 + k / 10) for k in range(11)]] + [(n["x"] + half, d + 6.0), (n["x"] - half, d + 6.0)]
    boolean(shell, prism_z("notch", ring, 5.0, h + 5.0, mat))
    tint(shell, mat, "pad")
    paint(shell, mat, ATLAS.swatch("bay"), lambda c, nn, kind: abs(c.x - n["x"]) < half + 0.1 and c.y > y - 0.1 and c.z < h - 1.0 and (c.y < d - 1.0 or abs(nn.x) > 0.9))
    printed(shell, mat, "plate", lambda co: (co.x, co.y), lambda c, nn, kind: nn.z > 0.98 and abs(c.z - L.PLATE_Z) < 0.05)
    parts = [smoothed(diced(shell, xs=every(-88.0, 88.0, 22.0), ys=(-14.0, 2.5, 18.0)), 28.0)]
    s, z = L.STICK, L.PLATE_Z
    dish = [(s["ring"], z - 0.2), (s["ring"], z + 1.7), (s["ring"] - 0.8, z + 2.5), (s["dish"] + 0.6, z + 2.5), (s["dish"], z + 2.0), (6.4, z - 1.5), (5.4, z - 1.6), (4.6, z - 4.5), (0.0, z - 4.5)]
    hub = lathe("hub", dish, mat, 32)
    hub.data.transform(Matrix.Translation((*s["at"], 0.0)))
    tint(hub, mat, "gloss")
    paint(hub, mat, ATLAS.swatch("dark"), lambda c, nn, kind: c.z < z - 1.55)
    parts.append(smoothed(hub, 30.0))
    b = L.BUTTONS
    for x in b["x"]:
        collar = lathe("collar", [(b["collar"], z - 0.2), (b["collar"], z + 0.8), (b["collar"] - 0.6, z + 1.2), (b["r"] + 0.3, z + 1.2), (b["r"] + 0.2, z - 1.4)], mat, 24)
        collar.data.transform(Matrix.Translation((x, b["y"], 0.0)))
        parts.append(smoothed(tint(collar, mat, "gloss"), 35.0))
    return parts


def controls(m):
    """The joystick and the four buttons, each about where its node goes: (object, place in the controller's frame)."""
    s, b, z = L.STICK, L.BUTTONS, L.PLATE_Z
    top = s["high"]
    stick = lathe("stick", [(2.5, -1.0), (2.9, 4.0), (3.6, 11.0), (4.4, top - 1.6), (4.1, top - 0.5), (3.2, top), (0.0, top + 0.1)], m["metal"], 18)
    tint(stick, m["metal"], "metal")
    out = {"joystick": (smoothed(stick, 50.0), Vector((*s["at"], z)))}
    for k, x in enumerate(b["x"]):
        r, h = b["r"], b["high"]
        cap = lathe("cap", [(r, -2.0), (r, h - 0.9), (r - 0.4, h - 0.3), (r - 1.2, h), (r * 0.5, h - 0.35), (0.0, h - 0.5)], m["case"], 24)
        out[f"button_{k + 1}"] = (smoothed(tint(cap, m["case"], "gloss"), 40.0), Vector((x, b["y"], z)))
    return out


def helix(a, b, r, pitch, start):
    """A coil's line from a to b, r round the way between them."""
    a, b = Vector(a), Vector(b)
    along = (b - a).normalized()
    up = (Vector((0.0, 0.0, 1.0)) - along * along.z).normalized()
    side = along.cross(up)
    turns = round((b - a).length / pitch)
    n = turns * 11
    return [a + (b - a) * (k / n) + (up * math.cos(start + 2 * math.pi * k / 11) + side * math.sin(start + 2 * math.pi * k / 11)) * r for k in range(n + 1)]


def lead(m):
    """The cord: out of the notch and over into the coil that lies in the bay, back low behind it, and round to the first player's plug."""
    mat, c, n = m["case"], L.CORD, L.NOTCH
    foot = PAD @ Vector((n["x"], L.PAD["deep"] / 2 - 9.0, 8.0))
    way = (PAD.to_3x3() @ Vector((0.0, 0.10, 1.0))).normalized()
    ribs = [(r, z) for k in range(5) for r, z in ((4.6, 3.6 * k), (4.6, 3.6 * k + 2.2), (3.5, 3.6 * k + 2.4), (3.5, 3.6 * k + 3.4))] + [(3.4, 18.0), (2.2, 24.0)]
    relief = lathe("relief", ribs, mat, 14)
    relief.data.transform(Matrix.Translation(foot) @ Vector((0.0, 0.0, 1.0)).rotation_difference(way).to_matrix().to_4x4())
    parts = [smoothed(tint(relief, mat, "cord"), 35.0)]
    coil = helix(c["a"], c["b"], c["coil"], c["pitch"], 0.0)
    tip = foot + way * 22.0
    ahead = (coil[0] - coil[1]).normalized()
    start = curve([tip, tip + way * 8.0, tip + way * 14.0 + Vector((-4.0, 1.0, 0.5)), coil[0] + ahead * 7.0 + Vector((1.0, 0.0, 1.0)), coil[0]], 5)
    x, z = L.PORTS["x"][0], L.PORTS["z"]
    last = coil[-1]
    end = curve([last, last + (coil[-1] - coil[-2]).normalized() * 4.0, (-86.0, 58.0, 52.0), (-84.0, 60.5, 42.0), (-60.0, 61.0, 39.5), (0.0, 61.0, 40.0), (34.0, 60.5, 41.5), (46.0, 56.0, 49.0), (55.0, 55.0, z)], 5)
    line = [Vector(q) for q in start[:-1]] + coil[:-1] + [Vector(q) for q in end]
    parts.append(wire(mat, line, c["wire"]))
    body = box("plug", x - 12.0, x + 12.0, 46.0, L.BAY["back"] - 0.5, z - 7.4, z + 7.4, mat)
    bevel(body, 1.6, segments=2)
    parts.append(smoothed(tint(body, mat, "plug"), 40.0))
    neck = lathe("neck", [(3.8, 0.0), (3.8, 2.4), (3.0, 2.6), (3.0, 3.8), (3.6, 4.0), (3.6, 6.0), (2.8, 6.2), (2.8, 7.4), (3.2, 7.6), (3.2, 9.2), (2.0, 10.0)], mat, 14)
    neck.data.transform(Matrix.Translation((x - 11.8, 55.0, z)) @ Matrix.Rotation(math.radians(-90.0), 4, "Y"))
    parts.append(smoothed(tint(neck, mat, "cord"), 35.0))
    return parts


def wire(mat, line, r, sides=6):
    """A round wire through every point of a line."""
    rings, normal = [], Vector((0.0, 0.31, 0.95))
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * r) for a in [2 * math.pi * j / sides for j in range(sides)]])
    return smoothed(tint(strip("wire", rings, mat, closed=True), mat, "cord"), 80.0)


# ---- The cartridge -------------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge about the middle of its outer end, pointing into the slot (-x): its two halves, the label on top, the ribs on its sides."""
    mat, c = m["case"], L.CART
    long, w, t = c["out"] + c["into"], c["wide"], c["thick"]
    split, step = c["seam"] - c["z"], c["step"]
    parts = []
    for x0, x1, half, z0, z1 in ((-long, 0.0, w / 2, -t / 2, split - 0.25), (-c["out"], 0.0, w / 2, split + 0.25, t / 2),
                                 (-long, -c["out"] + 2.0, w / 2 - step, split + 0.25, t / 2 - 0.9)):
        piece = prism_z("half", soft(x0, x1, -half, half, c["r"]), z0, z1, mat)
        bevel(piece, 0.9, segments=2)
        parts.append(smoothed(tint(piece, mat, "cart"), 35.0))
    parts.append(tint(prism_z("core", soft(-long + 1.0, -0.8, -w / 2 + 0.8 + step, w / 2 - 0.8 - step, c["r"]), split - 0.5, split + 0.5, mat), mat, "dark"))
    for part in parts[:2]:                                  # the ribs' patch is in the outer half's sides
        diced(part, xs=(-24.0, -12.0))
        printed(part, mat, "grip", lambda co: (co.x + 24.0, co.z + t / 2), lambda q, n, kind: abs(n.y) > 0.95 and -24.0 < q.x < -12.0)
    x0, x1, y0, y1 = L.VIEWS["label"]
    label = prism_z("label", [(-3.6 - y1, x0), (-3.6, x0), (-3.6, x1), (-3.6 - y1, x1)], t / 2 - 0.3, t / 2 + 0.12, mat)
    tint(label, mat, "label")
    # The label reads from the player's side: its title runs along the console's side, its foot at the cartridge's outer end.
    printed(label, mat, "label", lambda co: (co.y, -3.6 - co.x), lambda q, n, kind: n.z > 0.9)
    parts.append(label)
    return join(parts, "cartridge")


# ---- The light in it -----------------------------------------------------------------------------------------------------------------

THIN = dict(rim=0.62, cartridge=0.5, hood=0.4, joint=0.8)                        # the least shade on what would be a dark line in the grid


def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (vectrex_layout.lit) over its shade."""
    for obj in objects:
        mesh, least, turn = obj.data, THIN.get(obj.name.split(".")[0], 0.0), obj.matrix_world.to_3x3()
        layer, normals = mesh.color_attributes["Shade"], [tuple(turn @ Vector(n.vector)) for n in mesh.corner_normals]
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            for i in p.loop_indices:
                v = L.lit(normals[i])
                v = max(least, layer.data[i].color[0]) * (0.7 + 0.3 * v if tone in GLOW else v)
                layer.data[i].color = (*(min(1.0, v * k) for k in L.cast(normals[i])), 1.0)


# ---- The focused clip ----------------------------------------------------------------------------------------------------------------

def cartridge_pose(f):
    """The cartridge: appears out to the right, slides in, a nudge; later out again and gone."""
    travel = L.CART["travel"]
    if f < L.CART_SHOW[0] or f >= L.CART_GONE[1]:
        return Pose(scale=HIDDEN)
    if f < L.CART_IN[0]:
        return Pose(x=travel, scale=max(HIDDEN, back_out(phase(f, *L.CART_SHOW))))
    if f < L.CART_IN[1]:
        return Pose(x=travel * (1 - smooth(phase(f, *L.CART_IN))))
    if f < L.CART_OUT[0]:
        return Pose(x=wobble(f, L.CART_IN[1], -2.0, period=8.0, decay=4.0))
    if f < L.CART_OUT[1]:
        return Pose(x=travel * smooth(phase(f, *L.CART_OUT)))
    return Pose(x=travel, scale=max(HIDDEN, 1 - ease_in(phase(f, *L.CART_GONE))))


def timeline(f):
    """The clip at frame f. The controller: the joystick rocks while the game plays (the video's ship follows it);
    button 1 fires the bolts, button 4 raises the shield, each going down into the tipped plate."""
    roll, pitch = L.stick(f)
    poses = {"cartridge": cartridge_pose(f), "joystick": Pose(roll=roll, pitch=pitch)}
    for k in range(1, 5):
        poses[f"button_{k}"] = Pose()
    for name, starts in (("button_1", L.SHOTS), ("button_4", L.SHIELDS)):
        down = L.BUTTONS["press"] * max(L.pressed(f, f0) for f0 in starts)
        if down > 0.0:
            poses[name] = Pose(y=-UP.y * down, z=-UP.z * down)
    return poses


# ---- Main ----------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    atlas, still = (bpy.data.images.load(os.path.join(images, f"vectrex_{name}.png")) for name in ("print", "screen"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(case=atlas, metal=atlas, video=still))

    fixed = [smoothed(part, 30.0) for part in case(m)] + [slot_frame(m)] + fittings(m) + lead(m)
    pad = gamepad(m)
    for part in pad:
        part.data.transform(PAD)
    sheet = picture(m)
    parts, c = {}, L.CART
    for name, (part, at) in controls(m).items():
        part.data.transform(TIP)
        parts[name] = (part, PAD @ at)
    parts["cartridge"] = (cartridge(m), Vector((L.front_half(L.SEAM, c["z"]) + c["out"], c["y"], c["z"])))
    for name, (part, where) in parts.items():
        part.name, part.location = name, where
    still_parts = fixed + pad
    resting = [part for name, (part, _) in parts.items() if name != "cartridge"]
    shade(still_parts + resting, still_parts + resting + [sheet], reach=34.0, strength=0.62, rays=56, ground=0.0)
    shade([parts["cartridge"][0]], [parts["cartridge"][0]], reach=10.0, strength=0.4, rays=40)
    shade([sheet], [], strength=0.0)
    lit(still_parts + resting + [parts["cartridge"][0]])
    finish("vectrex", join(still_parts + [sheet], "vectrex"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "Vectrex", shaded=True)


if __name__ == "__main__":
    main()
