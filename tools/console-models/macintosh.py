"""The console theme's Macintosh system model (godot/themes/console/models/systems/macintosh.glb): the original Apple Macintosh,
its keyboard in front of it and its mouse beside that.

Built in Blender from the real machine's measurements (macintosh_layout.py has them, and the photographs they come from). The
head is the front moulding, square to its lean: the flat face, the wide chamfer round it, back to the seam; the rest is the
case's side outline across its width, every long edge rounded. The screen's frame slopes in to the tube's edge, and the drive's
slot, with the finger notch at its end, to its opening; the handle is cut into the back of the top. The keyboard's chamfered
case has its keys in a well, each with its dished top; the mouse is its wedge, the button a plate of its own. The coiled cord
runs from the keyboard's back to the chin, the mouse's cable to the back (the plugs are plugs.py's). The seams, the vents and the
ribs on the top are printed: cut, lines so thin break into dots in the grid. relief.shade() bakes how much of the sky each
corner sees. The printing is one texture drawn by macintosh_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays
the theme's video for it there (godot/themes/console/videos/macintosh.mp4, drawn by macintosh_video.py), starting it again each
time the clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the question mark.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the
viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the floppy (waiting in the slot, shrunk to
nothing), the mouse, its button and its cable.

The `focused` clip (10 s, looping; its timing is macintosh_layout.py's, which the video follows frame for frame): a floppy (a
made-up game, Odyssey) slides into the drive; the question mark gives way to the happy Mac, Welcome to Macintosh. and the game,
played with the mouse; then the drive pushes the floppy out by itself, as the real one does, and it's taken away.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/macintosh_print.py artifacts/macintosh
    python tools/console-models/macintosh_video.py godot/themes/console/videos/macintosh.mp4
    blender -b --factory-startup --python tools/console-models/macintosh.py -- artifacts/macintosh godot/themes/console/models/systems/macintosh.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import macintosh_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join  # noqa: E402
from relief import shade, strip  # noqa: E402
from retro_pc_kit import grid, tube  # noqa: E402

TILT_YAW = -19.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 18.0    # degrees about the horizontal: the top tips up towards the viewer
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
OUT = Vector(L.face(0.0, 0.0, 1.0)) - Vector(L.face(0.0, 0.0))           # out of the front face
UP = Vector(L.face(0.0, 1.0)) - Vector(L.face(0.0, 0.0))                 # up it
FOOT = Vector(L.face(0.0, 0.0))
LIFT = Vector((0.0, 0.0, L.FEET))                                        # the case stands on its feet


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, bounds, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region that shows bounds (across from, to, up from, to); place(co)
    gives where a corner stands in it."""
    a0, a1, b0, b1 = bounds
    uv = ATLAS.uv(region, a1 - a0, b1 - b0)

    def at(co):
        a, b = place(co)
        return uv(min(a1, max(a0, a)) - a0, b1 - min(b1, max(b0, b)))
    paint(obj, mat, at, lambda c, n, kind: keep(c, n))
    return obj


def in_face(co):
    """A point in the front face's frame: (u, v, w)."""
    d = Vector(co) - FOOT
    return co.x, d.dot(UP), d.dot(OUT)


def on_face(outline, w):
    return [L.face(u, v, w) for u, v in outline]


def ring(half, v0, v1, r):
    return rounded(0.0, (v0 + v1) / 2, 2 * half, v1 - v0, r, 4)


# ---- The case --------------------------------------------------------------------------------------------------------

def head(mat):
    """The front moulding: the face, its chamfer, and its sides back to the seam."""
    f, r = L.FACE, L.RIM
    face, rim = ring(f["half"], *f["v"], f["r"]), ring(L.WIDTH / 2, *r["v"], r["r"])
    inner = ring(f["half"] - 0.8, f["v"][0] + 0.8, f["v"][1] - 0.8, f["r"])
    return solid("head", [on_face(rim, L.SEAM), on_face(rim, r["w"] - 0.8), on_face(rim, r["w"]), on_face(face, 0.0),
                          on_face(inner, 0.0)], mat)


def inset(outline, d, fixed):
    """A closed (y, z) outline, anticlockwise, moved in by d, but for the edge that starts at corner `fixed`."""
    n, lines = len(outline), []
    for k in range(n):
        (y0, z0), (y1, z1) = outline[k], outline[(k + 1) % n]
        size = math.hypot(y1 - y0, z1 - z0)
        ny, nz = -(z1 - z0) / size, (y1 - y0) / size
        lines.append((ny, nz, ny * y0 + nz * z0 + (0.0 if k == fixed else d)))
    out = []
    for k in range(n):
        (a, b, c), (d_, e, f) = lines[k - 1], lines[k]
        det = a * e - b * d_
        out.append(((c * e - b * f) / det, (a * f - c * d_) / det))
    return out


def tail(mat):
    """The rest of the case: its side outline across its width, its long edges rounded as the head's are."""
    top, foot = L.face(0.0, L.RIM["v"][1], L.SEAM)[1:], L.face(0.0, L.RIM["v"][0], L.SEAM)[1:]
    outline = [L.CHIN[0], (L.BACK, 0.0)] + L.TAIL[::-1] + [top, foot] + L.CHIN[:0:-1]
    fixed, r, half = 4, L.RIM["r"], L.WIDTH / 2
    steps = [(0.0, r + 0.8)] + [(r * (1 - math.cos(a)), r * (1 - math.sin(a))) for a in (math.pi / 8 * k for k in range(5))]
    rings = [[(side * (half - out), y, z) for y, z in inset(outline, d, fixed)]
             for side, order in ((-1, steps), (1, steps[::-1])) for out, d in order]
    return solid("tail", rings, mat)


def tube_edge(k=1.0):
    """The tube's edge on the face, (u, v): a rounded oblong with bowed sides, k of its size."""
    m, points = L.MASK, []
    (a, b), (bow_u, bow_v), r = m["half"], m["barrel"], m["r"]
    corners = rounded(0.0, 0.0, 2 * a, 2 * b, r, 5)
    for p, q in zip(corners, corners[1:] + corners[:1]):
        count = 7 if math.dist(p, q) > 20.0 else 1
        points += [(p[0] + (q[0] - p[0]) * i / count, p[1] + (q[1] - p[1]) * i / count) for i in range(count)]
    return [(k * u * (1 - bow_u * (v / b) ** 2), m["v"] + k * v * (1 - bow_v * (u / a) ** 2)) for u, v in points]


def frame_edge(grow=0.0):
    """The screen's frame at the face, a corner to each of the tube's edge's."""
    o, m = L.OPENING, L.MASK
    a, b = m["half"]
    half, (v0, v1) = o["half"] + grow, o["v"]
    middle, tall, points = (v0 + v1) / 2, (v1 - v0) / 2 + grow, []
    for u, v in tube_edge():
        x, y = u / a, (v - m["v"]) / b
        k = min(1.0 / max(1e-6, abs(x)), 1.0 / max(1e-6, abs(y)))       # out to the square's side
        points.append((half * max(-1.0, min(1.0, x * k)), middle + tall * max(-1.0, min(1.0, y * k))))
    return points


def case(mat):
    """The whole case, painted."""
    front, rear = head(mat), tail(mat)
    deep = L.MASK["w"]
    cut = solid("frame", [on_face(tube_edge(), deep - 3.0), on_face(tube_edge(), deep), on_face(frame_edge(), 0.0),
                           on_face(frame_edge(0.4), 1.0)], mat)
    boolean(front, cut)
    d0, d1, d2 = L.SLOT_DEEP
    boolean(front, solid("slot", [on_face(L.SLOT_IN, d2), on_face(L.SLOT_IN, d1), on_face(L.SLOT, d0), on_face(L.SLOT_RIM, 0.0),
                                  on_face(L.SLOT_RIM, 3.0)], mat))
    h = L.HANDLE
    (low, high), y, z = h["half"], h["y"], h["z"]
    boolean(rear, solid("handle", [[(-low, y, z), (low, y, z), (low, 300.0, z), (-low, 300.0, z)],
                                   [(-high, y, 330.0), (high, y, 330.0), (high, 300.0, 330.0), (-high, 300.0, 330.0)]], mat))
    boolean(rear, box("grip", 2.0 - low, low - 2.0, h["under"][0], y + 1.0, z + 0.01, h["under"][1], mat))
    for part in (front, rear):
        grid(part, 22.0)
        tint(part, mat, "case")
        printed(part, mat, "side", L.SIDE_BOX, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.95 and abs(c.x) > 121.0)
    in_frame = lambda c: abs(c.x) < 100.1 and 84.0 < in_face(c)[1] < 238.0 and in_face(c)[2] < -0.05  # noqa: E731
    in_slot = lambda c: -8.1 < c.x < 99.7 and 28.0 < in_face(c)[1] < 53.0 and in_face(c)[2] < -0.05  # noqa: E731
    printed(front, mat, "face", L.FACE_BOX, lambda co: in_face(co)[:2], lambda c, n: n.dot(OUT) > 0.5 and in_face(c)[2] > -5.4
            and not in_frame(c) and not in_slot(c))
    for tone, faces in (("front", lambda n: n.x > 0.3), ("deck", lambda n: n.dot(UP) > 0.5),
                        ("under", lambda n: n.dot(UP) < -0.5), ("inner", lambda n: n.x < -0.5)):
        tint(front, mat, tone, lambda c, n, faces=faces: (in_frame(c) or in_slot(c)) and faces(n))
    tint(front, mat, "glass", lambda c, n: in_face(c)[2] < deep - 0.1 and in_face(c)[1] > 80.0 and abs(c.x) < 100.0)
    tint(front, mat, "dark", lambda c, n: d2 - 0.1 < in_face(c)[2] < d1 - 0.1 and 30.0 < in_face(c)[1] < 50.0
         and -2.0 < c.x < 93.0)
    tint(front, mat, "dark", lambda c, n: d1 < in_face(c)[2] < d0 - 0.1 and 38.0 < in_face(c)[1] < 44.0 and -2.0 < c.x < 64.9)
    tint(front, mat, "front", lambda c, n: n.dot(UP) < -0.9 and in_face(c)[1] < -10.0)
    out = L.WIDTH / 2 - L.RIM["r"]
    printed(rear, mat, "top", L.TOP_BOX, lambda co: (co.x, L.RIM["w"] - in_face(co)[2]),
            lambda c, n: n.dot(UP) > 0.97 and c.z > 300.0 and abs(c.x) < out + 1.0)
    printed(front, mat, "top", L.TOP_BOX, lambda co: (co.x, L.RIM["w"] - in_face(co)[2]), lambda c, n: n.dot(UP) > 0.9
            and in_face(c)[1] > 260.0)
    printed(rear, mat, "back", L.BACK_BOX, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > 240.0)
    printed(rear, mat, "chin", L.CHIN_BOX, lambda co: (co.x, co.z), lambda c, n: n.y < -0.95 and c.z < 40.0 and c.y < 40.0)
    tint(rear, mat, "front", lambda c, n: n.y < -0.55 and c.y < 45.0 and abs(c.x) > out)     # the chin's round corners
    tint(rear, mat, "well", lambda c, n: h["under"][0] - 0.1 < c.y < y - 1.0 and abs(c.x) < low and z < c.z < h["under"][1])
    feet = [tint(box("foot", x - 9.0, x + 9.0, y0 - 9.0, y0 + 9.0, -L.FEET, 0.6, mat), mat, "dark")
            for x in (-94.0, 94.0) for y0 in (72.0, 235.0)]
    parts = [smoothed(part, 30.0) for part in (front, rear)] + feet
    for part in parts:
        part.data.transform(Matrix.Translation(LIFT))
    return parts


def glass(mat):
    """The tube's face, bulging out towards the viewer, its picture drawn as it's seen from in front."""
    m, (w, h) = L.MASK, L.GLASS_MM
    (a, b), out = m["half"], m["w"] + m["bulge"] / 2

    def point(u, v):                                         # its corners further back than its sides
        return Vector(L.face(u, v, out - m["bulge"] / 2 * ((u / a) ** 2 + ((v - m["v"]) / b) ** 2))) + LIFT
    rings = [[point(u, v) for u, v in tube_edge(k)] for k in (0.0, 0.2, 0.38, 0.55, 0.7, 0.82, 0.92, 1.0)]
    part = strip("glass", rings, mat, closed=True)
    bm = bmesh.new()
    bm.from_mesh(part.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)   # its middle
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(part.data)
    bm.free()
    if part.data.polygons[0].normal.dot(OUT) < 0:
        part.data.flip_normals()

    def uv(co):
        u, v, _ = in_face(co - LIFT)
        return 0.5 + u / w, 0.5 + (v - m["v"]) / h
    paint(part, mat, uv, lambda c, n, kind: True)
    return smoothed(part, 60.0)


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def on_deck(x, s, h):
    return (x, *L.deck(s, h))


def key_solid(mat, spec):
    """A key: its foot in the well, its sides leaning in, its top dished across (the space bar's bowed up instead)."""
    legend, x0, x1, s, front, back = spec
    k = L.KEY
    a0, a1, b0, b1 = x0 + k["inset"], x1 - k["inset"], s + k["front"], s + L.U - k["back"]
    sag = -k["dish"] if legend else 0.5
    half, middle = (a1 - a0) / 2, (a0 + a1) / 2

    def row(across, along, lift, dip):
        """Points round an oblong: its four corners cut, and a point in the middle of its front and back."""
        cut = 1.1
        (p0, p1), (q0, q1) = across, along
        round_ = [(p0 + cut, q0), ((p0 + p1) / 2, q0), (p1 - cut, q0), (p1, q0 + cut), (p1, q1 - cut), (p1 - cut, q1),
                  ((p0 + p1) / 2, q1), (p0 + cut, q1), (p0, q1 - cut), (p0, q0 + cut)]
        return [on_deck(p, q, lift(q) + dip * (1 - min(1.0, abs(p - middle) / half) ** 2)) for p, q in round_]

    slope = lambda q: front + (back - front) * (q - b0) / (b1 - b0)  # noqa: E731
    foot = row((x0 + 0.45, x1 - 0.45), (s + 0.45, s + L.U - 0.45), lambda q: -3.0, 0.0)
    brim = row((a0 - 0.5, a1 + 0.5), (b0 - 0.6, b1 + 0.3), lambda q: slope(q) - 0.9, sag)
    lip = row((a0, a1), (b0, b1), slope, sag)
    part = solid("key", [foot, brim, lip], mat)
    bm = bmesh.new()                                        # the top in quads across, so its dish shows
    bm.from_mesh(part.data)
    bm.faces.ensure_lookup_table()
    cap = max(bm.faces, key=lambda f: f.calc_center_median().z if len(f.verts) == 10 else -99.0)
    v = list(cap.verts)
    ring_ = sorted(v, key=lambda p: (p.co.x, p.co.y))
    bm.faces.remove(cap)
    left, right = ring_[:2], ring_[-2:]
    inner = sorted(ring_[2:-2], key=lambda p: (round(p.co.x, 3), p.co.y))
    columns = [left] + [inner[i:i + 2] for i in range(0, len(inner), 2)] + [right]
    for (a, b), (c, d) in zip(columns, columns[1:]):
        bm.faces.new([a, c, d, b])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(part.data)
    bm.free()
    tint(part, mat, "key")
    normal = Vector(on_deck(0, 0, 1)) - Vector(on_deck(0, 0, 0))
    printed(part, mat, "keys", L.KEYS_BOX, lambda co: (min(x1 - 0.6, max(x0 + 0.6, co.x)), up_deck(co)),
            lambda c, n: n.dot(normal) > 0.9)
    return smoothed(part, 38.0)


def up_deck(co):
    """How far up the deck a point stands."""
    k = L.KEYBOARD
    return (co.y - k["front"]) * math.cos(k["slope"]) + (co.z - k["high"]) * math.sin(k["slope"])


def foot_print(obj, mat, which, keep):
    """The seam round the foot of the keyboard (which 0) or the mouse (1), on the faces keep(centre, normal) accepts."""
    uv = ATLAS.uv("edge", 20.0, 30.0)
    for side, towards in enumerate((lambda n: n.y >= -0.7, lambda n: n.y < -0.7)):
        paint(obj, mat, lambda co, side=side: uv(10.0 * which + 5.0 * side + 2.5, 30.0 - min(30.0, co.z)),
              lambda c, n, kind, towards=towards: keep(c, n) and towards(n))


def keyboard(mat):
    """The keyboard, at its place: its case, its well, its keys."""
    k, w = L.KEYBOARD, L.WELL
    long, half, r = k["depth"], k["half"], k["r"]
    edge = lambda y: k["edge"][0] + (k["edge"][1] - k["edge"][0]) * y / long  # noqa: E731
    plan = lambda d, z: [(x, y, z(y)) for x, y in rounded(0.0, long / 2, 2 * (half - d), long - 2 * d, r - d, 4)]  # noqa: E731
    rim = [on_deck(x, s, 0.0) for x, s in rounded(0.0, k["long"] / 2, 2 * k["deck"], k["long"], 4.0, 4)]
    flat = [on_deck(x, s, 0.0) for x, s in rounded(0.0, k["long"] / 2, 2 * k["deck"] - 1.6, k["long"] - 1.6, 3.4, 4)]
    body = solid("keyboard", [plan(3.0, lambda y: k["foot"]), plan(0.4, lambda y: k["foot"] + 3.4), plan(0.0, lambda y: k["seam"]),
                              plan(0.0, edge), rim, flat], mat)
    left, s0, s1, s2 = 7.25 * L.U + w["gap"], w["front"] - w["gap"], w["front"] + L.U, w["front"] + 5 * L.U + w["gap"]
    step = 6.25 * L.U + w["gap"]
    outline = [(-step, s0), (step, s0), (step, s1 - w["gap"]), (left, s1 - w["gap"]), (left, s2), (-left, s2),
               (-left, s1 - w["gap"]), (-step, s1 - w["gap"])]
    boolean(body, solid("well", [[on_deck(x, s, h) for x, s in outline] for h in (-w["deep"], 9.0)], mat))
    grid(body, 22.0, "xy")
    tint(body, mat, "case")
    normal = Vector(on_deck(0, 0, 1)) - Vector(on_deck(0, 0, 0))
    height = lambda c: (Vector(c) - Vector(on_deck(0, 0, 0))).dot(normal)  # noqa: E731
    printed(body, mat, "keys", L.KEYS_BOX, lambda co: (co.x, up_deck(co)), lambda c, n: n.dot(normal) > 0.99 and height(c) > -0.2)
    inside = lambda c: (abs(c.x) < left + 0.1 and s0 - 0.1 < up_deck(c) < s2 + 0.1  # noqa: E731
                        and height(c) < -0.3 and c.z > k["foot"] + 9.0)
    tint(body, mat, "well", lambda c, n: inside(c))
    foot_print(body, mat, 0, lambda c, n: abs(n.z) < 0.4 and not inside(c) and c.z < k["edge"][1] and height(c) < -1.0)
    tint(body, mat, "front", lambda c, n: n.y < -0.4 and 0.4 <= n.z < 0.9 and not inside(c))
    parts = [smoothed(body, 30.0)] + [key_solid(mat, spec) for spec in L.keys()]
    feet = [tint(box("foot", x - 14.0, x + 14.0, y - 4.0, y + 4.0, 0.0, k["foot"] + 0.6, mat), mat, "dark")
            for x in (-140.0, 140.0) for y in (14.0, 132.0)]
    x, y = k["at"]
    for part in parts + feet:
        part.data.transform(Matrix.Translation((x, y - long, 0.0)))
    return parts + feet


# ---- The mouse and the floppy ----------------------------------------------------------------------------------------

def mouse(mat):
    """The mouse and its button, each with the mouse's foot's middle at its origin, the cable's end to +y; and its place."""
    m, d = L.MOUSE, L.MOUSE["deck"]
    long = m["long"] / 2
    along = lambda y, pair: pair[0] + (pair[1] - pair[0]) * (y + long) / (2 * long)  # noqa: E731
    top = lambda y: d["z"][0] + (d["z"][1] - d["z"][0]) * (y - d["back"]) / (long - 2.0 - d["back"])  # noqa: E731
    plan = lambda half, length, r, z: [(x, y, z(y)) for x, y in rounded(0.0, 0.0, 2 * half, 2 * length, r, 4)]  # noqa: E731
    middle, reach = (long - 2.0 + d["back"]) / 2, (long - 2.0 - d["back"])
    deck = lambda e: [(x, y, top(y)) for x, y in rounded(0.0, middle, 2 * (d["half"] - e), reach - 2 * e, 2.2, 4)]  # noqa: E731
    body = solid("mouse", [plan(m["half"] - 1.2, long - 1.2, 5.0, lambda y: m["foot"]), plan(m["half"], long, 6.0, lambda y: m["seam"]),
                           plan(m["rim_half"], long - 0.9, 5.6, lambda y: along(y, m["rim"])), deck(0.0), deck(0.8)], mat)
    half, y0, y1 = m["button"]
    boolean(body, box("hollow", -half - 0.5, half + 0.5, y0 - 0.5, y1 + 0.5, 30.0, 60.0, mat))
    tint(body, mat, "case")
    view = (-m["half"], m["half"], -long, long)
    printed(body, mat, "mouse", view, lambda co: (co.x, co.y), lambda c, n: n.z > 0.95 and c.z > 31.0)
    in_hollow = lambda c: abs(c.x) < half + 0.6 and y0 - 0.6 < c.y < y1 + 0.6  # noqa: E731
    tint(body, mat, "cord", lambda c, n: in_hollow(c) and (n.z < 0.5 or c.z < 31.0) and c.z > 25.0)
    foot_print(body, mat, 1, lambda c, n: abs(n.z) < 0.6 and c.z < 27.0 and not in_hollow(c))
    corners = [(-half, y0), (half, y0), (half, y1), (-half, y1)]
    button = solid("button", [[(x, y, 30.2) for x, y in corners], [(x, y, top(y) + 0.5) for x, y in corners]], mat)
    bevel(button, 0.7, segments=1)
    tint(button, mat, "button")
    x, y, turn = m["at"]
    for part in (body, button):
        part.data.transform(Matrix.Rotation(math.radians(turn), 4, "Z"))
    return smoothed(body, 30.0), smoothed(button, 30.0), Vector((x, y, 0.0))


def floppy(mat):
    """The floppy, its outer edge's middle at its origin, lying in the slot's plane, its shutter's end going in."""
    w, d, t = L.FLOPPY["width"], L.FLOPPY["long"], L.FLOPPY["thick"]
    part = box("floppy", -w / 2, w / 2, 0.0, d, -t / 2, t / 2, mat)
    bevel(part, 0.5, segments=1)
    tint(part, mat, "floppy")
    printed(part, mat, "floppy", (-w / 2, w / 2, 0.0, d), lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    part.data.transform(Matrix(((1.0, 0.0, 0.0, 0.0), (0.0, -OUT.y, UP.y, 0.0), (0.0, -OUT.z, UP.z, 0.0), (0.0, 0.0, 0.0, 1.0))))
    return smoothed(part, 30.0)


# ---- The cords -------------------------------------------------------------------------------------------------------

def coiled(points, turns, radius, steps=7):
    """The coiled cord's path: a helix round a line of points, straight where it plugs in."""
    line = [Vector(p) for p in curve(points, 24)]
    far = [0.0]
    for a, b in zip(line, line[1:]):
        far.append(far[-1] + (b - a).length)
    count, out, j, normal = turns * steps, [], 0, Vector((0.0, 0.0, 1.0))
    for k in range(count + 1):
        at = far[-1] * k / count
        while j < len(far) - 2 and far[j + 1] < at:
            j += 1
        tangent = (line[j + 1] - line[j]).normalized()
        p = line[j] + (line[j + 1] - line[j]) * ((at - far[j]) / (far[j + 1] - far[j]))
        normal = (normal - tangent * normal.dot(tangent)).normalized()
        a = 2 * math.pi * k / steps
        fade = min(1.0, k / steps, (count - k) / steps)
        out.append(p + (normal * math.cos(a) + tangent.cross(normal) * math.sin(a)) * radius * fade)
    return out


def cords(mat):
    """The keyboard's coiled cord to the chin's jack, and the mouse's cable round to its port in the back: the set's parts, the
    cable, which turns about its plug as the mouse moves, and where that is, and the strain relief, which goes with the mouse."""
    dull = lambda obj: tint(obj, mat, "cord")  # noqa: E731
    kx, ky = L.KEYBOARD["at"]
    x0, x1, z0, z1 = L.JACK
    k_plug, k_end, k_way = plugs.place(*plugs.modular(dull, dull), mat, (kx - 88.0, ky, 24.0), (0.0, 1.0, 0.0))
    jack = ((x0 + x1) / 2, L.CHIN[0][0], (z0 + z1) / 2 + L.FEET)
    j_plug, j_end, j_way = plugs.place(*plugs.modular(dull, dull), mat, jack, (0.0, -1.0, 0.0))
    middle = [(x, 14.0 + 3.0 * math.sin(x / 26.0), 8.5) for x in (-96.0, -60.0, -20.0, 20.0, 50.0)]
    way = coiled([k_end, k_end + k_way * 4.0] + middle + [j_end + j_way * 5.0, j_end], 60, 4.3)
    cord = dull(tube("keyboard_cord", way, 1.8, mat, 5))
    m = L.MOUSE
    x, y, turn = m["at"]
    ahead = Matrix.Rotation(math.radians(turn), 3, "Z") @ Vector((0.0, 1.0, 0.0))
    nose = ahead * (m["long"] / 2 - 0.6) + Vector((0.0, 0.0, 14.0))
    relief, end, way = plugs.place(*plugs.grommet(dull, 3.6), mat, nose, ahead)
    inside = Vector((x, y, 0.0)) + end - way * 26.0            # far enough in that it stays in as the mouse comes nearer
    m_plug, m_end, m_way = plugs.place(*plugs.dsub(dull, dull, 13.0), mat, (73.0, L.BACK, 22.0 + L.FEET), (0.0, 1.0, 0.0))
    path = curve([inside + way * 26.0, inside + way * 38.0 + Vector((0.0, 0.0, -5.0)), (156.0, 36.0, 2.2), (133.0, 120.0, 2.2),
                  (134.0, 215.0, 2.2), (122.0, 286.0, 2.6), (96.0, 312.0, 8.0), m_end + m_way * 14.0, m_end], 7)
    cable = dull(tube("mouse_cable", [inside] + [Vector(p) for p in path], 2.1, mat, 6))
    cable.data.transform(Matrix.Translation(-m_end))
    return k_plug + j_plug + m_plug + [cord], (smoothed(cable, 40.0), m_end), relief


# ---- The focused clip ------------------------------------------------------------------------------------------------

REACH = L.BACK + 25.0 - L.MOUSE["at"][1] - L.MOUSE["long"] / 2            # from the mouse's nose back to its cable's plug


def floppy_out(f):
    """How far out of the slot the floppy is, and its size."""
    a, b, c, d = L.FLOPPY_IN
    e0, e1, e2, e3 = L.EJECT
    inside, far, half = -22.0, L.FLOPPY["long"] + L.FLOPPY["wait"], L.FLOPPY["eject"]
    if f < a or f >= e3:
        return inside, HIDDEN
    if f < b:
        return far, max(HIDDEN, back_out(phase(f, a, b), 1.4))
    if f < d:
        return far + (inside - far) * smooth(phase(f, c, d)), 1.0
    if f < e1:
        return inside + (half - inside) * smooth(phase(f, e0, e1)), 1.0
    if f < e2:
        return half, 1.0
    t = phase(f, e2, e3)
    return half + (far - half) * smooth(t), max(HIDDEN, 1 - ease_in(phase(f, e2 + 5, e3)))


def pressed(f):
    return max(smooth(phase(f, c - 3, c)) * (1 - smooth(phase(f, c + 2, c + 6))) for c in L.CLICKS)


def timeline(f):
    out, scale = floppy_out(f)
    d = OUT * out
    x, y = L.mouse_at(f)
    return {"floppy": Pose(x=d.x, y=d.y, z=d.z, scale=scale), "mouse": Pose(x=x, y=y),
            "button": Pose(x=x, y=y, z=-1.0 * pressed(f)), "mouse_cable": Pose(spin=math.degrees(x / REACH))}


def lit_from_above(obj, foot, tall):
    """Lets the baked light fall off down a part tall high, to foot of it at the table: the case's flat sides, a room's light on
    them, would otherwise come out one even tone."""
    layer = obj.data.color_attributes.active_color
    for corner, colour in zip(obj.data.loops, layer.data):
        k = foot + (1 - foot) * smooth(min(1.0, obj.data.vertices[corner.vertex_index].co.z / tall))
        colour.color = tuple(k * v for v in colour.color[:3]) + (1.0,)


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.4),
                  dict(print=load("macintosh_print.png"), video=load("macintosh_screen.png")))
    mat = m["print"]

    screen = glass(m["video"])
    body, button, at = mouse(mat)
    leads, (cable, plug), relief = cords(mat)
    body = join([body] + [smoothed(part, 40.0) for part in relief], "mouse")
    shell = case(mat)
    whole = shell + keyboard(mat) + [smoothed(part, 40.0) for part in leads]
    u = (L.SLOT[0][0] + L.SLOT[3][0]) / 2
    slot = Vector(L.face(u, (L.SLOT[0][1] + L.SLOT[7][1]) / 2)) + LIFT
    parts = {"floppy": (floppy(mat), slot), "mouse": (body, at), "button": (button, at), "mouse_cable": (cable, plug)}
    for obj, where in parts.values():
        obj.location = where
    solids = whole + [body, button, cable]
    shade(solids, solids, reach=70.0, strength=0.8, ground=0.0)
    for part in shell:
        lit_from_above(part, 0.74, L.FEET + L.TAIL[0][1])
    shade([screen, parts["floppy"][0]], [], strength=0.0)
    finish("macintosh", join(whole + [screen], "macintosh"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Macintosh",
           shaded=True)


if __name__ == "__main__":
    main()
